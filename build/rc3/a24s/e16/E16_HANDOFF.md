# E16 HANDOFF (pod agent 24, 2026-12-19 23:50; for agent 25's ECP5 install series and E21)

**PAUSED** by the owner until Tue 2026-12-22 14:00 PST. No job of mine is running; every ledger line of mine is closed.
Results at the pause: out/pause_results.txt (and out/pc21a_result.txt).

## 0. Resume here

1. **Test 2** (not run). Cfg cfg/t2v11b_noboxes.json 7b801db7: boxes [], p1j's dump runs/p1j/plan_dump.json
   (f0a2c5a2557f7caa50f2e33603ffd93a), code_md5 4548f94a604b0bd5276190bfc33f40ce.
   - Run: `cores_ok.sh 1`, then
     `setsid nohup bash run_plan.sh p2j loc11/DroneChirp-ECP5 22 DRONECHIRP_LOCAL_PLAN=$PWD/cfg/t2v11b_noboxes.json`
     from e16/, with a ledger line.
   - Pass = "cmp_items p2j vs ff206d00 rc=0" with A = B = 14149, 0 / 0.
   - **The base is missing.** run_plan.sh compares against ../e13i/runs/plan/DroneChirp-ECP5.kicad_pcb, and e13i/runs/ was gone at 23:43 (not my jobs).
     - Ask the coordinator where it went.
     - Or compare against runs/p1j/DroneChirp-ECP5.kicad_pcb, which is item-identical to it by test 1.
2. Then hand the patches (section 2) to agent 25.
   - For E21, use the series + e21_timing_corridors_v11b.patch, with the Q2 lane patch if the lane goes in.
   - judge21 db84c45f is the set rule.
3. Then the final report to the coordinator.


E16 contains the ECP5 plan's re-lay. Under DRONECHIRP_LOCAL_PLAN=cfg it re-lays only the cfg's boxes and holds the base
plan's copper outside them. The coordinator's ruling (DECISIONS ~22:xx, item 1): the code installs, gated, as the tool for
small changes after the next full plan. Tests 1-4 are its proof (identity, the dogleg, site D alone). Test 5's combination
went to E21, the full re-plan campaign. Everything here is read-only for others. Nothing is committed.

## 1. The code (trees under e16/, each its own git root; the index is ECP5 0207c6e, via mktree.sh)

| file | md5 | trees |
|---|---|---|
| gen/localplan.py (new) | c366964e | loc11 = sd11 |
| gen/railplan.py | 79609f0e | loc11 = sd11 |
| gen/routes.py | 128caa18 (loc11), ceb12afe (sd11 = loc11 + site D's u1405_vpos / R122 lines) | |
| gen/routing.py | cfeb6eab | loc11 = sd11 |
| gen/router.py | 30313aa8 | loc11 = sd11 |
| gen/pairs.py | abd16262 | loc11 = sd11 |
| gen/timing_corridors.json (new; test 5's table: 8 GEN corridors, Q2 lane 1 retired) | 8b0215a2 | loc11 = sd11 |
| gen/lanes.json | c11db8b7 (loc11 = 0207c6e's), 79cff4e1 (sd11: + the Q2 path lane v2) | |

- loc11 is the identity tree (tests 1 and 2).
- sd11 is test 5's tree (site D + E17 + the Q2 path lane).

## 2. The gated patches (e16/patches/v11b/; every one cut against ECP5 0207c6e with `git diff` in the tree)

| patch | md5 | base | contents |
|---|---|---|---|
| e16_localplan_v11b.patch | 9ebf1bf3 | 0207c6e (new file) | gen/localplan.py. It includes the release coverage (release_cover / release_drop), bridge pieces, dump format 4, the v11b reserves (RESERVE_MM 1.0) and replay lifts. |
| e16_hooks_v11b.patch | 16ab163d | 0207c6e | gen/routing.py (route_net / route_power / local_first defer), gen/router.py (Grid.region), gen/pairs.py (cut pairs join inside the boxes) |
| e16_railplan_v11b.patch | 9edeff9c | 0207c6e | gen/railplan.py. It carries E17's corridor code (agent 23f's draft, as revised), the crossings, reserve_add / crossing_lift, and the corridor hold log lines (one line per corridor per pass). |
| e16_routes_v11b.patch | 845612ca | 0207c6e | gen/routes.py from loc11. It covers the E17 holds (lanes / power / plan) and the crossing lift in route_power. It also carries the lane kind ("path" lanes: _lane_path, laid exactly or not at all), the revb skip for a path lane's pair, the same-net via reuse, and rev B's inherited via spots (edit_revbvia.py, edit_padkeep.py). |
| e17_timing_corridors_t5_v11b.patch | 489f20ef | 0207c6e (new file) | gen/timing_corridors.json 8b0215a2: test 5's table, with GEN corridors cut to test 5's boxes |
| e16_lane_q2v2.patch | 64df6ba2 | 0207c6e | gen/lanes.json + the Q2 path lane v2 (data; q2lane_v2.json 8b671601). Anchors are U103.9/.10, R114.1, R113.2, C303.1, C304.1; site D moves none of them. |
| e16_series_v11b.patch | 733b1272 | 0207c6e | the first five patches above, in order (the lane data apart) |
| e21_timing_corridors_v11b.patch | 08b8feac | 0207c6e (new file) | gen/timing_corridors.json 64932173: E21's table, 8b0215a2 plus "GEN INJ0 box 0" (G0_INJ's corridor, section 5). For E21 it replaces e17_timing_corridors_t5_v11b.patch: apply one or the other, not both. |

Verified (scratchpad v11b_check): `git apply` of the series and then the lane patch on a fresh `git archive 0207c6e gen`
reproduces loc11's seven files byte for byte, and sd11's lanes.json (79cff4e1).

Merge notes for agent 25's series (its e20/out/ovl map was against my older e16_local_v11.patch 046bd5a1; these supersede
it and e17_table_v11_t5.patch 64d65f30):
- Do not apply the E17 patches (aa737ef0, 09c9fffe) separately. Their code is inside the railplan and routes patches here.
- routes.py: _lane_path and E19's fast_gap_order sit at the same insertion point. Keep both.
- revb_copper: P26's block, then site D's `u1405_vpos` line. My revb skip loop (the `lane_own` / `skipped` lines and the
  `_revb_lane_vias` record) wraps the loop over `cu`, so it stays around both.
- routing.route_net: E16's defer and E19's fg_cls are adjacent. A 3-way merge is clean.
- Site D's gen2 patch carries the sd11-only routes lines (u1405_vpos, R122). They are not in e16_routes_v11b.patch.
- Every patched file is "forked" (tools/parity_manifest.json: gen/*), so the TXR repo needs no parity push.

The flags: all default off, and with all off a build is the batch's plan exactly (tests 1 and 2):
- DRONECHIRP_LOCAL_PLAN=cfg: E16 containment.
- DRONECHIRP_PLAN_DUMP=path: writes the dump (format 4).
- DRONECHIRP_TIMING_CORRIDORS=1 (with RAILS_PLANNED=1): E17 corridors.
- DRONECHIRP_LOCAL_DETOUR=mm.
- The lane kind and the revb skip are data-driven: inert unless gen/lanes.json has a "path" lane.

## 3. The cfgs (e16/cfg/)

- t5_v11bdev.json 0af5d602: the ruled minimal-release dev cfg (13 boxes).
  - Releases SMP_FBPG (release_drop), SQ2_P, Net-(U103-Q2) and Net-(U103-Q2_N), each with a release_why.
  - Dump p1g 094f0fa9, code_md5 f7186af0.
- t5_v11bdevB.json bf42b7f4: diagnosis only (ISNS_SMP released too).
- t5_v11q.json 64e073b7: moot.
- t2v4_noboxes.json e641c276: the old test 2 form. Test 2 on the final code uses a new cfg, boxes [] on p1j's dump and
  code md5 (section 6).

## 4. The checks (e16/)

| tool | md5 | what |
|---|---|---|
| holes.sh / holes.py | 8c51aa97 / bbf7f54a | The KiCad-level hole count of a run against the base (newly / worse / fewer broken nets, router-level NOT JOINED, dangling "in base", reserve lines, watch nets, outside and outcmp violations). It refuses a run without "end NAME rc=0". |
| lanepre.py | f36c2338 | `LAID.tsv LANE.json [--upto PASS]`: a path lane against the pre-lane code copper of a dev run |
| lanechk.py | ece58c5a | a path lane against a board's copper; every item marked "in a box" or not |
| relreason.py | 090f5c85 | each released net's reason (what its base copper meets) |
| outcmp.py --release | 78f945e5 | the locality test (out-of-box items), released nets' intended removals listed apart |
| gencorr.py | b6ae4d71 | GEN corridors from E11 s4's (else batch s4's) timing paths, clipped to a cfg's boxes. Lane nets get none. |
| lanegeom.py / mk_q2v2.py | c942c00a / 12d3abf4 | the lane geometry. mk_q2v2 drew v2 (STAIR_X0 47.9, EXTRA_MM 0.186: skew -0.0 ps). |
| lanetest.py / q2diag.py | 7f299d39 / e6a84c03 | a lane laid offline on a routed board (pair_skew / pairgap); Q2's legs against a corridor |
| gatecmp.py | 88a1cd01 | the placement gate's counted items against a base |
| seeds/judge21.py, collect21.sh, gateclass.py, epaudit_e20.py | **db84c45f (the set rule)**, 23c51866, 601765b4, 740e19cb | E21's pass rule, set by the coordinator (DECISIONS ~23:xx, pairgap by E19's router-gap coverage). Usage: `judge21.py N4 N5 N6 [--show]`, after `collect21.sh SEED SEED_DIR NAME` per seed; exit 0 PASS, 1 FAIL, 2 INCOMPLETE. Dry run on t5: out/judge21_dry_t5.txt. |
| gencorr.py / corrpair.py | b6ae4d71 / 8a39d000 | corrpair widens a GEN corridor's track lines of the named nets to the coupled pair's reach (fastgap.PAIR_REACH: F/B 0.29, inner 0.21) |
| pg/corrbox.py | 3a998a13 | each corridor's refusals on a plan board (offline; KiCad python) |
| seeds/judge5.py, collect5.sh, measure_seed.sh | 61cdfca4, add9edba, dd14bdff | test 5's rule and pipeline |
| edit_revbvia.py, edit_padkeep.py, edit_corrlog.py | ce57e3e2, 0d77bf4c, d98b06e0 | the last three v11b edits as scripts (the record) |

## 5. Open items

1. E21's corridor table: built, gen11/timing_corridors_e21.json 64932173 (patch e21_timing_corridors_v11b.patch 08b8feac).
   - Contents: 8b0215a2 (LOOP1, SQ_N, CLK_SM; the 8 GEN corridors; the HEAT3_S4 crossing) plus "GEN INJ0 box 0". Passes: power and plan.
   - G0_INJ's corridor:
     - gencorr.py on E11 s4 / batch s4 / ff206d00, with the one-box cfg cfg/e21_g0inj_box.json 0dda92d8 (board (21.5,52.5)-(29.5,57.0)), gives out/gencorr_e21a.txt: "58 lines, 8 anchors, 0 plan pieces left out".
     - Cut at E11's track width (hw 0.075), it misses CML-W's via at (25.10, 53.70). E11's In2 G0_INJN and In5 G0_INJP run along y 54.20, 0.50 mm from the via, and the via reach is 0.46 mm. corrbox (out/corrbox_e21a_base.txt) shows it refusing only +3V3 B.Cu x3.
     - corrpair.py widens its 37 G0_INJP/N track lines to the pair's reach. That reserves the channel the coupled pass needs: J702.2's ground pad edge (y 54.45) to the via edge (y 53.925) is 0.525 mm, against the 0.74 mm a pair needs.
     - corrbox on ff206d00 (out/corrbox_e21b_base.txt): it refuses the +2V5_CML via (25.10,53.70) 0.065, +3V3 B.Cu track x3, the +3V3 via (22.00,54.80), one GND F.Cu track, and GND vias x4 (at (23.40,54.20), (23.40,56.10), (24.38,56.77)). Pads near a line: C1451.1 0.240, J702.2 −0.210.
     - So the corridor covers CML-W's via spot.
     - The jumper's other ways: CML-W direct searches box [20.5,44,62,85] on B.Cu/F.Cu toward any In4 cell of CML-W (x 8.2-25.2, y 50.6-68.4). On the base, (24.9, 52.3)-(24.9, 52.9) is free of pads, vias and B.Cu (near.py) and lies 1.2-1.3 mm off the corridor's lines, outside the 0.595 mm via reach.
   - All 67 anchors stand on ff206d00 within 0.05 mm, and none is on a part site D moves.
   - The other refusals on ff206d00: LOOP1 refuses +3V3 B.Cu x11, SQ_N the +3V3_RF via (44.10,87.70), GEN INJ1 box 0 one DCLK_DECL B.Cu track (44.90,56.50)-(49.50,56.50).
   - Not yet built in any plan. judge21 checks +2V5_CML's jumpers on every seed.
   - The IN4 JUMPER stage honours held corridors (railplan.py:752 -> 508 over the class grids; vias included).
2. judge21 is set: db84c45f.
   - Pairgap, read from E19's JSONs: no covered run above −35 dB (a '>' reading fails); uncovered (field) runs and the F/B pass no worse than the batch's same seed by groups and layer; counted mm below the batch.
   - "Covered" = both groups in fastgap.GROUPS (pairgap's G is the same 21 groups) and not both of them an exempt field's groups inside the field.
   - Missing inputs, a seed's E6 legs included, give INCOMPLETE.
3. INJ1 UNJOINED C802.2 C828.1 on all three t5 seeds; the batch is joined. The cause is not traced.
4. E14 targets (U1405.5/.7, C1437.1, U1405.14): not joined on any t5 seed. There is no full-plan site D evidence yet.
5. Containment test 5 stays unjudged (stop rule: p5g +2V5_SMP, p5h SMP_FBPG). E16 installs gated, with tests 1-4 as its proof.
6. The corridor hold lines' label for a v11b reserve prints "TIMING RESERVE RESERVE <net>" (cosmetic; judge21 skips
   RESERVE entries).

## 6. Where each run is (ledger build/rc3/a24s_pgids.txt; all closed)

- **TEST 1, p1j** (PGID 708855, loc11, final code, PLAN_DUMP): PASS.
  - "end p1j rc=0 484d103f27bf"
  - "cmp_items p1j vs ff206d00 rc=0: items: A 14149, B 14149 only in A: 0 items; only in B: 0 items"
  - Dump runs/p1j/plan_dump.json (format 4).
- **TEST 2, p2j**: not run (paused). See section 0.
- **E21 plan pre-check, pc21a** (PGID 715005; tree e16/pc21 = loc11 + E21 table 64932173; DRONECHIRP_TIMING_CORRIDORS=1 only): rc=0, board d79ab58eeacb. Checked by pcres.sh 4a8f1e67, with relay.py e4475869 and netdiff.py 5dc2f2fc; output out/pc21a_result.txt.
  - "IN4 JUMPER CML-W direct (+2V5_CML): CML-E -> CML-W, 0.8 mm wide, B.Cu 37.4 mm In4.Cu 0.3 mm, 2 vias + 1 companions" (the base has B.Cu 36.1 mm).
    - LAID. Its via moved from (25.10, 53.70) to (23.80, 53.70).
    - +2V5_CML is whole at the KiCad level.
  - Holds: all 13 entries are held for both the power and the plan pass (26 lines).
  - Newly in pieces: +3V3_PLL (1 link). R418.1's tap is walled in; its STAMP names DCLK_DECL (routed) and a +3V3_RF planned via.
    - DCLK_DECL is the net whose base B.Cu track GEN INJ1 box 0 refuses, so this is likely the knock-on.
    - +3V3_RF improves, 2 -> 1. Links 755 = 755.
  - All 16 refused items were moved off their spots.
    - LOOP1's +3V3 and G0_INJ's +3V3, GND and CML items were re-laid within 3 mm.
    - +3V3_RF and DCLK_DECL were re-laid further off, and both nets are whole.
  - corrbox of the table on the run: every corridor "refuses nothing".
- **p5m** (PGID 706068; Q2 lane v2 laid, log line 218): rc=0, 9d365a6cf5e7.
  - KiCad hole count (out/holes_p5m.txt, information only): "1 broken nets: +2V5_SMP" (2->3).
  - Q2/Q2_N are whole (1->0). 0 new dangling, 0 outside.
- p5k (killed 22:30, refused at (42.83, 64.84): the net-blind pad keep) and p5l (killed 22:39, my helper's margin): superseded.
- The t5 seeds: sde17/DroneChirp-ECP5/build/campaign/e16t5/s4-s6 (read only).
  - Measured into m/t5s4-6.
  - The collect21 dry run is in out/.
