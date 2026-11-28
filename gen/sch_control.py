"""The control sheet (A2): the SYZYGY connector J1 and what meets it there (the P2C clock's VIO bias, the TX_EN and
PPS translators, ALERT_N, R_GA), the PPS input, the power (the 5 V fuse, the 3.3 V ferrite, three TPS7A9401s), and
the pMCU with its pulls, rail monitors, LEDs and Tag-Connect.  References 4xx; J1 is the connector.

docs/INTERFACES.md is the pin map this sheet draws; the pMCU's I/O meet their circuits through net labels (local
for this sheet's own nets, hierarchical for the nets that leave it), as the CLAUDE_PCB.md rules allow for MCU I/O.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import json
POW = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "budget.json")))["power"]
import sch_util as U
from sch_util import G, part, hpart, vpart, gnd, flag, W, J, label, note, title, box, series, down, up, chain

# the nets that leave this sheet, and which way: (name, shape as seen from this sheet)
SIGNAL_NETS = ["RX0_P", "RX0_N", "RX1_P", "RX1_N", "REFCLK_P", "REFCLK_N", "P2C_CLK_P", "P2C_CLK_N"]


def hier(x, y, name, shape, rot):
    U.S.hlabel(x, y, name, shape=shape, rot=rot)


def stub_label(px, py, name, side, kind, length=12.7, shape="bidirectional"):
    """A pin's stub `length` long to `side` (-1 left, +1 right) ending in a net label: kind "h" hierarchical, "l" local."""
    xe = px + side * length
    W((px, py), (xe, py))
    if kind == "h":
        hier(xe, py, name, shape, 180 if side < 0 else 0)
    else:
        label(xe, py, name, justify="right bottom" if side < 0 else "left bottom")
    return (xe, py)


# --------------------------------------------------------------------------------------------- the connector
def connector():
    j = part("QTH020", "J1", 88.9, 127.0, value="SYZYGY TXR-2 (Brain-1 Port B)")
    title(20, 86, "SYZYGY transceiver pod connector: Port B of the Brain-1", size=2.0)
    pin = j.pin
    # left (odd): I2C to the pMCU; the loopback and reference clocks in from the signal sheet; the P2C clock's bias
    for n, name in (("1", "SZG_SCL"), ("3", "SZG_SDA")):
        stub_label(*pin(n), name, -1, "l", length=10.16)
    for n, name in (("5", "RX0_P"), ("7", "RX0_N"), ("9", "RX1_P"), ("11", "RX1_N"), ("13", "REFCLK_P"), ("15", "REFCLK_N")):
        stub_label(*pin(n), name, -1, "h", length=20.32, shape="input")
    stub_label(*pin("17"), "S_RX_SEL", -1, "h", length=10.16, shape="output")       # S2 (rev B): the RX muxes' mode (GNSS sheet; 10 k down there)
    stub_label(*pin("19"), "S_REF_MON", -1, "h", length=2.54, shape="input")      # S4 (round seven): REF_MON (signal sheet)
    # round seven (docs/TELEMETRY.md items 12-13): the ZED-F9P's UART (the GNSS sheet) and the Cube Orange's TELEM
    # port (sch_telem): short stubs, the P2C_CLK pair's climb crosses these rows 5 mm out
    stub_label(*pin("23"), "S_FC_TX", -1, "l", length=2.54)                       # S8: the autopilot's TX, to the carrier
    stub_label(*pin("25"), "S_FC_RTS", -1, "l", length=2.54)                      # S10: its RTS
    stub_label(*pin("27"), "S_FC_CTS", -1, "l", length=2.54)                      # S12: to its CTS
    # the ZED-F9Ps' Qwiic buses (GNSS sheet, sch_telem.f9p_link): A's SCL on S14, B's SDA on S6, B's TIMEPULSE on S16
    stub_label(*pin("29"), "S_F9PA_SCL", -1, "h", length=2.54)                    # S14
    stub_label(*pin("21"), "S_F9PB_SDA", -1, "h", length=2.54)                    # S6
    stub_label(*pin("31"), "S_PPS_F9PB", -1, "h", length=2.54, shape="input")     # S16
    for n in ("37",):
        U.S.nc(*pin(n))
    # P2C_CLK: the pair climbs and drops apart, 2 x 49.9 ohm stands between its legs, the centre biased at VIO / 3
    (xp, yp), (xn, yn) = pin("33"), pin("35")
    yP, yN = yp - 17.78, yn + 15.24
    xt, xl = 45.72, 30.48         # (round seven: 10 mm left, clear of S6's label)
    W((xp, yp), (66.04, yp), (66.04, yP), (xl, yP))
    W((xn, yn), (63.5, yn), (63.5, yN), (xl, yN))
    hier(xl, yP, "P2C_CLK_P", "input", 180)
    hier(xl, yN, "P2C_CLK_N", "input", 180)
    J(xt, yP)
    J(xt, yN)
    t1, b1 = vpart("R 49.9", U.nref("R"), xt, yP + 3.81, text="right")
    t2, b2 = vpart("R 49.9", U.nref("R"), xt, yN - 3.81, text="right")
    ym = (yP + yN) / 2
    W(b1, (xt, ym), t2)
    J(xt, ym)
    W((xt, ym), (xl, ym))
    J(40.64, ym)
    up("R 20k", 40.64, ym, "VIO", text="right")
    down("R 10k", 40.64, ym, text="right")
    down("C 100nF", xl, ym, text="left")
    note(20, yN + 12, "P2C_CLK: the LMK1D1204's LVDS, AC-coupled on the signal sheet, re-biased here: 2 x 49.9 ohm "
         "across the pair (the 100 ohm termination), its centre at VIO / 3 (20 k / 10 k; 1.1 V at VIO 3.3 V, inside "
         "LVDS_25's input range: the FPGA's DIFF_TERM stays FALSE).  With VIO off the bias is 0 V: nothing reaches the "
         "carrier before VIO is good (SYZYGY 2.5).", cols=44)
    # VIO, the supplies, ground
    vx, vy = pin("39")
    W((vx, vy), (vx - 2.54, vy))
    flag("VIO", vx - 2.54, vy)
    # the rails the carrier drives (and ground) carry ERC's power flags
    for k, rail in enumerate(("VIO", "+5V", "+3V3", "GND")):
        fx, fy = 22.86 + k * 12.7, 342.9
        U.pwr_flag(fx, fy)
        W((fx, fy), (fx, fy + 5.08))
        if rail == "GND":
            gnd(fx, fy + 5.08)
        else:
            flag(rail, fx, fy + 5.08)
    for n, rail in (("2", "+5V_SZG"), ("40", "+3V3_SZG")):
        px, py = pin(n)
        W((px, py), (px + 2.54, py))
        flag(rail, px + 2.54, py)
    gnd(*pin("0"))
    # right (even): R_GA, the transmit lanes out to the signal sheet, the S lines
    stub_label(*pin("4"), "R_GA", +1, "l", length=10.16)
    for n, name in (("6", "TX0_P"), ("8", "TX0_N"), ("10", "TX1_P"), ("12", "TX1_N")):
        stub_label(*pin(n), name, +1, "h", length=30.48, shape="output")
    stub_label(*pin("16"), "S_ALERT_N", +1, "l", length=10.16)
    stub_label(*pin("18"), "S_GNSS_EN", +1, "h", length=10.16, shape="output")      # S3 (rev B): the GNSS LNAs on (GNSS sheet; pulled down there)
    stub_label(*pin("20"), "S_TRIG", +1, "l", length=10.16)                         # S5 (round seven): TRIG OUT (sch_telem)
    stub_label(*pin("22"), "S_F9PA_SDA", +1, "h", length=10.16)                   # S7: F9P A's SDA
    stub_label(*pin("30"), "S_F9PB_SCL", +1, "h", length=10.16)                   # S15: F9P B's SCL
    stub_label(*pin("24"), "S_FC_RX", +1, "l", length=10.16)                      # S9: to the autopilot's RX
    for n in ("32", "34", "36", "38"):
        U.S.nc(*pin(n))
    stub_label(*pin("26"), "S_PPS_F9P", +1, "h", length=10.16, shape="input")      # S11 (rev B): the ZED-F9P's TIMEPULSE at VIO (GNSS sheet)
    stub_label(*pin("28"), "S_PPS", +1, "l", length=10.16)
    return j


def tx_en(j):
    """S0 (TX_EN, at VIO) through a 74LVC1T45 (A at VIO, B at 3.3 V, DIR high: A to B) to TX_EN_3V3.  1 k pulls S0
    down on the pod (stiff enough that the FPGA's configuration pull-ups, up to 330 uA, cannot lift it), 10 k pulls TX_EN_3V3 down: with the carrier off, configuring, or VIO off (the translator's
    outputs are high-impedance with VCCA off) the flip-flops stay reset."""
    sx, sy = j.pin("14")
    u = U.part_at_pin("LVC1T45", "U401", "3", 160.02, sy + 10.16)
    ax, ay = u.pin("3")
    xk = 149.86
    W((sx, sy), (xk, sy), (xk, ay), (ax, ay))
    label((sx + xk) / 2, sy, "S_TX_EN")          # S0 (docs/INTERFACES.md's name; KiCad had called it Net-(J1-S0))
    J(xk, ay)
    down("R 1k", xk, ay, text="left")
    dx, dy = u.pin("5")
    W((dx, dy), (dx - 7.62, dy))
    flag("VIO", dx - 7.62, dy)
    U.decouple(*u.pin("1"), ["C 100nF"], [U.nref("C")], "VIO", side=-1, pitch=7.62)
    U.decouple(*u.pin("6"), ["C 100nF"], [U.nref("C")], "+3V3", side=+1, pitch=7.62)
    gnd(*u.pin("2"))
    bx, by = u.pin("4")
    W((bx, by), (bx + 17.78, by))
    J(bx + 7.62, by)
    down("R 10k", bx + 7.62, by, text="right")
    hier(bx + 17.78, by, "TX_EN_3V3", "output", 0)
    note(150, ay + 20, "TX_EN: the FPGA's S0 at VIO, translated to 3.3 V for the flip-flops' enable gates and the pMCU "
         "(PA12).  Pulled down on both sides: an absent, unconfigured or VIO-off carrier leaves both outputs silent.  "
         "S0's pull-down is 1 k: the FPGA's pull-ups during configuration (up to 330 uA) reach only 0.33 V.", cols=40)


def pps_in():
    """PPS IN: the SMA, ESD, 100 k down (no cable: low), a 50 ohm option (DNP), 1 k into a 74LVC1G17 Schmitt
    buffer on 3.3 V (PPS_3V3: the pMCU's TIM2 capture), then a 74LVC1T45 (B at 3.3 V to A at VIO, DIR low) onto S13."""
    y = 236.22
    title(20, y - 22, "PPS input", size=2.0)
    jp = part("SMA", "J402", 30.48, y, value="PPS IN", mirror="y")
    gnd(*jp.pin("2"))
    xs, ys = jp.pin("1")
    xe = chain(xs, ys, [("W", 5.08), ("P", "ESD", None), ("W", 7.62)], pitch=10.16)[0]
    W((xe, ys), (xe + 5.08, ys))
    J(xe + 5.08, ys)
    down("R 49.9", xe + 5.08, ys, text="right", dnp=True) if False else None
    r50 = U.nref("R")
    t, b = vpart("R 49.9", r50, xe + 5.08, ys + G + 3.81, text="right", dnp=True)
    W((xe + 5.08, ys), t)
    gnd(*b)
    W((xe + 5.08, ys), (xe + 17.78, ys))
    J(xe + 17.78, ys)
    down("R 100k", xe + 17.78, ys, text="right")
    a, b2 = series("R 1k", xe + 27.94, ys)
    W((xe + 17.78, ys), a)
    buf = U.part_at_pin("LVC1G17", "U402", "2", b2[0] + 5.08, ys)
    W(b2, buf.pin("2"))
    U.S.nc(*buf.pin("1"))
    U.decouple(*buf.pin("5"), ["C 100nF"], [U.nref("C")], "+3V3", side=+1, pitch=7.62)
    gnd(*buf.pin("3"))
    yx, yy = buf.pin("4")
    # the translator, mirrored so its B side (3.3 V, the input here) faces the buffer
    tr = U.part_at_pin("LVC1T45", "U403", "4", yx + 25.4, yy, mirror="y")
    W((yx, yy), tr.pin("4"))
    J(yx + 10.16, yy)
    W((yx + 10.16, yy), (yx + 10.16, yy + 10.16))
    label(yx + 10.16, yy + 10.16, "PPS_3V3", justify="right bottom") if False else None
    W((yx + 10.16, yy + 10.16), (yx + 2.54, yy + 10.16))
    label(yx + 2.54, yy + 10.16, "PPS_3V3", justify="right bottom")
    dx, dy = tr.pin("5")
    W((dx, dy), (dx + 5.08, dy))
    gnd(dx + 5.08, dy)
    U.decouple(*tr.pin("1"), ["C 100nF"], [U.nref("C")], "VIO", side=+1, pitch=7.62)
    U.decouple(*tr.pin("6"), ["C 100nF"], [U.nref("C")], "+3V3", side=-1, pitch=7.62)
    gnd(*tr.pin("2"))
    ax, ay = tr.pin("3")
    W((ax, ay), (ax + 10.16, ay))
    label(ax + 10.16, ay, "S_PPS")
    note(xs, ys + 22, "PPS IN takes the GPSDO's 1PPS (3.3 V or 5 V CMOS, high impedance; fit the 49.9 ohm for a "
         "source that wants 50 ohm).  The Schmitt buffer squares it for the pMCU's timer capture (PPS_3V3) and the "
         "translator puts it on S13 (an MRCC pin) at VIO, high-impedance until VIO is up.", cols=46)


# ------------------------------------------------------------------------------------------------------- power
def ldo(ref, x, y, rin, rout, r_ns, note_text, shunt=None, sense=None):
    """A TPS7A9401 at (x, y): IN pins and EN_UV on the left (EN_UV tied to IN: it must not float), OUT and SNS on
    the right, FB_PG's 10 k / 1 k (current limit and power good; parallel < 12.5 k), NR/SS's resistor (Vout = 150 uA
    x R) and 4.7 uF below.
    sense=(SNS_NET, C_REG, R_LOAD) (pod power helper, 2026-11-26/27; P25's remote sense): split remote sense.  SNS
    (pin 8) on its own net, a kelvin line on the board to the load, joined to the rail there by 100 ohm (R_LOAD, placed
    at the load by gen/decap_plan.PH_SITES), and 1 uF from SNS to OUT beside the regulator (C_REG): below 1/(2 pi 100 ohm
    1 uF) = 1.6 kHz the loop senses the load (the static drop to it held to the set point), above it OUT (the data
    sheet's stable case: remote sense alone would put the copper to the load, 0.2-0.4 ohm into several uF, a pole near
    120 kHz, inside the loop).  The data sheet (8.4.1.1) asks only "Kelvin connect the SNS pin through a low-impedance
    connection to the output capacitor and load ... Do not float this pin"; it gives no SNS current (its error amplifier's
    input: nA-class, 0.1 mV through 100 ohm at 1 uA).  Bring-up fallback to local sense: a 0 ohm in C_REG's land, R_LOAD
    lifted (docs/BRINGUP.md)."""
    u = part("TPS7A94", ref, x, y)
    p1, p2, p3 = u.pin("1"), u.pin("2"), u.pin("3")
    xi = p1[0] - 5.08
    for p in (p1, p2, p3):
        W(p, (xi, p[1]))
    W((xi, p3[1]), (xi, p1[1] - 2.54 - 2.54))
    J(xi, p1[1])
    J(xi, p2[1])
    yt = p1[1] - 2.54
    J(xi, yt)
    flag(rin, xi, yt - 2.54)
    W((xi, yt), (xi - 7.62, yt))
    down("C 10uF", xi - 7.62, yt, text="left", drop=0)
    o9, o10, o8 = u.pin("9"), u.pin("10"), u.pin("8")
    xo = o9[0] + 5.08
    for p in ((o9, o10) if sense else (o9, o10, o8)):
        W(p, (xo, p[1]))
    if sense:
        # (pod power helper) SNS off the output node: a stub and its own net's label; FB_PG's 10 k stays on OUT
        W(o8, (o8[0] + 2.54, o8[1]))
        label(o8[0] + 2.54, o8[1], sense[0])
    yo = o9[1] - 2.54
    J(xo, o9[1])
    J(xo, o10[1])
    if shunt:
        # the rail's current shunt after the output node (an INA3221 reads both ends: the rail's current and voltage);
        # SNS stays on the output node, so the rail sits I x R below the set voltage (rev B: about 10 mV on +3V3_PLL,
        # 31 mV on +2V5_CML at its 0.61 A)
        sref, slabel = shunt
        W((xo, o8[1]), (xo, yo))
        W((xo, yo), (xo + 12.7, yo))
        down("C 10uF", xo + 12.7, yo, text="right", drop=0)
        J(xo + 12.7, yo)
        W((xo + 12.7, yo), (xo + 17.78, yo))
        J(xo + 15.24, yo)
        W((xo + 15.24, yo), (xo + 15.24, yo - 7.62))
        label(xo + 15.24, yo - 7.62, slabel)
        a, b = series("R 0.05 SNS", xo + 21.59, yo, ref=sref)
        W((xo + 17.78, yo), a)
        W(b, (b[0] + 5.08, yo))
        flag(rout, b[0] + 5.08, yo)
        J(b[0] + 5.08, yo)
        W((b[0] + 5.08, yo), (b[0] + 10.16, yo))
        U.pwr_flag(b[0] + 10.16, yo)              # driven through the shunt (a passive): ERC needs the flag
    else:
        W((xo, o8[1]), (xo, o9[1] - 2.54 - 2.54))
        J(xo, yo)
        flag(rout, xo, yo - 2.54)
        W((xo, yo), (xo + 12.7, yo))
        down("C 10uF", xo + 12.7, yo, text="right", drop=0)
    # FB_PG: 10 k from OUT (standing on SNS's corner), 1 k down
    J(xo, o8[1])
    f5 = u.pin("5")
    t, b = vpart("R 10k", U.nref("R"), xo, o8[1] + 3.81, text="right")
    W(b, (xo, f5[1]))
    W(f5, (xo, f5[1]))
    J(xo, f5[1])
    down("R 1k", xo, f5[1], text="right")
    U.S.nc(*u.pin("4"))
    # NR/SS
    nx, ny = u.pin("7")
    yn = ny + 2.54
    W((nx, ny), (nx, yn))
    J(nx, yn)
    down(r_ns, nx, yn, text="right", drop=0)
    W((nx, yn), (nx - 7.62, yn))
    down("C 4.7uF", nx - 7.62, yn, text="left", drop=0)
    gnd(*u.pin("6"))
    gnd(*u.pin("EP"))
    if sense:
        # (pod power helper) the split sense's two parts, below the output side (clear of FB_PG's divider): 1 uF from SNS
        # to OUT here, 100 ohm from SNS to the rail at the load
        out_node = shunt[1] if shunt else rout
        U.series_net("C 1uF X7R", sense[1], x + 33.02, y + 27.94, out_node, sense[0])
        U.series_net("R 100", sense[2], x + 48.26, y + 27.94, rout, sense[0])
        note_text += ("  Split remote sense: SNS on %s, a kelvin line to the load, %s (100 ohm) there, %s (1 uF) to OUT "
                      "here (local above 1.6 kHz).  Local sense for bring-up: 0 ohm in %s's land, %s lifted."
                      % (sense[0], sense[2], sense[1], sense[1], sense[2]))
    note(x - 20, y + 32, note_text, cols=34)


def power():
    title(220, 22, "Power: the pod's 5 V and 3.3 V from the carrier, three low-noise regulators", size=2.0)
    # +5V_SZG -> 2 A PTC -> +5V (22 uF bulk); +3V3_SZG -> ferrite -> +3V3
    for y, rin, key, rout, caps in ((45.72, "+5V_SZG", "PTC2A", "+5V", ["C 22uF", "C 100nF"]),
                                    (78.74, "+3V3_SZG", "FB600", "+3V3", ["C 10uF", "C 100nF"])):
        x0 = 228.6
        flag(rin, x0, y)
        U.pwr_flag(x0 - 5.08, y)
        W((x0 - 5.08, y), (x0, y))
        a, b = series(key, x0 + 10.16, y)
        W((x0, y), a)
        # the input's current shunt (an INA3221 reads the pod's whole 5 V and 3.3 V draw)
        sref, skey, slabel = {"+5V": ("R497", "R 0.02 SNS", "ISNS_5V"), "+3V3": ("R498", "R 0.05 SNS", "ISNS_3V3")}[rout]
        W(b, (b[0] + 5.08, y))
        J(b[0] + 2.54, y)
        W((b[0] + 2.54, y), (b[0] + 2.54, y - 7.62))
        label(b[0] + 2.54, y - 7.62, slabel)
        a2, b2 = series(skey, b[0] + 8.89, y, ref=sref)
        W((b[0] + 5.08, y), a2)
        xn = b2[0] + 5.08
        W(b2, (xn, y))
        J(xn, y)
        flag(rout, xn, y)
        x = xn
        for k, c in enumerate(caps):
            x2 = xn + (k + 1) * 10.16
            W((x, y), (x2, y))
            down(c, x2, y, text="right")
            x = x2
    note(222, 92, "The Brain-1 gives Port B 5 V at up to 2.5 A (shared with its USB) and 3.3 V at 2 A.  The pod draws "
         "about %.2f A from 5 V with the heaters at their %g W cap (%d groups; %.2f A without them) and %.2f A from 3.3 V "
         "(sim/budget.py, typical).  The 2 A PTC (holds 2 A, trips at 3.5 A) keeps a fault on the pod from browning out the Brain-1."
         % (POW["from_5v_a"], POW["heater_max_w"], POW["heater_groups"], POW["from_5v_without_heaters_a"],
            POW["from_3v3_a"]), cols=40)
    # (pod power helper, 2026-11-27; P25) both sense locally (SNS on OUT) for RC2, each with its 1 % DC rule waived
    # (SIMULATION_PLAN 5, rule (b)):
    #   - U404: no sense-line route for SNS_PLL on this placement (heater 1 and the protected boxes); 2.2 %, and the
    #     LMX2572 keeps 180 mV at the low corner;
    #   - U406: remote sense left its only output capacitor, C418, behind a 25 mm detour (pin 8, SNS, was OUT's only way
    #     out); instead the set point is raised to 2.580 V (R418 17.2 k), which puts the ADCLK944 24 mV over its
    #     2.375 V minimum at the low corner (4.7 % of copper drop) and the NB7V52M 11 mV under its 2.625 V maximum
    #     at the high corner with no drop (42 mV with the CML's static 31 mV in R496).  Remote sense with U410/J902
    #     moved is an RC3 candidate (docs/LAYOUT.md).
    ldo("U404", 330.2, 55.88, "+5V", "+3V3_PLL", "R 22k TF", shunt=("R494", "ISNS_PLL"),
        note_text=
        "+3V3_PLL for the LMX2572 only: 22 k on NR/SS sets 3.30 V; 4.7 uF gives the data sheet's lowest noise and a "
        "~100 ms soft start.")
    ldo("U405", 419.1, 55.88, "+5V", "+3V3_RF", "R 22k TF", shunt=("R495", "ISNS_RF"), note_text=
        "+3V3_RF: the squarer, the reference buffer, the detectors, the attenuators.  3.30 V.")
    ldo("U406", 508.0, 55.88, "+3V3", "+2V5_CML", "R 17.2k TF", shunt=("R496", "ISNS_CML"),
        note_text=
        "+2V5_CML: the four flip-flops, the fanout, their gates, chokes and VT bias (~%.2f A, sim/budget.py).  "
        "17.2 k sets 2.58 V (raised from 2.54 V for the ADCLK944's 2.375 V minimum past 0.15 V of drop: SIMULATION_PLAN "
        "5); 0.72 V headroom from +3V3." % (POW["rails_ma"]["+2V5_CML"] / 1e3))


# ------------------------------------------------------------------------------------------------------ the pMCU
LEFT = [("8", "FF_EN_A", "h", "output"), ("9", "FF_EN_B", "h", "output"), ("10", "NRST", "l", None),
        ("38", "PLL_CSB", "h", "output"), ("39", "SPI_SCK", "h", "output"), ("40", "ATTA_LE", "h", "output"),
        ("41", "PLL_MUXOUT", "h", "input"), ("30", "REF_FILTA", "h", "output"), ("31", "BAND_B_V2", "h", "output"),
        ("1", "LED_LOCK", "l", None), ("2", "LED_HEAT", "l", None), ("3", "BAND_A_V2", "h", "output")]
RIGHT = [("11", "R_GA", "l", None), ("12", "VIO_MON", "l", None), ("13", "DET_A_ADC", "l", None), ("14", "DET_B_ADC", "l", None),
         ("15", "MON_5V", "l", None), ("16", "HEAT4_I", "h", "input"), ("17", "S_ALERT_N", "l", None),
         ("18", "MON_2V5_CML", "l", None), ("28", "HEAT1_SET", "h", "output"), ("33", "HEAT4_SET", "h", "output"),
         ("29", "HEAT2_SET", "h", "output"), ("34", "TX_EN_3V3", "h", "output"), ("32", "HEAT3_SET", "h", "output"),
         ("35", "SWDIO", "l", None), ("36", "SWCLK", "l", None), ("37", "PPS_3V3", "l", None),
         ("19", "HEAT1_I", "h", "input"), ("20", "HEAT2_I", "h", "input"), ("21", "HEAT3_I", "h", "input"),
         ("42", "ATTB_LE", "h", "output"), ("43", "PLL_CE", "h", "output"), ("44", "PLL_SYNC", "h", "output"),
         ("45", "SZG_SCL", "l", None), ("46", "SZG_SDA", "l", None), ("47", "PLL_SYSREFREQ", "h", "output"),
         ("48", "REFBUF_SEL", "h", "output"), ("25", "SNS_SCL", "h", "output"), ("26", "SNS_SDA", "h", "bidirectional"),
         ("27", "SPI_MOSI", "h", "output"), ("23", "THERM_N", "h", "input"), ("24", "BAND_A_V1", "h", "output"),
         ("22", "BAND_B_V1", "h", "output")]


def mcu():
    x, y = 330.2, 266.7
    title(260, 196, "pMCU: STM32G071CBU6 (the pod's SYZYGY DNA, the PLL, attenuators, heaters, monitors)", size=2.0)
    m = part("STM32G071", "U407", x, y)
    for n, net, kind, shape in LEFT:
        stub_label(*m.pin(n), net, -1, kind, length=12.7, shape=shape or "bidirectional")
    for n, net, kind, shape in RIGHT:
        stub_label(*m.pin(n), net, +1, kind, length=12.7, shape=shape or "bidirectional")

    # supplies: VDD (100 nF, 1 uF), VBAT joined to it, VREF+ from +3V3 with its own 100 nF and 1 uF
    U.decouple(*m.pin("6"), ["C 100nF", "C 1uF"], [U.nref("C"), U.nref("C")], "+3V3", side=+1)
    bx, by = m.pin("4")
    W((bx, by), (bx, by - 5.08), (m.pin("6")[0], by - 5.08))
    J(m.pin("6")[0], by - 5.08)
    rx, ry = m.pin("5")
    yc = ry - 10.16
    W((rx, ry), (rx - 5.08, ry), (rx - 5.08, ry - 17.78))
    J(rx - 5.08, yc)
    W((rx - 5.08, yc), (rx - 15.24, yc))
    down("C 100nF", rx - 15.24, yc, text="left", drop=0)
    W((rx - 15.24, yc), (rx - 25.4, yc))
    down("C 1uF", rx - 25.4, yc, text="left", drop=0)
    J(rx - 15.24, yc)
    flag("+3V3", rx - 5.08, ry - 17.78)
    gnd(*m.pin("7"))
    note(x - 28, y + 58, "The pMCU answers the carrier's SmartVIO controller at the DNA address R_GA sets (0x31 on Port "
         "B) and keeps the pod quiet until it has seen VIO good: REFBUF_SEL stays high-impedance (no REFCLK, no "
         "P2C_CLK), FF_EN_A / FF_EN_B low (no RF), PLL_CE low.  Firmware: firmware/; registers: docs/INTERFACES.md.", cols=46)
    return m


def telemetry():
    """Rail telemetry on the sensors' I2C bus (SNS_SDA/SNS_SCL, the pMCU's): two INA3221s.  U410 (0x40) reads each
    regulator's rail current through its 50 mohm shunt and the rail's voltage; U411 (0x41) the pod's 5 V input (20 mohm,
    heaters included) and 3.3 V input (50 mohm), and the GNSS LNAs' +2V8_GNSS (rev B: the -3.3 V monitor went with the
    ADRF5040s)."""
    x0, y0 = 114.3, 444.5
    title(x0 - 14, y0 - 22, "Telemetry: every rail's voltage and current (two INA3221 on the sensors' I2C bus)", size=1.6)
    chans = {"U410": [("ISNS_PLL", "+3V3_PLL"), ("ISNS_RF", "+3V3_RF"), ("ISNS_CML", "+2V5_CML")],
             "U411": [("ISNS_5V", "+5V"), ("ISNS_3V3", "+3V3"), ("ISNS_GNSS", "+2V8_GNSS")]}
    for k, (ref, a0) in enumerate((("U410", "GND"), ("U411", "+3V3"))):
        x = x0 + k * 101.6
        u = part("INA3221", ref, x, y0)
        for (pp, pn), (lp, ln) in zip((("12", "11"), ("15", "14"), ("2", "1")), chans[ref]):
            for pin, net in ((pp, lp), (pn, ln)):
                px, py = u.pin(pin)
                if net.startswith("+"):                # the rail's flag further out, clear of the label above it
                    W((px, py), (px - 33.02, py))
                    flag(net, px - 33.02, py)
                elif net == "ISNS_GNSS":               # the GNSS sheet's shunt (rev B)
                    W((px, py), (px - 10.16, py))
                    hier(px - 10.16, py, net, "input", 180)
                else:
                    W((px, py), (px - 10.16, py))
                    label(px - 10.16, py, net, justify="right bottom")
        for pin, net in (("7", "SNS_SDA"), ("6", "SNS_SCL")):
            px, py = u.pin(pin)
            W((px, py), (px + 10.16, py))
            hier(px + 10.16, py, net, "bidirectional", 0)
        ax, ay = u.pin("5")
        W((ax, ay), (ax + 5.08, ay))
        if a0 == "GND":
            gnd(ax + 5.08, ay)
        else:
            flag(a0, ax + 5.08, ay)
        for pin in ("8", "9", "10", "13"):
            U.S.nc(*u.pin(pin))
        U.decouple(*u.pin("4"), ["C 100nF"], ["C%d" % (490 + k)], "+3V3", side=-1)
        vx, vy = u.pin("16")
        W((vx, vy), (vx, vy - 5.08))
        flag("+3V3", vx, vy - 5.08)
        gnd(*u.pin("3"))
        gnd(*u.pin("EP"))
    note(x0 - 10, y0 + 60, "INA3221 U410 (0x40): +3V3_PLL, +3V3_RF and +2V5_CML, each through its 50 mohm (1 %, 50 ppm/C) "
         "after the regulator: the rail's current (40 uV shunt LSB: 0.8 mA) and voltage (8 mV LSB).  U411 (0x41): the 5 V "
         "input through 20 mohm (2 mA LSB; the heaters' 1.3 A as well), the 3.3 V input through 50 mohm, and the GNSS "
         "LNAs' +2V8_GNSS through its 50 mohm on the GNSS sheet (1 mA LSB: eight LNAs of about 5 mA).  Their alert outputs are unused: the pMCU polls them.", cols=70)


def band():
    """The band selects: the pMCU's BAND_A_V1 (PB12), BAND_A_V2 (PC15), BAND_B_V1 (PB10), BAND_B_V2 (PC7).  Rev B
    (PE42540s, gen/bank.py): channel A's are pulled up 100 k (row C, H H), channel B's down (row D, L L).  The switches
    and the V1 inverters are on the band sheet."""
    x0, y0 = 114.3, 304.8
    title(x0 - 14, y0 - 30, "Band select: row A, B, C or D, per channel", size=1.6)
    import bank as BK
    for k, net in enumerate(("BAND_A_V1", "BAND_A_V2", "BAND_B_V1", "BAND_B_V2")):
        x = x0 + k * 25.4
        W((x - 10.16, y0), (x, y0))
        hier(x - 10.16, y0, net, "bidirectional", 180)
        if BK.PULL[net[5]] == "GND":                     # channel B: pulled down (row D, L L)
            down("R 100k", x, y0, text="right", ref="R%d" % (490 + k))
        else:
            up("R 100k", x, y0, "+3V3", text="right", ref="R%d" % (490 + k))      # fixed refs: added late (no renumbering)
    codes = lambda ch: ", ".join("%s %s %s" % (r, *BK.BAND_CODE[ch][r]) for r in BK.ORDER)
    note(x0 - 10, y0 + 20, "PE42540 Table 5 (V1 V2): L L RF1, H L RF2, L H RF3, H H RF4.  The first switch of each channel "
         "takes these, the second V1's inverse and V2 itself (the band sheet).  Channel A: %s (pulled up: row C).  Channel B "
         "(mirrored): %s (pulled down: row D).  PC15 and PC7 were LED_TX and REF_FILTB: the TX LED shows TX_EN_3V3 itself, "
         "and the LTC6957's FILTB stays high (only FILTA is ever switched)." % (codes("A"), codes("B")), cols=70)


def pulls_and_monitors():
    """The pulls the pMCU's reset state relies on, the rail monitors its ADC reads, the LEDs, the Tag-Connect."""
    x0, y0 = 411.48, 213.36
    title(x0 - 4, y0 - 17, "Pulls (the state before the pMCU runs), rail monitors, LEDs, SWD", size=1.6)
    pulls = [("PLL_CE", "h", "R 100k", "GND"), ("PLL_CSB", "h", "R 10k", "+3V3_PLL"), ("ATTA_LE", "h", "R 10k", "GND"),
             ("ATTB_LE", "h", "R 10k", "GND"), ("FF_EN_A", "h", "R 100k", "GND"), ("FF_EN_B", "h", "R 100k", "GND"),
             ("R_GA", "l", "R 10k", "+3V3"), ("S_ALERT_N", "l", "R 10k", "VIO")]
    for k, (net, kind, key, to) in enumerate(pulls):
        x = x0 + k * 22.86
        y = y0 + (12.7 if to == "GND" else 0)
        W((x - 10.16, y), (x, y))
        if kind == "h":
            hier(x - 10.16, y, net, "bidirectional", 180)
        else:
            label(x - 10.16, y, net, justify="right bottom")
        if to == "GND":
            down(key, x, y, text="right")
        else:
            up(key, x, y, to, text="right")
    # the detectors' outputs into the ADC through 1 k: the STM32's bootloader drives PA2 as USART2 TX, and 1 k keeps
    # that from pushing more than 3 mA into a detector's output (rev B: the ADL5904's VRMS)
    yd = y0 + 38.1
    for k, (net, adc) in enumerate((("DET_A", "DET_A_ADC"), ("DET_B", "DET_B_ADC"))):
        x = x0 + k * 45.72
        hier(x - 10.16, yd, net, "input", 180)
        a, b = series("R 1k", x, yd)
        W((x - 10.16, yd), a)
        W(b, (b[0] + 7.62, yd))
        label(b[0] + 7.62, yd, adc)
    # rail monitors: each rail through its divider into a label the ADC reads
    mons = [("+5V", "R 20k", "MON_5V"), ("+3V3_PLL", "R 10k", "MON_3V3_PLL"), ("+3V3_RF", "R 10k", "MON_3V3_RF"),
            ("+2V5_CML", "R 10k", "MON_2V5_CML"), ("VIO", "R 10k", "VIO_MON")]
    ym = y0 + 76.2
    for k, (rail, rtop, net) in enumerate(mons):
        x = x0 + k * 30.48
        if rail in ("+3V3_PLL", "+3V3_RF"):
            # their pMCU pins went to the fourth heater loop (HEAT4_I on PA5) and S_ALERT_N (PA6, whose pin PA11 is
            # TIM1_CH4: HEAT4_SET); the two references are kept unused so that nothing after them renumbers
            U.nref("R"), U.nref("R")
            continue
        up(rtop, x, ym, rail, text="left")
        down("R 10k", x, ym, text="left")
        J(x, ym)
        W((x, ym), (x + 12.7, ym))
        label(x + 12.7, ym, net)
    note(x0 - 4, ym + 26, "Rail monitors: +5V through 20 k / 10 k, +2V5_CML and VIO through 10 k / 10 k, into the pMCU's "
         "ADC (3.3 V reference).  Out of range: STATUS bit 6 and ALERT_N.  +3V3_PLL and +3V3_RF are no longer monitored "
         "(their pins drive the fourth heater loop); the PLL's lock and the detectors show either failing.", cols=60)
    # LEDs: the pMCU's PC13-PC15 (3 mA pins) through 1 k: ~1.5 mA
    yl = ym + 48.26
    for k, (net, what) in enumerate((("LED_LOCK", "LOCK"), ("LED_HEAT", "HEAT"), ("TX_EN_3V3", "TX"))):
        y = yl + k * 10.16
        W((x0 - 10.16, y), (x0, y))
        label(x0 - 10.16, y, net, justify="right bottom")
        a, b = series("R 1k", x0 + 5.08, y)
        W((x0, y), a)
        an, ca = U.diode("LED_R", U.nref("D"), b[0] + 7.62, y)
        W(b, an)
        W(ca, (ca[0] + 2.54, y))
        gnd(ca[0] + 2.54, y)
        U.S.text(ca[0] + 6, y + 0.5, what, size=1.27)
    # Tag-Connect TC2030 (SWD) and NRST
    xt, yt = x0 + 101.6, yl + 2.54
    tg = part("TAGCONNECT", "J403", xt, yt, value="TC2030 SWD")
    p1, p3, p5 = tg.pin("1"), tg.pin("3"), tg.pin("5")
    W(p1, (p1[0] - 7.62, p1[1]))
    flag("+3V3", p1[0] - 7.62, p1[1])
    W(p3, (p3[0] - 15.24, p3[1]))
    label(p3[0] - 15.24, p3[1], "NRST", justify="right bottom")
    W(p5, (p5[0] - 2.54, p5[1]))
    gnd(p5[0] - 2.54, p5[1])
    for n, net in (("2", "SWDIO"), ("4", "SWCLK")):
        px, py = tg.pin(n)
        W((px, py), (px + 10.16, py))
        label(px + 10.16, py, net)
    U.S.nc(*tg.pin("6"))
    J(p3[0] - 10.16, p3[1])
    down("C 100nF", p3[0] - 10.16, p3[1], text="left") if False else None


def mounting():
    for k in range(4):
        h = part("HOLE" if k < 2 else "HOLE_M2", "H%d" % (k + 1), 30.48 + k * 12.7, 368.3, value="M3" if k < 2 else "M2")
        gnd(*h.pin("1"))
    U.S.text(22, 358, "Mounting holes, plated and grounded: two M3 by the connector (SYZYGY figure 6), two M2 between the jacks", size=1.27)


def build(S):
    U.begin(S, ref_base=400)
    title(20, 18, "Control: the SYZYGY connector, power, and the pod's microcontroller", size=3.0)
    j = connector()
    tx_en(j)
    pps_in()
    power()
    mcu()
    pulls_and_monitors()
    band()
    telemetry()
    mounting()
    import sch_telem
    sch_telem.control(None)
    U.pwr_flag(84.0, 162.0) if False else None
