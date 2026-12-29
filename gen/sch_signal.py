"""The signal sheet (A1), RC3's circuit: one clock, two trains of bits.

    REF IN -> 6 dB pad -> (the unfitted squarer's 0 ohm links) -> LMX2572 (3.75 GHz) -> ADCLK944 --> both flip-flops, both samplers
                                                                  +-> LMK1D1204 -> the Brain-1's REFCLK and P2C_CLK
    TX lane -> AC coupling -> NB7V52M flip-flop -> balun -> [the band sheet's filter bank] -> printed stubs -> detector tap
            -> PE43711 attenuator -> 0 ohm link (or the amplifier) -> 10 dB pad -> ESD -> SMA

Each section stands in a frame of its own (gen/sch_frames.py, docs/SCHEMATIC_STYLE.md section 5): the reference and the PLL at
the left, the fan-out and the two flip-flops in the middle, the two outputs at the right; along the bottom the reference's
counter, the clock back to the FPGA, the tuning voltage's follower and the two level meters (docs/TELEMETRY.md items 1, 2, 4).

References: the clock 1xx, channel A 2xx, channel B 3xx.  Every reference is written out: the board is placed by reference.
Values chosen by a calculation come from build/budget.json, build/filter_design.json and build/pll_loop.json through
gen/levels.py.  A net without a name of its own (the PLL's outputs, the flip-flops' inputs) must stay one wire: a label
would rename it in the netlist.  Nets joined by name are the ones that already had names: SQ_P, SQ_N, REF_PAD, REF_OUT2P/N,
VTUNE, CLK_Q0P, CLK_Q2P.

Older revisions (RC2.1, rc3_1 to rc3_10) are drawn by this file as it stood at c9bd78d; their netlists are frozen in
build/rc3/frozen_hw_rc3_N.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import sch_util as U
import sch_frames as F
import sch_tiles as T
from sch_util import G, part, gnd, flag, W, J
from sch_frames import lie, stand, hang, pull, dec, nm, port
import levels as LV

TXT = 1.8


def test_jack(key, ref, x, y, value, net, above=False):
    """An MMCX for the bench at (x, y), its pin on the left: the probe's 50 ohm hangs behind the 1 k that stands at the line."""
    at = dict(ref_at=(x + 2.54, y - 6.35), val_at=(x + 2.54, y - 5.08)) if above else dict(ref_at=(x + 8.89, y - 2.54), val_at=(x + 8.89, y - 1.27))
    j = U.part_at_pin(key, ref, "1", x, y, value=value, justify="left", **at)
    gnd(*j.pin("2"))
    nm(x - 0.3, y, net, size=0.8, right=True)
    return j


def feed(x, y0, d, l, r, cap, spare):
    """A flip-flop output's DC feed from the node (x, y0), up (d = -1) or down (d = +1): 100 nH, then 330 nH and 10 uH each
    with 680 ohm across it, to +2V5_CML, with 100 nF at the cold end and an unfitted place beside it.  l, r: its three inductors and two resistors."""
    p1 = "t" if d < 0 else "b"                          # pin 1 is the end away from the flip-flop

    def stage(key, ref, xx, yy, text):
        t, b = stand(key, ref, xx, yy + d * (G + 3.81), pin1=p1, text=text, fs=1.0)
        near, far = (b, t) if d < 0 else (t, b)
        return near, far
    near, far = stage("L100N", l[0], x, y0, "right")
    W((x, y0), near)
    yy = far[1]
    for lkey, lref, rref in (("L330N", l[1], r[0]), ("L10U", l[2], r[1])):
        near, far = stage(lkey, lref, x, yy, "right")
        rn, rf = stage("R 680", rref, x - 5.08, yy, "left")
        W((x, yy), near)
        W(near, rn)
        W(far, rf)
        J(*near)
        J(*far)
        yy = far[1]
    W((x, yy), (x + 15.24, yy))
    hang("C 100nF", cap, x + 15.24, yy, drop=0, fs=1.0)
    W((x + 15.24, yy), (x + 26.67, yy))
    J(x + 15.24, yy)
    hang("C 100nF", spare, x + 26.67, yy, drop=0, fs=1.0, dnp=True)
    if d < 0:
        W((x, yy), (x, yy - G))
        flag("+2V5_CML", x, yy - G)
    else:
        W((x + 26.67, yy), (x + 38.1, yy))
        J(x + 26.67, yy)
        flag("+2V5_CML", x + 38.1, yy)


def flipflop(ch, xff, y):
    """One channel's flip-flop with everything it needs, D and Q on row y.  Returns the ends of its two clock legs."""
    h = {"A": 2, "B": 3}[ch]
    lane = str(h - 2)
    R, C, L = (lambda n: "R%d%02d" % (h, n)), (lambda n: "C%d%02d" % (h, n)), (lambda n: "L%d%02d" % (h, n))
    yf = y + 5.08
    ff = part("NB7V52M", "U%d01" % h, xff, yf, ref_at=(xff + 21.59, yf + 7.62), val_at=(xff + 21.59, yf + 8.89))
    d, dn, q, qn = (ff.pin(n) for n in ("2", "3", "11", "10"))
    # --- the bits in, P and N swapped at their capacitors
    xl, xc, xk = xff - 58.42, xff - 38.1, xff - 25.4
    a, b = lie("C 100nF", C(1), xc, y - 7.62)
    W((xl, y - 7.62), a)
    W(b, (xk, y - 7.62), (xk, y), d)
    port(xl, y - 7.62, "TX%s_N" % lane, "input")
    a, b = lie("C 100nF", C(2), xc, dn[1])
    W((xl, dn[1]), a)
    W(b, dn)
    port(xl, dn[1], "TX%s_P" % lane, "input")
    # --- the clock in: 100 pF a leg
    ck, ckn = ff.pin("6"), ff.pin("7")
    ap, b = lie("C 100pF", C(3), xff - 30.48, ck[1], above=False)
    W(b, ck)
    yn = ckn[1] + 7.62
    an, b = lie("C 100pF", C(4), xff - 43.18, yn, above=False)
    W(b, (xff - 22.86, yn), (xff - 22.86, ckn[1]), ckn)
    # --- supply, the Kelvin tap, the thermometer
    v = ff.pin("12")
    dec(v, "+2V5_CML", [("C 100pF", C(5), 8.89), ("C 100nF", C(6), 19.05)])
    yj = v[1] - 7.62
    a, b = lie("R 16.9k TF", R(95), xff - 24.13, yj, pin1="r")
    W(b, (xff - 10.16, yj), (xff, yj))
    J(xff - 10.16, yj)
    hang("C 1uF X7R", C(98), xff - 10.16, yj, drop=0, text="left")
    W((a[0] - 5.08, yj), a)
    port(a[0] - 5.08, yj, "CML_SNS_" + ch, "output")
    yt = yj - 11.43
    a, b = lie("NTC 10k", "TH%d01" % h, xff - 29.21, yt)
    W((a[0] - 5.08, yt), a)
    port(a[0] - 5.08, yt, "FF_NTC_%s_P" % ch, "passive")
    W(b, (b[0] + 5.08, yt))
    port(b[0] + 5.08, yt, "FF_NTC_%s_N" % ch, "passive", side="r")
    # --- its bias (1.88 V on every termination) and R-bar, which the gate can pull low
    T.bias52(ff, yf, "+2V5_CML", dict(r150=R(2), r49=R(1), cvt=C(7), rrb=R(3), rrbp="l"), supply=False)
    T.bank(xff - 59.69, yf + 27.94, "+2V5_CML", [("C 100nF", C(81)), ("C 100pF", C(80))], pitch=11.43)
    F.at_node(xff - 57.15, yf + 26.67, "at R%d01" % h, size=1.27)
    rb = ff.pin("15")
    yg = yf + 57.15
    g = U.part_at_pin("LVC1G08", "U%d02" % h, "4", xff - 21.59, yg, ref_at=(xff - 26.67, yg + 7.62), val_at=(xff - 26.67, yg + 8.89))
    a, b = lie("R 1.2k", R(4), xff - 8.89, yg, pin1="r")
    W(g.pin("4"), a)
    W(b, (rb[0], yg), (rb[0], yf + 22.86))
    J(rb[0], yf + 22.86)
    for pn, net in (("1", "TX_EN_3V3"), ("2", "FF_EN_" + ch)):
        px, py = g.pin(pn)
        W((px - 5.08, py), (px, py))
        port(px - 5.08, py, net, "input")
    dec(g.pin("5"), "+2V5_CML", [("C 100nF", C(16), -10.16)], dy=2.54)
    gnd(*g.pin("3"))
    # --- the two outputs: Q along the row with its feed and taps above, Q-bar along a lower row with its own below
    yq = y + 10.16
    x1, x2, x3 = xff + 33.02, xff + 45.72, xff + 66.04
    bal = U.part_at_pin("ETC1-1-13", "T%d01" % h, "3", xff + 93.98, y, ref_at=(xff + 97.79, y - 8.89), val_at=(xff + 97.79, y - 6.35))
    a, b = lie("C 10nF C0G", C(9), xff + 82.55, y)
    W(q, (x1, y), (x2, y), (x3, y), a)
    W(b, bal.pin("3"))
    xs = xff + 25.4
    a, b = lie("C 10nF C0G", C(11), xff + 82.55, yq, above=False)
    W(qn, (xs, qn[1]), (xs, yq), (x1, yq), (x2, yq), (x3, yq), a)
    p5 = bal.pin("5")
    xe = xff + 88.9
    W(b, (xe, yq), (xe, p5[1]), p5)
    for s, yy, r_, c_, rj, net, pol in ((-1, y, R(5), C(8), R(84), "FFQ_", "P"), (1, yq, R(6), C(10), R(85), "FFQB_", "N")):
        for x in (x1, x2, x3):
            J(x, yy)
        o = "t" if s < 0 else "b"                       # which end is the far one
        near = lambda tb: tb[1] if s < 0 else tb[0]
        far = lambda tb: tb[0] if s < 0 else tb[1]
        m = stand("R 20", r_, x1, yy + s * 6.35, pin1=o, fs=1.0)
        W((x1, yy), near(m))
        k = stand("C 100nF", c_, x1, yy + s * 16.51, pin1=o, fs=1.0)
        W(far(m), near(k))
        ye = yy + (s * 24.13 if s < 0 else 27.94)
        W(far(k), (x1, ye))
        U.S.hlabel(x1, ye, "LOOP%s_T_%s" % (lane, pol), shape="output", rot=90 if s < 0 else 270)
        m = stand("R 330", rj, x2, yy + s * 6.35, pin1="b" if s < 0 else "t", fs=1.0)
        W((x2, yy), near(m))
        W(far(m), (x2, yy + s * 12.7))
        U.S.hlabel(x2, yy + s * 12.7, "INJ%s_%s" % (lane, pol), shape="output", rot=90 if s < 0 else 270)
        nm(xs + 1.27 if s > 0 else xff + 21.59, yy, net + ch, size=0.9)
    feed(x3, y, -1, (L(86), L(87), L(88)), (R(87), R(88)), C(86), C(18))
    feed(x3, yq, 1, (L(89), L(90), L(91)), (R(90), R(91)), C(89), C(19))
    gnd(*bal.pin("2"))
    gnd(*bal.pin("4"))
    o = bal.pin("1")
    xo = o[0] + 6.35
    W(o, (xo + 2.54, y))
    port(xo + 2.54, y, "BANK_%s_IN" % ch, "output", side="r")
    nm(o[0] + 0.3, y, "BANK_%s_IN" % ch, size=0.7)        # (this sheet names the net: tools/netlist_same.py)
    # what the flip-flop sends, on a test jack behind 1 k
    J(xo, y)
    t, b = stand("R 1k", "R%d" % (136 + h), xo, y - 7.62, pin1="b", text="left", fs=1.0)
    W(b, (xo, y))
    W(t, (xo, y - 16.51), (xo + 2.54, y - 16.51))
    test_jack("MMCX", "J%d02" % h, xo + 2.54, y - 16.51, "FF " + ch, "TP_FF_" + ch, above=True)
    return ap, an


def splitter(x, y, m0, pa, pm, ends_a, ends_b, y_b):
    """The ADCLK944 centred on (x, y).  pa, pm: the PLL's two RF pins, whose wires come in at the frame's left edge m0;
    ends_a, ends_b: the flip-flops' clock legs (P, N).  Q1 and Q3 clock the two samplers (GNSS sheet)."""
    u = part("ADCLK944", "U103", x, y, ref_at=(x + 11.43, y + 17.78), val_at=(x + 11.43, y + 19.05))
    p = u.pin
    for (sx, sy), pin, xk, ref, above in ((pa, "1", m0 + 6.35, "C123", True), (pm, "4", m0 + 8.89, "C124", False)):
        a, b = lie("C 100pF", ref, x - 31.75, p(pin)[1], above=above)
        W((sx, sy), (xk, sy), (xk, p(pin)[1]), a)
        W(b, p(pin))
    vt, vr = p("2"), p("3")
    W(vt, (vt[0] - G, vt[1]), (vr[0] - G, vr[1]), vr)
    J(vr[0] - G, vr[1])
    hang("C 100nF", "C125", vr[0] - G, vr[1], text="left")
    dec(p("8"), "+2V5_CML", [("C 100pF", "C126", -8.89), ("C 100nF", "C127", -19.05)])
    dec(p("13"), "+2V5_CML", [("C 100pF", "C128", 10.16), ("C 100nF", "C129", 21.59)])
    U.gnd_row([p("5"), p("16"), p("EP")])
    q0, q0n, q1, q1n, q2, q2n, q3, q3n = (p(n) for n in ("15", "14", "12", "11", "10", "9", "7", "6"))

    def pull100(ref, xx, yy, side, pin1):
        """100 ohm lying off a vertical wire at (xx, yy) to ground, on its left (-1) or right."""
        a, b = lie("R 100", ref, xx + side * 7.62, yy, pin1=pin1)
        near, far = (a, b) if side > 0 else (b, a)
        J(xx, yy)
        W((xx, yy), near)
        gnd(*far)
    # Q0 up to flip-flop A
    xp, xn = x + 40.64, x + 43.18
    (ax, ay), (bx, by) = ends_a
    W(q0, (xp, q0[1]), (xp, ay), (ax, ay))
    W(q0n, (xn, q0n[1]), (xn, by), (bx, by))
    pull100("R111", xp, y - 40.64, -1, "l")
    pull100("R112", xn, y - 40.64, 1, "l")
    F.at_node(xp - 16.51, y - 50.8, "3.750 GHz", size=1.4)
    J(xp, y - 58.42)
    a, b = lie("R 1k", "R137", xp - 6.35, y - 58.42, pin1="r")
    W(b, (xp, y - 58.42))
    j = U.part_at_pin("MMCXS", "J103", "1", a[0] - 7.62, y - 58.42, value="CLK 3G75", mirror="y", ref_at=(a[0] - 24.13, y - 66.04), val_at=(a[0] - 24.13, y - 59.69))
    W(j.pin("1"), a)
    gnd(*j.pin("2"))
    nm(a[0] - 7.3, y - 58.42, "TP_CLK_3G75", size=0.7)
    nm(ax - 11.43, ay, "CLK_Q0P", size=0.8)
    nm(x + 24.13, q2[1], "CLK_Q2P", size=0.8)
    # Q2 down to flip-flop B
    xn, xp = x + 46.99, x + 49.53
    (ax, ay), (bx, by) = ends_b
    W(q2, (xp, q2[1]), (xp, ay), (ax, ay))
    W(q2n, (xn, q2n[1]), (xn, by), (bx, by))
    pull100("R113", xn, y + 12.7, -1, "l")
    pull100("R114", xp, y + 12.7, 1, "l")
    # Q1 to sampler 0, straight out between the two
    xo = x + 90.17
    for (px, py), net, ref, xx in ((q1, "CLK_S0_P", "R115", x + 80.01), (q1n, "CLK_S0_N", "R116", x + 69.85)):
        W((px, py), (xx, py), (xo, py))
        J(xx, py)
        t, b = stand("R 100", ref, xx, y + 10.16)
        W((xx, py), t)
        gnd(*b)
        nm(px + 1.27, py, net, size=0.8)
        U.S.hlabel(xo, py, net, shape="output", rot=0)
    # Q3 to sampler 1, down
    ye = y + 43.18
    for (px, py), net, ref, xx, side, pin1 in ((q3, "CLK_S1_P", "R117", x + 31.75, 1, "l"), (q3n, "CLK_S1_N", "R118", x + 27.94, -1, "r")):
        W((px, py), (xx, py), (xx, ye))
        pull100(ref, xx, y + 30.48, side, pin1)
        U.S.hlabel(xx, ye, net, shape="output", rot=270)


def retiming(x0, y0, w, h, pa, pm):
    fr = F.frame(x0, y0, w, h, "ONE CLOCK EDGE LAUNCHES BOTH CHANNELS", "3.75 GHz -> two flip-flops -> two trains of clean bits")
    xff, ya, yb = x0 + 165.1, y0 + 49.53, y0 + 180.34
    ea = flipflop("A", xff, ya)
    eb = flipflop("B", xff, yb)
    splitter(x0 + 45.72, y0 + 132.08, x0, pa, pm, ea, eb, yb)
    F.stack(x0 + 3.81, y0 + 15.24, 77.47, [
        ("why", "WHY A FLIP-FLOP OUTSIDE THE FPGA",
         "The edges of the FPGA on the Brain-1 wander with the data, the supply and the temperature.  A flip-flop looks at its "
         "input only on the clock's rising edge, so its output has the clock's timing and none of the FPGA's.  "
         "What must stay still in flight is then one small part and its clock."),
        ("part", "NB7V52M",
         "Good to 10 Gb/s, so 3.75 is easy.  It needs its input still for 90 of a bit's 267 ps: the delay of the PLL's second "
         "output moves the bits until they lie there."),
    ], size=TXT)
    F.foot(fr, [
        ("why", "WHY ONE BUFFER FOR BOTH",
         "ADCLK944: one input, four equal outputs, good to 6.2 GHz.  A and B leave on the same edge, and the other two outputs clock "
         "the satellite samplers: transmitter and receiver share one clock, so what the clock does is common "
         "to both and drops out of the difference.  Its LVPECL outputs only pull up: 100 ohm on each leg pulls down."),
        ("part", "TERMINATIONS AT 1.88 V",
         "The chip has 50 ohm inside each input.  Their far ends sit on 49.9 over 150 ohm: 1.88 V, stiff enough (37 ohm) that the "
         "inputs' currents move it by 0.06 V at most.  Capacitors in every line let each chip keep its own level."),
        ("part", "THREE INDUCTORS A LEG",
         "Each output needs a DC path to 2.5 V that the signal does not see.  One choke resonates somewhere between "
         "10 MHz and 1.5 GHz; three sizes in a row, two damped by 680 ohm, stay above 414 ohm throughout."),
        ("level", "WHAT LEAVES",
         "%.1f dBm into the balun (typical), which turns the pair into one line.  LOOP leads a copy back to the FPGA's "
         "receiver, to find the eye; INJ puts a faint one into the satellite samplers." % LV.BUD["flipflop"]["p_into_balun_dbm"]["typ"]),
        ("warn", "SILENT UNLESS BOTH AGREE",
         "R-bar runs the chip only while TX_EN (FPGA) and FF_EN (microcontroller) are both high.  A Brain-1 "
         "without its bitstream, or a controller in reset, sends nothing."),
    ], size=TXT, weights=[1.15, 1, 1, 1, 0.9])


def output(ch, x0, y0, w, h):
    """A channel from its filter bank to its SMA."""
    k = {"A": 2, "B": 3}[ch]
    R, C = (lambda n: "R%d%02d" % (k, n)), (lambda n: "C%d%02d" % (k, n))
    fr = F.frame(x0, y0, w, h, "OUTPUT " + ch, "filter bank -> printed stubs -> level meter -> attenuator -> 10 dB pad -> SMA")
    y = y0 + 34.29
    x = x0 + 26.67
    port(x, y, "BANK_%s_OUT" % ch, "input")
    items = LV.stub_items(100 * k)
    for it in items:
        if it[0] == "S":
            a, b = lie(it[1], it[2], x + 6.35, y, fs=1.0)
            W((x, y), a)
            x = b[0]
        else:
            W((x, y), (x + 3.81, y))
            x += 3.81
            J(x, y)
            s = part(it[1], it[2], x, y + 2.54, ref_at=(x + 1.27, y + 4.45), val_at=(x + 1.27, y + 5.72), fsize=1.0)
            W((x, y), s.pin("1"))
    xt = x + 5.08
    W((x, y), (xt, y))
    J(xt, y)
    t, b = stand("R 1k", "R%d" % (138 + k), xt, y - 6.35, pin1="b", text="left", fs=1.0)
    W(b, (xt, y))
    W(t, (xt, y - 13.97), (xt + 2.54, y - 13.97))
    test_jack("MMCX", "J%d03" % k, xt + 2.54, y - 13.97, "POST " + ch, "TP_POST_" + ch)
    nm(xt + 0.6, y, "ATTIN_" + ch, size=0.8)
    # the level meter: 220 ohm at the line itself, then back under the stubs and through the detector
    ym = y + 17.78
    m = stand("R 220 TF", R(7), xt, y + 7.62)
    W((xt, y), m[0])
    yd = y + 53.34
    xl = x0 + 11.43
    e = T.detector("U%d03" % k, x0 + 72.39, yd, dict(cin=C(12), cd=C(97), cc=C(92), c1=C(13), c2=C(14), rd=R(93), rv=R(94)), "DET_" + ch,
                   out_shape="output", out_len=12.7,
                   nets={"in": "DETIN_" + ch, "vinm": "DET_VINM_" + ch, "decl": "DET_DECL_" + ch, "crms": "DET_CRMS_" + ch, "declr": "DET_DECLR_" + ch})
    xn = e[0] - 8.89
    W(m[1], (xt, ym), (xl, ym), (xl, e[1]), (xn, e[1]), e)
    J(xn, e[1])
    hang("R 49.9 TF", R(8), xn, e[1], text="left")
    # the attenuator
    dsa = U.part_at_pin("PE43711", "U%d04" % k, "5", xt + 38.1, y, ref_at=(xt + 45.72, y + 38.1), val_at=(xt + 45.72, y + 39.37))
    W((xt, y), dsa.pin("5"))
    for pn, net in (("17", "SPI_SCK"), ("18", "SPI_MOSI"), ("16", "ATT%s_LE" % ch)):
        px, py = dsa.pin(pn)
        W((px, py), (px - 7.62, py))
        port(px - 7.62, py, net, "input")
    U.gnd_bar([dsa.pin(n) for n in ("1", "24", "23", "22", "21", "20", "19")], side=-1, dx=G)
    U.gnd_bar([dsa.pin(n) for n in ("4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "EP")], side=1, dx=G)
    v, ps = dsa.pin("2"), dsa.pin("3")
    W(ps, (ps[0], v[1] - 3.81), (v[0], v[1] - 3.81))
    dec(v, "+3V3_RF", [("C 100pF", C(17), -10.16)], dy=3.81)
    hang("C 100nF", C(15), v[0] + 15.24, v[1] - 3.81, drop=0)
    W((ps[0], v[1] - 3.81), (v[0] + 15.24, v[1] - 3.81))
    J(ps[0], v[1] - 3.81)
    # the 0 ohm link, and under it the amplifier that could take its place
    xa = dsa.pin("14")[0]
    n1, n2 = xa + 7.62, xa + 63.5
    a, b = lie("R 0", R(9), (n1 + n2) / 2, y)
    W((xa, y), (n1, y), a)
    ya = y + 30.48
    amp = part("PGA-103", "U%d05" % k, n1 + 26.67, ya, dnp=True, ref_at=(n1 + 29.21, ya + 7.62), val_at=(n1 + 29.21, ya + 8.89))
    ia, oa = amp.pin("1"), amp.pin("3")
    U.S.nc(*ia)
    xo = oa[0] + 2.54
    W(oa, (xo, ya))
    pull("L100N", "L%d01" % k, xo, ya, "+3V3_RF", dnp=True)
    gnd(*amp.pin("2"))
    # the pad, the ESD diode, the jack
    s1, s2, s3 = n2 + 7.62, n2 + 25.4, n2 + 35.56
    a4, b4 = lie("R 71.5", R(11), (s1 + s2) / 2, y)
    W(b, (n2, y), (s1, y), a4)
    j = U.part_at_pin("SMA", "J%d01" % k, "1", s3 + 7.62, y, value="OUT " + ch, ref_at=(s3 + 8.89, y - 6.35), val_at=(s3 + 8.89, y - 5.08))
    W(b4, (s2, y), (s3, y), j.pin("1"))
    for xx, key, ref in ((s1, "R 95.3 TF", R(10)), (s2, "R 95.3 TF", R(12)), (s3, "ESD", "D%d01" % k)):
        J(xx, y)
        hang(key, ref, xx, y, fs=1.0)
    gnd(*j.pin("2"))
    xb = xt + 15.24
    if ch == "A":
        F.stack(xb + 30.48, y0 + 86.36, fr[2] - xb - 34.29, [
            ("part", "A 0 OHM LINK, AND AN AMPLIFIER NOT FITTED",
             "The link carries the signal.  For a far flight the PGA-103+ below can take its place: +16 dB, 50 MHz up, so for "
             "the high rows only.  Take the link off, fit chip and choke, and wire a 1 nF from each of the link's pads to the chip: pads for "
             "them would be stubs on the line beside the jack."),
            ("part", "PE43711, 0 TO 31.75 dB",
             "Quarter-dB steps by SPI.  The drone flies near and far, and the dish must see a level it can digitize; each "
             "state's own error is calibrated, not trusted."),
        ], size=TXT)
        F.foot(fr, [
            ("why", "WHY COPPER STUBS AFTER THE FILTER",
             "Bits at 3.75 Gb/s carry copies of the band around 3.75 and 7.5 GHz, which a telescope's sampler would fold into its own "
             "band, and small filters leak there.  Four dead-end lines of copper, each a quarter wave long at 4.4 to 7.2 GHz, "
             "stop them.  They cost nothing."),
            ("why", "WHY A METER ON THE LINE",
             "220 ohm takes a small known part of the output to an RMS detector: 36.5 mV a dB, read "
             "by the microcontroller.  It is no calibration, but it says at once whether the drone transmits."),
            ("why", "WHY THROW 10 dB AWAY",
             "An antenna sends part of the wave back.  The pad takes 10 dB off it on the way in and again on the way out: 20 dB "
             "less echo in the chirp's spectrum, bought with 10 dB of level there is plenty of."),
        ], size=TXT)
    else:
        F.stack(xb + 30.48, y0 + 86.36, fr[2] - xb - 34.29, [
            ("why", "WHY A SECOND CHANNEL",
             "Two outputs feed the two polarizations of the drone's antenna, each with a pattern of its own, at the same time: the "
             "dish is measured in both without a mechanical switch.  The circuit is channel A's, part for part."),
            ("level", "WHAT ARRIVES AT THE JACK",
             "%.1f dBm in band with the attenuator at 0 dB, %.1f dBm at 31.75 dB (sim/budget.py, typical)."
             % (LV.BUD["chain"]["out_inband_dbm_dsa0"]["typ"], LV.BUD["chain"]["out_inband_dbm_dsamax"]["typ"])),
        ], size=TXT)
        F.foot(fr, [
            ("part", "THE ESD DIODE",
             "An antenna on a drone gathers charge.  The diode takes a spark to ground before the pad does, and at 0.05 pF "
             "the signal does not notice it."),
            ("part", "95.3 / 71.5 / 95.3 OHM",
             "The nearest standard values to a 10 dB pad: 10.07 dB, and 54 dB of return loss, computed.  Thin film where the "
             "value sets the level."),
        ], size=TXT)


def reference(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "REFERENCE IN", "the GPSDO's 125 MHz -> 6 dB pad -> straight on to the PLL")
    y = y0 + 27.94
    j = part("SMA", "J101", x0 + 12.7, y, value="10-200 MHz: square, or sine +6 to +16 dBm", mirror="y",
             ref_at=(x0 + 7.62, y - 5.08), val_at=(x0 + 7.62, y - 10.16))
    gnd(*j.pin("2"))
    s = j.pin("1")
    x1, x2, x3, x4 = s[0] + 7.62, s[0] + 21.59, s[0] + 39.37, s[0] + 60.96
    a, b = lie("R 37.4 0603", "R102", (x2 + x3) / 2, y)
    a2, b2 = lie("C 100nF", "C101", (x3 + x4) / 2 + 1.27, y)
    W(s, (x1, y), (x2, y), a)
    W(b, (x3, y), a2)
    nm(x3 + 0.3, y, "REF_PAD", size=0.8)
    for xx, key, ref in ((x1, "ESD", "D101"), (x2, "R 150 0603", "R101"), (x3, "R 37.4 0603", "R103")):
        J(xx, y)
        hang(key, ref, xx, y, fs=1.0)
    # the links on the line, the squarer they go round beneath
    ys = y + 41.91
    xs = x4 + 27.94
    sq = part("LTC6957_1", "U101", xs, ys, dnp=True, ref_at=(xs + 8.89, ys + 10.16), val_at=(xs + 8.89, ys + 11.43))
    p = sq.pin
    xb = xs + 24.13
    a, b = lie("R 0", "R143", xs, y)
    W(b2, (x4, y), a)
    J(x4, y)
    nm(b2[0] + 0.6, y, "REF_SQIN", size=0.8)
    W((x4, y), (x4, p("3")[1]), p("3"))
    xr = xb + 10.16
    xo = xb + 33.02
    W(b, (xb, y), (xr, y), (xo, y))
    J(xb, y)
    J(xr, y)
    t, bt = stand("R 1k", "R136", xr, y - 6.35, pin1="b", text="left")
    W(bt, (xr, y))
    W(t, (xr, y - 12.7), (xr + 2.54, y - 12.7))
    test_jack("MMCXS", "J102", xr + 2.54, y - 12.7, "REF SQ", "TP_REF_SQ")
    nm(xo, y, "SQ_P", right=True, size=0.9)
    W((xb, y), (xb, p("11")[1]), p("11"))
    hang("R 150", "R106", xr, y)
    o2, o2n = p("8"), p("9")
    W(o2, (xo, o2[1]))
    W(o2n, (xo, o2n[1]))
    nm(xo, o2[1], "REF_OUT2P", right=True, size=0.8)
    nm(xo, o2n[1], "REF_OUT2N", right=True, size=0.8)
    # the other leg: ground for the signal, round the squarer by R181
    inn = p("4")
    xi, yi = inn[0] - 11.43, ys + 40.64
    W(inn, (xi, inn[1]), (xi, yi))
    J(xi, yi)
    W((xi, yi), (xi - 12.7, yi))
    hang("C 100nF", "C102", xi - 12.7, yi, text="left")
    a, b = lie("R 0", "R144", xs, yi, pin1="r")
    W((xi, yi), a)
    nm(xi + 0.6, yi, "REF_SQIN_N", size=0.8)
    xq = xb - 5.08
    W(b, (xq, yi), (xr, yi), (xo - 7.62, yi))
    J(xq, yi)
    J(xr, yi)
    W((xq, yi), (xq, p("10")[1]), p("10"))
    hang("R 150", "R107", xr, yi)
    nm(xo - 7.62, yi, "SQ_N", right=True, size=0.9)
    dec(p("2"), "+3V3_RF", [("C 100nF", "C103", -11.43), ("C 1uF", "C104", 11.43)], dy=5.08)
    U.gnd_row([p("12"), p("5"), p("7")])
    fa, fb = p("1"), p("6")
    yt, yu = fa[1] + 7.62, fa[1] + 17.78
    a, b = lie("R 10k", "R104", fa[0] - 8.89, yt, above=False)
    W(b, (fa[0], yt))
    J(fa[0], yt)
    W(fa, (fa[0], yt), (fa[0], yu), (x0 + 30.48, yu))
    port(x0 + 30.48, yu, "REF_FILTA", "input")
    flag("+3V3_RF", *a)
    a, b = lie("R 10k", "R105", fb[0] + 12.7, yt + 5.08, above=False)
    W(fb, (fb[0], yt + 5.08), a)
    flag("+3V3_RF", *b)
    F.foot(fr, [
        ("why", "WHY LOCK TO A GPSDO",
         "Dish and drone never share a cable.  Both follow GPS time, so a clock steered by GPS on the drone keeps step with "
         "the telescope's: the same comb of tones falls on the same receiver channels flight after flight."),
        ("part", "THE CROSSED-OUT CHIP",
         "A squarer for slow sine waves, not fitted: the flight GPSDO already gives a fast square wave.  R143 and R144 "
         "(0 ohm) lead the reference round it."),
    ], size=TXT)


def synthesizer(x0, y0, w, h):
    """The LMX2572, its supplies and its loop filter (sim/pll_loop.py).  Returns its two 3.75 GHz pins and the ends of its second
    output's wires, which leave the frame at the bottom for the buffer below."""
    fr = F.frame(x0, y0, w, h, "TIMES THIRTY", "125 MHz -> phase-locked loop -> 3.750 GHz, and 117.2 MHz for the FPGA")
    x, y = x0 + 106.68, y0 + 59.69
    c = part("LMX2572", "U102", x, y, ref_at=(x + 41.91, y + 34.29), val_at=(x + 41.91, y + 35.56))
    p = c.pin
    ip, im = p("8"), p("9")
    yp, ym = im[1] - 10.16, im[1]
    xl = ip[0] - 38.1
    a, b = lie("C 100nF", "C105", xl + 12.7, yp)
    a2, b2 = lie("C 100nF", "C106", xl + 12.7, ym, above=False)
    W((xl, yp), a)
    W((xl, ym), a2)
    nm(xl, yp, "SQ_P")
    nm(xl, ym, "SQ_N")
    xr, xd = xl + 25.4, ip[0] - 5.08
    t, bt = stand("R 100", "R108", xr, (yp + ym) / 2)
    W(b, (xr, yp), (xd, yp), (xd, ip[1]), ip)
    W(b2, (xr, ym), im)
    W((xr, yp), t)
    W(bt, (xr, ym))
    J(xr, yp)
    J(xr, ym)
    # the controller's lines; four of them held low until it runs
    yg = y + 20.32
    pulls = {"16": ("R145", 35.56), "17": ("R146", 26.67), "5": ("R147", 17.78), "28": ("R148", 8.89)}
    xs = []
    for pn, net, shape in (("1", "PLL_CE", "input"), ("24", "PLL_CSB", "input"), ("16", "SPI_SCK", "input"), ("17", "SPI_MOSI", "input"),
                           ("20", "PLL_MUXOUT", "output"), ("5", "PLL_SYNC", "input"), ("28", "PLL_SYSREFREQ", "input")):
        px, py = p(pn)
        xe = px - (7.62 if pn in ("1", "24") else 38.1)
        if pn in pulls:
            ref, dx = pulls[pn]
            t, bt = stand("R 100k", ref, px - dx, y + 11.43, fs=1.0)
            W((px - dx, py), t)
            W(bt, (px - dx, yg))
            J(px - dx, py)
            xs.append(px - dx)
            W(p(pn), (px - dx, py), (xe, py))
        else:
            W(p(pn), (xe, py))
        port(xe, py, net, shape)
    U.line(yg, xs)
    for xx in sorted(xs)[1:]:
        J(xx, yg)
    W((max(xs), yg), (max(xs) + 3.81, yg))
    gnd(max(xs) + 3.81, yg)
    U.gnd_bar([p("30"), p("32")], side=-1, dx=G)
    # the supplies: one bar, a capacitor at each pin; VregIN is the chip's own
    yb = p("7")[1] - 12.7
    sup = (("7", "C 100nF", "C107"), ("11", "C 100nF", "C108"), ("15", "C 1uF", "C109"), ("21", "C 100nF", "C110"),
           ("26", "C 1uF", "C111"), ("37", "C 1uF", "C112"))
    pts = []
    for pn, key, ref in sup:
        px, py = p(pn)
        W((px, py), (px, yb))
        J(px, yb)
        hang(key, ref, px + 5.08, yb, drop=0, fs=1.0)
        J(px + 5.08, yb) if pn != "37" else None
        pts += [px, px + 5.08]
    U.line(yb, pts)
    W((pts[0], yb), (pts[0], yb - G))
    flag("+3V3_PLL", pts[0], yb - G)
    v = p("10")
    W(v, (v[0], yb), (v[0] + 5.08, yb))
    hang("C 1uF", "C113", v[0] + 5.08, yb, drop=0, fs=1.0)
    for pn, key, ref in (("3", "C 470nF", "C114"), ("27", "C 100nF", "C115"), ("29", "C 10uF", "C116"), ("33", "C 10uF", "C117"),
                         ("36", "C 10uF", "C118"), ("38", "C 10nF", "C119")):
        hang(key, ref, *p(pn), fs=1.0)
    gnd(*p("EP"))
    U.gnd_bar([p(n) for n in ("2", "4", "6", "13", "14", "25", "31", "34", "39", "40")], side=1, dx=G)
    ends = []
    for pn, xk in (("19", x0 + 208.28), ("18", x0 + 205.74)):
        W(p(pn), (xk, p(pn)[1]), (xk, y0 + h - 5.08))
        ends.append((xk, y0 + h - 5.08))
    F.at_node(p("19")[0] + 17.78, p("19")[1] - 0.6, "117.2 MHz", size=1.27)
    # the loop filter
    vt, cp = p("35"), p("12")
    ox = vt[0]
    n1, n2, n3 = ox + 6.35, ox + 24.13, ox + 35.56
    a, b = lie(LV.loop_key("R3"), "R109", ox + 15.24, vt[1], above=False, fs=1.0)
    W(vt, (n1, vt[1]), a)
    J(n1, vt[1])
    nm(ox + 0.3, vt[1], "VTUNE", size=0.8)
    hang(LV.loop_key("C3"), "C120", n1, vt[1], fs=1.0)
    W(b, (n2, vt[1]), (n2, cp[1]))
    J(n2, cp[1])
    W(cp, (n2, cp[1]), (n3, cp[1]))
    J(n2, vt[1])
    hang(LV.loop_key("C1"), "C121", n2, vt[1], fs=1.0)
    t, bt = stand(LV.loop_key("R2"), "R110", n3, cp[1] + 6.35, fs=1.0)
    W((n3, cp[1]), t)
    hang(LV.loop_key("C2"), "C122", bt[0], bt[1], fs=1.0)

    F.at_node(n1 + 2.54, vt[1] + 25.4, "the loop filter", size=1.27)
    e = LV._LOOP["125 MHz"]
    # the same pins' small capacitors, on the board's other side right under them
    T.bank(x0 + 25.4, y0 + 123.19, "+3V3_PLL", [("C 100pF", "C160"), ("C 100pF", "C161"), ("C 100pF", "C162"), ("C 100nF", "C166"), ("C 100pF", "C163"),
                                               ("C 100pF", "C164"), ("C 100nF", "C167"), ("C 100pF", "C165"), ("C 100nF", "C168")], pitch=12.7,
           under=["pin 7", "pin 11", "pin 15", "pin 15", "pin 21", "pin 26", "pin 26", "pin 37", "pin 37"])
    F.foot((x0, y0, x0 + 203.2, y0 + h), [
        ("why", "WHY A PLL",
         "No reference runs at 3.75 GHz.  The chip's own oscillator does, but it wanders.  Divided by 60 it is compared, 62.5 million "
         "times a second, with half the reference, and the difference steers it: the GPSDO's long-term truth, the "
         "oscillator's quick quiet."),
        ("part", "LMX2572",
         "One chip with oscillator, dividers and two outputs, to 6.4 GHz.  The second output, 3.75 GHz / 32, "
         "times the FPGA's transceivers, and its delay (SYSREF_DELAY) places the bits on the clock."),
        ("level", "HOW CLEAN",
         "A loop of %.0f kHz with %.0f degrees of phase margin: %.0f fs rms, 1 kHz to 20 MHz (sim/pll_loop.py).  A bit "
         "lasts 267,000 fs." % (e["bw_khz"], e["pm_deg"], e["jitter_fs"])),
        ("part", "A CAPACITOR AT EVERY PIN",
         "The large ones are the data sheet's; 100 pF and 100 nF sit under the chip.  The rail is the PLL's own, +3V3_PLL: what is on it shows in the clock."),
    ], size=TXT, weights=[1.3, 1.05, 0.9, 0.9])
    return p("23"), p("22"), ends


def refbuf(x0, y0, w, h, ends):
    fr = F.frame(x0, y0, w, h, "THE CLOCK BACK TO THE FPGA", "117.2 MHz -> four LVDS copies -> the Brain-1", tx=22.86)
    x, y = x0 + 72.39, y0 + 54.61
    b_ = part("LMK1D1204", "U104", x, y, ref_at=(x - 13.97, y + 29.21), val_at=(x - 13.97, y + 30.48))
    p = b_.pin
    ip, im, v = p("6"), p("7"), p("8")
    xl, xt = x0 + 17.78, ip[0] - 12.7
    for (px, py), (xk, yk), ref, above in ((ip, ends[0], "C130", True), (im, ends[1], "C131", False)):
        a, b = lie("C 100nF", ref, xl + 11.43, py, above=above)
        W((xk, yk), (xk, py), a)
        W(b, (xt, py), (px, py))
        J(xt, py)
    t, m1 = stand("R 49.9", "R119", xt, ip[1] + 5.08)
    W((xt, ip[1]), t)
    m2, bt = stand("R 49.9", "R120", xt, im[1] - 5.08)
    W(bt, (xt, im[1]))
    W(m1, (xt, v[1]), m2)
    J(xt, v[1])
    W((xt, v[1]), v)
    a, b = lie("C 100nF", "C132", xt - 11.43, v[1])
    W(b, (xt, v[1]))
    gnd(*a)
    s = p("2")
    W((s[0] - 7.62, s[1]), s)
    port(s[0] - 7.62, s[1], "REFBUF_SEL", "input")
    for pn, ref, dx in (("3", "R121", 17.78), ("4", "R122", 5.08)):
        px, py = p(pn)
        W((px, py), (px - dx, py))
        hang("R 1k", ref, px - dx, py, text="left", drop=(G if pn == "4" else G + 2.54), fs=1.0)
    dec(p("5"), "+3V3_RF", [("C 100nF", "C133", -11.43), ("C 1uF", "C134", -24.13)], dy=5.08)
    U.gnd_row([p("1"), p("EP")])
    xo = p("9")[0] + 63.5
    for pp, pn, net, c1, c2 in (("9", "10", "REFCLK", "C135", "C136"), ("11", "12", "P2C_CLK", "C137", "C138")):
        for pin_, pol, ref, xx in ((pp, "P", c1, p(pp)[0] + 17.78), (pn, "N", c2, p(pp)[0] + 33.02)):
            a, b = lie("C 100nF", ref, xx, p(pin_)[1], above=(pol == "P"), fs=1.0)
            W(p(pin_), a)
            W(b, (xo, p(pin_)[1]))
            port(xo, p(pin_)[1], "%s_%s" % (net, pol), "output", side="r")
    # OUT2: + to a test jack, - into 49.9 ohm.  OUT3, unused: 100 ohm across
    o, on, z, zn = p("13"), p("14"), p("15"), p("16")
    a, b = lie("C 100nF", "C151", o[0] + 17.78, o[1], fs=1.0)
    W(o, a)
    nm(o[0] + 0.3, o[1], "REFCLK2_P", size=0.8)
    j = test_jack("MMCXS", "J104", b[0] + 33.02, o[1], "REFCLK", "TP_REFCLK")
    W(b, j.pin("1"))
    a, b = lie("C 100nF", "C152", o[0] + 33.02, on[1], above=False, fs=1.0)
    W(on, a)
    nm(on[0] + 0.3, on[1], "REFCLK2_N", size=0.8)
    xn = b[0] + 7.62
    W(b, (xn, on[1]))
    nm(b[0] + 0.2, on[1], "REFCLK2_NT", size=0.6)
    hang("R 49.9", "R142", xn, on[1], fs=1.0)
    x9 = z[0] + 10.16
    ym = z[1] + 15.24
    W(z, (x9, z[1]), (x9, ym - 3.81))
    stand("R 100", "R123", x9, ym)
    W(zn, (z[0] + 5.08, zn[1]), (z[0] + 5.08, ym + 6.35), (x9, ym + 6.35), (x9, ym + 3.81))
    F.foot(fr, [
        ("why", "WHY SEND IT BACK",
         "The Brain-1 makes its bits at the rate of REFCLK and dates its events with P2C_CLK.  Both come from the pod's own PLL, so bits "
         "sent, bits sampled and time counted keep a fixed relation, and the delay set in the PLL moves every bit at once."),
        ("part", "LMK1D1204",
         "One in, four LVDS out, 100 nF in each line.  The controller opens it (REFBUF_SEL) once the PLL is locked and the carrier's voltage "
         "is good: until then nothing drives the Brain-1's pins, as SYZYGY asks."),
    ], size=2.2)


def counted(x0, y0, w, h):
    """REF_MON: the reference to the FPGA as a logic signal.  With the squarer unfitted U105 takes it from SQ_P through C153, over
    a bias of VIO / 3; R124 to R126 belong to the squarer's second output and stay off with it."""
    fr = F.frame(x0, y0, w, h, "THE REFERENCE, COUNTED", "a little of it -> LVDS receiver -> logic -> the Brain-1")
    yp = y0 + 31.75
    yn, yb = yp + 10.16, yp + 40.64
    xs = x0 + 7.62
    a, b = lie("C 100nF", "C153", xs + 13.97, yp)
    W((xs, yp), a)
    nm(xs, yp, "SQ_P")
    xa, xb = xs + 25.4, xs + 53.34
    W(b, (xa, yp))
    J(xa, yp)
    nm(b[0] + 0.3, yp, "REF_MON_AC", size=0.6)
    a, b = lie("R 4.7k", "R149", (xa + xb) / 2, yp, above=False)
    W((xa, yp), a)
    W(b, (xb, yp))
    a, b = lie("C 12pF", "C155", (xa + xb) / 2, yp - 8.89)
    W((xa, yp), (xa, yp - 8.89), a)
    W(b, (xb, yp - 8.89), (xb, yp))
    J(xb, yp)
    x1, x2, x3, x4, x5 = xb + 5.08, xb + 19.05, xb + 27.94, xb + 40.64, xb + 53.34
    u = U.part_at_pin("SN65LVDS2", "U105", "3", x5 + 7.62, yp, ref_at=(x5 + 27.94, yp + 12.7), val_at=(x5 + 27.94, yp + 13.97), justify="left")
    p = u.pin
    W((xb, yp), (x1, yp), (x2, yp), (x5, yp), p("3"))
    nm(x2 + 0.6, yp, "REF_OUT2P", size=0.8)
    for x in (x1, x2, x5):
        J(x, yp)
    xk = p("4")[0] - 3.81
    W(p("4"), (xk, p("4")[1]), (xk, yn), (x5, yn), (x4, yn), (x3, yn))
    J(x5, yn)
    J(x4, yn)
    nm(x3 + 0.6, yn, "REF_OUT2N", size=0.8)
    t, bt = stand("R 10k", "R150", x1, yb - 6.35)
    W((x1, yp), t)
    W(bt, (x1, yb))
    t, bt = stand("R 10k", "R153", x3, yb - 6.35)
    W((x3, yn), t)
    W(bt, (x3, yb))
    hang("R 150", "R124", x2, yp, dnp=True)
    hang("R 150", "R125", x4, yn, dnp=True)
    t, bt = stand("R 100", "R126", x5, (yp + yn) / 2, dnp=True, text="left")
    W((x5, yp), t)
    W(bt, (x5, yn))
    # the bias: a third of VIO
    xv, xg, xc = xb - 24.13, xb - 24.13, xb - 7.62
    W((xv, yb), (xc, yb), (x1, yb), (x3, yb))
    J(xc, yb)
    J(x1, yb)
    J(xv, yb)
    pull("R 20k", "R151", xv, yb, "VIO")
    hang("R 10k", "R152", xg, yb)
    hang("C 100nF", "C154", xc, yb)
    nm(x1 + 1.27, yb, "REF_MON_BIAS", size=0.8)
    dec(p("1"), "VIO", [("C 100nF", "C139", 10.16)])
    gnd(*p("2"))
    o = p("5")
    a, b = lie("R 47.5", "R154", o[0] + 15.24, o[1])
    W(o, a)
    nm(o[0] + 0.3, o[1], "REF_MON_SRC", size=0.7)
    W(b, (b[0] + 3.81, o[1]))
    port(b[0] + 3.81, o[1], "S_REF_MON", "output", side="r")
    F.foot(fr, [
        ("why", "WHY COUNT THE REFERENCE",
         "Everything on this board is a multiple of the GPSDO's frequency.  The FPGA counts it against its own oscillator and against every "
         "pulse per second, so a missing, wrong or drifting reference is known in flight, not a week later."),
        ("part", "RESISTORS CROSSED OUT",
         "R124 to R126 end the squarer's second output and stay off with it.  47.5 ohm at the receiver's output keeps its edge from ringing past "
         "what the FPGA's pin may see."),
    ], size=2.1, weights=[1.15, 1])


def tuning(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "THE TUNING VOLTAGE", "Vtune -> follower -> slow ADC")
    xl, yr = x0 + 10.16, y0 + 41.91
    a, b = lie("R 100k", "R127", xl + 12.7, yr)
    W((xl, yr), a)
    nm(xl, yr, "VTUNE", size=0.9)
    op = U.part_at_pin("TLV9061", "U108", "3", xl + 40.64, yr, ref_at=(xl + 50.8, yr - 8.89), val_at=(xl + 50.8, yr + 12.7))
    p = op.pin
    W(b, p("3"))
    nm(b[0] + 0.6, yr, "VTUNE_BUF_IN", size=0.8)
    q, m = p("1"), p("4")
    xf, yf = q[0] + 5.08, m[1] + 15.24
    W(q, (xf, q[1]), (xf + 10.16, q[1]))
    W((xf, q[1]), (xf, yf), (m[0] - 5.08, yf), (m[0] - 5.08, m[1]), m)
    J(xf, q[1])
    port(xf + 10.16, q[1], "VTUNE_MON", "output", side="r")
    nm(xf + 0.6, q[1], "VTUNE_MON", size=0.7)
    dec(p("5"), "+3V3", [("C 100nF", "C140", -10.16)])
    gnd(*p("2"))
    F.foot(fr, [
        ("why", "WHY WATCH IT",
         "A locked PLL holds its oscillator with this voltage.  Where it stands says how much range is left as the board warms, and a jump is "
         "the first sign of a disturbed clock.  Lock detect only says yes or no."),
        ("warn", "DO NOT TOUCH THE LOOP",
         "Current drawn here puts spurs on the clock.  R127 stands right at the loop filter, and the follower takes 0.5 pA."),
    ], size=1.9)


def meters(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "TWO LEVEL METERS", "the reference and the 3.75 GHz clock -> RMS detector -> a voltage")
    y = y0 + 45.72
    for x, ref, src, rs, rt, name, r in (
            (x0 + 76.2, "U106", "REF_PAD", ("R 330", "R128"), "R129", "DET_REF",
             dict(cin="C141", cd="C142", cc="C143", c1="C144", c2="C145", rd="R130", rv="R131")),
            (x0 + 210.82, "U107", "CLK_Q2P", ("R 470", "R132"), "R133", "DET_CLK",
             dict(cin="C146", cd="C147", cc="C148", c1="C149", c2="C150", rd="R134", rv="R135"))):
        e = T.detector(ref, x, y, r, name, out_shape="output", out_len=10.16,
                       nets={"in": name + "_IN", "vinm": name + "_VINM", "decl": name + "_DECL", "crms": name + "_CRMS", "declr": name + "_DECLR"})
        xt = e[0] - 7.62
        W((xt, e[1]), e)
        J(xt, e[1])
        nm(xt + 0.3, e[1], name + "_T", size=0.7)
        hang("R 49.9 TF", rt, xt, e[1], text="left")
        a, b = lie(rs[0], rs[1], xt - 10.16, e[1])
        W(b, (xt, e[1]))
        W((a[0] - 8.89, e[1]), a)
        nm(a[0] - 8.89, e[1], src, size=0.8)
    F.foot(fr, [
        ("why", "WHY MEASURE THESE TWO",
         "A weak reference makes the PLL noisy and a weak clock makes the flip-flops miss, long before either fails.  Each meter takes a small, "
         "constant part of the signal and turns its power into a voltage that the slow converter reads."),
        ("part", "ADL5904",
         "An RMS detector up to 6 GHz: 36.5 mV a dB from -30 to +15 dBm, the true power whatever the shape of the wave.  The same circuit "
         "watches OUT A and OUT B.  Its built-in comparator is not used."),
    ], size=2.2)


def build(S):
    assert U.RC3 == 11, "gen/sch_signal.py draws netlist revision 11; older ones: this file at commit c9bd78d"
    U.begin(S, ref_base=100)
    F.head("Signal: one clock, two trains of bits", "The GPSDO's reference times thirty; two flip-flops that put the Brain-1's bits on "
           "that clock; two outputs with their stubs, meters, attenuators and pads; and what watches the clock.")
    x, y, g = 15.24, 27.94, 2.54
    wl, wm, hm = 212.09, 302.26, 345.44
    hr = 157.48
    reference(x, y, wl, hr)
    pa, pm, ends = synthesizer(x, y + hr + g, wl, hm - hr - g)
    retiming(x + wl + g, y, wm, hm, pa, pm)
    xr = x + wl + wm + 2 * g
    wr = 825.5 - xr
    ho = 171.45
    output("A", xr, y, wr, ho)
    output("B", xr, y + ho + g, wr, ho)
    yb, hb = y + hm + g, 161.29
    w1, w2, w3 = 187.96, 224.79, 119.38
    counted(x, yb, w1, hb)
    refbuf(x + w1 + g, yb, w2, hb, ends)
    tuning(x + w1 + w2 + 2 * g, yb, w3, hb)
    meters(x + w1 + w2 + w3 + 3 * g, yb, 825.5 - x - w1 - w2 - w3 - 3 * g, hb)
