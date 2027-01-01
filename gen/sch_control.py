"""The control sheet (A1): what the pod gets from the Brain-1 and gives back, and its slow side.

    row 1   the carrier's 5 V and 3.3 V, each through its fuse or bead and its shunt; the three TPS7A94 regulators; PPS IN
    row 2   J1, the SYZYGY connector; the microcontroller (the "pMCU"); the lines by which the carrier governs it; the state
            every line has before it runs; the rails and levels it watches
    row 3   the two 16-bit converters that watch the flip-flops; the TELEM port; TRIG OUT
    row 4   the slow converter; air and motion; two thermometers; P2C_CLK's bias; test pads, holes

Every section is a circuit drawn with wires in a frame of its own (docs/SCHEMATIC_STYLE.md section 5); the connector's and the
microcontroller's pins meet their circuits by name.  docs/INTERFACES.md is the pin map this sheet draws.  References 4xx
(J1 is the connector; U904 and U905 the TELEM buffers; U514 and U515 two of the TMP1075s), written out: the board is placed by them.

Why the circuit is as it is, where the boxes have no room for it:
- U404 and U405 are fed from +5V_SZG, ahead of F401 (DECISIONS A11): a tripped fuse drops only the heaters, and ISNS_5V reads
  the fuse's own current.  Heater group 1 has its own feed, +3V3_HEAT, tied to +3V3_SZG by NT401 on J1 pin 40's pad, so that it
  shares no copper with FB401's branch.
- U406 senses remotely: SNS_CML runs on its own to R481 (100 ohm) at the sense point beside U103; C480 (1 uF, SNS to OUT) keeps
  the loop's fast path at the regulator.  16.7 k sets 2.505 V there: the ADCLK944 93 mV above its minimum, the NB7V52M 83 mV below
  its maximum.
- S_TX_EN's pull-down is 1 k: the FPGA's pull-ups during configuration (up to 330 uA) reach only 0.33 V.
- The TELEM port's pull-ups on the autopilot's lines go to +3V3, not VIO: a live autopilot could otherwise lift VIO before SmartVIO turns
  it on.  C424 is not fitted since RC3.1: it stands under the front of the mated TELEM plug (mech/plug_check.py).
- TRIG OUT's 68 ohm: 33 ohm drew 53-73 mA into a short, past the gate's 50 mA; 68 ohm still gives about 1.4 V into 50 ohm.
- PC13, PC14 and PC15 may not source a LED's current (DS12232, note 1 of the pin table): LOCK hangs from +3V3 and PC13 sinks it.
- The band switches (PE42540 Table 5, V1 V2): L L RF1, H L RF2, L H RF3, H H RF4 (gen/bank.py has each channel's codes).
- NRST has the 100 nF that ST asks for (C435); on the board it stands at the chip's pin.

Older revisions (RC2.1, rc3_1 to rc3_10) are drawn by this file as it stood at c9bd78d; their netlists are frozen in
build/rc3/frozen_hw_rc3_N.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import sch_util as U
import sch_frames as F
import sch_tiles as T
from sch_util import G, part, vpart, gnd, flag, W, J, down, up, series
from sch_frames import lie, stand, hang, pull, dec, nm, port

POW = json.load(open(os.path.join(os.path.dirname(HERE), "build", "budget.json")))["power"]
TXT = 1.9


def hier(x, y, name, shape, rot):
    U.S.hlabel(x, y, name, shape=shape, rot=rot)


def bus(pin, d, net, dx=20.32):
    """A pin's own piece of the sensors' bus: its label `dx` to the left (d = -1) or the right (d = 1)."""
    W(pin, (pin[0] + d * dx, pin[1]))
    hier(pin[0] + d * dx, pin[1], net, "bidirectional", 180 if d < 0 else 0)


def tpad(ref, x, y, value, hang=False):
    """A test pad with its pin at (x, y): standing on the wire, or hanging under it."""
    if hang:
        return part("TP1", ref, x, y, rot=180, value=value, ref_at=(x + 1.9, y + 3.81), val_at=(x + 1.9, y + 5.08), fsize=1.0)
    return part("TP1", ref, x, y, value=value, ref_at=(x + 1.9, y - 3.81), val_at=(x + 1.9, y - 2.54), fsize=1.0)


# J1's S lines.  Netlist revision 9 re-assigned them so that on the board each line leaves the connector toward where it
# goes (docs/LAYOUT.md); the first map is RC2.1's.  The SYZYGY standard fixes the rest; S17 stays unconnected.
J1_S_RC21 = {"S_TX_EN": "14", "S_ALERT_N": "16", "S_RX_SEL": "17", "S_GNSS_EN": "18", "S_REF_MON": "19", "S_TRIG": "20",
             "S_F9PB_SDA": "21", "S_F9PA_SDA": "22", "S_FC_TX": "23", "S_FC_RX": "24", "S_FC_RTS": "25", "S_PPS_F9P": "26",
             "S_FC_CTS": "27", "S_PPS": "28", "S_F9PA_SCL": "29", "S_F9PB_SCL": "30", "S_PPS_F9PB": "31"}
J1_S_RC3 = {"S_FC_TX": "14", "S_FC_RTS": "16", "S_ALERT_N": "17", "S_FC_CTS": "18", "S_TX_EN": "19", "S_FC_RX": "20",
            "S_PPS": "21", "S_GNSS_EN": "22", "S_REF_MON": "23", "S_RX_SEL": "24", "S_PPS_F9PB": "25", "S_PPS_F9P": "26",
            "S_TRIG": "27", "S_F9PA_SDA": "28", "S_F9PB_SCL": "29", "S_F9PA_SCL": "30", "S_F9PB_SDA": "31"}
S_LINE = {"14": 0, "16": 1, "17": 2, "18": 3, "19": 4, "20": 5, "21": 6, "22": 7, "23": 8, "24": 9, "25": 10, "26": 11,
          "27": 12, "28": 13, "29": 14, "30": 15, "31": 16, "32": 17}


def jpin(net):
    """J1's pin for an S line: RC3 revision 9 on, the re-assigned map; before it (and RC2.1), the first one."""
    return (J1_S_RC3 if U.RC3 >= 9 else J1_S_RC21)[net]


def sname(net):
    """'S6' for the S line a net is on (in this revision)."""
    return "S%d" % S_LINE[jpin(net)]


# ------------------------------------------------------------------------------------------------ row 1: power, PPS
def power_in(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "POWER FROM THE BRAIN-1", "5 V and 3.3 V -> fuse or bead -> shunt -> the pod")
    for y, rin, rout, k, sk, caps, net in (
            (y0 + 27.94, "+5V_SZG", "+5V", ("PTC2A", "F401"), ("R 0.02 SNS", "R497"), (("C 22uF", "C407"), ("C 100nF", "C408")), "ISNS_5V"),
            (y0 + 55.88, "+3V3_SZG", "+3V3", ("FB600", "FB401"), ("R 0.05 SNS", "R498"), (("C 10uF", "C409"), ("C 100nF", "C410")), "ISNS_3V3")):
        xf = x0 + 11.43
        flag(rin, xf, y)
        U.pwr_flag(xf - 5.08, y)
        W((xf - 5.08, y), (xf, y))
        J(xf, y)
        a, b = U.hpart(k[0], k[1], xf + 10.16, y, ref_at=(xf + 10.16, y + 5.08), val_at=(xf + 10.16, y + 6.35), fsize=1.27, justify="center")
        W((xf, y), a)
        a2, b2 = lie(sk[0], sk[1], b[0] + 12.7, y, above=False)
        W(b, a2)
        nm(b[0] + 0.5, y, net, size=0.8)
        x1, x2 = b2[0] + 8.89, b2[0] + 20.32
        xr = b2[0] + 3.81
        W(b2, (xr, y), (x1, y), (x2, y))
        J(xr, y)
        flag(rout, xr, y)
        J(x1, y)
        for (ck, cr), xx in zip(caps, (x1, x2)):
            hang(ck, cr, xx, y)
    yt = y0 + 80.01
    xt = x0 + 26.67
    nt = part("NETTIE", "NT401", xt, yt, value="NetTie", in_bom=False, ref_at=(xt, yt - 3.81), val_at=(xt, yt + 3.81), justify="center", fsize=1.0)
    l1, l2 = sorted((nt.pin("1"), nt.pin("2")), key=lambda q: q[0])
    W(l1, (l1[0] - 7.62, yt))
    flag("+3V3_SZG", l1[0] - 7.62, yt)
    W(l2, (l2[0] + 7.62, yt), (l2[0] + 15.24, yt))
    J(l2[0] + 7.62, yt)
    flag("+3V3_HEAT", l2[0] + 7.62, yt)
    U.pwr_flag(l2[0] + 15.24, yt)
    F.at_node(l2[0] + 19.05, yt + 0.6, "heater 1's own copper, from J1's pin on", size=1.27)
    ina("U411", x0 + 144.78, y0 + 46.99, [("ISNS_5V", "+5V"), ("ISNS_3V3", "+3V3"), ("ISNS_GNSS", "+2V8_GNSS")], "+3V3", "C491", "0x41")
    F.foot(fr, [
        ("why", "WHY A FUSE THAT HEALS",
         "Of the pod's %.2f A at 5 V the heaters take %.2f (computed).  They alone stand behind the 2 A PTC: a fault there opens it and stops "
         "neither the Brain-1 nor the clock.  It closes again by itself." % (POW["from_5v_a"], POW["from_5v_a"] - POW["from_5v_without_heaters_a"])),
        ("level", "WHAT THE METER SEES",
         "The INA3221 reads the drop over 20 and 50 milliohm, and over the satellite amplifiers' shunt: 2 mA, 0.8 mA and 0.8 mA a step."),
    ], size=TXT, weights=[1.25, 1])


def ina(ref, x, y, chans, a0, cap, adr):
    """An INA3221 on the sensors' bus.  chans: three (name before the shunt, rail behind it); ISNS_GNSS comes from the GNSS sheet."""
    u = part("INA3221", ref, x, y, ref_at=(x + 7.62, y + 17.78), val_at=(x + 7.62, y + 19.05))
    p = u.pin
    for (pp, pn), (lp, ln) in zip((("12", "11"), ("15", "14"), ("2", "1")), chans):
        a, b = p(pp), p(pn)
        far = lp == "ISNS_GNSS"
        xe = a[0] - (7.62 if far else 15.24)
        W((xe, a[1]), a)
        port(xe, a[1], lp, "input") if far else nm(xe, a[1], lp)
        xe = b[0] - (30.48 if far else 25.4)
        W((xe, b[1]), b)
        flag(ln, xe, b[1])
    for pn, net in (("7", "SNS_SDA"), ("6", "SNS_SCL")):
        W(p(pn), (p(pn)[0] + 5.08, p(pn)[1]))
        port(p(pn)[0] + 5.08, p(pn)[1], net, "bidirectional", side="r")
    a = p("5")
    xa = a[0] + (5.08 if a0 == "GND" else 25.4)
    W(a, (xa, a[1]))
    gnd(xa, a[1]) if a0 == "GND" else flag(a0, xa, a[1])
    F.at_node(a[0] + 8.89, a[1] + 5.08, "address " + adr, size=1.4)
    for n in ("8", "9", "10", "13"):
        U.S.nc(*p(n))
    v, vp = p("4"), p("16")
    yv = v[1] - 6.35
    W(vp, (vp[0], yv), (v[0], yv))
    W(v, (v[0], yv), (v[0], yv - G))
    J(v[0], yv)
    flag("+3V3", v[0], yv - G)
    W((v[0], yv), (v[0] - 10.16, yv))
    hang("C 100nF", cap, v[0] - 10.16, yv, text="left", drop=0)
    U.gnd_row([p("3"), p("EP")])


def rails(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "THREE QUIET RAILS, EACH MEASURED", "the carrier's 5 V and 3.3 V -> linear regulator -> 50 milliohm -> rail")
    y = y0 + 44.45
    for k, (ref, rin, rout, sense, c, r, rns, sh) in enumerate((
            ("U404", "+5V_SZG", "+3V3_PLL", "ISNS_PLL", ("C411", "C412", "C413"), ("R410", "R411"), ("R 22k TF", "R412"), "R494"),
            ("U405", "+5V_SZG", "+3V3_RF", "ISNS_RF", ("C414", "C415", "C416"), ("R413", "R414"), ("R 22k TF", "R415"), "R495"))):
        x = x0 + 38.1 + 104.14 * k
        _, (xr, yo) = T.ldo(ref, x, y, rin, rout, sense, dict(ci=c[0], co=c[1], cns=c[2], rt=r[0], rb=r[1], rns=rns, rsh=sh))
        W((xr, yo), (xr, yo - 5.08))
        flag(rout, xr, yo - 5.08)
        F.at_node(x - 8.89, y0 + 15.24, ("the PLL alone", "meters, attenuators, reference buffer")[k], size=1.4)
    F.at_node(x0 + 237.49, y0 + 15.24, "the flip-flops and their clock", size=1.4)
    ldo_sensed(x0 + 246.38, y - 6.35)
    ina("U410", x0 + 406.4, y + 2.54, [("ISNS_PLL", "+3V3_PLL"), ("ISNS_RF", "+3V3_RF"), ("ISNS_CML", "+2V5_CML")], "GND", "C490", "0x40")
    F.foot(fr, [
        ("why", "WHY MORE REGULATORS",
         "The Brain-1's 5 V and 3.3 V carry the ripple of its converters and its processor.  A PLL turns ripple into jitter, a "
         "flip-flop into level.  So each sensitive group gets a linear regulator that does not switch, and shares it with "
         "nobody noisy."),
        ("part", "ONE RESISTOR SETS THE VOLTAGE",
         "TPS7A9401: 150 uA through 22 k makes 3.30 V, through 16.7 k 2.50 V.  With no divider in the loop its noise does not "
         "grow with the voltage, and 4.7 uF across the resistor quietens it further and starts it softly.  The divider on FB_PG ends the fast part of "
         "that start at 93 to 95 %; lower, and the last part would take a tenth of a second."),
        ("why", "WHY U406 FEELS FROM AFAR",
         "It carries most of the current, and 2.5 V leaves the flip-flops only 0.1 V of room.  SNS_CML brings back the voltage at the "
         "flip-flops' clock buffer (R481), so the drop on the way is made good; C480 keeps the loop quick."),
        ("level", "METERED",
         "The INA3221 reads each 50 milliohm: 0.8 mA a step, and the rail, 8 mV a step.  A current that changes is the first sign of trouble."),
    ], size=TXT)


def ldo_sensed(x, yo):
    """U406, +2V5_CML, its OUT row on yo: a TPS7A9401 that senses remotely.  SNS (pin 8) is its own net, SNS_CML; it runs under the OUT
    bus's end to the node S: C480 up to OUT keeps the loop's fast path at the regulator, R481 (on the board at the sense point beside
    U103) carries it to +2V5_CML.  FB_PG's 13 k stands on OUT's row to the right of S.  The shunt is inside the loop."""
    ref, rin, rout, sref, cin, cout = "U406", "+3V3", "+2V5_CML", "R496", "C417", "C418"
    r_ns, r_hi, r_lo, r_nr, c_nr = "R 16.7k TF 0603", "R416", "R417", "R418", "C419"
    sense = dict(c="C480", r="R481", c2="C482", net="SNS_CML")
    y = yo + 8.89
    u = part("TPS7A94", ref, x, y, ref_at=(x - 8.89, y - 13.97), val_at=(x - 8.89, y - 12.7), justify="left")
    p1, p2, p3 = u.pin("1"), u.pin("2"), u.pin("3")
    xi = p1[0] - 5.08
    for p in (p1, p2, p3):
        W(p, (xi, p[1]))
    yt = p1[1] - 2.54
    W((xi, p3[1]), (xi, yt - 2.54))
    J(xi, p1[1])
    J(xi, p2[1])
    J(xi, yt)
    flag(rin, xi, yt - 2.54)
    W((xi, yt), (xi - 7.62, yt))
    hang("C 10uF", cin, xi - 7.62, yt, text="left", drop=0)
    o9, o10, o8 = u.pin("9"), u.pin("10"), u.pin("8")
    xo = o9[0] + 5.08
    f5 = u.pin("5")
    for p in (o9, o10):
        W(p, (xo, p[1]))
    xs_ = xo + 5.08
    W((xo, o10[1]), (xo, yo), (xs_, yo))
    J(xo, o9[1])
    W(o8, (xs_, o8[1]))
    vpart("C 1uF", sense["c"], xs_, (yo + o8[1]) / 2, text="right", fsize=1.27)
    J(xs_, yo)
    J(xs_, o8[1])
    U.name(o8[0] + 0.5, o8[1], sense["net"], size=1.0)
    nm(xs_ + 1.27, yo, "ISNS_CML")
    a, b = series("R 100", xs_ + 6.35, o8[1], ref=sense["r"], above=False, fsize=1.27)
    W((xs_, o8[1]), a)
    xfl = b[0] + 5.08
    W(b, (xfl, o8[1]))
    flag(rout, xfl, o8[1])
    xf_ = xo + 25.4
    xc1, xc2 = xo + 33.02, xo + 45.72
    W((xs_, yo), (xf_, yo), (xc1, yo), (xc2, yo))
    J(xf_, yo)
    J(xc1, yo)
    W((xf_, yo), (xf_, o8[1]))
    vpart("R 13k", r_hi, xf_, o8[1] + 3.81, text="left", fsize=1.27)
    W(f5, (xf_, f5[1]))
    J(xo, f5[1])
    hang("R 1.2k", r_lo, xo, f5[1])          # 94 % of 2.505 V: sim/ldo_start.py
    hang("C 10uF", cout, xc1, yo, drop=0)
    hang("C 10uF", sense["c2"], xc2, yo, drop=0)
    a, b = lie("R 0.05 SNS", sref, xo + 58.42, yo, above=False)
    W((xc2, yo), a)
    J(xc2, yo)
    xr = b[0] + 10.16
    W(b, (xr, yo), (xr + 5.08, yo))
    flag(rout, xr, yo)
    J(xr, yo)
    U.pwr_flag(xr + 5.08, yo)
    U.S.nc(*u.pin("4"))
    # NR/SS
    nx, ny = u.pin("7")
    yn = ny + 2.54
    W((nx, ny), (nx, yn), (nx - 7.62, yn))
    J(nx, yn)
    hang(r_ns, r_nr, nx, yn, drop=0)
    hang("C 4.7uF", c_nr, nx - 7.62, yn, drop=0, text="left")
    W(u.pin("6"), (u.pin("6")[0], yn), (u.pin("EP")[0], yn), u.pin("EP"))
    W((u.pin("EP")[0], yn), (u.pin("EP")[0] + 2.54, yn))
    J(u.pin("EP")[0], yn)
    gnd(u.pin("EP")[0] + 2.54, yn)


def pps_in(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "PPS IN", "one pulse a second -> squared -> microcontroller and FPGA")
    y = y0 + 30.48
    jp = part("SMA", "J402", x0 + 12.7, y, value="PPS IN", mirror="y", ref_at=(x0 + 7.62, y - 8.89), val_at=(x0 + 7.62, y - 5.08))
    gnd(*jp.pin("2"))
    s = jp.pin("1")
    x1, x2, x3 = s[0] + 7.62, s[0] + 22.86, s[0] + 35.56
    a, b = lie("R 1k", "R409", x3 + 12.7, y)
    W(s, (x1, y), (x2, y), (x3, y), a)
    for xx, key, ref, kw in ((x1, "ESD", "D401", {}), (x2, "R 49.9", "R407", dict(dnp=True)), (x3, "R 100k", "R408", {})):
        J(xx, y)
        hang(key, ref, xx, y, fs=1.0, **kw)
    u = U.part_at_pin("LVC1G17", "U402", "2", b[0] + 7.62, y, ref_at=(b[0] + 17.78, y + 8.89), val_at=(b[0] + 17.78, y + 10.16), justify="left")
    W(b, u.pin("2"))
    U.S.nc(*u.pin("1"))
    dec(u.pin("5"), "+3V3", [("C 100nF", "C404", 12.7)], dy=5.08)
    gnd(*u.pin("3"))
    o = u.pin("4")
    xk = o[0] + 12.7
    W(o, (xk, y), (xk + 15.24, y))
    J(xk, y)
    nm(o[0] + 0.6, y, "PPS_3V3")
    W((xk + 15.24, y), (xk + 15.24, y - 2.54))
    tpad("TP407", xk + 15.24, y - 2.54, "PPS")
    # down and back to the translator, B at 3.3 V to A at VIO (DIR low)
    yt = y0 + 68.58
    tr = U.part_at_pin("LVC1T45", "U403", "4", x0 + 101.6, yt, ref_at=(x0 + 95.25, yt + 11.43), val_at=(x0 + 95.25, yt + 12.7), justify="left")
    W((xk, y), (xk, yt), tr.pin("4"))
    d = tr.pin("5")
    W(d, (d[0] - 2.54, d[1]), (d[0] - 2.54, d[1] + 5.08))
    gnd(d[0] - 2.54, d[1] + 5.08)
    dec(tr.pin("1"), "VIO", [("C 100nF", "C405", -10.16)], dy=5.08)
    dec(tr.pin("6"), "+3V3", [("C 100nF", "C406", 10.16)], dy=5.08)
    gnd(*tr.pin("2"))
    a = tr.pin("3")
    W(a, (a[0] - 25.4, a[1]))
    nm(a[0] - 25.4, a[1], "S_PPS")
    F.at_node(a[0] - 48.26, a[1] + 0.6, "to the FPGA (%s)" % sname("S_PPS"), size=1.27)
    F.foot(fr, [
        ("why", "THE EDGE THAT SAYS WHEN",
         "The 125 MHz counts time but does not say from when.  This edge from the GPSDO does: the FPGA dates each pattern and each "
         "recording by it."),
        ("part", "HARD TO HURT",
         "Any 3.3 V or 5 V pulse; an empty jack rests low.  U403 brings it to the carrier's voltage and stays open until VIO is up."),
    ], size=TXT)


# ------------------------------------------------------------------------------------ row 2: connector, microcontroller
J1_FIX = {"1": "SZG_SCL", "3": "SZG_SDA", "4": "R_GA", "33": "P2C_CLK_P", "35": "P2C_CLK_N",
          "5": ("RX0_P", "input"), "7": ("RX0_N", "input"), "9": ("RX1_P", "input"), "11": ("RX1_N", "input"),
          "13": ("REFCLK_P", "input"), "15": ("REFCLK_N", "input"), "6": ("TX0_P", "output"), "8": ("TX0_N", "output"),
          "10": ("TX1_P", "output"), "12": ("TX1_N", "output")}
# the S lines that leave this sheet (a hierarchical label at J1's pin) and their shapes
S_OFF_SHEET = {"S_RX_SEL": "output", "S_GNSS_EN": "output", "S_REF_MON": "input", "S_F9PA_SDA": "bidirectional",
               "S_F9PA_SCL": "bidirectional", "S_F9PB_SDA": "bidirectional", "S_F9PB_SCL": "bidirectional",
               "S_PPS_F9P": "input", "S_PPS_F9PB": "input"}


def connector(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "TO THE BRAIN-1", "one 40-pin SYZYGY plug")
    x, y = x0 + w / 2 - 1.27, y0 + 60.96
    j = part("QTH020", "J1", x, y, value="SYZYGY TXR-2 (Brain-1 Port B)", ref_at=(x - 12.7, y - 38.1), val_at=(x - 12.7, y - 36.83), justify="left")
    p = j.pin
    nets = dict(J1_FIX)
    for net, n in J1_S_RC3.items():
        nets[n] = (net, S_OFF_SHEET[net]) if net in S_OFF_SHEET else net
    for n, net in nets.items():
        px, py = p(n)
        s = -1 if px < x else 1
        if isinstance(net, tuple):
            W((px, py), (px + s * 7.62, py))
            hier(px + s * 7.62, py, net[0], net[1], 180 if s < 0 else 0)
        else:
            W((px, py), (px + s * 17.78, py))
            nm(px + s * 17.78, py, net, right=s > 0)
    for n in ("37", "32", "34", "36", "38"):
        U.S.nc(*p(n))
    for n, rail in (("39", "VIO"), ("2", "+5V_SZG"), ("40", "+3V3_SZG")):
        px, py = p(n)
        s = -1 if px < x else 1
        yv = py - (5.08 if n == "2" else 0) + (5.08 if n != "2" else 0)
        W((px, py), (px + s * 7.62, py), (px + s * 7.62, yv), (px + s * 15.24, yv))
        flag(rail, px + s * 15.24, yv)
    gnd(*p("0"))
    F.stack(x0 + 3.81, y0 + 113.03, w - 7.62, [
        ("why", "WHY A PLUG-IN BOARD",
         "The Brain-1 already has the FPGA, the memory and the network.  SYZYGY gives its transceivers a standard plug, so this "
         "board holds only what the signal needs and can be exchanged."),
        ("part", "WHAT CROSSES",
         "TX0, TX1: the two trains of bits, 3.75 Gb/s.  RX0, RX1: the satellites' samples, or the loopback.  REFCLK, P2C_CLK: this board's "
         "clock, to the FPGA.  Seventeen slow lines S0 to S16 at VIO, and 5 V, 3.3 V.  VIO comes only after the Brain-1 has read this board's "
         "name over SZG_SCL and SZG_SDA."),
    ], size=2.2)


# the microcontroller's pins: (pin, net, "h" another sheet's or "l" this sheet's, shape)
LEFT = [("8", "FF_EN_A", "h", "output"), ("9", "FF_EN_B", "h", "output"), ("10", "NRST", "l", None),
        ("38", "PLL_CSB", "h", "output"), ("39", "SPI_SCK", "h", "output"), ("40", "ATTA_LE", "h", "output"),
        ("41", "PLL_MUXOUT", "h", "input"), ("30", "REF_FILTA", "h", "output"), ("31", "BAND_B_V2", "h", "output"),
        ("1", "LED_LOCK", "l", None), ("2", "REFBUF_SEL", "h", "output"), ("3", "BAND_A_V2", "h", "output")]
RIGHT = [("11", "R_GA", "l", None), ("12", "VIO_MON", "l", None), ("13", "DET_A_ADC", "l", None), ("14", "DET_B_ADC", "l", None),
         ("15", "MON_5V", "l", None), ("16", "HEAT4_I", "h", "input"), ("17", "S_ALERT_N", "l", None),
         ("18", "MON_2V5_CML", "l", None), ("28", "HEAT1_SET", "h", "output"), ("33", "HEAT4_SET", "h", "output"),
         ("29", "HEAT2_SET", "h", "output"), ("34", "TX_EN_3V3", "l", None), ("32", "HEAT3_SET", "h", "output"),
         ("35", "SWDIO", "l", None), ("36", "SWCLK", "l", None), ("37", "PPS_3V3", "l", None),
         ("19", "HEAT1_I", "h", "input"), ("20", "HEAT2_I", "h", "input"), ("21", "HEAT3_I", "h", "input"),
         ("42", "ATTB_LE", "h", "output"), ("43", "PLL_CE", "h", "output"), ("44", "PLL_SYNC", "h", "output"),
         ("45", "SZG_SCL", "l", None), ("46", "SZG_SDA", "l", None), ("47", "PLL_SYSREFREQ", "h", "output"),
         ("48", "HEAT_ARM", "h", "output"), ("25", "SNS_SCL", "h", "output"), ("26", "SNS_SDA", "h", "bidirectional"),
         ("27", "SPI_MOSI", "h", "output"), ("23", "THERM_N", "h", "input"), ("24", "BAND_A_V1", "h", "output"),
         ("22", "BAND_B_V1", "h", "output")]


def mcu(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "THE MICROCONTROLLER", "the Brain-1 asks -> it sets, holds, watches")
    x, y = x0 + 68.58, y0 + 85.09
    m = part("STM32G071", "U407", x, y, ref_at=(x + 5.08, y + 50.8), val_at=(x + 5.08, y + 52.07))
    for pins, s in ((LEFT, -1), (RIGHT, 1)):
        for n, net, kind, shape in pins:
            px, py = m.pin(n)
            if kind == "h":
                W((px, py), (px + s * 7.62, py))
                hier(px + s * 7.62, py, net, shape, 180 if s < 0 else 0)
            else:
                W((px, py), (px + s * 17.78, py))
                nm(px + s * 17.78, py, net, right=s > 0, size=1.0)
    v, vb, vr = m.pin("6"), m.pin("4"), m.pin("5")
    yv = v[1] - 6.35
    W(vb, (vb[0], yv), (v[0], yv))
    W(v, (v[0], yv), (v[0], yv - G))
    flag("+3V3", v[0], yv - G)
    J(v[0], yv)
    W((v[0], yv), (v[0] + 12.7, yv), (v[0] + 25.4, yv), (v[0] + 38.1, yv))
    J(v[0] + 12.7, yv)
    J(v[0] + 25.4, yv)
    hang("C 100nF", "C420", v[0] + 12.7, yv, drop=0)
    hang("C 1uF", "C421", v[0] + 25.4, yv, drop=0)
    hang("C 10uF", "C448", v[0] + 38.1, yv, drop=0)
    xr = vr[0] - 5.08
    W(vr, (xr, vr[1]), (xr, yv), (xr, yv - G))
    J(xr, yv)
    flag("+3V3", xr, yv - G)
    W((xr, yv), (xr - 11.43, yv), (xr - 24.13, yv))
    J(xr - 11.43, yv)
    hang("C 100nF", "C422", xr - 11.43, yv, text="left", drop=0)
    hang("C 1uF", "C423", xr - 24.13, yv, text="left", drop=0)
    gnd(*m.pin("7"))
    xb = x + 59.69
    F.stack(xb, y0 + 11.43, fr[2] - xb - 3.81, [
        ("why", "WHY A CHIP OF ITS OWN",
         "The Brain-1 may be off, starting or being reprogrammed.  This one runs within milliseconds and has one job: heaters, clock and "
         "levels in hand, the transmitter silent until it is asked."),
        ("why", "ITS TWO JOBS ON ONE BUS",
         "SYZYGY asks every pod for its name and its voltage at address 0x31.  The same chip answers there and offers its registers behind "
         "it: one bus, no extra part."),
        ("part", "ITS OWN BUSES",
         "SPI sets the PLL and both attenuators, a latch line each.  I2C (SNS) collects the pod's sensors and meters."),
        ("part", "FOUR HEATERS",
         "For each a SET output and a current input I (heat sheet).  HEAT_ARM lets them run; THERM_N is the thermostat's word, which needs no "
         "firmware."),
        ("part", "STM32G071",
         "48 pins, 12-bit converter, timers that date the PPS.  Pin map: docs/INTERFACES.md."),
    ], size=2.3)


def governed(x0, y0, w, h):
    """What the carrier does to the microcontroller: TX_EN through its translator, the address resistor, ALERT_N; and the bench's pads."""
    fr = F.frame(x0, y0, w, h, "PERMISSION, ADDRESS, ALARM", "and the pads for a programmer")
    y = y0 + 35.56
    u = U.part_at_pin("LVC1T45", "U401", "3", x0 + 55.88, y, ref_at=(x0 + 58.42, y + 12.7), val_at=(x0 + 58.42, y + 13.97), justify="left")
    a = u.pin("3")
    xl, xp = x0 + 7.62, x0 + 27.94
    W((xl, y), (xp, y), a)
    nm(xl, y, "S_TX_EN")
    J(xp, y)
    hang("R 1k", "R405", xp, y, text="left")
    d = u.pin("5")
    W(d, (d[0] - 2.54, d[1]), (d[0] - 2.54, d[1] + 6.35), (d[0] - 10.16, d[1] + 6.35))
    flag("VIO", d[0] - 10.16, d[1] + 6.35)
    dec(u.pin("1"), "VIO", [("C 100nF", "C402", -10.16)], dy=5.08)
    dec(u.pin("6"), "+3V3", [("C 100nF", "C403", 10.16)], dy=5.08)
    gnd(*u.pin("2"))
    b = u.pin("4")
    xq, xh = b[0] + 7.62, b[0] + 15.24
    W(b, (xq, y), (xh, y))
    J(xq, y)
    hang("R 10k", "R406", xq, y)
    hier(xh, y, "TX_EN_3V3", "output", 0)
    # the address resistor and the alarm
    yr = y0 + 76.2
    for xx, ref, rail, net in ((x0 + 15.24, "R425", "+3V3", "R_GA"), (x0 + 60.96, "R426", "VIO", "S_ALERT_N")):
        pull("R 10k", ref, xx, yr, rail)
        W((xx, yr), (xx + 20.32, yr))
        nm(xx + 20.32, yr, net, right=True)
    F.at_node(x0 + 12.7, yr + 3.81, "this port's address: 0x31", size=1.27)
    F.at_node(x0 + 58.42, yr + 3.81, "low: something is out of range", size=1.27)
    # the programming pads
    yn = y0 + 101.6
    t = U.part_at_pin("TAGCONNECT", "J403", "3", x0 + 55.88, yn, value="TC2030 SWD", ref_at=(x0 + 55.88, yn - 7.62), val_at=(x0 + 55.88, yn - 6.35))
    xk = x0 + 25.4
    W((x0 + 10.16, yn), (xk, yn), t.pin("3"))
    nm(x0 + 10.16, yn, "NRST")
    J(xk, yn)
    hang("C 100nF", "C435", xk, yn)
    p1, p5 = t.pin("1"), t.pin("5")
    W((p1[0] - 7.62, p1[1]), p1)
    flag("+3V3", p1[0] - 7.62, p1[1])
    W((p5[0] - 5.08, p5[1]), p5)
    gnd(p5[0] - 5.08, p5[1])
    for n, net in (("2", "SWDIO"), ("4", "SWCLK")):
        W(t.pin(n), (t.pin(n)[0] + 17.78, t.pin(n)[1]))
        nm(t.pin(n)[0] + 17.78, t.pin(n)[1], net, right=True)
    U.S.nc(*t.pin("6"))
    F.foot(fr, [
        ("why", "NO WORD MEANS NO",
         "TX_EN is the FPGA's permission to transmit.  Pulled low on both sides of the translator: a Brain-1 that is absent, blank or without "
         "VIO leaves both outputs silent.  It reaches the flip-flops' gates by wire, past the firmware."),
        ("part", "1 k, NOT 10 k",
         "While an FPGA loads, its pins pull up with as much as 330 uA.  Over 1 k that is 0.33 V, still a clear low."),
    ], size=TXT, weights=[1.3, 1])


def safe(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "BEFORE IT RUNS", "a resistor to the harmless side")
    rows = (("PLL_CE", "R419", "R 100k", "GND", "PLL off: no clock"), ("PLL_CSB", "R420", "R 10k", "+3V3_PLL", "PLL not listening"),
            ("ATTA_LE", "R421", "R 10k", "GND", "attenuator A keeps its value"), ("ATTB_LE", "R422", "R 10k", "GND", "attenuator B too"),
            ("FF_EN_A", "R423", "R 100k", "GND", "flip-flop A in reset"), ("FF_EN_B", "R424", "R 100k", "GND", "flip-flop B in reset"),
            ("BAND_A_V1", "R490", "R 100k", "+3V3", ""), ("BAND_A_V2", "R491", "R 100k", "+3V3", "channel A on row C"),
            ("BAND_B_V1", "R492", "R 100k", "GND", ""), ("BAND_B_V2", "R493", "R 100k", "GND", "channel B on row D"))
    import bank as BK
    assert (BK.PULL["A"], BK.PULL["B"]) == ("+3V3", "GND") and "".join(BK.BAND_CODE["A"]["C"]) == "HH" and "".join(BK.BAND_CODE["B"]["D"]) == "LL"
    xl = x0 + 26.67
    for k, (net, ref, key, to, say) in enumerate(rows):
        y = y0 + 20.32 + 11.43 * k
        a, b = lie(key, ref, xl + 12.7, y, pin1="l" if to == "GND" else "r")
        W((xl, y), a)
        port(xl, y, net, "output")
        W(b, (b[0] + 5.08, y))
        gnd(b[0] + 5.08, y) if to == "GND" else flag(to, b[0] + 5.08, y)
        if say:
            F.at_node(b[0] + 16.51, y + 0.6, say, size=1.4)
    F.foot(fr, [
        ("why", "NO LINE LEFT TO CHANCE",
         "For its first moments, and through every reset, the chip's pins float.  Each line that could "
         "let something out has a resistor that decides instead: no clock, no bits, a filter in the path."),
    ], size=TXT)


def monitors(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "WHAT IT SEES, WHAT IT SHOWS", "")
    xl = x0 + 17.78
    for k, (net, ref) in enumerate((("DET_A", "R427"), ("DET_B", "R428"))):
        y = y0 + 22.86 + 11.43 * k
        a, b = lie("R 1k", ref, xl + 15.24, y)
        W((xl, y), a)
        port(xl, y, net, "input")
        W(b, (b[0] + 25.4, y))
        nm(b[0] + 25.4, y, net + "_ADC", right=True)
    ym = y0 + 63.5
    for k, (rail, key, rt, rb, net) in enumerate((("+5V", "R 20k", "R429", "R430", "MON_5V"), ("+2V5_CML", "R 10k", "R435", "R436", "MON_2V5_CML"),
                                                  ("VIO", "R 10k", "R437", "R438", "VIO_MON"))):
        x = x0 + 15.24 + 46.99 * k
        pull(key, rt, x, ym, rail, text="left")
        hang("R 10k", rb, x, ym, text="left")
        J(x, ym)
        W((x, ym), (x + 20.32, ym))
        nm(x + 20.32, ym, net, right=True)
    y = y0 + 90.17
    d = part("LED_R", "D402", xl + 35.56, y, rot=0, ref_at=(xl + 33.02, y - 3.81), hide_value=True, fsize=1.0)
    a, b = lie("R 1k", "R439", xl + 17.78, y)
    W((xl - 7.62, y), a)
    nm(xl - 7.62, y, "LED_LOCK")
    W(b, d.pin("1"))
    q = d.pin("2")
    W(q, (q[0] + 7.62, y))
    flag("+3V3", q[0] + 7.62, y)
    F.at_node(xl + 58.42, y + 0.6, "LOCK: the PLL holds (lit when low)", size=1.4)
    y += 12.7
    a, b = lie("R 1k", "R441", xl + 17.78, y)
    an, ca = U.diode("LED_R", "D404", xl + 35.56, y)
    W((xl - 7.62, y), a)
    nm(xl - 7.62, y, "TX_EN_3V3")
    W(b, an)
    W(ca, (ca[0] + 5.08, y))
    gnd(ca[0] + 5.08, y)
    F.at_node(xl + 58.42, y + 0.6, "TX: bits may leave", size=1.4)
    F.foot(fr, [
        ("why", "WHY WATCH THE SUPPLIES",
         "A rail out of range raises an alarm (ALERT_N) and a bit in the status word.  VIO is watched for another reason: until it is good, no "
         "clock goes back to the Brain-1 and the outputs stay shut."),
        ("part", "WHY 1 k AT THE METERS",
         "The chip's loader drives one of these pins as an output.  1 k keeps that from pushing more than 3 mA into a detector.  The dividers "
         "bring 5 V to 1.67 V, 2.5 V to 1.25 V."),
        ("part", "TWO LAMPS",
         "Its pin may sink a lamp's current but not feed it: LOCK is lit when low.  TX hangs on TX_EN itself, so it cannot lie."),
    ], size=TXT, weights=[1.15, 1.15, 1])


# ------------------------------------------------------------------------------ row 3: levels, the autopilot, the trigger
LEVEL = {"A": dict(u="U416", strap="scl", addr="0x47", c_a="C436", c_d="C437", c_det="C438", c_cml="C439",
                   c_ref="C440", c_pair="C441", r_det="R457", r_cml="R458", r_top="R459", r_ref="R460"),
         "B": dict(u="U417", strap="sda", addr="0x46", c_a="C442", c_d="C443", c_det="C444", c_cml="C445",
                   c_ref="C446", c_pair="C447", r_det="R461", r_cml="R462", r_top="R463", r_ref="R464")}


def level_adc(lane, x, y):
    """One lane's 16-bit converter, beside that lane's transmit flip-flop in the heated zone, on the sensors' bus.  It
    reads the flip-flop's thermometer (an NTC under the chip), a Kelvin tap of +2V5_CML at the flip-flop's VCC pin, and
    the lane's output detector.  The pMCU's 12-bit readings stay (DET_A and DET_B on PA2/PA3, MON_2V5_CML on PA7).  The
    two lanes are one drawing."""
    d = LEVEL[lane]
    u = part("ADS112C04", d["u"], x, y, ref_at=(x + 3.81, y - 31.75), val_at=(x + 6.35, y + 31.75))
    (px, yp), (_, yn), (rpx, yr), (rnx, yrn) = u.pin("9"), u.pin("8"), u.pin("7"), u.pin("6")
    xl = px - 60.96
    # the thermometer: +3V3_RF, 100 k, the NTC (under the flip-flop), 200 k thin film to ground.  AIN0 and AIN1 across
    # the NTC, REFP and REFN across the 200 k: the reading is R_ntc / 200 k, whatever the current
    W((xl, yp), (px, yp))
    hier(xl, yp, "FF_NTC_%s_P" % lane, "passive", 180)
    J(px - 43.18, yp)
    up("R 100k", px - 43.18, yp, "+3V3_RF", text="left", ref=d["r_top"])
    W((xl, yn), (px, yn))
    hier(xl, yn, "FF_NTC_%s_N" % lane, "passive", 180)
    xc = px - 15.24                                         # 10 nF across the pair, at the pins
    U.vpart("C 10nF C0G", d["c_pair"], xc, (yp + yn) / 2, text="right", fsize=1.0)
    W((xc, yp), (xc, (yp + yn) / 2 - 3.81))
    W((xc, (yp + yn) / 2 + 3.81), (xc, yn))
    J(xc, yp)
    J(xc, yn)
    W((rpx, yr), (rpx - 5.08, yr), (rpx - 5.08, yn))        # REFP on the pair's lower line
    J(rpx - 5.08, yn)
    J(px - 30.48, yn)
    down("R 200k TF", px - 30.48, yn, text="right", ref=d["r_ref"])
    J(px - 45.72, yn)
    down("C 10nF C0G", px - 45.72, yn, text="left", ref=d["c_ref"])
    W((rnx, yrn), (rnx - 5.08, yrn))                        # REFN: ground
    gnd(rnx - 5.08, yrn)
    # the Kelvin tap of +2V5_CML: 16.9 k at the flip-flop's VCC pin (signal sheet) into 16.9 k and 100 nF here
    cx, cy = u.pin("5")
    W((xl, cy), (cx, cy))
    hier(xl, cy, "CML_SNS_%s" % lane, "input", 180)
    J(cx - 38.1, cy)
    down("R 16.9k TF", cx - 38.1, cy, text="right", ref=d["r_cml"])
    J(cx - 25.4, cy)
    down("C 100nF", cx - 25.4, cy, text="right", ref=d["c_cml"])
    # the detector's RMS output through 1 k, 100 nF at the pin
    dx_, dy_ = u.pin("4")
    a, b = series("R 1k", dx_ - 49.53, dy_, ref=d["r_det"])
    W((xl, dy_), a)
    hier(xl, dy_, "DET_%s" % lane, "input", 180)
    W(b, (dx_, dy_))
    J(dx_ - 25.4, dy_)
    down("C 100nF", dx_ - 25.4, dy_, text="right", ref=d["c_det"])
    # supplies: AVDD and DVDD on +3V3_RF, 100 nF at each; RESET and A1 strapped to DVDD
    (ax, ay), (vx, vy) = u.pin("10"), u.pin("11")
    yb = ay - 10.16
    (rsx, rsy), (a1x, a1y) = u.pin("1"), u.pin("16")
    xs = rsx + 12.7
    W((ax, ay), (ax, yb))
    W((vx, vy), (vx, yb))
    xf = (ax + vx) / 2
    W((ax - 15.24, yb), (ax, yb), (xf, yb), (vx, yb), (xs, yb), (xs, rsy), (rsx, rsy))
    for jx, jy in ((ax, yb), (vx, yb), (xf, yb)):
        J(jx, jy)
    W((xf, yb), (xf, yb - 2.54))
    flag("+3V3_RF", xf, yb - 2.54)
    down("C 100nF", ax - 15.24, yb, text="left", ref=d["c_a"], drop=0)
    J(vx + 10.16, yb)
    down("C 100nF", vx + 10.16, yb, text="right", ref=d["c_d"], drop=0)
    U.gnd_row([u.pin(n) for n in ("3", "2", "17")])
    # the bus, and the address: A1 on DVDD; A0 on SCL (lane A, 100 0111) or on SDA (lane B, 100 0110)
    (sx, sy), (a0x, a0y), (dax, day) = u.pin("14"), u.pin("15"), u.pin("13")
    W((sx, sy), (sx + 22.86, sy))
    hier(sx + 22.86, sy, "SNS_SCL", "bidirectional", 0)
    W((dax, day), (dax + 22.86, day))
    hier(dax + 22.86, day, "SNS_SDA", "bidirectional", 0)
    ya0 = sy if d["strap"] == "scl" else day
    W((a0x, a0y), (a0x + 7.62, a0y), (a0x + 7.62, ya0))
    J(a0x + 7.62, ya0)
    W((a1x, a1y), (xs, a1y))
    W((xs, rsy), (xs, a1y))
    J(xs, rsy)
    U.S.nc(*u.pin("12"))


def levels(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "IS THE LEVEL TRUE?", "flip-flop's temperature, its supply, its channel's output -> 16 bits, one converter a channel")
    for k, lane in enumerate(("A", "B")):
        x = x0 + 96.52 + 142.24 * k
        level_adc(lane, x, y0 + 66.04)
        F.at_node(x + 19.05, y0 + 78.74, "channel %s\naddress %s" % (lane, LEVEL[lane]["addr"]), size=1.4)
    xb = x0 + 303.53
    F.stack(xb, y0 + 11.43, fr[2] - xb - 3.81, [
        ("why", "WHY THREE READINGS PER CHANNEL",
         "The dish is calibrated against the level we say we sent.  That level hangs on the flip-flop's temperature and supply; "
         "the detector then checks the sum.  All three are recorded with every flight."),
        ("why", "WHY NOT THE MICROCONTROLLER'S OWN CONVERTER",
         "Its 12 bits step by 0.022 dB.  The ADS112C04 steps by 0.0017 dB, has its own reference (5 ppm/C typical), "
         "and stands in the heated zone, like its flip-flop."),
        ("part", "A RATIO, NOT A VOLTAGE",
         "Thermistor and a 200 k thin-film resistor carry the same 10.9 uA, and the converter compares the two: the supply falls out.  "
         "1.2 mK a step.  The 2.5 V is halved by two equal resistors, one of them at the flip-flop's own pin."),
        ("warn", "NOTHING SWITCHES HERE",
         "The thermistor's current is steady and always on.  A pulsed one would write itself into the level it watches."),
    ], size=2.1)


def telem_port(x0, y0, w, h):
    """The Cube Orange's TELEM port (docs/TELEMETRY.md item 13): the Pixhawk connector standard's 6-pin JST GH, a 1:1 cable; the pins are
    named from the autopilot's side, so its TX (2) and RTS (5) come in and its RX (3) and CTS (4) go out."""
    fr = F.frame(x0, y0, w, h, "THE AUTOPILOT", "TELEM port <-> Schmitt buffers <-> the Brain-1")
    c = part("GH6", "J406", x0 + 15.24, y0 + 52.07, value="TELEM", ref_at=(x0 + 7.62, y0 + 38.1), val_at=(x0 + 7.62, y0 + 39.37))
    U.S.nc(*c.pin("1"))
    g6 = c.pin("6")
    W(g6, (g6[0] + 2.54, g6[1]))
    gnd(g6[0] + 2.54, g6[1])
    gnd(*c.pin("MP"))
    xe = x0 + w - 7.62
    y1, y2, y3, y4 = y0 + 25.4, y0 + 43.18, y0 + 62.23, y0 + 80.01
    # in: the autopilot's TX and RTS
    b4 = part("LVC2G17", "U904", x0 + 142.24, (y1 + y2) / 2, ref_at=(x0 + 146.05, (y1 + y2) / 2 + 10.16), val_at=(x0 + 146.05, (y1 + y2) / 2 + 11.43))
    for y, pn, dx, esd, rser, rpu, pi, po, rout, net in ((y1, "2", 5.08, "D405", "R442", "R443", "1", "6", "R444", "FC_TX"),
                                                       (y2, "5", 12.7, "D406", "R445", "R446", "3", "4", "R447", "FC_RTS")):
        s = c.pin(pn)
        xv = s[0] + dx
        W(s, (xv, s[1]), (xv, y))
        xd = x0 + 48.26
        a, b = lie("R 100", rser, xd + 13.97, y)
        W((xv, y), (xd, y), a)
        nm(xv + 0.6, y, net)
        J(xd, y)
        hang("ESD", esd, xd, y, drop=0, fs=1.0)
        xp = b[0] + 17.78
        q = b4.pin(pi)
        xk = q[0] - 7.62
        W(b, (xp, y), (xk, y), (xk, q[1]), q)
        J(xp, y)
        nm(b[0] + 0.6, y, net + "_B")
        pull("R 10k", rpu, xp, y, "+3V3", rise=0, fs=1.0)
        q = b4.pin(po)
        a, b = lie("R 33", rout, q[0] + 20.32, y)
        W(q, (q[0] + 5.08, q[1]), (q[0] + 5.08, y), a)
        nm(q[0] + 5.6, y, net + "_OUT", size=0.8)
        W(b, (xe, y))
        nm(xe, y, "S_" + net, right=True)
    U.decouple(*b4.pin("5"), ["C 100nF"], ["C424"], "VIO", side=+1, pitch=8.89, dy=5.08, dnp=("C424",))
    gnd(*b4.pin("2"))
    # out: to its RX and CTS, right to left
    ym = (y3 + y4) / 2
    b5 = part("LVC2G17", "U905", x0 + 129.54, ym, mirror="y", ref_at=(x0 + 138.43, ym + 7.62), val_at=(x0 + 138.43, ym + 13.97))
    for y, pn, dx, esd, rser, rpu, pi, po, xq, net in ((y3, "3", 20.32, "D407", "R449", "R448", "1", "6", x0 + 167.64, "FC_RX"),
                                                     (y4, "4", 10.16, "D408", "R451", "R450", "3", "4", x0 + 185.42, "FC_CTS")):
        s = c.pin(pn)
        xv = s[0] + dx
        W(s, (xv, s[1]), (xv, y))
        xd = x0 + 58.42
        a, b = lie("R 100", rser, xd + 13.97, y, pin1="r")
        W((xv, y), (xd, y), a)
        nm(xv + 0.6, y, net)
        J(xd, y)
        hang("ESD", esd, xd, y, drop=0, fs=1.0)
        q = b5.pin(po)
        W(b, (q[0] - 5.08, y), (q[0] - 5.08, q[1]), q)
        nm(b[0] + 0.6, y, net + "_OUT", size=0.8)
        q = b5.pin(pi)
        W(q, (q[0] + 5.08, q[1]), (q[0] + 5.08, y), (xq, y), (xe, y))
        J(xq, y)
        pull("R 10k", rpu, xq, y, "VIO", rise=0, fs=1.0)
        nm(xe, y, "S_" + net, right=True)
    U.decouple(*b5.pin("5"), ["C 100nF"], ["C425"], "VIO", side=-1, pitch=8.89, dy=5.08)
    gnd(*b5.pin("2"))
    F.foot(fr, [
        ("why", "WHY TALK TO THE AUTOPILOT",
         "Over MAVLink the Brain-1 learns where the drone is and how it leans, and stores that beside the signal; the pilot's screen shows "
         "whether the transmitter is well."),
        ("part", "TWO BOARDS, TWO SUPPLIES",
         "Either side may be off.  Schmitt buffers at VIO, 100 ohm and an ESD diode at every pin; pull-ups hold an unplugged line idle.  Pin 1, its "
         "5 V, stays open: nothing is taken from the autopilot."),
    ], size=TXT)


def trig_out(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "TRIGGER OUT", "the FPGA -> gate -> MMCX")
    y = y0 + 45.72
    xl = x0 + 7.62
    b = U.part_at_pin("LVC1G17", "U415", "2", xl + 40.64, y, ref_at=(xl + 54.61, y + 10.16), val_at=(xl + 54.61, y + 11.43))
    xn = xl + 20.32
    W((xl, y), (xn, y), b.pin("2"))
    nm(xl, y, "S_TRIG")
    J(xn, y)
    hang("R 10k", "R455", xn, y)
    U.S.nc(*b.pin("1"))
    dec(b.pin("5"), "+3V3", [("C 100nF", "C434", 12.7)])
    gnd(*b.pin("3"))
    o = b.pin("4")
    a, b2 = lie("R 68 1206 0.5W", "R456", o[0] + 16.51, y)
    W(o, a)
    nm(o[0] + 0.6, y, "TRIG_BUF", size=0.8)
    j = U.part_at_pin("MMCX", "J404", "1", b2[0] + 15.24, y, value="TRIG OUT", production="fit", ref_at=(b2[0] + 12.7, y - 6.35), val_at=(b2[0] + 12.7, y - 5.08))
    W(b2, j.pin("1"))
    nm(b2[0] + 0.6, y, "TRIG_OUT", size=0.8)
    gnd(*j.pin("2"))
    F.foot(fr, [
        ("why", "WHY A TRIGGER",
         "A digitizer or a scope on the bench can start on the chirp itself.  The pulse comes from the FPGA: the pattern's start, the pulse per "
         "second, or what a register says."),
        ("part", "68 OHM, HALF A WATT",
         "A shorted plug then draws less than the gate can stand, and a scope's 50 ohm still sees about 1.4 V.  10 k holds it low while the FPGA has "
         "no bitstream."),
    ], size=TXT)


# ------------------------------------------------------------------------------------------------- row 4: the slow senses
def slow_adc(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "THE SLOW CONVERTER", "three voltages -> 12 bits -> I2C")
    y = y0 + 43.18
    u = U.part_at_pin("ADS7128", "U412", "15", x0 + 63.5, y - 12.7, ref_at=(x0 + 85.09, y + 11.43), val_at=(x0 + 85.09, y + 12.7))
    q = u.pin
    for n, net in (("15", "VTUNE_MON"), ("16", "DET_REF"), ("1", "DET_CLK")):
        W((q(n)[0] - 7.62, q(n)[1]), q(n))
        hier(q(n)[0] - 7.62, q(n)[1], net, "input", 180)
    yp = q("6")[1] + 3.81
    for n, ref, dx, net, val in (("2", "TP401", 38.1, "ADC_AIN3", "AIN3"), ("3", "TP402", 20.32, "ADC_AIN4", "AIN4")):
        W(q(n), (q(n)[0] - dx, q(n)[1]), (q(n)[0] - dx, yp))
        nm(q(n)[0] - dx + 0.6, q(n)[1], net, size=0.8)
        tpad(ref, q(n)[0] - dx, yp, val, hang=True)
    for n in ("4", "5", "6", "11", "12"):
        U.S.nc(*q(n))
    av, dv = q("7"), q("10")
    yt = av[1] - 6.35
    W(dv, (dv[0], yt), (av[0], yt))
    W(av, (av[0], yt), (av[0], yt - G))
    flag("+3V3", av[0], yt - G)
    J(av[0], yt)
    W((av[0], yt), (av[0] - 11.43, yt), (av[0] - 24.13, yt))
    J(av[0] - 11.43, yt)
    hang("C 1uF", "C426", av[0] - 11.43, yt, text="left", drop=0)
    hang("C 1uF", "C427", av[0] - 24.13, yt, text="left", drop=0)
    dc = q("8")
    if dc[1] < y:
        W(dc, (dc[0], yt), (dc[0] + 12.7, yt))
        nm(dc[0] + 0.6, yt, "ADC_DECAP", size=0.8)
        hang("C 1uF", "C428", dc[0] + 12.7, yt, drop=0)
    else:
        W(dc, (dc[0], dc[1] + 5.08), (dc[0] - 12.7, dc[1] + 5.08))
        nm(dc[0] - 12.1, dc[1] + 5.08, "ADC_DECAP", size=0.8)
        hang("C 1uF", "C428", dc[0] - 12.7, dc[1] + 5.08, text="left", drop=0)
    bus(q("14"), 1, "SNS_SDA")
    bus(q("13"), 1, "SNS_SCL")
    U.gnd_row([q("9"), q("17")])
    F.foot(fr, [
        ("part", "ADS7128",
         "Eight inputs, 0.81 mV a step: Vtune, the reference's level and the clock's (why: signal sheet, bottom row); two spares on pads.  "
         "Address 0x10."),
    ], size=TXT)


def air_and_motion(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "AIR AND MOTION", "pressure, humidity, temperature; acceleration, rotation")
    y = y0 + 40.64
    x = x0 + 43.18
    b = part("BME688", "U413", x, y, ref_at=(x + 5.08, y + 13.97), val_at=(x + 5.08, y + 15.24))
    p = b.pin
    rows = {n: p(n) for n in "2345"}
    s = -1 if rows["3"][0] < x else 1
    v1, v2 = sorted((p("6"), p("8")))
    yv = v1[1] - 5.08
    W(v2, (v2[0], yv), (v1[0], yv))
    W(v1, (v1[0], yv), (v1[0], yv - G))
    flag("+3V3", v1[0], yv - G)
    J(v1[0], yv)
    J(v2[0], yv)
    W((v2[0], yv), (v2[0] + 11.43, yv))
    hang("C 100nF", "C429", v2[0] + 11.43, yv, drop=0)
    U.gnd_row([p("1"), p("7")])
    bus(p("3"), s, "SNS_SDA")
    bus(p("4"), s, "SNS_SCL")
    c = p("2")
    W(c, (c[0] + s * 6.35, c[1]), (c[0] + s * 6.35, c[1] + 10.16), (c[0] + s * 10.16, c[1] + 10.16))
    flag("+3V3", c[0] + s * 10.16, c[1] + 10.16)
    d = p("5")
    a, b_ = lie("R 10k", "R452", d[0] + s * 13.97, d[1], pin1="l" if s > 0 else "r")
    far = b_ if s > 0 else a
    W(d, a if s > 0 else b_)
    nm(d[0] + s * 0.6, d[1], "BME_SDO", size=0.7, right=s < 0)
    gnd(*far)
    F.at_node(x - 22.86, y + 15.24, "0x76", size=1.4)
    x = x0 + 146.05
    m = part("LSM6DSO", "U414", x, y, ref_at=(x + 10.16, y + 15.24), val_at=(x + 10.16, y + 16.51))
    p = m.pin
    v1, v2 = sorted((p("5"), p("8")))
    yv = v1[1] - 5.08
    W(v2, (v2[0], yv), (v1[0], yv))
    W(v1, (v1[0], yv), (v1[0], yv - G))
    flag("+3V3", v1[0], yv - G)
    J(v1[0], yv)
    J(v2[0], yv)
    W((v2[0], yv), (v2[0] + 11.43, yv), (v2[0] + 24.13, yv))
    J(v2[0] + 11.43, yv)
    hang("C 100nF", "C430", v2[0] + 11.43, yv, drop=0)
    hang("C 100nF", "C431", v2[0] + 24.13, yv, drop=0)
    gnd(*p("6"))
    bus(p("14"), -1, "SNS_SDA", 25.4)
    bus(p("13"), -1, "SNS_SCL", 25.4)
    s0, s1 = p("1"), p("2")
    for q, ref, net, yy, above in ((s0, "R453", "IMU_SA0", s0[1] - 5.08, True), (s1, "R454", "IMU_SDX", s1[1], False)):
        a, b_ = lie("R 10k", ref, q[0] - 19.05, yy, pin1="r", above=above)
        W(q, (q[0] - 2.54, q[1]), (q[0] - 2.54, yy), b_) if yy != q[1] else W(q, b_)
        nm(b_[0] + 0.3, yy, net, size=0.7)
        gnd(*a)
    c = p("3")
    W(c, (c[0] - 2.54, c[1]))
    gnd(c[0] - 2.54, c[1])
    c = p("12")
    W(c, (c[0] - 2.54, c[1]), (c[0] - 2.54, c[1] + 10.16), (c[0] - 7.62, c[1] + 10.16))
    flag("+3V3", c[0] - 7.62, c[1] + 10.16)
    for n in ("4", "9", "10", "11"):
        U.S.nc(*p(n))
    F.at_node(x + 22.86, y + 5.08, "0x6A", size=1.4)
    F.stack(x0 + 191.77, y0 + 11.43, w - 195.58, [
        ("why", "WHY THE AIR",
         "The chirp crosses hundreds of metres of it.  Pressure, humidity and temperature set how fast the wave goes."),
        ("why", "WHY THE MOTION",
         "The antenna's pattern turns with the airframe: tilt and vibration are laid over the data."),
    ], size=TXT)


def temperatures(x0, y0, w, h):
    fr = F.frame(x0, y0, w, h, "TWO THERMOMETERS", "beside the clock; at the 5 V entry")
    y = y0 + 33.02
    for k, (ref, cref, a0, where, adr) in enumerate((("U514", "C432", "SDA", "the clock", "0x50"), ("U515", "C433", "SCL", "5 V in", "0x51"))):
        x = x0 + 34.29 + 66.04 * k
        t = part("TMP1075", ref, x, y, ref_at=(x + 3.81, y + 11.43), val_at=(x + 3.81, y + 12.7))
        p = t.pin
        rail = {"SDA": y + 17.78, "SCL": y + 21.59}
        xs = p("1")[0]
        ends = {"SDA": [xs - 5.08], "SCL": [xs - 2.54]}
        W(p("1"), (xs - 5.08, p("1")[1]), (xs - 5.08, rail["SDA"]))
        W(p("2"), (xs - 2.54, p("2")[1]), (xs - 2.54, rail["SCL"]))
        U.S.nc(*p("3"))
        gnd(*p("4"))
        dec(p("8"), "+3V3", [("C 100nF", cref, 11.43)], dy=5.08)
        x6, x7 = p("6")[0] + 5.08, p("7")[0] + 7.62
        W(p("6"), (x6, p("6")[1]), (x6, rail["SDA"]))
        ends["SDA"].append(x6)
        W(p("7"), (x7, p("7")[1]), (x7, rail[a0]))
        ends[a0].append(x7)
        W(p("5"), (p("5")[0] + 1.27, p("5")[1]))
        gnd(p("5")[0] + 1.27, p("5")[1])
        for net in ("SDA", "SCL"):
            xe = xs - 10.16
            ends[net].append(xe)
            U.line(rail[net], ends[net])
            for x_ in sorted(ends[net])[1:-1]:
                J(x_, rail[net])
            hier(xe, rail[net], "SNS_" + net, "bidirectional", 180)
        F.at_node(x + 13.97, y + 27.94, "%s   %s" % (where, adr), size=1.4)
    F.foot(fr, [
        ("part", "TMP1075",
         "Good to 1 C.  Its address pins, tied to ground, SDA or SCL, give each its own address.  Four more stand on the heat sheet, beside four TMP117."),
    ], size=TXT)


def p2c_bias(x0, y0, w, h):
    """P2C_CLK: the LMK1D1204's LVDS, AC-coupled on the signal sheet: 2 x 49.9 ohm across the pair, the centre at VIO / 3."""
    fr = F.frame(x0, y0, w, h, "THE CLOCK'S LAST STEP", "P2C_CLK -> J1")
    yp, yn = y0 + 19.05, y0 + 59.69
    ym = (yp + yn) / 2
    xl, xr, xj = x0 + 24.13, x0 + 38.1, x0 + w - 5.08
    for y, net in ((yp, "P2C_CLK_P"), (yn, "P2C_CLK_N")):
        W((xl, y), (xr, y), (xj, y))
        hier(xl, y, net, "input", 180)
        nm(xj, y, net, right=True)
        J(xr, y)
    t1, b1 = stand("R 49.9", "R401", xr, yp + 7.62, text="left")
    t2, b2 = stand("R 49.9", "R402", xr, yn - 7.62, text="left")
    W((xr, yp), t1)
    W(b2, (xr, yn))
    W(b1, (xr, ym), t2)
    J(xr, ym)
    xb, xc = xr + 15.24, xr + 30.48
    W((xr, ym), (xb, ym), (xc, ym))
    J(xb, ym)
    pull("R 20k", "R403", xb, ym, "VIO", rise=1.27, fs=1.0)
    hang("R 10k", "R404", xb, ym, drop=1.27, fs=1.0)
    hang("C 100nF", "C401", xc, ym, drop=0, fs=1.0)
    F.foot(fr, [
        ("why", "WHY A BIAS HERE",
         "The capacitors on the signal sheet took the DC away.  100 ohm ends the pair; its centre sits at VIO / 3, 1.1 V, where the FPGA "
         "listens, and at 0 V while VIO is off."),
    ], size=TXT)


def pads_and_holes(x0, y0, w, h):
    F.frame(x0, y0, w, h, "PADS AND HOLES", "")
    rails = (("TP408", "+5V", "5V"), ("TP409", "+3V3", "3V3"), ("TP410", "+3V3_PLL", "3V3 PLL"), ("TP411", "+3V3_RF", "3V3 RF"),
             ("TP412", "+2V5_CML", "2V5 CML"), ("TP413", "+2V8_GNSS", "2V8 GNSS"), ("TP414", "VIO", "VIO"))
    px = (w - 15.24) / 7
    y = y0 + 19.05
    for k, (ref, net, val) in enumerate(rails):
        x = U.kisch.snap(x0 + 7.62 + px * k)
        flag(net, x, y)
        W((x, y), (x, y + 2.54))
        tpad(ref, x, y + 2.54, val, hang=True)
    y = y0 + 39.37
    for k in range(10):                               # one ground pad within a probe's reach of every pad above
        x = U.kisch.snap(x0 + 7.62 + (w - 15.24) / 10 * k)
        tpad("TP%d" % (415 + k), x, y, "GND")
        gnd(x, y)
    y = y0 + 58.42
    for k, (net, ref, val) in enumerate((("SPI_SCK", "TP405", "SCK"), ("SPI_MOSI", "TP406", "MOSI"), ("SNS_SCL", "TP403", "SCL"), ("SNS_SDA", "TP404", "SDA"))):
        x = U.kisch.snap(x0 + 20.32 + 34.29 * k)
        W((x, y), (x + 5.08, y))
        hier(x, y, net, "output" if net.startswith("SPI") else "bidirectional", 180)
        tpad(ref, x + 5.08, y, val)
    y = y0 + 73.66
    for k in range(4):
        x = U.kisch.snap(x0 + 7.62 + 12.7 * k)
        hl = part("HOLE" if k < 2 else "HOLE_M2", "H%d" % (k + 1), x, y, value="M3" if k < 2 else "M2")
        gnd(*hl.pin("1"))
    for k, rail in enumerate(("VIO", "+5V", "+3V3", "GND")):      # ERC's power flags: the rails the carrier drives
        x = U.kisch.snap(x0 + 62.23 + 20.32 * k)
        U.pwr_flag(x, y)
        W((x, y), (x + 7.62, y))
        gnd(x + 7.62, y) if rail == "GND" else flag(rail, x + 7.62, y)
    F.at_node(x0 + 3.81, y0 + h - 5.08, "a pad on every rail and bus, ground beside each; two M3 at the plug, two M2 between the jacks", size=1.27)


def build(S):
    assert U.RC3 == 11, "gen/sch_control.py draws netlist revision 11; older ones: this file at commit c9bd78d"
    U.begin(S, ref_base=400)
    F.head("Control: the plug, the power, the slow side", "What the pod gets from the Brain-1; a microcontroller that sets clock, filters, levels "
           "and heat and keeps the transmitter silent until it is asked; everything that watches.")
    g = 2.54
    y = 27.94
    for h, row in ((118.11, ((power_in, 190.5), (rails, 452.12), (pps_in, None))),
                   (177.8, ((connector, 137.16), (mcu, 223.52), (governed, 134.62), (safe, 144.78), (monitors, None))),
                   (127.0, ((levels, 429.26), (telem_port, 228.6), (trig_out, None))),
                   (92.71, ((slow_adc, 152.4), (air_and_motion, 259.08), (temperatures, 134.62), (p2c_bias, 104.14), (pads_and_holes, None)))):
        x = 15.24
        for f, w in row:
            w = w or 825.5 - x
            f(x, y, w, h)
            x += w + g
        y += h + g
