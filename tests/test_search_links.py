import base64
import contextlib
import io
import json
import sys
import unittest
import urllib.parse
from datetime import date
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "flight-finder" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import search_links as sl  # noqa: E402


def decode_protobuf(data: bytes) -> dict[int, list[tuple[int, int | bytes]]]:
    """Minimal raw protobuf wire-format decoder (wire types 0=varint, 2=length-delimited)."""
    pos = 0
    fields: dict[int, list[tuple[int, int | bytes]]] = {}

    def read_varint() -> int:
        nonlocal pos
        shift = 0
        val = 0
        while True:
            b = data[pos]
            pos += 1
            val |= (b & 0x7F) << shift
            if not (b & 0x80):
                return val
            shift += 7

    while pos < len(data):
        tag = read_varint()
        field_num = tag >> 3
        wire_type = tag & 0x07
        if wire_type == 0:
            val: int | bytes = read_varint()
        elif wire_type == 2:
            length = read_varint()
            val = data[pos : pos + length]
            pos += length
        else:
            raise AssertionError(f"Unexpected wire type {wire_type}")
        fields.setdefault(field_num, []).append((wire_type, val))
    return fields


class TestSearchLinks(unittest.TestCase):
    def test_google_flights_tfs_wire_format_multi_airport_alliance_and_passengers(self):
        res = sl.build_google_flights_url(
            legs=[(["WAW", "WMI"], ["NRT", "HND"], "2027-03-10"), (["NRT", "HND"], ["WAW", "WMI"], "2027-03-24")],
            adults=2,
            children=1,
            infants_lap=1,
            cabin="business",
            currency="PLN",
            max_stops=1,
            airlines=["STAR_ALLIANCE"],
        )
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(res["tfs_url"]).query)
        self.assertEqual(qs["curr"], ["PLN"])
        tfs = qs["tfs"][0]
        raw = base64.urlsafe_b64decode(tfs + "=" * (-len(tfs) % 4))
        root = decode_protobuf(raw)

        # Root metadata, cabin=3 (business), trip_type=1 (round-trip)
        self.assertEqual(root[1][0], (0, 28))
        self.assertEqual(root[2][0], (0, 2))
        self.assertEqual(root[9][0], (0, 3))
        self.assertEqual(root[19][0], (0, 1))
        # Passengers: 2 adults (1,1), 1 child (2), 1 infant_on_lap (4)
        self.assertEqual([v for _, v in root[8]], [1, 1, 2, 4])

        # Decode leg 1: check multi-airport repeated field 13 & field 14, max_stops=1, alliance
        leg1 = decode_protobuf(root[3][0][1])  # type: ignore[arg-type]
        self.assertEqual(leg1[2][0][1], b"2027-03-10")
        self.assertEqual(leg1[5][0], (0, 1))
        self.assertEqual(leg1[6][0][1], b"STAR_ALLIANCE")
        origins_decoded = [decode_protobuf(p)[2][0][1].decode() for _, p in leg1[13]]  # type: ignore[arg-type,union-attr]
        dests_decoded = [decode_protobuf(p)[2][0][1].decode() for _, p in leg1[14]]  # type: ignore[arg-type,union-attr]
        self.assertEqual(origins_decoded, ["WAW", "WMI"])
        self.assertEqual(dests_decoded, ["NRT", "HND"])

    def test_google_flights_lowercase_rt_and_open_jaw(self):
        rt = sl.build_google_flights_url([("waw", "bcn", "2027-03-10"), ("bcn", "waw", "2027-03-14")])
        tfs = urllib.parse.parse_qs(urllib.parse.urlparse(rt["tfs_url"]).query)["tfs"][0]
        root = decode_protobuf(base64.urlsafe_b64decode(tfs + "=" * (-len(tfs) % 4)))
        self.assertEqual(root[19][0], (0, 1))  # Must recognize round-trip despite lowercase input!

        oj = sl.build_google_flights_url([("BER", "NRT", "2027-04-05"), ("KIX", "WAW", "2027-04-20")])
        tfs_oj = urllib.parse.parse_qs(urllib.parse.urlparse(oj["tfs_url"]).query)["tfs"][0]
        root_oj = decode_protobuf(base64.urlsafe_b64decode(tfs_oj + "=" * (-len(tfs_oj) % 4)))
        self.assertEqual(root_oj[19][0], (0, 3))  # Multi-city / open-jaw

    def test_open_jaw_consistent_across_all_engines_and_mode_scoping(self):
        payload = sl.generate_all_links(
            origins=["BER"],
            dests=["NRT"],
            depart=date(2027, 4, 5),
            return_date=date(2027, 4, 20),
            open_jaw_return_origin="KIX",
            open_jaw_return_dest="WAW",
            cabin="premium_economy",
            adults=2,
            children=1,
            max_stops=1,
            alliance="star-alliance",
            mode="LONG_HAUL",
            today=date(2027, 1, 1),
        )
        # Mode LONG_HAUL must omit AZair and Kiwi!
        self.assertNotIn("azair", payload["links"])
        self.assertNotIn("kiwi_discovery_only", payload["links"])
        # Kayak/Momondo must encode multi-city open-jaw + /premium + children!
        kayak = payload["links"]["kayak_momondo"]["kayak"]
        self.assertIn("BER-NRT/2027-04-05/KIX-WAW/2027-04-20/premium/2adults/children-11", kayak)
        # ITA Matrix must be Multi-city with slices & exact F F? max-1-stop syntax!
        ita = payload["links"]["ita_matrix_v5"]
        self.assertEqual(ita["mode"], "Multi-city")
        self.assertEqual(len(ita["slices"]), 2)
        self.assertEqual(ita["slices"][1]["origin_field"], "KIX")
        self.assertEqual(ita["slices"][1]["destination_field"], "WAW")
        self.assertEqual(ita["routing_codes"], "F F?")
        # Skyscanner must NOT emit wrong RT URL on open-jaw!
        self.assertIsNone(payload["links"]["skyscanner"]["url"])

    def test_azair_safe_defaults_and_past_date_clamping(self):
        payload = sl.generate_all_links(
            origins=["WARSAW"],
            dests=["CANARIES"],
            depart=date(2027, 1, 3),
            return_date=date(2027, 1, 10),
            flex_days=7,
            currency="PLN",
            wizz_club=True,
            schengen_only=True,
            mode="EUROPE_SHORT_HAUL",
            include_charters=True,
            today=date(2027, 1, 1),
        )
        # EUROPE_SHORT_HAUL omits ITA Matrix!
        self.assertNotIn("ita_matrix_v5", payload["links"])
        az_qs = urllib.parse.parse_qs(urllib.parse.urlparse(payload["links"]["azair"]["url"]).query)
        # Clamped to today (2027-01-01), NOT 2026-12-27!
        self.assertEqual(az_qs["depdate"], ["2027-01-01"])
        self.assertEqual(az_qs["minHourStay"], ["3:00"])
        # transfer=true (allow airport change) must be OMITTED by default!
        self.assertNotIn("transfer", az_qs)
        self.assertEqual(az_qs["wizzxclub"], ["true"])
        self.assertEqual(az_qs["schengen"], ["true"])
        # Skyscanner whole-month generated for flex_days >= 7
        self.assertIn("whole_month_url", payload["links"]["skyscanner"])
        # Kiwi uses selected_cabins=M
        kiwi_qs = urllib.parse.parse_qs(urllib.parse.urlparse(payload["links"]["kiwi_discovery_only"]["url"]).query)
        self.assertEqual(kiwi_qs["selected_cabins"], ["M"])
        # Charters include Wakacje.pl & Cedok
        charter_urls = [c["url"] for c in payload["links"]["charter_portals"]]
        self.assertIn("https://www.wakacje.pl/", charter_urls)
        self.assertIn("https://www.cedok.cz/", charter_urls)

    def test_anywhere_and_multicity_legs_cli(self):
        payload = sl.generate_all_links(
            origins=["WAW"],
            dests=["ANYWHERE"],
            depart=date(2027, 3, 1),
            flex_days=14,
            today=date(2027, 1, 1),
        )
        self.assertIn("/everywhere/", payload["links"]["skyscanner"]["url"])
        self.assertIn("anywhere=true", payload["links"]["azair"]["url"])

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = sl.main(
                [
                    "--legs",
                    "WAW:NRT:2027-04-05,KIX:BKK:2027-04-12,BKK:WAW:2027-04-20",
                    "--mode",
                    "LONG_HAUL",
                    "--max-stops",
                    "2",
                    "--json",
                ]
            )
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed["query"]["legs"]), 3)
        self.assertEqual(parsed["links"]["ita_matrix_v5"]["routing_codes"], "F F? F?")

    def test_infants_seat_past_kiwi_range_airlines_and_max_stops_three(self):
        # adults=1, infants_lap=1, infants_seat=1 is valid!
        gf = sl.build_google_flights_url([("WAW", "BCN", "2027-03-10")], adults=1, infants_lap=1, infants_seat=1)
        tfs = urllib.parse.parse_qs(urllib.parse.urlparse(gf["tfs_url"]).query)["tfs"][0]
        root = decode_protobuf(base64.urlsafe_b64decode(tfs + "=" * (-len(tfs) % 4)))
        self.assertEqual([v for _, v in root[8]], [1, 3, 4])

        # Negative infants_lap rejected even when infants_seat > 0
        with self.assertRaises(ValueError):
            sl.build_google_flights_url([("WAW", "BCN", "2027-03-10")], adults=1, infants_lap=-1, infants_seat=2)

        # Past-date Kiwi flex range must NEVER be inverted (d_start <= d_end)
        kiwi = sl.build_kiwi_discovery_url(
            ["WAW"], ["BCN"], dep_date=date(2027, 1, 5), ret_date=date(2027, 1, 10), flex_days=3, today=date(2027, 1, 20)
        )
        dep_range = urllib.parse.parse_qs(urllib.parse.urlparse(kiwi["url"]).query)["departure"][0]
        d1, d2 = dep_range.split("_")
        self.assertLessEqual(d1, d2)

        # max_stops == 3 produces F F? F? F? on ITA Matrix; negative max_stops rejected
        payload = sl.generate_all_links(["WAW"], ["NRT"], date(2027, 4, 1), max_stops=3, mode="LONG_HAUL", today=date(2027, 1, 1))
        self.assertEqual(payload["links"]["ita_matrix_v5"]["routing_codes"], "F F? F? F?")
        with self.assertRaises(ValueError):
            sl.generate_all_links(["WAW"], ["NRT"], date(2027, 4, 1), max_stops=-1)

        # Invalid airlines rejected; valid 2-char carrier codes accepted
        with self.assertRaises(ValueError):
            sl.generate_all_links(["WAW"], ["NRT"], date(2027, 4, 1), airlines=["INVALID_GARBAGE"])
        ok_al = sl.generate_all_links(["WAW"], ["NRT"], date(2027, 4, 1), airlines=["TK", "3U"], mode="LONG_HAUL")
        self.assertIn("google_flights", ok_al["links"])

        # Empty or out-of-order multicity_legs rejected
        with self.assertRaises(ValueError):
            sl.generate_all_links(multicity_legs=[])
        with self.assertRaises(ValueError):
            sl.generate_all_links(multicity_legs=[(["WAW"], ["NRT"], "2027-04-20"), (["NRT"], ["WAW"], "2027-04-10")])

    def test_invalid_cli_inputs_exit_two(self):
        bad_invocations = [
            ["--origin", ",", "--dest", "BCN", "--depart", "2027-03-01"],
            ["--origin", "INVALID", "--dest", "BCN", "--depart", "2027-03-01"],
            ["--origin", "WAW", "--dest", "ANYWHERE", "--depart", "2027-03-01", "--adults", "0"],
            ["--origin", "WAW", "--dest", "BCN", "--depart", "2027-03-01", "--infants", "2", "--adults", "1"],
            ["--origin", "WAW", "--dest", "BCN", "--depart", "2027-03-01", "--open-jaw-return-origin", "MAD"],
            ["--origin", "WAW", "--dest", "BCN", "--depart", "2027-03-01", "--currency", "INVALID"],
            ["--origin", "WAW", "--dest", "BCN", "--depart", "2027-03-01", "--airlines", "GARBAGE"],
            ["--legs", "WAW:NRT:2027-04-05", "--origin", "WAW"],
        ]
        for argv in bad_invocations:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = sl.main(argv)
            self.assertEqual(rc, 2, f"Expected exit 2 for {argv}")


if __name__ == "__main__":
    unittest.main()
