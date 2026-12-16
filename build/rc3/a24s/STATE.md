# Pod agent 24 state (2026-12-11 14:17 by date)
- Phase 1 and the ESD / HARNESS rulings done (committed through 0e9fdd2, 0a83751).
- Phase 2 (coordinator 12:xx: Q501 at 9f's site on both lines; R543 within +-2 mm; Q504 pour >= 120 mm2):
  - gen/rc3_split.py (new): lane 0 rows (lane 1 mirrored), the splitter's planned RF copper.  SP runs north at
    x 10.2 / 69.8 (P2C_CLK's In3 column; the E-W run starts on the 0.1 mm grid so P29's channels exist).
  - gen/revb_plan.py: front_end(r10, q501_9f) skips the old jack line; R803 via and C827 escape follow Q501's site.
  - gen/routes.py, gen/tune.py, tools/launch_check.py: the new victims (SM1 SM2 SP SU UB) and jacks (J703/J803).
  - gen/rc3_supply.py: POURS_R10 Q504 (129.8 mm2 drawn), 9f's Q501 pour when Q501 stands there.
  - gen/lanes.py + gen/rc3_lanes.json: variant rows "q501_9f" (9f's RX1 LOOP1 REFCLK) and "r10" (P2C_CLK's In3 box
    beside TX1 ends at y 38.4; it steps west to x 64.25 under TX1's F.Cu).  Needs TX1 v2 (both lines' gen copies).
  - tools/rc3/place_r10.py -> placement_rc3_10e.json == 10f.json (rows identical).
  - tools/rc3/r10_gen.py GENDIR: patches a line's gen copy (9e copies also get the Q501 move's code and q501_9f).
  - tools/rc3/apply_r10.sh LINE NAME SRC SEED GEN=DIR [NETS]: gen copy in build/rc3/gen_r10/NAME, rework.sh RC3_NL=10.
  - sim/pi/cases_pod.py (+dc.py, pdn.py, tools/rc3/checks.py): U750/U850 50 mA +3V3 loads, "optional" (skipped on
    boards without them).
  - sim/em_region/strip_iso.py: models gnss_r10 / gnss1_r10, --fband; sim/em_region/strip_r10.py: the verdicts.
- 9e line's gen is build/rc3/a23/gen_zt_tx1 (zt4s2's .py md5s match it); 9f's is build/rc3/a23/gen_g101m.
- Splitter retuned for the placed walk (Cc 1.5, Cm 1.6, Co 0.7 pF, L2 7.6 nH); frozen_hw_rc3_10 rebuilt 14:00.
- Running (process groups in build/rc3/a24s_pgids.txt): a24s_e2 (9e, zt4s2 copy, 10 lane nets named) 447146,
  a24s_f2 (9f, d1s191 copy, 4 named) 448147.  First runs d9e/d9f stopped (lanes not named).  Interim sent 14:16.
- Coordinator 14:2x: retune accepted; lanes naming right.  Rail-preserving variant (gen/rework.py
  DRONECHIRP_REWORK_KEEP_RAILS=auto: a rail gaining pads is not ripped, SRC's copper stays, only the moved pads' own
  planned stubs/vias come in; r10_gen installs gen/'s rework.py in a line copy): a24s_f3 (9f) 457624.  Compare f2 vs
  f3 on nets in pieces and nets touched; the better becomes apply_r10.sh's default.
  At import: f2 (rip) 44 ripped + 28 met = 72 touched, 50 in pieces, 6130 SRC items back; f3 (keep +3V3 +5V) 42 + 26
  = 68 touched, 46 in pieces, 6931 back (21 new-pad stubs/vias in, 340 rail plan items out); the far +3V3 meets gone.
- FOUND 14:25: the bias DC nets are walled in on the first pass in f2/e2 (G0_BK G0_BP G0_BU G0_FLT G1_BK G1_BP G1_BU;
  R758 and U508's SDA/SCL pads touch J703's launch keep-out boxes).  Trial build a24s_trial (DRONECHIRP_TRIAL) to see
  the walls; a placement fix of the DC parts likely, then new dry runs.
- A revision-10 build must use a line's gen copy (gen_zt_tx1 / gen_g101m via apply_r10.sh), never gen/: gen/ has TX1
  v1, so the r10 P2C_CLK row is refused there.
- Next: their rework lines (nets displaced), gates.sh on each (placement 10e), drain_pour, thermal, heater_tj;
  strip_iso gnss_r10 / gnss1_r10 on the finished boards (excite 11 1 2, --f0 1.6e9 --fc 1.5e9 --end-crit 1e-6
  --fband 1.0e9 1.8e9 2.5e6), strip_r10.py; DECISIONS entry; report.
- 16:50 (Phase 2 layout, after the coordinator's 15:41 rulings and the 16:40 acceptance):
  - Bias layout by a grid maze router (scratch; to tools/rc3/r10_bias/) on trial2's planned board: both lanes whole,
    nothing in J703/J803's launch keep-out.  Lane 0: B.Cu band U751 Q750 R757 R758 C762 between the jacks, C756 on F by
    C757, U508 (4.8, 45.0) + C513 (6.6, 45.1); limiter, U752, R756 on F over Q504's pour; BK/BP cross on In2.  Lane 1:
    its own rows (gen/rc3_split.LANE1_ROWS; mirrored ICs lose pin order): Q850 NW of U851, limiter turned 180, C857/C856
    south of U505 (78.25, 42.0) + C510 (77.9, 43.75), both in the THERMAL 12 box (no tolerance used).
  - gen/rc3_split.py: new rows; skeleton() lays gen/rc3_split_bias.json (per lane, board mm, key pads checked) in
    copper(); C280.2 -> C281.2 B row (agreed with agent 23; skipped when the line's rc3_supply.GND_ISLAND_TRACKS has it).
  - gen/rc3_supply.py: POURS_R10 Q504 without the R545 strip (guard box from y 49.3) + POURS_R10_EXTRA tongue round
    drain pin 2 (outside the guard box); POURS_R10_BOXES for the slow cut.  123.9 + 8.0 mm2 drawn, ~123.8 filled est.
  - gen/lanes.py: R.lane_reserves.  gen/rework.py: _r10_out, rules (a) launch boxes of new/moved jacks, (b) re-routed
    lanes' reserves (r10 boards only).  gen/rc3_lanes.json r10 TX0 (reserve [15.9, 44.0, 19.6, 57.2]).
  - tools/rc3/r10_gen.py: copies rc3_split_bias.json; lanes.py reserve record; TX0 r10 row from the copy's own;
    decap_plan C280 stub "none" (agent 23's g10.2 change); rc3_slow.json cuts (launch boxes, pour B.Cu, bias room).
  - placement_rc3_10e/10f.json regenerated (place_holes: 0 failures).
  - a24s_f4 (apply_r10 9f) stopped at the plan: 21 skeleton items refused (the plan's check takes pads as boxes and
    the plan's GND vias are hard; my router had rounded pads and soft GND vias).  Re-routing the skeleton on the plan's
    own copper: a24s_plan_f / a24s_plan_e (STOP_AFTER_PLAN, no skeleton) for the obstacles.
- 17:10 skeleton re-routed on the plan's own copper (a24s_plan_f; the 9e and 9f plans' dumps are byte-identical in both
  lane regions): R857 to x 69.9 (off J801's leg box), lane 1's +5V a via per resistor, BP kept west of x 69.05 at
  y 46-50.5.  Plan-only check a24s_plan_f2 with the table: 0 refused.  Q504 filled on that plan: 126.1 mm2.
  tools/rc3/r10_bias moved to tools/r10_bias (a directory in tools/rc3 broke launch.sh's md5sum, 16:55:20-16:57:48;
  no other launch in that window).
  - a24s_f5 (9f, 508715) import: r10 (a) J703 10 items, J803 1; (b) TX0's reserve 15; 44 ripped + 29 met; 40 in
    pieces (f2: 50).  a24s_e5 (9e, 509812): J703 13, J803 1, TX0 12; 53 + 44 met; 58 in pieces (e2: 68).
  - a24s_kA / a24s_kB: HEAD's rework.py vs the working one on zt4s2 (no r10, no KEEP_RAILS), import counts compared.
- 17:15 (the coordinator, 17:1x) e2, f2 and f3 stopped and pruned to their records (run.log, run.sh, INPUTS.txt,
  code_md5.txt); a24s_plan_f2 and a24s_trial2 likewise.  KEEP_RAILS result (at import, the coordinator's call): f3
  (auto) 68 touched / 46 in pieces against f2 (rip) 72 / 50; f3 ran to its end: 18 nets in pieces (old cluster).
  apply_r10.sh's default stays the rip: a kept rail drops its planned items SRC lacks beyond 1.5 mm of a moved pad,
  which on revision 10 is one of the skeleton's +5V vias (lane 0 (10.3, 46.55)); KEEP_RAILS=auto is a VAR= option.
  f5 / e5 (rip) give the whole-run cost.  The real 9e apply runs on the zt line's finished board (a24_zt8a's line,
  dry7_zt8a rehearsing), not zt4s2.  Nothing new under tools/rc3/ may be a directory.
- 17:14 import check (KEEP_RAILS unset, a non-r10 board): a24s_kA (HEAD's rework.py) and a24s_kB (the working one) on
  zt4s2 with the 9m tree, 3 nets named: identical "rework:" lines and identical imported boards (13070 tracks and vias,
  28 zones, 522 nets; the sorted geometry's md5 33c35a02 on both).  Both stopped after the snapshot, trees pruned.
- 19:50 f5 (9f): 17 nets in pieces after the first pass, 13 after the repair and the negotiation; e5 (9e): 19 and 19.
  No bias net in pieces on either (the skeletons laid whole).  Post chains armed: gates.sh + meas_r10 at each run's
  end (build/rc3/a24s/post/), then strip_iso gnss_r10 / gnss1_r10 on f5, then e5 (nice 15, one at a time).
  SRC baselines (meas_r10): heater-string vias 6 (d1s191) / 7 (zt4s2), all 0.25 mm drill; TX0 x at most 16.2.
- 20:12 / 20:53 f5 ended: 14 nets in pieces, 28 links (SRC d1s191: 7); e5 (zt4s2): 17, 30 links (SRC zt4s2: 5).  No
  bias net in pieces on either.  f5 gates: pieces, pair_skew (as SRC), checks 13 FAIL (new: decoupling U850.1 3.36 mm,
  tp_ground TP750 / TP850, jack_spacing 12.7 against 14.0, fence_density G1_UB 0.00), drain_pour Q504 122.9 PASS,
  heater_tj PASS, thermal PASS (P2f 2.55 ps, Ls 0.0174 dB), power_vias_dc 85 of 246 left (SRC's: pending).
- 20:20 the coordinator's rulings on f5 (jack pitch 14.0 kept, UBLOX jacks moved to it; fixes 1-3; TX0 conditions):
  TP751 / TP851 in the netlist (gen/sch_gnss.py), frozen_hw_rc3_10 rebuilt by rebuild_rc3_10.sh (0 ERC), README note.
- 20:25-21:00 J703 / J803 to y 51.1 (14.0 mm below J701 / J801): rc3_split PIN_UB, J703, D702; r10_gen and the bias
  tools take the jack rows from the copy's rc3_split.  Limiter rows laid again (lane 0 lower, C759 west of the leg;
  lane 1: U850 at y 56.4, C859 at (77.7, 58.7), R854 on B.Cu under U850 between FLT's and +3V3's vias, TP850 / TP851 by
  J302).  Skeletons re-routed on a24s_plan_g's own copper (route.py 0 failures, check.py 0 problems both lanes),
  gen/rc3_split_bias.json rewritten (74 / 82 items, 476 cut boxes).  rc3_split: UB fence vias (lane 0: 4, lane 1: 5)
  and lane 0's TX0 ground vias (5).  Q504's pour redrawn round the moved legs (arcs, east part to y 61.0, x 1.3).
  Plan-only builds with the table: a24s_plan_g (9f) and a24s_plan_h (9e) 0 refused.  On 9f's filled plan: drain_pour
  Q504 125.7 mm2 (drawn 126.8 + the tongue 8.0), jack_spacing 14.0 PASS, decoupling PASS (U750.1 1.54, U850.1 1.49),
  tp_ground TP750 1.5 mm to TP751, TP850 2.2 mm to TP851.
  - sim/gnss_splitter.py on the moved copper (block_to_jack 8.98 -> 10.28, choke to ESD 2.785 -> 4.085): margin 0.18 ->
    0.16 dB, worst draw 0.04 -> 0.02, UBLOX loss 3.82 -> 3.84 dB, pod 3.66, isolation 26.24 -> 26.25 dB, RL UBLOX 17.53 ->
    17.31, pod 25.29, ANT (L1) 20.79 -> 21.01.  No bound fails: no retune.
- 21:03 a24s_f6 (9f, SRC d1s191, seed 191, process group 615454) and a24s_e6 (9e, SRC a24_zt8a's board copied to
  build/rc3/a24s/src/zt8a, seed 181, GEN gen_zt_tx1, process group 616495) launched.
- 21:12 interim sent (the jack move, the splitter re-sim, the plans).  21:15 the coordinator accepted: the jack move,
  C859 by U850, R854 on B with the vias in U850's pads (to the order's filled-and-capped list), heater R544-Pad2 on
  numbers, the TX0 ground-via substitute; TX0_N's outer-fill miss is SRC's, leave it.  Judged on f6/e6: pieces against
  SRC (e6 against zt8a's 3), every checks.py rule no worse than SRC bar explained items, thermal and heater_tj, drain_pour
  >= 120 filled, jack_spacing, EM item 11.  DECISIONS: the coordinator commits the whole file (the 21:10 entry with it).
- 21:15-21:40 f5 against SRC, item by item, to find what f6 would repeat:
  - power_vias_dc: f5 85 against SRC d1s191's 84.  New: HEAT4_I x3 (Q504's square tongue met SRC's HEAT4_I row out of
    Q504.3 and r10_gen's slow cut took it; the router went round on three 0.45 vias); Net-(R545-Pad2) x2 now "lone" as
    well (rule (b) drops SRC's pair in TX0's reserve, the router's landed 1.7 mm apart); +2V5_CML x2 "no dc figure" (in
    pieces, as on SRC).  ISNS_3V3 1 against 2, R509-Pad2 2 against 3 (fewer reasons), R543-Pad2 same reasons, moved.
  - labels: 8 failures, all tools/label_check.py not knowing gen/silk.py's R10_LABELS.  Taught (additive: only a board
    with J703): f5 now 0 beyond J101's two, which every run outside gates.sh shows (SRC too).
  - checks.py: decoupling, jack_spacing, tp_ground fixed by the move; gnd_pad_via 9 = 9 over 3 mm; shunt_gnd 27 of 30
    against 18 of 18 (the 12 new RF shunts, 9 over 0.3 mm at 0.30-0.43, inside SRC's 0.35-0.58); fence_density 26 of 33
    against 22 of 29 (the old jack line split: G?_JACK short, G?_SP the old long run, G?_UB new).
  - KiCad's DRC on 9f's plan (a24s_plan_g): courtyards overlapping at U750 / TP750 / TP751 / R754, TP850 / TP851 /
    R303 / J302, C859 / J302 and L754 / C756.
- 21:28-21:40 fixes, then f7 / e7:
  - rc3_supply: the tongue's south-west corner cut 0.65 mm off HEAT4_I's row; POURS_R10_BOXES' tongue in two boxes clear
    of the row by cut_box's margin.  r10_gen keeps the row on both lines (checked in fresh copies).
  - rc3_split: R545_HOP planned (lane 0, revision 10): B.Cu from R546.1, vias 0.60/0.30 at (19.65, 45.85) and (19.65,
    47.25), In3 between, B.Cu to R545.2 (SH701's fence pad, as its bounding box from x 20.2, refused x 19.85).
  - Rows: TP750 (4.4, 61.75), TP751 (6.65, 61.75), C756 (2.15, 41.5); C859 (79.15, 56.9) turned 90 east of U850 (pads
    to U850.1 / U850.2 on F.Cu, 1.61 mm); TP850 (75.0, 57.45) and TP851 (77.6, 57.9) on B.Cu under U850.
  - Skeletons re-routed on a24s_plan_i (0 failures, 0 check problems), gen/rc3_split_bias.json rewritten (74 / 81
    items, 466 cut boxes); plans with the table a24s_plan_j (9f) / a24s_plan_k (9e): 0 refused.  9f's filled plan:
    drain_pour 125.1, jack_spacing 14.0 PASS, decoupling PASS, tp_ground TP750 2.25 / TP850 2.64 mm, the hop's vias
    pass power_vias; KiCad's DRC: no courtyard overlap in the bias areas.
  - 21:31 EM on f6 / e6 and e5 dropped (own processes); f5's EM runs on.  21:40 a24s_f7 (634294), a24s_e7 (635242),
    post3.sh (635308): gates and meas at each end, EM on f7 then e7.  f6 / e6 run on, for information.
- 21:44 the coordinator: all four fixes accepted; TP850 / TP851 on B kept; C859 east of U850 accepted; shunt_gnd: move
  the new shunts' vias under 0.30 where no RF copper moves; the tongue's zones_intersect goes in clean_drc (check
  drain_pour >= 120 on f7's finished board); label_check goes to the ECP5 at the commit.  f7 / e7 are judged, with f5's
  other differences (HEAT3_I analog_ref, REF_SQIN_N clk_clear, the cavity mode, 2 pdn ports) explained or fixed.
- 21:44-21:54 rc3_split: the 14 RF shunts' vias 0.28 mm from their pad's edge (D701 0.455, C750 / C751 / C752 / C754
  0.56, C753 0.59, D702 0.455).  The first plan refused the skeleton's B rows by C750's and C752's vias; skeletons
  re-routed (a24s_plan_i, 0 failures, 0 check problems), table rewritten (74 / 81, 466 boxes); plans with the table
  (a24s_plan_j / k): 0 refused; all 14 at 0.280 on both lines.  KiCad's DRC with f5's project and rules on 9f's filled
  plan: the bias areas hold only SRC's Q501 via item and the tongue's zones_intersect.  (A DRC run with the plan's
  stock project, clearance 0.2, gave 21 items: wrong rules, not the board.)
- 21:55 f7 / e7 stopped and relaunched with it: a24s_f7 646547, a24s_e7 647468, post4.sh 647505.
- 21:57-22:03 TX0's counted box (x 14.5-21, y 43-58.5): SRC d1s191 17 (10 of them inside the reserve, now TX0's
  meander), zt8a 19, f5 10, e5 13.  f5's 10 and the 5 planned would make about 15, so four more are planned in
  rc3_split.TX0_GND outside the reserve: (14.52, 45.3), (14.52, 47.4), (14.52, 48.85) beside TX0's F.Cu run, and
  (20.5, 54.2).  All four were free on f5 (stitch.Free); e5's stitch put its own vias on the first three.  Plans with
  the table: 0 refused on both lines.  f7 / e7 restarted again: a24s_f7 651806, a24s_e7 652741, post5.sh 652771.
- f5's EM lane 0 (r10f5a, the 12.7 mm layout, preliminary): item 11 worst 106.8 dB summed (injection node), >= 89
  PASS; TX lane into UBLOX 69.5 dB at L1, 69.1 outside (59 / 67), into the pod line 61.7 at L1 (59): PASS.
- f5's other differences against SRC are rip-and-reroute churn: pdn fails U104, U417, U712, U812, where SRC failed
  U407 and U410 (no revision-10 part); the cavity mode is In1-In3 at 3.64 GHz near (47.5, 84); HEAT3_I sits under the
  re-routed +3V3 at y 126; the rework met the line copy's planned +3V3 at y 85-117 (FF_EN_B, HEAT1_I, SPI_SCK, D402-K).
- 23:37 f5's EM lane 1 (r10f5b) done; strip_r10 build/rc3/a24s/post/strip_r10_a24s_f5.{txt,json,png}.  Item 11 PASS on
  both lanes (worst summed: lane 0 106.8 dB, lane 1 105.7 dB, >= 89).  Lane 0's transmit rows PASS.  Lane 1 FAILS on
  the TX1 lane: into UBLOX 66.2 dB at L1, 65.2 outside it (bar 67; the worst leg 71.2 dB near 1250 MHz less 6), and
  into the pod line (FL801.1) 39.8 dB at L1 (bar 59; a leg 45.8 dB).  P2C_CLK at C137.2 also reaches FL801.1 at
  45-50 dB, U301's Q/Qb at 75 dB (lane 0's 92-100); J801 and J803 see the same aggressors 20-30 dB weaker.
  RC2.1's baseline (gnss1_rc21) had TX1 -> FL801 at 79.6 (pair rule), but RC2's layout and cans differ.
  f5's copper by the lane-1 pod line equals SRC's: TX1 3.13 mm from the y 34.8 line on F.Cu on both, In1 under the
  line the same, and the In2 jog by C801 has the same neighbours (TX_EN_3V3 0.19 mm from its via on B.Cu on both).
  In the model other nets are floating metal, and TX_EN_3V3 (82-87 mm in the window) passes 0.23 mm from TX1, 0-0.25
  mm from P2C_CLK and beside the jog on both boards: the likely bridge, and older than revision 10.
- 23:44 strip_iso.gnss_r10 runs on a board without J?03 / C?55 (port 11 left out; additive).  SRC baseline started:
  gnss1_r10 on d1s191, excite 2, tag r10srcb.  post5 stopped (own) and replaced by post6.sh 682298: f7 / e7 post,
  then EM r10srcb -> f7 -> e7, one sim at a time.
- 00:40 SRC baseline r10srcb (gnss1_r10 on d1s191, excite 2; port 11 absent): coupling into FL801.1, a leg, L1 / worst
  outside: TX1 C301.1 77.4 / 66.7, C302.1 59.3 / 59.2 (pair rule 53.2: SRC fails FRONTEND 3.3's 59 in this model
  too); P2C_CLK C137.2 47.7 (f5 49.0); U301 Q 76.9 (f5 74.9).  f5's TX1 legs: 47.1 / 47.0 and 45.8.  So lane 1's
  pod-line coupling is older than revision 10, and f5 is 13-30 dB worse on the TX1 legs.
- Suspect: the board heater chain R507-R511 (0.56 ohm 2512s on B.Cu at x 62-69, y 34-57, 0.6 mm nets), floating
  metal in the model (only the lane's 8xx parts are ended).  Revision 10's G1_SP (F.Cu x 69.8, y 35.3-41.5) and
  G1_SU / C855 / G1_UB (x 68-69, y 43.6-49.8) sit in the chain's corridor; SRC's Net-(R508-Pad2) and
  Net-(R509-Pad2) met them and were re-routed: on f5 R509-Pad2 has a via at (69.1, 39.2), 0.33 mm from G1_SP's
  edge, and an In3 run back to (65.3, 43.4), 1.9 mm from TX1's F.Cu at x 63.4; R508-Pad2 an F.Cu piece beside G1_SP.
- 00:42 strip_iso: gnss_r10 / gnss1_r10 take --terms (additive).  00:44 post6 stopped (own); post7.sh 701158: EM
  r10f5bh (f5 lane 1, excite 5 = C301.1, the chain's 9 pads ended in 50 ohm) -> f7 -> e7.
- 00:45-00:58 Coordinator's rulings on f5's lane-1 EM (00:4x): stock model and bars kept; --rl sensitivity check on
  the release board for information (stop if it fails an item stock passes by > 3 dB); the heater fix pre-approved if
  r10f5bh confirms (Net-(R508-Pad2) / Net-(R509-Pad2) planned, B.Cu only, no via / F.Cu / In piece within 1.5 mm of
  G1_SP / G1_SU / G1_UB / C855, no closer to TX1 than SRC's, 0 refused, f8 / e8, heater_tj); bars for revision 10:
  lane 1 UBLOX >= 67 outside L1, lane 1 pod line within 1 dB of SRC (same model), item 11 >= 89, f7 / e7's others.
  Item 3: the RC3 gate holds FRONTEND 3.3 by P29's geometric keep-out (launch_check --gnss-keepout, PASS on
  d1s191); P29's EM (strip_iso p5 / p6) ran on RC2 / fix / RC2.1 only (RC2.1 l1_l1 75.2), and the old gnss1 model's
  window and cans are RC2.1's (RC3's lane-1 strip is 6 mm south).  Queued r10srcp: gnss1_r10 on d1s191 with P29's
  endings (--nb7 U301, C301 / C302 / C307 as shorts), excite 2.  post7's shells stopped (own; its EM pid 701165 left
  running); post8.sh 703680: r10f5bh -> r10srcp -> f7 -> e7.
- SRC's heater routes against TX1 (xy, other layers): R509-Pad2 via 0.20 at (62.9, 49.0), In3 0.12, B.Cu 0.12, F.Cu
  0.82; R508-Pad2 B.Cu -0.32.  Against its jack line: vias 1.75, F.Cu 1.34.  f5's: vias 0.33-0.45 from G1_SP.
  The corridor's In3: P2C_CLK pair x 65.95 / 66.25 (planned), SNS_SDA 65.4, S_TRIG 67.0-67.6, TX_EN_3V3 66.8 (y >=
  44.2), SNS_SCL 68.4 (y <= 38); B.Cu bundle y 42.9-45.8 (TX_EN_3V3, THERM_N, SNS_SDA, S_ALERT_N), PPS_3V3.
- (01:12) Heater fix drafted for lane 1 (applied only if r10f5bh confirms the chain is the bridge): staged as
  $S/apply_htr1.py (writes gen/rc3_split.py.new; HTR1_PADS guard, HTR1_ROUTES). Net-(R508-Pad2) B.Cu only;
  Net-(R509-Pad2) B stub, vias (67.75, 38.0/38.9) 0.5/0.25, In2 x 64.95 / 65.6 jog, vias (64.75, 46.6/47.4) 0.6/0.3,
  B onto R510.1. Vias 1.65 mm and In2 1.60 mm from G1_SP; TX1 0.22 / 0.47 / 0.57 (SRC 0.12 / 0.12 / 0.20); plan_f 0 near.
  f6 ended 00:56, 14 in pieces (as f5); gates 01:05: power_vias_dc 88 against 84 (R509-Pad2 5 lone, R544 2, HEAT4_I 3).
- (01:35) Coordinator heads-up: C836 to move 0.15 mm east on 9f (agent 23, moves_9f.json). When the new position is forwarded: update rc3_split.Q501_9F (C836 now (50.95, 60.78, 90, B)) at the next placement rebuild (10f from the new 9f, 10e with the new C836 row); .new + mv. No action until then.
- (02:03) r10f5bh (heater pads ended): C301.1 -> FL801.1 47.1 / 47.0, unchanged from f5's stock; the chain is not the bridge.
  Next suspects (bridge_loc.py): +5V's new branch to R857/R858 (revision 10's pull-ups; In3 crossing TX1, In2 under
  G1_SP), ISNS_RF's In2 run under G1_SP (y 34.6, x 50.5-62.5), +3V3_RF re-routed to (70.3, 36.2). strip_iso --drop-nets
  added (additive; parity_check to run). Coordinator: r10f5bd goes after r10srcp, before f7's EM (post10, PGID 742225).
  Fix rule: no re-routed power/sense net within 1.0 mm of both TX1 and G1's pod-line copper. Heater fix goes in f8/e8
  with the bridge fix (In2 1.0 mm: 2.96 C at 0.75 A, 4.75 C at the FET-full-on 0.95 A; vias <= 0.95 A each worst).
  e7 ended 01:51 with 13 nets in pieces (zt8a 3).
- (02:08) Correction: bridge.py / bridge_loc.py left SRC's pod line (G1_JACK) out of the victim set. With it, ISNS_RF
  (pod -0.25, TX1 -0.03) and +3V3_RF (pod -0.34 / -0.05, TX1 0.57) stand as on SRC (ISNS_RF's copper is identical);
  only +5V is new (TX1 6.70 on SRC, -0.25 on f5). post11 drops +5V alone first (r10f5bd1), the three only if that fails.
  Coordinator: +5V single B.Cu crossing approved as the exception (90+-15 deg, <= 2 mm within 1.0 of TX1, In1/In4
  solid, no via within 1.5 of TX1, >= 1.0 from the pod line but R857's pad; 0.15 mm). Closure step approved (f <= 9,
  e <= 5, no class-(a) extras); try TMP117 nudges in THERMAL 12's box first.

### 02:44 2026-12-12 — f7's breakdown sent; f8's closure step under way (coordinator's approval of ~02:25)
- f7: 15 nets in pieces vs SRC 7; 10 class (a) (U508/U505 nets, +2V5_CML at R201/C281/C280, the lane-0 west corridor
  SZG_SCL/SZG_SDA/D403-A/R_GA/VIO, S_TRIG, PPS_3V3, Net-(R543-Pad2) = DRC release blocker), U417-AIN3 churn. Gates:
  power_vias_dc 85 vs 84, drain_pour 120.6, cavity 1 flag (In3-In4 11.3 GHz at (49.8, 62.6)), 9 silk_overlap.
- f8 edits in gen/ (scratch backups clos/*.f7): heater 1 routes (HTR1_ROUTES), heater 4 link R543_LINK (B.Cu 1.0 mm,
  0.6 mm east of TX0's reserve), U508 (4.8, 45.5) + C513 (6.6, 45.6), silk: Q750 (9.8, 45.4) + U851 (71.9, 45.05) with
  their skeleton ends, BK's +5V row by Q750 at y 46.51 / 0.20 mm, U851's west GND branch from (70.05, 44.45).
- place_r10.py 9e: Q501/C836 from rc3_split.Q501_9F only (moves_9f.json now carries agent 23's R395 move, 9f's own).
  10f built from 9f as of d1s191 (git 311835b^): R395 stays at SRC's (68.53, 64.056) for f8 (GEN g101m, SRC d1s191).
- Plan checks gplan6 (a24s_plan_m f / a24s_plan_n e); trials next (rework trial, DRONECHIRP_TRIAL_REWORK=1).

## 03:33 (by `date`) f8 / e8 closure step, in progress
- C836 for 10e: rc3_split.Q501_9F C836 -> (51.10, 60.78, 90, B) (agent 23's move, forwarded); placement_rc3_10e.json
  rebuilt (only C836 differs; md5 0be872cc5db5). 10f keeps SRC d1s191's C836 and R395.
- Closure rows mechanism: gen/rc3_split.close_rows() reads gen/rc3_split_close.json {LINE: {src md5, items}} when
  DRONECHIRP_R10_LINE names the line and DRONECHIRP_REWORK_SRC_MD5 matches; apply_r10.sh sets both.
  tools/rc3/close_r10.py harvests a rework trial's new copper per net into that table (.new; mv by hand).
- Trials: a24s_tf8 (pgid 772042, done 03:10), a24s_te8 (pgid 781628, running). tf8: whole SZG_SCL, SZG_SDA, D403-A,
  PPS_3V3; walled in: U505's THERM_N / SNS_SCL / SNS_SDA (the east pocket: lane 1's bias cluster, the pod line and the
  UBLOX arm, J801/J803's launch boxes), U508.6 (SNS_SDA, lane 0); S_TRIG's SRC In3 diagonal (67.6,42.4)-(70.9,45.7) an
  orphan (to be dropped with DRONECHIRP_REWORK_BOX + _BOX_NETS=S_TRIG). R_GA / VIO walled far off on f (whole on e).
- Why THERM_N / SNS_SCL / SNS_SDA lose their copper: U508 moved (LANE0_MOVES), so the rework rips all three board-wide;
  their slow rows (stage None) are not laid in a rework unless DRONECHIRP_REWORK_ROWS names them.  Plan for f8:
  REWORK_ROWS=THERM_N,SNS_SCL,SNS_SDA (the cut table's rows) + closure links for the cut segments and the other class (a)
  nets, planned by scratch close_plan.py (grid A* on the imported board, f7's copper of the other nets as obstacles,
  the fix rule, TX crossing on B.Cu only, launch boxes, cans, TX0's reserve, Q504's pour untouched).
- +5V's planned feed is in the same planner (R857.1 / R858.1 to U516/U517/C541's pieces).

## 04:20 (by `date`) f8 / e8 closure step: KEEP for the TMP117 nets, the TX halo, +5V_HEAT
- REWORK_ROWS dropped for THERM_N / SNS_SCL / SNS_SDA: their rc3_slow rows are stale against SRC d1s191 (laid hard
  they would push out SRC copper of TX_EN_3V3 x14, HEAT1_I x6, DET_CLK, PLL_SYSREFREQ, +3V3_RF, ...; scratch
  clos/rowhits.py).  Instead DRONECHIRP_REWORK_KEEP_RAILS=THERM_N,SNS_SCL,SNS_SDA (SRC copper kept, the moved U508 /
  U505 pads linked); coordinator approved 04:15.  Trials a24s_tf8b (pgid 806437) / a24s_te8b (807983) test it, with
  REWORK_BOX for S_TRIG's orphan (f: (67.4,42.2)-(71.1,45.9); e: (72.5,43.9)-(73.0,44.4)).
- Per-net fix rule (coordinator 03:55): a re-routed net within 1.0 mm of TX1 keeps >= 1.0 mm from the pod line
  everywhere, and the reverse (R857's pad excepted).  SNS_SCL / SNS_SDA's SRC copper passes under G1_SP (In3 x 68.0 /
  68.4 at y 34.8), so their new links keep 1.0 mm from TX1; THERM_N crosses TX1 (B), so it keeps 1.0 mm from the pod
  line.  Scratch clos/rule10n.py checks planned items; close_plan.py has tx_hard / pod_hard (lane 1 only).
- f7's +5V_HEAT ran F.Cu x 64.3, y 41.9-53.5, 0.2 mm beside TX1's F pair (P2C_CLK's r10 lane displaced SRC's In3
  crossing (63.1, 62.1)-(63.1, 63.6); the router detoured).  Coordinator: release-blocking; f8 bar: no non-ground net
  within 0.55 mm of TX0/TX1 on the same layer for more than 1.0 mm (planned crossings excepted).  Checker
  build/rc3/a24s/txpar.py (on an rdump of the board).  SRC d1s191 10 such nets of its own, zt8a 10 (+3V3 13.7 mm by
  TX1 F), f5 TX_EN_3V3 7.4, f7 +5V_HEAT 14.0, e7 +3V3_RF 10.0 / +5V 9.7.
- gen/routing.py: DRONECHIRP_HALO_TX=1 (off by default): TX0/TX1 tracks stand 0.55 mm off on their layer while any
  other non-ground net is routed (the clock halo's mechanism; retried without if walled).  tools/rc3/r10_gen.py copies
  the block into the line copies.  f8/e8 run with it.
- +5V_HEAT link (9f): In3 (63.05,63.36)-(63.0,63.31)-(62.1,61.21) w 0.5 (R533's 0.5 A; 0.8 mm has no path); 0.275 mm
  from P2C_CLK_P at SRC's via end.  e: +5V_HEAT meets Q501-D's pour at (60.2, 58.6) B: plan from te8b's import.
- +5V feed: crossing at y 43.45 approved (2.8 mm to the copper edge, vias 1.525 mm), build only if r10f5bd1 names
  +5V (started 03:54), In1/In4 solid over it.  The edge route round J801 is out (1.0 mm from J801's launch box and the
  stitch row).

## 05:02 (by `date`) f8 / e8 closure tables: per-net fixes, HTR1 moved
- Coordinator (about 04:50): HALO_TX approved; release gate now fast_nb (no run over 4 mm within 0.30 mm of a fast net,
  tools/rc3/fast_neighbours.py); +5V_HEAT In3 link approved (check clk_clear on f8); F.Cu channel x 64.3-64.6: report.
- Coordinator (about 05:00): D approved: pad exception R508.2 / R509 / R510.1 (with R857's); HTR1's In2 run to x >= 65.7.
  E: G1_BP (bias skeleton) outside the per-net rule.  SNS_SCL stubs: check after prune, trim in the close table if left.
- Done: gen/rc3_split.py HTR1_ROUTES: Net-(R509-Pad2) In2 at x 65.75 (TX1 >= 1.38, G1_SP >= 1.62), vias (66.7, 43.65)
  and (66.61, 45.35) (clear of e's SRC +3V3_RF F trunk x 64.9-66.1 and the stitch vias), B down x 65.75 into R510.1
  from the NE (1.3 mm within 1.0 of TX1: the excepted pad's entry); R509.2's exit stub starts at (68.5, 37.3) (off the
  pad 1.04 from G1_SP).  tools/rc3/r10_gen.py copies gen/rc3_split_close.json into the line's gen.
- Found: f S_TRIG's SRC F.Cu y 34.2-34.4 runs 0.18 mm beside G1_SP for ~18 mm (f5 had it; f7 had S_TRIG in pieces).
  f8: box-drop it (48.75,33.05,67.5,38.5), BOX_KINDS=none (boxes take only the named nets), plan S_TRIG pod_hard.
  f SNS_SDA's first U505.6 link crossed G1_SP: re-planned pod_hard (B to via (70.2, 47.75), In3).
  f R_GA: SRC In3 x 11.6 restored with a jog round G0_BK's via (11.45, 53.2); west links re-planned round it (f8w).
  e VIO harvest vias moved off Q504's drain-pour outline: (1.5, 64.1), (0.75, 61.0).
- Planners (scratch clos/): f8w (west: SZG_SDA, SNS_SCL, D403-A, VIO), f8u / e8u (THERM_N, then SNS_SCL east; S_TRIG f).
  e S_TRIG link (e8s2, 33 items) clean: pod >= 1.0, no fast-net run.
- Runs to launch when the tables pass: f8 / e8 with DRONECHIRP_HALO_TX=1, KEEP_RAILS=THERM_N,SNS_SCL,SNS_SDA,
  REWORK_BOX_KINDS=none, BOX_NETS=S_TRIG,Net-(R509-Pad2),Net-(R508-Pad2) (+ SRC heater remnants' boxes).

## 05:33 (by `date`) f8 / e8: HTR1 design Z, the bracket, S_TRIG / SNS_SCL / SNS_SDA under the crossing rule
- HTR1 (gen/rc3_split.py, design Z, coordinator OK ~05:20): Net-(R509-Pad2) In2 at x 65.7 (w 1.0 to y 43.9, 0.8 past
  the stitch via (66.52, 44.56)), TX1 >= 1.33, G1_SP >= 1.66; the two vias stay by R510.1 at (64.6, 46.6 / 47.4) (vias
  further east wall THERM_N's only B way out of U505's pocket and meet e's SRC +3V3_RF trunk); ~3 mm of the net's new
  copper within 1.0 mm of TX1 off the excepted pads (was 8.3).  Supersedes the 05:02 entry's vias / B column.
- r10f5bd1 (drop +5V): 47.1 dB at L1, no recovery: no +5V crossing built.  post11's shell stopped (pid 745908 only);
  post12 (PGID 833610): r10f5bd -> the bracket r10f5k (sim/em_region/strip_iso.py --keep-nets 'TX1_*' 'G1_*'
  'own:^[A-Z]+8[0-9][0-9]$', additive; GND kept; L1 field maps) -> halves by scratch bis.py (A: S_TRIG, PPS_3V3,
  SNS_*, rails first).  f7 / e7's em_r10p not queued (f8 / e8's replace them).
- Coordinator (~05:20 / ~05:30): S_TRIG (i) refused as planned (it ran between J801's fence row x 79.2 and its posts);
  the per-net rule now allows a perpendicular crossing under G1_SP / G1_N1 on In2 / In3 (within 15 deg, <= 2 mm + the
  pod copper's width, no via within 1.5 mm of pod copper, bare line only, not under C801 / FL801 / the splitter);
  re-plan, else (iii) the router with DRONECHIRP_HALO_POD (approved; gen/routing.py, opt-in, nets from
  DRONECHIRP_HALO_POD_NETS, 1.0 mm on every layer from G1_SP / G1_N1 / C801 / FL801.1, retry without if walled; done,
  smoke-tested).  B approved: SNS_SCL's first piece out of U505.1 at 0.5 mm launch margin, leaving away from J801;
  1.0 mm from J801 / J803's launch boxes beyond; planner keep-out x 77.7-80.0, y 27-41, all layers.
- Planner (scratch clos/close_plan.py): pod_cross (direction-locked cells), launch_relax, keepout, fast_cl, and
  extra_cl now same-layer (it was every layer, which walled f's S_TRIG behind RX1's whole run).
- e's SDA link (e8c) and SCL links ran between J801's fence and posts: replaced (e8all / f8all running).
- Rework boxes to add: f SNS_SCL dead In3 stub (68.2,19.35,70.4,38.2), f SNS_SDA dead stub (64.2,24.5,67.3,31.7);
  e SNS_SCL (68.2,29.5,70.2,39.8), e SNS_SDA (68.1,28.5,70.5,38.0).

## 05:59 (by `date`) f8 / e8 launched
- a24s_f8 / a24s_e8 (scratch run_f8e8.sh; PGIDs 848637 / 848639): apply_r10.sh with DRONECHIRP_HALO_TX=1,
  DRONECHIRP_HALO_POD=1 (nets S_TRIG,SNS_SCL,SNS_SDA,THERM_N), KEEP_RAILS=THERM_N,SNS_SCL,SNS_SDA, BOX_KINDS=none,
  BOX_NETS=S_TRIG,Net-(R509-Pad2),Net-(R508-Pad2),SNS_SCL,SNS_SDA; f boxes (S_TRIG's G1_SP run, heater remnants, the
  dead SCL / SDA stubs under G1_SP, U505.1's SRC fanout toward J801), e boxes (S_TRIG's pocket run, heater remnant,
  SCL / SDA under the arm, U505.1's fanout).  Logs build/rc3/a24s/post/a24s_{f8,e8}_apply.txt.
- gen/rc3_split_close.json: 9f 398 items (src 5299985f1c9f), 9e 432 (src b08f365abce5): closechk 0 under 0.15,
  fast-net runs 0, podx: SNS_SCL's In3 crossing under G1_SP (f x 65.48, e x 67.63) meets the terms; nothing in J801's
  strip; f's SZG_SDA drops to In2 at (1.3, 49.9) before Q504's pour's west edge (POURS_R10_BOXES x >= 1.3, y 53.6-63.4).
- S_TRIG: (iii) on both lines (the planner fits S_TRIG or U505's SCL / SDA links, not both: same crossing column and
  pocket exit; U505's kept planned since the router has no J801-strip keep-out).  Ready alternatives: clos/links_f8st,
  links_e8st.  Coordinator told 05:58; U505.1's via at the pad's west edge (77.175, 41.40) asked.
- gen/routing.py: DRONECHIRP_HALO_POD (approved): r10_gen's halo block copy carries it into the line's router (tested).

## 05:59 (by `date`) coordinator: U505.1's west-edge via OK; the f8 / e8 split approved; extra_cl note
- **Every earlier planner result described as "kept 0.32 mm off" a fast net (or RX1) meant 0.15 mm, applied on all
  layers** (extra_cl was an absolute edge clearance through every layer, not 0.32 on the fast net's own layer).  Fixed:
  extra_cl same-layer; fast_cl 0.32 absolute on the fast net's layer.  The f8 / e8 tables were checked by linkfast (0 runs).
- U505.1's via at the pad's west edge (77.175, 41.40): accepted (1.0 mm from J801's box, leads south).
- f9 / e9 swap if S_TRIG on f8 / e8 lands within 1.0 mm of the pod outside a compliant crossing or beside a fast net:
  S_TRIG planned (links_f8st / links_e8st), U505's SCL / SDA to the router behind a rule area on x 77.7-80.0, y 27-41
  (all layers, GND's stitch vias excepted).  podx on the finished boards goes to the coordinator.

## 06:05 (by `date`) DRONECHIRP_ROUTER_KEEPOUT (the f9 / e9 swap's keep-out)
- The router does not read a board rule area (only footprints' rule areas, as their boxes: gen/routing.py:166); a KiCad rule
  area would be every net's (GND's x 79.2 stitch / fence vias in DRC, gen/stitch.py would skip them).  So gen/routes.py
  gets DRONECHIRP_ROUTER_KEEPOUT="x0,y0,x1,y1[;...]" (opt-in; the grid's keep after launch_keepout, tracks +0.15, vias
  +via radius+0.05, every layer); tools/rc3/r10_gen.py copies the block into the line's routes.py (tested on a scratch
  copy; idempotent).  Tested on router.Grid (scratch r10/kotest.py): a search through the strip went round at x 77.4.
- Swap tables (scratch clos/): tab_e9swap.json ready (396 items, 0 under 0.15, 0 fast runs, podx ok); f9: links_f8st's
  S_TRIG shares In3 x 65.475 with SCL's U410.6 link; close_plan f9st (S_TRIG with U410.6's link kept) running.

## 06:11 (by `date`) post13; r10f5bd; the swap's e9 approach accepted
- r10f5bd (f5, excite 5, +5V / ISNS_RF / +3V3_RF dropped): C301.1 -> FL801.1 43.0 dB at L1, 42.8 outside (stock 47.1 /
  47.0; bar 71.3): no recovery (4 dB worse).  The bracket r10f5k started 06:09 (post12).
- post13.sh (PGID 855069): at f8's / e8's end (PGIDs 850625 / 849708) log lines, meas_r10, finish.sh (FINISH_LINE 10f /
  10e, RC3_NL 10; f FIX_PLAN pb28's rails as agent 23's g10 recipe, e the default; no cavity box on either: 9e's box sat
  under 9e's Q501 pour, revision 10 has Q501 at 9f's site), then scratch fincheck.sh (rule10new, podx on the board's new
  copper, linkfast, pieces, J801 strip, F.Cu channel, SCL / SDA dead ends under G1_SP, e: In4 fill under J1.27's stub)
  into build/rc3/a24s/post/fin_<run>/fincheck.txt; EM (em_r10f.sh: P29 endings then stock) on f8's then e8's finished
  board after post12 ends.
- Coordinator: f9's swap table acceptable; e9's 0.18 mm (J1.27's B.Cu pad exit, perpendicular, In4 GND between, 72 of 72
  fill points on e7) accepted; recheck In4's fill on e8's finished board.  Nothing swaps unless f8 / e8's S_TRIG fails.

## 12:52 (by `date`) f8 / e8 failed their bars: the closure table moved the lanes; the f9 recipe
- f8: 20 nets in pieces (bar 9), e8: 21 (bar 5), TX1_P / TX1_N open on f8.  Cause (confirmed by a24s_tf8x, f8's settings
  without the table, stopped after the pairs: every lane line equal to f7's): close_rows lays the table in
  rc3_split.copper(lane 0), before planned_lanes; f's SNS_SDA via (38.25, 5.65) 0.19 mm from TX1_N's In3 copper moved TX1's
  fan-out, which freed a lane return via spot (37.08, 5.06) that cut SRC's TX1_N fan-out at import; CLK_Q0's lane refused
  (f's VIO In3 at x 8.25, e's THERM_N In3 by C203 / C204), LOOP0 moved, P2C_CLK refused (f).  The rest is the cascade
  (the table's 63 items in lane 0's west pocket; repairs out of budget).  Not the halos (the lane planner calls no halo).
- Coordinator 12:50: (a) plan against the plan-stage lanes with the lane planner's clearances, (b) SZG_* / VIO / R_GA and
  the west pocket's rows to the router, (c) a stop-after-pairs gate before every launch; one re-runnable recipe; f first.
- Scratch recipe/: r10_recipe.sh (trial, plan, table, gate, LAUNCH=1 launch), gate_pairs.py, lanekeep.py, mkconf.py,
  table.py; clos/close_plan.py: "lane_keep" discs, vias keep fast_cl.  tools/rc3/r10_gen.py: DRONECHIRP_R10_CLOSE_FILE.
  a24s_f9 recipe running (PGID 962036, LAUNCH=0).  Gate reference question sent (meets lines differ from f7's even
  without the table, from settings).
- EM: r10f5k (bracket) 72.5 dB: recovered; k1 49.8, k2 46.5: two parallel bridges.  post14 (PGID 957147): quarter
  splits (bis2.py) after f8's EM, once q_go is written (q_stop skips); one sim at a time (flock em.lock, em_r10f.sh too).
- 13:01 Coordinator: gate (c) accepted in this form: strict (lanes, lane return vias, meets with a fast net) against
  the same-settings table-free trial; against f7 / e7 lanes and returns strict, meets INFO; plus no meets line on the
  judged run with a fast net as the dropped side (f: strict; e only: --allow-baseline-fast-drops TRIAL_LOG lets the
  trial's own fast drops through: G1_INJP / INJ1_P (Q501's drain), CLK_Q2P, U103-Q2_N, U104-OUT1_N (stitch GND), on e7
  already).  Condition for e: on e9's finished board report those five against zt8a's finished board
  (build/rc3/finish/dry8_zt8a): tune lines (length, skew), fast_nb, launch_check --return-vias; any worse is a finding.
  f9 launches on a double PASS without asking (send the gate output and PGID); e9 after f9's launch, niced under f9 / EM.
  (b): U508's nets to the router accepted.  Quarter splits: q_go after f8's P29 FL801.1 unless within 1 dB of SRC.
  The recipe lives in build/rc3/a24s/recipe/ (r10_recipe.sh, gate_pairs.py, lanekeep.py, mkconf.py, table.py, and the
  planner tools beside it); the running a24s_f9 copy is scratch's (same code; the e flag only in the build copy).
- SRC's P29 numbers (r10srcp_p2): C301.1 -> FL801.1 73.4 L1 / 67.6 outside, C302.1 62.2 / 62.1 (stock r10srcb 77.4 /
  66.7, 59.3 / 59.2); the revision-10 bars are these less 1 dB.
- 13:57 f9 try 1 (table planned with lane discs / fast_cl vias / west pocket out; SRC rails as obstacles dropped
  after U505's SDA link walled; SDA kept off U505.1's via zone): gate FAIL: LOOP0's lane moved (table 1.98 mm off its
  lane), 10 fence vias lost (353 / 363).  KEEP_RAILS kills a pre-lane table's rows of THERM_N / SNS_SCL / SNS_SDA at the
  import (f8 274 went, e8 368, f9 g1 132): f8's / e8's tables never reached the router.  New, opt-in, off unless set:
  gen/routes.py DRONECHIRP_R10_CLOSE_AT=import (close_rows laid by _lay_cu just before RW.run), gen/rc3_split.py (skips
  them then), gen/rework.py R.rework_keep_close (kept whole), tools/rc3/r10_gen.py (copies; rework strip); originals in
  build/rc3/a24s/pre_closeat/.  Asked the coordinator to rule (12:50 said not needed).  gate_pairs: + the plan line
  (fence vias etc.); lanekeep: + GND via discs 0.495.  try 2 a24s_f9 (PGID 1002534, pre-lane), try 3 a24s_f9i (PGID
  1004719, at the import), both LAUNCH=0.  f8's EM restarted excitation 2 first (post15, PGID 985401).
- 14:44 Coordinator approved DRONECHIRP_R10_CLOSE_AT=import (replaces 12:50's "not needed").  Final form: the table
  laid by _lay_cu just after RW.run (the snapshot board the table was planned on); gen/rework.py reverted (original
  md5 661cc16791de).  tablechk.py in the gate (laid whole, 0 refused, all on the board at the pairs' stop).  try 3 (just
  before the import): 1 refused (plan fan-out vias the import later removes) -> moved after.  try 4: every gate PASS;
  **f9 launched 14:40, build/rc3/runs/a24s_f9, PGID 1017538** (table 146 items: SDA 53, SCL 67, THERM_N 1, PPS_3V3 23,
  +5V_HEAT 2).  post16 (PGID 1018513): f9's log / meas, finish after clean_ok (written: clean_drc fix 153f57c md5
  86b6c82aab03), fincheck, EM after the quarter splits.  e9 recipe (nice 19, LAUNCH=1, PGID 1018760).  id_check.sh
  (flag-unset identity, PGID 1020568) -> build/rc3/a24s/idcheck/id.log.  f8's EM void (no TX1 copper on f8's board);
  post15 stopped; quarter splits running (post14).  r10_gen: + the halo fallback's print step (e9 on; f9's copy silent).
  e8: clean step crashed (clean_drc AttributeError, round 4; the coordinator fixed it); e8 fincheck on 14_cav: In4 / In1
  fill under J1.27's stub 72 / 72.
- 15:05 id_check: flag unset, patched vs pre_closeat: IDENTICAL (imported 12695 items md5 77a5f698..., pairs 12675 items md5 de3fdce7...).
- 15:17 PHASE2_FILES.txt written; the coordinator's rulings: rc3_split_close.json = accepted tables only (f8/e8's to build/rc3/a24s/archive/ when written; CLOSE_FILE explicit till then); r10_bias + strip_r10 pushed byte-identical; recipe git add -f; HALO_TX/POD unset identity = agent 23's rtA/rtB (d6ee864c6f83 vs 5395cf7e310c).
- 15:22 e9 try 1's table (264 items) failed podx: PPS_3V3 on B.Cu at 30 / 45 deg within 1.0 mm of G1_N1's In2 run
  (48.25-46.6, y 34.8), under FL802; PPS_3V3 within 1.0 mm of TX1 there, so the per-net rule applies.  Cause: close_plan's
  lane by the piece's own centre (x > 40), the U403.4 piece (x 35-41) planned as lane 0 with no pod rule.  Stopped (own)
  recipe 1018760 and a24s_e9_g 1035764 before the launch; dirs renamed a24s_e9_g0 / recipe a24s_e9_try1.  Fix (recipe
  tools only): close_plan conf pod_all (mkconf sets it): lane 1's rule on every piece; r10_recipe.sh stops before the gate
  if podx counts a failing row (f9's 0).  Old planner build/rc3/a24s/archive/close_plan_f9.py.  e9 try 2: PGID 1036528
  (REUSE_T=1, LAUNCH=1, nice 19); post17.sh (1037039): launch wait, meas, finish 10e nice 19, fincheck, cmp5.sh (the five
  nets vs dry8_zt8a's 15_fields: length / vias, tune rows, fast_nb 0.30/2.0, return vias).
- 15:56 e9 try 2 (pod_all): podx 0 failing, but tablechk FAIL at the gate (11 rows refused: pads J302.2 / J103 /
  J802 / R543 / R544; their rows 0.25-0.33 mm from the pads' real shapes, inside the bounding boxes local_copper gives
  _lay_cu).  Recipe fix: close_plan and closechk take another net's pad as its box; r10_recipe stops on closechk > 0
  (f9's table 0).  e9 try 3 15:56 (PGID 1063949), post17b 1064111; try 2 kept as a24s_e9_g1 / recipe a24s_e9_try2.
  Quarter split qa1 (drop k2's first half): 75.0 dB L1 / 72.8 outside (> 71.3): the cause is in that half, 6 nets left.
- 16:31 e9 try 3: gates PASS (table 298 laid whole, 0 refused, no new fast drop); e9 launched 16:31, PGID 1072753; post17b follows.
- 20:48 Owner 20:35 core budget (14 of mine, nice 19, cores_ok.sh before each launch).  Reniced f9 / post chains /
  qa4 to 19; post14 loop stopped (qa4 left).  Seeds a24s_f9s211/212/213 (1126628 / 1129858 / 1132149; f9's table and
  settings; COSTASLINK_ROUTE_SEED jitters the autoroute order after the import).  emq.sh 1133668 (EM single drops, 2 thr,
  <= 8 EM threads): A +3V3_RF, A pair (requeued as r10f5sApair2, emq2 1140273: '_p' tag refused), B's 12 singles.
  em_r10f2.sh (f9's EM) now 2 threads, nice 19, under the cap.  Rebase a24s_g6 (recipe 1138893): SRC g3s210 routed board
  2edae6c015b6 (build/rc3/a24s/src/g3s210), gen_g106, seed 210, R10_PT=10f6 (tools/rc3/placement_rc3_10f6.json: place_r10
  on 9f ea4096470fe3; 10f predates C836 / R395's 0.1-0.15 mm moves), XENV EARLY / RV_KEEP_PLANNED (recipe option), no REF.
  apply_r10.sh: R10_PT option.  f9: 13 in pieces after the negotiation (bar 9); e9 first pass 23.
- 21:06 Coordinator's 20:5x rulings: (1) EM check-and-start under one flock: emlaunch.sh (build/rc3/a24s/em.lock;
  counts only simulator processes), emq3.sh 1142508 runs the 12 left (pair2 first); em_r10f2.sh uses it too.  (2) no finish
  for a run above its bar: f9 ended 13 nets / 21 links (bar 9): post16 stopped, finish dir removed, run pruned to the
  keep-list, ledger row.  post17b replaced by endchain.sh (bar check, ledger row, finish only within the bar) for e9 (bar 5),
  the seeds (9) and g6 (6, FINISH_LINE=10f6).  (3) a24s_wp1 (1147444): the west-pocket joint plan-point trial on f9's line
  (build/rc3/a24s/wp1_launch.sh, gen_wp1, mk_wp1_pins.py; 17 slow nets, rails/heaters pinned from f9's route).  Cap 16.
- 21:25 Placement study (owner 21:04: the board may grow).  Flow tool nsflow.py (scratch); build/rc3/a24s/post/
  study_flow.txt.  West 51 -> 26 (rails freed 80 -> 39); east 26 -> 16 (rails freed 55 -> 51).  (a) can't open 3 mm
  (whole block away: 37); (b) W 4 at x 14.7: 43 / 69.  Coordinator: wp1b first (queued, qlaunch 1158245); (b) W 4 the
  candidate, no gen copy until wp1b reports; helper doing the (b) inventory.  e9 stopped 21:23 (load), row written.
  Seeds 211-213: first pass 20 each, the same 20 nets as f9 (routes differ): the pocket fails on every seed.
- 21:43 Helper's (b) inventory (scratch growx/): full-height cut at 14.7 not workable (33 parts split, TX0 skew +52 ps,
  lane match -27.5 vs 5, 6 EM boxes); band grow (x<14.7 y 33-56.6, x<9 y 56.6-66.7, W 4): 46 parts, 0 fast / matched
  changes, G0_SP +4 mm; flow 45 / 59.  East flow: SRC 26 -> f9 16 (rails freed 55 -> 51): west only.  wp1 trial at 21:39:
  6 of 17 in pieces before its negotiation.  wp1b: first queue raced the launch script's own check; qlaunch2 1170998.
- 21:56 Coordinator's rulings on 21:45: (1) the west bulge built now (W 4, the band variant), behind DRONECHIRP_BULGE_W
  (default off) / placement 10g: negative-x plumbing first with an identity test, then the band transform, then outline /
  rc3_split / rc3_supply (Q504 pour >= 120) / edge_plan / stitch / strip_iso; U508's THERMAL 12 box moves with U508;
  cover / bending / heater gains after a closed board.  (2) wp1b the control: passes -> bulge held built, a full route on
  wp1b's rows decides; fails -> bulge in once its own corridor trial and placement checks pass.  (3) East: no growth;
  +5V_HEAT / +2V5_CML out of the east corridor in the rails plan; S_TRIG a planned row out of lane 1's bias room and podx
  clearance; ep1 east corridor trial (16 slow nets) at 2 cores.  (4) seeds 211-213 stopped (rows written, pruned); g6 to
  its gate report then stopped before the full launch (placeholder build/rc3/runs/a24s_g6 blocks launch.sh).  (5) EM on.
  Done: gen/outline.py bulge interface (BULGE_W, BULGE_BANDS, in_bulge_band, bx, bp, X_MIN, the lobe in OUTLINE, the two
  notches in CUTAWAY, ZONE from X_MIN; off: 40 constants equal to build/rc3/a24s/pre_bulge_outline.py).
  tools/rc3/patch_negx.py (router/routing/routes/pairs/edge_plan/board: grid x0).  Identity test
  /tmp/claude-1000/s/203780882573/scratchpad/r10/id_negx.sh -> build/rc3/a24s/idcheck_negx/ (A 1181629, B 1182596).
  Helper (a698dc77ff60319d9) on tools/rc3/bulge_r10.py, rc3_split.py, rc3_supply.py, stitch, strip_iso, THERMAL box.
- 22:06 g6: the recipe stopped itself at the pairs gate (FAIL: rework dropped REF_OUT2N's SRC copper, meets +3V3 at
  (49.2, 95.5) In2; table 157 / 157 laid and kept); no full launch; ledger row written.  ep1 launched (PGID 1188796):
  gen build/rc3/a24s/gen_ep1 (gen_wp1 with f9's line plan back; 16 east nets + +5V_HEAT / +2V5_CML cut in 58,30,80,68;
  other east rails / heater strings pinned "<net> east" by build/rc3/a24s/mk_ep1_pins.py; routing.py
  DRONECHIRP_HALO_POD_BOX, S_TRIG walled out of 65,39.5,80,60.5), launch build/rc3/a24s/ep1_launch.sh.
- 22:13 Helper done (bulge, off = byte-identical: growx/ident md5 c769804056e9 three ways): gen/rc3_split.py 5053b7e6
  (lane 0 via outline.bp after mx; bias table moved at load), gen/rc3_supply.py 4c2480c5 (Q504 pour moved whole; filled
  121.6 mm2 on a refilled f9 copy, base 120.35), sim/em_region/strip_iso.py 5fb04a86 (gnss_r10 lane 0 window from -W),
  tools/rc3/bulge_r10.py (W KIND IN OUT: placement / slow / lanes / bias / supply), tools/rc3/placement_rc3_10g.json (46
  parts; place_holes 0 failures).  Open: r10_gen under the bulge (PIN_UB, cut_boxes), THERMAL 12 box is prose only (thermal
  gate re-run on the bulged board), TX0_GND vias kept, R543 link redrawn at y 54.  gen_wq1 assembled (gen_wp1b + patch_negx
  + those; two off-board rows fixed by hand, rc3_slow _cuts note); wq1 queued (qlaunch2 1195253; cores_ok no at busy 54:
  sim/run_txmodel.py ~1800 % un-niced, not ours).
- 22:24 id_negx PASS (imported 12668 / pairs 12814 identical, pairs byte-identical, B = f9's gate board); patch_negx
  applied to gen/ (pre_negx/).  wq1 first launch stopped (f9's close table laid unbulged: 16 SNS_SDA items in the band);
  gen_wq1/rc3_split_close.json less those 16 (archive/rc3_split_close_wq1_before.json); wq1 relaunched PGID 1205149.
  wp1b first pass 6 / 17 in pieces (D402-K walled at R439.2, y 114: plan-sealed, outside the pocket; asked for a ruling).
  Interim report sent 22:30.
- 22:37 Coordinator 22:3x: D402-K out of the corridor pass (16 nets); integration = r10 on g10.7 (or g10.8) + bulge if
  wq1 beats wp1b + corridor rows + ep1 rows + S_TRIG box; r10_gen takes the bulge, pointed at gen_g107 once pb32 passes;
  10g carries 9f's moves (none in g10.7); bulge checks add the thermal gate (U508 / Q504 leave T2's boxes).
  Done: tools/rc3/r10_gen.py _bulge (DRONECHIRP_BULGE_W: patch_negx, rc3_supply block, bulge_r10 lanes + slow with
  off-board pieces dropped and named, close table band cut; _slow_cut in the bulged frame: J703 moved, bias boxes moved);
  off = identical outputs to the old r10_gen on a fresh gen_g101m copy (only rework.py differs, by the new block);
  pre-edit build/rc3/a24s/archive/r10_gen_before_bulge.py.  gen/rework.py _bulge_out (SRC router items in the band left
  out, any net; FAST named; off: returns at once); pre-edit archive/rework_before_bulge.py.  Thermal model: sim/thermal.py
  BOARD from X_MIN + grid origin, sim/thermal_layout.py XM (J * PITCH, YS, snaps), thermal_timing.py / heater_tj_plate.py
  sensor nodes; off: thermal_gate on pb29sg's planned board gives a byte-identical p2f.json (pre-edit
  build/rc3/a24s/pre_bulge_thermal/).  ep1 first pass: 15 / 16 whole (THERM_N 2 pieces), S_TRIG whole without a fallback.
- 22:43 tools/rc3/apply_r10.sh: DRONECHIRP_BULGE_W (command line or env) reaches r10_gen and the build; refuses
  placement 10e/10f with it (pre-edit archive/apply_r10_before_bulge.sh).  tools/rc3/placement_rc3_10g6.json = 10f6 +
  bulge (46 parts; differs from 10g by C836 / R395 only, as 10f6 from 10f), place_holes 0 failures on 48 parts.
  tools/podfix/thermal_gate.sh: NOTE line (OUTDIR/t2_boxes.txt) of THERMAL 12's four tight parts vs T2's boxes (grown
  frame; with the bulge also the moved box); verdict/exit unchanged; 9f: Q501 outside (since its move); 10g6: Q501,
  and Q504 / U508 outside T2's boxes but inside them moved W west.  pre-edit pre_bulge_thermal/thermal_gate.sh.
- 22:57 patch_negx v2 (tools/rc3/patch_negx.py; v1 in archive/patch_negx_v1.py): the grid's x0 is a whole number of
  cells (i0 = X_MIN / PITCH) and every cell <-> mm conversion is the unbulged grid's own (i + i0) * PITCH /
  int(round(x / PITCH)) - i0, so cells east of x 0 give bit-identical board x with the bulge on (v1's x0 + i * PITCH was
  1e-15 off at 112 / 801 cells; wq1's local stage refused two +3V3_PLL rows at (62-65, 12.3) on a GND via, which wp1b
  laid).  Fan via snap back to the original (global lattice).  Refuses a v1-patched copy.  gen/'s six files: v1 archived
  in archive/gen_negx_v1/, gen/ = pre_negx + v2 (unit test: pos / cell / shape_cells / simplify identical over the
  overlap).  Identity test id_negx2 (bulge off, A v2-patched vs B) running -> build/rc3/a24s/idcheck_negx2.  wq1 runs
  on v1 (its copy).  r10_gen on gen_g107 copies: off OK, on OK (same 4 off-board pieces as g101m).
- 22:59 wp1 ended: 3/17 in pieces (THERM_N SNS_SDA D402-K) = 14/16 FAIL; rails in pieces 6 FAIL; 62 refused; podx 8 (east, x>43). Reported. Ledger row written. Run dir kept (rails, trial.json, chk/).
- 23:09 ep1 ended: 15/16 (THERM_N 2) FAIL, negotiation undone; rails in pieces 7; 43 refused; S_TRIG box clean, no fallback; podx 1 (F9PB_3V3). np1/np2 plan baselines running (the coordinator's 62-refused question).
- 23:26 id_negx2: patch_negx v2 identity PASS (imported / pairs identical, pairs byte-identical, = f9's gate board). Ledger row. Identity runs' hardware/ dirs pruned (logs, imported board kept).
- 23:44 Coordinator 23:0x rulings: 62 refused rows to be explained (done: np1/np2 plan baselines: np1 = f9's copy fresh,
  no trial: 59 refused, 57 of wp1b's 62; np2 no table: 30; wp1b 62 = 28 line plan under r10 copper + 29 f9's table on a
  fresh board + 5 its pins); fold rule: west rows only (x < ~40), podx on every trial's rows; wq1's +3V3_PLL rows = v1
  artefact; thermal accepted.  Results: wp1b 15/16 (THERM_N, walled from U505.3 in the EAST pocket in all 4 trials),
  rails 9 (baseline np1/np2: +2V5_CML HEAT1_I); wq1 14/16 (+S_REF_MON: sheared-row stub), rails 5; ep1 15/16, rails 7.
  wq2 (v2 + 7 sheared trial rows cut) running, PGID 1253434, ETA ~01:10.  Reported side by side 23:4x.
  Run dirs kept for the fold: a24s_wp1, a24s_wp1b, a24s_wq1, a24s_ep1 (rails boards, trial.json, chk/). np1/np2 ended.
- 23:50 Coordinator 23:4x rulings: THERM_N's U505 end -> the east trial (ep2: U505 pocket rows + its SNS table rows +
  SNS_SDA's x 68-69 section cut and routed); west judged on 15 nets.  g101m and the SRC rework line (f9, table) RETIRED for
  the release path; release = fresh build of r10_gen on g10.7b (or g10.8), + bulge if wq2 beats wp1b, then seeds.
  Sequence: (a) r10_gen on g107b +/- bulge [DONE: build/rc3/a24s/gen_r107, gen_r107w (+3V3_PLL / SZG_SDA lobe-edge
  ends put back; archive/rc3_slow_r107w_before_handfix.json), close file build/rc3/a24s/close_none.json = {}];
  (b) np-style plan tests [RUNNING: a24s_nr1 (10f6) PGID 1259513, a24s_nr1w (10g6, W 4) PGID 1260479; g6 settings +
  r10 halos, R10_LINE=none, seed 1] -> replan refused rows (P2C_CLK, R509/R508, G0_SP, TX0_N) with agent 23's laycheck +
  sealed gate (--bans when it lands); (c) corridor trials AFTER THE RAILS (DRONECHIRP_TRIAL + TRIAL_AFTER_RAILS=1; hunk
  md5 bfb656d1 identical in gen/ and pk6; asked agent 23 about the fold's "stage": "rails"), first planning the
  corridor-crossing rail spurs out (bias +5V spur; +5V_HEAT, +2V5_CML east); west 15 nets + ep2; (d) fold west (x<~40)
  + east rows, podx on every folded row, plan test + plan_gates + sealed gate; (e) seeds.  wq2 to its end: wp1b vs wq2
  on 15-net count, rails beyond baseline, podx -> the bulge decision.
- 23:51 agent 23: the after-rails hunk is agent 13's, byte-identical everywhere (their md5 slicing 1020c6f6 = my bfb656d1); fold after-rails rows as "stage": "rails" with build/rc3/a23/fold_trial.py BASE TRIAL OUT --nets ... --stage rails [--box] (stops if a net not whole; pocket rail entries kept last); laycheck mandatory before a plan test (build/rc3/a23/laycheck.py BOARD_PI PLAN [--rows] [--bans]); bans.npz from gen_g107d's routes.ban_dump (DRONECHIRP_BANDUMP; identity runs pb32c/d in progress); rows must end exactly at via centres / in pads / on centrelines.
- 23:54 CORRECTION sent: wq2 (v2) refuses the same 2 +3V3_PLL local rows: C490's GND fan-out via at (62.7,12.9) in bulged builds vs (63.3,14.1) unbulged; grid nx 801 -> 841 changes cell indices (set-iteration order), equal-cost choices resolve differently board-wide: seed-like noise, not v1.
- 23:56 Coordinator: grid-only control -> a24s_wc1 RUNNING (PGID 1267409): gen_wc1 = gen_wp1b + patch_negx v2 + gen/'s
  outline with DRONECHIRP_GRID_XMIN (copy only: X_MIN = -4, the strip x -4..0 a cut-away along the whole west edge, ZONE
  from -4 as the bulge's; outline and parts unbulged); wp1b's launch + DRONECHIRP_GRID_XMIN=-4.  wq2 vs wc1 = the bulge's
  geometry alone (15 west nets, rails).  Rule for step (b) replanning: no planned row may depend on where an unplanned
  fan-out via lands (C490's GND fan-out via planned explicitly, or the +3V3_PLL rows routed round both landing spots).
- 00:04 wc1 (841-col grid, no bulge) LAYS both +3V3_PLL local rows: the grid width is not the cause. The bulged builds' C490 GND fan-out via moves because edge_plan.edge_vias walks the outline loop by arc length from its marks: the lobe adds 2W of perimeter, so the stitch vias downstream shift until the next mark (the tongue's east edge x 64.2: (64.2,11.02)/(64.2,11.82) vs (64.2/64.3,10.83/11.43)), and C490's fan-out picks (62.7,12.9). nr1w (g10.7b bulged) refuses the same 2 rows; nr1 (unbulged) lays them.
- 00:10 agent 23: g10.8 keeps the 9f outline (C490's via lands at (63.3,14.1): left unplanned there; I plan it in revision 10's replan); g10.8 ships without FF_NTC (pk6 walled FF_NTC_A_N in U416's pocket); pk8 trials -> g10.9 if they pass; pk8n notches the +3V3_PLL In2 pour off U416 (no pour at x < 38.5, y < 77.2; gen_pk8n only): if that becomes the release line, IN2_POURS["+3V3_PLL"] needs the same edit in revision 10's copy.
- 00:27 wc1 plan stage: 92 refused (62 = wp1b's; 30 interior GND-via refusals shared with wq2 / nr1w = X_MIN
  plumbing noise); wq2 vs wc1: 89 common, 13 wq2-only (the bulge's own: band rows, C490 area via stitch phase), 3 wc1-only.
  nr1 (g10.7b + r10, 10f6): 3199 laid, 30 refused (= np2's 30) + R540.2 via spot + L289-Pad1 leg via (Q504.1).
  nr1w (bulge): 85 refused (27 of nr1's; 14 band; 44 far = X_MIN noise + C490 area).  Reported 00:2x; proposing to
  replan on nr1 (unbulged) now.  Refused lists: scratchpad r10/ref_nr1.txt, ref_nr1w.txt, ref_a24s_wc1.txt, ref_a24s_wq2.txt.
- 00:28 COORDINATOR: BULGE SHELVED (21:23 rule: wp1b's west corridor passed; THERM_N's failure is east). Release line unbulged: placement 10f6 on g10.7b (gen_r107), then g10.8. Bulge stays built behind its flag as fallback (back only if the after-rails west trial on the replanned nr1 plan fails on west nets). wq2 / wc1 finish for the record only. 30 rows: plan the GND vias rows depend on (C490 fan-out; R543-Pad2; SZG_SCL) rather than moving rows; check R540.2's via spot vs agent 23's C515/R537 edits in g10.7b; laycheck + sealed gate (--bans when out) before the next plan test; then after-rails trials (west 15 with the block boxes as they stand, ep2 east with THERM_N).
- 01:1x COORDINATOR RULINGS (+2V5_CML find): (1) lobe APPROVED for a revision-10 netlist only, gen/routes.py supply_pours +
  r10_gen; ~x 63.35-65.5 y 38.85-41.0, TX1 via pair and GND via (64.9,38.3) outside; conditions (a) zone-piece check one
  piece feed->flip-flops, (b) dc.py +2V5_CML drop on the r10 plan test no worse than pb32b 0.123 % after pll + kelvin check
  passes, (c) EM P29 before release (provisional until then); flag-off identity: 9f build with the code present and a 9f
  netlist byte-identical.  (2) NEW GATE tools/rc3/zone_pieces.py: every supply pour (In2 +2V5_CML +3V3_PLL +3V3_RF +3V3,
  entry pours, F/B rail pours) filled polygons per layer after refill; FAIL if a piece holds a load pad/via but no path to
  the feed other than through another piece of the same zone; run on pb32b (pass) and nr1 (fail +2V5_CML); send as a
  plan_gates line.  (3) C280 replan approved; drain_pour >= 120 mm2 by checks.py.  (4) HEAT1_I approved; check with the
  halo/clk_clear rules vs P2C_CLK's lane.  (5) +5V_HEAT 0.6, INJ1_P detour (show matched delay after tune.py on the plan
  test), R543-Pad2 via (16.5,56.9), C490 GND via, D701.2 via: approved.  (6) cut-and-ep2 approved: ep2 after the rails,
  THERM_N SNS_SCL SNS_SDA + the six, east block box as the trial keep-out (DRONECHIRP_TRIAL_KEEPOUT, main gen/routes.py
  7b07ebaea14e), podx on the fold.  (7) L289 leg via, R540.2 row via: leave.  (8) bulge stays shelved (wq2 14/16).
- 01:4x DONE: lobe in gen/routes.py (bdd888c4556f; pre-lobe archive/routes_before_cml_lobe.py) + tools/rc3/r10_gen.py
  (b79287097076; pre archive/r10_gen_before_cml_lobe.py); flag-off identity PASS (9f STOP_AFTER_PLAN, fda5148e565e both).
  tools/rc3/zone_pieces.py written: pb32b 0 FAIL; nr1 (fill_planned) FAIL +2V5_CML (stem piece R496.2/U410.1).  CAVEAT: a
  default-rules fill shows a false 9.4 mm2 piece at (50,65.6)-(54.3,68.9) -> always run on fill_planned's board.
  HEAT1_I's approved B route WITHDRAWN (crossed Q501-D's drain pour; pi extract of an unfilled board has no zones).  With
  pours: strict no route; laycheck-only route (local stage, 3 vias) seals Q501.1 -> recommend HEAT1_I into ep2 with Q501-G.
  C280: via back at 9f's (13.5,58.1) (0.00 mm2 of Q504-D fill; 124.37 with tongue) + In2 0.4 to the 0.8 feed.
  R543-Pad2 rows dead (R543_LINK) -> removed; SZG_SCL #16, SNS_SCL #92/#114/#115 orphans -> removed; D701.2 unplanned.
  +5V_HEAT 0.55 at x 62.975 (0.325 to P2C_CLK_P).  replan/nr2: nr2_patch.json, apply_patch.py, geo.py, rc3_slow_nr2.json
  (eb6089b3ab40).  gen_r108 = gen_g108 + r10_gen (close_none); gen_nr2 = gen_r108 + patch.  nr2 launched 01:42 PGID 1311598.
  Reported 01:4x.  Ledger: wq2, wc1, idL rows.
- 01:5x Coordinator 02:0x: HEAT1_I -> ep2 with Q501-G (if both don't fit: INJ1_P's B rows or a Q501 move, the
  coordinator's call); C280 via accepted as a listed laycheck --bans exception; orphans + 0.55 +5V_HEAT accepted;
  STANDING RULE: every replan/check on a fill_planned board or with pours modelled (told agent 23); zone_pieces line being
  installed by the coordinator (plan_gates.sh.new); lobe accepted, provisional until P29.
  Launched: ep2 (a24s_ep2, PGID 1318452; gen_nr2 + TRIAL after rails, 10 nets, keep-out east box less U505's corner
  76.5-80 x 37-44.4: U505 / C510 sit inside the box in revision 10); wn2 (a24s_wn2, PGID 1319537; wp1b's 17 west nets
  after rails, no keep-out).  nr2_post.sh waiter (background) -> build/rc3/a24s/post/nr2.*: plan_gates, zone_pieces,
  laycheck --bans, INJ1 legs (tools: scratch skew/inj1.py; pair_skew's pod list has no injection rows, so tune.py never
  matches INJ1 on the pod).  Pruned runs wq2, wc1, nr1w, np2.
- 02:0x Coordinator METHOD CHANGE: trials for nets crossing / near the edge blocks run on the revision-10 build itself
  (agent 23's 9f box keep-outs too crude: the west box covered the x 13.5-14.1 corridor).  Mine: the west trial, ep2
  (THERM_N, HEAT1_I, Q501-G ...).  Agent 23: TH201's FF_NTC pair + LED legs D402-K / D403-A on my gen copy.  When nr2
  passes its gates: gen_nr2 path + plan md5 + env into this file, tell agent 23, agree who trials what (wn2 already holds
  FF_NTC_A_N/P, D402-K, D403-A as wp1b's 17).  Rows that fit r10 fold back into agent 23's g10.x; r10_gen carries them.
  Release seeds on the r10 line after plan_gates (6 gates incl. zone_pieces) + sealed with bans + corridor folds.
- 02:0x PROBLEM (ep2): revision 10 put U505 / C510 INSIDE the east box (U505 at 78.25, 42.0), and the J801 strip
  x 77.7-80 y 27-41 is ruled out (1.0 mm from J801 / J803's launch boxes, 0.5 at U505.1): with the box as keep-out
  U505's three pads are walled by construction.  ep2 as launched carves U505's corner (76.5-80 x 37-44.4) but has no J801
  strip -> its U505 routes are not valid (interim read for the six + HEAT1_I / Q501-G only).  Fix: plan U505's three
  links inside the box on nr2's filled board with scratch clos/close_plan.py (the planner that made 9f's accepted table:
  pod_hard 1.0, pod_cross, launch_margin 1.0, J801 strip keep-out, fast_cl 0.32, only_first; conf
  scratch nr2/u505/conf_u505.json), check closechk / linkfast / podx / laycheck --bans / sealed, add as stage "rails"
  entries, relaunch ep2 with the whole box + J801 strip as keep-out.  9f's table links as they stand: 12 of 76 rows
  refused on nr2's geometry (fresh-line rails +3V3_RF / +2V5_CML / +5V and S_TRIG / TX_EN_3V3 rows in the box).
- 02:4x nr2 ENDED (02:26) + gates (02:37): 0 refused; rails in pieces HEAT1_I (ep2) + ISNS_3V3 (NEW: R510-Pad2 / +5V took
  its nr1 room at x 37-44 y 27-30; plan rows there identical to nr1's).  plan_gates (coordinator's 6-gate version):
  zone_pieces PASS (14/0), +2V5_CML 0.123 % PASS + kelvin PASS, drain_pour 124.2 PASS, heater_tj PASS, thermal PASS,
  sealed FAIL D403.2 (g10.8's own; g10.9 fixes), gates_planned 6 FAIL as pb32b (+3V3_PLL 1.301 % vs 1.138; cavity 5 vs 4:
  new In3-In4 7.653 GHz at INJ0_N's via (19.2, 60.3)).  laycheck 0/3525, 27 on bans.  INJ1: tune.py does not match it on
  the pod (pair_skew's pod list has no injection rows): INJ1 alone +40.5 ps (pb32b +38.5; the detour +2.0), U301->U810
  +33.1 (pb32b +31.1).  Reported 02:4x.  Ledger row.
  gen_nr2: build/rc3/a24s/gen_nr2 (plan eb6089b3ab40, routes.py d0483c47a513); env build/rc3/a24s/nr2_launch.sh.
  gen_nr3 = gen_nr2 + ISNS_3V3 (main; nr1's route: scratch nr3/isns_rows.json) + U505 links (rails; close_plan on nr2's
  filled board: scratch nr2/u505/links_u505b.json; closechk 0, linkfast 0, podx 0 fail, laycheck 0 refused / 26 bans)
  + SNS_SDA #45 trimmed to y 36.3: plan b7212db6e649.  nr3 launched 02:34 PGID 1336715 (nr3_launch.sh).
  ep2 STOPPED (corner carve reached J801's strip); ep3 launched 02:34 PGID 1337754 (gen_nr3; keep-out east box + J801
  strip 77.7-80 x 27-41).  wn2 stopped (split), wn2b 02:09 PGID 1326648 (13 west nets, gen_nr2).  Agent 23 told:
  split agreed; gen_nr3 for their plan tests.
- 03:0x pll_test nr2 (build/rc3/a24s/pll_test.sh, FINISH_LINE 10f6): +3V3_PLL 0.721 %, +3V3_RF 0.693 %, +2V5_CML 0.123 % PASS.
  Cavity: no legal GND via within 1 mm (none within 2.1) of INJ0_N's via; (17.0, 60.15) clears the 7.653 GHz mode (5 -> 4).
  Coordinator 03:0x: HOLD "GND INJ0_N return r10" out of gen_nr4 (0.38 mm from agent 23's TH201 NE exit via (16.65, 60.3),
  FF_NTC_A_P's only way out); after agent 23 plans TH201's legs, place the return via clear of their rows inside the mode's
  extent where cavity.py shows it cleared; else leave it to finish's cavity_fix.sh and report the figure.
  Scratch: nr3/inj0/ (spot.py, cavA.log, cavity_pod_a24s_inj0A.json, rows_inj0.json).
- 03:2x nr3 ENDED 03:19: 0 refused (main 3308 incl. ISNS_3V3; rails-stage U505 59 laid); rails in pieces +2V5_CML, +3V3_RF,
  HEAT1_I (chain: planned ISNS_3V3 -> R510-Pad2 detour 164 mm (nr1 69) into +3V3_RF's In3 room x 58-65 y 21-22 -> +3V3_RF
  failed -> its partial copper by R712 cut +2V5_CML).  kicad_pieces: +3V3_RF 1, +2V5_CML 2, HEAT1_I 1.  Superseded.
  gen_r109 = r10_gen(gen_g109) = gen_r108 + "ESC D403.2" only (code identical).
  nr4a (gen_nr4a plan a2da70de28b2; nr4a_launch.sh; PGID 1360815) = gen_nr3 + ESC D403.2 + "Net-(R510-Pad2) r10" (nr1's route, 28 rows, main).
  nr4b (gen_nr4b plan 7680aeee3095; PGID 1360821) = nr4a + ISNS_GNSS r10 (nr1, 20) + +3V3_RF r10 (nr1&nr2-not-nr3, y<61, 79)
  + +2V5_CML links r10 (8).  Scratch nr4/ (mkrows.py, chk.py, rows_*.json).  Agent 23: TH201 legs build/rc3/a23/r10/legs4_rows.json
  (7da04a6f11aa), their nt1 on gen_nr3t ~03:45; return via to be placed on nt1's filled board.
- 03:2x coordinator: nr4b is the base if both pass; then freeze every rail-stage route outside the corridor trial areas as
  planned copper ("rails of record"); +5V_SZG must be whole on nr4b (zone_pieces) else move the 2 +3V3_RF rows; confirm R510's
  width/vias.  R510 check: nr1's route = the rails router's own (heat class tier 0.4 mm, 21 tracks 69.2 mm, 7 vias 0.45/0.25),
  as nr2's (0.4 mm, 7 vias); nr3's detour was the narrowest tier 0.25 mm, 164 mm, 15 vias.  String current 0.75 A
  (cases_pod heater case; checks.py power_vias): 0.75 <= 0.833 A a 0.25 mm drill (VIA_AMPS 1.0 per 0.30), floor 0.20 mm.
- 03:28 ep3 STOPPED (gen_nr3's rails broken: R510 detour; first pass: Q501-G walled at Q501.1's escape end inside the east box (59.8-62, 59.7-61.1: the keep-out box walls it, as U505); HEAT1_I walled from Q501.3/R505.1 (P2C_CLK_P, LOOP1, C401 planned copper); SNS_SDA/SCL walled at U508's west pocket; S_TRIG (J1.27), PPS_3V3 (U403.4) walled north-south).  ep4 to run on the rails of record with Q501's nets planned like U505's.
- 03:33 corridor areas for the rails of record: TH201 box x 8-27 y 57-76 (agent 23: all 45 leg rows inside; rails there left to the router until the legs fold, then frozen from that build); east box 60-80 x 37-62 + J801 strip; west TBD from wn2b's routes.
- 04:02 agent 23: nt1 (gen_nr3t + legs4) left +3V3_RF in pieces: U712.6/C735.1's tie (nr2: F (17.4,69.3)-(16.3,73.8), In2 west y 73.7-74.7 to x 3.4, back along In2 y 76 to via (27.2,77.3)) is cut by P's x 8.55 strip / In2 y 74.1-75.25; legs4 WITHDRAWN; they plan the tie with the legs.  TH201 corridor box widened to x 0-28 y 57-78.  nr4b main: 1 refused (ISNS_GNSS r10 F (20.5,18.6)-(20.5,20.5) vs ESC D403.2's via (20.1,20.2)).
- 04:25 nr4a/nr4b ENDED ~04:08, gates 04:21 (ledger rows).  nr4a: sealed R444.1 (router +3V3_RF y 11.2); else clean,
  +3V3 2.669 %.  nr4b: SCL U505 rails-stage rows refused (east box rails), ISNS_GNSS row vs D403.2 via, +3V3 3.252 % FAIL; sealed PASS.
  pp4b (gen_nr4b stopped after pairs, PGID 1364437) -> scratch nr4/pp4b_pi.json.  Rails of record: scratch nr4/rr.py ->
  ror_nr4b.json (524 rows, 19 nets; corridor boxes 0,57,28,78; 0,28,16,58; 52,37,80,70; 77.7,27,80,41).  gen_rr1 (plan
  6153e0fa4e87) = gen_nr4b + RoR (after the pockets) - ISNS_GNSS's refused row; rr1 launched 04:16 (PGID 1382409).
  Next: if rr1 reproduces nr4b's rails -> rr2 = rr1 + U505 links at main stage + widened frozen +3V3 rows (laycheck);
  else RoR from nr4a with nr4b's north +3V3_RF rows.  Then Q501-G/HEAT1_I links (close_plan) and ep4.
  Reported 04:2x; agent 23 given pp4b + cut.
- 04:4x +2V5_CML item (coordinator's (a)/(b)/(c)): the (48.4, 63.3) pair was MY TOOL ERROR (kicad_pieces --refill --rules
  RUN: no .kicad_pro/.kicad_dru there -> KiCad's default rules; the In2 fill drew back 2.9 mm); on the run-rules fill
  (build/rc3/planned/RUN, no refill) pb32b, nr2, nr4a have no +2V5_CML item.  REAL find under it: nr4b's C738.1 island
  (router via (29.2, 60.2)) grazes the planned In2 row (29.8, 60.1)-(29.8, 59.0) w 0.8 by 0.0015 mm2: geometric tools
  (router, zone_pieces, laycheck) call it joined, KiCad (anchors) does not.  New gate tools/rc3/kicad_rails.py
  (4e6213841139; KiCad DRC on the fill for "+*", ISNS_*, heater nets) + tools/rc3/plan_gates.sh.new (18b81cd42f50, 7th
  gate; the coordinator installs).  kicad_rails: pb32b 0; nr2 ISNS_3V3, HEAT1_I; nr4a HEAT1_I; nr4b +2V5_CML, HEAT1_I.
  pll_test: nr4a +3V3_PLL 0.702 / +3V3_RF 0.874 / +2V5_CML 0.123 PASS; nr4b +3V3_RF 1.437 FAIL (LMK1D1204 U104), +3V3 3.252
  FAIL.  Coordinator 04:4x: RoR from nr4a (no nr4b +3V3_RF north rows) approved; ESC R444.1; rr1 = method test only;
  suspect counts = kicad_pieces --refill on rails boards (mine: nr3's "+2V5_CML 2", nr4a/b kpieces 103, kp25_*; no ledger
  row).  nr4_chain.sh now runs kicad_rails on the planned board.
- 04:47 rr2 (gen_rr2 plan aa87f821af03; rr2_launch.sh; PGID 1402415; chain 1403228) = gen_nr4a + ESC R444.1 (replan.py
  free at CLR 0.19: F (21.55,11.9)-(19.65,11.85) + via (19.65,11.85) to In2; beside nr4a's frozen +3V3_RF trunk, so no
  R444 box) + U505 links at main + RoR cut from nr4a (pp4a_syn = pp4b less nr4b-only rows + nr4a ISNS_CML/RF; 19 nets
  637 rows; boxes as rr1) with +3V3 widened 89 -> 0.4, 69 -> 0.3 (+46.7 mm2 over 312 mm; 4 pour-side rows kept 0.2).
  laycheck on nr4a + bans: 0 of 698 refused, 34 on bans (26 U505 approved, 8 router-made pour edges).  Inputs for agent
  23: build/rc3/a24s/rr2_inputs/.  rr1 chain 1403226 (method test).  Q501-G/HEAT1_I box links not in rr2 (ep4 next).
- 04:52 rr3 (gen_rr3 = gen_rr2 + agent 23's 5 TH201 entries before "+3V3 pocket"; plan 31ea28283aa6 = their
  plan_rr3_th201.json; rr3_launch.sh; PGID 1406020; chain 1406035).
- 04:58 rr1 ended: main 3968/0 refused, rails stage 5 refused (SNS_SCL U505), rails in pieces HEAT1_I only; nr4b's rails
  outside the boxes reproduced item for item; box rails differ; two box links leave the west box (+3V3, +5V).  Ledger row.
- 05:0x Q501-G / HEAT1_I box links: NOT feasible under the strict model or the router's bans (replan.py; close_plan_b.py =
  close_plan + BANS/pour_ok options, scratch clos/): revision 10's P2C_CLK pair on In3 x 63.65-63.95 y 40.7-65.6 sits on
  9f's HEAT1_I In3 path; In2 +3V3 pour y 65-73; via-in-pad -0.15 mm short.  Bans-free close_plan links (scratch
  ep4/links_hq2.json) break P2C_CLK's halo (0.41-0.49 mm) and an F keep-out: not used.  Q501-G legal only as a 70 mm
  3-via detour (links_hq4.json).  Reported; recommendation: leave to ep4 on rr3.  ep4/plan_rr4.json + rr4_delta.json kept.
- 05:08 coordinator 05:0x: (a) first: ep4 on rr3 WITHOUT the east-box keep-out (J801's strip only); if ep4 fails HEAT1_I,
  a walls analysis for a B/F crossing of P2C_CLK (y 59-66) before any exception; then (b) the In2 hop as a listed bans
  exception (orthogonal; zone_pieces + kicad_rails PASS; +3V3 <= 2.7 %; cavity/pdn no worse); Q501-G's 70 mm path (c)
  only by a plan test with kicad_rails; (d) rejected.  Plans/deltas live under build/rc3/a24s/ (not scratch).
  ep4 (ep4_launch.sh; gen_rr3; TKO 77.7,27,80,41; PGID 1412935).  Moved: scratch r10/ep4 -> build/rc3/a24s/ep4/
  (plan_rr4.json, rr4_delta.json, links_*.json, conf_*, board_rr4pre.json, tools/ close_plan(_b).py rdump.py edge.py
  mkbox.py replan_w.py); the rails-of-record cut's tools and outputs -> build/rc3/a24s/rr2_inputs/cut/.
- 05:2x agent 23: standing rule (coordinator): no long signal run on In2 where a supply's In2 feed can go.  D403-A leg
  approved for rr3's line: rr3d = gen_rr3 + "D403-A leg r10" (their plan_rr3_th201_d403.json b7d34b4457ae; launched 05:37
  by rr3d_when_cores.sh, PGID 1427800).  U750 +3V3 (rr1t 3.973 %): agent 23's "+3V3 U750 feed r10" (In2 0.4, 39.2 mm, to
  my frozen trunk end (35.4,53.1)); rr4 = gen_rr3 + D403-A leg + U750 feed (their plan_rr4_a23.json 96ecf493790a; queued
  by rr4_when_cores.sh, PGID 1428296).  ep4's box-link draft renamed ep4/plan_boxlinks_draft.json, boxlinks_delta.json,
  boxlinks_rows.json.  emq3 (PGID 1142508, f5 EM singles from 12-12 20:50) still running, 8 threads.

## 05:49 12-13: rr4 owns the release line; the In2 exception's probe; finish recipe handed to agent 23
- Coordinator: 9f's seed campaigns are over; agent 23 runs the 4-seed r10 campaign on rr4's plan once rr4 passes (7 gates,
  pll_test, +3V3 <= 2.7 % at every load). I own the line, ep4, HEAT1_I/Q501-G, the corridors.  In2 rule's one exception:
  a long signal on In2 only where no F/B/In3 path exists and every displaced supply load passes dc: TH201's N leg
  (17 mm, y 74-77), judged on rr4 at U414, C430, U206.27, U750.
- Given agent 23: gen build/rc3/a24s/gen_rr4 (tree 285377e22bd6), plan md5 96ecf493790a, rr4_launch.sh's env less
  STOP_AFTER_RAILS/BANDUMP, plus DRONECHIRP_NEGOTIATE=1 (f5/f9 carried it; the coordinator withdrew the off/on split).
  Seeds 301-304 (a23f_r10s301..304), ledger "r10", launcher build/rc3/a23/r10_seeds.sh (waits on my rr4 verdict).
- Release finish recipe (agent 23's build/rc3/a23/r10_finish.sh matches): FINISH_LINE=10f6 RC3_NL=10
  FIX_PLAN=build/rc3/runs/a24s_rr4/rails.kicad_pcb finish.sh, 16 default steps, other knobs default; then kicad_rails on
  16_fields.  RC3_NL=10 is load-bearing (split/cav/fields read frozen_hw_rc3_${RC3_NL:-9m}'s netlist).
- New: build/rc3/a24s/dc_probe.py PCB_JSON OUT_PREFIX (em python, DRONECHIRP_REV=rc3): dc.py's +3V3 case plus probe
  sinks at U414.5/8/12 (0.55 mA), C430.1, U206.27; repo files untouched.  build/rc3/a24s/dc_loads.sh LOG: per-load rows.
  Baselines (+3V3 copper, pll_test boards):
    nr4a: U750 2.678, pMCU 2.387, U901 2.080, U414 2.262, C430 2.266, U206.27 2.290  (all <= 2.7)
    rr1 : U750 3.309, pMCU 3.095, U901 2.629, U414 2.815, C430 2.819, U206.27 2.997  (rr1 = method test, nr4b box rails)
- rr2 ended 05:40: 0 refused at every stage; rails in pieces HEAT1_I only.  Chain (gates, kicad_rails, pll_test) running.
- 06:00 rr1's chain done: pll_test +3V3_PLL 0.721 % PASS, +3V3_RF 1.434 % FAIL (LMK1D1204 U104), +2V5_CML 0.120 %,
  +3V3 3.297 % FAIL (U750; pMCU 3.084, U901 2.620).  rr1 (method test, nr4b box rails) closes with 7 gates: fill info,
  gates_planned FAIL (6 of 9), heater_tj/thermal/sealed/zone_pieces PASS, kicad_rails FAIL (+2V5_CML 1 graze, HEAT1_I 1);
  laycheck 5 of 4295 refused, 61 on bans; INJ1 whole-path skew +33.1 ps (<= 45).
- rr3 ended 05:55: 0 refused, rails in pieces HEAT1_I only.  Early +3V3 read (dc_probe on plan-gate boards):
    rr2: U750 2.466, U206.27 2.092, U414/C430 1.910, pMCU 2.073, U901 1.730  (all <= 2.7)
    rr3: U750 2.974 FAIL, U206.27 2.805 FAIL, U414/C430 1.911, pMCU 2.476, U901 1.731
  The TH201 fold moved the corner's router +3V3 (x<=28, y57-80): In2 0.2 34.4 -> 11.1 mm, In3 0.2 15.4 -> 1.8, F 0.2
  6.3 -> 21.9.  U206.27 and U750 share the thin chain (U206.27 at 200 mA puts U750 at 8.87 %): rr4's U750 feed should
  lift both.  rr3 also has Net-(U201-R) 5.2 mm on In2 (rr2 none; router pairs net displaced).  Sent to agent 23.
- 06:06 rr2's plan gates (nr2_post done 06:03): fill info; gates_planned FAIL (6 of 9: dc +3V3_PLL 1.298 % pre-widening,
  pdn 16/52, cavity 3 modes, checks 10, jlc 4, drc 1 clearance; dc_pin PASS); heater_tj PASS; thermal PASS (P2f 2.52 ps,
  Ls 0.0173 dB); sealed PASS (0 sealed, 0 of 12 escapes); zone_pieces PASS (14 nets); kicad_rails FAIL (HEAT1_I 1 only:
  nr4b's +2V5_CML graze gone with the nr4a RoR); laycheck 0 of 4304 refused, 61 on bans; INJ1 +33.1 ps.  Planned-board
  +3V3_RF 0.946 % at U104 (pll_test pending).
- agent 23's rr4b (a23f_rr4b PGID 1444480, chain 1443526; gen build/rc3/a23/r10/gen_rr4b, plan 288ce0dc30ed = rr4 +
  "+3V3 U206 tie r10" + "FF_NTC_A_N leg r10b") runs beside rr4 (coordinator approved).  Both pass -> rr4b is the seed base.
- Walls prep (HEAT1_I, ahead of ep4's verdict): build/rc3/a24s/walls/walls.py (B/F item list + png) and walls_astar.py
  (strict model, HW 0.25, rr3's rails board and bans).  Passes: A hard / B slow rows nudged <= 0.5 mm / C slow rows crossed:
  NO LINK.  D (later-stage router copper movable at 50, slow rows 200): 26.8 mm B north detour (y 55.4) + 1 via.  E (forced
  crossing of P2C_CLK at x 63.3-64.3 within y 59-66): 28.4 mm, crosses at y ~59.4 on B, 1 via (73.1,60.15) to F; displaces
  only router copper: GND via (57.2,60.5), GND B (64.3,59.1)-(65.5,60.3), +2V5_CML via (65.7,59.6), +2V5_CML B rows
  (65.3,58.6)-(66.6,57.3) etc., G1_BP F (70.8-72.3, 59.75); no slow plan row, no fast/rail plan row.  Note the RF nets
  by plan, fence/paddle vias and the ground/rail vias beside the passives are laid BEFORE the main stage (run.log 904-905).
- 06:30 rr2's pll_test (06:29): +3V3_PLL 0.721, +3V3_RF 0.864 (U104), +2V5_CML 0.166; +3V3 U750 2.458 worst, pMCU 2.066,
  U901 1.725; probes U206.27 2.092, U414/C430 1.910.  rr2 passes everything but HEAT1_I.  rr3's gates: as rr2 bar cavity 4
  modes and laycheck 1 refused (S_RX_SEL via at the 0.385 bound to FF_NTC_A_P In3).  rr3d ended 06:28 (0 refused, HEAT1_I).
  Reported to the coordinator 06:33 with my "pass" reading for rr4 (HEAT1_I the known open).
- 06:32 Coordinator: pass bar for rr4/rr4b accepted as written; dc_probe kept.  HEAT1_I: wait for ep4; if it fails,
  plan the forced y ~59.4 B crossing at a stage before the displaced items, anchored both ends, router places them around
  it; the plan test must show G1_BP whole and meeting its rules, the GND via's cavity mode not newly flagged, zone_pieces
  and kicad_rails clean on +2V5_CML.  Walls report only if that fails too.
- WATCH at the finish's DRC: rr3's S_RX_SEL via (23.5,67.8) at exactly 0.385 mm (the bound) to the FF_NTC_A_P In3 row
  (stands, coordinator; carries into rr4/rr4b).
- Found: G1_BP's F stretch (70.8,59.75)-(72.3,59.75)-(72.55,59.58) is NOT router copper: it is lane 1's bias skeleton
  (gen/rc3_split_bias.json lane1, my Phase-1 table), laid by rc3_split before the early stage.  The crossing must avoid it.
- 06:36 rr4 ended 06:29: early/local/main 150/118/4128 laid, 0 refused; rails in pieces HEAT1_I only; chain running.
  rr3's pll_test (06:32): +3V3_PLL 0.736, +3V3_RF 0.863 (U104), +2V5_CML 0.123; +3V3 U750 2.966 FAIL, pMCU 2.469, U901
  1.725; probes (pllt board) U206.27 2.805 FAIL, U414/C430 1.911.  ep4 at TRIAL negotiate round 16 (HEAT1_I in pieces).
- HEAT1_I crossing prepared (held until ep4's verdict): build/rc3/a24s/walls/cross_v3.json, 6 B rows at 0.25, 20.2 mm,
  0 vias: (57.6,63.8) [on the west 0.4 row's centreline] -> (57.6,61.35) -> (57.15,60.9) -> (57.15,60.0) -> (58.2,58.95)
  -> (68.35,57.6) -> (70.95,61.3) [inside the east via (70.9,61.5), 0.206 of r 0.225]; crosses P2C_CLK In3 at y ~58.2.
  rowcheck.py on rr3's rails board: conflicts only with GND/+2V5_CML router copper (to be displaced: GND vias (57.2,60.5),
  (59.2,59.3), (63.1,58.0), GND B (64.14,58.84)-(64.6,58.0), +2V5_CML B rows/trunk near (65-71, 57-59.3), via (66.6,57.3)),
  and INJ1_P at 0.472 (strict 0.5) at the east via (the via itself sits at 0.195).  G1_BP (bias skeleton) untouched.
  gen_hx1 = gen_rr4 + "HEAT1_I crossing r10" (stage local), plan 62ef0b691353; hx1_launch.sh (R=a24s_hx1).

## 07:15 12-13 PAUSE (owner: "pause until Tuesday 2pm pacific") -- COLD-RESTART STATE for Tue 2026-12-15 14:00 PST
Running at the pause (let finish, nothing new launched): hx2 (a24s_hx2 PGID 1476432, chain nr4_chain 1475491) and four EM
sims of emq3 (r10f5sBP2CCLKN/P, BSALERTN, BTXEN3V3; emq3's loop and the pending launcher stopped 07:1x).  Their results
are appended below as they end.  Lane server a24s_ls1 stopped unused.  rr4's chain done 07:06.  Nothing else of mine runs.

### TUESDAY LIST (in order)
0. Read "TUESDAY DIRECTION" below first (freeze every rail; supersedes items 3-4's build order).
1. laycheck: check the new rows against each other.  Blind spot (found 07:1x by date): tools/rc3/laycheck.py tests each row
   against the board's copper only, never the rows of one --rows file (or the new entries) against each other; v5's PLL
   link sat 0.100 mm edge to edge from the reshaped U750 feed and laycheck passed it (lay_slow would refuse it at the plan
   test).  Not changed during the pause (the coordinator).  laycheck.py at the pause = 5ee607b9fd6a (the "no net" check;
   the coordinator commits it with the pause commit).
2. Read hx2's result (below) and agent 23's rr4b / rr4c pll_test.  Expect +3V3_PLL ~1.03 % FAIL on all three (same feed).
3. Build hx2p (designed, accepted by the coordinator 07:1x, NOT built) -> seeds 301-302's base if it passes.
4. hx3 = hx2p + RX1 via-pair move + HEAT1_I link (approved, NOT built) -> seeds 303-304's base (every rail whole); if
   hx3 fails or is not in by ~10:00 on the day, seeds 303-304 go on hx2p.  Seeds: agent 23's r10_seeds.sh takes GEN,
   PLAN_MD5, BASE (the plan test whose rails.kicad_pcb is the finish's FIX_PLAN), SET, SEEDS; ledger marks "r10 hx2"
   / "r10 hx3".  Send agent 23 gen path + plan md5 + run name as each passes.
5. EM (the coordinator 07:5x): of the eight f5 drop-net singles only ISNS_CML moves lane-1 isolation (70.5 dB vs stock
   47.1, bar 71.3); with S_TRIG's earlier result it points to the sense nets bridging into lane 1's path.
   5a. On rr4b (the release base) check where ISNS_CML and S_TRIG run relative to C301 -> FL801, by layer and closest
       approach.
   5b. Run the lane-1 EM box (strip_iso gnss1_r10, --nb7 U301 --rl C301/C302/C307) on the release base itself, not f5,
       once the rails are frozen.  If isolation is short there, plan ISNS_CML (and S_TRIG if needed) clear of lane 1 as
       part of the frozen rails.  (This run is also the lobe's P29 and covers the RX1 move: same window.)
   5c. The four unrun singles (r10f5sBNetR509Pad2, BNetR510Pad2, BNetC401Pad1, BVIO; emq_saved/) ONLY if the
       release-base EM still falls short with ISNS_CML dropped.
6. EM owed otherwise (below).  7. Phase 2 file list additions (below).  8. INJ0_N return GND via (ON HOLD per rulings).

### TUESDAY DIRECTION (the coordinator, 07:49 12-13, after hx2's +3V3 fail): freeze every rail, the router routes signals only
hx2 / rr4c failed +3V3 because the frozen RF link pushed +5V's bias feed (R757/R758) west into U750's +3V3 corridor: the
same chain as before, now inside the corridor boxes we left unfrozen.  The boxes' slow nets are now planned (TH201, D403-A,
U505, Q501-G, HEAT1_I approved), so the boxes no longer need the router's freedom for their rails.
1. Start from ONE board on which every box rail is whole: rr4b qualifies (rails in pieces HEAT1_I only) apart from the
   +3V3_RF east link (lost on rr4b; U104 1.502 %).
2. Freeze every rail route inside the boxes too (TH201 x 0-28 y 57-78; west x 0-16 y 28-58; east x 52-80 y 37-70; J801
   strip x 77.7-80 y 27-41): rr4b's +5V east path to R757/R758 (0.3 mm, x 38-79, y 40-131), its +3V3 west branch to
   U750's north vias ((4.9,45.6)-(3.4,47.1)-(2.2,47.1)-(1.3,48.0)-(1.3,54.2) to (0.9,55.4)/(0.9,56.0)), and the rest of
   rr4b's in-box rail copper (every supply / heater net's rails-stage router copper inside the boxes, as nr4a's rails of
   record were cut outside them), plus rr3d's +3V3_RF east link (rflink_rows_v2).  Reconcile them against each other
   with laycheck -- including the new rows checked against each other (item 1's blind spot).  Where the RF link and
   rr4b's +5V path collide (the RF link's In3 x 66 y 46.9-51.1 and In2 y 63.6-64.7 rows vs rr4b's +5V router copper:
   laycheck's 7 refusals on rr4b's board), one of the two is re-drawn by hand.
3. Then add PLL link v6, feed v3 (replacing the U750 feed's west dog-leg) and the RX1 move with HEAT1_I's link, as rows
   checked against everything frozen.  NOTE: the PLL link / feed v3 were checked on rr4b with the router's thin +3V3_PLL
   detour removed; with rr4b's in-box rails frozen, recheck them against the frozen +3V3 west branch and +5V copper.
After that the router's only job is signals: every rail is planned copper; pll_test, dc_probe (+3V3 every load),
zone_pieces and kicad_rails confirm.  Then the seeds (301-302 / 303-304 per the split; send agent 23 gen + md5 + run).
Tools for the cut: how nr4a's rails of record were made (rr1's method: rail-stage router copper outside the boxes ->
planned rows "X rails of record"); here take the same from rr4b's rails board INSIDE the boxes (rows "X box rails r10"),
stage main, after each net's rails of record.

### Pass bars (in force)
Plan test for a seed base: the 7 gates as rr2's (HEAT1_I the only rail net in pieces -- for hx3 NONE; heater_tj, thermal,
sealed, zone_pieces PASS; gates_planned no worse than rr2's 6 failing sub-gates); pll_test: +3V3_PLL and +3V3_RF <= 1 % at
every load (U104 included); +3V3 <= 2.7 % at every load (dc_probe: U414, C430.1, U206.27, U750 included).  hx3 adds: every
rail whole by kicad_rails (HEAT1_I included), G1_BP whole and meeting its fast rules, the crossing's GND via cavity mode
not newly flagged, zone_pieces and kicad_rails clean on +2V5_CML.

### The builds (gen copies under build/rc3/a24s/; placement 10f6, HW frozen_hw_rc3_10; env = hx2_launch.sh's)
- rr4  : gen_rr4, plan 96ecf493790a (= rr3d + "+3V3 U750 feed r10" (agent 23) + "D403-A leg r10").  Gates as rr3; +3V3
         <= 1.820 % everywhere; pll_test FAIL: +3V3_RF 1.501 % (U104), +3V3_PLL 1.028 %.  Pruned to the keep-list.
- rr4b : agent 23's build/rc3/a23/r10/gen_rr4b, plan 288ce0dc30ed (= rr4 + "+3V3 U206 tie r10" + "FF_NTC_A_N leg r10b"
         in place of "FF_NTC_A_N leg r10").  Gates match rr4; +3V3 U750 1.819, U206.27 1.682, U414/C430 1.677; gates_planned
         dc +3V3_RF 1.502 % (U104), +3V3_PLL 1.836 % pre-widening.  THE BASE for hx2 / hx2p / hx3 (the coordinator 07:0x).
- rr4c : agent 23's (a23f_rr4c, gen a23/r10/gen_rr4c, plan 5652d62aa301 = rr4b + "+3V3_RF east link r10"); insurance.
- hx2  : gen_hx2 = gen_rr4b + "Net-(Q501-G) link r10" (after "Net-(Q501-G)") + "+3V3_RF east link r10" (after "+3V3_RF
         rails of record"); plan ad5187682617 (169 entries).  Launched 07:07 (hx2_launch.sh / hx2_when_cores.sh).
         laycheck --bans of the two entries on rr4b's board: 7 of 45 refused, all vs +5V router copper in the east box
         (rails stage, re-laid round them); 0 banned; the two entries 0.225 mm apart edge to edge (Q501-G's via moved to
         (64.85, 53.4)).
- hx2p (NOT BUILT): gen_hx2 + "+3V3_PLL west link r10" (net +3V3_PLL; put it after "+3V3_PLL rails of record"; rows
         pllink/pllink_rows_v6.json) + agent 23's "+3V3 U750 feed r10" rows replaced in place by pllink/u750feed_rows_v3.json
         (agent 23's entry; agent 23 agreed (07:1x): ends unchanged, 0.300 mm to v6, < 1 mV on U750).  Plan md5: when built.  Why: rr4's U750 feed (In2 0.4) wraps the
         +3V3_PLL In2 trunk's end (3.9, 62.3) on its W and S sides; the trunk lies over Q504-D's via-blocking B pour along
         its whole length (via scan: no legal via on the trunk, t 0-12 mm), so the router's only way out was a 0.2 mm NW
         detour (In2 2.6 mm + In3 3.1 mm round U750's GND vias): +3V3_PLL 0.760 (rr3d) -> 1.028 % (rr4).
         v6 PLL link: In2 (3.9,62.3)-(2.2,63.8) w0.6; via (2.2,63.8) (legal pocket south of the pour: 0.43 mm to Q504.3's
         box, 0.45 to the pour edge); F (2.2,63.8)-(2.1,63.9)-(2.1,66.3) w0.8 onto the F row of record's end.
         v3 feed: (0.9,59.6)-(1.35,59.85)-(1.4,60.3)-(1.4,64.6)-(4.85,64.6)-(6.35,63.1) then unchanged to (35.4,53.1);
         +3.6 mm of In2 0.4 on U750's +3V3 (margin: 1.82 % vs 2.7).
         Checks: feed vs PLL link 0.300 mm edge to edge (worst pair: feed (1.4,64.6)-(4.85,64.6) / PLL In2 line's end);
         laycheck --bans on rr4b's board less the old feed and the router's detour (scratch rr4b_nofeed.json, rebuild it):
         0 of 13 refused, 0 banned.  (v5 had the via at (2.0,64.0): 0.100 mm edge to edge, under 0.20 -- rejected.)
- hx3  (NOT BUILT, approved 07:0x): hx2p + RX1 via-pair move + "HEAT1_I link r10" (stage local, net HEAT1_I).

### RX1 via-pair move + HEAT1_I link (approved by the coordinator 07:0x, option (i) of my 06:57 walls report)
HEAT1_I's west piece (Q501.3, R505.1, B rows, stub via (60.2,68.2)) has no B/F/In2 exit under lay_slow's model (pads as
boxes, the run's bans).  Cheapest opening (walls/astar_rr4_F.txt, rr4's board, every wall priced): 24.2 mm on B, 0 vias,
(57.7,63.6) -> (57.7,61.1) -> (58.7,60.9) -> (59.35,60.25) -> (59.25,59.55) -> (59.6,59.25) -> (61.55,59.25) -> east across
P2C_CLK at y ~59.3-59.6 -> (69.7,58.55) -> (69.7,60.0) -> the east via (70.9,61.5); it displaces RX1's lane via pair (P
(58.0,60.4), N (58.6,59.8); centre (58.3,60.1); fast via needs 0.85 mm centre to path, has 0.5 / 0.4) and router GND /
+2V5_CML copper only.  RE-SEARCH IT on hx2's board: hx2's Q501-G link B row (62.0,60.0)-(64.2,60.0)-(64.6,60.4) and via
(64.6,60.4), and the RF link's F/via at (69.0,57.45-61.5) were not on rr4's board (the rr4 path passes 0.2 mm from the
Q501-G row at (62.5,59.8)).  Tools: walls/walls_astar_in2.py (env LAYS, BOX, POURCOST, HPL_COST, PADBOX=1 default, NOPOUR,
HARDNETS=G1_BP,G0_BP, DISPLACE, ROWS=1 writes OUT_rowsE.json), walls/rowcheck.py, tools/rc3/laycheck.py.
RX1 today (rc3_lanes.json lanes[2], corridor In2 box [40.3,47.0,59.6,61.0], F box [54.6,58.6,59.6,63.4]): In2 along
y 59.35/59.65 to x 57.7, via pair, F leg SE then S then W to U811.3/4; lane GND vias (57.2,60.5) and (59.2,59.3) (gnd
reach 0.85, out [0.8,0.85,0.75], min 0.7).  Move it ~0.5-0.6 mm away from (59,61) (NW).  Mind Q501's B drain pour north.
Conditions (the coordinator): (1) revision 10 only, in tools/rc3/r10_gen.py as an "r10" RX1 variant row of the copy's
rc3_lanes.json, NOT gen/rc3_lanes.json; a 9f build with the code present byte-identical.  (2) RX1 intra-pair skew within
+-0.5 ps of today's, the lane's length change reported, the pair's fast rules met (0.30 mm, clk_clear, halo, split_cost).
(3) the moved vias keep their GND return vias within 1 mm (cavity gate: no new mode there); stitch vias move with them if
needed.  (4) EM window: the pair (board (58.3,60.1)) lies in gnss1_r10's window (strip_iso lane 1, design frame
x 61.5-105, y 52-98.5 = board x 36.5-80, y 27-73.5), the same window as the +2V5_CML lobe: the P29 run owed for the
lobe covers it.  (5) the HEAT1_I link ends on anchors both ends (on the via centre (70.9,61.5); the west end on a row
centreline), kicad_rails shows HEAT1_I whole.  (6) laycheck refuses an entry with no "net" (DONE, 5ee607b9fd6a).
Trial tool: the lane server -- ls1_launch.sh (gen_hx2, DRONECHIRP_LANES_SERVER=build/rc3/a24s/lsrv; parks after
the early stage in ~3 min; drop a full lane table NAME.json with "_save": true into lsrv/, read NAME.log ("LANE ITEM"
lines) and NAME.kicad_pcb (for sim/pair_skew.py); touch lsrv/stop ends it).  Remove lsrv/stop before relaunching.
East end approach (the coordinator 06:5x): end on the via centre (C738.1 lesson); approach from the side away from INJ1_P
to meet 0.5 if possible (v4: (68.35,57.6)-(71.4,60.3)-(71.4,61.0)-(70.9,61.5): 0.607 mm outside the via disc), else a
listed exception with the figure.

### +3V3_RF east link r10 (in hx2, rr4c)
rr3d's east-box router link (lost on rr4 / rr4b: U104 0.878 % on rr3d's pll_test -> 1.501 % on rr4's), frozen as planned
rows: 28 rows, rflink/rflink_rows_v2.json; entry with "net": "+3V3_RF" in rflink/hx2_entries_full.json.  Path: F
(65.6,46.5)-(66,46.9); via; In3 x 66 y 46.9-51.1; via; F (66,51.1)-(65.5,51.4)-(65.5,53.95)-(68.95,57.4)-(69,57.45)-(69,61.5);
via; In2 (69,61.5)-(69,63.6)-(70.1,64.7)-(74.9,64.7)-(75.7,63.9)-(76.6,63.9)-(77.1,64.1); via; F to (78.6,69.0) (end of the
F track (78.6,69.0)-(77.1,70.5)); all 0.4 mm.  v2 moved the diagonal 0.05 mm off the +3V3 via (68.5,56.1).

### Rails of record
From nr4a (rail-stage router copper outside the corridor boxes, frozen as planned rows "X rails of record"): boxes NOT
frozen: TH201 x 0-28 y 57-78; west x 0-16 y 28-58; east x 52-80 y 37-70; J801 strip x 77.7-80 y 27-41.  gen_rr2 (plan
aa87f821af03): nr4a's RoR widened (+3V3 0.4/0.3), U505's links at main, ESC R444.1 at CLR 0.19 -- passes everything but
HEAT1_I (pll_test PLL 0.721, RF 0.864, +3V3 2.458 worst).  rr4b's RoR = gen_rr2's + the TH201 fold (rr3) + D403-A leg
+ U750 feed + U206 tie + FF_NTC_A_N leg r10b.  Moving a rail is a ruling.

### Exceptions list (accepted, with figures)
- C280's via back at 9f's (13.5,58.1): a listed laycheck --bans exception (0.00 mm2 of Q504-D fill; 124.37 mm2 with
  the tongue; drain_pour >= 120 mm2).
- INJ1_P at HEAT1_I's east via (70.9,61.5), IF the crossing is used: the via itself sits 0.195 mm edge from INJ1_P's
  B row (68.3,59.6)-(70.5,61.8); cross_v3's approach 0.472 (strict 0.5); v4's NE approach 0.607 outside the via disc
  (0.300 as drawn inside the disc).  Accepted as listed (INJ1 a filtered dither, HEAT1_I a ~10 Hz sense line).
- In2 rule's one exception: TH201's N leg on In2 (no F/B/In3 path; every displaced +3V3 load passes: rr4 U414 1.678,
  C430.1 1.678, U206.27 1.754 (rr4b 1.682), U750 1.820).
- +5V single B.Cu crossing (90+-15 deg, <= 2 mm within 1.0 of TX1), pad exception R508.2 / R509 / R510.1 (with R857's):
  earlier rulings, above.
- WATCH at the finish's DRC: S_RX_SEL via (23.5,67.8) at exactly 0.385 mm to the FF_NTC_A_P In3 row.

### EM owed
- P29 for the +2V5_CML lobe (provisional until then): strip_iso gnss1_r10 (lane 1) with --nb7 U301 --rl C301/C302/C307,
  on the line's board (hx3's when built).  The same window covers the RX1 via-pair move: one run for both.
- The hx2p PLL link and U750 feed reshape (board x 1.4-6.4, y 59.6-66.3) are supply copper inside gnss_r10's (lane 0)
  window (design x 25-68.5, y 52-98.5 = board x 0-43.5, y 27-73.5): lane 0's P29 on the same board if the coordinator wants it.
- emq3 singles NOT run (queue drained at the pause): r10f5sBNetR509Pad2, r10f5sBNetR510Pad2, r10f5sBNetC401Pad1,
  r10f5sBVIO (the queue's last four entries in build/rc3/a24s/emq_saved/emq3_jobs.json, with emq3.sh, emlaunch.sh and
  bdchk.py copied from scratch; they point at scratch paths: fix S= before reuse).  The four running at the pause: below.

### Phase 2 file list (PHASE2_FILES.txt, plus since)
Already listed there: gen/ hunks (routes.py incl. the +2V5_CML lobe bdd888c4556f; routing.py; rc3_split.py;
rc3_split_bias.json; rc3_split_close.json (accepted tables only); lanes.py; rc3_lanes.json; ...), tools/rc3/r10_gen.py,
tools/r10_bias/* and sim/em_region/strip_r10.py (to ECP5 byte-identical with the Phase 2 push).  Committed since:
tools/rc3/zone_pieces.py (395f455), tools/rc3/kicad_rails.py (f73f63a).  New since: tools/rc3/laycheck.py's "no net"
check (agent 23's file; md5 5ee607b9fd6a; the coordinator commits it with the pause commit).  Helpers under
build/rc3/a24s/ (not for the repo unless asked): dc_probe.py, dc_loads.sh, walls/*, pllink/*, rflink/*, nr4_chain.sh,
pll_test.sh, wait_ev.sh, hx2_launch.sh, ls1_launch.sh.  Coming with hx3: the RX1 "r10" variant step in r10_gen.py.
- 07:35 EM r10f5sBP2CCLKN ended (exit 0): C301.1 -> FL801.1 49.8 dB at L1, 49.6 outside (bar 71.3; stock f5 47.1): dropping P2C_CLK_N alone recovers ~2.7 dB, not the coupling path.
- 07:48 hx2 ENDED 07:46: early/local/main 150/118/4189 laid, 0 refused; rails in pieces: +3V3, HEAT1_I (+3V3 NEW;
  "+3V3 pwr FAILED" at the rails stage).  rr4c (rr4b + the RF link only) fails the same way -> the RF link is the cause,
  not Q501-G's link.  Mechanism: the RF link's In3 (66, 46.9-51.1) and In2 (69-77.1, 63.6-64.7) rows take the east-box
  path of rr4b's +5V feed to R758.1 (7.85,45.66) / R757.1 (11.75,46.01) (B, the lane-0 bias block): rr4b routed it 0.3 mm
  through x 38-79, y 40-131 (In3 76.6, F 29.8, B 19.3, In2 6.4 mm); on hx2 +5V goes 0.2 mm down the west edge instead (B
  (7.7,45.5)-(5.3,46.7)-(2.6,46.7)-(1.3,48.0), via (1.3,49.1), In3 x 0.8-2.4 y 49.1-58.7 ... to y 77.1) and takes the
  corridor rr4b's +3V3 used to reach U750's north vias (0.9,55.4)/(0.9,56.0) (rr4b: +3V3 In2 0.2 (4.9,45.6)-(3.4,47.1)-
  (2.2,47.1)-(1.3,48.0)-(1.3,54.2)).  rr3d (the RF link's source build) fed R757/R758 with a WIDE +5V route (0.8 mm In2
  18.6 + In3 13.4 + B 9.8 mm, x 0.8-57.3, y 39-77) that rr4's U750 feed / TH201 fold no longer allow.
  TUESDAY (before hx2p): plan +5V's feed to R757/R758 as rows (from rr4b's east path re-drawn round the RF link, or a
  west/middle route clear of the U750 feed v3 and the PLL link v6), laycheck it with the RF link, PLL link and feed
  together (and against each other: item 1), then hx2p = hx2 + PLL link v6 + feed v3 + the +5V feed.  Probe the
  scripts: walls_astar_in2.py can be pointed at +5V (copy; start/goal = R758.1's piece and +5V's trunk).
  hx2's chain (gates, kicad_rails, pll_test) runs to its end (the pause rule); results below.
- 07:50 EM r10f5sBP2CCLKP ended (exit 0): 50.0 dB at L1, 49.7 outside (bar 71.3): not the path (as P2C_CLK_N).
- 07:51 EM r10f5sBSALERTN ended (exit 0): 49.8 dB at L1, 49.6 outside (bar 71.3): not the path.
- 07:54 EM r10f5sBTXEN3V3 ended (exit 0): 50.3 dB at L1, 50.1 outside (bar 71.3): not the path.  All emq3 sims ended; no EM process of mine left.  f5 drop-net singles so far: only BISNSCML (70.5) comes near the bar; ISNSRF 49.9, NetR508Pad2 49.5, _F9PB3V3 49.5, P2CCLKN 49.8, P2CCLKP 50.0, SALERTN 49.8, TXEN3V3 50.3 (stock 47.1, SRC 77.4); not run: NetR509Pad2, NetR510Pad2, NetC401Pad1, VIO.
- 08:10 hx2's chain ENDED 08:08 (the last job of mine): 7 gates 2 FAIL -- gates_planned 6 of 9 (dc +3V3_PLL 2.027 %
  pre-widening; +3V3_RF 0.945 % PASS on the plan board; pdn 15/52; cavity 4 modes) and kicad_rails (+3V3 1 at board
  (6.5,46.3)/(1.35,54.85) = the west corridor, HEAT1_I 1); heater_tj, thermal, sealed (0 sealed, 0 of 14), zone_pieces (14)
  PASS; laycheck 1 of 4457 refused (the "+3V3 rails of record" In2 row (33.7,85.0)-(33.7,85.6) vs the +3V3_PLL pour, as on
  earlier boards), 61 on bans; INJ1 whole-path +33.1 ps (<= 45), INJ1 alone +40.5.  Net-(Q501-G) whole (one piece,
  Q501.1 - R504.2) with ep4's link.  pll_test: +3V3_RF 0.881 % PASS (the RF link: rr4 1.501 -> 0.881), +3V3_PLL 1.166 %
  FAIL (worse than rr4's 1.028: the re-routed +5V also squeezes the PLL's detour), +2V5_CML 0.123 %.  +3V3 U750 1.810 %.
  Verdict: Q501-G's link and the RF link both work as designed; hx2 is not a base (+3V3 in pieces, PLL).  Tuesday: the
  freeze-every-rail direction above.  Run pruned to the keep-list (rails.kicad_pcb + bans.npz kept).
- STOPPED AT THE PAUSE: no process of mine runs on bell; every PGID in build/rc3/a24s_pgids.txt has ended or was stopped.

## 15:20 (by `date`) Tue 12-15: fr1 (the full rail freeze), the GNSS rule, fr2 prep -- CURRENT
Resumed 14:00 (pause over).  Order of record (the coordinator 14:00 + later): laycheck intra-row check (DONE, installed
b1d1d7680f94); fr1 = rr4b's in-box rails frozen ("<net> box rails r10") + RF east link v3 (re-drawn round rr4b's +5V)
+ PLL link v6 + U750 feed v3 + Q501-G's via moved to (79.1,62.55) (APPROVED as built 14:5x); seeds 301-302 on fr1 when it
passes rr2's bar, with DRONECHIRP_HALO_GNSS=1 (identity passed); fr2 = fr1 + agent 23's rows + the GNSS-rule fixes, on
the FINAL placement agent 23 hands over (10f7b/10f7c; NOT the installed 10f7); seeds 303-304 on fr2; lane-0 EM box on a
seed-301 release board first (decides +3V3_PLL's F run beside G0_SP, the rails, TX_EN / SZG_SCL), lane-1 EM on fr2.
- fr1: build/rc3/a24s/gen_fr1 (cp of gen_rr4b, plan 05fb1f171c26, 176 entries), run a24s_fr1 PGID 1851698, launched 14:36,
  ended 14:59: 150/118/4339 laid, 0 refused, rails in pieces HEAT1_I only.  Chain (nr4_chain + dc_loads, PGID 1851887):
  7 gates 2 FAIL (gates_planned 6 of 9 = rr2's set: dc +3V3_PLL 1.317 % (rr2 1.298) pre-widening, pdn 14/52 (rr2 16),
  cavity 4 modes (rr2 3, hx2 4), checks/jlc/drc as rr2; kicad_rails HEAT1_I 1 only); heater_tj, thermal, sealed (0, 0 of
  14), zone_pieces (14, 0 FAIL) PASS; laycheck: only the S_RX_SEL WATCH; INJ1 whole-path +33.1 ps (<= 45).  dc_probe
  (PGID 1889013): +3V3 U750 1.838 %, U414 1.678, C430.1 1.678, U206.27 1.683 (all <= 2.7).  pll_test: pending at 15:20.
- HALO_GNSS: gen/routing.py a91cbff024be (tools/rc3/halo_gnss_patch.py 158bd4dd2ca6; r10_gen.py ea35f93228f1 installed).
  Identity (build/rc3/a24s/idcheck_gnss/id.log, runs a24s_idgA/idgB): rails.kicad_pcb byte-identical ed412fd3a879, bans
  arrays equal, hardware/ equal, logs equal up to the run name and a dt>15 s timing print: IDENTICAL.
  gen_fr1g = gen_fr1 + the patch (routing 958f82747925, plan 05fb1f171c26) for seeds 301-302; launcher
  build/rc3/a24s/r10_seeds_g.sh (a copy of agent 23's r10_seeds.sh: runs a24s_r10s<seed>, HALO_GNSS=1 passes the flag).
- THE GNSS RULE (the coordinator 15:0x, DECISIONS): (a) runs: another net's track within 1.0 mm edge of a GNSS RF track
  for > 1.0 mm on the same layer is out (router halo stays 1.0); (b) points: a via, track end or run <= 1.0 mm needs
  >= 0.5 mm edge from a GNSS track or GNSS via; (c) rails and the heater-string nodes (R510-Pad2, R521-Pad2) only if the
  lane's EM box meets its bar by >= 6 dB; (d) the EM boxes judge in both directions.  G1_VT accepted (U810's VT node, DC,
  C822 100 nF).  tools/rc3/gnss_clear.py implements (a)-(c) (--old for the first rule; --detail) -> Phase 2 commit with
  halo_gnss_patch.py.
- fr2 GNSS fixes: build/rc3/a24s/fr2/gnss_fix_v3.json (apply_fix.py PLAN FIX OUT [BOARD BOARD_OUT] [--with-add]):
  D403-A via (13.5,33.9); S_REF_MON via (12.8,33.9); VIO via pair (14.1,38.4)/(16.7,32.3); SZG_SCL B diagonal round
  G0_N1's via (x 33.7 to 35.4, then y 36.3); THERM_N lane-0 B row y 46.6; S_RX_SEL B diagonal (31.9,59.1)-(36.0,55.0);
  Net-(C401-Pad1) doglegs; TX_EN lane-1 B jog; the right-bridge trial (TX_EN F x 30.6, S_RX_SEL all-In3, S_GNSS_EN east)
  FAILS laycheck (+5V's In3 fat diagonal blocks S_GNSS_EN's east lane; ISNS_GNSS's F row walls the F x 30.6 lane from
  TX_EN's trunk) -> drop it from v3 before fr2.  OPEN: SZG_SCL's west via (14.1,35.5) 0.33 (no site at 0.5; A* finds no
  link out of the lane-0 block in strict modes); TX_EN lane 0 (F 1.1 mm at 0.48, via 0.33; every re-plan hits +3V3_PLL's
  0.8 B diagonal (32,32.9)-(29.2,35.6)).  Both tie to the +3V3_PLL question -> lane-0 EM on seed 301 first.
- pp7 (a24s_pp7, PGID 1870022): fr1 plan on 10f7, stopped after the pairs (laycheck base; now stale: placement changes).
- Files: build/rc3/a24s/fr1/* (cut, drafts, rows), build/rc3/a24s/fr2/* (fixes, checks), walls/net_astar.py (GNSSCLR,
  GNSSVCLR, GNSSVIA options), idcheck_gnss/*.
- 15:3x fr1 PASSES rr2's bar (chain ended 15:31 bar dc_loads; pll_test on the widened board: +3V3_PLL 0.745 %, +3V3_RF
  0.662 %, +2V5_CML 0.123 %).  Ledger rows added (fr1 plan, chain; idgA/B identity; pp7 stopped).  The coordinator
  15:3x: right bridge keeps fr1's layout, SZG_SCL's west via stays a router jump-off; both judged by lane 0's EM box on
  seed 301 with drop-net variants side by side (base, -TX_EN_3V3, -+3V3_PLL, -R521, -R510, -SZG_SCL); if +3V3_PLL must
  move (6 dB rule), re-plan it with TX_EN.  HEAT1_I -> fr3 (agent 23's part-move study).  Seeds 303-304 on fr2a if
  fr2a passes rr2's bar + near_audit + decoupling on 10f7d (build/rc3/a24s/seeds_fr2a_after.sh, run by hand).
- Placement: 10f7 -> 10f7c -> 10f7d (63c493743cb1, installed): fr2 = 10f7d.  pp7 (10f7) stopped and removed.
- Running (PGIDs in a24s_pgids.txt): a24s_r10s301 1925149, a24s_r10s302 1928929 (fr1 plan, gen_fr1g, HALO_GNSS=1, 10f6);
  a24s_pp7d 1925498 (gen_fr2a on 10f7d, pairs stop); a24s_fr2a 1926585 (gen_fr2a on 10f7d, rails stop) + its chain
  (fr2a_when_cores 1917002 -> nr5_chain.sh: plan_gates on 10f7d, zone_pieces, laycheck, INJ1, near_audit, decoupling,
  kicad_rails, dc_probe, pll_test FINISH_LINE=10f7d); emq_l0pre 1926986 (lane-0 EM PREVIEW r10fr1p, gnss_r10 on fr1's
  plan board, excite 11 1 2, via build/rc3/a24s/emlaunch.sh).
- fr2a: build/rc3/a24s/gen_fr2a (gen_fr1g + plan_fr2a 8568907795a7 from build/rc3/a24s/fr2/make_fr2.py: fr1 plan + agent
  23 S_TRIG lane-1 r10 (16 dropped) + f7_rows f4eeca50c5c5 (4 entries, ISNS_PLL/ISNS_RF drop_rows) + gnss_fix_v3 less
  the right-bridge trial).  r10_seeds_g.sh takes PT (placement name, default 10f6).
- Next: seed 301 done -> release finish (FINISH_LINE=10f6 RC3_NL=10 FIX_PLAN=build/rc3/runs/a24s_fr1/rails.kicad_pcb) ->
  lane-0 EM box + variants; fr2a chain -> verdict -> seeds 303-304; lane-1 EM box on fr2's release base (seed 303).
- 15:4x OWNER RULE (Prompt 103, via the coordinator): DroneChirp yields cores to the other projects; cores_ok.sh now
  allows a launch only while 6 cores stay free after it (cap 26 of 32) and 24 GB memory stays free.  Every job nice 19
  (the fr1 chain's parent shells reniced 19).  No side-by-side variants while bell is busy: em_l0_box.sh now runs its
  six lane-0 EM runs ONE AT A TIME (base, -TX_EN_3V3, -+3V3_PLL, -R521, -R510, -SZG_SCL).  Priority: seeds 301-302,
  fr2a, pp7d (all launched 15:32-15:34), then the EM preview (r10fr1p, single run).
- Waiters: seedpost_301 1930291 (release finish f_a24s_r10s301 + kicad_rails + em_l0_box.sh), seedpost_302 1930293
  (finish + kicad_rails).  Scripts: build/rc3/a24s/seedpost.sh RUN BASE PT [EMQ], em_l0_box.sh BOARD TAGP.
- +3V3_PLL off G0_SP, DRAFT (only if lane 0's EM box is short of 6 dB; a rail move needs a ruling): B 0.8 from the
  bridge diag's end (30.0,34.8) west along y 35.0 to x 18.2 (B free there: GND fence vias y 33.8 at 1.2, SZG_SCL B y 36.2
  at 1.2, TX_EN via (29.5,34.1) 0.275 edge), via (18.2,35.7) (0.5 to SZG_SCL's row, 0.53 to G0_SP), F x 18.2 south as
  now; drops F (29.2,35.6)-(17.1,35.6) and via (29.2,35.6).  Same length and via count as now (pll drop ~unchanged).
  B sits under In4/In1 ground, so G0_SP (F) sees only the via.  TX_EN's crossing still needs the bridge diag moved.

## 16:5x fr2b rail re-plan on pp7d (the coordinator 16:3x), pp8
- Rail fix: build/rc3/a24s/fr2/rails_fix_f7d.json (ab640f71ef47) -> plan_fr2b_rails.json (9e5600c6a9a7, 186 entries) via make_fr2.py.
  pp7d has NO via spot for +3V3 in 44.5-48.5 x 9.5-14 and none for +5V by its In3 trunk (but x 35.25) or by C407 (but
  C407.1's pad edge): the gen-laid GND fan-outs of the moved caps (C412.2 tie + via (44.2,13.4); C904.2 tie + via
  (46.6,13.2)) wall them.  So: +5V C407 hop and +3V3 C412 hop are EARLY rows (stepped off C412's pads); C412.2/C904.2 share
  one planned EARLY GND via (45.8,13.3) (the one spot left); +3V3_RF In3 by C415 jogs 0.35 W (main); ISNS_CML gets fr1's
  route_power via (60.2,15.4) + F 0.6 tie from U406.10 (main; half in C482.1's pad, filled+capped, via_in_pad info).
  laycheck: main rows 0 refused on pp7d (via on a no-via cell: router mask only); early rows 0 refused on pp7d less the
  displaced GND ties (scratch fr2/pp7d_early.json); gnss_clear: no new row flagged.
- Tools (scratch fr2/): vspots.py (free via spots per net, laycheck model), cut.py, pieces.py (net pieces).
- pp8 = a24s_pp8 (PGID 2004854, launched 16:48): gen_pp8 (= gen_fr2a + that plan), 10f7d, HALO_GNSS=1, STOP_AFTER_PAIRS.
- Coordinator 16:5x: fix APPROVED.  HOLD fr2b's plan test until agent 23's moved-cap path report (each 10f7d moved cap
  <= 4 mm planned copper path and no longer than its 10f6 path, else back to its 10f6 spot -> 10f7e through a pp run;
  C415 at 14.3 mm on pp7d may revert, making the C415 jog moot).  Meanwhile: pp8 laycheck, fold agent 23's rows.
- 17:0x coordinator: 10f7d FINAL (all seven moved caps <= 4 mm path and beat 10f6); C415 stays, +3V3_RF jog stands; fr2b
  goes once pp8's laycheck and agent 23's block rows are folded.
- 17:14 pp8 ENDED (pairs stop): early 159/0, local 117/1 (agent 23's old F9P_PPS_IN), main 4395/25 (all fr2a rows fr2b
  drops/replaces); ISNS_CML whole ("ahead of the sense lines" = route_power runs AFTER the main rows).  Extract:
  fr2/pp8_pairs.json.  Ledger row pending with fr2b.
- Folded: agent 23's a23_u405_fix.json (from lc_u405_e.json 8dfdaeb89a34: 3 LOCAL entries by U405; removes "ISNS_RF C415
  r10 10f7" and "NR/SS U406 r10 10f7c" whole; make_fr2.py now takes "remove") and a23_block_fix.json (6d4b0d8037a3).
  plan_fr2b.json laycheck on pp8 (fr2/laycheck_pp8.txt): 26 refused = S_RX_SEL WATCH + 25 agent 23 local rows vs copper
  laid after the local stage (re-laid); gnss_clear: the 4 known (G1_INJP, G1_VT, SZG_SCL, TX_EN_3V3).
- 17:1x found: agent 23's local SNS_CML via (60.0,14.7) walls C418.1's ISNS_CML tie (route_power's x 60.3 F tie; with the
  +3V3 via (60.9,14.7) only a 0.15 line fits, 0.0001 margin).  Proposed: their via -> (59.75,14.75) (C482.2's re-laid GND
  fan-out spot); my main-stage C418 tie F 0.25 (60.36,14.0)-(60.36,15.24)-(60.2,15.4) in "ISNS_CML link" (rails_fix
  facf774dd387).  Trial (scratch fr2/plan_fr2b_try.json) on pp8: my tie 0 refused, theirs only vs re-laid GND, 0 crossed.
  Waiting on agent 23 (else fold the move as my patch); then gen_fr2b + fr2b_go.sh (staged).
- 17:19 fr2b LAUNCHED (PGID 2023634; chain 2022688): gen_fr2b, plan bcfe2539e7aa (= fr2a + rails_fix_f7d facf774dd387 + a23_u405_fix e2a1c5d1e43b + a23_block_fix 53d317710311), 10f7d, HALO_GNSS=1, rails stop + bandump.  Watch: refused rows by stage, 'ISNS_CML ahead of the sense lines', rails in pieces.
- 17:28 fr2b (plan bcfe2539e7aa) STOPPED by me at the main stage: agent 23 v4 a23_block_fix (c71186b28597) drops VIO's local via (48.9,20.7) + its dangling In2 run (VIO one island without it) because the via left route_power no 0.4 ISNS_RF U405->R413 route.  Relaunched 17:29: fr2b PGID 2030796, chain 2029802, plan cfe074d5b92a (pp8 laycheck: 25 = WATCH + 24 agent 23 local rows vs re-laid copper).  Watch ISNS_RF whole + width, ISNS_CML's U410.2 leg (agent 23 has a 0.2 route as rows if it fails).
- 17:3x netlist audit (coordinator): checks.py/rules_check read the run's own netlist (fill_planned copies it); heater_tj/thermal (sim/thermal via gen/board_info.NETLIST) read MAIN hardware/ (RC2.1, 824 parts); jitter (sim/power_paths) main refs + 9m values.  Fix as .new (not installed): gen/board_info.py.new, sim/power_paths.py.new (DRONECHIRP_NETLIST), tools/rc3/plan_gates.sh.new (export it = planned board's checks/netlist.net + info row), tools/rc3/gates.sh.new (export NL).  Offered: re-run thermal/heater_tj on fr1 for the record.
- 17:34 netlist fix test: plan_gates (fixed tree, scratch nltree) on fr1 as alias a24s_fr1nl, PGID 2035532.  (Slip: one wait loop used pgrep -x -f to find the PID -- lookup only, nothing killed; not repeated.)
- 17:44 netlist fix test DONE (build/rc3/a24s/post/netlist_fix_test.txt): all gate verdicts identical on fr1; thermal reported-only NTC/Lc numbers moved (Lc 0.0195 -> 0.0263 dB, ungated); heater_tj, jitter identical; checks' extra decoupling FAIL is checks.py 17:04's copper-path gate (same without the override).  Alias files removed.  Reported; asked the coordinator to install the four .new.
- 17:4x coordinator installed + committed the netlist fix (4bd46f5): board_info beaa903a6094, power_paths 0c1e8c717da1, plan_gates c6959eed0392, gates.sh 355ffad989fa.
- 17:59 fr2b rails stop: early/local/main 159/159/4404, 2 refused (agent 23's F9PB_PPS_IN B rows vs C482.2's re-laid GND fan-out via (58.0,15.4)); rails in pieces HEAT1_I only; ISNS_* whole.  Proposed to agent 23: local GND tie C482.2 -> existing via (58.3,16.1).  Chain (2029802) running plan_gates (new netlist fix).
- 18:00 fr2c LAUNCHED (PGID 2053430, chain 2052492): plan f942a976c877 = fr2b + agent 23 c482gnd_fix.json (29278c0ff58b: LOCAL GND B 0.25 (58.9,15.95)-(58.3,16.1)); pp8 laycheck same as fr2b's (25 = WATCH + 24 re-laid), the tie 0 refused on pp8 and fr2b_rails.  Coordinator 18:0x: seeds 303-304 on fr2c (not fr2b); if fr2c lays 0 refused and its chain matches fr2b's on the rest, launch seeds without waiting for fr2c's full chain (seeds_fr2c_after.sh, PLAN_MD5=f942a976c877).
- 18:25 fr2b chain DONE: passes the bar except the 2 refused F9PB_PPS_IN rows (fr2c running).  decoupling PASS (0/40 gated > 4 mm), near 116/0, dc_probe 1.829 %, pll 0.729/0.656/0.123 %, thermal/heater_tj PASS on rev-10 netlist, cavity flags = fr1's, kicad_rails HEAT1_I only.  sed pgids: fr2b ENDED.
