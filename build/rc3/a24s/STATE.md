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
- 18:33 fr2c FAILED to fix: same 2 F9PB_PPS_IN refused.  Cause: routes.py EP fill vias (line ~2568) treat early/local rows as obstacles unless the entry is NAMED 'GND' (agent 23's entry is net GND but named 'GND C482.2 ...'), so U406's paddle via moved from (58.30,16.10) to (58.65,16.55), the tie dangled, fan-out laid (58.0,15.4).  fr2d LAUNCHED 18:32 (PGID 2074156, chain 2073183): plan 15e47e7de9a3 = tie + its own GND via (58.3,16.1) in the row (c482gnd_fix_v2.json; same mechanism as the C412.2/C904.2 early tie, which kept those pads from fan-out vias).  pp8 laycheck = fr2c's (25 = WATCH + 24 re-laid).  fr2c's chain stopped (kill -- -2052492).  Seeds now wait on fr2d: seeds_fr2d_after.sh PLAN_MD5=15e47e7de9a3.
- 18:3x agent 23: C381/C380 ties for fr3 v2 = a23/r10/c381tie/c38x_ties_fix_v2.json (af46f3aebb53, local; carries R301.1's whole fan-out incl. its via (65.7,59.6)); 0/7 refused on pp8 and fr2b_rails; laycheck on fr2d when handed over.  HEAT1_I: no jumper site; short route (17 mm, 1 via) needs +5V_HEAT's trunk loop (B x 63.5 / In3) re-routed (my rail) -- details with the coordinator.
- 18:4x coordinator: seeds 303-304 on fr2d ON HOLD (301/302 ended 21/20 nets in pieces with near-identical lists: systematic; agent 23 diagnosing).  Seedpost finishes on 301/302 continue.  fr2d plan test and fr3 go ahead.  Ledger rows for 301/302 added.
- 18:59 fr2d: 1 refused (F9PB_PPS_IN (58.6,18.7)-(57.8,17.9) vs EP via (58.30,17.90): my via row moved U406's EP set).  Chain stopped.  fr3 LAUNCHED 18:59 (PGID 2096309, chain 2095370), plan 336d114af82f = fr2b + c482gnd_fix_v3 (tie as a row of the 'GND' entry, local, no via: EP code skips the GND-named entry, so U406's EP set = fr2b's incl. (58.30,16.10), tie ends on it) + heat1i_in2hop_fix 92ba6fce179e + c38x_ties_fix_v2 af46f3aebb53.  pp8 laycheck = fr2b's 25; new rows 0 refused on fr2b/fr2d rails.  Seeds on hold for fr4 (coordinator 18:5x).  NEW WORK: (1) B1 U508 west pocket In2 escapes laid before the box rails, then box rails re-drawn; (2) THERM_N U505 tiny stub dropped on s301 -- why, and count rows < 0.2 mm missing.
- 19:46 fr3 chain DONE: full bar PASS (kicad_rails 0 rail nets in pieces, HEAT1_I whole; zone_pieces 0 FAIL; decoupling PASS; pll +2V5_CML 0.123 / +3V3_PLL 0.731 / +3V3_RF 0.660 %; dc_probe +3V3 U750 1.829 %; cavity = fr2b's 4 modes; gates_planned = fr2b's 6 FAIL).  Ledger row added.
- B1 v3 (fr4/b1_fix.json 42fd9145dce9; v1/v2 superseded, kept as b1_fix_v1_superseded / b1_fix_v2_superseded): SCL In2+B north; SDA F/In2/B north; THERM_N U508 In2 -> U505 piece east lead + south link (one piece); +5V west branch of the box rails dropped whole, R757/R758 re-fed 0.2 mm from the +5V rail of record (1.6,77.5) on the west edge (B, In3 down the strip, F+In2 hops over agent 23's D402-K In3 column), 4 vias 40 mm.  No east feed exists without crossing Net-(Q504-D)'s B pour.  VIO: no path -> agent 23 (band design).  Coordinator APPROVED v3 incl. the branch drop.
- fr4c = fr3 + agent 23 parts 1/2/3/4a + b1 v3 + fastnb_fix + therm_fix (plan 865661760abe): laycheck 0 refusals of mine (3 = part 4a SCL vs gen's C858.2 fan-out via on pp8; the plan test shows whether gen skips it); gnss_clear 4 OUT all pre-existing (identical on plan_fr3); fastbar 236 under 0.30, no B1/fastnb/therm row; 5 runs >= 1 mm all < 2 mm.
- 20:04 fr4 plan test LAUNCHED (PGID 2139271, chain 2138334; gen_fr4 = gen_fr3 + plan_fr4c, 10f7d): nr5_chain then fast_neighbours on the planned board (post/fr4.fast_nb.txt).  No seeds on fr4 (coordinator): they wait for fr5.
- +3V3_RF dc on s301/s302 finishes 1.466/1.462 % (planned 0.66 %): CAUSE gen routing.py Router.prune (end of route) removes a loose-ended track WHOLE when the net keeps its piece count; +3V3_RF's rail of record F (65.6,36.8)-(65.6,46.5) ran 2.3 mm past the east link's T at (65.6,44.2), so the row went, then its via, then the east link in cascade; 15_clean took the remnants.  Not pours (the 21 missing vias are B-only, outside the In2 pour).  s301 finished board: 20 vias / 54 rows missing on 6 nets (post/rail_cover).
  FIX (coordinator approved): fr4/rail_tails_fix.json c797ea86b7ab (three tails trimmed: +3V3_RF, +5V_HEAT, +3V3_PLL) + drop the remaining dead stubs / one-layer rail vias in fr5 (rail_ends must exit 0 on fr5's planned board); gen patch gen_patches/rail_trim.patch 8c9894121cd7 behind DRONECHIRP_RAIL_TRIM=1 (default off; prune/sweep cut a rail track's dead tail back to its junction); flag-off identity test a24s_rt0 (PGID 2145780, 20:14) vs a24s_fr4's rails.kicad_pcb; then send for gen/routing.py.  Standing checks staged: tools/rc3/rail_ends.py.new (39a6b1b78b1e), rail_cover.py.new (372de6f270aa); rail_cover added to seedpost.sh, rail_ends to nr5_chain.sh.
- 20:14 pp9 LAUNCHED (PGID 2144415): gen_pp9 = gen_fr4 + plan_pp9 997f8c3de5f7 (plan_fr4c + agent 23 led_10f8_fix 23f7ca176c29) on placement 10f8 (05e7a547157a), HALO_GNSS=1, pairs stop (placement rule run; agent 23 re-checks LED links + band design on it).
- Next: pp9 -> identity test -> fr5 (10f8 + band design + rail fixes + B1's +5V feed re-routed straight down In3 now that D402-K's west column is gone).  Option 4 EM (opt4_geometry.json 7569757feb7c: GND vias (36.40,61.00) LOOP0/G0_Q, (39.20,64.60) CLK_Q2P/G0_MQB) only when bell is idle; 1b dropped.
- 20:2x rail_dead.py (post/, ee2cbc594527): cut snapped to the junction (the meeting item's anchor projected on the row); a stub whose far copper meets only what its near end meets is DROPPED, not trimmed.  rail_ends (0a38b199b824, tools/rc3/rail_ends.py.new refreshed): skips ONE identical copy of the row (a duplicate is other copper, as in prune).  On fr3: rail_ends 5 loose / 12 one-layer vias; rail_dead covers exactly those (3 trims at the junctions +3V3_PLL 18.2 / +3V3_RF 44.2 / +5V_HEAT 63.6, +3V3 In2 stub + its via + F hop dropped, 12 vias, the dead +5V west rail of record chain 1.6,77.5 -> 17.1,111.5 dropped -- on fr4c B1 v3's +5V feed lands on its 77.5 end, so it is live there).  To be run on fr5's planned board.
- 20:2x coordinator: option 4's +2 is no longer slack (band margin +2/+6): run option 4's EM after pp9 and the identity test, before fr5; if it passes, take the two gen GND vias out by planned items laid before the pairs (no gen change), else a flagged gen omit + identity test.  THERM_N rows: OWNERSHIP AGREED with agent 23 (20:2x): agent 23 owns "THERM_N U505 piece south link r10 fr4", the U505 piece's east-west run and every other THERM_N band row, therm_fix's column rows + its part-2 jog (0.30 from INJ0_N's via (11.4,63.9)); I own "THERM_N U508 escape r10 fr4" (ends (15.6,45.8); agent 23 sends a new junction first if the east lead's start moves), the SNS_SCL / SNS_SDA U508 escapes and the +5V pull-up feed.  Agent 23's scan: supply 17/21 either way.
- Option 4 EM staged: opt4_em.py (site A window plan (34.0,58.3)-(44.0,65.6), aggressor LOOP0_P U711.19, ports U710.10/11, U711.14/15/18; site B (36.4,60.6)-(43.6,70.2), aggressor CLK_Q2P U103.10, ports U711.14/15; C730/C731 shorts; dxy 0.1, ~0.9 M cells), variants base / novia (the board file with that GND via cut out), opt4_em.sh (4 runs x 2 threads after cores_ok 8), opt4_cmp.py (worst |S| per 0.5-2 / 2-6 / 6-10 GHz; PASS if no other net's port worsens > 1.0 dB).  Setup dry-runs on fr3's planned board OK (all port ends on copper).
- 20:33 fr4 rails stop: 4733 laid, 3 refused = part 4a's SNS_SCL U505 In3 rows vs gen's C858.2 fan-out via (66.70,46.14): gen does NOT skip it (part 4a's GND via/tie are in the local "GND" entry; R.fanout("GND") runs at the end of the pairs stage, before local).  Fix: agent 23's esc_fr4_part4a_stage_fix.json (977a2796c11d) moves the two rows to a new early entry "GND C858.2 tie r10 fr5" (like my "GND C412.2 C904.2 tie r10 10f7d"); goes into fr5's composition; confirm on fr5's planned board (no via at (66.70,46.14), SCL 0 refused).  rails in pieces: none.
- 20:44 rt0 identity test PASS (rails.kicad_pcb byte-identical to fr4's, 78c49f1f8cc7); coordinator applied the patch to gen/routing.py (122ec785a993) and accepted the test; rail_ends/rail_cover installed (714ae23); seedpost runs tools/rc3/rail_cover.py after the finish, nr5_chain runs tools/rc3/rail_ends.py on the planned board (both already wired by path).  NOTE the release line's gen copies (gen_fr3/4) descend from an older gen than gen/ HEAD (no west-bulge grid etc.), so gen_fr5 = gen_rt0 (gen_fr4 + the same patch hunks), not gen/routing.py.
- 20:43 pp9 (10f8 pairs) ENDED: 6 refused = 3 C858.2 (stage fix) + 3 LED-move: agent 23 folded them into led_10f8_b_fix.json (22b514c91021: early "GND D403.1 tie r10 10f8" via (27.1,110.85); SZG_SDA via -> (32.1,112.2)).  Agent 23's FF_NTC_A re-plan clears S_RX_SEL's boundary; I move my +3V3 pocket via (24.4,70.8) -> (24.45,70.8) (fr5/p3v3_pocket_fix.json).
- 20:5x fr4 chain: kicad_rails FAIL +3V3 1 piece apart: my fastnb_fix's +3V3 box rails In3 jog ends (62.8,53.5) w0.15 on via (62.7,53.7)'s ring, 0.024 mm short of its drill; KiCad's remove_unused_layers flashes an inner ring only if a track reaches the drill (fr3's w0.2 reached it by 1 um).  Fix fr5/p3v3_box_fix.json (jog carried to the via centre).  rail_ends now has a RING check (post copy + tools/rc3/rail_ends.py.new f2d7afaea218): finds exactly that on fr4, 0 on fr3.  All nets on fr4's planned board: 69 ring-only plan row ends on 33 nets (102 board ends on 56 nets); s301's finished board 0 (the router/finish ends them at the via centre), so a rails-stop-board issue for kicad_rails, signals harmless.
- fr5 pieces staged (fr5/): compose.sh (base plan_pp9, pp9 board), rail_dead_fr5.json 7fdb3358c66d (rail_dead on fr4 less the three approved trims), p3v3_pocket_fix 4d996ff3869f, p3v3_box_fix ccadaacad2f3, b1_5v_fix dfe3860e4a83 (In3 (3.6,69.25)-(3.2,69.9)-(1.3,74.3) to the kept via/B; F/In2 hops and 2 vias dropped).  Trial fr5t (no band design yet, plan 0eb114ecf387): laycheck 0/16 new rows refused, 0 on bans; gnss_clear = fr4c's 4; fastbar max run 1.80 (pre-existing +2V5_CML/REFCLK_P).  r10_seeds_h.sh staged (RAIL_TRIM=1 -> DRONECHIRP_RAIL_TRIM=1, checked in GEN's routing.py).
- Option 4: both "gaps" are GND pin fan-outs (site A = U711.11 F fan to (36.4,61.0); site B = C739.2 B fan to (39.2,64.6)), so "removal" = relocation by early GND ties (candidates: U711.11 F tie to the existing via (37.12,59.83); C739.2 via-in-pad); asked agent 23 for the band's corridor through each gap.  EM o4a running (PGID 2160483).
- 20:53 option 4 DROPPED (coordinator): o4a EM stopped (PGID 2160483 killed, recorded), novia board copies deleted; fr5 keeps gen's U711.11 / C739.2 fan-outs.  fr5_launch.sh / fr5_go.sh staged (gen_fr5, 10f8, DRONECHIRP_RAIL_TRIM=1).
- 20:5x coordinator: fr5 on gen_rt0 accepted (r10_seeds_h guard right); rail_ends with RING installed (f2d7afaea218, e42373d).  Phase-2 condition: when fr5 has a passing seed, send the gen_rt0 vs gen/ difference list split (a) rev-10 changes gen/ lacks, (b) zt/9f-line changes gen_rt0 lacks, (c) other -- for merge planning.
- 21:02 fr4 chain DONE: kicad_rails FAIL +3V3 1 (jog; fixed in fr5), sealed FAIL R512.1 (agent 23's U501D--/D402-K escape rows; asked them to check on 10f8), zone_pieces 0 FAIL, decoupling PASS, pll 0.123/0.756/0.661 %, dc 1.833 %, thermal/heater PASS, gates_planned 6 FAIL = fr3, fast_nb 0 > 4 mm.  Ledger row added.  Waiting on agent 23's band design for fr5.
- 21:1x agent 23 r512_10f8_fix.json (75d21c877bea): R512.1 escape on 10f8 (U501D-- escape re-run on In2 + new Net-(R512-Pad1) esc via (32.6,112.6) / In3 / F / B to U503.4's fan-out via); its In3 crosses U501D--'s In2 once (~8 fF, accepted: ~26 fC per PWM edge into a feedback-held node, 10 Hz loop).  Trial fr5t2 (plan 2f3903c6fecc) = plan_pp9 + led_b + r512 + part4a stage + rail_tails + rail_dead + pocket + box jog + 5V feed: laycheck 0/37 new rows, 0 bans; gnss_clear 4 known; fastbar max 1.80.  rail_ends RING refined (a row reaching the drill itself flashes the via; tools/rc3/rail_ends.py.new 1429ef57dd28; fr3 0 / fr4 1 RING as before).
- 22:3x waiting on agent 23's band design (bd4 runner on fr5t2's model at S_ALERT_N, ~5 steps left); background wait bd5ik6fnb on build/rc3/a23/r10/band/*fix*.json.  Nothing of mine running on bell.  On arrival: compose fr5 = fr5t2's list + the band fix (fr5/compose.sh), pre-launch checks, gen_fr5 = gen_rt0 + plan, fr5_go.sh (plan test); seeds via r10_seeds_h.sh RAIL_TRIM=1 PT=10f8 only after the full bar passes.
- 23:3x coordinator: set Y7 (west corridor 9-10 slots, no gen change).  Mine: Y1 jog +3V3_RF box rails out of the north mouth (x 11.5-17.5, y 29-34; pll +3V3_RF <= 1 %, rail_ends 0); 2b jogs (+3V3_PLL rails of record & Net-(R546-Pad2) box rails at (17.4,42.0-42.8); my THERM_N U508 escape at (13.2-13.7,45.6), re-planned; Net-(R544-Pad2) rails of record at (15.0,49.4-50.4); dc on R544/R546, pll on +3V3_PLL); asked agent 23 for the geometry.  Answered: (3) gen/stitch.corridors runs only post-route (refill_only) and avoids all copper; pp9's corridor GND vias are edge stitching (after lanes, reads later planned rows) and pairs-stage fence/return/paddle/fan-out vias (after local) -> bus rows at stage local move them, no gen change.  (4) the VIO In3 stubs are 'VIO' plan rows the band fixes drop; they stayed on agent 23's model board only because apply_fix matched by rounding (16.675): fr2/apply_fix.py now matches within 0.006 mm (bd6: 183/183, was 181).  (5) 2a held.
- 23:4x coordinator: bus at stage local agreed; on fr5's planned board report every pad GND fan-out via moved > 0.3 mm vs pp9 and passive GND pins left for the router (decoupling gate must pass): post/fanout_moves.py (tested: pp9 vs pp9 0; pp8 vs fr4 finds C482.2/C858.2 moves and R417.2), added to fr5_go.sh.
- 23:44 R417 (coordinator): U406's FB_PG 1 k low side (10k/1k: current limit, PG; not Vout); its fan-out went to agent 23's 'GND R417.2 tie r10 10f7d' (local F (54.91,18)-(53.76,18) to U405.6 -> U405.EP vias; old spot taken by NR/SS U405's via (54.35,17.15) and ISNS_RF's B row x 55.0); joined on fr3/fr4 fin_pllt; s301/s302 (older plan) by gen's via (54.5,17.3).  No change.  fanout_moves.py now walks ties through other GND pads (TIED, not counted), true point-in-polygon, PLACED for moved parts (d8e9242fec2c): pp8->fr4 C482.2/C858.2 MOVED, R417.2 TIED; pp9->fr4 0 (D403 PLACED).
- Y7 12 vias tagged: edge stitching 3 (12.1,32.3)(19.8,33.8)(23.4,33.8) move; rc3_split.TX0_GND 4 (19.75,43.2)(19.7,44.05)(20.5,43.65)(20.85,45.2) laid in revb_copper's first step: need a flagged rc3_split change; UB_FENCE[0] 3 (x~10.2 y 47.6-49.2) hold; G0_O1 fence() 2 (21.45,45.75)(21.45,49.45) would be skipped, not moved: hold or replace.  Told main + agent 23; their +3V3_RF In2 lane x 11.6-12.4 y 29-36 OK.  Waiting for esc/y7bus_fix.json.
- 23:54 agent 23 bus v1 esc/y7bus_fix.json (5715331bf01f; z0: 8 slots, no gen change, 2b not needed, my THERM_N escape unchanged; carries Y1's +3V3_RF jog).  Trial y7t = fr5t2 + bd6 (be70184fe4b4) + y7bus v1: plan 1792709ebe1c; laycheck 2/458 refused = bus rows over the edge-stitch vias (19.8,33.8)/(12.1,32.3) that edge stitching moves (reads local rows); 2 BANNED = Y1 In2 rows on the +3V3 pour ban (old class); gnss_clear 3 known OUT (SZG_SCL cleared); fastbar max 1.80.  Y1 plan geometry: no loose ends, vias 2 layers, no RING.  Waiting for v2 (pin links); then fr5 = y7t's list with v2.  s301/s302 ledger rows already there (lines 90-91).
- 23:55 coordinator: y7t accepted; confirm on fr5's plan-test log both edge-stitch vias relocated, no stitching gap > 4 mm; the 2 In2 rows on the +3V3 pour ban OK if zone_pieces 0 FAIL.  No TX0_GND flag now (fallback only if agent 23's pin links (zb) fail on a net; approved in advance on the given terms); 2a behind it.  On v2: compose fr5, pre-launch set (rail_ends = 0 incl.), plan test, then seeds with RAIL_TRIM=1, rail_cover + fanout_moves in their chain.  Model rail_ends (added rows laid, scratch re/addrows.py): y7t = fr5t2 exactly (9 loose / 4 VIA1 / 0 RING, all In2/B pour ends on a fill-less model): the bus and Y1 add none.
- 23:56 agent 23: fr5 band design = cmp/bd6_bandfix.json then esc/y7bus_fix.json v2 (= SNS_SCL band r10 10f8 (b6 stage) + 8 bus entries + 8 pin links '<net> band r10 10f8' + the +3V3_RF jog + S_RX_SEL east link if it closes; all local but SNS_SCL).  SNS_SCL band starts at my U508 escape's end B (10.5,39.1): OK.  VIO stays a 0.15 signal (6.6 mV at 8 mA).  seedpost.sh: + fanout_moves (FANOUT_REF default pp9_pairs) on the finished seed's pi extract.
- 00:33 Rs sweep done (si/rs.txt; E96 43.2/45.3/47.5 + xfast 14 ohm/0.15 ns; cliff 47.5/48.7/49.9 in si/rs_cliff.txt): pick 47.5 ohm (C273344 Yageo RC0402FR-0747R5L): fast 3.465 V min -0.23 (0.17 margin), xfast -0.37, slow 0 non-mono (48.7 has 1, 49.9 6), slow 3.465 166 mm shelf +20 mV over VIL.  R154 spot (22.7,88.95,90,B) sent to agent 23 (re-planned U105 end, laycheck 0/2).  rc3_place.py.new (rc11/: R481 host C298; R154 row) + near_audit 10f9 R481 PASS (2.66 mm); dc SENSE=R481:2 at 10f9 spot: U201 +0.87, U301 -3.73, ADCLK -1.06, VT -10.60 (C298.1 +0.16 mV).  rail_ends: fr5/planmodel.py (fr4 rails-stop board + plan diff) -> fr5t2 0/0/0, y7t 0/0/0 (identity = fr4 5/12/1); compose.sh runs it (rail_ends_TAG.txt); every fr4 item mapped to rail_tails/rail_dead_fr5/p3v3_box.  Sent main.  Running: si rga_par x3 (2239051/53/55), xtalk (2231011).
- 00:53 R_GA: ngspice ladder too slow (>25 min/case; 6 rga_par + xtalk stopped/timed out); si/xt_freq.py (periodic steady state per harmonic, exact 2-port/4-port lines; validated vs ngspice: single line equal, coupled harmonic ladder = 4-port within 3 %, ngspice ladder ~5 % high late) -> si/rga_bar.txt: Rs 47.5 0.16 gap 41.3 mm +-324 (14 ohm)/+-291 (18 ohm) mV at U407.11, S/H <= +-14.3 mV; zd 0.25 gap 24.1 mm +-139; bar (a) passes every strap level; open (3.3 V) case 3.62 V ok (PA0 FT_a: no VDD clamp, 4.0 V abs max in ADC use); bar (b) passes.  NO cap.  SZG_SCL on zd +-68 mV (si/szg_bar.txt).
- rc3_11 FROZEN (rebuild_rc3_11.sh; README_rc3_11.txt): only R154 47.5 (C273344) + REF_MON_SRC; ERC 0; identity rc3_10 byte-same sheets.  gen/sch_signal.py (RC3>=11, R154 standing) + gen/parts.py RC3_RES["47.5"] -- HOLD for Phase 2 commit (coordinator).  INTERFACES row 23 updated.  parity FAIL 15 all pre-existing.
- placement 10f9 tools/rc3/placement_rc3_10f9.json 371e4a9b178d (moves_10f9.json; R154 added by hand to a scratch 10f8 then place_moves --hw rc3_11, 0 hole fails).  gen_rt0/rc3_place.py edited (R481 host C298, R154 row).  exact_route on zd 176.7 mm: 47.5 monotonic all corners, min -0.28 (14 ohm); slow 3.465 shelf -0.04 (si/exact_zd.txt).
- pp10 LAUNCHED 00:5x PGID 2250579 (pp10_launch.sh: gen_pp9 on rc3_11/10f9, pairs stop).  Then: pp_check-style extract -> fr2/pp10_pairs.json, near_audit (rc11/near_new.py: the .new table), laycheck.
- fr5 scripts on rc3_11/10f9: fr5_launch.sh (NL/PT), fr5_go.sh (PT=10f9 NL=11, nr5_chain 10f9, fanout vs pp10_pairs, fast_nb --also-fast S_REF_MON,REF_MON_SRC --except S_REF_MON:R_GA,S_REF_MON:VIO), r10_seeds_h.sh + seedpost.sh take NL.  tools/rc3/fast_neighbours.py: --also-fast/--except (identity on fr4: same output).  fr5/compose.sh: + planmodel rail_ends step (base still pp9 board: switch to pp10 when extracted).
- coordinator c3ce867 committed R_GA/rc3_11/10f9.  Next: pp10 near_audit+laycheck; agent 23's shortened S_REF_MON -> exact_route; fr5 compose on pp10 = fr5t2 fixes + bd6 + y7bus v2 (links) + R154 end rows.
- 01:18 pp10 (2250579) ENDED, pairs board.  near_audit with the new table PASS (117 rows; R481 2.66 mm from C298.1, R154 1.40 mm from U105.5); laycheck --all 21 refused (pp9 10), the 11 new all from the 10f9 moves: (a) SNS_CML old route x3 (v2 drops), (b) S_REF_MON old U105 end x2 vs REF_MON_SRC's fan, (c) S_RX_SEL/TX_EN_3V3 x5 vs R481.1's rail-fan via (12.9,67.4) (stub is local, before the rail fan; bd6 moves those rows), (d) +3V3_PLL In2 row 65 vs REF_OUT2N's U105.4 fan via pushed to (21.2,89.2) by REF_MON_SRC's fan via (pp9: 0.025 mm spare).  Real fr5 bug found: chip fan-outs run BEFORE stage local, so U105.5's fan would refuse agent 23's "S_REF_MON R154 end r11": agent 23's v2 sets both r11 rows early (01:3x); my fr5/r11_fix (mk_r11fix.py) moves +3V3_PLL row 65 to an early entry "+3V3_PLL U105 row r11" (and overrides the r11 rows to early if v2 lacks it).  Reported to main and agent 23.  convergence row added.
- 01:3x fr5/pp10_model.py -> fr2/pp10_model.json (pp10 less REF_MON_SRC fan, R481.1 rail fan; REF_OUT2N fan via back at pp9's (21.4,89.0)); compose.sh default board pp10_model.json; fr5/fr5_compose.sh TAG V2FIX (fr5t2 list + bd6 + V2 + r11_fix).  Trial v2r on agent 23's v2t_fix.json (00:28) running (PGID 2270205).
- 01:31 trial v2r (fr5_compose.sh on agent 23's v2t_fix.json 00:28; plan 824975d09a5c, 51 entries / 539 rows added): laycheck 3/539 refused = SNS_CML bus rows vs the edge-stitch GND via (19.8,33.8) (y7t's accepted class: stitching moves it), 2 BANNED = Y1 In2 rows on the +3V3 pour ban (accepted); gnss_clear 3 known; fastbar identical to y7t (206 under the bar, same 5 tops, max run class unchanged); rail_ends 0/0/0 on the 10f9 model.  Pipeline ready for v2 proper.
- 01:3x +3V3 box rail move for agent 23's PPS_3V3 east link (final rows): fr5/p3v3_x63_fix.json 01e61f21c912 (x 63.19 / w0.15 stretch 1 mm north to y 51.29); trial v2y (fr5_compose.sh + XFIX): rail_ends 0/0/0, dc_probe +3V3 = v2r (U850 +0.11 mV; worst U750 1.834 %), fastbar identical, laycheck nothing new except the PPS test via BANNED by the Q501-D pour (fr4 bans).  Earlier 63.175/63.20 drafts dropped (zero margins fail in float).
- 01:4x (b) Q501-D pour trim (coordinator: mine as gen's pour owner): DRONECHIRP_Q501D_TRIM=1 in gen/rc3_supply.py (d6f4305aa610) and gen_rt0/rc3_supply.py (1dcc38497208): POUR_Q501_9F_TRIM (east edge 62.2 over board y 51.3-52.9); patch rc11/q501d_trim.patch; backups scratchpad q501trim/*.bak.  Identity (q501trim/identity.py): flag off 116/116 rows identical in both copies; flag on only Q501's zone differs (140.40 -> 140.08 mm2 drawn).  Model cut (trim_model.py): fill 128.09 -> 127.92 mm2, 1 piece; dc heaters: Q501-D 1.64 mV both, hottest dT 0.48 -> 0.49 C.  fr5_launch.sh passes DRONECHIRP_Q501D_TRIM=${Q501D_TRIM:-1}; r10_seeds_h.sh passes it when Q501D_TRIM=1.  heater_tj/thermal/zone_pieces come from fr5's plan_gates.  Sent to main + agent 23.
- 01:42 coordinator: (b) and (a') accepted.  gen/ edit kept (isolated hunk, flag-off identity); process: future gen/ edits go to the coordinator as a patch to apply (as rail_trim).  Record: gen/rc3_supply.py d6f4305aa610 after build/rc3/a24s/rc11/q501d_trim.patch (eb467ae93f20; pre-patch gen/rc3_supply.py 4c2480c5057b, which already held others' 97 uncommitted lines); gen_rt0/rc3_supply.py 83c75bde9152 -> 1dcc38497208 (same hunk).  fr5 on v2's arrival; the plan test vs fr4 (heater_tj, thermal, zone_pieces) decides the flag.
- 01:47 fr5 LAUNCHED: plan_fr5 4f222e32ea9e = fr5t2's 8 fixes + bd6 + agent 23's y7bus_v2 e667e2980a68 (S_REF_MON north pending: the router routes it here; S_ALERT_N/S_RX_SEL 2 pieces each) + r11_fix (+3V3_PLL row 65 early; v2 has the r11 rows early) + p3v3_x63_fix; compose on pp10_model: laycheck 2/748 refused (SNS_CML bus vs edge-stitch GND via (19.8,33.8), accepted class), BANNED 2 Y1 + PPS via (gone on agent 23's pulled-back bans), gnss_clear 3 known, fastbar 205 under the bar, rail_ends 0/0/0 (10f9 model).  gen_fr5 = gen_rt0 (rc3_supply 1dcc38497208 trim, rc3_place 70d36e0e01c8, routing 757875c121d4) + plan; rc3_11 / 10f9, DRONECHIRP_Q501D_TRIM=1, RAIL_TRIM=1, HALO_GNSS=1; run PGID 2282844, chain fr5_go 2281905.  Check on its log: no +3V3_PLL refusal, REF_OUT2N fan via present, U105.5 not fanned, edge-stitch vias (19.8,33.8)/(12.1,32.3) relocated, no stitch gap > 4 mm beyond baseline, no gen via at (66.70,46.14), no D403.1 fan-out at (27.0,110.5); flag decided by heater_tj / thermal / zone_pieces vs fr4.
- 02:00 coordinator: agent 23's S_REF_MON north approved (y7bus_v2n a2812324ae57: 50.4 mm / 4 vias north, 145.6 mm total).  fr5 plan test continues (tests the rest).  fr5b = fr5's list with v2n: plan_fr5b f50048471dbe (74 entries / 846 rows added); pre-launch: laycheck 2/846 refused (stitch class), 3 BANNED (2 Y1 + PPS via on fr4's unpulled bans), rows vs rows 0, gnss_clear 3 known, fastbar 205 under the bar (runs >= 1 mm: 4, fr5 5), rail_ends 0/0/0.  gen_fr5b = gen_rt0 + plan; fr5b_launch.sh / fr5b_go.sh (copies of fr5's); run PGID 2292110, chain 2291171, Q501D_TRIM=1.  fr5 so far: early 163/0, lanes 10/0, U105 2 pins fanned (pp10 3: REF_MON_SRC no longer fanned), edge stitching = pp10 (2 stretches > 4 mm, 8.6 mm), local 654/0 (PPS via laid: the trim works in gen).  Seeds go on fr5b after its full bar.  Owed: exact_route on S_REF_MON's final route (agent 23's segments), +3V3_PLL/ISNS_3V3 pickup if > 2 mm under 0.30.
- 02:03 agent 23 replaced v2n (e521dfde7566: dead 8 mm S_REF_MON B branch dropped, gen's J1.23 escape used; sref_path_v2n.json 0ba063112671): stale fr5b (a281, PGID 2292110) + chain + exact_route stopped, run dir removed, stale compose outputs in fr5/stale_fr5b_a281/.  fr5b recomposed: plan 9feb05d35584 (74 entries / 839 rows); laycheck = fr5's (2 stitch-class refused, 3 BANNED), rows vs rows 0/839, gnss 3 known, fastbar 205 (runs >= 1 mm: 4), rail_ends 0/0/0.  My extraction of S_REF_MON agrees with agent 23: B 8.4 | In3 76.6 | B 30.1 | F 7.2 | In2 6.4 | F 4.1 | gen via (40.75,12.4) | B 2.3 = 135.2 mm, 6 vias, no off-path copper.  fr5b relaunched: run 2295155, chain 2294220, Q501D_TRIM=1.  exact_route v2n2 running (2293775).
- 02:05 exact_route on the final S_REF_MON (v2n e521, si/exact_v2n.txt; 135.1 mm, 6 vias, + 1.4 mm REF_MON_SRC): Rs 47.5 monotonic at every corner (0 non-mono in its 144 cases: 12 VIO x corner lines of 12); xfast 3.465 min -0.32 V (lim -0.40), max 3.79 (lim 4.01); one slow 3.465 case of 12 with a -0.02 V shelf (the class approved with 47.5 in rs.txt / zd).  45.3: no fails but xfast 3.465 min -0.40 = the limit; 49.9: slow 3.3 1/12 and 3.465 2/12 shelves (-0.04).  47.5 stays.  Pickup: S_REF_MON In3 under +3V3_PLL's 0.8 mm In2 diagonal: 0.92 mm2 overlap (one In2 row; 0.18 pF parallel plate, ~0.35 pF with fringing) -> ~0.6 mA per odd harmonic up to the edge knee; into U102's +3V3_PLL port (pdn fr4: <= 0.19 ohm 10-100 MHz, <= 1.8 ohm 0.1-1 GHz) ~0.1-0.3 mV at 125 MHz, <= ~1 mV per harmonic to 1 GHz; ISNS_3V3 none.  In3's 58-ohm corner in exact_route covers the line's side of it.
- 02:23 fr5 rails board: main stage 29 refused (fr4 3, pp10 16), rails in pieces: +3V3.  Causes: (1) CLK_Q2's lane re-routed (vias (60.0,61.2)/(60.0,62.0) vs (60.2,63.2)/(60.2,64.0)) because rail_dead_fr5 dropped the dead +3V3 stub (52.95,60.05) whose via's in3_close square held the lane south -> 23 refused round it; (2) gen's routing.fanout fanned R481.1 (via (12.9,67.4)) because a23's R481 sense entry ends on C298.1's fan via, laid later in the same loop -> THERM_N band x3 refused (my pp10_model had removed that via: wrong).  Fixes: fr5/lane_steer_{a,b}_fix.json, fr5/r481_fan_fix.json; trials a24s_lta (stub back whole, plan b37daefad539) / a24s_ltb (hop + via only, 02b0d6023223), pairs stop, via lt_launch.sh.  fr5 chain left running for heater_tj / thermal / zone_pieces (Q501D flag); fr5b running for S_REF_MON north in gen (same lane problem expected).
- 02:38 Coordinator rulings (CLK_Q2: rc3_10 route back, b preferred, else gen patch gated; r481_fan_fix accepted; new standing check lanes_same).  Trials: lta (fr4 stub whole) = all 12 lanes as pp10; ltb (hop + via) = CLK_Q2 back but REFCLK's mid via pair (52.0,59.5)->(51.9,60.7) (the In2 stub held it) -> b fails, so the gen patch.  Lane server (lsrv_launch.sh, gen_fr5c, tables in build/rc3/a24s/lsrv: t0 = fr5 exactly; td = pins) found: CLK_Q2 close In2 [51.8,58.9,54.1,61.2] (the +3V3 via's in3_close square) + REFCLK In3 corridor y-max 59.55 -> 12/12 lanes as pp10 (log and copper).  Patch: rc11/lanepin/lane_pin.patch (md5 570dabda530d; gen/lanes.py "pin" variant behind DRONECHIRP_LANE_PIN=1 + gen/rc3_lanes.json "pin" rows; dry-run applies to gen/), in gen_fr5c (lanes 3c89f6fe7464, rc3_lanes 4158251ce838).  Flag on (a24s_lspin, LANES_STOP): 0 moved vs pp10 (log + copper); flag off (a24s_lsoff): 0 moved vs the unpatched table (lsrv t0) and vs fr5's log.  New tool build/rc3/a24s/post/lanes_same.py (log / board modes; --lanes-stage); fr4 vs pp10 0 moved, fr5 2 moved (CLK_Q2, REFCLK).  pp model note: a local entry ending on a via gen lays later in the same fan-out loop does not pre-empt the fan-out (R481.1 / C298.1).  fr5c = plan_fr5c 7177bb46f6f4 (fr5b + r481_fan_fix; no steering copper; laycheck 2/845 + 3 BANNED as fr5b, rows vs rows 0, gnss 3 known, fastbar 206 = 205 + C298.1's gen fan via (13.5,66.2) 0.174 from FFQB_A's router track, the same copper as on pp10/fr5, now a plan row; rail_ends 0/0/0) + gen_fr5c (lane pin) launched: run 2316750, chain 2315814 (fr5c_go.sh: lanes_same log watch stops the run if a lane moves).  fr5b stopped (superseded).
- 02:44 fr5 chain ended: heater_tj PASS (Q501 133.9 mm2 vs fr4 134.2, Tj 115.5 / 134.7 C unchanged), thermal 2.53 ps / 0.0174 dB (= fr4), zone_pieces 0 FAIL (Net-(Q501-D) 1 piece 127.8 mm2, fr4 128.1) -> Q501D_TRIM decision: stays on (the coordinator's three tests pass against fr4).  kicad_rails +3V3 1, rail_ends: +3V3 box rails In2 (53.5,60.7) and +2V5_CML rails of record loose (both refused rows, the lane drift).  convergence row added.
- 02:51 trial a (lta) main stage: 4615 laid, 3 refused (SNS_SCL U505 x3 only, = fr4): with pp10's lanes and r481_fan_fix every other row lays, THERM_N band included; stopped there (fr5c carries the same with the gen pin instead of the stub).
- 03:07 fr5c rails board: early/local/main 163/750/4615 laid, refused 0/0/3 (SNS_SCL U505 x3 accepted), rails in pieces: none; lanes_same log 12/12 (02:41).  Chain running (nr5_chain etc.).  r10_seeds_h.sh + LANE_PIN; seedpost.sh + lanes_same log.
- 03:32 fr5c chain ended (03:30): full bar PASS bar the sealed tool's crash on 3 rowless ESC entries (ESC D403.2, ESC TH201.1/.2 r10): sealed_pads with them left out (post/fr5c.sealed_noempty.txt) and the patched tool (rc11/sealed/sealed_empty_esc.patch caa5c204dba4) on the run's own plan: 0 sealed pads, 0 of 11 escapes fail.  kicad_rails PASS (0 rail nets in pieces), zone_pieces 0 FAIL, heater_tj PASS, thermal 2.53/0.0174, near_audit 0, rail_ends 0/0/0, decoupling PASS, dc +3V3 1.833 %, pll 0.035/0.778/0.663 %, fast_nb 0 > 4 mm, fanout_moves 1 (D403.1 = planned GND tie), lanes_same log 12/12 + board 0 moved.  gates_planned 6 FAIL and INJ1 skew as fr4 (planned-board classes).  GND via (66.70,46.14) still there = the accepted SNS_SCL U505 class.  Seeds a24s_r10s501 (2336914) / a24s_r10s502 (2338159) launched 03:31 with LANE_PIN/RAIL_TRIM/Q501D_TRIM/HALO_GNSS; seedpost_501/502 waiters (NL=11, FANOUT_REF pp10_pairs, lanes_same).  gen/ now carries lane pin (3c89f6fe7464 = gen_fr5c) and rc3_place.py.new (243cce6b9726).
- 03:34 Coordinator: fr5c's bar accepted; sealed_pads patch installed (40fa36d).  r10s301 lane-0 EM variants run on (pre-check).  GNSS EM verdicts (lane 0 and lane 1 boxes, strip_iso gnss_r10 + strip_r10 as f5's) re-run on fr5c's better seed board once its finish passes.  Per seed (s501/s502) report: nets and links in pieces, rail_cover, fanout_moves, lanes_same, fast_nb, dc +3V3_RF and pll_test -> seedrep.sh waiters (seedrep_501 2338894, seedrep_502 2338921) write post/f_r10s50x.report.txt; then agent 23 diagnoses open nets by copper class.
- 06:37 s501/s502 reports (post/f_r10s50x.report.txt; finish 16_fields): KiCad in pieces s501 5 nets / 5 links (SPI_MOSI, Net-(C509-Pad2), ATTA_LE, S_ALERT_N, Net-(Q501-G)), s502 6 / 7 (SPI_MOSI, Net-(C509-Pad2), Net-(U501C--), S_ALERT_N, Net-(Q501-G), DET_REF_T x2); router 6/7 and 7/9; 0 rail nets in pieces; finish DRC 8 violations + unconnected; lanes_same 12/12 both; rail_cover 18 (13 on the routed board: router prunes of dead plan branches, +3V3_RF via (49.9,81.2) stub and +3V3_PLL via (67.1,15.6) stub, both on no pour of their net, plus 0.07-0.38 mm corner bits); fanout_moves 10 / 9 > 0.30 mm, 0 without a via; fast_nb 1 run each (RX1_P beside +3V3 In2 5.6 mm 0.20 at (52.1,55.5)); dc PASS (+3V3_RF 0.615/0.620 %, +3V3_PLL 0.668/0.684 %, +2V5_CML 0.033 %, +3V3 1.726/1.724 %).  Better seed: s501.
- 06:50 Q501-G (mine) open on both seeds: 0 copper after the router's prune (FIRST PASS walled in at Q501.1's pocket).  astar_net (q501g/astar_net.py, agent 23's astar4 made general) on fr5c's planned board: NO PATH at 0.20 and 0.15 mm; the y 30-66 band (PPS_3V3 east In3, SNS_SDA/S_TRIG In3, +2V5_CML In2 pour) closes every layer but one B channel (+3V3_RF east link's 0.4 B run / +2V5_CML 0.8 B run), which gen's GND fan-out via (70.95,58.45) at C860.2 shuts (the no-via mask leaves C860.2 no other spot).  hx2's link and r10s301's router route both cross the band rows (laycheck).  Fix (fr5/q501g_link_fix.json): +3V3_RF east link r10 bent 0.4 mm north over x 69.8-72.6 (same length within 0.1 mm), "Net-(Q501-G) link r11" (main, 21 rows: B past C381.2 at 0.013 mm over the bar, over the fan-out via, via (73.35,58.9), F to (78.3,59.8)); laycheck no new refusals, fastbar/gnss_clear unchanged, rail_ends 0.
- 06:55 fast_nb RX1_P (mine, +3V3 rails of record): the In2 diagonal (51.7,55.8)-(55.8,59.9) ended 0.1 mm short of box rails' vertical from (55.8,60.0); the router swept the end to (55.8,60.0) (tilting it 0.25 mm from G1_INJP) and finish's 8_spread pushed it to 0.20 mm from RX1_P.  Fix in the same file: the vertical starts at (55.8,59.9).  Also seen: C381's decap_plan "old" other via (64.60,58.00) is not on the rc3 boards -> a dead GND B stub (as C280's, fixed by agent 23 12-11); not touched (gen patch; it binds Q501-G's new path to 0.013 mm).
- 06:56 fr5d LAUNCHED (first try 06:54 stopped for the seam fix): plan_fr5d 965e58e38763 = fr5c + q501g_link_fix; gen_fr5d = gen_fr5c + that plan; PGID 2397196, chain fr5d_go 2396255 (+ kicad_pieces on Q501-G/+3V3_RF).

## 07:20 (2026-12-16) rulings queue (DECISIONS 143451c), fr5d main stage
- Coordinator installed my two patches in gen/ (0160b75):
  - tidy.py 06498b586f33 (DRONECHIRP_TIDY_HARD);
  - decap_plan.py 9af196102034 (DRONECHIRP_C381_NONE + the kb != "none" guard).
  - Sources: rc11/tidyhard/ (tidy_hard.patch 00b9dba98367; old/new; run_tidy.py) and rc11/c381/ (c381_none.patch 32da413bc8cf; id_test.py).
  - Identity tests, flag off:
    - tidy on s501's routed board: old x2 and new all 4ec7421fe5d2;
    - decap_plan power_helper_sites: equal for gen/ and gen_fr5d.
  - Tidy flag on (s501's board with the s501 plan): 5377 hard, removed 5 of 20.
- Phase 2 three-way: decap_plan, gen/ against gen_fr5e, differs only in C280's row (scratchpad/phase2/gen_rt0_vs_gen.txt).
- fr5d main stage: 4637 laid, 3 refused (the SNS_SCL U505 class); rails in pieces: none.
- plan_drc on fr5d's rails board (rules s501 hw) = 9, the same 9 as fr5c (post/fr5d.plan_drc.txt).
- fr5e, my part: fr5/fr5e_a24_fix.json (db4a516c71f3).
  - Delete "GND C858.2 tie r10 fr5".
  - New "GND FL2301.2 tie r11" (local).
  - Twin via on "+5V pull-up feed r10 fr4": (4.75,46.8) + In3.
  - Dead branches: +3V3_PLL 5 rows, +3V3_RF pocket 2 rows.
  - New "GND C381.2 tie r11" (local).
  - Composed on fr5d as plan_fr5ea (96796e343d52): no new refusals from these rows; rail_ends 0.
  - Coordinator accepted all of it.
  - fr2/apply_fix.py gained a "delete" key.
- gen_fr5e = gen_fr5d + both patches; fr5e_launch.sh sets C381_NONE=1 and TIDY_HARD=1; fr5e_go.sh adds plan_drc.
- fr5e waits for agent 23's open-net and J1 rows (I told agent 23 about the C858 via and its SNS_SCL rows).
- r10_seeds_h.sh: TIDY_HARD=1 -> DRONECHIRP_TIDY_HARD=1 (checked against GEN's tidy.py).
- gen_fr5dt = gen_fr5d + the tidy patch: fr5d's seeds run on it with TIDY_HARD=1 (coordinator accepted).
- 07:29 fr5e plan test launched.
  - Run a24s_fr5e PGID 2420371; go chain fr5e_go.sh PGID 2419428 (includes plan_drc on rails with s501's rules).
  - plan_fr5e 3997ac413bb1 = fr5d + fr5e_a24_fix (db4a516c71f3) + agent 23's a23_fr5e_fix (build/rc3/a23/r10/open501/, 5e2c923df85d).
  - Compose checks: laycheck 3 of 984 refused; the 3 are D403.1's tie and the SNS_CML via, which clash only on the pp10 model board (coordinator: not blocking if plan_drc on fr5e's rails is clean); rows against each other 0; fastbar and gnss_clear unchanged; rail_ends 0.
  - Agent 23's new links (SPI_MOSI, DET_REF_T, C509-Pad2, ATTA_LE) all lie outside the Q501-G channel; Net-(U501C--) and S_ALERT_N are still unlinked (agent 23's report to main).
- fr5d chain so far:
  - zone_pieces, inj1, decoupling, rail_ends, near_audit same as fr5c; kicad_rails 0 rails in pieces (89 nets in all, fr5c 90); dc +3V3 same as fr5c.
  - laycheck 11 = fr5c's 3 + the 8 hole/edge items the new laycheck catches (fr5e removes them).
  - plan_drc 9 = fr5c's 9.
- 07:39 fr5d's chain passes the usual bar:
  - Net-(Q501-G) WHOLE on the planned board (kicad_pieces 0);
  - pll_test PLL 0.780 %, RF 0.666 %, CML 0.035 %;
  - fast_nb 0; fanout_moves 1 (D403.1, as fr5c); lanes_same board 0 moved.
  - Convergence row added.
- 07:40 fr5d seeds: a24s_r10s503 PGID 2429154, a24s_r10s504 PGID 2430290.
  - On gen_fr5dt (= gen_fr5d + tidy patch) with TIDY_HARD=1, LANE_PIN, RAIL_TRIM, Q501D_TRIM, HALO_GNSS; rc3_11 / 10f9.
  - seedpost 2430755 / 2430757 (now with plan_drc routed and finished); seedrep 2430837 / 2430839 (now with fast_nb on the routed board too; seedrep.sh 0cdd03ca3c7a).
  - The coordinator's tidy check: rail_cover missing (expect 0 bar fr5e's 2 dead branches), plan_drc routed (the +3V3_RF/U303.8 and ISNS_3V3/+5V_SZG conflicts gone), fast_nb.
- 07:32 fr5es (fr5e + xfix_sa, the coordinator f8f2466) plan test: run PGID 2423449, go 2422496, plan b472313eaa76 (fr5/xfix_sa_fix.json 6cc4f09436bb = xfix_sa's 29 S_ALERT_N rows in apply_fix form).
  - a24s_fr5e (before xfix_sa) runs beside it as the before/after pair.
- 07:57 pp11 pairs board: run PGID 2438723 (pp11_launch.sh).
  - gen_pp11 = gen_fr5es + plan_fr5f_r506only 621095abc60c, on placement 10f10, with fr5es's flags.
  - Placement 10f10 = build/rc3/a24s/rc11/p10f10/placement_rc3_10f10.json (ef3e1da7358a), made by place_moves on 10f9 + moves_10f10: 1 part moved, 0 hole failures.
  - near_audit with pp10's board carried to 10f10: PASS (117/117, NTC 2/2).
- 08:0x R506 NEAR row (coordinator a122209): rc11/p10f10/r506_near.patch (77777a7271e0; rc3_place 243cce6b9726 -> 35c0907e39e0).
  - The full placer stops on rc3_11 (_put_two: C701.1 on G0_SP).
  - near_harness.py (Plan.auto with base 10f10, that check skipped):
    - with the row against without, only R506 differs;
    - with the row, place_near puts R506 at (43.91,101.172,0,F), 2.29 mm, not 10f10's (43.30,101.37,270,F) at 2.08 mm;
    - why (near_why.py): the courtyard bbox touches C104's (0.01 mm overlap) and is 0.08 mm from U501's, inside the 0.2 mm gap;
    - without the row, 103 other NEAR parts also differ from 10f10 (no 10f placement is placer-built).
  - KiCad DRC on agent 23's m1_fin board: no courtyard violation for R506 (5 silk items only).
  - My call (sent): keep 10f10, row as audit gate; 10f10b at NEAR's spot is the alternative.
- 08:06 fr5f plan test (on 10f10): run PGID 2451782, go 2450779.
  - plan_fr5f 3b1cc4d195a8 = fr5es + r506_fix (99eb7ffdce89) + a23_fr5f_salert (d6bf4d546fb9); interim plan_fr5f_r506only.json 621095abc60c.
  - Compose: laycheck (74b07f1d2541) 3/1059 refused, the pp10-model items; FAST 0; 8 FASTSLOT listed; rail_ends HEAT1_I loose at R506.2's new pad (not on the 10f9 model).
  - The chain waits for tools/rc3/placement_rc3_10f10.json (asked the coordinator to install it) before nr5_chain.
- Queued: the S_REF_MON slot-bridge SI item (6232500), after the current runs.

## 09:00 (2026-12-16) slot-bridge study done; netclass patch; In4 strip (DECISIONS 1bee113, 90dfe32); fr5g
- fr5e/fr5es/fr5f bars recorded (convergence rows). fr5f: refused 0/0/3 (MON_2V5_CML, HEAT_ARM x2: R435.1's fan-out
  via moved with R506 off 10f10); everything else as fr5e; planned gates 5 FAIL of 9 (power_vias 207 -> 209).
- Slot-bridge SI (si/): S_REF_MON FAILS on s501's real north B run (5/144, min -0.48 V xfast); the bridge alone passes.
  REFCLK / P2C_CLK PASS on the board's planes (si/clk/). Crosstalk within 1.5 mm all PASS (si/xt_victims.txt, worst
  S_ALERT_N 67 mV). F-north alternative passes but F is crowded there.
- Netclass +2V8_GNSS -> Power: rc11/p2v8/ (patch 62fcafaf55f6); the coordinator committed gen/project.py 5b718193e53f.
  gen_fr5g/project.py updated to it (the running fr5g plan test has its own copy, dc2863a09ce3).
- In4 strip (rc11/in4strip/): make_strip.py -> strip.json 66cdc8061d34 (2.0 mm, y 30 -> J1 via, x 29.05 leg grown to
  x 30.4, grown 0.65 mm round GND via (28.7,11.7)); lanes.py patch in4strip_lanes.patch 223aa10e1c31 (DRONECHIRP_IN4_STRIP=1,
  rc3_lanes.json "in4_polys"); id_test.py: flag-off trees identical, flag-on zone = strip.json via Router.zone.
  - Fill on fr5f + agent 23's ties (a23_in4strip_vias 761acc58d6e8): 1 piece 54 mm2, 6 GND vias in it, joined to the In4
    patch along all 7.0 mm of x 30 (one piece with it); plan_drc 0 conflicts; kicad_pieces GND 8 links = without the strip.
  - SI as built (strip_z.py: 77.8 / 76.0 ohm): 1/144 (the baseline's slow settle case), min -0.35, max 3.82: PASS.
  - Thermal (strip_thermal.py --poly, DRONECHIRP_REV=rc3): +0.012 W equal, +0.011 current, +0.009 one loop.
  - rc3_lanes_strip.json c1b459b3a37d = gen_fr5g's rc3_lanes.json + in4_polys; for gen_fr5h with IN4_STRIP=1.
  - compose fr5h0 (fr5g list + a23_in4strip_vias) running for laycheck.
- r10_seeds_i.sh = _h + LANE_MID / P2V8_POWER / IN4_STRIP flags (each checked against GEN). fr5g seeds:
  GEN=build/rc3/a24s/gen_fr5g PLAN_MD5=a1e0b660ec46 BASE=a24s_fr5g SET="r11 fr5g" SEEDS="505 506" NL=11 PT=10f10
  HALO_GNSS=1 RAIL_TRIM=1 Q501D_TRIM=1 LANE_PIN=1 TIDY_HARD=1 LANE_MID=1 P2V8_POWER=1 bash build/rc3/a24s/r10_seeds_i.sh
  then seedpost.sh a24s_r10sN a24s_fr5g 10f10 (NL=11) + seedrep.
- Running: fr5g plan test (run 2479947, go 2478984), s503/s504 seedposts (2430755/2430757), compose_fr5h0.
- 09:02 fr5g main stage: 4743 laid, 3 refused (MON_2V5_CML, HEAT_ARM x2 again): the plane fan-out (routes.py R.fanout
  over IN2_POURS) added a 2nd +2V5_CML via at (44.7,129.2) beside R435.1's planned one (not on a pour when the fan-out
  runs). Fix: rc11/fanskip/fanout_skip.patch 62771effd920 (DRONECHIRP_FANOUT_SKIP=REF.PIN; id_test.py flag-off trees
  same), in gen_fr5h/routes.py 42eca70653da; sent to the coordinator. fr5g seeds HELD (bar failed).
- 09:05 fr5h plan test launched: run 2505700, go 2504729 (gen_fr5h: lanes c58524b9c7da, rc3_lanes c1b459b3a37d,
  plan_fr5h0 5660238b0bf9, project 5b718193e53f, routes 42eca70653da; IN4_STRIP P2V8_POWER LANE_MID FANOUT_SKIP=R435.1).
  After its chain: strip checks on its rails board (rc11/in4strip/add_strip.py --existing --refill-all with s501's rules,
  kicad_pieces GND, strip_si.py -> si/run_built.sh).
- r10_seeds_i.sh: + C381_NONE and FANOUT_SKIP. Phase-2 three-way list now build/rc3/a24s/phase2_threeway.txt (+ in4_polys).
- 09:07 fr5g check-only seeds 505/506 launched (fr5g_seeds_go 2507543; coordinator: as a check, the routing result early).
- 09:13 fr5h restarted on plan_fr5h1 ef36f1c90baf (= fr5h0 + agent 23's acid doglegs 5dd7afc8a00f): run 2516783, go
  2514917; the first run moved to runs/a24s_fr5h_stopped0. gen_fr5h/rc3_slow.json = plan_fr5h1.
  Phase-2 flag list: phase2_fr5h_flags.txt. gen/routes.py (main) is 8b39fad4f2e0 (the coordinator quoted 42eca70653da,
  gen_fr5g's patched copy; told).
- 09:29 fr5g chain ended; bar FAIL only on 0-refused (3, fixed in fr5h); convergence row written. lanes_same board
  "MOVED" LOOP0/REFCLK = agent 23's planned GND return vias (20.0,72.25)/(53.8,68.45) within 1.05 mm of lane vias
  (lane copper unchanged): intended; fr5h will show the same. Reported 09:33.
- Running: fr5h plan test (run 2516783, go 2514917), s503/s504 finishes (seedposts 2430755/2430757), s505/s506 routing
  (+ seedposts 2511185/2511214, seedreps 2511201/2511277), si exact_fr5f_strip_built 2501770 (single core).
- 09:3x coordinator: LOOP0/REFCLK reading accepted. Follow-ups after fr5h's bar: (1) lanes_same board: GND via added near a
  lane = info "ADDED GND", MOVED only for own copper or a base GND via gone/moved, no --allow lists; (2) the standing
  +3V3_HEAT via refusal (47.10,18.70) by C413.2: drop or re-site in the plan after fr5h; +3V3_HEAT whole, C413 decoupling same.
  - (1) post/lanes_same_new.py 6db029cfc159 (old kept as lanes_same_old.py 7e22e8f28030); tested: fr5g 0 moved + 2 ADDED
    GND (LOOP0, REFCLK); fr5f 0/0; a fr5g copy with one LOOP1 GND via deleted -> LOOP1 MOVED (base only); with a
    REFCLK_N track end moved 0.1 mm -> REFCLK MOVED. To be moved over lanes_same.py after fr5h's chain (fr5h_go calls it).
  - (2) rc11/heat33: heat33_via.patch 2635ce5af1a7 (gen/rc3_supply.py d6f4305aa610 -> 0848c80d66fc; gen_fr5h's copy
    1dcc38497208 -> 0e5a05454702), DRONECHIRP_HEAT33_VIA=resite|drop; id_test.py: flag off (and bogus) rows identical.
    resite: twin via (46.85,18.9) TRUNK on a B stub from (47.1,18.7) + In3 stub to (47.3,19.6); GND via 0.45/0.25 in
    C413.2's pad (47.97,18.075) so the router's fan-out (48.0,18.1)-(47.5,18.2)-(46.4,19.3) is not needed. Site search
    (heat scratch site.py on fr5g's copper): no spot within 1.5 mm of (47.8,19.1) keeps 0.15 mm from P2C_CLK_N (B lane,
    y 19.82), C413.2/U404.6 and +5V_SZG's planned via (48.8,19.3) without displacing that fan-out; (46.85,18.9) clears
    everything else by >= 0.42 mm. Trial h33t (STOP_AFTER_PLAN) 09:43: "rev B's ...: 992 segments, 305 vias; 0 refused".
  - gen_fr5i = gen_fr5h + rc3_supply 0e5a05454702. Full plan test h33r (fr5h + resite; h33r_go.sh) launched 09:43:
    run 2536485, go 2535503; its chain uses lanes_same_new.py and kicad_pieces with +3V3_HEAT.
- 09:46 S_REF_MON SI as built on fr5f's filled strip board (si/exact_fr5f_strip_built.txt): 1/144 (3.465 V slow settle,
  the baseline's own case), min -0.35 V, max 3.82 V: PASS, bar unchanged. The first run (raw stretches 0.20-0.36 mm) made
  no case in 43 min and was stopped; strip_si.py (8c815ddc2731, v1 kept) now prints ROUTE with stretches < 0.5 mm merged
  (conservative side, length kept) and ROUTE_RAW.
- 09:48 fr5h rails board: early/local/main/rails 164/753/4754/10, refused 0/0/0/0 (+ the standing +3V3_HEAT revb refusal);
  rails in pieces none. Chain running (go 2514917).
- 09:51 strip checks on fr5h's own rails board (rc11/in4strip/check_fr5h.sh; s501's rules): strip fill 1 piece 54.0 mm2,
  6 GND vias (agent 23's 4 ties + (18.2,29.2), (28.7,11.7)), joined to the In4 patch along all 7.00 mm of x 30, one piece
  with it; plan_drc on the filled copy 0 conflicts (862; +1 info zones_intersect); GND kicad_pieces 8 links (= fr5f's);
  strip_si stretches = fr5f's; SI as built (si/exact_fr5h_strip_built.txt) 1/144 (baseline case), min -0.35, max 3.82 PASS.
- 10:13 fr5h chain ended: PASS (convergence row). lanes_same.py now = lanes_same_new.py 6db029cfc159 (installed 10:14);
  fr5h board v2: 0 moved, 2 ADDED GND (post/fr5h.lanes_same_board_v2.txt).
- 10:14 fr5h MAIN seeds 507/508 (fr5h_seeds_go.sh 2562163; PGIDs 2563191/2564929), seedposts with DRONECHIRP_GROW_DEDUP=1.
- s503/s504 (fr5d) finished 10:05/10:02 (rows). plan_drc finished 40 = 6 + 34 from the finish's grow step: checks.py's
  power_vias lists 18 +3V3_RF vias twice; grow_vias.py's old-size record of a twice-listed via is the grown size, so
  every undo restores 0.60/0.30 and it leaves kept (unseen by the last sweep). rc11/growdedup/grow_dedup.patch
  2a04fedbec99 (tools/rc3/grow_vias.py 21047e11c386 -> 8ab84f851d35, DRONECHIRP_GROW_DEDUP=1; id_test.py flag-off AST
  identical). Replays in scratch grow504/: run.sh (instrumented old: the via (48.30,81.90) stays 0.60 and in DRC every
  round), fix.sh (new + plan_drc). Sent to the coordinator 10:1x.
- h33r rails 10:14: revb 0 refused, early/local/main/rails 0 refused, lanes 10/0, rails whole; chain running (go 2535503).
- 10:28 grow_dedup replay on s504's 10_fence: plan_drc 6 (= 10_fence's 6; the old 11_grow 40); sent. Root cause upstream:
  STACKED same-net vias (fr5h planned board 37 pairs: +3V3_RF 17 / +3V3 7 on the planned pocket rows (plane fan-out via
  first, the plan row's via again: routes.py's planned-row loop never looks for its own net's via), +2V8_GNSS 8, ...).
  rc11/pvstack: checks_stack.patch 375590496390 (DRONECHIRP_PV_STACKED=1; flag-off JSON identical bf8c771327b0; on:
  209 -> 227, trunk 177 -> 159, lone 100 -> 109, 35 stacked faults), routing_stack.patch 154609d92306 (Router.via,
  DRONECHIRP_VIA_NOSTACK=1; flag-off AST identical; not yet built: proposed for fr5i with heat33). checks.py not shared
  with the ECP5. SWDIO open on s503 only: watch s507/s508 (agent 23 takes it if it recurs).
- Cores slip 10:18: 3 x 30 s checks.py runs while cores_ok said no (33 busy); grow_dbg stopped to compensate.
- 10:3x the coordinator installed grow_vias 8ab84f851d35, checks.py 0c45b02a02e5, gen/routing.py 2f7eb49eb642 (held for
  Phase 2); plan_drc 27c422ca9285 counts co-located holes (s504 finished 66; fr5h planned 35 = the stacks; h33r same 35).
  Queue: (1) VIA_NOSTACK safety -> v2 (stand-in dead item so items[-1] / _kill(len-1) / items[n0:] undo nothing standing;
  rc11/pvstack routing_stack_v1_to_v2.patch a7853c1678ee, 2f7eb49eb642 -> 5677d30b65a4; unit_test_nostack.txt);
  (2) tidy twin merge rc11/tidydup/tidy_dedup.patch 96f867454eb2 (DRONECHIRP_TIDY_DEDUP=1, tidy 6a4ff1249b7f; fr5h planned:
  37 twins out, 0 stacked left); (4) 15_clean: round 1's 83 deletions grew unconnected 6 -> 8, whole round undone + kept;
  h33r PASS (row written), heat33 patch sent; (3) fr5i launched 10:38 (PGID 2600541, go 2599568; gen_fr5i = gen_fr5h +
  rc3_supply 0e5a05454702 + routing 90e37a4fbecc + tidy 6a4ff1249b7f; bar: full + plan_drc 0 + 0 stacked + kicad_rails 0 +
  dc = fr5h). Monitor bs092ed8k (to ~11:10). Next: fr5i bar; s507/s508 SWDIO + open nets; doubled tracks count on fr5i.
- 10:4x installed by the coordinator: routing 5677d30b65a4 (v2, held), tidy 6a4ff1249b7f (committed), rc3_supply
  0848c80d66fc (held). Doubled tracks: fr5h planned 173 spots (+3V3_RF 96 / +3V3 42 on the pocket rows; plan itself only 3),
  s504 finished 161; DC effect negligible (deduped fr5h: PLL 0.807, RF 0.675, +3V3 1.834 %). rc11/trackstack:
  track_nostack.patch 7575ceb24344 (TRACK_NOSTACK, routing 9fcdfab2819c / fr5i copy dff6c3a582fb), tidy_dedupe_tracks.patch
  579ed232bc9e (TIDY_DEDUP extended, tidy d9e920b0b999); tests pass. fr5j = fr5i + TRACK_NOSTACK launched 10:42
  (PGID 2612498, go 2611522). Next: fr5i / fr5j bars, dup_tracks on fr5i's planned board by hand; s507/s508.
- 11:29 fr5i PASS (row written): plan_drc 0 (co-located counted), 0 stacked, kicad_rails 0, dc deduped PLL 0.783 RF 0.676
  +3V3 1.834 % vs fr5h dd 0.807/0.675/1.834; 25 min run (no slowdown: via index not needed). fr5j rails 11:08 0 refused:
  doubled 173 -> 5 (1 exact TX_EN_3V3: v3's 0.001 mm key on a half-micron end -> v4 nm key, rc11/trackstack/
  track_nostack_v3_to_v4.patch 37dd14abd90d, routing 6bd50eb50b50, sent for Phase 2; 4 sub-um near-twins: leave).
  gen_fr5j tidy -> d9e920b0b999 (track-aware) for the seeds. fr5j_seeds_go.sh / r10_seeds_j.sh ready (509/510): launch
  when fr5j's chain passes. s507 routed: KiCad pieces GND x2, U102-VregIN, C507-Pad1, SWCLK (SWD sibling of s503's SWDIO).
- 11:34 fr5j PASS (row written): as fr5i, dup_tracks 5 (accepted), 0 stacked; rail_ends 3 LOOSE = pocket-row pad stubs
  (U414.5 +3V3 (24.27,72.50); U417.1 (48.94,75.36), U417.16 (47.56,76.74) +3V3_RF), present since fr5h, hidden by the
  doubles (each twin touched the other's end); proposed: drop them in the next plan. Seeds 509/510 launched 11:35/11:36
  (PGIDs 2675116 / 2676592; seedpost 2677311 / 2677358; seedrep 2677329 / 2677423; launcher 2674112), flags confirmed
  in the env. s508 routed 11:33: GND x2 (79.85,74.60) and U102-VregIN (72.25,98.94) as s507, S_RX_SEL, C507-Pad1.
  Next: s507/s508 seedpost tables (+ dup_tracks on 16_fields, GND links), open lists to agent 23, rows.
- 11:4x stub plan fix (the coordinator: mine, for the next plan with agent 23's s507/s508 open fixes): rc11/stubs/
  stubs_a24_fix.json 6a14811c5bf7 (3 rows dropped), plan_fr5j_stubs.json 607629c4da3a; rail_ends 0, plan_drc 0, +3V3 /
  +3V3_RF whole on fr5j's board less the stubs. s507 finish at 11_grow, s508 at 3_tune (11:39). Monitor btxcxjimf.
  To agent 23 (with the finished open lists): fr5h's rails board build/rc3/runs/a24s_fr5h/rails.kicad_pcb.
- 11:55 agent 23's a23_open507_fix.json 1799af32f9a2 (GND J802/C836 legs, U102-VregIN path, SPI_MOSI esc moved; on plan_fr5j_stubs; laycheck 0 refused, plan_drc 0) acknowledged; board paths sent; s507 finish at 12_fix, s508 at 7_cml.
- 12:2x s507 finished (row written): 3 nets / 3 links (VregIN, C507-Pad1, SWCLK; GND's 2 links joined by the finish); plan_drc 27 = stacked vias (fr5h no NOSTACK); dup_tracks 154 / stacked 29; dc RF 0.628 PLL 0.705 +3V3 1.726 %; fanout_moves 7; fast_nb 0; lanes 12/12; rail_cover 0. Open list to agent 23.
- 12:31 s507 gate diff vs s501's TRIAGE (rc11/gdiff/: s507_GATE_DIFF.md, s507_vs_s501_checks.txt, s507_dangling.txt;
  gdiff.py / dangle_cls.py reusable for s508-s510). drc's 24 non-co-located = 22 dangling + 2 hole_to_hole (stacked twins);
  all kept because 15_clean round 1 deleted both twins of each stacked pair (80 deletions), unconnected 3 -> 5, round undone.
  Fake clears from that: edge_stitch's 2 gaps closed by dangling GND vias. New vs triage: cavity In1-In2 SQ_P mode (also s504),
  pair_planes GTP TX1 P In3 1.8 mm, fence_density ROW_AB_OUT / ROW_BC_IN, return_vias 2 UNJOINED (G1_MQB, TX0_P), jlc items.
  s509/s510 routed 12:30: same 4 nets / 5 links as s507 (GND x2, VregIN, C507-Pad1, SWCLK); plan_drc 0, 0 co-located,
  0 stacked, 9 sub-micron near-twin tracks; finishes running (seedpost 2677311 / 2677358). s508 finish at 12_fix (12:30).
- 13:1x fr5k items (rc11/fr5k/): fix/a24_fr5k_fix.json 0002d87966db on plan_fr5j_stubs (new entries only, stage rails):
  cavity vias (40.5,97.5) [SQ_P island] + (49.75,76.25) [REFCLK2_P pocket, an 11.11 GHz mode the gate's k=8 misses, seen at
  K=24 on s504/s507]; fence vias ROW_AB_OUT x2, ROW_BC_IN x2, ROW_BB_IN x3 (s508's new fence fail) at s501/s504's 10_fence
  spots. laycheck 0 refused, plan_drc 0; stacked on a23 v8c: 0 / 0. corridor.py (corr_k2): hits HEAT2_SET / SWDIO /
  BAND_B_V2 / SWCLK all keep free paths (costs +0.5). G1_MQB / TX0_P B-unjoined: no row (B is no reference of F<->In3 /
  In2<->In3); B tie dropped (launch_check reads fill only). gen_fr5k = gen_fr5j + TX1 In4 polygon (rc3_lanes 9f4796cc6c8b).
  SQ_P mode cause: s501's 11_grow made +3V3_RF (38.4,96.15) 0.6; s504/s507 kept stacked 0.45 twins (not grown) -- but
  emulating the grow on s507 did not clear it (K=24 11.09 GHz 0.44); A clears it everywhere (drive 0.25-0.26).
  s508 finished 12:59 (gate diff in progress: In2-In4 3.643 GHz REFCLK2_P flag from VTUNE_MON's In3 route, ROW_BB_IN fence).
- 13:2x coordinator's rulings on fr5k items 1-5 (accepted): cavity = via A + no-stack growth (bar on fr5k finished: no flag at
  k=8 or K=24, |Z| at 11.25 <= s501's 84 ohm; In2 keep-out in reserve); return vias accepted (B no reference); TX1 In4 polygon
  accepted (gen/rc3_lanes.json in Phase 2); fences as planned; trim (fix/a24_fr5k_trim.json 408bc08378e5) only if s509/s510 show
  the rows. Fix now 887d6d601653 (R2 pocket via dropped). Cavity gate costing (fr5k/cavk/): s507 k=8 154 s, K=24 178 s
  (concurrent); K=24 adds REFCLK2_P's 11.114 GHz flag; patch cavk/cavity_k.patch (DRONECHIRP_CAVITY_K, default 8) for the
  coordinator; flag-off: k=8 via the env copy gives the gate's frequencies, drives and flags (only 0.0-drive tie order differs).
  To do: s509 K=24 pocket; fr5k plan-test board's In2-In4 cavity refilled (VTUNE_MON void) before seeds; corridor on the
  stacked set when agent 23's chosen file arrives (they withdrew v8c: C509-Pad2 west re-plan fails corridor), then launch fr5k.
- 13:5x fr5k stack (v8n 79fbd4e494da approved base + a24_fr5k_fix 887d6d601653 + a24_fr5k_trim 97daf263c7c1) =
  rc11/fr5k/fix/fr5k_stacked_t.json 1af98c702015 -> gen_fr5k/rc3_slow.json 1bb0e8c87937 (old: rc3_slow.json.fr5j). laycheck 0,
  plan_drc 0; corridor (stack w/o trim, 6 boards) no free path lost (4 NO FREE PATH in nofix too). Trim used: s510's round 1
  undone by THERM_N deletion + R512.2 escape cut at the joined end (clean_drc trim_spot takes DRC pos = track start as the
  dangling end; reported to coordinator; trim reverses that segment). s510 finished (3 open); s509 at 14_cav.
  NEXT: plan test fr5k_go.sh at ~14:05 (with 0' if agent 23 sends it and it passes, else without); then In2-In4 cavity on the
  refilled plan-test board; s509/s510 post.sh.
- 13:5x fr5k plan test LAUNCHED (fr5k_go PGID 2861650; run a24s_fr5k; plan 1bb0e8c87937 without 0' (failed corridor);
  DRONECHIRP_CAVITY_K=24 exported in fr5k_launch/go). C507 -> agent 23's option (b) for fr5l (a23f_b507, their dir).
  cavity.py now a130d419e607 (K patch installed by coordinator); cav_one.py adjusted. clean_drc patch (rc11/cleanend/:
  DRONECHIRP_CLEAN_END=1 free end by TestTrackEndpointDangling + T-joint cut targets; DRONECHIRP_CLEAN_ITEM_UNDO=1 per-item
  redo) under replay test (PGID 2863976: s510 14_cav -> orig/off/end/both). s510 K=24 In1-In2: no flag; SQ_P |Z| 76.7 ohm at
  11.25 (<= 84); REFCLK2_P pocket mode below 10.5 GHz (as s501); +A: SQ_P 52.6. s509 gate diff to redo after its seedpost.
- 14:0x clean_drc patch rc11/cleanend/clean_end.patch (copy clean_drc.py; run via run_copy.py). s510 replay: orig == off
  (logs identical; boards identical bar random uuids of new silk items); CLEAN_END=1: round 1 goes through, unconnected 3 at
  every round, 12 rounds, 1 dangling item left (was 30), 426 s (orig 213 s). Item-undo replay2 running (item510, end507,
  both507). s509 finished: 3 open (VregIN, C507-Pad1, SWCLK, as s510); round 1 undone (same 2 splitters); gate cavity FAIL:
  In2-In4 7.696 GHz SQ_P drive 0.66, hot box plan x 41.6-44.6 y 94.9-99.1 (via A doesn't touch it); local copper/fill identical
  to s510 -> checking K=24 on s510/s507/s501 (cav24i PGID 2874494). s509/s510 K=24 In1-In2: no flag, SQ_P 76.7 ohm at 11.25,
  REFCLK2_P pocket below 10.5 GHz (as s501).
- 14:1x clean_drc patch done (rc11/cleanend/clean_end.patch 29c8e08bd740; copy 727ec489a753): identity OK; CLEAN_END: s510
  round 1 through (unc 3), s507 round 1 through with all 29 merges, 0 left; ITEM_UNDO alone on s510: exactly THERM_N + R512.2
  undone, 28 kept. Sent to coordinator with s509/s510 results and the In2-In4 7.696 GHz SQ_P pocket (plan x 41.6-44.6, y
  94.8-99.2; no GND via spot on the plan; In2 GND cut box 41.5,97.7-44.1,99.3 fixes it in sim; gen patch awaits ruling).
  a24_fr5k_fix.json restored to 887d6d601653 (the pocket-via version was REFUSED on the plan: U501C-- via; set aside as fr5k2_stacked_refused.json). Waiting: fr5k plan test (go 2861650), plancav (2865089).
- 14:2x coordinator: clean_drc installed (727ec489a753); fr5k seedposts must export DRONECHIRP_CLEAN_END=1
  DRONECHIRP_CLEAN_ITEM_UNDO=1 (+ DRONECHIRP_CAVITY_K=24) -- put in the fr5k seed launcher when written. In2 keep-out approved:
  gen patch rc11/in2keep/ (in2keep_lanes.patch, in2keep_rc3_lanes.patch; lanes_new.py e53ea60c6a5c, rc3_lanes_fr5k_new.json
  03a90e66259a; flag DRONECHIRP_IN2_KEEPOUT_SQP=1; id_test.py flag-off: AST same, json only new key, no readers). Into fr5k
  seeds if on the refilled plan-test board: zone_pieces 0 FAIL + supply areas unchanged, cavity K=24 no flag, SQ_P In1-In2
  |Z| 11.25 <= 84; else fr5l. Jobs: ko.sh PGID 2879912 (waits for plancav), in2void s509 test 2879133.
- 14:53 fr5k plan test DONE 14:51: PASS, equal to fr5j on every gate except fanout_moves 5 vs 3 (two GND pads reach my new
  fence vias; old vias stay) and rail_ends 0 vs 3 loose (better). Planned-board cavity at K=24: 5 flags, the same set as fr5j's
  extract run at K=24 (rc11/fr5k/plank/cav_fr5j_k24.log); fr5j's gate showed 3 only because it ran at K=8.
  In2 keep-out on the plan board: zone_pieces on the chain's planned board + keep-out (rc11/in2keep/zp_planned.sh):
  0 FAIL (same as without). Only "GND In2" pour area changes (-3.2 mm2); cavity flags the same with and without; no SQ_P
  line on the plan board (the pocket comes from the finish's via growth); s509 finished board + keep-out: 0 flags K=24, SQ_P
  In1-In2 69.4 ohm. Installed into gen_fr5k (lanes.py e53ea60c6a5c, rc3_lanes.json 03a90e66259a; flag-off identical; the
  plan test's copies are *.fr5k_plantest). PREPARED, not launched: fr5k_seeds_go.sh (seeds 511/512, r10_seeds_k.sh,
  IN2_KEEPOUT=1; seedposts CAVITY_K=24 CLEAN_END=1 CLEAN_ITEM_UNDO=1). It waits for the coordinator.
- 14:58 fr5k seeds RUNNING (the coordinator 14:5x: plan-board cavity bar replaced by finished-board tests, 0 flags K=24 and
  SQ_P <= 84 ohm). s511 PGID 2930882 (launched 14:54 by the coordinator's fr5k_seeds_wait 2929850), seedpost 2931338 / seedrep
  2931352; s512 PGID 2933012 (my fr5k_s512_a24.sh 2931998, 14:57), seedpost 2933200 / seedrep 2933218. Both IN2_KEEPOUT=1
  (run.log "1 In2 fill keep-outs"), seedposts CAVITY_K=24 CLEAN_END=1 CLEAN_ITEM_UNDO=1. To report when they finish: seed table,
  gate diff vs s509/s510, cavity K=24 (11 pairs) + SQ_P |Z|, 15_clean round 1 + dangling left, open nets (stopping rule).
- 15:45 CORRECTION: s511/s512 routed boards are NOT identical (I compared logs, not boards). hardware board 11117/2900 vs 11115/2898 segments/vias; differing nets FF_EN_B, Net-(C506-Pad2), Net-(Q502-G) (plan x 30-35, y 118-133) + a +3V3_PLL jog at (67,17). Only the open sets match. convergence rows corrected. Rule: compare boards (item diff) before writing 'identical'.
- 16:35 agent 23's ask: cavity K=24 on all pairs of a23/r11/b507/fr5l.kicad_pcb (A'') + fr5l_base + fr5k rails control,
  filled as fill_planned (planned/a24s_fr5k's .kicad_pro/.kicad_dru beside the board): control = the chain's fr5k exactly (5 flags).
  fr5l = fr5k's 5 flags (SQ_N 7.667 -> 7.662). Changed: SQ_P's via (plan 42.4,96.8) moves from In2-In3/In3-In4 to the In2-In4
  cavity (agent 23's C503-Pad2 In3 row ends 0.93 mm from it). Sent to agent 23 with a 1.2 mm ask. l24.sh (2986197) runs
  In2-In4 at 7.5 GHz: base / fr5l / fr5l + In2 keep-out.
  CORRECTION to my 14:2x keep-out tests: my plancav/ko refill had NO project rules beside the board (runs/a24s_fr5k has no
  .kicad_pro; pcbnew used defaults), hence its 7 flags (chain 5) and the +2V5_CML zone_pieces piece. With the run's rules the
  refill reproduces the chain exactly (rc11/fr5l/cav/fr5k_ctl). The keep-out's zone_pieces on the chain's planned board
  (zp_planned, 0 FAIL) used the right rules.
- 16:35 l24: fr5l In2-In4 SQ_P |Z| 7.5 GHz 59 ohm (no flag), with In2 keep-out CUT 178 ohm (no flag); base: SQ_P not in In2-In4. Sent to agent 23 and the coordinator (keep C503-Pad2's In3 row >= 1.2 mm from plan (42.4,96.8)).
- 16:39 coordinator asked: did the s509 V/VA keep-out run use the run's rules? YES (run.sh copied 16_fields' .kicad_pro/.dru;
  dru md5 96881cee38a6 equal). Control ctl.sh: s509 refilled no void = the finish's own extract exactly (In2-In4 7.696 flag).
  V: 0 flags but SQ_P In1-In2 11.25 GHz 109.1 ohm (> 84); VA (+ via A): 0 flags, 69.5 ohm, max 82.2 at 11.50. The keep-out needs
  via A (in fr5k's plan). fr5k finished boards at K=24 are the final word.
- 16:41 via-A guard (the coordinator 16:4x, DECISIONS: keep-out never without via A): rc11/in2keep/lanes_guard.py 5d35db521ba9
  = gen_fr5k lanes.py e53ea60c6a5c + in2_keepout_via() (GND via within 0.05 mm of plan (40.5,97.5) in gen's rc3_slow.json, entry
  net as lay_slow reads it, less DRONECHIRP_SLOW_SKIP) + the flagged block lays only if found, else prints SKIPPED.
  Patches: in2keep_guard_on_fr5k.patch (on gen_fr5k's lanes.py) and in2keep_lanes_guard.patch (on gen/lanes.py c58524b9c7da;
  replaces in2keep_lanes.patch); in2keep_rc3_lanes.patch unchanged. guard_test.py -> guard_test.txt: (1) flag-off trees same vs
  gen/ and gen_fr5k; (2) 7 plan cases right; (3) guarded block on a board: via A -> 1 area, none -> SKIPPED 0, flag off -> 0.
  gen_fr5k untouched (s511/s512 finishing).
- 16:45 fr5l v2 (agent 23, C503-Pad2 entry dropped): cavity K=24 all pairs = fr5k's 5 flags; SQ_P back out of In2-In4; In3 round SQ_P = base; |Z| within 10 % of fr5k. Sent to agent 23 and the coordinator.
- 17:13 fr5k s511/s512 FINISHED (17:08): 1 open (C507-Pad1); DRC 2 (1 track_dangling +3V3 B 0.28 mm plan (35.9,80.7) =
  "+3V3 pocket" row dead since the route dropped its +3V3 via (36.2,79.0) (on planned board, gone on routed; same on s509/s510),
  15_clean peeled 0.1 mm/round to the 12-round cap; + C507 unconnected). 15_clean round 1 through, no round grew (ITEM_UNDO idle),
  CLEAN_END on (442/819 s). cavity K=24 0 flags; SQ_P In1-In2 69.4 ohm @11.25, peak 82.7 @11.55. dc PASS. New vs s501 triage:
  return_vias TX1_P GND via (61.90,29.40) not on In4 (my fr5k TX1 In4 box ends x 61.8; x 62.4 clears it, tested on s511: 32 -> 31).
  Others in triage (TX0_P / OSCinM far, edge_stitch 7 = triage's 7 now that clean deletes the 2 dangling GND vias). Rows appended.
- 17:18 coordinator queue (17:2x): 1 TX1 In4 box x 62.4 PASS on s511 (zone_pieces 0 FAIL = control, cavity K=24 0 flags,
  rv 32->31, pp 2/23): rc11/fr5l/tx1e/rc3_lanes_fr5l_tx1e.json acdb2645b069 -> agent 23. 2 staircase: via (36.2,79.0) laid by
  the rails router, meets nothing, dropped by the route's unused-via cleanup; rows kept by RV_KEEP_PLANNED; trimmed:
  rc11/fr5l/stair/a24_fr5l_stair.json 99a7063d02db (14 rows) -> agent 23. fr5l v3 cavity fr5lcav3 3075242 running. Next: 3
  release dry run (rc11/release_dry), 4 clean_drc dead-chain patch.
- 17:22 fr5l v3 cavity (929bb3e5a1f9): fr5k's 5 flags, SQ_P out of In2-In4, |Z| within 10 %; sent to agent 23 (covers v4). Release dry run: hug moved -5,0 (verify: pure move; --check PASS); anchor_check on the hugged board: 994 drifted (must run before the hug or be told the offset); hole_keepout 0 of 4 PASS; silk_audit.txt written; gates.sh (rc3) on the hugged copy running (3078321).
- 17:34 Release dry run (rc11/release_dry): gates on the hugged copy = s511's own except anchor (994 drifted: anchor_check, analog_ref, mask_dams use board_info.ORIGIN (30,15); counts unchanged) and sheet PASS; s6_list identical; plan_ends 32 near-miss + 12 free; silk_audit.txt (hits: 2222 silk lines < 0.15 mm, TP404/406/412/851 unnamed, J406/J901/J902 no per-pin labels, H1-H4 refs printed, 149/414 refs nearer another part); gate_table_rc3_vs_rc21.txt (7 not beaten, all ruled or queued). RC2.1 reference is from 12-10 (tools changed since): re-measuring with today's gates (gates_rc21.sh). REPORT.md write refused by the harness (subagent report files): content goes in the hand-back.
- 17:34 Item 4: rc11/cleanchain/clean_drc.py (79fd77ecc905; patch clean_chain.patch) DRONECHIRP_CLEAN_CHAIN=1 deletes a dangling track's dead chain up to its first joint. v1 had a pad-test bug (GetBoundingBox().Inflate on a SWIG temporary returns garbage: REF_OUT2N walked through U101.9); fixed; replay_cc3.sh running (off_orig/off_copy/end_copy/chain on s511's 14_cav).
- 17:49 RC2.1 re-measured by today's gates (release_dry/rc21_now): spacing_3w 71->38, decoupling 36->53, + power_vias_dc 22/283, fast_nb 0; no verdict flips. gate_table_rc3_vs_rc21.txt regenerated against rc21_now.
- 17:49 Item 4: the geometric dead_chain stopped at every staircase step ("touch": 0.1 mm steps under 0.25 mm width), so the staircase still took 12 rounds. Rewritten: dead_chain follows KiCad's own connectivity in memory (TestTrackEndpointDangling(u, True) as DRC's 22; unconnected must not grow per step). chain_test on s511 14_cav: 22 dangling, 0 raise unconnected, the staircase 13 tracks in one go. clean_drc.final.py 6b13435a7141, clean_chain.patch 51c23ff4e731; replay_cc4.sh running (4 runs).
- 17:56 Item 4 done: replay on s511 14_cav (clean_drc.final.py 6b13435a7141): flags off orig = copy by content (boardcmp 24842/24842, 0 differ); finish flags (END+ITEM_UNDO) copy = s511's own 15_clean by content (24849, 0 differ); + CLEAN_CHAIN=1: 3 rounds (210 s) against 12 (~490 s), 0 items left (s511 left the staircase track), unconnected 1 (C507), 9 chains in round 1 (staircase 13 tracks), no undo; vs s511 15_clean: 6 more dead tracks gone (staircase last, a 0.25 mm in-pad +3V3 stub, a 0.07 mm PLL_SYSREFREQ In3 sliver at its via, 2 U104-OUT1_N overlays of d23ed418), GND bottom +0.10 mm2.
- 18:2x coordinator queue (after the dry run; rulings: hug anchor/analog_ref/mask_dams from un-hugged gates, RC2.1 ref = rc21_now,
  plan_ends positive gaps only, CLEAN_CHAIN=1 in fr5l's seed finishes). 1 DONE (sent): the +2V5_CML stubs at U201.12/U301.12
  are router copper (gen/routes.py fan-out "lines without a via", 0.15 mm from the pad centre, on the plan test's board
  already, unchanged to 16_fields), redundant over the pad-to-via 0.25 mm copper; join_ends can't see them (no partner end).
  No plan row to fix: a trim in a finish step or the fan-out skipping pin 12 (fr5m). 2 silk patch: rc11/silk/new/silk.py
  (DRONECHIRP_SILK_FIX=1: lines to 0.15, H refs hidden, reference-ownership test, TP names by pad / far-face legs, pin
  labels for J406/J901/J902) on a copy of s511 16_fields: silk_t1.sh 3126062 running. 3 fr5l_seeds_go.sh PREPARED (GO=1
  guard; agent 23's gen_b507j c733c9e4eac7 / a23f_b507j / 10f12 for now; needs tools/rc3/placement_rc3_10f12.json).
- 18:4x silk item 2 DONE (report held until after fr5l's launch, the coordinator): rc11/silk/silk_fix.patch eed9a8d1052b
  (TARGET gen/silk.py 741445eae65b -> 04bc4a1232c6, DRONECHIRP_SILK_FIX=1). On s511 16_fields copy (silk_t4.sh): flag off =
  orig by content (24849/24849); copper same (15767 items, 0 differ); KiCad DRC 0 silk items (silk checks on); hugged
  audit: thin lines 2222 -> 0, designators off 149/414 (40 >= 0.5) -> 49/452 (0 >= 0.5, worst 0.45), H refs 4 -> 0, TP names
  missing 4 -> 1 (TP412 '2V5 CML', on F.Fab; boxed by J702 and 0402s), pin labels J901/J902 on B behind the pins, J406
  on F.Fab (no room on any side; needs a reserved strip in fr5m's placement). Renders before_/after_{F,B}.png.
- 18:3x coordinator: HOLD fr5l (v6 had 3 SPI_SCK via pairs 0.015 mm apart); fr5lcav6 3135264 stopped by me; seeds not
  launched. Ready: rc11/fr5l/cav/fr5lcav7.sh RUN; fr5l_seeds_go2.sh (gen copy md5-checked vs runs/RUN/gen, plan_drc 0 with
  finish rules, cavity match file, r10_seeds_l.sh, seedpost_l.sh + CLEAN_CHAIN=1). tools/rc3/placement_rc3_10f12.json
  installed by the coordinator. plan_drc on v6 rails (finish rules): 6 (3 SPI_SCK pairs + +3V3, +5V, U501D--).
- 18:5x coordinator: fr5l v7 (a23f_b507k, agent 23 PGID 3138368, rc3_slow 6849b510a633, lanes acdb2645b069, placement 10f12
  9502e7f460f8) plan_drc 1 = the +5V pair (33.85,5.45)/(33.90,5.50) (rc3_supply TRUNK_VIA + routes.py SECOND_FEEDS via),
  accepted for fr5l only: fr5l_seeds_go2.sh's plan_drc gate now passes exactly that one item (confirmed to main); fr5l's
  finished board must read 0. Waiting on v7's rails for fr5lcav7.sh a23f_b507k. FEED_SNAP (Phase 2): rc11/feedsnap/
  feed_snap.patch (TARGET gen/routes.py 8b39fad4f2e0; DRONECHIRP_FEED_SNAP=1: a second-feed via within 0.10 mm of a standing
  same-net via is taken out and its tracks end on the standing via); fs_go.sh (flag-off / flag-on plan tests on v7's gen)
  prepared, to launch after fr5l's seeds.
- 19:1x fr5l v7 cavity (fr5lcav7 3156539, a23f_b507k rails 67e14c085896, K=24 all pairs): fr5k's 5 flags at the same places;
  SQ_P's via (42.4,96.8) near7 = fr5l_base (out of In2-In4). SQ_P |Z| In1-In2 11.25 GHz 77.7 -> 98.0, In2-In3 49.3 -> 76.1 vs
  fr5k's plan board: v6/v7 plan SPI_SCK's In3 run (x 46.1-46.2/44.6, y 84-110), absent from fr5k's plan board but identical
  (6 segments) on s511's finished board (cavity 0 flags there). MATCH written (rc11/fr5l/cav/fr5lcav7.match). plan_drc 1 =
  the accepted +5V pair. LAUNCHED 19:16 via fr5l_seeds_go2.sh (gen build/rc3/a24s/gen_fr5l_v7 = runs/a23f_b507k/gen, 45 files
  by md5): a24s_r10s513 3159784, a24s_r10s514 3160919; seedpost 3161106 / 3161282 (CLEAN_CHAIN=1, CAVITY_K 24, FINISH_LINE
  10f12); seedrep relaunched 3161462 / 3161485 (go2's PID capture missed: seedpost_l.sh exec'd at once). fr5l's finished
  board must read plan_drc 0.
- 19:18 FEED_SNAP test chain fs_go.sh 3161740: a24s_fsoff 3162738, a24s_fson 3163914 (v7's gen + feed_snap.patch 83bd816d440d
  on gen/routes.py 8b39fad4f2e0; only routes.py differs from v7's gen). Bars: fsoff = a23f_b507k by boardcmp; fson plan_drc 0
  (finish rules), +5V whole, dc +5V no worse than fsoff, power_vias no new item at (33.85,5.45); twin (34.50,5.45) 0.60/0.30
  0.65 mm (as on s511's finish). Outputs rc11/feedsnap/fs.done.
- 19:2x coordinator: silk fix installed (gen/silk.py 04bc4a1232c6, bb9007f). (1) DRONECHIRP_SILK_FIX=1 added to
  phase2_fr5h_flags.txt (release silk pass, un-hugged, before the hug). (2) rc11/silk/fr5l/fr5l_silkpost.sh waiters 3166099
  (513, on seedpost 3161106) / 3166101 (514, on 3161282): SILK_FIX=1 pass on a 16_fields copy, copper same, DRC, plan_drc
  (must be 0), hug, silk_audit/2 in+out, gates.sh on the hugged silked copy (10f12), render -> rc11/silk/fr5l/r10s51X/done.txt.
  (3) rc11/silk/FR5M_SILK.md written (J406 strip 7.5 x 4.5, TP412 5.4 x 1.2, 7 reference strips 3.0 x 1.2).
- 19:59 FEED_SNAP test DONE (sent): fsoff = a23f_b507k (22849/22849); fson - fsoff = the PH via (33.90,5.50) only; plan_drc
  1 -> 0; +5V pieces 0/0; power_vias 192 -> 191 (the PH via's own item gone, nothing new at (33.85,5.45): trunk + twin
  (34.50,5.45) share 2, 0.914 A each); dc +5V 110.81 -> 111.03 mV (2.216 -> 2.221 %, limit 3 %): misses "no worse" by
  0.22 mV (the via step 1.12 -> 1.36 mV). Recommended accept (finish already ends there; s511 has the same via set).
- 20:0x coordinator: FEED_SNAP accepted, installed gen/routes.py 83bd816d440d (c13b8cf), Phase 2; dc bar on the finished board. DRONECHIRP_FEED_SNAP=1 added to phase2_fr5h_flags.txt. Waiting on fr5l 513/514 (waiter on seedrep + silkpost).
- 21:20 fr5l_silkpost.sh exported OMP_NUM_THREADS=2 before cores_ok (nproc -> 2; cores_ok would refuse for 2 h): waiters 3166099/3166101 stopped (mine, before any work), replaced by fr5l_silkpost2.sh 3209931 (513) / 3209933 (514), thread caps on the job lines. (The coordinator has since made cores_ok count with getconf.) fr5l finishes at step 9+ at 20:49.
- 21:3x fr5l 513/514 FINISHED: DRC 0 (0 viol, 0 unconn, 0 parity) + pieces 0/0 (first RC3 boards at DRC 0); plan_drc finished 0; 15_clean 3 rounds; cavity 0 flagged; dc PASS (+5V 1.913/1.917 %); same gate FAILs as s511 less pieces/drc; return_vias 31; rail_cover 5 (s511 14). Convergence rows in; sent. Waiting on seedreps + fr5l_silkpost2 (SILK_FIX pass + hugged gates).
- 21:5x coordinator queue (fr5l confirmed, DECISIONS 34cfa22): (1) RC = s514 (same gate table as s513; fanout_moves 9 vs
  10, s514's set = s513's less C289.2 on +2V5_CML 0.54 mm). (2) Release dry run on s514 after the SILK_FIX pass: copy +
  silk (copper same 15738/15738, DRC 0, plan_drc 0), hug --verify/--check pass, gates.sh hugged (11 FAIL = the 10 + anchor
  frame), gate_cmp vs s511 + rc21_now (rc11/release_fr5l/mk_cmp.py -> gate_cmp.txt), s6_list (+moved rows), hole_keepout 0/4,
  plan_ends 31/12 (positive gaps only the ruled +2V5_CML pair), silk audit as on s511, render looked at.
  rc11/release_dry/REPORT_fr5l.md written (every FAIL with its ruling; open: pdn's 8 un-numbered ports (record), return_vias
  gate's reference-plane test (Phase 2), title-block date 2026-12-01 -> --date at the release hug; In2-In4 entries = floating
  pieces (REFCLK2_P 1 cell 3.94 fF = the log's 1/(wC) exactly; SQ_P 24-cell sliver 94.6 fF, first mode ~29 GHz) ->
  rc11/release_fr5l/cav_piece.py, cav_cell.py, cav_win.py). (3) moved_rows s514 vs s511 -> agent 23 (0 new runs/crossings).
- 22:0x-22:2x coordinator queue after s514's acceptance (4cb5a5f): (1) pdn zxi rows DONE (rc11/release_fr5l/pdn/zxi8.py/.txt/.json,
  zxi23_s514.py = agent 23's zxi.py with the json as argv, reproduces zxi.txt on s501 byte for byte; all 8 ports PASS to
  10 MHz; committed by the coordinator 68f1136).  (2) return_vias patch rc11/rvpatch/rv_refplanes.patch f82f54b1e23e
  (TARGET tools/launch_check.py, base 2ceb4cb6cbaf -> 51fac405190d; DRONECHIRP_RV_REFPLANES=1): identity unset/=0 on
  s514 hw + un-hugged, s513, s511, RC2.1 hugged; on: s514 31 -> 27 (UNJOINED 5 -> 1: TX0_N In2<->In3 refs In1/In4, its
  GND via (16.37,30.53) not on In4; RC2.1 has the same TX0_N item), s511 32 -> 28, RC2.1 40 -> 38.  Sandbox tree
  rc11/rvpatch/tree (symlinks + the patched copy).  (3) release script rc11/release/release_hug.sh RUN DATE [OUT]
  (silk pass with RELEASE_DATE, hug --date, verify/check, STAMPS check, audits, gates, render); test GATES=0 on s514
  -> rc11/release/test_s514: STAMPS OK (title block and silk 2026-12-16), hw = the dry run's hw except the date and
  silk uuids.  (4a) Phase 2 list rc11/phase2/P2_LIST.txt (p2list.py + p2notes.py): gen/ needs the release DATA
  (rc3_slow, rc3_lanes) + 3 CODE hunks from the release gen (C280 "none", C280 GND island row, IN2_POURS TX1 stem).
  Sent to main; the reproduction test (gen_p2 + a24s_p2rep / a24s_p2raw) proposed, not started.
- 22:59 p2rep / p2raw DONE (gen_p2 v1 = gen/ + 3 hunks; superseded by the coordinator's (a)/(b) rule): p2rep vs a23f_b507k's
  rails 1 A-only / 22 B-only (+3V3 5, +3V3_RF 12 round U416/U417 (66-80, 82-94), ISNS_PLL, SPI_SCK, SQ_N 2, U301-D_N; A-only
  TX_EN_3V3 F (51.1-51.86, 82.15)); p2raw 134 / 70.  So gen/'s ungated code is not inert at the rails (rc11/phase2/cmp_b507k_*).
- 23:00 gen_p2 v2 (rc11/phase2/mk_gen_p2v2.py; v1 kept as gen_p2_v1): the release gen (runs/a23f_b507k/gen) with (b) the bulge
  files (board, edge_plan, outline, pairs, router; routing.py's bulge hunks only, release's v3 NOSTACK key), routes.py
  (bulge + FEED_SNAP), silk.py (SILK_FIX, bb9007f), board_info.py (NETLIST, 4bd46f5), lanes.py (via-A guard, inert: the plan
  carries via A), (c) the 7 schematic-side files from gen/.  28 a / 10 b / 7 c; md5 list gen_p2_md5.txt (5df9ceb31ebe);
  table gen_p2_table.txt.  Finding: the finish (tools/rc3/*, sys.path M/gen) ran the MAIN gen/, not the release gen: s514's
  finish read gen/'s silk/tidy/stitch/placement/tune/board_info/outline.  gen_p2 holds gen/'s silk, board_info, outline
  (and tidy/stitch/placement/bank/rev are md5-equal); tune differs by its default only (finish.sh exports 6.3); the finish's
  constants dump (finish_consts.py, finish env): gen/ vs gen_p2 differ in decap_plan.PH_SITES, rc3_place.NEAR,
  rc3_supply.GND_ISLAND_TRACKS/POURS only, none read by a finish script (grep); gen_p2 vs rel: new names only.
  p2v2.sh 3270156: a24s_p2v2 3271304 (rails vs b507k), a24s_p2v2fr 3272635 (full route SEED 514 vs s514's routed board),
  a24s_p2ctl 3273941 (release gen, same env: is the route repeatable?).  schgo.sh 3276865 waits for cores, then schtest.sh
  (gen/schematic.py --rc3 11 from gen_p2 and from the release gen vs frozen_hw_rc3_11).
- 00:4x (12-17) gen_p2 v2 tests DONE.  p2v2 rails = a23f_b507k 22849/22849 (0/0).  p2v2fr (gen_p2, s514 env, seed 514) vs
  s514's routed board: 24102/24102 but 2 silk ident texts (date 2026-12-16 -> 12-17, built after midnight); p2ctl (release
  gen) the same 2; p2v2fr vs p2ctl 0/0 (cmp_p2v2fr_vs_p2ctl.txt).  code_md5 vs s514: p2ctl tools/launch_check.py only;
  p2v2fr the 17 non-(a) gen files + launch_check.py.  convergence.tsv rows added.
- INCIDENT (mine): schtest.sh's tree_rel symlinked build/; the release gen's schematic.py has no DRONECHIRP_RC3_OUT, so its
  runs wrote build/rc3/frozen_hw_rc3_11/lib: 23:20 (rmtree + partial build, died on gen/vendored) and 23:37 (rebuilt from
  hardware/lib + additions, no Infineon_TSLP-2-20, exit 1 at the library check).  Agent 23's 00:34 launch died on it; the
  coordinator restored lib/ from s514's copy and committed the set (eec8b9f).  Rule: no scratch tree symlinks build/.
  tree_p2 / tree_rel removed.  Redone as rc11/phase2/schiso/: mktree.sh (copies only, 0 symlinks), guard.py (audit hook:
  writes, deletes, mkdirs, renames and subprocess paths outside the tree refused; tested), schiso.sh 3319009: p2 exit 0,
  0 refusals, all 129 files identical to frozen_hw_rc3_11 but the date line of checks/netlist.net (line 5) and
  checks/erc.json (line 4); netlist_same IDENTICAL.  rel exit 1, 0 refusals: the library check (RF360_SMD1713-10P changed:
  the release's schematic.py lacks revision 10's rc3_changed; its footprints.py has no TSLP-2-20), before any sheet.
  The release gen's schematic side is commits of 12-01..12-09 (pre revision 10, 91e7960).  frozen_hw_rc3_11 clean vs git.
- 00:5x (12-17) coordinator: gen_p2 installed (9c6c2d9); Phase 2 remainder committed (02e8019: flags list, 10 gate files
  rc11/phase2/gate_tools.txt, cavity K=24 default rc11/phase2/cavk: identity old-unset = new-K8, old-K24 = new-unset).
  fr5m patches in rc11/fr5m/ against base = gen/ at 9c6c2d9 (base_md5.txt), patches/ with TARGET headers, all git-apply clean:
  tune_trom_reserve (agent 23's, c3dda96e48fc), rc3_place_near_audit (DRONECHIRP_NEAR_AUDIT; near_id.py: off = installed,
  on = pre-install NEAR row for row), routing_nostack_nm (DRONECHIRP_TRACK_NOSTACK_NM, v4 key), silk_farpad (agent 23's,
  b77729ea9c1e), rc3_lanes_in4_tab (data: in4_polys[0] tab y 30.0 -> 30.95).  silkmv/rc3_slow.json: R455's S_TRIG F rows
  (66.6,147.8)-(66.4,148.0)-(66.4,149.5)-(66.8,149.9) -> one row (66.6,147.8)-(67.0,148.0) (the moved pad; else a dangling
  stub).  place/moves_silk.json (C430 +0.55, R455 -2.0; place_moves: 0 hole failures).  fingen/: DRONECHIRP_FINISH_GEN on
  13 tools/rc3 scripts (finish_gen.patch) + clean_drc.py separately (the no-patch rule); fingen_id.py: AST equal to base
  once the gate is stripped, all 14.  Not covered (still the live gen/ under the flag): tools/*.py gates, sim/, podfix.
  Runs: a24s_m0fr 3327722 (driver 3326096): gated code flags off, full route 514 vs p2ctl.  a24s_m1pt 3330720 (driver
  3329121): fr5m without Q2_SIDE (gen_m1, placement_silk_only, 5 fr5m flags on) plan test + standing lines + plan_gates.
  Waiting: agent 23's Q2_SIDE v2 (revb_plan rows + R114/R113/R116 moves) about 02:05.
- 02:02 a24s_m1pt (fr5m less Q2_SIDE; silk moves on) DONE: SLOW ROW REFUSED 16 (b507k 0); REFUSED total 675 vs 659; lanes:
  LOOP0 only differs (35.0 -> 43.0 mm, via pair (19.10,72.80) -> (20.40,78.00)) once timing is stripped; kicad_rails 85
  vs 81; plan_drc 1 (hole_to_hole GND vias (20.00,72.25)/(20.00,72.20)); gates_planned the same 5 FAIL as b507k.  Only
  C430 and R455 moved (fp_diff).  Cause: the fan-out runs before the lanes and the slow rows; C430's moved pads take new
  via spots ((21.90,73.80) GND, (23.50,74.10)/(23.72,72.65) +3V3), the next fan-outs shift (a GND via at (18.90,72.60) on
  LOOP0's old via spot), LOOP0 re-plans and walls in S_REF_MON, Q504-G, FF_EN_A, FF_NTC_A_P, S_ALERT_N rows; SNS_SDA's
  rows refused by C430's own vias; R455.2's fan-out via (67.70,146.60) on S_TRIG's B rows (2 refused).
  fr5m_pt.sh: lane diff now strips "(N s)".  a24s_m2pt 3388453 (driver 3386814): the same less the moves (placement 10f12,
  base rc3_slow) to confirm.
- 02:4x coordinator housekeeping: the 14 untracked docs/images/sim/pi_dc_pod_rc3_a24s_{fsoff,fson}_*.png (FEED_SNAP's dc
  runs) moved to rc11/feedsnap/figs/.  RULE: --plots (or an explicit image path) on every sim call.  gnss_splitter.png
  (tracked, my 12-11 revision 10 run) committed with sim/gnss_splitter.py by the coordinator.  Reported fr5m m0fr/m1pt.
- 02:4x coordinator: C430's move DROPPED (TP412 loses its name).  R455's 2.0 mm N silk move superseded: R455's fr5m site is
  plan (75.6,145.2), north of J301's bridge slot (agent 23's design: tie via and S_TRIG end via planned; its jk3 and
  a23f_fr5m judge it).  I am fr5m's INTEGRATOR: agent 23 sends build/rc3/a23/s6/pkg_fr5m (revb_plan v2c, LOOP0 pin row, In4
  tab, S_TRIG/R455 tie, TROM_RESERVE, SILK_FARPAD, placement 10f13 less C430) after its q2v2cp, jk3, a23f_fr5m report; then
  fr5m = 9c6c2d9 + my 4 gated patches + that package, one plan test with the standing lines.  m2pt = the no-moves reference.
  finish_gen: AST identity not enough: rerun s514's finish with FINISH_GEN = runs/a24s_r10s514/gen (+ clean_drc's patch);
  16_fields must equal s514's item for item.
- 02:50 a24s_fg514 3421794: rc11/fr5m/fingen/fg514.sh in fgtree/ (mkfgtree.sh: copies only, 0 links into build/; tools =
  working tree's (16 steps' scripts = s514's finish, all mtimes before 12-16 20:15) + both patches (= fingen/new by md5);
  gen = 9c6c2d9; FINISH_GEN = the tree's copy of runs/a24s_r10s514/gen (48 files by md5); s514's finish env).  Guard:
  fingen/guard/ (fghook audit hook via sitecustomize for system/em Python and AppRunG/kgo.py for KiCad's through
  KICAD_APPRUN/KICAD_PYTHON): writes/deletes/mkdir/rename and subprocess args under ~/pcbs outside the tree REFUSED (probed
  in all three Pythons, harmless targets); logs READ-OUT, MISSING, GEN (which gen each script read).  Report fg514.report.txt.
- 02:52 a24s_fg514 try 1 (3421794) stopped at retune (exit 2): gen/tune.py imports rf_lines from ROOT/sim, ROOT =
  dirname(FINISH_GEN); the tree held the run's gen/ alone.  So FINISH_GEN must name a gen/ inside a whole run tree
  (runs/R/gen: launch.sh's sim/, build/ beside it).  ends content = s514's (boardcmp 24177/24177 0/0); its md5 differs run
  to run (item order: b539d45d93ee, ce438eda9f8b, s514's da8e4cceff93): byte md5 is not the judge, boardcmp is.
  02:54 try 2 (3426739): the whole runs/a24s_r10s514 tree copied into fgtree (by md5, 0 links into build/).  3_tune and
  4_tp = s514's by boardcmp (24201/24201, 0/0); tune's log = s514's but for times and temp paths.  GEN reads so far: only
  the FINISH_GEN copy (retune 8, move_part 3, gnd_islands 2); 0 REFUSED, 0 READ-OUT, 0 MISSING.
- 03:07 a24s_m2pt DONE (fr5m less Q2_SIDE and the moves: NEAR_AUDIT, TRACK_NOSTACK_NM, TROM_RESERVE, SILK_FARPAD on, In4
  tab, placement 10f12): every standing line = a23f_b507k: REFUSED 659 = 659 (SLOW ROW 0; ROW VIA REFUSED R506.1, R540.2
  and the L289 leg tie as b507k), lanes identical (12), kicad_rails 81 = 81, plan_drc 0, planned gates the same 5 FAIL
  (dc pdn cavity checks jlc; checks' 9 the same), heater_tj/thermal/sealed/zone_pieces PASS.  The no-moves reference.
  Integration dry run: mk_gen_fr5m.sh gen_fr5m_dry on agent 23's pkg_fr5m (02:44): checks pass (gen_pkg = base + new/,
  tune/silk = my TROM_RESERVE/SILK_FARPAD targets, rc3_lanes = my In4 tab + the LOOP0 pin row); OUT vs gen_pkg differs in
  rc3_place.py and routing.py only.  Waiting for agent 23's package report.
- 03:2x-03:5x finish_gen findings.  ctl_pll (3448604): widen_net's pll step on s514's OWN 5_islands bytes != s514's 6_pll
  (3 +3V3_PLL widths); on fg514's input != fg514's 6_pll (3 widths): the finish is not item-for-item repeatable even
  unpatched (new pieces get random KiCad UUIDs; DRC names one of overlapping items by them; widen_net reads no gen file).
  stepctl (3449674; driver stopped 03:5x for bell's load, steps 1-9 run): each step under FINISH_GEN on s514's own input
  vs s514's output: ends, kelvin, tune, tp, islands, cml, spread, stitch = s514 by boardcmp (stitch byte-identical), pll
  3 widths (the noise).  GEN reads only from the FINISH_GEN copy (retune, move_part, gnd_islands, stitch_rc3).
- 03:4x coordinator: bell at load 35: one kicad-cli of mine at a time, cores_ok 4 before each, taskset 4-core slice.
  guard/AppRunG: every kicad-cli through flock ~/.cache/a24s_kicad_cli.lock + cores_ok 4 (clean env: under KiCad's
  Python cores_ok's python3 dies; fixed 03:53 after seedchk's wrappers looped) + taskset -c 28-31; Python passes
  through unguarded when FG_TREE is unset (plan tests).  fr5m_go.sh sets KICAD_APPRUN to it.
- 03:5x coordinator: seeded A/B/C approved as finish_gen's bar (if seedchk passes); B's gates rows may differ only where a
  gate tool reads the live gen/ (list by tool).  Package: wait for agent 23's A (Q2_SIDE v2c9 + LOOP0 pin v8 + CLK_Q2 box)
  or B (neither); mk_gen_fr5m.sh OUT PKG V (new_V, md5_V.txt, gen_pkgV; placement A 078ebf17fab0, B PLF_MD5): dry runs
  pass for both (B placement 4a5637022ea1, rc3_lanes = my In4 tab 9a259321dfa8).  fr5m_go.sh V MD5LIST [PLF_MD5].
  Follow-up after A/B/C: KIID seed standard in finish.sh (gated) vs widen_net picking by geometry: which is smaller.
  UUID-keyed logic is in 8 finish scripts (clean_drc 34 sites, grow_vias 11, fix_vias 10, widen_net 4, stitch_rc3 4,
  spread_fast 2, fence_vias 2, join_ends 2): seeding (finish.sh + a launcher) is the smaller.
- seedchk (3473375): join_ends seeded twice = 45ddbb5bec45 both (byte-identical); its widen_net pair hung on the wrapper's
  cores_ok, stopped 03:53.  kgo.py now seeds per invocation (FG_KIID_SEED + crc32 of script and args' basenames: one seed
  for all would repeat join_ends' UUIDs in retune).  seedchk2 (3484650) waits for fg514 to end (one kicad-cli at a time).
- 04:12 seedchk2 PASS (seeded widen_net pair a2e458bdd8e0 twice).  fgab 3494998 RUNNING: A/B/C seeded finishes of s514
  (pinned A 22-23 / B 24-25 / C 26-27; kicad-cli one at a time through AppRunG's lock on 28-31).  04:19: ends A = B = C
  byte for byte (c05d7beb2583).  seedfin 3505772 queued after fgab: finish_seed.patch (984a779a1a68: finish.sh gate
  DRONECHIRP_FINISH_SEED, new tools/rc3/seeded.py + seeded_apprun; seed/new/) in fgab_S1/S2 (mkfgab.sh S1/S2): seeded
  finish twice byte-identical per step; flag off ends/tune/tp vs s514 and fgab_A by boardcmp.
- 04:1x coordinator + agent 23: fr5m = package B (q2v2c9 refused 6 slow rows): no Q2_SIDE, no LOOP0 pin; 10f13 =
  4a5637022ea1 (10f12 + R455 only).  agent 23's a23f_fr5mB = b507k on the three lines, J301 bridge 4 GND vias.
  gen_fr5m = mk_gen_fr5m.sh gen_fr5m pkg_fr5m B (md5_B.txt e9ab919d73c6; gen list 734124ad8980).  04:17 a24s_fr5m
  3507989 (driver 3506060, fr5m_go.sh B; whole job taskset 18-21; KICAD_APPRUN = AppRunG): flags NEAR_AUDIT,
  TRACK_NOSTACK_NM, FEED_SNAP, TROM_RESERVE, SILK_FARPAD.  fr5m_post2.sh queued: bridge.py (my copy), lines vs a23f_fr5mB,
  rails boardcmp vs a23f_fr5mB / m2pt.  Seeds if clean: r10_seeds_m.sh (r10_seeds_l + fr5m flags checked vs GEN, SLICES
  per seed, cores_ok 2, KICAD_APPRUN lock): SEEDS 515 516, BASE a24s_fr5m, PLAN_MD5 bc9b73de3d88.  Their finish needs
  finish_gen installed (retune reads gen/tune.py: TROM_RESERVE; clean_drc's tidy_silk reads gen/silk.py: SILK_FARPAD) with
  FINISH_GEN = runs/R/gen and DRONECHIRP_TROM_RESERVE/SILK_FARPAD in the finish env, and tools/rc3/placement_rc3_10f13.json.
- 04:54 a24s_fr5m CLEAN (coordinator accepted 05:0x): REFUSED 659 = b507k = a23f_fr5mB, no line differs; lanes identical
  (12); kicad_rails 0 rails / 81 = 81; plan_drc 0 (and 0 with s514's 16_fields rules); J301/J201 bridges 4 GND vias, nothing
  foreign; planned gates = b507k's (same 5 FAIL, same 9 checks FAILs).  Rails vs a23f_fr5mB = exactly m2pt-vs-b507k's
  items (my 3 flags) less the In4 strip zone.  10f13 installed by the coordinator (d5e70d2).
- 04:59 a24s_r10s515 (PGID 3532648, slice 18-19) and 05:03 a24s_r10s516 (3539904, slice 20-21; fr5m_s516.sh: 516's first
  cores_ok 2 read busy 36): s514's flags + fr5m's five, gen_fr5m, BASE a24s_fr5m.  seedpost_m 3536948 / 3543470 and
  seedrep 3536970 / 3543526 wait.  Coordinator: the finish takes finish_gen (option a; no tune+silk-only gen install:
  placement.py/rc3_place.py differ); send finish_gen + clean_drc patches with fgab's summary when A/B/C passes, and
  finish_seed.patch too if seedfin passes by then.
- 07:0x fr5m seeds 515/516 ROUTED (0 nets / 0 links in pieces, ~5160 s); convergence rows added; rchk.sh (lanes_same vs
  a24s_fr5m, plan_drc routed) running.  fr5n (agent 23's package A2, coordinator-approved: 2 seeds after a clean plan
  test, finish through finish_gen): gen_fr5n (mk_gen_fr5n.sh; md5_A2.txt 52f00acca163, list 30e4724e9886, placement
  10f14_q2 078ebf17fab0), plan test a24s_fr5n 07:03 (fr5n_go.sh, pinned 18-21, + Q2_SIDE; post2 vs a23f_fr5mA2 / a24s_fr5m).
  fr5m_pt.sh: plan_gates now whole under the kicad-cli lock (fill_planned/sealed_gate bypass AppRunG).  A/B/C through
  11_grow byte-identical.  Coordinator: new release blocker min_connection 0.0 (C447.1 0.064 mm neck on every finished
  board); agent 23's fix_necks.py + neck_gate to come (in line if installed in time, else a post step); hold nothing for it.
- 07:2x coordinator correction: C447.1 is joined (its stub ends inside R463.2's pad); the release blocker is withdrawn.
  Standing: LOOP1_P's via touch (fab-dependent length) and 7-10 connection_width items per board at min_connection 0.127;
  fix_necks continues as a gated finish step; hold nothing for it.  fr5n_seeds_go.sh (seeds 517/518, r10_seeds_n.sh,
  seedpost_n.sh: FINISH_GEN + PT 10f14_q2 + Q2_SIDE) ready, launched by hand after a24s_fr5n reads clean.
- 07:4x A/B/C PASS on all 16 steps (byte-identical A = B = C; fields 6d05c7); B's finish steps read FINISH_GEN only;
  gate tools read the tree's gen; heater_tj_plate.py (system py3.14) reads MAIN's gen/sim/tools in every tree (noted to
  the coordinator).  finish_gen.patch 3097ec7942ea + finish_gen_clean_drc.patch 8972438232f3 sent for install (apply on
  f414280).  Gates rows pending (fgab.txt).  fr5n seeds a24s_r10s517 (3630788) / 518 (3633284) routing since 07:37.
- 07:4x finish_gen installed by the coordinator (65bc7cb).  fgab done 07:43: 16 steps A = B = C; gates rows differ only by
  tree name / a runtime; thermal gate ERROR in all three trees (no build/ outputs); A's 15_clean log orders the three
  zones_intersect joins differently from B/C (KiCad DRC report order; boards identical) -- sent.  515/516 finishes
  started 07:43 UNSEEDED, re-pinned 14-15 / 16-17 (were on the fr5n route slices); FINISH_GEN verified by running
  retune.py's installed sys.path header under each run's env (tune/silk from runs/R/gen, TROM_RESERVE/FARPAD True).
  Finish queue (rc11/fr5m/fq_run.sh, two slots, ticket order, ~/.cache/a24s_fq_1217): 1 = 515 and 2 = 516 (fq_hold.sh),
  3 = seedfin S1 (+ flag-off), 4 = seedfin S2 (seedfin2.sh 3642508), 5 = 517, 6 = 518 (seedpost_n requeued; seedreps
  relaunched).  The first seedfin (3505772) started S1/S2 at 07:43 and was stopped 07:45 with its group; its partial
  outputs removed.  fgtree pruned (827 MB).  Follow-up (later): gate tools onto the run's gen.
- 08:4x-09:1x  fix_necks installed (60db4db: finish.sh 73dfdbc011ff, gates.sh 928c7691175c, min_connection 0.127).
  seedpost_n.sh exports DRONECHIRP_FIX_NECKS=1 (tickets 5/6 read it at exec).  fr5m 515/516 (old finish.sh, no flag):
  necks_rerun2.sh 3670308 / 3670327 wait for each seedpost group, take its slot by blocking flock, run finish.sh
  f_a24s_r10s51x_necks from f_a24s_r10s51x/14_cav clean,fields FIX_NECKS=1 (finished board f_..._necks/2_fields; first
  pass untouched), then seedpost's tail + seedrep_n.sh under post/f_r10s51x_necks.*; agent 23's S6 watcher confirmed.
  seedrep_515/516 (first pass) stopped.  finish_seed rebased: fingen/seed2/finish_seed.patch 9ab3d00c3589 (finish.sh
  73dfdbc011ff -> 1dbdc3cd5021); fgab_S1/S2 rebuilt (working tree tools + seed2; gen = run gen); seedfin_job.sh with
  FIX_NECKS=1 and FINISH_GEN.  vtypes: routed KiCad violations s514 33, 515/516 32, 517/518 34 (+2 GND B.Cu stubs of
  R720.2/R721.2: refill drcfix removed their vias, LOOP0_P's straight B.Cu leg tilted 0.086 mm by the post-first-pass
  join of the plan's 0.088 mm gap at (48.48,90.286)/(48.50,90.20); fr5m joins the diagonal instead) -- sent.
- 08:5x-09:0x  snap_ends UUID-order root cause confirmed (tidy.snap_ends: the first loose end in GetTracks() order, = the saved
  file's UUID order, moves; fr5n's LOOP0_P straight leg 40aab82e (#6372) before the diagonal b0841589 (#6376); fr5m's
  diagonal first).  Coordinator: draft gated DRONECHIRP_SNAP_GEOM -> rc11/snapgeom/snap_geom.patch 540f0a4aee6f (gen/tidy.py
  d9e920b0b999 -> 524e093266da; apply --check OK); unit test (ut/): off = base bytes, audit = base bytes (16 choices on
  517's first pass), geom moves the diagonal (the leg's move blocked by the two GND vias).  Route tests via sg_route.sh A
  (p2ctl gen + patch, flag off + AUDIT, seed 514, 26-27 -> a24s_sg0 vs p2ctl) and B (gen_fr5n + patch, flag on, seed 517,
  12-13 -> a24s_sgn517 vs 517), each waiting cores_ok 4 (lower priority than the finishes).  Results: snapgeom/out_{A,B}/log.txt.
- 09:3x-09:5x  snap_geom route tests: A (a24s_sg0, off + audit) = p2ctl 24102/24102, 22 of 75 snap_ends choices differ
  (all "shorter track", none refused); B (a24s_sgn517, on, fr5n 517) LOOP0_P diagonal moved, R720/R721 GND vias kept, no
  drcfix lines, plan_drc --all 32 (= fr5m); 19 changed ends vs 517; pair_skew vs 517: 5 of 22 changed, largest TX clock
  lane 0 +0.44 ps.  Accepted.  C (a24s_sg514g, on, p2ctl gen/env, seed 514; PGID 3727394 from 09:47) + sg_c_post.sh
  (pair_skew vs p2ctl, skew/).  After C: snap_geom.patch for install, flag off (coordinator).  fr5n2 takes agent 23's
  join_ends (A3), not snap_geom.
- 09:57-10:0x  515/516 first-pass finishes ended (gates: DRC 0, necks FAIL 3 as expected, pair_skew PASS); necks reruns
  took slots 2 (516, 09:57) and 1 (515, 09:59).  fr5n2 approved: gen_fr5n2 (mk_gen_fr5n2.sh; list 04a773f316fa) =
  runs/a23f_n2s517/gen (45/45) -> a23f_n2s517 adopted as fr5n2 seed 517; plan test a24s_fr5n2 (fr5n2_go.sh, 3737741, 12-13);
  seed 518 -> a24s_n2s518 (r10_seeds_n2.sh) after it.  Queue reordered: fr5n 517/518 tickets 5/6 stopped (3642758/88,
  seedreps 3642773/803) and requeued as 7/8 (3740196/3740236, seedreps 3740219/3740253); fr5n2 gets 5 (a23f_n2s517,
  queued once the plan test is clean) and 6 (a24s_n2s518).  phase2_flags.txt updated (FIX_NECKS, FINISH_SEED, SNAP_GEOM).
- 10:2x-11:0x  515/516 necks reruns done (f_a24s_r10s51x_necks/2_fields): DRC 0, necks PASS, but pair_skew FAIL (loop line
  lane 1 +10.86 ps): fix_necks GAP-opened LOOP1_P's via neck at (87.2,82.0); tune had matched LOOP1_N to the short-cut
  (17.04/17.24 mm; p2ctl walks 19.06/19.06).  Coordinator ruling (a): fix_necks follows the pair_skew walk + before/after check
  (agent 23 patching).  HOLD: tickets 5-8 and the necks2 reruns wait for build/rc3/a24s/fixnecks_v2.ok (hold_fq.sh; tickets
  7/8 chain on started.6); necks_rerun3.sh 3778846/3778861 -> f_a24s_r10s51x_necks2.  Ledger finish rows for 515/516 added.
  fr5n2 plan test a24s_fr5n2 clean (= a23f_fr5n2 0/0; vs fr5n only LOOP0's 2 joined tracks); ticket 5 = a23f_n2s517 queued
  (hold_fq 3796517, seedrep 3796569); seed 518 a24s_n2s518 routing (3799250, 20-21) via fr5n2_seeds_go.sh (3796298), which
  queues ticket 6 when routed.  Route C done (46/46 = A's 22 ends + 2 GND fills; plan_drc 33 = p2ctl; pair_skew max +0.03 ps);
  snap_geom.patch 540f0a4aee6f sent for install flag off.  seedfin S1/S2 running (tickets 3/4 since 10:25/10:30).

## 12:5x (pod agent 24)
- fr5n2 seed 518 routed 12:00 (a24s_n2s518): KiCad 0/0, lanes_same 12/12 vs a24s_fr5n2, REFUSED 659 = plan test, plan_drc 0 (32 KiCad violations, = a23f_n2s517's). convergence rows r11-fr5n2 for a24s_n2s518 and a23f_n2s517 (adopted seed 517). Ticket 6 queued 12:01 with fix_necks 4cc5341072fd (queue log); seedrep_n2s518 relaunched on ticket 6's PID 3867706 (the first one ended at once: hold_fq had exec'd, no PID; its stub report kept as post/f_n2s518.report.premature_1201.txt).
- Ticket 5 (a23f_n2s517) started 12:49 slot 1; necks2 515 started 12:56 slot 2 (its log: fix_necks.py 4cc5341072fd, finish.sh 4ffcc62437f6). 516 necks2, tickets 6, 7, 8 waiting.
- seedfin (S1/S2, done 12:56): byte-identical 1_ends..14_cav; 15_clean/16_fields differ (c56f44cbc455 / 3e39c95b3ed4), boardcmp 24828/24828 0/0, same UUID set: fix_necks builds its targets in KiCad's DRC JSON order (varies run to run), the seeded generator hands UUIDs out in fix order. gates.txt differ only by tree name and run time. Flag off: ends/tune/tp = s514 = fgab_A by boardcmp (0/0), no "seeded" line. pair_skew/thermal/dc/pdn/jitter/power_vias_dc/checks.input ERROR in the trees: tree named fgab_S1 (PAIRS_BY_BOARD key) and build/budget.json (untracked) missing.
- Coordinator 12:5x: agent 23 adds the sort as fix_necks v2e (ungated); after its install rerun seedfin as S3/S4, trees rebuilt, named DroneChirp-TXR inside their folders.
- Prepared: fingen/seed3/finish_seed.patch 1422063e9b15 (seed2's body, header rebased: finish.sh 4ffcc62437f6 -> 4bebee762652; git apply --check OK at 71140ca); mkfgab3.sh (tree fgab_X/DroneChirp-TXR, seed3, budget.json copied; test build 12:56 OK, pair_skew in it measured 26 pairs on S1's 16_fields, then removed); seedfin_job3.sh; seedfin3.sh PGID 3892596 waits for fingen/v2e.go (write it after checking the installed fix_necks md5), then builds S3/S4 and queues tickets 9 (S3 + flag-off) and 10 (S4).
- Pruned fgab_B, fgab_C (~975 MB). fgab_A kept (seedfin3's flag-off compare); fgab_S1/S2 to prune after seedfin3.
- 12:58 queue reorder (the coordinator): S3/S4 ahead of fr5n 517; fr5n 518's finish dropped (agent 23 dropped its S6). seedfin3 relaunched as 3893665 with S3/S4 = tickets 7/8; fr5n 517 requeued as ticket 9 (3893667, slice 14-15, same env), seedrep 3893692; ticket 8 (518) and its seedrep stopped. Order now: 5 (running), 6, [516 necks2 polls slots], 7 S3, 8 S4 (both after v2e.go), 9 fr5n 517. v2e's md5 comes from the coordinator at install.
- 13:15 v2e installed (aee3b05, fix_necks 98c8d74facfd, checked) -> fingen/v2e.go; seedfin3 built fgab_S3/S4/DroneChirp-TXR (tools = main + seed3, fix_necks 98c8d74facfd, budget.json) and queued tickets 7 (S3) and 8 (S4). fnver_watch (3910118) notes each finish's fix_necks version by its clean log's fix order into its post file.
- 13:5x necks2 done: 515 (v2d by order) 4cfbbdece529, 516 (v2e by order) 688a8858a397; gates = s514's but necks (new row PASS); pair_skew PASS, loop line lane 1 -1.11 (first -1.12); 2 of 26 pairs moved <= +0.01 ps. Tables in rc11/fr5m/necks2_cmp/ (gtab_51x, skew_51x_first_vs_necks2, cmp_51x_first_vs_necks2). convergence finish rows added. Reported.
- Ticket 6 (a24s_n2s518) started 13:47 slot 2; ticket 5 in slot 1.
- 13:5x fanout_moves.py tie fix (coordinator): same depth -> nearest the pad, then lower (x, y) (then fewest pads); d8e9242fec2c -> 0db9eb5af7ca (old kept as rc11/fr5m/necks2_cmp/fanout_moves.orig.py). Rerun old/new on all 34 pairs (necks2_cmp/fm_tie/summary.txt): 7 differ, all C289.2: s514 -> 515/516 now 0 moved; pp10/pp11 -> s502, s504, s507, s510, s514 gain the C289.2 row (+1, low-noise) because pp's chain had only the far via (the router's 0.15 mm B.Cu stub to the nearer via (50.4,89.1) is on the routed boards); 515/516 (all passes) unchanged at 10. So s514 = fr5m = 10 (1 low-noise) under the fixed tool. List of order dependencies: a24s/order_deps.txt.
- 14:0x pruned fgab_S1, fgab_S2 (~1 GB; seedfin.txt keeps the result). fgab_A kept for seedfin3's flag-off compare.
- 14:5x ticket 5 (a23f_n2s517) finished 14:50 (v2e by order): pair_skew FAIL on the lane row's eps-corner range [0.1, 5.4] (nominal 0.03; corners -5.43..+4.33; s514 -4.73..+4.51 -> [0.3, 4.7]); recommended a tune lane target at the corner range's centre (+0.55 ps lane 0 here). R720/R721 on it: track + via each + 2 spokes, fix_necks untouched. Convergence row r11-fr5n2 finish. S3 (ticket 7) started 14:52 slot 1.

## 15:4x lane-tune patch (the coordinator: LANE_FINE, then T2 = DRONECHIRP_LANE_IN2_MM)
- lane_fine.patch b0dba1ec8660 (tune.py e4ae8d5f9f73 -> d815c7d4e2c2): Test 1 identity PASS (s514 2_kelvin, seeded retune, genb vs genn flag off: b5a9c4efcc17 both); Test 3 PASS (s514 flag on: lane 0.38 -> 0.49 ps, corners [0.3, 4.7] -> [0.4, 4.6]; skewcmp vs off: 0 of 26 pairs' skew moved; only TX0/TX1 legs +1.63/+1.52 ps each, both legs equal).  rc11/lanefine/lf_tests.sh, out/.
- lane_tune.patch 07fd243ed228 (tune.py e4ae8d5f9f73 -> cba7919ba6ad; fr5n2's c3dda96e48fc -> a213a08c4d3e): LANE_FINE + DRONECHIRP_LANE_IN2_MM (T2).  git apply --check OK at 6bdd3ba.
- T2 dry run on f_a23f_n2s517/2_kelvin (probe/n2_in2only.log): 3 TX0 F.Cu trombones recognised and taken out, P -23.583 / N -23.583 mm, straights restored (P one 11.973 mm track); 4 coupled In2 bumps, +6.000 mm a leg (room 7.10): east 0.845 at KiCad (45.80, 55.15), east 0.845 (45.80, 53.15), west 0.710 (45.30, 49.79), west 0.600 (45.30, 47.79); In3 under them R_GA 0.85, SNS_CML 0.69, +2V8_GNSS 0.58, SZG_SDA 0.48 mm.
- Ticket 9 = the combined re-finish (both flags, IN2 6.0): runs/a24s_n2s517t2 (a23f_n2s517 + lane_tune.patch), slice 18-19, unseeded; seedrep -> post/f_n2s517t2.report.txt.  Ticket 10 (fr5n 517) behind it.
- lf_tests2.sh (after lf_tests): both-flags-off identity on s514 and fr5n2 517 tune steps, then n2_t2 (T2 + FINE tune-step preview).
- 16:1x lf_tests/lf_tests2 done: identity with both flags off byte-identical on s514 (b5a9c4efcc17) and fr5n2 517 (= n2_off f0a51912d070); n2_off reproduces f_a23f_n2s517's 3_tune (0.0 [0.1, 5.4] FAIL); n2_on (LANE_FINE only) 0.56 [0.4, 4.9] PASS (worst corner 4.89); n2_t2 (both, IN2 6.0) 0.33 [0.2, 2.7] PASS, half-spread 2.70 = agent 23's model; re-laid trombones 3.90 + 3.90 + 0.72 deep (+15.96 mm a leg vs 23.58 removed); skewcmp vs n2_off: TX0 skew +0.01, every other pair 0.00.
- 16:07 ticket 6 (a24s_n2s518) ended: 16_fields a10ba6b8fadd; lane row as 517 (0.03 [0.1, 5.4] FAIL); gates = f_a23f_n2s517's; v2e; R720/R721 = 517's; ledger row added.  Ticket 8 (S4) started 16:07 in slot 2; ticket 9 waits for a slot (S3 in slot 1).
- 18:04 seedfin3 done: S3 = S4 byte-identical 1_ends..16_fields (256fbc43ac77), FIXED order same (v2e), pair_skew measured PASS, gates differ by path and run time only; flag off = s514 = fgab_A (0/0).  finish_seed.patch 1422063e9b15 sent for install (apply --check OK at 1c9acc2).  fgab_S3/S4/A pruned (keep_S3S4/ kept).
- 17:28 ticket 9 started (slot 1); its 3_tune = the preview ([0.2, 2.7]).  18:04 ticket 10 (fr5n 517) started (slot 2).  Test 2 report: lanefine/cmp/t2report.sh when post/f_n2s517t2.report.txt lands; then tell agent 23 the folder finish/f_a24s_n2s517t2.
- 18:2x R1/R2 prepared, not queued (the coordinator: wait for the lane_tune install): runs/a24s_n2s517r1 (from a23f_n2s517) and runs/a24s_n2s518r2 (from a24s_n2s518), each gen = gen_fr5n2 file by file but tune.py a213a08c4d3e (gen_fr5n2's c3dda96e48fc + lane_tune.patch; the same changed lines as main's e4ae8d5f9f73 -> cba7919ba6ad); routed boards identical to their sources.  Queue with lanefine/q_rel.sh TICKET RUN SLICE (checks finish.sh 4bebee762652 + seed launcher, gen/tune.py cba7919ba6ad installed, the run gen file by file; then fq_run + seedrep).
- lf_tests3 (18:17): main's patched tune.py cba7919ba6ad dropped into fr5n2's gen (no TROM_RESERVE) on 517's tune step: corners [0.2, 2.7] too, but the re-laid trombones differ: 4.52 deep (+8.69) + 3.81 deep (+7.27) -- the 4.52 mm west trombone TROM_RESERVE exists to prevent.  So R1/R2 use a213a08c4d3e (with TROM_RESERVE), as ticket 9 did.
- 18:2x relgen/ prepared (the coordinator: the release gen = fr5n2's gen in main, not applied): MANIFEST.txt (9 files from runs/a24s_n2s517r1/gen; main keeps project.py, tidy.py), files/gen + files.md5, install.sh (coordinator's, by mv), check_relgen.sh (FAIL on today's main, PASS on a simulated install), idtest.sh (plan test from main gen vs a24s_fr5n2), lanefine/q_rel.sh.new, release/release_hug.sh.new.  mc127: f_a23f_n2s517/16_fields at min_connection 0.127 -> KiCad DRC 0 violations, 0 unconnected.
- 20:00 ticket 9 (Test 2: T2 + LANE_FINE re-finish of fr5n2 517, unseeded) ended 19:52 -> finish/f_a24s_n2s517t2/16_fields 806c6b682912: pair_skew PASS (0.33 ps, corners [0.2, 2.7]); every other gate status = f_a23f_n2s517's; drc 0, necks PASS; skewcmp 1 of 26 (TX0 +0.01). Report rc11/lanefine/cmp/t2report.txt. One +2V5_CML pair via fewer (power_vias 78 vs 77): 12_fix found no spot after 6_pll's widen_net widened +3V3_RF 0.5 -> 1.0 beside TX1's trimmed trombone; 6_pll also differs far from the lanes (unseeded widen_net order, seeded.py's documented case), so R1 (seeded) is the board of record. Agent 23 told the folder; its S6 is running on it. Ledger row added.
- 20:20 ticket 10 (fr5n 517) ended 20:18 -> f_a24s_r10s517/16_fields c6878b2f84a2; gates = f_a23f_n2s517's statuses; R720.2/R721.2 on 2 spokes only (fr5n's plan has no GND fan-out via there; stubs deleted by 15_clean as dangling); fr5n2 has the vias. Ledger row. idtest a24s_relgen_pt running (PGID 4096397) since 20:02; q_rel.sh / release_hug.sh installed by mv (21cd342c93cb / c00ffb3c4205).
- 20:5x idtest a24s_relgen_pt CLEAN (main's gen after e158d18 = a24s_fr5n2: REFUSED 659 lines identical, lane lines 15 identical, kicad_rails 0/81 same, plan_drc identical, rails and planned boards boardcmp 0/0; plan_gates text differs only by the placement's path and bans.npz's zip timestamps). R1 queued: ticket 11 (a24s_n2s517r1, slot 1, 18-19, PGID 4115048, seeded, LANE_FINE/IN2 6.0), seedrep 4115215; R2: ticket 12 (a24s_n2s518r2, slot 2, 20-21, PGID 4115558), seedrep 4115612. q_rel.sh 75dc89370557 (PID lookup via the queue log: fq_run execs on a free slot).
- 23:45 R1 (ticket 11, seeded, release gen) ended 23:43 -> finish/f_a24s_n2s517r1/16_fields 70758afa0a0c: pair_skew PASS [0.2, 2.7]; statuses = t2's; vs 517 only pair_skew differs; power_vias 77 (pair via back); nets vs t2 4 (widen_net order), vs 517 8; clock nets none. Reports lanefine/cmp/r1_vs_t2.txt, r1_vs_517.txt. Agent 23 told (s6r1.sh armed). R2 (ticket 12) ended; relrep writing r2_vs_518 / r2_vs_r1.
- 23:46 R2 (ticket 12) ended -> f_a24s_n2s518r2/16_fields 8b5530188959: pair_skew PASS [0.2, 2.7]; vs 518 only pair_skew differs; vs R1 all statuses equal. Reports cmp/r2_vs_518.txt, r2_vs_r1.txt. Ledger row. Finish queue empty; release_hug.sh dry run waits for S6 on R1 (agent 23).
- 00:0x (12-18) release_hug.sh rehearsal on R1 (the coordinator's leave): release_dry/r1_rehearsal/, DATE 2026-12-17, GATES=0 + gates.sh under tag rc3_rel_r1_rehearsal: in 70758afa0a0c -> out a47cd98c0a6c (copper_same 0) -> hw 0128cd8efc49; min_connection 0.127 in out/ and hw/; KiCad DRC in/ 0/0, out/ 0/0; plan_drc 0; verify/check/STAMPS OK; silk 18/18 labels, 452 refs, SILK_FARPAD in effect (J406 pins far face, pad side); gates on hw: statuses = R1's but anchor FAIL (hug's 5 mm move; ruling reads it un-hugged) and sheet PASS.

## 00:4x (2026-12-18) install-stage rehearsal (the coordinator: HANDOFF 3.8 with its parts of 6 and 7), rc11/install_reh/
- Scratch: base/ = git archive 42b8c83 (+ main's top-level build files < 5 MB and doc_check's four build inputs, copied);
  pa/ = base + patch (a); pb/ = pa + (b); inst/DroneChirp-TXR = pb + (c) + the board, inst/DroneChirp-ECP5 = ECP5's
  parity files (rsync, read only on the source).  No symlinks; GIT_CEILING_DIRECTORIES above every tree.
- patches/: a_rev_readers.patch fccfe915 (12 files; gen/rev.py gains DEFAULT and REV, `python3 gen/rev.py` prints it),
  b_rev_flip.patch 119feb51 (gen/rev.py DEFAULT "rc3"), c_install_sheet.patch 2fa9a9d8 (RC3 sheet 140 x 235 at (25, 15),
  date = the release DATE; HARDWARE_BOARD "RC3").  apply_test/: a, b, c by git apply on a fresh HEAD extract = the trees.
- Identity matrix (idall.sh, idrun.sh, moddump.py, idcmp.py -> id/VERDICT.txt).  Install: irun.sh, inst_runs.sh -> runs/.
- Variant A (pcb, pro, dru, checks/ only): pcb_check FAIL, 299 parity items (hardware/'s schematic is RC2.1's).
  Variant B (+ frozen_hw_rc3_11's six .kicad_sch and checks/erc.json): pcb_check 0 items PASS.
- Network stubbed in the scratch copy only: tools/jlc_api.py _post/_post_body (cost_estimate's jlc_api.by_code) and
  mfg/footprint_check.py svgs (EasyEDA land drawings); caches copied from main, any age; calls logged to inst/netlog.txt.
- 00:5x results: identity matrix id2/VERDICT.txt all 8 IDENTICAL (base/pa/pb x unset/rc3/rc21/empty; heater_tj_plate's
  hard-coded ~/pcbs/DroneChirp-TXR found and fixed in (a)).  (d) d_doc_rc21_claims.patch 88054add (identity under
  unset/rc21).  Install C: pcb_check 0 items, doc_check 0 stale, net_check 170/170 (KICAD_SHARE needed with AppRunG),
  parity PASS after the scratch push.  Blockers: launch_check (G1_D in2, ruled accepted, no release mechanism),
  pin_audit (6 RC3 parts without tables), 3 stale proofs (label_check, pair_skew re-proved; launch_check's control
  fails).  make_release rc 0 with both off in scratch; cost $1906-2051 with 14 codes unpriced.  INSTALL_COMMANDS.txt.
  base/pa/pb/pd pruned; inst/ kept (942 MB).
- 00:5x-01:2x (12-18) the coordinator's (g)/(e)/(f)/(h) task, scratch rc11/install_reh2/ (git archive 3c9de0e, then
  6db4c68's files; R1's board variant C; ECP5 archive 45ae469 + harness.json).  RC2.1 tag: annotated, 3e680e4, its
  hardware/ = HEAD's (53232b995404), mfg/release too: step 1 is a check.  (e) e_pin_audit_tables.patch 47c7e2c8
  (TPS2553 IN on ROC by ruling; P1-P4 FAIL as planted; RC2.1 output identical) INSTALLED by the coordinator as 6db4c68.
  (g) g_launch_accepted.patch ee015013: BI.ACCEPTED (RC3 only) + launch_check accepted_entry (main mode only); frame =
  board file in board_frame's design frame.  Tests (g_tests.sh, pgid 15829): G1 rc 0 ACCEPTED; G0 = G1e identical;
  G2 max 38, G3 G0_D copy, G3b moved: FAIL; ECP5 main and --in2 byte-identical.  (h) h_footprint_ua.patch f4b1b707
  (shared; offline header capture).  (f) f_rc3_release_docs.patch def3593e (release_blockers RC3: 1 blocker, 8
  limits incl. lane 0 PLACEHOLDER, 5 changes; DETAILS 9 edits, BRINGUP 1; doc_check 0 stale).  b, c, d re-checked on
  6db4c68 (md5s unchanged); series b-h reproduces scratch.  Parity PASS after scratch push.  gate_proofs (pgid 18114)
  for label_check, launch_check, pair_skew, pin_audit.  install_reh/patches holds b-h + MD5SUMS;
  INSTALL_COMMANDS.txt refreshed (old kept as INSTALL_COMMANDS_c4800774.txt).
- 01:23-01:27 gate_proofs in install_reh2/gp (pgid 18114, then 20550): label_check, launch_check (control exit 0,
  G1_D ACCEPTED), pair_skew, pin_audit, then doc_check (its config changed by c and d): 0 of 8 gates without a valid
  proof.  gate_proofs.json/.txt: with the four cfc92144/68b77621 (runs/gp4_*); with doc_check a7aa60e7/6a8985c8
  (runs/gp5_*).  INSTALL_COMMANDS.txt a62102237a59.  Nothing of mine running.  install_reh2 782 MB (tree, ECP5 copy,
  e_test, series, r1_gerbers): the coordinator's to prune with install_reh/inst.
- 01:30-01:50 (12-18) the coordinator's rulings: Changes heading kept; doc_check re-prove confirmed; (g), (h) being
  installed by the coordinator.  (h2) h2_fetch_ua.patch 9155503e (tools/fetch_datasheets.py, sim/filters_lb.py: the
  generic UA; ECP5 copies = ours; offline capture 3 requests, 0 identifying, 6db4c68's 3 of 3).  INSTALL_COMMANDS
  5d2fd1d3f75e: h2 in, skip-if-installed loop (rehearsed g, h first then b c d f h2 = scratch), doc_check confirmed.
  Heater gains (scratch install_reh2/heat/): inputs differ 9e -> 10f14_q2 (Q501 14.6 mm + 90 deg, R543 2.0, R544 1.5,
  U505 0.75, U508 1.70 mm; R1's bridges; 41 critical parts and outline identical; netlist irrelevant).  r9e re-run
  reproduces 6db4c68's layout + both RC3 headers byte-identical.  q2 (10f14_q2 + R1 bridges): Kp 240.9/310.1/373.6/
  286.1 (was 271.2/312.7/375.6/301.1), Ti 118.2/99.9/99.0/129.1, Ki 2.037/3.104/3.775/2.216; overshoot +0.02/+0.05/
  +0.59 (was +0.02/+0.04/+0.56).  Both RC3 headers change; RC2.1's don't.  firmware make unit: 0 failures with new,
  old, and old gains on the new plant.  Loop 1 now saturates at a further 10 C drop in prop wash (Q501's move).
- 01:50-02:10 (12-18) (i) i_heater_gains_q2.patch 63c3860a5409 against dc53346 (scratch install_reh2/i): heater_design
  RC3 constants -> 10f14_q2 + build/thermal_bridges_rc3_r1.json (tracked copy of R1's gate bridges; pb12's were
  untracked and gitignored, so main's rc3 check-gen fails on a fresh clone) + a stop when a named bridges file is
  missing; build/thermal_layout_rc3_q2.json; both RC3 headers (= the accepted scratch q2 run); .gitignore negations;
  THERMAL.md and firmware/README.md gain sentences.  check-gen PASS (no pb12 file), make unit 21156/0, RC2.1 headers
  identical, parity PASS (heater_design forked; headers, build/, .gitignore not compared), doc_check 0 stale.
  (f) re-based: f_rc3_release_docs.patch 2810ffeceb51 (DETAILS 130/132/267 on R1's gates and gains; loop 1 limit in
  release_blockers: 1/9/5).  Series b c d i f on dc53346 = scratch.  INSTALL_COMMANDS 87c6aff75518.
  Campaign (camp/, pgid 31476, 22 gate runs, ~0.1 core-h): 9e check reproduces THERMAL 16 exactly; R1 rows -20..40:
  2.07 2.07 1.97 1.49 0.93 0.82 1.66 ps, all pass; calibration sweep at -20/35: 2.07 (30.6 below) .. 0.81 (60): no
  32 C rule needed.  Group 1 at most 1.96 W in the rows (no cap).  R1 grid in camp/in/cu_grid_r1.json.

## 09:2x (2026-12-18) E1: the ECP5's rp18 in scratch (the coordinator's ticket; nothing in the ECP5's hardware/, nothing committed)
- Tree: a24s/e1/DroneChirp-ECP5 = `git archive` of the ECP5 at a7b11fa (clean), plus untracked inputs copied, no symlinks:
  - 274 top-level build/ files under 5 MB, build/frozen_hw_rp17 and build/thermal_t1;
  - datasheets/txt and the pinout CSV;
  - gen/vendored's 3 gitignored models (vendor data, docs/VENDOR_DATA.md) and tools/jlc_cache.json.
- rp17 snapshot: e1/rp17/ (hardware/, the .lpf, fpga_pins.json).
- Runner: e1/e1_gen.sh (fpga, lpf, library, schematic, project, sch_check; DRONECHIRP_DATE=2026-12-01 = rp17's title-block date; kicad-cli via AppRunG).
  - Run 1, PGID 114655: library.py stopped on the 3 missing models.
  - Run 2, PGID 115061: all 6 steps rc 0.
  - Logs: e1/logs/.
- rp18 = build/frozen_hw_rp18 in the scratch tree (netlist md5 0da37bf3).
  - Against rp17 (282cd7d1), by netlist_freeze and netlist_same: 1411 parts, 1118 nets and 4611 pins on nets, all unchanged; 1 difference, J101's value +4 -> +6 dBm.
  - Sheets: 11 of 12 byte-identical; signal.kicad_sch has 3 changed lines (J101's value, the REF IN note, LOOP_NOTE).
  - .lpf: one line, ref_mon_p 10 -> 125 MHz. fpga_pins.json, .kicad_pro and .kicad_dru are identical.
- Checks, rp18 against the rp17 base:
  - ERC 0 on 12 sheets (rp17 0);
  - pin_audit PASS, 858/77/53/0/0 rows, 0 FAIL, 16 DNP variants (same as rp17);
  - net_check 273/273 paths, 0 problems (same);
  - doc_check 67 claims, 333 matches, 0 stale (same).
- Reproduction: e939ace's 4 gen files on a7b11fa reproduce rp17's 11 sub-sheets byte for byte (old/ pruned; e1/logs/old_gen_repro.txt).
- The pod HANDOFF section 4's "REF_MON's filter tuned to 125 MHz" is the .lpf constraint, not a filter. The REF_MON parts are unchanged (R182 0 ohm, C1425/6 100 nF) and 19.c says so.
- Silk: J101's +6 line reaches the board only through gen/board.py's silk pass. rp17's labels.json: 0 of 36 jack lines printed.

## 09:3x-10:0x (2026-12-18) H1 (prune dry run) and E2 (the ECP5's 1.2 ohm strings), the coordinator's tickets
- **H1** (a24s/h1/; nothing deleted). Summary sent to the coordinator 09:4x.
  - 578 trees, 31.53 GB. 152 kept whole (15.54 GB); 426 pruned to their record, 354 of them touched.
  - 11.29 GB freed (11.53 GB on disk) in 10,365 paths (prune_list.txt: bytes, type d/f/l, path). 742 are symlinks into main: remove without a trailing slash.
  - 0 symlinks into dropped paths (15,080 checked), 0 processes inside the trees, 0 hard links.
  - Re-run h1_scan.py then h1_plan.py before deleting.
- **E2** (a24s/e2/; runs e2_run.sh, PGID 137606, and e2b_run.sh, PGID 138510, both ended; the controls all reproduce).
  - Controls:
    - gains --check on the committed tap4 layouts: up to date;
    - gate_1r5 = T2's ecp5_frozen2 to the last digit;
    - headroom 1r5 rows = S6's (0 differing lines);
    - window on pl_t1 with the 1ffbcd0 SMA slot = T1/T2's 26.1-61.5 C and 57.0 C. Today's slot gives +1.4 C.
  - On the frozen placement (hardware/placement.json 3b6e701f), 1.5 ohm -> 1.2 ohm:
    - gate PASS for both: P2f 3.47 -> 3.55 ps of 4.6; Ls 0.0146 -> 0.0152 dB of 0.030;
    - P1 6.39 -> 7.06 ps (budget 7.0: over, 101 %); P2 7.02 -> 7.43 (6.8; already over); P3 4.80 -> 4.76; P4 1.22 -> 1.28 (1.5); LM 0.0056 -> 0.0059;
    - Tj steady 108.6 -> 116.4 C and fault 124.3 -> 136.0 C (125/150); fault margin 25.7 -> 14.0 C;
    - low-corner ceiling 2.29 -> 2.67 W a group (0.589 A at 4.51 V; 2.72 W with a raised ladder);
    - cold end D_max 58.4 -> 64.5 C (the +55 C rule's margin 3.4 -> 9.5 C), the 9 W total binding above about 2.67 W;
    - power budget unchanged (the firmware's 9 W cap; +5V_HEAT 2.00 A max).
  - Recommendation: do not adopt. rp18 stays E1's (0da37bf3).
  - Gains re-derived on the frozen placement (both strings; scratch headers in e2/DroneChirp-ECP5/firmware, the tap4 originals in e2/tap4/): 1.5 ohm Kp 719.3/773.6/628.5/628.6 -> 877.6/420.7/646.9/673.1 mW/C, Ti 60.4/49.4/56.7/58.1 -> 46.6/88.1/53.9/55.0 s. Loop 2's sensor is 11.1 mm from its nearest heater.
  - The ECP5's layout file doesn't record its environment, so the check fails without T2's (the gap (i) closed on the pod): proposed as a separate gains patch.

## 10:0x-10:3x (2026-12-18) E3: the ECP5's two patches in scratch (e3/; nothing in ~/pcbs/DroneChirp-ECP5, nothing committed)
- (a) e3/patches/e3a_rp18_freeze.patch (md5 d72a0302...): build/frozen_hw_rp18 (186 files: 12 sheets, project, checks/
  erc+netlist+roles, netlist.net + lib/ as netlist_freeze frames it, README.txt, rp18_vs_rp17.txt, netlist_same_full.txt,
  pin_audit/net_check/doc_check outs), .gitignore exceptions (vendor 3D models stay out), the .lpf at 125 MHz,
  gateware/tools/lpf_compare.py's FREQUENCY check, two stale gateware comments, rp18 lines in README, RECOVERY,
  HANDOFF, HANDOFF_ROUTING 19.c, LAYOUT, route_rework.sh's and rails_gate.sh's defaults.
  - Six steps with DRONECHIRP_DATE=2026-12-18 (e3/a/gen.sh, all rc 0); netlist md5 4eb4cbd7, netlist_same vs 0da37bf3
    IDENTICAL (dates only); ERC 0 / 12; pin_audit 858/77/53/0/0 0 FAIL 16 DNP; net_check 1411/1118/273 of 273/0;
    doc_check 67/6/333/0 stale: all E1's.
  - The gateware build does not read gateware/dronechirp_ecp5.lpf: LiteX writes its own from soc.py, whose
    add_period_constraint is 125 MHz (e939ace, 12-01 22:03); LiteX generation only (e3/a/gw_gen.sh) gives
    FREQUENCY PORT "ref_mon" 125.0 MHz. The committed build (12-01 20:07) is at 10 MHz: lpf_compare now FAILs it until rebuilt.
  - The placement holds all 1,411 rp18 parts (R182 from rp17's step 10).
- (b) e3/b/patches/e3b_heater_gains_frozen.patch (md5 6faa7792...): tracked frozen layouts (env recorded by
  sim/thermal_layout.py --json), the bridges copy, heater_design's solve_env (apply or stop) and --make-layout,
  headers regenerated (= E2's), test_heater.c's floor expectation, THERMAL.md 11 and firmware/README gain text.
  - Fresh 9c4701d (+ build/pll_loop.json from sim/pll_loop.py, no THERMAL_/DRONECHIRP_ vars): check-gen 2 (the untracked
    1r2 layout); with the patch: check-gen 0, tests 15,806 + 13,445 checks 0 failures both strings (e3/b/logs/fresh_*).
  - Guards (fresh copy, x=$? first; run_fresh.sh's own guard rc lines read $(date)'s status and are void): T2's own
    env with the la8 path 0; bridges file missing 1; c4s1's bridges 1; IN4 0.5, LAYERS 6, BODY8 set, another placement 1.
  - Both patches apply to 9c4701d in either order; parity_check PASS, 0 shared files differ, identical to the base's;
    every touched common file forked (RECOVERY home=ECP5). Verification copies removed; patches and logs kept.
  - Tests: base 15,804 + 13,443 (rp13) checks, 0 failures, both strings; patched 15,806 + 13,445, 0 failures, both.
  - The first patched run failed t_ready_to_map (hot day: loops 1 and 2 at 42 and 28 mW, under HEATER_FLOOR_MW 50):
    the test now takes its expectation from the model's powers against config.h's floor and limit.

## 10:4x-11:0x (2026-12-18) cleanup; E4 and E5 (e45/; ECP5 4d3cd1d in scratch, base tree d9879763; nothing committed)
- Cleanup (the coordinator's OK): removed e1/DroneChirp-ECP5, e1/rp17, e2/DroneChirp-ECP5, e3/a/DroneChirp-ECP5,
  e3/b/DroneChirp-ECP5 (plain copies); kept patches, logs, READMEs, result JSONs (rp18 netlist 0da37bf3 and compares
  to e1/results, heater_params.h + thermal_model.h to e2/results). du 2,331 -> 25 MB: 2,306 MB freed.
- E4: tools/route_kicad_pieces.py (forked, tools/route_*): e45/patches/e4_route_kicad_pieces.patch, md5 7725d132.
  - hardware/'s board is NOT rp17: it is c3 seed 1 of 2026-11-26 00:12 (6 layers, 1,322 parts, 1,063 pad nets),
    unchanged since 2115bb0; hardware/'s netlist and project files are rp17's (12-01). 2115bb0's netlist already had
    24 more parts / 39 more nets (the loopback parts); rp17 1,411 / 1,118.
  - c3s1 with its run's rules (build/campaign/c3/s1): 1,063 nets (844 with 2+ pads); 102 in pieces, 171 links; the
    router's route_report: the same 102 nets, 101 with the same links; GND 8 (KiCad, fills joined) vs 155 (the
    router's groups-1 without the fill). = build/drc_c3s1.log's 171.
  - la12q_v6h (an rp17 board, 1,411 parts, the frozen placement): 1,118 nets (866 with 2+); KiCad 217 / 499, router 417
    / 946 (taken before the refill's tidy, which joined 30 and removed 1,634).
  - Guards rc 1: empty board, kicad-cli with no report (/bin/true), --refill with no rules, no unconnected list,
    unconnected ignored, a link naming no board net. First la12q run failed on Net-(U405-NR{slash}SS): the DRC prints
    names unescaped; fixed (_aliases).
- E5 (running 11:02, PGID 159221): gen/tidy.py with DRONECHIRP_TIDY_DEDUP/JOIN/GUARD (all default off),
  tools/route_drc_gate.py (rule 25), route_gates.sh runs it on pcb_check's drc.json. Fixed input: la12_sv30's
  trial.kicad_pcb (md5 040055fa, the router's output in a --planned trial on the frozen placement, unfilled, untidied),
  with la12r_f4's .kicad_pro and the common .kicad_dru; sv30tw = the same with 24 twin vias seeded.
- 11:5x E4 and E5 done; nothing in ~/pcbs/DroneChirp-ECP5, nothing committed; 0 RUNNING in the ledger.
  - KiCad's DRC lists at most 499 unconnected items (and 499 clearance, 199 of any other kind): la12q_v6h and every
    E5 board hit it, so the first la12q comparison (217 nets / 499 links) was a truncated list. route_kicad_pieces now
    reads KiCad's ratsnest too (KiCad's Python; it must equal the DRC's count when the DRC is under its limit) and,
    at the limit, counts each net from KiCad's connectivity (zone islands as one piece; the rest reported).
  - e4_route_kicad_pieces.patch md5 3759b3fd (tools/route_kicad_pieces.py, new, forked). c3s1 (hardware/):
    1,063 nets, 102 in pieces, 171 links = ratsnest 171 = build/drc_c3s1.log; the router: the same 102 nets, 101 with
    the same links, GND 8 vs 155 (fills). la12q_v6h: 1,118 nets, 420 in pieces, 765 by net, ratsnest 770; the router
    417 / 946: 410 equal, 3 only KiCad (+2V5_AUX, GNSS_EN, ISNS_HEAT), 7 differ (fills, the refill's tidy: joins on
    SWCLK and U103-Q2_N, splits on FF_NTC_A_N, WDT_EN, GNSS_EN, +2V5_AUX; ISNS_HEAT's pour under the project's fill).
    Guards rc 1 (9 cases incl. no ratsnest, ratsnest disagrees, capped sum over the ratsnest).
  - e5_tidy_fixes_drc_gate.patch md5 875486e6 (gen/tidy.py, tools/route_drc_gate.py new, tools/route_gates.sh).
    Identity, flags off: base = base2 = off f08a2787 (sv30), tw_base = tw_off c7ed1e26 (sv30tw), q_base = q_off
    25218aa5 (la12q_v6h); tidy's log lines identical too.
    Flags on: twins 24 of 24 kept one (today's tidy 0 of 24); near-miss joins 16, longest 0.444 mm (today's 154,
    longest 7.97 mm, 145 over 0.45, 118 of them GND); DRC new items vs the input 0 (sv30, sv30tw, la12q), today's
    tidy adds 40 on sv30 (14 shorts, 15 crossings, 11 clearance, GND joins across G1_*/G0_*); absolute counts are the
    inputs' own (sv30 4 pad-to-pad +1V2/GND clearance under the BGA; la12q 6, GND tracks at U405/U406.7 and U1202.16).
    Pieces: la12q on vs base 0 nets worse (764 -> 763 by net); sv30 310 vs 316 nets in pieces, every net but GND no
    worse (8 better), GND 963 -> 991 links: the long joins not made (this snapshot has no GND planes).
  - Pruned e45/: the two ECP5 trees and the pod's parity copy, 963 MB (1,173 -> 210 MB); kept patches, logs, inputs,
    the tidy outputs (e5/out, md5s above), scripts.

## 12:1x (2026-12-18) E6: the walled-set negotiate trial on REF_MON_P/N, OUT3_N, DLY_OUT (the coordinator's ticket)
- Ask: does the walled-set stage (the pod's gen/negotiate.py, E1 item 4) close REF_MON_P/N, Net-(U104-OUT3_N) and
  DLY_OUT_P/N on rp18's frozen placement? Measure with route_kicad_pieces / route_drc_gate against a base run on the
  same seed and settings. No gen/ change unless needed (then gated, off by default, identity-tested). <= 8 cores of
  trials, nice 19, ionice -c3, cores_ok, AppRunG for kicad-cli, stop and report if a trial would exceed 6 h.
- First finding (12:0x-12:1x, from the records, before any run): the four nets are not open on the frozen placement.
  - 16-4 and 17-8 (HANDOFF_AUDIT) are from the la9/la10 placements, before 18.0 step 3's planned lanes.
  - gen/lanes.json v11 lays OUT3, REF_MON and DLY_OUT as coupled In2/In5 lanes before the router; neither negotiate
    rips planned copper. la12q_v6h (rp17, frozen placement): "20 planned lanes laid, 0 refused", lane gate 26 nets
    0 in pieces; KiCad (E4/E5 counts): all five legs whole on q_in/q_base/q_on; on sv30 the router's raw snapshot
    has OUT3_N in 2 pieces, whole after tidy (base and on); tw_base REF_MON_N 2 pieces (the twin-via bug, fixed in E5).
- Tree: e6/DroneChirp-ECP5 = git archive of ECP5 f80f09c + 289 top-level build/ files under 5 MB + gen/vendored's 3
  models; 0 symlinks (e6/setup.sh). placement 3b6e701f, rp18 netlist 4eb4cbd7, lanes c11db8b7, in4_plan_v6 113face6.
- Runs (e6/run_build.sh; step-4 settings of HANDOFF_ROUTING 19.9: campaign8's environment + RAILS_PLANNED=1 +
  in4_plan_v6, HW rp18, REPAIR_S 600, pad vias 1; no waiter, so no kicad-cli outside AppRunG):
  - e6_plan, PGID 184272: --planned, TRIAL=NONE (lanes, rails, planned copper), taskset 24-27.
  - e6_base_s4, PGID 184348: the full route, seed 4, no stage, first.kicad_pcb kept, taskset 20-23.
- 12:47 e6_plan ENDED rc 0 (1979 s); board md5 995646f7. Router-side counts equal la12q_v6h's (rp17): 9359 tracks,
  3193 vias, 417 nets the router has in pieces; "20 planned lanes laid, 0 refused"; the OUT3, REF_MON, DLY_OUT lane
  lines identical to la12q_v6h's (centrelines 60.3 / 106.6 / 56.5 mm).
  - measure.sh (PGID 198867, 12:49-12:50): route_kicad_pieces rc 0: 1,118 nets (866 with 2+), 418 in pieces, 761
    links by net, ratsnest 766 (capped DRC). four.py rc 0: REF_MON_P/N, OUT3_P/N, DLY_OUT_P/N all WHOLE (pads 3/3/2/
    2/3/3; 54/59/28/35/20/19 copper items). route_drc_gate rc 1: 6 clearance, the same GND tracks at U405/U406.7 and
    U1202.16 as la12q_v6h (E5: the router input's own).
- 13:42 e6_base_s4 ENDED rc 0 (5307 s: first pass 41 min, ECP5 negotiate 147 -> 114 in 1963 s, 11 rounds, then repair
  110). Board md5 0c7fe457 (first.kicad_pcb a4d0ef69, neg.kicad_pcb bebbc3e5).
  - measure.sh (PGID 214203, 13:44-13:46): route_kicad_pieces rc 0: 1,118 nets, 109 in pieces, 165 links = ratsnest
    165 (DRC under its limit); the router agrees on 108 (GND 22 vs 198: fills; D401-A1 only the router's).
    four.py rc 0: all six legs WHOLE (the same copper counts as the planned board). route_drc_gate rc 1: the same 6
    clearance items as the planned board, 0 added by the route.
  - Against the planned board: 314 nets closed; 8 nets with more links, 5 of them whole there (DREF_DECL, MUX_SS,
    PHY_RX_CTL, SM_VT, Net-(U412-AIN3)): local-stage copper ripped as victims in the ECP5's negotiate and not re-laid.
  - Leftovers (walls.py): 12 rails/GND nets (53 links), 97 others (112); negotiate called 89 of the 109 HARD (walled
    by hard copper alone or out of its soft budget, not retried); 7 whole in negotiate, in pieces at the end; 13 not
    rippable. Small mutual sets: U412-AIN3/CML_SNS_A, PHY_RX_CTL/ETH_RXD1/ETH_RXD2, SM_VT/R523-Pad1/THERM_N,
    DREF_DECL/C501-Pad1, PPS_F9P/SPI_SCK/SPI_MOSI/F9PA_READY, REF_FILTA/C515-Pad1/R537-Pad1, PWR_ST/MUX_SS.
- Conclusion: the walled-set stage has nothing to close on the four nets (they are planned lanes, whole before the
  router and after the route; neither negotiate can take planned copper or fast/pair nets). No stage run (it would be
  identical by construction: a run that measures nothing), no gen/ change, no patch. 16-4 / 17-8 are stale since the
  lanes; REF_MON's open item on the frozen placement is its In4 reference (19.9 item 3, la12q_v6h lane_ref 92 cuts).
- Pruned e6/DroneChirp-ECP5 (274 MB; e6/setup.sh rebuilds it). Kept e6/runs (113 MB with logs), scripts. Ledger:
  0 RUNNING. ECP5 untouched (HEAD now f905d1d, the coordinator's jlc_api change; its tree clean).

## 13:5x (2026-12-18) E8: step 5, the rp18 route campaign (seeds 4, 5, 6) and its rework (the coordinator's ticket)
- Tree: e8/DroneChirp-ECP5 = git archive of ECP5 89b6300 + the same untracked inputs as E6 (e8/setup.sh), 0 symlinks.
  gen/ is identical to f80f09c (89b6300 changed docs, jlc_api, campaign8's HW default, rework's comment), so E6's
  planned board (e6/runs/e6_plan, 995646f7) is the planned-board base, and seed 4 should reproduce E6's 0c7fe457.
- Campaign: e8/run_campaign.sh -> tools/route_campaign8.sh e8 hardware/placement.json 4 5 6 with HW rp18 (explicit),
  TREE=0, RAILS_PLANNED=1, IN4_PLAN gen/in4_plan_v6.json, STAMPS_ON=1, tidy and SVIA defaults; everything nice 19,
  ionice -c3, taskset 21-23 (3 cores for the routes, the waiter and its gates); kicad-cli via AppRunG with FG_SLICE
  21-23. PGIDs s4 217026, s5 217029, s6 217032, waiter 217046 (route_gates.sh on each seed as it ends).
- **Pick rule, stated 13:55 before any result:** among the seeds, the fewest KiCad links in pieces
  (route_kicad_pieces' by-net links, the ratsnest when the DRC is under its limit); then the fewest signal nets in
  pieces (every net but GND, the "+" rails, VBUS, VBUS_S and VIN*); then the fewest route_drc_gate items; then the
  lower seed. A seed with a planned-lane net in pieces (route_lane_gate / four.py) or with route_drc_gate items the
  planned board lacks ranks after every seed without.
- Rework (after the pick): tools/route_rework.sh, 15 nets a step, the small walled sets first; each step measured
  with route_kicad_pieces --base and route_drc_gate --base on the step's input, kept only if no worse on both; stop
  when a step gains nothing or after about 8 steps.
- Item 5 (the six clearance items), found 13:5x from e6_plan's board: all three GND paths are railplan.gnd_pass's ground
  vias (0.45/0.25 mm via at the end; stub 0.25 at U405.6 -> (82.7, 114.8) and U406.6 -> (90.0, 115.5), 0.2 at U1202.15
  -> (70.2, 28.6)). _spot_near starts its search from every cell of the pad and never tests a start cell against the
  stub's class grid, so the path's first cells run along the pad's edge (U405: (83.8,115.0)-(83.7,114.9)-(83.6,115.0))
  and the stub's half-width reaches 0.10-0.135 mm from the next pin (NR/SS, FT_TCK; rule 0.15). Not the lanes or the
  In4 table.
  - Draft: e8/patches/e8_gnd_spot_clear.patch (md5 31448232, gen/railplan.py +7/-2): DRONECHIRP_GND_SPOT_CLEAR=1 lets
    a start cell (and the inserted pad centre) only where the class grid is clear; default off. git apply --check
    passes on ECP5 railplan.py 064b5019. Not installed.
  - Test, PGID 218170 (e8/patch/run_pair.sh, core 20): planned build flag unset (identity vs e6_plan 995646f7) then
    flag on; each measured (pieces, drc gate, four).
  - 14:33 p_off (patched tree, flag unset) rc 0: file md5 e9aa220c vs e6_plan's 995646f7, but the copper is the same:
    e8/copper_cmp.py (every top-level block, uuids and tstamps blanked, as a sorted multiset) digest fec52be5 for both,
    0 blocks only in either. The build seeds no KIIDs and writes some blocks in another order, so file md5s of two
    builds never match; the copper digest is the identity test. Measured: 418 in pieces / 761 by net / ratsnest 766,
    drc gate the same 6 clearance, four WHOLE: equal to e6_plan.
  - 15:13 p_on (DRONECHIRP_GND_SPOT_CLEAR=1) rc 0, board md5 ade107f2: route_drc_gate 0 items (PASS; base p_off 6
    clearance); 418 in pieces / 761 by net / ratsnest 766, every net's links equal to p_off's; four WHOLE; 34 ground
    vias given (as off). The copper differs from p_off in 4 GND stubs only (U405.6, U406.6, U1202.15 now straight off the
    pad's centre; one at (44.1, 53.6) B.Cu whose via moves 0.1 mm) and one tidy stub fewer, plus the GND pours' refill.
    PGID 218170 ENDED 15:16.
- 15:2x-15:36 the three seeds (board md5; KiCad nets / links in pieces = ratsnest, under the DRC limit; route_kicad_pieces
  --router --base e6_plan pieces.json (418 / 761 / ratsnest 766); four.py; route_drc_gate --report drc.json --base
  e6_plan gate.json):
  - s4 6126 s, 207151c2: 109 / 165 (signal 97 nets, 112 links; rails+GND 12, 53). Copper identical to E6's seed 4
    (0c7fe457; copper_cmp 0 blocks differ): the route is deterministic. Router 110 (GND 198, D401-A1 router only).
    Worse than the plan: +3V3 4->6, +3V3_RF 6->7, GND 17->22, PHY_RX_CTL, MUX_SS, DREF_DECL, SM_VT, U412-AIN3 0->1.
  - s5 5880 s, 1928b440: 113 / 167 (signal 101, 114; rails 12, 53). Worse: +3V3 4->6, +3V3_RF 6->7, GND
    17->22, PHY_RX_CTL, WDT_SET0, B5_SYNC, SM_VT, R501-Pad1 0->1. DRC gate 6 (0 not in the plan's).
  - s6 5373 s, c3258d7a: 112 / 170 (signal 99, 115; rails 13, 55). Worse: +2V5_CML 0->1, +3V3 4->6, +3V3_RF 6->7,
    MUX_ILM 0->1, SM_VT 0->2, GND 17->23. DRC gate 6 (0 not in the plan's).
  - every seed: four WHOLE; lane gate the same 4 lane nets in 2 pieces (PMCU_NRST, PMCU_SDA, TX_EN, RX_SEL: lanes
    that reach only some of their 5-6 pads) and REF_MON's 5/6 vias; so the lane demotion ties.
  - **Pick by the 13:55 rule: seed 4** (165 links against 167 and 170). Its DRC gate: E6's identical copper added 0;
    the waiter's s4 gates (drc.json) confirm it below.
- 15:38 rework step r1 from s4 (207151c2): the small walled sets but PPS_F9P's: U412-AIN3, CML_SNS_A, PHY_RX_CTL,
  ETH_RXD1, ETH_RXD2, SM_VT, R523-Pad1, THERM_N (+THERM_P by rework's pair rule), DREF_DECL, C501-Pad1, REF_FILTA,
  C515-Pad1, R537-Pad1, PWR_ST, MUX_SS (15). e8/rework_step.sh: tools/route_rework.sh with RAILS_PLANNED=1, IN4_PLAN
  v6, seed 4, REPAIR_S 600, HW rp18, TREE the e8 tree; nice 19, ionice c3, core 20; then pieces --base m/s4,
  drc_gate --base m/s4/gate.json, four. PGIDs driver 247856, build 247890.
- 15:42 the waiter's gates on all three (route_gates.sh summaries in campaign/e8/s<k>/gates): DRC 189 / 191 / 190 items
  (165 / 167 / 170 unconnected); route_drc_gate 6 clearance each, 0 not in the planned board's (s4 confirmed:
  m/s4/gate.json); in2 104 / 76 / 82 failures; return vias 52 / 54 / 51; gnss keep-out 1 each; pair_skew rows 6 / 9 /
  8; dc 11 PASS each; thermal GATE PASS each; rules gate the same 6 of 11 failing; label_check 0. Seed 4 stands.
  Ledger: e8_s4/s5/s6 and e8_wait ENDED; e8_m_* ENDED.
- 15:43 rework step r2s in parallel with r1, also from s4 (cores 20 and 21): PPS_F9P, SPI_SCK, SPI_MOSI, F9PA_READY,
  SD_CMD_J, LED3, LED2, EMMC_CMD, SD_D3_J, SNS_SCL, SNS_SDA, DET_B, PMCU_BOOT0, SWCLK, HEAT_OFF (the PPS_F9P set and
  the router copper walling the other leftovers, from E6's walls). If r1 is kept, r2s's set is run again from r1's
  board; if r1 is rejected, r2s is the step from s4. PGIDs driver 250402, build 250444.
- 16:06 r1's import: "104 nets with items meeting the new copper, those items left out ... 189 nets in pieces now" (s4
  has 109; 15 named). The ECP5 port sets R.plan_end just before autoroute, so every planned item SRC lacks is kept as
  new copper (rework.py's kill branch never runs): the fan-outs, pad vias, local nets and rail-plan copper that s4's
  prune, tidy, widening and negotiate changed or took out come back and push other nets' router items out. Proxy count
  (e6_plan's board against s4's, tracks by key): 1,273 planned tracks not in s4, 817 changed in place (+3V3 146, SNS_SCL
  28, SNS_SDA 27, +5V 15 ...), 456 taken out (+3V3 119, SMP_FBPG 23, +3V3_RF 18, HEAT_OFF 12 ...), 27 vias taken out.
  The pod sets plan_end before its fan-outs ("whose unused pieces SRC's prune had taken out").
  - r1 negotiate 121 -> 121 (862 s); 120 in pieces after the repair (s4: 110). r2s negotiate 118 -> 118 (594 s).
  - Draft: e8/patches/e8_rework_src_copper.patch (gen/rework.py, md5 67e35539): DRONECHIRP_REWORK_SRC_COPPER=1 takes an
    unmatched planned item out unless its net is ripped, GND (AUGMENT) or a planned lane's; default off. Trial r1t
    (16:29, PGIDs driver 260456, build 260517, core 22): r1's 15 nets from s4 in e8/patch (railplan and rework flags,
    both off by default; only this one set).
- 16:52 r1 REJECT (4229 s; board md5 524244661): KiCad 121 nets / 180 links = ratsnest 180 against s4's 109 / 165;
  22 nets worse (CML_SNS_A 0->2, DLY_SETMAX_E 0->2, GND 22->25, U404-FB_PG 1->2, 18 others 0->1, 11 of them among the
  import's disturbed nets); route_drc_gate 6, 0 not in s4's; four WHOLE. The named set itself: U412-AIN3, PHY_RX_CTL,
  SM_VT, DREF_DECL, MUX_SS closed, THERM_N 3->2, REF_FILTA 2->1, but their partners CML_SNS_A, ETH_RXD2 and R523-Pad1
  opened. 11 nets better in all. Not kept; the input stays s4. PGIDs 247890 / 247856 ENDED.
- 16:58 r1t's import (SRC_COPPER=1): "1225 planned items SRC had taken out removed; ripped: 15 named; 18 nets with
  items meeting the new copper ...; 0 ground items left out; 125 nets in pieces now" (r1: 0 removed, 104 nets, 189).
- 17:02 r2t (r2s's 15 nets from s4 with SRC_COPPER=1, e8/patch, core 20; PGIDs driver 268103, build 268147).
- 17:06 r2s REJECT (4754 s; board md5 2feae562): 119 nets / 181 links = ratsnest against s4's 109 / 165; 26 nets
  worse; route_drc_gate 6 clearance, 2 "not in s4's": the same U405.7 GND stub item at (83.76, 114.50) instead of
  (83.47, 114.50) (the railplan stub, moved); four WHOLE. Named set: F9PA_READY 2->1, LED2 1->0; PPS_F9P 1->2, SD_D3_J
  1->2, SNS_SCL/SDA 2->3, SD_CMD_J and HEAT_OFF 0->1. Better in all 14, among them DREF_DECL, MUX_SS, U412-AIN3,
  PHY_RX_CTL, SM_VT (not named: their planned copper, ripped by s4's negotiate, came back with the import). Not kept.
  PGIDs 250444 / 250402 ENDED.
- 17:2x coordinator: drop the draft for the six clearance items (agent 23's E9 p5, aa0274cb, removes them at the
  source: the gnd_pass stub leaving the pad's corner cell, also the GND 0.079 sliver and the +3V3 0.029 neck). My
  e8_gnd_spot_clear.patch (31448232) and its p_off/p_on test stay as a record only; nothing more on it. The +3V3_RF
  open at U1405 stays with E8 (then step 6). Gate results p5 would change: route_drc_gate's 6 clearance items on every
  board here (e6_plan, s4, s5, s6, r1, r2s; r2s's 2 "new" items are the same U405.7 stub moved). The rework trials
  r1t/r2t run in e8/patch, whose railplan.py carries the draft with its flag unset (p_off: same copper as e6_plan).
- 17:34 r1t REJECT (3705 s; board md5 498b7816): KiCad 108 nets / 162 links = ratsnest against s4's 109 / 165 (better
  in total) but 11 nets worse (+3V3 6->7, GND 22->23, +3V3_ETH, CML_SNS_A, ETH_RXD2, HEAT3_SET, MUX_ILM, MUX_PR1,
  R512-Pad1, R523-Pad1, U102-OSCinP 0->1); 13 better (DREF_DECL, DREF_T, MUX_SS, C101-Pad1 2->0, C506-Pad2, Q501-G,
  U412-AIN3, PHY_RX_CTL, PMCU_NRST, SM_VT, REF_FILTA 2->1, SNS_SCL 2->1, THERM_N 3->2). route_drc_gate 7: the 6 + a new
  hole_clearance, MUX_SS's re-laid via against an imported SDRAM_DQ6 In2 track at (62.90, 56.90). four WHOLE.
  PGIDs 260517 / 260456 ENDED.
  - The small walled sets swap rather than close, in r1 and r1t alike: U412-AIN3 closes and CML_SNS_A opens,
    PHY_RX_CTL closes and ETH_RXD2 opens, SM_VT closes and R523-Pad1 opens (PWR_ST, C515-Pad1, R537-Pad1 unchanged).
- +3V3_RF at U1405 (stays with E8, then step 6): U1405.14 is open on the planned board and on every board here (2 of
  +3V3_RF's 7 links on s4). The plan's fan-out leaves U1405.4/.5/.7/.14/.16/.9 with lines and no via ("fan-out lines
  without a via"); the rail plan then reports "TAP LEFT U1405.14 (+3V3_RF): walled in (26 steps)" (B.Cu: own copper
  20-21, the NC pad 13 (Q_N) 11-12, DCLK_VINM's router copper 1), and U1405.5/.7 walled by G1_VT's planned track and
  vias (647 steps). Planned copper and a rail: no rework step reaches it.
- 18:10 r2t REJECT (3795 s; board md5 7428da8d): KiCad 107 nets / 165 links = ratsnest against s4's 109 / 165; 9
  nets worse (PPS_F9P 1->2, HMUX_PR1 0->2, SD_D3_J 1->2, SNS_SCL/SDA 2->3, HEAT_OFF, HMUX_ILM, HMUX_SS, SD_CMD_J
  0->1); 10 better (F9PA_READY 2->1, LED2, HMUX_OV2, PMCU_NRST, REF_FILTA 2->1, C101-Pad1 2->1, ...); route_drc_gate
  6, 0 new; four WHOLE. PGIDs 268147 / 268103 ENDED.
- **Rework stopped** (a step gained nothing: no step kept). Four steps from s4, two as installed (r1, r2s) and two with
  the import fix (r1t, r2t); none no-worse on every net. The fix cuts the disturbance (18/17 nets met against 104/103;
  125/128 in pieces before routing against 189) and turns the totals from worse (121/180, 119/181) to level or better
  (108/162, 107/165), but the walled sets swap partners instead of closing. The input stays s4 (207151c2).
  Proposal: the pod's walled-set stage as a gated option (not ported). All four recorded in the scratch recipes
  (route_rework.sh --record).
- Pruned: .pkl, neg.kicad_pcb and stamps of the rework runs, .pkl of s5/s6 and p_on/p_off; the patch tree removed
  (r1t, r2t moved to e8/patch/rework_out with its recipe and the two patched files). e8 699 MB, 0 symlinks. Ledger: no
  e8 line RUNNING. ECP5 untouched.

## 18:1x (2026-12-18) E10: the pod's walled-set stage ported into the ECP5's rework (the coordinator's ticket)
- Base ECP5 db69cb1 (E8 installed: rework import fix ec9b2bb2). Trees: e10/DroneChirp-ECP5 (the port) and
  e10/pristine/DroneChirp-ECP5 (db69cb1 as is), each its own git root (git init, no commit), 0 symlinks (e10/setup.sh).
  db69cb1 differs from 89b6300 in gen/board.py (a BGA_EXITS rule area beside BGA_FANOUT), gen/project.py
  (min_connection 0.127 + a DRU rule) and gen/rework.py: so a board from db69cb1 has two more rule-area zone blocks than
  498b7816 (built at 89b6300). Hence two identity runs at once: p1t (pristine db69cb1) and i1t (the port, flag off),
  both r1t again from s4 with DRONECHIRP_REWORK_SRC_COPPER=1; i1t vs 498b7816 by copper_cmp, and i1t vs p1t.
- Port: e10/patches/e10_walled_sets.patch (md5 ecd86f73 at 18:2x; applies to db69cb1's gen/):
  gen/walled.py (new, the pod's gen/negotiate.py renamed, knobs DRONECHIRP_WALLED_*; vias by the net's via class),
  gen/router.py (Grid.route soft=), gen/routing.py (soft passed into route_net's two searches and route_between's; the
  lay hook _soft_path in both lay branches), gen/routes.py (DRONECHIRP_REWORK_WALLED, default 0, and walled_step after
  the repair, on R.rework_named), gen/rework.py (R.rework_named = the step's named nets). freeze_vias, routed_copper,
  rip, restore, walls, region: already in the ECP5's routing.py, identical to the pod's (restore also tells svia).
- Synthetic test (e10/test/test_walled.py, a two-net channel): routed in order B is walled in; negotiated 1 -> 0 in
  pieces, kept; soft=None gives the same path; an undone negotiation restores the grid, via bans and copper exactly.
- PGIDs: p1t driver 286849 / build 286898 (core 20, 18:16); i1t driver 288455 / build 288509 (core 21, 18:22).
- **Keep/stop rule, stated 18:2x before any result:** each step from the last kept board (first s4, 207151c2), at most
  15 nets named, with DRONECHIRP_REWORK_SRC_COPPER=1 and DRONECHIRP_REWORK_WALLED=1, seed 4, the campaign's settings.
  Kept only if route_kicad_pieces --base <input's pieces.json> exits 0 (no net with more links, the ratsnest no higher),
  route_drc_gate --base <input's gate.json> exits 0 (no item the input lacks) and four.py exits 0. A step gains
  nothing if it is not kept (or kept with no net fewer). Every run judged against an input counts as a step, a parallel
  one too. Stop after 6 steps, or after two in a row gaining nothing. Step 1: the three sets that swapped (U412-AIN3,
  CML_SNS_A; PHY_RX_CTL, ETH_RXD1, ETH_RXD2; SM_VT, R523-Pad1, THERM_N); then the rest at 15 a step.
- 19:1x coordinator: E9 installed in the ECP5 as 30143d8 (on db69cb1; patches gen/board.py, routes.py, routing.py,
  railplan.py, hardware/placement.json; moves ~400-450 planned items). The identity runs and the walled-set trial stay on
  db69cb1 from s4 as started. After the trial: rebase the port onto 30143d8, list every hunk conflicting with E9's in
  routes.py / routing.py and how resolved, and one flag-off identity check at 30143d8: gen/board.py --planned with E6's
  settings, seed 4, vs ~/pcbs/DroneChirp-TXR/build/rc3/a24s/e9c/runs/allc/DroneChirp-ECP5.kicad_pcb (a0b7a6d7) by
  e7b/idt/cmp_items.py, equal item for item.
- 19:17 p1t (db69cb1 as is) board b94d36ee: against r1t (498b7816) only the 2 BGA_EXITS rule-area zones differ (db69cb1's
  own; cmp_items and copper_cmp, every other block equal); measured as r1t (108 / 162, 11 worse, REJECT).
- 19:23 **identity: i1t (the port, flag off) board 0ebead5d = p1t item for item (cmp_items: 0 / 0)**; against 498b7816
  only the same 2 BGA_EXITS zones. The port changes nothing with the flag off.
- 19:22 step 1 w1 (flag on) from s4: the three swapped sets (8 nets), PGIDs driver 301248 / build 301292, core 20.
- 19:2x handback forced by the harness mid-E10: w1 and i1t's measurement left running (ledger lines RUNNING).
- 19:24 coordinator: patch md5 ecd86f73 (5 files) and the identity accepted; let w1 finish, run the steps to the rule's
  stop, then rebase onto 30143d8 + the --planned identity. Ledger: the drivers' real PGIDs are 288475 (i1t) and 301258
  (w1), not 288455 / 301248 as first written (corrected in a24s_pgids.txt).
- 19:27 i1t measured as p1t and r1t: 108 / 162, 11 worse, drc_gate +1 (the same hole_clearance SDRAM_DQ6/MUX_SS at
  62.90, 56.90), REJECT. Ledger line closed.
- 19:28 rebase prepared alongside the trial (separate tree, the trial untouched): e10/setup30.sh r30 = 30143d8 archive,
  own git root, 0 symlinks. The patch applies clean (git apply, no conflict; routes.py's 2 hunks offset +61 lines, the
  other files at the same lines). E9's routing.py hunk is in fatten (line 1299+), its routes.py hunks at 853
  (drop_orphan_pours), 3795/3805 (fiducial margins in plan_and_route) and 8099 (build calls drop_orphan_pours): none
  overlaps or touches the port's hunks. Rebased patch e10/patches/e10_walled_sets_30143d8.patch md5 d9689d4d, hunk
  bodies identical file for file to ecd86f73. All five files are "forked" in tools/parity_manifest.json (no parity
  constraint). Identity build i30 (r30/run_idt30.sh, flag off, --planned E6 settings seed 4, core 21) PGID 302900,
  then cmp_items vs e9c allc a0b7a6d7.
- 20:05 **rebase identity PASS: i30 (30143d8 + d9689d4d, flag off, --planned E6 settings seed 4) board 67942162 =
  e9c allc a0b7a6d7 item for item (cmp_items: 14073 = 14073, 0 / 0)**, 2207 s. Ledger line closed.
- 20:0x w1's walled sets: "5 of the 8 named nets negotiated together (4 in pieces): ETH_RXD1 ETH_RXD2 R523-Pad1
  CML_SNS_A THERM_N; left out: U412-AIN3 PHY_RX_CTL SM_VT" -- one leg of each swapped set. Cause: those three are laid
  before autoroute (local_first / fan-out joins), so autoroute's spec has no entry for them; the ECP5's own negotiate
  gives such nets their kind's first-pass spec (negotiate.py "locals", a local copy), the port's walled_step did not.
  Fix drafted as v2 (e10/v2/gen/routes.py, walled_step only: a local spec copy, named sig/bb nets without a spec get
  ((SIG_W,), BOT, 400000) / ((BB_W, SIG_W), TOP, 400000) as negotiate.py's locals). Flag-off path untouched (walled_step
  only runs under DRONECHIRP_REWORK_WALLED=1). w1 is judged as run (v1).
- 20:1x w1's walled sets: 12 rounds, 3 of the 5 in pieces in every soft round (each walled by its left-out partner's hard
  copper), hardened 4 -> 4 of 5: undone (378 s); 109 in pieces after the walled sets (as after the repair).
- 20:11 v2 installed in the e10 tree by mv (routes.py bf8718d7; w1's build had loaded v1 already). Patch v2 against
  db69cb1: e10/patches/e10_walled_sets_v2.patch md5 0034f38b (v1 + the 8 lines in walled_step; git apply --check on
  the pristine tree rc 0).
- 20:12 step 2 w2 (v2) from s4 on the same 8 nets (a parallel step from s4, counted as a step), core 21, PGIDs driver
  312863 / build 312896.
- 20:34 **step 1 w1 (v1): board 04e78b25, 108 nets / 161 links, 5 worse, drc_gate +0 (PASS), four PASS -> REJECT
  (gains nothing; 1 of 2 in a row).** Better: PHY_RX_CTL, SM_VT, U412-AIN3, DREF_T, PMCU_NRST, Q501-G (1->0), REF_FILTA,
  SNS_SCL, C101-Pad1 (2->1). Worse: CML_SNS_A, ETH_RXD2, R523-Pad1 (the swap again: the walled set held only these legs and
  was undone 4 -> 4), +3V3_ETH and HEAT3_SET (both among the import's 14 "items meeting the new copper, left out" nets,
  worse in r1t too; not named, so outside the stage). THERM_N unchanged (3). Ledger lines closed.
- 20:4x v2 rebased too: r30's routes.py given the v1->v2 delta (git apply rc 0); e10/patches/e10_walled_sets_v2_30143d8.patch
  md5 8612a65b, hunk bodies identical file for file to v2 (0034f38b), routes.py's two hunks at +61 lines. i30's identity
  holds for v2 by construction: the delta is inside walled_step, which a --planned build never calls (no rework, no
  R.rework_named) and a rework calls only under DRONECHIRP_REWORK_WALLED=1.
- 21:0x step 2 w2 (v2): "walled sets: 8 of the 8 named nets negotiated together (4 in pieces)"; 12 rounds: 2 in pieces in
  every soft round, 4-8 of 8 still overlapping at pf 88; hardened 4 -> 4 of 8: undone (436 s); 109 after the walled sets.
  Why: THERM_N walled in by copper outside the set (U502.2: DREF_T, C503-Pad2, HEAT3_S4 routed, +3V3_RF / GND planned
  vias; U407.23: HEAT2_I / HEAT3_I planned tracks, MON_5V, an npth); SM_VT boxed at U1403.8 on B by SM_CKB / SM_QB / GND
  pads and +2V5_SMP's routed copper; the swapped legs share their pin escapes (U412-AIN3 at U412.4 / C442.1 against
  CML_SNS_A's pad and a keep-out, search budget 1.2 M steps spent; PHY_RX_CTL at R1108.1 against PHY_RXD0's pad, a +3V3_ETH
  planned via and ETH_RXD1), so the overlap never clears: no capacity for both legs with the pads and the plan fixed.
- 21:24 **step 2 w2 (v2): board cca4661f, 108 / 161, 5 worse (the same five as w1), drc_gate +0, four PASS -> REJECT
  (gains nothing; 2 in a row).** w2's board equals w1's in every item but the three GND fills' polygon vertex lists
  (cmp_items 3 / 3, all GND zones; with filled_polygon stripped every block equal): the undone set restored its copper
  exactly, and v2 changed nothing else. Ledger lines closed.
- **Trial stopped by the stated rule (two steps in a row gained nothing).** No step kept; the walled-set stage did not
  close any of the three swapped sets. Scratch pruned (.pkl, neg.kicad_pcb, stamps of i1t, w1, w2, p1t). e10 is 965 MB:
  the e10 tree (db69cb1 + v2), the pristine tree (p1t), r30 (30143d8 + v2 rebased, i30's board).

## 21:2x (2026-12-18) E13: placement fixes for the three pin-bound walled sets and THERM_N (the coordinator's ticket)
Base ECP5 ad833b7 (E10 installed, off); its --planned board = a0b7a6d7 (e9c/runs/allc). E11's pick s4 (3241e40d, 106/162)
at e11/camp/build/campaign/e11/s4. Work dir e13/: tree e13/plan/DroneChirp-ECP5 (setup.sh: git archive ad833b7, baseline
in the index), read-only probes fpnear.py / padsof.py / spot.py (KiCad python), gt = git archive 30143d8 (as e11/gt).
- Diagnosis (plan a0b7a6d7 + s4 stamps rendered to e13/png):
  - spot 1 (U412 corner, B): row W->E C444 (CML), C442 (AIN3), R442 (CML), R440 (AIN3 top pad, DET_A bottom), with
    U412.3's planned GND fan-out (40.5,157.9)->(40.8,160.4) between C442 and R442. AIN3 must reach R440's top pad through
    the R442/R440 gap; CML must reach R442.1 inside the same pocket: the gap is the shared escape (plan: AIN3 has it,
    s4: CML took it, AIN3 cut). CML's fourth pad R295.2 is east (48.28,156.9).
  - spot 2 (PHY row R1107-R1112, F): ETH_RXD1/ETH_RXD2 have no planned pad-via stubs (RXC/RX_CTL/RXD0 do): the planned
    +3V3 B rail (1.5 mm, (81.86,45.36)->(91.04,54.54)->(92.1,55.6)) is under their via spots; the F way south is shut by
    C1333 (ISNS_3V3/GND 0402 at (90.83,55.15)) and its 0.8 mm ISNS track to C1334.1. s4: ETH_RXD2 ran east under R1110.2.
  - spot 3 (U504 F over U1403 B): U1403.8 (SM_VT) is boxed on B; its only via spot is (78.4,196.2) between U504's pad
    columns, which THERM_N (U504.2) and R523-Pad1 (U504.4) also need on F. U502.2 (same SC-70 layout) has a planned
    west stub+via for THERM_N; U504.2 has none because C1476 (+2V5_SMP 1 uF, B, (76.07,195.92)) sits on that via spot,
    and C1476's planned +2V5_SMP diagonal to R1418.1 closes pin 8's NW corner.
  - THERM_N: whole in E11's s4; U502.2 and U407.23 both have planned escape stubs in the plan (not pin-bound); its
    pin-bound spot is U504.2 (spot 3).
- Patch e13/patches/e13_placement.patch md5 3896161a (hardware/placement.json only; tree file c732c93f), board mm:
  R440 [12.5,62.438,90,B] -> [11.312,62.25,270,B]; R442 [11.312,62.25,270,B] -> [12.5,62.438,270,B] (swap; R440's AIN3
  pad now south, reached from the AIN3 loop with no gap; R442.1 CML at the east end facing R295);
  C1333 [60.83,-41.85,0,F] -> [63.75,-39.2,90,F] (east of R1321, ISNS pad by R1321.2); C1476 [46.072,98.919,180,B] ->
  [53.0,97.4,270,B] (east of U1403 by R1417.1's +2V5_SMP track and a GND via). spot.py: no courtyard overlap; no
  lane corridor on their layers; fiducials far; sides unchanged.
- 21:59 p13: run_plan.sh p13 23 (--planned, E6 settings, seed 4), PGID 342698.
- 22:0x p13's log: "IN4 PLAN REFUSED SMP-S (+2V5_SMP): anchor C1476.1 moved 6.75 mm" (gen/railplan.py ANCHOR_TOL 0.05 mm;
  in4_plan_v6.json's SMP-S polygon anchors C1476.1 and R1418.1). 22:12 p13 stopped by me (kill -- -342698). C1476 and
  R1418 cannot move on a placement-only patch; the C1476 spot lies inside SMP-S (its reach check passes), only the
  anchor refuses. Two variants instead:
  - b (tree e13/plan): e13_placement.patch (3896161a, 4 parts) + e13_in4_c1476.patch (2883176f: SMP-S's C1476.1
    anchor [46.552, 98.919] -> [53.0, 96.92], one gen/ data line; gen/* is forked, so no parity file);
  - a (tree e13/pa): e13_placement_a.patch (90adfa98: R440, R442, C1333 only; placement-only, spot 3 unaddressed).
  Both patches apply to ad833b7 (git apply --check rc 0 on its placement.json, cd63a206).
- 22:13 p13b (core 23, PGID 346148) and p13a (core 22, PGID 346149) launched; both logs: 17 polygons, 0 refused.
- 22:2x the coordinator revised E13's checks (agent 23's E12: any local placement change makes the rail pass re-lay
  +3V3 board-wide): (a) ripple reported only, split inside / outside 10 mm of the moved parts; (b) plan gate: no new
  non-zone item against a0b7a6d7 (zone-fill necks listed, not counted); (c) plan nets: target nets as planned or
  better, no net newly in pieces. Decisive test later: a 3-seed campaign on the combined batch (mine + agent 23's R121
  and R1428/U303). My seed-4 route and rework stay, for the local question only (board-wide counts = noise). Hands off
  R121, R122, R1428, U104, U1405, U1404, U303 (none of mine).
  Scripts: e13/ripple.py, gatecmp.py, netcmp.py, checks.sh NAME VARIANT CORE; base.sh (22:21, PGID 348002, core 21):
  pc.sh + measure.sh on a0b7a6d7 itself as the base of (b) and (c).
- 22:25 base (a0b7a6d7) through my scripts: gate 8 = 4 counted + 4 zone (= E11's base, gatecmp 0 new); pieces 418 / 760
  (= E11's m/plan). pc.sh fixed (guard.py refuses a subprocess outside e13: AppRunG copied into e13).
- 22:50 p13a (variant a, board 07246d42): (a) ripple 497 / 556 items; inside 10 mm 93 / 95 (+3V3, +3V3_ETH, +1V0_PHY,
  AIN3 9 segments, ISNS_3V3), outside 404 / 461 (+3V3 336 / 371 segments, the rail pass's board-wide re-lay);
  (b) 4 counted + 3 zone: one counted item changed, the GND B track neck at (70.50, 162.45) (base: its tracks from
  69.50 and 70.50 at y 162.45; p13a: from (70.50, 163.45)), the same spot as agent 23's E12 saw, 28 mm from my parts;
  no other counted item new; (c) 418 / 760, every target as planned, none newly in pieces, none worse (ratsnest 765 ->
  766: one more link between islands of one zone, a fill island; route_kicad_pieces exit 3 on that); four all WHOLE;
  REFUSED lines identical to the base.
- 22:51 p13b v1 (board 26431281): FAIL (b): C1476 at (83.0, 194.4) sits on FL3403's (F, MiniCircuits GE0805C) GND
  through-hole pads (shorting_items, 2 pth_inside_courtyard, solder_mask_bridge). My spot.py checked courtyards on the
  same side only; spot2.py now checks other pads (same side or TH) and vias too. Patches v1 kept as *_v1.patch.
- 22:55 C1476 -> page (81.4, 202.3) rot 0, board [51.4, 105.3, 0, B] (south of U1403 by R1415 / R1414, pad 2 by the
  GND via (82.2, 202.0); inside SMP-S, pad 1 0.3 mm from its south edge); anchor [50.92, 105.3]. Patches v2:
  e13_placement.patch e8e8ce00, e13_in4_c1476.patch b4d7d105 (tree placement 317c0479, in4 42151d75). spot / spot2
  clean on a0b7a6d7. 22:56 p13c (core 23, PGID 357649).
- 22:58 route seed 4 on variant a (run_campaign.sh pa e13a, slice 21-22): seed PGID 358383, waiter 358391.
- 23:33 p13c (variant b v2, board bb344941): (a) ripple 536 / 590; inside 10 mm 173 / 184 (+3V3, +2V5_SMP, +3V3_ETH,
  +1V0_PHY, AIN3, HEAT3_S4, THERM_N 2), outside 363 / 406 (+3V3 299 / 320). (b) FAIL: 5 counted + 3 zone; new: a
  connection_width neck, C1476.2 (GND) against R1415.2's re-planned GND stub (81.6, 201.4)-(82.1, 201.9) (its end
  0.005 mm into the pad's corner); the (69.50/70.50, 162.45) neck re-laid as in p13a. (c) PASS (418 / 760, all
  targets as planned; ratsnest 766 as p13a). REFUSED lines as the base; In4 17 polygons, 0 refused.
- 23:38 C1476 -> page (81.4, 202.45) (pad 2's top 0.145 mm clear of that stub's end); patches v3:
  e13_placement.patch 84cde123, e13_in4_c1476.patch e0a3a503 (anchor [50.92, 105.45]); v2 kept as *_v2.patch.
  p13d (core 23, PGID 366770).
- 00:13 p13d (variant b v3, board 06cdae75): (a) ripple 536 / 590 (as p13c): inside 10 mm 173 / 184, outside 363 / 406
  (+3V3 299 / 320 segments). (b) 4 counted + 3 zone (base 4 + 4): the only changed counted item is the GND B track
  neck at (69.50/70.50, 162.45), re-laid (one track now from (70.50, 163.45)), as in p13a, p13c and agent 23's E12;
  outside every 10 mm box (28 mm from R440); no other counted item new; one zone neck fewer. (c) PASS: 418 / 760,
  every target as planned, none newly in pieces or worse (ratsnest 765 -> 766: one more zone-island link, as p13a).
  four WHOLE; REFUSED lines = base; In4 17 polygons, 0 refused. Plan copper at U504: THERM_N now has a planned west
  stub (77.463, 196.134) -> (76.625, 196.129), as U502.2 has; the +2V5_SMP diagonal across U1403.8's NW corner is gone;
  SM_VT's planned bridge unchanged (via (78.4, 196.2), F to (78.3, 198.8)).
- 00:16 route seed 4 on variant b v3 (run_campaign.sh plan e13b, slice 24-25): seed 373330, waiter 373338.
- 00:44 e13a s4 (variant a, board 60257017): 105 / 161 (E11 s4 106 / 162); signal 95 / 113, rail+GND 10 / 48 (GND 22);
  drc_gate 0 PASS (DRC 16: connection_width 10, track_dangling 4, via_dangling 2); four all WHOLE; lanes FAIL (the
  same four in pieces, REF_MON 5 / 6); pair_skew 8 FAIL; dc 11 / 0; thermal PASS (3.76 of 4.6); in2 66; return vias 53
  (GND unjoined 9); gnss 1; rules 5 of 11 as E11. Swap nets: AIN3 1 -> 0 and ETH_RXD1 1 -> 0 (closed); SM_VT 1 (spot 3
  not in variant a). New: DET_A 0 -> 2. R440.1 (DET_A, now R440's north pad) is walled in on B in 136 steps: AIN3 pad
  (its own R440.2), CML pad (R442.1, 0.55 mm east: one 0.1 mm cell column), the +3V3_RF fan-out north and R442.2's
  planned GND via (41.9, 160.5), which shuts that column's south end. Also new against E11 s4: ETH_RXD2, ETH_RXC,
  PHY_RXD0 1 each (ETH_RXD2 walled at R1111.2 by ETH_RXD3 / ISNS_3V3 pads; seed-level).
- 00:45 spot-1 v4: R442 -> board [12.75, 62.438, 90, B] (page (42.75, 159.438)): pads GND north (42.75, 158.928),
  CML south (42.75, 159.948); the R440 / R442 pad gap 0.55 -> 0.80 mm (a 0.3 via fits) and R442.2's GND stub moves
  north, off the column's south end. Courtyard 0.12 mm from C210's; spot2 clean; no lane corridor within 1.5 mm.
  e13_placement_v4.patch 9408f3bb (tree v4/, placement 9771901a; in4 companion unchanged e0a3a503). p13e (core 23,
  PGID 378668).
- 01:20 p13e (v4, board 1e4c33a5): (a) ripple 654 / 725 (inside 10 mm 211 / 208, outside 443 / 517; +3V3 298 / 350
  segments outside). (b) 3 counted + 3 zone (base 4 + 4): the base's +3V3_RF B neck at (42.20, 156.50), by U412, is
  gone; the board-wide GND neck re-lay at (70.50, 163.45) as in every variant; gatecmp's literal exit 1 is that item.
  (c) PASS: 418 / 760, every target as planned, none newly in pieces; the ratsnest back to 765 (pieces rc 0). four
  WHOLE; REFUSED lines = base. Spot 1 plan copper: R442.2's GND stub goes north to a via at (42.2, 158.3); the
  R440 / R442 column (x 41.87-42.20, three cells) is open south to y 160.6, where a 0.3 via fits clear of AIN3's
  re-planned track (41.3, 159.9)-(41.3, 160.7) and R442.1.
- Spot 2 finding (p13a / p13d plans, e13a route): with C1333 out of the corridor between the ETH row (y 53.3) and
  R1321, the rail pass moves R1321.1's +3V3 hub into it: F 1.5 mm track (90.4, 54.75)-(90.4, 55.4), vias (89.925,
  54.577), (90.4, 54.75), (90.4, 55.4), (91.1, 55.4), (90.4, 56.1); the B trunk now (90.4, 55.4)-(90.4, 53.9)-(89.34,
  52.84). In the base the hub sat east at (92.6, 55.6). So RXD1's east exit opened (e13a: RXD1 east at y 54.8 to a
  via at (93.6, 54.8)) and RXD2's south exit closed (its cells must be >= 53.815 by the pads, <= 53.765 by the hub).
- 01:53 e13b s4 (variant b v3, board a632c3c8): 108 / 166 (E11 s4 106 / 162; board-wide, read as noise); signal 97 /
  116, rail+GND 11 / 50 (GND 23); route_drc_gate 0 PASS; four all WHOLE. Local: AIN3 1 -> 0, CML 0, SM_VT 1 -> 0,
  R523-Pad1 0, ETH_RXD1 1 -> 0, PHY_RX_CTL 0 (closed or whole); DET_A 0 -> 2 (R440.1's pocket, as e13a: fixed in v4);
  ETH_RXD2 0 -> 1 (the hub, as e13a); THERM_N 0 -> 1: U504.2 now leaves by its planned west stub to a via (76.2,
  196.1) and In5 south, but U502.2's side is walled in (3644 steps) by routed copper (R501-Pad1, HEAT3_S4, U103-Q2/
  Q2_N, +3V3, SM_VT's new B / In2 route) and planned +3V3_RF / GND vias: a swap, not a pin-bound wall.
- 01:23 seed 4 on v4 (run_campaign.sh v4 e13c, slice 21-22): seed 385688, waiter 385696.
- 01:59 rework step r13b on e13b s4: rip ETH_RXD2,THERM_N, DRONECHIRP_REWORK_SRC_COPPER=1 DRONECHIRP_REWORK_WALLED=1
  (both seen in the build's environment), core 25; step 391779, build 391811. Base m/e13b_s4/{pieces,gate}.json.
- 02:05 ripple.py's boxes corrected (C1476's v3 / v4 spot (80.44, 201.94)-(82.36, 202.96) in place of v1's; R442's v4
  box added). Re-split: p13d inside 10 mm 190 / 203, outside 346 / 387; p13e inside 226 / 226, outside 428 / 499
  (+3V3 dominates both sides; p13e adds +3V3_RF 30 / 27 inside, U412's fan-out re-laid). Totals unchanged.
- 02:08 e13b gates: DRC 14 (connection_width 9, track_dangling 3, via_dangling 2); drc_gate PASS; lanes FAIL (PMCU_NRST,
  PMCU_SCL, PMCU_SDA, RX_SEL in pieces; REF_MON 5 / 6); pair_skew 8 FAIL; dc 11 / 0; thermal PASS (3.77 of 4.6); in2 76;
  return vias 52 (GND unjoined 9); gnss 1; rules 5 of 11 (as E11); labels 0; POURS DROPPED +3V3_RF In4 3 (as E11).
- 02:4x r13b's walled-set stage: ETH_RXD2 walled in 166 steps at R1111.2 by ETH_RXD3's pad, its own, the planned +3V3
  track (the hub) and PHY_RXD2's pad: pads and planned copper only, so no rip can open it (stage undone, 1 -> 1).
  So v3's C1333 move turns spot 2's routed swap (E11 s4: RXD1 walled by RXD2's routed track) into a pin-bound wall
  for RXD2. Decision: drop the C1333 move. v5 = v4 less C1333: e13_placement_v5.patch c178c238 (3 hunks: C1476,
  R442, R440; tree v5/, placement 90faad29; in4 companion e0a3a503 unchanged). 02:46 p13f (core 26, PGID 399260).
- 02:52 e13c s4 (v4, board 83d6400f): 118 / 173 (board-wide noise, worse than E11 s4's 106 / 162); four all WHOLE.
  Local: AIN3 0, CML 0, RXD1 0, PHY_RX_CTL 0, R523-Pad1 0; DET_A still 2, ETH_RXD2 1 (C1333 still moved in v4),
  SM_VT 1, THERM_N 2 (U407.23 side), R501-Pad1 1. DET_A: R440.1 walled in 142 steps (AIN3 pad, own, GND pad, GND planned
  track): R442.2's north GND stub to (42.2, 158.3) shuts the column's top, and CML (now R442's south pad) came up from
  In5 by a via at (42.0, 160.2), the column's mouth. A three-net contest (AIN3, CML, DET_A) plus R442's GND stub in
  one 2 x 2 mm box: whichever way R442 faces, one loses.
- 03:00 p13f (v5) stopped (kill -- -399260) unfinished; v5 tree removed. v6 = v5 with R442 out of the box, by CML's
  east end: board [14.4, 60.1, 0, B] (page (44.4, 157.1)): pad 1 CML (43.89, 157.1), pad 2 GND (44.91, 157.1) by the
  GND via (45.27, 157.676); courtyard (43.42, 156.59)-(45.38, 157.62), 0.09 mm from C206's; spot / spot2 clean; no
  lane corridor or fiducial within 2 / 8 mm. CML's pads: U412.5, C444.1 (west), R442.1, R295.2 (east): R442 sits on
  the way. R440 keeps its v3 spot and is alone: DET_A's north pad has the old R442 area (42.0-43.3, 158.5-160.5) for
  its via. e13_placement_v6.patch f73e73f1 (3 hunks: C1476, R442, R440; tree v6/, placement 35fbfac4; in4 companion
  e0a3a503). 02:59 p13g (core 26, PGID 402258).
- 02:58 e13c gates: DRC 22; drc_gate PASS; lanes FAIL (PMCU_NRST, PMCU_SDA, RX_SEL + 1; REF_MON 5 / 6); pair_skew 10;
  rules 6 of 11 (launch_void too: a route through a launch void); in2 59; return vias 50 (GND unjoined 11). v4 is
  superseded by v6; recorded only.
- 03:01 r13b (rework on e13b s4, rip ETH_RXD2,THERM_N, SRC_COPPER=1 WALLED=1; board 7245c1b5): KEEP. pieces rc 0
  (108 / 166 -> 102 / 157, ratsnest 166 -> 157, 0 nets worse), drc_gate rc 0 (PASS, nothing new), four rc 0 (all
  WHOLE). Closed: THERM_N 1 -> 0, ADC_VTUNE, BAND_B_V1, DLY_D7, DREF_T, Net-(U501C--) 1 -> 0; DET_A 2 -> 1, SD_D3_J
  2 -> 1, SNS_SCL 3 -> 2. ETH_RXD2 stays 1 (the pin-bound wall by the planned +3V3 hub; walled-set stage undone).
- 03:2x pruned the pa/ and v4/ trees (e13a, e13c done); their seed boards and gate summaries kept in e13/boards/seeds/ (e13a_s4 60257017, e13c_s4 83d6400f).
- 03:35 p13g (v6, board fb68f1c4): (a) ripple 308 / 360, about half of p13d's (no C1333 move, so no hub re-lay at
  spot 2): inside 10 mm 122 / 134, outside 186 / 226 (+3V3 121 / 154 segments outside). (b) 3 counted + 3 zone (base
  4 + 4): the base's +3V3_RF neck by U412 (42.20, 156.50) gone; the board-wide GND neck re-lay at (69.50, 163.45) as in
  every variant (gatecmp's literal exit 1 is that item). (c) PASS: 418 / 760, every target as planned, none newly in
  pieces or worse; ratsnest 766 (one more zone-island link, as p13a / p13d: pieces rc 3 on that alone). four WHOLE;
  REFUSED lines = base. Spot 1 plan: R442.2's GND stub east to a via (45.6, 157.2); nothing planned in the old R442
  box; AIN3's planned path as before. Spot 2 plan = base (hub at (92.6, 55.6)).
- 03:39 seed 4 on v6 (run_campaign.sh v6 e13d, slice 24-25): seed 408851, waiter 408859.
- 04:1x e13d's stamp stage: CML_SNS_A walled at R442.1 (82 steps): B own, Net-(C210-Pad2) planned via (43.87, 158.076),
  +3V3_RF planned via, GND planned via; R206 (F) sits right above R442.1, so no via there; and the +3V3_RF trunk from
  U412 east, re-planned round R442, runs (42.9, 156.5)-(44.4, 156.5)-(44.4, 157.7), between R442's pads. v6's R442
  spot is on that trunk's path: bad. (West of C444 is no better: J1404's MMCX through-hole pads.)
- v7: R442 -> board [13.0, 63.6, 0, B] (page (43.0, 160.6)), south-east of R440, clear of the +3V3_RF trunk (y <= 158.2)
  and of DET_A's via room north (42.0-42.6, 158.5-159.0): pad 1 CML (42.49, 160.6), pad 2 GND (43.51, 160.6) by the GND
  vias (44.6, 160.5) and (44.0, 161.6); courtyard (42.02, 160.09)-(43.98, 161.12) (U712's starts at 44.48, C210's ends
  at 159.33, R440's at x 41.83); spot / spot2 clean; F above it free of pads (T201's pad 5 ends at y 160.085, x >= 43.62);
  no lane corridor within 2 mm, no fiducial within 8. e13_placement_v7.patch 51b65bf1 (3 hunks; tree v7/, placement
  201c4028; in4 companion e0a3a503). 04:19 p13h (core 26, PGID 415446).
- 04:55 p13h (v7, board d22c68a0): (a) ripple 291 / 325, the smallest yet: inside 10 mm 98 / 96, outside 193 / 229
  (+3V3 140 / 167 segments outside). (b) 3 counted + 3 zone (base 4 + 4): the base's +3V3_RF neck by U412 (42.20,
  156.50) gone; the board-wide GND neck re-lay at (69.50, 163.45) as in every variant; nothing else. (c) PASS: 418 /
  760, every target as planned, none newly in pieces or worse; ratsnest 765 (pieces rc 0). four WHOLE; REFUSED lines
  = base. Spot 1 plan: R442.2's GND stub (43.5, 160.6)-(43.5, 160.9)-(43.1, 161.3) to a new via; the +3V3_RF trunk back
  on its base path (43.8, 157.3)-(44.4, 157.6)-(45.8, 158.2); nothing planned in DET_A's via room (42.0-42.6,
  158.5-159.0) or south of R442.1.
- 04:59 seed 4 on v7 (run_campaign.sh v7 e13e, slice 21-22): seed 421891, waiter 421899.
- 05:03 e13d s4 (v6, board 61df4121): 115 / 171 (signal 105 / 123, rail+GND 10 / 48); four all WHOLE. Local: AIN3 0;
  DET_A leaves R440.1 now (B (41.5, 158.9)-(41.9, 159.3)-(41.9, 162.5), down the old R442 column), its one break is
  at the far end (U203.10 / R423.1, 60 mm away, walled by routed DET_A_ADC, DLY_D2, MON_5V): not the spot; CML_SNS_A 2,
  stranded at R442.1 as the stamp said (v6's spot, replaced by v7); ETH_RXD1 1 and ETH_RXD2 1 (spot 2 as the base);
  SM_VT 1 (walled by routed copper, 1460-11407 steps: not pin-bound); THERM_N 0, R523-Pad1 0.
- 05:1x e13d gated; its board and gates kept in e13/boards/seeds/ (e13d_s4 61df4121); v6 tree removed.
- 07:04 e13e s4 (v7, board d907899b): 114 / 170 (signal 104 / 120, rail+GND 10 / 50, GND 23); E11 s4 106 / 162:
  board-wide, read as noise (16 signal nets worse than E11 s4, none at the three spots: SDRAM, DLY, DREF, B5_SYNC ...).
  four all WHOLE; route_drc_gate 0 PASS. Local, against E11 s4: AIN3 1 -> 0, CML 0, DET_A 0 (R440.1 east on B to a via
  (43.2, 158.9), In5 on), CML from R442.1 by a via (41.8, 160.4); PHY_RX_CTL 0, ETH_RXD2 0, ETH_RXD1 1 (spot 2 as the
  base: the same swap state as E11 s4); R523-Pad1 0, THERM_N 0, SM_VT 1 (as E11 s4), R501-Pad1 1, WDT_SET0 1 (as E11
  s4). SM_VT is walled at U1403.8 in 3847-4016 steps by planned +3V3_RF / GND vias, R501-Pad1's pad and C501-Pad1's
  route, and R501-Pad1 by SM_VT's route: a swap, no longer pin-bound (U1403.8 had one via spot before C1476 moved).
- 07:11 rework step r13e on e13e s4: rip ETH_RXD1,SM_VT (the two of the 8 swap nets in pieces), SRC_COPPER=1 WALLED=1
  (both seen in the build's environment), core 23; step 446728, build 446760. Base m/e13e_s4/{pieces,gate}.json.
- 07:1x e13e gates: DRC 16 (connection_width 9, track_dangling 7); drc_gate PASS; lanes FAIL (PMCU_NRST, PMCU_SDA,
  TX_EN, RX_SEL: E11 s4's four; REF_MON 5 / 6); pair_skew 8 FAIL (as E11 s4); dc 11 / 0; thermal PASS (3.68 of 4.6);
  in2 70; return vias 50 (GND unjoined 8); gnss 1; rules 5 of 11 (ep_vias 18, gnd_pad_via 105, fast_via_gnd 43,
  fast_se_via 94; launch_void PASS); labels 0; POURS DROPPED +3V3_RF In4 3 (as E11).
- 08:09 r13e (rework on e13e s4, rip ETH_RXD1,SM_VT, SRC_COPPER=1 WALLED=1; board e092eced): REJECT by the keep rule:
  pieces rc 3 (one net worse: Net-(R523-Pad1) 0 -> 1), drc_gate rc 0 (PASS, nothing new), four rc 0 (all WHOLE).
  114 / 170 -> 108 / 160; closed SM_VT, CLK_SM_N, ADC_VTUNE, BAND_B_V1, Net-(C515-Pad1), Net-(Q501-G), TRIG_OUT; SD_D3_J,
  SNS_SCL, SNS_SDA, SPI_SCK one link fewer. SM_VT and R523-Pad1 swap at U1403 / U504 (both leave by the same F room).
  The walled-set stage was undone (1 -> 2 of 2): ETH_RXD1 walled at R1110.2 in 152 steps by ETH_RXD2's and ETH_RXD0's
  pads and ETH_RXD3's route (spot 2 as the base); SM_VT at U1403.8 in 476 steps on B by SM_QB / SM_CKB pads, a planned
  HEAT3_SET via and HEAT1_SET's route.
- 08:1x the final patch is v7. patches/e13_placement.patch is now v7 (51b65bf1, = e13_placement_v7.patch); the v3 file
  renamed e13_placement_v3.patch (84cde123). Seed and rework boards kept in e13/boards/seeds/ (e13a-e13e, r13b, r13e).
  Pruned runs/p13a, p13b_v1, p13c, p13e, p13g (p13d, p13h kept), trees pa/, v4/, v5/, v6/; plan/ (v3, its tools used
  by four.py and measure.sh) and v7/ (the final) kept. Every E13 ledger line closed. E13 done; report sent.

## E15 (2026-12-19, from 08:2x): the spot-2 +3V3 rail keep-out, plan builds only
Ticket (coordinator, after "E13 accepted"): a gated gen/ patch, drafted on ECP5 ad833b7 (not the batch), that keeps the
rail plan's +3V3 trunk off the strip under R1110.2 / R1111.2 so ETH_RXD1 / ETH_RXD2 get via spots like ETH_RXD0 and
RX_CTL; checks (a)-(c) against a0b7a6d7 with (b) as ruled 08:17 (a re-laid item matched by a shared copper item);
(c) targets ETH_RXD1, ETH_RXD2, PHY_RX_CTL, ETH_RXD0, ETH_RXD3, ISNS_3V3, +3V3 no more pieces; check the plan itself
(where the trunk goes, its length, +3V3's reach); local keep-out in the rail plan's data/code, no board-wide ordering or
cost change; no seed routes; stop if two drafts fail (c).
- Dir e15/ (scripts copied from e13, gt/ copied; boards/allc and m/allc the base's gate and pieces). Tree e15/plan
  (setup.sh: ECP5 ad833b7 archive, own git root, 0 symlinks).
- Cause found: the trunk is not the rail pass's. It is +3V3's first power hop, routes.power_hops "+3V3 R1321.1 -> U1419"
  (sizing 1.74 A, 1.5 mm, F/B only, laid whole so never logged), before every fan-out and before crowded_pad_vias, which
  is what gives each pad 2 of R1107-R1112 its via at y 53.98. Base trunk: hub (92.6, 55.6) -> B (92.1, 55.6) -> (91.04,
  54.54) -> (81.86, 45.36) -> y 44.3 west -> x 42 south -> U1419.1; 126.8 mm at 1.5 mm (netgraph.py).
- Design: gen/in4_plan_v6.json "keepouts" [{name, nets, box (placement frame), anchors, why}] (refused loudly if an
  anchor moved, as the polygons); gen/railplan.py hold()/release()/held_copper()/keepout_lines(): while a hop of a named
  net is laid, the box is an obstacle in every class grid on every layer (CLEAR + the class half width: copper and vias,
  not only centre lines) and a "<keep-out NAME>" rectangle in routes.local_copper (the hop's exact widening test);
  lifted after each hop. routes.py: 5 lines in power_hops and local_copper. Flag-off (RAILS_PLANNED=0) no effect.
  Box widened from the ticket's x 89.6-91.6 to the whole receive row's pad-2 via row (KiCad x 88.6-94.6, y 53.6-54.6):
  the hop runs before crowded_pad_vias, so the narrow strip would have left ETH_RXD0 / RX_CTL / RXC's spots open to
  the diverted trunk.
- Scripts: gatecmp.py applies the ruled shared-item match and prints matched pairs (on e13 p13h it matches the GND neck
  by Track [GND] B.Cu 1.3448 mm (69.504, 162.45): PASS, as ruled); netcmp.py e15 targets; ripple.py e15 box; netgraph.py
  (trunk path by length over >= 1.4 mm tracks; pad reach with filled zones).
- 08:34 p15a (draft a, e15_keepout_a.patch 0881a0ce; pgid 462023, core 25) ENDED 09:11, board 9aad79f0, gate 9.
  Hop log: keep-out held for 6 +3V3 hops; crowded_pad_vias 142 -> 144 (ETH_RXD1 and ETH_RXD2 stubs at R1110.2 /
  R1111.2, like ETH_RXD0 / RX_CTL / RXC, which keep theirs; PHY_RXD3 gains one). Trunk: hub -> B (91.4, 56.8) -> west
  y 56.8 (south of C1335) -> (86.0, 56.8) -> diagonal to (76.8, 47.6) -> north x 76.8 -> (76.0, 44.3) -> base path;
  129.4 mm (+2.6). +3V3 reach (tracks, vias, filled zones): 308 pads in R1321.1's component as the base, none lost.
  (a) 635 / 671 (inside 96 / 98, outside 539 / 573); (b) 4 counted + 5 zone, 0 new (PASS); (c) targets all as planned
  (+3V3 4 -> 4) but FT_RTS_N newly in pieces (0 -> 1): the trunk's x 76.8 run covers its via spot (76.2, 46.4) east of
  R1215 (B), walled in at R1215.1 (121 steps). (c) FAIL.
- 09:23 p15b (draft b = a + keep-out ft-rts-escape, KiCad x 75.9-76.6, y 45.4-47.4; e15_keepout_b.patch a3b0762a;
  pgid 473111, core 25) ENDED 10:01, board 45829586, gate 9. Both keep-outs held for 6 +3V3 hops; crowded_pad_vias
  145 (ETH_RXD1, ETH_RXD2, PHY_RXD3 gain theirs; ETH_RXD0 / RX_CTL / RXC keep theirs). Trunk as a, its north run at
  x 77.6 (clear of FT_RTS_N's via spot): 130.4 mm (+3.6), 1.5 mm, B/F, 2 vias as the base. Reach: 308 pads, none lost.
  (a) 618 / 659 (inside 96 / 98, outside 522 / 561); (b) 4 counted + 5 zone, 0 new, 1 matched pair (the GND neck at
  (70.50, 163.45), shared Track [GND] B.Cu 1.3448 mm (70.496, 162.45)): PASS; (c) targets all as planned, none newly
  in pieces, 418 / 760 = base: PASS; four WHOLE; REFUSED lines as the base. But the ratsnest 765 -> 766
  (route_kicad_pieces --base rc 3): a new 3.7 mm2 GND top island holding C732.2 (KiCad (68.24, 146.16), "no room for a
  stitching via"), closed by the rail pass's +3V3 join at U901 re-laid at x 69.5: ripple 90 mm from the keep-out.
  GND's KiCad links 17 = base (the router's 198 -> 199).
- e15_keepout_b.patch applies to copies of e12/camp's railplan.py / routes.py / in4_plan_v6.json (git apply --check 0).
- Stop rule: a failed (c); b passes (c) as written with the C732.2 caveat; no third draft. Recommendation: b as the
  candidate, held for a seed check after the batch campaign (ETH_RXD1 / ETH_RXD2 to close, no target worse, C732.2
  grounded on the routed boards); not to be installed on the plan alone. Ledger lines closed. Kept: e15/plan (draft b
  applied), runs/p15a (pkl removed), runs/p15b, boards/p15a, boards/p15b, out/, m/. E15 done; report sent.

## E15 seed check (2026-12-19, from 10:1x; the coordinator's ruling: draft b on top of the batch, rule set first)
Ruling: tree e15/bt = ECP5 30143d8 + e12/patches r121_place, r121_gen, d1_r1428_u303, ep_ties_side, trace_u712 + e13
e13_placement (51b65bf1), e13_in4_c1476 (e0a3a503) + e15_keepout_b (a3b0762a); plan checks (a)-(c) vs e13p (pcb
1f3b8493) with the shared-item match; routes = route_campaign8 seeds 4-6 at E11 settings like agent 23's batch
campaign; pass rule (1) drc gate 0 every seed, (2) ETH_RXD1 and ETH_RXD2 each joined on >= 2 of 3, (3) median links
and nets in pieces no worse than the batch's, (4) no batch target (U1405.14, U1404.14, U303.14, AIN3) on fewer seeds,
FT_RTS_N wherever the batch joins it, C732.2 grounded on >= as many seeds; stop rule: another net walled by the moved
trunk -> report, no third box (next would be the general form). No rework; nothing committed; nothing in the ECP5.
- mkbt.sh: bt built (archive 30143d8, git init, no commit; git apply --check then apply, in order). Before draft b:
  placement ce6ec995 and in4 46035038 = camp; railplan a27a7a68, routes 2ed93996, routing cde66806 = camp; all 70
  files of camp's code_md5.txt identical. Draft b applied clean (railplan 95a09d71, routes 5212d2d5, in4 11d1ac21).
- 10:10 p15c plan (pgid 482261, core 25) ENDED 10:49, board 3ab51011, placement gate 8 (e13p 7). Both keep-outs held
  for 6 +3V3 hops; crowded_pad_vias 145 (e13p 142). checks_bt.sh p15c: (a) 697 only-in-base / 675 only-in-variant;
  (b) 3 counted + 5 zone vs 3 + 4, 0 new counted, 1 matched pair (GND neck (70.50, 163.45), shared Track [GND] B.Cu
  1.3448 mm (70.496, 162.45)): PASS; (c) 417 / 755, ratsnest 761 = e13p, targets ETH_RXD1 1, ETH_RXD2 1, PHY_RX_CTL 0,
  ETH_RXD0 1, ETH_RXD3 1, ISNS_3V3 0, +3V3 4, FT_RTS_N 0, all as planned, 0 newly in pieces: PASS; four WHOLE;
  REFUSED lines as e13p; U1405.14 / U1404.14 / U303.14 main, AIN3 WHOLE, FT_RTS_N WHOLE, C732.2 NOT main (as e13p).
  Trunk (netgraph >= 1.4 mm) 130.36 mm vs 126.81 (B/F 1.5 mm, 4 via visits). Reach: KiCad connectivity 314 pads from
  R1321.1 on both, identical sets; netgraph's own HOME 308 -> 304 (C1039.1 C511.1 U506.4 U506.5: a later +3V3 hop's
  0.2 mm In4 run at x 109.5 is laid elsewhere; KiCad joins them through the zones). out/reach_p15c.txt.
- 10:56 routes launched (run_seeds.sh, slice 21,22,23; agent 23's campaign had ended 10:43): s4 494215, s5 494218,
  s6 494221, waiter 494246 (ledger). Coordinator told (plan checks done, PGIDs). Next: per gated seed measure_seed.sh
  sN <seed dir> m/e13p/pieces.json then collect.sh N > out/collect_sN.txt; judge vs e12/out/collect_s4-6.txt.
- 11:0x the coordinator: E15b plan checks accepted; the batch accepted (DECISIONS ~11:0x) but it worsened the timing nets
  (Q2 lane 1 In2 141 vs 84 mm, lane match 100-200 ps; LOOP1 5 vias, -52..-73 ps; SQ_N R181.2 unjoined; DET_A and
  Net-(U501D--) newly in pieces). Two reported-only items added (the pass rule unchanged): (1) per seed the lane match and
  pair_skew rows of Q0/Q2, LOOP0/LOOP1 (+ loopback sums), SQ, CLK_SM, INJ0/INJ1 against the batch's same seed, flag newly
  FAIL or > 5 ps worse (timing_cmp.py, now a section of collect.sh; collect also lists SQ_N and Net-(U501D--));
  (2) (e) on p15c: agent 23's blockers.py / blockers_all.py with OLD_ROUTED = batch s4 (78bd279b), control e13p
  (blk.sh, pgid 495263, ENDED 11:01; out/blk_summary.txt): new in p15c vs the control: Q2 +3V3 vias (41.90,98.10)
  (41.28,97.02) and HEAT2_S4 tracks (44.20,100.00) (44.20,101.60); CLK_SM HEAT2_S4 tracks (44.20,100.00) (45.10,99.10)
  (45.40,99.10); INJ1 +3V3 track (36.00,52.70); Q0, LOOP0, LOOP1, SQ, INJ0 as the control. Not hop copper; ripple
  ~140 / 98 mm from the keep-outs. LOOP0/LOOP1 have no In2 path (blockers.py stops on it, exit 1; blockers_all covers).
- 11:03 measure_all.sh (pgid 498556) waits for "gated e15/sN" and runs measure_seed.sh + collect.sh per seed.
  Next after E15b's report: E16 (timing nets independent of the plan's re-lay); not before the coordinator's ticket.
- ~11:5x the coordinator (DECISIONS ~11:5x): check (b) gains a second match outside the change's 10 mm boxes only (same
  type, nets and layer; the same reported actual value to 0.0001 mm; within 2 mm) -> displaced, not new; inside the
  boxes only the shared-item match. Added to e15/gatecmp.py for E16 (old copy in scratchpad gatecmp_v1.py): --boxes
  "x0,y0,x1,y1;..." (KiCad mm) or --var e15 (draft b's two keep-outs), --margin (default 10); off with no boxes; both
  items wholly outside the grown boxes; actual equal at the report's 4 decimals; 2 mm between position centroids; pairs
  printed "PAIR MATCHED" / "PAIR DISPLACED" with what they share. Synthetic tests (13 cases: shift 1.0/1.9 -> displaced,
  2.1 -> new, inside a box, actual +0.0001, other net / layer / type -> new) as intended. E15's boards unchanged:
  p15c vs e13p, p15b / p15a vs allc: 0 displaced, 0 new. Also: the batch installed in the ECP5 as 3a56e6e; ECP5 HEAD
  0207c6e; the coordinator's U712.6/U812.6 hook-net fix routes on core 19; E15 routes unchanged.
- 12:44-12:54 seeds gated (s4 c316a0e0, s5 2f1cfba5, s6 3209e3c2; builds ended ~12:37-12:39); measure_all ENDED 12:55
  (collect rc 0). judge.py (out/judge.txt) against agent 23's batch (e12/out/collect_sN.txt, np_sN.json):
  nets / links in pieces e15 111/163, 115/170, 110/160 vs batch 106/161, 105/159, 103/154 (signal 101/118, 105/125,
  100/116 vs 96/113, 95/113, 93/108; rail+GND 10/45, 10/45, 10/44 vs 10/48, 10/46, 10/46); drc gate 0 on all six.
  Rule: (1) PASS; (2) ETH_RXD1 3/3 (batch 1/3), ETH_RXD2 3/3 (batch 2/3) PASS; (3) median links 163 vs 159 FAIL,
  median nets 111 vs 105 FAIL; (4) U1405.14 / U1404.14 / U303.14 / AIN3 3 vs 3 PASS, FT_RTS_N joined on every seed
  PASS, C732.2 0 vs 3 FAIL ("tidy: no room for a stitching via in the F.Cu island at (68.30, 146.16) (pads C732.2)"
  on all three e15 seeds, none in the batch: the p15b plan caveat). Verdict FAIL.
- Stop rule (stopcheck.py, out/stop_sN.txt; nets in more pieces than the batch's same seed, pad distance to the moved
  trunk, walled-in blockers, and the batch route under the moved trunk): s5 SDRAM_DQ10 (U1001.C17 | U1002.45) walled
  at U1002.45 (79.75, 52.80) in a 165-cell F pocket KiCad (78.9-80.9, 52.3-53.2), no copper; its batch escapes on all
  three seeds were vias at (82.60,54.10) / (81.40,52.80) / (82.60,53.40), 0.0-0.49 mm from the moved trunk's
  centreline (now under the 1.5 mm diagonal (84.94,55.74)-(78.66,49.46)); e15 s4 / s6 squeezed a via at (80.90,53.20),
  1.06 mm off it. The +3V3 plan copper within 2.5 mm of U1002.45 differs from e13p by that diagonal only. U1002.45 is
  an SDRAM pin, not a two-pad passive, and gets no fan-out via ("fan-out lines without a via" in both campaigns), so
  the general form as worded (crowded_pad_vias' spots) would not hold it. No third box (stop rule). Other flags not the
  trunk: SNS_SDA s5 (the split-off pad TP1405.1 157 mm away), PMCU_SCL s5/s6 and SDRAM_DQ0 s6 (+3V3 plan copper by the
  FPGA / the unmoved trunk west part, identical in e13p), Net-(U501C--) s6 (133 mm away).
- Timing (out/timing_sN.txt): s4 5 flags (LOOP1_N and CLK_SM_N unjoined -> ERROR, INJ1 newly FAIL +209.5 ps, INJ0
  16.3 ps worse); s5 3 (CLK_SM_N unjoined, INJ0 5.4 ps worse, lane mismatch 142.6 vs 100.6); s6 3 (Net-(U103-Q2_N)
  unjoined -> Q2 and the lane match ERROR, CLK_SM_N unjoined). Better: lane mismatch s4 144.1 vs 184.9; LOOP1 s5
  PASS (+0.0 vs -52.0), s6 -28.5 vs -72.6; SQ_N joined on s6. (e)'s prediction (new plan copper on Q2, CLK_SM, INJ1
  paths) matches. timing_cmp.py fixed for a lane-match ERROR row (s6).
- Pruned the 5 .pkl caches (runs/p15b, p15c, seeds). Ledger lines all closed; nothing of mine running. Kept: e15/bt
  (591 M, the seed boards), runs/p15c, boards/, m/, out/.

## E16 (2026-12-19, from 13:0x): contain the ECP5 plan's board-wide re-lay (the coordinator's ticket)
- Base: ECP5 0207c6e (= 3a56e6e's code, the batch installed); base plan board e13i/runs/plan (ff206d00).  Trees e16/plan
  (unpatched, 0207c6e) and e16/loc (+ e16/patches/e16_local_v1.patch, then edits in place for v2); each its own git root,
  0 symlinks; nothing in ~/pcbs/DroneChirp-ECP5, nothing committed.
- Design (gen/localplan.py + hooks in routing/router/routes/railplan, default off):
  DRONECHIRP_PLAN_DUMP=<json> (any build, read only): the plan stage's end state: every track/via exact (nm) with its
  router flag, in router order; the plan's pours as their Router.zone calls; every pad.  DRONECHIRP_LOCAL_PLAN=<json>
  {"dump", "boxes" (KiCad mm), "join"}: held copper = the dump's tracks/vias outside the boxes (cut at box edges), held
  pours = the dump's pours wholly outside, replayed; changed pads must lie inside a box with a 1.5 mm clearance zone or
  the build stops.  Guards while the plan stage runs: (1) new copper outside the boxes + join taken out / cut as laid,
  (2) _kill refuses held items, (3) in-place / cut-and-relay passes skip held items, (4) Grid.route keeps to the boxes
  (corridor), (5) new pours wholly outside not added.  Released where the plan stage ends (before trial/autoroute), so
  the tail (bridge width step, orphan pours, ground fills, voids) and board.py's post-steps run as in the base.
- Runs: p0 = baseline unpatched (pgid 532646, core 25); p1 = test 1, patched flag off + dump (pgid 538877, core 23);
  base_measures (pgid 539995, core 24): pc.sh + measure.sh on ff206d00 with e16's tools.
- Tools: e16/outcmp.py (locality: out-of-box items vs base; violations = differing out items of nets that do not cross
  a box edge; sanity: base vs base 0, base vs E15b's p15c 306 violations), e16/pc.sh, measure.sh, gatecmp.py (--boxes),
  netcmp.py (e16 targets), cfg/t2_noboxes.json, cfg/t3_dogleg.json.
- 13:2x-14:3x: p0 (unpatched) = ff206d00, 0 diffs.  Test 1 PASS on v1 (p1) and v2 (p1b, format-2 dump c6a43517, code
  5956c7a6; same content as p1's).  The coordinator accepted the design (dump = a versioned build input; md5 printed;
  refused unless the json states the dump's code md5, or DRONECHIRP_LOCAL_PLAN_OVERRIDE=1; MISMATCH counts per pass in
  every report; the GND-neck file-order note for DECISIONS).
- Test 2 trial p2a (v2, p1's dump, override): plan stage clean (12568 held, 0 changed/gone/new), guard 1 2650 match /
  1085 MISMATCH (the passes' own state-dependence on the base's finished copper: the noise floor; later tests read
  against it with e16/mmdiff.py).  Result 7/7 items: Net-(T201/T301-Secondary) (two 1 nm-apart duplicate lines; tidy
  keeps the first in file order, and KiCad writes tracks in uuid order) + 5 GND fills.  -> v4: dump format 3 carries
  every uuid; held items get the base's uuid (SetUuid); KIID reseeded (4881+16) before the import.
- v3 (lane guard reads held lanes; pour MISMATCH / STALE) and v5 (the coordinator 14:5x: "release" list = nets whose
  held copper is dropped and laid fresh inside the boxes; the import stops on a cut net whose pads all lie inside the
  boxes (DANGLING CUTS) unless released / override; LEFT DANGLING count at the plan's end; pad compare per (ref, number)
  as sorted lists (FL21xx's eight unnumbered pads: v3's dict compare failed p2/p3 at the import); the 20 GND vias made
  before plan_and_route already carry the dump's uuid (KiCad asserted RebindItemUuid duplicates): held as made, by
  uuid, not made twice; pre-plan copper the base's plan took away is removed at the import).
- Patches: v3 d0986f21, v4 91e4bce7 (localplan 06b65c67), v5 75de746b (localplan 904e29ef; routing/router/routes/
  railplan as v3).  Trees: loc4 (v4: p1c = test 1 + format-3 dump 59328653, code beefeca7), loc5 (v5), dg4 (v5 +
  dogleg_net), sd4 (v5 + e14 site-D place/in4/in4_corner/gen2); loc3 is scratch (diagnostic edit), plan = unpatched.
- 15:06 p2b (test 2, loc5, cfg/t2v4_noboxes.json), p3b (test 3, dg4, t3v4_dogleg.json), p4 (test 4, sd4,
  t4v4_siteD.json; the json states the dump's producer code md5 beefeca7, so gen2's gen change needs no override).
  Imports: p3b and p4 no dangling cuts; crossing nets listed in their logs.
- 15:11 p1c = ff206d00 (test 1 on v4).  15:43 p2b = ff206d00, 14149 = 14149, 0 diffs: TEST 2 PASS (v5); the coordinator
  checked it himself.  Guard 1 per the log line: "2650 matching held copper, 1085 MISMATCH" (the tsv's 3765 rows also
  hold 30 pour matches: quote counts from the log line).  p3b (test 3, v5): outcmp 0 violations, out items identical.
  p4 (test 4, v5): six pair lanes (RX2 OUT0 OUT1 OUT3 REF_MON DLY_OUT) refused across the box (the coupled router lays
  a pair pad to pad; its anchors were held vias far out), the cut lane pieces then trimmed by the refill's tidy;
  ROW_BD_IN / PLL_CSB laid in the join band (3 violations); two pours STALE by renumbering (RF-A-3 deleted).
  p6a/p6b release demo (U1419 box): p6a stopped on ISNS_SMP as designed; p6b laid SMP_FBPG locally, 16.2 mm (F + In2,
  2 vias) vs the base's 98.7 mm ring (but the same lane trouble).
- v6 (e16_local_v6.patch 620d3efc; localplan e6afe32f, routes 23f90bc0): region = boxes + join squares round cut ends
  only; lanes.json lanes held whole (inside the boxes too) unless a net of the lane has a changed pad, is released, or a
  held item near a box comes within 0.2 mm of a changed pad's new place (test 4: DLY_OUT, via (75.90, 167.40) by
  R1430.2); the lane pass prints "held whole"; pours matched without the name (renamed listed); LEFT DANGLING over every
  net the boxes touch.  v7 (24dab7a3; pairs.py abd16262): a cut pair's ends anchored inside the region (pairs.ends).
- 16:16 p2c (test 2, v6, loc6), p3c (test 3, v6, dg6), p6c (release demo, v6); 16:20 p4c (test 4, v7, sd7).
  checks.sh NAME BOXES TREE CORE = all checks into out/checks_NAME.txt.  pairgap (pg/, agent 23's 116e98a3): base 0,
  p3b 0, p4 0 group pairs.  pg/corrbox.py (corrcheck 3854b99d + OUT flag): on the base with test 5's boxes, no
  corridor conflict lies outside the boxes.  patches/e17_corridors_draft_on_e16.patch aa737ef0 = 914e31c1 with the
  last hunk's context moved past LP.finish (same added lines).  cfg/t5_siteD_e17.json 43cf7edd: the test 5 draft.
- 16:53 p2c = ff206d00 (test 2 PASS on v6).  p3c (test 3, v6) checks (out/checks_p3c.txt): locality 0 violations, 1 join
  stub; +3V3_RF rail-plan pieces 5 -> 3; MISMATCH above the floor 475 (rail_pass +3V3 228, plan_and_route +3V3 223);
  (b) 1 new item in box 1 (U412.16 +3V3_RF 0.1146 mm); (c) PASS; pairgap 0.  The coordinator (~18:xx): locality, target,
  (c), pairgap PASS; (b) FAIL stays.  Rule from now on: a new gate item in a box -> find the pass (removed/laid tsv),
  what it narrows against, why the full re-lay has none; (i) held copper just outside the box -> grow that box once
  to cover the item + 1.5 mm (logged in the cfg); (ii) the change's own copper -> the change owner's defect (dogleg:
  the coordinator; site D: agent 23's patches, fixable in a copy with a note); no second growth without a ruling.
  The installed patch version must pass tests 1 and 2 on its own md5.  Keep lanes held whole.
- p4c (test 4, v7): locality 0 violations; E14 targets all met (check4.sh: +3V3_RF 1 piece, U1405.5/.7 C1437.1 in it;
  both paddle vias; DCLK_T via; DCLK nets whole; DCLK_DECL 35.48 mm 4 vias vs 21.73); (b) 1 new: +3V3 F.Cu held cut
  piece (81.40, 150.20)-(81.40, 152.812) ending 0.305 mm from the in-box via (81.50, 153.10): the join segment not laid
  again (the cut end overlaps the via's edge) -> rule (i) candidate; (c) DLY_OUT cut (v7: 0.2 mm lane clearance) + GND
  16 -> 17.  p6c (release demo, v6): SMP_FBPG 4.1 mm, R1402.2 walled in by the held GNSS_EN lane (1 join left).
- v8 77bc3e88 (lane clearance = router.CLEAR 0.16), v9 1e181928 (pours matched without name and pour number; shared
  pour-number warning), v10 ada0e294 (localplan 265c8ea2: local_plan_laid.tsv, every new track/via by its pass).
  Trees loc10 (v10), dg10, sd10.  17:1x p1e-p4e (tests 1-4 on v10; v8's p1d-p4d killed).

- 17:43 v10 results.  p1e (test 1) and p2e (test 2) = ff206d00, 0 diffs: TESTS 1 AND 2 PASS on v10 ada0e294 (p1e's
  dump 0b7f5975 = p1c's content but code_md5/code_files).  p3e (test 3) = p3c in every check (out/checks_p3e.txt).
  p4e (test 4, out/checks_p4e.txt, check4_p4e.txt): 0 violations; "12268 held items (0 changed, 0 gone), 371 new ...
  0 outside"; DLY_OUT held whole; (c) PASS (+3V3_RF 2->1 better, GND 16->16); pairgap 0 (e14e's OUT0_P/OUT3_N gone);
  lane census 2575 (+22 RF-A-2); LEFT DANGLING 2 = hooks 2/3's stale +3V3 switch tracks (base state; the dogleg's
  defect); DCLK_DECL 7.16 mm 0 vias; (b) 1 new (the +3V3 cut piece vs via (81.50, 153.10)).  E14 target MISSED on
  v10: C1437.1 not joined (the RF-A-2 B.Cu jumper walled in by the held DLY_OUT vias (75.90, 167.40)/(76.10, 168.10);
  e14e's via spot (73.80, 166.10) blocked by the held PPS_GPSDO In5 lane x=74.10; plan_and_route's via (72.30, 164.60)
  0.2 mm outside RF-A-2's west edge, removed by tidy as dangling).  Sent to the coordinator for a ruling.
- (b) answers sent: test 3 = route_power's +3V3_RF diagonal grazing U412.16's rounded corner (~0.03 mm overlap), all
  new copper -> rule (ii), the coordinator's (dogleg owner); test 4 = held cut piece vs plan_and_route's via -> rule
  (i): cfg/t4v10_siteD_g1.json e668a0be (box 0 grown once: [79.775,148.6,83.225,154.825], reason in _growth),
  17:51 p4f (core 25).  17:57 p1f/p2f: tests 1/2 on loce17 (v10 + E17 patches aa737ef0 + 09c9fffe, flags off).
  Test 5 tree sde17 (sd10 + both E17 patches) and cfg/t5_siteD_e17.json bb8d9917 (7 boxes incl. the carried growth)
  drafted with a pass rule and sent; waiting for the coordinator's rule before running.
- 18:2x-18:4x p4f (growth): (b) PASS but (c) FAIL +3V3 4->5 (the growth cut the +3V3 F.Cu hop at x=79.775; no pass
  re-laid the leg to the via (81.50,153.10); RAIL PLAN LEFT +3V3 6->7).  p1f/p2f (loce17 = v10 + E17, flags off) =
  ff206d00, 0 diffs.  C1437.1: revb_copper refused its in-pad via against the held PPS_GPSDO In5 lane (0.30 mm); RF-A-2
  one island, joined to main by near_pass's In4 link (not the jumper).  Fix e16/patches/e14_siteD_c1437_via.patch
  83ce0742 (via to C1437.1 + (-0.18, +0.20); clears PPS 0.175, R1440.2 0.174); p4g (fix + growth): 0 refused, C1437.1
  joined, +3V3_RF 1 piece.  Pipeline seeds/ (run5, measure_seed, collect5, judge5) checked on the batch's own seeds
  (106/161 105/159 103/154, Q2 141.61, LOOP1 5/5).  Batch routed pairgap: s4 7/30.2, s5 7/25.0, s6 8/36.7.
- Coordinator ~18:5x: box [6] dropped (test 4's (b) item -> agent 25's graze repair, as test 3's); C1437.1 fix accepted;
  test 5 now with box 0 only (cfg/t5_siteD_e17.json 530dd8c9, 6 boxes); p4h (fix, box 0 only) = test 4's final; v11
  design owed with test 5's report: a final rejoin step inside the boxes for box-crossing nets with more pieces than base.
- 18:37 test 5 launched: p5a (plan, core 22), e16t5 seeds 4-6 (slice 23,24,27, waiter 623577), measure_all5.sh.
- 18:38 p5a and seeds stopped at the import: DANGLING CUTS /SQ2_P (3 pads all in the boxes).  SQ2_P released (cfg
  9ea01c28; the coordinator accepted).  18:42 p5a relaunched (625455, core 22), 18:44 seeds 4-6 (625937/40/43, waiter
  625968), measure_all5 626198 (reads campaign.log only after the last launch; skips seeds with no board).
- 19:14 p4h (test 4 final, box 0 only + C1437.1 fix): 0 violations, 0 outside, (b) 1 = the +3V3 graze (agent 25),
  (c) PASS (+3V3_RF 2->0 links), E14 targets all in +3V3_RF's main piece, lanes 20 held whole.
- 19:22 p5a (TEST 5 plan) done, checks out/checks_p5a.txt, check4_p5a.txt, out/blk/*p5a*, corrbox_p5a.txt:
  (a) FAIL as written: outcmp VIOLATIONS 1 = SQ_N via (71.1,179.4)'s In6 antipad regrown from the floor 0.8 to its 0.9
      target (the released SQ2_P's B.Cu leg (72.4,182.2)-(72.4,179.7) that shrank it is gone; bbox now 0.058 mm into
      box 3); 2 new outside = +2V5_CML tracks moved out of the region by _widen's sideways shift (routes.py 4891, not
      guarded: (74.9,168.7)->(74.9,169.0) w 1.0 B.Cu; (86.85,164.2)->(86.85,164.4) w 1.0 In4); LEFT DANGLING 3 =
      hooks' 2 + REF_FILTA (U101.1 escape's held 0.78 mm piece + via; base tidy removes the same items).  0 changed,
      0 gone, STALE 0, no refusal.  MISMATCH only in test 228 (rail_pass 88, plan_and_route 88: +3V3, 20-25 mm out).
  (b) 1 new = the same +3V3 graze as test 4 (agent 25).  (c) FAIL: newly HEAT3_S4 1 (box 1's corridor keep-outs
      wall its re-lay; STAMP HEAT3_S4 walled in, F keep-out 97) and SMP_FBPG 1 (allowed, 1 join); worse +2V5_SMP 2->3
      (U1420.8/.9 walled by the released ISNS_SMP's new route); better +3V3_RF 2->1 links, GND 16->15.  (d) four same.
  (e) corrbox: all 4 corridors refuse nothing.  blockers_all on s4 paths, new (all inside the boxes): Q2 GND/+3V3/
      SQ2_P vias; LOOP1 +3V3 4 tracks 3 vias; INJ1 +2V5_SMP 2+2 (SMP_FBPG's 8 gone); CLK_SM GND, +3V3_RF vias.
  E14: FAIL: +3V3_RF in 2 pieces; U1405.5/.7, C1437.1, U1405.14, U104.5 ... in the second.  Cause: the box 0 / box 1
      gap (0.89 mm) holds a cut fragment of the RF spine (77.6,168.739)-(77.6,169.63) with two cut ends; when
      POWER HOP R495.2 -> U1404 ran it was in no group (box 1's leg came later) -> NOT LAID; tidy then trimmed box 1's
      dead-end leg back to (77.5,183.2).  DCLK targets and planned vias as p4h.
  E17: 4 corridors held (plan 1 power 1); no LOCAL DETOUR line (SMP_FBPG's F try walled in from R1402.2 by GNSS_EN's
      lane, as p6c); SMP_FBPG 4.1 mm F (base 98.7 ring).  SQ2_P 5.0 mm B3.4/F1.6 1 via -> 3.2 mm B1.5/F1.7 1 via.
      pairgap --plan 0 pairs; SQ fast copper 24.3 -> 24.7 mm.  Lanes 20 held whole; census 2575; LANE GUARD 4160.
- Coordinator ~20:xx rulings on test 5: (a) antipads are derived copper (a held via's hole may grow toward its target
  when its limit was in a box/released; list every change); _widen's sideways shift = FAIL, fix in v11; REF_FILTA
  dangling until v11's rejoin, then 0.  (b) agent 25's graze repair (accepted, narrowed) offline on p5a.  (c) HEAT3_S4
  FAIL: must be whole in the plan, crossing via E17 table change (agent 23 finished: table ours, copy with a note);
  +2V5_SMP 2->3: released nets laid after the power passes; +3V3_RF split: bridge-piece rule.  (e) accepted; INJ1 judged
  on the routed seeds.  v11 scope: rejoin, bridge pieces, _widen guard, released-after-power, HEAT3_S4 crossing; tests
  1 and 2 on v11's exact md5 before test 5 re-runs.
- 20:02 (b) graze repair on p5a (gz/run_gz.sh; apply.py df11f6d7 with test 5's gen on its path): "6 stubs added ...
  0 in scope" left; pc.sh rc 0 (a2f1f0f1ce18); gatecmp "base 3 counted + 4 zone; variant 1 counted + 4 zone", "new
  counted items: 0 -> PASS" (the +3V3 item at (81.40,150.20)/(81.50,153.10) gone).  out/gz_p5a.txt.  Coordinator: (b) met.
- aplist.py (KiCad python: held-via antipad changes, base vs variant, from the ANTIPAD log lines + the base's limiter):
  p5a "held vias whose holes changed: 1; changes not OK: 0" (SQ_N (71.10,179.40) In6 0.80 -> 0.90, limit SQ2_P B.Cu in a
  box, released, gone).  out/aplist_p5a.txt.  Coordinator: "changes not OK: 0" is the line for every test from now on.
- HEAT3_S4 walls in box 1 (stamp HEAT3_S4__0): F = placement.BANK_KEEP channel B's rows rect (routes.py:4110; board
  (48.4,71.2)-(79.0,104.3), page x >= 78.4, F + via ban, bank_windows reopen); In2 = Q2 corridor's west legs + RX2_P's
  In2 track x 79.5 + planned vias; B = GND/+3V3 planned vias, U1403's B parts south of y 189; In5 = DLY_IN_N lane x 78.1.
  Crossing = E11's own path west of the lane (B via (71.1,177.3) -> In2 x 74.1 -> via (74.9,199.3) -> B to R532.2),
  0.6 mm; chanchk 0 conflicts with held copper/pads/corridor lines.  ISNS_SMP today: power_stages' route_power.
- heatchk.py (KiCad python: a heater string's widths per layer, Brooks/IPC-2152 dT as sim/pi/dc.py (10 C), A/mm^2 at
  0.50 A (cases_ecp5 HEATER_A) and 0.60 A (routes' note), fast copper within 0.5 mm of its inner run): base HEAT3_S4
  In2 10.68 mm at 0.600 (2.4 C / 3.4 C, 54.8 / 65.8 A/mm^2), B 27.57 mm at 0.600 (1.0 / 1.5 C); 0 fast items on In2.
  Coordinator asks these for the re-lay in test 5's report (E11's width is not automatically the re-lay's).
- v11 (trees e16/sd11 = sde17 + v11, e16/loc11 = loce17 + v11; routes.py hunks in both): localplan fa739eeb, railplan
  a1ffed83, routing cfeb6eab, timing_corridors 2fbdcdee (+ "crossings": HEAT3_S4 west of Q2 lane 1), routes sd11/loc11
  (getattr R._local).  (1) bridge pieces: held cut piece, >= 2 cut ends, no pad/pour, <= BRIDGE_MAX 2.5 mm of track:
  not held, strip in region (first draft had no cap and freed 39-item +2V5_SMP trunks of 42/62 mm: capped; p5d dev now
  frees +3V3_RF 0.89 mm and HEAT3_S4 1.99 mm, holds 8 longer); (2) released nets' route_power / local_first / route_net
  held while deferring, replayed in rail_pass after the small-via retry, before widening (per-net RELEASED lines);
  (3) rejoin at LP.finish vs dump format 4 "pieces" (rails at spec_of widths, others at their cut width; gnd, lane nets,
  USB/MDI/loopback legs listed, not tried); (4) _widen guard 1b (move_ok); (5) crossings held like corridor lines,
  lifted by the net's route_power (crossing_lift), not held again once lifted; strips in region.
- 20:09 p1g (TEST 1 on v11, loc11, PLAN_DUMP format 4) and p5d (dev run of test 5 on sd11, OVERRIDE with p1c's format-3
  dump: no rejoin; not the re-run) running.  Then p2g (test 2 on p1g's dump), then p5b (test 5 re-run).
- 20:35 TEST 5 routed seeds 4-6 (p5a's v10 plan): judge5 FAIL 9 criteria (out/judge5.txt): Q2 In2 P 106.52/106.52/106.63
  (E11 84.2, batch 141.6; vias 4/2), lane mismatch 101.4/99.6/98.2 ps, SQ_N R181.2 1/3, timing flags 2 each (INJ1 NEWLY
  FAIL + UNJOINED C802.2 C828.1 on all three -> the INJ1 rule FAILs; INJ0 worse by 20.4/9.4/14.1 ps), pairgap s6 1 new
  (RX1/TX1 F 2.70 mm), E14 U1405.5/.7/C1437.1/U1405.14 n.  PASS: gate 0, LOOP1 1/1 vias + skew (batch fails), SMP_FBPG
  16.4 mm, AIN3, medians 159/105, four (fixed seeds/four.py's tools path; REF_MON/OUT3/DLY_OUT whole).  HEAT3_S4 in
  pieces on every routed seed.  SQ: skew +0.9 ps; SQ2_P 3.2 mm 1 via (batch 5.0); SQ_P 28.9 mm 3 vias (batch 19.6, 1).
  Ledger: seeds/waiter/measure closed.  Coordinator: FAIL as written; works LOOP1/SMP_FBPG/medians/E6; INJ1 broken.
- Coordinator ~21:xx: (1) generated corridors for every timing net crossing a box (reference E11 s4 / batch s4), the 4
  hand-made stay; (2) Q2 diagnosis offline before the re-run; (3) release coverage as an import check (box 5 to 59.5);
  (4) BRIDGE_MAX accepted; (5) e19 pairgap in every report; re-run after tests 1/2 on the final md5.
- Done: localplan 4a302d08 (release_cover: SystemExit naming the shortfall unless cfg "release_drop"); cfg/t5_v11.json
  (box 5 x0 59.5, box 3 y0 179.2 for SQ2_P's base via (72.50,179.50), SMP_FBPG in release_drop: E17's ring);
  gencorr.py -> 7 GEN corridors (Q2 b0/b2, LOOP0 b0, SQ b3, CLK_SM b0, INJ1 b0/b2) in table 815a38d5 (sd11, loc11);
  corrbox: on p5a GEN INJ1 box 0 refuses the +2V5_SMP blockers, OUT 0.  q2diag.py: Q2's corridor west column taken by
  CLK_SM's coupled route (router's coupled stage, before Q2; In2 x 47.16/47.44 y 73.8-99.4), Q2's coupled search never
  starts (0 steps, E11/batch/t5 alike), P hops CLK_SM on F (2 vias in box), N U-turns south of it (y 102.2); E11 s4 had
  CLK_SM uncoupled -> Q2 84 mm.  Proposed (a) planned Q2 lane (recommended) / (b) reserve until own route / (c) cost;
  awaiting the ruling.  e19 pairgap (pg19/): t5 4/10.8, 4/10.8, 5/13.4 vs batch 7/28.2, 7/23.0, 8/34.7; s6 RX1/TX1 not
  exempt (0.65 mm in the field), new vs batch (0.725 mm there).
- p1g (fa739eeb) 20:45: board = ff206d00 (0/0); format-4 dump 094f0fa9 = p1c's copper/pads/zones + pieces (1118 nets).
  p5d (dev, old boxes): HEAT3_S4 whole, +2V5_SMP U1420.8/.9 joined, 0 outside, ISNS_SMP 2 (box-5 shortfall), DANGLING 3.
  Running: p1h (TEST 1, final code, 20:40), p5e (dev: t5_v11 + GEN corridors on p1g's dump, OVERRIDE, 20:46).
- 21:0x-21:3x Q2 lane built (coordinator ~22:xx: option (a)): routes.py _lane_path (fixed geometry laid exactly or
  refused; anchors, clearance via local_copper, region guard); e16/lanegeom.py -> gen11/q2lane.json (P In2 84.75 mm, 2
  vias; N In2 82.28, 4 vias); sd11 lanes.json 4a84de7e; table 8b0215a2 (Q2 lane 1 retired, 8 GEN); 13 boxes (cfg
  t5_v11q 64e073b7); pair_skew on t5 s4 with the lane: P 631.7 / N 631.8 ps, skew -0.0, In2 84.57 mm. p1h TEST 1 PASS
  (0/0, dump 5c99659b). p5e (dev): ISNS_SMP and SQ2_P NOT JOINED (+2V5_SMP / HEAT3_S4 walls after the deferral), 0
  outside, dangling 2 +3V3 (base has the same items: KiCad +3V3_RF, connected through the pour in base and p5e).
- Coordinator ~22:xx #2: v11b reserve (reuse crossing_lift), minimal release (a reason per released net), stop rule (hole
  count per dev run; 0 broken nets, none added), Q2 lane accepted, order v11b -> dev 0 holes -> tests 1/2 -> re-run;
  "0 steps" list to agent 25.
- 21:29 p5f FAILED (KeyError lane["corridor"] in planned_lanes for a path lane; fixed in v11b). 21:3x p1i stopped
  (superseded).  v11b (both trees): localplan c366964e (reserves(): released nets' base copper inside the boxes within
  1.0 mm of own pads, minus release_drop, moved-pad anchors and pieces that meet the change's new copper; replay lifts
  each net's reserve as its replay starts, the rest at its end), railplan 1140536a (reserve_add; hold skips a reserve
  whose nets are whole; crossing_lift logs "routed round it while held"), routes 369b2457 (sd11) / 7b8d78cd (loc11).
- Minimal release (e16/relreason.py, out/relreason_v11q.txt): ISNS_SMP meets nothing of the change (20/20 items inside
  the boxes): dropped.  SQ2_P: the HEAT3_S4 crossing passes 0.075 mm from its base fan-out via (42.50, 82.50): kept.
  Q2/Q2_N: the lane's nets; SMP_FBPG: release_drop.  cfg/t5_v11bdev.json 0af5d602 (release_why per net).
- 21:41 p5g (dev, minimal release) and p5h (DIAGNOSTIC: ISNS_SMP still released) running; holes.sh/holes.py for the
  hole count.  "0 steps" lines: E11 s4 (e11/camp/.../e11/s4/log.txt) 760 CLK_SM, 763 Q2, 773 OSCin; batch s4
  (e12/camp/.../e12/s4/log.txt) 773 Q2, 777 LOOP1, 779 G0_INJ, 783 OSCin; t5 s4 (e16/sde17/.../e16t5/s4/log.txt) 830
  Q2, 836 G0_INJ, 840 OSCin (s5/s6: 829/835/839).
- 21:49 p5g/p5h lane: "LANE REFUSED Q2" on rev B's planned Q2 start (revb_copper, laid before the lanes stage): Q2's own
  vias and In2 north start (42.38/42.88 -> y 60.40/60.90 -> x 45.0), Q2_GND via (42.05, 65.26), +3V3_RF corner vias
  (44.71, 67.05), (43.70, 69.10).  p5i/p5j (stopped after the lane line) gave the full refusal (routes: blockers named,
  print cap lifted).  lanepre.py (a lane vs a dev run's pre-lane code copper from local_plan_laid.tsv) reproduces it.
- Coordinator ~22:xx #3: Q2 lane v2 (rule: a path lane's pair gets no revb start; _lane_path reuses a same-net via;
  N's stair in the drawing; pass = lanepre 0, lanechk in-box only, laid in a dev run); stop rule on the KiCad count.
- v2: routes 627d4e10 (sd11) / 6ae9327e (loc11): _path_lane_nets(), revb_copper skips a path lane's pair (and its In2
  keep-outs), _lane_path via reuse + blocker/via-test detail.  mk_q2v2.py -> gen11/q2lane_v2.json 8b671601 (P west round
  +2V5_CML's via down x 40.95; N down x 44.2; N trombone in the U bottom at x 47.9-48.7, 1.824 mm): lanepre 0
  (out/lanepre_q2v2.txt), lanechk 17 items all in boxes (out/lanechk_q2v2_p5g.txt); pair_skew on t5 s4 with v2: P 645.0
  / N 645.0 ps, skew -0.0, P In2 86.46 mm.  sd11 lanes.json 79cff4e1 (gen11/lanes_q2v2.json); loc11's = loce17's (no
  path lane).  22:18 p5k (dev, v2) running.
- p5g (ruled cfg) router level: SQ2_P, ISNS_SMP, HEAT3_S4 whole; +2V5_SMP NOT JOINED (U1420.8/.9; STAMP: ISNS_SMP routed
  53); 0 outside.  p5h (diag): +2V5_SMP rejoined, SMP_FBPG NOT JOINED.  KiCad hole counts (holes.sh) running 22:20.
- 22:20-22:39 p5k refused v2 at (42.83, 64.84): the grid's net-blind pad via keep (Q2_N's own R113.2, cell gap 0.370 <
  0.385).  Ruled: a lane via on rev B's own planned via spot is tested as rev B's (edit_revbvia.py ce57e3e2: exact
  clearance, hole rule, In2 ban, edge, GND halo; the grid's keep waived only when the lane net's own pads alone explain
  it; another net's pad keep refuses, named).  p5l refused on my helper's PITCH margin (R117.2 GND): edit_padkeep.py
  0d77bf4c (the grid's rule at the cell centre).  routes 128caa18 (loc11) / ceb12afe (sd11).
- 22:39 p5m (sd11, t5_v11bdev, CORRIDORS=1, DETOUR 4.0) LAID v2 (log 218): "Net-(U103-Q2) B.Cu 0.50 F.Cu 3.52 In2.Cu
  86.46, 2 vias; Net-(U103-Q2_N) B.Cu 1.89 F.Cu 3.58 In2.Cu 84.17, 4 vias"; "1 planned lanes laid, 0 refused; 20 held
  whole".  Accepted.  edit_corrlog.py d98b06e0: corridors_hold logs one line per corridor per pass (held / NOT HELD +
  why); railplan 79609f0e (both trees).  IN4 JUMPER honours corridors (railplan 752 -> 508 over the class grids).
- Patches e16/patches/v11b (all against 0207c6e, verified by git apply on a fresh archive): localplan 9ebf1bf3, hooks
  16ab163d, railplan 9edeff9c, routes 845612ca (loc11), t5 table 489f20ef, lane q2v2 64df6ba2, series 733b1272; E21
  table e21_timing_corridors_v11b.patch 08b8feac (gen/timing_corridors.json 64932173, new file).
- judge21 SET (DECISIONS ~23:xx): seeds/judge21.py db84c45f (collect21.sh 23c51866, gateclass.py 601765b4, epaudit_e20
  740e19cb).  Pairgap: covered runs (both groups in fastgap.GROUPS, not both an exempt field's groups inside the field)
  none above -35 dB ('>' fails); uncovered and F/B no worse than the batch's same seed (groups + layer); mm below batch.
  Missing inputs (E6 legs too) -> INCOMPLETE.  Dry run on t5: INCOMPLETE (hold), out/judge21_dry_t5.txt.
- G0_INJ corridor (accepted): gencorr.py + cfg/e21_g0inj_box.json 0dda92d8 -> GEN INJ0 box 0 (58 lines, 8 anchors);
  at E11's hw 0.075 it misses CML-W's via (25.10, 53.70) (0.50 mm off, reach 0.46); corrpair.py 8a39d000 widens its 37
  G0_INJP/N track lines to fastgap.PAIR_REACH -> refuses the via (corrbox out/corrbox_e21b_base.txt).  E21 table
  gen11/timing_corridors_e21.json 64932173 (8b0215a2 + GEN INJ0 box 0); 67 anchors stand on ff206d00; none on site D.
- 23:04 pc21a (PGID 715005, core 21): E21 plan pre-check, tree e16/pc21 (loc11 + E21 table), CORRIDORS=1 only.
  relay.py e4475869 (corrbox's refused items kept / gone, where re-laid).  p1j (test 1) running; p2j after it.
- 23:26 TEST 1 p1j PASS: "cmp_items p1j vs ff206d00 rc=0: items: A 14149, B 14149 only in A: 0 items; only in B: 0".
  23:40 pc21a rc=0: CML-W direct LAID (via (25.10,53.70) -> (23.80,53.70)), +2V5_CML whole, all 13 held power + plan,
  newly in pieces +3V3_PLL (R418.1 walled in; DCLK_DECL among the walls), corrbox on the run refuses nothing.
  p5m holes: 1 broken net +2V5_SMP (2->3), Q2/Q2_N whole.  e16/out/pause_results.txt.  e13i/runs/ gone at 23:43 (not
  mine).  PAUSED (owner) until 2026-12-22 14:00 PST; test 2 (cfg/t2v11b_noboxes.json 7b801db7) next; E16_HANDOFF.md
  07a8d303 section 0 = resume steps.
