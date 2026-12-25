"""The GNSS sheet: the on-pod GNSS timing receiver (docs/gnss_timing/FRONTEND.md, GATEWARE.md; docs/REVB.md).

Two lanes, each beside its transmit flip-flop (lane 0 by channel A, lane 1 by channel B):

    GNSS in (SMA) -> ESD, 33 pF -> SAW0 -> LNA1 -> SAW1 -> LNA2 -> 10 dB pi-pad -> SAW2 -> LNA3 -> SAW3 -> LNA4
        -> 33 pF -> sampler D (NB7V52M on the ADCLK944's Q1 / Q3: the transmit flip-flops' own edges)
    the transmit flip-flop's Q and Q-bar -> 330 ohm (on the signal sheet) -> 1 nF -> 0.3 pF to ground -> 1.8 k
        -> the sampler's D and D-bar: the injection, about -20 dB of the GNSS noise, tau about 130 ps (FRONTEND.md 1.5)
    sampler Q, Q-bar -> 49.9 ohm pull-ups, 100 nF -> the RX mux's GNSS port; its loopback port from the 20 ohm taps;
        its common port -> RXn on the connector (the GTP's own termination biases the mux: SEL low = loopback)

Shared: the LNAs' 2.8 V (LP5907-2.8 from +3V3, through a 50 mohm shunt the INA3221 U411 reads), the LNAs' PON from
S_GNSS_EN (an S line) into the LP5907's EN (the LNAs' PON pins tied to their supply), and the two ZED-F9Ps' connectors: each
one's PPS in through a 74LVC1G17 at VIO, its Qwiic I2C through a TCA4307.

The drawing (docs/SCHEMATIC_STYLE.md): each lane is one row, left to right, from its jack to RXn at the right, the two
lanes identical tiles from lane().  Every LNA's supply comes down from a +2V8_GNSS flag through its ferrite.  The
clock and the injection come up into the sampler from the left edge of its block, below the line; the loopback tap
comes in above it through the tap's own switch.  S_RX_SEL is one rail down the right of both lanes.  The shared
blocks stand in a column on the right: the LNAs' supply, then one tile per ZED-F9P from f9p().  Nothing on the sheet
is joined by a net name: every net carries its name once, on its wire (the names are the netlist's).

The chips' pins are found by NAME (NAMES below; the names are the data sheets', docs/research/REVB_PARTS.md).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sch_util as U
from sch_control import sname                  # (agent 16: J1's S line for a net, by the netlist revision drawn)
from sch_util import G, part, vpart, gnd, flag, W, J, note, title, series, down, up, hier
from parts import PARTS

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

Y_LANE = (165.1, 546.1)                        # each lane's RF line
X_JACK = 35.56
X_TRUNK = 0.0                                  # S_RX_SEL's rail down the right of both lanes (set by lane())
X_SHARED = 736.6                               # the shared column: the LNAs' supply, the two ZED-F9Ps
DX10 = 106.68                                  # (RC3 revision 10) each lane's row and the shared column move right by
                                               # this, for the splitter, the UBLOX jack and the antenna bias


# MIRROR: tools/kisch.py swaps a field's vertical justification as well as its horizontal one when a symbol is
# mirrored (mirror="y"), so a mirrored symbol's reference hangs BELOW its anchor and its value stands ABOVE its own.
# The anchors of the three mirrored symbols here (the jack, the tap switch, the TCA4307) allow for that.


def P(role, name):
    return NAMES[role][name]


def key(role):
    return NAMES[role]["key"]


def pn(role, name):
    """The pin number of a role's named pin (the first, where several pins share the name)."""
    return U.pin_named(key(role), P(role, name))


def pns(role, name):
    return U.pins_named(key(role), P(role, name))


def nm(x, y, net, size=1.0, right=False):
    """The net's name on its wire at (x, y), above it, running right from x (or ending at x)."""
    U.name(x, y, net, justify="right bottom" if right else "left bottom", size=size)


def ser(k, ref, xc, y, above=True, flip=False, fs=1.27, **kw):
    """A two-pin part lying on the row y: pin 1 on the left, or on the right when `flip` (the netlist's pin order
    is kept whichever way the signal runs).  Returns (left end, right end)."""
    if not flip:
        return series(k, xc, y, ref=ref, above=above, fsize=fs, **kw)
    ra, va = ((xc, y - 5.08), (xc, y - 3.81)) if above else ((xc, y + 3.81), (xc, y + 5.08))
    pl = part(k, ref, xc, y, rot=270, ref_at=ra, val_at=va, fsize=fs, justify="center", **kw)
    a, b = sorted(U._pins(pl), key=lambda q: q[0])
    return a, b


def dec(pin, rail, caps, dy=7.62, fs=1.27):
    """Decoupling at a supply pin that points up: a riser, the rail's flag on top, and each capacitor hanging from the
    riser's top to its own ground.  caps: (part key, reference, dx) with dx the capacitor's place right (+) or left
    (-) of the riser, all on one side."""
    x, y = pin
    yj = y - dy
    W((x, y), (x, yj), (x, yj - G))
    flag(rail, x, yj - G)
    xp = x
    for k, ref, dx in sorted(caps, key=lambda c: abs(c[2])):
        W((xp, yj), (x + dx, yj))
        xp = x + dx
        t, b = vpart(k, ref, x + dx, yj + 3.81, fsize=fs, text="right" if dx > 0 else "left")
        gnd(*b)
    if caps:
        J(x, yj)


def stage(L, k, xin, y, in_net):
    """One front-end stage on the line y from the node (xin, y): SAW k, its matching inductor, LNA k+1 with its
    supply: +2V8_GNSS down through the ferrite to VCC, 100 nF and 10 pF at the pin, PON tied to it.  Returns the
    LNA's output pin."""
    h = 7 + L
    n = lambda s: "G%d_%s" % (L, s)
    xs, xl_ = xin + 20.32, xin + 44.45
    xl = xin + 71.12
    # the SAW
    saw = part(key("SAW"), "FL%d%02d" % (h, k + 1), xs, y, ref_at=(xs - 7.62, y - 8.89), val_at=(xs - 7.62, y - 7.62))
    W((xin, y), saw.pin(pn("SAW", "IN")))
    nm(xin + 1.27, y, in_net)
    U.gnd_row([saw.pin(p) for p in pns("SAW", "GND")])
    # the matching inductor (FRONTEND.md 2.3)
    a, b = ser("L GNSS IN", "L%d%02d" % (h, k + 1), xl_, y)
    so = saw.pin(pn("SAW", "OUT"))
    W(so, a)
    nm(so[0] + 1.27, y, n("S%d" % k))
    # the LNA
    lna = part(key("LNA"), "U%d%02d" % (h, k + 2), xl, y, ref_at=(xl - 12.7, y - 6.35), val_at=(xl + 5.08, y + 6.35))
    ai, ao = lna.pin(pn("LNA", "IN")), lna.pin(pn("LNA", "OUT"))
    W(b, ai)
    nm(b[0] + 1.27, y, n("A%d" % k))
    U.gnd_row([lna.pin(p) for p in pns("LNA", "GND")])
    # its supply: the flag, the ferrite, the node (its own net, G?_V?), the two capacitors at the pin
    vcc = lna.pin(pn("LNA", "VCC"))
    yv, yp = y - 20.32, y - 12.7
    xv = vcc[0]
    W(vcc, (xv, yv))
    yc = yv - G - 3.81
    up("FB600", xv, yv, "+2V8_GNSS", ref="FB%d%02d" % (h, k + 1), ref_at=(xv - 3.81, yc - 1.27), val_at=(xv - 3.81, yc),
       justify="right", fsize=1.27)
    W((xv, yv), (xv + 11.43, yv), (xv + 24.13, yv))
    J(xv, yv)
    J(xv + 11.43, yv)
    nm(xv + 1.27, yv, n("V%d" % k))
    down("C 100nF", xv + 11.43, yv, ref="C%d%02d" % (h, 10 + 2 * k), fsize=1.27)
    down("C 10pF", xv + 24.13, yv, ref="C%d%02d" % (h, 11 + 2 * k), fsize=1.27)
    # PON, tied to the LNA's own supply (the BGA524N6's PON may not exceed VCC + 0.3 V): one link from PON, beside VCC
    # on the symbol's top, to the supply's riser; the power flag (the node is fed through a ferrite: ERC) on the riser
    pon = lna.pin(pn("LNA", "PON"))
    W(pon, (pon[0], yp), (vcc[0], yp))
    J(vcc[0], yp)
    W((vcc[0], yv - 0.0), (vcc[0] - 5.08, yv))
    U.pwr_flag(vcc[0] - 5.08, yv)
    return ao


def shields(L, x0, y):
    """The lane's two shield cans, mechanical parts: each frame and its six clips in a row on one ground bar."""
    h = 7 + L
    U.box(x0 - 7.62, y - 15.24, 154.94, 30.48)
    U.S.text(x0 - 5.08, y - 7.62, "Shield cans (mechanical, all on ground): two Harwin S03-15100300 frames, each held by six "
             "S0911-46R clips\n(JLCPCB places the clips; the cans clip on by hand).  Can 1: SAW0 to LNA2.  Can 2: the pad "
             "to LNA4.", size=1.27)
    pins = []
    x = x0
    for k in range(2):                                   # one can a compartment: the input half, the output half
        f = part(key("FRAME"), "SH%d%02d" % (h, k + 1), x + 3.81, y, value="GNSS %d can %s" % (L + 1, "in" if k == 0 else "out"),
                 fsize=1.0, ref_at=(x, y - 5.08), val_at=(x, y - 3.81))
        pins.append(f.pin(pn("FRAME", "GND")))
        x += 19.05
        for j in range(6):                               # its six clips
            c = part(key("CLIP"), "SH%d%d%d" % (h, k + 1, j + 1), x, y, fsize=1.0, ref_at=(x - 2.54, y - 2.54), hide_value=True)
            pins.append(c.pin(pn("CLIP", "GND")))
            x += 8.89
        x += 1.27
    U.gnd_row(pins)


def splitter(L, xe, y):
    """(RC3 revision 10, pod agent 24) lane L's input network from the ESD's node (xe, y) on the lane's row: the antenna
    bias choke's tap; a two-section lumped Wilkinson (sim/gnss_splitter.py: Cc at the common port, L1 - Cm - L2 - Co in
    each arm, R1 across the middle nodes, R2 across the outputs), its pod output on the row and its UBLOX output on a
    row below, through the 33 pF DC block to the UBLOX jack; and below that the diode-OR that powers the antenna
    (sim/gnss_bias.py): +3V3 -> TPS2553 (fixed on, 110-150 mA) -> ferrite -> one anode; the UBLOX jack's centre ->
    choke -> the other; the common cathode -> choke -> the antenna node.  No DC crosses the splitter: the pod's
    branch has C701, the UBLOX branch its DC block.  Returns the x where the pod's output leaves for C701."""
    h = 7 + L
    n = lambda s_: "G%d_%s" % (L, s_)
    side = "AB"[L]
    y2 = y + 30.48                                     # the UBLOX row
    xc, xcc, xs = xe + 7.62, xe + 15.24, xe + 22.86    # the bias tap, the common port's C, the split
    W((xe, y), (xs, y))
    J(xc, y)
    J(xcc, y)
    J(xs, y)
    down("C 1.5pF GJM", xcc, y, ref="C%d50" % h, fsize=1.27, text="right")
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
        down("C 1.6pF GJM", xm, yy, ref="C%d%02d" % (h, 51 + k), fsize=1.27, text="left")
        xo = xs + 40.64
        W(b2, (xo, yy), (xo + 5.08, yy))
        J(xo, yy)
        J(xo + 5.08, yy)
        down("C 0.7pF GJM", xo, yy, ref="C%d%02d" % (h, 53 + k), fsize=1.27, text="left")
    # R1 and R2 standing between the rows, each beside its node's shunt C
    for ref, key_, xr in (("R%d50" % h, "R 120", xs + 25.4), ("R%d51" % h, "R 270", xs + 45.72)):
        t, b = vpart(key_, ref, xr, (y + y2) / 2.0, fsize=1.27, text="right")
        W((xr, y), t)
        W(b, (xr, y2))
    nm(xs + 46.99, y, n("SP"))                          # the pod's output, on to C701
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
    down("ESD GNSS", xd2, y2, ref="D%d02" % h, fsize=1.27)
    jk = U.part_at_pin(key("JACK"), "J%d03" % h, pn("JACK", "SIG"), xjk, y2, value="UBLOX %s" % side,
                       ref_at=(xjk + 7.62, y2 - 6.35), val_at=(xjk + 7.62, y2 - 5.08))
    gnd(*jk.pin(pn("JACK", "GND")))
    U.S.text(xu + 5.08, y2 + 20.32, "UBLOX %s: GNSS 1160-1615 MHz to a\nreceiver (F9P %s, J9%02d).  Its antenna\n"
             "bias comes in here, up to 5 V." % (side, side, L + 1), size=1.0)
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
        down(pk, xc + 10.16 * (k + 1), y3, ref="C%d%d" % (h, r), fsize=1.27, text="right")
    # the receiver's side: the UBLOX choke hangs from the UBLOX node to the row ya; 100 nF, 100 pF, the 10 k bleed, then
    # the LM66100's VIN
    ya = y + 50.8
    t, b = vpart("L 39nH CHOKE", "L%d55" % h, xu, y2 + 5.08, fsize=1.27, text="right")
    W((xu, y2), t)
    W(b, (xu, ya))
    xin = xu - 40.64
    ur = U.part_at_pin("LM66100", "U%d51" % h, "1", xin, ya, mirror="y", ref_at=(xin - 41.91, ya + 3.81),
                       val_at=(xin - 41.91, ya + 6.35), justify="left")
    W(ur.pin("1"), (xu, ya))
    for k, (pk, rf) in enumerate((("C 100nF", "C%d63"), ("C 100pF", "C%d58"), ("R 10k", "R%d52"))):
        xx = xu - 10.16 * (k + 1)
        J(xx, ya)
        down(pk, xx, ya, ref=rf % h, fsize=1.27, text="right")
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
    down("C 1uF", xl - 5.08, y5, ref="C%d59" % h, fsize=1.27, text="left", drop=G + 5.08)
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
    down("C 10uF", xbk, y5, ref="C%d60" % h, fsize=1.27, text="right")
    down("C 100nF", xbk2, y5, ref="C%d61" % h, fsize=1.27, text="right")
    # BP's bleed: the LM66100's OUT-to-IN leakage (2.7 uA at 85 C) cannot hold BP up when the pod is off
    down("R 100k", xbl, y5, ref="R%d59" % h, fsize=1.27, text="right")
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
    down("R 210k", pin_ilim[0] + 2.54, pin_ilim[1], ref="R%d53" % h, fsize=1.27, text="left", drop=G)
    U.S.text(xl - 7.62, y5 + 33.02, "ANT %s's DC (sim/gnss_bias.py): the pod's +3V3 through the TPS2553 (fixed on, 110-150 "
             "mA) and U%d52, or, only while the pod's BP is down,\nthe receiver's bias from UBLOX %s through U%d51 (LM66100 ideal "
             "diodes; Q%d50 holds U%d51 off while BP is up, so no pod current reaches the receiver).\nU%d52's CE sits on the "
             "node's side of R%d56, so it blocks an external bias tee of up to 5 V on ANT %s.  No DC flows in the splitter: "
             "C%d01 and C%d55 block it.\nFAULT is open drain (low on a fault)."
             % (side, h, side, h, h, h, h, h, side, h, h), size=1.0)
    U.S.text(X_JACK - 10.16, y - 40.64, "ANT %s: the antenna, GNSS 1160-1615 MHz.  The pod powers it at about 3.2 V (3.0 V worst);\n"
             "the on-board splitter feeds the pod's L1 chain and UBLOX %s.\nFit a 50 ohm cap on UBLOX %s when nothing is on it."
             % (side, side, side), size=1.0)
    return xs + 45.72


def lane(L, y):
    """Lane L (0 or 1) on the line y: references h01... with h = 7 (lane 0) or 8 (lane 1); nets G<L>_... ."""
    global X_TRUNK
    h = 7 + L
    n = lambda s: "G%d_%s" % (L, s)
    ch = "AB"[L]
    title(20.32, y - 104.0, "GNSS lane %d (antenna %d, beside channel %s's flip-flop): L1 front end, sampler, RX mux"
          % (L, L + 1, ch), size=2.2)
    # --- the input: the jack, its ESD, the DC block -------------------------------------------------------------------
    j = part(key("JACK"), "J%d01" % h, X_JACK, y, mirror="y", value=("ANT %s" % "AB"[L]) if U.RC3 >= 10 else
             ("GNSS IN %d" % L) if U.RC3 >= 2 else "GNSS %d" % (L + 1),
             ref_at=(X_JACK - 5.08, y - 8.89), val_at=(X_JACK - 5.08, y - 3.81))       # (mirrored: see MIRROR)
    gnd(*j.pin(pn("JACK", "GND")))
    xj = j.pin(pn("JACK", "SIG"))[0]
    U.S.text(X_JACK - 10.16, y - 13.97, ("ANT %s" % "AB"[L]) if U.RC3 >= 10 else "GNSS %d IN" % (L + 1), size=1.8, bold=True)
    if U.RC3 < 10:
        U.S.text(X_JACK - 10.16, y + 24.13, "L1 from the antenna's splitter port.\nThe ZED-F9P powers the antenna\nthrough its "
                 "own port; DC stops\nat the 33 pF.", size=1.0)
    xe = xj + 12.7
    W((xj, y), (xe, y))
    nm(xj + 1.27, y, n("JACK"))
    J(xe, y)
    down("ESD GNSS" if U.RC3 >= 10 else "ESD", xe, y, ref="D%d01" % h, fsize=1.27, text="left" if U.RC3 >= 10 else "right")
    if U.RC3 >= 10:
        xin = splitter(L, xe, y)                       # the splitter, the UBLOX jack, the antenna's bias
        a, b = ser("C 33pF", "C%d01" % h, xin + 10.16, y)
        W((xin, y), a)
    else:
        a, b = ser("C 33pF", "C%d01" % h, xe + 12.7, y)
        W((xe, y), a)
    # --- four stages: SAW, matching L, LNA; the 10 dB pi-pad (thin film) after the second ----------------------------
    ao = stage(L, 0, b[0], y, n("N1"))
    ao = stage(L, 1, ao[0], y, n("O0"))
    x1 = ao[0] + 10.16
    W(ao, (x1, y))
    nm(ao[0] + 1.27, y, n("O1"))
    J(x1, y)
    down("R 95.3 TF", x1, y, ref="R%d01" % h, fsize=1.27, text="left")
    a, b = ser("R 75 TF", "R%d02" % h, x1 + 8.89, y)
    W((x1, y), a)
    x2 = b[0] + 5.08
    W(b, (x2, y))
    J(x2, y)
    down("R 95.3 TF", x2, y, ref="R%d03" % h, fsize=1.27)
    U.S.text(x1 - 2.54, y + 17.78, "10 dB pi-pad, thin film", size=1.0)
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
    if U.RC3 >= 2:
        # (RC3 revision 2, item 13) a series capacitor after the 1 k: D rests at the 1.88 V VT bias, and a 50 ohm
        # instrument on the jack drew about 1.8 mA through the 1 k and moved D by about 85 mV.  100 pF C0G: 1 ohm at L1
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
    rows = dict(injp=y + 22.86, injn=y + 45.72, ckp=y + 68.58, ckn=y + 81.28)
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
        down("C 0.3pF", xn, row, ref="C%d%02d" % (h, 27 + k), fsize=1.27)
        a, b = ser("C 1nF C0G", "C%d%02d" % (h, 25 + k), xn - 12.7, row)
        W(b, (xn, row))
        W((xh, row), a)
        nm(xh + 1.27, row, "INJ%d_%s" % (L, sfx))
        hier(xh, row, "INJ%d_%s" % (L, sfx), "input", 180)
    nm(xr_dn + 1.27, dn[1], n("DB"))
    # the clock: the ADCLK944's Q1 / Q3 (the signal sheet), 100 pF a leg
    for sfx, row, xr, pin_xy, net, k in (("P", rows["ckp"], xr_ck, ck, n("CK"), 0), ("N", rows["ckn"], xr_ckn, ckn, n("CKB"), 1)):
        a, b = ser("C 100pF", "C%d%02d" % (h, 23 + k), xr - 24.13, row)
        W(b, (xr, row), (xr, pin_xy[1]), pin_xy)
        nm(b[0] + 1.27, row, net)
        W((xh, row), a)
        nm(xh + 1.27, row, "CLK_S%d_%s" % (L, sfx))
        hier(xh, row, "CLK_S%d_%s" % (L, sfx), "input", 180)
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
    down("C 100nF", xc22, yv, ref="C%d22" % h, text="left", drop=0, fsize=1.27)
    down("R 150", xa, yv, ref="R%d11" % h, fsize=1.27)
    ref10, top10 = up("R 49.9", xr10, yv, "+2V5_CML", ref="R%d10" % h, text="left", fsize=1.27)
    U.S.nc(*ff.pin("16"))                  # VTR-bar open: R-bar's internal 50 ohm carries no current
    # (pod power helper, 2026-11-26, P26) decoupling within 1 mm of the VT bias resistor's rail pin (R?10), on B.Cu
    # under it (gen/decap_plan.PH_SITES).  RC2 keeps only C737 at R710: C736/C738 (R716), C739 (R715), C837 (R810) and
    # C839 (R816) found no spot clear of every other net's copper, and are RC3 candidates (docs/LAYOUT.md)
    if h == 7 or U.RC3 >= 2:              # (RC3: C837 at R810 too)
        W(top10, (top10[0] + 10.16, top10[1]))
        down("C 100nF", top10[0] + 10.16, top10[1], ref="C%d37" % h, drop=0, fsize=1.27,
             text="left" if U.RC3 >= 2 else "right")
        if U.RC3 >= 2:                    # (RC3) its 100 pF beside it, hung lower: R-bar's 1 k lies on this row
            J(top10[0] + 10.16, top10[1])
            W((top10[0] + 10.16, top10[1]), (top10[0] + 17.78, top10[1]))
            down("C 100pF", top10[0] + 17.78, top10[1], ref="C%d38" % h, drop=7.62, fsize=1.27)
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
    if U.RC3 < 2:
        J(xq1, y)
    nm(q[0] + 1.27, y, n("Q"))
    if U.RC3 >= 2:
        # (RC3 revision 2, item 3) a 100 nF at each pull-up's rail end: C?36 at R?15 (Q), C?39 at R?16 (Q-bar); the
        # 100 pF C?38 joins C?37 at R?10, the VT bias (P26: 100 pF and 100 nF at the bias resistor's rail pin).  RC2
        # had sites for C736-C739 on lane 0 and C837, C839 on lane 1 only; RC3 places them first, so both lanes carry
        # the same four (C836 and C838 added for that).  R?15 stands one step left of RC2.1's place, for C?36's room
        xq1r = xq1 - 7.62
        J(xq1r, y)
        t15, b15 = vpart("R 49.9 TF", "R%d15" % h, xq1r, y - G - 3.81, text="right", fsize=1.27)
        W(b15, (xq1r, y))
        U.decouple(*t15, ["C 100nF"], ["C%d36" % h], "+2V5_CML", side=+1, dy=7.62, pitch=10.16, fsize=1.27)
        t16, b16 = vpart("R 49.9 TF", "R%d16" % h, xq2, y - G - 3.81, text="right", fsize=1.27)
        W(b16, (xq2, qn[1]))                                                                     # its wire crosses Q's
        U.decouple(*t16, ["C 100nF"], ["C%d39" % h], "+2V5_CML", side=+1, dy=7.62, pitch=7.62, fsize=1.27)
    else:
        up("R 49.9 TF", xq1, y, "+2V5_CML", ref="R%d15" % h, fsize=1.27)
        up("R 49.9 TF", xq2, qn[1], "+2V5_CML", ref="R%d16" % h, rise=G + qn[1] - y, fsize=1.27)       # its wire crosses Q's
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
    xo = xm + 13.97 + 17.78
    for role, net in (("COM_P", "RX%d_N" % L), ("COM_N", "RX%d_P" % L)):
        p_ = mux.pin(pn("MUX", role))
        W(p_, (xo, p_[1]))
        nm(p_[0] + 1.27, p_[1], net)
        hier(xo, p_[1], net, "output", 0)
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
        nm(xi + 1.27, p_[1], net)
        hier(xi, p_[1], net, "input", 180)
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
    down("R 49.9", cp[0] + 24.13, cp[1], ref="R%d21" % h, fsize=1.27)
    W(cn, (cn[0] + 11.43, cn[1]))
    nm(cn[0] + 1.27, cn[1], n("LDUM_P"))
    down("R 49.9", cn[0] + 11.43, cn[1], ref="R%d20" % h, fsize=1.27)
    # (RC3 revision 2, item 4; DECISIONS A5) the tap's switch, and its capacitor, on +3V3_RF: its level term then
    # moves with the rail the detectors read, not with the digital +3V3
    dec(sw.pin(pn("MUX", "VDD")), "+3V3_RF" if U.RC3 >= 2 else "+3V3", [("C 100nF", "C%d35" % h, 12.7)])
    sel2 = sw.pin(pn("MUX", "SEL"))
    U.gnd_row([sw.pin(pn("MUX", "OEN"))] + [sw.pin(p_) for p_ in pns("MUX", "GND")], away_from=sel2[0])
    # --- S_RX_SEL: from both switches out to the rail down the right of both lanes (build() draws the rail) ----------
    X_TRUNK = xo + 20.32
    sel = mux.pin(pn("MUX", "SEL"))
    ys1, ys2 = y + 27.94, sel2[1] + 7.62
    W(sel, (sel[0], ys1), (X_TRUNK, ys1))
    W(sel2, (sel2[0], ys2), (X_TRUNK, ys2))
    U.S.text(sel2[0] + 2.54, ys2 - 1.27, "S_RX_SEL low: the tap to the loop line; high (flight): to the dummies", size=1.0)
    U.S.text(sel[0] + 2.54, ys1 - 1.27, "S_RX_SEL low: loopback (B); high: the sampler (C)", size=1.0)
    # --- the cans, the notes ------------------------------------------------------------------------------------------
    note(xd2 - 92.0, y - 62.0, "Test access (TELEMETRY.md item 9): the sampler's D input, behind 1 k, to an SMT MMCX above "
         "the line (a bench test point; Prompt 45: no U.FL).", cols=60, size=1.27)
    shields(L, 43.18 + (DX10 + 76.2 if U.RC3 >= 10 else 0.0), y + 50.8)
    note(150.0, y - 92.0, "Front end (FRONTEND.md 2.3).  SAFFB1G56AC0F0A: Murata SAW filter, 1559-1606 MHz, four a lane.  "
         "BGA524N6: Infineon GNSS low-noise amplifier, 19.6 dB, 0.55 dB NF, four a lane.  73 dB in all, with the 10 dB "
         "pad between the second and third LNA (set for a 28 dB antenna; 17 dB for 35 dB).  At the sampler: -9.8 dBm of "
         "noise, sigma 72 mV.  Shield compartment 1: SAW0 to LNA2; compartment 2: the pad to LNA4.  Each LNA's PON is "
         "tied to its own supply: S_GNSS_EN switches the LP5907.  ESD 0.05 pF at the jack.", cols=66, size=1.27)
    note(xh - 95.0, y + 26.0, "Sampler (FRONTEND.md 2.4, I4-I7).  NB7V52M: 12 Gb/s D flip-flop, clocked by the transmit "
         "flip-flops' own edges (ADCLK944 Q1 for lane 0, Q3 for lane 1), D from LNA4, D-bar at AC ground; the "
         "flip-flops' bias (49.9 over 150 ohm, 1.88 V); R-bar high; Q and Q-bar through 49.9 ohm pull-ups (the GTP's "
         "50 ohm AC load gives 200 mV a leg) and 100 nF.", cols=56, size=1.27)
    note(xh - 95.0, y + 60.0, "Injection (FRONTEND.md 1.5): Q and Q-bar of the transmit flip-flop through 330 ohm at its Q "
         "node (the signal sheet), 1 nF, 0.3 pF to ground (tau about 130 ps with 330 || 1.8 k and the pads) and 1.8 k "
         "into D (25 ohm: the LNA's 50 || the termination) and D-bar (50 ohm): about 7.5 mV against the noise's 72 mV "
         "sigma, -20 dB; DNP the two 1.8 k to remove it.", cols=56, size=1.27)
    note(xff + 20.0, y + 45.0, "RX mux.  HD3SS3212: TI two-channel differential 2:1 switch, one a lane, its second channel "
         "unused.  S_RX_SEL low (the pod's 10 k pull-down: today's bitstreams) connects A to B, the 20 ohm loopback tap; "
         "high, A to C, the sampler.  Its common port is DC-coupled to the GTP, whose termination biases it (inside the "
         "switch's 0-2 V); both inputs are AC-coupled.  The tap's own switch (P28, a second HD3SS3212 under the "
         "flip-flop's balun, same S_RX_SEL): low, the tap to the loop line; high (flight), the tap to 49.9 ohm a leg, "
         "so the idle loop line is no open stub on the flip-flop's Q node.  Both pairs are swapped P for N on purpose "
         "(the board's pin order): the GTP's RXPOLARITY inverts the lane back.", cols=66, size=1.27)
    return ys1, ys2


def supply(x0, y):
    """The LNAs' 2.8 V, left to right: +3V3, the LP5907-2.8, the 50 mohm shunt (ISNS_GNSS before it, to the INA3221 on
    the control sheet), +2V8_GNSS.  S_GNSS_EN comes in under it to the regulator's EN."""
    title(x0 - 5.08, y - 30.0, "GNSS: the LNAs' supply and its enable", size=2.2)
    xu = x0 + 76.2
    ldo = part(key("LDO"), "U901", xu, y, val_at=(xu + 2.54, y + 6.35))
    vin, en, vout = ldo.pin(pn("LDO", "VIN")), ldo.pin(pn("LDO", "EN")), ldo.pin(pn("LDO", "VOUT"))
    for nc_ in NAMES["LDO"]["NC"]:
        U.S.nc(*ldo.pin(U.pin_named(key("LDO"), nc_)))
    gnd(*ldo.pin(pn("LDO", "GND")))
    # in: +3V3 and its 1 uF
    xi = xu - 30.48
    W((xi, vin[1] - 5.08), (xi, vin[1]), vin)
    flag("+3V3", xi, vin[1] - 5.08)
    J(xi, vin[1])
    down("C 1uF", xi, vin[1], ref="C901", fsize=1.27)
    # out: 1 uF, ISNS_GNSS up and out, the shunt (its pin 1 on the +2V8_GNSS side), 1 uF, the rail's flags
    x1, x2 = vout[0] + 17.78, vout[0] + 30.48
    W(vout, (x1, vout[1]), (x2, vout[1]))
    J(x1, vout[1])
    J(x2, vout[1])
    down("C 1uF", x1, vout[1], ref="C902", fsize=1.27)
    yi = vout[1] - 15.24
    xe = x2 + 43.18
    W((x2, vout[1]), (x2, yi), (xe + 27.94, yi))
    nm(x2 + 1.27, yi, "ISNS_GNSS", size=1.27)
    hier(xe + 27.94, yi, "ISNS_GNSS", "output", 0)
    a, b = ser("R 0.05 SNS", "R901", x2 + 12.7, vout[1], flip=True, fs=1.27)
    W((x2, vout[1]), a)
    x3 = b[0] + 10.16
    W(b, (x3, vout[1]), (x3 + 12.7, vout[1]))
    W((x3 + 12.7, vout[1]), (xe, vout[1]), (xe, vout[1] - 5.08))
    J(x3, vout[1])
    down("C 1uF", x3, vout[1], ref="C903", fsize=1.27)
    U.pwr_flag(x3 + 12.7, vout[1])
    flag("+2V8_GNSS", xe, vout[1] - 5.08)
    U.S.text(x2 + 3.81, vout[1] + 8.89, "50 mohm: 1 mA LSB\nat U411, channel 3", size=1.0)
    # the enable: S_GNSS_EN through 2.2 k, 10 k to ground, into EN
    ye = y + 22.86
    xk = en[0] - 6.35
    xn = xi - 5.08
    a, b = ser("R 2.2k", "R902", xn - 15.24, ye, fs=1.27)
    xh = a[0] - 20.32
    W((xh, ye), a)
    nm(xh + 1.27, ye, "S_GNSS_EN", size=1.27)
    hier(xh, ye, "S_GNSS_EN", "input", 180)
    W(b, (xn, ye), (xk, ye), (xk, en[1]), en)
    J(xn, ye)
    nm(xn + 1.27, ye, "GNSS_LDO_EN", size=1.27)
    down("R 10k", xn, ye, ref="R903", fsize=1.27, text="left")
    note(x0 + 215.0, y - 25.0, "+2V8_GNSS.  LP5907-2.8: TI 250 mA low-noise LDO, 2.8 V.  It feeds the eight BGA524N6s "
         "(2.6-5 mA each, 40 mA at most; 2.8 V is their characterised point) from +3V3, through the 50 mohm shunt "
         "U411's channel 3 reads (1 mA LSB).  S_GNSS_EN (%s): high = the LNAs on (FRONTEND.md I3), by the LP5907's EN "
         "through 2.2 k (should VIO rise before +3V3), 10 k to ground (the pod's pull-down: a carrier that does not "
         "drive %s leaves them off); each LNA's PON is tied to its supply, since the BGA524N6's PON may not exceed "
         "VCC + 0.3 V, VCC off included.  On in about 0.3 ms." % (sname("S_GNSS_EN"), sname("S_GNSS_EN")), cols=66, size=1.27)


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


def f9p(x0, y0, tag):
    """One ZED-F9P's JST GH-6 (J901 F9P A, J902 F9P B), left to right from the connector.  Its four lines fan out
    into four rows: QWIIC_3V3 (sense only: the bus buffer's enable), SDA and SCL through a TCA4307 hot-swap buffer at
    VIO to the carrier's S lines (docs/research/STORAGE_AND_F9P_LINK.md 3), and TIMEPULSE through 100 ohm and a
    74LVC1G17 at VIO, 22 ohm, onto its S line.  ESD at every pin of the cable."""
    r = F9P[tag]
    v3, sda_c, scl_c = "F9P%s_3V3" % tag, "F9P%s_SDA_C" % tag, "F9P%s_SCL_C" % tag
    en, rdy, s_sda, s_scl = "F9P%s_EN" % tag, "F9P%s_READY" % tag, "S_F9P%s_SDA" % tag, "S_F9P%s_SCL" % tag
    pps_in, pps_buf, pps_out, s_pps = r["pps"]
    title(x0 - 10.16, y0 - 62.0, "ZED-F9P %s: its PPS onto %s, its Qwiic I2C onto the carrier's bus %s" % (tag, sname(r["pps"][3]), tag), size=2.2)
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
    down("ESD", xe, ya, ref=r["d3v3"], fsize=1.27)
    a, b = ser("R 10k", r["ren"], x0 + 45.72, ya, fs=1.27)
    W((xe, ya), a)
    xn = x0 + 58.42
    xen = xu + 20.32
    pen = u.pin("1")
    W(b, (xn, ya), (xen, ya), (xen, pen[1]), pen)
    J(xn, ya)
    nm(xn + 1.27, ya, en)
    down("R 100k", xn, ya, ref=r["rend"], fsize=1.27)
    # --- row B: SDA: ESD, the cable-side pull-up (DNP: the SparkFun board's own pull-ups and the F9P's do it) ---------
    xf = xc + 10.16
    W(pd, (xf, pd[1]), (xf, yb))
    xe = x0 + 45.72
    xp = x0 + 66.04
    W((xf, yb), (xe, yb), (xp, yb), u.pin("7"))
    nm(xf + 1.27, yb, sda_c)
    J(xe, yb)
    J(xp, yb)
    down("ESD", xe, yb, ref=r["dsda"], fsize=1.27)
    up("R 4.7k", xp, yb, "VIO", ref=r["rsda_c"], dnp=True, fsize=1.27)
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
    down("ESD", xe, yc, ref=r["dscl"], fsize=1.27)
    up("R 4.7k", xp, yc, "VIO", ref=r["rscl_c"], dnp=True, fsize=1.27)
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
    up("R 4.7k", xq1, pi_sda[1], "VIO", ref=r["rsda"], fsize=1.27)
    nm(xq2 + 1.27, pi_sda[1], s_sda)
    hier(xout, pi_sda[1], s_sda, "bidirectional", 0)
    W(pi_scl, (xq2, pi_scl[1]), (xout, pi_scl[1]))
    J(xq2, pi_scl[1])
    up("R 4.7k", xq2, pi_scl[1], "VIO", ref=r["rscl"], rise=G + pi_scl[1] - pi_sda[1], fsize=1.27)    # its wire crosses SDA's
    nm(xq2 + 1.27, pi_scl[1], s_scl)
    hier(xout, pi_scl[1], s_scl, "bidirectional", 0)
    # --- row D: TIMEPULSE (3.3 V CMOS, rising on the GPS second): ESD, 100 ohm, 100 k down, the Schmitt buffer at VIO,
    # 22 ohm onto the S line
    W(pp, (x3, pp[1]), (x3, yd))
    xe = x0 + 30.48
    W((x3, yd), (xe, yd))
    nm(x3 + 1.27, yd, pps_in)
    J(xe, yd)
    down("ESD", xe, yd, ref=r["dpps"], fsize=1.27)
    a, b = ser("R 100", r["rpps"], x0 + 45.72, yd, fs=1.27)
    W((xe, yd), a)
    xn = x0 + 58.42
    xb = x0 + 86.36
    buf = U.part_at_pin("LVC1G17", r["ub"], "2", xb - 12.7, yd, val_at=(xb + 1.27, yd + 7.62), ref_at=(xb + 1.27, yd - 7.62))
    W(b, (xn, yd), buf.pin("2"))
    J(xn, yd)
    nm(xn + 1.27, yd, pps_buf)
    down("R 100k", xn, yd, ref=r["rppsd"], fsize=1.27)
    U.S.nc(*buf.pin("1"))
    gnd(*buf.pin("3"))
    dec(buf.pin("5"), "VIO", [("C 100nF", r["cb"], -12.7)], fs=1.27)
    po = buf.pin("4")
    a, b = ser("R 22", r["rout"], po[0] + 16.51, yd, fs=1.27)
    W(po, a)
    nm(po[0] + 1.27, yd, pps_out)
    W(b, (xout, yd))
    nm(xout - 1.27, yd, s_pps, right=True)
    hier(xout, yd, s_pps, "output", 0)


def build(S):
    U.begin(S, 700)
    U.S.text(20, 20, "GNSS timing receiver: two L1 front ends, their samplers on the transmit clock, the RX muxes",
             size=3.0, bold=True)
    sel = [lane(L, Y_LANE[L]) for L in (0, 1)]
    # S_RX_SEL: one rail down the right of both lanes, from the top switch to the bottom mux; it comes in at
    # the foot, where its 10 k pull-down stands (loopback by default)
    ys = sorted(y for pair in sel for y in pair)
    W((X_TRUNK, ys[0]), (X_TRUNK, ys[-1]))
    for y in ys[1:-1]:
        J(X_TRUNK, y)
    xr = X_TRUNK + 12.7
    xh = xr + 27.94
    W((X_TRUNK, ys[-1]), (xr, ys[-1]), (xh, ys[-1]))
    J(xr, ys[-1])
    down("R 10k", xr, ys[-1], ref="R907", fsize=1.27)
    nm(xr + 2.54, ys[-1], "S_RX_SEL", size=1.27)
    hier(xh, ys[-1], "S_RX_SEL", "input", 0)
    U.S.text(xr + 8.89, ys[-1] + 10.16, "S_RX_SEL (%s): 10 k to ground,\nloopback by default" % sname("S_RX_SEL"), size=1.0)
    # the shared column
    global X_SHARED
    if U.RC3 >= 10:
        X_SHARED = 736.6 + DX10
    supply(X_SHARED, 78.74)
    f9p(X_SHARED, 259.08, "A")
    f9p(X_SHARED, 472.44, "B")
    note(X_SHARED + 215.0, 200.0, "The ZED-F9Ps (J901 F9P A, J902 F9P B), JST GH-6: QWIIC_3V3 1 (sense only: the buffer's "
         "enable), SDA 2, SCL 3, GND 4, TIMEPULSE 5, GND 6; a Qwiic JST-SH 4 at the F9P's end plus a wire from the "
         "SparkFun board's PPS pin, each signal twisted with a ground, 1 m at most.  Both F9Ps stay at 0x42, one bus "
         "each, 100 kHz: the Brain-1's PL I2C masters drive %s open drain (both directions on SDA, so no "
         "one-way buffer).  Bus A is on %s (SDA) and %s (SCL), bus B on %s and %s." % (
             "/".join(sorted((sname(n_) for n_ in ("S_F9PA_SDA", "S_F9PA_SCL", "S_F9PB_SDA", "S_F9PB_SCL")),
                             key=lambda s_: int(s_[1:]))),
             sname("S_F9PA_SDA"), sname("S_F9PA_SCL"), sname("S_F9PB_SDA"), sname("S_F9PB_SCL")), cols=66, size=1.27)
    note(X_SHARED + 215.0, 245.0, "TCA4307, ordered as TCA9511ADGKR (the same pins, without its stuck-bus recovery): TI hot-swappable I2C bus buffer at VIO: IN to the S "
         "lines, OUT to the cable, enabled by the cable's 3.3 V through 10 k / 100 k, so it "
         "joins the bus only while that F9P is powered; 4.7 k up to VIO on the S lines, 4.7 k DNP on the cable side "
         "(the SparkFun board's own pull-ups and the F9P's do it).  The READY pins are pulled up and not taken to the "
         "carrier (S17 stays free).", cols=66, size=1.27)
    note(X_SHARED + 215.0, 290.0, "74LVC1G17: Schmitt-trigger buffer, at VIO.  The ZED-F9P's TIMEPULSE (3.3 V CMOS, rising "
         "on the GPS second, 30 ns rms): ESD, 100 ohm, 100 k down, the buffer, 22 ohm onto %s (F9P A, FRONTEND.md I8) "
         "or %s (F9P B); the GPSDO's PPS stays on PPS IN and %s.  The 74LVC1G17's input tolerates 5 V with VIO off; "
         "its output is high impedance until VIO is up.  The F9Ps' UARTs belong to the autopilot (UART1) and the RTK "
         "yaw link (UART2)." % (sname("S_PPS_F9P"), sname("S_PPS_F9PB"), sname("S_PPS")), cols=66, size=1.27)
