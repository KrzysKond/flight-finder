# Europe & Short-Haul Flight Search Playbook

Use this playbook whenever `route_classifier.py` activates `EUROPE_SHORT_HAUL` (intra-Europe, UK, Canary Islands, Madeira, Mediterranean, Caucasus, and near-MENA/Gulf LCC corridors).

---

## 1. Engine Division of Labor (Why One Tool Fails)

| Engine | What It Sees Best | Blind Spots / Traps | Action Rule |
| :--- | :--- | :--- | :--- |
| **AZair** (`azair.eu`) | Flexible date ranges, multi-airport combos (`WAW (+WMI)`), cheap LCC virtual interlines (Ryanair, Wizz Air, easyJet, Volotea, Pegasus, Transavia), WDC pricing, open-jaw (`samedep=false`), Schengen-only transfers | Does **not** reliably index legacy GDS fares (LOT, Lufthansa, AF/KLM, BA) or tour-operator charters | **Primary engine** for flexible dates, weekend hunts, and `Anywhere` LCC discovery |
| **Skyscanner** | Whole-month cheapest calendar (`oym`/`iym`), `Everywhere` search, hybrid LCC + regional carriers (SAS, Norwegian, Vueling, Aegean, Iberia Express, TAP, LOT) | Headline prices frequently come from sketchy OTAs with €20–€60 payment/admin markups | Use for **discovery**, then **re-price and book directly on the airline website** |
| **Google Flights** | Clean date-grid & price-graph, price-level indicator (low/typical/high), baggage-inclusive filters, legacy carriers | Misses some LCC self-transfers, lags on flash Wizz/Ryanair promos, omits Polish/EU charters | Always cross-check legacy carriers here when traveling with **cabin or checked bags** |
| **Kiwi.com** | Multi-hop self-transfers, mixed LCC combos, Nomad multi-city loops | Heavy OTA markup, strict exclusions on Kiwi Guarantee, forced Ryanair biometric traps | **ROUTE DISCOVERY ONLY** — extract flight numbers/dates and book each leg direct on the airline |
| **Route & Fare Finders** | **FlightConnections** (`flightconnections.com` — verify which airlines actually fly nonstop before searching!), **Ryanair Fare Finder** (`ryanair.com/gb/en/fare-finder`), **Wizz Air Fare Finder** | Single-carrier or schedule-only views | Check FlightConnections first on obscure routes to know which carriers/seasons exist |

---

## 2. Core Short-Haul Tactics

### A. Always Split Carriers & Exploit Wizz Local-Currency Pricing
Ryanair, Wizz Air, easyJet, Vueling, Transavia, Norwegian, Eurowings, and Volotea price legs independently as one-ways.
- **Split Carriers:** Fly outbound on Wizz Air (`WAW → BCN`), return on Ryanair (`BCN → WMI`) or Vueling — zero round-trip penalty on LCCs.
- **Wizz Air Local-Currency Hack:** Wizz Air bills in the **departure country's currency** (`PLN` out of Poland, `HUF` out of Hungary, `RON` out of Romania, `GBP` out of UK, `EUR` out of Eurozone). Buying **two separate one-ways** in each departure country's native currency with a zero-FX card (Revolut/Wise) avoids Wizz Air's inflated return-leg conversion rate (often saving 5–10%).
- **Legacy Exception:** LOT, Lufthansa, AF/KLM, BA, Swiss, Austrian still penalize one-ways heavily on many EU routes — keep legacy fares round-trip or open-jaw.

### B. AZair Power Flags (`scripts/search_links.py`)
- **Automated by `search_links.py`:** Multi-airport labels (`Warsaw [WAW] (+WMI)`), safe default layover bounds (`minHourStay=3:00`, `maxHourStay=12:00`), and **no cross-airport ground transfers** (AZair's `transfer=true` checkbox literally means *"Allow ground transfer between airports"* — it is **omitted by default**; pass `--allow-airport-change` only when explicitly wanted!).
- **Optional CLI flags:** Pass `--wizz-club` (`wizzxclub=true`) for WDC pricing and `--schengen-only` (`schengen=true`) to avoid non-Schengen border queues/UK ETA.
- **Open-jaw weekend hack:** Use `--open-jaw-return-origin` (e.g., fly into `BGY`, take a regional train, fly home from `VCE` or `BLQ`).

### C. Rail vs. Air Check (`< 600 km`)
On short Central/Western European corridors (`WAW–BER`, `KRK–VIE`, `KRK–PRG`, `WRO–BER`, `PAR–LON`, `MIL–ROM`, `MAD–BCN`), compare door-to-door rail (**PKP Intercity SuperPromo International** €19–€29, **DB Sparpreis**, **Eurostar**, **Frecciarossa**) against flying — rail includes unlimited luggage, city-center arrival, and zero 2h airport buffer.

### D. Baggage Crossover (When Legacy Beats LCC)
Always run `scripts/true_cost.py` with exact bag counts. A €45 Ryanair RT + Priority cabin bag (~€44 RT) + secondary airport bus (~€36 RT) = **€125**, frequently costing MORE than a €115 legacy fare into the main city airport with an 8 kg overhead bag included. Also compare **10 kg checked bags** (`--bags-10kg`) vs 20 kg bags on Ryanair/Wizz Air.

---

## 3. European LCC Baggage, Check-In & Hidden-Fee Traps

| Carrier | Free Personal Item (Under-Seat) | Overhead Cabin Bag | Key Traps & Fines |
| :--- | :--- | :--- | :--- |
| **Ryanair** | `40 x 30 x 20 cm` (must fit sizer) | `55 x 40 x 20 cm` (10 kg) — Priority/Regular | Free online check-in **24h–2h** pre-flight; airport check-in penalty **€55/leg** (€60 Spain). Gate oversized fine **€70–€75**. **PRINTED BOARDING PASS MANDATORY** departing **Morocco (`RAK`/`AGA`), Turkey (`AYT`), Albania (`TIA`)** (mobile passes rejected -> €55 fine!). Families with children `<12`: 1 adult MUST buy a paid seat (up to 4 kids get free adjacent seats). Decline Ryanair FX conversion! |
| **Wizz Air** | `40 x 30 x 20 cm`, max **10 kg** | `55 x 40 x 23 cm` (10 kg) — WIZZ Priority | Free online check-in **24h–3h** pre-flight; airport check-in penalty **€40–€50/leg**. **WDC Standard €39.99/yr** (member+1) & **Group €69.99/yr** (member+5): €10 ticket discount requires base leg fare **`>= €29.99`** (Premium tiers: `>= €19.99`) + €5/checked bag. |
| **easyJet** | `45 x 36 x 20 cm`, max **15 kg** (most generous!) | `56 x 45 x 25 cm` (15 kg) — Up Front/add-on | Gate oversized penalty **~€60/£60**. |
| **Vueling / Transavia** | `40 x 30 x 20 cm` | Paid add-on on Basic fares | Compare Optima/bundle fare vs Basic + bag + seat. |
| **Norwegian / Eurowings** | Norwegian `30x20x38 cm` (10 kg); Eurowings `40x30x25 cm` | Excluded on LowFare / Basic | LowFare+ / SMART bundles often beat a-la-carte bag + seat. |
| **Volotea** | `40 x 30 x 20 cm` | Paid add-on | Megavolotea subscription reduces fares & bags for frequent Southern EU flyers. |
| **Pegasus** | **`40 x 30 x 15 cm`, max 3 kg** (Light fare!) | Paid add-on | **TRAP:** Pegasus Light fare enforces a tiny **3 kg** bag limit! Always price Saver bundle vs Light. |

---

## 4. Secondary Airport Trap Check (Always Price Door-to-Door)

| City | Primary Airport | Secondary LCC Trap | Typical Round-Trip Transfer Penalty |
| :--- | :--- | :--- | :--- |
| **Paris** | `CDG` / `ORY` | `BVA` (Beauvais) | ~€36 RT & ~2h50m bus |
| **London** | `LHR` / `LGW` / `LCY` | `STN` / `LTN` | ~€44–€48 RT & ~1h30m–1h45m |
| **Frankfurt** | `FRA` | `HHN` (Hahn) | ~€44 RT & ~3h40m bus |
| **Brussels** | `BRU` | `CRL` (Charleroi) | ~€38 RT & ~2h00m bus |
| **Milan** | `LIN` / `MXP` | `BGY` (Bergamo) | ~€20 RT & ~2h00m bus |
| **Venice** | `VCE` | `TSF` (Treviso) | ~€24 RT & ~2h10m bus |
| **Barcelona** | `BCN` | `GRO` (Girona) / `REU` (Reus) | ~€34–€39 RT & ~2h40m–3h10m |
| **Stockholm** | `ARN` | `NYO` (Skavsta) | ~€44 RT & ~2h50m bus |
| **Oslo** | `OSL` | `TRF` (Torp) | ~€52 RT & ~3h30m bus/train |
| **Vienna** | `VIE` | `BTS` (Bratislava) | ~€20 RT & ~2h10m bus |
| **Amsterdam** | `AMS` | `EIN` (Eindhoven) | ~€48 RT & ~3h10m bus/train |
| **Warsaw** | `WAW` | `WMI` (Modlin) / `RDO` (Radom) | WMI ~€14 RT (~1h50m); RDO ~€24 RT (~3h00m) |
| **Tbilisi** | `TBS` | `KUT` (Kutaisi — Wizz hub) | ~€18 RT & ~7h00m bus! |

---

## 5. Short-Haul Self-Transfer & UK ETA Warning
1. Buffer `< 2.5h` → **DO NOT BOOK**. Buffer `2.5h–3.9h` → `HIGH_RISK` (cabin bag only, same terminal, Schengen-to-Schengen). Buffer `>= 4.0h` (or `>= 6.0h` non-Schengen/checked bag) → workable.
2. **UK ETA (£16) Self-Transfer Boarding Denial Trap:** EU/Polish citizens doing an AZair/Kiwi self-transfer via `STN`, `LTN`, `LGW`, or `LHR` MUST clear UK border control landside — without a valid **UK Electronic Travel Authorisation (ETA)**, the first airline WILL DENY BOARDING! Use `--schengen-only` on AZair to avoid UK transits.
3. On leisure routes (Canaries, Madeira, Greece, Turkey, Egypt, Cyprus), ALWAYS cross-check **direct charters** (`references/charters.md`) before accepting a 2-hop LCC self-transfer!
