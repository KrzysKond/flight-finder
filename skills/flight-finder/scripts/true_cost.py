#!/usr/bin/env python3
"""Door-to-door True Total Cost, Wizz Discount Club breakeven, and Self-Transfer Risk Calculator.

Zero external dependencies (Python 3.10+ stdlib only).
Supports stdin JSON comparison via `--compare-json -`.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

ASSETS_PATH = Path(__file__).resolve().parent.parent / "assets" / "airports_hubs.json"

VALID_TRIP_TYPES = {"oneway", "roundtrip", "openjaw"}
ALLOWED_OPTION_KEYS = {
    "label",
    "base_fare",
    "currency",
    "carrier_profile",
    "legs",
    "trip_type",
    "passengers",
    "cabin_bags",
    "bags_10kg",
    "checked_bags",
    "seat_selection",
    "has_wdc",
    "origin",
    "origin_airport",
    "dest",
    "dest_airport",
    "positioning_cost_eur",
    "positioning_bag_eur",
    "overnight_hotel_eur",
    "extra_fees_eur",
    "hourly_time_value_eur",
    "self_transfer_hours",
    "long_haul",
    "is_long_haul",
}

RISK_ORDER = {
    "PROTECTED_SINGLE_TICKET": 0,
    "SAFE": 0,
    "MODERATE": 1,
    "HIGH_RISK": 2,
    "DO_NOT_BOOK": 99,
}


def load_dataset() -> dict[str, Any]:
    with ASSETS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _require_nonneg_finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number (got {type(value).__name__}).")
    f = float(value)
    if not math.isfinite(f) or f < 0:
        raise ValueError(f"{name} must be a finite non-negative number (got {value}).")
    return f


def _require_nonneg_int(value: Any, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer >= {minimum} (got {value!r}).")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum} (got {value}).")
    return value


def _require_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string (got {value!r}).")
    return value.strip()


def _validate_airport_code(code: str | None, role: str) -> str | None:
    if code is None:
        return None
    if not isinstance(code, str):
        raise ValueError(f"{role} airport must be a 3-letter IATA string.")
    c = code.strip().upper()
    if len(c) != 3 or not c.isalpha():
        raise ValueError(f"Invalid {role} airport code '{code}': must be 3 alphabetic letters.")
    return c


def to_eur_exact(amount: float, currency: str, fx_table: dict[str, float]) -> float:
    if not isinstance(currency, str):
        raise ValueError("currency must be a 3-letter string.")
    curr = currency.strip().upper()
    if curr not in fx_table:
        raise ValueError(f"Unsupported currency '{curr}'. Supported: {', '.join(sorted(fx_table))}.")
    return amount * fx_table[curr]


def from_eur_rounded(amount_eur: float, target_currency: str, fx_table: dict[str, float]) -> float:
    if not isinstance(target_currency, str):
        raise ValueError("target_currency must be a 3-letter string.")
    curr = target_currency.strip().upper()
    if curr not in fx_table:
        raise ValueError(f"Unsupported currency '{curr}'. Supported: {', '.join(sorted(fx_table))}.")
    return round(amount_eur / fx_table[curr], 2)


def assess_self_transfer_risk(buffer_hours: float | None, is_long_haul: bool) -> dict[str, Any]:
    if buffer_hours is None:
        return {
            "applicable": False,
            "rating": "PROTECTED_SINGLE_TICKET",
            "advice": "Single-ticket itinerary or nonstop flight: airline must rebook you if a connection is missed.",
        }
    hrs = _require_nonneg_finite(buffer_hours, "self_transfer_hours")

    if is_long_haul:
        if hrs < 5.0:
            rating = "DO_NOT_BOOK"
            advice = "Unacceptable long-haul self-transfer risk (<5h). One minor delay forfeits your entire long-haul ticket."
        elif hrs < 8.0:
            rating = "HIGH_RISK"
            advice = "High risk for long-haul self-transfer (5-8h). Strongly recommend arriving the evening before."
        elif hrs < 12.0:
            rating = "MODERATE"
            advice = "Workable long-haul buffer (8-12h); verify terminal/visa/baggage reclaim times and keep backup options."
        else:
            rating = "SAFE"
            advice = "Safe long-haul positioning buffer (>=12h / overnight)."
    else:
        if hrs < 2.5:
            rating = "DO_NOT_BOOK"
            advice = "Unacceptable intra-EU self-transfer risk (<2.5h), especially with checked bags or passport control."
        elif hrs < 4.0:
            rating = "HIGH_RISK"
            advice = "Tight self-transfer (2.5-4h). Only attempt with cabin/personal bag only, same terminal, Schengen-to-Schengen."
        elif hrs < 6.0:
            rating = "MODERATE"
            advice = "Reasonable intra-EU self-transfer buffer (4-6h)."
        else:
            rating = "SAFE"
            advice = "Safe intra-EU self-transfer buffer (>=6h)."

    return {
        "applicable": True,
        "buffer_hours": hrs,
        "is_long_haul": is_long_haul,
        "rating": rating,
        "advice": advice,
    }


def _compute_wdc_analysis(
    prof: dict[str, Any],
    passengers: int,
    legs: int,
    checked_bags: int,
    avg_leg_fare_eur: float,
    has_wdc: bool,
) -> dict[str, Any]:
    min_fare = float(prof.get("wdc_min_leg_fare_eur", 29.99))
    ticket_disc_unit = float(prof["wdc_ticket_discount_per_leg_eur"])
    bag_disc_unit = float(prof["wdc_bag_discount_per_leg_eur"])
    std_fee = float(prof["wdc_annual_standard_eur"])
    grp_fee = float(prof["wdc_annual_group_eur"])

    def eval_tier(tier_name: str, max_pax: int, annual_fee: float) -> dict[str, Any]:
        covered_pax = min(passengers, max_pax)
        covered_bags = min(checked_bags, covered_pax) if checked_bags > covered_pax and passengers > max_pax else checked_bags
        t_disc = (ticket_disc_unit * covered_pax * legs) if avg_leg_fare_eur >= min_fare else 0.0
        b_disc = bag_disc_unit * covered_bags * legs
        gross = round(t_disc + b_disc, 2)
        net = round(gross - (0.0 if has_wdc else annual_fee), 2)
        return {
            "recommended_tier": tier_name,
            "covered_passengers": covered_pax,
            "annual_fee_eur": 0.0 if has_wdc else annual_fee,
            "min_qualifying_leg_fare_eur": min_fare,
            "estimated_trip_discount_eur": gross,
            "net_savings_this_trip_eur": net,
            "already_member": has_wdc,
            "worth_buying_now": (not has_wdc) and net > 0,
        }

    std_eval = eval_tier("Standard", 2, std_fee)
    if passengers <= 2:
        return std_eval
    grp_eval = eval_tier("Group", 6, grp_fee)
    return grp_eval if grp_eval["net_savings_this_trip_eur"] >= std_eval["net_savings_this_trip_eur"] else std_eval


def calculate_true_cost(
    base_fare: float,
    currency: str = "EUR",
    target_currency: str = "EUR",
    carrier_profile: str = "LEGACY_STANDARD",
    legs: int = 2,
    trip_type: str | None = None,
    passengers: int = 1,
    cabin_bags: int = 0,
    bags_10kg: int = 0,
    checked_bags: int = 0,
    seat_selection: bool = False,
    has_wdc: bool = False,
    origin_airport: str | None = None,
    dest_airport: str | None = None,
    positioning_cost_eur: float = 0.0,
    positioning_bag_eur: float = 0.0,
    overnight_hotel_eur: float = 0.0,
    extra_fees_eur: float = 0.0,
    hourly_time_value_eur: float = 0.0,
    self_transfer_hours: float | None = None,
    is_long_haul: bool = False,
    label: str | None = None,
) -> dict[str, Any]:
    bf = _require_nonneg_finite(base_fare, "base_fare")
    pos_eur = _require_nonneg_finite(positioning_cost_eur, "positioning_cost_eur")
    pos_bag_eur = _require_nonneg_finite(positioning_bag_eur, "positioning_bag_eur")
    hotel_eur = _require_nonneg_finite(overnight_hotel_eur, "overnight_hotel_eur")
    extra_eur = _require_nonneg_finite(extra_fees_eur, "extra_fees_eur")
    time_val_eur = _require_nonneg_finite(hourly_time_value_eur, "hourly_time_value_eur")

    legs = _require_nonneg_int(legs, "legs", minimum=1)
    passengers = _require_nonneg_int(passengers, "passengers", minimum=1)
    cabin_bags = _require_nonneg_int(cabin_bags, "cabin_bags", minimum=0)
    bags_10kg = _require_nonneg_int(bags_10kg, "bags_10kg", minimum=0)
    checked_bags = _require_nonneg_int(checked_bags, "checked_bags", minimum=0)
    if not isinstance(seat_selection, bool):
        raise ValueError("seat_selection must be a boolean.")
    if not isinstance(has_wdc, bool):
        raise ValueError("has_wdc must be a boolean.")
    if not isinstance(is_long_haul, bool):
        raise ValueError("is_long_haul must be a boolean.")

    src_curr = _require_str(currency, "currency").upper()
    tgt_curr = _require_str(target_currency, "target_currency").upper()
    profile_key = _require_str(carrier_profile, "carrier_profile").upper()

    if trip_type is None:
        eff_trip_type = "oneway" if legs == 1 else "roundtrip"
    else:
        eff_trip_type = _require_str(trip_type, "trip_type").lower()
        if eff_trip_type not in VALID_TRIP_TYPES:
            raise ValueError(f"Invalid trip_type '{trip_type}'. Choose from: {', '.join(sorted(VALID_TRIP_TYPES))}.")

    orig_code = _validate_airport_code(origin_airport, "origin")
    dest_code = _validate_airport_code(dest_airport, "destination")

    dataset = load_dataset()
    fx = dataset["metadata"]["approx_fx_to_eur"]
    fx_disclaimer = dataset["metadata"].get("fx_rates_disclaimer", "")
    profiles = dataset["carrier_fee_profiles"]
    airports = dataset["airports"]

    if profile_key not in profiles:
        raise ValueError(
            f"Unknown carrier_profile '{carrier_profile}'. Valid options: {', '.join(sorted(profiles))}."
        )
    prof = profiles[profile_key]
    category = prof["category"]

    # Directions = 1 (oneway) or 2 (roundtrip/openjaw).
    # LCCs charge bags/seats per flight segment (`legs`); Legacy/Charter charge per direction (`directions`).
    directions = 1 if eff_trip_type == "oneway" else 2
    fee_mult = legs if category == "LCC" else directions

    base_fare_eur_exact = to_eur_exact(bf, src_curr, fx) * passengers
    cabin_bag_eur = prof["cabin_bag_eur_per_leg"] * cabin_bags * fee_mult
    bag_10kg_eur = prof.get("checked_10kg_eur_per_leg", prof["checked_20kg_eur_per_leg"]) * bags_10kg * fee_mult
    checked_bag_eur = prof["checked_20kg_eur_per_leg"] * checked_bags * fee_mult
    seat_eur = (prof["seat_selection_eur_per_leg"] * passengers * fee_mult) if seat_selection else 0.0

    # Airport ground transfers scale with trip directions (1 for one-way, 2 for round-trip).
    # Skip origin city transfer when positioning_cost_eur > 0 (positioning delivers passenger directly to hub airport).
    transfer_eur = 0.0
    transfer_min = 0
    airport_notes: list[str] = []

    for role, code in [("origin", orig_code), ("destination", dest_code)]:
        if not code:
            continue
        if role == "origin" and pos_eur > 0:
            airport_notes.append(
                f"Origin city transfer for {code} excluded because positioning_cost_eur (€{pos_eur:.2f}/pax) delivers directly to hub."
            )
            continue
        info = airports.get(code)
        if not info:
            airport_notes.append(
                f"Warning: {role} airport '{code}' is not in airports_hubs.json — ground transfer assumed €0 / 0 min; add manually via --extra-fees-eur if secondary."
            )
            continue
        t_cost = info["transfer_eur"] * passengers * directions
        t_min = info["transfer_min"] * directions
        transfer_eur += t_cost
        transfer_min += t_min
        if info["tier"] == "secondary_lcc":
            served = info.get("serves_city", info["city"])
            airport_notes.append(
                f"Secondary {role} airport {code} ({info['name']} serving {served}): €{t_cost:.2f} & {t_min} min total ground transfer [ESTIMATED]."
            )

    if pos_eur > 0 and checked_bags > 0 and pos_bag_eur == 0:
        airport_notes.append(
            "Warning: positioning_cost_eur > 0 with checked_bags > 0, but positioning_bag_eur is 0 — verify LCC checked-bag fees on the positioning leg!"
        )

    time_value_total_eur = (transfer_min / 60.0) * time_val_eur * passengers
    positioning_total_eur = pos_eur * passengers
    positioning_bag_total_eur = pos_bag_eur * checked_bags * directions

    # Wizz Discount Club analysis (and direct discount if user already owns WDC)
    wdc_analysis: dict[str, Any] | None = None
    wdc_applied_discount_eur = 0.0
    if profile_key == "WIZZAIR":
        avg_leg_fare_eur = (base_fare_eur_exact / passengers) / legs
        wdc_analysis = _compute_wdc_analysis(prof, passengers, legs, checked_bags, avg_leg_fare_eur, has_wdc)
        if has_wdc:
            wdc_applied_discount_eur = wdc_analysis["estimated_trip_discount_eur"]

    non_fare_eur_exact = (
        cabin_bag_eur
        + bag_10kg_eur
        + checked_bag_eur
        + seat_eur
        + transfer_eur
        + positioning_total_eur
        + positioning_bag_total_eur
        + hotel_eur
        + extra_eur
        - wdc_applied_discount_eur
    )
    cash_total_eur_exact = max(0.0, base_fare_eur_exact + non_fare_eur_exact)
    economic_total_eur_exact = cash_total_eur_exact + time_value_total_eur

    # Avoid FX round-trip drift when source == target currency and no EUR add-ons exist
    if src_curr == tgt_curr and abs(non_fare_eur_exact) < 1e-9:
        total_cash_target = round(bf * passengers, 2)
    else:
        total_cash_target = from_eur_rounded(cash_total_eur_exact, tgt_curr, fx)

    if src_curr == tgt_curr and abs(non_fare_eur_exact) < 1e-9 and abs(time_value_total_eur) < 1e-9:
        total_economic_target = total_cash_target
    else:
        total_economic_target = from_eur_rounded(economic_total_eur_exact, tgt_curr, fx)

    per_pax_cash_target = round(total_cash_target / passengers, 2)

    risk = assess_self_transfer_risk(self_transfer_hours, is_long_haul)

    if wdc_analysis and wdc_analysis["worth_buying_now"]:
        wdc_analysis["total_cash_with_wdc_eur"] = round(
            max(0.0, cash_total_eur_exact - wdc_analysis["net_savings_this_trip_eur"]), 2
        )

    return {
        "label": label or f"{profile_key} ({orig_code or '?'}->{dest_code or '?'})",
        "carrier_profile": profile_key,
        "trip_type": eff_trip_type,
        "legs": legs,
        "directions": directions,
        "passengers": passengers,
        "target_currency": tgt_curr,
        "breakdown_eur": {
            "base_fare_total": round(base_fare_eur_exact, 2),
            "cabin_bags_est": round(cabin_bag_eur, 2),
            "bags_10kg_est": round(bag_10kg_eur, 2),
            "checked_bags_est": round(checked_bag_eur, 2),
            "seat_selection_est": round(seat_eur, 2),
            "airport_transfers_est": round(transfer_eur, 2),
            "positioning_transport_total": round(positioning_total_eur, 2),
            "positioning_bags_total": round(positioning_bag_total_eur, 2),
            "overnight_hotel_group": round(hotel_eur, 2),
            "extra_fees_group": round(extra_eur, 2),
            "wdc_member_discount": round(-wdc_applied_discount_eur, 2),
            "time_opportunity_cost": round(time_value_total_eur, 2),
        },
        "total_cash_eur": round(cash_total_eur_exact, 2),
        "total_cash_target": total_cash_target,
        "total_economic_eur": round(economic_total_eur_exact, 2),
        "total_economic_target": total_economic_target,
        "per_passenger_cash_target": per_pax_cash_target,
        "fixed_non_fare_cost_eur": round(non_fare_eur_exact, 2),
        "ground_transfer_minutes_total": transfer_min,
        "self_transfer_risk": risk,
        "wdc_breakeven": wdc_analysis,
        "carrier_rules_note": prof["notes"],
        "airport_notes": airport_notes,
        "pricing_disclaimer": "Ancillary bag/seat fees and airport transfers are [ESTIMATED] from curated carrier/airport profiles unless overridden.",
        "fx_rates_disclaimer": fx_disclaimer,
    }


def _resolve_alias(opt: dict[str, Any], primary: str, alias: str, idx: int, default: Any = None) -> Any:
    has_p = primary in opt
    has_a = alias in opt
    if has_p and has_a:
        if opt[primary] != opt[alias]:
            raise ValueError(
                f"Option #{idx} specifies conflicting values for '{primary}' ({opt[primary]!r}) and '{alias}' ({opt[alias]!r})."
            )
        return opt[primary]
    if has_p:
        return opt[primary]
    if has_a:
        return opt[alias]
    return default


def _parse_compare_option(opt: Any, idx: int, target_currency: str) -> dict[str, Any]:
    if not isinstance(opt, dict):
        raise ValueError(f"Option #{idx} must be a JSON object (got {type(opt).__name__}).")
    unknown = set(opt.keys()) - ALLOWED_OPTION_KEYS
    if unknown:
        raise ValueError(
            f"Option #{idx} has unrecognized key(s): {', '.join(sorted(unknown))}. "
            f"Allowed keys: {', '.join(sorted(ALLOWED_OPTION_KEYS))}."
        )
    if "base_fare" not in opt or opt["base_fare"] is None:
        raise ValueError(f"Option #{idx} is missing required key 'base_fare'.")

    orig = _resolve_alias(opt, "origin_airport", "origin", idx, None)
    dest = _resolve_alias(opt, "dest_airport", "dest", idx, None)
    lh = _resolve_alias(opt, "is_long_haul", "long_haul", idx, False)

    sth = opt.get("self_transfer_hours")
    if sth is not None:
        if isinstance(sth, bool) or not isinstance(sth, (int, float)):
            raise ValueError(f"Option #{idx} has invalid self_transfer_hours {sth!r}: expected number.")

    def non_null(key: str, default: Any) -> Any:
        if key not in opt:
            return default
        if opt[key] is None:
            raise ValueError(f"Option #{idx} key '{key}' cannot be null.")
        return opt[key]

    return calculate_true_cost(
        base_fare=opt["base_fare"],
        currency=non_null("currency", "EUR"),
        target_currency=target_currency,
        carrier_profile=non_null("carrier_profile", "LEGACY_STANDARD"),
        legs=non_null("legs", 2),
        trip_type=opt.get("trip_type"),
        passengers=non_null("passengers", 1),
        cabin_bags=non_null("cabin_bags", 0),
        bags_10kg=non_null("bags_10kg", 0),
        checked_bags=non_null("checked_bags", 0),
        seat_selection=non_null("seat_selection", False),
        has_wdc=non_null("has_wdc", False),
        origin_airport=orig,
        dest_airport=dest,
        positioning_cost_eur=non_null("positioning_cost_eur", 0.0),
        positioning_bag_eur=non_null("positioning_bag_eur", 0.0),
        overnight_hotel_eur=non_null("overnight_hotel_eur", 0.0),
        extra_fees_eur=non_null("extra_fees_eur", 0.0),
        hourly_time_value_eur=non_null("hourly_time_value_eur", 0.0),
        self_transfer_hours=sth,
        is_long_haul=lh,
        label=opt.get("label", f"Option {idx}"),
    )


def compare_options(options: list[dict[str, Any]], target_currency: str = "EUR") -> dict[str, Any]:
    dataset = load_dataset()
    fx = dataset["metadata"]["approx_fx_to_eur"]
    tgt = _require_str(target_currency, "target_currency").upper()
    if tgt not in fx:
        raise ValueError(f"Unsupported target_currency '{tgt}'. Supported: {', '.join(sorted(fx))}.")
    if not isinstance(options, list) or not options:
        raise ValueError("options must be a non-empty list of itinerary dicts.")

    results = [_parse_compare_option(opt, idx, tgt) for idx, opt in enumerate(options, 1)]

    # Ranking: DO_NOT_BOOK is always last; HIGH_RISK incurs a €25 risk-adjusted penalty so
    # razor-thin savings don't let a risky self-transfer beat a protected single ticket.
    def sort_key(item: dict[str, Any]) -> tuple[int, float, int]:
        rating = item["self_transfer_risk"]["rating"]
        unbookable = 1 if rating == "DO_NOT_BOOK" else 0
        risk_penalty = 25.0 if rating == "HIGH_RISK" else 0.0
        return (unbookable, item["total_economic_eur"] + risk_penalty, RISK_ORDER[rating])

    ranked = sorted(results, key=sort_key)
    return {
        "target_currency": tgt,
        "ranking_policy": "Bookable options ranked by risk-adjusted door-to-door economic total (+€25 tie-break penalty on HIGH_RISK); DO_NOT_BOOK always demoted to bottom.",
        "fx_rates_disclaimer": dataset["metadata"].get("fx_rates_disclaimer", ""),
        "ranked_options": ranked,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Compute door-to-door True Total Cost, WDC breakeven, and self-transfer risk.",
        epilog=(
            "JSON schema for --compare-json (pass '-' to read from stdin): "
            "array of objects with required 'base_fare' and optional keys: "
            "label, currency, carrier_profile, legs, trip_type (oneway|roundtrip|openjaw), passengers, "
            "cabin_bags, bags_10kg, checked_bags, seat_selection, has_wdc, origin/origin_airport, "
            "dest/dest_airport, positioning_cost_eur (per pax), positioning_bag_eur (per bag/dir), "
            "overnight_hotel_eur (group total), extra_fees_eur (group total), hourly_time_value_eur, "
            "self_transfer_hours, long_haul/is_long_haul."
        ),
    )
    p.add_argument("--compare-json", help="Path to JSON array of itinerary option dicts, or '-' to read from stdin")
    p.add_argument("--base-fare", type=float, help="Headline ticket price per passenger (use 0 for fixed non-fare fee audit)")
    p.add_argument("--currency", default="EUR", help="Currency of base fare")
    p.add_argument("--target-currency", default="EUR", help="Output currency")
    p.add_argument("--carrier-profile", default="LEGACY_STANDARD", help="Carrier profile from airports_hubs.json")
    p.add_argument("--legs", type=int, default=2, help="Number of flight segments (e.g., 1=OW direct, 2=RT direct, 4=RT 1-stop)")
    p.add_argument("--trip-type", choices=sorted(VALID_TRIP_TYPES), help="Trip directionality: oneway, roundtrip, openjaw (default inferred from --legs)")
    p.add_argument("--passengers", type=int, default=1)
    p.add_argument("--cabin-bags", type=int, default=0, help="Total paid overhead cabin bags across group")
    p.add_argument("--bags-10kg", type=int, default=0, help="Total 10 kg checked bags across group (LCCs)")
    p.add_argument("--checked-bags", type=int, default=0, help="Total 20-23 kg checked bags across group")
    p.add_argument("--seat-selection", action="store_true")
    p.add_argument("--has-wdc", action="store_true", help="Traveler already holds Wizz Discount Club (applies discount to cash total)")
    p.add_argument("--origin", help="Origin IATA airport code")
    p.add_argument("--dest", help="Destination IATA airport code")
    p.add_argument("--positioning-cost-eur", type=float, default=0.0, help="Positioning transport cost PER PASSENGER (EUR)")
    p.add_argument("--positioning-bag-eur", type=float, default=0.0, help="Positioning LCC bag fee per checked bag per direction (EUR)")
    p.add_argument("--overnight-hotel-eur", type=float, default=0.0, help="Total overnight positioning hotel cost for group (EUR)")
    p.add_argument("--extra-fees-eur", type=float, default=0.0, help="Total extra OTA/payment/visa fees for group (EUR)")
    p.add_argument("--hourly-time-value-eur", type=float, default=0.0, help="Optional opportunity value of 1 hour of ground transfer per pax")
    p.add_argument("--self-transfer-hours", type=float, help="Self-transfer buffer hours (omit for protected single ticket)")
    p.add_argument("--long-haul", action="store_true", help="Apply stricter long-haul self-transfer thresholds")
    p.add_argument("--label", help="Human-readable label for this itinerary")
    p.add_argument("--json", action="store_true", help="Emit structured JSON")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.compare_json:
            if args.compare_json == "-":
                options = json.load(sys.stdin)
            else:
                with Path(args.compare_json).open("r", encoding="utf-8") as fh:
                    options = json.load(fh)
            out = compare_options(options, target_currency=args.target_currency)
        else:
            if args.base_fare is None:
                raise ValueError("Provide either --base-fare or --compare-json.")
            out = calculate_true_cost(
                base_fare=args.base_fare,
                currency=args.currency,
                target_currency=args.target_currency,
                carrier_profile=args.carrier_profile,
                legs=args.legs,
                trip_type=args.trip_type,
                passengers=args.passengers,
                cabin_bags=args.cabin_bags,
                bags_10kg=args.bags_10kg,
                checked_bags=args.checked_bags,
                seat_selection=args.seat_selection,
                has_wdc=args.has_wdc,
                origin_airport=args.origin,
                dest_airport=args.dest,
                positioning_cost_eur=args.positioning_cost_eur,
                positioning_bag_eur=args.positioning_bag_eur,
                overnight_hotel_eur=args.overnight_hotel_eur,
                extra_fees_eur=args.extra_fees_eur,
                hourly_time_value_eur=args.hourly_time_value_eur,
                self_transfer_hours=args.self_transfer_hours,
                is_long_haul=args.long_haul,
                label=args.label,
            )
    except (ValueError, TypeError, OSError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        if "ranked_options" in out:
            print(f"=== RANKED DOOR-TO-DOOR FLIGHT COMPARISON ({out['target_currency']}) ===")
            for i, item in enumerate(out["ranked_options"], 1):
                risk = item["self_transfer_risk"]["rating"]
                econ_part = (
                    f" | Economic: {item['total_economic_target']} {out['target_currency']}"
                    if item["total_economic_target"] != item["total_cash_target"]
                    else ""
                )
                print(
                    f"{i}. {item['label']}: {item['total_cash_target']} {out['target_currency']} cash "
                    f"(€{item['total_cash_eur']} EUR){econ_part} | Transfer: {item['ground_transfer_minutes_total']}m | Risk: {risk}"
                )
        else:
            print(f"=== TRUE TOTAL COST: {out['label']} ===")
            print(
                f"Cash Total: {out['total_cash_target']} {out['target_currency']} (€{out['total_cash_eur']} EUR) "
                f"| Per pax: {out['per_passenger_cash_target']} {out['target_currency']}"
            )
            if out["total_economic_target"] != out["total_cash_target"]:
                print(f"Economic Total (incl. transfer time): {out['total_economic_target']} {out['target_currency']}")
            print(f"Breakdown (EUR): {out['breakdown_eur']}")
            print(f"Self-Transfer Risk: {out['self_transfer_risk']['rating']} — {out['self_transfer_risk']['advice']}")
            if out["wdc_breakeven"]:
                print(f"Wizz Discount Club: {out['wdc_breakeven']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
