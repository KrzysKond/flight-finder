import contextlib
import io
import json
import sys
import unittest
from datetime import date
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "flight-finder" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import route_classifier as rc  # noqa: E402


class TestRouteClassifier(unittest.TestCase):
    def test_europe_short_haul_and_secondary_warning(self):
        res = rc.classify_trip(
            origin_raw="WMI",
            dest_raw="BGY",
            depart_str="2027-03-10",
            return_str="2027-03-14",
            baggage="personal",
            today=date(2027, 1, 1),
        )
        self.assertEqual(res["primary_mode"], "EUROPE_SHORT_HAUL")
        self.assertNotIn("LONG_HAUL", res["modes"])
        self.assertIn("references/europe-short-haul.md", res["references_to_read"])
        warned = {w["airport"] for w in res["secondary_airport_warnings"]}
        self.assertEqual(warned, {"WMI", "BGY"})
        self.assertIn("WAW", res["expanded_origin_catchment"])

    def test_canaries_from_poland_stays_europe_short_haul_plus_charter(self):
        # Regression test: WAW -> TFS is ~4094 km (>3800 km) and MUST stay EUROPE_SHORT_HAUL + CHARTER_CANDIDATE, NOT LONG_HAUL!
        for origin in ("WARSAW", "WAW", "KTW"):
            res = rc.classify_trip(
                origin_raw=origin,
                dest_raw="TFS",
                depart_str="2027-02-10",
                return_str="2027-02-17",
                today=date(2027, 1, 1),
            )
            self.assertEqual(res["primary_mode"], "EUROPE_SHORT_HAUL", f"Failed for {origin} -> TFS")
            self.assertIn("CHARTER_CANDIDATE", res["modes"])
            self.assertNotIn("LONG_HAUL", res["modes"])
            self.assertNotIn("HYBRID_POSITIONING", res["modes"])
            self.assertIn("references/europe-short-haul.md", res["references_to_read"])
            self.assertIn("references/charters.md", res["references_to_read"])
            # Must NOT trigger exotic narrowbody 15-16 kg warning on Canaries
            self.assertFalse(any("15-16 kg" in t for t in res["tactical_directives"]))

    def test_metro_city_codes_and_regional_aliases(self):
        # TYO must resolve to HND, NRT -> LONG_HAUL (never silent EUROPE_SHORT_HAUL!)
        res = rc.classify_trip("WAW", "TYO", depart_str="2027-04-05", return_str="2027-04-20", today=date(2027, 1, 1))
        self.assertEqual(res["primary_mode"], "LONG_HAUL")
        self.assertEqual(res["destinations"], ["HND", "NRT"])
        self.assertIn("HYBRID_POSITIONING", res["modes"])

        # CANARIES regional alias works
        res_can = rc.classify_trip("WARSAW", "CANARIES", depart_str="2027-02-10", return_str="2027-02-17", today=date(2027, 1, 1))
        self.assertEqual(res_can["primary_mode"], "EUROPE_SHORT_HAUL")
        self.assertIn("TFS", res_can["destinations"])

    def test_unknown_airport_emits_unknown_route_not_silent_europe(self):
        res = rc.classify_trip("WAW", "ZZZ", depart_str="2027-05-01", today=date(2027, 1, 1))
        self.assertEqual(res["primary_mode"], "UNKNOWN_ROUTE")
        self.assertIn("references/europe-short-haul.md", res["references_to_read"])
        self.assertIn("references/long-haul.md", res["references_to_read"])
        self.assertTrue(len(res["warnings"]) >= 1)

    def test_non_european_origins_never_trigger_polish_charters_or_bogus_long_haul(self):
        # JFK -> MIA is regional short-haul, not LONG_HAUL
        us_short = rc.classify_trip("JFK", "MIA", depart_str="2027-03-10", return_str="2027-03-17", today=date(2027, 1, 1))
        self.assertEqual(us_short["primary_mode"], "REGIONAL_SHORT_HAUL")
        self.assertNotIn("LONG_HAUL", us_short["modes"])
        self.assertNotIn("CHARTER_CANDIDATE", us_short["modes"])

        # JFK -> CUN must NOT send a New Yorker to Rainbow/Itaka Polish charter portals!
        us_cun = rc.classify_trip("JFK", "CUN", depart_str="2027-03-10", return_str="2027-03-17", today=date(2027, 1, 1))
        self.assertNotIn("CHARTER_CANDIDATE", us_cun["modes"])
        self.assertNotIn("references/charters.md", us_cun["references_to_read"])

    def test_business_class_from_mega_hub_triggers_positioning_and_uk_apd(self):
        res = rc.classify_trip(
            origin_raw="LHR",
            dest_raw="NRT",
            depart_str="2027-04-05",
            return_str="2027-04-20",
            cabin="business",
            today=date(2027, 1, 1),
        )
        self.assertEqual(res["primary_mode"], "LONG_HAUL")
        self.assertIn("HYBRID_POSITIONING", res["modes"])
        self.assertTrue(res["trip_context"]["uk_apd_warning"])
        self.assertIn("ARN", res["positioning_hub_candidates"])
        self.assertIn("DUB", res["positioning_hub_candidates"])

    def test_frankfurt_cluster_does_not_falsely_trigger_economy_positioning(self):
        res = rc.classify_trip("FRANKFURT", "NRT", depart_str="2027-04-05", return_str="2027-04-20", cabin="economy", today=date(2027, 1, 1))
        self.assertEqual(res["primary_mode"], "LONG_HAUL")
        self.assertNotIn("HYBRID_POSITIONING", res["modes"])

    def test_berlin_catchment_not_polluted_by_west_poland(self):
        res = rc.classify_trip("BER", "BCN", depart_str="2027-03-10", return_str="2027-03-14", today=date(2027, 1, 1))
        self.assertEqual(res["expanded_origin_catchment"], ["BER"])

    def test_exotic_charter_last_minute_and_egypt_ecaa_warning(self):
        res = rc.classify_trip(
            origin_raw="WARSAW",
            dest_raw="ZNZ",
            depart_str="2027-01-10",
            return_str="2027-01-20",
            baggage="checked",
            today=date(2027, 1, 2),
        )
        self.assertIn("LONG_HAUL", res["modes"])
        self.assertIn("CHARTER_CANDIDATE", res["modes"])
        self.assertTrue(res["trip_context"]["is_last_minute_charter_window"])
        self.assertTrue(any("787" in t for t in res["tactical_directives"]))

        egypt = rc.classify_trip("WAW", "HRG", depart_str="2027-02-10", return_str="2027-02-17", today=date(2027, 1, 1))
        self.assertTrue(any("ECAA" in t for t in egypt["tactical_directives"]))

    def test_serves_city_accurate_for_bts_and_ein(self):
        res = rc.classify_trip("WAW", "EIN", depart_str="2027-03-01", today=date(2027, 1, 1))
        self.assertEqual(res["secondary_airport_warnings"][0]["serves_city"], "Amsterdam")
        res_bts = rc.classify_trip("WAW", "BTS", depart_str="2027-03-01", today=date(2027, 1, 1))
        self.assertEqual(res_bts["secondary_airport_warnings"][0]["serves_city"], "Vienna")

    def test_antipodal_haversine_does_not_crash(self):
        dist = rc.haversine_km(0.0, 0.0, 0.0, 180.0)
        self.assertGreater(dist, 20000.0)

    def test_invalid_inputs_raise_value_error(self):
        for kwargs in [
            {"origin_raw": "ANYWHERE", "dest_raw": "BCN"},
            {"origin_raw": "WAW", "dest_raw": "ANYWHERE,BCN"},
            {"origin_raw": "WAW", "dest_raw": "WAW"},
            {"origin_raw": "WAW", "dest_raw": "BCN", "depart_str": "2027-05-10", "return_str": "2027-05-01"},
            {"origin_raw": "WAW", "dest_raw": "BCN", "flex_days": -2},
            {"origin_raw": "WAW", "dest_raw": "BCN", "stay_min": -1},
            {"origin_raw": "NOT_A_CODE", "dest_raw": "BCN"},
        ]:
            with self.assertRaises(ValueError, msg=f"Should fail for {kwargs}"):
                rc.classify_trip(**kwargs)

    def test_eu_city_trips_never_falsely_trigger_charters(self):
        # 7-day London trip and last-minute Paris trip must NOT activate CHARTER_CANDIDATE!
        lon = rc.classify_trip("WAW", "LHR", depart_str="2027-03-10", return_str="2027-03-17", today=date(2027, 1, 1))
        self.assertEqual(lon["primary_mode"], "EUROPE_SHORT_HAUL")
        self.assertNotIn("CHARTER_CANDIDATE", lon["modes"])
        self.assertNotIn("references/charters.md", lon["references_to_read"])

        par = rc.classify_trip("KRK", "CDG", depart_str="2027-01-06", return_str="2027-01-10", today=date(2027, 1, 1))
        self.assertEqual(par["primary_mode"], "EUROPE_SHORT_HAUL")
        self.assertNotIn("CHARTER_CANDIDATE", par["modes"])
        self.assertNotIn("references/charters.md", par["references_to_read"])

    def test_gulf_mena_classifies_long_haul_with_apd_and_lcc_secondary(self):
        # LHR -> DXB Business: LONG_HAUL + HYBRID_POSITIONING + uk_apd_warning!
        lhr_dxb = rc.classify_trip("LHR", "DXB", depart_str="2027-03-10", return_str="2027-03-17", cabin="business", today=date(2027, 1, 1))
        self.assertEqual(lhr_dxb["primary_mode"], "LONG_HAUL")
        self.assertIn("HYBRID_POSITIONING", lhr_dxb["modes"])
        self.assertTrue(lhr_dxb["trip_context"]["uk_apd_warning"])
        self.assertIn("references/long-haul.md", lhr_dxb["references_to_read"])

        # WAW -> AUH Economy: LONG_HAUL + MENA positioning hubs + secondary EUROPE_SHORT_HAUL (Wizz Air LCC!)
        waw_auh = rc.classify_trip("WAW", "AUH", depart_str="2027-03-10", return_str="2027-03-17", cabin="economy", today=date(2027, 1, 1))
        self.assertEqual(waw_auh["primary_mode"], "LONG_HAUL")
        self.assertIn("EUROPE_SHORT_HAUL", waw_auh["modes"])
        self.assertIn("HYBRID_POSITIONING", waw_auh["modes"])
        self.assertIn("BUD", waw_auh["positioning_hub_candidates"])

    def test_distance_override_region_validation_and_non_eu_business_tactics(self):
        # 500 km unmapped airport from WAW -> EUROPE_SHORT_HAUL (NOT LONG_HAUL!)
        near = rc.classify_trip("WAW", "ZZZ", distance_km_override=500.0, today=date(2027, 1, 1))
        self.assertEqual(near["primary_mode"], "EUROPE_SHORT_HAUL")
        self.assertNotIn("LONG_HAUL", near["modes"])

        # Bogus --dest-region rejected
        with self.assertRaises(ValueError):
            rc.classify_trip("WAW", "ZZZ", dest_region_override="BOGUS_REGION")

        # Non-EU same-region unmapped airport -> REGIONAL_SHORT_HAUL
        na = rc.classify_trip("JFK", "ZZZ", dest_region_override="NORTH_AMERICA", today=date(2027, 1, 1))
        self.assertEqual(na["primary_mode"], "REGIONAL_SHORT_HAUL")

        # Non-EU Business class has no empty interpolation bug ("positioning to  frequently")
        jfk_nrt = rc.classify_trip("JFK", "NRT", cabin="business", today=date(2027, 1, 1))
        self.assertFalse(any("positioning to  " in t for t in jfk_nrt["tactical_directives"]))

        # Identical cluster origin == dest rejected
        with self.assertRaises(ValueError):
            rc.classify_trip("WARSAW", "WARSAW")

    def test_cli_json_stdout_and_error_exit_code(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = rc.main(["--origin", "WAW", "--dest", "BCN", "--depart", "2027-03-01", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["primary_mode"], "EUROPE_SHORT_HAUL")

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            bad_code = rc.main(["--origin", "INVALID_CODE", "--dest", "BCN"])
        self.assertEqual(bad_code, 2)
        self.assertIn("Error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
