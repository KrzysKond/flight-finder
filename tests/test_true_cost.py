import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "flight-finder" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import true_cost as tc  # noqa: E402


class TestTrueCost(unittest.TestCase):
    def test_lcc_baggage_and_secondary_airport_crossover(self):
        lcc = tc.calculate_true_cost(
            base_fare=45,
            currency="EUR",
            carrier_profile="RYANAIR",
            legs=2,
            trip_type="roundtrip",
            passengers=1,
            cabin_bags=1,
            origin_airport="WMI",
            dest_airport="BGY",
        )
        legacy = tc.calculate_true_cost(
            base_fare=115,
            currency="EUR",
            carrier_profile="LEGACY_BASIC",
            legs=2,
            trip_type="roundtrip",
            passengers=1,
            cabin_bags=1,
            origin_airport="WAW",
            dest_airport="LIN",
        )
        self.assertEqual(lcc["total_cash_eur"], 123.0)
        self.assertAlmostEqual(legacy["total_cash_eur"], 123.4, places=1)
        self.assertEqual(lcc["fixed_non_fare_cost_eur"], 78.0)

    def test_oneway_connecting_does_not_double_ground_transfers(self):
        # 2-segment ONE-WAY flight should only charge 1 direction of ground transfers!
        res = tc.calculate_true_cost(
            base_fare=80,
            carrier_profile="RYANAIR",
            legs=2,
            trip_type="oneway",
            origin_airport="WMI",
            dest_airport="BGY",
        )
        # WMI (7) + BGY (10) = 17 EUR (NOT 34 EUR!)
        self.assertEqual(res["breakdown_eur"]["airport_transfers_est"], 17.0)

    def test_legacy_basic_charges_per_direction_not_per_connecting_segment(self):
        # 4-segment connecting round-trip on Legacy Basic = 2 directions of checked bag (2 * 65 = 130 EUR, NOT 260!)
        res = tc.calculate_true_cost(
            base_fare=500,
            carrier_profile="LEGACY_BASIC",
            legs=4,
            trip_type="roundtrip",
            checked_bags=1,
        )
        self.assertEqual(res["breakdown_eur"]["checked_bags_est"], 130.0)

    def test_wdc_2999_threshold_3pax_optimization_and_has_wdc(self):
        # Below 29.99/leg (e.g., 25 EUR/leg = 50 EUR RT) -> €0 ticket discount!
        cheap = tc.calculate_true_cost(base_fare=50, carrier_profile="WIZZAIR", legs=2, passengers=2)
        self.assertEqual(cheap["wdc_breakeven"]["estimated_trip_discount_eur"], 0.0)
        self.assertFalse(cheap["wdc_breakeven"]["worth_buying_now"])

        # 3 pax RT at 60 EUR/pax (30 EUR/leg >= 29.99), 0 checked bags:
        # Standard (€39.99, covers 2 pax -> €40 disc) nets +€0.01 > Group (€69.99, covers 3 pax -> €60 disc) nets -€9.99!
        three_pax = tc.calculate_true_cost(base_fare=60, carrier_profile="WIZZAIR", legs=2, passengers=3)
        self.assertEqual(three_pax["wdc_breakeven"]["recommended_tier"], "Standard")
        self.assertTrue(three_pax["wdc_breakeven"]["worth_buying_now"])
        self.assertAlmostEqual(three_pax["wdc_breakeven"]["net_savings_this_trip_eur"], 0.01, places=2)

        # Already holds WDC -> discount directly subtracted from total_cash_eur!
        member = tc.calculate_true_cost(base_fare=80, carrier_profile="WIZZAIR", legs=2, passengers=2, has_wdc=True)
        self.assertEqual(member["breakdown_eur"]["wdc_member_discount"], -40.0)
        self.assertEqual(member["total_cash_eur"], 120.0)

    def test_nan_and_negative_inputs_rejected(self):
        with self.assertRaises(ValueError):
            tc.assess_self_transfer_risk(float("nan"), True)
        with self.assertRaises(ValueError):
            tc.assess_self_transfer_risk(float("inf"), True)
        with self.assertRaises(ValueError):
            tc.calculate_true_cost(base_fare=float("nan"))
        with self.assertRaises(ValueError):
            tc.calculate_true_cost(base_fare=100, hourly_time_value_eur=-10)
        with self.assertRaises(ValueError):
            tc.calculate_true_cost(base_fare=100, positioning_cost_eur=-5)

    def test_fx_same_currency_no_rounding_drift(self):
        pln = tc.calculate_true_cost(base_fare=999.0, currency="PLN", target_currency="PLN", carrier_profile="LEGACY_STANDARD")
        self.assertEqual(pln["total_cash_target"], 999.0)
        huf = tc.calculate_true_cost(base_fare=9990.0, currency="HUF", target_currency="HUF", carrier_profile="LEGACY_STANDARD")
        self.assertEqual(huf["total_cash_target"], 9990.0)

    def test_compare_options_strict_keys_aliases_and_risk_ranking(self):
        # Unknown key must raise ValueError (no silent drop!)
        with self.assertRaises(ValueError):
            tc.compare_options([{"base_fare": 100, "bogus_key": 123}])

        # CLI-style aliases (origin, dest, long_haul) must work cleanly AND demote DO_NOT_BOOK & HIGH_RISK tie-break
        ranked = tc.compare_options(
            [
                {"label": "Unbookable 3h LH", "base_fare": 250, "origin": "WAW", "dest": "NRT", "self_transfer_hours": 3.0, "long_haul": True},
                {"label": "Risky 6h LH", "base_fare": 400, "origin": "WAW", "dest": "NRT", "self_transfer_hours": 6.0, "long_haul": True},
                {"label": "Protected Direct", "base_fare": 410, "origin": "WAW", "dest": "NRT", "long_haul": True},
            ],
            target_currency="EUR",
        )["ranked_options"]
        self.assertEqual(ranked[0]["label"], "Protected Direct")
        self.assertEqual(ranked[1]["label"], "Risky 6h LH")
        self.assertEqual(ranked[2]["label"], "Unbookable 3h LH")
        self.assertEqual(ranked[2]["self_transfer_risk"]["rating"], "DO_NOT_BOOK")

    def test_null_fields_bool_bypass_and_conflicting_aliases_rejected_cleanly(self):
        # Must return exit code 2 (NEVER uncaught AttributeError/TypeError traceback!)
        bad_payloads = [
            [{"base_fare": 100, "currency": None}],
            [{"base_fare": 100, "carrier_profile": None}],
            [{"base_fare": 100, "trip_type": 123}],
            [{"base_fare": 100, "self_transfer_hours": True}],
            [{"base_fare": 100, "positioning_cost_eur": True}],
            [{"base_fare": 100, "legs": True}],
            [{"base_fare": 100, "origin": "WAW", "origin_airport": "WMI"}],
            [{"base_fare": 100, "long_haul": True, "is_long_haul": False}],
        ]
        for payload in bad_payloads:
            err = io.StringIO()
            with mock.patch.object(sys, "stdin", io.StringIO(json.dumps(payload))), contextlib.redirect_stderr(err):
                rc = tc.main(["--compare-json", "-"])
            self.assertEqual(rc, 2, f"Expected clean exit 2 for {payload}")
            self.assertIn("Error:", err.getvalue())

        # fixed_non_fare_cost_eur preserves exact math with has_wdc=True (negative non-fare net)
        member = tc.calculate_true_cost(base_fare=80, carrier_profile="WIZZAIR", legs=2, passengers=2, has_wdc=True)
        self.assertEqual(member["fixed_non_fare_cost_eur"], -40.0)
        self.assertAlmostEqual(
            member["breakdown_eur"]["base_fare_total"] + member["fixed_non_fare_cost_eur"],
            member["total_cash_eur"],
            places=2,
        )

    def test_cli_stdin_compare_json(self):
        payload = json.dumps(
            [
                {"label": "Charter", "base_fare": 250, "carrier_profile": "CHARTER_STANDARD", "origin": "WAW", "dest": "TFS"}
            ]
        )
        out_buf = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(payload)), contextlib.redirect_stdout(out_buf):
            rc = tc.main(["--compare-json", "-", "--target-currency", "PLN", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(out_buf.getvalue())
        self.assertEqual(parsed["ranked_options"][0]["label"], "Charter")
        self.assertIn("fx_rates_disclaimer", parsed)


if __name__ == "__main__":
    unittest.main()
