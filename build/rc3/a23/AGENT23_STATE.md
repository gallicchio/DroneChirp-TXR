# Pod layout agent 23's state (the 9f/g10 line; kept current)

Started 20:57 2026-12-10 (date). The owner's ruling: both lines in parallel (DECISIONS.md, "Q501's site for 9f").

## >>> 15:18 2026-12-19 (date): E17 DONE. v4 accepted; pairgap.py fixed as the check. Stopped.
- **Accepted (~16:xx):** e17_corridors_draft 914e31c1 (json c06202ca, Q2 option (a)) and local_detour 09c9fffe.
  - E17 installs only with or after E14.
  - Option (b) was rejected. The P-N skew is left to the tuner.
- **pairgap.py, now 116e98a3:**
  - It prints its base: per-layer groups, mm, samples and escape-exempt samples; then every group's mm.
  - It exits 2 when a named group has no copper, or when it is given no input.
  - --plan allows the router-routed groups to be absent and lists them as "not in the plan".
  - Dumps are now in e17/out/pgdump_*.json.
- **Re-run, all exit 0, with unchanged results:** e13p 0; e14e 1 pair, 22.9 mm; s4 7 pairs, 30.2 mm; s6 8 pairs, 36.7 mm.
- E17_HANDOFF.md says that v4 is the accepted patch and pairgap.py is the check.
- No background jobs, no PGIDs.

## >>> 15:13 2026-12-19 (date): E17 v4. pairgap.py, and Q2 lane 1 option (a) under the 0.5 mm fast-pair rule. Holding.
- The coordinator rejected v3's Q2 corridor at ~15:3x (0.165 mm from RX2_P) and set the 0.5 mm fast-pair rule.
- **pairgap.py** (e14/e17; board dumps from pgdump.py):
  - e13p: 0.
  - e14e: OUT0 - OUT3, In2, 22.85 mm at 0.309 (site D's re-plan).
  - s4: 7 group pairs, 30.2 mm. s6: 8 pairs, 36.7 mm.
  - The worst run is CLK_SM_N - Q2, In2, 11.6 mm at 0.218.
- **Q2, option (a), recommended and now in the patch:**
  - The pair is 0.4 mm west of E11's (P 46.80 / N 47.20), 0.519 mm from e14e's RX2.
  - The U-turn is at y 96.83 / 97.23, and the crossover is on B on the east column.
  - P +15.8 ps, N -9.7 ps, mean +3.1 ps; lane mismatch about 13.0 ps before tuning.
  - corrcheck refuses only held-stage copper on e14e.
- **Option (b)** (RX2's lane narrowed, E11's Q2 kept) fits geometrically but is not recommended. The end square
  (rad 2.2) lets the pair router drop RX2's vias at y 94.69-99, which lanes.json cannot prevent.
- **Patches:** e17_corridors_draft.patch 914e31c1 (json c06202ca). The local-detour patch stays 09c9fffe.
- **Docs:** E17_DESIGN.md §0c (dd450cbe); handoff in e17/E17_HANDOFF.md.
- No jobs ran in the background, and there were no PGIDs. The KiCad dumps ran in the foreground on core 25, after
  cores_ok.

## >>> 14:58 2026-12-19 E17 v3: Q2 pair corridor fitted to RX2 (analysis only) DONE; HOLDING for the go
- Q2 lane 1 corridor = qgeom A82 (west column P 47.15/N 47.55, U legs y 96.7/97.1, N over P on B at y 82.6-81.6, vias
  (51.50,82.60),(52.50,81.60)); fits RX2 on e13p and e14e; pushes held-stage vias/heaters only. Pair mean -0.6 ps vs E11 span.
  Box (45.20,73.20)-(54.00,102.30). e17_corridors_draft.patch 398907d3 (json fe964f24); detour 09c9fffe unchanged.
- Fallback (not taken): RX2 In2 lanes.json boxes keeping x >= 48.05 by Q2's column. E17_DESIGN.md §0b.
- Ledger: qscan PGID 563528 ended by itself. Nothing running.

## >>> 14:45 2026-12-19 E17 v2 (coordinator's three changes) DONE; HOLDING for the go
- Flags default off: e17_corridors_draft.patch 0a085a73 (json 70a69a91), e17_local_detour_draft.patch 09c9fffe; both apply
  to the batch and after e14_siteD_gen2 (compiles). Smoke: flag off = 0 cells changed, nothing logged.
- SQ_N corridor = sqpath.py's 9.63 mm / 1 via way U101.10 -> R181.2 (F, via (45.15,89.75), B y 89.75) that fits REF_MON's
  lane on e13p and e14e; pushes only +3V3_RF's hop step. No corridor held for lanes. Q2 box (45.2,89.4)-(51.2,102.3).
  Via spots on all router layers (found +3V3_RF In2 over a LOOP1 E11 via spot). LOCAL DETOUR: a line per affected net.
- Open flag: Q2 lane 1 vs RX2's lane on site D (e14e) at the U-turn; a pair search not run. E17_DESIGN.md c500899a §0.

## >>> 14:34 2026-12-19 E17 DESIGN DONE (analysis only, no builds) + RF-A-2 corner addendum
- RF-A-2 corner: e14/patches/e14_siteD_in4_corner.patch 0c3cb901 (VPOS via 0.314 mm inside; e14/E14_CORNER.md), sent to main.
- E17: build/rc3/a24s/e14/e17/E17_DESIGN.md (cce02cb9). One general mechanism, timing corridors: gen/timing_corridors.json
  (E11 s4 paths clipped to boxes; Q2 lane 1, LOOP1, SQ_N, CLK_SM), each line a net-less obstacle in the class grids
  + local_copper while routes.py's three stages run (planned_lanes; power_stages; fan-outs .. rail_pass .. fast vias), lifted after.
  Draft: e17/patches/e17_corridors_draft.patch 3795703c (railplan.py, routes.py, new json f85d2fb3); smoke test: grid restored
  byte-identical, anchor refusal works. INJ1's SMP_FBPG 98.7 mm F ring (local_first -> _local_try, no box): separate
  e17/patches/e17_local_detour_draft.patch 2120c732 (cap 4 x span + 3 mm). Static corrcheck: on e13p each corridor refuses exactly
  its blockers; on e14e blockers moved (RX2's lane on Q2's path, +2V5_SMP on LOOP1's, a GND via on SQ_N's), all in held stages.
- Ledger: blk11 PGID 550994, det PGID 551727, both ended by themselves. Nothing of mine running.

## >>> 2026-12-19 14:06 E14 DRAFT DONE: e14e, every local target passes; reported to main (build/rc3/a24s/e14/E14_DRAFT_REPORT.md)
- Both builds used:
  - e14d: PGID 525658, pcb cbefefe4cf10, gate 8. C1437.1 was left alone.
  - e14e: PGID 537535, ended 13:59:15, pcb 6c48b3832233, gate 8. The draft.
- Draft patches (e14/patches): e14_siteD_place 1901650e, e14_siteD_in4 b0f8bc77, e14_siteD_gen2 1ca43dbe.
  - Build 1's gen patch 7c86931f is the same without C1437.1's via.
- e14e's local checks all pass:
  - U1405.5/.7, C1437.1, U1405.14, U1404.14 and U303.14 are joined.
  - Both paddle vias sit at the centre; no EP VIAS SHORT line.
  - DCLK_T's planned via is kept, with R1430.1 on it.
  - DCLK_VINM (1.80 mm) and DCLK_DECL (7.16 mm, 0 vias) are whole. The 5 GHz path is 1.75 mm with 1 via (e13p 2.66).
  - (b) inside the boxes: nothing new.
  - four.py: all WHOLE.
- Reported only:
  - (b) outside the boxes: U413.11 +3V3_RF neck, the +3V3 F neck at (61.67, 113.78), and the GND neck MOVED.
  - (c): 7 nets newly in pieces.
  - (a) and (e): the board-wide re-lay. E16 is to contain it.
- In-pad listing: done automatically by tools/route_rules_gate.py (order_via_in_pad.txt) and mfg/fab_notes.py (via_covering).
  The hand-written list is docs/HANDOFF_ROUTING.md:331; that edit is the coordinator's at install.
- Open: C1437.1's in-pad via goes beyond the brief and needs the coordinator's confirmation. The fan-out lays redundant
  0.15 mm lines on pins 5/7. ep_vias' grid margin is 0.005 mm.
- Nothing of mine is running. Every PGID is ledgered (start, end and checks).
## >>> 2026-12-19 12:43 E14 DRAFT (SITE D) BUILDING: e14d, PGID 525658, core 26, started 12:42:26 (build 1 of 2)
- Assigned by the coordinator (DECISIONS 2026-12-19 ~12:3x): carry site B as the E14 draft with fixes. Via-in-pad is allowed for the VPOS via.
  Budget: at most 2 plan builds. Judged on local targets only; (a), (c) and (e) are reported only (E16 makes the plan local).
- Patches, in build/rc3/a24s/e14/patches, applied on the six batch patches (md5 check ok):
  - e14_siteD_place 1901650e (from design/mD.json; design.py: 0 problems, out/design_mD.txt):
    - R1430 at rot 270 (75.30, 166.31), so R1430.1 overlaps DCLK_T's planned via.
    - C1438 at rot 90 (79.20, 161.55), off U104's paddle via and inside RF-A.
    - R1431 and C1435 moved north (site C), C1434 at (76.80, 165.85), R1432 at (78.75, 165.85).
    - R122 (F) moved 0.22 mm south, to (76.75, 164.37).
  - e14_siteD_in4 b0f8bc77 (= site C's): RF-A-3 and its link removed; reach edits as site B.
  - e14_siteD_gen 7c86931f:
    - revb_plan.u1405_vpos: a 0.3/0.15 +3V3_RF via at (74.71, 164.05) with B stubs from pins 5 and 7, laid by revb_copper.
    - routes CLU_ESC: the IN1_N entry and R122's boxes follow R122.
    - board_info VIA_IN_PAD comment.
  - The scratch edits are in e14/dt; the batch tree is e14/pt.
- Next: check_d.sh e14d (local targets plus (a)/(b)/(c)/(e)/four), then report to main.
## >>> 2026-12-19 12:25 E14 DONE AND REPORTED (build/rc3/a24s/e14/E14_REPORT.md, sent to main)
- No placement-only site passes. The scan (C133 held as RF-A's anchor) leaves only today's site, which has no pocket
  spot. The rot 90 family at (76.4-76.6, 163.1-163.2) has a pocket island on RF-A-2 but no paddle-via spot (R122.1/R121.1 on F).
- e14b (site B, PGID 509845, ended 12:19:29, pcb b0ab7359, gate 5): (a)/(b)/(c)/(e) FAIL (board-wide re-lay; 1 new
  +3V3 F neck; 8 nets newly in pieces); four WHOLE; C1437.1 joined; U1405.5/.7 still not joined (the plan's DECL route
  took the pocket); EP VIAS SHORT U1405 and U104; DCLK_T via left dangling.  e14c stopped by me (PGID 511082).
- gatemove.py: the displaced match outside the boxes (coordinator's ruling ~11:5x), md5 485cba9e; self-tested.
- Recommendation: carry site B as a draft with 2 placement fixes and 2 gated gen items (a planned VPOS via before the
  local nets; R121/R122 shifted for the paddle via); one plan build after E16.  No rot 180 build.
- NEXT: wait for the coordinator's ruling.  No routes, no rework, commit nothing.

## >>> 2026-12-19 11:45 E14 (U1405 group site search, plan builds only): SITE B BUILDING
- Scan (e14/sitescan.py on e13p, reads only; group = U1405 + C1434-C1438 + R1430-R1432, their nets' copper lifted;
  U104.5's supply via (79.25,165.00) kept, it is planned off U104): no clear site with a +3V3_RF-filled VPOS pocket
  within 4 mm of the DCLK_T via unless U104's C133/C134 move; with them movable the only family is rot 90 round
  (76.4-76.6, 163.1-163.2) (DCLK 1.9-2.0 mm vs 3.9 today) and rot 180 (76.6,163.15) (3.93 mm, DCLK crosses the ring).
  Rot 0 sites (77.8-78.4, 164.2-164.6) all land pins 11/12 on U104.5's via.
- railplan.load refuses an In4 polygon when an anchor moves > 0.05 mm (C133.1 anchors RF-A) or a reach pad leaves it
  (C134.1, C1438.1 in RF-A; R1432.1 RF-A-2; C1437.1 RF-A-3), so C133 stays and E14 needs an in4_plan_v6 edit too.
- Site B: U1405 rot 90 (76.5,163.15); e14/design/mB.json (design.py: 0 courtyard overlaps, 0 pad hits).
  Patches e14/patches/e14_siteB_place.patch 5f830e60 (10 parts) + e14_siteB_in4.patch c815c969 (RF-A reach +R1432.1;
  RF-A-2 reach U1405.5/.7 + C1437.1; RF-A-3 reach empty; RF-A-2 link from RF-A, box widened).
- Build e14b: e14/run_plan.sh (now checks the batch md5s ce6ec995/46035038, ok), core 26, PGID 509845 (ledgered),
  started 11:44:19.  NEXT: checks vs e13p ((a) ripple, (b) gatemove, (c) npdiff, four.py, targets, DCLK, (e) blockers on
  camp s4's timing paths), then report.  No routes, no rework, commit nothing.

## >>> 2026-12-19 10:55 E12/E13 CAMPAIGN DONE AND REPORTED (build/rc3/a24s/e12/E13C_REPORT.md c18c8c2a1347, sent to main)
- Seeds 4/5/6 (pgids 467228/467231/467234, waiter 467259, measure_all 468126; all ended, ledgered).
  KiCad nets/links: s4 106/161, s5 105/159, s6 103/154; route_drc_gate 0 on all; targets U1405.14, U1404.14, U303.14,
  Net-(U412-AIN3) joined 3/3; medians 159 links / 105 nets.  The pass rule is met; pick s6 (board 479c58cb).
- Flagged, not in the rule: TX clock lane 1 (Net-(U103-Q2)) In2 141 mm vs E11's 84 (HEAT3_S4 vias at (48.00,94.40),
  (46.75,94.40) from r121/pG on E11's path) -> lane match 100-200 ps, in2 ~2x; LOOP1 5 vias, skew -52..-73 ps (+3V3
  tracks from d1); SQ_N R181.2 unjoined (+3V3_RF/SQ2_P/REF_MON_P copper from pG).  trace_u712: the plan's U712.6/U812.6
  B doglegs are never laid in the routed builds (untraced writer; tidy.py/tune.py candidates).
- NEXT: wait for the coordinator's ruling.  No rework; E14 waits; commit nothing.

## >>> 2026-12-19 08:59 E13 PLAN CHECKS PASSED; E12/E13 CAMPAIGN RUNNING (seeds 4 5 6; sent to main)
- E13 (DECISIONS 2026-12-19 08:17): e13_placement 51b65bf1 + e13_in4_c1476 e0a3a503 applied to e12/camp at 08:18
  (md5s verified; camp placement ce6ec995, in4_plan_v6 46035038 after the patch; the coordinator's 2fbbdd11/23dcb80c were
  the before-patch md5s, which the coordinator confirmed).
- Plan e13p (pgid 458143, ended 08:54:24 rc 0, pcb 1f3b8493a8f0, gate 7): (b) PASS against a0b7a6d7 and ept under the
  moved-not-new rule (e12/gatemove.py; 0 new non-zone items; gone: +3V3_RF B neck 0.1119); (c) 0 nets newly in
  pieces; (a) 321/283 inside, 624/717 outside (control); four.py all WHOLE; REF_MON lane 104.6 mm, 3 via pairs, 5/6 vias.
  Checks script e12/check_e13p.sh.
- Campaign: e12/run_campaign.sh launched 08:59:16, slice 24,26,27 (25 is held by e15 p15a). PGIDs: launcher 467199
  (exited at once), s4 467228, s5 467231, s6 467234, waiter 467259. Out: e12/camp/build/campaign/e12/sN.
- NEXT: when the waiter finishes, per seed: measure_seed.sh sN camp/build/campaign/e12/sN m/e13p/pieces.json; netpieces
  on targets + 4 GND pads; gates summary/kinds/lanes/pair_skew against e11's; REF_MON lane; E12TRACE U712.6/U812.6;
  signal vs rail+GND split; rules (1)-(3), medians, pick (fewest links). Report once. No rework; E14 waits.

## >>> 2026-12-18 23:41 U1405 PLACEMENT STUDY SENT (build/rc3/a24s/e12/U1405_STUDY.md 7e14636e); CAMPAIGN HELD FOR E13
- On paper, no builds. U1405.5/.7 and C1437.1 are a release blocker, owned by E14. Ranking: rot 180 best for VPOS (via
  on RF-A's fill at (77.3, 163.0)), but it fails on the 5 GHz DCLK_IN/DCLK_T path and needs C133/C134 moved.
  VPOS-west fails (no +3V3_RF fill between the lane guards); VPOS-east fails (the NE spot can't be ringed); shifts land
  on lane vias, REF_MON or C133/C134; moving C1437 alone fails (c). Recommendation: no build; for E14, a site search for
  the whole U1405 group.
- **NEXT when E13's patch arrives:** apply it to e12/camp (git apply --check at the root), check, then launch
  run_campaign.sh (seeds 4 5 6, slice 24-26, cores_ok 3) BEFORE anything else.  Ledger the PGID (absolute path).

## >>> 2026-12-18 23:26 DCLK_DECL CROSSING: STOPPED AT THE VIA CHECK (record build/rc3/a24s/e12/DCLK_DECL_CHECK.md 9ed67010, sent)
- The coordinator accepted ep_ties_side and the G1_VT diagnosis, then asked for a planned inner crossing of U1405 for
  DCLK_DECL. Via spots exist west of REF_MON's In5 lane by pin 4 and between R1431.1 and C1436.1. No In2, In5, F or B
  path joins them (RX2, REF_MON and OUT0 run north to south under the chip; the hop wedges are via-dead). Not drafted;
  e12/camp is unchanged.
- Campaign still HELD for E13's patch. Nothing running.

## >>> 2026-12-18 23:20 E12 RULING TASKS DONE; CAMPAIGN HELD FOR E13 (report build/rc3/a24s/e12/E12R_REPORT.md 0b0d40852864)
- Step 1: d1 (c90da9e8) accepted by the coordinator. (a) ripple inside the boxes 188/142, outside 657/663; (b) gate 8,
  no new non-zone item; (c) no net newly in pieces (+3V3_RF 6->3, VAC_REF0 2->1). GND regrouped: R1430.2 and C732.2
  off, R121.2 and C132.1 on; REF_MON's In5 lane 1.7 mm west.
- ep_ties: the coordinator ruled "draft the fix". patches/ep_ties_side.patch 50baa846 lays each tie on its chip's own
  side; DRONECHIRP_EP_TIES_SIDE=0 restores the F ties. ept (99e16fb5) passes: gate and pieces are d1's item for item;
  ripple against d1 is local (32/35 in, 8/13 out); 14 B ties reach their paddles; all 17 pins are in the main GND
  piece. **Added to e12/camp.**
- G1_VT (no draft): p30_vt's B links split C1437.1 from U1405.5/.7; DCLK_DECL's routed B track (pin 4 W round the north
  to R1431/C1436 E) closes both pockets; neither pocket, nor RF-A-3's In4 region, has any via spot. vt0
  (P30_VT=0, ac6604af): C1437.1 joins the bar but the piece stays walled by DCLK_DECL. Recommendation: a planned inner
  crossing for DCLK_DECL or DCLK_CRMS.
- **e12/camp** = 30143d8 + r121 (committed) + d1 + ep_ties_side + trace_u712. **Campaign HELD until E13's patch**, then
  run_campaign.sh (seeds 4 5 6, slice 24-26). Report per seed: the states of R1430.2, C732.2, R121.2 and C132.1; REF_MON's
  lane length, its lane-gate row and its pair_skew row against E11.
- Nothing running; vt0 and ept trees removed, runs kept.

## >>> 2026-12-18 22:21 E12 STOPPED AT STEP 2 (the coordinator; report build/rc3/a24s/e12/E12_REPORT.md b8efc544ff81, sent)
- R121 on F at board (46.56, 64.86) rot 90: r121_place c9303b8e + r121_gen 98e3a5c3 (the CLU_ESC entry swap is needed:
  placement alone still lays the old IN1_P via escape, pA).  pG (137f0731): IN1_P on F with no via, U1405.14, DCLK_VINM,
  DCLK_DECL joined; FAIL: ripple 834/920 (> p5 403/453, mostly +3V3 board-wide), gate 9 (new GND B zone neck 0.0787),
  U1405.5/.7 + C1437.1 still walled by G1_VT planned copper.  RF-A-3 still drops.  Step 3 not run.
- Step 4: U1404.14 = R1428.2 ring + PMCU_SCL In5 lane (x 68.8); U303.14 = the hop's via 0.2 mm outside RF-far's edge.
  Draft d1 6c6d6e3c (R1428 rot 270 + RF-B anchor + RF-far notch) joins both; gate 8 but 2 new zone necks, ripple
  918/878.  U712.6/U812.6: planned pin-cap chains removed by the router after negotiation (also in E8); tracer
  trace_u712 dac54659 ready in e12/camp.  ep_ties lays B chips' GND ties on F (9 ties, 6 chips).
- Nothing running; trees pA/pG/d1/draft removed, camp kept.

## >>> 2026-12-18 21:20 E11 DONE (the coordinator; report build/rc3/a24s/e11/E11_REPORT.md 63264264dba4, sent)
- **Campaign** (e11/camp, 30143d8; seeds 4 5 6). KiCad nets/links in pieces: s4 106/162, s5 107/166, s6 112/169.
  route_drc_gate 0 in all three. **Pick s4** (fewest links; e11/camp/build/campaign/e11/s4, pcb 3241e40d). No rework;
  E10's walled-set stage takes it.  Plan base m/plan (418/760).  Worse than the plan in s4: +3V3 4->7, +3V3_RF 5->7,
  GND 17->24, R501-Pad1, U412-AIN3, SM_VT, WDT_SET0.
- **U1405:** cause is U104's unused IN1_P escape (routes.py CLU_ESC, F run under U1405 pins 14-16 to a via at board
  (45.70, 65.10), with R121 on B).  It takes pin 14's RF-A via spot (77.25, 162.95) and forces DCLK_VINM's ring round
  the chip, which walls pins 5/7 and C1437.1.  Draft u14b (patches/u14b.patch ac080e95) joins all U1405 +3V3_RF pads
  and C1437.1 (+3V3_RF 6->3 pieces, ripple 138/125).  But: gate 8->9 (0.1 mm cw x2, a new GND neck) and DCLK_VINM and
  DCLK_DECL are now in pieces.  **Not installable; stopped.**  Recommended fix is in placement: R121 on F by U104.3.
- **Housekeeping:** camp and gt kept; u14/u14a/u14b/base trees removed; all PGIDs ended and in the ledger.

## >>> 2026-12-18 18:32 E9 DONE (the coordinator; report build/rc3/a24s/e9/E9_REPORT.md cf6fa15e9337, sent)
- **Task:** fix the rp18 planned board's placement-gate items at source, against ECP5 b1251b3. The control is v2, fd4ca5b9, gate 43.
- **Patches** (build/rc3/a24s/e9/patches_b/):
  - p1 27ba7155 (Production fields)
  - p2b a2462ef1 (fiducial via and line discs, plus fatten's circle test)
  - p3 c4155837 (R405 x 46.0)
  - p4 adc907c0 (drop orphan pours)
  - p5 aa0274cb (gnd_pass stub from the pad's centre)
  - p6 ac221c47 (\_grow: apart or merged)
  - p7 aff40128 (fatten applies p6's rule; built on p6)
  - Superseded: p2 2c8f95d7. Rejected: p2a aceca816. Withdrawn: p7 a9d7e77a (crashed).
- **Gates:**
  - all_c (p1 p2b p3–p7, pcb 7ca22a74) = **8**, all cw: 4 GND pour necks, plus +2V5_CML 0.0876, +3V3 0.0473, +3V3_RF 0.1119 and GND 0.1018.
  - all_b (without p7) = 9.
  - Singles: p1 32, p2 46, p2b 45, p3 41, p4 42, p5 37, p6 36, p7 34. p2, p2b and p5 alone add \_grow via pairs, which p6 prevents.
- **Owners of what stays open:**
  - the 4 pour necks, the four grazes and WDT_EN: step 6 / route_fix_necks;
  - the U1405 +3V3_RF open: E8.
- **p5:** also removes E8's 6 clearance items (the coordinator told agent 24). Its filter is safe as written: \_spot_near's path is single-layer (railplan.py:819).
- **Housekeeping:** the scratch trees are removed; runs/, out/, sig/, boards/ and patches_b/ are kept. Nothing committed or installed.

## >>> 2026-12-18 14:59 E7b DONE (the coordinator; report build/rc3/a24s/e7b/E7b_REPORT.md 6eb542fb37b6, sent)
- Held min_connection patch on rp18 (e6_plan 995646f7, e6_base_s4 0c7fe457; ECP5 a78c236 scratch tree, removed):
  pcb_check plan --placement 25 -> 44 (+19 cw; fails before the patch already: 11 parity, 6 clearance, 5 keepout,
  2 edge, 1 isolated), route 200 -> 299 (+99 cw).  Plan's 19: 13 planned power/GND necks on 8 spots (la12q's E7 spots),
  4 pour pinches, SDRAM_DQ1 exit line, the GND 0.079.  Neck gate: plan 8 load-bearing, route 10 (FAIL both).
- GND 0.079 at (79.0, 90.7): KiCad false positive (getKink pairs the mouth of a 0.06 mm bare sliver between the track's
  round end and the pour; 0.0001 of 0.079 in copper); copper tidy shown (the track at 0.4: la12q 18 -> 17, nothing new).
- Exit lines: gen/routes.exit_stacks lays 0.1 mm (bga.W) up to 4 mm past the body; route has 146 such segments, 77 cw
  items.  Neither grow BGA_FANOUT nor widen: BGA_EXITS (+5 mm) for connection_width only.
- e7b_min_connection_v2.patch dbd7f370aa2a (gen/board.py 08357bd68373, gen/project.py 73e45e1d4596; held, replaces
  6804e76c): applies to a78c236; route 99 -> 22 cw, plan 19 -> 18.  Board copies dropped (md5s in out/).  No jobs running.

## >>> 2026-12-18 13:10 S2 DONE (the coordinator; report build/rc3/a24s/s2/S2_REPORT.md, sent)
- S1 ruling: s1_abc_ralec.patch held for the order (with a fresh stock read; "0.05 SNS" text to 0.5 W, AUDIT:479,
  datasheets in at install).  S1 trees removed.
- S2(a) line 3 C1855288 +-0.1 pF: PASS (C650 0.5-500 worst 48.71 -> 48.66, 2.5-3.7 42.89 -> 42.89, GNSS 21.45 = 21.45).
- S2(b) line 4 LFCG-1700+: PASS (row C 2.5-3.7 42.89 -> 41.48, margin 1.48; S2-1 row C 65.8 -> 63.8; D GNSS -0.15,
  S2-2 D-7 exception ~1 dB worse).  Vendor s2p = repo copies.  Model picked by board Value -> TB data swap.
- Controls: tx s514 552/552 exact; as_laid FIX record rows B-D exact; the 8.65 record (11-26 06:50) does not
  reproduce (48.70; code/data changed before git history); today's margin 8.71.
- S2(c) jlc_api_cache.patch e80e428587d7 vs HEAD 2db20e7febd1: offline test, answers identical, final cache
  byte-identical, writes 35 -> 2.  s2 trees T0/TA/TB + jlc fixtures (~1.1 GB) kept until read.  No jobs running.

## >>> 2026-12-18 12:16 S1 (current task, the coordinator): in-stock substitutes for the five short RC3 BOM lines
- Preparation only: nothing in the release changes, nothing is uploaded or ordered, commit nothing.  Work in build/rc3/a24s/s1.
- s1/rtools: private copies of jlc_api/jlc_datasheet/fetch_datasheets/find_part (caches land in s1).  One helper (research,
  writes s1/cands/*.md + candidates.json).  s1/tree: mktree.sh copy (367M, 0 symlinks); guard.py (agent 24's) on every run.
- s1ctl.sh tree (PGID 184793, 12:15): control = schematic rebuild, sync-values, copper_same vs release hw (20138fa784f4),
  bomcpl_driver.py (make_release main, board gates stubbed), tree mfg/release vs repo.  Unpatched rebuild vs frozen
  rc3_11: 29 net-class differences (Default -> DIFF 18 / RF 10 / Power 1; gen changes since 9c6c2d9), not S1's.
- Next: patched tree (copy of tree + LCSC-only patch), same pipeline, BOM/CPL diff vs control, cost_estimate --refresh.
- 12:47 DONE (report sent to the coordinator): S1_REPORT.md.  Drop-ins: line 1 C5141277 RALEC (or C55469589 Walter,
  no JLC land drawing), line 2 C2866123 TLV9064QPWRQ1, line 5 C2861774 LP5907QMFX-2.8Q1; lines 3 (4.6 pF) and 4
  (LFCG-1800+) have none (b: as_laid_rows --mc 300; + tx_path_12g for line 4).  Patches: patch/s1_abc_ralec.patch
  363321c37d89 (recommended), patch/s1_abc.patch a34e7461da65 (Walter).  Identity: copper_same 0/0, nlfields and
  boardfields 14 LCSC/MPN changes only, BOM 3 lines (LCSC column), CPL 1 row (U901 270 -> 180, by C2861774's own
  drawing, preview 0 wrong), gerbers same but dates.  Cost $2033-2178 -> $2005-2150; short 5 -> 2 lines.  No jobs running.

## >>> 2026-12-15 14:00 PST: RESUMED (the coordinator).  Share 10+2 cores, cores_ok first, nice 19.  Bell idle at start.
Agent 24 builds the full rail freeze on rr4b (fr1).  MY THREE JOBS, in order:
1. RX1 via-pair move + HEAT1_I's B link as plan rows on rr4b's board (revision 10 only, through r10_gen); agent 24's walls
   report has the 24.2 mm path.  Conditions (DECISIONS e28338d): RX1 skew within +-0.5 ps and its fast rules met; GND return
   vias within 1 mm, no new cavity mode; HEAT1_I's link ends on anchors; laycheck incl. the new rows against each other (by
   hand with shapely until agent 24's check is installed).  Send the rows to agent 24 for fr2 = fr1 + mine.
2. Lane-1 map (agent 24's 5a): on rr4b, where ISNS_CML and S_TRIG run relative to lane 1's path C301 -> FL801, by layer and
   closest approach, for the EM box on the frozen base.
3. The 3-day check's moves study (analysis only, no launches): the smallest set of part moves on 10f6 that opens a second
   long-signal lane across the y 60-75 band (today one lane on F/B/In3) and relieves the TH201/U750/PLL-trunk pocket; per
   move: part, distance, what it opens, cost (thermal, EM windows, move_check).  Report, don't apply.

## >>> COLD RESTART NOTES (written for Tuesday 2026-12-15 14:00 PST (the owner paused the work 2026-12-13 ~07:10 "when this round finishes")
Read this section first; everything below it is history.  Agent 23f (forked agent 23), 9f/g10 line, now serving the
revision-10 release line owned by agent 24 (SendMessage "abcd41a4736b996cb"; its state build/rc3/a24s/STATE.md, whose
Tuesday list starts with the laycheck fix, then hx2p).  Coordinator = SendMessage "main".  Nothing of mine runs on bell.

### Where the line stands (2026-12-13 07:2x)
- Base of record: rr4b (my run a23f_rr4b; gen build/rc3/a23/r10/gen_rr4b, plan 288ce0dc30ed = rr4 + "+3V3 U206 tie r10" +
  "FF_NTC_A_N leg r10b").  The coordinator 07:00: rr4b is the better base (In2 exception's dc condition holds on it).
- Open on rr4/rr4b: +3V3_RF 1.501 % at U104 (pll_test; bar 1 %): the router lost rr3d's east-box +3V3_RF link -> agent 24's
  "+3V3_RF east link r10" (a24s/rflink/rflink_rows_v2.json a3b71b186a1d; the full entry with "net" in
  a24s/rflink/hx2_entries_full.json).  +3V3_PLL marginal (rr4 1.028 FAIL, rr4b 0.990): my U750 feed wraps the PLL trunk end
  -> hx2p: "+3V3_PLL west link r10" (a24s/pllink/pllink_rows_v6.json) + my feed replaced by a24s/pllink/u750feed_rows_v3.json
  (I checked: gap 0.300, ends unchanged; no objection).  HEAT1_I in pieces on all (agent 24's ep4 / hx3: RX1 via-pair move
  ~0.5-0.6 mm, revision 10 only, + a 24 mm B link at the local stage; coordinator-approved).
- Agent 24's builds: hx2 = gen_rr4b + "Net-(Q501-G) link r10" + "+3V3_RF east link r10" (a24s/gen_hx2, plan ad5187682617;
  launch state unknown at the pause -- read a24s/STATE.md); hx2p = hx2 + the PLL link + feed v3 (not built); hx3 = hx2 + RX1
  move + HEAT1_I link (being built at the pause).
- rr4c (mine; = hx2 less Q501-G; ended 12-13 08:06): rails in pieces +3V3, HEAT1_I (the RF link took rr4b's east +5V path);
  pll_test +3V3_RF 0.882 PASS (the link alone fixes U104), +3V3_PLL 1.191 FAIL, +2V5_CML 0.123; 7 gates: sealed/zone_pieces
  PASS, kicad_rails +3V3 1 + HEAT1_I 1; pair_bar PASS; laycheck 0/136; dc_probe U750 1.814 U206.27 1.678.  Ledger row, pruned.

### TUESDAY DIRECTION (the coordinator 07:49 12-13; full text a24s/STATE.md "TUESDAY DIRECTION"; supersedes hx2p's build order)
Freeze every rail; the router routes signals only.  (1) Start from rr4b (every box rail whole bar the +3V3_RF east link).
(2) Freeze ALL of rr4b's in-box rail copper (boxes: TH201 x 0-28 y 57-78; west x 0-16 y 28-58; east x 52-80 y 37-70; J801
strip x 77.7-80 y 27-41): its +5V east path to R757/R758, its +3V3 west branch to U750's north vias ((4.9,45.6)-(3.4,47.1)-
(2.2,47.1)-(1.3,48.0)-(1.3,54.2) to (0.9,55.4)/(0.9,56.0)), the rest of its in-box rail copper, plus rr3d's RF link
(rflink_rows_v2); reconcile with laycheck INCLUDING new rows against each other (laycheck's blind spot: it checks rows
against the board's copper only; my own checks ran on boards that already carried all my rows, so they cover each other);
where the RF link and rr4b's +5V path collide, one is re-drawn by hand.  (3) Then PLL link v6, feed v3, the RX1 move +
HEAT1_I's link, rechecked against the frozen copper.  Then every rail is planned copper, confirmed by pll_test, dc_probe,
zone_pieces and kicad_rails, and THEN the seeds run.  Agent 24 owns this build; my part: anything on my entries it asks for.
rr4c/hx2's +3V3 fail (rails in pieces +3V3, HEAT1_I): the RF link took rr4b's east +5V path; +5V went 0.2 mm down the west
edge into U750's +3V3 corridor -- the reason for the freeze.

### The seed campaign (ready; NOT launched -- the pause forbids it until Tuesday)
- Split (the coordinator 07:0x): seeds 301-302 on hx2's successor (the frozen-rails build of the TUESDAY DIRECTION) as soon as its 7 gates
  and pll_test pass (+3V3_RF and +3V3_PLL <= 1 % at every load, +3V3 <= 2.7 %), ledger mark "r10 hx2"; seeds 303-304 on hx3
  when it passes with every rail whole, ledger "r10 hx3"; if hx3 fails or isn't in by the coordinator's deadline, 303-304 on
  hx2 too.  The ~10:00 deadline of 12-13 lapsed with the pause: ask the coordinator for the new one.
- Env (agent 24's line, full route): NEGOTIATE=1 on all four (the coordinator: no side-by-side).  Run names a23f_r10s30N.
- Launch (repo root; get GEN, PLAN_MD5, BASE (the plan-test run whose rails.kicad_pcb is the FIX_PLAN) from agent 24):
    GEN=build/rc3/a24s/gen_hx2 PLAN_MD5=<12> BASE=a24s_hx2 SET="r10 hx2" SEEDS="301 302" \
      bash build/rc3/a23/r10_seeds.sh > build/rc3/a23/r10_seeds_hx2.log 2>&1 < /dev/null
  (it checks the plan md5 and the BASE rails, runs cores_ok 1 per seed, nice 19, writes PGIDs to a23f_pgids.txt and BASE=/SET=
  into each run's INPUTS.txt).  Report at once if a seed ends at <= 4 open with the pocket whole, or 0-2 links.
- Each ended seed: ledger row (repo root!) python3 build/rc3/a23/conv_row.py "r10 hx2" RUN route build/rc3/runs/RUN/run.log
  "NOTE" --append; then the finish: bash build/rc3/a23/r10_finish.sh RUN > build/rc3/a23/r10fin/RUN.out 2>&1 < /dev/null
  (agent 24's release recipe: FINISH_LINE=10f6 RC3_NL=10 FIX_PLAN=runs/BASE/rails.kicad_pcb, all 16 default steps, nothing
  else; then kicad_rails on 16_fields; adds the "finish" ledger row).  Judge by gates.txt's "N nets in pieces, M links" and
  kicad_rails (rails in pieces are the release bar).  Prune each run after (build/rc3/a23/prune_run.sh RUN).

### Rules in force (besides the standing ones at the top of the old notes)
- In2 is the supply layer: no long signal run on In2 where a supply's In2 feed can go.  ONE stated exception: a long signal
  may use In2 only where no F/B/In3 path exists AND every supply load whose feed it displaces passes dc.  TH201's N leg is
  that exception (no F/B/In3 path in x 0-60, y 50-95; least In2 ~12 mm); on rr4b its In2 is "FF_NTC_A_N leg r10b" (11.9 mm,
  south of U206's piece) and U206 has its own "+3V3 U206 tie r10"; +3V3 U750 1.819, U206.27 1.682, U414/C430 1.677 (<= 2.7).
- Pours rule; rows end on anchors (pad centre, via centre, track end) for kicad_rails; geometry rows pass laycheck --bans,
  the strict gate and the router's bans; DRONECHIRP_REV=rc3 for dc_probe; conv_row.py from the repo root.
- The 9f seed campaigns are closed; no g10.10 (g109/plan_g1010.json 2ab7bc910182 kept for the record).
- D402-K goes to the router; no LED placement change now.

### Files and md5s (12)
  b90493abaeae a23/r10_seeds.sh            e12ad99383fd a23/r10_finish.sh       1d71fb0c6f31 a23/r10_plantest_chain.sh
  fb9bd288e10b a23/r10/rr4b_chain.sh       44ae90bed0d0 a23/r10/rr4c_chain.sh   9971aab9fb59 a23/pll_test.sh (FINISH_LINE env)
  8c5baac56357 a23/replan.py               f657af9eeef8 a23/laycheck.py         95335a3dd3eb a23/rows_fast.py
  fc22443b52d7 a23/pair_bar.py             3a9137664086 a23/conv_row.py         df2ab3e49d6d a23/prune_run.sh
  25468a0e4f80 a23/sealed_gate.sh
  6941dcccd6b6 a23/r10/sPt755N_v2_rows.json      TH201 three-track solution (5 entries, 53 rows; N leg superseded by r10b)
  da7a8b1106b0 a23/r10/nr4/u750feed_rows.json    "+3V3 U750 feed r10" (hx2p replaces it with a24s/pllink/u750feed_rows_v3)
  ea678a79765e a23/r10/nr4/led4_rows.json        "D403-A leg r10"
  9d1a6515e425 a23/r10/nr4/u206_contingency_rows.json  "+3V3 U206 tie r10" + "FF_NTC_A_N leg r10b"
  96ecf493790a a23/r10/nr4/plan_rr4_a23.json     rr4 (= a24s/gen_rr4)
  288ce0dc30ed a23/r10/nr4/plan_rr4b_a23.json    rr4b (= a23/r10/gen_rr4b/rc3_slow.json; = hx2's base)
  5652d62aa301 a23/r10/nr4/plan_rr4c_a23.json    rr4c (= a23/r10/gen_rr4c; hx2 less Q501-G)
  ad5187682617 a24s/gen_hx2/rc3_slow.json        hx2 (agent 24)
- Kept run dirs (pruned): runs/a23f_rr4b (bans.npz, rails.kicad_pcb), runs/a23f_rr4c (same); planned/ and finish/pllt_* left.
PGIDs: build/rc3/a23f_pgids.txt. gen copy: build/rc3/a23/gen_9f (from gen/ at g9.2, b048e0bd014b).

## Tracked plans (git; the coordinator commits them with a milestone)
- build/rc3/rc3_slow_g102b.json  g10.2b1  bf912ff13ed7  tracked (311835b)
- build/rc3/rc3_slow_g103b.json  g10.3b   889507b98380  tracked (bac6cdb)
- build/rc3/rc3_slow_g104.json   g10.4    dead71231a73  TO ADD (accepted 2026-12-12 on pb29; g10.2b1 + DET_CLK rows 0-27
  + 3 vias west of the NTC caps + FF_NTC_A_N's cap cluster, from a23f_dc3); gen copies build/rc3/a23/gen_g104 and
  gen_g104c (+ patch_rv, routes.py 5565fe3e26ce)
- (build/rc3/rc3_slow_g103.json, g10.3 escape only 7c6eb181ae69: superseded, untracked, not needed)

## 9f
- tools/rc3/moves_9f.json: Q501 (70.0, 53.5, 0, B) -> (55.5, 58.0, 90, B): tab north at (55.5, 54.85), pins south at
  y 61.15 (x 53.2 HEAT1_I, 55.5 drain, 57.8 gate). 27.2 mm from U505. place_holes 0 failures.
  tools/rc3/placement_rc3_9f.json 352d6a... (rewritten for 58.0; see md5 in INPUTS of the runs).
- Thermal gate (build/rc3/a22h/gate.sh on placement_rc3_9f.json): **P2f 2.82 ps, Ls 0.0165 dB** (9e 4.15 / 0.0167;
  RC2.1 3.42 / 0.0292). y 57.5: 2.99; 58.5: 2.80; (56, 58): 2.78.
- gen_9f/rc3_supply.POURS["Q501"] = old-frame box (50.4, 41.6)-(61.6, 53.3) = board x 50.4-61.6, y 47.6-59.3, 131 mm2
  drawn, over R507.1 (drain). gen_9f/rc3_place.py comment only.

## g10
- a23f_d1: diagnostic planned build, 9f + the pour, g9.2 rows unchanged, STOP_AFTER_RAILS: what gets refused.

## Coordinator note (21:38): JLC in5_split
RC2.1 has 0 fast-In3-under-In2-zone-edge crossings, so RC3 must reach 0. Main gen/ has opt-in DRONECHIRP_SPLIT_COST=1
(gen/routes.split_dear; hunks in gen/router.py route(), gen/pairs.py _centreline/route_coupled, gen/routing.py
route_net), untested in a full route (a23_tx1 testing on zy95). To do for the campaign: port those hunks into gen_9f,
switch on, add rules_check in5_split to the plan gates. Lane choice here: prefer RX1 on In2 (not In3) for its last
stretch; check REFCLK's In3 stretch for in5_split on every trial board.

## Coordinator note (21:50): two items
1. tools/rc3/gates.sh now runs tools/detour_check.py (make_release's gate: an RF net, one touching an MMCX/SMA or named
   RF/LO, fails at over 1.5x and 10 mm above its pads' tree). zy95 fails on TP_FF_A (J202's MMCX test net, 58.5 mm on a
   7.8 mm tree); RC2.1 passes. Run python3 tools/detour_check.py BOARD on every 9f trial board, with in5_split. TP_FF_A/B
   are router nets: keep them short in g10 if the plan touches them.
2. Thermal: CAMPAIGN.md rows through the gate's model (build/rc3/a22h/patch/air.py; THERMAL.md 16): 9f (pb15 copper)
   reads at most 2.85 ps on every row; 9e reads 4.73 at -20/-10 C. 9f needs no campaign-rule change. "Keep Q501 where
   it is in 9f."  NB: placement_rc3_9f.json was rewritten at about 21:40 (Q501 (55.5, 58.0) -> (56.5, 59.1), C836 0.3 mm
   west; md5 a1975d20ef68; gate P2f 2.80 / Ls 0.0165): told the coordinator, in case their campaign rows read the old file.

## 22:10 state (Q501 at (56.5, 59.1) r90 B, C836 0.3 mm west; placement_rc3_9f.json a1975d20ef68)
- Lanes: all 10 laid with table g1 (build/rc3/a23/ls2/g1.json), now gen_9f/rc3_lanes.json:
  - RX1: gnd_vias false (with them, J1 pair's east ground via took REFCLK's B start: REFCLK fell to In3 there / refused);
    In2 corridors [[35.9,15,42,19],[40.3,18,42,49.5],[40.3,47,59.6,61.0]], F [54.6,58.6,59.6,63.4]; via pairs
    (36.9,15.6) (g9.2's) and (58.3,60.1); 63.1 mm (F 5.5, In2 56.2, B 2.8); one fewer via pair than g9.2.
  - REFCLK: In3 (42.2,52.9)->(52.0,59.4), B column x~52 to (53.1,68.5), F to U811; 70.7 mm, 3 via pairs (g9.2 79.0, 3).
    Leg mismatch P 65.3+12.8 / N 71.1+13.3 (the F fan-outs at U811 differ 1.2 mm, as in g9.2).
  - CLK_Q2: default corridor, now north: In2 y 60.55-61.45, via pair (60.0,61.6) (g9.2: y 63.5-64.6, (59.9,63.5)).
  - LOOP1: close F/B [51.0,62.6,61.0,65.2] (g9.2's CLK_Q2 band): g9.2's lane exactly (via pair (56.8,67.0)). Without it the
    first with-ground-via centreline's fan-outs fail and every retry fails ("no room for the pair's centre at end B").
    fan_via=True (v3) was the other way: rejected (LOOP1_P dips to B on two single vias, 1.9 mm skew).
- Split cost: main gen's hunks (board, pairs, router, routes, routing .py) copied into gen_9f (only those hunks differed).
  rc3_place.py comment bug fixed (Q502-Q504 had fallen into a comment; the placement file rules anyway).
  in5_split (zones_onto.py copies pb15's In2 zones onto a lane board; needs a .kicad_pro beside it):
  g1 (no switch) 15 crossings / 8 nets = pb15; s0 (SPLIT_COST=1, ls3) 14 / 6: only P2C_CLK clears (5 via pairs, 94 mm vs
  2, 76.6); TX0/TX1 (In3 corridors y 0.4-23.4 under +3V3) and LOOP0 (In3 corridor across +2V5_CML) cannot clear by cost.
  Told the coordinator 22:08; g10 keeps the switch OFF (d2 with it stopped; d3 without).
- Running: a23f_ls2 105606 (parked, old code), a23f_ls3 120272 (parked, split cost), a23f_d3 125866 (diagnostic).

## Coordinator ruling 22:05: TX1's in5_split crossings fixed in g10 (lane + In2-pour re-plan); mine, one helper allowed
- TX0, LOOP0, P2C_CLK stay (the finish's split_fix clears them; dry2_zv93 left only TX1's 6). If TX1's change disturbs
  P2C, re-plan P2C with it. No waiver: In3 is 0.2028 mm under In2 (0.40 over In4): In2 carries ~2/3 of TX1's return.
- Facts: +3V3 pour (IN2_POURS) x 51-79.5, y 13.25-29.5, GND channel along its south edge y 27-29.5 from x 51 to ~65
  (U410 notch). +2V5_CML stem x 63-66 from the slot to y 59.6, In2 feed at (65.6, 29.3); TX1's In3 corridor x 63.2-64.6
  under it. Bridges: no In2 copper but the stem. G1_JACK F x 50-74.6 y 34.8-37.1; G1_N1 F+In2 x 45.4-49 y 34.8-41.8:
  TX1 crosses G1's band on an inner layer inside P29's cross window (x 62.95-64.85). TX0's pattern: In3 under GND, via
  pair to In2 before the slot, In2 across a bridge, then F.
- Start design: TX1 In3 north leg y <= 12.5 (under GND) east to x ~64; a GND channel cut through +3V3 on In2 down to
  the south channel (P2C's In3 close box x 62.6-65.9); +3V3's east part rejoined by B.Cu jumpers (vias both sides,
  sized for its load, dc.py); via pair In3->In2 in the channel at y ~28; In2 across lane 1's bridge at x ~63.5-64 and
  through G1's window to y ~41; via pair to F into corridor 0 (extended up to y ~40.5); CML stem moved east to x ~66-69,
  feed re-landed (dc.py on +2V5_CML, IPC "ok"); bridge copper must not grow more than the 3 mm stem's worth (re-run
  the thermal gate model if it changes).
- Gates on the lane trial board (zones + .kicad_pro): in5_split 0 for TX1, lane_match, plan_ends, then pb16 whole.
- Keep the change in gen files (pours, lane table), portable: the zt line takes it by a rework on its closed board.
- lsx: a 9e lane server on main gen g9.2, parked for me (build/rc3/a23/lsx, PGID 123398, in build/rc3/a23_pgids.txt).

## 22:12: housekeeping and the TX1 analysis so far (for the helper)
- ls2 (105606) and ls3 (120272) stopped 22:12. Running: a23f_d3 (125866). lsx (123398) handed to the TX1 helper.
- Tools: build/rc3/a23/geo_region.py BOARD OUT.json x0 y0 x1 y1 (KiCad python; design frame = KiCad minus the Edge
  corner (30, 15)); build/rc3/a23/plot_region.py GEO.json OUT.png x0 y0 x1 y1 LAYER NETS (matplotlib: fills, tracks,
  vias, pads; hilite nets coloured by layer). geo_pb15_tx1.json = pb15's filled planned board, x 30-80, y 0-70.
- in5_split on a lane-trial board: the lane boards already carry the In2 pours (supply_pours runs before the lanes);
  what they lack is a .kicad_pro beside them (copy build/rc3/planned/pb15/DroneChirp-TXR.kicad_pro to BOARD's stem
  name): without it no net classes, and the rule silently reads 0.  rules_check's "at" is the aux-origin frame:
  board y = reported y + 5.3 (x the same).  g1: TX1 crosses at board (51.1, 13.0) into +3V3 (its west/north corner),
  (64.0, 23.3) out into U410's notch, (64.75, ~27.7) into the CML stem; each leg 3, 6 in all.
- Geometry (design frame, pb15 board): tongue x 15-65 for y 0-12; In2 GND north of y 12.5 in the tongue, and x 29-51
  for y 12.5-29.5 (centre column).  +3V3 In2 pour: x 51-79.5, y 12.5-27 (to 29.5 for x >= 70.4); U410 notch (GND)
  x 64-67.6, y 17-27; GND south channel y 27-29.5 from x 51 to 70.4.  Cold slot y 30-33; lane-1 bridge x 62-69 (In2
  on the bridges: only the stem; the GND fill does not cover them).  CML stem In2 x 63-66 y 28.3-33.5, x 61-66 y
  33.5-65.6, then the block y 65.6-73.  H2 (mounting hole, GND, r 3.2) at (58.9, 7.0).  R495 (F) x 62.7-65.6 y 29.3-30.7;
  R910 (B) x 62.9-64.4 y 26.45-27.1; U410 on B about x 62-66, y 15-19.5 (+3V3 pin vias (63.03, 19.42), (61.2, 15.8),
  C490's (61.1, 13.1): all must stay in the +3V3 pour).
- +3V3's loads north of the slot are all west of x 63.6 (U406, U410, C490, C417, the LDOs).  The pour's east part
  feeds the south only through router copper: pb15's rails cross lane 1's bridge on In2 at x 68.4 from (70.7, 28.6)
  to U505 (77.7, 42) and on to U811/C833 and lane 0's U711/U901.  So a channel through +3V3 north of the notch cuts
  the east part off: jumpers, or let the router feed the south another way (a rails change).
- The CML feed is broken by design since COLD_GROW: rc3_supply's F strip y 22.42-23.12 to x 66.1 and its two vias
  (64.95, 22.8), (65.65, 22.8) land in U410's GND notch on In2 (the piece now starts at y 28.3).  The router patches it
  (B (65.8,23)->(67.5,25.1), via (67.4,26.2), F diagonal to (64.2,29.1), down x 64.2 to a via (65.3, 31.1) on the
  bridge).  Re-landing the feed is part of the stem move.
- P2C_CLK (In3 x 66.2-66.6 from its via pair (65.7-66.3, 25.6-26.2) down to y 44, then under the stem): crossings at
  board (66.1, 43.4) and (66.1, 62.9).  A stem moved to x ~66-69 lies over P2C's In3: P2C re-planned with it.
- Two shapes for TX1 north of the slot (both about +7-8 mm on today's TX1; tell lane_match):
  N (the coordinator's): In3 along y ~11.4 (between H2's ring, y <= 10.2, and the pour's edge y 12.5; the tongue ends
    at x 65), down a GND channel cut through +3V3 at about x 64-67.6 (the notch's width) from y 12.5 to 17, the notch,
    the south channel; B jumpers for +3V3's east part.
  W (mine, untried): no +3V3 edit.  In3 from J1 south-east to x ~47.5-50, south under the centre column's GND to y
    ~28.2, east along the south channel (y 27-29.5, 1.25 mm from either edge) to x ~63.4, via pair to In2 there (clear
    of R910 and R495; other nets' vias at (62.5, 28.6), (63.4, 28.8) move).  Slow In3 rows in the way either way.
  South of the via pair, both: In2 across the bridge at x ~63.2-63.7 (P29 window x 62.95-64.85, y 31.3-38.3), down
  to y ~41, via pair to F (corridor 0 extended to y 40.5); the stem moved east (x ~65.8-68.5 on the bridge, edge
  clearance), its feed re-landed, P2C re-planned (In3 under GND: e.g. west of the stem, x ~64.5-65, or east of it).
- 22:14: TX1 handed to the helper ("a23 TX1 helper"; notes build/rc3/a23/TX1_HELPER_STATE.md, gen copy
  build/rc3/a23/gen_tx1, runs a23t_*, lanes dirs build/rc3/a23/tx1_ls_*; lsx is the helper's).  I keep the g10 main
  path: d3 -> cut -> plan trial -> fold g10 -> pb16 (gen copy build/rc3/a23/gen_g10, runs a23f_*).
pruned 22:15: runs a23f_d1/ls/ls2/ls3/ls9e, lanes dir ls, trial boards in ls2 (kept g1, z2, v3), ls3, ls9e

## 22:27 g10 main path
- d3 (9f + g1 lanes + g9.2 rows, no split): plan point 2446 laid, 53 refused on 17 nets; rails in pieces +3V3.
  North refusals (S_PPS_F9PB, S_TX_EN, PPS_3V3, TX_EN_3V3, S_F9PB_SCL at x 34-44, y 11-25) came from g1's REFCLK taking a
  shorter B column (x 38.4) at its J1 end, and the zone/ground vias it moved.  Lane table e (now gen_g10/rc3_lanes.json,
  5ff6ddd9afcd): g1 + REFCLK B close [38.0,15.7,41.4,22.9] (its north run = 9e's exactly), In3 corridor from x 42.55,
  F corridor from y 69.05: REFCLK via pairs (42.5,52.9) (52.0,59.4) (53.1,69.0) vs g9.2 (42.8,52.9) (55.6,59.8) (53.1,69.1).
  CLK_Q2 cannot take g9.2's south route: its via spot (59.9,63.5) is 0.13 mm from Q501.1's pad (0 steps): north it stays.
  P2C_CLK's south via pair sits 0.2 mm west of g9.2's (58.4/57.6 vs 58.6/57.8; cause not found; close boxes there make it
  worse: (57.0, 69.9), legs 41 vs 52 mm): accepted, HEAT1_I/S_ALERT_N rows re-planned round it.
- New tool tools/rc3/cut_refused.py SLOW_IN SLOW_OUT RUN_LOG: removes exactly the refused segments/vias (splits polylines).
- Cuts (build/rc3/a23/): rc3_slow_g10_cut.json = g9.2 less d3's southern refusals (d3_refused_south.txt, 36 lines, 13
  nets) and the drain pour box's B rows/vias of +5V_HEAT, F9PB_3V3, INJ1_P, C401-Pad1, PPS_3V3, S_RX_SEL, THERM_N
  (plan rows are laid through the drain zone: it does not refuse them; route_power's DRAIN_GUARD keeps supply nets off).
  rc3_slow_g10_cutb.json = the same less the REFCLK-F-pair group (DET_CLK_DECL, G1_INJN, U104-OUT1_P/N, PLL_SYSREFREQ),
  in case lane e's (53.1, 69.0) pair frees them.
- Trials (22:26): a23f_t1 (135194) full cut, 15 trial nets; a23f_t1b (135742) minimal cut, 10 trial nets.  Both negotiated,
  dumped, STOP_AFTER_RAILS.  a23f_ls4 (132542) lane server on gen_g10 parked (trials a-h in build/rc3/a23/ls4).
- 22:44: t1 (lanes e) plan point 2442 laid, 3 refused: S_PPS_F9PB's via (36.0, 14.3) and its two items, by U403's +3V3 zone via
  now at (36.0, 14.5): RX1's lane ground vias off (e) left the 9e spot of that via free... the zone via moved.  t1b
  (minimal cut) refused 11 (the REFCLK-F-pair group still refused: +2V5_CML/GND vias by REFCLK's F pair): stopped.
  Lane table i = e with RX1's ground vias back on: RX1's J1 ground vias = 9e's (35.7,15.4), (38.1,15.6); REFCLK = e's.
  Installed in gen_g10 (rc3_lanes.json).  t2 (a23f_t2) launched 22:44: lanes i, full cut, the same 15 nets.
- 22:52 (date read at the t3 launch): t1 trial (lanes e, cut): 13 of 15 whole; HEAT1_I and S_RX_SEL in pieces; rails in pieces +3V3, +3V3_RF, HEAT1_I.
  Cause: (a) Q501.3 moved, so g9.2's HEAT1_I bus (0.6, ends (67.7,51.7)) and sense branch (0.25, ends (66.2,51.8)) both
  ended at Q501.3's 9e pad: now they dangle; the sense branch's In3 diagonal (x+y 128.6) and its via (60.4,68.2) were
  refused by P2C_CLK_P's diagonal (x+y 129.09 on 9f, 129.29 on 9e: the lane's south via pair 0.2 mm west).  (b) S_RX_SEL's
  In3 piece (52.6,62.3)-(57.1,59.7) floats (its via (59.9,59.7) was refused) and is walled (no via spot).
  cut3 (rc3_slow_g10_cut3.json cad4d7a0b3ab) = cut + : S_RX_SEL 113->108 (the floating piece); S_ALERT_N 35->31 (its In3
  run (59.0,67.8)-(63.1,64.8)-(63.1,59.8)-(58.2,54.9), to the trial: the corridor beside P2C has room for one 0.25 track);
  HEAT1_I 54->62 by hand: via (60.2,68.2), In3 diagonal x+y 128.4 (0.29 mm edge gap to P2C_CLK_P, as on 9e; 0.19 for the via),
  x 63.8 north to (64.0,58.8) (g9.2's stub), and a 0.6 mm B link (66.2,51.8)-(67.6,51.8)-(67.7,51.7) at Q501.3's 9e spot
  joining the sense branch to the bus.  Kelvin: the sense now taps R505.1; the trial joins Q501.3 to R505.1 (bus widths).
  Checked by hand (build/rc3/a23/row_clear.py on d3's copper): every gap >= 0.188 mm.  t2 stopped; t3 launched (HEAT1_I first).

## Coordinator ruling (received 22:53 by date; the DECISIONS entry carries the time): TX1 v2 accepted
The coordinator accepts TX1's +41.4 ps and TX0's ~7 mm F trombone, for in5_split TX1 0. Every condition below is checked on the lane board with the trombone laid:
1. lane_match is at most 5.0 ps at every eps_eff corner. Give the corner spread, not just the nominal: the trombone is F microstrip and TX1's added length is In3/In2 stripline, so their corner drift differs.
2. The trombone stays inside TX0's reserve (F x 8.5-15, y 45-56.5), with its fence and ground vias. It adds no in5_split crossing, and pair_skew is unchanged.
3. dc.py passes on the reworked +3V3 and +2V5_CML pours, with no IPC row, and the CML feed is re-landed. Bridge copper is no more than the old stem's worth (P2f 2.81 covers this).
4. detour_check reads 0.

Order:
- pb16 without TX1 first: the critical path.
- Then g10.1 = g10 + TX1, folded by cut_refused and a trial on its 25 refusals.
- The campaign runs on g10.1 if the fold is ready within ~2 h of pb16. Otherwise it starts on pb16 on idle cores, and TX1 is ported by a rework later.
- The TX1 entry stays portable: zt takes it by a rework on its closed board.
- 22:53 (by date): correction. The interim report to the coordinator said "23:05", which was a guess; it was sent at about 22:52-22:53. From here on, every time in this file and in reports comes from `date` (HANDOFF section 5).
- 23:08 (by date): the helper is done. TX1 v2 meets conditions 1-4 on p1 (gen_tx1, 9f) with DRONECHIRP_TROM_HMAX=6.3.
  - lane_match after the retune: 0.2 ps [0.2, 4.4].
  - TX0's trombones are 6.30 and 5.79 mm deep, inside the reserve.
  - in5_split 7 (TX1 0, P2C 0).
  - dc PASS with no IPC rows.
  - detour 0.
  - Thermal: P2f 2.84.
  Relayed to the coordinator with three rulings: HMAX 6.3 or a tune.py clip; the bridge total 2.02 -> 2.06 against the stem layer 0.44 -> 0.41; a 9e zt planned build.
  The helper's 25 new plan refusals are mine (g10.1, after pb16). Files: build/rc3/a23/gen_tx1.diff, tx1_p1/, tx1_base/.

## 23:12 (by date): coordinator rulings (23:09) on TX1 v2
1. Trombone depth is 6.3 mm, set as the line's default (not a loose launch variable).
   - gen_9f/tune.py:339 and gen_g10/tune.py:339 now default DRONECHIRP_TROM_HMAX to "6.3" (md5 df3f231619fe; main gen's is 5110d34c3d55, default 10.0).
   - gen_zt_tx1 gets it when the zt line takes TX1.
   - The finish's tune reads it as follows: tools/rc3/finish.sh:59 (step "tune") runs tools/rc3/retune.py. retune.py:9-11 puts $M/gen first on sys.path, where $M is the tree holding tools/, i.e. the main repo. retune.py:34 imports tune, which is MAIN gen/tune.py:339 (TROM_HMAX, env DRONECHIRP_TROM_HMAX, default 10.0).
   - So a 9f finish needs DRONECHIRP_TROM_HMAX=6.3 in finish.sh's environment, or main gen's default changed. The coordinator sets it there.
2. Bridge copper: met (thermal P2f 2.84 measures the heat across the slot directly).
3. 9e: the coordinator runs zt_tx1_p9e. I stay on g10.
   - Order: pb16 first, then g10.1 with TX1's 25 refusals.
   - No parallel trials beyond one helper's worth. Hands off the other session's roof.py.

### Recipe rows, 9f line (for the coordinator's LAYOUT recipe)
- 9f-1: placement tools/rc3/placement_rc3_9f.json (a1975d20ef68) = 9e + tools/rc3/moves_9f.json (Q501 to (56.5, 59.1) B rot 90; C836 to (50.95, 60.78) B rot 90).
- 9f-2: gen_9f = main gen g9.2 + rc3_place.py (Q501 comment fix) + rc3_supply.py POURS Q501 _box(51.6, 40.0, 62.4, 53.0) + revb_plan.py (C827's escape; R803's lane-1 GND via) + lanes g1 + tune.py TROM_HMAX default 6.3.
- 9f-3 (g10, rewritten 00:58 by date): gen_g10 = gen_9f + lane table i (rc3_lanes.json 05dbb938aacb: RX1's ground vias on; REFCLK's B close box and pinned via pairs) + plan g10 = build/rc3/rc3_slow_g10.json b42cc7889ae5.
  - The plan comes from `fold_g10.sh a23f_t4 rc3_slow_g10_cut4b.json`. cut4b (10229c1834cc) = cut_refused(d3) + cut_box(the pour box, B, 0.2), then:
    - the HEAT1_I, S_ALERT_N and S_RX_SEL hand rows;
    - +3V3's pinned early escape (F to via (52.95, 60.05), In2 west to (49.0, 60.05));
    - the +3V3_RF In3 link entry;
    - less C401's refused F row.
  - Lane-table facts on this plan (the coordinator's rulings 00:45). These are not pinned in the table: the lanes are laid on g10's early copper.
    - CLK_Q2's via pair at (60.2, 63.2)/(60.2, 64.0), not lanes i's (60.0, 61.6); its In2 run is at y 61.95-62.25; 22.0 mm against 21.6.
    - REFCLK's middle via pair at (52.0, 59.5), not (52.0, 59.4), with its B column north of it. Both are outside every EM box.
- 9f-4 (g10.1): gen_g101 = gen_g10 + gen_tx1's routes.py hunk (the +2V5_CML In2 stem at x 65.5-67.9 and its finger; routes.py f0fb52cf5b50) + TX1 v2's lane entry (rc3_lanes.json 214c8eb2a019) + plan g10.1 = build/rc3/rc3_slow_g101.json d9b6bca085b7.
  - The plan is `fold_g10.sh a23f_t101 rc3_slow_g101_cut.json`, where the cut (e2c74a421759) = cut_refused(p101's 26 refusals on 12 nets) on g10.
  - Plus three pinned GND vias in the plan's GND entry (local stage): (60.15, 64.8), (49.6, 61.3) and (57.9, 68.65).
  - tune.py's TROM_HMAX default is 6.3 (FINISH_LINE=9f exports the same for the finish).
- 23:13 (by date): the coordinator's finish.sh note (it said 23:14, but its `date` reading was 23:13:09).
  - tools/rc3/finish.sh now takes FINISH_LINE=9e|9f (default 9e). 9f gates against tools/rc3/placement_rc3_9f.json and exports DRONECHIRP_TROM_HMAX=6.3 for the tune step; an explicit value in the environment wins.
  - placement_rc3_9f.json (a1975d20ef68) is tracked and committed.
  - Any 9f rehearsal or finish: FINISH_LINE=9f bash tools/rc3/finish.sh TAG BOARD.
  - The recipe rows go into LAYOUT at the coordinator's next docs step.
- 23:17 (by date): t3 plan point: 2444 laid, 0 refused (cut3 + lanes i).
- 23:27 (by date): t3 result.
  - Plan point: 2444 laid, 0 refused.
  - Trial: all 15 nets whole in the first pass, no negotiation.
  - Rails in pieces: +3V3 and +3V3_RF. KiCad (kicad_pieces --refill) agrees: +3V3 at (54.25, 61.10), +3V3_RF at (44.60, 68.80), design frame.
  - Cause, +3V3: U811.6 and C832.1 form an island. 9e's In2 way out (via (54.55, 59.75), In2 to (48.9, 55)) now lies under RX1's In2 lane. North of it sit REFCLK's moved via pair and the ground vias at y 59.4; CLK_Q2's In2 runs at y 60.55. d3 already had +3V3 in pieces.
  - Cause, +3V3_RF: d3's rails laid an In3 0.8 mm link (42.5,71.3)-(44.1,71.3)-(45.5,69.9)-(47.7,69.9). The trial's DET_CLK_DECL took In3 y 70.1 (x 40.8-46.9) first.
  - cut4 (27352e87dbbf) = cut3 plus pinned rows:
    - +3V3 (early, 12 -> 17 rows): F west of C832 to via (52.95, 60.05), then In2 west to (49.0, 60.05).
    - +3V3_RF (new plan entry, 3 rows): d3's In3 link.
  - Hand-checked with row_clear: worst gaps are via 0.199 to CLK_Q2P In2 and 0.229 to DET_CLK_CRMS's via.
  - t4 launched.
- 23:30 (by date): g10.1 prepared.
  - build/rc3/a23/gen_g101 = gen_g10 + gen_tx1's routes.py hunk. Its routes.py equals gen_tx1's (f0fb52cf5b50).
  - Its rc3_lanes.json is lanes i with gen_tx1's TX1 entry (214c8eb2a019).
  - ls4 (132542) stopped. ls5 (gen_g101) laid g101: 10 lanes, 0 refused.
    - TX1 is v2's: via pairs (62.1, 28.1) (63.6, 38.3), 74.4 mm.
    - P2C's north via pair is at (66.0, 25.6), as in v2.
    - Every other lane is identical to i.
    - in5_split 7 (TX0 4, LOOP0 3; TX1 0, P2C 0); detour 0.
  - Board: build/rc3/a23/ls5/g101.kicad_pcb.
  - Its rc3_slow.json gets g10's folded plan once t4 passes. Then a plan probe gives TX1's refusals on g10.
- 23:52 (by date): t4 result.
  - Plan point: 2446 laid, 1 refused: C401's F row (58.8,63.2)-(60.6,65.0), by CLK_Q2's moved via.
  - Trial: 15 of 15 whole. Rails in pieces: none.
  - But the early +3V3 rows (In2 at y 60.05) moved two lanes:
    - CLK_Q2's via pair (60.0,61.6) -> (60.2,63.6);
    - REFCLK's middle pair -> (52.0,59.5).
  - Lane server test (ls6, early rows from cut5: via (52.95,59.95), In2 at y 59.95): lanes i lay identically except CLK_Q2's In2.
    - CLK_Q2 now goes south of the strip: y 61.95-63.85 from x 47.1 to 56.0, 22.0 mm vs 21.6, about +2.7 ps.
    - Its via pair stays at (60.0,61.6).
  - Accepted: the clock trims absorb a few ps.
  - t5 = cut5 (3e7573e60ded), the same 15 nets.
- 23:52 (by date): pruned runs a23f_t1 and a23f_t3, and their gen copies (superseded).
- 00:15 (by date): t5 result.
  - Plan point: 0 refused. CLK_Q2's via pair stays at (60.0, 61.6); its In2 goes south.
  - Trial: 15 of 15 whole, with long detours: FF_NTC_B_N 80 items (its In2 now walls y 56.4), G1_INJN 37, S_ALERT_N 41.
  - Rails in pieces again: +3V3, from the escape's In2 end; the only way west is a 0.2 mm gap by G1_D's via (45.4, 57.6). Also +3V3_RF, at (68.5, 69.8).
  - t4 is chosen.
    - Plan point: 1 refused (C401's F row, cut by cut_refused -> cut4b 10229c1834cc).
    - Trial: 15 of 15 whole, short routes.
    - Rails whole.
    - Cost: CLK_Q2's lane lays its via pair at (60.2, 63.6), not (60.0, 61.6): 22.0 mm (F 3.1, In2 24.2) vs 21.6. Ground vias 1 outside, 1 by the ring, 1 signal via without (lanes i: 2/1/0).
    - REFCLK's middle pair is at (52.0, 59.5).
    - in5_split 15 (as pb15); detour 0.
  - Plan g10 = fold_g10.sh a23f_t4 cut4b -> build/rc3/rc3_slow_g10.json (b42cc7889ae5): 97 nets, 2775 items.
  - pb16 launched: gen_g10 + g10, placement 9f, frozen 9m, STOP_AFTER_RAILS.
- 00:16 (by date): g9.2 -> g10 diff. g9.2 had 96 nets and 2674 items; g10 has 97 nets and 2775 items.
  - Per net (items before -> after; rows removed / added):

    | net | items | removed | added |
    |---|---|---|---|
    | +3V3 | 12->17 | 0 | 5 |
    | +3V3_RF | 0->3 | 0 | 3 |
    | +5V_HEAT | 45->52 | 4 | 11 |
    | DET_CLK_DECL | 22->38 | 4 | 20 |
    | F9PB_3V3 | 23->24 | 1 | 2 |
    | FF_NTC_B_N | 32->41 | 4 | 13 |
    | G1_INJN | 20->23 | 2 | 5 |
    | HEAT1_I | 57->65 | 3 | 11 |
    | INJ1_P | 15->15 | 6 | 6 |
    | C401 | 22->28 | 6 | 12 |
    | U104-OUT1_N | 8->9 | 3 | 4 |
    | PLL_SYSREFREQ | 65->73 | 2 | 10 |
    | PPS_3V3 | 39->40 | 8 | 9 |
    | S_ALERT_N | 38->62 | 7 | 30 |
    | S_RX_SEL | 118->122 | 10 | 14 |
    | THERM_N | 66->71 | 3 | 7 |

  - EM boxes (moved_rows on pb15 -> t4; build/rc3/a23/moved_g10_t4.txt): only bankB, legs1 and lane1 are touched. bankA, lineA, lineB, legs0 and lane0 are untouched.
  - New runs beside lane, clock or RF structures: 7. The real ones:
    - DET_CLK_DECL In2 beside CLK_Q2's N leg: 2.52 mm at 0.40 mm.
    - PLL_SYSREFREQ In3 beside REFCLK2_P: 1.90 mm at 0.22 mm.
    - HEAT1_I B beside INJ1_P: 1.54 mm at 0.36 mm.
    - +3V3 In2 crossing REFCLK In3: 0.7-0.8 mm crossings, 0.38 gap.
  - The rest are same-net pairs.
- 00:16 (by date): a23f_p101 launched: plan probe of g10.1 = gen_g101 (TX1 v2) + plan g10. It gives TX1's refusals on g10.
- 00:35 (by date): pb16 rails done. Stages: early 148, local 32, plan 2595, 0 refused at every stage. 10 lanes, 0 refused. Rails in pieces: none. SPI_SCK's sig FAILED as on pb15. plan_gates launched.
- 00:35 (by date): pb16 checks on rails.kicad_pcb.
  - plan_ends: 0 near-miss joints (PASS); 104 free ends (pb15: 87).
  - clk_clear: 0 FAIL. Against switching nets: 2 stretches (as pb15). Slow nets listed: 2 (pb15: 1); the new one is P2C_CLK_P beside Net-(R507-Pad2), In3, 2.0 mm at 0.27.
  - detour_check: 0.
  - in5_split: 15 on 8 nets (as pb15; TX1 comes with g10.1).
  - plan_gates (PGID 194115) running.
- 00:35 (by date): p101 (g10.1 probe: gen_g101 + plan g10).
  - Refused: 1 at the local stage (F9PA_SCL_C B) and 25 at the plan point, on 12 nets. Rails whole.
  - These are the helper's p1 list, plus S_ALERT_N's via (63.9,45.2) from its g10 re-route. FF_NTC_B_N's B row is refused by +2V5_CML copper (the new stem).
  - cut_refused gives rc3_slow_g101_cut.json (e2c74a421759).
  - t101 launched: a plan trial of the 12 nets on gen_g101.
- 00:36 (by date): moved_rows on pb16 is identical to t4's (build/rc3/a23/moved_g10_pb16.txt). plan_rows on pb16: OLD-only 0/63, NEW-only 162/162, common 2611/2611, so pb16 carries g10 exactly.
- 00:44 (by date): pb16 plan_gates finished at 00:40:14 (exit 1, as pb15). build/rc3/gates/plan_gates_pb16.log, planned_pb16_table.txt.

  | gate | pb15 | pb16 |
  |---|---|---|
  | fill | 58 zones | 58 zones |
  | dc | 1 over: +3V3_PLL 1.471 % | 1 over: +3V3_PLL 1.466 %; no IPC row on either |
  | dc_pin | PASS 1.454 A | PASS 1.454 A |
  | pdn | 16 of 50 over | 16 of 50 over |
  | cavity | 3 modes flagged | 4 modes (see below) |
  | checks | 10 FAIL of 27 | 10 FAIL of 27, same rules |
  | jlc | 4 gated rules failing | 4 gated rules failing |
  | drc | 2 clearance; 814 viol., 197 unconn., 215 parity | 1 clearance; 830 viol., 202 unconn., 215 parity |
  | heater_tj | PASS | PASS |
  | thermal | PASS (9e: 4.15 ps, 0.0167 dB) | PASS 2.80 ps, 0.0165 dB |
  | drain_pour | 137.8 mm2 (Q504) | 134.5 mm2 (Q501), PASS >= 120 |
  | drain_guard | 0 PASS | 0 PASS |

  - checks rows that moved: ep_vias 2 -> 1; fast_return 56/112 -> 50/113; power_vias 204 -> 202; gnd_pad_via 9 -> 10; copper_short 2 -> 1 (the remaining one is FL2301-CELL/GND, not g10's).
  - jlc: spacing_3w 263 -> 275 pairs. New: CLK_Q2P 1 -> 8 pairs beside its own Q2_N, from the moved lane; LOOP1_P beside FF_NTC_B_N, worst 2.62 -> 1.95 widths at (62.9, 72.8).
  - jlc: acid_trap 24 -> 26 acid traps (+2: P2C_CLK_P F 66 deg at (58.17, 69.2), its 0.2 mm shift; HEAT1_I B 45 deg at (60.0, 67.8), my hand row's corner). Right angles 234 -> 236, among them U103-Q2_N F at (61.3, 63.3) and (61.5, 63.5), "miter it".
  - jlc: stitch 35 -> 37 nets. New: CLK_Q2P and U103-Q2_N, each 1 point, 3.04 and 3.07 mm on In2 at (48.65, 61.95) and (48.97, 62.25): the CLK_Q2 lane's In2 run moved south to y 61.95-62.25, away from the ground vias that served it at y 60.55. (jlc's rows are in rules_check's frame, board_frame.origin = the aux origin less BOARD_H = KiCad - (30, 21) = design - (0, 6); corrected to design here at 00:58 by date.) in5_split 15 = 15 (P2C_CLK_N's crossing moved 0.2 mm).
  - cavity (build/pi/cavity_pod_rc3_pb16.log): In3-In4's two flags unchanged. In1-In3's flag shrank (CLK_Q2P via, 10.79 -> 11.00 GHz, 9.1 -> 1.0 mm2). New: In4-B 7.42 GHz near 7.5, 5.2 mm2, centroid design (56.7, 68.5), strongest fast via INJ1_N at (55.5, 68.8) (the pi extract's frame is design + (25, 25); corrected 00:50 by date, the first entry said (51.7, 78.5)). The B pocket is walled by REFCLK's re-laid B column (x 52.9-53.3, y 65.6-68.8), U104-OUT1_N's new via (54.4, 69.9) and B stub (g10's bankB rows) and LOOP1's B pair (x 57.5-57.9). Plan-stage flag: the finish's islands and stitch steps add ground vias in such pockets. Watch it on the campaign and finish.
  - DRC unconnected +5: DET_CLK_DECL 0 -> 1, G1_INJN 0 -> 1, GND 7 -> 8, PLL_SYSREFREQ 2 -> 3, S_RX_SEL 3 -> 4: all g10 nets. The full build should join them; the campaign is the test.
  - Verdict: pb16 passes the directive's list. Nothing refused, rails whole, plan_ends 0, dc without an IPC row, Tj and thermal PASS, drain_pour 134.5 >= 120, drain_guard 0, clk_clear 0 FAIL. Every other gate is level with pb15, except the items above.
- 00:45 (the coordinator's Fri Dec 11 12:58:40 AM PST 2026): rulings on pb16.
  1. CLK_Q2's lane change is accepted. The missing ground via goes back in the PLAN: CLK_Q2 is a 3.75 GHz clock, held at 1.0 mm with no waiver. Check it on the plan board: fast_return for CLK_Q2's vias at 1.0 mm or less, and stitch's 3.04 mm point gone. If the plan has truly no room, fix_vias may do it in the finish, and the finish's fast_return must then show it fixed. Lane match after the retune covers the +2.7 ps.
  2. REFCLK's middle pair (52.0, 59.5) and its B column north are accepted as a lane-table fact. Record it in the recipe row.
  3. HEAT1_I's Kelvin topology is accepted on kelvin PASS, with the analog_ref pre-ruling as the condition: HEAT1_I's length under a rail on the facing layer at most 1.5 x 9e's (34.6 mm under +2V5_CML on dry_zv93, so 51.9 mm), and no switching rail added over it. Report it on pb17 and on the campaign's best.
  4. Free ends: the judges are plan_ends' near-miss joints (0) and the campaign's unrouted and KiCad counts.
  - Also: the In4-B cavity flag is mine to follow through. A pinned B ground via or the finish's stitch must clear it; check at pb17. The early pb16 seed is fine. Order: t101 -> fold -> pb17 -> 3-4 seed campaign on g10.1.
- 00:58 (by date): HEAT1_I under rails (tools/rc3/analog_ref.py on the filled planned boards; build/rc3/a23/analog_pb1{5,6}.txt).
  - pb16: 15.5 mm under +2V5_CML on In2 (pb15, 9e planned: 15.4). The limit is 51.9; no other rail, so PASS.
  - Elsewhere on pb16: FF_NTC_B_N 1.7 -> 3.3 mm under +2V5_CML plus 1.0 under +3V3_RF (g10's re-route), and REF_MON_AC 0.8 under +3V3 at (34.45, 96.8) (rails stage; not a g10 net).
- 00:58 (by date): t101 (g10.1's trial) done.
  - Every stage laid with 0 refused: early 148, local 31, plan 2570; 10 lanes. All 12 trial nets whole. Rails in pieces: none.
  - Fold: fold_g10.sh a23f_t101 rc3_slow_g101_cut.json -> build/rc3/rc3_slow_g101.json: 97 nets, 2849 items.
  - Rows (g10 -> g101): S_F9PB_SDA 18->28, VIO 209->221, F9PB_SCL_C 17->19, F9PA_3V3 5->19, F9PA_SCL_C 12->23 (local stage; laid after the lane pass, so the lanes do not see them), F9PB_PPS_IN 28->33, S_TRIG 85->92, TX_EN_3V3 116->117, F9PB_3V3 24->26, S_F9PA_SDA 9->13, S_ALERT_N 62->66, FF_NTC_B_N 41->43.
- 00:58 (by date): the pinned ground vias (ruling 1 and the cavity), as rows of the plan's GND entry. The entry's stage is local, which build order lays right after the lane pass (early -> lanes -> local -> RF nets, fan-outs -> plan). Each via is checked by lay_slow against the copper already there.
  - (60.15, 64.8): CLK_Q2's N via (60.2, 64.0). lane_gnd_vias finds no spot: PAD_KEEP 0.75 is barred by C825.1 (INJ1_P) at 0.49. This spot is 0.80 from the N via (outside the 0.8 antipad, so the fills join it). Edge gaps on pb16: 0.19 to C401's F row, 0.25 to INJ1_P's F row, 0.32 to HEAT1_I's B row. GND fill on B, In2 and In3.
  - (49.6, 61.3): CLK_Q2's In2 run, 1.14 mm from its worst stitch point. Gap 0.35.
  - (57.9, 68.65): the In4-B pocket. On pb16's filled board plus this one via, the cavity rerun shows In4-B 0 flagged, 3 flags in all, as pb15 (scratch run, /tmp/claude-1000/s/203780882573/scratchpad/cav). Gap 0.18 to C137.1 (U104-OUT1_P's pad), 0.35 to U104-OUT1_P's In3 row. It cuts a hole in the +2V5_CML pour on In2.
  - None of g10.1's rows comes within the router's 0.16 of any of the three.
  - First tried as a lanes.py hunk ("gnd_at" in the lane table). Reverted: the plan's GND rows do the same at the same point of the build, with no change to gen code.
  - plan g10.1 is now build/rc3/rc3_slow_g101.json d9b6bca085b7, in gen_g101 (lanes 214c8eb2a019, routes.py f0fb52cf5b50, tune.py df3f231619fe).
- 00:58 (by date): pb17 launched (PGID 200852): gen_g101 + g10.1, placement 9f, frozen 9m, SEED 1, STOP_AFTER_RAILS.
- 01:17 (by date): pb17 rails done.
  - Every stage laid with 0 refused: early 148, local 46 (31 + F9PA_SCL_C's 12 + the 3 GND vias), plan 2658; 10 lanes.
  - Rails in pieces: none. SPI_SCK FAILED as on pb15 and pb16.
  - TX1 is v2's lane: 74.4 mm, via pairs (62.1, 28.1) (63.6, 38.3). CLK_Q2 and REFCLK are as on pb16.
  - plan_ends: 0 near-miss joints; 123 free ends (pb16 104).
  - clk_clear: 0 FAIL. Against switching nets 2 stretches; 1 slow-net stretch listed.
  - detour: 0.
  - plan_rows (g10 vs g10.1): OLD-only 0/26, NEW-only 102/102, common 2747/2747. pb17 carries g10.1 exactly.
  - moved_rows g10 -> g10.1, on the pb16 and pb17 rails boards (build/rc3/a23/moved_pb17.txt). Per box, removed/added:

    | box | net | removed | added |
    |---|---|---|---|
    | bankB | GND (the pocket via) | 0 | 1 |
    | legs1 | FF_NTC_B_N | 1 | 3 |
    | legs1 | GND (CLK_Q2's N via) | 0 | 1 |
    | lane1 | F9PA_3V3 | 1 | 14 |
    | lane1 | F9PA_SCL_C | 1 | 8 |
    | lane1 | F9PB_PPS_IN | 1 | 2 |
    | lane1 | F9PB_SCL_C | 1 | 4 |
    | lane1 | S_TRIG | 2 | 4 |

  - New runs and crossings beside lane structures: 8, all at TX1 v2's new route or P2C.
    - Same-layer runs: S_TRIG In3 beside TX1_P, 1.90 mm at 0.30; S_F9PA_SDA B beside P2C_CLK_P, 1.02 mm at 0.36; F9PA_SCL_C In3 by TX1_N, gap 0.35.
    - In2-over-In3 crossings of TX1, each 0.5-1.1 mm: F9PA_SCL_C, F9PB_3V3, S_TRIG (x2) and VIO.
- 01:17 (by date): plan_gates pb17 launched (PGID 205848).
- 01:18 (by date): campaign a23f_c17 launched on g10.1 (PGID 206351): seeds 1-4, MAXLOAD 14. Seed 1's PGID is 206887.
  - Started on the rails-stage result, alongside plan_gates, to stay inside the 2 h window (pb16 finished 00:40).
  - a23f_c16 (the pb16 seed) is still running.
- 01:23 (by date): pb17 plan_gates (exit 1, as pb16). Checks against the coordinator's list:
  - CLK_Q2: N via (60.2, 64.0) no longer in fast_return (pb16 1.7 mm). jlc stitch: CLK_Q2's points gone; 37 -> 33 nets.
  - Cavity: In4-B 0 flagged; the pocket via works.
    - New In2-In3 flag: 7.68 GHz near 7.5, 14.1 mm2, design (42.5, 90.6), SQ_N's via at (41.2, 88.3) 0.66.
    - Cause: rails-stage variance, not a plan row. On pb17 the rails router laid +3V3 In2 0.2 and +3V3_PLL there; pb16 had +3V3_RF's In2 0.8.
    - Total flags 4, like pb16, but a different set.
  - +2V5_CML: 2.90 mV, 0.116 % (pb16 2.95 mV, 0.118 %). No IPC row. The pocket via's hole costs nothing measurable.
  - bankB: the pocket via is counted (moved_rows, bankB GND +1).
  - fast_return 50 -> 49 of 115. P2C_CLK's (57.6/58.4, 69.8) improve 1.75 / 1.6 -> 1.19 / 1.25, by the pocket via.
  - drain_pour 134.5 PASS; drain_guard 0 PASS; kelvin PASS; heater_tj PASS; thermal P2f 2.81 ps, Ls 0.0164 dB PASS.
  - jlc: in5_split 15 -> 7 on 4 nets (TX1 v2: TX1 0). spacing_3w 277; acid 26; stitch 33.
  - DRC: 1247 items (830 / 202 / 215), = pb16. copper_short 1 (FL2301-CELL, as before).
  - **+3V3_PLL: 1.466 % -> 2.375 % (78.1 mV).**
    - The rails router gave pb16's +3V3_PLL trunk corridor (In2 0.8, J1 west and down the west edge, 104 mm) to +3V3_RF.
    - It then routed +3V3_PLL at 0.2 mm down the east edge: B 55 mm, F 50 mm.
    - finish.sh's pll step widens only tracks of 0.25 mm or more, so the finish could not fix it.
    - Nothing new in the plan displaced +3V3_RF's pb16 route; only the other rails did. This is rails variance on g10.1's changed board. c16 (pb16's plan, seed 1) has the good trunk.
- 01:26 (by date): plan g10.2 = g10.1 + pb16's +3V3_PLL trunk, appended to the +3V3_PLL entry (local stage, laid after the lane pass).
  - Taken with tools/rc3/net_rows.py on pb16's rails board: the items 0.4 mm and wider, plus the 12 vias at their ends; 77 lines, 12 vias.
  - Checked against pb17's copper other than the rails nets: 0 conflicts at the router's 0.16.
  - Extent: x 0.8-55. The In2 part runs west of x 50, clear of TX1 v2's +2V5_CML stem at x 65.5-67.9.
  - build/rc3/rc3_slow_g102.json 76b34c080fc3: 97 nets, 2941 items. gen_g102 = gen_g101 with it.
  - pb18 (PGID 210751) launched 01:26: gen_g102, placement 9f, SEED 1, STOP_AFTER_RAILS.
  - The campaign a23f_c17 runs on g10.1, so each seed's +3V3_PLL is to be read. If the seeds' +3V3_PLL is narrow, the campaign goes again on g10.2 once pb18 passes.
- 01:28 (the coordinator's `date`): rulings.
  - c17: let it finish. Its unrouted and KiCad counts judge g10.1's routing.
  - g10.2 (pb16's +3V3_PLL trunk pinned) is accepted. pb18's plan_gates must show dc +3V3_PLL at or under pb16's 1.466 %.
  - If pb18 passes, start the campaign on g10.2. Stop c17's seeds only if cores run short (load over ~24).
  - The In2-In3 cavity flag by SQ_N's via (rails variance): check it on pb18 and on the campaign's best. The finish's stitch must clear it, or a pinned GND via as for In4-B.
  - The coordinator is testing finish.sh's pll step at --min 0.20 on pb17's board.
  - Report pb18, and kicad_pieces on the first campaign seeds. Keep this file current at each milestone.
- 01:31 (by date): a23f_c16 (pb16's plan g10, seed 1, full build) finished at 01:31.
  - Router: 12 nets with unjoined pieces.
  - KiCad: 13 nets in pieces, 16 links (tools/rc3/kicad_pieces.py, build/rc3/a23/kp_a23f_c16_s1.txt): GND 2, FF_EN_B 2, REF_OUT2N 2, and 1 each for HEAT4_SET, +3V3, TP_FF_B, INJ0_N, SPI_SCK, Net-(C515-Pad1), Net-(D402-K), FF_NTC_B_P, FF_NTC_A_P and DET_CLK.
  - The old c16 campaign (placement e672019bbcd2) had 9-12 nets and 10-13 links.
  - g10's plan-stage unconnected nets (DET_CLK_DECL, G1_INJN, PLL_SYSREFREQ, S_RX_SEL) are all whole.
  - +3V3_PLL keeps the 0.8 trunk.
- 01:31 (by date): pb18's local stage laid 135 = 46 + the 89 trunk rows, 0 refused.
- 01:46 (by date): pb18 (g10.2) rails: **rails in pieces: +2V5_CML.** g10.2 is rejected as it stands.
  - Stages: 0 refused (early 148, local 135, plan 2658); 10 lanes.
  - The rails pass routed +5V, +3V3_RF, +2V5_CML (FAILED), +3V3. +3V3_PLL was already whole on its trunk.
  - KiCad (kicad_pieces --refill), +2V5_CML 2 links:
    - (48.4, 63.3) B to (45.5, 61.8) F;
    - R496.2 (60.1, 22.5) to a B track at (61.8, 18.0).
  - Cause: on pb17 the rails routed +2V5_CML's In2 at x 29.1, y 85.8-104.3. The trunk's south leg (In2, y 89.1-90.1, x 23.2-34.3) crosses it, and pb16's own +2V5_CML topology (TX1 v1's stem) no longer applies.
- 01:49 (by date): plan g10.2b = g10.2 less the trunk's 6 south-leg rows east of (23.2, 89.1); the router joins the last ~12 mm to the PLL. build/rc3/rc3_slow_g102b.json 713bd22c8d5a, in gen_g102b.
  - pb19 (PGID 222363) launched: SEED 1, STOP_AFTER_RAILS.
  - The fallback is the coordinator's finish-side fix (pll step at --min 0.20) with the campaign on g10.1.
- 01:49 (by date): c17's four seeds (g10.1) all have the same narrow +3V3_PLL on their first-pass snapshots as pb17: B 0.2 55 mm, F 0.2 50 mm, In2 0.2 8 mm. The seed does not change the rails' +3V3_PLL. So every g10.1 board needs the finish-side widening (the coordinator's pll --min 0.20 test), or the line moves to a plan with the trunk (g10.2b, pb19).
- 02:05 (by date): load 41 on 32 cores. 24 of it is the GPSDO session's nmea_check.py (PGID 226864, under timeout 1200, cwd GPSDO-PYNQ-Z2/analysis/roof_20261210); not mine, left alone. Mine: c17 s1-s4 (all in repair) and pb19 (plan stage). No new campaign until the load is under ~24.
- 02:16 (by date): coordinator (02:16:42 by its date reading; its message said 02:17): finish.sh's pll step now widens +3V3_PLL from 0.20 mm (committed). On pb17's rails board that takes dc.py's +3V3_PLL from 2.369 % to 1.282 %; the after-finish limit is 1 %. The rule stands: if pb19's rails are whole and +3V3_PLL is at or under 1.466 %, start the g10.2b campaign; otherwise g10.1 plus the finish. My note: 1.282 % is still over the 1 % limit, so g10.1 plus the finish still needs a check on a finished board.
- 02:19 (by date): pb19 (g10.2b) rails: **rails in pieces: +2V5_CML** again. Same KiCad links as pb18:
  - (48.4, 63.3) to (45.5, 61.8);
  - R496.2 (60.1, 22.5) to (61.8, 18.0).
  - Cause (near-diff against pb17, 3 mm round R496): +3V3_RF lost its In3 run at y 21.1-22.3, x 58.6-64.5, and took B at y 22.2 (0.4 mm). That B run is +2V5_CML's pb17 path from R496 north to (62.5, 18.8).
  - The pinned trunk moves +3V3_RF in many places (pb17's +3V3_RF has about 50 track or via conflicts with pb16's trunk), and +3V3_RF routes before +2V5_CML.
  - No copper differs within 2.5 mm of the second link; that piece hung on the lost path.
  - By the coordinator's rule, the line is g10.1 plus the finish (c17 running).
- 02:21 (by date): one more plan test on idle cores (load 8): **g10.2c** = g10.2b + pb17's whole +2V5_CML (273 lines, 64 vias; tools/rc3/net_rows.py) pinned at the local stage, 0 conflicts with the trunk rows.
  - build/rc3/rc3_slow_g102c.json e6cb0f356f7f: 98 nets, 3272 items.
  - pb20 (PGID 234794) launched, SEED 1, STOP_AFTER_RAILS.
  - Pass: rails whole, 0 refused, dc +3V3_PLL ≤ 1.466 %, plus the usual plan_gates list.
- 02:29 (by date): pb20 (g10.2c) local stage: 466 laid = 129 + 337 (+2V5_CML's 273 lines and 64 vias), 0 refused; early 148; 10 lanes.
- 02:28:59 (by date): c17 s3 (g10.1, seed 3) ended.
  - Router: 15 nets with unjoined pieces; 22 UNROUTED lines.
  - KiCad: 16 nets in pieces, 18 links:
    - GND 2, G1_INJP 2;
    - 1 each: +2V5_CML, Net-(U301-R_N), Net-(D403-A), TP_FF_B, INJ0_N, SPI_SCK, Net-(C515-Pad1), REF_OUT2N, Net-(Q501-G), Net-(D402-K), FC_RTS_OUT, FF_NTC_A_N, FF_NTC_B_P, FF_NTC_A_P.
  - This is worse than c16 s1's 13 / 16, and it breaks an RF net (G1_INJP), a rail (+2V5_CML) and Q501's gate.
  - +3V3_PLL is narrow (0.2 mm: B 46, In2 16, F 18 mm).
  - INJ0_N's R285.2 is walled in (POCKET ESCAPE fails) on every seed of the old c16 campaign and the new ones. The zt line fixes it in its rip-repair runs.
- 02:31 (by date): c17 s2: router 16, KiCad 17 nets / 20 links. c17 s1: router 19, KiCad 21 / 24.
  - Every c17 seed (s1-s3) has these nets in pieces, which c16 s1 (g10) does not: G1_INJP 2, +2V5_CML 1, Net-(U301-R_N) 1, Net-(Q501-G) 1. G1_INJP fails the first pass on all three, with the same step counts (R813.1 walled in 3110, C827.1 walled in 5548): deterministic, not seed variance.
  - G1_INJP has three pads: R813.1 (42.58, 64.35), C827.1 (55.95, 60.91), C825.2 (58.44, 65.25). It is the router's lead net (DRONECHIRP_LEAD), routed first after the rails.
  - On c16 s1 its route ran about 150 mm (In2 north to y 37, In3 east at y 28.6, down x 63.9, B east and south to (78.9, 71.9), back west at y 81.8, then up to C825.2 through a via at (57.9, 68.7)).
  - Checked against pb17's board (tools: scratchpad row_conf.py), that route has 68 conflicts:
    - TX1 v2's TX1_P In3 run y 28.55, x 49.9-61.3 (the same corridor) and TX1_N F x 63.78;
    - pb17's rails: +5V In2 (41.3, 43.7)-(43.6, 51.5) and +3V3 In2, across its In2 path; +3V3_PLL's 0.2 mm B down x 78.7;
    - **my pocket via (57.9, 68.65), which stands on G1_INJP's via (57.9, 68.7), its only escape south from C825.2.**
  - Net-(Q501-G): Q501.1 walled in on B (pocket (57.1, 59.8)-(60.0, 64.7)). The final copper round c16 s1's route is the same, so it is blocked at route time (rails and the first pass).
- 02:38:50 (by date): fix by trial, the project's usual way.
  - Trials route G1_INJP, Net-(Q501-G), Net-(U301-R_N) and INJ0_N at the plan point, before the rails, and keep them; the rails then route round them.
    - a23f_t102 (PGID 245427): on g10.1.
    - a23f_t103 (PGID 245436): on g10.1n = g10.1 less the pocket via (build/rc3/rc3_slow_g101n.json 53dd73b74024).
  - Passing rows fold into the plan.
  - cav2 (PGID 243339): cavity check on c16 s1's full board (G1_INJP's via in the pocket, no ground via), to see whether In4-B flags with the full copper.
- 02:38 (by date): pb20 (g10.2c) plan point: **4 rows refused.** DET_CLK_DECL's In3 rows at (40.3-40.8, 69.5-70.1) were refused by a ground via, laid after the pinned +2V5_CML moved the fence and island vias.
  - g10.2c is rejected; pb20 (234794) stopped at 02:39:17.
  - The trunk line (g10.2/2b/2c) is closed: pb18 and pb19 failed the rails (+2V5_CML), and pb20 failed 0 refused.
  - The line stays g10.1, plus the finish's pll step (from 0.20 mm), for +3V3_PLL.
- 02:38 (by date): cav2, a cavity check on c16 s1's full board (filled; G1_INJP's via at (57.9, 68.7), no pocket ground via):
  - **In4-B: 0 flagged.** pb16's In4-B flag was a rails-board artefact; the full copper breaks up that B pocket. So the pocket via is not needed, and it costs G1_INJP. Dropped: plan g10.1n.
  - The board is unfinished (no stitch yet). Other flags:
    - In1-In3: 11.06 GHz near 11.25, 1.0 mm2, design (40.9, 65.1), by CLK_Q2P's via (40.2, 64.6).
    - In3-In4: 3.67 GHz near 3.75, 31.7 mm2, design (70.3, 52.0), by INJ1_P's via (70.5, 63.2).
  - To check again on the finished best board.
- 02:39:17 (by date): t102 (on g10.1, with the pocket via) stopped as moot; t103 (g10.1n) goes on.
- 02:39 (by date): coordinator's ack and pre-ruling.
  - Agreed: the trunk line is closed, c17 is superseded, the pocket via is dropped (g10.1n), and t103 goes ahead.
  - **TX1 v2 stays** (verified on in5_split, lane_match, thermal and dc; the zt line carries it).
  - If t103's router can't place G1_INJP whole, G1_INJP gets a planned row. A 150 mm route is itself a problem for an injection net in the GNSS chain.
    - Plan it short, coexisting with TX1 v2: In2/In3 west of x 49, or F/B where the GNSS keep-out allows.
    - Run detour_check and the GNSS keep-out check on it.
    - Only if no planned route exists: both costs side by side (the G1_INJP row's length against moving TX1 v2's In3 north leg).
  - The two cavity flags from c16 s1's unfinished board stay with me through the finish:
    - In1-In3 11.06 GHz by CLK_Q2P's via;
    - In3-In4 3.67 GHz by INJ1_P's via (70.5, 63.2). It sits on the 3.75 GHz fundamental, so it **must clear**: by the finish's stitch, or else a stitch or pinned GND via beside INJ1_P's via.
  - My note: even if t103 makes G1_INJP whole, I check its length; if it's a long detour I plan it short by hand per the ruling.
- 02:45 (by date): c17 s4: router 14, KiCad 16 nets / 18 links; again G1_INJP 2, +2V5_CML, U301-R_N, Q501-G.
  - **c17 summary (g10.1), KiCad nets / links:** s1 21/24, s2 17/20, s3 16/18, s4 16/18. All worse than c16 s1 (g10) at 13/16.
  - Superseded by g10.1n plus t103's rows.
- 02:57 (by date): t103 (g10.1n) trial at the plan point: early 148, local 45, plan 2658, **0 refused** (the pocket via gone).
  - First pass: G1_INJP whole (15 items, F and In2: short); Q501-G 2 pieces (from R504.2 walled in, 2.44 M steps); U301-R_N whole; INJ0_N whole.
  - Negotiation (8 rounds): all 4 whole. But G1_INJP gave way to Q501-G and came out **111.6 mm, 7 vias** (In2 50, In3 37, B 22, F 2). Too long under the coordinator's ruling.
  - Other lengths: Q501-G 78.9 mm (a DC gate drive; length is no concern), U301-R_N 14.0 mm, INJ0_N 13.6 mm.
  - So G1_INJP's short route closes Q501-G's only exit from Q501.1's B pocket. Q501-G must take another exit, not G1_INJP.
- 02:59 (by date): a23f_t104 (PGID 252237) launched on g10.1n: the same four nets, G1_INJP first, **no negotiation**, to dump G1_INJP's short route.
  - Then: check it (length, detour_check, GNSS keep-out, clk_clear) and plan Q501-G's exit by hand round it (Q501.1's c16 s1 exit was B to a via (60.0, 60.9), then F east).
  - t103 is left to finish its rails as the fallback (the negotiated set).
- 03:01 (by date): t103's rails: **rails in pieces: ISNS_GNSS** (isns FAILED). The negotiated G1_INJP (111.6 mm) also blocks the GNSS sense line, so t103 is no fallback. t103 (245436) ended by itself.
- 03:15 (by date): t104 (no negotiation, G1_INJP first): **G1_INJP whole, 32.1 mm** (In2 27.5, F 4.6, 1 via).
  - Route: A (42.58, 63.8) on In2, up x 41.2 to y 59, east at y 56.4 to x 51.6, diagonal to C827's via (55.3, 60.2); then In2 east at y 61.0 to a via (59.9, 61.0), and F down x 58.6 to C825.2.
  - That via and F run are Q501-G's only exit (c16 s1: via (60.0, 60.9), then F east), so Q501-G is walled in (from R504.2, 2.44 M steps). U301-R_N 14.0 mm and INJ0_N 13.6 mm are whole.
  - Note: G1_INJP's In2 diagonal (51.6, 56.4)-(55.2, 60.0) runs 0.92 mm beside RX1's In2 diagonal for about 5 mm. To check with clk_clear, the GNSS keep-out check and detour_check.
- 03:16 (by date): a23f_t105 (PGID 254691): the same, but Q501-G first. If G1_INJP comes out short round Q501-G's exit, that's the plan; else I hand-plan Q501-G's exit off G1_INJP's route.
- 03:19 (by date): t104's rails: **rails in pieces: +3V3.**
  - KiCad link: (40.8, 58.3) via to (52.95, 60.05) In2. G1_INJP's short In2 route (y 56.4 run and the diagonal to (55.2, 60.0)) crosses +3V3's pb17 In2 corridor ((43.1, 52.7)-(50.4, 60.0), then y 60/61), and the rails router found no other way.
  - KiCad's +2V5_CML link (45.5, 61.8)-(48.4, 63.3) is on pb17's rails board too (pour-based; the router counts it whole), so it isn't new.
  - t104 is rejected; t104 (252237) ended by itself.
- 03:35 (by date): t105 (Q501-G first): Q501-G 78.8 mm and whole; **G1_INJP 111.6 mm**, the same as t103's negotiated route. Rails: **ISNS_GNSS in pieces.**
  - Cause: G1_INJP's long loop (C825 out south through (57.9, 68.7), round by (34.4, 86.7) and (28.5, 69.5), back in at (38.9, 57.8)) takes ISNS_GNSS's via (38.8, 57.6) (pb17).
- Diagnosis of the 9f knot round Q501's plateau pads (Q501.1 B 58.05-59.55 x 61.25-63.25; Q501.2 and Q501.3 beside it). On 9e (zz98) G1_INJP is 37.8 mm and Q501-G 54 mm; on 9f (c16 s1) they are 191 and 295 mm.
  - C825.2 on 9f: its planned south escape (58.44, 66.8) is walled in on In3 by INJ1_N and U104-OUT1_P.
  - North of C825.2 the F pair RX1 separates it from C827, and the only via spot is Q501-G's exit (59.9-60.0, 60.9-61.0).
  - C827's via (55.3, 60.2) is boxed by CLK_Q2's In2 pair, S_RX_SEL and REFCLK on In3, Q501 on B, and RX1 on F. The only In3 drop (51.0, 62.2) is 0.7 mm off CLK_Q2's In2 line (the escapes keep 1.2 mm), so I didn't take it.
- 03:44 (by date): **plan g10.1b** (build/rc3/rc3_slow_g101b.json 705dbf77fb5e, gen_g101b).
  - g10.1n + G1_INJP planned (37.6 mm rows, 40.6 with the escapes, no extra via):
    - C825's escape moves west to (57.0, 65.3) (gen_g101b/revb_plan.py d2c56d0f79b7, one esc line);
    - an In3 row runs from it to R813's via (scratch A* on pb17 with the rails set aside, cleared at 0.159 mm or more);
    - t104's In2 row runs from R813's via to C827's, as zz98 has it.
  - a23f_t106 (PGID 258501): trials Q501-G, U301-R_N and INJ0_N on g10.1b, then the rails.
  - The risk is +3V3: t104's rails failed with the same In2 row, but there G1_INJP also ran In2 at y 61.0 to (59.9, 61.0), which is now gone.
- 03:44 (by date): coordinator (f0535c3): power_vias_dc now judges heater-string vias from dc.py's heater solve (string 1 at 0.75 A, strings 2-4 at 0.50 A; pass at no more than half the drill's limit).
  - Open on dry5: string 1's lone vias (R509.2, R510.2 x2, HEAT1_I by L390), and R532.2's 0.25 mm drill.
  - For 9f: where g10.1x plans string 1's rows, pin a second via at each layer change (two 0.60/0.30, or one 0.50 mm drill). **To do on g10.1b.**
- 03:46 (by date): string 1 against the heater-via gate (9f, plan g10.1b).
  - String 1's chain (sim/pi/cases_pod.py): R511, R510, R509, R508, R507, Q501, sense R505.
  - Of its links, g10.1b plans only HEAT1_I. Its 0.75 A path, Q501.3 to R505.1, is all B (0.4 mm: (54.8, 63.1)-(55.5, 63.8)-(58.1, 63.8)-(60.2, 65.9)), with no layer change. HEAT1_I's planned vias are on the Kelvin branch and bus (0 A). So there is **nothing in the plan to pin.**
  - The other links aren't in rc3_slow; the router lays them in its local-nets step (pb17 rails board), each with single 0.45/0.25 vias, 12 in all:
    - R510-Pad2: 5 vias (0.4 mm; R511.1 (38.5, 54.0) to R510.2 (62.5, 42.0), 85 mm round the north);
    - R509-Pad2: 3 vias (0.6);
    - R508-Pad2: 2 vias (0.6);
    - R507-Pad2: 2 vias (0.4).
  - Twin-via room (a 0.6/0.3 twin 0.8 mm off, gap ≥ 0.16 on pb17's rails board, before signals): 9 of the 12 have it; R507-Pad2's two and R509-Pad2 (65.0, 46.9) have none.
  - Proposal, not done: freeze these four links as local-stage plan rows with twin vias (g10.1c). Needs a plan test; queued after t106's fold.
- 03:56 (by date): coordinator (6a822d2): stitch_rc3.py has a "cavity" step, run when DRONECHIRP_CAVITY_BOXES="x0,y0,x1,y1;..." (board mm) is set.
  - It puts a ground via within DRONECHIRP_CAVITY_MM (default 2.5) of every point in each box, keeping 0.5 mm off other nets' F/B zones.
  - finish.sh sets the boxes only on 9e. **On 9f I set them myself before finish.sh**: a box round INJ1_P's In3-In4 3.67 GHz patch (via design (70.5, 63.2); centroid design (70.3, 52.0), 31.7 mm2) and one round the In1-In3 11.06 GHz patch by CLK_Q2P's via (40.2, 64.6), sized to each mode's extent. Then check the cavity gate.
  - DRONECHIRP_TROM_HMAX now defaults to 6.3 on both lines.
  - Committed: cut_box.py, cut_refused.py, moves_9f.json.
  - To check before use: the frame stitch_rc3.py reads the boxes in.
- 04:02 (by date): **t106's plan point: 26 rows refused.**
  - Moving C825's escape west in revb_plan (laid before the lanes) moved LOOP1's lane via pair (56.8, 67.0) to (58.1, 67.0) and P2C_CLK's (58.0, 69.8) to (58.6, 69.1); P2C_CLK_N's fan-out grew to 14.8 mm.
  - The rows that then met them were refused: INJ1_N, U104-OUT1_P, +5V_HEAT, HEAT1_I, S_RX_SEL, S_TX_EN, FF_NTC_B_N and S_F9PB_SDA.
  - Also refused: G1_INJP's In3 row (48.58, 63.72)-(44.32, 63.68), by the +2V5_CML via (48.4, 63.3). That via is laid before the plan (it is on pb17 too); my row_conf run had skipped all rail copper.
  - t106 runs on to its rails for the +3V3 question only (PGID 258501). Confounded; to stop once t107 answers it.
- 04:02 (by date): **g10.1b v5** (rc3_slow_g101b.json 9c38a914c6fc; gen_g101b = gen_g101n + this file, revb_plan back to g101n's 6db7d65b3b8c).
  - G1_INJP rows (build/rc3/a23/g1injp_plan_v5.json, 39.1 mm, 20 rows):
    - an F stub from C825.2 west to a via (57.0, 65.3), as plan rows (stage None), so the lanes come out as on pb17;
    - the In3 trunk bent between the +2V5_CML via (48.4, 63.3) and the GND via (46.56, 64.16): (48.7, 63.8), (46.9, 63.7);
    - v4's In2 A-B row.
  - On pb17: 0 conflicts with non-rail copper or the +2V5_CML via; 7 only with the rails router's +3V3 In2 copper and the +2V5_CML via (43.8, 57.7). Those are laid after the plan and were not refused on t106. No pad within 0.25.
  - C825's own south escape stub (58.44, 66.8) stays, a dangling stub the finish's clean removes.
  - a23f_t107 (PGID 263490): trials Q501-G, U301-R_N and INJ0_N, then the rails.
- 04:06 (by date): t106's rails (confounded by its 26 refusals):
  - **+3V3 ok** with G1_INJP's In2 A-B row in place. The router failed +2V5_CML.
  - KiCad (kp_t106_rails.txt, refilled): +2V5_CML 1 link at KiCad (91.78, 32.97), the R496 region, as on every c17 seed; G1_INJP 3 (its refused row).
  - t106 ended by itself (STOP_AFTER_RAILS).
- 04:13 (by date): cavity boxes for 9f's finish, read from cav2's mode plots (c16 s1). stitch_rc3's "board mm" is the design frame (BI.ORIGIN (30, 15)); cavity frame - (25, 25).
  - In3-In4 3.67 GHz: a 6 x 27 mm sliver at cavity x 91-97, y 66-93, i.e. design x 66-72, y 41-68, ending at INJ1_P's via (70.5, 63.2). Box **65,40,73,69**.
  - In1-In3 11.06 GHz: a strip along CLK_Q2's In2 void, cavity x 64-84, y 86-93, i.e. design x 39-59, y 61-68. Box **38,60,60,68**.
  - Use DRONECHIRP_CAVITY_BOXES="65,40,73,69;38,60,60,68" for the campaign's best board (re-read its own cavity flags first: the G1_INJP In3 row changes In3 there).
- 04:24 (by date): **t107 (g10.1b v5): 0 refused; trials whole.** Q501-G 78.8 mm / 8 vias (zt on 9e: 54-90 mm); U301-R_N 14.0; INJ0_N 13.6.
  - **Rails whole: none in pieces** (+3V3 ok with G1_INJP's In2 A-B row; ISNS_GNSS whole: the 111 mm G1_INJP loop is gone).
  - check_pb: plan_ends 0 near-miss joints; clk_clear 0 FAIL; detour 0; plan_rows NEW-only 20 (G1_INJP's).
  - GNSS keep-out (launch_check --gnss-keepout): 6 violations on 6 fast nets (P2C_CLK, TX0, TX1: In2 over the jacks with no solid In1 on an unfilled board). Identical on pb17 and t103, so nothing new, and nothing from G1_INJP.
  - KiCad (kp_t107_rails.txt, refilled): only G1_INJP, 2 links. The In2 row's ends stopped 0.21 mm off R813's and C827's escape vias.
    - The vias have remove_unused_layers, and KiCad doesn't flash an In2 pad for a track end outside the drill, so the ends don't connect.
    - **Fix (v6, build/rc3/a23/g1injp_plan_v6.json, 22 rows):** In2 stubs to the exact via centres, R813's (42.58375, 63.8) and C827's (55.301875, 60.198125), and the In3 end moved onto R813's centre.
  - Plans:
    - g10.1b v6: rc3_slow_g101b.json c64969947fc5.
    - **g10.1c** = g10.1b v6 + t107's Q501-G, U301-R_N and INJ0_N, folded --plan: rc3_slow_g101c.json 4700bcb25041, 101 nets, 2949 items; gen_g101c = gen_g101n + it.
  - **pb21** plan test on g10.1c launched (PGID 267061, STOP_AFTER_RAILS). Next: check_pb, plan_gates, kicad_pieces; then the campaign a23f_c18 on gen_g101c.
- 04:44 (by date): **pb21 (g10.1c) rails stage: 0 refused at every stage; rails whole (none in pieces).**
  - KiCad (kp_pb21_rails.txt, refilled): 0 nets in pieces among the rails, G1_INJP, ISNS_GNSS, Q501-G, U301-R_N, INJ0_N and HEAT1_I.
  - G1_INJP 42.6 mm with 4 vias, including the escapes and C825's south stub (zt on 9e: 37.8 mm; c16 s1: 191 mm). Q501-G 78.8 mm, 8 vias.
  - check_pb: plan_ends 0; clk_clear 0 FAIL; detour 0; plan_rows NEW-only 98 (G1_INJP 22, Q501-G 42, U301-R_N 17, INJ0_N 17), OLD-only the pocket via. moved_rows: bankB Q501-G +20, U301-R_N +2, GND -1; legs0 INJ0_N +17.
  - GNSS keep-out: the same 6 fast-net items as pb17 and t103 (on the unfilled board); none for G1_INJP.
  - Launched: **campaign a23f_c18** on gen_g101c (PGID 272444; seeds 1-4, MAXLOAD 14) and **plan_gates pb21** (PGID 273215).
- 04:45 (by date): coordinator: g10.1c, pb21 and c18 accepted. Both lessons (escapes stay put; row ends on the via centres) are going into CLAUDE_PCB.
  - Frames: stitch_rc3's boxes are in board mm (the outline corner at 0, 0), which is my "design" figures' frame. cavity.py's centroids are board + (25, 25). My two boxes are right; on the finished board, subtract 25 from cavity.py's centroids.
  - Heater string 1: at 0.75 A a lone 0.60/0.30 (0.5 A at half its limit) and a lone 0.45/0.25 (0.42 A) both fail; twin 0.60/0.30 carry about 0.375 A each and pass. **So all 12 layer changes need twins.** If the finish plus hand twins leave any lone via, that triggers g10.1d (plan string 1's links with twins).
- 04:48 (by date): pb21 GNSS keep-out on plan_gates' filled board (build/rc3/planned/pb21): **no fast net breaks it** (rc 0). The 6 items on the rails boards were only the unfilled In1.
- 04:50 (by date): **plan_gates pb21 (g10.1c): exit 1, the same 6 planned-gate FAILs as pb17** (dc, pdn, cavity, checks, jlc, drc).
  - Passing: heater_tj PASS; thermal PASS (P2f 2.83 ps, Ls 0.0164 dB); drain_pour 134.5 PASS; drain_guard 0 PASS; kelvin PASS; dc_pin PASS.
  - **dc +3V3_PLL 3.059 %** (100.6 mV; pb17 2.375 %). The rails router put more of its 0.2 mm feed on In2: In2 41.9 mm, F 38.5, B 30.5 (pb17: In2 8.4, F 49.8, B 55.3).
    - The rails are seed-independent, so every c18 seed has this +3V3_PLL.
    - pll_test pllt_pb21 (PGID 277594) runs finish.sh's pll step alone on the planned board, then dc.py.
  - +2V5_CML 0.116 %, +3V3_RF 0.788 %, +3V3 1.772 %, +5V 2.117 %.
  - fast_return 52 of 119 (pb17 49 of 115). Worst: INJ0_N 4.05 mm at board (19.2, 60.3), the folded trial route's via.
  - DRC 1242 items (830 / 197 / 215), copper_short 1 (FL2301-CELL, as before). jlc: in5_split 7 on 4 nets, spacing_3w 283, acid 26, stitch 35.
  - Cavity, 4 flags (board mm = cavity - 25; plots in build/pi/plots_rc3_pb21/). The first and last are the finish's cavity boxes once the best board's own flags are read:
    - In3-In4 3.674 GHz at (70.4, 52.2), INJ1_P 0.6: the known one, box 65,40,73,69;
    - In3-In4 7.632 GHz at (42.9, 88.7), SQ_N 0.32: on pb17 too;
    - In3-In4 11.292 GHz at (28.0, 62.4), 24.6 mm2, INJ0_N's via (19.2, 60.3) 0.34: new with INJ0_N's planned route; the mode spans x 12-37, y 42-67, strongest x 25-31, y 60-67;
    - In4-B 7.422 GHz at (56.7, 68.5), 5.2 mm2, INJ1_N's via (55.5, 68.8) 0.88: the old pocket's place; c16 s1's full board had none there. Box 54,65,59,71.
- 05:02 (by date): **pll_test pllt_pb21** (finish.sh's pll step alone, FINISH_LINE=9f, on pb21's planned board): +3V3_PLL 3.059 % -> **2.354 %** (77.4 mV). 53.8 mm stays at 0.20. pb17's board went 2.369 -> 1.282 %. KiCad unconnected 197 -> 197.
  - **Cause: the folded Q501-G route.** t107's trial routed it at the plan point (before the rails) along pb17's +3V3_PLL feed corridor:
    - In2 (49.7, 92.1)-(55.6, 86.2);
    - B (59.6, 81.7)-(72.5, 79.4);
    - In3 x 78.7, y 62-72;
    - F (78.3, 59.8)-(72.2, 53.7)-(64.4, 53.7).
  - The rails router then sent +3V3_PLL west (x 31-40) instead, with more of it on In2 (41.9 mm at 0.2).
  - **Fix under test: Q501-G after the rails.**
    - g10.1e = g10.1c less Q501-G (rc3_slow_g101e.json a443008afd21, 100 nets, 2907 items; gen_g101e = gen_g101n + it).
    - a23f_t108 (PGID 282441): an after-the-rails trial of Q501-G (DRONECHIRP_TRIAL + TRIAL_AFTER_RAILS=1, negotiate, dump).
    - If its +3V3_PLL is pb17's east-edge feed and Q501-G is whole: fold --rails into g10.1f, then plan test pb22, then pll_test, then campaign c19.
  - c18 (on g10.1c) runs on meanwhile: its seeds still tell the signal router's count with G1_INJP planned. To stop it if g10.1f passes and the load needs it.
- 05:24 (by date): **t108 (g10.1e, Q501-G tried after the rails):** rails whole, and +3V3_PLL is **pb17's east-edge feed, item for item** (so about 1.28 % after the pll step).
  - But Q501-G can't be routed after the rails: 2 pieces, 0 laid, three negotiated rounds, undone.
  - Its exit from Q501.1 (B (59.4, 61.5), a via (60.0, 60.9), F east to (61.8, 59.9)) is where +3V3's rail runs (In2 y 61, F (60.7, 61)-(61.1, 58.8)), and its only known way south is the PLL's east corridor.
  - So **Q501-G and the +3V3_PLL feed compete for one corridor**: g10.1c gives Q501-G whole and PLL 2.35 %; g10.1e gives PLL about 1.28 % and Q501-G unroutable.
  - Testing both at the plan point, +3V3_PLL first (its prec widths and OUTER_PWR cost, as heat_and_rails), then Q501-G, then STOP_AFTER_RAILS:
    - a23f_t109 (PGID 286130), no negotiation;
    - a23f_t110 (PGID 286688), negotiated.
  - The pass: both whole, rails whole, and the PLL feed east-edge-like (pll_test about 1.3 %). Then fold both --plan into g10.1f.
- 05:52 (by date): coordinator (bb70e4f): the finish fixes its own cavity flags. A new cav step (tools/rc3/cavity_fix.sh, between split and clean) runs cavity.py, boxes each flagged mode in board mm, stitches it and measures again, up to 2 rounds. **No DRONECHIRP_CAVITY_BOXES needed.**
  - A flag it can't clear doesn't stop the finish.
  - Pre-ruled to pass: a mode driven only by a 125 MHz via (SQ, REF_OUT2, OSCinM), with a ground via within 1 mm and a patch of 5 mm2 or less. Any other leftover flag goes to the coordinator.
  - clean_drc now cuts a dangling track back to a same-net via or pad instead of deleting it, and undoes a round that breaks a net.
- 05:52 (by date): **t109** (+3V3_PLL then Q501-G at the plan point, no negotiation): both whole.
  - PLL is a 0.8 trunk (F 80.8, In2 64.0, B 27.4 mm at 0.8); Q501-G is the same 78.8 mm east loop.
  - Rails: **+2V5_CML in pieces**, the R496 link (60.09, 22.5)-(61.78, 17.97). +3V3_RF dropped from In3 0.8 to B 0.4 at y 22.1 by R496 and walled +2V5_CML's B path, as on pb18 and pb19. So a plan-point PLL trunk always costs +2V5_CML.
  - Next: pin the rails router's own PLL feed instead. pll_rows_t108_pin.json holds t108's +3V3_PLL items (= pb17's) less the pre-plan items (t109's PLL items not in its trial dump: 61): 78 rows, 67 lines and 11 vias, mostly 0.2 mm.
    - It is clear of every g10.1e plan row (t108 laid it after them).
    - +5V and +3V3_RF had their own paths when it was laid after them, so they should come out the same.
    - Then Q501-G trialled at the plan point, around it.
- 05:53 (by date): g10.1e already has a +3V3_PLL entry, a local-stage 8-row link from R494 to U410.11 (agent 16). One rc3_slow key carries one stage, so the feed can't be pinned at the plan point beside it.
  - My first a23f_t111 (PGID 295389) was launched by mistake on g101n's plan after the build step failed: stopped within a minute and deleted.
  - **Trial-only plan** (build/rc3/a23/rc3_slow_g101g_trial.json dc9b9a45920c, gen_g101g): +3V3_PLL's entry moved to the plan point with its 8 rows, and t108's feed pinned after them.
  - **a23f_t111** (PGID 296126): Q501-G trialled (negotiated) round the pinned feed; STOP_AFTER_RAILS.
  - If Q501-G is whole, its rows fold --plan into **g10.1h** = g10.1e + Q501-G, with nothing pinned. The plan test pb22 then shows whether the rails router finds pb17's feed again.
  - t110 (negotiated PLL + Q501-G) is still running; its result is for the record only.
- 05:54 (by date): coordinator (05:53), the closure plan for 9f, as zt:
  1. When c18 ends: pick the best seed by KiCad nets / links and check G1_INJP and the trial nets are whole. Prune the others (keep hardware/*.kicad_pcb, .kicad_pro, run.log, run.sh, INPUTS.txt).
  2. Closure steps on it:
     - kicad_pieces --json, then link_walls.py BOARD pieces.json 1.2 gen/rc3_slow.json;
     - rip at most 15 nets (the pieces first, then the walls with the most ends);
     - tools/rc3/rework.sh with GEN=gen_g101c, DRONECHIRP_TROM_HMAX=6.3, DRONECHIRP_NEGOTIATE=1, HALO=1, ANALOG_OUTER=1, two seeds a step (about 2 h a step).
  3. At 3 nets in pieces or fewer: rehearse the finish with FINISH_LINE=9f and FIX_PLAN = pb21's rails board. Report the gate table against RC2.1 (build/rc3/a22/gate_pair.py) and P2f.
  - c18 so far (KiCad nets / links): s2 15/17, s3 15/16, s4 14/15; s1 running. G1_INJP, Q501-G, U301-R_N and INJ0_N are whole on all three. +2V5_CML 1 (R496).
  - t110 (negotiated): the same as t109, +2V5_CML in pieces.
  - Sent the coordinator the PLL regression and the t111 / g10.1h test.
- 05:54 (by date): coordinator: **don't hold**. Run closure on c18's best and the g10.1h test side by side.
  - If g10.1h passes (pb22 rails whole and 0 refused, pll_test ≤ 1.28 %): start c19 on it, and move closure to c19's best once that is at or under c18's closure state.
  - The zt line's +3V3_PLL after the finish is 0.778 % (dry5) and 0.820 % (dry6b), and the 1 % bar stands, so a 9f feed must come under 1 % after the finish.
  - If neither g10.1c nor g10.1h can: bring the PLL feed's geometry (rows, widths, mV/mm by layer) before any re-plan. The choice is then a planned In2 PLL pour strip or a trunk re-route.
  - a23f_pgids.txt is the right file.
- 05:58 (by date): **c18 (g10.1c) done**, KiCad nets / links: s1 16/17, s2 15/17, s3 15/16, **s4 14/15 (best)**.
  - G1_INJP, Q501-G, U301-R_N and INJ0_N are whole on every seed. c17 (g10.1) had 16-21 nets.
  - s4 in pieces: GND 2 (J802.2 pad and a B zone island), +2V5_CML (R496), Net-(C506-Pad2), PLL_SYNC, SPI_SCK, FF_EN_B, Net-(C515-Pad1), FC_TX_OUT, REF_OUT2N, Net-(D402-K), TP_FF_A, FF_NTC_A_N, FF_NTC_B_P, FF_NTC_A_P.
  - link_walls (build/rc3/a23/walls_a23f_c18_s4.txt): the router walls with the most ends are PLL_CE 4, DET_CLK 4 and Net-(U201-R) 2.
  - **Closure step 1** on s4 (rework.sh, PT 9f, GEN gen_g101c, TROM_HMAX 6.3, negotiation, halo, analog outer):
    - rip the 13 nets in pieces (less GND) plus PLL_CE and DET_CLK: 15 nets;
    - seeds a23f_z1s181 (PGID 297788) and a23f_z1s182 (PGID 298363);
    - none of the 15 is planned in g10.1c or in main's plan, so no REWORK_ROWS.
    - Note: rework.sh computes REWORK_ROWS from MAIN gen/rc3_slow.json, not the GEN copy. For a 9f step that rips planned nets, pass DRONECHIRP_REWORK_ROWS from gen_g101c's plan by hand.
  - Pruned c18 s1-s3. s4 stays whole while it is the closure source.
- 06:10 (by date): **t111 (trial-only plan, PLL feed pinned): Q501-G whole**: 97.9 mm, 8 vias (F 33.6, B 15.8, In3 48.4), box x 48.7-79.2, y 53.7-103.4.
  - The trial plan's moved PLL local rows cost 5 refusals at the top: SNS_CML's In3/F rows by a GND via, and +3V3_PLL B (62.1-64.1, 12.3). Trial only; not in g10.1h.
  - **g10.1h** = g10.1e + t111's Q501-G (--plan): rc3_slow_g101h.json 916e55eaf50b, 101 nets, 2958 items. The PLL entry is the local 8-row one, as g10.1c.
  - **pb22** plan test on g10.1h (PGID 301493, STOP_AFTER_RAILS).
- PLL geometry (for the coordinator), copper mV on the worst path at 190 mA:
  - pllt_pb21 (g10.1c, after the pll step), 77.4 mV, 2.354 %:
    - In2 0.2 mm, 32.6 mm: 40.8 mV (1.25 mV/mm);
    - F 0.2, 19.7 mm: 10.9 (0.56/mm);
    - B 0.2, 14.9 mm: 8.3 (0.55/mm);
    - R494 shunt 9.5;
    - vias 3.7.
  - zt dry6b, 27.0 mV, 0.82 %, a 0.8 trunk:
    - In2 0.8, 34.8 mm: 10.7 (0.31/mm);
    - F 0.8, 35.9 mm: 4.4 (0.12/mm);
    - In3 0.8, 8.1 mm: 2.6;
    - B 0.8, 12.5 mm: 1.7;
    - shunt 9.5;
    - vias 1.9.
  - So 9f needs about 0.8 mm (or an In2 strip) over the 75-100 mm run. pb17's 0.2 east feed is about 1.28 % after the pll step (pll_test pllt_pb17 running, PGID 298558, for its per-layer figures).
- 06:14 (by date): t111's rails (trial plan, PLL feed pinned + Q501-G): rails in pieces none (+5V, +3V3_RF, +3V3 ok).
- 06:30 (by date): **pb22 (g10.1h): 0 refused at every stage; rails whole.**
  - +3V3_PLL feed at 0.2: F 67.6, B 37.9, In2 8.4 mm (pb17: F 49.8, B 55.3, In2 8.4). Outer-layer like pb17's, not the same items.
  - Chain pb22_chain.sh (PGID 306014): plan_gates pb22, then check_pb, then pll_test pllt_pb22.
- 06:39 (by date): **pll_test pllt_pb17** (pb17's east 0.2 feed = g10.1e's; finish's pll step): 2.375 -> **1.347 %** (44.3 mV; the coordinator's own run gave 1.282 %). 35.7 mm stays at 0.2.
  - Worst path: B 0.2, 36.5 mm: 20.4 mV (0.56/mm); F 0.2, 10.1 mm: 5.7; vias 4.35; R494 9.5 (lumped).
  - The B 0.2 stretches are on the east edge: (78.3, 56.5)-(67.6, 45.8) 15.1 mm, x 78.3 y 56.5-67.3 10.8 mm, (71.2-75.7, 73.8) 4.5, (59.8-63.2, 78-82) about 8.
  - Widening those 36.5 mm to 0.5 would save about 12 mV, to about 0.98 %: marginal.
- 06:41 (by date): **plan_gates pb22 (g10.1h): exit 1.** Every structural gate passes as on pb21 (thermal P2f 2.85, drain_pour 134.5, drain_guard 0, kelvin, heater_tj; plan_ends 0, clk_clear 0, detour 0).
  - **dc: +3V3_PLL 2.356 %; +3V3_RF 1.331 % FAIL** (43.9 mV to the LMK1D1204; pb21 0.683 %). Q501-G's 97.9 mm route cut the RF feed's short branch, and the worst path is now In2 0.8 109.6 mm plus F 0.8 72.7 mm.
  - Cavity: 6 flags, including 2 new In1-In2 ones (7.63 / 7.75 GHz, 74 / 28 mm2, INJ0_N's via).
  - **g10.1h is no better than g10.1c.** No c19.
- Sent the coordinator the PLL geometry table (A g10.1c, B pb17's east feed, C g10.1h, D the 0.8 trunk, zt for reference). My recommendation: an In2 PLL pour strip on g10.1c's own In2 run (x 35.4-36.9, y 37-65), plus F widening at y 25.7-29.4. **Waiting on the coordinator's choice.**
- 06:41 (by date): **Coordinator's ruling on 9f's +3V3_PLL: g10.1d** = g10.1c + the PLL feed's In2 segment as a planned row 0.8 mm wide (0.6 at the narrowest), + its F stretch at y 25.7-29.4 planned at 0.5 mm. No pour or zone.
  - Arithmetic: everything but In2 is 16.4 mV with F at 0.5. In2 at 0.8 is 0.31 mV/mm, giving 10.2 mV (about 0.81 %); at 0.6, 0.42/mm and 13.6 mV (0.91 %).
  - Order:
    1. Room check on pb21's rails board, x 34-38, y 37-66, In2 and the In3 under it. The row may move off x 35.5-37. It keeps 1.5 mm from every In2 50-ohm line (in2_guard) and doesn't run over an In3 fast track for more than a crossing. If the TX0/RX0 lanes leave no 0.8 corridor: report and stop, don't squeeze.
    2. Plan test pb23: 0 refused, rails whole; pll_test ≤ **0.95 %**; +3V3_RF PASS; no new cavity flags; clk_clear 0; detour 0; P2f about 2.85.
    3. If it passes: c19 on g10.1d, and closure moves to it once it is at or under c18-z's state. z1 continues. A closed g10.1c board could take the row by a rework that rips +3V3_PLL with GEN=gen_g101d.
  - Rejected: C (g10.1h; prune pb22 after its pll_test) and D. B is the fallback if the room check fails, with its B stretch at 0.5.
  - lane0's EM box (18, 26, 38, 60) joins the S6 EM rerun list.
- 06:42 (by date): coordinator: the room check settles it; the In2 row is withdrawn. **Go with D plus +2V5_CML's R496 rows pinned at the plan point.**
  - Pass list (on the trial's rails board): 0 refused; rails whole in KiCad after a refill, +2V5_CML included; G1_INJP, Q501-G, U301-R_N and INJ0_N whole; pll_test ≤ 0.95 %; +3V3_RF PASS, its new route measured; clk_clear 0; detour 0; no new cavity flags; P2f about 2.85.
  - If it passes: fold into g10.1d, then pb23, then c19. If it fails: report; fallback B (pb17's east feed with its B stretch at 0.5; Q501-G then needs a route of its own).
  - **a23f_t112** (PGID 313384), trial plan rc3_slow_g101d_trial.json 5e1bcb2d2390 (gen_g101dt):
    - g10.1e + +2V5_CML's 5 rails-router B 0.4 rows by R496 from t108 = pb17: (62.5, 18.8)-(62.5, 19.0)-(62.0, 19.5)-(62.0, 20.7)-(64.1, 22.8)-(64.7, 22.8), stage None;
    - TRIAL_PLAN +3V3_PLL then Q501-G, no negotiation (as t109); STOP_AFTER_RAILS.
  - Fold note for later: +3V3_PLL has a local-stage entry (8 rows), and fold --append puts the trunk rows at the local stage. pb23 must show whether that is safe; otherwise a key alias is needed in lay_slow.
- 07:03 (by date): **t112 (option D + +2V5_CML's R496 rows pinned): 0 refused; +3V3_PLL and Q501-G whole.** Their rows are item for item t109's: PLL 0.8 trunk F 80.8 / In2 64.0 / B 27.4 mm, 6 vias; Q501-G 78.8 mm, 8 vias.
  - **Rails whole** (router none in pieces). **KiCad after a refill: 0 nets in pieces** among +2V5_CML, +3V3, +3V3_RF, +3V3_PLL, +5V, the ISNS_*, G1_INJP, Q501-G, U301-R_N, INJ0_N and HEAT1_I.
  - check_pb: clk_clear 0 FAIL; detour 0; plan_rows NEW-only 5 (the R496 rows), OLD-only 42 (g10.1c's Q501-G, now trialled).
  - **plan_ends 1**: ISNS_PLL F 0.8 end (53.90, 10.00) to its via (53.30, 10.00), gap -0.025 (overlapping, but by less than half the width). The rails router's ISNS_PLL moved with the trunk; the finish's ends step joins such ends.
  - t112_chain (PGID 315324): plan_gates a23f_t112, then pll_test pllt_t112.
- 07:08 (by date): **plan_gates a23f_t112: exit 1**, the same 6 planned-gate FAILs as pb21.
  - **dc: +3V3_PLL 1.143 % planned** (pb21 3.059, pb17 2.375); **+3V3_RF 0.736 % PASS** (pb21 0.683; worst load ADL5904 U203); +2V5_CML 0.117; +3V3 1.715; +5V 2.145.
  - Thermal P2f 2.84 ps, Ls 0.0164 PASS; heater_tj PASS; drain_pour 134.5; drain_guard 0; kelvin PASS; fast_return 52 of 119 (as pb21).
  - Cavity: 5 flags against pb21's 4. **New: In1-In3 3.872 GHz** at board (21.8, 61.4), 20.1 mm2, INJ0_N's via (19.2, 60.3) 0.58. The rails router moved +2V5_CML's In2 0.8 there: (29.3, 58.5)-(22.1, 58.5)-(20.3, 60.3) and a via (20.3, 60.3).
  - The other four are pb21's: In3-In4 3.63 (INJ1_P), 7.64 (SQ_N), 11.20 (INJ0_N), In4-B 7.42 (INJ1_N). The finish's cav step is to box them all.
  - pll_test pllt_t112 running.
- 07:14 (by date): **g10.1d** = the trial plan (g10.1e + +2V5_CML's 5 R496 rows, stage None) + t112's Q501-G (--plan) + t112's +3V3_PLL trunk (--append).
  - The trunk's 75 rows are appended to +3V3_PLL's local-stage entry (now 83 rows), so they are laid at the local stage, before the local nets and fan-outs. One key carries one stage.
  - File: rc3_slow_g101d.json ed757fca844d, 102 nets, 3029 items; gen_g101d = gen_g101n + it.
  - **pb23** plan test launched (PGID 318624), in parallel with pllt_t112: pb23 is what tests whether the trunk at the local stage holds.
- 07:18 (by date): **pll_test pllt_t112: +3V3_PLL 1.143 -> 0.677 % PASS** (22.3 mV; bar 0.95 %). After widening: 33.9 mm at 1.6, 38.5 at 1.0, 89.5 at 0.8, nothing under 0.5. +3V3_RF 0.736 PASS; +2V5_CML 0.117. KiCad unconnected 198 -> 198.
  - **t112 meets the pass list except:** one new cavity flag (In1-In3 3.87 GHz by INJ0_N's via, from +2V5_CML's re-routed In2 0.8, for the finish's cav step) and plan_ends 1 (ISNS_PLL, for the finish's ends step).
- 07:18 (by date): **coordinator: t112 accepted; g10.1d is the 9f plan.**
  - lay_slow key alias pre-approved, only if pb23 needs it, under two conditions: only in the 9f gen copy (gen_g101d); additive ("NET#stage" -> NET, every existing key unchanged), shown by a diff plus a rebuild of pb21's plan from the copy with the same rows.
  - The 3.872 GHz In1-In3 flag is left to cav. If it survives cav, it goes to the coordinator with the via's ground-return distance and the patch size; it isn't covered by the 125 MHz pre-ruling.
  - plan_ends 1 is fine (the ends step joins it).
  - **When pb23 passes: c19, 4 seeds, MAXLOAD as before.** Then move closure to c19's best once it is at or under z1's state. Report z1's result when it ends.
- 07:28 (by date): **owner ruling (DECISIONS, Prompt 86), via the coordinator:** no deadline. zt and 9f both continue in parallel, as long as each makes forward progress on a 3-day time scale: closure (KiCad nets in pieces) or the release gates measurably better than 3 days before, on the line's best board.
  - 9f isn't racing zt, but it must not churn. After g10.1d, change the plan only when a gate or a measurement shows the change is needed (as t112 did). Otherwise the effort goes into closure on c19 and the finish.
  - Keep reporting each step's numbers.
- 07:51 (by date): **pb23 (g10.1d plan test): 0 refused at every stage** (early 148, local 120 with the trunk, plan 2761; 3029 in all); router rails none in pieces; **KiCad after a refill 0 nets in pieces**.
  - check_pb against t112's rails: clk_clear 0 FAIL, detour 0; plan_rows OLD-only 0, NEW-only 117 (the trial's nets, now planned).
  - plan_ends 1: ISNS_PLL F 0.8 end (56.40, 10.80) to its via (56.10, 10.60), gap -0.264 (the ends step's).
  - Copper against t112's rails board, 24 items:
    - 2 +3V3_PLL rail vias beside passives gone ((55.1, 10.8), (67.1, 15.6)), because the trunk is laid before them now ("179 rail vias" against 181);
    - ISNS_PLL's In2 link moved to y 10.6;
    - +3V3_RF's via moved (53.3, 9.0) -> (53.2, 9.5).
  - **The trunk holds at the local stage: no lay_slow key alias needed.**
  - pb23_chain (PGID 329402): plan_gates, then pll_test.
- 07:56 (by date): **plan_gates pb23: exit 1, the same 6 planned FAILs.** dc +3V3_PLL 1.139 % planned (t112 1.143); +3V3_RF 0.736; +2V5_CML 0.117; +3V3 1.715; +5V 2.145. Thermal P2f 2.84, Ls 0.0164 PASS; heater_tj, kelvin, drain_pour 134.5, drain_guard 0 PASS; fast_return 52/119.
  - **Cavity: t112's 5 flags exactly** (In1-In3 3.872 by INJ0_N; In3-In4 3.633, 7.636, 11.202; In4-B 7.422). None new.
  - DRC clearance 2, both Net-(FL2301-CELL)/GND at (19.0, 97.7), the known pre-existing item reported twice.
  - pll_test pllt_pb23 running.
- 08:06 (by date): **pll_test pllt_pb23: +3V3_PLL 1.139 -> 0.652 % PASS** (21.5 mV); +3V3_RF 0.736; +2V5_CML 0.117; KiCad unconnected 198 -> 198. **pb23 passes every condition.**
  - **campaign a23f_c19 started** (PGID 334190): GEN gen_g101d (plan ed757fca844d), placement 9f, frozen 9m, seeds 1-4, MAXLOAD 14.
- 08:11 (by date): c19 seed PGIDs s1 334729, s2 335941, s3 336679, s4 337635. Background waits are on z1 (297788 / 298363) and c19.
  - **9f progress baseline** (for the owner's 3-day rule), as of 2026-12-11 08:1x:
    - best routed board: a23f_c18_s4 (g10.1c), KiCad 14 nets / 15 links in pieces; z1 running on it;
    - plan g10.1d: pb23's planned gates (PLL 0.652 % after the pll step, RF 0.736 %, P2f 2.84 ps, cavity 5 flags);
    - no finished 9f board yet, so no finished-board gate table.
  - **For the finish on c19's line:** FIX_PLAN=build/rc3/runs/pb23/rails.kicad_pcb (g10.1d), not pb21's.
- 08:39 (by date): **closure z1 on c18 s4 ended: 14/15 -> z1s181 12 nets / 16 links, z1s182 12 / 15 (best).**
  - z1s182's nets in pieces: GND 2, +2V5_CML (via (63.7, 55.9) board, walled by planned Q501-G, PPS_3V3, S_RX_SEL), Net-(C506-Pad2), SNS_SCL 2, TX_EN_3V3 2, PLL_SYSREFREQ, Net-(U201-R_N), FC_TX_OUT, Net-(D402-K), FF_NTC_A_N, FF_NTC_B_P, FF_NTC_A_P.
  - Still in pieces from c18 s4: +2V5_CML, C506-Pad2, FC_TX_OUT, D402-K and the three FF_NTC nets. SNS_SCL, TX_EN_3V3, PLL_SYSREFREQ and U201-R_N are new: z1's repair ripped them as walls and they came back as router copper.
  - **z2** (a23f_z2s183 PGID 343933, a23f_z2s184 PGID 344534) on z1s182: rip the 11 less GND + walls DET_CLK 3, Net-(U201-R) 2, HEAT4_SET 2, SWDIO 2; REWORK_ROWS (g10.1c's) U201-R_N, SNS_SCL, PLL_SYSREFREQ, TX_EN_3V3. Run's rc3_slow md5 4700bcb25041 = g10.1c.
  - Closure moves to c19's best once that is at or under 12 nets.
- 08:40 (by date): coordinator: rework.sh is fixed (committed). With GEN=DIR it builds DRONECHIRP_REWORK_ROWS from DIR/rc3_slow.json, and its launch line names the file read. An explicit DRONECHIRP_REWORK_ROWS still wins. zt was unaffected. Later 9f steps can drop the explicit value.
- 08:41 (by date): coordinator: rework.sh now tries a relative GEN= as given, then from the repo root. With neither, it exits 2 with a message; it never falls back to gen/ silently. Explicit DRONECHIRP_REWORK_ROWS is still fine.
- 09:29 (by date): **c19 (g10.1d) ended. KiCad nets / links: s1 12/13, s2 12/14, s3 12/15, s4 11/12 (best).** Raw seeds already match or beat z1's 12/15.
  - s4 in pieces: GND 2, +2V5_CML, Net-(D403-A), SPI_SCK, FF_EN_B, Net-(C515-Pad1), FC_TX_OUT, REF_OUT2N, Net-(D402-K), TP_FF_A, FF_NTC_B_P.
  - Whole on s4: +3V3_PLL, +3V3_RF, +3V3, +5V, G1_INJP, Q501-G, U301-R_N, INJ0_N, HEAT1_I, ISNS_PLL.
  - Walls: U406-NR/SS 2, C509-Pad2 2, U501C-- 2; the rest 1 each.
  - **Closure moved to c19 s4:** stopped z2 (343933, 344534).
  - **d1**: a23f_d1s191 (PGID 356474) and a23f_d1s192 (PGID 357080), GEN gen_g101d. Rip the 10 less GND + those 3 walls (13 nets); REWORK_ROWS +2V5_CML.
  - Pruned c19 s1-s3, z2, z1s181.
- 09:36 (by date): coordinator 09:36: c19 and d1 accepted. +2V5_CML is the only one of d1's 13 nets with g10.1d rows, so REWORK_ROWS misses nothing. 9f's 14/15 -> 11/12 counts as forward progress.
  - When d1 ends: report each seed's KiCad nets / links and whether +2V5_CML is whole; keep the best, prune the rest.
  - At ≤ 3 nets: the finish rehearsal with FINISH_LINE=9f and FIX_PLAN = g10.1d's plan-test rails board = **build/rc3/runs/pb23/rails.kicad_pcb**. Name it in the start message.
  - zt5 (4 seeds on zt4s2, 5/5) is in its repair phase; no change here.
10:29 d1s191's rework import: ripped 13 named (no 'no net' lines; Net-(U406-NR{slash}SS) matched), 12 in pieces after the rip
- 12:08 (by date): coordinator heads-up: build/rc3/frozen_hw_rc3_10 (netlist rev 10, pod agent 24's on-board GNSS splitter) is git-tracked. launch.sh now skips missing tracked files (1f64365).
  - **9f stays on 9m**: rework.sh's default (RC3_NL unset = 9m) is right; don't set RC3_NL. Rev 10 comes later as a change to whichever line's board closes (the GNSS strip near J701/J801).
  - zt: zt5 ended 5/5 on all four seeds; zt6 is three focused runs on zt5s3 (REF_FILTA, D402-K, DET_CLK) with planned walls soft.
- 12:13 (by date): **d1 ended: a23f_d1s191 7 nets / 10 links (best), a23f_d1s192 10 / 11. +2V5_CML in pieces on both.**
  - d1s191 in pieces: GND 2, +2V5_CML, S_RX_SEL 3, SNS_SDA, REF_OUT2N, Net-(C501-Pad1), FF_NTC_B_P. S_RX_SEL and SNS_SDA are planned nets that the repair ripped as walls.
  - Key nets whole (PLL, RF, +3V3, +5V, G1_INJP, Q501-G, U301-R_N, INJ0_N, HEAT1_I, ISNS_PLL). Pruned d1s192.
  - **+2V5_CML's break is systematic: the same place on every 9f seed** (c18 s1-s4, c19 s1-s4, z1, d1).
    - rc3_supply's cml_feed puts 0.62 A into the In2 piece through two trunk vias at (64.95, 22.8) and (65.65, 22.8).
    - South of them the piece is a 2.5 mm strip at x 64.5-67 whose only link at y 25-27.4 is a 0.75 mm column at x 64.4-65.1, between VIO's via (63.9, 25.9) and P2C_CLK's (65.6, 25.6).
    - A signal via closes it: F9PA_SDA_C's at (64.9, 26.9) on c19 and d1. The 8 mm2 north piece is then cut off.
    - join_pieces (F/B, 8 mm reach) finds no join, so the finish can't fix it.
  - **Plan g10.1m** = g10.1d + +2V5_CML In2 0.5 mm rows (64.95, 22.8)-(64.69, 26.56)-(64.76, 26.86)-(64.96, 27.06)-(66.19, 28.26). Found by an A* search on pb23's rails board (0.22 clearance, +0.1 from fast nets), ending inside the strip's main part.
    - Files: build/rc3/rc3_slow_g101m.json 7210704b8582 (102 nets, 3033 items); gen_g101m.
    - **pb24** plan test (PGID 406768).
    - **d2** on d1s191 under g10.1m: a23f_d2s193 (PGID 407763), a23f_d2s194 (PGID 408642). Rip the 6 less GND + F9PA_SDA_C + DET_CLK + 6 one-end walls (14); REWORK_ROWS +2V5_CML, S_RX_SEL, SNS_SDA, Net-(C501-Pad1).
- 12:14 (by date): **coordinator: g10.1m accepted**; starting d2 ahead of pb24 is fine on the stop-if-pb24-fails terms. Conditions:
  1. pb24 holds pb23's plan gates: check_pb, plan_gates, kicad_pieces rails whole, +3V3_PLL ≤ 1 %, no new cavity flag. The row keeps the fast-net 0.1 extra from P2C_CLK's vias. in5_split and the lane checks unchanged.
  2. **DC measured** on pb24 and on d2's best as routed: +2V5_CML's drop and the 0.5 In2 row's current, with the pour as filled AND with the column blocked (the row alone carries the feed through the neck). Report current, current density against the track rule, and the rail's drop against its limit. If the blocked case fails, widen the row where the grid allows before d2's result is used.
  3. Every later 9f step carries GEN=gen_g101m and the plan md5 7210704b8582 in INPUTS.
  - Note: rev 10 (the GNSS splitter) comes after closure: board edges at J701/J801, about y 33-55, with U508/U505 moving down.
- 12:16 (by date): g10.1m row clearances, measured edge to edge on pb23's geometry: GND via (65.4, 26.5) 0.229 mm, VIO via (63.9, 25.9) 0.359, **P2C_CLK_P via (65.6, 25.6) 0.367 (≥ 0.20 + 0.10 fast extra)**, GND via (64.4, 22.1) 0.415. The netclass is 'Default' for P2C_CLK, so the search's fast extra didn't key on it, but the gap holds anyway.
  - Wrote build/rc3/a23/dc_cml_row.py: dc.py's run_rail for +2V5_CML (DRONECHIRP_REV=rc3, --landing) plus each row segment's current against IPC-2152 10 C; --block cuts the In2 pour by a band y 24.6-25.2, x 63-68.5. On pb23 it gives 2.93 mV = 0.117 %, matching dc.py.
  - (Correction: my 12:5x message to the coordinator was sent at about 12:15.)
- 12:39 (by date): **pb24 (g10.1m plan test):** 0 refused (148 + 120 + 2765 = 3033); rails whole; KiCad 0 nets in pieces. The rails board is pb23's plus exactly the row's 4 In2 segments. check_pb as pb23 (clk_clear 0, detour 0, plan_ends 1 ISNS_PLL).
  - **plan_gates as pb23 line for line:** dc +2V5_CML 0.117, PLL 1.139 planned, RF 0.735, +3V3 1.719, +5V 2.163. Cavity: pb23's 5 flags, none new. All 27 checks rows identical, in5_split 7 crossings on 4 nets as pb23, lane rows identical. JLC identical but for the track count. DRC as pb23.
  - **DC row measurement (dc_cml_row.py, rc3, --landing, 70 C copper):**
    - pour as filled: row segments 0.182 / 0.148 / 0.089 / 0.198 A (max 26 A/mm2, dT 0.5 C); +2V5_CML 2.93 mV = 0.117 %;
    - **column blocked** (In2 pour cut by a band y 24.6-25.2, 1.37 mm2): seg 0 carries the whole **0.615 A**, 80.9 A/mm2, IPC-2152 10 C limit for In2 0.5 mm 0.92 A, **dT 4.4 C**; rail **3.13 mV = 0.125 %** of 1 %. **PASS; no widening needed.**
  - pllt_pb24 running in pb24_chain (PGID 413149).
- 12:49 (by date): **pllt_pb24: +3V3_PLL 1.139 -> 0.701 % PASS**; RF 0.735; +2V5_CML 0.117. Reported pb24 (conditions 1 and 2 on pb24) to the coordinator.
  - d2: the import met 19 nets (REWORK_ROWS relaid S_RX_SEL and SNS_SDA, which d1 had re-routed off plan), 27 in pieces; 7 in pieces after negotiation on both seeds. **Watch: HEAT1_I "heat FAILED" repeatedly after the ground-return step.**
- 12:49 (by date): coordinator: pb24 and the row DC accepted; conditions met; PLL 0.701 % fine.
  - **HEAT1_I:** a d2 seed with it in pieces isn't the next SRC unless the other is worse overall. Next step: rip HEAT1_I first with its walls; if its rows are planned, name it in REWORK_ROWS (string 1, 0.75 A); check its vias against the heater solve (power_vias_dc) when it closes. Report d2 when it ends.
- 13:16 (by date): **d2 ended: both seeds KiCad 7 nets / 9 links**, the same nets (GND 3, REFBUF_SEL, Net-(U201-R_N), REF_OUT2N, Net-(D402-K), FF_NTC_A_N, FF_NTC_B_P). DRC the same (15 errors: 12 dangling tracks, 1 zones_intersect, 1 courtyard, 1 silk). Kept d2s193 (a tie); pruned d2s194.
  - Whole on both: **+2V5_CML (the neck row works)**, S_RX_SEL, SNS_SDA, HEAT1_I, PLL, RF, +3V3, +5V, G1_INJP, Q501-G, U301-R_N, INJ0_N, ISNS_PLL.
  - **HEAT1_I:** the router's "UNROUTED HEAT1_I walled in" lines were undone attempts; SRC's copper stayed and KiCad has it whole.
    - Its 0.75 A part, Q501.3 (54.2, 62.2) -> R505.1 (61.6, 65.5), is B only: heater solve 8.16 mV, B 0.4 at 0.75 A, dT 3.7 C of 10.
    - Its 12 vias are all on the sense tap to R506 / U407.19 (0 A) and are cleared by power_vias_dc.
  - **DC row on d2s193 as routed:** filled, row max 0.230 A, +2V5_CML 3.30 mV = 0.132 %. Blocked, seg 0 0.615 A, 81 A/mm2, dT 4.4 C, 3.48 mV = 0.139 %. **PASS.**
  - Other dc as routed: PLL 1.094 % (before the finish's pll step), RF 0.429, +3V3 1.472, +5V 1.847.
  - **power_vias_dc:** 42 of 247 items left.
    - Heater string 1's link vias: 11 lone 0.45/0.25 at 0.75 A (R510-Pad2 6, R509 3, R508 2). This is the known item, judged on the finished board after fix_vias; if lone vias are left, the string-1 twin plan.
    - HEAT4_I 6 and HEAT2_I 1 at 0.5 A; the rest are rails.
    - String 1's links R510-Pad2 (In2 0.4) and R507-Pad2 (In3 0.4) at 0.75 A run dT 8.5 C of 10.
  - **d3** on d2s193, all GEN gen_g101m, plan md5 7210704b8582 in INPUTS:
    - a23f_d3s195 (PGID 429325) and a23f_d3s196 (PGID 430206): rip the 6 + router walls (15), REWORK_ROWS REFBUF_SEL, Net-(U201-R_N);
    - **a23f_d3s197** (PGID 431087), a focused run as zt6: FF_NTC_B_P and D402-K (in pieces on every 9f board) with their planned walls soft. Rip FF_NTC_B_P, FF_NTC_B_N, PPS_3V3, Net-(D402-K), FC_RX, R_GA; ROWS_SOFT FF_NTC_B_N, PPS_3V3, FC_RX, R_GA.
- 13:17 (by date): coordinator: **s197 stays.** FF_NTC_B_N, PPS_3V3, FC_RX and R_GA's g10.1m rows came from router trials (a18_n5, a17_r10), not electrical planning, so ROWS_SOFT is right; keeping U301-R/R_N hard is right.
  - "The string-1 twin plan" is fine as the name.
  - **String 1's In2/In3 links at dT 8.5 of 10 go in the finish report.** If fix_vias or grow can't widen them, they join the twin plan's scope.
  - Report d3 when it ends.
- 14:14 (by date): coordinator's zt6 lesson (CLAUDE_PCB.md section 11): relaid hard rows of a ripped trial-placed net (S_RX_SEL) removed fast pairs (INJ0_N, CLK_Q0P) that never re-coupled. **Rule: a trial-placed ripped net goes in ROWS_SOFT whenever its rows would meet a fast net; electrical rows (U201-R_N) stay hard.** zt7 has S_RX_SEL and REF_FILTA soft.
  - **Checked 9f's imports: no fast net was removed** by a relaid row in d1, d2 or d3.
    - d3s195/196: +3V3_RF (meets ?), PLL_SYSREFREQ and SPI_SCK (meet REFBUF_SEL's rows).
    - d3s197: C509-Pad2 meets PPS_3V3.
    - d2: 19 slow nets and rails. But S_RX_SEL's relaid rows removed Net-(U201-R_N) and Net-(D402-K), both in pieces after d2, so the same mechanism cost d2 two slow nets.
  - From d4 on: S_RX_SEL (and other trial-placed nets) soft when ripped.
- 14:14 (by date): coordinator agreed: from d4, trial rows go soft when ripped and electrical rows stay hard.
  - **Watch on d3s195/196** (their imports removed +3V3_RF items): when they end, check +3V3_RF is whole by KiCad and run its dc figure against pb24's 0.735 % (0.429 % on d2s193 as routed). A rail that comes back thinner or in pieces disqualifies the seed even if its count is lower.
- 14:14: moved my untracked dc plots (pi_dc_pod_pllt_*, pi_dc_pod_a23f_*) from docs/images/sim to build/rc3/a23/plots; pll_test.sh and seed_dc.sh now pass --plots build/rc3/a23/plots (dc.py's default is docs/images/sim)
- 14:24 (by date): **d3 ended (KiCad nets / links):** s195 **4 / 6** (GND 3, REF_OUT2N, FF_NTC_B_P, DET_CLK); s196 6 / 8 (+ D402-K, FF_NTC_A_N); s197 (focused, walls soft) 5 / 7 (GND 3, R_GA, REFBUF_SEL, D402-K, FF_NTC_B_P).
  - The focused run didn't close FF_NTC_B_P or D402-K and broke R_GA and REFBUF_SEL. Pruned.
  - Whole on all three: +2V5_CML, PLL, +3V3, +5V, HEAT1_I, G1_INJP, Q501-G, U301-R_N, INJ0_N, ISNS_PLL, S_RX_SEL, SNS_SDA (s197: REFBUF_SEL in pieces).
  - **+3V3_RF (the watch item): whole on all.** dc as routed: s195 **0.645 %**; s196 and s197 0.421 % (d2s193 0.429, pb24 0.735).
    - On s195 the re-route took a longer In2 0.4 run: 26.5 mm against 10.1, 7.7 mV against 2.0. Same width.
    - So s195's RF regressed against its SRC, but is under pb24's planned figure.
  - +2V5_CML row as routed: 0.129-0.130 % filled, 0.136-0.138 % blocked. The router widened the row's first segment to 0.8-1.0 mm. Max 0.31 A blocked on 4 edges: a parallel path now shares it. PASS.
  - Other rails: PLL 1.09 % as routed (before the finish's pll step), +3V3 1.46-1.47 %, +5V 1.85 %.
  - **d4** (hedged):
    - a23f_d4s198 (PGID 458878) and a23f_d4s199 (PGID 459753) on d3s195: rip its 3 + **+3V3_RF to re-route it** (REWORK_ROWS +3V3_RF: its 3 In3 0.8 rows) + 10 router walls;
    - a23f_d4s200 (PGID 460649) on d3s196: rip its 5 + 10 walls (no planned nets).
  - Each must show +3V3_RF ≤ d2s193's 0.429 % (about) to qualify.
- 14:25 (by date): **coordinator clarified the rail rule.** Disqualifying: a rail in pieces, narrower than its plan, or over its planned figure or the limit. **s195 is valid** (+3V3_RF same width, 0.645 % < pb24's 0.735 % and 1 %).
  - Re-routing the rail in d4s198/199 to win the drop back is a good use of the step.
  - Next SRC: prefer the lower count; use +3V3_RF's drop for ties or near-ties.
  - For +3V3_RF's hard rows in d4s198/199: check the import's "meets" list for fast nets; if one is met, soften the rows.
- 14:38: d4 imports checked: d4s198/199 relaid +3V3_RF met PLL_SYSREFREQ (In3, (40.4, 75.0)) and REF_FILTA (F, (38.2, 96.2)), both slow; **no fast net met**, so the rows stay hard. d4s200: 0 nets met.
- 16:15 (by date): **d4 ended, all worse than d3s195's 4 / 6:** d4s198 8 / 10, d4s199 7 / 10 (+3V3_RF re-routed back to 0.465 % on both), d4s200 (from s196) 6 / 8.
  - Re-routing +3V3_RF won the drop back (0.645 -> 0.465 %) but cost closure: TX_EN_3V3, REFBUF_SEL, REF_FILTA, U201-R_N, PLL_CE, PLL_CSB and DET_CLK_CRMS broke. REF_FILTA had been displaced by the rail's relaid copper.
  - **d3s195 stays the best board.** Pruned d4 and d3s196.
  - **Finish rehearsal a23f_f1_d3s195** (PGID 482162) started on d3s195 (4 / 6: GND 3 links for the islands step, plus REF_OUT2N, FF_NTC_B_P, DET_CLK). FINISH_LINE=9f, FIX_PLAN=build/rc3/runs/pb24/rails.kicad_pcb (g10.1m's plan test).
    - Started at 4 rather than ≤ 3 nets because GND's pieces are the islands step's.
    - Its gate table, cavity, string-1 vias and in5_split data are worth having while closure runs.
  - **Closure on d3s195, all g10.1m, plan md5 in INPUTS:**
    - a23f_d5s201 (PGID 484118): the 3 + 10 router walls, no +3V3_RF;
    - focused runs, trial rows soft:
      - a23f_e1s202 (PGID 485045) FF_NTC_B_P + FF_NTC_B_N, PPS_3V3 (soft), U417-AIN3, SPI_SCK;
      - a23f_e2s203 (PGID 485958) REF_OUT2N + REF_SQIN_N, C122-Pad1, SPI_MOSI (soft);
      - a23f_e3s204 (PGID 486871) DET_CLK + DET_CLK_CRMS, ADC_AIN3, ADC_AIN4, DET_REF, C3301-Pad2, C3303-Pad2, DET_CLK_DECL (soft).
  - FF_NTC_B_P's geometry: TH301.1 (67.96, 62.8, B) must reach U417.9 / R463.2 / C447.1 at (50.4-51.5, 78.9-80.3), about 24 mm. On B it is boxed by 4 planned GND vias to the west (66.4-67.6, 61.8-63.8) and FF_NTC_B_N's B row at y 63.5 to the south; F / In2 / In3 above it are U301-R/R_N, the rails and PPS_3V3.
- 16:15 (by date): **coordinator agreed:** d3s195 stays the base; the rail-for-closure trade wasn't worth it (0.645 % passes).
  - **Finish at 4: keep it running.** Report its gate table against RC2.1 and P2f, leading with what's new against pb24: cavity flags, string-1 vias, in5_split, and whether islands joins J802's GND pads.
  - **FF_NTC_B_P planned escape pre-cleared if e1 fails** (g10.2 or similar), on conditions:
    1. the stub and via stay clear of U301's fast lines by the fast-net extra;
    2. the GND pour round TH301 stays one piece, and the fast nets' return-path and cavity checks show no new flag;
    3. the 4 planned GND vias stay, or move by no more than one pitch with their count kept;
    4. plan test pb25 holds pb24's gates.
    - **Send the plan diff before the pb run.**
  - zt: zt7 4/4 at 15:31 (S_RX_SEL, REF_FILTA, U201-R_N, DET_CLK); zt8 runs to about 18:30.

## 16:30 2026-12-11 -- FF_NTC_B_P: the coordinator's pad swap / 90-180 turn, weighed (build/rc3/a23/astar4.py)
4-layer grid A* (0.05 mm, via 2 mm, In2 supply pours blocked, GND fill 1.5x) on pb24's planned copper (pod_rc3_pb24.json),
TH301.P to P's stub at U417, box x 40-80 y 55-86:
- swap == TH301 turned 180 in place (0402 symmetric).  base, swap, rot90 (P north), rot90 (P south): NO PATH in all four, at
  0.20 and at 0.17 clearance (0.17 = grid-rounding allowance).  All four reach the same pocket: it opens only north (B to
  y 64.8, F 62.3, In3 63.1, In2 64.5) and the board's north half; nothing crosses the band south of TH301 (y ~63-67).
- with N's copper removed (SKIP): P routes, 27.3 mm, 2 vias (B 5.3 down N's own corridor, In3 16.7, In2 5.3 at U417).
  => N's planned rows (a18_n5 / t4 / t101) hold the one corridor out of TH301's pocket; it's one track wide (a 0.35 mm
  envelope gets only to y 72.5).  The block isn't at the pad: neither the swap nor a turn gives P a B or In3 path.
- P in pieces on every 9f board since d1 (d1s191-d3s197, z1s181/182): systematic, like +2V5_CML's neck was.
Recommendation sent: no swap/turn; P needs planned rows that share N's corridor (P+N as a pair: N's 43 rows re-laid) =
bigger than the pre-cleared escape -> coordinator's ruling.  e1s202 (N, PPS_3V3 soft) tests exactly that; if it closes P
and N, fold both from it (g10.2), diff to the coordinator before pb25; else a P+N trial (both first, as a18_n5 did for N).
Finish f1 at 16:25: islands joined J802.2 by a via (79.33, 75.87); C280.2's GND piece found no spot.  pll step running.

## 16:3x 2026-12-11 -- coordinator ruling: g10.2 approved (FF_NTC_B_P + FF_NTC_B_N as a pair through N's corridor, N re-laid)
No swap, no turn.  Conditions: both nets whole; N soft in any step that rips it (its rows are a router trial's); the pair
keeps sense-class clearance to fast nets (U301's lines, the +2V5_CML vias) and those vias don't move; pb25 holds pb24's
gates + the 4 U301-end conditions; diff to the coordinator before pb25.  Source: e1s202 if it closes both, else a P+N trial
with both routed first.
C280.2's GND piece must be joined before release: via-in-pad allowed (filled+capped, JLC option priced).  If islands finds
no spot beside the pad, a GND via in C280 pad 2; if the rehearsal can't, say so in the finish report.

## 16:31 2026-12-11 -- C280.2 (coordinator: inside Q504's drain pour; one planned spot on both lines, agreed with agent 24)
Via in C280.2 impossible on 9f: R202.1 (Net-(U201-R), F) above it, +5V In2 within 0.2 (why gnd_islands found no spot).
Proposal (build/rc3/a23/rider_c280.json): B 0.25 row C280.2 (12.14,59.64) -> C281.2 (11.99,58.64), onto the planned GND
via (12.17,58.26) shared by R202.2/C281.2 (GND_ISLAND_VIAS).  No new hole in Q504's pour (0 of D3's 120 mm2).  Tightest
0.21 to Q504-D's fill (d3s195, f1 islands), pads 0.53/0.56; pb24 0.53.  Sent to agent 24 (abcd41a4736b996cb) for
revision 10; folds into g10.2 as a rider once agreed.
16:30 agent 24 AGREED (both questions yes; r10 keeps C280/C281/R202/the via; POURS_R10 keeps 0.2 by construction).  Form:
the g10.2 gen copy's rc3_supply.GND_ISLAND_TRACKS gets ("C280", "2", None, [(12.14, 59.64), (11.99, 58.64)], 0.25) (r10's
rc3_split lays it only if no C280 entry).  Option for the diff: drop decap_plan's dangling B stub (12.14,59.64)-(12.2,60.4).
Coordinator approved the row as a g10.2 rider.  PDN note: pdn.py's gnd_mount_l takes the nearest ground via by distance,
not connectivity, so it already modelled C280 joined at that via (1.38 mm, 0.176 nH with a 1 mm fill width) on every board;
its +2V5_CML curve won't move with the row.  Part model: 100 pF alone SRF 997 MHz; +0.18 nH 769; the 0.25 row as laid
(ms_lc 0.381 nH/mm x 1.03 mm ~ 0.4 nH) 619 MHz; +1.0 nH 444 MHz.  |Z| at 125 MHz 12.4/12.2/11.7 ohm (the 100 pF's own).
16:32 coordinator: drop decap_plan's dangling C280 GND stub on both lines; pdn.py's nearest-via gap recorded as a lesson
(no change to shared pdn.py; the KiCad-pieces gate catches it); C280 record: ~620 MHz as laid, |Z| at 125 MHz unchanged.
Prepared build/rc3/a23/gen_g102 = gen_g101m + (rc3_supply.GND_ISLAND_TRACKS C280 entry) + (decap_plan PH_SITES C280 other
via kind "none" and an `if kb != "none":` guard on the ground stub).  Both parse; no other PH_SITES user.  Its rc3_slow.json
is still g10.1m's until e1 (g10.2's P+N rows); the plan md5 changes then.

## 17:22 2026-12-11 -- finish rehearsal f1 ended: build/rc3/a23/finish_f1_report.md (26 gates, 13 FAIL, 1 ERROR)
New vs pb24: the stitch step's P2C_CLK_N return via (61.04,22.63) cuts +2V5_CML's F fill by R496.2 (proven); kelvin FAIL
from routing (U301.12's planned feed via (69.1,64.8) lost when d1/d2 ripped +2V5_CML; the router feeds U301.12 through the
Kelvin via (68.1,64.3) by an In2 stub; zt dry6b same); ISNS_5V via in the fiducial keepout (18.26,4.06); TP_FF_A detour.
Cavity 0 flags; string-1 lone vias 2 (d2 11); R510/R507 links dT 8.5 C unchanged; in5_split PASS; J802.2 joined.
PLL 0.552 %, RF 0.628 %.  P2f 2.95 ps.

## 17:4x 2026-12-11 -- coordinator rulings on f1, and the work
(a) tools/rc3/stitch_rc3.py.new (nets-in-pieces guard, put-back in halves): tested on f1's 6_cml board -> 52 vias (53 -
the P2C_CLK_N one at (61.04,22.63)); 12 In2 +2V5_CML-pour vias put back; pieces 4 -> 4; against 7_stitch: that one via
the only difference, tracks identical.  5.5 min (plain 1.5).  Waiting for the coordinator's mv (dry7 runs stitch).
(b) g10.2 U301.12 feed: the coordinator (zt): the real feed is the B path, not (69.1,64.8).  pb24 the same: B (68.52,64.91)
-(67.3,65.24)-(66.2,65.24) 0.3, (66.2,65.3)-(65.9,65.0)-(65.6,64.7) 0.25, via (65.6,64.7) into In2's pour.  d3s195 lost
the last two segments and the via (and (69.1,64.8) + its F rows, which dangle on pb24 too: no fill, only the F track).
Hard rows planned: the B path + via (65.6,64.7) + F (68.02,64.26)-(68.02,64.6)-(68.52,64.91) + via (68.52,64.91); not
(69.1,64.8) (dangling; its spot has +3V3_RF's via now).  Coordinator's kelvin finish step (kelvin_fix.py) installed 391b3fd.
Item 3: the cause is the grow step, not the router: 9_grow grew ISNS_5V's planned via (18.3,4.1) 0.45 -> 0.60/0.30 and
nudged it to (18.265,4.065) into the fiducial keep-out.  Smallest fix: "items_not_allowed" in grow_vias.DRC_KINDS (one
token; fix_vias has it): tools/rc3/grow_vias.py.new, test on 8_fence running.
Items 4/5: TP_FF_A and FF_NTC_A_N go in the next closure step's rip list.
tp_ground: J802.2's leg (49.85,62.80) 1.52 mm from the planned GND via (49.6,61.3) (agent 21's D404.1 join); no free spot
within 1.45 mm on pb24 or f1.  g10.2: the via to (49.62,61.40), 1.42 mm, free on both boards.
PDN re-measure on f1 with the stitch via out (build/pi/pod_a23f_f1w.json): running.
17:4x coordinator: (a) stitch guard installed by mv; finish.sh stops (exit 2) on stitch's exit 1.  (b) accepted: g10.2's
hard +2V5_CML rows = B path to (65.6,64.7) + that via + U301.12's F stubs + C306's via (68.52,64.91); no (69.1,64.8);
+3V3_RF keeps its spot.  Item 3: send the grow test, then the coordinator mv's grow_vias.py.new.  J802.2: (49.6,61.3) ->
(49.62,61.40) in g10.2 approved.  Items 4/5 noted (TP_FF_A, FF_NTC_A_N in the next rip list).
17:4x g10.2 +2V5_CML detail: U301.12's F stubs, via (68.52,64.91) and the B v->a->c path (to (66.2,65.244)) are
tx_flipflop's gen copper (decap_plan), laid in every build and intact on d3s195.  The lost part, (66.2,65.3)-(65.9,65.0)-
(65.6,64.7) 0.25 + via (65.6,64.7), is not in gen or rc3_slow: pb24's rails-router copper.  So g10.2 adds those 2 segments
+ the via to rc3_slow's +2V5_CML entry (hard).  Open: the routed board's In2 stub at the Kelvin via survives a rework that
doesn't rip +2V5_CML; either rip +2V5_CML in g10.2's closure step (its rows hard) or rely on kelvin_fix.  Decide with e1.
17:4x coordinator on the open point: do NOT rip +2V5_CML for the Kelvin stub (d4's cost).  g10.2 carries the 2 B segments
+ via (65.6,64.7) as hard rows; on current boards the finish's kelvin step (FIX_PLAN = pb25's rails board) removes the stub
and restores the link.  g10.2 acceptance: "kelvin PASS after the finish's kelvin step" (not on the routed board).
18:4x PDN/dc re-measured on f1 with the stitch via out (build/pi/pod_a23f_f1w.json): +2V5_CML 0.100 % PASS (solved);
PDN 12 of 50 over target (f1 22, pb24 16, RC2.1 12 of 46).  Shared with RC2.1: L288, R715/716/815/816, R201/301/710/810;
f1w passes L291/L388/L391 (RC2.1 fails them).  New vs RC2.1: U407 pMCU -1.5 dB at 1 kHz, U501 TLV9064 -4.6 dB at 100 MHz,
U712 -0.1 dB: all three fail on pb24 too (plan level).  Not a routing regression.
18:45 grow_vias.py.new tested on f1's 8_fence: 76 nudged-grown (f1 77), 32 left (31); else identical (110 in place, 95
second vias, 91 no room, unconnected 5 -> 5).  Diff against 9_grow: only ISNS_5V's via, back at (18.3,4.1) 0.45/0.25,
with its 6 track ends.  DRC: no items_not_allowed.  Sent for the coordinator's mv.

## 18:45 2026-12-11 -- closure step 5 (d5/e2/e3) read; the coordinator's order
d5s201 4/6 (GND 3, REFBUF_SEL, REF_OUT2N, FF_NTC_B_P); e2s203 4/6 (GND 3, Net-(U102-VregIN), FF_NTC_B_P, DET_CLK);
e3s204 5/7 (pruned).  No fast nets met in the imports.  None beats d3s195 (FF_NTC_B_P open in all): d3s195 stays the base
until g10.2.  grow_vias fix installed a166c55.  ORDER: (1) when e1s202 ends build g10.2 (P+N from e1 if both close, else a
P+N trial) + U301.12 B rows/via + C280.2-C281.2 row (PH_SITES C280 "none") + D404.1 via (49.62,61.40); (2) plan diff to
the coordinator before pb25 (pb24's gates; kelvin PASS after the finish's kelvin step); (3) next 9f finish rehearsal on
current finish.sh with FIX_PLAN = pb25's rails board once pb25 passes.  seed_dc on d5/e2 running (RF record), then prune.
18:5x seed_dc: d5s201 +3V3_RF 0.474 %, PLL 1.086 % as routed, +2V5_CML row PASS; e2s203 RF 0.475 %, PLL 1.087 %.  (d3s195 RF
0.645 %.)  By the rail rule's tie-break d5/e2 edge d3s195; the coordinator keeps d3s195 as the base until g10.2 (e1 on it
decides g10.2).  d5 closed DET_CLK, e2 closed REF_OUT2N: note for the next rip list.  Both pruned.
18:5x g10.2 tools ready: build/rc3/a23/dump_net_rows.py (board -> rows), make_g102.py (g101m + pair + +2V5_CML feed + GND
via; dry run 103 nets / 3038 items), check_pair.py (pair vs fast nets and TH301's +2V5_CML vias, gap < 0.55 mm listed; on
d3s195: N 0.50 mm from the Kelvin via (68.1,64.3) on B, nothing fast).  Waiting for e1s202 (485045).
19:03 e1s202 ended KiCad 4/7 (GND 3, Net-(U102-CPout) 2, FF_NTC_B_P, DET_CLK): P not closed (first pass: search budget from
TH301.1, walled from U417's end; two wide repairs undone; whole in negotiation round 8 while N overlapped).  Pruned.  So
g10.2's pair comes from a P+N trial: the router's rework trial (DRONECHIRP_TRIAL_REWORK=1: SRC less the ripped nets,
the named nets routed in order as the router would, TRIAL_NEGOTIATE if any stays in pieces, trial_rework.kicad_pcb,
stop).  a23f_pn1 (555199): rip P,N (N soft), P first.  a23f_pn2 (556077): + PPS_3V3 soft, third.  Both on d3s195 under
g10.1m (GEN gen_g101m, 7210704b8582).  Coordinator told.
19:06 check_pair.py takes EXTRA.json (build/rc3/a23/g102_extra.json: g10.2's added rows, laid in memory first): on
d3s195, N's B copper is 0.21 mm from the new feed via (65.6,64.7) and 0.50 from the Kelvin via (68.1,64.3).  d3s195 has
no feed copper, so pn1/pn2's pair may take the feed's spot.  So two more trials with the feed laid hard: gen_g102i
(gen_g102's C280 code + plan 9c4fabe6e51e = g10.1m + feed rows/via + D404.1 GND via move), DRONECHIRP_REWORK_ROWS=+2V5_CML.
a23f_pn3 (558165): P,N.  a23f_pn4 (559055): P,N,PPS_3V3.  (gen_g102/rc3_slow.json is a stale 01:26 file: make_g102 output
overwrites it; an accidental nested gen_g101m/ copy removed from gen_g102.)
19:12 coordinator: clean_drc.py changed (d83475d): merges same-net vias with holes too close (keeps the bigger drill,
then diameter, then more track ends; deletes the other only if every track end on it lies in the kept pad), drops exact
duplicate tracks within 1 mm; a round that grows unconnected or clearance is undone in memory (the old LoadBoard reload
broke).  The next 9f finish gets it (launch.sh copies tools/).  pn3/pn4 (feed laid) confirmed as the trials g10.2 comes
from: whichever closes both nets and passes check_pair.  zt: dry7_zt8a 3/3, lanes 0.9 ps, kelvin FAIL; dry8_zt8a (560978)
runs the current finish from 19:12.
19:20 pn1/pn2 (no feed laid) ended: both close P and N in the trial (pn1: P 30 items B/In2/In3, N 31; pn2 also
PPS_3V3).  check_pair with g10.2's rows: pn1's P runs on the feed's B row and via (gap 0), N 0.27 mm from INJ1_P (B,
(70.5,61.8)), P 0.35 from LOOP1_N (B, (63.47,72.92)); pn2: N 0.20 from the feed via on F/B, P 0.35 from LOOP1_N, N 0.49
from P2C_CLK_P on In3.  So the router does not keep the sense gap by itself (only sense_lines does, by _guard_keep).
Trial-only gen copy build/rc3/a23/gen_pnt (gen_g102i + routes.py: trial() wraps the old body in _trial_fastgap,
DRONECHIRP_TRIAL_FASTGAP=RT,RV: grid keep within RT mm of fast copper and TH301's +2V5_CML vias for track centres, novia
within RV for via centres; 0.75/0.85 = 0.55 + half width + grid slack).  a23f_pn5 (564629) P then N, a23f_pn6 (565553)
N then P, both with the feed laid.  pn1/pn2 pruned (trial boards kept).
19:39 pn3/pn4 (feed laid, no gap): pairs whole; check_pair fails (N 0.27/0.20 from INJ1_P's B (70.5,61.8), P 0.27
from the feed via, P 0.35 from LOOP1_N).  pn5/pn6 (gap 0.55 to fast copper AND TH301's +2V5_CML vias): whichever goes
first is whole and passes check_pair (0 under 0.55), the other is walled in at TH301 (negotiation 1 -> 1, undone).
Why (build/rc3/a23/th301_pn1_pn5_pn6.png): TH301 sits on B under U301, in a room walled by planned rows: U301-R's B
rows (64.5,62.1)-(64.5,63.4) and (67.8,60.1)-(66.3,61.6)-(65.0,61.6)-(64.8,61.8), (69.8,63.1)-(69.8,63.4) with pin vias
(64.60,61.90) (64.59,63.55) (68.02,60.12) (69.90,62.90) (69.94,63.55); INJ1_P's B row round the north to its via
(70.5,63.2); +2V5_CML south (R395, C305/C306/C398, vias (68.1,64.3) (68.52,64.91), the feed via (65.6,64.7)); no via
spot under U301's F pads.  Exits: (1) SW between U301-R's (64.59,63.55) and the feed via: 1.08 mm edge to edge, one
track at 0.2 + 0.55; two at 0.2 each; (2) NE via spot (pn1/pn3's N via (69.4,61.5)): between INJ1_P's B diagonal and
U301-R's In3 diagonal (68.1,61.3)-(69.7,62.9), 1.34 mm apart; a via needs 0.85 + 0.5: none with 0.55 to INJ1_P.
So with every planned row kept, both nets out of TH301 with 0.55 from the +2V5_CML vias is impossible.  a23f_pn7
(571808) P,N and a23f_pn8 (572713) N,P: FASTGAP_CML=0 (0.55 to fast copper only, TH301's +2V5_CML vias at the rules').
19:40 **coordinator ruling on TH301: option (a)** (DECISIONS): the pair to TH301's +2V5_CML vias (R395/C305/C306/C398's,
the feed via (65.6,64.7), the Kelvin via) at the rules' 0.20 mm (decoupled DC rail; NTC is DC behind the ADC filter);
0.55 stays for every fast net.  Accept pn7 or pn8 when: both NTC nets whole; check_pair >= 0.55 to every fast net and
>= 0.20 to everything else (DRC clean); the pair off R395's Kelvin tap copper; kelvin PASS after the finish's kelvin
step (pb25's rehearsal).  (b) and (c) not taken.  Both pass: the shorter, tighter pair (smaller sense loop).  Then
g10.2 and the plan diff to the coordinator before pb25; no need to wait for the coordinator after pn7/pn8.
19:41 check_pair.py rewritten for the ruling: fast >= 0.55; TH301's +2V5_CML vias >= 0.20 (as ruled); everything
else >= 0.15 = the board's rule (kicad_pro netclass Default clearance 0.15, min_clearance 0.127; the router lays at 0.16:
a 0.20 floor everywhere would fail every router-made row, pn5's P had 12 items at 0.163-0.197).  The coordinator's
message called 0.20 "the board's rule clearance": flag in the diff message.  Also lists the Kelvin tap's nearest gap,
lengths, and the pair's spread.  pn3: 2 fast under (INJ1_P 0.266, LOOP1_N 0.348); pn5 (P only): 0 under.
19:42 coordinator corrected (DECISIONS): the rule is the netclass's 0.15 mm, DRC clean, to everything but fast nets,
TH301's +2V5_CML vias included (no separate 0.20); 0.55 to every fast net; keep the R395 tap, length and spread reports.
check_pair.py updated (GAP_CML = the rule).
19:56 pn7/pn8 (0.55 to fast only): still one net out (pn7 P SW, N walled; pn8 N SW, P walled); both pass
check_pair for what they laid.  build/rc3/a23/th301_pn7_pn8.png.  The SW exit takes one track: both tracks must squeeze
between U301's EP via (66.83,63.24) and R395.1 (0.82 mm edge to edge, 0.78 needed at 0.16 spacing, oblique), and N's
east way out is shut by R395.2 against U301-R's via (69.94,63.55) (0.43 mm edge to edge < 0.47).  N's NE via spot:
build/rc3/a23/via_spots.py finds a band 0.55 from INJ1_P's B row and >= 0.15 from U301-R's In3 row, e.g. (68.92,61.45)
(margin 0.021 mm both ways; escape B (68.98,62.8)-(68.92,61.45) 0.73 from INJ1_P).  gen_pnt2 = gen_pnt + plan
b843d618d1c2 (g10.2i with N's rows = that escape).  a23f_pn9 (581942) P,N and a23f_pn10 (582830) N,P with N's escape
laid hard (REWORK_ROWS +2V5_CML,FF_NTC_B_N), FASTGAP fast only.
19:57 coordinator: N's NE escape accepted (0.571 to INJ1_P passes; In3 DRC clean).  Go with pn9/pn10.  The g10.2 diff
must add: the area of the loop between P and N from TH301 to where they rejoin, and the nearest heater-current copper
to it (HEAT*_I, +5V_HEAT, the drain pours).  A few mm2 away from heater paths: fine; large and beside a switched heater
path: say so.  zt: ztt trials found REF_FILTA's/DET_CLK's pin pockets sealed; zt10a/b (581023/581020) rip the walls on zt8a.
19:59 build/rc3/a23/loop_area.py BOARD [JSON]: each net's shortest copper path TH301 -> C447 (and -> U417), the
plan-view loop P + N reversed (shoelace), where they rejoin (N within 1.0 mm from there on), and the heater copper
nearest (HEAT*_I, +5V_HEAT, +3V3_HEAT, Net-(Q50x-D); inside the loop in plan = 0).  On pn3 (no gap): 84.3 mm2 to C447,
never together until C447 (median spread 2.78 mm), +5V_HEAT's via and HEAT1_I's In3 copper inside it in plan.  So the
trial's pair is two independent routes: gen_pnt3 (gen_pnt2 + DRONECHIRP_TRIAL_HUG=NET: the other trial net routed with
route_power's hug_of=NET, hug_free).  a23f_pn11 (584543) P then N beside P; a23f_pn12 (585431) N then P beside N.
20:11 pn9 (P, then N from its NE escape): both whole; check_pair 0 under; P 35.2 mm 5 vias, N 41.2 mm 5 vias;
loop to C447 83.2 mm2, together only at C447 (spread median 2.76 mm); +5V_HEAT via and HEAT1_I In3 inside the loop in plan.
pn10 (N, then P; negotiation 1 -> 0 kept): both whole; check_pair 0 under; P 37.1 mm 4 vias, N 43.9 mm 7 vias; loop 70.8
mm2; HEAT1_I In3 inside, +5V_HEAT In3 touching.  Waiting for pn11/pn12 (the hug).
20:11 coordinator: loop size not a blocker (linear pass devices, PWM set points RC-filtered: heater current near DC;
NTC low-bandwidth behind C447).  Pick: pn11/pn12 if one closes both and passes check_pair (smaller loop); else pn10.
No more trials for the loop alone.  Build g10.2, send the diff (with loop area and nearest heater copper) before pb25.
20:15 pn11 = pn9, pn12 = pn10 (dumped rows identical: the hug changed nothing).  Per the coordinator: pn10 (= pn12),
70.8 mm2.  **g10.2 built**: build/rc3/rc3_slow_g102.json 43daa8f01455 (103 nets, 3057 items) = g10.1m + the pair from
a23f_pn10 (P 27 rows: F 5.0, In2 5.5, B 14.0, In3 12.6 mm, 4 vias; N 37 rows (was 43): F 8.0, In2 11.3, B 15.8, In3 8.8
mm, 7 vias incl. the NE escape via (68.92,61.45)) + U301.12's feed (3 rows) + D404.1's GND via to (49.62,61.40); copied to
gen_g102/rc3_slow.json; gen_g102's code = gen_g101m + the C280 rider.  Diff: build/rc3/a23/g102_plan_diff.txt; picture
build/rc3/a23/g102_pair_pn10.png.  check_pair on pn10 (+ g102_extra): 0 under; Kelvin tap: P 0.328 mm from R395.1, N over
0.6.  Loop to C447 70.8 mm2 (U417 66.1), together only at C447; heater copper: HEAT1_I In3 inside the loop in plan,
+5V_HEAT In3 at its edge, Q501-D's pour 6.0 mm, +3V3_HEAT 29 mm.  Diff sent to the coordinator; pb25 waits for the word.
20:15 pb25 ready, not launched: build/rc3/a23/pb25_launch.sh (launch.sh pb25, HW frozen_hw_rc3_9m ba533e02e0de, placement 9f a1975d20ef68, GEN gen_g102, SEED 1, STOP_AFTER_RAILS) and pb25_chain.sh (plan_gates, pll_test).  Waiting for the coordinator's word on the g10.2 diff.
20:16 **coordinator approved g10.2** (checked the plan diff and gen diff himself; pair passes check_pair, 0.328 from
R395.1, loop 70.8 mm2 accepted).  **pb25** launched 20:15:50 (PGID 592172; plan 43daa8f01455).  Order: pb25 must hold pb24's
gates + the 4 U301-end conditions + check_pair on its rails board; then the 9f finish rehearsal on d3s195 with the current
finish.sh, FINISH_LINE=9f, FIX_PLAN = pb25's rails board (kelvin PASS after the kelvin step); then the next 9f closure
step on d3s195 under gen_g102, P and N soft when ripped.
20:45 **pb25 FAILED the plan's own check: 21 refused at the plan point** (2768 laid; pb24 2765 / 0): N 18 (SNS_SCL's B/In2
rows at (61-63, 74-80), TX_EN_3V3 and S_RX_SEL by (71-73, 61-70), HEAT1_I's via, a +2V5_CML via at (73.1, 62.0)), P 3 (vias
(50.5,81.2) vs +3V3_RF's via, (63.2,71.1) vs +2V5_CML's via, its In3 row).  Rails whole; TH301's escapes laid clean.
Cause (mine): the pair came from a REWORK trial on d3s195, whose copper differs from the plan (the rework drops planned
items SRC took out: SNS_SCL, S_RX_SEL, TX_EN_3V3, some rail vias).  Lesson: rows for the plan come from a trial on the
plan (DRONECHIRP_TRIAL_PLAN), never from a rework trial.  a23f_pt1 (603068) N,P and a23f_pt2 (603939) P,N: full flow,
TRIAL_PLAN at the plan point, kept, to the rails; gen_pnt2 (b843d618d1c2), FASTGAP fast only, analog outer.  pb25_chain
(601803) runs plan_gates/pll_test on pb25 for the other changes.  Coordinator told.
20:45 coordinator: pt1/pt2 agreed; pb26 must lay 0 refused.  The first g10.2b closure step on d3s195 lays the pair's rows
hard: read the import's "rework: X meets Y" list first.  A fast net there (INJ*, LOOP*, U301-*, P2C_CLK, the lanes):
stop that run and run the step with FF_NTC_B_P/N in ROWS_SOFT (routed afresh), as zt6 -> zt7.  Only slow nets: let it
run.  Send the g10.2b diff and pb25_chain's plan_gates / pll_test numbers.
21:14 pt1 (N then P): N whole, P 2 pieces (negotiation undone), rails whole -> out.  pt2 (P then N): both whole, 0
refused at the plan point, check_pair 0 under (P 32.4 mm 4 vias, N 52.8 mm 5 vias; loop 63.4 mm2), but rails in
pieces: +3V3_RF (prec FAILED) -> out by the rail rule.  Cause (rows_vs_net.py on pb24's rails board): pt2's N takes
+3V3_RF's In2 corridor at (57-59, 73.9) and sits on its vias at (77.1, 64.1) and (63.0, 74.2): 78 meetings.
21:16 pt3 (P then N) / pt4 (N then P): pt1/pt2 again with pb24's rails copper (+5V, +3V3_RF, +2V5_CML, +3V3, ISNS_*,
SNS_CML; build/rc3/a23/pb24_rails_reserve.json) kept free for the trial (gen_pnt4 = gen_pnt2 + DRONECHIRP_TRIAL_RESERVE,
trial-only).  Pass: both whole, check_pair 0 under, rails whole.
21:06 pb25_chain: plan_gates pb25 vs pb24: pdn 17/50 (16; U410 IN-2 newly over, 46.5 ohm at 100 MHz), cavity 4 flagged
(5), dc +3V3_PLL over (as pb24), checks 10 FAIL (same), jlc 4 (same), drc 1 clearance item (2), 204 unconnected (198:
pb25 refused 21 rows).  pll_test PASS: +3V3_PLL 0.681 % (pb24 0.701), +3V3_RF 0.975 % (0.735).
21:18 coordinator: pt3/pt4 with the rails reserve right; stop and report if neither passes.  Added bar for pb26: +3V3_RF
drop <= 0.80 % in pll_test (pb24 0.735, pb25 0.975; the finish widens only +3V3_PLL and +2V5_CML), besides 0 refused,
rails whole, pb24's other gates, the four U301-end conditions and check_pair; over 0.80 %: report before going on.  U410
IN-2 accepted as a marginal port (impedance unchanged), not a g10.2 regression.  The g10.2b diff carries rows_vs_net.py's
count of the chosen trial's pair rows against pb24's rails board: should be 0.
21:44 pt3 (P then N) / pt4 (N then P), rails reserve: plan point 0 refused, rails whole, but the second net 2 pieces in
each: its search ran out of budget (1.5M steps, from both ends; no pocket, so not shown walled in); negotiation 1 -> 1
undone.  The search budget is compute, not a rule: pt5/pt6 = pt3/pt4 with DRONECHIRP_TRIAL_POP=8M; pt7/pt8 the same
with only +3V3_RF reserved (the one rail pt2 broke; build/rc3/a23/pb24_rf_reserve.json).  Prefer the full reserve.
22:14 pt5-pt8: all 0 refused, rails whole, none closes the pair.  The 8M budget did not apply: route_power's last width
takes min(POP_CAP 1.5M, 3 x max_pop).  N-first (pt6/pt8): P walled in at TH301.1 (B pocket (64.3,60.6)-(68.6,64.7),
599 cells, 0 via spots: U301-R F, P2C_CLK_P/N and PPS_3V3 In3 over it) -> N-first is out.  P-first (pt5/pt7): N cut
short at 1.5M from both ends.  pt9 (full reserve, 8M), pt10 (+3V3_RF reserve, 8M), pt11 (full reserve, 30M): P then N,
gen_pnt5 = gen_pnt4 + the trial lifts POP_CAP to DRONECHIRP_TRIAL_POP for the trial alone.
22:17 coordinator (information, no action now): DET_CLK is open at U107.10 on both lines (d3s195's list; every zt
board since zt5): a sealed F.Cu pocket, 0 via spots, walled by +3V3_RF x5, SNS_CML x4, DET_CLK_CRMS x4, +3V3_PLL x2,
REFBUF_SEL x2, U104-IN1_N x2 (fast); zt10 ripping the slow walls didn't help (the router put them back).  a24_ztd1
(PGID 658434, not mine): a DET_CLK trial after the rails on zt's plan (TRIAL_AFTER_RAILS=1, KEEP+DUMP).  Once g10.2b is
settled, the same trial on 9f's plan is the likely next 9f step for DET_CLK; the coordinator sends ztd1's result.
22:44 coordinator (information): ztd1: the zt plan itself seals DET_CLK: after the rails, U107.10 in an F.Cu pocket
(679 cells, 0 via spots; +3V3_RF rails track x9, SNS_CML planned x4, PLL_CSB planned x2, GND planned vias x3,
DET_CLK_CRMS x3, +3V3_RF planned vias x2); no closure step can free it; the escape must be planned before the rails.
ztd2 (663257, not mine): DET_CLK at the plan point, kept, to the rails.  9f, once g10.2b is settled: the after-rails
DET_CLK trial on gen_g102 first (~25 min), to see whether 9f's plan seals it too.
22:45 pt9/pt10/pt11 (P then N, cap lifted in the trial): N whole only by a 160.7 mm tour (91 items, loop 1341 mm2,
check_pair 16 under fast 0.55 far from TH301, where FASTGAP's 12 mm window doesn't reach) and rails in pieces +3V3 and
ISNS_GNSS -> out.  With pb24's rails corridors kept, the plan has no sane path for N.  pt2's +3V3_RF break (KiCad):
one B link (79.5, 84.8)-(98.5, 84.8), east of the pair.  pt12 = pt2 with DRONECHIRP_POP_CAP=8M for the flow: if
+3V3_RF joins, plan that link (rows) with pt2's pair and test at the flow's default cap (pb26).
22:45 coordinator: recommendation pre-approved.  If pt12 joins +3V3_RF: g10.2b = pt2's pair + pt12's +3V3_RF link as
planned rows; rows_vs_net may be non-zero for +3V3_RF, must be 0 for every other rail; report per-rail counts and
+3V3_RF's new path length; launch pb26 at once (default cap) and send the diff together.  pb26 passes on: 0 refused,
rails whole, +3V3_RF <= 0.80 % (pll_test), +3V3_PLL <= 1 %, pb24's other gates no worse (pdn allowing U410), the four
U301-end conditions, check_pair 0.  If +3V3_RF still fails at 8M: stop; send the picture (the break, what the pair takes
from it, candidate moves: part, escape, rail spot).
23:16 pt12 (pt2 + DRONECHIRP_POP_CAP 8M): pair as pt2's, +3V3_RF still FAILED -> stop (the coordinator's word: send
the picture).  The cut-off island (build/rc3/a23/net_islands.py): U812.6 + C835.1, (68.5,67.1)-(69.5,69.9), B 7.0 mm.
(kicad_pieces prints KiCad's frame: pt2's (79.5,84.8)-(98.5,84.8) is board (49.5,69.8)-(68.5,69.8); pt9's +3V3 and
ISNS_GNSS breaks are board (28.3,14.8) and (20.1,17.3).)  pb24 fed the island two ways: F (69.3,69.0)->(63.4,73.8) then
In2 west to (49.6,74.4); and F east along y 70.5, north at x 78 to the via (77.1,64.1), In2 to the via (70.3,60.8).
pt2/pt12's N runs that same corridor at the plan point (NE escape, In2 to (77,64.5), F down x 78, west along y 70.5 to
(63.2,74.4), In2 west).  Picture build/rc3/a23/rf_break_pt12.png.  SW gap for the escape option: EP via (66.83,63.24)
to R395.1 0.869 mm on B (two 0.15 tracks need 0.75 at the rule, 0.78 at the router's 0.16; pn7/pn8 held one).
pt13 (672062, gen_pnt6 = gen_pnt5 + FASTGAP for FF_NTC nets only): pt2's pair at the plan point, then +3V3_RF after
the rails, 30M, WHY: does U812's island get out, and by what path?
23:17 coordinator rulings: (A) approved ahead: if pt13 joins U812.6/C835.1, g10.2b = pt2's pair + pt13's U812 link as
+3V3_RF rows; launch pb26 at once (default cap), diff sent together; pass list as before + rows_vs_net per rail (only
the U812 link of +3V3_RF may differ from pb24).  If pt13 walled in: (B) by moving R395 east, the least that gives two
tracks at the router's spacing (~0.10-0.15), DRC clean to U301-R's via (69.94,63.55), kelvin with R395.1 fed from
U301.12's pad alone; plan trial first (both leave SW, check_pair 0, rails whole); tell the offset before building g10.2b.
U301's EP keeps 4 vias (ep_vias release gate; NB7V52M's count 4).  (C) only if B fails, report first.  The doubled
+2V5_CML via at (65.6,64.7): find whether g10.2's feed row duplicates a planned or rails-stage via; drop it from the plan.
23:19 coordinator: g10.2b keeps the feed rows (they protect the feed in closure steps); no moved first-row start; no
router change now (the router fix goes in the handoff as a post-release cleanup).  Added check: dup_items.py on the 9f
finish rehearsal's final board (after clean): bar 0 co-located vias + DRC clean; doubled tracks may stay; any
co-located via surviving: tell the coordinator (they extend clean_drc).
23:30 coordinator (for after g10.2b): DET_CLK at the plan point works on zt: ztd2 (TRIAL_PLAN=DET_CLK, KEEP+DUMP,
STOP_AFTER_RAILS): DET_CLK whole (49 items, B/In2/In3, leaving U107.10 on B), rails whole; drops vs zt_tx1_p9e +3V3_PLL
0.982 (0.962) %, +3V3_RF 0.643 (0.627), +2V5_CML 0.117 (0.115); folded into gen_zt_tx2 (dc48ea9a7934); zt11a/b
(679462/679457, not mine).  9f recipe on gen_g102b: (1) the after-rails DET_CLK trial (does 9f's plan seal U107.10?);
(2) if so, the plan-point trial with STOP_AFTER_RAILS; pll_test the drops; (3) fold DET_CLK into the plan.  Bars: rails
whole, +3V3_RF <= 0.80 %, +3V3_PLL <= 1 %, fast nets checked in the next closure step's import.  Gotcha: finish.sh's
pll step needs checks/netlist.net in the run dir and rails.kicad_pro/.kicad_dru beside rails.kicad_pcb (pll_test has
them for pb runs; trial runs don't).
23:48 pt13: +3V3_RF after the rails (30M, rules only) from C835.1/U812.6: walled in (F 1583, B 1380, In3 1487, In2 15
cells; walls PPS_3V3/SNS_SCL In3 planned, FF_NTC_B_N F 460, LOOP1_T_N/P B planned, FF_NTC_B_P B 354, +5V_HEAT In3, GND
B) -> (A) out.  (B) per the ruling: R395 east by d (placement copies build/rc3/a23/placement_rc3_9f_r395e10/15/20.json;
DRC at d 0.20: U301-R via 0.294, +2V5_CML via 0.199, no courtyard overlaps; CML_SNS_B's planned rows start inside R395.2
at every d).  pt14/15/16 (P then N) and pt17/18/19 (N then P) at d 0.10/0.15/0.20: gen_pnt6, g10.2i2 with
DRONECHIRP_SLOW_SKIP=FF_NTC_B_N (no NE escape), FASTGAP, POP 8M, STOP_AFTER_RAILS.  Pass: both whole leaving SW,
check_pair 0, rails whole (+3V3_RF whole), plan point 0 refused; take the least d.
23:49 coordinator: (B) as set up is fine; take the least passing d.  Carry with the shift: R395.1's Kelvin via (68.1,
64.3) (via_in_pad) moves by d too, so it stays centred in the pad, and any planned row ending on R395.1/R395.2's centre;
then DRC and the other +2V5_CML via (68.52, 64.91).  kelvin step's FIX_PLAN = pb26's rails board.  If adopted, the shift
goes into tools/rc3/placement_rc3_9f.json itself (anchor_check 0 drifted); the g10.2b diff says the placement changed,
md5 old and new.
23:50 the Kelvin via (68.1, 64.3) is rc3_supply.kelvin()'s (U301.12 + (0.08, 0.04)), not a planned row.  Measured:
moved east with R395 it leaves pin 12's 0.25-wide pad (centre 0.18/0.23/0.28 from pin 12's at d 0.10/0.15/0.20); left,
it stays in R395.1 (x offset 0.08 today -> -0.02/-0.07/-0.12; y overhang 0.149 today, unchanged).  Recommended to the
coordinator: leave the via; g10.2b moves R395 only.  No planned row ends on R395's pad centres (CML_SNS_B's starts at
(69.2, 64.3), inside R395.2 at every d <= 0.20).
23:50 coordinator: agreed; the via stays on U301.12; g10.2b moves R395 only.  Prefer d <= 0.15 if it passes; d 0.20
acceptable (0.075 x-overhang) but say so if that's the least passing d.  Placement change into placement_rc3_9f.json with
md5s; the rehearsal's kelvin check confirms the feed.
00:20 pt14-pt19 (option B, R395 east, N unplanned): plan point 2725 laid, 0 refused in all; rails whole in all.
After negotiation both whole: pt14 (d .10, P->N), pt15 (d .15, P->N; copper identical to pt14), pt16 (d .20, P->N),
pt17 (d .10, N->P); pt18/pt19 (N->P, d .15/.20) negotiation undone.  pt14: P 34.3 mm 5 vias, N 31.6 mm 4 vias,
check_pair 0, loop 12.8 mm2 to C447 (g10.2 70.8), median spread 1.11 mm, 46 % within 1 mm; Kelvin tap N 0.262 from
R395.1; exits: N SW under TH301.1 (y 63.4) and through the EP-via/R395.1 channel, P north round TH301.1, west at y 61.7,
SW; both south on B at x 64.3/65.0.  pt17: loop 35.9 mm2.  rows_vs_net (pt14 rows vs pb24 rails): +3V3_RF 15 (all on
pb24's U812 west feed, F (65.8,70.7)-(64.4,72.6)-via (63.4,73.8)), every other rail 0.  pt14's +3V3_RF 1 island;
net_diff vs pb24: U812 feed rerouted, 12 items 25.3 mm replace 18 items 23.7 mm (box (49.6,69.4)-(70.5,75.9)), plus a
1 mm F stub shift at (21.7,131.9).  Is a shift needed at all?  pt20 (696610, P->N) / pt21 (697490, N->P): the same at
d 0 (placement 9f unmoved).
00:20 coordinator: the choice, no wait: d 0 (no placement change) if pt20 or pt21 passes pt14's bars (0 refused, both
whole leaving SW, check_pair 0, rails whole with only U812's +3V3_RF feed changed, rows_vs_net 0 on the others) plus loop
to C447 <= 20 mm2 and N >= 0.16 from R395.1; both pass: the smaller loop.  Otherwise pt14 (d 0.10).  pt17 out.  Either
way: build g10.2b, launch pb26 (default cap, the pass list), send the diff (placement md5s if R395 moved) together.
00:50 pt20/pt21 (d 0, R395 unmoved): the second net walled in at TH301 (B pocket (64.3,60.6)-(69.5,64.7)), negotiation
undone, both orders -> d 0 out.  By the coordinator's rule: pt14 (d 0.10, P then N).  R395's move added to
tools/rc3/moves_9f.json (0f189967c618 -> 842f53c8729b; R395 at (68.63, 64.056) 0 B; note extended) and
tools/rc3/placement_rc3_9f.json regenerated by place_moves.py on 9e (a1975d20ef68 -> fa51c308fba9; only R395's x and
_moves differ; place_holes 0 failures; regenerating the old moves reproduced a1975d20ef68 exactly).  Old copies:
build/rc3/a23/moves_9f_before_r395.json, placement_rc3_9f_before_r395.json.  Plan g10.2b build/rc3/rc3_slow_g102b.json
df2ed9cacf6c (make_g102b.py on g10.1m with build/rc3/a23/pt14_pn_rows.json: P 32 rows, N 30 rows; +2V5_CML feed and
GND via as g10.2); gen build/rc3/a23/gen_g102b (gen_g102 + g10.2b; gen/ d5c086f9fb3e).  pb26 703613 started 00:49
(build/rc3/a23/pb26_launch.sh), pb26_chain 703635 (plan_gates + pll_test when pb26 ends).
01:21 pb26 (ended 01:17): plan point 2787 laid, 0 refused (early 148/0, local 120/0); rails whole.  check_pair 0 (pair =
pt14's); loop 12.8 mm2; rows_vs_net vs pb24: +3V3_RF 15 (U812 west feed), others 0; +3V3_RF 1 island, net_diff = pt14's
(U812 feed only + the 1 mm stub at (21.7,131.9)).  check_pb: plan_ends 1 (ISNS_PLL (56.40,10.80), as pb24), clk_clear 0
FAIL, detour 0, plan_rows common 2992/2992, NEW-only 60/60, OLD-only 1/38.  +2V5_CML vias by TH301 as pb24 (65.6,64.7)
(doubled, the router's re-lay), (68.1,64.3), (68.52,64.91), (69.1,64.8).  KiCad pieces: +2V5_CML (45.5,61.8) and
SNS_CML (60.7,16.1) as pb24; FF_NTC_B_P 1 link: its In2 row ends (50.7,81.1) 0.224 from its via (50.5,81.2), whose In2
ring is removed as unconnected (router and plan_ends call it joined).  A 0.22 mm In2 stub to the via's centre on a copy
of pb26's board: KiCad 0 pieces.  Plan g10.2b1 bf912ff13ed7 = df2ed9cacf6c + that row (P 33 rows; old copy
build/rc3/a23/rc3_slow_g102b_df2ed9cacf6c.json); gen_g102b's rc3_slow.json updated.  pb26_chain still running.
Note for the rehearsal: finish.sh FINISH_LINE=9f checks against placement_rc3_9f.json (now R395 +0.10): d3s195 (R395 at
68.53) will show R395 drifted 0.10 in anchor_check, expected.
01:28 coordinator: g10.2b1 (with the stub) for the rehearsal and the next closure step; send pb26's gates as they finish.
Asked why the row stopped short.  Found: the router ends a track on the first 0.1 grid cell inside the target via's
copper ((+0.2, -0.1): 0.2236 mm, 1.4 um inside the 0.225 ring); the dump writes the router's coordinates exactly;
KiCad joins at <= 0.200 mm but not 0.2236 (its ring polygon; inner rings removed as unconnected).  Already mended in
full builds by gen/tidy.py snap_to_vias (Response 15); rails boards (STOP_AFTER_RAILS) are saved before tidy.
build/rc3/a23/row_ends.py BOARD PLAN: g10.2b1 RING 177 NEAR 35 (of 5390 ends), zt_tx3 RING 164 NEAR 30 (of 4734); as laid:
pb26 95 rows dangling at a via/pad, ztd2 81; full builds d3s195 (g10.1m) 0, zt10a (tx3 rows) 0.  Lists:
build/rc3/a23/row_ends_g102b1.txt, row_ends_zt_tx3.txt.  Sent to the coordinator with the recommendation (no plan
change; optionally snap_to_vias before STOP_AFTER_RAILS saves, main gen, their call).
01:28 coordinator: settled; no gen change.  Rule: a plan test's rails-board pieces count is read through row_ends.py;
a piece on a RING or NEAR end is mended by tidy and doesn't count against the plan.  g10.2b1 keeps the stub.

## 01:31 2026-12-12 -- pb26's plan gates; f2 rehearsal; closure g1; DET_CLK trials
pb26 planned gates vs pb24: pdn 16/50 (= pb24; pb25 17), cavity 4 flagged (pb24 5), checks 10 FAIL (same rules),
tp_ground 1 (pb24 2: J802.2 joined by g10.2's (49.62,61.40)), copper_short 1 (FL2301 cell, as pb25), power_vias 200
(pb24 194; trunk vias 178 vs 170: g10.2b's new pair and feed vias, under 0.60 before grow), jlc 4 (same), DRC 198
unconnected (= pb24), dc +3V3_PLL 1.138 % on the planned board (pb24 1.139; the pll step's number is the gate),
P2f 2.84 ps PASS.  pll_test pllt_pb26 still running.
Started: a23f_f2_d3s195 (finish rehearsal, PGID 720974, FIX_PLAN pb26); a23f_g1s205/206 (closure on d3s195 under
g10.2b1: rip the pair + TP_FF_A + FF_NTC_A_N, PGIDs 721932/722832); a23f_dc1 (DET_CLK after-rails trial, 724446),
a23f_dc2 (DET_CLK plan-point trial + STOP_AFTER_RAILS, 725329).
01:34 C836/J802 courtyard (pb24, f1, pb26): the B courtyards overlap 0.10 mm in x (C836 50.445-51.455, J802
45.955-50.545).  No B copper of another net within 0.40 mm of C836's pads (pb26, d3s195); no plan rows on its pads.
DRC on pb26's planned board with C836 moved: dx 0.10 and 0.15 east both clear courtyards_overlap (1 -> 0), clearance
1 unchanged, unconnected 198 -> 199 (C836's own rails copper left behind; a full build relays it).  Not applied:
gen/rc3_split.py Q501_9F and tools/rc3/place_r10.py (revision 10, the coordinator's) carry C836's 9f spot; and f2
reads placement_rc3_9f.json live for anchor_check.  To propose: C836 0.15 east (51.10, 60.78) after f2.
01:35 coordinator rulings: (1) C836 0.15 east on 9f after f2 ends, via moves_9f.json + place_moves.py, old/new
md5s; checks: place_holes 0, KiCad courtyards 0 on a plan-only build, C836 to R815.1 pad-to-pad <= 2.41 + 0.15 mm.
gen/rc3_split.Q501_9F / place_r10.py are agent 24's: send the coordinator the new (x, y).  Goes in with the next
placement-reading run after f2; g1 keeps going.  (2) DET_CLK trials together fine; the plan takes DET_CLK's rows only
if the after-rails trial shows U107.10 sealed, and then only the escape out of the pocket to the first via (as
gen_zt_tx3).  (3) pb26 accepted pending pllt_pb26: +3V3_RF <= 0.80 %, +3V3_PLL <= 1 % -> commit-ready.
01:38 f2's kelvin step: kelvin_fix (FIX_PLAN pb26) added pb26's dangling (69.1,64.8) via + F stub onto
d3s195's +3V3_RF via (69.3,64.9): 8 clearance items, guard kept the input -> kelvin FAIL on f2.  Drafted
tools/rc3/kelvin_fix.py.new (--clear 0.15: plan items meeting another net's copper are skipped).  Test on f2's 1_ends:
5 added, 2 skipped, 2 deleted, pieces 4->4, clearance 0->0, kelvin FAIL -> PASS.  Sent to the coordinator (install
theirs); f2 runs on; after install, rerun finish from kelvin on f2's 1_ends.  g1's board would hit the same.
01:38 pllt_pb26 ended 01:38: +3V3_RF 0.769 % (U203; bar 0.80) PASS, +3V3_PLL 0.690 % (bar 1) PASS, +2V5_CML 0.116 %.
(pb25: RF 0.975, PLL 0.681; pb24: RF 0.735.)  pb26 commit-ready per the coordinator's bars.
01:40 coordinator: kelvin_fix.py installed (9fda50386512; zt dry8 unchanged).  g10.2b1, moves_9f, placement_9f
committed/pushed 311835b with the DECISIONS entry.  Next: rerun f2's finish from kelvin on its 1_ends when f2 ends; send
the full gate table vs RC2.1 (gate_pair.py) and dup_items on the final board.  Then C836, then g1's result.
01:48 g1s205/206 imports (identical): 7430 router items back, 5038 planned matched; met the pair's new rows:
+2V5_CML (FF_NTC_B_N, F (64.3,71.2)), SNS_SCL (P, In2 (50.8,80.7)), SPI_SCK (P, In2 (55.2,80.6)), VIO (P, In3 (56.8,78.2)).
None in routes.FAST_NAMES -> rows stay hard; both seeds go on.  9 nets in pieces after import (+2V5_CML DET_CLK
REF_OUT2N SNS_SCL SPI_SCK VIO + the ripped).
01:49 coordinator asked about REF_OUT2N (fast) in pieces after g1's import: d3s195's own old open (KiCad
islands identical on d3s195 and g1s205/imported: 27 items R126.2 R153.1 U101.9 U105.4 + R125.1 alone at (47.6,88.3),
no copper).  Not the import.  Proposed: REF_OUT2N + REF_SQIN_N and DET_CLK in the step after g1 (on its best seed).
01:49 coordinator approved the step after g1 (call it g2): on g1's best seed, rip REF_OUT2N (fast, hard),
REF_SQIN_N, DET_CLK (+ DET_CLK's escape rows if dc1 shows U107.10 sealed); REF_SQIN_N, C122-Pad1, SPI_MOSI may be soft
(as e2s203).  Two seeds; meets check for fast nets.  If Net-(U102-VregIN) opens again, find what walls it first.
02:02 DET_CLK trials: a23f_dc1 (after rails) walled in: pocket F 643 / B 305 / In2 9 / In3 29 cells, 912 via spots
0 free (walls +3V3_RF track x7, SNS_CML planned x4, GND planned vias x3, DET_CLK_CRMS x3, PLL_CSB planned x2, U107.11/EP,
C111.2) -> U107.10 sealed.  a23f_dc2 (plan point): DET_CLK whole, 58 items (B, F, In2, In3); rails whole; C440.2's ground
track 3 of 6 segments (as ztd2; beyond the escape).  Its escape rows 0-5 + via (38.6,72.6) == gen_zt_tx3's.
dc2_chain (PGID 739463): fill -> build/rc3/planned/a23f_dc2, pll_test pllt_dc2.
Plan g10.3 = g10.2b1 + DET_CLK escape (stage plan point): build/rc3/rc3_slow_g103.json 7c6eb181ae69; gen copy
build/rc3/a23/gen_g103 (= gen_g102b but rc3_slow.json).
MISTAKE fixed: first wrote it as rc3_slow_g102c.json / gen_g102c, which already existed (12-11's g10.2c record, tracked,
e6cb0f356f7f, pb20's gen).  Restored: git checkout of build/rc3/rc3_slow_g102c.json (e6cb0f356f7f) and gen_g102c's
rc3_slow.json from build/rc3/runs/pb20/gen (e6cb0f356f7f); removed the gen_g102b dir cp put inside gen_g102c.  The rest of
gen_g102c untouched (12-11 02:20 files).
02:03 coordinator: g10.3 fine for pb27; naming fix fine.  zt12a (escape-only, hard) still walls DET_CLK in a second
pocket past the escape via (In3 3362 cells (28.0,70.2)-(46.5,77.9), B 1121, F 967, In2 32); a24_ztt3 naming its walls (~30
min).  dc2's copper there: rows 6-19 In3 west to the via (31.6,73.4).  g2: REF_OUT2N/REF_SQIN_N as planned; DET_CLK held
until ztt3 reports (rows likely to (32.6,76.1) or (36.7,93.2), short of REF_OUT2P's spot (47.8,90.8)).  If g1 ends first:
g2 with REF_OUT2N, REF_SQIN_N, DET_CLK, DET_CLK soft and no escape rows.
02:16 pllt_dc2 (DET_CLK whole at the plan point): +3V3_RF 0.825 % at U107 (pb26 0.747 there; worst was U203
0.769) -> over the 0.80 bar; U203 0.800; +3V3_PLL 0.710 %; +2V5_CML 0.121 %; unconnected 200.  Whole route rejected on
the rail; any DET_CLK extension past the escape needs its own plan test + pll_test.  Sent.
02:25 coordinator after a24_ztt3: zt uses DET_CLK rows 0-30 + vias (38.6,72.6), (31.6,73.4), (32.6,76.1), ending In3
(34.7,82.9) (gen_zt_tx4 f073817fe920).  9f: dc2's rows 0-30 == ztd2's; dc2 0-30 + 3 vias == zt_tx4's 34 rows.
Plan g10.3b = g10.2b1 + those 34: build/rc3/rc3_slow_g103b.json 889507b98380, gen build/rc3/a23/gen_g103b.  pb28_chain
started now (plan test + plan_gates + pllt_pb28; bar +3V3_RF <= 0.80).  If it fails: U107/U203 drops and +3V3_RF's thin
spot -> widen the rail, not shorten the rows.  pb27 (escape only) still waits for f2: the lower bound.
03:10 f3 accepted as 9f's finish baseline (tables committed 4619746).  Level with zt dry8, better on dc and
checks (8 FAIL vs RC2.1's 20).  Gap to RC2.1: open links, detour, sheet (hug step on a closed board), analog_ref.
TP_FF_A's detour must clear on the closed board (g1 rips TP_FF_A).  Next: C836, then g1's results.
03:11 C836: tools/rc3/moves_9f.json 842f53c8729b -> e7489f088cd1 (C836 at (51.10, 60.78) B r90, note extended);
placement_rc3_9f.json fa51c308fba9 -> ea4096470fe3 by place_moves.py (RC3_NL=9m, --hw frozen_hw_rc3_9m); only
/place/C836 and /_moves differ; place_holes 3 moved, 0 failures; regenerating the old moves first reproduced
fa51c308fba9.  Backups build/rc3/a23/moves_9f_before_c836.json, placement_rc3_9f_before_c836.json.  (9e has C836 at
51.25: 9f now 0.15 west of 9e instead of 0.30.)  The coordinator's 2.41 = C836.1 to R815.1 centre to centre on 9e;
now 2.31 (f3/pb26 at 50.95: 2.22; projected pad edges 1.52).  Plan-only build a23f_po_c836 (PGID 784257) for the
courtyard DRC.  pb27 and pb28 took fa51c308fba9 at launch.
03:13 a23f_po_c836 (plan-only, placement ea4096470fe3): DRC courtyards_overlap 0 (C836 crtyd x 50.595-51.605, J802
right edge 50.545: 0.050 gap); C836.1-R815.1 centre 2.314 mm, pad edges 1.605.  Sent the coordinator (51.10, 60.78, 90, B)
for agent 24.  Next placement reader: g2.
03:18 pb28 (g10.3b, 34 DET_CLK rows): 2822 laid 0 refused, rails whole; pllt_pb28 +3V3_RF 0.826 % (U107; pb26
0.747 there), U203 0.801; +3V3_PLL 0.693; over the 0.80 bar.  Thin spot: +3V3_RF east trunk 0.40 (B/F/In2 hops down
x~70 board, y 29-76, then In2 west along y 75.9 to x 55): U107 path In2 0.40 33.8 mm 9.81 mV, F 0.40 3.93, B 0.40 2.85.
DET_CLK's rows push +3V3_RF's feed west of U107 ((29-37, 74-83) relaid): +7.4 mm B 0.40, In2 0.80 1.14 -> 1.69 mV.
dc.py --widen what-ifs: In2 0.6 0.728 %, In2 0.8 0.678, all 0.6 0.655, all 0.8 0.571.  pb28 other gates: pdn 17,
cavity 5, unconnected 200, power_vias 201.  Sent; proposed a +3V3_RF widen in the pll step, tried on pb28 first.
03:18 coordinator: g10.3b ACCEPTED; g2 under gen_g103b with DET_CLK's 34 rows hard.  The 0.80 % guard moves to the
finished board (every rehearsal + release); plan test reported, not gating while < 0.90 %.  (DECISIONS by them.)
Run (a): widen_net +3V3_RF on In2/B/F within the east trunk box (55,29)-(79,76), on pb28's board as a pll_test variant;
report worst +3V3_RF and unconnected before/after; <= 0.75 % with no new unconnected/clearance -> finish.sh pll step.
03:19 coordinator installed widen_net.py with --box (65b876f159d6; .new moved in).  rfwa_pb28 (PGID 788469) had
started on widen_net.py.new 30 s before: the installed file is byte-identical to that copy (rebuilt from the saved
original + the patch: 65b876f159d6), so the running test is the installed copy's; not restarted.  Coordinator commits it
with the finish.sh change if rfwa <= 0.75 %.
03:25 rfw_pb28 (unboxed widen, all +3V3_RF >= 0.35 on F/B/In2/In3): 464 mm at 0.40/0.80 -> 67 mm 1.0, 108 0.8,
50 0.6, 68 0.5, 76 at 0.40 left; unconnected 200 -> 200; +3V3_RF 0.688 % (U107), U203 0.665.  Left on U107's path: In2 0.40
21.0 mm 6.15 mV (no room by DRC).  Boxed (a) still running.
03:25 rfwa_pb28 (boxed (a): In2/B/F in (55,29)-(79,76)): 79.6 mm at 0.40 -> 10.0 at 1.2, 7.9 1.0, 5.7 0.8, 12.6 0.6,
9.3 0.5, 16.3 left at 0.40; unconnected 200 -> 200; clearance-type 3 -> 3 (same); +3V3_RF 0.826 -> 0.700 % (U107), U203
0.675; PLL 0.693 unchanged.  PASSES the coordinator's <= 0.75 bar.  Sent with the call for finish.sh's pll step.
03:26 coordinator: finish.sh's pll step runs the boxed +3V3_RF widen after +3V3_PLL's (finish.sh 7cbd8a110768,
committed with widen_net in e14b880); all finishes and pll_tests from now (pllt_pb27 on) include it; pb28's 0.826 % was
before it (0.700 % with it, rfwa_pb28).  g2 when g1 ends.

## 03:31 2026-12-12 -- g1 ended; g2 launched
g1s205/206 (boards differ, counts identical): KiCad 4 nets / 7 links: GND 3, Net-(U102-CPout) 2, CML_SNS_B 1, DET_CLK 1.
DRC 7 unconnected; zones_intersect 1, courtyards_overlap 1 (C836/J802), silk_over_copper 1.  detour_check 0 RF nets
(TP_FF_A cleared; d3s195 22.5 mm on 7.8).  Closed vs d3s195: FF_NTC_B_P (pair on g10.2b1's rows), REF_OUT2N (repair, at
CPout's cost).  CPout: whole at import, ripped by the return-via step, walled from R109.2 (F (31.7,79.1)-(33.9,82.0)).
CML_SNS_B: ripped at import (R395 moved), C445.1/R462.1 branch walled on B (52.8,77.4)-(60.6,81.3) (pair rows' area).
g2 on g1s205, gen_g103b, placement ea4096470fe3: g2s207 broad (DET_CLK, CPout, CML_SNS_B, REF_OUT2N, REF_SQIN_N,
C122-Pad1, SPI_MOSI soft; PGID 794787); g2s208 narrow (DET_CLK, CPout, CML_SNS_B; PGID 795685).  REWORK_ROWS =
CPout, CML_SNS_B, DET_CLK (hard).
03:33 coordinator: the return-via step's soft0 rips planned slow nets (zt12b U201-R_N, 9f g1 CPout, REFBUF_SEL);
fix DRONECHIRP_RV_KEEP_PLANNED=1 (off by default; main gen/routes.py and zt's gen_zt_tx5).  For 9f: gen copy
build/rc3/a23/gen_g103c = gen_g103b + build/rc3/a23/patch_rv.py on routes.py (5565fe3e26ce; plan 889507b98380 = g10.3b).
(Applied first from a scratchpad copy of the script: byte-identical to build/rc3/a23/patch_rv.py, and the result equals
that script's output.)  Use in the step after g2 (with DRONECHIRP_RV_KEEP_PLANNED=1), not in g2.  Cost check: next
finish's fast_return vs f3's 32/110; worse by > 3 -> tell the coordinator.
03:49 g2 imports: s207 7 ripped, 8 met (13 in pieces), s208 3 ripped, 9 met (10 in pieces).  Met: +2V5_CML/GND
(50.8,61.4) B (C836/J802 GND); +3V3, +3V3_RF, CML_SNS_A, FF_NTC_A_N, VTUNE_MON meet DET_CLK's rows; SPI_SCK meets CML_SNS_B;
U416-AIN3 (and s208 SPI_MOSI) meet CPout's rows.  None in FAST_NAMES -> rows stay hard, both seeds go on.
03:49 pb27 (g10.3, escape only) gates: pdn 17/50, cavity 5, checks 10 FAIL, DRC 197 unconnected, 1 clearance.
pllt_pb27 FAILED in finish.sh 7cbd8a110768's pll step: the mv of the +3V3_PLL board to pll_only.kicad_pcb left no
pll_only.kicad_pro/.dru for the +3V3_RF widen_net (FileNotFoundError).  Drafted tools/rc3/finish.sh.new (first pass writes
pll_only.kicad_pcb, widen_net puts the rules beside it; rm cleans them).  Sent as urgent.  Test pllt_pb27b (PGID 800616).
03:50 coordinator installed + committed the finish.sh pll-step fix (finish.sh 930b03431d15); pllt_pb27b's
result counts as the installed version's; no other finish ran between e14b880 and the fix.
03:54 pllt_pb27b FAILED too: installed finish.sh 930b03431d15 (my first fix): the +3V3_RF pass's widen_net copies
checks/ onto itself (src and dst in the same dir: shutil.Error).  Second fix tools/rc3/finish.sh.new: the +3V3_PLL pass
writes $S/pll_only/$N.kicad_pcb (subdir), the +3V3_RF pass reads it, rm -rf $S/pll_only.  Told the coordinator (no
finish passes the pll step now); end-to-end test pllt_pb27c (PGID 802322) before any install.
03:54 coordinator reverted tools/rc3/finish.sh to e14b880^ (282cb51a8dd7: no +3V3_RF widen) so finishes work now.
They re-apply from my .new once pllt_pb27c passes end to end; the .new must be the reverted file + the pll step only.
Built: build/rc3/a23/finish_v2_pending.sh = reverted finish.sh + the pll block (subdir pll_only/); its pll block is
identical to the .new pllt_pb27c runs.  Goes to tools/rc3/finish.sh.new after pllt_pb27c ends (not before: bash reads the
running script incrementally).  e14b880's header comment lines (2) are not in it.
04:11 pllt_pb27c PASSED end to end (subdir pll step on planned pb27): unconnected 197 -> 197 both passes; DRC
clearance-type 3 -> 3 (same); +3V3_RF 0.703 % (U107; U203 0.678), +3V3_PLL 0.708 %, +2V5_CML 0.121 %.  1_pll: board,
.pro, .dru, checks/, log.txt (+ .pkl extract cache and .prl, as pllt_pb26's).  tools/rc3/finish.sh.new fdef1a9b3a56 =
reverted 282cb51a8dd7 + pll block only (12 diff lines); sent for install.  pb27 (escape only) +3V3_RF 0.703 vs pb28 (34
rows) 0.700 with the widen: the rows cost nothing measurable once the trunk is widened.
04:12 coordinator installed the tested pll step (finish.sh e9ec032e5897: my .new + e14b880's two header lines), committed and pushed; g2's finish gets it.
04:38 coordinator heads-up: new gate fast_nb (gates.sh; tools/rc3/fast_neighbours.py): no other net beside a fast
track on its layer nearer than 0.30 mm edge to edge for > 4 mm (RC2.1 max 3.3).  f3: 3 over (RX1_P/ISNS_GNSS 9.2 In2,
CLK_Q0P/+3V3_RF 8.9 at 0.17 In2, REFCLK_N/F9PB_3V3 4.9 B).  Finish step spread (tools/rc3/spread_fast.py) after cml
being tested by them.  If CLK_Q0P/+3V3_RF survives spread on my next finish: closure fix, +3V3_RF's piece by
(23.2-28.6, 60.9-61.3) In2; report its walls.
04:38 CLK_Q0P/+3V3_RF wall (f3 = d3s195 copper): +3V3_RF In2 0.40 y 60.9 x 23.2-28.6 (router, not on pb28) between
CLK_Q0P In2 0.15 y 61.35 (U103-Q0_N y 61.65) and planned GND vias (23.6/26.2/27.3, 60.3) (on pb28).  Corridor 0.75 mm
(via edge 60.525 to clock edge 61.275); 0.40 needs 0.85, 0.25 fits (0.70).  Proposed: rip that +3V3_RF piece in g3+
(or narrow to 0.25); not move the clock pair.  Sent as a preview.
04:38 coordinator: (1) in g3: rip that +3V3_RF piece, only if the rework can rip just that piece (REWORK_BOX can't take
a rail); else (2): narrow it to 0.25 over the 5.4 mm, centred y 60.82.  Check finished +3V3_RF <= 0.80 % and dc.py at the
branch's own loads.  (3) out.
04:46 (1) not possible: gen/rework.py rips a rail whole or not at all (REWORK_BOX refuses rails, KEEP_RAILS keeps
  whole rails, no piece rip).  -> (2).  New build/rc3/a23/narrow_track.py (IN OUT NET LAYER X0,X1,Y_OLD Y_NEW W
  [--diag-width W]): moves one horizontal track, slides the two joining slants along their own lines, KiCad DRC
  (refilled) before/after must not grow.  Trial on f3's finished board (scratchpad nt_f3):
    a) trunk 0.25 at y 60.82 (23.12-28.52): copper items 0->0, unconnected 4->4; fast_nb CLK_Q0P/+3V3_RF 8.9 mm -> 3.9 mm
       at 0.28 (the east slant (28.52,60.82)-(31.2,63.5), 0.40, still 0.28 from the clock): passes the 4.0 gate by 0.1 mm
    b) a + both slants 0.25: copper 0->0, unconnected 4->4; the pair gone from fast_nb (5 -> 4 pairs)
    dc.py (9f board, r10 loads optional and absent): +3V3_RF worst U203 0.628 % in f3, a and b (only U712 0.593->0.594);
       PLL 0.558, CML 0.099, +3V3 1.415, +5V 1.831 unchanged.  Pick b.  Applied before finish (pll's +3V3_RF box is
       x 55-79, grow is vias: nothing in finish touches x 23-31 on In2).
04:47 coordinator: (b) approved, on g2's best board before its finish rehearsal; log narrow_track's command line
  in that rehearsal's notes (the release build repeats it).  Correction: f3's other fast_nb runs are 9f's (mine to
  watch); the spread step handles them (on f3: ISNS_GNSS off RX1_P, ISNS_3V3 off RX1_N, F9PB_3V3 held; only
  CLK_Q0P/+3V3_RF left, which (b) settles).  On g2's rehearsal with spread installed fast_nb should read 0; any run
  over 4 mm goes to the coordinator.
04:54 coordinator: spread installed (finish.sh 2d3072137c40, after cml; gates.sh fast_nb; commit 8fe58b6); on
  dry8's 7_cml spread moved 12/12, 0 new unconnected/clearance, fast_nb 0.  g2's rehearsal gets it, narrow_track (b)
  first.  Step dirs shift by one after cml (8_spread ... 16_fields).  My scripts: only single-step runs (1_pll,
  1_stitch), numbered by their own order: unaffected; g2_finish.sh names no step dir.  g2's final board: 16_fields.
06:12 g2 ended.  KiCad: s207 6 nets/10 links (GND 3, REF_OUT2N, REF_SQIN_N, FF_NTC_A_N 3, U416-AIN3, DET_CLK);
  s208 4/8 (GND 3, SPI_MOSI 1, FF_NTC_A_N 3, DET_CLK 1).  g1s205 was 4/7 (GND 3, CPout 2, CML_SNS_B 1, DET_CLK 1).
  VregIN whole on both.  s208: CPout and CML_SNS_B closed; opened FF_NTC_A_N (3) and SPI_MOSI (U102.17 pocket F
  (42.4,80.1)-(47.0,87.4), SPI_MOSI met CPout's new copper at (45.0,83.4) B).  DET_CLK: rows laid (0 refused) but
  "FIRST PASS DET_CLK: from U412.1: walled in (1010013 steps)"; the row end (34.7,82.9) In3 sealed by +3V3's re-route
  (In3 x 35.1 79.9-83.5, diag to (33.9,84.7), 1.0 trunk x 33.4 84-85.5; +3V3 met the rows at (35.1,80.6)); the rows past
  (31.8,73.5) were swept off at the end as loose.
  FF_NTC_A_N: g10.3b's B jog (31.9,73.6)-(31.9,74.6)-(32.1,74.8)-(32.8,74.8)-(32.8,75.9) runs between C441.2 (32.50,74.17)
  north, C440.1 (32.27,75.36) south-west and R460.1 (33.47,75.26) east: exactly g1's FF_NTC_A_N B corridor (x 32.3,
  (32.3,74.0)-(32.3,75.2)-(33.3,75.2)).  No B path is left (C441.1 FF_NTC_A_P at 33.46 leaves <0.45 east of the corner).
  zt (same placement there): zt13a/zt13b FF_NTC_A_N 3 links too; DET_CLK whole there.  zt12a/b (escape only) no.
  g2's best: s208.  Its finish rehearsal started (857602).  Trials dc3/dc4 (FF_NTC_A_N + DET_CLK at the plan point).
06:17 coordinator: dc3/dc4 before g3; g10.4 if one closes both; zt waits on the same answer (placement matches).
  zt14 lesson: the rework relaid stale trial-derived rows hard (SNS_SDA 164 rows, PLL_CSB 17) and displaced ~40 nets.
  Before g3: every planned net I rip must still match its rows on the source board; if not, ROWS_SOFT (trial-derived
  rows).  Electrical rows stay hard.
06:18 build/rc3/a23/rows_match.py BOARD PLAN [NET..] (a row matched if a same-layer track of the net covers it,
  0.02 mm; a via within 0.02).  Control: pb28's rails board vs g10.3b: 0 stale.  g2s208 vs g10.3b: 49 of 104 planned nets
  stale (build/rc3/a23/rows_match_g2s208.txt): the 9f lineage's router copper predates many rows; a rework keeps SRC's
  copper for unripped planned nets.  Worst: HEAT1_I 0 %, PLL_SYSREFREQ 0 %, S_RX_SEL 9 %, TX_EN_3V3 10 %, SPI_MOSI 11 %,
  FF_EN_A 11 %, SNS_SCL 14 %, VIO 26 %.  For g3: SPI_MOSI soft (11 %); DET_CLK/FF_NTC_A_N's new rows are the change: hard.
06:44 dc3/dc4 (plan point, g10.2b1, placement ea4096470fe3): both close both nets (dc3 directly, dc4 after 4
  negotiation rounds); the same routes.  DET_CLK 55 rows, now west of the caps: B jog via (31.3,72.9) -> (29.5,74.2),
  In3 (29.9,74.6)-(31.8,74.6)-(34.7,77.5)-(34.7,82.9), then In3 x 35.1 to y 91.8, In2/F/B east and back up In3 to
  U412.1.  FF_NTC_A_N 71 rows, but its far part wanders (6.8,43.9)-(34.6,110.4) and walls R544's heater rail at x 12.9 B:
  both trials "rails in pieces: Net-(R544-Pad2)" (pb26/27/28/dc2: none).  So only its cap cluster is taken.
  Displacement on g2s208 (build/rc3/a23/rows_meet.py, the 0.15 rule): g10.3b's rows 0 (built with them); rows 0-27+3 vias
  + FF local: 4 nets 11 items (DET_A, SNS_SCL, CML_SNS_A, FF_NTC_A_P); the full 55 rows: 13 nets 70 items, among
  them HEAT1_SET 30, +3V3_RF 8, +3V3 4 and REF_OUT2N (fast) -> the full route is out for a rework on 9f.
  Plan g10.4 = g10.2b1 + DET_CLK rows 0-27 + vias (38.6,72.6) (31.3,72.9) (29.5,74.2) + FF_NTC_A_N rows 0,1,54,55,68-70
  + via (32.5,76.1): build/rc3/rc3_slow_g104.json dead71231a73, gen copy build/rc3/a23/gen_g104.  Plan test pb29 started.
  Open: DET_CLK's row end (34.7,82.9) is the same as g10.3b's, sealed on s208 by +3V3's In3 re-route.
06:49 coordinator: g10.4's shape agreed; pb29 and rt1 decide it.  If rt1 shows (34.7,82.9) still sealed on s208:
  g3 from g1s205 (not rows 28-31 through REF_OUT2N).  zt: gen_zt_tx6 = tx5 + g10.4's DET_CLK 31 + FF_NTC_A_N 8 rows
  (build/rc3/rc3_slow_zt_tx6.json e5045245389c); ztp6 (875412, build/rc3/a23/ztp6_chain.sh, the coordinator's) running;
  build/rc3/a23/pll_test_9e.sh is the coordinator's copy (FINISH_LINE=9e).  Not mine to touch.
06:50 gen_g104c = gen_g104 + patch_rv (routes.py 5565fe3e26ce, plan dead71231a73): g3's gen.
  rows_match under g10.4: g1s205 CML_SNS_B 23 %, CPout 14 %, SPI_MOSI 16 %, FF_NTC_A_N 50 %, DET_CLK 0 % (CPout/CML_SNS_B:
  their copper ripped on g1 (RV, R395), not routed otherwise: g2 relaid them hard from g1s205 and both closed);
  s208 CML_SNS_B 100, CPout 100, SPI_MOSI 11, FF_NTC_A_N 38, DET_CLK 65.  rows_meet (g10.4's two nets) on g1s205: 8 nets 59
  items, +3V3 3 items at (35.1,79.9) In3 -> from g1s205 +3V3 meets row 27 again and is re-routed, as in g2 (the seal).
07:06 rt1 (rework trial on s208, g10.4): meets CML_SNS_A, DET_A, FF_NTC_A_P, SNS_SCL (4 nets, as rows_meet said);
  FF_NTC_A_N whole (35 items, with the cap rows); DET_CLK 2 pieces, 0 laid, "from U412.1: walled in (1030074 steps)":
  the planned piece (U107.10 + rows) is sealed on s208's copper; SPI_MOSI walled at U102.17 (F (42.4,80.1)-(47.0,87.4)).
  -> g3 from g1s205 (the coordinator's fallback).  g2's seal: +3V3's items met row 27 and were left out; the router's
  join_near ("1 short connections joined first") re-joined +3V3 on In3 x 35.1 before the signals, around the row end.
  join_near runs right after DRONECHIRP_EARLY's nets (gen/routes.py ~4608): DRONECHIRP_EARLY=SPI_SCK,DET_CLK routes DET_CLK
  before +3V3 is re-joined.  g1s205 rows_meet (DET_CLK, FF_NTC_A_N, CPout, CML_SNS_B rows): 10 nets, no fast net
  (+3V3_RF/SPI_SCK as g2's, + DET_A, SNS_SCL, CML_SNS_A, FF_NTC_A_P, U416-AIN3, +3V3 3, SPI_MOSI 3).
  Question to the coordinator: CPout (trial f5, outer layers for cp_ground) 14 % and CML_SNS_B (a21_g9W) 23 % on g1s205,
  missing because g1 ripped them (RV step, R395 move), not routed otherwise; g2 relaid them hard from g1s205 and both
  closed; soft CPout is g1's failure.  Recommend hard.  Waiting for the word before g3.
07:06 coordinator: hard for CPout and CML_SNS_B; launch g3 as laid out; EARLY=SPI_SCK,DET_CLK approved.  Rule
  restated: rows_match raises the question, rows_meet decides; soft when drifted (copper runs elsewhere) AND relaying
  would displace a fast net or many nets; missing-only (ripped, spot still clear) stays hard if rows_meet shows no fast
  net displaced.  SPI_MOSI soft (routed elsewhere).
07:25 g3 import (both seeds the same): 10 nets meet, all slow: +2V5_CML/GND, +3V3/+3V3_RF/CML_SNS_A/DET_A/FF_NTC_A_P/SNS_SCL/VTUNE_MON meet DET_CLK, SPI_SCK/CML_SNS_B, U416-AIN3/CPout.  No fast net: both continue.
07:39 pb29 (g10.4 plan test): rails whole (R544's heater rail too); plan gates as pb28: pdn 17/50 (17), cavity 4
  modes (5), checks 10 FAIL (10; power_vias 193 vs 201), DRC 198 unconnected (200), 1 clearance (1), P2f 2.85 (2.84),
  dc 1 over +3V3_PLL (as pb28, before the pll step).  C440.2's GND island as pb28 (now FF_NTC_A_N's via, was DET_CLK's).
  pllt_pb29 (finish pll step, boxed +3V3_RF widen): +3V3_RF 0.764 % worst LMK1D1204 (pb28 widened 0.601 there, worst
  0.700 U107); U416 0.756, U417 0.755 (0.692/0.604); others within 0.01.  +3V3_PLL 0.708, +2V5_CML 0.121.  The rails
  router's +3V3_RF differs in many small places (B near (37,71), (31-32,83-90), (47.5,93-99), a new B run (77.1,74.4)-
  (65.9,92.5)).  Under the 0.80 guard (finished boards); plan tests reported.  9f's g3 imports g1s205's +3V3_RF anyway.
07:40 coordinator: g10.4 accepted on pb29.  g3's finished board decides +3V3_RF: over 0.80 -> the boxed widen's
  box grows west over the (31-47, 71-99) changes.  rc3_slow_g104.json added to "Tracked plans" (top of this file).
08:07 g2f (finish rehearsal a23f_g2f_s208: narrow_track (b) first, logged with its command line in
  build/rc3/a23/pre_a23f_g2f_s208/NOTES.txt; finish.sh 2d3072137c40 with spread; tables build/rc3/a23/g2f_vs_f3.txt,
  g2f_vs_rc21.txt).  Against f3: pieces 4/6 links (GND 1, SPI_MOSI 1, FF_NTC_A_N 3, DET_CLK 1; f3 4/4); checks 7 FAIL (8);
  detour PASS (TP_FF_A cleared; f3 FAIL); tp_ground PASS (FAIL); anchor PASS (R395 drift gone); DRC 0 violations + 6
  unconnected (1 + 4: C836's courtyard fixed); fast_nb PASS 0 runs (spread 17/17, narrowing intact on 16_fields);
  clk_clear FAIL new: REF_OUT2N In3 3.3 mm within 0.50 (0.35) of SNS_SCL In3 (f3 PASS); analog_ref 10 of 11 (9 of 10);
  fast_return 32/119 (32/110: same count); power_vias 74 (70), power_vias_dc 5 left (5); pdn 12/50 (12); cavity 0 (0);
  dc PASS: +3V3_RF 0.394 % U203 (0.628), +3V3_PLL 0.551 (0.558), +2V5_CML 0.100, +3V3 1.414, +5V 1.830; P2f 2.95 (2.95);
  in2 1 FAIL (G1_D, as f3); sheet FAIL (as f3); edge_stitch/fence/shunt_gnd as f3.  dup_items: 0 co-located vias, 23
  doubled tracks (as f3).
08:17 coordinator: g2f is 9f's best finish yet but for the opens.  clk_clear (REF_OUT2N/SNS_SCL In3): spread_fast
  --mode clock (2c8d68a; default mode unchanged, not a finish step) finds it on g2f but can't move it (SNS_SCL in an In3
  bus at 0.4-0.5 pitch, SPI_SCK 0.35 beyond; REF_OUT2N fast, not moved).  Routing fix: if g3's finish shows it, check
  the run log for SNS_SCL's halo fallback ("walled with the halo") or a repair pass laying it; then a closure step ripping
  SNS_SCL with HALO=1.  On g3's finished board run: spread_fast.py BOARD OUT --mode clock --layers F.Cu,In2.Cu,In3.Cu,B.Cu.
09:33 g3 ended, both seeds the same copper (10362 tracks, 2708 vias; the seed had no effect): KiCad 4 nets / 8 links:
  GND 4, SPI_MOSI 1, SNS_SCL 1, Net-(U416-AIN3) 2.  CLOSED: DET_CLK (first route on 9f), FF_NTC_A_N, CPout, CML_SNS_B.
  First pass: SPI_MOSI from U102.17 (as g2/rt1), U416-AIN3 from U416.4 (In3 pocket (32.1,70.2)-(43.8,88.7)), DET_A from
  R457.1 (45 cells, closed by the repair), SNS_SCL from U416.14/15 (In3 (32.1,62.8)-(43.8,88.7)).  Rails whole.
  Non-GND links: g1s205 4 (CPout 2, CML_SNS_B, DET_CLK), g2s208 5, g3 4.  Finish rehearsal a23f_g3f_s210 started.
09:34 g3's opens, read: SPI_MOSI: U102.17's F escape (g1: via (44.38,80.25) -> B (44.5,80.4)...(45.5,82.9)-(45.0,83.4))
  lost its B leg to CPout's rows (met at (45.0,83.4)); in g3 SPI_SCK (EARLY, first) re-routed beside it (via (44.4,80.9),
  F (43.63,80.75)-(44.4,80.9)).  SNS_SCL: g1's In3 bus y 74.7 x 29-36.9 is DET_CLK's new In3 row (29.9-31.8, 74.6) + diag.
  U416-AIN3: g1's In3 (35.2,78.1)-(32.9,80.4) crosses DET_CLK's In3 x 34.7.  rows: SNS_SCL 14 % (rows_meet 17 nets incl.
  DET_CLK) and SPI_MOSI 11 % (5 nets incl. DET_CLK): both soft.  SPI_SCK, U416-AIN3 unplanned.
  rt2 (PGID 914821): rework trial on g3s210 for the four, negotiated, halo.
09:35 coordinator: g4 approved if rt2 closes all four: from g3s210 rip SNS_SCL, SPI_MOSI (soft), SPI_SCK, U416-AIN3;
  HALO=1, RV_KEEP_PLANNED=1, DET_CLK unripped; two runs by EARLY order (SPI_MOSI,SPI_SCK / SPI_SCK,SPI_MOSI), not seeds
  (zt14e/f identical on seeds too).  zt15 (zt12b, gen_zt_tx6) likely hits the same SNS_SCL/U416-AIN3 walls; the
  coordinator follows rt2's recipe there.
09:5x coordinator (change of approach, from the owner's "progress or spinning our wheels?"): neither line's open count
  has fallen; each step closes targets and breaks neighbours in the pocket x 26-48, y 62-100.  After rt2/g4: (1) one joint
  plan-point trial on g10.4 for every net open or displaced there since g1, negotiated together, rails as planned; (2) if
  all close with rails whole, freeze g10.5 (pocket rows only) + plan test; (3) one rework per line ripping the whole list
  with g10.5's rows hard (zt takes the same rows); (4) if not, report which nets fail and where (next lever: parts in the
  pocket 1-2 mm west; x 20-30 at y 80-100 carries ~half the copper of x 30-50).  Launch line to the coordinator first.
10:05 joint trial a23f_pk1 prepared, NOT started (sent to the coordinator for the word): build/rc3/a23/pk1_launch.sh.
  gen_pk1 = gen_g104 (code md5-identical) + plan 951fb66f635f = g10.4 cut by cut_box.py --box 26,62,48,100 (log
  gen_pk1/CUT.log): whole DET_CLK, FF_NTC_A_N, CPout, U201-R_N (own box 16,61,27,69); in-box CML_SNS_A 23->7, DET_A 27->15,
  PLL_CSB 17->3, PLL_SYSREFREQ 73->49, SNS_SCL 164->140, SNS_SDA 164->149, SPI_MOSI 37->27.  CML_SNS_B listed, not cut (no
  rows in the box).  20 nets: the coordinator's 19 + REF_SQIN_N (open on g2s207, pads U101.4/C102.1/R144.2 in the box).
  build/rc3/a23/pocket_nets.txt: every net with pads or plan rows in the box (planned rows of others left as g10.4).
10:05 coordinator: go on pk1 as written (REF_SQIN_N right; REFBUF_SEL/PLL_MUXOUT/SNS_CML left alone right).
  Net-(C509-Pad2): must close in the trial, not frozen: freeze only rows inside 26,62,48,100 (none if none).  zt rips
  it in the pocket rework like any unplanned net.  pk1 launched, PGID 923236.
10:07 rt2 ended (rework trial on g3s210: SPI_MOSI, SPI_SCK, U416-AIN3, SNS_SCL, negotiated, halo): SPI_MOSI, SPI_SCK,
  U416-AIN3 whole; SNS_SCL 3 pieces (U514.2 364 steps, U416.14/15 9682 steps walled; In3 pocket (32.1,62.8)-(43.8,88.7);
  49 of 7442 via spots free; walls GND planned vias x35, DET_CLK x18, +3V3_RF x16, PLL_SYSREFREQ x7, SNS_SDA x6).
  Negotiation 12 rounds, 1 -> 2 in pieces, undone.  Import meets: +3V3_RF/SNS_SCL (39.3,75.4) B; CML_SNS_A/U416-AIN3
  (32.5,75.5) F.  g4 NOT launched (needed all four).  Reported.
12:23 pk1 ended (PGID 923236; 10:05-12:23, fan-outs 2283 s): first pass 16/20 whole (CPout, PLL_CSB, SPI_MOSI,
  REF_SQIN_N in pieces); negotiation 12 rounds 4 -> 1 in pieces, kept (overlap 1048 -> 138 cells; 6 still overlapping).
  OPEN: PLL_CSB (R420.2 (45.31,74.90) F walled: DET_CLK x4, SNS_CML planned In3 x4).  Rails in pieces: +3V3, +3V3_RF,
  Net-(R544-Pad2) (the plan-point trial's copper is laid before the rails).  Versus pb29 (track-only islands,
  scratchpad rail_islands.py/linkpath.py): +3V3 U108.5/C140.1 cut off (pb29 link U108.5 -> via (35.2,79.7) -> F to
  (30.6,77.4) -> In2 to (24.4,73.2) -> U414.5; taken by CML_SNS_A F (32.1,77.0)-(33.3,78.2)); +3V3_RF U712.6/C735.1 cut
  off by FF_NTC_A_P outside the box (17-19,65-73), and pb29's 0.8 mm F trunk (26-36, 72-75) gone; R544 by FF_NTC_A_N's
  outside excursion (x 8-16, y 45-58 B), as dc3/dc4.  Reported with the proposal pk2a (not started, waiting for the word):
  gen_pk2a 3630bf62c699 = gen_pk1's plan + pb29's own +3V3 (63, early entry) / +3V3_RF (184, plan entry) copper in the
  pocket pinned (build/rc3/a23/pins_pb29_pocket.json); PLL_CSB first; DRONECHIRP_NEG_ROUNDS=24.  build/rc3/a23/pk2a_launch.sh.
  Freeze tool ready: build/rc3/a23/make_g105.py (pocket rows only; --skip for C509).
12:2x rt2 pruned.  g3f still running (PGID 913134).
12:32 coordinator: go on pk2a; pass rule accepted (all 20 whole, no in-pocket rail in pieces; out-of-box rail breaks
  don't count, but g10.5's plan test must show every rail whole).  On a pass: freeze g10.5 (C509 not frozen), plan test
  WITH the pll step, report rails + dc for +3V3_RF/+3V3_PLL; then the 9f rework ripping all 20 (one launch).  On a fail
  in the pocket: walled pads and walls; if SNS_CML's In3 rows are the only wall at R420.2, say so (adding SNS_CML to the
  list comes before part moves).  zt reworks held (zt15 4 links vs zt12b 3).
12:32 pk2a launched, PGID 954386.
13:11 g3f ended (a23f_g3f_s210, 13:09; finish 2d3072137c40 + 17_clock spread --mode clock + gates_clock): pieces 4/6
  (GND 2, SPI_MOSI 1, SNS_SCL 1, U416-AIN3 2; DET_CLK and FF_NTC_A_N stay closed); DRC 0 + 6 unconnected; checks 7 FAIL;
  fast_return 32/119; power_vias 74, pvdc 5 left; pdn 11/50; cavity 0; P2f 2.94; dc PASS: +3V3_RF 0.395 % (U107; under
  0.80: the boxed widen's box stays), +3V3_PLL 0.546, +2V5_CML 0.101, +3V3 1.415, +5V 1.830; fast_nb PASS; clk_clear FAIL
  REF_OUT2N/SNS_SCL In3 3.3 mm at 0.35 (SNS_SCL router copper (28.4-33.0, 134.4) beside REF_OUT2N y 134.9; no halo
  fallback in g3s210's log; clock spread 0 of 1 moved: +1 clearance, undone).  SNS_SCL is in the pocket rework's list.
13:19 pk2a ended 13:11 (PGID 954386): 19/20 (U416-AIN3 open between U416.4 and C438/R457, walled by CML_SNS_A and
  FF_NTC_A_N); +3V3, +3V3_RF, R544 whole; ISNS_GNSS in pieces (outside, U901/R901 (40-42,49-51) - U411.2); 15 planned rows
  refused (pb29/pk1 0): the early +3V3 pins moved GND / +2V5_CML copper laid before the slow rows.  Reported.
13:19 coordinator rulings: halo fix as opt-in DRONECHIRP_HALO_SPAN=1 in gen/routing.py (span test + grow box on re-search
  at most twice; fallback print always), .new + mv, tell agent 24; unit tests + byte-identical with it unset.  REF_OUT2N
  in the next trial.  pk3: lay_slow "net" field (gen/routes.py + pk3's copy; test identical on gen_g104's plan, patched
  vs unpatched, to the rails); "+3V3 pocket" (net +3V3) at plan stage, +3V3's early entry as before; REF_OUT2N in;
  order U416-AIN3, PLL_CSB, rest; pass = 21 whole, no in-pocket rail in pieces, 0 refused; clk_clear on pk3's board before
  freezing.  Halo fix while pk3 runs.
13:19 ls test launched: a23f_lsA (gen_g104) PGID 981909, a23f_lsB (gen_lsB = gen_g104 + build/rc3/a23/patch_lsnet.py) PGID 982811.
13:25 halo fix drafted: build/rc3/a23/patch_halospan.py (main gen/routing.py 4fc9ab71672f -> not installed yet).  Unit tests
  build/rc3/a23/halo_test.py (router.Grid, 50 mm grid): case 1 span (clock first end outside the box): unset 0.350 mm,
  set 0.750 PASS; case 2 growth (detour 18 mm out of the box beside a clock): unset 0.250, set 0.750 PASS (first draft
  failed case 2: an empty first halo [] skipped the growth; fixed to "halo is not None").  Main unpatched: both cases
  unchanged by the flag (as expected).  Identity rework trial a23f_hsA/hsB (main code +- patch, zt12b's board, 9e, SNS_SCL
  + REF_OUT2N, HALO=1, HALO_SPAN unset) running.  The patch does not apply to the 9f copies' older halo block (no TX/POD).
  pk3 prepared (build/rc3/a23/pk3_launch.sh, gen_pk3 plan ed26d2bd458e, routes.py a727769da229 = g104 + lsnet patch),
  waiting for the ls test.
13:30 coordinator's answers (13:2x): halo fallback reading accepted, plus the line "halo: NET left its box; the grown halo walled; kept the first path" -> patch_halospan.py prints it (box, grown box appended); halo_test.py case 3 (roof WALL at y 39.6) PASS with cases 1, 2 (hgen2 = main gen + patch, routing 5395cf7e310c; differs from gen_hsB's e62b9f955504 only in that print at 810-812, inside the HALO_SPAN-only loop). REF_OUT2P not needed (REF_OUT2N is U105's threshold since rev 6; its clock class in the halo list and clk_clear stale, coordinator rules after pk3). +3V3_RF pocket entry accepted. Item 4: main routing.py vs 9f copy = HALO_TX + HALO_POD opt-ins only (equivalent with them unset; router.py, negotiate.py identical) -> the pocket rework's gen copy takes main's routing.py. Replied.
13:44 halo identity PASS: a23f_hsA vs hsB trial_rework 13334 items md5 bc1a80cbd7af both (TRIAL SNS_SCL whole 1 item, REF_OUT2N whole 28). hsB printed the new fallback line twice: Net-(U104-OUT0_N) walled with the halo (box (41.2,61.9)-(66.4,82.3)). Installed 13:43: gen/routing.py 4fc9ab71672f -> 5395cf7e310c (.new + mv; = hgen2's tested copy; old kept as build/rc3/a23/routing_pre_halospan.py); halo_test.py on gen/: 3 PASS. Agent 24 told. Coordinator's run check (13:3x): rt_test.sh = rework trial on g3s210 (rip SNS_SCL,REF_OUT2N, HALO=1, new flags unset), gen_rtA (g3s210's gen, routing d6ee864c6f83) vs gen_rtB (same + main routing 5395cf7e310c); must be byte-identical before the pocket rework launches (not before pk3). Launched 13:44.
13:44 agent 24: r10_gen copies take the new halo block (box=None, self.halo_box), HALO_SPAN unset, their _route_net is the base gen's; f9_t/f9_g built before 13:43 have the old block (no effect on the pairs gate).
13:45 lay_slow net-field identity PASS: a23f_lsA (gen_g104, routes f0fb52cf5b50) vs lsB (gen_lsB, a727769da229): rails.kicad_pcb 10671 items md5 ff531d3b5c20 both (= pb29's), lay_slow lines identical (early 148, local 120, plan 2827, all 0 refused), rails in pieces none. Installed 13:45: gen/routes.py 50cbfbf3d7db -> acf558d4156e (.new + mv, = the dry run; old kept as build/rc3/a23/routes_pre_lsnet.py). pk3 launched 13:45, PGID 999062.
14:02 9f-vs-main routing.py identity PASS (the coordinator's run check before the pocket rework): a23f_rtA (g3s210 gen, routing d6ee864c6f83) vs rtB (main 5395cf7e310c), HALO=1, TX/POD/SPAN unset, rip+trial SNS_SCL,REF_OUT2N on g3s210: trial_rework 12884 items md5 e01d57bbcc1d both (SNS_SCL whole 1 item, REF_OUT2N whole 23). rtB's new print: U104-OUT0_N (x2) and U104-OUT1_N (x3) walled with the halo in the local-nets step (after lay_slow local), routed without it - in every build, silent before. The pocket rework may use main's routing.py with HALO_SPAN=1.
14:45 pk3 ended 14:40 (PGID 999062). 21/21 whole (first pass then 24 rounds, 2 -> 0 in pieces, kept; U416-AIN3 and CML_SNS_A overlapped to the end, the legalising pass rerouted the worse one whole); PLL_CSB whole. Refused 2 (both pin vias, both exactly 0.15 mm edge-to-edge: +3V3 pocket via (27.8,71.4) vs SNS_SCL via (27.8,72.0); +3V3_RF pocket via (37.2,77.9) vs GND via (36.6,77.9)); the rails router laid both vias at those spots after. lay_slow plan stage 2891 laid. Rails in pieces: +3V3_RF, ISNS_GNSS (ISNS_GNSS outside, as pk2a). KiCad refilled (kicad_pieces): +3V3_RF 1 link (51.8,75.9) F track <-> (47.5,82.1) via; +2V5_CML (75.5,76.8) = pb29 baseline. Cause: pb29's In2 0.8 link (48.3,82.1)-(49.7,83.5)-(49.7,86.6)-(48.9,87.0)-(47.7,88.2), 0.3-1.7 mm east of the box (not pinned), taken by DET_CLK's trial run In2 y 85.6 x 46.6-55.1 and SPI_MOSI via (48.3,84.8) (+ new GND vias). => FAIL: the pocket's pinned +3V3_RF copper is the cut-off piece. clk_clear on rails 0 FAIL (2 stretches, = pb29). FF_NTC_A_N's trial copper also runs x 6.8-14, y 56-74 over pb29's U712 +3V3_RF corridor (KiCad joins U712 through the zone). Prepared, NOT launched: gen_pk3b (pins box+2 mm 24,60,50,102 from pins_pb29_pocket_m2.json: +3V3 95, +3V3_RF 239, less the 2 exact-clearance vias; plan 7bab622193dc), pk3b_launch.sh. Reported; waiting for the ruling.
14:46 coordinator: go on pk3b as written (pins 24,60,50,102, the 2 vias left out; freeze rows inside 26,62,48,100; pass = 21 whole, no in-pocket rail in pieces incl. the +2 mm band, 0 refused, clk_clear level with pb29 (0 FAIL, 2 stretches)). If the wider pins cost DET_CLK or SPI_MOSI: report where, don't widen (coordinator picks a part move or an In2 re-plan of that +3V3_RF link). g10.5 keeps the two pocket rail entries; its README notes them as pinned from pb29 (box 24,60,50,102). pk3b launched 14:46, PGID 1023921.
FINDING (record only; the coordinator rules if it bites a frozen plan): lay_slow refuses a via at exactly 0.15 mm edge to edge (0.6 mm centres, d 0.45) where the router accepts it. pk3: +3V3 via (27.80, 71.40) refused by SNS_SCL via (27.80, 72.00); +3V3_RF via (37.20, 77.90) refused by GND via (36.60, 77.90); the rails router then laid both at those spots.
14:48 ready for pk3b's pass: build/rc3/a23/make_gen_g105.sh (gen_g105 from gen_pk3b + pk3b's trial.json via make_g105.py, new --last keeps "+3V3 pocket,+3V3_RF pocket" at the very end so a pin, not a frozen trial row, takes any exact-clearance refusal; _cuts note; README_g105.txt with the pinned-from-pb29 note and box) - dry-run on pk3's dump OK (scratch). pb30_chain.sh header updated (env as pb29: REV + STOP_AFTER_RAILS; then plan_gates.sh, pll_test.sh). Rework note for later: rework.sh's REWORK_ROWS takes plan keys that are ripped, so the "... pocket" keys are never relaid in a rework; SRC's own in-pocket rails (g3s210's, not pb29's) meet g10.5's frozen rows -> the import leaves out conflicting imported items and the router rejoins them; raise it before the rework.
15:50 pk3b ended 15:45 (PGID 1023921): 21/21 whole (first pass SPI_MOSI, REF_SQIN_N 2 pieces; negotiation 24 rounds 2 -> 0, kept). Refused 1: +3V3_RF pocket via (49.90, 81.20) vs FF_NTC_B_P via (50.50, 81.20), exactly 0.15 mm (3rd instance); the rails router laid it. Rails in pieces (router): +3V3_RF, ISNS_GNSS. clk_clear 0 FAIL (2 stretches, = pb29).
CORRECTION (frame error): kicad_pieces prints KiCad coordinates; board = KiCad - (30, 15) (checked: U411.2 printed (50.14, 32.33) = board (20.1, 17.3)). pk3's and pk3b's +3V3_RF link (51.8,75.9)-(47.5,82.1) is board (21.8,60.9)-(17.5,67.1): U712's piece (U712.6, C735.1, 20 items, (16.5-17.5, 67.1-69.9)) - OUT of the box, cut off by FF_NTC_A_N's trial copper on pb29's U712 corridor (x 6.8-14, y 56-74, F and In2) (+5V In2 at (14-16, 56.2)). NOT the pocket's east edge: my pk3 report's DET_CLK / SPI_MOSI cause was wrong (that In2 run was missing in pk3 but KiCad joins that copper through the zone). ISNS_GNSS's link: U411.2 (20.1,17.3) - C902.1 (40.2,50.2), out of the box. +2V5_CML's KiCad link (75.5,76.8) = board (45.5,61.8) is in pb29 too (router: ok). So by the rule pk3 failed only on its 2 exact-clearance pin vias and pk3b only on 1; lay_slow skips a refused row with no other effect (routes.py: refused -> continue), so pk3b = the plan without (49.9,81.2). lay_slow's via test is VIA/2 + CLEAR with no tolerance; lines use w/2 + 0.1499. make_gen_g105.sh now drops (49.9,81.2) from "+3V3_RF pocket" (238 rows); dry run on pk3b's dump OK (plan 48ef9d5b58b7 in scratch). Waiting for the coordinator before freezing.
15:51 NOTE FOR READERS: tools/rc3/kicad_pieces.py prints KiCad coordinates; the board (router) frame is KiCad - (30, 15). (My pk3 report misread its +3V3_RF link as board coordinates.)
15:51 coordinator: pk3b accepted as the pass; the refused pin (49.9,81.2) is not a waiver (a pin copied from pb29, legal by DRC and the router; dropped by construction, as the other two). lay_slow via test: 3rd instance recorded above ((49.90,81.20) +3V3_RF pin vs FF_NTC_B_P via (50.50,81.20)); via test VIA/2 + CLEAR without tolerance vs lines w/2 + 0.1499; coordinator rules after pb30. pb30 bars: every rail whole (router), ISNS_GNSS whole, 0 refused, dc +3V3_RF <= 0.90 % (plan stage; finished 0.80 %), +3V3_PLL <= 1 %, clk_clear level with pb29, plan_gates level with pb29. If U712's piece is open on pb30: pin pb29's U712 link as a third entry "+3V3_RF u712" and re-run pb30 (pre-approved; report). After pb30 passes: send the rework plan (SRC's own in-pocket +3V3/+3V3_RF vs g10.5's frozen rows and pins: rip, keep or relay) before any launch.
15:51 gen_g105 built (make_gen_g105.sh): plan 48ef9d5b58b7, routes a727769da229, routing d6ee864c6f83, README_g105.txt, MAKE.log. pb30 launched 15:51, PGID 1061795.
15:55 ready if pb30 leaves U712 open: make_gen_g105b.sh (gen_g105b = g10.5 + "+3V3_RF u712": pb29's strict U712.6 -> R135.1 link, 49 tracks + 7 vias, less 16 already planned = 40 rows, box (6.8,42.5)-(27.3,74.2), build/rc3/a23/pins_pb29_u712.json; writes pb31_chain.sh). Rework-plan groundwork: g3s210's in-pocket rails differ from pb29's (box+2: +3V3 78 pb29-only / 76 g3-only items; +3V3_RF 190 / 134). rw_meet (scratch, geometric, SRC items of non-ripped nets vs the new copper): rows only 150 items of 24 nets (+3V3 19 (17 in box+2), +3V3_RF 19 (12), THERM_N 16, D403-A 16, PLL_SYNC 11, REFBUF_SEL 11, ...); rows + pins 183 of 30 nets (adds LOOP0_P 2, +2V5_CML 4, REF_FILTA 7, ...). The rework import keeps items before plan_end and REWORK_ROWS (rework_keep) as new copper; srcs meeting them are left out; lay_slow(only) matches the entry's net (nm), so relaying "+3V3 pocket" by key needs a one-line change (and relaying by net "+3V3" would relay the early entry too). Main routes.py has the RV patch; a rework copy = gen_g105 + RV hunk + main routing.py.
16:50 pb30 (g10.5 plan test) PASSES the coordinator's bars: rails in pieces none (router); KiCad refilled: only +2V5_CML's pb29-baseline link; ISNS_GNSS whole; U712 joined (no u712 pin needed); refused 0 (early 148, local 120, plan 3267); pll_test: +3V3_RF 0.694 % (pb29 0.764), +3V3_PLL 0.708 % (= pb29), +2V5_CML 0.123 %; before the pll step +3V3_RF 0.827 / +3V3_PLL 1.139 (pb29 0.839 / 1.138); clk_clear 0 FAIL (2 stretches, = pb29); plan_gates: same verdicts as pb29 (gates_planned 6/9 FAIL, checks 10 FAIL, heater_tj PASS, thermal P2f 2.85 PASS; pdn 17/50 and cavity 4 flagged both). Differences: DRC holes_co_located 45 vs 10 and hole_to_hole 3 vs 2 (the new one: two +3V3_RF vias at (49.25,74.00)) = the pins doubling the build's own copper (36 vias, 140 tracks on pb30; tidy removes duplicates in the full flow); unconnected 204 vs 198 (signal nets between frozen rows: SNS_SCL +2, PLL_SYSREFREQ +2, CML_SNS_A, PLL_CE, SPI_MOSI, VTUNE_MON +1; GND, REF_OUT2N, REF_SQIN_N -1); power_vias 213 vs 193; fast_return 53/120 vs 52/119.
16:50 rework groundwork: gen_rw105 = gen_g105 + g3s210's RV hunk (routes 81e89dbcbd1e) + main routing.py 5395cf7e310c. rework.sh caps a step at 15 nets (D9; MAX_NETS=N is the coordinator's allowance); the dry run uses MAX_NETS=21 per the coordinator's one-launch plan. a23f_rwdA launched 16:50 (PGID 1079102).
16:50 copied g10.5's plan to build/rc3/rc3_slow_g105.json (48ef9d5b58b7) for the coordinator's commit; MAX_NETS=21 confirmed for the real pocket rework (D9 lifted for this one launch: the 21 nets trialled jointly, rows hard) - goes in its INPUTS.txt; duplicates: leave g10.5, check holes_co_located / hole_to_hole on the rework's finished board
17:13 a23f_rwdA (import dry run, keep; ended 17:09): 713 plan rows relaid (21 nets), 0 refused; import: 6548 router items back, 26 nets met + 16 exact-test items; left out of g3s210 (scratch leftout.py, SRC vs imported.kicad_pcb): 171 items of 27 nets, 88 in box+2 / 83 outside. +3V3 21 (19 in box+2), +3V3_RF 19 (14). FAST: SQ_N 7 (B.Cu stubs (38.6-40.3, 87.15-87.6) <- CPout's frozen B.Cu row (37.9,86.9)-(41.7,86.9), 0.075 mm), REF_OUT2P 5 (In2 y 90.2-90.8, x 23.9-41.2 <- REF_OUT2N's frozen In2 rows, overlapping), Net-(U103-CLK_N) 2 (F.Cu jog (41.1-41.5, 73.7-74.0) <- DET_CLK's frozen via (41.5,73.4), 0.013 mm). None is a routed pair or lane. => any g3s210 rework with g10.5's rows hard displaces 3 fast nets, whatever the rails. Relay estimate (rows_meet of the pins on imported.kicad_pcb): +62 items: +3V3 pins: +3V3_RF 7, LOOP0_P 2 (FAST, In3 (30.6,68.0)), VbiasVARAC 1, VIO 1; +3V3_RF pins: R532-Pad2 14, REF_FILTA 10, +2V5_CML 7, VIO 5, REFBUF_SEL 5, D402-K 4, U501D-- 3, THERM_N 3. Plan sent: keep the rails; for the fast nets, a small plan trial of REF_OUT2P, SQ_N, U103-CLK_N on g10.5 (g10.6), then the rework of 24.
17:14 coordinator: go on pk4. Rails: keep g3s210's (no code change; rework gates: every rail whole, +3V3_RF <= 0.80 % finished, +3V3_PLL <= 1 %). pk4 bar: the 3 whole, 0 refused, no rail in pieces in the pocket or band, clk_clear level with pb29; REF_OUT2P beside REF_OUT2N is good (U105's reference and threshold), don't fight it; if one can't close, report where/what walls, no unfreezing of the 21 without a ruling. On a pass: g10.6 = 3 nets' rows inside 26,62,48,100; pb31 vs pb30's bars; copy to build/rc3/rc3_slow_g106.json + md5. Then the rework: MAX_NETS=24 confirmed (21 + 3, every row hard, keep g3s210's rails, gen_rw105 settings with HALO_SPAN=1); first an import dry run - no fast net as the dropped side ("X meets Y", X fast); 0 -> launch without asking, send PGID + the meets list; any -> stop and report. Then the finish rehearsal on the rework's best board (as g3f's), checking holes_co_located / hole_to_hole after tidy. pk4 launched 17:14, PGID 1084840.

## 17:50 2026-12-12 -- pk4 passed; g10.6 built; pb31 launched
- pk4 (a23f_pk4, PGID 1084840, 17:14-17:48): g10.5 in pk3b's environment, NETS U103-CLK_N, SQ_N, REF_OUT2P with the 21 nets' rows hard.
  lay_slow early 148 / local 120 / plan 3267, 0 refused.  TRIAL Net-(U103-CLK_N) whole, 0 laid; SQ_N whole, 0 laid (both
  whole on the plan's own copper); REF_OUT2P whole, 18 laid (B, F, In2).  Rails in pieces: none (router).  KiCad refilled:
  only +2V5_CML's pb29-baseline link (78.4,78.3).  clk_clear 0 FAIL, 2 switching stretches, same list as pb30 (P2C_CLK_P vs
  HEAT1_I, REF_OUT2N vs Q504-G listed, not gated).  Pass.
- g10.6 (build/rc3/a23/make_gen_g106.sh, gen_g106): + entry REF_OUT2P (plan stage), 9 of its 18 trial rows inside 26,62,48,100
  (F 43.3,88.4 -> via 42.3,91.5 -> In2 y 91.5..92.2 west to x 24.2; REF_OUT2N's In2 rows at y 90.2..90.8, parallel).  No rows
  for U103-CLK_N / SQ_N (0 trial items).  Pocket rail entries stay last.  Plan 4533453c1943.  README_g106.txt corrected.
- pb31 (PGID 1091875, 17:49) = g10.6 plan test, pb30's bars; chain build/rc3/a23/pb31_chain.sh.
- 18:11 a23f_rwdB (24-net import dry run, gen_rw106, rwd_test2.sh; MAX_NETS=24): lay_slow early 148 / local 120, lanes 10,
  0 refused; 722 planned items relaid (rwdA 713 + REF_OUT2P's 9), 0 refused; 8 items left out by the exact test (rwdA 16);
  6499 router items put back, 5267 planned matched.  Meets list (build/rc3/a23/rwdB_meets.txt): 24 nets, 0 fast as the
  dropped side.  The three fast nets of rwdA are ripped now; new: Net-(D402-K) meets REF_OUT2P at (32.6,92.1) In2 (3 items,
  slow).  leftout.py (rwdB_leftout.txt): 160 items of 25 nets (rwdA 171 / 27); +3V3 21 (19 in box+2), +3V3_RF 19 (14),
  +3V3_PLL 1; the only FAST line, Net-(U301-D) 1 at (67.5,59.9), is SRC's duplicated segment (4 items both boards), not a drop.
- The rework (build/rc3/a23/rw106_launch.sh, a23f_rw106) waits for pb31's pass (the coordinator: "after pb31 passes").

## 18:46 2026-12-12 -- pb31 passed; g10.6 is 9f's plan; the pocket rework a23f_rw106 launched
- pb31 (PGID 1091875, 17:49-18:19; chain done 18:44): rails in pieces none (router); KiCad refilled on rails, ISNS_GNSS,
  VIO, +2V8_GNSS and the 3 fast nets: identical to pb30 (+2V5_CML baseline link; VIO 6 links, as pb30; REF_OUT2P 1, a
  signal between frozen rows, as pb30).  ISNS_GNSS whole.  lay_slow 148 / 120 / 3276 (pb30 3267 + 9), 0 refused.
  dc at the plan stage +3V3_RF 0.827 %, +3V3_PLL 1.139 % (both = pb30); pll_test +3V3_RF 0.693 %, +3V3_PLL 0.702 %,
  +2V5_CML 0.123 %.  clk_clear 0 FAIL, 2 stretches (= pb30).  plan_gates: every verdict = pb30's; diffs only in the
  last digits, pi_extract +7 tracks +1 via, fast_return 54/121 vs 53/120 (REF_OUT2P's new via (42.3,91.5) has no ground
  via within 1.0 mm at the plan stage).  Pass.  build/rc3/rc3_slow_g106.json 4533453c1943 (for the coordinator's commit).
- a23f_rw106 (PGID 1105195, 18:46): build/rc3/a23/rw106_launch.sh.  INPUTS.txt holds MAX_NETS=24 and the reason.
  Next: the finish rehearsal on its board as g3f's (build/rc3/a23/g3_finish.sh a23f_rw106 a23f_rw106f), then
  holes_co_located / hole_to_hole after tidy, rails whole, +3V3_RF <= 0.80 %, +3V3_PLL <= 1 %.
- 18:48 the coordinator: the finish rehearsal on rw106 uses FIX_PLAN=pb31's rails (not pb28).  Checked first (fixplan_cmp.py
  on rwdB's import): kelvin_fix's +2V5_CML plan copper near U201.12 / U301.12 identical in pb28 and pb31; fix_vias' planned
  tag in the pocket: signals 850 trk / 119 via (pb31) vs 650 / 88 (pb28); rails 125 / 45 vs 136 / 46.  No reason for pb28:
  reported, switched.  g2_finish.sh takes FIX_PLAN from the environment (default pb28); build/rc3/a23/rw106_finish.sh
  exports pb31's and writes build/rc3/finish/a23f_rw106f/INPUTS.txt, then g3_finish.sh unchanged.

## 20:45 2026-12-12 -- the owner's core budget (20:35, via the coordinator): 10 single-core jobs, nice 19, cores_ok.sh first
- rw106 reniced 15 -> 19 (renice -g 1105195).  Its first pass left 11 nets in pieces (mostly the slow neighbours whose SRC
  items met the new rows: HEAT1_I, Net-(C122-Pad1), TP_REF_SQ, Net-(C515-Pad1), Net-(U102-VregIN), FF_NTC_A_P, PLL_SYNC,
  REFBUF_SEL, FF_EN_A, S_RX_SEL walled in); the repair, wider repair and further repair undid every attempt (11 -> 11).
- g6 seed campaign (build/rc3/a23/g6_seeds.sh): full routes on g10.6, seeds 221-226, a23f_g6s221..226, GEN=gen_rw106 (g10.6's
  plan; main's routing.py for HALO_SPAN), rw106's opt-ins, nice 19, cores_ok 1 before each.  PGIDs in a23f_pgids.txt.
- a23f_rw106b (PGID 1137266, build/rc3/a23/rw106b_launch.sh): rw106's 24 nets / rows + DRONECHIRP_REWORK_BOX
  "24,60,50,102;50,58,66,76" (the regional rip of plain signal nets' router items) + the stuck nets in DRONECHIRP_EARLY.
- build/rc3/a23/rw106_chain.sh (shell bpa63630s): when rw106 ends, cores_ok 1, then nice 19 rw106_finish.sh.
- Slots: rw106, 6 seeds, rw106b = 8; 2 kept for finishes (rw106's, then the best seed's).
- build/rc3/a23/conv_row.py LINE LABEL STAGE SRC NOTE [--append]: a convergence.tsv row from a run.log or a gates.txt.
- 20:47 the coordinator: rw106's finish cancelled (rw106_chain.sh stopped, task bpa63630s; no finish dir made).  rw106 left
  running: its negotiation step (NEGOTIATE=1) still follows the repairs and can change the count.  convergence.tsv row added
  (route, 11).  The holes_co_located / hole_to_hole-after-tidy check goes to the first good g10.6 board instead.
- a23f_rw106c (PGID 1140037, 20:47, build/rc3/a23/rw106c_launch.sh): MAX_NETS=31 (the coordinator, one launch): rw106's 24 +
  HEAT1_I, Net-(C122-Pad1), Net-(C515-Pad1), Net-(U102-VregIN), PLL_SYNC, REFBUF_SEL, FF_EN_A.  REFBUF_SEL (13), FF_EN_A
  (19) and HEAT1_I (65) have plan rows: relaid hard.  Watch its import: stop it if a fast net is X in "X meets Y".
- Slots now: rw106, rw106b, rw106c, 6 seeds = 9 of 10.
- 21:08 rw106b's import: 24 nets met, none fast as X (passes the rw106 condition); box rip: 115 router items of 31 signal nets left out.
- 21:12 rw106c's import: 19 nets met, none fast as X (passes).

## 21:2x 2026-12-12 -- the coordinator (21:04, owner: placement in the pocket open): a move list for the walled pads
- No helper (a fork can't fork).  Analysis serial in the 10th slot (flock scratchpad/mv/slot10.lock), nice 19.
- Tools: build/rc3/a23/escape.py (pi JSON; walls or path; --search auto: parts <= 8 pads, no fast part, 0.10-1.00 mm x 8
  directions + turns; VIAS=1 nudges nearby vias <= 0.5 mm; ZONES=1 for a filled board; PIECES=1 lists a net's pieces);
  build/rc3/a23/move_check.py (plan board pi JSON, crtyd_export.py's courtyards build/rc3/a23/moves/crtyd_9f.json, plan;
  courtyard / copper (planned or not) / anchored rows / nearest fast).  Geometry JSONs in scratchpad/mv/.
- Runs: build/rc3/a23/moves/run_all.sh (rw106 / pb31 / g3s210 cases) and run_g6.sh (the full runs' walled pads) -> logs
  and per-case JSON/PNG in build/rc3/a23/moves/.
- g6 first passes: s221 19, s222 16 in pieces before the repair (c19 s4: 19 -> 11/12).
- R537.2 (C515-Pad1) walled at the plan stage by planned vias (REF_FILTA (37.8,95.6), PLL_CE, +3V3_RF pocket pins
  (38.4,96.1), REF_MON_AC); no part move <= 1 mm opens it; REF_FILTA's via +0.5 mm east opens a spot but hits planned rows.

## 21:5x-22:30 2026-12-12 -- sealed gate installed; g10.7 (plan edits + planned escapes); pb32
- 21:4x the coordinator: sealed gate into plan_gates; plan-sealed fixes by plan-row edits; planned escapes for the 17
  router-walled pads + a gate mode; g10.7 -> pb32 -> seed campaign; g6 seeds to their ends.
- Model change: no via on or touching any pad, own net included (gen/routing.py's rule).  pb31 strict 5 sealed (R537.2,
  R538.1, U302.2, C122.1, R439.2); pb29 5.  541c11e (the coordinator) installed plan_gates.sh 585186f10493,
  sealed_gate.sh c4dd27c3a1e5, sealed_pads.py 1f55e9188d0e; shown on pb31sg/pb29sg (symlinks, removed): both FAIL, the other
  gate lines identical.
- build/rc3/a23/replan.py PLAN_PI_JSON SPEC OUT [--png] [--plan PLAN]: a Dijkstra router for plan-row edits under the strict
  model (remove / moves / rip boxes; routes to a pad, any piece, "free" (stub + via whose free space runs 3 mm on
  min_layers layers; skips a piece that already has one), "far" (a row out 3 mm), or {"rejoin": NET}); string-pulled,
  ends snapped; outputs OUT.json (board), OUT_rows.json.  plan_patch.py: apply rows to a pi JSON.  escape_plan.py: superseded.
- g10.7 (build/rc3/a23/g107/: H0, Q00, R1, I2 rows/specs, board_I2_pi.json; build_g107_plan.py) -> gen_g107 (gen_rw106 +
  plan d82ac118edf5, README_g107.txt; copy build/rc3/rc3_slow_g107.json): C515-Pad1 whole (approved); FF_EN_B to R424.1
  (TX_EN_3V3 42-46 replaced); R439.2 escape (FF_EN_A, BAND_A_V2 B rows replanned); C122-Pad1 whole (DET_CLK 4 items
  replanned); ESC entries R515.1 R515.2 C117.1 R506.1 R440.2 U416.7 R447.1 R439.2 (stub+via), R512.2 R139.2 (row out);
  Net-(C517-Pad2) early (no row-pad via at (37.7,97.73)).  Strict check on the geometry: 0 sealed, 10/10 escapes ok.
- sealed_pads.py (a23 copy): check_escapes() (ESC entries whole, one piece with the pad, free space 3 mm from the via or
  the row's end on its layer); sealed_gate.sh (a23 copy): the summary adds the escape count.  To send as .new after pb32.
- Idle vias (build/rc3/a23/idle_vias.py -> moves/idle_vias_pb31.txt): 31 generated idle signal vias on pb31; flag
  DRONECHIRP_PRUNE_IDLE in gen_g106f (routes.prune_idle after the local nets: R.prune on whole "sig" nets).  pb31u (unset,
  PGID 1186030) and pb31f (set, PGID 1187195) via build/rc3/a23/pb31f_chain.sh (then sealed gates and plan_gates pb31f).
  pb31f's log: 32 vias / 17 tracks out of 37 nets; REFCLK2_P among them (fast: exclude FAST_NAMES before proposing).
- pb32 (g10.7 plan test, PGID 1203790, 22:23; build/rc3/a23/pb32_chain.sh: plan_gates with SEALED_GATE=a23 copy, pll_test).
- g6 seeds: s223 11/12 (22:07), s224 11/12, s225 10/11 (22:23); rows in convergence.tsv.  The persistent open set:
  C515-Pad1 C122-Pad1 U102-VbiasVARAC TP_FF_B FF_NTC_A_N/P PLL_SYNC FF_EN_B D402-K (+1-2).
- Not escaped (regional, a via with free space already on the plan): U407.33/.38/.42/.31, R147.1 (PLL_SYNC), U416.9.
  Proposed: a plan trial on g10.7 for PLL_SYNC, FF_NTC_A_P, FF_NTC_A_N -> g10.8.
- 22:3x the coordinator: all approved; pk5 beside pb32 (done: a23f_pk5, PGID 1206538, build/rc3/a23/pk5_launch.sh: trial
  PLL_SYNC, FF_NTC_A_P, FF_NTC_A_N on g10.7, keep + Net-(U416-AIN3)); rerun it if pb32 fails and g10.7 changes.  g10.8 =
  pk5's rows + prune_idle (FAST_NAMES out, only if it passes pb31's bars).  Prune finished g6 seeds (done, all six:
  build/rc3/a23/prune_run.sh RUN [EXTRA]; s223 keeps first_pass.kicad_pcb too).  rw106c: finish rehearsal only if it ends
  <= 4 open, no fast net open (it will not: "7 in pieces after the negotiation": C122-Pad1 C515-Pad1 PLL_SYNC VIO
  REF_FILTA REF_MON_AC + D402-K).
- NOTE: I piped pk5_launch.sh (launch.sh) into tail again (task b193dcf2w hangs on the pipe; left alone, harmless).  Never.
- pb31u (gen_g106f unset): rails board byte-identical to pb31 (eecb9f6f2287).  pb31f (set): FAILS: 3 plan rows refused
  (DET_CLK_DECL by a +2V5_CML via, PLL_SYSREFREQ x2 by a GND via: spots freed before the ground/rail vias), ISNS_GNSS in pieces.
- gen_g106g: prune_idle v2: called right after lay_slow's main stage (before the TRIAL_PLAN trial and the router), plan rows
  protected (lay_slow records R.slow_ids; routing.prune(net, protect=())), is_fast nets out.  pb31v (unset) / pb31g (set)
  via build/rc3/a23/pb31g_chain.sh (sealed gates with the a23 copy, plan_gates pb31g with SEALED_GATE=a23 copy).
- build/rc3/a23/cmp_boards.py A B: two pi JSONs' copper compared (tracks, vias, pads).
- Monitor b5jpdu4qb: rw106b, rw106c, pb32, a23f_pk5, pb31v, pb31g.
- 22:45 rw106c ended 7/10 (KiCad: GND islands, VIO, PLL_SYNC, REF_FILTA, C515-Pad1, C122-Pad1, REF_MON_AC): no finish; pruned.
- 22:47 pb32: 2 plan rows refused (REF_MON_AC via (37.6,96.8) by R537.2's box; ESC R440.2 via (30.1,117.7) by C420.2's
  box): lay_slow measures vias to a non-round pad's axis-aligned box (local_copper round_pads=True), 0.225+0.16.
  build/rc3/a23/laycheck.py BOARD_PI PLAN [--rows R] emulates lay_slow's test (reproduced exactly those 2 of 3589).
  build/rc3/a23/nudge_via.py moved both 0.03 mm -> g10.7b (gen_g107b, plan 6532d2660b0d; new entries before the pocket rail
  entries, which stay last).  pb32 and pk5 stopped and pruned.  pb32b (PGID 1220953, build/rc3/a23/pb32b_chain.sh) and
  a23f_pk5b (PGID 1221935, pk5b_launch.sh) on g10.7b.
- pk5 on g10.7 (stopped mid-negotiation): FF_NTC_A_P/N whole; PLL_SYNC walled from R147.1,U102.5 (3331 steps) by planned
  copper (GND vias x15, PLL_CE x8, PLL_CSB x5, +3V3_PLL, CPout B row).
- 22:5x the coordinator: (1) laycheck 0 + strict sealed 0 + escapes ok on the edited geometry are MANDATORY before any plan
  test launch.  (2) sealed_pads' via rule also lay_slow's (pad box): done in the a23 copy (VBOX/vgeom); pb31 5 and pb29 5
  sealed, the same pads; g10.7b geometry 0 / 10 of 10.  Send sealed_pads.py.new + sealed_gate.sh.new after pb32b passes.
  (3) PLL_SYNC: geometry rows OK if laycheck + strict gate + the router's bans (fan-out/escape no-via cells, chip keep-outs)
  pass, and a plan test shows 0 refused; prefer PLL_CE/PLL_CSB edits near R147 opening a short path over the 37 mm route.
- 23:01 rw106b ended 7/10 (THERM_N S_RX_SEL U102-VregIN C515-Pad1 C122-Pad1 FF_NTC_A_P + GND islands): no finish; pruned.
- 23:04 pb31v (gen_g106g unset): rails byte-identical to pb31.  pb31g (set): rails in pieces +5V, ISNS_GNSS (0 refused;
  51 vias / 47 tracks pruned): FAILS.  prune_idle dropped from g10.8 (both versions fail; reported).
- gen_bchk + build/rc3/a23/bchk_launch.sh RUN ROWS: check-only ban check (novia/keep + grid view) after lay_slow; a23f_bchk1
  (PGID 1227871) on build/rc3/a23/g107/bancheck_rows.json (g10.7's new entries + PLL_SYNC V0 + FF_NTC U1).
- PLL_SYNC V0 (scratchpad/mv/fix/V0*.json; replan on g10.7b geometry): 21 rows, 37.2 mm, 3 vias; laycheck 0, strict 0 / 10.
  Without In2 no way out of R147.1's piece.  The coordinator 23:0x: VbiasVCO via at 0.20 mm OK (PLL_SYNC static); no
  parallel run with VbiasVCO > ~1 mm on one layer (V0: none; VbiasVCO tracks are F only); note it in the entry's "from".
- 23:2x the coordinator: keep the 4 grid pad-novia vias (exact geometry rules); V0 out; ESC C117.1 replanned against the
  router masks; the plan test writes bans.npz (flag, identity) and the sealed gate uses it; send with the .new files.
- pk5b DISQUALIFIED (rails +3V3_RF, ISNS_GNSS in pieces with the kept trial copper).  Running: a23f_pk6 (FF_NTC after the
  rails, PGID 1241778), a23f_pk7 (plan stage) / a23f_pk7r (after rails) on gen_pk7 (PLL_CE 8 + PLL_CSB 6 rows in
  (33,80.5)-(42.5,89) left out; trial PLL_SYNC,PLL_CE,PLL_CSB; PGIDs 1244328 / 1243133), build/rc3/a23/pk67_launch.sh.
  a23f_bchk2 (PGID 1245688; gen_bchk dump keys keep/novia/pads_novia/thin/via).
- pb32b (g10.7b): 0 refused, rails whole, KiCad 98/202 (pb31 100/204: C515-Pad1, C122-Pad1 whole; FF_EN_B 3->2; REF_FILTA
  2->3 = my In3 row end 0.224 from its via at (37.8,95.6): fixed in plan_n3/board_n3 (row starts at the via centre)),
  dc +3V3_RF 0.786 / +3V3_PLL 1.138, clk_clear = pb31, plan_gates = pb31 + sealed PASS (0 / 10 ok).  pll_test running.
- gen_g107d (= g107b + routes.ban_dump, DRONECHIRP_BANDUMP, after Save; + _ban_pre before the main lay_slow): pb32c (unset,
  PGID 1249310), pb32d (set, PGID 1250354) via build/rc3/a23/pb32cd_chain.sh.
- a23 copies: sealed_pads.py --bans, sealed_gate.sh (run's bans.npz or SEALED_BANS), laycheck.py --bans, replan.py --bans.
- Pre-existing: ~20 plan rows end 0.200-0.224 from their via on an inner layer; KiCad leaves them unjoined on planned
  boards (PLL_CE, TX_EN_3V3, BAND_A_V2...), full runs close them.  My new rows: end at via centres.

## 2026-12-13 00:0x (agent 23)
### FOR AGENT 24: the after-rails trial (DRONECHIRP_TRIAL + DRONECHIRP_TRIAL_AFTER_RAILS=1)
- Shown working by a23f_pk7r (gen_pk7, after the rails): "router: trial after the rails; rails in pieces: none", then
  PLL_SYNC, PLL_CE, PLL_CSB each whole (35 / 26 / 46 tracks and vias), trial_after_rails.kicad_pcb saved, exit 0.
  (a23f_pk6, FF_NTC after the rails on gen_g107b: the flag works there too (rails none in pieces), but FF_NTC_A_N is walled
  in U416's pocket by the rails' planned copper; result below when it ends.)
- The hunk: in routes.autoroute, the 8-space-indented `if os.environ.get("DRONECHIRP_TRIAL") and
  os.environ.get("DRONECHIRP_TRIAL_AFTER_RAILS") == "1":` through its `sys.exit(0)` (7 lines), right after
  `lanes.planned_lanes(R, pads, stage="rails")` / `lay_slow(R, pads, stage="rails")` and before the
  DRONECHIRP_STOP_AFTER_RAILS block.  md5 of those 7 lines joined with "\n", no trailing newline: 1020c6f6.
    main gen/routes.py (b12013cc6558)                  lines 4688-4694
    build/rc3/a23/gen_g107b/routes.py (81e89dbcbd1e)   lines 4655-4661   (= gen_pk7)
    build/rc3/a23/gen_g107d/routes.py (814ec2444629)   lines 4726-4732   (g107b + ban_dump; the base of gen_g108)
  Agent 13's code, never changed by me: byte-identical in every copy.  Fold its trial.json with
  build/rc3/a23/fold_trial.py BASE TRIAL OUT --nets ... --stage rails (entries "stage": "rails", pocket rails last).
### bans dump
- a23f_bchk2 died at its dump: ModuleNotFoundError numpy.  board.py re-runs itself inside KiCad's AppRun python3.11
  (tools/kienv.py), which has no numpy (nor shapely).  gen_g107d's ban_dump had the same import: pb32d stopped 23:57
  (PGID 1250354) before it reached it; ban_dump now writes the .npz with zipfile + struct (numpy.load reads it; tested on
  a sample: dtypes, shapes, strings).  routes.py 814ec2444629.  pb32e (PGID 1268892) = pb32d again with it.
- pb32c (gen_g107d, flag unset): rails dc37261b8f50 = pb32b's: the identity holds.
### PLL_SYNC (pk7, plan stage): whole, with PLL_CE and PLL_CSB re-laid; rails whole with the trial copper kept
- a23f_pk7: PLL_SYNC 29, PLL_CE 20, PLL_CSB 24 rows, all whole; rails none in pieces.  a23f_pk7r (after the rails) whole too
  (35/26/46); the plan-stage rows are the ones taken (fewer, and every later stage sees them).
- PLL_SYNC's neighbours on pk7's board (KiCad, 0.35 mm edge): passes U102-VbiasVCO's via at 0.200 mm for 1.03 mm of
  track (static net, ruled OK 23:0x); VbiasVCO's track 0.845 mm least; CPout 0.345 (B, 0.02 mm alongside); VTUNE_MON 0.345.
- plan_n4 = plan_n3 (g10.7b + REF_FILTA's row from its via centre) less pk7_removed_rows (14) + PLL_SYNC (29 rows, entry
  "PLL_SYNC", the neighbour in its "from") + "PLL_CE trial" (20) + "PLL_CSB trial" (23; its In2 stub already in entry
  PLL_CSB left out).  build/rc3/a23/g107/plan_n4.json 4dfd98d36321.
- Geometry: pk7's rails.kicad_pcb (plan + kept trial copper + rails routed round it) -> g107/board_pk7.json, + REF_FILTA's
  row -> g107/board_n4.json.  laycheck 0 of 3647 refused; strict sealed 0, escapes 0 of 10 fail (no bans yet: pb32e's).
  (board_n3 + the rows was the wrong base: it holds pb32b's rails, laid where pk7's trial copper now is: 24 refused.)
### pk6 FAILED (00:07): FF_NTC_A_N walled after the rails (negotiation 24 rounds, 1 -> 1 in pieces: undone); pruned.
- Where the conflict is (pocket plot, scratchpad pocket_n4.png on pk7's board): pk5's whole FF_NTC_A_N route (plan stage)
  ran F x 6.9-9.0, y 57-74 and In2 y 74.3-74.8, x 9-15.5: the corridor the rails router's +3V3_RF takes after the plan.
  So the joint trial must route +3V3_RF's remaining links too (at the plan stage +3V3_RF is in pieces; the rails router
  ("prec", PREC_W 0.8 first) joins it), and the fold should take all the trial's +3V3_RF rows, not only the pocket's, or
  the rails router meets FF_NTC's planned rows as in pk5.
### pk8 family (the coordinator 00:0x / 00:1x): g10.8 goes without FF_NTC; pk8's rows make g10.9 if they pass
- gen_pk8: gen_g107d code, plan plan_n4 less 32 +3V3_RF / +3V3_PLL rows in (24.5,72)-(35.5,88) (g107/pk8_cut_rows.json),
  plan 6d0358076050.  Trial on the plan, negotiated: +3V3_PLL,+3V3_RF,FF_NTC_A_P,FF_NTC_A_N (rails first, kind widths:
  PREC_W 0.8 first, the cut rows' width).
    a23f_pk8  (PGID 1274261): no notch.
    a23f_pk8i (PGID 1275296): + ISNS_GNSS in the trial (pk5 left it in pieces too); my addition, a spare core.
    a23f_pk8n (PGID 1276654): gen_pk8n = + the +3V3_PLL pour notched off U416 (no pour x < 38.5, y < 77.2; via (39.75,
              77.20) 1.25 mm inside; C167.1 / C164.1 0.52 / 0.27 mm off the corner).  routes.py 1e01989fb558.
- Pass: all whole, rails whole, 0 refused, pll_test +3V3_RF <= 0.80 %, +3V3_PLL <= 1 % (pb32b 0.660 / 0.696).
### 00:1x the coordinator: 9f trials keep out of revision 10's block boxes (west x 0-15, y 37-67; east x 60-80, y 37-62)
- pk8 / pk8n / pk8i stopped 00:11 (their west rows could not be folded), pruned.
- DRONECHIRP_ROUTER_KEEPOUT (main gen, agent 24) marks its boxes before the fan-outs: on 9f the boxes hold 39 parts and
  10 rail pads (+3V3: U508.5 C513.1 U505.5 C833.1 C510.1; +2V5_CML: R201.1 C281.1 C280.1 C380.1 R301.1 C381.1), so the
  rails would end in pieces whatever the trial did.  So the boxes are the trial's only: gen_pk8 / gen_pk8n routes.trial
  wraps the old trial (_trial) with DRONECHIRP_TRIAL_KEEPOUT="x0,y0,x1,y1;..." (grid keep on every layer, boxes grown
  0.3 mm, keep restored after the trial and its negotiation).  The ROUTER_KEEPOUT hunk (main gen's, md5 8d41c347) is in
  the copies too, unset.
- TH201 (FF_NTC_A_P/N's thermistor, B.Cu, pads x 13.29-14.85, y 62.48-63.12; the same place in placement_rc3_10g) lies
  inside the coordinator's west box: kept whole, the box makes it unreachable.  The west box is carved: x 0-15, y 37-62.0
  (the block's south end y 62) and x 0-12.9, y 62.0-67 (the bulge band x < 9 and more); TH201 is reached from the south
  and east.  pk67_launch.sh now passes these by default (TKO=...) and refuses a GEN without DRONECHIRP_TRIAL_KEEPOUT.
- gen_pk8 routes.py 58a2d4ef4809, gen_pk8n ae0f530ae86c (= gen_pk8 + the notch).  Relaunched 00:14:
    a23f_pk8k  (PGID 1279041): no notch.     a23f_pk8nk (PGID 1280024): notch.
    a23f_pk8ik (PGID 1280996): no notch, + ISNS_GNSS.
- The fold (the coordinator): all of the trial's +3V3_RF rows, if they keep out of the boxes and pll_test passes.
- 00:2x the coordinator: folded rows crossing x 14.7 in y 33-56.6 or x 9.0 in y 56.6-66.7 get stretched by bulge_r10:
  flag them in the fold's notes.  build/rc3/a23/bulge_flag.py PLAN [--entries ...] [--json OUT].  plan_n4: g10.8's new
  entries (PLL_SYNC, PLL_CE trial, PLL_CSB trial) 0; the whole plan 11 (all older rows; g107/plan_n4_bulge_flags.json).
### 00:3x-00:4x bans dump, gate fixes, g10.8 checks
- pb32e (gen_g107d, BANDUMP set, numpy-free dump): rails dc37261b8f50 = pb32b's (identity with the flag set too);
  build/rc3/runs/pb32e/bans.npz (md5 3146e0d703d5; 14 zone nets).  pb32c/d/e pruned or kept as needed.
- Gate fixes (a23 copies; backups scratchpad/*_before_kx.py):
  (1) Router.keep_except: an SMA's circle on F stays open to the jack's own net and GND; without it J402.1 read sealed.
      sealed_pads / laycheck: keep_except() from the dump's kx_* arrays, or rebuilt from the board's SMA pads.
  (2) a pour bans another net's via only if it blocks vias (routing._poly_item block_vias): the supply pours (IN2_POURS)
      do not, the entry pours do.  ban_dump's zone_bv, or (older dumps) every pour but +3V3/+2V5_CML/+3V3_PLL/+3V3_RF.
  (3) replan.py: a non-circular pad also as its box less 0.04 mm (CLR from it = lay_slow's box rule for lines and vias).
- gen_g108/routes.py ban_dump: + zone_bv, kx_nets/kx_net/kx_layer/kx_cell (tested under KiCad's python3.11 on a mock,
  read back by numpy).
- Bans gate (strict, pb32e's dump): pb32e 1 sealed (D403.2); pb31 7 (U302.2 C122.1 R537.2 R538.1 R439.2 + D403.2 +
  C117.1); pb29 6 (U302.2 R125.1 R537.2 C102.1 R439.2 + D403.2).  Escapes 0 of 10 fail.
- D403.2 (Net-(D403-A), F, (19.79,19.30)): boxed on F by SNS_CML's planned row (x 18.9) and via (19.4,20.2) and seed 1's
  ISNS_GNSS (rails-stage copper, x 20.5 and the diagonal north); the pocket's via spots are router no-via cells from
  before the plan (scratchpad d403.png).  Normal clearances (0.16/0.15) seal it too.  The g7 seeds (other jitter) route
  D403-A (not in any first-pass list).  So it hangs on seed 1's ISNS_GNSS.  a23f_pk9 (PGID 1289652): trial on the plan of
  Net-(D403-A) on gen_g108 (kept), to fold the rows round D403.2 as "ESC D403.2" if ISNS_GNSS and the rails stay whole.
- ESC C117.1 replanned (replan --bans + pad boxes): (30.65,76.25)-(29.6,75.5)-(29.1,75.5)-(28.9,75.3), via (28.9,75.3).
  (The first try passed C117.2's box at 0.195 < 0.225: laycheck caught it.)  NB: inside pk8's cut box; pk8 runs the old one.
- g10.8: build/rc3/a23/gen_g108 (gen_pk8's code: gen_g107d + ROUTER_KEEPOUT hunk + trial keep-out + the extended dump;
  routes.py 0f4185877a4d), plan g107/plan_g108.json = gen_g108/rc3_slow.json 7b04c876cab0.  Geometry g107/c117b.json.
  laycheck 0 of 3649 refused; g10.8's new entries (ESC C117.1, PLL_SYNC, PLL_CE trial, PLL_CSB trial, REF_FILTA) 0 on the
  bans; the whole plan 27 rows on the bans (g10.7b 29: the difference is the old C117.1's two; the rest older rows, the 4
  pads-and-drills vias the coordinator kept among them).  Sealed strict + bans: D403.2 only; escapes 0 of 10 fail.
- .new: tools/rc3/sealed_pads.py.new 7af4b5fd6a6f, sealed_gate.sh.new 25468a0e4f80, laycheck.py.new f657af9eeef8.
  Main gen candidate: build/rc3/a23/routes_main_bandump.patch (gen/routes.py b12013cc6558 -> 7b07ebaea14e: _via_novia,
  _npz_*, ban_dump, the two DRONECHIRP_BANDUMP hooks, the trial keep-out wrapper; parses; not installed).
- build/rc3/a23/plantest_chain.sh RUN GEN NOTE: the plan test with BANDUMP, plan_gates (a23 sealed gate + bans), pll_test.
- 00:4x the coordinator installed sealed_pads.py 7af4b5fd6a6f, sealed_gate.sh 25468a0e4f80, laycheck.py f657af9eeef8
  (commit ab9962e) and the bandump / trial keep-out patch in main gen/routes.py (7b07ebaea14e; pre-patch copy
  build/rc3/a23/routes_main_pre_bandump.py).  pb33 launched now in parallel with pk9 (the coordinator: the plan test
  measures seed 1's rails-stage wall; no seed campaign on a plan that fails the sealed gate).
- pb33 (PGID 1292416; chain PGID 1291430, plantest_chain.sh -> plan_gates + pll_test): gen_g108, plan 7b04c876cab0, BANDUMP.
  If pk9's ESC D403.2 folds cleanly: pb33b with it; the seeds go on whichever passes every gate including sealed.
- 01:04 a23f_g7s231 ended 8 nets / 9 links (GND x2, TP_FF_B, PLL_SYNC, U102-VbiasVARAC, FC_TX_OUT, D402-K, FF_NTC_A_N, FF_NTC_A_P); ledger row; pruned.
- 01:06 a23f_g7s234 ended 7 / 8 (GND x2, TP_FF_B, PLL_SYNC, U102-VbiasVARAC, D402-K, FF_NTC_A_N, FF_NTC_A_P); ledger; pruned.  g10.8 carries PLL_SYNC and the new C117.1 escape (VbiasVARAC); FF_NTC goes to g10.9 (pk8).

## 01:47-02:00 (2026-12-13) results: pk8 x3 FAIL (TH201.2), pk9 FAIL, pb33 sealed FAIL (D403.2 only), seeds 232/233
- a23f_g7s232 9 nets / 10 links (GND TP_FF_B HEAT3_SET PLL_SYNC VbiasVARAC BAND_B_V1 D402-K FF_NTC pair); g7s233 9 / 10
  (GND TP_FF_B PLL_SYNC VbiasVARAC SWCLK FC_TX_OUT D402-K FF_NTC pair).  Ledger rows; pruned.
- pk8k / pk8nk / pk8ik (plan-stage trials, block boxes): +3V3_PLL, +3V3_RF (312), FF_NTC_A_P (and pk8ik's ISNS_GNSS) whole;
  FF_NTC_A_N walled from TH201.2: B.Cu pocket 195 cells (14.1,62.4)-(15.8,64.8), every via spot banned by U201's EP pads
  and drills; walls: +2V5_CML planned (R295.1 C298.1 C205.1, a via, 2 tracks), 3 planned GND vias, FF_NTC_A_P's own trial
  track on B.  TH201 is on B under U201 at the west box's corner: the boxes close pk5's west corridor (F x 6.9-9).  The kept
  trial copper left the rails in pieces (+2V5_CML ISNS_3V3 ISNS_CML ISNS_GNSS; pk8ik ISNS_3V3 ISNS_CML R510-Pad2).  Notch
  made no difference (identical logs).  No fold, no g10.9 from pk8.  Pruned (trial.json, rails.kicad_pcb kept).
- pk9: Net-(D403-A) walled from D403.2 on the plan (640974 steps).  No ESC D403.2 fold.  Pruned.
- pb33 (g10.8): 0 refused (early 151, local 120, main 3378); rails whole; gates_planned 6/9 FAIL (pb32b's set); dc
  +3V3_PLL 1.139 / +3V3_RF 0.784; pll_test +3V3_PLL 0.713 %, +3V3_RF 0.650 %, +2V5_CML 0.123 %; heater_tj PASS; thermal
  PASS; sealed FAIL: D403.2 (walls SNS_CML row/via; ISNS_GNSS F x 20.5, ISNS_5V, +3V3_RF via (18.5,20.2) non-plan copper);
  escapes 0/10 fail.  zone_pieces.py (agent 24's, --no-refill, fill_planned board): 14 nets, 0 FAIL
  (g109/zone_pieces_pb33.txt).  Pruned with bans.npz kept.  No seeds (sealed rule).
- Pours rule: laycheck/sealed_pads --bans had the dump's pours; replan --bans did not (keep + novia; unfilled extract's
  ZONES empty).  replan.py now (446b08dde8e7; backup scratchpad replan_before_pours.py d303ee308c94): pours from the dump
  (tracks within R_T + p/2 of another net's pour cell; vias within R_V + p/2 of a via-blocking pour cell, zone_bv), in the
  segment check too; --novia-pre (novia_pre & ~vianovia_pre); SPEC "keepout" boxes (grown 0.3).  ESC C117.1 rerun with
  pours: identical rows.
- gen_g109s = gen_g108 + DRONECHIRP_STOP_BEFORE_SENSE hook (routes.py 07f4a5646ac1; plan unchanged 7b04c876cab0): saves
  the board after every planned row and edge_plan.late, before the sense lines / rails.  a23f_pre33 (PGID 1321563) -> the
  board for the ESC D403.2 replan (rails route round it), then ESC TH201.2 / TH201.1 with the block boxes walled.
- g109/board_pb33f.json: extract of build/rc3/planned/pb33 (fill_planned, 25 zones).  replan of D403.2 -> free on it
  (with seed 1's rails copper): no way (as the gate says).

## 02:1x method change (the coordinator) and agent 24's split
- Trials for nets crossing or near the edge blocks (x < 22 or x > 58 at y 33-68) run on the revision-10 build with agent
  24's gen copy (gen_nr2 or successor), not on 9f with keep-out boxes; central trials (x 22-58) stay on 9f.  Rows that fit
  revision 10 fit 9f; fold into g10.x, r10_gen carries them.  pk67_launch.sh: no default TKO (code kept; backup scratchpad
  pk67_launch_before_nodefault.sh).  D403.2's escape stays on 9f (pre33 board) -> pb33b.
- Agent 24 agrees: mine = TH201's FF_NTC pair and the LED legs (Net-(D402-K), Net-(D403-A)), plan-stage trials on its gen
  copy.  Theirs = edge corridors (wn2b PGID 1326648 west, ep2 east).  Keep my rows out of x 13.5-14.1, y 39-43 (the west
  corridor bottleneck) unless the trial shows it is the only way (then tell agent 24 + the coordinator).  Don't reuse f9-line
  results (wp1, wp1b, wq1, wq2, wc1, ep1).
- gen_nr2 (provisional until nr2's gates, ETA rails 02:25, gates 02:40): build/rc3/a24s/gen_nr2, routes.py d0483c47a513,
  rc3_slow.json eb6089b3ab40, rc3_split.py 5053b7e67530.  Launch: build/rc3/a24s/nr2_launch.sh (HW frozen_hw_rc3_10,
  PLACEMENT tools/rc3/placement_rc3_10f6.json, SEED=1, DRONECHIRP_R10_LINE=none, RV_KEEP_PLANNED=1, TROM_HMAX=6.3,
  EARLY=SPI_SCK,DET_CLK, HALO set, HALO_POD_NETS=S_TRIG,SNS_SCL,SNS_SDA,THERM_N); no TRIAL_KEEPOUT there.
- Revision 10 keeps U201, C298, C205, C206 where 9f has them (its west block is U508/C513), so TH201.2's pocket is as on 9f.
- 02:2x the coordinator: keep off the artifact, docs and publishing tools altogether (local files and the repo only;
  anything leaving bell goes through the coordinator with the owner's word).  TH201's pair exit may be measured on pre33's
  9f board (cheap), but the escape rows themselves are planned on agent 24's revision-10 board.
- 02:2x the coordinator removed my memory file: agents don't write to the shared memory directory (owner's guidance only); rules for agents live in this state file.

## 02:2x-02:3x ESC D403.2 (g10.9a) -> pb33b; TH201 pair exit measured
- a23f_pre33 ended 02:23: early 151, local 120, main 3378 laid, 0 refused; presense.kicad_pcb (kept; pruned) ->
  g109/board_pre33.json (0 zones; pours from pb33's bans).
- replan.py db4aa18cdaf0: zone walls join free[] after vok (a via passes a supply pour; only zone_bv pours ban vias): the
  first pours cut banned every via under In2.  C117.1 identical.
- ESC D403.2: F (19.8,19.3)-(20.1,20.2), via (20.1,20.2) (g109/d403p_rows.json).  laycheck 0/3651 refused; entry 0 on
  bans; whole plan 27 on bans (= g10.8); strict sealed + bans on pre33+escape: D403.2's escape ok (others there are nets
  joined later).  bulge_flag 0.  plan g109/plan_g109a.json 4d3eed062495 (ESC D403.2 before the pocket entries);
  gen_g109 = gen_g108 code (routes.py 0f4185877a4d) + that plan.
- pb33b (PGID 1331869; chain PGID 1330959; build/rc3/a23/pb33b_chain.out): plan test + plan_gates (6 gates) + pll_test.
- TH201 pair exit (pre33, strict + bans, no boxes): two via spots, one track each: SW (13.95,64.45) and NE (16.65,60.3);
  first-routed pad takes SW (g109/th201_rows.json N first, th201pn_rows.json P first).  No side-by-side exit.  To be
  planned on nr2's board (both vias at x < 17).
- 02:3x the coordinator: TH201 accepted (N -> SW, P -> NE, planned + trialled on nr2, no nudge yet) with a bar: (a) legs
  rejoin within 6 mm of TH201, then together to U416 (same layer <= 1 mm c-c, or stacked on adjacent layers); (b) enclosed
  area TH201 -> U416 <= 15 mm^2 (report it); (c) no heater-current copper between the legs.  (a) or (b) fails -> the C298 /
  C205 nudge is the fix.  D403.2: if pb33b passes sealed with rails whole and every other gate as pb33, g10.9a is 9f's plan
  of record -> g9 seed campaign at once (4 seeds, ledger rows): build/rc3/a23/g9_seeds.sh (seeds 241-244, gen_g109).
- build/rc3/a23/pair_bar.py BOARD_PI_JSON [--p --n --from --rejoin 6 --adj 1 --stack 0.5 --near-end 2 --area 15 --heat
  --png]: the bar, on an extract holding both legs (shortest copper path per leg, geometric joins; area by polygonize;
  heater copper inside the faces; pours only if the extract is filled -> run on a fill_planned board).  Tested on pk5b:
  FAIL (a), 249.47 mm^2, (c) PASS (HEAT4_I inside, info).
- 02:4x the coordinator revised TH201's bar from the circuit (10 k NTC ratiometric into the ADS112C04, 10 nF C0G across the
  pair at U416, linear heater loops, PWM filtered to 10 Hz: split-loop pickup is nanovolts): (a) each leg meets the fast-net
  rules (0.30 mm from fast nets; clk_clear and halo); (b) no unfiltered PWM net (HEATn_SET, the heater 1G08 gates' outputs)
  within 1 mm of either leg or inside the loop; (c) C440/C441 stay at U416's pins as placed; (d) loop area reported, sanity
  bound 400 mm^2.  Split legs (N SW, P NE, each its own path to U416) fine; plan them on prenr2 once nr2's gates pass.
  pair_bar.py rewritten to that bar (backup scratchpad pair_bar_v1.py); pk5b: (a) FAIL (INJ0_N 0.25, LOOP0_P / FFQ_A vias
  0.19, U201-D via 0.17), (b) PASS, (c) PASS, (d) 249.47 mm^2.  Plan the legs at CLR=0.16 FASTX=0.15 (>= 0.31 from fast).
- replan.py acb58e906269: + "hug" (partner cost band) and "lane" (plan wide, lay real width).  The lane test: no 0.77 mm
  lane TH201 -> U416 on 9f pre33 (router clearance); dropped with the revised bar.
- a23f_prenr2 (PGID 1336350): gen_nr2s (gen_nr2 + STOP_BEFORE_SENSE, routes.py 252f52fc4e36), nr2's plan eb6089b3ab40,
  nr2's env -> revision 10's pre-sense board.  build/rc3/a23/r10t_launch.sh RUN GEN NETS [KEEP_EXTRA]: revision-10 plan-stage
  trial launcher (nr2 env + TRIAL_PLAN/KEEP/WHY/NEGOTIATE/DUMP, stop after rails, BANDUMP).
- 02:4x agent 24: nr2's gates: sealed D403.2 (g10.8's; g10.9 fixes) and rails in pieces ISNS_3V3 (new) + HEAT1_I (ep2)
  FAIL; all else pass.  gen_nr3 (build/rc3/a24s/gen_nr3: rc3_slow.json b7212db6e649, routes.py d0483c47a513 = gen_nr2's)
  = gen_nr2 + ISNS_3V3 entry (main) + THERM_N/SNS_SCL/SNS_SDA U505 (rails stage) + SNS_SDA #45 trim; nowhere near TH201,
  U416 or the LED legs' west strip.  nr3 plan test PGID 1336715 (ETA 03:15).  My plan tests go on gen_nr3 (launch as nr2
  with GEN=gen_nr3); prenr2 fine for planning TH201's legs.
- 03:0x the coordinator: agent 24 wants a GND return via at (17.0,60.15) for a 7.65 GHz cavity mode at INJ0_N's via (19.2,60.3), 0.38 mm from TH201's NE exit via; ruling: TH201's legs first (plan on prenr2 / gen_nr3), agent 24 then places the via clear of my rows (or the finish's cavity_fix).  Send agent 24 the TH201 rows (json path + md5) once they pass pair_bar and laycheck.

## 03:0x-03:1x TH201's legs on revision 10 (prenr2) -> a23f_nt1
- a23f_prenr2 ended 03:07 (early 150, local 118, main 3257 laid, 0 refused) -> r10/board_prenr2.json.  Heater gate outputs on
  revision 10: Net-(R501-Pad1), Net-(R512-Pad1), Net-(R523-Pad1), Net-(R537-Pad1).
- replan.py c74b961e20a2: + rt "keepoff" [{"re"|"nets", "d"}] (other nets' copper kept d further off, same layer or the
  In2/In3 pair).
- Legs (CLR 0.16 FASTX 0.15, nr2's bans, --novia-pre, keepoff HEATn_SET + gate outputs 1 mm): N's escape SW + leg 19.44 mm
  4 vias; P's escape NE, but P's leg fails in a box x 10-39 (a band of copper across y 62-65 from x 10 to 39 cuts the NE
  via from U416's side); in a box x 0-60 y 50-80 P's leg goes 42.47 mm, 2 vias: In3 west y 57.7-60.3, down x 8.55 to 73.3,
  In2 east y 74.1-75.25 to x 23.4, In3 to (25.9,71.6).  pair_bar PASS (a, b, c), loop 209.89 mm^2.  laycheck --bans on the
  45 rows: 0 refused, 0 banned.  r10/legs4_rows.json 7da04a6f11aa; r10/plan_nr3_th201.json 37ee725d6658 (gen_nr3's plan +
  4 entries "... r10" before the pockets); gen copy r10/gen_nr3t (routes d0483c47a513).  Sent to agent 24 (return via).
- a23f_nt1 (PGID 1350664; chain PGID 1349728, build/rc3/a23/r10_plantest_chain.sh; build/rc3/a23/nt1_chain.out): the
  revision-10 plan test of gen_nr3t (nr3's env), plan_gates, pair_bar on the fill.
- agent 24: will place the GND return via after nt1 ends, on nt1's filled board / extract (build/pi/pod_rc3_a23f_nt1.json); keep-off legs4_rows (0.385 / 0.425); else cavity_fix.  TELL AGENT 24 WHEN nt1 ENDS.
- 03:1x pb33b PASSES the coordinator's bar: 0 refused (early 151, local 120, main 3380), rails whole, sealed PASS (0 sealed,
  0/11 escapes fail), zone_pieces PASS, heater_tj/thermal PASS, gates_planned 6/9 FAIL = pb33's set; dc +3V3_PLL 1.138,
  +3V3_RF 0.785, +3V3 1.452 %.  => g10.9a (gen_g109, plan 4d3eed062495) is 9f's plan of record.  g9 seed campaign started:
  build/rc3/a23/g9_seeds.sh (seeds 241-244; build/rc3/a23/g9_seeds.out).
- 03:32 pb33b pll_test: +3V3_PLL 0.703 %, +3V3_RF 0.657 %, +2V5_CML 0.123 % (pb33 0.713 / 0.650 / 0.123): PASS.  pb33b pruned (bans.npz kept).
- 03:3x agent 24: gen_nr3's rails broke on nr3 (+3V3_RF, +2V5_CML: ISNS_3V3's plan sent R510-Pad2 on a 164 mm detour);
  nr4a (gen_nr3 + ESC D403.2 + R510-Pad2 planned) and nr4b (+ ISNS_GNSS, +3V3_RF, +2V5_CML links planned) running (ETA
  04:10).  The coordinator: nr4b is the base if it passes; its rail-stage routes outside the corridor trial areas frozen as
  planned copper ("rails of record"); folds route round them.  TH201's legs fold onto nr4b + rails of record; read nt1 for
  the legs' own laycheck / pair_bar / sealed; nt1's rails verdict = another roll of the rails order.  I asked agent 24 to
  treat x 8-27, y 57-76 (all 45 leg rows) as a corridor area until the legs fold, then freeze its rails from nr4b + legs.
- 03:43 seed 244 had been skipped at 03:13 (cores 30 busy); relaunched (SEEDS=244 g9_seeds.sh).
- 03:55 a23f_nt1 ended: plan rows early 150, local 118, main 3353, rails-stage 59 laid, 0 refused; rails in pieces: +3V3_RF,
  HEAT1_I (expected).  +3V3_RF's island: U712.6 + C735.1 (16.5,67.1)-(17.5,69.9).  On nr2 (no legs) U712's +3V3_RF went F
  (17.4,69.3)-(18.1,70.7)-(18.1,72)-(16.3,73.8) then In2 west at y 73.7-74.7 to x 3.4 (and In2 y 76.0 x 3.5-24.7): P's In2
  leg (y 74.1-75.25, x 8.55-23.4) took that corridor.  NOT just a roll.
- replan.py ff159c5ad870: + SPEC "reserve" (another board's copper of named nets in a box as obstacles).  With nr2's
  +3V3_RF reserved (159 items in x 0-40, y 50-80): N's leg unchanged (19.44 mm, 4 vias), P's leg FAILS (x 0-60, y 50-80).
  Swapped (P SW first, N NE): P's leg 15.50 mm 4 vias, N's leg FAILS.  => whichever leg takes the NE via is trapped north
  of a band across y 62-65 (x ~0-60: lane 0's lanes; In2 pours); its only way round (x 8.55 strip, In2 y 74-75) is
  +3V3_RF's corridor.  On nr2's rails board (all rails present) neither leg routes at all.
- 04:06 nt1 gates: fill 71 zones; gates_planned 6/9 (baseline); heater_tj PASS; thermal PASS; zone_pieces 0 FAIL; sealed FAIL
  (1 sealed: D403.2 -- revision 10's plan (gen_nr3) has no ESC D403.2; walls ISNS_GNSS/SNS_CML/ISNS_5V/+3V3_RF plan-test
  copper; same as nr2); 0 of 12 planned escapes fail (ESC TH201.1 via (16.65,60.30) ok, ESC TH201.2 via (14.00,64.25) ok);
  pair_bar on the filled board PASS (a,b,c PASS, d 209.89 mm^2); +3V3_PLL dc 1.301 % (= nr2's 1.301; pll_test judges).
  nt1 pruned (kept bans.npz).  legs4 WITHDRAWN (told agent 24): its P leg cut U712's +3V3_RF tie.
- Agent 24 (04:0x): TH201 corridor area widened to x 0-28, y 57-78 (holds U712's tie); rail copper wholly inside it is not
  frozen; return via waits for my replacement rows.
- Three-track study on prenr2 (CLR 0.16 FASTX 0.15, nr2 bans; replan reserve/box): ways south through the y 62-75 band
  are (1) the In3 gap at y ~67 (x 17-24, one track; reachable from the SW escape), (2) the west detour (x 8.55 In3 strip /
  In2 under the +2V5_CML pour, single lane at its narrowest).  Orders tNP, tPN, NtP, PtN, PNt, sPNt, sPtN: always 2 of 3.
  Uncrossed assignment: P (SW exit) through the gap to its stub (25.9,71.6); the tie on In2's top lane to the +3V3_RF F
  backbone (26.0,73.8-75.1); N (NE exit) on In2 below to its stub (25.1,76.7).  Trials sPt75N / sPt755N (tie box y<=75/75.5).
- 04:1x replan.py 8c5baac56357 (backups scratchpad replan_before_fullcell.py): pour walls a full cell (R_T + p, R_V + p; the
  U712 tie's In2 row at y 73.15 passed replan but was 0.20 < 0.235 from +2V5_CML in laycheck); pad box shrink = CLR - 0.16
  (was 0.04, set for CLR 0.20; at CLR 0.16 P's leg came 0.207 from C431.2's box).  Regression on C117 still to run.
- THREE-TRACK SOLUTION r10/sPt755N_v2_rows.json (5 entries, 53 rows): ESC TH201.1 (P) SW via (14.0,64.25); ESC TH201.2 (N)
  NE via (16.65,60.3); P leg 16.07 mm 4 vias through the In3 gap to its stub (25.9,71.6); +3V3_RF U712 tie 28.35 mm 2 vias
  (F (17.4,69.1)-(18.0,73.3), In2 under the +2V5_CML pour west to x 10.5 and back at y 74.8-75.25, via (24.55,74.25), F to
  the +3V3_RF backbone (26.0,73.8)), held to y <= 75.5; N leg 40.34 mm 2 vias (x 8.55 In3 strip, In2 y 75.7-76.5, via
  (25.1,76.7)).  laycheck --bans: 0 of 53 refused, 0 banned.  pair_bar PASS (a,b,c; d 234.58 mm^2).
  plan_nr2_th201c.json = gen_nr2's plan + the 5 entries before "+3V3 pocket".
- 04:11 a23f_nt2: revision-10 plan test, gen r10/gen_nr2t (gen_nr2 + plan_nr2_th201c), chain PGID 1379241, run 1380168.
  Expect rails in pieces HEAT1_I, ISNS_3V3 only (as nr2).
- 04:3x the coordinator: three-track fix APPROVED (P SW, N NE; tie 0.15 mm accepted).  nt2 conditions: (a) +3V3_RF whole,
  zone_pieces PASS; (b) dc.py's +3V3_RF row and pll_test's +3V3_RF no worse than nr2's (pll_test 0.693 %; dc 0.783 %) by
  > 0.02 points; (c) the tie meets the fast-net rules (0.30, clk_clear, halo).  Pre-run (c): rows_fast.py (new) on the tie:
  0 of 19 under 0.30, worst 0.375 (via (18.0,73.3) / LOOP0_P via (18.80,73.10)).  Escapes rechecked with replan
  8c5baac56357: C117.1 same rows (CLR 0.20); D403.2 same rows (CLR 0.20).  Reported.
  pll_test.sh now takes FINISH_LINE from the env (default 9f); nt2 uses FINISH_LINE=10f6.
- LED legs on revision 10 (geometry, replan 8c5baac56357, CLR 0.20 FASTX 0.30, nr2 bans, board r10/sPt755N_v2.json =
  prenr2 + TH201 rows; keepout x 13.5-14.1 y 39-43 grown 0.3): both route in both orders.  led2 (ESC D403.2, D402-K, D403-A):
  D402-K 112.94 mm 5 vias (F; In3 x 14.3 y 22-30; In2 x 13.2-14.0 y 30-41; In3 x 14-12.8 y 41-56, x 8.1 y 61-74 beside
  TH201 N's x 8.55 strip; B x 8-17 y 74-92; In2 diagonal to R439's via (32.75,115.5)); D403-A 119.99 mm 5 vias (F/B y
  20-35; In2 x 11.8-12.4 y 35-54, diagonal to (2.1,63.9); B x 1.6 y 64-90; B diagonal to R440's via (30.07,117.71)).
  r10/led2_rows.json 7b7611cfa9be; plan r10/plan_nr2_th201_led.json 83153a98fa4b (th201c + 3 entries before "+3V3 pocket").
  laycheck --bans on all 8 entries: 0 of 132 refused, 0 banned.  pair_bar with the LED legs: PASS (234.58).
- 04:16 a23f_nt3: plan test of gen r10/gen_nr2tl (gen_nr2 + plan_nr2_th201_led); chain PGID 1382690, run 1383738.
- 04:2x agent 24's nr4b paths (provisional until its rr1 ~05:00): pre-rails board runs/a24s_pp4b/pairs.kicad_pcb (pi:
  scratchpad r10/nr4/pp4b_pi.json); plan runs/a24s_nr4b/gen/rc3_slow.json 7680aeee3095; bans runs/a24s_nr4b/bans.npz;
  rails-of-record cut scratchpad r10/nr4/ror_nr4b.json (524 rows, 19 nets; rail copper wholly inside x 0-28 y 57-78 left
  out); gen copy a24s/gen_rr1 (plan 6153e0fa4e87 = nr4b + the cut).  Cut may be re-taken from nr4a if rr1 differs (north only).
- TH201 fold onto nr4b: r10/nr4/board_pp4b_ror.json (pp4b + the cut's 466 tracks, 58 vias) with nr4b's bans: the five
  entries come out IDENTICAL to sPt755N_v2 (6941dcccd6b6).  laycheck --bans 0 of 53; pair_bar PASS 234.58; tie rows_fast
  worst 0.375.  plan r10/nr4/plan_rr1_th201.json bf2fdb69d628 (gen_rr1's plan + 5 entries before "+3V3 pocket").
- 04:27 a23f_rr1t (a23f_rt1 is an old g10.4 trial's name): plan test of r10/gen_rr1t; chain PGID 1388957, run 1389924.
- 04:4x the coordinator: kicad_pieces --refill on a rails.kicad_pcb uses KiCad's default rules (no .kicad_pro/.kicad_dru
  beside it): pours draw back by mm, links invented.  Now refused by the tool.  Use build/rc3/planned/RUN (fill_planned).
  Reported my affected counts (t3, pb17/18/19 +2V5_CML link, t106, t107, pb21, t112, pb23, pb24, pt2/pt9/pt10, pb26,
  pk3/pk3b, pb31 100/204, pb32b 98/202); campaign/rework hardware-board counts are fine.  New gate kicad_rails
  (tools/rc3/kicad_rails.py BOARD; KiCad DRC on the run-rules fill, rail nets): rows must END on an anchor (pad centre, via
  centre, track end), not merely overlap.  Run it on nt2, nt3, rr1t.  Base for revision 10 moves to nr4a's rails of record
  (agent 24's rr2); rr1t is a fold-geometry test only.  Agent 24 sends the nr4a cut path; laycheck my 53 rows against it.
- 04:5x agent 24's rr2 (launched 04:47, run PGID 1402415): inputs a24s/rr2_inputs/ (pp4a_syn_pi 427152974192, rr2_new_entries
  1e86fbceb897 = nr4a rails of record (+3V3 widened) + ESC R444.1 + U505 entries; nr4a_rails_pi; bans runs/a24s_nr4a/bans.npz;
  plan a24s/gen_rr2/rc3_slow.json aa87f821af03).  My replan on pp4a_syn + rr2 rows: SAME 5 entries; laycheck 0/53, 0 banned;
  pair_bar PASS 234.58; tie 0.375.  rr3 plan r10/nr4/plan_rr3_th201.json 31ea28283aa6 (gen_rr2 + 5 entries before "+3V3
  pocket").  Against nr4a's whole rails board 24/53 collide with nr4a's unfrozen rails in my box: +3V3_RF (nr4a's U712 tie,
  replaced by mine) and a +3V3 In2 branch (1.3,73.2)-(4.7,74.8)-(15.5,74.8)-(22.7,75.8): router must reroute it in rr3.
- The coordinator: plan_gates.sh 18b81cd42f50 has kicad_rails as the 7th gate (f73f63a); for nt2/nt3/rr1t run it by hand.
- g9: s242 KiCad 12/13 (D403-A walled from R440.2), s243 8/9 (D402-K open, D403-A whole): ledger rows, pruned.
04:59 a23f_nt2 ended 04:59: rails in pieces HEAT1_I only (nr2: HEAT1_I, ISNS_3V3); +3V3_RF prec ok, +2V5_CML ok, +3V3 ok, +5V ok
05:04 a23f_nt3 ended 05:04: main 3389 laid (3310 + 79 LED/D403.2 rows), 0 refused; rails in pieces HEAT1_I only; +3V3_RF, +2V5_CML, +3V3_PLL, +3V3, +5V ok
05:09 a23f_rr1t ended 05:09: rails in pieces HEAT1_I only
- 05:11 nt2 gates (7, kicad_rails included): fill 71; gates_planned 6/9 (baseline); heater_tj PASS; thermal PASS; sealed FAIL
  (D403.2 only: gen_nr2 has no ESC D403.2; 0 of 12 escapes fail); zone_pieces 0 FAIL; kicad_rails FAIL only HEAT1_I (+3V3_RF
  whole in KiCad: condition (a) met).  pair_bar PASS 234.58.  dc: +3V3_RF 0.958 % (worst LMK1D1204) vs nr2 0.783 (U107):
  condition (b) FAILS on the dc row.  Cause: the router's +3V3_RF east link differs -- nr2 had In2 (70.0,74.2)-(66.3,74.2)-
  (64.1,76.4)-(54.5,76.4)-(52.6,76.9)-(50.1,78.7) into LMK1D1204/U417; nt2 went B down the east edge (77.1,74.4)-(76.9,100.3)-
  (78.6,115.4), F to (68.8,124), and +2V5_CML then took In2 x 57.7-58.3 y 72.6-81.7.  All x >= 50, outside my rows (x < 27):
  the piece set changed (U712 joined by plan), so +3V3_RF's join order rolled.  +3V3_PLL 1.302 (nr2 1.301).
  pll_test pllt_a23f_nt2 launched (PGID 1415762) for the widened figure.
- 05:1x nt3 gates: sealed only R444.1 (D403.2 OK with its escape); kicad_rails only HEAT1_I; zone_pieces PASS; dc +3V3_PLL
  2.051 % (nr2 1.301), +3V3 3.802 % FAIL, +3V3_RF 0.826; pdn 18/52.  LED legs' In2 runs (D403-A's In2 diagonal (12.2,53.9)-
  (2.1,63.9) sits on nr2's U750 +3V3 feed) hurt the supplies: LED legs HELD, to be replanned off In2 (F/B/In3 only).
- nt2 +3V3 dc 3.481 % FAIL (nr2 2.494): U750 (2.46,56.85)'s feed rolled; nr2's In2 path (35.2,56.2)-(13.1,56.5)-(5.2,64.4)-U750
  is free on nt2's final board (checked vs all other copper).  clk_clear nt2 = nr2 (2 stretches, 0 FAIL).  checks.py diff vs
  nr2: power_vias +1, rail_width lists +3V3_RF (tie 0.15 < 0.20 floor; info).
- U750 feed on rr3's base (th2.json = pp4a_syn + rr2 rows + my 53; nr4a bans; lane 0.2): south to the frozen +3V3 near
  (12.8,80.3) 23.26 mm 1 via (F (2.79,60)-(7.85,73.75), In2 to (12.8,80.3)); north to the frozen trunk (35.4,53.1) 38.51 mm
  on In2.  Both open.
- STANDING RULE (the coordinator, 05:2x, both lines): no long signal run on In2 where a supply's In2 feed can go.  In2 is
  the supply layer.  (LED legs replanned on F, B, In3 only; approved.)
- The coordinator: nt2 (a), (c) met; (b) waits on pll_test and rr3 (the +3V3_RF / +3V3 swings on nt2 are the rails-order
  roll that the rails of record stop; rr3 judges them).  U750 (2.46,56.85) is inside both corridor boxes, so its +3V3 feed
  stays router-routed in rr3.  IF rr3's +3V3 at U750 > 2.7 %: plan U750's feed = nr2's In2 path (35.2,56.2) west along
  y 56.5, then the diagonal to U750, widened to 0.4 mm where laycheck allows; coordinate with agent 24 (its +3V3 widening
  covers the frozen rows).
- LED legs off In2 (rr3 base th2.json, nr4a bans, CLR 0.20 FASTX 0.30, layers F/B/In3, keepout x 13.5-14.1 y 39-43):
  only ONE lane crosses the y 60-75 band (In3 x 8.1 beside TH201 N's x 8.55 strip) in x 0-80.  led3 (D402-K first) / led4
  (D403-A first): the second fails.  led4 D403-A 112.67 mm 5 vias (In3 x 13.2-14.3 y 22-56 (F/B free for U508's exit),
  In3 x 8.1 y 61-74, B x 8.2 y 74-90, B diagonal to R440's via): r10/nr4/led4_rows.json ea678a79765e; laycheck --bans 0 of
  31; pair_bar still PASS.  plan r10/nr4/plan_rr3_th201_d403.json b7d34b4457ae.  D402-K: led5 (box x 0-80, off In2) FAILS;
  led6 (In2 at 8x cost) 124.34 mm 11 vias with a 6.5 mm In2 hop (10.8,40.9)-(5.5,44.1) INTO U508's west pocket and In3
  down the west edge x 1.3-5.5 y 44-67 (agent 24's walled SNS_SDA/SCL pocket): needs a ruling.
- 05:2x RULINGS (the coordinator): (1) fold D403-A (led4_rows ea678a79765e) into rr3's line (agent 24 decides rr3's
  successor or a parallel test; gates: 7 + pll_test, +3V3 and +3V3_RF at every load no worse than rr3); HEAT_ARM's LED drive
  is static / few-Hz, fine beside FF_NTC_A_N.  (2) D402-K goes to the router (option b); no In2 hop into U508's pocket.
  (3) No placement change now (LEDs at y 19 for the cover and bring-up; drive from the pMCU at y 114); weighed later only if
  release builds leave D402-K open after the finish.  Told agent 24.
- KEY FACT, BOARD CONGESTION (revision 10, rr3 base): only ONE long-signal lane crosses the y 60-75 band on F, B and In3
  across the whole board (x 0-80): In3 at x ~8.1, beside TH201 N's x 8.55 strip (D403-A now holds it).  The band's walls:
  - In2: the +2V5_CML pour, about 575 mm2 in y 60-75, across x 0-45 at y ~65-73; +3V3_PLL pour 19 mm2.  Lanes: CLK_Q0P /
    U103-Q0_N (24 / 23 mm of x-extent), CLK_Q2P / U103-Q2_N (20 / 19), +3V3_RF 22, S_RX_SEL 17, SNS_SDA 12, SNS_CML 11,
    DET_CLK_DECL 10.  (In2 is the supply layer: no long signal runs there, standing rule.)
  - In3: lane 0 and the sense / control lanes: LOOP0_P / LOOP0_N 24 each, SNS_SDA 24, SNS_SCL 23, S_RX_SEL 22,
    DET_CLK_DECL 21, FF_NTC_A_P 18 (TH201's P leg), G1_INJP / G1_INJN 14 / 12, TX_EN_3V3 12; keep-out 153 mm2.
  - B: +3V3_RF 42, GND 30, +2V5_CML 28, HEAT1_I 14, +3V3 13, LOOP1_P / LOOP1_N 10 each, INJ1_P 7, HEAT4_I 7; the
    Net-(Q504-D) heater pour 39 mm2.
  - F: GND 29, +2V5_CML 28, +3V3_RF 24, SNS_CML 11, G0_INJN 10, +3V3 9, U301-R_N 9, U104-OUT1_N 8; keep-out 41 mm2;
    below y 74 a large F block x 0-25 (to y ~110).
  (x-extents are track mm with both ends inside y 60-75, on th2.json = pp4a_syn + rr2 rows + my 53 TH201 rows.)
- rr1t gates (05:22): sealed PASS (0 sealed, 0/13); zone_pieces PASS; kicad_rails +2V5_CML 1 (C738.1 graze, = rr1) and
  HEAT1_I; dc +3V3_PLL 1.298 (rr1 1.297), +3V3_RF 1.440 (rr1 1.435: +0.005), +3V3 U750 3.973 % (rr1 3.297 %): U750's
  router-routed feed got longer with my rows in the band.  Planning U750's feed now (coordinator's 2.7 % contingency;
  rr1 already over).  rr1t chain done; prune later (fold-geometry test only).
- 05:4x U750 +3V3 feed (coordinator's contingency, planned ahead since rr1 3.297 / rr1t 3.973 % at U750 > 2.7):
  r10/nr4/u750feed_rows.json da7a8b1106b0: In2 0.4 mm, 39.2 mm, no vias: (0.9,59.6) via -> (1.35,59.85) -> (3.4,63.0) ->
  (3.8,63.1) -> (6.35,63.1) -> (11.85,57.65) -> (23.95,56.1) -> (29.55,53.15) -> (35.4,53.1) (agent 24's frozen trunk's
  track end; both ends on anchors).  Routed with a 0.4 lane at CLR 0.20 (replan u750w4), widths set to 0.4, last point
  moved onto the trunk end.  laycheck --bans 0 of 8 on th2 + D403-A + feed (u750feed_board.json, nr4a bans); rows_fast
  worst 1.364 (CLK_Q0P via (9.80,62.20)).  plan r10/nr4/plan_rr4_a23.json 96ecf493790a = rr3 + D403-A leg + U750 feed.
  Sent to agent 24 for rr4 (rr3 + feed + D403-A if rr3d passes).
- g9 campaign done: s241 8/9, s242 12/13, s243 8/9, s244 8/9 (KiCad nets/links); FF_NTC_A_N/P open on all four (9f's TH201
  pair is not planned on g10.9a), D402-K open on s243/s244, D403-A open on s241/s242.  All ledger rows in; all pruned.
- 05:42 FLAG to coordinator: TH201's N leg (approved rows, in rr3/rr3d/rr4) has 17 mm of In2 (8.55,73.3)->(25.1,76.7) at
  y 74-77, which is nr4a's +3V3 In2 branch corridor ((1.3,73.2)-(4.7,74.8)-(15.5,74.8)-(22.7,75.8)), against the standing
  In2 rule.  Off-In2 test (F/B/In3, box x 0-60 y 50-95) on rr4's base: no way (r10/nr4/spec_N_noIn2.json).  Recommended:
  keep for rr4; judge by rr4's dc at U414 (25,71), C430 (23.5,72.8), U206.27 (13.5,79.6).  Awaiting ruling.
- 9f pre-sense port: TH201 rows on g109/board_pre33 (pb33b bans): 4 of 5 fit as-is; N leg replanned (g109/n9f_rows.json
  0d6ae633dd70, 40.18 mm, 3 vias, ~30 mm of In2); laycheck 0/56, pair_bar PASS 244.12, rows_fast 0.375.  NOT launched
  (revision 10 carries the rows; the replanned N leg breaks the In2 rule).  g109/plan_g1010.json 2ab7bc910182.
- Agent 24: rr3d running (PGID 1427800); rr4 = gen_rr4 from plan_rr4_a23.json, launcher PGID 1428296.
- Monitor b2erwg1ze on nt2's pll_test (PGID 1415762).
- 05:4x N leg with In2 at 30x cost (r10/nr4/spec_N_In2x30.json): 56.26 mm, 4 vias, 11.9 mm In2 (16.3,84.0)->(25.1,76.7); the stub end is reachable only on In2.  Min In2 ~12 mm vs approved 17 mm; not worth it.  Sent to coordinator.
- 05:5x COORDINATOR RULINGS:
  1. N leg kept for rr4.  In2 rule's one stated exception: a long signal may use In2 only where no F/B/In3 path exists
     AND every supply load whose feed it displaces passes dc.  For this leg: +3V3 <= 2.7 % at U414, C430, U206.27 on rr4,
     plus U750 with the new feed.  If any fails: re-route the leg's east run and bring it to the coordinator.
  2. U750 planned feed approved for rr4.
  3. 9f seed campaigns END.  No g10.10.  My seed cores go to the revision-10 line: when rr4 passes (7 gates, pll_test,
     +3V3 <= 2.7 % at every load) run a 4-seed full-route campaign on rr4's plan, same reporting threshold, ledger rows
     marked "r10".  It is the release line's measure for the 12-14 check.  Agree launch details with agent 24 (owns the
     line, keeps ep4 and HEAT1_I).
  4. Keep g109/plan_g1010.json for the record.
- r10 seed campaign launcher: a23/r10_seeds.sh (seeds 301-304, runs a23f_r10s30N; agent 24's env: hw frozen_hw_rc3_10,
  placement 10f6, gen a24s/gen_rr4 (tree 285377e22bd6, plan 96ecf493790a), R10_LINE=none, HALO_TX/POD, POD_NETS
  S_TRIG,SNS_SCL,SNS_SDA,THERM_N; no STOP_AFTER_RAILS/BANDUMP).  Launch ONLY on agent 24's word that rr4 passed.
  Asked agent 24 whether DRONECHIRP_NEGOTIATE=1 (g7/g9 had it) belongs; currently off.  HEAT1_I expected open (ep4).
- 05:43 COORDINATOR: NEGOTIATE side by side.  r10_seeds.sh updated: 301-302 line env, no NEGOTIATE (ledger "r10");
  303-304 + DRONECHIRP_NEGOTIATE=1 (ledger "r10+neg"; NEGOTIATE is g9's only opt-in the line env lacks).  Release adopts
  the set that closes better by KiCad's count AFTER the finish's repairs.  Agent 24 told.  Agent 24 says rev 10's full
  routes (f5, f9) carried NEGOTIATE: told the coordinator I read the ruling as off/on.  Asked agent 24 for the rev-10
  finish recipe (planned: finish.sh all steps, FINISH_LINE=10f6, FIX_PLAN=runs/a24s_rr4/rails.kicad_pcb, no narrow_track);
  write a23/r10_finish.sh once agreed.
- 05:4x COORDINATOR (supersedes the split): all four seeds 301-304 in the line's real full-route env WITH
  DRONECHIRP_NEGOTIATE=1, ledger "r10"; finished with agent 24's exact release recipe.  r10_seeds.sh updated (NEGOTIATE=1
  on all four); r10_finish.sh drafted (finish.sh all steps, FINISH_LINE=10f6, FIX_PLAN rr4's rails) pending agent 24's recipe.
- 06:0x r10_finish.sh: agent 24's release recipe adopted: + RC3_NL=10 (finish.sh lines 123/127/130 read frozen_hw_rc3_${RC3_NL:-9m}); + kicad_rails on 16_fields per seed (rails in pieces = release bar).  No longer a draft.
- 06:00 nt2 pll_test ended (pllt_a23f_nt2): +3V3_RF 0.901 % at LMK1D1204 (nr2's pll_test 0.693 %: +0.21 points, over (b)'s 0.02); +3V3_PLL 0.746 %; +2V5_CML 0.123 %.  Per the coordinator, rr3 judges (b) (the swing is the rails-order roll); reported.
- 06:1x rr3 (agent 24's dc_probe on the plan-gate board): +3V3 U750 2.974 % FAIL, U206.27 2.805 % FAIL, U414/C430 1.911.
  CAUSE of U206.27: U206/C266's planned +3V3 piece (In2 (14.4,81.1)-(20.6,79.3)-(22.8,77.1)) is walled east by the GND via
  grid x 22-25, the +3V3_RF 0.8 In2 trunk x 26 y 77.3-82.7, and my N leg's In2 end + via (25.1,76.7); no vias there (nr4a
  novia + F keep-out).  nr4a fed it from the west on In2 y 74.8-75.8 (now my tie + N leg).  Without the N leg's In2 run a
  4.6 mm 0-via In2 tie to the frozen chain (24.9,73.2)-(27.8,76.1) routes; with it, nothing at any width.
  CONTINGENCY (fold only if rr4 shows U206.27/U414/C430 > 2.7 %, and only with the coordinator's word):
  r10/nr4/plan_rr4b_a23.json 288ce0dc30ed; rows r10/nr4/u206_contingency_rows.json 9d1a6515e425:
  "+3V3 U206 tie r10" In2 0.3, 4.9 mm, 0 vias, (22.8,77.1) -> (22.8,76.95) -> (22.75,76.95) -> (22.8,76.65) -> (23.15,76.4)
  -> (25.7,75.6) -> (26.5,74.8) -> (27.8,76.1) (track end to track end); "FF_NTC_A_N leg r10b" 56.26 mm, 4 vias, In2 11.9 mm
  (south loop: In3 x 8.55 -> B to (16.1,88.1) -> In3 -> In2 (16.3,84)-(22.2,78.85)-(25.1,76.7)).  laycheck 0/30 + 0/78
  (other six entries); pair_bar PASS 328.34; rows_fast tie >0.30, N leg 0.950.  Sent to agent 24 and the coordinator.
- 06:04 COORDINATOR: rr4b APPROVED, launched beside rr4.  If both pass, rr4b is the seeds' base; if only rr4 passes,
  seeds go on rr4 and rr4b is for the record.  Bars for rr4b: 7 gates, pll_test, +3V3 <= 2.7 % at U750, U206.27, U414,
  C430 and every other load, pair_bar on the fill.  nt2's +3V3_RF 0.901 noted as roll; rr3/rr4 pll_test judge +3V3_RF <= 1 %.
  Launched: a23/r10/rr4b_chain.sh (chain PGID 1443526; run a23f_rr4b PGID 1444480); gen a23/r10/gen_rr4b = gen_rr4 with
  rc3_slow.json = plan_rr4b_a23.json 288ce0dc30ed (only file differing).  Outputs: a23/r10/rr4b_chain.log, a23/r10/rr4b_out/.
  If rr4b is the seeds' base: r10_seeds.sh needs G=build/rc3/a23/r10/gen_rr4b and plan 288ce0dc30ed, r10_finish.sh
  FIX_PLAN=runs/a23f_rr4b/rails.kicad_pcb.
- 06:47 agent 24, rr4 early read: ended 06:29, 0 refused, rails HEAT1_I only; 7 gates as rr2 (kicad_rails HEAT1_I 1;
  sealed PASS 0/14; zone_pieces PASS; gates_planned 6/9); laycheck 1/4396 (S_RX_SEL via at the 0.385 bound to my
  FF_NTC_A_P row: the coordinator lets it stand, finish DRC watch).  +3V3 (dc_probe): U750 1.820, U206.27 1.754, U414/C430
  1.678, pMCU 1.771, U901 1.688: PASS.  PROBLEM +3V3_RF: U104 1.502 % (rr3 0.945, rr3d 0.944), ADL5904s 1.38-1.43: the
  router dropped rr3d's in-box east link (F (65.5,51.4)-(65.5,53.9)-(69,57.4)-(69,61.5), In2 -(70.1,64.7)-(74.9,64.7)-
  (77.1,64.1), F to (78.6,68.8)); router variance.  pll_test decides; agent 24's fix if confirmed: freeze rr3d's link as
  "+3V3_RF east link r10".  I check rr4b's U104 in gates_planned's dc line.
- 06:57 rr4b (a23f_rr4b): ended 06:46, 0 refused (150 early + 118 local + 4144 main), rails in pieces HEAT1_I only.
  plan_gates (7) = rr4's: fill 71; gates_planned FAIL 6/9 (dc: +3V3_PLL 1.836, +3V3_RF 1.502 at U104 = rr4's 1.502);
  heater_tj PASS; thermal PASS; sealed PASS (0 sealed, 0/14); zone_pieces PASS; kicad_rails HEAT1_I 1 only (99 in all).
  pair_bar PASS 328.34.  laycheck --bans (own bans) 0/108 on my 8 entries.  dc_probe (rerun with DRONECHIRP_REV=rc3; the
  chain's first call lacked it -> "U501 no node"; chain script fixed): +3V3 U750 1.819, U206.27 1.682 (rr4 1.754),
  U414/C430 1.677, pMCU 1.768, U901 1.686, U850 1.390, R511 1.325, U406 1.019: all PASS.  East-box +3V3_RF link absent
  (as rr4).  pll_test running (decides +3V3_RF <= 1 %).
- 07:00 COORDINATOR: rr4b is the base.  Agent 24 builds hx2 on rr4b's plan + Q501-G rows + +3V3_RF east link (+ HEAT1_I
  and RX1 via-pair move if ready).  Seeds wait for hx2 (all rails whole) if within ~1 h; else seeds on rr4b + RF link once
  pll_test passes.  Proposed to agent 24: rr4c = gen_rr4b + "+3V3_RF east link r10" (a24s/rflink/rflink_entry_v2.json,
  28 rows) as the verified fallback, on my cores; awaiting its confirmation of v2 and plan order.
- 07:0x agent 24: hx2 = gen_rr4b + "Net-(Q501-G) link r10" + "+3V3_RF east link r10" (a24s/gen_hx2, plan ad5187682617);
  launches when rr4's pll_test confirms U104; chain 60-70 min.  hx3 = hx2 + RX1 via-pair move + HEAT1_I B link (being built).
  Agent 24 asked to hold seeds for hx3.  rr4c withdrawn (hx2 covers it).  Asked the coordinator to confirm hx2 as the
  fallback per the ~1 h rule (seeds on hx3 if it passes all-rails-whole by ~08:00, else hx2 once its pll_test passes).
  r10_seeds.sh now takes GEN, PLAN_MD5, BASE from the caller; r10_finish.sh reads BASE from the seed's INPUTS.txt.
- 07:0x COORDINATOR: hx2 confirmed as the fallback.  SEED SPLIT: 301-302 on hx2 once its 7 gates + pll_test pass
  (+3V3_RF, +3V3_PLL <= 1 % at every load; +3V3 <= 2.7 %), ledger "r10 hx2"; 303-304 on hx3 when it passes with every
  rail whole, ledger "r10 hx3"; if hx3 fails or isn't in by ~10:00, 303-304 on hx2 too.  Agent 24 told.
  Launch: GEN=... PLAN_MD5=... BASE=<plan-test run> SET="r10 hx2" SEEDS="301 302" bash build/rc3/a23/r10_seeds.sh
  (from the repo root, redirect to a file, < /dev/null); finish each: bash build/rc3/a23/r10_finish.sh RUN (reads BASE/SET).
- 07:01 rr4c launched (agreed with agent 24): run a23f_rr4c PGID 1472478, chain a23/r10/rr4c_chain.sh PGID 1471548;
  gen a23/r10/gen_rr4c, plan 5652d62aa301 = rr4b + "+3V3_RF east link r10" (after "+3V3_RF rails of record") = hx2 less
  Q501-G.  laycheck of the RF entry on rr4b's fill + bans: 7/28 vs +5V router copper (as agent 24), 0 banned.
- 07:3x agent 24: rr4's pll_test +3V3_PLL 1.028 % FAIL, +3V3_RF 1.501 % FAIL (rr3d 0.760 / 0.878).  +3V3_PLL cause: my U750
  feed (In2 0.4) wraps the +3V3_PLL In2 trunk end (3.9,62.3) (over Q504-D's B pour, no vias) -> 0.2 mm detour.  Fix hx2p
  (accepted by the coordinator, NOT built: paused): "+3V3_PLL west link r10" (a24s/pllink/pllink_rows_v6.json: In2 0.6
  (3.9,62.3)-(2.2,63.8), via, F 0.8 to (2.1,66.3)) + my feed replaced by a24s/pllink/u750feed_rows_v3.json (dog-leg
  (1.35,59.85)-(1.4,60.3)-(1.4,64.6)-(4.85,64.6)-(6.35,63.1), rest unchanged, ends unchanged).  I checked: min gap 0.300 mm;
  no objection sent.  Expect rr4b/rr4c +3V3_PLL ~1.03 % (same feed).
- 07:21 rr4b chain done: pll_test +3V3_PLL 0.990 % PASS (rr4 1.028), +3V3_RF 1.501 % FAIL (U104), +2V5_CML 0.123.  Ledger row (r10-g109, plan) added; run pruned (bans.npz kept); planned/a23f_rr4b 17M and finish/pllt_a23f_rr4b 26M left.  Reported.
- 07:4x rr4c (a23f_rr4c) ended the rails: 0 refused (150/118/4172), rails in pieces: +3V3 AND HEAT1_I.  Agent 24: the RF east link's In3 (x 66, y 46.9-51.1) and In2 (y 63.6-64.7) rows take rr4b's east-box +5V path to R758.1/R757.1 (0.3 mm, x 38-79); +5V re-routes 0.2 mm down the west edge (B to (1.3,48), via (1.3,49.1), In3 x 0.8-2.4), blocking +3V3's west corridor to U750's north vias (0.9,55.4)/(0.9,56.0) (rr4b: In2 (4.9,45.6)-(1.3,48)-(1.3,54.2)).  hx2 fails the same way.  Fix for Tuesday (agent 24, a24s/STATE.md): hx2p needs a planned +5V feed to R757/R758 beside the RF link.  rr4c's chain (gates, pll_test) left to finish per the coordinator.

## 14:59 2026-12-15 -- a23f: jobs 1/2 rulings, S_TRIG sent, placement audit, checks.py ISNS rule, 10f7 caps
- Job 1 (HEAT1_I): fr1's frozen model has no link (any layers) unless pre-main GND via (62.2,59.3), C381.2's tie
  (64.14,58.84)-(64.6,58.0), GND via (70.95,58.45) move (authorized, r10_gen, identity test). With RX1 at its baseline
  (58.3,60.1) the link ALSO needs RX1's vias and its two lane GND vias displaced (s_fr1bg/bh pass E, 25.9 mm), so per the
  ruling HEAT1_I goes FIRST in job 3 (Q501 / C381 moves); the GND r10_gen change waits.  RX1_P: no GND via within 0.85 at
  the only clearing site (57.2,59.8) (31 lane tables) -- no waiver.  Heat-line In2 hop withdrawn (vias refused).
- Job 2: S_TRIG rows sent to agent 24 (r10/lane1fix/strig_rows.json, entry "S_TRIG lane-1 r10", 76 rows 63.1 mm 7 vias,
  replaces drop_S_TRIG.json's 16): laycheck 0/76 vs fr1, gnss_clear clean, F >= 1.48 from G1, In3 17 mm from TX1; F->B via
  (61.2,45.2) in a 0.07 mm sliver past THERM_N.  ISNS_CML: router under HALO_GNSS until C482 moves (no F9PA/SNS nudges).
- Item 3 audit (r10/audit/near_audit.py): 113 NEAR rows on 10f6: only C482 over reach (7.98 vs 2.5; the 6 mm grow split
  it from C418); C436/C442/C541 faces = recorded moves (rows stale).  Anchors: 7 moved, all recorded.  NTC exact.
- Rulings 14:5x: (a) checks.py decoupling extended to ISNS_ regulator outputs (every cap on the net vs the power_out pin,
  3.0 mm): tools/rc3/checks.py.new (orig md5 115412d3cafb), tested: g3f 17_clock and 10f6 board both FAIL with C412,
  C415, C418, C482 over 3.0 (expected).  (b) near_audit installed as tools/rc3/near_audit.py.new (+ gen/rc3_place.py.new:
  C436/C442/C541 faces F); tests: board mode, carried to 10f6 (only C482), 8f vs 8f_g6 (catches C482 + C429 = the grow).
  (c) 10f7: C482 + whichever of C412/C415/C418 fit within 3.0 of OUT (U40x.9) -- cap_spot + move_check (my move_check
  now takes ",flip" for a face change).  In progress: C412 F (45.77,14.10) rot 180 clean but a router GND via; C418 and
  C415 have no F spot within 3.0 (B only).
- a23f_ls1 (PGID 1838773) still parked; Monitor re-armed.

## 15:30 2026-12-15 -- a23f: NR/SS caps done (10f7c, 10f7d installed); job 3 started
- 10f7c (installed ea94758, 3213ee4a7ab2; rc3_place.py 5a978a374a1b = NR/SS NEAR rows C413/C416/C419 at their U40x.7,
  3.0 mm, "FB"): 10f7 + C418 F (59.58,13.80,180), C482 B (59.88,15.60,180), C419 F (61.68,19.80,270; 2.07 mm), R418 B
  (60.28,19.12,180; under C419), C416 B (52.97,15.00,180; 2.52 mm).  C413 then open (walled by +3V3_HEAT frozen vias).
- 10f7d (installed, 63c493743cb1; fr2 uses it): 10f7c + R414 F (49.34,18.20,270; R414.1 0.95 mm from U405.5) + C413 F
  (47.97,17.30,270; 1.79 mm from U404.7, in R414's old spot).  near_audit PASS 0/116, decoupling PASS 99, holes 0.
- f7_rows.json f4eeca50c5c5 (r10/f7rows): 1 ISNS_PLL C412, 2 ISNS_RF C415, 3 NR/SS U406 10f7c (via (61.75,18.55)),
  4 NR/SS U404 10f7d (F x 47.8 to R412.1); laycheck 0/23 on b_10f7dm.json; sent to agent 24.
- Job 3 (analysis only): HEAT1_I to the east B run (h_east/h_eastg): no link in A/B/D.  Pocket-and-walls
  (r10/moves/pocket_heat.sh, net_pocket.py POCKET=1) and the y 60-75 band study (band_heat.sh, BAND=1, fr1_rails.json =
  fr1's rails.kicad_pcb extracted) queued behind cores_ok.
- 15:4x Prompt 103 (owner, via the coordinator): cores_ok.sh now keeps 6 cores free (cap 26 of 32) and 24 GB; nice 19;
  run c1-c3 one at a time.  r10/moves/cut_seq.sh (PGID 1940960) runs HEAT1_I's priced-walls searches c1, c2, c3 in turn,
  each gated by cores_ok 1.  Done so far: pocket_heat (west pocket B x 53-62.6 y 59.2-68.8, walls: Q501.2/Q501.1 pads,
  P2C_CLK_P In3 diagonal, C137.2, L390, +5V_HEAT B trunk x 63.5, pre-main GND vias, INJ1_P/G1_INJP vias; the east side
  reaches x 52-80 y 55-100); bd2 (band on fr1's rails board: crossings with no part move in x 0-10 In3 x 3.1-3.7 and
  x 10-20 B (TX_EN_3V3 0.7 mm); x 20-30 needs C740 + S_RX_SEL; x 30-50 U710/R712 or U107/C840; x 50-60 none; plan
  stage only: the finished board's router copper is not in it).

## 16:19 2026-12-15 -- a23f: option N blocker (HEAT1_I and S_RX_SEL's U812 leg want the same B corridor)
- Work dir: r10/moves/n/. Model: fr2/b_fr1_base.json + plan_fr2a.json + runs/a24s_fr1/bans.npz (provisional; rebase on 10f7d once pp7d/fr2a boards land).
- HEAT1_I nh2 (nh2_rowsA.json): 22.1 mm, 3 vias, pass A, all hard. Rows are unanchored at both ends (R505.1 centre, via (70.9,61.5)).
- The S_RX_SEL F stub (73.5,62.2)-(71.9,60.6) is the start of the router's U812.9→bus leg and ends in a free lead. In fr1 the router took the same B corridor and via (73.1,60.25).
- With nh2 hard, S_RX_SEL has no pass-A route (ns/ns3/ns4/ns6). With ns5 hard, HEAT1_I has none (nh3).
- Priced nsc2 (18.6 mm, 2 vias): In3 NW of the +5V box rail, via (65.15,53.35) → B → via (62.7,52.3) → bus. It crosses SNS_SCL's In3 lead and C833.2's GND via (62.70,52.80) and F stub.
- run_n4 (PGID 1986885): ns7 = S_RX_SEL with C833.2's via dropped too, then nl4 (SNS_SCL north to U505), then nc4 (C401 tail).
- Reported to main with options (a) three-net chain, (b) move a rail row to widen the corridor, (c) HEAT1_I left to the router. Waiting for the ruling.

## 16:29 2026-12-15 -- a23f: corridor anatomy (coordinator's rulings: (a) if ns7+nl4 link; narrowing option to test; pick the fewer-nets one)
- (a) fails: ns7 (S_RX_SEL with C833.2's via dropped too) has no pass-A link. run_n4 stopped after it.
- Narrowing fails, and does nothing for DC. dcw/: with the +2V5_CML heat line at 0.8, 0.5 or 0.4 on pllt_a24s_fr1's 1_pll board, every load is unchanged (worst U201 0.123 %), so the line carries no load current. But with both nets hard in either order, the second net has no route: hw04/sw04, sx04/hx04, hd*/sd*, so1/ho1, ho2/so2 all fail, and priced cuts swc/hxc go round by y 44.
- The pinch is not the heat line. net_pocket.py now has VIAMAP (backup net_pocket.py.bak_viamap):
  - The corridor has no via site along its length (F parts above it). The only exits are the east-end via region x 73.1-74.2, y 59-60.7, which holds two sites at 0.8 or 0.4, and the west mouth.
  - The west mouth is the gap between R507.1 (B 2512 heater shunt, y <= 57.58) and C381.2 (y >= 58.53). It is 0.95 mm wide and needs 1.0 for two tracks. GND via (63.1,58.0) sits 0.195 from R507.1.
- Testing now: S_RX_SEL leaves the mouth to HEAT1_I and goes north of R507.1 to its bus via (62.7,55.4). That route is blocked only by lane 1's +2V5_CML pairs drop via (64.6,55.9) and its F stub (64.3,56.2). run_wv: sv1, then that via's re-sites (vmc).

## 16:38 2026-12-15 -- a23f: coordinator rulings (16:3x) and the jobs now running
- New rule: a placement change is checked only on a pairs-stage board built from that placement, never on an older board with the parts carried over.
- fr2a (10f7d) refused 35 rows in the LDO block. Order of work, as ruled:
  1. Re-plan mine and the block's refused signal rows on pp7d. Agent 24 does the rails (+3V3, +5V, +3V3_RF rails of record) and ISNS_CML as a rail.
     - pp7d pi json: a24s/fr2/pp7d_pairs.json. Bans: runs/a24s_fr2a/bans.npz.
     - Work dir r10/f7p/. f7p.sh (PGID 1995107) runs one link per step: nrss1, nrss2, isrf, sns, ppsb, scla, sdab, pps, sclc, alert, then a VIO via map.
     - Fixes needed:
       - p_nrss2 START box overlapped R418.1, so it gave 0 mm. Redo with START on C419.1 only.
       - p_isrf went 14.3 mm round. On pp7d the router already joins ISNS_RF to C415.1 (whole, the long way); a short link is blocked by U405's NR/SS F track (54.3,15.9-17.6) and C415's GND via (54.8,17.2). Priced cut c_isrf (PGID 1997514) is checking this.
       - The +3V3_HEAT trunk via (47.1,18.7) is gen's (gen/rc3_supply.py:180). C413.2's gen GND tie F (48.0,18.1)-(47.5,18.2)-(46.4,19.3) runs through it, and no legal 0.6 trunk-via site exists at 0.46 in x 46.3-48.3, y 17.4-20.2. Candidate: C413.2's tie straight to U404.6 (a gen change), or the trunk keeps one via.
  2. HEAT1_I. (iii) is out. (iv) = S_RX_SEL's U812 leg joins its net anywhere (the ns7c detour): price which planned slow rows and vias it crosses, under the GNSS rule and the fast-net 0.30 bar. (i) = C381 off the mouth: move_check and cap_spot on pp7d. Send both priced with a recommendation.
     - iv.sh (PGID 1997808) waits for f7p, then runs ivh (N's HEAT1_I on pp7d) and ivc (S_RX_SEL priced cut).
     - c381.sh (PGID 1998088): cap_spot C381 near R301.1.
     - C381 is decap_plan PH_SITES' 100 nF under R301.1. Its "old" supply and GND vias at (65.3,58.0) and (64.6,58.0) no longer exist, so its B stubs dangle. C381.1 reaches +2V5_CML through the pairs-stage stub (65.3,58.6)-(66.6,57.3) to via (66.6,57.3). That via is pinch 4.

## 17:02 2026-12-15 (a23f): cap copper paths on 10f7d, C415 kept, +3V3_HEAT one via, checks.py.new
- Ruling (coordinator): each cap moved in 10f7d needs <= 4 mm of copper path, pin pad edge to cap pad edge with vias,
  and no more than its 10f6 path; otherwise back to 10f6.  +3V3_HEAT: keep one trunk via if dc + heater_tj + thermal pass.
- Build order (gen/routes.py): early rows, lanes, fan-outs, LOCAL rows, chips' local nets (U405's NR/SS route), the
  passives' GND/rail fan-out vias (R417.2's GND via (54.8,17.2), C417.1's +3V3 via (54.9,15.7)), main rows, rails router.
  On pp7d U405's local NR/SS route (pin 7 F east at x 54.3 to a via) and R417.2's fan-out via wall C415 from the OUT pins.
- Fix (r10/f7p, local stage, hand rows probed clear at CLR 0.20 in net_pocket; u405_g.json):
  NR/SS U405: F pin 7 -> via (54.35,17.15) -> B (54.0,16.6) -> C416.1; from the via In3 -> via (53.9,18.6) -> F -> R415.1 (g3).
  ISNS_RF: F pin 10 -> via (54.6,16.3) -> B (55.0,16.7)-(55.0,18.0) -> C415.1.
  GND: R417.2 tied on F to U405.6 (the paddle's pin) at y 18.0, so its fan-out via is not needed (fanout skips pads
  that reach the plane).
  laycheck on pp7d less the dropped router/fan-out copper (pp7d_model_g.json) with agent 24's fix rows: 0 refused,
  0 banned, 0 crossed for my 3 entries; gnss_clear: none.
- Copper paths (cap_path.py, model board, mm / vias): C412 1.77/0 (10f6 5.75), C413 1.15/0 (6.21), C415 2.59/1 (5.57),
  C416 2.76/1 (7.53), C418 1.78/0 (9.55), C482 0.60/1 (119.17; agent 24's ISNS_CML via), C419 1.76/0 (8.57, the local
  router's route: entry "NR/SS U406 r10 10f7c" to be dropped, not re-planned).  R415 5.32/2 (pp7d router 4.4/0).
  Variants priced: R417.2's via kept: C416 >= 4.6 mm (q) or C415 5.0 mm, 2 vias (r).
- +3V3_HEAT (r10/hv: fr2a's rails board, one trunk via (47.8,19.1)): dc +3V3 PASS (R511's string 1.338 % copper; the
  hottest +3V3_HEAT via 0.75 A of 1.0), heater_tj PASS (Q504 115.5 C steady, 140.9 C fault), thermal PASS (P2f 2.53 of
  4.6 ps, Ls 0.0174 of 0.030 dB).  No gen change.
- tools/rc3/checks.py.new (089508db716c, from checks.py 4eafc2c01476): decoupling() adds cu_path (pad edge to pad edge,
  vias counted, fills as straight lines), gate <= 4.0 mm (DECOUPLE_PATH_MAX), 6 mm window then 80 mm fallback.
  fr1 finished: 16 over (U406.9 to C482 118.8, to C418 9.2 ...); fr2a planned: 12 over (U405.9 to C415 84.2 ...).
- Agent 24 (16:5x): rails fix rails_fix_f7d.json (ab640f71ef47), plan_fr2b_rails.json; pp8 (PGID 2004854) is the board to
  lay block rows on.  Still to do: block signals on pp8 (p_pps no link, p_vio no via cell on pp7d), then (iv)/(i).

## 17:13 2026-12-15 (a23f): rail-gated copper path, block fix sent
- Coordinator 17:0x: all seven caps accepted, the U405 local entries + R417.2 tie, the +3V3_HEAT single via, and dropping
  NR/SS U406's entry are approved (agent 24 folded them: plan_fr2b_1.json d61ccd1b8b51).  The copper-path gate goes by rail:
  +3V3_PLL, +3V3_RF, +2V5_CML pins, ISNS_ OUT pins and NR/SS pins gated at 4.0 mm, the rest info.  Test on fr1 and pp8.
- tools/rc3/checks.py.new now rail-gated (working copy build/rc3/a23/r10/cappath/checks_new/checks.py; v1 kept as
  checks.py.v1).  fr1: 40 gated, 8 over (U406/U405/U404 LDO caps, U101.2 +3V3_RF 6.1 mm to C103), 11 info over.
  pp7d pairs board: 2 gated over (U405.9 C415 84.2, fixed by the local entries; U101.2 6.1), 4 gated pins unjoined
  (pour-joined: U204.2, U304.2, U302.5; U406.9-C482 fixed by agent 24's link).  pp8 test pending.
- U101 (LTC6957-1) pin 2 is on +3V3_RF: link F 0.25 (40.53,95.33)-(40.53,96.06) to C103.1 (laycheck clean on pp7d).
- Block fix a23/r10/f7p/a23_block_fix.json (6d4b0d8037a3) sent to agent 24: F9P_PPS_IN In3 round U410.4's fan-out via
  (local); SNS_CML crossing as a LOCAL entry (moves J902.MP's and C482.2's GND fan-out vias, room mapped); VIO via LOCAL;
  F9PB_PPS_IN, S_F9PA_SCL (7.1 mm In3), S_F9PB_SDA, F9PB_SCL_C, S_ALERT_N main; U101.2 link.  laycheck on the pp7d model with
  my U405 entries and agent 24's rows: 0 refused/banned/crossed of mine; gnss_clear 0.  Recheck on pp8 when it lands.
- Next: pp8 (laycheck the block fix; checks.py.new on pp8 filled), then (iv) and (i).

## 17:5x 2026-12-15 (a23f): pp8 checks, block fix v4, HEAT1_I options on pp8
- checks.py (rail-gated, installed 603ac6b) on pp8 filled (a23/r10/cappath/pp8/filled, fill_planned, run's netlist): 40 gated, 0 unjoined,
  2 over: U405.9 C415 84.2 (pp8 lacks the U405 local entries) and U101.2 6.1 (link row in the block fix).  Pairs-board runs read the
  main hardware/checks/netlist.net (75 mismatches; types U750.3/U850.3/U416/U417 pins as supply): use a run's own netlist.
- Block fix: v2 (53d317710311) SNS_CML via -> (59.75,14.75) (agent 24; C418's tie F x 60.36 kept straight); v4 c71186b28597: VIO's
  In2 run + via (48.9,20.7) + stubs + In3 lead DROPPED (orphan on pp8: both ends already one VIO island; as LOCAL via it pushed
  U405 FB_PG to F y 21.2 and ISNS_RF had no 0.4 route to R413, t9r2).  fr2b relaunched 17:29 with v4 (plan cfe074d5b92a, PGID 2030796).
- ISNS_CML U410.2 leg (route_power) with all rows hard on pp8: no link at 0.4, 5.8 mm/1 via at 0.2 (t8i2_rowsA.json) -> rows if fr2b fails.
- HEAT1_I on pp8 (n/hv8.sh): h8 N 22.1 mm/3 vias.  (iv) s8 pass A no link even with ivc's crossed slow items dropped; s8c cut 35.3 mm
  4 vias, 0 fast-bar intrusions (fastx.py), its via (66.65,46.9) pierces SNS_SCL U505 In3 (66.45,46.58)-(66.25,46.38) -> iv4.sh.
  (i) C381 removed (a) and C381 + R302.2's GND via removed (b): corridor still takes ONE net: H then S fails, S then H fails, both
  variants.  ic (priced cut for the second net) in iv4.sh.
- 17:3x HEAT1_I priced on pp8 (n/: hv8, iv4, iv5, hc):
  (iv) t1: S_RX_SEL U812 leg pass A 39.5 mm 3 vias only with SNS_SCL lane piece (72.6,62.2)-(68.8,66.6), SNS_SCL U505 In3
  (68.1,47.3)-(66.25,46.4), PPS_3V3 via (61.5,44.2)+In3 hop and router GND via (67.55,45.25) dropped (u0-u3: no smaller set links);
  THERM_N not needed.  Re-links with t1 hard: PPS_3V3 and SNS_SCL U505 no pass-A route (F/B/In3, and with In2: t3b, t5b); SNS_SCL lane
  piece dangles at (72.6,62.2) on pp8 already.  0 fast-bar intrusions.
  (i): C381 removed (+ R302.2 via): corridor still one net (iah/ias, ias2/iah2, ibh/ibs, ibs2/ibh2); ic cut for the 2nd net = (iv)'s route.
  C381 -> R301.1 copper path on filled pp8 5.19 mm 2 vias via In2 (C380 6.68 mm); its decap_plan vias are gone (C281 1.24, C737 1.26).
  Reverse (hc): S_RX_SEL in the corridor 26.7 mm/2 vias; HEAT1_I's cheapest cut 44.9 mm 5 vias through the same In3 gap (PPS_3V3, SNS_SCL U505).
- 17:4x coordinator: (iv)/(i) rejected; now (1) via-site study, (2) HEAT1_I's west endpoint out of the pocket, (3) 0-ohm jumper last
  resort; C381.1 B tie to R301.1's via approved for fr3.
  * C381 tie drafted: r10/c381tie/c381tie_fix.json, B 0.25 (65.1,58.84)-(65.7,59.6): laycheck 0, gnss_clear 0, C381->R301.1 path
    5.19 -> 1.85 mm (1 via) on filled pp8; INJ1_P B ~1.1 mm away.  Optional C380 F tie (64.92,57.59)-(64.92,58.69): 6.68 -> 1.10 mm, laycheck 0.
  * (1): part-cheap cuts for S_RX_SEL (PADC 20/60, pc20/pc60) never use the corridor; vsite: 270 free via cells already (pass A
    sees them); only FB850/R859 block cells alone -> no single-part move opens a 2nd corridor track.
  * (2): HEAT1_I west piece = Q501.3 (FET source) + R505.1 (shunt high side) + exit via (60.2,68.2); east piece from via (70.9,61.5)
    down x 78.4 to y 100, In2 west, to U407.19/R506.2.  Pocket walls: +5V_HEAT B 1.0 x 63.5 (y 61.9-67.6), P2C_CLK In3 pair x 63.65/
    63.95 (y 40.7-65.5, then SW), INJ1_P B y 60.9, LOOP1 B pair south.  With S_RX_SEL in the corridor (s0): w1/w2 pass A no link;
    cuts: south through R390/L390 (bias tee) 20.8 mm; wh/kc: B under R302/R301 (y 60.0-60.4) to a via east of P2C, In3 to the east
    piece = 14.4 mm, blocked only by C381.2's GND fan-out (re-sited) and the via spot under R301.2's pad.  k2: with R301 0.35 mm
    north -> pass A 16.0 mm 3 vias.  move_check R301:0,-0.35: courtyard overlap C380 0.082 mm2 (C380 can't go north: TX1_P F).
  * ws1 (running): west piece straight to the east piece's south end (x 63.9, y 108-116), no corridor.

## 18:0x 2026-12-15 -- a23f: HEAT1_I west end (item 2), F9PB_PPS_IN fix (fr2c), corrections
- fr2b (plan cfe074d5b92a) stopped at rails 17:59: only HEAT1_I in pieces; ISNS_CML and ISNS_RF "ahead of the sense lines: whole"
  (the U410.2 question closed). 2 F9PB_PPS_IN B rows refused: C482.2's fan-out lost (59.8,14.8) to SNS_CML's via (59.75,14.75)
  and went to (58.0,15.4). Fix (agent 24's proposal, my laycheck 0/0 on pp8 + my fr2b extract a23/r10/fr2b/fr2b_rails.json):
  local GND B 0.25 (58.9,15.95)-(58.3,16.1) to U406's paddle via; a23/r10/f7p/c482gnd_fix.json; folded as fr2c (f942a976c877,
  run PGID 2053430, chain 2052492, launched 18:00).
- CORRECTION: n_drop_s (built for the S_RX_SEL detour study) drops PLANNED rows of Net-(C401-Pad1) (via (61.3,64.5), F
  (61.3,65.0)-(61.3,64.5), In3 x 61.3 y 46.2-64.5) and Net-(Q501-G) (via (61.8,59.9), F (61.8,59.9)-(60.8,60.9)). hc/s0, h8, k3
  were all computed with them gone.  Kept (q_drop.json / pp8_q_model.json): h8 (HEAT1_I N, 22.1 mm) has 8 of 21 rows refused;
  k3 (south of C381) has no pass-A link, its cut pc1 crosses C401-Pad1's In3 run (1.3 mm) + via and Q501-G's via; r1 (C401-Pad1
  re-linked around k3) no link.  s0b (S_RX_SEL corridor, bend (62.45,59.22) off the Q501-D pour) is clean with them kept.
- C401-Pad1's descent (F x 61.3 over R505, via (61.3,64.5), In3 x 61.3 north) is the pocket's real wall; with +5V_HEAT's B/In3 loop,
  the P2C In3 pair, INJ1 and PLL_SYSREFREQ/G1_INJN to the south, R505.1 and Q501.3 are enclosed; a few-mm R505 move stays inside.
- wsc1-4: HEAT1_I south to the east piece's south part (63.65,107.85): 45 mm 4 vias, crosses PLL_SYSREFREQ via (56.6,70.0)+B and
  G1_INJN B (56.1,70.1-73.3) + 2 router GND vias (HARDNETS/HARDSLOW didn't change the cut). s2.sh (PGID 2054498) tests it: drop
  those, HEAT1_I pass A, re-link both.
- k-series (south of C381) leftovers: R301 0.32 N + C380 (-0.05,-0.06) courtyards clear; C381.2/R302.2/C307.2 share a GND via; S_RX_SEL
  tail B->via (62.75,58.0)->F to (60.7,58.0) (m2, 3.5 mm); GND via (62.2,59.3) banned by Q501-D pour (needs a re-site).
- 18:0x reported items 1-2 negative + correction + C381 tie to main. Coordinator: C381 AND C380 ties approved for fr3; price a 0603/0805
  jumper (HEAT1_I | HEAT1_I_ADC, jumper on the ADC side), first rule out part-free bridges (net_pocket blocks copper only, bodies
  never walls except RFWALL: settled).
- Jumper tests: j1/j2/j3 (one wall dropped each) pass A no link; j2c (+5V_HEAT B wall dropped) shows the B side needs FF_NTC_B_P/N
  (x 64.3/65.0) crossed too; j1c F over C401-Pad1 then squeezes C311.1 (fast) vs L390-Pad1 F end (0.01 mm short).
- jsearch.py (r10/jumper/): every 0603/0805 placement, F/B, 8 rotations, 0.05 grid, pads clear (0.2/+0.3 fast), courtyard clear, pad1 on
  a W-reach cell, pad2 on an E-reach cell (net_pocket REACHDUMP, my copy; backup net_pocket.py.bak_reach). Local box 46-82 x 48-80:
  0 placements strict and GND-re-laid. Closest W-E: F 1.63 mm (C401 hook to C311/L390 corridor, both too narrow for pads), B 2.75
  (across +5V_HEAT+FF_NTC_B_P/N), In3 1.77 (P2C pair).
- rs1-5: with router GND re-laid the W cell is large (x 34-63, y 34-69.5) but still sealed from the ADC side, whole board.
  rw.sh (PGID 2064557): whole-board reach maps -> jsearch2.py.
- 18:4x REPORTED to main: (a) part-free bridges settled (net_pocket walls copper only); (b) no 0603/0805 jumper site at the wall (jsearch
  0 placements strict + GND re-laid; whole board only on PPS_3V3 B y 37-45, W leg no link). Root cause: +5V_HEAT trunk loop (In3 from
  (57.6,56.0), B x 63.5, In3 to (54.8,76.8)) + C401-Pad1 + PPS_3V3 + P2C + FF_NTC enclose the cell. Without the +5V_HEAT loop
  HEAT1_I = h5h 17.0 mm 1 via (r10/moves/n/h5h_rowsA.json) but +5V_HEAT has no pass-A re-route (h5r/h5r8; cut h5c 59 mm, ~8 slow
  nets). Recommended: +5V_HEAT trunk re-plan by agent 24's rail tools; fallback south route (PLL_SYSREFREQ + G1_INJN).
- C381/C380 ties v2 for fr3: r10/c381tie/c38x_ties_fix_v2.json af46f3aebb53 (C381 tie stage local carrying R301.1's gen fan-out stub
  + via (65.7,59.6), per agent 24's fr2c lesson: a tie ending on a gen via needs its own via); laycheck 0/7 pp8 + fr2b, gnss 0.
- fr2c refused the same 2 F9PB_PPS_IN rows (the EP fill-via code reserves local rows unless named "GND" -> paddle via moved to
  (58.65,16.55)); agent 24's fr2d (15e47e7de9a3, 18:32) adds the via (58.3,16.1) to the tie (a24s/fr2/c482gnd_fix_v2.json).
- PGID lesson: net_pocket runs under `timeout`, which puts its child in its own process group: stop a script by its session's groups.

## 2026-12-15 18:42 (a23f): HEAT1_I In2 hop (coordinator's ruling: In2 through the +2V5_CML pour, under the B wall)
- net_pocket.py: NOPOURN=layer:net (that net's pour cells free for lines on that layer); backup net_pocket.py.bak_nopourn.
- r10/moves/n i2a (IN2_COST 3): 13.2 mm, 1 via, In2 11.1. i2b/i2c (IN2_COST 30/200): In2 10.57 mm, 2 vias: the least In2 on pass A (pp8, q_drop + s0b).
  i2d (GND re-laid model): In2 5.2 mm, 5 vias, but 11 rows refused by router GND on the real boards and an end via on a no-via cell: not pass A.
- Chosen i2c (r10/heat1i/heat1i_in2hop_fix.json, md5 92ba6fce179e, 11 rows): B (60.0,67.1)-(60.3,67.1), via (60.3,67.1),
  In2 (60.3,67.1)-(60.8,67.05)-(63.75,65.2)-(65.1,63.85)-(66.3,62.1)-(66.55,61.85)-(68.6,61.05), via (68.6,61.05), F to (70.9,61.5).
  Both ends on planned HEAT1_I rows (main stage). laycheck 0 refused on pp8_q_model (with s0b) and on fr2b_rails as is; 6 In2 rows BANNED 'pour +2V5_CML' (the exception;
  lay_slow leaves zones out, so it lays them). gnss_clear 0.
- pour_cut.py: +2V5_CML In2 pour 756.9 mm2 stays 1 piece (clearance 0.2/0.3, min width 0/0.25/0.40), loses 6.8-8.8 mm2, no new necks (2 cells).
- feedvia.py: U301.12's feed via (65.6,64.7) 0.605 mm edge from the hop, its ring 93 % pour after (i2a: 0.228 mm, 58 %: why not i2a).
- FF_NTC_B (B) in plan view: the hop runs under FF_NTC_B_P 6.4 mm within 0.5 mm (crossings (65.1,63.85), (66.3,62.1), (66.7,61.8), (66.9,61.7)), FF_NTC_B_N 0.19 mm edge
  min, 1.6 mm within 0.5; In3 + In4 (GND plane) between In2 and B. Nearest fast In2 tracks: CLK_Q2P 3.30 mm, G1_MQ 5.58.
- Fails the 5 mm In2 bar (10.57): reported, not sent to agent 24 until the coordinator rules.
- 18:43: the coordinator ACCEPTED the 10.57 mm In2 hop (the 5 mm bar was a proxy for pour wholeness; the real checks pass). Sent to agent 24 for fr3:
  heat1i/heat1i_in2hop_fix.json (92ba6fce179e) and c381tie/c38x_ties_fix_v2.json (af46f3aebb53), asking for a laycheck on fr2d's board and the plan-test checks
  (zone_pieces, dc +2V5_CML with U301, cavity, kicad_rails). Next: wait for a finished s301/s302 board (y 60-75 band study). No jobs running.

## 2026-12-15 18:56 (a23f): s301 open-net study (coordinator's top priority)
- build/rc3/a23/r10/open301/: s301.json / fp301.json (extracts of hardware/ and first_pass.kicad_pcb), pieces_s30x.json (kicad_pieces),
  REPORT_open301.txt (all tables). net_pocket.py: STARTPT/GOALPT (piece by point), REACH=1 (labelled free regions), DROPCLASS
  (freeze/frzrec/frzbox/railrow/sigrow/rsig/rrail/rgnd), NOKEEP, CLR/FASTX env. Backup net_pocket.py.bak_reach2.
- Findings: halo decides nothing; room on the final board for ATTB_LE, S_TRIG, TP_FF_B, SNS_SDA(U508.6-main); freeze closes 8
  first-pass pockets (U508 west pocket: box rails +3V3/+5V In2 + +3V3_PLL record diagonal; ATTB_LE/FC_RTS_OUT/U501D--: record rails);
  the rest are signal congestion (planned sig rows + router sig + router GND vias); free leads not a cause. f9 was a rework, not a like-for-like.
- Lesson: never gate a launch with cores_ok piped through tail (did it once at 18:5x; killed at once). Numpy jobs need OMP_NUM_THREADS=1.

## 19:2x escape rows for fr4 (the coordinator's ruling: Group C and B2 are mine; base fr3 d66076507526)
- Work dir r10/esc/.  plan_esc.py TAG NETS (em python): for each net, its pieces (pads, its planned copper on
  fr2d_rails.json, rows so far), net_pocket pass A from the largest piece to the rest (GOALPT=REST), ends anchored on a
  via / pad centre / planned centre line; the net's unplanned copper dropped (TAG_drop_NET.json).  Fallback per link:
  clr 0.20 F/B/In3, clr 0.16 F/B/In3, clr 0.16 with In2 (the In2 rule: logged "IN2 EXCEPTION").  Fast bar 0.30 always.
- net_pocket.py (mine) new: NOVIAPAD=1, POURX / POURVIA (match laycheck's pour bans: 0.07 / 0.50), FASTHARD=1 (fast and
  GNSS copper a wall whatever its source, CUT too), SOFTHARD=1.  Backups .bak_fasthard.
- Build order (gen/routes.py): gen copper, early/local/main plan rows (2905), pairs (4768), rails (4835), signals.  So a
  main row must keep off everything on the pairs board: PAIRS=pp8_pairs.json (full extract of runs/a24s_pp8/pairs.kicad_pcb,
  same placement 63c493743cb1 as fr2d).
- e1 (clr 0.20, In2 allowed): HEAT3_SET link 1, FC_RTS_OUT, ATTB_LE linked; rest walled.  ATTB_LE's via on Q503-D's pour
  (laycheck BANNED) -> POURVIA; e1b ATTB_LE clean.  esc1_fix.json verified: 0 refused, 0 crossed, gnss 0 -- but ATTB_LE
  16.9 mm and FC_RTS_OUT 4.5 mm on In2 break the In2 rule -> e2.
- cut2 (CUT, clr 0.16, pairs hard, FASTHARD): HEAT3_SET, TP_FF_B, U501D-- free; TP_REF_SQ (PLL_SYNC via 33.4,89.3),
  VbiasVARAC (DET_A B x 29.5), TP_FF_A (THERM_N B x 11.9), D402-K (TX_EN_3V3 via 10.4,64.4) cross one planned slow item.
- e2 (all 9, no-In2 first, 0.20 then 0.16): session 2101082, running.

## 19:3x escape rows, parts 1 and 2 SENT (agent 24 + coordinator)
- part 1 r10/esc/esc_fr4_part1_fix.json 34cae79e93b6: new HEAT3_SET, FC_RTS_OUT, ATTB_LE, U501D--, TP_FF_B, TP_REF_SQ,
  U102-VbiasVARAC; fix SNS_SDA (In3 diag re-joined), PLL_SYNC (via moved), PLL_SYSREFREQ (2 re-joins, one 12.8 mm detour).
  Coordinator: approved (In2 uses outside pours; the PLL_SYSREFREQ detour).
- part 2 esc_fr4_part2_fix.json 821518b2902f (on part 1): new TP_FF_A, D402-K (134.4 mm, 8 vias, In2 18.2 exception,
  q4: box margin 14, FF_NTC_A_N's leg left as a wall); fix THERM_N (B column jogged to x 12.08, y 70.08-71.92),
  TX_EN_3V3 (via), VIO (2 In3 re-joins).  pair_bar on the model (v7_model.json) == fr2d: 29.17/68.66 mm, abc PASS,
  328.34 mm^2.  Coordinator's bar: the sense pair untouched or pair_bar in full, else price a D402 move -- not needed.
- Checks of parts 1+2 (verify2.sh v8): laycheck 0/290 refused, 0 crossed; gnss 0; fast gaps >= 0.30; all 9 WHOLE,
  blockers' piece counts unchanged (pieces_chk.py).  THERM_N's row of record 0.200 from INJ0 via (11.4,63.9): reported.
- Tools (mine, r10/esc): plan_esc.py (fallback clr .20/.16, no-In2 first, mode D last; XFIX re-draws: drop/keep/join;
  LONE one-link mode; BASE_JSON/PLAN_JSON), mkx.py (cut crossings -> drop/keep/gap; --shift jog; --only), verify2.sh
  (merge fixes, apply_fix board+plan, laycheck, gnss, fast gaps), pieces_chk.py, mkmodel.py (rows laid for pair_bar).
- net_pocket fixes: CUT prices / lists vias through slow+router copper on other layers; ADDROWS vias join the net's layers.
- Running: g2 lone-pin links (session 2115634) on v8 (parts 1+2 applied).

## 19:44 escape part 3 SENT (CML_SNS_A); the rest are band crossings
- esc/esc_fr4_part3_fix.json (md5 53418249e834) = g4_cml_fix.json. CML_SNS_A: 28 rows, 19.1 mm, 2 vias, from (23.9,69.8) to (32.1,76.7). v10 = fr3 + parts 1-3: laycheck 0/318, gnss 0, pieces WHOLE, pair_bar unchanged.
- plan_esc.py: PREOWN=1 (the net's board copper that is also on pp8 counts as its own), LONEGOAL (link to the piece holding a point; box spans both ends ±MARGIN), BOXOVR (box set by hand), GRIDP. cut.sh takes GOALX. mkx.py drops gap ends shared by two dropped rows. New: pieces_map.py PLAN BOARD NET [ROWS] (pieces with pads and boxes).
- S_TRIG needs nothing (fr3's lane-1 r10 joins it). SNS_SDA U410.7: blocked west (SCL U505 In3 row vs a via at about (66.4,46.9): R508's B pad, +5V In3 and the GND via (66.70,46.14) leave a 0.896 mm gap against 0.91 needed) and east (J801 GND pin on In2).
- PPS_3V3, R_GA, SZG_SDA, S_ALERT_N, VIO and THERM_N U505: planned rows stop on both sides of y about 30-66 (gaps in the report to the coordinator). Next: a band capacity scan, then corridors opened by re-drawing S_GNSS_EN, S_RX_SEL and Q504-G (west) and C401-Pad1 (east). Asked agent 24 for B1's rows (VIO, THERM_N overlap).
- Runs g3-g10 and cuts g3-g9: all ended.

## 20:04 part 4a SENT (SNS_SDA U410.7); band capacity scan and the options priced (analysis only, nothing re-drawn)
- esc/esc_fr4_part4a_fix.json (md5 425d93d63279) = g11_sda_fix.json: the SDA link (g5), the THERM_N U505 fix (g5), SNS_SCL U505 re-drawn (3 rows out, 4 in), and the plan's "GND" entry + via (67.05,46.20) + F 0.25 tie to C858.2 (replacing gen's fan-out via (66.70,46.14)). v12: laycheck 0/363; 1 carried-over keep-out ban; SDA 5 to 4 pieces. Checked on fr2d_rails_c858.json (that fan-out removed); verify2.sh takes VBASE.
- esc/band_scan.py TAG [Y0 Y1] (env NB8, ONLY_S1, WHATIF, BRIDGE): node-capacity max-flow N-S across the band. y 30-66 on v10/v12: S0 0; S1 11 (4-neighbour) / 18 (8-neighbour). Demand >= 17 (7 planned crossings + 10 gaps). Outputs band_v1[02]_nb[01].txt; gap_side.py; pieces_map.py.
- Priced (Δ S1, 4-nbr/8-nbr): +5V In3 run shifted east to x 18.6 +1/+3 (dc estimate +4 mOhm; dc.py can't solve +5V on the rails-stage JSON); west GND vias (TX0's fence at x 14.52 and 16.5, plus C763.2's in-pad via) +2 each, all five +6/+5 (next limit In3 x 13-15, y 55-59); middle fence gaps: single (36.40,61.00) +1, (39.20,64.60) +1, 14 pairs <= +1; LEDs D402/D403 to (31.75,111.25)/(28.5,111.25) demand -2 (move_check clear, near_audit PASS); U407's nets crossing: 8 now, 41 if north; expander demand -3.
- wiv/ (single and pair what-ifs) and dc5v/: done. No jobs running.

## 20:11 coordinator's decisions on the band options
- Option 2 adopted: placement 10f8 = 10f7d + D402 (31.75,111.25), D403 (28.5,111.25). Files in r10/led/: placement_rc3_10f8.json (05e7a547157a), moves_10f8.json (e3bb81b3fa58), move_check_10f8.txt (courtyard and copper clear), near_audit_10f8.txt (PASS 116/116, NTC 2/2), led_10f8_fix.json (23f7ca176c29): drops D402-K's run (65 rows), ESC D403.2, D403-A leg r10; new LED links 8 + 5 rows ending on ESC R439.2/R440.2's vias. Model: esc/v14_board.json (fr4c on the rails base, LED pads moved, their old copper out), v14c_plan.json, v14c_rows.json. laycheck: LED rows clean; ESC R440.2's via no-via-cell ban carried over from fr3.
- fr4c reproduced exactly as esc/v13_plan.json (865661760abe). Its scan: S1 19/24. B1 v3 dropped +5V's west In3 run, which is the "remove the +5V run" what-if.
- Correction: band_scan counted an empty net (J1/J403 NC pins) in demand. Demand is 16 on v12 and 14 on 10f8 (fixed; .bak3).
- 10f8 what-ifs (w14_*): base 19/24; 1b 19/24 (0); option 4 21/25; 1b+4 21/25. So 1b is dropped and option 4 is slack only. Geometry: r10/band/opt4_geometry.json.
- Next: the band design on 10f8 (14 nets incl. VIO, which agent 24 hands me).

## 20:23 band design under way (coordinator: approved; agent 24: THERM_N split agreed)
- Real capacity (10f8 model, S1 by re-plan set, 4-nbr/8-nbr): 14 nets only 2/5; +THERM_N 12/15; +THERM_N+FF_NTC_A 17/21 (= with B1's three U508 escapes fixed); all planned 19/24. Reported.
- THERM_N split with agent 24: mine = "THERM_N U505 piece south link r10 fr4", the U505 piece's E-W run / every other THERM_N band row, therm_fix's column + my part-2 jog (0.30 from INJ0_N via (11.4,63.9)); theirs (fixed) = THERM_N/SNS_SCL/SNS_SDA U508 escapes (THERM_N's ends at (15.6,45.8): tell them if that start moves), +5V feed. THERM_N one piece, no loose ends.
- Coordinator's conditions: FF_NTC_A re-plan passes pair_bar in full (before: P 29.17 mm, N 68.66 mm, legs together 1 %/0 %, loop 328.34 mm2, a/b/c PASS); report S0 leftover with and without option 4; if under +3 (4-nbr) even with option 4, say so (expander to the owner, 8 layers).
- Starting model v15 (r10/band/mkdrop.py on v14c): 243 rows dropped (re-plan set's rows in the west corridor x<=23.5 y 26-70, THERM_N's in y 28-68; agent 24's entries kept). v15 S0: 15/19, all 15 paths in the west corridor; option 4 adds 0 here.
- band_run.py (r10/band): per step plan_esc with the current S0 flow paths reserved (dummy RSV rows) except the chosen one, then a flow re-scan; a step losing more than its allowance is undone. Pass 1: bd1 (steps1.json), session PGID 2152438.

## 20:53 band design passes; small fixes sent; option 4 dropped
- Sent to agent 24 (both in fr5's trial compose): esc/esc_fr4_part4a_stage_fix.json (977a2796c11d; C858.2 tie moved to an early entry "GND C858.2 tie r10 fr5"), r10/led/led_10f8_b_fix.json (22b514c91021; early "GND D403.1 tie r10 10f8" F (27.712,111.25)-(27.1,110.85) + via, SZG_SDA via (32.1,112.1)->(32.1,112.2) with a squared F end; laycheck on pp9 0/8, 0 bans). Agent 24 moves its +3V3 pocket via (24.4,70.8) 0.05 mm.
- Option 4 dropped by the coordinator (0 gain on the design model v15: 15/19 with or without).
- FF_NTC_A pass-1 result accepted (pair_bar PASS, loop 272.24, P 28.68, N 55.55, together 6/6 %). A pass-2 N leg only if pair_bar stays whole.
- bd1 (pass 1, v15): FF_NTC_A P/N, TX_EN_3V3, SNS_SCL, SNS_SDA whole at 0 flow loss; S_RX_SEL / PPS_3V3 / S_ALERT_N no link with all reserved; THERM_N kept with flow 15->14 but U505.3 left apart (the drop rule removed THERM_N U505 / the middle trunk). 
- bd2 (pass 2, v15b = mkdrop with THERM_N W-only + "FF_NTC_A_N leg r10b" dropped whole; steps2.json: S_RX_SEL first, wide boxes (margin 40) for PPS_3V3/S_ALERT_N): running in parallel.
- Deliverable when done (coordinator): S0 leftover, every band net's pieces, laycheck / gnss_clear / fastbar / rail_ends on the composed plan, rows file + md5 to agent 24 for fr5; name PPS_3V3/S_ALERT_N if still open and where the last wall is.
- 21:06 bd1/bd2 stopped (reserved 0.45 vias next to lattice paths made free paths unfollowable); bd3 = pass 2 with 0.3 mm layer-change markers, session PGID 2167268. Pass-2/3 N leg: pair_bar PASS, N 45.15 mm, loop 234.10, together 6/7 % (keep).
- R512.1 sealed (fr4 gate) on 10f8 too: r10/led/r512_10f8_fix.json (75d21c877bea): U501D-- esc hop (In3/via (32.6,112.6)/F/...) replaced by an In2 link (In2 exception) and a new "Net-(R512-Pad1) esc r10 10f8" (13 rows, R512.1 -> U503.4's fan-out via (37.1,104.8)); laycheck 0/29 on pp9b, 0 bans, gnss 0. Sent to agent 24 (noted the right-angle In2/In3 crossing PWM vs U501D--, ~8 fF).
- 21:23 Lesson: an unreserved crossing can wall the corridor (S_REF_MON unreserved: flow 14 -> 1); a lone free lattice path is often unfollowable (layer changes need 0.46 to a neighbour). band_run.py now tries candidate free sets (nearest 3 paths, each alone and with its nearest neighbour) until one stays within the allowance. bd3 stopped; bd4 (fr5t2 model v16b; rebase.py builds a model from any plan) resumed with steps3.json (THERM_N: a join step U508 tail (15.6,45.8) <-> main end (12.08,70.1) via band/therm_join.json, then the rest with every channel reserved). plan_esc: a join with no drop/keep writes a new entry (.bak_join).
- VIO for the final report: J1.39 source; south loads U105 SN65LVDS2 VCC (ICC 7 mA max, no load), R437 10k, R151 20k pull-ups, C139; compute drop on the final path.

## 23:04 band pass bd4 ended; model fixed; b6 running
- bd4 (fr5t2 model v16b, steps4): closed FF_NTC_A P/N, TX_EN_3V3, SNS_SCL, SNS_SDA (0 loss each), THERM_N (1 piece; 15 -> 13).
  Every crossing candidate for S_RX_SEL (U812.9), PPS_3V3, S_ALERT_N, VIO, S_REF_MON, SZG_SDA, SZG_SCL, R_GA was REJECTED
  (2-4 lattice channels each vs allowance 1); SNS_CML never linked from U406.8 (margin 8). Cause: the 13 lattice paths are
  a 0.3-pitch In3 staircase bundle; real routes cut corners / add vias. SLOWCLR 0.1499 vs 0.16 tested: no change (13 / 11).
- Composed check (band/compose_band.sh RUN -> band/cmp/): bd4's SNS_SCL band rows failed laycheck (via (32.1,4.4) 0.128
  from TX0_P In3 lane; 2 rows on fr4 In3 keep-out at (67.7,47.2)) -- plan_esc used pp8_pairs + fr2d bans, model board v14
  lacked pp9's lanes. Fixed: plan_esc PAIRS_JSON / BANS_NPZ env, band_scan BANS_NPZ / SLOWCLR env (.bak6, .bak_pp9).
- bd6 = bd4 less SNS_SCL band: composed on plan_fr5t2: fix be70184fe4b4, plan 788492a0edf4, laycheck 0/235 0 bans,
  rail_ends = fr5t2's, gnss_clear 3 OUT (fr5t2 4; TX_EN_3V3 / G1_INJP / G1_VT pre-existing), fastbar 215 (fr5t2 230).
- b6 model = cmp/pp9_bd6 board + cmp/plan_bd6 + rows (fr5t2_added + bd6 band); S0 13. pair_bar on b6: PASS, P 28.68 /
  N 45.15 mm, together 6 / 7 %, loop 234.10 mm2. In2 exceptions logged by plan_esc for FF_NTC_A_N, S_RX_SEL, TX_EN_3V3, SNS_SDA.
- b6 running (session 2206228; band/steps6.json; BEST=1 best-of-candidates; round 1 allow 3, round 2 any loss).
- Interim report sent to the coordinator 23:0x.

## 23:35 honest capacity, the bus, and the options priced (analysis only; nothing changed on the design)
- b6 kept SNS_SCL (whole, 0 loss); stopped: S_RX_SEL's open piece U812.9 (x 70-74 y 60-70) is a local east link, not a
  corridor crossing. b7 (session 2208975, steps7) continues: 8 crossings, S_RX_SEL last alone ("none", m20).
- Honest capacity (esc/cap_*.py, bus_geo.py, bus_lay2.py on bus0 = b6 after SNS_SCL): corridor x<=24 In3-only y 42-64:
  8 at 0.4 lattice / 11 at 0.3 / <=16 at 0.2; rigid bus 6; constructive bus (bus_lay2, real vias, look-ahead) 6, ceiling 9.
  The binding cut is the north mouth x 11.5-17.5 y 29-34 (TX0 lane + vias, +3V3_RF box rails, +2V8_GNSS, BME_SDO, SNS rows).
- East x 56-78: 0 free; S_TRIG+SNS_SDA removed frees 1 at 0.15 gap only. Pinch keep-out = In2 CLK_Q0P/Q0_N pair E-W
  (gain 0); neck = G0_O1 GNSS on In2 N-S x 22.3 (gain 0).
- Priced (wi/*.json, wi/price.out, combo*.sh): Y1 (VIO stub + mouth stitch via (12.1,32.3) + +3V3_RF out of mouth) 8;
  Y4 = Y1 + B walls + In2 rail channel + 11 corridor stitch vias: 10-11 (ceiling 11). Table sent to the coordinator 23:3x.
- Tools: band_scan KEEPCLR / ZONECLR / WHATIF_ANY / layer in WHATIF (.bak7); bus_lay.py, bus_lay2.py; pieces_map9.py
  (PAIRS_JSON; pieces_map.py still pp8: VIO 3 pieces on pp9 = the stub).

## 23:55 set Y7 -> bus z0 laid (8 slots, no gen change); links planning (band_run zb)
- Coordinator adopted Y7; agent 24 tagged the 12 vias: only the 3 edge-stitch vias (12.1,32.3) (19.8,33.8) (23.4,33.8) move with
  a local bus; TX0_GND x4 (rc3_split, gen change), UB_FENCE x3, G0_O1 fence x2 held.  Gen's stitcher (stitch.corridors) runs only
  in refill_only; pairs-stage fence/return/fan-out vias search the grid as it stands -> bus rows at stage "local".
- esc/mk_y7.py (VMOVE edge[,tx0], DROP2B) builds z0/zt models; z0 = bus0 - VIO stub - 3 edge vias + the +3V3_RF via jog
  ((14.6,30.6) -> (13.2,29.3); laycheck 0 refused).  bus_lay2.py (look-ahead, BANBOX, TIE short/west/east/rN): z0 8 slots
  (ceiling 9), zt 7-9 (10).  B walls not needed for z0.
- Bus: wi/l2_z0_r3.json -> bus_merge -> bus_smooth (45 deg) = wi/bus_z0r3_s.json, 182 rows, laycheck 0/182.  bus_pick2.py
  assignment: PPS_3V3 s0 (outer), S_ALERT_N s6, VIO s2, S_REF_MON s4, SZG_SDA s5, SZG_SCL s7, R_GA s1, SNS_CML s3.
- esc/y7bus_fix.json v1 (bus + +3V3_RF jog), md5 5715331bf01f, sent to agent 24; recount sent to main 23:5x.
- band_run zb (steps band/steps_zb.json, session in a23f_pgids) links pins to slots; zb_*.start = the pre-link model.
- b7 stopped 23:36.  NOTE to self: no pgrep -f even read-only (slipped once 23:4x, killed nothing).

## 00:2x the exit past J202 is the wall (7); fast S_REF_MON costs a slot
- zb (assignment by coupling) stopped: greedy links capped the south fan-out.  zc = same slots, assignment in the south
  fan-out's planar order (SZG_SCL s3, SZG_SDA s1, VIO s4, S_REF_MON s2, R_GA s5, S_ALERT_N s7, PPS_3V3 s6, SNS_CML s0); session in
  a23f_pgids; SZG_SCL whole; SZG_SDA south (U407.46) and SNS_CML south (R481 pocket x 24-46 y 62-73) fail.
- ceil_y.py: flow y30 -> 66 / 68 / 72 / 76 = 9 / 7 / 7 / 5 (x<=24), 10 / 7 / 7 / 5 (x<=40).  Min cut 7 In3 cells (8.4,64.4)-(6.0,66.8)
  between the CLK pinch keep-out corner and J202 (TP_FF_A, 5 THT pads x 3.5-8 y 69.2-73.5); In2 +2V5_CML pour + rails x 0-14; B
  HEAT4_I / Q504 / L289 / L290 / pour 11; F +3V3_PLL, TX_EN_3V3, L289, SNS_SDA band.  Reported to main with options (move J202,
  In2 channel, hand fan-out <= 7, expander + 8 layers).
- S_REF_MON = 125 MHz LVCMOS (U105 out): main ruled it fast (0.30 except VIO).  bus_relay.py: S_REF alone no room; S_REF+R_GA+SZG_SCL
  -> S_REF fits (48.4 mm 1 via) and R_GA doesn't: 7 slots.
- In2 above the bus: no pour (bans zone_net '' over >98 %).  VIO drop 0.82 ohm / 6.6 mV @ 8 mA (vio_drop.py zb).  U105 SN65LVDS2
  needs VCC 2.4-3.6 V (agent 24): a 1.8 V VIO doesn't run it.
- Tools: mk_y7.py (VMOVE/DROP2B), bus_lay2 (BANBOX, TIE rN), bus_merge, bus_smooth, bus_pick2/3/4, bus_assign, bus_relay, mkv2,
  coup_rep, vio_drop, endplot, ceil_y; band/compose_v2.sh.

## 00:2x SNS_SDA exit re-plan; fast-gap count 7
- SNS_SDA band's exit diagonal re-planned (zs_sda: 9 rows 11.6 mm 2 vias, F under/west of J202; laycheck 0) -> model zs2.
  ceil_y zs2 (x<=40): y66 10, y68 10, y72 9, y76 3.  J202 removal alone changed nothing (7).
- R481 at the shunt: agent 24 pi dc 27.9 mV FAIL; asked for sense points by U201 (C298.1 C205.1 U201.12 R295.1 C206.1).
- zs2 bus (no fast gap) 8 (ceiling 9); zs2t (TX0_GND out) 7-8 (10).  Fast gap (band_scan EXTRA_FAST, bus_relay S_REF first, then
  bus_lay2 MAXS 8): 7 total in zs2, zs2t, zs2v (pinch GND vias (8.3,59.8) (6.2,61.3) out; ceiling after S_REF 8, laid 6).
  Pinch with the gap: In3 y 60-61 x 5.6-9.2.  Reported to main (option: R_GA at 0.16 if agent 24's crosstalk allows; or expander).
- zc (obsolete model) still running: SZG_SCL, PPS_3V3 whole; SZG_SDA S, SNS_CML S, S_ALERT_N N (R426.2), R_GA (R425.2) failed.

## 00:2x main's rulings: 8 slots no fast gap; R481 beside U201; links on zd
- Bus: wi/l2_zs2_r6.json -> merged -> smoothed on zd0 = wi/bus_zs2r6_s.json (426 mm).  South order (ORDER2) SZG_SCL SZG_SDA VIO
  S_REF_MON R_GA SNS_CML S_ALERT_N PPS_3V3; assign {"SZG_SCL":1,"SZG_SDA":7,"VIO":6,"S_REF_MON":5,"R_GA":2,"SNS_CML":3,"S_ALERT_N":0,"PPS_3V3":4}.
  S_REF_MON nbrs: VIO 38.8 side, R_GA 24.1 side, +3V3_PLL 4.6 bs, SZG_SCL 2.6+1.2.  (nbr_rep.py MODEL BUS ASSIGN NET)
- R481 10f9: ["R481","at",13.6,68.34,90,"B"] (move R481:-30.766,-3.11,270; move_check clear).  mk_zd.py zs2 zd0 moves it, drops SNS_CML
  y>40.  Stub "+2V5_CML R481 sense r10 10f9" 3 B rows to C298's via (13.5,66.2).  laycheck bus+stub 0/202.
- zd = bus_assign(zd0) + stub; zd_*.start copies.  Links: zd.sh, steps ../band/steps_zd.json, session 2235887, monitor b7waxu5xc.
- Agent 24: R154 (Rs on S_REF_MON at U105.5, net REF_MON_SRC) in rc3_11/10f9; spot to come -> re-plan S_REF_MON's U105 end.
- 00:3x v2 machinery: mkv2.py (zd; fixes +3V3_RF jog, SNS_SDA exit 6/9, SNS_CML south 24, S_REF_MON (22.0,88.5)-(22.0,88.8); new: bus 8,
  band links, SNS_SCL band (east end moved out of the In3 keep-out to (67.6,47.1)), R481 stub, R154 end rows).  compose_v2.sh with
  MOVE_R481=1 ADD_R154=1 (move_r481.py, add_r154.py on the pp9 board; rows_on_board.py before rail_ends).  Trial v2t (no links):
  laycheck 3 refused (SNS_CML bus via vs edge-stitch GND via (19.8,33.8): moves in gen) + 2 bans (+3V3_RF jog on +3V3 pour, known);
  gnss_clear 3 OUT (pre-existing); fastbar: 0 new hits on v2 rows; rail_ends = fr5t2 (16/10/1).
- zd pass: SZG_SDA whole, SNS_CML whole, S_ALERT_N north joined (2 pieces: south link to U407.17 piece (52.5,74.6) left).

## 00:5x zd pass ended; ze re-links
- zd: whole SZG_SDA, SNS_CML, R_GA, S_REF_MON (176.7 mm, edge detours); split VIO (C905.1), SZG_SCL (J1.1), S_ALERT_N, PPS_3V3, S_RX_SEL.
  Wall: south fan-out; S_REF_MON's south link took J202's west channel (SCL's only way); VIO must via across 5 slot ends.
- prune_dead.py (T-joint aware) + apply_dead.py: zd -> wi/ze0 (20 dead rows).  mk_srn.py: S_REF_MON's links + north route + J1 stub out.
  add_r154 + R154 rows on ze.  net_pocket.py: SELFFAST=net list (0.30 from all non-GND tracks/vias, both ways), EDGEFAST 1.1 for them.
- ze pass: SZG_SCL, VIO, S_REF_MON (x2 rounds) then S_ALERT_N, PPS_3V3 m50; session 2253210; monitor b895o60u3.  zd_*.json.end saved.
- R154 at (22.7,88.95,90,B), rc3_11 frozen, 10f9 md5 371e4a9b178d; R_GA crosstalk passes (no cap).  pp10 running (agent 24).
- Agent 24 wants: S_REF_MON ordered segments R154.2->J1.23 (layer:mm, vias between, stubs); R_GA full-net coupled totals.

## 01:0x-01:3x south fan-out zone designed as a whole (main's queue item 1)
- zone_fan.py (PathFinder, 0.1 grid, 4 layers, through vias): strips the 8 nets' band rows wholly in the zone and bus rows south of
  YCUT 60 (crossing rows clipped), then routes every slot end to its other pieces (S_ALERT_N, PPS_3V3: the zone's east edge).
  Masks: laycheck's bans (keep, pours w/2+0.16, no-via = novia_pre & ~vianovia_pre, via pours zone_bv), J202 hull as an RF wall,
  copper clearances; vias need only the via masks (not every layer's track mask: that bug hid the only via pockets).
  The zone is via-starved: novia_pre covers almost all of x 1-20, y 58-90 (F keep from y 74.5; part pads); pockets ~(4.1-8.5, 67-69),
  (12.6-13.4, 69-71), (7.7,73.5), x 0.6-1.3 strip, (12.5-16.5, 82-85).
- zone_fan2: ruled pairs only near the bus end (OKBAND); S_REF_MON 0.30 from non-GND pads too.  zone_fan3: single-net mode
  (SRCPT point, TGTPAD pad, STRIPJSON rows, OKPT discs of slow rules).  zone_fan4: gap classes 0.16 / bus 0.25 / fast 0.30.
- Tools: zf_model.py (result -> model with "<net> fan r10 10f9" entries), zf_check.sh (laycheck --bans + pieces), zf_sum.py, zf_plot.py,
  sref_clear.py (S_REF_MON gaps < 0.30 to non-GND, edge gap).
- Results (zone 0-20 x 58-90; every one 0 conflicts):
  d (VIO/R_GA slow to S_REF_MON): laycheck 0/111, pieces 1 (SCL SDA VIO R_GA SNS_CML), S_REF_MON 1 via, but R_GA 50 mm 3 vias + 10 mm In2
     and R_GA-S_REF_MON coupling 29.9 mm (min 0.17).
  k (VIO slow everywhere, R_GA 0.30 off the bus end): laycheck 0/109; S_REF_MON 3 vias (B jog under R_GA), VIO 2, R_GA 1 (28.4 mm);
     R_GA-S_REF_MON 19.7 mm at 0.25; but VIO at 0.18-0.20 from S_REF_MON on the jog.
  l (zone_fan4, VIO at the bus gap 0.25 everywhere): running.
- North part: srn.sh (zone_fan3, zone 6-48 x 0-38, from via (16.4,32.8) with the 3 F bus rows stripped, or from (12.8,30.0); J1.23).
- 01:4x l: VIO 4 vias (0.25 to S_REF_MON costs). m (zone_fan4, 6 nets, zone 0-26 x 58-104, VIO bus gap everywhere, R_GA 0.25 near
  the bus end only): 0 conflicts, laycheck 0/86, pieces 1 (SCL SDA VIO R_GA SNS_CML); vias SCL1 SDA1 VIO0 S_REF_MON1 R_GA3 SNS_CML1;
  R_GA hops VIO and S_REF_MON on a 1.8 mm B jog; S_REF_MON-VIO 52.4 mm, -R_GA 18.4 mm (0.25).  Reported to main (milestone).
- S_ALERT_N/PPS_3V3: bus r6 brings them down x 16-18.8 then west into the corridor to y 66 though both go east.  zone_fan6 CUTN
  cuts them (S_ALERT_N y 52, PPS_3V3 y 55.6); run n = m with them cut (session 2269785).
- East gaps (plan-of-record pieces, east.sh / zone_fan5 SRCPIECE/TGTPIECE): no path; cutpath.py: both need a via F->B near
  (62.7-62.9,51.9) (+3V3 box rail In3 x 63.1, S_RX_SEL In3 x 62.2, R507.2, TX1_P F x 63.42); PPS_3V3 pocket's free via spots are in the
  Net-(Q501-D) B pour (blocks vias).  via_wall.py prices via spots.
- S_REF_MON north: 0.30 everywhere -> no path (J1.23 pocket sealed: reach.py).  srn2.sh: slow rules within 2.5 / 4 mm of J1.23.
- Agent 24 (01:3x): r11 entries stage early (done in mkv2.py, .bak2); +3V3_PLL U105 row stays in their r11_fix; told them
  (20.1,86.6)-(22.0,88.5) is S_REF_MON's live R154.2 chain.

## 2026-12-16 ~01:55 (agent 23f) v2 sent; S_REF_MON north under the RX point-approach ruling; J1 pin-swap trials
- v2 = r10/esc/y7bus_v2.json md5 e667e2980a68 (mkv3.py wi/zfs): 25 new entries / 495 rows (PPS_3V3 east in, its bus slot out;
  fan-out m; R154 pair stage early); fixes +3V3_RF 9/4, SNS_SDA band 6/9, R_GA 8/0, S_REF_MON 33/0, SNS_CML 24/0, SZG_SCL 7/0
  (dead branch), PPS_3V3 1/0 (dead stub).  SNS_CML's band hop re-routed around fr5's GND via (12.1,32.3) (wi/cml.json, 3 vias,
  In2 3.3 forced).  Composed (band/compose_v3.sh v2b + agent 24's p3v3_x63_fix, bans wi/bans_q501pb.npz): laycheck 2/710
  (SNS_CML vs (19.8,33.8), accepted class) + 2 Y1 bans, 0 cross; gnss 3 known; fastbar 205 (0 new); rail_ends = fr5t2.
  Sent to agent 24 with pieces and S_REF_MON / R_GA neighbour tables.  PPS_3V3 bus fallback: wi/pps_bus_fallback.json.
- Coordinator ruling: one point approach (via or <= 1 mm) at >= 0.20 to RX0/RX1 lanes; price VIO move + via ~(36.3,19) + In2/B
  entry; fallback analysis: J1 pin swap.  zone_fan8.py = 7 + RXN/RXGAP/RXPT + GENERIC (multi-net, largest piece = source) +
  SRCSPEC "NET:x,y,r:PAD".  cutpath2.py: cheapest path crossing only movable copper (slow signals / rails), THRU "x,y".
- (2) as asked does not close: every via site at (35.9-36.6, 18.3-19.3) sits on the +5V F rail (35.3-37.0, 19.3, w0.3); north of
  it In2 is the RX0 pair itself and B has S_PPS_F9PB's and PPS_3V3's diagonals.  cutpath2's cheapest legal-if-moved path is
  western: B 29.5 | via (29.4,11.4) | F 8.3 | via (34.8,7.8) | In2 6.3 (between J1's pad rows) | via (40.7,7.8) | B 1.8, moving only
  slow signals (S_ALERT_N band, S_GNSS_EN, S_TRIG, ISNS_3V3, S_PPS).  srn6 (those ripped, PathFinder): 5 cells S_REF_MON/S_TRIG;
  srn7 strips S_TRIG's west detour at J1 too.  swap_run.sh: 17 pin-swap trials (mkswap.py), results wi/sw<pin>.*.

## 2026-12-16 ~02:20 (agent 23f) west route approved and handed over; east gaps analysed (low priority, nothing handed over)
- Coordinator approved the west route; pin swap dropped.  Handed to agent 24 for fr5b: r10/esc/y7bus_v2n.json md5 e521dfde7566
  (north_fix.json f062d83bf4dc).  It also drops S_REF_MON's dead 8 mm B chain (12.9,78.4)-(17.6,84.0) (agent 24 found it too) and
  ends the north route on gen's J1.23 escape (B stub + via (40.75,12.4)) instead of a new via (41.4,12.2).  S_REF_MON R154.2 ->
  J1.23: 135.2 mm, 6 vias, B 40.8 / In3 76.6 / F 11.3 / In2 6.4, no off-path copper (sref_walk.py; path esc/sref_path_v2n.json
  0ba063112671).  Composed v2n2: laycheck 2/801 (accepted), gnss 3 known, fastbar 205, rail_ends = fr5t2.  Couplings settled
  (agent 24: +3V3_PLL broadside 4.6 mm -> spurs ~-92 dBc, no action).
- East gaps (coordinator: router first on fr5b's seeds; no plan change; PPS_3V3's link stays; keep rows on file, don't hand over):
  * S_RX_SEL -> U812.9, PPS_3V3 fixed: north approach crosses U301's R-pin mesh (Net-(U301-R), 9 pads) and HEAT1_I's In2 hop;
    joint re-route (rs4/rs7) leaves 16-17 cells S_RX_SEL vs Net-(U301-R) after 40-60 iterations.  South approach (B | via
    (59.4,66.8) | F | via (65.1,69.1) | In3, 21.7 mm) pinches diagonally at (58.8-59.1, 66.3-66.6) B and (60.0-60.1, 67.5-67.6)
    F between fast copper: INJ1_P via (59.4,66.05), G1_INJP via (58.44,66.8), U104-OUT1_P via (58.8,67.3), LOOP1_P/N B pair,
    P2C_CLK_P pad C137.2.  If PPS_3V3's tail could move, the joint route closes (east3: S_RX_SEL 22.8 mm / 4 vias) but PPS_3V3's
    tail grows to 14.2 mm / +2 vias - not proposed.
  * S_ALERT_N -> U407.17's piece: north tail walled by an In2 keep-out/pour at (76.9,65.4-65.8) (+ SNS_SDA / S_TRIG at the
    only via site (77.7,64.4)); the (52.6,74.7) approach uses the same (59.4,66.8) pinch.  No planned fix found yet.
- zone_fan8.py: GENERIC now joins every target piece (sequential multi-target); cutpath2.py HARDN (immovable nets);
  cutpath_sq.py lists diagonal squeezes (why PathFinder refuses a path cutpath finds free).
- Next (higher priority when it comes): fr5b seeds' open nets, one copper class at a time (as open301).
- 02:3x: agent 24's r481_fan_fix.json (b44512408a7d) adds gen's C298.1 fan (B 0.25 (14.2,65.2)..(13.5,66.2) + via (13.5,66.2))
  to my "+2V5_CML R481 sense r10 10f9" entry so R481.1 is not fanned (THERM_N's 3 rows at (12.7,67.4) were refused on fr5).
  Checked on v2n2 + fix: laycheck 0/9, 0 banned, 0 cross.  Accepted (kept in my entry).  CLK_Q2 lane back on its old vias.

## 2026-12-16 07:0x-07:5x (a23f): s501/s502 open nets + fr5c's KiCad conflicts (coordinator DECISIONS 143451c)
- Work dir build/rc3/a23/r10/open501/.  Extracts s50x.json / fp50x.json (final / first pass), fr5c_rails.json; pieces_s50x.txt.
- Reach (net_pocket REACH, clr 0.16, 105 jobs) + CUT tables: jobs.lst / j.sh / cj.sh; tab_fq.py fq, tab_su.py.
  First pass: every link walled; ATTA_LE / C509-Pad2 / U501C-- open with any one of freeze(record) / planned sig rows /
  router sig left out; SPI_MOSI with rail rows / sig rows / router sig / router GND; S_ALERT_N with sig rows / router sig / GND.
  Final boards: ATTA_LE, C509-Pad2, U501C-- LINKED (room after pruning); SPI_MOSI (U102.17 boxed on F by SPI_SCK's router
  fan-out + RFoutBM + C112), S_ALERT_N, DET_REF_T(R128.2) walled.  s501/s502 trade ATTA_LE vs DET_REF_T (same In2 corridor
  (50.9,108.2)-(52.4,109.7)): s502's 'repair BAND_B_V2' kept a rip that left DET_REF_T with no copper.
- KiCad conflicts fixed: kconf_fix.json (mk_kconf.py): S_ALERT_N band B rows round J1's west peg (0.20 hole clr), S_REF_MON
  north F past the peg's south side (margins 0.016; length +0.09 mm, vias same), SNS_SDA band via (0.5,53.8)->(0.57,53.68),
  ATTB_LE esc ends on gen's fan-out vias (66.9,137.5) / (40.3,112.8).  laycheck 0/145 (bans 0); plan_drc on fr5c rails +
  fix: 2 conflicts left, neither mine (GND track by FL2301.9 at (18.8,97.4); GND C858.2 tie vias (67.05,46.2)/(66.7,46.14)).
- tools/rc3/laycheck.py (authorized, .new + mv; b1d1d7680f94 -> 0f4f127db656): NPTH holes 0.20, outline 0.30, row-via
  hole-to-hole 0.25 (same net too, <0.10 skipped); --holes-off.  On fr5c it reproduces plan_drc's 8 conflicts in my rows + C858.2.
- Tools: fixapply.py (fix -> board json + rows), planfix.py (fix -> plan), rows_to_pcb.py (fix -> kicad_pcb, KiCad python),
  near.py, rows_near.py, walls.py, plan_esc2.py (PREOWN_BASE, ENTSUF).  e1.sh running (session in a23f_pgids.txt).
- 07:1x-07:4x: plan_esc2 on fr5c rails + kconf (e1, 0.1 grid; e2/e3 0.05 grid; e4 ATTA_LE after C509):
  DET_REF_T 6.1 mm / 1 via F+B (gen's In2 R129-C141 link kept); SPI_MOSI 15.8 mm / 4 vias, In2 5.5 (exception) + 2 planned
  stubs trimmed; C509-Pad2 55.6 mm / 6 vias, In2 13.8 (exception); ATTA_LE (0.05 grid) 54.5 mm / 4 vias, In2 ~14 but crosses
  C509's In2 at (42.5-43.5,108.6-109) -> e4 re-plans it after C509.  U501C--: no link (0.1 / 0.05); its cheapest link (29 mm,
  3 vias) crosses only R146.2's gen GND fan-out via (47.0,115.6); s501's own route (84 mm, 8 vias, In2 29.7, via bank A x 14.7)
  passes laycheck - not recommended (U501C's summing node; R506 sits by HEAT1_I's sense, 30 mm away).  S_ALERT_N: board-wide
  REACH walled (north region ends y 64-66 on every layer); cheapest crossing = 6 gen fan-out items (FL801.5 GND via (46.30,40.85),
  +3V3 (53.0,61.8), U811.9's S_RX_SEL via (52.75,62.45), GND (55.5,66.9), (54.4,69.0), U104.EP (49.56,71.36)).
- Agent 24 (07:2x): fr5e deletes "GND C858.2 tie r10 fr5"; my SNS_SCL U505 rows by rc3_split's (66.70,46.14) via: dropped the
  refused branch (rows 11-16, 22-24), row 21 trimmed to (67.6,47.1) where "SNS_SCL band r10 10f8" carries SCL round it (the
  route the seeds kept).  sclfix.json.
- Composed fr5c + fr5e_a24_fix (db4a516c71f3) + a23_fr5e_fix (kconf + scl + SPI_MOSI trims + 3 new): laycheck 0/5583, bans 70
  (= fr5c's; the SNS_SCL row only shortened), plan_drc 1 conflict, not mine (GND F (18.80,97.40) vs FL2301-CELL).
- 07:5x: ATTA_LE planned after C509 (e4, 0.05 grid): 58.6 mm / 4 vias, In2 19.5 (exception), 5 rows nudged 0.02 mm off grazed
  vias (nudge.py).  Final a23_fr5e_fix.json md5 5e2c923df85d (after fr5e_a24_fix db4a516c71f3): whole plan laycheck 0/5621,
  bans 70 (= fr5c), new entries end on anchors, plan_drc (e5_fin.kicad_pcb) 1 = FL2301.9 GND F track (not mine), fast_nb no new
  runs (S_REF_MON beside S_RX_SEL 3.0 mm @0.20 -> 1.8 mm @0.25), gnss_clear 3 known.  Open: Net-(U501C--), S_ALERT_N.
  Sent to agent 24 + main.  Pruned fp50x, e5_board3-5, kc_rails / e5_all pcbs.

## 2026-12-16 07:3x-08:1x (a23f): coordinator DECISIONS f8f2466 (rows accepted; laycheck fast list; queue 1 R506; queue 2 S_ALERT_N)
- tools/rc3/laycheck.py 0f4f127db656 -> 7292c52a6a3b (.new + mv): S_REF_MON fast rules ("FAST", counted; --fast-off):
  0.30 default, VIO/R_GA 0.25 in BUS (x 0-20, y 28-72), slow 0.16 in J1 field (x 28-47, y 0-16), fast nets 0.30 but 0.16
  within 2.5 of J1.23, RX0/RX1 0.20 with one approach < 0.30, 1.0 mm from the OUTER edge.  Slots listed "FASTSLOT" (not
  counted; --fast-slots): fr5c's west-bus S_REF_MON rows 0.825-0.925 from slot x 18-30 y 30-33 (VIO In3 0.4 beside and a
  GND via at x 16.6 box them in; coordinator to rule).  Composed fr5e plan: FAST 0.  srmfast/srm_edge_fix.json = the
  failed shift attempt.
- near_audit imports gen/rc3_place.py (repo gen, md5 243cce6b9726: R481 -> C298): confirmed.
- Queue 1 R506 (r10/r506/): cap_spot (96 F spots <= 6 mm of U501.9); spot (43.30,101.37,270,F).  U501C-- 2.9 mm F
  (node 4.7 mm F total + gen's C503.1 via stub); HEAT1_I 29.8 mm / 2 vias / In2 19.4 (exception) at w0.15 (no link at 0.25)
  from via (63.90,108.40).  r506_fix.json md5 99eb7ffdce89; laycheck 0/5647, bans 70, plan_drc 1 (FL2301), fast_nb /
  gnss / analog_ref unchanged, 5 silk items (R506 ref text).  tools/rc3/moves_10f10.json md5 2c63f56f8be6 (place_moves OK).
  Sent to agent 24.  HEAT1_I's fr5c plan has 2 gaps the router fills ((65.6,106.3)-(79.1,100.5), (71.4,63.3)-(70.9,61.5)).
- Queue 2 S_ALERT_N: U407 has no free pins; the wall is the y 64-66 band edge (north region x 0.5-65, y 5-66 every layer),
  48 mm north of U407: no pin swap helps.  Cut items of (b): SH801.1 can via (46.30,40.85) [SH801 1 pad, FL801 5 pads: not
  in shunt_gnd], +3V3 rails via (53.0,61.8) by C832, U811.9 S_RX_SEL escape (52.75,62.45), stitch vias (55.5,66.9),
  (54.4,69.0), U104.EP via (49.56,71.36) [C149.2 (+3V3_RF) nearest via 0.64 -> 0.77].  Gen-expensive cuts (sacA/B): from the
  bus end (8.0,66.0) crossing only SNS_CML's turn (0.495 mm channel vs Q504-G, needs 0.62).  sa1: SNS_CML turn dropped ->
  S_ALERT_N 79.4 mm / 3 vias / In2; SNS_CML then 37.2 mm In3 re-link (sc1) or 6.7 mm with the channel reserved (sc2) but
  S_ALERT_N then fails (sa2), and S_REF_MON's fast rule (fan diagonal x-y -57.6, R154 chain) breaks sa1 (3 FAST); with
  SELFFAST=S_REF_MON no link (sa3).  sacC/sacD re-price with S_REF_MON fast.

## 2026-12-16 08:05 (a23f): DECISIONS a122209 / 6232500
- laycheck: slots count at 0.80 (74b07f1d2541, committed); FASTSLOT = 0.80-1.0 from a slot, needs a fill check.
- Slot bridge: S_REF_MON's B rows at x 16.2-17.1, y 29.4-32.8 (4.06 mm) have only In1 GND under them, In4 held off (IN4_BELT).
  The coordinator takes In1, pending agent 24's SI and crosstalk check. Scripts: r10/slotplane/ (dumpfill.py, margins.py).
- S_ALERT_N (d): r506/a23_fr5f_salert.json d6bf4d546fb9, handed to agent 24 for fr5f (on fr5es + r506_fix).
  S_ALERT_N 75.4 mm 1 via (In3 + In2 exception); TX_EN_3V3 +3.9 mm, -1 via, no In2; Q504-G +0.7 mm.
  laycheck 0/5632, FAST 0; plan_drc 1 (FL2301); fast_nb and gnss_clear unchanged.
- No jobs running. Pruned s501/s502 json and the e5/d1/d2/t boards; kept m1_fin and e2_fin.

## 2026-12-16 (23f): gate triage of s501, items 1-2 of DECISIONS 1bee113 and the follow-ups (dd2f9ec, e8550b8)
- (C) fix file a23_gates_fix.json (10b75740c1c4; accepted dd2f9ec, with agent 24): 6 GND vias (TX0_P (14.0,31.2),
  G1_MQB (53.8,68.45), LOOP0_N (20.0,72.25), INJ1_P (70.95,63.9), FL2101.3 (6.7,104.0), cavity (42.8,91.85)) and
  FF_EN_A / SNS_SCL re-drawn.  r10/gates501/fix/ (gspot.py: GND spots with bans; nspot.py: any net, NET/NOBAN/ALL;
  twin.py; models g2_* = e2b + this file, g2_filled.kicad_pcb).
- lane_match: gen/tune.py's DRONECHIRP_LANE_MID=1 (committed 1aa15b8; the finish needs the flag).  s501: [0.2, 4.7] PASS.
  Balance options 1 and 2 do not fit (Option 2: G1_SP / ISNS_RF / R495 on F; Option 1: the 7-net In3 bus under it).
  Ruled (d): the midpoint tune stands; (c) lane 1's clock F->In2 a low-priority room check after fr5g's seeds.
- A (fast_return's 13 outside-box vias by reactance; r10/gates501/ret/ret_l.py, ret_s501.json): all ruled accepted
  (REF_OUT2N on the split estimate, SQ_N (35.8,89.0) a bias stub).  B: In1 whole over G1_D; crossing 0.034 pF
  (xcap/capx2.py, 3-D FD) accepted with per-board injection calibration (HANDOFF 7).  C: R510's lone via accepted
  (3.3 C at 0.75 A; via-in-pad at R511.1 does not fit: fix/try_r511_inpad.json, refused).
- In4 strip ties: fix/a23_in4strip_vias.json (761acc58d6e8) to agent 24: 4 GND vias; the vertical x 29.1 y 12-19.6
  takes none; north tie (28.7,11.7) at the strip's edge (agent 24 asked to grow the strip round it).
- Next: jlc spacing_3w pairing fix, acid_trap split (chamfers to agent 24), pdn's 3 ports.

### 2026-12-16 (23f): queue items 3-5 (DECISIONS e8550b8), all in r10/gates501/
- **3 jlc spacing_3w** (jlc/): rules_check_pairs.patch (52 lines, for tools/rules_check.py; patched copy md5 0e0319ee2f85).
  _pin_partners pairs a part's signal pins F_N/FN/F- with F/F_P/FP/F+ (the pin number suffix "_<pin>" stripped;
  input/output/bidirectional/tri_state pins only; no supply, GND or unconnected nets). New pairs: G0/G1 CK/CKB, D/DB,
  Q/QB, RB/VT; CLK_Q0P/Q0_N, CLK_Q2P/Q2_N; FFQ/FFQB A and B (RC2.1 also Net-(U101-IN-)/REF_SQIN).
  s501 365 on 28 nets -> 254 on 28; RC2.1 71 on 12 -> 38 on 11.  orig reproduces both gate counts.
- **4 acid_trap** (acid/): s501's 79 acute (and 600 right angles; RC2.1 46 and 569): plan 8, gen+plan 1, gen 20,
  gen+router 27, plan+router 20, router 2, gen+plan+router 1 (router-involved 50 vs RC2.1's 46).
  a23_acid_doglegs.json (5dd7afc8a00f): the 9 planned joints doglegged (each acute planned leg J->Q->far, +0.01-0.08 mm);
  laycheck 0 of 5652 refused (bans 72: the same two banned rows split in two); dead-branch lengths unchanged;
  recheck.py: touched joints acute 10 -> 1 (HEAT1_I (60.4,68.2), plan+router, 45 -> 53 deg), right angles 0 -> 6 (slow
  nets THERM_N, SNS_SDA, HEAT1_I: T joints on a straight run can't do better than 90).
- **5 pdn** (pdn/zxi.py 26e6f08fb659, zxi.txt): sum |Z_port,j| dI_j per band against 1 % of the rail.  U501 13 mV own
  (50 bar), heaters' 74 mV per string is a DC shift (two poles 15.6/46.5 Hz; DC solve +5V passes 1.9 % copper) x PSRR
  80 uV/V max = 7-19 uV; U812 2.6 mV (12.5 with the target's 18 mA ADL steps) vs 32.9; R815 own 21.6 mV at 100 MHz,
  Q-QB 31.6 (RC2.1 27.6; G0 pair 28.4 / RC2.1 28.1), other loads across the pair 11 mV vs 25.1.
- (agent 24, same day) a23_acid_doglegs in fr5h: plan_fr5h1 ef36f1c90baf = fr5h0 (fr5g + In4 strip ties) + the doglegs;
  laycheck 3/1095 (the same 3 artefacts), fastbar 208, rail_ends 1 (HEAT1_I, unchanged). fr5h restarted on fr5h1.
  MON_2V5_CML/HEAT_ARM: the fan-out's second +2V5_CML via at (44.7,129.2) fixed by DRONECHIRP_FANOUT_SKIP=R435.1
  (gen/routes.py 8b39fad4f2e0); my rows stay as drawn.  Next for me: (c) CLK_Q2 room check after fr5g's seeds.

### 2026-12-16 ~12:00 (23f): fr5h seeds' deterministic opens (coordinator's order), r11/open507/
- Base: fr5j's rails board extract (build/pi/pod_rc3_a24s_fr5j.json) + agent 24's stubs fix -> base_board.json; plan
  plan_fr5j_stubs.json 607629c4da3a -> base_plan.json; base.kicad_pcb = drop_stubs_board.py on runs/a24s_fr5j/rails.kicad_pcb.
  laycheck base 0/5678, bans 72; plan_drc base 0 (rules runs/a24s_r10s507/hardware).
- GND x2 (49.85,59.60): J802.2's NE leg and C836.2 on B get no thermal spokes from 'GND bottom' and have no track; on
  every r10 seed (s501-s508) before the finish (the finish mended them with vias). gnd_fix.json 38f486b7f266: entry "GND J802
  NE leg C836 r11 fr5j" (rails): 2 B tracks 0.25 to the existing GND via (50.70,59.50), 0.86 + 0.89 mm, no via.
  laycheck 0/5680 bans 72 (same); plan_drc 0; kicad_pieces --refill: J802.2 and C836.2 leave GND's link list, nothing new.
- VregIN (42.25,83.94): s505 on (fr5g = my fr5e SPI_MOSI esc rows): SPI_MOSI's esc (In3 (44.3,85.8)-(45.0,90.6), via
  (45.0,90.6)) took the corridor VregIN used on s501 (F (42.3,85.2)-(43.6,85.8) via, In3 to (45.0,90.6) via, F to C113.1).
  Every other way is walled (REF_OUT2N F, PLL_MUXOUT/SPI_SCK In3, VTUNE_MON In2, +5V_HEAT B, C122.2's GND fan-out).
  Plan: VregIN planned on s501's path (m1_fix.json), SPI_MOSI's esc re-planned around it (esc.sh, plan_esc2 s1).
- DONE 12:2x: r11/open507/a23_open507_fix.json (1799af32f9a2), on plan_fr5j_stubs.json 607629c4da3a:
  new "GND J802 NE leg C836 r11 fr5j" (rails) 1.75 mm 0 vias; new "Net-(U102-VregIN) r11 fr5j" (s501's routed link) 7.88 mm
  2 vias; new "SPI_MOSI esc r11 fr5j" 19.50 mm 2 vias (In3 east, In2 (53.0,82.25)-(48.5,91.3), B; In2 exception: no
  F/B/In3 link in box 40-60 x 77-100; plan_esc2's whole-board F/B/In3 link 72.8 mm / 5 vias); delete "SPI_MOSI esc r11
  fr5e" (15.81 mm, 4 vias); fix "SPI_MOSI": drop its 3 In3 rows from via (46.0,80.8) to (48.15,84.65) (4.74 mm, dead).
  Checks on fr5j+stubs (f_board/f_plan, f.kicad_pcb): laycheck 0/5682, bans 72 (= base); plan_drc 0 (rules s507);
  kicad_pieces --refill: VregIN whole (was 1 link), GND 8 -> 6 (J802.2, C836.2 gone), SPI_MOSI 4 = 4 (same router gaps
  at U407/U304); dead.py SPI_MOSI and VregIN unchanged; fast_neighbours identical.
  Next: the seed-varying opens (s507 C507-Pad1, SWCLK; s508 S_RX_SEL, C507-Pad1) when agent 24 sends the finished lists.

## r11/open507 follow-up (12:0x-): coordinator's two questions + the per-seed opens
- Q1 SPI_MOSI's In2 run (x 53, y 82.25-85.65, then to (48.5,91.3)): in2zones/in2cut (dumpin2.py refills zf_base / zf_f under the run's
  .kicad_pro/.kicad_dru). It runs only through "GND In2" (no supply pour: +3V3_PLL/+3V3_RF/+2V5_CML/+3V3 In2 areas identical, 1 piece each).
  zone_pieces 0 FAIL on both. GND In2 largest piece 3188.76 -> 3176.42 mm2 (one piece; pieces 71 -> 70, total -1.9 mm2). Fill across the row 6.7-12.0 mm.
- Q2 corridor check: r11/tools/corridor.py (fix rows vs other nets' router copper on finished boards; chain; free path pass A, BOXM 12, CALIB=no-fix model).
  a23_open507_fix: GND and VregIN rows take nothing. SPI_MOSI esc takes VTUNE_MON's In2 exit (52.4,85.7)-> E/NE on s501/s504/s507/s508;
  VTUNE_MON free path: m1 (no esc) 47.2 mm 5 vias, f 55.3 mm 4 vias (wide box; a 3 mm box says no link on both = too tight).
  SPI_MOSI holding s501's VTUNE_MON route: 65.4 mm 6 vias (sm4_ww). Keep the 19.5 mm esc; VTUNE_MON has a checked free path.
- Retro check of my fr5e fix: C509-Pad2 / ATTA_LE / DET_REF_T escapes sit on s501's C507-Pad1 and SWCLK corridors.
  C507-Pad1 open on s505, s506, s507, s508 (every post-fr5e seed, same point): mine. On f: no free path (c5_w/c5_n), cut crosses SPI_SCK's F fan-out + GND via (43.10,109.20).
  SWCLK on f: no free path; cut = one via near BAND_A_V1's F fan-out (43.2,121.7).  dr.sh: the same with my fr5e escapes dropped.
- 12:1x-12:3x (coordinator: corridor.py is a standing bar: >= 4 boards; a net whose free path a fix removes or lengthens by > 10 mm
  gets planned copper in the same file).  Composed fixes in r11/open507 on base (fr5j+stubs), each laycheck --all --bans and plan_drc
  (rules507 = s507's .kicad_pro/.kicad_dru) via chk.sh:
  v2: + VTUNE_MON U412 (28.9 mm, 3 vias; via on its In2 row at (46.9,90.1); its dead In2 stub (46.9..48.0,90.1)-(52.4,85.7) dropped;
      diagonal nudged 0.007 mm between Q501-G's via and FL3402.3) + SPI_MOSI esc fr5j2 (24.4 mm, 3 vias, with VTUNE held)
  v3/v4: + SWCLK J403 (13.7 mm, 1 via; via (43.23,121.65) fitted by r11/tools/clr.py: 0.01 from SPI_MOSI's B row; In2 join to gen's
      dangling fan-out stub) + SWDIO J403 (11.3 mm, 2 vias; F through R146's pad gap at y 116.495, via (47.0,116.4); via (46.6,124.3)
      off J403's no-via cells).  Default netclass 0.15 (no .kicad_dru rule on these nets); laycheck lines 0.15 / vias 0.16.
  v4: laycheck 0/5714, bans 72 (= base); plan_drc 0; kicad_pieces: SWCLK, SWDIO, VregIN whole; VTUNE_MON 1 (pre-existing U108 via
      joint, base 2); SPI_MOSI 4 (= base); GND 6 (base 8).  In2: only GND In2 (largest piece 3188.76 -> 3150.81 mm2, one piece);
      supply pours identical; zone_pieces 0 FAIL.
  net_pocket.py (mine, r10/moves): VIACLR= (via clearance above CLR); backup net_pocket.py.bak_vclr.
  C507-Pad1 vs C509-Pad2: one corridor.  Option (a) (C507.2's GND fan-out via (43.10,109.20) + SPI_SCK R145.1-TP405.1 F link out):
      C507-Pad1 15.8 mm 4 vias.  Planned-only: C507 22.6 mm/4 + C509-Pad2 re-planned 105.7 mm/9 vias (c9_altw).

## r11/open507 v5-v8c (13:00 2026-12-16)
- v4's SWDIO (via (47.0,116.4), B x 47->46.6) sat on HEAT4_SET's exit on every seed (corr4: HEAT4_SET sealed with v4).
  j8: SWDIO with HEAT4_SET's exit held -> no link (sdh1, sdh3); HEAT4_SET free on v3: 92.7 mm, 12 vias.  So SWDIO is
  NOT planned in v8c (it was open on no fr5j seed); corr8 decides whether both still have free paths.
- Option 0 composed: "Net-(C507-Pad1) R523 r11 fr5j" (21.6 mm, 4 vias, In2 through the old C509 corridor) and
  "Net-(C509-Pad2) west r11 fr5j" (72.2 mm, 9 vias, west of U407), deleting "Net-(C509-Pad2) esc r11 fr5e".
- net_pocket fix: the GNSSCLR branch reset xv = x, so VIACLR never took effect (line 164 now xv = x + VCX).
- tools/fit.py (vertex nudger on clr margins, no-via cells, pour/keep-out bans for lines); clr.py PLANV=plan.json:
  a line keeps 0.16 from a PLANNED via (laycheck checks the via row at 0.16), 0.15 from a router via.
- v8c: laycheck 0/5732 refused, bans 72 (= base); plan_drc 0; kicad_pieces: C507-Pad1, C509-Pad2, SWCLK, VregIN whole;
  VTUNE_MON 1 (U108 via joint, pre-existing), SPI_MOSI 4 (= base).  corr8 (6 boards) and in2v8 running.
- corr8 (v8c, 6 boards) FAILED on C509-Pad2 west's account: C504-Pad1 removed on s507-s510 (was 3.8 mm), C506-Pad2 removed on
  s501/s504 and +21 mm on s507-s510, HEAT4_SET +12..+16 mm.  With those three held (j12): C509-Pad2 105.6 mm 8 vias (s509 hold)
  / 107.0 mm 10 vias (s509+s501).  No F/B/In3-only path for either C507-Pad1 or C509-Pad2 (j11: no link), so In2 is by rule.
  In2 GND pour on v8c: largest piece 3188.8 -> 3129.5 mm2, new islands all carry GND vias (1-6); zone_pieces 0 FAIL.
- v8n = v8d without option 0 (GND J802, VregIN, VTUNE_MON, SPI_MOSI fr5j2, SWCLK): laycheck 0, plan_drc 0; corr9 running.
- corr9 (v8n, 6 boards) PASSES the bar: SWDIO +7.0 (123.3->130.3), HEAT1 +1.2, HEAT2 +1.1, BAND_B_V1 +0.6, rest unchanged/planned.
- 13:33 reported to main: v8n_fix.json 79fbd4e494da is the combined file; option 0 (v8d c88aa20ad142) fails the bar;
  table 0 / 0' / a / b / c; count 3 (C507-Pad1 real; SWDIO, S_ALERT_N inconclusive both ways). Sent v8n to agent 24.
- j13 running (PGID in a23f_pgids): v9 = v8d with C509-Pad2 103 mm 8 vias (C504-Pad1, C506-Pad2, HEAT4_SET s509 copper held);
  check, fit, recheck, corridor -> corr10.log, j13.log, j13.done.
- 13:38 coordinator: v8n approved; 0' -> agent 24 + main if it passes; else evaluate (b) rotate C507 (10f11 on 10f10,
  approved for evaluation only, report before install); S_RX_SEL on s508 in the count.
- v9b (0' fitted): laycheck 0/5738, plan_drc 0, C507-Pad1 + C509-Pad2 whole.  C509-Pad2 106.1 mm 8 vias, runs NORTH to
  (46.8,91.8) -> In2 -> (58.8,84.9) -> In3 south to (52.7,111.5) -> (49.2,117.9) -> (50.0,139.8).  corr10 running.
- C507 = 1 uF, first pole of U504.4 (DAC) -> R523 16.9k -> C507 -> R524 16.9k -> U501B+ (C508); U501B out (C509-Pad2) ->
  R526 220 -> Q503 gate (heater FET); C509 1 nF is U501B's feedback cap.  So C509-Pad2 is a slow gate-drive output.
- S_RX_SEL on s508: no free path on s508's own board with or without v8n/v9 rows (fix rows >= 2.36 mm from its copper);
  CUT: sealed by s508's router vias P2C_CLK_N (57.60,69.80), G1_MQ (54.50,66.90), GND (55.50,66.90).  Seed-level loss.
- 13:49 0' (v9b) FAILS the corridor bar (corr10, partial, stopped): Net-(C503-Pad2) removed on s507/s508 (was 18.4 mm),
  SWDIO removed on s507 (was 123.3 mm); its 106 mm C509 detour also hits ATTA_LE, BAND_B_V2, HEAT1/2/4_SET, U501C--, R531-Pad2.
- (b) feasibility in the model (j16, vR = v8n with C507 turned 180, GND via to (42.9,107.2)): C507-Pad1 alone: no link;
  with SPI_SCK's R145.1-TP405 F link (47.9,112.5)-(47.9,113.6) gone (TP405 moved): 15.5 mm, 4 vias, F/In3/B, NO In2.
  So (b) = turn C507 + move TP405 (2 parts).  Next: 10f11 placement (b507/), plan test, C507-Pad1 rows, gates.
- 13:56 (b) set up in r11/b507/: moves_10f11.json -> placement_rc3_10f11.json (1b0a385c0f30; place_holes OK): C507 270->90
  in place (pad 1 south (43.69,108.65)), R145 (48.51,112.30,0,F) -> (51.80,114.60,90,F) (cap_spot F spot, 3.9 mm from TP405.1,
  >= 1.0 mm from the modelled corridor).  TP405 stays: it is a waypoint of SPI_SCK's planned rows ((44.4,113.9)-(47.6,113.9),
  (48.4,114.1)-(49.7,114.1)), so moving it would need SPI_SCK re-planned.  gen_b507 = copy of a24s/gen_fr5k (rc3_slow
  1bb0e8c87937).  pt.sh waits for cores, then launches runs/a23f_b507 (STOP_AFTER_RAILS).  Next: extract rails, plan C507-Pad1,
  diff gen items against a24s_fr5k's rails (CALIB), laycheck / plan_drc / corridor, C507 return check.

## r11/b507 option (b) evaluation (14:47)
- Plan test runs/a23f_b507 (placement 10f11 1b0a385c0f30 on fr5k's plan 1bb0e8c87937): rails whole, but 6 planned rows REFUSED by
  the moved parts' gen fan-outs: C507.2's GND via (44.4,107.7) -> REF_PAD B (44.2,106.2-125.6), TX_EN_3V3 band F x2;
  R145.2's GND via (51.1,113.7) -> R531-Pad2 rails of record (In2, In3, via (51.1,113.5)); the rail router re-laid R531-Pad2 on F
  x 50.3 / In3 x 50.3-50.9.  On that board C507-Pad1: 17.2 mm 4 vias (In2 3.3) / 30.9 mm 5 vias no In2 (takes REF_PAD's corridor).
- Model bm (fr5k rails + 10f11 pads, C507/R145 fan-outs planned): C507-Pad1 15.3 mm, 4 vias, F/In3/B, no In2 (m5).
  C507.2's GND can be planned at stage "local" (before gen's fan-out; Router.fanout skips a pad that already reaches In1): F stub
  to C508.2's own fan-out via (42.9,107.2), C508.2's B fan-out laid in the same entry; laycheck clean for those rows.
  R145.2's GND: NO legal via spot: F spot (51.8,114.6) sits in an F pre-main keep (x 48.4-55.9, y 110-114.3) + no-via cells;
  the only legal spots (50.3,114.2-114.5) cross C507-Pad1's corridor; turned 270: none; R145 on B under TP405: none (clearance:
  TX_EN_3V3 B row y 113.4, PPS_3V3 via (47.4,115.1)).  FANOUT_SKIP covers only the rail pours, not GND.
- Structural cause: a three-layer N-S wall at x 44-45, y 101-125 (TX_EN_3V3 band F, REF_PAD B x 44.2, SPI_SCK early In3 x 44.6-44.9)
  with GND In2 between; an east-west net here needs In2 or a gap.
- R523 beside C507 (cap_spot): F (45.69,108.99,180) or B (42.29,109.79,90) exist, but the DAC net then crosses the same wall.

## r11/b507 option 2 -> withdrawn; option 1' (15:08)
- Option 2 (REF_PAD B gap) moot: CUT F/B/In3 identical with/without REF_PAD's row (37.0 mm 6 vias; only R145 crossed);
  B behind REF_PAD is THERM_N x 43.8, HEAT3_SET and R531-Pad2 B diagonals, SPI_MOSI x 51.4.  Coordinator withdrew it.
- Option 1' (approved for evaluation): placement 10f12 (b507/placement_rc3_10f12.json 9502e7f460f8; moves_10f12.json):
  R145 (48.51,112.30,0,F) -> (51.60,114.50,0,F); C507 as 10f10.  10f11 left unused.
- f12c_fix.json: "GND R145.2 fan r11 10f12" (stage local: F (52.11,114.5)-(52.11,115.2) + via) and
  "Net-(C507-Pad1) R523 r11 10f12" (40.x mm, 6 vias, F/In3/B, no In2; In3 leg routed west of GND via (49.4,109.7)).
  Model laycheck (r1h, fr5k bans): 0 of 5751 refused, 0 rows too near.
- Plan test runs/a23f_b507c (pt3.sh; gen_b507c = gen_fr5k copy with In2 keep-out, rc3_slow r1h_plan aa5a8105c3b7;
  IN2_KEEPOUT_SQP=1), launched 15:08, PGID in a23f_pgids.  corr11.sh: corridor bar (f12c_corr.json adds R145's pads/link).
- 15:22 corr11 (f12c): C503-Pad2 free path REMOVED on s507-s510 (18.4 mm -> none): it uses the same B crossing at
  y 101 (the only F/B/In3 crossing of the REF_PAD F x45-46 / In3 x42.9-44.6 walls; one track wide between GND vias
  (44.1,100.6),(45.4,100.6) and R532.1's pad top y 101.35).  C503-Pad2 on In2 would need 41.5 mm of In2; with C503-Pad2
  held, C507-Pad1 has no F/B/In3 path but has 30.5 mm with 7.15 mm In2 (only with R145 moved; with R145 at 10f10: none).
- f12f_fix.json (89702a774fd7): GND R145.2 fan (local) + "Net-(C503-Pad2) R504 r11 10f12" (B y 101.08, In3 x 47.9 / 41.6-42.3,
  no In2) + "Net-(C507-Pad1) R523 r11 10f12" (7.15 mm In2 (46.3,109.0)->(41.75,104.35)).  Model laycheck 0/5755.
- pt4.sh -> runs/a23f_b507d (gen_b507d rc3_slow b17847a5209f); corr12.sh (f12f_corr.json); both launched 15:22.
- 15:34 corr12 (f12f) FAILS the bar: DET_B_ADC removed on s507/s509/s510 (router's own crossing is the In2 diagonal
  (42.6,103.5)-(46.2,107.1)-(46.3,109.0) that C507-Pad1's In2 row takes; its alternative needs the y 101 B crossing C503-Pad2
  now holds); HEAT2_SET removed on s508 (same).  HEAT1_SET +4.4 (ok).  Per-board: with C503-Pad2 planned and s507's DET_B_ADC
  (or s508's HEAT2_SET) crossing held, C507-Pad1 has NO path even with In2 (j11/j12).  With R145 at 10f10: none at all (k3/k4).
- Plan test a23f_b507c (f12c): 0 refused at every stage (early 164, local 755 incl. R145's planned GND fan, main 4812), rails whole;
  gen skipped R145.2's own fan-out (GND diff = old fan-out gone, planned stub/via in); SPI_SCK early route re-laid through R145.1:
  F (48.4,114.1)-(48.9,114.6)-(50.9,114.6)-(51.2,114.7)-(51.2,115.7)-(57.7,122.2).  b507c_board.json = its extract.
- Stopped a23f_b507d (f12f plan test) + its pp.sh waiter; pruned runs/a23f_b507, a23f_b507d, gen_b507, gen_b507d.
- Option 1' result: mechanically works, fails the corridor bar in both forms; capacity of the x 42.9-46.5 column's E-W crossings.

## 16:00 Wed 2026-12-16: option A modelled; the third In2 lane does not fit (stopped as ruled)
- Model r1y = fr5k rails + R145 on 10f12 + GND R145.2 fan + C503-Pad2 on B y 101 (t12g_fix.json); r1f2 = r1y + f12f's C507-Pad1.
- The only In2 way into the column's west band from the east pocket is G1: between Net-(R531-Pad2)'s planned via (45.40,107.10)
  and HEAT1_I's planned via (46.70,107.20), 1.304 mm apart. 2 lanes need 0.46+0.30+0.46 = 1.22 (slack 0.08); 3 need 1.52 (short 0.22).
  Mouths: ATTA_LE corner (46.10,108.35)-V2 1.297 (3 lanes need 1.36); V1-GND fan via (46.58,106.22) 1.47 (3 need 1.51).
  Band west of G1 has 7 lanes (lanes.py). East side of the band is HEAT1_I's In2 row, south is ATTA_LE's loop.
- G1 blocked (j17, g1block.json): all three still route by the south crossing S (via (49.05,127.30), B, via (45.10,129.70), In3 west
  y 127-130): C507 85.4 mm/13 vias, HEAT2_SET 81.1/7, DET_B_ADC 53.2/6. S has >= 2 lanes (o1h found a parallel one).
- DET_B_ADC's column crossing is a detour: its ends are 5 mm apart inside S_ALERT_N's In2 escape loop (esc r11 fr5f); CUT (d2c)
  says one obstacle, HEAT2_I's B corner + via at (36.3,122.2-122.5), separates it from a 7.2 mm local route.
- Sequential searches (j18) with DET_B_ADC held on S: C507 or HEAT2_SET takes G1 (34.6 / 35.1 mm) and the other goes S (83-88 mm);
  the search doesn't pack lanes, so two-in-G1 is unproven until hand-packed.
- D: no netlist swap reduces crossings (see report). Files: lanes.py, freemask.py, colmap.py, fmA.png, colA.png, j13-j18.

## 16:3x Wed 2026-12-16: A'' (approved) -> fr5l, in r11/b507
- G1 hand-packed by gen_ap.py (ap_fix.json): C507-Pad1 lane A (west, nearer C507) 31.4 mm 6 vias; HEAT2_SET lane B 32.6 mm
  + In2 west part 10.7 mm (j19). Arcs concentric on HEAT1_I's via V2 (46.70,107.20). Margins at laycheck's own rules: HEAT2_SET-V2
  0.4675 (0.46), lane-lane 0.3036 (0.2999), C507-ATTA_LE 0.3099 (0.2999): the binding pinch is ATTA_LE's In2 corner to V2, 1.082
  for 1.0598 (G1 itself 1.304).
- DET_B_ADC: S's crossing (j20, d5) conflicted with SPI_SCK's only F lane by TP405 (j21 d6: no link with SPI_SCK held). The cut (j22)
  was HEAT1_I's In3 end + its via (46.0,128.4). Fix: HEAT1_I's In3->B via moved to (46.05,128.25) on its B bearing (ap3). Then DET_B_ADC
  = In3 28.4 mm 1 via (d7, the same with or without SPI_SCK held): from via (37.8,122.2) SE, out between HEAT1_I's via and HEAT_ARM's
  (46.2,129.2), back west in S's west half (y 127-130) to R428.2. Fitted (fit.py, worst 0 -> +0.010).
- fr5l_fix.json -> fr5l_fixb.json (fitted): new GND R145.2 fan + C503-Pad2 (t12g), C507-Pad1, HEAT2_SET, DET_B_ADC S-west; fix HEAT1_I.
  Stack on fr5k (1bb0e8c87937): fr5l_plan.json 10eecae9384f; model fr5l_board.json (r2b = r1b less SPI_SCK router copper).
  laycheck --all --bans: 0 of 5820 refused, 0 crossed, 77 bans (= fr5k). plan_drc on fr5l.kicad_pcb (mkbase.py: fr5k_rails with R145
  moved, SPI_SCK and R145's old GND fan removed; + rows_to_pcb): 0 conflicts.
- SPI_SCK: only fr5k's F (48.4,114.1)-(49.7,114.1) is crossed (by HEAT2_SET's F leg); k1 finds TP405->R145.1 3.2 mm F between VY2 and
  TP419; TP405->U304.17 36.0 mm (35.8 before); U407.39->TP405 6.4 mm (k3).
- Running 16:29: corr13.sh (corridor bar, 6 boards, fr5l_corr.json = fixb + R145 pads + SPI_SCK k1 link, model fr5lm), zp13.sh
  (zone_pieces stack + base), pt5c.sh (plan test runs/a23f_b507e on gen_b507e = gen_fr5k + rc3_slow fr5l_plan, STOP_AFTER_RAILS,
  CAVITY_K=24; then pp.sh). Agent 24 asked for cavity K=24 on fr5l.kicad_pcb (refilled).
- 16:4x agent 24 cavity K=24 on fr5l v1: the same 5 flags as fr5k, but SQ_P's via (42.4,96.8) was in In2-In4 because C503-Pad2's In3 row
  ended at C503.2's via, 0.93 mm from it. Coordinator's ruling: no In3 row within 1.2 mm, or another layer. That was infeasible:
  - In2 crossed by +3V3_RF's rail (y 101.4) and R532-Pad2's rail (y 99.6);
  - B shut (R502/R503, U501C-+'s link, C501's row);
  - the only via cell by the C503/U501.8 F island (x 42.6-42.8, y 99.2-100.3) is 0.24 mm from PLL_MUXOUT's In3 row at x 42.9;
  - j24 with an In3 wall: no link.
  Call: drop t12g's C503-Pad2 entry, so it goes back to the router as on fr5k. Under A'' C507 no longer uses B y 101. Free path on fr5l: 16.6 mm, 3 vias (f1).
- fr5l FINAL = fr5l_fixf.json 94a5d0a61fae (C507-Pad1, HEAT2_SET, DET_B_ADC S-west, GND R145.2 fan; fix HEAT1_I); plan fr5l_plan.json
  f9bf0e58e9be. laycheck 0/5806, bans 77 (= fr5k); plan_drc 0; zone_pieces: only +2V5_CML's pre-existing FAIL (the same on the base).
  GND In2: no new via-free islands; new pieces 72.9/24.4/11.2/6.6 mm2 with 14/5/1/1 GND vias.
  Cavity v2 (agent 24): fr5k's 5 flags; SQ_P back in In2-In3/In3-In4; |Z| within 10 %.
  Running: corr14.sh, pt6c.sh (runs/a23f_b507f, gen_b507f). Stopped/pruned: pt5c, a23f_b507e, corr13.
- 17:1x corridor bar on v2 (corr14, 6 boards, 98 checks): no free path lost. NRST went 24.9 -> 36.3 mm on all 6 boards (+11.4, over the
  10 mm bar) because DET_B_ADC took S's west-half In3 lane. j26: NRST alone is 24.9 mm (g2). DET_B_ADC with NRST held is 30.3 mm, 2 vias
  (g1: In3 along y 129.7-130.4, then In2 (36.6,129.7)-(34.5,124.8)).
- fr5l v3 = fr5l_fixh.json f1be3e31329e: v2 + "NRST S r11 10f12" (24.6 mm, 3 vias, its router route) + DET_B_ADC rerouted (29.9 mm, 2 vias),
  both fitted. Plan c0e0125c1c08. laycheck 0/5829, bans 77; plan_drc 0 (fr5l.kicad_pcb 929bb3e5a1f9); zone_pieces only +2V5_CML (as on the
  base); GND In2: no new via-free islands.
- The v2 plan test (a23f_b507f) did finish before I stopped it, as captured in post_a23f_b507f/log.txt. Results: early 164 / local 755 / main
  4867 laid, 0 refused; rails 19 laid, 1 refused: "via GND fence ROW_BC_IN r11 fr5k at (62.09,79.48): track DET_CLK". DET_CLK is an early net;
  fr5k's DET_CLK doesn't come near there, so v2 moved it. Rails were whole; plan_drc 0. v3 shows whether this repeats; if it does, the fix is
  to plan SPI_SCK's early route as on fr5k, k1 near TP405.
- Running 17:15: pt7c (runs/a23f_b507g, gen_b507g), corr15. Agent 24 was asked for cavity on v3.
- Agent 24's s511/s512 hand-back came to me, not to the coordinator (my message resumed it). Relay it in the report: C507-Pad1 is the only open
  net; the TX1 In4 box should go to x 62.4; there is a +3V3 dead B stub at (35.9,80.7); dc and cavity pass.
- 17:2x At agent 24's request (relayed as the coordinator's), stacked fr5l v4 = fr5l_fixi.json 7586e3c2f58c: v3 + agent 24's a24_fr5l_stair
  (+3V3 pocket, drop 14 B rows). Plan 2b26dd33b429. laycheck 0/5815, bans 77; plan_drc 0. Stopped pt7c/a23f_b507g and pruned it.
  pt8c -> runs/a23f_b507h on gen_b507h (gen_fr5k + rc3_slow v4 + agent 24's rc3_lanes_fr5l_tx1e acdb2645b069, TX1 In4 box to x 62.4).
  corr15 (v3 rows; the stair only removes copper) still running.
- 17:3x corr15 (v3 rows, 6 boards, 101 checks): no path lost. FF_EN_B went 105.2 -> 117.9 mm on s507-s510 (+12.7, over the bar) because
  NRST's planned B leg took FF_EN_B's router via (34.2,121.6). The others are within the bar: BAND_A_V1 +6.6, HEAT4_SET +5.3, the rest <= 0.2.
  j28: with FF_EN_B's s507 route held, NRST is still 24.9 mm (h1); the tail goes via (34.2,122.25) -> B x 33.3-33.75.
- fr5l v5 = fr5l_fixj.json 4aa64998e237: v4 with NRST's route from h1 (fitted, 24.7 mm, 3 vias). Plan 585aa861f04c. laycheck 0/5816,
  bans 77; plan_drc 0 (fr5l.kicad_pcb 9f547d4efedb). Running 17:4x: pt9c (runs/a23f_b507i, gen_b507i = gen_fr5k + v5 + tx1e lanes),
  corr16 (v5). pt8c (v4) is still running as a reference for the rails-stage fence via.
- 17:5x v4 plan test a23f_b507h:
  - early 164, local 755, main 4876 laid, 0 refused; rails 19 laid, 1 refused (ROW_BC_IN fence via (62.09,79.48) vs DET_CLK, as in v2).
  - Rails whole; plan_drc 0. Planned gates are identical to fr5k's apart from dc noise and fence_density 24 -> 25 (the refused fence
    via). zone_pieces 0 FAIL; heater_tj and thermal PASS; sealed laycheck: 1 refused (the same fence via).
  - Cause: the early router re-routed SPI_SCK (185 mm against fr5k's 133) and DET_CLK (91 against 56).
- corr16 (v5, 6 boards, 95 checks): 0 fails; worst +6.6 (BAND_A_V1), +5.3 (HEAT4_SET).
- fr5l v6 = fr5l_fixm.json cdb512deca9d: v5 + "SPI_SCK early r11 10f12", fr5k's early SPI_SCK route (less its dead In2 stub) with the
  TP405 leg on k1, joining the U304 diagonal at (50.54,114.94); 3 vias nudged 0.015 mm (router 0.60 pitch, plan 0.61). 132 mm.
  Plan c733c9e4eac7. laycheck 0/5877, bans 77; plan_drc 0 (fr5l.kicad_pcb 996b8df3a54e). pt10c -> runs/a23f_b507j (gen_b507j:
  gen_fr5k + v6 + tx1e lanes), corr17 (v6), 18:02. Stopped pt9c/a23f_b507i (v5); pruned.

## 2026-12-16 18:3x-18:4x (23f)
- v6 (a23f_b507j) approved by the coordinator; then found: SPI_SCK planned vias 0.015 mm beside gen fan-out vias (U102.16,
  U304.17, U204.17), and 8 new acid traps. Seeds never launched (agent 24 holding).
- **v7 = fr5l_fixo.json 74cda8a7f691**, plan 6849b510a633, stack fr5l.kicad_pcb 42e0594e3104: v6 less SPI_SCK's 3
  duplicate vias (rows end on gen's), junction at (50.65,115.05), DET_B_ADC/NRST spikes smoothed (NRST corner round GND via
  43.4,129.6), +3V3 pocket's via (24.45,70.8)+B stub dropped (gen's U414.8 fan-out stands), U501D esc's via (38.6,97.8)+F link
  dropped (In3 ends on gen's (38.655,97.734)). laycheck 0/5861 bans 77; plan_drc 1 (+5V gen-vs-router pair, coordinator's
  call); acid_trap 25 = fr5k's set.
- v7 plan test **a23f_b507k** (pt11c.sh, PGID 3138368, 18:39): gen_b507k, placement tools/rc3/placement_rc3_10f12.json.
  When it passes: send agent 24 run name, gen dir, rc3_slow 6849b510a633, rc3_lanes acdb2645b069, placement 9502e7f460f8.
- **S6 EM job** (coordinator 18:3x): plan build/rc3/a23/s6/S6_PLAN.md sent; GNSS lane-0/1 boxes running on s511 un-hugged
  (s6/gbox.sh PGID 3141244; tags r10a23s511l0/l1; 2+2 threads; strip_r10 -> s6/strip_r10_s511.*). Rows 3-8 wait for the
  coordinator.
- 18:5x coordinator: (a) rows 5-8 on s511 after the lane boxes (4 cores in all) -> s6/s6q.sh PGID 3149075 (slots A/B wait
  for gbox's ends; row 6 waits for the launch_sma patch install); (b) rows 3-4 held for fr5l's finished board; (c) P28
  basis written in S6_PLAN.md (DS187 v1.21 Tables 85/93: 150 mV, 0.70 UI -> 80 ps; 0.5 dB withdrawn: no budget, the
  0.03 dB lab-to-flight budget is protected by the RX_SEL rule; TELEMETRY.md lacks RX_SEL); (d) patch
  s6/launch_sma_gnd_vias.patch (new file 893f98071b3f; flag-off geom.xml identical on 4 cases) sent for install.
- Row 6 inputs: s6/gnss_launch_s511.json (measured), s6/gnss_launch_vias_s511_snap05.txt; row 8: s6/p28_geom_s511.json.
- 19:2x v7 a23f_b507k done: 0 refused all stages (rails 20), rails whole, plan_drc 1 (+5V pair, accepted for fr5l only;
  fr5l's finished board must read 0; routes.py snap = agent 24, Phase 2), zone_pieces 0 FAIL, kicad_rails PASS, fast_nb 0,
  rail_ends 0, lanes_same 0 moved, planned gates = fr5k's (dc +3V3_PLL 1.327 %, cavity 2 flagged). Sent to coordinator and
  agent 24. Seeds 513/514 launched by agent 24 at 19:16 on v7. Keep runs/a23f_b507k (seeds' base); v6's a23f_b507j prunable.
- launch_sma gnd_vias installed by the coordinator (893f98071b3f, both repos); P28 bars, P27 layout check accepted.
- 21:1x lane-1 box ended (exit 0); s6q.sh relaunched 21:19 (PGID 3209488) after my own slip: OMP exported before cores_ok made nproc read 1. Coordinator fixed cores_ok.sh to getconf _NPROCESSORS_ONLN (9348921); keep OMP on each job's command line.

## 2026-12-16 21:2x-22:0x (23f) S6 results on s511; release candidate is now s514 (a24s_r10s514, fr5l v7)
- Lane boxes (s6/strip_r10_s511.*): 20/22 PASS; TX lane into UBLOX outside L1 FAIL on both lanes (pair bound: l0 63.7,
  l1 63.0 vs 67; L1 64.0/63.0 vs 59 pass). Coordinator: recorded FAIL; (b) diff f5->s511 and cost a fix in **fr5m**;
  (a) phase-kept bar adopted only after convergence proof + CM basis.
- Phase-kept numbers: mixed-mode (S_P-S_N)/sqrt2 l0 81.3 / l1 78.9; **per-leg reference (the pair bound's own) is 3 dB
  lower: 78.3 / 75.9**; CM per leg |S_P+S_N| 65.7 / 65.1.  DS187 v1.21 Table 85 TOSKEW <= 12 ps (UG482 v1.9: no TX CM or
  intra-pair figure).  With 12 ps: ~76.3 (l0) / 74.3 (l1) dB at L1.
- conv.sh (PGID 3221027): lane 1 excitation 11 to -70 dB via s6/conv_run.py (cuts the same run at -50/-60; tags
  r10a23s511l1c70, ...m50, ...m60).
- (b) attribution: J703/J803 (UBLOX jacks) and D702/D802 moved 1.3 mm south f5->s511 (UB line y 64.8 -> 66.1, 8.97 ->
  10.27 mm); TX0's meander gained a west lobe (F.Cu x 40.8-45.3, y 70.1-71.7) 1.2 mm from FB750/C761; a bundle of 7 control
  nets (SNS_CML VIO R_GA SZG_SCL SZG_SDA S_REF_MON S_ALERT_N) now crosses both TX0 and the J703/U750 area on In3/B (lane 1:
  SNS_SDA SNS_SCL Q501-G S_TRIG THERM_N).  vq.sh (PGID 3228894): l0Dbus, l1Dbus, l0Nlobe (var/s511_nolobe.kicad_pcb
  2bcf4f83ac58), then row 6 launches J701/J801 (stopped from s6q, requeued).
- Row 7 model per the 20:20 ruling: s6/cgap.py (c(g) from launch_check._solve), s6/gap_model.py laid|designed.
- Row 5 section_12g on s511 DIVERGED (energy -17 dB at 64k steps, then +40 dB at 137k): killed 21:41.  Needs a rerun on
  s514 with a watchdog (or --ideal-l).  Row 6 launches carry s511 -> s514 (jack copper identical).  Rows 3-4: s514.
- s6q.sh stopped by me (bash PIDs), its finished outputs kept (rows 5 omatch/txpath on s511, rows 7/8).

## 2026-12-16 22:0x-22:4x (23f) S6 row 7 on s514, P27, TX0 trombone cause, option (b) plan tests (s6/optb/)
- Row 7 on s514 (gap_model.py, cgap.json c(g)): TX clock lane 0 -0.05, lane 1 -1.06/-0.98/-1.09 FAIL, sampler 0 -0.41,
  sampler 1 -0.47/-0.43/-0.49; eye 233.3 ps both = designed; pair_skew identical to s511. Coordinator: (b) due for CLK_Q2.
- P27 PASS: plan_in b507k planned vs s514, legs0/legs1 --nets FFQ*: 10/10 kept each (out/p27_plan_in_legs_s514.txt).
- FRAMES: rc3_lanes.json and placement JSON are placement frame = KiCad - (30, 15) (outline corner (30,15));
  revb_plan.py is KiCad - (30, 21); pi extracts (design frame) = KiCad + (-5, +10). TX0's r10 reserve = KiCad x 45.9-49.6,
  y 59.0-72.2 (east of the run). Earlier "lobe in the reserve" was a frame error (corrected to the coordinator).
- TX0 west lobe cause (optb/trom_replay.py, trom_why.py on 1_ends with the planned straight run restored): NOT the reserve's
  GND vias (gen stitch lays (49.0,63.0) (49.0,64.75) (47.5,70.0) (48.75,71.07) AFTER tune; finish 9_stitch (47.1,71.17);
  replay with/without them identical). tune._stretch is greedy deepest-first and knows no reserve: west spot 4.52 deep
  (to G0_BP's pad (39.94,70.85)), east 3.4-4.1 (SH725 GND pad, +3V3_RF via (49.80,71.00), R545-Pad2 via (49.65,62.25)).
  Fix: gen/tune.py DRONECHIRP_TROM_RESERVE=1 (optb/tune_reserve.patch, for agent 24): flag off = s514 exactly; on = 3 east
  trombones 3.90/3.90/3.80, 22.13 mm a leg of 23.53 (1.40 mm left to match's bumps). Planned GND via (46.50,61.00) in the
  reserve comes from rev B's plan (before the lanes); not limiting.
- R544 (B, heater): at placement (17.5,55.0) since 8f/9b (12-08), the r10 reserve (12-11) was drawn over it, 10e/10f moved
  it to (19.0,55.0). The reserve is F.Cu only; R544 has no F copper and limits no trombone: no move needed.
- Option (b): revb_plan.clocks()/taps() gated DRONECHIRP_Q2_SIDE=1 (optb/revb_q2side.patch on gen_optb), placement_optb2
  (R114 180 deg at (39.74,65.40); R132 (42.01,64.60), R133 (42.52,66.28), C146 (44.17,65.77) B). Plan tests: optb2 refused N's
  via (0.155 mm to R114.1) -> vias 0.25 east of N's pin (optb3): 0 refused, lane CLK_Q2 laid, U103-end fan-outs P 1.98 /
  N 1.90 (were 3.31 / 2.47), In2 legs 23.1 / 23.1 (were 24.2 / 23.4). optb0 = identity run (patched gen, flag off).
  Next: pp_optb.sh gates, gap_model on optb3's rails board, corridor.py (optb_fix.json) on s501 s504 s511 s514.
- 22:4x tune reserve patch, whole tune pass (optb/tune_full.py, tf.sh; tree optb/tft = s514's run with the patched
  tune.py; s514's run.sh environment; board = s514's first_pass): flag off reproduces s514's run.log lane match exactly
  (4.52/4.12/3.66, -1.92 ps, 1 bump +0.41 a leg, +0.58 ps, corners [0.3, 4.9]); flag on: 3.90/3.90/3.80 east, -10.02 ps,
  2 bumps +1.78 a leg (in the reserve), +0.71 ps, corners [0.2, 5.1] (finish 3_tune re-tunes: s514's own went 4.95 ->
  0.38, [0.3, 4.7]). TX0 F copper on/off: P x 44.40-49.22 vs 40.81-49.44; only TX0 items differ (tf_diff.txt).
- 23:0x TX0_N In4 tab (fr5m item; optb/in4/): rc3_lanes.json in4_polys[0]'s south tab (x 15.2-17.2) y 30.0 -> 30.95
  (plan frame) joins GND via (16.37, 30.53) (same spot on s501 s504 s508 s511 s514) to In4. Test in4tab.py: extra In4 zone,
  refill, launch_check --return-vias DRONECHIRP_RV_REFPLANES=1 (rvpatch tree): s514 27 -> 26 failures, UNJOINED 1 -> 0;
  s511 likewise; ctl = agent 24's on_s514 exactly. In4 carries no routing: corridor n/a. Rough dL ~0.4 nH (two-wire, In1-In4
  1.2 mm, 0.95 vs 2.26 mm to the next In4-joined GND via (17.3, 29.6)).
- 23:0x silk strips (optb/silk/): strips.py (pads/courtyards in a strip, with trial moves). J406: B strip past the pin
  ends (3.25-10.75 x 20.7-25.2) is bare -> gated silk.py way DRONECHIRP_SILK_FARPAD=1 (silk/silk_farpad.patch on agent 24's
  new/silk.py), no move; sk.sh tests it on s514 16_fields. TP412: TP423 (0, +2.6) frees B 25.45-30.85 x 65.8-67.0.
  D402 east strip clear of pads (why silk.py hides it: to read from its log). Load 33/32 at 23:07 (others' 12-core pool).
- 23:2x silk trials (silk/sm.sh NAME MOVES: silk_moves.py + run_silk, FIX=1 FARPAD=1, s514 16_fields). s514 baseline (off):
  J406 FAB; TP412 name no room; J803 name no room (accepted: jack label); refs hidden "no spot of its own": D402, J103,
  J301, J902. FARPAD on: J406 "far face, pad side" B.Silkscreen 0.8 (450 refs placed vs 451: one B ref gives way).
  Trial A (TP423 0.1,2.6; D402 1.0,0; R455 0,-1.0): TP412 still no room (TP423's GND name moved into the freed strip);
  D402 still hidden (LOCK name takes the north); J301 "no room". Why: names are laid before refs (agent 24's order);
  J902's north spot is off the board (outline y 12.0 for x>65). Trial B: C430 (0,0.9) for a vertical TP412 name strip
  x 22.9-24.1 y 67.6-72.95; D905-D908 (0,1.3) for J902's south spot.
- Row 5 answer: section_12g (section_em.layout) models channel A only (U207, L292-L296, TL201-TL204) on F over In1 as
  the z-min PEC, reading only those parts and the GND vias in the window; lineB's 8 SPI_SCK rows (place frame x 62.4-68.1,
  y 127.2-137.3) are B.Cu in line B's box: not in the model by construction (other channel, below In1). s514 step count:
  sections queued in eq.sh behind the what-ifs.
- 23:35 l1Dbus python 3232993 STOPPED (coordinator: cores); s6/l1cont.sh (PGID 3288274) CONTs it when cores_ok 2 passes.
- 23:4x channel B section (row 5): s6/podb/ section_em_podb.patch + section_12g_podb.patch (--board podB: U307, L39x,
  TL30x, mirrored across); identity old vs new for pod: geom/XML/info byte-identical (podb/identity.txt). Sent to the
  coordinator to install. eqB.sh (PGID 3290323) runs podB p1/p2 on s514 after A's sections (watch.py, --ideal-l
  fallback), from podb/T_new. Bar S21 >= 40, S22 <= -20 nominal / -17 worst.
- 23:3x silk trial C (C430 0,0.9; D905-D908 0,1.3; R455 0,-2.0): TP412 named, J301 + J902 refs placed (452 placed);
  hidden D402, J103, J302 (accepted), J703/J803 (UBLOX). Approved pending corridor: optb/silk/corr_silk (C430, D90x),
  corr_silk_r455 (R455). SILK_FARPAD approved (gated).
- 23:4x podB installed by the coordinator (section_em 30f786924cc4, section_12g c9bec37895a2); eqB relaunched from sim/ (PGID 3290914).
- 23:49 silk verdicts sent: D905-D908 1.3 S FAILS (D906 pads on ISNS_RF's planned via 69.5,21.1; D907 0.13 from
  F9PB_SDA_C's via) -> J902 ref hidden recommended; C430 0.9 FAILS (GND pad on SNS_SDA via 22.8,74.2) -> C430 0.55 S
  (trial D: TP412 named, J301 ref, 452 placed; corr_silk_D clean on 5 boards); R455 2.0 N clean (corr_silk_r455), its GND
  tie via must move with it (plan test). optb0 identity: 0 diffs vs b507k rails.
- 23:5x corridor.py (r11/tools, ea5039a8 -> 6e56668d; old kept as corridor_pre_padclr.py): standing moved-pad check
  (fix "moves" pads vs MODEL_PLAN rc3_slow.json copper of other nets, PADCLR 0.25). Identity on 4 fix files without
  moves (s6/optb/padclr/identity.txt); trial C flags D906/D907/C430, trial D clear. padrows.py + mkfix.py write "moves".
  Approved silk package: SILK_FARPAD, C430 0,0.55, R455 0,-2.0 (tie via moves, fr5m plan test); D90x dropped, J902 ref hidden.
## 2026-12-17 00:0x-00:2x (23f)
- Row 7 optb3: FAIL confirmed (laid/designed -0.87/-0.71/-0.96 vs b507k -1.07/-0.87/-1.19). gap_model bend artefact
  (mitre samples "alone", partner 0.15-0.17 at any angle; P 1.40 / N 1.58 mm): with GAP_CORNER 0.35 b507k -0.73, optb3
  -0.56 typ. What-if: U103 area closed -> -0.01 dB (whole problem); far via pair 0. Stretches: optb/stretch.py on gd_*.json
  (optb/gap_dbg.py dump), what-ifs optb/gap_wi.py + optb/wi/. U103 via sites at the pins reachable on rules (~1.0 mm a leg)
  but blocked by R135 (B), +3V3_RF In3 0.8 feed, G1_VT/DET_CLK_DECL In3. Proposed rows: neck F pair to <=0.20 past the toes,
  converge In2 within ~0.2 mm of the vias (revb_plan clocks Q2_SIDE; agent 24 gen patch).
- pp_optb optb3 = b507k verdicts (pieces GND 497 links same as b507k control: optb/pieces_b507k_samenets.txt).
- corridor.py --plan-board (d65183338457): identity on 3 fix files; optb3 own board: R114.1 0.164, R133.2 0.245, C146.2 0.185 (legal).
- corr_b running (138 free-path checks).
- STANDING RULE (coordinator, 2026-12-17 00:3x): "0 refused" = the whole run.log, every stage and net, quoted from grep.
  Every plan-test report carries 3 lines: refusal total (grep -c "REFUSED" incl. SLOW ROW), lane-line diff vs base,
  kicad_rails count vs base. Results touching only target rows are not a pass.
- 00:1x watch.py fixed (tracks the low only after the excitation and 10 dB below peak; old = watch_pre_fix.py): the first
  version killed all 8 row 5 section runs 23:55-00:01. eqS.sh (PGID 3300132) requeues A+B p1/p2 (S6 slot cap 4 jobs).
- optb3 correction: 28 SLOW ROW REFUSED (b507k 0); LOOP0 lane re-planned (via pair (19.10,72.80)->(21.70,73.90), fan-outs
  5.10/7.15); kicad_rails 85 vs 81: CLK_Q2P (In2 start 0.224 from moved via), FF_EN_A, FF_NTC_A_P, G1_INJP = plan defects.
- gap_model.py: GAP_CORNER (default 0.35) + GAP_CLOSE (old = gap_model_pre_corner.py). r7c.sh: s514 row 7, no-op check.
## 2026-12-17 00:3x-00:4x (23f)
- Row 7 s514 with bend fix (sent): TX0 -0.12/-0.10/-0.12, TX1 -0.82/-0.78/-0.83 FAIL, S0 -0.41/-0.31/-0.47, S1 -0.47/-0.43/-0.49.
  Coordinator: v2 bar adds gap_model on v2's board, ALL FOUR clocks within 0.5 dB in typ/min/hi (S1 has 0.01 dB in hand).
- Option (b) v2 (s6/optb/v2/): gen_v2 = gen_optb + new Q2_SIDE rows (revb_plan clocks/taps; W_IN2 0.15). P straight up pin
  axis to via (70.70,79.60) KiCad (= old tap distance: R132/R133/C146 unchanged from b507k), N necked 0.1 W past its toe to
  via (70.80,80.25); In2 stubs planned from via centres to the lane start (71.00, 79.75/80.05); GND vias (70.70,78.80) and
  (71.30,81.05) planned (ring lays none); R114 [39.61,65.4,180] R113 [41.36,67.8,180] R116 [38.2,65.594,90] (R116 -0.1 for
  R114's courtyard). chk.py (shapely vs b507k rails window, b507k_win.json) clean; flag-off identity via ident.py.
  Plan test pv2.sh -> runs/a23f_q2v2 (PGID 3311102, 00:34). Next: 3 lines (grep -c REFUSED, lane diff vs b507k,
  kicad_rails vs 81), gap_model 4 clocks, pp, corridor (R113/R114/R116 moves), then gen patch to agent 24 (release gen).
- corr_b (optb3): G1_INJN, G1_INJP, G1_VT NO FREE PATH on all 5 boards -> optb3 dead (sent).
- conv: conv_run.py cut fixed (equal sample counts; old conv_run_pre_cut.py; CONV_POST_ONLY=1 re-cuts a kept folder).
  ruled/pair/CM at L1: -70 71.9/62.7/67.9, -60 72.3/63.0/68.2, -50 71.2/62.3/67.6 (sent).
- UBLOX what-ifs (TX lane into UBLOX, bar 59 L1 / 67 band): l0 64.0/63.7 FAIL, l0Dbus 63.9/63.5, l0Nlobe 67.3/67.3 PASS,
  l1 63.0/63.0 FAIL, l1Dbus 63.3. Recommended: drop Dbus; lobe east for lane 0; lane 1 needs its own what-if (sent).
- Row 6: J701 S11 worst 1.15-1.61 GHz -24.35 dB, J801 -26.90 (bar <= -20) PASS (sent).
- 00:4x coordinator: phase-kept per-leg method adopted (DETAILS.md, PATH_MODEL); both lanes pass s511 (74.4 / 72.3 vs 67).
  Dbus dropped; TROM_RESERVE stays in fr5m (restores lane 0 pair bound 67.3); lane 1 pair bound NOT chased (no what-if,
  no J803 north); row 6 recorded PASS. Order: v2 report (3 lines, gap_model 4 clocks, pp, corridor), rows 3-5 as they
  land, then strip_r10 on fr5m's board (both lanes) once it exists.
- fv2.sh (PGID 3314154) waits for a23f_q2v2, writes v2/three.txt, r7_v2.txt (r7tab.py), pp to optb/post_a23f_q2v2.
- 00:34 a23f_q2v2 DIED at load: frozen_hw_rc3_11/lib lost Infineon_TSLP-2-20 (rewritten 23:38; reported). Relaunched
  00:40 as a23f_q2v2b (PGID 3316070) with HW=runs/a23f_b507k/hardware (b507k's exact copy). fv2 R=a23f_q2v2b (PGID
  3316550); corr_v2.sh (PGID 3316799) waits for fv2.done (mkfix R113,R114,R116 moves; --plan-board own extract).
- b507k rails gap_model (bend fix): TX0 -0.54/-0.57/-0.52, TX1 -0.73/-0.61/-0.79, S0 -0.41/-0.31/-0.48, S1 -0.24/-0.22/-0.25
  (rails board != finished s514 for TX0/S1). Proposed bar to coordinator: TX1 within 0.5, others = b507k rails +-0.02.
- Release gen patch ready: v2/patch/revb_q2side_v2.patch (on gen/revb_plan.py b8a147b19faf -> c89050a1d62e); flag-off
  identity and flag-on == gen_v2 (ident_rel.py). Send to agent 24 after the plan test passes (with placement R113/R114/R116).
- 00:5x coordinator: frozen_hw_rc3_11/lib restored (69ebc586469e, from s514; committed eec8b9f); HW=frozen_hw_rc3_11 works
  again. v2 rails bar APPROVED: TX1 within 0.5 dB all three cases; TX0, S0, S1 within 0.02 dB of b507k rails. Release bar:
  row 7 all four clocks within 0.5 dB on fr5m's finished boards.
- 00:5x a23f_q2v2b lane CLK_Q2: U103-end fan-outs P 1.78 / N 1.86 (b507k 3.31/2.47, optb3 1.98/1.90), ring vias 0.
  Cause (reading pairs/lanes): in3_clear closes In2 centre cells within rv 1.10 of other-net vias (G0_MQB 69.9,78.85;
  G1_INJP 72.584,78.8; G1_D 74.494,79.35) and ~0.95 of In3 tracks (G1_INJP In3 y 79.1) -> lane centre starts ~ (72.8, 80.8).
  If the fan-outs are uncoupled on the rails board: v2.1 = planned In2 pair carried coupled from the vias to centre
  (72.9, 80.8) (v2/v21.json; use offset 0.1505 so revb's 0.1499 check passes).
- 00:42 row5 secpodB p1 killed by watchdog (real divergence: energy 1000x after its low at step 65760); iL queued in eqS.
- 00:45:36 repo gen/ = release gen_p2 (9c6c2d9): revb_plan.py 259109bd9ee0 (= gen_optb's base without Q2_SIDE), tune.py
  e4ae8d5f9f73. v2 patch rebuilt on it: v2/patch/revb_q2side_v2_259109.patch (6a5990bc7971); patched file == gen_v2's
  revb_plan.py (dacbebc78fd4); flag-off identity and flag-on == gen_v2 (ident_rel.py). Send to agent 24 when the plan passes.
- 00:44 row5 secpod (A) p1 also watchdog-killed (divergence); p1iL running. B p1iL queued.
- 00:5x row 5 --ideal-l bound (coordinator): s6/ideal_l/bound.py = tx_path_12g's run_one on s514 (var/s514 = f_a24s_r10s514
  16_fields, md5 1b5544b5b0e0) with the section's 5 inductors as L||C (data-sheet min SRF: 1.3 nH 18 GHz 60 fF, 2.2 nH
  15.5 GHz 48 fF) or L alone; LC nominal curves bit-identical to r5c's tx_path_12g_curves_a23s514.npz. Section alone: L||C
  lower S21 everywhere in 3.7-12 (worst-of-band 8-10: -18.5 vs -10.2; 10-12: -20.5 vs -10.5); pass band <= 0.01 dB.
  Path nominal worst S2-1: L alone lower in every row (A row C 75.0 -> 73.8, B row C 74.6 -> 73.4); S22 pass <= 0.05 dB.
  MC 300 both variants running (PGID 3324500). row5_eval.py: EM ratio against the circuit section of the EM's own inductor
  model, applied to both paths; bar on the worse.
- 01:0x ideal-L bound DONE and sent: MC 300 both variants (LC bit-identical to r5c). Worst board S2-1 3.7-12 L||C / L:
  A: 105.3/75.3 83.5/75.7 65.8/64.2 82.7/77.3; B: 102.4/71.8 85.7/77.0 68.0/64.5 81.6/76.2 (L alone lower everywhere).
  mid.py: monotonic in C (0, .25, .5, 1), min at C=0 always -> L alone = lower bound. S22 pass <= 0.05 dB change (B row C
  worst board -17.34 either way). row5_eval.py ready for the EM p1 npz files (s12_pod_built_idealL_a23s514iL.npz etc.).
- 01:1x S22 driver (s6/omatch/omd.py, both ch row C): board fab (etch -0.655 rank corr, then h_scale) -> line Z (jack line
  0.15 mm 72.6 -> 83.6 ohm on worst board #265); PE43711/rows/switches/section/balun each <= 0.3 dB. Sent.
- 01:1x ROW 5 EM INVALID on s511/s514: section_12g.configure read U207/U307 pad 13 from hardware/ (y 135.877) not the
  board file (s514 141.877): section 6 mm along, L?94-96/TL?03-04 in port 2 span + x PML -> divergence. eqS STOPPED
  (PGID 3300132). Fix: s6/align/section_12g_origin.patch (53b00cc890a0; new file 6ba89bb6d6dc on c9bec37895a2):
  configure(name, board_file) + check_span(). Identity (geom/XML/info) IDENTICAL for ecp5, pod hw, podB hw; s514 fixed =
  RC2 run's window (336x218x17, 54 vias, same stubs). eqO.sh (PGID 3334942) runs A/B p1/p2 from align/T (out in
  align/T/sim/em_stubs/out, tag _a23s514o[iL]). Sent; asked coordinator to install.
- 01:1x coordinator installed the origin fix (section_12g 6ba89bb6d6dc, both repos). Approved: jack-line sweep (width/gap,
  all rows, both ch) + layout cost; check other S6 EM cases' origins (rows 1-2 strip, row 6 launch, bank boxes): all read
  the board under test (strip_iso X.load(--board), fixed RC3 windows with port-inside + can-clip asserts; launch_sma's
  geometry from gnss_launch_s511.json measured on s511; bank_leak TP.setup + Region on --board s514, window from its pads).
- jack line facts (s514, KiCad fills): ch A 0.15 mm line has pour at 0.255 both sides (walk [0.25,0.25]); ch B's +x side
  has S_TRIG (F.Cu 96.4, y 163-164.5, 0.25 mm edge gap; via 96.6,162.8) + R455 (97.0,164.5) inside the fence: pour pulled
  to 0.6-0.9 for ~2.5 mm, fence vias (96.84,163.34/164.54) missing -> walk [0.251,0.6]. Room east x 97.5-100.5 y 161.5-166.5 free on F.Cu.
- sweep (omatch/sweep.py, mc_s22 300): row C best = 0.15/0.25 sym (A as laid): B -17.3 -> -18.5; A stays -18.7; widths
  0.13/0.17/0.12, gaps 0.20/0.30 all worse or equal. Rows A/B/D running.
- 01:27 v2 plan test a23f_q2v2b DONE: FAILS the standing lines. REFUSED: planned N via (70.8,80.25) vs R132.1 (plan's
  rect pad check 0.13; my chk used rounded pads); SLOW ROW REFUSED 25 (b507k 0): G1_VT B.Cu row blocked by C739's GND
  fan-out via (69.7,79.7) (its b507k via spot (69.2,79.6) is now my planned R114 GND via) -> G1_INJN, DET_CLK_DECL;
  LOOP0 lane changed (35.0 -> 24.7 mm, fan-outs 5.1/7.15, via pair (19.1,72.8)->(21.7,73.9)) -> FF_EN_A, SNS_SDA,
  FF_NTC_A_P, a GND return via refused. Row 7 gap_model on v2 rails: TX1 -0.26/-0.23/-0.26 PASS; TX0/S0/S1 within
  0.02 of b507k (PASS of the approved v2 bar). v2.1 not needed (In2 legs gap ~0.27 for 1.8 mm).
- v2c (gen_v2c 8e41742da051): N via y 80.30; C739.2 B.Cu tie to (69.2,79.6) planned. Lane trials (lt.sh, LANES_STOP):
  a23f_lt_b (b507k gen+placement), a23f_lt_v2, a23f_lt_v2c -- to see if LOOP0 moves with v2c.
## 2026-12-17 01:3x-02:0x (23f)
- Jack-line sweep sent (best 0.15/0.25 = A as laid; B to A's geometry: C +1.2, B +2.0, D +1.1 dB). Origin audit sent (rows 1-2,
  3-4, 6 read the board under test). Approved.
- R455 1.2 E WRONG: Edge.Cuts slots 97.95-108.55 x 162.25-165.35 and 78.95-94.05 (KiCad) flank J301's 3.9 mm bridge; my room
  check read copper only. jk1 stopped. Approved instead: R455 F rot 0 at KiCad (103.1,160.2) = plan (73.1,145.2); S_TRIG via
  on its trunk (102.59,161.0), branch west deleted; R455.2 tie via (103.61,159.4). gen copy s6/jack/gen_jk2 (rc3_slow.json
  f91cdfa5c58c), placement_jk2.json 401bf18edcd0; plan test a23f_jk2 (PGID 3370599).
- STANDING RULE (coordinator): any proposed part site / via checked against outline + slots/cutouts, NPTH/no-net holes,
  courtyards, keep-outs and all copper. corridor.py (a23/r11/tools, f3fa6ea67be2; old corridor_pre_geom.py) with
  --plan-board now runs a board-geometry check: moved pads + every fix row vs outline (EDGE_CLR = board's copper-edge,
  0.50) and no-net holes (HOLE_CLR = board's hole clearance, 0.25); moved parts' courtyards (rigid move from the planned
  board's pads, crtyd_dump.py KiCad py, cached in OUTDIR) vs outline and other same-face courtyards. Tests
  s6/jack/geomtest: jk1 site -> 8 fails (all in slot); jk2 site clear; R455 on R312 -> overlap 1.36 mm2. Identity: only
  added lines vs corridor_pre_geom.
- Silk G (R455 jk2 site): J301 ref keeps (66.0,149.87); R455 ref now visible but its body blocks D301's ref spot -> cascade
  D301/R312/R310/R422 -> U303 and C314 refs hidden (451 placed vs D's 452). Trials G2 (R455 1 mm further E) and G3 (1.2 mm N).
- LOOP0: bisection -- base without CLK_Q2's lane also moves (23.7 mm); v2c's GND vias off: moves again (31.8 mm). Chaotic ->
  pin (coordinator). s6/loop0/mkpin.py: tube 0.2 mm round b507k's legs (In3 121 boxes, B 38), via-pair box, end_grow [0.0].
  Pin v1: base and v2c identical to each other (33.3 mm, via pair (18.80,74.00)) but not b507k (end B square open on all
  layers). Pin v2: In3+F shut in end B's square below the via pair -> trials a23f_lt_bp2 / a23f_lt_v2cp2.
  Lane "debug": true (per lane) is what turns pairs.DEBUG on (env DRONECHIRP_COUPLED_DEBUG is overridden by lanes.py).
- 02:1x-02:3x: R455 final site plan (75.6,145.2) rot 0 (silk G5: 453 placed, no ref lost; G/G2/G3/G4 lost U303+C314).
  S_TRIG trunk ends x 74.35, B stub to via (74.35,145.2), F into R455.1; tie via (76.11,144.4). gen_jk3 rc3_slow
  bc9b73de3d88, placement_jk3 4a5637022ea1; plan test a23f_jk3 (PGID 3395306; planned stage 364 fence vias vs 362) +
  fjk3 (PGID 3395442: three lines, bridge.py, mkfix, corridor --run --plan-board 5 boards). jk2 + fjk2 stopped.
  bridge.py base (b507k rails): J201 4 fence vias, clean; J301 2 fence + R455 tie + S_TRIG F/B/via + R455 pads.
- corridor.py keep-outs added (crtyd_dump.py: rule areas, novia/notrack/nopad/nofp); test fix_ko: via/tracks in the
  fiducial keep-outs flagged; identity vs corridor_pre_geom: additions only.
- LOOP0: v2c search log (gen_v2cd, lane "debug": true): original corridor, grows 0 / 1.5: cost-to-go f -1 (start not
  connected to goal), 0 steps -> NOT a budget; grow 3.0 wanders. So "original corridor + pop" cannot work -> pin v2
  accepted per coordinator's stopping rule (34.6 mm; vias/fan-outs = b507k; base and v2c copper identical).
  pair_skew on lanes/rails: LOOP0 skew -16.5 ps both (untuned at that stage; s514 finished +0.3 ps after tune), legs each
  -0.35 mm (-2.4 ps); longest uncoupled 10.70 mm unchanged. Row 7 RX rows: rails boards meaningless (untuned skew: b507k
  rails loopback 0 -1.44 dB); s514 finished: loopback 0 -0.01 dB, all four RX rows PASS (loop0/r7/se7.py).
  !! serdes_eye's default --img overwrote docs/images/sim/serdes_eye.png once (02:2x); restored with git checkout (HEAD
  b021d5b). Always pass --img.
- 02:27 v2c + LOOP0 pin plan test a23f_q2v2cp (gen loop0/gen_v2cP; PGID 3408523) + fv2cp (PGID 3409416: three lines,
  kicad_rails, r7 clocks + RX rows, pair_skew, pp_optb, mkfix, corridor --run --plan-board).
- corr_v2 (3316799) stopped: waited forever on v2/v2/fv2.done.
- 02:4x coordinator: C430 0.55 S DROPPED (a24s_m1pt: its fan-out moved a GND via onto LOOP0's via spot -> LOOP0 43.0 mm,
  16 refused).  a23f_fr5m (with C430) stopped; package rebuilt without it (md5 placement.py 1d0153b291c6, 10f13
  078ebf17fab0); a23f_fr5m2 relaunched (PGID 3417692).  10f13 name approved; fr5m2 is the gate before the package goes to
  agent 24 (who integrates fr5m).
- image audit: 18 untracked pi_dc_pod_a23f_*.png moved docs/images/sim -> a23/plots/from_docs/. Tools with no --img
  (p28_options, tx_path_12g, tap_branches, loopback_stub, section_path) only in a tree copy or with backup/restore.
- corridor.py f1324edbccf5 (old: corridor_pre_fanout.py): moved parts' fan-out vias (via in pad, or at the end of the
  pad's net's tracks within FAN_REACH 3.0 mm) from the --plan-board (must be the test's own rails board; a part found at
  another spot -> "NOT CHECKED"), added to the geometry check and checked against the board's copper of other nets and
  MODEL_PLAN's rows of other nets.  Test geomtest/fix_fan_old (R455 at b507k's site): 2 vias found (S_TRIG via, GND tie,
  0.19 mm apart, DRC-legal); fix_fan_moved on the base board -> NOT CHECKED, as meant.
- row 5 pod p1 s514o done (-50.85 dB): row5_eval A: AA 97.7 AB 76.2 AC 59.3 AD 70.7 (LC, MC worst) PASS.
- row 3 (bankA s514, bank_leak 1 2 3 4 9 done 02:48): analysed in the private tree s6/bankT (build/ copied, docs/ own,
  em_region/out/bankA_p* -> bankA_a23s514_p*; rb.sh CH).  bank_analyse: every row's leak under its bar, worst margin
  B 3.7-12 GHz -72.1 dB vs -55 (17.1 dB); A -77.6, C -80.9 (0.05-0.5), D -75.5.  bank_path --mc 300: S2-1 worst board
  with EM: A 91.6, B 84.5, C 66.9, D 81.9 dB (bar 40) PASS.  Main docs/build untouched.
- row 5 board B p1 (s514o, -50.16 dB): row5_eval A+B: BA 94.7 BB 71.1 BC 61.0 BD 69.3 (A as before; worst AC 59.3) PASS.
- 02:58 jk3 DONE: REFUSED 659 = 659 (no line differs), SLOW/LANE/PLANNED COPPER REFUSED 0, lane diff empty, kicad_rails 2/499
  = base, fence 364 (base 362).  bridge.py: J301 4 GND fence vias (95.16/96.84 x 163.34/164.54), no foreign copper, no
  pads (target met); J201 unchanged.  slow-net items 4916 (b507k 4922).  R455 copper on rails: planned only (S_TRIG via
  (74.35,145.2), tie via (76.11,144.4)); no fan-out via of its own.  corridor (corr_jk3b, corridor.py 27775fbf45cb): geometry
  clear (courtyard, slot, keep-outs), fan-out 2 vias clear; 5 boards: S_TRIG's r10-era router chain hit by the 2 new
  fence vias; free path "NOTHING TO JOIN" fix and nofix (goal 0 cells: S_TRIG planned end to end; kicad_rails agrees).
  corridor.py: goal-0 (GOALPT=REST, nothing left) now reported as NOTHING TO JOIN, not NO FREE PATH.
- 03:13 q2v2cp FAILS: 14 SLOW ROW REFUSED. (1) G1_VT's planned via (45.03,65.40) refused by CLK_Q2P In2 (v2c lane at P
  y 65.65; b507k 65.95) -> U810.4 pin via (44.57,67.04) -> G1_INJN x4 + DET_CLK_DECL refused (v2b had it too).  (2) pin v2
  LOOP0 not exact: west diagonal 0.6 early (length-neutral), east corner cut (-0.4 mm) -> FF_NTC_A_P In3 leg/via refused,
  local re-lay -> SNS_SDA x5, FF_EN_A, FF_NTC_A_P F.  Row 7 on rails: TX1 -0.31 (b507k -0.73) PASS, TX0 -0.54 same as b507k.
  Fixes: CLK_Q2 pin row close In2 [44.55,64.85,45.55,65.95]; LOOP0 pin v5 = c08 centre tube + PIN_DIAGS (mkpin.py; old
  mkpin_v2.py) shutting 80 off-line cells of b507k's 2 centre diagonals (22.40,71.60-25.80,68.20; 36.60,68.20-37.20,67.60).
  gens loop0/gen_lp5b (base), gen_lp5v (v2c).  03:19 lane trials a23f_lt_b5 / a23f_lt_v5, plan test a23f_q2v2c5.
- 03:2x coordinator STOPPING RULE: q2v2c5 clean (0 SLOW ROW REFUSED, LOOP0 = b507k on base and v2c, kicad_rails 2/499,
  TX1 within 0.5 dB) -> package A (Q2_SIDE + pin v5 + CLK_Q2 close) + one combined test -> agent 24; else package B
  (no revb_plan, no pin row; agent 24 builds from 9c6c2d9 + its gated patches + B), Q2_SIDE continues next round; TX1's
  0.82 dB stays an open row 7 item (absolute margin 8.8 dB).
  pkg_fr5m/build_pkg.py PKG=A|B -> new_A/diff_A/md5_A.txt, new_B/diff_B/md5_B.txt (B lanes = main + In4 tab only;
  B placement 10f13 = 10f12 + R455 = 4a5637022ea1).  a23f_fr5m2 + ffr5m2 stopped (pin v2).  03:21 a23f_fr5mB (B combined,
  PGID 3445885) + ffr5mB (3447583); fv2c5 (3447521) waits on q2v2c5.
- 03:2x-03:3x LOOP0 pin search (lane trials, gens loop0/gen_lpNb base / gen_lpNv v2c): v5 (c08 + both c+-1 cells shut):
  LOOP0 refused (0 steps); v6 (left c-1 shut): exact length 35.0 but both runs shifted +1 cell; v7 (alternate c+-1): refused
  (2375 steps).  pairs.free: a diagonal step needs BOTH staircase cells free -> v8 (PIN_DIAG_FAR=1): shut the cells two
  off the line (c+-2) on both sides, so only line c can carry the run.  CLK_Q2 close v6 [44.58,64.88,45.32,66.02] moved base
  CLK_Q2 (its corner cell (45.3,66.0)) -> v8 box x to 45.22.  q2v2c5 + fv2c5 stopped (pin v5 refused).
  Lane trials v8 03:38: a23f_lt_b8 / a23f_lt_v8.
- 03:41 pin v8 EXACT: lt_b8 and lt_v8 LOOP0 copper = b507k (all 57 items).  CLK_Q2 box x<=45.2 still moved base CLK_Q2 one
  cell (its corner step (45.2,66.1)->(45.3,66.0) needs (45.2,66.0)) -> v9 box [44.58,64.88,45.12,66.02] (gen_lp9b/gen_lp9v,
  LOOP0 row = v8).  03:41 lane trial a23f_lt_b9 (base identity); a23f_q2v2c9 plan test (waiting on cores: agent 24's DRC
  bursts, busy 67) + fv2c9 (PGID 3476673).  fv2cp stopped.  lt.sh now waits for cores_ok 1 (it launched without).
- 03:4x BUDGET (coordinator, bell load 35): kicad-cli drc/refill is 300-450 % and ignores OMP -> every kicad_pieces call
  through r11/tools/drc_gate.sh (flock build/rc3/a23/drc.lock = one at a time across 23f's jobs; cores_ok.sh 4 after the
  lock; nice 19).  Installed in fv2c9.sh, ffr5mB.sh, optb/pp_optb.sh (fv2c9 -> PGID 3477855, ffr5mB -> 3477856 restarted in
  their wait loops).  Only tools/rc3/kicad_pieces.py calls kicad-cli among my tools.
  Package A rebuilt with pin v8 rows (gen_lp9v): md5_A rc3_lanes 826f6bebbbc2; placement 10f13-A 078ebf17fab0; B 4a5637022ea1.
  pfr5mA.sh ready (launch only if q2v2c9 is clean).
- 03:45 lt_b9 (base gen + pin v8 + CLK_Q2 box v9): the WHOLE lanes board = b507k's (boxdiff 0 items; CLK_Q2 22.0, LOOP0 35.0).
- 03:33/03:38 row 5 p2 (pod, podB s514o) done (-50.5 dB).  Reciprocity (ideal_l/recip_p2.txt): |S21|p1 - |S12|p2 max 0.09 dB
  below 3.7 GHz, median ~0 above (3-6 dB only in -57..-80 dB notches).  row5_eval with p2's S12 as the coupling
  (row5_eval_p2o.json): AA 97.7 AB 76.1 AC 59.3 AD 70.7 BA 94.4 BB 71.1 BC 61.1 BD 69.3 -- within 0.3 dB of p1's; row 5 PASS.
- 03:57 fr5mB (package B combined) three lines = b507k exactly (659=659, no line differs, lane diff empty, kicad_rails 2/499). README_A.txt / README_B.txt written.
- 04:11 q2v2c9 (v2c + pin v8 + CLK_Q2 box v9) NOT CLEAN: SLOW ROW REFUSED 6 (SNS_SDA x5 F/In2 at (18.6-24.5, 73.6-74.4),
  FF_EN_A F (20.7,73.3)-(21.6,74.2)).  Rest clean: LOOP0 lane line = b507k (35.0, via (19.10,72.80)); kicad_rails 2/499;
  G1_VT's via laid; TX1 -0.21 PASS; TX0 -0.54 (= b507k); sampler pass.  Cause: "ground vias beside the passives"
  (routes.py R.fanout, after the lanes) put C289.2/R423.2/C219.2/C430's vias at (18.9,73.9) (21.2,73.6) (23.1,73.5)
  (+3V3 23.8,73.5) instead of b507k's (20.4,74.1) (20.9,74.3) (22.6,73.6) (23.9,74.1); 275 vs 276 GND vias.  The lanes
  boards are the same there (lt_b9/lt_v8), so the difference enters after the lanes.
  => STOPPING RULE: package B.  fr5mB = jk3's rails board exactly; bridge J301 4 vias clean; corridor NOTHING TO JOIN x5.
  README_B.txt finished (results, LANE_PIN kept for main's rows).  diff_B current against main gen (no gen/ commits since 9c6c2d9).
  Diagnostic for the round after: plpb9.sh -> a23f_lpb9 (base 10f12 + gen_lp9b = pin v8 + box, no Q2_SIDE), PGID 3499066.
  Package A note: gen_lp9v's LOOP0 "pin" text still describes v2 (0.1 mm tube, 575 boxes); fix it before A is ever sent.
- 04:2x Package B ACCEPTED by the coordinator; sent to agent 24 (abcd41a4736b996cb) with md5_B (unchanged on rebuild).
  RENAME (coordinator): A's placement -> placement_rc3_10f14_q2.json (078ebf17fab0); "10f13" = B's 4a5637022ea1 ONLY.
  build_pkg.py names it per PKG and now writes md5_X.txt itself (old copy old_build_pkg_pre_10f14.py); old README.txt,
  md5.txt, pfr5m.sh and A's 10f13 .new/.diff moved to pkg_fr5m/old/.  gen_lp9v's LOOP0 pin note rewritten for v8 ->
  A's rc3_lanes d631146306e3 (rows the same); gen_pkgA synced.  gen_lp9b's note still old (lpb9 reads it; text only).
  Earlier lines of this file that say "10f13" for A's placement mean 10f14_q2.
  Next: lpb9 decides v2c (fan-out must keep b507k's GND via spots at C289/R423/C219, maybe planned fan-out vias) or
  pin v8 (rework).  Row 4 report.  Then strip_r10 + row 7 on fr5m's finished boards once agent 24 has them.
- 04:23 row 4 (bankB s514, bank_leak p1 2 3 4 9 done 04:05) in bankT (rb.sh B, PGID 3508784; bankB_p* -> bankB_a23s514_p*):
  bank_analyse: every row under its bar; worst margin C -71.0 dB vs -55 at 3.7-12 GHz (16.0 dB), B -71.7 (16.7),
  A -75.5 (20.5), D -75.6 (20.6); SW1 RFC -> SW2 RFC worst -83.6 dB (8-12 GHz; bank A -92.5).  bank_path --mc 300,
  S2-1 3.7-12 GHz worst board with EM: A 90.0, B 81.8, C 67.2, D 81.5 dB (bar 40) PASS.  Summary bankT/row4_summary.txt
  (A and B side by side).  Figures stay in bankT/docs; main docs/ untouched.
- 04:40 lpb9 (BASE 10f12 + gen_lp9b = pin v8 + CLK_Q2 box, no Q2_SIDE): the SAME 6 SLOW ROW REFUSED as q2v2c9 (SNS_SDA x5,
  FF_EN_A), 276 ground vias; rails board differs from b507k ONLY at C289/R423/C219/C430's fan-out vias (16-24, 72.8-74.3).
  => the refusals are PIN v8's, not v2c's.  The lane-stage boards are identical (lt_b9), so it is grid state, not copper:
  b507k's LOOP0 search took 9 s (main row: end_grow 0/1.5/3.0, big corridor), the pin row 1 s; b507k's fan-out found the
  near spots (18.9,73.9) (21.2,73.6) (23.1,73.5) blocked, the pin run did not; rc3_slow's SNS_SDA/FF_EN_A rows were traced in
  b507k's state.  Diagnostic: loop0/gen_dbgB (b507k's run gen) and gen_dbgP (gen_lp9b), routes._why_snap patched to dump
  via/keep/novia in (16-26, 71.5-76) at every stage (dbg_B.txt / dbg_P.txt), exit after the passives fan-out;
  dbg_both.sh runs them one at a time (PGID 3517222).
- 05:0x CAUSE FOUND (dbg dumps, loop0/dbg3_*.txt): routing.Router.via() bans vias in a 0.5 mm disc; _kill() lifts the ban
  only after freeze_vias() (the autorouter), so trial vias a lane search lays and rips in the PLAN stay banned for good.
  b507k's main-row LOOP0 search leaves 5 ripped trial via pairs' bans (637 cells, nothing else differs in the corridor
  12-45 x 60-79): (18.9,73.9)/(18.9,74.7) (21.3,73.9)/(22.1,73.9) (23.5,73.7)/(24.3,73.7) (28.6,68.0)/(28.6,68.8)
  (29.4,67.8)/(30.2,67.8).  Pin v8 finds its route first time: no ghosts -> passives fan-out takes those cells ->
  SNS_SDA/FF_EN_A planned rows (traced on b507k's ghosted grid) refused.  CLK_Q2 box v9: 0 cells differ.
  REWORK: lane field "ghost_vias" (loop0/ghost/patch_lanes.py; inert without it) + the LOOP0 pin row's 10 points
  (ghost/add_ghost.py).  Dump tests a23f_dbgB0 (field-off identity) and a23f_dbgQ (pin v8 + ghosts) running.
- 05:18 ghost_vias APPROVED by the coordinator for the round after fr5m (gated, agent 24 writes lanes.py + rc3_lanes.json).
  Dump tests PASS (loop0/ghost/dumptest.txt): dbgB0 (b507k gen + patch, main rows) = b507k's grid through LOOP0; dbgQ
  (pin v8 + box + ghost_vias) = B0 at all 22 stages through the passives' fan-out (276 ground vias).
  Full plan tests: plpb10.sh -> a23f_lpb10 (base 10f12 + gen_lp10b; must = b507k's three lines and rails exactly),
  pv2c10.sh -> a23f_q2v2c10 (v2c + Q2_SIDE + gen_lp10v) + fv2c10.sh (PGIDs 3551128, 3551129, 3554467).
  Ghost map (coordinator: board-wide, by lane and slow-row stage; a report, not a fix): ghostmap/patch_gen.py instruments
  b507k's run gen (gen_G); a23f_ghostmap (PGID 3546092) dumps ghost.jsonl at each lay_slow and at the freeze; ana.py.
  Stopped debug runs dbgB2/dbgP2 (their lane dumps sufficed).
- 06:1x GHOST MAP (b507k, board-wide; ghostmap/ghostmap_report.txt): only 12 vias are killed before the freeze in the whole
  plan: LOOP0's lane search 10 (= the 10 ghost_vias points exactly), LOOP1's 2 at (57.70,67.40)/(57.70,68.20).  No other
  stage (revb copper, fences, fan-outs, local nets, pairs, slow rows) leaves one.  Ghost cells: 659 at the local slow
  stage, 557 at the main one, 483 at the freeze (they stay into the autoroute: freeze_vias snapshots them into _nbase).
  Planned rows within a via's reach of a ghost: early 0/164, local 0/755, main 36/4922 on 8 nets (SNS_SDA 9, +3V3 pocket 7,
  +3V3_RF U712 tie r10 6, FF_EN_A 4, INJ1_N 3, S_RX_SEL 3, Net-(U104-OUT1_P) 2, Net-(Q504-G) esc r11 fr5f 2), rails 0/20.
  LOOP0 -> the first 6 nets, LOOP1 -> INJ1_N, U104-OUT1_P.  Upper bound: pin v8 actually lost 6 of the 36 (SNS_SDA 5, FF_EN_A 1).
- 06:2x lpb10 (base + pin v8 + box + ghost_vias) = b507k EXACTLY: REFUSED 659 none differing, SLOW/LANE/PLANNED 0, lane
  lines = b507k's (+ the ghost line), rails board 0 items differ (loop0/b10/three.txt; kicad_rails queued via drc_gate).
  q2v2c10 (v2c + Q2_SIDE + pin v8 + box + ghost_vias) CLEAN: REFUSED 659 none differing, 0 SLOW/LANE/PLANNED, lane diff only
  CLK_Q2 + ghost line, kicad_rails 2/499, G1_VT's via laid, TX1 -0.21 PASS, TX0 -0.54 (= b507k), samplers pass, RX rows
  within 0.17 dB of b507k (untuned).  fv2c10's pp + corridor pending.
  PACKAGE A2 (round after fr5m): build_pkg.py PKG=A2 (gen_lp10v + main lanes.py + ghost hunk): lanes.py 2520e488fb49,
  placement.py 1d0153b291c6, placement_rc3_10f14_q2.json 078ebf17fab0, rc3_lanes.json c959d778d6d9, rc3_slow bc9b73de3d88,
  revb_plan 8e41742da051, silk b77729ea9c1e, tune c3dda96e48fc.  README_A2.txt.  A and B rebuild unchanged.
  Combined test pfr5mA2.sh -> a23f_fr5mA2 (PGID 3579125) + ffr5mA2.sh (3579251; jack + v2c corridor, bridge).
- 06:30 Coordinator: A2 = fr5n (routed alongside fr5m); LOOP1 two-point ghost_vias added to A2 (main LOOP1 row) ->
  rc3_lanes 7b3b031cece6 (md5_A2).  No-op proven (loop0/ghost/dumptest_loop1.txt: b507k gen + patch, 45-75 x 55-85, 0
  cells differ through LOOP1).  a23f_fr5mA2 had started 06:25 with the old A2: stopped (run dir moved to
  pkg_fr5m/old/run_a23f_fr5mA2_stopped_0626) and restarted 06:27 with the new gen_pkgA2 (PGID 3581959) + ffr5mA2 (3583374).
  When fr5mA2 + ffr5mA2 are clean: send A2 to agent 24 (builds gen_fr5n from 9c6c2d9 + its gated patches + A2, 2 seeds).
- 06:3x q2v2c10 COMPLETE, all clean: pp (optb/post_a23f_q2v2c10) = fr5mB's gate for gate (same standing planned-board
  FAILs; counts and the sealed plan md5 differ only); corridor v2c (R113/R114/R116, 5 boards): geometry clear (46
  keep-outs), 5 fan-out vias clear, 40/40 free-path checks free (the hits are the old CLK_Q2 router chains Q2_SIDE
  replaces).  lpb10 kicad_rails 2/499 = b507k.
- 07:0x A2 CLEAN on every listed check (README_A2 RESULTS); SENT to agent 24 as fr5n with md5_A2 (07:02).  Copper
  board-wide: A2 vs q2v2c10 = S_TRIG 14 + GND 7 (jack); vs fr5mB = CLK_Q2 pair 42 + GND 15 + +3V3_RF 4.
  FINDING (pair_skew / necks; loop0/skew/necks2.txt, tools/neck2.py): pair_skew reads differ on identical copper (LOOP1
  lane 1 +14.6 b507k/A2 vs +2.6 fr5mB/q2v2c10; CLK_Q0, P2C_CLK, GTP RX0 a few ps): the tracer's path choice where
  same-net copper only grazes.  LOOP1_P's via (57.20,67.00) touches the B.Cu leg x=57.52 (<= 5 um, neck 0) closing a
  1.33 mm loop, on b507k, A2 and all 5 finished boards: LOOP1_P's length is fab-dependent (~8 ps vs 5.3 limit).
  Narrow joins (neck < 0.127 board min; KiCad min_connection 0.0 so DRC never checks): ~400 per finished board, 6-7
  matter; one load-bearing on all 5: FF_NTC_B_P B.Cu stub (51.40,80.10)-(50.60,80.10) from C447.1 (10nF) ends 0.14 mm
  off the trunk's centreline (50.44,79.61)-(50.50,81.20): neck 0.063 mm, the only join for C447.1.  Reported to main.
- 07:0x a24: A2 integrated as gen_fr5n (9c6c2d9 + NEAR_AUDIT + TRACK_NOSTACK_NM + new_A2; list 30e4724e9886; differs
  from gen_pkgA2 only in rc3_place.py and routing.py); plan test a24s_fr5n started 07:03 (fr5m's 5 flags + Q2_SIDE),
  compared against a23f_fr5mA2 and a24s_fr5m.  fr5m s515/s516 routed, 0 nets in pieces; finish waits for finish_gen.
  Next for me: S6 (strip_r10 + row 7) on fr5m's finished boards when they appear (watch b2fqan5jw), then fr5n's.
- 07:1x-07:4x FIX_NECKS (coordinator's order, before S6): work in build/rc3/a23/r11/necks/.  CORRECTION sent 07:16:
  C447.1 is NOT on the 0.064 graze (its stub ends 0.1 mm inside R463.2, which sits on the trunk; my 07:03 scan joined
  pads only by ends in their box).  KiCad DRC at min_connection 0.127: s514 10 connection_width items, s501 7 (t*/mc/).
  Tools: neck_lib.py (pairwise joins + graph; union_spots = KiCad's measure reproduced: ERROR_OUTSIDE 5 um merged
  copper, outline necks ARC 0.3; gives G1_VT 0.0115 / LOOP1_P 0.0919 / +3V3_SZG 0.0272 exactly), neck_gate.py (FAIL on
  KiCad-confirmed load-bearing necks of tracks/vias/pads), fix_necks.py (BRIDGE through the spot / GAP + U-turn length
  compensation on pair_skew nets / zone spots reported), fill_necks.py, union_necks*.py, pinch_split.py, ps_cmp.sh,
  run_fix.sh, kmap.py.  GND top pinch 0.0002 at (79.943,119.206): cutting it leaves the island whole (not load-bearing).
- 07:5x fix_necks v2e on the s514 copy: KiCad (min_connection 0.127) connection_width 10 -> 0, unconnected 0 -> 0,
  violations 10 -> 0.  9 spots (KiCad lists GND top's crack twice, 0.0002/0.0122): 6 BRIDGE (2 of them loops made
  solid), 3 BRIDGE into a fill (GND via 83.8,83.45 F+B; U811.5), 1 PATCH over the crack in GND top at (79.943,119.206)
  (a 0.4 um notch the filler left: not an island, not thin copper, so no zone setting fixes it), LOOP1_P GAP: via
  (87.2,82.0) west 0.129 with LOOP1_N's F track (86.6,81.4-82.8) pushed 0.005 west.  pair_skew: its walker takes a
  via's entry tracks whose far end reaches the via copper as the via itself (extract_rf short_via), so the via move is
  invisible to it (copper -0.147 mm, ~0.9 ps by the copper); v2d's U-turn compensation of the copper read +0.90 ps, the
  even split +0.50: v2e keeps pair_skew's model unchanged (tune's), no compensation.  Patch in necks/patch/.
- 08:4x FIX_NECKS DONE, sent to the coordinator (cc agent 24): patch build/rc3/a23/r11/necks/patch/ (README_necks.txt,
  md5_necks.txt; fix_necks c92f0db5b4e6, neck_lib 3e877c48a282, neck_gate 32664365d599, finish.sh.patch (clean step,
  DRONECHIRP_FIX_NECKS=1, subdirectory, 16_fields kept), gates.sh.patch (necks row); gen/project.py:34 min_connection
  0.127 is the coordinator's).  Final code: s514 cw 10->0, other DRC 0->0, pieces 0->0, pair_skew max 0.10 ps, gate PASS;
  s501 cw 7->0, other 8->8 (old), pieces 5->5 (same), 0.10 ps, PASS.  Finish test (necks/tree, finish_test*.sh): flag 0
  = unpatched but new-item UUIDs; flag 1 fixes 10->0, gate PASS.  LOOP1_P: pair_skew's model held (copper -0.147 mm,
  ~0.9 ps, outside pair_skew's short_via model; alternatives +0.90 / +0.50 ps measured).
- 08:40 S6 on fr5m: s6/fr5m/s6fr5m.sh 515 (PGID 3667732) and 516 (3667828) wait for the finishes' gates.txt, then row 7 + lane
  EM boxes (2+2 threads each, cores_ok 2), row 7 (classes, gap_model laid/designed, r7tab), pair_skew, strip_r10,
  phase_kept_fr5m.py (lane from the tag, PK_OUT).  Outputs s6/fr5m/sR/.
- 08:42 (v5 08:44: PGIDs in a23f_pgids.txt; early lanes on pre/in copy; rerun = newest *_fields beside a fix_necks clean log, same folder per the coordinator) coordinator: fix_necks installed as packaged (md5s matched; gen min_connection 0.127); pair_skew model for
  LOOP1_P approved.  515/516 finish with the old finish.sh (their bash holds the deleted inode: safe), then clean+fields
  rerun with FIX_NECKS=1.  S6 v3: s6/fr5m/s6fr5m.sh 515 (PGID 3669088) / 516 (3669095): pre-scan fix_necks on a copy of
  the first 16_fields -> spots_in_boxes.py (lane boxes KiCad frame: l0 x 30-73.5, l1 x 66.5-110, y 42-88.5, +1 mm;
  checked with J701/J801/FL?01/U811/U103).  On s514/s501 every lane-1 spot hits (G1_VT, LOOP1_P, GND via 83.8,83.45,
  U811.5), lane 0 clear: lane 0 starts on the first 16_fields, lane 1 waits for the rerun (detected by fix_necks' summary
  in a f_a24s_r10sR* *_clean/log.txt); the rerun's spots re-checked; row 7 + pair_skew on the rerun's 16_fields.
- 08:4x agent 24: the reruns are finish tags f_a24s_r10s515_necks / f_a24s_r10s516_necks (input 14_cav, STEPS
  clean,fields, FIX_NECKS=1, the seed's finish env): finished board _necks/2_fields; first pass 16_fields unchanged; each
  starts after its first pass's seedpost.  s6fr5m.sh's rerun() finds _necks/2_fields as is (no change).
## 2026-12-17 08:5x-09:1x (23f) -- fr5n's LOOP0_P plan gap (the coordinator 08:4x)
- CAUSE (traced lane trial a23f_ltn_tr, fr5n env, s6/loop0/n2/gen_trace = gen_fr5n + an A23_TRK traceback in routing.track):
  LOOP0_P's B leg (plan (15.02,72.156)-(15.02,75.2862)-(18.48,75.2862)) is routes.leg_ties' planned copper; the lane's end-B
  fan-out (pairs._fanout) starts on the grid cell (18.50,75.20) that overlaps it, not on its end: 0.0885 mm apart (N 0.0243).
  tidy.snap_ends' UUID-order coin flip closes it later (fr5m 515: P diagonal moved, N stub tilted; fr5n 517: P stub tilted
  toward R720/R721's GND vias -> drcfix took them out; N run moved).
- FIX (test gen s6/loop0/n2/gen_n2 = gen_fr5n + patch_join.py --row): lanes.py "join_ends" (mm) lane field + _join_ends():
  after the lane is laid and logged, the lane's own loose ends within tol of a loose end of the net's earlier copper on that
  layer move onto it (planned end stays; track and router item re-stamped in place; no item/UUID added).  LOOP0's pin row
  "join_ends": 0.2 (+ join_ends_note).  Log: LOOP0_P B (18.50,75.20)->(18.48,75.2862) 0.0885; LOOP0_N (18.50,75.80)->(18.48,75.7862) 0.0243.
- DUMP TEST (add_dump.py: per stage md5 of every grid array + box 10-30 x 65-80 cells; dcmp.py): gen_n2 vs gen_n2off (field
  off), fr5n env, 22 stages through the passives' ground vias: identical through "before lane LOOP0"; after it only the
  re-stamp's 102 B.Cu cells (18.0-18.7, 74.5-75.0), the same set at every later stage; run.logs identical but the join line.
- GAP SCAN (n2/end_gaps.py, n2/gap_choices.py -> n2/gap_choices_rails.txt): b507k 9 lane gaps, fr5n 10 (+CLK_Q2P In2 0.05).
  Only LOOP0_P costs (stub tilt -0.031 vs R720's via); CLK_Q2P In2: one way exactly 0.150 (routed boards took the safe way);
  RX0_N/RX1_P one way +0.009/+0.024 vs +3V3 via (65.90,28.10).  Main rows not fixed (coordinator).
- Running: a23f_fr5n2 plan test (pt_n2.sh, PGID 3700800, waiter 3697482), a23f_n2s517 routed (rs_n2.sh, 3699119, waiter
  3697539), s6fr5n.sh 517/518 (3701372/3701373; row 7, pair_skew, lane 0 EM gated <= 8 EM cores, strip_r10 lane 0).
  Reported to the coordinator 09:14.
- 09:1x coordinator: join_ends on LOOP0's pin row ACCEPTED for fr5n2; CLK_Q2P In2 gap: confirm the stub moves on n2s517 (else
  join_ends on CLK_Q2's row too); main rows' gaps wait for agent 24's geometric snap_ends.
- 09:42 plan test a23f_fr5n2 (n2/post_a23f_fr5n2): refusals 659 (0 lines differ from b507k or fr5n); lane lines vs fr5n: the
  join line only; rails boardcmp vs fr5n: LOOP0_P diagonal + LOOP0_N run (start moved), nothing else; kicad_rails 0/81;
  plan_drc 0; plan_gates = fr5n's (gates_planned 5 FAIL); rv as b507k.
- 09:52 routed a23f_n2s517 (n2/post_a23f_n2s517): vtypes silk 1, dangling 26, via_dangling 1, zones_intersect 4 = 32 = fr5m;
  R720/R721 GND vias laid (47.28/46.30, 89.7862); CLK_Q2P In2 stub moved (safe way), no CLK_Q2 join_ends.  Routed-board lane
  gaps LOOP1_N F 0.19 / RX0_P 0.175 / P2C_CLK_N 0.15 = 515's and 517's (main rows).
- PACKAGE A3 (pkg_fr5m/build_A3.py; README_A3 379276238053, md5_A3 3d7eb7bff3d1): A2 + lanes.py cc779d08dc7c + rc3_lanes.json
  9b4f6f809ec6.  Sent to agent 24 and reported to the coordinator 09:5x.
- 09:58 agent 24: A3 integrated (gen_fr5n2 = runs/a23f_n2s517/gen file by file); a23f_n2s517 ADOPTED as fr5n2 seed 517 --
  agent 24 finishes it (f_a23f_n2s517; do NOT finish it myself); plan test a24s_fr5n2, seed 518 -> a24s_n2s518
  (f_a24s_n2s518); fr5n 517/518 finish after (tickets 7/8).
- 10:00 coordinator: fr5n2 = release candidate alongside fr5m.  S6 watchers s6/n2/s6n2.sh n2s517 f_a23f_n2s517 (PGID 3741173)
  and n2s518 f_a24s_n2s518 (3741174): row 7 four clocks (abs + 0.5 dB), pair_skew, both lanes EM (<= 8 EM cores), strip_r10,
  phase_kept -> s6/n2/sR/.  fr5n low priority: s6fr5n 517/518 stopped (3701372/3701373); fr5n/s6fr5n_low.sh 517 (3741175)
  lane 0 + strip_r10 after both fr5n2 S6 are done (pairs with n2s517: same seed, R720/R721's vias the difference); 518 dropped.
  s6fr5n2.sh (lane 0 only, 3740483) stopped before it did anything.

## 11:11 fix_necks v2 (the coordinator's URGENT ruling 10:4x; tickets 5-8 held for it)
- v2c = r11/necks/v2/fix_necks.py = r11/necks/patch_v2/fix_necks.py (md5 20baf20b4da3): pair_skew before/after (exit 2 on
  >0.5 ps or a new fail); tuned neck: GAP trial measured, leg change >0.1 mm -> BRIDGE + measured U-turn compensation
  (own leg, then the pair's other leg), else GAP.  Approved by the coordinator (10:5x, 11:0x).
- Single runs: 515 14_cav exit 0 (BRIDGE + LOOP1_N corner 0.302 mm, -1.12 -> -1.11 ps, cw 10->0, lane row 0.38 [0.3,4.7]
  unchanged); s514 14_cav (v2a, same GAP path) exit 0 (GAP, +0.01 -> +0.07).
- Full finishes: r11/necks/finish_test2.sh 515 514 in tree2 (PGID 3808548, from 11:07; ft2.log).  First start (11:04)
  ran main's finish.sh via its symlink (v1, into build/rc3/finish/ft2_515): stopped, folder removed; tree2 now has real
  copies of finish.sh/gates.sh.
- Package r11/necks/patch_v2/ (README_v2.txt, finish.sh.new message line, diffs, test logs): send when 515's finish passes.
- Item (c) report done: r11/shortvia/README.txt (sv_report.py; s514, n2s517): send after the patch.
- S6: fr5m 515/516 on the bad _necks boards stopped 10:44 (lane-0 EM from the first finish left running);
  s6fr5m_n2.sh 515/516 (PGIDs 3807592/3807594) wait for f_a24s_r10s51x_necks2.
- 11:42 patch_v2 sent to the coordinator: v2d 4cc5341072fd + finish.sh.new 4ffcc62437f6; 515 full finish
  (t3/DroneChirp-TXR tree: the test tree must be named DroneChirp-TXR, pair_skew names its pair list after the folder)
  passes pair_skew/necks/DRC 0.  s514 finish running (gates3.sh PGID 3831942 -> finish_test2.sh 514); then send its line.
  shortvia report and upstream_proposal.txt sent (report only).
- 11:43 v2 installed by the coordinator at a438c39 (fix_necks 4cc5341072fd, finish.sh 4ffcc62437f6); tickets released; necks2 S6 watchers wait for agent 24's reruns; s514 finish line still to send
- 12:03 s514 finish line sent (v2d GAP, pair_skew/necks PASS, DRC 0).  fix_necks v2 task DONE.  Open: S6 watchers (s6fr5m_n2.sh 515/516 PGIDs 3807592/3807594 on _necks2; n2/s6n2.sh n2s517/n2s518 3741173/3741174; fr5n/s6fr5n_low.sh 517 3741175; lane-0 EM 515/516 from the first finish still running under 3742036/3740507).
- 12:54 coordinator: v2e (sort KiCad's report geometrically; seeded twin finishes differ at 15_clean).  v2e = r11/necks/v2e/fix_necks.py 98c8d74facfd (drc_sorted in kicad_drc); tests run_e.sh PGID 3888824 (inputs copied into v2e/in515, in514: kicad_drc writes a temp dir beside its input)
- 13:14 patch_v2e sent (98c8d74facfd): seeded twice byte-identical (183888ea0612); v2d vs v2e: one GND crack patch (two KiCad items at one spot) differs 0.016 mm, rest identical.  Open: S6 watchers only.

## 2026-12-17 15:15 lanemix study sent (report only)
- build/rc3/a23/lanemix/README_lanemix.txt: Q1 table (n2s517), Q2 A/B blocked (plan changes), T2 recommended (In2 bumps on
  TX0's In2 run 6-7 mm/leg -> half-spread 2.3-2.7 ps, 0 vias, tune only), Q3 costs.  No package.
- Open: S6 n2s517/n2s518 (s6/n2, PGIDs 3741173/3741174) -> report first when done; fr5m necks2 515/516 (3807592/3807594);
  fr5n 517 low (3741175).
## 2026-12-17 15:18 T2 accepted (coordinator): agent 24 adds DRONECHIRP_LANE_IN2_MM (6.0 mm/leg) to its LANE_FINE patch
- Sent 24 the bump sites (lanemix/fix_T2.json; chunks from the In2/F via y 66.6 north: W0.4 E1.0 W1.0 W0.8 E0.3), clear.
- lanemix/bumpbias.py (2D FD + MTL): self-coupling bias per bump a=1.0: -0.11 ps (In3 GND below) / -0.27 (In4 below);
  T2 at ~6.9 mm: about -0.7 ps (+ ~-0.2 for the chunk 2-3 same-side neighbour): lane 0 faster than pair_skew says.
- Ready, not started: s6/t2/s6t2.sh R FDIR (boxdiff decides lane 1 EM reuse; row 7, skew, lanemix model, lane 0 EM,
  strip_r10, phase_kept).  Start it when 24's fr5n2 517 re-finish (both flags) is named.
## 2026-12-17 15:37 agent 24's T2 sites checked (clear; not materially worse); sent to main and 24
- fix_T2_24.json / room_T2_24.txt clear; +2V8_GNSS diagonal under bump 3 (|P-N| 0.37 mm); fallback: drop bump 3 if lane 0
  GNSS rows lose > 0.5 dB vs n2s517.  Bias about -1.0 ps (README addendum).  s6t2.sh has the xcross row (+2V8_GNSS first).
- Waiting: ticket 9 board name (24) -> start s6/t2/s6t2.sh 517t2 FDIR (setsid; record the PGID).  n2 S6 report first.
## 2026-12-17 19:45 S6 n2s517 + fr5m necks2 515/516 reported to main
- n2s517: row 7 PASS (TX1 -0.26), pair_skew 1 over (lane match [0.1, 5.4]), EM l0 all PASS (pod line 60.3, +4.3 vs fr5m),
  l1 TX lane pair bound 63.1 FAIL as fr5m (ruled 72.5/72.4); fr5m 515/516 n2: row 7 FAIL -0.82, lane match PASS, ruled 80.9/72.3.
- Open: n2s518 EM (PGID 3741174; ETA ~21:00); s6t2 517t2 (PGID 4087204, waits for f_a24s_n2s517t2 gates); fr5n 517 low (3741175).
## 2026-12-17 19:58 T2 board (f_a24s_n2s517t2) S6 interim sent: lane match PASS [0.2,2.7], row 7 identical, model = pair_skew,
  bias -0.94 ps (35 % In3 GND), +2V8_GNSS |P-N| 0.37; rows: both lane EMs run (both boxes changed), bankA +3V3_PLL widths
  (ruling asked, recommend no re-run).  EM l0 from 19:56, l1 next; then strip_r10/phase_kept (s6/t2/s517t2, PGID 4087204).
## 2026-12-17 20:05 release S6 table (coordinator): s6/rel/ (README_rel.txt, s6rel.py, launch_vias.py, rows36.sh)
- Preview on ticket 9: rows 3-6 differ from s514/s511 -> rows36.sh on ticket 9 running (PGID 4099499; waits for EM slots).
- R1: when agent 24 names it -> s6t2.sh-like lanes per boxdiff vs ticket 9, s6rel.py table, rows36.sh R1 for any box differing.
## 2026-12-17 20:09 R1 = finish/f_a24s_n2s517r1 (ticket 11), R2 = f_a24s_n2s518r2 (ticket 12) per agent 24; release gen e158d18.
- s6/rel/s6r1.sh f_a24s_n2s517r1 R1 started (PGID 4101301): waits for R1's gates + extract, then s6rel table, whole-net rows,
  carry / wait-for-t9 / measure per box, strip_r10/phase_kept, bound+row5_eval, bank_analyse/bank_path, summ.py -> rel/R1/TABLE.md.
## 2026-12-17 20:12 R2 light check (coordinator): s6/r2/r2light.sh (PGID in a23f_pgids.txt): no EM, no table. Baseline model on
  n2s518 done (nominal -0.03, corners -0.13 -5.43 +4.33 -0.97 = pair_skew 0.03 [0.1, 5.4]). R2 (f_a24s_n2s518r2): waits for its
  gates, then for rel/R1/done, then pair_skew, row 7, pieces+model; r2cmp.py -> r2/R2/r2cmp.txt against n2s518. Watcher: watch23c.sh.
## 2026-12-17 20:37 n2s518 S6 done (20:33) and reported: row 7 PASS (= n2s517); pair_skew lane match 0.03 [0.1, 5.4] FAIL (1 over,
  as n2s517; model -0.03 / -0.13 -5.43 +4.33 -0.97); lane 0 all PASS (pod L1 60.3); lane 1 TX lane pair bound 63.2/63.1 FAIL
  (= n2s517, fr5m 63.0); phase_kept ruled 80.8/80.5, 72.5/72.4. All rows within 0.5 dB of n2s517. Tool: s6/n2/cmp3.py.
20:39 note: fr5n 517 low run started em_l0 at 20:38 (its own gate: <= 3 strip_iso r10a23s jobs); 4 S6 EM jobs = 8 cores now (t2 l0, t2 l1, t9 J701, fr5n l0).
## 2026-12-17 20:58 t9 row 6 J701: worst S11 1.15-1.61 GHz -24.35 dB (= s511, PASS; inputs identical). Restarted rows36 t9 and the
  R1 runner as rows36b.sh / s6r1b.sh (PGIDs 4117737 / 4117738): slot rule <= 3 S6 EM jobs before a start (4 jobs = the 8-core
  cap; was <= 2), J701 kept. J801 started 20:58. Old PGIDs 4099499 / 4101301 stopped.
## 2026-12-17 21:23 t9 row 6 J801: -26.90 dB (= s511, PASS). Row 6 on ticket 9 done (J701 -24.35, J801 -26.90). bankA on t9 started 21:22.
## 2026-12-17 23:46 R1 landed (f_a24s_n2s517r1, 70758afa0a0c, gates 23:43; same 35 FAIL classes as t2). Runner restarted as
  s6/rel/s6r1c.sh (PGID 4176021): R1's own EM first (L0, L1, bankA, J801 = MEASURE on R1), whole-net rows beside, then waits for
  t9's pending runs (bankB, secA, secB, J701 carried from t9). t9: bankA EM done 23:42, bankB started 23:42. R2 landed
  (8b5530188959), its light check waits for rel/R1/done. Reported to coordinator and agent 24.
## 2026-12-17 23:48 coordinator: fr5n closed (DECISIONS cb360f7) -> stopped fr5n 517 low (PGID 3741175) at 23:48; R1 lane 0 EM
  (r10a23sR1l0) took its slot at 23:48 (other waiters SIGSTOPped by PID until it started, then CONT). R1/R2 in DECISIONS 4c2e9e7.
  When rel/R1/TABLE.md is done report: every row, bar, base (fr5n2 517 or ticket 9), measured on R1 or carried (board + identity).
## 2026-12-17 23:54 R1 whole-net rows done: row 7 PASS (= t9 = n2s517), pair_skew 0 over, lane match 0.3 [0.2, 2.7] PASS
  (= t9), xcross +2V8_GNSS 0.78/1.15/0.37 (= t9), model +0.33 / +0.26 -2.66 +2.74 -0.18 (= t9 = pair_skew). R1 EM running: L0
  (23:48), bankA (23:53). summ.py rewritten (v1 kept as summ_v1.py): adds the how-obtained column and base columns ticket 9 /
  fr5n2 517; tested on partial R1 results.
## 2026-12-18 00:15 t2/s517t2 (ticket 9) lane EMs done 00:12. Lane 0 vs n2s517: pair bound 68.1/67.7 -> 67.2/66.6 (band now FAIL
  pair bound), ruled 80.9/80.6 -> 79.5/78.9 (PASS), diff -1.7/-1.9, CM -1.2/-1.3 dB: bump-3 fallback (>0.5 dB) tripped; reported
  to coordinator with recommendation KEEP T2 (loss in diff as much as CM -> extra In2 length, not bump 3's asymmetry); offered
  an attribution EM (t9 copy, bump 3 straightened, lane 0 box, lowest priority). Lane 1 unchanged (63.2 pair bound, ruled 72.5).
## 2026-12-18 00:19 coordinator ruling DECISIONS 49ab4f3: R1/T2 stand; bump 3 decided by EM: varA (bump 3 straightened) beats
  t9 by > 0.5 dB on ruled AND pair bound (my reading: worst and band each) -> drop bump 3 (R3), else no more bump work.
  s6/t2/straighten.py -> varA (6 out, 2 in; In2/leg 16.814 -> 15.394) and varB (24 out, 8 in; -6.000/leg); proven with own
  extracts (ext/), lanemix/boxdiff.py and t2/wholediff.py: only TX0_P/N In2 at the sites, vias/pads/zones/fps equal. No In2 GND
  near bump 3 (no refill needed). varrun.sh varA / varB (PGIDs 4189549 / 4189572) wait for R1's and t9's EM starts (B also for
  A), then slot rule; strip_r10/phase_kept with t9's l1 (r10a23s517t2l1). Proof + criterion reading sent to coordinator.
## 2026-12-18 00:20 coordinator confirmed the criterion reading (all four > 0.5 dB vs t9) and accepted varA/varB and the run order. Report when A lands (B with it if finished).
## 2026-12-18 01:24 coordinator: use turns sparingly. One background wait (b2l65tl7m) until rel/R1/done, t2/varA/done or any 'exit [1-9]|watchdog [1-9]' in R1/t9/varA/varB logs (10 h cap). Watcher monitor stopped. t9 pod p1 done 01:22 (watchdog 0), pod p2 started 01:22. Owed: TABLE.md report, varA vs criterion (B if done), R2 light check after TABLE.md.
## 2026-12-18 06:46 R1 TABLE.md written 06:44 (R1 EM: bankA 02:27, J801 02:52, L0 04:09, L1 06:38). bank_path A/B had failed on both t9 and R1 (private bankT lacked sim/em_lib/data/compact.json; logged exit 0 regardless) -> rel/bpfix.sh (copies em_lib/data, reruns bank_path A/B on t9 then R1); summ.py now puts bank_path's MC-300 S2-1 worst (bar 40) in rows 3/4. R2 light check started 06:45. varA EM started 04:14. Waiting (bjzqepj9w) for bpfix.done + r2/done, then rerun summ.py and report.
## 2026-12-18 06:49 coordinator audit: $? after $(date) in echo is date's status. fix_rc.py fixed 44 echoes in 23 non-running scripts (.new + bash -n + mv); running r2light.sh / varrun.sh left; queue.sh copies in private trees left (snapshots of tracked code, unused). rel/audit.py checks each step (log free of Traceback/Error; outputs non-empty, newer than the step's start); summ.py marks a row INCOMPLETE if its steps fail. Audit now: all R1/t9/R2 steps OK except bp_A/bp_B (bpfix rerunning, started 06:45); varA/B in progress. R2 light check done 06:49: lane match 0.03 [0.1,5.4] FAIL -> 0.33 [0.2,2.7] PASS, 26 intra-pair rows PASS, none moved >= 0.05 ps; row 7 identical PASS; model = pair_skew. Waiting bsy7t0om2 for bpfix, then summ + audit + report.
## 2026-12-18 07:11 R1 TABLE.md rebuilt 07:10 with bank_path (bpfix: t9 06:52/06:58, R1 07:03/07:09, 0 Traceback); audit: every row's steps pass. Reported table + audit + R2 to coordinator. Left: varA/varB (EM in p2), then four-number criterion report. One wait armed for varA/done.
## 2026-12-18 08:16 varA done 08:15 (audit OK): pair bound 66.9/66.4, ruled 79.1/78.7 vs t9 67.2/66.6, 79.5/78.9 -> no improvement (all four -0.2..-0.4) -> criterion: no more bump work. Pod line L1 60.1 -> 57.8 on varA (not re-aimed; reported). Waiting up to 25 min for varB (be6ivsblt), then report A (+B).
## 2026-12-18 08:17 varB done 08:17 (audit OK): pair bound 66.5/66.4, ruled 78.5/78.4 -> no better than t9 either; the lane 0 loss vs n2s517 is not the bumps. varrun.sh and r2light.sh (now finished) fixed with fix_rc.py. All owed items reported once this goes out.

## E7 DONE (2026-12-18 14:25): the pod's neck tools forked for the ECP5; report build/rc3/a24s/e7/E7_REPORT.md
- Patches against ECP5 f905d1d (both apply clean to git archive f905d1d; applied files == tested):
  e7_route_necks_tools.patch 022355cc0cd28efa781e9d4572bd756d (new tools/route_neck_lib.py 9861ee245ac4,
  route_neck_gate.py 3df1f1e4433e, route_fix_necks.py ba5778fb5260); e7_project_min_connection.patch
  6804e76c241d961f6beaa395465b9632 (gen/project.py min_connection 0.127 + DRU "BGA fanout escapes" rule:
  connection_width 0.1 for A.Type != 'Zone' && A.intersectsArea('BGA_FANOUT')).
- Identity: fork gate == pod gate line for line on s514 16_fields (135, FAIL 3) and R1 (134, PASS).
- la12q_v6h fix (fix/la12q_v6h_fn3): KiCad connection_width 18 -> 6 (release rules), 12 BRIDGEs; left: 4 pour pinches,
  SDRAM_DQ1 0.1 mm escape past BGA_FANOUT (NARROW TRACK), 1 KiCad spot the lib cannot reproduce (GND B.Cu 0.079 at the
  BGA corner).  drc_gate --base 0 new; pieces --base 0 worse (420/765/770 both); pair_skew 19 measured rows unchanged;
  lane match NOT MEASURED on la12q_v6h and c3s1 (TX clocks unrouted).
- Router unaffected: no gen/ code reads min_connection; zone fill hash 9c6f9659fe525ed1 at 0.0 and 0.127.
- Scratch tree, stage and the fn/fn2 boards removed; outputs in e7/out, e7/tools_final, e7/prj.

## E9 (2026-12-18 15:08, started): the rp18 planned board's placement-gate items at source (build/rc3/a24s/e9)
- Coordinator's E9: 11 parity, 5 items_not_allowed, 2 edge + 1 isolated, the GND 0.079 sliver, the planned necks +
  WDT_EN; patches against ECP5 a78c236 with --planned identity builds (seed 4, E6's env).  The 6 clearance items are
  agent 24's (E8).  Commit nothing; scratch trees e9/t0 (traced build), e9/src (patch drafts).
- PGID 237531 run_trace.sh (one --planned build with a copper tracer in t0/gen/routing.py, core 27), 15:05.
- p1 drafted: gen/board.py BOARD_FIELDS = LCSC, MPN, Production (build and --sync-values), e9/patches.
- 15:30 causes found (trace t0): parity = gen/board.py copies only LCSC/MPN; fiducial items = router keep-outs tested at
  centre lines (GND vias from Router.fanout 1.65 mm off a local fiducial, +5V widened by Router.fatten into it); R405 =
  frozen placement left at x 45 when the rules audit moved SMA bridge (44,48) to (45,49); isolated = in4_plan_v6
  RF-A-3 orphan (jumper walled in, C1437.1 no via); C1075 sliver = railplan._spot_near stub from the pad's corner cell;
  +2V5_SMP via pair = railplan._grow growing two power_stitch companions 0.5996 apart to 0.6 mm.  Other necks: same-net
  grazes from fan_part, fatten, supply_pass, route_power, revb_copper (recommend: route_fix_necks at step 6).
- Patches e9/patches: p1 dbf34439 board.py; p2 aceca816 routes+routing; p3 c4155837 placement.json; p4 adc907c0
  routes (drop_orphan_pours); p5 aa0274cb railplan; p6 aa4d4048 railplan.  Builds: p1 (24), p3 (25), p2 (26) running;
  chains 245000 (27: p4, p5 after trace), 245001 (24: p6), 245002 (25: all).  Control = e6_plan 995646f7 (gen/ same).
