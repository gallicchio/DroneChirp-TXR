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
