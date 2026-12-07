---
name: flight-finder
description: >-
  Orchestrates domain-specific flight search workflows tailored to European short-haul LCCs (AZair, Skyscanner, Kiwi discovery, Google Flights), intercontinental long-haul routing (ITA Matrix v5, Google Flights, hub positioning, open-jaw, multi-city, stopovers, Chinese EU-Asia carriers), and Polish/European charter flights (Rainbow, TUI, Itaka, Wakacje.pl, Cedok, L'TUR, Condor, Smartwings, package arbitrage). Computes door-to-door true total cost (baggage, secondary airport transfers, Wizz Discount Club breakeven) and self-transfer risk, and generates verified deep links. Use when searching for cheap flights, comparing quotes, hunting charters, planning multi-city/open-jaw trips, or when the user mentions flights, loty, tanie loty, czartery, bilety czarterowe, AZair, Skyscanner, Google Flights, or ITA Matrix.
license: MIT
compatibility: >-
  Requires Python 3.10+ (standard library only; zero external dependencies).
  Optional web search or browser tools enable live fare verification.
metadata:
  version: "2.0.0"
  domain: travel-flight-search
---

# Flight Finder Workflow

Route every flight request through the **exact engine stack** for its travel physics — never searching European LCCs, intercontinental long-haul routes, and tour-operator charters with the same toolset.

---

## Path Resolution & Iron Rules (Non-Negotiable)

- **Path Resolution:** Let `<SKILL_DIR>` be the absolute directory containing this `SKILL.md` file. ALWAYS invoke scripts as `python3 "<SKILL_DIR>/scripts/<script>.py"` and read references/assets from `"<SKILL_DIR>/..."` (never assume shell CWD equals `<SKILL_DIR>`).
- **Iron Rule 1 — Zero Fabricated Prices:** NEVER invent or guess live airfares, flight numbers, or schedules. Tag every price as `[VERIFIED LIVE: <source>, <YYYY-MM-DD HH:MM>]`, `[USER QUOTE]`, or `[ESTIMATED FEE]`.
- **Iron Rule 2 — Zero Anti-Bot Bypass:** NEVER bypass CAPTCHAs or anti-bot walls. If blocked, switch cleanly to Branch B of `report-template.md` and deliver 1-click deep links.
- **Iron Rule 3 — Door-to-Door True Cost Only:** NEVER rank by headline fare alone. Audit bags, seats, secondary airport transfers, positioning costs, and WDC breakeven via `true_cost.py`.
- **Iron Rule 4 — Safe Connections Only:** NEVER recommend `< 2.5h` intra-EU or `< 5.0h` long-haul self-transfers (`DO_NOT_BOOK`).
- **Iron Rule 5 — Kiwi.com Is Discovery Only:** Extract routes/dates from Kiwi/AZair, then book each leg directly with the operating airline.

---

## Step 0: Ground Date & Fast-Path Triage

1. **Anchor Current Date:** Check today's actual date (`date +%F`) before resolving relative dates (`"in March"`, `"wylot za 10 dni"`).
2. **Select Execution Path:**
   - **Path A — Full Flight Search** *(default)*: Proceed to Steps 1–5.
     - **Missing-Input Rule (Unambiguous):** Pause ONLY if **origin** is completely unknown (ask max 3 concise bullets). If origin is known (even if dates or destination are vague), proceed immediately using explicit defaults: destination=`ANYWHERE` (if omitted), dates=flexible 30-day window starting 3–6 weeks from today, `1 adult`, `economy`, `personal` bag (short-haul) or `checked` (long-haul/charter), currency matching prompt language (`PLN` / `EUR` / `USD`), and add a 1-line offer to narrow.
   - **Path B — User-Supplied Quote Audit** *(user pasted 2+ fares to compare)*: Skip Steps 1–3; read `<SKILL_DIR>/references/booking-safety.md`, run `true_cost.py --compare-json -`, and present Branch A of `report-template.md`.
   - **Path C — Targeted Policy/Tactic Question** *(e.g., EU261 on charters, Ryanair bag rules, WDC breakeven, Egypt ECAA charter rules)*: Read ONLY the single matching reference file and answer directly without generating full search links.

---

## Step 1: Classify Route & Expand Catchment (Execute)

```bash
python3 "<SKILL_DIR>/scripts/route_classifier.py" \
  --origin WARSAW \
  --dest CANARIES \
  --depart 2027-02-10 \
  --return-date 2027-02-17 \
  --flex-days 3 \
  --baggage checked \
  --cabin economy \
  --json
```

Supports IATA codes (`WAW`, `NRT`), IATA city codes (`TYO`, `LON`, `NYC`), metro clusters (`WARSAW`, `MILAN`), regional aliases (`ALL_POLAND`, `CANARIES`, `JAPAN`, `GREECE_ISLANDS`, `EGYPT`, `THAILAND`), and `ANYWHERE`.

### Mode Dispatch (Progressive Disclosure — Read ONLY Active References)

Read ONLY the files listed in `references_to_read` from classifier output:

| Active Mode | Reference to Load | Core Engine Priority |
| :--- | :--- | :--- |
| `EUROPE_SHORT_HAUL` | [references/europe-short-haul.md](references/europe-short-haul.md) | **AZair** → **Skyscanner** → **Google Flights** → **Kiwi (discovery only)** → Airline Direct |
| `LONG_HAUL` / `HYBRID_POSITIONING` | [references/long-haul.md](references/long-haul.md) | **Google Flights** → **ITA Matrix v5** → **Positioning Hubs / Rail&Fly** → **Kayak/Momondo** → Airline Direct / Stopovers / Chinese EU–Asia |
| `CHARTER_CANDIDATE` | [references/charters.md](references/charters.md) | **Rainbow (`r.pl`)** → **TUI (`tui.pl`)** → **Itaka** → **Wakacje.pl (package arbitrage)** → **Čedok (`PRG`/`OSR`)** → **L'TUR (DE)** → **Fly4Free** |
| **Always** | [references/booking-safety.md](references/booking-safety.md) | OTA vs Direct, Ryanair OTA trap, EU261, DCC/FX, error fares, self-transfer MCTs |

*(Additional classifier modes: `REGIONAL_SHORT_HAUL` for non-European short-haul loads `references/booking-safety.md` only and uses Google Flights + Skyscanner + Kayak/Momondo; `UNKNOWN_ROUTE` for unmapped airports loads both short-haul and long-haul playbooks — or re-run `route_classifier.py` with `--dest-region` / `--distance-km`.)*

---

## Step 2: Generate Mode-Scoped Deep Links (Execute)

Pass `--mode <PRIMARY_MODE>` (plus `--include-charters` whenever `CHARTER_CANDIDATE` is in `modes`) so long-haul omits AZair and short-haul omits ITA Matrix:

```bash
# Example A: Europe short-haul + charter candidate (Warsaw -> Tenerife, 7-day charter cycle)
python3 "<SKILL_DIR>/scripts/search_links.py" \
  --origin WAW,WMI --dest TFS \
  --depart 2027-02-10 --return-date 2027-02-17 --flex-days 3 \
  --currency PLN --mode EUROPE_SHORT_HAUL --include-charters --json

# Example B: Long-haul open-jaw (Berlin positioning -> Tokyo, return Osaka -> Warsaw)
python3 "<SKILL_DIR>/scripts/search_links.py" \
  --origin BER --dest NRT --depart 2027-04-05 --return-date 2027-04-20 \
  --open-jaw-return-origin KIX --open-jaw-return-dest WAW \
  --currency EUR --mode LONG_HAUL --json

# Example C: 3-leg multi-city trip
python3 "<SKILL_DIR>/scripts/search_links.py" \
  --legs "WAW:NRT:2027-04-05,KIX:BKK:2027-04-12,BKK:WAW:2027-04-20" \
  --currency EUR --mode LONG_HAUL --json
```

When `HYBRID_POSITIONING` is active, also run `search_links.py --mode LONG_HAUL` for the top 2–3 `positioning_hub_candidates` from Step 1. Pass `--wizz-club` on EU Wizz searches (`>= 2` pax RT or WDC member) and `--schengen-only` to avoid UK ETA self-transfer traps.

---

## Step 3: Live Fare Investigation (Tool-Capability Ladder)

1. **Web search / browser tools available:** Check deal feeds (`fly4free.pl`, `travel-dealz.com`, `wakacyjnipiraci.pl`), charter availability, or airline fare pages without bypassing anti-bot gates. Record exact source + timestamp (`YYYY-MM-DD HH:MM`) for every observed fare → use **Branch A** in Step 5.
2. **Offline / anti-bot blocked:** Stop cleanly, never guess fares, run `true_cost.py --base-fare 0` on candidate strategies to compute the **Fixed Non-Fare Cost & Breakeven Matrix** → use **Branch B** in Step 5.

---

## Step 4: Audit Door-to-Door True Total Cost & Risk (Execute)

Pipe candidate options via stdin (`--compare-json -` — no temp files needed). Allowed keys: `label`, `base_fare` *(required)*, `currency`, `carrier_profile`, `legs`, `trip_type` (`oneway`/`roundtrip`/`openjaw`), `passengers`, `cabin_bags`, `bags_10kg`, `checked_bags`, `seat_selection`, `has_wdc`, `origin`/`origin_airport`, `dest`/`dest_airport`, `positioning_cost_eur`, `positioning_bag_eur`, `overnight_hotel_eur`, `extra_fees_eur`, `hourly_time_value_eur`, `self_transfer_hours`, `long_haul`/`is_long_haul`.

```bash
python3 "<SKILL_DIR>/scripts/true_cost.py" --compare-json - --target-currency PLN --json <<'EOF'
[
  {"label": "Ryanair WMI->BGY + cabin bag", "base_fare": 59, "currency": "EUR", "carrier_profile": "RYANAIR", "legs": 2, "trip_type": "roundtrip", "passengers": 2, "cabin_bags": 2, "origin": "WMI", "dest": "BGY"},
  {"label": "LOT WAW->LIN direct", "base_fare": 119, "currency": "EUR", "carrier_profile": "LEGACY_BASIC", "legs": 2, "trip_type": "roundtrip", "passengers": 2, "cabin_bags": 2, "origin": "WAW", "dest": "LIN"}
]
EOF
```

In offline/Branch B mode, run with `"base_fare": 0` to expose exact fixed non-fare floors and breakeven spreads. Never recommend any option rated `DO_NOT_BOOK`.

---

## Step 5: Deliver the Flight Search Brief

Use [assets/report-template.md](assets/report-template.md) (match user language; preserve IATA codes and ITA Matrix syntax). Select **Branch A** (live/quoted fares) OR **Branch B** (offline/blocked breakeven matrix), and include ONLY Section 3 engine subsections active for the classified mode(s).

Final verification checklist:
- [ ] Relative dates anchored to actual system date (`date +%F`).
- [ ] Route classified via `route_classifier.py`; only active references loaded.
- [ ] All URLs generated by `search_links.py` with `--mode` scoping (no hand-typed broken links).
- [ ] Branch A vs Branch B selected cleanly; zero fabricated prices; all risks (bags, transfers, OTA/Ryanair biometric, UK ETA/APD, Egypt ECAA, narrowbody charter fuel-stop/15–16 kg) flagged when applicable.

---

## Static Assets

- [assets/airports_hubs.json](assets/airports_hubs.json) — Airport coordinates, metro/regional clusters, positioning hubs, transfer costs & carrier fee profiles
- [assets/report-template.md](assets/report-template.md) — Standardized Branch A / Branch B Flight Search Brief template
