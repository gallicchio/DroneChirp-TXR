# RC3 gate map: each plan row against the code that measures it

Helper to Pod layout agent 19, 2026-12-09. Read-only work: nothing here changes a gate.

The rule (the coordinator, CostasLink-FMC rev B; ~/OpticsPCBs/CLAUDE_PCB.md, "Turn each of the last board's bench
findings into a gate on the routed copper"): for each row, name the file and line where it is met. This file does that
for docs/RC3_PLAN.md section 3 (18 items and the two thermal rows) and section 9 (the 74 audit rows). Where nothing
measures a row on copper, it says so and why.

Line numbers are what `grep -n` shows on 2026-12-09. They move when the files are edited.

**Updated 2026-12-09 (helper to Pod layout agent 20):** tools/rc3/gates.sh now exists and runs RC3_PLAN section 7 on
a routed board; finish.sh calls it; every runner reads its tools' exit codes and fails on a tool error. The two
patches to shared files are applied (the coordinator, parity passing): sim/pair_skew.py's uncoupled column, and
sim/pi/cases_pod.py's VIO rail and 3.3 V pin total with dc.py's pin row and pdn.py skipping a DC-only rail. Lines once
cited "(patched)" are those files' lines now; dc.py's verdict line moved from :408 to :425 and cases_pod.py's _rc3()
from :119 to :141. After the coordinator's ruling "Two gates Pod layout agent 20 found unwritten" (DECISIONS.md, the
last item), checks.py has two more rules: fence_density (26) and uncoupled (27, the uncoupled column gated for the
transceiver lanes and the 3.75 GHz clocks). Section 4 lists every cited gate's status.

Paths used below:

| Short name | File |
|---|---|
| checks.py | tools/rc3/checks.py (RULES at line 272) |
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
| gates.sh | tools/rc3/gates.sh (the routed-board runner; 2026-12-09) |
| gate_lib.sh | tools/rc3/gate_lib.sh (the verdict-or-error tests gates.sh, gates_planned.sh and plan_gates.sh share) |

## How the gates run today

- **tools/rc3/gates.sh BOARD OUTDIR [PLACEMENT]** (2026-12-09) runs RC3_PLAN section 7 on a routed board, each tool into
  its own log in OUTDIR, and writes OUTDIR/gates.txt: first the lines finish.sh wrote until today, unchanged, then the
  added gates' lines, then a table with one line a gate ("gate NAME exit RC VERDICT note") and one "ERROR gate:
  reason" line for each tool error. Exit 0 when every gate passes, 1 when a gate FAILs, 2 on any tool error.
  - The finish's gates, in finish.sh's old order: kicad_pieces --refill (gates.sh:62), pair_skew --gate (:67),
    checks.py with pair_skew's JSON (:75), clk_clear, analog_ref, mask_dams (:90), anchor_check with TP424 allowed
    (:106), rules_check's JLC rows (:121), pi_post.sh's DC, PDN, jitter and cavities (:124, read by gate_lib.sh:61),
    heater_tj.sh (:129), thermal_gate.sh (:133).
  - Added (section 7's gates no script ran, and section 9's rules_check rows): rules_check's float_ctl, r_power,
    jack_dc, choke_bypass, fiducials, netclass and bom (:137); launch_check --return-vias and --in2 (:139),
    --gnss-keepout (:148); pair_planes --gate (:155); label_check (:160); translate_board --check (:165); KiCad's DRC
    with schematic parity through tools/podfix/parity.sh (:183), against the frozen sheets whose netlist.net is the
    board's (build/rc3/frozen_hw_rc3_*; or $GATES_SHEETS); cavity.py's flags and jitter.py's report.
  - Not run: bank_diff per kept box (each changed box goes to S6, a ruling per box) and section 7's RC3-against-RC2.1
    table (checks.py --compare covers checks.py's rules only).
  - **A verdict and a tool error** (gate_lib.sh:37 gl_err, :55 gl_rc): a tool error is a Python traceback, an exit
    code the tool gives no verdict with, a missing, empty or stale output (each output is removed first and must be
    written after the run starts), no summary line, or a verdict line that disagrees with the exit code. How each tool
    gives its verdict decides the test:
    - kicad_pieces.py exits 0 whatever it finds: its count of nets in pieces is the verdict (0 to pass).
    - pair_skew --gate, clk_clear, analog_ref, mask_dams, anchor_check, heater_tj.sh, thermal_gate.sh, launch_check,
      pair_planes --gate, label_check and translate_board --check exit 1 on a FAIL, and on a crash too: the summary
      line must be there and its count must agree with the exit code.
    - checks.py (without --report) exits 1 when a gated rule fails, and on a usage error: its "N rules, F FAIL" line
      decides. A rule that should gate and comes back "info" measured nothing (no pair_skew JSON, a part it looks for
      not on the board): an ERROR named checks.RULE (gates.sh:80-84). via_in_pad, rail_width and void_size are info by
      design.
    - rules_check runs without --gate, so it exits 0 whatever it finds (any other exit is an error); a rule asked for
      that prints no PASS/FAIL/note row (skipped: no netlist) is an ERROR.
    - pi_post.sh exits 0 whatever its models do, so each model's log and JSON are read (gate_lib.sh:61-96): dc.py's
      rails' "(limit ...) -> PASS/FAIL" rows, "FAIL IPC" and "via over 1.0 A" lines are verdicts, "NOT SOLVED" and
      "MODEL GAP" are errors; dc.py's pin row (the 3.3 V pin's total against 1.6 A) is its own gate, dc_pin
      (gate_lib.sh:78-85): its "-> FAIL" makes the runner exit 1, and an RC3 log with no pin row is an ERROR; pdn.py's
      "-> FAIL" ports; cavity.py's "N flagged"; jitter.py prints no verdict (info).
    - parity.sh exits 0 whatever DRC finds: pcb_check's "DRC: N items" line is the verdict (0 to pass).
- tools/rc3/finish.sh's gate block moved to gates.sh: finish.sh calls gates.sh LAST_BOARD build/rc3/finish/TAG/gates
  (finish.sh:44), writes build/rc3/finish/TAG/gates.txt as gates.sh's under its own first line, and exits with
  gates.sh's code (2 also when a step writes no board). The sim/pi tag stays rc3_fin_TAG.
- tools/rc3/gates_planned.sh (planned board) reads the same way: pi_post's models (gates_planned.sh:33), checks.py
  --report (exits 0 always: any other exit is an error), rules_check's JLC rows without --gate, and DRC's clearance and
  short items from parity.sh's drc.json; it prints its table and exits 0, 1 or 2. tools/rc3/plan_gates.sh stops if
  fill_planned.sh writes no board, records gates_planned.sh's exit 2 as an ERROR, and judges heater_tj.sh (:35) and
  thermal_gate.sh (:38) as gates.sh does; it exits 0, 1 or 2.
- mfg/make_release.py runs pcb_check, label_check and net_check among its gates (lines 350-354) and pair_skew --gate
  (line 467). It does not run checks.py, rules_check.py, clk_clear.py, heater_tj.sh or thermal_gate.sh.
- gen/board.py:601-613 calls anchor_check.check() for RC3 (the call at 607) and stops before routing if a part has left
  its frozen row.
- **The test (dry_x3's finished board, build/rc3/finish/gates_test/gates.txt):** the lines finish.sh wrote are the same
  as build/rc3/finish/dry_x3/gates.txt but one: lane_match now reads pair_skew's JSON (PASS, 1.4 ps; dry_x3's checks.json is 20 s
  older than its pair_skew.json, so its lane_match found no JSON and said "info", which nothing caught). gates.sh exits 2 on one tool
  error, dc.py's "MODEL GAP: heater 4 Net-(R545-Pad2)" (the R546 to R545 link not joined in the solve, while KiCad's
  DRC does not list the net in pieces; dry_x3's own dc log has it too). Its verdicts are in section 4's last list.

## 1. RC3_PLAN section 3

| # | Item (short) | Gate on routed copper: file:line (function) | What it measures and its limit | Notes |
|---|---|---|---|---|
| 1 | Heater arm line | No copper gate for the item. Netlist: net_check_config.py:159-164 (RC3-1 arm line, arm pull-down, set-line pull-downs, NRST capacitor), walked at net_check.py:291. | Each part on its net at its value (R536 2.2k, R552 1k, R548-R551 100k, C435 100nF). | On copper only HEAT_ARM's connectivity is measured: pcb_check.py:119 (DRC unconnected items), kicad_pieces.py:16 (nets in pieces). The pulls' and C435's placement at their pins has no distance check; anchor_check.py:21 holds them to their placement rows. BRINGUP step by hand. |
| 2 | Lane match 5 ps | pair_skew.py:356 (LANES, limit_ps 5.0, gate True), :411 (lane_rows), exit at :529 and :538. Relayed by checks.py:2276 (lane_match, LANE_LIMIT :253). | Data-minus-clock delay across the lanes on the routed copper, at every eps_eff corner; 5.0 ps or less. | checks.py reads pair_skew's JSON and does not recompute. |
| 3 | Flip-flop row | dc.py:408 (worst copper drop against limit_pct); +2V5_CML 1 % at cases_pod.py:45, waivers removed at :121-122, remote sense at R481.2 at :124. heater_tj.py:161 (two-line gate, limits at :136). checks.py:674 (decoupling). checks.py:1928 (drain_pour). | Drop 1 % at the sense point; pass-device Tj 125 C steady and under 150 C in the fault bound; each supply pin's capacitor within 3.0 mm (:105); 120 mm2 drain copper a device (:226). | Q501's site is placement; anchor_check.py:21 holds it to its row, and heater_tj.sh:18-25 stops if the Q50x are not where the placement puts them. |
| 4 | Converter, Kelvin taps, NTCs, tap switches, LTC6957-1 links, LDOs ahead of F401 | Kelvin taps: checks.py:1797 (kelvin; KELVIN_R 16.9k at :213, KELVIN_PINS at :217). The rest is netlist: net_check_config.py:169-182 (RC3-2), :194-202 (RC3-3), :175-176 (U404, U405 ahead of F401). | Kelvin: each tap's copper reaches +2V5_CML only through its pin-12 pad; 0 bad taps. Netlist: each path present. | The NTCs' 1.16 mm offset and the converter's zone are placement only (anchor_check.py:21). The LDOs' feed pour has no own row; dc.py's +5V row (cases_pod.py:84) solves +5V_SZG. Revision 9m's R295 and R395 are 16.9k, so the Kelvin rule finds them. |
| 5 | In4 patch under the connector-end pairs | launch_check.py:1404 (main_pair_planes at :1363; Scan at :1089). | A pair fails with a stretch of MIN_MM 1.0 mm (:1067) or more with no plane next to it; 0 pairs. | RX1 on In2 as a coupled pair has no gate of its own. |
| 6 | Fiducials, layer numbers, stack-up, J901 | checks.py:1351 (fiducials), :1383 (layer_marks; the (stackup) block at :1396), :1315 (pad_to_slot). Local fiducials: rules_check.py:864 (r_fiducials), run by gates.sh:137. | 3 fiducials a face with parts (:195); text on every copper layer and a stackup block; mounting tabs 1.0 mm from a slot or the outline (:188), edge-mounted tabs J406, J901, J902 0.35 mm (:193); two local fiducials within 6 mm of each fine-pitch part. | RC3_PLAN's gate column now cites checks.py (it named pcb_check, which has no fiducial, ladder or stackup test). r_fiducials gates BGAs and 0.4 mm pitch, and only reports 0.5 mm pitch. J901 accepted at 0.38 mm (DECISIONS). |
| 7 | Uncoupled stretches; pair-to-pour | Uncoupled column: pair_skew.py:246 (uncoupled), :586 (each pair's row), :618 (uncoupled_summary). Gated by checks.py:2440 (uncoupled, rule 27; UNC_LIMIT 1.5 mm :265, the gated pairs :267-271, :2474-2483, verdict :2500), reading pair_skew's JSON. DRC rule "Pair to pour": hardware/DroneChirp-TXR.kicad_dru:10 (written by gen/project.py:84), run by pcb_check.py:119 (gates.sh:183); a clearance error is also counted by checks.py:1086 (copper_short; types at :1083). | Each leg's copper not beside its partner by the delay's own coupling test (same layer, 5 deg, 0.20 mm edge to edge): its total and longest stretch. Gated (the coordinator, 2026-12-09): a leg's longest stretch 1.5 mm or less on the transceiver lanes and loop lines (TX0, TX1, RX0, RX1, LOOP0, LOOP1: gen/rc3_lanes.json's names) and pair_skew's 3.75 GHz clock pairs (TX clocks lanes 0 and 1, sampler clocks 0 and 1, RFoutA to the ADCLK944); a gated pair not followed fails. Every other pair reported. DIFF-class copper 0.35 mm from any zone. | dry_x3 and c15h_s13 alike: 11 of 11 gated pairs fail (section 4 has each with its position, and the hand check of the worst). Reported: 12 others, longest 13.6 mm (the R143/R144 links to OSCin). The DRC rule binds only if DIFF has nets (rules_check.py:997, see section 9 row 28). |
| 8 | Decoupling at its pins | checks.py:674 (decoupling), verdict at :717. | Each IC supply pin's nearest capacitor to GND on its rail, centre to centre; 0 pins over 3.0 mm (:105). | The 1 mm (CML, LVPECL, PLL, RF) and 2 mm (logic) anchors are reported, not gated (:109). "None bunched on the tongue" is not measured apart from the distance. |
| 9 | Exposed-pad ground vias | checks.py:801 (ep_vias); EP_MIN at :123-150, EP_EITHER :153, EP_POUR :157 (tested by ep_pour :756), paddles under the body :162. | Ground vias inside each exposed pad against its row; 0 short. | Today's rulings are in the code: ADCLK944 4, NB7V52M 4, ADL5904 2 (data sheets); TPS22975 (U516, U517) 0 in the pad plus a solid pour join and 2 vias within 1.5 mm; ADS112C04 1 in the pad or the pour condition. Still guesses: LMX2572, STM32G071, PE42540 (:138-140) and the defaults for parts with no row (:115-116). |
| 10 | No via in a component pad | checks.py:845 (via_in_pad). Measured, not gated. | Via holes inside ordinary SMD pads, listed. | Since the owner's ruling of 2026-12-01 (Epoxy Filled & Capped is the 6-layer default), the rule returns info (:883): vias in pads are listed for the order, not failed. |
| 11 | A ground via within 1 mm of each fast via | launch_check.py:421 (return_vias; gates.sh:139): distance at :446 (RETURN_REACH 1.0, :368), joining at :406 (_unjoined_layers) and :470 (UNJOINED). checks.py:889 (fast_return, :169). | Each fast-net via has a GND via within 1.0 mm, joined to every ground fill it passes; 0 failures. | launch_check.py has no accept list; RC3_PLAN's item now says "0 failures (it has no accept list)". Fast vias inside EM-verified boxes close only by S6's EM run on the closed board (DECISIONS, the finish bar). |
| 12 | Ground under CLK_Q2; J801's launch | launch_check.py:1404 (pair_planes, gates.sh:155; CLK_Q2 is in pair_skew.py:53). checks.py:1232 (sma_legs). | No 1 mm stretch with no plane next to the pair; no third net's track or via inside any SMA's leg circle, any layer. | RC3_PLAN's gate column now cites checks.py sma_legs (it named a "launch_check legs check (new)", never written; sma_legs does it). pair_planes accepts any fill (ground or a supply pour) as the reference; it does not ask for In3 ground. |
| 13 | Series capacitor on J702, J802 | No copper gate. Netlist: net_check_config.py:184-185 (C740, C840 100pF); rules_check.py:660 (r_jack_dc). | The capacitor on the path. | A part on a net; placement "beside each 1 k" has no check. |
| 14 | Parts at their power | No copper gate. rules_check.py:691 (r_r_power). | Each resistor's dissipation against its package rating. | Netlist and power, not layout. The Kelvin sense to the sense resistors has no check (section 9 row 9). |
| 15 | Bypass at each feed string's rail end | checks.py:2111 (spare_caps; strings found by feed_strings :2085). Also rules_check.py:600 (r_choke_bypass). | A capacitor within 1.0 mm edge to edge of each string's rail-end pad (:229), its ground pad within 1.5 mm of a via (:186); r_choke_bypass: 5 mm (:60). | r_choke_bypass is run by gates.sh:137. The P27 rerun follows tools/podfix/bank_diff.py, which is not a pass/fail on this item. |
| 16 | SMA spacing | checks.py:1286 (jack_spacing). | Edge SMA pitch 14.0 mm or more (:196). | rules_check.py:827 (r_jack_spacing) also exists; no script runs it (checks.py's jack_spacing is the gate). |
| 17 | Vias, grounds, fences, classes | checks.py:969 (power_vias); :1198 (gnd_pad_via); :1405 (shunt_gnd); :2034 (tp_ground). | Trunk vias 0.60/0.30 (:181, :184), others 0.45/0.25 (:187), a second via within 1.5 mm (:192), 1.0 A a 0.30 mm drill (:185); ground pad to via under 3.0 mm gated, 1.5 mm counted (:194-195); RF shunt ground pad edge to via centre 0.3 mm (:205); test points' grounds. | Fence density: checks.py:2341 (fence_density, rule 26; 1.5 a mm :256, 1.2 mm reach :258, 4 mm :259; the 1.2 mm gap reported :263). No gate for TP_ nets in the RF class. Shunt and ground-pad items inside EM-verified boxes close by S6's EM run (the finish bar). |
| 18 | Basic-parts pass | No copper gate. rules_check.py:777 (r_bom). | Counts Basic and Extended codes. | A BOM choice. |
| T | Heater and sensor re-rank | thermal_timing.py:690 (gate verdict; Ls limit LEVEL_GATE :151); heater_tj.py:161; checks.py:1928 (drain_pour); checks.py:1128 (drain_guard). | P2f 4.6 ps or less and Ls 0.030 dB or less, worst over the cover's variants; Tj as item 3; 120 mm2 a device; no supply copper within 0.5 mm of a drain pour (:191). | P3 10.6 ps is a target (thermal_timing.py:105), not in the gate line. No check found for "no trunk and no +2V5_CML feed under the 3 mm square below either transmit flip-flop". The parts' boxes (+-2 mm, +-1 mm) are placement only (anchor_check.py:21). |
| T | The 3.3 V string | checks.py:1838 (heat33_path; FEED_CONN J1 :222, SERIES :223); heater_tj.py:161 (group 1 at 3.465 V, :132-137). Netlist: net_check_config.py:209. | The 3.3 V string's copper meets its feed's other copper only at J1's pads, through U517 and NT401; 0 strings sharing copper. | The pin's total (patched): dc.py:406 (pin_total), printed at :458 as "+3V3 pin J1.40 (+3V3_SZG) (limit 1.6 A ...) -> PASS/FAIL"; the case at cases_pod.py:167 (limit :129): every +3V3 sink (U406's and U901's inputs, the pMCU, R511 at 0.75 A) and budget.json's undrawn +3V3 loads. dry_x3 and c15h_s13: 1.456 A against 1.6 A (of SYZYGY's 2 A), PASS. |

Section 3: 20 rows. 15 name a gate on the routed board at a file:line; 1 of those is partial (17: TP_ nets' class). 5 have no copper gate: 1, 13, 14 and 18 are netlist or BOM
checks (rules_check's rows among them now run by gates.sh:137), and 10 is measured but not gated.

## 2. RC3_PLAN section 9 (the 74 audit rows)

Kind is what the code does today, which differs from section 9 in rows 3 and 40.

| # | Audit row (short) | Gate: file:line | Kind | Notes |
|---|---|---|---|---|
| 1 | 4 schematics: no floating inputs (HEAT1_SET-HEAT4_SET) | net_check_config.py:162-163 (RC3-1 set line pull-downs), walked at net_check.py:291; rules_check.py:742 (r_float_ctl, gates.sh:137) | netlist | Parts on nets; no copper to measure. |
| 2 | 31 host absent: every host line safe with its driver absent | net_check_config.py:159-164 | netlist | As row 1. |
| 3 | 31 host absent: PLL_SYNC, PLL_SYSREFREQ, SPI_SCK, SPI_MOSI | checks.py:2209 (pulldowns; nets :249, 100 k :250); net_check_config.py:187-189 (RC3-2 R145-R148 pull-down) | netlist (inside checks.py) | pulldowns reads the netlist, not copper. Section 9 says net_check has no row for these four; it now has. |
| 4 | 46 lanes: lanes matched in delay | pair_skew.py:356, :411, :529, :538; checks.py:2276 (relay) | tool | Measured on the routed copper. |
| 5 | 45 routes: a new gate's limit is not set so today's board passes | pair_skew.py:356 (5.0 ps); heater_tj.py:136 (125 C, 150 C) | tool | A process rule; the limits are constants fixed before RC3 is measured. |
| 6 | 3 parts: power parts' dissipation at the worst case | heater_tj.py:161; rules_check.py:691 (r_r_power, the 2512 strings) | tool | heater_tj reads the board's collector copper; r_r_power is netlist only. |
| 7 | 12 semiconductors: Tj from the real copper | checks.py:1928 (drain_pour, 120 mm2 :226); heater_tj.py:161 | checks.py | |
| 8 | 14 RF decoupling: the six capacitors dropped on RC2 | checks.py:674 (decoupling) | checks.py | Their presence is the netlist's. |
| 9 | 14a Kelvin: a Kelvin connection to every current shunt | none | by hand | checks.py:1797 (kelvin) walks a tap's copper, but only for the +2V5_CML taps (KELVIN_PINS :217), not the INA3221 sense pins. Not written. |
| 10 | 15 drop: each rail's drop at full current | dc.py:408; limits cases_pod.py:45, :55, :61, :68 (1 %), :73, :84 (3 %); waivers removed at :121-122 | tool | |
| 11 | 15 pass transistor: half current, copper, drive | heater_tj.py:161; checks.py:1928 | tool | The drive by hand; net_check_config.py:214 checks U501 on +5V (netlist). |
| 12 | 27 bench: a placement finding is a change | checks.py:674; dc.py:408 with cases_pod.py:124 (sense at R481.2) | checks.py | A process rule; its two instances are gated. |
| 13 | 36 heaters: count and Tj after zone changes | heater_tj.py:161; thermal_timing.py:690 | tool | |
| 14 | 45 copper: low-noise LDOs at their loads | dc.py:408 with cases_pod.py:124 | tool | SNS_CML in the netlist: net_check_config.py:169. |
| 15 | 4 schematics: PTC hold current against the draw, warm | net_check_config.py:175-176 (U404, U405 ahead of F401) | netlist | The warm derating is arithmetic on F401's curve, not copper. |
| 16 | 14a ground: ground under ADC inputs and detector outputs | none | by hand | checks.py:2142 (cp_ground) could take DET_A and DET_B; no limit is ruled. |
| 17 | 45 power: the carrier's limits as a budget | dc.py:406 (patched; the 3.3 V pin's total, 1.6 A, cases_pod.py:167) | by hand | A budget, not a layout measure. The 3.3 V pin's 1.6 A that feeds it is dc.py's pin row (1.456 A on dry_x3). The 5 V and VIO pins' totals have no row. |
| 18 | 45 states: every rule in every power state (F401 open) | net_check_config.py:175-176 | netlist | |
| 19 | 13 return path: no plane under the pairs at the connector end | launch_check.py:1404 (MIN_MM :1067) | tool | |
| 20 | 5 routing: three fiducials | checks.py:1351 (3 a face, :204) | checks.py | |
| 21 | 5 routing: three local fiducials round each fine-pitch part | rules_check.py:864 (r_fiducials) | tool | Gates BGAs and 0.4 mm pitch; 0.5 mm pitch reported. Run by gates.sh:137. |
| 22 | 5 routing: layer number on every layer | checks.py:1383 (layer_marks) | checks.py | |
| 23 | 8 order form: stack-up in the board file | checks.py:1396 | checks.py | Its numbers against gen/board.py STACKUP by hand. |
| 24 | 10 gate 15: fiducials and layer markers | checks.py:1351, :1383 | checks.py | |
| 25 | 20 fiducials: exist and stand clear of parts | checks.py:1351 | checks.py | Count only; the clearance to parts by hand. |
| 26 | 46 edges: pads against edges and slots (J901) | checks.py:1315 (pad_to_slot; :197, :202) | checks.py | J901 accepted at 0.38 mm. |
| 27 | 45 stack: stack-up in the file and on the order page | checks.py:1396 | checks.py | The order page by the owner. |
| 28 | 10 gate 20: every net class binds its nets | rules_check.py:997 (r_netclass) | tool (board file) | Reads the board's classes and .kicad_dru, not geometry. Run by gates.sh:137 (dry_x3: FAIL, 1 pattern matches no net). |
| 29 | 11 zone fills: every class the .kicad_dru names has nets | rules_check.py:997 | tool (board file) | As row 28. |
| 30 | 13 pairs: coupled impedance; pair-to-pour gap | hardware/DroneChirp-TXR.kicad_dru:10 via pcb_check.py:119 (gates.sh:183); checks.py:1086 (copper_short); pair_skew.py:246 (the uncoupled column), gated by checks.py:2440 (uncoupled) | tool | Gated for the transceiver lanes and the 3.75 GHz clocks; the rest reported (section 3 item 7). |
| 31 | 45 classes: class membership net by net | rules_check.py:997 | tool (board file) | As row 28. |
| 32 | 5 routing: decoupling at the pins | checks.py:674 (3.0 mm :105; verdict :717) | checks.py | |
| 33 | 10 gate 26-28: bypass distance to its pad | checks.py:674 | checks.py | |
| 34 | 13 PI: smallest parts nearest | checks.py:674 | checks.py | The order of values at a pin is not measured. |
| 35 | 13 PI: every VIO chip has a capacitor | checks.py:674 (VIO pins included, :680) | checks.py | |
| 36 | 14 RF decoupling: RF supply pins within 1 mm | checks.py:674 at 3 mm | checks.py | 1 mm and 2 mm targets reported, not gated (:109). |
| 37 | 45 pin distance: bypass at the supply pins | checks.py:674 | checks.py | |
| 38 | 10 gate 21: exposed-pad via count against the land pattern | checks.py:801 (ep_vias; EP_MIN :123-150, EP_EITHER :153, EP_POUR :157, ep_pour :756, paddles :162) | checks.py | Three named guesses remain (:138-140), not four, plus the defaults (:115-116). |
| 39 | 12 regulators: ground vias at U404-U406 | checks.py:801 (TPS7A94 4, :124); checks.py:1198 (gnd_pad_via) | checks.py | |
| 40 | 29 via in pad: no via hole in an SMD pad | checks.py:845 (via_in_pad) | checks.py info | Listed for the order, not failed (:883; the owner's ruling, 2026-12-01). Section 9 counts it as gated. |
| 41 | 10 DroneChirp: a ground via within 1.0 mm of each fast via, joined | launch_check.py:421 (:446, :406, :470); checks.py:889 (fast_return) | tool | Vias in EM-verified boxes close by S6's EM run. |
| 42 | 11 zone fills: a via joins a fill only outside every rule area | launch_check.py:406 (_unjoined_layers), reported at :470 | tool | |
| 43 | 13 return path: ground via within 1 mm at every fast layer change | checks.py:889 (:169) | checks.py | As row 41 for EM boxes. |
| 44 | 46 PI: ground via within about 1 mm of every fast via | checks.py:889 | checks.py | As row 41. |
| 45 | 13 return path: never across a void (CLK_Q2) | launch_check.py:1404 (CLK_Q2 in pair_skew.py:53) | tool | Any fill counts as the reference (section 3 item 12). |
| 46 | 14 SMA launch: nothing inside the legs | checks.py:1232 (sma_legs) | checks.py | |
| 47 | 14a ground: under loop filters and tuning voltages | checks.py:2142 (cp_ground) | checks.py | |
| 48 | 9 tap DC path: series capacitor on the sampler taps | net_check_config.py:184-185; rules_check.py:660 (r_jack_dc) | netlist | |
| 49 | 6 silkscreen: a limit on the board checks the circuit | none | by hand | The arithmetic is docs/HARNESS.md's; label_check.py:87 only finds the label. |
| 50 | 12 resistors: dissipation against rating at temperature | rules_check.py:691 (r_r_power) | netlist | |
| 51 | 29 terminations: rated 0.2 W or more | rules_check.py:691 | netlist | |
| 52 | 14 chokes: a bias choke's cold end gets its bypass | checks.py:2111 (spare_caps, :238); rules_check.py:600 (r_choke_bypass, 5 mm :60) | checks.py | r_choke_bypass is run by gates.sh:137 (dry_x3: FAIL, 1 of 81). |
| 53 | 14 rework room: DNP shunt pads; pads at choke cold ends | checks.py:2111 | checks.py | DNP shunt pads by hand. |
| 54 | 45 jacks: SMA jacks 14 mm apart | checks.py:1286 (jack_spacing, :196) | checks.py | |
| 55 | 5 routing: vias as large as the room allows | checks.py:969 (power_vias; :181-188, :192) | checks.py | |
| 56 | 5 routing: each ground pad its own via | checks.py:1198 (gnd_pad_via; :194, :195) | checks.py | LFCG/LFCV ground lands in EM boxes close by S6's EM run. |
| 57 | 5 routing: each rail's width against its class (VIO) | dc.py:408 for +3V3 (cases_pod.py:73) and VIO (patched: cases_pod.py:171, loads :132-137; dc.py's verdict :425); checks.py:1438 (rail_width, info; VIO 0.3 mm :209) | tool | VIO's drop against 3 % (SIMULATION_PLAN 3.2, "3 % on the rest") at its chips' data-sheet maxima and its pull-ups at VIO / R: dry_x3 0.222 %, c15h_s13 0.254 %, PASS; its tracks' IPC rise by dc.py's hot_spots. No PDN target is ruled for VIO (pdn.py skips it). |
| 58 | 5 routing: RF taps and monitor lines in the RF class | none | by hand | gen/project.py's patterns set it; rules_check.py:997 catches rails in Default, not taps. |
| 59 | 9 plug in: labelled test points with ground beside them | checks.py:2034 (tp_ground; 10 mm :233); label_check.py:87 | checks.py | The 10 mm is the agent's figure, not ruled. |
| 60 | 9 test points: every test point an MMCX jack, DNP, labelled | checks.py:2034; label_check.py:87 | checks.py | |
| 61 | 10 gate 32: every RF segment: width, gap, ground under, fences | checks.py:2341 (fence_density; FENCE_MIN 1.5 a mm :256) | checks.py | The fences only; width, gap and ground under are not in it (launch_check --outer-ref reads ground under, run by no script). |
| 62 | 13 wide pads: void the plane under wide pads | checks.py:2231 (void_size) | checks.py info | S6 sets the voids. |
| 63 | 13 EMC: stitch pour edges | checks.py:1971 (edge_stitch; 4.0 mm :228, band 1.5 mm :231) | checks.py | Only a plan change closes the gaps left (the finish bar). The J701/J801 vias go to S6. |
| 64 | 14 lines: a ground via fence along RF lines | checks.py:2341 (fence_density; each side's longest gap against 1.2 mm :263, reported) | checks.py | Ground vias within 1.2 mm a mm of outer RF run (0.25 mm and wider track), gated at 1.5; RC2.1 21 of 29 under, dry_x3 and c15h_s13 22 of 29, dry_x3 after tools/rc3/fence_vias.py 17 of 29 (median 1.43 against RC2.1's 1.18). |
| 65 | 14 thermal relief: solid ground on RF shunt pads | none | by hand | Readable from the board; checks.py:756 (ep_pour) reads a pad's zone connection, for exposed pads only. |
| 66 | 14 SMA launch: MMCX taps treated as launches | checks.py:2231 | checks.py info | S6's EM launch model. |
| 67 | 14 shunt ground: a via within 0.3 mm of each RF shunt part's ground pad | checks.py:1405 (shunt_gnd, :205) | checks.py | Parts in EM boxes close by S6's EM run. |
| 68 | 14 stitching: lambda/20 near RF, lambda/6 elsewhere | checks.py:1971 (the edge band) | checks.py | The pour interior is not in checks.py. rules_check.py:1620 (r_stitch) measures 3 mm near fast and RF tracks, looser than gate 30's 1.25 mm. |
| 69 | 15 vias: two at every layer change on a trunk | checks.py:969 (:192) | checks.py | |
| 70 | 46 RF: MMCX test-point jacks have launch voids | checks.py:2231 | checks.py info | |
| 71 | 46 PI: rails routed as power; trunks sized by current | dc.py:408 (+3V3, cases_pod.py:73; VIO patched, row 57); dc.py:203 (hot_spots: IPC rise per track, 1.0 A a via); checks.py:1438 (info) | tool | VIO's row: row 57. |
| 72 | 8 JLCPCB options: merge BOM lines | rules_check.py:777 (r_bom counts the codes; gates.sh:137) | by hand | A BOM choice, not on the board. |
| 73 | 8 Basic parts: Basic where the circuit allows | rules_check.py:777 | by hand | As row 72; the owner's yes line by line. |
| 74 | 46 thermal: the cover's h, heat sources, hot-day bound | thermal_timing.py:690; heater_tj.py:161 | tool | |

Section 9: 74 rows. 69 name a file:line (row 17's is dc.py's pin row). 54 of those gate on the routed board (51 on
copper, 3 on the board file's net classes: 28, 29, 31). 8 are netlist checks, 4 are measured and not gated, 2 (72,
73) are BOM counts, and 1 (17) is a budget row. 5 rows have no file:line (9, 16, 49, 58, 65).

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
- Row 17, the carrier's power limits: a budget, not a layout measure. The 3.3 V pin's 1.6 A is dc.py's pin row.
- Row 49, a silk limit checked against the circuit: arithmetic in docs/HARNESS.md; label_check only finds the label.
- Row 58, TP_ nets in the RF class: readable from the netlist and the board's classes; nothing asserts it.
- Row 65, solid zone connection on RF shunt pads: readable from the board; no rule reads it.
- Rows 72 and 73, section 3 item 18: BOM choices, not on the board.

Parts of rows that are not measured:
- Section 3 item 8 and row 36: the 1 mm and 2 mm anchors are reported, not gated (the gate is 3 mm).
- Section 3 row T: the 3 mm square under each transmit flip-flop has no keep-out check; P3 10.6 ps is a target.
- Row 68: the pour interior's stitching at gate 30's 1.25 mm.
- Rows 23, 25, 27, 34, 53: the hand parts named in each row.

## 4. Cited gates: where each one is now (2026-12-09)

Written today:
- tools/rc3/gates.sh (section 7 and section 5 step 8): gates.sh:1-214, the verdict-or-error tests in
  tools/rc3/gate_lib.sh. finish.sh:44 calls it.
- "pair_skew's uncoupled column" (section 3 item 7; section 9 row 30): pair_skew.py:246 (uncoupled), :586 (the row's
  fields), :618 (the summary line), in build/rc3/patches/pair_skew_uncoupled.patch. Reported, never gated: the gate
  column names no limit. Its summary counts the pairs whose longest stretch is over the plan's 1.5 mm. On dry_x3 and
  c15h_s13: 20 pairs followed, 18 over 1.5 mm, longest 13.59 mm (bypass links R143/R144 to OSCin), then the loop line
  lane 0 N leg 10.7 mm, REFCLK 8.9 mm, RFoutB 8.8 mm, the TX flip-flops' legs to the baluns 7.7 mm; on dry_x3 GTP TX0
  3.35 mm, TX1 2.77 mm; 381.5 mm (dry_x3) and 376.1 mm (c15h_s13) of leg copper uncoupled in all. pair_skew's pass/fail list and
  its other columns are unchanged (checked against the unpatched run on c15h_s13; the ECP5 board runs too).
- "Breakouts under 1.5 mm a leg" (section 3 item 7): ruled a gate for the fast pairs (the coordinator, 2026-12-09):
  checks.py:2440 (uncoupled, rule 27). See "Written after the ruling" below.
- "dc.py, a new row" for the 3.3 V pin's 1.6 A (section 3 second T row; section 9 row 17): dc.py:406 (pin_total), the
  case at cases_pod.py:167, in build/rc3/patches/pi_vio_pin33.patch. 1.456 A on dry_x3 (R511 0.750, U406's input
  0.645, U901's 0.040, pMCU 0.008, undrawn +3V3 loads 0.013), PASS; the same figure on any board (it is the budget).
- dc.py's VIO row (section 9 rows 57, 71): cases_pod.py:171 in the same patch; its limit 3 % (SIMULATION_PLAN 3.2).
  dry_x3 7.31 mV (0.222 %), c15h_s13 8.37 mV (0.254 %), worst at U105, PASS; 22.3 mA in all at the bound.

Corrected citations (RC3_PLAN is TXR-only: tools/parity_manifest.json "home"):
- "launch_check legs check (new)" (section 3 item 12): now "checks.py sma_legs" (checks.py:1232).
- "pcb_check: fiducial count per face, the ladder, m_HasStackup" (section 3 item 6): now "checks.py fiducials,
  layer_marks (the ladder and the stack-up block), pad_to_slot" (checks.py:1351, :1383, :1396, :1315).
- "launch_check --return-vias: 0 failures without the accept list" (section 3 item 11): launch_check.py has no accept
  list; now "0 failures (it has no accept list)".
- Section 9's "rules_check ... not yet in tools/rc3/gates.sh": gates.sh:121 and :137 run the rows the tables cite.

Written after the coordinator's ruling "Two gates Pod layout agent 20 found unwritten" (2026-12-09):
- **Fence density** (section 3 item 17; rows 61, 64): checks.py:2341 (fence_density, rule 26). Each RF-class net with
  4 mm or more of F.Cu/B.Cu track 0.25 mm or wider (FENCE_MIN_W :260: the audit's measure, ruled by the coordinator in
  "Agent 20's two follow-ups" so RC2.1 compares like for like): the ground vias and plated ground holes whose centre is
  within 1.2 mm of the run's centre line, per mm, against 1.5 (gate 32). Narrower RF-class outer copper is listed per
  net, not gated (:2433). Each side's longest gap between neighbouring fence vias against item 17's 1.2 mm, reported.
  Each failing net is listed with its run's box and its gaps' positions. On RC2.1 it reads the audit's lowest five
  exactly (FFQB_B 0 in 8.0 mm, FFQ_A and FFQB_A 0.125, G0_JACK 0.196 in 25.6 mm, G1_JACK 0.274). tools/rc3/
  checks_proof.py:644 plants its fault (proved).
  - RC2.1: 21 of 29 nets under 1.5, median 1.18. dry_x3 and c15h_s13: 22 of 29, median 1.12. Narrower (reported):
    16 nets, 46.6 mm, CLK_Q2P, Net-(D201-A1), Net-(D301-A1) 8.7 mm each, Net-(U103-Q2_N) 4.8 mm, and the 1.4 mm
    pieces at the flip-flops', the PLL's and the fan-out's pins.
  - dry_x3 after tools/rc3/fence_vias.py (below): 17 of 29 under, median 1.43, so it beats RC2.1's 1.18 and 21.
- **The fence step, tools/rc3/fence_vias.py IN OUT** (finish.sh's step "fence", between stitch and grow; finish.sh:38):
  for each net fence_density fails, ground vias (0.45/0.25, the router's) along each side of its outer run every
  1.2 mm, 0.25 mm + the track's half width + 0.45 mm from the centre line (gen/routes.FENCE_OFF's rule), with variants
  0.1-0.3 mm farther out and 0.3-0.55 mm along. A spot is taken only where the via lands on GND fill on the run's
  layer and on its plane (In1/In4), no other net's track, pad, via or fill is within its pad's radius + 0.17 mm on any
  layer, holes are 0.25 mm apart, and no rule area bans vias; KiCad's DRC then decides each one, as grow_vias.py's
  loop. Nothing of another net is touched. It prints each net before and after, what it added and why each spot was
  refused, the vias added inside each EM-verified box, and KiCad's nets in pieces before and after (it exits 1 if
  they grow, and finish.sh stops).
  - On dry_x3's 4_grow board (scratch output): 80 vias added, none refused by DRC; fence_density 22 -> 17 nets under
    1.5, median 1.12 -> 1.43; nets in pieces 4 before, the same 4 after. Passing now: G0_O1 2.55, G0_N1 1.78, G1_N1
    1.62, ROW_AB_OUT 1.61, ROW_BA_OUT 1.69. Still under: FFQ_A, FFQB_A, FFQ_B, FFQB_B (0-0.12: no F.Cu ground fill
    beside them anywhere along the run), G1_JACK 0.63, G0_JACK 1.06, G0_D 1.17, G1_O1 1.35, ROW_BD_IN, ROW_BB_OUT,
    ROW_BB_IN 1.32, ATTIN_A and ATTIN_B 0.95 (no F.Cu fill beside them), ROW_BC_IN 1.37, ROW_BC_OUT 1.43, ROW_AB_IN and
    ROW_AD_IN 1.45 (other nets' In2/In3/B.Cu tracks under every spot). The refusals by reason are in its log.
  - Inside the EM-verified boxes (for S6): bankA 1, bankB 10, lane0 35, lane1 17, legs0 4, lineA 3, lineB 2, the
    launches J701 2 and J801 2.
- **The uncoupled gate** (section 3 item 7; row 30): checks.py:2440 (uncoupled, rule 27), from the pair_skew JSON that
  checks.py takes with --pair-skew. Gated at 1.5 mm a leg's longest stretch: the transceiver lanes TX0, TX1, RX0, RX1
  and the loop lines LOOP0, LOOP1 (the same 3.75 Gb/s stream; the coordinator, "Agent 20's two follow-ups"; UNC_LANES
  :267, their nets from gen/rc3_lanes.json) and pair_skew's clock pairs at 3.75 GHz (:271). Every other pair
  reported. A gated pair pair_skew could not follow fails. Proved by checks_proof.py:806.
  - dry_x3 and c15h_s13, the same 11 of 11 gated pairs failing (board mm): loop line lane 0 N 10.72 mm at (14.5,
    72.5), B.Cu; TX clock lane 1 P 7.33 mm at (40.3, 68.7), F.Cu/In2; sampler clock lane 1 P 5.50 mm at (45.8, 69.6),
    F.Cu; sampler clock lane 0 N 5.20 mm at (39.8, 68.6), F.Cu; TX clock lane 0 P 4.15 mm at (38.3, 70.8), B/F; loop
    line lane 1 P 3.72 mm at (57.0, 67.2), F.Cu; GTP TX0 N 3.35 mm at (34.8, 3.2), B.Cu/In3; GTP RX1 N 2.90 mm at
    (37.1, 13.3), B.Cu; GTP TX1 P 2.77 mm at (35.7, 4.7), B.Cu/In3; RFoutA to the ADCLK944 N 2.48 mm at (41.5, 74.3),
    F.Cu; GTP RX0 not measured.
  - Reported, longest: the R143/R144 links to OSCin 13.59 mm at (42.0, 96.8); REFCLK N 8.92 mm at (41.4, 14.5);
    RFoutB N 8.82 mm at (47.5, 79.8); the TX flip-flops' legs to the baluns 7.66 mm at (15.5, 64.7) and (67.5, 64.7).
  - **The tool checked by hand** (c15h_s13): it counts as the definition says (PAIR_GAP_MAX 0.20 mm edge to edge,
    within 5 degrees, same layer); the stretches are real by it.
    - TX clock lane 1's 7.33 mm (P leg): 1.77 mm of F.Cu fan-out from U103.10/.9 beside N at 0.30 mm edge to edge
      (U103's 0.5 mm pin pitch, 0.20 mm legs), then 2.25 mm of P alone on F.Cu (N has dropped to In2 at its via
      (40.75, 66.85); P's via stands 2.25 mm further, at (40.25, 64.6)), then 3.31 mm on In2 at 0.34-0.95 mm from N
      until both meet at 0.151 mm at (43.2, 65.95). So 1.8 mm is the 0.5 mm-pitch fan-out and 5.6 mm the staggered
      via pair. This is CLK_Q2's planned lane, outside every kept box.
    - GTP TX0's 3.35 mm (N leg): 0.59 mm out of J1.8 beside P at 0.30 mm (J1's 0.5 mm pitch), 0.61 mm on B.Cu at
      0.44 mm, the via pair (staggered: P's at the west, N's 0.6 mm east and 0.3 mm north), 0.80 mm on In3 at 0.45 mm
      and 1.13 mm at 0.26 mm, meeting at 0.151 mm at (33.2, 4.0). J1's breakout, outside every kept box.
    - The sampler clocks run at 0.30 mm edge to edge for most of their F.Cu length (sampler clock lane 1: 0.5 mm
      pitch from C823 to (46.75, 66.06) with a skew meander), so nearly all of each counts as uncoupled.
  - **GTP RX0 not followed, and P2C_CLK:** both are near-miss ends (KiCad joins the overlap; pair_skew's walker
    joins only ends that meet or ends on a track's middle). RX0_P: J1.5's planned stub (gen/revb_plan.py
    gtp_escapes, straight south then 0.707 mm south-east) ends at (34.25, 12.232); RC3's RX0 lane leaves south-west, so
    its fan-out (gen/pairs.py _fanout) was laid from a cell on the diagonal's copper at (34.30, 12.40), not its centre
    line; gen/tidy.py then removed the dangling diagonal, leaving the two 0.175 mm apart. P2C_CLK_N: its fan-out
    starts at (44.50, 19.30) inside its escape via's pad at (44.65, 19.30); tidy removed the via (it joined B.Cu only),
    leaving 0.150 mm. A scan of every lane net's track ends 0.05-0.3 mm apart, neither joined, finds these two only, on
    both boards. The fix is build/rc3/patches/lane_ends.patch (not applied: gen/ is not edited while reworks run):
    the fan-out joined to its piece's nearest centre-line point, and RC3's RX0 stubs straight.

Cited and still not a gate:
- "bank_diff 0 in every kept box" (section 7): tools/podfix/bank_diff.py exists, but gates.sh does not run it: it
  needs RC2.1's board and section 4's boxes, and a changed box is S6's to rerun, a ruling per box.
- "The comparison that decides: RC3 against RC2.1 on each gate, in one table" (section 7): no tool builds it;
  checks.py --compare does checks.py's rules only.

gates.sh's readings on dry_x3's board (build/rc3/finish/gates_test/gates.txt; exit 2): ERROR dc (heater 4's MODEL
GAP). FAIL: pieces (4 nets in pieces), pair_skew (4 over or not followed), checks (6 rules), clk_clear (3), analog_ref
(6 nets), mask_dams (20 dams), jlc (spacing_3w, acid_trap, stitch, in5_split), pdn (13 of 50 ports), rules
(choke_bypass 1 of 81; netclass, 1 pattern matches no net), return_vias (37), pair_planes (4 of 23 pairs), sheet (on
User 140 x 225 mm, the hugging sheet is 140 x 235), drc (37 items: 22 violations, 6 unconnected, 9 parity). PASS:
anchor, cavity (0 flagged), heater_tj, thermal (P2f 4.14 ps, Ls 0.0166 dB), in2, gnss_keepout, labels (0 failures).
jitter: info.

## 5. Gates added since section 9, not tied to one row

| Gate | file:line | What it measures | Run by |
|---|---|---|---|
| Clocks against switching nets (the coordinator, 2026-12-09) | clk_clear.py:66 (main); test at :90, fail at :97; limits at :37-39 | A clock net's copper within 0.5 mm, edge to edge, of SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL or a PWM line, same layer or In2/In3 facing, within 30 degrees of parallel, for 1.0 mm or more, fails. Slow nets are listed, not gated. | gates.sh:90. |
| Parts on their frozen rows | anchor_check.py:21 (check) | Each part's position (0.01 mm), rotation and side against the placement. | gen/board.py:607 before routing; gates.sh:106 on a routed board (main at :58). |
| Nets in pieces | kicad_pieces.py:16 (pieces) | KiCad's DRC unconnected items after the refill, by net. | gates.sh:62. |
| Drain guard | checks.py:1128 (drain_guard) | Supply copper within 0.5 mm of a heater drain pour (T2 and the coordinator). | checks.py. |
| Copper shorts | checks.py:1086 (copper_short) | KiCad's DRC shorts, crossings and clearance errors; 0. | checks.py. |
| JLC multilayer rows | rules_check.py:1686 (in5_split; the pod's In3 over In2 at :133), :1535 (spacing_3w), :1582 (acid_trap), :1620 (stitch), :1734 (drill_ar) | In5_split stays a gate on the pod (the coordinator, 2026-12-09): fast tracks on In3 crossing an In2 zone edge. | gates.sh:121 and gates_planned.sh, each with its verdict in the table. |

tools/rc3/checks_proof.py plants a fault for each copper rule of checks.py (its case_* functions, lines 152-665).
