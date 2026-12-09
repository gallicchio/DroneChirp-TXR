# RC3 gate map: each plan row against the code that measures it

Helper to Pod layout agent 19, 2026-12-09. Read-only work: nothing here changes a gate.

The rule (the coordinator, CostasLink-FMC rev B; ~/OpticsPCBs/CLAUDE_PCB.md, "Turn each of the last board's bench
findings into a gate on the routed copper"): for each row, name the file and line where it is met. This file does that
for docs/RC3_PLAN.md section 3 (18 items and the two thermal rows) and section 9 (the 74 audit rows). Where nothing
measures a row on copper, it says so and why.

Line numbers are what `grep -n` shows on 2026-12-09. They move when the files are edited.

Paths used below:

| Short name | File |
|---|---|
| checks.py | tools/rc3/checks.py (RULES at line 245) |
| clk_clear.py | tools/rc3/clk_clear.py |
| anchor_check.py | tools/rc3/anchor_check.py |
| kicad_pieces.py | tools/rc3/kicad_pieces.py |
| pair_skew.py | sim/pair_skew.py |
| launch_check.py | tools/launch_check.py (tools/pair_planes.py is a shim to its --pair-planes: pair_planes.py:23) |
| rules_check.py | tools/rules_check.py (RULES at line 1769; the pod's config at 132-134) |
| net_check.py, net_check_config.py | tools/net_check.py (the walk), tools/net_check_config.py (the RC3 paths, rc3_paths() at 152) |
| pcb_check.py | tools/pcb_check.py (KiCad's DRC with parity, line 119) |
| label_check.py | tools/label_check.py |
| dc.py, cases_pod.py | sim/pi/dc.py, sim/pi/cases_pod.py (the pod's rails; the RC3 changes in _rc3() at 119) |
| heater_tj.py | tools/podfix/heater_tj.py (run by tools/podfix/heater_tj.sh:32 with DRONECHIRP_REV=rc3) |
| thermal_timing.py | sim/thermal_timing.py (run by tools/podfix/thermal_gate.sh:19) |

## How the gates run today

- tools/rc3/gates.sh, which RC3_PLAN section 7 names as the routed-board runner, does not exist. No script runs the
  section 7 set on the routed board and stops on a failure. Each tool below is run by hand or by an agent.
- tools/rc3/gates_planned.sh runs on a planned board: checks.py with --report (line 24: never exits 1) and
  rules_check.py for spacing_3w, acid_trap, stitch, in5_split and drill_ar only, without --gate (line 28; rules_check.py
  exits 1 only with --gate, line 1881). tools/rc3/plan_gates.sh adds heater_tj.sh and thermal_gate.sh (lines 16-17).
- mfg/make_release.py runs pcb_check, label_check and net_check among its gates (lines 350-354) and pair_skew --gate
  (line 467). It does not run checks.py, rules_check.py, clk_clear.py, heater_tj.sh or thermal_gate.sh.
- rules_check.py's float_ctl, r_power, jack_dc, choke_bypass, fiducials, netclass and bom are run by no script today.
- gen/board.py:601-613 calls anchor_check.check() for RC3 (the call at 607) and stops before routing if a part has left
  its frozen row.

## 1. RC3_PLAN section 3

| # | Item (short) | Gate on routed copper: file:line (function) | What it measures and its limit | Notes |
|---|---|---|---|---|
| 1 | Heater arm line | No copper gate for the item. Netlist: net_check_config.py:159-164 (RC3-1 arm line, arm pull-down, set-line pull-downs, NRST capacitor), walked at net_check.py:291. | Each part on its net at its value (R536 2.2k, R552 1k, R548-R551 100k, C435 100nF). | On copper only HEAT_ARM's connectivity is measured: pcb_check.py:119 (DRC unconnected items), kicad_pieces.py:16 (nets in pieces). The pulls' and C435's placement at their pins has no distance check; anchor_check.py:21 holds them to their placement rows. BRINGUP step by hand. |
| 2 | Lane match 5 ps | pair_skew.py:356 (LANES, limit_ps 5.0, gate True), :411 (lane_rows), exit at :529 and :538. Relayed by checks.py:2249 (lane_match, LANE_LIMIT :244). | Data-minus-clock delay across the lanes on the routed copper, at every eps_eff corner; 5.0 ps or less. | checks.py reads pair_skew's JSON and does not recompute. |
| 3 | Flip-flop row | dc.py:408 (worst copper drop against limit_pct); +2V5_CML 1 % at cases_pod.py:45, waivers removed at :121-122, remote sense at R481.2 at :124. heater_tj.py:161 (two-line gate, limits at :136). checks.py:647 (decoupling). checks.py:1901 (drain_pour). | Drop 1 % at the sense point; pass-device Tj 125 C steady and under 150 C in the fault bound; each supply pin's capacitor within 3.0 mm (:96); 120 mm2 drain copper a device (:217). | Q501's site is placement; anchor_check.py:21 holds it to its row, and heater_tj.sh:18-25 stops if the Q50x are not where the placement puts them. |
| 4 | Converter, Kelvin taps, NTCs, tap switches, LTC6957-1 links, LDOs ahead of F401 | Kelvin taps: checks.py:1770 (kelvin; KELVIN_R 16.9k at :204, KELVIN_PINS at :208). The rest is netlist: net_check_config.py:169-182 (RC3-2), :194-202 (RC3-3), :175-176 (U404, U405 ahead of F401). | Kelvin: each tap's copper reaches +2V5_CML only through its pin-12 pad; 0 bad taps. Netlist: each path present. | The NTCs' 1.16 mm offset and the converter's zone are placement only (anchor_check.py:21). The LDOs' feed pour has no own row; dc.py's +5V row (cases_pod.py:84) solves +5V_SZG. Revision 9m's R295 and R395 are 16.9k, so the Kelvin rule finds them. |
| 5 | In4 patch under the connector-end pairs | launch_check.py:1404 (main_pair_planes at :1363; Scan at :1089). | A pair fails with a stretch of MIN_MM 1.0 mm (:1067) or more with no plane next to it; 0 pairs. | RX1 on In2 as a coupled pair has no gate of its own. |
| 6 | Fiducials, layer numbers, stack-up, J901 | checks.py:1324 (fiducials), :1356 (layer_marks; the (stackup) block at :1369), :1288 (pad_to_slot). Local fiducials: rules_check.py:864 (r_fiducials). | 3 fiducials a face with parts (:195); text on every copper layer and a stackup block; mounting tabs 1.0 mm from a slot or the outline (:188), edge-mounted tabs J406, J901, J902 0.35 mm (:193); two local fiducials within 6 mm of each fine-pitch part. | The plan names pcb_check for these. pcb_check.py has no fiducial, ladder or stackup test; checks.py does them. r_fiducials gates BGAs and 0.4 mm pitch, and only reports 0.5 mm pitch. No script runs it. J901 accepted at 0.38 mm (DECISIONS). |
| 7 | Uncoupled stretches; pair-to-pour | DRC rule "Pair to pour": hardware/DroneChirp-TXR.kicad_dru:10 (written by gen/project.py:84), run by pcb_check.py:119; a clearance error is also counted by checks.py:1059 (copper_short; types at :1056). | DIFF-class copper 0.35 mm from any zone. | Not found: "pair_skew's uncoupled column". pair_skew.py:192 (couple) finds each piece's coupled length and :217 uses it in the delay, but no uncoupled column is printed and no limit is held. No check found for "breakouts under 1.5 mm a leg". The DRC rule binds only if DIFF has nets (rules_check.py:997, see section 9 row 28). |
| 8 | Decoupling at its pins | checks.py:647 (decoupling), verdict at :690. | Each IC supply pin's nearest capacitor to GND on its rail, centre to centre; 0 pins over 3.0 mm (:96). | The 1 mm (CML, LVPECL, PLL, RF) and 2 mm (logic) anchors are reported, not gated (:100). "None bunched on the tongue" is not measured apart from the distance. |
| 9 | Exposed-pad ground vias | checks.py:774 (ep_vias); EP_MIN at :114-141, EP_EITHER :144, EP_POUR :148 (tested by ep_pour :729), paddles under the body :153. | Ground vias inside each exposed pad against its row; 0 short. | Today's rulings are in the code: ADCLK944 4, NB7V52M 4, ADL5904 2 (data sheets); TPS22975 (U516, U517) 0 in the pad plus a solid pour join and 2 vias within 1.5 mm; ADS112C04 1 in the pad or the pour condition. Still guesses: LMX2572, STM32G071, PE42540 (:129-131) and the defaults for parts with no row (:106-107). |
| 10 | No via in a component pad | checks.py:818 (via_in_pad). Measured, not gated. | Via holes inside ordinary SMD pads, listed. | Since the owner's ruling of 2026-12-01 (Epoxy Filled & Capped is the 6-layer default), the rule returns info (:856): vias in pads are listed for the order, not failed. |
| 11 | A ground via within 1 mm of each fast via | launch_check.py:421 (return_vias): distance at :446 (RETURN_REACH 1.0, :368), joining at :406 (_unjoined_layers) and :470 (UNJOINED). checks.py:862 (fast_return, :160). | Each fast-net via has a GND via within 1.0 mm, joined to every ground fill it passes; 0 failures. | launch_check.py has no accept list today. Fast vias inside EM-verified boxes close only by S6's EM run on the closed board (DECISIONS, the finish bar). |
| 12 | Ground under CLK_Q2; J801's launch | launch_check.py:1404 (pair_planes; CLK_Q2 is in pair_skew.py:53). checks.py:1205 (sma_legs). | No 1 mm stretch with no plane next to the pair; no third net's track or via inside any SMA's leg circle, any layer. | The plan's "launch_check legs check (new)" was not written in launch_check.py; checks.py's sma_legs does it. pair_planes accepts any fill (ground or a supply pour) as the reference; it does not ask for In3 ground. |
| 13 | Series capacitor on J702, J802 | No copper gate. Netlist: net_check_config.py:184-185 (C740, C840 100pF); rules_check.py:660 (r_jack_dc). | The capacitor on the path. | A part on a net; placement "beside each 1 k" has no check. |
| 14 | Parts at their power | No copper gate. rules_check.py:691 (r_r_power). | Each resistor's dissipation against its package rating. | Netlist and power, not layout. The Kelvin sense to the sense resistors has no check (section 9 row 9). |
| 15 | Bypass at each feed string's rail end | checks.py:2084 (spare_caps; strings found by feed_strings :2058). Also rules_check.py:600 (r_choke_bypass). | A capacitor within 1.0 mm edge to edge of each string's rail-end pad (:229), its ground pad within 1.5 mm of a via (:186); r_choke_bypass: 5 mm (:60). | r_choke_bypass is run by no script. The P27 rerun follows tools/podfix/bank_diff.py, which is not a pass/fail on this item. |
| 16 | SMA spacing | checks.py:1259 (jack_spacing). | Edge SMA pitch 14.0 mm or more (:187). | rules_check.py:827 (r_jack_spacing) also exists; no script runs it. |
| 17 | Vias, grounds, fences, classes | checks.py:942 (power_vias); :1171 (gnd_pad_via); :1378 (shunt_gnd); :2007 (tp_ground). | Trunk vias 0.60/0.30 (:172, :175), others 0.45/0.25 (:178), a second via within 1.5 mm (:183), 1.0 A a 0.30 mm drill (:176); ground pad to via under 3.0 mm gated, 1.5 mm counted (:185-186); RF shunt ground pad edge to via centre 0.3 mm (:196); test points' grounds. | No gate for fence density (1.2 mm on outer RF runs) or for TP_ nets in the RF class. Shunt and ground-pad items inside EM-verified boxes close by S6's EM run (the finish bar). |
| 18 | Basic-parts pass | No copper gate. rules_check.py:777 (r_bom). | Counts Basic and Extended codes. | A BOM choice. |
| T | Heater and sensor re-rank | thermal_timing.py:690 (gate verdict; Ls limit LEVEL_GATE :151); heater_tj.py:161; checks.py:1901 (drain_pour); checks.py:1101 (drain_guard). | P2f 4.6 ps or less and Ls 0.030 dB or less, worst over the cover's variants; Tj as item 3; 120 mm2 a device; no supply copper within 0.5 mm of a drain pour (:182). | P3 10.6 ps is a target (thermal_timing.py:105), not in the gate line. No check found for "no trunk and no +2V5_CML feed under the 3 mm square below either transmit flip-flop". The parts' boxes (+-2 mm, +-1 mm) are placement only (anchor_check.py:21). |
| T | The 3.3 V string | checks.py:1811 (heat33_path; FEED_CONN J1 :213, SERIES :214); heater_tj.py:161 (group 1 at 3.465 V, :132-137). Netlist: net_check_config.py:209. | The 3.3 V string's copper meets its feed's other copper only at J1's pads, through U517 and NT401; 0 strings sharing copper. | Not found: the dc.py row for "the 3.3 V pin's total at full heat 1.6 A or less". dc.py has no pin-total row. cases_pod.py:134 adds R511's 0.75 A to the +3V3 drop row, which gates the 3 % drop, not the pin's current. |

Section 3: 20 rows. 15 name a gate on the routed board at a file:line; 3 of those are partial (7, 17, and the
second T row). 5 have no copper gate: 1, 13, 14 and 18 are netlist or BOM checks, and 10 is measured but not gated.

## 2. RC3_PLAN section 9 (the 74 audit rows)

Kind is what the code does today, which differs from section 9 in rows 3 and 40.

| # | Audit row (short) | Gate: file:line | Kind | Notes |
|---|---|---|---|---|
| 1 | 4 schematics: no floating inputs (HEAT1_SET-HEAT4_SET) | net_check_config.py:162-163 (RC3-1 set line pull-downs), walked at net_check.py:291; rules_check.py:742 (r_float_ctl) | netlist | Parts on nets; no copper to measure. |
| 2 | 31 host absent: every host line safe with its driver absent | net_check_config.py:159-164 | netlist | As row 1. |
| 3 | 31 host absent: PLL_SYNC, PLL_SYSREFREQ, SPI_SCK, SPI_MOSI | checks.py:2182 (pulldowns; nets :240, 100 k :241); net_check_config.py:187-189 (RC3-2 R145-R148 pull-down) | netlist (inside checks.py) | pulldowns reads the netlist, not copper. Section 9 says net_check has no row for these four; it now has. |
| 4 | 46 lanes: lanes matched in delay | pair_skew.py:356, :411, :529, :538; checks.py:2249 (relay) | tool | Measured on the routed copper. |
| 5 | 45 routes: a new gate's limit is not set so today's board passes | pair_skew.py:356 (5.0 ps); heater_tj.py:136 (125 C, 150 C) | tool | A process rule; the limits are constants fixed before RC3 is measured. |
| 6 | 3 parts: power parts' dissipation at the worst case | heater_tj.py:161; rules_check.py:691 (r_r_power, the 2512 strings) | tool | heater_tj reads the board's collector copper; r_r_power is netlist only. |
| 7 | 12 semiconductors: Tj from the real copper | checks.py:1901 (drain_pour, 120 mm2 :217); heater_tj.py:161 | checks.py | |
| 8 | 14 RF decoupling: the six capacitors dropped on RC2 | checks.py:647 (decoupling) | checks.py | Their presence is the netlist's. |
| 9 | 14a Kelvin: a Kelvin connection to every current shunt | none | by hand | checks.py:1770 (kelvin) walks a tap's copper, but only for the +2V5_CML taps (KELVIN_PINS :208), not the INA3221 sense pins. Not written. |
| 10 | 15 drop: each rail's drop at full current | dc.py:408; limits cases_pod.py:45, :55, :61, :68 (1 %), :73, :84 (3 %); waivers removed at :121-122 | tool | |
| 11 | 15 pass transistor: half current, copper, drive | heater_tj.py:161; checks.py:1901 | tool | The drive by hand; net_check_config.py:214 checks U501 on +5V (netlist). |
| 12 | 27 bench: a placement finding is a change | checks.py:647; dc.py:408 with cases_pod.py:124 (sense at R481.2) | checks.py | A process rule; its two instances are gated. |
| 13 | 36 heaters: count and Tj after zone changes | heater_tj.py:161; thermal_timing.py:690 | tool | |
| 14 | 45 copper: low-noise LDOs at their loads | dc.py:408 with cases_pod.py:124 | tool | SNS_CML in the netlist: net_check_config.py:169. |
| 15 | 4 schematics: PTC hold current against the draw, warm | net_check_config.py:175-176 (U404, U405 ahead of F401) | netlist | The warm derating is arithmetic on F401's curve, not copper. |
| 16 | 14a ground: ground under ADC inputs and detector outputs | none | by hand | checks.py:2115 (cp_ground) could take DET_A and DET_B; no limit is ruled. |
| 17 | 45 power: the carrier's limits as a budget | none | by hand | A budget, not a layout measure. The dc.py row for the 3.3 V pin's 1.6 A, which section 9 says feeds it, was not found. |
| 18 | 45 states: every rule in every power state (F401 open) | net_check_config.py:175-176 | netlist | |
| 19 | 13 return path: no plane under the pairs at the connector end | launch_check.py:1404 (MIN_MM :1067) | tool | |
| 20 | 5 routing: three fiducials | checks.py:1324 (3 a face, :195) | checks.py | |
| 21 | 5 routing: three local fiducials round each fine-pitch part | rules_check.py:864 (r_fiducials) | tool | Gates BGAs and 0.4 mm pitch; 0.5 mm pitch reported. No script runs it. |
| 22 | 5 routing: layer number on every layer | checks.py:1356 (layer_marks) | checks.py | |
| 23 | 8 order form: stack-up in the board file | checks.py:1369 | checks.py | Its numbers against gen/board.py STACKUP by hand. |
| 24 | 10 gate 15: fiducials and layer markers | checks.py:1324, :1356 | checks.py | |
| 25 | 20 fiducials: exist and stand clear of parts | checks.py:1324 | checks.py | Count only; the clearance to parts by hand. |
| 26 | 46 edges: pads against edges and slots (J901) | checks.py:1288 (pad_to_slot; :188, :193) | checks.py | J901 accepted at 0.38 mm. |
| 27 | 45 stack: stack-up in the file and on the order page | checks.py:1369 | checks.py | The order page by the owner. |
| 28 | 10 gate 20: every net class binds its nets | rules_check.py:997 (r_netclass) | tool (board file) | Reads the board's classes and .kicad_dru, not geometry. No script runs it. |
| 29 | 11 zone fills: every class the .kicad_dru names has nets | rules_check.py:997 | tool (board file) | As row 28. |
| 30 | 13 pairs: coupled impedance; pair-to-pour gap | hardware/DroneChirp-TXR.kicad_dru:10 via pcb_check.py:119; checks.py:1059 (copper_short) | tool | pair_skew's "uncoupled column" not found (see section 3 item 7). |
| 31 | 45 classes: class membership net by net | rules_check.py:997 | tool (board file) | As row 28. |
| 32 | 5 routing: decoupling at the pins | checks.py:647 (3.0 mm :96; verdict :690) | checks.py | |
| 33 | 10 gate 26-28: bypass distance to its pad | checks.py:647 | checks.py | |
| 34 | 13 PI: smallest parts nearest | checks.py:647 | checks.py | The order of values at a pin is not measured. |
| 35 | 13 PI: every VIO chip has a capacitor | checks.py:647 (VIO pins included, :653) | checks.py | |
| 36 | 14 RF decoupling: RF supply pins within 1 mm | checks.py:647 at 3 mm | checks.py | 1 mm and 2 mm targets reported, not gated (:100). |
| 37 | 45 pin distance: bypass at the supply pins | checks.py:647 | checks.py | |
| 38 | 10 gate 21: exposed-pad via count against the land pattern | checks.py:774 (ep_vias; EP_MIN :114-141, EP_EITHER :144, EP_POUR :148, ep_pour :729, paddles :153) | checks.py | Three named guesses remain (:129-131), not four, plus the defaults (:106-107). |
| 39 | 12 regulators: ground vias at U404-U406 | checks.py:774 (TPS7A94 4, :115); checks.py:1171 (gnd_pad_via) | checks.py | |
| 40 | 29 via in pad: no via hole in an SMD pad | checks.py:818 (via_in_pad) | checks.py info | Listed for the order, not failed (:856; the owner's ruling, 2026-12-01). Section 9 counts it as gated. |
| 41 | 10 DroneChirp: a ground via within 1.0 mm of each fast via, joined | launch_check.py:421 (:446, :406, :470); checks.py:862 (fast_return) | tool | Vias in EM-verified boxes close by S6's EM run. |
| 42 | 11 zone fills: a via joins a fill only outside every rule area | launch_check.py:406 (_unjoined_layers), reported at :470 | tool | |
| 43 | 13 return path: ground via within 1 mm at every fast layer change | checks.py:862 (:160) | checks.py | As row 41 for EM boxes. |
| 44 | 46 PI: ground via within about 1 mm of every fast via | checks.py:862 | checks.py | As row 41. |
| 45 | 13 return path: never across a void (CLK_Q2) | launch_check.py:1404 (CLK_Q2 in pair_skew.py:53) | tool | Any fill counts as the reference (section 3 item 12). |
| 46 | 14 SMA launch: nothing inside the legs | checks.py:1205 (sma_legs) | checks.py | |
| 47 | 14a ground: under loop filters and tuning voltages | checks.py:2115 (cp_ground) | checks.py | |
| 48 | 9 tap DC path: series capacitor on the sampler taps | net_check_config.py:184-185; rules_check.py:660 (r_jack_dc) | netlist | |
| 49 | 6 silkscreen: a limit on the board checks the circuit | none | by hand | The arithmetic is docs/HARNESS.md's; label_check.py:87 only finds the label. |
| 50 | 12 resistors: dissipation against rating at temperature | rules_check.py:691 (r_r_power) | netlist | |
| 51 | 29 terminations: rated 0.2 W or more | rules_check.py:691 | netlist | |
| 52 | 14 chokes: a bias choke's cold end gets its bypass | checks.py:2084 (spare_caps, :229); rules_check.py:600 (r_choke_bypass, 5 mm :60) | checks.py | r_choke_bypass is run by no script. |
| 53 | 14 rework room: DNP shunt pads; pads at choke cold ends | checks.py:2084 | checks.py | DNP shunt pads by hand. |
| 54 | 45 jacks: SMA jacks 14 mm apart | checks.py:1259 (jack_spacing, :187) | checks.py | |
| 55 | 5 routing: vias as large as the room allows | checks.py:942 (power_vias; :172-179, :183) | checks.py | |
| 56 | 5 routing: each ground pad its own via | checks.py:1171 (gnd_pad_via; :185, :186) | checks.py | LFCG/LFCV ground lands in EM boxes close by S6's EM run. |
| 57 | 5 routing: each rail's width against its class (VIO) | dc.py:408 for +3V3 (cases_pod.py:73); checks.py:1411 (rail_width, info; VIO 0.3 mm :200) | tool | No VIO row found in cases_pod.py: dc.py does not solve VIO. Only rail_width reports VIO, not gated. |
| 58 | 5 routing: RF taps and monitor lines in the RF class | none | by hand | gen/project.py's patterns set it; rules_check.py:997 catches rails in Default, not taps. |
| 59 | 9 plug in: labelled test points with ground beside them | checks.py:2007 (tp_ground; 10 mm :224); label_check.py:87 | checks.py | The 10 mm is the agent's figure, not ruled. |
| 60 | 9 test points: every test point an MMCX jack, DNP, labelled | checks.py:2007; label_check.py:87 | checks.py | |
| 61 | 10 gate 32: every RF segment: width, gap, ground under, fences | none | by hand | Fence density is in no tool. |
| 62 | 13 wide pads: void the plane under wide pads | checks.py:2204 (void_size) | checks.py info | S6 sets the voids. |
| 63 | 13 EMC: stitch pour edges | checks.py:1944 (edge_stitch; 4.0 mm :219, band 1.5 mm :222) | checks.py | Only a plan change closes the gaps left (the finish bar). The J701/J801 vias go to S6. |
| 64 | 14 lines: a ground via fence along RF lines | none | by hand | rules_check.py:1620 (r_stitch) asks a ground via within 3 mm of each fast or RF track point. That is not a fence. |
| 65 | 14 thermal relief: solid ground on RF shunt pads | none | by hand | Readable from the board; checks.py:729 (ep_pour) reads a pad's zone connection, for exposed pads only. |
| 66 | 14 SMA launch: MMCX taps treated as launches | checks.py:2204 | checks.py info | S6's EM launch model. |
| 67 | 14 shunt ground: a via within 0.3 mm of each RF shunt part's ground pad | checks.py:1378 (shunt_gnd, :196) | checks.py | Parts in EM boxes close by S6's EM run. |
| 68 | 14 stitching: lambda/20 near RF, lambda/6 elsewhere | checks.py:1944 (the edge band) | checks.py | The pour interior is not in checks.py. rules_check.py:1620 (r_stitch) measures 3 mm near fast and RF tracks, looser than gate 30's 1.25 mm. |
| 69 | 15 vias: two at every layer change on a trunk | checks.py:942 (:183) | checks.py | |
| 70 | 46 RF: MMCX test-point jacks have launch voids | checks.py:2204 | checks.py info | |
| 71 | 46 PI: rails routed as power; trunks sized by current | dc.py:408 (+3V3, cases_pod.py:73); dc.py:203 (hot_spots: IPC rise per track, 1.0 A a via); checks.py:1411 (info) | tool | No VIO row (row 57). |
| 72 | 8 JLCPCB options: merge BOM lines | rules_check.py:777 (r_bom counts the codes) | by hand | A BOM choice, not on the board. |
| 73 | 8 Basic parts: Basic where the circuit allows | rules_check.py:777 | by hand | As row 72; the owner's yes line by line. |
| 74 | 46 thermal: the cover's h, heat sources, hot-day bound | thermal_timing.py:690; heater_tj.py:161 | tool | |

Section 9: 74 rows. 66 name a file:line. 52 of those gate on the routed board (49 on copper, 3 on the board file's
net classes: 28, 29, 31). 8 are netlist checks, 4 are measured and not gated, and 2 (72, 73) are BOM counts. 8 rows
have no file:line (9, 16, 17, 49, 58, 61, 64, 65).

## 3. Rows with no gate on the routed copper

Netlist only (parts on nets, no copper to measure):
- Section 3 items 1, 13, 14.
- Section 9 rows 1, 2, 3, 15, 18, 48, 50, 51. Row 3's rule sits in checks.py but reads the netlist.

Measured on copper, not gated:
- Section 3 item 10 and section 9 row 40: via in pad is listed for the order since the 2026-12-01 ruling.
- Section 9 rows 62, 66, 70: the voids, which S6 sets.

No tool, with the reason:
- Row 9, Kelvin at the current shunts: measurable; kelvin() could be pointed at the INA3221 sense pins. Not written.
- Row 16, ground under DET_A and DET_B: measurable with cp_ground(); no limit is ruled.
- Row 17, the carrier's power limits: a budget, not a layout measure.
- Row 49, a silk limit checked against the circuit: arithmetic in docs/HARNESS.md; label_check only finds the label.
- Row 58, TP_ nets in the RF class: readable from the netlist and the board's classes; nothing asserts it.
- Rows 61 and 64, fences on outer RF runs (section 3 item 17's 1.2 mm): measurable; in no tool.
- Row 65, solid zone connection on RF shunt pads: readable from the board; no rule reads it.
- Rows 72 and 73, section 3 item 18: BOM choices, not on the board.

Parts of rows that are not measured:
- Section 3 item 8 and row 36: the 1 mm and 2 mm anchors are reported, not gated (the gate is 3 mm).
- Section 3 row T: the 3 mm square under each transmit flip-flop has no keep-out check; P3 10.6 ps is a target.
- Row 68: the pour interior's stitching at gate 30's 1.25 mm.
- Rows 23, 25, 27, 34, 53: the hand parts named in each row.

## 4. Cited gates I could not find at a file:line

- "pair_skew's uncoupled column" (section 3 item 7; section 9 row 30). pair_skew.py computes coupled length for the
  delay (192, 217) but prints no uncoupled column and holds no limit.
- "Breakouts under 1.5 mm a leg" (section 3 item 7). No check found.
- "dc.py, a new row" for the 3.3 V pin's 1.6 A total (section 3 second T row; cited in section 9 row 17). Not in dc.py
  or cases_pod.py.
- dc.py's VIO row (section 9 rows 57, 71, "VIO and +3V3 rows"). cases_pod.py has no VIO rail; the +3V3 row is at 73.
- "launch_check legs check (new)" (section 3 item 12). Not in launch_check.py; checks.py:1205 (sma_legs) does it.
- "pcb_check: fiducial count per face, the ladder, m_HasStackup" (section 3 item 6). Not in pcb_check.py; checks.py
  does it (1324, 1356, 1369).
- tools/rc3/gates.sh (section 7 and section 5 step 8). The file does not exist.
- "launch_check --return-vias: 0 failures without the accept list" (section 3 item 11). launch_check.py has no accept
  list; the gate is 0 failures as written.

## 5. Gates added since section 9, not tied to one row

| Gate | file:line | What it measures | Run by |
|---|---|---|---|
| Clocks against switching nets (the coordinator, 2026-12-09) | clk_clear.py:66 (main); test at :90, fail at :97; limits at :37-39 | A clock net's copper within 0.5 mm, edge to edge, of SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL or a PWM line, same layer or In2/In3 facing, within 30 degrees of parallel, for 1.0 mm or more, fails. Slow nets are listed, not gated. | No script. |
| Parts on their frozen rows | anchor_check.py:21 (check) | Each part's position (0.01 mm), rotation and side against the placement. | gen/board.py:607 before routing; by hand on a finished board (main at :58). |
| Nets in pieces | kicad_pieces.py:16 (pieces) | KiCad's DRC unconnected items after the refill, by net. | No script. |
| Drain guard | checks.py:1101 (drain_guard) | Supply copper within 0.5 mm of a heater drain pour (T2 and the coordinator). | checks.py. |
| Copper shorts | checks.py:1059 (copper_short) | KiCad's DRC shorts, crossings and clearance errors; 0. | checks.py. |
| JLC multilayer rows | rules_check.py:1686 (in5_split; the pod's In3 over In2 at :133), :1535 (spacing_3w), :1582 (acid_trap), :1620 (stitch), :1734 (drill_ar) | In5_split stays a gate on the pod (the coordinator, 2026-12-09): fast tracks on In3 crossing an In2 zone edge. | gates_planned.sh:28, reported only. |

tools/rc3/checks_proof.py plants a fault for each copper rule of checks.py (its case_* functions, lines 152-665).
