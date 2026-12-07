#!/usr/bin/env python3
"""Generate deterministic, verified flight search deep-links across AZair, Google Flights (tfs protobuf),
Skyscanner (exact + whole-month), Kiwi.com (discovery only), Kayak, Momondo, ITA Matrix v5 specs,
and Polish/European charter portals.

Zero external dependencies (Python 3.10+ stdlib only).
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import urllib.parse
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

ASSETS_PATH = Path(__file__).resolve().parent.parent / "assets" / "airports_hubs.json"

SEAT_ENUM = {
    "economy": 1,
    "premium_economy": 2,
    "business": 3,
    "first": 4,
}

SKYSCANNER_CABIN = {
    "economy": "economy",
    "premium_economy": "premiumeconomy",
    "business": "business",
    "first": "first",
}

KIWI_CABIN = {
    "economy": "M",
    "premium_economy": "W",
    "business": "C",
    "first": "F",
}

KAYAK_CABIN_SLUG = {
    "economy": "",
    "premium_economy": "/premium",
    "business": "/business",
    "first": "/first",
}

ALLIANCE_MAP = {
    "star": ("star-alliance", "STAR_ALLIANCE"),
    "star-alliance": ("star-alliance", "STAR_ALLIANCE"),
    "oneworld": ("oneworld", "ONEWORLD"),
    "skyteam": ("skyteam", "SKYTEAM"),
}

VALID_MODES = {"ALL", "EUROPE_SHORT_HAUL", "REGIONAL_SHORT_HAUL", "LONG_HAUL", "CHARTER_CANDIDATE", "UNKNOWN_ROUTE"}

CHARTER_PORTALS = [
    {
        "name": "Rainbow Tours (PL) — Bilety Czarterowe",
        "region": "PL",
        "url": "https://r.pl/bilety-czarterowe",
        "notes": "Top Polish flight-only charter inventory incl. nonstop LOT 787 Dreamliner exotic charters. Check 7/10/11/14-day cycles.",
    },
    {
        "name": "TUI Poland — Tanie Bilety Lotnicze / Czartery",
        "region": "PL",
        "url": "https://www.tui.pl/tanie-bilety-lotnicze",
        "notes": "Strong regional departures (WAW/KTW/GDN/POZ/WRO/KRK/RZE). Verify checked-bag inclusion on flight-only tariffs.",
    },
    {
        "name": "Itaka (PL) — Bilety Lotnicze / Czartery",
        "region": "PL",
        "url": "https://www.itaka.pl/bilety-lotnicze/",
        "notes": "Strong Canaries, Madeira, Greece, Egypt, Cape Verde, Zanzibar, Madagascar, Oman, Sri Lanka charters.",
    },
    {
        "name": "Wakacje.pl (PL) — Charter Package Arbitrage Aggregator",
        "region": "PL",
        "url": "https://www.wakacje.pl/",
        "notes": "Compare 7-day charter + basic hotel packages against flight-only prices (packages frequently undercut flight-only!).",
    },
    {
        "name": "Anex Tour (PL) — Leisure Charters & Packages",
        "region": "PL",
        "url": "https://anextour.com.pl/",
        "notes": "Additional Polish charter inventory (Turkey, Egypt, Greece, Spain, Thailand).",
    },
    {
        "name": "Fly.pl (PL) — Charter & Tour Aggregator",
        "region": "PL",
        "url": "https://fly.pl/",
        "notes": "Multi-operator Polish leisure/package search for package arbitrage checks.",
    },
    {
        "name": "Cedok (CZ) — Czech Charters & 787 Dreamliners (PRG/BRQ/OSR)",
        "region": "CZ/CEE",
        "url": "https://www.cedok.cz/",
        "notes": "Major option for Southern Poland (KRK/KTW/WRO -> OSR/BRQ/PRG), including LOT 787 exotic charters.",
    },
    {
        "name": "L'TUR (DE) — Last-Minute Charter Flights",
        "region": "DE/EU",
        "url": "https://www.ltur.com/de/flug",
        "notes": "Top German last-minute charter consolidator (BER/FRA/MUC/DUS/HAM/LEJ/DRS — rail-accessible from Western Poland).",
    },
    {
        "name": "TUI fly (DE/EU) — Direct Leisure Carrier",
        "region": "DE/EU",
        "url": "https://www.tuifly.com/en/home/search",
        "notes": "Direct European leisure flights from Germany/Benelux.",
    },
    {
        "name": "TUI UK — Flight-Only Charters",
        "region": "UK",
        "url": "https://www.tui.co.uk/flight/",
        "notes": "UK leisure + long-haul Caribbean/Mexico charter seats.",
    },
    {
        "name": "Fly4Free (PL) — Charter Seat Dump & Error Fare Alerts",
        "region": "PL/EU",
        "url": "https://www.fly4free.pl/",
        "notes": "Fastest tracker for sudden Polish charter price crashes (299-699 PLN EU / 1500-2500 PLN exotic RT).",
    },
    {
        "name": "WakacyjniPiraci (PL) — Charter & Package Arbitrage Alerts",
        "region": "PL/EU",
        "url": "https://www.wakacyjnipiraci.pl/",
        "notes": "Spots flight+hotel charter packages priced below standalone airfare.",
    },
    {
        "name": "Travel-Dealz (EU) — Long-Haul & Premium Fare Deals",
        "region": "EU",
        "url": "https://travel-dealz.com/",
        "notes": "High-signal European departure deals across Economy, Premium Economy, and Business.",
    },
]


def load_dataset() -> dict[str, Any]:
    with ASSETS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_airport_tokens(raw: str, dataset: dict[str, Any], allow_anywhere: bool = False) -> list[str]:
    """Resolve IATA airport codes, IATA city codes, metro clusters, or regional aliases."""
    city_aliases = dataset.get("city_code_aliases", {})
    metro_clusters = dataset.get("metro_clusters", {})
    regional_aliases = dataset.get("regional_aliases", {})

    tokens = [t.strip().upper() for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("Airport list cannot be empty.")

    out: list[str] = []
    for tok in tokens:
        if allow_anywhere and tok in {"ANYWHERE", "EVERYWHERE", "ANY"}:
            out.append("ANYWHERE")
        elif tok in city_aliases:
            out.extend(city_aliases[tok])
        elif tok in metro_clusters:
            out.extend(metro_clusters[tok])
        elif tok in regional_aliases:
            out.extend(regional_aliases[tok])
        elif len(tok) == 3 and tok.isalpha():
            out.append(tok)
        else:
            raise ValueError(f"Invalid IATA code or alias '{tok}': expected 3-letter IATA code or known cluster/city alias.")

    deduped = list(dict.fromkeys(out))
    if "ANYWHERE" in deduped and len(deduped) > 1:
        raise ValueError("Cannot mix ANYWHERE with specific destination airports.")
    return deduped


def validate_iata(code: str, allow_anywhere: bool = False) -> str:
    c = code.strip().upper()
    if allow_anywhere and c in {"ANYWHERE", "EVERYWHERE", "ANY"}:
        return "ANYWHERE"
    if len(c) == 3 and c.isalpha():
        return c
    raise ValueError(f"Invalid IATA code '{code}': must be a 3-letter alphabetic code.")


def parse_iso_date(val: str, name: str) -> date:
    try:
        return datetime.strptime(val.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"Invalid {name} '{val}': expected YYYY-MM-DD.") from exc


def validate_currency(code: str) -> str:
    c = code.strip().upper()
    if len(c) != 3 or not c.isalpha():
        raise ValueError(f"Invalid currency '{code}': expected 3-letter ISO code (e.g., EUR, PLN, USD).")
    return c


ALLOWED_ALLIANCE_TOKENS = {"STAR_ALLIANCE", "ONEWORLD", "SKYTEAM"}


def validate_airlines(airlines: list[str] | None) -> list[str]:
    if not airlines:
        return []
    validated: list[str] = []
    for raw in airlines:
        tok = raw.strip().upper()
        if not tok:
            continue
        if tok in ALLOWED_ALLIANCE_TOKENS or (len(tok) == 2 and tok.isalnum()):
            if tok not in validated:
                validated.append(tok)
        else:
            raise ValueError(
                f"Invalid airline/alliance filter '{raw}': expected 2-character IATA carrier code (e.g., TK, W6, 3U) or alliance token ({', '.join(sorted(ALLOWED_ALLIANCE_TOKENS))})."
            )
    return validated


def validate_passengers(adults: int, children: int, infants_lap: int, infants_seat: int = 0) -> None:
    if adults < 1:
        raise ValueError("adults must be >= 1.")
    if children < 0 or infants_lap < 0 or infants_seat < 0:
        raise ValueError("children, infants_lap, and infants_seat cannot be negative.")
    if infants_lap > adults:
        raise ValueError("infants (on lap) cannot exceed adults.")
    if adults + children + infants_lap + infants_seat > 9:
        raise ValueError("Total passengers cannot exceed 9 for standard flight search engines.")


# --- Protobuf wire helpers for Google Flights `tfs` parameter ---

def _encode_varint(value: int) -> bytes:
    if value < 0:
        raise ValueError("Varint must be non-negative")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _pb_varint(field_num: int, value: int) -> bytes:
    return _encode_varint((field_num << 3) | 0) + _encode_varint(value)


def _pb_bytes(field_num: int, payload: bytes | str) -> bytes:
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    return _encode_varint((field_num << 3) | 2) + _encode_varint(len(raw)) + raw


def _pb_place(iata: str) -> bytes:
    # Place { entity_type = 1 (airport), id = iata }
    return _pb_varint(1, 1) + _pb_bytes(2, iata)


def _pb_leg(
    dep_date: str,
    origins: list[str],
    dests: list[str],
    max_stops: int | None = None,
    airlines: list[str] | None = None,
) -> bytes:
    buf = bytearray()
    buf.extend(_pb_bytes(2, dep_date))
    if max_stops is not None:
        if max_stops < 0:
            raise ValueError(f"max_stops cannot be negative (got {max_stops}).")
        buf.extend(_pb_varint(5, min(max_stops, 2)))
    for code in validate_airlines(airlines):
        buf.extend(_pb_bytes(6, code))
    for o in origins:
        buf.extend(_pb_bytes(13, _pb_place(o)))
    for d in dests:
        buf.extend(_pb_bytes(14, _pb_place(d)))
    return bytes(buf)


def build_google_flights_url(
    legs: list[tuple[str | list[str], str | list[str], str]],
    adults: int = 1,
    children: int = 0,
    infants_seat: int = 0,
    infants_lap: int = 0,
    cabin: str = "economy",
    currency: str = "EUR",
    lang: str = "en",
    max_stops: int | None = None,
    airlines: list[str] | None = None,
) -> dict[str, Any]:
    """Build deterministic Google Flights tfs protobuf URL (supporting multi-airport origins/dests per leg) + readable fallback URL."""
    if not legs:
        raise ValueError("At least one flight leg is required.")
    if cabin not in SEAT_ENUM:
        raise ValueError(f"Invalid cabin '{cabin}'. Choose from: {', '.join(SEAT_ENUM)}.")
    if max_stops is not None and max_stops < 0:
        raise ValueError(f"max_stops cannot be negative (got {max_stops}).")
    validate_passengers(adults, children, infants_lap, infants_seat)
    valid_airlines = validate_airlines(airlines)
    curr = validate_currency(currency)

    dataset = load_dataset()
    normalized_legs: list[tuple[list[str], list[str], str]] = []
    prev_dt: date | None = None

    for orig_item, dest_item, dep_dt_str in legs:
        dep_dt = parse_iso_date(dep_dt_str, "leg date")
        if prev_dt is not None and dep_dt < prev_dt:
            raise ValueError(f"Leg date {dep_dt} cannot be earlier than previous leg date {prev_dt}.")
        prev_dt = dep_dt

        o_list = (
            resolve_airport_tokens(orig_item, dataset)
            if isinstance(orig_item, str)
            else resolve_airport_tokens(",".join(orig_item), dataset)
        )
        d_list = (
            resolve_airport_tokens(dest_item, dataset)
            if isinstance(dest_item, str)
            else resolve_airport_tokens(",".join(dest_item), dataset)
        )
        normalized_legs.append((o_list, d_list, dep_dt.isoformat()))

    if len(normalized_legs) == 1:
        trip_type = 2  # one-way
    elif (
        len(normalized_legs) == 2
        and normalized_legs[0][0] == normalized_legs[1][1]
        and normalized_legs[0][1] == normalized_legs[1][0]
    ):
        trip_type = 1  # round-trip
    else:
        trip_type = 3  # multi-city / open-jaw

    msg = bytearray()
    msg.extend(_pb_varint(1, 28))
    msg.extend(_pb_varint(2, 2))
    for o_list, d_list, dep_dt_iso in normalized_legs:
        msg.extend(_pb_bytes(3, _pb_leg(dep_dt_iso, o_list, d_list, max_stops=max_stops, airlines=valid_airlines or None)))

    # Field 8: repeated passenger enum values (1=adult, 2=child, 3=infant_in_seat, 4=infant_on_lap)
    for _ in range(adults):
        msg.extend(_pb_varint(8, 1))
    for _ in range(children):
        msg.extend(_pb_varint(8, 2))
    for _ in range(infants_seat):
        msg.extend(_pb_varint(8, 3))
    for _ in range(infants_lap):
        msg.extend(_pb_varint(8, 4))

    msg.extend(_pb_varint(9, SEAT_ENUM[cabin]))
    msg.extend(_pb_varint(14, 1))
    msg.extend(_pb_varint(19, trip_type))

    tfs = base64.urlsafe_b64encode(bytes(msg)).decode("ascii").rstrip("=")
    tfs_url = (
        f"https://www.google.com/travel/flights/search?"
        f"{urllib.parse.urlencode({'tfs': tfs, 'curr': curr, 'hl': lang})}"
    )

    # Human-readable fallback query URL
    o0, d0, dt0 = normalized_legs[0]
    o0_s, d0_s = ",".join(o0), ",".join(d0)
    if trip_type == 1:
        q = f"Flights to {d0_s} from {o0_s} on {dt0} through {normalized_legs[1][2]}"
    elif trip_type == 2:
        q = f"One way flights to {d0_s} from {o0_s} on {dt0}"
    else:
        q = "Flights " + " then ".join(f"from {','.join(o)} to {','.join(d)} on {dt}" for o, d, dt in normalized_legs)
    if cabin != "economy":
        q += f" {cabin.replace('_', ' ')} class"
    fallback_url = (
        f"https://www.google.com/travel/flights?"
        f"{urllib.parse.urlencode({'q': q, 'curr': curr, 'hl': lang})}"
    )
    out: dict[str, Any] = {"tfs_url": tfs_url, "fallback_q_url": fallback_url}
    if max_stops is not None and max_stops > 2:
        out["note"] = f"Google Flights max_stops caps at 2; clamped from {max_stops} to 2."
    return out


def _azair_airport_label(codes: list[str], airports: dict[str, Any]) -> str:
    primary = codes[0]
    info = airports.get(primary)
    city = info["city"] if info else primary
    label = f"{city} [{primary}]"
    if len(codes) > 1:
        label += f" (+{','.join(codes[1:])})"
    return label


def build_azair_url(
    origins: list[str],
    dests: list[str],
    dep_start: date,
    arr_end: date | None,
    min_days: int = 2,
    max_days: int = 7,
    max_changes: int = 1,
    currency: str = "EUR",
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    oneway: bool = False,
    wizz_club: bool = False,
    schengen_only: bool = False,
    allow_airport_change: bool = False,
    same_dep_arr: bool = True,
    min_hour_stay: str = "3:00",
    max_hour_stay: str = "12:00",
    airports: dict[str, Any] | None = None,
) -> str:
    """Build exact AZair GET URL matching azair.eu/azfin.php form parameters.

    NOTE: On azair.eu, `transfer=true` corresponds to 'Allow ground transfer between airports'.
    It is OMITTED by default to avoid risky cross-airport ground transfers.
    """
    if not origins or not dests:
        raise ValueError("AZair requires non-empty origins and destinations.")
    ap_data = airports or {}
    is_anywhere = dests == ["ANYWHERE"]
    end_date = arr_end if arr_end else dep_start

    params: list[tuple[str, str]] = [
        ("searchtype", "flexi"),
        ("tp", "0"),
        ("isOneway", "oneway" if oneway else "return"),
        ("srcAirport", _azair_airport_label(origins, ap_data)),
        ("dstAirport", "Anywhere [XXX]" if is_anywhere else _azair_airport_label(dests, ap_data)),
        ("depmonth", dep_start.strftime("%Y%m")),
        ("depdate", dep_start.isoformat()),
        ("arrmonth", end_date.strftime("%Y%m")),
        ("arrdate", end_date.isoformat()),
        ("minDaysStay", str(max(min_days, 0))),
        ("maxDaysStay", str(max(max_days, min_days, 0))),
        ("adults", str(adults)),
        ("children", str(children)),
        ("infants", str(infants)),
        ("maxChng", str(min(max(max_changes, 0), 3))),
        ("minHourStay", min_hour_stay),
        ("maxHourStay", max_hour_stay),
        ("currency", validate_currency(currency)),
        ("lang", "en"),
        ("resultSubmit", "Search"),
    ]
    for d in range(7):
        params.append((f"dep{d}", "true"))
        params.append((f"arr{d}", "true"))
    if is_anywhere:
        params.append(("anywhere", "true"))
    if same_dep_arr:
        params.append(("samedep", "true"))
        params.append(("samearr", "true"))
    if wizz_club:
        params.append(("wizzxclub", "true"))
    if schengen_only:
        params.append(("schengen", "true"))
    if allow_airport_change:
        params.append(("transfer", "true"))

    return "https://www.azair.eu/azfin.php?" + urllib.parse.urlencode(params)


def build_skyscanner_urls(
    origins: list[str],
    dests: list[str],
    dep_date: date,
    ret_date: date | None,
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    cabin: str = "economy",
    currency: str = "EUR",
    flex_days: int = 0,
    is_open_jaw_or_multicity: bool = False,
) -> dict[str, Any]:
    if is_open_jaw_or_multicity:
        return {
            "url": None,
            "note": "Skyscanner deep-link paths do not reliably encode multi-city/open-jaw legs; use Google Flights, Kayak/Momondo, or ITA Matrix links above, or select Multi-City manually on skyscanner.com.",
        }
    o = origins[0].lower()
    d = "everywhere" if dests == ["ANYWHERE"] else dests[0].lower()
    dep_part = dep_date.strftime("%y%m%d")
    path = f"https://www.skyscanner.com/transport/flights/{o}/{d}/{dep_part}/"
    if ret_date:
        path += f"{ret_date.strftime('%y%m%d')}/"

    params: dict[str, Any] = {
        "adultsv2": adults,
        "cabinclass": SKYSCANNER_CABIN[cabin],
        "rtn": 1 if ret_date else 0,
        "currency": validate_currency(currency),
    }
    child_ages = ["8"] * children + ["1"] * infants
    if child_ages:
        params["childrenv2"] = "|".join(child_ages)

    out: dict[str, Any] = {
        "url": f"{path}?{urllib.parse.urlencode(params)}",
        "best_for": "Whole-month / Everywhere discovery & hybrid LCC + regional carriers (verify cheapest fare direct on airline).",
    }
    if flex_days >= 7 or dests == ["ANYWHERE"]:
        wm_params = dict(params)
        wm_params["oym"] = dep_date.strftime("%y%m")
        if ret_date:
            wm_params["iym"] = ret_date.strftime("%y%m")
        out["whole_month_url"] = (
            f"https://www.skyscanner.com/transport/flights/{o}/{d}/?{urllib.parse.urlencode(wm_params)}"
        )
    if len(origins) > 1 or (dests != ["ANYWHERE"] and len(dests) > 1):
        out["note"] = f"Skyscanner path encodes primary airport pair ({origins[0]} -> {dests[0]}); check alternate catchment airports separately if needed."
    return out


def build_kiwi_discovery_url(
    origins: list[str],
    dests: list[str],
    dep_date: date,
    ret_date: date | None,
    flex_days: int = 0,
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    cabin: str = "economy",
    currency: str = "EUR",
    today: date | None = None,
    is_open_jaw_or_multicity: bool = False,
) -> dict[str, Any]:
    if is_open_jaw_or_multicity:
        return {
            "url": None,
            "note": "Kiwi /deep does not encode open-jaw/multi-city legs; use Google Flights, Kayak/Momondo, or Kiwi Nomad UI manually (DISCOVERY ONLY — book direct on airlines).",
        }
    ref_today = today or date.today()
    dep_str = dep_date.isoformat()
    if flex_days > 0:
        d_start = max(dep_date - timedelta(days=flex_days), ref_today) if dep_date >= ref_today else (dep_date - timedelta(days=flex_days))
        d_end = dep_date + timedelta(days=flex_days)
        dep_str = f"{d_start.isoformat()}_{d_end.isoformat()}"

    params: dict[str, Any] = {
        "from": ",".join(origins),
        "to": "anywhere" if dests == ["ANYWHERE"] else ",".join(dests),
        "departure": dep_str,
        "adults": adults,
        "children": children,
        "infants": infants,
        "selected_cabins": KIWI_CABIN[cabin],
        "currency": validate_currency(currency),
    }
    if ret_date:
        if flex_days > 0:
            r_end = ret_date + timedelta(days=flex_days)
            r_start = min(max(ret_date - timedelta(days=flex_days), dep_date), r_end)
            params["return"] = f"{r_start.isoformat()}_{r_end.isoformat()}"
        else:
            params["return"] = ret_date.isoformat()
    return {
        "url": "https://www.kiwi.com/deep?" + urllib.parse.urlencode(params),
        "best_for": "ROUTE DISCOVERY ONLY for self-transfer & multi-city combos. Do NOT book via Kiwi unless savings justify markup/disruption risk — buy each leg direct from airline!",
    }


def build_kayak_momondo_urls(
    legs: list[tuple[list[str], list[str], str]],
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    cabin: str = "economy",
    is_anywhere: bool = False,
) -> dict[str, str]:
    if is_anywhere:
        o = legs[0][0][0]
        return {
            "kayak_explore": f"https://www.kayak.com/explore/{o}-anywhere",
            "momondo_explore": f"https://www.momondo.com/explore/{o}-anywhere",
        }
    cabin_slug = KAYAK_CABIN_SLUG[cabin]
    pax_parts: list[str] = []
    if adults > 1 or children > 0 or infants > 0:
        pax_parts.append(f"{adults}adults")
    if children > 0 or infants > 0:
        child_tokens = ["11"] * children + ["1L"] * infants
        pax_parts.append("children-" + "-".join(child_tokens))
    pax_slug = ("/" + "/".join(pax_parts)) if pax_parts else ""

    if len(legs) == 1:
        o, d, dt = legs[0]
        route_path = f"{','.join(o)}-{','.join(d)}/{dt}"
    elif len(legs) == 2 and legs[0][0] == legs[1][1] and legs[0][1] == legs[1][0]:
        o, d, dt1 = legs[0]
        dt2 = legs[1][2]
        route_path = f"{','.join(o)}-{','.join(d)}/{dt1}/{dt2}"
    else:
        # Multi-city / open-jaw native Kayak/Momondo path format
        route_path = "/".join(f"{','.join(o)}-{','.join(d)}/{dt}" for o, d, dt in legs)

    return {
        "kayak": f"https://www.kayak.com/flights/{route_path}{cabin_slug}{pax_slug}?sort=price_a",
        "momondo": f"https://www.momondo.com/flight-search/{route_path}{cabin_slug}{pax_slug}?sort=price_a",
    }


def build_ita_matrix_spec(
    legs: list[tuple[list[str], list[str], str]],
    cabin: str = "economy",
    alliance: str | None = None,
    max_stops: int | None = None,
    avoid_overnight: bool = True,
    min_connect_min: int | None = 90,
    is_anywhere: bool = False,
) -> dict[str, Any]:
    """Generate ready-to-paste ITA Matrix v5 search parameters (correct F F? syntax + Multi-City open-jaw support)."""
    if max_stops is not None and max_stops < 0:
        raise ValueError(f"max_stops cannot be negative (got {max_stops}).")
    routing = ""
    if max_stops == 0:
        routing = "N"
    elif max_stops == 1:
        routing = "F F?"
    elif max_stops == 2:
        routing = "F F? F?"
    elif max_stops == 3:
        routing = "F F? F? F?"

    extensions: list[str] = []
    if alliance:
        normalized = ALLIANCE_MAP.get(alliance.lower())
        if not normalized:
            raise ValueError(f"Unsupported alliance '{alliance}'. Choose from: star-alliance, oneworld, skyteam.")
        extensions.append(f"alliance {normalized[0]}")
    if avoid_overnight:
        extensions.append("-overnight")
    if min_connect_min is not None:
        extensions.append(f"minconnect {min_connect_min}")

    if is_anywhere:
        return {
            "url": "https://matrix.itasoftware.com/search",
            "mode": "Not applicable (ITA Matrix does not support ANYWHERE — specify concrete destination airports)",
        }

    is_round_trip = len(legs) == 2 and legs[0][0] == legs[1][1] and legs[0][1] == legs[1][0]
    is_one_way = len(legs) == 1

    base: dict[str, Any] = {
        "url": "https://matrix.itasoftware.com/search",
        "cabin": cabin,
        "routing_codes": routing or "(leave blank for any routing)",
        "extension_codes": "; ".join(extensions) if extensions else "(optional)",
        "tip": "Use 'See calendar of lowest fares' on Matrix v5 for 30-day sweeps; test Sales City (POS) & Light-fare exclusion (e.g. `f ~..LGT` where applicable); export via ITA Matrix PowerTools or reconstruct on Google Flights to book direct.",
    }
    if is_one_way:
        base["mode"] = "One-way"
        base["origin_field"] = ", ".join(legs[0][0])
        base["destination_field"] = ", ".join(legs[0][1])
        base["depart_date"] = legs[0][2]
    elif is_round_trip:
        base["mode"] = "Round-trip"
        base["origin_field"] = ", ".join(legs[0][0])
        base["destination_field"] = ", ".join(legs[0][1])
        base["depart_date"] = legs[0][2]
        base["return_date"] = legs[1][2]
    else:
        base["mode"] = "Multi-city"
        base["slices"] = [
            {
                "slice": idx,
                "origin_field": ", ".join(o),
                "destination_field": ", ".join(d),
                "date": dt,
            }
            for idx, (o, d, dt) in enumerate(legs, 1)
        ]
    return base


def parse_multicity_legs(legs_spec: str, dataset: dict[str, Any]) -> list[tuple[list[str], list[str], str]]:
    """Parse --legs string formatted as ORIG:DEST:YYYY-MM-DD,ORIG2:DEST2:YYYY-MM-DD."""
    raw_items = [x.strip() for x in legs_spec.split(",") if x.strip()]
    if len(raw_items) < 1:
        raise ValueError("--legs must contain at least one ORIG:DEST:YYYY-MM-DD segment.")
    legs: list[tuple[list[str], list[str], str]] = []
    prev_dt: date | None = None
    for item in raw_items:
        parts = item.split(":")
        if len(parts) != 3:
            raise ValueError(f"Invalid leg '{item}': expected ORIG:DEST:YYYY-MM-DD (use '+' for multi-airport, e.g., WAW+WMI:NRT:2027-04-05).")
        o_codes = resolve_airport_tokens(parts[0].replace("+", ","), dataset)
        d_codes = resolve_airport_tokens(parts[1].replace("+", ","), dataset)
        dt = parse_iso_date(parts[2], "leg date")
        if prev_dt is not None and dt < prev_dt:
            raise ValueError(f"Leg date {dt} cannot precede previous leg date {prev_dt}.")
        prev_dt = dt
        legs.append((o_codes, d_codes, dt.isoformat()))
    return legs


def generate_all_links(
    origins: list[str] | None = None,
    dests: list[str] | None = None,
    depart: date | None = None,
    return_date: date | None = None,
    open_jaw_return_origin: str | None = None,
    open_jaw_return_dest: str | None = None,
    multicity_legs: list[tuple[list[str], list[str], str]] | None = None,
    flex_days: int = 0,
    stay_min: int | None = None,
    stay_max: int | None = None,
    max_stops: int | None = None,
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    cabin: str = "economy",
    currency: str = "EUR",
    wizz_club: bool = False,
    schengen_only: bool = False,
    allow_airport_change: bool = False,
    alliance: str | None = None,
    airlines: list[str] | None = None,
    mode: str = "ALL",
    include_charters: bool = False,
    today: date | None = None,
) -> dict[str, Any]:
    mode_norm = mode.strip().upper()
    if mode_norm not in VALID_MODES:
        raise ValueError(f"Invalid mode '{mode}'. Choose from: {', '.join(sorted(VALID_MODES))}.")
    if cabin not in SEAT_ENUM:
        raise ValueError(f"Invalid cabin '{cabin}'. Choose from: {', '.join(SEAT_ENUM)}.")
    validate_passengers(adults, children, infants)
    curr = validate_currency(currency)
    if flex_days < 0:
        raise ValueError("flex_days cannot be negative.")
    if max_stops is not None and max_stops < 0:
        raise ValueError(f"max_stops cannot be negative (got {max_stops}).")
    if stay_min is not None and stay_min < 0:
        raise ValueError("stay_min cannot be negative.")
    if stay_max is not None and stay_max < 0:
        raise ValueError("stay_max cannot be negative.")

    dataset = load_dataset()
    airports = dataset["airports"]
    ref_today = today or date.today()
    warnings: list[str] = []

    if multicity_legs is not None:
        if not multicity_legs:
            raise ValueError("multicity_legs must contain at least one leg.")
        prev_dt: date | None = None
        validated_mc: list[tuple[list[str], list[str], str]] = []
        for o_list, d_list, dt_str in multicity_legs:
            o_res = resolve_airport_tokens(",".join(o_list), dataset)
            d_res = resolve_airport_tokens(",".join(d_list), dataset)
            dt_val = parse_iso_date(dt_str, "leg date")
            if prev_dt is not None and dt_val < prev_dt:
                raise ValueError(f"Leg date {dt_val} cannot precede previous leg date {prev_dt}.")
            prev_dt = dt_val
            validated_mc.append((o_res, d_res, dt_val.isoformat()))
        legs = validated_mc
        eff_origins = legs[0][0]
        eff_dests = legs[0][1]
        dep_date = parse_iso_date(legs[0][2], "depart")
        ret_date = parse_iso_date(legs[-1][2], "return") if len(legs) >= 2 else None
        is_anywhere = False
        is_open_jaw_or_multicity = not (
            len(legs) == 1 or (len(legs) == 2 and legs[0][0] == legs[1][1] and legs[0][1] == legs[1][0])
        )
    else:
        if not origins or not dests or depart is None:
            raise ValueError("Provide either multicity_legs or (origins, dests, depart).")
        eff_origins = resolve_airport_tokens(",".join(origins), dataset)
        eff_dests = resolve_airport_tokens(",".join(dests), dataset, allow_anywhere=True)
        is_anywhere = eff_dests == ["ANYWHERE"]
        dep_date = depart
        ret_date = return_date

        if ret_date and ret_date < dep_date:
            raise ValueError(f"Return date {ret_date} cannot be before departure date {dep_date}.")
        if (open_jaw_return_origin or open_jaw_return_dest) and (ret_date is None or is_anywhere):
            raise ValueError("Open-jaw return options require both --return-date and a concrete destination (not ANYWHERE).")

        oj_orig_list = resolve_airport_tokens(open_jaw_return_origin, dataset) if open_jaw_return_origin else eff_dests
        oj_dest_list = resolve_airport_tokens(open_jaw_return_dest, dataset) if open_jaw_return_dest else eff_origins

        legs = [(eff_origins, eff_dests, dep_date.isoformat())]
        if ret_date and not is_anywhere:
            legs.append((oj_orig_list, oj_dest_list, ret_date.isoformat()))
        is_open_jaw_or_multicity = bool(open_jaw_return_origin or open_jaw_return_dest)

    if dep_date < ref_today:
        warnings.append(f"Departure date {dep_date} is in the past relative to {ref_today}.")

    # Window & stay calculation for AZair
    dep_window_start = max(dep_date - timedelta(days=flex_days), ref_today) if dep_date >= ref_today else dep_date
    if ret_date:
        arr_window_end = ret_date + timedelta(days=flex_days)
        base_stay = (ret_date - dep_date).days
        eff_min = stay_min if stay_min is not None else max(0, base_stay - flex_days)
        eff_max = stay_max if stay_max is not None else (base_stay + flex_days)
    else:
        arr_window_end = dep_date + timedelta(days=flex_days)
        eff_min = stay_min if stay_min is not None else 0
        eff_max = stay_max if stay_max is not None else max(flex_days, 7)

    if eff_max < eff_min:
        raise ValueError("stay_max cannot be smaller than stay_min.")

    # Merge airlines + Google Flights alliance token
    gf_airlines: list[str] = validate_airlines(airlines)
    if alliance:
        al_entry = ALLIANCE_MAP.get(alliance.lower())
        if not al_entry:
            raise ValueError(f"Unsupported alliance '{alliance}'. Choose from: star-alliance, oneworld, skyteam.")
        if al_entry[1] not in gf_airlines:
            gf_airlines.append(al_entry[1])

    include_azair = mode_norm in {"ALL", "EUROPE_SHORT_HAUL", "UNKNOWN_ROUTE"} and len(legs) <= 2
    include_kiwi = mode_norm in {"ALL", "EUROPE_SHORT_HAUL", "UNKNOWN_ROUTE"}
    include_ita = mode_norm in {"ALL", "LONG_HAUL", "UNKNOWN_ROUTE"}
    include_kayak = mode_norm in {"ALL", "LONG_HAUL", "REGIONAL_SHORT_HAUL", "UNKNOWN_ROUTE"}
    show_charters = include_charters or mode_norm == "CHARTER_CANDIDATE"

    result: dict[str, Any] = {
        "mode": mode_norm,
        "query": {
            "origins": eff_origins,
            "destinations": eff_dests,
            "depart": dep_date.isoformat(),
            "return": ret_date.isoformat() if ret_date else None,
            "legs": [{"origins": o, "destinations": d, "date": dt} for o, d, dt in legs],
            "adults": adults,
            "children": children,
            "infants": infants,
            "cabin": cabin,
            "currency": curr,
            "flex_days": flex_days,
        },
        "links": {},
        "warnings": warnings,
    }

    # 1. AZair (Europe/LCC flexible king)
    if include_azair:
        az_origins = list(dict.fromkeys(eff_origins + (legs[1][1] if len(legs) == 2 else [])))
        az_dests = (
            ["ANYWHERE"]
            if is_anywhere
            else list(dict.fromkeys(eff_dests + (legs[1][0] if len(legs) == 2 else [])))
        )
        az_entry: dict[str, Any] = {
            "url": build_azair_url(
                origins=az_origins,
                dests=az_dests,
                dep_start=dep_window_start,
                arr_end=arr_window_end,
                min_days=eff_min,
                max_days=eff_max,
                max_changes=1 if max_stops is None else max_stops,
                currency=curr,
                adults=adults,
                children=children,
                infants=infants,
                oneway=ret_date is None,
                wizz_club=wizz_club,
                schengen_only=schengen_only,
                allow_airport_change=allow_airport_change,
                same_dep_arr=not is_open_jaw_or_multicity,
                airports=airports,
            ),
            "best_for": "Europe/Med flexible dates, multi-airport combos, Ryanair/Wizz Air/easyJet/Volotea virtual interlines (minHourStay=3:00 enforced).",
        }
        if is_open_jaw_or_multicity:
            az_entry["note"] = "Open-jaw airports combined with samedep/samearr disabled; verify exact outbound/return direction in AZair results."
        result["links"]["azair"] = az_entry

    # 2. Google Flights (tfs protobuf + fallback)
    if not is_anywhere:
        gf = build_google_flights_url(
            legs=legs,
            adults=adults,
            children=children,
            infants_lap=infants,
            cabin=cabin,
            currency=curr,
            max_stops=max_stops,
            airlines=gf_airlines or None,
        )
        result["links"]["google_flights"] = {
            **gf,
            "best_for": "Primary calendar grid, price history check, open-jaw/multi-city, legacy carriers & direct airline handoff.",
        }
    else:
        result["links"]["google_flights_explore"] = {
            "url": f"https://www.google.com/travel/explore?curr={curr}&hl=en",
            "best_for": "Map-based flexible anywhere exploration.",
        }

    # 3. Skyscanner
    result["links"]["skyscanner"] = build_skyscanner_urls(
        origins=eff_origins,
        dests=eff_dests,
        dep_date=dep_date,
        ret_date=ret_date,
        adults=adults,
        children=children,
        infants=infants,
        cabin=cabin,
        currency=curr,
        flex_days=flex_days,
        is_open_jaw_or_multicity=is_open_jaw_or_multicity,
    )

    # 4. Kiwi.com (DISCOVERY ONLY)
    if include_kiwi:
        result["links"]["kiwi_discovery_only"] = build_kiwi_discovery_url(
            origins=eff_origins,
            dests=eff_dests,
            dep_date=dep_date,
            ret_date=ret_date,
            flex_days=flex_days,
            adults=adults,
            children=children,
            infants=infants,
            cabin=cabin,
            currency=curr,
            today=ref_today,
            is_open_jaw_or_multicity=is_open_jaw_or_multicity,
        )

    # 5. Kayak & Momondo
    if include_kayak:
        km = build_kayak_momondo_urls(
            legs=legs,
            adults=adults,
            children=children,
            infants=infants,
            cabin=cabin,
            is_anywhere=is_anywhere,
        )
        result["links"]["kayak_momondo"] = {
            **km,
            "best_for": "Long-haul / open-jaw / multi-city consolidator & OTA fare cross-check.",
        }

    # 6. ITA Matrix v5 spec
    if include_ita:
        result["links"]["ita_matrix_v5"] = build_ita_matrix_spec(
            legs=legs,
            cabin=cabin,
            alliance=alliance,
            max_stops=max_stops,
            is_anywhere=is_anywhere,
        )

    # 7. Charter portals
    if show_charters:
        result["links"]["charter_portals"] = CHARTER_PORTALS

    return result


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generate verified deep-links for flight search across engines.")
    p.add_argument("--origin", help="Origin IATA code(s), city code, or cluster alias (e.g., WAW,WMI or WARSAW)")
    p.add_argument("--dest", help="Destination IATA code(s), city code (TYO), regional alias (CANARIES), or ANYWHERE")
    p.add_argument("--depart", help="Departure date (YYYY-MM-DD)")
    p.add_argument("--return-date", dest="return_date", help="Return date (YYYY-MM-DD); omit for one-way")
    p.add_argument("--open-jaw-return-origin", help="Return departure IATA/alias for open-jaw (e.g., KIX when flying into NRT)")
    p.add_argument("--open-jaw-return-dest", help="Return arrival IATA/alias for double open-jaw (e.g., WAW when departing BER)")
    p.add_argument("--legs", help="Multi-city legs spec: ORIG:DEST:YYYY-MM-DD,ORIG2:DEST2:YYYY-MM-DD (use '+' for multi-airport)")
    p.add_argument("--flex-days", type=int, default=0, help="Flexibility window (+/- days)")
    p.add_argument("--stay-min", type=int, help="Min stay days for AZair flexible search")
    p.add_argument("--stay-max", type=int, help="Max stay days for AZair flexible search")
    p.add_argument("--max-stops", type=int, choices=[0, 1, 2, 3], help="Max stops filter (Google Flights caps at 2)")
    p.add_argument("--adults", type=int, default=1)
    p.add_argument("--children", type=int, default=0)
    p.add_argument("--infants", type=int, default=0)
    p.add_argument("--cabin", choices=list(SEAT_ENUM), default="economy")
    p.add_argument("--currency", default="EUR", help="3-letter currency code (EUR, PLN, USD, GBP, CZK, etc.)")
    p.add_argument("--wizz-club", action="store_true", help="Apply Wizz Discount Club pricing on AZair")
    p.add_argument("--schengen-only", action="store_true", help="Restrict AZair transfers to Schengen airports")
    p.add_argument("--allow-airport-change", action="store_true", help="Allow cross-airport ground transfers on AZair (transfer=true)")
    p.add_argument("--alliance", choices=["star-alliance", "oneworld", "skyteam"], help="Alliance filter for Google Flights & ITA Matrix")
    p.add_argument("--airlines", help="Comma-separated 2-letter airline IATA codes for Google Flights (e.g., TK,QR)")
    p.add_argument("--mode", choices=sorted(VALID_MODES), default="ALL", help="Scope emitted engines to active route_classifier mode")
    p.add_argument("--include-charters", action="store_true", help="Include Polish & European charter portals")
    p.add_argument("--json", action="store_true", help="Emit JSON output")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        dataset = load_dataset()
        airlines_list = [a.strip().upper() for a in args.airlines.split(",") if a.strip()] if args.airlines else None

        if args.legs:
            conflicting = [
                flag
                for flag, val in [
                    ("--origin", args.origin),
                    ("--dest", args.dest),
                    ("--depart", args.depart),
                    ("--return-date", args.return_date),
                    ("--open-jaw-return-origin", args.open_jaw_return_origin),
                    ("--open-jaw-return-dest", args.open_jaw_return_dest),
                ]
                if val is not None
            ]
            if conflicting:
                raise ValueError(f"Cannot combine --legs with {', '.join(conflicting)}.")
            mc_legs = parse_multicity_legs(args.legs, dataset)
            payload = generate_all_links(
                multicity_legs=mc_legs,
                flex_days=args.flex_days,
                stay_min=args.stay_min,
                stay_max=args.stay_max,
                max_stops=args.max_stops,
                adults=args.adults,
                children=args.children,
                infants=args.infants,
                cabin=args.cabin,
                currency=args.currency,
                wizz_club=args.wizz_club,
                schengen_only=args.schengen_only,
                allow_airport_change=args.allow_airport_change,
                alliance=args.alliance,
                airlines=airlines_list,
                mode=args.mode,
                include_charters=args.include_charters,
            )
        else:
            if not args.origin or not args.dest or not args.depart:
                raise ValueError("Provide either --legs OR all of --origin, --dest, and --depart.")
            origins = resolve_airport_tokens(args.origin, dataset)
            dests = resolve_airport_tokens(args.dest, dataset, allow_anywhere=True)
            dep = parse_iso_date(args.depart, "depart")
            ret = parse_iso_date(args.return_date, "return-date") if args.return_date else None
            payload = generate_all_links(
                origins=origins,
                dests=dests,
                depart=dep,
                return_date=ret,
                open_jaw_return_origin=args.open_jaw_return_origin,
                open_jaw_return_dest=args.open_jaw_return_dest,
                flex_days=args.flex_days,
                stay_min=args.stay_min,
                stay_max=args.stay_max,
                max_stops=args.max_stops,
                adults=args.adults,
                children=args.children,
                infants=args.infants,
                cabin=args.cabin,
                currency=args.currency,
                wizz_club=args.wizz_club,
                schengen_only=args.schengen_only,
                allow_airport_change=args.allow_airport_change,
                alliance=args.alliance,
                airlines=airlines_list,
                mode=args.mode,
                include_charters=args.include_charters,
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        q = payload["query"]
        print(f"=== FLIGHT SEARCH DEEP LINKS ({','.join(q['origins'])} -> {','.join(q['destinations'])} | mode={payload['mode']}) ===")
        for key, val in payload["links"].items():
            print(f"\n[{key.upper()}]")
            if isinstance(val, list):
                for item in val:
                    print(f"  - {item['name']}: {item['url']} ({item['notes']})")
            elif isinstance(val, dict):
                for k, v in val.items():
                    if v is not None:
                        print(f"  {k}: {v}")
        if payload["warnings"]:
            print("\nWARNINGS:")
            for w in payload["warnings"]:
                print(f"  [!] {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
