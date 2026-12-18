# Line 2: U501, C779410 TLV9064IPWR (quad RRIO op amp, TSSOP-14): in-stock substitutes

Research only, 2026-12-18 (stock read 12:13-12:23 PST through the private `build/rc3/a24s/s1/rtools/jlc_api.py`).
Datasheets fetched into `build/rc3/a24s/s1/datasheets/` (text copies in `datasheets/txt/`). Page numbers are the
printed page numbers. For the TI sheets these equal the PDF page.

**Bottom line.**
- **Drop-in (a): C2866123, TI TLV9064QPWRQ1.** 1,883 in stock at 12:18:47. It is the AEC-Q100 version of the same
  part, in the same PW package with the same pinout. $2.23 each at 1-9 pieces.
- C2057565, TLV9064IPWT, is also (a): the identical part number on a 250-piece reel. Only 6 are in stock, though, and
  JLCPCB's "presale" figure for it is 3.
- **Needs a sim rerun (b):** TI TLV9054IPWR (C2057744, 1,930 in stock) and TI OPA4388IPWR (C2058586, 36 in stock),
  both against `sim/spice/heater_pm.py`'s phase-margin bar. HGSEMI's TLV9064MT/TR (C44606413, 180 in stock) is a weak
  (b): its data sheet has gaps.

## A. The part's job (U501)

- **What it is:** a quad RRIO op amp on +5V, "the three heater current loops" (gen/parts.py:95-96). In fact all four
  amplifiers are used, one for each of the four heater groups (gen/sch_heat.py:339-348, 351-357, 365). The netlist
  (hardware/checks/netlist.net) has every section's +, - and OUT pin on its own loop net, U501.4 on `+5V` and U501.11
  on `GND`.
- **Which section serves which loop:** `UNIT = {"1": 3, "2": 1, "3": 2, "4": 4}` (gen/sch_heat.py:357):
  - loop 1 on section C (pins 8, 9, 10);
  - loop 2 on section A (pins 1, 2, 3);
  - loop 3 on section B (pins 5, 6, 7);
  - loop 4 on section D (pins 12, 13, 14).
- **What the heaters run from:** groups 2-4 heat from `+5V_HEAT`, group 1 from `+3V3_HTR` (gen/sch_heat.py:39-42). The
  op amp itself is on +5V for all four (gen/sch_heat.py:343-347; netlist U501.4 = `+5V`).
- **Pin table:** gen/pintables.py:1405-1451. The standard quad pinout is 1 OUT1, 2 IN1-, 3 IN1+, 4 V+, 5 IN2+, 6 IN2-,
  7 OUT2, 8 OUT3, 9 IN3-, 10 IN3+, 11 V-, 12 IN4+, 13 IN4-, 14 OUT4. There is no shutdown pin: "The TLV9064 (non-S) has
  no shutdown pins" (gen/pintables.py:1450).
- **Footprint:** `DroneChirp:TSSOP-14_4.4x5mm_P0.65mm` (netlist U501;
  hardware/lib/DroneChirp.pretty/TSSOP-14_4.4x5mm_P0.65mm.kicad_mod:6 says JEDEC MO-153 AB-1). It has 14 roundrect pads,
  1.475 x 0.40 mm, with centres at x = +-2.8625 mm (rows 5.725 mm apart) and a 0.65 mm pitch (same file, lines 281-376).
  The symbol is `Amplifier_Operational:LM2902`, "the standard quad op-amp pinout (checked)" (gen/symbols.py:435).

**The loop.** A two-pole RC filter and ladder turn the gated PWM into a set point. It is 0-0.276 V on groups 2-4 and
0-0.416 V on group 1 (gen/sch_heat.py:39-42 `vfs`; heater_pm.py:45-48 full scale 0.553 A / 0.831 A x 0.5 ohm). That
set point drives the + input (gen/sch_heat.py:105-107).

- **Output side:** the output drives a BUK98150-55A gate through 220 ohm (`PASS_KEY, GATE_R, SENSE_R = "BUK98150",
  "R 220", "R 0.5 1206 1W"`, gen/sch_heat.py:44, 113). The gate draws no DC current, so the output sees no DC load.
- **Feedback:** 1 nF C0G runs from the output to the - input (gen/sch_heat.py:119-125). 1 k runs from the 0.5 ohm sense
  node to the - input (gen/sch_heat.py:134-135).
- **Decoupling:** 100 nF plus C542 (1 uF X7R 0603) at pin 4 (gen/sch_heat.py:343).
- **Input common mode:** 0 to about 0.42 V, so the input stage must include the negative rail.
- **Output range:** from 0 V up to the gate voltage the loop needs.
  - At nominal 5 V that is VGS(0.5 A) of 2.23 V typ / 2.50 V worst, plus 0.25 V across the sense resistor
    (build/s6/heater/rc3_4/heater_headroom.txt, the BUK98150 rows).
  - At the low-supply corner the loop runs with the output at its rail. The op-amp supply is then 4.24-4.26 V and VGS is
    3.96-3.98 V (same file, pod rows).

**Requirements the repository states, with their sources:**

| Requirement | Value | Source |
|---|---|---|
| Supply | +5V. The sims' op-amp supply corners are 4.31 / 5.0 / 5.5 V (pod_5v, pod_3v3) | heater_pm.py:45-47; netlist |
| Supply ceiling | 5.5 V: the high corner of the op amp's supply in the sims | heater_pm.py:45, 47 (5.5); low corner from SYZYGY's 5 V at -10 %, sim/PATH_MODEL.md:3492-3495 |
| Phase margin | **need 45 deg** (achieved: 72.5-76.6 deg in ngspice, 49.5-51.7 deg nodal worst) | sim/PATH_MODEL.md:3575-3586; docs/THERMAL.md:659-660; gen/sch_heat.py:387 |
| Op-amp model in the ngspice half | TI's TLV9062 macromodel, rev E (the TLV906x family's): `.include ... TLV9062_ti/tlv9062.lib` | heater_pm.py:10, 57; heater_loop_spice.py:168, 192 |
| Op-amp corners in the nodal half | Aol 100/115 dB; GBW 7/10/13 MHz; second pole 1.0/1.43/2.0 x GBW (45/55/63 deg as a follower); Zo 70/100/150 ohm | heater_pm.py:18-20, 136-140 |
| Hand model (RC2.1 deck) | 115 dB, 10 MHz, second pole 15 MHz, Ro 100 ohm | heater_loop_spice.py:14-16, 200-203 |
| Output swing (headroom) | gate = the op amp's supply less 20 mV (`VOH_LOSS = 0.020`: "TLV9064: 20 mV from the rail into 10 k"). The pass bar: a group is flagged **short** if its current is below its design current (0.50 A / 0.75 A) | heater_headroom.py:14-15, 46, 347, 367 (`voh_loss` override); sim/PATH_MODEL.md:3474-3476, 3486-3487 (51 mV moves currents by <= 2 mA) |
| Input common mode | about 0-0.42 V (set point and sense) | gen/sch_heat.py:39-42; heater_pm.py:45-48 |
| PSRR | 80 uV/V: the pdn gate takes the heater strings' 74-235 mV shift on +5V to the set point as 7-19 uV | docs/review/DECISIONS.md:3348-3350 |
| Supply current | 0.538 mA per amplifier, x4, on +5V | sim/budget.py:277-278 |
| Offset, GBW and slew as requirements | none stated. The set point is filtered near 10 Hz (gen/sch_heat.py:86, 381). The stuck-loop trip fires at 50 mA over command or 25 mA over design current (docs/BRINGUP.md:297), far above an offset's 1.6 mV / 0.5 ohm = 3.2 mA | - |

TLV9064IPWR itself, from TI SBOS839N (datasheets/tlv9064.pdf):
- VS 1.8-5.5 V; absolute maximum 6 V (p.10);
- VOS +-0.3 typ / +-1.6 max mV, +-2 mV over -40 to 125 C (p.13);
- PSRR +-7 / +-80 uV/V (p.13);
- VCM (V-)-0.1 to (V+)+0.1 V (p.13);
- AOL 104 min / 130 typ dB (5.5 V, 10 k) (p.13);
- GBP 10 MHz, phase margin 55 deg (G = +1), SR 6.5 V/us (p.13);
- output swing 20 mV (10 k) / 60 mV (2 k) from the rails at 5.5 V (p.13);
- ISC +-50 mA, Zo 100 ohm at 10 MHz (p.14);
- IQ 538 / 750 uA per amplifier (p.14);
- land PW0014A: 14 x (1.5 x 0.45) mm pads, rows (5.8) mm apart, 0.65 mm pitch (p.80); outline: span 6.2-6.6, body
  4.9-5.1 x 4.3-4.5, 1.2 mm maximum height (p.79).

## B. Candidates at JLCPCB/LCSC

Read times are those the API cache recorded (PST). Price breaks are the `componentPrices` table (USD, quantity: price).
Every candidate below is "Extended", the same library type as the current part, so the setup fee does not change.

### B1. C2866123, TI TLV9064QPWRQ1: class (a)

- **Stock and price:** 1,883 in stock, read 2026-12-18 12:18:47. Price breaks: 1: $2.2313, 10: $1.8879, 30: $1.6731,
  100: $1.4534, 500: $1.3541, 1000: $1.3102. minPurchaseNum 1, lossNumber 0, preMinPurchaseNum 5, canPresaleNumber 1877.
- **Datasheet:** TI SBOS966H (June 2023), `datasheets/tlv9064-q1_ti_en.pdf`, fetched from ti.com with the same plain
  User-Agent. JLCPCB's link gave the Chinese edition, ZHCSJJ7H: `TLV9064QPWRQ1_C2866123.pdf`.
  - p.1: "performance specifications ... identical to their non-automotive qualified TLV906x counterparts".
  - AEC-Q100 grade 1, -40 to 125 C (p.1).
- **Pinout:** p.7, Figure 7-5 and Table 7-4 (D and PW packages). Pin for pin it matches ours: 1 OUT1, 2 IN1-, 3 IN1+,
  4 V+, 5 IN2+, 6 IN2-, 7 OUT2, 8 OUT3, 9 IN3-, 10 IN3+, 11 V-, 12 IN4+, 13 IN4-, 14 OUT4. There is no shutdown pin.
- **Land:** PW0014A, the same 14 x (1.5 x 0.45) pads, (5.8) rows and 0.65 pitch (p.38). It is the same package as the
  TLV9064IPWR, so the board's MO-153 land (1.475 x 0.40 pads at 5.725 mm) fits as it does today.
- **Specs:**
  - VS 1.8-5.5 V; absolute maximum 6 V (p.8);
  - VCM (V-)-0.1 to (V+)+0.1 (p.10);
  - GBP 10 MHz, phase margin 55 deg, SR 6.5 V/us (p.10);
  - swing 20 mV (10 k) / 60 mV (2 k) (p.10);
  - ISC +-50 mA (p.10); Zo 100 ohm at 10 MHz (p.11);
  - IQ 538 / 750 uA (p.11);
  - PSRR +-7 / +-80 uV/V (p.10);
  - AOL 104 min dB (p.10).
- **How it differs from the TLV9064IPWR (each is a little worse):**
  - VOS max +-1.85 mV at 25 C, against +-1.6 (p.10). Over -40 to 125 C it is +-2 mV in both.
  - IB +-5 pA, against +-0.5 (p.10).
  - CMRR over the full range is 75 dB typ, against 87 (the 57 dB minimum is the same).

  None of these enters a sim or a stated requirement (section A). The extra 0.25 mV is 0.5 mA through the 0.5 ohm
  sense, against the 25/50 mA trip thresholds. The pMCU closes the temperature loop on the TMP117s in any case.
- **Class (a):** same footprint, same function, same frequency-domain and swing specs (the only ones the sims use).
  The datasheet says it is identical. No sim change.

### B2. C2057565, TI TLV9064IPWT: class (a), stock-limited

- **Stock and price:** 6 in stock, read 12:18:48. Price breaks: 1: $1.4843, 10: $1.2207, 30: $1.0758, 250: $0.9114,
  500: $0.8398, 1000: $0.8056. minPurchaseNum 1, lossNumber 0, **preMinPurchaseNum 7, canPresaleNumber 3**.
- **What it is:** the same orderable as the TLV9064IPWR on TI's 250-piece reel ("T" suffix). Same die, package, land
  and specs as section A.
- **The catch:** the order needs 2 placements. Whether JLCPCB will sell 2 of 6, when its own figures say 7 and 3, is
  not answerable from the API.

### B3. C2057744, TI TLV9054IPWR: class (b)

- **Stock and price:** 1,930 in stock, read 12:20:27. Price breaks: 1: $0.5615, 10: $0.4346, 30: $0.3809, 100: $0.3125,
  500: $0.2816, 1000: $0.2637.
- **Datasheet:** ZHCSI62I (Chinese edition, Nov 2022), `TLV9054IPWR_C2057744.pdf`.
- **Pinout:** p.9, Figure 6-9 and Table 6-5 (D, PW): identical to ours, pin for pin.
- **Specs:**
  - VS 1.8-6.0 V ROC (p.11); absolute maximum 7 V (p.11);
  - VIN (V-)-0.1 to (V+)+0.1 (p.11, p.13);
  - VOS +-0.33 / +-1.6 mV, +-2 mV over temperature (p.13);
  - PSRR +-13 / +-80 uV/V (p.13);
  - **GBP 5 MHz, phase margin 60 deg, SR 15 V/us** (p.13);
  - swing **16 mV max** at 10 k, 40 mV max at 2 k (p.14);
  - ISC +-50 mA; **Zo 250 ohm at 5 MHz** (p.14);
  - IQ 330 / 450 uA (p.14).
- **Land:** this copy carries no PW0014A drawing (only PW0008A, D0008A, RTE0016, PW0005A). The orderable is TI's
  PW 14-pin package, the same designator as the TLV9064IPWR's PW0014A (tlv9064.pdf p.79-80). That is an inference from
  TI's package code, not a drawing in this file.
- **Why (b):**
  - GBW 5 MHz is below `heater_pm.py`'s nodal corners (7/10/13 MHz), and Zo 250 ohm is above them (70-150 ohm).
  - The ngspice half loads only TLV9062's macromodel.
  - Rerun `sim/spice/heater_pm.py --groups pod_5v,pod_3v3 --device BUK98150 --rg 220` with a TLV9054 macromodel (not
    held) or with nodal corners widened to 5 MHz / 250 ohm. **Pass bar: phase margin >= 45 deg** ("need 45 deg",
    sim/PATH_MODEL.md:3575; docs/THERMAL.md:660).
  - Headroom needs no rerun: 16 mV <= the 20 mV `VOH_LOSS`.

### B4. C2058586, TI OPA4388IPWR: class (b)

- **Stock and price:** 36 in stock, read 12:20:31. Price breaks: 1: $4.2152, 10: $3.7367, 30: $3.4926, 100: $3.1639,
  500: $3.0467, 1000: $2.9962.
- **Datasheet:** ZHCSFU1D (Chinese edition, July 2020), `OPA4388IPWR_C2058586.pdf`.
- **Pinout:** p.5, Figure 5-4 and the pin table (PW): identical to ours.
- **Specs:**
  - VS 2.5-5.5 V (p.6); absolute maximum 6 V (p.6);
  - VCM (V-)-0.1 to (V+)+0.1 (p.8);
  - VOS +-2.25 / +-8 uV (p.7);
  - GBW 10 MHz, SR 5 V/us (p.9);
  - positive swing 15 mV max with no load, 20 mV max at 10 k (p.9);
  - ISC +-60 mA (p.9); Zo 100 ohm at 1 MHz (p.9);
  - **IQ 1.9 typ / 2.6 max mA per amplifier** (p.9);
  - no phase-margin figure in the table; zero-drift (chopper) input.
- **Land:** this copy has no PW0014A drawing. It is a TI PW package, as for B3.
- **Why (b):**
  - `sim/spice/heater_pm.py` needs a rerun with its model: the phase margin is unspecified and the chopper stage is not
    TLV906x-like. Pass bar PM >= 45 deg, as above.
  - `sim/budget.py` changes: 4 x 1.9-2.6 mA against the 4 x 0.538 mA at sim/budget.py:277, so 5.5-8.3 mA more on +5V.
  - Expensive, and only 36 in stock.

### B5. C44606413, HGSEMI TLV9064MT/TR: class (b), weak

- **Stock and price:** 180 in stock, read 12:18:50. Price breaks: 1: $0.2743, 50: $0.2128, 150: $0.1864, 500: $0.1535,
  2500: $0.1389, 5000: $0.1301. preMinPurchaseNum 33.
- **What it is:** a different maker's design sold under TI's name. Datasheet HGSEMI V1.3,
  `TLV9064MT_TR_C44606413.pdf`.
- **Pinout:** p.2, Figure 1 (SOP-14/TSSOP-14; read from the rendered page): OUTA 1, INA- 2, INA+ 3, VDD 4, INB+ 5,
  INB- 6, OUTB 7, OUTC 8, INC- 9, INC+ 10, VSS 11, IND+ 12, IND- 13, OUTD 14. It matches ours.
- **Package:** TSSOP-14, p.13: body 4.90-5.10 x 4.30-4.50, span 6.20-6.60, pitch 0.65 BSC, height 0.85-0.95 mm. Inside
  TI's PW0014A envelope. **No recommended land pattern is published.**
- **Specs:**
  - VS 2.1-5.5 V (p.4); absolute maximum 7.5 V (p.3);
  - VCM -0.1 to 5.6 V at 5.5 V, typical only (p.4);
  - **VOS 3.5 mV max at 25 C, 4.6 mV at -40 to 125 C** (p.4);
  - **output swing 15 mV typ at 10 k, no maximum** (p.4);
  - IOUT 70 mA min (p.4);
  - IQ 1.1 typ / 1.5 max mA per amplifier, 1.85 max at -40 to 125 C (p.4);
  - GBP 11 MHz typ, phase margin 51 deg typ (RL 10 k, CL 100 pF), SR 9 V/us (p.5);
  - open-loop Zo not given (closed-loop 7.5 ohm at 100 kHz, p.4);
  - "not optimized for driving capacitive loads" (p.8);
  - no SPICE model.
- **Why (b):**
  - GBW and phase margin fall inside `heater_pm.py`'s nodal corners, but its Zo is unknown, so the corner sweep does
    not cover it with certainty.
  - The headroom rerun (`sim/spice/heater_headroom.py`, `voh_loss`) has no guaranteed swing to use.
  - `sim/budget.py` changes for the 4 x 1.1-1.85 mA.
  - Pass bars: PM >= 45 deg; no group "short" of its design current.
  - A last resort behind B1-B4.

### B6. Not usable (c)

- **C56701240, XBLW "TLV9064IPWR(XBLW)":** TSSOP-14, 2,935 in stock (12:18:49), $0.2657 at 1. JLCPCB holds no
  datasheet (dataManualUrl null, no file), so the pinout and specs cannot be checked. JLCPCB's attribute text (11 MHz,
  2-5.5 V, 500 uV, 570 uA) is not a datasheet. It would become (b) with one.
- **C56395574, Tudi "TLV9064IPWR-TUDI":** TSSOP-14, 974 in stock (12:18:51), $0.3662 at 1. No datasheet and no
  attributes.
- **C9900260154, "JLCPCB Assembly" TLV9064PWR:** a placeholder code for parts the customer mails in. Its
  erpComponentName is "【邮寄专用】" ("for mail-in only"). Stock 0, isBuyComponent 0, noBuyReason "This product is no
  longer manufactured." (12:22:14).
- **Same die, other footprints (would need a footprint change):**
  - C388176 TLV9064IDR, SOIC-14, 108,662 (12:23:23);
  - C2868958 TLV9064QDRQ1, SOIC-14, 1,753;
  - C882406 TLV9064IRTER, WQFN-16, 6,779;
  - C2878947 TLV9064IRUCR, X2QFN-14, 2,220;
  - C2058075 TLV9064SIRTER, WQFN-16 with shutdown pins, 309.

  All read at 12:18:35.
- **Other makers' SOP-14 parts:** C54539964 (MSKSEMI), C56628466 (UMW), C56701239 (XBLW) and C56395573 (Tudi).
- **Seen but not examined (datasheet not fetched):** C22368271 OPA4388IPWR(UMW), 701 in stock; C56701246
  TLV9054IPWR(XBLW), 1,000 in stock.

## C. Pre-order or global sourcing for C779410 (the current part)

The record was read twice, at 2026-12-18 12:13:51 and again with `--refresh` at 12:22:13. It was the same both times:

- **Stock:** stockCount 3. minPurchaseNum 32, lossNumber 0.
  - The board needs 2 placements (2 assembled boards x 1).
  - The "32 needed" figure is JLCPCB's minimum purchase, not the placements. With 3 in stock, JLCPCB cannot sell its
    own minimum of 32.
- **Price breaks:** 1-49: $0.2826, 50: $0.2253, 150: $0.2009, 500: $0.163, 2000: $0.1493, 4000: $0.1412.
  `buyComponentPrices` are about 3.7 % lower (1-49: $0.2722, ...). What the API means by the second table is not stated.
- **The pre-order fields:**
  - `canPresaleNumber` -846; `preMinPurchaseNum` 32; `estimateDate` null; `componentSource` "shop".
  - `shopCostPrice` 0.66672, which is 2.36 x the 1-49 price. The unit and meaning are not stated.
  - `isBuyComponent` 1; `allowPostFlag` true.
  - The search response's `presaleTypeList` was empty in the parent's sample query (on C2220908). It was not inspected
    separately for this code.
- **What the API does not tell:**
  - No lead time and no estimate date (`estimateDate` null).
  - No pre-order price uplift beyond the unexplained `shopCostPrice`.
  - No meaning for a negative `canPresaleNumber`.
  - No statement that pre-order or global sourcing is offered for this code.
- **Patterns I saw (inference only, not API statements):**
  - On the in-stock codes read today, `canPresaleNumber` is at or just under `stockCount`: 1877 against 1883; 2935
    against 2935; 178 against 180; 974 against 974; 3 against 6. So -846 may mean demand already booked beyond stock.
  - `preMinPurchaseNum` matches ceil($9 / the unit price at that quantity) on 7 of 8 codes: 32 for C779410, 5 for
    C2866123, 7 for C2057565, 34, 33, 25. That suggests a ~$9 minimum line value. The 8th code, C9900260154, gives 443
    against 442.
- **Cost of the alternatives:**
  - On C779410 the minimum buy is 32 x $0.2826 = $9.04, if stock existed.
  - C2866123 at 2 pieces is 2 x $2.2313 = $4.46. If JLCPCB holds the `preMinPurchaseNum` of 5, it is $11.16.
  - Both are Extended, so the per-part fee is unchanged.

## D. Classes, recommendation and unknowns

| LCSC | MPN | Stock (read) | Class | One-line reason |
|---|---|---|---|---|
| C2866123 | TLV9064QPWRQ1 (TI) | 1,883 (12:18:47) | **a** | the same part, AEC-Q100; VOS max 1.85 against 1.6 mV is the only spec change, and nothing uses it |
| C2057565 | TLV9064IPWT (TI) | 6 (12:18:48) | a | the identical part on a 250-piece reel; stock marginal (preMin 7, presale 3) |
| C2057744 | TLV9054IPWR (TI) | 1,930 (12:20:27) | b | 5 MHz, Zo 250 ohm: `sim/spice/heater_pm.py`, PM >= 45 deg |
| C2058586 | OPA4388IPWR (TI) | 36 (12:20:31) | b | no PM spec, chopper, 1.9-2.6 mA/amp: `heater_pm.py` (PM >= 45 deg) and `sim/budget.py` |
| C44606413 | TLV9064MT/TR (HGSEMI) | 180 (12:18:50) | b (weak) | 3.5 mV VOS, typical-only swing, Zo unknown: `heater_pm.py`, `heater_headroom.py`, `sim/budget.py` |
| C56701240 | TLV9064IPWR(XBLW) | 2,935 (12:18:49) | c | no datasheet: pinout unverifiable |
| C56395574 | TLV9064IPWR-TUDI | 974 (12:18:51) | c | no datasheet or attributes |
| C9900260154 | TLV9064PWR ("JLCPCB Assembly") | 0 (12:22:14) | c | a placeholder for mailed-in parts, not buyable |
| C388176 and the other SOIC/QFN listings | TLV9064 in D, RTE, RUC packages | see B6 | c | a different footprint |

**Recommendation.** Use **C2866123 TLV9064QPWRQ1** as a drop-in: same footprint, same pinout and same dynamic specs.
TI states its performance is identical to the TLV9064's. It costs about $2.23 a piece against $0.28, a few dollars on a
2-board build. If it too runs short, use C2057565 (TLV9064IPWT) for the 2 placements if JLCPCB will sell them. Next is
the TLV9054IPWR, after a heater_pm.py rerun.

**Unknowns.**
- What `canPresaleNumber`, `preMinPurchaseNum`, `shopCostPrice` and `buyComponentPrices` mean, and any pre-order lead
  time: the API defines none of them.
- Whether JLCPCB will sell fewer than `preMinPurchaseNum` pieces of C2866123 (5) or C2057565 (7).
- The XBLW and Tudi parts' pinouts and specs: no datasheet was reachable through JLCPCB.
- HGSEMI's open-loop output impedance and guaranteed output swing: not published.
- The TLV9054's and OPA4388's PW0014A land drawings are not in the copies fetched (both are TI "PW" parts).
- No TLV9054, OPA4388 or HGSEMI SPICE model is held. Only `TLV9062_ti/tlv9062.lib` is (heater_pm.py:57).
