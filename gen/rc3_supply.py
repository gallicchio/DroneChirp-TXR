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
    "Q501": _box(71.3, 40.0, 79.3, 55.0),        # tab (73.15, 47.5); 0.7 mm off the right edge; 120 mm2
    "Q502": _box(30.6, 128.6, 41.6, 140.6),      # tab (32.15, 134.0); 0.7 mm off the SMA slot (y 141.3); 132 mm2
    "Q503": _box(54.5, 122.0, 66.5, 133.0),      # tab (60.5, 128.35); clear of its pins (y 133.6); 132 mm2
    # Q504 at (5.5, 56.0) turned 90 (tab north, at (5.5, 52.85); pad x 3.85-7.15), so CLK_Q0's In2-to-F via pair keeps its site at
    # (9.9, 56.7) with its ground vias (RC3 lanes helper 2): a notch x 8.7-11.6, y 55.0-58.4; the pour runs north to
    # y 41.5 and west to x 3.0 so the turned tab lies inside it (T2: 17.6 K/W, fault 141.1 C; about 140 mm2); its pins
    # (y 58.2-60.2) and R290/L290 stay outside
    "Q504": [(3.0, 41.5), (12.4, 41.5), (12.4, 55.0), (8.7, 55.0), (8.7, 57.4), (3.0, 57.4)],
}


def copper(pin, netof):
    cu = []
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
