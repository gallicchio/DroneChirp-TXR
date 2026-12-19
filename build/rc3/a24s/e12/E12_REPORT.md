# E12: R121 to the top side, then the other +3V3_RF opens (pod agent 23f, 2026-12-18 22:20)

**Result: stopped at step 2.** I moved R121 and IN1_P now stays on F. But three of the plan checks fail, so I did not
route seed 4. Nothing was committed, and nothing was written in ~/pcbs/DroneChirp-ECP5. No jobs of mine are running.

## Patches (build/rc3/a24s/e12/patches, against ECP5 30143d8)

| patch | md5 | what |
|---|---|---|
| r121_place.patch | c9303b8e0e30 | placement.json: R121 `[47.2, 67.3, 90, B]` -> `[46.56, 64.86, 90, F]` |
| r121_gen.patch | 98e3a5c34742 | routes.py CLU_ESC: a new F entry U104.3 -> R121.1 with no via; the old via entry gets `[_R121F]` in its 9th field, so it skips this placement |
| d1_r1428_u303.patch | 6c6d6e3c5023 | step 4 draft 1 (on top of both): R1428 rot 90 -> 270; the RF-B anchor for R1428.1 moved to the new spot; a notch in RF-far at U303.14 |
| trace_u712.patch | dac546597c35 | print-only tracer in routing.py: E12TRACE lines for each +3V3_RF add or kill at U712.6/U812.6. Applied in e12/camp, not yet run |

**R121's spot.** R121 sits on F at board (46.56, 64.86), rot 90. Its pads are at page (76.56, 162.37) for IN1_P and
(76.56, 161.35) for GND, above U1405's south-west corner, which is on B.
- **Room on F.** The spot is boxed in by courtyards:
  - U104's courtyard sets x <= 76.85.
  - R1408's courtyard sets x >= 76.53. The gap left is 0.03.
  - R122's courtyard sets y <= 162.20. The gap left is 0.34.
  - C1433 is clear by 0.22.
- **Fit around the vias.** Pin 14's RF-A via spot (77.25, 162.95) clears R121.1's ring by 0.10 (0.48 against 0.385).
  R121.2 stands 0.13 off U1405's paddle via.
- **Nothing else nearby.** No fiducial disc or rule area is within 6 mm.
- **The planned line.** IN1_P runs west out of pin 3, then at 45 degrees up into R121.1. It clears REFBUF_SEL's pad by
  0.28 and runs 0.53 north of pin 14's via spot.
- **Placement alone is not enough.** This was build pA, stopped at 21:37. The old IN1_P entry checks only `_PL15` and
  R122.1, so it still laid its 4 segments and its via (log line 77). The gen entry swap follows the pattern pl_tap15
  used for IN1_N.

## Step 2: pG (both R121 patches; one --planned build, seed 4, E6 env; pcb 137f07311ed1)

| check | result |
|---|---|
| cmp_items against a0b7a6d7 | **FAIL.** 834 / 920 (footprint 1/1, segments 690/767, vias 80/89, zones 63/63), wider than p5's 403/453. My ripple.py: 374/461 of the changed tracks and vias are +3V3, and they spread over the whole board. The rail pass lays +3V3 differently after this local change. |
| placement gate | **FAIL.** 9 items: connection_width 8 -> 9. New: a fourth GND-bottom zone neck at 0.0787 (KiCad names only the zone). Also the GND B track neck at (69.50/70.50, 162.45) is now at (69.50, 162.45/163.45). |
| +3V3_RF joins | **FAIL in part.** U1405.14 joined; it left RAIL PLAN LEFT. U1405.5/.7 are still a 2-pad piece and C1437.1 is alone. Both are walled by G1_VT's P30 planned track and vias (STAMP: "G1_VT(planned track) 62, G1_VT(planned via) 30"). |
| DCLK_VINM, DCLK_DECL, IN1_P | All whole. DCLK_VINM now runs straight on B (7 items); in s4 it was a 30 mm ring. IN1_P is 3 F segments with no via. R121.2 joins GND through the F pour. |
| POURS DROPPED | RF-A-3 still drops (+3V3_RF In4.Cu 3). |

## Step 3: not run

Step 2 failed. The tree e12/camp holds both R121 patches and the tracer, and run_campaign.sh is ready (seed 4, slice
24-25).

## Step 4: causes of the other +3V3_RF opens

I found these from E11's s4, the plan logs and draft 1. Draft 1 is the only extra build.

**U1404.14 (cause found, fixed in draft 1).** R1428 is on B, just south of pins 14-15.
- Its DREF_VINM pad is 1.45 mm below pin 14. PMCU_SCL's In5 lane line runs at x 68.8, 0.3 mm east of pin 14's axis.
- Together they close every via spot for pin 14. The plan log says "why U1404.14: R1428.2 DREF_VINM, track PMCU_SCL"
  and "TAP LEFT walled in (86 steps)".
- **Draft 1:** R1428 turned 180 degrees. Its courtyard is the same, and its +3V3_RF pad now sits under pin 14.
  - The In4 table refuses a polygon whose anchor moves more than 0.05 mm. So RF-B's R1428.1 anchor moves with the pad,
    to (38.288, 91.637).
  - Result: U1404.14 joined, DREF_VINM whole, 0 polygons refused.

**U303.14 (cause found, fixed in draft 1).** The power hop R495.2 -> U303 puts pin 14's via at page (101.1, 209.8).
- That is 0.2 mm north of RF-far's edge, at board y 113.0.
- The In4 plan's pour takes the hop's place on In4, so the via reaches nothing. In every seed it is a dangling via that
  tidy keeps.
- U203.14, channel A's twin, sits 6.7 mm inside RF-far.
- **Draft 1:** a 1.8 x 0.9 mm notch on RF-far's north edge, board x 70.3-72.1, y 112.1-113.0. No inner-layer copper
  is there. Result: U303.14 joined.

**Draft 1's own checks (pcb c90da9e8641f).** Not clean by the same tests:
- +3V3_RF goes from 5 pieces to 3; left are U1405.5/.7 and C1437.1.
- The gate is 8 items, but two zone necks are new (GND bottom 0.0087 and 0.0787) in place of two old ones (0.0648 and
  0.1121).
- cmp_items against a0b7a6d7 is 918 / 878; against pG it is 522 / 396. Again it is mostly +3V3, board-wide.

**U712.6 / U812.6 (where found; the function is not pinned yet).**
- The plan lays a pin-to-cap chain on B for each:
  - U712.6 -> (47.48, 159.79) -> (48.53, 159.79) -> C737.1.
  - The same chain runs from U812.6 to C837.1.
- **Plan and negotiated board.** In KiCad's connectivity the plan has both chains joined. They are still there in s4's
  neg.kicad_pcb (20:37).
- **Final board.** They are gone from the final board (21:00), so the router removes them after negotiation. In that
  window it runs prune, widening, stitching, return vias, GND FINAL and sweep, and none of these logs the removal. The
  tidy log does not name them either.
- **Not new.** E8's s4 on db69cb1 loses them too, so the loss predates E9.
- **A lead.** The plan's own "RAIL PLAN LEFT +3V3_RF" lists U712.6 and U812.6, while KiCad has them joined. The
  router's view of these pads differs from KiCad's.
- trace_u712.patch will name the function on the next route that runs from e12/camp.

**Found on the way: ep_ties lays GND ties on F under B-side chips** (routes.py:1055/1080 use layer 0).
- In the control, B-side EP chips have 9 ties on F.Cu: U105, U107, U1404, U1405, U410 and U411.
- At U1405 the pin 15 tie took F room until R121 displaced it.
- The fix is the part's own side (`pads.layer.get(ref, 0)`). It would change the plan widely, so it should be a ruled
  change, not part of E12.

## My recommendation

- **The plan's ripple is not local.** Any placement fix here, including draft 1, moves +3V3 across the whole board.
  Then the "no wider than p5" test and "no new gate items" cannot pass. What is needed is either a ripple test for a
  local fix measured by the region it touches (outside a box round the change), or the rail pass made order-stable.
  That ruling is yours.
- **The geometry itself is good.** The R121 patches fix U1405.14, DCLK_VINM, DCLK_DECL and IN1_P. Draft 1 fixes
  U1404.14 and U303.14.
- **What still holds U1405.5/.7 and C1437.1** is G1_VT's planned track and vias between those pads, laid before the
  rail pass (STAMP: G1_VT planned track 62, planned via 30). That is the next cause to move, and it is not R121. I have
  not yet traced which stage lays them (the P30 copper in routes.py is the likely one).

Files: e12/runs/pG and e12/runs/d1 (logs, boards), e12/boards/*/drc.json, e12/out/cmp_*.txt, e12/progress.txt. The
ledger has every PGID (333213/333214 never ran; 333293 pA stopped; 333294 pG and 336996 d1 ended).
