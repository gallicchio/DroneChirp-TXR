# Line 1: the 50 mOhm rail shunts (C42389461, HoYH0805-3/4W-50mR-1%)

Research only (2026-12-18). Stock and prices are from JLCPCB's parts API through the private copy
`build/rc3/a24s/s1/rtools/jlc_api.py`; each figure carries the time the API answered. Datasheets fetched for this note
are in `build/rc3/a24s/s1/datasheets/` (text copies in `datasheets/txt/`). Page numbers are PDF pages (pdftotext page
breaks), which match each sheet's own footer where it has one.

**Short answer.** Drop-in: **C55469589, Walter Elec STE0805MW75R050F** (50 mOhm, 0.75 W, +-1 %, +-50 ppm/C, MnCu
alloy, the same 2.10 x 1.35 mm body and the same recommended land as the fitted HoYH0805): 4000 in stock at
12:24:31, $0.0477 each below 100. Second: **C5141277, RALEC LRE0805-2CR050F5** (0.5 W, +-1 %, +-50 ppm/C): 4396 in
stock. No sim needs rerunning for either. Caveat on the first: JLCPCB holds no datasheet for that exact code; its specs
come from the maker's STE-series datasheet fetched through a sibling code (C201254), which covers R050.

## A. The part's job

### Where it is (five places, not four)

The release BOM line is `0.05,"R494,R495,R496,R498,R901",R_0805_2012Metric,C42389461`
(`mfg/release/DroneChirp-TXR_revB_bom.csv:121`). The netlist agrees: five parts with value "0.05" and LCSC C42389461
(`hardware/checks/netlist.net:28111` R494, `:28177` R495, `:28243` R496, `:28375` R498, `:61583` R901).
`docs/TO_FETCH.md:58` lists only four (it leaves out R901, the GNSS shunt on the GNSS sheet).

| Ref | Rail (load side, pad 2 unless noted) | Sense side net | Read by | Placed by |
|---|---|---|---|---|
| R494 | +3V3_PLL (U404 TPS7A9401 out; LMX2572 only) | ISNS_PLL | U410 (0x40) ch1 | `gen/sch_control.py:828` |
| R495 | +3V3_RF (U405 TPS7A9401 out) | ISNS_RF | U410 ch2 | `gen/sch_control.py:829` |
| R496 | +2V5_CML (U406 TPS7A9401 out; remote-sensed, inside the loop) | ISNS_CML | U410 ch3 | `gen/sch_control.py:831` |
| R498 | +3V3 (the carrier's 3.3 V after FB401) | ISNS_3V3 | U411 (0x41) ch2 | `gen/sch_control.py:797` |
| R901 | +2V8_GNSS (pad 1; U901 LP5907-2.8 out on ISNS_GNSS) | ISNS_GNSS | U411 ch3 | `gen/sch_gnss.py:679` |

Nets from `hardware/checks/netlist.net` (net walk, 2026-12-18). Note: two INA3221s read these shunts, not one: U410
reads R494-R496 and U411 reads R498 and R901 (`gen/sch_control.py:812-835`, note at `:873-878`;
`firmware/src/monitor.h:4-6`). The part is defined at `gen/parts.py:283`:
`"0.05 SNS": ("C42389461", "HoYH0805-3/4W-50mR-1%", "R_0805_2012Metric", ..., "rail current shunt: alloy, 1 %, 50 ppm/C, 0.75 W")`.

### Each rail's current and the power the shunt must carry

| Shunt | Typical | Highest design figure | Fault bound (what limits it) | P = I^2 x 50 mOhm |
|---|---|---|---|---|
| R494 +3V3_PLL | 190 mA, "the high side" (`sim/budget.py:237-238`) | 190 mA | TPS7A94 current limit 1.12 A max, plus 5 % brickwall variation (`datasheets/tps7a94.pdf` p.6, ICL and dISC). FB_PG bottom is 1 k (`gen/sch_control.py` ldo(), "10 k from OUT, 1 k down"), far below the 12.5 k (0.2 V / 16 uA) that selects the 100 % limit (tps7a94 p.36), so the 100 % limit is the one that applies (my reading of p.36) | 1.8 mW typ; 63-69 mW at the limit |
| R495 +3V3_RF | 83.4 mA (`build/budget.json` power.rails_ma) | 95.4 mA with the LMK1D1204 at its 72 mA max instead of 60 (`sim/budget.py:239`) | the same TPS7A94 limit | 0.35-0.46 mW; 63-69 mW at the limit |
| R496 +2V5_CML | 613.8 mA (`build/budget.json`) | 693.8 mA with the four NB7V52M at their 110 mA max ICC instead of 90 (`sim/budget.py:242-243`) | the same TPS7A94 limit | 19-24 mW; 63-69 mW at the limit |
| R901 +2V8_GNSS | 40 mA: eight LNAs at the design's 5 mA each (`sim/budget.py:246-247`; the BGA524N6's own 3.3 mA max would give 26.4 mA) | 40 mA | LP5907 short-circuit limit 250 min / 500 typ mA, no max given (`datasheets/lp5907.pdf` p.5) | 0.08 mW; 12.5 mW at 500 mA |
| R498 +3V3 input | 0.805 A: `build/budget.json` from_3v3_without_heaters_a 0.7046 A (group 1's heater has its own branch, NT401: `gen/sch_control.py:799-811`; `sim/power_paths.py:40-41`) plus the two antenna bias feeds, 2 x 50.12 mA (`sim/budget.py:282-284`, added 2026-12-11, after build/budget.json was written on 12-09) | 0.885 A with +2V5_CML at its max | both antennas shorted: each TPS2553 limits at 110-150 mA (`sim/gnss_bias.py:5`), +0.2 A -> 1.085 A; FB401 in series is rated 1.3 A (`gen/parts.py:88-89`); the carrier's 3.3 V is 2 A (`gen/sch_control.py:844`) | 32-39 mW typ/max; 59 mW with both antennas shorted; 84.5 mW at FB401's 1.3 A; 200 mW at the carrier's 2 A |

The repo's written power rule: `docs/CLAUDE_PCB_AUDIT.md:479`, "Fuse on the input, everything in series rated for its
hold current ... shunts are 50 mohm 0805 rated 750 mW (0.61 W at trip). The 3.3 V input has a 1.3 A bead and no
fuse". On RC3 none of the 50 mOhm shunts is in series with F401 (U404/U405 take +5V_SZG ahead of it,
`gen/sch_control.py:821-827`; R497, the 20 mOhm 1206, is the fused one). The credible worst case for any 50 mOhm shunt is
R498 at the carrier's full 2 A: 0.2 W. **Power requirement used below: rated >= 0.25 W at the board's temperature**
(every candidate below is rated at 70 C and derates above it; the shunts sit at the cold end, which sees ambient,
assumed -10..+40 C in flight: `sim/power_paths.py:22-24`). A part rated below 0.61 W meets that but makes the audit
row's "rated 750 mW (0.61 W at trip)" text out of date (a text edit, not a sim).

### What reads the value, and how accurate it must be

- **Value: exactly 50 mOhm.** The firmware hard-codes it: `firmware/src/monitor.c:36`
  `shunt_mohm[2][3] = { { 50, 50, 50 }, { 20, 50, 50 } }`, used in `ch_ma()` at `:244-249`. The PI cases lump each as
  0.05 ohm (`sim/pi/cases_pod.py:60, 71, 76, 82, 89`). `sim/power_paths.py` reads the value from the netlist and puts
  R498 in the +3V3 feed's series resistance (`:223`). Any other value needs firmware and sims changed.
- **Tolerance: +-1 % or better.** `sim/power_paths.py` draws the shunt +-1 % in its Monte Carlo (`:20`, `:384`) and
  uses x1.01 / x0.99 at its corners (`:423`, `:425`). The shunt's drop sits outside the loop on +3V3_PLL and +3V3_RF
  (local sense), so a looser shunt would move those corners (by 0.1 mV per 1 % at 190 mA: tiny, but outside what the
  sim covers). A part looser than 1 % would be class (b): rerun `sim/power_paths.py`, pass bar "every load inside its
  supply range at the flight corners and the headroom >= the TPS7A94's 240 mV dropout" (`:436-440`, `:445-448`,
  overall `ok` at `:711`).
- **TCR.** No sim models the shunt's TCR. The only figure in the repo is the fitted part's, quoted on the schematic:
  "each through its 50 mohm (1 %, 50 ppm/C)" (`gen/sch_control.py:874`) and in `gen/parts.py:283`.
- **The INA3221's own error** (`datasheets/ina3221.pdf`, SBOS576C, p.5, Electrical Characteristics): shunt offset
  +-40 uV typ / +-80 uV max, drift 0.1 typ / 0.5 max uV/C; shunt gain error 0.1 % typ / 0.25 % max, drift 10 typ /
  50 max ppm/C; LSB 40 uV (0.8 mA at 50 mOhm); full scale +-163.84 mV (3.28 A at 50 mOhm, so no shunt here clips).
  Firmware averages 16 conversions (`firmware/src/config.h:80-82`).

  | Shunt | V across it, typ | INA offset (80 uV max) as % of reading | 1 % tolerance | TCR x 35 C (lab 25 C to flight -10/+40 C), 50 / 75 / 100 / 200 ppm/C |
  |---|---|---|---|---|
  | R494 | 9.5 mV | 0.84 % (1.6 mA) | 1 % | 0.18 / 0.26 / 0.35 / 0.70 % |
  | R495 | 4.2 mV | 1.9 % | 1 % | same |
  | R496 | 30.7 mV | 0.26 % | 1 % | same |
  | R901 | 2.0 mV | 4.0 % | 1 % | same |
  | R498 | 40 mV | 0.20 % | 1 % | same |

  At 50 ppm/C the shunt's drift matches the INA3221's own gain-drift limit; up to 100 ppm/C it stays well inside the
  1 % initial tolerance the sims already carry. The sense taps are not Kelvin on every channel, so the copper in the
  tap adds an error of its own that the audit says to calibrate at bring-up (`docs/CLAUDE_PCB_AUDIT.md:83`, `:806`);
  that copper term is not quantified anywhere I found.
- **What the readings are used for.** Telemetry only: RAIL_MA, GNSS_MA and POWER_IN_MW (`firmware/src/app.c:326-356`),
  and the GNSS rail's fault test, which needs only "more than 5 mA" to know the LNAs are on
  (`firmware/src/config.h:94-101`, `app.c:337`). No control loop and no bring-up pass bar uses a current reading from
  these five (BRINGUP 3.5's +-(0.25 % + 8 mV) is on the bus voltages: `docs/BRINGUP.md:296`). So the accuracy need is
  loose; I hold candidates to 1 % (the sims) and to the fitted part's 50 ppm/C for a clean drop-in.

### Requirements, collected

| # | Requirement | Bar | Source |
|---|---|---|---|
| R1 | value | 50 mOhm exactly | firmware `monitor.c:36`; `cases_pod.py` lumped 0.05 |
| R2 | tolerance | <= +-1 % | `power_paths.py:20, 384, 423, 425` |
| R3 | power | >= 0.25 W (worst credible 0.2 W, R498 at the carrier's 2 A); >= 0.61 W keeps the audit row's text true | computed above; `docs/CLAUDE_PCB_AUDIT.md:479` |
| R4 | TCR | <= +-50 ppm/C matches the documented part; <= +-100 ppm/C keeps telemetry drift under the 1 % tolerance (my bar: no repo bar exists) | `gen/sch_control.py:874`; INA3221 p.5 |
| R5 | construction | a current-sense part (metal/alloy element) | `gen/parts.py:283` "alloy" |
| R6 | package | 0805, terminals landing on the board's pads | footprint below |

### The board's footprint

`DroneChirp:R_0805_2012Metric` (`hardware/lib/DroneChirp.pretty/R_0805_2012Metric.kicad_mod`; the RC3 board
`hardware/DroneChirp-TXR.kicad_pcb`, rev "B RC3", has the same pads at R494, R498, R901): two roundrect pads
1.025 mm (along the part) x 1.40 mm (across), centres at +-0.9125 mm. So: gap between pads 0.80 mm, each pad from
0.40 to 1.425 mm off centre, overall 2.85 mm.

## B. Candidates at JLCPCB/LCSC

The same MPN under another code: none. A search for "HoYH0805" (12:20:20) returned C42389461 as the only 50 mOhm
code. The maker's datasheet offers 0.5 % as well as 1 % (HoYH0805 datasheet p.1-2), but no 0.5 % code is listed.

Searches (all 2026-12-18): "50mΩ 0805" in stock (2985 hits, the first 1000 read at 12:19:46), "Shunt Resistors 50mΩ
0805" (158 hits in stock, 12:20:06; with out-of-stock 12:20:06), "STE0805" (12:21:26), "jieerrui RC0805" (12:21:28).

### B1. Candidates worth having

| | **C55469589** Walter Elec STE0805MW75R050F | **C5141277** RALEC LRE0805-2CR050F5 | C844495 Vishay WSLP0805R0500FEA | C713441 Panasonic ERJL06KF50MV | (fitted) C42389461 Milliohm HoYH0805-3/4W-50mR-1% |
|---|---|---|---|---|---|
| Stock (read) | 4000 (12:24:31) | 4396 (12:24:32) | 6602 (12:24:33) | 12708 (12:24:34) | 2 (12:24:30) |
| Price breaks, $ each | 1-99 0.0477; 100 0.0383; 300 0.0336; 1000 0.0302; 5000 0.0272; 10000 0.0259 | 1-99 0.0508; 100 0.0409; 300 0.036; 1000 0.0323; 5000 0.0253; 10000 0.0236 | 1-9 0.6283; 10 0.5046; 30 0.4411; 100 0.3809; 500 0.3434; 1000 0.3239 | 1-49 0.2111; 50 0.1642; 150 0.1441; 500 0.1189; 2500 0.1076; 5000 0.101 | 1-49 0.1149; 50 0.0931; 150 0.0821; ... |
| Library | Extended | Extended | Extended | Extended | Extended |
| lossNumber / minPurchaseNum | 0 / 1 | 4 / 1 | 0 / 1 | 0 / 1 | 2 / 97 |
| Element | MnCu alloy on alumina ("M" in the code, p.1; structure p.4) | Cu-Mn alloy (p.5) | NiCr or MnCu metal strip, welded (p.3) | thick film, "low TCR type" (p.1-2, p.4) | ceramic alloy (p.1) |
| Power | 0.75 W (p.4, 0805 10-200 mOhm), full to 70 C, derated to 0 at 155 C (p.6-7) | 0.5 W ("C" in the code, p.1; 0805 1/2 W row p.2), -55..+150 C (p.2-3) | 0.5 W at 70 C (p.1), -65..+170 C (p.2) | 0.25 W at 70 C, -55..+125 C (p.4) | 0.75 W (p.2), derated from 70 C |
| Tolerance | +-1 % ("F", p.1; p.4) | +-1 % ("F", p.1; F range 5-70 mOhm, p.2) | +-1 % ("F", p.1) | +-1 % ("F"; p.4) | +-1 % |
| TCR | +-50 ppm/C, 10-200 mOhm (p.4) | +-50 ppm/C, 0805 1/2 W, 5-70 mOhm (p.2) | +-75 ppm/C component (with terminals) for 50-100 mOhm, -55..+155 C; element < 20 (p.2) | +-100 ppm/C, 47-100 mOhm (p.4) | <= 50 ppm/C for 10-200 mOhm (p.1) |
| Body L x W x T, terminal | 2.10+-0.20 x 1.35+-0.20 x 0.65+-0.20, A 0.50+-0.20 (p.2, R050-R200) | 2.032+-0.20 x 1.270+-0.20 x 0.30, T1 0.35+-0.20 (p.4, 1/2 W 3-70 mOhm) | 2.03+-0.254 x 1.27+-0.254 x 0.406, T 0.381+-0.254 (p.2) | 2.00+-0.20 x 1.25+-0.10 x 0.60, a/b 0.40+-0.20 (p.5, ERJ6B/ERJL06 row) | 2.1+-0.2 x 1.35+-0.2 x 0.65, A 0.5+-0.2 (p.2) |
| Terminal span from centre (nominal) | 0.55-1.05 mm | 0.67-1.02 mm | 0.63-1.02 mm | 0.60-1.00 mm | 0.55-1.05 mm |
| Recommended land (gap / pad length / pad width) | 0.80 / 1.40 / 1.44 mm, rating tied to this land (p.7-8, drawing p.8) | 0.66 / 1.45 / 1.78 mm (p.13) | 0.50 / 1.02 / 1.27 mm (p.2; "a", "b", "l") | not in this datasheet (Panasonic refers to a separate document, p.1) | 0.80 / 1.40 / 1.44 mm (p.3) |
| Ours (gap / length / width) | 0.80 / 1.025 / 1.40 | same | same | same | same |
| Fit | yes: same gap as recommended, pads 0.375 mm shorter outboard (the fitted part has the same mismatch) | yes: terminals 0.67-1.02 mm sit inside our 0.40-1.425 mm pads | yes: pad length matches, our gap 0.3 mm wider but the terminals start 0.63 mm out | yes (body-size check only; no land drawing read) | (on the board now) |
| Datasheet | `STE0805MW75R010F_C201254.pdf` (the STE-series sheet, fetched via the sibling code C201254: C55469589's own listing has no datasheet) | `LRE0805-2CR050F5_C5141277.pdf` | `WSLP0805R0500FEA_C844495.pdf` | `ERJL06KF50MV_C713441.pdf` | `HoYH0805-3_4W-50mR-1__C42389461.pdf` |

Notes:
- **STE0805MW75R050F decodes, per the STE datasheet p.1**, as STE0805 / M = MnCu alloy / W75 = 0.75 W / R050 = 50 mOhm /
  F = +-1 %. JLCPCB's attributes for C55469589 say the same (50 mOhm, 750 mW, alloy, +-1 %, +-50 ppm/C; read
  12:20:21) though its description field is blank. The body, terminal and recommended land figures in the STE sheet
  are identical to the HoYH0805 sheet's, figure for figure.
- LRE0805-2CR050F5: "2" = two terminals, "C" = 1/2 W, "F" = +-1 %, "5" = 5000-piece reel (p.1). Its land note
  (p.13) warns that the soldered resistance depends on solder area; that applies to every low-ohm part.
- The fitted part's own "Max rated current" and power are tied to its recommended land, which is larger than ours;
  the same is true of every candidate, and the power need here (<= 0.2 W) is far below each rating.

### B2. Listed but not recommended

| LCSC | MPN | Stock (read) | Why |
|---|---|---|---|
| C2075868 | Panasonic ERJ-6BWFR050V | 25889 (12:20:27) | thick film; TCR 0 to +200 ppm/C for 15-100 mOhm (datasheet p.2): 0.7 % lab-to-flight drift, 4x the documented 50 ppm/C. 0.5 W, +-1 %, -55..+155 C, 2.00 x 1.25 mm, a/b 0.55 (p.2, p.5) |
| C56282007 | jieerrui RC0805FBR050 | 4362 (12:20:23) | JLCPCB lists 750 mW, +-1 %, +-50 ppm/C (attributes only) but holds no datasheet; the maker's RE-series sheet (`RE0805FBR010_C51934131.pdf`) names RE-prefixed parts, so "RC0805..." is not covered by it. Unverified |
| C858613 | Yageo PE0805FRF7W0R05L | 1076 (12:19:46) | listing: 250 mW, +-1 %, +-100 ppm/C, metal film; datasheet not read |
| C2442621 | Ohmite KDV08FR050ET | 673 (12:19:46) | listing: 250 mW, +-1 %, +-100 ppm/C; datasheet not read |
| C1882649 | Yageo PE0805FRF070R05L | 4962 (12:19:46) | listing: 125 mW (below R3's 0.25 W), +-100 ppm/C |
| C247602, C104576, C7467639, C149632, C309624, C19193611 ... | general thick-film 50 mOhm chips (UNI-ROYAL 0805W4F500MT5E, RALEC RTT05R050FTP, FOJAN FRL0805FR050TS, Ever Ohms CRH0805FR050P05Z, Yageo RL0805FR-070R05L, Hottech RI0805LR050FT) | 233219 / 24459 / 8637 / 4589 / 2641 / 9995 (12:19:46) | listings give 125-250 mW and +-800 to +-1800 ppm/C (or no TCR): 2.8-6.3 % drift over 35 C; not current-sense parts |
| C511386 | Vishay WSL0805R0500FEA | 1 (12:19:46) | not enough stock; 125 mW |

## C. Pre-order / global sourcing for C42389461

Read at 12:13:50 and again at 12:24:30 (identical both times): stockCount 2; canPresaleNumber **-102**;
preMinPurchaseNum **97**; minPurchaseNum 97; lossNumber 2; estimateDate **null**; componentSource "shop";
shopCostPrice **0.28**; isBuyComponent 1; allowPostFlag true; the search envelope's presaleTypeList is empty.

- **Lead time: the API does not give one** (estimateDate is null).
- **Cost:** at the API's own price table, the 97-piece minimum is 97 x $0.0931 = $9.03 (the coordinator's "needed 97"
  is this minimum; the board itself places 5 per board). shopCostPrice is 0.28 against a list price of $0.0931-0.1149;
  the API does not say what shopCostPrice is (unit, currency, or whether it is what a pre-order is charged). If it were a
  per-piece USD pre-order price, 97 pieces would be $27.16; that is a guess and is not used.
- **What the fields seem to mean (inference, not documented):** on every in-stock part I read, canPresaleNumber is
  the stock less a few pieces (C5141277 4396 -> 4387, C844495 6602 -> 6511, C713441 12708 -> 12484), so it looks like
  "stock less what is already committed". On that reading, -102 means about 104 pieces are already spoken for against
  2 in stock: a pre-order would queue behind them. And preMinPurchaseNum times the unit price is about $9-11.6 on
  every part I read (97 x 0.1149 = $11.15; 236 x 0.0477 = $11.26; 18 x 0.6283 = $11.31), which looks like a minimum
  order value of roughly $11 for parts JLCPCB has to buy in. Neither reading is stated by the API.
- Not needed if a drop-in is used: C55469589 at 10 pieces for two boards (lossNumber 0, minPurchaseNum 1) is about
  $0.48 against the 97-piece $9.03.

## D. Proposed classes

| LCSC | MPN | Class | Reason |
|---|---|---|---|
| **C55469589** | Walter Elec STE0805MW75R050F | **(a)** | meets R1-R6 and matches the fitted part on every documented figure (0.75 W, +-1 %, +-50 ppm/C, alloy, same body and land); 4000 in stock. Only caveat: its own listing has no datasheet (series sheet via C201254) |
| **C5141277** | RALEC LRE0805-2CR050F5 | **(a)** | R1, R2, R4 (+-50 ppm/C), R5, R6 met; 0.5 W meets R3 (2.5x the 0.2 W worst case). Below the fitted 0.75 W: `docs/CLAUDE_PCB_AUDIT.md:479`'s "rated 750 mW" text would need updating. No sim change |
| C844495 | Vishay WSLP0805R0500FEA | (a) | value, +-1 %, 0.5 W, metal strip, fits; TCR +-75 ppm/C is looser than the documented 50 (0.26 % over 35 C, inside the 1 % the sims carry); no sim models TCR. 8x the price of the two above; `gen/sch_control.py:874`'s "50 ppm/C" text would need updating |
| C713441 | Panasonic ERJL06KF50MV | (a), last choice | value, +-1 %, +-100 ppm/C, fits; 0.25 W is only 1.25x the 0.2 W worst case (R498 at the carrier's 2 A); -55..+125 C. Both texts above would need updating |
| C2075868 | Panasonic ERJ-6BWFR050V | (c) | thick film, TCR 0..+200 ppm/C, 4x the documented figure; better parts in stock |
| C56282007 | jieerrui RC0805FBR050 | (c) | no datasheet; specs unverifiable |
| C858613, C2442621 | Yageo PE0805FRF7W0R05L, Ohmite KDV08FR050ET | (c) | not evaluated against a datasheet; on their listings (0.25 W, +-100 ppm/C) they are no better than C713441, which was |
| C1882649 | Yageo PE0805FRF070R05L | (c) | 125 mW, below R3 |
| C247602, C104576, C7467639, C149632, C309624, C19193611 | general thick-film 50 mOhm | (c) | +-800 to +-1800 ppm/C or unstated; 125-250 mW; not current-sense parts |
| C511386 | Vishay WSL0805R0500FEA | (c) | 1 in stock; 125 mW |

No candidate needs a sim rerun (class b): every one keeps 50 mOhm and +-1 %. A part looser than 1 % or of another value
would; none is proposed.

## Recommendation

Use **C55469589 (STE0805MW75R050F)** for all five refs: it is the same part on paper, in stock 40x over, and
cheaper. If a datasheet tied to that exact code matters (JLCPCB has none for it), use **C5141277 (LRE0805-2CR050F5)**,
whose own datasheet is on file, and update the audit row's "rated 750 mW" text. `gen/parts.py:283` would change its
LCSC code and MPN only; nothing else in the generator or sims reads them.

## Unknowns

- C55469589 has no datasheet of its own at JLCPCB; its specs rest on the maker's STE-series sheet (via C201254) and on
  JLCPCB's attribute table. The series sheet does cover R050.
- What shopCostPrice is, what a negative canPresaleNumber means, and the pre-order lead time: not stated by the API.
- The copper error of the non-Kelvin sense taps (audit 14a) is not quantified in the repo; it is independent of the
  part choice.
- Panasonic ERJ-L06's recommended land: in a separate Panasonic document, not read.
- I did not read datasheets for the Yageo PE0805 or Ohmite KDV08 listings.
