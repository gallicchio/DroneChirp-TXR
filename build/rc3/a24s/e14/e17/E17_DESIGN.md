# E17 design: timing corridors (pod agent 23f, 2026-12-19 ~14:35)

## 0b. v3 (14:57, after the coordinator's ~15:2x request): Q2 lane 1's pair corridor, fitted to RX2's lane as it lies

**Result: a pair corridor exists that fits RX2's In2 lane on both e13p and e14e. No lane moves.**
- Its geometry is in out/q2_A82.json (made by qgeom.py; checked by pairchk.py on qcol_* dumps of x 43-56, y 72-101).
- **e17_corridors_draft.patch 398907d3** (timing_corridors.json fe964f24) replaces 0a085a73 / 70a69a91.
- **e17_local_detour_draft.patch 09c9fffe** is unchanged.
- Both apply to the batch tree, and together after e14_siteD_gen2. The result compiles and the table loads.

**Why E11's own path fails on site D.** On e14e, RX2's In2 lane runs at x 47.86 / 48.14 from y 66 to 95. That leaves only 0.115 mm edge to edge to E11's Q2_N column (x 47.60) for some 20 mm. RX2's vias at (49.10, 95.20) / (49.10, 96.00) then sit on E11's U-turn (P y 95.0-95.2, N y 96.7).

**Squeeze on the west column.**
- RX2_P's edge on e14e and the held-stage vias at x 46.70 leave 0.875 mm. The pair at E11's spacing needs 0.89 mm.
- So the column moves 0.05 mm west, leaving 0.165 mm to RX2_P.
- The three x 46.70 vias are pushed: +3V3 (46.70, 89.60) and GND (46.70, 96.30) on e13p; GND (46.70, 91.90) on e14e. All three are held-stage, search-placed vias, not fixed spots.

**The pair (width 0.17, centre spacing 0.4, as E11):**
- **West column:** P x 47.15, N x 47.55, from (47.15 / 47.55, 74.7), where E11's diagonal joins.
- **U-turn:**
  - legs at y 96.70 (N, inner) and 97.10 (P), with 45° chamfers;
  - south of RX2's vias in both plans: e13p (49.80 / 50.60, 94.70), e14e (49.10, 95.20 / 96.00);
  - also clear of e14e's GND (48.45, 96.00), (50.70, 96.20) and e13p's GND (49.00, 96.20).
- **East column:** P x 52.00, N x 51.60.
- **Crossover:** N crosses over P on B.Cu at y 82.6 → 81.6, vias at (51.50, 82.60) and (52.50, 81.60). It then follows E11's east column (P 52.00, N 52.40) to (52.0, 79.4), where E11 turns north-east.
- **Why the crossover moved:** E11 crossed on F at the U's start. On site D that spot is RX2's. On the east column further south, FL3401 / FL3402 / FL3403's F pads and through pads leave no via spot east of P. The scan (qscan.sh, YX 80.6-96.0, bridge on F or B) put the cleanest spot at YX 82.6.

**Lengths (in the corridor's span) against E11 s4:**

| | In2 delay | ps/mm |
|---|---|---|
| inner layers | 6.997 ps/mm (eps_eff 4.40) | |
| outer layers | 5.920 ps/mm | |

| leg | E11 span | new span | change |
|---|---|---|---|
| P | In2 42.29 mm = 295.9 ps | In2 44.11 = 308.6 ps | +1.82 mm, +12.7 ps |
| N | In2 42.72 + F 2.77 = 315.3 ps | In2 41.87 + B 1.41 = 301.3 ps | -14.0 ps |
| pair mean | 305.6 ps | 305.0 ps | **-0.6 ps** |

- **Whole leg:** P In2 84.24 → 86.06 mm (pair_skew's 84.06 → about 85.9).
- **Against lane 1's partner Q0:** Q0's clock is 341.5 ps; Q2 goes from 628.2 to about 627.5 ps.
- **Lane match:** lane 1's data-minus-clock goes 133.6 → about 134.2 against lane 0's 117.5. The mismatch moves from 16.1 to about 16.7 ps, so +0.6 ps, inside the 5 ps bound. (E11 s4 itself stood at 16.1 before trombones.)
- **Intra-pair skew to tune:** in the span, P now leads N by 7.3 ps, where E11 had N 19.4 ps longer (E11 tuned it with about 3.9 mm of P wiggles at y 83.5-85.4). So the pair skew moves by about 26.7 ps for the tuner, the same job it did for E11.
- **Vias:** 2 (N's crossover), the same count as E11's span.

**Box:** (45.20, 73.20)-(54.00, 102.30). That is the pair's bounds + 1.5 mm, joined with HEAT3_S4's run.

**corrcheck (out/corrcheck3_*.txt)** refuses only held-stage copper, and no lane on either plan:
- **e13p / p15c:** HEAT3_S4's jog and vias; +3V3 vias (46.70, 89.60), (51.50, 90.40); GND vias (46.70, 96.30), (51.25, 94.70).
- **e14e:** GND via (46.70, 91.90); HEAT1_I's In5 run under the crossover's east via (52.20, 77.6-90.6); HEAT4_S3's In2 run crossing the east column ((53.20, 81.70)-(49.60, 85.30)).
- Pads within CLEAR + 0.10: L3403.1 / .2 at 0.21-0.22 mm, so no exit is lost.
- LOOP1, SQ_N and CLK_SM are unchanged.

**Fragility.** The west column keeps 0.165 mm from RX2_P's e14e copper over about 22 mm. If a later lanes stage puts RX2 0.01 mm further west, the corridor still holds the plan's copper off, but the router cannot fit the pair there.

**Fallback, if the build shows that (a deliberate lane move, not taken).** Narrow RX2's In2 corridor in lanes.json:
- From `"1": [[28.0, -6.5, 56.0, 126.0]]`
- To `"1": [[28.0, -6.5, 56.0, 66.5], [28.0, 66.5, 46.5, 126.0], [48.05, 66.5, 56.0, 94.5], [52.8, 94.5, 56.0, 126.0], [28.0, 97.4, 56.0, 126.0]]`
- This keeps RX2's centreline at x ≥ 48.05 beside Q2's column, and out of the U-turn zone (x 46.5-52.8, y 94.5-97.4). E11's own Q2 path then stands unchanged (0 ps).
- Unverified: whether RX2 routes inside it on site D.

## 0. v2 (14:45, after the coordinator's ruling ~15:0x): three changes; supersedes 3795703c / 2120c732

1. **Both flags now default off (flag-off identity).**
   - DRONECHIRP_TIMING_CORRIDORS defaults to "0". With it off, corridors() returns [], every hold is empty, and corridor_copper adds nothing. Smoke test: 0 grid cells changed, nothing logged.
   - DRONECHIRP_LOCAL_DETOUR defaults to 0. With it off, `_local_try` is the batch's `route_net(BB_W) or route_net(SIG_W)` exactly.
   - New patches:
     - **e17_corridors_draft.patch 0a085a73**, with timing_corridors.json 70a69a91
     - **e17_local_detour_draft.patch 09c9fffe**
   - Each applies to the batch tree. Both apply after e14_siteD_gen2, and the result compiles.

2. **SQ_N's corridor fits REF_MON's lane where it lies now.**
   - It is no longer E11's path; E11's F leg ran through REF_MON_P's lane via at (44.90, 85.80).
   - e17/sqpath.py (a 0.05 mm grid A*, on sqdump.py's copper from e13p and e14e together) found:
     - With nothing pushed: a 16.2 mm way with 1 via.
     - With only +3V3_RF's hop step pushed (the In4-B-In4 jog at y 88.4, power stage): **9.63 mm with 1 via**. This is the one chosen. E11's branch was about 12.9 mm with 2 vias.
   - The route:
     - F from U101.10's toe (41.35, 84.75), SE to (42.70, 86.25), S to 86.60, SE to (43.60, 87.50), S to 88.25, SE to (44.95, 89.60)
     - via at (45.15, 89.75)
     - B west at y 89.75 into R181.2 (41.97, 89.19)
   - Box (39.85, 83.25)-(46.65, 91.25); anchors U101.10, R181.2, C106.1.
   - SQ_P's and OSCinM's E11 lines are dropped, since they blocked nothing.
   - corrcheck:
     - e13p: it refuses only +3V3_RF's via (44.10, 87.70), the hop step.
     - e14e: it refuses nothing.
     - REF_MON's lane and vias, SQ2_P's fan-out and join, and e14e's GND via (44.20, 84.00) all stay where they are.
   - **No corridor is held for the lanes stage now.** Every corridor is held for power and plan only. The routes.py lanes hook stays, unused.

3. **Q2's box is now (45.2, 89.4)-(51.2, 102.3).**
   - Each corridor's via spots were added as zero-length lines on all five router layers (half width = the via's radius). This stops a held stage's In4/In5 copper from taking a layer-change spot.
   - It found one more LOOP1 blocker: a +3V3_RF In2 track over one of E11's LOOP1 via spots, (58.2, 61.4) or (58.8, 60.8), refused at -0.05 mm on e13p and p15c.

4. **LOCAL_DETOUR logs every net it touches.**
   - At the try (including a swap partner): "LOCAL DETOUR REFUSED <net>: <length> mm on F.Cu at <w> for a <span> mm span (at most <cap>)".
   - From local_first: "LOCAL DETOUR <net> (<chip>): then joined by the swap / by route_power in a 10 mm box / left in pieces for the router, <length> mm of its copper now".
   - For a swap partner put back: "... put back as it was, <length> mm".
   - Optional report mode: DRONECHIRP_LOCAL_DETOUR_REPORT=1 with the cap off logs "LOCAL DETOUR WOULD REFUSE ..." at 4.0 and changes nothing. That gives the reach from a flag-off build.

**Still open (my flag, not in the ruling): Q2 lane 1 against RX2 on site D.**
- On e14e, RX2's In2 lane (x 47.86 / 48.14, y 66-95, then vias at (49.10, 95.20) / (49.10, 96.00)) crosses E11's Q2 U-turn: In2 (47.20, 93.50)-(48.70, 95.00) and y 95.0-95.2 out to x 51.6.
- With no lanes stage, the corridor will not move RX2. So in a site D build, Q2's E11 U-turn stays blocked.
- A Q2 pair corridor that fits RX2 in both places (x 50.06 on e13p, x 47.9-48.1 on e14e) probably exists: a U-turn on In2 south of RX2's vias (y about 96.8 or more), where RX2 runs on B.
- That needs a pair search, which I have not run.

This is plan analysis only. Nothing was built, committed or written in ~/pcbs/DroneChirp-ECP5.
Coordinates are in the board frame (page = board + (30, 97)).
Line numbers refer to the batch tree (e14/pt: 30143d8 plus the six batch patches) before the patch.

## 1. Recommendation

Use one general mechanism: **timing corridors**.

- Each timing group has a corridor: its E11 s4 routed path, clipped to a box around the plan copper that sat on that path.
- The corridors are stored as data in a new file, gen/timing_corridors.json.
- During the plan's three copper stages, each corridor line is held as a net-less obstacle on its own layer, then lifted:
  - planned_lanes
  - power_stages
  - the plan stage, from the fan-outs through railplan.rail_pass to the fast vias
- The router therefore finds the corridors empty, and the timing nets take them.

This is E15's hold() widened in two ways:
- It is held for whole stages, not for one hop.
- It covers both the searches (the class grids) and the exact checks (local_copper). The exact checks are what power_stitch, trunk_vias' companions, _via_free and the hop plan use.

Draft patch:
- **e17/patches/e17_corridors_draft.patch** (md5 **3795703c**), touching railplan.py, routes.py and the new timing_corridors.json (md5 f85d2fb3).
- It applies to the batch tree, and it also applies together with e14_siteD_gen2.patch and the local-detour patch below.

There is one separate small fix, for INJ1's blocker:
- **e17/patches/e17_local_detour_draft.patch** (md5 **2120c732**), a cap on local_first's F-only no-via try (§4).

## 2. Each blocker: the pass that lays it, and how the corridor frees it

The blockers were found by e12/blockers_all.py (and e17/blkdetail.py), comparing the E11 s4 routed paths against e13p.

| timing group | blocker on its E11 path (e13p) | laid by | freed by |
|---|---|---|---|
| Q2 lane 1 | HEAT3_S4 layer change via (48.00, 94.40) and In2 jog (48.00,94.40)-(47.50,94.90), 0.6 mm | railplan.rail_pass (railplan.py:1421, called at routes.py:4073) → RS.route_power at railplan.py:1473/1484, kind heat (HEAT_W 0.6) | corridor "Q2 lane 1", plan stage |
| Q2 lane 1 | HEAT3_S4 companion via (46.75, 94.40) with B and In2 stubs | railplan.trunk_vias (railplan.py:1342, called at 1518) → RS.power_stitch(at=) at railplan.py:1394 (routes.py:4404): the rule of two vias per change | same: power_stitch's exact check sees the corridor through local_copper |
| LOOP1 | +3V3 0.2 mm B run (54.80,57.90)…(61.40,68.20), 4 hits | rail_pass → RS.route_power at railplan.py:1473, kind pwr (PWR_W 0.2). It is too long for near_pass (3 mm) and the wrong width for tap_pass (0.15) | corridor "LOOP1", plan stage |
| SQ_N (R181.2) | +3V3_RF B jog (46.20,88.40)-(44.80,88.40)-(44.10,87.70), 0.6 mm: an In4 → B → In4 step of a searched hop (In4 from (47.20,80.80) to (42.40,91.20)) | routes.power_hops (routes.py:5690; hop loop at 5742; called at 6102 inside power_stages, routes.py:6080, called at 4007). The hop is "SEARCHED on In4 first", not taken from hop_plan8.json | corridor "SQ_N", power stage |
| SQ_N | REF_MON_P lane via (44.90, 85.80) | planned_lanes (routes.py:7349, called at 3995), searched inside lanes.json's corridor. E11 had the lane at x 46.36 with its via at (45.20, 84.70); e13p has it at x 44.66 | corridor "SQ_N", lanes stage |
| SQ_N | SQ2_P B join (42.40,82.70)-(42.40,85.20), from U101.8's fan-out via at (42.50, 82.50) | fan() at routes.py:4030 (the via north), then local_first at routes.py:4048 (the B join to R1419.1 / C1425.1). E11 fanned U101.8 south on F | corridor "SQ_N", plan stage |
| CLK_SM | HEAT2_S4 In2 run (45.40,99.10)-(45.10,99.10)-(44.20,100.00)-(44.20,101.60): **only in p15c** (E15's re-lay), not in e13p | rail_pass → route_power, kind heat | corridor "CLK_SM", plan stage (a guard for any re-lay next to Q2's box) |
| INJ1 | SMP_FBPG F ring, 8 hits at y 41.5-41.7 (x 19.9-36.4) | local_first(U1419) → _local_try (routes.py:1322): route_net on F only, no via, **no box**, max_pop 200000. It made a 98.7 mm F ring for a net whose pads span 5.9 mm (the routed boards have 21-22 mm). Not in e14e (5.1 mm) | the local-detour cap (§4). No corridor in this draft |
| INJ1 | +3V3_RF F (59.70,55.90)-(58.80,55.90), 0.125 mm from E11's G1_INJP (e13p); +3V3 B (36.00,52.70) 0.125 mm from s4's G1_INJP (p15c only) | power stage (hops) / rail_pass | near-misses only (0.125 mm edge to edge against the 0.16 search clearance). Left alone; an INJ1 corridor is the next step if a build shows INJ1 still cut |

## 3. The mechanism (e17_corridors_draft.patch)

New code in **railplan.py**, before `_l5` (patched lines 149-237):

- `corridors(pads)` reads the table once per run. The run needs the rail plan on (`ON`) and `DRONECHIRP_TIMING_CORRIDORS` (default 1).
  - A corridor is refused, with the log line "TIMING CORRIDOR REFUSED", if an anchor pad has moved more than ANCHOR_TOL (0.05 mm), the same rule as the In4 polygons.
- `corridors_hold(R, pads, stage)` handles each line of each corridor that names the stage:
  - It calls `R.g.obstacle(("seg", a, b, hw), [L])` followed by `R.g.add`, so the line blocks every class grid on its layer. A via whose pad would meet the line is refused there too.
  - It records the line in `_corr_on`.
- `corridors_release(R, held)` calls `R.g.sub` on exactly what was added.
  - The smoke test shows the grid comes back byte-identical (scratchpad e17smoke/corr_smoke.py).
  - No pass rebuilds the class grids in between; only keep/novia are saved and restored (routes.py:4040, bank_windows).
- `corridor_copper(L, box)` makes `routes.local_copper` (routes.py:927) return the lines held now as copper of a net named "<corridor NAME>". Every exact check therefore refuses them.
- `corridor_lines()` logs, per corridor, how many times each stage held it.

Hooks in **routes.py**:

- **lanes:** around `planned_lanes(R, pads)` (routes.py:3995), inside the same try/finally as lane_guard.
- **power:** around `power_stages(R, pads)` (routes.py:4007). This covers:
  - the power chips' local nets
  - tps/collector pours
  - core_1v2 and escape_runs
  - RP.spines (routes.py:5730) and the In4 jumpers
  - every power hop: planned (_hop_plan_lay, routes.py:5502, through local_copper) or searched
- **plan:** from just after HOPS_GND (before the fan loop, routes.py:4026) to just after `se_return_vias` (routes.py:4086). This covers:
  - fan()
  - crowded_pad_vias
  - the bank windows, plus_vias, row_pad_vias
  - local_first and route_unfanned
  - the GND and pour-net fan-outs (4055-)
  - in2_via_bans
  - the whole of rail_pass: second fan-out, FET tabs, gnd_pass, tap_pass, near_pass, supply_pass, route_power for vin/heat/pwr5/pwr, fatten, power_stitch, trunk_vias
  - the fast single-ended ground vias

Some planned copper is deliberately **not held**: revb_copper, the FPGA escapes, tab ties, PIN_VIAS, WALL_ESC, DENSE_LATE, CLU_LINES, CLU_GND and HOPS_GND.
- These are fixed spots. A corridor over one would only refuse it, and none lies on a corridor in e13p (corrcheck below).
- The timing nets' own planned copper (CCOL_ESC / HOPS_ESC / CLU lines) is laid in these unheld steps, so a net-less obstacle never refuses it.

## 4. The local-detour cap (e17_local_detour_draft.patch)

- `_local_try` keeps an F-only try only if its new copper is at most LOCAL_DETOUR (4.0) × span + 3 mm.
- Otherwise it takes the copper out again (R._kill), logs "LOCAL DETOUR REFUSED", and local_first falls through to its swap and then its boxed route_power (bbox_margin 10 mm).
- For SMP_FBPG the limit is 4 × 5.9 + 3 = 26.6 mm. The ring was 98.7 mm.
- This also fixes a quality defect, separate from INJ1: an LDO feedback node 98.7 mm long.
- `DRONECHIRP_LOCAL_DETOUR=0` turns it off.

## 5. The table and the boxes (gen/timing_corridors.json, made by e17/mkcorr.py from E11 s4 and e13p)

How each corridor was built:
- The lines are E11 s4's segments of the group's nets, clipped to the blocker box grown by 1 mm.
- hw is the track's half width, so held copper keeps the router's CLEAR from E11's own track edge.
- No group pad within 6 mm of its box moved between E11 and the batch (mkcorr checks this).

| corridor | lines | change box for E16 (board) | page box | anchors |
|---|---|---|---|---|
| Q2 lane 1 | 15, F/In2 | (45.20, 91.00)-(51.20, 97.80) | (75.20, 188.00)-(81.20, 194.80) | R113.2 U103.9 (none nearer than 6 mm) |
| LOOP1 | 33, B/F | (54.25, 58.05)-(63.90, 67.25) | (84.25, 155.05)-(93.90, 164.25) | U811.18/19 U812.18/19 |
| SQ_N | 22, B/F/In2/In5 | (38.60, 80.00)-(47.30, 90.50) | (68.60, 177.00)-(77.30, 187.50) | R1439.1 R108.1/2 R107.1 R106.1 C105.1 |
| CLK_SM | 6, B/In2 | (41.20, 98.40)-(47.72, 104.10) | (71.20, 195.40)-(77.72, 201.10) | C1421.1/2 U1403.6/7 C1422.1/2 |

Some blockers' re-laid runs reach past these boxes. E16 should give their nets room, or widen the box to cover them:
- HEAT3_S4's string runs (50.50, 89.40) → (47.50, 102.30). Covering it widens Q2's box to (45.2, 89.4)-(51.2, 102.3).
- +3V3's run is (54.80, 57.90)-(61.40, 68.20).
- +3V3_RF's searched hop runs (47.20, 80.80) → (42.40, 91.20) and beyond.
- REF_MON's lane is a whole-lane search inside lanes.json's corridor (x 28-56). It cannot be confined to a small box, so E16 has to let that one lane re-lay whole.

## 6. Static checks: e17/corrcheck.py (each corridor held on a plan; other nets' copper it would refuse)

- **e13p:** each corridor refuses exactly its blockers and nothing else:
  - Q2: HEAT3_S4's two vias and two In2 tracks (10 line hits)
  - LOOP1: +3V3 tracks
  - SQ_N: +3V3_RF ×2, REF_MON_P via, SQ2_P track
  - CLK_SM: nothing
- **Other nets' pads within CLEAR + 0.10 of a line:** R501.2 (0.252 mm, Q2) and R546.1 (0.249 mm, LOOP1). Neither is closer than the router's 0.16 mm clearance. While the corridor is held, each loses only the gap toward the line.
- **p15c:** the same as e13p. Note that p15c's CLK_SM blocker sits on the batch s4 path, not on E11's. The CLK_SM corridor, built from E11, covers E11's path, which p15c's HEAT2_S4 run does not touch.
- **e14e (site D build 2):** the blockers move, which is the case for a general mechanism over one-off moves:
  - Q2 lane 1's E11 In2 path is taken by **RX2's lane**. RX2_P/N In2 lies at x 47.86/48.14 from y 66 to 95; in e13p it was at x 50.06. Site D moved RX2's lane start, at (46.96, 60.56)-(47.86, 66.56).
  - LOOP1's E11 F path is taken by a +2V5_SMP F track at (56.30, 62.00) instead of +3V3.
  - SQ_N's path is taken by a GND via at (44.20, 84.00) and the same REF_MON_P via.
  - All of these are laid in held stages (lanes; power or plan; plan), so the corridors cover them too.
  - **Site D plus Q2:** without the lanes hold, a site D build would lose Q2 lane 1's E11 path to RX2.

## 7. Risks to measure (agent 24's build under E16; I ran nothing)

- Held copper takes another way. The new way may block someone else, leave a rail in more pieces, or lengthen a lane.
  - Lanes most of all: RX2 (Q2's corridor) and REF_MON (SQ_N's).
  - The lane-match / pair_skew rule (nothing newly FAILs or worsens by more than 5 ps) and (a)-(e) are the test.
- During the plan stage, a timing net's own fan-out stub cannot enter its corridor. Examples are U101.10's (SQ_N) and the loopback pins'.
  - This is intended: the router lays the path from the pad later. A build would show a "walled in" pin if it matters.
- The DRONECHIRP_PARK_RAILS / PARK_PLAN trial hooks park with the corridors held.
- CLK_SM's corridor is a guard only. In e13p it refuses nothing.

## 8. Files (build/rc3/a24s/e14/e17)

- E17_DESIGN.md (this note)
- patches/e17_corridors_draft.patch 3795703c
- patches/e17_local_detour_draft.patch 2120c732
- dt/gen/{railplan.py, routes.py, timing_corridors.json} (corridors)
- dt2/gen/routes.py (detour cap)
- Scripts:
  - blk11.sh, det.sh, blkdetail.py: the blockers, with layers and which path segment each one hits
  - mkcorr.py: the table
  - corrcheck.py: the static check
  - near.py, netlen.py, corr.py: helpers
- out/: every listing (det_*.txt, corrcheck_*.txt, e11s4_e13p_*.txt)
