# Flight Search Brief: [ORIGIN] -> [DESTINATION]

> **Search Mode:** `[PRIMARY_MODE]` (active modes: `[MODES]`)
> **Parameters:** `[Dates / Flexibility]` | `[Passengers]` | `[Cabin]` | `[Baggage Tier]` | `[Target Currency]`
> **Assumptions:** `[State any applied defaults clearly, e.g., 1 adult, personal bag, +/- 3 days flex, anchored to YYYY-MM-DD]`

---

## 1. Strategy Summary (Why This Engine Stack)
- **Route Classification:** `[EUROPE_SHORT_HAUL / REGIONAL_SHORT_HAUL / LONG_HAUL / CHARTER_CANDIDATE / HYBRID_POSITIONING]` (`~[X] km`)
- **Expanded Catchment / Positioning Hubs:** `[Metro catchment + positioning hubs if active]`
- **Top Savings Levers:**
  1. `[Lever 1]`
  2. `[Lever 2]`
  3. `[Lever 3]`

---

## 2. Cost Analysis & Decision Matrix

> **CHOOSE EXACTLY ONE BRANCH BELOW — DO NOT MIX THEM:**

### Branch A — Use ONLY When Live Fares Are Verified OR User Supplied Quotes
*Price Legend: `[VERIFIED LIVE: <source>, <YYYY-MM-DD HH:MM>]` | `[USER QUOTE]` | `[ESTIMATED FEE]`*

| Rank | Option / Routing | Carrier Profile | Headline Fare | True Door-to-Door Total | Baggage Included | Self-Transfer Risk | Price Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `[Routing]` | `[LCC / Legacy / Charter]` | `[Fare]` | **`[Total]`** | `[Exact kg/cm]` | `[PROTECTED / SAFE / MODERATE]` | `[VERIFIED LIVE / USER QUOTE]` |
| **2** | `[Routing]` | `[...]` | `[...]` | **`[...]`** | `[...]` | `[...]` | `[...]` |

- **True Cost Breakdown (`scripts/true_cost.py`):** `[Base + Bags [ESTIMATED] + Airport Transfers [ESTIMATED] + Positioning/Hotel = Total]`
- **Wizz Discount Club / Bundle Breakeven (if Wizz Air):** `[Result]`

### Branch B — Use When Live Fares Are Unavailable OR Blocked by Anti-Bot/CAPTCHA
*(OMIT the ranked fare table above — NEVER invent or estimate live airfares!)*

**Fixed Non-Fare Cost & Breakeven Matrix** *(computed via `true_cost.py --base-fare 0` — `[ESTIMATED FEE]`)*:

| Candidate Strategy | Airport Transfer Cost & Time | Est. Baggage / Seat Add-On | Positioning / Hotel Overhead | Fixed Non-Fare Floor | Breakeven Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `[e.g., Ryanair WMI->BGY]` | `[€X / Nm RT]` | `[€Y]` | `[€0]` | **`[€X+Y]`** | `[Must beat Legacy WAW->LIN headline by >= €Z to win door-to-door]` |
| `[e.g., Legacy WAW->LIN]` | `[€X / Nm RT]` | `[€0]` | `[€0]` | **`[€X]`** | `[Baseline]` |

- **2-Minute Live Execution Order:**
  1. `[First link to click + exact filter/check]`
  2. `[Second link to click + what to compare]`
  3. `[Paste quotes back into chat to run Branch A true-cost ranking!]`

---

## 3. Ready-to-Click Verified Deep Links *(Include ONLY Sections Active for This Mode!)*

### Core Search Links
- **Google Flights (Exact `tfs`):** `[URL]` *(Fallback: `[URL]`)*
- **Skyscanner:** `[URL]` *(Whole-Month if flexible: `[URL]`)*

### Europe Short-Haul & LCC Discovery *(Include ONLY when `EUROPE_SHORT_HAUL` or `UNKNOWN_ROUTE` is active — OMIT for pure Long-Haul!)*
- **AZair (Flexible LCC / Multi-Airport):** `[URL]`
- **Kiwi.com *(DISCOVERY ONLY — book each leg direct on airline!)*:** `[URL]`
- **Route/Fare Checkers:** `https://www.flightconnections.com/` | `https://www.ryanair.com/gb/en/fare-finder`

### Long-Haul, ITA Matrix & Positioning Hubs *(Include ONLY when `LONG_HAUL`, `HYBRID_POSITIONING`, or `UNKNOWN_ROUTE` is active!)*
- **Kayak / Momondo:** `[Kayak URL]` | `[Momondo URL]`
- **ITA Matrix v5 Copy-Paste Spec** (`https://matrix.itasoftware.com/search`):
  - **Mode:** `[Round-trip / One-way / Multi-city]`
  - **Origin(s) / Slices:** `[Origins or Slices]`
  - **Routing Codes:** `[e.g., N / F F? / F F? F?]`
  - **Extension Codes:** `[e.g., -overnight; minconnect 90]`
- **Positioning Hub Deep Links** *(when `HYBRID_POSITIONING` active)*:
  - **`[Hub 1, e.g., BER]`:** Google Flights `[URL]` | Kayak `[URL]`
  - **`[Hub 2, e.g., VIE]`:** Google Flights `[URL]` | Kayak `[URL]`

### Charter & Package Arbitrage Portals *(Include ONLY when `CHARTER_CANDIDATE` is active!)*
- **Poland Flight-Only:** Rainbow (`https://r.pl/bilety-czarterowe`) | TUI (`https://www.tui.pl/tanie-bilety-lotnicze`) | Itaka (`https://www.itaka.pl/bilety-lotnicze/`)
- **Package Arbitrage:** Wakacje.pl (`https://www.wakacje.pl/`) | Anex Tour (`https://anextour.com.pl/`) | Fly.pl (`https://fly.pl/`)
- **CEE / DE / UK Charters:** Čedok CZ (`https://www.cedok.cz/`) | L'TUR DE (`https://www.ltur.com/de/flug`) | TUI fly (`https://www.tuifly.com/en/home/search`) | TUI UK (`https://www.tui.co.uk/flight/`)
- **Deal Trackers:** Fly4Free (`https://www.fly4free.pl/`) | WakacyjniPiraci (`https://www.wakacyjnipiraci.pl/`) | Travel-Dealz (`https://travel-dealz.com/`)

---

## 4. Risk Flags & Booking Execution Checklist
- [ ] **Book Direct:** Re-price metasearch hits directly on the operating airline (avoid sketchy OTAs & NEVER book Ryanair via OTA).
- [ ] **Baggage & Check-In:** `[Exact cm/kg limits + free check-in window + printed boarding pass check if RAK/AGA/TIA/AYT + 15-16 kg narrowbody charter check if exotic]`.
- [ ] **FX / Payment:** Pay in airline's native billing currency with a zero-FX card (decline DCC).
- [ ] **Self-Transfer / Transit Visa / Charter Warnings:** `[Buffer tier + UK ETA / US ESTA / Egypt ECAA / UK APD / tentative 24-48h charter times if applicable]`.
