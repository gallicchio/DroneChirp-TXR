# The top-to-bottom reassessment: what was found and what is being done

2026-12-01, the coordinator, answering Prompt 59 ("take a step back and reassess the whole strategy from top to
bottom"). Two independent, read-only reviews were run:
- [STRATEGY_A.md](STRATEGY_A.md): the concept, the electrical architecture, the parts and the simulations (findings
  A1-A13).
- [STRATEGY_B.md](STRATEGY_B.md): the floorplan, size, layers, routing method, remote use and first-run assembly
  (findings B1-B17).

This file records the coordinator's decision on each finding. One copy, for both boards.

## The answers in brief

| The owner's question | Answer |
|---|---|
| Is this the right architecture? | **Yes.** Retimed one-bit patterns, a per-line lab calibration and GNSS sampled on the launch edges fit the job; no alternative in this cost class beats it (A §1). The board alone can't deliver 10^-3; that comes from in-field ties and differencing, so what the board lets you observe in flight matters more than tighter open-loop drift. |
| Is it implemented the right way? | **Mostly.** Under-engineered: the retiming (one delay knob, unmatched lanes, no in-flight view of the eye) and the level readout. Over-engineered: timing policed to 0.1 ps while level isn't policed at all. |
| Are the parts right? | **Yes.** The risks are supply, not performance: the LTC6957-1 is end-of-life with no bypass. |
| Do the simulations inform? | **The as-laid circuit and EM campaign does** (it found P27-P30). Three numbers aren't decision-grade as absolutes: P30's 100+ dB, the lab-to-flight headline, and the 4.6 ps gate. Missing: level in the thermal gate, a transient thermal run, P30 from the sampler's outputs, the seamed cans, and any SPICE. |
| Floorplan and routing strategy? | **The order of the floorplan is right.** Its weak point is one 24 mm centre column that is clock tree, north-south artery, pMCU and telemetry at once. The router isn't the bottleneck; what it is asked to do is. Rails, long pairs and long slow nets should be planned copper, and the last nets closed by rework on a frozen board. |
| Board size? | **80 mm is right for both.** Area isn't what is short. |
| Layers? | **ECP5 on 8 layers: yes,** with In4 drawn as a real split plane. **Pod on 6 layers** for its first article: 8 layers would cost heater power it doesn't have. |
| Robust, remote, first-run? | Lands, paste, slots and clearances are sound. Weak: recovery with nobody nearby (ECP5), no vibration estimate, no bottom fiducials, state kept outside git, and JLCPCB's 8-layer template never read from a cart. |

## Decisions

**Status key:** now = being done this week; RC3 = in the pod's next revision (RC2.1 stays the released fallback);
owner = needs a person; noted = recorded, no change.

| Finding | Decision | Boards | Status |
|---|---|---|---|
| A1 lanes unmatched (pod 45.2 ps by pair_skew, 33 ps by the review's hand figure; ECP5 73.8 ps) | Match each lane's data-minus-clock delay within 5 ps; a gated lane-match row in pair_skew | ECP5 now; pod RC3 | now |
| A1 bench: the GTP's lane skew and its drift | Measure on the two bench Brain-1s before ordering; it needs a fast scope | pod | owner |
| A2 no in-flight view of the eye | Gateware and firmware: dither the delay word on command, with the injection fold's bit-exact check as the detector; log both edges | both | now |
| A3 level isn't in the thermal gate | Add a level path to sim/thermal_timing.py, reported beside P2f; re-rank the ECP5's heater layout before its placement is frozen; correct the README's stability row | both | now |
| A4 level readout too coarse (0.022 dB a code) | A 16-bit I2C converter with its own reference in the zone: both detectors, and a Kelvin tap of +2V5_CML at each flip-flop | ECP5 now; pod RC3 | now |
| A3, the flip-flop's own temperature (T1's study) | An 0402 NTC on the bottom face directly under each transmit flip-flop, read by the new converter: it turns the largest level unknown (0.086-0.137 dB at the swing's bound) into a measured term of about 10^-3 | ECP5 now; pod RC3 | now |
| A5 two unbudgeted level terms | P28 tap switches fed from +3V3_RF. +2V5_CML: the pod gets remote sense at RC3 with the regulator's corner re-planned; the ECP5's In4 plane keeps the drop small, and the Kelvin taps make it observable | both | now / RC3 |
| A6 P30 only from the sampler's input, ideal cans | Two more EM runs: from the sampler's Q and Q-bar (95 dB pass, 85 dB floor), and with seamed cans | both | now |
| A7 no transient thermal | Add heat capacity; step ground idle to prop wash; give the settle time | both | now |
| A8 bring-up plan thin | One ordered list in BRINGUP.md, each step with its pass number | both | now |
| A9 FRONTEND.md names a bypass that isn't on the board | Fix the document | pod | now |
| A10 LTC6957-1 end-of-life, no bypass | Two unfitted 0402 links round it; the owner buys the stock both boards need | ECP5 now; pod RC3 | now / owner |
| A11 a tripped F401 drops the PLL and RF rails | Feed the two LDOs ahead of the fuse, so a trip drops only the heaters | pod | RC3 |
| A12 the 85 C limit is an ambient rating | The set point becomes a per-campaign firmware number: flight air + 55 C (pod RC3 and ECP5; RC2.1 its own offset, +48 C by default, set from the measured +5V; first written as +58 C, which fails at the low supply corner) between 25 and 65 C; above 36 C air, flight air + 29 C up to 70 C. Every loop then regulates from -20 to 40 C air on both boards. A cold campaign needs a cold calibration (on site or in a cold box): the calibration and the flight must share one set point, and a stronger fan can't substitute. See docs/CAMPAIGN.md | both | now |
| A13 bounds used as coefficients | Say in THERMAL.md that the gate ranks layouts and doesn't predict; replace the inputs with board 1's measurements | both | now |
| A, flip-flop feed chokes | A bring-up experiment on one channel of board 1; no change now | both | noted |
| B1, B3 the ECP5's open nets are walls in the centre column | Stop whole-board campaigns once the placement is frozen; close clusters by rip-and-rework. Move the telemetry chips out from under the fan-outs | ECP5 | now |
| B2 rails are routed, not planned | Draw In4 in the zone by hand as a split plane; take every rail and GND off the router | ECP5 | now |
| B4 the delay chip's pairs route on no stack | Lay DLY_IN/OUT, RX2, REF_MON and U104's outputs first, in reserved lanes; lanes on In5 under the banks for the long slow nets | ECP5 | now |
| B5 no plane under the pod's pairs at the connector end | Solve it first (2D and the eye); then an In4 ground patch under the corridor, and RX1 off B.Cu over the bridge | pod | RC3 |
| B6 the pod's flip-flop row has no margin | Addressed with A5, A11, the six decaps and Q501's re-siting; decided by a study of the row at the start of RC3 | pod | RC3 |
| B7 no bending-mode estimate | Estimate it with the cover on; add a mid-span support in the cover if it's under 100 Hz; a tap test in bring-up | both | now |
| B8 recovery with nobody nearby | A golden bitstream the flash falls back to, a watchdog on PROGRAMN, and a boot strap for the pMCU that the FPGA can drive | ECP5 | now |
| B9 the ECP5's state is outside git | The placement, hardware set and gate scripts move into tracked directories; hardware/ gets the best board at the next campaign's result | ECP5 | now |
| B10 the 8-layer template was never read at JLCPCB | Closed 2026-12-01: the owner's screenshots of JLCPCB's stack-up dialog show JLC08161H-7628 exactly as designed (1.6028 mm). It is a "special stackup" that needs Standard PCBA, which this board uses anyway. The price is still to read | ECP5 | done / owner |
| B11 mfg/release/ holds RC1 | Build RC2.1's release now that the parity gate is clear | pod | now |
| B12 no bottom fiducials, layer numbers or stack-up table | Add all three | ECP5 now; pod RC3 | now |
| B13 J901's tab is 0.38 mm from the cold slot | Accepted at 0.38 mm. Moving it north doesn't fit (the tabs need 12.94 mm of a 12.0 mm band), and widening the slot's bridge costs 0.15-0.2 ps of P2f. 0.38 mm is above JLCPCB's 0.3 mm copper-to-routed-edge rule. The rule: every pad 1.0 mm from a slot; edge-mounted connector tabs 0.35 mm or more from any routed edge | pod | noted |
| B14 0.30/0.15 mm vias board-wide | After closure, grow every via to 0.45/0.25 where the copper allows | ECP5 | now |
| B15 0.12 mm between lands under the BGA | Say so in the order notes; check the DFM preview | ECP5 | now |
| B16, B17 In1's share of the slot's conduction; the clock section at its rating | Recorded; see A12 for the set point | both | noted |
| B, sequence | Order the pod first as the pathfinder, and let its measurements settle the ECP5's order. The owner agreed on 2026-12-01: "it sounds like I'll order the Syzygy board first and test that as much as possible". So RC3 has priority. The ECP5 is ordered only "if my collaborators preferred it or it ended up being significantly better for some reason" (the owner, 2026-12-01). It pauses at its next checkpoint and resumes once RC3 is upload-ready | both | decided |
| B, size | No growth. Add 6 mm at y 60 on the ECP5 only if ten or more nets remain after the planned lanes and planes | ECP5 | noted |

## The pod's RC3

RC2.1 passes every gate. It was kept as the released, orderable board until 2026-12-01, when the owner ruled that it
will not be produced (below), so RC3 is the board to order. **RC3 is now a pass through the generator with a
full re-route,** not a rework of RC2.1. The reason is the rules audit of 2026-12-01
([../CLAUDE_PCB_AUDIT.md](../CLAUDE_PCB_AUDIT.md)): 631 rows, 286 open, and findings spread over the whole board. The
owner has said a full re-route is acceptable. The pod stays on 6 layers.

**Safety, first:**
1. A heater arm line: the over-temperature interlock's pull-up fed from a pMCU pin with a pull-down, so a blank,
   reset or bootloading pMCU holds every heater off. Two set lines sit on the ROM bootloader's UART pins, and a blank
   chip runs that bootloader. Plus 100 k on each set line and 100 nF on NRST.

**From the two strategy reviews:**
2. The lane match within 5 ps (A1).
3. The flip-flop row (B6): +2V5_CML's remote sense or a real plane, the six decoupling capacitors, Q501 re-sited with
   its junction temperature as a placement rule, the heater pass devices as on the ECP5.
4. The 16-bit converter with Kelvin taps (A4), an NTC under each transmit flip-flop, the tap switches on +3V3_RF
   (A5), the LTC6957-1 links (A10), the two LDOs fed ahead of the fuse (A11).
5. An In4 ground patch under the connector-end pairs (B5; for the return path, not eye margin).
6. Bottom and local fiducials, layer numbers, the stack-up block, J901 1 mm north (B12, B13).
7. The pairs' uncoupled stretches and a derived pair-to-pour rule.

**From the rules audit (each measured on RC2.1):**
8. Decoupling at its pins: about 20 of 100 IC supply pins have no capacitor within 5 mm; all nine VIO capacitors sit on
   the tongue, up to 75 mm from their loads.
9. Ground vias under the exposed pads that have none (the three TPS7A94s, the two HD3SS3212s) or only one.
10. No via holes in component pads (12 today).
11. A ground via within 1 mm of every fast via, or the acceptance rule met by construction (33-36 of 127 fail today).
12. Ground under the CLK_Q2 pair (12 mm of each leg has none); the heater track out of J801's launch.
13. A series capacitor on the GNSS sampler taps J702 and J802 (DC-coupled through 1 k today).
14. Parts at their power: R456 into a short (0.16 W on an 0402), R101-R103, and the 1 ohm heater sense resistors
    (0.25 W parts at 0.18-0.22 W).
15. A bypass capacitor at the rail end of each flip-flop output feed. The Q feeds have C286 and C386; the two Q-bar
    feeds get one each. Not on the first choke's far pad: that would short the low band through 100 nH.
16. SMA spacing for a torque wrench (J101 to J402 is 12.0 mm; the rule is 14).
17. Power and ground vias at their class size with two per layer change; ground vias at the far ground pads; fences;
    RF shunt parts' ground vias; the tap nets' class; the test points' grounds.
18. A Basic-parts pass on the BOM (115 of 139 codes are Extended: about $297 of feeder fees).

**Thermal (T1):** 1.5 ohm heater strings (2.5 W a group, as on the ECP5), with one string fed from 3.3 V. That gives
+6.7 C of cold-end window at today's 5 V current (all strings on 5 V would need 2.0 A, SYZYGY's per-port limit).
Conditions: the new pass devices pass the Tj gate at the higher peak; the 3.3 V string has its own path from the
connector, sharing no copper with the clock, PLL or RF regulators' feeds; the 3.3 V pin's total at full heat is 1.6 A
or less. Also the heater re-rank: RC3 gets its own, since RC2.1's positions fail the level gate with 1.5 ohm
strings. No foam change.

**The heater pass device and scaling (both boards, 2026-12-01, from S6's low-supply check):** the groups were
limited by headroom across the FET at the low supply corner (SYZYGY's 4.5 V; the ECP5 buck's minimum), and by
ladders scaled from a sagging +3V3. So:
- BUK98150-55A/CUF replaces the BSP295 (same SOT-223 land): a third of the on-resistance, 15 K/W against 25.
  Linear-mode use was checked: the derated DC SOA is 2.7-3.3 x each worst point's power, and the electrothermal loop
  gain is 0.23-0.48. The phase margin is 72-76 degrees (51 degrees in the cautious nodal sweep).
- The pod's sense resistors are 0.5 ohm.
- Each ladder reaches full scale at +3V3 = 3.0 V (design x 3.3/3.0), and the firmware caps each group at its design
  current.
- Every group then delivers its design current at every corner. The pod's Tj is 103-114 C steady and 124-140 C in
  the fault bound.

**A shorted heater pass device (both boards, 2026-12-01):** THERM_N acts only on the gates, so it can't stop it, and
with one group shorted, 18-32 parts in the zone exceed their 85 C rating (flip-flop A up to 119 C). So each heater feed
gets a high-side cut, enabled by THERM_N:
- the pod: a load switch on the 5 V heater bus and one on group 1's 3.3 V branch;
- the ECP5: the TPS2121 mux's OV pins, driven from THERM_N low.
THERM_N's pull-up comes from HEAT_ARM, so the cut also covers a blank or reset pMCU and the firmware's stuck-loop trip.

**Mounting (B7):** the first bending mode with the cover is 131-175 Hz on RC3 (80 x 161.5 mm and its cover,
mech/modes.py, 2026-12-09; RC2.1 137-182 Hz), so no cover support is needed. The pod's far-end lugs must be fixed to
the airframe at 100 kN/m or stiffer per hole; without them it is 54-92 Hz (RC2.1 60-105 Hz).

**The pass devices' Tj gate (both boards, 2026-12-01), in two lines:**
- Steady: every flight and lab case at 5.5 V, junction 125 C or less.
- Fault bound: one loop stuck at half supply, 5.5 V, a 40 C day, the 70 C set point. The junction stays under the
  part's 150 C maximum, with the margin reported, along with the over-temperature cut-off's time to act.

A single-layer pour can't hold the fault bound to 125 C with 1.5 ohm strings. Holding it there would cost the 1.5 ohm
strings and their +6.7 C. The bound is a stuck-gate fault, which the cut-off ends; RC2.1's Q501 was accepted on the
same standard. Drain pours of 120 mm2 or more are a placement rule.

**Also decided for RC3 (2026-12-01):**
- +2V5_CML: a planned In2 plane through the flip-flop row plus remote sense, no board growth (RC3_PLAN option B).
  R418 16.7 k.
- No ferrites between the channels' rails: a bead after the sense point puts a drop back.
- The GTP REFCLK has 1.8-2.3 dB over the GTP's 350 mV at the buffer's minimum output (4.7-5.2 dB typical), with
  0.1-0.2 dB lost on the way. No change is needed. A bring-up step measures it at J104.

**RC2.1 will not be produced** (the owner, 2026-12-01: "I hope that Pod RC2 will not be produced, given the issues
found"). RC3 is the pod board; RC2.1's release stays in git as history.

**Also decided 2026-12-01 (Prompt 62), both boards:**
- Via in pad is allowed: JLCPCB's Epoxy Filled & Capped is the 6-20 layer default. Vias in pads are listed for the
  order, not failed.
- Material FR4 TG170 (High-Tg, for two lead-free reflows on a multilayer board), per JLCPCB's multilayer design guide.
  The guide's other checks become gates: 3W spacing (4-5W for GHz clocks and lanes), ground stitched at lambda/10 or
  less near fast and RF nets, no acute-angle junctions, hole aspect ratio 10:1 or less, three fiducials on each side,
  and no fast net crossing a split in its nearest plane.
- **No squarer** (S6, sim/PATH_MODEL.md 11.17.9). The LTC6957-1 is in Last Time Buy, and the flight GPSDO (an
  LBE-1421) gives 3.3 V CMOS with fast edges, the case the LMX2572 is specified in, so a squarer buys nothing. The
  LTC6957-1 becomes DNP, with the bypass links fitted, on both boards. ADI's ADCLK905/907/925 aren't adopted: new
  footprints, 0-7 in stock, and no slow-sine advantage: their data sheet (fetched by the owner) plots added
  jitter only from about 0.5 to 8 V/ns, rising to about 300 fs at the slow end, against REF IN's 0.006-0.06 V/ns
  sine. They're built for fast edges. REF IN is now "10-200 MHz: square, or sine +6 to +16
  dBm" (+6, not +4: RC3's 125 MHz REF_MON feed needs it; one figure for both boards); a slow lab sine's noise is unspecified.
  On the pod the LTC6957-1's OUT2 also fed the REF_MON LVDS receiver, so RC3 adds a six-part re-bias network from the
  bypass node; the ECP5 is checked for the same.
- **The drone's GPSDO (LBE-1421, the only one on the drone) runs at 125 MHz,** the owner's decision of 2026-12-01.
  The reference's harmonics (1500, 1625 MHz) leave L1. 10 MHz stays a lab option (autodetected, or stored in
  CAL_REF_MHZ). As built by FG2:
  - the pod: fPD 62.5 MHz, PLL_N 30, 115 kHz loop, 161 fs;
  - the ECP5: fPD 31.25 MHz, PLL_N 80 (not 40), because the charge pump's 625/1250 uA steps can't meet the loop at
    62.5 MHz within the 15 % bound; 102 kHz, 151 fs; still about 5 dB better than 10 MHz. Refitting the ECP5's loop
    filter for 62.5 MHz would gain 3 dB more.
  - Open: the phase detector's harmonic at 1562.5 MHz lies in BeiDou B1I. FG2 checks whether fPD 125 MHz fits; if
    not, bring-up measures the spur at the GNSS inputs.
- The flip-flop NTCs stay mid-chain (no ground tie): a tie would force the ADS112C04's PGA off, 15 mK a code instead
  of 1.24 mK. Their thermal coupling comes from placement, pads beside the exposed pad's via field.
- **The B8666's copper keeps its 0.1025 mm gaps; its mask and stencil become solder-mask-defined** (the coordinator,
  2026-12-09, from Pod layout agent 17's measurements).
  - The part's own land pattern has 0.0625 mm between ground and signal. gen/footprints trims it to 0.1025 mm, above
    JLCPCB's 0.09-0.10 mm copper spacing, but below the 0.15 mm "SMD pad to pad (different nets)" row of their
    capabilities page.
  - Trimming to 0.15 would make the lands narrower than the part's 0.2 mm terminals: a weaker joint, traded for a
    review flag. The copper also stays as row C's EM model was verified.
  - The real risk was a solder bridge from an RF pad to ground. The mask and paste are now solder-mask-defined:
    margins -0.0125 mm on the squares and -0.01 mm on the bars, giving 0.125 mm dams against JLCPCB's 0.10 mm (green,
    1 oz). Paste area ratio is 0.56 at a 0.10 mm stencil.
  - The order's assembly remark names the parts and asks JLCPCB not to change their pads.
- **U517 (TPS22975, the +3V3 heater switch on B) needs no vias in its thermal pad** (the coordinator, 2026-12-09).
  - RX1's planned In2 lane runs under the pad, so no through via can land in it. Moving U517 would redraw the heater
    bus; moving the lane would need a new EM proof.
  - The data sheet says the pad is "Tie to GND" and that vias are "optional depending on application". The switch
    dissipates about 12 mW (0.75 A at about 22 mOhm).
  - checks.py's ep_vias asked for 2 only by its default ("guess"), with no row for this part. It gets its own row: 0
    vias in the pad, but the pad must join the B.Cu ground pour solidly (no thermal relief), with at least 2 GND vias
    in that pour within 1.5 mm of the pad's edge.
- **Exposed-pad via counts for the parts that had only a guess** (the coordinator, 2026-12-09, from Pod layout agent
  18's data sheet reading). Each row now cites its data sheet. Each via (0.45/0.25 mm, F.Cu to In1 through 0.21 mm of
  7628) is about 32 K/W and 0.09 nH. sim/thermal.py spreads each part's heat over a 4 x 4 mm patch and can't judge a
  count, so the count is set here.
  - **ADCLK944 (U103): 4.** It dissipates 0.35 W, and theta-JC to the paddle is 1.5 C/W, so nearly all its heat leaves
    through the vias. The data sheet asks for "a grid of vias ... down to the VEE power plane". Four vias put 2.8 C
    across them; two would put 5.6 C, in a zone whose hottest parts already run near 90 C.
  - **NB7V52M (U201, U301, U710, U810): 4.** Each dissipates about 0.27 W. The data sheet says the pad "must be
    electrically and thermally connected to VEE", and its theta-JA of 42 C/W is on a board with 8 filled vias under
    the pad. Four vias put 2.1 C across them; two would put 4.3 C.
  - **ADL5904 (U107; also U106, U203, U303): 2.** It dissipates 12 mW, and any count gives under 0.5 C. The data sheet
    asks for a low-impedance ground plane and gives no count. Two vias give about 0.05 nH, and pins 11 and 15 are
    ground as well. U106, U203 and U303 keep the vias they have. U107 gives back the two the fill added, beside
    the +3V3_RF break.
- **The bar RC3's finish must reach, gate by gate** (the coordinator, 2026-12-09, from Pod layout agent 18's checks.py
  run on c13_s13 after the stitch tools). No bound is loosened. RC3_PLAN section 7 already lets EM-verified boxes pass
  by S6's re-run; this ruling says how that applies to each failing gate.
  - **Must pass on the closed board:**
    - tp_ground: move TP424.
    - power_vias: grow_vias.py, then local fixes.
    - sma_legs: J402's +3V3 run leaves the legs' circle, as a plan row if it is planned copper.
    - fast_return: every fast via outside an EM-verified box. TX1's vias by J1 (2.7 mm) and U104's outputs come
      first.
  - **Inside an EM-verified box** (shunt_gnd at the bank-front chokes, R701/R801, R703/R803, R114 and D701;
    gnd_pad_via at the LFCG/LFCV filters' ground lands; fast_return at the lane and pick-off vias):
    - The stitch tools may add ground vias there where they fit.
    - Each item stays listed against the gate's own number. It is closed only by S6's EM run on the closed board's
      copper meeting that box's own specification.
    - A miss changes the copper.
  - **edge_stitch:** RC3 has 292 mm of gaps against RC2.1's 718. The gaps are where routed copper runs in the 1.5 mm
    band, so only a plan change closes them.
    - A plan-level trial keeps the band clear for stitch vias at 4 mm: planned rails and router copper move in.
    - If it passes its plan test with 0 refused and DC still passes, it becomes plan g7 and a campaign c15, and closure
      takes c15's best.
    - If not, each remaining gap is listed with the copper that fills it, for a ruling.
  - **The rules_check rows** (spacing_3w, acid_trap, stitch, in5_split), all of which RC2.1 also fails:
    - acid_trap: removed where tidy can do it.
    - spacing_3w: judged on fast and RF nets only, each pair listed.
    - in5_split: describes the ECP5's 8-layer stack. It is marked not applicable in the pod's configuration, with that
      reason, unless it measures something real on the pod.
    - stitch: follows edge_stitch and fast_return.
  - **The floor:** RC3 must beat RC2.1 on every gate, in RC3_PLAN section 7's table. Anything above a gate's limit
    after the finish comes to the coordinator one item at a time.
- **Four finish questions from Pod layout agent 18's hand-back** (the coordinator, 2026-12-09).
  - **Clocks against noisy nets (tools/rc3/clk_clear.py), a new gate.**
    - Against switching nets (SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL, and any PWM line): a stretch fails where
      a clock net's copper runs within 0.5 mm of one, edge to edge, on the same layer or on the facing inner layer
      (In2 and In3), within 30 degrees of parallel, for 1.0 mm or more. A crossing at a steeper angle passes. These
      must pass on the closed board.
    - The heater links, gate drives, current-sense lines, enables and set lines carry DC or a slow loop: the heaters'
      pass devices run linear. Their stretches are listed with their lengths and fixed where a rework does it
      cheaply. They are not gated.
    - Why: a clock's jitter comes from fast edges near it. A DC line beside a differential clock adds little.
  - **J701/J801 edge gaps:** add the ground vias at (74.6, 33.8) and (5.4, 33.8). They sit inside EM-verified
    launches, so both launch boxes go on S6's list for re-verification on the closed board. That follows the finish's
    bar above.
  - **in5_split stays a gate on the pod:** In2's supply pours under In3's fast lines are a real reference split.
    - Each crossing is listed with its net.
    - A transceiver lane or a reference or bit clock crossing a split is fixed, or goes to S6 if it lies in an
      EM-verified box.
    - A slow net crossing one passes, since In4's ground stays under it.
  - **ADS112C04 (U416, U417): the 0.8 mm thermal pad ("Connect to AVSS") gets an EP_MIN row.**
    - Either 1 via in the pad (filled and capped), or EP_POUR's condition: the pad joined solidly to its face's
      ground pour, with 2 or more ground vias in that pour within 1.5 mm.
    - The via in the pad is preferred, since the pad is the converter's analog ground.
    - Like the CostasLink paddle lesson, ep_vias must count every ground pad under a chip, named in EP_MIN or not.
- **+3V3_PLL's 1 % drop: copper first, remote sense only as the fallback** (the coordinator, 2026-12-09, from Pod
  layout agent 19's hand-back). Plan g7's test (pb10) held 0.899 %, with an F.Cu feed of 43 mm and 34 mm on In2. g8's
  rails stage goes round the 17 newly planned rows: 83 mm on F.Cu and 51 on In2, 1.21 %. x3's finished board reads
  1.28 %. The limit stays at 1 % with no waiver, as RC3_PLAN D4 says.
  - **First:** put the feed back on pb10's line on the closed board, or as a plan row, moving whichever of the 17 rows
    stands in its way. Or add a parallel run on another layer, over the same bridge.
  - **Fallback, approved here if copper cannot reach 1 %:** remote sense, as +2V5_CML has it.
    - A new net SNS_PLL from U404 pin 8 to the centre of U102's VCC pins.
    - 1 uF from SNS to OUT at U404; 100 ohm at the sense point.
    - The sense line is 0.15 mm on an inner layer between ground fills, 0.35 mm or more from any fast net.
    - A new frozen netlist set, and sim/pi/cases_pod.py's sense point moved.
    - The sense line must pass clk_clear and analog_ref, since it feeds the PLL's regulator loop.
  - **Not now: moving U404 beside U102.** CostasLink's 12-09 lesson asks first why a part that fails a rail gate is
    where it is. Here the answer is the regulator corner, where all the LDOs sit by the cold end, and moving one into
    the heated zone redraws the zone's heat. It is recorded for the ECP5's resume and any later pod revision.
  - Why the limit matters little in the circuit but stays: the LMX2572 runs from 3.15 V. 3.29 V, less the regulator's
    1 % and a 1.28 % drop, leaves 3.21 V. The 1 % is the plan's own bar, and pb10 shows the board can meet it.
- **Two gates Pod layout agent 20 found unwritten** (the coordinator, 2026-12-09).
  - **Fence density (RC3_PLAN section 9 rows 61 and 64) becomes a checks.py rule.**
    - The measure is the audit's: ground vias within 1.2 mm of the run, per mm of outer RF run, for each RF-class net
      with 4 mm or more on an outer layer. Each net also reports its longest gap between fence vias on each side,
      against item 17's 1.2 mm target.
    - The gate is CLAUDE_PCB gate 32's 1.5 per mm. It is not loosened.
    - The stitch tools add fence vias where they fit. A net still under the gate inside an EM-verified box is closed
      by S6's re-run, as the finish bar says. Any other net comes to the coordinator, one at a time, with its number.
    - RC2.1 read a median of 1.07, with FFQB_B at 0 in 8.0 mm; RC3 must beat it.
  - **pair_skew's uncoupled column (row 30) is gated for the fast pairs only.**
    - Gated: the transceiver lanes (planned "coupled pad to pad; breakouts under 1.5 mm a leg") and the 3.75 GHz
      clock pairs. A leg's longest uncoupled stretch over 1.5 mm, outside an EM-verified box, is fixed. Inside a
      box, it goes to S6.
    - Every other pair is reported with its total and longest stretch, not gated. The 125 MHz references, like
      OSCin's 13.6 mm through R143/R144 on c15h_s13, carry no fast edge for the mismatch to convert.
  - **Agent 20's two follow-ups** (the coordinator, the same evening).
    - **Fence width floor: 0.25 mm,** as the audit's script measured. That keeps the RC2.1 comparison like for like.
      Narrower RF-class copper (pair legs, bias feeds) is reported, not gated.
    - **The loop lines (LOOP0/1) are gated with the transceiver lanes.** They carry the same 3.75 Gb/s stream.
    - **All nine gated pairs fail the uncoupled column on the planned copper**, 2.5-7.3 mm, at U103's pins and J1's
      breakout. The plan's own target says 1.5 mm.
      - First, check the tool by hand on the worst stretch (TX clock lane 1, 7.33 mm). PAIR_GAP_MAX is 0.20 mm edge to
        edge, so a 0.5 mm-pitch fan-out may count as uncoupled. Confirm the stretch is real before acting on it.
      - A real stretch inside an EM-verified box is named on S6's list. The re-run on the closed board's copper
        decides it.
      - A real stretch outside any box comes to the coordinator with what changing the breakout would cost, before
        any planned lane is changed.
    - **GTP RX0 could not be followed** from U711.4 to J1.5. That is a failure until shown otherwise: either the net is
      broken, or the tool can't follow it. KiCad's own count on the closed board must show RX0_P whole.
    - **The stitch step added no fence vias** (dry_x3 reads 1.08 after it). The finish adds fence vias along
      RF runs where they fit, at item 17's 1.2 mm a side. RC3 must beat RC2.1 by the same measure.
    - **What counts as coupled** (the coordinator, 19:15, from agent 20's hand check). A leg counts as coupled where it
      runs at its pair's own designed gap, within 0.05 mm, on the same layer. The lanes are designed at 0.15 mm
      (rc3_lanes.json), so their threshold stays 0.20. A pair whose class is designed at another gap is tested
      against that gap.
      - A 0.5 mm-pitch fan-out at 0.30 mm is not coupled. For 0.20 mm legs over the 0.21 mm prepreg, 0.30 mm gives
        about 118 ohm differential, against about 102 at 0.15 and 135 uncoupled (IPC-2141 estimate, er 4.4). That is halfway to
        uncoupled. The plan's 1.5 mm breakout budget a leg is where the pin pitch's fan-out lives: converge to the
        designed gap within it.
      - **The staggered via pairs are the real fault.** CLK_Q2's lane at U103 has N's via 2.25 mm before P's, then
        In2 at 0.34-0.95 mm apart. TX0's is at J1. Both lie outside every EM-verified box, so no proof is lost by
        changing them. Lay each via pair side by side, then the legs at the designed gap. Cost it first; if it stays
        in the lane's own corridor, do it in the final rework. Otherwise bring the cost to the coordinator.
      - The sampler clocks at 0.30 mm along most of their F.Cu length are tested against their own class's gap. If
        that gap is 0.15, they are re-laid at it in the final rework.
      - Loop lane 0's 10.7 mm at U712 is named on S6's list if it lies in P28's box. Otherwise it is fixed as above.
    - **Fence vias:** RC3 now beats RC2.1 after the new fence step (median 1.43 against 1.18; 17 nets under against
      21). The 17 left are sorted at the finish by the bar: EM-box nets go to S6, and any other comes to the
      coordinator one at a time.
    - **The uncoupled stretches outside the EM boxes stay as laid for RC3, and a model bounds their effect**
      (the coordinator, 20:20, from agent 20's costs). Each fix needs placement 9e changed (CLK_Q2 and CLK_Q0 at
      U103: R114, R132, R133, C146, R137; the sampler clocks: R115-R118, C723/C724/C823/C824) or planned rows
      refused. J1's copper-only trial refused 71 more planned items and still left TX0 at 2.3-2.6 mm. Either way
      closure would restart from a campaign, about a day.
      - **For RC3:** the stretches are a known limit of its placement, listed with their numbers. The uncoupled gate
        stays at 1.5 mm, and these items are closed by a model, not waived.
      - **The model, on S6's list:** the TX lanes and the 3.75 GHz clock paths (sim/serdes_eye.py, sim/clock_paths.py)
        on the closed board's copper, with each stretch modelled at its measured gap and layer. It passes if:
        - the transmit eye at the flip-flops stays at or above RC2.1's 63 ps window, worst case on both lanes;
        - each 3.75 GHz clock's swing at the flip-flop clock inputs stays within 0.5 dB of the same path at the
          designed gap.
        If it fails, option (b) follows: placement 9f around U103 and the samplers, and a g9 fold at J1.
      - **Recorded for the next pod revision either way:**
        - Lay every lane's via pair side by side.
        - Keep the fan-outs at U103, the samplers and J1 within the 1.5 mm breakout budget.
        - Place the taps and terminations (R114, R137, R115-R118) off the lanes' side-by-side spots.
      - LOOP0's 10.7 mm is P28's EM-verified leg-tie escape: on S6's list, no change. RX1's 2.8-2.9 mm is J1's
        anti-walling stub design: in the model, no change.
      - **RX0:** the finish's join of the two near-miss ends (RX0_P 0.175 mm, P2C_CLK_N 0.150 mm) is accepted in
        place of lane_ends.patch. It moves no lane.
- **Six questions from the consistency audit** (the coordinator, 2026-12-09, 21:40; docs/review/CONSISTENCY_2026-12-09.md
  section 5).
  - **The SYZYGY DNA's 3.3 V load:** RC3's image states 1600 mA, the design bound that the firmware's cap on group 1
    holds. Today's image says 750 mA, and RC3 draws 1.45 A at full heat. RC2.1's image keeps its own figure. test_dna.c
    checks each build's 5 V and 3.3 V loads against sim/budget.py's figures for that revision.
  - **`make` builds RC3 by default.** RC2.1 stays buildable with POD_RC=2.
  - **The MMCX test jack C3174373** had 11 in stock against the 10 that two assembled boards need. Nothing is
    reserved: the owner reserves parts near ordering. A footprint-compatible alternate is found and recorded beside it
    in docs/TO_FETCH.md S1d, and stock is checked again at ordering.
  - **rc3_9m's stale sheet text** (REF IN, REF_MON, REF SQ and +3V3_RF still describe the squarer; OUTLINE_DESC says
    155.5 mm) gets a text-only patch to gen/ and the frozen set, with the same netlist proof as the power note.
  - **tools/podfix/thermal_gate.sh** reads RC3's heater total from build/budget.json instead of a typed 7.5 W.
    pb12's verdict must come out the same.
  - **sim/power_paths.py gains RC3's path:**
    - the squarer DNP;
    - +2V5_CML sensed remotely at its sense point, with the frozen netlist's set point;
    - heater group 1 on 3.3 V;
    - the BUK98150 pass devices.
    RC2.1's path is kept. It is rerun, and DETAILS' precision-rails row gives RC3's numbers.
- **The audit's phase 2: RC3's heater gains, and four ECP5 questions** (the coordinator, 2026-12-09, 22:00;
  docs/review/CONSISTENCY_2026-12-09_ECP5.md).
  - **RC3's heater PI gains are re-derived** on placement 9e and the 161.5 mm outline. `make check-gen` fails today
    because the gains came from a layout solved on the 155.5 mm outline.
    - The derivation uses RC3's groups: 1.5 ohm strings, group 1 on 3.3 V, the BUK98150-55A, and the 9.98 W total.
    - The gains are firmware values (config for POD_RC3), not netlist values.
    - test_heater.c and check-gen must pass.
  - **ADL5904 current:** both boards use the data sheet's supply current at their operating condition, cited by page.
    The ECP5's uncited 22/26 mA goes, and so does the pod's "p.?" citation.
  - **LMK1D1204 at 312.5 MHz:** use the data sheet's IDD at that frequency if it gives one. Otherwise keep 72 mA (its
    100 MHz maximum) plus 20 %, labelled as a bound.
  - **The ECP5's power budget is written,** under the pod's guard:
    - no value the rp17 netlist carries may change;
    - the old block is kept beside the new one;
    - its readers (build.py, cases_ecp5, rules_check, doc_check) are rerun.
  - **The ECP5's 1.2 ohm strings:** the Tj gate no longer bars them with the BUK98150-55A (115.8 C steady, 135.3 C in
    the fault bound). They stay out of release until the ECP5's resume. That resume decides them against its power
    budget and the cold-end window they buy, with heater gains on its frozen placement.
  - **The ECP5's generator sources are fixed now; its netlist changes at its resume (rp18).** No one is routing it,
    so the sources are corrected now:
    - REF IN reads +6 dBm in gen/sch_signal.py and gen/silk.py;
    - LOOP_NOTE prints the ECP5's own loop;
    - gen/lpf.py tunes REF_MON to 125 MHz, the flight reference, with the comment naming R182;
    - sim/power_paths.py is ported from the pod's RC3 path.
    hardware/ (rp17) is not regenerated now. A REF_MON filter tuned for 10 MHz would starve the reference counter at
    125 MHz, so rp18 must carry the change before the ECP5 is built. That is recorded in HANDOFF_ROUTING 19.c and in
    its README's status.
- **Moving slow control rows inside EM-verified boxes for g9** (the coordinator, 2026-12-10, 01:30, from Pod layout
  agent 21's trials).
  - **FF_NTC_B_N's 3 planned items at R462.1 in bankB may move.** CML_SNS_B's walled pad lies in bankB and has no other
    exit.
  - **The six re-trialled signal rows may move inside the boxes** (TX_EN_3V3, S_TRIG, S_REF_MON, S_RX_SEL, SZG_SCL,
    SZG_SDA), but only if the no-move variants g9U/V break the rails. The variant that moves less is preferred.
  - **Why it's allowed:** a box's EM proof closes only by S6's re-run on the closed board's copper. Router copper inside
    every box already differs from seed to seed, and slow control rows moving there are the same kind of change.
  - **The conditions:**
    - The moved rows stay in their class and clearances.
    - A moved row adds no new run beside or crossing an RF, lane or clock structure, on its layer or the facing one,
      compared with g8b. Any new one is listed with its length and gap, for S6 and the coordinator.
    - Every box a moved row touches goes on S6's list with the moved items counted.
  - **The finish's via gates on z2's rehearsal:** the new fix step brings power_vias to 63 (RC2.1 283 by the same
    checks.py) and fast_return to 39 (RC2.1 40). Outside the boxes both still reach 0, or come to the coordinator item
    by item. fast_return must end clearly ahead of RC2.1, not level with it.
  - **Follow-up (02:55): g9 is the g9W variant, and none of the six signal rows moves.** g9U/V broke one heater link
    (R544.1, boxed by +5V's moved copper), so g9W plans Net-(R543-Pad2) as well. Two existing rows move inside boxes:
    FF_NTC_B_N in bankB (3 items out, 8 in) and SNS_SCL in legs1 (1 out, 4 in, at R395.2). SNS_SCL's move is allowed
    for the same reason as FF_NTC_B_N's, because R395.2 is CML_SNS_B's other walled pad. Both boxes go on S6's list.
    The new plan nets add three runs beside clock structures:
    - HEAT1_I beside P2C_CLK_P, 7.08 mm at 0.29 mm on In3 (the best board's router copper ran 9.7 mm there);
    - PLL_SYSREFREQ beside REFCLK2_P, 2.40 mm at 0.33 mm;
    - PLL_SYSREFREQ crossing U104-OUT1_P.
    They are accepted as listed. Under the 12-09 clk_clear ruling, current-sense lines are slow nets and are listed,
    not gated, and PLL_SYSREFREQ is a static control line. S6 gets the three runs with their lengths and gaps.
- **The closing board's plan, and no g9b write-back** (the coordinator, 2026-12-10, 04:25, from Pod layout agent 21's
  hand-back).
  - The zt boards carry zs61's free routes for its five soft nets, not g9's rows. They are not written back into the
    plan as a g9b: re-planning whole rows moved the rails in every trial.
  - The release board's provenance is recorded instead, in LAYOUT.md: the base campaign and seed, the plan at each
    step, and each closure step's seed and rip list. Every plan file in that chain is tracked in git.
  - The finish's fix step reads the closing board's own plan test (FIX_PLAN). A board whose planned copper fits
    neither g8b's (pb12) nor g9's (pb13) comes to the coordinator before its finish.
  - A closure step also runs on c16_s22 (9/10), a line built purely on g9, so a closed board can match the installed
    plan.
  - **Follow-up (04:30), from Pod layout agent 22's provenance count.** c16_s22 carries all 326 of g9's own items, so
    its closure line (zu) is pure g9 and finishes with FIX_PLAN=pb13. zs61, and so any zt board, fits neither plan:
    its repair and its free soft nets re-routed about 700 planned items, though the electrical rows checked are whole
    (SNS_CML 84/84, VIO 206/209, REF_FILTA 20/21).
    - The zu line is preferred for release.
    - A zt board that closes first is finished at once as a candidate, with FIX_PLAN=pb12. Before its finish:
      plan_in.py checks every electrical row, and moved_rows.py against pb12 puts every EM box with re-routed planned
      items on S6's list with counts.
    - The release board is a zu board if it closes within two steps of the zt board and its gate table is as good or
      better. Otherwise it is the zt board, with its chain and moved-rows list recorded. The coordinator decides on
      both tables.
  - **Follow-up (06:17): the zu line lays every g9 row hard, and +5V_HEAT's planned feed is fixed as g9.1.**
    - zu01 (KiCad 7/9) had drifted off g9: the rework took the rows of nets it did not rip as router copper, and it
      re-routed 14 nets' g9 rows (178 of g9's 326 own items kept). From zu01 on, the zu line runs with ROWS_ALL=1. If
      that stalls, the zt line becomes the release line.
    - +5V_HEAT's F.Cu feed, the same row in g8b and g9, ends with its edge exactly on the entry pour's edge, the only
      joint to its two trunk vias. KiCad counts that edge-to-edge touch as unconnected, even on pb13's refilled plan
      board. gen/tidy.py's _touches tests only filled zone area, so it trimmed the feed as a stub. g8b boards closed it
      only where the router added a join.
    - The fix is at the source, g9.1:
      - the feed joins the trunk via at (68.45, 54.2) directly by an F.Cu jog at the row's width;
      - the plan test pb14 must be clean, with +5V_HEAT whole by KiCad's count;
      - tidy's _touches counts an unfilled same-net zone's outline, checked by listing every item it now keeps on
        pb13's board.
      The closing board gets g9.1's +5V_HEAT row before its finish, recorded in its chain.
  - **Follow-up (06:22): g9.1 installed, and tidy's zone test is left as it was.** g9.1 changes one line of
    +5V_HEAT's row (an F.Cu jog to the trunk via). Checked on pb13's refilled board: +5V_HEAT whole, no new DRC
    violation. Plan test pb14 runs on it. The tidy change is dropped:
    - the flow fills every zone before tidy, so its new branch never fires;
    - tested on an unfilled board, it kept one stub that joins nothing (451 of its 452 kept items were real joints).
    The patch is kept unapplied. The class is caught in the plan instead: tools/rc3/plan_ends.py lists every planned
    end that only touches, or nearly touches, its own net's pour or via.
  - **Follow-up (06:42): pb14 passes; the six near-miss ends go into g9.2.** pb14 (g9.1): nothing refused, rails
    whole, +5V_HEAT whole by KiCad's count on the refilled board. plan_ends.py lists six other ends that only just
    touch or miss their own net's pad or via. All are gen's own fan-outs and escapes: +3V3, SNS_SCL, G0_QB outside
    the boxes; +2V8_GNSS at R901.1 in lane1; GND at (12.17, 58.257) and Net-(L289-Pad1) in legs0.
    - All six go into g9.2, each as one segment to its own pad's or via's centre. Inside the boxes this is allowed:
      a same-net join inside the net's own copper moves nothing and adds no run beside a structure (the 01:30
      conditions).
    - Each in-box item reports its new copper outside the existing outline (about 0; more than 0.05 mm² comes back),
      and both boxes go on S6's list.
    - Plan test pb15 must also show plan_ends at 0.
  - **Follow-up (07:32): the zt line is the release line, and plan_ends.py is run on the closing board itself.**
    The zu line's every-row-hard step (zw121/zw122) could not beat zu01's 7/9, so it stopped. pb15 passed, so g9.2
    stands. On a zt board:
    - g9.1's and g9.2's fixes go in only where the board carries the same gen or planned copper (+3V3, +2V8_GNSS, and
      the nets a step re-lays from g9.2);
    - plan_ends.py runs on the closed board before and after its finish and must list 0, each hit fixed by the same
      one-segment rule;
    - +5V_HEAT may stay router copper (zs61 re-routed it) if it is whole by KiCad's count, dc.py shows no MODEL GAP
      with the worst heater string within its gate, and its narrowest feed segment is at least its class width.
    The release chain: c15h_s13 (g8) -> z2 (g8b) -> zs61 (g8b) -> zt91 (g9) -> zv93 (g9) -> step 3 (g9.2) -> finish
    (FIX_PLAN pb12).
  - **Follow-up (07:54): the zt line's +5V_HEAT is re-laid from g9.2.** On zv93 (and zt91), +5V_HEAT is router copper:
    119.5 mm at 0.60 mm (the Power_5V class is 0.80; the plan lays 1.0), with a 0.15 mm B.Cu neck into the trunk via,
    on a feed carrying about 1.5 A. dc.py shows no MODEL GAP, and the worst string reads 2.707 % against the 3 % gate.
    Widening leaves 13.4 mm at 0.60 mm, so the 07:32 width condition fails. The next zt step rips +5V_HEAT and lays its
    g9.2 rows hard (1.0 mm, with g9.1's jog to the trunk via). On the closed board, +5V_HEAT's narrowest segment
    between the entry pour and the strings must be at least 0.80 mm. The finish rehearsal on zv93 (FIX_PLAN pb12)
    stands as a rehearsal only.
- **RC3's thermal timing against RC2.1: no hardware change for RC3** (the coordinator, 2026-12-10, 08:03, from Pod
  layout agent 22's helper; build/rc3/a22h/).
  - The finding:
    - RC3's P2f excess over RC2.1 (4.15 against 3.42 ps worst) is all on the hot day: in prop wash RC3 reads 3.45
      against RC2.1's 3.42.
    - At 65 C on a 40 C day the loops back off to about 1 W, and 97 % of a group's heat is then in its pass device.
    - Layout A put Q501 13.7 mm from its sensor U505 (RC2.1: 27.5 mm), so the withdrawn heat comes from beside the
      sensors. The SAWs lose 88-90 % of what the sensors lose (RC2.1: 95-103 %).
    - With Q501 at RC2.1's spot, P2f is 2.92 ps. With 2 ohm-equivalent strings, 3.40.
  - The ruling:
    - RC3 keeps its placement, strings and outline. It passes the 4.6 ps gate, and the real fix is a placement change
      that would re-open the routing. Q501 at least 25 mm from its sensor is listed for the next placement.
    - The floor rule on P2f is judged on the closed board by the gate's own model, with its bridge copper taken from
      the board, as RC2.1's 3.42 was. The 10 mm coverage map is context only: it puts RC2.1 at 4.58.
    - If RC3 is still behind RC2.1 there but under 4.6, the exception is accepted for RC3: hot day only, cause known,
      fix listed. The README says so.
    - Hot-day flights already use the campaign rule's higher set point (69 C on a 40 C day: 3.69 ps).
  - **Open:** the 0 C campaign at a 55 C set point reads 4.82 ps in prop wash, over 4.6. The gate's model runs at each
    of CAMPAIGN.md's set points on the closed board, for RC3 and RC2.1 alike. Any campaign case over 4.6 brings a
    change to the campaign rule.
- **The release bar for the items RC3's rehearsal finish leaves level with or behind RC2.1** (the coordinator,
  2026-12-10, 08:35, from Pod layout agent 22's finish rehearsal on zv93, KiCad 3/9:
  build/rc3/a22/gate_table_dry_zv93_vs_rc21.txt).
  - The rehearsal is ahead of RC2.1 on most gates:
    - clk_clear 0 [3], mask_dams 0 [20], decoupling PASS [36 over 3 mm], power_vias 63 [283];
    - edge_stitch 20 mm [718], lane_match 0.9 ps [45.2], pair_planes 4 [6];
    - every DC rail; +3V3_PLL 0.777 % after the finish's pll step.
  - **Must pass on the release board:**
    - launch_check --in2 (2 failures) and JLC in5_split (23 crossings on 8 nets);
    - DRC at 0, including its 9 parity items;
    - no dc IPC row: g8b's 0.20 mm In2 row on +2V5_CML at 0.615 A is widened, or re-laid from g9.2;
    - the sheet hug.
  - **fast_return:** at most 30 in all (RC2.1 40; the rehearsal is level at 40). The 19 outside the EM boxes reach 0,
    or come to the coordinator item by item.
  - **To the coordinator item by item:** analog_ref's 10 nets (RC2.1 3), each with its bandwidth or filter and the
    rail it faces; cp_ground's 13.2 of 73.0 mm (RC2.1 5.8 of 35.4).
  - Thermal P2f 4.17 ps is the recorded hot-day exception. The uncoupled stretches are the known limit.
  - **Follow-up (09:02): Q501 moves in the next round.** The owner said moving the part, and the re-route it brings, is
    fine in the next round, with no rush. So the next round starts from placement 9f:
    - Q501 at least 25 mm from its sensor U505, checked first with the gate's thermal model;
    - then plan g10 from g9.2, re-laying only the rows the move touches, a plan test, and a full-build campaign.
    The zt line's +5V_HEAT step runs only as a fallback, on idle cores. Other next-revision items the same re-placement
    can take (the uncoupled stretches' fix list) are named in LAYOUT.md's next steps.
- **Q501's site for 9f, and running both lines (the owner, 2026-12-10, evening; the coordinator's session from 16:23,
  `date` read 20:49 when this was written).** The gate's thermal model (build/rc3/a22h/, jobs10-14: 104 + 88 + 10 + 168
  placements, each Q501 alone moved on 9e) gives:
  - Bottom-side sites near the strings (x 25-55, y 35-55) all fail, 4.2-6.3 ps: they heat the SAWs.
  - **The plateau, (55.5-56.5, 57-62) on B, turned 90:** P2f 2.78-2.87 ps, Ls 0.0164-0.0169 dB. It is 25.1-27 mm from
    U505, and y 56 already gives 3.38.
  - The in-zone sites whose pour box touches no lane, clock or RF row all have Ls 0.030-0.036 dB, worse than RC2.1's
    0.0292, so they fail the floor rule. The only real cold-end site, about (30, 20), gives about 3.3 ps.
  - **A correction on the record:** the "empty cold-end corner" first offered (x 65-80, y 0-12) is the cutaway beside the
    SYZYGY tongue, off the board. The thermal model gave numbers for those off-board points without complaint. The
    owner's first answer ("A, a weak preference") was given on that error and is withdrawn.
  - **Measured cost of the plateau:** Q501 and a 120 mm2 drain pour there displace about 16 nets' planned B copper:
    RX1_P/N, REFCLK_P/N, INJ1_P, the GNSS vias G1_INJP and G1_O1, and about ten supply and slow rows (+3V3, +2V8_GNSS,
    +5V_HEAT, F9PB_3V3, PPS_3V3, S_RX_SEL, THERM_N, Net-(C401-Pad1), Net-(R510-Pad2)). Best site: (55.5, 57.5), turned 90,
    with a pour of about 10 x 12 mm north of the tab (build/rc3/a23/opt_site*.txt).
  - **The ruling (the owner): both lines in parallel.**
    - The zt line on 9e stays the release candidate: closure, the finish and the gates, with Q501 where it is.
      P2f 4.15-4.17 ps stays the recorded hot-day exception.
    - Placement 9f (Q501 on the plateau) and its plan g10, which re-lays the displaced rows locally, run on idle
      cores beside it, with its own plan test, campaign and closure.
    - Whichever is ready and better goes to the owner for the order. 9f re-opens lane match, the lane1 and bankB EM
      boxes, and every displaced hard row's checks.
- **The release bar's must-pass items, as tools in the finish; in5_split's floor is RC2.1's 0** (the coordinator,
  2026-12-10, 20:49-21:40 by `date`, on the rehearsal board dry_zv93).
  - **New finish steps** (tools/rc3/finish.sh; the default order is ends, tune, tp, islands, pll, cml, stitch, fence,
    grow, fix, split, clean, fields):
    - cml: widen_net on +2V5_CML. The dc IPC row goes from FAIL to "ok"; every rail still passes.
    - split: tools/rc3/split_fix.py. JLC in5_split 23 -> 6. An In2 outline edit is kept only if KiCad's unconnected
      count does not grow.
    - clean: tools/rc3/clean_drc.py. The 19 DRC items -> 0: dangling stubs and the bridges' one-layer ground vias
      deleted, the two '+5V entry' pours joined, the silk placed again, U505's pin-1 mark clipped off J801.2.
    - fields: tools/rc3/production_fields.py. The 9 Production parity items -> 0. gen/board.py now copies the field
      in builds too.
    - fix_vias' second vias: their pads are kept apart. Touching same-net pads made KiCad flash both vias on every
      plane: 84 pairs, and the cause of launch_check --in2's two failures under G1_N1.
  - **in5_split must reach 0, as RC2.1 does** (rules_check on hardware/: PASS, 0 crossings).
    - dry_zv93's last 6 crossings are TX1's. The router ran TX1 on In3 under the +3V3 pour and across lane 1's bridge
      on In3. On the bridges In2 holds only +2V5_CML, and "(no copper)" counts as a plane.
    - A plane edit can't clear them: a GND corridor over TX1 cuts off the part of +3V3's pour that holds J1's +3V3
      cluster's only In2 link, and no straight F.Cu/B.Cu jumper fits.
    - So TX1 is re-routed. The opt-in router cost DRONECHIRP_SPLIT_COST=1 (gen/routes.split_dear) makes a fast net's
      In3 step under a supply pour or on a slot bridge cost 5x.
    - Trial a23_tx1 re-routes TX1_P/N on zy95 with it. If TX1 comes out with 0 crossings and nothing else gets worse,
      the zt line carries TX1 that way, and later closure steps pass DRONECHIRP_SPLIT_COST=1.
    - The 9f line (agent 23) is to port the cost and gate in5_split on its plan.
    - If the trial fails, TX1's crossings come back to the coordinator with the facts. No waiver is given here.
- **analog_ref's 10 nets: the facts, and a pre-ruling for the closed board** (the coordinator, 2026-12-10, between
  21:41 and 21:43 by `date`; dry_zv93's rows, build/rc3/finish/dry_zv93/gates/analog.txt; parts from the frozen netlist 9m).
  - HEAT1_I, HEAT3_I, HEAT4_I (34.6 mm of HEAT1_I under +2V5_CML at most): the pass device's source node on a 0.5 ohm
    shunt to ground, read by the pMCU's ADC (U407) and through 1 kohm / 1 nF by the heater loop's op-amp (U501, a
    slow linear loop). A 0.5 ohm node takes no measurable charge from a quiet rail 0.1 mm away.
  - FF_NTC_A_P/N, FF_NTC_B_P/N (21.4 mm at most): NTC dividers (100 k / 200 k) filtered by 10 nF differential and
    10 nF to ground, read ratiometrically by ADS112C04s (U416, U417) at 20 samples/s, whose sinc filter rejects
    anything a supply rail carries.
  - CML_SNS_A (5.6 mm): the +2V5_CML telemetry divider (16.9 k / 16.9 k, 100 nF, tau 0.85 ms) into U416 AIN2. It is
    monitoring only, not the regulator's sense line.
  - Net-(C122-Pad1) (1.4 mm under +5V_HEAT): the LMX2572 loop filter's series leg, R110 150 ohm into C122 100 nF to
    ground. At the loop's frequencies the node is C122's impedance (tens of ohms), and +5V_HEAT is a DC rail: the
    heaters run linear, with no PWM. This is the one item of the ten to keep watching. If the closed board puts more
    than 2 mm of any rail over this node, or puts a switching net over it, it comes back.
  - REF_MON_AC (0.6 mm under +3V3): the reference monitor's AC-coupled sum node (100 nF, 12 pF, 4.7 k).
  - **Pre-ruling:** on the closed board these ten pass with these facts, provided each net's length under a rail is
    within 1.5x of dry_zv93's, no rail over them switches, and no new net is added to the list. Anything else comes to
    the coordinator.
- **The campaign set points through the gate's timing model; a calibration rule for 9e** (the coordinator,
  2026-12-10, 21:50 by `date`; docs/THERMAL.md section 16, "The campaigns").
  - At every campaign row, calibrated at the warm end of its band: RC2.1 at most 1.73 ps, 9f at most 2.85, and 9e
    4.73 at the -20 C and -10 C rows. The gate is 4.6 ps.
  - **If 9e ships**, RC3 calibrates at least 32 C below the set point, which gives at most 4.44 ps on every row. This
    is a campaign rule, not a test bound. The loops' 30.6-60.0 C band, which doc_check checks, is unchanged.
    CAMPAIGN.md's RC3 column changes at the docs step, after a rerun on the closed board's copper.
  - A higher cold set point is not the fix: it reads 5.0-5.1 ps, and the low-supply window has no room for it.
  - This is one more point for 9f in the choice between the two lines.
- **TX1's in5_split crossings: a lane and In2-pour re-plan in g10, with no waiver** (the coordinator, 2026-12-10,
  22:04 by `date`; this replaces the trial a23_tx1, stopped at 21:58).
  - **The trial couldn't work.** TX1 is laid by gen/rc3_lanes.json, as fixed lane copper, so the router's split cost
    can't move it. Agent 23 found the same on 9f: the lane tables pin TX0, TX1, LOOP0 and P2C_CLK to In3 corridors
    under supply pours, 15 crossings on 8 nets on pb15's planned board. The finish's split step clears all of them
    except TX1's (dry2_zv93).
  - **Why no waiver:** In3 is 0.2028 mm under In2 and 0.40 mm over In4, so In2 is TX1's nearer reference, carrying
    about 2/3 of its return current. TX1 runs about 35 mm under +3V3 (x 51-79.5, y 13.25-29.5) and crosses onto the
    +2V5_CML stem (x 63-66, from the slot down), and RC2.1 has 0.
  - **The constraints:**
    - G1_JACK on F.Cu (x 50-74.6, y 34.8-37.1) and G1_N1 (x 45.4-49) make TX1 cross G1's band on an inner layer,
      inside its P29 window at x 62.95-64.85.
    - The bridges carry no In2 copper but that stem.
  - **The plan (Pod layout agent 23, in g10, portable to the zt line by a rework):**
    - TX1's In3 under GND only.
    - A GND channel through +3V3 on In2, with B.Cu jumpers joining its east part.
    - An In3 -> In2 via pair before the slot; In2 across lane 1's bridge and G1's window; then F.Cu.
    - The CML stem moved east, with its feed re-landed.
    - Checks: dc.py on +3V3 and +2V5_CML, lane_match, the bridges' copper (thermal), and in5_split 0 on the plan's
      own board.
  - DRONECHIRP_SPLIT_COST stays in the router, off by default. On 9f it costs P2C_CLK 3 more via pairs and 17.5 mm.
- **fast_return's items outside the EM boxes: the 125 MHz reference nets pass at up to 2.0 mm (the coordinator,
  2026-12-10, 22:50 by `date`, from the rehearsal dry3_zv93: 38 items, 17 outside the boxes).**
  - The rule's 1.0 mm is set for the GHz nets. A via's return through the stack (about 1.6 mm of dielectric) adds
    about (mu0 h / pi) ln(s / r): 1.21 nH at 1.0 mm, 1.66 nH at 2.0 mm (r 0.15 mm). The 0.45 nH difference is 0.35 ohm at
    125 MHz and 1.8 ohm at its 5th harmonic (625 MHz), under 2 % reflection on 50 ohm.
  - **So these pass at up to 2.0 mm:** SQ_P/N, REF_OUT2P/N, Net-(U102-OSCinM) (125 MHz: the reference at OSCin and
    REF_MON's input to U105). The rehearsal has 6 such items, at 1.22-1.93 mm.
  - **Everything at 1 GHz and above keeps 1.0 mm:** the lanes (TX, RX, LOOP), the 3.75 GHz clocks, GNSS L1 and the
    injection nets (G0_*, G1_*, INJ*). Those items are fixed on the release board, or come to the coordinator one by
    one with a field-solver figure. On dry3 there are 11: G0_D, G0_MQ, G1_INJN/P, G1_MQ, G1_MQB x2, LOOP0_N/P, TX0_P,
    TX1_P.
  - The bar's "at most 30 in all" counts the items that fail after this ruling. The rehearsal stands at 32.
  - Checked on dry3: fix_vias' --nudge-planned moved nothing there. The planned ground vias near these items are
    pads' vias (with a GND track), which the nudge leaves alone, and the router's vias are walled by copper (the LEFT
    lines name it).
- **TX1's in5_split re-plan: the +41.4 ps is accepted (the coordinator, 2026-12-10, 22:53 by `date`, from agent 23's
  helper's v2, build/rc3/a23/gen_tx1/rc3_lanes.json).**
  - The shape: In3 under the centre column's GND, then east along the GND channel (y ~28.2), via pair In3->In2 at
    (62.10, 28.10). In2 across lane 1's bridge at x 63.2-63.6, then via pair to F at (63.60, 38.30). The CML stem moves
    to x 65.5-67.9.
  - On lane board s2: in5_split 7 on TX0/LOOP0 (the finish's split_fix clears those), TX1 0, P2C 0. The g1 baseline
    has 15. On g9.2 with 9e it lays the same.
  - The cost: TX1's centreline 74.4 mm; GTP TX1 +41.4 ps; TX0 takes about 7 mm of F trombone in its reserve.
  - **Conditions, on the lane board with the trombone laid:**
    - lane_match at every eps_eff corner at most 5.0 ps. F microstrip and In3/In2 stripline drift differently, so the
      corner spread is the figure, not the nominal.
    - The trombone stays in TX0's reserve, fenced, with no new in5_split crossing; pair_skew unchanged.
    - dc.py on the reworked +3V3 and +2V5_CML pours, with no IPC row; the CML feed re-landed. Bridge copper is no more
      than the old stem's worth (thermal gate P2f 2.81 ps, Ls 0.0165 dB on 9f).
    - detour_check 0.
  - **Order:** pb16 without TX1 first (it proves Q501's move), then g10.1 with TX1. The campaign runs on g10.1 if that
    is ready within about 2 h of pb16; otherwise on pb16, with TX1 ported by a rework. zt takes it the same way.
- **power_vias by dc.py's solved current (the coordinator, 2026-12-10, 22:58 by `date`, from dry3_zv93's 66 items).**
  - checks.py's current clause is a proxy: the rail's whole current shared among the via's neighbours within 1.5 mm.
    Its other clauses are current clauses too: a lone via "carries the current alone", LONE_GATED names "the highest
    currents", and TRUNK_VIA's size is for current.
  - dc.py solves the copper network and now writes every via's barrel current into its JSON (rails[].via_currents).
    tools/rc3/power_vias_dc.py judges each power_vias item by that figure, and gates.sh runs it as the gate
    power_vias_dc.
  - **An item passes whole when dc.py's current through its via is at most half its drill's limit and the via is
    OTHER_VIA (0.45/0.25) or larger.** The limit is 1.0 A a 0.30 mm drill, as checks.py. The 2x margin covers the
    case's assumptions (sink pads, the PTC's assumed resistance).
  - Items dc.py does not model keep their reasons. So do vias over half their limit, and any via under OTHER_VIA.
  - On dry3: 46 of 66 pass. The 7 "over 1.0 A" proxies all carry 0.000-0.048 A in dc.py's solution: the rail's current
    takes the paired vias beside them (+5V: 0.78 and 0.74 A through the via pair at board (33.85, 5.45) and (34.55, 5.45)).
  - **The 20 left are all heater nets** (HEAT1-4_I, the strings' link nets). dc.py's heater case is solved apart and
    gives no via figure, and each carries its string's whole current (0.50 A, string 1 0.75 A). They get second vias
    on the release board.
- **cavity on dry3: a marginal flag under Q501 (9e) (the coordinator, same time).**
  - In1-In2 has a mode at 11.298 GHz, near 3 x 3.75 GHz, centred at board (70.8, 50.7) and 29.8 mm2 in extent. INJ1_P's
    via at (70.5, 63.2) drives it at 0.33 against the 0.30 flag. dry_zv93's copper gives no flag.
  - The area is Q501's 9e site: its B drain pour keeps ground vias out. Re-stitching dry3 added 6 vias elsewhere and
    left the mode as it was (cav_test).
  - **On the zt release board:** ground vias in In1-In2 beside the pour's edge, between the mode and INJ1_P's via,
    then cavity again. On 9f Q501 has left the area.
- **TX1 v2 meets the four conditions (agent 23's helper, p1 on 9f; the coordinator's follow-up, 23:11 by `date`).**
  - lane_match after the retune: 0.2 ps, 0.2-4.4 ps over the corners. TX0's trombones are 6.30 and 5.79 mm deep,
    inside the reserve, and pair_skew is unchanged.
  - in5_split: TX1 0 and P2C 0. +2V5_CML 0.216 % and +3V3 1.376 %, both PASS, with no IPC rows. The CML feed lands in
    a pour finger. detour_check 0. Thermal: P2f 2.84 ps, Ls 0.0164 dB.
  - **Trombone depth is 6.3 mm** (DRONECHIRP_TROM_HMAX), made the line's default in its gen copy, and the finish's
    tune step uses the same value. At the 10 mm default TX0's trombone leaves the reserve.
  - **The bridge condition is met.** Its purpose was heat across the slot, and the thermal gate measures that.
    In2's stem copper fell; B rose by the router's 0.6 mm sense lines.
  - **9e:** zt_tx1_p9e is a planned build on gen_zt_tx1 with 9e, the zt line's check before a rework ports TX1.
- **pb16, g10's plan test on 9f (no TX1) (the coordinator, 2026-12-11, 00:45 by `date`, from agent 23's report).**
  - pb16 refuses nothing at any stage, and lays all 10 lanes with the rails whole. plan_ends has 0 near-miss joints,
    clk_clear 0 FAIL, detour 0, and in5_split 15, the same as pb15.
  - plan_gates against pb15: dc +3V3_PLL 1.466 % and no IPC row; thermal P2f 2.80 ps, Ls 0.0165 dB; heater_tj PASS;
    drain_pour 134.5 mm2. fast_return 56 -> 50, power_vias 204 -> 202. Cavity 3 -> 4 flags: the new one is In4-B at
    7.42 GHz by INJ1_N's via.
  - **Accepted:**
    - CLK_Q2's lane change, with its missing ground via put back in the plan. It is a 3.75 GHz clock, so 1.0 mm with
      no waiver (fast_return, 22:49). Only if the plan has no room does fix_vias add it in the finish.
    - REFCLK's middle pair moving 0.1 mm, as a lane-table fact.
    - HEAT1_I's Kelvin topology, under analog_ref's pre-ruling.
    - The campaign's counts judge the 104 free ends.
  - **The In4-B flag must be cleared at pb17 or in the finish.**
  - **Next:** t101 (TX1's 12 nets on g10.1), the fold, pb17, then a 3-4 seed campaign on g10.1.
- **9f: the +3V3_PLL trunk line is closed, and G1_INJP is pre-ruled (the coordinator, 2026-12-11, 02:39 by `date`, from
  agent 23's reports).**
  - Pinning pb16's +3V3_PLL trunk breaks +2V5_CML (pb18, pb19), and pinning +2V5_CML too refuses 4 rows (pb20). The
    line is g10.1, and the finish's pll step widens +3V3_PLL from 0.20 mm.
  - c17's g10.1 seeds came to 21/24, 17/20 and 16/18 (KiCad nets / links), all with G1_INJP in pieces. TX1 v2's In3
    run takes G1_INJP's old corridor, and the In4-B pocket via sat on its only escape. The pocket via is dropped:
    on c16 s1's full board In4-B has 0 flags.
  - **Pre-ruling:** TX1 v2 stays. If the trial (t103) can't route G1_INJP whole, it gets a short planned row that
    lives with TX1 v2, checked by detour_check and the GNSS keep-out. Only if none exists does it come back with the
    two costs side by side.
  - The In3-In4 mode at 3.67 GHz by INJ1_P's via sits on the 3.75 GHz fundamental, so it must clear in the finish (a
    stitch or a pinned GND via beside the via).
- **power_vias_dc judges heater vias by the heater solve too (the coordinator, 2026-12-11, 03:43 by `date`).**
  - dc.py's run_heaters solves each heater link pad to pad at its string's design current (cases_pod: string 1 at
    0.75 A, strings 2-4 at 0.50 A). It now records that solve's via currents, and power_vias_dc reads them.
  - The bound is unchanged: an item passes whole at no more than half its drill's limit.
  - On dry5, the heater items go from 16 to 5. The vias at 0 A are on the HEATn_I Kelvin lines to the ADC, which carry
    no current.
  - Left, each needing a second via or a 0.50 mm drill:
    - HEAT1_I at (60.40, 68.20), 0.75 A on 0.25 mm;
    - Net-(R509-Pad2) at (68.35, 44.00), 0.75 A;
    - Net-(R510-Pad2) at (58.23, 59.17) and (43.75, 51.80), 0.75 A;
    - Net-(R532-Pad2) at (38.50, 92.20), 0.50 A on 0.25 mm.
  - fix_vias found no spot for any of them: shield cans, a pad, and fast tracks on In3. They are 9e positions; 9f
    places string 1 elsewhere, and its finish gates now apply the same test.
- **The zt line's cavity flag is cleared by a finer stitch under 9e's Q501 (the coordinator, 2026-12-11, 03:55 by
  `date`).**
  - The flag was In1-In2 at 11.3 GHz, near 11.25 GHz, in a 25.8 mm2 patch of ground fill on both layers. The patch
    sits under Q501's B drain pour (board x 65-79, y 38-65), where through-vias can't land.
  - The finish's grid step (a ground via within 6 mm of every point) is half a wavelength at 11.25 GHz, so the patch
    can ring between its vias.
  - stitch_rc3.py's new "cavity" step, used only when DRONECHIRP_CAVITY_BOXES is set, puts a ground via within 2.5 mm
    of every point in the box. Its vias stay 0.5 mm off every other net's F/B zone, so the drain pour keeps its
    copper.
  - On dry5's board it added 11 vias. Cavity went to 0 flagged on all 11 pairs, and every other gate held: DRC 0
    violations, in2 PASS, thermal 4.17 ps, dc PASS.
  - finish.sh sets the box on 9e (63,36,81,66).
  - finish.sh's DRONECHIRP_TROM_HMAX is now 6.3 on both lines, because the zt line carries TX1 v2 too.
- **The finish checks its own cavities; a pre-ruling on modes only a 125 MHz via drives (the coordinator, 2026-12-11,
  05:52 by `date`; dry6b_zt2s1, the zt board with TX1 v2).**
  - **cav step** (tools/rc3/cavity_fix.sh, between split and clean): it runs cavity.py on the board, boxes each
    flagged mode in board mm, stitches the boxes, and measures again, for up to 2 rounds. On dry6b it took 2 flags to
    1: INJ0_N's In3-In4 mode at 11.305 GHz (11.9 mm2) was cleared by 2 vias.
  - **Left on dry6b:** an In2-In4 mode at 11.33 GHz, 2.2 mm2. It sits over a 0.8-1.0 mm +3V3_RF In3 track about 5 mm
    long by board (43.3, 93.3-98.3). Only SQ_P's via drives it (0.68), and that via already has a ground via 0.7 mm
    away. The GHz vias near it drive 0.0, and the box has no free via spot.
  - **Pre-ruling:** a flag on the closed board passes when all of these hold:
    - every via driving it over 0.1 is a 125 MHz net (SQ, REF_OUT2, OSCinM; fast_return's 2.0 mm list);
    - it has a ground via within 1.0 mm;
    - the patch is 5 mm2 or less.

    The reason: 11.25 GHz is the 90th harmonic of 125 MHz, about 57 dB under the fundamental at a 150 ps edge, while
    the mode is near 3 x 3.75 GHz. Any other flag comes to the coordinator.
  - **clean_drc:**
    - A dangling track with a same-net via or pad on its middle is cut back to that item rather than deleted.
    - A round whose deletions grow KiCad's unconnected count is undone, those items are kept, and the rounds go on.
    - On dry6's board: F9PA_3V3's stub cut back 8.56 mm, U505's silk clipped, 0 items left, unconnected 6 -> 6.
- **9f's +3V3_PLL feed: the bar stays at 1 %, and the trunk is tried once more with +2V5_CML's R496 rows pinned (the
  coordinator, 2026-12-11, 06:42 by `date`, from agent 23's geometry).**
  - Q501's 9f site puts its gate about 30 mm from its driver. Net-(Q501-G), the PLL feed and +3V3_RF's feed then
    compete for the centre and east corridors.
  - g10.1c's feed reaches 2.354 % after the pll step: its In2 0.2 run alone is 40.8 mV over 32.6 mm. g10.1h breaks
    +3V3_RF (1.331 %). zt meets the bar at 0.78-0.82 %.
  - **The arithmetic:** with the F stretch at 0.5 mm, a 0.6-0.8 mm In2 run would do (0.81-0.91 %), not a 2 mm pour.
    But +3V3 and ISNS_GNSS run 0.20 mm beside it on In2, so there is no room without a rails re-plan.
  - **Chosen:** a single trial of t109's 0.8 trunk, with +2V5_CML's R496 rows pinned at the plan point.
    - It passes on: 0 refused; rails whole; the trial nets whole; +3V3_PLL at or under 0.95 % after the pll step;
      +3V3_RF PASS; no new cavity flags.
    - The fallback is pb17's east feed with its B stretch planned at 0.5 mm.
    - g10.1h is rejected.
- **9f's +3V3_PLL feed is fixed by t112; g10.1d is the 9f plan (the coordinator, 2026-12-11, 07:18 by `date`).**
  - t109's 0.8 trunk was tried with +2V5_CML's five B 0.4 rows by R496 pinned at the plan point.
  - Results: 0 refused; rails whole in KiCad; G1_INJP, Q501-G, U301-R_N and INJ0_N whole.
  - **+3V3_PLL is 0.677 % after the pll step** (1.143 % planned). +3V3_RF is 0.736 %, +2V5_CML 0.117 %.
  - clk_clear 0 and detour 0; P2f 2.84 ps.
  - g10.1d (build/rc3/rc3_slow_g101d.json, ed757fca844d) is in test as pb23.
  - Pre-approved: a lay_slow key alias ("NET#stage"), only in the 9f gen copy and only additive.
  - t112's new In1-In3 3.872 GHz flag by INJ0_N goes to the finish's cav step. If it survives, it comes to the
    coordinator.
- **The owner (Prompt 86, 2026-12-11 07:28 by `date`): no deadline. Both lines (zt on 9e, and 9f) go on in parallel as long as
  each makes forward progress on a 3-day time scale.**
  - The coordinator's reading: forward progress means closure (KiCad nets in pieces) or release gates measurably
    better than they were 3 days before, on that line's best board.
  - A line that is flat over 3 days is reported to the owner, not stopped by the coordinator.
  - **The coordinator's own call on zt:** the plan is frozen. No more gen or plan changes on the zt line; what is
    left goes into the finish, which doesn't disturb closure. After a24_zt4s1 / zt4s2, each link left is closed by a
    targeted single-net route, not another 15-net rip-up.
- **On-board GNSS splitter and switchable antenna bias: recorded as a potential extension, not a requirement (the
  owner, Prompt 90, 2026-12-11 09:26 by `date`).**
  - It is in docs/EXTENSIONS.md section 1: one more SMA per lane (antenna and ZED-F9P), a passive F9P path with DC
    pass for the F9P's antenna bias, and an optional switchable pod bias, default off.
  - Its open check is L2/L5 isolation from the transmitter's 300-1500 MHz band.
  - RC3 is unchanged.
- **On-board GNSS splitter adopted for RC3, splitter and DC pass only, as a change to the closing board (2026-12-11 09:43
  by `date`).**
  - **The owner's rule (Prompt 91):** build in a splitter per lane, with two new SMAs, unless a strong isolation
    argument protects the ZED-F9P's RTK or the pod's timing. Otherwise accept the external splitters.
  - **The coordinator's finding:** no strong argument. The splitter's antenna node is the jack node the strip's EM
    models already cover. The F9P's L2-group need is 65-67 dB with today's band C and D patterns. The models give
    70.9 dB (lane 0, RC2) and 77.6 dB (lane 1, RC2.1) at L5, about 0.16 and 0.03 dB of C/N0. At L1 they give 69-76 dB
    against 59. The airborne path, unchanged by the splitter's place, costs 10-14 dB at typical isolation. Details are
    in docs/EXTENSIONS.md section 1.
  - **The pod's timing:** unaffected by isolation (its chain reads the same node). It is slightly better for one cable
    and splitter fewer outside the heated zone.
  - **How:**
    - netlist revision 10, with a splitter, DC blocks and a DC pass per lane;
    - a new edge SMA per lane beside J701 / J801, where U508 / U505 (TMP117) move about 4-5 mm, with the thermal gate
      re-run;
    - the strip's EM extended with the F9P branch, the L2 group and the 1250 MHz reference harmonic.
  - **When:** applied as a change to whichever line's board closes. The closure runs now in flight continue.
  - **Not included:** the switchable pod bias stays a potential extension, because it needs S17, the last S line.
  - **The ECP5:** it shares this front end and takes the change at its next netlist revision.
- **Passive diode-OR antenna bias adopted with the GNSS splitter; jack labels by side (the owner, Prompt 92, 2026-12-11
  10:00 by `date`).**
  - **Per lane:** a dual common-cathode Schottky. One anode takes the u-blox's bias from the UBLOX jack through an RF
    choke; the other takes the pod's +3V3 through a resettable PTC fuse. The cathode goes through an RF choke to the
    antenna node. There is no switch and no FPGA line.
  - **What the diodes do:**
    - a u-blox at 3.3 V shares with the pod, and one at 5 V wins;
    - the pod alone gives about 3.0 V;
    - no DC from the pod reaches the UBLOX jack;
    - nothing back-feeds the pod, including an external bias tee up to 5 V on ANT.
  - **Why +3V3 and not +5V** (the coordinator's call): an antenna never sees more than 3.3 V, and the u-blox keeps
    priority as the owner described. An antenna that needs more than about 3 V still needs the u-blox or an external
    bias tee.
  - **Labels:** the left lane (lane 0, with OUT A) is side A, the right side B. The jacks are `ANT A` / `UBLOX A` and
    `ANT B` / `UBLOX B`, and J702 / J802 become `SAMP A TP` / `SAMP B TP`. The Qwiic J901 "F9P A" pairs with UBLOX A.
  - **Who:** pod agent 24 designs and verifies it. That covers the circuit simulation, netlist revision 10, the
    placement dry run, and the EM with the F9P branch at L1, the L2 group and L5, plus the 1250 MHz reference harmonic.
  - **Runs in flight:** none stopped. The closure runs touch nets away from the GNSS strip, so they carry over to the
    change. The machine's heavy CPU user is the GPSDO session's roof.py, which isn't ours.
- **The UBLOX path carries the whole GNSS band, 1160-1615 MHz (the owner, Prompt 93, 2026-12-11).**
  - It covers L5/E5a/B2a, E5b/B2I/G3, L2/G2, E6/B3, the L-band correction services and L1/E1/B1/G1, so a future
    tri-band or all-band receiver works, not just the ZED-F9P's bands.
  - The splitter, chokes, DC blocks and ESD are specified and verified over the whole range, with nothing
    band-limiting in that branch.
  - The F9P branch's EM isolation is swept continuously across it: at least 67 dB outside L1, at least 59 dB at L1.
    E6/B3 is reported separately, because it sits in the transmitter's band C and D pass band.
- **GNSS splitter and bias: rulings on agent 24's interim (2026-12-11 10:38 by `date`).**
  - **Splitter:** a two-section lumped Wilkinson in 0402 per lane, checked over 1160-1615 MHz with Murata's models and
    the SAW as the pod port (sim/gnss_splitter.py). Results:
    - UBLOX loss at most 3.66 dB, pod loss 3.66 dB at L1;
    - isolation at least 27.7 dB;
    - return loss: UBLOX at least 20.7 dB, the pod port at least 31.8 dB, ANT 21.1 dB in L1;
    - 200 tolerance draws, worst margin 0.25 dB;
    - system NF 2.517 to 2.513 dB, and the sampler level +0.8 dB.
    The catalogue parts (GP2S+, GP2S1+, NP2G+) and a one-section Wilkinson fail the 4 dB bar.
  - **Ruling 1:** ANT's 6 dB return loss outside L1 is inherent, because the SAW reflects, the same as with today's
    external splitter. It is judged in L1 and with a 50 ohm pod port. No pad. The ripple it puts on the UBLOX path in
    L2/L5/E6 is to be quantified, with an absorptive termination ahead of the SAW evaluated if it exceeds 0.5 dB or
    0.3 ns peak to peak.
  - **Ruling 2:** a resettable fuse alone fails. A short draws 0.4-1.5 A for up to about 1 s, beyond the BAT54's surge
    rating and the choke's 440 mA, and on top of the +3V3 pin's 1.45 A. A TPS2553 replaces it: EN tied to IN, a
    110-150 mA limit, no control line.
    - The antenna gets 2.93 V typical at 20 mA, and 2.53 V worst case (rail -5 %, maximum Vf, 65 C); a lower-Vf dual
      Schottky is being tried.
    - The +3V3 pin is at 1.55 / 1.6 A with two 50 mA antennas at full heat. That is accepted.
  - **Ruling 3:** a higher-working-voltage ESD part at all four GNSS jacks (today's is exactly 5.0 V), chosen by clamp
    voltage against the SAW's, the LNA's and the bias parts' ratings, leakage at 65 C, and an IEC 61000-4-2 level at
    least today's.
- **GNSS splitter and bias: agent 24's calls in netlist revision 10 (2026-12-11 11:09 by `date`; drafts, for the
  coordinator to confirm).** build/rc3/frozen_hw_rc3_10 (0 ERC items, 62 parts added, C701 / C801 moved to the
  splitter's pod port; RC2.1's netlist unchanged, tools/sch_gates.sh IDENTICAL).
  - **Splitter values:** R2 270 ohm, not 300: both hold, 270 has more margin. Cc 1.6 pF, not 1.7, after the ESD part
    changed to the ESD103 (0.13 pF): UBLOX loss 3.68 dB at most, pod 3.66 dB in L1, isolation 27.4 dB, return loss
    UBLOX 19.8, pod port 31.4, ANT 21.4 dB in L1 (26.1 dB over the band with a 50 ohm pod port); 200 tolerance draws,
    worst margin 0.23 dB. At the SAW's data-sheet VSWR 1.8 the UBLOX loss is 4.03 dB (0.03 dB over).
  - **Two single diodes instead of the dual** (ruling 2's lower-Vf search): the pod's side a PMEG4005AEA (SOD-323,
    C426867), the receiver's a BAT54 (SOT-23, C85084). A dual's shared package reaches 169-208 C when both sources
    feed a shorted antenna; a PMEG on the receiver's side would leak enough at 65 C to lift an open UBLOX jack through
    the 10 k bleed. The antenna gets 3.05 V typical, 2.81 V worst at 30 mA and 65 C (2.73 V worst at -20 C), against
    the BAT54C's 2.89 / 2.62 V. The receiver alone (pod unpowered) now gives its antenna 0.3-0.4 V less than today's
    external splitter (1.76 V at 30 mA from a SparkFun board's 3.2 V behind 35 ohm, 2.15 V today): flagged, not fixed.
  - **Bias feed:** 1 ohm in series with the ferrite (the 10 uF and the bead peak 9.8 dB at 62 kHz without it); 10 uF +
    100 nF at the diode; FAULT pulled up by 100 k to a test pad. 51 dB or more from 1 to 100 MHz.
  - **ESD:** ESD103-B1-02EL E6327 (C535146) at all four GNSS jacks: 15 V working, 21 V trigger, 0.09 pF, under 0.1 nA,
    +-10 kV contact (PESD0402V05: 5.0 V, a 450 V polymer trigger, +-8 kV). A custom TSLP-2-20 footprint (Infineon's
    land), RC3 only (gen/footprints.py use_rc3). 267 in stock, about 66 boards: buy ahead if more are wanted
    (ESD103-B1-02EL-TP, C54561860, 1,957 in stock, is a second source whose data sheet is not yet checked).
  - **Ripple (ruling 1's addition):** the UBLOX path with a 50 ohm receiver and an LNA of 10 dB return loss has 1.1-1.6
    dB and 0.8-1.2 ns p-p in L5/L2/E6 at 0.5 m of cable (1.7-2.0 dB, 2.1-2.5 ns at 1.0 m), carrier bias up to 5.5 mm,
    0.3-0.9 mm over 30 C: over the 0.5 dB / 0.3 ns bars, and the same as today's external splitter (1.2-1.6 dB,
    1.1-1.5 ns). An absorptive pad ahead of the SAW meets the bars at 1.4 dB of L1 loss (system NF +0.007 dB) but needs
    9 tolerance-sensitive parts a lane: not added (build/gnss_ripple.json).
  - **An unused UBLOX jack takes a 50 ohm cap.** Open, it puts 2.0 dB and 1.4 ns p-p of ripple across L1 on the pod's
    lane (0.3 dB, 0.2 ns with it). HARNESS and BRINGUP say so.
  - **Firmware:** the heater cap does not count the measured +3V3 current. Group 1 (on +3V3) is capped at its design
    0.75 A (HEATER_GROUP_MAX_MA_K); the measured +3V3 only feeds POWER_IN_MW. The 1.55 A sum is a design figure
    (sim/budget.py), so nothing changes; both antennas shorted is 1.75 A, a fault state.
- **On-board ZED-F9Ps: kept for RC4 or a later revision, not RC3 (the owner, Prompt 96, 2026-12-11 11:51 by `date`).**
  It stays in docs/EXTENSIONS.md section 2. RC3 can host the near-field experiment: a SparkFun F9P lying on the pod with
  the transmitter running.
- **Deviation 2 fixed: two LM66100 ideal diodes with a priority gate, not the Schottkys (pod agent 24, on the
  coordinator's 11:40 note, 2026-12-11 12:09 by `date`; sim/gnss_bias.py IDEAL, build/gnss_bias.json).**
  - **Per lane:** the pod's BP (10 uF) -> LM66100 (U752 / U852, SC-70-6, C2869734, 40,780 in stock) -> 1.5 ohm ->
    the joint node; its CE on the node's side of the 1.5 ohm. The UBLOX choke's cold end -> a second LM66100 (U751 /
    U851) -> the node; its CE driven by a 2N7002DW pair (Q750 / Q850, C83571): at +5V through 10 k while BP is up,
    low when BP falls under 1-2 V. The node: 4.7 uF + 100 nF + 100 pF, then 39 nH to the antenna node. BP has a
    100 k bleed. The chokes are 39 nH 0603 (LQW18AN39NG80D, C2042966, 0.16 ohm), not 47 nH 0402 (0.648 ohm).
  - **Why the gate:** an LM66100 with CE on its VOUT blocks reverse current only once I x RON passes VOFF (0-80 mV; the
    data sheet's IRCB, 0.5-1 A). Against the receiver's 35 ohm that never happens, so the pod would feed a powered
    receiver (to about 13 mA) or back-power an unpowered one (about 90 mA). Comparing the two inputs instead (TI's
    ORing circuit) oscillates, because the receiver's soft feed sags 1 V under load. So the pod has priority: while
    its feed is up the receiver's diode is off and only its leakage (2.7 uA at 85 C) reaches the receiver.
  - **Numbers:** the pod alone 3.21 V typical, 3.04 V worst at 30 mA (2.98 V at 50 mA), was 2.81 V. The receiver
    alone (a SparkFun, 3.2 V behind 35 ohm) 5 / 10 / 15 / 21 / 25 mV below today's at 10 / 20 / 30 / 40 / 48 mA. At
    50 mA the SparkFun's own feed is 1.45 V, under the LM66100's 1.5 V minimum, and the body diode takes it (0.33 V
    worst): the one point of the coordinator's 10-50 mA criterion not met. No antenna runs at 1.45 V, today's
    included. The open UBLOX jack 15 mV at 65 C (27 mV at 85 C). A short: the body diode at 150 mA, 165 mW, Tj 97 C;
    the 10 uF's discharge 1.93 A peak (2.5 A rating). An 8 kV contact discharge moves the node by 0.36 V (0.46 V on a
    5 V tee, peak 5.46 V against 6 V). The gate: CE 4.62 V or more against a receiver's 3.465 V (1.08 V over VOFF);
    Q b's gate 4.63 V or more with the pod off. The pod's diode turns off by 49 mA of reverse current (a 5 V tee).
  - **What it does not cover:** with the pod off and a receiver powered on UBLOX, an external 5 V tee on ANT feeds
    that receiver about 51 mA through its 33 ohm, as through today's external splitter. With +5V lost and +3V3 up,
    the gate enables the receiver's diode with the pod still feeding: both share, and up to about 13 mA can flow into
    a powered receiver. The 48-50 mA corner could go to a 1.2 V ideal diode (MAX40203, C5668579, WLP; its data sheet
    did not load: docs/TO_FETCH.md).
  - **ESD second source:** none in JLC's stock meets 0.1 pF. C54561860 ("ESD103-B1-02EL-TP") is TECH PUBLIC's part
    at 0.5 pF by JLC's attributes. Infineon's ESD101-B1-02EL E6327 (C535143, the same TSLP-2-20 land) has none in
    stock, and its data sheet is to be checked (TO_FETCH). C535146's 267 cover about 66 boards: buy ahead.
  - **Splitter with the 39 nH 0603 chokes:** UBLOX loss 3.69 dB at most, pod 3.66 dB in L1, isolation 26.9 dB, return
    loss UBLOX 19.7, pod port 31.0, ANT 21.4 dB in L1; 200 draws, worst margin 0.21 dB; at VSWR 1.8 -0.02 dB (as
    before). E6: 3.43 dB, isolation 36.9 dB. Shunt loss 0.043 dB at most.
- **ESD103 stays the single source; an emergency alternate recorded, not fitted (the coordinator's ruling, 2026-12-11;
  pod agent 24's check at 12:13 by `date`).**
  - **BOM note (gen/parts.py, "ESD GNSS"):** reserve or buy ahead at JLCPCB; Digi-Key or Mouser consignment of the
    same part (ESD103-B1-02EL E6327, the same land) as the fallback.
  - **The alternate:** Infineon ESD105-B1-02EL E6327 (C535148, 371 in stock): the same TSLP-2-20 land, 5.5 V working,
    0.3 pF by JLC's attributes. Modelled at 0.30 pF + 0.3 nH, with Cc at 1.3 pF (GJM1555C1H1R3WB01D, C88880): margin
    0.19 dB, 120 tolerance draws worst 0.11 dB, at the SAW's VSWR 1.8 -0.05 dB (the ESD103's -0.02). UBLOX loss 3.81
    dB, isolation 25.0 dB, return loss UBLOX 18.0, pod port 27.3, ANT 22.9 dB in L1. At 0.34 pF with 1.3 pF it still
    holds (worst draw 0.14 dB). With Cc kept at 1.6 pF it fails at VSWR 1.8 (-0.83 dB at 0.25 pF): Cc must change
    with it.
  - **Not chosen as the alternate:** Leiditech's ESD101-B1-02EL (C5139332, 8,916 in stock, 0.22 pF) passes with Cc
    1.5 pF (worst draw 0.22 dB, VSWR 1.8 -0.03 dB). But it works at only 5 V (6 V breakdown), needs a DFN1006-2
    (0402) land, and its data sheet is unchecked. Nexperia PESD5V0F1BL (0.4 pF) and the 0.3 pF Prisemi and TECH
    PUBLIC parts were not modelled.

- **9f plan g10.1m accepted: a 0.5 mm In2 +2V5_CML row through the R496 trunk vias' neck (agent 23; the coordinator,
  2026-12-11 12:14 by `date`).**
  - **The failure:** on all 12 9f boards (c18, c19, z1, d1), a signal via (F9PA_SDA_C's at board (64.9, 26.9) on c19
    and d1) closes the 0.75 mm In2 column between VIO's via and P2C_CLK's vias. That cuts the feed's 8 mm² north piece
    off the pour, and join_pieces finds no join.
  - **The fix:** g10.1m = g10.1d + 4 rows: (64.95, 22.8)-(64.69, 26.56)-(64.76, 26.86)-(64.96, 27.06)-(66.19, 28.26),
    0.22 mm to other nets and 0.1 mm more from fast nets. File build/rc3/rc3_slow_g101m.json 7210704b8582, gen copy
    gen_g101m.
  - **Conditions:**
    - pb24 holds pb23's plan gates;
    - +2V5_CML's dc drop and the row's current are measured with the pour filled and with the column blocked (the row
      alone through the neck), widened if the blocked case fails;
    - every later 9f step carries GEN=gen_g101m.
  - **Progress:** d1 took c19 s4 from 11/12 to 7/10 (a23f_d1s191). d2 (a23f_d2s193 / 194) runs under g10.1m.
- **Revision 10 takes 9f's Q501 site on both lines (agent 24's call, accepted by the coordinator, 2026-12-11 12:22 by
  `date`).**
  - **On 9e,** UBLOX B's jack J803, just below J801 at board (74.65, 49.85), lands on Q501's tab and inside its B.Cu
    drain pour (x 71.3-79.3, y 45-61.8).
  - **No other site:** the right edge south of the pour is transmit channel B (J302, U301, T301, U306 and the filter
    rows, y about 58-100), the worst place for a GNSS jack.
  - **So:** revision 10 uses 9f's Q501 site (56.5, 59.1), with its pour and the R803 ground-via change. Applying
    revision 10 to a 9e board includes that move, which makes it costlier on 9e than on 9f.
  - **Lane 0** is the same on both lines: U508/C513 move, R543 shifts within its ±2 mm thermal tolerance, and Q504's
    drain pour is reshaped to at least 120 mm² (D3), checked with heater_tj and the thermal gate.

- **Revision 10, Phase 2: placement, planned copper, a value retune and the apply script (pod agent 24, 2026-12-11
  14:10 by `date`; the coordinator's Phase 2 rulings applied).**
  - **Placement (gen/rc3_split.py; tools/rc3/place_r10.py -> placement_rc3_10e.json and 10f.json, the same rows):**
    each UBLOX jack 12.7 mm below its ANT jack (J703 (5.4, 49.8), J803 (74.6, 49.8) board mm), the splitter between
    them. Moved within the rulings: U508 + C513 between J703's north legs (inside THERMAL 12's box); U505 + C510 its
    mirror (no stated tolerance: the thermal gate judges); R543 2.0 mm east, R544 1.5 mm east (both within +-2 mm);
    Q504's drain pour redrawn south of J703, 129.8 mm2 (D3's 120); Q501 and C836 at 9f's site on both lines.
    - **Corrected 20:19 by `date`: the UBLOX jacks go 14.0 mm below their ANT jacks, not 12.7.** checks.py's
      jack_spacing (14.0 mm along an edge) is the owner's own rule: CLAUDE_PCB, "SMA jacks are spaced for a torque
      wrench" (a 5/16 in wrench head needs 14 mm along an edge). The coordinator's earlier acceptance of 12.7 mm missed
      it. The new jacks move rather than J701/J801. The splitter is re-simulated on the moved copper and retuned only
      if a bound fails; Q504's pour, THERMAL 12's box and the launch keep-outs are checked again.
  - **The pod's output line (SP) runs north at x 10.2 (lane 1: 69.8), not 11.035.** On lane 1 that keeps P2C_CLK's
    In3 column at x 66 outside P29's inner band (3.0 + 0.145 + 0.15 + 0.35 mm). The east-west run then starts at
    x 10.7 / 69.3, on the router's 0.1 mm grid: P29's In2/In3 crossing channels (routes.gnss_keepouts, one cell every
    0.5 mm from a segment's start) exist only when the start lies on the grid. From x 69.25 there were none, and the
    In2/In3 band at y 31.5-38.1 was solid, so P2C_CLK was refused.
  - **Lane plans (gen/rc3_lanes.json; gen/lanes.py):** variant rows replace same-name lanes when their condition
    holds: "q501_9f" (agent 23's RX1, LOOP1 and REFCLK, planned round 9f's Q501) when Q501 stands at 9f's site; "r10"
    (P2C_CLK, its In3 close box beside TX1 ending at y 38.4, not 44.5) when J703 is in the netlist. The r10 row needs
    TX1 v2 (In2 to F.Cu at the via pair (63.6, 38.3)). Both lines' gen copies have it (gen_zt_tx1, gen_g101m). gen/
    itself still has TX1 v1, so a revision-10 build from gen/ refuses P2C_CLK. Lane trial: 10 lanes laid, P2C_CLK
    76.4 mm (d1s191 76.7, zt4s2 76.6).
  - **Splitter values retuned for the placed walk:** Cc 1.6 -> 1.5 pF (C76901), Cm 1.9 -> 1.6 pF (C88881, already
    on the BOM), Co 1.0 -> 0.7 pF (C397301), L2 7.5 -> 7.6 nH (LQW15AN7N6G80D, C2048575, 6,014 in stock); L1, R1 and
    R2 unchanged. The placed walk puts the ESD part and the bias choke 4.2 and 5.55 mm down the jack's line, not at
    the pin. With the first values that cost 0.26 dB: margin 0.05 dB, worst of 200 tolerance draws -0.12 dB, -0.88 dB
    at the SAW's VSWR 1.8. Retuned (a search over the stocked Murata steps): margin 0.18 dB, worst draw 0.04 dB, -0.02
    dB at VSWR 1.8 (as Phase 1). UBLOX loss 3.82 dB at most, pod 3.66 dB in L1, isolation 26.2 dB or more (30.4 in
    L1), return loss UBLOX 17.5, pod 25.3, antenna 20.8 dB in L1. The footprints are unchanged (all 0402), so the
    placement and the dry runs stand. frozen_hw_rc3_10 rebuilt (rebuild_rc3_10.sh): 0 ERC, net_check 170/170.
    Not taken: R2 300 ohm (worst draw -0.03 dB); 1.7 pF parts (the W grade has 111 in stock).
  - **The emergency ESD alternate, re-checked on the placed walk:** ESD105-B1-02EL at 0.30 pF still wants Cc at
    1.3 pF: margin 0.12 dB, worst of 120 draws 0.00 dB, VSWR 1.8 -0.03 dB. That is thinner than the 12:13 figures,
    but it is recorded only, not fitted.
  - **DC loads:** U750/U850 (TPS2553, the antenna bias) are +3V3 sinks of 50 mA each in sim/pi/cases_pod.py, listed
    "optional": dc.py, pdn.py, checks.py's rail_amps and pin_total skip them on a board without them (revision 9).
  - **Applying revision 10 to a closed board: tools/rc3/apply_r10.sh LINE NAME SRC SEED GEN=DIR [NETS].** LINE is 9e or
    9f. The script copies the line's gen to build/rc3/gen_r10/NAME and patches it (tools/rc3/r10_gen.py; on 9e that
    includes the Q501 move's code and the q501_9f lanes), then runs one rework step with RC3_NL=10. Default NETS:
    TX0_P,TX0_N,P2C_CLK_P,P2C_CLK_N, and on 9e also RX1, LOOP1 and REFCLK (10 nets). A lane whose plan changed must be
    named: rework runs with DRONECHIRP_REWORK_ONLY=1, so an unnamed pair keeps SRC's copper beside the new lane, and
    the pair router joins SRC's leftover pieces. The first dry runs (13:40, TX0 named alone) showed exactly that and
    were stopped.
- **9f: FF_NTC_B_P and FF_NTC_B_N planned as a pair (g10.2), coordinator, 2026-12-11 16:26 by `date`.**
  - FF_NTC_B_P has been in pieces on every 9f board since d1.
  - Agent 23's four-layer A* search on pb24's planned copper found no path out of TH301's pocket. It tried TH301 as placed, with its pads swapped, and turned 90° either way, each at 0.20 and 0.17 mm clearance.
  - The only way out is N's own one-track corridor south of TH301. With N's copper removed, P routes in 27.3 mm with 2 vias.
  - So P and N are planned as a pair through that corridor. This also shrinks the NTC sense loop.
  - Conditions: both nets whole; N soft when ripped (its rows come from a router trial); sense-class clearance to U301's lines and the +2V5_CML vias, which stay; pb25 holds pb24's gates; the diff goes to the coordinator before pb25.
  - The source is e1s202 if it closes both nets, otherwise a P+N trial.
  - **Amended 19:40 by `date`: the gap to the +2V5_CML vias by TH301 is the board's rule clearance (netclass 0.15 mm,
    DRC clean), not the sense-class 0.55 mm.** (Corrected at 19:41: the first text said 0.20 mm; agent 23 pointed out the
    netclass is 0.15 mm and the router lays copper at 0.16 mm.) With every planned row kept, TH301's pocket has one exit for two tracks: the south-west gap
    between U301-R's via (64.59, 63.55) and U301.12's new feed via (65.6, 64.7), 1.08 mm edge to edge. At 0.55 mm from
    the feed via it takes one track (pn5/pn6: the net routed first passes, the second is walled in). The north-east via
    spot can't keep 0.55 mm from INJ1_P.
    - Why: +2V5_CML is a decoupled DC rail, and the NTC nets are DC readings behind the ADC's filter, so the rule gap
      to those vias couples nothing that matters. The 0.55 mm gap stays for all fast copper (U301's lines, INJ1_P,
      LOOP1_N, P2C_CLK and the rest), where it protects the fast lines' impedance and keeps GHz off the sense nets.
    - Accepted from pn7 or pn8 when: both NTC nets are whole; check_pair shows 0.55 mm or more to every fast net and the
      board's rule clearance to everything else (DRC clean); the pair keeps off R395's Kelvin tap copper; and kelvin still
      PASSes after the finish's kelvin step.
    - Not taken: moving the feed via to (65.5, 65.3), which leaves 0.195 mm to C398.1, under the rule; and re-routing
      U301-R's B rows, which stay hard.
  - **g10.2 approved 20:16 by `date`:** build/rc3/rc3_slow_g102.json (43daa8f01455; 103 nets, 3057 items) in
    build/rc3/a23/gen_g102. The pair comes from trial pn10: P leaves TH301 south-west past the feed via; N leaves
    north-east through a via at (68.92, 61.45), 0.571 mm from INJ1_P. check_pair finds nothing under 0.55 mm to a fast
    net or under 0.15 mm to anything else; the nearest the pair comes to R395's tap is 0.328 mm.
    - The sense loop is 70.8 mm2 from TH301 to C447, with HEAT1_I inside it in plan. It is accepted: the heaters are
      linear pass devices whose PWM set points are RC-filtered, so their current is near DC, and the NTC reading is
      low-bandwidth. A second net routed beside the first (pn11/pn12) gave the same copper.
    - Next: pb25 (plan test; pb24's gates, the four U301-end conditions, check_pair), then the 9f finish rehearsal
      with FIX_PLAN = pb25's rails board (kelvin PASS after the kelvin step). P and N are soft in any later rip.
  - **g10.2b replaces g10.2, with R395 0.10 mm east on 9f (coordinator, 2026-12-12 00:51 by `date`).**
    - Why g10.2 failed: pn10's pair was routed on d3s195's copper, not on the plan's, so pb25 refused 21 rows. Rows
      meant for the plan come from a trial on the plan.
    - The plan trials pt1 to pt13 showed the pair's only sane route (pt2: N's north-east escape, then east and south)
      takes both feeds of +3V3_RF's island at U812.6/C835.1. With the rails done and a 30 M budget, pt13 found the
      island walled in by the pair itself, so it couldn't be re-fed.
    - Both nets leaving south-west needs two tracks between U301's EP via (66.83, 63.24) and R395.1. The trials:
      - R395 unmoved (pt20, pt21): the second net is walled in.
      - R395 0.10 mm east, P then N (pt14): both whole.
    - Kept: U301's EP keeps its 4 vias (ep_vias is a release gate). The Kelvin via (68.1, 64.3) stays on U301.12's
      pin, the via's anchor. It sits inside R395.1 at every shift and is better centred at 0.10 than before.
    - Placement: tools/rc3/placement_rc3_9f.json a1975d20ef68 to fa51c308fba9 (only R395, (68.53, 64.056) to (68.63,
      64.056) B). tools/rc3/moves_9f.json 0f189967c618 to 842f53c8729b. Plan build/rc3/rc3_slow_g102b.json
      df2ed9cacf6c (103 nets, 3055 items), from pt14.
    - pt14:
      - 0 refused at the plan point; rails whole; check_pair 0.
      - P 34.3 mm with 5 vias, N 31.6 mm with 4 vias. N is 0.262 mm from R395.1.
      - Sense loop to C447: 12.8 mm2 (g10.2: 70.8).
      - Only +3V3_RF's U812 feed changes against pb24: 12 items in place of 18. The other rails' rows_vs_net are 0.
    - Accepted when pb26 passes: 0 refused, rails whole, +3V3_RF at most 0.80 %, +3V3_PLL at most 1 %, pb24's gates no
      worse (pdn allowing U410), the four U301-end conditions, check_pair 0. Kelvin PASS is checked in the 9f finish
      rehearsal.
    - **Accepted 01:40 by `date`, as g10.2b1** (bf912ff13ed7). It is g10.2b plus a 0.22 mm stub carrying P's In2 row to its
      via's centre at (50.5, 81.2): the router stops a track 0.2236 mm from a via's centre, inside the ring, but KiCad
      joins only to about 0.200 mm. Full builds mend such ends in tidy.snap_to_vias; the plan-test rails board is saved
      before that step.
      - pb26: 0 refused; rails whole; check_pair 0; loop 12.8 mm2. PLL test: +3V3_RF 0.769 % (worst U203), +3V3_PLL
        0.690 %, +2V5_CML 0.116 %.
      - Gates against pb24: pdn 16/50 (same); cavity 4 (5); checks 10 FAIL (same rules); tp_ground 1 (2); power_vias
        200 (194; the new pair and feed vias, before grow); DRC unconnected 198 (same).
    - **C836 0.15 mm east on 9f (03:13 by `date`):** its B courtyard overlapped J802's by 0.10 mm, one DRC item on pb24 and f3.
      Now at (51.10, 60.78, 90, B). placement_rc3_9f.json ea4096470fe3, moves_9f.json e7489f088cd1. Checks: place_holes 0
      failures; KiCad courtyards 0 overlaps on a plan-only build (0.050 mm to J802); C836.1 to R815.1 2.31 mm centre to
      centre (2.22 at the old spot, 2.41 on 9e). gen/rc3_split.Q501_9F follows when revision 10's placements are rebuilt.
    - **g10.3b accepted, and +3V3_RF's 0.80 % guard moves to the finished board (03:18 by `date`).** g10.3b
      (889507b98380) is g10.2b1 plus DET_CLK's first 34 rows: zt's gen_zt_tx4 rows, identical in dc2. dc1 showed U107.10
      sealed on 9f's plan + rails, as zt's ztd1 did.
      - pb28: 2822 planned items, 0 refused, rails whole. PLL test: +3V3_RF 0.826 % at U107 (pb26 0.747 % there), +3V3_PLL
        0.693 %.
      - The cause: the rows push +3V3_RF's feed west of U107 (+7.4 mm of 0.40 B.Cu). Most of the drop is the 0.40 east
        trunk down x 70.
      - The release limit is dc.py's 1 % copper, and the finish lowers the plan test's figure (f3: 0.769 % to 0.628 %).
        So +3V3_RF ≤ 0.80 % now applies to every finish rehearsal and the release board. The plan test's figure is
        reported and gates only above 0.90 %.
      - A +3V3_RF widen in the finish's pll step is being measured on pb28 (bar ≤ 0.75 %, no new unconnected or clearance
        items).
    - Reading rule: a net in pieces on a plan test's rails board doesn't count against the plan if
      build/rc3/a23/row_ends.py puts the piece on a RING or NEAR row end.
    - kelvin_fix now skips a plan item that would land within 0.15 mm of another net's copper, and prints it. In f2 on
      d3s195, pb26's dangling (69.1, 64.8) via met +3V3_RF's via at (69.3, 64.9), and the guard dropped the whole
      repair. On zt's dry8 board the new version gives the old result: 8 added, 0 skipped.
- **A cut-off decoupling ground pad is a release blocker (2026-12-11 16:26).** C280 pad 2's GND piece is still apart after the finish rehearsal's islands step. If no spot beside the pad is found, a GND via goes in the pad (via-in-pad is allowed on this board).
- **Revision 10, Phase 2: the bias block's layout and its planned copper (pod agent 24, 2026-12-11 17:05 by `date`;
  the coordinator's rulings of 15:10, 15:41 and 16:40 applied).**
  - **The DC parts are laid out by a trial, not by hand.** The first dry runs (e2, f2) walled the bias nets in on the
    first pass (BK, BP, BU, FLT of both lanes). The parts were rearranged with a small grid maze router
    (tools/r10_bias/route.py, spec.py, check.py) on the planned board's own copper. Lane 0: U751, Q750, R757, R758
    and C762 on B.Cu between the jacks; C756 on F.Cu by C757; U508 (4.8, 45.0) and C513 (6.6, 45.1) inside THERMAL
    12's box; the limiter, U752 and R756 on F.Cu over Q504's pour. Lane 1 has its own rows (gen/rc3_split.LANE1_ROWS):
    a mirrored SC-70-6 loses its pin order, so lane 0's rows do not mirror. U505 (78.25, 42.0) and C510 (77.9, 43.75)
    stay inside THERMAL 12's box (the +-1.0 mm allowance is unused). Nothing touches J703's or J803's launch keep-out.
  - **The DC nets go in as planned copper (gen/rc3_split_bias.json, laid by rc3_split.copper).** Each lane's skeleton
    for BK, BU, BP, FLT, CE, QG, +5V and the parts' ground vias was routed on a plan-only build (STOP_AFTER_PLAN,
    no skeleton). That build's pads count as bounding boxes, and its ground vias and rails count as hard, just as in
    the plan's own clash check. A skeleton is laid only when every key pad is where it was when the skeleton was
    routed; otherwise the log says "NOT LAID" and the router routes the nets. The 9e and 9f plans are the same in
    both lanes' regions, so one table serves both lines. The plan-only check gave 0 refused; the first try (routed
    on a trial board, with round pads and soft ground vias) had 21 refused.
  - **Q504's drain pour (D3, judged on the FILLED area):** 123.9 mm2 drawn, without the strip at x 13-14.7 that
    reached R545. A tongue round drain pin 2 (8.0 mm2, rc3_supply.POURS_R10_EXTRA) sits outside POURS, so the drain
    guard's box stays clear of SRC's +5V column. Filled on the planned board, with the skeleton and the C280 row:
    126.1 mm2 (checks.py drain_pour). The routed boards' figures are in the dry runs' entry.
  - **C280/C281 (agreed with agent 23, 16:50):** a 0.25 mm GND row on B.Cu from C280.2 to C281.2, sharing the
    existing ground via at (12.17, 58.26). That via is GND_ISLAND_VIAS' via for R202.2 and C281.2. No new via and no
    new pour hole. The via is 0.9 mm from R201.1 (the CML pull-ups' +2V5_CML end) and 5.5 mm from U201's pad.
    rc3_split lays the row only when the line copy's GND_ISLAND_TRACKS lacks it; g10.2 carries it. decap_plan's
    dangling C280 stub is dropped in revision 10's copies (r10_gen), as the coordinator ruled for both lines.
  - **TX0's reserve moves east in revision 10 only:** [15.9, 44.0, 19.6, 57.2], the "r10" TX0 row in rc3_lanes.json,
    and only when the netlist has J703. The lane lays at 61.6 mm. gen/rework.py's revision-10 rules (when the netlist
    has J703) apply: (a) SRC copper inside a new or moved jack's launch boxes is left out; (b) SRC copper inside a
    re-routed lane's reserve is left out (the reserve layer's tracks and every via). The router and the stitch step
    then join and refill.
  - **The line copies' slow rows are cut where revision 10 needs the room:** the launch boxes, Q504's pour (B.Cu)
    and the bias room (the skeleton's items and the new or moved parts' courtyards). This uses tools/rc3/r10_gen.py
    with cut_box.py --keep GND, and applies only to revision-10 builds.
  - **Process slip, fixed in about 2.5 minutes:** tools/rc3/r10_bias (a directory) broke launch.sh's md5 step
    (`md5sum tools/rc3/*` exits 1 on a directory) from 16:55:20 to 16:57:48. The directory moved to tools/r10_bias.
    No other agent's launch fell in that window.
- **Revision 10, Phase 2: the f5 / e5 dry runs and the UBLOX jacks at 14.0 mm (pod agent 24, 2026-12-11 21:10 by
  `date`; the coordinator's rulings of 17:1x and on f5 applied).**
  - **Dry-run cost (nets in pieces at the end, KiCad's DRC):** f5 (9f, SRC a23f_d1s191) 14 against SRC's 7; e5 (9e,
    SRC a24_zt4s2) 17 against SRC's 5. No bias net in pieces on either. f6 / e6 report the same figure (e6 on
    a24_zt8a's board, SRC 3).
  - **KEEP_RAILS, compared at import (the coordinator's ruling):** f3 (auto) 68 nets touched, 46 in pieces; f2 (rip)
    72 and 50. apply_r10.sh keeps the rip as its default: a kept rail drops planned items SRC lacks beyond 1.5 mm of a
    moved pad, and on revision 10 that is the skeleton's +5V via at lane 0 (10.3, 46.55). KEEP_RAILS=auto is a VAR=
    option.
  - **J703 / J803 at y 51.1, 14.0 mm below J701 / J801 (the owner's torque-wrench rule; the new jacks move, the old
    stay).** It fits on both lanes. rc3_split.PIN_UB, J703 and D702 move 1.3 mm south; r10_gen and tools/r10_bias read
    the jack rows from rc3_split. The limiter rows are laid again, clear of the moved legs and launch boxes:
    - Lane 0: the row starts lower. C759 sits at U750's IN pin, west of the leg (1.54 mm, pin to pad). TP750 is
      south, with its new ground pad TP751 beside it.
    - Lane 1: J302's courtyard closes the south. U850 sits at y 56.4, 0.15 mm under the launch box. C859 is at
      (77.7, 58.7), 1.49 mm from IN. R854 moves to B.Cu under U850, between FLT's via and +3V3's; those vias stand in
      U850's pads (via-in-pad, allowed). TP850 and TP851 sit by J302.
    - Skeletons were re-routed on a24s_plan_g's own copper: 0 failures, 0 check problems. Plan-only builds with the
      table: 9f and 9e, 0 refused.
    - On 9f's filled plan: jack_spacing PASS at 14.0; decoupling PASS; tp_ground PASS for both FLT pads (1.5 and
      2.2 mm to their ground pads).
  - **Q504's pour, redrawn for the moved legs:**
    - The new outline follows arcs of 0.3 mm round the legs from y 53.6, runs the east part down to y 61.0 round
      C280/C281, and goes west to x 1.3.
    - Drawn: 126.8 mm2 plus the 8.0 mm2 tongue. Filled on 9f's planned board: 125.7 mm2 (checks.py drain_pour,
      D3 120). The rectangles alone gave 124.1. The routed f5 lost 3.2 against its plan.
  - **Fence vias on the UBLOX lines (fix 3), planned in rc3_split.UB_FENCE:** lane 0 has 4 and lane 1 has 5, 0.6-1.0 mm
    off the line's centre. They sit outside the launch boxes, clear of the skeleton, R543's drain pad and the bias's
    In2 rows. f5 had G0_UB 0.22 and G1_UB 0.00 vias a mm.
  - **TX0's reserve, ground vias:**
    - The top band has room for one via only, SRC's own spot at (16.5, 46.0). R546's pad on B.Cu (x 15.8-19.2,
      y 44.35-45.6), three In3 rows (TX_EN_3V3, SNS_CML and Net-(D402-K) at x 17.1-18.4) and THERM_N on B.Cu at y 46.5
      fill the rest.
    - Four more are planned just outside the reserve's north-east corner, inside the counted box (x 14.5-21,
      y 43-58.5), at spots free on the plan and on SRC: (19.75, 43.2), (19.7, 44.05), (20.5, 43.65) and (20.85, 45.2).
    - The count for f6 is reported against SRC's 17 (f5: 10).
    - (21:59) Ten of SRC's 17 stand inside the reserve, where TX0's meander now runs. Four more ground vias are
      planned outside it, free on f5's board: (14.52, 45.3), (14.52, 47.4), (14.52, 48.85) beside TX0's F.Cu run, and
      (20.5, 54.2). f7 / e7 carry them; e5's stitch had already put its own vias on the first three.
    - TX0's layer change at y 31.2: the finished f5 and SRC boards are the same there. TX0_N's one ground via within
      1 mm, (16.37, 30.53), misses the F.Cu and B.Cu fills on both boards. The stitch step's own free-spot test finds no
      spot 0.6-1.0 mm from either via on f5. The extra "still" in f5's stitch log ("joined no fill") reflects the board
      as it stood when the stitch step ran.
  - **Heater string 4, R544-Pad2 (the coordinator: vias accepted on numbers):** dc.py on f5 gives 0.5 A on a 0.6 mm
    B.Cu track with no vias: a 1.03 C rise and a 3.89 mV drop. SRC d1s191 gives 0.4 mm on In3: a 3.78 C rise and
    16.49 mV. power_vias_dc is compared item by item with SRC's on f6.
  - **The splitter on the moved copper (sim/gnss_splitter.py):**
    - UBLOX run: block_to_jack 8.98 -> 10.28 mm; choke to ESD 2.785 -> 4.085 mm.
    - Margin 0.18 -> 0.16 dB; worst of 200 draws 0.04 -> 0.02.
    - Loss: UBLOX 3.82 -> 3.84 dB; pod 3.66.
    - Isolation 26.24 -> 26.25 dB.
    - Return loss: UBLOX 17.53 -> 17.31; pod 25.29; ANT at L1 20.79 -> 21.01.
    - No bound fails, so no retune.
  - **f5 against SRC item by item (21:15-21:40), with fixes carried by f7 / e7 (f6 / e6 run on for information):**
    - Q504's tongue met heater string 4's row out of Q504.3 (HEAT4_I, SRC's and the slow table's). The router went
      round it on three 0.45 mm vias, which power_vias_dc counted as three new items. Fix: the tongue's south-west
      corner is cut 0.65 mm off the row, and its cut boxes stay clear of the row. The row now stays on both lines.
    - Net-(R545-Pad2)'s two SRC vias stand in TX0's revision-10 reserve, and rework rule (b) drops them. The router's
      pair landed 1.7 mm apart, so power_vias also called them "lone". Fix: the hop is planned in rc3_split.R545_HOP:
      0.60/0.30 vias 1.4 mm apart at the reserve's east edge, In3 between them. It passes power_vias on the plan
      (SRC's own pair fails it for size).
    - label_check now reads gen/silk.py's R10_LABELS on a board with J703. f5's 8 label failures were all this.
    - KiCad's courtyard test on the plan, and the parts re-laid:
      - Lane 0: TP750 and TP751 sit side by side below R754 and R759; C756 moves 0.15 mm west, off L754.
      - Lane 1: C859 is turned 90 east of U850, its pads facing U850.1 and U850.2 on F.Cu (1.61 mm), clear of
        J302's courtyard.
      - Lane 1: TP850 and TP851 sit on B.Cu under U850. F.Cu between U301, R303, R859 and J302 holds one 2.1 mm
        test-pad courtyard, not two.
      - The skeletons were re-routed (0 failures). Plans with the table: 0 refused on both lines.
      - 9f's filled plan: drain_pour 125.1 mm2, jack_spacing PASS, decoupling PASS, tp_ground PASS for both FLT pads,
        and no courtyard overlap in the bias areas.
    - Explained, not fixed:
      - (Fixed after all, at the coordinator's request, 21:47.) shunt_gnd: the 14 new RF shunts' ground vias now sit
        0.28 mm from their pad's edge (D70x, C75x and their lane-1 kin), under SHUNT_REACH 0.3. Only the ground stubs
        get shorter; no RF copper moves. Measured on both lines' plans; the skeletons were re-routed round the moved
        C750 / C752 vias.
      - fence_density adds 4 nets: the splitter cuts the old jack line in three (G?_JACK short, G?_SP the old long
        run, G?_UB new).
      - The tongue overlaps the main pour by 0.05 mm: one KiCad zones_intersect item on the plan. clean_drc merges
        two same-net zones that intersect on one layer, so the finished board loses the item; drain_pour is to be read
        after that step.
- **FRONTEND 3.3's EM check (P29) is added to RC3's release list (coordinator, 2026-12-12 00:56 by `date`).**
  - On RC3 the release gate held FRONTEND 3.3 only geometrically (P29's keep-out, launch_check --gnss-keepout, which
    passes on d1s191). The EM confirmation, strip_iso p5/p6, ran only on RC2, the fix board and RC2.1 (RC2.1: l1_l1
    75.2 dB, l1_l5 79.8). Its model hard-codes RC2.1's window and cans, and RC3 moved lane 1's strip 6 mm south.
  - From now on the RC3 version is gnss0_r10 / gnss1_r10 run with P29's endings: --nb7 U301, and --rl on TX1's DC
    blocks and VT decoupler, as in build/s4/runs/rc21_P29L1e5.sh.
    - It runs on the final board, both lanes, TX into the pod line (J801/FL801) and into UBLOX.
    - Bars: 59 dB at L1 for the pod line; 59 at L1 and 67 outside for UBLOX. Item 11 (89 dB echo) keeps its recipe.
  - Why P29's endings: TX1's DC blocks conduct at GHz into the balun. The stock model leaves open stubs at
    C301.2/C302.2, which isn't the hardware. The stock number is reported beside each P29 number.
  - Prompted by revision 10's f5: lane 1's pod line read 39.8 dB under the stock model, against SRC's 53.2 under the
    same model. r10srcp measures SRC under P29's endings. If SRC fails 59 there too, it goes to the owner as a
    pre-existing RC3 problem.
  - **SRC's baseline under P29's endings (r10srcp, d1s191, lane 1, TX1 into FL801.1; 02:52 by `date`):** C301.1 73.4 dB at L1
    (1610 MHz) and 67.6 outside (1205 MHz); C302.1 62.2 at L1 (1610 MHz) and 62.1 outside (1615 MHz). Stock gave 77.4 / 66.7 and
    59.3 / 59.2. So SRC passes 59; there is no pre-existing FRONTEND 3.3 failure on RC3. Revision 10's lane-1 bar under P29: at least
    59 dB and within 1 dB of these legs.
- **The import's return-via step may keep planned nets (coordinator, 2026-12-12 03:32 by `date`).** In a rework, the step that lays
  ground return vias beside the imported fast nets' vias rips any slow net in the way (routes.py soft0), including nets
  with planned rows in rc3_slow.json. The first pass then routes them from scratch without their rows:
  Net-(U201-R_N) stayed open on zt12b, and Net-(U102-CPout) on 9f's g1. REFBUF_SEL was ripped the same way.
  - New flag DRONECHIRP_RV_KEEP_PLANNED=1 leaves those nets out. It is off by default, so earlier runs are reproducible.
    The patch is in gen/routes.py, in zt's gen_zt_tx5, and in build/rc3/a23/patch_rv.py for 9f's copies.
  - Closure steps on both lines use it from now on. The cost is fewer return vias where planned copper stands, so
    fast_return on the next finish is read against f3's 32/110 and dry8's figure.
- **Revision 10: the per-net TX/pod-line rule and its exceptions (coordinator, 2026-12-12 04:51 by `date`).** A net the rework
  re-routes that comes within 1.0 mm of TX1's copper keeps 1.0 mm or more from lane 1's pod line (G1_SP, G1_N1, C801,
  FL801.1) everywhere, and the reverse. A crossing of TX1 is perpendicular on B.Cu, no longer than 2 mm plus the width
  of TX1's copper it spans, with no via within 1.5 mm.
  - Pad exceptions, placement and not routing:
    - R857's +5V pad.
    - The heater string's R508.2 (over TX1's In2 leg), R509 (0.76 mm from G1_SP) and R510.1 (under TX1's F pair).
      r10f5bh, with all nine of the string's pads ended in 50 ohm, moved FL801.1 by 0.1 dB, so the chain is not the
      bridge. Re-placing the string would reopen heater_tj.
    - New heater copper still keeps the rule (HTR1's In2 run at x 65.7 or more).
  - Out of scope: revision 10's planned bias skeleton (G1_BP and its kin). It feeds the pod line by design, is
    decoupled at C855/C860, and is judged in the P29 EM.
- **fast_nb is added to the release gates (coordinator, 2026-12-12 04:51 by `date`).** No other net's track may run beside a
  fast net's track (gen/routes.FAST_NAMES) on its layer nearer than 0.30 mm edge to edge for more than 4 mm
  (tools/rc3/fast_neighbours.py --gap 0.30 --run 2.0 --gate 4.0, in gates.sh).
  - RC2.1's longest such run is 3.3 mm. dry8_zt8a had four over 4 mm, f3 three. The longest was RX1_P beside
    ISNS_GNSS (9.2 mm on In2). REFCLK_N beside F9PB_3V3 (4.9 mm on B.Cu) was on both lines.
  - The finish's new spread step (tools/rc3/spread_fast.py) jogs such tracks off to 0.36 mm, keeping a move only if
    KiCad's unconnected and clearance counts don't grow. On f3 it left one run, CLK_Q0P beside +3V3_RF, which 9f
    narrows before its finish (build/rc3/a23/narrow_track.py). The router's opt-in DRONECHIRP_HALO_TX keeps re-routed
    nets 0.55 mm off TX0/TX1.
- **Revision 10's per-net rule: the pod-line crossing, S_TRIG, and U505's pocket (coordinator, 2026-12-12 05:23 by `date`).**
  - A re-routed net under the per-net TX/pod-line rule may cross lane 1's pod line (G1_SP, G1_N1):
    - perpendicular (within 15 degrees), on In2 or In3, so In1's ground lies between it and G1_SP's F.Cu;
    - no longer than 2 mm plus the pod copper's width, with no via within 1.5 mm xy of pod copper;
    - not under C801, FL801 or the splitter's parts.
  - The rule as written sealed S_TRIG north of the pod line: J1.27 is north and U415 south, so every route crosses it.
  - S_TRIG may not pass between J801's edge fence and its launch. That path (e's In2 at x 78.7-79.0) is refused.
  - If the planner finds no route with the crossing, the router lays S_TRIG with the opt-in DRONECHIRP_HALO_POD, which
    keeps the listed nets 1.0 mm xy off the pod line and retries without the halo if walled. The finished board is
    then judged against this rule.
  - SNS_SCL's link out of U505.1 may keep 0.5 mm (not 1.0) from J801's launch box for its first piece only, leaving the
    pad on the side away from J801. U505.1's pad sits 0.95 mm from the box by placement.
  - New copper keeps out of x 77.7-80.0, y 27-41 on every layer, the strip between J801 and the edge stitch row.
- **Stale planned rows go soft in a closure step (coordinator, 2026-12-12 06:19 by `date`, from agent 23's rows_match).**
  - A rework keeps the source's copper for the planned nets it doesn't rip, so a board's copper drifts from rc3_slow.json.
    On zt13b, 64 of 97 planned nets no longer match their rows; on g2s208, 49 of 104.
  - Relaying a drifted net's rows hard rips whatever now stands there. zt14a/b relaid SNS_SDA's 164 rows (9.8 % matched)
    and PLL_CSB's 17 (0 %), and about 40 nets met them, REF_SQIN_N among them. They were stopped.
  - So before a closure step, run build/rc3/a23/rows_match.py on the source for the nets to be ripped. A ripped planned
    net below 100 % goes in ROWS_SOFT if its rows are trial-derived. Rows that are the step's plan change, and
    electrical rows, stay hard.
  - Refined 07:06 by `date` (agent 23's g3): rows_match only finds the question; build/rc3/a23/rows_meet.py decides it.
    Rows go soft only when the net's copper on the source runs elsewhere AND relaying them would displace a fast net
    or many nets. A net that is low only because it is missing (ripped and never re-laid, its rows' spot still clear)
    stays hard if rows_meet shows no fast net displaced. Example: CPout 14 % and CML_SNS_B 23 % on g1s205; g2 relaid
    both hard, and both closed.
- **g10.4 is accepted (coordinator, 2026-12-12 07:40 by `date`).** It is g10.2b1 plus DET_CLK's rows 0-27 and three vias
  west of FF_NTC_A_N's filter caps, and FF_NTC_A_N's cap cluster (from agent 23's plan-point trial a23f_dc3).
  - g10.3b's DET_CLK B jog had walled in FF_NTC_A_N's caps on both lines.
  - pb29: rails whole (R544's heater rail included), gates level with pb28, +3V3_RF 0.764 % after the pll step (under
    the 0.80 guard).
  - zt takes the same two nets whole as gen_zt_tx6 (build/rc3/rc3_slow_zt_tx6.json). Its plan test is ztp6.
  - A closure step that relays DET_CLK's rows sets DRONECHIRP_EARLY=SPI_SCK,DET_CLK. Otherwise join_near rejoins a
    displaced +3V3 round the row end before DET_CLK routes, which sealed it in g2.
- **The pocket's joint trial and its pass rule (coordinator, 2026-12-12, by `date`: pk1's go at 10:05, pk2a's before
  12:32).**
  - pk1 trialled the 20 nets of the x 26-48, y 62-100 pocket together at the plan point. It closed 19 of 20, but
    PLL_CSB at R420.2 was walled by DET_CLK and SNS_CML's In3 rows, and +3V3, +3V3_RF and R544's heater rail ended in
    pieces.
  - pk2a pins pb29's in-pocket +3V3 and +3V3_RF copper as rows, routes PLL_CSB first and uses 24 negotiation rounds.
  - **Pass:** all 20 nets whole and no in-pocket rail in pieces. A rail broken outside the box by trial copper that
    won't be frozen doesn't count. g10.5's plan test must then show every rail whole. Net-(C509-Pad2) is not frozen.
  - **Fallbacks:** if SNS_CML's rows are the only wall left, SNS_CML joins the trial list before any part moves.
    After that, parts move 1-2 mm west.
- **Revision 10's closure tables are planned after the lanes and gated at the pairs (coordinator, 2026-12-12 12:37 by
  `date`; awaiting the table-off trial a24s_tf8x that confirms the cause).**
  - On f8, a table item laid before the lane planner did three things:
    - It changed TX1's fan-outs at J1.
    - It let the plan place a lane return via (37.08, 5.06), which cut SRC's TX1_N fan-out at the import.
    - It refused CLK_Q0's lane.
  - The result was 20 nets in pieces with 34 links, fast nets among them.
  - **The fix:**
    - The tables are planned against the plan-stage board after the lanes, with keep-outs (the lane planner's own
      clearances) around lane fan-outs, via pairs and return-via spots.
    - SZG_*, VIO and R_GA in lane 0's west pocket go to the router.
    - Every full launch is gated by a stop-after-pairs run whose lane lines, return-via counts, LANE REFUSED lines and
      fast-net meets equal f7's/e7's.
  - The recipe is one script, so it can be re-run on the post-pocket 9f board, which will be the release SRC.
    f comes before e.
- **Revision 10's closure table is laid at the import (coordinator, 2026-12-12 13:58 by `date`; replaces 12:37's "after
  the lanes" form).**
  - Laid before the lanes, the table moved LOOP0's lane even with keep-out discs round every lane via. The lane's
    weighted search changes when cells off its final path are blocked. The table also cost 10 fence vias.
  - KEEP_RAILS then deleted most of the table at the import: on f8, 25 items came in and 274 went.
  - DRONECHIRP_R10_CLOSE_AT=import (opt-in, agent 24) lays the table just before the rework's import, after every
    planned item. The import keeps the table's items whole, so the lanes, return vias and fence vias are the
    table-free run's by construction.
  - **Gate before every full launch:** strict against the same-settings table-free run, covering the lanes, return
    vias, plan line and fast meets. The close table must be laid whole (N items, 0 refused, none dropped). No fast net
    may be the dropped side, except on the e line, where drops already on its table-free run are allowed. On the e
    line, those five fast nets are compared with zt8a's finished board on e9's finished board.
  - **Identity check:** with the flag unset, a gate-stage run must give the same copper as the code before the change.
    It runs before the files go into the Phase 2 commit.
- **pk3b passes the pocket's joint trial; g10.5 is frozen from it (coordinator, 2026-12-12 15:51 by `date`).**
  - All 21 trial nets came out whole: the 20 of pk1, plus REF_OUT2N, U416-AIN3 first and PLL_CSB second, with 24
    negotiation rounds. No in-pocket or band rail is in pieces, and clk_clear is level with pb29.
  - The rails are pinned from pb29 ("+3V3 pocket" and "+3V3_RF pocket", copper with an end inside 24,60,50,102).
    The trial rows are frozen only inside 26,62,48,100; U201-R_N's are frozen inside its own box 16,61,27,69.
    Net-(C509-Pad2) gets no rows.
  - Three pinned vias sit exactly 0.15 mm edge to edge from a neighbour, which is legal by DRC and by the router.
    lay_slow refuses them because its via test has no tolerance, so they are dropped from the pins and the rails
    router lays them. This is not a waiver: the pins are a copy of pb29, not a rule. lay_slow's test is to be ruled on
    after pb30.
  - **REF_OUT2N is no longer a clock.** Since revision 6 it is U105's threshold input, held at REF_MON_BIAS through
    R153. Its "clock" class in the halo list and in clk_clear is stale. It stays on both lists until pk3/pb30 are
    through, for comparability.
  - **pb30 (g10.5's plan test) bars:** rails and ISNS_GNSS whole, 0 refused, +3V3_RF ≤ 0.90 % at the plan stage,
    +3V3_PLL ≤ 1 %, clk_clear and plan_gates level with pb29. If U712's +3V3_RF piece is open, pb29's U712 link is
    pinned as "+3V3_RF u712" (pre-approved).
- **g10.5 is accepted (pb30). The 9f pocket rework goes through g10.6 first (coordinator, 2026-12-12 17:13 by `date`).**
  - pb30, g10.5's plan test, has every rail whole by the router, ISNS_GNSS and U712 joined, and 0 refused. +3V3_RF
    is 0.694 % after the pll step (pb29 0.764 %) and +3V3_PLL 0.708 %. clk_clear and plan_gates are level with
    pb29. The plan is build/rc3/rc3_slow_g105.json (md5 48ef9d5b58b7).
  - **The import dry run** on a23f_g3s210 found three fast nets displaced by g10.5's frozen rows: SQ_N by CPout's
    B.Cu row, REF_OUT2P by REF_OUT2N's In2 rows, and Net-(U103-CLK_N) by a DET_CLK via. On the source board their
    copper is router copper, which the joint trial never saw. Relaying pb29's pins would add LOOP0_P and break three
    more rails.
  - **Ruling:**
    - g3s210's own pocket rails are kept.
    - pk4 trials the three fast nets on g10.5 with the 21 nets' rows hard. Their rows inside 26,62,48,100 become
      g10.6, and pb31 tests it against pb30's bars.
    - The rework then rips 24 nets with every row hard (MAX_NETS=24, lifting D9's cap of 15 for this launch, because
      the nets were trialled jointly). It launches only if an import dry run shows no fast net as the dropped side.
- **bell's cores: variants run side by side; a stopping rule for the plateau (owner, Prompt 98, 2026-12-12 20:35 by
  `date`; coordinator's ruling).**
  - **The owner:** use more of bell's cores if it helps. Nice everything, and keep at least 2 cores free for other
    tasks.
  - **Budget:** at most 29 of bell's 32 cores busy (2 reserved, 1 for the desktop), every new job at nice 19. Before
    each launch, build/rc3/cores_ok.sh N must print "ok". It also refuses when available memory would drop below 16 GB
    (a router takes about 3.7 GB). Shares: agent 23 (9f) 10 cores, agent 24 (revision 10) 14 cores counting EM
    threads, the coordinator 4.
  - **Use:** a routing run is single-threaded, so cores buy variants per round, not faster runs. 9f runs a full-route
    seed campaign on gen_g106 beside rw106. Revision 10 runs more seeds of the f recipe, one f-run rebased on gen_g106
    with g3s210 as SRC (if r10_gen.py can build it), and every remaining EM isolation split at once.
  - **Ledger:** every routed or finished board's nets and links in pieces, DRC, clk_clear, fast_nb and dc go into
    build/rc3/convergence.tsv, one row per run.
  - **Stopping rule for the 3-day check (2026-12-14):** if no 9f board is down to 1 net in pieces or fewer, rerouting
    has failed in the pocket at x 26-48, y 62-100. The next step is then physical: parts moved 1-2 mm out of the
    pocket, and if that fails, 8 layers go to the owner. The same rule holds for revision 10's west pocket (x 0-11.5,
    y 31.5-50.5) if every seed fails there.
- **rw106 stalls at 11 nets in pieces; MAX_NETS=31 for one rework, rw106c (coordinator, 2026-12-12 20:46 by `date`).**
  - rw106 (24 nets on g3s210, g10.6's rows hard) had 11 nets in pieces after the first pass. The repair, the wider
    repair and the further repair undid every attempt. The walled nets are mostly slow neighbours whose router items
    met the new rows: HEAT1_I, Net-(C122-Pad1), TP_REF_SQ, Net-(C515-Pad1), Net-(U102-VregIN), PLL_SYNC, REFBUF_SEL,
    FF_EN_A, S_RX_SEL. FF_NTC_A_P, a ripped net, is walled too.
  - rw106's finish rehearsal is skipped (an 11-open board). The after-tidy hole check moves to the first good g10.6
    board.
  - **Running beside it** (agent 23):
    - g6s221-226, full routes on g10.6's plan (gen_rw106, plan 4533453c1943).
    - rw106b, the same 24 nets plus rework.py's regional rip in boxes 24,60,50,102 and 50,58,66,76, with the stuck nets
      first in DRONECHIRP_EARLY.
  - **Ruling:** rw106c rips the 24 plus the 7 walled slow neighbours (HEAT1_I, Net-(C122-Pad1), Net-(C515-Pad1),
    Net-(U102-VregIN), PLL_SYNC, REFBUF_SEL, FF_EN_A) with MAX_NETS=31, for this launch only. D9's cap of 15 stays the
    rule. It is stopped if its import shows any fast net as the dropped side.
- **Revision 10's runs over their bar get no finish; the e-line waits; a west-pocket joint trial (coordinator,
  2026-12-12 20:49 by `date`).**
  - At 20:50, f9 was past its negotiation with 13 nets in pieces (bar 9). e9 had 23 after its repair (bar 5). Both
    fail in the west pocket. f9 fails exactly as f8 did: SNS_SCL, THERM_N, S_RX_SEL, TX_EN_3V3, VIO, SZG_*, R_GA,
    Net-(C501-Pad1).
  - **Finishing:** a run that ends above its bar gets no finish, fincheck or comparison chain. Its record row goes into
    build/rc3/convergence.tsv and it is pruned to the keep-list.
  - **The e-line:** it launches nothing new until zt's base closes. Revision 10 goes on 9f (0a83751).
  - **The west pocket:** a joint plan-point trial of every slow net with copper in it, run on f9's line with the
    in-pocket rails pinned (the pk3b method). Its rows become the plan if f9's seeds s211-s213 all fail there. The
    trial's net list must hold every slow net with copper in the pocket, because rw106 failed on neighbours the 9f
    trial never saw.
  - **The rebase:** a24s_g6 runs revision 10 on gen_g106 with g3s210 as SRC. Its placement is placement_rc3_10f6.json,
    built from the current 9f (C836 and R395 moved). 10f is kept for f9's finish.
  - **Cores:** the coordinator lends agent 24 2 cores, so its cap is 16. The two EM queues launch under one flock, so
    they hold 8 EM threads at most.
- **The outline and placement are open to de-congest (owner, Prompt 99, 2026-12-12 21:04 by `date`; coordinator's
  ruling at 21:09 by `date`).**
  - **The owner:** "If you need to grow the board and move things around to de-congest the congested area, do that."
  - **9f's central pocket:** not short of area.
    - On g3s210, signal copper is about 25 % of track capacity in the densest 5 mm cells.
    - The worst horizontal cut has 69 nets crossing it (y 67.5), against several hundred tracks of capacity.
    - rw106's walled nets are stuck within 48-4000 search steps of their pads.
    - So the outline stays as it is there, and agent 23 prepares moves of 1 mm or less per walled pad (as R395 and
      C836 before). They become placement 9g if the best g10.6 seed (g6s221-226) isn't at 4 open nets or fewer with
      the pocket whole.
  - **Revision 10's splitter blocks:** short of area.
    - 35 new parts sit in x 0-20, y 40-60 and 39 in x 60-80, y 40-60, in the edge corridors that the slow nets used.
    - f9 ended at 13 nets / 21 links in pieces: 7 in the west block, plus S_TRIG and S_ALERT_N losing copper in the
      east block.
    - Agent 24 compares (a) each block moved within 80 mm with a corridor of 3 mm or more beside it, against (b) the
      outline grown 3-4 mm per side, the jacks and blocks moved out. Both are judged by a joint trial of the corridor
      nets: every net whole, 0 refused rows, rails whole.
    - (a) is preferred if it passes, because it keeps every other coordinate.
    - wp1, the trial on today's placement, runs too; if it passes, nothing moves.
  - **Growing the outline touches:** the cover (mech/check_cover.py), the mounting's bending mode, the heater gains
    (derived on the outline), and every coordinate east of an x cut. These are checked before (b) is taken.
- **Revision 10's west corridor: moving the block can't free it; growing is the candidate, after one rails-plan trial
  (coordinator, 2026-12-12 21:23 by `date`).**
  - **Agent 24's flow study:** the most 0.15/0.15 tracks that can cross x 0-22, y 34-68 north to south at once, on F,
    In2, In3 and B, with the 17 corridor nets free.
    - SRC d1s191: 51 tracks (80 with the rails freed). f9: 26 (38 with its +5V and +3V3_PLL re-planned).
    - Moving the block's DC parts: 27. Removing the whole block: 37.
    - Clearing x 11.2-14.7, including RF parts: 34 (45 with the rails re-planned).
    - Growing +3 mm west (cut at x 14.7): 35 / 59. Growing +4 mm: 43 / 69.
  - **The bottleneck:** at y 39-43, about 0.6 mm wide at x 13.5-14.1. The Wilkinson's east end is fixed by its
    length east of J701's line. TX0's corridor lies east of it.
  - **Ruling:**
    - (a), moving the block within 80 mm, is dropped.
    - wp1b (wp1 with the bias's +5V feed and +3V3_PLL left to the rails stage) runs first. If it passes, its rows
      plus a +5V spur kept out of the corridor become the plan, and growing is shelved.
    - If it fails, (b) is taken: +4 mm cut at x 14.7. The east side grows by its mirror only if lane 1's corridor flow
      is down by a like margin.
    - (b)'s inventory comes first: fast nets and matched sets crossing the cut (with their length changes), lanes, plan
      rows, EM regions, cover, bending mode, heater gains.
  - **Load:** another project's session runs an un-niced 5-core job, which we leave alone. To keep the owner's 2-core
    headroom, e9 (the paused e-line) and rw106 (superseded by rw106b/c) are stopped.
- **A sealed-pad gate for every plan; planned escapes for router-walled pads (coordinator, 2026-12-12 21:30 by
  `date`).**
  - **The check:** agent 23's build/rc3/a23/sealed_gate.sh RUN runs sealed_pads.py in its strict model (0.20
    clearance, +0.30 from fast nets) on a plan test's rails board. It takes about 40 s.
  - **Calibration:**
    - On pb29 (g10.4) it flags R537.2, R125.1, C102.1 and U302.2. These are exactly the four pads that c19 s4's first
      pass walled at low step counts (71, 56, 234 and 886 steps).
    - On pb31 (g10.6) it flags R537.2, U302.2 and R538.1 (borderline). All six g6 seeds walled the first two.
      g10.5's rows had opened R125.1 and C102.1, and no g6 seed walled them.
    - The router-clearance model (0.16, +0.15) misses two, so the gate uses the strict model.
  - **Ruling:**
    - "sealed" joins tools/rc3/plan_gates.sh as a FAIL gate (any sealed pad), once plan_gates.sh.new is shown on pb31
      and pb29. Every plan from g10.7 on passes it with 0 sealed pads.
    - Pads sealed by the plan are fixed by plan-row edits: Net-(C515-Pad1) at R537.2 and R538.1; FF_EN_B at U302.2,
      by TX_EN_3V3's row or C316, while U302 and L386 stay put (fast nets).
    - The 17 pads that only router copper walls in the g6 first passes get planned escapes: a stub to a via, or a
      short row to free space. A gate mode checks each escape is whole. A placement move is used only where no escape
      fits.
    - The result is g10.7, tested by pb32 against pb31's bars, then a seed campaign.
  - **The g6 first passes** (full routes on g10.6, before repair): 19, 16, 18, 18, 17, 16 nets in pieces. Every seed
    carries the two plan-sealed nets.
- **Revision 10: a west bulge of 4 mm, built now; the east fixed in the rails plan; S_TRIG a lane-1 bridge
  (coordinator, 2026-12-12 21:43 by `date`).**
  - **A full-height cut at x 14.7 is rejected.** It runs 0.7 mm beside RF line A for the whole length and splits 33
    parts. It would stretch matched sets far past their limits: GTP TX0 skew +52 ps, lane match -27.5 ps against
    5 ps, the FF A legs -54 ps, loopback 0 -53 ps. 6 of the 8 EM-verified boxes span it.
  - **The bulge:**
    - W = 4: x < 14.7 moves for y 33-56.6, and x < 9.0 for y 56.6-66.7. 46 parts move: the r10 block, J701, J703,
      U508, Q504 with its pour, R543, R547, TP750/751.
    - 0 fast nets and 0 matched rows change length. G0_SP gains 4.0 mm, so gnss_r10's EM runs again.
    - The corridor flow is 45 tracks with f9's rails, 59 with +5V and +3V3_PLL re-planned (SRC 51 / 80; f9 26 / 38).
    - The frame is kept: the new strip sits at x in [-4, 0), with "x may be negative" plumbing proven by an identity
      test with the bulge off. Built behind a new line name. The outline grows by about 243 mm².
    - The cover (stepped walls), bending mode and heater gains are redone after a closed board.
  - **The east stays at 80 mm.**
    - With the rails freed, its corridor flow went from 55 (SRC) to 51 (f9), a 7 % loss, against the west's 51 %.
    - Its loss is in the rails: +5V_HEAT and +2V5_CML are re-planned out of it, and an east corridor trial (ep1)
      tests the result.
  - **EM:** with S_TRIG dropped, r10f5qa4 recovers to 77.4 dB at L1 (bar 71.3), so S_TRIG is a lane-1 bridge. It gets
    a planned row clear of lane 1's bias room and podx clearance.
  - **Control:** wp1b (no outline change, the bias's +5V feed out of the corridor) still runs. If it passes, the bulge
    is held until a full route on wp1b's rows fails in the corridor.
  - **Stopped:**
    - Seeds 211-213 all had f9's same 20 nets in pieces at their first pass, which makes the pocket structural.
    - g6 is stopped after its gate report. 9f's g10.7 replaces gen_g106 as the base.
- **g10.7: the pocket's sealed pads fixed by plan edits, with 10 planned escapes; idle vias (coordinator, 2026-12-12
  22:24 by `date`).**
  - **The g6 full routes on g10.6 end at 10-11 nets in pieces** (s223 11/12, like c19 s4). Every seed leaves the same 9
    open: C515-Pad1, C122-Pad1, U102-VbiasVARAC, TP_FF_B, FF_NTC_A_N, FF_NTC_A_P, PLL_SYNC, FF_EN_B, D402-K.
  - **g10.7** (gen_g107, plan d82ac118edf5, build/rc3/rc3_slow_g107.json) holds plan edits only; no part moves:
    - C515-Pad1: the edit approved at 21:5x;
    - FF_EN_B: TX_EN_3V3's rows 42-46 replaced, and FF_EN_B planned under U302 to R424.1;
    - D402-K: FF_EN_A's and BAND_A_V2's B rows replanned, so R439.2's via sits inside HEAT_ARM's loop;
    - C122-Pad1: DET_CLK's 4 items there replanned, and C122.1 planned to R110.2;
    - 10 escapes, the "ESC REF.NUM" entries: stub plus via for R515.1, R515.2, C117.1, R506.1, R440.2, U416.7,
      R447.1 and R439.2; rows out for R512.2 and R139.2.
    - The strict gate on its geometry: 0 sealed pads, 10 of 10 escapes ok. pb32 tests it against pb31's bars.
  - **PLL_SYNC, FF_NTC_A_P/N and four U407 pins are regional walls.** They already reach free space at the plan stage
    and are walled over 2300-8900 steps. A plan trial for PLL_SYNC and the FF_NTC pair (Net-(U416-AIN3) kept) runs on
    g10.7 beside pb32. Its rows go into g10.8.
  - **Idle vias on pb31:** 31 generated signal vias that their net doesn't need (22 fan-out, 6 pin, 2 in-pad, 1
    row-pad), plus 18 duplicate vias at one spot. These are relevant to hole_to_hole.
    - routes.prune_idle (DRONECHIRP_PRUNE_IDLE=1) removes them from whole plain signal nets, with FAST_NAMES nets left
      out.
    - It goes into g10.8 if pb31f passes pb31's bars, and only after pb31u shows it is identical with the flag unset.
  - **rw106c** (31 nets) was at 4 in pieces in round 8 of negotiation. If it ends at 4 or fewer with no fast net open,
    it gets the finish rehearsal with FIX_PLAN pb31.
- **The bulge is built behind DRONECHIRP_BULGE_W; corridor trials pass on 16 nets (coordinator, 2026-12-12 22:25 by
  `date`).**
  - **Plumbing for negative x:** tools/rc3/patch_negx.py starts router.Grid at outline.X_MIN. The identity test with the
    bulge off (gate-stage runs on d1s191) gave byte-identical imported (12668 items) and pairs (12814 items) boards. It
    is applied to gen/, with pre-edit copies in build/rc3/a24s/pre_negx/.
  - **The bulge** (W = 4, placement 10g, tools/rc3/bulge_r10.py), all behind the flag, and off byte-identical:
    - gen/outline.py's lobe, rc3_split's lane 0 through bp, Q504's pour moved whole (126.8 mm² as drawn);
    - strip_iso's lane 0 window, and the lanes trimmed at the cut.
  - **The corridor trials** wp1, wp1b and wq1 (the bulge) pass when 16 nets are whole. Net-(D402-K) is left out: it
    is 9f's plan-sealed R439.2, which g10.7 fixes.
  - **The bulge's placement checks** add the thermal gate, because U508 (x 0.8) and Q504 (x 1.5) leave T2's tested
    boxes.
  - **The release line:** revision 10 on g10.7 or g10.8, plus the bulge if wq1 beats wp1b, plus the corridor rows,
    ep1's east rows, and S_TRIG's halo box clear of lane 1's bias room. r10_gen is to take the bulge and gen_g107.
- **g10.7b; laycheck before every plan launch; one via model (coordinator, 2026-12-12 22:54 by `date`).**
  - pb32 (g10.7) refused 2 of 3316 planned items: REF_MON_AC's via at (37.6, 96.8) by R537.2, and ESC R440.2's via by
    C420.2. lay_slow measures a via to a non-round pad's bounding box. The replan tool and the sealed model measured to
    the pad's rounded outline.
  - **g10.7b** (plan 6532d2660b0d, build/rc3/rc3_slow_g107b.json):
    - both vias nudged by 0.03 mm;
    - the pocket rail entries are last again.
    - On its geometry: build/rc3/a23/laycheck.py (lay_slow's test, under 1 s) refuses 0 of 3589 rows, the strict
      gate finds 0 sealed pads, and all 10 escapes are ok.
    - pb32b and the trial pk5b run on it. pb32 and pk5 were stopped.
  - **Rulings:**
    - laycheck (0 refused), the strict sealed gate (0) and the escapes all pass on a plan's edited geometry before
      its plan test launches.
    - sealed_pads.py also applies lay_slow's via-to-box rule.
    - PLL_SYNC may take geometry-derived rows (as C515 did), if they pass laycheck, the strict gate and the router's
      bans. Plan-row edits to PLL_CE / PLL_CSB near R147 are preferred where they open a shorter path.
  - **pk5 on g10.7, before its stop:** FF_NTC_A_P and FF_NTC_A_N were whole. PLL_SYNC was in 2 pieces, walled by
    planned copper (GND vias, PLL_CE, PLL_CSB, +3V3_PLL, U102-CPout). Only 52 of 2258 via cells in the pocket are
    free on every layer.
  - **rw106c** ended at 7 nets / 10 links: VIO, PLL_SYNC, REF_FILTA, C515-Pad1, C122-Pad1, REF_MON_AC and GND
    islands. No fast net is open, and it has no finish.
- **g10.7b's plan test pb32b is level with pb31; revision 10's release line is a fresh build on it (coordinator,
  2026-12-12 23:44 by `date`).**
  - **pb32b (g10.7b):**
    - 0 of 3318 main-stage rows refused, and every rail whole.
    - KiCad pieces on the planned board: 98 / 202 (pb31 100 / 204). C515-Pad1 and C122-Pad1 are whole.
    - +3V3_RF 0.786 % and +3V3_PLL 1.138 % at the plan stage.
    - clk_clear is level with pb31, and every plan_gates verdict is pb31's. sealed PASSES: 0 sealed pads, 0 of 10
      escapes fail.
    - pll_test is pending.
    - REF_FILTA has one new open link: an In3 row ends 0.224 mm from its via, which KiCad doesn't join on an inner
      layer. It is fixed for g10.8. New geometric rows end at a via centre, inside a pad or on a track.
  - **The router's bans enter the checks.** bchk1 ruled out the planned PLL_SYNC route (F keep-out cells, and an In2
    row would cut +3V3_PLL's pour). It also found that ESC C117.1 crosses F keep-out cells.
    - A plan test can now write the router's keep, no-via and pour grids (DRONECHIRP_BANDUMP, identity-tested).
    - The sealed gate, laycheck and replan read them.
    - Four g10.7 vias that sit on the router's grid "pads and drills" cells are kept: exact geometry, lay_slow and
      DRC rule.
  - **Revision 10's corridor trials** (wp1, wp1b, wq1, ep1): none passes.
    - THERM_N is walled at U505.3 in the east pocket in all four.
    - Of the 62 refused rows, 57 come from f9's own line plan laid fresh. 28 are g101m rows under revision 10's copper
      (P2C_CLK, R509/R508, G0_SP, TX0_N). 29 are the SRC closure table laid on a fresh board.
    - Routing 16-17 trial nets before the rails broke 4-5 rails in each trial.
  - **Ruling:**
    - g101m and reworks from d1s191 (CLOSE_AT, the closure table) are retired for the release path.
    - The release line is r10_gen on g10.7b or g10.8, plus the bulge if wq2 beats wp1b. Its steps:
      - an np-style plan test, and every row refused under revision 10's copper replanned;
      - the corridor trials after the rails (DRONECHIRP_TRIAL_AFTER_RAILS), with the rails' corridor spurs planned out
        first: the west on 15 nets, and ep2 on the east with THERM_N;
      - the west and east rows folded, with podx checked on each;
      - a plan test with the sealed gate, then seeds.
- **g10.7b accepted (pb32b passes pb31's bars); seeds g7s231-234 on it (coordinator, 2026-12-12 23:49 by `date`).**
  - **pll_test after the widening:** +3V3_PLL 0.696 % (pb31 0.702), +3V3_RF 0.660 % (0.693), +2V5_CML 0.123 % (the
    same). 202 unconnected before and after.
  - **The plan's bars:** 0 refused, rails whole, ISNS_GNSS whole. clk_clear and every plan_gates verdict are as pb31.
    sealed passes.
  - **Seeds:** g7s231-234, full builds with rw106's opt-ins (build/rc3/a23/g7_seeds.sh).
  - **Known gaps, fixed in g10.8:** ESC C117.1 crosses a BANK_KEEP keep-out, and REF_FILTA has its extra link on In3.
  - **The base for revision 10's release line:** gen_g107b (plan 6532d2660b0d, routes.py 81e89dbcbd1e) until g10.8
    replaces it.
- **9f's trials keep out of revision 10's blocks; the sense pair against the rails at U416; In2 under the ADC
  (coordinator, 2026-12-13 00:11 by `date`).**
  - **pk6** (FF_NTC after the rails, g10.7b): the rails were whole, but FF_NTC_A_N was walled in U416's pocket. pk5
    (before the rails) had the pair whole and +3V3_RF broken. pk5's FF_NTC_A_N ran on F along x 6.9-9.0, y 57-74,
    and on In2 along y 74.3-74.8, in the corridor the rails router gives +3V3_RF.
  - **In2 under U416 (owner's Prompt 100):**
    - Around the ADC (x 24-36, y 68-82) In2 carries 22 mm of planned track, against 74-102 mm on F, In3 and B.
    - The +3V3_PLL pour (x 34-46, y 73.5-85.5) lies under U416. The rail is fed at (44.3, 74.1), and its loads are
      at x 36.7-45.6, y 76.4-89.
    - pk8n notches the pour at x < 38.5, y < 77.2. pll_test decides whether it stays (+3V3_PLL ≤ 1 %; pb32b 0.696 %).
    - In1 and In4 stay solid ground (RF and GHz returns, isolation). The +2V5_CML bar across In2 (y 59.6-67) stays.
  - **pk8, pk8n and pk8i:** the pair, +3V3_RF and +3V3_PLL trialled jointly at the plan stage, with the rails first
    at their widths. pk8i adds ISNS_GNSS.
  - **Ruling:**
    - Every 9f trial keeps the router out of revision 10's block boxes: west x 0-15, y 37-67 (lane 0's block plus the
      bulge band), east x 60-80, y 37-62. That keeps 9f's plan rows valid on the release build.
    - The pk8 family is relaunched with them. If the trial walls without that room, that is reported as a finding
      for the release board.
    - All of the trial's +3V3_RF rows are folded, not only the pocket's, if they pass the boxes and pll_test.
- **The bulge is shelved; revision 10's release line stays at 80 mm (coordinator, 2026-12-13 00:27 by `date`).**
  - **The 21:23 rule:** the bulge is held if wp1b passes the west corridor without it. wp1b had 15 of 16 west nets
    whole. Its one failure, THERM_N, is walled at U505 in the east block, not in the west corridor. Its broken rails
    came from routing the trial before the rails, which the after-rails trial fixes.
  - **The bulge's cost, measured:**
    - nr1w refuses 85 rows against nr1's 30, so 2-3 times the replanning.
    - The far-field noise comes from two places. The grid-only control wc1 shows that the widened grid's cell indices
      act like a seed change (30 interior rows). edge_plan.edge_vias walks the outline by arc length, so the lobe
      shifts the stitch vias after it by 0.2-0.4 mm, and C490's GND fan-out via moves with them.
    - The cover, bending mode and heater gains would all need redoing.
  - **Ruling:**
    - The release line is placement 10f6 on g10.7b, then g10.8, unbulged.
    - The bulge stays built behind DRONECHIRP_BULGE_W as the fallback. It returns only if the after-rails west-corridor
      trial on the replanned nr1 plan fails on west nets.
  - **Step (b):** nr1 (revision 10 on g10.7b) refuses 30 rows, the same 30 as g101m. They are around P2C_CLK's run,
    R509/R508's heater copper, PPS_3V3, INJ1_P, G0_SP, SZG_SCL, TX0_N/R543-Pad2, R540.2's row via and L289's leg via.
    They are replanned on nr1's rails board, with the GND vias they depend on planned explicitly.
- **Revision 10 splits the +2V5_CML pour; a lobe fixes it, and a zone-pieces gate is added (coordinator, 2026-12-13 01:05 by
  `date`).**
  - **The finding (agent 24):**
    - On every revision-10 board, the heater copper Net-(R509-Pad2) (rc3_split.HTR1_ROUTES: a 1.0 mm In2 diagonal from
      (67.5, 38.7) to (65.7, 40.5), with vias at x 67.75) crosses the +2V5_CML In2 stem (x 65.5-67.9) across its full
      width.
    - The fill is in two pieces: the feed (R496.2, U410.1) north of y 39.5, and every flip-flop load south of y 41.
    - 9f is one piece (pb32b).
    - Every connectivity check we have missed it, because KiCad's GetConnectedItems treats a zone as one item.
  - **Ruling:**
    - A lobe on the +2V5_CML In2 pour at about x 63.35-65.5, y 38.85-41.0, on a revision-10 netlist only. It is
      provisional until EM P29 reports.
    - Conditions: one filled piece from the feed to the loads; dc.py's +2V5_CML drop no worse than 9f's (0.123 %) with
      kelvin passing; a 9f build byte-identical with the code present.
    - New gate tools/rc3/zone_pieces.py: every supply pour's filled pieces, each load-bearing piece reaching the feed.
      It joins plan_gates once it is shown on pb32b (pass) and nr1 (fail).
  - **Step (b)'s replans approved:** C280/C281's via (drain pour 124.1 mm² against the 120 floor), HEAT1_I on B
    (0.25 mm, 19.5 mm), +5V_HEAT at 0.6 mm, INJ1_P's detour (matched delay shown after tune.py), R543-Pad2's via,
    C490's and D701.2's GND vias planned.
  - **The east nets:** refused stubs are cut, and the nets are routed in ep2 after the rails with the east block's
    trial keep-out and podx on the fold. ep2's nets: THERM_N, SNS_SCL, SNS_SDA, Q501-G, S_ALERT_N, S_RX_SEL,
    PPS_3V3, TX_EN_3V3, S_TRIG.
  - **wq2** (the bulge) ended at 14 of 16 west nets whole, against wp1b's 15, so the bulge stays shelved.
- **g10.8 (pb33) passes everything but sealed (D403.2); the sense pair is walled at TH201.2; zone_pieces in
  plan_gates (coordinator, 2026-12-13 01:58 by `date`).**
  - **pb33** (plan_g108 7b04c876cab0 = g10.7b + PLL_SYNC/PLL_CE/PLL_CSB from pk7 + ESC C117.1 replanned + REF_FILTA's
    row start):
    - 0 refused, rails whole, gates_planned as pb32b, heater_tj and thermal PASS, zone_pieces 0 FAIL.
    - pll_test: +3V3_PLL 0.713 %, +3V3_RF 0.650 %, +2V5_CML 0.123 %.
    - sealed FAILS on D403.2 (Net-(D403-A), F, (19.79, 19.30)). It is walled by SNS_CML's row and via plus rails-stage
      copper (ISNS_GNSS, ISNS_5V, a +3V3_RF via). No seeds run on it.
    - Next: ESC D403.2 replanned on a board saved just before the sense lines and rails (DRONECHIRP_STOP_BEFORE_SENSE),
      then pb33b.
  - **The pk8 family** (the sense pair and the two rails trialled jointly, with revision 10's block boxes kept out of
    the trial):
    - All three runs fail the same way. The +3V3_PLL pour notch changes nothing.
    - FF_NTC_A_N is walled at TH201.2 in a B pocket under U201 with no via spot. The walls are +2V5_CML's planned
      decoupling (R295, C298, C205), planned GND vias, and FF_NTC_A_P's own trial track.
    - The block boxes close the west corridor that pk5's route took, so both lines must leave TH201 through one gap.
    - Next: plan TH201.1/TH201.2's escapes as a pair. If the gap takes only one track, nudge C298 or C205 (+2V5_CML
      decoupling) by 0.2-0.5 mm, checked with move_check and kelvin.
  - **The g7 seeds on g10.7b** ended at 8, 9, 9 and 7 nets in pieces (against g6's 10-11). They leave GND, TP_FF_B,
    PLL_SYNC, VbiasVARAC, D402-K and the FF_NTC pair open.
  - **plan_gates.sh a63f397016c7** runs zone_pieces after the sealed gate. Shown end to end on a pb32b alias: PASS,
    and every other line identical.
- **TH201's sense pair may leave and route split (coordinator, 2026-12-13 02:36 by `date`).**
  - **The geometry:** the B pocket under U201 has two one-track exits, a SW via at (13.95, 64.45) and a NE via at
    (16.65, 60.3), and no two-track lane from TH201 to U416 exists even on 9f.
  - **Why the split is fine:**
    - The circuit is a 10 k NTC in a 100 k / 200 k ratiometric divider into an ADS112C04, with 10 nF C0G across the
      pair at U416's pins. The signal is about 106 mV, about 4.4 mV/K.
    - The heaters are linear current loops: the PWM is filtered to the set point (poles near 10 Hz), at most 0.5 A.
    - Magnetic pickup in a split loop is nanovolts (1 A/s at 5 mm through 100 mm² gives about 4 nV), against about
      40 µV per 10 mK.
  - **The bar instead:**
    - each leg meets the fast-net rules (0.30 mm, clk_clear, halo);
    - no unfiltered PWM net within 1 mm or inside the loop;
    - C440/C441 stay at the pins;
    - the loop area is reported, with a sanity bound of 400 mm².
  - Planned on the revision-10 pre-sense board.
- **nr2 (revision 10 on g10.8) rulings (coordinator, 2026-12-13 02:39 by `date`).**
  - **The lobe's conditions (a)-(b) pass on nr2:** zone_pieces 0 FAIL (the +2V5_CML stem is whole again), and the
    +2V5_CML dc is 0.123 % with kelvin passing, the same as pb32b. EM P29 is still owed.
  - **ISNS_3V3** broke when the rails changed order. It is now planned at the main stage from nr1's own router route.
    A rail that flips with routing order gets planned.
  - **U505** (revision 10 puts it in the east box): its three links (THERM_N, SNS_SCL, SNS_SDA) are planned inside the
    box by close_plan.py's terms, laid at the rails stage. ep3 runs the east nets after the rails with the whole box
    kept out.
  - **INJ1's P/N skew is not matched:**
    - Measured: about 31 ps on 9f and 33 ps on nr2, over the whole path U301 Q to U810 D.
    - The injection is a filtered dither: 330 Ω, then 1 nF and 0.3 pF, then 1.8 k into the sampler. It sits at about
      -20 dB of the GNSS noise, with tau about 130 ps. A fixed offset only slightly reshapes it. The 2 %-of-UI bound
      is for the data lanes.
    - Regression bound instead: whole-path skew ≤ 45 ps on every revision-10 plan test.
  - **The cavity gate's new 7.65 GHz In3-In4 mode** at INJ0_N's via (19.2, 60.3): a GND return via within 1 mm, if one
    fits.
  - **+3V3_PLL** is judged by pll_test on the rails board (≤ 1 %), not the plan-stage dc (nr2 1.301 %, pb32b 1.138 %).
- **g10.9a is 9f's plan of record; the g9 seeds start; TH201's split legs are planned on revision 10 (coordinator,
  2026-12-13 03:11 by `date`).**
  - **pb33b** (g10.9a = g10.8 + ESC D403.2, a 0.95 mm F track to a via at (20.1, 20.2); plan 4d3eed062495,
    build/rc3/rc3_slow_g109a.json):
    - 0 refused, rails whole.
    - sealed PASS (0 sealed, 0 of 11 escapes fail).
    - zone_pieces, heater_tj and thermal PASS; gates_planned the same set as pb33.
    - dc at the plan stage: +3V3_PLL 1.138, +3V3_RF 0.785.
  - **The g9 seeds 241-244** run on it, one ledger row each.
  - **TH201's legs on revision 10** (prenr2's board, the revised bar):
    - N goes SW, 19.4 mm with 4 vias.
    - P goes NE, 42.5 mm with 2 vias, round the copper band at y 62-65 by an In3 strip at x 8.55 and In2 at
      y 74-75.
    - pair_bar PASS (loop 210 mm²); laycheck --bans 0 of 45.
    - Plan test a23f_nt1 is running on gen_nr3.
    - Watch item: P's x 8.55 strip runs beside lane 0's block, so agent 24's west re-trial after the fold shows
      whether it costs west nets.
- **Revision 10's rails get frozen as "rails of record" (coordinator, 2026-12-13 03:25 by `date`).**
  - **nr3** (gen_nr2 + ISNS_3V3 planned + U505's links): every plan row laid, ISNS_3V3 whole, but +3V3_RF and
    +2V5_CML in pieces. The chain:
    - the planned ISNS_3V3 sent heater string Net-(R510-Pad2) round the north and west (164 mm, 15 vias; nr1 had
      69 mm);
    - that took +3V3_RF's In3 link (x 58-65, y 21-22);
    - +3V3_RF's failed attempt then broke +2V5_CML by R712.
  - **The fix in test:**
    - nr4a plans R510's string from nr1's route.
    - nr4b also plans ISNS_GNSS, +3V3_RF north of y 61, and +2V5_CML's links by R712, all from nr1/nr2's copper.
  - **Ruling:**
    - If both pass, nr4b is the base.
    - From the passing board, every rail-stage route outside the corridor trial areas is frozen as planned copper,
      the rails of record.
    - Later folds (TH201's legs, the corridors, the return via) route around them. A fold that needs a rail moved
      comes to the coordinator.
- **nr4a/nr4b and the rails of record (coordinator, 2026-12-13 04:25 by `date`).**
  - **Both** have every rail whole except HEAT1_I (left to ep4), with zone_pieces, heater_tj, thermal, +2V5_CML
    (0.120 %, kelvin) and INJ1 (33.1 ps of 45) passing.
  - **nr4b fails:**
    - SNS_SCL's U505 link was refused at the rails stage; the links move to the main stage.
    - +3V3 dc is 3.252 % at U901 (limit 3 %). The fix is widening the frozen +3V3 rows, to a target of ≤ 2.7 %, with
      no waiver.
    - ISNS_GNSS's nr1 row hits ESC D403.2's via; the row is dropped.
  - **nr4a fails sealed:** R444.1, walled by the router's +3V3_RF at y 11.2.
  - **Rails of record (gen_rr1, plan 6153e0fa4e87):**
    - Frozen: 524 rows on 19 nets from nr4b, at the main stage after the pockets.
    - Left to the router: the corridor areas, namely TH201 and U712's tie (x 0-28, y 57-78), the west (x 0-16,
      y 28-58), the east box with Q501 (x 52-80, y 37-70), and J801's strip.
    - rr1 tests whether they reproduce nr4b's rails.
  - **R510's string from nr1:** 0.4 mm, 69 mm, 7 vias. It passes the 0.75 A heater case.
  - **Open:** KiCad's refilled DRC shows a +2V5_CML unconnected item at (48.4, 63.3) that zone_pieces and the router
    call whole. It is to be explained (the items, the joining piece, and whether pb32b has it too) before rr2.
- **The router and KiCad join copper differently; a KiCad rail gate is added; suspect counts are marked
  (coordinator, 2026-12-13 04:51 by `date`).**
  - **The finding (agent 24):** the router, zone_pieces and laycheck join copper by geometric overlap; KiCad joins
    only through anchors (pad centres, via centres, track ends). nr4b's router via at C738.1 grazes the planned
    +2V5_CML In2 row by 0.0015 mm². All our tools call it whole, and KiCad's DRC (and the finish) calls it open.
  - **Gate:** tools/rc3/kicad_rails.py, KiCad's DRC on the run-rules fill, FAIL on any rail net ("+*", ISNS_*, the
    heater nets) with unconnected items. It is the 7th gate in plan_gates.sh. End to end on a pb32b alias: PASS (0
    rail nets), and every other line identical. Planned rows that join existing copper end on its anchor.
  - **kicad_pieces --refill** now refuses to run without the run's .kicad_pro and .kicad_dru beside it. A run's
    rails.kicad_pcb has neither, and refilling it under KiCad's defaults draws pours back by mm and invents links.
  - **Suspect counts (rails boards refilled under default rules). None is in a ledger row:**
    - agent 24: nr3's "+2V5_CML 2", and nr4a/nr4b's kpieces files with the +2V5_CML item at (48.4, 63.3);
    - agent 23 (AGENT23_STATE.md): t3, pb17-19's +2V5_CML link, t106, t107, pb21, t112, pb23-24, pt2/pt9/pt10, pb26,
      pk3/pk3b, and "KiCad pieces 100/204 (pb31), 98/202 (pb32b)" as quoted in the g10.7b entry above.
    - Seed, campaign, rework and finish counts were all made on boards with their rules, and they stand.
- **Long signals stay off In2; D403-A folds on In3 and B; D402-K goes to the router (coordinator, 2026-12-13 05:23 by `date`).**
  - **nt3 shows the harm:** the LED legs planned on In2 lay on the supplies' In2 feeds. +3V3_PLL went 1.30 to 2.05 %,
    and +3V3 to 3.80 %.
  - **Standing rule for both lines:** no long signal run on In2 where a supply's In2 feed can go.
  - **The band at y 60-75 has exactly one long-signal lane on F, B and In3 across the whole board:** In3 at x 8.1,
    beside TH201 N's strip.
    - D403-A takes it: 112.7 mm, 5 vias, no In2, laycheck 0 of 31, with TH201's pair_bar still passing. Its 12 mm
      beside FF_NTC_A_N is a static or few-Hz LED drive, under a microvolt into 10 nF.
    - D402-K has no In2-free path, so it is left to the router, which closed it on 2 of 3 g9 seeds.
  - **Moving the LEDs** (they sit at y 19 for the cover and bring-up; the pMCU is at y 114) is weighed only if
    D402-K is still open after the finish.
  - **nt2** (TH201's three tracks with U712's +3V3_RF tie, on nr2's base) meets (a) and (c). Its +3V3_RF and +3V3
    drops moved with the rails order; rr3, on the rails of record, judges (b).
- **9f's seed campaigns end; release-line seeds run on revision 10; the In2 rule's one exception (coordinator, 2026-12-13 05:41 by
  `date`).**
  - **The g9 seeds on g10.9a** ended at 8/9, 12/13, 8/9 and 8/9 nets/links, no better than g7 (7-9). The FF_NTC pair
    was open on all four, because 9f doesn't plan TH201.
    - No g10.10 is launched. The plan file g109/plan_g1010.json is kept for the record.
  - **The release line's measure for the 12-14 check:** a 4-seed full-route campaign on rr4 (revision 10 on the
    rails of record, with TH201's legs, D403-A and U750's planned +3V3 feed). It runs once rr4 passes its 7 gates,
    pll_test, and +3V3 ≤ 2.7 % at every load. Agent 23 runs it; agent 24 owns the line.
  - **The In2 rule's exception:** a long signal may use In2 only where no F/B/In3 path exists, and only if every
    supply load whose feed it displaces passes dc. TH201's N leg (17 mm of In2 along y 74-77; no In2-free path in
    x 0-60, y 50-95) is judged on rr4 at U414, C430, U206.27 and U750.
- **rr2 passes everything but HEAT1_I; rr3 fails +3V3 at U750 and U206.27; rr4 and rr4b are in test (coordinator,
  2026-12-13 06:31 by `date`).**
  - **rr2** (revision 10 on nr4a's rails of record):
    - 0 refused; HEAT1_I the only rail in pieces (kicad_rails too).
    - sealed 0 of 12; zone_pieces 0 FAIL; heater_tj and thermal PASS.
    - pll_test: +3V3_PLL 0.721 %, +3V3_RF 0.864 % at U104.
    - +3V3 worst 2.458 % (U750). INJ1 at 33.1 ps.
  - **rr3** (rr2 + TH201's legs): the same gates, but +3V3 fails at U750 (2.974 %) and U206.27 (2.805 %). TH201's N
    leg on In2 walls U206's +3V3 piece off its feed, so the router feeds it through U750's thin chain.
  - **In test:**
    - rr4 = rr3 + U750's planned feed + D403-A.
    - rr4b (agent 23, in parallel) = rr4 + a planned 4.9 mm In2 tie for U206 + the N leg re-routed south of U206's
      piece (56 mm, 4 vias, 12 mm of In2).
    - If both pass, rr4b is the seed base.
  - **Pass bar for the seed release:**
    - the 7 gates matching rr2's;
    - pll_test with +3V3_PLL and +3V3_RF ≤ 1 % at every load;
    - +3V3 ≤ 2.7 % at every load (build/rc3/a24s/dc_probe.py adds U414, C430.1 and U206.27).
  - **HEAT1_I, if ep4 fails it:** plan its B crossing of P2C_CLK at y ≈ 59.4 at a stage before the router copper it
    displaces (a GND via, +2V5_CML's via and B rows, G1_BP's F stretch, all in the east box's unfrozen area). This
    is ordinary planning, checked by G1_BP whole and meeting its fast-net rules, cavity, zone_pieces and kicad_rails.
- **ep4: Q501-G whole, HEAT1_I not; rr4 fixes +3V3; hx1 tests HEAT1_I's planned crossing (coordinator, 2026-12-13 06:47 by
  `date`).**
  - **ep4** (the east nets after the rails on rr3, without the east box's keep-out):
    - Q501-G is whole: 26.1 mm, 4 vias, crossing P2C_CLK on B at y 60.0. It is planned as rows in hx2.
    - THERM_N, S_TRIG, PPS_3V3, S_RX_SEL, S_ALERT_N and TX_EN_3V3 are whole.
    - HEAT1_I stays in pieces through all 24 rounds.
  - **rr4** (rr3 + U750's feed + D403-A): +3V3 at every load ≤ 1.82 % (U750 1.82, U206.27 1.75).
    - +3V3_RF at U104 is 1.50 % on the plan board, because the router dropped rr3d's in-box +3V3_RF link. If
      pll_test confirms, that link is frozen as "+3V3_RF east link r10".
  - **hx1:** HEAT1_I's B crossing of P2C_CLK at y about 58.2, planned at the local stage (20.2 mm, 0 vias). It
    displaces only router GND and +2V5_CML copper. G1_BP's F stretch is lane 1's planned bias skeleton and is
    untouched.
  - **For hx2:** the row ends on the east via's centre (not 0.206 mm off it). If INJ1_P's 0.472 mm against the strict
    0.5 cannot be met, it is a listed exception: INJ1 is a filtered dither, HEAT1_I a 10 Hz sense line, and the via
    already sits 0.195 mm from INJ1_P.
  - **hx2** = the seed base candidate with the crossing, Q501-G's rows and the +3V3_RF east link. The bar is rr2's,
    with every rail whole. If it passes, it becomes the seed base.
- **HEAT1_I: RX1's via pair moves 0.5-0.6 mm so HEAT1_I's B link can be planned (coordinator, 2026-12-13 06:55 by `date`).**
  - **hx1 was void:** its entry had no "net" key, so lay_slow refused it. On lay_slow's own model (pad boxes, the
    run's pour bans) the crossing is refused anyway: 0.177 mm to Q501.2's tab box against 0.275, and rows inside
    Q501-D's B drain pour.
  - **Walls report on lay_slow's model:** HEAT1_I's west piece (Q501.3, R505.1, B only) has no exit with:
    - every wall fixed;
    - slow rows nudged ≤ 0.5 mm or crossed;
    - router copper movable;
    - an In2 hop.
  - **The cheapest opening:** a 24.2 mm B link with 0 vias, crossing P2C_CLK at y about 59.3-59.6. It crosses no
    pour, keep-out or plan row, but needs RX1's via pair at (58.3, 60.1) moved about 0.5 mm.
  - **Ruling: option (i), revision 10 only (in r10_gen).** Conditions:
    - RX1's intra-pair skew within ±0.5 ps, with its fast rules met;
    - the GND return vias within 1 mm, and no new cavity mode;
    - the owed EM run covers the move if it is inside an EM window;
    - HEAT1_I whole by kicad_rails, its link ending on anchors.
  - **Rejected:** (ii), the sense line through the heater drain pour beside the tab, unless (i) fails. (iii), leaving
    HEAT1_I to the finish.
  - laycheck is to refuse plan entries without a "net" key.
- **The pause round's results, and Tuesday's direction (coordinator, 2026-12-13 07:49 by `date`).**
  - **rr4** (rr3 + U750's feed + D403-A): +3V3 ≤ 1.82 % at every load. pll_test fails:
    - +3V3_RF 1.501 % at U104, because the router lost rr3d's in-box RF link;
    - +3V3_PLL 1.028 %, because U750's In2 feed wraps the PLL trunk's end over Q504-D's via-blocking pour.
  - **rr4b** (rr4 + U206's tie + TH201's N leg moved south): the same 7 gates. +3V3 ≤ 1.82 %. +3V3_RF 1.501 % FAIL,
    +3V3_PLL 0.990 %.
  - **hx2** (rr4b + Q501-G's link + the frozen RF east link): 0 refused, but +3V3 in pieces. The RF link took the
    east-box path that rr4b's +5V used to the lane-0 bias block (R757/R758). +5V then went down the west edge, into
    U750's +3V3 corridor. rr4c (rr4b + the RF link only) shows the same.
  - **Designed, not built:** the +3V3_PLL west link v6 (In2 0.6 mm to a via at (2.2, 63.8), then F 0.8 mm), with
    U750's feed reshaped round it (0.300 mm edge to edge).
  - **laycheck's blind spot:** new rows in one --rows file are not checked against each other. The first v6 draft
    passed at 0.100 mm edge to edge. Fixing that comes first on Tuesday.
  - **Tuesday's direction:** the corridor boxes' slow nets are now planned (TH201, D403-A, U505, Q501-G, with
    HEAT1_I approved). So freeze every rail inside the boxes too:
    - from a board where they are whole (rr4b), plus rr3d's RF east link, reconciled with each other;
    - then add PLL link v6, U750's feed v3, and the RX1 move with HEAT1_I's link, all as rows;
    - then the router routes signals only.
    - The seeds run on the first such board that passes every bar.
  - **EM lane-1 singles on f5:** dropping P2C_CLK_N, ISNS_RF, Net-(R508-Pad2) or F9PB_3V3 alone leaves about 49.5 dB
    at L1. ISNS_CML alone gives 70.5 dB (the bar is 71.3). Three singles are still running.
- **EM lane-1 singles on f5 finished: ISNS_CML is the one sense net that moves isolation (coordinator, 2026-12-13 07:55 by
  `date`).**
  - C301.1 to FL801.1 at L1 (stock 47.1 dB, bar 71.3):
    - with ISNS_CML dropped, 70.5 dB;
    - with ISNS_RF, Net-(R508-Pad2), F9PB_3V3, P2C_CLK_N, P2C_CLK_P, S_ALERT_N or TX_EN_3V3 dropped, 49.5-50.3 dB.
    - S_TRIG earlier gave 77.4 dB.
  - **Tuesday:**
    - map ISNS_CML and S_TRIG against lane 1's path on rr4b;
    - run the lane-1 EM box on the release base once its rails are frozen;
    - if it is short, plan ISNS_CML (and S_TRIG) clear of lane 1 as part of the frozen rails.
    - The four unrun singles (R509 and R510 pads, C401 pad, VIO) run only if that still falls short.
- **hx2's result, and agent 24 paused (coordinator, 2026-12-13 08:11 by `date`).**
  - **hx2** (rr4b + Q501-G's link + the frozen RF east link): 0 refused.
    - Q501-G is whole. +3V3_RF passes pll_test at 0.881 % (rr4 had 1.501 %), so the RF link works.
    - +3V3 is in pieces (the RF link displaces +5V's bias feed into U750's +3V3 corridor).
    - +3V3_PLL fails pll_test at 1.166 %.
    - Not a seed base. Tuesday's direction (freeze every in-box rail, then the PLL link v6, U750 feed v3, and HEAT1_I
      as rows) addresses all three.
  - **Agent 24's state for the restart** is build/rc3/a24s/STATE.md. Its runs are pruned to the keep-list, and no
    process of its own is left on bell.
- **Resumed after the owner's pause; the 3-day check (due 12-14) fails its bar (coordinator, 2026-12-15 14:01 by `date`).**
  - **The bar:** a 9f board at ≤ 1 net in pieces.
  - **The ledger:**
    - zt has held at 3 nets since 12-11 17:00.
    - 9f's best is 4 (d3s195 and g3f, 12-11/12). Fresh full routes on the newer plans ended at 7-12.
    - Revision 10, the release, last had a full route at f9 (13). Since then its plan has gained the fixes that would
      have killed the board: the split +2V5_CML pour, the sealed pads, the KiCad graze, the TH201 and LED legs, U505,
      Q501-G and the frozen rails. But no full route has measured it.
  - **What follows:**
    1. Agent 24 builds fr1: every rail frozen, including inside the corridor boxes, from rr4b, plus the RF east link,
       PLL link v6 and U750 feed v3.
    2. fr2 adds the RX1 via-pair move and HEAT1_I's link (agent 23's rows).
    3. The 4 r10 seeds run on fr2 (or fr1). They are the release line's measure.
    4. In parallel, agent 23's moves study (analysis only): the smallest set of part moves on 10f6 that opens a second
       long-signal lane across the y 60-75 band, with costs.
    5. If fr2's seeds do not reach ≤ 3 nets and the moves study offers no cheap opening, 8 layers goes to the owner,
       with costs.
  - **rr4c's pll_test:** +3V3_RF 0.882 % PASS, +3V3_PLL 1.191 % FAIL, +3V3 in pieces, as hx2.
- **The likely lane-1 GNSS leak: G1_SP is hugged by S_TRIG and ISNS_CML; GNSS lines get a clearance rule
  (coordinator, 2026-12-15 14:27 by `date`).**
  - **Agent 23's map on rr4b:** G1_SP, the splitter-to-C801 GNSS line on F at around -130 dBm, runs 0.18 mm edge
    from S_TRIG's planned F rows for 18.1 mm, and 0.25 mm from ISNS_CML's router copper for 13.8 mm. That matches the
    EM singles: dropping S_TRIG gives 77.4 dB, dropping ISNS_CML 70.5 dB, against stock 47.1 and the bar 71.3.
  - **Ruling:**
    - re-plan S_TRIG's F stretch, and plan ISNS_CML's in-window route, ≥ 1.0 mm edge from G1_SP/G1_N1. A GND guard
      with stitching vias where 1.0 mm won't fit.
    - S_TRIG's In3 run moves ≥ 0.6 mm off TX1 if it fits.
    - All of this goes in fr2, and the lane-1 EM box runs on fr2.
    - The GNSS nets get a router clearance rule (≥ 1.0 mm edge from any other signal on the same layer; revision 10
      only, behind a flag, byte-identical off), and every planned row near them is checked by the same rule.
  - **RX1 via-pair move for HEAT1_I:** the only site that clears HEAT1_I's B link is the vertical pair at (57.2, 59.8).
    Its skew is -0.3 ps (it passes), but RX1_P has no GND return via within 1 mm. Agent 23 is opening one by moving
    S_RX_SEL's In3 row to y 61.6 and steering RX1's F fan-out away. If that fails it reports. No waiver.
  - **Open:** pair_skew's "loopback 1 + RX1" sum reads +14.6 ps against 5.3 on the baseline. Whether 9f (pb32b) and f5
    show it too decides whether revision 10 caused it.
- **pair_skew's loopback/sampler sums on plan-test boards are artifacts (coordinator, 2026-12-15 14:29 by `date`).**
  - Lane 1's +14.6 ps (lane-server board) and lane 0's -26.6 ps (pllt_pb32b) come from boards with no main route and
    no tune step. The follower walks unfinished fan-outs, and the loop lines are untuned.
  - On fully routed, finished boards, all four sums pass, with 0 of 26 over the limit:
    - g3f 17_clock: lane 0 +0.3 / +0.9 ps, lane 1 +0.3 / -0.0 ps;
    - zt8a 15_fields: lane 0 +0.3 / +0.9 ps, lane 1 -2.2 / -1.0 ps.
  - pair_skew is judged only on finished boards (mfg's --gate).
- **fr1 launched (every rail frozen); the GNSS clearance rule and its scope (coordinator, 2026-12-15 14:37 by `date`).**
  - **fr1** (gen_fr1, plan 05fb1f171c26) = rr4b plus:
    - 178 in-box rail rows cut from rr4b's rails board (+5V 82, +3V3_RF 27, +3V3 25, +2V5_CML 19, two heater nets);
    - the +3V3_RF east link v3, re-drawn round rr4b's frozen +5V, which costs moving Q501-G's via to (79.1, 62.55);
    - the +3V3_PLL west link v6, and U750's feed v3.
    - hx2's Q501-G link is left out (it blocks the RF link v3), so fr2's full route shows whether Q501-G routes.
    - laycheck (with the new rows checked against each other): only the S_RX_SEL WATCH via.
  - **The GNSS RF nets were in no clearance list on revision 10:** the RF netclass is 0.15 mm, and HALO_POD covered
    only four named nets.
    - New DRONECHIRP_HALO_GNSS (gen/routing.py, off by default): GNSS RF tracks stand 1.0 mm edge off any other
      net's routing on the same layer.
    - It needs a byte-identical flag-off identity test before fr2 uses it.
    - tools/rc3/gnss_clear.py checks planned rows against the same rule.
  - **Scope:**
    - Signals and signal vias keep ≥ 1.0 mm edge from GNSS RF tracks, except at pins. fr2 fixes S_TRIG,
      ISNS_CML, Net-(R521-Pad2), TX_EN_3V3 and the lane-0 vias.
    - Rails are covered too, unless that lane's EM box meets its bar with ≥ 6 dB margin. +3V3_PLL's 0.8 mm F run at
      0.255 mm beside G0_SP for 12 mm is judged by lane 0's EM box on fr2.
- **HEAT1_I on fr1, the RX1 move, and C482 off its placement rule (coordinator, 2026-12-15 14:48 by `date`).**
  - **HEAT1_I:** on fr1's frozen model (every rail and pairs item hard), net_astar finds no link on any layer set. A
    24.5 mm B link (one via, one In2 hop) exists if three gen-laid GND items move: via (62.2,59.3), C381.2's B tie, and
    via (70.95,58.45).
    - Ruling: authorized, revision 10 only, through r10_gen, behind its flag, with a byte-identical identity test.
    - Each item keeps its role: return vias stay within 1 mm of the signal via they serve, C381.2 keeps (65.5,60.3),
      U301's EP via count is kept, and no new cavity mode.
    - Agent 23 first tests the link with RX1 left at its baseline (58.3,60.1).
  - **RX1:** at the only site that clears the link, (57.2,59.8), RX1_P has no GND return via within 0.85 mm (31 lane
    tables). If the link still needs that move, there is no waiver: it goes first in the moves study (Q501 or C381).
    The heat-line In2 hop is withdrawn: laycheck refused both of its vias.
  - **C482 misses its placement rule on every board:**
    - gen/rc3_place.py asks C482 (U406's second 10 µF on OUT) within 2.5 mm of C418.
    - On f5, rr4b and g3f's finished board it sits on B at (63.06,30.42), 8.7 mm from C418 at (62.73,21.75).
    - The router reached it by about 140 mm, and that is the ISNS_CML run beside G1_SP.
    - Ruling: move it to meet its rule on revision 10 (move_check), in fr2. Agent 23 audits every rule in
      rc3_place.py against 10f6 for other parts that drifted.
  - **Seeds 301-302 run on fr1 if it passes its bar,** without waiting for fr2. Seeds 303-304 go on fr2.
- **HEAT1_I needs RX1 moved; S_TRIG re-planned off G1_SP; the placement-rule audit (coordinator, 2026-12-15 14:52 by `date`).**
  - **HEAT1_I:** with RX1 at its baseline, there is no link even with the three GND items moved. The only path
    displaces RX1's vias and return vias, and RX1_P has no GND via at the move site. So HEAT1_I goes first in the
    moves study (Q501 or C381), and the r10_gen GND change waits for it.
  - **S_TRIG:** entry "S_TRIG lane-1 r10" (76 rows, 63.1 mm, 7 vias) replaces 16 rows. F runs ≥ 1.48 mm from G1 and
    ≥ 2.05 mm from TX1. laycheck against fr1: 0 refused, 0 bans, 0 crossed. gnss_clear clean. It goes in fr2.
  - **Audit of rc3_place.py's 113 NEAR rows against 10f6:** only C482 is over its reach (7.98 mm pad to pad against
    2.5).
    - The cold-end grow (grow.py, +6 mm below y 23.5) moved C482 but not C418, the same drift LAYOUT.md's 9e fix
      records for C429, and nothing caught it.
    - Three face mismatches (C436, C442, C541) are recorded deliberate moves, so the table gets updated.
    - Anchors: all 7 differences are recorded moves.
  - **Ruling:**
    - near_audit becomes a standing check on every placement change.
    - checks.py's decoupling rule gains the ISNS_ nets (the LDO OUT before each shunt) at 3.0 mm. Today the TPS7A94
      OUT caps C412, C415 and C418 sit 4.3-6.0 mm from their OUT pins, uncovered by any rule.
    - Placement 10f7 = C482 plus whichever OUT caps fit within 3.0 mm, with move_check.
- **The GNSS clearance rule refined: runs and point approaches (coordinator, 2026-12-15 14:56 by `date`).**
  - **Why:** "1.0 mm, no exceptions" was the wrong shape. Taken literally, lane 0's right bridge has no legal layer
    change (agent 24's A*: no TX_EN_3V3 link). And the lane-1 leak it was written for came from long parallel runs
    (S_TRIG 18 mm, ISNS_CML 14 mm) acting as bridging conductors, not from points.
  - **The rule:**
    - (a) **Runs:** another net's track within 1.0 mm edge of a GNSS RF track for more than 1.0 mm of length on the
      same layer is out. The router halo, DRONECHIRP_HALO_GNSS, stays at 1.0 mm.
    - (b) **Point approaches:** vias, track ends, and runs of 1.0 mm or less keep ≥ 0.5 mm edge from GNSS tracks and
      vias.
    - (c) **Rails and DC heater-chain nets** (R510-Pad2, R521-Pad2) are allowed only with ≥ 6 dB margin in that lane's
      EM box.
    - (d) The lane EM boxes on the release board are the final judge both ways.
  - **What it means for fr2:** the 0.23-0.33 mm vias move; the 0.8-0.98 mm vias stand; the F approaches at 0.68-0.98 mm
    move only if longer than 1.0 mm. Lane 0's EM box runs first on a seed-301 board from fr1.
  - **G1_VT is confirmed fine:** U810's termination centre tap, 1.88 V DC, C822 at the node.
- **Placement 10f7 is taken: the four LDO OUT caps within 3.0 mm, with near_audit and the ISNS decoupling gate
  (coordinator, 2026-12-15 15:03 by `date`).**
  - **The moves (only these differ from 10f6):**
    - C418: F → B (60.28,19.10), 2.71 mm from U406.9.
    - C482: B (63.06,30.43) → F (61.70,19.80), 2.89 mm from U406.9 and 2.20 from C418 (its NEAR rule).
    - C415: F → B (55.57,18.20), 2.16 mm from U405.9.
    - C412: F → F (45.77,14.10), 2.40 mm from U404.9.
    - C418 and C415 change face, because the F side by the OUT pins is full. A via costs less inductance than the
      4.8-5.5 mm of F they had.
  - **Checks:** place_holes 0 failures; move_check clear apart from router copper, which gets re-laid.
  - **checks.py's decoupling rule** now gates each ISNS_ net's power-out pin at 3.0 mm:
    - g3f and 10f6 FAIL on the same four caps (C482 13.4 mm, C418 5.5, C415 4.8, C412 4.8);
    - 10f7 PASS, 0 over.
  - **tools/rc3/near_audit.py** gates NEAR reach and face, and the NTC rule, on every placement change:
    - 10f6: C482 only. 8f_g6 also catches the grow's C429.
    - 10f7: PASS, 0 of 113.
  - **gen/rc3_place.py:** the C436/C442/C541 rows now read the faces their recorded moves chose. Builds read the
    placement JSON, so only code_md5 changes.
  - **Follow-ups:**
    - the planned ISNS_PLL and ISNS_RF rows on the old cap pads move with the caps (agent 23 drafts them);
    - U406's NR/SS route (U406.7 to C419) loses its F path under C482's new spot, so it gets planned as a short row.
  - fr1 stays on 10f6 (seeds 301-302). fr2 moves to 10f7 (seeds 303-304). fr1's decoupling FAIL on those four caps
    is known and doesn't count against its bar.
- **DRONECHIRP_HALO_GNSS passes its identity test; fr1's plan test (coordinator, 2026-12-15 15:05 by `date`).**
  - **Identity, flag unset:** idgA (gen_rr4b) and idgB (+ halo_gnss_patch) after the rails:
    - rails.kicad_pcb byte-identical (ed412fd3a879);
    - bans.npz's 16 arrays equal;
    - hardware/ 0 files differ;
    - run.log differs only in run names and one ">15 s" timing print.
    - Seeds 301-302 on fr1 run with the flag set (gen_fr1g, plan 05fb1f171c26).
  - **fr1's plan test:** 4339 main + 150 early + 118 local laid, 0 refused; rails in pieces HEAT1_I only. Its chain
    is still running.
  - **gnss_clear.py implements the refined rule** (runs, points, RAIL(EM)).
    - Fix set 1 for fr2 clears seven point and run items.
    - Open: SZG_SCL's west via, TX_EN_3V3 in both lanes (lane 1's frees up with 10f7's C482 move), and C401-Pad1's
      new line against a GND via.
    - G1_INJP's In3 at 0.288 mm from G1_D's via stands: it is the lane's own injection path, and the EM box judges it.
- **Placement 10f7c for fr2: the LDO OUT and NR/SS caps; C413 is the one open item (coordinator, 2026-12-15 15:18 by `date`).**
  - **Why 10f7 was replaced:** 10f7's C482 F spot closed U406's NR/SS corridor.
  - **10f7c** = 10f7 plus these moves:

    | Part | New position | Result |
    |---|---|---|
    | C418 | F (59.58,13.80) | 2.70 mm from U406.9, same face, no via |
    | C482 | B (59.88,15.60) | under the OUT pins |
    | C419 | F (61.68,19.80) | 2.07 mm from U406.7 (was 7.42) |
    | R418 | under C419 | follows its NEAR row |
    | C416 | B (52.97,15.00) | 2.52 mm from U405.7 (was 4.97) |

  - **New NEAR rows in gen/rc3_place.py:** each TPS7A94's NR/SS cap within 3.0 mm of its NR/SS pin.
    - NR/SS is the reference-noise node, high impedance.
    - near_audit: 116 measured, 1 over. decoupling PASS. move_check: router copper only.
  - **NR/SS U406's planned route:** 3.3 mm, 1 via.
  - **C413 (U404, +3V3_PLL) open at 4.97 mm:** every spot within 3.0 mm is walled by R414's pads and two frozen
    +3V3_HEAT vias.
    - It is open, not waived. U404 feeds the LMX2572, so it is the most important of the three.
    - Agent 23 tries R414 about 1 mm east (move_check). If that is clean, 10f7d replaces 10f7c before fr2 launches.
      Otherwise it goes in the moves study.
- **Placement 10f7d for fr2: C413 within 3.0 mm, so near_audit is clean (coordinator, 2026-12-15 15:25 by `date`).**
  - 10f7d = 10f7c plus two moves:
    - R414 (U405's FB_PG resistor to GND): 0.75 mm to F (49.34,18.20) rot 270, 0.95 mm from U405.5.
    - C413: F (47.97,17.30), 1.79 mm from U404.7 (was 4.97), with a 1.0 mm GND tie to U404.6.
  - **Checks:**
    - place_holes 0; move_check: router copper only;
    - near_audit PASS, 0 of 116; decoupling PASS;
    - net_astar finds every NR/SS and FB link on F.
    - U405's FB_PG link from R413 grows 2.4 mm to 9.1 mm, inside the LDO block with no switching neighbour.
  - **Row:** "NR/SS U404 r10 10f7d" is F 4.0 mm, 0 vias, 0.55 mm off ISNS_PLL's via. laycheck 0 of 23, gnss_clear
    none.
  - fr2 is built on 10f7d.
  - **HEAT1_I:** searches to every point of its east piece also find no link. The moves study is next, with a
    pocket-and-walls report.
- **fr1 passes the plan-test bar: the first revision-10 base with every rail frozen (coordinator, 2026-12-15 15:32 by `date`).**
  - **Results** (placement 10f6, plan 05fb1f171c26):
    - 150/118/4339 laid, 0 refused; rails in pieces HEAT1_I only.
    - Gates as rr2: gates_planned 6 of 9 FAIL, the same set; pdn 14/52 against rr2's 16; cavity 4 modes.
    - heater_tj, thermal, sealed and zone_pieces PASS.
    - INJ1 +33.1 ps (≤ 45).
    - pll_test PASS: +3V3_PLL 0.745 %, +3V3_RF 0.662 % (U104 included), +2V5_CML 0.123 %.
    - dc_probe +3V3 ≤ 1.838 % at every load.
  - **Seeds 301-302 on fr1** run with DRONECHIRP_HALO_GNSS=1 as cores allow. Bell is held at about 30 of 32 by
    other projects' simulations.
  - **fr2a** (10f7d; S_TRIG lane-1, the moved ISNS rows, both NR/SS rows, GNSS fix set 1) is waiting for cores.
    Seeds 303-304 run on it if it passes, without waiting for HEAT1_I, which needs a part move (fr3).
  - **Lane 0's right bridge** (TX_EN_3V3 1.1 mm at 0.475) and SZG_SCL's west via (0.33) have no legal re-plan within
    the frozen rails. The lane-0 EM box on seed 301 judges them, with drop-net variants (TX_EN_3V3, +3V3_PLL, R521,
    R510, SZG_SCL). If +3V3_PLL must move, TX_EN is re-planned with it.
- **HEAT1_I: a link with no part moves and RX1 untouched (route "N") (coordinator, 2026-12-15 16:04 by `date`).**
  - **Agent 23's walls report:** HEAT1_I's west piece is shut in a pocket (B x 53-62.6, y 59.2-68.8). Its walls are
    Q501's pads, P2C_CLK_P's In3 diagonal, C137, L390/R390, the +5V_HEAT trunk, the INJ1/G1_INJP vias, C401-Pad1's via
    and run, and the pre-main GND vias.
  - **Priced-wall searches:**
    - Without RF walls, every search went on F between T301's pins (lane 1's ETC1-1-13 balun). That is out: RF parts
      and their pin gaps are hard walls.
    - With RF walls and a 10x cost within 1 mm of fast copper, two families appeared.
    - **S:** through R390 (lane 1's bias-choke damping). Rejected: it means re-forming the RF bias tee.
    - **N:** 19.7 mm, 3 vias, F/B/In3, no part move.
      - Route: from R505.1, In3 north at x 61.7, then B east between +3V3_RF's east link and the +2V5_CML heat line,
        then to the east piece's via (70.9,61.5).
      - It displaces C381.2's GND tie, GND via (70.95,58.45) and one router GND via. Net-(C401-Pad1)'s tail shifts
        0.3-0.4 mm.
      - Earlier searches missed it because they held either the slow rows or the GND hard, never both relaxed.
  - **Ruling:** draft N as rows on fr2a/pp7d (10f7d).
    - The GND items keep their roles, with no new cavity mode.
    - No grazes: real clearance in laycheck.
    - The C401-Pad1 shift passes gnss_clear on top of fr2a's version.
    - fr3 = fr2a + N must show every rail whole. Seeds on fr3 if it passes.
- **fr2a (10f7d) refuses 36 rows in the LDO block: placement changes are checked on their own pairs board
  (coordinator, 2026-12-15 16:32 by `date`).**
  - **The problem:** fr2a laid 36 refusals in x 42-67, y 8-30; fr1 had none.
    - The refused rows: rails-of-record hops (+3V3 and +5V by C412, +3V3_RF's In3 by C415), signal rows (the F9P
      PPS/I2C rows, S_ALERT_N, SNS_CML, VIO's via, +3V3_HEAT's planned via) and agent 23's new ISNS_RF and NR/SS rows.
    - Every one hits copper that came with 10f7d's moved caps: their pads, gen-laid GND ties and fan-out vias.
  - **Cause:** the 10f7 model was fr1's pairs board with the caps carried over, and none of their gen-laid copper.
    So laycheck passed rows that the real board refuses.
  - **Ruling:**
    - Keep 10f7d (the LDO OUT and NR/SS caps are a real fix).
    - On pp7d, the pairs stop built from 10f7d, agent 24 re-plans the refused rails and agent 23 re-plans its rows,
      the block's signal rows and HEAT1_I's N set. That build is fr2b.
    - fr2a is stopped; it fails the bar either way.
    - **New rule:** a placement change is laycheck'd only on a pairs-stage board built from that placement, never on
      an older board with parts carried over. A placement candidate gets a pp run before it's installed for a build.
  - **HEAT1_I's N set** shares its B corridor with S_RX_SEL's U812 leg; the corridor holds one track. The candidates
    are (a) a three-net chain with S_RX_SEL on In3 and SNS_SCL re-planned north, or a local narrowing of the
    +2V5_CML heat line, which has about 8x DC margin. Whichever touches fewer nets and passes every check wins.
- **Decoupling is judged by copper path, not centre distance; HEAT1_I's corridor holds one net (coordinator, 2026-12-15 16:39 by `date`).**
  - **The C415 problem:** on pp7d, C415's shortest legal link from U405's OUT is 14.3 mm, and the router's own join is
    long too. Moving C415 to 2.16 mm centre to centre made its path worse than 10f6's 4.8 mm F trace.
    - **Ruling:** each cap moved in 10f7d needs a planned link of ≤ 4 mm of copper path (vias counted), no longer than
      its 10f6 path. A cap that fails goes back to its 10f6 spot, through a pp run before install.
    - checks.py's decoupling rule gains a copper-path measure on finished boards.
  - **+3V3_HEAT's trunk** keeps one via at (47.8,19.1) if dc and the heater gates pass; otherwise gen re-routes
    C413.2's tie.
  - **HEAT1_I's corridor:** neither the three-net chain nor narrowing the heat line fits both HEAT1_I and S_RX_SEL's U812
    leg. The heat line carries no load current, so its width is free, but it isn't the pinch. The pinches are:
    - the west mouth, R507.1 to C381.2, at 0.95 mm;
    - C381's supply via against lane 1's TX1_P.
    - Next, priced on pp7d: (iv) S_RX_SEL's leg joins its net the long way round (about 35 mm, static line,
      re-planning two slow vias) or (i) C381 moved. (iv) is expected to win because it leaves lane 1 untouched.
- **The moved caps' copper paths: all seven ≤ 4 mm and shorter than 10f6; the path gate is by low-noise rail (coordinator,
  2026-12-15 17:03 by `date`).**
  - **Path, pin pad edge to cap pad edge (mm/vias), 10f7d against 10f6:**

    | Cap | 10f7d | 10f6 |
    |---|---|---|
    | C412 | 1.77/0 | 5.75 |
    | C413 | 1.15/0 | 6.21 |
    | C415 | 2.59/1 | 5.57 |
    | C416 | 2.76/1 | 7.53 |
    | C418 | 1.78/0 | 9.55 |
    | C482 | 0.60/1 | 119.17 |
    | C419 | 1.76/0 | 8.57 |

  - **C415's 14 mm on pp7d was build order:** U405's local NR/SS route and R417.2's GND fan-out via walled the OUT pins
    before main.
    - Fix: three local-stage entries (ISNS_RF to C415, NR/SS U405 to C416/R415, and R417.2's GND tie to U405.6).
    - Cost: R415's path grows 4.4 to 5.3 mm.
  - **+3V3_HEAT** keeps one trunk via at (47.8,19.1): dc, heater_tj (Q504 115.5 °C) and the thermal gate PASS.
  - **checks.py's decoupling copper-path measure** finds 16 pins over 4.0 mm on fr1's finished board.
    - The gate is set by rail: at 4.0 mm for the low-noise rails (+3V3_PLL, +3V3_RF, +2V5_CML), the ISNS_ OUT pins and
      the NR/SS nets. Every other rail is reported, worst first.
    - Centre distance alone had passed C415 at 84 mm of path on fr2a.
- **The thermal and heater gates read the RC2.1 netlist on revision-10 boards (coordinator, 2026-12-15 17:33 by `date`).**
  - **Agent 24's audit:** these already read the run's own netlist: checks.py and rules_check (fill_planned copies it
    beside the planned board), plus kicad_rails, zone_pieces, sealed, laycheck, near_audit, dc_probe and pll_test's dc.
  - **These don't:**
    - sim/thermal.py, under heater_tj and thermal_gate, reads gen/board_info.NETLIST = hardware/checks/netlist.net. That
      is RC2.1: 824 parts, BCP56 heater passes, 2 Ω strings, 1 Ω sense. Revision 10 has 994 parts.
    - jitter reads the main tree's NR/SS refs and 9m's values (the LDO numbers agree).
    - So **every thermal and heater_tj PASS on a revision-10 board so far used RC2.1 part values**, fr1's included.
  - **Fix**, in four .new files, with defaults unchanged when the variable is unset:
    - DRONECHIRP_NETLIST is honoured by gen/board_info.py and sim/power_paths.py;
    - plan_gates.sh and gates.sh export the board's own netlist, and record its md5.
    - The files are tested end to end on fr1's planned board before install, and the corrected thermal and heater_tj
      results are recorded.
  - Also: a check run on a raw pairs or rails board (with no checks/ beside it) falls back to the main netlist. Checks
    on run boards are done on the filled planned copy.
  - make_release.py reads the main netlist by design; that is right once revision 10 is in hardware/.
- **HEAT1_I: neither (i) nor (iv) closes it; next a corridor via site or moving the west endpoint (coordinator,
  2026-12-15 17:35 by `date`).**
  - **(i) Moving C381 buys nothing.** With C381 and its via removed entirely, with or without R302.2's GND via, the
    corridor still takes only one of HEAT1_I and S_RX_SEL's U812 leg, in either order.
  - **(iv) S_RX_SEL the long way** (39.5 mm, 3 vias) takes the only In3 gap at x 61-67, y 43-47. That is the gap
    PPS_3V3's via hop and SNS_SCL U505's In3 run need, and neither has a route back. The reverse order fails the same
    way.
  - **Next, analysis only:**
    1. A corridor via site: move the F part that blocks a mid-corridor via, so one net drops to In3 under the corridor.
    2. Move HEAT1_I's west endpoint out of the pocket: R505's sense pin, keeping Kelvin sensing, its loop with Q501,
       heater_tj and thermal.
    3. A 0 Ω SMT jumper only as the last resort, because it changes the revision-10 netlist.
  - **Found on the way:** C381 decouples R301's +2V5_CML bias over 5.19 mm with 2 vias, against 1.2-2.1 mm for lane
    0's equivalents. A short B tie, C381.1 to R301.1's via, goes in fr3.
- **The netlist fix is installed: thermal and heater_tj still PASS on fr1 with revision 10's real values (coordinator,
  2026-12-15 17:44 by `date`).**
  - **Test:** agent 24 ran plan_gates with the four files on fr1 under an alias (scratch tree) and compared every
    gate.
    - The fill, sealed, zone_pieces and kicad_rails lines are identical.
    - heater_tj's tj.txt is identical.
    - thermal's gated numbers are identical (P2f 2.52 of 4.6 ps, Ls 0.0173 of 0.030 dB). Only ungated reported
      numbers moved: NTC A 74.46 °C against 74.50, and Lc 0.0263 dB against 0.0195.
    - jitter's JSON is byte-identical.
    - The one new checks FAIL is fr1's 10f6 placement under the copper-path decoupling gate (expected; 10f7d fixes it).
  - **Installed:** gen/board_info.py (DRONECHIRP_NETLIST), sim/power_paths.py, plan_gates.sh (exports the board's own
    netlist and records an md5 info row) and gates.sh.
  - **Other netlist readers:** sim/pi reads the board or the pi json, with shunt and ferrite values in cases_pod.py.
    The release tools read hardware/ by design.
- **HEAT1_I: no part-move or re-plan route re-links its neighbours, so a 0 Ω jumper site is priced; the C380/C381 ties
  are approved for fr3 (coordinator, 2026-12-15 18:05 by `date`).**
  - **Correction:** agent 23's HEAT1_I studies since 16:1x had also dropped Net-(C401-Pad1)'s and Net-(Q501-G)'s planned
    rows. With them kept, HEAT1_I's corridor route h8 has 8 of 21 rows refused.
  - **Item 1, a mid-corridor via site:** no single F part's move opens the corridor for a second net.
  - **Item 2, the west endpoint:** HEAT1_I's west piece (Q501.3, R505.1) sits in a ~10 x 9 mm box walled by:
    - Net-(C401-Pad1)'s descent over R505;
    - +5V_HEAT's loop;
    - the P2C and INJ1 copper;
    - PLL_SYSREFREQ and G1_INJN to the south.
  - **Every route found re-plans at least two other nets' planned copper, and none of them re-links.**
  - **Ruling:**
    - First rule out a part-free bridge under an existing non-RF passive's body.
    - Otherwise one 0603/0805 0 Ω on HEAT1_I's ADC side, with the shunt's Kelvin node untouched. HEAT1_I is a ~10 Hz
      sense line to U407.19's ADC through R506, carrying no load current.
    - The netlist change (rc3_10 to rc3_10b: schematic, ERC, frozen_hw) goes to agent 24 once the site is priced.
  - **fr3 ties:**
    - C381.1 to R301.1's via: 5.19 mm/2 vias becomes 1.85 mm/1 via.
    - C380: 6.68 mm becomes 1.10 mm.
    - Both laycheck 0, gnss_clear 0.
- **fr2b (10f7d) passes the bar apart from 2 refused rows, which fr2c fixes (coordinator, 2026-12-15 18:26 by `date`).**
  - **On the revision-10 netlist:** heater_tj and thermal PASS (P2f 2.53 ps, Ls 0.0174 dB); sealed and zone_pieces
    PASS; kicad_rails HEAT1_I only.
  - **10f7d checks:** decoupling (copper path) 0 of 40 gated over, against fr1's 8; near_audit 0 of 116; checks shows
    the same set as fr1 minus decoupling.
  - **Rails:** dc_probe +3V3 1.829 %; pll_test PLL 0.729 %, RF 0.656 %, CML 0.123 %.
  - **PI:** cavity has the same 4 modes (no new one); pdn 14 of 52.
  - **Laycheck:** the WATCH, plus the 2 F9PB_PPS_IN rows that fr2c's C482.2 tie fixes.
  - Seeds 303-304 go on fr2c if its main stage lays 0 refused.
- **HEAT1_I: no jumper site, and the root cause is +5V_HEAT's loop; next, a short In2 hop through the +2V5_CML pour
  (coordinator, 2026-12-15 18:35 by `date`).**
  - **Part bodies were never walls** in agent 23's searches, so a part-free bridge was already covered.
  - **Jumper search** (every 0603/0805 placement on F and B, 8 rotations, 0.05 mm grid): no site near the wall. The
    two sides come within 1.63 mm (F), 2.75 mm (B, across +5V_HEAT and FF_NTC_B) and 1.77 mm (In3, across the P2C
    pair). The only board-wide sites are 18-25 mm north, and their shunt-side leg has no route.
  - **Root cause:** HEAT1_I's west end sits inside +5V_HEAT's planned trunk loop (In3, then B at x 63.5, then In3),
    closed off by C401-Pad1, PPS_3V3, the P2C pair and FF_NTC. Without the loop, HEAT1_I routes in 17.0 mm with 1 via;
    but +5V_HEAT then has no route except a 59 mm cut.
  - **Next:** a ≤ 5 mm In2 hop under the B wall, through the +2V5_CML pour, which refills around it. This is the In2
    exception, as for TH201's N leg: no F/B/In3 path exists, and +2V5_CML has 8x DC margin. Verified by zone_pieces,
    dc, cavity and kicad_rails. Only if it fails, a +5V_HEAT trunk re-plan with agent 24.
  - **fr3's ties, v2** (af46f3aebb53): each tie that ends on a gen via carries its own via, after fr2c's lesson.
- **HEAT1_I's fix: a 10.6 mm In2 hop through the +2V5_CML pour under +5V_HEAT's wall (coordinator, 2026-12-15 18:43 by `date`).**
  - **Agent 23's route:** "HEAT1_I In2 hop r10 fr3" (92ba6fce179e), 11 rows, 2 vias. It is B from the west row, In2
    under the x 63.5 B wall and FF_NTC_B, then F to the planned east via. Both ends sit on planned HEAT1_I rows.
  - **Why 10.6 mm, over the 5 mm proxy:**
    - 10.57 mm is the least In2 on pass A at any price, since no via is legal east of the wall until x 68.6.
    - The checks the proxy stood for pass: the 757 mm² pour stays one piece at every clearance and width; it loses
      6.8-8.8 mm²; no new necks; U301.12's feed via keeps 93 % of its ring (the 1-via variant would leave 58 %).
  - **Other checks:** laycheck 0 refused on pp8 and on fr2b's rails board; gnss_clear 0. The hop crosses FF_NTC_B_P
    in plan view with In3 and the In4 GND plane between them; HEAT1_I is a filtered ~10 Hz sense, not PWM.
  - **The In2 exception holds:** exhaustive searches found no F/B/In3 path, and the only alternative, re-routing
    +5V_HEAT's trunk, has no pass-A path.
  - **fr3** = fr2d + the hop + the C380/C381 ties v2. Its bar includes every rail whole, +2V5_CML one piece, dc at
    every load, and no new cavity mode. If it passes, fr3 is the release base.
- **Seeds 301-302 on fr1 end routing at 21 and 20 nets in pieces; seeds held until the cause is known (coordinator,
  2026-12-15 18:44 by `date`).**
  - **Result:** the first full routes on the fully frozen base (fr1, HALO_GNSS=1) leave nearly identical sets of
    nets in pieces before the finish:
    - GND 2, SNS_SDA, SNS_SCL, THERM_N, S_TRIG, S_ALERT_N, PPS_3V3, VIO, SZG_SDA, HEAT3_SET;
    - TP_FF_A/B, CML_SNS_A, R_GA, FC_RTS_OUT, TP_REF_SQ, Net-(U501D--), D402-K, U102-VbiasVARAC;
    - HEAT1_I (known).
    - So the cause is systematic. Revision 10's last unfrozen full route, f9, had 13.
  - **Next:**
    - Agent 23 diagnoses each gap: where it is, whether it ends on a planned row's free lead or a non-anchored end,
      and what walls it (the frozen rails, planned signal rows, router copper or the GNSS halo).
    - Seeds 303-304 wait for that diagnosis.
    - The seedpost finishes on 301/302 run on as the real measure.
    - fr2d and fr3 go ahead.
- **Why s301 left 20 nets open, and the plan: plan escape rows for every failing slow net (coordinator, 2026-12-15 18:57 by `date`).**
  - **Agent 23's diagnosis** (build/rc3/a23/r10/open301/REPORT_open301.txt). 22 links were tested on the final and
    first-pass boards, leaving out one class of copper at a time.
    - **The GNSS halo and free leads are not causes.** The halo changes no verdict, and free ends make up ≤ 5 % of any
      failed wall.
    - **A (4 links):** room exists on the final board. The final prune removed the walls after the router's last
      attempt.
    - **B (8 links):** the freeze closes the pocket.
      - B1 is U508's west pocket: SNS_SCL, SNS_SDA, THERM_N and VIO. In2 is the only exit, and the box rails and
        +3V3_PLL's In2 diagonal shut it.
      - B2 is ATTB_LE, FC_RTS_OUT and U501D--, shut by rails of record.
      - S_TRIG is marginal.
    - **C (10 links):** the freeze is not decisive. Planned signal rows, router signal copper and GND fan-out wall them.
      9 of these nets have no planned rows at all.
    - f9's 13 is not a like-for-like baseline: it was a rework of d1s191 on another placement.
  - **Ruling:**
    - **A:** wait for the seedpost finishes. If they don't close it, a post-prune re-route pass behind a flag.
    - **B1 (agent 24):** plan U508's four In2 escapes before the box rails and re-draw those rails round them. The rails
      stay frozen, since un-freezing re-opens U750's +3V3 failure.
    - **B2 and C (agent 23):** planned escape rows for every failing slow net, with rail rows re-drawn locally where
      they close a pocket. The router then routes only fast nets.
    - fr4 = fr3 + those rows. Seeds wait for fr4.
  - **Found on the way:** THERM_N's 0.1 mm planned B stub is missing from s301's board. Agent 24 is checking what drops
    tiny rows.
- **fr3 lays every row with every rail whole; fr4 adds the escape rows, B1 and the fast_nb fixes (coordinator,
  2026-12-15 19:31 by `date`).**
  - **fr3** (plan 336d114af82f): early 159/0, local 166/0, main 4418/0 refused; "rails in pieces: none". This is
    the first revision-10 base where HEAT1_I is whole. Its chain is running.
  - **Agent 23's escape rows, parts 1-2** (34cae79e93b6, 821518b2902f): all 9 pin-to-pin nets the router never
    joined are planned.
    - laycheck 0 of 290 refused, gnss_clear 0, fast gaps ≥ 0.30 mm.
    - Every blocker re-drawn locally keeps its piece count.
    - D402-K goes round FF_NTC_A_N (134 mm, 8 vias, 18.2 mm of In2 under the exception). pair_bar is identical to
      fr2d's (loop 328 mm²).
  - **Agent 24's fast bar** (post/fastbar.py) finds 245 slow rows under 0.30 mm on fr3, mostly 0.17-0.20 mm point
    gaps.
    - fr2b's pllt finish fails the fast_nb release gate on 6 runs: P2C_CLK_P/+3V3 12.4 mm, G1_INJP/+3V3 11.8,
      ISNS_GNSS/RX1_P 8.4, +3V3/RX1_P 5.6, REFCLK_N/F9PB_3V3 4.9, RX1_N/ISNS_3V3 4.1.
    - All six are fixed in fr4, with fast_nb run on fr4's planned board before launch.
  - **B1 (U508's west pocket):** the west +5V branch north of the pocket feeds only R757/R758's pull-ups (under 1 mA).
    Its north part is dropped and the pull-ups are re-fed by a 0.2 mm In3 feed along the west edge. That frees In2 for
    U508's four escapes. The +3V3 box rail and the +3V3_PLL diagonal are unchanged.
- **The y 30-66 band is over capacity on six layers as placed: about 17 crossings needed against 11-18 available
  (coordinator, 2026-12-15 19:55 by `date`).**
  - **Agent 23's capacity scan** (band_scan.py; node-capacity max-flow N to S on a 0.3 mm lattice): F/In2/B/In3, with
    0.16 mm slow clearance, 0.30 fast, the GNSS halo, keep-outs, pours and no-via cells.
    - It is calibrated against the 30 rows that already cross.
    - **Supply:** 0 as planned. With every planned slow row in the band removed, 11 (4-neighbour) to 18
      (8-neighbour).
    - **Each layer alone:** F 0, In2 0, B 0, In3 3-4. Every crossing needs vias.
  - **The min cut** runs from x 17 to x 62. It is fixed copper on all four layers: GND return and stitching vias
    (about 25 %), the rails, the fast lanes and their fences, and pads.
    - Only two openings exist: west In3 at x 13.8-16.8 (7-8 channels) and east at x 62-67 (3-4).
  - **Demand:** 7 planned crossings plus 10 open gaps.
    - The planned crossings are C401-Pad1, D402-K, D403-A, SNS_CML, S_RX_SEL, S_TRIG and TX_EN_3V3.
    - Six of the gaps are J1 to U407 lines: R_GA, S_REF_MON, PPS_3V3, S_ALERT_N, SZG_SDA and SZG_SCL.
  - **Target: supply ≥ demand + 5 at the cut.** Being priced, analysis only:
    1. widen the west In3 gap (+5V's In3 run off it, GND stitching re-spaced);
    2. move the LEDs D402/D403 south of the band (-2 crossings; the cover gets a new window);
    3. count U407's nets by side, for a relocation;
    4. list the gaps in the GND fences, each needing an EM check;
    5. an I2C expander (about -3; schematic and firmware), held as the schematic option.
    - If even the full set falls short of +5, the owner gets the 8-layer question.
- **The band's options priced; the LEDs move south (10f8); fence-via moves wait on EM (coordinator, 2026-12-15 20:05 by `date`).**
  - **Agent 23's pricing at the y 30-66 cut**, with Δ given as 4-neighbour / 8-neighbour lattice:
    - **1a:** +5V's In3 box rail 1.4 mm east, +1 / +3.
    - **1b:** TX0's five west fence vias moved out of the In3 channel, +6 / +5, with an EM check.
    - **2:** the LEDs D402/D403 south beside R439/R440, demand -2; move_check and near_audit PASS.
    - **3:** U407 stays; 8 of its nets cross now, and 41 would if it moved north.
    - **4:** two middle fence gaps, +2, with an EM check.
    - **5:** an I2C expander, demand -3; a schematic and firmware change.
    - **Totals without the schematic** (1b+2+4): +4 / +10 over demand. With 5: +7 / +13.
  - **Ruling:**
    - Adopt 2 as placement 10f8, through a pp run before install. The cover gets a new LED window.
    - Adopt 1b and 4 only if their EM boxes pass (TX0's lane, LOOP0/G0_Q, CLK_Q2P/G0_MQB), with 1a as 1b's fallback.
    - Hold 5. If the seeds on the band-designed board still leave band nets open, 5 and 8 layers go to the owner.
    - Then re-plan the band's crossings together (the band design), so the router never meets an unplanned band
      crossing.
  - **fr4** (10f7d: fr3 + B1 + escape parts 1-4a + the fast_nb fixes) gets a plan test only. Seeds wait for fr5
    (10f8 + the band design).
  - **Part 4a:** C858.2's GND fan-out via moves 0.35 mm as a planned GND tie, and SNS_SDA's pieces go from 5 to 4.
- **fr3 passes the full bar; the finished seeds lose planned +3V3_RF vias (coordinator, 2026-12-15 20:05 by `date`).**
  - **fr3:** kicad_rails 0 rail nets in pieces (HEAT1_I whole); zone_pieces 0 FAIL; decoupling PASS; pll_test
    +3V3_PLL 0.731 %, +3V3_RF 0.660 %, +2V5_CML 0.123 %; +3V3 at U750 1.829 %; no new cavity mode. **fr3 is the
    first revision-10 base that meets every plan-test bar.**
  - **fr4c** (865661760abe) = fr3 + agent 23's escape parts 1/2/3/4a + B1 v3 + the fast_nb fixes + THERM_N's fix.
    Its plan test is running.
    - B1 v3 drops the west +5V branch entirely (it fed only R757/R758, under 1 mA). The pull-ups are fed at 0.2 mm
      from the west-edge +5V rail.
    - fastbar: 236 under 0.30 mm, with no run ≥ 2.0 mm.
  - **Seeds 301/302's finishes:** 20 and 19 nets in pieces; fast_nb fails on 2 runs each (fixed in fr4).
  - **dc +3V3_RF fails on both finished seeds** (1.466 % and 1.462 %, against 0.66 % planned). 21 planned +3V3_RF
    vias present on fr1's planned board are missing from s301's finished board, so the current detours through thin
    F and In2 track.
    - The full freeze isn't holding through the route and finish. Agent 24 is finding the step that drops them
      (first suspect: the router's prune of "unused" vias that join only through pours).
    - The fix must cover every rail: protect planned rail items, or a gate that fails on any planned rail item
      missing from the finished board. This comes before fr5's seeds.
- **Placement 10f8 (the LEDs south) gives the band +5 / +10 crossings of margin, with no fence changes
  (coordinator, 2026-12-15 20:12 by `date`).**
  - **The demand count is corrected** from 17 to 16, because a nameless net had been counted. It is 14 on 10f8.
  - **Supply:** B1 v3's removal of +5V's whole west branch raised supply at the cut to 19 / 24 (4- and 8-neighbour
    lattice). That is why 1b (TX0's fence vias) gains nothing now, so it is dropped and TX0 needs no EM. 1a is moot.
  - **10f8 = 10f7d** with D402 at (31.75,111.25) and D403 at (28.5,111.25), beside R439/R440.
    - move_check is clear; near_audit PASS (116 rows, 0 over).
    - The two LED crossings (134 mm and 31 rows) give way to 5-7 mm local links.
    - It is staged in tools/rc3 (05e7a547157a). pp9 runs on it before any build uses it.
    - The cover has no LED window, so LED visibility is a bring-up matter with the cover off.
  - **Option 4** (two fence-via gaps, +2) is slack: EM at low priority, and adopted only if it passes.
  - **Next:**
    - the band design: all 14 crossings re-planned together into max-flow channels on 10f8;
    - the rail-protection fix for the planned vias the finished seeds lose;
    - then fr5 and its seeds.
- **The finished seeds lose planned rail copper to the router's prune; the fix is a plan trim, a flagged gen patch and
  two checks (coordinator, 2026-12-15 20:14 by `date`).**
  - **The pour hypothesis is ruled out:** none of the 21 missing +3V3_RF vias is a pour-only join.
  - **The mechanism** is routing.py's Router.prune(), run on every net after the repairs.
    - A track with one loose end is removed whole if the net keeps its piece count. A via joining fewer than 2 layers
      is removed.
    - +3V3_RF's F rail of record ran 2.3 mm past the east link's T. Prune removed the whole 9.7 mm row, its via
      became one-layer and went, and the east link was pruned in cascade.
    - dc fell back to the no-link value, 1.466 %.
  - **On s301's finished board,** 20 vias and 54 rows of planned rail are missing on 6 nets. Most are dead copper:
    HEAT1_I's dead pieces, and +5V's unfed west rail. The live loss is +3V3_RF's east link. The router lost them; the
    finish's 15_clean took only the dangling remnants.
  - **Fix:**
    1. The plan trims the three tails that run past a junction (+3V3_RF, +5V_HEAT, +3V3_PLL) and drops the dead stubs
       and one-layer rail vias. rail_ends must exit 0 on the planned board before launch.
    2. A gen patch cuts a rail track back to its last junction instead of removing it whole. It goes behind a flag,
       with a flag-off identity test; fr5's seeds run with it on.
    3. rail_cover after the finish fails on any planned rail item missing beyond 0.5 mm.
    - rail_ends and rail_cover become standing checks.
- **The band margin corrected to +2 / +6; option 4 is now needed (coordinator, 2026-12-15 20:18 by `date`).**
  - **Agent 23's correction:** counting only what the band design will re-plan (the 14 nets, THERM_N's band part and
    the FF_NTC_A legs), supply on 10f8 is 17 / 21 against demand 14. That is +3 / +7, or +2 / +6 once THERM_N takes
    its own channel.
  - THERM_N's 188 mm east-west run across the band is the main wall.
  - All the supply is in two corridors: west x 5-21, pinched on In3 at x 13-15, y 55-57; and east x 61-72.
  - **Ruling:**
    - Option 4's EM runs before fr5, and its +2 reaches about +5 pessimistic.
    - FF_NTC_A's re-plan must pass pair_bar in full.
    - Agents 23 and 24 agree who owns each of THERM_N's rows before either edits.
    - If the final leftover is under +3 on the 4-neighbour lattice even with option 4, the I2C expander and 8 layers
      go to the owner.
- **The rail-trim patch is applied (flagged); rail_ends and rail_cover are installed (coordinator, 2026-12-15 20:45 by `date`).**
  - **The patch:** DRONECHIRP_RAIL_TRIM=1 makes prune and sweep cut a rail track's dead tail back to its junction,
    instead of removing the track whole. If the net's pieces would grow, the original is restored.
  - **Applied** to gen/routing.py (uncommitted with the rest of gen/ until Phase 2; agent 24's rail_trim.patch
    8c9894121cd7).
  - **Identity test, flag off:** fr4's rails board is byte-identical (78c49f1f8cc7).
    - prune and sweep run after the rails stop, so the patched branches were checked by reading.
    - With the flag off, \_rail_name returns False first, so prune's new branch is never taken and sweep's condition
      reduces to the original "if grew".
    - Two full routes to exercise the branches flag-off were not run (about 2 h of cores, for code that is dead by
      construction).
  - **Installed:** tools/rc3/rail_ends.py (pre-launch: loose rail row ends and one-layer rail vias, exit 1 on any) and
    rail_cover.py (after the finish: planned rail items missing beyond 0.5 mm, exit 1 on any).
  - **pp9 (10f8) refuses 6 rows:**
    - 3 are part 4a's, because gen's C858.2 fan-out runs before local. agent 23 moves its tie to an early entry.
    - 3 are new SZG_SCL/SZG_SDA conflicts at the LEDs' new spots. Agent 24 fixes them in fr5.
  - **Option 4's EM is running.** Verdict: no other net's port worse by more than 1.0 dB in any band.
- **Option 4 dropped; the west corridor carries the band with room to spare (coordinator, 2026-12-15 20:52 by `date`).**
  - **The band design's model (v15)** is 10f8 with the re-plan set's rows dropped. The existing middle crossings stay
    (TX_EN_3V3, S_RX_SEL and C401 on In3; S_TRIG and SNS_SDA in the east).
    - S0 is 15 / 19 (4- / 8-neighbour), with or without option 4's two fence gaps.
    - Fixed copper walls the middle north and south of those gaps, so their +2 existed only in the
      every-row-re-drawable view.
    - Both sites are GND pin fan-outs (U711.11, C739.2).
    - Option 4 is dropped, and its EM is stopped.
  - **Demand on the west corridor's 15 channels:** about 7-9. They are R_GA, SNS_CML, SZG_SCL, SZG_SDA, S_REF_MON, VIO
    and THERM_N's drop, plus PPS_3V3 and S_ALERT_N if they can't close in the east.
  - **FF_NTC_A re-planned:**
    - pair_bar PASS in full;
    - loop 328.3 to 272.2 mm²;
    - N leg 68.7 to 55.6 mm;
    - TH201 unmoved.
  - **fr5's trial compose takes two fixes** that clear pp9's refusals:
    - part 4a's C858.2 tie moved to an early entry;
    - D403.1's early GND tie, and the SZG_SDA via moved 0.1 mm off D402.2.
- **rail_ends gains a ring check; fr5 builds on the release line's own gen copy, and Phase 2 must reconcile it with
  gen/ (coordinator, 2026-12-15 20:53 by `date`).**
  - **fr4's planned board fails kicad_rails on +3V3.** A fastnb_fix jog ends on a via's ring, 0.024 mm short of its
    drill. KiCad flashes an inner ring only where a track reaches the drill.
    - fr5 carries the jog to the via centre (p3v3_box_fix).
    - rail_ends now flags rail rows that end on a ring short of the drill (1 on fr4, 0 on fr3). It is installed
      (f2d7afaea218).
  - **The gen copy:** fr5 runs on build/rc3/a24s/gen_rt0, which is gen_fr4 plus the same rail-trim hunks. This is
    the release line's gen, and the identity test ran on exactly it.
    - It differs from gen/'s working tree in 23 files, because gen/ carries the zt/9f lines' changes too.
  - **Phase 2 condition:** before any release, the board must be reproducible from the repo's own gen/. Either the
    release gen becomes gen/, with the other lines' changes behind flags, or a merged gen/ is shown to reproduce the
    release board byte-for-byte. The release recipe names the gen it used.
  - **fr5's trial compose** (everything except the band design, 0eb114ecf387): laycheck 0 of 16 new rows refused,
    gnss_clear the 4 known, fastbar max run 1.80 mm (pre-existing).
- **fr4's plan test: everything passes except two items, both being fixed for fr5 (coordinator, 2026-12-15 21:03 by `date`).**
  - **Passes:**
    - zone_pieces 0 FAIL; decoupling PASS;
    - pll_test +3V3_PLL 0.756 %, +3V3_RF 0.661 %, +2V5_CML 0.123 %;
    - +3V3 at U750 1.833 %;
    - heater_tj and thermal PASS;
    - fast_nb 0 runs over 4 mm, so the fast_nb fixes hold. The one 2.0 mm run is revB's REFCLK_N/S_PPS, which
      predates fr4.
    - gates_planned is the same 6 FAIL as fr3.
  - **FAIL 1, kicad_rails +3V3:** the ring-only jog. Fixed in fr5 by p3v3_box_fix, and rail_ends' ring check
    now catches it.
  - **FAIL 2, R512.1 sealed:** agent 23's fr4c escape rows beside it (U501D--'s In3 escape and D402-K's B run) seal it.
    On 10f8 the D402-K run is gone. Agent 23 checks R512.1 on fr5's band and LED files.
- **Band pass bd4: 6 nets closed, 9 crossings open, because a real crossing costs 2-4 lattice channels
  (coordinator, 2026-12-15 23:04 by `date`).**
  - **Closed at 0 loss:** FF_NTC_A P and N (pair_bar PASS, loop 234 mm², N leg 45 mm), TX_EN_3V3, SNS_SCL and
    SNS_SDA. THERM_N is whole at 2 channels: every candidate cut diagonally across the corridor.
  - **Open:** S_RX_SEL (U812.9), PPS_3V3, S_ALERT_N, VIO, S_REF_MON, SZG_SDA, SZG_SCL, R_GA and SNS_CML.
    - Every candidate cost 2-4 channels, against the 1 allowed.
    - The 13 max-flow paths are a 0.3 mm staircase bundle, mostly on In3. A real route cuts its corners and changes
      layer, and each via blocks all four layers, so it takes its neighbours' paths.
    - **The lattice figure overstates real capacity.**
  - **A model bug is fixed:** plan_esc used pp8's pairs and fr2d's bans. It now uses pp9's and fr4's, so the model
    board is the one laycheck checks.
    - bd4's kept rows on plan_fr5t2: laycheck 0 of 235 refused; rail_ends unchanged; gnss_clear 3 OUT (one fewer);
      fastbar 215 under the bar (230 before).
  - **Next:**
    - b6 runs on the corrected model.
    - If more than 2 crossings stay open, the corridor is designed as a bus: one planned parallel bundle at
      0.31 mm pitch, staggered via fields outside the pinch, and slots assigned by pin order.
    - The capacity is re-stated via-aware.
    - If the bus can't carry the open crossings, the I2C expander (-3) and 8 layers go to the owner with the
      shortfall.
- **The west corridor's honest capacity is 8 crossings at best, or 6-7 as a clean bus, against 8 open
  (coordinator, 2026-12-15 23:16 by `date`).**
  - **The cut:** between y 45 and 61, In3 is the only layer through the west corridor. B stops at y 41 and restarts
    at y 65; In2 stops at y 45 and restarts at y 63.
    - Its walls are in3_clear keep-outs over the In2 fast lanes: x 1-13, y 30-55; the neck at x 21.2-23.4,
      y 44.7-50.5; and the south pinch at x 9-25.9, y 60.5-63.8.
  - **Real tracks at 0.31 mm pitch, no vias in the cut:** 8 (Manhattan, split around islands). One rigid 45° bus
    carries 6, or 7 if it starts south of the neck.
    - The via fields (61 north, 26 at the mouth, 24 south) are not the limit.
  - **Demand:** 8 open crossings (PPS_3V3, S_ALERT_N, VIO, S_REF_MON, SZG_SDA, SZG_SCL, R_GA, SNS_CML). S_RX_SEL's
    gap is in the east and needs no corridor channel.
  - **Before the owner question, price these** (cheapest set reaching 8 + 2 spare):
    - the east corridor's free tracks, for PPS_3V3 and S_ALERT_N, whose pieces meet at x 35-68;
    - a second layer through the cut: an In2 pour channel under the In2 exception, and what walls B and F;
    - orthogonal In3 crossings over the pinch lane, with an EM check;
    - the fixed vias inside the cut.
    - If no combination reaches 8 + 2 spare, the I2C expander (-3, which gives 5 needed against 6-8) and 8 layers go
      to the owner.
- **The corridor's capacity set Y7 is adopted: 9-10 buildable slots against 8 open crossings, with no gen change
  (coordinator, 2026-12-15 23:35 by `date`).**
  - **Agent 23 counted real rows,** not lattice paths: 0.15 mm tracks at ≥ 0.31 mm pitch, real 0.45 mm vias with
    their keep-out on all four layers, laid one at a time, in 3 tie-break orders.
    - **Base: 6 slots.** The binding cut is the north mouth (x 11.5-17.5, y 29-34), not the In3 stretch.
  - **Ruled out:**
    - The east corridor has 0 free slots: seven planned tracks already squeeze through it.
    - F offers at most 1.
    - The lanes under the In3 keep-outs gain 0: the bus passes west of the pinch's clock pair, and the neck's GNSS
      track runs parallel to it. So no orthogonal-crossing EM is needed.
  - **Y7 = Y1 + 2b + the corridor stitch vias:**
    - **Y1:** +3V3_RF's box rail out of the mouth, a mouth stitch via moved, and a leftover VIO stub. Alone it gives 8.
    - **2b:** three short B jogs (+3V3_PLL / R546-Pad2, THERM_N's U508 escape, R544-Pad2), opening B as a second
      layer.
    - **The stitch vias:** 11 corridor stitch vias moved, keeping density and the GNSS can-region rule.
    - **No** fast lane, fence via or pad fan-out is moved.
    - Checks: pll_test +3V3_RF and +3V3_PLL, dc on the R544/R546 nets, rail_ends = 0, laycheck.
  - **Reserve, Y4 (adds 2a, an In2 channel through the +2V5_CML/+3V3 gen supply copper):** 10-11 slots, but it needs
    an rc3_supply change. It is taken only if the laid bus comes out under 9 slots.
  - **The bus groups its slots:**
    - the digital edges (PPS_3V3, S_ALERT_N, SZG_SCL, SZG_SDA) on one side;
    - the analog DC lines (S_REF_MON, SNS_CML, R_GA) on the other;
    - VIO between them as a guard, and PPS_3V3 on the outer slot where pin order allows;
    - each analog line's coupled length beside a digital edge is reported.
  - **With the I2C expander,** Y1 alone (8 slots) would carry the 5 crossings left. It stays the schematic reserve.
- **Y7's corridor vias: only the 3 edge-stitching vias move with a local bus; rulings on the rest (coordinator, 2026-12-15 23:44
  by `date`).**
  - **The bus goes in at stage local.** Edge stitching and the pairs' vias search around it, so no gen change is
    needed for those.
  - **fanout_moves** (pad GND fan-outs moved over 0.3 mm, or left for the router; low-noise rails flagged) is
    wired into fr5's chain. It finds exactly the known changes on known boards; pp9 against fr4 gives 0.
  - **R417.2** (U406 FB_PG divider, 1 kΩ low side) keeps a planned F tie to U405's paddle. Its path is joined on
    every board, and the drop is under 1 µV.
  - **Of the 12 corridor vias Y7 meant to move:**
    - **3 edge-stitching vias move.**
    - **4 rc3_split TX0_GND vias** are laid before stage early. They move only if the recount with the 3 is under 9
      slots, and then only behind a flag with an identity test, staying inside TX0's reserve, with each TX0 via
      keeping a return via within 1.0 mm.
    - **3 UB_FENCE vias (G0_UB) and 2 G0_O1 fence vias are held fixed:** they are GNSS fences.
- **The corridor bus is laid: 8 slots for the 8 open crossings, with no gen change (coordinator, 2026-12-15 23:53 by `date`).**
  - **Agent 23's recount:**
    - With only the 3 edge-stitching vias and the +3V3_RF via moving (bus z0), the corridor takes 8 laid slots in
      all 3 tie orders and the best of 12 random orders.
    - Moving the 4 TX0_GND vias (a gen change) gives 7-9.
    - 2b's B jogs add capacity only together with TX0_GND, so 2b is dropped.
  - **Bus z0** (esc/y7bus_fix.json 5715331bf01f; stage local):
    - 182 rows: 0.15 mm tracks, 12 vias, 422 mm in all, mostly In3; laycheck 0 refused.
    - The +3V3_RF jog moves one via and drops an F bulge. pll_test is pending.
  - **Slots are chosen by brute force over every assignment:**
    - PPS_3V3 sits on the outer slot, its only neighbour S_ALERT_N.
    - No analog line runs beside PPS_3V3.
    - SNS_CML runs 11.3 mm beside SZG_SDA; VIO guards between the groups.
  - **Ruling: no gen change for a spare.** Every band crossing is a planned slot, so the router needs no free
    channel there.
    - If the pin-to-slot links (zb) close all 8 nets and S_RX_SEL, the band is closed and fr5 goes ahead.
    - If a link fails, the TX0_GND flag is the first fallback, then 2a.
- **The bus's pin links fail at the south end; S_REF_MON is a 125 MHz clock that no check treats as fast
  (coordinator, 2026-12-16 00:02 by `date`).**
  - **zb's links:** they joined VIO, S_REF_MON and R_GA, then failed on SZG_SDA (south), SNS_CML (north) and SZG_SCL
    (north).
    - The 8 slot ends sit at 0.4-0.8 mm pitch above a through-hole connector at x 3.5-8, y 68.5-73, so the south
      fan-out must be planar.
    - zc re-runs with the slots reassigned in planar order. The bus itself is unchanged.
  - **S_REF_MON** is J1.23/J1.27 to U105.5: an SN65LVDS2 at VIO, LVCMOS at 125 MHz in flight, with no series
    resistor. It is not in FAST_NAMES, so neither the router nor fast_nb/fastbar has treated it as fast.
    - On 10f8 it runs from U105 (21.75, 92.0, B) through the band bus to J1.
  - **Ruling:**
    - S_REF_MON is fast in the band. Its VIO neighbour may stay at 0.16 mm, since VIO is U105's decoupled supply and
      acts as a guard. Its other neighbour (R_GA) gets ≥ 0.30 mm, and agent 23 re-lays the bus to fit that.
    - Agent 24 checks S_REF_MON's signal integrity: an unterminated line, edges that must be monotonic through the
      FPGA threshold at VIO 1.8/2.5/3.3 V, or a counter double-counts.
    - Agent 24 also checks the bus's crosstalk: S_REF_MON into R_GA and the SZG I2C pair, PPS_3V3 into SNS_CML.
    - A series resistor at U105.5 would be a schematic change, ruled on the evidence.
  - **VIO's drop** on the laid copper is 0.82 Ω, 6.6 mV at 8 mA (0.4 % at 1.8 V). It stays a signal track.
- **A second wall at the bus's south exit; placement 10f9 priced: J202 out of the exit, R481's sense point north
  (coordinator, 2026-12-16 00:09 by `date`).**
  - **The south exit is narrower than the bus.** Max flow from y 30 on the 0.4 mm lattice with real vias is 9 at
    y 66, but only 7 at y 68 and y 72, and 5 at y 76.
    - The min cut runs from the CLK_Q0P pinch keep-out's corner to J202 (TP_FF_A, an MMCX test port with 5
      through-hole pads, at (5.5, 71.5)).
    - In2 (the +2V5_CML pour and rails), B (HEAT4_I, Q504, L289/L290, a pour) and F all wall it.
    - Seven bus nets have south pins past y 68.
    - S_REF_MON's 0.30 gap costs a channel there, and the TX0_GND flag can't help.
  - **zc's links:** SZG_SCL is whole. SZG_SDA has no south link, and SNS_CML's R481 piece sits in a pocket the bus
    exit can't reach.
  - **VIO is not a concern for U105:** the DNA asks for 3.30 V only, and audit item 45 checks U105's 2.4 V minimum.
  - **Priced as placement 10f9:**
    1. **R481** (the +2V5_CML remote-sense resistor) moves north, onto +2V5_CML copper just downstream of the shunt
       R496. SNS_CML leaves the bus, so demand falls 8 → 7.
       - The sense still follows the shunt (RC3_PLAN 2.3). The rail copper to the loads is left uncompensated, and the
         bar for that is ≤ 10 mV against the 83/93 mV part margins.
    2. **J202** moves out of the exit, keeping TP_FF_A a short, fenced 50 Ω line.
    - **Target:** ≥ 7 + 1 crossings at every row past the bus, with S_REF_MON's fast gap. If it falls short, the
      expander and 8 layers go to the owner.
- **The south exit is fixed without moving J202; the bus lays 8 slots with S_REF_MON at 0.16 mm beside R_GA, pending a
  crosstalk bar (coordinator, 2026-12-16 00:15 by `date`).**
  - **The south exit's wall was agent 23's own SNS_SDA band row,** cutting diagonally across it.
    - SNS_SDA is re-planned under J202 and up its west side: 9 rows, 11.6 mm, 2 vias, laycheck 0 refused.
    - The lattice ceiling at y 68 rises 7 → 10, and at y 72 7 → 9. y 76 drops to 3, but only S_ALERT_N still needs it:
      PPS_3V3 is closed (145.9 mm, 9 vias).
    - J202 stays: removing it never raised the ceiling.
  - **R481 at the shunt fails:** 27.9 mV worst drop to U201, against the 10 mV bar. The sense point moves beside U201,
    the worst load, at the south exit instead, if every load stays inside the ADCLK944 and NB7V52M margins.
  - **With S_REF_MON at 0.30 mm from every slot,** the bus lays only 7 slots for 8 nets. The pinch is the south exit's
    In3 row at y 60-61.
  - **Ruling:** lay 8 slots with S_REF_MON between VIO and R_GA at 0.16 mm, if the crosstalk into R_GA passes:
    - R_GA is J1.4 + R425 (10 k to +3V3) + U407.11 (the ADC), with no capacitor;
    - the peak must stay inside -0.2 V to VDD+0.2 V (no clamp conduction);
    - the error averaged over the ADC's sampling time must be under 50 mV (a quarter of a DNA step).
    - **Fallback:** a 10 nF cap from R_GA to GND at U407.11 (one-part schematic change), not the expander or 8 layers.
- **S_REF_MON needs a series resistor: revision 11's netlist (rc3_11) adds one; the +2V5_CML sense point moves beside
  U201 (coordinator, 2026-12-16 00:18 by `date`).**
  - **Agent 24's first reflection run:** with no series resistor, S_REF_MON rings far outside the absolute maximum at
    every corner.
    - The low-impedance U105 output (18-50 Ω) drives an unterminated line of 72-74 Ω and 110-170 mm, whose ringing
      outlasts the 4 ns half-period.
    - This is a latent schematic bug, and it would have hit on any routing of this placement.
  - **Ruling: rc3_11 = rc3_10 + Rs at U105.5,** an E96 0402 sized by the sweep (about 43-47 Ω).
    - Pass: monotonic edges and the absolute maximum held at every corner, with J1.23 and J1.27's stub modelled.
    - Placed on B within 2 mm of U105.5. The U105.5-Rs net gets its own name; S_REF_MON keeps its name to J1.
    - If R_GA's crosstalk bar fails, its 10 nF cap joins the same netlist change.
    - It's frozen as frozen_hw_rc3_11, with ERC and a diff against rc3_10.
    - The ECP5 is unaffected: its REF_MON is an AC-coupled differential input to its own FPGA.
  - **The +2V5_CML sense point beside U201** (C298.1 or C205.1) passes dc on every IC pin:
    - U201 is within 0.7 mV of the set point;
    - the highest NB7V52M is 4.6 mV above, leaving 78 mV of its 83 mV margin;
    - the ADCLK944 is 1.2-1.9 mV above.
    - Sensing at the shunt fails, at 27.9 mV.
  - **The firmware already filters R_GA:** 16x oversampling over 20 µs samples, then a vote over successive scans
    within ±75 mV.
  - **Placement 10f9** = 10f8 + R481 beside U201 + Rs (+ the R_GA cap if needed). near_audit and a pp run come
    before fr5, which builds on rc3_11 / 10f9.
- **R154 = 47.5 Ω for S_REF_MON; R481 placed beside C298; rail_ends is 0 on fr5's compose (coordinator, 2026-12-16 00:34 by
  `date`).**
  - **Agent 24's sweep:** pod lengths 111-166 mm × carrier 20/40/60 mm × Cin 5/8 pF × In3 Z0 74/58 Ω; corners
    fast/typ/slow plus extra-fast (14 Ω, 0.15 ns); VIO 3.465 V.
    - 47.5 Ω (E96, C273344, Extended) is the only value that passes every corner, extra-fast included.
    - Its worst undershoot is -0.23 V (extra-fast -0.37 V), its overshoot 3.70 V against 4.01 V, and no case is
      non-monotonic.
    - 45.3 Ω fails the extra-fast corner; 48.7 Ω and above go non-monotonic at the slow corner.
    - R154 sits on B at (22.7, 88.95), with pad 1 1.40 mm from U105.5.
    - S_REF_MON is J1.23 to U105.5 only (J1.27 is S_TRIG).
  - **R481 sits at (13.6, 68.34, B), sensing at C298's +2V5_CML via through a 3-row stub.**
    - dc at R481.2: U201 +0.87 mV, U301 -3.73, U710 +0.63, U810 -2.33, ADCLK944 -1.06 mV. Every IC pin is inside its
      margin.
    - near_audit PASS with R481's NEAR host changed from U103 to C298, plus a new R154 row (installed with 10f9).
  - **rail_ends on fr5t2 and on y7t is 0 / 0 / 0** with the run's own pours modelled (planmodel.py: fr4's rails stop,
    re-planned row for row). The 16/10/1 came from a model without pours.
  - **rc3_11** (R154 + REF_MON_SRC, plus R_GA's 10 nF only if its crosstalk bar fails) is built once R_GA's result is
    in.
- **R_GA passes its crosstalk bar with no capacitor; rc3_11 is frozen with one change, R154 (47.5 Ω); placement 10f9
  is built (coordinator, 2026-12-16 00:52 by `date`).**
  - **Agent 24's crosstalk:** a per-harmonic periodic-steady-state solver, validated against ngspice within 3-5 %.
    Driver at VIO 3.465 V with Rs 47.5 Ω.
    - **At the worst bound** (a 0.16 mm gap over 41.3 mm): ±324 mV at U407.11. That passes bar (a) by 29 mV at every
      strap level. PA0 is FT_a with no VDD clamp, so the unstrapped 3.62 V conducts nothing.
    - **On zd's actual route** (a 0.25 mm gap over 24.1 mm): ±139 mV, passing by ≥ 200 mV.
    - **The averaged error is negligible:** the sample-and-hold sees at most ±14.3 mV per sample, and the 16-sample
      mean is about 2.1 mV rms. The firmware's oversampling and scan vote add more.
    - SZG_SCL's pickup is ±68 mV against a ≥ 0.4 V margin.
    - **So R_GA gets no cap.**
  - **rc3_11** (build/rc3/frozen_hw_rc3_11): rc3_10 + R154 (47.5 Ω, C273344) from U105.5 (net REF_MON_SRC) to
    S_REF_MON.
    - 995 parts, 662 nets, 0 ERC. The diff against rc3_10 is exactly that one part and one pin.
    - The generator is TXR-only (gen/sch_signal.py under U.RC3 >= 11, gen/parts.py RC3_RES["47.5"]). It rebuilds
      rc3_10 byte for byte.
    - INTERFACES.md row 23 names R154. The generator and the frozen folders are committed with Phase 2.
  - **R154 on zd's current route:** 175.3 mm, 8 vias, with the stub. Every corner is monotonic and inside the absolute
    maximum; the worst undershoot is -0.28 V. It is re-checked on the shortened route.
  - **Placement 10f9** (371e4a9b178d) = 10f8 + R481 at (13.6, 68.34, B) + R154 at (22.7, 88.95, B). pp10 (pairs stop
    on rc3_11 / 10f9) is running. Its board becomes fr5's laycheck base and fanout_moves reference.
- **pp10 (rc3_11 / 10f9) passes; the NEAR rule for R481 and R154 is installed; r11's U105-end rows move to stage early
  (coordinator, 2026-12-16 01:27 by `date`).**
  - **pp10:** near_audit PASS, 117 NEAR rows with 0 over reach (R481 2.66 mm from C298.1; R154 1.40 mm from U105.5);
    gnss_clear identical to pp9.
    - laycheck has 11 new refusals, all from the placement moves, and none on a row fr5 keeps: R481's old route, U105's
      old end, rows bd6 re-plans, and one +3V3_PLL In2 row 0.025 mm into REF_OUT2N's fan via.
  - **gen/rc3_place.py** (243cce6b9726; held for Phase 2's commit): R481's host is now C298; R154 gets a new row (U105,
    reach 2.0, B).
  - **Found on pp10:** chip fan-outs run before stage local. So U105.5's fan would lay a via under "S_REF_MON R154 end
    r11".
    - Agent 24's r11_fix moves both r11 rows to stage early, so REF_MON_SRC is whole before the fan.
    - It also moves the +3V3_PLL U105 row to its own early entry, so REF_OUT2N's fan keeps clear of it instead of
      relying on 0.025 mm.
    - fr5's run log is checked for both.
- **The bus's south fan-out is laid out as a whole (variant m), with 0 conflicts (coordinator, 2026-12-16 01:31 by `date`).**
  - **zone_fan** routed all 8 nets at once on a 0.1 mm grid over 4 layers, with laycheck's bans and three clearance
    classes. The zone is via-starved, which is why sequential linking kept failing.
    - SZG_SCL and SZG_SDA take the west channel on B. VIO goes east on In3 with no vias.
    - S_REF_MON goes to R154.2's chain with 1 via, 5.6 mm from the nearest edge. SNS_CML goes to R481.1.
    - R_GA hops over VIO and S_REF_MON on a 1.8 mm B jog with 2 vias.
    - laycheck 0 of 86 rows refused. SCL, SDA, VIO, R_GA and SNS_CML are each 1 piece.
  - **Rulings:**
    - VIO stays at 0.25 mm beside S_REF_MON (52.4 mm), as in the bus.
    - S_REF_MON's escape at J1.23 may use slow rules within 2.5 mm of the pad, reporting its coupling to REFCLK_N and
      TX1. Its north path is sealed under 0.30 mm everywhere.
  - **PPS_3V3 and S_ALERT_N** both go east, yet they ride the west bus.
    - Their direct east links fail at one via wall near (62.8, 51.9): S_RX_SEL's In3 row is 0.06 mm short of leaving
      room for a via.
    - Being priced: shifting that row or the +3V3 box rail by 0.1-0.2 mm, so both nets go east directly. That frees 2
      bus slots, which would also give S_REF_MON its 0.30 mm gap.
- **The east via wall: PPS_3V3 goes direct through one new via site; S_REF_MON's north route gets slow rules against
  slow nets inside the J1 field (coordinator, 2026-12-16 01:34 by `date`).**
  - **The east wall at (62.7-62.9, 51.9):**
    - Neither shifting S_RX_SEL nor shifting the +3V3 box rail alone opens a via. The Net-(Q501-D) B pour's via ban
      and P2C_CLK_P's 0.30 mm bar close it.
    - The cheapest site, (62.74, 52.1), needs the box rail's In3 run moved +0.075 mm and narrowed to 0.15 mm for
      1.5 mm. Agent 24 checks it with dc and rail_ends.
    - It clears the pour's ban by 0.005 mm, which is legal by rule, so no gen pour change is made unless fr5's run
      objects.
  - **PPS_3V3 then closes directly:** 15.6 mm, 2 vias, instead of about 146 mm through the bus.
    - Its bus slot is dropped and left empty as a spare.
    - S_ALERT_N stays in the bus: the pinch has room for one via only.
    - The bus is not re-laid for S_REF_MON's 0.30 mm gap, since R_GA passes with ≥ 200 mV margin at 0.25.
  - **S_REF_MON north:** J1.23 sits in a pocket sealed on all four layers. Under 0.30 mm everywhere, even with a 4 mm
    escape radius, no path exists. The old route used the north edge at y 0.7.
    - **Ruling, inside the J1 field (x 28-47, y 0-16) only:** 0.16 mm from slow nets.
    - It keeps 0.30 mm from fast nets (REFCLK, TX1 and the rest), except within 2.5 mm of J1.23, and 1.0 mm from the
      edge, so it can't put 125 MHz spurs on the chirp's clocks.
- **PPS_3V3's direct east link needs a 0.1 mm local pull-back of the Q501-D B pour, approved behind a flag
  (coordinator, 2026-12-16 01:38 by `date`).**
  - laycheck quantizes a via to its 0.1 mm cell, so (62.74, 52.1) counts as (62.7, 52.1). That is 0.40 mm from the pour,
    against a ban radius of 0.435 mm. No rail position alone opens a site that keeps P2C_CLK_P at 0.30 mm.
  - **The combination:**
    - (a') the +3V3 box rail's existing x 63.19 / w 0.15 stretch extends 1 mm north (y 51.29-52.29);
    - (b) gen pulls the Net-(Q501-D) B pour back to x ≤ 62.2 over y 51.3-52.9.
  - **PPS_3V3 then runs** U403.4 → via (62.7, 52.1) → B → via (64.65, 53.4) → In3 → U402.4: about 16.4 mm, 2 vias,
    laycheck 0 of 20 refused. Its bus slot is dropped and left as a spare.
  - **(b) is agent 24's**, behind DRONECHIRP_Q501D_TRIM, in gen_rt0 and gen/ alike, with a flag-off identity test.
    - Checks: zone_pieces, dc on the heater chain, heater_tj and thermal.
    - If they fail, PPS_3V3 returns to the bus route.
- **S_REF_MON's north route: a fenced pocket at J1.23; one point approach to the RX lanes is allowed
  (coordinator, 2026-12-16 01:40 by `date`).**
  - Under the J1-field ruling there is still no path, from either of S_REF_MON's starts.
    - J1.23's pocket (about x 36-47, y 2-17) is fenced along y 15-19 on every layer: the RX0_P/N pair on In2, a GND
      fence on F, VIO's plan-of-record rows on B, the +5V rail on F, and an In3 keep-out.
    - The fence is physical, so widening the slow-gap box doesn't help.
  - **Ruling:**
    - A single S_REF_MON via, or a run of 1 mm or less, may approach the RX0/RX1 receive lanes at ≥ 0.20 mm. Parallel
      runs, and every chirp and clock lane, keep 0.30 mm.
    - The GND fence stays (it is RX0's return).
    - Agent 23 prices moving VIO's plan-of-record rows 0.5 mm west, a via at (36.3, 19), and entry under the fence on
      In2 or B.
    - **Fallback:** a J1 pin swap that puts S_REF_MON on a reachable S pin and gives J1.23 to a static S line. That
      changes rc3_11's netlist (not yet committed), the gateware's pin constraint and INTERFACES.
- **The Q501-D pour trim is in gen behind DRONECHIRP_Q501D_TRIM; the +3V3 box rail's narrowed stretch is extended;
  both pass (coordinator, 2026-12-16 01:42 by `date`).**
  - **(b):** POUR_Q501_9F_TRIM pulls the pour's east edge back from x 62.4 to 62.2 over y 51.3-52.9.
    - The same hunk is in gen/rc3_supply.py and gen_rt0's copy (build/rc3/a24s/rc11/q501d_trim.patch).
    - Flag off: 116 of 116 copper rows identical. Flag on: only Q501's zone changes.
    - The fill goes from 128.09 to 127.92 mm², still one piece. Q501-D's dc drop is 1.64 mV either way; the pour's hot
      spot rises 0.48 to 0.49 °C.
    - heater_tj, thermal and zone_pieces are confirmed on fr5's gen-built board, which runs with the flag on.
  - **(a'):** the +3V3 box rail's x 63.19 / w 0.15 stretch now runs y 51.29-52.29.
    - rail_ends 0/0/0. +3V3 is unchanged at every load except U850 (+0.11 mV); the worst is still U750 at 1.834 %.
    - Two earlier drafts sat at zero margins that floating point hides, and were dropped.
  - **fr5** composes on pp10's model board as soon as agent 23's v2 lands.
- **fr5's plan test is launched: rc3_11 / 10f9, the band bus and its south fan-out, PPS_3V3 direct, with the trim and
  rail-trim flags on (coordinator, 2026-12-16 01:47 by `date`).**
  - **Plan** 4f222e32ea9e = fr5t2's 8 fixes + bd6 + y7bus v2 (e667e2980a68) + r11_fix + p3v3_x63_fix.
  - **Pre-launch on pp10's model board:**
    - laycheck 2 of 748 refused, both the accepted edge-stitch class;
    - gnss_clear the 3 known;
    - fastbar 205 under the bar;
    - rail_ends 0/0/0.
  - **Open in the plan, so the router fills them on this run:** S_REF_MON north (J1.23 to the bus), and one gap each on
    S_ALERT_N and S_RX_SEL.
    - The router doesn't treat S_REF_MON as fast, so fr5's seeds wait for its planned north route.
  - **The chain:** the full bar, fast_nb with S_REF_MON fast (R_GA and VIO excepted), and fanout_moves against pp10.
    The heater checks against fr4 decide the Q501-D trim flag.
- **S_REF_MON's north route: the west route through J1's pad rows is approved; the pin swap is dropped
  (coordinator, 2026-12-16 01:59 by `date`).**
  - **The RX0 point-approach option can't close.** Every via site there sits on the +5V rail of record. North of it,
    In2 is the RX0 pair, B holds the S_PPS_F9PB and PPS_3V3 diagonals, and F is the GND fence.
  - **The west route** enters J1's field from the west and runs In2 between J1's pad rows.
    - It was re-routed in one PathFinder run together with the slow rows it crosses, with 0 conflicts.
    - S_REF_MON north is 50.4 mm with 4 vias; the whole net is 145.6 mm, inside the SI sweep.
    - **Fast nets:** one via at 0.186 mm from TX1_N, 1.8 mm from J1.23 (inside the escape). Broadside crossings of TX0
      and TX1 are 0.6-2.1 mm. No RX approach.
    - **It moves four plan-of-record slow rows** (S_GNSS_EN, S_TRIG, ISNS_3V3, S_PPS) and one S_ALERT_N band row. All
      stay whole, and S_TRIG's detour beside J1.23 goes.
    - Composed: laycheck 2 of 808 refused (the accepted class), gnss_clear the 3 known, fastbar 205, rail_ends unchanged.
  - **Pin swap:** in 17 PathFinder trials, S_REF_MON reached only three other S pins, and none of those swaps closed.
    Dropped; the netlist stays rc3_11.
  - **Next:**
    - fr5b = fr5 with the north route; its seeds wait for its full bar.
    - S_REF_MON's coupling to +3V3_PLL and ISNS_3V3 is checked if over 2 mm.
    - exact_route is re-run on the final route.
- **R154 = 47.5 Ω holds on S_REF_MON's final route; the +3V3_PLL pickup needs no action; fr5b relaunched
  (coordinator, 2026-12-16 02:05 by `date`).**
  - **The final route:** B 8.4 | In3 76.6 | B 30.1 | F 7.2 | In2 6.4 | F 4.1 | B 2.3, which is 135.2 mm with 6 vias
    and no stub. An 8.0 mm dead B branch was found and removed (v2n e521dfde7566).
  - **exact_route at 47.5 Ω:** 0 of 144 cases non-monotonic; worst undershoot -0.32 V against -0.40 V; peak 3.79 V
    against 4.01 V. 45.3 Ω reaches the -0.40 V limit, and 49.9 Ω shows shelves.
  - **+3V3_PLL:** a 0.92 mm² broadside overlap (about 0.35 pF) injects about 0.6 mA per harmonic.
    - At U102's rail impedance (≤ 0.19 Ω at 10-100 MHz) that is about 0.1-0.3 mV.
    - It lands only on the reference's own 125 MHz harmonics. The estimated spurs are about -92 dBc or lower, assuming
      pushing of 10 MHz/V or less.
    - No action. ISNS_3V3 has nothing under 0.30 mm.
  - **fr5b** (plan 9feb05d35584, 839 rows) is relaunched.
    - Pre-launch: laycheck the 2 accepted refusals; gnss_clear the 3 known; fastbar 205; rail_ends 0.
    - fr5's early, lanes and local stages laid with 0 refused, and PPS_3V3's via went in with the trim.
- **fr5's plan test fails: 29 main-stage rows refused, +3V3 in pieces. A dead stub was steering a fast lane
  (coordinator, 2026-12-16 02:23 by `date`).**
  - **The CLK_Q2 lane moved, giving 23 refusals.**
    - rail_dead_fr5 dropped a dead +3V3 stub at (52.95, 60.05). Its via's in3_close square had been the only thing
      holding the lane on its rc3_10 route.
    - Without it, gen routed the lane about 2 mm north (vias at y 61.2/62.0, In2 at y 60.55-61.75).
    - The rows planned around the old route collided with the new route's return vias: Q501-G, INJ1_P, +5V_HEAT, S_RX_SEL,
      HEAT1_I, G1_INJP, the +3V3 box rails' In2 rows (hence +3V3 in pieces), +2V5_CML, and C401.
  - **THERM_N ×3:** gen fanned R481.1 before C298.1's fan via existed in the same loop, so the R481 sense entry didn't
    pre-empt it. r481_fan_fix puts C298.1's fan into the local entry.
  - **Ruling:**
    - Restore the lane's route, preferring the stub's via kept live by an In2 link, so rail_ends stays 0. Otherwise, a
      gated gen patch.
    - Pinning lane routes in rc3_lanes.json, so no stray via can steer them, is a Phase 2 patch.
    - New standing check, lanes_same: a run stops after the lanes stage if any lane differs from the base. fr5c =
      fr5b + the lane fix + r481_fan_fix.
- **Two lanes were held in place by dead copper; both are now pinned by a gated gen patch, and lanes_same is a standing
  check. fr5c is launched (coordinator, 2026-12-16 02:39 by `date`).**
  - **Trials:**
    - Putting back fr4's dead stub whole restores all 12 lanes.
    - Keeping only the stub's hop and via restores CLK_Q2, but REFCLK's middle via pair moves 1.2 mm. The stub's In2 run
      had been holding REFCLK.
  - **The pin** (gen/lanes.py + gen/rc3_lanes.json, agent 24's lane_pin.patch 570dabda530d, applied to gen/ for Phase 2;
    lanes.py 3c89f6fe7464, rc3_lanes.json fe928eb7d40e): a "pin" variant, only with DRONECHIRP_LANE_PIN=1.
    - CLK_Q2: In2 closed over the old via's square.
    - REFCLK: its In3 corridor's y-max cut from 61.0 to 59.55, where its own note puts the via pair.
    - Flag on: 12 of 12 lanes as on pp10, in the log and the copper. Flag off: nothing moves.
  - **lanes_same** (build/rc3/a24s/post/lanes_same.py):
    - In log mode it watches a run and kills it after the lanes stage if any lane moved.
    - In board mode it compares each lane's tracks, vias and return vias.
    - It finds 0 moved on fr4 and 2 on fr5.
  - **fr5c** = fr5b + r481_fan_fix with no steering copper (plan 7177bb46f6f4), with LANE_PIN, RAIL_TRIM and Q501D_TRIM
    on.
    - Pre-launch: laycheck 2 of 845 refused; gnss_clear the 3 known; rail_ends 0/0/0; fastbar 206.
    - fr5b is stopped (superseded). fr5's chain finishes for the heater checks on the trim flag.
  - **Lesson:** dead copper can be load-bearing. Removing it can change how gen routes something else, so after any
    copper removal, check that nothing generated downstream moved.
- **fr5c's rails board is clean; the Q501-D trim flag stays on (coordinator, 2026-12-16 03:07 by `date`).**
  - **fr5c laid early 163, local 750 and main 4615 rows.**
    - Only the 3 accepted SNS_SCL U505 rows were refused (fr5 had 29).
    - Every rail is whole. lanes_same: 12 of 12 lanes as on pp10.
    - Its post chain (the full bar, fast_nb with S_REF_MON fast, fanout_moves, lanes_same in board mode) is running.
  - **The Q501-D trim, checked on fr5's chain against fr4:**
    - heater_tj PASS: Q501 has 133.9 mm² in its window (134.2), Tj unchanged;
    - thermal 2.53 ps / 0.0174 dB, unchanged;
    - zone_pieces 0 FAIL, with Net-(Q501-D) one piece at 127.8 mm².
    - The flag stays on.
  - **The seeds** (r10_seeds_h with LANE_PIN, RAIL_TRIM and Q501D_TRIM) go after fr5c's full bar. seedpost now runs
    rail_cover, fanout_moves and lanes_same.
- **fr5c passes the full plan-test bar: the first revision-11 base with the band fully planned. Its seeds are running
  (coordinator, 2026-12-16 03:33 by `date`).**
  - **Results:**
    - kicad_rails: 0 rail nets in pieces. zone_pieces: 0 FAIL. rail_ends: 0/0/0.
    - heater_tj PASS; thermal 2.53 ps / 0.0174 dB; near_audit and decoupling PASS.
    - +3V3 worst at U750 1.833 %, J1.40 at 1.555 A.
    - pll_test: +2V5_CML 0.035 %, +3V3_PLL 0.778 %, +3V3_RF 0.663 %.
    - fast_nb: 0 runs over 4 mm, with S_REF_MON counted as fast.
    - lanes_same: 12 of 12 lanes, exact copper against pp10.
    - fanout_moves: 1 moved, D403.1's fan replaced by the planned tie, as intended.
  - **sealed_pads crashed on escape entries whose rows a later fix had emptied.** Agent 24's patch (caa5c204dba4)
    names and skips them, and is installed. Run that way: 0 sealed pads, 0 of 11 escapes failing.
  - **Seeds** a24s_r10s501/502 run on plan 7177bb46f6f4, with LANE_PIN, RAIL_TRIM, Q501D_TRIM and HALO_GNSS on.
    - Their finish chain adds rail_cover, fanout_moves and lanes_same.
  - The lane-0 EM box variants still running on r10s301 are a pre-check only. The GNSS EM verdicts are re-run on
    fr5c's chosen seed board.
- **fr5c's seeds leave 5 and 6 nets open. The finish found copper conflicts that the plan checks cannot see. KiCad's
  DRC is now a plan-test check, and the router may no longer reshape planned rows (coordinator, 2026-12-16 07:02 by `date`).**
  - **Results.** s501 (06:33) and s502 (06:36) are on plan 7177bb46f6f4.
    - Open nets on s501: SPI_MOSI, Net-(C509-Pad2), ATTA_LE, S_ALERT_N, Net-(Q501-G). s502 has 6 open.
    - Every rail is whole. dc passes: +3V3_RF 0.615 %, +3V3_PLL 0.668 %, +2V5_CML 0.033 %, +3V3 1.726 %.
    - Decoupling passes, which it did not on r10s301. lanes_same is 12 of 12.
    - fast_nb: 1 run, fixed in fr5d (the +3V3 seam).
    - Q501-G: agent 24's planned link is in fr5d (965e58e38763, plan test launched 06:56).
    - The open signal nets go to agent 23, one copper class at a time.
  - **DRC finds 8 conflicts on s501's finished board. KiCad's DRC finds 6 of them already on fr5c's planned board.**
    - S_REF_MON's F row (30.3, 9.8) and three of S_ALERT_N's B rows are inside 0.2 mm of J1's NPTH peg hole at
      (30.76, 9.04).
    - SNS_SDA's band via at (0.50, 53.80) is 0.5 mm from the west edge.
    - Two GND vias at (67.05, 46.20) and (66.70, 46.14) are 0.355 mm apart, centre to centre.
    - Two more items appear only on the plan: ATTB_LE's same-net vias 0.3-0.4 mm apart at (67.0, 137.1-137.5) and
      (40.3, 112.8-113.1), and a GND stub at (18.8, 97.4) touching FL2301-CELL's row.
    - The plan model that laycheck and gnss_clear use has no NPTH holes, no outline clearance and no hole-to-hole
      rule, so every plan check passed these.
    - **New check: tools/rc3/plan_drc.py.** It runs KiCad's own DRC and keeps only copper, hole, edge and
      hole-to-hole conflicts. It leaves out dangling rows and silk, and it leaves out same-net vias under 0.10 mm
      apart, which tidy merges.
      - It must report 0 on every plan-test board (rails.kicad_pcb with --rules RUN/hardware) and on every routed and
        finished seed board.
      - fr5c's plan has 9 conflicts; s501's routed board has 8.
  - **The router's tidy reshapes planned rows without a clearance check.** It made the other 2 conflicts:
    - +3V3_RF's corner at (73.5-74.5, 131.8-131.9) was cut into a diagonal against U303.8, a DNC pad;
    - ISNS_3V3's In2 end (32.2-32.3, 5.2-5.8) was joined diagonally against +5V_SZG's via at (32.7, 5.5).
    - Tidy also accounts for 11 of rail_cover's 18 missing rows, the 0.07-0.38 mm corner bits.
    - This breaks the full freeze, under which planned copper is the plan's. Ruling: tidy leaves every planned (hard)
      row alone. The change comes as a gated gen patch from agent 24, byte-identical with the flag off, and goes into
      the next plan after fr5d.
  - **rail_cover's other items:**
    - The two dead plan branches (+3V3_RF (49.94, 79.61)-(49.9, 81.2) and +3V3_PLL (67.1, 17.0)-(67.1, 15.6)) leave
      the plan in a separate, guarded pass: lanes_same and plan_drc before and after, because a dead stub has held a
      lane before (fr5).
    - After that and the tidy fix, rail_cover's bar is 0 missing, with moves under 0.5 mm allowed.
  - **sma_legs (new on s501): +5V's band row and via at (4.1, 47.15) is 3.56 mm from J703's pin, inside the 3.61 mm
    legs circle.** It is planned copper, so the plan moves it at least 0.1 mm further out.
  - **C381's decap_plan kind "old" becomes "none":** agent 24's gated gen patch, the same defect agent 23 fixed for C280.
    It removes a dead GND stub and widens Q501-G's tightest gap. It goes into the plan after fr5d.
  - **GNSS EM verdicts wait for a finished board that passes.** s501 has open nets and DRC conflicts in the J1 field
    and at the west edge. The lane-0 pre-check on r10s301 finishes as running.
- **Two gen patches installed for Phase 2: tidy keeps planned rows, and C381's dead ground stub goes. fr5d's seeds
  run with the tidy flag on (coordinator, 2026-12-16 07:17 by `date`).**
  - **gen/tidy.py** (06498b586f33): agent 24's tidy_hard.patch (00b9dba98367), gated by DRONECHIRP_TIDY_HARD=1.
    - With the flag on, a track whose two ends lie on a planned row of its own net and layer is hard, and so is a via
      on a planned via. Hard items are neither moved nor removed by snap_ends, the trims, dedupe or merge_close_vias.
    - snap_ends (tolerance 0.15 mm, board.py:484) caused both of s501's tidy conflicts and the +3V3 seam drift behind
      the fast_nb run.
    - Identity, flag off: byte-identical on s501's routed board (4ec7421fe5d2). Flag on: 5377 items hard, and tidy
      removes 5 items instead of 20.
    - gen/tidy.py is forked, not shared.
  - **gen/decap_plan.py** (9af196102034): c381_none.patch (32da413bc8cf), gated by DRONECHIRP_C381_NONE=1.
    - It carries agent 23's `kb != "none"` guard, which gen/ lacked; until now it was only in gen_rt0's line.
    - The plan's "GND C381.2 tie r11" joins C381.2 in place of the stub.
    - Identity, flag off: power_helper_sites' output is unchanged.
  - **Agent 24's fr5e fixes** (fr5e_a24_fix.json, db4a516c71f3):
    - C858's moved tie is deleted. rc3_split's lane-1 shunt via at (66.70, 46.14) stays, which removes the
      hole-to-hole pair.
    - FL2301.2's ground tie runs to the fan-out's own via spot.
    - J703's lone +5V via gets a planned twin at (4.75, 46.8), 4.35 mm from the pin. The 3.56 mm item had been
      grow_vias' twin, added at the finish.
    - The two dead branches go whole: the +3V3_PLL stub (5 rows) and the +3V3_RF pocket stub (2 rows).
    - C381.2's tie is planned as it was laid on fr5c.
  - **fr5d's seeds** use gen_fr5d with the tidy patch and DRONECHIRP_TIDY_HARD=1. They answer whether Q501-G closes
    and serve as the tidy patch's seed check, with plan_drc in seedpost.
  - **fr5e** = fr5d + these fixes + both flags + agent 23's open-net and J1-field rows. Its plan test must show plan_drc
    at 0 on rails.kicad_pcb.
- **Agent 23's fr5e rows plan 4 of the 6 open nets and clear its 7 KiCad conflicts. Net-(U501C--) and S_ALERT_N have
  no clean planned link. fr5e goes ahead without them (coordinator, 2026-12-16 07:30 by `date`).**
  - **The fix file** is a23_fr5e_fix.json (5e2c923df85d), applied after agent 24's db4a516c71f3.
    - Composed on fr5c: laycheck refuses 0 of 5621 rows; fast_nb has no new runs; gnss_clear lists the same 3 entries.
    - plan_drc leaves 1 conflict: the GND stub at FL2301 (18.8, 97.4). It is gen's fan-out, and agent 24's
      "GND FL2301.2 tie r11" moves it. The judge is plan_drc on fr5e's own rails board.
  - **Planned:**
    - DET_REF_T: 6.1 mm, 1 via.
    - SPI_MOSI: 15.8 mm, 4 vias, 5.8 mm on In2.
    - Net-(C509-Pad2): 55.6 mm, 6 vias, 14.3 mm on In2.
    - ATTA_LE: 58.6 mm, 4 vias, 19.5 mm on In2.
    - All In2 use is under the In2 exception, taken only where no other layer had room.
  - **J1's peg:** the S_ALERT_N and S_REF_MON rows go round it.
    - S_REF_MON is 0.09 mm longer (0.07 %), with the same 6 vias. R154's SI is not re-run; its margins (undershoot
      -0.32 V of -0.40, peak 3.79 V of 4.01) cannot move at that scale.
    - Its run beside S_RX_SEL is 1.8 mm at 0.25 mm, closest 0.17 at an angle. That is inside the J1 field's 0.16 mm
      rule.
  - **Other fixes:**
    - SNS_SDA's edge via moves to (0.57, 53.68).
    - ATTB_LE's near-duplicate via pairs are gone.
    - The SNS_SCL U505 rows are dropped, and the router's path stands.
  - **laycheck** (0f4f127db656) now checks the J1 pegs and mounting holes at 0.20 mm, the outline at 0.30 mm, and
    hole-to-hole at 0.25 mm, same net included. --holes-off gives the old behaviour.
    - It also gets S_REF_MON in its fast list, with the ruled exceptions.
    - gen's FAST_NAMES is not changed. fast_nb, which counts S_REF_MON as fast, is the gate on the finished board.
  - **fr5c's S_ALERT_N plan has 29 dead rows that end loose.** Agent 23's drop-only fix (xfix_sa.json, 102c5898f9c3)
    goes into fr5e, with lanes_same and plan_drc before and after.
  - **Net-(U501C--)** (U501C's inverting input, with C503 at U501 and R506 30 mm away by HEAT1_I).
    - The router's s501 route is 84 mm long with 8 vias.
    - The shortest clean link is 29 mm with 3 vias, about 20 mm of it on In2, and only gen's R146.2 GND fan-out via at
      (47.00, 115.60) blocks it.
    - A summing node 29-84 mm long, partly in the supply layer, is the wrong place for the long run. Agent 23's
      recommendation stands: R506 moves next to U501.9, so the long run is HEAT1_I, a low-impedance sense node.
    - This holds only if HEAT1_I then has a clean planned link without moving other gen items. Agent 23 quantifies
      that before the placement change, which is then checked on a pairs board built from it, with near_audit.
    - Otherwise the fallback is to re-site R146.2's GND via with a planned tie and lay the 29 mm link.
  - **S_ALERT_N.** Every layer, In2 included, is walled at y 64-66. The cheapest crossing (52.6 mm, 4 vias) crosses 6
    gen items: GND vias at FL801.5 (46.30, 40.85), (55.5, 66.9), (54.4, 69.0) and (49.56, 71.36), a +3V3 via at
    (53.0, 61.8), and S_RX_SEL's via (52.75, 62.45). Agent 23 compares three options with numbers:
    - (a) another U407 pin, whose escape faces the bus's south end or uses PPS_3V3's spare bus slot (netlist rc3_12
      and the firmware pin map);
    - (b) re-siting the named vias, each with its gate effect (shunt_gnd, gnd_pad_via, decoupling, fanout_moves);
    - (c) leaving it to the router, which failed on both seeds.
    - The option that can be verified with the least disruption wins.
- **R506 moves beside U501.9 (placement 10f10). S_REF_MON's rule at internal slots is 0.80 mm with a plane under it.
  S_ALERT_N stays on the same netlist (coordinator, 2026-12-16 07:59 by `date`).**
  - **R506** goes to (43.30, 101.37, 270, F): moves_10f10.json (2c63f56f8be6), r506_fix.json (99eb7ffdce89).
    - U501C's input node becomes 4.7 mm of F, with no In2.
    - HEAT1_I's new branch is 29.8 mm with 2 vias (B 3.8, In2 19.4 under the exception, F 6.5), 0.15 mm wide. It
      carries well under 1 mA, and the router already lays HEAT1_I at 0.15.
    - Composed on fr5e: laycheck 0 of 5647; plan_drc shows only FL2301's stub, which agent 24's tie moves; fast_nb,
      gnss_clear and analog_ref (HEAT1_I) unchanged. No other part or gen item moves.
    - Placement 10f10 is ef3e1da7358a; near_audit PASS. pp11 is building.
    - Agent 24 adds R506's NEAR row to gen/rc3_place.py (host U501, 3.0 mm, F) as a patch, after checking that the
      placement built with it is unchanged.
  - **S_REF_MON is now one of laycheck's fast nets** (7292c52a6a3b). Its rule at internal Edge.Cuts slots is new:
    0.80 mm from the slot edge, with an adjacent plane unbroken under the run. The 1.0 mm on the outer outline stands.
    - Inside the board, a slot has no free-space side like the outer edge. What the run needs there is its return
      plane.
    - In3 sits 0.2 mm under In2 and 0.4 mm over In4 GND.
    - The west-bus slot's 8 rows pass at 0.825-0.925 mm. Agent 23 confirms their plane cover, since In4 can be held
      back along the slots.
  - **S_ALERT_N:**
    - (a) A pin swap is no help. U407 uses all 48 pins, and the wall is the south edge of the y 30-66 band, 48 mm
      north of U407. There is no rc3_12.
    - (b) Moving gen items costs C149.2's nearest via (0.64 to 0.77 mm, on a low-noise rail) and a +3V3 via.
    - (d) is preferred if it comes out clean: re-draw 4 planned slow items (TX_EN_3V3's via, Q504-G's via and In3
      chain, REFBUF_SEL's In3 row) around a 48.1 mm all-In3 S_ALERT_N link. It moves no gen item, no part and no net,
      and laycheck, plan_drc, gnss_clear and fast_nb verify it.
    - S_ALERT_N's open-ended planned sides (about 96 mm) drop once its link lands.
- **S_REF_MON crosses the west bus's slot bridge for 4.06 mm on B with no adjacent plane, because In4 is held off the
  slots. It is accepted with In1 as the reference only if SI and crosstalk at the bridge pass (coordinator, 2026-12-16 08:03 by
  `date`).**
  - **Agent 23's extract** (s501, and fr5c + fr5e + R506 refilled): S_REF_MON's five B rows at x 16.2-17.1,
    y 29.4-32.8 have no In4, by gen's IN4_BELT, and no In3 or In2 under them, apart from 14 % of one row over +3V3.
    - The only plane is In1 GND, about 1.2 mm away across three dielectrics. Its edge is 0.15-0.52 mm past the trace,
      except for 0.33-0.38 mm at S_REF_MON's own via.
    - The two In3 rows at 0.925 mm have In2 GND and In1 over them, but 0.60 mm of the (18.4, 34.0)-(18.4, 36.8) run
      is off In2.
  - **The choice:**
    - (i) Re-drawing the rows on In3 or In2 means re-designing the bus.
    - (ii) A local In4 strip over the bridge is a change to the thermal design (the fin budget: 7.05 W against 7.2).
    - (iii) Accept In1 as the reference over 4 mm.
    - (iii) is taken if it verifies.
      - At 125 MHz with R154 at the source, a 4 mm discontinuity is about 25 ps, far under the edge's 0.5-1 ns.
      - The risk is coupling to the bus neighbours, which have no plane between them there.
  - **The checks, by agent 24's SI tools:**
    - R154's 144-case SI with the bridge section at its real impedance (B over In1 at about 1.2 mm). The bars are
      unchanged: monotonic, undershoot -0.40 V or better, peak 4.01 V or less.
    - Crosstalk from that section, solved in 2-D on the real stack (no In4, In1 the reference), onto every net within
      1.5 mm on any layer.
      - Logic victims: 0.30 V peak or less.
      - R_GA: within its ±75 mV vote window.
      - SNS_CML and other analog nets: each against its own input, with the filter named.
  - If either check fails, (ii) is studied with sim/thermal. The bridge's net count stays as it is.
  - **A wider scan for the same issue:** every fast single-ended net (FAST_NAMES plus S_REF_MON), on s501, for any
    stretch of 1 mm or more with no adjacent plane. This is pair_planes' test for single-ended nets.
  - laycheck 74b07f1d2541 counts slots at 0.80. FASTSLOT lines flag the rows whose plane cover must be checked from a
    fill.
- **S_ALERT_N has a clean planned link for fr5f (coordinator, 2026-12-16 08:05 by `date`).**
  - Agent 23's a23_fr5f_salert.json (d6bf4d546fb9) applies on fr5es + r506_fix. It changes no gen item, part or net.
  - **S_ALERT_N:** 75.4 mm with 1 via, from the west bus's end (8.0, 66.0) to its planned copper by U407.17: In3
    58.1, In2 17.3.
    - The In2 is under the exception. With REFBUF_SEL's row kept, no F, B or In3 link exists, and REFBUF_SEL has no
      re-link of its own.
    - S_ALERT_N drops 161.4 mm of dead or open-ended planned rows plus a 10.4 mm stub.
  - **TX_EN_3V3** is re-linked as F 1.3 + In3 14.6 mm with no via. That is 3.9 mm longer, with one via and one In2
    run fewer.
  - **Net-(Q504-G)** is re-linked as 17.9 mm with 1 via, 0.7 mm longer. Its nearest GNSS copper (G0_BP) is 4.90 mm
    away.
  - **Composed on fr5c + fr5e + R506 + xfix_sa:** laycheck 0 of 5632, FAST 0; dead.py 0 on the changed nets;
    plan_drc shows only FL2301's stub, which agent 24's tie moves; fast_nb and gnss_clear unchanged.
  - **fr5f** = fr5es + r506_fix + this, on placement 10f10. Every net open on s501/s502 now has planned copper or a
    plan fix.
- **Placement 10f10 is installed. R506's NEAR row is an audit gate, not a placer input (coordinator, 2026-12-16 08:07 by `date`).**
  - tools/rc3/placement_rc3_10f10.json (ef3e1da7358a) is 10f9 with R506 alone moved: (45.25, 129.06, 90, F) to
    (43.30, 101.37, 270, F).
  - **The NEAR row patch** (r506_near.patch, 77777a7271e0; gen/rc3_place.py to 35c0907e39e0) adds
    ("R506", "U501.9", "Net-(U501C--)", 3.0, "F", 0.2).
    - The full placer cannot run on rc3_11: it stops at revb_plan's C701/C801 check. Every placement since 9a has
      been made with place_moves, so the row serves near_audit only.
    - In agent 24's harness, the placer would re-site R506 at (43.91, 101.17, 0). 10f10's spot is nearer (2.08 mm
      pad to pad) but fails the placer's courtyard bounding-box test by 0.01 mm against C104.
    - KiCad's DRC on the real courtyard polygons passes at 10f10's spot. KiCad is the reference, so 10f10 stands.
  - **The patch waits for fr5e's and fr5es's chains** (on 10f9, still in nr5_chain) to finish their near_audit, since
    on 10f9 R506 is 30 mm from U501. It is then installed for Phase 2, and near_audit on pp11 must list R506 and pass.
  - **R506's reference text** lies over R104, C104 and C102: 5 silk items. The finish's label step or a silk ruling
    must clear them.
- **R506's NEAR row is installed** (gen/rc3_place.py 35c0907e39e0, held for Phase 2 with the other rc3_place
  changes). fr5e's and fr5es's chains had passed near_audit on 10f9 first (117/117). Only tools/rc3/near_audit.py
  reads the table. Agent 24 runs near_audit on pp11 with the row (coordinator, 2026-12-16 08:08 by `date`).
- **Finish-gate triage of s501, with rulings (coordinator, 2026-12-16 08:15 by `date`).** Agent 23's table is
  build/rc3/a23/r10/gates501/TRIAGE.md.
  - **(A) Already fixed by queued plan fixes, to be confirmed on fr5f's seeds:** pieces, DRC's 8, copper_short,
    sma_legs, fast_nb.
  - **lane_match fails on its eps_eff corners, not on its nominal.**
    - Signed lane 0 minus lane 1: -0.27, -5.19, +3.87, -1.05 ps. Lane 0 has 15.0 mm more outer and 10.8 mm less inner
      copper than lane 1.
    - Authorized: a gated gen/tune.py patch (agent 23, byte-identical with the flag off) that aims at the corners'
      midpoint, using pair_skew's per-corner means. That gives ±4.53 ps against 5.0.
    - The 0.47 ps margin is thin. Agent 23 also prices balancing the lanes' outer and inner copper, for the record.
  - **jlc:**
    - spacing_3w: 133 of its 365 pairs are a pair's own legs, because jlc doesn't match CLK_Q2P to Net-(U103-Q2_N),
      or CLK_Q0P likewise. That is a tool fix. The remaining 232 come with RC2.1's count.
    - acid_trap: 79 against RC2.1's 46. Acute joints on planned rail rows (+3V3 11, +3V3_RF 10) are chamfered in the
      plan. The rest come with numbers after that.
  - **netclass:** +2V8_GNSS goes to the Power class as a gated gen patch (agent 24), checked with plan_drc and its
    flag-off identity.
  - **(C) Planned copper, approved as one fix file (agent 23) for the plan after fr5f:**
    - in2: re-draw G1_INJP's In3 row between its vias (48.7, 63.8) and (42.58, 63.8), clear of G1_D's In2 line.
      That line must have In3 GND under it, and launch_check --in2 must pass on a filled board.
    - fast_return: return-via spots for the 15 fast vias outside the boxes (the bar is 30; it stands at 33).
    - power_vias_dc: twins, or 0.60/0.30 vias, for ISNS_CML (60.16, 15.44) and Net-(R510-Pad2) (38.80, 57.60).
    - cavity: 2-3 GND vias at the In3-In4 mode near (40.8, 92.9).
    - gnd_pad_via: GND vias for FL2304.3, FL3101.3 and FL2101.3 (3.02-3.03 against 3.0). These are in EM boxes, so
      they go on S6's list for the box EM re-run.
    - REF_MON_AC's In3 row moves out from under +3V3_RF/+3V3 (2.3 mm). It is the one wideband analog_ref net.
    - Checks: laycheck, plan_drc, gnss_clear and fast_nb. Items with no spot come back one by one.
  - **(D) Rulings:**
    - analog_ref: the other 9 nets are accepted on their filters. The NTC nets are 10 nF nodes into the ADS112C04's
      sinc filters. CML_SNS is 16.9 k with 100 nF, a 94 Hz corner. HEAT?_I are 0.5 Ω shunt nodes.
    - power_vias (checks): the 64 that dc.py's solved current clears are accepted on dc's numbers. The 2 left are
      planned, above.
    - choke_bypass, FB401: accepted, no rc3_12.
      - FB401 feeds ISNS_3V3, R498 (the 50 mΩ +3V3 shunt), then +3V3 with C409 (10 µF) and C410 (100 nF).
      - The bead's filter capacitors are the ones past the shunt. C410's 6.11 mm (1.1 mm over the 5.0 mm rule) adds
        about 1 nH, nothing against the bead's impedance. RC2.1 had the same.
    - pdn: U501 (+5V, 0.80 Ω flat), U812 (+3V3_RF, 1.0 Ω at 5 MHz) and R815 (1.35 Ω against RC2.1's 0.75) come with
      numbers: the part's transient current and the resulting ripple against its tolerance or PSRR in that band.
      Each is accepted if the ripple is 1 % of the rail or less there.
    - pair_planes: P2C_CLK and REFCLK run on B north of the cold slot with no In4, the same question as S_REF_MON's
      bridge. They join agent 24's bridge SI and crosstalk study. If any of the three fails, a local In4 strip goes
      to sim/thermal.
    - uncoupled: already ruled.
  - **(E) Already beat RC2.1:** return_vias, power_vias, shunt_gnd, edge_stitch, fence_density (19/33 against
    21/29), pdn's count, pair_planes' count, rules, jlc stitch. edge_stitch's 7 slot-edge gaps stay listed for S6.
  - **(B) sheet:** translate_board --hug after the finish, as planned.
- **Agent 23's gate fix file and the items with no cheap planned fix (coordinator, 2026-12-16 08:28 by `date`).**
  - **The file:** a23_gates_fix.json (10b75740c1c4), for the plan after fr5f.
    - 6 planned GND vias: TX0_P (14.0, 31.2), G1_MQB (53.8, 68.45), LOOP0_N (20.0, 72.25), INJ1_P (70.95, 63.9),
      FL2101.3 (6.7, 104.0), and a cavity via at (42.8, 91.85).
    - FF_EN_A's and SNS_SCL's rows are re-drawn round them.
    - fast_return goes from 33 to 29 (bar 30), with the outside-box items from 15 to 13.
    - Checks: laycheck 0 of 5643, FAST 0; plan_drc shows only FL2301's stub; fast_nb and gnss_clear unchanged.
    - In-box additions for S6's list: LOOP0_N, INJ1_P and FL2101.3, and the FF_EN_A and SNS_SCL rows.
  - **fast_return, the 13 outside-box items:** G0_D, G0_MQ, G1_D, G1_INJN, G1_INJP, G1_MQB (53.8, 66.95), LOOP0_N/P,
    OSCinM x2, REF_OUT2N, SQ_N x2 and TX1_P.
    - Every spot within 1.0 mm is gen fan-out, fast plan rows or a router ban, and the nearest GND vias sit at
      1.03-1.13 mm.
    - 1.0 mm is a proxy for the return path's inductance at a layer change. Each item is judged on what it protects.
      Agent 23 gives per item: the nearest GND via, the layer pair, the extra return-loop inductance over a via at
      1.0 mm, and its reactance at the net's highest frequency of interest.
    - Each is accepted at 2.5 Ω or less (5 % of 50 Ω).
  - **gnd_pad_via:** FL2304.3 (3.03 mm) and FL3101.3 (3.02 mm) against 3.0 are accepted. They are 1 % over, no spot
    within 2.9 mm can take a via, and the box EM on S6 models these pads.
  - **in2 (G1_D) is accepted on these conditions, unless a GNSS-centre gen move becomes cheap.**
    - G1_INJP's In3 row (the 1.8 k / 0.3 pF injection node) crosses about 0.5 mm under G1_D's In2 line, and no
      re-plan exists.
    - (a) In1 GND is unbroken over G1_D at the crossing, so G1_D keeps a reference.
    - (b) The crossing's capacitance is 0.03 pF or less, 10 % of C827's 0.3 pF.
    - (c) The lane-1 GNSS box EM on the release board includes the crossing.
    - Agent 23 reports (a) and (b).
  - **REF_MON_AC** is accepted as it is. It is an AC monitor under LDO-quiet rails. The best re-route only shortens
    its run under +3V3_RF from 1.7 to 0.95 mm and keeps it on analog_ref's list.
  - **power_vias_dc:**
    - ISNS_CML (60.2, 15.4) is accepted grown to 0.60/0.30 by the finish's grow step: 0.615 A on a 1.0 A drill.
    - Net-(R510-Pad2) (38.8, 57.6) carries heater string 1's 0.75 A on a 0.45/0.25 via rated 0.83 A (90 %), with no
      twin. Via-in-pad is allowed, so agent 23 checks a twin via in R510.2's own pad, joined to the route's next
      layer. If that doesn't fit, it comes back with the via's temperature rise at 0.75 A in the warm zone.
- **The lane-match tune patch is installed. Balancing the lanes' layer mix is studied for real margin (coordinator,
  2026-12-16 08:36 by `date`).**
  - **gen/tune.py** is now 0ae6aac688ce: agent 23's tune_lane_mid.patch (ae4f66b23e54), gated by
    DRONECHIRP_LANE_MID=1, held for Phase 2.
    - With the flag on, the lane match aims lane 0 minus lane 1 at the midpoint of its eps_eff corners, read by a
      second pair_skew run.
    - With the flag off, nothing runs. Identity was judged by canon.py (UUIDs masked, items sorted), because KiCad
      gives new tracks fresh UUIDs: the reference, the flag-off board and the finish's own 3_tune board are the same
      (bf0eb00be226).
    - On s501's kelvin board with the flag on: nominal 0.3 ps, corners [0.2, 4.7], so lane_match PASSES at 4.7 of 5.0.
    - The finish takes the flag from its environment, so the seeds' finish chain exports it. finish.sh is unchanged.
  - **The 0.3 ps margin is inside the corner model's own error** (its linear fit is within 0.4 ps), so it is no
    margin.
    - The spread comes from the lanes' layer mix: lane 0's data minus clock has 15.05 mm more outer and 10.84 mm less
      inner copper.
    - Agent 23's pricing:
      - TX1's 11.1 mm In2 run moved to F gives a worst corner of about 0.6 ps. It sits 0.1-1.4 mm outside the
        lane-1 box.
      - TX0's 9.6 mm F run moved to In2 gives about 1.2 ps, outside every box.
    - Next, agent 23 checks both for room (laycheck, plan_drc, fast_nb, gnss_clear, and the box edges).
    - The one that fits, preferring TX1 (it also takes a lane off In2), becomes a lane re-plan in rc3_lanes.json for
      a plan after fr5f's seeds. lanes_same is re-based on it.
  - (Note on 1aa15b8.) That commit of gen/tune.py also carried revision 10's two uncommitted hunks: GNSS_VICTIMS
    gains the splitter's arms, and the J?03 jacks join J701/J801. The release line already uses both. For Phase 2's
    three-way list, gen/tune.py counts as committed.
- **S_REF_MON's whole north run on B lacks In4, not only the bridge. A local In4 GND strip north of the cold slot
  fixes it. REFCLK and P2C_CLK pass as routed. +2V8_GNSS joins the Power class. fr5e passes (coordinator, 2026-12-16 08:48 by
  `date`).**
  - **The slot-bridge study** (agent 24, build/rc3/a24s/si/):
    - S_REF_MON's north rows run 30.06 mm on B from (16.4, 32.8) to the J1 via (29.7, 11.1), all with no In4. Z0 is
      98.5-128.3 Ω stretch by stretch, against 72.5 over In4.
    - On s501's real references, 5 of 144 cases fail on undershoot: -0.48 V against -0.40, all at the xfast corner.
      With In4 under the bridge alone it still fails (-0.45).
    - With In4 under the whole north run, and the bridge itself left on In1, it passes: 0 non-monotonic, -0.34 V.
    - Moving the run to F also passes, but F there is full.
    - Higher Rs makes it worse (56 Ω: 14 non-monotonic).
  - **Ruling: a local In4 GND strip,** 2.0 mm wide, under the north run from the slot's north edge (y 30) to the J1
    via. It joins lanes.in4_patches' box along the x 29.1 leg and is tied by 3-4 planned GND vias (none within
    1.5 mm along the diagonal (20.2, 28.4)-(29.0, 19.6)).
    - It lies wholly north of the cold slot: no copper on the bridge and no new path across the slot.
    - Thermal (sim/thermal unchanged, the strip added): +0.007 W at 1.5 mm, about +0.01 W at 2.0 mm, against the fin
      budget's margin. The strip across the bridge too would be +0.028 W, and isn't needed.
    - The patch: gen/lanes.py gated by DRONECHIRP_IN4_STRIP=1, laying rc3_lanes.json "in4_polys", byte-identical
      with the flag off.
    - Checks: laycheck and plan_drc on the board, and SI re-run on the strip as built.
    - Agent 23 places the GND vias, since it is S_REF_MON's corridor.
  - **REFCLK and P2C_CLK pass** with the board's real planes. REFCLK has 455.8 mV against its 350 mV need, with
    return loss -27.4 dB at 117 MHz. P2C_CLK has 343.2 mV against 100 mV, and its peak (587.6 mV against VIDIFF 600)
    is unchanged from the modelled planes. Both are 0 non-monotonic.
  - **Crosstalk:**
    - Every victim within 1.5 mm is 67 mV or less; the bar is 0.30 V. The worst is S_ALERT_N, from S_REF_MON.
    - R_GA passes on the real bus (±150 mV at U407.11, ±9 mV at the S/H).
    - The scan of every fast single-ended net on s501 finds 5 stretches with no plane: the 4 clock legs and
      S_REF_MON, all on B.
  - **+2V8_GNSS goes to the Power class:** gen/project.py is now 5b718193e53f, patch 62fcafaf55f6, gated by
    DRONECHIRP_P2V8_POWER=1.
    - Flag off: .kicad_pro and .kicad_dru are unchanged.
    - Flag on: plan_drc on fr5es is unchanged (0), netclass passes, and its 21 vias take the rails' roles (0 under
      0.45/0.25).
    - Its one planned row (0.30 mm, about 60 mA) is under Power's 0.5 mm default. rules_check lists that as info,
      which is accepted.
  - **fr5e and fr5es pass the full bar.**
    - Refused 0/0/0; plan_drc 0 (fr5d had 9); laycheck 0; lanes_same 12/12.
    - +3V3 1.830 %; PLL 0.794 %, RF 0.670 %, CML 0.035 %.
    - fast_nb 0; near_audit, decoupling and zone_pieces PASS.
    - The planned gates are 5 FAIL of 9, against fr5d's 6, with copper_short going from 5 to 0.
    - xfix_sa's drop moved nothing.
  - **pp11 near_audit with R506's row:** PASS, 118 rows. R506 is 2.085 mm from U501.9, within its 3.0 mm.
  - **fr5f** fails the 0-refused bar on 3 slow rows. With R506 gone, R435.1's +2V5_CML fan-out via found a new spot
    at (44.7, 129.2). **fr5g** (a1e0b660ec46) carries R435.1's fan-out as on 10f9, plus agent 23's gate fix file. It
    was launched 08:37 with DRONECHIRP_LANE_MID=1, and seeds follow on gen_fr5g.
- **fast_return's 13 outside-box items are judged by return-loop reactance. The G1_D crossing and R510's heater via
  are accepted (coordinator, 2026-12-16 08:48 by `date`).** Agent 23's files are in build/rc3/a23/r10/gates501/ret, xcap and fix.
  - **Method:** ΔL = (μ0·h/π)·ln(s/1.0 mm) against a GND via at 1.0 mm, and X = 2πf·ΔL.
    - h is the return planes' span: an upper bound with one via taking all the return, and a split estimate.
    - Frequencies: GNSS 1.6 GHz; lane nets 1.875 GHz (and 3.75); PLL nets 1.94 GHz (0.35/tr, from the LTC6957's
      LVPECL tr of 180 ps).
  - **10 items pass at 2.5 Ω or less on the upper bound:** G0_D 0.39, G0_MQ 1.79, G1_D 0.39, G1_INJN 0.50, G1_INJP
    0.51, LOOP0_N 0.60, LOOP0_P 1.72, OSCinM 2.08, SQ_N (41.2, 88.3) 1.40, TX1_P 0.70.
    - G1_MQB is 2.62 Ω as routed and 2.00 Ω with the fix file's GND via at (53.8, 68.45), so it passes with the fix.
  - **REF_OUT2N (41.83, 88.75)** is accepted on the split estimate, 1.57 Ω (upper bound 3.36). It is one leg of a
    differential pair whose partner via sits 0.71 mm away. The differential return runs through the partner, so the
    GND via carries only the common mode.
  - **SQ_N (35.80, 89.00)** is accepted at 2.72 Ω. It carries only the LVPECL emitter-bias branch to R107 (150 Ω to
    GND), where j2.7 Ω changes the branch's |Z| by 0.02 %. The one closer spot needs PLL_SYSREFREQ re-drawn, and the
    planner finds no link.
  - **G1_D (in2) is accepted.**
    - (a) In1 GND is 100 % filled over G1_D across the crossing, out to w/2 + 3w, on s501's finished board and on the
      fr5g model.
    - (b) The crossing is 0.034 pF against the 0.03 bar, by a 3-D Laplace solve on s501's own copper (checked
      against plate-plus-fringe, 0.029, and grid convergence).
    - With R813's 1.8 k, the injection into G1 rises 1.37 dB, with a static phase shift. The excess over 0.03 pF is
      0.25 dB.
    - No geometric fix exists: the jog threads between G1_D's via, its return via and G1_VT's via.
    - The injection is a calibration tone, and its level and phase are static per board. Bring-up must therefore
      measure G0's and G1's injection amplitude and phase per board, not take them from the schematic. This is added
      to HANDOFF section 7.
  - **Net-(R510-Pad2)'s lone via (38.8, 57.6)** is accepted.
    - It serves R511.1, not R510.2. Via-in-pad doesn't fit: the clean in-pad spots cross RX0's In2 pair, and the
      others are under R903's pad, 0.14 mm from +3V3 on In2 and 0.20 mm from a 0.5 mm In3 trunk.
    - IPC-2152 through dc.py's barrel model gives a 3.3 °C rise at 0.75 A, 68 °C at the zone's 65 °C hold, and a
      1.2 mΩ, 0.7 mW drop.
    - If the barrel fails, the heater string goes open, which is the safe direction.
- **Lane balance: neither move fits, and the midpoint tune stands as the fix (coordinator, 2026-12-16 08:52 by `date`).**
  - **Option 2 (TX1's In2 run to F) is blocked:** F carries G1_SP's 0.29 mm row across x 50-69.3 at y 34.8 (the
    P29 GNSS victim), ISNS_RF's 0.6 mm trunk, R495's shunt pads and F9PB_3V3. At most 0.5 mm of F is free.
  - **Option 1 (TX0's F run to In2)** needs In3 whole under the new In2 legs (in3_clear, launch_check --in2). In3 there
    carries the 7-net west bus, 30.5 mm of it in reach. Moving the bus west is blocked by TX0's return vias. Moving it
    east pushes it 0.8-1.6 mm into the lane-0 EM box. That is a bus re-plan plus a lane-0 EM re-run for a predicted
    1.8 ps worst corner, and is not taken.
  - **The midpoint tune stands** (DRONECHIRP_LANE_MID=1 in every finish; 4.7 of 5.0 ps on s501).
    - The tune's aim comes from pair_skew's own corner runs, the code the gate uses, so the linear model's 0.4 ps
      fit error does not enter the gate's result.
    - The corner spread moves only when the lanes' layer mix moves. lanes_same guards that, and every seed's finish
      re-reads it.
  - **Option (c)**, lane 1's clock CLK_Q2 F run to In2 (about 5.4 mm, predicted 2.8 ps), is checked for room after
    fr5g's seeds, at low priority. It sits in the GNSS centre's crowd beside the pinned CLK_Q2 lane.
  - **Bring-up:** measure lane-to-lane skew on the built board through the LOOP paths. Added to HANDOFF section 7.
- **S_REF_MON's In4 strip is built and passes. The lanes.py patch is installed for Phase 2 (coordinator, 2026-12-16 08:59 by
  `date`).**
  - **The strip:** strip.json (66cdc8061d34), 2.0 mm wide on the planned north run, from y 30.0 to the J1 via, 56 mm².
    It is grown into in4_patches' box along x 30 and round the GND via at (28.7, 11.7). Agent 23's 4 ties are
    761acc58d6e8.
  - **Built on fr5f's rails board and filled with the run's rules:**
    - The strip is one piece with 6 GND vias.
    - Its vertical leg joins the patch's fill along all 7 mm, so it is tied through the patch, not a loose finger.
    - The GND links are the same with and without the strip. plan_drc is 0; the one new KiCad line is the expected
      strip/patch zones_intersect.
  - **SI as built:** 77.8 Ω over the strip, the same as over a full In4 plane. 144 cases: 0 non-monotonic, min
    -0.35 V (bar -0.40), max 3.82 V (bar 4.01). PASS.
  - **Thermal:** +0.009 to +0.012 W against the baseline.
  - **gen/lanes.py** is now c58524b9c7da: in4strip_lanes.patch (223aa10e1c31), gated by DRONECHIRP_IN4_STRIP=1.
    - Flag off, nothing new runs, even when rc3_lanes.json carries "in4_polys".
    - It is held uncommitted with lanes.py's other Phase 2 hunks.
    - gen/rc3_lanes.json does not have "in4_polys" yet. It is on Phase 2's three-way list, because gen_fr5g's
      rc3_lanes.json already differs from gen/'s.
  - **fr5h** = fr5g's fix files + the strip's ties, on gen_fr5h (gen_fr5g + this patch + rc3_lanes_strip.json),
    with DRONECHIRP_IN4_STRIP=1.
- **fr5g fails the 0-refused bar on 3 slow rows. The cause is a gen ordering effect, and a gated skip list fixes it.
  fr5h becomes the main line (coordinator, 2026-12-16 09:06 by `date`).**
  - **Cause:** R435.1 gets both its planned early fan-out (a via on the +2V5_CML In2 rail's end) and a second via from
    the plane fan-out.
    - The fan-out skips a pad only if the pad's piece already reaches the pour. The rail end is laid at the rails
      stage, after the fan-out.
    - On 10f9 the fan-out's search happened to pick the planned via's spot. On 10f10, with R506 gone, it picks
      (44.7, 129.2), which refuses MON_2V5_CML's F row and HEAT_ARM's two In3 rows.
  - **Fix:** gen/routes.py is now 8b39fad4f2e0 (gen_fr5h's copy is 42eca70653da; the two differ by the gen_rt0 line):
    fanout_skip.patch (62771effd920), with
    DRONECHIRP_FANOUT_SKIP=R435.1 adding pads to that fan-out call's skip list.
    - Unset, it does nothing (the syntax tree is unchanged). Set to R435.1, it skips only that pad.
    - The patch is held for Phase 2. The flag's value goes into the release recipe, so the board stays reproducible
      from the repo.
    - The general fix, a fan-out that counts planned rail vias as reaching the pour, is a Phase 2 candidate and not
      taken now.
  - **fr5h** (launched 09:05) runs with FANOUT_SKIP=R435.1, IN4_STRIP, P2V8_POWER, LANE_MID, C381_NONE and TIDY_HARD.
    Its seeds are the main line.
  - **Two fr5g seeds may run now as a check only,** inside cores_ok, so the 10f10 routing result comes hours earlier.
    They are not release candidates.
  - r10_seeds_h.sh never passed C381_NONE. r10_seeds_i.sh passes it and checks each flag's patch in GEN. Seeds before
    fr5e were not affected.
- **spacing_3w pairs a pair's legs by pin function. acid_trap and pdn's three ports are ruled (coordinator, 2026-12-16 09:14 by
  `date`).**
  - **tools/rules_check.py** (shared; 0e0319ee2f85) is agent 23's rules_check_pairs.patch. _pin_partners pairs a part's
    F_N/FN/F- signal pins with F/F_P/FP/F+, so CLK_Q2P pairs with Net-(U103-Q2_N) and the samplers' CK/CKB etc. pair
    up.
    - s501: 365 to 254 pairs. RC2.1: 71 to 38.
    - On the ECP5's board, old and new give the same spacing_3w (688), and the whole report differs only in the
      order of two tied netclass counts. Pushed to the ECP5 with parity_check --push.
  - **spacing_3w's remaining 254 (RC2.1 38)** are lane and clock pairs beside slow nets.
    - RC3 gates that crosstalk with measured checks RC2.1 never had: fast_nb (0 runs), clk_clear (0 FAIL),
      gnss_clear, and the SI crosstalk cases (67 mV worst against 0.30 V).
    - The 3W/4W heuristic is judged by those gates. It is accepted, and re-spacing would mean re-planning the lanes.
  - **acid_trap:** s501 has 79 acute joints (RC2.1 46). The plan's 9 get doglegs (a23_acid_doglegs.json,
    5dd7afc8a00f, to agent 24), leaving 70: 50 involving the router and 20 from gen's own fan-outs.
    - Accepted as a DFM advisory, with the count recorded.
    - If the fab's own DFM review of the Gerbers, at order time, holds any of them, those are fixed then.
  - **pdn:** a failing port is judged by agent 23's zxi.py: the sum over the rail's ports of |Z|·dI, each load at its
    own current and in its own band, with a bar of 1 % of the rail.
    - U501 (TLV9064, +5V) passes: 13.3 mV from its own current. The heater strings' 74-235 mV through the shared
      feed is a DC shift, already inside dc's 1.9 % against 3 %, and it reaches the set point through 80 µV/V PSRR
      as 7-19 µV.
    - U812 (HD3SS3212 switch, +3V3_RF) passes: 2.6 mV, or 12.5 mV with the target's ADL5904 steps, against
      32.9 mV.
    - R815 (G1_Q's 49.9 Ω pull-up, +2V5_CML) is accepted. Noise from the other loads is 11 mV, under 25.1 mV.
      - Its own Q/QB term is 31.6 mV, but it is edge-synchronous: the pair's feed inductance against 100 Ω settles in
        about 32 ps, 12 % of a bit, so it shapes the edge rather than adding noise at the sample.
      - RC2.1's and G0's pairs sit at 27.6-28.4 mV.
      - Moving C834 to R815.1, as G0 has it, is noted for any later placement revision. It isn't taken now.
- **fr5g's full bar fails only on the 3 rows R435.1's second via refused, which fr5h's FANOUT_SKIP fixes.
  lanes_same's two "MOVED" lanes are intended GND vias (coordinator, 2026-12-16 09:33 by `date`).**
  - **fr5g:**
    - Rails whole, Q501-G whole, plan_drc 0.
    - dc +3V3 1.835 %; PLL 0.811 %, RF 0.666 %, CML 0.035 %.
    - fast_nb 0; decoupling, zone_pieces, near_audit (118), thermal (2.53 ps) and heater_tj PASS.
    - Planned fast_return goes from 54 to 50.
  - **lanes_same flags LOOP0 and REFCLK.** Each gained one GND via within its 1.05 mm via radius: agent 23's planned
    return vias at (20.0, 72.25) and (53.8, 68.45). The lanes' own copper is unchanged, so both are accepted.
    - A check that fires on intended changes gets ignored. After fr5h, agent 24 changes lanes_same so that an added
      GND via near a lane is info and a removed or moved one is MOVED. --allow is not used.
  - **The +3V3_HEAT via** at (47.10, 18.70) by C413.2 is refused on fr5f, fr5g and fr5h. +3V3_HEAT is whole by
    kicad_rails, so the planned item is dead. It is dropped or re-sited in the plan after fr5h, so the 0-refused bar
    counts no standing exceptions.
- **fr5h passes the full plan-test bar and is the main line. Its seeds s507/s508 launched 10:14. fr5d's seeds confirm
  the tidy fix and Q501-G. The finish's grow step has a duplicate-via bug (coordinator, 2026-12-16 10:16 by `date`).**
  - **fr5h:**
    - Refused 0/0/0/0; laycheck 0 of 5681; rails whole; Q501-G whole.
    - plan_drc 0 (+1 info: the strip meets the In4 patch).
    - lanes_same 12/12 with 2 ADDED GND (the new tool, installed). near_audit 118/0.
    - dc +3V3 1.834 %; PLL 0.808 %, RF 0.668 %, CML 0.035 %.
    - fast_nb 0; decoupling, zone_pieces, thermal (2.53 ps), heater_tj and sealed PASS.
    - The In4 strip on fr5h's own board is one piece with 6 GND vias. SI as built passes (min -0.35 V).
    - The standing +3V3_HEAT refusal is being fixed by h33r (a re-sited twin via; plan test running).
  - **fr5d's seeds s503/s504** are a check only, without fr5e's rows:
    - Q501-G is whole on both, and rail_cover is 0 missing (s501 had 18), so TIDY_HARD works.
    - Open: SPI_MOSI, ATTA_LE and S_ALERT_N, which fr5e+ plan, and SWDIO on s503, new. fr5h's seeds show whether
      SWDIO recurs.
  - **The grow bug:** plan_drc on s504 is 6 after 10_fence and 40 after 11_grow.
    - checks.py's power_vias lists 18 +3V3_RF vias twice. grow_vias then records a twice-listed via's "old" size
      after growing it once, so every undo restores 0.60/0.30 and the last sweep skips it.
    - The fix is grow_dedup.patch (2a04fedbec99), gated by DRONECHIRP_GROW_DEDUP=1 and AST-identical with the flag
      off. It is installed once its replay on s504's 10_fence board shows plan_drc back at 6.
    - checks.py's duplicate rows may also inflate the power_vias count. Agent 24 checks that.
- **The grow fix is installed. Stacked same-net vias are a real defect, and plan_drc now counts them. fr5i adds the
  source fix (coordinator, 2026-12-16 10:30 by `date`).**
  - **tools/rc3/grow_vias.py** is now 8ab84f851d35 (grow_dedup.patch, DRONECHIRP_GROW_DEDUP=1). Replayed on s504's
    10_fence board, plan_drc is back to the same 6 conflicts as 10_fence (40 unpatched), with 0 +3V3_RF vias among
    them. s507/s508's seedposts export the flag.
  - **The cause:** the duplicated rows were real stacked vias, two via objects of one net and size at one spot, which
    means two drill hits.
    - fr5h's planned board has 37 pairs: 17 +3V3_RF and 7 +3V3 on planned pocket via rows, frozen from router copper
      that included the plane fan-out's vias, 8 +2V8_GNSS, and others.
    - The planned-row loop lays a via without looking for one of its own net already there.
  - **plan_drc had hidden them:** it left out holes_co_located on the theory that tidy merges them.
    - That held for s501, whose finished board has 0.
    - Under DRONECHIRP_TIDY_HARD, both stacked vias are hard, so tidy no longer merges them. s504's finished board
      keeps 26.
    - tools/rc3/plan_drc.py (27c422ca9285) now counts co-located holes. On s504's finished board: 66 conflicts, the
      26 stacked and the grow bug's 40.
  - **Fixes:**
    - **gen/routing.py** 2f7eb49eb642 (routing_stack.patch, DRONECHIRP_VIA_NOSTACK=1, held for Phase 2): Router.via
      returns the via already standing at that spot instead of adding one.
    - **tools/rc3/checks.py** 0c45b02a02e5 (checks_stack.patch, DRONECHIRP_PV_STACKED=1): power_vias counts a stacked
      pair once and lists the second via as its own fault. Flag off, its JSON is byte-identical.
    - With the flag on, fr5h's planned board shows 9 trunk spots that were really lone.
  - **fr5i** = fr5h + the +3V3_HEAT re-site (h33r) + VIA_NOSTACK.
    - Its bar adds 0 co-located holes on the plan board.
    - No caller may remove a via that Router.via returned as already standing: a refused row's undo must not take
      another item's via. Agent 24 checks this in the code, and kicad_rails and the dc checks confirm it on the
      board.
  - **s507/s508** (fr5h, no VIA_NOSTACK) will finish with stacked vias. They count for open nets and the finish's other
    gates, not as release candidates.
- **h33r passes and the +3V3_HEAT re-site is installed. VIA_NOSTACK v2 and tidy's twin merge are installed. fr5i is
  launched (coordinator, 2026-12-16 10:38 by `date`).**
  - **h33r** (fr5h + DRONECHIRP_HEAT33_VIA=resite):
    - revb and every stage refuse 0, so the standing +3V3_HEAT refusal is gone. kicad_pieces is 0 on +3V3_HEAT,
      Q501-G and +3V3_RF.
    - The twin trunk via at (46.85, 18.9) pairs the via that carried 0.75 A alone. C413.2 gets its GND via in its own
      pad, so its NR/SS path is unchanged (0.96 mm, 0 vias).
    - PLL 0.770 %, RF 0.664 %, +3V3 1.834 %; everything else as fr5h.
    - plan_drc gives 35, all co-located holes. fr5h's own board gives the same 35 under the new tool, so fr5h's
      recorded 0 becomes 35.
    - gen/rc3_supply.py is now 0848c80d66fc (heat33_via.patch 2635ce5af1a7), held for Phase 2.
  - **VIA_NOSTACK v2** (gen/routing.py 5677d30b65a4, held for Phase 2).
    - v1 returned the standing via and added no item, so undo-by-position (items[-1], items[n0:]) could have hit
      another item.
    - v2 appends an inert stand-in item and records the borrowed index. A unit test covers the undo patterns, a
      different size at the same spot, and flag off.
  - **tidy's twin merge** (gen/tidy.py 6a4ff1249b7f, DRONECHIRP_TIDY_DEDUP=1).
    - Exact twins (same net, size, drill and span, within 0.001 mm) merge even under TIDY_HARD. The kept one is
      protected first, then hard. No copper moves.
    - On fr5h's planned board it removes 38, leaving 0 stacked.
  - **Why 15_clean left s504's 26:** clean_drc's first round merged 24 of them along with 59 other deletions. The
    round raised KiCad's unconnected count from 6 to 8, so the whole round was undone and every touched item barred
    from retrying.
    - A round-level undo throws out good merges with the bad edit. Making that undo per item is a finish-tool
      candidate after release closure.
  - **Planned pocket tracks may be doubled too.** NOSTACK covers vias only, so agent 24 counts exact doubled tracks on
    fr5i.
  - **fr5i** (launched 10:38) = fr5h's plan on gen_fr5i, with HEAT33_VIA=resite, VIA_NOSTACK=1 and TIDY_DEDUP=1. Its
    bar adds plan_drc 0 counting co-located holes, 0 stacked (PV_STACKED), and dc equal to fr5h's.
- **Doubled tracks, the same defect as the stacked vias, fixed the same way. fr5j (fr5i + TRACK_NOSTACK) is the
  likely seed line (coordinator, 2026-12-16 10:43 by `date`).**
  - **The count:** fr5h's planned board has 173 exact doubled-track spots, and 161 survive s504's finish.
    - +3V3_RF has 96 and +3V3 42 on the planned pocket rows; +3V3_PLL 10, and a few on signal escape stubs.
    - The plan JSON repeats only 3 segments. gen lays the rest twice.
    - Tidy kept them for the same reason as the vias: both copies are hard.
  - **Effect:** the DC model counts each copy, so dc read slightly low. Deduped, fr5h is PLL 0.807 %, RF 0.675 %,
    CML 0.035 %, +3V3 1.834 %. These are the reference for "dc unchanged".
  - **Fixes:**
    - gen/routing.py 9fcdfab2819c (track_nostack.patch 7575ceb24344, DRONECHIRP_TRACK_NOSTACK=1, held for Phase 2):
      Router.track returns a standing identical track, through an index and with the same inert stand-in as
      VIA_NOSTACK.
    - gen/tidy.py d9e920b0b999 (tidy_dedupe_tracks.patch 579ed232bc9e): DRONECHIRP_TIDY_DEDUP now also removes an
      exact twin of a hard track. On fr5h's planned board: 151 removed, 0 left, KiCad unconnected unchanged.
      Extending the flag rather than adding one is accepted, since nothing has run with it yet.
    - Unit tests and flag-off identity are as for the vias.
  - **fr5j** (launched 10:42, beside fr5i) adds TRACK_NOSTACK. Its bar adds 0 doubled tracks and 0 stacked vias
    (dup_tracks.py). If both pass, fr5j's seeds are the main line.
- **fr5i passes the full bar with 0 stacked vias and plan_drc 0, co-located holes counted. fr5j cuts doubled tracks
  from 173 to 5. s507's routed board opens a different small set (coordinator, 2026-12-16 11:31 by `date`).**
  - **fr5i** (11:29):
    - Refused 0 at every stage; rails whole; plan_drc 0 (fr5h 35); 0 stacked.
    - dc, deduped: PLL 0.783 %, RF 0.676 %, CML 0.035 %, +3V3 1.834 % (fr5h 0.807 / 0.675 / 0.035 / 1.834).
    - Gates as fr5h. power_vias' flag-off count drops from 209 to 192 with no copper change: fr5h's twins had been
      counted twice.
    - Runtime 25 min, no slowdown.
  - **fr5j's 5 doubled-track spots:**
    - One exact double that v3's millimetre key missed at a half-micron coordinate. v4 (gen/routing.py 6bd50eb50b50,
      track_nostack_v3_to_v4.patch 37dd14abd90d) keys on board nanometres. It is installed for Phase 2, while fr5j's
      seeds run the tested v3, whose tidy merges that one.
    - Four near-twins 0.2-0.5 µm apart: a plan row's end rounded to 0.001 mm in the JSON beside the pad's true
      centre. They are one piece of copper each with no DC effect, and are accepted as they are.
  - **s507** (fr5h, routed, before the finish) leaves GND (2 links), Net-(U102-VregIN), Net-(C507-Pad1) and SWCLK
    open.
    - Every net open on fr5c's seeds is now closed. The router's failures have moved to a different small set.
    - This is the pattern the stopping rule watches. Judged on the finished boards of s507/s508: fr5c's seeds left
      5-6 open.
    - Each open net gets agent 23's copper-class diagnosis, as before.
- **fr5j passes. Its seeds s509/s510 are the main line, launched 11:34. Three dead pocket stubs come to light, and
  two opens on fr5h's seeds look deterministic (coordinator, 2026-12-16 11:37 by `date`).**
  - **fr5j:** fr5i's bar plus 0 stacked and dup_tracks 5 (the accepted near-twins and one exact double that tidy
    merges). dc: PLL 0.770 %, RF 0.674 %, CML 0.035 %, +3V3 1.834 %. s509 carries HEAT33_VIA, VIA_NOSTACK,
    TRACK_NOSTACK and TIDY_DEDUP.
  - **rail_ends shows 3 loose ends** that the doubled copies had hidden: B pocket stubs ending on nothing from U414.5
    (+3V3, 0.56 mm), U417.1 and U417.16 (+3V3_RF, 0.69 mm each).
    - They are same-net stubs on their own pads, harmless electrically, but under TIDY_HARD they stay as dangling
      copper.
    - Agent 24 drops them from the pocket rows in the next plan, with a rail_ends bar of 0.
  - **fr5h's seeds, routed and before the finish:**
    - s507: GND x2, U102-VregIN, C507-Pad1, SWCLK.
    - s508: GND x2, U102-VregIN, S_RX_SEL, C507-Pad1.
    - GND's 2 links (at board (49.85, 59.6)) and U102-VregIN open at the same points on both seeds, so they are
      deterministic, likely walled by planned copper. Agent 23 diagnoses them from the finished boards with the rest.
- **fr5h's two opens that recur on every seed have a plan fix, and one of them came from an earlier fix
  (coordinator, 2026-12-16 11:55 by `date`).**
  - **GND x2 at board (49.85, 59.60):**
    - The B copper beside J802.2's NE leg and C836.2 is narrower than the pour's 0.25 mm minimum width, and neither
      pad had a track.
    - It was open before the finish on every r10 seed, s501 to s508, and the finish mended it with vias each time.
    - The fix plans two 0.25 mm B tracks (0.86 mm and 0.89 mm) to the GND via already at (50.70, 59.50).
  - **Net-(U102-VregIN) at board (42.25, 83.94):**
    - Agent 23's fr5e SPI_MOSI escape (In3 run and via at (45.0, 90.6)) took the only free corridor that s501 had
      routed VregIN through. It is open from s505, the first seed on that escape, onward.
    - This is a real case of one fix opening another hole. The fix plans both nets:
      - VregIN on s501's routed link: 7.88 mm, 2 vias.
      - SPI_MOSI re-escaped: 19.50 mm, 2 vias, replacing 20.55 mm and 4 vias.
    - SPI_MOSI's new escape uses In2 for about 10.6 mm (5.6 before). No F/B/In3 link exists in the box, and the
      board-wide one is 72.8 mm with 5 vias.
    - In2 carries the supply pours, so the In2 run is accepted only if the plan test shows zone_pieces and dc
      unchanged against fr5j.
  - **Fix file** build/rc3/a23/r11/open507/a23_open507_fix.json (1799af32f9a2), on plan_fr5j_stubs.json:
    - laycheck 0 of 5682 refused; plan_drc 0, co-located holes counted;
    - VregIN whole; GND 8 links -> 6, with nothing new;
    - fast_nb identical.
  - The fixes for the opens that vary by seed (C507-Pad1, SWCLK, S_RX_SEL) go on top, and all of it lands in one
    next plan.
- **Corridor check: two of fr5h's recurring opens came from fr5e's own escape fixes. Every new planned row is now
  checked for the corridors it takes from other nets (coordinator, 2026-12-16 12:12 by `date`).**
  - **The tool:** build/rc3/a23/r11/tools/corridor.py. For each row a fix adds, it lists other nets' routed copper on
    finished boards that the row now occupies. It then compares each such net's free path with and without the fix,
    using a box margin of 12 mm, calibrated.
  - **open507 fix (1799af32f9a2), held, not planned:**
    - **SPI_MOSI's In2 run** crosses only the GND In2 fill. zone_pieces is 0 FAIL, every supply pour has identical
      area, and GND In2's main piece stays whole (3188.8 -> 3176.4 mm²). That part passes.
    - **But its escape takes corridors:**
      - VTUNE_MON's free path goes from 30 to 55 mm.
      - SWDIO's goes from 84 to 122 mm, and SWCLK's from 81 to 119 mm. Both had already routed 127-131 mm detours.
  - **Retro check on fr5e's fix:**
    - Its C509-Pad2 escape sits on s501's C507-Pad1 corridor. C507-Pad1 is open at the same point on every seed
      since fr5e (s505-s508).
    - s501 had routed C507-Pad1 and left C509-Pad2 open. fr5e reversed that: one net's room, two nets.
    - With fr5e's VregIN case, this answers part of the owner's prompt 104 plainly: some of the round-to-round
      shuffling was fixes taking other nets' corridors.
  - **Rule from here:**
    - Every fix file passes corridor.py on at least 4 boards (finished and routed).
    - Any net whose free path a fix removes, or lengthens by more than 10 mm, gets planned copper on its new path in
      the same file, or the fix is reworked.
  - **Agent 23's combined file will:**
    - plan SWCLK direct: 13.3 mm, 1 via, at the 0.15 mm clearance that laycheck and plan_drc judge;
    - plan SWDIO direct if a path exists;
    - plan VTUNE_MON's 30 mm path before re-searching SPI_MOSI;
    - settle C507-Pad1 against C509-Pad2.
    If C507-Pad1 and C509-Pad2 can't both have planned copper, the cut names the gen fan-out in the way, and it
    comes to the coordinator as a fan-out, placement or board-size question.
- **s507 finished. Finished-board open nets by round, and how the stopping rule is applied (coordinator, 2026-12-16 12:24 by
  `date`).**
  - **s507** (fr5h): 3 open nets, U102-VregIN, C507-Pad1 and SWCLK. The finish joined GND's 2 links, as on every
    earlier seed.
  - **Open nets on finished boards, by plan round:**

    | Round | Seeds | Open nets |
    |---|---|---|
    | fr5c | s501, s502 | 5, 6 |
    | fr5d | s503, s504 | 4, 5 |
    | fr5g | s505, s506 | 2, 2 |
    | fr5h | s507 | 3 (s508 pending) |

    - VregIN and C507-Pad1 are open on every seed from fr5g on. Both were displaced by fr5e's escapes, and both now
      have planned fixes.
    - SWCLK appears on one seed only.
  - **The stopping rule:**
    - fr5h and fr5j carried no open-net fixes. They fixed defects: the In4 strip, the fan-out via, stacked vias,
      doubled tracks and the heater via.
    - The rule is applied to rounds that carry open-net fixes. The next is fr5k, which carries the combined
      corridor-checked fix.
    - fr5k's finished boards must go below 2 open nets. If fr5k and the round after it both fail to, the work
      stops and goes to the owner with 8 layers, an I2C expander, or local board growth, each with numbers.
    - This reading was stated before fr5k's result, and is reported to the owner as such.
- **s507's gates against s501's triage. fr5j's seeds route to the same 4 opens. What goes into fr5k (coordinator,
  2026-12-16 12:33 by `date`).**
  - **Gate diff** (build/rc3/a24s/rc11/gdiff/s507_GATE_DIFF.md):
    - **Same as triaged:** in2, sheet, analog_ref, pdn (the same 11 ports, R815 1.35), power_vias_dc 2, shunt_gnd 8,
      uncoupled 11, choke_bypass.
    - **Fewer:** pieces (s501's 5 all cleared), checks 10 -> 7, fast_return 33 -> 28, gnd_pad_via 3 -> 2, netclass,
      fast_nb, stitch 26 -> 25.
  - **The regressions:**
    1. **drc's 22 dangling and 2 hole_to_hole:**
       - 15_clean's round 1 tried to delete both twins of each stacked pair along with the dangling items. That raised
         unconnected from 3 to 5, and the whole round was undone.
       - fr5j's seeds carry 0 stacked vias, so round 1 should go through there.
       - Four planned rows end on nothing: THERM_N B 3.95 mm, F9PB_3V3 F 3.0 mm, MON_2V5_CML In2 1.5 mm, and ESC R512.2
         F 1.97 mm. If they show again on fr5j's finished boards, they are dropped in fr5k.
    2. **edge_stitch 7 -> 5 is a false clear:** both gaps are closed by dangling GND vias. The real count is 7, as
       triaged.
    3. **cavity:** an In1-In2 mode at 11.15-11.21 GHz, 11.2 mm², centred at (39.7, 97.4), strongest via SQ_P. It has
       been there since fr5d (s504 too).
       - This is within 1 % of the 3.75 GHz clocks' third harmonic (11.25 GHz).
       - It is fixed in fr5k, not accepted.
    4. **return_vias:** the planned return vias of G1_MQB (53.80, 68.45) and TX0_P (14.00, 31.20) don't join B's fill.
       Fixed in fr5k.
    5. **pair_planes:** GTP TX1 P on In3 runs 1.8 mm with no plane below at (45.1-46.6, 38.6). It was 0.8 mm, under
       the 1 mm bar. Fixed in fr5k with an In4 patch or by re-planning.
    6. **fence_density 19 -> 21:** ROW_AB_OUT and ROW_BC_IN each lost fence vias, leaving 4.8 mm gaps. Planned fence
       vias go in fr5k if the gaps can be filled without corridor hits.
    7. **power_vias 66 -> 103:** 36 items are stacked twins that fr5j removes. The 12 new spots are all cleared by dc.
       Accepted on dc, as before.
    8. **spacing_3w:** 365 -> 249 overall, with new pairs at REFCLK_N/S_TX_EN, ROW_AD_OUT and ROW_BD_OUT. fast_nb is 0
       and clk_clear 0 FAIL. Accepted under the existing ruling.
    9. **acid_trap:** 77, 18 of them new router corners. Accepted as a DFM advisory.
  - **s509/s510** (fr5j, routed): 4 nets in pieces each, the same as s507: GND x2, which the finish joins, U102-VregIN,
    C507-Pad1 and SWCLK.
    - plan_drc 0, 0 stacked, and 9 sub-micron near-twin tracks, none exact.
    - The two boards differ (10361/2864 against 10336/2858 tracks/vias), but the opens are the same. The open set is
      deterministic on this plan, and agent 23's combined fix covers all three.
  - **fr5k** = fr5j + agent 24's stub drop + agent 23's combined, corridor-checked open fix + the fixes for items 3-6
    above (agent 24). One plan test, then seeds. Its finished boards must go below 2 open nets (the stopping rule).
- **Agent 24's fr5k fixes are accepted. s508 finished with 3 open (coordinator, 2026-12-16 13:21 by `date`).**
  - **Fix file:** build/rc3/a24s/rc11/fr5k/fix/a24_fr5k_fix.json (887d6d601653): 8 GND vias at the rails stage, on
    plan_fr5j_stubs.
    - laycheck 0 and plan_drc 0, alone and stacked on agent 23's draft.
    - corridor.py on 5 boards: every net it touches keeps a free path, with pass-A cost up by at most 0.6.
  - **Cavity at 11.15 GHz:**
    - It is bounded by an In2 GND island (plan 36-44 x 94-99) whose three +3V3_RF vias stayed 0.45 mm, as stacked
      pairs that grow_vias would not grow. On s501, and on s509 (no stacks), they grow to 0.6 and the mode is not
      flagged.
    - **Stitch via A at (40.5, 97.5) is accepted:** on s507 the mode goes to 11.53 GHz, drive 0.46 -> 0.26, |Z| 230 ->
      140 Ω, not flagged; on s501 |Z| goes 84 -> 64 Ω.
    - **Bar on fr5k's finished boards:** not flagged at k=8 or K=24, and |Z| at 11.25 GHz no higher than s501's.
    - The In2 keep-out alternative is a gen change, kept in reserve.
  - **The cavity gate has a blind spot:** at K=24 a second In1-In2 mode appears by REFCLK2_P (11.11 GHz, drive 0.31,
    s504/s507), which the gate's k=8 misses.
    - Its candidate via was dropped, since it would move s501's pocket mode onto 11.25 GHz.
    - Agent 24 rechecks it on s509 at K=24, and costs the gate at K=24.
  - **Return vias (G1_MQB, TX0_P) are accepted:** B is not a reference plane of either transition. G1_MQB goes F <->
    In3, and its return via joins In1, In2 and In4. TX0_P goes In2 <-> In3 in the cold-slot bridge, where only In1
    has fill.
    - return_vias' "unjoined on B" is the wrong test for transitions that don't reference B. Making the gate judge the
      transition's own reference planes is a finish-tool candidate.
  - **TX1 off-plane:** a second In4 polygon at plan [49.5, 27.0]-[61.8, 30.0] (gen_fr5k's rc3_lanes.json
    9f4796cc6c8b) takes pair_planes' TX1 stretch from 1.8 to 0.0 mm, with thermal unchanged.
    - Phase 2: gen/rc3_lanes.json gets "in4_polys" with both polygons.
  - **Fences:**
    - ROW_AB_OUT goes back to s501's 14 vias (1.50/mm).
    - ROW_BC_IN gets 19, with its 4.8 mm west gap staying in the triage (+2V5_CML's In2 rail, PPS_3V3/TX_EN_3V3).
    - ROW_BB_IN gets 3 vias.
  - **The 4 "dead rows"** are row overhangs, an unused escape, and the router's doubled track. Accepted. The optional
    trim (408bc08378e5) is used only if they show on s509/s510.
  - **s508** (fr5h, finished): 3 open, U102-VregIN, S_RX_SEL and C507-Pad1. SWCLK joined.
    - fr5h's finished boards are 3 and 3. That round carried no open fixes.
    - A seed-specific In2-In4 mode at 3.643 GHz (drive 0.77), near the 3.75 GHz fundamental, by REFCLK2_P. It comes
      from a fill void that s508's VTUNE_MON In3 route opened.
    - fr5k plans VTUNE_MON, and its finished boards' cavity gate must show no such mode.
- **Agent 23's combined open fix v8n is the stacking base for fr5k. C507-Pad1 waits 30 min for option 0' (coordinator,
  2026-12-16 13:33 by `date`).**
  - **v8n** (build/rc3/a23/r11/open507/v8n_fix.json, 79fbd4e494da) plans:
    - GND at J802/C836;
    - VregIN;
    - VTUNE_MON: 29.2 mm, 3 vias;
    - SPI_MOSI's new escape: 24.0 mm, 3 vias, In2 through GND In2 only, which stays one piece;
    - SWCLK direct: 13.9 mm, 1 via, Default netclass 0.15 mm.
    It deletes the fr5e SPI_MOSI escape. SWDIO is not planned: its candidate sealed HEAT4_SET on every seed.
  - **Results:**
    - laycheck 0 of 5703 refused; plan_drc 0; zone_pieces 0 FAIL.
    - Corridor bar passes on 6 boards: the worst is SWDIO +7 mm, and no net is removed or lengthened over 10 mm.
  - **C507-Pad1 against C509-Pad2:**
    - Option 0 (C509-Pad2 re-planned, 72 mm) fails the corridor bar: it removes C504-Pad1 and C506-Pad2 and adds
      12-16 mm to HEAT4_SET.
    - Option 0' (C509-Pad2 at 103 mm, holding those nets) is running. C509-Pad2 is U501.7's output, so the length
      costs little.
    - If 0' fails, option (b) rotates C507 so pad 1 faces R523, as a one-part placement change. The coordinator
      approves its evaluation, with regenerated fan-outs and the full gate set. Installing it is decided on the
      results.
    - Growing the board doesn't help: the bottleneck is 26 mm or more from every edge.
  - **fr5k's plan test** launches when 0' reports, with or without it. Meanwhile agent 24 stacks v8n with its own
    fixes and checks the stack (laycheck, plan_drc, corridor).
  - **Nets in this region without planned copper or a checked free path, with v8n:** C507-Pad1, plus SWDIO and
    S_ALERT_N, where pass A is stricter than the router. SWDIO routes at about 130 mm on s507/s509/s510.
- **fr5k's stack passes its checks. The cavity gate's mode count becomes a flag, run at K=24 from fr5k. A clean_drc
  bug is found (coordinator, 2026-12-16 13:48 by `date`).**
  - **The stack:** v8n + a24_fr5k_fix + a24_fr5k_trim (97daf263c7c1), giving gen_fr5k/rc3_slow.json 1bb0e8c87937.
    - laycheck 0 of 5710 refused; plan_drc 0.
    - corridor.py on 6 boards: no free path lost. The 4 no-path lines (SWDIO on s501/s504/s508, S_ALERT_N on s504)
      are the same without the fix.
  - **sim/pi/cavity.py** 8cd251812d14 -> the patched copy (cavity_k.patch, DRONECHIRP_CAVITY_K, default 8).
    - It is shared and installed in both repos.
    - With the flag off, the gate gives the same frequencies, drives and flags.
    - K=24 costs +16 % (178 s against 154) and finds REFCLK2_P's 11.11 GHz In1-In2 mode, which k=8 misses.
    - fr5k's seedposts run with DRONECHIRP_CAVITY_K=24. Making 24 the default is on the Phase 2 list.
  - **clean_drc bug:** KiCad gives a dangling track's position as its start, and trim_spot treats that as the free
    end.
    - When the router lands a via mid-segment, as at ESC R512.2 (36.3, 112.3) on s507/s508/s510, it cuts the joined
      end and splits the net (Net-(C504-Pad1)).
    - Together with the round-level undo, that is why 15_clean's round 1 was undone on s510.
    - The plan side reverses that row's points (in the trim). A gated tools fix that picks the free end by
      connectivity is asked of agent 24.
- **Option 0' fails the corridor bar, so fr5k's plan test goes on v8n without it. C507 goes to option (b), now two
  parts (coordinator, 2026-12-16 13:49 by `date`).**
  - **0' (v9b):** C509-Pad2 at 106 mm with 8 vias. It passes laycheck and plan_drc, but removes Net-(C503-Pad2) on
    s507/s508 and SWDIO on s507. Both re-plan options are out.
  - **C507** is the 1 µF first pole of heater 3's set filter (R523/R524 16.9 kΩ, about 9 Hz). It is a slow,
    high-impedance node, so its routed length doesn't matter electrically, only the room.
  - **Option (b):** turning C507 alone gives no link. Turning C507 and moving TP405, SPI_SCK's test point, which
    takes its F link out of the gap, gives C507-Pad1 15.5 mm with 4 vias and no In2.
    - Agent 23 evaluates it as placement 10f11, with gen regenerating the fan-outs, then laycheck, plan_drc, the
      corridor bar and C507's return check.
    - It comes to the coordinator before anything is installed. If it passes, it goes in fr5l.
  - **S_RX_SEL** (s508 only) is sealed by that seed's own router vias. It routes on s501, s504, s509 and s510, and
    no fix row comes within 2.36 mm of it. It is a router loss on one seed.
  - **With v8n, the nets without planned copper or a checked free path:** C507-Pad1 (real), S_RX_SEL (one seed), and
    SWDIO and S_ALERT_N (inconclusive, where pass A is stricter than the router).
- **clean_drc's dangling-end fix and per-item undo are installed. s509/s510 finished with 3 open each. A new pocket
  mode near the clocks' second harmonic is to be fixed by an In2 GND keep-out (coordinator, 2026-12-16 14:11 by `date`).**
  - **tools/rc3/clean_drc.py** 86b6c82aab03 -> 727ec489a753 (clean_end.patch 29c8e08bd740). TXR only, not shared.
    - **DRONECHIRP_CLEAN_END=1:** the free end comes from KiCad's own connectivity, and an own-net T joint counts as
      a cut-back target.
    - **DRONECHIRP_CLEAN_ITEM_UNDO=1:** a round that grows unconnected is redone edit by edit, and only the edits that
      raise it are undone.
    - With the flags off, a replay of s510's 15_clean gives an identical log and board.
    - With the flags on:
      - s510: round 1 goes through, dangling 30 -> 1, unconnected 3, at twice the time (426 s);
      - s507: all 29 via merges kept, 0 left.
    - fr5k's seedposts run with both.
  - **s509/s510** (fr5j, finished): 3 open each, U102-VregIN, C507-Pad1 and SWCLK, the same as the routed boards.
    fr5k plans the first and third.
    - drc 54 -> 33 against s507.
    - power_vias 103 -> 76/77: the vias grow once there are no stacks.
    - At K=24, SQ_P's In1-In2 |Z| at 11.25 GHz is 76.7 Ω (bar 84). The REFCLK2_P pocket is below 10.5 GHz, as on
      s501.
  - **A new In2-In4 pocket at 7.696 GHz,** driven 0.66 by SQ_P's via, within 3 % of the clocks' second harmonic
    (7.5 GHz).
    - It is on s509 (flagged at k=8) and s510 (K=24 only), and not on s501 or s507.
    - It is U-shaped under C503 and the +3V3_RF pocket rail (plan 41.6-44.6 x 94.8-99.2), with every via spot blocked
      on the plan.
    - **Fix:** a GND keep-out on In2 over (41.5, 97.7)-(44.1, 99.3). On s509 it removes the flag with no new flag, and
      SQ_P's In1-In2 |Z| is 72.2 Ω.
      - In2 there is only the upper reference of PLL_MUXOUT's slow In3 row.
      - The In4 alternative would leave C501-Pad1's B row unreferenced.
    - The gen patch (flagged) is approved. It joins fr5k's seeds if, on fr5k's plan-test board refilled with it:
      - zone_pieces is 0 FAIL, with the supply pours unchanged;
      - cavity at K=24 shows no flag on any layer pair;
      - SQ_P's In1-In2 |Z| at 11.25 GHz is no higher than 84 Ω.
      Otherwise it goes in fr5l.
- **C507-Pad1: option (b) doesn't close within two parts. Next is opening the three-layer wall at REF_PAD's B row. A
  waiver is ruled out (coordinator, 2026-12-16 14:48 by `date`).**
  - **(b) as 10f11:** turning C507 works for C507-Pad1 itself, but the regenerated GND fan-outs refuse 6 planned
    rows (REF_PAD's B row, TX_EN_3V3's band rows, and R531-Pad2's rail of record).
    - R145's GND, after moving R145 rather than TP405, has no legal via spot within 2 mm.
    - Nothing is installed.
  - **The structural cause:** a north-south wall at x 44-45, y 101-125 on three layers:
    - TX_EN_3V3's band rows on F;
    - REF_PAD's straight B row at x 44.2;
    - SPI_SCK's early In3.
    With GND pour on In2 between them, every east-west net there needs In2. That is why C507-Pad1, C509-Pad2 and
    SWDIO keep trading the same corridor.
  - **Ruling:**
    - **Option 2 first:** re-plan REF_PAD's B row to leave a B gap at y about 108-111, so that C507-Pad1 crosses on B
      with no placement change.
      - REF_PAD is the reference input's 6 dB pad output, 10-200 MHz, RF-class. Its new path must keep its reference
        plane (pair_planes and In4 cover) and its fence vias (fence_density, stitch and fast_return no worse), with
        bends at 45° or gentler.
      - Then the corridor bar on 6 boards, laycheck, plan_drc and a plan test.
    - **Option 1** (turn C507, plan its GND at stage local, and re-plan R145.1's SPI_SCK join) is the fallback.
    - **Option 3** (leave it to the router with a waiver) is ruled out: a net that opens on every seed is a plan
      defect.
- **fr5k passes its plan test. Its seeds 511/512 run with the In2 keep-out. The keep-out's cavity bar is judged on the
  finished board (coordinator, 2026-12-16 14:54 by `date`).**
  - **fr5k** (plan 1bb0e8c87937 = v8n + agent 24's fix + trim, run at K=24):
    - 4773 items laid, 0 refused; rails whole; kicad_rails 0; zone_pieces 0 FAIL of 14.
    - laycheck 0 of 5710; plan_drc 0; lanes_same 12/12, 0 moved; fast_nb 0; decoupling PASS; sealed 0.
    - rail_ends 0 (fr5j 3).
    - dc: PLL 0.775 %, RF 0.674 %, CML 0.035 %, +3V3 1.834 %.
    - TX1 is off-plane for 0.0 mm, and its one-sided In3 stretch is 9.8 mm (20.6 mm before).
    - Planned-board gates as fr5j. fanout_moves 5: two GND fan-outs now reach the new fence vias.
  - **The In2 keep-out over SQ_P's pocket** (gen_fr5k lanes.py e53ea60c6a5c, rc3_lanes.json 03a90e66259a,
    DRONECHIRP_IN2_KEEPOUT_SQP=1):
    - **On the plan board:**
      - zone_pieces 0 FAIL, with only GND In2's area changing (-3.2 mm²).
      - Cavity at K=24 shows the same 5 flags with and without it, the same 5 fr5j shows at K=24. These are
        pre-finish modes, which the finish's cav step stitches; s510's finished board passes.
      - The SQ_P pocket is not on the plan board. The finish's via growth creates it.
    - **On s509's finished board with the keep-out:** 0 flags in all 11 cavities at K=24, SQ_P In1-In2 at 11.25 GHz
      69.4 Ω (bar 84), plan_drc 0.
    - The bar set at 14:2x ("no flag at K=24 on the plan-test board") can't be met on any planned board. It is
      replaced, here and openly, by the same tests on the finished boards: fr5k's seeds must show 0 cavity flags at
      K=24 and SQ_P at 84 Ω or less.
  - **Seeds 511/512** (fr5k_seeds_go.sh) run fr5j's flags + IN2_KEEPOUT. Their seedposts run with CAVITY_K=24,
    CLEAN_END and CLEAN_ITEM_UNDO.
    - **Stopping rule:** fr5k's finished boards must go below 2 open. The open nets expected are C507-Pad1, still
      open by plan (its fix goes in fr5l), plus whatever the router loses on each seed.
- **Correction: REF_PAD's B row doesn't block C507-Pad1. R145 does. Option 2 is withdrawn and option 1' approved
  (coordinator, 2026-12-16 14:59 by `date`).**
  - **The evidence:** with REF_PAD's row removed, the free path and the fewest-walls cut are unchanged: 37.0 mm, 6
    vias, F/B/In3, no In2.
    - The only crossing is R145, SPI_SCK's 100 k pulldown at (48.0-49.0, 112.3).
    - On F, R145 closes the gap between PLL_SYSREFREQ and SPI_SCK, with its GND fan-out via, its stub to TP405, and
      R531-Pad2's via.
    - B behind REF_PAD is walled anyway: THERM_N at x 43.8, HEAT3_SET's diagonal, R531-Pad2's 0.6 mm rail, and
      SPI_MOSI.
  - **Option 1':** placement 10f12 moves R145 alone, within 4 mm of TP405, on F or B, to a spot with a legal GND via
    that stays off the 37 mm path. C507 isn't moved.
    - R145 is a DC pulldown, so its position doesn't matter electrically. The pulldowns gate must still pass.
    - Bars: laycheck and plan_drc on the stack over 1bb0e8c87937, the corridor bar on 6 boards, and a
      STOP_AFTER_RAILS plan test, since SPI_SCK is early-routed.
    - It comes to the coordinator before install. If it passes, it goes in fr5l.
- **C507-Pad1 is a capacity limit: the column at x 42.9-46.5, y 100-112 has one fewer east-west crossing than the
  nets that need it. Option A goes first (coordinator, 2026-12-16 15:35 by `date`).**
  - **Option 1' works mechanically:**
    - 10f12 moves R145 to (51.60, 114.50, F) with its GND via at stage local.
    - Plan test a23f_b507c refuses 0 rows, and its rails are whole.
    - R145's move is needed in any case.
  - **But both forms fail the corridor bar:**
    - C507-Pad1 alone takes C503-Pad2's only crossing, the B track at y 101.08.
    - Planning C503-Pad2 there pushes C507-Pad1 onto In2. That removes DET_B_ADC (s507/s509/s510) or HEAT2_SET (s508).
    - On every seed the router fits all but one of these nets, and C507-Pad1 is the one left out.
  - **The walls are long north-south runs:**
    - REF_PAD on F, then on B at x 44.2;
    - THERM_N on B at x 43.8;
    - SPI_SCK, PLL_CSB and PLL_MUXOUT on In3;
    - TX_EN_3V3's F band;
    - HEAT3_SET's and R531-Pad2's B diagonals.
    They leave one B crossing and the In2 lanes. ATTA_LE and C509-Pad2 already hold In2 lanes.
  - **Ruling, in order:**
    - **A (first):** plan the column's crossings together in one file. R145 moves; C503-Pad2 takes B y 101; C507-Pad1,
      DET_B_ADC's crossing and HEAT2_SET's crossing are packed by hand into the In2 lanes. It is modelled before any
      plan test.
      - In2 here is GND fill just south of the SQ_P pocket and its keep-out. Bars: zone_pieces, cavity at K=24 on all
        pairs, and the usual bar with the corridor check.
    - **D (assessed alongside A, one paragraph):** a gate swap on U501 or U504 sections. A schematic change that puts
      heater 3's DAC and op-amp on the same side of the column would remove the crossing instead of packing it. It
      means netlist revision 12, so it is assessed, not done.
    - **B (fallback):** move R532, a heater on B, to open about 3 B tracks. That needs the thermal and heater_tj sims
      re-run.
    - **C:** several trunk re-plans, last.
  - This is the capacity limit the stopping rule anticipated. If fr5k's finished boards show only C507-Pad1 open, the
    rule's bar is met and C507 is the last hole. If A, D and B all fail, the owner gets the options.
- **fr5k's seeds route with one open net, C507-Pad1, the one left open by plan (coordinator, 2026-12-16 15:44 by `date`).**
  - **s511/s512** (routed 15:42): 1 net in pieces each, Net-(C507-Pad1).
    - The GND, VregIN and SWCLK opens of s509/s510 are gone.
    - plan_drc 0; lanes_same 12/12, 0 moved.
  - **Correction to the above, same hour:** the two boards are not identical. s511 has 10341 tracks and 2870 vias,
    s512 10338 and 2868 (different md5s). Only their open sets are identical.
    - Two seeds per round stay. The second seed is what separates a plan defect, open on both, from router luck, open
      on one. That distinction drove every open-net fix today.
  - **Stopping rule:** fr5k's finished boards are expected at 1 open, against the bar of under 2. The finishes judge
    it.
- **Option A: a third In2 lane doesn't fit. A'' is approved. D (a gate swap) can't reduce the crossings (coordinator,
  2026-12-16 16:01 by `date`).**
  - **G1, the column's only In2 way in:** it runs between Net-(R531-Pad2)'s via (45.40, 107.10) and HEAT1_I's via
    (46.70, 107.20), 1.304 mm apart.
    - Two lanes need 1.22 mm, so they fit with 0.08 mm slack. Three need 1.52, so they don't.
  - **A second crossing, S,** runs in the south: B and In3 at y 127-130, at least 2 lanes. DET_B_ADC fits there in
    53.2 mm with 6 vias, shorter than its 97 mm free path on fr5k.
  - **A'':**
    - C507-Pad1 and HEAT2_SET packed by hand into G1's two lanes;
    - DET_B_ADC planned on S;
    - R145 moved (10f12);
    - C503-Pad2 on B y 101.
    - HEAT2_SET is a PWM line beside C507-Pad1 at 0.30 mm pitch. C507-Pad1 is a node with 1 µF to ground at the
      capacitor, so the edges couple into a near-short. Accepted.
    - **Bars:** laycheck and plan_drc on the stack over 1bb0e8c87937; the corridor bar on 6 boards, S's corridors
      included; zone_pieces; cavity at K=24 on all pairs, refilled (agent 24); then a plan test.
  - **D:**
    - U501's four sections all sit west of the column.
    - The heater set "DAC" is four 74LVC1G08 PWM gates with their own RCs: heaters 1 and 3 east, 2 and 4 west.
    - Every HEATn_SET pin is on U407's east edge.
    - A gate swap only changes which chain crosses, so the count stays 3. Netlist revision 12 is not opened for it.
- **fr5l (A''): C503-Pad2's new In3 row must keep In3 GND round SQ_P's via. A refill-rules correction (coordinator, 2026-12-16 16:36
  by `date`).**
  - Agent 24's cavity run at K=24 on fr5l's stacked model gives fr5k's 5 flags, and SQ_P's In1-In2 |Z| is 77.7 Ω.
  - **The problem:** C503-Pad2's new In3 row ends 0.93 mm from SQ_P's via at (42.4, 96.8) and takes In3 GND off it.
    That puts the via into the In2-In4 cavity: |Z| at 7.5 GHz is 59 Ω, or 178 Ω with the In2 keep-out.
    - This is the same In3 opening that made s509's 7.7 GHz pocket. fr5l would build it into the plan.
  - **Ruling:** the row ends at least 1.2 mm from SQ_P's via, or takes another layer. Bar: on the plan board, SQ_P's
    via stays out of In2-In4, as on fr5k.
  - **Correction from agent 24:** its 14:2x plan-board refills (plancav, ko) ran without the project's rules, so
    pcbnew used its defaults. Their extra flags and the +2V5_CML piece came from that.
    - With the run's own rules, the refill matches the chain.
    - The keep-out's zone_pieces test used the right rules and stands.
    - Agent 24 confirms whether the s509 keep-out run (0 flags, 69.4 Ω), on which fr5k's seeds rest, used the right
      rules. If not, fr5k's own finished boards, now finishing at K=24, settle it.
- **The s509 keep-out run used the run's own rules, so fr5k's seed approval stands. The keep-out is tied to via A
  (coordinator, 2026-12-16 16:39 by `date`).**
  - **Control:** s509's finished board, refilled the same way with no change, matches the finish's own extract
    exactly. It has the single In2-In4 flag at 7.696 GHz.
  - **SQ_P's In1-In2 |Z|:**
    - keep-out alone: In2-In4 flag gone, but 109.1 Ω at 11.25 GHz, over the 84 Ω bar;
    - keep-out + via A: 69.5 Ω at 11.25 GHz, with an in-band peak of 82.2 Ω at 11.50 GHz.
  - **Ruling:** the In2 keep-out never ships without via A at (40.5, 97.5). Agent 24 adds a guard to the gen patch:
    under the flag, the keep-out is laid only if the plan carries via A, otherwise it is skipped with a message. It is
    held with the patch for Phase 2.
  - The 82.2 Ω peak is close to the bar, so fr5k's finished boards at K=24 decide.
- **gen/lanes.py gets the In2 keep-out with its via-A guard, held for Phase 2 (coordinator, 2026-12-16 16:41 by `date`).**
  - gen/lanes.py c58524b9c7da -> 5d35db521ba9 (in2keep_lanes_guard.patch). Under DRONECHIRP_IN2_KEEPOUT_SQP=1, the
    keep-out is laid only if rc3_slow.json carries a GND via within 0.05 mm of (40.5, 97.5). Otherwise it prints
    SKIPPED and lays nothing.
  - **Tests** (build/rc3/a24s/rc11/in2keep/guard_test.txt):
    - flag-off AST identity;
    - 7 plans classified right (moved 0.04 mm found; 0.06 mm, wrong net and SLOW_SKIP not found);
    - the guarded block on a board: 1 rule area with via A, 0 without, nothing with the flag off.
  - gen/rc3_lanes.json doesn't take the data patch: it lacks "in4_polys" altogether. In Phase 2 it gets gen_fr5k's
    entries (03a90e66259a): the two In4 polygons (the S_REF_MON strip and TX1's) and the In2 keep-out.
- **fr5k's finished boards have 1 open net each, C507-Pad1, open by plan. The stopping rule's bar (under 2) is met.
  KiCad's DRC is down to that net and its one dangling track (coordinator, 2026-12-16 17:08 by `date`).**
  - **s511/s512** (finished 17:08), both identical:

    | Gate | Result |
    |---|---|
    | pieces | 1 net, Net-(C507-Pad1) |
    | drc | 2 items: 1 track_dangling, 1 unconnected (C507-Pad1); 54 on s507, 33 on s509 |
    | copper_short | PASS |
    | cavity (K=24) | PASS, 11 cavities, 0 flagged. SQ_P's 7.7 GHz pocket and the 11.15 GHz mode are gone |
    | thermal | PASS, 2.53 ps |
    | lane_match | PASS, 0.4 ps |
    | decoupling | PASS |
    | pair_planes | 2 of 23 (TX1 cleared) |

    - **Not yet compared with the triage:** power_vias 75/73, fast_return 30, return_vias 32, edge_stitch 7 gaps
      (the true count), and the rest. Agent 24's gate diff against s509/s510 decides whether any of them is a
      regression.
  - **Open nets on finished boards by round:** fr5c 5/6, fr5d 4/5, fr5g 2/2, fr5h 3/3, fr5j 3/3, fr5k 1/1.
  - **Next is fr5l:** A'' for C507-Pad1, with R145 moved (10f12), C507-Pad1 and HEAT2_SET in G1, and DET_B_ADC on S.
    Its plan test and corridor bar are running. If fr5l's finished boards show 0 open, RC3 has its first fully
    connected board.
- **fr5k's gate diff: one new item against the triage, with its fix found. Release closure starts as a dry run on
  s511 (coordinator, 2026-12-16 17:14 by `date`).**
  - **Against s501's triage,** item by item:
    - power_vias 75/73: dc clears the new ones, and the two left on dc are the triage's own.
    - fast_return 30 and return_vias: TX0_P and U102-OSCinM are on the triage's list.
    - edge_stitch is 7 gaps, the triage's true count, with 15_clean's round 1 now deleting the dangling GND vias.
    - fence_density 21 -> 20.
    - gnd_pad_via, shunt_gnd and uncoupled are unchanged.
  - **New:** return_vias "GND VIA UNJOINED TX1_P (62.10, 28.50)". Its ground via at (61.90, 29.40) is 0.1 mm beyond
    the fr5k In4 TX1 polygon.
    - Moving the polygon's east edge to x 62.4 joins it: on s511, refilled, 32 -> 31.
    - It goes in fr5l, if zone_pieces and cavity at K=24 on that refilled board pass.
  - **SQ_P's In1-In2 |Z|:** 69.4 Ω at 11.25 GHz, peaking at 82.7 Ω at 11.55 GHz, under the 84 Ω bar on both seeds.
  - **The last track_dangling:** a dead 0.28 mm head of the "+3V3 pocket" staircase at plan (35.9, 80.7).
    - The +3V3 via at (36.2, 79.0) that ended it on the planned board is not a plan row, and the route drops it.
    - 15_clean peels one segment a round and runs out after 12 rounds.
    - **Fix in fr5l's plan:** either the via becomes a row (hard), or the staircase is trimmed, depending on what the
      via served.
  - **dc on s511/s512:** +3V3 1.72 %, +5V 1.90-1.91 %, RF 0.63 %, PLL 0.67-0.69 %. J1.40 carries 1.554 A of 1.6 A.
  - **Release-closure dry run on s511** (agent 24), so that fr5l's finished board needs only re-running:
    - translate_board --hug and the sheet gate;
    - the gate table against RC2.1 (GATES_REV), under the floor rule: any gate RC3 does not beat goes to the
      coordinator item by item;
    - hole_keepout and s6_list;
    - silk against CLAUDE_PCB section 6;
    - anchor_check.
  - **The 08:35 release bar** listed launch_check --in2 as must-pass. s501's triage later accepted its one item (G1_D's
    crossing, In1 100 % over it, 0.034 pF, injection calibrated per board). That later ruling stands, and is the one
    item on that line.
- **Release dry run on s511: RC3 beats RC2.1 on every gate except seven, all covered. clean_drc's dead-chain pass is
  installed. Silk work is opened (coordinator, 2026-12-16 17:58 by `date`).**
  - **Report:** build/rc3/a24s/rc11/release_dry/REPORT.md, written by the coordinator from agent 24's data, since the
    harness refuses agent report files.
  - **The seven gates RC3 doesn't beat:**
    - **Planned in fr5l:** pieces (C507-Pad1) and drc (the staircase stub, C507).
    - **Ruled already:** in2 (G1_D), analog_ref, jlc spacing_3w, acid_trap and stitch (stitch's count is up but its
      worst gap falls from 5.62 to 4.35 mm), and uncoupled.
    - **Named on S6's list:** TX clock lane 1's uncoupled stretch, 7.33 mm against RC2.1's 5.92, at (40.2, 68.7).
    - **anchor:** a frame artefact on the hugged copy.
  - **Rulings:**
    1. **On the hug:**
       - anchor_check, analog_ref and mask_dams read gen/board_info.ORIGIN (30, 15).
       - Their positions are taken from the un-hugged finish gates; translate_board --verify proves the hug a pure
         move.
       - A gated patch to read the board's corner is a Phase 2 candidate, not a release blocker.
    2. **The RC2.1 reference** is now build/rc3/a24s/rc11/release_dry/rc21_now: RC2.1 re-measured with today's tools,
       with no verdict flips.
    3. **plan_ends** applies to the fr5 line for joints with a positive gap. Those are +2V5_CML at U201.12 and U301.12
       (+0.03 mm), and +3V3 at C140.1 (+0.08 mm), which fr5l's staircase drop removes.
       - The two +2V5_CML joints are fixed in fr5l if their copper is planned, or by the finish's ends step if not.
       - The 30 near-misses that KiCad joins with overlap are accepted.
    4. **tools/rc3/clean_drc.py** -> 6b13435a7141 (clean_chain.patch 51c23ff4e731, DRONECHIRP_CLEAN_CHAIN=1):
       - a dangling track's dead chain is deleted in the same round, by KiCad's own connectivity;
       - flags off, boards are identical by content;
       - with it, s511's clean takes 3 rounds against 12 and leaves 0 items, with unconnected unchanged.
       fr5l's seed finishes set it.
    5. **Silk** (agent 24, as a gen/silk.py patch tested on a copy of s511):
       - footprint silk lines to at least 0.15 mm;
       - names for TP404, TP406, TP412 and TP851;
       - per-pin labels for J406, J901 and J902;
       - H1-H4's references hidden;
       - an ownership test for references, with the 40 that are 0.5 mm or more nearer another part fixed first;
       - a look at the KiCad render.
       Silk changes no copper, so it doesn't hold up fr5l's seeds.
- **plan_ends' two +2V5_CML joints are accepted as redundant same-net copper (coordinator, 2026-12-16 18:00 by `date`).**
  - At U201.12 and U301.12, gen's fan-out lays a 0.15 mm line without a via, trimmed to 0.515 mm.
  - Almost all of it lies over the pin's own 0.25 mm pad-to-via copper, so the +0.03 mm "gap" is an overhang over
    same-net copper, not an open joint. join_ends has no partner end to pair it with.
  - The kelvin gate (R295 and R395 from the pin-12 pads alone) passes.
  - Accepted as they are. A fan-out skip for these pins is a Phase 2 nicety, not a release item.
- **fr5l v6: agent 23's four design calls are accepted. G1 passes at laycheck's own rules with 0.001 mm to spare
  (coordinator, 2026-12-16 18:03 by `date`).**
  - **The stack:** fr5l_fixm.json (cdb512deca9d) on fr5k, plan c733c9e4eac7.
    - C507-Pad1: 31.4 mm, 6 vias, in G1's lane A, nearer C507.
    - HEAT2_SET: in G1's lane B.
    - DET_B_ADC: on S's west half, 29.9 mm, 2 vias.
    - NRST: planned, 24.7 mm.
    - SPI_SCK: planned on fr5k's route.
    - HEAT1_I's via moved 0.16 mm.
    - R145.2's GND.
    - The staircase drop and the TX1 In4 box at x 62.4.
  - **Checks:** laycheck 0 of 5877 refused; plan_drc 0; corridor bar on v5 0 fails in 95 checks (worst +6.6 mm).
  - **The four calls:**
    1. **C503-Pad2** is left to the router, as on fr5k. The 1.2 mm SQ_P rule can't be met by a planned entry on any
       layer, and under A'' C507 no longer uses the y 101 crossing. Free path 16.6 mm, 3 vias.
    2. **NRST** is planned: DET_B_ADC on S had lengthened NRST's path from 24.9 to 36.3 mm.
    3. **NRST's tail** clears FF_EN_B's via. v3's tail cost FF_EN_B 12.7 mm, and the corridor bar caught it.
    4. **SPI_SCK** is planned on fr5k's route. On v2 and v4 the early router re-routed SPI_SCK (185 mm) and DET_CLK (91
       mm), and DET_CLK's detour refused the ROW_BC_IN fence via. That was v4's one refusal.
  - **G1's pinch:** 1.081 mm used of 1.082 available, at laycheck's own rules with no rounding. The board's rules
    (0.15 mm) sit well above the fab's 6-layer minimum, so this exact fit is accepted. plan_drc on the plan-test board
    must confirm 0.
  - **Before seeds, on v6's plan-test board refilled with the run's own rules:**
    - zone_pieces must read 0 FAIL. The +2V5_CML FAIL in agent 23's model is on the base too, and fr5k's chain read 0.
    - Cavity at K=24 on all pairs (agent 24), since v5/v6 weren't run.
- **fr5l v6 passes its plan test. Its seeds are approved once the cavity check matches fr5k (coordinator, 2026-12-16 18:33 by
  `date`).**
  - **Plan test** (a23f_b507j, plan c733c9e4eac7):
    - 0 refused at every stage: early 164, local 755, main 4938, rails 20. The ROW_BC_IN fence via is laid, now that
      SPI_SCK is planned.
    - Rails 0 nets in pieces; plan_drc 0 conflicts; zone_pieces 0 FAIL of 14. The +2V5_CML FAIL was the model
      refill's.
    - fast_nb: 0 runs over 4 mm. The 2 pairs listed are S_REF_MON beside VIO and R_GA, both excepted by ruling.
  - **corr17,** the corridor bar on 6 boards: every no-path case appears with and without the fix (SWDIO, S_ALERT_N,
    +5V, U501C-- on the older boards). The fix removes none, and C507-Pad1 has no path without it. Pass.
  - **Before seeds:** agent 24 runs cavity at K=24 on all pairs on this plan-test board, refilled with the run's
    rules. It must match fr5k (5 flags at the same places, SQ_P's via out of In2-In4).
  - **Then seeds 513/514:** fr5k's flags + DRONECHIRP_CLEAN_CHAIN=1, on agent 23's gen copy with fr5l's rc3_slow and
    the TX1 box. Seedposts as fr5k's (CAVITY_K=24, CLEAN_END, CLEAN_ITEM_UNDO, CLEAN_CHAIN).
- **fr5l v6 is held for v7: three SPI_SCK via pairs 0.015 mm apart. plan_drc now counts near same-net vias.
  Placement 10f12 is installed (coordinator, 2026-12-16 18:37 by `date`).**
  - **The defect (agent 23):** planning SPI_SCK nudged three of its vias 0.015 mm, and each landed beside gen's own
    fan-out via (U102.16, U304.17, U204.17). Seeds 513/514 were never launched.
    - **v7** drops the three duplicates, so gen lays them; moves SPI_SCK's 83.7° junction; and smooths DET_B_ADC's and
      NRST's spikes. That takes the acid traps back toward fr5k's 25 from 33.
  - **tools/rc3/plan_drc.py** -> the patched copy. It no longer skips same-net vias 0.001-0.10 mm apart, the same
    false "tidy merges them" premise as the co-located holes this morning. DRONECHIRP_PLAN_DRC_MERGE=1 restores the
    old skip.
    - With the finish's rules: v6's rails board gives 6 (the 3 SPI_SCK pairs plus 3 below), and 0 with the old skip.
    - fr5k's rails board gives 3: +3V3 (24.40/24.45, 70.80), +5V (33.85, 5.45)/(33.90, 5.50) and U501D--
      (38.60, 97.80)/(38.66, 97.73). They are on s511's routed board too, and the finish merges them, so s511's
      finished board gives 0.
    - From fr5m on, plan_drc must read 0 under the new rule. Agent 23 removes those 3 at the source in v7 if they are
      planned rows.
  - **tools/rc3/placement_rc3_10f12.json** (9502e7f460f8) = 10f10 with only R145 moved, (48.51, 112.30, 0, F) ->
    (51.60, 114.50, 0, F), checked part by part. It is installed for fr5l's finish.
- **fr5l v7 is in its plan test. The S6 EM plan is approved (coordinator, 2026-12-16 18:46 by `date`).**
  - **v7** (fix fr5l_fixo.json 74cda8a7f691, rc3_slow 6849b510a633, placement 10f12, gen_b507k):
    - SPI_SCK's three duplicate vias are dropped, with its rows ending on gen's fan-out vias.
    - The TP405 junction now has every angle at 96° or more.
    - DET_B_ADC's and NRST's spikes are smoothed.
    - fr5k's +3V3 and U501D-- pairs are removed at the source.
  - **Checks:** laycheck 0 of 5861; acid_trap 25, the same 25 as fr5k; plan_drc 1.
  - **The plan_drc 1:** the +5V pair (33.85, 5.45)/(33.90, 5.50), rc3_supply's trunk via beside a routes.py
    SECOND_FEEDS via. No plan row is involved.
    - It is accepted for fr5l only, as the finish merges it (s511's finished board: 0). fr5l's finished board must
      read 0 under the new rule.
    - A gated routes.py fix (snap a second-feed via onto a same-net via within 0.10 mm) is for Phase 2/fr5m.
  - **S6 EM plan** (build/rc3/a23/s6/S6_PLAN.md):
    - **Rows 1-2,** the GNSS lane boxes on s511: running since 18:41, 8 core-h.
    - **(a) Rows 5-8** (lineA/B, the J701/J801 launch, the uncoupled model with TX clock lane 1's stretch, legs0/1):
      on s511 after rows 1-2, within 4 cores. Approved.
    - **(b) Rows 3-4,** the bank boxes, 12-26 core-h: held for fr5l's finished board, since fr5l's area meets their
      south edges. Approved.
    - **(c) P28's bar:** approved provisionally. The proposed bar is ≤0.5 dB state difference and a loopback eye of
      at least 150 mV over 80 ps. S6_PLAN.md must cite the basis of each number: the GTP receiver's sensitivity for
      the eye, and the system budget the 0.5 dB protects, not just frz35's 0.43 dB.
    - **(d) The launch_sma option in shared em_lib:** approved as an additive, flagged option, with flag-off identity.
      The coordinator pushes it to the ECP5 with parity.
  - In all, 25-43 core-h, at nice 19 under cores_ok.
- **S6 calls answered. launch_sma's gnd_vias option is installed in both repos, and TELEMETRY.md now records RX_SEL
  (coordinator, 2026-12-16 18:56 by `date`).**
  - **P28's eye bar** rests on DS187 v1.21:
    - DVPPIN is at least 150 mV with external AC coupling (Table 85).
    - JT_TJSE is at least 0.70 UI at 3.2 and 6.25 Gb/s (Table 93), so the eye must be open over 0.30 UI, which is
      80.0 ps at 3.75 Gb/s.
    - Table 87 puts the -1 grade's top rate at 3.75 Gb/s, so the lanes run at that grade's limit. That is noted for
      bring-up.
  - **The 0.5 dB state-difference bar is withdrawn.** No budget supports a number: option Y's designed 0.26-0.39 dB is
    9-14 times the 0.03 dB lab-to-flight budget.
    - The budget is protected by the same-state rule (sim/PATH_MODEL.md P28: calibrate and fly in one logged RX_SEL
      state).
    - p28_options' state difference is reported. A change of more than about 0.2 dB from frz35 comes to the
      coordinator as a layout finding.
  - **P27** becomes a layout check: plan_in --box legs0,legs1 on the Q/Qb nets (hard rows only), and pair_skew's legs
    within 5.3 ps. tap_branches has no pod leg geometry.
  - **sim/em_lib/launch_sma.py** -> 893f98071b3f (gnd_vias, additive). With the option off, --dry's geom.xml is
    byte-identical on four cases. It is shared and pushed to the ECP5.
    - Row 6 now models s511's measured launches: In4 voided to 3.95 mm, and 25-30 GND vias per jack, for J701 and
      J801, at about 3-4 core-h each.
  - **docs/TELEMETRY.md** (shared, pushed to the ECP5): RX_SEL is reported by the gateware and logged in every BLOCK
    record's flags (bit 3) and with each calibration. A recording holds no header, so the flags carry it.
- **fr5l v7's seeds 513/514 are running (launched 19:16) (coordinator, 2026-12-16 19:20 by `date`).**
  - **v7's plan test** (a23f_b507k): 0 refused at every stage (early 164, local 755, main 4922, rails 20); rails whole.
    pp's gates are still running, and agent 23 reports them. A failure there stops the seeds.
  - **Cavity at K=24** on its rails board: fr5k's 5 flags at the same places, and SQ_P's via out of In2-In4.
    - SQ_P's In1-In2 |Z| at 11.25 GHz on the plan board is 98.0 Ω (fr5k's plan board 77.7). The cause is SPI_SCK's
      now-planned In3 run, which fr5k's plan board lacked but s511's route laid.
    - s511's finished board has the same segments and reads 69.4 Ω with 0 flags. fr5l's finished boards decide
      against the 84 Ω bar.
  - **plan_drc:** 1, the accepted +5V pair. fr5l's finished boards must read 0.
  - **The launch:** gen_fr5l_v7 matches the plan test's gen by md5 (45 files); placement 10f12; seedposts with
    CLEAN_CHAIN, CAVITY_K=24, CLEAN_END, ITEM_UNDO and GROW_DEDUP.
  - **FEED_SNAP's test** is running beside them.
- **Silk fix installed: gen/silk.py 741445eae65b -> 04bc4a1232c6, gated by DRONECHIRP_SILK_FIX=1 (agent 24;
  coordinator, 2026-12-16 19:21 by `date`).** Patch: build/rc3/a24s/rc11/silk/silk_fix.patch.
  - **What it does:**
    - Silk lines narrower than 0.15 mm are widened to 0.15 mm.
    - The H1-H4 hole references are hidden.
    - A reference is refused at a spot where another part on that face is nearer than its own.
    - TP names, and J901/J902's per-pin labels from the netlist.
  - **Checks:**
    - Flag off gives the unpatched output by content (24849/24849).
    - Copper is unchanged (15767 items).
    - KiCad DRC with silk on: 0 silk items.
    - The hug verify passes.
  - **On s511's hugged board** (rc11/silk/silk_audit*), before -> after:
    - thin lines 2222 -> 0;
    - designators nearer another part 149 -> 49 (none now 0.5 mm or more; worst C823 0.45 mm);
    - TPs with no name 4 -> 1;
    - hole references 4 -> 0.
  - **The coordinator looked at the renders:** J901/J902's B labels line up with their pins, and the top edge reads
    cleanly.
  - **The release silk pass runs with DRONECHIRP_SILK_FIX=1**, which goes in the flags list. fr5l's seedposts were
    launched with the flag off, so they give today's silk. Their finished boards get the silk pass again, with the
    flag on, before the gates.
  - **Left for fr5m's placement:**
    - TP412 '2V5 CML': boxed in by J702 and 0402s.
    - J406's pin labels: the flight-controller UART, 1:NC 2:FC TX 3:FC RX 4:FC CTS 5:FC RTS 6:GND. They need a
      reserved strip, since wiring the harness depends on them.
    - J803 'UBLOX B'.
    - The hidden KEEP references D402, J103, J301, J302, J703, J803 and J902. Connectors should carry a printed
      name, so give them strips.
- **fr5l v7's pp gates pass as fr5k's do, and seeds 513/514 run on (coordinator, 2026-12-16 19:22 by `date`).**
  build/rc3/gates/planned_a23f_b507k.txt; agent 23's post_a23f_b507k/.
  - **Pass:** 0 refused; kicad_pieces 0; kicad_rails, zone_pieces (0 of 14) and rail_ends pass; fast_nb 0; decoupling
    and pulldowns pass; lanes_same 0 moved; sealed pass; heater_tj and thermal pass (2.53 ps).
  - **Every planned gate gives fr5k's verdict:**
    - dc +3V3_PLL 1.327 % (the finish's pll step takes it to about 0.78 %);
    - cavity 2 flagged (fr5k 5);
    - acid traps 25;
    - drc 0 clearance or short items, and unconnected 162 against fr5k's 167.
  - fast_return and gnd_pad_via fail as on fr5k and v6. They are finish-stage items.
- **FEED_SNAP is accepted and installed for Phase 2: gen/routes.py 8b39fad4f2e0 -> 83bd816d440d, gated by
  DRONECHIRP_FEED_SNAP=1 (agent 24; coordinator, 2026-12-16 20:00 by `date`).** Patch: rc11/feedsnap/feed_snap.patch.
  - **What it does:** a planned via within 0.10 mm of a standing same-net via counts as that via, and the larger drill
    stays. It applies in revb_copper's planned-via loop. The +5V pair came from decap_plan.PH_LINKS' pw5b via beside
    rc3_supply's TRUNK_VIA, not from second_feeds as first named.
  - **The test, on v7's gen:**
    - Flag off is identical to a23f_b507k's rails (22849/22849).
    - Flag on changes 1 item: the 0.45/0.25 via at (33.90, 5.50) goes.
    - plan_drc 1 -> 0; +5V whole.
    - power_vias 192 -> 191, the removed via's own item. The trunk via and its real twin at (34.50, 5.45), 0.65 mm
      away, carry 0.914 A each against the 1.0 A rule.
  - **The dc bar ("no worse") is missed by 0.22 mV.** +5V's worst point goes from 2.216 % to 2.221 % against 3 %, all
    in the via step.
    - Ruling: the bar's intent was the release board, and it holds there. The finish already removed this via on
      s511, so the finished board's via set is identical with or without the flag (agent 24's near_on matches s511).
    - The 0.22 mV is the plan board's model of a via the release never carries. This does not loosen the bar: the bar
      is re-stated against the board it was meant for.
    - Writing "no worse" against the plan board was the coordinator's slip.
  - The flag joins the Phase 2 flags list. On fr5m's finished boards, +5V's dc must equal fr5k's or s511's.
- **fr5l's routed boards read 0 nets in pieces, both seeds (coordinator, 2026-12-16 20:22 by `date`).** C507-Pad1 is joined, so
  option A″ did what it was meant to.
  - **The coordinator's own check:** kicad_pieces on runs/a24s_r10s51{3,4}/hardware/DroneChirp-TXR.kicad_pcb reads 0
    nets and 0 links on each.
    - A first run on first_pass.kicad_pcb read PLL_CE 2 and GND 497. That board is the router's snapshot from before
      its later passes, not the routed board, so it is no measure.
  - **Agent 24:** lanes_same 12 of 12; plan_drc on the routed boards 0.
  - **The stopping rule's outcome waits for the finished boards** (CLEAN_CHAIN finishes running). By open nets, the
    rounds run 5/6, 4/5, 2/2, 3/3, 3/3, 1/1, 0/0.
- **S6 on s511: under the bar as written, the two TX lanes fail into UBLOX outside L1. A phase-kept method is held
  pending a convergence check and a common-mode basis (coordinator, 2026-12-16 21:34 by `date`).**
  build/rc3/a23/s6/strip_r10_s511.{json,txt,png}; f_a24s_r10s511/16_fields.
  - **GNSS lanes, with DETAILS.md's "+6 dB pair bound" method:** 20 of 22 pass.
    - **FAIL:** TX lane 0 into UBLOX, 63.7 dB outside L1 (64.0 at L1); TX lane 1, 63.0/63.0. The bar is 67 outside
      L1 and 59 at L1, so L1 passes. f5 read 69.5/69.1 and 66.2/65.2.
    - **Item 11 passes,** summed 92.4 dB against 89. That is 14 dB below f5's 106.8, so it needs an explanation.
    - P2C_CLK harmonics worst 71.2 dB (10x, 1171.9 MHz); REFCLK 84.5. f5's lane-1 pod-line hole (39.8 dB) is gone
      (70.7).
  - **Agent 23's proposal (a):** keep phase. The legs' couplings are nearly in phase (-7 to -11°), so a differential
    drive cancels them: (S_P-S_N)/√2 reads 81.3 dB on lane 0 and 78.9 dB on lane 1; common mode reads 68.5/68.1.
    - The coordinator accepts it as physics, not yet as the bar, on two conditions:
      - **convergence:** the cancellation stays within 1 dB from a -50 dB to a -60 dB stop, or a -70 dB rerun;
      - **a stated basis for CM:** DS187/UG482's GTP TX common mode or skew, else -20 dB as a stated assumption.
        CM adds in amplitude at worst phase.
    - Then DETAILS.md and PATH_MODEL are re-stated, with this reason and with the pair-bound figure kept beside it.
    - **This is a method change prompted by a fail,** and recorded as such.
  - **(b) runs now:** a geometry diff, f5 against s511, for TX0, TX1, the UBLOX branch and item 11's 14 dB. A cheap fix
    that restores the pair bound goes into fr5m either way.
  - **Row 7:**
    - TX eye 63.3 ps against 63: pass.
    - pair_skew 0 of 26 over; the flip-flop legs +0.0 ps, so P27's skew part passes.
    - Clock swing against the designed gap: -0.76 to -1.50 dB, against 0.5. It fails on a pessimistic model, which
      takes stretches as uncoupled and the reference as coupled to the leg end. It is rerun per the 20:20 ruling.
      Option (b) is due only if it still misses.
  - **Row 8:** P28 Y's loopback eye is 177.5/178.8 mV over 166.7/175 ps (bar 150 mV over 80 ps): pass. The state
    difference is 0.36/0.43 dB, as frz35.
  - **Row 5:** output match is -25.9 dB nominal and -18.7 dB on the MC worst board, against -20 and -17: pass so far.
- **fr5l's finished boards s513 and s514 are the first RC3 boards with KiCad DRC 0 and 0 nets in pieces. The stopping
  rule is met: open nets went from 1 to 0 (coordinator, 2026-12-16 21:36 by `date`).**
  - **The coordinator's own checks** on f_a24s_r10s51{3,4}/16_fields (c2968704c231, 1b5544b5b0e0):
    - kicad_pieces 0 nets, 0 links;
    - plan_drc 0 conflicts, with 0 violations from KiCad in all, under the stricter near-via rule. The +5V pair was
      merged.
  - **The cavity bar** (14_cav/cavfix/cavity_r0.log) passes on both: 0 flagged at K=24, and SQ_P@(67.4, 121.8)'s
    In1-In2 |Z| at 11.25 GHz is 69.50 Ω against 84 (peak 82.19 at 11.50 GHz), as s511's 69.4. The In2-In4 entries
    (SQ_P 424 Ω and REFCLK2_P 10.8 kΩ at 3.75 GHz, rising toward 1 GHz) are identical to s511's. Agent 24 is to explain
    them in the release report.
  - **dc passes on both** (s513: +3V3 1.724 %, +5V 1.913 %, PLL 0.705 %, RF 0.632 %, CML 0.033 %).
  - **Agent 24, by the numbers:** the finish took 3 clean rounds (s511: 12); rail_cover missing 5 (14);
    return_vias 31 (32).
  - **The remaining FAIL gates are s511's set less pieces and drc:** checks 7, analog_ref 10, jlc's spacing_3w,
    acid_trap and stitch, pdn 11 of 52, choke_bypass, in2 1, pair_planes 2 of 23, and the sheet frame as ruled.
  - **Next:**
    - the release dry run on one of s513/s514 (REPORT.md's re-run list), with every FAIL either fixed or covered by a
      named ruling;
    - the SILK_FIX pass and hugged gates, now running;
    - moved_rows against s511, for S6's reruns;
    - S6's bank boxes (rows 3-4) on the chosen board.
- **s514 is RC3's release candidate. Its release dry run covers every FAIL (coordinator, 2026-12-16 21:51 by `date`).**
  Report: build/rc3/a24s/rc11/release_dry/REPORT_fr5l.md; data rc11/release_fr5l/ and rc11/silk/fr5l/r10s514/.
  - **Why s514:** it ties s513 on every gate, and moved no fan-out via on a low-noise rail. s513 also moved C289.2 on
    +2V5_CML, by 0.54 mm.
  - **The dry run, on the hugged, silked copy:**
    - silk copper is identical (15738/15738), with DRC 0 and plan_drc 0;
    - the hug's verify and check pass;
    - gates.sh gives 11 FAIL: the finish's 10, plus anchor's frame artefact (0 drifted un-hugged);
    - hole_keepout 0 of 4.
  - **Gate diff against s511:** pieces 1 -> 0, drc 2 -> 0, return_vias 32 -> 31. power_vias, fence_density,
    spacing_3w, acid_trap and stitch shift by routing only; the rest is unchanged.
  - **Each FAIL row names the ruling that covers it.** The coordinator read the table.
  - **Rulings on the three open items:**
    1. **pdn's 8 ports with no per-port number** (L388, R201/R301/R710/R810, R715/R716/R816) get zxi.py rows before
       release. They are covered by the count ruling in the meantime.
    2. **return_vias:** it is to judge each transition's own reference planes, per the 13:21 entry, as a Phase 2 gate
       change, gated and identity-tested.
    3. **The title block's date:** the release hug sets it (translate_board.py --date). Approved.
  - **The In2-In4 cavity entries are understood.** They are two floating pieces with no GND via, both capacitive and
    with no mode near a clock:
    - REFCLK2_P's In3 clearance cell, 3.94 fF, which reproduces the log's 10772/5385/3590 Ω exactly;
    - SQ_P's 1.5 mm² sliver, 94.6 fF, first mode about 29 GHz.
    0 flagged is the right reading. Stitching the sliver would make a shorted stub near 14 GHz, so it is left alone.
  - **What remains before release:**
    - S6 on s514: the bank boxes; any reruns moved_rows calls for (lineB gains SPI_SCK's 8 planned rows); the TX-lane
      ruling into UBLOX; row 7's clock swing;
    - pdn's zxi rows;
    - fr5m's items, if a round is needed (silk strips, the UBLOX fix if (b) finds one);
    - Phase 2: commit gen/ and the flags list, the parity push, CAVITY_K=24 as the default;
    - the owner's word before any upload or order.
- **S6 interim: (a) is corrected to the per-leg reference; the skew basis is DS187's TOSKEW; (b)'s what-ifs are
  running; S6 may use 8 cores (coordinator, 2026-12-16 21:55 by `date`).**
  - **(a) Agent 23 corrected its own figures.** The pair bound's reference is per leg, so a ± drive couples
    |S_P-S_N|, 3 dB more than the mixed-mode figure sent at 21:3x. On s511, L1/outside L1 against 59/67:
    - lane 0: pair bound 64.0/63.7; in phase 65.7/65.4; diff 78.3/78.2; diff+skew 75.9/75.9;
    - lane 1: pair bound 63.0/63.0; in phase 65.2/65.1; diff 75.9/75.8; diff+skew 73.7/73.7.
  - **The CM basis:** DS187 v1.21 Table 85, TOSKEW (TXP/TXN intra-pair skew) at most 12 ps. UG482 gives no CM, P/N
    imbalance or intra-pair figure.
    - **The method under test:** |S_P-S_N| + (2 sin(πfτ) + 0.05)·max|S|, with τ = 12 ps + the carrier's intra-pair
      skew + the pod's measured skew. The carrier's skew comes from SYZYGY's pair-matching requirement, else an
      assumed 5 ps; the 5 % amplitude imbalance is assumed.
    - It becomes the bar only if lane 1's excitation 11 agrees within 1 dB across -50/-60/-70 dB cuts (rerun, PGID
      3221027).
  - **(b) Three candidate causes of the drop from f5 to s511:**
    - J703/J803 and D702/D802 sit 1.3 mm south, so the UB line is 10.27 mm against 8.97. That alone covers lane 1's
      -2 to -3 dB.
    - TX0's meander gained a west lobe about 1.2 mm from FB750/C761.
    - 7 new control nets (In3/B) cross lane 0's window, and 5 cross lane 1's.
    - The what-ifs l0Dbus, l1Dbus and l0Nlobe are running (s6/vq.sh, PGID 3228894). Routing fixes are preferred to
      moving the jacks back north.
  - **Row 5:** section_12g on s511 diverged (energy -17 -> +40 dB, a late-time instability with the lumped L||C).
    - It is rerun on s514 with an energy watchdog, and --ideal-l if it grows again.
    - The Nov 26 pod run's end condition (energy or step cap) is to be checked.
  - **Carried to s514:** rows 1, 2 and 6 (copper within 8 mm of J701/J801 is identical; the lane boxes differ only by
    sub-0.1 mm jogs and +3V3_PLL widths). Rows 3, 4, 5 and 7 run on s514.
  - **Cores:** S6 EM may use up to 8, each launch through cores_ok at nice 19. Bell's load was 11 of 32.
- **pdn's 8 open ports are covered port by port on s514. All pass Z×I (agent 24; coordinator, 2026-12-16 21:58 by `date`).**
  Files: build/rc3/a24s/rc11/release_fr5l/pdn/zxi8.{py,txt,json}. zxi23_s514 is agent 23's zxi.py, which reproduces
  s501's zxi.txt byte for byte.
  - **Targets:**
    - the rail, 0.268 Ω to 10 MHz (+2V5_CML, the S3 spec in SIMULATION_PLAN.md 5);
    - each port's own, 25.05 mV / dI: 1.566 Ω for feeds and pull-ups, 3.94 Ω for VT bias. These are the 09:14 bar
      and method.
  - **Worst |Z| to 10 MHz** (all pass):
    - L388 0.193 Ω;
    - R201/R301/R710/R810 0.43/0.30/0.56/0.63 Ω;
    - R715/R716/R816 0.13/0.12/0.12 Ω.
  - **All-at-the-pad bound:** 19-24 mV to 10 MHz, against 25.05. That level is rail-wide: U201, U710 and U810's own
    pins read 23.2-23.9 mV.
  - **The 4 VT pads** are the only ports over 0.268 Ω inside the band. Each has a 5-8 MHz anti-resonance of its 100 nF
    with the branch L. The 49.9/150 Ω divider with 100 nF takes pad noise to 0.26 mV, leaving common mode at the
    receiver's termination. They are accepted on their own Z×I.
  - **R815, re-run:** own Q/QB 32.0 mV (s501 31.6), still covered by the 09:14 edge-synchronous ruling. U501 13.3 mV and
    U812 2.7 mV are as s501's.
  - **pdn's 11 FAIL ports are now each covered by a per-port number.**
- **S6 row 7 on s514: TX clock lane 1 misses the 0.5 dB bar, so option (b) for CLK_Q2 at U103 goes into fr5m
  (coordinator, 2026-12-16 22:04 by `date`).**
  - **Model (20:20 ruling;** build/rc3/a23/s6/gap_model.py and cgap.py): each 0.05 mm sample of a leg is weighted by
    c(g) from 2D solves at its measured gap. The reference keeps 1.5 mm uncoupled at each hop end.
  - **Laid against designed, typ/min/hi:**
    - TX clock lane 0: -0.05 dB, pass;
    - **TX clock lane 1: -1.06/-0.98/-1.09 dB, FAIL** (absolute margin 8.8 dB). It loses at U103's staggered via
      pair: In2 legs parted for 6.2/8.6 mm, and P's 4.02 mm F run;
    - sampler clock lane 0: -0.41, pass;
    - sampler clock lane 1: -0.47, pass but 0.03 dB from the bar in the hi case.
  - **Ruling:** the 12-09 20:20 bar stands, and the absolute margin does not waive it.
    - Option (b), placement around U103 so the via pair sits side by side, is costed for fr5m with corridor.py on 4
      boards. The sampler part is costed too, and taken only if its ripple is small.
  - **The rest of row 7:** the TX eye is 63.3 ps against 63, a pass, and pair_skew is as on s511.
  - **The CM figure:**
    - SYZYGY v1.1.1 sets no carrier pair-matching requirement; its Table 12 example, about 1.7 ps, is only an
      example. So the assumed 5 ps carrier skew stands.
    - On s511: lane 0 74.4 dB, lane 1 72.3 dB, against 67. The pair bound reads 63.7/63.0. This waits for conv.
  - **P27's plan_in** runs on a23f_b507k's planned board, since s514's gen is md5-identical to b507k's.
- **return_vias judges each transition's own reference planes (gated); the release hug script is approved; Phase 2
  found that the repo's gen/ cannot rebuild fr5l's plan (agent 24; coordinator, 2026-12-16 22:11 by `date`).**
  - **tools/launch_check.py** 2ceb4cb6cbaf -> 51fac405190d (rv_refplanes.patch), gated by DRONECHIRP_RV_REFPLANES=1.
    It is identical with the flag off on five boards (s514 hugged and un-hugged, s513, s511, RC2.1).
    - **Flag on:** s514 31 -> 27, with UNJOINED 5 -> 1. G1_MQB, RX0_N, G0_INJP and TX1_N missed only B, which none of
      them references.
    - **The one left is real.** TX0_N (15.70, 31.20), In2<->In3 with references In1/In4: its GND via (16.37, 30.53)
      stops 0.55 mm short of In4's fill at the slot edge. RC2.1 has the same item. **fr5m item:** grow In4's edge
      to that via, as for TX1's polygon.
    - It goes in the release flags. launch_check.py is shared, so the Phase 2 parity push carries it.
  - **build/rc3/a24s/rc11/release/release_hug.sh RUN DATE** is approved. DATE is required, and every check stops the
    script: copper_same, DRC, plan_drc, the hug's verify and check, and both date stamps.
    - Tested on s514 with GATES=0: copper 15738/15738, DRC 0, plan_drc 0, STAMPS OK.
  - **Phase 2's list** (rc11/phase2/P2_LIST.txt). The repo's gen/ lacks:
    - fr5l's rc3_slow (6849b510a633) and rc3_lanes (acdb2645b069);
    - three hunks from the 9f/g10 line, ruled but never installed: decap_plan C280 stub "none"; rc3_supply C280
      GND_ISLAND_TRACKS; routes IN2_POURS +2V5_CML with TX1's stem east (12-10 22:05).
    This is the gap the reproduction test was set to find.
    - **Ruling:** agent 24 builds the candidate rc11/phase2/gen_p2 (gen/ + the 2 data files + the 3 hunks). Two runs
      follow:
      - a24s_p2rep, gen_p2 stopped after the rails, boardcmp against a23f_b507k's rails;
      - a24s_p2raw, data only, to show the hunks are needed.
    - If p2rep is identical, the coordinator installs gen_p2 into gen/ and checks every file's md5. Then Phase 2's
      commit.
  - **The flags list is to describe fr5l as built:** IN2_KEEPOUT_SQP, CAVITY_K=24, CLEAN_END, CLEAN_ITEM_UNDO,
    CLEAN_CHAIN, FANOUT_REF, FINISH_LINE 10f12, and the inputs. A separate "fr5m additions" block lists FEED_SNAP,
    SILK_FIX (the release silk pass) and RV_REFPLANES (a gate).
- **P27 passes on s514. TX0's west lobe comes from GND vias laid inside its lane reserve (coordinator, 2026-12-16 22:12 by
  `date`).**
  - **P27:** plan_in on b507k's planned board against s514. legs0 and legs1 each have 10 planned items, 0 missing.
    The boxes' 53 other misses are 0.05 mm jogs and TX0/TX1's re-laid F rows, none of them a leg.
  - **TX0's lobe (agent 23, with its frame corrected).** The F.Cu reserve [15.9, 44.0, 19.6, 57.2] in the placement
    frame is KiCad x 45.9-49.6, y 59.0-72.2.
    - f5's four trombone lobes all lay inside it, to the east. On s511 and s514 the third lobe goes west to x 40.8,
      toward FB750/C761 and the UBLOX branch.
    - The cause: five GND vias inside the reserve, at (49.00, 63.00), (49.00, 64.75), (47.50, 70.00),
      (48.75, 71.07) and (47.10, 71.17). They come from steps that don't honour lanes.py's via=True keep-out: the
      route-time vias beside passives (R544 on B sits in the reserve) and finish 9_stitch.
  - **Ruling:** fix it at the source. Every step that lays a GND via honours the lane reserves, behind gated patches
    with the usual tests. R544's place inside the reserve is checked as a placement conflict.
  - **fr5m's costing** covers this together with option (b) at U103 and l0Nlobe's measured dB at the UBLOX jack.
- **Correction: tune.py's greedy trombone search causes TX0's west lobe, not the GND vias. tune_reserve and Q2_SIDE
  are approved for fr5m (coordinator, 2026-12-16 22:56 by `date`).** This supersedes the previous entry's cause and its ruling
  about GND-via steps.
  - **Agent 23's replay** (optb/trom_replay.py): the reserve's GND vias come after tune.match (gen stitch) or at
    finish 9_stitch, and tune lays the same three trombones with or without them.
    - gen/tune.py's _stretch goes deepest first and doesn't see the reserves. West at y 71 it finds 4.52 mm.
    - East is limited to 3.4-4.1 mm by SH725's GND pad, the +3V3_RF via at (49.80, 71.00) and Net-(R545-Pad2)'s via.
  - **DRONECHIRP_TROM_RESERVE** (optb/tune_reserve.patch): a trombone with any corner outside its lane's reserve or
    band is refused.
    - Flag off reproduces s514's run.log exactly. Flag on gives three east trombones; TX0_P's F copper spans x
      44.40-49.22 against 40.81-49.44 and ends at +0.71 ps.
    - The board diff shows TX0 only, and it crosses no new nets.
    - It was written against the release gen's tune.py (e4ae8d5f9f73), not the repo's 0ae6aac688ce. It is installed
      after Phase 2 reconciles gen/.
  - **R544** stays: the reserve was drawn over it, and as a B part it limits no F trombone.
  - **Option (b), DRONECHIRP_Q2_SIDE** (revb_q2side.patch, placement_optb2):
    - R114 turns 180°, onto R116's existing GND via; P/N vias side by side at KiCad (71.00, 79.60)/(71.00, 80.40);
      R132 abuts P's via; R133/C146 move 0.3 mm east.
    - optb3's plan test: 0 refused. U103-end fan-outs P 1.98 / N 1.90 mm (were 3.31/2.47).
    - Queued: identity, gap_model, pp, and corridor on 5 boards. The sampler part is excluded for its ripple.
  - **Phase 2's reproduction test is tightened.** A rails boardcmp can't see route-time code, so every gen_p2 file must
    be either the release gen's by md5, or the release gen's plus gated hunks with flag-off identity shown.
- **Phase 2: the first gen_p2 failed reproduction. gen_p2 v2 is built under the (a)/(b) rule, and the finish was
  found to read the live gen/ (agent 24; coordinator, 2026-12-16 23:10 by `date`).**
  - **gen_p2 v1** (gen/ + the 3 hunks) differs from b507k's rails: 22 items only in p2rep (12 on +3V3_RF around
    U416/U417) and 1 only in b507k (TX_EN_3V3 F). p2raw is 134/70. So gen/'s ungated code changes the plan, and v1
    is retired.
  - **The finish imports M/gen, not the run's gen copy.** So s514's finish ran gen/ as it stood at 20:15.
    - For the finish's modules (silk, tidy, stitch, placement, bank, rev, board_info, outline, tune), gen_p2 v2 carries
      what the finish read.
    - finish_consts.py: the only constants that differ are ones no finish script reads.
    - **For fr5m:** a gated patch makes the finish read the run's own gen.
  - **gen_p2 v2** (gen_p2_md5.txt 5df9ceb31ebe): 28 (a), 10 (b), 7 (c).
    - (b) the bulge hunks (BULGE_W 0); routing with the bulge only, keeping TRACK_NOSTACK's v3 key as s514 ran;
      routes with the bulge and FEED_SNAP; silk with SILK_FIX; board_info DRONECHIRP_NETLIST.
    - lanes.py's via-A guard is inert in fact.
    - (c) the 7 schematic-side files are gen/'s, which no fr5l stage imports.
  - **Tests running** (PGIDs 3270156, 3276865):
    - p2v2's rails against b507k;
    - p2v2fr, a full route with seed 514, against s514, judged against the p2ctl control (the release gen, same env);
    - the schematic regenerated from both gens against frozen_hw_rc3_11.
  - **Installing gen_p2 drops some repo changes.**
    - rc3_place's R506 row, C436/C442/C541 on F and the C413/C416/C419 NR/SS rows, and routing's v4 key, return as
      gated hunks in fr5m.
    - Q501's 9e/9f conditionals (the retired zt line), rf_launch (same AST) and rc3_split_close's tables (s514 uses
      "none") are dropped.
- **fr5m costing, part 2: TX0_N's In4 tab and the silk strips are approved. S6 yields cores (coordinator, 2026-12-16 23:35 by
  `date`).**
  - **TX0_N's In4 tab** (build/rc3/a23/s6/optb/in4/): in4_polys[0]'s south edge goes from y 30.0 to 30.95 in the plan
    frame. That takes it to the GND via (16.37, 30.53), with a 0.30 mm fill neck, 0.2 mm to TX0_N's via and 0.8 mm to
    the slot hole.
    - With RV_REFPLANES: s514 27 -> 26 and UNJOINED 1 -> 0; s511 the same.
    - About 0.4 nH less return-loop inductance (an estimate). Data only, for fr5m.
  - **Silk** (optb/silk/):
    - SILK_FARPAD (gated, on top of SILK_FIX) prints J406's pin labels on B past the pin ends.
    - TP412's name: C430 moves 0.9 mm south.
    - J902's reference: D905-D908 move 1.3 mm south.
    - J301's: R455 moves 2.0 mm north (trial C).
    - These moves wait on corr_silk.
    - The D402, J103 and J302 references stay hidden, since their names print. J703 goes with the UBLOX decision.
  - **Row 5:** section_12g models channel A only, so line B's SPI_SCK rows are outside it. Agent 23 says whether
    channel B needs its own run.
  - **Cores:** bell read load 28 of 32 at 23:35, ours about 15, and another project's 12-process pool started after
    ours. l1Dbus is paused until load + 2 ≤ 26.
- **S6 row 5: channel B gets its own section run. The podB option is installed in both repos (agent 23; coordinator,
  2026-12-16 23:40 by `date`).**
  - sim/em_stubs/section_em.py a055c40193dc -> 30f786924cc4 and section_12g.py c94eb60c4a8a -> c9bec37895a2.
    They add L_PRE/TL_PRE and MIRROR, with A's defaults, and a "podB" board: U307.13 origin, L392-L396 and TL301-TL304,
    mirrored.
  - **Identity:** for --board pod on s514, geom JSON, p1/p2 XML and info JSON are byte-identical, old code against new
    (podb/identity.txt).
  - **Why B needs its own run:** of 87/89 GND vias in the model window, only 45 match A's within 0.05 mm when
    mirrored. B's stitch grid is shifted 0.3-0.6 mm beside the line under LS1-LS2.
  - **Runs** (eqB.sh, PGID 3290323): p1/p2 on s514 behind A's sections, with the watchdog and the --ideal-l fallback.
    Bar: S21 ≥ 40 dB, S22 ≤ -20 dB nominal and ≤ -17 dB worst.
  - **Silk trial C** places J301's and J902's references and TP412's name (452 placed). corr_silk is checking +3V3_RF
    and ISNS_RF beside D905-D908.
- **fr5m's silk package is settled. Part moves are now also checked against planned copper (coordinator, 2026-12-16 23:47 by
  `date`).**
  - **corridor.py only tests a fix against the router's copper.** Agent 23 also checked the moved pads against the
    plan's own copper (rc3_slow.json), which caught two overlaps:
    - D905-D908 moved 1.3 mm south would put D906's pads on ISNS_RF's planned via and track (U405's OUT-to-shunt row,
      0.0 mm), with D907's GND pad 0.13 mm from F9PB_SDA_C's planned via.
    - C430 moved 0.9 mm south would put its GND pad on SNS_SDA's via (22.8, 74.2).
  - **The package:**
    - SILK_FARPAD, so J406's pin labels print on B;
    - C430 0.55 mm south, so TP412 is named;
    - R455 2.0 mm north, so J301's reference prints. Its GND tie via must move with it, to be checked in the plan
      test.
    - Pads at least 0.25 mm clear of planned and s514 copper; no router copper of another net taken on 5 boards.
  - **Hidden references, accepted since their names print:** D402, J103, J302 and J902 ("F9P B" names it); J703/J803
    go with the UBLOX decision.
  - **corridor.py** gains a standing pad-against-plan check (0.25 mm) for fixes that move parts.
  - **Option (b)'s flag-off run optb0** is identical to b507k's rails (13516/13516).
- **Option (b) as first laid (optb3) fails row 7. v2 adds U103's breakout rows, and gap_model gets a bend fix
  (coordinator, 2026-12-17 00:01 by `date`).**
  - **TX clock lane 1, laid against designed by diff swing (typ/min/hi):** b507k -1.07/-0.87/-1.19 dB; optb3
    -0.87/-0.71/-0.96 dB. That fails the 0.5 dB bar. CM falls 3.3 dB and skew improves by about 10 ps.
  - **gap_model correction (agent 23):** at mitred bends, samples within about 0.15 mm of a segment end were counted
    uncoupled, though the partner is 0.151-0.167 mm away.
    - With the fix: b507k -0.73/-0.61/-0.79, optb3 -0.56/-0.44/-0.63. Still FAIL on typ and hi.
    - **Approved** as a model correction. Row 7 is re-run for all four clocks on s514.
  - **The remaining loss is U103's breakout:**
    - the F legs leave the 0.5 mm-pitch pins at 0.30 mm gap (P 3.09 mm, N 1.56 mm beyond the 1.5 mm budget);
    - the In2 legs part after the vias (about 2 mm each at c 0.13).
  - **What-if:** closing the U103 area gives -0.01/-0.02/0.00 dB.
    - The 1.5 mm reference is reachable on the rules: about 1.0 mm a leg from the pin centre. So it is not a
      reference error.
    - The far via pair costs 0.00-0.02 dB, so the vias stay.
  - **Q2_SIDE v2:**
    - (a) neck the F pair to ≤ 0.20 mm gap past the pad toes;
    - (b) converge the In2 legs within about 0.2 mm of the vias.
    - A gen patch through agent 24, then a plan test, gap_model and pp. The bar is within 0.5 dB in all three cases.
  - **pp_optb** gives b507k's verdicts, except that kicad_rails reads 85 nets in pieces against 81. The 4 extra nets
    are to be named.
  - **corr_b's pads** (corridor.py --plan-board, d65183338457):
    - R114.1 at 0.164 mm from Q2_N is accepted (a designed passage).
    - C146.2 (0.185 mm to G1_VT) and R133.2 (0.245 mm) are nudged to 0.25 mm if that costs nothing else.
- **Two corrections from agent 23. optb3's plan refused 28 slow rows and broke LOOP0's lane, and the row 5 watchdog
  killed every section run. Plan-test reports get a standing format (coordinator, 2026-12-17 00:07 by `date`).**
  - **optb3's earlier "0 refused" counted the clock rows only.** run.log has 28 SLOW ROW REFUSED on 9 nets; b507k
    has 0.
    - kicad_rails' 4 extra nets are plan defects: CLK_Q2P's In2 start 0.224 mm from the moved via, with no join;
      G1_INJP refused by a new GND via; FF_EN_A and FF_NTC_A_P.
    - Option (b)'s new vias near U103 sit 0.8-1.2 mm from LOOP0's lane end, so lanes.py re-planned LOOP0: centreline
      35.0 -> 24.7 mm, fan-outs up to 7.15 mm. Its new vias then refused FF_EN_A, FF_NTC_A_P, SNS_SDA and a GND return
      via.
    - G1_VT, G1_INJN and DET_CLK_DECL rows were refused near R114/C146.
  - **The v2 bar:**
    - run.log SLOW ROW REFUSED 0;
    - every lane line except CLK_Q2 identical to b507k's;
    - kicad_rails 81;
    - row 7 within 0.5 dB in all three cases.
    v2 lays the P/N vias where the lane's In2 starts, with In2 joins planned and coupled; necks the F pair; adds no GND
    via within LOOP0's lane-end clearance; and places C146 so G1_VT keeps 0.25 mm.
  - **Standing rule for plan-test reports:**
    - "0 refused" means the whole run.log, every stage and net, quoted from grep;
    - every report gives the refusal total, the lane-line diff and the kicad_rails count, each against the base.
  - **Row 5's watchdog** took the pulse's ramp-up as its energy low and killed all 8 section runs in 1-2 minutes.
    - The fix tracks the low only after the excitation and 10 dB below the peak. On s511's divergence it fires at step
      84k, against the 137k blow-up.
    - Requeued as eqS.sh (PGID 3300132).
- **Row 7 on s514 with gap_model's bend fix: only TX clock lane 1 still fails (coordinator, 2026-12-17 00:09 by `date`).**
  s6/gap_model.py 1bcfeaa73ec2 -> d689c5777297 (GAP_CORNER 0.35 mm). GAP_CORNER=0 reproduces every earlier figure.
  - **Laid against designed, typ/min/hi (bar 0.5 dB):**
    - TX clock lane 0: -0.12/-0.10/-0.12;
    - **TX clock lane 1: -0.82/-0.78/-0.83, FAIL;**
    - sampler clock lane 0: -0.41/-0.31/-0.47;
    - sampler clock lane 1: -0.47/-0.43/-0.49, 0.01 dB inside in the hi case.
  - **Unchanged:** crosstalk -21.0 dB and 3.77 ps; the TX eye 233.3 ps.
  - **Option (b) v2's test bar adds: all four clocks within 0.5 dB on v2's board.** Sampler clock lane 1 has 0.01 dB
    to spare, so any change near U103 must be shown not to cost it.
- **GNSS isolation: the phase-kept per-leg method is adopted for RC3's TX lanes, so both lanes pass into UBLOX. Row 6
  passes. Lane 0's lobe fix also restores the pair bound (coordinator, 2026-12-17 00:37 by `date`).**
  - **Convergence (lane 1, run to -70 dB):** "ruled" is the per-leg figure, then the pair bound, then mixed CM.
    - -70 dB cut: 71.9 / 62.7 / 67.9;
    - -60 dB cut: 72.3 / 63.0 / 68.2;
    - -50 dB cut: 71.2 / 62.3 / 67.6.
    - -60 and -70 agree within 0.4 dB on every figure, and -60 is the stop the runs use. The -50 cut sits 0.4-1.2 dB
      lower, on the pessimistic side.
    - So the cancellation is resolved, and the two conditions set on 12-16 are met.
  - **The bar is re-stated** (docs/DETAILS.md; sim/PATH_MODEL.md, shared and pushed):
    - per leg with phase kept: |S_P-S_N| + (2 sin πfτ + 0.05)·max|S|;
    - τ = 12 ps (DS187 TOSKEW) + 5 ps carrier (assumed, since SYZYGY sets none) + the pod's skew; imbalance 5 %
      (assumed);
    - bars 59 dB at L1 and 67 dB elsewhere in band, with the pair bound reported beside it.
    - On s511: lane 0 74.4 dB, lane 1 72.3 dB. Both pass, with 5.3 dB or more in hand.
  - **What-ifs on the pair bound:**
    - rerouting the control bundle buys nothing (l0Dbus 63.9/63.5, l1Dbus 63.3), so it is dropped;
    - folding TX0's west lobe (l0Nlobe) gives 67.3/67.3, a pass under the pair bound too, and the per-leg figure goes
      74.4 -> 84.1.
    - So TROM_RESERVE stays in fr5m. Lane 1's pair bound, 4 dB short, is not chased: its fix would be J803 north, a
      placement change with a wide ripple, and the adopted bar passes.
  - **Row 6, the GNSS jack launches with s511's measured vias, passes:** J701 S11 worst -24.35 dB and J801 -26.90 dB
    over 1.15-1.61 GHz, against -20.
  - **corr_b** confirms optb3 is dead: G1_INJN, G1_INJP and G1_VT have no free path on 5 boards. **Option (b) v2**'s
    plan test (a23f_q2v2, PGID 3311102) moves only R114, R113 and R116 (0.1 mm). C146 no longer moves.
- **frozen_hw_rc3_11's lib was overwritten by a test run. It is restored and now committed (coordinator, 2026-12-17 00:41 by
  `date`).**
  - **The cause:** agent 24's Phase 2 schematic test (rc11/phase2/schtest.sh, 23:37) ran the release gen's
    schematic.py in a scratch tree whose build/ is a symlink to the real build/.
    - That schematic.py predates DRONECHIRP_RC3_OUT, so it wrote into build/rc3/frozen_hw_rc3_11 itself. It replaced
      lib/ with hardware/lib plus additions, which lacks Infineon_TSLP-2-20 and its model, then exited 1 before
      touching the sheets.
    - Every launch with HW=frozen_hw_rc3_11 then died at load: agent 23's a23f_q2v2, relaunched as a23f_q2v2b on
      b507k's hardware copy.
  - **The restore:** lib/ comes from runs/a24s_r10s514/hardware/lib. Its tree md5 69ebc586469e (116 files) is identical
    to s513's and b507k's copies. The six sheets were checked identical to s514's copy.
  - **frozen_hw_rc3_11 was not in git.** It is now committed (12 MB), as Phase 2 required, so a damaged release folder
    can be restored from the repo.
  - **Rule:** scratch trees never symlink build/. Every test of old code gets its own output directory, and a
    tool that can't be pointed elsewhere runs in a tree with no path into the real build.
- **Phase 2: gen/ is now the release gen and committed. RC3's release candidate can be rebuilt from the repo (agent
  24; coordinator, 2026-12-17 00:45 by `date`).**
  - **gen_p2 v2's three tests pass:**
    - **Rails:** a24s_p2v2 against a23f_b507k, boardcmp 22849/22849.
    - **Full route** (seed 514 in s514's env): p2v2fr matches s514's routed board on 24102/24102 items, apart from
      2 silk date texts (the runs finished after midnight).
      - The control p2ctl (the release gen) differs from s514 in the same 2 texts and nothing else.
      - p2v2fr against p2ctl: 0/0.
      - So the route repeats exactly, and gen_p2 rebuilds it.
    - **Schematic** (isolated trees, no symlinks, writes outside the tree refused by an audit hook): gen_p2 rebuilds
      frozen_hw_rc3_11 byte for byte except the netlist's and ERC's date lines; netlist_same IDENTICAL (995/662/2869).
      - The release gen cannot rebuild rc3_11 (it predates revision 10's footprints), which is why the 7
        schematic-side files come from gen/.
  - **Installed by the coordinator at 00:45:36.** 11 files changed: decap_plan, rc3_lanes.json, rc3_place,
    rc3_slow.json, rc3_split_close.json, rc3_supply, revb_plan, rf_launch, routes, routing, tune.
    - All 45 files match gen_p2_md5.txt (list md5 5df9ceb31ebe; aggregate 5df9ceb31ebe).
    - The replaced versions are kept in rc11/phase2/pre_install_gen/. fr5m's gated hunks (rc3_place's rows,
      routing's v4 key) are taken from there.
  - **The incident, as agent 24 reported it:** its schtest "rel" run wrote frozen_hw_rc3_11/lib twice, at 23:20 and
    23:37. Anything launched from it between 23:20 and the restore saw a broken lib. Only lib/ was touched, and the set
    is clean against eec8b9f.
  - **Still to do in Phase 2:**
    - commit the uncommitted tools (launch_check, label_check, rc3/fast_neighbours, podfix);
    - the flags list as "fr5l as built" plus fr5m additions;
    - parity --push for the shared files;
    - CAVITY_K=24 as the default;
    - the finish reading the run's own gen (fr5m).
- **Phase 2's remainder is committed: the gate code the dry run used, the flags list, CAVITY_K=24 as the default, and
  parity (agent 24; coordinator, 2026-12-17 00:55 by `date`).**
  - **The flags list** (build/rc3/a24s/phase2_flags.txt, 5e54fba5ab92) has two blocks:
    - "fr5l as built": gen/ at 9c6c2d9; the five fr5h-proposed flags, all used by fr5l; FINISH_LINE 10f12;
    - "fr5m additions".
  - **The gate code** (rc11/phase2/gate_tools.txt, from a static walk of gates.sh's call graph). The coordinator
    checked each md5 against the working tree:
    - tools/label_check.py, tools/rc3/fast_neighbours.py, tools/podfix/thermal_gate.sh and heater_tj_plate.py;
    - sim/thermal{,_layout,_timing}.py;
    - sim/pi/cases_pod.py, dc.py and pdn.py.
    Also committed: sim/em_region/strip_iso.py (the gnss_r10 case, used by S6) and strip_r10.py.
  - **sim/pi/cavity.py** a130d419e607 -> db5823bdad26: the default K is 24. Identity: old code with K unset equals
    new with K=8 byte for byte, and old with K=24 equals new with K unset.
  - **Parity:**
    - tools/r10_bias/*, sim/em_region/strip_r10.py and the rc3g launch cases are declared home=DroneChirp-TXR in
      tools/parity_manifest.json.
    - The 8 shared files newer here are pushed to the ECP5. Each ECP5 copy equalled this repo's previous version,
      so no ECP5 work is overwritten.
- **Row 5: an --ideal-l section result is a lower bound and is accepted as release evidence (coordinator, 2026-12-17 00:59 by
  `date`).**
  - **The bound** (agent 23, s6/ideal_l/bound.py, tx_path_12g's run_one on s514): the five inductors modelled as L||C
    at the datasheet's minimum SRF (60 fF / 48 fF), and as L alone.
    - mid.py sweeps C at 0, 0.25, 0.5 and 1 times that value. S2-1 rises steadily with C in every row and band, so
      L alone is the minimum across real parts.
    - The pass band differs by 0.01 dB or less.
  - **Whole path, worst S2-1 over 3.7-12 GHz, L alone, nominal / worst of 300 boards:**
    - channel A: rows A-D 84.6/75.3, 86.8/75.7, 73.8/64.2, 98.8/77.3;
    - channel B: 86.0/71.8, 93.1/77.0, 73.4/64.5, 102.4/76.2.
    - Every row has 24 dB or more in hand against 40.
  - **Ruling:** an --ideal-l EM section is judged on the L-alone circuit path (row5_eval.py), with the bar on the
    worse variant.
  - **Output match:** the worst board, channel B row C, reads -17.34 dB against -17, a thin margin the inductors do
    not affect (≤ 0.05 dB). It is recorded, and stays on S6's list.
- **Row 5: every section_12g EM run on RC3 boards was invalid, because of an origin bug. The fix is installed in both
  repos. Output match's thin worst board comes from fab etch on the line (agent 23; coordinator, 2026-12-17 01:10 by `date`).**
  - **The bug:** section_12g.configure() read the pod's origin (U207/U307 pad 13) from hardware/, not from
    --board-file.
    - RC3's U207.13 sits 6 mm further along (y 141.877 on s514, against 135.877).
    - So on s511 and s514 the section was placed 6 mm along the fixed domain: L?94-L?96 and TL?03/TL?04 inside
      port 2's span, L?95/TL?04 in the PML and L?96 outside the domain. Every such run diverged.
    - The ideal-L bound stands, being circuit-only. Rows 3-4 read positions from their own board.
  - **The fix:** sim/em_stubs/section_12g.py c9bec37895a2 -> 6ba89bb6d6dc (s6/align/section_12g_origin.patch).
    - The origin is read from the board modelled, and a new check_span() refuses any section that reaches port 2's
      span.
    - Identical old against new (geom, p1/p2 XML, info) for the ECP5 board and for pod and podB on hardware/.
    - On s514 it reproduces the RC2-validated run's grid (336x218x17), via count (54) and stubs.
    - Shared, so pushed to the ECP5.
  - **Relaunched** (eqO.sh, PGID 3334942): pod and podB p1 then p2 on s514, L||C first and --ideal-l only if the
    watchdog fires.
  - **Output match:** the worst board (B row C, -17.29 dB at 1840 MHz) is set by the board's fab draws.
    - Rank correlation with etch is -0.655. Over-etch plus thick prepreg takes the 7.7 mm jack line from 72.6 to
      83.6 Ω.
    - The PE43711 state and the pad values are not the lever.
    - **fr5m option:** close the jack line's far gap to 0.25 mm, which gives -18.5 dB (+1.2 dB). A circuit sweep of
      jack-line width and gap over all four rows is approved, to find the best option.
- **Output match: channel B's jack line takes channel A's geometry, with R455 moved east. Q2_SIDE v2 fails its
  standing lines. The EM origin audit is clean (coordinator, 2026-12-17 01:39 by `date`).**
  - **The jack-line sweep** (omatch/sweep.py, worst of 300 boards):
    - 0.15 mm with 0.25 mm gaps both sides is best, at -18.5 dB worst board, and it is channel A's own layout. No
      other width or gap does better.
    - Channel B's line is spoiled by S_TRIG on F 0.25 mm from the RF line, with R455 beside it: the pour stands back
      0.6-0.9 mm and two fence vias are missing.
    - **fr5m:** R455 moves about 1.2 mm east (it replaces the 2.0 mm north silk move); S_TRIG ends at a via beside it;
      the pour and the fence vias return.
    - B gains 1.2 dB on row C (-17.3 -> -18.5), 2.0 on row B and 1.1 on row D. Row A gives 0.9 dB and stays at -27.3.
    - J301's reference is rechecked. Corridor runs with --plan-board.
  - **EM origin audit:** no other S6 case reads its origin from hardware/.
    - Rows 1-2 read --board, with window and can guards.
    - Row 6 is parametric, with gnd_vias measured on s511.
    - Rows 3-4 read the s514 copy.
  - **Q2_SIDE v2** (a23f_q2v2b) fails the standing lines.
    - The three lines: SLOW ROW REFUSED 25 (base 0); LOOP0's lane changed (35.0 -> 24.7 mm); one PLANNED COPPER
      REFUSED (the N via 0.13 mm from R132.1, rectangular pad check).
    - G1_VT's refusals come from C739's GND fan-out via displaced by v2's R114/R116 via.
    - Electrically v2 works: TX clock lane 1 is -0.26 dB, and the other three clocks are within 0.02 dB of b507k.
    - **Next:** v2c (N via at y 80.30, C739's tie planned), after lane-only trials bisect LOOP0's change. LOOP0 must
      match b507k.
  - **Row 5's corrected EM runs look stable:** pod p1 is at -19.7 dB at step 71k and falling.
- **Correction: R455 "1.2 mm east" would have sat in a board slot. The site moves north of the slot, LOOP0 gets
  pinned, and site checks must include the outline (coordinator, 2026-12-17 01:51 by `date`).**
  - **Agent 23's room check read copper only.** J301's line runs on a 3.9 mm bridge between two Edge.Cuts slots
    (x 78.95-94.05 and 97.95-108.55, y 162.25-165.35). Plan test a23f_jk1 was stopped and is unused.
  - **Approved site:** R455 at KiCad (103.1, 160.2), F, rot 0, north of the slot.
    - S_TRIG ends at a via (102.59, 161.0) on its B trunk, and the branch into the bridge is deleted.
    - R455.2's tie via goes at (103.61, 159.4).
    - The bridge then holds only the line, pour and fence, as channel A's does.
    - Tests: silk trial G; plan test jk2 with the standing lines plus the bridge's fence-via count; corridor with
      --plan-board.
  - **Standing rule:** a proposed part site or via is checked against the Edge.Cuts outline and every slot, NPTH
    holes, courtyards, keep-outs and all copper. corridor.py's pad check gains the outline, hole and courtyard tests.
  - **LOOP0's lane route depends on lay order even on the base.** With CLK_Q2's lane left out, b507k's LOOP0 also
    moves (23.7 mm).
    - **Ruling:** pin LOOP0 to b507k's route (a rc3_lanes.json pin row, as CLK_Q2 has), whatever the removal trials
      show.
    - Lane trials must give b507k's LOOP0 exactly, on the base and on v2c.
  - **kicad_rails recount:** v2 has 2 nets in pieces (PLL_CE 2, GND 497), identical to b507k's rails. The earlier
    81/85 came from a cached count of the wrong file.
- **R455's final site is plan (75.6, 145.2). corridor.py checks the outline, holes and courtyards. LOOP0's pin gets a
  stopping point (coordinator, 2026-12-17 02:20 by `date`).**
  - **R455 at plan (75.6, 145.2), F, rot 0:**
    - At 73.1 its body took D301's reference spot, and two references were lost (451 placed). At 75.6 none is lost,
      R455's own reference is gained (453), and J301 keeps its spot.
    - S_TRIG's B trunk stops at x 74.35 and reaches pad 1 through a via and 0.6 mm of F.
    - Plan test a23f_jk3 is running. The bar for J301's bridge is 4 fence vias and no foreign copper, as J201's has.
  - **corridor.py** (a23/r11/tools, f3fa6ea67be2) with --plan-board checks every moved pad and fix row against the
    outline and slots (0.50 mm), unnetted holes (0.25 mm), and moved courtyards against the outline and other
    courtyards.
    - The slot site fails 8 items, both good sites clear, and a deliberate overlap is flagged. Keep-outs come next.
  - **LOOP0's pin:**
    - pin v2 gives b507k's vias and fan-outs on both base and v2c, with the centreline 34.6 mm against 35.0. The
      search cuts two corners about 0.6 mm early.
    - **Ruling:** one more trial (the original corridor with end_grow [0.0]). If it is not exact, pin v2 is accepted.
      Determinism is the goal. The accepted pin must pass lane_match, pair_skew and row 7's uncoupled model
      (within 0.5 dB).
  - **Row 5's corrected EM:** pod and podB p1 are at -36 dB about 250k steps in, decaying cleanly.
- **LOOP0 is pinned with pin v2. Row 5's channel A passes. fr5m's package is in a combined plan test (coordinator, 2026-12-17 02:41
  by `date`).**
  - **LOOP0:** v2c's search log shows its corridor disconnected at grows 0 and 1.5 ("0 steps"), so end_grow [0.0]
    cannot work.
    - Its free search moves with lay order: base without CLK_Q2 23.7 mm, v2 24.7, b507k 35.0. It does not collide
      with v2's copper.
    - Pin v2 is taken per the stopping rule: 34.6 mm (B 3.0 / In3 33.4), b507k's vias and fan-outs, identical copper
      on base and v2c.
    - Skew is unchanged at -16.5 ps untuned. Each leg is 0.35 mm shorter, within tune's reach.
    - s514's finished-board RX rows pass (loopback 0 at -0.01 dB). fr5m's finished boards are the gate.
  - **Row 5, channel A, p1** (s514, the corrected origin, L||C; finished at -50.85 dB): worst-board S2-1 per
    row_eval AA 97.7, AB 76.2, AC 59.3, AD 70.7 dB, against 40. Pass. Channel B and p2 are running.
  - **fr5m's package** (build/rc3/a23/s6/pkg_fr5m):
    - revb_plan v2c; the LOOP0 pin and the In4 tab; S_TRIG/R455's tie; tune TROM_RESERVE; silk FARPAD;
    - placement **10f13** = 10f12 plus R113, R114, R116, R455 and C430.
    - The combined plan test a23f_fr5m (PGID 3412214) gates it before it goes to agent 24.
  - **Docs figures overwritten by S6 runs:** serdes_eye.png (restored by agent 23) and clock_paths.png (12-16
    23:58; restored by the coordinator, copy in s6/out/). Every sim call now passes an explicit image path.
- **fr5m: the C430 and R455 2.0 mm moves are dropped, gnss_splitter's placed walk is committed, and the finish-gen
  patch needs a finish test (coordinator, 2026-12-17 02:43 by `date`).**
  - **Agent 24's a24s_m1pt** (fr5m's gated code plus the In4 tab and SILK_FARPAD, C430 0.55 mm south, R455 2.0 mm
    north) breaks the plan:
    - SLOW ROW REFUSED 16; LOOP0 re-planned 35.0 -> 43.0 mm; plan_drc 1 (GND vias 0.05 mm apart).
    - The cause is the fan-out, which runs before the lanes. C430's moved pads take new via spots, the later fan-outs
      shift, and a GND via lands on LOOP0's via spot. R455.2's fan-out via lands on S_TRIG's rows.
    - The same set without the moves (a24s_m2pt) keeps b507k's LOOP0.
  - **Ruling:** the C430 move is dropped. TP412 loses its name; its reference and the test pad stand.
    - The 2.0 mm north R455 move was already superseded by the jack-line site at plan (75.6, 145.2), which plans its
      tie via. That site is judged by agent 23's jk3 and a23f_fr5m standing lines.
    - corridor.py's moved-part check is to include the fan-out vias a moved part brings, not just its pads.
  - **The flags-off full route of fr5m's gated code** (TROM_RESERVE, NEAR_AUDIT, TRACK_NOSTACK_NM, SILK_FARPAD) is
    identical to p2ctl (24102/24102). rc3_place's NEAR table with NEAR_AUDIT on equals the pre-install gen's (118
    rows).
  - **The finish reading the run's gen** (rc11/fr5m/fingen/finish_gen.patch, plus finish_gen_clean_drc.patch;
    DRONECHIRP_FINISH_GEN):
    - The gate-stripped AST equals the base in all 14 files. That is necessary but not enough.
    - Before install: a finish rerun of s514's routed board with FINISH_GEN = s514's run gen must give s514's
      16_fields item for item.
  - **sim/gnss_splitter.py** (home=DroneChirp-TXR): agent 24's revision 10 placed-board walk from gen/rc3_split.py
    (12-11) replaces phase 1's estimate. It is committed with its figure docs/images/sim/gnss_splitter.png
    (06af67af10ad).
- **S6: rows 3 and 5 pass on s514. corridor.py checks moved parts' fan-out vias. fr5m's combined test is rerunning
  without C430 (coordinator, 2026-12-17 02:58 by `date`).**
  - **Row 3, bankA on s514** (5 excitations; analysed in a private tree):
    - every row's leak is under its bar: worst B -72.1 dB against -55 over 3.7-12 GHz, a 17.1 dB margin; A -77.6,
      C -80.9, D -75.5;
    - bank_path's worst of 300 boards with EM: A 91.6, B 84.5, C 66.9, D 81.9 dB against 40.
    - **Pass.** Row 4 (bankB) is running.
  - **Row 5, p1, both channels** (row5_eval, L||C, worst board): A board AA 97.7, AB 76.2, AC 59.3, AD 70.7; B board
    BA 94.7, BB 71.1, BC 61.0, BD 69.3 dB, against 40. **Pass.** p2 is running.
  - **corridor.py** (f1324edbccf5) takes a moved part's fan-out vias from the test's own plan board (in-pad, or within
    3.0 mm on its net's tracks).
    - They are checked against the geometry, other nets' copper and the plan's rows. A plan board showing the part
      elsewhere gives NOT CHECKED, which fails the pass line.
  - **fr5m's package** without C430: placement.py 1d0153b291c6, placement_rc3_10f13.json 078ebf17fab0. The combined
    plan test is a23f_fr5m2 (PGID 3417692).
- **jk3 (R455 at plan (75.6, 145.2)) passes all three standing lines. J301's bridge matches J201's (coordinator, 2026-12-17 03:05 by
  `date`).**
  - **The three lines:** REFUSED 659 against 659, no line differing; SLOW ROW, LANE and PLANNED COPPER REFUSED all 0.
    The lane diff is empty. kicad_rails reads 2 nets / 499 links, as b507k.
  - **bridge.py:** J301's bridge has 4 GND fence vias and no foreign copper or pads (b507k: 3 vias, S_TRIG on F and B
    plus a via, and R455's pads). J201 is unchanged.
  - **R455** carries only its planned copper: S_TRIG's via and stub, and its tie via. It has no fan-out via of its
    own.
  - **corridor --plan-board on 5 boards:** geometry clear (courtyard, slots, holes, 46 keep-outs). S_TRIG is planned
    end to end, so "nothing to join" meets the bar.
  - **This item of fr5m is ready.** It goes to agent 24 in agent 23's package.
- **Q2_SIDE v2c with LOOP0 pin v2 fails the standing lines. q2v2c5 is Q2_SIDE's last try for fr5m (coordinator, 2026-12-17 03:19 by
  `date`).**
  - **q2v2cp:** SLOW ROW REFUSED 14 (b507k 0); lanes CLK_Q2 (intended) and LOOP0 (34.6 mm) differ; kicad_rails
    2/499.
    - Cause 1: v2c's CLK_Q2 lane passes over G1_VT's planned U810.4 via, which is laid after the lanes. The pin via
      moves and refuses G1_INJN and DET_CLK_DECL.
    - Cause 2: pin v2's LOOP0 diagonals shift about 0.6 mm and refuse FF_NTC_A_P's In3 leg, which cascades into
      SNS_SDA, FF_EN_A and FF_NTC_A_P.
  - **Fix under test, q2v2c5:**
    - CLK_Q2's pin row shuts In2 over U810.4's via box;
    - LOOP0 pin v5 (a ±0.08 mm tube with its diagonals' neighbour cells shut) aims to reproduce b507k exactly.
    - Lane trials run on base and on v2c.
  - **The a24s_m2pt reference** (fr5m's gated code and In4 tab, no moves, no Q2_SIDE) matches b507k: REFUSED 659/659,
    SLOW ROW 0, lanes identical, plan_drc 0, the same planned gates.
  - **Stopping rule:**
    - If q2v2c5 is clean (0 SLOW ROW, LOOP0 identical to b507k, kicad_rails as base, TX clock lane 1 within 0.5 dB),
      Q2_SIDE joins fr5m.
    - Otherwise fr5m goes without Q2_SIDE and the LOOP0 pin, and Q2_SIDE continues for the next round. Row 7's TX
      clock lane 1 (-0.82 dB, 8.8 dB absolute margin) stays open until then.
- **LOOP0's pin v8 reproduces b507k exactly. kicad-cli counts as 4 cores (coordinator, 2026-12-17 03:43 by `date`).**
  - **pin v8** shuts the In3 cells two off each of b507k's two centre diagonals (76 cells) inside a ±0.08 mm tube.
    LOOP0's 57 items (B, In3, vias) are then identical to b507k's on both base and v2c.
    - Why v5 and v7 were refused: pairs.free passes a diagonal step only if both staircase cells are free.
  - **CLK_Q2's close box** is final at x 44.6-45.1, y 64.9-66.0 (In2), leaving b507k's corner step free. It ships
    only with Q2_SIDE (package A).
  - **q2v2c9** (v2c, pin v8, the box) is the deciding test under the stopping rule. Package B (no Q2_SIDE, no pin) is
    the fallback, with its combined test a23f_fr5mB running.
  - **Budget:** bell read load 35 of 32 with six kicad-cli drc processes at 300-450 % each. kicad-cli's DRC and
    refill ignore OMP_NUM_THREADS.
    - **Rule** (also in cores_ok.sh's header): call cores_ok.sh 4 before each kicad-cli drc or refill, and run one at
      a time per agent.
- **Row 5 passes on both ports. The LOOP0 pin and CLK_Q2 box leave the base lanes board unchanged (coordinator, 2026-12-17 03:46 by
  `date`).**
  - **Row 5 p2 (pod and podB on s514, -50.5 dB):**
    - Reciprocity holds: |S21| from p1 and |S12| from p2 agree within 0.09 dB below 3.7 GHz. The larger differences
      are only in the -57 to -80 dB notches.
    - row5_eval with p2's coupling gives AA 97.7, AB 76.1, AC 59.3, AD 70.7, BA 94.4, BB 71.1, BC 61.1, BD 69.3 dB,
      within 0.3 dB of p1. **Row 5 passes:** the worst is 59.3 dB against 40.
  - **lt_b9:** the base gen with pin v8 and the CLK_Q2 box gives b507k's whole lanes board (0 items differ). With
    lt_v8 exact on v2c, the pin is deterministic on both.
  - **Budget:** agent 23's kicad-cli calls go through drc_gate.sh: a flock, one at a time, and cores_ok.sh 4.
- **Finish reruns are not item-for-item reproducible, so a seeded A/B/C test replaces the 16_fields bar for the
  finish-gen patch (coordinator, 2026-12-17 03:48 by `date`).**
  - **The cause:** copper added in the finish gets random KiCad UUIDs. DRC names one of several overlapping items by
    UUID, so widen_net's step-downs change from run to run.
    - Control ctl_pll reran widen_net's pll step on s514's own 5_islands and got 3 +3V3_PLL widths different from
      s514's 6_pll.
    - widen_net reads no gen file. fg514 matched s514 through ends, tune and tp.
  - **The new bar:** pcbnew.KIID.SeedGenerator seeded in every KiCad Python, PYTHONHASHSEED=0. After seedchk proves
    repeatability, three trees run s514's finish:
    - A: unpatched tools, the run's gen;
    - B: patched tools, the live gen, FINISH_GEN set to the run's gen;
    - C: patched tools, the run's gen.
    - A = B = C at every step. B's gen reads come only from FINISH_GEN. Gate rows from tools that read the live gen
      are listed by tool.
  - **Follow-up:** a release finish should repeat byte for byte. Agent 24 proposes either a standard KIID seed in
    finish.sh or a geometric pick order in widen_net, whichever is smaller, as a gated patch.
  - **Budget:** agent 24's kicad-cli calls take one flock, call cores_ok.sh 4, and are pinned to 4 cores.
  - **fr5m integration** waits for agent 23's package (A or B per the Q2_SIDE stopping rule). The 02:44 package is
    superseded.
- **Seeded finish steps repeat byte for byte. The A/B/C finish-gen test is running (coordinator, 2026-12-17 04:15 by `date`).**
  - **seedchk:** join_ends and widen_net's +3V3_PLL pass give the same md5 twice when seeded. Unseeded, the PLL pass
    varied by 3 widths.
    - Seeds are per invocation: FG_KIID_SEED plus a crc32 of the script and its arguments, so steps don't reuse each
      other's UUIDs.
  - **fgab** (PGID 3494998): s514's finish, all 16 steps plus gates, as A, B and C. Report in fingen/fgab.txt.
  - **UUID-keyed logic** sits in 8 finish scripts (clean_drc 34 sites, grow_vias 11, fix_vias 10, and others), so a
    seeded launcher in finish.sh is the smaller fix.
    - **Approved** as a gated patch after A/B/C. Its test: seeded twice, byte-identical; flag off, equal to unseeded
      by boardcmp at the non-copper steps.
- **fr5m is package B (no Q2_SIDE, no LOOP0 pin). q2v2c9 refused 6 slow rows (coordinator, 2026-12-17 04:17 by `date`).**
  - **q2v2c9 (v2c, pin v8, CLK_Q2 box):**
    - SLOW ROW REFUSED 6 (SNS_SDA ×5, FF_EN_A F), from the passives' GND fan-out vias (routes.py R.fanout, after the
      lanes) landing on SNS_SDA's rows. The lane-stage boards are identical there.
    - LOOP0 equals b507k, kicad_rails 2/499, TX clock lane 1 -0.21 dB on the rails board (b507k -0.73).
    - Not waived. Under the stopping rule package B goes.
  - **Package B's combined test a23f_fr5mB** equals b507k on all three lines (REFUSED 659 = 659, no line differing;
    lane diff empty; kicad_rails 2/499).
    - The rails board is identical to jk3's, and J301's bridge has 4 fence vias and nothing else.
    - corridor --plan-board is clear for R455.
    - Row 7 and pair_skew equal b507k's.
  - **Package B** (build/rc3/a23/s6/pkg_fr5m/new_B, md5_B.txt):
    - placement.py 1d0153b291c6; **placement_rc3_10f13.json 4a5637022ea1** (10f12 plus R455 only);
    - rc3_lanes.json 9a259321dfa8 (the In4 tab); rc3_slow.json bc9b73de3d88; silk.py b77729ea9c1e; tune.py
      c3dda96e48fc.
    - Flags: TROM_RESERVE, SILK_FARPAD (new), LANE_PIN, IN4_STRIP.
    - Agent 24 integrates it with its gated patches (NEAR_AUDIT, TRACK_NOSTACK_NM) and runs the plan test, then the
      routes.
  - **10f13 names only 4a5637022ea1.** Package A's placement is renamed.
  - **Q2_SIDE continues for the round after.** lpb9 (base, pin v8, box, no Q2_SIDE) tells whether the refusals
    belong to v2c or to pin v8. TX clock lane 1's -0.82 dB on s514 stays the open row 7 item, with 8.8 dB absolute
    margin.
- **S6 row 4 passes on s514, so rows 3, 4 and 5 are closed. fr5m's plan test has started (coordinator, 2026-12-17 04:25 by
  `date`).**
  - **Row 4, bankB on s514** (5 excitations; analysed in a private tree):
    - every row is under its bar: worst C -71.0 dB against -55 over 3.7-12 GHz (16.0 dB margin); B -71.7, A -75.5,
      D -75.6;
    - SW1 to SW2 RFC isolation is -83.6 dB worst at 8-12 GHz;
    - bank_path's worst of 300 boards with EM: A 90.0, B 81.8, C 67.2, D 81.5 dB against 40. **Pass.**
  - **Placement names:** A's is now placement_rc3_10f14_q2.json (078ebf17fab0). 10f13 is B's 4a5637022ea1 only.
  - **fr5m:** agent 24 integrated gen_fr5m from 9c6c2d9 with NEAR_AUDIT, TRACK_NOSTACK_NM and package B. The checks
    pass. Plan test a24s_fr5m started at 04:17.
  - **S6 still open:** strip_r10 and row 7 on fr5m's finished boards, and TX clock lane 1's row 7 item until
    Q2_SIDE lands.
- **fr5m's plan test is clean. Seeds 515/516 are routing. Their finish waits for the finish-gen install rather than a
  partial live gen (coordinator, 2026-12-17 05:00 by `date`).**
  - **a24s_fr5m** (gen_fr5m: 9c6c2d9, NEAR_AUDIT, TRACK_NOSTACK_NM and package B; placement 10f13):
    - REFUSED 659 = 659, no line differing; 0 SLOW, LANE and PLANNED refused;
    - lane lines identical; kicad_rails 81 = 81; plan_drc 0;
    - J301's bridge 4 GND vias and nothing else;
    - the same planned gates as b507k.
    - Its rails board differs from a23f_fr5mB by exactly the items agent 24's three flags made on b507k.
  - **tools/rc3/placement_rc3_10f13.json** (4a5637022ea1) is installed.
  - **The finish's gen:** the guard log shows it reads tune, tidy, rev, outline, board_info, placement, rc3_place,
    revb_plan, decap_plan, stitch and bank.
    - gen_fr5m differs from the live gen in placement.py, rc3_place.py, tune.py, silk.py, routing.py, rc3_lanes.json
      and rc3_slow.json.
    - Installing only tune and silk would give a mixed finish. **Ruling:** fr5m's finishes wait for finish_gen
      (installed once the A/B/C test passes) and read the run's own gen. The seeds take longer to route than A/B/C
      takes to run.
- **Ripped trial vias leave hidden via bans. That explains LOOP0's moves and q2v2c9's 6 refusals. ghost_vias is
  approved for the round after fr5m (coordinator, 2026-12-17 05:03 by `date`).**
  - **lpb9** (base, pin v8, CLK_Q2 box, no Q2_SIDE) has the same 6 SLOW ROW REFUSED as q2v2c9. So they come from pin
    v8, not v2c.
  - **The mechanism:**
    - routing.Router.via() bans a 0.5 mm disc round each via. _kill() lifts the ban only after freeze_vias(), so a
      trial via laid and ripped during the plan stage stays banned.
    - b507k's LOOP0 search leaves 5 ripped trial via pairs banned (637 cells). Pin v8 routes first time and leaves
      none.
    - The passives' later GND fan-out then takes those cells, which sit on rows that were traced on b507k's banned
      grid.
    - Any change to a lane's search can move the later fan-out this way.
  - **Ruling:**
    - A gated lane field ghost_vias sets the same ban discs explicitly. It goes on the LOOP0 pin row, keeping
      b507k's grid exactly. Tests in order: dbgB0, dbgQ, the base full plan test (b507k exactly), then v2c plus
      Q2_SIDE.
    - Agent 23 reports the board-wide count of such bans by lane and stage on b507k.
    - Planned-row reservation is deferred, because it changes the release's fan-out.
  - **fr5m B is unaffected:** it uses the main LOOP0 row, which has the same bans as b507k.
- **ghost_vias passes every test, Q2_SIDE with ghosts passes the standing lines, and package A2 becomes fr5n
  (coordinator, 2026-12-17 06:26 by `date`).**
  - **The ghost_vias tests:**
    - dbgB0: the patch without the field leaves b507k's grid unchanged at every stage.
    - dbgQ: pin v8 with ghosts gives the same grid as dbgB0 through the passives' fan-out (276 GND vias).
    - lpb10 (base, pin v8, box, ghosts) reproduces b507k: REFUSED 659, no line differing; the rails board differs
      in 0 items.
    - **q2v2c10** (v2c, Q2_SIDE, pin v8, box, ghosts):
      - REFUSED 659, no line differing; 0 SLOW, LANE and PLANNED refused;
      - lane diff only CLK_Q2 (23.0 mm) and the ghost line; kicad_rails 2/499;
      - TX clock lane 1 -0.21 dB (b507k -0.73), the others as b507k.
  - **The board-wide ghost map on b507k:** only 12 vias are ripped before the freeze, 10 from LOOP0's search and 2
    from LOOP1's. No other stage leaves any.
    - 36 of 4922 main-stage rows lie within a via's reach of a ghost, an upper bound; 6 were actually lost without
      LOOP0's.
    - LOOP1's 2 points get ghost_vias too, guarding INJ1_N and U104-OUT1_P against a future change to its search.
  - **Package A2** = A (Q2_SIDE v2c, pin v8, CLK_Q2 box) plus the lanes.py ghost_vias hunk plus placement 10f14_q2
    (078ebf17fab0), with LOOP1's ghosts added.
    - After its combined test a23f_fr5mA2 is clean, agent 24 builds **fr5n** and routes 2 seeds alongside fr5m's,
      finishing through finish_gen.
    - fr5n closes row 7's TX clock lane 1 item.
- **Release blocker: KiCad doesn't check same-net necks (min_connection 0.0). C447.1 joins its net through a 0.064 mm
  neck on every finished board. fr5n starts routing (coordinator, 2026-12-17 07:04 by `date`).**
  - **Agent 23's neck scan** (build/rc3/a23/s6/loop0/skew/necks2.txt):
    - Each finished board has about 400 same-net joins narrower than the 0.127 mm minimum. Almost all are backed by
      other copper; 6-7 per board are load-bearing.
    - **C447.1** (10 nF on FF_NTC_B_P), on s501/504/508/511/514: its B stub (51.40, 80.10)-(50.60, 80.10) ends
      0.1428 mm off the trunk's centreline, both 0.15 mm wide. The neck is 0.064 mm, checked by the coordinator. It
      is C447.1's only join: a likely open at the fab.
    - **LOOP1_P's via** (57.20, 67.00) touches its own B leg by 5 µm or less, closing a 1.33 mm loop. The leg's
      length then depends on the fab by about 8 ps, against a 5.3 ps skew bound. pair_skew's rails-stage readings
      flip with it (+14.6 against +2.6 ps on identical copper).
  - **Ruling:**
    - **s514 is not releasable until this is fixed.**
    - Agent 23 writes **fix_necks.py**, a gated finish step. It snaps join ends to the target's centreline (neck at
      least 0.127 mm). A loop short-cut becomes a solid join or a clear gap of at least 0.127 mm, whichever tune's
      length model assumed.
    - Agent 23 also writes **neck_gate**: FAIL on any load-bearing neck under 0.127 mm.
    - Tested on copies of s514 and s501: 0 load-bearing necks; no new pieces; DRC with min_connection 0.127 clean or
      explained; skew within 1 ps between topologies.
    - Then gen/project.py's min_connection goes to 0.127 so KiCad enforces it. fr5m and fr5n run it in their finish
      or as a post step.
  - **Package A2 is clean on every line:**
    - REFUSED 659, no line differing; kicad_rails 2/499;
    - J301's bridge clean; TX clock lane 1 -0.21 dB; pp equals fr5mB's; corridor clear on both fixes.
    - LOOP1's ghosts are a no-op (0 cells differ). It went to agent 24 as fr5n at 07:02.
- **fr5m's two seeds routed clean. fr5n's plan test is running. The ECP5 board has the same unchecked-neck exposure
  (coordinator, 2026-12-17 07:05 by `date`).**
  - **fr5m seeds 515 and 516** routed with 0 nets in pieces in about 5160 s each (convergence.tsv rows r11-fr5m).
    Their finishes wait for finish_gen and then run fix_necks.
  - **fr5n** (gen_fr5n: 9c6c2d9, NEAR_AUDIT, TRACK_NOSTACK_NM and package A2; placement 10f14_q2): plan test
    a24s_fr5n started at 07:03. Seeds 517/518 start only if its standing lines are clean.
  - **A/B/C:** ends through 11_grow are byte-identical across A, B and C.
  - **DroneChirp-ECP5's gen/project.py** also sets min_connection 0.0. Once TXR's neck tools are proven, the same
    neck scan runs on the ECP5 board before any ECP5 release.
- **Correction: C447.1 is soundly joined, and there is no open on any board. The earlier "release blocker" entry
  overstated the finding (coordinator, 2026-12-17 07:15 by `date`).**
  - C447.1's stub ends inside R463.2's pad, a 0.54 × 0.64 mm pad at KiCad (80.438, 95.325) whose centre FF_NTC_B_P's
    trunk crosses.
    - The stub overlaps the pad over 0.108 mm of its length at its full 0.15 mm width. The 0.064 mm graze to the
      trunk lies inside the pad's copper.
    - Checked by the coordinator from s514's 16_fields.
    - The coordinator had checked only the neck's width, not agent 23's "only join" claim, and said "confirmed"
      too broadly.
    - Agent 23's scan joined pads only by track ends inside a pad's box; it is rebuilt to see tracks passing through.
  - **What stands:**
    - KiCad DRC with min_connection 0.127 gives 10 connection_width items on s514 and 7 on s501: LOOP1_P's via touch,
      +3V3_SZG at J1.40, +3V3, +3V3_RF, G1_VT, and 5 GND-fill items. None is an only join.
    - The rebuilt gate on s514: 0 only joins and 15 loop short-cuts under 0.127 mm.
    - **LOOP1_P's via touch** (0.060 mm) makes LOOP1's length fab-dependent. It gets a clear gap of at least
      0.127 mm, matching pair_skew's loop model (P 14.9 mm on B).
  - **s514's status reverts:** releasable as before, subject to the standing rulings. fix_necks remains ordered so
    that min_connection 0.127 can be enforced and LOOP1's topology is fixed. Its target is KiCad's connection_width
    items plus the gate's load-bearing list.
- **fr5n's plan test is clean on every line, so seeds 517/518 are routing. fr5m's routed boards check out (coordinator,
  2026-12-17 07:36 by `date`).**
  - **a24s_fr5n:**
    - REFUSED 659 = b507k = a23f_fr5mA2, no line differing; 0 SLOW, LANE and PLANNED refused;
    - lanes differ from b507k only in CLK_Q2 (23.0 mm) and the two ghost lines, and are identical to fr5mA2;
    - kicad_rails 81 = 81; plan_drc 0; J301/J201 bridges 4 GND vias each; the same planned gates.
  - **tools/rc3/placement_rc3_10f14_q2.json** (078ebf17fab0) is installed for fr5n's finishes.
  - **fr5m 515/516 routed:** lanes_same 12/12 against the plan test, REFUSED 659, plan_drc 0.
  - **A/B/C:** byte-identical through 14_cav.
- **The finish-gen patches are installed: a finish can now read its run's own gen. The seeded A/B/C test passed every
  step (coordinator, 2026-12-17 07:43 by `date`).**
  - **fgab:** s514's finish run three ways, seeded (KIID, PYTHONHASHSEED=0):
    - A: unpatched tools;
    - B: patched, FINISH_GEN = runs/a24s_r10s514/gen;
    - C: patched, flag off.
    - All 16 steps are byte-identical across A, B and C, with clean (the step clean_drc's patch changes) and fields
      at 6d05c7.
    - B's finish steps read gen only from FINISH_GEN. 0 writes outside each tree.
  - **Installed:** finish_gen.patch (3097ec7942ea, 13 tools/rc3 scripts) and finish_gen_clean_drc.patch
    (8972438232f3).
    - Every file's base and result md5 matches the patch header. Old copies are kept in
      build/rc3/a24s/rc11/fr5m/fingen/pre_install_tools/.
    - **Usage:** DRONECHIRP_FINISH_GEN must name the gen/ of a whole run tree (runs/R/gen). Unset, every path is as
      before.
  - **Gate tools still read the live gen/:** analog_ref, detour_check, label_check, launch_check, mask_dams,
    pair_planes, pair_skew and rules_check, and heater_tj_plate.py through the main repo.
    - This is harmless for fr5m and fr5n, whose heater geometry is unchanged. A follow-up points the gates at the
      run's gen.
  - **fr5m's (515/516) and fr5n's (517/518) finishes** now start on their own, unseeded unless finish_seed passes
    seedfin first. Each post file says which.
- **A/B/C's gates differ only in tree names and runtimes. fr5m's finishes are running (coordinator, 2026-12-17 07:47 by `date`).**
  - The thermal gate is an ERROR in all three trees, because they lack main's untracked build outputs. It is a test
    artefact, not a patch effect.
  - 15_clean's log lists DRC items in a different order on identical bytes. This is kicad-cli's report order, of a
    piece with the UUID finding.
  - fr5m 515/516 finish unseeded (finish_seed not yet installed), on cores 14-17, two at a time through agent 24's
    queue. seedfin S1/S2 are next. fr5n 517/518 finish after them, seeded if finish_seed has passed and been
    installed by then.
- **fix_necks, neck_gate and min_connection 0.127 are installed. Every finish from now on sets DRONECHIRP_FIX_NECKS=1
  (coordinator, 2026-12-17 08:40 by `date`).**
  - **Agent 23's tests on copies of s514 and s501** (KiCad DRC at min_connection 0.127):
    - connection_width 10 -> 0 and 7 -> 0;
    - other DRC unchanged (s514 0; s501 its 8 old items); pieces unchanged (0 and 5);
    - pair_skew's largest change 0.10 ps; neck_gate PASS.
  - **The fixes:** short same-net bridges on power and bias joins; tracks from vias or pins into the GND fill; a patch
    over a 0.4 µm crack in GND top's fill.
    - Loops on skew-matched or RF nets are always opened, never made solid. LOOP1_P's via moves 0.129 mm west,
      leaving a 0.128 mm gap.
    - pair_skew's model (which tune matched) is kept. The copper is 0.147 mm shorter than modelled, about 0.9 ps
      against 5.33.
  - **The finish test:** the patched finish.sh on s514's 14_cav.
    - Flag 0 equals the unpatched finish apart from clean_drc's new UUIDs.
    - Flag 1 gives connection_width 10 -> 0 and the necks gate PASS.
  - **Installed:**
    - tools/rc3/fix_necks.py c92f0db5b4e6, neck_gate.py 32664365d599, neck_lib.py 3e877c48a282;
    - finish.sh 2d3072137c40 -> 73dfdbc011ff and gates.sh 355ffad989fa -> 928c7691175c, both replaced by mv, so
      the running finishes keep their open copies;
    - gen/project.py min_connection 0.0 -> 0.127 (9a50d337d108).
    - Old copies are in build/rc3/a23/r11/necks/pre_install/.
  - **Rule:** every finish from now on sets DRONECHIRP_FIX_NECKS=1.
    - fr5m 515/516 started without it, so their clean and fields steps rerun from 14_cav with the flag (the tested
      order).
    - Runs planned before this read min_connection 0.0 from their own gen. fix_necks runs its own DRC at 0.127, so
      it works either way, but each release's .kicad_pro must carry 0.127.
  - **finish_seed.patch** targets finish.sh's old md5 and must be rebased onto 73dfdbc011ff.
- **fr5n's routed boards lose R720.2's and R721.2's GND vias. The cause is a 0.088 mm gap in LOOP0_P's planned B leg,
  which the pin row closes the wrong way. Fix: fr5n2 (coordinator, 2026-12-17 08:48 by `date`).**
  - **KiCad violations on the routed boards, by type** (plan_drc --all):
    - s514 33; fr5m 515/516 32 each (one fewer dangling track); fr5n 517/518 34 each.
    - fr5n's two extra are dangling GND stubs at R720.2 and R721.2 (G0_LDUM).
  - **The cause:**
    - Every rails board, b507k included, has a 0.088 mm gap in LOOP0_P's B leg at KiCad (48.48-48.50, 90.20-90.29).
    - The router closes it after the first pass. On fr5m it moves the diagonal's start, which is harmless. Under pin
      v8 it moves the straight leg's end 0.086 mm south.
    - refill's drcfix then removes the two GND vias (0.444/0.468 mm from the leg against 0.475), leaving R720/R721
      on the B pour only.
  - **Ruling:**
    - Agent 23 closes the gap in the pin v8 row (fr5m's finished geometry), proven by a lane dump and a rails board.
    - It scans b507k's and fr5n's lane copper for any other same-layer end gap under 0.2 mm, as a report.
    - fr5n2's plan test adds the routed-board violation count by type, which must equal fr5m's.
    - fr5n 517/518 finish anyway, for row 7's TX1 on a finished board and lane 0's strip_r10 without those vias.
  - **finish_seed** is rebased onto the fix_necks finish.sh (9ab3d00c3589). seedfin now runs with FIX_NECKS=1 and
    FINISH_GEN set.
- **fr5n's R720/R721 via loss is a UUID-order coin flip in gen/tidy.snap_ends (coordinator, 2026-12-17 08:49 by `date`).**
  - snap_ends moves whichever of two loose ends comes first in board track order. That is the saved file's UUID order,
    from gen's seeded KIID generator (board.py SeedGenerator(4881) plus a crc32 per stage).
  - A2 creates a different number of items before LOOP0's segments, so they draw different UUIDs and the order flips:
    fr5n moves the straight leg, fr5m the diagonal. The geometry going in is identical on every rails board.
  - **Fix for fr5n2:** agent 23 closes the plan gap, so snap_ends has no choice to make.
  - **Robustness, for a later round:** agent 24 drafts a gated geometric snap_ends (DRONECHIRP_SNAP_GEOM): keep
    clearance or refuse, then the shorter track, then lower (x, y).
    - Tests: flag off identical to s514/p2ctl; flag on keeps R720/R721's vias on fr5n's plan; the count of changed
      choices on s514's route.
- **fr5n2: join_ends closes LOOP0's planned end gaps. A gap scan finds 9-10 such gaps per board, only one of which
  costs clearance (coordinator, 2026-12-17 09:14 by `date`).**
  - **The cause:** pairs._fanout starts LOOP0's end-B fan-out from a grid cell that overlaps leg_ties' planned stub,
    not from the stub's end. So the copper overlaps, but the ends sit 0.088 mm (P) and 0.024 mm (N) apart, and
    snap_ends later closes them by UUID order.
  - **The fix:** a gated lane field join_ends (0.2 mm) on LOOP0's pin row only. After the lane, its loose ends move
    onto the net's earlier planned ends, giving fr5m's finished geometry. No item or UUID is added.
    - The dump test: grids identical through "before lane LOOP0", then only a 102-cell re-stamp; R720/R721's vias
      laid.
  - **The gap scan** (lane nets, same net and layer, under 0.2 mm), with both ways snap_ends could close each:
    - 9 gaps on b507k, 10 on fr5n. Only LOOP0_P's costs clearance (-0.031 mm to R720's via one way).
    - The tightest of the rest: RX0_N +0.009 mm to a +3V3 via one way; fr5n's CLK_Q2P In2 at exactly 0.150 one way.
    - The main rows are left for the geometric snap_ends (agent 24's draft; three full-route tests queued).
  - **Running:** fr5n2's plan test (a23f_fr5n2), a full route n2s517 with violations by type (bar: fr5m's 32), and S6
    on fr5n 517/518 when their finishes land.
- **Geometric snap_ends (snap_geom): flag off is identical, and flag on keeps fr5n's vias. It goes in as gated code
  only (coordinator, 2026-12-17 09:48 by `date`).**
  - **Route A** (flag off, audit, p2ctl's gen and env, seed 514): 24102 = 24102 against p2ctl. The audit shows 22 of
    s514's 75 snap_ends choices would flip, all "move the shorter track", none refused. UUID order never broke a
    clearance on s514.
  - **Route B** (flag on, gen_fr5n, seed 517): R720/R721's vias stay. plan_drc --all gives 32 (fr5m's count). Against
    517, 19 choices flip (one end each, 0.05-0.10 mm). Nothing else changed.
  - **Ruling:**
    - fr5n2 uses join_ends, the narrower fix.
    - snap_geom installs gated, flag off, after route C.
    - Flag on is a later-round decision, gated on pair_skew for every pair: several flipped ends are on skew-matched
      lanes.
- **fr5n2 passes its plan test and a routed seed. Package A3 goes to agent 24 (coordinator, 2026-12-17 09:57 by `date`).**
  - **a23f_fr5n2:**
    - REFUSED 659, no line differing from b507k or fr5n; kicad_rails 81 nets in pieces, 0 rails; plan_drc 0;
    - plan_gates as fr5n's; return vias as b507k's;
    - against fr5n's rails, only LOOP0_P's diagonal and LOOP0_N's run differ, each starting at the closed end.
  - **a23f_n2s517** (517's env): violations by type 32, equal to fr5m 515/516. R720/R721's GND vias are laid. The
    CLK_Q2P In2 stub moved as on 517/518, so CLK_Q2's row needs no join_ends.
    - Three lane gaps remain on all routed boards of this line (LOOP1_N F 0.190, RX0_P B 0.175, P2C_CLK_N B 0.150).
      LOOP1_N's is outside snap_ends' 0.15 mm reach and goes with the geometric snap_ends round.
  - **Package A3** = A2 plus join_ends: lanes.py cc779d08dc7c, rc3_lanes.json 9b4f6f809ec6; md5_A3.txt 3d7eb7bff3d1.
    - Agent 24 builds gen_fr5n2.
    - If it equals a23f_n2s517's gen, that route becomes seed 517 and only 518 is routed.
  - **fr5n 517/518** finish for S6 data only. fr5n2 replaces fr5n as a release candidate.
- **fix_necks' fixed GAP at LOOP1_P breaks pair_skew on fr5m's boards. The GAP-or-BRIDGE choice must follow each
  board's own pair_skew walk. Finishes are held (coordinator, 2026-12-17 10:42 by `date`).**
  - **fr5m 515/516 necks reruns:** necks PASS and DRC 0, but pair_skew FAILs: loop line lane 1 -1.12 -> +10.86 ps
    against 5.33, and "loopback 1 + RX1".
    - On these boards LOOP1_P's via meets the far leg of a 2 mm B hairpin through a 0.092 mm neck. pair_skew's walk
      and tune both go through it (P 17.04 mm, N 17.24).
    - The GAP forces the walk round the hairpin (P 19.06 mm). The same geometry is on a23f_n2s517 and every
      fr5m/fr5n routed board.
    - On s514 the walk went round the hairpin (19.06 / 19.06), so agent 23's test there saw 0.10 ps.
  - **Ruling:**
    - For a neck on a pair_skew leg net, fix_necks BRIDGEs if the walk goes through it and GAPs if it goes round.
      A bridge that would break clearance is refused, and the gate reports it.
    - fix_necks runs pair_skew before and after, and exits 2 on any skew change over 0.5 ps or a new limit breach.
    - Tests on 515's and s514's 14_cav.
    - Finish tickets 5-8 wait for build/rc3/a24s/fixnecks_v2.ok, which the coordinator creates on install. 515/516
      rerun again after it.
    - **Later:** tune and pair_skew's walker treat a join under min_connection as open, so no route relies on a
      neck.
  - **Other gates on the reruns:** they match s514's finish row for row, with the necks row PASS (0 load-bearing).
- **fix_necks v2 at LOOP1_P: BRIDGE, then a measured U-turn compensation (coordinator, 2026-12-17 10:53 by `date`).**
  - On 515's 14_cav the GAP trial changes loop line lane 1 by 2.02 mm, so v2 chooses BRIDGE. The bridge alone moves
    the reading -1.12 -> +1.73 ps.
  - **The cause:** pair_skew's short_via rule modelled the via-to-track joint at the track's near end, 0.47 mm from
    the real contact at the track's middle.
    - So the copper as routed is about +1.7 ps whenever the neck joins, and tune matched to the walker's artefact.
  - **Approved:** after the bridge, pair_skew on a trial copy. If the pair moved more than 0.5 ps, the nearest U-turn
    of the net takes the measured change back (clearance-checked, about 0.24 mm here). The after-run gates at 0.5
    ps or the limit (exit 2). If no U-turn can take it, the spot is left (exit 1).
  - **The later upstream item** now includes the short_via rule's joint placement. Agent 23 lists the pairs on s514
    and n2s517 where it moves a joint by more than 0.1 mm.
- **snap_geom is installed in gen/tidy.py, flag off (coordinator, 2026-12-17 11:01 by `date`).**
  - **Route C** (flag on, p2ctl's gen and env, seed 514) changes exactly the 22 ends A's audit counted, and nothing
    more.
    - plan_drc --all is 33 = 33, with an item diff of 0/0.
    - The largest pair_skew change is 0.03 ps (loop line lane 1). Every pair passes, and the same 5 entries are
      unmeasured on both boards.
  - **Installed:** gen/tidy.py d9e920b0b999 -> 524e093266da (snap_geom.patch 540f0a4aee6f). The old copy is
    build/rc3/a24s/rc11/snapgeom/tidy_pre_install.py.
    - Flag off is proven identical by route A (24102/24102).
    - DRONECHIRP_SNAP_GEOM=1 turns it on; DRONECHIRP_SNAP_GEOM_AUDIT=1 logs only.
    - Turning it on is a decision for the next round.
  - **fr5n2's plan test a24s_fr5n2** is clean: it equals a23f_fr5n2 (REFUSED 659, lanes and rails identical), with
    kicad_rails 0/81 and plan_drc 0. Seed 518 is routing. Ticket 5 (a23f_n2s517) waits for fix_necks v2.
- **fix_necks v2 is installed: the repair at each neck follows the board's pair_skew walk, with measured U-turn
  compensation. Finish tickets 5-8 are released (coordinator, 2026-12-17 11:42 by `date`).**
  - **v2** (4cc5341072fd):
    - pair_skew runs on IN first. If it can't run or measures no pair, exit 2.
    - For a neck on a tuned leg, a GAP trial is measured. If the leg changes by more than 0.1 mm, the neck is
      BRIDGEd; otherwise it is GAPped.
    - After a bridge, a U-turn within 3 mm (the bridged net first, then the other leg) takes back the measured
      change, accepted within 0.25 ps. If none works, the spot is left (exit 1).
    - pair_skew on OUT exits 2 on any row moving more than 0.5 ps, a new fail or a lost measurement.
  - **515's full finish** (clean, fields from 14_cav):
    - LOOP1_P is bridged: -1.12 -> +1.73 -> -1.11 ps after LOOP1_N's corner moves 0.302 mm;
    - connection_width 10 -> 0, DRC 0; pair_skew PASS (26 measured, 0 over); necks PASS;
    - the lane row 0.38 ps, corners [0.3, 4.7], unchanged;
    - every other gate as 515's first finish.
  - **s514's 14_cav:** GAP (the trial moves the leg 0.010 mm), +0.01 -> +0.07 ps. Its full finish lands about 12:05;
    if it fails, the coordinator holds the later tickets.
  - **Installed:** tools/rc3/fix_necks.py c92f0db5b4e6 -> 4cc5341072fd. tools/rc3/finish.sh 73dfdbc011ff ->
    4ffcc62437f6, line 135's message only. Old copies are in build/rc3/a23/r11/necks/pre_install_v2/.
  - **Reports for the upstream walker fix:**
    - pair_skew's short_via rule misplaces joints: MID cases move a joint to a track's end, up to 0.473 mm; CAP
      cases skip a via's entry stub on an 0.008 mm graze (41 on s514).
    - Pairs uneven by more than 0.1 mm include s514's loop line lane 1 (0.32 mm) and the bypass links (0.40 mm).
    - agent 23's proposal: join only where the overlap is at least min_connection wide, at the contact point. It
      rolls out with a re-tune in a gen round, never as a gate change on finished boards.
- **fix_necks v2 passes s514's full finish too (coordinator, 2026-12-17 12:03 by `date`).**
  - LOOP1_P is GAPped there (the trial moves the leg 0.010 mm). 9 spots are fixed, connection_width 10 -> 0, DRC 0.
  - pair_skew PASS (26 measured, 0 over; loop line lane 1 +0.07 ps). Lane row 0.38 ps; necks and pieces PASS.
  - Every other gate is as s514's first finish. The finished board (2_fields 78314a02be19) is in agent 23's test tree.
  - So v2 is proven on both cases: BRIDGE on fr5m/fr5n2 boards, GAP on s514. If s514 is chosen for release, its
    release board is made by a proper finish of clean and fields with fix_necks v2, not from the test tree.
- **Seeded finishes repeat byte for byte except fix_necks' ordering. v2e sorts its targets. fr5n2 has two routed
  seeds (coordinator, 2026-12-17 12:57 by `date`).**
  - **seedfin S1/S2:** steps 1-14 are byte-identical. 15_clean and 16_fields are equal by content (0/0), but bytes
    differ: fix_necks applies its fixes in KiCad's DRC report order, which varies, and seeded UUIDs follow fix
    order.
    - Flag off: ends, tune and tp equal s514's finish and fgab_A.
  - **Ruling:** fix_necks v2e sorts every KiCad-report list geometrically, ungated (today's order is random anyway).
    - Tests: v2e against v2d by content on 515 and s514; v2e seeded twice, byte-identical.
    - Then seedfin S3/S4, ahead of fr5n 517. fr5n 518's finish is dropped.
    - finish_seed is rebased as seed3 (1422063e9b15; finish.sh 4ffcc62437f6 -> 4bebee762652).
  - **fr5n2 seed 518** (a24s_n2s518) routed clean: DRC 0, plan_drc 0, 32 violations (as n2s517), lanes_same 12/12,
    REFUSED 659. The finishes for n2s517 (12:49) and the 515 necks2 rerun (12:56) are running with fix_necks v2d.
- **fix_necks v2e is installed: KiCad's DRC report is sorted geometrically before use (coordinator, 2026-12-17 13:14 by `date`).**
  - Seeded twice on 515's first-pass 15_clean: byte-identical (183888ea0612).
  - Against v2d, with UUIDs masked, one item differs on 515 and s514. It is a GND fill crack that KiCad lists twice
    (0.0122 and 0.0002 mm), and v2e patches the same one of the two every time. The other 8 fixes are the same copper.
  - **Installed:** tools/rc3/fix_necks.py 4cc5341072fd -> 98c8d74facfd. The v2d copy is in
    build/rc3/a23/r11/necks/pre_install_v2/fix_necks_v2d.py.
  - **Which version each running finish used:**
    - 515's necks2 rerun had passed its clean step, so it ran v2d.
    - Ticket 5 (a23f_n2s517) was at step 6, so its clean step runs v2e. Its clean log's fix order shows which: v2e
      fixes GND first.
    - seedfin S3/S4 may now start.
- **fr5m's finished boards (necks2) pass every gate s514 passes, plus necks and pair_skew (coordinator, 2026-12-17 13:51 by
  `date`).**
  - **The boards:** 515 f_a24s_r10s515_necks2/2_fields 4cfbbdece529 (fix_necks v2d); 516
    f_a24s_r10s516_necks2/2_fields 688a8858a397 (v2e).
    - Clean and fields were rerun from each board's 14_cav with FIX_NECKS=1.
  - **Gates:**
    - every status equals s514's, with drc 0/0/0 and dc PASS;
    - the necks row PASSes (s514's gates predate it);
    - pair_skew PASS, with loop line lane 1 at -1.11 ps (first pass -1.12; the v1 rerun +10.86).
  - **fix_necks:** 9 fixes each, connection_width 10 -> 0, unconnected 0 -> 0, 0 of 27 pair_skew rows moved.
    - LOOP1_P is bridged by a 0.2 mm B track into the hairpin leg, and LOOP1_N's U-turn corner moves out.
    - The two seeds differ only in the double-listed GND crack patch, the difference v2e fixes.
  - **Other checks:** plan_drc 0, kicad_rails 0, fast_nb 0. dc: +5V 1.890/1.902 % and +3V3 1.723 %, all PASS.
    rail_cover (4 missing) and fanout_moves (10 over 0.30 mm) are pending their s514 base.
  - **S6 on these boards** (row 7, pair_skew, both lanes' EM, strip_r10, phase_kept) is running in agent 23's
    watchers. fr5n2's finishes (n2s517 at 11_grow, n2s518 started 13:47) follow.
- **fanout_moves' tie is fixed. With the fixed tool fr5m equals s514 on fanout_moves and improves on rail_cover
  (coordinator, 2026-12-17 13:58 by `date`).**
  - **The fix** (build/rc3/a24s/post/fanout_moves.py 0db9eb5af7ca): the walk goes a level at a time and takes the
    nearest GND via, then the lower (x, y).
    - On s514 it now finds C289.2's nearer via, a 0.15 mm router stub that file order had hidden. So s514 reads 10
      moved, as fr5m does.
  - **rail_cover:** fr5m misses 4 planned rail rows, all among s514's 5, and covers more of two of them.
  - **build/rc3/a24s/order_deps.txt** lists the order dependencies found and their fixes: snap_ends (SNAP_GEOM),
    fix_necks (v2e), fanout_moves, finish UUIDs (finish_seed) and LOOP0's lay order (ghost_vias).
- **fr5n2's first finished board passes row 7's TX clock, lane 1, but fails lane_match at its eps corners. The
  cause is the tune's step size. A fine-step patch is requested, and the lanes' layer mix is to be studied
  (coordinator, 2026-12-17 14:59 by `date`).**
  - **Row 7 on f_a23f_n2s517/16_fields** (agent 23's s6/n2): TX clock, lane 1 −0.26 / −0.31 / −0.21 dB, PASS.
    fr5m s515/s516 read −0.82 dB. Every other row matches s514's, and crosstalk is −20.3 dB. This is the item
    fr5n2 exists to close.
  - **The rest of that board, against s514's gates:** every status is the same except pair_skew (FAIL on the lane
    row) and necks (PASS).
    - drc 0/0/0. R720/R721 keep their GND vias.
    - rail_cover 4 (= fr5m), fanout_moves 10 (= s514).
    - dc PASS (+3V3 1.726 %).
  - **lane_match:** the nominal is 0.03 ps, but the corners range over [0.1, 5.4] against 5.0. s514 reads
    [0.3, 4.7].
    - DRONECHIRP_LANE_MID was on. The retune aimed at +0.52 ps, but each step was about 1.45 ps (the smallest
      equal-legs F.Cu bump). Its rounds went +1.41 → −0.07 → +1.45 → −0.03 and never came within LANE_MID_TOL
      (0.25) of the aim.
    - Even exactly at the aim, the worst corner is 4.88–4.91 ps. The spread is structural: lane 0's
      data-minus-clock path has about 16.8 mm more outer and 12.3 mm less inner copper than lane 1's (s514:
      16.3 / 11.9). Q2_SIDE's shorter clock legs add about 0.5 ps.
  - **Ruling.**
    - **Agent 24:** a gated DRONECHIRP_LANE_FINE patch to gen/tune.py. Under one bump quantum, it lays bumps on
      both lanes' data pairs on the same outer layer, sized so their difference is the gap. Under the flag the
      tolerance is 0.05 ps. Tests:
      - flag off, identical bytes;
      - fr5n2 517 re-finished with the flag on, every gate reported against f_a23f_n2s517;
      - s514's tune with the flag on, lane corner max at or under 4.7 and every other pair within 0.1 ps.
    - **Agent 24's queue:** the re-finish goes after S3/S4 and ahead of fr5n 517.
    - **Agent 23:** a report-only study of rebalancing the lanes' layer mix, with corner half-spread 4.0 ps or
      less as the aim.
    - **The bar stays at 5.0 ps.** A 0.1 ps paper margin is not treated as margin. The bring-up item (measure lane
      skew through the LOOP paths) stands either way.
  - **Release choice:** fr5n2 if the fine-step re-finish passes every gate s514 passes and its S6 is clean.
    Otherwise fr5m, with row 7's TX clock, lane 1, at −0.82 dB as its one open item.
- **The lanes' layer-mix study is in. T2 is chosen: coupled In2 bumps on TX0's own In2 run, with the length taken
  off TX0's F.Cu trombone (coordinator, 2026-12-17 15:14 by `date`).**
  - **The study:** agent 23, report only, build/rc3/a23/lanemix/README_lanemix.txt. Its model rebuilds pair_skew's
    walk and reproduces n2s517's corners (−0.13, −5.43, +4.33, −0.97 ps; half-spread 4.88).
    - Lane 0 minus lane 1 is +16.0 mm outer (TX0's F.Cu run and trombone) and −11.8 mm inner (TX1's In3 run is
      8.9 mm longer; Q0's In2 run is 2.3 mm longer than Q2's).
    - Each mm of lane difference adds 0.28 ps (outer) or 0.39 ps (inner) to the corner spread.
  - **The options:**
    - **A** (TX0's F.Cu run moved to In2) and **B** (TX1's In2 run moved to F.Cu) are blocked by other nets' vias and
      copper. Each needs a placement and plan change: about a day's round, with routing risk in the pod's densest
      spots. Not taken.
    - **T** (bumps on Q2) touches row 7's path. Not taken.
    - **T2** at 6 / 7 mm per leg gives a half-spread of 2.70 / 2.33 ps. It needs 0 vias and changes no clock path,
      and its room is checked against every net, via, pad and power pour on In2. The bumps add 0.19 to 1.33 mm of
      broadside crossing over In3 nets the run already crosses (5.9 mm). The minimum for half-spread 4.0 is 2.5 mm
      per leg.
  - **Ruling:**
    - Agent 24 adds DRONECHIRP_LANE_IN2_MM to the LANE_FINE patch (off = identical bytes; tested at 6.0). Order:
      remove TX0's trombone, lay the bumps, then re-aim with LANE_FINE. If the trombone can't be removed cleanly,
      stop for a ruling.
    - Tested by re-finishing fr5n2 517, with every gate against its base and the clock pairs unchanged item for
      item.
    - Agent 23 re-runs lane 0 EM, any S6 row the bumps reach, and its model on that board.
- **On fr5n2 517's tune step, T2 with LANE_FINE passes the lane corners at 2.7 of 5.0 ps. fr5n2 518's finish
  repeats 517's lane failure (coordinator, 2026-12-17 16:14 by `date`).**
  - **The patch:** build/rc3/a24s/rc11/lanefine/lane_tune.patch 07fd243ed228 (gen/tune.py e4ae8d5f9f73 →
    cba7919ba6ad). With both flags off it is byte-identical on s514 and on fr5n2 517.
  - **LANE_FINE alone:**
    - s514: [0.4, 4.6].
    - fr5n2 517: [0.4, 4.9], a margin of 0.11. 0 of 26 pairs' skew moved.
  - **T2 (6.0 mm per leg) with LANE_FINE on fr5n2 517:** 0.33 ps nominal, [0.2, 2.7], half-spread 2.70, which is
    agent 23's model.
    - The tune removes 23.58 mm per leg of TX0 trombone, lays 6.00 mm per leg of In2 bumps, then re-lays 15.96 mm
      per leg of trombone.
    - Other pairs: TX0's skew moves +0.01 ps and every other pair 0.00.
  - **Agent 24's bump sites (accepted):** agent 23 checked them as clear by 0.15 mm.
    - Bump 3 crosses +2V8_GNSS on In3, leaving the legs' overlap unbalanced by 0.37 mm.
    - Fallback if S6's lane 0 GNSS rows lose more than 0.5 dB: drop bump 3 (about 5.4 mm per leg, half-spread about
      2.9).
  - **Bring-up item:** the bumps' self-coupling (2-D estimate) makes lane 0 about 1.0 ps (0.5–1.2) faster than
    pair_skew counts. No aim offset.
  - **fr5n2 518 (f_a24s_n2s518/16_fields a10ba6b8fadd):** the same lane row as 517 ([0.1, 5.4], FAIL), the same
    tune rounds, and 0 of 26 pairs moved against 517. Every gate status equals 517's. R720/R721 are intact.
  - **Next:**
    - ticket 9: fr5n2 517 re-finished with both flags (f_a24s_n2s517t2);
    - then agent 23's s6t2: lane 0 EM, the +2V8_GNSS crossing row, row 7, pair_skew, strip_r10, phase_kept and
      the lanemix model;
    - install lane_tune.patch after ticket 9 passes.
- **The seeded finish is installed: finish_seed.patch 1422063e9b15, finish.sh 4ffcc62437f6 → 4bebee762652, plus
  tools/rc3/seeded.py and seeded_apprun (coordinator, 2026-12-17 18:07 by `date`).**
  - **seedfin3** (build/rc3/a24s/rc11/fr5m/fingen/seedfin3.txt), with fix_necks v2e and trees named DroneChirp-TXR:
    - S3 and S4 are byte-identical at all 16 steps (16_fields 256fbc43ac77). fix_necks made the same 9 fixes in
      the same order.
    - Their gates.txt files differ only by the tree path and checks.py's run time. pair_skew measured 26 pairs and
      PASSes. drc and necks PASS.
  - **Flag off (unseeded):** 1_ends, 3_tune and 4_tp equal s514's finish by boardcmp (0/0), and no "seeded" line
    appears.
  - **Install:** the patch was applied in scratch and equals seed3/new for all 3 files. finish.sh was installed by
    mv (tickets 9 and 10 are running on the old inode). Parity PASS.
  - **From here on,** every finish sets DRONECHIRP_FINISH_SEED (seedpost_n.sh does it), beside
    DRONECHIRP_FIX_NECKS=1 and FINISH_GEN = the run's gen. The release finish must be seeded.
- **The release line's gen goes into main gen/ before the release finishes; main's gen/ was behind fr5n2's
  (coordinator, 2026-12-17 18:19 by `date`).**
  - **Main gen/ against fr5n2's run gen** differs in 11 files: lanes.py, placement.py, project.py,
    rc3_lanes.json, rc3_place.py, rc3_slow.json, revb_plan.py, routing.py, silk.py, tidy.py and tune.py.
    - All of gen/* is "forked" in the parity manifest, so the ECP5 is not affected.
    - Main lacks TROM_RESERVE. With main's tune.py plus lane_tune.patch (cba7919ba6ad), fr5n2's re-laid trombone
      goes 4.52 mm deep, out of its reserve (agent 24, lf_tests3). The release tune.py is fr5n2's plus lane_tune
      (a213a08c4d3e).
    - release_hug.sh lays silk from main's gen/silk.py, which lacks fr5n2's SILK_FARPAD.
  - **The install** (after ticket 9 passes):
    - Main takes the run gen's 8 package files and tune.py a213a08c4d3e.
    - It keeps its own project.py (min_connection 0.127) and tidy.py (SNAP_GEOM, flag off, proven identical).
    - Checked file by file against R1's gen, and by a plan test from main gen against a24s_fr5n2.
  - **min_connection:** every finished .kicad_pro so far carries the routed board's 0.0 (s514's finish too).
    - The finish stays as tested.
    - release_hug writes 0.127 into the release copy and runs KiCad's DRC there. It must give 0 of every type,
      reported against in/'s DRC.
  - **R1 and R2** (fr5n2 517 and 518, seeded, with LANE_FINE and IN2 6.0) are queued after the install.
- **S6 on fr5n2's first finished board (f_a23f_n2s517/16_fields 1676ab429397): everything fr5m passes, it passes
  too, plus row 7. Its one open item is the lane match, which ticket 9 (T2 with LANE_FINE) addresses (coordinator,
  2026-12-17 19:46 by `date`).**
  - **Row 7:** bar PASS. TX clock lane 1 −0.26 dB (fr5m −0.82). Sampler clocks −0.41 and −0.47 dB. Crosstalk
    −20.3 dB.
  - **pair_skew:** every intra-pair row passes. The lane match is [0.1, 5.4], FAIL, the known item.
  - **EM, lane 0:** all transmit and item 11 rows pass. The pod line reads 60.3 dB, against fr5m's 56.0.
  - **EM, lane 1:** the TX lane misses the pair bound at 63.1 against 67 (fr5m 63.0). Under 00:37's ruling the
    pair bound is reported, not chased. The ruled per-leg figure is the bar.
  - **phase_kept, ruled:** lane 0 80.9 / 80.6, lane 1 72.5 / 72.4. Both lanes clear 67 by at least 5.4 dB.
  - **fr5m's necks2 boards (515 and 516):** row 7 FAIL (TX1 −0.82). Everything else as before; lane match
    [0.3, 4.7].
  - **Next:** s6t2 on ticket 9's board (f_a24s_n2s517t2). It re-runs lane 0's EM, because T2 re-lays TX0's
    trombone. n2s518's S6 is still running.
- **Ticket 9 passes Test 2, and the release gen is installed in main gen/ (coordinator, 2026-12-17 20:01 by `date`).**
  - **Ticket 9:** fr5n2 517 re-finished with T2 and LANE_FINE, unseeded (f_a24s_n2s517t2/16_fields
    806c6b682912; build/rc3/a24s/rc11/relgen/../lanefine/cmp/t2report.txt).
    - The lane row passes: 0.33 ps nominal, [0.2, 2.7] against 5.0.
    - Every other gate status equals f_a23f_n2s517's. checks.py goes from 8 FAIL to 7; the only change is
      lane_match.
    - pair_skew: only TX0 moves (+0.01 ps). No clock pair changed by a single item.
    - drc 0/0/0, necks PASS, fast_nb 0, kicad_rails 0, rail_cover 4, fanout_moves 10, stitch 24 nets: each the
      same as 517's.
  - **Run-to-run differences from 6_pll on** (widen_net's order on an unseeded finish):
    - +2V5_CML: power_vias leaves 2 of 78 against 2 of 77. One pair via found no spot beside widened +3V3_RF
      copper.
    - +3V3_PLL and +3V3_RF widths, some of them far from both lanes.
    - So R1 (seeded) is the board of record. S6 carries over from ticket 9's board only where boxdiff shows the box
      identical.
  - **Install:**
    - build/rc3/a24s/rc11/relgen/install.sh c8df32a41feb moved 9 files in from the run gen: lanes.py, placement.py, rc3_lanes.json,
      rc3_place.py, rc3_slow.json, revb_plan.py, routing.py, silk.py b77729ea9c1e and tune.py a213a08c4d3e.
    - check_relgen.sh PASSes over 45 run-gen files. The exceptions: project.py keeps main's min_connection
      0.127, and tidy.py stays 524e093266da with SNAP_GEOM off.
    - R1's gen equals ticket 9's file by file. Parity PASS (gen/* is forked).
  - **Next:**
    1. idtest.sh: a plan test from main's gen against a24s_fr5n2.
    2. R1 (ticket 11) and R2 (ticket 12) through q_rel.sh.new.
    3. Agent 23's release S6 table on R1.
    4. The release dry run with release_hug.sh.new (min_connection 0.127 and KiCad DRC 0 on out/).
- **fr5n is closed. Its finished board shows R720/R721 without GND vias, which confirms fr5n2's choice
  (coordinator, 2026-12-17 20:20 by `date`).**
  - **The board:** ticket 10, f_a24s_r10s517 (fr5n), unseeded, 16_fields c6878b2f84a2. Every gate status equals
    f_a23f_n2s517's, and the lane row is [0.1, 5.4] as before the lane tune.
  - **The install overlap:** its 16_fields step and gates ran after the release-gen install. Gate tools that
    ignore FINISH_GEN read main's new gen, so the board is not used beyond the R720/R721 comparison.
  - **R720.2 / R721.2:**
    - On fr5n they have no GND fan-out via. Their 0.6 mm B.Cu stubs dangled and clean_drc deleted them, leaving
      each pad on its 2 thermal spokes.
    - On fr5n2 (517 and 518) each stub ends in a 0.45 mm GND via, beside the same spokes.
  - **Agent 24's scripts installed by mv:** q_rel.sh 21cd342c93cb and release_hug.sh c00ffb3c4205. q_rel's dry
    checks pass for R1 and R2. idtest (the plan test from main's gen) is due about 21:00. R1 and R2 are queued only
    if it is clean.
- **R1 passes every gate that f_a23f_n2s517 passes, plus the lane match. It is the release candidate, pending agent
  23's S6 table (coordinator, 2026-12-17 23:46 by `date`).**
  - **The board:** ticket 11, f_a24s_n2s517r1: fr5n2 517 re-finished, seeded (DRONECHIRP_FINISH_SEED), with
    LANE_FINE=1 and LANE_IN2_MM=6.0 on the release gen. 16_fields 70758afa0a0c. Reports:
    build/rc3/a24s/rc11/lanefine/cmp/r1_vs_517.txt and r1_vs_t2.txt.
  - **Lane row:** 0.33 ps nominal, [0.2, 2.7] against 5.0, PASS. 3_tune equals ticket 9's by content.
  - **Against 517:** every gate status is the same except pair_skew (FAIL to PASS). checks.py goes from 8 FAIL to 7, and
    the only rule that moved is lane_match. drc 0/0/0, necks PASS, fast_nb 0, kicad_rails 0, rail_cover 4 (same
    rows), fanout_moves 10 (same refs), stitch 24 nets. dc all PASS: PLL 0.627 % (517 0.644), +3V3_RF 0.634 % (0.635),
    +3V3 1.723 % (1.726), +5V 1.900 % (1.893). 8 of 555 nets differ, and no clock net: TX0 and TX1 from the tune, plus
    widths on +2V5_CML, +3V3_PLL and +3V3_RF and 2 GND stitch vias, all from 6_pll's widen_net.
  - **Against ticket 9:** every gate status is the same. power_vias is 2 of 77 against ticket 9's 2 of 78, because R1's
    12_fix places the +2V5_CML pair via at (93.21, 70.72) that ticket 9 lacked, the same as 517. 4 of 555 nets differ
    (+2V5_CML, +3V3_PLL, +3V3_RF, GND), and the first difference is at 6_pll.
  - **Finding (widen_net):** on an unseeded finish, widen_net's step-downs follow KiCad's UUID order. Seeded finishes
    are repeatable, but they do not equal unseeded ones. This is a later-round item: put widen_net in a geometric
    order (order_deps). It does not affect this release, which is seeded.
  - **R2 (ticket 12, f_a24s_n2s518r2, 16_fields 8b5530188959):** gates.sh 10 FAIL, 0 ERROR. Every status equals
    518's except pair_skew (FAIL to PASS), and every status equals R1's. Lane row [0.2, 2.7]. 7 of 555 nets differ
    from 518, no clock net. R2 is the repeat check (R2's light check is agent 23's).
  - **Next:**
    1. Agent 23's release S6 table (rel/R1/TABLE.md, under ruling R1).
    2. Then the release dry run on R1 with release_hug.sh: min_connection 0.127 in out/, and KiCad DRC 0 on
       in/ and out/.
- **The release_hug rehearsal on R1 is clean. The real release run waits for R1's S6 table (coordinator, 2026-12-18 00:10 by `date`).**
  - **The run:** release_hug.sh c00ffb3c4205 on f_a24s_n2s517r1/16_fields, DATE 2026-12-17, into the scratch folder
    build/rc3/a24s/rc11/release_dry/r1_rehearsal/ only. The release folder was not written.
  - **min_connection:** out/ and hw/ have 0.127 (one key edited); in/ keeps 0.0.
  - **KiCad DRC --severity-all:** 0/0/0 on in/ (at 0.0) and on out/ (at 0.127). On hw/, gates.sh's drc reads 0 items
    against frozen_hw_rc3_11, and necks PASS.
  - **Silk:** copper_same 15795/15795, 0 differ. SILK_FARPAD is in effect. 452 references placed (s514's dry run
    451).
  - **Hug and stamps:** hug_verify reads "B is A moved". STAMPS OK: every date reads 2026-12-17.
  - **Gates on hw/** (tag rc3_rel_r1_rehearsal): every status equals R1's finish gates except two. anchor goes to FAIL,
    because the hug moves every part by 5.000 mm; the hugged-frame ruling reads anchor from the un-hugged gates. sheet
    goes to PASS.
  - **For the real run:** copy only .kicad_pcb, .kicad_pro, .kicad_dru and checks/ from hw/. Leave out .kicad_prl,
    which KiCad writes, and .pkl. Give DATE explicitly.
- **The bump 3 fallback fired on ticket 9's lane 0 EM. R1 stands, and one EM decides bump 3 by a criterion set
  now (coordinator, 2026-12-18 00:16 by `date`).**
  - **The data** (agent 23; t2/s517t2, 00:12; ticket 9 against n2s517, worst / band, dB):

    | Row | n2s517 | Ticket 9 |
    |---|---|---|
    | Pair bound | 68.1 / 67.7 | 67.2 / 66.6 |
    | Ruled | 80.9 / 80.6 | 79.5 / 78.9 |
    | Diff | 86.5 / 84.9 | 84.8 / 83.0 |
    | In phase | 69.1 / 68.8 | 67.8 / 67.4 |

    - Pod line L1: 60.3 both (bar 59).
    - Lane 1 is unchanged.
    - Lane 0 now misses the pair bound in band (66.6 against 67), the same kind of miss as lane 1's 63.1. Under the
      2026-12-17 00:37 ruling the pair bound is reported, and the ruled per-leg figure is the bar: 78.9, which clears
      67 by 11.9 dB.
  - **Why the fallback is not taken as written:** it assumed the loss would come from bump 3's unbalanced +2V8_GNSS
    crossing, which would show as conversion to common mode. The difference mode lost as much as the common mode
    (1.7-1.9 dB against 1.2-1.4), which points to T2's 6 mm a leg of added In2 run as a whole, not to bump 3. Dropping
    bump 3 also means a gen change, a re-finish and a re-aim of the lane match.
  - **The test, and the criterion fixed in advance:**
    - Agent 23 runs lane 0's EM on a copy of ticket 9's board with bump 3 straightened. It runs at the lowest priority,
      after the jobs R1's table needs.
    - If that board beats ticket 9 by more than 0.5 dB on the ruled row and on the pair bound: drop bump 3, as a
      seeded re-finish (R3), and its lane row must PASS.
    - Otherwise R1 and T2 stand, with no further bump work in this revision.
    - A second variant, all four bumps straightened, runs only if it delays nothing. It is information for the next
      revision.
  - **The release** waits for this answer as well as R1's table. There is no rush, and the criterion is set before
    the data.
- **The install-stage rehearsal is done. Patch (a) is installed now, and the rest wait for the release (coordinator,
  2026-12-18 00:54 by `date`).**
  - **Agent 24's rehearsal:** build/rc3/a24s/rc11/install_reh/ (README.txt, INSTALL_COMMANDS.txt c48007740168,
    patches/MD5SUMS). It ran on a `git archive` copy, with no network calls, and main untouched.
  - **Patch (a), a_rev_readers.patch a51ca7e36467, installed:** every reader of DRONECHIRP_REV follows gen/rev.py.
    - gen/rev.py gains DEFAULT ("rc21") and REV, and running it prints rc3 or rc21.
    - DRONECHIRP_REV=rc21 names RC2.1 explicitly. gates.sh's GATES_REV= stays RC2.1.
    - heater_tj_plate.py's hard-coded ROOT is fixed.
    - Identity: byte-identical on 14 modules' values, thermal, thermal_gate, heater_tj, heater_design and doc_check,
      under unset, rc3, rc21 and empty (id2/VERDICT.txt, base 42b8c83). make -C firmware check-gen exit 0.
    - sim/pi/cases_pod.py is shared, so it went to the ECP5 through parity_check --push, after checking the ECP5
      HEAD copy equalled ours (98ea41e25a4e). The ECP5 has no gen/rev.py, so it keeps the variable's own rule, which
      I checked there. Parity PASS.
  - **Held for the install:** (b) the flip (b_rev_flip.patch 119feb51c323), (c) the sheet and HARDWARE_BOARD
    (2fa9a9d816bf), and (d) doc_check's RC2.1 claims (88054add4ce9).
  - **The install takes from frozen_hw_rc3_11** the six .kicad_sch, checks/erc.json and lib/ as well as hw/'s pcb,
    pro, dru and checks/netlist.net. Without the schematics, pcb_check finds 299 parity items.
  - **Ruling, blocker 1 (launch_check on G1_D's In2 line, 39 of 303 points without In3 GND):** this is the crossing
    accepted 2026-12-16 (in2 gate; In1 GND unbroken over G1_D). Option (ii): a narrow accepted-item list in the
    pod's forked board_info.py.
    - The entry is keyed to the net, the layer, the segment's ends within 0.01 mm, and at most 39 failing points,
      with the DECISIONS reference.
    - Any other item, or this one grown, still fails.
    - launch_check.py is shared: it reads the list with getattr and a default of empty, so the ECP5 is unchanged.
      Then it is re-proved through gate_proofs. Dropping the whole gate (option i) is refused.
  - **Ruling, blocker 2 (pin_audit, six RC3 parts with no table):** agent 24 drafts patch (e) to
    tools/pin_audit_config.py, with tables for TPS2553 (U750/U850) and LM66100 (U751/U752/U851/U852) from the local
    data sheets.
    - The tables check absolute maxima.
    - The LM66100's 1.5-5.5 V VIN range is its conducting condition. A feed at 0 V (the receiver's antenna supply
      off) is that diode's blocking state and within its absolute maximum, so it is not a violation.
    - Each row cites its data sheet page, and the rows come to the coordinator before install.
  - **Also for the install:**
    - mfg/release_blockers.md needs an RC3 revision (patch f): known limits and changes since the freeze, from
      DECISIONS.
    - DETAILS' "placement 9e, 916 parts" is stale (R1: 10f14_q2, 995).
    - The cost claims in README.md:62 and PLAN.md:401 follow cost_estimate.
    - The gate proofs for label_check, launch_check and pair_skew are stale in main too, and are re-proved at
      the install.
  - **Outside requests at make_release:** jlc_api's parts lookup, and footprint_check's fetch of 30 land drawings
    from EasyEDA. Both are reads of public part data, not uploads, and RC2.1's release made the same calls. Before
    they run, footprint_check's User-Agent, which names the project, becomes a generic client string like jlc_api's.
- **Patch (e), pin_audit's tables for the TPS2553 and LM66100, is installed (coordinator, 2026-12-18 01:05 by `date`).**
  - The patch is e_pin_audit_tables.patch 47c7e2c82410, in build/rc3/a24s/rc11/install_reh2/patches. It touches
    tools/pin_audit_config.py only, which is forked.
  - **TPS2553 (U750, U850):** IN is checked against its recommended 2.5-6.5 V (tps2553.txt:226), as the house does
    for supply inputs. The other pins are checked against absolute maxima (:194), with the ±7 V IN-to-OUT rating
    quoted.
  - **LM66100 (U751/U752/U851/U852):** checked against absolute maxima, VIN -6..6 (lm66100.txt:143). The recommended
    1.5-5.5 V is the conducting condition, quoted, not checked.
  - **Rails:** G0/G1_BU is 0-5.5 V (the receiver's antenna supply, 5 V + 10 %). BP and BL are 0-3.465, and BK, BO
    and CE are 0-5.5. Every derived rail is held to its exact member list.
  - **The coordinator's checks:**
    - hardware/'s (RC2.1) output is byte-identical before and after, PASS.
    - On rc3_11's netlist (36122bde8320): PASS, 525 power rows, 0 FAIL, and the 36 new rows are present.
  - **Agent 24's planted faults P1-P4 each FAIL.** P4 confirms that IN's recommended bound bites.
  - **The config's md5 changed, so pin_audit's gate proof is re-proved at the install,** with label_check,
    launch_check and pair_skew.
- **Patches (g) and (h) are installed. (f) waits for R1's lane 0 row, and (b), (c) and (d) wait for the release
  (coordinator, 2026-12-18 01:33 by `date`).**
  - **(g) g_launch_accepted.patch ee01501348b9:** gen/board_info.ACCEPTED (RC3 only; empty on RC2.1) holds one entry,
    for G1_D's In2 line against In3.Cu.
    - The segment is (69.49, 84.91)-(69.49, 89.35) in launch_check's design frame, within 0.01 mm, at most 39 points.
      The ref is DECISIONS 2026-12-16.
    - tools/launch_check.py (shared) prints an accepted item as ACCEPTED, and an entry that matches nothing as
      "matched nothing". Only the release's main mode passes the list.
    - The coordinator's check: launch_check on hardware/ (RC2.1) gives byte-identical stdout and launches.json before
      and after, and hardware/ is unchanged.
    - Agent 24's tests:
      - R1 exits 0 with G1_D ACCEPTED.
      - max_points 38 FAILs.
      - The segment on G0_D FAILs, and so does a 0.5 mm move.
      - The ECP5 copy is byte-identical in main and --in2 modes.
  - **(h) h_footprint_ua.patch f4b1b7079ae1:** mfg/footprint_check.py (shared) now sends the generic User-Agent
    "kicad-release-tooling/1.0 (Python-urllib)", with no project name. Agent 24's offline header capture confirms
    it.
  - **Both shared files** went to the ECP5 through parity_check --push, after checking that the ECP5 HEAD copies equalled
    ours. Parity PASS.
  - **Rulings:**
    - make_release's "Changes since the freeze" heading stays. (f) writes RC3's section truthfully under it.
    - doc_check is re-proved at the install, with label_check, launch_check, pair_skew and pin_audit.
    - Agent 24 checks whether the heater gains, derived on placement 9e, carry over to 10f14_q2 by identity, or
      re-derives them in scratch.
    - (h2) gives tools/fetch_datasheets.py and sim/filters_lb.py the same generic UA.
- **(h2) is installed. The heater gains are re-derived for 10f14_q2 and will be installed. Loop 1's smaller
  headroom is a known limit (coordinator, 2026-12-18 01:47 by `date`).**
  - **(h2) h2_fetch_ua.patch 9155503e7f4e:** tools/fetch_datasheets.py and sim/filters_lb.py (both shared) send the
    generic UA. The ECP5 HEAD copies equalled ours. Parity push, then PASS. No *.py outside build/ still sends
    "DroneChirp-tools".
  - **Heater gains:** the 9e gains don't carry over by identity.
    - 10f14_q2 moves Q501 by 14.62 mm and turns it 90 deg, out of lane 1's GNSS window. R543 and R544 move 2.0 and 1.5
      mm, and the loop sensors U505 and U508 0.75 and 1.70 mm. R1's bridges differ from pb12's.
    - Agent 24 re-derived the gains in scratch (install_reh2/heat). The procedure reproduces 9e's layout and headers
      byte for byte.
    - The new gains: loop 1 Kp 271.2 -> 240.9 mW/C, loop 4 Ki 2.458 -> 2.216; loops 2 and 3 within 1 %. Overshoot
      +0.02 / +0.05 / +0.59 C. make unit: 0 failures, 21156 checks.
    - Ruling: the firmware carries gains for the board being built. Agent 24 drafts the patch: heater_design's RC3
      constants, thermal_layout_rc3_q2.json, and the two RC3 headers.
  - **Known limit:**
    - In "flight, prop wash, cover", loop 1 needs 2.22 W of its 2.5 W cap (1.74 W on 9e), and it saturates at a
      further 10 C drop, as loop 2 already did. The cause is Q501's re-site, which cuts U505's response from 15.91 to
      10.21 K/W.
    - The design case still regulates. Loop 1's cap is bound by J1.40's 1.6 A budget, at 1.554 A at full heat, and
      Q501's site is set by the GNSS EM. So this is recorded, not chased.
    - It goes in (f)'s known limits and HANDOFF section 7. The campaign rows on 10f14_q2 are checked if they are
      cheap.
- **Patch (i) is installed: RC3's heater gains are derived on R1. R1's thermal campaign passes every row
  (coordinator, 2026-12-18 02:11 by `date`).**
  - **i_heater_gains_q2.patch 63c3860a5409:**
    - firmware/tools/heater_design.py's RC3 constants name placement 10f14_q2, build/thermal_bridges_rc3_r1.json (a
      byte copy of R1's gates/therm/bridges.json, checked by cmp) and build/thermal_layout_rc3_q2.json. Both files
      are un-ignored and tracked.
    - The RC3 headers are heater_params_rc3.h b2416a869632 and thermal_model_rc3.h 1ea2861f3a87.
    - THERMAL.md:25 and firmware/README.md:609 quote the new gains, with 9e's as history.
    - A missing bridges file now stops heater_design. Before, main's RC3 check-gen failed on a fresh clone, because
      pb12's bridges file was untracked.
  - **The coordinator's checks:** make -C firmware check-gen exit 0; make test exit 0 (unit_tests 21156 checks, 0
    failures; swd_regs and pin_modes 0 failures); parity PASS.
  - **The campaign on R1** (agent 24; a22h's thermal_timing gate, 10f14_q2, R1's bridges and copper grid; P2f ps):
    - -20 C 2.07, -10 C 2.07, 0 C 1.97, 10 C 1.49, 20 C 0.93, 30 C 0.82, 40 C 1.66. The bar is 4.6. 9e read up to
      4.73, and RC2.1 up to 1.73.
    - Every row passes, and no group runs at its cap. Group 1 is at most 1.96 W.
    - The "calibrate 32 C below the set point" note was 9e's and does not apply to R1, so CAMPAIGN.md (shared)
      needs no change.
  - **Loop 1's headroom** is a bring-up item in HANDOFF section 7.
- **A crashed step logged "exit 0": the logging pattern is fixed, and R1's table waits for an input audit
  (coordinator, 2026-12-18 06:48 by `date`).**
  - **What happened:** agent 23's R1 table for rows 3 and 4 needs two checks: the leak margin, and bank_path's
    S2-1 >= 40 dB on the worst of 300 Monte Carlo boards. bank_path crashed on both R1 and ticket 9. The private
    sim tree lacked sim/em_lib/data/compact.json. The runner still logged "exit 0".
  - **Cause:** in `echo "$(date +%H:%M) end $n exit $?"` the $(date) runs first, so $? is date's 0. Tested:
    `false; echo "$(date) exit $?"` prints exit 0. Agent 23's scripts have 38 such lines. Agent 24's campaign
    runner and the tracked sim/em_lib/queue.sh have it too. release_hug.sh:93 puts `exit $?` first, so it is right.
  - **Effect so far:** none on a committed conclusion.
    - Agent 23 caught the missing bank_path result itself and held the table back. Rows 3 and 4 had shown PASS
      on the leak margin alone.
    - bpfix.sh re-runs bank_path for ticket 9 and R1 with em_lib/data copied in, and it captures x=$? first.
    - The R1 thermal campaign is complete: 22 of 22 jobs have results and no log has a traceback. Only its logged
      rc was meaningless.
    - Among R1/var and t9/var, only the three bank_path logs have a traceback.
  - **Rulings:**
    - No runner's logged exit status counts as evidence. Each table row is checked on its inputs: the producing
      log has no Traceback or Error, and the output it reads is non-empty and newer than the step's start.
    - summ.py marks a row INCOMPLETE on a missing, stale or crashed input.
    - Scripts that are not running are fixed by writing .new, then mv. Running ones are left alone.
    - sim/em_lib/queue.sh is fixed in both repos (x=$? right after the job). Tested on jobs false, exit 3 and
      true: logged 1, 3 and 0. Parity PASS.
    - Lesson in CLAUDE_PCB.md (OpticsPCBs ca0fa9f).
- **R1's release S6 table is complete: every row passes under its governing bar, and every input passes the audit.
  R2's light check holds. (coordinator, 2026-12-18 07:12 by `date`)**
  - **Files:** build/rc3/a23/s6/rel/R1/TABLE.md, rebuilt 07:10, and rel/audit_R1.txt. Both are committed as release
    evidence.
  - **What the audit checks:** every step behind R1's rows, behind ticket 9's carried or base rows, and behind R2's
    check. Each step's log has no Traceback or Error, and each output is non-empty and newer than the step's start.
    The bump variants show FAIL there only because they are still running.
  - **Lane EMs (strip_r10):**
    - Lane 0: pair bound 67.2 / 66.6. Lane 1: 63.3 / 63.2. Both FAIL on the pair bound alone, as on ticket 9.
    - phase_kept rules (2026-12-17 00:37): ruled 79.5 / 78.9 and 72.5 / 72.5 against 67. PASS.
  - **Rows 3 and 4 (bank A and B):**
    - Leak margins: 17.5 dB measured on R1, and 16.0 dB on bank B, whose EM is carried from ticket 9 by box identity.
    - S2-1, bank_path's 300-board Monte Carlo worst with EM: 66.9 and 67.1 dB against 40. The coordinator checked
      that summ.py reads S2-1's quantity, mc.supp_3p7_12_with_em_db: transmit-path suppression below the pass band,
      SIMULATION_PLAN.md:134. Bank A row C's 300-board rejection is 50.2 dB, so it also meets S2-2's 30 dB goal.
  - **Row 5:** 59.3 / 59.3 dB. The section EMs are carried by box identity; the bound and eval were rerun on R1.
  - **Row 6:** J701 -24.35 dB, carried. J801 -26.90 dB, measured on R1.
  - **Whole-net rows:**
    - Row 7: PASS, the same as ticket 9 and 517.
    - pair_skew: 0 rows over. Lane match 0.3 ps [0.2, 2.7] against 5.0.
    - The lanemix model equals pair_skew.
    - +2V8_GNSS: P-N 0.37 mm (reported).
  - **R2 against n2s518:**
    - Lane match FAIL 0.03 [0.1, 5.4] becomes PASS 0.33 [0.2, 2.7].
    - 26 of 26 intra-pair rows PASS, none moved by 0.05 ps or more. Row 7 is identical.
    - T2 holds on a second route.
  - **Next:** variant A against the four-number criterion (49ab4f3). Then (f)'s lane 0 placeholder is filled from
    R1, or from R3 if A meets the criterion.
- **Bump 3 stays and no R3 is needed: variant A does not meet the four-number criterion. R1 stands as the release
  candidate, and (f)'s lane 0 line is filled. (coordinator, 2026-12-18 08:17 by `date`)**
  - **Criterion** (49ab4f3, fixed in advance): drop bump 3 only if variant A beats ticket 9 by more than 0.5 dB on
    all four of ruled worst, ruled band, pair-bound worst and pair-bound band.
  - **Lane 0 phase_kept, worst / band (dB):**

    | Row | n2s517 | Ticket 9 (= R1) | Variant A, bump 3 straightened | Variant B, all four straightened |
    |---|---|---|---|---|
    | Ruled | 80.9 / 80.6 | 79.5 / 78.9 | 79.1 / 78.7 | 78.5 / 78.4 |
    | Pair bound | 68.1 / 67.7 | 67.2 / 66.6 | 66.9 / 66.4 | 66.5 / 66.4 |

    - Variant A is 0.2-0.4 dB worse than ticket 9 on all four numbers. The coordinator read both phase_kept logs, and
      the input audit (rel/audit.py, re-run by the coordinator) is clean on every step of both variants.
  - **What variant B shows** (information only):
    - Straightening all four bumps does not recover the 1.4-1.7 dB that ticket 9 lost against n2s517. B is about
      0.5 dB worse than ticket 9 on the ruled figures, so the bumps are not the cause.
    - The loss lies in T2's other changes in lane 0's box:
      - the trombones removed from F.Cu;
      - LANE_FINE's re-aimed TX0 and +3V3_PLL tracks;
      - the F.Cu and In2 GND fill, 10.6 and 4.8 mm^2 changed.
    - The worst frequency moves from 1318 MHz (n2s517) to 1380 (ticket 9), 1430 (A) and 1515 (B).
    - A later revision that wants lane 0's margin back looks at the trombone and re-aim geometry, not the bumps.
      Added to the later-round list.
  - **Pod line at L1:** R1 60.1 dB, which passes the 59 bar. A's 57.8 and B's 59.5 are not release numbers, since
    neither variant was re-aimed for the lane match.
  - **Patch (f) is filled:** f_rc3_release_docs.patch (2810ffec, then 87282601e709).
    - Lane 0's line now reads: the pair bound misses 67 in band by 0.4 dB on R1 and is accepted. Pair bound 67.2 /
      66.6; ruled 79.5 / 78.9, which clears 67 by 11.9 dB. Bump 3's test is cited.
    - Lane 1's line now quotes R1's measured 63.3 / 63.2 and ruled 72.5 / 72.5, not fr5n2 517's 63.1 and
      72.5 / 72.4.
    - The patch has no PLACEHOLDER left, and git apply --check passes on HEAD. MD5SUMS and INSTALL_COMMANDS line 12
      are updated.
- **RC3 is installed: R1 is in hardware/, the default is rc3, and mfg/release/ holds RC3's release candidate.
  Nothing is uploaded or ordered. (coordinator, 2026-12-18 09:21 by `date`)**
  - **The release copy:** release_hug.sh c00ffb3c4205 on R1 with DATE 2026-12-18, committed in e71f6a8 as
    build/rc3/a24s/rc11/release/n2s517r1_2026-12-18.
    - copper_same 15795/15795. KiCad DRC 0 on in/ (min_connection 0.0) and on out/ (0.127). plan_drc 0.
    - The hug is a pure move onto 140 x 235 at (25, 15). STAMPS OK on 2026-12-18.
    - hw/ is 20138fa784f4, and the netlist is 36122bde8320.
    - Its gate statuses equal the rehearsal's (the same 11 FAIL rows, each ruled, anchor from the hug). The board
      differs from the rehearsal's only in its date and regenerated UUIDs; the coordinator diffed them.
  - **INSTALL_COMMANDS.txt, step by step:**
    - **Step 0:** MD5SUMS OK. RC2.1's tag is 3e680e4, and hardware/ and mfg/release/ were the tag's (53232b995404).
    - **Step 2:** applied b, c, d and f (f 87282601); i, g, h and h2 were already in. The sheet date is set to
      2026-12-18. rev.py prints rc3, and rc21 when DRONECHIRP_REV=rc21. No PLACEHOLDER is left.
    - **Step 3:** R1's hw/ board, .kicad_pro, .kicad_dru and netlist copied in; frozen_hw_rc3_11's six sheets,
      erc.json and lib/ (5 footprints and 2 models added).
    - **Step 4, hardware/:**
      - pcb_check: DRC 0 items (0 violations, 0 unconnected, 0 parity).
      - doc_check: 40 claims, 68 matches, 0 stale.
      - pin_audit: PASS, 525 power rows, 38 + 42 pair rows, 0 FAIL.
      - make -C firmware check-gen: exit 0.
    - **Step 5:** parity PASS.
    - **Step 6:** gate_proofs re-proved label_check, launch_check, pair_skew, pin_audit and doc_check on 20138fa7.
      0 of 8 gates are without a valid proof.
    - **Step 7, make_release:** exit 0 at the third run. All 7 gate lines pass, with 170 BOM lines and 17 parts
      excluded. The release notes carry R1's lane lines.
    - **Two tool faults stopped the first two make_release runs. Each is fixed and committed:**
      - The generic User-Agent's "(Python-urllib)" token gets 403 from easyeda.com. A one-request test showed the
        plain "kicad-release-tooling/1.0" gets 200. It is now used in footprint_check, fetch_datasheets,
        filters_lb and jlc_api, in both repos (f58d9c2 / ca70ba9).
      - C458219 (Q501-Q504) has a symbol entry with svg false. footprint_check and preview_check now skip it.
        The offline identity test over the 197 cached codes: 196 identical, and C458219 goes from 4 exceptions to
        its SOT-223-3 land (0750bbe / a7b11fa).
    - **FOOTPRINT_CHECK:** "every ordered part fits the footprint it is going on". Worth a look: land x11, names
      x7, nofp x11, pads x1, shape x2. RC2.1 had land x8, names x7, nofp x12, pads x1, shape x2.
      - The 3 new land items are C2869734 (SC-70-6, 0.262 mm) and C55266 (SOT-23-6, 0.213 mm). All pads match by
        name, so pin 1 agrees; the offset is along the lead. JLC's placement preview decides them, as it does every
        flag.
      - C458219 is one of the 2 shape items: the CPL is not moved and the preview decides.
    - **cost_estimate:** $2,033-2,178 for 5 boards with 2 assembled; $3,649-3,794 for five assembled;
      $11,300-11,598 for twenty. jlcpcb.com accepted the plain User-Agent, and no code is unpriced.
      - Five lines are short at JLCPCB on the day. They are TO_FETCH S1e, re-checked near the order.
      - C3174373 (MMCX) read 401 in stock.
      - The cost lines in README.md:62, DETAILS.md:135 and PLAN.md:401 now carry these figures and rc3_11.
        doc_check: 0 stale.
- **The ECP5 resumes: rp18 is generated in scratch and is exactly 19.c's corrections (coordinator, 2026-12-18 09:36 by `date`).**
  - **Why now:** the ECP5 was paused until the pod's RC3 was upload-ready (its docs/HANDOFF.md). RC3 is installed,
    and only the owner's order decision remains.
  - **E1** (agent 24, build/rc3/a24s/e1; the ECP5 repo untouched at a7b11fa, netlist still 282cd7d1):
    - rp18 has netlist md5 0da37bf3. Against rp17: 1,411 parts, 1,118 nets, 4,611 pins, 0 parts added or removed,
      and 0 pin-net changes. The one difference is J101's value, +4 -> +6 dBm.
    - Of the 12 sheets, 11 are byte-identical. signal's 3 lines change: J101's value, the REF IN note, and LOOP_NOTE,
      which now carries the ECP5's own 5.0 GHz loop: 102 kHz, 60 deg, 151 fs at 125 MHz.
    - The .lpf's ref_mon_p goes 10 -> 125 MHz. gen/lpf.py already said 125 (e0ddd30); only the committed .lpf was
      stale. The coordinator checked both.
    - **Reproduction check:** e939ace's four gen files reproduce rp17's sub-sheets byte for byte.
    - **Checks, rp18 against rp17's counts in the same tree:**
      - ERC 0 on 12 sheets;
      - pin_audit PASS, 858/77/53 rows;
      - net_check 273 of 273 paths, 0 problems;
      - doc_check 67 claims, 0 stale.
  - **Correction:** the pod's HANDOFF section 4 called the REF_MON change a filter retune. There is no parts change:
    it is the .lpf constraint. Section 4 is corrected.
  - **The resume order is adopted** (HANDOFF section 4): the 1.2 ohm heater strings first (24 value changes if adopted,
    frozen once as rp18), then kicad_pieces, the tidy fixes, the negotiate trial, the route, necks, and silk.
  - **Disk:** md0 is at 97% (139 GB free, shared). The pod's build/ is 58 GB: finish/ 14 GB in 102 trees, runs/
    17 GB in 522. Superseded trees are pruned to their boards and logs from a reviewed keep-list (ticket H1).
- **H1, the disk prune: the list is reviewed and the deletion waits for the owner (coordinator, 2026-12-18 09:47 by `date`).**
  - md0 is at 97% (139 GB free) and is shared with other projects. Agent 24's dry run is in build/rc3/a24s/h1/. It
    covers 578 trees, 31.53 GB.
    - 152 trees are kept whole: the release line (R1, R2, ticket 9, 517, 518, s511, s513, s514 and their runs), every
      tree named as a path in agent 23's s6 scripts, and every tree changed in the last 48 h.
    - 426 trees are pruned to their record: the final board, gates and logs.
    - That frees 11.29 GB in 10,365 paths. No symlink points into a dropped path from outside it.
  - **The coordinator's validator** (build/rc3/a24s/h1/h1_delete.py) passes all 10,365 rows:
    - each is inside a finish/ or runs/ tree and below its root;
    - no parent folder is a symlink, which matters because 742 rows are links into main's docs, firmware and mfg
      folders, removed as links;
    - none is git-tracked, and none is in a keep-whole tree;
    - each row's type matches.
  - The deletion (`h1_delete.py prune_list.txt --do`) is held for the owner's OK.
- **The ECP5 keeps its 1.5 ohm heater strings, and rp18 stays E1's 0da37bf3 (coordinator, 2026-12-18 09:57 by `date`).**
  - **E2** (agent 24, build/rc3/a24s/e2; frozen placement hardware/placement.json, T2's environment). Its controls
    reproduce T2's gate and S6's headroom rows exactly.
  - **1.5 ohm against 1.2 ohm:**

    | Row | 1.5 ohm | 1.2 ohm | Bar |
    |---|---|---|---|
    | P2f | 3.47 ps | 3.55 ps | 4.6, gated |
    | Ls | 0.0146 dB | 0.0152 dB | 0.030, gated |
    | P1 | 6.39 ps | 7.06 ps (101 %) | 7.0 budget, reported |
    | P2 | 7.02 ps | 7.43 ps | 6.8 budget, reported |
    | P4 | 1.22 ps | 1.28 ps | 1.5 |
    | Tj fault margin | 25.7 C | 14.0 C | |
    | Cold end at the low corner | 58.4 C (3.4 C over the +55 C rule) | 64.5 C | |

    - The coordinator checked P1 and P2 in E2's logs.
    - Above about 2.67 W a group, the 9 W total cap binds.
    - Power budget: no change.
  - **Ruling:** 1.5 ohm meets the rule with margin. 1.2 ohm takes P1 past its budget and nearly halves the fault
    margin, for cold-end margin the rule doesn't need. So there is no netlist change, and rp18 is frozen as E1
    generated it.
  - **Known, unchanged:** P2 is over its 6.8 ps budget with either string. It stays a reported row until the
    LMX2572's and NB7V52M's tempcos are measured (the ECP5's THERMAL.md).
  - **The ECP5's heater gains are stale on its frozen placement:** loop 2's sensor is 11.1 mm from its heater (3.2 mm
    on pl_tap4). The re-derived 1.5 ohm gains are Kp 877.6 / 420.7 / 646.9 / 673.1 mW/C. Its layout file also lacks
    the solve environment, as the pod's did before (i). Next ticket, E3: freeze rp18 in the ECP5 repo, and a gains
    patch modelled on (i).
- **The ECP5: rp18 is frozen and its heater gains are re-derived on the frozen placement. The ECP5's 4d3cd1d,
  installed by the coordinator. (coordinator, 2026-12-18 10:42 by `date`)**
  - **E3 (a)**, d72a03028796: build/frozen_hw_rp18, netlist 4eb4cbd7, dated 2026-12-18.
    - netlist_same against E1's 0da37bf3 is identical apart from the dates.
    - The .lpf's REF_MON is at 125 MHz.
    - The docs and two scripts name rp18 as the frozen netlist. rails_gate's auto-detect would otherwise pick rp16.
  - **E3 (b)**, 6faa77928317: the frozen-placement layout files are tracked with their solve environment, and
    heater_design applies that environment or stops. Both headers are regenerated.
    - A fresh copy's check-gen exits 0 with the patch; without it, it exits 2.
  - **The coordinator's checks on the patched ECP5 tree:**
    - doc_check: 67 claims, 0 stale;
    - parity PASS;
    - make -C firmware check-gen: exit 0;
    - make test: 15,806 + 13,445 checks, 0 failures.
  - **Ruling on test_heater's t_ready_to_map:** it is not a loosened bound.
    - Both branches still assert. If every loop regulates and none is at its floor or limit, the test requires
      "ready"; otherwise it requires the at-limit flag and no "ready". That is config.h:341's documented behaviour.
    - The change is the board's own behaviour: on the frozen placement's hot day at the fixed 65 C set point, loops 1
      and 2 need 42 and 28 mW, under the 50 mW floor. So "ready to map" does not come at that set point.
    - The flown rule (air + 55 C) is not affected. This is recorded as a known ECP5 limit.
  - **Also known:**
    - Prop wash can no longer hold a further 10 C drop: the 9 W cap binds.
    - Loop 2's sensor is 11.1 mm from its heater, so Kp is 420.7.
    - The hot-day overshoot is +0.42 C (0.16 C on pl_tap4).
  - **The gateware build doesn't read the board .lpf.** LiteX's soc.py has set 125 MHz since e939ace. The only
    bitstream on disk (12-01) was built at 10 MHz, so lpf_compare's new clock check fails until the gateware is
    rebuilt. That rebuild is added to the ECP5's list.
  - **Next for the ECP5** (HANDOFF section 4): kicad_pieces, then the tidy fixes, then the negotiate trial.
- **H1 is done: the owner allowed the deletion, and 10,365 paths in 354 trees are pruned (coordinator, 2026-12-18 10:52 by
  `date`).**
  - h1_delete.py validated every row (0 refused) and then deleted it. md0 went from 140 GB free (97 %) to 150 GB (96 %).
  - Main's datasheets/, docs/, firmware/, mech/ and mfg/ are unchanged by git status.
  - R1's and R2's 16_fields boards are intact: 70758afa0a0c and 8b5530188959.

## 2026-12-18 12:06 - E4 and E5 installed in the ECP5 (2132b07), and its tidy fixes on by default (f80f09c)

Agent 24 ported the pod's KiCad count and tidy fixes to the ECP5 as two gated patches (e4 3759b3fd, e5 875486e6,
build/rc3/a24s/e45/patches). I reviewed both and re-ran the identity myself before installing them:
- **Fresh copy:** a git archive of the ECP5's 4d3cd1d (gen, tools) with both patches applied.
- **Flags off:** tidy on la12q_v6h's finished board gives 25218aa5, today's tidy's board, byte for byte.
- **Flags on:** sv30tw (the router's sv30 snapshot plus 24 seeded twin vias) gives 481c565c, agent 24's board.
- **Other checks:** parity PASS, the ECP5's doc_check 67 claims 0 stale, py_compile clean.

**E4, tools/route_kicad_pieces.py.**
- **What it counts:** KiCad's own count of nets in pieces, taken from kicad-cli's DRC with the run's rules.
- **Cross-check:** it also reads KiCad's ratsnest, which has no item limit.
- **What it found:** KiCad's DRC lists at most 499 unconnected items.
  - On a board with more, the DRC's list undercounts, and the tool counts each net from KiCad's connectivity.
  - The pod's tools/rc3/kicad_pieces.py has the same blind spot. R1 and R2 have 0 unconnected items, so no RC3
    figure is affected. The fix is on HANDOFF's next-revision list.
- **On la12q_v6h:**
  - 1,118 nets, 420 in pieces, 765 links by net (the ratsnest 770).
  - The router agrees exactly on 410 of them. Every difference is the fill or the refill's tidy.
- **hardware/'s board is not rp17:** the ECP5's hardware/DroneChirp-ECP5.kicad_pcb is the 6-layer board of
  2026-11-26 (campaign c3 seed 1, 1,322 parts, 1,063 nets). Only hardware/'s netlist, sheets and project are rp17.
  HANDOFF section 4 said "8 layers, netlist rp17" and is corrected.

**E5, the tidy fixes.**
- **The three flags:**
  - DRONECHIRP_TIDY_DEDUP: an exact twin via keeps one; a merge removes the merged via by its id.
  - DRONECHIRP_TIDY_JOIN: a join goes to the pad's edge, is at most 0.45 mm, and keeps 0.15 mm from other nets.
  - DRONECHIRP_TIDY_GUARD: a removal that splits a net is put back.
- **The gate:** tools/route_drc_gate.py checks shorts, crossings, clearance and hole clearance at error severity,
  gated at 0. tools/route_gates.sh runs it on pcb_check's drc.json.
- **Results, today's tidy against the flags:**
  - On the router's sv30 snapshot, today's tidy adds 40 shorts, crossings and clearance items. The flags add 0,
    and 0 on sv30tw and la12q_v6h too.
  - Today's tidy keeps 0 of 24 twin vias; the flags keep 24 of 24.
  - On la12q_v6h no net is worse.
  - On sv30, which has no GND planes, GND has 28 more links: the long joins the flag refuses, the same joins that
    made the 40 items.
- **Ruling: all three flags default to on in the ECP5** (e5b, ba767913; DRONECHIRP_TIDY_X=0 turns one off).
  - The 28 GND links are on a board without planes. On the finished board the planes and stitching close GND.
    A short across a signal is a dead board.
  - Check of e5b on the same fresh copy: no flag set on sv30tw gives 481c565c, the flags-on board; all three at 0
    on la12q_v6h gives 25218aa5, today's board.
- **Not ported:** gen/drcfix.py's `_in_own_pad`, because the ECP5 has no drcfix step.
- **What is left on the inputs:** the router's own items remain, 4 clearance items on sv30 and 6 on la12q_v6h.
  The finished board must still reach 0.

The ECP5's resume order moves to step 4, negotiate's walled-set trial on REF_MON_P/N, OUT3_N and DLY_OUT.

## 2026-12-18 12:47 - S1 reviewed: drop-ins for three short RC3 lines prepared, installed at the order

Pod agent 23's S1 (build/rc3/a24s/s1/S1_REPORT.md, c94d2b6b14e5) looked for in-stock substitutes for the five RC3
lines JLCPCB was short on this morning.

**Line by line:**
- **Line 1, the 50 mΩ shunt:** C5141277 RALEC LRE0805-2CR050F5, 0.5 W, 1 %, 50 ppm/C.
  - The worst case on the board is 0.2 W, at R498.
  - The line has five refs, not four: R901 is the fifth. cost_estimate prints only the first four, and TO_FETCH S1e
    is corrected.
- **Line 2, U501:** C2866123 TLV9064QPWRQ1, the AEC-Q100 grade of the same part, package and pins.
- **Line 5, U901:** C2861774 LP5907QMFX-2.8Q1, the AEC-Q100 grade, with the same datasheet table and package.
- **Line 3, the 4.6 pF, and line 4, the LFCG-1800+:** no drop-in. C1855288 (4.6 pF ±0.1 pF) and C4989808
  (LFCG-1700+, about 2.2 dB less rejection at 2.5-3.7 GHz) each need the Monte Carlo rerun against the row masks
  first. Otherwise the current part is pre-ordered or consigned.

**The patch** is codes only: s1_abc_ralec.patch, 363321c3, in gen/parts.py and gen/pintables.py. I read it.
- In a scratch tree its identity test leaves 0 of 15,795 copper items changed.
- The netlist and board fields change in 14 places, all LCSC or MPN.
- 3 BOM lines change, in the LCSC column only.
- U901's upload rotation goes 270 -> 180, from the new code's own JLC drawing; preview_check finds 0 wrong.
- The lines short fall from 5 to 2, and the total falls from $2,033-2,178 to $2,005-2,150.

**Ruling: the patch is held, not installed now.** It goes in once, at the order, after a fresh stock read and
with lines 3 and 4 settled.
- **Why:** it changes hardware/'s fields and so R1's md5, which means re-proving every gate. Stock moves daily,
  and nothing is being ordered yet.
- **At install:**
  - gen/parts.py's "0.05 SNS" description changes from 0.75 W to 0.5 W;
  - docs/CLAUDE_PCB_AUDIT.md:479 ("rated 750 mW") is updated;
  - the new parts' datasheets go into datasheets/.
- **Lines 3 and 4:** their Monte Carlo reruns run now, since they are cheap (about 1.2 core-h in all), so the
  order meets no open question.

**U901's headroom is reviewed and accepted** (from S1's line 5 notes).
- **Margin:** the input's minimum, about 2.97 V, less the output's +2 % top leaves 120-140 mV. The dropout at its
  ~40 mA is ~40 mV, scaled from the 250 mV maximum at 250 mA.
- **The ±2 % spec:** the LP5907's ±2 % is specified from VIN 3.8 V. Below that it still regulates above
  dropout; only the accuracy is unguaranteed. That was already true of the fitted part and is unchanged.
- **What's missing:** no repo check covers U901's dropout. It goes on the next-revision list.

**Also found (next-revision list):**
- gen/parts.py:163 and sch_bands.py:11 call row D's chain D-6; it is D-7.
- gen/parts.py:95 says U501 runs three heater loops; it runs four.
These are text in part descriptions and docstrings, so they stay out of a codes-only patch.

**tools/jlc_api.py rewrites its whole cache (218 MB) on every query.** A full --refresh would write about 37 GB
to md0, which is 96 % full. Agent 23 stopped its own refresh after 49 queries. The fix is a gated patch, shared
with the ECP5.

## 2026-12-18 13:07 - S2: lines 3 and 4 pass by simulation; jlc_api writes its cache every 20 answers

Pod agent 23's S2 (build/rc3/a24s/s2/S2_REPORT.md, a19cb5a85113) ran the Monte Carlo reruns on R1 (20138fa784f4)
that S1 named. Controls came first:
- tx_path_12g on s514 reproduced the 12-16 record exactly.
- as_laid_rows reproduced rows B-D of the 11-26 23:04 record exactly.
- R1's row C at 0.5-500 MHz is 48.71 dB today. S1's "8.65 dB" came from an 11-26 06:50 record that predates git
  history and does not reproduce on today's code (48.70 against 48.65). No document cites it.

**Line 3, C1855288 (4.6 pF ±0.1 pF) at C2305 and C3305: PASS.**
- Run: as_laid_rows --mc 300 with C5's tolerance at 0.1/4.6, the same draws as the control.
- Worst of 300 boards, channel A / B:
  - row C at 0.5-500 MHz: 48.71 -> 48.66;
  - at 2.5-3.7 GHz: 42.89 / 43.17 -> 42.89 / 43.18 (bar 40);
  - GNSS: 21.45 -> 21.45, against the "no worse than 21.3" bar.
- At install, as_laid_rows' C5 tolerance becomes 0.1 pF, so the sim models the fitted part. The tolerance
  option is as_laid_rows_tol.diff, 5c1392ab.

**Line 4, C4989808 LFCG-1700+ at FL2304, FL2403, FL3304 and FL3403: PASS, with a thin margin.**
- Row C at 2.5-3.7 GHz: 42.89 / 43.17 -> 41.48 / 41.77 (bar 40, margin 1.48 dB).
- Row D's masks all pass.
- S2-1 (tx_path_12g --mc 300): row C's worst 65.8 -> 63.8, against a bar of 40.
- Row D's GNSS (13.8, already short of its 25 goal) loses 0.15 dB.
- S2-2's known D-7 exception at 5-8 GHz goes from 27.8-29.1 to 26.5-28.0, against a 30 goal; S2-1 there stays
  ≥ 87.8.
- The sims choose an LTCC filter's model by the footprint's Value. So the swap is a value change on those four
  parts, not a code change. The repo's sim/integrated_filters already holds the LFCG-1700+ files; the ones
  downloaded today are byte-identical.

**Ruling for the order:**
- Lines 1, 2, 3 and 5 take their substitutes whenever their own parts are short.
- Line 4 keeps the LFCG-1800+ if JLCPCB has 8 or more. Otherwise it takes the LFCG-1700+: it passes every bar,
  and consigning eight filters costs more time than 1.4 dB of the row-C margin is worth.
- Everything goes in as one install after a fresh stock read, then the release is re-made and every gate is
  re-proved. That brings the short lines to 0.

**tools/jlc_api.py installed** (patch e80e4285; 2db20e7f -> 6a2f15cc; shared, pushed to the ECP5).
- **What changed:** the cache is written every 20 new answers (JLC_CACHE_SAVE_EVERY) and at exit, still as a
  merge and atomic rename.
- **Identity, offline, 60 queries:** HEAD and the patch give identical answers and byte-identical caches. I checked
  the sha1s: 0a99ed8b9279 plain; 3716a2b9e958 with another process writing mid-run. Writes fall from 35 to 2.
- **Readers:** make_release's gate subprocesses, rules_check's bom rule among them, read the file before its
  in-process queries. Every later step shares the in-memory cache, so no reader sees a stale file.
- **Disk:** a full release refresh drops from ~36 GB of writes to ~2 GB.

S2's scratch trees and cache test copies (1.1 GB) were removed after their outputs were copied out (s2/out, md5s as
reported).

## 2026-12-18 13:50 - E6: the ECP5's step 4 has nothing to close; its first rp18 route; step 5 next

Pod agent 24's E6 (build/rc3/a24s/e6) was to trial negotiate's walled-set stage on REF_MON_P/N, OUT3_N and DLY_OUT.
- **The finding:** on rp18's frozen placement those nets are planned In2/In5 lanes (gen/lanes.json v11), whole
  before the router runs and after a full route. A stage run would have measured nothing, so none ran.
- **The cause:** the open items (the ECP5's HANDOFF_AUDIT 16-4 and 17-8) came from the la9/la10 placements, before
  the planned lanes. Both are now closed in the ECP5 (89b6300).
- **Spot-check:** I re-read four.txt and pieces.json. All six legs are whole, as are 16-4's other nets (G1_INJN,
  USB_CC2, R520-Pad2, OUT1_N, DLY_IN).

**The first rp18 route** (seed 4, step 4 of 19.9's settings; board 0c7fe457).
- **Count:** 1,118 nets, 109 in pieces, 165 links by KiCad's count, equal to the ratsnest. The router agrees on 108.
- **Negotiate:** 147 -> 114 in 11 rounds, and 89 of the 109 marked HARD.
- **route_drc_gate:** 6 clearance items, all in the planned copper. The route added 0.
- **Small sets walling each other** are listed in the ECP5's HANDOFF_ROUTING 19.c, for step 5's rework.

**route_campaign8.sh defaulted HW to build/frozen_hw_rp12.** A step-5 campaign started without HW would have routed
a seven-revision-old netlist. The default is now rp18 (ECP5 89b6300; e6_hw_default_rp18.patch ec2b8de8).

**Ruling: step 5 runs now.**
- **Run:** route_campaign8 on seeds 4, 5 and 6, with the recommended settings and tidy defaults; about 1.5 core-h
  a seed.
- **Gates:** each seed runs route_gates and route_kicad_pieces --router.
- **Then:** route_rework.sh on the best seed's leftovers, starting with the small sets. The pod's walled-set stage
  is ported only if the rework cannot close them.

## 2026-12-18 14:25 - E7: the neck tools forked for the ECP5 (a78c236); its min_connection rule held until measured on rp18

Pod agent 23's E7 (build/rc3/a24s/e7/E7_REPORT.md) forked tools/rc3/neck_gate.py, neck_lib.py and fix_necks.py v2e
as the ECP5's tools/route_neck_*.py (patch 022355cc).
- **What the fork adds:**
  - BGA_FANOUT items get a 0.1 mm limit;
  - the pair_skew walk uses ECP5_PAIRS (sim/pair_skew.py is shared, byte-identical);
  - a ratsnest guard, since KiCad's 499 cap makes the pod's u1 <= u0 measure nothing on la12q_v6h;
  - NARROW TRACK is reported rather than bridged.
- **Identity, which I re-ran myself:** on R1's release board, the pod's neck_gate (main tree) and the fork (a
  fresh ECP5 89b6300 + the patch) list the same 134 joins, line for line, and both PASS.
  - My first attempt applied the patch with git apply inside a subfolder of this repo. That silently skips every
    path outside the folder, so the "patched" run would have been unpatched.
  - Caught by the md5 check, redone in its own git root. The lesson is in CLAUDE_PCB.md (OpticsPCBs 6a396e4).

**la12q_v6h (rp17 trial):** 93 narrow joins, 6 load-bearing.
- **fix_necks:** 12 bridges. The gate goes FAIL -> PASS, and KiCad's connection_width items go 18 -> 6 under the
  drafted rules.
- **No collateral:** 0 new DRC copper items, no net worse (420 / 765, ratsnest 770), pair_skew's 19 measured
  rows unchanged. The lane-match row is unmeasured, because the TX clocks are unrouted on that board; it is
  reported as unmeasured.
- **The 6 left:** 4 GND pour pinches, SDRAM_DQ1's 0.1 mm escape past BGA_FANOUT, and one 0.079 mm spot that
  KiCad reports and the library cannot find.

**hardware/'s c3s1:** 130 narrow joins, 2 load-bearing. fix_necks was not run there.

**Ruling on min_connection 0.127 for the ECP5:**
- **The patch is right as drafted** (e7_project_min_connection.patch, 6804e76c): 0.127 board-wide, plus the rule
  "BGA fanout escapes" at 0.1 mm for non-zone items in BGA_FANOUT, so that pours keep 0.127. Alone, 0.127 flags
  the legal 0.1 mm escapes, 144 of la12q_v6h's 162 items.
  - Folding the exception into "BGA fanout" was the wrong way: it covered the GND pours too, and hid a
    0.1121 mm pinch.
- **It is held:** it changes what pcb_check reports on every routed board, and its --placement gate on a planned
  board is not yet measured.
- **Next:** agent 23 measures it on E6's planned rp18 board and its seed-4 route. It is installed before step 6
  if the planned board's gate holds.

**For both repos' next revision:** neck_lib reports a pad lying wholly in its own pour as a "fill ONLY JOIN
0.002 mm" info row. This is the B8666 FL2301-3/FL3301-3 GND pads on both boards. Fix it in both copies together.

## 2026-12-18 15:41 - E7b: the ECP5's min_connection 0.127 installed with a BGA_EXITS band (ECP5 b1251b3)

Pod agent 23's E7b (build/rc3/a24s/e7b/E7b_REPORT.md, 6eb542fb37b6) measured the held rule on rp18's planned board
(e6_plan) and its first route (e6_base_s4).
- **The held version** (an exception over BGA_FANOUT only) added 19 connection_width items to the plan and 99 to
  the route. 77 of the route's 99 are the 0.1 mm exit lines that routes.exit_stacks lays up to 4 mm past the body,
  beyond BGA_FANOUT.
- **v2** (dbd7f370) adds a rule area, BGA_EXITS (BGA_FANOUT grown 5 mm), that only the connection_width rule reads.
  - pcb_check, own rules -> v2: plan 25 -> 43 items (18 connection_width); route 200 -> 222 (22).
  - BGA_FANOUT itself is not grown, because that would relax clearance to 0.1 mm where exit_stacks keeps 0.15.
- **Readers checked:**
  - tune.py takes only no-track areas;
  - tidy, routing and route_kicad_pieces skip rule areas;
  - rules_check matches "BGA_FANOUT" by name, or no-fill areas;
  - route_fix_necks would add its own BGA_FANOUT escape rule beside v2's, which is harmless because the band
    covers it.
- **Identity (my own builds, e7b/idt):** two gen/board.py --planned builds, seed 4, E6's settings, from a78c236
  with and without v2. As multisets of top-level items modulo UUIDs, they differ by the two BGA_EXITS zones alone
  (14,080 -> 14,082 items), and the control equals E6's e6_plan item for item.
  - The build's write order varies between identical runs: a line diff shows ~2,500 moved GND segment lines.
    Board identity is therefore checked as item sets (idt/cmp_items.py).
- **Installed:** ECP5 b1251b3. hardware/'s own .kicad_pro and .kicad_dru keep 0.0 until rp18 is installed there.

**rp18's planned board already failed pcb_check --placement on 25 items before the rule.** They are listed in the
ECP5's HANDOFF_ROUTING 19.c.
- Agent 24's E8 has the 6 clearance items.
- Agent 23's E9 traces the other 19 to their gen/ sources, with the planned rails' 13 narrow joins on 8 spots and a
  0.079 mm GND sliver at (79.0, 90.7). That sliver is the mouth of a 0.06 mm gap between a track bend and the
  pour; it is a copper fix.

## 2026-12-18 18:13 - E8: the ECP5's rp18 route on seeds 4-6; seed 4 picked; no rework step kept; the rework import fixed behind a flag (ECP5 db69cb1)

Pod agent 24's E8 (STATE.md "E8"; records in build/rc3/a24s/e8/m, logs/, patches/) ran route_campaign8 on
build/frozen_hw_rp18 with RAILS_PLANNED=1 and in4_plan_v6.
- **Seeds** (KiCad links, equal to the ratsnest; the plan e6_plan has 418 nets / 761 links):
  - s4: 109 nets in pieces / 165 links (207151c2; the same copper as E6's seed 4, so the route is deterministic);
  - s5: 113 / 167;
  - s6: 112 / 170.
- **Accepted: seed 4,** by the rule agent 24 stated at 13:55 before any result: fewest links, then fewest signal
  nets, then fewest drc_gate items, then the lower seed. Every seed has the same 6 planned drc_gate items, 0 new.
- **Rework: all four steps rejected** under the keep rule (no net may end worse):
  - r1: 121 / 180;
  - r2s: 119 / 181;
  - r1t: 108 / 162, but 11 nets worse and 1 new hole_clearance;
  - r2t: 107 / 165, with 9 nets worse.

  The walled sets swap which net is open rather than closing. **Ruled:** the next lever for the ECP5's route is a
  port of the pod's walled-set stage, gated and off by default. It follows E9's install and a fresh campaign on the
  E9 planned board.
- **Installed: the rework import fix** (agent 24's 67e35539, which I revised to ec9b2bb2 so that it fails loudly
  if gen/lanes.json can't be read; ECP5 db69cb1).
  - The ECP5 port sets plan_end just before autoroute, so every planned item the source board had pruned or
    widened came back (r1: 104 nets lost items).
  - With DRONECHIRP_REWORK_SRC_COPPER=1 such items are taken out unless the net is ripped, GND or a planned lane's.
  - At 0 (the default) the test reduces to the old one, so the code is unchanged; I checked this by reading it,
    not by a rebuild.
- **Superseded:** agent 24's e8_gnd_spot_clear.patch (31448232) is kept as a record only. E9's p5 fixes the same 6
  clearance items at their source (the gnd_pass stub leaving a pad by a corner cell).
- **Open, to step 6:** +3V3_RF at U1405.14. The fan-out leaves a line but no via, and the rail plan's tap is
  walled in. It needs a fan-out via or a plan change.

## 2026-12-18 19:11 - E9: the rp18 planned board's placement gate 43 -> 8, fixed at source (ECP5 30143d8)

Pod agent 23's E9 (build/rc3/a24s/e9/E9_REPORT.md, cf6fa15e9337) traced the rp18 planned board's placement-gate
items to their gen/ sources. The board had 43 items under v2: 18 connection_width, 11 parity, 6 clearance, 5
items_not_allowed, 2 copper_edge_clearance and 1 isolated_copper.
- **Seven patches** (e9/patches_b, against b1251b3). For each item, the patch named fixes the item's cause:
  - p1 (27ba7155): the 11 parity items. gen/board.py copies Production with LCSC and MPN, so the DNP MMCX jacks
    carry it.
  - p2b (a2462ef1): the 5 keepout items. No via centre within 1.85 mm of a fiducial, no centre line within 1.7 mm on
    its layers, and fatten may not widen into the 1.5 mm circle. p2 (2c8f95d7) is superseded: it left a +3V3_ETH line
    0.04 mm inside a circle. p2a (aceca816) is rejected: it raised the gate to 46.
  - p3 (c4155837): the 2 edge items. R405 moves from x 45 to 46; e86db5b had moved SMA_BRIDGES and left R405 on the
    bridge's edge.
  - p4 (adc907c0): the isolated item. After the router, drop_orphan_pours takes off a non-GND pour that no via, pad
    or same-layer track of its net reaches. On rp18 that is only +3V3_RF In4.Cu 3.
  - p5 (aa0274cb): the 0.079 mm GND sliver, a +3V3 0.029 neck and all 6 of E8's clearance items. They share one
    cause: a gnd_pass stub left its pad by a corner cell toward the next pin. Its path is on one layer by
    construction (railplan.py:819), so the cell-only filter is safe.
  - p6 (ac221c47): +2V5_SMP x6 and VIN_CD. _grow grows a via only where its new land is apart from, or solidly
    merged with, the net's other copper on every layer.
  - p7 (aff40128, on p6): the +3V3 0.079 neck at R1534/R1535. Router.fatten applies the same rule to a widened line.
    Against p6 it changes 33 items: 24 short lines one width step narrower (mostly 0.6 -> 0.4 mm, 0.1-1.1 mm long),
    1 via and 8 fills.
- **Agent 23's builds** (gen/board.py --planned, seed 4, E6's settings; gate = pcb_check --placement with
  frozen_hw_rp18's schematics):
  - Single patches: p1 32, p3 41, p4 42, p5 37, p6 36, p7 34.
  - p2, p2b and p5 alone add +3V3 via pairs that _grow made tangent (p6 prevents them), and p5 alone adds an In4
    tangent that p7 handles. **The patches install together.**
  - **all_c (p1 p2b p3-p7): 8 items**, all connection_width and none new against the control. Every other type is 0.
- **My identity check** (e9c/run.sh): ECP5 db69cb1 plus the seven patches, one --planned build with the same settings.
  Its board (a0b7a6d7) equals agent 23's all_c (7ca22a74, built on b1251b3) item for item: 14,073 each, 0 on either
  side only. My pcb_check --placement under guard.py gives 8 items, all connection_width, 0 parity, 0 guard refusals.
  The patched files' md5s in the ECP5 equal my tree's (board.py 1f28fed7, routes.py 16db590d, routing.py 897f0ccf,
  railplan.py a27a7a68, placement.json cd63a206).
- **Installed:** ECP5 30143d8 (p1 p2b p3 p4 p5 p6 p7).
- **Left, with the step that owns each:**
  - step 6 / route_fix_necks: the 4 GND pour necks, the four same-net grazes (+2V5_CML 0.0876 at C298.1, +3V3 0.0473
    at C1088.1, +3V3_RF 0.1119, GND 0.1018 at revb_copper's star at (70.5, 162.5)), and WDT_EN 0.1152, which is in the
    neck gate but not in KiCad's list;
  - E8 / step 6: the +3V3_RF open at U1405 (C1437.1 has no via).
- **Notes for whoever runs the next route:**
  - p2b and p5 move routed copper broadly on the planned board (424/452 and 403/453 items), so seed 4's E8 route
    (207151c2) is not the route of this code. A fresh campaign is needed.
  - DET_B_ADC loses one planned join (pad 2 at (65.00, 217.30)); the router routes it.
  - drop_orphan_pours doesn't follow joins from zone to zone. On rp18's plan, the two pairs of same-net In4 zones
    whose boxes touch (+2V5_SMP; +3V3_RF 1/4) each have their own copper and are kept. Read the build log's
    "POURS DROPPED" line after each build.

## 2026-12-18 21:16 - E11: a fresh rp18 campaign on ECP5 30143d8; seed 4 picked (106 nets / 162 links, route_drc_gate 0); U1405 to a placement fix

Pod agent 23's E11 (build/rc3/a24s/e11/E11_REPORT.md, 63264264dba4) ran route_campaign8 on seeds 4-6 with E8's
settings, on E9's code.
- **Seeds:**
  - s4 (3241e40d): 106 nets / 162 links.
  - s5 (35351a2b): 107 / 166.
  - s6 (f5b41e3e): 112 / 169.
  - For comparison, E8's s4 on db69cb1 was 109 / 165.
- **Gates:** route_drc_gate is 0 on every seed (E8: 6), and in2 is 71 (104). pair_skew FAIL rows rose from 6 to 8;
  that is noted and stays with step 6's lane/skew pass.
- **Accepted: s4,** by E8's rule (fewest links). No rework was run. E10's walled-set stage goes onto s4 once
  installed.
- **U1405.14:** agent 23 traced the open to U104's unused IN1_P escape (routes.py CLU_ESC). R121 sits on B, so the
  F run takes pin 14's only via spot, and its via makes the router ring DCLK_VINM round the chip.
  - **Rejected:** the gen/ draft u14b (ac080e95). It joined the pads, but the gate went 8 -> 9 and DCLK_VINM and
    DCLK_DECL opened.
  - **Ruled: a placement fix.** R121 goes B -> F beside U104 pin 3, as pl_tap15 did for R122 (IN1_N). This keeps
    rp18's netlist. It is verified by a --planned build before install: the +3V3_RF pads joined, no gate item
    added, DCLK nets whole.
- **Still open on +3V3_RF:** U1404.14, U303.14, and U712.6/U812.6 (lost on every seed). Agent 23 looks at their
  causes with the R121 fix.

## 2026-12-18 21:26 - E10: the walled-set stage installed in the ECP5, off by default (ECP5 ad833b7); it doesn't close the swapped sets

Pod agent 24's E10 (STATE.md "E10"; build/rc3/a24s/e10) ported the pod's negotiate stage into the ECP5's rework.
- **Identity, flag off:**
  - a rework rerun on db69cb1 (i1t) equals the pristine control (p1t) item for item;
  - a --planned build on 30143d8 with the rebased patch equals my a0b7a6d7 item for item (14,073).
  v2 changes only walled_step, which neither of those runs reaches.
- **Trial** from E8's s4, under the keep rule agent 24 stated in advance. w1 (v1) and w2 (v2) on the three swapped
  sets both gave 108 / 161, with 5 nets worse. Both were rejected; the stop rule ended the trial after two steps.
  - The v1 -> v2 fix: v1 left out the three nets laid before autoroute. Agent 24 ran w2 on v2 before reporting; I
    have reviewed the 8-line change since.
- **Why the stage doesn't close them:** the swapped legs share pin escapes, at U412.4/C442.1, R1108.1 and U1403.8,
  and THERM_N is walled in by copper outside the set. **Ruled:** these go to placement fixes, like R121's (E12).
- **Installed:** the rebased v2 (8612a65b) as ECP5 ad833b7. The five files' md5s equal agent 24's r30 tree. It is cheap
  (about 7 minutes a step) and undoes itself exactly when it can't gain, so it can be turned on for rework steps.
- **Noted:** +3V3_ETH and HEAT3_SET get worse in every rework from s4. The import leaves out their old copper where
  it meets the new plan's.

## 2026-12-18 22:21 - E12: R121's move joins U1405.14 but the plan checks fail as written; new checks for the ECP5's local plan fixes

Pod agent 23's E12 (build/rc3/a24s/e12/E12_REPORT.md, b8efc544ff81).
- **R121 to F** needs two patches: r121_place (c9303b8e) and r121_gen (98e3a5c3). The second retires the old CLU_ESC
  IN1_P via escape for this placement and lays IN1_P on F into R121.1, as pl_tap15 did for IN1_N.
  - **The plan:** U1405.14 joins; IN1_P, DCLK_VINM (now straight on B, not a 30 mm ring) and DCLK_DECL are whole.
  - U1405.5/.7 and C1437.1 stay apart, walled by G1_VT's planned copper.
  - The ripple was 834/920, mostly +3V3 re-laid board-wide. The gate went 8 -> 9, the extra item a GND-bottom zone
    neck.
- **d1** (6c6d6e3c) turns R1428 180 degrees and notches RF-far. It joins U1404.14 and U303.14, with gate 8 (two zone
  necks replaced) and a ripple of 918/878.
- **U712.6/U812.6** have their planned chains in the plan and after negotiation, but the router takes them out
  later. This also happened at db69cb1. A print-only tracer (dac54659, which I read) names the function on the next
  route.
- **ep_ties** lays the GND ties of exposed-paddle chips on F even for B-side chips (9 ties under 6 chips). Agent 23
  reports what they join before any fix.

**Ruled: new checks for a local placement or gen fix to the ECP5's plan.** The rail pass re-lays +3V3 board-wide
after any local change. That makes my earlier "ripple no wider than p5" cap, a stop rule for chasing, unable to pass
for any such fix. It was not a test of the board.
- (a) Ripple is reported, not capped, inside and outside a 10 mm box round the moved parts.
- (b) Plan gate: no new non-zone item. A zone-fill neck is listed but not counted, because the routed board's fills
  replace the plan's. Step 6 must still bring the routed board to 0 connection_width.
- (c) Plan nets: the target pads are joined, and no net is newly in pieces.
- (d) A batch of fixes is accepted or rejected by a full 3-seed campaign, not by one seed. Single-seed counts are
  mostly noise on a board this sensitive.

Making the rail pass order-stable goes on the ECP5's list. It is not in this batch.

## 2026-12-19 08:17 - E13: placement fixes for the swapped sets (v7) pass the plan checks and join the batch; check (b) matches a re-laid neck by a shared copper item; the batch's pass rule, set before its campaign

Pod agent 24's E13 (build/rc3/a24s/e13/; the ECP5 untouched).
- **v7** (e13/patches/e13_placement.patch, 51b65bf1; hardware/placement.json only) moves three passives, all staying
  on B, and no IC:
  - R440 (AIN3 / DET_A) takes R442's old site, rot 270.
  - R442 (CML_SNS_A / GND) goes to (13.0, 63.6), rot 0, beside two GND vias and off the +3V3_RF trunk.
  - C1476 (U1403.12's 1 uF bulk) goes to (51.4, 105.45), rot 0. It sat on U504.2's via spot and walled U1403.8.
- **Companion** e13_in4_c1476.patch (e0a3a503, one data line of gen/in4_plan_v6.json) moves the In4 SMP-S polygon's
  C1476.1 anchor with the cap. Without it the plan refuses SMP-S, since an anchor may move at most 0.05 mm.
  - I checked that the new anchor (50.92, 105.45) is inside SMP-S's polygon.
  - C1476 is now 5.2 mm from U1403's centre (it was 4.0). It is the bulk cap, third behind C1418 and C1419 on F.
- **Plan checks** (p13h, board d22c68a0, against a0b7a6d7):
  - (a) The ripple is 291 / 325 items; inside the 10 mm box it is 98 / 96.
  - (c) PASS. 418 nets / 760 links in pieces, the same as the base. The 12 target nets are as planned, and none is newly
    in pieces.
  - (b) The counted items go 4 -> 3 and the zone necks 4 -> 3. The literal compare flags one item as new; see the ruling.
- **Seed 4 on v7 alone** (e13e, d907899b): 114 nets / 170 links, against E11 s4's 106 / 162. This is one seed, so it is
  reported, not judged (d).
  - AIN3 closes (1 -> 0).
  - DET_A, CML_SNS_A, PHY_RX_CTL, ETH_RXD2, R523-Pad1 and THERM_N stay whole.
  - ETH_RXD1 and SM_VT are 1 each. SM_VT is no longer pin-bound; routed copper walls it.
  - route_drc_gate is 0.
- **Rework step r13e** (both flags on): REJECT by the keep rule. It went 114 / 170 -> 108 / 160 and closed SM_VT, but
  opened Net-(R523-Pad1) (0 -> 1). The two share one escape room at U1403 / U504.
- **Dropped:** v3's C1333 move. With C1333 gone, the rail pass moves R1321.1's +3V3 hub into the freed corridor and
  walls ETH_RXD2 pin-bound.
- **Spot 2** (ETH_RXD1 / ETH_RXD2 at R1110.2 / R1111.2) is not a placement problem. The +3V3 B trunk from R1321 lies
  under their via spots. The fix is a gated gen/ rail-plan keep-out at page x 89.6-91.6, y 53.6-54.6 (E15, below).

**Ruled: (b) matches a re-laid neck by a shared copper item.**
- A counted variant item is the same as a counted base item that has gone if both are the same type and share at least
  one identical copper item (description, length and position).
- Here both name the GND B track at (69.50, 162.45), length 1.3448 mm:
  - the base's neck pairs it with the track at (70.50, 162.45);
  - the variant's pairs it with a track at (69.50, 163.45), which the board-wide rail pass re-laid 28 mm from any
    moved part.
- E12's pG had the same item; d1 and ept did not.
- This asks what (b) asks (did the fix add a defect?), not something looser. A neck that shares no copper item with
  one that has gone still counts as new. Step 6 must still take the routed board to 0 connection_width.
- Under this rule v7 passes (a)-(c). **Accepted into the batch.**
- I checked that both patches apply to e12/camp's files: placement.json cleanly; in4_plan_v6.json at a 16-line offset,
  onto SMP-S's C1476 anchor. Result md5s: placement.json ce6ec995, in4_plan_v6.json 46035038. (Corrected 08:18:
  I first gave 2fbbdd11 / 23dcb80c, which are camp's files before the patch, read after `git apply --check`.
  Agent 23 caught it before applying anything.)

**Ruled: the batch's pass rule, set before its campaign.**
- The batch is e12/camp (30143d8 + r121_place + r121_gen + d1 + ep_ties_side + trace_u712), plus v7 and its companion.
- It routes seeds 4-6 with E11's settings and is judged against E11 on 30143d8:
  - links 162 / 166 / 169;
  - nets 106 / 107 / 112;
  - route_drc_gate 0 on every seed.
- To pass, all three must hold:
  1. route_drc_gate is 0 on every seed.
  2. Each target is joined on at least 2 of the 3 seeds. The targets are U1405.14, U1404.14 and U303.14 on +3V3_RF, and
     Net-(U412-AIN3). This is the batch's gain.
  3. The median over the seeds is at most 166 KiCad links in pieces and at most 107 nets (E11's medians). This guards
     against harm. It does not measure gain.
- If (2) holds but (3) fails, route E11's code and the batch on seeds 7-9 (6 routes) with no change between them before
  ruling.
- If (2) fails, the fix that did not hold comes out and the rest is run again.
- Also reported per seed, not judged:
  - SM_VT, DET_A, CML_SNS_A, ETH_RXD1, ETH_RXD2, PHY_RX_CTL, Net-(R523-Pad1) and THERM_N;
  - R1430.2, C732.2, R121.2 and C132.1;
  - REF_MON's lane;
  - the lane gate and pair_skew rows against E11;
  - the U712.6 / U812.6 trace.

**E15 (agent 24, plan builds only until the batch is judged):** a gated gen/ patch that keeps the rail plan's +3V3
trunk off the strip under R1110.2 / R1111.2. It is drafted against ad833b7, so it stays independent of the batch, and
checked by (a)-(c) against a0b7a6d7.

## 2026-12-19 10:08 - E15: the spot-2 +3V3 keep-out (draft b) passes the plan checks; seed check now, on top of the batch, with its rule set first

Pod agent 24's E15 (build/rc3/a24s/e15/, STATE.md's E15 section; plan builds only, the ECP5 untouched).
- **Cause.** The trunk over R1110.2 / R1111.2 isn't laid by the rail pass. It is +3V3's first power hop
  (routes.power_hops, R1321.1 -> U1419: 1.74 A, 1.5 mm, F/B). It runs before every fan-out and before
  crowded_pad_vias, so it takes the via spots below the RGMII receive row before those pads get them.
- **Mechanism.** in4_plan_v6.json gets a "keepouts" table: name, nets, box, anchors, why. A keep-out whose anchor has
  moved is refused loudly, as a polygon is.
  - railplan.hold() lays the box as an obstacle on every layer only while a hop of a named net is laid. It is also a
    rectangle in routes.local_copper for the widening's exact test.
  - It is lifted after each hop. Nothing else sees it, and no ordering or cost changes.
  - I read the patch: 234 lines, gen/railplan.py, gen/routes.py (+5) and the json.
- **Draft a** (0881a0ce) held only the receive row: KiCad x 88.6-94.6, y 53.6-54.6. That is wider than the ticket's
  strip, because the hop runs before crowded_pad_vias. ETH_RXD1 and ETH_RXD2 got via spots, but the trunk's new x 76.8
  run covered FT_RTS_N's via spot east of R1215, so (c) FAILED.
- **Draft b** (e15_keepout_b.patch, a3b0762a) adds a second box, "ft-rts-escape", at KiCad x 75.9-76.6, y 45.4-47.4.
  Board 45829586, against a0b7a6d7:
  - **The trunk:** 130.4 mm against 126.8 (+2.8 %). Still 1.5 mm, B/F, 2 vias.
  - **Reach:** R1321.1's component still reaches the same 308 +3V3 pads; +3V3 stays at 4 links.
  - **Via spots:** crowded_pad_vias goes 142 -> 145. R1110.2 and R1111.2 get stubs like RXD0, RX_CTL and RXC.
  - **Plan checks:** (a) ripple 618 / 659 items, 96 / 98 inside. (b) PASS, 0 new, with one matched pair (the GND neck
    by (70.50, 162.45)). (c) PASS: 418 / 760 as the base, no net newly in pieces, four.py all WHOLE.
  - **Caveat:** the ratsnest goes 765 -> 766. A new GND top island holds C732.2, closed by a +3V3 track re-laid at U901,
    90 mm away. C732.2 is already off GND in the batch's plan (e13p) too.

**Ruled: draft b is the candidate; seed check now, not install.**
- **The flip-flop risk is real here.** Draft b's second box plugs a hole draft a opened. So there is a stop rule:
  if the seed check finds another escape walled by the moved trunk, there is no third box. The next step is the
  general form: hold every via spot crowded_pad_vias would give, during all power hops.
- **The check:** the batch tree (e12/camp as now, with E13) plus draft b, in a separate tree (camp is in use).
  - The plan is checked by (a)-(c) against e13p (1f3b8493).
  - Then route_campaign8 on seeds 4-6 with E11's settings, judged pair by pair against the batch campaign now running.
  - It runs now rather than after the batch is judged, since load is low (about 4 of 32). If the batch is rejected,
    this result is void and the check reruns on the base that stands.
- **Pass rule, set before the routes.** All must hold:
  1. route_drc_gate is 0 on every seed.
  2. ETH_RXD1 and ETH_RXD2 are each joined on at least 2 of 3 seeds.
  3. The median links and median nets in pieces are no worse than the batch campaign's (a harm guard).
  4. No harm at named spots, each against the batch on the same seed:
     - no batch target (U1405.14, U1404.14, U303.14, AIN3) is joined on fewer seeds than in the batch;
     - FT_RTS_N is joined on every seed where the batch joins it;
     - C732.2 is grounded on at least as many seeds as in the batch.
- If (2) holds and only (3) fails, both run seeds 7-9 before ruling, as for the batch.

## 2026-12-19 10:56 - The E12+E13 batch's campaign passes its pre-set rule and is accepted; three timing regressions trace to the plan's board-wide re-lay, not to the moved parts; E16 makes the timing nets independent of it

Pod agent 23's campaign (build/rc3/a24s/e12/E13C_REPORT.md, c18c8c2a1347; out/collect_s4/5/6.txt). Seeds 4-6 on
e12/camp (30143d8 + r121_place, r121_gen, d1, ep_ties_side, trace_u712, e13_placement, e13_in4_c1476), E11's settings.

| | s4 | s5 | s6 | E11 (s4 / s5 / s6) |
|---|---|---|---|---|
| KiCad nets / links in pieces | 106 / 161 | 105 / 159 | 103 / 154 | 106/162, 107/166, 112/169 |
| route_drc_gate | 0 | 0 | 0 | 0 |
| DRC violations | 17 | 19 | 11 | 17 (s4) |

- **The pre-set rule is met:**
  1. route_drc_gate is 0 on every seed.
  2. Each target is joined on 3 of 3 seeds: U1405.14, U1404.14 and U303.14 on +3V3_RF, and AIN3.
  3. The medians are 159 links (at most 166) and 105 nets (at most 107).
- **Also better:** SM_VT is whole on every seed, where it was in pieces on every E11 seed. CLK_SM and injection lane 1
  now pass pair_skew. E11's two dangling +3V3_RF vias are gone. +3V3_RF has 4 links (E11: 7).
- **Pick:** s6 (board 479c58cb, e12/camp/build/campaign/e12/s6).
- **Worse on every seed, outside the rule:**
  1. TX clock lane 1 (Net-(U103-Q2) / Q2_N, the pair router's In2 pair): In2 runs 141.4 mm against 84.1. The lane
     match goes from about 15 ps to 100-200 ps (the bound is 5; it failed in E11 too).
  2. LOOP1: 5 vias and -52 to -73 ps skew, against 1 via and 0.
  3. SQ_N: R181.2 is unjoined.
  4. DET_A and Net-(U501D--) are in pieces on every seed and on no E11 seed.
- **Causes.** Agent 23's blockers.py listed other nets' plan copper within 0.16 mm of E11 s4's routed paths:
  - the HEAT3_S4 vias at (48.00, 94.40) and (46.75, 94.40), from r121 alone;
  - four +3V3 tracks, first appearing with d1;
  - +3V3_RF, SQ2_P and REF_MON_P copper, from r121 alone.
  None is a moved part. All are plan copper that the rail and heater passes re-lay board-wide after any local change.

**Ruled: ACCEPT the batch.**
- The rule was met as set.
- The regressions are real, but they don't come from what the batch fixes. They come from the plan's board-wide
  re-lay, which any placement change triggers, including taking this batch out again.
- E11's Q2 route was one draw of that ripple, and it already failed at 15 ps. Rejecting the batch would not protect
  these nets; making them independent of the ripple will (E16).
- **Install** in the ECP5 once my identity build matches item for item: 31cad62 plus the six patches, without the
  print-only tracer, against e13p (1f3b8493).

**My miss, and the fix to the rules.** The batch rule judged connectivity only, so it could not see timing harm. From
now on:
- (e) Every plan-fix check also reports blockers.py's list: other nets' plan copper on the reference routed paths of
  the timing nets. The timing nets are Q0 / Q2, LOOP0 / LOOP1, SQ_P / SQ_N, CLK_SM and the injection lanes.
- Every campaign rule also includes: no lane-match or pair_skew row newly FAILs, and none gets worse than the
  reference by more than 5 ps.
- E15b's rule was set before this. Its timing rows are reported, and they will be judged against E16's result.

**E16 (agent 24, after E15b):** make the timing nets independent of the plan's re-lay. The two candidates are:
- lay them in the plan, as gen/lanes.json's 20 lanes are;
- reserve their corridors against other nets' plan copper (E15's keep-out table, extended to the rail and heater
  passes).
The choice is made by plan checks (a)-(c) and (e), then a 3-seed campaign under a rule set first.

**E14 (agent 23, now; plan builds only):** the U1405 group's site search on the batch, with rot 180 as the fall-back
and (e) reported. Its campaign is run after E16 is ruled.
- Alongside it: find what removes the U712.6 / U812.6 doglegs between neg.kicad_pcb and the final board, without
  going through Router.track / via. The candidates are tidy.py and tune.py. This is reading and diffing the s4 boards
  only; no routes.

## 2026-12-19 11:33 - The batch installed in the ECP5 (3a56e6e); the U712.6 / U812.6 stale-net fix drafted and under test

- **Identity:** build/rc3/a24s/e13i: ECP5 31cad62 plus the six batch patches, without trace_u712, built --planned
  with E6's settings (seed 4). It equals agent 23's e13p item for item (14,149; board ff206d00).
- **Installed:** placement.json ce6ec995, in4_plan_v6.json 46035038 and routes.py 677973ab as ECP5 3a56e6e, with
  HANDOFF_ROUTING (and 0207c6e, section 1's routing row). doc_check gives 0 stale of 67; parity_check PASS.
- **U712.6 / U812.6** (agent 23, e12/DOGLEG_NOTE.md 8af72bae):
  - placement.json's tap_hook 2/3 switch tracks still name "+3V3" from before U712/U812's VCC moved to +3V3_RF.
  - The router holds them on +3V3. KiCad relabels them to their pads' net, and autoroute's prune (sweep_fast)
    removes them as loose ends.
  - So both caps are off on every routed board. --planned never prunes, so the plan hid it.
  - **Fix** (dg/patches/dogleg_net.patch, 2f2d3871, drafted by me): the two nets corrected in placement.json, and
    _leg_ties_hook raising SystemExit when a switch track's end is a pad centre on another net. A stale hook stops
    the build; nothing is patched silently at run time.
  - **Test:** a plan build with (a)-(c) against e13p (dg/run.sh), then one routed seed to show the doglegs survive.
    That is a working test of the fix, not a count judgment. It then joins the next campaign.

## 2026-12-19 11:50 - The dogleg fix's plan checks; (b) extended for a displaced neck far from any change; the routed check launched

**The dogleg fix's plan** (dg/runs/plan, board dc5aa7d5; 31cad62 + batch + dogleg_net, E6 seed 4), against e13p:
- The build ran (rc 0), and the new refusal in _leg_ties_hook did not fire. The hooks' other switch tracks all end on
  pads of their own net.
- (a) 646 / 632 items differ, mostly +3V3 (432 / 49 vias). Correcting three segments' net re-lays +3V3 board-wide:
  the same ripple again.
- (c) No net is newly in pieces. GND goes 23 -> 22.
- (b) The gate goes 7 -> 6. The literal match flags one item: the GND B neck that has moved round x 69.5-70.5,
  y 162.45-163.45 in every build since pG.
  - Here both of its tracks are re-laid: e13p's 1.3448 mm pair at y 162.45 becomes a 0.5554 mm pair at y 163.45.
  - The reported width is the same, 0.1018 mm. The neck is 22 mm and 31 mm from the two changed hooks.

**Ruled: (b) gets a second match, for items outside the 10 mm boxes only.**
- A counted variant item outside every box round the change is a displaced old item, not a new one, if a gone
  counted base item has the same type, the same nets and layer, and the same reported value to 0.0001 mm, within
  2 mm.
- Inside the boxes, only the shared-item match applies.
- **Why this isn't a loosening to get a pass.** (b) asks whether the fix made a defect. A neck of identical width,
  1 mm from where it was and 22-31 mm from the change, is the board-wide re-lay moving an old defect. Every change
  triggers that, including undoing this one. Taking it as new would block a fix for two caps that are off on every
  routed board.
- **What it doesn't excuse.** Step 6 must still take the routed board to 0 connection_width. This neck now goes on
  step 6's list by name: KiCad x 69.5-70.5, y 162.45-163.45, GND B, 0.1018 mm. A fix at its source is preferred to
  route_fix_necks.
- Under it, the dogleg fix passes (a)-(c).

**The routed check:** route_campaign8 dg, seed 4, E11's settings, core 19 (s4 PGID 511600, waiter 511608). It passes
if U712.6 / C737.1 and U812.6 / C837.1 are each joined on the routed board, and the fix then joins the next campaign.
Its counts are reported but not judged: one seed.

## 2026-12-19 12:25 - E14: no placement-only site for the U1405 group; site B carried as a draft; E16 retargeted to contain the plan's board-wide re-lay at its root

Pod agent 23's E14 (build/rc3/a24s/e14/E14_REPORT.md, 8f0e480a0701; plan builds only).
- **The scan** (sitescan.py, on e13p) at four rotations, 8 mm round today's site.
  - C133 can't move: C133.1 anchors RF-A, and railplan.load refuses a moved anchor.
  - U104.5's supply via blocks every rot-0 site to the south.
  - Today's site has no via spot in the VPOS pocket. G1_VT's planned B "U" and the RX2 (In2) / OUT0 (In5) lanes
    wall it in.
  - The only family with a filled pocket is rot 90 at (76.4-76.6, 163.1-163.2), with DCLK reach 1.9-2.0 mm against
    3.9. Its pocket via overlaps pin 5's tip by up to 0.14 mm, and R121.1 / R122.1 on F leave no paddle-via spot.
  - Rot 180 adds about 5 mm to DCLK, or rings the DCLK_T via, so it is rejected.
- **Site B** (e14b, rot 90 at (76.5, 163.15); e14_siteB_place 5f830e60 and e14_siteB_in4 c815c969; board b0ab7359):
  - **Gains:** C1437.1 joins. U1405.14, U1404.14 and U303.14 are kept, and four.py is all WHOLE.
  - **Still open:** U1405.5/.7, because the plan's DECL route runs over the pocket island.
  - **New losses:** paddle vias at U1405 and U104, and DCLK_T's planned via (R1430.1 moved off it).
  - **Checks:** (b) 1 new item (a +3V3 F neck 47 mm away); (c) 8 nets newly in pieces, mostly rails; (a) 2.8k
    items outside the box; (e) many new blockers. These are mostly the board-wide re-lay, not the site.

**Ruled on via-in-pad.** A VPOS via in U1405's pin-5 pad, or overlapping its tip, is allowed.
- The owner allows via-in-pad, and the ECP5 already orders filled, capped vias in pads (gen/board_info.VIA_IN_PAD,
  LAYOUT.md: free on 6+ layers).
- It must meet the board's clearance to pins 4 and 6, and be listed with the other in-pad vias for the order notes.

**Ruled: E14 is carried as a draft (agent 23, now).** The draft completes site B:
- R1430.1 back on the DCLK_T via;
- C1438 off U104's paddle via, inside RF-A;
- RF-A-3 and its link deleted (b0f8bc77);
- two gated gen items:
  1. a planned VPOS via for U1405.5/.7, laid before the local nets, with stubs from both pins;
  2. R121 / R122 shifted about 0.2 mm, with their CLU_ESC entries, so U1405's paddle via fits.
- **Budget:** at most two plan builds.
- **Judged now on the local targets only:** U1405.5/.7, C1437.1, U1405.14, U1404.14, U303.14; the U1405 and U104
  paddle vias; DCLK_T / DCLK_VINM / DCLK_DECL; (b) inside the boxes.
- (a), (c) and (e) are reported. The draft is judged in full once E16's containment is in.

**Ruled: E16 is retargeted to the root cause: contain the plan's re-lay.**
- **The pattern.** Every local change to the ECP5's plan re-lays +3V3, +3V3_RF and the heater copper board-wide.
  That caused the batch's timing regressions, the GND neck that moves every build, (c)'s rail pieces on site B, and
  (e)'s blockers. Fixing one spot re-breaks another: the owner's flip-flop question, at its mechanism.
- **The fix.** Make the plan local: a flag (default off) that takes the accepted base build's rail and heater copper
  outside the change's boxes as fixed, and lays only inside them and across their edges. This is like the rework
  import (DRONECHIRP_REWORK_SRC_COPPER) and E15's per-pass keep-outs.
- **The base** is the installed batch's plan (my e13i build, ff206d00 = e13p).
- **Its tests can verify success:**
  1. With the flag off, the build equals today's item for item.
  2. With the flag on and no change, it equals the base item for item.
  3. With the flag on and a local change (the dogleg fix, then site B), copper outside the boxes is identical to
     the base, except where a net crosses a box edge. So (a)'s outside ripple goes to (nearly) 0.
- **Then the timing nets' blockers** (the HEAT3_S4 vias on Q2's path, LOOP1's +3V3 tracks, SQ_N's) are fixed once,
  as local changes that stay fixed.
- **Planning the timing nets** as lanes remains the fall-back if containment can't be made to work.
- **Who:** agent 24, after E15b reports.

## 2026-12-19 13:01 - E15b (the spot-2 keep-out on the batch) fails its pre-set rule and the stop rule applies; E15 waits for E16's containment, as a local detour

Pod agent 24's seed check (build/rc3/a24s/e15/out/judge.txt; seeds 4-6 with E11's settings, pair by pair against the
batch campaign).

| | s4 | s5 | s6 |
|---|---|---|---|
| E15b nets / links | 111 / 163 | 115 / 170 | 110 / 160 |
| Batch | 106 / 161 | 105 / 159 | 103 / 154 |

1. route_drc_gate 0 on all six boards: PASS.
2. ETH_RXD1 and ETH_RXD2 each joined on 3 of 3 (the batch: 1 and 2 of 3): PASS.
3. Median links 163 against 159, and median nets 111 against 105, all of it signal nets: **FAIL**.
4. The batch's targets and FT_RTS_N hold on every seed, but C732.2 is grounded on 0 seeds against 3. Its F island
   gets no stitching via. **FAIL.**
- **Timing (reported):**
  - CLK_SM_N is unjoined on 3 of 3, and Q2_N on s6. INJ1 newly FAILs on s4 (+209.5 ps), and LOOP1_N is unjoined on s4.
  - On the other side, LOOP1 passes on s5 and SQ passes on s6.
  - (e) on p15c: new plan copper on the batch's Q2, CLK_SM and INJ1 paths (+3V3 vias, HEAT2_S4 tracks), 98-143 mm
    from the keep-outs. It is later passes' copper, moved by the change: the board-wide re-lay again.
- **Stop rule:** on s5 the moved trunk walls SDRAM_DQ10 at U1002.45. The trunk's new 1.5 mm diagonal covers all three
  via spots the batch's seeds used.
  - U1002.45 is an IC pin with no fan-out via, so the general form as written (holding crowded_pad_vias' spots)
    would not have protected it.

**Ruled: REJECT E15b. No third box.**
- What it showed is worth keeping: with the RX row's via spots clear, ETH_RXD1 and ETH_RXD2 close on every seed.
- But moving a 130 mm, 1.5 mm trunk is not a local change. It walls what lies on its new path, and it re-lays the
  rest of the plan board-wide.
- **E15 returns after E16's containment as a local detour:** the trunk keeps its base path and steps round the
  RX row's via strip inside a small box (a jog, or a layer change under the strip). With everything outside the box
  held, the change can't reach SDRAM, CLK_SM or Q2.
- **gatecmp's displaced match:** "to 0.0001 mm" means identical at KiCad's 4 decimals, as agent 24 built it.

## 2026-12-19 13:29 - The dogleg fix works on a routed board: U712.6 / C737.1 and U812.6 / C837.1 joined

- **The run:** route_campaign8 dg, seed 4 (dg/tree: 31cad62 + batch + dogleg_net 2f2d3871; E11's settings; gated 13:28).
- **+3V3_RF has 3 pieces:** the main one, C1437.1, and U1405.5/.7 (E14's blocker).
  - U712.6, C737.1, U812.6 and C837.1 are all in the main piece, along with U1405.14, U1404.14 and U303.14.
  - The batch's s4 had 5 pieces: those two, plus U712.6 and U812.6 each cut off.
- The router's own count is 109 nets in pieces. That is one seed, so it is reported, not judged.
- **PASS** as a working test.
- The fix is not installed yet. It is E16's first locality case (test 3), and the ECP5's HEAD has to stay equal to
  E16's base (ff206d00) until then. It goes in with the next campaign.

## 2026-12-19 13:42 - E16's design: hold the base plan's own state (a plan dump), not the final board

Agent 24's interim note.
- **Baseline:** unpatched 0207c6e built by its recipe equals ff206d00 item for item (14,149; e16/out/cmp_p0.txt).
- **Design:** DRONECHIRP_LOCAL_PLAN=<json> names a plan dump, the boxes (KiCad mm) and a 0.3 mm join. Default off;
  gen/localplan.py, with hooks in routing, router, routes and railplan.
  - **The dump** is written by the base's own --planned build at the end of the plan stage, before trial or
    autoroute. It holds tracks and vias exact to the nm with their routed flags in router order, the plan's pours as
    the Router.zone calls that made them, and the pads.
  - **What is held:** dump copper outside the boxes. A track crossing an edge is cut there.
  - **Guards, during the plan stage only:**
    - new copper outside the boxes plus the join is taken out as it is laid;
    - kill, rip and in-place passes (fatten, neck_clear, _widen, mmcx_necks, escape_runs, railplan _grow) skip held
      items;
    - Grid.route keeps to the boxes;
    - a new pour wholly outside every box is not added.
    After the plan stage the tail runs as in the base, and fills are recomputed.
  - **Boxes:** any pad whose net, place, size or side differs from the dump's must lie 1.5 mm inside a box, or the
    build stops.
- **Accepted.** The board's copper has already been through post-plan steps that the held build runs again, and the
  board can't tell plan pours from others.
- **Conditions:**
  - A dump that feeds a release is a build input. It is versioned in the ECP5 repo with its md5 and its code's md5,
    and the build refuses a mismatched dump unless overridden. Lineage is a chain: dump N + boxes + patch gives board
    N+1 and dump N+1.
  - Each test reports MISMATCH removals per pass. That shows where the ripple came from.
- **Side finding:** ff206d00 and e13p are item-identical, yet KiCad reports the GND-neck violation with different item
  pairs on the two. The description depends on file order. Part of what (b)'s shared-item and displaced matches
  handled was the report, not the copper.

## 2026-12-19 14:06 - E14's draft (site D) passes every local target; C1437.1's in-pad via approved; it becomes E16's second locality case

Pod agent 23's draft (build/rc3/a24s/e14/E14_DRAFT_REPORT.md, 73dc55a1). Build e14e (pcb 6c48b383; gate 8) on the batch.
- **Patches:**
  - e14_siteD_place (1901650e): 11 entries. U1405's group rotated 90 at (76.5, 163.15); R1430.1 back on DCLK_T's
    via; C1438 off U104's paddle via; R1431 and C1435 north; R122 moved 0.22 mm south.
  - e14_siteD_in4 (b0f8bc77): RF-A-3 and its link deleted.
  - e14_siteD_gen2 (1ca43dbe; I read it): revb_plan.u1405_vpos, keyed on U1405.5 standing at the site.
    - A 0.3/0.15 +3V3_RF via on RF-A-2's fill, its hole 0.05 mm into pin 5's pad, with B stubs from pins 5 and 7.
    - A via in C1437.1's pad.
    - CLU_ESC's IN1_N entry follows R122.
- **Local checks:**
  - U1405.5, U1405.7, C1437.1, U1405.14, U1404.14 and U303.14 are joined. +3V3_RF has 2 pieces; the other is C104.1,
    as in the base.
  - The paddle vias at U1405 and U104 are at their centres. DCLK_T's planned via is kept with R1430.1 on it.
  - DCLK_VINM (1.80 mm) and DCLK_DECL (7.16 mm, 0 vias) are whole. DCLK reach is 1.75 mm with 1 via (e13p 2.66).
  - (b) inside the four boxes: 0 new. four.py: all WHOLE.
- **Reported only:**
  - (b) outside the boxes: 2 necks.
  - (c): 7 nets newly in pieces, +3V3 5 -> 8.
  - (a): 2.8k items outside the box.
  - (e): unchanged.
  All of it is the board-wide re-lay.

**Ruled:**
- **C1437.1's in-pad via is approved** under the 12:3x via-in-pad ruling: filled and capped, as C1437.2's GND via
  already is. On e14d's copper it clears TP_CLK_R by 0.17 mm and TX_EN's In5 lane by 0.18 mm.
- **The order notes:** tools/route_rules_gate.py (order_via_in_pad.txt) and mfg/fab_notes.py (via covering) list
  in-pad vias from the board itself. The hand-written HANDOFF_ROUTING line ("via-in-pad (POFV) under the BGA and the
  eMMC") is corrected at install, to say that passives' pads also carry them and where the list comes from.
- **Two fragile margins, kept with guards rather than fixed board-wide now:**
  - ep_vias' margin at U1405's paddle is 0.005 mm, a grid-cell effect.
  - The VPOS via is 0.05 mm inside RF-A-2's corner.
  - Every plan check of this area must show both paddle vias present (no EP VIAS SHORT) and the VPOS via on fill.
  - Agent 23 adds a data-only In4 edit that widens RF-A-2's corner so the via sits at least 0.3 mm inside.
- **Site D is E16's second locality case (test 4),** built under containment with boxes covering every changed pad.
  It is judged in full there.
- The redundant 0.15 mm fan-out lines over the planned stubs (same net) are left for step 7's tidy.

## 2026-12-19 14:10 - E14's RF-A-2 corner addendum accepted; a pre-existing In4 pour over REF_MON's In5 lane goes on the list

- **e14_siteD_in4_corner** (0c3cb901; e14/E14_CORNER.md 18b55a85) fills RF-A-2's inner corner with a 0.40 x 0.30 mm
  rectangle (board x 44.40-44.80, y 66.70-67.00).
  - The VPOS via now sits 0.314 mm inside the edge (it was 0.050).
  - No other rail's reach pad, polygon or other net's pad centre falls inside the addition, and no In5 lane copper lies
    under it.
  - **Accepted** as test 4's fifth patch.
- **Found, and older than E14:** RF-A-2's existing strip (board x 44.8-45.755) lies directly over REF_MON's In5 lane
  (x 45.16-45.54).
  - in4_plan_v6 was cut on an older lane route, so lane_guard logs those cells as "already a rail's pour" and leaves
    them.
  - That breaks the 2026-12-01 rule that In4 polygons stay clear of the In5 lanes. REF_MON's reference changes under a
    +3V3_RF pour.
  - **On the list:** E16's test reports count lane_guard's "already a rail's pour" lines per lane. Every polygon that
    overlaps a fast lane is then re-cut, one at a time under containment, before release.

## 2026-12-19 14:36 - E17 (timing corridors) accepted as a design; E16 tests 1 and 2 progress; the In4-over-lane overlap measured (E18)

**E17** (agent 23, analysis only; build/rc3/a24s/e14/e17/E17_DESIGN.md cce02cb9; patches e17_corridors_draft
3795703c and e17_local_detour_draft 2120c732). Each timing blocker is traced to the pass that lays it:
- Q2: HEAT3_S4's layer-change via (rail_pass) and its companion (trunk_vias' two vias per layer change).
- LOOP1: a +3V3 B run (rail_pass).
- SQ_N: three passes: a +3V3_RF hop's B step (power_hops), REF_MON_P's lane via (planned_lanes), and SQ2_P's
  fan/join.
- CLK_SM: HEAT2_S4 (rail_pass), only on p15c.
- INJ1: SMP_FBPG, U1419's TPS7A94 FB_PG with pads in 5.9 mm, laid by _local_try (F only, no box) as a 98.7 mm
  ring. That is a real defect: an LDO feedback node 98.7 mm long.
- **Why one-off moves won't hold:** on site D the blockers move. RX2's In2 lane lands on Q2's path, +2V5_SMP on
  LOOP1's, and a GND via on SQ_N's.

**Ruled:** accepted as a design.
- **The mechanism:** gen/timing_corridors.json, where each corridor is a path clipped to a box with anchors, refused if
  an anchor moves. Corridors are held as net-less obstacles in the class grids and in local_copper through
  planned_lanes, power_stages and fan -> se_return_vias, then lifted for the router.
- **The detour cap:** _local_try keeps an F-only try only if it is at most 4 x span + 3 mm.
- **Conditions:**
  - Both flags default off until a campaign accepts them.
  - SQ_N's corridor must fit REF_MON's lane where it lies now, or the shortest box that would is reported. A
    corridor must not force a fast lane to re-lay whole.
  - Every LOCAL DETOUR REFUSED net is logged with its length and cap.
- **When it builds:** under E16's containment, after test 3. SMP_FBPG goes through E16's new "release" list, whose
  held copper is dropped and which is re-laid inside a box round U1419.

**E16 so far:**
- **Test 1 passes twice** (v2: 14,149 = 14,149). The dump content is identical between runs, so the plan stage is
  deterministic.
- **Test 2's trial** missed by 7 items. Two duplicate lines 1 nm apart (T201/T301 secondaries) were resolved by tidy
  in file order, which KiCad sorts by uuid, and the held copies had fresh uuids.
  - Fix, v4 (91e4bce7): the dump records uuids, the import restores them, and KIID is reseeded after the import.
- **The no-change build logs 1085 MISMATCH removals** (fan's pattern chooser 619, power_stitch 179, _arm_via 64, ...).
  These are the passes' own state-dependence, a noise floor. Later tests report only rows above it.
- **v3 closes two gaps in held mode:**
  - lane_guard now reads held In5 lane tracks;
  - a held pour that no pass makes again is reported as STALE.

**The In4-over-lane overlap** (agent 24's laneover.py, on the base): 2553 unique In5-lane cells lie under an In4 pour.
- REF_MON accounts for about 965: under RF-A-2, the +3V3 pour, +1V2, RF-B-2 and PLL.
- OUT0 and OUT1 about 250, under +3V3 and SMP-N-2. DLY_OUT 413, under RF-B-2.
- This breaks the 2026-12-01 rule that a lane's reference must not be cut.
- **E18**, after E17 and under containment: lane_guard also carves cells already under a rail's pour, with each
  pour's reach checked. RF-A-2's link to U1405.5/.7 / C1437.1 lies over REF_MON, so it must be re-routed, not just
  cut. This is a release item.

## 2026-12-19 14:59 - E17's Q2 corridor for site D (v3) rejected for crosstalk; a same-layer spacing rule for fast pairs

**E17 v3** (agent 23; e17_corridors_draft 398907d3; E17_DESIGN.md section 0b, e538de7a).
- It fits a Q2 lane 1 pair corridor round RX2's In2 lane as site D (e14e) lays it, with no lane moved.
- West column 0.05 mm west of E11's, U-turn south of RX2's vias, N's crossover on B at y 82.6.
- Lane match +0.6 ps against Q0, 2 vias.
- **But** it keeps only 0.165 mm edge to edge from RX2_P for about 22 mm on In2. On e13p the two were about 2 mm apart.
- The fallback, narrowing RX2 to x >= 48.05, would leave about 0.28 mm.

**Ruled: rejected.** Q2 is the 5 GHz clock into U301 and RX2 a SerDes receive pair. Running them that close on one
stripline layer trades a routing fit for crosstalk, which SIMULATION_PLAN item 3 asks us to bound.

**New rule (coordinator, until EM sets a number):**
- **Spacing:** fast pairs and lines on the same layer keep at least 0.5 mm edge to edge (about 3W at 0.17 mm) from any
  other net's fast pair or line.
- **Fast nets:**
  - the clock pairs Q0/Q2, CLK_SM, DCLK_*, REF_MON, DLY_OUT and OUT0-3;
  - the SerDes TX/RX pairs;
  - LOOP0/1, INJ0/1, SQ_P/N, and P2C_CLK/REFCLK.
- **Exempt:** within 2 mm of a net's own pins, and deliberate crossings on other layers.
- **Next:**
  - agent 23's pairgap.py measures how far e13p, e14e and the batch's routed s4/s6 already break it;
  - Q2 on site D is re-solved under it, preferring a corridor that pushes held-stage copper over narrowing RX2's
    lane;
  - the rule then becomes a reported check in every plan and campaign report.

## 2026-12-19 15:17 - E17 v4 accepted (Q2 corridor 0.52 mm from RX2 on site D); pairgap.py measures the 0.5 mm rule; the router cannot yet keep it

**Q2 lane 1 on site D** (agent 23; e17_corridors_draft 914e31c1, timing_corridors.json c06202ca; local_detour
09c9fffe; E17_DESIGN.md section 0c, dd450cbe).
- **Option (a):**
  - RX2 stays where e14e lays it.
  - Q2's west column moves 0.4 mm west of E11 (P 46.80, N 47.20).
  - The U-turn sits south of RX2's vias, with N's crossover on B on the east column.
  - Lengths: P +15.8 ps and N -9.7 ps against E11's span, mean +3.1 ps. The lane mismatch before tuning goes from
    16.09 to about 13.0 ps.
  - Nearest fast copper: RX2_P at 0.519 mm.
  - corrcheck on e14e refuses only held-stage copper.
- **Ruled: accepted.** The P-N skew (+25.6 ps against E11's span) is left to the pair tuner, as on E11.
- **Option (b), narrowing RX2's lane, is rejected.** pairs.corridor_keep opens a 2.2 mm square round RX2's DC-block
  end on every layer, so the pair router can drop RX2's vias onto Q2's U-turn whatever lanes.json says.
- **Dependency:** Q2's corridor is fitted to site D's RX2; on e13p it hits RX2's lane ground via. E17 installs only
  with or after E14.

**pairgap.py** (agent 23, e17/pairgap.py) measures same-layer runs over 1 mm long where two different fast groups come
within 0.5 mm, outside 2 mm of their own pads.

| board | group pairs | mm under 0.5 | worst run |
|---|---|---|---|
| e13p (plan) | 0 | 0 | - |
| e14e | 1 | 22.85 | OUT0_P beside OUT3_N on In2 at 0.309 mm, from site D's board-wide re-plan |
| batch s4 (routed) | 7 | 30.2 | - |
| batch s6 (routed) | 8 | 36.7 | CLK_SM_N beside Q2 P on In2, 11.6 mm at 0.218 |

Other s4/s6 runs: G1_INJN beside REF_MON_P on In5 (8.7 mm at 0.295); DCLK_DECL beside OUT0_P on In5; RX0 beside TX0
on F (2.55 mm at 0.200).
- **Ruled:**
  - pairgap.py first gets a printed base (groups found, mm sampled per layer) and refuses a board missing a named
    fast group.
  - Then it is a reported check in every plan and campaign report.
  - **Campaign guard:** against the base, no new run, and no existing run longer by more than 1 mm or closer by
    more than 0.02 mm.
  - The routed boards' existing runs go on the release list.
  - e14e's OUT0/OUT3 run lies outside site D's box; E16 test 4 must show containment removing it.

**The router cannot keep this rule today.**
- Its per-net clearance (Router.net_clear) also applies between a pair's own legs. That is why routes.py's
  SPACING_HS is "not for pairs".
- So 0.5 mm for fast pairs would push P and N apart.
- A corridor guarantees room, not the result: at 0.16 mm clearance the router may still hug a neighbour.
- **E19 (design):**
  - a clearance to other nets, with the partner leg exempt, for the fast groups;
  - first, the number itself, from a 2-D cross-section of the real stack (In2, In5, F at their widths): NEXT and
    FEXT against gap over the coupled lengths pairgap finds.
  - Data-on-clock coupling, such as RX2 onto Q2, is jitter. Clock-on-clock coupling from one coherent source is a
    static phase offset; the pod's fan-out crosstalk was accepted on that basis at -20.4 dB.

## 2026-12-19 15:24 - The 0.5 mm spacing rule checked with the 2-D solver: kept on stripline, tightened on F/B; E19 assigned

I solved the coupling myself (build/rc3/a24s/e19/xtalk/xtalk.py, f63ca02e).
- **Method:**
  - sim/em_lib/xsec.py's 2-D solve of two edge-coupled pairs on JLC08161H-7628;
  - a 4-conductor MTL (chain matrix), every leg 50 ohm at both ends;
  - the aggressor driven differentially; victim differential output over aggressor differential;
  - the worst of NEXT and FEXT.
- **Results:** in2.json 26f97372, f.json b6ade31e, plots in2.png and f.png.

**In2 stripline** (RX2-type 0.12/0.15 pair onto Q2-type 0.17/0.23, 5 GHz, 10-22 mm coupled). FEXT is negligible
(-47 dB or lower). Coupling falls about 6.4 dB per 0.1 mm.

| gap (mm) | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 | 0.75 | 1.00 |
|---|---|---|---|---|---|---|---|---|
| dB | -25 | -29 | -32 | -35 | -42 | -48 | -64 | -80 |

In5 is In2's mirror image.

**F microstrip under mask** (0.20/0.15 pairs, 5 GHz).

| gap (mm) | NEXT, 10 mm | FEXT, 10 mm |
|---|---|---|
| 0.20 | -25 dB | -44 dB |
| 0.50 | -38 dB | -44 dB |
| 1.00 | -53 dB | -53 dB |

FEXT stays near -43 dB up to 0.5 mm and grows with length. At 3 mm long and 0.5 mm the worst is -43 dB.

**What it costs in time.**
- A full-swing data aggressor on a 5 GHz clock moves its edge by about k x 31.8 ps:
  - -29 dB (0.2 mm stripline): 1.1 ps;
  - -35 dB (0.3 mm): 0.56 ps;
  - -48 dB (0.5 mm): 0.13 ps.
- The pairgap runs on the routed boards, at gaps of 0.20-0.33 mm, couple at about -25 to -36 dB.
- For a data aggressor on a clock that is up to a picosecond of data-dependent jitter.
- Clock-on-clock from one coherent tree is a static offset instead; the pod's fan-out was accepted at -20.4 dB on that
  basis.

**Ruled (rule v2):**
- **Stripline (In2/In5):** 0.5 mm edge to edge between different fast groups stands, at -48 dB or better at any
  length.
- **F/B microstrip:** 0.5 mm with a parallel run of at most 3 mm, or 1.0 mm for longer runs.
- **Exceptions:** only by a ruling that cites the computed coupling, such as coherent clock-on-clock as a static
  offset, or data-on-data down to -30 dB.
- **pairgap.py** reports each run's estimated coupling from these tables.

**E19 goes to a fresh agent** (agent 23 is done):
- a router clearance from fast groups to other nets, with the partner leg exempt, behind a flag that defaults off;
- the coupling estimate in pairgap.py;
- a flag-off identity build.

## 2026-12-19 16:09 - E16 test 2 passes (flag on, no boxes: equal to the base); patch v5 adds the release list and the dangling-cut refusal

Agent 24, e16/patches/e16_local_v5.patch (75de746b; gen/localplan.py 904e29ef). Only localplan.py changes.
- **Test 1 (p1c, v4, flag off):** equal to ff206d00.
- **Test 2 (p2b, v5, format-3 dump p1c/plan_dump.json 59328653, code beefeca7, no override, no boxes):**
  - Equal to ff206d00. I checked it myself: cmp_items gives 14149 = 14149, 0 only-in-A, 0 only-in-B.
  - The log: 12568 held items (0 changed, 0 gone), 0 new, 0 cut, 0 LEFT DANGLING, 30 pours held, 0 STALE.
  - Guard 1: 2650 match, 1085 MISMATCH. That is the noise floor; tests 3 and 4 are read against it by pass.
  - The GND fills are refilled from the held copper, not held, and reproduce the base exactly.
- **v5 adds:**
  - **A "release" list:** a released net's copper is not imported, and it is laid fresh inside the boxes.
  - **A dangling-cut refusal:** a net cut at a box edge whose pads all lie inside the boxes stops the import.
  - Fixes for unnumbered pads (FL21xx) and the 20 pre-plan GND vias' uuids.
- **Release demo p6a** (U1419's box, SMP_FBPG released) stopped at the import on ISNS_SMP, as designed. p6b
  releases both.
- **Next:** tests 3 (dogleg) and 4 (site D), each with pairgap and MISMATCH rows above the floor. Then test 5: site D
  plus E17 with flags on, under containment. Its json and pass rule are set before it runs.

## 2026-12-19 16:20 - E19 (fast-group spacing in the router) accepted as a design; flag-off identity equal; SerDes ball-field exception

Agent 25. build/rc3/a24s/e19/E19_DESIGN.md (fd0bc183) and patches/e19_fast_gap_draft.patch (15a66026).
- **What it adds:** gen/fastgap.py, plus changes to router.py, routing.py, pairs.py, routes.py, negotiate.py and
  walled.py.
- **The flags:**
  - DRONECHIRP_FAST_GAP=<mm>, default 0, off;
  - DRONECHIRP_FAST_GAP_FB, default equal to the gap;
  - DRONECHIRP_FAST_GAP_ESC, default 2.0 mm.

**How it works:**
- Each class a fast search uses gets a twin grid. Every item stamps its base cells there.
- A fast group's track, outside 2 mm of its own pads, stamps cells grown by the gap.
- Only fast searches read the twins. Round each fast search, the group's own cells are taken out (partner leg, and
  the same group across its DC blocks), and every cell is put back afterwards.
- It covers route_net and route_between, the pair router's fields, fan-outs and joins, the coupled centreline, and the
  negotiation.
- Router.net_clear could not do this: it widens the partner leg's distance too, to at least 0.84 mm.

**Checks:**
- **Unit tests with the flag on** (17 checks): grids are restored cell for cell. A coupled TX1 goes round at 0.524 mm
  instead of through at 0.375 mm.
- **Flag-off identity** (idt/run.sh, ECP5 0207c6e plus the patch): equal to ff206d00. I checked it myself: 14149 =
  14149, 0 on either side, and no FAST_GAP lines in the log.

**Room to comply, measured at any run length:**

| board | under 0.5 mm | room to shift locally |
|---|---|---|
| s4 | 34.8 mm | 31.4 mm |
| s6 | 42.0 mm | 38.6 mm |

- The 3.3 mm with no room is F.Cu RX0/TX0/RX1 in the FPGA's SerDes ball field.
- pairgap.py (e19 copy, 1ddbf013) now estimates each run's coupling. The worst is CLK_SM_N/Q2, -30.9 dB. The worst
  F/B length-rule break is TX0_N/RX0_P, 3.45 mm at 0.200, -30.0 dB.

**Ruled:**
- **Scope:** between different fast groups only (rule v2). Fast-to-all is not wanted.
- **F/B:** the router keeps 0.5 mm on all layers, and pairgap enforces the F/B length rule.
- **SerDes ball field:** data-on-data between SerDes groups inside the FPGA's courtyard plus 2 mm is exempt down to
  -30 dB estimated (a BGA breakout).
  - It is held as data: a region computed from the board, with its groups and reason.
  - pairgap lists those runs as EXEMPT.
  - Clocks get no exemption there.
- **Next:** one flag-on plan build at 0.5 mm. It reports lane refusals, time and memory, pairgap, (b)/(c) against the
  base, and the lane-match and skew rows. A routed campaign follows under a pass rule set beforehand.

## 2026-12-19 17:05 - E16 test 3 (dogleg under containment): locality and the dogleg's target pass, (b) fails inside a box; the box-growth rule

Agent 24, run p3c: v6 (e16_local_v6.patch 620d3efc) plus dg/patches/dogleg_net.patch, cfg t3v4_dogleg.json, dump p1c.
- **v6-v9 came out of test 4's first build:**
  - lanes are held whole unless a lane net's pad changes or the net is released;
  - searches keep to the boxes plus 0.3 mm round each cut end;
  - pours are matched without name or number;
  - v8 sets the lane clearance to the router's 0.16;
  - v9 changes logging only.
- **Locality: PASS.** 0 violations. Outside the boxes, 0 items are only in the base. 1 is only in test 3: a join stub
  on a box-crossing net, which is allowed. One +3V3_PLL fill vertex differs by under a micron (the refill).
- **The dogleg's target: met.** RAIL PLAN LEFT +3V3_RF goes 5 -> 3, with U712.6 and U812.6 joined. +3V3 goes 6 -> 4.
- **Noise floor:** 475 MISMATCH rows above test 2's floor. 451 of them are +3V3 re-lays by rail_pass and
  plan_and_route, 25-74 mm from the boxes. That is what containment stops: the flip-flopping's mechanism, measured.
- **(c) PASS** (417 nets / 755 links, as the base). **pairgap PASS** (0 runs).
- **(b) FAIL:** a new connection_width of 0.1146 mm at U412.16 (+3V3_RF B.Cu), inside box 1. The full re-lay plan
  doesn't have it.
- **Test 4 so far** (v7, p4c): locality 0 violations; +3V3_RF 2 -> 0 pieces (site D's aim); e14e's OUT0/OUT3 In2
  run is gone; (b) has 1 new item inside the box. The v8 re-run is pending.
- **p6b/p6c release demo:**
  - Without held lanes, SMP_FBPG is laid locally at 16.2 mm, against the 98.7 mm ring.
  - With lanes held, 4.1 mm is laid and the router has 1 join left.

**Ruled:**
- **(b) inside a box stays a fail.** It is a defect of the change, never waived.
- **The cause is found first:** the pass, and what the copper narrows against.
- **Box-growth rule:**
  - If held copper just outside a box causes the defect, that box may grow once, to cover the item plus 1.5 mm,
    logged in the cfg with the reason.
  - If the change's own copper causes it, the change is fixed.
  - No second growth without a ruling.
- **The installed patch version** must pass tests 1 and 2 on its exact md5.

## 2026-12-19 17:49 - E19 v2 (SerDes field as data) accepted; the flag-on plan build refuses REF_MON's lane; the routed trial's design and pass rule, set now

Agent 25.
- **Patch:** e19/patches/e19_fast_gap_v2.patch (04b6481a).
  - gen/fastgap_exempt.json (f26382cf): the SerDes field is U1001's courtyard plus 2 mm, read from the board, with
    groups TX0-2 and RX0-2 and a -30 dB floor.
  - pairgap 7e4a4547 lists exempt runs and counts every run by its whole length.
  - The v2 flag-off identity is equal (14149 = 14149).
- **The flag-on plan build** (DRONECHIRP_FAST_GAP=0.5):
  - 19 lanes laid and 1 refused: REF_MON, after 1.2 M search steps in 122 s. With the flag off it lays in 8 s, and its
    flag-off path keeps at least 0.540 mm from other fast groups, so the search budget is the likely cause.
  - TX1 +0.2 mm per leg. DLY_OUT gains a centreline via pair. The other 17 lanes are identical.
  - Time +2.8 %, memory +39 MB. pairgap 0.
  - (b): the one "new" item is the named step-6 GND B.Cu neck (KiCad x 69.5-70.5, y 162.45-163.45), moved 1.0 mm
    inside its own extent. Its position depends on file order. **Ruled: not new.**
  - (c): REF_MON and four local nets beside its corridor are in pieces. Not judged until REF_MON lays.
  - A lane-server run on REF_MON is approved: a larger budget, or seeding the search with the flag-off path.

**The routed trial, set before it runs.**
- **The plan is held:**
  - Every routed-board pairgap run is made by the router (the plans e13p and e14e have none). So E19's routed trial
    holds the plan stage with E16 (flag on, no boxes, lanes held whole, equal to the base) and turns the fast gap on
    for routing only.
  - That isolates E19's effect, and REF_MON's lane search is not in it.
  - It runs on the batch base (ECP5 0207c6e), not combined with E14/E17/the dogleg.
- **Seeds 4-6.**
- **Pass rule:**
  1. route_drc_gate 0 on every seed.
  2. pairgap on every routed board:
     - 0 runs between different fast groups under 0.5 mm on In2/In5 outside the escapes and the SerDes field;
     - 0 F/B length-rule breaks;
     - every exempt run at -30 dB or better.
  3. Median links at most 167 and median nets at most 110: the batch's 159/105 plus 5 %, as room for the rule.
  4. Timing guard against the batch's same seed: no lane-match or pair_skew row newly fails or gets more than 5 ps
     worse.
  5. The batch's targets (U1405.14, U1404.14, U303.14, AIN3) are joined on at least 2 of 3 seeds.
  - If only 3 fails, seeds 7-9 run before the ruling.
- **Who:** agent 25 combines the E16 and E19 patches in a scratch tree after REF_MON is settled.

## 2026-12-19 17:59 - E16 v10: tests 1-2 equal; test 3's neck is a same-net graze (step 6, a general repair); test 4 needs C1437.1; test 5's pass rule

Agent 24. e16_local_v10.patch (ada0e294; localplan 265c8ea2).
- **Tests 1 and 2:** p1e and p2e: "items: A 14149, B 14149 only in A: 0 items; only in B: 0 items".

**Test 3** (p3e, v10 plus the dogleg). Every result is as p3c:
- locality 0 violations; (c) PASS; pairgap 0;
- 475 MISMATCH rows above the floor, 456 of them +3V3 re-lays by rail_pass and plan_and_route that containment
  stops;
- **(b):** 1 new item, connection_width 0.1146 mm at U412.16 (+3V3_RF B.Cu).
- **Cause:** route_power's track ended on a plan_and_route via. gen/tidy.py:569 removed the via as dangling, and
  the track was left joining U412.16, its own net, by a 0.03 mm graze of the pad's corner. All copper within 1.5 mm
  is new, so this is rule (ii).
- **Ruled:** a same-net graze neck, the step-6 class. The fix is general: a gated graze repair after tidy
  (DRONECHIRP_GRAZE_REPAIR), assigned to agent 25 as step 6 part 1. Test 3's (b) passes once the repair, applied to
  p3e's board, removes the item and worsens nothing.

**Test 4** (p4e, v10 plus the site D patches):
- locality 0 violations; (c) PASS (+3V3_RF 2 -> 1, DLY_OUT whole); pairgap 0, with e14e's OUT0/OUT3 run gone;
- DCLK_DECL 7.16 mm with 0 vias; the 5 GHz path 1.75 mm;
- **(b):** 1 new item: a held +3V3 F.Cu run cut at box 0's edge, 0.305 mm from a new via. Rule (i): box 0 grows
  once (cfg t4v10_siteD_g1.json e668a0be); p4f re-runs it.
- **Missed: C1437.1 is not joined.** Site D's RF-A-2 jumper is walled in by the held DLY_OUT lane's vias. Site D's
  join assumed re-laid lanes.
- **Ruled:** lanes stay held whole. The site D patches are now agent 24's to fix in a copy (agent 23 is done). The
  cause is found first, then a data-only fix with lane_guard and reach checks.

**Test 5** (site D plus E17, flags on, under containment; cfg t5_siteD_e17.json):
- **Prerequisites:** p1f and p2f (the E17-installed code, flags off) equal to the base, and C1437.1's fix in.
- **Boxes:** site D, the four corridor boxes, U1419's box, and box 0's growth. SMP_FBPG and ISNS_SMP are released.
- **Plan rule:**
  - (a) 0 violations, 0 changed or gone, 0 new outside; LEFT DANGLING only the 2 stale hook +3V3 pieces;
  - (b) 0 new, with rules (i)/(ii) once each;
  - (c) 0 newly in pieces, except SMP_FBPG with at most 1 router join;
  - (d) four.py as the base; (e) no new blocker; no corridor refused by held copper;
  - pairgap 0; all 20 lanes held whole;
  - E14's targets including C1437.1, where a miss is a FAIL.
- **Routed rule, seeds 4-6, against the batch's same seed:**
  - route_drc_gate 0 on every seed;
  - Q2 lane 1's In2 within 10 mm of E11's 84.2 mm, and its lane match passing after tuning, on at least 2 of 3;
  - LOOP1 vias at most E11's and pair_skew passing, on at least 2 of 3;
  - SQ_N's R181.2 joined on at least 2 of 3;
  - no timing row newly failing or more than 5 ps worse;
  - pairgap: no new run;
  - SMP_FBPG at most 26.6 mm on every seed;
  - E14's targets joined after routing, and AIN3 on at least 2 of 3;
  - median links at most 159 and nets at most 105. If only this fails, seeds 7-9 run before the ruling.

## 2026-12-19 18:36 - Test 4's box growth dropped ((c) worse); C1437.1's via moved 0.10 mm west; test 5 starts with box 0 only

Agent 24.
- **The E17-installed code (loce17: v10 + aa737ef0 + 09c9fffe, flags off):** p1f and p2f are both equal to the base
  (14149, 0 diffs).
- **p4f (test 4 with box 0 grown once):**
  - (b) PASS.
  - (c) FAIL, +3V3 4 -> 5. The growth cut +3V3's F.Cu hop at the new edge (x 79.775), and no pass re-laid the leg
    from the cut end to the via. The piece C732.1/C733.1/C901.1/U711.6/U901.1 is left on its own.
- **Ruled:**
  - The growth is dropped, and there is no second geometry.
  - Test 4's (b) item is a same-net graze: a cut end overlapping a re-laid via by 0.02 mm. It goes to the graze
    repair (agent 25) under test 3's condition.
  - Tests 4 (final run p4h) and 5 use box 0 only.
- **C1437.1:**
  - Its in-pad via was refused by the held PPS_GPSDO In5 lane (0.30 mm away; it needs 0.385).
  - RF-A-2's fill is one island holding both vias, and it reaches the main piece through near_pass's In4 link.
  - **Fix accepted** (e14_siteD_c1437_via.patch 83ce0742, a copy of gen2 with a note): the via 0.10 mm west.
    - Clearances: PPS_GPSDO 0.175 mm, TP_CLK_R 0.174 mm, against the 0.16 rule.
    - The via's edge overhangs the pad by 0.05 mm; it is filled and capped.
    - p4g shows 0 refused.
- **The containment limitation p4f found:** a cut net's inside part comes back only if some pass revisits it. A
  final rejoin step inside the boxes for box-crossing nets left with more pieces than the base is the v11 design,
  after test 5.
- **Test 5 starts:** box 0 only, the C1437.1 fix, flags on, then seeds 4-6. The pipeline (judge5) was checked on the
  batch's own seeds: 106/161, 105/159 and 103/154, Q2 141.61 mm, and LOOP1, SQ_N and SMP_FBPG all as known.

## 2026-12-19 19:15 - REF_MON lays under the fast gap if laid before OUT0; the tracer's via join fixed; graze repair accepted (narrowed); step 6 part 2 assigned

**REF_MON** (agent 25; E19_DESIGN.md section 11.5).
- It is refused at every budget (1.2, 2.4 and 4.8 M steps). Its +1-polarity searches empty their heaps, so there is
  no path, not a budget limit.
- A tube search round the flag-off centreline stops next to OUT0_N on In5: that line passes 0.540 mm from OUT0_N,
  but the rasterised grown cells and diagonal steps make the effective gap about 0.57 mm.
- **Laid before OUT0, REF_MON lays in 9 s:**
  - 103.9 mm, 3 via pairs, against 104.6 flag-off;
  - OUT0 lays 77.5 mm, 2 via pairs;
  - DLY_OUT goes back to exactly its flag-off lane;
  - 20 laid, pairgap 0.
- **Ruled:** a "fast_gap_order" in gen/lanes.json, read only with the flag on (E19 v3).

**The tracer** (sim/extract_rf.NetGraph, shared by both repos).
- **The bug:** a via was joined only to the first track touching it on each layer, a "break" in the via loop. This
  is the cause of P2C_CLK's "no copper" in the flag-on table.
- **I fixed it:** build/rc3/a24s/vt/extract_rf_via_join.patch (20153e87).
- **On the pod's R1 release** (vt/r1_a.txt against r1_b.txt), three legs shorten by 0.25-0.32 mm:
  - TX clock lane 1 P 228.5 -> 227.0 ps, skew +0.1 -> -1.4 ps (limit 5.3);
  - loop line lane 1 P 114.3 -> 112.4 ps, skew -1.1 -> -3.0 ps (limit 5.3);
  - P2C_CLK both legs -1.9 ps;
  - lane match 0.3 -> 0.4 ps (limit 5.0);
  - all 26 rows PASS as before.
- **On batch s6**, four rows move 0.7-4.0 ps (DLY_OUT N -4.0, RX1 N -1.4, P2C_CLK P -0.7). The 9 rows already over
  their limits stay.
- **Ruled:**
  - The fix is correct: the copper does join there.
  - It installs in both repos at the next ECP5 bundle, with a fresh identity base, because gen/tune.py matches legs
    with it.
  - R1's corrected figures are recorded here. The frozen release folder keeps its own.

**Graze repair** (agent 25, step 6 part 1; graze_repair_draft.patch cd85d7d8; DRONECHIRP_GRAZE_REPAIR).
- It detects grazes by sampling the pad or via outline against the net's track copper, matching KiCad: U412.16
  0.1146, C1088.1 0.0473.
- It repairs with a clearance-checked stub of the joint's width.
- **Flag off:** identical (14149 = 14149).
- **On p3e:** 87 stubs, and U412.16 goes from 0.1146 to 0.2043. Gate 4 + 4 -> 1 + 4, 0 new, so **test 3's (b)
  PASSES with the repair.** DRC connection_width 8 -> 5, with unconnected and dangling unchanged per net.
- **On e13i and s6:** it clears C298 and C1088. It leaves the GND EP-tie neck, a different class (track to track).
- **Ruled:**
  - Accepted, but repairing only a neck under 0.15 mm (any net), or under half the joint width (non-fast nets).
  - It found 84-87 grazes a board, mostly about 0.9 w; stubs on fast pads are unneeded copper.
- **Step 6 part 2:** U103's EP-tie GND neck (the named one) is to be fixed in the planned ties' geometry, gated
  (agent 25).

## 2026-12-19 19:37 - E16 test 5's plan (site D + E17 under containment) fails (a), (c) and E14; each cause found; v11's scope

Agent 24, p5a (out/checks_p5a.txt, check4_p5a.txt, out/blk/).
- **Pass:**
  - prerequisites (p1f, p2f equal);
  - (d) four.py; pairgap 0;
  - 20 lanes held whole;
  - corrbox: all 4 corridors refuse nothing;
  - held items 0 changed and 0 gone; STALE 0.
- **SQ:** SQ2_P 5.0 -> 3.2 mm (1 via). SQ_P 13.2 -> 13.5 mm and SQ_N 11.0 -> 11.1 mm. No SQ pairgap run.
- **E17:** all 4 corridors held (plan 1, power 1). SMP_FBPG is 4.1 mm in the plan; the base's ring was 98.7 mm.

**(a) FAIL on three items:**
1. **An In6 antipad of the held SQ_N via grew from 0.8 to its 0.9 target.** Its limiting copper, SQ2_P's B leg, was
   released.
   - **Ruled:** antipads are derived from copper like fills. A change is allowed only toward the target, and it is
     listed.
2. **_widen's sideways shift (routes.py 4891) moved two new +2V5_CML tracks past box edges, bypassing guard 1.**
   - **Ruled:** a real gap, fixed in v11.
3. **REF_FILTA's cut escape stub was left dangling.** The base's tidy trims it the same way. v11's rejoin must bring
   it to 0.

**(b):** the same +3V3 graze as test 4. It falls under the graze-repair condition.

**(c) FAIL:**
- **HEAT3_S4 is walled in box 1 by the Q2 corridor hold.**
  - **Ruled:** a heater string must be whole in the plan, and no router join is accepted.
  - A crossing on a layer the pair does not use there, as a corridor gap or a planned crossing.
- **+2V5_SMP 2 -> 3:** the released ISNS_SMP's new route walls U1420.8/.9.
  - **Ruled:** released nets are laid after the power passes in their box.
- **The E14 target miss, +3V3_RF in 2 pieces:** a held fragment of the In4 spine in the 0.89 mm gap between boxes 0
  and 1 was cut at both ends, and no pass could cross it.
  - **Ruled:** the bridge-piece rule. A held cut piece with at least 2 cut ends and no pad or pour is not held; its
    strip joins the region.

**(e):** the corridor groups are judged by corrbox (clear). INJ1's new +2V5_SMP blocker in box 0 is judged on the
routed seeds' INJ1 timing rows.

**v11 =**
- the rejoin step;
- the bridge-piece rule;
- the _widen guard;
- released nets after power;
- HEAT3_S4's crossing (an E17 table change; agent 24 now owns E17's table).

Tests 1 and 2 pass on v11's md5 before test 5 re-runs. The routed seeds of this test 5 run are finished and judged as
written, for E17's effect on Q2, LOOP1 and SQ_N.

## 2026-12-19 20:15 - E19 v3, graze repair v2 and the P26 tie join accepted; the ECP5's paddle vias are short (EP_VIAS4 never switched on): E20

**Agent 25's three patches, each with a flag that defaults off and flag-off identity shown by diff:**
- **E19 v3** (e19_fast_gap_v3.patch eb0e7a13): fast_gap_order in lanes.json, read only with the flag on.
- **Graze repair v2** (graze_repair_v2.patch c16e5a54). It repairs a neck under 0.15 mm on any net, or under w/2 on
  non-fast nets.
  - In scope: 9, 6 and 6 joints on p3e, e13i and s6.
  - U412.16, C298 and C1088 are cleared. DRC is no worse.
- **The P26 tie join** (ept/patches/p26_tie_join_draft.patch 85d28cd1, DRONECHIRP_P26_TIE_JOIN).
  - The named GND neck is U103's four P26 B.Cu ties meeting at a bare point. U103's EP is F-only and has no via.
  - With the join, each pin's ground pads are tied pad to pad, and the neck is gone on p3e, e13i and s6.
  - With graze repair as well, there are 0 counted gate items on all three boards.

**Found: the ECP5's paddle vias are short.**
- Audited by build/rc3/a24s/e20/epall_coord.py on e13i: every GND exposed pad over 1 mm2 and the vias inside it.
  - U103 (ADCLK944, the 5 GHz fan-out) has 0 vias.
  - One via each: U1401, U1403/U201/U301/U710/U810, U104, U1404/U203/U303, U1204/U1407.
  - The TPS7A94s have 2-3. The LM76005 bucks have 21 (buck_ep_vias).
- The pod's R1 has 4 under every clock and RF part.
- **Cause:** routes.py:3957 takes ep_vias(four=) from DRONECHIRP_EP_VIAS4, and no ECP5 build sets it. So the
  2026-12-01 rule (four ground vias under every exposed pad that can take them; U201/U301 excepted for their
  thermistors) was never applied there. Its copper-rules check already fails ep_vias (HANDOFF_ROUTING 3659, 3793).
- **E20 (agent 25), offline first:**
  - EP_VIAS4 on;
  - a same-net exemption in ep_vias' via ban (a GND via beside a GND pad, filled and capped);
  - epaudit.py;
  - the result on e13i and a ripple estimate (E16 boxes per EP, or a full re-plan campaign).
- **A release item for the ECP5.** The pod's R1 is unaffected.

## 2026-12-19 20:38 - E16 test 5's routed seeds (on p5a's v10 plan): FAIL as written; E17 fixes LOOP1 and SMP_FBPG, Q2 only partly; timing corridors become general

Agent 24, judge5 (e16/out/judge5.txt). Seeds 4-6, judged against the rule set before they ran.

**Pass:**
- route_drc_gate 0 on every seed;
- **LOOP1:** 1/1 vias, pair_skew PASS on all three, where the batch fails at -52 to -73 ps;
- **SMP_FBPG:** 16.4 mm on all three, against the 98.7 mm ring and the 26.6 mm cap;
- AIN3 joined 3/3;
- medians 159/105, equal to the batch;
- REF_MON, OUT3 and DLY_OUT whole.

**Fail:**
- **Q2 lane 1:** In2 106.5 mm (batch 141.6, E11 84.2), 4/2 vias, lane match about 100 ps.
- **SQ_N:** R181.2 joined on s4 only (the batch on none). SQ_P is worse: 28.9 mm with 3 vias, against 19.6 mm with
  1.
- **INJ1** newly fails and is unjoined on all three. Site D's +2V5_SMP re-lay in box 0 sits on its path.
- **INJ0** is 9-20 ps worse.
- **pairgap:** Q2/RX2 on In2 grows 1.6 -> 7.55 mm. RX1/TX1 on F has a new 2.70 mm run on s6.
- **The E14 +3V3_RF targets** fail through the plan's split, which v11's bridge rule fixes.
- **HEAT3_S4** is in pieces, which v11's crossing fixes.

**Ruled:**
1. **Timing corridors become general:**
   - Every timing net (Q0/Q2, LOOP0/1, SQ_P/N, CLK_SM, INJ0/1) that crosses a box gets a corridor inside that box,
     generated automatically from the reference routed path (E11 s4, else the batch's s4).
   - The four hand-made corridors stay. No hand-picked additions.
   - This answers INJ1 and the next box alike.
2. **Q2:** a corridor gives room, not the route. A diagnosis comes first, offline: where and why the routed legs leave
   the corridor, and why P has 4 vias. If the router ignores free room, Q2 needs a planned lane or a preference
   cost, which I will choose after the report.
3. **A released net's base copper must lie inside the boxes.** The import checks this. Box 5 grows to x 59.5 under
   that rule; it is not a growth for a defect.
4. **BRIDGE_MAX 2.5 mm** (localplan fa739eeb) is accepted.
5. **pairgap from now on is e19/pairgap.py** (7e4a4547), with the SerDes field exemption. Q2 hugging RX2 is what
   E19's router gap is for.

**The re-run comes after:** tests 1 and 2 pass on v11's final md5, the generated corridors are in, and the Q2
diagnosis is reported. The pass rule is unchanged.

## 2026-12-19 20:43 - E20: paddle vias offline. Four + same-net goes to the next full re-plan; a no-ripple top-up (E20b) now

Agent 25. e20/patches/e20_ep_samenet_v2.patch (8f29cfc8, gen/routing.py only, DRONECHIRP_EP_SAMENET, default off;
flag-off identity by diff). epaudit.py.

**Totals on e13i** (truncated diagnostic plan runs): 232 paddle vias today; 279 with four; 286 with four plus
same-net.

| Part | today | four + same-net |
|---|---|---|
| U103 | 0 | 4 |
| U104, U1401, U1405 | 1 | 4 |
| U105 | 7 | 9 |
| TPS7A94s | 2 | 4 |
| U1404, U1407, U303, U710 | 1 | 4 |

- **Short of four:**
  - U810, U203, U1204 and U1403, at 2-3: parts on the other side are in the way.
  - J1501's shield tab.
- **A latent defect:** EP_VIAS4 alone lays U810's via onto G1_VT's B.Cu track (a short), because ep_vias only tests
  the ban grid.
- **Ripple:**
  - 103 new vias; 57 meet nothing.
  - 7 paddles' vias land on planned lanes: RX2, REF_MON, OUT0, PMCU and G1_MUX.
  - 11 cut supplies or signals.
  - 22 merged boxes, covering 475 mm2.
  - So it is not workable under E16, which holds lanes whole. It belongs in a full re-plan, where ep_vias runs before
    the lanes and rails.

**Ruled:**
- **Four + same-net** goes in the next full re-plan campaign. The other-net test applies whenever four or samenet is
  on, which closes the latent short.
- **E20b, the top-up:** a final pass after routing, beside the graze repair. It adds GND vias inside short paddles
  at the router's margins and moves no copper.
  - Flag DRONECHIRP_EP_TOPUP. The offline estimate on e13i adds 44 of the 76 missing.
  - Reported per part, with DRC and gatecmp no worse.
- **J1501's shield tab** is exempt (a connector tab).
- **U810, U203, U1204 and U1403** are accepted at 2-3 for now: above rules_check's minimum of 2, and the NB7V52Ms
  U201/U301 run on 1 by rule. They go on the next re-plan's placement list.
- **The pod's R1** (U107 at 2, the FL side pads at 1 plus plated holes) stands on its as-laid EM runs.

## 2026-12-19 20:49 - Q2's diagnosis: CLK_SM's coupled stage takes Q2's free column, and Q2's coupled search never starts. Q2 becomes a planned lane

Agent 24, e16/q2diag.py (out/q2diag_s4..6.txt).
- **Q2's routed legs barely use the corridor:** on In2, P is 0.69 mm on and 105.8 off.
- **The corridor's west column holds routed CLK_SM on every seed.**
  - The corridor is lifted at the plan's end.
  - The router's coupled stage then lays CLK_SM, a 37.5 mm centreline, straight down the free column, before Q2.
  - In E11 s4, CLK_SM wasn't coupled, so Q2 got its 84.24 mm.
  - The batch couples CLK_SM, so Q2 runs 141.4 mm, and CLK_SM_N runs 11.60 mm at 0.218 mm beside it (-30.9 dB).
- **P's two extra vias** hop CLK_SM's In2 column on F. N goes round CLK_SM's south end, so it is 113.8 mm.
- **Q2's coupled search never starts:** "no centreline (0 steps, the ends not joined ...)" on E11 s4, batch s4 and
  every t5 seed.
  - Q2 is routed as two single-ended searches, P first.
  - A corridor gives room but no preference, and an earlier stage takes the room.

**Ruled:**
- **Q2 lane 1 becomes a planned lane** (lanes.json), with agent 23's option (a) geometry (0.5 mm from RX2), laid in
  the lanes stage.
  - Under containment, Q2's two nets are released and the boxes cover the whole lane.
  - The hand-made Q2 corridor is retired.
  - If Q0 drifts across seeds, Q0 becomes a lane too, so the lane match is set by design.
- **The "0 steps" start failure in pairs.py** is recorded as a defect, to be root-caused later with a DEBUG run. The
  lane makes Q2 independent of it.

**Also ruled:**
- Release coverage (localplan 4a302d08) is accepted. Box 3 grows to y0 179.2 for SQ2_P.
- SMP_FBPG goes in release_drop with E17's reason; outcmp lists its removed ring as an intended removal.
- Generated corridors (e16/gencorr.py, timing_corridors 815a38d5): 7 made from E11 s4. GEN INJ1 box 0 refuses exactly
  the +2V5_SMP copper that broke INJ1.
- **pairgap (e19) on the t5 seeds:** 10.8-13.4 mm under 0.5 mm, against the batch's 23-35. s6's RX1/TX1 F run (2.70
  mm, -35.0 dB, outside the SerDes field) is new and stays a FAIL.
- **v11's test 1 on fa739eeb** (p1g): equal to ff206d00. p1h runs on the final localplan.

## 2026-12-19 21:11 - E20b (paddle-via top-up) accepted; graze v2 + P26 tie join + top-up clear every counted gate item offline

Agent 25.
- **e20_ep_samenet_v3 (f36ff0f2):** the other-net test runs when four or samenet is on.
- **E20b** (e20b_ep_topup.patch e06c2236; e20b_ep_topup_after_graze.patch f022c9b1; gen/eptopup.py 97d86fed;
  DRONECHIRP_EP_TOPUP, default off, flag-off identity by diff).
  - A final pass in tidy adds GND vias inside each short paddle at the router's margins. It moves no copper.
  - A TOUCH rule keeps a via land off a GND pad's edge, which closed four new necks found against the tie join.
- **Offline:** e13i and p3e get 44 vias (paddle vias 293 -> 337; pads at the rule 29 -> 48 of 56); s6 gets 40.

| Part | before -> after |
|---|---|
| U103 | 0 -> 4 (s6 3) |
| U1401 | 1 -> 4 |
| U104 | 1 -> 3 |
| U1403, U710 | 1 -> 4 |
| U303, U1405 | -> 4 |
| U1404 | 1 -> 3 |
| U810, U203 | stay at 1 (no room at the router's margins) |

- **With graze v2 and the P26 tie join:** 0 counted gate items (only the 4 zone items) on p3e, e13i and s6, and
  per-net unconnected and dangling unchanged.
- **Ruled:**
  - Accepted. The three go on together.
  - U810 and U203 wait for the re-plan's four + same-net, on the placement list.
- **Next for agent 25:**
  1. All its accepted patches stacked as one series on 0207c6e with a flag-off identity build. This is the code half
     of the next ECP5 install; E16 v11 and E17 join it once final.
  2. pairs.py's "0 steps" start failure, root-caused.

## 2026-12-19 21:28 - The Q2 path lane accepted; the release order is changing back and forth, so v11b's reserve comes with minimal release and a stop rule

Agent 24.

**The Q2 path lane:**
- A new "path" lane kind (routes._lane_path) lays a lanes.json lane exactly as drawn, or refuses it and names the
  blockers.
- **Geometry** (e16/lanegeom.py, gen11/q2lane.json):
  - agent 23's option (a) inside the old corridor box (0.5 mm from RX2);
  - E11 s4's legs elsewhere, with P straight down x 42.25 to stay inside box 0.
- **Offline:** P 631.7 ps, N 631.8 ps; P 84.57 mm on In2 (E11 84.2); vias 2/4 (N's B.Cu crossover).
- Lane match before tune needs about 270 ps added to TX1. t5 s4's 101 ps came from Q2 growing after tune, which a
  fixed lane can't do.
- Q0 is 302.6 ps on every board, so it stays routed.
- **Tables:** lanes.json 4a84de7e (sd11 only); timing_corridors 8b0215a2 (Q2's corridor retired; 8 generated).
- **Boxes:** cfg t5_v11q adds boxes [6]-[12] to cover the lane. The staircase releases 29 base items rather than 51.
- **Accepted.** N's extra vias go to the release EM check.

**The release order is changing back and forth:**
- Releasing first split +2V5_SMP (p5a). Releasing after the power passes (v11) splits ISNS_SMP and SQ2_P (p5e).
  - ISNS_SMP: a GND track the base never lays, plus +2V5_SMP's new way west, box in U1420.10.
  - SQ2_P: walled in by HEAT3_S4, which now routes inside box 3, grown for release coverage.
- **Hole count against the base:** p5a has 4 broken nets and 1 piece of copper outside; p5e has 2 broken nets
  (ISNS_SMP, SQ2_P) and nothing outside. That is progress, but one hole was traded for another.

**Ruled:**
- **v11b: a released net's base copper inside the boxes within 1 mm of its own pads is reserved** for other nets
  through the power and plan passes. It is lifted for its own replay, by railplan's crossing lift. Nets in
  release_drop and moved pads are excluded.
- **Minimal release:** every released net states why the change needs it. One that doesn't is held, not released.
- **Stop rule:**
  - Every test 5 plan dev run reports its hole count by name.
  - v11b must reach 0 broken nets without adding any.
  - If it only trades holes, there are no more order mechanisms. Test 5 re-runs as is, and site D is either
    narrowed or moved into the full re-plan campaign that E20's four-via pattern needs anyway.
- **The pairs.py "0 steps" start failure:**
  - Q2 on E11, the batch and t5; OSCin on all three; CLK_SM on E11; LOOP1 and G0_INJ on the batch; G0_INJ on t5.
  - All log "polarity -1".
  - Root cause goes to agent 25, after the stack identity.

## 2026-12-19 21:47 - v11b's code is in; minimal release drops ISNS_SMP

Agent 24.
- **v11b** (localplan c366964e, railplan 1140536a, routes sd11 369b2457 / loc11 7b8d78cd; routing unchanged at
  cfeb6eab):
  - localplan.reserves() registers each released net's base copper inside the boxes and within 1 mm of its pads as
    a crossing entry, lifted when that net's replay starts.
  - **Excluded:** release_drop nets, moved pads, and any piece that meets the change's own new copper (accepted: that
    meeting is why the net is released).
  - A reserve lifts where its nets are already whole (accepted).
- **Minimal release** (e16/relreason.py):
  - ISNS_SMP meets nothing of the change, and its 20 base items lie inside box 5, so it is held, not released.
  - SQ2_P stays released: the HEAT3_S4 crossing passes 0.075 mm from its U101.8 fan-out via.
  - The cfg (t5_v11bdev.json 0af5d602) states a reason for every release.
- **The two +3V3 dangling pieces** are in the base and connect through the +3V3_RF pour. They are not holes.
- **p5f** died on a KeyError (lane["corridor"] on the path lane) before any lane check. The fix is in v11b.
- **Running:**
  - p5g, the ruled cfg: the Q2 lane's first check and the hole count.
  - p5h, a diagnosis with ISNS_SMP still released.

## 2026-12-19 22:13 - p5g refused the Q2 lane (it runs into rev B's planned Q2 start); v11b's first router-level count trades holes

Agent 24.

**The Q2 lane is refused** (runs/p5j/log.txt:200). The refusal now names every blocker (routes sd11 b6eb8007,
logging only).
- What blocks it is revb_plan.clocks()' planned Q2 start, laid before the lanes stage: Q2's own In2 north start, the
  Q2_GND via at (42.05, 65.26), and the +3V3_RF corner vias.
- lanechk had counted these as "in a box". e16/lanepre.py now checks a lane against copper laid before the lanes
  stage.
- **Ruled: lane v2.**
  - When a path lane carries a pair, revb's planned start for that pair is not laid (the lane replaces it).
  - _lane_path reuses a same-net via at its via spot.
  - N's stair goes into the drawing for zero skew. P In2 is about 86.3 mm.
  - Pass: lanepre 0, lanechk in-box only, laid in a dev run.

**v11b at the router level:**
- **p5g (the ruled cfg):** SQ2_P, ISNS_SMP (held), HEAT3_S4, +3V3_PLL and REF_FILTA are whole; nothing is outside.
  But +2V5_SMP is newly split, base 3 plan pieces against 4: held ISNS_SMP walls off U1420.8/.9, as in p5a.
- **p5h** (a diagnosis with ISNS_SMP released): +2V5_SMP is whole, but SMP_FBPG splits.
- **Ruled:**
  - The stop rule is decided on the KiCad hole count, because +2V5_SMP is a rail already in 3 plan pieces in the
    base, and a pour may join U1420.8/.9.
  - If it is a KiCad-level hole, the stop rule fires: no more order mechanisms. Test 5's combination (site D + E17's
    releases + the Q2 lane) goes to the full re-plan campaign with E20's four-via pattern. Containment keeps tests
    1-4's changes.
  - No new mechanism for +2V5_SMP or SMP_FBPG either way.

## 2026-12-19 22:24 - The stop rule fires: test 5's combination leaves containment for a full re-plan campaign (E21); the Q2 lane v2 is accepted

Agent 24's KiCad hole counts (e16/out/holes_p5g.txt, holes_p5h.txt; route_kicad_pieces against ff206d00):

| | base | p5g (ruled cfg) | p5h (diagnosis) |
|---|---|---|---|
| nets in pieces / links | 417 / 755 | 416 / 752 | 417 / 751 |
| broken nets | - | 1: +2V5_SMP 2 -> 3 (U1420.8/.9) | 1: SMP_FBPG 0 -> 1 |
| better than the base | - | +3V3_RF, GND, REF_FILTA | +3V3, +3V3_RF, GND, REF_FILTA |
| outside the boxes | - | 0 | 0 |

- Both runs end with fewer pieces than the base overall. But each trades the closed holes (SQ2_P, ISNS_SMP) for a
  new one in the U1419/U1420 corner.
- **That is the trade the stop rule was set for**, so it fires as written:
  - no further order mechanisms;
  - no containment re-run of test 5.

**Ruled:**
- **E16 containment keeps tests 1-4 as its proof** (identity, the dogleg, site D alone). Its code installs, gated,
  as the tool for small changes after the next full plan.
- **The Q2 path lane v2 is accepted:**
  - revb_copper skips a pair that a path lane carries;
  - _lane_path reuses same-net vias;
  - N's stair is drawn in;
  - pair_skew -0.0 ps; P In2 86.46 mm; lanepre 0;
  - routes sd11 627d4e10, loc11 6ae9327e; q2lane_v2.json 8b671601.
  - p5k is its laid check.
- **E21, a full re-plan campaign:**
  - 0207c6e plus one full series, with every accepted flag on: site D, E17, the Q2 lane, E19, E20 four + same-net,
    graze repair, the P26 tie join, the E20b top-up and the tracer fix. Control: batch e12 s4-s6.
  - The pass rule (judge21) is drafted from judge5 and approved before any seed runs. It covers the plan (lanes,
    paddle vias), routed quality (gate, medians), timing (LOOP1, Q2, lane match after tune, INJ, SQ_N, SMP_FBPG),
    E14's targets, pairgap and the E6 legs.
  - A failure is bisected by flags. The rule is not re-cut.
- **Order:**
  1. p5k;
  2. tests 1 and 2 on the final md5;
  3. the gated patches;
  4. agent 25's full series and identity build;
  5. judge21 approved;
  6. E21's seeds.

## 2026-12-19 22:26 - Agent 25's stack has flag-off identity; the pairs.py "0 steps" failure is a closed channel, not the start code

Agent 25.

**The stack** (e20/stack, ECP5 0207c6e plus E19 v3, graze v2, the P26 tie join, E20 v3 and E20b after graze):
- stack_series.patch 98ffa705. Every patch applies plainly.
- A flag-off plan build gives 14149 = 14149 against e13i (e20/out/cmp_stack_off_vs_e13i.txt).
- **Overlap with E16 v11** (e20/out/ovl/):
  - one real conflict: _lane_path and fast_gap_order inserted at one spot, so keep both;
  - revb_copper: the P26 block, then site D's u1405_vpos;
  - the rest is adjacent and merges cleanly, or is disjoint.

**"0 steps"** (a park at the coupled pass via DRONECHIRP_PAIR_SERVER, which reproduces batch s4 lines 770-784, plus
e20/psrv_diag.py):
- The cost-to-go field from end B never reaches any start state, so the ends lie in separate regions of the pair
  grid. Hundreds of start states pass the start tests, all unreached.
- **Polarity is ruled out:** only G0_INJ is twisted.

| Pair | Cause | Ruled |
|---|---|---|
| Q2 | planned copper of many nets round U103 | the planned path lane |
| LOOP1 | rail-pass copper (HEAT4_S3, +3V3 stub) | E17's corridor already fixes it |
| G0_INJ | the +2V5_CML In4 jumper's CML-W via at (25.10, 53.70) | an E21 full-plan corridor, once agent 24 confirms the IN4 JUMPER stage honours corridors |
| OSCin | its ROUTE_PAIRS entry is F-only, from a 0.1 mm sliver; cannot couple | out of the coupled pass in E21's data (legs whole, +0.7 ps) |
| CLK_SM | only the In2-rule tries fail | nothing to do |

- **Also ruled:**
  - The log's wording changes to "ends apart on the pair grid", with the walls named by net. It joins the series,
    with boards identical.
  - No general soft-wall retry.
- **Next: agent 25 builds E21's full series.** Its stack, then agent 24's final gated patches (merged 3-way), the
  tracer fix and the log change, all with identity on e13i. Site D's placement patches go last, because they cannot
  be flag-off identical.

## 2026-12-19 22:31 - The Q2 lane v2 is refused at revb's own Q2_N via spot; the via waiver is accepted; a silent skip of a corridor must log

Agent 24.

**p5k refused the lane:** "the via spot (42.83, 64.84): a no-via cell (a drill's or pad's keep)".
- **Cause:** the grid's pad via keep is net-blind (routing.py:314, 0.385 mm). Rev B's own Q2_N via sits 0.33 mm from
  its own pad R113.2, as on every batch board. revb_copper checks its planned vias against other nets' copper
  exactly, never against that grid.
- **Ruled (accepted):** a lane via on revb's left-out via spot gets revb's exact planned-via test.
  - The keep is waived only where the lane's own pads alone explain it. Any other keep refuses the via and is named.
  - The list is empty with no path lane, so flag-off identity rides on tests 1 and 2.
  - routes sd11 35752053, loc11 43062ba7.
- **p5l** is running.

**The IN4 JUMPER stage honours timing corridors** (corridors_hold stamps every class grid, the via classes included;
railplan._jumper/_leg search those grids).
- But a corridor that fails a condition (flag off, pass not listed, anchors moved) is skipped silently. **Ruled:**
  corridors_hold logs held or not-held, with the reason, per corridor per pass.
- **judge21 requires:**
  - every corridor held on every seed;
  - no "IN4 JUMPER ... NOT LAID";
  - the +2V5_CML spine joined, since a G0_INJ corridor can wall in CML-W.

**LANE GUARD's "4160 In4 cells already a rail's pour" over the In5 lanes** is E18 seen from the plan side. judge21
reports it per lane against the batch. E18 stays a release item.

## 2026-12-19 22:47 - The Q2 path lane is laid (p5m); corridor holds are logged; four of judge21's bounds are set before any seed

Agent 24, runs/p5m/log.txt.

**The lane:**
- Line 218: "lane Q2: fixed path laid exactly: Net-(U103-Q2) B.Cu 0.50 F.Cu 3.52 In2.Cu 86.46, 2 vias;
  Net-(U103-Q2_N) B.Cu 1.89 F.Cu 3.58 In2.Cu 84.17, 4 vias".
- Line 219: 1 laid, 0 refused, 20 held whole.
- Its two vias sit on rev B's planned spots, tested as rev B's (line 217).
- p5l had been refused by agent 24's own pad-keep helper, which used its own margin. It now applies the grid's own
  rule.
- **LANE GUARD:** the carve line reads "nothing barred". "Already a rail's pour" is 4160, against the batch s4's
  4155 (E18).

**Corridor logging** (railplan 79609f0e): each corridor logs held or not held, with the reason, per pass. In p5m all
11 corridors and the HEAT3_S4 crossing are held for the power pass.

**Final md5s for tests 1 and 2** (loc11): routes 128caa18, railplan 79609f0e, localplan c366964e, routing cfeb6eab.
sd11's routes is ceb12afe.

**judge21's bounds, set now:**
1. **IN4 JUMPER:** +2V5_CML's jumpers laid and +2V5_CML whole, and no jumper NOT LAID that the batch's same seed laid.
   The batch s4 has 4 NOT LAID.
2. **epaudit:** no SHORT, except U201/U301 at 1, J1501, and U810/U203/U1204/U1403 at least 2. RULE status passes.
3. **Counted gate items:** no more than the batch's same seed; 0 in the repaired classes (a neck under 0.15 mm, under
   w/2 on a non-fast net, U103's EP tie); the rest listed with their causes.
4. **LANE GUARD:** gates on the carve line. The rail-pour count is reported against the batch (E18).

## 2026-12-19 22:54 - judge21, E21's pass rule, is set (with the pairgap clause); E21's corridor table; the G0_INJ corridor

Agent 24. e16/seeds/judge21.py b9c41f50, before the pairgap edit; collect21.sh 23c51866; gateclass.py 601765b4;
epaudit_e20.py 740e19cb.
- It exits 0 PASS, 1 FAIL or 2 INCOMPLETE.
- **Dry run on t5 s4-s6:** INCOMPLETE, because t5 has no corridor hold lines. That is correct: a check with no input
  refuses.
- With --show, 17 criteria fail, as expected for contained test 5.

**The rule, judged on seeds 4-6 against the batch's e12 s4-s6:**
- **Plan:**
  - 21 lanes laid, 0 refused; the LANE GUARD carve line;
  - every table corridor "held" for the power and plan passes;
  - the IN4 jumpers ruled earlier (+2V5_CML laid and whole; none NOT LAID that the batch laid).
- **Routed:**
  - gate 0 on every seed; median links <= 159 and nets <= 105;
  - counted gate items no more than the batch's same seed, with 0 GRAZE-SCOPE and 0 U103-EP-TIE;
  - epaudit: no SHORT beyond the ruled exemptions.
- **Timing:**
  - LOOP1 PASS 3/3;
  - Q2 PASS, with P In2 within 10 mm of 84.2;
  - lane match <= 5.0 ps on 2 of 3;
  - INJ0 and INJ1 joined, and no more than 5 ps worse than the batch;
  - SQ_N R181.2 joined on 2 of 3;
  - SMP_FBPG <= 26.6 mm.
- **E14:** the six +3V3_RF targets 3/3.
- **The E6 legs:** WHOLE, from the legs' own lines. Missing lines give INCOMPLETE.
- **Pairgap (ruled now):**
  - Counted mm below the batch's same seed.
  - In the counted pass, no run above -35 dB on a pair E19's router gap covers. A run on an uncovered pair is no
    worse than the batch's same seed.
  - In the F/B length-rule pass, no worse than the batch's same seed.
  - (The batch's router-made -33.8/-33.9 runs and the SerDes -35.0 run are why.)
- **Unchanged:** E14 3/3, the medians and the lane match. A failure is bisected by flags; the rule is not re-cut.
  judge21's md5 after the pairgap edit is the set rule.

**E21's corridor table:** timing_corridors 8b0215a2 (the hand-made corridors minus Q2, and the 8 GEN corridors kept,
because site D's placement is in E21), plus a G0_INJ corridor.
- The G0_INJ corridor is generated from E11 s4's path, with a one-box cfg round the closure at (25.10, 53.70).
- It gets corrbox on ff206d00 before E21.

## 2026-12-19 23:02 - judge21 db84c45f is the set rule; E21's corridor table 64932173, with G0_INJ held at the pair's width

Agent 24.

**judge21 db84c45f** (e16/seeds/judge21.py) is the set rule.
- Pairgap coverage reads fastgap.GROUPS (21 groups, the same as E19's pairgap) and fastgap_exempt.json.
  - A run is covered unless both its groups are an exempt field's own and its box meets the field rectangle.
  - Covered runs: none above -35 dB, and a table-edge '>' fails.
  - Uncovered runs, and runs in the F/B length-rule pass, must be no worse than the batch's same seed, by groups and
    layer.
- Missing leg lines or pairgap rows give INCOMPLETE (tested).

**The G0_INJ corridor** ("GEN INJ0 box 0", from E11 s4, one-box cfg e21_g0inj_box.json 0dda92d8).
- At E11's track width it does not cover CML-W's via at (25.10, 53.70): it sits 0.50 mm away and refuses only within
  0.46 mm.
- The pair-grid channel between J702.2 and that via is 0.525 mm. A coupled pair needs 0.74 mm.
- **Ruled:** the corridor's G0_INJ track lines are held at the pair's reach (e16/corrpair.py 8a39d000;
  fastgap.PAIR_REACH).
  - It then refuses the CML-W via, 3 +3V3 tracks, a +3V3 via, and 1 GND track with 3 GND vias, all power- or
    plan-pass copper.
  - The jumper search has free drop points 0.8-1.4 mm north.

**E21's table** (gen11/timing_corridors_e21.json 64932173) is 8b0215a2 plus GEN INJ0 box 0.
- All 67 anchors stand on ff206d00, and none is on a site D part.
- **corrbox:**
  - LOOP1 refuses 11 +3V3 B.Cu tracks;
  - SQ_N refuses one +3V3_RF via;
  - GEN INJ1 box 0 refuses one DCLK_DECL track;
  - G0_INJ refuses as above;
  - the rest refuse nothing.
- **A plan pre-check** (loc11 with corridors on, nothing else) reports the CML-W jumper, +2V5_CML whole, the hold
  lines, new pieces and the re-lays, before E21's series is built.

## 2026-12-19 23:22 - Agent 25 paused (owner's pause until Tue 2026-12-22 14:00)

- The pairs log (a), e21/patches/e21a_pairs_apart_log.patch 618f0231, passes plan identity on e13i (14149 = 14149).
  Its coupled-pass comparison (e21/run_ta2.sh) is still to run.
- e21/tree is 0207c6e plus its five patches (98ffa705).
- Also drafted: site D gen2 merged over P26 (970b754d), and the OSCin coupled-pass skip (e587ba56).
- A dry merge of agent 24's v11b patches shows only the ruled conflicts.
- **Its open question, answered here for the resume:** E21 uses the E21 table (gen11/timing_corridors_e21.json
  64932173, patch e21_timing_corridors_v11b 08b8feac), not the t5 table.
- State is in e20/HANDOFF.md.

## 2026-12-19 23:46 - Agent 24 paused; test 1 PASS; E21 pre-check clean except +3V3_PLL; the cleanup deleted e13i/runs by mistake

Agent 24 (e16/out/pause_results.txt, pc21a_result.txt, holes_p5m.txt; E16_HANDOFF.md 07a8d303).
- **Test 1 (p1j) on v11b's final md5:** "items: A 14149, B 14149 only in A: 0 items; only in B: 0 items". PASS.
  Test 2 is not run; its cfg is t2v11b_noboxes.json 7b801db7.
- **E21 pre-check (pc21a, corridors on, nothing else):**
  - The CML-W jumper is laid; its via moved to (23.80, 53.70). +2V5_CML is whole at the KiCad level.
  - All 13 corridors and crossings are held for the power and plan passes.
  - All 16 refused items re-laid. LOOP1's +3V3 and G0_INJ's items stay within 3 mm; +3V3_RF and DCLK_DECL went
    further, both whole.
  - **One net newly in pieces: +3V3_PLL** (R418.1's tap walled in, by DCLK_DECL). This is likely a knock-on of GEN
    INJ1 box 0 refusing DCLK_DECL's base track. To rule on at the resume.
- **p5m (information only):** 1 broken net, +2V5_SMP (2 -> 3). Q2 and Q2_N are whole.
- **The coordinator's error.** The disk cleanup's git clean on build/rc3/a24s/e13 also removed build/rc3/a24s/e13i/runs/,
  because git matched the pathspec by string prefix. That folder held the base plan board ff206d00, on the keep list.
  - Recovery:
    - the owner's unison backup, if restored before the next sync;
    - otherwise p1j's board, which is item-identical to ff206d00 (test 1), or a rebuild with the tracked e13i/run.sh.
  - e9c's ignored files went the same way.

## 2026-12-22 23:34 - The ECP5 is not converging: 59 nets routed on 2026-11-27 are open on every rp18 seed; E21 on hold, E22 finds the cause

- **Measured** (each seed's own drc.json; convergence.tsv has the rows): la10_k2 38/78, 34/74, 39/83 nets/links;
  E11 106/162, 107/166, 112/169; E12 106/161, 105/159, 103/154; test 5 98/151, 105/159, 108/160.
- **The loss is in the first pass:** about 70 in pieces on k2, 134-140 on rp18. Negotiation takes 30-40 off either.
- **Not the parts:** 57 of the 59 nets are walled in at parts that stand where they stood on k2.
- **A likely cause, not yet proved:** 122 IC pins had a fan-out via on k2 s2 and have none on e12 s6 (39 the other way).
  U407 went from 32 fan-out vias to 24. The rail plan lays its copper before the fan-out.
- **Ruling:** E21 waits. It improves timing and spacing, and its rule passes at the batch's own open count. Its patches,
  tables and judge21 db84c45f stay as they are.
- **E22:** five first-pass variants (rails off, lanes off, both, no 1.5 mm ground-via rule, small rail tap vias), the
  rule written before launch in e22/README.md.

## 2026-12-22 23:52 - The ECP5 is parked on a consistent set (the owner); E21 and E22 stop without a result

- **The owner:** stop routing the ECP5, leave it stable, and focus on whether to order the pod.
- **Installed in DroneChirp-ECP5 hardware/:** the frozen rp18 sheets and netlist, E12 seed 6's board (479c58cb) with its
  rules, and min_connection 0.127 in the project. Before this, hardware/ mixed a 6-layer board of 2026-11-26 with rp17
  sheets and the rp18 placement.
- **Checked there:** ERC 0 on 12 sheets; net_check 273 of 273 paths; pin audit, doc_check and parity PASS; DRC 154
  unconnected, 11 violations (7 connection_width, 4 track_dangling), 0 parity.
- **Why E12 s6 and not test 5's s4 (98 nets):** s4 came from uninstalled patches and failed its own rule.
- **E22 was stopped at 23:49 before any first pass ended: no result.** The base-plan rebuild was stopped too; p1j's board
  is item-identical to it.
- **The two added SMAs are the pod's** (2026-12-11, the GNSS splitters; 6 -> 8), not the ECP5's (6 then and now). The
  ECP5's 60 new parts and 61 moves of 2026-12-01 are not ruled out: 35 of the 59 lost nets have one within about 6 mm.
- **Open for the owner:** whether the ECP5 ever gets the on-board GNSS splitters.

## 2026-12-24 17:54 - The rules of 2026-12-22 to 12-24 applied to RC3: order papers, five part numbers, R153, the firmware's rail limits (Claude Opus 5.6)

No copper and no net changed: the board file is the frozen candidate's (md5 20138fa784f4). `docs/NEW_RULES_2026-12-24.md`
has every rule, with its evidence.

- **R153 is ordered as 10 k (C25744), not 1 k** (`gen/parts.py` BOM_SWAP_REF; the sheet still prints 1 k until the next
  netlist). With 10 k against 1 k the bias current of the reference monitor's comparator makes 66 mV of offset (104 mV at
  the data sheet's limit) against a signal of 143-187 mV: too little left. With 10 k on both sides the offset is 0 +-20 mV.
  With no reference the output may chatter: it was not defined before either, and the firmware's count of edges must not
  be read as "present" without the frequency.
- **Five part numbers swapped for the same part or a pin-compatible one that is in stock** (BOM_SWAP): each checked against
  its data sheet and, for the filters, by the as-laid simulation. Row C's stop at p2.5 goes from 50.03 to 49.91 dB, all else moves 0.05 dB or less.
- **Four lines are to be bought and sent in** (B8666, LFCV-1450+, ADL5904, the S0911-46R clips): JLCPCB holds too few.
  `mfg/release_blockers.md` item 1 has the count, the price and the dates.
- **Remarks:** at most 200 characters each. What did not fit is in PANEL_REQUEST.txt and in the questions of the
  production-file check. `tools/check_order_notes.py`, `tools/paste_check.py` and `mfg/stock_check.py` are gates now.
- **The firmware's limits for the two inputs** are SYZYGY's at J1 less the pod's own fuse, ferrite and shunt at full load:
  4.30 V and 3.02 V, not 4.50 and 3.135 V. A carrier at its legal low corner raised a rail fault and, on 5 V, parked the
  synthesizer.
- **A tripped F401 no longer parks the synthesizer.** A11 put U404 and U405 ahead of the fuse so that a trip drops only the
  heaters; the firmware still read +5V behind the fuse as the LDOs' input. On RC3 a lock report from the LMX2572 now
  counts as "its rail is there". Two host tests cover both; the firmware of 2026-12-18 fails them, this one passes all 21173 checks.
- **Not changed, for the next netlist:** U505 has no pin 1 mark on the silk; R153's value on the sheet.
- **2026-12-24 18:12, firmware: a sensor that is cut off in the middle of a read no longer takes the bus with it.** A reset of the
  pMCU alone (watchdog, debugger, a new program) can leave a part holding SDA low; the firmware then only restarted its
  own I2C block, which cannot free the line, and every sensor stayed lost until the power went (the heaters off, which is
  safe). `firmware/src/i2c_clear.h` clocks SCL while SDA is held, nine times at most, then sends START and STOP. Tested on
  a model of a stuck part at every bit of every byte, with three planted faults; not on a chip.
- **`tools/plotted_copper.py`** lays the release's gerbers over the copper that every field solve read from the board
  file: 0 places differ by more than 0.02 mm on six layers. One thing to know: 5420 unused via rings on inner layers are
  not plotted, and the solver's windows draw them. The solves therefore see a little more capacitance at a via than the board has.
- **2026-12-24 18:15, FB401 is ordered as BLM18KG221SN1D (C88980, 0.05 ohm), not BLM18KG601SN1D (0.15 ohm)** (BOM_SWAP_REF, the same
  land). With the real loads in the pin audit (+3V3 0.83 A at most beside the heaters) a carrier at SYZYGY's 3.135 V left
  the PE42540s 2.97 V, under the 3.0 V of their data sheet; the audit had reckoned with 0.35 A and no bead. Now 3.05 V. The
  audit's rails are RC3's since today: +5V from 4.35 V, +3V3 from 3.05 V.
- **2026-12-24 18:34, firmware: the pins' speed.** `hw_stm32.c` never set OSPEEDR for SPI2 and TIM1, so SCK, MOSI and the heaters' PWM ran at
  the reset value: 2 MHz at most, edges of up to 75 ns (10 pF) to 100 ns (50 pF) (DS12232 table 53), with SCK at 8 MHz, a half period of
  62.5 ns. At the worst the LMX2572 and the PE43711s are never programmed. Now speed 1 (15-30 ns), SPI at 4 MHz, and every output that is
  not a static line. `test_pin_modes.py` holds it: 14 failures on the old file, 0 on the new. DroneChirp-ECP5's copy has the same fault.
- **2026-12-24 18:34, firmware: a TMP117 is watched while it runs.** Each of its three registers is read back every 3 s, and its Data_Ready flag.
  A sensor that answers and has stopped measuring would have held its heater on; one whose EEPROM did not take had 192 C for a limit after
  a restart of its own. The first version gave false alarms in the model: a conversion of 250 ms that ends between the look and the reading,
  every time, is never seen. So the reading after a clear flag is left out. Four planted faults, four caught.
- **2026-12-24 18:38, the netlist checks hold every pin that matters.** A loop planted 1654 faults: every exchange of two neighbouring pins and
  every part removed. `net_check` and `pin_audit` missed 204, `doc_check` and `test_netlist.py` hold 29 of those. The rest that change
  the circuit are now in `net_check_config.PINS`, 489 pins typed from the makers' pin tables; it agreed with the netlist at its first run.
- **2026-12-24 19:10, the compiled firmware runs on an emulated chip** (`firmware/emu/`, written today: a Cortex-M0+ and the G071's
  peripherals as the manual describes them, the pins on KiCad's nets). Until now the tests ran the portable sources on the PC and
  never `src/target/`, where today's worst fault sat. The unchanged host tests run on the program. Three faults, all fixed:
  the LOCK LED was written twice a round during "identify" (found by the emulator); after a refused data byte the next one
  stayed in TXDR and would have gone out as the next transfer's register number, and the ADC's one-shot DMA request was taken to come back by itself
  (both found by reading the manual's rules for the model). 41 faults planted in the hardware layer, 41 caught, six of them only after the
  model or a test was made sharper. It is part of `make test`.
- **What it measured:** main loop 1.7 ms after a reset; a round takes up to 3.4 ms (one ADC scan is 3.8 ms, so none is lost); REFCLK is off 11 ms after VIO
  fails; saving the calibration stops everything for 24 ms; the stack takes 552 bytes of 34 kB. Emulated, not measured on a chip.
- **2026-12-24 19:10, two neighbouring jacks are not solved in one window** (rule 476). ANT and UBLOX, 14 mm apart, are two ports of one splitter, and
  OUT A into REF IN, 19 mm, is some 65 dB under the reference by BenchRF's solve of a like pair. No number of ours rests on it.
- **2026-12-24 19:20, a fresh reader's findings on `BRINGUP.md`, the order's papers and today's firmware** (23 points; each one checked against the netlist
  before it was taken). **Taken:** the 3.2 V DC on ANT A and B and a DC block in every step that uses them; RC3's numbers in 1.1, 2.1, 2.2a, 2.3,
  2.6, 2.7, 3.6a, 4.1, 5.4, 6.5, 8.3 and 10.3; the command `dctx.py park`; wires on the test pads; the open via and the lane skew in the order's
  open items; how many parts to buy. **4.1 went further than the reader:** with the detector's own 127 ohm the offset is -28.9 dB, not -26.3.
  **Firmware:** a sensor register read back wrong is read again before the sensor is called failed (a TMP117 sends no checksum, and one lost bit
  put a heater out for 2 s; `t_one_bad_read` failed before and passes now). **Not taken:** a "superseded" line in the old release: the new one replaces it tonight.
- **2026-12-24 19:20, RC3's order does not wait for the Brain-1's lane skew** (BENCH_LANE_SKEW.md; A1 had said "before ordering", for RC2.1, whose lanes stood
  45 ps apart). RC3 is matched for zero, no result of the test changes its copper, and beyond +-73 ps the remedy is in the transceiver core.
  Reversible: the owner can still have it measured first.

## 2026-12-24 20:18 - RC3.1: RC3 without the +5 V via under J302's grounded body (the owner's yes)

- **The question,** put to the owner by the session that coordinates tonight's boards, 2026-12-24 at about 19:45: "Pod: may the agent take out the
  +5 V via under the grounded body of jack J302, making a new release that replaces RC3 as the one to order?" **His answer:** "Yes and yes."
  (the first yes is about the ECP5 board). It reached this repository through that session.
- **What it covers:** this one via. Nothing is ordered, uploaded or pushed by it.
- **The change:** the +5 V via at (100.80, 78.50) is gone, and the ground fills closed over the place. Compared item by item (every track, via, pad,
  drawing and fill), nothing else in the copper differs. A control with the fills made again and nothing taken out changed nothing.
- **The name is RC3.1,** as RC2.1 followed RC2. The silkscreen is not changed.
- **The search for more such places** (`tools/under_metal.py`, now a gate): 25 metal faces of jacks, cans, clips and screw heads, against all copper of
  other nets within 0.2 mm. No other via or track is as dangerous. One rule came out of it: **no metal washer at H1 and H2.** A plain M3 washer
  is 7 mm wide, the ground ring 6.4 mm, and beyond it lie `ISNS_5V`, `+3V3_PLL` and five signals under solder mask only.
- **RC3 stays as it was:** the frozen board in `build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw` (20138fa784f4), its papers of 2026-12-18 and of
  2026-12-24 19:36 in `build/rc3/release_copies/`.
- **2026-12-24 20:02, the schematic and the board file carry the ordered values** (text fields of 16 parts, `tools/fields_in_step.py`). Before, the BOM had
  them and the schematic did not. After a redraw by `gen/schematic.py` run `python3 tools/fields_in_step.py --write` again.
- **Installed at 20:13 and read back.** Rule check 0 violations, 0 open, 0 parity; board file 0041c4f7fab6dc9178ed0e6877ee4bbf. The +5 V copper drop at
  the six loads is as before, but for +0.09 mV at the heaters' gate drive (36.8 mV of the 150 allowed; computed). The release passed parity and
  its 11 gates at 20:18. Against the same papers made with the via in place, the files differ in the via's drill hit, the ground fill within 2 mm of
  it (elsewhere under 0.000001 mm2 a layer, rounding), and the counts and hashes that follow.

## 2026-12-24 20:41 - RC3.1's papers made again without C424; the synthesizer's loop; two points for the bench

Two reviews of 2026-12-24 (one of the signal chain, one by eye) reached this board through the session that coordinates the evening. Each point was checked here first.

- **C424 is not fitted.** This 100 nF at U904 on VIO stands 1.25 to 1.75 mm in front of the TELEM header J406. JST's drawing of the GH series ("Assembly
  layout", scaled from its 4.35 and 7.15 mm) leaves 0.39 mm between the mated plug and the board there; a 0402 capacitor is 0.5 mm high. VIO keeps
  eight other 100 nF, the nearest 8.6 mm away, and U904 is a slow buffer (74LVC2G17). So it leaves the BOM, the placement file and the paste. **The
  copper is the same**; the board file changes in one attribute and in the title block's revision, now "B RC3.1" (md5 d4d0d71b4683b4d394d508367e73f618). Reversible until the order.
- **The check that was missing: `mech/plug_check.py`,** every plug's body against the board's own parts, from the released board file. 22 connectors: ok
  without C424, FAIL with it. The Tag-Connect's head is judged by its footprint's outline, not by a drawing of the maker: R435 stands 0.8 mm beside it.
  A gate of `make_release.py` since 20:47, with a planted fault as its proof; the release of 20:41 was made before that, on the same board file.
- **The synthesizer's loop was computed with 2 pi too much gain** (`sim/pll_loop.py`), and the firmware's charge pump had been set by it. Right: the flight's
  125 MHz would have run at 21 kHz with 231 fs, not 115 kHz and 161 fs. **Decided: no part changes.** The pump goes to 5.625 mA for 125 MHz (80 kHz, 63 deg,
  156 fs) and to its maximum for the laboratory's references (25-100 MHz: 42 kHz, 172 fs; 10 MHz: 11 kHz, 44 deg, 370 fs, stable). R110 at 470 ohm would bring 10 MHz to
  223 fs and cost the flight 8 fs and 10 degrees. All computed. Nothing else was found that rests on the old width: the lock's time-out is 100 ms, and
  `sim/pi/jitter.py` has no term for the synthesizer's supply.
- **BANK_A_IN and BANK_B_IN float at DC** (confirmed in the netlist and in MACOM's drawing of the ETC1-1-13). Whether it matters is not known. BRINGUP 5.10a
  measures it; a 50 ohm load on J202 and J302 is the cure on this board, 10 k to ground on the next. It does not hold the order.
- **A receiver that feeds 5 V reaches the antenna jack** through U751's and U851's body diode, the pod on or off. The receivers of the plan feed 3.2-3.3 V. The texts
  are corrected; no part changes.
- **The copper sums were repeated on finer cells,** with separate pieces of one net kept apart (`sim/pi/dc.py --apart --h 0.05`; +5V and +3V3 at 0.025 mm too) and
  the balance of each solve asked. The copper drops at the loads lie 0.5 mV under to 1.5 mV over the reported ones (the worst: 96.5 mV at R533, of 150 allowed). The
  fullest via carries 1.00 A of 1.0 allowed (+5V_HEAT, 0.3 mm), as reported before; the next 0.77 A. A first run at 0.05 mm was worthless: above 300,000 cells the
  old solver gave up without a word (0.66 A in FB401, 0.41 A in R498 in series with it). It is replaced by a direct one that checks itself.

- **2026-12-24 21:25, the coordinator of the pod, the evening's last points.**
  - *The slow heater tests on the emulated chip:* all of them ran once and passed (the table is in `firmware/emu/README.md`).
  - *A new lock of the synthesizer moves the pattern by whole bits against PPS* (found by reading after the other board's agent asked): SYSREF is the VCO divided by 32, 15/16 of the
    reference. No change to the board: a flight is one lock, and the calibration's time reference is taken in it (`gateware/README.md` 9, item 1; BRINGUP 5.6).
  - *The release was made again at 21:33 with `plug_check` as its twelfth gate:* all passed, parity too. BOM, placements, copper, mask, paste and drills are the 20:41 ones but for
    their dates (compared file by file; the earlier one is in `build/rc3/release_copies/`).
  - *ECP5-2ADC-2DAC rev A's microSD* is no longer named as a hardware failure in three documents (that repository's b05b15d).

## 2026-12-24 22:06 - RC3.2: the land under the six B8666 filters, and three oversold parts

A fresh reader of the order's files, sent by the session that coordinates the evening, found that FL2301-FL2303 and FL3301-FL3303 stand half off their pads. It is so.
**RC3.1 must not be ordered.**

- **The fault.** RF360's drawing gives 0.4625 mm from the part's middle to the CENTRE of each row, in the package's view and in the land's. Since rev B our footprint had it as
  the rows' outer edge: centres at 0.3375. The 0.0625 mm to the ground bars that followed looked like a tight land, and was mended with trimmed pads, smaller mask
  openings, two DRC exceptions and a remark to JLCPCB. `footprint_check.py` had printed the miss against JLCPCB's own drawing, 0.222 mm, and passed.
- **The change.** The land as drawn: rows 0.25 x 0.275 mm at +-0.4625, bars 0.6 and 0.5 x 0.25, 0.2 mm between them. No trimmed bar, mask or paste is kept: each was there for
  the gap that did not exist. On the board 60 pads and the 73 track ends on them moved, and the zones were refilled: the ground on the top changed within 2.2 mm of the six
  parts, elsewhere by under 0.001 mm2. Rule check 0 violations, 0 open, 0 parity, without the two exceptions. Board file md5 a66364d76c1b31091885fb3f4e812636.
- **What it does to row C** (`sim/as_laid_rows.py`, old land against new, 60 boards each; computed): the lines between neighbours are 0.25 mm shorter, the row's total line 30.8 mm in place of
  31.5. Loss at worst -4.33 dB in place of -4.36 (1750-1875 MHz), -4.10 in place of -4.11 (650-1450 MHz); GNSS stop 23.64 dB in place of 23.66; 2.5-3.7 GHz 46.76 in place of 46.69. The EM-verified
  bank was not solved again: the change is under a hundredth of a wavelength.
- **Every other footprint drawn by hand was held against its maker's drawing as a picture** (PE42540, LFCG, LFCV-1450+, SAFFB1G56, HD3SS3212, ETC1-1-13, TMP117, ESD103, the Samtec plug and MMCX, the
  Harwin clip and can): no centre is taken for an edge anywhere else. The SMA and the other MMCX meet JLCPCB's drawing to 0.000 mm. One small miss: the paste of the ESD103 is
  0.28 x 0.38 mm where Infineon has 0.28 x 0.45; left for the next revision (the opening's area is 84 % of theirs).
- **A miss over 0.15 mm now stops the release** unless a line in `LAND_BY_DESIGN` says why. Eleven pairs have a line. Proof that it can fail: RC3.1's board fails it, at C3283682.
- **The JST GH plugs J406, J901, J902 are placed 0.176 mm further in** (the placement file only): JLCPCB's origin is there, and a limit of 0.15 mm had kept a tab's 0.1502 mm from being accepted.
- **Three lines had more sold than there are.** Decided on their data sheets: RESI PTFR 16.9 k and 22 k 0.1 % (10 and 25 ppm/C against 25; 60 mW, under 1 mW used), a series already on this
  board; and TI's TCA9511A for the TCA4307 at U903 and U906. Pins, supply, enable levels, undervoltage lock-out, precharge, offset and speed are the same in both sheets. It has no stuck-bus recovery, which this board does not need
  to work: the FPGA's I2C master can clock SCL nine times.
- **RC3 and RC3.1 stay as they were:** RC3 frozen in `build/rc3/a24s/rc11/release/n2s517r1_2026-12-18`; RC3.1's release in `build/rc3/release_copies/release_rc31_2026-12-24_2133` and at the git commit bfe0d38.

- **2026-12-24 22:18, the release of RC3.2.** All twelve gates passed, parity too. Read back from the Gerber zip: at each of the 48 row terminals of the six B8666 a pad, a mask opening and a paste
  opening of 0.25 x 0.275 mm stands on the terminal's centre. Against RC3.1's papers: the inner layers, the bottom, the drills and the silkscreen are the same but for dates and the
  revision's name; the BOM differs in three lines, the upload placement file in J406, J901 and J902. A copy is in `build/rc3/release_copies/release_rc32_2026-12-24_2218`.
