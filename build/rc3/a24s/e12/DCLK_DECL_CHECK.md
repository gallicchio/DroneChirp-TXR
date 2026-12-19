# DCLK_DECL crossing of U1405: the via-spot check (agent 23f, 2026-12-18; the coordinator's draft request). STOPPED.

Board: ept (99e16fb5, the batch + ep_ties_side). viachk.py checks a 0.3/0.15 via of DCLK_DECL against every other net's
copper on every layer: 0.16 mm clearance, and 0.25 mm hole to hole.
- The router's grid layers are F, In2, B, In5, In4. Pins 4 and 9 sit at the two ends of U1405's north row; C1436 joins
  DECL to CRMS.

## Via spots
- **By pin 4:** only (74.35-74.75, 160.55-160.8), west of REF_MON's In5 lane (x 75.17/75.44, vertical under U1405's west
  pins). East of the lane, every spot is blocked by C824.2 / R1408.1 (F), REF_MON_N (In5) or U1405.5 (B).
- **By C1436:** only (80.85-81.2, 159.35-159.7), between R1431.1 and C1436.1. That is north-east of the OUT0 pair (In5)
  and east of the RX2 pair (In2). South of OUT0's east run, every spot is blocked by U104's pads and EP (F).

## No path between them
- **In2:** RX2 runs north to south under the chip (x 77.0-77.2, then SE to 79.4, then south past y 166).
- **In5:** REF_MON and OUT0 both run north to south. The west spots also sit in a closed channel between PPS_GPSDO and
  REF_MON (0.21 mm gap to the north).
- **A two-layer hop** would need a via west of RX2 and north-east of OUT0, or the reverse. RX2 and OUT0 are stacked
  within 0.09 mm along y 157.4-161.7. Where they part, the north wedge (under U810, C1437's pocket) and the south wedge
  (under U104) have no via spot.
- **F:** R1408.1/.2 leave 0.46 mm (a 0.2 mm track needs 0.52). R1408.2's GND track and U104's lines to their vias close
  the rest.
- **B south of the chip:** closes in DCLK_VINM (U1405.16 to R1432.2).
- DCLK_CRMS needs no crossing (U1405.9 and C1436.2 are both on the east side).

## The +3V3_RF feed alone
RF-A-2's tip on In4 (x 74.8-75.45, y 160-164) lies right over REF_MON's In5 lane, so no +3V3_RF via can stand in it.
The ring's inside (U810 above, the lanes below) has none either.

Nothing built, nothing applied; e12/camp is unchanged (batch + ep_ties_side + trace_u712).
