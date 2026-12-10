# DroneChirp-TXR release candidate 3: the plan

Pod layout agent 9, 2026-12-01. Scope: [review/DECISIONS.md](review/DECISIONS.md), "The pod's RC3" (18 items and the
thermal ones). RC3 is a pass through the generator with a full re-route, in the order of
[review/STRATEGY_B.md](review/STRATEGY_B.md) section 4. RC2.1 (hardware/, mfg/release/) stays the released board until
RC3 passes every gate.

**Status of this file:** the plan before any routing; the coordinator accepted decisions D1-D10 as written on
2026-12-01, with the answers recorded in section 8. Items waiting on another agent are marked "open". Positions are
board mm from the outline's top-left corner.

## 1. Decisions in brief

| # | Decision | Why, in one line |
|---|---|---|
| D1 | **The flip-flop row gets no extra height.** +2V5_CML becomes planned copper (a 5 mm stem and a real In2 plane piece across the row) **and** gets remote sense. | 80 % of today's 94 mV is the trunk, not the row; planned copper gives about 13 mV (0.5 %), and sense takes the trunk out altogether. Section 2. |
| D2 | The board stays 80 x 155.5 mm on 6 layers, same stack, same slots and bridges. **Superseded 2026-12-08:** grown 6 mm at the cold end to 80 x 161.5 mm, still 6 layers (the owner, Prompt 74: "I'd rather grow the board by 4-6 mm ... than to go to 8 layers"). | Growth costs 0.16-0.24 W of heater (T1), a new cover, and every model window south of y 70, for 20 mV of a 94 mV drop. |
| D3 | Q501 leaves lane 1's GNSS window, to the coolest site there is. The pass devices are BSP295 (25 K/W junction to solder point; **superseded 2026-12-01 by the BUK98150-55A/CUF, 15 K/W, same SOT-223 land:** DECISIONS.md, "The heater pass device and scaling"), and each one's drain pour is a placement rule: 120 mm2 or more of compact B.Cu. The Tj gate has two lines (the coordinator): **steady**, every flight and lab case at 5.5 V, 125 C or less; **fault bound**, one loop stuck at half supply at 5.5 V on a 40 C day at the 70 C set point, under the part's 150 C. It runs on the planned board. A group whose device cannot pass falls back to 10 ohm strings. | With RC3's 1.5 ohm strings (about 0.9-1.0 W at the worst point) RC2.1's copper gives Q501 155.6 C, Q503 126.6 C and Q504 128.3 C with BCP56s (T1). |
| D4 | Rails and GND come off the router. Every rail is a table row: polygons, feeds, pin vias, sense line. The planned board passes dc.py, pdn.py and cavity.py before any signal is routed. | RC2.1's three waivers are all routed rails (necks of 0.2 mm carrying 0.6 A). |
| D5 | Every pair over 10 mm is a planned lane, coupled end to end, with its via pairs and ground vias placed as one unit. Inner legs 0.15 / 0.15 mm (95 ohm), outer 0.20 / 0.15 (96-97 ohm); "Pair to pour" 0.20 mm on every layer, bound to a DIFF class that names its nets. | RC2.1's inner pairs are 82-87 ohm, and 33-36 of 127 fast vias have no ground via within 1 mm. |
| D6 | The lane match (each lane's data delay less its clock delay) is a gate at 5 ps, held by a trombone on an outer coupled run. | 45.2 ps today, reported only. |
| D7 | REF IN moves to x 33 and PPS IN to x 47 (14 mm apart); the two SMA-slot bridges move with them. OUT A and OUT B stay. J901 stays (B13 accepted at 0.38 mm; section 9 note 1). | The torque-wrench rule (12.0 mm today); the tab 0.38 mm from the cold slot. |
| D8 | The copper that EM has verified is laid by the same generator code, unchanged, and proved unchanged by `tools/podfix/bank_diff.py` box by box. Section 4 lists the boxes. | A full re-route must not cost P27-P30 or the filter rows their results. |
| D9 | Closure is by rip-and-rework on a frozen board, 15 nets or fewer a step, each step a recipe row. One campaign of 8 seeds at most, after the plan passes its own gates. | STRATEGY_B section 4; the RC2 recipe. |
| D10 | RC3 builds in a frozen code tree under build/rc3/runs/NAME/ from tracked inputs only: gen/, tools/rc3/, the frozen netlist set, the placement file. | No step lives only in build/. |

## 2. The flip-flop row study (B6)

The row is x 28-52, y 53.5-70 (396 mm2): both GNSS samplers, both RX muxes, the ADCLK944 fanout (U103), the LMK1D1204
(U104), and under them the bit-clock detector (U107) and two test jacks. The transmit flip-flops U201 and U301 are
outside it, at (15.3, 56.8) and (67.3, 56.8); +2V5_CML's band on In2 joins all of them.

### 2.1 What RC2.1 measures (`python3 tools/rc3/ffrow_study.py`; `build/pi/dc_pod_fix21.log`)

| | top | bottom | |
|---|---|---|---|
| Parts, pads | 46, 171 | 32, 85 | |
| Courtyards, share of the box | 38 % | 32 % | 58 % on either face; **167 mm2 free on both** |
| Vias in the box | | | 145 (GND 66, rails 26, signals 53): 37 /cm2 |
| Tracks in the box, mm | F 258 | B 213 | In2 120 (rails 42), In3 176 |
| In2's fill in the box | | | GND 47 %, **+2V5_CML 12 % (46 mm2)**, +3V3_PLL 7 % |

- **+2V5_CML carries 0.615 A and drops 75-94 mV in copper (2.9-3.7 %; limit 1 %).** Every load sees at least 75 mV,
  so about 122 mohm is common trunk. Its worst pieces: 13.0 mm of 0.2 mm B.Cu (23 mV), 2.9 mm of 0.2 mm In3 at the
  regulator's corner (11 mV, 12.7 C rise), the In2 pour (26 mV).
- **The pour's 26 mV is the bar under the fanout:** 1.2 mm high (y 65.8-67) and 20 mm long on 15 um copper, 16.7
  squares, squeezed between the CLK_Q0 and CLK_Q2 pairs' In2 runs to the north and +3V3_PLL's pour to the south.
- **Routed rails dice In2.** Inside the box In2 holds +3V3 (15 mm), +3V3_RF (8 mm) and +2V5_CML (19 mm) as router
  tracks, a heater link, and the two clock pairs. Only 46 mm2 of the 499 mm2 band lies in the box.
- **Sites are not what was short.** Each of the six capacitors RC2 dropped, and each flip-flop NTC, has courtyard-free
  0402 sites within reach, most of them directly under the target pad on the bottom face:

  | part, target | free sites top | free sites bottom | nearest |
  |---|---:|---:|---|
  | C380, R301.1 | 67 | 168 | 1.0 mm top, 1.2 mm bottom |
  | C739, R715.1 | 38 | 96 | 1.0 mm bottom |
  | C736 and C738, R716.1 | 0 | 278 | under the pad |
  | C837, R810.1 | 53 | 119 | under the pad |
  | C839, R816.1 | 62 | 104 | under the pad |
  | NTC under U201 / U301 | 0 | 172 each | 0.1 mm from the chip's centre |

  (0402 courtyard 1.9 x 1.0 mm, either way round, 0.2 mm grid, within 2.2 mm of the pad; 1.5 mm for an NTC.) RC2
  lost them because other nets' copper was frozen on those sites. On a re-route they are placed first.

### 2.2 The three options

| | A: 4-6 mm more height | B: a real plane, planned | C: parts out of the row |
|---|---|---|---|
| What changes | The board grows to 159.5-161.5 mm at y 70. 392 of 824 parts move south with the banks, the PLL, the pMCU and the jacks. | In2 in the row is drawn by hand: two pair lanes, one +2V5_CML piece 4 mm high or more, no routed rail. The stem widens to 5 mm inside the zone. The regulator's corner is re-planned. | Q501 and its collector pour leave lane 1's window. U107 with its nine passives, J103 and J802 could leave too. |
| +2V5_CML copper drop | The bar goes from 16.7 to 2.8-3.8 squares: about 20 mV less. The 60 mV trunk stays unless it is planned as well. | Corner 0.9 mV, bridge and stem 6.3 mV, row 3.5 mV, vias and stubs 2 mV: **about 13 mV, 0.5 %** (a hand estimate from sheet resistance; dc.py on the planned board is the figure that counts). With remote sense the loads sit within about 4 mV (0.15 %) of the sense point. | None by itself. |
| The six capacitors, the NTCs | Fit (they fit today). | Fit: placed before any copper. | Fit. |
| Q501's pour | No help: Q501 is at (55.5, 58), east of the box. | No help. | **90 mm2 or more at its new site.** |
| Zone and heaters | +320 to +480 mm2 of zone (+3.5 to +5.2 %). T1: +0.16 to +0.24 W on the 0 C prop-wash case (only the two faces' loss grows with length), 1.1-1.6 C of the cold-end window; over the 7.5 W cap with RC2.1's strings (7.37 W becomes 7.5-7.6 W), affordable with RC3's (6.7 C gained). P2f and Ls need a re-rank on the longer zone. | None. The bridge crossing stays 3 mm of In2 (0.006 W/K, as today). | Q501's 0.2-0.7 W moves; T1 checks P2f, Ls and the loop's limit at the site. |
| Cover and models | New cover, both foam cuts, check_cover. Every sim window south of y 70 shifts 4-6 mm (shared files, so the ECP5's parity too). Each channel's line from the legs to the first switch grows 4-6 mm. | None. | The cover's ports for J103 and J802 if they move. A detector that moves must not lengthen its tap line (the ECP5's rule). |
| Routing | 24-36 % more area for the same nets: via density 37 to 27-30 /cm2. | In2 leaves the router in the row; the north-south slow nets get named lanes on In3 and B. | Frees about 30 mm2 of bottom courtyard and 8-10 vias if U107 goes. |

### 2.3 The decision: B, with Q501 from C; A is held back

- **+2V5_CML is planned copper and remote-sensed.** Both, because each covers the other's risk: the plane keeps the
  rail inside 1 % if the sense line is ever cut at bring-up, and sense takes the trunk and the 31 mV shunt out of the
  loads' supply.
  - **The plane** (In2, one net, one piece): the bridge crossing at x 63-66 as today; the stem x 61-66 from y 27.5 to
    59.6; the blocks under each flip-flop as today (y 59.6-67); across the row a piece at least 4 mm high, y 62-67,
    x 30-50. Sheet resistance 1.36 mohm a square at 70 C.
  - **The pair lanes:** CLK_Q0 leaves U103 westward and CLK_Q2 eastward on In2, each coupled, each north of y 61.5,
    over In3 ground with no antipad or track under it (item 12).
  - **No other In2 track crosses the piece.** +3V3 and +3V3_RF reach their loads in the row by their own planned
    feeds and pin vias. The slow north-south nets that used In3 here (PPS_3V3, SZG_SCL/SDA, the heater links, DET_CLK,
    REFBUF_SEL, SNS_SDA) get lanes (section 5, step 5).
  - **Remote sense:** SNS_CML leaves U406 pin 8 on its own via; C480 (1 uF) from SNS to OUT at the regulator keeps
    the loop's fast path local; R481 (100 ohm) sits at the sense point, the centre of the bar beside U103. The line
    is 0.15 mm on In3 between ground fills, 0.35 mm or more from any fast net, one track on the lane-1 bridge.
  - **The regulator's corner:** C418 sits within 1.5 mm of U406 pins 9 and 10 on an OUT pour that does not pass pin 8;
    U410 and J902's tab via move off the front of pins 7-10; OUT to R496 and R496 to the bridge are F.Cu pours 3 mm
    wide. A second 10 uF output capacitor is asked for in the netlist so the corner cannot fail for want of one.
  - **Set point:** 2.50-2.535 V at the sense point (R418 16.7 k 0.1 % gives 2.505 V; 16.9 k gives 2.535 V). At
    2.505 V with the regulator's corners (1.225 % and 2 mV) the ADCLK944 keeps 93 mV above its minimum and the
    NB7V52M 83 mV below its maximum; today's margins are 24 and 11 mV.
- **The gate that decides it:** `sim/pi/dc.py` on the planned board, before routing: +2V5_CML at or under 1 % with
  sense treated as local (the copper alone), and the waiver removed from sim/pi/cases_pod.py.
- **A is the fallback, with a trigger:** if the planned board cannot hold 1 % by copper and sense fails its
  stability check, or if ten or more nets remain in the row after two rework steps, the +4 mm option goes to the
  coordinator with T1's heater figure.
- **From C:** only Q501 moves by default. U107, J103 and J802 stay unless the lane plan needs their sites; each such
  move is trialled alone on planned copper first.

## 3. The 18 items and the thermal ones

Netlist needs go to Schematic agent 1 as list N (section 6). "Gate" names the check that holds the item; new checks
are in tools/rc3/checks.py until the shared tools/rules_check.py exists.

| # | Item | Netlist | Placement | Planned copper | Gate |
|---|---|---|---|---|---|
| 1 | Heater arm line | N1: HEAT_ARM, 100 k on each set line, 100 nF on NRST | Pulls at the gates U502-U504, U509; the capacitor at the pMCU's NRST pin | A lane for HEAT_ARM, pMCU to THERM_N's pull-up | net_check path; BRINGUP step (Pod agent 8) |
| 2 | Lane match 5 ps | none | none | Trombone on each lane's outer coupled run (tune.lane_match, from the ECP5) | pair_skew's lane row, gate=True |
| 3 | Flip-flop row | N2: SNS_CML, C480, R481, a second output capacitor, R418; N3: the six capacitors | Section 2.3; Q501 re-sited (open: T1) | The plane, the stem, the corner, the sense line, Q501's pour | dc.py 1 % on the planned board; heater_tj.sh 125 C; decoupling distance |
| 4 | Converter, Kelvin taps, NTCs, tap switches, LTC6957-1 links, LDOs ahead of F401 | N4-N8 | Converter in the zone on +3V3_RF near the detectors; an NTC under each transmit flip-flop on the bottom, 1.16 mm east or west of its centre (T1: within 1.2 mm, and on the east-west axis for U201; both pads clear of the chip's ground via); links beside U101 | Kelvin taps as 0.15 mm lines from each flip-flop's pin 12 pad, not from the plane; the LDOs' feed ahead of the fuse as a pour | net_check; a Kelvin check (the tap leaves the pin's own pad) |
| 5 | In4 patch under the connector-end pairs | none | none | In4 GND, x 30-50, y 0-24; RX1 crosses the centre bridge on In2 as a coupled pair, not on B | pair_planes --gate: no stretch of 1 mm or more with no plane |
| 6 | Fiducials, layer numbers, stack-up, J901 | none | Three bottom fiducials; three local ones at each 0.4 mm part and at J1; J901 stays (B13 accepted at 0.38 mm) | A layer-number ladder in a spot free on all six layers; the stack-up block in the file | checks.py fiducials (count per face), layer_marks (the ladder and the stack-up block), pad_to_slot 1.0 mm (corrected 2026-12-09: pcb_check has none of these) |
| 7 | Uncoupled stretches; pair-to-pour | DIFF class patterns (gen/project.py, mine) | none | Lanes coupled pad to pad; breakouts under 1.5 mm a leg | pair_skew's uncoupled column (reported: each leg's total and longest stretch, counted against the 1.5 mm; no gate limit is ruled); DRC "Pair to pour" binding at least one net a pair |
| 8 | Decoupling at its pins | N9: a capacitor drawn at each VIO chip and at U106, U203, U303, U204, U304 where one is missing | Each supply pin's capacitors anchored within 1 mm (CML, LVPECL, PLL, RF) or 2 mm (logic); none bunched on the tongue | A via pair at each capacitor | decoupling distance: 0 of the IC supply pins over 3 mm |
| 9 | Exposed-pad ground vias | none | none | Via arrays to each data sheet's land (TPS7A94 x3, HD3SS3212 x2, ADCLK944, LMK1D1204, NB7V52M x4, ADL5904 x4) | exposed-pad via count against a table |
| 10 | No via in a component pad | none | none | Vias beside pads; exposed pads and the two planned via-in-pad kinds listed in the table | via-in-pad: only listed kinds |
| 11 | A ground via within 1 mm of each fast via | none | none | Via pairs laid as units with their ground via (the ECP5's fastvia rule, ported when ready) | launch_check --return-vias: 0 failures (it has no accept list) |
| 12 | Ground under CLK_Q2; J801's launch | none | Heater group 1's link leaves J801's legs | CLK_Q2's lane over unbroken In3 ground; no other net inside any SMA's legs | checks.py sma_legs (corrected 2026-12-09: launch_check has no legs check); pair_planes |
| 13 | Series capacitor on J702, J802 | N10 | Beside each 1 k | none | net_check |
| 14 | Parts at their power | N11: R456, R101-R103, the 1 ohm sense resistors in larger packages | New packages; the sense resistors' Kelvin pads | Kelvin sense to each | a power table check (schematic side) |
| 15 | Bypass at each output feed string's rail end | N12: one capacitor at the rail end of each Q-bar feed string, two parts (the Q feeds have C286 and C386 there already). **Not on the first chokes' far pads:** L286, L289, L386 and L389 are the first stages of three-stage feeds, and a capacitor there would put 100 nH to AC ground at the flip-flop's output, about 6 ohm at 10 MHz, and short the low band (the coordinator's correction) | At the rail end of each string, with its ground via, clear of the flip-flops' output lines | none | decoupling distance at the strings' rail ends; P27 rerun (S6) only if bank_diff shows copper changed in its box |
| 16 | SMA spacing | none | D7 | SMA-slot bridges at x 31-35 and 45-49 | a jack-spacing check: 14 mm |
| 17 | Vias, grounds, fences, classes | TP_* in the RF class, VIO in Power (gen/project.py); N13: ground pads for the test points | none | Power and GND vias 0.6 / 0.3 where room, else two of 0.45 / 0.25; two a layer change on every trunk; a ground via at each far ground pad; fences at 1.2 mm on outer RF runs; a via within 0.3 mm of each RF shunt part's ground pad | via class sizes; ground pad to via 1.5 mm; fence density; shunt-pad via |
| 18 | Basic-parts pass | N14 (values only; a package change is told to me first) | none | none | BOM count (schematic side) |
| T | Heater and sensor re-rank for RC3's strings | N15 | open: T1's run for the 1.5 ohm strings gives a box a part (resistors +-2 mm, loop sensors +-1 mm). Q501: (69.5, 48.0) is acceptable to T1 and halves L; the site is settled by scoring my pour candidates. Every pass device gets about 120 mm2 of compact collector copper | Heater trunks last, on B; no trunk and no +2V5_CML feed under the 3 mm square below either transmit flip-flop (the NTCs) | thermal_gate.sh: P2f 4.6 ps, Ls 0.030 dB, P3 10.6 ps; heater_tj.sh 125 C |
| T | The cold-end envelope: 1.5 ohm strings (2.5 W a group), one string fed from 3.3 V (the coordinator, on T1's recommendation: +6.7 C of cold-end window at today's 5 V current) | N15: the string values, the pass devices, the 3.3 V string's net | **Group 1** (my choice by copper: its resistors stand by lane 1's cans, the nearest to J1 pin 40; T1: thermally any group serves, and group 1's pass device moves anyway) | **The 3.3 V string has its own path from J1's 3.3 V pins:** no copper shared with any rail that feeds the clock, PLL or RF regulators. The arm line and THERM_N cut it like the others | heater_tj.sh at the higher peak; the 3.3 V pin's total at full heat 1.6 A or less of its 2 A (dc.py's pin row, from sim/pi/cases_pod.py's +3V3 case); a check that the string's net meets +3V3 only at J1's pins |

## 4. What RC2.1 copper is kept, and what is re-laid

**Kept, laid by the same generator code and proved by `tools/podfix/bank_diff.py RC2.1 RC3 BOX --fills` (0 items,
0.00 mm2):**

| Region | Box (x0, y0, x1, y1) | Generator | EM that covers it |
|---|---|---|---|
| Bank A, bank B: the rows, arms, ties, ground vias | (1.0, 68.5, 31.6, 108.3) and its mirror | routes.row_ties, bank_rows | S2-1, S2-3, the as-laid fit |
| Each channel's line: balun, switches, stubs, attenuator, to the jack | x 9-19 and 61-71, y 68-155.5 | rf_lines_by_plan, rf_stubs, stub_finger_vias, stub_section_fence | S2c, the bank leakage |
| P27: each transmit flip-flop's legs | around U201 and U301, y 53-68 | leg_ties | P27 |
| P28: the loopback taps and their switch | the same boxes | leg_ties, tap_paths | P28 |
| P30: each GNSS chain inside its cans, the tunnels, the F.Cu ends | the four cans' rings | revb_copper, p30_fence_vias | P30 |
| OUT A, OUT B, GNSS IN launches and voids | each jack | rf_voids | S1, the launch check |

- A box that item 12, 13 or 15 touches (a capacitor added inside P27's or P30's box) is no longer "kept": it is listed
  with its diff and goes to S6 for a rerun.
- **Step 0 of the build proves the method:** today's gen/ run with `--planned` on RC2.1's placement must give
  RC2.1's planned copper in every kept box before anything is changed.

**Re-laid as planned copper:** the ten GTP and clock pairs from J1 to the flip-flops and muxes (lanes); CLK_Q0 and
CLK_Q2; REF IN's and PPS IN's lines to their moved jacks; every rail, feed and sense line; the heater trunks and
collector pours; the test taps' lines (now in the RF class).

**Left to the router:** local nets only (control, I2C stubs, pulls, the op-amp's network), on the frozen placement.

## 5. The order of work

| Step | What | Passes when | Sent to |
|---|---|---|---|
| 0 | tools/rc3/launch.sh (a frozen tree: gen/, tools/ and sim/'s code copied, the netlist set and placement beside them). The baseline: RC2.1's planned copper reproduced; gates_planned.sh written. | bank_diff 0 in every kept box | |
| 1 | Placement p1 on the frozen netlist rc3_1: section 3's placement column. Frozen as tools/rc3/placement_rc3_1.json with its make command. | placement.py's own checks; check_cover; decoupling distance; jack spacing; T1's gate | T1 |
| 2 | Lanes: gen/rc3_lanes.json. TX0, TX1, RX0, RX1 first on one layer end to end; then REFCLK, P2C_CLK, LOOP0/1, INJ0/1, CLK_Q0/Q2. Via pairs with ground vias, antipads, P29 crossing windows, the In4 patch, the lane match. | pair_skew --gate with the lane row; pair_planes --gate; --return-vias 0; --gnss-keepout | S6: eyes, P29 |
| 3 | Supplies: gen/rc3_planes.json. Polygons, feeds over the bridges, pin vias, sense lines, heater trunks and pours. Rails and GND off the router's list. | dc.py with no waiver, pdn.py, cavity.py on the planned board; heater_tj.sh | S6: PI; T1: bridges |
| 4 | Fan-outs with via sites reserved on both faces; exposed-pad arrays. | every fine-pitch pin fanned; exposed-pad table | |
| 5 | Lanes for the long slow nets (the pMCU's lines north and south, the I2C buses, PPS, HEAT_ARM, the Kelvin taps), a slot on a bridge for each net that crosses. | each lane net whole on the planned board | |
| 6 | The router, local nets only: one campaign of up to 8 seeds, load-gated. | the best seed's list of nets in pieces | |
| 7 | Closure by rip-and-rework on the frozen best seed, 15 nets or fewer a step, each a recipe row. | 0 unconnected, DRC 0 | |
| 8 | Stitching, via growing, widening, tuning, fill; every gate. | tools/rc3/gates.sh: section 7 | S6: P27-P30, bank leakage; T1: the thermal gate |

**EM and circuit reruns each change calls for (Simulation agent S6, who took over from S5 on 2026-12-01; every box whose EM-verified copper changes goes to it):**

| Change | Rerun |
|---|---|
| Lanes re-laid (step 2) | serdes_eye and clock_paths with `--planes`; P29 (strip_iso p5, p6) on both lanes; pair_planes |
| Capacitors at the sampler pull-ups and VT, J702/J802's series capacitor (items 3, 13) | P30 on both lanes: from the sampler's input, from Q and Q-bar, seamed |
| The feed strings' rail-end capacitors, the NTC under each flip-flop (items 4, 15) | P27 on both channels if bank_diff shows copper changed in its box |
| Tap nets in the RF class (item 17) | the pick-off spec (0.35 dB, 20 dB) on one tap of each kind |
| Rails as planes (step 3) | dc, pdn, jitter, cavity |
| Anything inside a bank box | the bank leakage and the as-laid rows; otherwise bank_diff 0 stands in |
| The final board | all of the above once more, and the thermal gate on its measured bridges |

## 6. Netlist list N (sent to Schematic agent 1 and the coordinator)

| N | Change | For item |
|---|---|---|
| 1 | The arm line as Schematic agent 1 proposed it: HEAT_ARM, 100 k to ground on each HEATn_SET at its gate, 100 nF on NRST | 1 |
| 2 | +2V5_CML remote sense: U406 pin 8 on SNS_CML; C480 1 uF SNS to OUT; R481 100 ohm at the sense point; a second 10 uF output capacitor on U406's OUT; R418 for 2.50-2.535 V | 3 |
| 3 | C380, C736, C738, C739, C837, C839 back | 3 |
| 4 | The 16-bit converter with its reference in the zone, on +3V3_RF: both level detectors, a Kelvin tap of +2V5_CML at U201 pin 12 and at U301 pin 12 | 4 |
| 5 | An 0402 NTC under each transmit flip-flop, read by the converter | 4 |
| 6 | The P28 tap switches on +3V3_RF | 4 |
| 7 | Two unfitted 0402 links round the LTC6957-1 | 4 |
| 8 | U404 and U405 fed ahead of F401 | 4 |
| 9 | A decoupling capacitor at every VIO chip, and the 100 pF and 100 nF at U106, U203, U303, U204, U304, wherever the sheet has none of the part's own | 8 |
| 10 | A series capacitor at J702 and J802 | 13 |
| 11 | R456, R101-R103 and the four 1 ohm sense resistors at twice their dissipation or more; the packages told to me as soon as chosen | 14 |
| 12 | A bypass capacitor at the rail end of each Q-bar output feed string: two parts (C286 and C386 serve the Q feeds). Not on the first chokes' far pads (see item 15) | 15 |
| 13 | A ground pad beside each cluster of test pads | 17 |
| 14 | The Basic-parts pass: values only | 18 |
| 15 | Whatever T1's heater work changes (pass devices, string values, the strings' rail) | T |

Not asked for, and why: ferrite filters between channel A's and channel B's +2V5_CML and +3V3_RF (audit, section 14
"isolation"). A bead's resistance after the sense point would put back a drop this plan removes; the Kelvin taps would
see it, but the rule's purpose (keeping one chain's noise from the other) is better served by the plane and each
pin's capacitors. The coordinator agreed: no ferrites.

## 7. The gates RC3 must pass (tools/rc3/gates.sh)

- Everything in tools/podfix/gates.sh (pair_skew, return vias, --in2, --gnss-keepout, DRC with parity through
  tools/podfix/parity.sh), with the lane-match row gated at 5 ps.
- tools/label_check.py; tools/pair_planes.py --gate; tools/translate_board.py --check (the hugging sheet).
- sim/pi: dc.py with no waiver on the three precision rails, pdn.py, jitter.py, cavity.py.
- tools/podfix/heater_tj.sh (125 C at the 5.5 V bound, all four); tools/podfix/thermal_gate.sh (T1).
- tools/rc3/checks.py, each rule measured on the written board:
  - decoupling distance per IC supply pin;
  - exposed-pad via count against the table;
  - via-in-pad, listed kinds only;
  - a ground via within 1.0 mm of each fast via, joined to each fill it passes;
  - power and ground via size, and two vias a layer change on each trunk;
  - ground pad to its nearest ground via;
  - nothing inside an SMA's legs;
  - jack spacing; pad to slot;
  - fiducials per face, the layer ladder, the stack-up block.
- bank_diff 0 in every kept box, or S6's rerun for the box.
- The comparison that decides: RC3 against RC2.1 on each gate, in one table. If RC3 does not beat RC2.1, RC2.1 ships.

tools/rc3/gates.sh (2026-12-09) runs every item above but two: bank_diff (each kept box against RC2.1, a ruling per
box) and the comparison table (tools/rc3/checks.py --compare for its rules). docs/review/RC3_GATE_MAP.md lists what it
runs and how each tool's verdict is read.

## 8. Open, and who answers

| Question | Who |
|---|---|
| The re-rank's positions for RC3's strings; Q501's site | Thermal agent T1: open (its run is under way; I send pour candidates for scoring). Answered: the NTC within 1.2 mm; the Tj rule of D3; a 0.012 W/K wider crossing on the centre bridge would cost 0.19 ps of P2f and 0.03 W, and this plan adds none |
| The frozen sets | Schematic agent 1 builds build/rc3/frozen_hw_rc3_N with `python3 gen/schematic.py --rc3 N`. Revision 1 (the arm line: 830 parts, 610 nets) exists; the other rows of list N come as later revisions. The packages of N11 are open |
| The supply plan's table format and the fast-via rule, once the ECP5's helpers say "ready to fold" | Layout agent 11: open |
| Ferrites between the channels' rails | **No** (the coordinator): a bead after the sense point puts back a drop this plan removes. The audit row records it |
| R418's value | **16.7 k** (the coordinator), for the balanced margins; if JLCPCB stocks no 0.1 % part at that value, the nearest stocked E192 value that keeps 75 mV or more on both sides, with its LCSC code in the BOM and on the cart-check list in mfg/release_blockers.md |
| The jacks that move (D7) | Their silk labels (function, IN or OUT, limits) move with them, and the cover is regenerated (the coordinator) |
| GTP REFCLK's margin (1.2 dB at the buffer's minimum VOD; S5's finding) | Simulation agent S6 (S5's successor) says where the channel's 2 dB goes; if RC3 can cut it, it becomes a row of section 3 |

## 9. The audit's RC3 rows and their gates

RC3 checks helper 2, 2026-12-01. Each of the 74 rows that docs/CLAUDE_PCB_AUDIT.md files under "For RC3" (items 1-18
and the thermal one), with the gate that holds it on the RC3 board. "checks.py" is tools/rc3/checks.py (23 rules; each
rule's RC2.1 number and limit are in its docstring, and tools/rc3/checks_proof.py plants a fault for each). The row
names are the audit's (rule book section, then the rule).

**Kinds:** **checks.py**, a gated rule there; **checks.py info**, reported there but not gated; **tool**, an existing
tool (sim/pair_skew.py, tools/pair_planes.py, tools/launch_check.py, tools/label_check.py, tools/pcb_check.py, sim/pi,
tools/podfix/heater_tj.sh and thermal_gate.sh, and tools/rules_check.py, the shared rules check; tools/rc3/gates.sh
runs the rows of it that these tables cite, since 2026-12-09); **netlist**, a check on the frozen netlist (tools/net_check.py's RC3 paths, rules_check's
netlist rules); **by hand**, no tool measures it, with the reason.

| # | Item | Audit row | Gate | Kind | Why, and what is left |
|---|---|---|---|---|---|
| 1 | 1 | 4 schematics: no floating inputs (HEAT1_SET-HEAT4_SET) | net_check "RC3-1 set line 1-4 pull-down" (R548-R551 100 k); rules_check float_ctl | netlist | parts on nets; no copper to measure |
| 2 | 1 | 31 host absent: every host line safe with its driver absent | net_check "RC3-1 arm line", "arm pull-down", the set lines | netlist | as row 1 |
| 3 | 1 | 31 host absent: other lines that float (PLL_SYNC, PLL_SYSREFREQ, SPI_SCK, SPI_MOSI) | checks.py pulldowns (100 k to GND on each) | checks.py | net_check has no row for these four; RC2.1's netlist 4 missing, revision 2's 0 (R145-R148) |
| 4 | 2 | 46 lanes: lanes matched in delay | sim/pair_skew.py's lane row (gate on, 5 ps), relayed by checks.py lane_match | tool | pair_skew measures; checks.py reads its JSON and does not recompute. RC2.1 45.2 ps |
| 5 | 2 | 45 routes: a new gate's limit is not set so that today's board passes | pair_skew's lane row gated at 5 ps; heater_tj.sh 125 C | tool | both limits stand before RC3 is measured; RC2.1 fails both |
| 6 | 3 | 3 parts: power parts' dissipation at the worst case | heater_tj.sh (the pass devices); rules_check r_power (the 2512 strings) | tool | |
| 7 | 3 | 12 semiconductors: junction temperature from the real copper (Q501's 46 mm2) | checks.py drain_pour (120 mm2 a device, all layers joined to the tab), then heater_tj.sh | checks.py | RC2.1: Q501 49.6, Q503 87.8 mm2 |
| 8 | 3 | 14 RF decoupling: the six capacitors dropped on RC2 | checks.py decoupling (where they sit); their presence is in revision 2's netlist | checks.py | |
| 9 | 3 | 14a Kelvin: a Kelvin connection to every current shunt (+2V5_CML's tap 6.8 mm down the trunk) | none | by hand | measurable: checks.py's kelvin island test pointed at each INA3221 sense pin, with the shunt's pad as the cut; not written (not asked of me). RC3's remote sense moves the tap |
| 10 | 3 | 15 drop: each rail's drop at full current | sim/pi/dc.py, no waiver, 1 % | tool | |
| 11 | 3 | 15 pass transistor: at half current, with its copper and its drive | heater_tj.sh; checks.py drain_pour for the copper; the drive (U501's rail) by hand on the schematic | tool | |
| 12 | 3 | 27 bench: a placement finding is a change, not a bench item | checks.py decoupling (the six capacitors); dc.py (remote sense) | checks.py | a process rule; its two instances are gated |
| 13 | 3 | 36 heaters: heater count and junction temperature after zone changes | heater_tj.sh; thermal_gate.sh (T1) | tool | |
| 14 | 3 | 45 copper: low-noise LDOs at their loads (U406 40-50 mm away, local sense) | sim/pi/dc.py on the planned board; SNS_CML on U406 pin 8 is in revision 2's netlist | tool | |
| 15 | 4 | 4 schematics: PTC hold current against the draw, warm | the netlist (U404, U405 on +5V_SZG ahead of F401 in revision 2); the warm derating by hand | netlist | arithmetic on F401's derating curve, not copper |
| 16 | 4 | 14a ground: ground under ADC inputs and detector outputs (DET_A, DET_B) | none | by hand | cp_ground's sampler could take DET_A and DET_B, but a crossing track would fail it and the audit rates the row low; no limit is ruled |
| 17 | 4 | 45 power: the carrier's power limits closed as a budget | none (sim/power_paths and dc.py's row for the 3.3 V pin's 1.6 A feed it) | by hand | a budget, not a layout measure |
| 18 | 4 | 45 states: every rule in every power state (F401 open) | the netlist (U404, U405 ahead of F401) | netlist | |
| 19 | 5 | 13 return path: no plane under the pairs at the connector end | tools/pair_planes.py --gate | tool | |
| 20 | 6 | 5 routing: three fiducials, visible to the camera | checks.py fiducials (3 on each face with parts) | checks.py | RC2.1: B.Cu 0 |
| 21 | 6 | 5 routing: three local fiducials round each fine-pitch part | rules_check fiducials (two within 6 mm of each part of 16 pads or more at 0.5 mm pitch or less) | tool | checks.py counts each face's three only |
| 22 | 6 | 5 routing: layer number in copper on every layer | checks.py layer_marks | checks.py | |
| 23 | 6 | 8 order form: the stack-up copied into the board file | checks.py layer_marks (the block is there); its numbers against gen/board.py STACKUP by hand | checks.py | |
| 24 | 6 | 10 gate 15: fiducials and layer markers present | checks.py fiducials and layer_marks | checks.py | |
| 25 | 6 | 20 fiducials: fiducials exist and stand clear of parts | checks.py fiducials (count); the clearance to parts by hand | checks.py | |
| 26 | 6 | 46 edges: pads checked against edges and slots (J901 0.38 mm) | checks.py pad_to_slot (1.0 mm; edge-mounted tabs 0.35 mm) | checks.py | accepted at 0.38 mm (note 1) |
| 27 | 6 | 45 stack: stack-up in the board file and on the fab's order page | checks.py layer_marks (the file); the order page by the owner | checks.py | |
| 28 | 7 | 10 gate 20: every net class binds the nets it was written for (DIFF binds none) | rules_check netclass | tool | |
| 29 | 7 | 11 zone fills: class patterns; every class the .kicad_dru names has nets | rules_check netclass | tool | |
| 30 | 7 | 13 pairs: coupled impedance; the pair-to-pour gap bound | pair_skew's uncoupled column; DRC's "Pair to pour" through pcb_check once DIFF binds nets (row 28) | tool | |
| 31 | 7 | 45 classes: class membership checked net by net | rules_check netclass | tool | |
| 32 | 8 | 5 routing: decoupling at the pins, never bunched | checks.py decoupling (0 IC supply pins over 3 mm) | checks.py | RC2.1: 36 of 82 |
| 33 | 8 | 10 gate 26-28: bypass parts' distance to the pad they serve | checks.py decoupling | checks.py | |
| 34 | 8 | 13 power integrity: smallest parts nearest | checks.py decoupling | checks.py | the order of values at a pin is not measured |
| 35 | 8 | 13 power integrity: every VIO chip has a capacitor beside it | checks.py decoupling | checks.py | |
| 36 | 8 | 14 RF decoupling: RF IC supply pins bypassed within 1 mm | checks.py decoupling, at 3 mm | checks.py | section 3 item 8's 1 mm (CML, LVPECL, PLL, RF) and 2 mm (logic) anchors are tighter than the gate (note 3) |
| 37 | 8 | 45 pin distance: bypass capacitors at their supply pins | checks.py decoupling | checks.py | |
| 38 | 9 | 10 gate 21: each exposed pad's via count against its land pattern | checks.py ep_vias | checks.py | four of EP_MIN's counts are guesses (marked "?") |
| 39 | 9 | 12 regulators: no ground via within 2 mm of U404-U406 | checks.py ep_vias (TPS7A94: 4); gnd_pad_via | checks.py | |
| 40 | 10 | 29 via in pad: no via hole in an SMD pad | checks.py via_in_pad | checks.py | |
| 41 | 11 | 10 DroneChirp: a ground via within 1.0 mm of each fast via, joined to each fill | tools/launch_check.py --return-vias; checks.py fast_return (the distance) | tool | the joining is launch_check's alone |
| 42 | 11 | 11 zone fills: a via joins a fill only outside every rule area | launch_check.py --return-vias (UNJOINED) | tool | |
| 43 | 11 | 13 return path: a ground via within 1 mm at every fast layer change | checks.py fast_return | checks.py | |
| 44 | 11 | 46 PI: a ground via within about 1 mm of every fast via | checks.py fast_return | checks.py | |
| 45 | 12 | 13 return path: never across a void in the reference plane (CLK_Q2) | pair_planes.py --gate | tool | |
| 46 | 12 | 14 SMA launch: nothing else inside the connector's legs | checks.py sma_legs | checks.py | |
| 47 | 12 | 14a ground: ground under loop filters and tuning voltages | checks.py cp_ground | checks.py | RC2.1: 5.8 mm of the charge-pump node on In3 under In2's +3V3_PLL and VTUNE_MON |
| 48 | 13 | 9 tap DC path: a series capacitor on the sampler taps | net_check "RC3-2 sampler tap 0/1 DC block" (C740, C840); rules_check jack_dc | netlist | |
| 49 | 14 | 6 silkscreen: a limit written on the board checks the circuit behind it | none | by hand | the arithmetic is docs/HARNESS.md's; label_check only finds the label |
| 50 | 14 | 12 resistors: dissipation against the rating at temperature | rules_check r_power | netlist | a part choice, read from the netlist |
| 51 | 14 | 29 terminations: rated 0.2 W or more (R456, R101-R103) | rules_check r_power (R456 into a shorted jack) | netlist | revision 2 has R101-R103 in 0603, R456 in 1206 |
| 52 | 15 | 14 chokes: a bias choke's cold end gets its bypass | checks.py spare_caps (1.0 mm at each flip-flop feed string's rail end); rules_check choke_bypass (every choke, 5 mm) | checks.py | note 2 |
| 53 | 15 | 14 rework room: DNP shunt pads; capacitor pads at choke cold ends | checks.py spare_caps (the rail ends); the DNP shunt pads by hand (only where S6 finds one worth its capacitance) | checks.py | |
| 54 | 16 | 45 jacks: SMA jacks 14 mm apart along an edge | checks.py jack_spacing (MMCX-to-SMA reported) | checks.py | |
| 55 | 17 | 5 routing: vias as large as the room allows | checks.py power_vias: the shared via rule (trunk vias 0.60/0.30, 1.0 A a 0.30 mm drill at sim/pi's currents; every other power and ground via 0.45/0.25, smaller only with a listed reason) | checks.py | SIMULATION_PLAN 5's rule replaces "where room" with sizes by role |
| 56 | 17 | 5 routing: each ground pad gets its own via | checks.py gnd_pad_via (3 mm gated, 1.5 mm counted) | checks.py | |
| 57 | 17 | 5 routing: each rail's width against its class (VIO) | sim/pi/dc.py with VIO and +3V3 rows (the coordinator); checks.py rail_width (info) | tool | |
| 58 | 17 | 5 routing: RF taps and monitor lines in the RF class | none | by hand | the netlist's class field says it (gen/project.py's patterns); no tool asserts it for each TP_ net (rules_check netclass catches rails in Default, not taps) |
| 59 | 17 | 9 plug in: labelled test points with ground beside them | checks.py tp_ground; label_check (the labels) | checks.py | the 10 mm probe reach is mine, to be ruled (note 4) |
| 60 | 17 | 9 test points: every test point an MMCX jack, DNP, labelled | checks.py tp_ground; label_check | checks.py | |
| 61 | 17 | 10 gate 32: every RF segment: width, gap, ground under, fences (the fences fail) | none | by hand | measurable: fence density on outer RF runs (gate 32's 1.5 a mm, RC3_PLAN item 17's 1.2 mm) is in no tool; the audit's scratch measure is not ported (note 5) |
| 62 | 17 | 13 wide pads: void the plane under wide pads on fast lines | checks.py void_size | checks.py info | S6 sizes each void; the rule reports them |
| 63 | 17 | 13 EMC: stitch pour edges | checks.py edge_stitch (4.0 mm, the coordinator) | checks.py | RC2.1: 718 of 730 mm of edge in gaps |
| 64 | 17 | 14 lines: a ground via fence along RF lines | none | by hand | as row 61 |
| 65 | 17 | 14 thermal relief: solid ground on RF shunt parts' pads | none (checks.py shunt_gnd holds their via) | by hand | each pad's zone connection is readable from the board; no rule reads it |
| 66 | 17 | 14 SMA launch: through-hole MMCX taps treated as launches | checks.py void_size; S6's EM launch model | checks.py info | |
| 67 | 17 | 14 shunt ground: a via within 0.3 mm of each RF shunt part's ground pad | checks.py shunt_gnd | checks.py | |
| 68 | 17 | 14 stitching: lambda/20 near RF, lambda/6 elsewhere | checks.py edge_stitch (the edge band, as ruled) | checks.py | the pour interior (gate 30: 1.25 mm near RF, 4 mm elsewhere) is not measured |
| 69 | 17 | 15 vias: two vias at every layer change on a trunk | checks.py power_vias | checks.py | |
| 70 | 17 | 46 RF: MMCX test-point jacks have launch voids | checks.py void_size; S6 | checks.py info | |
| 71 | 17 | 46 PI: rails routed as power; trunks sized by current | sim/pi/dc.py (VIO and +3V3 rows); checks.py rail_width (info) | tool | |
| 72 | 18 | 8 JLCPCB options: merge BOM lines | rules_check bom counts the codes | by hand | a BOM choice, not measurable on the board |
| 73 | 18 | 8 Basic parts: Basic where the circuit allows | rules_check bom; Jason's yes line by line | by hand | as row 72 |
| 74 | T | 46 thermal: the cover's h per case, heat sources, hot-day bound | tools/podfix/thermal_gate.sh (T1); heater_tj.sh | tool | |

**Counts:** 74 rows. Gated: 35 by a checks.py rule, 19 by an existing tool, 7 by a netlist check (61 in all).
Reported by checks.py and not gated: 3 (the voids, rows 62, 66 and 70, which S6 sets). By hand: 10. Of those, 4 are
measurable and have no tool yet (rows 9, 61, 64, 65), 1 is measurable but has no ruled limit (16), 1 is readable from
the netlist and asserted by nothing (58), and 4 are not layout measures (17, 49, 72, 73). checks.py's drain_guard
(rule 24: no supply copper within 0.5 mm of a heater drain pour) holds T2's and the coordinator's ruling, not an
audit row.

**Notes:**
1. **Accepted at 0.38 mm** (the coordinator, 2026-12-01): J901 stays where it is on RC2.1. Its tab is 0.38 mm from the cold slot, above JLCPCB's 0.3 mm copper-to-routed-edge rule. A routed slot is the same milling as the outline, to which the edge-mounted GH tabs stand about 0.4 mm by design. A bridge under the tab would cost 0.15-0.2 ps of P2f, now 4.12 of 4.6. The rule: pad_to_slot holds 1.0 mm for every pad, and edge-mounted connector tabs, listed by name (J406, J901, J902), need 0.35 mm or more to any routed edge (tools/rc3/checks.py EDGE_TABS). (Before the ruling:) **J901 cannot meet pad_to_slot where it stands.** Its two mounting tabs span y 12.68-23.62 (10.94 mm) in the 12.0
   mm band between the outline's y 12 edge and the slot at y 24, so 1.0 mm on both sides needs 12.94 mm. D7's "1 mm
   north" puts the north tab 0.32 mm past the y 12 edge. Both tabs are also 0.39 mm from the east edge (x 80). The proof
   passes it only by moving J901 out of the band (1 mm west, 16 mm south).
2. **The Q and Q-bar strings are the other way round on the copper.** C286 and C386 sit 1.05 mm (edge to edge) from
   the Q-bar strings' rail ends (L291.1, L391.1, on F.Cu); the Q strings' rail ends (L288.1, L388.1, on B.Cu) have no
   capacitor within 6.9 mm. Revision 2's C289 and C389 are drawn on the Q-bar feeds. On RC2.1 all four strings fail
   the 1.0 mm (C286 and C386 by 0.05 mm).
3. The decoupling gate is 3 mm for every supply pin, as the audit measured; section 3 item 8 asks 1 mm at CML, LVPECL,
   PLL and RF pins and 2 mm at logic. Tightening is a ruling, not done here.
4. PROBE_REACH (10 mm) is my figure for a probe's ground-spring reach; the coordinator's words name no number.
5. Not in any gate yet: fence density along outer RF runs (rows 61, 64), the pour interior's stitching (gate 30), a
   Kelvin check at the current shunts (row 9), the shunt pads' solid connection (row 65), and the TP_ nets' class
   (row 58). Each is a small rule on checks.py's copper queries.
