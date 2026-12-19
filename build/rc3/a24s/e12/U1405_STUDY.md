# U1405 placement study, on paper (agent 23f, 2026-12-18 23:40; the coordinator's E14 request). No builds.

Board: ept (99e16fb5). Maps: out/viamap_u1405.txt and out/viamap2_u1405.txt, from viamap.py / viamap2.py.
- Each map shows a 0.3/0.15 +3V3_RF via against all fixed copper, every layer, at 0.16 mm clearance and 0.25 mm hole
  to hole. Left out: U1405's nets, its parts (C1436, R1431, C1435, C1437, R1432, C1434, R1430) and its paddle vias.
- Legend: R = clear and on +3V3_RF In4 fill; g = clear on GND In4 fill; o = clear, no fill; . = blocked.
- Page mm. U1405 (ADL5904, B) is at (77.0, 160.75), rot 0. Its pin rows (rot 0) are listed below.

| Side | Pins (rot 0) |
|---|---|
| W, x 75.56 | 1 DCLK_IN (5 GHz, from U103's Q3 tap via C1434 / R1430 / DCLK_T) · 2 DNC · 3 VCAL · 4 DECL |
| N, y 159.31 | 5 VPOS · 6 DNC · 7 VPOS · 8 DNC |
| E, x 78.44 | 9 CRMS · 10 DET_CLK · 11 GND · 12 nc |
| S, y 162.19 | 13 nc · 14 VPOS · 15 GND · 16 VINM |

## The constraint every option meets
- DECL (pin 4) and CRMS (pin 9) are the two pins on either side of the VPOS row (5-8), and C1436 joins them. So on B, the
  loop DECL -> C1436 -> CRMS, together with the chip, always closes in that row. Rotating or shifting the chip cannot
  stop it; going round the other way would close in pins 10-16 and 1-3, including DCLK_IN.
- So the condition is not "no ring" but "a +3V3_RF via spot inside the ring, beside the VPOS row". VPOS pin 14 sits on
  the opposite row, outside the ring, and needs its own via or B path.

## Via spots round the present site (+3V3_RF fill = R)
- **North:** none. U810's pads and G1_CK/G1_CKB on F, with RX2 (In2) and OUT0 (In5) stacked within 0.09 mm, block it.
- **East:** R only at the NE corner, (81.0-81.3, 158.4-158.8) and (81.0, 159.6), 2.5 mm out. U104's lane vias
  (79.4, 160.3) and (79.9, 159.0) and OUT0's east run block the near side.
- **South:** R at (77.2-77.4, 163.0) (today pin 14's via) and (77.1, 162.8). A large R area lies at y >= 164.2
  (x 77.3-79.2, C133/C134's). GND fill at (76.1-77.1, 163.0).
- **West:** g/o only, at (74.1-74.8, 159.6-160.8). They sit between the PPS_GPSDO and REF_MON lanes, whose In4 lane
  guards leave a 0.4 mm strip, so no +3V3_RF pour fits.
- **Under the chip:** R at (77.2-78.4, 161.4-161.8). It is the paddle's own area in every orientation.

## Options, ranked
**1. Rot 180 at the same spot. The VPOS row faces south. Best for VPOS; blocked by DCLK_IN.**
- **+3V3_RF:** pins 5 and 7 go to (77.75 / 76.75, 162.19). A bar joins them to a via at (77.3, 163.0) on RF-A's fill.
  C1437 sits beside them, with its GND via on the In4 GND fill at (76.1-77.1, 163.0).
- **DECL path:** pin 4 at the E side bottom, C1436 south, CRMS from the W side bottom. The ring must pass south of the
  via, at y >= 163.4, where C134.1 (78.2, 163.52) stands. C133/C134 are U104's planned supply caps (placement.py
  2277): they move, or the ring does not close.
- **Pin 14 (north, via-dead):** a 4-5 mm B track east, between U104's lane vias at y 159.65, to the NE R spot.
- **R1432 (VINM, 10k to +3V3_RF):** can stand north between pins 14 and 16 and take its +3V3_RF from pin 14 locally.
- **DET_CLK:** goes to the W side, via at (74.7, 160.4-160.8).
- **DCLK_IN (5 GHz input):** pin 1 goes to the E side top (78.44, 160.0). Its chain (C1434, R1430, DCLK_T's planned
  via at R1430.1, revb_plan.clocks) is south-west, so the input grows by about 5 mm round the chip. Or the chain moves
  east, where U104's lane via (79.4, 160.3) leaves 0.125 mm and the track needs 0.16. The east escape also crosses
  pin 14's feed.
- **REF_MON:** untouched.
- **Verdict:** VPOS is fixed; the 5 GHz input path, C133/C134 and revb_plan's Q3 tap entries all need rework.

**2. Rot with the VPOS row facing west.**
- **+3V3_RF:** no fill. The W spots are GND fill in the 0.4 mm strip between two lane guards. A +3V3_RF pour there
  needs a lane change. Fails.
- **What it gets right:** DCLK_IN comes out on the S row, east end, with C1434 just south. Short, and the best of the
  four for the RF input. DECL goes to the S row, west end; CRMS to the N row, west end; the ring is round the W side.

**3. Rot with the VPOS row facing east.**
- The only R spot (NE corner) is outside any ring DECL can draw. Starting from the N row's east end, DECL meets G1_VT's
  C via (78.0, 158.25) and the gap between GND via (79.25, 158.78) and U104's via (79.9, 159.0), which is 0.24 mm where
  0.52 is needed. Fails.

**4. Shifts.**
- **East:** to bring the N row under the NE R spot needs about 3.5 mm. The chip and paddle then land on U104's lane vias.
  Fails.
- **West:** the paddle vias land on REF_MON. That is a lane move. Fails.
- **South, 3 mm or more** (N row under the R area at 161.4-161.8): it lands on C133/C134 and the RF spine's B hop.
  Same rework as option 1, plus more. Fails.
- **North:** into U810's via-dead area. Fails.

**5. C1437 to the bar's side of G1_VT's links** (rot 90 at about (77.05, 157.3), between the legs at x 76.2 / 77.9).
- C1437.1 joins pins 5/7, so 3 pieces become 2. But there is still no feed.
- C1437.2's GND sits in a via-dead B pocket, which makes a new GND piece. Fails (c).
- It is worth keeping only as part of option 1, where C1437 goes south with the VPOS row anyway.

## Recommendation
- No --planned build now. The best option (1) fails on paper on its 5 GHz DCLK_IN/DCLK_T path, and needs placement for
  about 7 parts (U1405, C1436, R1431, C1435, C1437, R1432, C133/C134) plus revb_plan's Q3-tap entries. A plan build
  would mostly measure that rework, not the idea.
- For E14 I'd first run a site search: the whole U1405 group moved off the stacked lanes (REF_MON / OUT0 / RX2) and out
  from under U810/U104, to a spot with a +3V3_RF via spot on the VPOS side, keeping DCLK_T's tap short.
- viamap.py can scan a board-wide window for that. Option 1 stays as the fall-back if no site turns up.
