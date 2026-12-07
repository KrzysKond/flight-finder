# Booking Safety, Risk Rules & Anti-Hallucination Standards

Always consult these rules before finalizing any itinerary recommendation.

---

## 1. Iron Rule: Zero Fabricated Prices or Schedules
- **NEVER invent, guess, or recall from training memory** any live ticket price, flight number, departure time, or seat availability.
- Every figure in the final report MUST be explicitly tagged as one of:
  - `[VERIFIED LIVE: <engine/airline>, <YYYY-MM-DD HH:MM>]` — directly observed via live web/browser lookup in this session.
  - `[USER QUOTE]` — supplied directly by the user for auditing.
  - `[ESTIMATED FEE]` — standard ancillary/transfer estimate from `assets/airports_hubs.json`, clearly separated from live airfare.
- **Anti-Bot / CAPTCHA Compliance:** Never bypass CAPTCHAs, Cloudflare Turnstile, or anti-bot gates. If a portal blocks automated access, stop cleanly, switch to **Branch B** of `assets/report-template.md` (Fixed Non-Fare Cost & Breakeven Matrix), and deliver the 1-click deep links from `scripts/search_links.py`.

---

## 2. OTA vs. Airline Direct Decision Matrix

Booking directly with the operating airline is the default gold standard (faster disruption rebooking, direct refunds, transparent bags, EU261 clarity).

| Scenario | Verdict | Rationale |
| :--- | :--- | :--- |
| **Savings `< €35` (short-haul) or `< €60` / `< 8%` (long-haul)** | **ALWAYS BOOK DIRECT** | OTA admin fees, refund delays, and zero-help rebooking wipe out tiny savings |
| **Sketchy OTAs** (eDreams Prime, Opodo Prime, Kiwi.com, Gotogate, Mytrip, Travelgenio, BudgetAir) | **AVOID** unless savings `> €100+` AND traveler accepts zero-flexibility risk | Auto-renewing Prime subscription traps, €40–€80 refund fees, airline refuses to touch ticket until day of travel |
| **Ryanair via ANY OTA** | **HARD AVOID** | Triggers **Ryanair forced biometric/identity verification** and can lock passengers out of free online check-in (causing €55 airport check-in fees!) |
| **Reputable OTAs / Tour Operators** (Expedia, Booking.com Flights, Rainbow/TUI/Itaka/Čedok for charters) | **ACCEPTABLE** when savings `>= 10–15%` or `>= €80` (or charter-exclusive) | Verify baggage allowance, refund rules, and confirm a **6-character airline PNR** (or charter voucher) immediately |
| **Self-transfer / mixed-LCC itineraries** | **NEVER BOOK VIA OTA** — buy each leg direct from the operating airline | Eliminates OTA markup and preserves direct check-in & delay notifications |

---

## 3. Self-Transfer & Ticket Forfeiture Rules

### The No-Show Cascade
On a **single airline ticket** (`WAW → FRA → NRT → FRA → WAW`), skipping **any** segment automatically **cancels ALL remaining segments** (including the entire return!) with zero refund.

### Self-Transfer Minimum Buffer Thresholds (Enforced by `scripts/true_cost.py`)
- **Intra-EU (short-haul to short-haul):** `< 2.5h` = **`DO_NOT_BOOK`** | `2.5–3.9h` = `HIGH_RISK` (personal/cabin bag only, same terminal, Schengen-to-Schengen) | `4.0–5.9h` = `MODERATE` | `>= 6.0h` = `SAFE`.
- **Long-Haul Positioning (short-haul into separate long-haul ticket):** `< 5.0h` = **`DO_NOT_BOOK`** | `5.0–7.9h` = `HIGH_RISK` | `8.0–11.9h` = `MODERATE` | `>= 12.0h` / **overnight evening-before** = `SAFE` (strongly recommended outbound).

---

## 4. Payment, Currency, Error Fares & Document Rules

1. **Dynamic Currency Conversion (DCC) Trap:** Always pay in the **airline's native billing currency** using a zero-FX card (Revolut, Wise, multi-currency card). Decline Ryanair/Wizz Air/OTA "guaranteed conversion" (5–12% hidden markup).
2. **24-Hour Free Cancellation:**
   - **US-touching itineraries** (departing/arriving US, booked >=7 days ahead directly with airline): US DOT mandates **24h full cash refund** (or 24h free hold).
   - **EU carriers:** Not legally mandated, though LH Group, AF/KLM, BA, and LOT often offer voluntary 24h grace windows on direct bookings — verify before paying.
3. **EU261 / UK261 Coverage:** Applies to ALL flights (scheduled, LCC, **and charters**) departing the EU/UK, plus flights *to* EU/UK on EU/UK carriers. Arrival delay `>= 3h` or cancellation `< 14 days` out (airline fault) triggers **€250 / €400 / €600** (or £220 / £350 / £520 UK261) + duty of care.
4. **Error Fare Golden Rules** (when spotting mistake fares on Fly4Free / Secret Flying / Travel-Dealz):
   - **NEVER call or message the airline** to ask if the price is real (that alerts revenue management to pull and void the fare!).
   - Verify **13-digit e-ticket issuance** (`e-ticket number`, NOT just a 6-character PNR reservation code!).
   - Wait **7–14 days** after ticket issuance before booking non-refundable hotels, visas, or positioning flights.
5. **Passport Validity & Name Typos:**
   - Most non-EU destinations (Asia, Middle East, Americas, Africa) require **>= 6 months passport validity** past entry/return; non-EU travelers entering Schengen need **>= 3 months** validity + issued within last 10 years.
   - Check passenger name **character-for-character** against passport MRZ before paying (drop Polish diacritics cleanly: `Ł→L`, `Ś→S`, `Ż/Ź→Z`). Full name changes cost €110–€160+ on LCCs; minor typos (<=3 chars) are often fixed free ONLY within 24–48h via airline chat.
6. **Credit Card Chargeback Protection:** Pay with a credit card (or chargeback-enabled card) for insolvency protection.

---

## 5. Hidden-City Ticketing (Skiplagging) Policy
Do **not** proactively suggest hidden-city ticketing (`A → B → C` exiting at `B`) unless explicitly asked. If discussed, ALWAYS include all 4 mandatory warnings:
1. **One-way only:** Skipping `B → C` auto-cancels any return leg on the same ticket.
2. **No checked bags:** Checked bags (and gate-checked carry-ons on full flights!) go to `C`.
3. **IRROPS rerouting:** During disruptions, the airline's contract is to get you to `C` — they may reroute you nonstop `A → C`, skipping `B`.
4. **Loyalty risk:** Never attach a frequent flyer number; airlines ban repeat skiplaggers and claw back miles.
