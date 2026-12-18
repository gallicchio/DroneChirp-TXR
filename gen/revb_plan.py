"""Rev B's GNSS strip and samplers by hand, in one place for the placement (gen/placement.revb_parts puts the parts
where this says) and the copper (gen/routes.revb_copper lays the lines, vias and In2 crossings this says).  No
imports: KiCad's own Python reads it (CLAUDE_PCB.md section 36).

Board millimetres (gen/outline.py's frame).  A part is given by where each of its pads goes, keyed by the pad's net
(the net's last path component, e.g. "G0_S0"); gen/placement turns that into a position and rotation and checks the
part's nets against it, so a renumbered schematic cannot put a part at another part's place.

The front end (docs/gnss_timing/FRONTEND.md; outline.FRAMES): each lane's chain runs SAW -> 8.2 nH -> LNA twice in its
input can and twice in its output can.  Every stage is laid the same way in a frame of its own (a, b): the LNA at the
origin, the signal flowing +a, the LNA's supply side +b.  In that frame the BGA524N6 sits as KiCad's rot 180 has it
(AI on the -a side at b 0, AO at (+0.2, -0.4), VCC (+0.2, 0), PON (-0.2, +0.4), ground at (+0.2, +0.4) and (-0.2, -0.4))
and the SAW as rot 0 has it (IN at -a, OUT at (+0.4, -0.25), ground at (0, +-0.25) and (+0.4, +0.25)).  The board
frame of a stage is that one, or that one turned 180 degrees about the LNA (an LNA at rot 0):

    the 8.2 nH stands upright between SAW and LNA (1.4-1.8 mm between their courtyards: an 0402 lying in line needs
      1.9); the SAW's OUT runs to its lower pad, its upper pad to AI along AI's own axis;
    AO leaves along -b's side, runs 1.2 mm along a, then rises to the next SAW's IN;
    VCC leaves +a, turns to +b; PON goes straight to +b; they meet on a supply rail at b 1.75 that runs back over the
      stage to the ferrite (upright, a -3.2), with the 10 pF and the 100 nF hanging from it, each with its own ground via;
    each LNA ground pin has its own via; the SAW's three ground pads are tied together and go down two vias on -b.

The chain leaves a can only on In2, under the ring (docs/REVB.md): into the input can from the U.FL, from the input can
into the output can through the 10 dB pad, and out of the output can to the sampler's D.  Each crossing has a ground
via beside each of its signal vias.
"""
W = 0.25          # the chain's line in the cans (the LNA's pads are 0.25, the SAW's 0.2 wide)
W_RF = 0.29       # 50 ohm (sim/rf_lines.RF_W): the SMA's line, CPWG on F.Cu over In1 at 0.2104 mm (both stack-ups)
W_RF_IN2 = 0.22   # 50 ohm on In2 (sim/rf_lines.IN2_W): six layers since round seven (JLC06161H-7628, 2026-11-25), In2 0.2028 mm
#                   above In3's ground fill (kept clear under the line) and 0.4 mm below In1, IPC-2141 asymmetric stripline,
#                   er 4.4, as DroneChirp-ECP5's.  The four-layer 0.29 had In1 1.07 mm above and B.Cu's fill 0.21 mm below.
W_SUP = 0.2       # an LNA's supply
W_GND = 0.25      # a ground pad to its via
W_CLK = 0.2       # the sampler clocks' legs (the ADCLK944's and NB7V52M's pins are 0.25 wide at 0.5 mm pitch)
W_IN2 = 0.15      # (agent 23f, 2026-12-17) a clock leg on In2 (the lanes' In2 legs: rc3_lanes.json w_layers)

# each lane's stages: (SAW, inductor, LNA, the LNA's supply suffix); can 0 holds stages 0 and 1, can 1 stages 2 and 3
STAGES = [("FL%d01", "L%d01", "U%d02", 0), ("FL%d02", "L%d02", "U%d03", 1),
          ("FL%d03", "L%d03", "U%d04", 2), ("FL%d04", "L%d04", "U%d05", 3)]
# the LNAs' rotation: AI must face its SAW (rev B's first anchors had every LNA turned the other way, AI away from
# the SAW feeding it and AO away from the next one: no chain could be laid)
LNA_ROT = {(0, 0): 0, (0, 1): 180, (1, 0): 180, (1, 1): 0}
SAW_ROT = {(0, 0): 180, (0, 1): 0, (1, 0): 0, (1, 1): 180}


def mx(p, lane):
    """Lane 1 is lane 0 mirrored about the board's centre line, where the lanes are mirror images (outside the cans)."""
    return p if lane == 0 else (80.0 - p[0], p[1])


def pr(p, lane, yc):
    """... and turned 180 degrees about (40, yc) inside a can (its chips are lane 0's turned 180 degrees)."""
    return p if lane == 0 else (80.0 - p[0], 2 * yc - p[1])


def stage(lane, k, saw_xy, lna_xy, next_saw_xy):
    """One stage's parts and copper in board mm.  Returns (parts, copper): parts {role: {net: (x, y)}}, copper a list
    of ("track", net, layer, [points], width) and ("via", net, (x, y))."""
    lx, ly = lna_xy
    can = 0 if k < 2 else 1
    s = 1.0 if LNA_ROT[(lane, can)] == 180 else -1.0

    def P(a, b):
        return (lx + s * a, ly + s * b)
    a_s = s * (saw_xy[0] - lx)                     # the SAW's centre in the stage's frame (negative)
    a_m = (a_s + 0.2) / 2                          # the inductor: midway between the SAW's courtyard (+0.8) and the LNA's (-0.6)
    g = "G%d_" % lane
    S, A, V, O = g + "S%d" % k, g + "A%d" % k, g + "V%d" % k, g + "O%d" % k
    parts = {
        "L": {S: P(a_m, -0.48), A: P(a_m, 0.48)},
        "C10": {V: P(-0.9, 1.75), "GND": P(-0.9, 2.71)},
        "C100": {V: P(-1.9, 1.75), "GND": P(-1.9, 2.71)},
        "FB": {V: P(-3.2, 1.5125), "+2V8_GNSS": P(-3.2, 3.0875)},
    }
    cu = []

    def t(net, pts, w, layer=0):
        cu.append(("track", net, layer, pts, w))

    def v(net, p):
        cu.append(("via", net, p))
    # the signal: SAW OUT -> the inductor's lower pad; its upper pad -> AI along AI's axis
    t(S, [P(a_s + 0.4, -0.25), P(a_m, -0.48)], W)
    t(A, [P(a_m, 0.48), P(-0.75, 0.0), P(-0.2, 0.0)], W)
    # the LNA's grounds, a via each
    t("GND", [P(-0.2, -0.4), P(-0.4, -1.05)], W_GND); v("GND", P(-0.4, -1.05))
    if (lane, k) == (0, 3):
        # P30 (2026-11-26, Pod fix agent 4): the chain's output runs on F.Cu down the can's east side, 1.0 mm east of
        # this LNA's pins (front_end), where VCC's supply had gone out to +a 0.95.  VCC now turns down at +a 0.625
        # (0.15 mm wide), PON steps 0.15 mm toward -a before it drops, and the ground pin's via sits between them.
        # (S2g's model fed the rail from PON alone and left VCC open; the LNA needs both.)
        t("GND", [P(0.2, 0.4), P(0.15, 1.25)], 0.2); v("GND", P(0.15, 1.25))
        t(V, [P(0.2, 0.0), P(0.625, 0.0), P(0.625, 1.75)], 0.15)
        t(V, [P(0.625, 1.75), P(-3.2, 1.75)], W_SUP)
        t(V, [P(-0.2, 0.4), P(-0.35, 0.55), P(-0.35, 1.75)], W_SUP)
    else:
        t("GND", [P(0.2, 0.4), P(0.35, 1.1)], W_GND); v("GND", P(0.35, 1.1))
        # the supply: VCC out along +a and up, PON straight up, the rail back over the stage to the ferrite
        t(V, [P(0.2, 0.0), P(0.95, 0.0), P(0.95, 1.75), P(-3.2, 1.75)], W_SUP)
        t(V, [P(-0.2, 0.4), P(-0.2, 1.75)], W_SUP)
    for a in (-0.9, -1.9):
        t("GND", [P(a, 2.71), P(a, 3.35)], W_GND); v("GND", P(a, 3.35))
    t("+2V8_GNSS", [P(-3.2, 3.0875), P(-3.2, 3.85)], W_SUP); v("+2V8_GNSS", P(-3.2, 3.85))
    # the SAW's grounds: the three pads tied, two vias on the -b side
    t("GND", [P(a_s + 0.4, 0.25), P(a_s, 0.25), P(a_s, -0.25), P(a_s, -0.95), P(a_s - 0.7, -0.95)], 0.2)
    v("GND", P(a_s, -0.95)); v("GND", P(a_s - 0.7, -0.95))
    # AO -> the next SAW's IN, in the same can
    if next_saw_xy is not None:
        d = s * (next_saw_xy[0] - lx)
        t(O, [P(0.2, -0.4), P(1.4, -0.4), P(d - 0.8, 0.0), P(d - 0.4, 0.0)], W)
    return parts, cu


# The GNSS input's SMA (Prompt 45): its centre pin, lane 0 (lane 1 mirrored), 6.4 mm in from the left edge, the barrel
# off the edge; the line along y 28.8 above the input can (between the cold slot and the can) to the DC block by the
# can's corner, where it drops to In2 as before.
JACK_PIN = (5.4, 31.1)    # (round seven, the six-layer DRC: at (6.4, 30.5) the legs' 2.2 mm pads overhung the cold slot by
#                           0.15 mm and lane 1's lower leg sat on the TMP117 U505; 1 mm outward and 0.6 mm down)
Y_LINE = 28.8


def front_end(lane, chips, r10=False, q501_9f=False):
    """A lane's whole front end from its chips' positions (chips: ref -> (x, y), the anchors of
    gen/placement._gnss_anchors).  Returns (parts {role: {net: (x, y)}}, copper)."""
    h = 7 + lane
    g = "G%d_" % lane
    parts, cu = {}, []

    def t(net, pts, w, layer=0):
        cu.append(("track", net, layer, pts, w))

    def v(net, p):
        cu.append(("via", net, p))
    for k, (saw, ind, lna, _) in enumerate(STAGES):
        nxt = chips[STAGES[k + 1][0] % h] if k in (0, 2) else None
        p, c = stage(lane, k, chips[saw % h], chips[lna % h], nxt)
        for role, pads in p.items():
            parts["%s%d" % ({"C10": "CA", "C100": "CB"}.get(role, role), k)] = pads
        cu += c
    yc0 = chips["FL%d01" % h][1]
    yc1 = chips["FL%d03" % h][1]
    J, N1 = g + "JACK", g + "N1"
    # ---- the input: the edge SMA's centre pin, the ESD diode beside it, 50 ohm along y 28.8 over the input can to
    # the 33 pF, down to In2 (Prompt 45: until round seven a U.FL stood at (37.6, 28.8), the 33 pF beside it) ----
    jack = mx(JACK_PIN, lane)
    xd = JACK_PIN[0] + 4.5                                              # the ESD diode, clear of the SMA's legs
    parts["D_IN"] = {J: mx((xd, JACK_PIN[1]), lane), "GND": mx((xd, JACK_PIN[1] + 0.97), lane)}
    parts["C_IN"] = {J: mx((30.0, Y_LINE), lane), N1: mx((30.96, Y_LINE), lane)}
    if not r10:
        t(J, [jack, mx((xd, JACK_PIN[1]), lane), mx((xd + JACK_PIN[1] - Y_LINE, Y_LINE), lane), mx((30.0, Y_LINE), lane)], W_RF)
    gx = xd - 0.75     # its ground via, toward the jack (with the jacks 1 mm further out since the six-layer DRC, lane 1's
    #                    via on the inner side came onto R509's pad; on the outer side it clears R509 and J801's leg)
    if not r10:                        # (revision 10: D?01 is gen/rc3_split's, with its own ground via)
        t("GND", [mx((xd, JACK_PIN[1] + 0.97), lane), mx((gx, JACK_PIN[1] + 0.97), lane)], W_GND)
        v("GND", mx((gx, JACK_PIN[1] + 0.97), lane))
    # P30 (2026-11-26, the coordinator's rule from S2g's walled EM, variant b: 101.5 dB against today's 73.7): the
    # input on F.Cu to a via just outside the can's top wall, a 1.6 mm In2 tunnel under the wall with a GND via either
    # side of it (on the ring), and F.Cu inside the can to the first SAW.  S2g modelled the tunnel at x 34.35; it
    # stands at 34.6 so the west GND via clears the can's clip pad (SH?12, x to 33.65), lane 1 mirrored.
    # (Pod fix agent 4, the same evening: on F.Cu the 4 mm from C?01 to the tunnel carried P29's 3 mm keep-out band
    # 2.85 mm further toward the board's centre line, and the corridor between the two lanes' bands, where the GTP
    # lanes, REFCLK and P2C_CLK leave J1, closed from 10.5 to 4.8 mm: TX1 and P2C_CLK could not be laid coupled
    # (fin26-fin29).  So the input drops to In2 at its old via beside C?01 and runs there to the tunnel's wall
    # crossing: one 4.2 mm In2 leg, unfenced, 20 mm from the output's (P30: 15 mm or more).)
    XT = 34.6
    t(N1, [mx((30.96, Y_LINE), lane), mx((31.75, Y_LINE), lane)], W_RF)
    v(N1, mx((31.75, 28.8), lane)); v("GND", mx((31.75, 29.65), lane))
    t(N1, [mx((31.75, 28.8), lane), mx((XT - 1.2, Y_LINE), lane), mx((XT, Y_LINE + 1.2), lane), mx((XT, 31.6), lane)],
      W_RF_IN2, layer=1)
    v(N1, mx((XT, 31.6), lane))
    v("GND", mx((XT - 0.65, 30.8), lane)); v("GND", mx((XT + 0.65, 30.8), lane))
    v("GND", mx((34.35, 36.65), lane))
    saw0 = chips["FL%d01" % h]
    t(N1, [mx((XT, 31.6), lane), mx((XT, 35.8), lane), (saw0[0] + (0.4 if lane == 0 else -0.4), saw0[1])], W)
    # ---- the input can to the output can: LNA2's AO down to In2, under both rings, up into the 10 dB pad ----
    O1, Pn = g + "O1", g + "P"
    lna2 = chips["U%d03" % h]
    if lane == 0:
        ao = (lna2[0] - 0.2, lna2[1] + 0.4)                              # AO, rot 0
        va = (22.3, 39.75)
        t(O1, [ao, (22.3, ao[1]), va], W)
        sa = (21.45, 39.75)
    else:
        ao = (lna2[0] + 0.2, lna2[1] - 0.4)                              # AO, rot 180: on top, the supply below it
        va = (58.4, 39.75)
        t(O1, [ao, (58.4, ao[1]), va], W)
        sa = (57.55, 39.6)
    vb = mx((22.3, 43.45), lane)
    v(O1, va); v("GND", sa)
    t(O1, [va, vb], W_RF_IN2, layer=1)
    v(O1, vb); v("GND", mx((21.45, 43.45), lane) if lane == 0 else (58.55, 43.45))
    # (the shunt R_P1 lies 0.7 mm below the ring's parts keep-out, gen/placement.KEEPOUTS)
    parts["R_P1"] = {O1: mx((22.3, 44.15), lane), "GND": mx((23.32, 44.15), lane)}
    parts["R_P2"] = {O1: mx((22.3, 45.08), lane), Pn: mx((22.3, 46.1), lane)}
    parts["R_P3"] = {Pn: mx((22.3, 47.4), lane), "GND": mx((22.3, 48.42), lane)}
    saw2 = chips["FL%d03" % h]
    t(O1, [vb, mx((22.3, 45.08), lane)], W)
    t(Pn, [mx((22.3, 46.1), lane), mx((22.3, 47.4), lane), (saw2[0] + (-0.4 if lane == 0 else 0.4), saw2[1])], W)
    t("GND", [mx((23.32, 44.15), lane), mx((23.95, 43.5), lane)], W_GND); v("GND", mx((23.95, 43.5), lane))
    if lane == 1:
        # (Pod layout agent 23, 2026-12-10, placement 9f) R803's ground via 0.7 mm west of its pad, not 0.68 mm south:
        # Q501's tab (board y 54.95-56.95) lies under the old spot (board (57.7, 55.1))
        t("GND", [(57.7, 48.42), (57.0, 48.42)], W_GND); v("GND", (57.0, 48.42))
    else:
        t("GND", [mx((22.3, 48.42), lane), mx((22.3, 49.1), lane)], W_GND); v("GND", mx((22.3, 49.1), lane))
    # ---- out of the output can: LNA4's AO up to the 33 pF, up to In2 at the can's corner (lane 1: turned) ----
    O3, D = g + "O3", g + "D"
    lna4 = chips["U%d05" % h]
    ao4 = (lna4[0] + 0.2, lna4[1] - 0.4) if lane == 0 else (lna4[0] - 0.2, lna4[1] + 0.4)
    parts["C_OUT"] = {O3: pr((33.8, 45.48), lane, yc1), D: pr((33.8, 44.52), lane, yc1)}
    t(O3, [ao4, pr((33.8, 45.48), lane, yc1)], W)
    exit_ = pr((33.8, 43.6), lane, yc1)
    # P30: on F.Cu inside the can to a via 0.8 mm inside its bottom wall, from where In2 (sampler_d) passes under the
    # wall between a GND via either side (lane 0 down the can's east side, 1.0 mm east of LNA4's pins, as S2g's
    # variant b at x 34.5, here 34.6 for LNA4's supply (stage); lane 1 straight down from the 33 pF, 0.8 mm west so its
    # east GND via clears the clip pad SH823 at x 46.35)
    dpad = pr((33.8, 44.52), lane, yc1)
    if lane == 0:
        exit_ = (34.6, 51.6)
        t(D, [dpad, (34.6, dpad[1]), exit_], W)
    else:
        exit_ = (45.4, 51.6)
        t(D, [dpad, (dpad[0], 50.8), exit_], W)
    v(D, exit_)
    v("GND", (exit_[0] - 0.65, 52.4)); v("GND", (exit_[0] + 0.65, 52.4))
    if lane == 0:
        v("GND", (34.6, 43.25))
    else:
        v("GND", (47.0, 51.4))
    return parts, cu, exit_


# ---- the samplers and their clocks --------------------------------------------------------------------------------
# The ADCLK944 (U103, rot 90 at (40, 64.5)) drives four outputs: Q0 on its left (flip-flop A, far left), Q1 at its top
# left (sampler 0), Q2 at its top right (flip-flop B, far right), Q3 on its right (sampler 1).  Each sampler now faces
# its own output with its CLK pins down: U710 at rot 0 above-left of the fanout, U810 at rot 0 above-right of it (the
# reference buffer moved 2 mm right to let Q3 by); D to the left, fed from In2, Q to the right, to the RX mux.
# Q1 and Q3 are laid on the top layer by plan, each
# leg's 100 ohm pull-down at the driver's end and its 100 pF block at the sampler's end.  Q0 and Q2 cannot reach their
# flip-flops on the top layer (Q0 would cross flip-flop A's D input or its legs; Q2 sampler 1's clock): their pull-downs
# stand at the pins, then each leg drops to In2 (rev A's Q0 did), which the router finishes.
# A pull-down's signal pad on a leg 0.5 mm from the other leg is set 0.27 mm off its leg's centre line, away from the
# other: centred on it, the pad came 0.13 mm from the other leg.
SAMPLER = {0: (34.6, 57.0, 0), 1: (47.0, 58.6, 0)}
MUX = {0: (40.6, 54.6, 270), 1: (54.5, 58.4, 270)}
U901_AT = (40.0, 46.4, 0)          # 2 mm up the corridor (2026-11-24): the RX mux's A0 pins need a way up under it


def clocks(pin):
    """The planned clock legs, their parts and the sampler's D feeds' ends.  pin(ref, num) -> (x, y) of a placed pad.
    Returns (parts, copper)."""
    parts, cu = {}, []

    def t(net, pts, w, layer=0):
        cu.append(("track", net, layer, pts, w))

    def v(net, p):
        cu.append(("via", net, p))
    # Q1 -> U710's CLK (bottom): an S, P's run 1.5 mm below N's
    p_q, n_q = pin("U103", "12"), pin("U103", "11")          # CLK_S0_P (39.25, 63.04), CLK_S0_N (39.75, 63.04)
    p_c, n_c = pin("U710", "6"), pin("U710", "7")            # CLK, CLK_N (34.35 / 34.85, 58.46)
    yP, yN = p_q[1] - 1.44, p_q[1] - 2.94                    # 61.6, 60.1
    xr_p, xb_p = p_q[0] - 1.95, p_c[0] + 1.45                # the pull-down at 37.3, the block at 35.8
    xr_n, xb_n = n_q[0] - 1.45, n_c[0] + 1.45                # 38.3, 36.3
    if Q2_SIDE:                                   # (R116 0.1 mm west: R114's courtyard, west of Q2's P leg, clears it)
        xr_n -= 0.1
    parts["R115"] = {"CLK_S0_P": (xr_p, yP), "GND": (xr_p, yP + 1.02)}
    parts["C723"] = {"CLK_S0_P": (xb_p + 0.48, yP), "G0_CK": (xb_p - 0.48, yP)}
    parts["R116"] = {"CLK_S0_N": (xr_n, yN), "GND": (xr_n, yN - 1.02)}
    parts["C724"] = {"CLK_S0_N": (xb_n + 0.48, yN), "G0_CKB": (xb_n - 0.48, yN)}
    t("CLK_S0_P", [p_q, (p_q[0], yP), (xb_p + 0.48, yP)], W_CLK)
    t("G0_CK", [(xb_p - 0.48, yP), (p_c[0], yP), p_c], W_CLK)
    t("CLK_S0_N", [n_q, (n_q[0], yN), (xb_n + 0.48, yN)], W_CLK)
    t("G0_CKB", [(xb_n - 0.48, yN), (n_c[0], yN), n_c], W_CLK)
    t("GND", [(xr_p, yP + 1.02), (xr_p, yP + 1.7)], W_GND); v("GND", (xr_p, yP + 1.7))
    if Q2_SIDE:                                   # (R114 turned: R116's ground runs on to R114's ground pad and its via)
        g14 = pin("U103", "10")[0] - 1.15                    # R114's ground pad (below)
        t("GND", [(xr_n, yN - 1.02), (g14, yN - 1.02), (g14, yN - 0.7)], W_GND)
    else:
        t("GND", [(xr_n, yN - 1.02), (xr_n + 0.75, yN - 1.02)], W_GND); v("GND", (xr_n + 0.75, yN - 1.02))
    # Q3 -> U810's CLK (bottom): out to the right along the pins' axis (P steps up 0.65 mm once clear of the pin row,
    # so the two blocks can stand stacked), then up into the CLK pins; P inside, N outside
    p_q, n_q = pin("U103", "7"), pin("U103", "6")            # CLK_S1_P (41.46, 64.25), CLK_S1_N (41.46, 64.75)
    p_c, n_c = pin("U810", "6"), pin("U810", "7")            # (46.75, 60.06), (47.25, 60.06)
    yP = p_q[1] - 0.65                                       # 63.6
    xs = p_q[0] + 1.44                                       # 42.9: the straight run out of the pin
    xb = 45.0                                                # both blocks
    parts["R117"] = {"CLK_S1_P": (xs + 0.65, yP), "GND": (xs + 0.65, yP - 1.02)}
    parts["R118"] = {"CLK_S1_N": (43.0, n_q[1] + 0.27), "GND": (43.0, n_q[1] + 1.29)}
    parts["C823"] = {"CLK_S1_P": (xb - 0.48, yP), "G1_CK": (xb + 0.48, yP)}
    parts["C824"] = {"CLK_S1_N": (xb - 0.48, n_q[1]), "G1_CKB": (xb + 0.48, n_q[1])}
    t("CLK_S1_P", [p_q, (xs, p_q[1]), (xs + 0.65, yP), (xb - 0.48, yP)], W_CLK)
    t("G1_CK", [(xb + 0.48, yP), (p_c[0], yP), p_c], W_CLK)
    t("CLK_S1_N", [n_q, (xb - 0.48, n_q[1])], W_CLK)
    t("G1_CKB", [(xb + 0.48, n_q[1]), (n_c[0], n_q[1]), n_c], W_CLK)
    t("GND", [(xs + 0.65, yP - 1.02), (xs + 0.65, yP - 1.7)], W_GND); v("GND", (xs + 0.65, yP - 1.7))
    t("GND", [(43.0, n_q[1] + 1.29), (43.0, n_q[1] + 1.97)], W_GND); v("GND", (43.0, n_q[1] + 1.97))
    # Q2's start: up out of the pins, a pull-down on each leg, each leg to its own via (In2 from there)
    p_q, n_q = pin("U103", "10"), pin("U103", "9")           # Q2 (40.25, 63.04), Q2_N (40.75, 63.04)
    if Q2_SIDE:
        # (agent 23f, 2026-12-17; S6 row 7's option (b) v2, the coordinator's 00:1x ruling) the legs coupled out of the
        # pins: N necked 0.1 mm west past its pad's toe (0.20 mm gap, P straight up its pin's axis) and up beside P to
        # 0.35 mm short of its via; P's via 0.45 mm east of its pin, where DET_CLK's tap (taps()) stood off it until now,
        # so the tap and its parts keep their places; N's via 0.65 mm south of it, under R132's pad's corner.  Each
        # leg's In2 stub laid here, from its via to the lane's two legs' start (0.30 mm apart, 0.3 mm east of P's via),
        # so the lane leaves the vias coupled.  R114 turned, its signal pad 0.12 mm west of P's axis (0.16 mm from N),
        # its ground pad on R116's ground and the via north of it; R113's signal pad 0.2 mm east of N's axis.  A ground
        # via within 0.95 mm of each signal via, so routes.grid_return_vias lays none round them (optb3's took
        # G1_INJP's row and moved LOOP0's lane).
        xv, yv, xn, yn = p_q[0] + 0.45, 58.6, n_q[0] + 0.05, 59.3     # (v2c: N's via 0.05 south, 0.155 mm off R132.1's pad box)
        xs = xv + 0.3                                            # the lane's start (In2)
        parts["R114"] = {"CLK_Q2P": (p_q[0] - 0.13, 59.4), "GND": (p_q[0] - 1.15, 59.4)}
        parts["R113"] = {"Net-(U103-Q2_N)": (n_q[0] + 0.1, 61.8), "GND": (n_q[0] + 1.12, 61.8)}
        t("CLK_Q2P", [p_q, (p_q[0], 59.4), (p_q[0], 58.9), (p_q[0] + 0.2, 58.7), (xv, 58.7), (xv, yv)], W_CLK)
        v("CLK_Q2P", (xv, yv))
        t("Net-(U103-Q2_N)", [n_q, (n_q[0], n_q[1] - 0.494), (n_q[0] - 0.1, n_q[1] - 0.594), (n_q[0] - 0.1, 61.8),
                              (n_q[0] - 0.1, 59.6), (xn, 59.45), (xn, yn)], W_CLK)
        v("Net-(U103-Q2_N)", (xn, yn))
        t("CLK_Q2P", [(xv, yv), (xv + 0.15, yv + 0.15), (xs, yv + 0.15)], W_IN2, 1)
        t("Net-(U103-Q2_N)", [(xn, yn), (xs, yv + 0.45)], W_IN2, 1)
        t("GND", [(p_q[0] - 1.15, 59.4), (p_q[0] - 1.05, 58.6)], W_GND); v("GND", (p_q[0] - 1.05, 58.6))
        # (v2c) C739's ground (B.Cu, under R114) tied on B.Cu to that via, as b507k's fan-out tied it: planned, its fan-out
        # no longer lays a via of its own at (69.7, 79.7) on G1_VT's B.Cu row (v2's plan test: G1_VT refused, then G1_INJN
        # and DET_CLK_DECL)
        c739 = pin("C739", "2")
        t("GND", [c739, (p_q[0] - 1.15, c739[1]), (p_q[0] - 1.05, 58.6)], W_GND, 2)
        v("GND", (xv, yv - 0.8)); v("GND", (xn + 0.5, yn + 0.8))
        t("GND", [(n_q[0] + 1.12, 61.8), (42.3, 61.15)], W_GND); v("GND", (42.3, 61.15))
    else:
        parts["R114"] = {"CLK_Q2P": (p_q[0], 59.4), "GND": (p_q[0] + 1.02, 59.4)}
        parts["R113"] = {"Net-(U103-Q2_N)": (n_q[0] + 0.27, 61.8), "GND": (n_q[0] + 1.29, 61.8)}
        t("CLK_Q2P", [p_q, (p_q[0], 58.6)], W_CLK); v("CLK_Q2P", (p_q[0], 58.6))
        t("Net-(U103-Q2_N)", [n_q, (n_q[0], 60.85)], W_CLK); v("Net-(U103-Q2_N)", (n_q[0], 60.85))
        # R114's ground via straight below its pad (2026-11-24): beside it, at (41.95, 59.4), it came 0.135 mm from R814
        t("GND", [(p_q[0] + 1.02, 59.4), (p_q[0] + 1.02, 60.15)], W_GND); v("GND", (p_q[0] + 1.02, 60.15))
        t("GND", [(n_q[0] + 1.29, 61.8), (42.3, 61.15)], W_GND); v("GND", (42.3, 61.15))
    # Q0's start: out to the left along the pins' axis, a pull-down on each leg, each leg to its own via
    p_q, n_q = pin("U103", "15"), pin("U103", "14")          # Q0 (38.54, 64.75), Q0_N (38.54, 64.25)
    parts["R112"] = {"Net-(U103-Q0_N)": (36.3, n_q[1] - 0.27), "GND": (36.3, n_q[1] - 1.29)}
    parts["R111"] = {"CLK_Q0P": (37.3, p_q[1] + 0.27), "GND": (37.3, p_q[1] + 1.29)}
    t("Net-(U103-Q0_N)", [n_q, (35.2, n_q[1])], W_CLK); v("Net-(U103-Q0_N)", (35.2, n_q[1]))
    t("CLK_Q0P", [p_q, (36.6, p_q[1]), (36.2, 65.2)], W_CLK); v("CLK_Q0P", (36.2, 65.2))
    t("GND", [(36.3, n_q[1] - 1.29), (35.6, n_q[1] - 1.29)], W_GND); v("GND", (35.6, n_q[1] - 1.29))
    t("GND", [(37.3, p_q[1] + 1.29), (37.3, p_q[1] + 1.97)], W_GND); v("GND", (37.3, p_q[1] + 1.97))
    # the squarer's OUT1- (U101.10) to its DC block C106 (the six-layer round): straight up out of the pin past OUT2-'s
    # pin (9) and only then across to the block.  routes.pair_lines_by_plan had laid it straight from the pin's short
    # stub to the block, across in front of pin 9, and REF_OUT2N was walled in at the pin in every seed.  OUT2- leaves
    # by a via in the room that makes, above its own pin (REF_MON's receiver U105 is 20 mm off, on the bottom).
    o1m, o2m = pin("U101", "10"), pin("U101", "9")
    blk = max((pin("C106", "1"), pin("C106", "2")), key=lambda q: q[1])     # the block's pad toward the squarer
    yk = blk[1] + 0.73
    t("SQ_N", [o1m, (o1m[0], yk), blk], W_CLK)
    t("REF_OUT2N", [o2m, (o2m[0], o2m[1] - 1.3)], 0.2); v("REF_OUT2N", (o2m[0], o2m[1] - 1.3))
    return parts, cu


# ---- round seven's taps on the fast lines (2026-11-25) -----------------------------------------------------------
# A pick-off resistor on a 3.75 GHz clock leg or a sampler's D feed, placed by the rules, stood 9-11 mm off its line
# (the router then ran the leg to it and back: Q2's leg left In2 for a 50 mm detour).  Each tap now stands on the
# bottom right at a via the line already has (the leg's In2 escape, the D feed's via beside the pin), its line pad
# 0.95 mm from the via, so the line carries the resistor's pad and nothing more; its jack or detector beside it below.
TAP_VIA = 0.95
# (2026-11-26, S1b's 3D model of the ATTIN taps, data/touchstone/fp_taps.s4p, and the coordinator's rule: a tap's line
# pad sits on its line, never on a branch.  Here the line is the via: the pad abuts its ring, 0.5 mm centre to centre,
# 0.005 mm of gap, no stub.  Q2's DET_CLK tap keeps 0.95 mm: nearer, its 49.9 ohm under the far pad would land on R114's
# ground via (clocks()), and the heater R533 lies on B.Cu north of the via)
TAP_PAD = 0.5
# (agent 23f, 2026-12-16) DRONECHIRP_Q2_SIDE=1: S6 row 7's option (b) at U103 (clocks(), taps()); off: as before
Q2_SIDE = __import__("os").environ.get("DRONECHIRP_Q2_SIDE", "0") == "1"


def taps(pin, between):
    """The bottom-side taps: parts {ref: {net: (x, y)}} (all on B.Cu) and their copper.  pin(ref, num) -> (x, y);
    between(a, b) -> the two-pad part with one pad on net a and the other on b (the parts are found by their nets, not
    their numbers, which move whenever a sheet gains a part)."""
    parts, cu = {}, []

    def t(net, pts, w=W_CLK):
        cu.append(("track", net, 2, pts, w))
    # Q2 (flip-flop B's clock): DET_CLK's 470 ohm east of the leg's via, its 49.9 ohm below, the 10 nF on to U107
    x2, y2 = pin("U103", "10")[0], 58.6                       # the via (clocks(): Q2's escape)
    a = (x2 + TAP_VIA, y2)
    if Q2_SIDE:                                   # (P's via 0.45 mm east of its pin, under the old tap pad's line; R114's
        x2 = pin("U103", "10")[0] + 0.45          # ground via gone west, so the tap's pad abuts the via as every other
        a = (x2 + TAP_PAD, y2)                    # tap's: TAP_PAD, no stub; a, and so the tap's parts, as before)
    tn = (a[0] + 1.02, y2)
    parts[between("CLK_Q2P", "DET_CLK_T")] = {"CLK_Q2P": a, "DET_CLK_T": tn}
    parts[between("DET_CLK_T", "GND")] = {"DET_CLK_T": (tn[0], y2 + 1.17), "GND": (tn[0], y2 + 2.19)}
    parts[between("DET_CLK_T", "DET_CLK_IN")] = {"DET_CLK_T": (tn[0] + 1.17, y2 + 1.17), "DET_CLK_IN": (tn[0] + 2.13, y2 + 1.17)}
    t("CLK_Q2P", [(x2, y2), a])
    t("DET_CLK_T", [tn, (tn[0], y2 + 1.17), (tn[0] + 1.17, y2 + 1.17)])
    n_q = pin("U103", "9")
    t("GND", [(tn[0], y2 + 2.19), (n_q[0] + 1.55, 61.15)], W_GND)   # R113's ground via (clocks())
    # Q0 (flip-flop A's clock): J103's 470 ohm west of the leg's via (J103 beside it, gen/placement)
    v0 = (36.2, 65.2)                                         # clocks(): Q0's escape via
    a = (v0[0] - TAP_PAD, v0[1])
    parts[between("CLK_Q0P", "TP_CLK_3G75")] = {"CLK_Q0P": a, "TP_CLK_3G75": (a[0] - 1.02, v0[1])}
    t("CLK_Q0P", [v0, a])
    # the samplers' D feeds: J702's 470 ohm west of sampler 0's D via; J802's straight north of sampler 1's (until
    # 2026-11-26 0.86 mm east of it, off a B.Cu keep-out over the feed's own In2 run that the four-layer board had; on six
    # layers In3's fill is that run's near reference and routes.revb_copper keeps In3 clear, not B.Cu)
    for lane, dx, dy, ox in ((0, -1, 0, 0.0), (1, 0, -1, 0.0)):
        d = pin("U%d10" % (7 + lane), "2")
        vd = (d[0] - 1.05, d[1])                              # sampler_d(): the via beside D
        a = (vd[0] + dx * TAP_PAD + ox, vd[1] + dy * TAP_PAD)
        try:
            parts[between("G%d_D" % lane, "TP_G%d_D" % lane)] = {"G%d_D" % lane: a, "TP_G%d_D" % lane: (a[0] + dx * 1.02, a[1] + dy * 1.02)}
        except (AssertionError, StopIteration):
            # RC3 (netlist rc3_2, list N row 10; Pod layout agent 10, 2026-12-01): the tap's 1 k now ends on G%d_TPD and a
            # 100 pF in series follows it on the same line, end to end (pad to pad 1.17 mm), to TP_G%d_D
            p_, q_ = (a[0] + dx * 1.02, a[1] + dy * 1.02), (a[0] + dx * 2.19, a[1] + dy * 2.19)
            parts[between("G%d_D" % lane, "G%d_TPD" % lane)] = {"G%d_D" % lane: a, "G%d_TPD" % lane: p_}
            parts[between("G%d_TPD" % lane, "TP_G%d_D" % lane)] = {"G%d_TPD" % lane: q_,
                                                                  "TP_G%d_D" % lane: (a[0] + dx * 3.21, a[1] + dy * 3.21)}
            t("G%d_TPD" % lane, [p_, q_], W)
        t("G%d_D" % lane, [vd, a], W)
    return parts, cu


def sampler_d(lane, exit_, d_pin):
    """The chain's last stretch: from the output can's exit via (front_end) along In2 to a via beside the sampler's D
    pin, then into D along its axis."""
    cu = []
    vd = (d_pin[0] - 1.05, d_pin[1])                          # D faces left (both samplers at rot 0)
    # (P30, 2026-11-26: from the tunnel's start, 0.8 mm inside the output can's bottom wall, straight down under it;
    # the rest is fenced by routes.p30_fence_vias)
    if lane == 0:
        pts = [exit_, (exit_[0], 53.45), (exit_[0] + 0.15, 53.6), (vd[0], 55.6), vd]
        g = (vd[0] - 0.8, vd[1] - 0.75)
    else:
        pts = [exit_, (exit_[0], 53.0), (vd[0], 53.0 + abs(exit_[0] - vd[0])), vd]
        g = (vd[0] - 0.8, vd[1] - 0.75)
    cu.append(("track", "G%d_D" % lane, 1, pts, W_RF_IN2))
    cu.append(("via", "G%d_D" % lane, vd))
    cu.append(("via", "GND", g))
    cu.append(("track", "G%d_D" % lane, 0, [vd, d_pin], W))
    return cu


def mux_lines(pin):
    """Each sampler's outputs, from their coupling capacitors to its RX mux (U711, U811; at rot 270 their B0 pins, 14 =
    MQB and 15 = MQ, face down).  The capacitors' order (MQ's above MQB's) and the pins' (MQB west of MQ) make the two
    lines cross once, so each line changes layer twice (2026-11-26, the pair-skew fix: until then MQ alone dropped to
    an inner layer and MQB ran straight on the top, 31 and 45 ps apart): MQ crosses on In2, MQB on In3, the two inner
    runs and their vias about equal, the rest matched by gen/tune.py in delay.  Lane 1: MQ drops through a via between
    Q501's emitter and collector pads (that heater transistor lies under the mux on B.Cu), runs on In2 and comes up
    below pin 15; MQB drops below C831 clear of Q501's base pad and runs on In3 under it to a via below pin 14 (the
    router had taken MQ round three sides of the mux on the top layer and walled LOOP1_P/N in at pins 18 and 19, every
    rev B route).  pin(ref, num) -> (x, y).  Returns the copper."""
    cu = []
    # lane 0 (U711): MQ west over C730's G0_Q pad to a via, east on In2 under the pins, up south-east of pin 15 (the
    # heater R533 lies under the pins on B.Cu: no via there); MQB east out of C731 to a via, west under the capacitors
    # on In3 and back to a via east of C730, up to pin 14
    c_mq, c_mqb = pin("C730", "2"), pin("C731", "2")
    p14, p15 = pin("U711", "14"), pin("U711", "15")
    q1, q2 = (c_mq[0] - 0.93, c_mq[1] - 0.8), (p15[0] + 0.25, p15[1] + 1.35)
    b1, b2 = (c_mqb[0] + 0.72, c_mqb[1] + 0.05), (p14[0] + 0.05, p14[1] + 1.4)
    import rev as _rev
    if _rev.RC3:      # (RC3, Pod layout agent 12: MQB's via 0.1 mm up-left, 0.99 mm off CLK_Q2P's In2 start (item 12 asks
        b1 = (c_mqb[0] + 0.674, c_mqb[1] - 0.05)      # 0.95; it stood 0.88), 0.165 mm off C731's pad; lane 1 the same)
    # (0.15 mm between pin 12's pad and C730's G0_Q pad: 0.49 mm apart, 0.245 mm each side)
    cu.append(("track", "G0_MQ", 0, [c_mq, (c_mq[0] - 0.4, c_mq[1] - 0.555), (q1[0] + 0.2, q1[1] + 0.245), q1], 0.15))
    cu.append(("via", "G0_MQ", q1))
    cu.append(("track", "G0_MQ", 1, [q1, (q2[0] - 0.45, q1[1]), q2], W_CLK))
    cu.append(("via", "G0_MQ", q2))
    cu.append(("track", "G0_MQ", 0, [q2, p15], W_CLK))
    cu.append(("track", "G0_MQB", 0, [c_mqb, b1], W_CLK))
    cu.append(("via", "G0_MQB", b1))
    cu.append(("track", "G0_MQB", 3, [b1, (c_mqb[0] - 0.43, b1[1]), (c_mqb[0] - 0.43, b2[1]), b2], W_CLK))
    cu.append(("via", "G0_MQB", b2))
    cu.append(("track", "G0_MQB", 0, [b2, p14], W_CLK))
    # lane 1 (U811)
    c_mq, c_mqb = pin("C830", "2"), pin("C831", "2")
    p14, p15 = pin("U811", "14"), pin("U811", "15")
    import rev as _rev
    if _rev.RC3:
        # (RC3, Pod layout agent 12, 2026-12-02; S6's P30 rule 1, corrected) lane 1 the image of lane 0: C830 and C831
        # stand where C730 and C731 stand against their mux (gen/rc3_place.LANE1_CAPS), and the same crossing is laid,
        # MQ on In2 and MQB on In3, each about 3.0 mm (lane 0's passed P30 at 101-107 dB on RC2.1; lane 1's 5.4-6.8 mm
        # hops, MQ's via between Q501's pads, gave 83 dB)
        q1, q2 = (c_mq[0] - 0.93, c_mq[1] - 0.8), (p15[0] + 0.25, p15[1] + 1.35)
        b1, b2 = (c_mqb[0] + 0.674, c_mqb[1] - 0.05), (p14[0] + 0.05, p14[1] + 1.4)
        cu.append(("track", "G1_MQ", 0, [c_mq, (c_mq[0] - 0.4, c_mq[1] - 0.555), (q1[0] + 0.2, q1[1] + 0.245), q1], 0.15))
        cu.append(("via", "G1_MQ", q1))
        cu.append(("track", "G1_MQ", 1, [q1, (q2[0] - 0.45, q1[1]), q2], W_CLK))
        cu.append(("via", "G1_MQ", q2))
        cu.append(("track", "G1_MQ", 0, [q2, p15], W_CLK))
        cu.append(("track", "G1_MQB", 0, [c_mqb, b1], W_CLK))
        cu.append(("via", "G1_MQB", b1))
        cu.append(("track", "G1_MQB", 3, [b1, (c_mqb[0] - 0.43, b1[1]), (c_mqb[0] - 0.43, b2[1]), b2], W_CLK))
        cu.append(("via", "G1_MQB", b2))
        cu.append(("track", "G1_MQB", 0, [b2, p14], W_CLK))
        c_mq = None
    if c_mq is None:                                            # (RC3: laid above)
        v1 = None
    else:
        v1 = (c_mq[0] + 0.9, c_mq[1] + 0.33)                    # between Q501's E and C pads: 0.175 mm to each
    if v1 is not None:
        v2 = (p15[0] + 0.1, p15[1] + 1.3)                      # below pin 15, clear of MQB's via and pin 16
        b1 = (c_mqb[0] + 0.35, c_mqb[1] + 1.02)                # below C831, 0.3 mm off Q501's base pad (B.Cu)
        b2 = (p14[0], p14[1] + 1.0)                            # below pin 14, 0.27 mm off Q501's base pad
        cu.append(("track", "G1_MQ", 0, [c_mq, v1], W_CLK))
        cu.append(("via", "G1_MQ", v1))
        cu.append(("track", "G1_MQ", 1, [v1, (v1[0] + 0.45, v1[1]), (p15[0], v1[1] + p15[0] - v1[0] - 0.45),
                                          (p15[0], v2[1] - 0.1), v2], W_CLK))
        cu.append(("via", "G1_MQ", v2))
        cu.append(("track", "G1_MQ", 0, [v2, p15], W_CLK))
        cu.append(("track", "G1_MQB", 0, [c_mqb, b1], W_CLK))
        cu.append(("via", "G1_MQB", b1))
        cu.append(("track", "G1_MQB", 3, [b1, (b1[0] + 0.85, b1[1] + 0.85), (b2[0], b1[1] + 0.85), b2], W_CLK))
        cu.append(("via", "G1_MQB", b2))
        cu.append(("track", "G1_MQB", 0, [b2, p14], W_CLK))
    # LOOP0_P (pin 19) and LOOP0_N (18) of U711 drop straight down to a via each, below heater R533's bottom pad (no
    # via may stand under the pins) and east of the sampler crossing's vias; the router goes on from the vias as a
    # pair (2026-11-26: routed from the pins, whichever leg went first walled the other's pin in)
    q18, q19 = pin("U711", "18"), pin("U711", "19")
    vp, vn = (q19[0], q19[1] + 1.4), (q18[0] - 0.15, q18[1] + 1.8)     # (vp 0.69 mm off G1_INJP's planned via)
    cu.append(("track", "LOOP0_P", 0, [q19, vp], W_CLK))
    cu.append(("track", "LOOP0_N", 0, [q18, (q18[0], vn[1] - 0.15), vn], W_CLK))
    cu += [("via", "LOOP0_P", vp), ("via", "LOOP0_N", vn)]
    # LOOP1_P (pin 19, the outer) and LOOP1_N (18) leave as a pair, P turning east first and N below it: the router had
    # run N east under pin 19 and walled P in (every rev B route, pin 19 in 47 cells).  The router goes on from the ends.
    p18, p19 = pin("U811", "18"), pin("U811", "19")
    cu.append(("track", "LOOP1_P", 0, [p19, (p19[0], p19[1] + 0.4), (p19[0] + 1.05, p19[1] + 0.4)], W_CLK))
    cu.append(("track", "LOOP1_N", 0, [p18, (p18[0], p18[1] + 0.8), (p19[0] + 1.05, p18[1] + 0.8)], W_CLK))
    return cu


def u104_supply(pin):
    """The reference buffer's VDD (U104 pin 5, +3V3_RF) to its 100 nF underneath (C133, on B.Cu): a via 0.74 mm below the
    pin, between the IN0_P line and R119, and a stub on B.Cu into C133's pad.  Its fan-out had found no via spot there,
    and the router's VAC_REF line then ran under the stub's end: +3V3_RF walled in at pin 5 in nearly every rev B route
    and even with nothing else routed (2026-11-24).  pin(ref, num) -> (x, y)."""
    p5, c1 = pin("U104", "5"), pin("C133", "1")
    v = (p5[0], p5[1] + 0.74)
    return [("track", "+3V3_RF", 0, [p5, v], W), ("via", "+3V3_RF", v), ("track", "+3V3_RF", 2, [v, c1], W)]


def gtp_escapes(pin):
    """The two GTP transmit pairs out of J1 (bottom side) to a via pair each (2026-11-26, the pair-skew fix: routed as
    pairs, P's own escape had walled N's pin in).  TX0 (pins 6, 8) goes north on B.Cu to two vias in the 1.8 mm between
    the 5 V shunt R497's pads (F.Cu above), each 0.6 mm or more from them; TX1 (pins 10, 12) goes south, between J1's two
    rows, to two vias clear of the row (R497's pad 2 stands over its north side).  The router goes on from the vias as a
    pair.  Each leg's stub and via are mirror images of its partner's.  pin(ref, num) -> (x, y)."""
    cu = []
    p6, p8, p10, p12 = pin("J1", "6"), pin("J1", "8"), pin("J1", "10"), pin("J1", "12")
    top = p6[1] - 0.725                                          # the row's pads' north end
    v0p, v0n = (p6[0] - 0.53, top - 0.725), (p8[0] - 0.43, top - 1.025)
    cu.append(("track", "TX0_P", 2, [p6, (p6[0], top - 0.195), v0p], 0.2))
    cu.append(("track", "TX0_N", 2, [p8, (p8[0], top - 0.595), v0n], 0.2))
    cu += [("via", "TX0_P", v0p), ("via", "TX0_N", v0n)]
    bot = p10[1] + 0.725                                         # their south end
    v1p, v1n = (p10[0] - 0.15, bot + 0.705), (p12[0] + 0.05, bot + 0.955)
    cu.append(("track", "TX1_P", 2, [p10, v1p], 0.2))
    cu.append(("track", "TX1_N", 2, [p12, (p12[0], bot + 0.305), v1n], 0.2))
    cu += [("via", "TX1_P", v1p), ("via", "TX1_N", v1n)]
    # P2C_CLK (pins 33, 35, the odd row): both south on B.Cu in the 1.1 mm between S_F9PB_SCL's track (x 45.8) and the
    # row's next pins, P's via 0.5 mm west of its line at 8.5 mm, N's 9.2 mm down (the vias 0.86 mm apart, as rev B's
    # first route had them).  Routed as a pair from J1, P's via at the channel's foot had walled N's pin in (round A
    # and three of round B's routes).
    p33, p35 = pin("J1", "33"), pin("J1", "35")
    vcp, vcn = (p33[0] - 0.55, p33[1] + 8.5), (p35[0], p35[1] + 9.2)    # (P's 0.185 mm off U404's EP tab)
    import rev as _rev
    if _rev.RC3:
        # (Pod layout agent 17, 2026-12-09) both legs 0.6 mm west from 5.55 mm below the pins (past ISNS_PLL's via at
        # (44.1, 15.2)), so the east half of U404's exposed pad, straight over them, takes its ground vias (checks.py
        # ep_vias: 0 of the TPS7A94's 4 with the legs under the pad's middle); N's via 0.6 mm and P's 0.1 mm west with them
        j, s_ = 5.55, 0.6                    # (0.5 left the pad room for three, r3; 0.7 put N on P's via, r4)
        vcp, vcn = (p33[0] - 0.65, p33[1] + 8.5), (p35[0] - s_, p35[1] + 9.2)
        cu.append(("track", "P2C_CLK_P", 2, [p33, (p33[0], p33[1] + j), (p33[0] - s_, p33[1] + j + s_),
                                              (p33[0] - s_, p33[1] + 8.0), vcp], 0.15))
        cu.append(("track", "P2C_CLK_N", 2, [p35, (p35[0], p35[1] + j), (p35[0] - s_, p35[1] + j + s_), vcn], 0.15))
    else:
        cu.append(("track", "P2C_CLK_P", 2, [p33, (p33[0], p33[1] + 8.0), vcp], 0.15))
        cu.append(("track", "P2C_CLK_N", 2, [p35, vcn], 0.15))
    cu += [("via", "P2C_CLK_P", vcp), ("via", "P2C_CLK_N", vcn)]
    # REFCLK (pins 13, 15): as rev B's first route had them (DRC-clean there): P south 3.3 mm to its via; N north round
    # its own pin, east 1.2 mm and south between the rows to its via 2.4 mm east of P's.  The router walled N's pin in
    # (round A, round B's first runs: 165 steps from J1.15)
    p13, p15 = pin("J1", "13"), pin("J1", "15")
    vrp, vrn = (p13[0] + 0.45, p13[1] + 3.3), (p15[0] + 2.35, p15[1] + 3.2)
    # (RC3, Pod layout agent 12, trial f9) N's via 0.5 mm further east and 0.3 mm south, off the mouth of the escape, where
    # S_TX_EN's pin via (gen/routes.PIN_VIAS_RC3, U401.3) now stands beside J1.17's and J1.19's
    import rev as _rev
    n_end = [(p15[0] + 2.35, p15[1] + 3.0), (p15[0] + 2.85, p15[1] + 3.5)] if _rev.RC3 else [vrn]
    if _rev.RC3:
        vrn = n_end[-1]
    cu.append(("track", "REFCLK_P", 2, [p13, (p13[0] + 0.05, p13[1] + 0.9), (p13[0] + 0.45, p13[1] + 1.3), vrp], 0.2))
    cu.append(("track", "REFCLK_N", 2, [p15, (p15[0] - 0.05, p15[1] - 1.3), (p15[0] + 0.15, p15[1] - 1.5),
                                       (p15[0] + 1.35, p15[1] - 1.5), (p15[0] + 1.95, p15[1] - 0.9),
                                       (p15[0] + 1.95, p15[1] + 0.9), (p15[0] + 2.35, p15[1] + 1.3)] + n_end, 0.15))
    cu += [("via", "REFCLK_P", vrp), ("via", "REFCLK_N", vrn)]
    # RX0 (pins 5, 7) and RX1 (pins 9, 11), the odd row: each leg straight south on B.Cu 1.2 mm past its pad's end, so
    # no leg can cross under its neighbour's pin (pod fix agent 2, 2026-11-26: rw2 and rw3 both left RX1_P walled in at
    # J1.9 by RX0_N's diagonal under it)
    # and then 0.7 mm on the diagonal toward the muxes (south-east), each pair's P (west, outer) turning 0.207 mm lower
    # so the diagonals stay 0.5 mm apart: the router goes on from ends side by side, heading away (the first try, with
    # straight stubs only, had each pair's first leg turn across its second's stub end)
    for net, num, d in (("RX0_P", "5", 0.207), ("RX0_N", "7", 0.0), ("RX1_P", "9", 0.207), ("RX1_N", "11", 0.0)):
        p = pin("J1", num)
        yb = p[1] + 1.925 + d
        cu.append(("track", net, 2, [p, (p[0], yb), (p[0] + 0.707, yb + 0.707)], 0.2))
    return cu


def power_entry(pin):
    """The 5 V entry from J1 (2026-11-26, S3's DC analysis: +5V_SZG ran 0.3 mm on In2 and ISNS_5V 0.15 mm on F.Cu at
    1.94 A, 76-79 C over IPC-2152, through single 0.25 mm vias).  +5V_SZG: a B.Cu pour from J1's pin 2 west under the
    PTC (F401), a F.Cu pour round the PTC's pad 1, three vias between them in the gap between the PTC's pads; ISNS_5V: a
    F.Cu pour from the PTC's pad 2 to the shunt R497's pad 1.  ("zone", net, layer, [points]) pours connect their pads
    solidly.  pin(ref, num) -> (x, y)."""
    j2, f1, f2, r1 = pin("J1", "2"), pin("F401", "1"), pin("F401", "2"), pin("R497", "1")
    xv = (f1[0] + f2[0]) / 2.0                                  # between the PTC's pads: 0.5 mm from each
    cu = [("zone", "+5V_SZG", 2, [(f1[0] - 0.9, f1[1] - 0.85), (j2[0] + 0.2, f1[1] - 0.85), (j2[0] + 0.2, j2[1] - 0.07),
                                  (f1[0] - 0.9, j2[1] - 0.07)]),       # (to y 3.85, over J1 pin 2's upper half: +3V3's
          #                                                               via at (26.5, 4.8) and S_ALERT_N's at (32.2, 4.3)
          #                                                               stand below)
          ("zone", "+5V_SZG", 0, [(f1[0] - 0.9, f1[1] - 1.15), (xv + 0.45, f1[1] - 1.15), (xv + 0.45, f1[1] + 1.15),
                                  (f1[0] - 0.9, f1[1] + 1.15)]),
          ("zone", "ISNS_5V", 0, [(f2[0] - 0.6, f2[1] - 1.0), (r1[0] + 0.6, r1[1] - 1.0), (r1[0] + 0.6, r1[1] + 1.0),
                                  (f2[0] - 0.6, f2[1] + 1.0)])]
    for dy in (-0.65, 0.0, 0.65):
        cu.append(("via", "+5V_SZG", (xv, f1[1] + dy)))
    return cu


def keepouts(parts, cu, side_pad=0.12):
    """Boxes (x0, y0, x1, y1, layers) the placer keeps parts' courtyards out of: every planned via (both sides) and every
    planned top-layer track (top side) that does not end on the part's own pads."""
    out = []
    for c in cu:
        if c[0] == "via":
            x, y = c[2]
            out.append((x - 0.3, y - 0.3, x + 0.3, y + 0.3, "FB"))
        elif c[2] == 0:
            pts, w = c[3], c[4]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                h = w / 2 + side_pad
                out.append((min(x0, x1) - h, min(y0, y1) - h, max(x0, x1) + h, max(y0, y1) + h, "F"))
    return out


def escapes(pin):
    """Planned escapes for pins the router walled in, the same way, in every seed of the first six-layer campaign
    (2026-11-25): a short track out of the pin and a via, at a spot clear of the planned copper, every pad (0.2 mm) and
    1.2 mm off the In2 50 ohm lines (scratch viaspot.py on the planned board); the router joins the vias on In3.
    Returns copper."""
    cu = []

    def t(net, pts, w, layer=0):
        cu.append(("track", net, layer, pts, w))

    def v(net, p):
        cu.append(("via", net, p))

    def esc(ref, num, net, offs, layer=0, w=0.2):
        p = pin(ref, num)
        pts = [p] + [(p[0] + dx, p[1] + dy) for dx, dy in offs]
        t(net, pts, w, layer)
        v(net, pts[-1])
    # lane 1's injection: each of its three pads walled in on F.Cu among the RX mux's and sampler's lines
    esc("R813", "1", "G1_INJP", [(0.0, -0.55)])
    # (Pod layout agent 23, 2026-12-10, placement 9f) north-west of C827.1, at board (55.30, 60.20), not south: Q501's drain
    # pin lies under the old spot, and its tab tie runs north from that pin along x 56.5
    esc("C827", "1", "G1_INJP", [(-0.65, -0.71)])
    esc("C825", "2", "G1_INJP", [(0.0, 1.55)])
    # the PLL's PLL_CSB (U102.24, top row): its fan-out had no via, and the decoupling's vias under the PLL (2026-11-26,
    # gen/decap_plan) left its pin a 0.8 mm pocket between pin 26's +3V3_PLL via and RFoutA's line: a via in it
    # (Pod layout agent 19, 2026-12-09; tools/rc3/clk_clear.py, the coordinator's ruling: a switching net within 0.5 mm
    # of a clock, near parallel, for 1.0 mm or more fails) RC3: PLL_CSB leaves the pin's pad at 45 degrees, away from
    # RFoutAP's line on pin 23 (straight up it ran 1.4 mm beside it, 0.33 mm off), to the same via; U102.24 is not fanned
    # out (routes.NO_FAN_PINS).  SPI_MOSI's fan-out on pin 17 ran 1.9 mm beside RFoutBM's line (pin 18, 0.32 mm off): a
    # planned escape that steps 0.18 mm away from it past the pad, to the fan-out's own via spot (44.38, 80.25), where
    # the planned SPI_MOSI rows meet it
    if __import__("rev").RC3:
        esc("U102", "24", "PLL_CSB", [(0.0, -0.44), (-0.25, -0.69), (-0.25, -1.1)], w=0.15)
        esc("U102", "17", "SPI_MOSI", [(0.44, 0.0), (0.61, 0.18), (1.27, 0.18), (1.44, 0.0)], w=0.15)
    else:
        esc("U102", "24", "PLL_CSB", [(0.0, -0.8), (-0.25, -1.1)], w=0.15)
    # the slow ADC's VTUNE_MON (U412.15, bottom row), between DET_REF's and SNS_SDA's escapes
    esc("U412", "15", "VTUNE_MON", [(0.0, 0.43), (-0.35, 1.3)], layer=2, w=0.15)
    # the rail monitors' ISNS_RF (U410.15) and the GNSS LDO's +2V8_GNSS at U411.1, under J902's pad row
    esc("U410", "15", "ISNS_RF", [(0.0, 0.51), (-0.3, 0.95)], layer=2, w=0.15)
    # (U411's +2V8_GNSS escape went with U411 to the cold end's left half, where its pins have room)
    # (second six-layer campaign) U104's input terminations' ground pads, side by side on the bottom: one via between
    # them (the IN1_P and IN1_N escapes had cut R122's off from the bottom fill), and S_F9PA_SDA's pull-up R910
    g1, g2 = pin("R121", "2"), pin("R122", "2")
    gm = ((g1[0] + g2[0]) / 2, (g1[1] + g2[1]) / 2)
    t("GND", [g1, g2], W_GND, 2); v("GND", gm)
    # U410's +3V3 pin 16 (its bottom row's first): a via into In2's +3V3 pour beside the rail monitor's notch (the router
    # left it apart from pin 1 in every seed of the third six-layer campaign)
    esc("U410", "16", "+3V3", [(0.0, 0.51), (-0.4, 0.56)], layer=2, w=0.2)
    # and its sense inputs for +3V3_RF (pin 14) and +3V3_PLL (pin 11), the last two left apart in the third campaign's
    # best seed: a via each where the fan-out's line ended without one, under J902's pad row
    esc("U410", "14", "+3V3_RF", [(0.0, 0.76), (0.28, 0.84), (0.98, 0.84), (1.28, 0.59)], layer=2, w=0.15)
    esc("U410", "11", "+3V3_PLL", [(0.54, -0.03), (0.94, -0.43), (1.04, -0.58)], layer=2, w=0.15)
    return cu
