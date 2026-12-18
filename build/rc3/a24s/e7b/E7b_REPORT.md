# E7b: the held min_connection patch on rp18's planned board and first route

Pod layout agent 23f, 2026-12-18 14:27–14:59. Nothing was committed. Nothing was written in either main repo's tree. The scratch tree has been removed.

## Bases

- **ECP5 scratch tree.** a78c236 via `git archive`, plus the gitignored top-level build/ inputs under 5 MB (mktree.sh). `git init` made it its own git root.
  - First with e7_project_min_connection.patch (6804e76c), which makes gen/project.py 5764690a6b85.
  - Then reverted, and the v2 patch below applied in its place.
- **rp18 boards.** These are agent 24's E6 runs, copied and never modified in place:
  - plan: e6_plan, 995646f719bf
  - route: e6_base_s4, 0c7fe4575602
- **Rules used:**
  - **"Own"** is each board's own .kicad_pro/.kicad_dru. They are byte-identical to what a pristine a78c236 `project.write` gives.
  - **"Held patch"** is what the E7-patched `project.write` gives. It differs from own only in two places:
    - `min_connection` goes from 0.0 to 0.127.
    - The DRU gains "BGA fanout escapes". The DRU is 856a2629c249, the same as E7's prj/after.
- **Schematic parity.** a78c236 hardware/*.kicad_sch (unchanged since E6's f80f09c), with the lib tables and lib/, placed beside each copy.
- **la12q_v6h.** fb1076b98b10, with E7's release rules.
- **Cores.** Every run was pinned to cores 24–27, with kicad-cli and pcbnew DRC one at a time under the a24s lock. PGIDs are in a24s_pgids.txt.

## 1. pcb_check

| board | gate | own rules | held patch (E7) | v2 patch (§6) |
|---|---|---|---|---|
| plan | `--placement` | exit 1: 25 items (14 violations, 11 parity) | exit 1: 44 (+19 connection_width) | exit 1: 43 (+18) |
| route s4 | normal | exit 1: 200 (24 violations, 165 unconnected, 11 parity) | exit 1: 299 (+99 connection_width) | exit 1: 222 (+22) |

**The placement gate already fails without the patch.** None of the 25 items comes from it. They are the same 25 on own and patched:

- **11 footprint_symbol_field_mismatch:** the 'Production' field is missing on J1003, J1004, J106, J702, J802 and J1402–J1407.
- **6 clearance:** U1202 FT_TCK to GND (0.1011), and U405/U406 NR/SS to GND (0.135). These are E7's six.
- **5 items_not_allowed:**
  - 3 vias in 'fiducial' keepouts, at (83.10, 71.10), (64.80, 62.30) and (62.83, 63.68).
  - 2 +5V tracks in an unnamed keepout at (62.2–63.0, 64.8–65.6).
- **2 copper_edge_clearance:** R405.
- **1 isolated_copper:** '+3V3_RF In4.Cu 3'.

On the route, the other kinds are equal before and after the patch: items_not_allowed 8, clearance 6, track_dangling 4, edge 3, via_dangling 2, isolated 1, unconnected 165.

## 2. Every connection_width item on the planned board (held patch: 19)

Positions are KiCad page mm. Zone items are reported at the zone's anchor (30, 17).

| # | net | layer | width | where (KiCad's items) | what |
|---|---|---|---|---|---|
| 1–6 | +2V5_SMP | F, In1, In2, In3, In5, In6 | 0.0790 | vias (63.96, 182.16) / (64.38, 182.58), d0.6, 0.594 mm apart | planned copper |
| 7 | +3V3 | F.Cu | 0.0290 | tracks (51.34, 103.35) / (52.70, 103.30) | planned copper |
| 8 | +3V3 | B.Cu | 0.0473 | C1088.1 / track (56.40, 91.50) | planned copper |
| 9 | +3V3 | F.Cu | 0.0790 | via (48.60, 85.80) / track (48.20, 85.40) | planned copper |
| 10 | VIN_CD | F.Cu | 0.0642 | tracks (52.00, 44.60) / (52.70, 45.40) at the via (53.08, 45.23) | planned copper |
| 11 | +2V5_CML | F.Cu | 0.0876 | C298.1 / track (54.30, 158.15) | planned copper |
| 12 | +3V3_RF | B.Cu | 0.1119 | tracks (42.20, 156.50) / (41.90, 157.20) | planned copper |
| 13 | GND | B.Cu | 0.1018 | tracks (69.50, 163.45) / (70.50, 163.45) | planned copper |
| 14–16 | GND pour 'GND bottom' | B.Cu | 0.1121, 0.0648, 0.0618 | zone; E7 placed them by RX_SEL (50.43, 160.20) and +3V3_RF / U501D (68.96–69.02, 192.5) | pour pinch against pads and tracks (the pours' minimum width is 0.25) |
| 17 | GND pour 'GND top' | F.Cu | 0.0741 | zone; E7 placed it by B3_FB (91.49, 65.73) | pour pinch |
| 18 | SDRAM_DQ1 | In2.Cu | 0.1000 | tracks (71.0, 73.0) / (71.0, 72.8): an exit line past BGA_FANOUT | rule question (§5) |
| 19 | GND | B.Cu | 0.0790 (rule "BGA fanout escapes") | tracks (79.0, 90.7) / (79.3, 91.0) | KiCad false positive, fixed in copper (§4) |

**What fails, and why.** With the patch, the placement gate fails on 17 copper items plus the exit line:

- **Planned copper (rows 1–13).** 13 items on 8 spots, every one in gen/'s planned rails and links. They are a fix in the planned copper, not a rule question. They sit at the same page coordinates as on la12q_v6h, where E7's route_fix_necks bridged them (18 → 6).
  - A gen/ fix would serve every route.
  - Until then, route_fix_necks after routing would clear them.
- **Pour pinches (rows 14–17).** Also copper.
- **SDRAM_DQ1 (row 18).** A rule question.
- **The GND item (row 19).** No neck at all (§4).

**Under v2 the plan keeps 18 of the 19 (rows 1–17 and 19).**

**The route's 22 under v2:**
- 14 power/ground items: rows 1–11 and 13, plus +3V3 at R1350 (0.1098 and 0.1022). +3V3_RF has gone.
- 7 pour items: B.Cu 0.1121, 0.0648, 0.1014, 0.1020; In2 0.1117; F.Cu 0.0302, 0.1041.
- The §4 item.

## 3. route_neck_gate --all (the fork, a78c236)

Per-net tables are in out/joins_plan.tsv and out/joins_s4.tsv.

**Plan: FAIL, 8 load-bearing** (3 only joins, 5 loops)
- 95 narrow joins on 33 nets: 74 redundant, 6 fill, 7 cleared.
- By kind: track-track 30, fill-pad 26, pad-track 24, track-via 14, via-via 1.
- Load-bearing (each with KiCad's measure as the gate reports it):
  - +2V5_CML 0.0876, only join
  - +3V3_RF 0.1119, only join
  - WDT_EN 0.1152, only join (R1027.1 to a track)
  - +3V3 0.0290, loop
  - +3V3 0.0473, loop
  - VIN_CD 0.0642, ×2, loop
  - +2V5_SMP 0.0790, loop

**Route: FAIL, 10 load-bearing** (3 only joins, 7 loops)
- 221 narrow joins on 100 nets: 200 redundant, 6 fill, 5 cleared.
- By kind: track-track 139, pad-track 39, track-via 30, fill-pad 12, via-via 1.
- Load-bearing:
  - +2V5_CML 0.0876, only join
  - Net-(U102-VbiasVCO) 0.1175, only join
  - +3V3_RF 0.1202, only join (the via at (42.2, 157.2))
  - +3V3 0.0290, loop
  - +3V3 0.0473, loop
  - VIN_CD ×2, loop
  - +2V5_SMP, loop
  - +3V3 at R1350, 0.1022 ×2, loop

**Notes:**
- **The gate is stricter than KiCad's DRC on three joins.** KiCad passes them: WDT_EN on the plan, and VbiasVCO and +3V3_RF on the route.
- **KiCad lists some items the gate calls redundant.** Examples are the +3V3 via at (48.6 or 49.2, 85.8) and the GND 0.1018. The gate counts only joins that carry current.
- **Exit lines.** The gate reads 0.1-to-0.1 joins at their own width and calls them redundant, which agrees with v2.
- **The 6 fill rows** are E7's FL2301–3 / FL3301–3 chord artifact (0.002, info only).

## 4. The 0.079 mm GND B.Cu item at (79.0, 90.7)

**pcbnew cannot run its own DRC outside the KiCad program.** `pcbnew.WriteDRCReport` fails the assertion `"process" failed in Pgm()` and then segfaults (marker.py). So the marker and its shapes cannot be read from Python. I found what it is two ways:

**Taking it apart.** I cut la12q down around the spot (abl.py) and ran kicad-cli without a refill:

| variant | item |
|---|---|
| a0: window cut | stays |
| a2: without the via (79.5, 90.2) | stays |
| a3: without C1075 | stays |
| a1, a4, a5: without the 'GND bottom' pour | gone |

So the item is the two tracks plus the pour.

**KiCad's own test, re-run.** kpoly.py builds the polygon the way KiCad's test does:
- `TransformShapeToPolygon` at the board's 0.005 mm max error, ERROR_OUTSIDE;
- the saved fill;
- the union fractured.

kink.py then runs `POLYGON_TEST::getKink` as KiCad 7+ has it. It pairs a vertex at a concave turn with another vertex closer than the limit, where:
- the join between them is locally inside the outline at both ends, and
- both ways round the outline stray more than the limit in x and in y.

It never checks that the join itself is copper.

With KiCad's own `area()` sign, it finds exactly one pair in the window: 0.0790 mm, KiCad's figure.
- One vertex is (78.9292, 90.5940), on the bend's round end, 0.1274 from (79.0, 90.7).
- The other is (78.8504, 90.5879), on the pour's edge.
- Only 0.0001 mm of the 0.079 mm join lies in copper.

**What it is.** A sliver of bare board, about 0.06 mm wide and 0.2 mm deep.
- It lies between the up-left edge of the track (79.0, 90.7)–(79.5, 90.2), 0.25 mm wide, and the edge of the GND pour.
- The pour edge runs 0.186 mm from the track's centreline.
- The pour is held off there by its 0.25 minimum width and its 0.2 clearance from C1075.1 (+1V2_VCCA, at (78.33, 90.95)).
- KiCad reads the mouth of the sliver as a neck. No copper there is narrower than 0.25 mm.

**The fix is copper, not a rule.** Waiving it by rule would mean accepting under 0.079 mm on GND tracks in the ball field, which would hide real necks.
- **Shown with widen.py:** the same track at 0.4 mm. la12q under the release rules, refilled (drc_cw.py), against E7's reading of the same board:
  - connection_width 18 → 17: only this item gone, nothing new.
  - Every other kind is equal. track_dangling (199) and unconnected (499) are capped, so those two counts cannot show new items.
- **It is planned copper:** the same item appears on la12q, rp18's plan and rp18's route.
- **Not traced:** which gen/ step lays C1075's ground link. E7's route_fix_necks lists this spot as UNLOCATED.

## 5. SDRAM_DQ1 and the exit lines

**The router's own escape rules (gen/):**
- `bga.W` = 0.1 mm is the escape track width.
- `bga.EXIT` = 9.5 mm from the package centre, which is 1 mm past the 17 mm body.
- BGA_FANOUT is the body itself (`gen/board.rule_areas`, half size 8.5).
- `gen/routes.exit_stacks` (EXIT_VIAS=stack, the default):
  - lays "Lines 0.1 mm (gen/bga.W ...)" and 0.3/0.15 vias, checked at the board's clearance;
  - places vias EXIT_STACK_X (1.3–2.4 mm) past the exit line;
  - runs stepped ends EXIT_STACK_RUN (0.6 mm) past the stack's via.

  That puts 0.1 mm copper up to 4 mm past the body. SDRAM_DQ1's (71.0, 73.0)–(71.0, 72.8)–(70.6, 72.4)–(70.6, 72.35) is one of these: a stepped end's 45° move into the neighbouring lane.

**Other escapes do the same** (esc.py, 0.1 mm segments that touch no BGA_FANOUT area):

| board | segments | nets | furthest past the area |
|---|---|---|---|
| la12q | 43 | 33 | 2.5 mm |
| plan | 44 | 34 | 2.9 mm |
| route s4 | 146 | 65 | 3.8 mm |

Under the held patch, KiCad flags 1 such item on the plan and 77 on the route: 63 at 0.1000, 13 at 0.1018 and 1 at 0.1027, all on exit nets (SDRAM_*, ETH_*, EMMC_*, CFG*, SD_*, TELEM_*, ...).

**Measured options** (copies, kicad-cli, no refill):

| option | plan | route |
|---|---|---|
| a rule keyed to width: `A.Type == 'Track' && A.Width < 0.127mm` (rules/v3) | 19 → 18 | 99 → 23 |
| BGA_EXITS = BGA_FANOUT grown 4 mm, with the escapes' connection_width rule keyed to it (rules/v4, addarea.py) | 19 → 18 | 99 → 22 |
| the same at 5 mm | identical to 4 mm | identical to 4 mm |

- **The width-keyed rule leaves one item:** SDRAM_CAS_N on In5 at 0.1, where the exit line meets the router's 0.15 track. KiCad reports the two 0.15 tracks, so the 0.127 limit applies.
- **The BGA_EXITS area removes exactly the 77 exit items** by width and net, and nothing else. Every other kind is unchanged.

**Recommendation: neither grow BGA_FANOUT nor widen the lines.**
- **BGA_FANOUT carries more than connection_width.** It also sets the 0.1 clearance, the 0.1 track width and the 0.3/0.15 vias. Growing it 5 mm would let DRC pass 0.1 mm gaps where exit_stacks and the router keep 0.15.
- **The 0.1 lines are deliberate.** exit_stacks lays them in 0.4 mm lanes. Widening them changes every route, and the joins would still read 0.1 against 0.127.
- **Instead, add a second area named only by the connection_width rule.** BGA_EXITS = BGA_FANOUT + 5 mm: EXIT 1 + EXIT_STACK_X 2.4 + RUN 0.6, and 1 mm to spare. That is the v2 patch.

## 6. e7b_min_connection_v2.patch (dbd7f370aa2a): held, not installed

It replaces e7_project_min_connection.patch (6804e76c) and applies to a78c236 directly.

**gen/board.py** (f196dc811d6e → 08357bd68373)
- New `EXITS_BAND = 5.0`.
- `rule_areas` lays BGA_EXITS beside each BGA_FANOUT: the same box grown 5 mm, every copper layer, nothing kept out.

**gen/project.py** (4c2f5496769e → 73e45e1d4596)
- E7's `"min_connection": 0.127`, with its comment updated.
- `(rule "BGA escapes and exits" (constraint connection_width (min 0.1mm)) (condition "A.Type != 'Zone' && A.intersectsArea('BGA_EXITS')"))` takes the place of "BGA fanout escapes".

**Gates:**
1. **Applies cleanly.** `git apply --check` then apply on a fresh `git archive a78c236` in the scratchpad (its own git root) gives both md5s above. The new files are also in v2/new.
2. **project.write output.** With v2, on both boards:
   - the .kicad_pro rules and severities equal E7's patched write;
   - the .kicad_dru (57367e5c2403) equals rules/v4, comments aside;
   - plan and route are identical.
3. **rule_areas output** (the tree's patched gen/board.py, ra.py, on both copies):
   - BGA_FANOUT is exactly as generated, to the nm;
   - BGA_EXITS is exactly addarea.py's 5 mm area, on 8 layers: FPGA (57.50, 69.00)–(84.50, 96.00), eMMC (42.50, 58.75)–(64.00, 81.75).
4. **pcb_check with v2's rules and areas** (run_e):
   - plan `--placement`: 43 items, 18 of them connection_width;
   - route: 222 items, 22 of them connection_width;
   - the same items by width and net as the 5 mm run.
5. **Nothing else reads the new area.** I grepped the readers of rule areas:
   - route_neck_lib, route_grow_vias and rules_check pick BGA_FANOUT by name;
   - tune.py and rules_check's keepout check take only areas that keep something out;
   - antipads uses its own prefix.

**Two cautions for installing it:**
- **It only acts on boards built after it.** The area lives in the board. The existing rp18 plan and route (and anything E8 routes from them) have no BGA_EXITS, so on them the rule names nothing and the 77 exit items still show.
- **gen/board.py relaunches itself as a whole build when imported without `--inside` in sys.argv.** My first ra.py import set off two stray builds in the scratch tree (PGIDs 233480 and 233856, both mine, stopped within 2 minutes). They wrote only the scratch tree's build/netclasses.json; the board copies were unchanged. ra.py now sets `--inside` for the import.

## Files (build/rc3/a24s/e7b)

**Scripts:**
- **Runs:** e7brun_a.sh … e7brun_e.sh, with run_a.log … run_e.log; mktree.sh (44be487fd519)
- **Probes:**
  - marker.py (92f59ed1daea, aborts in Pgm()) and run_marker.sh
  - esc.py (5b879b50cc64)
  - abl.py (b9b1be7aae2c)
  - geo.py (ae2ce33420dc) and neck_search.py (d6a3ed9c6ebb), both resampling-based; they found nothing
  - kpoly.py (78e19a668b55) and kink.py (26cc4ed5918e), KiCad's test
- **Board edits:**
  - addarea.py (faf1b1a30472)
  - widen.py (68d0829de007)
  - ra.py (495f86b004dd)
- **Patch and summaries:** v2/fork_v2.py (36bf25578634); cwsum.py (a8d2855093fe)

**Rules:** rules/v3_exits.kicad_dru (d30a0723a0cb) and rules/v4_exits_area.kicad_dru (7a8669bc7ffa).

**Outputs (out/):**
- pc_*.txt: pcb_check
- ng_*.txt and joins_*.tsv: the neck gate
- drc_*.json: kicad-cli
- esc_*.json, kp_la.json, geo_la_gnd.json
- md5_boards.txt: every board copy's md5

**Board copies.** boards/*/ keep each copy's .kicad_pro, .kicad_dru and drc.json. The .kicad_pcb copies were removed, with their md5s kept in out/md5_boards.txt; the scripts above rebuild them from 995646f7, 0c7fe457 and fb1076b9.

**Project-file note.** kicad-cli's DRC rewrites a compact .kicad_pro beside the board in KiCad's full form, with every default filled in. `project.write` writes the compact form. After pcb_check ran, s4_pat's file (where marker.py never ran) had been rewritten this way, and so had plan_pat's. The rules and severities in them are unchanged. agent 24's e6 originals were already in the full form, which is why the own copies compare equal to them.
