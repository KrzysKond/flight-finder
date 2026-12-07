# Charter Flight Search Playbook (Poland & Europe)

Use this playbook whenever `route_classifier.py` activates `CHARTER_CANDIDATE` (leisure/exotic charter corridors from Europe, last-minute `<= 14 days`, or 6–15 day charter rotation stays).

**Why Charters Matter:** Google Flights, AZair, and ITA Matrix are largely **blind** to tour-operator charter seats. On leisure and exotic routes, charters routinely beat scheduled flights by **30–70%**, fly from regional airports (`WAW`, `KTW`, `POZ`, `GDN`, `WRO`, `KRK`, `RZE`, `PRG`, `BRQ`, `OSR`, `BER`, `FRA`, `MUC`, `LEJ`), include **free airport check-in**, and usually include checked baggage.

---

## 1. Verified Charter Portals & Neighboring Markets

### Poland (Strongest Flight-Only Charter Market in CEE)
| Portal / Source | Verified URL | Strengths & Coverage |
| :--- | :--- | :--- |
| **Rainbow Tours** | `https://r.pl/bilety-czarterowe` | **#1 Polish flight-only charter portal**, incl. true nonstop **LOT 787 Dreamliner** exotic charters (`ZNZ`, `PUJ`, `CUN`, `HKT`, `KBV`, `CMB`, `PQC`, `VRA`, `MBA`, `NOS`, `SLL`) + Canaries, Greece, Turkey, Egypt, Spain |
| **TUI Poland** | `https://www.tui.pl/tanie-bilety-lotnicze` | Broad regional Polish network (`WAW`/`KTW`/`GDN`/`POZ`/`WRO`/`KRK`/`RZE`). **Trap:** verify checked-bag inclusion (some TUI flight-only tariffs unbundle checked bags!) |
| **Itaka** | `https://www.itaka.pl/bilety-lotnicze/` | Strong Canaries, Madeira (`FNC`), Greece, Egypt, Albania, Cape Verde (`SID`/`BVC`), Zanzibar, Madagascar (`NOS`), Oman (`SLL`), Sri Lanka |
| **Wakacje.pl** | `https://www.wakacje.pl/` | **#1 Polish Charter Package Arbitrage engine** (aggregates ~100 tour operators incl. Coral Travel, Anex, Exim, Grecos, Rainbow, Itaka) |
| **Anex Tour / Fly.pl** | `https://anextour.com.pl/` / `https://fly.pl/` | Additional Polish charter/package inventory (Turkey, Egypt, Greece, Spain, Thailand) |
| **eSky / Coral Travel** | `https://www.esky.pl/` / `https://www.coraltravel.pl/` | eSky flags selected charters with a badge; Coral Travel focuses on packages (check via Wakacje.pl for package arbitrage) |

### Czechia, Germany & Western Europe (Huge Leverage for Polish & EU Travelers)
| Portal / Carrier | Verified URL | Strengths & Coverage |
| :--- | :--- | :--- |
| **Čedok (CZ)** | `https://www.cedok.cz/` | **Goldmine for Southern Poland (`KRK`/`KTW`/`WRO`):** operates **LOT 787 Dreamliner** exotic charters directly out of **`PRG`, `BRQ`, and `OSR` (Ostrava — 1h from Katowice!)** |
| **L'TUR (DE)** | `https://www.ltur.com/de/flug` | King of German last-minute charter dumps from `BER`, `FRA`, `MUC`, `DUS`, `HAM`, `LEJ`, `DRS` (rail-accessible from `WRO`/`POZ`/`SZZ`) |
| **TUI fly (DE/EU) & TUI UK** | `https://www.tuifly.com/en/home/search` / `https://www.tui.co.uk/flight/` | Direct EU leisure + UK long-haul Caribbean/Mexico flight-only charters |
| **Direct Leisure Carriers** | Condor (`condor.com` — watch *Eintagsfliegen* flash sales!), Smartwings (`smartwings.com`), Corendon (`corendonairlines.com`), SunExpress (`sunexpress.com`), Neos (`neosair.it`), Discover Airlines, Edelweiss | Often sell clean **one-way** leisure tickets directly (unlike many tour operators); operating fleet also includes **Enter Air**, **Buzz (Ryanair Sun)**, **Electra Airways**, **SkyUp MT** |

### Deal Trackers (Unsold Seat Dumps)
- **Fly4Free (PL):** `https://www.fly4free.pl/` — fastest alerts for Polish charter price crashes (299–699 PLN RT Europe/Canaries/Egypt; 1,499–2,499 PLN RT exotic Dreamliner charters).
- **WakacyjniPiraci (PL):** `https://www.wakacyjnipiraci.pl/` — spots charter + cheap hotel packages priced below flight-only.

---

## 2. Charter Search Mechanics (Do NOT Search Like Scheduled Flights!)

1. **Match Fixed Rotation Cycles:** Charters run on rigid **7, 10, 11, or 14-day** loops on specific weekdays (e.g., Wed/Sat). Searching an arbitrary 5-day window returns zero flights!
2. **Last-Minute Drop Window (T-14 to T-1 Days):** Pre-purchased unsold seats drop steeply at **T-14**, **T-7**, and **T-48h**. Empty-leg one-ways can fall under €50–€100.
3. **Charter Package Arbitrage ("Pakiet tańszy niż sam lot"):**
   - Whenever flight-only charter fares look high, search **Wakacje.pl / Rainbow / TUI / Itaka / L'TUR** for the cheapest 7-day **flight + 2*/3* hotel** package.
   - Subsidized contracted rooms frequently make a full package (flight + 20 kg bag + airport transfer + basic room) **cheaper than the flight alone**! (Notify the local rep if skipping the hotel bus so they don't hold departure.)
4. **Charter One-Way + LCC One-Way Combo:** Fly out on a cheap last-minute charter one-way (e.g., `KTW → TFS` or `WAW → HER`), return on Ryanair/Wizz Air/Vueling on your exact date — **EXCEPT EGYPT (see ECAA ban below!)**.

---

## 3. Critical Charter Traps & Passenger Rights

### A. EGYPT ECAA CHARTER-RETURN BOARDING BAN (STRANDING RISK!)
Egyptian Civil Aviation Authority (**ECAA**) strictly polices resort charters (`HRG`, `SSH`, `RMF`):
- **Return ticket mandatory:** Arriving on a one-way charter without a valid matching return risks **denied boarding**.
- **28-day & same-airport rule:** Departing on a different charter carrier requires a stay **`<= 28 days`** AND departure from the **exact same Egyptian airport** where you landed.
- **Scheduled vs. Charter mixing risk:** Mixing scheduled arrival + charter return (or vice versa) outside strict ECAA exemptions (`<= 28 days`, same airport, carrier-approved) frequently causes **denied boarding at Hurghada/Sharm check-in**! Verify explicitly with the operating airline before combining tickets to Egypt.

### B. Narrowbody Technical Fuel-Stop & Baggage Trap vs. LOT 787 Dreamliner
Polish tour operators market Boeing 737 MAX / 737-800 exotic charters (**Enter Air**, **Smartwings**) to `ZNZ`, `MBA`, `SLL`, `SID`, `BVC`, `CMB` as *"bezpośredni"* (direct) when they actually make a **~1h technical refueling stop** (e.g., in `HRG` or `LPA`) AND cut checked luggage to **15–16 kg** (cabin **5 kg** on Enter Air)!
- **Pro Upgrade Tip:** Compare against true nonstop widebody **LOT 787 Dreamliner** charters (sold via **Rainbow**, **Itaka**, **Čedok**): full **20 kg checked bag**, no fuel stop, AND paid **Premium Economy / Business Class (lie-flat!) seat upgrades** are often available at a fraction of legacy Business fares!
- **Free Airport Check-In:** Unlike Ryanair/Wizz Air (€45–€55 penalty), **airport check-in is FREE on charters** (you check in at the desk with your passport + tour voucher).
- **Exotic Entry Extras:** Flag mandatory destination extras like **Zanzibar's $44 Inbound Travel Insurance** (required regardless of personal insurance) and onward-ticket proof on one-way exotic charters.

### C. Tentative Schedules (24–48h Rule)
Charter flight times shown at booking are **provisional** and can shift by hours (or day↔night) until **24–48h pre-departure**. NEVER book a tight self-transfer or non-refundable train immediately after a charter arrival (`>= 6–8h` or overnight buffer).

### D. EU261 Rights Fully Apply to Charters!
EU Regulation **261/2004 applies 100% to charters** departing the EU (or returning to the EU on an EU carrier: Enter Air, Smartwings, LOT, Buzz, Condor, TUI fly, Neos):
- **3h+ arrival delay or cancellation `< 14 days` out** (airline fault): **€250** (`<=1,500 km`), **€400** (`1,500–3,500 km` or intra-EU `>1,500 km`), or **€600** (`>3,500 km` extra-EU) claimed from the **operating airline**, plus meals/hotel duty of care.
- **Package Dual-Claim Bonus:** On a holiday package (flight + hotel), claim EU261 from the **operating airline** AND price reduction / ruined-holiday damages from the **tour operator** under EU Package Travel Directive / Polish *Ustawa o imprezach turystycznych*.

---

## 4. Seasonal Charter Map (Poland & Central Europe)
- **Year-Round:** Canary Islands (`LPA`, `TFS`, `FUE`, `ACE`), Madeira (`FNC`), Egypt (`HRG`, `SSH`, `RMF`), Morocco (`AGA`), Turkey (`AYT` peak Apr–Nov).
- **Summer (May–Oct):** Greek islands (`HER`, `CHQ`, `RHO`, `CFU`, `ZTH`, `KGS`, `JTR`), Bulgaria (`BOJ`, `VAR`), Albania (`TIA`), Tunisia (`MIR`, `DJE`, `NBE`), Cyprus (`LCA`, `PFO`), Balearics (`PMI`, `IBZ`), Croatia (`SPU`, `DBV`), Italy (`CTA`, `PMO`), Spain/Portugal (`AGP`, `ALC`, `FAO`).
- **Winter Exotic (Nov–Apr):** Zanzibar (`ZNZ`), Kenya (`MBA`), Cape Verde (`SID`, `BVC`), Oman (`SLL`, `MCT`), Dominican Republic (`PUJ`), Mexico (`CUN`), Cuba (`VRA`), Thailand (`HKT`, `KBV`), Sri Lanka (`CMB`), Maldives (`MLE`), Vietnam (`PQC`), Madagascar (`NOS`).
