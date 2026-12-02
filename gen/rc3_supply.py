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
    "Q501": _box(71.3, 39.0, 79.3, 55.8),        # tab (73.15, 47.5); 0.7 mm off the right edge; 134 mm2 drawn (r4: 120 drawn
    #                                               filled 114.1, under the rule; agent 11 lengthened it)
    "Q502": _box(30.6, 128.6, 41.6, 140.6),      # tab (32.15, 134.0); 0.7 mm off the SMA slot (y 141.3); 132 mm2
    "Q503": _box(54.5, 122.0, 66.5, 133.0),      # tab (60.5, 128.35); clear of its pins (y 133.6); 132 mm2
    # Q504 at (5.5, 56.0) turned 90 (tab north, at (5.5, 52.85); pad x 3.85-7.15), so CLK_Q0's In2-to-F via pair keeps its site at
    # (9.9, 56.7) with its ground vias (RC3 lanes helper 2): a notch x 8.7-11.6, y 55.0-58.4; the pour runs north to
    # y 41.5 and west to x 3.0 so the turned tab lies inside it (T2: 17.6 K/W, fault 141.1 C; about 140 mm2); its pins
    # (y 58.2-60.2) and R290/L290 stay outside
    "Q504": [(3.0, 41.5), (12.4, 41.5), (12.4, 55.0), (8.7, 55.0), (8.7, 57.4), (3.0, 57.4)],
}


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
          ("line", "+3V3_HEAT", 3, [(47.8, 19.1), (47.3, 19.6), (47.3, 24.5), (43.1, 28.7), (43.1, 35.9), (40.65, 38.35),
                                    (40.65, 39.75)], 1.0),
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


def copper(pin, netof, strict=True):
    cu = []
    import rev
    if rev.RC3:
        cu += heater_bus(pin, netof, strict)
        if strict:                          # (not as the placer's keep-out: the via sits in pin 12's pad, over its resistor)
            cu += kelvin(pin, netof)
            if netof("R901", "1") == "+2V8_GNSS":
                cu += GNSS_RAIL + GNSS_LINK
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
