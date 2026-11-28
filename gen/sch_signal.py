"""The signal sheet (A1): the reference input and the PLL across the middle, the clock fanout, and the two
channels, A above and B below, each from its transceiver lane to its SMA:

    TX lane -> AC coupling -> NB7V52M flip-flop (clocked at 3.75 GHz) -> balun -> filter -> printed stubs
            -> detector tap -> PE43711 attenuator -> (optional amplifier) -> 10 dB pad -> ESD -> SMA
                               flip-flop outputs -> 22 ohm taps -> the lane's receiver (loopback)

References: the clock 1xx, channel A 2xx, channel B 3xx (the two channels are drawn by one function and differ
only in their names and hundreds).  Values chosen by a calculation come from build/budget.json,
build/filter_design.json and build/pll_loop.json through gen/levels.py.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import sch_util as U
from sch_util import G, part, hpart, vpart, gnd, flag, W, J, label, note, title, box, series, down, up, chain, pin_to
import levels as LV

Y_A, Y_CLK, Y_B = 101.6, 289.56, 424.18       # channel A's RF line, the clock row, channel B's RF line


def hier(S, x, y, name, shape, rot):
    S.hlabel(x, y, name, shape=shape, rot=rot)


def tap_up(x, y0, net):
    """The loopback tap standing on a line at (x, y0): 20 ohm (sim/bias_lb.py: 1.26 x the receiver's minimum at
    10 MHz), 100 nF, then the LOOP?_T hierarchical label on top (rev B: to the RX mux on the GNSS sheet; P28 option Y,
    2026-11-26: through the tap's own switch there, which puts a 49.9 ohm dummy on the tap in flight)."""
    vpart("R 20", U.nref("R"), x, y0 - G - 3.81, text="right", fsize=1.0)
    W((x, y0), (x, y0 - G))
    vpart("C 100nF", U.nref("C"), x, y0 - 2 * G - 7.62 - 3.81, text="right", fsize=1.0)
    W((x, y0 - G - 7.62), (x, y0 - 2 * G - 7.62))
    W((x, y0 - 2 * G - 15.24), (x, y0 - 3 * G - 15.24))
    U.S.hlabel(x, y0 - 3 * G - 15.24, net, shape="output", rot=90)


def feed(x, y0, d, refs, cap=None):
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
    if d < 0:
        flag("+2V5_CML", x, ye)
    else:
        W((x, ye), (x - 2.54, ye))
        flag("+2V5_CML", x - 2.54, ye)
    if cap:
        J(x - 5.08, yy)
        W((x - 5.08, yy), (x - 17.78, yy))
        down("C 100nF", x - 17.78, yy, ref=cap, text="left")


def pulldown_h(x, y, side):
    """An LVPECL output's DC path drawn sideways off a vertical wire: 100 ohm lying to one side (+1 right,
    -1 left), its far end to ground."""
    J(x, y)
    a, b = series("R 100", x + side * 6.35, y, above=True)
    near, far = (a, b) if side > 0 else (b, a)
    W((x, y), near)
    gnd(*far)


def channel(S, ch, y, base):
    """One channel, its RF line on row y (the flip-flop's Q row continues through the balun into it).
    ch: "A" (lane 0) or "B" (lane 1).  Returns where its two clock legs end; fanout() draws the runs."""
    lane = {"A": "0", "B": "1"}[ch]
    h = base // 100
    U.block(base)
    title(20, y - 55, "Channel %s: transceiver lane %s, retimed, filtered, levelled, to OUT %s" % (ch, lane, ch), size=2.5)
    xff, yf = 250.0, y + 5.08
    ff = U.part("NB7V52M", "U%d01" % h, xff, yf)
    # --- data in: TXn from the connector sheet, AC-coupled (the SYZYGY spec: the pod couples).  The upper leg rides a
    # row higher so each capacitor's name sits clear of the other leg.  The lane's P and N are swapped here (2026-11-26,
    # pod fix agent 3, coordinator's approval): TXn_P goes to D-bar, TXn_N to D, so the pair runs coupled from J1 (P west
    # of N) to its DC blocks (C?01 east of C?02) with no crossing; the GTP's TXPOLARITY = 1 (gateware/rtl/dctx_top.v)
    # inverts it back, so the pattern at the jack is unchanged.
    (dpx, dpy), (dnx, dny) = ff.pin("2"), ff.pin("3")
    xl, xc = xff - 50.8, xff - 33.02
    yr = dpy - 5.08
    a, b = series("C 100nF", xc, yr, above=True)
    W((xl, yr), a)
    W(b, (xff - 22.86, yr), (xff - 22.86, dpy), (dpx, dpy))
    hier(S, xl, yr, "TX%s_N" % lane, "input", 180)
    a, b = series("C 100nF", xc, dny, above=True)
    W((xl, dny), a)
    W(b, (dnx, dny))
    hier(S, xl, dny, "TX%s_P" % lane, "input", 180)
    # --- the 3.75 GHz clock in: 100 pF C0G on each leg; the N leg rides a row lower.  The legs come from the fanout
    # (fanout() draws them): channel A's from below, P outermost; channel B's from above, N outermost.
    (cpx, cpy), (cnx, cny) = ff.pin("6"), ff.pin("7")
    a_p, b_p = series("C 100pF", xff - 30.48, cpy, above=False)
    W(b_p, (cpx, cpy))
    yn = cny + 5.08
    a_n, b_n = series("C 100pF", xff - 40.64, yn, above=True)
    W(b_n, (xff - 22.86, yn), (xff - 22.86, cny), (cnx, cny))
    xP, xN = (xff - 58.42, xff - 55.88) if ch == "A" else (xff - 71.12, xff - 73.66)
    W((xP, cpy), a_p)
    W((xN, yn), a_n)
    ends = {"P": (xP, cpy), "N": (xN, yn)}
    # (2026-11-26, S3's PDN rule, SIMULATION_PLAN.md section 5: the 100 pF and 100 nF within 1 mm of pin 12, and a 1 uF
    # X7R beside them; its reference is explicit, so the sheet's numbering does not move)
    U.decouple(*ff.pin("12"), ["C 100pF", "C 100nF", "C 1uF X7R"], [U.nref("C"), U.nref("C"), "C%d98" % h], "+2V5_CML")
    # --- the termination bias: VTD, VTD-bar, VTCLK, VTCLK-bar, VTR and R on one bar; 49.9 ohm over 150 ohm from
    # +2V5_CML, 1.88 V, 100 nF.  Stiff (37 ohm): six inputs' worst-case bias currents (+-250 uA each) move it 0.06 V.
    vt_pins = ["1", "4", "5", "8", "13", "14"]
    by = yf + 15.24
    xs = []
    for pn in vt_pins:
        px, py = ff.pin(pn)
        W((px, py), (px, by))
        xs.append(px)
    U.line(by, xs)
    for x in xs[:-1]:
        J(x, by)
    x1 = xs[0]
    ynode = yf + 30.48
    W((x1, by), (x1, ynode))
    J(x1, yf + 22.86)
    W((x1, yf + 22.86), (x1 + 5.08, yf + 22.86))
    down("C 100nF", x1 + 5.08, yf + 22.86, text="right", drop=0)
    J(x1, ynode)
    W((x1, ynode), (x1 - 5.08, ynode))
    up("R 49.9", x1 - 5.08, ynode, "+2V5_CML", text="left")
    down("R 150", x1, ynode, text="left")
    S.nc(*ff.pin("16"))                  # VTR-bar open: R-bar's internal 50 ohm carries no current
    # (pod power helper, 2026-11-26, P26: the VT bias resistor's rail pin, 100 pF and 100 nF within 1 mm, placed under it
    # by gen/decap_plan.vt_bias; drawn left of the bias with explicit references, so nothing else on the sheet moves)
    if h == 2:                           # (pod power helper, 2026-11-27) no C380: no spot at R301 clear of HEAT1_I's run
        U.series_net("C 100pF", "C%d80" % h, x1 - 5.08 - 27.94, ynode + 5.08, "+2V5_CML", "GND")
    U.series_net("C 100nF", "C%d81" % h, x1 - 5.08 - 17.78, ynode + 5.08, "+2V5_CML", "GND")
    for pin in ("9", "EP"):
        gnd(*ff.pin(pin))
    # --- the enable: R-bar pulled to +2V5_CML by 1 k (run), pulled to 1.36 V through 1.2 k when the AND of the
    # FPGA's TX_EN and the pMCU's FF_EN_x is low (reset); 545 ohm: R-bar's worst-case input current moves it 0.14 V
    rbx, rby = ff.pin("15")
    ypu, yg = yf + 22.86, yf + 60.96        # the gate below the Q-bar loop (yf + 40.64)
    W((rbx, rby), (rbx, yg))
    J(rbx, ypu)
    a, b = series("R 1k", rbx + 7.62, ypu, above=True)
    W((rbx, ypu), a)
    W(b, (b[0] + 2.54, ypu))
    flag("+2V5_CML", b[0] + 2.54, ypu)
    gate = U.part_at_pin("LVC1G08", "U%d02" % h, "4", xff + 27.94, yg, mirror="y")
    a, b = series("R 1.2k", (rbx + xff + 27.94) / 2, yg, above=False)
    W((rbx, yg), a)
    W(b, gate.pin("4"))
    for pin, net in (("1", "TX_EN_3V3"), ("2", "FF_EN_%s" % ch)):
        px, py = gate.pin(pin)
        W((px, py), (px + 7.62, py))
        hier(S, px + 7.62, py, net, "input", 0)
    flag("+2V5_CML", *gate.pin("5"))
    gnd(*gate.pin("3"))
    note(xff + 66, yg - 6, "OUT %s is silent unless BOTH the FPGA's TX_EN and the pMCU's FF_EN_%s are high: the gate's "
         "output low pulls R-bar to 1.36 V through 1.2 k against 1 k (R sits at the 1.88 V bias: reset, Q low); high, "
         "R-bar goes to 2.5 V (run).  VTR-bar is open, so the bias carries no reset current.  TX_EN is pulled down on the "
         "pod: a Brain-1 that is off or configuring leaves OUT %s silent." % (ch, ch, ch), cols=44)
    # --- the outputs.  Q runs straight on along the RF row through its 1 nF to the balun, its choke to +2V5_CML and its
    # loopback tap (22 ohm, 100 nF, to RXn_P) standing above.  Q-bar dips into a loop below, its choke and tap
    # standing inside the loop, and comes back up into the balun's other input.
    (qx, qy), (nqx, nqy) = ff.pin("11"), ff.pin("10")
    bal = U.part_at_pin("ETC1-1-13", "T%d01" % h, "3", xff + 60.96, qy)
    yu = yf + 40.64                  # deep enough for Q-bar's three-stage feed to stand up inside the loop
    W((qx, qy), (xff + 30.48, qy))
    J(xff + 30.48, qy)
    feed(xff + 30.48, qy, -1, ["L%d86" % h, "L%d87" % h, "R%d87" % h, "L%d88" % h, "R%d88" % h], cap="C%d86" % h)
    W((xff + 30.48, qy), (xff + 40.64, qy))
    J(xff + 40.64, qy)
    tap_up(xff + 40.64, qy, "LOOP%s_T_P" % lane)      # P28 (option Y): to the tap's own switch (GNSS sheet)
    a, b = series("C 10nF C0G", xff + 53.34, qy, above=True)
    W((xff + 40.64, qy), a)
    W(b, bal.pin("3"))
    W((nqx, nqy), (xff + 25.4, nqy), (xff + 25.4, yu), (xff + 35.56, yu))
    J(xff + 35.56, yu)
    feed(xff + 35.56, yu, -1, ["L%d89" % h, "L%d90" % h, "R%d90" % h, "L%d91" % h, "R%d91" % h])
    W((xff + 35.56, yu), (xff + 45.72, yu))
    J(xff + 45.72, yu)
    tap_up(xff + 45.72, yu, "LOOP%s_T_N" % lane)
    # the GNSS sampler's injection (the GNSS sheet; FRONTEND.md 1.5): 330 ohm at each output node, labelled across
    label(xff + 30.48, qy, "FFQ_%s" % ch)
    label(xff + 35.56, yu, "FFQB_%s" % ch)
    for k, (node, sfx) in enumerate((("FFQ_%s" % ch, "P"), ("FFQB_%s" % ch, "N"))):
        xi, yi = xff + 76.2, yf + 66.04 + 7.62 * k
        U.series_net("R 330", "R%d%02d" % (h, 84 + k), xi, yi, node, "INJ%s_%s" % (lane, sfx))
        W((xi + 6.35, yi), (xi + 15.24, yi))
        hier(S, xi + 15.24, yi, "INJ%s_%s" % (lane, sfx), "output", 0)
    a, b = series("C 10nF C0G", xff + 53.34, yu, above=False)
    W((xff + 45.72, yu), a)
    p5 = bal.pin("5")
    W(b, (xff + 58.42, yu), (xff + 58.42, p5[1]), p5)
    gnd(*bal.pin("2"))
    gnd(*bal.pin("4"))
    sig_at = bal.pin("1")
    assert abs(sig_at[1] - y) < 0.01, (sig_at, y)
    U.sig(sig_at[0] + 2, sig_at[1] - 16, LV.txt("BALUN_OUT"), cols=26)
    # --- the filter, the stubs, the detector tap ---------------------------------------------------------------------
    x0, y0 = bal.pin("1")
    # --- the filter bank (the band sheet): out to it from the balun, back from it into the stubs ---------------------
    W((x0, y), (x0 + 10.16, y))
    hier(S, x0 + 10.16, y, "BANK_%s_IN" % ch, "output", 0)
    xb = x0 + 45.72
    hier(S, xb, y, "BANK_%s_OUT" % ch, "input", 180)
    U.S.text(x0 + 2.0, y - 12.0, "FILTER BANK (the band sheet): rows A 10-350, B 200-1100, C 650-1875 and D 200-1500 MHz "
             "(C and D stop GNSS L1; their patterns notch L2), between two PE42540 switches", size=1.27, bold=True)
    # --- the printed stubs (every band), the detector tap -----------------------------------------------------------
    items = [("W", 2.54)] + LV.stub_items(base)
    xe, ye = chain(xb, y, items, pitch=12.7)
    # detector tap (rev B): 220 ohm down from the line to node T (49.9 ohm to ground there), 10 nF into the ADL5904
    # (sim/consigned_parts/README.md change 5: its range starts at -30 dBm; 470 ohm would have given -24 dBm at the
    # LTC5582's 40 MHz and no specification below; 220 ohm gives about -18 dBm, 0.36 dB more path loss)
    xt = xe + 10.16
    W((xe, y), (xt, y))
    J(xt, y)
    ty = y + 45.72
    r, rb = down("R 220 TF", xt, y, net=None, text="right", drop=G)
    W(rb, (xt, ty))
    J(xt, ty)
    W((xt, ty), (xt - 7.62, ty))
    down("R 49.9 TF", xt - 7.62, ty, text="left")
    a, b = series("C 10nF C0G", xt + 7.62, ty)
    W((xt, ty), a)
    h_ = base // 100
    det = U.part("ADL5904", "U%d03" % h_, b[0] + 30.48, ty + 10.16)
    label(b[0], ty, "DETIN_%s" % ch, justify="left bottom")
    dn = lambda s_: "%s_%s" % (s_, ch)
    for pin, net in (("1", "DETIN_%s" % ch), ("2", "NC"), ("6", "NC"), ("8", "NC"), ("3", "NC"), ("12", "NC"),
                     ("13", "NC"), ("4", dn("DET_DECL")), ("9", dn("DET_CRMS")), ("5", "+3V3_RF"), ("15", "GND"),
                     ("16", dn("DET_VINM")), ("11", "GND"), ("EP", "GND")):
        pin_to(det, pin, net, length=20.32 if pin == "16" else 5.08)
    pin_to(det, "7", "+3V3_RF", length=12.7)          # VPOS's second pin and ENBL: their flags clear of pin 5's
    pin_to(det, "14", "+3V3_RF", length=20.32)
    ox, oy = det.pin("10")
    pin_to(det, "10", "DET_%s" % ch, shape="output")
    xd, yd = xt - 25.4, ty + 81.28                   # the detector's own parts, in a row below it
    U.series_net("R 4.02", "R%d93" % h_, xd, yd, dn("DET_DECL"), dn("DET_DECLR"))
    U.series_net("C 100nF", "C%d97" % h_, xd + 30.48, yd, dn("DET_DECLR"), "GND")
    U.series_net("C 100nF", "C%d92" % h_, xd + 60.96, yd, dn("DET_DECL"), dn("DET_CRMS"))
    U.series_net("R 10k", "R%d94" % h_, xd + 91.44, yd, "+3V3_RF", dn("DET_VINM"))
    U.series_net("C 100pF", U.nref("C"), xd + 106.68, yd, "+3V3_RF", "GND")
    U.series_net("C 100nF", U.nref("C"), xd + 121.92, yd, "+3V3_RF", "GND")
    note(xt - 36, ty - 95, "Level monitor (rev B): 220 ohm from the line into 49.9 ohm || the ADL5904's input (DC to 6 GHz, "
         "specified from 10 MHz; RMS out 36.5 mV/dB, intercept -35 dBm, -30 to +15 dBm: 0.19-1.83 V into the pMCU's ADC as "
         "DET_%s).  DECL through 4.02 ohm and 100 nF (its data sheet); CRMS 100 nF from DECL (a few ms of averaging: the "
         "pattern's noise-like crest is averaged).  The envelope comparator is unused: VIN- held at +3V3_RF through 10 k, "
         "RST low, Q and Q-bar open, VCAL open." % ch, cols=52)
    # --- the attenuator ---------------------------------------------------------------------------------------------
    dsa = U.part_at_pin("PE43711", "U%d04" % (base // 100), "5", xt + 66.04, y)
    W((xt, y), dsa.pin("5"))
    label(*dsa.pin("5"), "ATTIN_%s" % ch)               # round seven: the post-filter test point (sch_telem)
    for pin, net in (("17", "SPI_SCK"), ("18", "SPI_MOSI"), ("16", "ATT%s_LE" % ch)):
        px, py = dsa.pin(pin)
        W((px, py), (px - 10.16, py))
        hier(S, px - 10.16, py, net, "input", 180)
    U.gnd_bar([dsa.pin(p) for p in ("1", "24", "23", "22", "21", "20", "19")], side=-1, dx=2.54)
    U.decouple(*dsa.pin("2"), ["C 100nF"], [U.nref("C")], "+3V3_RF", side=-1)
    flag("+3V3_RF", *dsa.pin("3"))
    U.gnd_bar([dsa.pin(p) for p in ("4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "EP")], side=+1, dx=2.54)
    # --- the optional amplifier (Jason's "possibly amplification", for far-field flights): a 0 ohm on the line, the
    # amplifier's parts drawn above it, all DNP.  Its supply is +3V3_RF through the choke: the PGA-103+ is
    # characterised at VD = 3 V (15.8 dB at 1 GHz, P1dB +18.7 dBm) and at 5 V; the pod's 5 V is the SYZYGY rail's
    # +-10 %, outside the 5 V column's 4.8-5.2 V (the pin audit failed that when fitted)
    xa, ya = dsa.pin("14")
    xb = xa + 48.26
    a, b = series("R 0", (xa + xb) / 2, y, above=False)
    W((xa, ya), a)
    W(b, (xb, y))
    amp = U.part_at_pin("PGA-103", "U%d05" % (base // 100), "1", xa + 11.43, y - 17.78, dnp=True)
    ia, oa = amp.pin("1"), amp.pin("3")
    # (2026-11-26, S2c's output match, sim/output_match.py: its two 1 nF DC blocks, DNP, are gone from the board: their
    # pads and arms hung 0.1-0.2 pF of open stub on the line next to the jack, and the in-band S22 needs -17 dB on the
    # worst board)
    pin_to(amp, "1", "NC")
    xo = oa[0] + 2.54
    W(oa, (xo, oa[1]))
    up("L100N", xo, oa[1], "+3V3_RF", text="right", dnp=True)
    gnd(*amp.pin("2"))
    note((xa + xb) / 2 - 10, y - 40, "Optional output amplifier (PGA-103+, 16 dB): DNP with its choke; the 0 ohm on the line "
         "carries the signal.  Its two 1 nF DC blocks were taken off the board (2026-11-26: their pads were stubs on the "
         "line by the jack).  To fit it: remove the 0 ohm, fit the amplifier and the choke (its supply is +3V3_RF: VD "
         "3.3 V, about 65 mA), and wire a 1 nF C0G from each 0 ohm pad to its RFIN and RFOUT.  For the high band only: "
         "the PGA-103+ is specified from 50 MHz, and its 100 nH choke and 1 nF blocks would short and block the low "
         "band; with it fitted, select the high band.", cols=40)
    # --- the 10 dB pad, ESD, SMA --------------------------------------------------------------------------------------
    # (2026-11-26, S2c's output match: 95.3 / 71.5 / 95.3 ohm, E96, which with the launch, the ESD and the jack's
    # 0.15 mm feed holds the in-band S22 under -17 dB on the worst board; until then 100 / 75 / 100 ohm, 0.1 %)
    xe = chain(xb, y, [("P", "R 95.3 TF", None), ("S", "R 71.5", None), ("P", "R 95.3 TF", None), ("W", 5.08), ("P", "ESD", None), ("W", 5.08)], pitch=10.16)[0]
    j = U.part_at_pin("SMA", "J%d01" % (base // 100), "1", xe + 2.54, y, value="OUT %s" % ch)
    W((xe, y), j.pin("1"))
    gnd(*j.pin("2"))
    U.sig(xe - 30, y - 25, LV.txt("JACK"), cols=26)
    return ends


def ref_input(S, y):
    """REF IN on row y (OSCinP's row: the squarer's input and OUT1 share it): the SMA, ESD, a 6 dB pad (so a
    +16 dBm source still meets the LTC6957's 2 Vpp), 100 nF, the LTC6957-1 (rev B: 0.15 ps/C against the -2's 1.8;
    LVPECL out).  Returns the squarer."""
    j = U.part("SMA", "J101", 30.48, y, value="REF IN", mirror="y")
    gnd(*j.pin("2"))
    xs, ys = j.pin("1")
    xm = chain(xs, ys, [("W", 5.08), ("P", "ESD", None), ("W", 7.62), ("P", "R 150", None), ("S", "R 37.4", None), ("P", "R 37.4", None)],
               pitch=10.16)[0]
    label(xm - 0.01, ys, "REF_PAD", justify="right bottom")   # the pad's output, at its shunt's junction (round seven: DET_REF's pick-off)
    xe = chain(xm, ys, [("S", "C 100nF", None)], pitch=10.16)[0]
    # The pad is 150 / 37.4 / 37.4 ohm for the LTC6957's high-impedance (2 k) input: 150 || 74.8 = 50 ohm in, and -6 dB.
    # Until 2026-11-24 its output arm was 150 ohm, a 50 ohm pad's: into 2 k that gave 81 ohm in and no attenuation at all
    # (docs/gnss_timing/GPSDO_LESSONS.md section 2).
    sq = U.part_at_pin("LTC6957_1", "U101", "3", xe + 12.7, ys)
    W((xe, ys), sq.pin("3"))
    nx, ny = sq.pin("4")                 # IN-: the single-ended input's AC ground
    W((nx, ny), (nx - 5.08, ny))
    down("C 100nF", nx - 5.08, ny, text="left")
    U.decouple(*sq.pin("2"), ["C 100nF", "C 1uF"], [U.nref("C"), U.nref("C")], "+3V3_RF", side=-1)
    # along the bottom: SD1 and GND to ground (OUT1 on), SD2 high (OUT2 off), FILTA and FILTB to the pMCU, 10 k up
    s1, g, s2 = sq.pin("12"), sq.pin("5"), sq.pin("7")
    W(s1, g)
    gnd(*g)
    W(s2, (s2[0], s2[1] + G), (s2[0] + 7.62, s2[1] + G))
    gnd(s2[0] + 7.62, s2[1] + G)                       # SD2 low: OUT2 on (round seven: REF_MON, sch_telem)
    pin_to(sq, "8", "REF_OUT2P", length=30.48)
    pin_to(sq, "9", "REF_OUT2N", length=40.64)
    label((xe + sq.pin("3")[0]) / 2, ys, "REF_SQIN")
    fa, fb = sq.pin("1"), sq.pin("6")
    ytee = fa[1] + 10.16
    xlab = fa[0] - 17.78
    for (px, py), net, side, yl in ((fa, "REF_FILTA", -1, fa[1] + 17.78), (fb, None, +1, None)):
        if net:                          # FILTA from the pMCU; FILTB strapped high by its 10 k (its pin went to BAND_B_V2)
            W((px, py), (px, yl), (xlab, yl))
            S.hlabel(xlab, yl, net, shape="input", rot=180)
            J(px, ytee)
        else:
            W((px, py), (px, ytee))
        a, b = series("R 10k", px + side * 8.89, ytee, above=False)
        near, far = (a, b) if side > 0 else (b, a)
        W((px, ytee), near)
        flag("+3V3_RF", *far)
    note(xs, ys + 25, "REF IN takes the GPSDO's reference (10 MHz design case; 10-200 MHz, sine or square), -4 to +16 dBm "
         "into 50 ohm: the 6 dB pad keeps the LTC6957's input within 0.2-2 Vpp.  FILTA / FILTB set its input bandwidth "
         "(both high, the default through 10 k: 50 MHz, the lowest noise for a 10 MHz sine; FILTA low, from the pMCU, for 100 MHz "
         "and up; FILTB stays high), "
         "set by the pMCU.  OUT2 (round seven, SD2 low) feeds REF_MON (sch_telem).", cols=46)
    return sq


def pll(S, sq, y):
    """The LMX2572: OSCin from the squarer, RFoutA (3.75 GHz) to the fanout, RFoutB (117.1875 MHz SYSREF) to the
    LVDS buffer, the loop filter of sim/pll_loop.py, the decoupling its data sheet asks for at each pin."""
    p = U.part("LMX2572", "U102", 250.0, y)
    # OSCin: 100 nF on each leg of OUT1; the P leg climbs a row, so the 100 ohm termination stands between the legs
    (o1x, o1y), (o2x, o2y) = sq.pin("11"), sq.pin("10")
    (ipx, ipy), (inx, iny) = p.pin("8"), p.pin("9")
    assert abs(o1y - ipy) < 0.01 and abs(o2y - iny) < 0.01, "squarer and PLL out of line"
    a1, b1 = series("C 100nF", o1x + 7.62, o1y, above=True)
    a2, b2 = series("C 100nF", o2x + 7.62, o2y, above=False)
    W((o1x, o1y), a1)
    W((o2x, o2y), a2)
    # the LTC6957-1's LVPECL outputs need their DC path: 150 ohm to ground on each leg, at the pins (its data sheet's
    # AC-coupled termination; docs/research/REVB_PARTS.md)
    for k, ((ox_, oy_), net) in enumerate((((o1x, o1y), "SQ_P"), ((o2x, o2y), "SQ_N"))):
        U.S.label(ox_ + 0.3, oy_, net, size=0.8)
        U.series_net("R 150", U.nref("R"), o1x + 2.54 + 12.7 * k, o1y + 30.48, net, "GND")
    xu, yu = b1[0] + G, o1y - 7.62 + (iny - o1y)
    xr, xd = xu + 7.62, ipx - 5.08
    W(b1, (xu, o1y), (xu, yu), (xd, yu), (xd, ipy), (ipx, ipy))
    W(b2, (inx, iny))
    vpart("R 100", U.nref("R"), xr, (yu + iny) / 2, text="right")
    J(xr, yu)
    J(xr, iny)
    # control (CE's pull-down and CSB's pull-up are drawn at the pMCU)
    for pin, net, shape in (("1", "PLL_CE", "input"), ("24", "PLL_CSB", "input"), ("16", "SPI_SCK", "input"), ("17", "SPI_MOSI", "input"),
                            ("20", "PLL_MUXOUT", "output"), ("5", "PLL_SYNC", "input"), ("28", "PLL_SYSREFREQ", "input")):
        px, py = p.pin(pin)
        W((px, py), (px - 17.78, py))
        S.hlabel(px - 17.78, py, net, shape=shape, rot=180)
    U.gnd_bar([p.pin("30"), p.pin("32")], side=-1, dx=G)          # RampClk, RampDir unused: ground
    # supplies along the top, each with the data sheet's capacitor
    for pin, cap in (("7", "C 100nF"), ("11", "C 100nF"), ("15", "C 1uF"), ("21", "C 100nF"), ("26", "C 1uF"), ("37", "C 1uF")):
        U.decouple(*p.pin(pin), [cap], [U.nref("C")], "+3V3_PLL", pitch=5.08)
    # and (2026-11-26, S3's PDN rule, SIMULATION_PLAN.md section 5) each pin's 100 pF, and a 100 nF where the data sheet's
    # is 1 uF, on the bottom under the pin (gen/decap_plan.py), drawn in a row to the right of the supply row.  Explicit
    # references (C160-C168): the sheet's numbering stays
    x37, y37 = p.pin("37")
    xr, yr = x37 + 26.67, y37 - 13.97
    for k, (ref, key, pin) in enumerate((("C160", "C 100pF", "7"), ("C161", "C 100pF", "11"), ("C162", "C 100pF", "15"),
                                         ("C166", "C 100nF", "15"),
                                         ("C163", "C 100pF", "21"), ("C164", "C 100pF", "26"), ("C167", "C 100nF", "26"),
                                         ("C165", "C 100pF", "37"), ("C168", "C 100nF", "37"))):
        U.series_net(key, ref, xr + 10.16 * k, yr, "+3V3_PLL", "GND")
    note(xr - 2.54, yr + 10.16, "At the Vcc pins, on the bottom (S3's PDN rule): C160 pin 7; C161 pin 11; C162, C166 pin "
         "15; C163 pin 21; C164, C167 pin 26; C165, C168 pin 37.", cols=70)
    vx, vy = p.pin("10")                  # VregIN: 1 uF to ground (not a supply: no rail flag)
    W((vx, vy), (vx, vy - 7.62), (vx + 5.08, vy - 7.62))
    down("C 1uF", vx + 5.08, vy - 7.62, text="right", drop=0)
    # VCO bias and regulator pins along the bottom
    for pin, cap in (("3", "C 470nF"), ("27", "C 100nF"), ("29", "C 10uF"), ("33", "C 10uF"), ("36", "C 10uF"), ("38", "C 10nF")):
        bx, by = p.pin(pin)
        down(cap, bx, by, text="right", drop=G)
    gnd(*p.pin("EP"))
    U.gnd_bar([p.pin(n) for n in ("2", "4", "6", "13", "14", "25", "31", "34", "39", "40")], side=+1, dx=G)
    # the loop filter (sim/pll_loop.py): C3 at Vtune, R3 from Vtune up to CPout's row, C1 and R2 + C2 hanging from it
    ox = p.pin("12")[0]
    cpy, vty = p.pin("12")[1], p.pin("35")[1]
    xv = ox + 10.16
    W((ox, vty), (xv, vty))
    J(xv, vty)
    label(ox, vty, "VTUNE")                            # round seven: its buffer, sch_telem
    down(LV.loop_key("C3"), xv, vty, text="right")
    a, b = series(LV.loop_key("R3"), xv + 7.62, vty, above=False)
    W((xv, vty), a)
    W(b, (b[0] + G, vty), (b[0] + G, cpy))
    J(b[0] + G, cpy)
    xc1, xr2 = ox + 30.48, ox + 40.64
    W((ox, cpy), (xr2, cpy))
    J(xc1, cpy)
    down(LV.loop_key("C1"), xc1, cpy, text="right")
    r2, r2b = down(LV.loop_key("R2"), xr2, cpy, net=None, text="right")
    down(LV.loop_key("C2"), r2b[0], r2b[1], text="right", drop=G)
    note(ox + 6, y + 32, LV.LOOP_NOTE, cols=40)
    return p


def fanout(S, p, ends_a, ends_b, y_ra, y_rb):
    """The ADCLK944: RFoutA (3.75 GHz) in through 100 pF, AC-coupled with VT tied to VREF (its data sheet,
    figure 20); Q0 to flip-flop A, Q2 to flip-flop B, Q1 and Q3 unused (open).  Each output's DC path
    is a 100 ohm pull-down at the driver (its figure 16, scaled to 2.5 V).  The runs to the flip-flops: channel
    A's on rows y_ra (N) and y_ra + 2.54 (P) below it, channel B's on y_rb (N) and y_rb + 2.54 (P) above it."""
    ox, ay = p.pin("23")
    fo = U.part_at_pin("ADCLK944", "U103", "1", ox + 127.0, ay)
    for opin, ipin, above in (("23", "1", True), ("22", "4", False)):
        (px, py), (ix, iy) = p.pin(opin), fo.pin(ipin)
        assert abs(py - iy) < 0.01
        a, b = series("C 100pF", ox + 76.2, py, above=above)
        W((px, py), a)
        W(b, (ix, iy))
    (vtx, vty), (vrx, vry) = fo.pin("2"), fo.pin("3")
    W((vtx, vty), (vtx - G, vty), (vrx - G, vry), (vrx, vry))
    J(vrx - G, vry)
    down("C 100nF", vrx - G, vry, text="left")
    for pin, side in (("8", -1), ("13", +1)):
        U.decouple(*fo.pin(pin), ["C 100pF", "C 100nF"], [U.nref("C"), U.nref("C")], "+2V5_CML", side=side)
    for n in ("5", "16", "EP"):
        gnd(*fo.pin(n))
    q0p, q0n, q1p, q1n, q2p, q2n = (fo.pin(n) for n in ("15", "14", "12", "11", "10", "9"))
    xo = q0p[0]
    xa_p, xa_n, xb_n, xb_p = xo + 7.62, xo + 10.16, xo + 12.7, xo + 15.24
    # channel A: up from the fanout, left below channel A, up into its capacitors
    (xPa, yPa), (xNa, yNa) = ends_a["P"], ends_a["N"]
    W(q0p, (xa_p, q0p[1]), (xa_p, y_ra + G), (xPa, y_ra + G), (xPa, yPa))
    label(*q0p, "CLK_Q0P")                             # round seven: the bit clock's MMCX (sch_telem)
    label(*q2p, "CLK_Q2P")                             # and its level monitor
    W(q0n, (xa_n, q0n[1]), (xa_n, y_ra), (xNa, y_ra), (xNa, yNa))
    yt = ay - 27.94
    pulldown_h(xa_p, yt, -1)
    pulldown_h(xa_n, yt, +1)
    # channel B: down from the fanout, left above channel B, down into its capacitors
    (xPb, yPb), (xNb, yNb) = ends_b["P"], ends_b["N"]
    W(q2p, (xb_p, q2p[1]), (xb_p, y_rb + G), (xPb, y_rb + G), (xPb, yPb))
    W(q2n, (xb_n, q2n[1]), (xb_n, y_rb), (xNb, y_rb), (xNb, yNb))
    yb = fo.pin("16")[1] + 10.16
    pulldown_h(xb_n, yb, -1)
    pulldown_h(xb_p, yb, +1)
    # Q1 and Q3 clock the GNSS samplers (rev B: sampler 0 beside flip-flop A, sampler 1 beside flip-flop B), each leg
    # with its 100 ohm pull-down at the driver; the 100 pF blocks are at the samplers (the GNSS sheet)
    for (pp, pn), lane_ in ((("12", "11"), 0), (("7", "6"), 1)):
        for k, (pin, pol) in enumerate(((pp, "P"), (pn, "N"))):
            px, py = fo.pin(pin)
            net = "CLK_S%d_%s" % (lane_, pol)
            W((px, py), (px + 20.32, py))
            label(px + 10.16, py, net, justify="left bottom")
            hier(S, px + 20.32, py, net, "output", 0)
            U.series_net("R 100", U.nref("R"), px + 45.72 + 15.24 * (2 * lane_ + k), py + 38.1, net, "GND")
    return fo


def refbuf(S, p):
    """The LMK1D1204: RFoutB (117.1875 MHz, SYSREF mode) AC-coupled into IN0, terminated 2 x 49.9 ohm to VAC_REF0;
    OUT0 to the GTP's REFCLK and OUT1 to the fabric's P2C_CLK (both AC-coupled; P2C_CLK's bias is at the
    connector), OUT2 and OUT3 terminated 100 ohm (its data sheet).  IN_SEL from the pMCU: left open the outputs
    are static (the SYZYGY rule: nothing out before VIO is good); driven low it selects IN0.  IN1 unused: 1 k to
    ground on each leg (its data sheet)."""
    (bpx, bpy), (bnx, bny) = p.pin("19"), p.pin("18")
    ox = bpx
    xN, xP = ox + 55.88, ox + 58.42
    buf = U.part_at_pin("LMK1D1204", "U104", "6", ox + 96.52, p.pin("23")[1] + 54.61)
    (ipx, ipy), (inx, iny), (vx, vy) = buf.pin("6"), buf.pin("7"), buf.pin("8")
    xt = ipx - 10.16
    W((bpx, bpy), (xP, bpy), (xP, ipy))
    W((bnx, bny), (xN, bny), (xN, iny))
    for (x0, yy), above in (((xP, ipy), True), ((xN, iny), True)):
        a, b = series("C 100nF", xt - 20.32, yy, above=above)
        W((x0, yy), a)
        W(b, (ipx if yy == ipy else inx, yy))
        J(xt, yy)
    t1, b1 = vpart("R 49.9", U.nref("R"), xt, vy - 3.81, text="right")
    W((xt, ipy), t1)
    t2, b2 = vpart("R 49.9", U.nref("R"), xt, iny - 3.81, text="right")
    W((xt, vy), t2)
    J(xt, vy)
    W((xt, vy), (vx, vy))
    a, b = series("C 100nF", xt - 7.62, vy, above=True)
    W(b, (xt, vy))
    gnd(*a)
    sx, sy = buf.pin("2")
    W((sx, sy), (sx - 17.78, sy))
    S.hlabel(sx - 17.78, sy, "REFBUF_SEL", shape="input", rot=180)
    for pin, dx in (("3", 12.7), ("4", G)):
        px, py = buf.pin(pin)
        W((px, py), (px - dx, py))
        down("R 1k", px - dx, py, text="left", drop=0 if pin == "3" else G)
    U.decouple(*buf.pin("5"), ["C 100nF", "C 1uF"], [U.nref("C"), U.nref("C")], "+3V3_RF", side=-1)
    gnd(*buf.pin("1"))
    gnd(*buf.pin("EP"))
    for k, (pp, pn), dx in (("REFCLK", ("9", "10"), 7.62), ("P2C_CLK", ("11", "12"), 17.78)):
        for pin, pol in ((pp, "P"), (pn, "N")):
            qx, qy = buf.pin(pin)
            a, b = series("C 100nF", qx + dx, qy, above=(pol == "P"))
            W((qx, qy), a)
            W(b, (qx + 25.4, qy))
            S.hlabel(qx + 25.4, qy, "%s_%s" % (k, pol), shape="output", rot=0)
    pin_to(buf, "13", "REFCLK2_P")                     # round seven: OUT2 to the REFCLK test point (sch_telem)
    pin_to(buf, "14", "REFCLK2_N")
    U.across(buf.pin("15"), buf.pin("16"), buf.pin("15")[0] + 30.48, "R 100")
    return buf


def build(S):
    U.begin(S, ref_base=100)
    title(20, 18, "Signal: the GPSDO-locked clock, the retiming flip-flops and the two output chains", size=3.0)
    ends_a = channel(S, "A", Y_A, 200)
    ends_b = channel(S, "B", Y_B, 300)
    U.block(100)
    sq = ref_input(S, Y_CLK - 22.86)
    p = pll(S, sq, Y_CLK)
    fanout(S, p, ends_a, ends_b, 220.98, Y_B - 50.8)
    refbuf(S, p)
    import sch_telem
    sch_telem.signal(S)
