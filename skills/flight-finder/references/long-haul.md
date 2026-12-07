# Long-Haul Flight Search Playbook

Use this playbook whenever `route_classifier.py` activates `LONG_HAUL` or `HYBRID_POSITIONING` (intercontinental flights). **Do NOT rely on AZair for long-haul** — it misses legacy GDS interline fares, alliances, open-jaw pricing, and fare buckets.

---

## 1. Long-Haul Engine Stack

| Priority | Engine | Exact Purpose |
| :--- | :--- | :--- |
| **1** | **Google Flights** | Multi-airport calendar sweep, date grid, open-jaw & multi-city pricing, price history check, baggage filter, direct airline handoff |
| **2** | **ITA Matrix v5** (`matrix.itasoftware.com`) | Surgical multi-origin (`WAW, KRK, BER, VIE, PRG`) 30-day calendar sweeps, alliance/carrier/POS/routing-code/fare-bucket (`bc=`) hunting |
| **3** | **Kayak & Momondo** | Cross-check consolidator & OTA fare divergences (apply OTA vs Direct safety rule in `references/booking-safety.md`) |
| **4** | **Airline Direct & Stopover Portals** | Verify Basic vs Standard baggage rules, unlock free/subsidized stopovers, check Mainland Chinese EU–Asia fares |
| **5** | **Deal Trackers + Exotic Charters** | Check `travel-dealz.com`, `fly4free.pl`, `secretflying.com`, AND widebody charters (`references/charters.md`) for leisure long-haul (`ZNZ`, `PUJ`, `CUN`, `HKT`, `CMB`, `MLE`, `PQC`) |

---

## 2. Hub Positioning, Rail&Fly & The UK APD Trap

Departing directly from captive home hubs (`WAW`, `KRK`, `GDN`, `WRO`, `POZ`, `KTW`, `FRA`, `ZRH`, `LHR`) often carries a **€250–€900 Economy** or **€800–€2,500+ Business Class** hub premium.

### Best European Positioning Hubs by Target Region
- **North America:** `DUB` (€0 APD + US Preclearance!), `BER`, `FRA`, `AMS`, `MAD`, `LIS`, `ARN`, `OSL`, `CPH`, `FCO`, `MXP`, `VIE`, `PRG`
- **Asia / Oceania:** `BER`, `FRA`, `MUC`, `VIE`, `PRG`, `BUD`, `IST`, `ATH`, `MXP`, `FCO`, `AMS`, `HEL`, `ARN`, `CPH`, `SOF`
- **South America:** `MAD`, `LIS`, `CDG`, `AMS`, `FRA`, `FCO`, `LHR`
- **Business / Premium Economy Arbitrage Hubs (Even From Mega-Hubs!):** `ARN`, `OSL`, `CPH`, `DUB`, `MXP`, `FCO`, `MAD`, `BUD`, `ATH`, `PRG`, `SOF`, `AMS`, `BRU`, `LIS` — regularly **30–55% cheaper** than `FRA`/`ZRH`/`LHR`/`WAW`.

### UK Air Passenger Duty (APD) Trap
Originating a separate long-haul ticket from `LHR`, `LGW`, or `MAN` triggers steep **UK APD** (~£90+ Economy / **£200–£224+ Business/First**). Never recommend `LHR` for separate-ticket Business Class positioning — test **`DUB`** (zero APD + US Preclearance), `AMS`, `ARN`, `OSL`, or `INV` (APD-exempt Scottish Highlands) instead!

### Rail Positioning & `Rail&Fly` (Central Europe Secret Weapon)
- **Deutsche Bahn `Rail&Fly`:** Bundled with Lufthansa, Condor, Qatar, Emirates, Etihad, and Singapore Airlines tickets — gives a **protected rail connection** straight to `FRA`/`MUC`/`BER`/`DUS` with **zero luggage fees**!
- **PKP Intercity SuperPromo International:** €19–€29 direct trains from Poland (`WAW`/`POZ`/`WRO`/`KRK`/`KTW`) to `BER`, `VIE`, and `PRG` — frequently beats LCC positioning flights once checked baggage + airport transfers are counted.

### Mandatory Positioning Math & Buffer Rule
Always audit with `scripts/true_cost.py` including `--positioning-cost-eur`, `--positioning-bag-eur` (LCC checked bag on positioning leg!), and `--overnight-hotel-eur`:
- **Never `< 5h`** before a separate long-haul ticket (`DO_NOT_BOOK`).
- **Strongly prefer overnight arrival** outbound: missing leg 2 forfeits your entire long-haul ticket (including return!) as a **no-show**.

---

## 3. Fare Rules & Pricing Levers (Why Dates Shift Prices 40–65%)

1. **Cat 6 Saturday-Night Minimum Stay:** Legacy transatlantic & EU–Asia fares often plummet **40–65%** simply by extending a trip by 1 day to include a **Saturday night** (or hitting a 6-day/7-day minimum stay).
2. **Cat 5 Advance Purchase Cliffs:** Major fare buckets close at **28, 21, 14, and 7 days** before departure — booking 1 day before a cliff can save hundreds.
3. **Sales City / Point-of-Sale (POS) Arbitrage:** On ITA Matrix, changing *Sales City* (e.g., to origin city or destination city) can unlock lower local inventory buckets.
4. **Mainland Chinese Carriers on Europe–Asia (Top Price Disruptor):**
   - **Carriers:** Air China (`CA`), China Eastern (`MU`), China Southern (`CZ`), Hainan (`HU`), Sichuan (`3U`), XiamenAir (`MF`), Juneyao (`HO`).
   - **Upside:** Routinely **40–60% cheaper** (€380–€550 RT EU → Japan/Korea/SE Asia/Australia), include 1–2 checked bags, AND offer **free transit hotels** (`PEK`, `CAN`, `TFU`, `XMN`) plus **240h TWOV / visa-free EU passport transit**.
   - **Mandatory Caveats:** (a) Strict Chinese airport lithium/powerbank rules (clear mAh labels; domestic legs require **CCC-certified** powerbanks), (b) Great Firewall requires a **roaming eSIM or pre-installed VPN** during layovers, (c) slower IRROPS rebooking than top EU/Gulf hubs.

---

## 4. ITA Matrix v5 Power Syntax

Enter into `matrix.itasoftware.com/search` (separate **Routing Codes** and **Extension Codes** boxes — **no leading `/`** in Extension Codes; separate multiple extensions with `;`):

| Goal | Box | Syntax |
| :--- | :--- | :--- |
| Multi-origin hub sweep | Departing from | `WAW, KRK, BER, VIE, PRG` |
| Force nonstop only | Routing Codes | `N` |
| **Max 1 stop** (1–2 segments) | Routing Codes | **`F F?`** *(NOT `F?`, which is nonstop only!)* |
| **Max 2 stops** (1–3 segments) | Routing Codes | **`F F? F?`** |
| Force marketing / operating carrier | Routing Codes | `C:TK+` / `O:NH+` |
| Force / exclude transit hub | Routing Codes | `X:IST` / `~LHR` |
| Restrict to alliance | Extension Codes | `alliance star-alliance` / `oneworld` / `skyteam` |
| Exclude airlines | Extension Codes | `-AIRLINES BA AA` |
| No overnight layovers + connection bounds | Extension Codes | `-overnight; minconnect 90; maxconnect 300` |
| Cap total duration (e.g. 18h) | Extension Codes | `maxdur 1080` |
| Target fare bucket / exclude Light fares | Extension Codes | `f bc=y\|bc=b\|bc=m` / `f ~..LGT` *(carrier-dependent; check Fare Rules)* |

**Booking a Matrix find:** Matrix doesn't sell tickets. Use the **ITA Matrix PowerTools** browser userscript (deep-links directly to airline booking pages), **BookWithMatrix**, or rebuild exact flights on Google Flights / airline Multi-City.

---

## 5. Open-Jaw, Stopovers & Long-Haul Traps

### Open-Jaw & Double Open-Jaw
Fly `WAW → NRT`, return `KIX → WAW` (or double open-jaw `BER → LAX`, `SFO → WAW`). Price in **Multi-City** mode (NOT two one-ways — legacy one-ways cost 70–150% of RT).

### High-Value Airline Stopover & Transit Hotel Programs
| Airline | Hub | Perk | Key Condition |
| :--- | :--- | :--- | :--- |
| **Turkish Airlines** | `IST` | (1) *Stopover in Istanbul*: voluntary >=20h stay, free 1n 4* Eco / 2–3n 5* Biz (**country-pair restricted!**); (2) *Free Transit Hotel*: involuntary shortest connection >=12h Eco / >=9h Biz; (3) *Touristanbul* free tour (6–24h) | Verify route eligibility & claim >=72h pre-flight |
| **Etihad Airways** | `AUH` | Up to **2 free hotel nights** in Abu Dhabi via *Etihad Stopover* | Book multi-city on Etihad.com (eligible round-trip fares) |
| **Saudia** | `JED`/`RUH` | **Free 96h transit e-visa** + 1 free hotel night (when promo active) | Apply during checkout on Saudia.com |
| **Icelandair** | `KEF` | Up to **7 days** in Iceland for €0 extra airfare | Transatlantic routing via Stopover tool |
| **TAP Air Portugal** | `LIS`/`OPO` | Up to **10 days** for €0 extra airfare + partner hotel discounts | Book via TAP Stopover tool |
| **Qatar Airways** | `DOH` | Subsidized 4*–5* luxury hotels via *Discover Qatar* (~$14–$25+/night) | Book with confirmed QR PNR |
| **Iberia / Finnair / Oman Air / Singapore** | `MAD`/`HEL`/`MCT`/`SIN` | Multi-day low/zero-airfare stopover + partner hotel discounts | Book via airline Multi-City / Stopover portal |
| **Emirates** | `DXB` | *Dubai Connect*: free hotel/meals/transfers on **forced** shortest 8–24h connection | Only if no shorter connection existed at booking |
| **Air China / China Southern / XiamenAir** | `PEK`/`CAN`/`XMN` | Free overnight transit hotel on long connecting layovers | Verify booking class eligibility & book hotel in airline app |

### Long-Haul Traps
1. **Basic Economy / Light Fare Trap:** Transatlantic & EU–Asia Light fares exclude checked bags (~€60–€90/direction) and free seat selection — price Standard Economy upfront.
2. **One-Way Long-Haul Exceptions:** Skip overpriced legacy one-ways; check **Norse Atlantic**, **Condor**, **French bee**, **LEVEL**, **ZIPAIR**, **Scoot** (`ATH`/`BER`/`VIE`→`SIN`), **AirAsia X**, **Icelandair**, or **one-way exotic charters** (`references/charters.md`).
3. **Transit Visa Trap:** Routing via `LHR` (UK ETA/DATV), `YYZ`/`YVR` (Canada eTA), or `JFK`/`MIA`/`LAX` (**US ESTA — US has NO sterile airside transit!**) blocks boarding if missing. Always flag!
