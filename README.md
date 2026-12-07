# flight-finder — AI Agent Skill for Optimal Flight Search

A portable **Agent Skill** (`agentskills.io` compatible) that teaches AI agents how to search for flights like a veteran travel hacker — using distinct engines, routing mechanics, and risk checks for:

1. **European Short-Haul & LCCs** — AZair flexible multi-airport/virtual-interline search (safe layovers, Schengen-only, no cross-airport transfers), Skyscanner whole-month/Everywhere discovery, Kiwi.com discovery-only workflows, Ryanair/Wizz Air/easyJet/Norwegian/Eurowings/Volotea/Pegasus baggage & fee traps, Wizz Discount Club €29.99 breakeven math, Wizz local-currency one-way FX hack, UK ETA self-transfer warnings, and secondary airport transfer costs (`BVA`, `HHN`, `CRL`, `BGY`, `TSF`, `STN`, `WMI`, `GRO`, `KUT`).
2. **Intercontinental Long-Haul & Hub Positioning** — Google Flights exact multi-airport `tfs` protobuf deep links, ITA Matrix v5 routing (`F F?`, `F F? F?`) & extension codes, European hub positioning (incl. dedicated Business/First arbitrage hubs & UK APD warnings), Deutsche Bahn `Rail&Fly` / PKP Intercity positioning, open-jaw & multi-city, Mainland Chinese EU–Asia carriers, Saturday-night stay rules, and airline stopover programs.
3. **Polish & European Charter Flights** — Direct charter portals (Rainbow `r.pl`, TUI Poland, Itaka, Čedok CZ `PRG`/`BRQ`/`OSR`, L'TUR DE, TUI fly, TUI UK), Charter Package Arbitrage (`Wakacje.pl`, `Anex Tour`, `Fly.pl`), 7/10/11/14-day rotation cycles, T-14 last-minute seat dumps, narrowbody technical fuel-stop & 15–16 kg bag traps vs nonstop LOT 787 Dreamliner charters, Egypt ECAA charter-return boarding rules, tentative 24–48h schedule shifts, and EU261 charter rights.

---

## Repository Structure

```text
flight-finder/
├── skills/flight-finder/
│   ├── SKILL.md                      # Main Agent Skill entry point (<170 lines)
│   ├── references/
│   │   ├── europe-short-haul.md      # AZair, Skyscanner, LCC traps, UK ETA, secondary airports
│   │   ├── long-haul.md              # ITA Matrix v5, positioning, Rail&Fly, UK APD, Chinese carriers, stopovers
│   │   ├── charters.md               # Polish/CZ/DE charters, package arbitrage, Egypt ECAA, 787 vs 737, EU261
│   │   └── booking-safety.md         # OTA vs Direct, Ryanair OTA trap, error fares, MCT rules, anti-hallucination
│   ├── scripts/
│   │   ├── route_classifier.py       # Trip classifier, metro/regional expansion & positioning hub engine
│   │   ├── search_links.py           # Mode-scoped deep-link builder (Google Flights multi-airport tfs, AZair, Skyscanner, Kiwi, Kayak/Momondo, ITA Matrix, Charters)
│   │   └── true_cost.py              # Door-to-door True Total Cost, WDC optimizer & self-transfer risk engine (supports stdin `-`)
│   └── assets/
│       ├── airports_hubs.json        # Curated 125+ airport, cluster, hub, charter & carrier fee dataset
│       └── report-template.md        # Dual-branch (Live Quotes vs Offline Breakeven) Flight Search Brief
└── tests/                            # Comprehensive unit, protobuf wire-decode, CLI, and compliance test suite
```

---

## Installation

Copy or symlink `skills/flight-finder` into your agent's skills directory:

- **Cross-agent global:** `cp -r skills/flight-finder ~/.agents/skills/flight-finder`
- **Antigravity (project):** `cp -r skills/flight-finder .agents/skills/flight-finder`
- **Antigravity (global):** `cp -r skills/flight-finder ~/.gemini/config/skills/flight-finder`
- **Codex / Cursor (personal):** `cp -r skills/flight-finder ~/.cursor/skills/flight-finder`
- **Claude Code (personal):** `cp -r skills/flight-finder ~/.claude/skills/flight-finder`

---

## Standalone CLI Usage (Zero External Dependencies — Python 3.10+)

```bash
# 1. Classify route & get tailored search strategy (supports city codes & regional aliases like CANARIES, TYO, ALL_POLAND)
python3 skills/flight-finder/scripts/route_classifier.py \
  --origin WARSAW --dest CANARIES --depart 2027-02-10 --return-date 2027-02-17 --baggage checked

# 2. Generate mode-scoped verified deep links (round-trip, open-jaw, or --legs multi-city)
python3 skills/flight-finder/scripts/search_links.py \
  --origin WAW,WMI --dest TFS --depart 2027-02-10 --return-date 2027-02-17 \
  --flex-days 3 --currency PLN --mode EUROPE_SHORT_HAUL --include-charters

# 3. Compare door-to-door True Total Cost via stdin JSON
python3 skills/flight-finder/scripts/true_cost.py --compare-json - --target-currency PLN <<'EOF'
[
  {"label": "Ryanair WMI->BGY", "base_fare": 59, "currency": "EUR", "carrier_profile": "RYANAIR", "legs": 2, "passengers": 2, "cabin_bags": 2, "origin": "WMI", "dest": "BGY"},
  {"label": "LOT WAW->LIN", "base_fare": 119, "currency": "EUR", "carrier_profile": "LEGACY_BASIC", "legs": 2, "passengers": 2, "cabin_bags": 2, "origin": "WAW", "dest": "LIN"}
]
EOF
```

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
