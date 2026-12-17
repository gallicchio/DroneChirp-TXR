# p2notes.py: the per-file notes p2list.py prints (what, flag, source, Phase 2 action).  PLAN = changes the plan's copper.
NOTES = {
"gen/board.py": """west bulge: the planes reach the lobe.  DRONECHIRP_BULGE_W (default 0: inert).  pod agent 24, 12-12.
  action: commit wt.""",
"gen/board_info.py": """wt = HEAD (DRONECHIRP_NETLIST, committed).  rel is the older file.  action: none.""",
"gen/decap_plan.py": """wt = HEAD 9af196102034 (DRONECHIRP_C381_NONE + the kb != "none" guard, 0160b75).  rel = HEAD + C280's ground
  stub (-0.72, 1.71) "none" (agent 23 g10.2; the coordinator: on both lines).  PLAN.  action: take C280's row from rel.""",
"gen/edge_plan.py": """west bulge (grid x0, O.bp).  Inert at BULGE_W 0.  rel = HEAD.  action: commit wt.""",
"gen/footprints.py": """wt = HEAD (TSLP-2-20).  Schematic side.  rel older.  action: none.""",
"gen/lanes.py": """DRONECHIRP_LANE_PIN, _IN4_STRIP, _IN2_KEEPOUT_SQP (+ via-A guard), rev 10, CLK_Q2 drift; installed by the
  coordinator, held for Phase 2 (DECISIONS 3892: c58524b9c7da -> 5d35db521ba9).  rel = wt less in2_keepout_via (the
  guard): the fr5l plan carries via A, so the keep-out is laid either way.  action: commit wt.""",
"gen/outline.py": """west bulge (BULGE_*, X_MIN, bx/bp).  DRONECHIRP_BULGE_W default 0: inert.  rel = HEAD.  action: commit wt.""",
"gen/pairs.py": """west bulge (grid i0).  Inert at x0 0.  rel = HEAD.  action: commit wt.""",
"gen/parts.py": """rc3_11's parts (R154 47.5, the splitter's L/C values).  BOM/schematic side; layout reads frozen_hw_rc3_11.
  action: commit wt.""",
"gen/pintables.py": """wt = HEAD.  Schematic side; rel older.  action: none.""",
"gen/rc3_lanes.json": """DATA.  wt = HEAD + "pin" + a "q501_9f" override block (LOOP1/REFCLK/RX1, not TX1).  rel acdb2645b069 = fr5l's
  lanes (9f lanes as "lanes", TX1 v2 with its In2 leg, + "in4_polys" + "in2_keepouts", no "q501_9f").  PLAN.
  action: take rel's file (the release's lanes of record; the frozen zt line keeps its own run copies).""",
"gen/rc3_place.py": """wt 35c0907e39e0: R506 NEAR row (10f10, a122209), C436/C442/C541 face F and the NR/SS rows C413/C416/C419
  at 3.0 mm (agent 23f audit + the coordinator).  The placer's rows (gen/placement.py); a build reads the placement
  file (10f12), so expected inert: the reproduction test shows it.  rel lacks them.  action: commit wt.""",
"gen/rc3_slow.json": """DATA: the plan.  wt = HEAD b048e0bd014b (old).  rel 6849b510a633 = fr5l v7 (agent 23's fr5l_plan).  PLAN.
  action: take rel's file.""",
"gen/rc3_split.py": """untracked; wt = rel.  Revision 10's splitters and antenna bias (pod agent 24, 12-11).  action: add.""",
"gen/rc3_split_bias.json": """untracked; wt = rel.  action: add.""",
"gen/rc3_split_close.json": """untracked.  wt: the {9e, 9f} closure tables; rel: {}.  Read only when DRONECHIRP_R10_LINE names a line
  (fr5l: none): inert.  action: add wt's.""",
"gen/rc3_supply.py": """wt 0848c80d66fc: DRONECHIRP_Q501D_TRIM, _HEAT33_VIA (heat33_via.patch 2635ce5af1a7, DECISIONS 3431), the bulge's
  pour (BULGE_W), Q501 at 9f detected, PPS_3V3's east link, the 0-refused fix.  rel = wt + C280's GND_ISLAND_TRACKS
  row (agent 23 g10.2 rider, with decap_plan's) and Q501's box written as 9f's (wt: 9e's box; 9f is detected).
  PLAN.  action: take C280's row from rel; the Q501 box per the reproduction test.""",
"gen/rc3_supply.py.orig": """untracked backup, not *.py (launch.sh skips it).  action: delete.""",
"gen/routing.py.orig": """untracked backup.  action: delete.""",
"gen/revb_plan.py": """wt b8a147b19faf: revision 10's front end (r10) and placement 9f's R803 / C827 escapes made conditional on
  Q501's site (q501_9f).  rel: 9f's fixed.  Same at 9f.  action: commit wt.""",
"gen/rework.py": """wt = rel: DRONECHIRP_REWORK_KEEP_RAILS, revision 10's and the bulge's rework (pod agent 24, 12-11/12).
  action: commit wt.""",
"gen/rf_launch.py": """rel: a comment only.  action: none.""",
"gen/router.py": """west bulge (Grid x0/i0, simplify x0).  Inert at x0 0.  rel = HEAD.  action: commit wt.""",
"gen/routes.py": """wt 83bd816d440d: DRONECHIRP_FEED_SNAP (c13b8cf), FANOUT_SKIP, RV_KEEP_PLANNED, BANDUMP, revision 10's closure
  rows, the bulge's bounds.  rel 42eca70653da = wt less FEED_SNAP and the bulge, + IN2_POURS["+2V5_CML"] with TX1's
  stem moved east (a23 TX1 helper, ruling 2026-12-10 22:05; wt keeps x 63-66).  PLAN.
  action: take the IN2_POURS stem from rel.  FEED_SNAP stays unset for fr5l (on, its plan loses the one PH via).""",
"gen/routing.py": """wt 6bd50eb50b50: DRONECHIRP_HALO*, _RAIL_TRIM, _VIA_NOSTACK (v2), _TRACK_NOSTACK v4 (nanometre key,
  track_nostack_v3_to_v4.patch 37dd14abd90d), the bulge's _GX0.  rel dff6c3a582fb: TRACK_NOSTACK v3 (millimetre key),
  no bulge.  v4 differs from v3 only on a half-micron double.  action: commit wt; the reproduction test shows
  whether fr5l's plan meets such a double.""",
"gen/sch_gnss.py": """rc3_11's schematic (splitter values).  Schematic side.  action: commit wt.""",
"gen/sch_signal.py": """rc3_11's schematic (R154 at U105.5).  Schematic side.  action: commit wt.""",
"gen/schematic.py": """wt = HEAD.  rel older.  action: none.""",
"gen/silk.py": """wt = HEAD 04bc4a1232c6 (DRONECHIRP_SILK_FIX, bb9007f).  rel 741445eae65b = its base; flag off = base on s511's
  copy (24849/24849).  action: none.""",
"gen/symbols.py": """wt = HEAD.  rel older.  action: none.""",
"gen/tune.py": """wt = HEAD: TROM_HMAX default 10.0.  rel default 6.3.  Every fr5l run sets DRONECHIRP_TROM_HMAX=6.3: inert.
  action: none (or make 6.3 the default, as both lines use it).""",
"tools/label_check.py": """revision 10's labels on a board with J703 (pod agent 24).  Gate reading (labels).  action: commit wt.""",
"tools/launch_check.py": """GNSS_KEEPOUT: J703/J803 and the splitter's nets (revision 10, pod agent 24).  Gate reading (gk).
  action: commit wt; then rvpatch/rv_refplanes.patch (DRONECHIRP_RV_REFPLANES=1), proposed today.""",
"tools/podfix/heater_tj_plate.py": """TL.XM (the bulge's X_MIN; 0 unbulged): inert.  action: commit wt.""",
"tools/podfix/thermal_gate.sh": """T2's boxes as a NOTE (t2_boxes.txt; the bulge ruling).  A note, not a gate.  action: commit wt.""",
"tools/rc3/fast_neighbours.py": """--also-fast / --except (S_REF_MON as fast from fr5; pod agent 24 12-16).  Without them: as before.
  action: commit wt.""",
"tools/rc3/apply_r10.sh": """untracked: revision 10's apply helper (pod agent 24, 12-11).  Not in fr5l's build or finish.  action: add or archive.""",
"tools/rc3/bulge_r10.py": """untracked: west-bulge JSON helper (12-12).  Not used by fr5l.  action: add or archive.""",
"tools/rc3/close_r10.py": """untracked: revision 10's closure step (12-12).  Not used by fr5l.  action: add or archive.""",
"tools/rc3/patch_negx.py": """untracked: bulge grid patcher (12-12), superseded by the bulge hunks now in gen/.  action: archive.""",
"tools/rc3/place_r10.py": """untracked: revision 10's placement step (12-11).  Not used by fr5l.  action: add or archive.""",
"tools/rc3/placement_rc3_10e.json": """untracked intermediate placement (the release's 10f12 is committed).  action: archive.""",
"tools/rc3/placement_rc3_10f.json": """untracked intermediate placement.  action: archive.""",
"tools/rc3/placement_rc3_10f6.json": """untracked intermediate placement.  action: archive.""",
"tools/rc3/placement_rc3_10g.json": """untracked intermediate placement.  action: archive.""",
"tools/rc3/placement_rc3_10g6.json": """untracked intermediate placement.  action: archive.""",
}
for _f in ("check.py", "dump.py", "fplib.json", "geo.py", "pp.py", "route.py", "skel_json.py", "spec.py"):
    NOTES["tools/r10_bias/" + _f] = """untracked: revision 10's antenna-bias block helper.  Not used by fr5l.  action: add or archive."""
