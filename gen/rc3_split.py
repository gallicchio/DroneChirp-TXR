"""RC3 netlist revision 10's on-board GNSS splitters and antenna bias, placed and planned (pod agent 24, 2026-12-11;
Phase 2 of docs/EXTENSIONS.md 1).  Board mm (the placement file's frame: the outline's corner at (0, 0)).

Each lane, J701's (lane 0, the left edge, side A) drawn here; lane 1 (J801's, side B) is its mirror image about the
board's centre line, x -> 80 - x (gen/revb_plan.mx), each two-pad part turned to suit:

  - the ANT jack's centre pin leaves SOUTH, not east: down between the jack's legs to the ESD part (D701, an
    ESD103 since revision 10) and the bias choke (L754, to the diode-OR's node BK), then east to the split point;
  - the two-section lumped Wilkinson between the two jacks, its arms running east (the pod's arm north at y 42.6, the
    receiver's south at y 44.56), the isolation resistors between the arms, each shunt capacitor outside its arm;
  - the pod's output (SP) north from its node to C753's row (y 41.5), west to x 10.2, north to the old line's
    y 34.8 and east along it to C701; the
    receiver's output (SU) through the DC block C755, south and west into the new UBLOX
    jack J703 (14.0 mm below J701: the torque-wrench pitch) past its choke L755 and ESD part D702;
  - P29 (gen/routes.gnss_keepouts): every north-south stretch of the new victim copper lies at x 11.035 or west of it
    (the output end's east-west stubs to x 12.4), so the transmit pair TX0 keeps a corridor down x 15.9 or east on In2
    (it crosses the bridge at x 15.3), crossing the east-west lines at right angles; lane 1's TX1 (x ~63.4) the same;
  - the bias's DC parts: the limiter (U750 and its resistors) on F.Cu south of J703, the two ideal diodes, the gate
    and the node's capacitors on B.Cu between the jacks, BU's bleed and bypass on F.Cu beside its choke;
  - moved for it: the TMP117 U508 (and C513) between J703's north legs, the heater string's R543 (its pad met J703's
    leg) and R544, the heater pass device Q504's drain pour (gen/rc3_supply.POURS_R10) south of J703; lane 1: U505 and
    C510.

place(lane) gives the parts' rows; copper(lane, xy) the planned RF copper from the pads' own positions (xy(ref, pin),
board mm), in gen/routes.revb_copper's item form, added there when the netlist has J703."""

import json, math, os

X_MIRROR = 80.0
W_RF = 0.29                 # 50 ohm CPWG on F.Cu (sim/rf_lines.RF_W)
W_DC = 0.30
VIA_GND = (0.45, 0.25)

# the geometry's own numbers (lane 0)
PIN_ANT = (5.4, 37.1)       # J701's centre pin
PIN_UB = (5.4, 51.1)        # J703's: 14.0 mm below J701 (the owner's torque-wrench rule, CLAUDE_PCB)
Y_P, Y_U = 42.6, 44.56      # the arms: the pod's (north) and the receiver's (south)
Y_MID = (Y_P + Y_U) / 2
X_N0 = 7.62                 # the split point's bar
Y_OLD = 34.8                # the old jack line's y: C701's row
X_UB_DOWN = 11.035          # the receiver's output, south to y 51.1
X_SP = 10.2                 # the pod's output's run north (lane 1: 69.8, so that P2C_CLK keeps its In3 column
                            # at x 66 down to y 38.5, outside P29's inner band: 3.0 + 0.145 + 0.15 + 0.35 mm).  The
                            # east-west run then starts at x 10.7 / 69.3, on the router's 0.1 mm grid: P29's In2/In3
                            # crossing channels (routes.gnss_keepouts, every 0.5 mm along a segment from its start,
                            # one cell wide) fall on grid cells only when the start does (from x 69.25 none did)

# lane 0's parts: ref -> (x, y, rotation, side)
LANE0 = {
    # the ANT jack's line
    "D701": (5.725, 41.3, 0, "F"),          # ESD103 (TSLP-2-20): pad 1 on the line, pad 2 east to ground
    "L754": (4.6125, 42.65, 180, "F"),      # 39 nH 0603 to BK: pad 1 on the line
    "C757": (2.17, 42.65, 180, "F"),        # 100 pF: BK's RF ground at the choke's cold end
    "C750": (6.6, 43.1, 90, "F"),           # Cc 1.5 pF 1 mm before the split point, north of the line
    # the Wilkinson
    "L750": (8.57, Y_P, 0, "F"), "L751": (10.55, Y_P, 0, "F"),          # the pod's arm: 9.5 nH, 7.6 nH
    "L752": (8.57, Y_U, 0, "F"), "L753": (10.55, Y_U, 0, "F"),          # the receiver's
    "R750": (9.56, Y_MID, 0, "F"), "R751": (11.545, Y_MID, 0, "F"),     # 120, 270 ohm across the arms
    "C751": (9.56, 41.18, 90, "F"),                                     # Cm of the pod's arm (north)
    "C753": (11.9, 41.5, 0, "F"),        # Co of the pod's arm: east of the output line 1.1 mm north of its node (R547's
    #                                       pad on B under the line's east side keeps its ground via north)
    "C752": (9.56, 45.98, 270, "F"),                                    # Cm of the receiver's arm (south)
    "C754": (12.44, Y_U, 0, "F"),                                       # Co of the receiver's arm (east of its node)
    # the receiver's branch
    "C755": (11.035, 45.98, 270, "F"),      # 33 pF DC block
    "L755": (11.8225, 48.3, 0, "F"),        # 39 nH 0603 to BU: pad 1 on the line
    "C758": (12.61, 46.62, 90, "F"),        # 100 pF: BU's RF ground, north of its choke
    "D702": (9.75, 50.775, 90, "F"),        # ESD103: pad 1 on the line, pad 2 north to ground
    "J703": (5.4, 51.1, 180, "F"),          # UBLOX A
    # (Phase 2, 2026-12-11: the coordinator's "rearrange by trial build"; laid out with tools/r10_bias/route.py, every
    # bias net whole on 9f's planned board, nothing in J703's launch keep-out, U508 in its THERMAL 12 box)
    # the limiter, BP's bleed and bypass and the pod's ideal diode on F.Cu south of J703, over Q504's drain pour (on B);
    # (20:45, J703 at 14.0 mm below J701: its legs and launch boxes reach y 55.0, so the row starts lower; C759 at U750's
    # IN pin west of J703's leg, FLT's test pad TP750 and its ground pad TP751 south)
    "C759": (2.3, 55.45, 0, "F"), "U750": (3.6, 57.8, 0, "F"), "R755": (6.6, 55.85, 0, "F"), "FB750": (9.15, 55.85, 0, "F"),
    "R753": (6.6, 57.05, 0, "F"), "R754": (3.3, 60.0, 180, "F"), "TP750": (4.4, 61.75, 0, "F"), "TP751": (6.65, 61.75, 0, "F"),
    "C761": (8.65, 57.05, 180, "F"), "C760": (8.0, 58.8, 0, "F"), "R759": (8.0, 60.05, 0, "F"),
    "U752": (11.8, 52.6, 0, "F"), "R756": (13.8, 52.5, 270, "F"),
    # BU's bleed and bypass beside its choke (F.Cu)
    "C763": (13.8, 49.0, 90, "F"), "R752": (14.05, 50.4, 0, "F"),
    # BK's 100 nF beside its 100 pF (F.Cu); the receiver's ideal diode, the gate and BK's bulk on B.Cu under the splitter,
    # north of J703's keep-out (its +5V via at y 45.95, north of the drain guard's box from y 49.3)
    "C756": (2.15, 41.5, 180, "F"),
    "U751": (8.6, 43.0, 180, "B"), "Q750": (9.8, 45.4, 0, "B"), "R757": (11.75, 45.5, 90, "B"), "R758": (7.85, 45.15, 90, "B"),
    "C762": (5.0, 42.8, 180, "B"),
}
# parts already on the board that revision 10 moves (lane 0; lane 1's are LANE1_MOVES)
LANE0_MOVES = {
    "U508": (4.8, 45.5, 0, "F"),            # the loop-4 sensor (THERMAL 12: x 2.0-6.0, y 45.0-47.5 board): north of J703's
    "C513": (6.6, 45.6, 90, "F"),           # keep-out; its V+ (pin 5, east) bypass.  (02:30, 2026-12-12, f8's closure step,
    #                                         the coordinator's ruling: both 0.5 mm south of f7's y 45.0 / 45.1, so U508.6's
    #                                         escape north of the pad clears G0_JACK's F.Cu at y 43.58; the pads end at y
    #                                         46.35, 0.85 mm north of J703's launch box)
    "R543": (13.0, 53.0, 0, "B"),           # string 4's resistors (THERMAL: +-2 mm): R543's pad 1 met J703's leg at
    "R544": (19.0, 55.0, 90, "B"),          # (7.95, 52.35), so it moves 2.0 mm east, and R544 1.5 mm east for it
}
# (the west bulge, DRONECHIRP_BULGE_W: U508, C513 and R543 move W west with the block, R544 stays.  THERMAL 12's box for
# U508 (x 2.0-6.0) and Q504's (x 4.5-7.5) are T2's tolerance study, written in gen/rc3_place.py's comment and
# docs/THERMAL.md only: no check holds them, so nothing moves them; at W 4 U508 (x 0.8) and Q504 (x 1.5) stand west of
# both, and tools/podfix/thermal_gate.sh on the bulged board is the test)
LANE1_MOVES = {
    "U505": (78.25, 42.0, 0, "F"),          # the loop-1 sensor, in its THERMAL 12 box (x 75.5-79.5, y 40.0-42.5 board)
    "C510": (77.9, 43.75, 0, "F"),
}
# lane 1's own rows (board mm, its refs), in place of lane 0's mirror image: a mirrored SOT-23-6 or SC-70-6 cannot be
# turned into lane 0's pin order, so the ICs and the parts round them are laid out again (R508's body on B, x 65.1-68.9,
# closes the band's west end; U505's box takes C857's old site, so C857 and C856 move south of it)
LANE1_ROWS = {   # (02:40, 2026-12-12, f8: U851 0.1 mm south of f7's y 44.95, and on lane 0 Q750 0.1 mm south of f7's 45.3: their
    #              B.Silkscreen outlines met Q850's / R858's and U751's, 0.08 mm apart: f7's nine silk_overlap items; the
    #              skeleton's ends on their pads moved with them, and on lane 0 BK's +5V row south of Q750 0.1 mm south
    #              too, rc3_split_bias.json; U751 north instead met its own ground via's neighbours, plan_m)
    "C857": (76.175, 44.35, 90, "F"), "C856": (75.2, 44.45, 90, "F"),
    "Q850": (70.4, 42.65, 180, "B"), "U851": (71.9, 45.05, 0, "B"), "R857": (69.9, 40.85, 180, "B"),
    "R858": (72.8, 43.35, 180, "B"), "C862": (75.3, 42.6, 0, "B"),
    # (20:45, J803 at 14.0 mm below J801) U850 as close under J803's launch boxes as C859 below it and J302's courtyard
    # allow; FLT's pull-up R854 on B.Cu under U850 between FLT's via and +3V3's; FLT's test pad and its ground pad by J302
    "U850": (76.4, 56.4, 180, "F"), "C859": (79.15, 56.9, 90, "F"), "R854": (76.4, 55.5, 0, "B"),
    "TP850": (75.0, 57.45, 0, "B"), "TP851": (77.6, 57.9, 0, "B"), "R853": (73.4, 56.3, 180, "F"), "R855": (73.4, 57.5, 180, "F"),
    "FB850": (70.95, 57.4, 180, "F"), "C861": (69.7, 55.75, 90, "F"), "C860": (70.6, 58.9, 0, "F"),
    "R859": (72.55, 59.07, 90, "F"), "U852": (68.2, 52.6, 180, "F"), "R856": (66.2, 52.5, 90, "F"),
}
# 9f's Q501 (tools/rc3/moves_9f.json): revision 10 is drawn on it (the coordinator, 2026-12-11); a 9e board takes it too
# C836: agent 23 moved it 0.15 mm east on 9f (2026-12-12, placement_rc3_9f ea4096470fe3, moves_9f e7489f088cd1;
# 0.050 mm to J802 on a plan-only build), forwarded by the coordinator for 10e; 10f keeps SRC d1s191's C836.
Q501_9F = {"Q501": (56.5, 59.1, 90, "B"), "C836": (51.10, 60.78, 90, "B")}


def lane_ref(ref, lane):
    """J701 -> J801, C750 -> C850, U508 -> U508 (not a lane part)."""
    if lane == 0 or len(ref) < 4:
        return ref
    i = 0
    while i < len(ref) and ref[i].isalpha():
        i += 1
    num = ref[i:]
    if len(num) == 3 and num[0] == "7":
        return ref[:i] + "8" + num[1:]
    return ref


def mx(p, lane):
    return p if lane == 0 else (X_MIRROR - p[0], p[1])


def _turn(rot, lane):
    return rot if lane == 0 else (180 - rot) % 360


def _bulge(lane):
    """(pod agent 24's build helper, 2026-12-12, the coordinator's west-bulge ruling) (bp, W): gen/outline's bulge move
    for a point of lane 0 (rounded to 0.1 um) and its W when DRONECHIRP_BULGE_W is set; (None, 0.0) otherwise and always
    on lane 1.  Lane 0's absolute rows are written for the unbulged board and go through bp after mx (lane 1 is the
    mirror image of the unbulged lane 0 and never moves); a part moves by its centre (tools/rc3/bulge_r10.py)."""
    if lane != 0:
        return None, 0.0
    try:
        import outline
    except ImportError:
        return None, 0.0
    w = getattr(outline, "BULGE_W", 0.0)
    if not w:
        return None, 0.0
    return (lambda p: (round(outline.bx(p[0], p[1]), 4), p[1])), w


def place(lane):
    """The lane's new parts and its moved ones: {ref: [x, y, rotation, side]}."""
    out = {}
    bp, _ = _bulge(lane)
    for ref, (x, y, r, s) in LANE0.items():
        X, Y = mx((x, y), lane)
        if bp:
            X, Y = bp((X, Y))
        out[lane_ref(ref, lane)] = [round(X, 4), round(Y, 4), float(_turn(r, lane) if ref[0] != "J" else (r if lane == 0 else 0)), s]
    for ref, v in (LANE0_MOVES if lane == 0 else dict(LANE1_MOVES, **LANE1_ROWS)).items():
        out[ref] = [bp((v[0], v[1]))[0] if bp else v[0], v[1], float(v[2]), v[3]]
    return out


def g(lane, name):
    return "G%d_%s" % (lane, name)


def copper(lane, xy):
    """The lane's planned RF copper, board mm: [("track", NET, LAYER, [points], W) | ("via", NET, (x, y), size)].
    xy(ref, pin) is a pad's centre on the board; the bends are lane 0's, mirrored."""
    R = lambda ref: lane_ref(ref, lane)
    P = lambda ref, pin: tuple(xy(R(ref), pin))
    bp, bw = _bulge(lane)                   # (the west bulge: lane 0's literals moved with its block, after mx)
    M = (lambda p: bp(mx(p, lane))) if bp else (lambda p: mx(p, lane))
    cu = []

    def t(net, pts, w=W_RF):
        cu.append(("track", g(lane, net) if net != "GND" else "GND", 0, [tuple(p) for p in pts], w))

    def v(p):
        cu.append(("via", "GND", tuple(p), VIA_GND))
    # the ANT jack's pin south, past D701 and L754, east to the split point's bar
    jack = P("J701", "1")
    t("JACK", [jack, (jack[0], Y_MID), M((X_N0, Y_MID))])
    bar_p, bar_u = M((X_N0, Y_P)), M((X_N0, Y_U))
    t("JACK", [bar_p, bar_u])
    t("JACK", [bar_p, P("L750", "1")])
    t("JACK", [bar_u, P("L752", "1")])
    # the arms' middle nodes, each with its Cm and an end of R750
    for arm, (la, lb, cm, rp) in (("SM1", ("L750", "L751", "C751", "1")), ("SM2", ("L752", "L753", "C752", "2"))):
        a, b = P(la, "2"), P(lb, "1")
        t(arm, [a, b])
        c = P(cm, "1")
        t(arm, [(c[0], a[1]), c])
        r = P("R750", rp)
        t(arm, [r, (r[0], a[1])])
    # the outputs: SP (C753 north, R751's pad 1), SU (R751's pad 2 along the node to C754, C755 south)
    sp = P("L751", "2")
    co = P("C753", "1")
    t("SP", [(sp[0], co[1]), co])
    r1 = P("R751", "1")
    t("SP", [r1, (r1[0], sp[1])])
    su = P("L753", "2")
    r2 = P("R751", "2")
    t("SU", [su, (r2[0], su[1]), r2])
    t("SU", [(r2[0], su[1]), P("C754", "1")])
    t("SU", [su, P("C755", "1")])
    # the pod's output north from its node to C753's row, a step west (lane 1: east, out of P2C_CLK's In3 column),
    # north to the old line's y, then east along it to C701 (as the old jack line ran: the transmit pairs cross it
    # there at right angles, on In2)
    c701 = P("C701", "1")
    d = 0.5 if lane == 0 else -0.5
    xs = M((X_SP, co[1]))[0]                # (the run's own y, so that the bulge sees it in its band; its east end at
    #                                         C701 stays, so with the bulge the run along Y_OLD is W longer)
    t("SP", [sp, (sp[0], co[1]), (xs, co[1]), (xs, Y_OLD + 0.5), (xs + d, Y_OLD), c701])
    # the receiver's output to J703, past L755 and D702
    ub0 = P("C755", "2")
    t("UB", [ub0, (ub0[0], PIN_UB[1]), P("J703", "1")])
    # the bias's DC skeleton (Phase 2): every bias net's copper, its ground vias and its +3V3 / +5V entries, planned so
    # that the router finds the nets whole (on the first dry runs it walled them in); without it, the chokes' cold ends
    # to their 100 pF only
    sk = skeleton(lane, lambda r, n: tuple(xy(r, n)))
    if sk is None:
        t("BK", [P("L754", "2"), P("C757", "1")], W_DC)
        t("BU", [P("L755", "2"), P("C758", "1")], W_DC)
    # the shunts' ground vias, each beside its pad, off the line (lane 1's C857 stands turned in U505's box's south:
    # its via is the skeleton's).  (21:47, the coordinator's ruling on f5's shunt_gnd: the RF shunts' vias 0.28 mm from
    # their ground pad's edge, under checks.py's SHUNT_REACH 0.3: the ground stubs shorten, no RF copper moves; D70x's pads
    # are 0.35 mm across, the 0402s' 0.56)
    for ref, d in (("D701", (0.455, 0.0)), ("C750", (0.0, -0.56)), ("C751", (0.0, -0.56)), ("C753", (0.0, -0.59)),
                   ("C752", (0.0, 0.56)), ("C754", (0.56, 0.0)), ("D702", (0.0, -0.455)), ("C757", (-0.74, 0.0)),
                   ("C758", (0.69, 0.0))):
        if ref == "C757" and lane == 1 and sk is not None:
            continue
        p = P(ref, "2")
        d = (d[0] if lane == 0 else -d[0], d[1])
        q = (p[0] + d[0], p[1] + d[1])
        t("GND", [p, q], 0.25)
        v(q)
    # (20:50, the coordinator's rulings on the f5 dry run) fence vias beside the UBLOX line, outside J703's / J803's launch
    # boxes, clear of the skeleton, R543's drain pad (B) and the bias's In2 rows (spots found on 9f's planned board by a
    # scan 0.6-1.15 mm off the line's centre); on lane 0 ground vias by TX0's reserve's north-east corner and SRC's own in
    # its top band (R546's pad on B, x 15.8-19.2, y 44.35-45.6, three In3 rows at x 17.1-18.4 and THERM_N on B at y 46.5
    # leave no other spot there)
    # (the west bulge: UB_FENCE[0] moves with the UBLOX line; TX0_GND does not, though three of its vias (x 14.52) lie in
    # the band: they fence TX0_P's F.Cu run (x 15.32, 0.8 mm east), and TX0 stays)
    for q in ([bp(q) for q in UB_FENCE[lane]] if bp else UB_FENCE[lane]) + (TX0_GND if lane == 0 else []):
        v(q)
    # (21:29, power_vias_dc on f5) heater string 4's hop from R546.1 to R545.2 (B.Cu, In3 under THERM_N's B row): SRC's
    # two vias stand in TX0's revision-10 reserve, so rework rule (b) drops them and the router's pair landed 1.7 mm apart
    # ("lone"); planned here at the reserve's east edge (x 19.6; SH701's fence pad, as its bounding box, from x 20.2), 1.4 mm
    # apart, TRUNK_VIA size (0.60/0.30), laid only
    # where both pads stand where the hop was drawn
    if lane == 0 and R545_HOP:
        try:
            a, b = xy("R546", "1"), xy("R545", "2")
        except KeyError:
            a = b = None
        if a and b and abs(a[0] - 17.5) + abs(a[1] - 44.965) < 0.1 and abs(b[0] - 17.96) + abs(b[1] - 48.5) < 0.1:
            n = "Net-(R545-Pad2)"
            (x1, y1), (x2, y2) = R545_HOP
            cu.append(("track", n, 2, [(19.1, 45.5), (19.45, y1), (x1, y1)], 0.6))
            cu.append(("via", n, (x1, y1), (0.6, 0.3)))
            cu.append(("track", n, 3, [(x1, y1), (x2, y2)], 0.6))
            cu.append(("via", n, (x2, y2), (0.6, 0.3)))
            cu.append(("track", n, 2, [(x2, y2), (18.5, y2)], 0.6))
    # (02:18, 2026-12-12, the coordinator's ruling 3 of ~02:10) the board heater chain's two nets beside lane 1's new RF
    # copper, planned: on f5 / f6 the router laid Net-(R509-Pad2) on five lone vias (power_vias_dc's five new items), one
    # of them 0.33 mm from G1_SP's edge, and Net-(R508-Pad2) on F.Cu beside G1_SP.  (r10f5bh, the chain's pads ended in
    # 50 ohm, left TX1 -> FL801.1 as it was: the chain is not that bridge.)  Net-(R508-Pad2) all B.Cu.
    # Net-(R509-Pad2): a B.Cu stub to two vias at x 67.75 (In3 east of P2C_CLK's planned pair), In2 (1.0 mm: 3.0 C at
    # string 1's 0.75 A by dc.py's Brooks fit, 4.7 C at 0.95 A with Q501 full on) down the corridor at x 64.6 (east of
    # TX1's F.Cu, 0.78 mm clear of P2C_CLK_P's In3 run), two vias south of the B.Cu signal rows, B.Cu into R510.1's pad.
    # Every via and inner piece 1.5 mm or more from G1_SP / G1_SU / G1_UB / C855; none nearer TX1 than SRC's own.  Laid
    # only where the four pads stand where drawn
    if lane == 1 and HTR1_ROUTES:
        try:
            pp = [xy(r, k) for r, k in (("R509", "1"), ("R509", "2"), ("R508", "2"), ("R510", "1"))]
        except KeyError:
            pp = None
        if pp and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) < 0.1 for p, q in zip(pp, HTR1_PADS)):
            cu += list(HTR1_ROUTES)
    # (02:30, 2026-12-12, f8's closure step, the coordinator's priority 1) heater string 4's link R543.2 -> R544.1, both parts
    # moved by revision 10 (R543 2.0 mm east for J703's leg, R544 1.5 mm east): on f7 the router left it in pieces (DRC's
    # release blocker; dc.py's heater-4 model gap).  B.Cu, 1.0 mm (1.3 C at 0.75 A, 0.6 C at the group's 0.50 A, by dc.py's
    # Brooks fit, 35 um), no via; its west edge 0.6 mm east of TX0's revision-10 reserve (x 15.0) and 0.9 mm from Q504's
    # drain pour (B); 0.8 mm or more from every other net's copper on f7's and e7's imported boards.  Laid only where both
    # pads stand where drawn
    # (the west bulge: R543 moves whole by its centre, so its pad 2 (east of the cut) comes W west and the link starts
    # there, east along y 54.0 to the drawn link's first point; R544 stays)
    if lane == 0 and R543_LINK:
        try:
            a, b = xy("R543", "2"), xy("R544", "1")
        except KeyError:
            a = b = None
        if a and b and abs(a[0] - 15.96 + bw) + abs(a[1] - 53.0) < 0.1 and abs(b[0] - 19.0) + abs(b[1] - 57.96) < 0.1:
            cu.append(("track", "Net-(R543-Pad2)", 2, ([(round(R543_LINK[0][0] - bw, 4), R543_LINK[0][1])] if bw else [])
                       + list(R543_LINK), 1.0))
    if sk is not None:
        cu += sk
    # (pod agent 24, 2026-12-12, f8 / e8: revision 10's closure step, the coordinator's approval) the nets revision 10's
    # rows and moved parts walled in on f7 / e7 (the TMP117s' I2C and ALERT, the lane-0 west corridor's long nets,
    # S_TRIG, PPS_3V3, +2V5_CML's R201 / C281 / C280 corner): their bridges from the line's rework trial (a24s_tf8 /
    # a24s_te8: DRONECHIRP_TRIAL_REWORK on the line's imported board), harvested by tools/rc3/close_r10.py into
    # rc3_split_close.json, one table per line; laid on lane 0's call only when DRONECHIRP_R10_LINE names the line (apply_r10.sh
    # sets it) and the table's SRC is the run's (the rows join that board's copper).  (2026-12-12) With
    # DRONECHIRP_R10_CLOSE_AT=import gen/routes.py lays them instead, just after the import.
    if lane == 0 and os.environ.get("DRONECHIRP_R10_CLOSE_AT", "") != "import":
        cu += close_rows()
    # (agent 23 and agent 24, 2026-12-11, the coordinator's ruling on both lines) C280.2 (B, inside Q504's drain pour,
    # no via spot beside it) joins C281.2 and its ground via (rc3_supply.GND_ISLAND_VIAS) by a B row; laid here unless the
    # line's rc3_supply carries it (GND_ISLAND_TRACKS, the 9f line from g10.2)
    if lane == 0 and C280_ROW and not _c280_in_supply():
        try:
            a, b = tuple(xy("C280", "2")), tuple(xy("C281", "2"))
        except KeyError:
            a = b = None
        if a and b and all(math.hypot(p[0] - q[0], p[1] - q[1]) < 0.02 for p, q in zip((a, b), C280_ROW)):
            cu.append(("track", "GND", 2, [a, b], 0.25))
    return cu


C280_ROW = ((12.14, 59.64), (11.99, 58.64))
# board mm, each lane its own (lane 1's skeleton is not lane 0's mirror image)
UB_FENCE = {0: [(10.20, 47.61), (10.05, 48.41), (10.35, 49.16), (10.40, 50.26)],
            1: [(68.27, 46.01), (68.27, 49.11), (68.27, 49.91), (68.27, 50.76), (70.31, 51.81)]}
TX0_GND = [(16.5, 46.0), (19.75, 43.2), (19.7, 44.05), (20.5, 43.65), (20.85, 45.2),
           (14.52, 45.3), (14.52, 47.4), (14.52, 48.85), (20.5, 54.2)]   # (21:59: beside TX0's F.Cu run west of the
           # reserve and in its east strip, free on f5; SRC 17 in the counted box, f5 10, 10 of SRC's in the reserve)
R543_LINK = ((16.1, 54.0), (16.1, 56.5), (17.56, 57.96), (19.0, 57.96))   # (heater 4's link, board mm, B.Cu; (): not laid)
R545_HOP = ((19.65, 45.85), (19.65, 47.25))      # (the heater hop's two vias, board mm; None: not laid)
HTR1_PADS = ((63.04, 36.0), (68.96, 36.0), (67.0, 42.04), (62.5, 47.96))   # R509.1, R509.2, R508.2, R510.1
_HA, _HB = "Net-(R508-Pad2)", "Net-(R509-Pad2)"
# (pod agent 24, 2026-12-12, f8 / e8, the coordinator's ruling D: R508.2 / R509 / R510.1's pads excepted from the per-net
# TX1 / pod-line rule, the new copper not) Net-(R509-Pad2)'s In2 run moved east from x 64.6 (0.22 mm xy from TX1's F pair
# for 6.9 mm) to x 65.7 (1.0 mm wide to y 43.9; 0.8 mm past the ground stitch via at (66.52, 44.56), 0.195 mm clear),
# 1.33 mm or more from TX1 and 1.66 mm or more from G1_SP, then a 1.1 mm jog west at y 46.0-46.6 to the two vias beside
# R510.1, which stay where they were (64.6, 46.6 / 47.4): vias further east wall THERM_N's only B.Cu way under TX1 and
# P2C_CLK out of U505's pocket (the planner found no path; y 42.9-46.0 between TX_EN_3V3's B row and Q501-D's pour), and
# on the 9e line they would meet SRC's +3V3_RF F.Cu trunk (x 64.9-66.1).  Off the four pads about 3 mm of the net's new
# copper lies within 1.0 mm of TX1 (the jog, the vias, the B stub into R510.1), against 8.3 mm before.  The stub out of
# R509.2 starts 0.1 mm further in, so off the pad it keeps 1.1 mm from G1_SP
HTR1_ROUTES = (                                   # (the lane-1 heater routes, board mm; () : not laid)
    ("track", _HA, 2, [(63.5, 37.5), (66.0, 37.5), (66.0, 41.8)], 0.6),
    ("track", _HB, 2, [(68.5, 37.3), (67.75, 38.05)], 0.6),
    ("track", _HB, 2, [(67.75, 38.0), (67.75, 38.9)], 0.6),
    ("via", _HB, (67.75, 38.0), (0.5, 0.25)), ("via", _HB, (67.75, 38.9), (0.5, 0.25)),
    ("track", _HB, 1, [(67.75, 38.0), (67.75, 38.9)], 0.5),
    ("track", _HB, 1, [(67.75, 38.45), (67.5, 38.7)], 0.5),
    ("track", _HB, 1, [(67.5, 38.7), (65.7, 40.5), (65.7, 43.9)], 1.0),
    ("track", _HB, 1, [(65.7, 43.9), (65.7, 46.0), (65.1, 46.6), (64.6, 46.6)], 0.8),
    ("via", _HB, (64.6, 46.6), (0.6, 0.3)), ("via", _HB, (64.6, 47.4), (0.6, 0.3)),
    ("track", _HB, 1, [(64.6, 46.6), (64.6, 47.4)], 0.8),
    ("track", _HB, 2, [(64.6, 46.6), (64.6, 47.4), (64.05, 47.95)], 0.6),
)


def _c280_in_supply():
    try:
        import rc3_supply
        return any(r[0] == "C280" for r in getattr(rc3_supply, "GND_ISLAND_TRACKS", ()))
    except ImportError:
        return False


SKELETON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc3_split_bias.json")
KEY_TOL = 0.02


def skeleton(lane, xy):
    """The lane's bias skeleton from rc3_split_bias.json (board mm, revb_copper's item form), or None when the table is
    missing or a key pad is not where the table's layout had it (a placement other than this module's rows)."""
    try:
        tab = json.load(open(SKELETON))
    except (OSError, ValueError):
        print("copper: rc3_split: no %s: the bias skeleton not laid" % os.path.basename(SKELETON), flush=True)
        return None
    _, bw = _bulge(lane)
    if bw and not tab.get("_bulge"):        # (the west bulge: lane 0's table moved W west at load time, whole, as its
        #                                     parts all move: its key pads and every item point; two G0_BP items end on
        #                                     C761's pad 1, east of the 9.0 cut, C761 moving by its centre.  A table
        #                                     written moved by tools/rc3/bulge_r10.py carries "_bulge", taken as it is)
        sh = lambda p: (round(p[0] - bw, 4), p[1])
        tab["key"]["0"] = {k: sh(p) for k, p in tab["key"]["0"].items()}
        tab["lane0"] = [["track", it[1], it[2], [sh(p) for p in it[3]], it[4]] if it[0] == "track" else
                        ["via", it[1], sh(it[2]), it[3]] for it in tab["lane0"]]
    off = []
    for k, (x, y) in tab["key"][str(lane)].items():
        r, n = k.split(".", 1)
        try:
            px, py = xy(r, n)
        except KeyError:
            off.append("%s (no such pad)" % k)
            continue
        if math.hypot(px - x, py - y) > KEY_TOL:
            off.append("%s (%+.3f, %+.3f)" % (k, px - x, py - y))
    if off:
        print("copper: rc3_split: lane %d's bias skeleton NOT LAID: %s" % (lane, ", ".join(off)), flush=True)
        return None
    out = []
    for it in tab["lane%d" % lane]:
        if it[0] == "track":
            out.append(("track", it[1], int(it[2]), [tuple(p) for p in it[3]], float(it[4])))
        else:
            out.append(("via", it[1], tuple(it[2]), tuple(it[3])))
    return out


CLOSE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc3_split_close.json")


def close_rows():
    """The line's closure rows (rc3_split_close.json: {LINE: {"src": md5-12 of SRC, "items": [...]}}, revb_copper's item
    form), or [] when DRONECHIRP_R10_LINE is unset, the table or the line is missing, or DRONECHIRP_REWORK_SRC_MD5 (set by
    apply_r10.sh) names another SRC."""
    line = os.environ.get("DRONECHIRP_R10_LINE", "")
    if not line:
        return []
    try:
        tab = json.load(open(CLOSE)).get(line)
    except (OSError, ValueError):
        tab = None
    if not tab:
        print("copper: rc3_split: no closure rows for line %s" % line, flush=True)
        return []
    md5 = os.environ.get("DRONECHIRP_REWORK_SRC_MD5", "")
    if md5 and tab.get("src") and md5 != tab["src"]:
        print("copper: rc3_split: line %s's closure rows are for SRC %s, not %s: NOT LAID" % (line, tab["src"], md5), flush=True)
        return []
    out = []
    for it in tab["items"]:
        if it[0] == "track":
            out.append(("track", it[1], int(it[2]), [tuple(p) for p in it[3]], float(it[4])))
        else:
            out.append(("via", it[1], tuple(it[2]), tuple(it[3])))
    print("copper: rc3_split: line %s's closure rows: %d items (%s)" % (line, len(out), " ".join(sorted({i[1].split("/")[-1] for i in out}))), flush=True)
    return out


# the nets revision 10 adds to each lane's GNSS input (gen/routes: GNSS_RF's CPWG class, GNSS_VICTIMS' P29 band)
RF_NETS = ("SM1", "SM2", "SP", "SU", "UB")
