#!/usr/bin/env python3
"""Classify a flight search request and emit optimal search strategy, catchment expansion, and positioning hubs.

Zero external dependencies (Python 3.10+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

ASSETS_PATH = Path(__file__).resolve().parent.parent / "assets" / "airports_hubs.json"

EUROPEAN_ORIGIN_REGIONS = {"EUROPE", "EUROPE_LEISURE", "EUROPE_MENA"}
EU_SHORT_MEDIUM_DEST_REGIONS = {"EUROPE", "EUROPE_LEISURE", "EUROPE_MENA", "MENA_CHARTER"}
GULF_LCC_CORRIDOR_MAX_KM = 4500.0
CHARTER_ELIGIBLE_REGIONS = {"EUROPE_LEISURE", "MENA_CHARTER", "EXOTIC_CHARTER", "LONG_HAUL_CHARTER"}
EXOTIC_CHARTER_REGIONS = {"EXOTIC_CHARTER", "LONG_HAUL_CHARTER"}
EGYPT_CHARTER_AIRPORTS = {"HRG", "SSH", "RMF"}
SHORT_HAUL_MAX_KM = 3800.0
LAST_MINUTE_CHARTER_DAYS = 14
VALID_BAGGAGE = {"personal", "cabin", "checked"}
VALID_CABINS = {"economy", "premium_economy", "business", "first"}
PREMIUM_CABINS = {"premium_economy", "business", "first"}


def load_dataset() -> dict[str, Any]:
    with ASSETS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    a = min(1.0, max(0.0, a))
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a))), 1)


def parse_iso_date(value: str, field_name: str) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"Invalid {field_name} '{value}': expected YYYY-MM-DD.") from exc


def resolve_codes(raw: str, dataset: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Resolve IATA airport codes, IATA city codes, metro clusters, or regional aliases."""
    city_aliases = dataset.get("city_code_aliases", {})
    metro_clusters = dataset.get("metro_clusters", {})
    regional_aliases = dataset.get("regional_aliases", {})
    airports = dataset["airports"]
    warnings: list[str] = []
    resolved: list[str] = []

    tokens = [t.strip().upper() for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("Airport/cluster input cannot be empty.")

    for token in tokens:
        if token in {"ANYWHERE", "EVERYWHERE", "ANY"}:
            resolved.append("ANYWHERE")
        elif token in city_aliases:
            resolved.extend(city_aliases[token])
        elif token in metro_clusters:
            resolved.extend(metro_clusters[token])
        elif token in regional_aliases:
            resolved.extend(regional_aliases[token])
        elif len(token) == 3 and token.isalpha():
            resolved.append(token)
            if token not in airports:
                warnings.append(
                    f"Airport '{token}' not in curated dataset; distance/region metadata unavailable."
                )
        else:
            known_aliases = sorted(set(city_aliases) | set(metro_clusters) | set(regional_aliases))
            raise ValueError(
                f"Unrecognized airport or alias '{token}'. Use 3-letter IATA codes or aliases ({', '.join(known_aliases[:15])}, ...)."
            )

    deduped = list(dict.fromkeys(resolved))
    if "ANYWHERE" in deduped and len(deduped) > 1:
        raise ValueError("Cannot mix ANYWHERE with specific airport or region codes.")
    return deduped, warnings


def expand_metro_catchment(codes: list[str], dataset: dict[str, Any]) -> list[str]:
    """Expand single airports ONLY within their immediate metropolitan cluster (never cross-country macro-regions)."""
    metro_clusters = dataset.get("metro_clusters", {})
    expanded = list(codes)
    for code in codes:
        for members in metro_clusters.values():
            if code in members:
                for member in members:
                    if member not in expanded:
                        expanded.append(member)
    return expanded


def classify_trip(
    origin_raw: str,
    dest_raw: str,
    depart_str: str | None = None,
    return_str: str | None = None,
    stay_min: int | None = None,
    stay_max: int | None = None,
    flex_days: int = 0,
    baggage: str = "personal",
    cabin: str = "economy",
    dest_region_override: str | None = None,
    distance_km_override: float | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    if baggage not in VALID_BAGGAGE:
        raise ValueError(f"Invalid baggage '{baggage}'. Must be one of {sorted(VALID_BAGGAGE)}.")
    if cabin not in VALID_CABINS:
        raise ValueError(f"Invalid cabin '{cabin}'. Must be one of {sorted(VALID_CABINS)}.")
    if flex_days < 0:
        raise ValueError("flex_days cannot be negative.")
    if stay_min is not None and stay_min < 0:
        raise ValueError("stay_min cannot be negative.")
    if stay_max is not None and stay_max < 0:
        raise ValueError("stay_max cannot be negative.")
    if stay_min is not None and stay_max is not None and stay_max < stay_min:
        raise ValueError("stay_max cannot be smaller than stay_min.")
    if distance_km_override is not None and (not math.isfinite(distance_km_override) or distance_km_override < 0):
        raise ValueError("distance_km_override must be a finite non-negative number.")

    dataset = load_dataset()
    airports = dataset["airports"]
    charter_dests = set(dataset["charter_destinations"])
    pos_hubs_map = dataset["positioning_hubs_by_destination_region"]
    biz_pos_hubs = dataset.get("business_positioning_hubs", [])

    origins, warnings = resolve_codes(origin_raw, dataset)
    dests, dest_warnings = resolve_codes(dest_raw, dataset)
    warnings.extend(dest_warnings)

    if "ANYWHERE" in origins:
        raise ValueError("Origin cannot be ANYWHERE; specify at least one departure airport or cluster.")
    if set(origins) == set(dests):
        raise ValueError(f"Origin and destination cannot be identical ({', '.join(origins)}).")

    dep_date = parse_iso_date(depart_str, "depart") if depart_str else None
    ret_date = parse_iso_date(return_str, "return") if return_str else None
    if dep_date and ret_date and ret_date < dep_date:
        raise ValueError(f"Return date {ret_date} cannot be earlier than departure date {dep_date}.")

    ref_today = today or date.today()
    days_until_departure = (dep_date - ref_today).days if dep_date else None
    if days_until_departure is not None and days_until_departure < 0:
        warnings.append(f"Departure date {dep_date} is in the past relative to {ref_today}.")

    inferred_stay: int | None = None
    if dep_date and ret_date:
        inferred_stay = (ret_date - dep_date).days
    elif stay_min is not None and stay_max is not None:
        inferred_stay = (stay_min + stay_max) // 2
    elif stay_min is not None:
        inferred_stay = stay_min
    elif stay_max is not None:
        inferred_stay = stay_max

    distances: list[float] = []
    dest_regions: set[str] = set()
    origin_regions: set[str] = set()

    known_regions = {a["region"] for a in airports.values()}
    for o in origins:
        if o in airports:
            origin_regions.add(airports[o]["region"])
    if dest_region_override:
        norm_reg = dest_region_override.strip().upper()
        if norm_reg not in known_regions:
            raise ValueError(
                f"Unknown dest_region_override '{dest_region_override}'. Valid regions: {', '.join(sorted(known_regions))}."
            )
        dest_regions.add(norm_reg)
    for d in dests:
        if d in airports:
            dest_regions.add(airports[d]["region"])
            for o in origins:
                if o in airports:
                    distances.append(
                        haversine_km(
                            airports[o]["lat"],
                            airports[o]["lon"],
                            airports[d]["lat"],
                            airports[d]["lon"],
                        )
                    )

    if distance_km_override is not None:
        avg_distance_km: float | None = round(distance_km_override, 1)
        max_distance_km: float | None = round(distance_km_override, 1)
    else:
        avg_distance_km = round(sum(distances) / len(distances), 1) if distances else None
        max_distance_km = max(distances) if distances else None

    is_anywhere = dests == ["ANYWHERE"]
    is_one_way = dep_date is not None and ret_date is None and stay_min is None and stay_max is None
    is_last_minute = days_until_departure is not None and 0 <= days_until_departure <= LAST_MINUTE_CHARTER_DAYS
    is_charter_cycle_stay = inferred_stay is not None and 6 <= inferred_stay <= 15

    origin_known = bool(origin_regions)
    dest_known = is_anywhere or bool(dest_regions) or (distance_km_override is not None)
    origin_in_europe = bool(origin_regions & EUROPEAN_ORIGIN_REGIONS)

    is_charter_dest = any(d in charter_dests for d in dests) or bool(dest_regions & CHARTER_ELIGIBLE_REGIONS)
    is_exotic_charter = bool(dest_regions & EXOTIC_CHARTER_REGIONS)

    modes: list[str] = []

    if not origin_known or not dest_known:
        # Never silently default unknown airports (e.g. unmapped long-haul) into EUROPE_SHORT_HAUL!
        modes.append("UNKNOWN_ROUTE")
        warnings.append(
            "One or more airports are outside the curated dataset; verify distance and pass --dest-region or --distance-km if needed. Both short-haul and long-haul playbooks are flagged."
        )
    elif is_anywhere:
        if origin_in_europe:
            modes.append("EUROPE_SHORT_HAUL")
            if is_last_minute or is_charter_cycle_stay:
                modes.append("CHARTER_CANDIDATE")
        else:
            modes.append("REGIONAL_SHORT_HAUL")
    elif origin_in_europe:
        # European leisure (Canaries/Madeira/Greece/Turkey) and near-MENA resorts stay EUROPE_SHORT_HAUL.
        # Unmapped destinations with explicit --distance-km <= 3800 km also stay EUROPE_SHORT_HAUL.
        is_eu_short_medium = (
            bool(dest_regions) and dest_regions.issubset(EU_SHORT_MEDIUM_DEST_REGIONS)
        ) or (
            not dest_regions and max_distance_km is not None and max_distance_km <= SHORT_HAUL_MAX_KM
        )
        if is_eu_short_medium:
            modes.append("EUROPE_SHORT_HAUL")
            if is_charter_dest:
                modes.append("CHARTER_CANDIDATE")
        else:
            modes.append("LONG_HAUL")
            # Gulf MENA corridors (DXB/AUH/DOH/JED/RUH) are LONG_HAUL (for Emirates/QR/EY, ITA Matrix,
            # MENA positioning hubs, and UK APD), AND add EUROPE_SHORT_HAUL as secondary mode in Economy
            # or within 4500 km (e.g. WAW/BUD/KTW -> AUH/DXB Wizz Air & Pegasus LCC competition).
            if dest_regions == {"MENA"} and (
                cabin == "economy" or (max_distance_km is not None and max_distance_km <= GULF_LCC_CORRIDOR_MAX_KM)
            ):
                modes.append("EUROPE_SHORT_HAUL")
            if is_charter_dest or is_exotic_charter:
                modes.append("CHARTER_CANDIDATE")
    else:
        # Non-European origin: never trigger European AZair or Polish charter portals!
        same_region = bool(origin_regions and dest_regions and origin_regions == dest_regions)
        if (max_distance_km is not None and max_distance_km <= SHORT_HAUL_MAX_KM) or (
            max_distance_km is None and same_region
        ):
            modes.append("REGIONAL_SHORT_HAUL")
        else:
            modes.append("LONG_HAUL")

    is_long_haul = "LONG_HAUL" in modes

    # Positioning hub strategy:
    # - Economy: triggered for EU non-mega-hub origins on long-haul
    # - Premium cabins (Business/First/Premium Economy): ALWAYS triggered in Europe (even from LHR/FRA/ZRH!)
    any_origin_mega = any(airports.get(o, {}).get("tier") == "mega_hub" for o in origins)
    positioning_hubs: list[str] = []
    if is_long_haul and origin_in_europe and (not any_origin_mega or cabin in PREMIUM_CABINS):
        modes.append("HYBRID_POSITIONING")
        if cabin in PREMIUM_CABINS:
            positioning_hubs = [h for h in biz_pos_hubs if h not in origins][:8]
        else:
            for reg in sorted(dest_regions):
                for hub in pos_hubs_map.get(reg, []):
                    if hub not in origins and hub not in positioning_hubs:
                        positioning_hubs.append(hub)
            if not positioning_hubs:
                positioning_hubs = [h for h in ["FRA", "BER", "VIE", "AMS", "IST", "FCO", "MAD"] if h not in origins]
            positioning_hubs = positioning_hubs[:8]

    # Secondary airport warnings (using accurate serves_city when applicable)
    secondary_flags: list[dict[str, Any]] = []
    for code in origins + [d for d in dests if d != "ANYWHERE"]:
        info = airports.get(code)
        if info and info.get("tier") == "secondary_lcc":
            served = info.get("serves_city", info["city"])
            secondary_flags.append(
                {
                    "airport": code,
                    "name": info["name"],
                    "serves_city": served,
                    "approx_transfer_eur_oneway": info["transfer_eur"],
                    "approx_transfer_min_oneway": info["transfer_min"],
                    "warning": f"{code} ({info['name']}) is a secondary LCC airport serving {served} — add ~€{info['transfer_eur']} & {info['transfer_min']} min one-way ground transfer before comparing to main hub.",
                }
            )

    # UK APD warning if originating long-haul from UK APD hubs
    uk_apd_warning = is_long_haul and any(airports.get(o, {}).get("uk_apd_hub") for o in origins)

    # Prioritized engine stack & progressive-disclosure reference files
    search_stack: list[dict[str, str]] = []
    references_to_read: list[str] = []

    if "EUROPE_SHORT_HAUL" in modes or "UNKNOWN_ROUTE" in modes:
        references_to_read.append("references/europe-short-haul.md")
        search_stack.extend(
            [
                {"engine": "AZair", "role": "Primary flexible-date, multi-airport & LCC virtual-interline discovery (Ryanair/Wizz Air/easyJet/Volotea)"},
                {"engine": "Skyscanner", "role": "Whole-month / Everywhere discovery & hybrid LCC + regional carriers (re-price direct on airline)"},
                {"engine": "Google Flights", "role": "Calendar price grid, price history check, baggage-inclusive legacy carrier comparison"},
                {"engine": "Kiwi.com", "role": "Self-transfer / Nomad route discovery ONLY — book individual legs directly with airlines"},
            ]
        )

    if "REGIONAL_SHORT_HAUL" in modes:
        search_stack.extend(
            [
                {"engine": "Google Flights", "role": "Primary regional calendar grid, price history & direct airline booking handoff"},
                {"engine": "Skyscanner", "role": "Regional LCC & whole-month / Everywhere discovery (book direct on airline)"},
                {"engine": "Kayak / Momondo", "role": "Regional carrier cross-check (incl. Southwest/regional LCC direct check where excluded)"},
            ]
        )

    if "LONG_HAUL" in modes or "UNKNOWN_ROUTE" in modes:
        references_to_read.append("references/long-haul.md")
        search_stack.extend(
            [
                {"engine": "Google Flights", "role": "Multi-airport calendar sweep, date grid, open-jaw & multi-city baseline"},
                {"engine": "ITA Matrix v5", "role": "Surgical alliance/carrier/routing-code/fare-bucket hunting across multi-airport catchment"},
                {"engine": "Kayak / Momondo", "role": "Cross-check consolidator/OTA fare divergence (apply OTA vs Direct safety rule)"},
                {"engine": "Airline Direct + Stopover Portals", "role": "Verify Basic vs Standard bags, free/subsidized stopovers (TK/FI/TP/QR/IB/EY/CA), Chinese EU-Asia fares"},
            ]
        )

    if "CHARTER_CANDIDATE" in modes:
        references_to_read.append("references/charters.md")
        charter_note = (
            "HIGH PRIORITY (last-minute drop window <=14 days — check unsold charter dumps daily!)"
            if is_last_minute
            else "Check 7/10/11/14-day charter rotations + flight-only vs cheap package arbitrage (Wakacje.pl/Rainbow/TUI/Itaka/L'TUR/Cedok)"
        )
        search_stack.append(
            {
                "engine": "Charter Portals (Rainbow r.pl / TUI / Itaka / Wakacje.pl / L'TUR / Cedok)",
                "role": charter_note,
            }
        )

    references_to_read.append("references/booking-safety.md")
    references_to_read = list(dict.fromkeys(references_to_read))

    # Build tactical directives
    tactics: list[str] = []
    if "EUROPE_SHORT_HAUL" in modes:
        tactics.append("Split outbound/return across different LCCs (zero round-trip penalty on Ryanair/Wizz/easyJet; on Wizz Air, book two one-ways in each departure country's native currency).")
        if max_distance_km is not None and max_distance_km < 600:
            tactics.append("Short corridor (<600 km): compare door-to-door rail (PKP Intercity / DB / Eurostar / Frecciarossa) against flying once airport transfers & security time are added.")
        if baggage in {"cabin", "checked"}:
            tactics.append(
                f"Baggage='{baggage}': LCC headline fares exclude overhead/checked bags — ALWAYS run true_cost.py against legacy carriers (LOT/LH/AF/KL/BA) and charters."
            )
    if is_long_haul:
        tactics.append("Compare round-trip vs open-jaw (e.g., arrive city A, depart city B) and test Saturday-night minimum stay (Cat 6) — often cuts legacy fares 30-60%.")
        if "ASIA" in dest_regions and origin_in_europe:
            tactics.append("Europe->Asia lever: check Mainland Chinese carriers (CA/MU/CZ/HU/3U/MF) — often 40-60% cheaper with free transit hotels (verify CCC powerbank & roaming eSIM caveats).")
        if is_one_way:
            tactics.append("One-way long-haul alert: legacy one-ways often cost 70-150% of a round-trip! Check long-haul LCCs (Norse Atlantic, Condor, French bee, LEVEL, ZIPAIR, Scoot) and one-way charters.")
        if cabin in PREMIUM_CABINS:
            if positioning_hubs:
                tactics.append(
                    f"Premium cabin ({cabin}) arbitrage: positioning to {', '.join(positioning_hubs[:6])} frequently cuts Business/Premium fares by 30-55%."
                )
            else:
                tactics.append(
                    f"Premium cabin ({cabin}) lever: compare nearby competitive international gateways, open-jaw itineraries, and ITA Matrix fare buckets."
                )
        if uk_apd_warning:
            tactics.append("UK APD trap: originating a separate long-haul ticket from LHR/LGW/MAN triggers ~£90+ Economy / £200-£224+ Business UK Air Passenger Duty — test positioning to DUB (€0 APD + US Preclearance), AMS, ARN, or OSL!")
        if baggage == "checked":
            tactics.append("Watch for Basic Economy / Light fares on transatlantic & EU-Asia legacy carriers (0 checked bags; ~€60-€90/direction penalty).")
    if "HYBRID_POSITIONING" in modes:
        tactics.append(
            f"Test positioning from {', '.join(origins)} to hubs {', '.join(positioning_hubs[:6])} (check Deutsche Bahn Rail&Fly / PKP Intercity SuperPromo as well as LCCs) — REQUIRE >=6h or overnight buffer before long-haul self-transfer!"
        )
    if "CHARTER_CANDIDATE" in modes:
        tactics.append("Search 7/10/11/14-day cycles on Rainbow (r.pl/bilety-czarterowe), TUI (tui.pl/tanie-bilety-lotnicze), Itaka (itaka.pl/bilety-lotnicze/), L'TUR (DE), and Cedok (CZ for South Poland).")
        tactics.append("Check Charter Package Arbitrage on Wakacje.pl/Rainbow/TUI/Itaka: a 7-day charter + basic hotel package often costs LESS than flight-only.")
        if is_exotic_charter:
            tactics.append("Exotic charter alert: distinguish true nonstop LOT 787 Dreamliner charters (20 kg bag, paid Premium/Business upgrades) from narrowbody 737 MAX charters (Enter Air/Smartwings — often 1h fuel stop + 15-16 kg checked bag cap!).")
        if any(d in EGYPT_CHARTER_AIRPORTS for d in dests):
            tactics.append("EGYPT ECAA TRAP: Never blindly mix scheduled arrival + charter return or stay >28 days on mixed Egypt resort tickets (HRG/SSH/RMF) — ECAA rules require matching return ticket, same airport, and <=28 days on mixed carriers or risk denied boarding!")
    if flex_days == 0 and dep_date and not is_anywhere:
        tactics.append("Dates are fixed (flex=0): still scan +/- 1-2 days on Google Flights/AZair to flag large savings if traveler has hidden flexibility.")

    return {
        "primary_mode": modes[0],
        "modes": modes,
        "origins": origins,
        "expanded_origin_catchment": expand_metro_catchment(origins, dataset),
        "destinations": dests,
        "expanded_destination_catchment": dests if is_anywhere else expand_metro_catchment(dests, dataset),
        "great_circle_km": {"avg": avg_distance_km, "max": max_distance_km},
        "trip_context": {
            "depart": depart_str,
            "return": return_str,
            "days_until_departure": days_until_departure,
            "inferred_stay_days": inferred_stay,
            "flex_days": flex_days,
            "baggage": baggage,
            "cabin": cabin,
            "is_one_way": is_one_way,
            "is_last_minute_charter_window": is_last_minute,
            "is_charter_rotation_length": is_charter_cycle_stay,
            "uk_apd_warning": uk_apd_warning,
        },
        "positioning_hub_candidates": positioning_hubs,
        "secondary_airport_warnings": secondary_flags,
        "recommended_search_stack": search_stack,
        "references_to_read": references_to_read,
        "tactical_directives": tactics,
        "warnings": warnings,
    }


def format_text(result: dict[str, Any]) -> str:
    lines = [
        f"=== FLIGHT ROUTE CLASSIFICATION: {result['primary_mode']} ===",
        f"Active Modes: {', '.join(result['modes'])}",
        f"Origins: {', '.join(result['origins'])}  (Metro catchment: {', '.join(result['expanded_origin_catchment'])})",
        f"Destinations: {', '.join(result['destinations'])}  (Metro catchment: {', '.join(result['expanded_destination_catchment'])})",
    ]
    if result["great_circle_km"]["max"] is not None:
        lines.append(
            f"Distance: avg {result['great_circle_km']['avg']} km / max {result['great_circle_km']['max']} km"
        )
    if result["positioning_hub_candidates"]:
        lines.append(f"Positioning Hubs to Test: {', '.join(result['positioning_hub_candidates'])}")
    lines.append("\nRecommended Search Stack:")
    for idx, item in enumerate(result["recommended_search_stack"], 1):
        lines.append(f"  {idx}. {item['engine']}: {item['role']}")
    lines.append("\nReferences to Load:")
    for ref in result["references_to_read"]:
        lines.append(f"  - {ref}")
    lines.append("\nTactical Directives:")
    for tactic in result["tactical_directives"]:
        lines.append(f"  * {tactic}")
    if result["secondary_airport_warnings"]:
        lines.append("\nSecondary Airport Alerts:")
        for flag in result["secondary_airport_warnings"]:
            lines.append(
                f"  ! {flag['airport']} ({flag['name']}): ~€{flag['approx_transfer_eur_oneway']} & {flag['approx_transfer_min_oneway']} min one-way to {flag['serves_city']}"
            )
    if result["warnings"]:
        lines.append("\nWarnings:")
        for w in result["warnings"]:
            lines.append(f"  [!] {w}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Classify a flight search into Europe Short-Haul, Regional Short-Haul, Long-Haul, Charter, and/or Hybrid Positioning modes."
    )
    p.add_argument("--origin", required=True, help="Origin IATA code(s), city code, metro cluster, or regional alias (e.g., WAW, WARSAW, ALL_POLAND)")
    p.add_argument("--dest", required=True, help="Destination IATA code(s), city code (TYO/LON), regional alias (CANARIES/JAPAN), or ANYWHERE")
    p.add_argument("--depart", help="Earliest/exact departure date (YYYY-MM-DD)")
    p.add_argument("--return-date", dest="return_date", help="Latest/exact return date (YYYY-MM-DD)")
    p.add_argument("--stay-min", type=int, help="Minimum stay in days (for flexible searches)")
    p.add_argument("--stay-max", type=int, help="Maximum stay in days (for flexible searches)")
    p.add_argument("--flex-days", type=int, default=0, help="Date flexibility (+/- days)")
    p.add_argument("--baggage", choices=sorted(VALID_BAGGAGE), default="personal", help="Required baggage tier")
    p.add_argument("--cabin", choices=sorted(VALID_CABINS), default="economy", help="Target cabin class")
    p.add_argument("--dest-region", help="Optional destination region override for unmapped airports (e.g., ASIA, EUROPE, NORTH_AMERICA)")
    p.add_argument("--distance-km", type=float, help="Optional approximate great-circle distance override (km) for unmapped airports")
    p.add_argument("--json", action="store_true", help="Output structured JSON")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = classify_trip(
            origin_raw=args.origin,
            dest_raw=args.dest,
            depart_str=args.depart,
            return_str=args.return_date,
            stay_min=args.stay_min,
            stay_max=args.stay_max,
            flex_days=args.flex_days,
            baggage=args.baggage,
            cabin=args.cabin,
            dest_region_override=args.dest_region,
            distance_km_override=args.distance_km,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
