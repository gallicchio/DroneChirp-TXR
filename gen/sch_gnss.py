"""The GNSS sheet (A1): the pod's GNSS timing receiver (docs/gnss_timing/FRONTEND.md, GATEWARE.md; docs/EXTENSIONS.md 1).

    ANT (SMA) -> ESD -> two-way splitter --> 33 pF -> ESD -> UBLOX (SMA): the drone's own ZED-F9P
                                         +-> 33 pF -> SAW0 -> LNA1 -> SAW1 -> LNA2 -> 10 dB pi-pad -> SAW2 -> LNA3 -> SAW3 -> LNA4
        -> 33 pF -> sampler D (NB7V52M on the ADCLK944's Q1 / Q3: the transmit flip-flops' own edges)
    the transmit flip-flop's Q and Q-bar -> 330 ohm (on the signal sheet) -> 1 nF -> 0.3 pF to ground -> 1.8 k
        -> the sampler's D and D-bar: the injection, about -20 dB of the GNSS noise, tau about 130 ps (FRONTEND.md 1.5)
    sampler Q, Q-bar -> 49.9 ohm pull-ups, 100 nF -> the RX mux's GNSS port; its loopback port from the 20 ohm taps;
        its common port -> RXn on the connector (the GTP's own termination biases the mux: SEL low = loopback)

Shared: the LNAs' 2.8 V (LP5907-2.8 from +3V3, through a 50 mohm shunt the INA3221 U411 reads), switched by S_GNSS_EN; and
the two ZED-F9Ps' connectors: each one's PPS in through a 74LVC1G17 at VIO, its Qwiic I2C through a TCA4307.

The drawing (docs/SCHEMATIC_STYLE.md section 5): each lane is one frame, lane() drawn twice, and beside it stands the RTK
receiver that shares its antenna, f9p(); below, each antenna's input with its splitter and its power, antenna(), and the
amplifiers' supply.  A lane and its antenna are joined by the name G<L>_SP, the splitter's output for this board.
The chips' pins are found by NAME (NAMES below; the names are the data sheets', docs/research/REVB_PARTS.md).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sch_util as U
import sch_frames as F
from sch_control import sname                  # J1's S line for a net
from sch_util import G, part, vpart, gnd, flag, W, J
from sch_frames import lie, stand, hang, pull, dec, nm, port

# The data sheets' pin names, by role (docs/research/REVB_PARTS.md).  GND names every ground pin.
NAMES = {
    "SAW": dict(key="SAFFB1G56AC0F0A", IN="IN", OUT="OUT", GND="GND"),
    "LNA": dict(key="BGA524N6", IN="AI", OUT="AO", VCC="VCC", PON="PON", GND="GND"),
    "MUX": dict(key="HD3SS3212", COM_P="A0p", COM_N="A0n", LOOP_P="B0p", LOOP_N="B0n", GNSS_P="C0p", GNSS_N="C0n",
                UNUSED=["A1p", "A1n", "B1p", "B1n", "C1p", "C1n", "RSVD1", "RSVD2"], SEL="SEL", OEN="OEn", VDD="VCC",
                GND="GND"),
    "LDO": dict(key="LP5907-2.8", VIN="IN", EN="EN", VOUT="OUT", GND="GND", NC=["NC"]),
    "JACK": dict(key="SMA", SIG="In", GND="Ext"),          # Prompt 45: a field input is an SMA, never a U.FL
    "PPSJ": dict(key="GH6Q", SIG="TIMEPULSE", GND="GND", MP="MP", V3="QWIIC_3V3", SDA="SDA", SCL="SCL"),  # round seven
    "FRAME": dict(key="SHIELD_GNSS", GND="GND"),
    "CLIP": dict(key="SHIELD_CLIP", GND="GND"),
}


def P(role, name):
    return NAMES[role][name]


def key(role):
    return NAMES[role]["key"]


def pn(role, name):
    """The pin number of a role's named pin (the first, where several pins share the name)."""
    return U.pin_named(key(role), P(role, name))


def pns(role, name):
    return U.pins_named(key(role), P(role, name))


FX, X9 = 15.24, 825.5                          # the page's usable width
TXT = 1.9                                      # the boxes' letters: an A1 page
G2 = 2.54                                      # between frames
WL, FH = 609.6, 162.56                         # a lane's frame; the RTK receiver's beside it is as tall
YL = 96.52                                     # its RF line, below its top edge


def ser(k, ref, xc, y, above=True, flip=False, fs=1.27, **kw):
    return lie(k, ref, xc, y, pin1="r" if flip else "l", above=above, fs=fs, **kw)


def stage(L, k, xin, y, in_net):
    """One front-end stage on the line y from the node (xin, y): SAW k, its matching inductor, LNA k+1 with its supply:
    +2V8_GNSS down through the ferrite to VCC, 100 nF and 10 pF at the pin, PON tied to it.  Returns the LNA's output."""
    h = 7 + L
    n = lambda s: "G%d_%s" % (L, s)
    xs, xl_, xl = xin + 20.32, xin + 44.45, xin + 71.12
    saw = part(key("SAW"), "FL%d%02d" % (h, k + 1), xs, y, ref_at=(xs - 7.62, y - 8.89), val_at=(xs - 7.62, y - 7.62))
    W((xin, y), saw.pin(pn("SAW", "IN")))
    nm(xin + 1.27, y, in_net)
    U.gnd_row([saw.pin(p) for p in pns("SAW", "GND")])
    a, b = lie("L GNSS IN", "L%d%02d" % (h, k + 1), xl_, y)
    so = saw.pin(pn("SAW", "OUT"))
    W(so, a)
    nm(so[0] + 1.27, y, n("S%d" % k))
    lna = part(key("LNA"), "U%d%02d" % (h, k + 2), xl, y, ref_at=(xl - 12.7, y - 6.35), val_at=(xl + 5.08, y + 6.35))
    ai, ao = lna.pin(pn("LNA", "IN")), lna.pin(pn("LNA", "OUT"))
    W(b, ai)
    nm(b[0] + 1.27, y, n("A%d" % k))
    U.gnd_row([lna.pin(p) for p in pns("LNA", "GND")])
    vcc = lna.pin(pn("LNA", "VCC"))
    yv, yp = y - 25.4, y - 12.7
    xv = vcc[0]
    W(vcc, (xv, yv))
    yc = yv - G - 3.81
    U.up("FB600", xv, yv, "+2V8_GNSS", ref="FB%d%02d" % (h, k + 1), ref_at=(xv - 3.81, yc - 1.27), val_at=(xv - 3.81, yc),
         justify="right", fsize=1.27)
    W((xv, yv), (xv + 11.43, yv), (xv + 24.13, yv))
    J(xv, yv)
    J(xv + 11.43, yv)
    nm(xv + 1.27, yv, n("V%d" % k))
    hang("C 100nF", "C%d%02d" % (h, 10 + 2 * k), xv + 11.43, yv)
    hang("C 10pF", "C%d%02d" % (h, 11 + 2 * k), xv + 24.13, yv)
    pon = lna.pin(pn("LNA", "PON"))                    # PON, beside VCC on the symbol's top: tied to the LNA's own supply
    W(pon, (pon[0], yp), (xv, yp))
    J(xv, yp)
    W((xv, yv), (xv - 5.08, yv))
    U.pwr_flag(xv - 5.08, yv)                          # the node is fed through a ferrite: ERC's power flag
    return ao


def shields(L, x0, y):
    """The lane's two shield cans, mechanical parts: each frame and its six clips in a row on one ground bar."""
    h = 7 + L
    F.at_node(x0 - 2.54, y - 7.62, "Shield cans, all on ground: can 1 covers FL%d01 to U%d03, can 2 the pad to U%d05.  Each clips into six "
              "clips by hand." % (h, h, h), size=1.27)
    pins = []
    x = x0
    for k in range(2):
        f = part(key("FRAME"), "SH%d%02d" % (h, k + 1), x + 3.81, y, value="GNSS %d can %s" % (L + 1, "in" if k == 0 else "out"),
                 fsize=1.0, ref_at=(x, y - 5.08), val_at=(x, y - 3.81))
        pins.append(f.pin(pn("FRAME", "GND")))
        x += 19.05
        for j in range(6):                             # (JLCPCB places the clips)
            c = part(key("CLIP"), "SH%d%d%d" % (h, k + 1, j + 1), x, y, fsize=1.0, ref_at=(x - 2.54, y - 2.54), hide_value=True)
            pins.append(c.pin(pn("CLIP", "GND")))
            x += 8.89
        x += 1.27
    U.gnd_row(pins)


def lane(L, y0):
    """Lane L (0 or 1) in the frame at y0: references h01... with h = 7 (lane 0) or 8 (lane 1); nets G<L>_... ."""
    h = 7 + L
    n = lambda s: "G%d_%s" % (L, s)
    ch = "AB"[L]
    y = y0 + YL
    F.frame(FX, y0, WL, FH, "GNSS LANE %d, beside channel %s" % (L + 1, ch),
            "splitter -> filter and amplify x 4 -> one-bit sampler on the transmit clock -> receive switch -> FPGA")
    # --- from the splitter: the DC block ------------------------------------------------------------------------------
    xj = FX + 5.08
    a, b = ser("C 33pF", "C%d01" % h, xj + 15.24, y)
    W((xj, y), a)
    nm(xj, y, n("SP"))
    # --- four stages: SAW, matching L, LNA; the 10 dB pi-pad (thin film) after the second ----------------------------
    ao = stage(L, 0, b[0], y, n("N1"))
    ao = stage(L, 1, ao[0], y, n("O0"))
    x1 = ao[0] + 10.16
    W(ao, (x1, y))
    nm(ao[0] + 1.27, y, n("O1"))
    J(x1, y)
    U.down("R 95.3 TF", x1, y, ref="R%d01" % h, fsize=1.27, text="left")
    a, b = ser("R 75 TF", "R%d02" % h, x1 + 8.89, y)
    W((x1, y), a)
    x2 = b[0] + 5.08
    W(b, (x2, y))
    J(x2, y)
    U.down("R 95.3 TF", x2, y, ref="R%d03" % h, fsize=1.27)
    F.at_node(x1 + 2.54, y + 8.89, "10 dB pad", size=1.27)
    ao = stage(L, 2, x2, y, n("P"))
    ao = stage(L, 3, ao[0], y, n("O2"))
    a, b = ser("C 33pF", "C%d02" % h, ao[0] + 12.7, y)
    W(ao, a)
    nm(ao[0] + 1.27, y, n("O3"))
    # --- the sampler (the transmit flip-flop's part and bias: sch_signal.channel), its D on the line -----------------
    X = b[0]
    xd1, xd2 = X + 10.16, X + 17.78                    # where the injection comes up, where the test tap goes up
    xff, yf = X + 55.88, y + 5.08
    ff = part("NB7V52M", "U%d10" % h, xff, yf, val_at=(xff + 2.54, yf - 12.7), ref_at=(xff - 15.24, yf - 11.43))
    d, dn, ck, ckn = ff.pin("2"), ff.pin("3"), ff.pin("6"), ff.pin("7")
    W(b, (xd1, y), (xd2, y), d)
    nm(X + 1.27, y, n("D"))
    J(xd1, y)
    J(xd2, y)
    # the test point (TELEMETRY.md item 9): D behind 1 k (0.2 dB on the line) to an SMT MMCX, above the line
    yt = y - 33.02
    W((xd2, y), (xd2, yt))
    a, b = ser("R 1k", "R%d" % (925 + L), xd2 + 8.89, yt)
    W((xd2, yt), a)
    # a capacitor after the 1 k: D rests at 1.88 V, and an instrument's 50 ohm would draw it down by about 85 mV
    nm(b[0] + 1.27, yt, n("TPD"))
    a2, b2 = ser("C 100pF", "C%d40" % h, b[0] + 8.89, yt)
    W(b, a2)
    b = b2
    xtj = b[0] + 17.78
    tj = part("MMCXS", "J%d02" % h, xtj, yt, value="SAMP %d" % L, ref_at=(xtj + 3.81, yt - 1.27), val_at=(xtj + 3.81, yt))
    W(b, tj.pin("1"))
    nm(b[0] + 1.27, yt, "TP_G%d_D" % L)
    gnd(*tj.pin("2"))
    # the four lines that come up into the sampler from below, each from the left edge of this block.  Nearest the
    # chip is the lowest pin's column and the lowest row, so no two of them cross.
    xh = xd1 - 66.04                                   # the four hierarchical labels, in a column
    rows = dict(injp=y + 21.59, injn=y + 35.56, ckp=y + 50.8, ckn=y + 60.96)
    xr_dn, xr_ck, xr_ckn = xff - 35.56, xff - 33.02, xff - 30.48
    # the injection: from the signal sheet's 330 ohm at Q and Q-bar: 1 nF, 0.3 pF to ground, 1.8 k into D and D-bar
    for sfx, row, xr, pin_xy, k in (("P", rows["injp"], xd1, (xd1, y), 0), ("N", rows["injn"], xr_dn, dn, 1)):
        inj = n("INJ" + sfx)
        a, b = ser("R 1.8k", "R%d%02d" % (h, 13 + k), xr - 10.16, row)
        W(b, (xr, row), (xr, pin_xy[1]), pin_xy)
        xn = a[0] - 11.43
        W((xn, row), a)
        nm(xn + 1.27, row, inj)
        J(xn, row)
        hang("C 0.3pF", "C%d%02d" % (h, 27 + k), xn, row, drop=0)
        a, b = ser("C 1nF C0G", "C%d%02d" % (h, 25 + k), xn - 12.7, row, above=(k == 0))
        W(b, (xn, row))
        W((xh, row), a)
        port(xh, row, "INJ%d_%s" % (L, sfx), "input", name=True)
    nm(xr_dn + 1.27, dn[1], n("DB"))
    # the clock: the ADCLK944's Q1 / Q3 (the signal sheet), 100 pF a leg
    for sfx, row, xr, pin_xy, net, k in (("P", rows["ckp"], xr_ck, ck, n("CK"), 0), ("N", rows["ckn"], xr_ckn, ckn, n("CKB"), 1)):
        a, b = ser("C 100pF", "C%d%02d" % (h, 23 + k), xr - 24.13, row)
        W(b, (xr, row), (xr, pin_xy[1]), pin_xy)
        nm(b[0] + 1.27, row, net)
        W((xh, row), a)
        port(xh, row, "CLK_S%d_%s" % (L, sfx), "input", name=True)
    # its supply: 100 pF and 100 nF at pin 12, and a 1 uF beside them (2026-11-26, S3's PDN rule)
    dec(ff.pin("12"), "+2V5_CML", [("C 100pF", "C%d20" % h, 13.97), ("C 100nF", "C%d21" % h, 26.67), ("C 1uF X7R", "C%d34" % h, 39.37)])
    # its bias: VTD, VTD-bar, VTCLK, VTCLK-bar, VTR and R on one bar; 49.9 ohm over 150 ohm from +2V5_CML: 1.88 V
    yb, yv = yf + 17.78, yf + 35.56
    vts = [ff.pin(p_) for p_ in ("1", "4", "5", "8", "13", "14")]
    for px, py in vts:
        W((px, py), (px, yb))
    U.line(yb, [p_[0] for p_ in vts])
    for px, py in vts[1:-1]:
        J(px, yb)
    xa = vts[0][0]
    W((xa, yb), (xa, yv))
    xc22, xr10 = xa - 5.08, xa + 8.89
    W((xc22, yv), (xa, yv), (xr10, yv))
    J(xa, yv)
    nm(xa + 1.27, yv, n("VT"))
    U.down("C 100nF", xc22, yv, ref="C%d22" % h, text="left", drop=0, fsize=1.27)
    U.down("R 150", xa, yv, ref="R%d11" % h, fsize=1.27)
    ref10, top10 = U.up("R 49.9", xr10, yv, "+2V5_CML", ref="R%d10" % h, text="left", fsize=1.27)
    U.S.nc(*ff.pin("16"))                  # VTR-bar open: R-bar's internal 50 ohm carries no current
    # its rail's own 100 nF and 100 pF, within 1 mm of R?10's rail pin (gen/decap_plan.PH_SITES)
    W(top10, (top10[0] + 10.16, top10[1]))
    U.down("C 100nF", top10[0] + 10.16, top10[1], ref="C%d37" % h, drop=0, fsize=1.27, text="left")
    J(top10[0] + 10.16, top10[1])
    W((top10[0] + 10.16, top10[1]), (top10[0] + 17.78, top10[1]))
    U.down("C 100pF", top10[0] + 17.78, top10[1], ref="C%d38" % h, drop=7.62, fsize=1.27)    # lower: R-bar's 1 k lies here
    # R-bar high through 1 k: always run
    rb = ff.pin("15")
    yr = yf + 22.86
    a, b = ser("R 1k", "R%d12" % h, rb[0] + 17.78, yr, flip=True, above=False)
    W(rb, (rb[0], yr), a)
    nm(rb[0] + 1.27, yr, n("RB"))
    W(b, (b[0] + G, yr))
    flag("+2V5_CML", b[0] + G, yr)
    U.gnd_row([ff.pin("9"), ff.pin("EP")])
    # --- its outputs: Q on the line, Q-bar a row below: 49.9 ohm pull-ups, 100 nF to the mux -------------------------
    q, qn = ff.pin("11"), ff.pin("10")
    xq1, xq2 = xff + 55.88, xff + 68.58
    xcap = xff + 81.28
    a, b = ser("C 100nF", "C%d30" % h, xcap, y)
    W(q, (xq1, y), a)
    nm(q[0] + 1.27, y, n("Q"))
    # each pull-up has a 100 nF at its rail end (docs/PARITY.md; the board has the sites on both lanes)
    xq1r = xq1 - 7.62
    J(xq1r, y)
    t15, b15 = vpart("R 49.9 TF", "R%d15" % h, xq1r, y - G - 3.81, text="right", fsize=1.27)
    W(b15, (xq1r, y))
    U.decouple(*t15, ["C 100nF"], ["C%d36" % h], "+2V5_CML", side=+1, dy=7.62, pitch=10.16, fsize=1.27)
    t16, b16 = vpart("R 49.9 TF", "R%d16" % h, xq2, y - G - 3.81, text="right", fsize=1.27)
    W(b16, (xq2, qn[1]))                                                                     # its wire crosses Q's
    U.decouple(*t16, ["C 100nF"], ["C%d39" % h], "+2V5_CML", side=+1, dy=7.62, pitch=7.62, fsize=1.27)
    xm = xff + 114.3
    ym = y - G
    mux = part(key("MUX"), "U%d11" % h, xm, ym, val_at=(xm + 8.89, ym + 15.24), ref_at=(xm - 13.97, ym - 13.97))
    c0p, c0n = mux.pin(pn("MUX", "GNSS_P")), mux.pin(pn("MUX", "GNSS_N"))
    assert abs(c0p[1] - y) < 0.01 and abs(c0n[1] - qn[1]) < 0.01, "the mux's GNSS port is not on Q's and Q-bar's rows"
    W(b, c0p)
    nm(b[0] + 1.27, y, n("MQ"))
    yq2 = qn[1] + 7.62                                 # Q-bar's capacitor rides a row lower, clear of Q's
    a2, b2 = ser("C 100nF", "C%d31" % h, xcap, yq2, above=False)
    W(qn, (xq2, qn[1]), (xcap - 7.62, qn[1]), (xcap - 7.62, yq2), a2)
    J(xq2, qn[1])
    nm(qn[0] + 1.27, qn[1], n("QB"))
    W(b2, (xcap + 7.62, yq2), (xcap + 7.62, qn[1]), c0n)
    nm(xcap + 8.89, qn[1], n("MQB"))
    # --- the RX mux.  Its common pair's P and N are swapped (2026-11-26, pod fix agent 3, coordinator's approval):
    # RXn_N on COM_P (pin 3), RXn_P on COM_N (pin 4), so the RX pair runs coupled from J1 (P west of N) to the mux
    # (pin 4 west of pin 3) with no crossing.  Both sources (the loopback on B, the sampler on C) are inverted alike;
    # the GTP's RXPOLARITY = 1 (gateware/rtl/dctx_top.v) inverts them back.
    for nc_ in NAMES["MUX"]["UNUSED"]:
        U.S.nc(*mux.pin(U.pin_named(key("MUX"), nc_)))
    xo = xm + 13.97 + 10.16
    for role, net in (("COM_P", "RX%d_N" % L), ("COM_N", "RX%d_P" % L)):
        p_ = mux.pin(pn("MUX", role))
        W(p_, (xo, p_[1]))
        nm(p_[0] + 1.27, p_[1], net)
        port(xo, p_[1], net, "output", side="r")
    dec(mux.pin(pn("MUX", "VDD")), "+3V3", [("C 100nF", "C%d32" % h, 12.7), ("C 100pF", "C%d33" % h, 24.13)])
    U.gnd_row([mux.pin(pn("MUX", "OEN"))] + [mux.pin(p_) for p_ in pns("MUX", "GND")])
    # --- the loopback tap's own switch (P28, option Y; coordinator and owner, 2026-11-26; docs/PARITY.md P28), on the
    # bottom under the flip-flop's balun.  A (common) from the tap's DC blocks (LOOP?_T, the signal sheet), B to the
    # loop line and the RX mux's B (LOOP), C to a 49.9 ohm dummy a leg.  The same S_RX_SEL: low (the pull-down) = B
    # here and at the RX mux, the loopback; high (flight) = the dummy here and the sampler there, so a deselected loop
    # line is no open stub on the flip-flop's Q node.
    # Its channel's p and n legs are swapped (A0p/B0p carry the N leg, C0p its dummy): the part is a pair of identical
    # pass gates, and on the bottom (mirrored) that puts each tap's pin on its own side, Q's east, with no crossing.
    # Drawn mirrored, so the tap comes in at its left and leaves at its right.
    xt, yt = xff + 5.08, y - 66.04
    sw = part(key("MUX"), "U%d12" % h, xt, yt, mirror="y", ref_at=(xt + 3.81, yt - 15.24), val_at=(xt - 21.59, yt + 16.51))
    for nc_ in NAMES["MUX"]["UNUSED"]:
        U.S.nc(*sw.pin(U.pin_named(key("MUX"), nc_)))
    xi = xt - 13.97 - 20.32
    for role, net in (("COM_P", "LOOP%d_T_N" % L), ("COM_N", "LOOP%d_T_P" % L)):
        p_ = sw.pin(pn("MUX", role))
        W((xi, p_[1]), p_)
        port(xi, p_[1], net, "input", name=True)
    # to the RX mux's loopback port: LOOP?_N leaves on the upper row and arrives on the lower, so the pair crosses once
    bp, bn = sw.pin(pn("MUX", "LOOP_P")), sw.pin(pn("MUX", "LOOP_N"))        # the switch's B0p (LOOP_N), B0n (LOOP_P)
    mp, mn = mux.pin(pn("MUX", "LOOP_P")), mux.pin(pn("MUX", "LOOP_N"))      # the mux's B0p (LOOP_P), B0n (LOOP_N)
    xw, xe_ = xff + 91.44, xff + 93.98
    W(bp, (xe_, bp[1]), (xe_, mn[1]), mn)
    nm(bp[0] + 1.27, bp[1], "LOOP%d_N" % L)
    W(bn, (xw, bn[1]), (xw, mp[1]), mp)
    nm(bn[0] + 1.27, bn[1], "LOOP%d_P" % L)
    # its dummies
    cp, cn = sw.pin(pn("MUX", "GNSS_P")), sw.pin(pn("MUX", "GNSS_N"))        # C0p (LDUM_N), C0n (LDUM_P)
    W(cp, (cp[0] + 24.13, cp[1]))
    nm(cp[0] + 1.27, cp[1], n("LDUM_N"))
    U.down("R 49.9", cp[0] + 24.13, cp[1], ref="R%d21" % h, fsize=1.27)
    W(cn, (cn[0] + 11.43, cn[1]))
    nm(cn[0] + 1.27, cn[1], n("LDUM_P"))
    U.down("R 49.9", cn[0] + 11.43, cn[1], ref="R%d20" % h, fsize=1.27)
    # (RC3 revision 2, item 4; DECISIONS A5) the tap's switch, and its capacitor, on +3V3_RF: its level term then
    # moves with the rail the detectors read, not with the digital +3V3
    dec(sw.pin(pn("MUX", "VDD")), "+3V3_RF", [("C 100nF", "C%d35" % h, 27.94)], dy=3.81)
    sel2 = sw.pin(pn("MUX", "SEL"))
    U.gnd_row([sw.pin(pn("MUX", "OEN"))] + [sw.pin(p_) for p_ in pns("MUX", "GND")], away_from=sel2[0])
    # --- S_RX_SEL to both switches (its pull-down stands in the supply's frame) ----------------------------------------
    sel = mux.pin(pn("MUX", "SEL"))
    ys1, ys2 = y + 27.94, sel2[1] + 7.62
    W(sel, (sel[0], ys1), (sel[0] - 5.08, ys1))
    U.S.hlabel(sel[0] - 5.08, ys1, "S_RX_SEL", shape="input", rot=180)
    F.at_node(sel[0] + 1.27, ys1 + 1.27, "low: the loopback (B)\nhigh: the satellites (C)")
    W(sel2, (sel2[0], ys2), (sel2[0] + 5.08, ys2))
    U.S.hlabel(sel2[0] + 5.08, ys2, "S_RX_SEL", shape="input", rot=0)
    F.at_node(sel2[0] + 22.86, ys2 + 0.5, "low: the tap to the loop line (B); high: to 49.9 ohm a leg (C)")
    # --- the cans, the reasons ----------------------------------------------------------------------------------------
    shields(L, 25.4, y + 27.94)
    wt = xi - 22.86 - FX - 3.81                                                              # clear of the tap's labels
    wb = xh - 20.32 - FX - 3.81                                                              # clear of the sampler's
    if L == 0:
        F.whys(FX + 3.81, y0 + 10.16, wt, [
            ("why", "WHY FOUR FILTERS BETWEEN FOUR AMPLIFIERS",
             "The satellites arrive weaker than the thermal noise of their own band, so that noise itself must be raised "
             "to a level a flip-flop can decide on.  This board's own transmitter works a few centimetres away.  A SAW filter "
             "(1559-1606 MHz) before every amplifier keeps the chirp from overloading any of them."),
            ("why", "WHY A FLIP-FLOP IS THE RECEIVER",
             "U710 is the same NB7V52M that sends the chirp, on the same 3.75 GHz clock.  It keeps only the sign of the noise, "
             "3.75 billion times a second; the satellites' codes come back out by correlation, and one bit costs 0.56 dB.  "
             "The satellites are so timed on the very edges that launch the chirp."),
            ("why", "WHY THE CHIRP IS INJECTED",
             "Two flip-flops still differ by a few picoseconds.  INJ0 brings the transmitted bits here 20 dB under the noise "
             "(1 nF, 0.3 pF, 1.8 k).  Folding the samples on the known pattern measures that difference while the satellites are "
             "received, for 0.04 dB."),
        ], weights=[1.05, 1.05, 1.0], size=TXT)
        F.whys(FX + 3.81, y + 41.91, wb, [
            ("part", "ONE PAIR OF PARTS, FOUR TIMES",
             "SAFFB1G56AC0F0A: Murata's SAW filter for L1.  BGA524N6: Infineon's amplifier, 19.6 dB, noise figure 0.55 dB.  The pad "
             "suits a 28 dB antenna; 17 dB for a 35 dB one."),
            ("part", "HD3SS3212, TWICE",
             "A passive two-way switch.  U711 chooses what the FPGA hears: the satellites, or the loopback, which finds the data eye.  "
             "U712 at the tap ends it in 49.9 ohm in flight: an open line there would bend the transmit band."),
        ], weights=[1.0, 1.15], size=TXT)
    else:
        F.whys(FX + 3.81, y0 + 10.16, wt, [
            ("why", "WHY A SECOND, IDENTICAL LANE",
             "The drone carries two GNSS antennas, for its heading, and each transmit channel gets a sampler of its own beside its "
             "flip-flop.  The two lanes are the same circuit, part for part, so their delays drift together and the difference "
             "between them stays small."),
            ("why", "WHY P AND N ARE SWAPPED IN PLACES",
             "Each switch is a pair of identical pass gates, so nothing electrical changes, and on the board every pair runs "
             "straight, without a crossing.  The FPGA's receiver turns the lane's sign back (RXPOLARITY)."),
            ("why", "WHY EVERY PULL-UP HAS ITS CAPACITOR",
             "The sampler ends D, D-bar and the clock in 50 ohm to its VT pins, and Q and Q-bar in 49.9 ohm to its supply: "
             "the signals' return currents flow there.  A capacitor within a millimetre closes each loop."),
        ], weights=[1.0, 1.0, 1.0], size=TXT)
        F.whys(FX + 3.81, y + 41.91, wb, [
            ("level", "LEVELS",
             "At D: about -9.8 dBm of noise, 72 mV rms (docs/gnss_timing/FRONTEND.md 2.4), and the chirp at 7 mV.  D-bar: 1.88 V "
             "DC, no signal but the injection.  The satellites show only after correlation."),
            ("warn", "ON THE BENCH",
             "Keep both cans on: some 60 dB of gain beside a transmitter.  An LNA's PON may not stand 0.3 V above its VCC, so each is "
             "tied to its own supply and S_GNSS_EN switches the regulator."),
        ], weights=[1.0, 1.15], size=TXT)


def antenna(L, x0, y0, w, h_):
    """Side A or B: the antenna's jack, its ESD, the splitter to this board and to the UBLOX jack, and the antenna's supply.
    A two-section lumped Wilkinson (sim/gnss_splitter.py: Cc at the common port, L1 - Cm - L2 - Co in each arm, R1 across
    the middle nodes, R2 across the outputs), and under it the feed (sim/gnss_bias.py): +3V3 -> TPS2553 (fixed on, 110-150
    mA) -> 1 ohm -> ferrite -> LM66100 -> 1.5 ohm, or the UBLOX jack's centre -> choke -> LM66100; their joint node ->
    choke -> the antenna.  No DC crosses the splitter: C?01 and C?55 block it."""
    h = 7 + L
    side = "AB"[L]
    F.frame(x0, y0, w, h_, "ANTENNA %s, SPLIT AND POWERED" % side, "one antenna -> this board and the drone's own receiver")
    X_JACK, y = x0 + 15.24, y0 + 33.02
    j = part(key("JACK"), "J%d01" % h, X_JACK, y, mirror="y", value="ANT %s" % side,
             ref_at=(X_JACK - 5.08, y - 8.89), val_at=(X_JACK - 5.08, y - 3.81))        # (mirrored: kisch hangs its texts)
    gnd(*j.pin(pn("JACK", "GND")))
    xj = j.pin(pn("JACK", "SIG"))[0]
    xe = xj + 12.7
    W((xj, y), (xe, y))
    nm(xj + 1.27, y, "G%d_JACK" % L)
    J(xe, y)
    hang("ESD GNSS", "D%d01" % h, xe, y, text="left")
    n = lambda s_: "G%d_%s" % (L, s_)
    side = "AB"[L]
    y2 = y + 30.48                                     # the UBLOX row
    xc, xcc, xs = xe + 7.62, xe + 15.24, xe + 22.86    # the bias tap, the common port's C, the split
    W((xe, y), (xs, y))
    J(xc, y)
    J(xcc, y)
    J(xs, y)
    U.down("C 1.5pF GJM", xcc, y, ref="C%d50" % h, fsize=1.27, text="right")
    # the two arms: arm 1 on the row (the pod), arm 2 on the UBLOX row
    W((xs, y), (xs, y2))
    xo = 0.0
    for arm, yy in ((1, y), (2, y2)):
        k = arm - 1
        a, b = ser("L 9.5nH", "L%d%02d" % (h, 50 + 2 * k), xs + 10.16, yy)
        W((xs, yy), a)
        xm = xs + 20.32
        a2, b2 = ser("L 7.6nH", "L%d%02d" % (h, 51 + 2 * k), xs + 33.02, yy)
        W(b, (xm, yy), (xm + 5.08, yy), a2)
        J(xm, yy)
        J(xm + 5.08, yy)
        nm(b[0] + 1.27, yy, n("SM%d" % arm))
        U.down("C 1.6pF GJM", xm, yy, ref="C%d%02d" % (h, 51 + k), fsize=1.27, text="left")
        xo = xs + 40.64
        W(b2, (xo, yy), (xo + 5.08, yy))
        J(xo, yy)
        J(xo + 5.08, yy)
        U.down("C 0.7pF GJM", xo, yy, ref="C%d%02d" % (h, 53 + k), fsize=1.27, text="left")
    # R1 and R2 standing between the rows, each beside its node's shunt C
    for ref, key_, xr in (("R%d50" % h, "R 120", xs + 25.4), ("R%d51" % h, "R 270", xs + 45.72)):
        t, b = vpart(key_, ref, xr, (y + y2) / 2.0, fsize=1.27, text="right")
        W((xr, y), t)
        W(b, (xr, y2))
    W((xs + 45.72, y), (xs + 66.04, y))                 # the pod's output: to C?01 at the lane's start
    J(xs + 45.72, y)
    nm(xs + 66.04, y, n("SP"), right=True)
    F.at_node(xs + 68.58, y - 0.5, "to lane %d, C%d01" % (L + 1, h), size=1.27)
    # the UBLOX row: the DC block, the node with the choke down to the diode, the ESD, the jack
    xb = xs + 66.04
    a, b = ser("C 33pF", "C%d55" % h, xb, y2)
    W((xs + 45.72, y2), a)
    nm(xs + 46.99, y2, n("SU"))
    xu, xd2 = xb + 10.16, xb + 20.32
    xjk = xd2 + 15.24
    W(b, (xu, y2), (xd2, y2), (xjk, y2))
    J(xu, y2)
    J(xd2, y2)
    nm(b[0] + 1.27, y2, n("UB"))
    U.down("ESD GNSS", xd2, y2, ref="D%d02" % h, fsize=1.27)
    jk = U.part_at_pin(key("JACK"), "J%d03" % h, pn("JACK", "SIG"), xjk, y2, value="UBLOX %s" % side,
                       ref_at=(xjk + 7.62, y2 - 6.35), val_at=(xjk + 7.62, y2 - 5.08))
    gnd(*jk.pin(pn("JACK", "GND")))
    # the OR of two LM66100 ideal diodes (sim/gnss_bias.py, IDEAL): their outputs' row (4.7 uF, 100 nF, 100 pF) to the
    # antenna node through 39 nH; the receiver's diode on the UBLOX choke's row above it (drawn mirrored, its input on
    # the right), the pod's on the limiter's row below it; each one's CE tied to its VOUT (always-on reverse blocking)
    y3 = y + 68.58                                     # the outputs' row
    t, b = vpart("L 39nH CHOKE", "L%d54" % h, xc, y3 - 3.81, fsize=1.27, text="left")
    W((xc, y), t)
    W(b, (xc, y3))
    W((xc, y3), (xc + 30.48, y3))
    nm(xc + 1.27, y3, n("BK"))
    for k, (pk, r) in enumerate((("C 4.7uF", 62), ("C 100nF", 56), ("C 100pF", 57))):
        J(xc + 10.16 * (k + 1), y3)
        U.down(pk, xc + 10.16 * (k + 1), y3, ref="C%d%d" % (h, r), fsize=1.27, text="right")
    # the receiver's side: the UBLOX choke hangs from the UBLOX node to the row ya; 100 nF, 100 pF, the 10 k bleed, then
    # the LM66100's VIN
    ya = y + 50.8
    t, b = vpart("L 39nH CHOKE", "L%d55" % h, xu, y2 + 5.08, fsize=1.27, text="right")
    W((xu, y2), t)
    W(b, (xu, ya))
    xin = xu - 40.64
    ur = U.part_at_pin("LM66100", "U%d51" % h, "1", xin, ya, mirror="y", ref_at=(xin - 41.91, ya + 3.81),
                       val_at=(xin - 41.91, ya + 7.62), justify="left")
    W(ur.pin("1"), (xu, ya))
    for k, (pk, rf) in enumerate((("C 100nF", "C%d63"), ("C 100pF", "C%d58"), ("R 10k", "R%d52"))):
        xx = xu - 10.16 * (k + 1)
        J(xx, ya)
        U.down(pk, xx, ya, ref=rf % h, fsize=1.27, text="right")
    nm(xin + 0.5, ya, n("BU"))
    vo, ce = ur.pin("6"), ur.pin("3")
    xk1 = vo[0] - 2.54
    W(vo, (xk1, vo[1]), (xk1, y3))
    W(ce, (ce[0] - 1.27, ce[1]))
    nm(ce[0] - 1.27, ce[1], n("CE"), size=0.8, right=True)
    U.gnd_row([ur.pin("2"), ur.pin("5"), ur.pin("4")])
    # the limiter's row from the left: +3V3 and its 1 uF, the TPS2553 (EN tied to IN), 1 ohm, the ferrite, 10 uF and
    # 100 nF, 1.5 ohm, 100 nF, the pod's LM66100, its VOUT up to the outputs' row
    y5 = y + 93.98
    xt = X_JACK + 7.62                                 # the TPS2553's IN pin
    ui = U.part_at_pin("TPS2553", "U%d50" % h, "1", xt, y5, ref_at=(xt + 12.7, y5 - 6.35), val_at=(xt + 12.7, y5 - 5.08),
                       justify="center")
    pin_in, pin_en, pin_out = ui.pin("1"), ui.pin("3"), ui.pin("6")
    pin_flt, pin_ilim, pin_gnd = ui.pin("4"), ui.pin("5"), ui.pin("2")
    xl = xt - 5.08
    W(pin_in, (xl, y5), (xl - 5.08, y5), (xl - 5.08, y5 - G))
    W(pin_en, (xl, pin_en[1]), (xl, y5))
    J(xl, y5)
    J(xl - 5.08, y5)
    flag("+3V3", xl - 5.08, y5 - G)
    U.down("C 1uF", xl - 5.08, y5, ref="C%d59" % h, fsize=1.27, text="left", drop=G + 5.08)
    gnd(*pin_gnd)
    ra, rb = ser("R 1", "R%d55" % h, pin_out[0] + 8.89, y5)
    W(pin_out, ra)
    nm(pin_out[0] + 0.5, y5, n("BL"), size=0.8)
    xf = rb[0] + 10.16
    fa, fb = U.hpart("FB BIAS", "FB%d50" % h, xf, y5, ref_at=(xf, y5 - 6.35), val_at=(xf, y5 - 5.08), fsize=1.27,
                     justify="center")
    W(rb, fa)
    nm(rb[0] + 0.5, y5, n("BR"), size=0.8)
    xbk, xbk2, xbl = fb[0] + 7.62, fb[0] + 17.78, fb[0] + 27.94
    up_ = U.part_at_pin("LM66100", "U%d52" % h, "1", xbl + 10.16, y5, ref_at=(xbl + 22.86, y5 - 10.16),
                        val_at=(xbl + 22.86, y5 - 7.62), justify="center")
    W(fb, (xbk, y5), (xbk2, y5), (xbl, y5), up_.pin("1"))
    for xx in (xbk, xbk2, xbl):
        J(xx, y5)
    nm(fb[0] + 1.27, y5, n("BP"))
    U.down("C 10uF", xbk, y5, ref="C%d60" % h, fsize=1.27, text="right")
    U.down("C 100nF", xbk2, y5, ref="C%d61" % h, fsize=1.27, text="right")
    # BP's bleed: the LM66100's OUT-to-IN leakage (2.7 uA at 85 C) cannot hold BP up when the pod is off
    U.down("R 100k", xbl, y5, ref="R%d59" % h, fsize=1.27, text="right")
    vo2, ce2 = up_.pin("6"), up_.pin("3")
    sa, sb = ser("R 1.5", "R%d56" % h, vo2[0] + 7.62, vo2[1], above=False)
    xk2 = sb[0] + 2.54
    W(vo2, sa)
    nm(vo2[0] + 0.5, vo2[1], n("BO"), size=0.8)
    W(sb, (xk2, vo2[1]))
    W((xk2, vo2[1]), (xk2, ce2[1]), (xk2, y3))          # CE on the node's side of the 1.5 ohm: reverse blocking
    W(ce2, (xk2, ce2[1]))
    J(xk2, ce2[1])
    U.gnd_row([up_.pin("2"), up_.pin("5"), up_.pin("4")])
    # the priority gate (a 2N7002DW): BP up -> Q a on -> Q b off -> CE (U%d51) at +5V through 10 k: the receiver's
    # ideal diode off; BP down (the pod off, its limiter tripped or +3V3 lost) -> Q b on -> CE low: on
    xq = xk2 + 17.78
    yq = y5 + 2.54
    qa = U.part_at_pin("Q 2N7002DW", "Q%d50" % h, "2", xq, yq, unit=1, ref_at=(xq + 2.54, yq - 6.35),
                       val_at=(xq + 2.54, yq - 3.81), justify="right")
    qb = U.part_at_pin("Q 2N7002DW", "Q%d50" % h, "5", xq + 17.78, yq, unit=2, ref_at=(xq + 27.94, yq - 1.27),
                       val_at=(xq + 27.94, yq + 1.27), justify="left")
    W((xq - 5.08, yq), qa.pin("2"))
    nm(xq - 5.08, yq, n("BP"))
    gnd(*qa.pin("1"))
    gnd(*qb.pin("4"))
    da, db = qa.pin("6"), qb.pin("3")
    yt = da[1] - 5.08
    t, b2 = vpart("R 10k", "R%d57" % h, da[0], yt - 5.08, fsize=1.27, text="left")
    W(b2, da)
    W(t, (t[0], t[1] - 2.54))
    flag("+5V", t[0], t[1] - 2.54)
    J(da[0], yt)
    W((da[0], yt), (xq + 12.7, yt), (xq + 12.7, yq), qb.pin("5"))
    nm(da[0] + 0.5, yt, n("QG"), size=0.8)
    t, b2 = vpart("R 10k", "R%d58" % h, db[0], yt - 5.08, fsize=1.27, text="right")
    W(b2, db)
    W(t, (t[0], t[1] - 2.54))
    flag("+5V", t[0], t[1] - 2.54)
    J(db[0], yt)
    W((db[0], yt), (db[0] + 7.62, yt))
    nm(db[0] + 7.62, yt, n("CE"), right=True)
    xr = max(xk1, xk2)
    W((xc + 30.48, y3), (xr, y3))
    J(min(xk1, xk2), y3)
    # FAULT (open drain, low on a fault): down to a test pad, 100 k up to +3V3 at the row's end; ILIM: 210 k down
    xtp = pin_flt[0] + 5.08
    ytp = pin_flt[1] + 10.16
    W(pin_flt, (xtp, pin_flt[1]), (xtp, ytp), (xtp + 5.08, ytp))
    J(xtp + 5.08, ytp)
    nm(pin_flt[0] + 0.5, pin_flt[1], n("FLT"), size=0.8)
    U.tp(xtp + 5.08, ytp, "FAULT", ref="TP%d50" % h, key="TP1")
    # (Phase 2, the gates' tp_ground: a ground pad within a probe's reach of every DC test pad) its ground pad beside it
    U.tp(xtp + 5.08, ytp + 7.62, "GND", ref="TP%d51" % h, key="TP1")
    gnd(xtp + 5.08, ytp + 7.62)
    pa, pb = ser("R 100k", "R%d54" % h, xtp + 17.78, ytp, above=False)
    W((xtp + 5.08, ytp), pa)
    W(pb, (pb[0] + 2.54, ytp), (pb[0] + 2.54, ytp - G))
    flag("+3V3", pb[0] + 2.54, ytp - G)
    W(pin_ilim, (pin_ilim[0] + 2.54, pin_ilim[1]))
    nm(pin_ilim[0] + 0.3, pin_ilim[1], n("ILIM"), size=0.8)
    U.down("R 210k", pin_ilim[0] + 2.54, pin_ilim[1], ref="R%d53" % h, fsize=1.27, text="left", drop=G)
    F.at_node(xc + 48.26, y3 + 2.54, "3.2 V: the antenna's supply", size=1.27)
    F.at_node(xj + 1.27, y - 8.89, "1160-1615 MHz", size=1.27)
    xb_ = x0 + 213.36
    if L == 0:
        boxes = [
            ("why", "WHY A SPLITTER ON THE BOARD",
             "The drone's own RTK receiver needs the same antenna.  Splitting here saves a box and two cables, and the delay "
             "between the two branches is copper that never moves."),
            ("part", "TWO-STAGE WILKINSON",
             "It halves the power, 3 dB, with 0.8 dB of loss at most, and keeps each output from hearing the other (26 dB, "
             "computed).  That matters: outside its band the SAW filter behind C701 reflects everything.  Two stages reach "
             "from 1160 to 1615 MHz, all bands of the RTK receiver."),
            ("why", "WHY TWO IDEAL DIODES",
             "An active antenna is fed through its coax.  This board feeds it, 3.2 V; with this board off, the RTK receiver does.  U752 and "
             "U751 pass current one way only, so neither feeds the other.  Q750 holds U751 off while BP is up."),
            ("part", "TPS2553",
             "Limits the current to 110-150 mA, so a shorted cable costs one antenna and not the 3.3 V rail."),
        ]
    else:
        boxes = [
            ("why", "THE SAME CIRCUIT, PART FOR PART",
             "Two antennas give the drone its heading; each reaches one lane and one RTK receiver.  Equal circuits drift "
             "together, and the difference between the lanes stays small."),
            ("level", "LEVELS",
             "To this board 3.7 dB at most in L1, to UBLOX B 3.8 dB at most from 1160 to 1615 MHz (sim/gnss_splitter.py).  "
             "ANT B: 3.2 V at 30 mA, 3.0 V in the worst case (sim/gnss_bias.py)."),
            ("warn", "DC ON BOTH JACKS",
             "ANT B carries 3.2 V whenever this board runs: put a DC block before an instrument.  UBLOX B takes up to 5 V from its "
             "receiver.  With nothing on it, close it with a 50 ohm cap: an open jack sends its half of the signal back."),
            ("part", "CHOKES AND SMALL CAPACITORS",
             "39 nH lets the direct current past and stands high in the satellites' bands; 100 pF beside 100 nF grounds its cold end "
             "for them."),
        ]
    F.stack(xb_, y0 + 15.24, x0 + w - 3.81 - xb_, boxes, size=2.3)


def supply(x0, y0, w, h):
    """The LNAs' 2.8 V: +3V3, the LP5907-2.8, the 50 mohm shunt, +2V8_GNSS; S_GNSS_EN under it to the regulator's EN; and
    S_RX_SEL's pull-down."""
    F.frame(x0, y0, w, h, "AMPLIFIER SUPPLY", "+3V3 -> 2.8 V -> shunt -> eight LNAs")
    y = y0 + 38.1
    xu = x0 + 87.63
    ldo = part(key("LDO"), "U901", xu, y, val_at=(xu + 2.54, y + 6.35))
    vin, en, vout = ldo.pin(pn("LDO", "VIN")), ldo.pin(pn("LDO", "EN")), ldo.pin(pn("LDO", "VOUT"))
    for nc_ in NAMES["LDO"]["NC"]:
        U.S.nc(*ldo.pin(U.pin_named(key("LDO"), nc_)))
    gnd(*ldo.pin(pn("LDO", "GND")))
    xi = xu - 30.48
    W((xi, vin[1] - 5.08), (xi, vin[1]), vin)
    flag("+3V3", xi, vin[1] - 5.08)
    J(xi, vin[1])
    hang("C 1uF", "C901", xi, vin[1], text="left")
    x1, x2 = vout[0] + 12.7, vout[0] + 25.4
    W(vout, (x1, vout[1]), (x2, vout[1]))
    J(x1, vout[1])
    J(x2, vout[1])
    hang("C 1uF", "C902", x1, vout[1])
    yi = vout[1] - 12.7
    W((x2, vout[1]), (x2, yi), (x2 + 25.4, yi))
    nm(x2 + 1.27, yi, "ISNS_GNSS")
    U.S.hlabel(x2 + 25.4, yi, "ISNS_GNSS", shape="output", rot=0)
    a, b = lie("R 0.05 SNS", "R901", x2 + 12.7, vout[1], pin1="r")
    W((x2, vout[1]), a)
    x3 = b[0] + 7.62
    W(b, (x3, vout[1]), (x3 + 15.24, vout[1]), (x3 + 25.4, vout[1]), (x3 + 25.4, vout[1] - 5.08))
    J(x3, vout[1])
    hang("C 1uF", "C903", x3, vout[1])
    U.pwr_flag(x3 + 15.24, vout[1])
    flag("+2V8_GNSS", x3 + 25.4, vout[1] - 5.08)
    ye = y + 20.32
    xk, xn = en[0] - 6.35, xi - 7.62
    a, b = lie("R 2.2k", "R902", xn - 13.97, ye)
    xh = a[0] - 15.24
    W((xh, ye), a)
    port(xh, ye, "S_GNSS_EN", "input", name=True)
    W(b, (xn, ye), (xk, ye), (xk, en[1]), en)
    J(xn, ye)
    nm(xn + 1.27, ye, "GNSS_LDO_EN")
    hang("R 10k", "R903", xn, ye, text="right")
    xs = x3 + 6.35
    W((xs - 27.94, ye), (xs, ye))
    port(xs - 27.94, ye, "S_RX_SEL", "input", name=True)
    hang("R 10k", "R907", xs, ye)
    F.at_node(xs + 6.35, ye + 13.97, "loopback\nby default")
    F.stack(x0 + 3.81, y0 + 86.36, w - 7.62, [
        ("why", "WHY A SUPPLY OF ITS OWN",
         "Whatever noise reaches the amplifiers' supply comes out with the satellites.  A quiet linear regulator and a ferrite at "
         "every LNA keep the digital 3.3 V off them, and one line, S_GNSS_EN, turns the whole front end on in about 0.3 ms.  10 k to "
         "ground: a carrier that does not drive the line leaves it off."),
        ("part", "LP5907-2.8 AND A 50 MILLIOHM SHUNT",
         "2.8 V is where the BGA524N6 is characterised; eight of them take 40 mA at most, of the regulator's 250 mA.  The power "
         "monitor U411 (control sheet) reads the shunt in steps of 0.8 mA, so one dead or oscillating amplifier shows in the telemetry."),
        ("why", "WHY THE LOOPBACK BY DEFAULT",
         "Before every flight the Brain-1 reads its own transmitted bits back, to find the middle of the data eye.  The pull-down on S_RX_SEL "
         "gives it that path even with a bitstream that knows nothing of satellites."),
    ], size=2.2)


F9P = {                                        # every reference of each ZED-F9P's tile, as first numbered
    "A": dict(j="J901", d3v3="D902", dsda="D903", dscl="D904", dpps="D901", ren="R908", rend="R909", u="U903",
              c="C905", rsda="R910", rscl="R911", rsda_c="R912", rscl_c="R913", rrdy="R914",
              rpps="R904", rppsd="R905", ub="U902", cb="C904", rout="R906",
              pps=("F9P_PPS_IN", "F9P_PPS_BUF", "F9P_PPS_OUT", "S_PPS_F9P"), s="S11"),
    "B": dict(j="J902", d3v3="D905", dsda="D906", dscl="D907", dpps="D908", ren="R915", rend="R916", u="U906",
              c="C906", rsda="R917", rscl="R918", rsda_c="R919", rscl_c="R920", rrdy="R921",
              rpps="R922", rppsd="R923", ub="U907", cb="C907", rout="R924",
              pps=("F9PB_PPS_IN", "F9PB_PPS_BUF", "F9PB_PPS_OUT", "S_PPS_F9PB"), s="S16"),
}


def f9p(fx, fy, w, h, tag):
    """One ZED-F9P's JST GH-6 (J901 F9P A, J902 F9P B), left to right from the connector.  Its four lines fan out
    into four rows: QWIIC_3V3 (sense only: the bus buffer's enable), SDA and SCL through a TCA4307 hot-swap buffer at
    VIO to the carrier's S lines (docs/research/STORAGE_AND_F9P_LINK.md 3), and TIMEPULSE through 100 ohm and a
    74LVC1G17 at VIO, 22 ohm, onto its S line.  ESD at every pin of the cable."""
    r = F9P[tag]
    v3, sda_c, scl_c = "F9P%s_3V3" % tag, "F9P%s_SDA_C" % tag, "F9P%s_SCL_C" % tag
    en, rdy, s_sda, s_scl = "F9P%s_EN" % tag, "F9P%s_READY" % tag, "S_F9P%s_SDA" % tag, "S_F9P%s_SCL" % tag
    pps_in, pps_buf, pps_out, s_pps = r["pps"]
    F.frame(fx, fy, w, h, "RTK RECEIVER %s" % tag, "its pulse, its messages -> %s, bus %s" % (sname(r["pps"][3]), tag))
    x0, y0 = fx + 15.24, fy + 69.85
    j = part(key("PPSJ"), r["j"], x0, y0, value="F9P %s" % tag, ref_at=(x0 - 10.16, y0 - 12.7), val_at=(x0 - 10.16, y0 - 11.43))
    U.gnd_row([j.pin(p_) for p_ in pns("PPSJ", "GND")] + [j.pin(pn("PPSJ", "MP"))])
    p3, pd, pc, pp = (j.pin(pn("PPSJ", k_)) for k_ in ("V3", "SDA", "SCL", "SIG"))
    xc = p3[0]
    ya, yb, yc, yd = y0 - 48.26, y0 - 17.78, y0 + 12.7, y0 + 40.64
    xu, yu = x0 + 109.22, yb + 3.81
    xout = xu + 55.88
    # --- the bus buffer, drawn mirrored: the cable's side (OUT) on its left, the carrier's (IN) on its right ----------
    u = part("TCA4307", r["u"], xu, yu, mirror="y", val_at=(xu + 3.81, yu + 10.16), ref_at=(xu + 1.27, yu - 8.89))   # (mirrored: see MIRROR)
    assert abs(u.pin("7")[1] - yb) < 0.01
    dec(u.pin("8"), "VIO", [("C 100nF", r["c"], -12.7)], fs=1.27)
    gnd(*u.pin("4"))
    # --- row A: QWIIC_3V3, sensed only: 10 k / 100 k into the buffer's EN, so it joins the bus only while that F9P is
    # powered.  Over the buffer and down its carrier side to EN, across the two S lines.
    x3 = xc + 5.08
    W(p3, (x3, p3[1]), (x3, ya))
    xe = x0 + 30.48
    W((x3, ya), (xe, ya))
    nm(x3 + 1.27, ya, v3)
    J(xe, ya)
    U.down("ESD", xe, ya, ref=r["d3v3"], fsize=1.27)
    a, b = ser("R 10k", r["ren"], x0 + 45.72, ya, fs=1.27)
    W((xe, ya), a)
    xn = x0 + 58.42
    xen = xu + 20.32
    pen = u.pin("1")
    W(b, (xn, ya), (xen, ya), (xen, pen[1]), pen)
    J(xn, ya)
    nm(xn + 1.27, ya, en)
    U.down("R 100k", xn, ya, ref=r["rend"], fsize=1.27)
    # --- row B: SDA: ESD, the cable-side pull-up (DNP: the SparkFun board's own pull-ups and the F9P's do it) ---------
    xf = xc + 10.16
    W(pd, (xf, pd[1]), (xf, yb))
    xe = x0 + 45.72
    xp = x0 + 66.04
    W((xf, yb), (xe, yb), (xp, yb), u.pin("7"))
    nm(xf + 1.27, yb, sda_c)
    J(xe, yb)
    J(xp, yb)
    U.down("ESD", xe, yb, ref=r["dsda"], fsize=1.27)
    U.up("R 4.7k", xp, yb, "VIO", ref=r["rsda_c"], dnp=True, fsize=1.27)
    # --- row C: SCL, the same, then up into the buffer ---------------------------------------------------------------
    W(pc, (xf, pc[1]), (xf, yc))
    xe = x0 + 38.1
    xp = x0 + 78.74
    xr = xu - 17.78
    po = u.pin("2")
    W((xf, yc), (xe, yc), (xp, yc), (xr, yc), (xr, po[1]), po)
    nm(xf + 1.27, yc, scl_c)
    J(xe, yc)
    J(xp, yc)
    U.down("ESD", xe, yc, ref=r["dscl"], fsize=1.27)
    U.up("R 4.7k", xp, yc, "VIO", ref=r["rscl_c"], dnp=True, fsize=1.27)
    # --- READY: 10 k up to VIO, not taken to the carrier (S17 stays free) ---------------------------------------------
    pr = u.pin("5")
    yr = yu + 20.32
    a, b = ser("R 10k", r["rrdy"], xu + 2.54, yr, flip=True, above=False, fs=1.27)
    W(pr, (pr[0] - G, pr[1]), (pr[0] - G, yr), a)
    nm(pr[0] - G + 1.27, yr, rdy)
    W(b, (b[0] + G, yr))
    flag("VIO", b[0] + G, yr)
    # --- the carrier's side: 4.7 k up to VIO on each S line, out at the right ----------------------------------------
    pi_sda, pi_scl = u.pin("6"), u.pin("3")
    xq1, xq2 = xu + 30.48, xu + 41.91
    W(pi_sda, (xq1, pi_sda[1]), (xout, pi_sda[1]))
    J(xq1, pi_sda[1])
    U.up("R 4.7k", xq1, pi_sda[1], "VIO", ref=r["rsda"], fsize=1.27)
    nm(xq2 + 1.27, pi_sda[1], s_sda)
    port(xout, pi_sda[1], s_sda, "bidirectional", side="r")
    W(pi_scl, (xq2, pi_scl[1]), (xout, pi_scl[1]))
    J(xq2, pi_scl[1])
    U.up("R 4.7k", xq2, pi_scl[1], "VIO", ref=r["rscl"], rise=G + pi_scl[1] - pi_sda[1], fsize=1.27)    # its wire crosses SDA's
    nm(xq2 + 1.27, pi_scl[1], s_scl)
    port(xout, pi_scl[1], s_scl, "bidirectional", side="r")
    # --- row D: TIMEPULSE (3.3 V CMOS, rising on the GPS second): ESD, 100 ohm, 100 k down, the Schmitt buffer at VIO,
    # 22 ohm onto the S line
    W(pp, (x3, pp[1]), (x3, yd))
    xe = x0 + 30.48
    W((x3, yd), (xe, yd))
    nm(x3 + 1.27, yd, pps_in)
    J(xe, yd)
    U.down("ESD", xe, yd, ref=r["dpps"], fsize=1.27)
    a, b = ser("R 100", r["rpps"], x0 + 45.72, yd, fs=1.27)
    W((xe, yd), a)
    xn = x0 + 58.42
    xb = x0 + 86.36
    buf = U.part_at_pin("LVC1G17", r["ub"], "2", xb - 12.7, yd, val_at=(xb + 1.27, yd + 7.62), ref_at=(xb + 1.27, yd - 7.62))
    W(b, (xn, yd), buf.pin("2"))
    J(xn, yd)
    nm(xn + 1.27, yd, pps_buf)
    U.down("R 100k", xn, yd, ref=r["rppsd"], fsize=1.27)
    U.S.nc(*buf.pin("1"))
    gnd(*buf.pin("3"))
    dec(buf.pin("5"), "VIO", [("C 100nF", r["cb"], -12.7)], fs=1.27)
    po = buf.pin("4")
    a, b = ser("R 22", r["rout"], po[0] + 16.51, yd, fs=1.27)
    W(po, a)
    nm(po[0] + 1.27, yd, pps_out)
    W(b, (xout, yd))
    nm(xout - 1.27, yd, s_pps, right=True)
    port(xout, yd, s_pps, "output", side="r")
    if tag == "A":
        boxes = [
            ("why", "WHY THE DRONE'S OWN RECEIVER TOO",
             "The ZED-F9P knows the drone's position to a centimetre and says which second it is, to 30 ns.  The picoseconds come from "
             "this board's own samples of the satellites.  Together they leave no ambiguity."),
            ("part", "74LVC1G17 BEHIND 100 OHM",
             "A Schmitt trigger: a slow edge at the end of a cable must cross once.  Its input stands 5 V with VIO off.  100 k holds "
             "the line low with no cable."),
        ]
    else:
        boxes = [
            ("why", "WHY A BUFFER IN THE I2C BUS",
             "The receiver has a supply of its own and may be plugged in at any time.  The TCA9511A joins it to the carrier's bus only "
             "when both sides are powered and idle; the cable's 3.3 V enables it."),
            ("part", "THE CABLE",
             "1 3.3 V (sensed only), 2 SDA, 3 SCL, 4 GND, 5 the pulse, 6 GND; 1 m at most.  The pull-ups on its side are not fitted: the "
             "receiver's board has them.  Bus %s: %s, %s." % (tag, sname(s_sda), sname(s_scl))),
        ]
    F.foot((fx, fy, fx + w, fy + h), boxes, size=TXT)


def build(S):
    assert U.RC3 == 11, "gen/sch_gnss.py draws netlist revision 11; older ones: this file at commit c9bd78d"
    U.begin(S, 700)
    F.head("GNSS timing receiver", "Two satellite front ends whose one-bit samplers run on the transmit clock, so that the moment each "
           "chirp leaves is known in the satellites' own time.")
    y = [27.94, 27.94 + FH + G2]
    xr = FX + WL + G2
    for L in (0, 1):
        lane(L, y[L])
        f9p(xr, y[L], X9 - xr, FH, "AB"[L])
    yb = y[1] + FH + G2
    hb, ws = 551.18 - yb, 195.58
    wa = 304.8
    antenna(0, FX, yb, wa, hb)
    antenna(1, FX + wa + G2, yb, wa, hb)
    xs = FX + 2 * (wa + G2)
    supply(xs, yb, X9 - xs, hb)
