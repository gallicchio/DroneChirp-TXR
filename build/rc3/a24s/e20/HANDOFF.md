# e20 HANDOFF (ECP5 layout agent 25, 2026-12-19 ~21:50)

Task 1 (combined stack, flag-off identity): DONE, PASS.
- e20/stack = ECP5 0207c6e + E19 v3 (eb0e7a13), graze v2 (c16e5a54), P26 tie join (85d28cd1), E20 v3 (f36ff0f2),
  E20b after graze (f022c9b1), plain git apply in that order, no merged variant needed.  patches/stack_series.txt,
  patches/stack_series.patch 98ffa705 (the tree's whole diff).  gen md5s: out/stack_gen_md5.txt.
- run_stack_off.sh (PGID 681256 ENDED): 2016 s, cmp_items vs e13i 14149 = 14149, 0 / 0 (out/cmp_stack_off_vs_e13i.txt).
- E16 overlap (out/ovl, scratch git e20/ovl, branches loc11/loc11b/sd11/sd11_mine): series_on_e16_loc11.patch 3dd71cea
  (live loc11 routes 1c12a20f), series_on_e16_sd11.patch 2de9d319.  Conflicts: routing.route_net (E16 defer vs E19
  fg_cls, adjacent, 3-way clean); routes.planned_lanes (held_l vs fast_gap_order, adjacent, 3-way clean); routes new
  _lane_path vs E19 fast_gap_order (same insertion point; keep both); sd11: P26 revb_copper vs site D u1405_vpos line
  (keep both, u1405_vpos after the P26 block); tidy E20b needs graze first.  railplan/localplan: untouched by mine.
- boards2/boards3 deleted.

Task 2 (pairs.py 0 steps): DONE (see logs/progress.txt 22:25; psrv/r2..r5 logs); psrv stopped, PGID 684232 ENDED.
- run_psrv.sh (PGID 684232): routed build of e20/stack flags off, parks at the coupled pass (DRONECHIRP_PAIR_SERVER=
  e20/psrv).  psrv/r1_all.req = whole coupled pass, DEBUG, patch psrv_diag.py (A25DIAG lines: why0, twist, floods with
  each wall kind lifted, copper walls by net, per-net lifts).  Log: psrv/r1_all.log.  Stop: touch psrv/stop.
- 0-step pairs on batch s4-6 (e12/camp) and t5 s4-6: Q2, G0_INJP, OSCinP (all), LOOP1 (batch only).  Both polarities
  0 steps in every line.  E15 s4: CLK_SM NOT coupled (fan-out) and Q2 still 0 steps.

## PAUSE 2026-12-19 23:22 (owner: resume Tue 2026-12-22 14:00).  No job of mine runs; every agent-25 ledger line ENDED.
Accepted (DECISIONS ~23:xx): Task 1 stack 98ffa705, Task 2 diagnosis.  Now: I own E21's full series.
- (a) pairs log DRAFTED: e21/patches/e21a_pairs_apart_log.patch 618f0231 (pairs.py dbdbb622 -> 9ba22e48; scratch git
  e21/pa).  _apart(): 0-step searches say "no start state at end A: ..." or "ends apart on the pair grid: end A's region
  n cells, end B's m; the walls of end X's, cells: NET n, ..., the In2 rule / the search box / keep-outs / pours n"
  (walls once a route_coupled_once call); ", met the search box" kept (the margin loop reads it); errors caught.
  Plan identity PASS: e21/ta (= stack + (a), ta_series.patch cd72f695) vs e13i 14149 = 14149, 0/0.
  STILL TO DO: the router-stage check: bash e21/run_ta2.sh (routed build of e21/ta parks at the coupled pass;
  psrv/n_new.req and o_old.req are queued: same pass with new / old pairs.py, item dumps + grid md5s to e21/out/
  dump_{new,old}.txt; compare, then touch e21/psrv/stop).  ~40 min, 2 cores.
- e21/tree: 0207c6e (own root, 0 symlinks) + the five applied (git diff = stack_series.patch 98ffa705), uncommitted.
- Other drafts: e21/patches/e14_siteD_gen2_on_stack.patch 970b754d (gen2 over P26); e21/patches/
  e21_oscin_coupled_skip.patch e587ba56 (routes.COUPLED_SKIP, coupled pass only; after site D, not identity).
- Dry run (e21/m24, gen only) of agent 24's e16/patches/v11b (not yet handed over; p1j/p2j were running): series
  733b1272 3-way on the stack: routes conflict _lane_path/_via_why.. vs fast_gap_order (keep both, E16's first);
  lane_q2v2 64df6ba2: lanes.json end (keep E19's keys) -> e21/out/m24_v11b_on_stack.patch 4efdaa9b.  Then (a), site D
  in4/corner, OSCin skip clean; gen2 needs a re-cut after v11b (u1405_vpos after the P26 block, before ns = nv = 0);
  c1437 clean after it.  Ask agent 24: E21 table e21_timing_corridors_v11b.patch 08b8feac vs the series' own
  timing_corridors.json (t5) - both new files; which one goes in E21.
- NEXT: (1) run_ta2.sh, compare dumps; (2) when agent 24 hands over its final gated patches: in e21/tree add them (3-way as
  above), the tracer vt/extract_rf_via_join.patch 20153e87, (a); identity build on e13i of all that; then site D (place
  1901650e, in4 b0f8bc77, corner 0c3cb901, gen2 re-cut, c1437 83ce0742) and the OSCin skip last; (3) series md5 + gen md5s.
