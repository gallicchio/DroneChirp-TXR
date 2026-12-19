# E17 handoff (pod agent 23f), 2026-12-19: E17 is DONE

**Accepted (the coordinator, DECISIONS 2026-12-19 ~16:xx):**
- e17_corridors_draft.patch **v4, md5 914e31c1**, with gen/timing_corridors.json c06202ca. Q2 lane 1 is option (a).
- e17_local_detour_draft.patch **09c9fffe**.
- Both flags default off.
- Option (b) is rejected because of pairs.corridor_keep's 2.2 mm end square.
- The P-N skew is left to the tuner, as on E11.
- **E17 installs only with or after E14 (site D).** Q2's corridor is fitted to site D's RX2. On e13p it hits RX2's lane
  ground via at (51.25, 94.70).

**The check is pairgap.py** (md5 116e98a3), the 0.5 mm fast-pair spacing rule.

Inputs:
- Board dumps come from pgdump.py (4cd3603f, KiCad python) and live in e17/out/pgdump_<board>.json.
- Dumps kept: e13p, e14e, s4, s6, e11s4.

How to run:
- `pairgap.py out/pgdump_X.json [--plan] --json out/pairgap_X.json`
- Use --plan on plan-stage boards.

What it prints:
- Its base first: per layer, the fast groups, the mm sampled, the samples and how many the escape exemption took out.
- Then every named group with its mm.

Exit code:
- It exits 2 if a named group has no copper, or if it is given no input.
- With --plan, the router-routed groups (Q0, Q2, LOOP0/1, SQ, CLK_SM, INJ0/1, DCLK) may be absent and are listed as
  "not in the plan". When present on a plan board, they are listed with their plan-stage mm.
- Negative tests passed. With SQ removed: exit 2 without --plan, and listed and exit 0 with it. With TX0 removed:
  exit 2 even with --plan.

Reports (out/pairgap_{e13p,e14e,s4,s6}.txt/.json, all exit 0):

| board | group pairs | mm under 0.5 |
|---|---|---|
| e13p | 0 | 0 |
| e14e | 1 | 22.9 (OUT0 beside OUT3, In2) |
| s4 | 7 | 30.2 |
| s6 | 8 | 36.7 |

Nothing is open on E17. Everything below is history.

---- (v4 note, 15:13) ----

**v4 (current):**
- Both pending tasks below are done. See E17_DESIGN.md §0c.
- Patches: e17_corridors_draft.patch **914e31c1**, with dt/gen/timing_corridors.json **c06202ca**: Q2 lane 1 is
  option (a), the other corridors are as in v2. e17_local_detour_draft.patch stays 09c9fffe.
- Kept: v3 in out/e17_corridors_draft_v3_398907d3.patch and out/timing_corridors_v3.json. Option (b)'s table is
  out/timing_corridors_b.json (2ead4943).

New tools:

| tool | interpreter | what it does |
|---|---|---|
| pgdump.py PCB OUT | KiCad | whole-board tracks, vias, pads and nets |
| pairgap.py DUMP… | numpy | the 0.5 mm rule report |
| q2rule.py GEOM TABLE DUMP… [--skip nets] | system | Q2 against fast copper at 0.5 mm |
| qtop.py GEOM cP cN | system | starts the legs on E11's diagonals; lengths and ps against E11 |
| mkb.py SCRATCH DY | system | option (b): E11's span geometry and the RX2 path |
| mkcorr4.py IN GEOM OUT a\|b | system | the table |
| pairchk_lib.py | | helpers |

- pairchk.py now takes PAIRCHK_OWN=nets.
- Board dumps (whole board) are in /tmp/claude-1000/s/203780882573/scratchpad/pg/pg_{e13p,e14e,s4,s6,e11s4}.json.
- Region dumps: out/rdump_*.json covers x 42-56, y 58-101. rdumpL_* holds only pads, rule areas and lane nets.
  rdumpB_* has RX2 replaced by (b)'s path.

Open:
- The coordinator's ruling on (a) versus (b) / (b').
- Optionally, put the crossover on the west column to cut (a)'s P-N growth (+25.6 ps).
- A router-side 0.5 mm class for fast nets.

---- (earlier state, 15:00) ----

Rules in force: analysis only, no builds, no commits, nothing written in ~/pcbs/DroneChirp-ECP5. Ledger every PGID in
build/rc3/a24s_pgids.txt (absolute paths). Cores 24-27 (cores_ok.sh), nice 19, taskset. KiCad python
"$HOME/.local/kicad10/AppDir/AppRun python3.11" (no numpy); system python `env -u PYTHONHOME -u PYTHONPATH python3` (numpy).
Board frame = page - (30, 97).

## State of the deliverables (all in build/rc3/a24s/e14/e17)

- **e17_corridors_draft.patch 398907d3.** Its timing_corridors.json is fe964f24.
  - Q2's corridor in it is v3 (A82), which the coordinator rejected at ~15:3x for crosstalk: 0.165 mm from RX2_P.
  - The accepted v2 table, with E11's Q2 lines and box (45.2, 89.4)-(51.2, 102.3), is out/timing_corridors_v2.json (70a69a91). Its patch was 0a085a73.
  - To rebuild the patch from dt/: `{ for f in railplan.py routes.py; do diff -u --label a/gen/$f --label b/gen/$f ../pt/gen/$f dt/gen/$f; done; diff -u --label /dev/null --label b/gen/timing_corridors.json /dev/null dt/gen/timing_corridors.json; } > patches/e17_corridors_draft.patch`
- **e17_local_detour_draft.patch 09c9fffe**, accepted (flag off by default, a log line for every net it affects). Source in dt2/gen/routes.py.
- **Both flags default off.** Corridors are held for the "power" and "plan" stages only, never for lanes.
- **SQ_N corridor:** the 9.63 mm way with 1 via (out/sq_pushD.json), accepted.
- **E17_DESIGN.md:** §0b is v3 (rejected), §0 is v2 (accepted), §1-8 are v1.

## Tools

| tool | interpreter | what it does |
|---|---|---|
| blkdetail.py OLD NEW nets… | KiCad | NEW's copper on OLD's routed path (≤ 0.16 mm) |
| sqdump.py OUT PCB x0 y0 x1 y1 | KiCad | region items to JSON |
| sqpath.py | numpy | single-track A* (PUSH env) |
| qgeom.py | system | Q2 pair geometry (XW, YTW, YTE, YB, XE, C, YX, DV, S, W, BL, PUSH) |
| pairchk.py GEOM dumps… | system | geometry against dumps, CLEAR 0.16 |
| qscan.sh | | crossover scan |
| mkcorr.py | KiCad | the table from E11 |
| mkcorr2.py | system | SQ_N, Q2 box, no lanes stage |
| mkcorr3.py | system | Q2 from a qgeom |
| corrcheck.py PLAN TABLE | KiCad | what a corridor refuses |
| q2len.py | KiCad | E11 Q2 span lengths |
| smoke test | | scratchpad e17smoke/corr_smoke.py |

Dumps:
- out/qcol_{e13p,e14e}.json: x 43-56, y 72-101
- out/qdump_*: x 44-56, y 86-101
- out/dump_*: x 37.5-48.5, y 79.5-91.5

## Facts

E11 Q2 lane 1 pair (0.17 mm, spacing 0.4):
- West column P x 47.2, N x 47.6, y 74.7-93.5.
- U-turn at P y 95.0-95.2, N y 96.7. N crosses P on F there.
- East column P 52.0, N 52.4, y 79.4-95.

RX2's lane:
- e13p: x 50.06 / 50.34, vias (49.80 / 50.60, 94.70).
- e14e (site D): x 47.86 / 48.14, y 66-95, vias (49.10, 95.20 / 96.00).
- lanes.json RX2: In2 corridor "1": [[28, -6.5, 56, 126]]. Corridors are centreline boxes, and a layer not named is closed (pairs.corridor_keep).

Delays (rf_lines): In2 6.997 ps/mm, outer layers 5.920 ps/mm.

E11 s4 pair_skew:
- Q0 clock 341.48 ps; Q2 628.16 ps.
- Lane 0 d-c 117.48; lane 1 133.57; mismatch 16.09.

E11 Q2 span (from (47.2, 74.7) round to (52.0, 79.4)):
- P In2 42.29 mm.
- N In2 42.72 + F 2.77, 2 vias.

## Pending (coordinator ~15:3x)

New rule: fast pairs and lines on the same layer keep at least 0.5 mm edge to edge from any other net's fast pair. Escapes within 2 mm of their own pins are exempt, as are crossings on other layers.

Fast nets:
- Q0/Q2, CLK_SM, DCLK_*, REF_MON, DLY_OUT, OUT0-3
- SerDes TX/RX
- LOOP0/1, INJ0/1, SQ_P/N, P2C_CLK/REFCLK

1. **e17/pairgap.py:** every same-layer run where two different fast nets come closer than 0.5 mm for more than 1 mm, outside the exemptions.
   - Boards: e13p, e14e, e12/camp/build/campaign/e12/{s4,s6}.
   - Report totals per net pair and the worst runs.
2. **Q2 lane 1 on site D under the rule**, options in order of preference:
   - (a) A Q2 corridor 0.5 mm from e14e's RX2, pushing held-stage copper.
   - (b) RX2's lanes.json corridor narrowed so RX2 keeps 0.5 mm from E11's Q2, checked by an offline pair search on e14e with RX2 removed; give RX2's length change.
   - (c) Anything else.
   - For each: lengths and ps against Q0 and E11, vias, box, and corrcheck on e13p and e14e.
   - Then update the patch md5 and hold.
