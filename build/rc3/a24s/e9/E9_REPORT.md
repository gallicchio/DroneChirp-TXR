# E9: the rp18 planned board's placement-gate items, fixed at source (agent 23f, 2026-12-18)

**Base:**
- ECP5 b1251b3, which is a78c236 plus v2 (min_connection 0.127 and the BGA_EXITS band). I rebased at 15:42 on the coordinator's note.
- The control is the coordinator's v2 build, e7b/idt/runs/v2 (fd4ca5b9).
- Every patch applies to b1251b3, both singly and as the full set (p1 p2b p3 p4 p5 p6 p7), with `git apply --check` and an ast parse.
- p7 is built on top of p6: it calls p6's thresholds and `_covers`.

**Method:**
- Each build is one `gen/board.py --planned` run (seed 4, E6's settings) in its own scratch tree with its own git root.
- Each is checked three ways:
  - cmp_items.py against the control. Its item split and UUID/date blanking are reused by out/cmpkinds.txt, which counts every one-sided item by kind; cmp_items lists only the first.
  - boardsig/sigdiff, in sig/.
  - pcb_check --placement, with frozen_hw_rp18's schematics for parity. Per-item diffs against the control are in out/gate_NAME.txt (gatediff.py).

**Determinism:** my traced a78c236 build equals E6's e6_plan item for item (14,080 each).

## Summary

The control's gate is **43**:
- connection_width (cw) 18;
- footprint_symbol_field_mismatch (parity) 11;
- clearance 6;
- items_not_allowed 5;
- copper_edge_clearance 2;
- isolated_copper 1.

**all_b** (p1 p2b p3 p4 p5 p6) gives **9**: all cw.
- 4 are GND pour necks.
- 5 are planned necks left open: +3V3 0.079 at R1534/R1535, +2V5_CML 0.0876, +3V3 0.0473, +3V3_RF 0.1119 and GND 0.1018.
- No item in all_b is new against the control. Two cw items show new member pairs but sit at the control's spots.

**all_c** (plus p7) gives **8**, all cw:
- the 4 GND pour necks;
- the four same-net grazes ruled to step 6: +2V5_CML 0.0876, +3V3 0.0473, +3V3_RF 0.1119 and GND 0.1018.

No item in all_c is new against the control; GND 0.1018 re-forms at its spot with other members.

all_c is the set to install: p1 p2b p3 p4 p5 p6 p7.

**Every type falls to 0 except cw:** parity 11→0, clearance 6→0, items_not_allowed 5→0, copper_edge 2→0, isolated 1→0. The clearance items are E8's; p5 removes them as a side effect of the same fix.

**Single patches:**
- p1, p3, p4, p6 and p7 (built on p6) add nothing.
- p2, p2b and p5 alone add cw items the control lacks: +3V3 via pairs that `_grow` made tangent when the routes moved. p6 prevents these, so none survives into all_b.
- p5 alone also adds an In4 tangent that p7 targets.

## Patches (patches_b/, against b1251b3)

| patch | md5 | files | what it does |
|---|---|---|---|
| p1 e9_p1_production_field | 27ba71554df9 | gen/board.py | Adds `BOARD_FIELDS = ("LCSC", "MPN", "Production")`. The build's field copy and sync_values copy all three, so the 11 DNP jacks carry Production=DNP. |
| **p2b** e9_p2b_fiducial_keepouts | a2462ef1d15d | gen/routes.py, gen/routing.py | No via centre within 1.5 + 0.35 of a fiducial (`FID_VIA_MARGIN`). No centre line within 1.5 + 0.2 on its layers (`FID_TRACK_MARGIN`). Router.fatten refuses a width whose segment reaches the circle's cells (`R.g.fid`). |
| p3 e9_p3_r405_bridge | c4155837e245 | hardware/placement.json | Moves R405 x from 45.0 to 46.0. e86db5b moved SMA_BRIDGES from (44,48) to (45,49) and left R405 on the bridge's edge. |
| p4 e9_p4_orphan_pours | adc907c0cc3a | gen/routes.py | Adds `drop_orphan_pours(R)` after bridge_width_step and before ground_fills. It drops any non-GND pour with no via, same-layer track point or pad of its net inside it. On rp18 it drops only "+3V3_RF In4.Cu 3". |
| p5 e9_p5_gnd_stub_centre | aa0274cbc1eb | gen/railplan.py | In `_spot_near`, the stub starts at the pad's centre cell and drops the pad's other cells, so it runs straight out of the pad and not from a corner cell beside the next pin. |
| p6 e9_p6_via_grow_apart | ac221c47c604 | gen/railplan.py | `_grow` grows a via only where, on every layer, the new land is either apart (≥ 0.012) from same-net copper or merged with it by a chord ≥ 0.15, or the meeting point is covered by other same-net copper (`_apart_or_merged`, `_covers`). |
| **p7** e9_p7_fatten_apart | aff401281516 | gen/railplan.py, gen/routing.py | Router.fatten applies p6's rule to the widened line (`_seg_apart_or_merged`). Ends are read as discs and sides as straight edges. Crossing lines and parallel lines sharing a run of 0.15 or more count as merged. Fatten updates the line's own entry once widened. |
| p2 (superseded by p2b) | 2c8f95d7478f | gen/routes.py, gen/routing.py | p2b without the line keep disc. |
| p2a (rejected) | aceca8166630 | gen/routes.py, gen/routing.py | The via disc, plus fatten testing every keep cell at the new half width. |
| p7 first cut (withdrawn) | a9d7e77aa926 | gen/railplan.py, gen/routing.py | Crashed in fatten: it read a via's seg `(L, x, y, d)` as a track's. Fixed in aff40128. |

## Builds against v2 (fd4ca5b9)

| build | pcb md5 | cmp_items: only A / only B, by kind | gate | removed (vs control) | added (vs control) |
|---|---|---|---|---|---|
| p1 | 359c3e98e51e | 11/11: footprints only (the 11 jacks gain Production=DNP) | 32 | parity 11 | none |
| p2 | 995a5b3b87d8 | 424/452: segment 353/381, via 51/51, zone 20/20 | 46 | items_not_allowed 5 | items_not_allowed 1: a +3V3_ETH line 0.04 inside the fiducial at (87.36,47.66). cw 8: a +3V3 via pair (75.32,229.38)/(75.74,228.96) on B, In1–In3, In5, In6; a +3V3 via pair (81.30,227.25/227.85) on B. +3V3 0.029, VIN_CD and +3V3 0.079 re-form at their spots. |
| **p2b** | 6a77ccd19436 | 424/452, as p2. Against p2: only 4 +3V3_ETH segments and the F.Cu GND fill differ. | 45 | items_not_allowed 5 | cw 7: p2's two via pairs. The re-formed necks as in p2, plus GND 0.1018. |
| p2a (rejected) | 239efff0d26c | 434/462: segment 363/391, via 51/51, zone 20/20 | 46 | items_not_allowed 5 | items_not_allowed 1 (the +3V3_ETH line); cw as p2 |
| p3 | fde53bda6c68 | 6/9: R405 (fp), a GND stub (2 segments) and via at (76.6,242.0), 5 GND fills | 41 | copper_edge 2 | none |
| p4 | 85177f69a96f | 4/3: the +3V3_RF In4.Cu 3 zone; GND In4 and +2V5_SMP In4.Cu 2 refilled; the GND via at (77,155.6) gains an In4 land | 42 | isolated 1 | none |
| p5 | a18b33e6df39 | 403/453: segment 352/392, via 36/46, zone 15/15 | 37 | clearance 6; cw: GND 0.079 at (79.0,90.7), +3V3 0.029 | cw 2: a +3V3 via pair (81.30,227.25/227.85) on B (`_grow`'s, which p6 prevents); +3V3 In4 0.079 at (109.4,127.0) (a 0.2 line's end tangent to a trunk end fattened to 0.6, p7's case). VIN_CD and GND 0.1018 re-form at their spots. |
| p6 | 595a536e9cd0 | 15/14: 4 vias stay 0.45; one +5V_HEAT stub (31.2,148.95)-(31.2,149.2) w0.15 goes with its grown land; 10 fills | 36 | cw 7: +2V5_SMP ×6, VIN_CD | none; +3V3 0.079 at R1534/R1535 re-forms |
| **p7** (p6 + p7) | 584c371f80f4 | Against v2, 38/37: segment 25/24, via 3/3, zone 10/10. Against p6, 33/33: 24 segments (widths only), 1 via, 8 fills. | 34 | as p6, plus cw +3V3 0.079 at R1534/R1535 and +3V3 0.029 at (51.3,103.35) | none; GND 0.1018 re-forms at its spot |
| all (p1 p2 p3–p6) | d3235b2a5605 | 613/604: footprint 12/12, segment 511/511, via 68/60, zone 22/21 | 10 | parity 11, clearance 6, items_not_allowed 5, edge 2, isolated 1, cw 9 | items_not_allowed 1: the +3V3_ETH line |
| **all_b** (p1 p2b p3–p6) | 78fffb139dab | 613/604, as all. Against all: only the 4 +3V3_ETH segments and the F.Cu GND fill differ. | **9** | as all, and nothing added | none new; GND 0.1018 and +3V3 0.079 R1534/R1535 re-form at their spots |
| **all_c** (p1 p2b p3–p7) | 7ca22a746331 | Against v2, 631/622: footprint 12/12, segment 530/530, via 67/59, zone 22/21. Against all_b, 30/30: 21 segments (widths), 1 via, 8 fills. | **8** | parity 11, clearance 6, items_not_allowed 5, edge 2, isolated 1, cw 10 | none new; GND 0.1018 re-forms at its spot |

**Unconnected items** (not gate items) are 499 in the control and in every single-patch build, with the same nets. all has one more on DET_B_ADC and one fewer on GND: planned-board ratsnest, which step 5 routes.

**Ripple:**
- p7 is small: against p6 it narrows 24 short lines by one step, mostly 0.6 to 0.4 mm, each 0.1–1.1 mm long, on +3V3, +3V3_ETH, +3V3_RF and +2V8_GNSS. It lets one via grow and moves no line. That is far inside the coordinator's limit of p5's 403/453.
- The DET_B_ADC change in p2, p2b and the sets: pad 2 at (65.00,217.30) is no longer joined to a track at (67.75,212.62) in the plan. Step 5 routes signal nets. The GND lines only re-pair, and there is one fewer.
- p2, p2b and p5 move routed copper broadly, through the planned board: 424/452 and 403/453 items.
- p3 moves copper only round R405 (x 75–76.6, y 240.4–242.0).
- p6 changes 4 vias and a stub.
- p1 and p4 move no routes. p1 can reach the routed board with `--sync-values`; p4 runs after routing.

## Each target, and the step that owns it when it stays open

1. **11 Production fields: closed by p1.**
2. **5 keep-out items: closed by p2b.**
   - Causes:
     - Router.fanout's `_via_spot` placed two GND vias 1.65 mm from local fiducials.
     - power_stitch placed the VBUS_S via there.
     - fatten widened +5V to 1.5 mm with its centre line 0.07 mm off the keep square's corner.
     - The square held only centre lines and via centres.
   - p2 closed all five but let a 0.2 mm +3V3_ETH line run 1.56 mm from a dot. p2b's 1.7 mm line disc moves it to 1.74 mm, 0.159 clear of the circle.
   - fidnear.py on p2b and all_b finds no copper within 0.1 mm of any fiducial's circle.
   - +5V beside the fiducial at (64.45,63.95) is 1.0 mm wide for 2.3 mm, not 1.5 mm.
3. **R405 edge: closed by p3.**
4. **Isolated +3V3_RF In4: closed by p4** (the island is dropped).
   - Still open: **E8.** The fault behind it: +3V3_RF is open at U1405 (C1437.1 on B.Cu has no via; U1405.5/.7/.14), in the plan and in route s4.
5. **GND 0.079 sliver at (79.0,90.7): closed by p5.**
   - Cause: C1075.2's gnd_pass stub left from the pad's corner cell beside C1075.1.
   - The same stub shape made E8's 6 clearance items, at U1202.16, U405.7 and U406.7. In the control, the stubs from U405.6 and U1202.15 dog-leg one cell toward the next pin; with p5 they run straight. p5 removes all 6.
6. **13 planned power/GND necks on 8 spots:**
   - **Closed:**
     - +2V5_SMP via pair ×6 (p6);
     - VIN_CD 0.0642 (p6);
     - +3V3 0.029 at (51.3,103.35) (p5).
   - **+3V3 0.079 at R1534/R1535:** **closed by p7.**
     - p6 alone kept the R1535 via at 0.45, but the neck stayed: two lines that fatten widened to 0.6, with R1534's diagonal end tangent to R1535's vertical edge at x 48.9.
     - p7 holds R1534's diagonal at 0.4. The R1535 via then grows back to 0.6 under p6's rule.
     - p7 also closes +3V3 0.029 by itself (that one is fatten's too); in the set, p5 closes it as well.
     - In all_c, **9 of the 13 items (4 spots) are closed**, and 4 items (4 spots) stay open.
   - **Open, owned by step 6 / route_fix_necks** (same-net grazes between lines laid by different steps):
     - +2V5_CML 0.0876 (a fan_part line grazing C298.1);
     - +3V3 0.0473 (a Router.fanout line grazing C1088.1);
     - +3V3_RF 0.1119 (two fan-outs, routes and rail_pass);
     - GND 0.1018 (revb_copper's four-cap star at (70.5,162.5), which re-forms with other members).
7. **4 GND pour necks** (B 0.1121, 0.0648, 0.0618; F 0.0741): **step 6 / route_fix_necks.** They are fill shapes between obstacles and the routed board's fills replace them.
8. **WDT_EN 0.1152** (a fan_part line grazing R1027.1): **step 6 / route_fix_necks.** It is in the neck gate but not in KiCad's connection_width list on v2, so this gate cannot show it.

## p5's filter (the coordinator's review question)

`path = [(L, ck)] + [q for q in path if q[1] not in it.cells[L]]` tests the cell and not the layer. That is safe because `_spot_near`'s path is on L by construction:
- its search steps only within one layer: the neighbour tests read `g.g[(L, cls)]` and `g.keep[L]`, and there is no layer change;
- the path is built only by `path.append((L, c))`, at gen/railplan.py:819 in b1251b3.

So p5 stays aa0274cb and was not rebuilt.

## Rejected, superseded and withdrawn forms

- **p2a:** fatten tested every keep cell at the new half width. The gate rose to 46, with ripple through 434/462 items.
- **p2:** superseded by p2b (the line gap above).
- **p6, two earlier forms:** vias only (aa4d4048), and all items with a disc model (574682a6). Both refused 39 growths (153 vias at 0.60, not 192).
- **p6 helper name:** it first shadowed railplan's `_inside` and crashed load(); it is now `_covers`.
- **p7 a9d7e77a:** crashed at its first fatten call (a via's seg read as a track's). It was withdrawn, and the all_c build queued with it was stopped.

## Housekeeping

- p7's and all_c's gates first failed (FileNotFoundError): I had removed t0, which pc.sh reads pcb_check and frozen_hw_rp18 from. I rebuilt a light t0 from a78c236 (tools, hardware, gen, build/frozen_hw_rp18).
- That rebuild re-gated all_b to the same 9 items, item for item, before gating p7 and all_c.

- Every PGID started or stopped is in a24s_pgids.txt.
- The scratch trees are removed. runs/, out/, sig/, boards/ (drc.json) and patches_b/ are kept.
- Nothing is committed or installed.
