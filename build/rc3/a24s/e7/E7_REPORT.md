# E7: the pod's narrow-join tools for the ECP5 (agent 23f, 2026-12-18 13:10 to 14:20)

The pod's tools/rc3/neck_gate.py, neck_lib.py and fix_necks.py (v2e) are forked for the ECP5 as tools/route_neck_gate.py,
route_neck_lib.py and route_fix_necks.py. They were measured on la12q_v6h and c3s1, and fix_necks was run on la12q_v6h
in scratch.

Where the work was done:
- Scratch tree: build/rc3/a24s/e7, a copy of the ECP5 repo at f905d1d made by mktree.sh, with no symlinks.
- Every run went under guard.py. No guard refusal was logged on any run.
- kicad-cli ran one call at a time through AppRunG's lock, with cores_ok.sh 4 checked first.
- At most 4 cores at once.

Nothing was written in ~/pcbs/DroneChirp-ECP5. Nothing was committed, uploaded or ordered.

## Verdicts

- **Port:** done, with two patches against ECP5 f905d1d (below). Both apply cleanly to a fresh `git archive f905d1d`,
  and the applied files equal the tested ones byte for byte.
- **Identity test:** passes. route_neck_gate's listing equals the pod's neck_gate line for line on two pod boards:
  - s514 16_fields, from before fix_necks: 135 lines, FAIL with 3 load-bearing joins.
  - R1 release: 134 lines, PASS.

  The library logic is shared. The only ECP5 change, the BGA_FANOUT limit, is inactive on a board with no such area.
- **fix_necks on la12q_v6h:** KiCad's connection_width items go from 18 to 6, under the release rules the patch would
  write. 12 BRIDGEs were made and none taken back.
  - The 6 left are explained one by one in §4. None is a track or via join the tool could make solid: 4 pour necks, 1
    escape track narrower than the limit, and 1 spot KiCad reports that the library's measure cannot reproduce.
  - The neck gate goes from FAIL (6 load-bearing) to PASS (0).
- **route_drc_gate.py --base on the input:** 0 new items, PASS. The 6 copper clearance errors were already on the input.
- **route_kicad_pieces.py --base:** 0 nets worse. 420 nets in pieces before and after; 765 DRC links before and after;
  KiCad's ratsnest 770 before and after.
- **pair_skew:** none of the 19 measured rows changed (exact equality of skew and both legs).
  - The lane-match row could not be judged. It is NOT MEASURED before or after on la12q_v6h, because both TX clock
    pairs are unrouted there ("no copper from U103.15 to C203.1").
  - It is not measured on c3s1 either. So no ECP5 board yet measures it, and I don't count it as a pass.
- **min_connection 0.127:** drafted as a gated patch to gen/project.py. It sets min_connection to 0.127 and adds a "BGA
  fanout escapes" rule. The rule is needed: a bare 0.127 flags the ball fields' legal 0.1 mm escapes, which are 144 of
  la12q_v6h's 162 items and 195 of the 199 that fill c3s1's report (KiCad's limit).
- **Router's behaviour:** the change does not alter it.
  - No gen/ code reads min_connection or runs KiCad's DRC.
  - pcbnew's zone fill gives the same hash at 0.0 and at 0.127 with the release rules (§5).

## 1. The patches (against DroneChirp-ECP5 f905d1d)

| patch | md5 | files it touches |
|---|---|---|
| e7_route_necks_tools.patch | 022355cc0cd28efa781e9d4572bd756d | new: tools/route_neck_lib.py (100644), tools/route_neck_gate.py (100755), tools/route_fix_necks.py (100755) |
| e7_project_min_connection.patch | 6804e76c241d961f6beaa395465b9632 | gen/project.py: LIMITS min_connection 0.0 -> 0.127 (with a comment); DRU gains the "BGA fanout escapes" rule |

Patched file md5s: route_neck_lib.py 9861ee245ac4, route_neck_gate.py 3df1f1e4433e, route_fix_necks.py
ba5778fb5260 (copies in tools_final/).  The runs in §3 and §4 used route_fix_necks.py 8d8ac1adaf93, which differs only in
two lines of its docstring (c3s1's 195 of 199, corrected after the runs). The base gen/project.py at f905d1d is md5 4c2f5496769e; the patched one is 5764690a6b85.

What the release files would get: running gen/project.py's write() on a copy of hardware/ (prj/release_files.diff, md5
1ce701d036d9) changes exactly these lines:
- .kicad_pro: `"min_connection": 0.0` -> `0.127`
- .kicad_dru: two comment lines and

      (rule "BGA fanout escapes"
          (constraint connection_width (min 0.1mm))
          (condition "A.Type != 'Zone' && A.intersectsArea('BGA_FANOUT')"))

With the pristine module, write() reproduces hardware/'s committed .kicad_pro and .kicad_dru byte for byte. The patched
.kicad_dru, comments aside, is the rules/v2.kicad_dru that KiCad was measured with below.

Why the BGA rule is separate, not a line in "BGA fanout":
- Inside "BGA fanout" (`A.intersectsArea`), the exception would cover zones too. A GND pour that reaches a ball field
  would then get 0.1 mm across the whole board.
- On la12q_v6h that variant (v1) hid GND bottom's 0.1121 mm pinch.
- v2 keeps the pours at 0.127, as on the pod. Measured: la12q_v6h 18 items (v1: 18, a different zone spot); c3s1 4
  (v1: 3, plus GND In2's 0.1149 mm pinch).

## 2. What the fork changes, and why

**1. Names.** The files are tools/route_neck_*.py and import route_neck_lib. route_fix_necks uses NAME =
"DroneChirp-ECP5".

**2. Layers.** No change was needed. The library takes the copper stack from `GetEnabledLayers().CuStack()`, so 8 layers
on la12q_v6h and 6 on c3s1 both work.

**3. Netclasses.** The ECP5 has the same names (RF, DIFF), and their loops are opened (GAP), not made solid, as on the
pod. The pour filter (`*GND`, `+*`) fits the ECP5's net names.

**4. pair_skew: shared, not forked.**
- sim/pair_skew.py is byte for byte the pod's (md5 30c3acc1ad76 in both repos; ECP5 commit 60055a8 "Shared sim files
  from the pod"). It picks its pair list by the repository's name (PAIRS_BY_BOARD).
- The pod's fix_necks reads the leg nets between "PAIRS = [" and "ECP5_PAIRS = [", which is the pod's list.
- The fork reads ECP5_PAIRS (54 leg nets) and checks that PAIRS_BY_BOARD maps DroneChirp-ECP5 to it; otherwise it
  stops with an error. It always runs pair_skew with `--name DroneChirp-ECP5`.
- It prints the lane-match row before and after against the pod's 5.0 ps limit. A row not measured is reported as
  "NOT MEASURED", never as a pass.

**5. BGA limit (route_neck_lib Item.lim).**
- A track, via or pad that meets a BGA_FANOUT rule area gets a 0.1 mm limit. Everything else, the pours included, gets
  0.127.
- A join's limit is the lesser of its two items' limits.
- The gate's KiCad-measure confirmation and fix_necks' BRIDGE widths use that limit.
- fix_necks stages KiCad's DRC with the "BGA fanout escapes" rule, adding it when the board's own .kicad_dru lacks it.
  Its output was checked equal to rules/v2.
- A .kicad_dru with no "BGA fanout" rule stops the run with an error: nothing measured.

**6. Unconnected guard.**
- KiCad's DRC lists at most 499 unconnected items, and la12q_v6h reaches that cap. So the pod's check (`u1 <= u0`)
  measures nothing on this board.
- The fork also counts KiCad's own ratsnest (`GetUnconnectedCount`, uncapped) on IN, refilled, and on OUT. Growth in
  that count means OUT is not written and the run exits 2.

**7. NARROW TRACK.**
- A spot whose width is a track's own width under its limit is left and named, not bridged. The case here is a 0.1 mm
  escape that runs on past BGA_FANOUT.
- The first run laid a useless 21 µm, 0.127 mm-wide BRIDGE there; this rule replaced it.

**8. Report limits.**
- A connection_width count at KiCad's 199 limit, or an unconnected count at 499, is reported as a floor.
- `--drc-json PREFIX` saves KiCad's reports on IN and OUT.

**9. Kept from the pod.**
- Every no-measure-no-pass guard: pair_skew that cannot run, or measures no pair, means OUT is not written; a pair
  measured before but not after fails.
- The 0.5 ps per-pair move bar, the GAP-trial walk test, the 3 DRC rounds with take-back, and the sorted DRC order.

Bug found in testing and fixed: the first DRU staging truncated the file before reading it (`open(w).write(f(open(r)))`).
The run stopped with "no BGA fanout rule", so nothing was measured wrongly.

## 3. Counts on both boards (route_neck_gate --all, the final tools)

Joins narrower than 0.127 mm (0.1 mm for an escape item in BGA_FANOUT). The full lists are in out/joins_la.tsv and
out/joins_c3.tsv.

| | la12q_v6h (8 layers, rp17) | c3s1 (hardware/, 6 layers) |
|---|---|---|
| narrow joins | 93 on 32 nets | 130 on 68 nets (the pod's tool: 133; the 3 EMMC_D4/D5/D7_J 0.1 mm escapes are not necks under the BGA limit) |
| load-bearing (KiCad's measure confirms) | 6: 1 only join, 5 loop short-cuts | 2: both only joins |
| on zone fills (info) | 6 (all "only join"; see §6) | 6 (the same 6 pads) |
| the merged copper clears (info) | 7 | 1 |
| redundant | 74 | 121 |
| by kind | track-track 29, fill-pad 26, pad-track 23, track-via 14, via-via 1 | track-track 76, pad-track 24, track-via 20, fill-pad 10 |
| a net's only join | 7 (6 fill, 1 load-bearing) | 8 (6 fill, 2 load-bearing) |
| top nets | GND 27, +3V3 23, +3V3_RF 5, +2V5_SMP 3, VIN_CD 2 ... | +3V3 13, GND 12, PLL_CSB 8, REFMON_BIAS 7, SNS_SCL 5 ... |

The load-bearing joins, with KiCad's measure in mm:

**la12q_v6h:**
- +2V5_CML F.Cu 0.0876: only join, C298.1 to a track.
- +3V3 F.Cu 0.0290: loop of 0.65 mm.
- +3V3 B.Cu 0.0473: loop of 3.51 mm, C1088.1.
- VIN_CD F.Cu 0.0642: two joins, loop of 1.13 mm, track to via.
- +2V5_SMP F.Cu 0.0790: loop of 0.60 mm, via to via.

**c3s1:**
- B3_RT F.Cu 0.0876: only join.
- +3V3_RF B.Cu 0.1051: only join.

KiCad's DRC with connection_width as the patch would set it. Each count is the number of items in KiCad's report, at
min_connection 0.127 with the zones refilled:

| rules | la12q_v6h | c3s1 |
|---|---|---|
| bare 0.127 (no BGA exception) | 162 (144 BGA escapes 0.1000/0.1018/0.1082 + 18) | 199 = KiCad's limit, a floor: 195 escapes (0.1000 x166, 0.1018 x29) + the same 4 |
| the release rules (patch) | 18 | 4: Power F.Cu 0.0876, +3V3_RF B.Cu 0.1051, GND B.Cu 0.1051, GND In2 pour 0.1149 |

## 4. fix_necks on la12q_v6h (fix/la12q_v6h_fn3, the final tools)

Inputs and run:
- IN: build/trials/la12q_v6h (md5 fb1076b98b10, copied into the tree with its .kicad_pro/.kicad_dru).
- OUT: md5 940d39e1d584.
- The log is out/fn3_la.txt. Exit 1 means spots were left, which is the pod's convention.

KiCad's connection_width, release rules: 18 before, 6 after. The two reports are out/fn3_la_in.json and
out/fn3_la_out.json; a separate run with prj/after's .kicad_dru gives the same item sets (out/drc_rel_*.json).

The bare-0.127 report goes from 162 to 150. Those 150 are a subset of the 162: none is new, 12 are gone, and 144 of them
are the escapes.

The 12 BRIDGEs, each checked for clearance and none taken back by the DRC round:

| net | layer | KiCad's width (mm) | where | bridge |
|---|---|---|---|---|
| +3V3 | F.Cu | 0.0790 | (48.9, 85.8) | w0.200 |
| +3V3 | F.Cu | 0.0290 | — | w0.150; makes a 0.66 mm loop solid |
| VIN_CD | F.Cu | 0.0642 | — | w0.200; makes a 1.13 mm loop solid |
| +2V5_CML | F.Cu | 0.0876 | C298.1 | w0.150 |
| +3V3 | B.Cu | 0.0473 | C1088.1 | w0.200; makes a 3.51 mm loop solid |
| +2V5_SMP | F.Cu, In1, In2, In3, In5, In6 (6 bridges) | 0.0790 | the via pair at (63.96, 182.16)/(64.38, 182.58) | w0.200; makes a 0.60 mm loop solid |
| GND | B.Cu | 0.1018 | — | w0.200, from a track into the pour |

None of these nets is a pair leg or DIFF/RF, so no GAP was needed.

Left, each explained:

1. **GND B.Cu 0.0618 at (50.43, 160.20):** a pinch in the GND bottom pour. A 0.15 mm patch inside the pour would come
   0.088 mm from RX_SEL's track. This is a pour matter (its fill or a neighbour's position), not a join.
2. **GND B.Cu 0.0648 at (68.96, 192.55):** the same kind of pour pinch, beside +3V3_RF's 0.6 mm track (a patch would be
   0.135 mm from it).
3. **GND B.Cu 0.1121 at (69.02, 192.52):** the same pinch's other side, beside Net-(U501D-+)'s via (0.093 mm).
4. **GND F.Cu 0.0741 at (91.49, 65.73):** a GND top pour pinch beside B3_FB's track (0.123 mm).
5. **SDRAM_DQ1 In2.Cu 0.1000 at (71.00, 72.80), NARROW TRACK:**
   - The FPGA's 0.1 mm escape runs on past BGA_FANOUT, whose top edge is y = 74, as two 0.1 mm segments to (70.6, 72.4).
   - Outside the area the limit is 0.127, and KiCad measures the bend at the track's own 0.1 mm.
   - The fix is in routing (widen it there) or in the area (extend BGA_FANOUT), not a bridge.
6. **GND B.Cu 0.0790 at the BGA_FANOUT corner, UNLOCATED:**
   - KiCad names two 0.25 mm GND tracks, (79.0, 90.7)-(79.5, 90.2) and (79.3, 91.0)-(79.0, 90.7). They form a proper
     90° bend beside C1075.2 and the via at (79.5, 90.2).
   - The library's reproduction of KiCad's measure finds nothing under 0.127 within 0.8 mm. This was checked on a
     clipped window with the pod's walk (0.3 mm) and with KiCad's "substantial" walk.
   - A 0.1 mm walk finds only 0.100 to 0.108 arc-cap artifacts there. The saved fill is the refill (same hash), so a
     stale fill is ruled out.
   - It needs a look in KiCad's GUI. The pod's tool would leave it too, since the logic is shared.

After the run:
- The neck gate on OUT passes: 0 load-bearing (from 6), 86 narrow joins (from 93), the 6 fill rows and 7 cleared rows
  as before.
- route_drc_gate --refill on IN gives 6 clearance errors, FAIL as on the input. They are pre-existing: FT_TCK/GND at
  U1202 and U405/U406 NR/SS to GND.
- On OUT with `--base`: 6 errors, 0 not in the base, PASS.
- route_kicad_pieces --refill, OUT `--base` IN: 0 nets worse, as given in the verdicts.
- pair_skew on OUT: 35 rows, 19 measured. All 19 are unchanged in skew, P leg and N leg (pscmp.py, exact). The other 16
  rows are ERROR, because those pairs are unrouted on la12q_v6h, before and after alike.
- The lane-match row is NOT MEASURED, as given in the verdicts.

## 5. min_connection and the router

**Code.** No file in gen/ reads min_connection, and none runs KiCad's DRC: grep shows kicad-cli only in library.py's
fp upgrade and the STEP export. LIMITS reach the board through gen/board.py's design-setting lines and
project.write(), which only writes files.

**Zone fill.** gen/board.py's refill_by_project fills in pcbnew with the project loaded. Its hash (fillhash.py, every
zone's filled polygon points in order) on la12q_v6h is:
- as saved: 9c6f9659fe525ed1
- refilled at 0.0: 9c6f9659fe525ed1
- refilled at 0.127 with the patched .kicad_dru: 9c6f9659fe525ed1, with the board reading 0.127 mm, so the setting
  was loaded.

So the fill does not depend on it, and no step that refills does either.

**What changes downstream (checks, not the router):**
- tools/pcb_check.py counts every DRC item of every severity. Routed boards will now list connection_width items
  (KiCad's default severity is warning) until they are fixed. That is the intended gate.
- Its `--placement` mode ignores only unconnected items and track ends. A planned-copper board with a narrow planned
  join would now fail the placement gate. I could not measure this without building a planned board (about an hour of
  board.py).
- route_drc_gate is unaffected (four copper kinds, errors only).
- route_kicad_pieces is unaffected (unconnected items only).

## 6. Findings for later (not changed here)

- **The 6 "on a zone fill, ONLY JOIN, neck 0.002 mm" rows on both boards are an artifact of the shared library.**
  - They are the GND pads of B8666 FL2301-3/FL3301-3.
  - Each pad lies wholly in the GND top fill: the overlap is 0.1100 mm², the whole 0.50 x 0.22 pad, and no other island
    touches it.
  - The chord code takes the 2 µm where the pad's TOUCH-grown outline leaves the fill.
  - They are info rows only, so neither tool's gate or fixes use them. A fix belongs in both copies together (a
    pad-fill join should be proper when the pad lies inside the fill) and would break today's identity.
- **KiCad's zone reporting is uneven.** It puts every pour pinch at the zone's anchor (30, 17). For adjacent spots it
  lists one or the other: 0.0810 under v1, 0.1121 under v2. Pour counts are therefore approximate.
- **la12q_v6h and c3s1 measure no lane-match row.** The lane-match gate's first real reading will come from a board
  with the TX clocks routed.

## 7. Files (build/rc3/a24s/e7)

- **Patches:**
  - e7_route_necks_tools.patch, e7_project_min_connection.patch
  - prj/release_files.diff
  - tools_final/ (the three forked files)
  - base/ and new/ (gen/project.py before and after)
- **Fork recipes:** fork_lib.py, fork_gate.py and fork_fix.py, applied to the pod's files (podtools/). Each replacement
  must match exactly once. mkpatch.sh builds the patches and runs the apply test.
- **Readers:**
  - drc_cw.py: KiCad's DRC at a given min_connection and rules.
  - cwdiff.py, summ.py, jointab.py, pscmp.py.
  - fillhash.py, prjwrite.py, padfill.py, islands.py, spot2.py.
- **Rules tested:** rules/la12q_v1, c3s1_v1 and v2 (.kicad_dru).
- **Logs:** run_a..run_i.log with e7run_a..i.sh. out/ holds every output (the gates, DRC reports, pair_skew JSONs, fix
  logs, TSVs).
- **Boards:** fix/la12q_v6h_fn3 is the final OUT. The fn and fn2 boards (earlier tool versions) were removed after
  their readings were kept in out/.
- **Scratch:** the tree t/DroneChirp-ECP5 and the stage were removed after the outputs were copied out.

Process groups are in build/rc3/a24s_pgids.txt: run_a 206686, run_b 207695 then 207776, run_c 208650, run_d 209538,
run_e 210981 then 211454, run_f 214314, run_g 216051, run_h 219195, run_i 220016. All ended by themselves; none is
running.
