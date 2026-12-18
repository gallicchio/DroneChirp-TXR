# Line 5: C186700 TI LP5907MFX-2.8/NOPB (U901), in-stock substitutes

Research only (2026-12-18). Stock and prices from JLCPCB's parts API through the private
`build/rc3/a24s/s1/rtools/jlc_api.py` (User-Agent `kicad-release-tooling/1.0`), each with the time it was read.
Datasheets fetched into `build/rc3/a24s/s1/datasheets/` (text copies in `datasheets/txt/`); the repo's own
`datasheets/lp5907.pdf` (TI SNVS798Q, July 2025) is the reference for the fitted part. Page numbers are the PDF's pages.

**Short answer.** One drop-in: **C2861774 LP5907QMFX-2.8Q1** (TI, the AEC-Q100 grade of the same part, same DBV
SOT-23-5 package, same pinout and the same electrical table): 489 in stock at 12:19:45, $0.5453 at 1+, minimum
purchase 1. Class (b) options: NCP161ASN280T1G (onsemi, 10 in stock), ADP150AUJZ-2.8-R7 (ADI, 5,541), RT9013-28GB
(Richtek, 2,440), and LP5907MFX-2.85/NOPB (same die at 2.85 V, 106). JLCPCB's API does not offer a pre-order date or
price for C186700.

## A. The part's job and what the circuit relies on

| What | Value on the board | Where |
|---|---|---|
| Role | +2V8_GNSS for the eight BGA524N6 GNSS LNAs, from +3V3; output through the 50 mohm shunt R901 that U411 channel 3 reads | gen/sch_gnss.py:12-13, :652-707; gen/parts.py:191-192 |
| Load | 8 x 5 mA = 40 mA in the budget (the data sheet's 2.6 typ / 3.3 max mA each) | sim/budget.py:246-247; datasheets/revb/bga524n6.pdf p11 Table 5 (ICC 2.6 typ, 3.3 max mA at 2.8 V) |
| Pins (netlist) | 1 IN = +3V3; 2 GND; 3 EN = GNSS_LDO_EN (R902 2.2 k from S_GNSS_EN, R903 10 k to GND); 4 NC = net `unconnected-(U901-NC-Pad4)`, U901.4 alone (no copper to any other net; the schematic puts a no-connect flag on it, gen/sch_gnss.py:659-660); 5 OUT = ISNS_GNSS (C902, R901.2, U411.2) | hardware/checks/netlist.net; gen/pintables.py:2306-2322; gen/sch_gnss.py:40 |
| Pin-4 consequence | Pin 4 floats. A substitute whose pin 4 is NC is fine; one whose pin 4 is BP/NR would run without its noise capacitor; one whose pin 4 is ADJ/FB or a second output would not work | (from the netlist above) |
| Caps | C901 (IN), C902 (OUT), C903 (+2V8_GNSS, after R901): all "1uF" = C52923 Samsung CL05A105KA5NQNC, 1 uF 25 V X5R +-10 % 0402 (JLCPCB's description, repo tools/jlc_cache.json, read 2026-12-18 08:57) | gen/sch_gnss.py:667, :673, :685; gen/parts.py:346 |
| Footprint | `DroneChirp:SOT-23-5` (KiCad's SOT-23-5, JEDEC MO-178 AA): 5 pads 1.325 x 0.60 mm, centres x = +-1.1375 mm, pitch 0.95 mm (pad toe at 1.80 mm, heel at 0.475 mm from the centre line) | hardware/lib/DroneChirp.pretty/SOT-23-5.kicad_mod; hardware/DroneChirp-TXR.kicad_pcb (U901 pads 1-5) |
| EN drive | S_GNSS_EN (J1.22, the carrier's VIO, held at 3.3 V by the DNA) through 2.2 k over 10 k: 2.70 V at EN; 2.57-2.84 V over VIO's range. "Through 2.2 k (should VIO rise before +3V3)": EN can be high while IN is unpowered | docs/INTERFACES.md:17, :30; docs/CLAUDE_PCB_AUDIT.md:974; gen/sch_gnss.py:702-707 |
| Input voltage | +3V3 at U406's input (same +3V3 net after FB401 and R498) min 2.994 V: SYZYGY 3.135 V less 0.2 ohm x 0.70 A (build/power_paths.json, rails/+2V5_CML/headroom/vin_min; sim/power_paths.py:219-226). That budget (build/budget.json, 2026-12-09) predates the revision-10 antenna bias (2 x 50 mA on +3V3, sim/budget.py:282); with it, about 20 mV less (~2.97 V, my arithmetic, not a repo result). Max 3.465 V | as cited |
| Output window | Firmware flags +2V8_GNSS outside 2700-2900 mV with >5 mA flowing; read at U411's bus pin on +2V8_GNSS (after R901, ~2 mV below OUT at 40 mA) with the INA3221's +-(0.25 % + 8 mV) | firmware/src/config.h:99-100; firmware/src/regs.h:105; docs/INTERFACES.md:364; docs/BRINGUP.md:217, :296 |
| LNA supply range | BGA524N6 VCC 1.5-3.3 V (p10 Table 4, p11 Table 5), abs max 3.6 V (p9); PON <= VCC + 0.3 V (p9), hence PON tied to VCC and the LDO's EN switched | datasheets/revb/bga524n6.pdf; docs/REVB.md:63; gen/pintables.py LNA PON note |
| Tolerance relied on | "+-2 % over line, load and temperature: +2V8_GNSS is 2.744-2.856 V" | gen/pintables.py:2321 |
| Turn-on | The gateware's bring-up relies on tON 80 us typ / 150 us max and waits 2 ms | docs/gnss_timing/GATEWARE.md:111-112; lp5907.pdf p6 |
| Noise / PSRR | No sim or doc puts a number on +2V8_GNSS noise or PSRR (sim/pi/jitter.py uses the TPS7A94's PSRR only; sim/gnss_chain.py, gnss_ripple.py, gnss_bias.py do not model the LNA supply). Each LNA has a ferrite and 100 nF + 10 pF | grep of sim/, docs/gnss_timing/FRONTEND.md:291 |
| Power integrity | sim/pi/cases_pod.py:80-83: +2V8_GNSS, DC limit 1 %; PDN target 1 % of 2.8 V over 4 mA = 7.0 ohm, judged to 10 MHz at each LNA feed (cases_pod.py:232, :239). The source model is chosen by the VALUE string: "LP5907" -> `lp5907_z` (10 mohm + 30 nH, "assumed", sim/pi/parts.py:94-98); any other value falls to the buck model (5 mohm + 150 nH) | sim/pi/pdn.py:256-263; last run build/pi/pdn_pod_a23f_f1w.log:36-44, every LNA feed PASS, worst margin +9.2 dB |
| Other value-keyed uses | sim/thermal.py:287, :302 (`_by_value("LP5907")`, 0.02 W, not a heat source that matters); sim/budget.py:299-301 (0.25 mA quiescent) | as cited |
| Temperature | Flight ambient -10..+40 C (sim/power_paths.py:58); the heated zone's set point 65 C by default, 70 C at most (docs/BRINGUP.md:281). Every candidate below is rated to at least +85 C ambient | as cited |
| Output discharge | The LP5907 pulls OUT down through 230 ohm when EN is low (lp5907.pdf p5 RAD). Nothing in the repo relies on it numerically; "0 V at 0 mA is off" (docs/INTERFACES.md:364-367) is met by the LNAs' own load either way | as cited |

**Dropout.** Headroom at the input's minimum: 2.97-2.99 V less the output's +2 % top (2.856 V) = 0.12-0.14 V. The
LP5907 (SOT-23) specifies VDO only at 250 mA: 250 mV max (lp5907.pdf p5); at 40 mA only the typical curve exists
(Figure 5-18, p9). Scaled as a resistance, 250 mV x 40/250 = 40 mV (an inference, not a data-sheet limit). No repo
check covers U901's dropout. **A caution that applies to the fitted part too:** the LP5907's +-2 % is specified for
VIN = VOUT(NOM) + 1 V to 5.5 V, i.e. 3.8-5.5 V (lp5907.pdf p5), and this board gives it 2.97-3.47 V; the same holds for
every candidate below, whose accuracy is specified at VOUT + 0.4 to +1 V.

## B. Candidates (stock read 2026-12-18; `date` 12:18:29-12:23:02 PST)

Needed for 5 boards / 2 assembled: 2 placements; JLCPCB's order quantity is max(2 + lossNumber, minPurchaseNum).

| LCSC | MPN | Maker | Stock (read) | Price breaks (USD) | Lib | Pkg | min buy / loss | Class |
|---|---|---|---|---|---|---|---|---|
| C186700 (fitted) | LP5907MFX-2.8/NOPB | TI | 16 (12:23:04) | 1+ 0.4102, 10+ 0.3255, 30+ 0.2881, 100+ 0.2425, 500+ 0.2214, 1000+ 0.21 | Ext | SOT-23-5 | 28 / 0 | short |
| **C2861774** | **LP5907QMFX-2.8Q1** | TI | **489** (12:19:45) | 1+ 0.5453, 10+ 0.4655, 30+ 0.4085, 100+ 0.3613, 500+ 0.3467, 1000+ 0.3386 | Ext | SOT-23-5 | 1 / 0 | **(a)** |
| C892185 | NCP161ASN280T1G | onsemi | 10 (12:19:53) | 1+ 0.651, 10+ 0.6364, 30+ 0.6266, 100+ 0.6152 | Ext | SOT-23-5L | 1 / 0 | (b) |
| C208565 | ADP150AUJZ-2.8-R7 | ADI | 5541 (12:19:49) | 1+ 1.1149, 10+ 0.9261, 30+ 0.8236, 100+ 0.7064, 500+ 0.6543, 1000+ 0.6315 | Ext | TSOT-5 | 1 / 0 | (b) |
| C2972227 | RT9013-28GB | Richtek | 2440 (12:19:56) | 1+ 0.1752, 50+ 0.1392, 150+ 0.1237, 500+ 0.1044, 3000+ 0.0834, 6000+ 0.0782 | Ext | SOT-23-5 | 1 / 0 | (b) |
| C2877840 | LP5907MFX-2.85/NOPB | TI | 106 (12:18:31) | 1+ 1.3183, 10+ 1.097, 30+ 0.9765, 100+ 0.8398, 500+ 0.7796, 1000+ 0.7519 | Ext | SOT-23-5 | 1 / 0 | (b) |
| C53099 | ME6211C28M5G-N | Microne | 33933 (12:20:00) | 1+ 0.065, 100+ 0.052, 300+ 0.0456, 3000+ 0.0407, 6000+ 0.0368, 9000+ 0.0349 | Ext | SOT-23-5 | 1 / 4 | (c) |
| C49190434 | L-LP5907MFX-2.8/NOPB | PIELENST | 5380 (12:20:03) | 1+ 0.0858, 50+ 0.0679, 150+ 0.0588, 500+ 0.0521, 3000+ 0.0468, 6000+ 0.044 | Ext | SOT-23-5 | 1 / 2 | (c) |
| C20538879 | LP5907MFX-2.8/NOPB(MS) | MSKSEMI | 2683 (12:18:41) | 1+ 0.1776, 50+ 0.1366, 150+ 0.119, 500+ 0.097, 3000+ 0.0922, 6000+ 0.0863 | Ext | SOT-23-5 | 1 / 0 | (c) |
| C22392694 | HLP5907MFX-2.8/NOPB | HXY | 12 (12:18:41) | 1+ 0.1452, 50+ 0.1148, 150+ 0.0997, 500+ 0.0883 | Ext | SOT-23-5L | 1 / 2 | (c) |
| C2866495 | TPS7A20285PDBVR | TI | 29 (12:18:59) | 1+ 0.2414, 50+ 0.1895, 150+ 0.1642 | Ext | SOT-23-5 | 38 / 0 | (c) |
| C2869847 | TPS7A2028PDBVR | TI | 0 (12:18:59) | 1+ 0.4557 | Ext | SOT-23-5 | 21 / 2 | (c) |
| C2868951 | TLV75528PDBVR | TI | 0 (12:19:01) | 1+ 0.3955 | Ext | SOT-23-5 | 34 / 0 | (c) |

Same MPN under another LCSC code: **none found** (the "LP5907" search, 140 hits over two pages at 12:18:31-12:18:41,
holds C186700 alone as LP5907MFX-2.8/NOPB; the other "LP5907MFX-2.8" listings are other makers' parts bearing TI's
name). Other TI LP5907-2.8 grades in stock are in other packages and do not fit SOT-23-5: LP5907SNX-2.8/NOPB C882783
(X2SON-4, 9,786), LP5907UVX-2.8/NOPB C165152 (DSBGA-4, 99), LP5907A28YKMR C2860453 (DSBGA-4, 50).

### Pinout, pin by pin (board: 1 +3V3, 2 GND, 3 GNSS_LDO_EN, 4 floating, 5 ISNS_GNSS)

| Pin | LP5907 (fitted) | LP5907-Q1 | NCP161 SOT23-5 | ADP150 TSOT | RT9013 SOT-23-5 | ME6211C | PIELENST L-LP5907 |
|---|---|---|---|---|---|---|---|
| 1 | IN | IN | IN | VIN | VIN | VIN | VIN |
| 2 | GND | GND | GND | GND | GND | VSS | GND |
| 3 | EN | EN | EN | EN | EN | CE | EN |
| 4 | N/C | N/C ("no internal electrical connection") | NC | NC ("not connected internally") | NC ("no internal connection") | NC | NC ("floating") |
| 5 | OUT | OUT | OUT | VOUT | VOUT | VOUT | VOUT |
| Source | lp5907.pdf p3 | Q1 ds p3 | NCP161 ds p1 (pin connections), p2 | ADP150 ds p6 | RT9013 ds p1-2 | ME6211 ds p2 | its ds p1 |

All seven match the board pin for pin, pin 4 included.

### Land pattern against ours

Ours: 1.325 x 0.60 mm pads at x = +-1.1375 mm (toe 1.80, heel 0.475 from the centre line), pitch 0.95.
- TI DBV0005A (LP5907 and LP5907-Q1): example land 5 x (1.1 x 0.6) mm at (2.6) mm row pitch, (1.9) span: toe 1.85,
  heel 0.75 (lp5907.pdf p38; Q1 datasheet p31). Package: span 2.6-3.0, body 1.45-1.75 x 2.75-3.05, lead 0.3-0.5 x
  0.3-0.6 (lp5907.pdf p37). Ours is 0.05 mm shorter at the toe and 0.275 mm longer toward the body; it is the
  footprint the LP5907 already sits on. Fits.
- onsemi SOT-23 5-lead (NCP161ASN): recommended mounting footprint 5 x (1.1 x 0.6) at (2.6), (1.9), identical to TI's;
  D 2.90, E 2.80, E1 1.60 BSC, b 0.30-0.50, L 0.30-0.60, A max 1.45 (NCP161 ds p18, rendered and read). Fits.
- ADI UJ-5 TSOT (ADP150): 2.90 x 1.60 BSC body, 2.80 BSC span, 0.95 pitch, leads 0.30-0.50 wide, foot 0.30-0.60, height
  1.00 max; MO-193-AB (ADP150 ds p18). No land pattern in the data sheet; the lead geometry equals the SOT-23-5's,
  so ours fits.
- Richtek SOT-23-5 (RT9013-xxGB): span 2.591-2.997, body 1.397-1.803 x 2.692-3.099, b 0.356-0.559, L 0.300-0.610,
  e 0.838-1.041 (RT9013 ds p11). No land given. Fits.
- ME6211 and the PIELENST part: no package dimensions in the text of either data sheet (drawings only); not checked.

### Specs that matter, with pages

| Spec | LP5907 / -Q1 | NCP161ASN280 | ADP150-2.8 | RT9013-28 |
|---|---|---|---|---|
| VIN range | 2.2-5.5 V (p5) / same (Q1 p5) | 1.9-5.5 V (p3) | 2.2-5.5 V (p3) | 2.2-5.5 V (p3) |
| Output accuracy | +-2 %, VIN = VOUT+1 V to 5.5 V, 1-250 mA, TJ -40..125 C (p5; Q1 p5) | +-2 %, VIN = VOUT+1 V, 0-450 mA, TJ -40..125 C (p3) | +-1 % at 10 mA 25 C; -2.5/+1.5 % over 0.1-150 mA, VIN VOUT+0.4-5.5 V, TJ -40..125 C (p3) | +-2 % at 10 mA, 25 C only (p3) |
| -> window 2.7-2.9 V | 2.744-2.856 V | 2.744-2.856 V | 2.730-2.842 V | 2.744-2.856 V at 25 C; over temperature unknown |
| Dropout | 250 mV max at 250 mA, SOT-23 (p5); 40 mA: typical curve only (p9) | 2.8 V SOT23-5: 260 typ / 345 max mV at 450 mA (p3) | 10 typ / 35 max mV at 10 mA; 105 / 160 mV at 150 mA, max over TJ (p3) | 250 typ / 400 max mV at 500 mA (p3) |
| ~at 40 mA (scaled, inference) | ~40 mV | ~31 mV | <= ~62 mV (between the two maxima) | ~32 mV |
| Noise 10 Hz-100 kHz | 10 uVrms at 1 mA, 6.5 at 250 mA (p5) | 14 at 1 mA, 10 at 250 mA (p3) | 9 uVrms (VIN 5 V, 1.8-3.3 V out) (p3) | 30 uVrms typ (1.5 V out, 0 mA) (p3) |
| PSRR at 20 mA (LP5907, NCP161) | 90/82/65/60 dB at 100 Hz/1k/10k/100k (p5) | 91/98/82/48 dB (p3) | 70 dB at 10 kHz, 55 dB at 100 kHz, 10 mA (p4) | 50 dB at 10 kHz, 100 mA (p4) |
| Iq | 12 typ / 25 max uA at 0 mA (p5) | 18 / 23 uA (p3) | 60 typ / 100 max uA at 10 mA (p3) | 25 / 50 uA (p3) |
| COUT / ESR | 0.7-10 uF, ESR 5-500 mohm (p6) | 1 uF ceramic; stability vs ESR Fig. 36 (p10) | >= 0.7 uF, ESR 0.001-0.2 ohm (p4) | >= 1 uF, ESR > 5 mohm (p8) |
| EN thresholds | VIH 1.2 V min, VIL 0.4 V max (p6) | 1.2 / 0.4 V (p3) | 1.2 / 0.4 V (p3) | 1.6 / 0.6 V (p4) |
| EN abs max vs IN | -0.3 to 6 V abs max, 0-5.5 V operating, to GND (p4); the repo reads it as any level with IN off or on (gen/pintables.py:2317) | -0.3 to 6 V (p2) | -0.3 to +6.5 V to GND (p5) | 6 V (p3) |
| EN pull-down | 1 Mohm internal (p3) | 0.2 typ / 0.5 max uA at 4.8 V (p3) | none stated; leakage 1 uA max (p3) | 0.1 / 1 uA (p4) |
| Turn-on | 80 typ / 150 max us (p6) | 120 us typ (p3) | 150 us typ, to 90 %, VOUT 3.3 V (p3) | not given in the text read |
| Output discharge | 230 ohm (p5) | 280 ohm, "A" version (p3) | none in the data sheet | none in the data sheet |
| Current | 250 mA, limit 250-500 mA (p5) | 450 mA, limit 450-700 mA (p3) | 150 mA, limit 190-400 mA (p3) | 500 mA, limit 0.5-0.85 A (p3) |
| Temperature | TJ -40..125 C; Q1: AEC-Q100 grade 1, -40..125 C ambient (Q1 p1) | TJ -40..125 C (p3) | TJ -40..125 C, ambient -40..85 C (p5) | ambient -40..85 C (p3) |

ME6211C28 (Microne, Chinese data sheet Ver07): 2.8 V x 0.98-1.02 at 30 mA, 25 C only; dropout 110 mV typ at 100 mA
(no max); noise 50 uVrms typ (300 Hz-50 kHz); PSRR 70 dB typ at 1 kHz, 50 mA; CE high 1.0 V min, low 0.7 V max
(p4); **CE abs max VSS-0.3 to VIN+0.3 V** (p2); operating -40..+85 C (p2).
PIELENST L-LP5907MFX-2.8/NOPB (its own data sheet, not TI's): accuracy +-2 % at 0.1 mA, 25 C only; dropout 0.23 V
typ at 300 mA; Iq 2 uA; noise 120 uVrms typ at 2.8 V, 0.1 A; PSRR 80/75 dB at 100 Hz/1 kHz given for 1.2 V out
only; EN 1.0 / 0.4 V; EN abs max 6 V; discharge 30 ohm; ambient -40..85 C (p3-p4). It is a different design (2 uA
quiescent) sold under TI's part name.

## C. Pre-order / global sourcing for C186700

Read twice: 12:13:53 (the parent's read) and 12:23:04 (`--refresh`); identical:
stockCount 16, minPurchaseNum 28, lossNumber 0, canPresaleNumber -321, preMinPurchaseNum 28, estimateDate null,
componentSource "shop", shopCostPrice 1.03726, isBuyComponent "1", allowPostFlag true, leastPatchNumber 5,
encapsulationNumber 3000, noBuyReason null; price breaks above. (At 09:20 the stock was 21.)

What the API says plainly: the part is still listed as buyable (isBuyComponent 1), from the "shop" source, with no
estimated date. **What it does not tell:** whether JLCPCB will take a pre-order or global-sourcing order for it, the
lead time (estimateDate is null), or the price of one. No field is documented. Observations, not facts:
- canPresaleNumber is close to stockCount for the in-stock candidates (C208565 5541/5541, C2861774 476/489,
  C2972227 2396/2440, C49190434 5379/5380), so it may be stock less quantity already committed; -321 for C186700 would
  then mean 321 more committed than held.
- preMinPurchaseNum on the in-stock candidates is the quantity that costs about $9-11 at their price breaks
  (20 x 0.5453, 9 x 1.1149, 15 x 0.651, 65 x 0.1392, 133 x 0.0679, 174 x 0.052); C186700's 28 x $0.3255 = $9.11 fits.
  minPurchaseNum equals it (28) only on the short parts (C186700; TPS7A20285PDBVR 38 against 29 in stock).
- shopCostPrice 1.03726 is 2.5x the 1+ price ($0.4102). Its unit and meaning are undocumented. If it were a
  per-piece pre-order price, 28 would cost $29.04 against $9.11 (a guess at a meaning, so not used for a decision).

Cost of the drop-in for comparison: C2861774 at minPurchaseNum 1, loss 0: 2 x $0.5453 = $1.09, against 28 x $0.3255 =
$9.11 for C186700 at its forced minimum. Both are Extended, so the per-line fee is the same.

## D. Classes

| LCSC | MPN | Class | Reason |
|---|---|---|---|
| C2861774 | LP5907QMFX-2.8Q1 | **(a) drop-in** | Same TI part in its AEC-Q100 grade: same DBV package and land (Q1 ds p31), same pinout (p3), the same electrical table as SNVS798 (p5-6: +-2 %, 6.5 uVrms, PSRR, EN 1.2/0.4 V, tON 80/150 us, 230 ohm discharge, COUT 0.7-10 uF); grade 1 temperature. Keep the BOM value "LP5907-2.8" and the value-keyed scripts (pdn.py, thermal.py) are untouched. 489 in stock against 2 needed |
| C892185 | NCP161ASN280T1G | (b) | Same pinout and land (onsemi's footprint = TI's); +-2 % over TJ, PSRR higher, discharge, EN to 6 V regardless of IN. Noise 10/14 uVrms against 6.5/10 (not "met or exceeded", though no repo bar exists). Rerun sim/pi/pdn.py --board pod --only +2V8_GNSS with an NCP161 source model (pdn.py:256-263 picks the model from the value string; anything but "LP5907" falls to the 5 mohm + 150 nH buck model). Pass bar: every LNA feed's worst \|Z\| <= 7.0 ohm up to 10 MHz (cases_pod.py:232, :239; "1 % of 2.8 V over 0.004 A"). Also sim/thermal.py:302's value key. Stock 10: enough for 2 boards, thin |
| C208565 | ADP150AUJZ-2.8-R7 | (b) | Pinout and TSOT lead geometry match; 9 uVrms; EN to 6.5 V regardless of IN. Low corner -2.5 % = 2.730 V, 28 mV inside the firmware's 2700 mV (config.h:99) before the INA3221's 8 mV + 0.25 %; no output discharge; 150 mA (40 mA used). Same pdn.py rerun and pass bar as above |
| C2972227 | RT9013-28GB | (b) | Pinout matches (pin 4 NC); EN VIH 1.6 V < 2.57 V; but accuracy +-2 % only at 25 C (window over temperature unverified), noise 30 uVrms typ, PSRR 50 dB at 10 kHz, ambient -40..85 C. Same pdn.py rerun; also confirm the 2.7-2.9 V window over -10..+65 C on the bench (docs/BRINGUP.md:217 TP413 2.7-2.9 V) |
| C2877840 | LP5907MFX-2.85/NOPB | (b) | Same die, package and pins at 2.85 V: +-2 % gives 2.793-2.907 V, 7 mV over firmware/src/config.h:100's 2900 mV at its top corner; inside the BGA524N6's 3.3 V. Needs GNSS_RAIL_MAX_MV (and docs/INTERFACES.md:364, BRINGUP.md:217) moved, and sim/budget.py:301 and sim/pi/cases_pod.py:81 at 2.85 V (pdn target 1 % of V). $1.32 at 1+ |
| C53099 | ME6211C28M5G-N | (c) | CE abs max is VIN + 0.3 V (ds p2) and the board drives EN from VIO through 2.2 k with IN possibly unpowered (gen/sch_gnss.py:704-705, "should VIO rise before +3V3"); accuracy only at 25 C; 50 uVrms |
| C49190434 | L-LP5907MFX-2.8/NOPB | (c) | Not TI's LP5907: a 2 uA-quiescent design whose data sheet guarantees accuracy only at 25 C and 0.1 mA, so the 2.7-2.9 V window over temperature cannot be shown; 120 uVrms; PSRR not given at 2.8 V |
| C20538879 | LP5907MFX-2.8/NOPB(MS) | (c) | Data sheet not read. Its listing gives the same figures as the PIELENST part (2 uA, 300 mA, 230 mV at 300 mA, 120 uVrms, -40..85 C): provisionally the same objection |
| C22392694 | HLP5907MFX-2.8/NOPB | (c) | Data sheet not read; listing -20..+85 C, 50 uVrms, 70 uA; 12 in stock |
| C2866495 | TPS7A20285PDBVR | (c) | minPurchaseNum 38 against 29 in stock; 2.85 V; data sheet not read (pinout unverified) |
| C2869847 | TPS7A2028PDBVR | (c) | 0 in stock (TI's named successor to the LP5907, lp5907.pdf p1) |
| C2868951 | TLV75528PDBVR | (c) | 0 in stock |
| C882783 / C165152 / C2860453 | LP5907SNX-2.8, UVX-2.8, A28YKMR | (c) | X2SON / DSBGA packages: not the SOT-23-5 footprint |

## Recommendation

Fit **C2861774 LP5907QMFX-2.8Q1** on U901: same package, pins and data-sheet limits as the LP5907MFX-2.8, 489 in
stock, $1.09 for the two placements. Change only the LCSC code and MPN (gen/parts.py:191 "LP5907-2.8" entry; the
pin table PINS['LP5907'] at gen/pintables.py:2306 names the MPN); keep the value string so sim/pi/pdn.py and
sim/thermal.py still recognise it. Fallback, in order: NCP161ASN280T1G (10 in stock; pdn.py rerun), ADP150AUJZ-2.8-R7
(5,541; pdn.py rerun, a lower low corner, no discharge).

## Unknowns

- Whether JLCPCB offers a pre-order for C186700, its lead time and its price: the API does not say (section C).
- The LP5907's (and every candidate's) accuracy at this board's 2.97-3.47 V input: each data sheet specifies it at
  VIN >= VOUT + 0.4 or + 1 V (3.2 or 3.8 V). A pre-existing gap, not created by a substitute.
- Dropout at 40 mA as a guaranteed limit: no data sheet here gives one for the LP5907; the ~40 mV figure is scaled.
- The +3V3 minimum with the revision-10 antenna bias included (build/power_paths.json predates it).
- The effective capacitance of C902 (1 uF 25 V X5R 0402) at 2.8 V against the 0.7 uF minimum every candidate needs:
  not checked here; it is the same for the fitted part.
- Package drawings of the ME6211 and PIELENST parts (images only), the RT9013's turn-on time, and the MSKSEMI, HXY and
  TPS7A20285 data sheets: not read.
