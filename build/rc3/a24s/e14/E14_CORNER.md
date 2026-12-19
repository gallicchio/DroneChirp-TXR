# E14 follow-up 1: RF-A-2's corner, an addendum to e14_siteD_in4 (b0f8bc77)

Agent 23f, 2026-12-19. Data only; no build.

**Patch:** patches/e14_siteD_in4_corner.patch, md5 0c3cb901, made by design/mkin4e.py. It applies after
e14_siteD_in4.patch; both apply in order, checked with patch -p1 on a copy of e14/pt's in4_plan_v6.json.

**The edit.** RF-A-2's inner corner at board (44.8, 67.0), page (74.8, 164.0), is filled out north-west with a
rectangle 0.40 mm wide and 0.30 mm tall:
- board x 44.40-44.80, y 66.70-67.00;
- page x 74.40-74.80, y 163.70-164.00.

The polygon's first point [44.8, 67.0] becomes [44.8, 66.7], [44.4, 66.7], [44.4, 67.0]. Nothing else in the table changes.

**Distance from RF-A-2's edge:**

| via | before | after |
|---|---|---|
| U1405.5's VPOS via, board (44.71, 67.05) | 0.050 mm inside | **0.314 mm** inside |
| C1437.1's via, board (43.80, 69.10) | 0.400 mm | 0.400 mm (unchanged) |

**Checks** (design/in4check.py on e14e, the site-D board, and on e13p):

- **No other rail's reach pad is swallowed.** On e14e the only reach pads inside the new RF-A-2 are its own: U1405.5,
  U1405.7 and C1437.1.
- **No other polygon of the table overlaps the addition.** No other net's pad has its centre inside it.
- **Outer-layer copper of other nets within 0.3 mm** (none of it is on In4):
  - U1405.6 (NC, B) at 0.175 mm;
  - R1440.1 (CLK_MON_N, F) at 0.245 mm;
  - DECL's B line at 0.254 mm.
- **In5, no lane copper under the addition:**
  - The nearest fast lane is REF_MON_P, 0.405 mm edge to edge on e14e and 0.305 mm on e13p.
  - The slow lanes TX_EN (e14e, 0.125 mm) and PPS_GPSDO (e13p, 0.225 mm) already pass under RF-A-2's west box. Slow
    lanes are not carved (railplan.lane_guard_after, the owner's rule).
- **lane_guard's GND gap round fast lanes (LANE_GAP 0.5 mm) cannot be met in full here.**
  - The via itself stands 0.39 mm (e14e) from REF_MON_P's In5 edge.
  - RF-A-2's existing strip, board x 44.8-45.755, already lies directly over REF_MON at x 45.16-45.54. v6 was cut on
    placement 6d3bda5c with lanes v11, and the lane has moved under the strip since.
  - So lane_guard already counts those cells as "already a rail's pour".
  - The addition's east part, board x 44.60-44.80 on e13p's lane position and 44.70-44.80 on e14e's, falls inside that
    0.5 mm gap. It is farther from the lane than the strip already is.
  - No smaller corner gives 0.3 mm. Board (44.80, 66.80) lies 0.27 mm from the via, so it must be inside the polygon.
