"""RC3's supply plan (Pod layout agent 10, 2026-12-01; docs/RC3_PLAN.md D3, D4 and section 5, step 3): the rows of
planned supply copper that gen/routes.revb_copper lays before any signal when gen/rev.RC3 is set.  Board mm.

Each row gives items in revb_copper's form:
  ("zone", NET, LAYER, [points])     a pour, priority 3, pads of its net joined solidly, islands removed, other nets'
                                      vias kept out of it (routing.zone block_vias=True)
  ("via", NET, (x, y))               a through via, refused (and listed) if another net's copper is too close
  ("line", NET, LAYER, [points], W)  a track
LAYER is the router's: 0 F.Cu, 1 In2.Cu, 2 B.Cu, 3 In3.Cu.  NET is the short name; a row that names its net by a pad
(netof(ref, pin)) follows the netlist revision (a pass device's tab is "Net-(Q501-C)" on a BCP56 and the drain's
name on its RC3 MOSFET).  A row whose pad is not in the netlist read is skipped.

The rows:
  pours      each heater pass device's drain (tab) pour on B.Cu, 120 mm2 or more of compact copper round the tab
             (the placement rule of D3; Thermal agent T2's net-path limits: Q501 31, Q502 37, Q503 41, Q504 27 K/W,
             measured by tools/podfix/heater_tj.sh on the planned board)
  v33_trunk  +3V3 from its shunt R498 to the cold end's In2 pour (RC2.1's widened path, three vias)
  cml_feed   +2V5_CML from the shunt R496's pad 2 to the lane-1 bridge on F.Cu, 1.4 mm high, and three vias into the
             In2 piece (gen/routes.py's RC3 block extends that piece north of the cold slot to y 22.8 for them).  On
             r1 the router had taken this stretch round by In3 and B.Cu (21 mV of the rail's 53)
"""


# audit item 17's shared rule (SIMULATION_PLAN 5; the coordinator, 2026-12-01): a trunk via (a regulator's output, a
# plane's spine, a hop, a rail track of 0.5 mm or more changing layer) at the class size 0.60/0.30, two or more a layer
# change, and 1.0 A or less a 0.30 mm drill; every other power or ground via 0.45/0.25 or more
TRUNK_VIA = (0.60, 0.30)


def _box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# the drain pours (board mm, B.Cu), each round its device's tab as placed by gen/rc3_place.HEAT (T2's layout A): the tab
# of a SOT-223 on B at turn 0 is 3.15 mm east of its centre, at turn 90 3.15 mm north
POURS = {
    # (Pod layout agent 23, 2026-12-10, placement 9f: Q501 on the thermal plateau at board (56.5, 59.1), turned 90, tab
    # north at board (56.5, 55.95), pad x 54.6-58.4, y 54.95-56.95) board x 51.6-62.4, y 46.0-59.0 (old frame y
    # 40.0-53.0): 140 mm2 drawn round the tab and over R507's pad 1 (the drain's own string end), so the copper joined to
    # the tab stays over 120 mm2 after the holes round the planned vias already inside it (rev B's G1 chain); its south
    # edge 0.45 mm short of RX1's F.Cu via pair (y 59.7 on the lane trials) and the pins (y 61.25-63.25) outside.  9e's was
    # _box(71.3, 39.0, 79.3, 55.8), tab (73.15, 47.5)
    "Q501": _box(51.6, 40.0, 62.4, 53.0),
    "Q502": _box(30.6, 128.6, 41.6, 140.6),      # tab (32.15, 134.0); 0.7 mm off the SMA slot (y 141.3); 132 mm2
    "Q503": _box(54.5, 122.0, 66.5, 133.0),      # tab (60.5, 128.35); clear of its pins (y 133.6); 132 mm2
    # Q504 at (5.5, 56.0) turned 90 (tab north, at (5.5, 52.85); pad x 3.85-7.15), so CLK_Q0's In2-to-F via pair keeps its site at
    # (9.9, 56.7) with its ground vias (RC3 lanes helper 2): a notch x 8.7-11.6, y 55.0-58.4; the pour runs north to
    # y 41.5 and west to x 3.0 so the turned tab lies inside it (T2: 17.6 K/W, fault 141.1 C; about 140 mm2); its pins
    # (y 58.2-60.2) and R290/L290 stay outside
    "Q504": [(3.0, 41.5), (12.4, 41.5), (12.4, 55.0), (8.7, 55.0), (8.7, 57.4), (3.0, 57.4)],
}
# (RC3 netlist revision 10, pod agent 24, 2026-12-11; the coordinator's ruling: Q504's pour reshaped to 120 mm2 or more
# by growing east or south) the UBLOX jack J703 (board (5.4, 51.1), 14.0 mm below J701 by the owner's torque-wrench rule;
# its legs to y 54.75 on every layer, the launch void r 2.2 on B) takes the old pour's north end, and R543 moves 2.0 mm
# east (board (13.0, 53.0)) off J703's leg.  The pour (board mm, below; the old frame is board y - 6): south of J703's
# legs (0.3 mm, round them from y 53.6: arcs of r 1.4, and round the bias's +3V3 via at (1.35, 54.35)), between its south
# legs to the void (0.3 mm), east of them round R543's drain pad (x 9.35 on) to x 14.7
# from y 50.5 and down to y 61.0 (round C280/C281, which sit in it), west to x 1.3 (the edge's ground vias at x 0.8) and
# the old south end round the tab.  (Phase 2, pod agent 24: the strip under R545's body, x 13.0-14.7 from y 47.0, is gone:
# with it the drain guard's box (gen/routes.route_power: +5V's vias and B rows kept 1.2 mm off each POURS box) reached
# y 45.8 and shut the bias's +5V via out of the band between the jacks.)  Besides, a tongue of the same net round the drain
# pin 2 (x 4.25-6.75 to y 66.6, 0.3 mm from pins 1 and 3), a zone of its own outside POURS, so that the guard's box
# keeps its south edge (the routed +5V column at x 11.4, y 66.2-67.4, on both lines' boards).  The jack's move to
# 14.0 mm (20:25) cost the north end 1.3 mm (about 10 mm2); the east part's extension down to y 61.0, x 1.3 and the
# arcs round the legs give it back: 124.1 mm2 filled on 9f's planned board with the rectangles (checks.py drain_pour),
# against the old pour's 126.1 (the routed f5: 122.9), and about 1.6 mm2 more with the arcs.  tools/rc3/
# checks.py drain_pour (the net's copper joined to the tab, 120 mm2, D3) and heater_tj on the routed board.  Applied by
# copper() when the netlist carries J703.
_R10_Q504_BOARD = [(9.35, 53.65), (9.28, 54.1), (9.0, 54.57), (8.57, 54.91), (8.13, 55.04), (7.59, 55.0), (7.25, 54.86),
                   (7.03, 54.7), (6.84, 54.5), (6.66, 54.19), (6.58, 53.92), (6.55, 53.6), (4.25, 53.6), (4.18, 54.1),
                   (3.96, 54.5), (3.63, 54.81), (3.21, 55.0), (2.85, 55.05), (2.49, 55.0), (2.15, 54.86), (1.82, 54.59),
                   (1.6, 54.81), (1.3, 54.87), (1.3, 63.4), (8.7, 63.4), (8.7, 61.0), (14.7, 61.0), (14.7, 50.5),
                   (9.35, 50.5)]
POURS_R10 = {"Q504": [(x, round(y - 6.0, 3)) for x, y in _R10_Q504_BOARD]}
# (21:30, power_vias_dc on f5) the tongue's south-west corner is cut on a line 0.65 mm from heater string 4's B.Cu row
# out of Q504.3 (HEAT4_I, SRC's and the slow table's: (3.8, 66.0) (4.2, 66.4) (4.2, 66.5) (6.5, 68.8), 0.6 mm), so the
# row stays as it was: the square tongue had met it, the rework left it out and the router took HEAT4_I round on three
# 0.45 mm vias (power_vias_dc: three new items)
_R10_TONGUE_BOARD = [(4.25, 63.35), (6.75, 63.35), (6.75, 66.6), (5.32, 66.6), (4.25, 65.53)]
POURS_R10_EXTRA = {"Q504": [(x, round(y - 6.0, 3)) for x, y in _R10_TONGUE_BOARD]}   # (old frame, 0.05 mm overlap)
# the same copper as rectangles (board mm), for tools/rc3/r10_gen.py's cut of the slow rows on B.Cu (the router keeps out
# of a block_vias pour, the plan's rows do not)
POURS_R10_BOXES = [(1.3, 53.6, 9.35, 61.0), (1.3, 61.0, 8.7, 63.4), (9.35, 50.5, 14.7, 61.0), (4.25, 63.4, 6.75, 65.3),
                   (5.5, 65.3, 6.75, 66.6)]      # (the tongue in two, clear of HEAT4_I's row by cut_box's margin)
# (pod agent 24's build helper, 2026-12-12, the coordinator's west-bulge ruling) With DRONECHIRP_BULGE_W (gen/outline.
# BULGE_W) Q504, J703, R543 and the bias's +3V3 via move W west with lane 0's block, so the pour, the tongue and their
# boxes move W west whole: every vertex, not point by point by band (the pour's east part, x 9.35-14.7 down to y 61.0,
# lies across both cuts; moved whole it keeps every arc and gap round the moved parts as drawn, stays off the corridor
# the bulge opens at x 14.7 - W to 14.7, and C280 / C281, which stay, drop out of it).  The tongue's south-west corner
# is cut again 0.65 mm from heater string 4's B.Cu row out of Q504.3 as tools/rc3/bulge_r10.py moves it (its rows to
# (4.4, 66.7) W west with Q504; from there the row runs sheared to the unmoved (6.5, 68.8)), and the tongue's second box
# ends at y 66.2 for cut_box's margin to that row.  At W 4: the pour drawn 126.8 mm2 (as before), the tongue 7.4
# (7.6 before); copper() prints both.
try:
    import outline as _O_bulge
    _BULGE_W = float(getattr(_O_bulge, "BULGE_W", 0.0))
except ImportError:
    _BULGE_W = 0.0


def _pour_area(pts):
    return abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))) / 2.0


if _BULGE_W:
    def _tongue_bulged(w):
        import math
        ax, ay = 4.4 - w, 66.7                    # HEAT4_I's row: (4.4 - w, 66.7) to (6.5, 68.8) after the move
        dx, dy = 6.5 - ax, 68.8 - ay
        nx, ny = dy / math.hypot(dx, dy), -dx / math.hypot(dx, dy)   # its normal, towards the tongue
        f0 = (5.32 - w - ax) * nx + (66.6 - ay) * ny
        x1 = math.ceil((ax + (0.65 - (66.6 - ay) * ny) / nx) * 100.0) / 100.0
        t = math.ceil((0.65 - f0) / (-nx - ny) * 100.0) / 100.0
        return [(round(4.25 - w, 3), 63.35), (round(6.75 - w, 3), 63.35), (round(6.75 - w, 3), 66.6), (x1, 66.6),
                (round(5.32 - w - t, 3), round(66.6 - t, 3)), (round(4.25 - w, 3), 65.53)]
    _R10_Q504_BOARD = [(round(x - _BULGE_W, 3), y) for x, y in _R10_Q504_BOARD]
    _R10_TONGUE_BOARD = _tongue_bulged(_BULGE_W)
    POURS_R10 = {"Q504": [(x, round(y - 6.0, 3)) for x, y in _R10_Q504_BOARD]}
    POURS_R10_EXTRA = {"Q504": [(x, round(y - 6.0, 3)) for x, y in _R10_TONGUE_BOARD]}
    POURS_R10_BOXES = [(round(x0 - _BULGE_W, 3), y0, round(x1 - _BULGE_W, 3), min(y1, 66.2) if x0 == 5.5 else y1)
                       for x0, y0, x1, y1 in POURS_R10_BOXES]
# (placement 9f, agent 23: Q501 on the thermal plateau at board (56.5, 59.1), turned 90, tab north; the pour board
# x 51.6-62.4, y 46.0-59.0) revision 10 is drawn on it on both lines (the coordinator, 2026-12-11): copper() takes it
# whenever Q501's tab stands there, so a 9e board given 9f's Q501 row gets 9f's pour
POUR_Q501_9F = _box(51.6, 40.0, 62.4, 53.0)
# (pod agent 24, 2026-12-16; the coordinator's ruling, for agent 23's direct PPS_3V3 east link) DRONECHIRP_Q501D_TRIM=1: the
# pour's east edge pulled back from x 62.4 to 62.2 over board y 51.3-52.9 (old frame 45.3-46.9; 0.32 mm2 of the 140.4
# drawn), so PPS_3V3's via at board (62.7, 52.1), beside the +3V3 box rail's In3 run at x 63.19, clears the pour's via
# ban.  Unset: the box as before
POUR_Q501_9F_TRIM = [(51.6, 40.0), (62.4, 40.0), (62.4, 45.3), (62.2, 45.3), (62.2, 46.9), (62.4, 46.9), (62.4, 53.0),
                     (51.6, 53.0)]


def q501_at_9f(pin):
    """True if Q501 stands at placement 9f's site (its tab pin west of x 65, old frame)."""
    try:
        return pin("Q501", "2")[0] < 65.0
    except KeyError:
        return False


# the heater bus (rc3_4's high-side switches; Pod layout agent 11, 2026-12-01): the router could not lay it at 1.0-0.6 mm
# (r4: +5V in pieces; its 1.0 mm In3 trunk dropped 70 mV and U516's 0.15 mm pin necks failed IPC-2152), so it is planned
# copper, placed for tools/rc3/placement_rc3_6a.json (U516 at (38.75, 34.99) on F, U517 at (42.05, 41.09) on B):
#   +5V       R497's pad 2 (1.5 A for the three 5 V strings) by F.Cu to two trunk vias beside J1, In3 down the router's
#             own r4 path (clear of TX0/TX1's escapes, across the centre bridge), three trunk vias into an F.Cu
#             pour on U516's VIN pins 1-2 and C538.  VBIAS (pin 4) has its own via down to the trunk, so that
#   HEAT_EN   can leave pin 3 (boxed in by VIN and VBIAS) southwards to a via, and on B.Cu north to U517's pin 3
#   +5V_HEAT  U516's VOUT pins 7-8 in an F.Cu pour with two trunk vias straight into R522's pad 2 (string 2's top) on B;
#             strings 3 and 4 (R533, R547: 0.5 A each) are the router's, from that pad
#   +3V3_HEAT NT401's pad 2 at J1.40 (0.75 A, the 3.3 V string's own path; it shares no copper with +3V3) by B.Cu and In3,
#             two trunk vias at each change, into a B.Cu pour on U517's VIN pins 1-2 and C540
#   +3V3_HTR  U517's VOUT pins 7-8 to R511's pad 2 (string 1's top) as a B.Cu pour
# Widths: 1.0 mm outer and 1.2-1.8 mm on In3 (0.5 oz) at 1.5 A, IPC-2152 10 C (dc.py: 1.0 mm In3 is 10 C at 1.38 A).
HEAT_SITE = {("U516", "1"): (38.0, 35.94), ("U517", "1"): (41.3, 40.14), ("R497", "2"): (35.46, 2.6),
             ("NT401", "2"): (47.75, 2.42)}


def heater_bus(pin, netof, strict=True):
    if netof("U516", "1") != "+5V" or netof("U517", "1") != "+3V3_HEAT":       # (netlists before rc3_4)
        return []
    for k, xy in HEAT_SITE.items():
        try:
            p = pin(*k)
        except KeyError:                    # not placed yet: gen/placement.py takes these rows as keep-outs before its
            continue                        # NEAR pass puts U516 and U517 at the sites drawn for
        if strict and (abs(p[0] - xy[0]) > 0.02 or abs(p[1] - xy[1]) > 0.02):      # (the placer: NEAR moves them)
            print("rc3_supply: the heater bus is drawn for placement 6a and %s.%s is at (%.2f, %.2f): not laid" % (k + p))
            return []
    V = (0.45, 0.25)
    cu = [("line", "+5V", 0, [(35.46, 2.9), (35.2, 3.4), (34.2, 4.9), (33.85, 5.45)], 1.0),
          ("line", "+5V", 0, [(34.2, 4.9), (34.5, 5.45)], 1.0),
          ("via", "+5V", (33.85, 5.45), TRUNK_VIA), ("via", "+5V", (34.5, 5.45), TRUNK_VIA),
          ("line", "+5V", 3, [(33.85, 5.45), (34.5, 5.45)], 1.2),
          ("line", "+5V", 3, [(34.2, 5.45), (33.4, 7.2)], 1.2),
          ("line", "+5V", 3, [(33.4, 7.2), (32.6, 10.6), (29.7, 13.5), (29.7, 20.6), (29.4, 21.0), (35.9, 27.5)], 1.8),
          ("line", "+5V", 3, [(35.9, 27.5), (36.3, 27.9), (36.3, 36.35)], 1.2),
          ("line", "+5V", 3, [(36.3, 36.35), (37.05, 36.35), (37.05, 37.05), (36.6, 37.6), (36.3, 36.35)], 1.0),
          ("via", "+5V", (37.05, 36.35), TRUNK_VIA), ("via", "+5V", (37.05, 37.05), TRUNK_VIA),
          ("via", "+5V", (36.6, 37.6), TRUNK_VIA),
          ("zone", "+5V", 0, _box(36.3, 35.64, 38.72, 37.95)), ("zone", "+5V", 0, _box(36.9, 37.95, 38.85, 39.3)),
          ("line", "+5V", 0, [(39.5, 35.94), (39.5, 36.4), (39.6, 36.8)], 0.25), ("via", "+5V", (39.6, 36.8), V),
          ("line", "+5V", 3, [(39.6, 36.8), (37.05, 36.8)], 0.4),
          ("line", "HEAT_EN", 0, [(39.0, 35.94), (39.0, 37.6), (39.2, 38.0)], 0.15), ("via", "HEAT_EN", (39.2, 38.0), V),
          ("line", "HEAT_EN", 2, [(39.2, 38.0), (40.0, 37.05), (42.05, 37.05), (42.05, 38.9), (42.3, 39.5), (42.3, 40.14)],
           0.15),
          ("zone", "+5V_HEAT", 0, _box(37.4, 32.8, 38.72, 34.34)),
          ("via", "+5V_HEAT", (37.75, 33.2), TRUNK_VIA), ("via", "+5V_HEAT", (38.45, 33.2), TRUNK_VIA),
          ("line", "+3V3_HEAT", 2, [(47.75, 2.42), (49.4, 4.07), (49.4, 5.4), (52.2, 8.2), (52.2, 12.2), (50.2, 14.2),
                                    (50.2, 14.8), (48.6, 16.4), (47.5, 16.4), (47.1, 16.8), (47.1, 18.7), (47.8, 19.1)], 0.8),
          ("via", "+3V3_HEAT", (47.1, 18.7), TRUNK_VIA), ("via", "+3V3_HEAT", (47.8, 19.1), TRUNK_VIA),
          # (Pod layout agent 17, 2026-12-09) the In3 run's last leg goes down x 41.6 and then west into the trunk vias,
          # not diagonally to (40.65, 38.35): the diagonal lay under R553.1 (THERM_N's pull-up, on F) and banned every
          # via spot in its pocket, so THERM_N was walled in at R553.1 in every c10 and c12 seed (agent 16's trial p1).
          # 0.56 mm longer; the via spot (40.55, 38.15) (grown frame (40.55, 44.15)) is now 0.9 mm from its centre line
          ("line", "+3V3_HEAT", 3, [(47.8, 19.1), (47.3, 19.6), (47.3, 24.5), (43.1, 28.7), (43.1, 35.9), (41.6, 37.4),
                                    (41.6, 39.05), (40.65, 39.05), (40.65, 39.75)], 1.0),
          ("line", "+3V3_HEAT", 3, [(47.1, 18.7), (47.3, 19.1)], 1.0),
          ("via", "+3V3_HEAT", (40.65, 39.05), TRUNK_VIA), ("via", "+3V3_HEAT", (40.65, 39.75), TRUNK_VIA),
          ("zone", "+3V3_HEAT", 2, _box(40.35, 38.55, 41.95, 40.44)),
          ("zone", "+3V3_HTR", 2, _box(40.0, 41.6, 41.95, 42.5)),
          # +3V3_SZG: J1.40 to FB401 (the +3V3 rail's 0.69 A; r5's router took In2 at 0.2 mm, IPC-2152 16 C), leaving J1.40's
          # pad on its own side so NT401's copper meets it only at the pad (checks.py heat33_path)
          ("line", "+3V3_SZG", 2, [(46.75, 3.92), (47.3, 4.15), (47.1, 4.85)], 0.4),
          ("via", "+3V3_SZG", (47.3, 4.15), TRUNK_VIA), ("via", "+3V3_SZG", (47.1, 4.85), TRUNK_VIA),
          ("line", "+3V3_SZG", 1, [(47.1, 4.85), (47.3, 4.15), (49.0, 3.7), (51.45, 3.7)], 0.6),
          ("line", "+3V3_SZG", 1, [(51.45, 3.35), (51.45, 4.0)], 0.6),
          ("via", "+3V3_SZG", (51.45, 3.35), TRUNK_VIA), ("via", "+3V3_SZG", (51.45, 4.0), TRUNK_VIA),
          ("line", "+3V3_SZG", 0, [(51.45, 4.0), (51.45, 3.35), (50.9, 2.8)], 0.6)]
    # (Pod layout agent 17, 2026-12-09) THERM_N's escape from R553.1 (its pull-up, on F between U516's pins, the +5V_HEAT
    # pour and HEAT_EN's via): a via 1.1 mm south of the pad, laid here before the fan-outs. With +3V3_HEAT's In3 leg
    # moved off it (above), C540.2's ground fan-out took the freed spot first in trial a17_r1, and THERM_N stayed walled
    # in at R553.1 (every c10 and c12 seed)
    try:
        r553 = pin("R553", "1") if netof("R553", "1") == "THERM_N" else None
    except KeyError:
        r553 = None
    if r553:
        # (Pod layout agent 19, 2026-12-09) the via moved south-west to (39.85, 38.5) old frame, by where THERM_N's
        # planned In3 trunk (gen/rc3_slow.json) turns (at (39.9, 38.6) it stood 0.15 mm from +3V3_HEAT's 1 mm In3 leg), and the F.Cu line goes round the east of (40.6, 38.05): that spot
        # becomes C540.2's ground via (GND_ISLAND_VIAS), the only one its pad can have (HEAT_EN's B row boxes it in on
        # B, the +5V_HEAT track is over it and +3V3_HEAT's trunk under it).  Clearances by hand (0.15 mm rule):
        # +5V_HEAT's 1 mm F track 0.165, the ground via 0.16, +3V3_HEAT's (40.65, 39.05) via 0.165, R553.1's pad corner
        cu += [("line", "THERM_N", 0, [r553, (41.06, 37.32), (41.06, 38.35), (40.9, 38.51), (40.3, 38.51), (40.1, 38.6),
                                       (39.85, 38.5)], 0.15), ("via", "THERM_N", (39.85, 38.5), V)]
    # (Pod layout agent 18, 2026-12-09) HEAT_EN's escape from R553.2 (the pull-up's other pad, boxed in on F by U516.4's
    # +5V, THERM_N's R553.1 and the +5V_HEAT pour): F.Cu down x 40.1 between the +5V via (0.2 mm) and R553.1 (0.255 mm)
    # to a via at (40.1, 37.5) old frame, then B.Cu onto the planned HEAT_EN line at (40.0, 37.05): the way c12's router
    # took (its via at (40.1, 37.5)), which THERM_N's escape and U516.4's fan-out via (now not laid: routes.FAN_HAS_VIA)
    # had walled in every c13 seed (agent 17's trial p4).  Clearances by hand: THERM_N's via 0.29 mm, its line 0.25 mm
    try:
        r553e = pin("R553", "2") if netof("R553", "2") == "HEAT_EN" else None
    except KeyError:
        r553e = None
    if r553 and r553e:
        cu += [("line", "HEAT_EN", 0, [r553e, (40.1, 36.5), (40.1, 37.5)], 0.15), ("via", "HEAT_EN", (40.1, 37.5), V),
               ("line", "HEAT_EN", 2, [(40.1, 37.5), (40.0, 37.05)], 0.15)]
    # (agent 17) TX_EN_3V3's escape from U202.1 (the flip-flop A's enable, between L286's pads and the INJ0_P row): F.Cu
    # north to a via at (20.2, 58.9) old frame, as trial a17_r8's router laid it. Routed after the rails (r7) its pocket
    # had lost every via spot to +3V3_RF's In2 run; routed before them (r8) its 64 items walled +3V3_RF, +5V and HEAT2_I
    try:
        u202 = pin("U202", "1") if netof("U202", "1") == "TX_EN_3V3" else None
    except KeyError:
        u202 = None
    if u202:
        cu += [("line", "TX_EN_3V3", 0, [u202, (21.1, u202[1]), (21.1, 59.1), (20.9, 58.9), (20.2, 58.9)], 0.15),
               ("via", "TX_EN_3V3", (20.2, 58.9), V)]
    # (pod agent 24, 2026-12-16, the coordinator's ask after fr5h: no standing refusal under the 0-refused bar)
    # +3V3_HEAT's B -> In3 twin via at (47.1, 18.7) has been refused on every placement-10 board ("C413.2 GND": U404's
    # NR/SS capacitor, on F at (47.97, 17.3) since placement 10), leaving (47.8, 19.1) lone at 0.75 A.  No spot within
    # 1.5 mm of (47.8, 19.1) keeps 0.15 mm from P2C_CLK's B lane (y 19.82), C413.2 / U404.6 and +5V_SZG's planned via
    # but where C413.2's own router fan-out to (46.4, 19.3) runs.  DRONECHIRP_HEAT33_VIA=resite: the twin at
    # (46.85, 18.9) (0.97 mm from its partner; 0.45 mm from C413.2 and U404.6, 0.43 from P2C_CLK_N) on a B stub from
    # (47.1, 18.7) and an In3 stub to the trunk's corner (47.3, 19.6), and C413.2 its own GND via in its pad (0.45/0.25,
    # 0.25 mm from +3V3_HEAT's B line) so that the fan-out is not needed.  =drop: the refused via and its In3 stub left
    # out (the board as laid since placement 10, less a 0.45 mm dead In3 stub).
    import os
    h33 = os.environ.get("DRONECHIRP_HEAT33_VIA", "")
    if h33 in ("drop", "resite") and ("via", "+3V3_HEAT", (47.1, 18.7), TRUNK_VIA) in cu:
        cu = [r for r in cu if r not in (("via", "+3V3_HEAT", (47.1, 18.7), TRUNK_VIA),
                                         ("line", "+3V3_HEAT", 3, [(47.1, 18.7), (47.3, 19.1)], 1.0))]
        if h33 == "resite":
            cu += [("line", "+3V3_HEAT", 2, [(47.1, 18.7), (46.85, 18.9)], 0.8),
                   ("via", "+3V3_HEAT", (46.85, 18.9), TRUNK_VIA),
                   ("line", "+3V3_HEAT", 3, [(46.85, 18.9), (47.3, 19.6)], 1.0)]
            try:
                c413 = pin("C413", "2") if netof("C413", "2") == "GND" else None
            except KeyError:
                c413 = None
            if c413 and abs(c413[0] - 47.97) < 0.02 and abs(c413[1] - 18.075) < 0.02:
                cu.append(("via", "GND", (c413[0], c413[1]), V))
            else:
                print("rc3_supply: DRONECHIRP_HEAT33_VIA=resite: C413.2 not GND at (47.97, 18.075): no via in its pad")
    return cu


# +2V8_GNSS (the coordinator: every rail planned copper): the eight LNA feeds' network as r5's router laid it on placement
# 6b (build/rc3/runs/r5; the copy in build/pi/pod_rc3_r5.json), frozen here as rows, plus the link r5 left out: from the
# shunt R901's +2V8_GNSS pad and C903 east by F.Cu to a via, In3 to FB801's via (r4's own path).  40 mA in all.
GNSS_RAIL = [
    ("line", "+2V8_GNSS", 0, [(47.00, 38.89), (47.00, 39.65)], 0.20),
    ("line", "+2V8_GNSS", 0, [(55.20, 44.31), (55.20, 43.55)], 0.20),
    ("line", "+2V8_GNSS", 0, [(53.60, 38.89), (53.60, 39.65)], 0.20),
    ("line", "+2V8_GNSS", 0, [(33.00, 32.71), (33.00, 31.95)], 0.20),
    ("line", "+2V8_GNSS", 0, [(30.40, 50.49), (30.40, 51.25)], 0.20),
    ("line", "+2V8_GNSS", 0, [(24.80, 50.49), (24.80, 51.25)], 0.20),
    ("line", "+2V8_GNSS", 0, [(26.40, 32.71), (26.40, 31.95)], 0.20),
    ("line", "+2V8_GNSS", 0, [(40.90, 41.40), (41.60, 41.40)], 0.20),
    ("line", "+2V8_GNSS", 0, [(49.60, 44.31), (49.60, 43.55)], 0.20),
    ("line", "+2V8_GNSS", 2, [(24.90, 51.10), (24.90, 47.40)], 0.20),
    ("line", "+2V8_GNSS", 2, [(19.38, 17.98), (18.20, 17.70)], 0.15),
    ("line", "+2V8_GNSS", 2, [(20.14, 17.98), (19.38, 17.98)], 0.15),
    ("line", "+2V8_GNSS", 2, [(40.90, 29.60), (40.40, 30.10)], 0.20),
    ("line", "+2V8_GNSS", 2, [(35.30, 31.70), (34.90, 32.10)], 0.20),
    ("line", "+2V8_GNSS", 2, [(39.70, 30.30), (38.30, 31.70)], 0.20),
    ("line", "+2V8_GNSS", 2, [(25.90, 32.50), (26.30, 32.10)], 0.20),
    ("line", "+2V8_GNSS", 2, [(34.90, 32.10), (33.10, 32.10)], 0.20),
    ("line", "+2V8_GNSS", 2, [(46.90, 39.50), (46.90, 36.30)], 0.20),
    ("line", "+2V8_GNSS", 2, [(42.80, 32.20), (42.80, 27.70)], 0.20),
    ("line", "+2V8_GNSS", 2, [(38.30, 31.70), (35.30, 31.70)], 0.20),
    ("line", "+2V8_GNSS", 2, [(46.90, 36.30), (42.80, 32.20)], 0.20),
    ("line", "+2V8_GNSS", 2, [(24.90, 47.40), (25.90, 46.40)], 0.20),
    ("line", "+2V8_GNSS", 2, [(25.90, 46.40), (25.90, 32.50)], 0.20),
    ("line", "+2V8_GNSS", 1, [(16.00, 29.40), (23.70, 29.40)], 0.20),
    ("line", "+2V8_GNSS", 1, [(32.80, 31.90), (26.60, 31.90)], 0.20),
    ("line", "+2V8_GNSS", 1, [(49.80, 43.50), (55.00, 43.50)], 0.20),
    ("line", "+2V8_GNSS", 1, [(30.20, 51.30), (25.00, 51.30)], 0.20),
    ("line", "+2V8_GNSS", 1, [(53.50, 39.80), (53.50, 43.50)], 0.20),
    ("line", "+2V8_GNSS", 1, [(23.70, 29.40), (26.20, 31.90)], 0.20),
    ("line", "+2V8_GNSS", 1, [(47.20, 39.70), (53.40, 39.70)], 0.20),
    ("line", "+2V8_GNSS", 3, [(42.80, 27.70), (40.90, 29.60)], 0.20),
    ("line", "+2V8_GNSS", 3, [(12.60, 22.40), (12.60, 24.60)], 0.20),
    ("line", "+2V8_GNSS", 3, [(17.20, 17.80), (12.60, 22.40)], 0.20),
    ("line", "+2V8_GNSS", 3, [(12.20, 25.00), (12.20, 25.60)], 0.20),
    ("line", "+2V8_GNSS", 3, [(12.60, 24.60), (12.20, 25.00)], 0.20),
    ("line", "+2V8_GNSS", 3, [(12.20, 25.60), (16.00, 29.40)], 0.20),
    ("line", "+2V8_GNSS", 3, [(18.00, 17.80), (17.20, 17.80)], 0.20),
    ("via", "+2V8_GNSS", (16.00, 29.40), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (53.60, 39.65), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (18.20, 17.70), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (24.80, 51.25), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (30.40, 51.25), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (55.20, 43.55), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (33.00, 31.95), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (26.40, 31.95), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (42.80, 27.70), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (40.90, 29.60), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (49.60, 43.55), (0.45, 0.25)),
    ("via", "+2V8_GNSS", (47.00, 39.65), (0.45, 0.25)),
]
GNSS_LINK = [("line", "+2V8_GNSS", 0, [(42.9, 41.6), (43.3, 41.6)], 0.3), ("via", "+2V8_GNSS", (43.3, 41.6), (0.45, 0.25)),
             ("line", "+2V8_GNSS", 3, [(43.3, 41.6), (44.9, 41.6), (46.8, 39.7), (47.0, 39.65)], 0.3)]


def kelvin(pin, netof):
    """(the coordinator, 2026-12-01) each +2V5_CML Kelvin tap from its flip-flop's pin 12 alone: a 0.45/0.25 via in pin 12's
    pad (filled and capped), 0.08 mm east of the pad's centre so it clears pin 11 by 0.23 mm (pin 13 sits on the next
    side), straight down into the tap resistor's pad on B (R295, R395: NEAR put each under its pin); an antipad in the
    In2 +2V5_CML plane so the via joins nothing else, and gen/routes.py gives the resistors no rail via of their own."""
    import math
    cu = []
    for u, r in (("U201", "R295"), ("U301", "R395")):
        if netof(r, "1") != "+2V5_CML":
            continue
        try:
            x, y = pin(u, "12")
        except KeyError:
            continue
        v = (round(x + 0.08, 3), round(y + 0.04, 3))
        cu.append(("via", "+2V5_CML", v, (0.45, 0.25)))
        cu.append(("keepout", 1, [(v[0] + 0.55 * math.cos(2 * math.pi * k / 16), v[1] + 0.55 * math.sin(2 * math.pi * k / 16))
                                  for k in range(16)]))
    return cu


def sns_escape(pin, netof):
    """(Pod layout agent 12, 2026-12-02) +2V5_CML's remote sense leaves U406's pin 8 (SNS) by a planned stub east to a
    via 0.97 mm out, and on B back to C480's SNS pad (C480, SNS to OUT, stands under the pin).  Pin 8 sits between NR/SS
    (pin 7) and OUT (pin 9), C480 under it on B and the exposed pad behind it, so the router found no via spot: SNS_CML in
    pieces in every seed of campaign c1."""
    if netof("U406", "8") != "SNS_CML" or netof("C480", "2") != "SNS_CML":
        return []
    try:
        x8, y8 = pin("U406", "8")
        xc, yc = pin("C480", "2")
    except KeyError:
        return []
    # (r8: a via straight out at (61.25, 17.0), with NR/SS's via moved east, took the spot where ISNS_CML drops to reach
    # U410.2 (the telemetry's IN-, on B, whose only way out is west): ISNS_CML in pieces.  So the via goes up-right,
    # 0.55 mm toward pin 9's row, and NR/SS keeps its own via where RC2.1 had it)
    k = (round(x8 + 0.57, 3), y8)
    v = (round(x8 + 1.02, 3), round(y8 - 0.55, 3))
    return [("line", "SNS_CML", 0, [(x8, y8), k, v], 0.2), ("via", "SNS_CML", v, (0.45, 0.25)),
            ("line", "SNS_CML", 2, [v, (xc, yc)], 0.2)]


def mux_supply(pin, netof):
    """(Pod layout agent 12, 2026-12-02) U811's VDD pin 6 to its own capacitor C832 on F.Cu, laid before anything else
    can pass between them (RX1's lane, CLK_Q2's In2 run under the pin row: +3V3 in pieces at U811.6 in every c1 seed)."""
    if netof("U811", "6") != "+3V3" or netof("C832", "1") != "+3V3":
        return []
    try:
        return [("line", "+3V3", 0, [pin("U811", "6"), pin("C832", "1")], 0.25)]
    except KeyError:
        return []


# (Pod layout agent 18, 2026-12-09) ground pads the plan gave no via and that KiCad's DRC found apart from the main GND
# on every c13 and c14 seed (the router walled them in): a planned ground via beside each, joined by a 0.25 mm track on
# the pad's layer, at the spot found free on plan test pb8's board (0.2 mm from every other net on every layer, the
# join 0.2 mm clear on its layer): (ref, pin, dx, dy) from the pad's centre, mm.  R202.2 (F) and C281.2 (B, under it)
# share one via.  C440.2, C540.2 and C132.1 have no spot within 2.6 mm on pb8 (planned rows round them): plan g7's.
GND_PAD_VIAS = (("R202", "2", 0.25, -0.433), ("C281", "2", None, None), ("C837", "2", -0.25, -0.433))
# (J802.2 left out: the MMCX's legs are all pad 2, pin() names one of them, and pb9's via landed by U810.14/15 and was
# refused; its legs are stitch_rc3.py's "tp" step's and gnd_islands.py's)


def gnd_pad_vias(pin, netof):
    cu, last = [], None
    for ref, num, dx, dy in GND_PAD_VIAS:
        if netof(ref, num) != "GND":
            continue
        try:
            x, y = pin(ref, num)
        except KeyError:
            continue
        if dx is None:                      # joins the via laid for the pad before it (stacked on the other face)
            if last is None:
                continue
            v, L0 = last
            cu.append(("line", "GND", 2 if L0 == 0 else 0, [(round(x, 3), round(y, 3)), v], 0.25))
            continue
        v = (round(x + dx, 3), round(y + dy, 3))
        L = 0 if ref.startswith(("R202", "C837")) else 2         # the pad's face: R202 and C837 on F
        cu += [("via", "GND", v, (0.45, 0.25)), ("line", "GND", L, [(round(x, 3), round(y, 3)), v], 0.25)]
        last = (v, L)
    return cu


def pad_vias(pin, netof):
    """(Pod layout agent 12, 2026-12-02) a via in the pad (filled and capped, the 6-layer default; listed for the order)
    for two pins every c1 seed left shut in, with no via spot outside their pads on any layer:
      - REF_SQIN_N at U101.4 (the squarer is DNP: its pad is a land only), between REF_SQIN's line and pin 5;
      - F9PB_SCL_C at D907.1 (the GNSS B connector's ESD diode), among the +3V3_RF and ground vias round J902.
    Each at the pad's centre across and on its outer half along (0.225 mm or more from the neighbouring pads)."""
    cu = []
    for ref, num, net, dy in (("U101", "4", "REF_SQIN_N", 0.25), ("D907", "1", "F9PB_SCL_C", 0.0),
                              # (agent 12, trial f5 on 8f) SQ_P at C153.1: shut in on F.Cu between C103 (and its
                              # +3V3_RF line north), the ground-via row 0.7 mm south and C153.2; R143.2's B.Cu line meets it
                              ("C153", "1", "SQ_P", 0.0)):
        if netof(ref, num) != net:
            continue
        try:
            x, y = pin(ref, num)
        except KeyError:
            continue
        cu.append(("via", net, (round(x, 3), round(y + dy, 3)), (0.45, 0.25)))
    # (Pod layout agent 15, 2026-12-08; the coordinator's phase A, step 2) the pins agent 14 found with every via spot
    # outside the pad banned (t3b on e1, and rt10's "ROW VIA REFUSED: R540.2"): a via in the pad, on the pad's outer
    # half along its axis (away from its partner pad or the chip body), filled and capped.  Each (ref, pin, net, dx, dy)
    # from the pad's centre, in board mm; the pad's own width across keeps the ring inside it or 0.25 mm or more from
    # the next pin (SC-70's 0.35 mm pads: 0.05 mm over each side, 0.25 mm from pins 2 and 4)
    for ref, num, net, dx, dy in (("R540", "2", "Net-(Q504-G)", 0.0, -0.12),     # 0402 turned 90: outer half is north
                                  ("U403", "3", "S_PPS", -0.25, 0.0),           # SC-70-6 pin 3: outer end, west
                                  ("R920", "2", "F9PB_SCL_C", 0.1, 0.0),        # 0402: outer half, east
                                  ("U906", "2", "F9PB_SCL_C", -0.4, 0.0),       # VSSOP-8 pin 2 (B.Cu): outer end, west
                                  # (C725.1, INJ0_P: dropped, p1: INJ0_P is a whole planned row on rt10, and the
                                  # via refused G0_INJP's planned In3 row)
                                  # (agent 16: a via in U810.5's pad for G1_VT, tried in r4/r5, left CLK_Q2's lane with
                                  # no centreline at all; G1_VT's via is the zone pass's instead, after the lanes, with
                                  # CLK_Q2 kept out of that corner by its "close" box in gen/rc3_lanes.json)
                                  ("R910", "2", "S_F9PA_SDA", -0.1, 0.0),       # 0402 on B.Cu: outer half, west
                                  # (agent 17, placement 9e) C442 (U417's AVDD/DVDD 100 nF) stands on F over U417's pins
                                  # 10 and 11 (both +3V3_RF, on B): its +3V3_RF pad's via lands between them (trial
                                  # a17_r10: walled in at C442.1, every via spot beside it banned by U417's pads)
                                  ("C442", "1", "+3V3_RF", 0.02, 0.0)):
        if netof(ref, num) != net or "%s.%s" % (ref, num) in PAD_VIA_SKIP:
            continue
        if ref in ("U906", "R910") and not __import__("outline").COLD_GROW:
            continue          # (p1: on placement 8f both lie under another part's pad on F: R413.1 and C418.2)
        try:
            x, y = pin(ref, num)
        except KeyError:
            continue
        cu.append(("via", net, (round(x + dx, 3), round(y + dy, 3)), (0.45, 0.25)))
    return cu


# (agent 15) DRONECHIRP_PAD_VIA_SKIP=REF.PIN,...: those of pad_vias' agent-15 vias left out (a trial without them)
PAD_VIA_SKIP = set(__import__("os").environ.get("DRONECHIRP_PAD_VIA_SKIP", "").split(","))


# (Pod layout agent 12, 2026-12-02) +5V_SZG, J1.2 to U404's and U405's inputs (list N8: the two LDOs fed ahead of the
# fuse), frozen from the router's own route on the planned board (build/rc3/runs/d2, placement 8b, a trial with the
# plan alone: whole, 0.3 mm, gen/routes.PWR5_W): in campaign c1 the signals' first pass shut C414's end in, and +5V_SZG
# was left in pieces in all 8 seeds.  Drawn for placements 8b/8c (C411 and C414 where those put them).
SZG_RAIL = [
    ("line", "+5V_SZG", 2, [(32.7, 5.5), (32.7, 4.5)], 0.3),
    # (agent 12, trial f6 on 8f) east along under J1's odd row and down x 42, no longer through the mouth of REFCLK's
    # rev B escape, where S_RX_SEL's and S_REF_MON's pin vias (gen/routes.PIN_VIAS_RC3) now stand
    ("line", "+5V_SZG", 1, [(32.7, 5.5), (38.0, 10.8), (41.3, 10.8), (42.0, 11.5), (42.0, 15.9)], 0.3)
    if not __import__("os").environ.get("DRONECHIRP_SZG_UNDER_J1", "1") == "1" else     # (agent 16: RC3's default)
    # (Pod layout agent 15, 2026-12-08, phase B) In2 under J1 between its two pin rows, east to x 47 and down x 47.8 to
    # the run along y 16: the old run's diagonal and its x 42 leg took every via spot south of J1's lower row east of
    # pin 17, where the pins 21-31 need their dogbones
    ("line", "+5V_SZG", 1, [(32.7, 5.5), (33.5, 6.3), (47.0, 6.3), (47.8, 7.1), (47.8, 15.9), (47.8, 16.0)], 0.3),
    ("via", "+5V_SZG", (32.7, 5.5), (0.45, 0.25)),
    ("via", "+5V_SZG", (42.0, 15.9), (0.45, 0.25)),
    ("line", "+5V_SZG", 2, [(41.5, 15.9), (42.0, 15.9)], 0.3),
    ("line", "+5V_SZG", 0, [(42.0, 15.9), (43.1, 15.9)], 0.3),
    ("line", "+5V_SZG", 0, [(43.2, 16.0), (43.2, 16.5)], 0.3),
    ("line", "+5V_SZG", 0, [(43.2, 17.0), (43.2, 16.6)], 0.3),
    # (agent 17) along y 15.9, not 16.0, so U404's exposed pad takes its ground vias from y 16.4 down (checks.py ep_vias)
    ("line", "+5V_SZG", 1, [(42.0, 15.9), (48.8, 15.9), (49.7, 16.8)], 0.3),
    ("via", "+5V_SZG", (49.7, 16.8), (0.45, 0.25)),
    ("line", "+5V_SZG", 0, [(49.7, 16.8), (50.1, 16.8)], 0.3),
    ("line", "+5V_SZG", 0, [(50.2, 16.0), (50.2, 16.5)], 0.3),
    ("line", "+5V_SZG", 0, [(50.2, 17.0), (50.2, 16.6)], 0.3),
    ("line", "+5V_SZG", 2, [(49.7, 16.8), (49.7, 18.5), (49.0, 19.2), (48.9, 19.2), (48.8, 19.3)], 0.3),
    ("via", "+5V_SZG", (48.8, 19.3), (0.45, 0.25)),
    ("line", "+5V_SZG", 0, [(48.8, 19.9), (48.8, 19.3)], 0.3),
]


def g1vt_escape(pin, netof):
    """(Pod layout agent 12, 2026-12-02) G1_VT out of U810.1 and R810.2 to a via west of them, RC2.1's own route (its
    copper, laid as planned rows): on RC3 the ground vias of the new parts beside them (C838 and its neighbours) took
    that via spot first, and G1_VT was left in pieces in every c1 seed and on the plan alone (d3).  The via is 1.4 mm
    off G1_D's In2 crossing (its 1.125 mm via ban)."""
    if netof("U810", "1") != "G1_VT" or netof("R810", "2") != "G1_VT":
        return []
    try:
        u, r = pin("U810", "1"), pin("R810", "2")
    except KeyError:
        return []
    if abs(u[0] - 45.544) > 0.02 or abs(u[1] - 57.85) > 0.02 or abs(r[0] - 44.0) > 0.02 or abs(r[1] - 56.41) > 0.02:
        return []                                   # (drawn for the sampler where RC2.1 and RC3 have it)
    return [("line", "G1_VT", 0, [u, (44.9, 57.8), (44.7, 57.8), (44.0, 57.1), (43.2, 57.1), (43.1, 57.3)], 0.15),
            ("line", "G1_VT", 0, [r, (43.8, 56.6), (43.8, 57.1)], 0.15),
            ("via", "G1_VT", (43.1, 57.3), (0.45, 0.25))]


def converter_escapes(pin, netof):
    """(Pod layout agent 12, 2026-12-02) the three nets the converters' own corners shut in on the plan alone (trial d4,
    placement 8e): FF_NTC_A_P at U416 (pin 9 to C441's pad on B, and R459 to the pin, before the ground fan-out's vias
    take the corner), SNS_SCL at U416 (pins 14 and 15 east between C436 and C437 to a via) and at U417 (pin 14 west to
    a via), CML_SNS_B at U417 (pin 5 east to a via 0.67 mm out, between pin 6 and R464)."""
    cu = []
    try:
        if netof("U416", "9") == "FF_NTC_A_P" and netof("C441", "1") == "FF_NTC_A_P":
            p9, c1, r2 = pin("U416", "9"), pin("C441", "1"), pin("R459", "2")
            y = p9[1] + 0.23
            # (d5: the group's way on to TH201, a via between R459 and pin 9: the spot by C441.1 is J103's ground pad's)
            vv = (round(r2[0] - 0.41, 3), round(r2[1] + 0.53, 3))
            cu += [("line", "FF_NTC_A_P", 2, [p9, (p9[0], y), (c1[0] + 0.3, y), c1], 0.15),
                   ("line", "FF_NTC_A_P", 2, [r2, (p9[0], p9[1] - 0.44)], 0.15),
                   ("line", "FF_NTC_A_P", 2, [r2, vv], 0.15), ("via", "FF_NTC_A_P", vv, (0.45, 0.25))]
        if netof("U416", "14") == "SNS_SCL" and netof("U416", "15") == "SNS_SCL":
            p14, p15 = pin("U416", "14"), pin("U416", "15")
            # (d5: a run east between C436 and C437 cut C436's +3V3_RF pad off; the via at the pins' toes instead)
            v = (round(p15[0] + 0.8, 3), round((p14[1] + p15[1]) / 2, 3))
            cu += [("line", "SNS_SCL", 2, [p15, v], 0.15), ("line", "SNS_SCL", 2, [p14, v], 0.15),
                   ("via", "SNS_SCL", v, (0.45, 0.25))]
        if netof("U417", "14") == "SNS_SCL":
            p = pin("U417", "14")
            v = (round(p[0] - 0.75, 3), p[1])                # (C147.2 on B 0.3 mm west of a via at 0.95)
            cu += [("line", "SNS_SCL", 2, [p, v], 0.15), ("via", "SNS_SCL", v, (0.45, 0.25))]
        if netof("U417", "5") == "CML_SNS_B":
            p = pin("U417", "5")
            v = (round(p[0] + 0.67, 3), round(p[1] - 0.04, 3))
            cu += [("line", "CML_SNS_B", 2, [p, v], 0.15), ("via", "CML_SNS_B", v, (0.45, 0.25))]
    except KeyError:
        return []
    return cu


def lane1_q(pin, netof):
    """(Pod layout agent 12, 2026-12-02) lane 1's sampler outputs from U810's Q/Q-bar pins to their blocks C830/C831 (where
    lane 0's stand against their mux, rc3_place.CONVERTERS) as two parallel 45 degree F.Cu lines past their 49.9 ohm
    pull-ups R815/R816, 0.49 mm apart: left to the router on c4, G1_Q went round by B.Cu (2 vias) and the sampler-1
    output pair measured 42.5 ps of skew against pair_skew's 5.3."""
    try:
        if netof("U810", "11") != "G1_Q" or netof("C830", "1") != "G1_Q" or netof("C831", "1") != "G1_QB":
            return []
        q, qb = pin("U810", "11"), pin("U810", "10")
        cq, cqb = pin("C830", "1"), pin("C831", "1")
        rqb = pin("R816", "2")
    except KeyError:
        return []
    k = (round(cq[0] - (cq[1] - q[1]), 3), q[1])                   # the Q line's turn: 45 degrees down to C830.1
    return [("line", "G1_Q", 0, [q, k, cq], 0.2),
            ("line", "G1_QB", 0, [qb, (rqb[0] - 0.25, qb[1]), rqb], 0.2),
            ("line", "G1_QB", 0, [rqb, cqb], 0.2)]


def copper(pin, netof, strict=True):
    cu = []
    import rev
    if rev.RC3:
        cu += heater_bus(pin, netof, strict)
        if strict:                          # (not as the placer's keep-out: the via sits in pin 12's pad, over its resistor)
            cu += kelvin(pin, netof)
            cu += sns_escape(pin, netof)
            cu += mux_supply(pin, netof)
            cu += pad_vias(pin, netof)
            # (agent 18's gnd_pad_vias, laid here in g6a, replaced in g7 by GND_ISLAND_VIAS, laid late by gen/edge_plan.py)
            cu += g1vt_escape(pin, netof)
            cu += converter_escapes(pin, netof)
            cu += lane1_q(pin, netof)
            if netof("U405", "1") == "+5V_SZG" and netof("C414", "1") == "+5V_SZG":
                cu += SZG_RAIL
            if netof("R901", "1") == "+2V8_GNSS":
                cu += GNSS_RAIL + GNSS_LINK
    if netof("J703", "1"):                  # (revision 10: POURS_R10 above; kept in POURS for routes' drain guard)
        POURS.update(POURS_R10)
        if _BULGE_W:                        # (the west bulge: the pour moved with Q504)
            print("copper: rc3_supply: Q504's drain pour moved %.1f mm west with the bulge: drawn %.1f mm2, its tongue %.1f "
                  "mm2 (checks.py drain_pour: 120 or more, filled)" % (_BULGE_W, _pour_area(POURS_R10["Q504"]),
                                                                       _pour_area(POURS_R10_EXTRA["Q504"])), flush=True)
        for q, pts in POURS_R10_EXTRA.items():  # (Phase 2: the tongue round Q504's drain pin, outside the guard's box)
            try:
                pin(q, "2")
            except KeyError:
                continue
            if netof(q, "2"):
                cu.append(("zone", netof(q, "2"), 2, pts))
    if q501_at_9f(pin):
        POURS["Q501"] = POUR_Q501_9F_TRIM if __import__("os").environ.get("DRONECHIRP_Q501D_TRIM", "0") == "1" \
            else POUR_Q501_9F
    for q, pts in POURS.items():
        try:
            pin(q, "2")
        except KeyError:
            continue
        net = netof(q, "2")
        if net:
            cu.append(("zone", net, 2, pts))
    # +3V3: R498's pad 2 (47.41, 2.6) to the cold end's In2 pour (gen/routes.IN2_POURS "+3V3", its east block from
    # x 51, y 13.5): RC2.1's own widened path, which passed DC (0.97 %) and IPC-2152 there, laid as planned copper
    # (on r1 the router took 0.2-0.25 mm lines and U406's 0.65 A input dropped 117 mV), with three vias at the
    # layer change where RC2.1 had one
    cu.append(("line", "+3V3", 0, [(47.8, 3.2), (48.861, 4.261), (50.139, 5.539), (51.2, 6.6), (51.2, 10.0),
                                   (49.8, 11.4)], 1.0))
    cu.append(("line", "+3V3", 1, [(49.8, 11.4), (50.0, 11.4), (50.3, 11.7), (51.3, 13.1), (52.0, 14.0)], 1.0))
    for v in ((49.8, 11.4), (51.2, 9.9), (51.2, 9.0)):
        cu.append(("via", "+3V3", v, TRUNK_VIA))            # 0.85 A on three 0.30 mm drills
    cu.append(("line", "+3V3", 1, [(51.2, 9.0), (51.2, 9.9), (50.3, 11.7)], 1.0))
    # +2V5_CML: R496's pad 2 (60.09, 22.5; 1.02 x 1.40) to the lane-1 bridge.  C418's pads end at y 22.22 above it
    try:
        x2, y2 = pin("R496", "2")
    except KeyError:
        return cu
    # between C418's pads (to y 22.22) and the +3V3_RF shunt R495 standing on the bridge (pads from y 23.3): a strip
    # y 22.42-23.12 on F.Cu, and two vias at its east end into the In2 piece, clear of C418's ground pad, R495, R910 and C419
    cu.append(("zone", "+2V5_CML", 0, _box(x2 - 0.4, 22.42, 66.1, 23.12)))
    for v in ((64.95, 22.8), (65.65, 22.8)):          # (R910 on B at x 63.2-64.4, R495 from y 23.3, C419 from x 66.05)
        cu.append(("via", "+2V5_CML", v, TRUNK_VIA))        # 0.62 A on two 0.30 mm drills
    return cu


# (plan g7 helper, 2026-12-09; agent 18's GND islands: KiCad's DRC found these ground pads apart from the main GND in every
# c13 and c14 seed, none with a ground via; spots from agent 18's search of pb8's planned board, 0.2 mm clear of every
# other net on every layer) (ref, pin, dx, dy, the pad's board (x, y) where the part has several pads of that number or
# None): a 0.45/0.25 ground via at the pad's centre + (dx, dy), joined to the pad by a 0.25 mm track on the pad's layer;
# entries whose vias land within 0.15 mm share the first one.  Laid by gen/edge_plan.gnd_islands, after the edge vias
GND_ISLAND_VIAS = [("R202", "2", 0.25, -0.433, None),     # (F) R202.2 and C281.2 (B, stacked under it): one via
                ("C281", "2", 0.18, -0.383, None),
                ("C837", "2", -0.25, -0.433, None),    # (F), with J802.2 (B; its leg joined by GND_ISLAND_TRACKS)
                ("C540", "2", -0.7, 0.07, None)]       # (B; agent 19) at (40.6, 44.05), THERM_N's old via spot
# (agent 19: J802.2's two via entries, beside the SW leg and in it, were refused on g7's plan by U810.14-16; the join
# track was laid without its via, a dangling stub.  The legs now join by GND_ISLAND_TRACKS)
# (named apart from agent 18's GND_PAD_VIAS / gnd_pad_vias, laid in copper(): a spot that already has a ground via
# within 0.3 mm is passed over, so the two can stand together)
# the island pads with no spot on pb8 (planned copper under or beside them): gen/edge_plan.gnd_islands searches each at
# its point of the plan (before the fan-outs and the planned rows) for a spot clear of the rows laid after it too
# (Pod layout agent 19, 2026-12-09) the island pads with no via spot, joined instead by a ground track on the pad's own
# layer to an existing ground via: tools/rc3/gnd_join.py's shortest paths on pb10's planned board after the rails (every
# point 0.2 mm from other nets' copper at 0.25 mm wide), laid by gen/edge_plan.gnd_islands before the vias (gen/routes
# ._lay_cu checks each exactly).  (ref, pin, the pad's board (x, y) where the part has several pads of that number or
# None, [points], width).  C540.2 has no path on B within 6 mm (HEAT_EN's B row, C540.1, THERM_N's and +3V3_HEAT's vias
# round it; RX1's In2 lane bans a via): it stays in GND_ISLAND_SEARCH, for a row change
GND_ISLAND_TRACKS = [
    ("C440", "2", None, [(31.564, 75.606), (31.564, 75.656), (31.914, 76.006), (32.314, 76.006), (32.764, 76.456),
                         (32.764, 76.656), (32.8, 76.7)], 0.25),              # to the ground via at (32.80, 76.70)
    ("C132", "1", None, [(51.05, 73.733), (51.05, 75.082), (51.9, 75.932), (51.9, 76.0)], 0.25),  # to (51.90, 76.00)
    ("J802", "2", (46.65, 62.8), [(46.55, 63.15), (46.55, 64.1), (46.56, 64.16)], 0.25),  # SW leg to (46.56, 64.16)
    ("J802", "2", (46.65, 59.6), [(46.3, 60.1), (45.85, 60.1), (45.81, 60.157)], 0.25),   # NW leg to C837.2's via
    # (Pod layout agent 23, 2026-12-11, g10.2 rider; agreed with agent 24 for revision 10, whose rc3_split lays it only
    # when no C280 entry is here) C280.2 sits inside Q504's drain pour, a GND island on every 9f board: joined on B to
    # C281.2, which sits on GND_ISLAND_VIAS' via at (12.17, 58.26) shared with R202.2.  No via in C280.2: R202.1
    # (Net-(U201-R)) is on F above it.  0.21 mm from Q504-D's fill, 0.53 from C281.1 (d3s195)
    ("C280", "2", None, [(12.14, 59.64), (11.99, 58.64)], 0.25)]
GND_ISLAND_SEARCH = [("C540", "2", None)]
# (Pod layout agent 19, 2026-12-09) pads of a moved part joined on their own layer (ref, pin, None, [points], width),
# laid with the pad's own net by edge_plan.gnd_islands where the pad stands at the first point.  Empty: C540's move west
# of U517 (pb12) put its pads 0.19 mm from R522.1 and R511.2 (their 2512 pads reach x 40.17) and from U517.1: no 0402
# fits the 1.0 mm between them
PAD_JOIN_TRACKS = []
