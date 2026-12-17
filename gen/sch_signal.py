"""The signal sheet (A0): an expanded block diagram, left to right (docs/SCHEMATIC_STYLE.md).

    REF IN -> 6 dB pad -> LTC6957-1 squarer -> LMX2572 (3.75 GHz) -> ADCLK944 fanout --+--> flip-flop A's clock (up)
                                           +-> LMK1D1204 -> REFCLK, P2C_CLK            +--> flip-flop B's clock (down)
    TX lane -> AC coupling -> NB7V52M flip-flop -> balun -> [the band sheet's filter bank] -> printed stubs
            -> detector tap -> PE43711 attenuator -> (optional amplifier) -> 10 dB pad -> ESD -> SMA

The clock chain runs across the middle; the two flip-flops stand to the right of the fanout, channel A's row above the
clock row and channel B's below, so each bit clock runs right and then up or down into its flip-flop.  Telemetry and
test access (round seven, docs/TELEMETRY.md) is drawn where it taps: REF_MON at the squarer's OUT2, DET_REF under the
input pad, the Vtune follower under the loop filter, DET_CLK and the bit clock's MMCX at the fanout, each channel's
MMCX jacks at the nodes they watch.

References: the clock 1xx, channel A 2xx, channel B 3xx (the two channels are drawn by one function and differ only in
their names and hundreds).  Every reference is written out: the board is placed by reference, so none may move when
the drawing does.  Values chosen by a calculation come from build/budget.json, build/filter_design.json and
build/pll_loop.json through gen/levels.py.

Still joined by name, on purpose: SPI_SCK and SPI_MOSI (the PLL in the middle, an attenuator at the far end of each
channel) and TX_EN_3V3 (a gate under each flip-flop).  Each appears as a hierarchical label where it is used; a wire
between them would run the height of the page through channel B's inputs or its output pair.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import sch_util as U
from sch_util import G, part, vpart, gnd, flag, W, J, note, title, series, down, up, chain, hier, name
import levels as LV

Y_A, Y_P, Y_B = 127.0, 381.0, 635.0           # channel A's RF line, the PLL's centre (the clock row), channel B's RF line
X_P = 289.56                                 # the PLL's centre
X_FO = X_P + 50.8 + 114.3 + 17.78            # the fanout's centre (its CLK pin 114.3 right of the PLL's RFout pins)
X_Q = X_FO + 17.78                           # the fanout's output pins
XI1, XI2, XO1, XO2 = X_Q + 15.24, X_Q + 17.78, X_Q + 40.64, X_Q + 43.18    # the clock pairs' columns (fanout())
X_FF = X_Q + 111.76                          # the flip-flops' centre


def hres(key, ref, xc, y, pin1="left", above=True, fsize=1.27, **kw):
    """A two-pin part lying on row y with pin 1 at the left or the right end (the netlist says which); its name and
    value above the part (or below).  Returns (left end, right end)."""
    ra, va = (y - 5.08, y - 3.81) if above else (y + 3.81, y + 5.08)
    pl = part(key, ref, xc, y, rot=90 if pin1 == "left" else 270, ref_at=(xc, ra), val_at=(xc, va), fsize=fsize,
              justify="center", **kw)
    a, b = sorted(U._pins(pl), key=lambda q: q[0])
    return a, b


def vres(key, ref, x, yc, pin1="top", text="right", fsize=1.27, **kw):
    """A two-pin part standing on column x with pin 1 on top or at the bottom.  Returns (top end, bottom end)."""
    pl = part(key, ref, x, yc, rot=0 if pin1 == "top" else 180, text=text, fsize=fsize, **kw)
    a, b = sorted(U._pins(pl), key=lambda q: q[1])
    return a, b


def jack(key, ref, x, y, value, mirror=None, ref_below=False, val_at=None):
    """A coaxial jack with its pin at (x, y) and its ground below: pin on the left (an output or a monitor), or
    mirrored, pin on the right (an input, or a monitor fed from its right).  Its name above the body, what it carries
    beside its ground, on the side away from the pin's wire."""
    c = x - 5.08 if mirror else x + 5.08
    if mirror:
        kw = dict(ref_at=(c + 2.54, y - 5.08), val_at=(c - 2.54, y + 3.81), justify="right")
    else:
        kw = dict(ref_at=(c - 2.54, y - 5.08), val_at=(c + 2.54, y + 3.81), justify="left")
        if ref_below:                                    # (something stands over the jack: both beside its ground)
            kw = dict(ref_at=(c + 2.54, y + 3.81), val_at=(c + 2.54, y + 5.08), justify="left")
    if val_at:                                           # (a long value: put where there is paper; left-justified)
        kw["val_at"], kw["justify"] = val_at, "left"
    j = U.part_at_pin(key, ref, "1", x, y, value=value, mirror=mirror, **kw)
    gnd(*j.pin("2"))
    return j


def decap_row(x, y, caps, rail, pitch=7.62, dy=7.62):
    """Decoupling on a column that ends at (x, y), where the capacitors stand too close for names beside them: a
    riser to the bar, the rail's flag above it, each capacitor hanging from the bar to its own ground with its name
    and value above the bar.  caps: (part key, reference), nearest first."""
    yj = y - dy
    W((x, y), (x, yj), (x, yj - 2 * G))                  # the flag a row higher than usual: clear of the names
    flag(rail, x, yj - 2 * G)
    J(x, yj)
    xx = x
    for k, (key, ref) in enumerate(caps):
        x2 = x + (k + 1) * pitch
        W((xx, yj), (x2, yj))
        xx = x2
        part(key, ref, x2, yj + 3.81, ref_at=(x2, yj - 3.81), val_at=(x2, yj - 2.54), justify="center", fsize=1.0)
        gnd(x2, yj + 7.62)
    return yj


def pull_h(key, ref, x, y, side, pin1_near=True, **kw):
    """A pull-down lying sideways off a vertical wire at (x, y): to the right (side +1) or the left (-1), its far end
    to ground.  pin1_near: pin 1 is the end on the wire."""
    J(x, y)
    left1 = (side > 0) == pin1_near
    a, b = hres(key, ref, x + side * 6.35, y, pin1="left" if left1 else "right", fsize=1.0, **kw)
    near, far = (a, b) if side > 0 else (b, a)
    W((x, y), near)
    gnd(*far)


def tap_p(x, y0, r_ref, c_ref, net):
    """The loopback tap standing on a line at (x, y0): 20 ohm (sim/bias_lb.py: 1.26 x the receiver's minimum at
    10 MHz), 100 nF, then the LOOP?_T hierarchical label on top (rev B: to the RX mux on the GNSS sheet; P28 option Y,
    2026-11-26: through the tap's own switch there, which puts a 49.9 ohm dummy on the tap in flight)."""
    vpart("R 20", r_ref, x, y0 - G - 3.81, text="right", fsize=1.0)
    W((x, y0), (x, y0 - G))
    vpart("C 100nF", c_ref, x, y0 - 2 * G - 7.62 - 3.81, text="right", fsize=1.0)
    W((x, y0 - G - 7.62), (x, y0 - 2 * G - 7.62))
    W((x, y0 - 2 * G - 15.24), (x, y0 - 3 * G - 15.24))
    U.S.hlabel(x, y0 - 3 * G - 15.24, net, shape="output", rot=90)


def hlabel_down(x, y, net, shape="output"):
    """A hierarchical label pointing down (rot 270).  kisch models its text above the anchor; it hangs below: put the
    overlap model right (tools/kisch.py is not this module's to change)."""
    S = U.S
    S.hlabel(x, y, net, shape=shape, rot=270)
    w = U.kisch.text_w(net, 1.27)
    S.texts[-1] = (x - 0.9, y + 1.5, x + 0.9, y + 1.5 + w, net)


def tap_n(x, y0, r_ref, c_ref, net):
    """The same tap hanging from the Q-bar row: 20 ohm, 100 nF, the label below."""
    vres("R 20", r_ref, x, y0 + G + 3.81, pin1="bottom", fsize=1.0)
    W((x, y0), (x, y0 + G))
    vres("C 100nF", c_ref, x, y0 + 2 * G + 7.62 + 3.81, pin1="bottom", fsize=1.0)
    W((x, y0 + G + 7.62), (x, y0 + 2 * G + 7.62))
    W((x, y0 + 2 * G + 15.24), (x, y0 + 3 * G + 15.24))
    hlabel_down(x, y0 + 3 * G + 15.24, net)


def feed(x, y0, d, refs, cap=None, cap_right=False, spare=None):
    """A flip-flop output's DC feed from the node (x, y0), going up (d = -1) or down (d = +1): 100 nH, then 330 nH
    with 680 ohm across it, then 10 uH with 680 ohm across it, to +2V5_CML (sim/bias_lb.py: >= 414 ohm from 10 MHz to
    1.5 GHz at every tolerance corner, no dips).  refs: the five references in that order; cap: the 100 nF at the
    rail end, to ground (one per channel)."""
    def stage(key, ref, yy):
        yc = yy + d * (G + 3.81)
        t, b = vpart(key, ref, x, yc, text="right", fsize=1.0)
        near, far = (b, t) if d < 0 else (t, b)
        W((x, yy), near)
        return near, far, yc
    near, far, _ = stage("L100N", refs[0], y0)
    yy = far[1]
    for lkey, lref, rref in (("L330N", refs[1], refs[2]), ("L10U", refs[3], refs[4])):
        near, far, yc = stage(lkey, lref, yy)
        rt, rb = vpart("R 680", rref, x - 5.08, yc, text="left", fsize=1.0)
        rn, rf = (rb, rt) if d < 0 else (rt, rb)
        W(near, rn)
        W(far, rf)
        J(*near)
        J(*far)
        yy = far[1]
    ye = yy + d * G
    W((x, yy), (x, ye))
    flag("+2V5_CML", x, ye)
    if cap and cap_right:                # (RC3: the Q-bar feed's, inside its loop; the flip-flop's labels are to the left)
        W((x, yy), (x + 10.16, yy))
        down("C 100nF", x + 10.16, yy, ref=cap, text="right")
        if spare:                        # (RC3, the coordinator: an unfitted spare pad beside it)
            J(x + 10.16, yy)
            W((x + 10.16, yy), (x + 20.32, yy))
            down("C 100nF", x + 20.32, yy, ref=spare, text="right", dnp=True)
    elif cap:
        J(x - 5.08, yy)
        W((x - 5.08, yy), (x - 17.78, yy))
        down("C 100nF", x - 17.78, yy, ref=cap, text="left")
        if spare:
            J(x - 17.78, yy)
            W((x - 17.78, yy), (x - 27.94, yy))
            down("C 100nF", x - 27.94, yy, ref=spare, text="left", dnp=True)


def detector(d, n, refs, out):
    """An ADL5904's own parts, each at its pin (its data sheet's basic connections).  d: the placed chip (its RFIN is
    wired by the caller); n: the names of its DECL, DECLR, CRMS and VIN- nets; refs: the 4.02 ohm, the DECLR 100 nF,
    the CRMS 100 nF, the 10 k, the supply's 100 pF and 100 nF; out: the hierarchical label on VRMS."""
    S = U.S
    decl, declr, crms, vinm = n
    r402, c_dr, c_cr, r10k, c_p, c_n = refs
    x, yb = d.at[0], d.pin("14")[1]
    for p in ("2", "6", "8", "3", "12", "13"):                 # DNC, VCAL, the comparator's Q and Q-bar: open
        S.nc(*d.pin(p))
    # the supply: both VPOS pins on one bar, 100 pF and 100 nF beside them
    yj = U.decouple(*d.pin("5"), ["C 100pF", "C 100nF"], [c_p, c_n], "+3V3_RF", pitch=10.16)
    W(d.pin("7"), (d.pin("7")[0], yj))
    # ground and the pad; RST low
    g1, ge = d.pin("11"), d.pin("EP")
    W(g1, (g1[0], yb + G), (ge[0], yb + G))
    W(ge, (ge[0], yb + G))
    gnd(ge[0], yb + G)
    rs = d.pin("15")
    W(rs, (rs[0], yb + 7.62))
    gnd(rs[0], yb + 7.62)
    # ENBL high
    en = d.pin("14")
    W(en, (en[0], yb + 5.08), (x - 20.32, yb + 5.08))
    flag("+3V3_RF", x - 20.32, yb + 5.08)
    # VIN- held at the supply through 10 k: the envelope comparator is not used
    vi = d.pin("16")
    r3 = yb + 15.24
    a, b = hres("R 10k", r10k, x - 25.4, r3, pin1="left")
    W(vi, (vi[0], r3), b)
    W(a, (x - 34.29, r3))
    flag("+3V3_RF", x - 34.29, r3)
    name(x - 20.32, r3, vinm, size=1.0)
    # DECL: 4.02 ohm and 100 nF to ground; CRMS: 100 nF from DECL
    de, cr = d.pin("4"), d.pin("9")
    r4, rc = yb + 25.4, yb + 10.16
    W(de, (de[0], r4))
    J(de[0], r4)
    name(de[0] - 0.4, yb + 21.6, decl, justify="right bottom", size=1.0)
    a, b = hres("C 100nF", c_cr, x + 3.81, r4, pin1="left")
    W((de[0], r4), a)
    W(b, (x + 13.97, r4), (x + 13.97, rc), (cr[0], rc), cr)
    name(cr[0] + 2.0, rc, crms, size=1.0)
    _, rb = down("R 4.02", de[0], r4, net=None, ref=r402, text="left", fsize=1.27)
    name(rb[0] + 0.4, rb[1] + 1.9, declr, size=1.0)
    down("C 100nF", rb[0], rb[1], ref=c_dr, text="left", fsize=1.27)
    # VRMS out
    vo = d.pin("10")
    W(vo, (vo[0] + 10.16, vo[1]))
    hier(vo[0] + 10.16, vo[1], out, "output", 0)


def channel(S, ch, y, base):
    """One channel, its RF line on row y (the flip-flop's Q row continues through the balun into it).
    ch: "A" (lane 0) or "B" (lane 1).  Returns where its two clock legs start (the left ends of its two 100 pF
    capacitors); fanout() draws the runs to them."""
    lane = {"A": "0", "B": "1"}[ch]
    h = base // 100
    R = lambda k: "R%d%02d" % (h, k)
    C = lambda k: "C%d%02d" % (h, k)
    L = lambda k: "L%d%02d" % (h, k)
    title(X_FF - 63.5, y - 53.34, "Channel %s: transceiver lane %s, retimed, filtered, levelled, to OUT %s" % (ch, lane, ch), size=2.5)
    xff, yf = X_FF, y + 5.08
    ff = part("NB7V52M", "U%d01" % h, xff, yf, val_at=(xff + 13.97, yf + 12.7))
    # --- data in: TXn from the connector sheet, AC-coupled (the SYZYGY spec: the pod couples).  The upper leg rides
    # higher so each capacitor's name sits clear of the other leg.  The lane's P and N are swapped here (2026-11-26,
    # pod fix agent 3, coordinator's approval): TXn_P goes to D-bar, TXn_N to D, so the pair runs coupled from J1 (P west
    # of N) to its DC blocks (C?01 east of C?02) with no crossing; the GTP's TXPOLARITY = 1 (gateware/rtl/dctx_top.v)
    # inverts it back, so the pattern at the jack is unchanged.
    (dpx, dpy), (dnx, dny) = ff.pin("2"), ff.pin("3")
    xl, xc = xff - 50.8, xff - 33.02
    yr = dpy - 7.62
    a, b = series("C 100nF", xc, yr, ref=C(1), above=True, fsize=1.27)
    W((xl, yr), a)
    W(b, (xff - 22.86, yr), (xff - 22.86, dpy), (dpx, dpy))
    hier(xl, yr, "TX%s_N" % lane, "input", 180)
    a, b = series("C 100nF", xc, dny, ref=C(2), above=True, fsize=1.27)
    W((xl, dny), a)
    W(b, (dnx, dny))
    hier(xl, dny, "TX%s_P" % lane, "input", 180)
    # --- the 3.75 GHz clock in: 100 pF C0G on each leg; the N leg rides lower.  The legs come from the fanout
    # (fanout() draws them): channel A's from below, channel B's from above.
    (cpx, cpy), (cnx, cny) = ff.pin("6"), ff.pin("7")
    a_p, b_p = series("C 100pF", xff - 43.18, cpy, ref=C(3), above=False, fsize=1.27)
    W(b_p, (cpx, cpy))
    yn = cny + 7.62
    a_n, b_n = series("C 100pF", xff - 53.34, yn, ref=C(4), above=False, fsize=1.27)
    W(b_n, (xff - 22.86, yn), (xff - 22.86, cny), (cnx, cny))
    ends = {"P": a_p, "N": a_n}
    # (2026-11-26, S3's PDN rule, SIMULATION_PLAN.md section 5: the 100 pF and 100 nF within 1 mm of pin 12, and a 1 uF
    # X7R beside them).  Drawn to the left of the pin, above the data legs: the Q feed stands to the right.
    U.decouple(*ff.pin("12"), ["C 100pF", "C 100nF", "C 1uF X7R"], [C(5), C(6), C(98)], "+2V5_CML", side=-1, dy=17.78)
    if U.RC3 >= 3:
        # (RC3 revision 3, item 4; DECISIONS A4; the ECP5's rp13) the Kelvin tap of +2V5_CML at this flip-flop: 16.9 k
        # thin film whose pad 1 stands on the VCC pin's own pad on the board (U?01 pin 12), not on the plane: the top
        # half of a 1:1 divider whose bottom half and 100 nF sit at the lane's 16-bit converter (control sheet).  Its
        # pad 1 is +2V5_CML: drawn here with the rail's flag, beside the thermometer (the pin's own riser is full)
        xk, yk = xff - 60.96, yf - 30.48
        up("R 16.9k TF", xk, yk, "+2V5_CML", ref=R(95), text="left", fsize=1.0)
        W((xk, yk), (xk + 7.62, yk))
        hier(xk + 7.62, yk, "CML_SNS_%s" % ch, "output", 0)
        S.text(xk - 2.0, yk + 4.0, "R%d95: Kelvin, at U%d01.12" % (h, h), size=1.0)
        # the thermometer: an 0402 NTC on the bottom directly under this flip-flop, both ends to its lane's converter,
        # which feeds it about 11 uA through 100 k and reads it against a 200 k thin film
        xt, yt = xff - 27.94, yf - 45.72
        th = part("NTC 10k", "TH%d01" % h, xt, yt, rot=90, ref_at=(xt, yt - 4.3), val_at=(xt, yt - 3.0), fsize=1.0,
                  justify="center")
        (tax, tay), (tbx, tby) = sorted((th.pin("1"), th.pin("2")), key=lambda q: q[0])
        W((tax - 5.08, tay), (tax, tay))
        hier(tax - 5.08, tay, "FF_NTC_%s_P" % ch, "passive", 180)
        W((tbx, tby), (tbx + 5.08, tby))
        hier(tbx + 5.08, tby, "FF_NTC_%s_N" % ch, "passive", 0)
        S.text(xt - 14, yt + 6.35, "TH%d01: on the bottom, under U%d01" % (h, h), size=1.0)
    # --- the termination bias: VTD, VTD-bar, VTCLK, VTCLK-bar, VTR and R on one bar; 49.9 ohm over 150 ohm from
    # +2V5_CML, 1.88 V, 100 nF.  Stiff (37 ohm): six inputs' worst-case bias currents (+-250 uA each) move it 0.06 V.
    by = yf + 17.78
    xs = []
    for pn in ("1", "4", "5", "8", "13", "14"):
        px, py = ff.pin(pn)
        W((px, py), (px, by))
        xs.append(px)
    U.line(by, xs)
    for x in xs[1:-1]:
        J(x, by)
    x1 = xs[0]
    ynode = yf + 35.56
    W((x1, by), (x1, ynode))
    J(x1, yf + 22.86)
    W((x1, yf + 22.86), (x1 + 5.08, yf + 22.86))
    down("C 100nF", x1 + 5.08, yf + 22.86, ref=C(7), text="right", drop=0, fsize=1.27)
    J(x1, ynode)
    xr = x1 - 5.08
    W((x1, ynode), (xr, ynode))
    t, b = vpart("R 49.9", R(1), xr, ynode - G - 3.81, text="left", fsize=1.27)
    W(b, (xr, ynode))
    flag("+2V5_CML", *t)
    down("R 150", x1, ynode, ref=R(2), text="right", fsize=1.27)
    S.nc(*ff.pin("16"))                  # VTR-bar open: R-bar's internal 50 ohm carries no current
    # (pod power helper, 2026-11-26, P26: the VT bias resistor's rail pin, 100 pF and 100 nF within 1 mm, placed under it
    # by gen/decap_plan.vt_bias): at the resistor's rail end
    xk = xr
    for key, ref in ((("C 100nF", C(81)),) + ((("C 100pF", C(80)),) if h == 2 or U.RC3 >= 2 else ())):   # (2026-11-27) no C380: no
        xk -= 12.7                                                                       # spot at R301 clear of HEAT1_I
        W((xk + 12.7, t[1]), (xk, t[1]))
        down(key, xk, t[1], ref=ref, text="left", drop=0, fsize=1.27)
    if h == 2 or U.RC3 >= 2:                                                      # (RC3: C380 back)
        J(xr - 12.7, t[1])
    for pin in ("9", "EP"):
        gnd(*ff.pin(pin))
    # --- the enable, in from the left: the AND of the FPGA's TX_EN and the pMCU's FF_EN_x.  R-bar is pulled to
    # +2V5_CML by 1 k (run), and to 1.36 V through 1.2 k when the gate's output is low (reset); 545 ohm: R-bar's
    # worst-case input current moves it 0.14 V
    rbx, rby = ff.pin("15")
    ypu, yg = yf + 25.4, yf + 66.04
    W((rbx, rby), (rbx, yg))
    J(rbx, ypu)
    a, b = series("R 1k", rbx + 7.62, ypu, ref=R(3), above=True, fsize=1.27)
    W((rbx, ypu), a)
    W(b, (b[0] + 5.08, ypu))
    flag("+2V5_CML", b[0] + 5.08, ypu)
    gate = U.part_at_pin("LVC1G08", "U%d02" % h, "4", xff - 12.7, yg, val_at=(xff - 22.86, yg + 6.6))
    a, b = hres("R 1.2k", R(4), xff - 2.54, yg, pin1="right", above=False)
    W(gate.pin("4"), a)
    W(b, (rbx, yg))
    for pin, net in (("1", "TX_EN_3V3"), ("2", "FF_EN_%s" % ch)):
        px, py = gate.pin(pin)
        W((px, py), (px - 7.62, py))
        hier(px - 7.62, py, net, "input", 180)
    if U.RC3 >= 2:                       # (RC3 item 8) the gate's own 100 nF at its supply pin
        U.decouple(*gate.pin("5"), ["C 100nF"], [C(16)], "+2V5_CML", side=-1, pitch=10.16, dy=10.16)
    else:
        flag("+2V5_CML", *gate.pin("5"))
    gnd(*gate.pin("3"))
    note(xff - 110, yg - 12, "74LVC1G08 AND gate on +2V5_CML: OUT %s is silent unless BOTH the FPGA's TX_EN and the "
         "pMCU's FF_EN_%s are high.  The gate's output low pulls R-bar to 1.36 V through 1.2 k against 1 k (R sits at "
         "the 1.88 V bias: reset, Q low); high, R-bar goes to 2.5 V (run).  VTR-bar is open, so the bias carries no "
         "reset current.  TX_EN is pulled down on the pod: a Brain-1 that is off or configuring leaves OUT %s silent."
         % (ch, ch, ch), cols=50, size=1.27)
    # --- the outputs.  Q runs straight on along the RF row through its 10 nF to the balun; its choke to +2V5_CML, its
    # loopback tap (20 ohm, 100 nF, to the lane's receiver) and the GNSS sampler's injection (330 ohm; the GNSS sheet,
    # FRONTEND.md 1.5) stand above it.  Q-bar dips into a loop below: its choke stands inside the loop, its tap and its
    # injection hang under it, and it comes back up into the balun's other input.
    (qx, qy), (nqx, nqy) = ff.pin("11"), ff.pin("10")
    bal = U.part_at_pin("ETC1-1-13", "T%d01" % h, "3", xff + 81.28, qy, ref_at=(xff + 93.98, qy + 7.62), val_at=(xff + 93.98, qy + 8.89))
    yu = yf + 40.64
    xq1, xq2, xq3, xc9 = xff + 35.56, xff + 48.26, xff + 58.42, xff + 71.12
    W((qx, qy), (xq1, qy), (xq2, qy), (xq3, qy))
    feed(xq1, qy, -1, [L(86), L(87), R(87), L(88), R(88)], cap=C(86), spare=C(18) if U.RC3 >= 2 else None)
    J(xq1, qy)
    tap_p(xq2, qy, R(5), C(8), "LOOP%s_T_P" % lane)      # P28 (option Y): to the tap's own switch (GNSS sheet)
    J(xq2, qy)
    name(qx + 2.54, qy, "FFQ_%s" % ch, size=1.0)
    t, b = vres("R 330", R(84), xq3, qy - G - 3.81, pin1="bottom", fsize=1.0)
    W((xq3, qy), b)
    W(t, (xq3, qy - 2 * G - 7.62))
    S.hlabel(xq3, qy - 2 * G - 7.62, "INJ%s_P" % lane, shape="output", rot=90)
    J(xq3, qy)
    a, b = series("C 10nF C0G", xc9, qy, ref=C(9), above=True, fsize=1.27)
    W((xq3, qy), a)
    W(b, bal.pin("3"))
    xn0, xn1, xn2, xn3 = xff + 27.94, xff + 43.18, xff + 53.34, xff + 63.5
    W((nqx, nqy), (xn0, nqy), (xn0, yu), (xn1, yu), (xn2, yu), (xn3, yu))
    feed(xn1, yu, -1, [L(89), L(90), R(90), L(91), R(91)], cap=C(89) if U.RC3 >= 2 else None, cap_right=True,
         spare=C(19) if U.RC3 >= 2 else None)   # (RC3 item 15: the
    # bypass at the string's rail end, as the Q feed's C?86; not at the 100 nH's own far pad, which would short the
    # low band: Schematic agent 1 and the coordinator, 2026-12-01)
    J(xn1, yu)
    tap_n(xn2, yu, R(6), C(10), "LOOP%s_T_N" % lane)
    J(xn2, yu)
    name(xn0 + 2.54, yu, "FFQB_%s" % ch, size=1.0)
    t, b = vres("R 330", R(85), xn3, yu + G + 3.81, pin1="top", fsize=1.0)
    W((xn3, yu), t)
    W(b, (xn3, yu + 2 * G + 7.62))
    hlabel_down(xn3, yu + 2 * G + 7.62, "INJ%s_N" % lane)
    J(xn3, yu)
    a, b = series("C 10nF C0G", xc9, yu, ref=C(11), above=False, fsize=1.27)
    W((xn3, yu), a)
    p5 = bal.pin("5")
    W(b, (xff + 78.74, yu), (xff + 78.74, p5[1]), p5)
    gnd(*bal.pin("2"))
    gnd(*bal.pin("4"))
    x0, y0 = bal.pin("1")
    assert abs(y0 - y) < 0.01, (y0, y)
    U.sig(x0 + 2, y + 12, LV.txt("BALUN_OUT"), cols=26)
    # --- out to the filter bank (the band sheet) and back; the FF test point (TELEMETRY.md item 9) behind 1 k -------
    xt1 = x0 + 7.62
    W((x0, y), (xt1, y), (x0 + 33.02, y))
    hier(x0 + 33.02, y, "BANK_%s_IN" % ch, "output", 0)
    name(xt1 + 2.54, y, "BANK_%s_IN" % ch, size=1.0)
    monitor(xt1, y, "R%d" % (138 + (h - 2)), "J%d02" % h, "FF %s" % ch, "TP_FF_%s" % ch, "MMCX")
    xb = x0 + 101.6
    hier(xb, y, "BANK_%s_OUT" % ch, "input", 180)
    U.box(x0 + 49.53, y - 15.24, 36.83, 30.48)
    for dy, s in ((-10.16, "FILTER BANK"), (-7.62, "(the band sheet)"), (-2.54, "four rows between"), (0, "two PE42540 switches:"),
                  (3.81, "A 10-350 MHz"), (6.35, "B 200-1100 MHz"), (8.89, "C 650-1875 MHz"), (11.43, "D 200-1500 MHz")):
        S.text(x0 + 52.07, y + dy, s, size=1.27, bold=(dy == -10.16))
    S.text(x0 + 49.53, y + 20.32, "C and D stop GNSS L1; their patterns notch L2", size=1.27)
    # --- the printed stubs (every band), the detector tap -----------------------------------------------------------
    items = [("W", 2.54)] + LV.stub_items(base)
    xe, ye = chain(xb, y, items, pitch=12.7)
    # detector tap (rev B): 220 ohm down from the line to node T (49.9 ohm to ground there), 10 nF into the ADL5904
    # (sim/consigned_parts/README.md change 5: its range starts at -30 dBm; 470 ohm would have given -24 dBm at the
    # LTC5582's 40 MHz and no specification below; 220 ohm gives about -18 dBm, 0.36 dB more path loss)
    xt = xe + 10.16
    W((xe, y), (xt, y))
    J(xt, y)
    ty = y + 35.56
    _, rb = down("R 220 TF", xt, y, net=None, ref=R(7), text="right", drop=G, fsize=1.27)
    W(rb, (xt, ty))
    J(xt, ty)
    W((xt, ty), (xt - 7.62, ty))
    down("R 49.9 TF", xt - 7.62, ty, ref=R(8), text="left", fsize=1.27)
    a, b = series("C 10nF C0G", xt + 10.16, ty, ref=C(12), fsize=1.27)
    W((xt, ty), a)
    det = U.part_at_pin("ADL5904", "U%d03" % h, "1", b[0] + 7.62, ty, val_at=(b[0] + 7.62 + 17.78 + 13.97, ty + 6.35 + 10.16))
    W(b, det.pin("1"))
    name(b[0] + 0.5, ty, "DETIN_%s" % ch, size=1.0)
    dn = lambda s_: "%s_%s" % (s_, ch)
    detector(det, (dn("DET_DECL"), dn("DET_DECLR"), dn("DET_CRMS"), dn("DET_VINM")),
             (R(93), C(97), C(92), R(94), C(13), C(14)), "DET_%s" % ch)
    note(xt - 75, ty + 22, "ADL5904, RMS power detector (DC to 6 GHz, specified from 10 MHz): the channel's level monitor "
         "(rev B).  220 ohm from the line into 49.9 ohm || its input; RMS out 36.5 mV/dB, intercept -35 dBm, -30 to "
         "+15 dBm: 0.19-1.83 V into the pMCU's ADC as DET_%s.  DECL through 4.02 ohm and 100 nF (its data sheet); CRMS "
         "100 nF from DECL (a few ms of averaging: the pattern's noise-like crest is averaged).  The envelope "
         "comparator is unused: VIN- held at +3V3_RF through 10 k, RST low, Q and Q-bar open, VCAL open." % ch, cols=52, size=1.27)
    # --- the attenuator; the POST test point at its input ------------------------------------------------------------
    dsa = U.part_at_pin("PE43711", "U%d04" % h, "5", xt + 81.28, y, val_at=(xt + 81.28 + 16.51 - 11.43, y + 16.51 + 20.0))
    xt2 = xt + 15.24
    W((xt, y), (xt2, y), dsa.pin("5"))
    name(xt2 + 5.08, y, "ATTIN_%s" % ch, size=1.0)       # round seven: the post-filter test point
    monitor(xt2, y, "R%d" % (140 + (h - 2)), "J%d03" % h, "POST %s" % ch, "TP_POST_%s" % ch, "MMCX")
    for pin, net in (("17", "SPI_SCK"), ("18", "SPI_MOSI"), ("16", "ATT%s_LE" % ch)):
        px, py = dsa.pin(pin)
        W((px, py), (px - 10.16, py))
        hier(px - 10.16, py, net, "input", 180)
    U.gnd_bar([dsa.pin(p) for p in ("1", "24", "23", "22", "21", "20", "19")], side=-1, dx=2.54)
    U.decouple(*dsa.pin("2"), ["C 100nF"] + (["C 100pF"] if U.RC3 >= 2 else []), [C(15), C(17)], "+3V3_RF", side=-1)
    flag("+3V3_RF", *dsa.pin("3"))
    U.gnd_bar([dsa.pin(p) for p in ("4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "EP")], side=+1, dx=2.54)
    note(xt + 60, y + 48, "PE43711, RF digital step attenuator: 0 to 31.75 dB in 0.25 dB steps, set over SPI by the "
         "pMCU (serial mode: P/S high; the parallel pins grounded).", cols=44, size=1.27)
    # --- the optional amplifier (Jason's "possibly amplification", for far-field flights): a 0 ohm on the line, the
    # amplifier's parts drawn above it, all DNP.  Its supply is +3V3_RF through the choke: the PGA-103+ is
    # characterised at VD = 3 V (15.8 dB at 1 GHz, P1dB +18.7 dBm) and at 5 V; the pod's 5 V is the SYZYGY rail's
    # +-10 %, outside the 5 V column's 4.8-5.2 V (the pin audit failed that when fitted)
    xa, ya = dsa.pin("14")
    xb2 = xa + 48.26
    a, b = series("R 0", (xa + xb2) / 2, y, ref=R(9), above=False, fsize=1.27)
    W((xa, ya), a)
    W(b, (xb2, y))
    amp = U.part_at_pin("PGA-103", "U%d05" % h, "1", xa + 11.43, y - 17.78, dnp=True,
                        ref_at=(xa + 16.51, y - 17.78 - 6.35), val_at=(xa + 16.51, y - 17.78 - 5.08))
    oa = amp.pin("3")
    # (2026-11-26, S2c's output match, sim/output_match.py: its two 1 nF DC blocks, DNP, are gone from the board: their
    # pads and arms hung 0.1-0.2 pF of open stub on the line next to the jack, and the in-band S22 needs -17 dB on the
    # worst board)
    S.nc(*amp.pin("1"))
    xo = oa[0] + 2.54
    W(oa, (xo, oa[1]))
    up("L100N", xo, oa[1], "+3V3_RF", ref=L(1), text="right", dnp=True, fsize=1.27)
    gnd(*amp.pin("2"))
    note((xa + xb2) / 2 - 10, y - 66, "PGA-103+, 16 dB amplifier (optional, DNP with its choke): the 0 ohm on the line "
         "carries the signal.  Its two 1 nF DC blocks were taken off the board (2026-11-26: their pads were stubs on the "
         "line by the jack).  To fit it: remove the 0 ohm, fit the amplifier and the choke (its supply is +3V3_RF: VD "
         "3.3 V, about 65 mA), and wire a 1 nF C0G from each 0 ohm pad to its RFIN and RFOUT.  For the high band only: "
         "the PGA-103+ is specified from 50 MHz, and its 100 nH choke and 1 nF blocks would short and block the low "
         "band; with it fitted, select the high band.", cols=48, size=1.27)
    # --- the 10 dB pad, ESD, SMA --------------------------------------------------------------------------------------
    # (2026-11-26, S2c's output match: 95.3 / 71.5 / 95.3 ohm, E96, which with the launch, the ESD and the jack's
    # 0.15 mm feed holds the in-band S22 under -17 dB on the worst board; until then 100 / 75 / 100 ohm, 0.1 %)
    xe = chain(xb2, y, [("P", "R 95.3 TF", R(10)), ("S", "R 71.5", R(11)), ("P", "R 95.3 TF", R(12)), ("W", 7.62),
                        ("P", "ESD", "D%d01" % h), ("W", 12.7)], pitch=10.16)[0]
    j = jack("SMA", "J%d01" % h, xe + 2.54, y, "OUT %s" % ch)
    W((xe, y), j.pin("1"))
    U.sig(xe - 30, y + 22, LV.txt("JACK"), cols=26)
    return ends


def monitor(x, y, r_ref, j_ref, value, tp, key):
    """An MMCX test point standing on a line at (x, y) behind its 1 k pick-off (TELEMETRY.md item 9: into a 50 ohm
    probe -26.4 dB; 0.21 dB on the line it watches): the resistor up from the line, the jack to its right."""
    t, b = vres("R 1k", r_ref, x, y - G - 3.81, pin1="bottom", text="left", fsize=1.0)
    W((x, y), b)
    J(x, y)
    yj = y - 2 * G - 7.62 - G
    W(t, (x, yj), (x + 10.16, yj))
    j = jack(key, j_ref, x + 10.16, yj, value)
    name(x + 1.0, yj, tp, size=1.0)
    return j


def det_tap(x, y, r_key, refs, n, det_ref, out, side_r49="left"):
    """A level monitor's pick-off from the node (x, y) on a vertical wire or a line's end: the tap resistor lying to
    the right, node T (49.9 ohm to ground), 10 nF, the ADL5904 with its own parts (detector()).  refs: tap R, 49.9,
    10 nF, then detector()'s six; n: the T and IN nets' names, then detector()'s four."""
    r_tap, r49, c10, rest = refs[0], refs[1], refs[2], refs[3:]
    a, b = hres(r_key, r_tap, x + 6.35, y, pin1="left")
    W((x, y), a)
    xT = b[0] + 15.24
    W(b, (xT, y))
    name(b[0] + 1.0, y, n[0], size=1.0)
    J(xT, y)
    down("R 49.9 TF", xT, y, ref=r49, text="left", fsize=1.27)
    a, b = series("C 10nF C0G", xT + 10.16, y, ref=c10, fsize=1.27)
    W((xT, y), a)
    d = U.part_at_pin("ADL5904", det_ref, "1", b[0] + 12.7, y, val_at=(b[0] + 12.7 + 17.78 + 13.97, y + 6.35 + 10.16))
    W(b, d.pin("1"))
    name(b[0] + 1.0, y, n[1], size=1.0)
    detector(d, n[2:], rest, out)
    return d


SQIN = {}                                # (RC3) where REF_SQIN starts and IN-'s node are, for pll()'s links


def sq_links(sq, sqin, inn):
    """(RC3 revision 2, item 4; DECISIONS A10: the LTC6957-1 is end-of-life) two unfitted 0 ohm links round the squarer,
    as the ECP5 has them: R143 from IN+ (REF_SQIN) to OUT1+ (SQ_P), R144 from IN- (its 100 nF; now the net REF_SQIN_N)
    to OUT1- (SQ_N).  Fitted, with U101 left off, the pad's sine reaches the PLL's OSCin directly.  pll() draws them:
    R143 by wire over the squarer to the REF SQ test point's column; R144 hangs from SQ_N and meets IN- by name (the
    OUT2 lines and the SN65LVDS2 fill the paper between them: the one net joined by name, REF_SQIN_N, for that)."""
    SQIN["p"], SQIN["n"] = sqin, inn
    x1, y1 = inn
    J(x1, y1)
    W((x1, y1), (x1 - 15.24, y1))
    name(x1 - 15.24, y1, "REF_SQIN_N", size=1.0)             # at the wire's end: it ends in the name


def ref_input(S, ys):
    """REF IN on row ys (OSCinP's row: the squarer's input and OUT1+ share it): the SMA, ESD, a 6 dB pad (so a
    +16 dBm source still meets the LTC6957's 2 Vpp), 100 nF, the LTC6957-1 (rev B: 0.15 ps/C against the -2's 1.8;
    LVPECL out).  Under the pad, the reference's level monitor (TELEMETRY.md item 4).  Returns the squarer."""
    if U.RC3 >= 6:                       # (RC3 revision 6: no squarer; the jack's statement, its silk too)
        j = jack("SMA", "J101", 35.56, ys, "10-200 MHz: square, or sine +%d to +16 dBm" % (6 if U.RC3 >= 8 else 4),
                 mirror="y", val_at=(22.86, ys - 12.7))   # (rc3_8: +6 dBm, U105's 0.1 V at its +30 % input capacitance)
    else:
        j = jack("SMA", "J101", 35.56, ys, "REF IN", mirror="y")
    xs, _ = j.pin("1")
    r150, r37 = ("R 150 0603", "R 37.4 0603") if U.RC3 >= 2 else ("R 150", "R 37.4")    # (RC3 item 14: 0.1 W parts)
    xm = chain(xs, ys, [("W", 5.08), ("P", "ESD", "D101"), ("W", 12.7), ("P", r150, "R101"), ("S", r37, "R102"),
                        ("P", r37, "R103")], pitch=10.16)[0]
    # The pad is 150 / 37.4 / 37.4 ohm for the LTC6957's high-impedance (2 k) input: 150 || 74.8 = 50 ohm in, and -6 dB.
    # Until 2026-11-24 its output arm was 150 ohm, a 50 ohm pad's: into 2 k that gave 81 ohm in and no attenuation at all
    # (docs/gnss_timing/GPSDO_LESSONS.md section 2).
    xtap = xm + 15.24
    W((xm, ys), (xtap, ys))
    name(xm + 5.08, ys, "REF_PAD", size=1.0)             # the pad's output (round seven: DET_REF's pick-off)
    J(xtap, ys)
    xe = chain(xtap, ys, [("S", "C 100nF", "C101")], pitch=10.16)[0]
    sq = U.part_at_pin("LTC6957_1", "U101", "3", xe + 15.24, ys, val_at=(xe + 15.24 + 13.97 + 2.54, ys - 8.89),
                       dnp=U.RC3 >= 6)            # (RC3 revision 6: no squarer; S6, sim/PATH_MODEL.md 11.17.9)
    W((xe, ys), sq.pin("3"))
    name(xe + 1.0, ys, "REF_SQIN", size=1.0)
    nx, ny = sq.pin("4")                 # IN-: the single-ended input's AC ground
    W((nx, ny), (nx - 5.08, ny))
    down("C 100nF", nx - 5.08, ny, ref="C102", text="left", fsize=1.27)
    if U.RC3 >= 2:
        sq_links(sq, (xe, ys), (nx - 5.08, ny))
    U.decouple(*sq.pin("2"), ["C 100nF", "C 1uF"], ["C103", "C104"], "+3V3_RF", side=-1)
    # along the bottom: SD1, SD2 and GND to ground (OUT1 on; OUT2 on since round seven: REF_MON), FILTA from the pMCU
    # with 10 k up, FILTB strapped high by its 10 k (its pin went to BAND_B_V2)
    s1, g, s2 = sq.pin("12"), sq.pin("5"), sq.pin("7")
    yb = s1[1]
    for q in (s1, g, s2):
        W(q, (q[0], yb + G))
    W((s1[0], yb + G), (g[0], yb + G), (s2[0], yb + G))
    J(g[0], yb + G)
    gnd(g[0], yb + G)
    fa, fb = sq.pin("1"), sq.pin("6")
    ytee = fa[1] + 10.16
    yl, xlab = ytee + 7.62, fa[0] - 15.24
    W(fa, (fa[0], yl), (xlab, yl))
    hier(xlab, yl, "REF_FILTA", "input", 180)
    J(fa[0], ytee)
    a, b = hres("R 10k", "R104", fa[0] - 8.89, ytee, pin1="left", above=True)
    W(b, (fa[0], ytee))
    W(a, (a[0] - 5.08, ytee))
    flag("+3V3_RF", a[0] - 5.08, ytee)
    W(fb, (fb[0], ytee))
    a, b = hres("R 10k", "R105", fb[0] + 8.89, ytee, pin1="left", above=False)
    W((fb[0], ytee), a)
    flag("+3V3_RF", *b)
    # the reference's level monitor: 330 ohm down from the pad's output (before the DC block: on REF_SQIN it made
    # the squarer's input a branch) into 49.9 ohm: about -14 dB at the pad's output, -24 to -4 dBm for -4 to +16 dBm in
    yT = ys + 71.12
    _, rb = down("R 330", xtap, ys, net=None, ref="R128", text="left", fsize=1.27)
    xT = xtap - 15.24
    W(rb, (xtap, yT - 10.16), (xT, yT - 10.16), (xT, yT))
    name(xT + 2.0, yT - 10.16, "DET_REF_T", size=1.0)
    J(xT, yT)
    down("R 49.9 TF", xT, yT, ref="R129", text="left", fsize=1.27)
    a, b = series("C 10nF C0G", xT + 10.16, yT, ref="C141", fsize=1.27)
    W((xT, yT), a)
    d = U.part_at_pin("ADL5904", "U106", "1", b[0] + 12.7, yT, val_at=(b[0] + 12.7 + 17.78 + 13.97, yT + 6.35 + 10.16))
    W(b, d.pin("1"))
    name(b[0] + 1.0, yT, "DET_REF_IN", size=1.0)
    detector(d, ("DET_REF_DECL", "DET_REF_DECLR", "DET_REF_CRMS", "DET_REF_VINM"),
             ("R130", "C142", "C143", "R131", "C144", "C145"), "DET_REF")
    if U.RC3 >= 6:           # (the consistency audit, 2026-12-09, text only: no squarer from RC3 revision 6)
        note(xs, ys - 62, "REF IN takes the GPSDO's reference: 125 MHz in flight from the LBE-1421, 10 MHz or anything else "
             "from 10 to 200 MHz in the lab, a square, or a sine of +6 to +16 dBm, into 50 ohm.  No squarer "
             "(docs/review/DECISIONS.md, Prompt 62): the LTC6957-1 (U101) stays on the board unfitted, with its FILTA / "
             "FILTB pulls, and the 0 ohm links R143 and R144 take the 6 dB pad's output straight to the PLL's OSCin.  "
             "REF_MON takes the same node through C153 and R149.", cols=56, size=1.27)
    else:
        note(xs, ys - 62, "REF IN takes the GPSDO's reference (10 MHz design case; 10-200 MHz, sine or square), -4 to +16 dBm "
             "into 50 ohm: the 6 dB pad keeps the LTC6957's input within 0.2-2 Vpp.  LTC6957-1, low-phase-noise squarer "
             "(sine in, two LVPECL outputs).  FILTA / FILTB set its input bandwidth (both high, the default through 10 k: "
             "50 MHz, the lowest noise for a 10 MHz sine; FILTA low, from the pMCU, for 100 MHz and up; FILTB stays high).  "
             "OUT1 drives the PLL; OUT2 (round seven, SD2 low) feeds REF_MON.", cols=56, size=1.27)
    note(xs, yT + 16, "Level monitors (TELEMETRY.md item 4): ADL5904 RMS detectors as on the output channels, to the "
         "slow ADC.  DET_REF: the reference at the pad's output through 330 ohm into 49.9 ohm.  DET_CLK (at the "
         "fanout): the bit clock at Q2+ through 470 ohm, about -18 dBm from LVPECL's 0.8 Vpp.", cols=40, size=1.27)
    return sq


def pll(S, sq, y):
    """The LMX2572: OSCin from the squarer, RFoutA (3.75 GHz) to the fanout, RFoutB (117.1875 MHz SYSREF) to the
    LVDS buffer, the loop filter of sim/pll_loop.py, the decoupling its data sheet asks for at each pin; the
    squarer's two output pairs with their pull-downs, the REF SQ test point and REF_MON's receiver; the Vtune
    follower under the loop filter.  Returns the PLL."""
    p = part("LMX2572", "U102", X_P, y, ref_at=(X_P - 45.72, y - 27.94), val_at=(X_P + 40.64, y + 26.67))
    (o1x, o1y), (o2x, o2y) = sq.pin("11"), sq.pin("10")
    (ipx, ipy), (inx, iny) = p.pin("8"), p.pin("9")
    assert abs(o1y - ipy) < 0.01 and abs(o2y - iny) < 0.01, "squarer and PLL out of line"
    xo = o1x
    # --- OUT1 to OSCin.  The LTC6957-1's LVPECL outputs need their DC path: 150 ohm to ground on each leg, at the pins
    # (its data sheet's AC-coupled termination; docs/research/REVB_PARTS.md).  The REF SQ test point (item 9) stands on
    # the + leg behind 1 k.  100 nF on each leg; the P leg climbs, so the 100 ohm termination stands between the legs.
    name(xo + 1.27, o1y, "SQ_P", size=1.0)
    name(xo + 1.27, o2y, "SQ_N", size=1.0)
    xn_, xp_ = xo + 30.48, xo + 38.1
    a1, b1 = series("C 100nF", xo + 55.88, o1y, ref="C105", above=True, fsize=1.27)
    a2, b2 = series("C 100nF", xo + 68.58, o2y, ref="C106", above=False, fsize=1.27)
    W((o1x, o1y), (xp_, o1y), a1)
    W((o2x, o2y), (xn_, o2y), a2)
    J(xn_, o2y)
    down("R 150", xn_, o2y, ref="R107", text="left", fsize=1.27)
    J(xp_, o1y)
    yr6, ytp = o1y - 7.62, o1y - 20.32
    W((xp_, o1y), (xp_, yr6), (xp_, ytp))
    a, b = hres("R 150", "R106", xp_ + 6.35, yr6, pin1="left", above=True, fsize=1.0)
    W((xp_, yr6), a)
    J(xp_, yr6)
    gnd(*b)
    a, b = hres("R 1k", "R136", xp_ - 7.62, ytp, pin1="right", above=True)
    W(b, (xp_, ytp))
    jq = jack("MMCXS", "J102", xo + 10.16, ytp, "REF SQ", mirror="y")    # SMT MMCX: a through-hole one displaced the
    W(a, jq.pin("1"))                                                    # input network
    name(xo + 11.43, ytp, "TP_REF_SQ", size=1.0)
    if U.RC3 >= 2:
        # R143 (DNP): from REF_SQIN's start, up past the squarer's supply and the test point, across, and down onto the
        # REF SQ pick-off's column, which is OUT1+ (SQ_P)
        xe0, ys0 = SQIN["p"]
        ytop = ytp - 12.7
        J(xe0, ys0)
        a3, b3 = series("R 0", (xe0 + xp_) / 2, ytop, ref="R143", above=True, fsize=1.0, dnp=U.RC3 < 6)
        W((xe0, ys0), (xe0, ytop), a3)
        W(b3, (xp_, ytop), (xp_, ytp))
        J(xp_, ytp)
        U.S.text((xe0 + xp_) / 2 + 6.0, ytop - 1.0, "R143, R144: links round U101 (fitted from rc3_6, U101 unfitted)"
                 if U.RC3 >= 6 else "R143, R144: unfitted links round U101 (its bypass)", size=1.0)
    xu, yu = b1[0] + G, o1y - 5.08
    xr, xd = b2[0] + 5.08, ipx - 5.08
    W(b1, (xu, o1y), (xu, yu), (xd, yu), (xd, ipy), (ipx, ipy))
    W(b2, (inx, iny))
    vpart("R 100", "R108", xr, (yu + iny) / 2, text="right", fsize=1.27)
    J(xr, yu)
    J(xr, iny)
    # --- OUT2 to REF_MON (TELEMETRY.md item 1): its legs pulled down at the squarer (150 ohm, as OUT1's), 100 ohm
    # across at the receiver, an SN65LVDS2 at VIO, LVCMOS out to SYZYGY S4 (RC3 revision 9: S8)
    (p2x, p2y), (n2x, n2y) = sq.pin("8"), sq.pin("9")
    xcn, xcp = xo + 5.08, xo + 22.86
    rx = part("SN65LVDS2", "U105", xo + 45.72, o1y + 35.56, val_at=(xo + 45.72 + 2.54, o1y + 35.56 + 8.89))
    (ax, ay), (bx, by) = rx.pin("3"), rx.pin("4")
    W((p2x, p2y), (xcp, p2y), (xcp, ay), (ax, ay))
    W((n2x, n2y), (xcn, n2y), (xcn, by), (xo + 12.7, by), (bx, by))
    name(xo + 6.35, p2y, "REF_OUT2P", size=1.0)
    name(xo + 1.27, n2y, "REF_OUT2N", size=1.0)
    if U.RC3 >= 2:
        # R144 (DNP): hangs from OUT1- (SQ_N) and meets IN- (REF_SQIN_N, C102's node) by name
        xl4 = xo + 58.42
        J(xl4, o2y)
        r4, rb4 = down("R 0", xl4, o2y, net=None, ref="R144", text="left", fsize=1.0, dnp=U.RC3 < 6)
        W(rb4, (rb4[0], rb4[1] + G), (rb4[0] + 5.08, rb4[1] + G))
        S.label(rb4[0] + 5.08, rb4[1] + G, "REF_SQIN_N", justify="left bottom", size=1.0)
    yq = o1y + 25.4
    pull_h("R 150", "R125", xcn, yq, +1, dnp=U.RC3 >= 6)        # (RC3 revision 6: OUT2's LVPECL pull-downs and
    pull_h("R 150", "R124", xcp, yq, +1, dnp=U.RC3 >= 6)        # termination go with U101; refmon_feed() biases U105)
    t, b = vpart("R 100", "R126", xo + 12.7, by - 3.81, text="right", fsize=1.0, dnp=U.RC3 >= 6)
    W(t, (xcp, t[1]))
    J(xcp, t[1])
    J(xo + 12.7, by)
    U.decouple(*rx.pin("1"), ["C 100nF"], ["C139"], "VIO", pitch=7.62)
    gnd(*rx.pin("2"))
    ox_, oy_ = rx.pin("5")
    if U.RC3 >= 11:          # (rc3_11, pod agent 24 2026-12-16, the coordinator's ruling) S_REF_MON rang far past the
        # FPGA's absolute maximum with no series resistor (build/rc3/a24s/si/srefmon_si.py): R154 at U105.5, its
        # U105 side named REF_MON_SRC; S_REF_MON keeps its name on J1's side
        xr5 = ox_ + 13.97                # (a ground symbol stands 33 mm east: R154 stands, pin 1 on REF_MON_SRC)
        W((ox_, oy_), (xr5, oy_))
        name(ox_ + 1.27, oy_, "REF_MON_SRC", size=1.0)
        t5, b5 = vpart("R 47.5", "R154", xr5, oy_ + 3.81, text="left", fsize=1.0)
        W(b5, (xr5 + 5.08, b5[1]))
        hier(xr5 + 5.08, b5[1], "S_REF_MON", "output", 0)
    else:
        W((ox_, oy_), (ox_ + 10.16, oy_))
        hier(ox_ + 10.16, oy_, "S_REF_MON", "output", 0)
    if U.RC3 >= 6:           # (the consistency audit, 2026-12-09, text only)
        note(xo + 30, o1y + 52, "SN65LVDS2, LVDS line receiver (input 0.05-2.35 V, 100 mV threshold) at VIO: REF_MON "
             "(TELEMETRY.md item 1).  With U101 unfitted (RC3 revision 6) it takes the reference from the links' node, "
             "AC-coupled and biased by R149-R153, to SYZYGY %s.  The Brain-1 counts it against its oscillator and each "
             "PPS." % __import__("sch_control").sname("S_REF_MON"), cols=44, size=1.27)
    else:
        note(xo + 30, o1y + 52, "SN65LVDS2, LVDS line receiver (input 0.05-2.35 V, 100 mV threshold) at VIO: REF_MON "
             "(TELEMETRY.md item 1).  The LTC6957-1's OUT2, on since round seven (SD2 low), LVPECL with its 150 ohm "
             "pull-downs: the reference, squared, to SYZYGY %s.  The Brain-1 counts it against its oscillator and each "
             "PPS." % __import__("sch_control").sname("S_REF_MON"), cols=44, size=1.27)
    # --- control (CE's pull-down and CSB's pull-up are drawn at the pMCU)
    for pin, net, shape in (("1", "PLL_CE", "input"), ("24", "PLL_CSB", "input"), ("16", "SPI_SCK", "input"), ("17", "SPI_MOSI", "input"),
                            ("20", "PLL_MUXOUT", "output"), ("5", "PLL_SYNC", "input"), ("28", "PLL_SYSREFREQ", "input")):
        px, py = p.pin(pin)
        W((px, py), (px - 12.7, py))
        S.hlabel(px - 12.7, py, net, shape=shape, rot=180)
    U.gnd_bar([p.pin("30"), p.pin("32")], side=-1, dx=G)          # RampClk, RampDir unused: ground
    # --- supplies along the top.  The pins stand 12.7 mm apart; each is led out to its own column so that its
    # capacitors hang beside it: the data sheet's (100 nF or 1 uF), and (2026-11-26, S3's PDN rule, SIMULATION_PLAN.md
    # section 5) a 100 pF, and a 100 nF where the data sheet's is 1 uF, on the bottom under the pin (gen/decap_plan.py)
    ytop = p.pin("7")[1]
    plan = (("7", -71.12, 1, ("C 100nF", "C107"), ("C 100pF", "C160")),
            ("11", -43.18, 2, ("C 100nF", "C108"), ("C 100pF", "C161")),
            ("15", -12.7, 0, ("C 1uF", "C109"), ("C 100pF", "C162"), ("C 100nF", "C166")),
            ("21", 15.24, 4, ("C 100nF", "C110"), ("C 100pF", "C163")),
            ("26", 43.18, 3, ("C 1uF", "C111"), ("C 100pF", "C164"), ("C 100nF", "C167")),
            ("37", 71.12, 2, ("C 1uF", "C112"), ("C 100pF", "C165"), ("C 100nF", "C168")))
    ybase = ytop - 12.7
    for row in plan:
        pin, dx, lev, caps = row[0], row[1], row[2], row[3:]
        px, py = p.pin(pin)
        xc = X_P + dx
        if lev:
            W((px, py), (px, ytop - G * lev), (xc, ytop - G * lev), (xc, ybase))
        else:
            W((px, py), (xc, ybase))
        decap_row(xc, ybase, caps, "+3V3_PLL")
    vx, vy = p.pin("10")                  # VregIN: 1 uF to ground (not a supply: no rail flag)
    xv_ = X_P + 99.06
    W((vx, vy), (vx, ytop - G), (xv_, ytop - G), (xv_, ybase), (xv_ + 6.35, ybase))
    down("C 1uF", xv_ + 6.35, ybase, ref="C113", text="right", drop=0, fsize=1.27)
    # VCO bias and regulator pins along the bottom
    for pin, cap, ref in (("3", "C 470nF", "C114"), ("27", "C 100nF", "C115"), ("29", "C 10uF", "C116"), ("33", "C 10uF", "C117"),
                          ("36", "C 10uF", "C118"), ("38", "C 10nF", "C119")):
        bx_, by_ = p.pin(pin)
        down(cap, bx_, by_, ref=ref, text="right", drop=G, fsize=1.27)
    gnd(*p.pin("EP"))
    U.gnd_bar([p.pin(n_) for n_ in ("2", "4", "6", "13", "14", "25", "31", "34", "39", "40")], side=+1, dx=G)
    # --- the loop filter (sim/pll_loop.py): C3 at Vtune, R3 from Vtune up to CPout's row, C1 and R2 + C2 hanging
    # from it.  Vtune's row drops clear of CPout's first; the follower's pick-off goes on down from the corner.
    ox = p.pin("12")[0]
    cpy, vty = p.pin("12")[1], p.pin("35")[1]
    xtv, vty2 = ox + 7.62, vty + 7.62
    xv = ox + 17.78
    W((ox, vty), (xtv, vty), (xtv, vty2), (xv, vty2))
    name(ox + 1.27, vty, "VTUNE", size=1.0)
    J(xtv, vty2)
    J(xv, vty2)
    down(LV.loop_key("C3"), xv, vty2, ref="C120", text="right", fsize=1.27)
    a, b = series(LV.loop_key("R3"), xv + 15.24, vty2, ref="R109", above=True, fsize=1.27)
    W((xv, vty2), a)
    xrz = b[0] + G
    W(b, (xrz, vty2), (xrz, cpy))
    xc1, xr2 = ox + 48.26, ox + 60.96
    W((ox, cpy), (xrz, cpy), (xc1, cpy), (xr2, cpy))
    J(xrz, cpy)
    J(xc1, cpy)
    down(LV.loop_key("C1"), xc1, cpy, ref="C121", text="right", fsize=1.27)
    _, r2b = down(LV.loop_key("R2"), xr2, cpy, net=None, ref="R110", text="right", fsize=1.27)
    down(LV.loop_key("C2"), r2b[0], r2b[1], ref="C122", text="right", drop=G, fsize=1.27)
    note(X_P - 45.72, y + 55, LV.LOOP_NOTE, cols=44, size=1.27)
    # --- Vtune's follower (TELEMETRY.md item 2): 100 k into a TLV9061 (0.5 pA bias: 50 nV across the 100 k), to the
    # slow ADC as VTUNE_MON.  The 100 k keeps the buffer's input capacitance off the loop filter's 2.2 nF.
    t, b = vpart("R 100k", "R127", xtv, vty2 + 17.78, text="right", fsize=1.27)
    W((xtv, vty2), t)
    op = part("TLV9061", "U108", xtv + 22.86, y + 45.72, ref_at=(xtv + 22.86 + 1.27, y + 45.72 + 7.62), val_at=(xtv + 22.86 + 1.27, y + 45.72 + 8.89))
    (px, py), (mx, my), (qx, qy) = op.pin("3"), op.pin("4"), op.pin("1")
    W(b, (xtv, py), (px, py))
    name(xtv + 1.0, py, "VTUNE_BUF_IN", size=1.0)
    xfb, yfb = qx + 5.08, qy + 15.24
    W((qx, qy), (xfb, qy), (xfb, yfb), (mx - 5.08, yfb), (mx - 5.08, my), (mx, my))
    J(xfb, qy)
    W((xfb, qy), (xfb + 15.24, qy))
    name(xfb + 1.0, qy, "VTUNE_MON", size=1.0)
    hier(xfb + 15.24, qy, "VTUNE_MON", "output", 0)
    U.decouple(*op.pin("5"), ["C 100nF"], ["C140"], "+3V3", pitch=7.62)
    gnd(*op.pin("2"))
    S.text(xtv + 12.0, y + 45.72 + 19.0, "TLV9061 follower: Vtune to the slow ADC", size=1.27)
    return p


def fanout(S, p, ends_a, ends_b):
    """The ADCLK944: RFoutA (3.75 GHz) in through 100 pF, AC-coupled with VT tied to VREF (its data sheet,
    figure 20).  Q0 clocks flip-flop A (up), Q2 flip-flop B (down); Q1 and Q3 clock the GNSS samplers (rev B: sampler
    0 beside flip-flop A, sampler 1 beside flip-flop B; their 100 pF blocks are at the samplers, on the GNSS sheet).
    Each output's DC path is a 100 ohm pull-down at the driver (its figure 16, scaled to 2.5 V), drawn lying off the
    leg.  The four pairs leave on four pairs of columns: the upper two pairs turn up, the lower two down, the row
    nearest the middle on the outermost column, so no leg crosses another."""
    ox, ay = p.pin("23")
    fo = U.part_at_pin("ADCLK944", "U103", "1", ox + 114.3, ay, val_at=(ox + 114.3 + 17.78 + 13.97, ay + 8.89 + 12.7))
    fy = fo.at[1]
    for opin, ipin, above, ref in (("23", "1", True, "C123"), ("22", "4", False, "C124")):
        (px, py), (ix, iy) = p.pin(opin), fo.pin(ipin)
        assert abs(py - iy) < 0.01
        a, b = series("C 100pF", ox + 93.98, py, ref=ref, above=above, fsize=1.27)
        W((px, py), a)
        W(b, (ix, iy))
    (vtx, vty), (vrx, vry) = fo.pin("2"), fo.pin("3")
    W((vtx, vty), (vtx - G, vty), (vrx - G, vry), (vrx, vry))
    J(vrx - G, vry)
    down("C 100nF", vrx - G, vry, ref="C125", text="left", fsize=1.27)
    U.decouple(*fo.pin("8"), ["C 100pF", "C 100nF"], ["C126", "C127"], "+2V5_CML", side=-1)
    U.decouple(*fo.pin("13"), ["C 100pF", "C 100nF"], ["C128", "C129"], "+2V5_CML", side=+1, pitch=8.89)
    for n_ in ("5", "16", "EP"):
        gnd(*fo.pin(n_))
    q0p, q0n, q1p, q1n, q2p, q2n, q3p, q3n = (fo.pin(n_) for n_ in ("15", "14", "12", "11", "10", "9", "7", "6"))
    # Q0 up to flip-flop A; the bit clock's MMCX (TELEMETRY.md item 9) behind 1 k on its + leg
    (xPa, yPa), (xNa, yNa) = ends_a["P"], ends_a["N"]
    W(q0p, (XI1, q0p[1]), (XI1, yPa), (xPa, yPa))
    W(q0n, (XI2, q0n[1]), (XI2, yNa), (xNa, yNa))
    name(q0p[0] + 1.27, q0p[1], "CLK_Q0P", size=1.0)
    pull_h("R 100", "R111", XI1, fy - 40.64, -1, pin1_near=False)
    pull_h("R 100", "R112", XI2, fy - 40.64, +1)
    ytp = fy - 55.88
    J(XI1, ytp)
    a, b = hres("R 1k", "R137", XI1 - 6.35, ytp, pin1="right", above=True)
    W(b, (XI1, ytp))
    jq = jack("MMCXS", "J103", XI1 - 25.4, ytp, "CLK 3G75", mirror="y")   # SMT MMCX: no room for a through-hole one
    W(a, jq.pin("1"))
    name(XI1 - 24.4, ytp, "TP_CLK_3G75", size=1.0)
    # Q1 up and out to the GNSS sheet
    yS0n, yS0p, xl0 = fy - 27.94, fy - 30.48, XO2 + 10.16
    W(q1p, (XO1, q1p[1]), (XO1, yS0p), (xl0, yS0p))
    W(q1n, (XO2, q1n[1]), (XO2, yS0n), (xl0, yS0n))
    hier(xl0, yS0p, "CLK_S0_P", "output", 0)
    hier(xl0, yS0n, "CLK_S0_N", "output", 0)
    pull_h("R 100", "R115", XO1, fy - 15.24, -1)
    pull_h("R 100", "R116", XO2, fy - 15.24, +1)
    # Q3 down and out to the GNSS sheet, in the pocket between the two pairs of columns
    yS1p, yS1n, xl1 = fy + 27.94, fy + 30.48, XI2 + 5.08
    W(q3p, (XI2, q3p[1]), (XI2, yS1p), (xl1, yS1p))
    W(q3n, (XI1, q3n[1]), (XI1, yS1n), (xl1, yS1n))
    hier(xl1, yS1p, "CLK_S1_P", "output", 0)
    hier(xl1, yS1n, "CLK_S1_N", "output", 0)
    pull_h("R 100", "R117", XI2, fy + 20.32, +1)
    pull_h("R 100", "R118", XI1, fy + 20.32, -1)
    # Q2 down to flip-flop B; the bit clock's level monitor (item 4) from its + leg
    (xPb, yPb), (xNb, yNb) = ends_b["P"], ends_b["N"]
    W(q2p, (XO2, q2p[1]), (XO2, yPb), (xPb, yPb))
    W(q2n, (XO1, q2n[1]), (XO1, yNb), (xNb, yNb))
    name(q2p[0] + 1.27, q2p[1], "CLK_Q2P", size=1.0)
    pull_h("R 100", "R113", XO1, fy + 43.18, -1, pin1_near=False)
    pull_h("R 100", "R114", XO2, fy + 43.18, +1)
    ydt = fy + 66.04
    J(XO2, ydt)
    det_tap(XO2, ydt, "R 470", ("R132", "R133", "C146", "R134", "C147", "C148", "R135", "C149", "C150"),
            ("DET_CLK_T", "DET_CLK_IN", "DET_CLK_DECL", "DET_CLK_DECLR", "DET_CLK_CRMS", "DET_CLK_VINM"), "U107", "DET_CLK")
    note(XO2 + 20, fy - 62, "ADCLK944, 1:4 LVPECL clock fanout (2.5 V): the 3.75 GHz bit clock to the two flip-flops (Q0 "
         "up to A, Q2 down to B) and to the two GNSS samplers (Q1, Q3: the GNSS sheet).  100 ohm to ground on every "
         "leg at the driver.  CLK 3G75: an MMCX behind 1 k on Q0+ (Samtec's SMT MMCX: no room for a through-hole "
         "one in the clock section).", cols=48, size=1.27)
    return fo


def refbuf(S, p):
    """The LMK1D1204: RFoutB (117.1875 MHz, SYSREF mode) AC-coupled into IN0, terminated 2 x 49.9 ohm to VAC_REF0;
    OUT0 to the GTP's REFCLK and OUT1 to the fabric's P2C_CLK (both AC-coupled; P2C_CLK's bias is at the
    connector), OUT2 AC-coupled to the REFCLK test jack (round seven; its - leg into 49.9 ohm), OUT3 terminated
    100 ohm (its data sheet).  IN_SEL from the pMCU: left open the outputs are static (the SYZYGY rule: nothing out
    before VIO is good); driven low it selects IN0.  IN1 unused: 1 k to ground on each leg (its data sheet)."""
    (bpx, bpy), (bnx, bny) = p.pin("19"), p.pin("18")
    ox = bpx
    xN, xP = ox + 71.12, ox + 73.66
    buf = U.part_at_pin("LMK1D1204", "U104", "6", ox + 106.68, p.at[1] + 35.56, val_at=(ox + 106.68 + 13.97 + 6.35, p.at[1] + 35.56 + 16.51 + 20.32))
    (ipx, ipy), (inx, iny), (vx, vy) = buf.pin("6"), buf.pin("7"), buf.pin("8")
    xt = ipx - 10.16
    W((bpx, bpy), (xP, bpy), (xP, ipy))
    W((bnx, bny), (xN, bny), (xN, iny))
    for (x0, yy), ref in (((xP, ipy), "C130"), ((xN, iny), "C131")):
        a, b = series("C 100nF", xt - 15.24, yy, ref=ref, above=True, fsize=1.27)
        W((x0, yy), a)
        W(b, (ipx if yy == ipy else inx, yy))
        J(xt, yy)
    t1, b1 = vpart("R 49.9", "R119", xt, vy - 3.81, text="right", fsize=1.27)
    W((xt, ipy), t1)
    t2, b2 = vpart("R 49.9", "R120", xt, iny - 3.81, text="right", fsize=1.27)
    W((xt, vy), t2)
    J(xt, vy)
    W((xt, vy), (vx, vy))
    a, b = series("C 100nF", xt - 7.62, vy, ref="C132", above=True, fsize=1.27)
    W(b, (xt, vy))
    gnd(*a)
    sx, sy = buf.pin("2")
    W((sx, sy), (sx - 17.78, sy))
    hier(sx - 17.78, sy, "REFBUF_SEL", "input", 180)
    for pin, dx, ref in (("3", 12.7, "R121"), ("4", G, "R122")):
        px, py = buf.pin(pin)
        W((px, py), (px - dx, py))
        down("R 1k", px - dx, py, ref=ref, text="left", drop=0 if pin == "3" else G, fsize=1.27)
    U.decouple(*buf.pin("5"), ["C 100nF", "C 1uF"], ["C133", "C134"], "+3V3_RF", side=-1)
    gnd(*buf.pin("1"))
    gnd(*buf.pin("EP"))
    refs = {"9": "C135", "10": "C136", "11": "C137", "12": "C138"}
    for k, (pp, pn), dx in (("REFCLK", ("9", "10"), 7.62), ("P2C_CLK", ("11", "12"), 22.86)):
        for pin, pol in ((pp, "P"), (pn, "N")):                  # the - leg's capacitor a step to the right of the + leg's
            qx, qy = buf.pin(pin)
            a, b = series("C 100nF", qx + dx + (7.62 if pol == "N" else 0), qy, ref=refs[pin], above=(pol == "P"), fsize=1.0)
            W((qx, qy), a)
            W(b, (qx + 38.1, qy))
            hier(qx + 38.1, qy, "%s_%s" % (k, pol), "output", 0)
    # OUT2 to the REFCLK test point (TELEMETRY.md item 9): the GTP reference's twin, + to the jack, - into 49.9 ohm
    (q2x, q2y), (n2x, n2y) = buf.pin("13"), buf.pin("14")
    a, b = series("C 100nF", q2x + 15.24, q2y, ref="C151", above=True, fsize=1.0)
    W((q2x, q2y), a)
    name(q2x + 1.27, q2y, "REFCLK2_P", size=1.0)
    j = jack("MMCXS", "J104", q2x + 38.1, q2y, "REFCLK", ref_below=True)   # SMT MMCX: no room for a through-hole one
    W(b, j.pin("1"))
    name(b[0] + 1.0, q2y, "TP_REFCLK", size=1.0)
    a, b = series("C 100nF", n2x + 22.86, n2y, ref="C152", above=False, fsize=1.0)
    W((n2x, n2y), a)
    name(n2x + 1.27, n2y, "REFCLK2_N", size=1.0)
    xnt = n2x + 38.1
    W(b, (xnt, n2y))
    name(b[0] + 1.0, n2y, "REFCLK2_NT", size=1.0)
    down("R 49.9", xnt, n2y, ref="R142", text="left", drop=7.62, fsize=1.0)
    U.across(buf.pin("15"), buf.pin("16"), buf.pin("15")[0] + 7.62, "R 100", ref="R123")
    note(ox + 80, p.at[1] + 100, "LMK1D1204, 1:4 LVDS clock buffer: the PLL's RFoutB (117.1875 MHz) to the GTP's REFCLK "
         "and the fabric's P2C_CLK, AC-coupled.  OUT2 is the REFCLK test point: an MMCX, AC-coupled, its - leg into "
         "49.9 ohm.  IN_SEL low (the pMCU) selects IN0; open, the outputs are static.", cols=48, size=1.27)
    return buf


def refmon_feed(x0, y0):
    """(RC3 revision 6: no squarer, U101 unfitted) REF_MON's receiver U105 took U101's OUT2.  Now it takes the bypassed
    reference from SQ_P (OSCinP's side of R143): AC-coupled by C153, 4.7 k (R149) into REF_OUT2P over 10 k (R150) to
    REF_MON_BIAS, VIO / 3 (R151 20 k, R152 10 k, C154), which holds REF_OUT2N through 1 k (R153; the pair walk then
    meets the bias, a rail, not the other leg): 1.1 V +- 0.15 to 0.58 V at the receiver (its inputs
    0 to VCC - 0.8 V, |VID| 0.1-0.6 V; 0.21-0.85 V peak at SQ_P for a square or a +4 to +16 dBm sine, S6's 11.17.9),
    and about 15 k on OSCin's node.  Drawn in clear paper with names: U105's inputs sit between the squarer's OUT2
    lines (nets joined by name SQ_P, REF_OUT2P, REF_OUT2N, REF_MON_AC, for that)."""
    title(x0 - 12.7, y0 - 15.24, "REF_MON without the squarer (RC3): the reference, biased for U105", size=1.6)
    U.series_net("C 100nF", "C153", x0, y0, "SQ_P", "REF_MON_AC")
    U.series_net("R 4.7k", "R149", x0 + 38.1, y0, "REF_MON_AC", "REF_OUT2P")
    if U.RC3 >= 8:                       # (rc3_8) the speed-up: 3.2 k into U105's 5.8 pF was a pole near 8 MHz (FG2)
        U.series_net("C 12pF", "C155", x0 + 38.1, y0 + 15.24, "REF_MON_AC", "REF_OUT2P")
    U.series_net("R 10k", "R150", x0 + 76.2, y0, "REF_OUT2P", "REF_MON_BIAS")
    U.series_net("R 1k", "R153", x0 + 76.2, y0 + 15.24, "REF_OUT2N", "REF_MON_BIAS")
    U.series_net("R 20k", "R151", x0 + 114.3, y0 + 2.54, "VIO", "REF_MON_BIAS")
    U.series_net("R 10k", "R152", x0 + 134.62, y0 + 2.54, "REF_MON_BIAS", "GND")
    U.series_net("C 100nF", "C154", x0 + 154.94, y0 + 2.54, "REF_MON_BIAS", "GND")


def pulls(x0, y0):
    """(RC3 revision 2, the rules audit's item 1, adopted by the coordinator) 100 k to ground on four lines from the pMCU
    that had no defined state with the pMCU blank, in reset or absent: SPI_SCK and SPI_MOSI (the PLL and both
    attenuators), PLL_SYNC and PLL_SYSREFREQ (the PLL).  PLL_CE already has R419 at the pMCU.  On the board they sit
    at the LMX2572's pins.  Drawn as a bank in clear paper: the PLL's control pins stand 2.54 mm apart, so a pull hung
    from one would cross the next (nets joined by name: PLL_SYNC and PLL_SYSREFREQ; SPI_SCK and SPI_MOSI were already
    named here, at the PLL and the two attenuators).  REFBUF_SEL has no resistor: the LMK1D1204 holds IN_SEL with its
    own pulls, and left open its outputs are static (the refbuf block's note): the SYZYGY rule, nothing out."""
    title(x0 - 12.7, y0 - 15.24, "Pulls: the pMCU's PLL and SPI lines held low before it runs (RC3)", size=1.6)
    for k, (net, ref) in enumerate((("SPI_SCK", "R145"), ("SPI_MOSI", "R146"), ("PLL_SYNC", "R147"),
                                     ("PLL_SYSREFREQ", "R148"))):
        x = x0 + 35.56 * k
        W((x, y0), (x + 5.08, y0))
        hier(x, y0, net, "input", 180)
        down("R 100k", x + 5.08, y0, ref=ref, text="right", fsize=1.27)


def build(S):
    U.begin(S, ref_base=100)
    title(20, 18, "Signal: the GPSDO-locked clock, the retiming flip-flops and the two output chains", size=3.0)
    S.text(20, 26, "Clock chain across the middle, left to right; channel A above it and channel B below, each left to right "
           "from its transceiver lane to its SMA.  Telemetry and test points (docs/TELEMETRY.md) are drawn where they tap.", size=1.6)
    ends_a = channel(S, "A", Y_A, 200)
    ends_b = channel(S, "B", Y_B, 300)
    U.block(100)
    title(20, Y_P - 96.52, ("Clock: REF IN, PLL (3.75 GHz bit clock, 117.1875 MHz reference), fanout, LVDS buffer" if U.RC3 >= 6
                            else "Clock: REF IN, squarer, PLL (3.75 GHz bit clock, 117.1875 MHz reference), fanout, LVDS buffer"),
          size=2.5)
    sq = ref_input(S, Y_P - 22.86)
    p = pll(S, sq, Y_P)
    fanout(S, p, ends_a, ends_b)
    refbuf(S, p)
    if U.RC3 >= 2:
        pulls(X_P - 120.0, Y_P + 86.36)
    if U.RC3 >= 6:
        refmon_feed(X_P - 120.0, Y_P + 121.92)
    note(X_FF + 230, Y_P - 40, "Test points (TELEMETRY.md item 9): MMCX jacks, each behind 1 k (into a 50 ohm probe: "
         "-26.4 dB; 0.21 dB on the line it watches).  REF SQ: %s  CLK 3G75: the fanout's Q0+.  FF A, "
         "FF B: each balun's output, before the filter bank.  POST A, POST B: after the bank and the stubs, at the "
         "attenuator's input.  REFCLK: the LMK1D1204's OUT2.  Samtec's SMT MMCX in the clock section, where a "
         "through-hole one has no room." % ("the OSCin reference." if U.RC3 >= 6 else "the squarer's OUT1+."), cols=60, size=1.27)
