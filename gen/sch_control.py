"""The control sheet (A0): the SYZYGY connector J1 and what meets it, the power chain, and the pMCU.

Drawn as an expanded block diagram (docs/SCHEMATIC_STYLE.md), every on-sheet connection a wire:

    top band      the power chain, left to right: the carrier's 5 V and 3.3 V, each through its fuse or bead and its
                  shunt, then the three TPS7A94 regulators, each with its shunt; an INA3221 below and to the left of
                  the shunts it reads, its sense inputs wired to the shunts' two ends
    left          the TELEM port (GH-6) and its two buffers, flowing into J1's left pins; the P2C clock's bias
    centre left   J1.  Its S-pins go by wire to what they serve: TX_EN's translator, the PPS chain (below it), TRIG OUT,
                  the pMCU's SmartVIO pins
    centre        the pMCU, mirrored so that ports A and B face the connector.  A pin that leaves the sheet has its
                  hierarchical label at the pin; a pin with a part on it runs out past the labels to its own row
                  (a pull, a divider, a series resistor), fanned out so that no two rows share a part's height
    below         the sensors' I2C bus: two rails from the pMCU, the sensors hanging under them, the rails leaving to
                  the heat sheet at the right; a trunk takes them up to the two INA3221s

References 4xx (J1 is the connector; U904/U905 the TELEM buffers; U514/U515 two of the TMP1075s).  Every reference is
written out: nothing on this sheet is numbered by drawing order.

Joined by name, on purpose (one net): NRST, between the Tag-Connect and the pMCU's PF2: its two pins are on opposite
sides of the pMCU, and a wire would loop round the whole chip through the bus.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import json
_BUD = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "budget.json")))
POW = _BUD["power"]                     # (rails_ma: the same on both boards)


def _pow():
    """This drawing's power block (the consistency audit, 2026-12-09): budget.json's "power" is RC3's, "power_rc21"
    RC2.1's (a budget.json older than 2026-12-09 has only "power", RC2.1's).  Read at draw time: U.RC3 is set after
    this module is imported (gen/schematic.py)."""
    return _BUD["power"] if U.RC3 else _BUD.get("power_rc21", _BUD["power"])
import sch_util as U
from sch_util import G, part, hpart, vpart, gnd, flag, W, J, note, title, series, down, up, hier, tap

T = lambda x, y, s, size=1.27, **kw: U.S.text(x, y, s, size=size, **kw)

# ---- where things are (mm, on the 1.27 grid) -------------------------------------------------------------------
XJ, YJ = 215.9, 425.45                 # J1
XL, XR = XJ - 17.78, XJ + 17.78        # its left and right pin ends
XM, YM = 561.34, 444.5                 # the pMCU (mirrored: ports A and B on the left)
XA, XC = XM - 27.94, XM + 27.94        # its left (PA, PB) and right (PC, PD, PF) pin ends
XF = XA - 40.64                        # left of the pMCU: where the fanned-out rows start (the labels end before it)
XG = XC + 38.1                         # right of the pMCU: the same
XE1, XE2 = 391.16, 393.7               # SZG_SCL's and SZG_SDA's way down to their rows
XD = 347.98                            # PPS_3V3's way up from the PPS chain
Y_SDA, Y_SCL = YM + 68.58, YM + 73.66  # the sensors' I2C rails, under the pMCU
XT_SDA, XT_SCL = 706.12, 701.04        # their trunk up to the INA3221s
YI_SDA, YI_SCL = 173.99, 179.07         # the rails under the INA3221s
Y_INA = 143.51                         # the INA3221s
Y_PWR = 72.39                          # the power chain's row
Y_SENS = 563.88                        # the sensors under the rails
Y_PPS = 546.1                          # the PPS chain
Y_TRIG = 480.06                        # TRIG OUT's chain
Y_LOOP = 485.14                        # S9's way under J1 to the TELEM block


def rs(key, ref, xc, y, above=True, flip=False, off=0.0, **kw):
    """A two-pin part lying on the row y, pin 1 on the left (flip: on the right), its name and value above (or
    below; `off` further out, for a fat body).  Returns (left end, right end)."""
    ra, va = ((xc, y - 5.08 - off), (xc, y - 3.81 - off)) if above else ((xc, y + 3.81 + off), (xc, y + 5.08 + off))
    pl = part(key, ref, xc, y, rot=270 if flip else 90, ref_at=ra, val_at=va, fsize=1.27, justify="center", **kw)
    a, b = sorted(U._pins(pl), key=lambda q: q[0])
    return a, b


def pd(key, ref, x, y, text="right", **kw):
    """A part hanging from (x, y) to ground (pin 1 on top)."""
    return down(key, x, y, ref=ref, text=text, fsize=1.27, **kw)


def pu(key, ref, x, y, rail, text="right", **kw):
    """A part standing on (x, y), `rail`'s flag on top (pin 1 on top)."""
    return up(key, x, y, rail, ref=ref, text=text, fsize=1.27, **kw)


def cap_at(key, ref, x, y, text="right"):
    """A capacitor hanging from (x, y) with no drop (its top pin on the node)."""
    return down(key, x, y, ref=ref, text=text, fsize=1.27, drop=0)


def led(ref, xc, y, what):
    """A status LED lying on the row y, anode on the left, its cathode grounded; `what` it shows written after it.
    Returns the anode's end."""
    d = part("LED_R", ref, xc, y, rot=180, ref_at=(xc - 3.0, y - 3.4), hide_value=True, fsize=1.0)
    gnd(*d.pin("1"))
    T(xc + 7.0, y + 0.6, what)
    return d.pin("2")


def tpad(ref, x, y, value, hang=False, **kw):
    """A test pad with its pin at (x, y): standing on the wire, or hanging under it."""
    if hang:
        return part("TP1", ref, x, y, rot=180, value=value, ref_at=(x + 1.9, y + 3.81), val_at=(x + 1.9, y + 5.08), **kw)
    return part("TP1", ref, x, y, value=value, ref_at=(x + 1.9, y - 3.81), val_at=(x + 1.9, y - 2.54), **kw)


# --------------------------------------------------------------------------------------------- the connector
def connector():
    """J1, its hierarchical labels (the lanes, the clocks, the S-pins that leave the sheet), VIO, the supplies' flags."""
    title(XL - 1.6, YJ - 31.5, "J1: SYZYGY pod connector, Port B", size=1.5)
    j = part("QTH020", "J1", XJ, YJ, value="SYZYGY TXR-2 (Brain-1 Port B)", val_at=(XJ + 2.54, YJ + 28.5))
    pin = j.pin
    for n, name, shape in (("5", "RX0_P", "input"), ("7", "RX0_N", "input"), ("9", "RX1_P", "input"), ("11", "RX1_N", "input"),
                           ("13", "REFCLK_P", "input"), ("15", "REFCLK_N", "input"),
                           ("17", "S_RX_SEL", "output"),             # S2: the RX muxes' mode (GNSS sheet; 10 k down there)
                           ("19", "S_REF_MON", "input"),             # S4: REF_MON (signal sheet)
                           ("21", "S_F9PB_SDA", "bidirectional"),    # S6: F9P B's SDA
                           ("29", "S_F9PA_SCL", "bidirectional"),    # S14: F9P A's SCL
                           ("31", "S_PPS_F9PB", "input")):           # S16: F9P B's TIMEPULSE
        x, y = pin(n)
        W((x, y), (x - 5.08, y))
        hier(x - 5.08, y, name, shape, 180)
    for n, name, shape in (("6", "TX0_P", "output"), ("8", "TX0_N", "output"), ("10", "TX1_P", "output"), ("12", "TX1_N", "output"),
                           ("18", "S_GNSS_EN", "output"),            # S3: the GNSS LNAs on (GNSS sheet; pulled down there)
                           ("22", "S_F9PA_SDA", "bidirectional"),    # S7: F9P A's SDA
                           ("26", "S_PPS_F9P", "input"),             # S11: the ZED-F9P's TIMEPULSE at VIO (GNSS sheet)
                           ("30", "S_F9PB_SCL", "bidirectional")):   # S15: F9P B's SCL
        x, y = pin(n)
        W((x, y), (x + 2.54, y))
        hier(x + 2.54, y, name, shape, 0)
    for n in ("37", "32", "34", "36", "38"):
        U.S.nc(*pin(n))
    # VIO: out of pin 39, down a row and left, clear of the P2C pair above it
    vx, vy = pin("39")
    W((vx, vy), (vx - 2.54, vy), (vx - 2.54, vy + 5.08), (vx - 7.62, vy + 5.08))
    flag("VIO", vx - 7.62, vy + 5.08)
    px, py = pin("2")
    W((px, py), (px + 2.54, py))
    flag("+5V_SZG", px + 2.54, py)
    px, py = pin("40")
    W((px, py), (px + 10.16, py))
    flag("+3V3_SZG", px + 10.16, py)
    gnd(*pin("0"))
    return j


def p2c_bias(j):
    """P2C_CLK: the pair leaves J1 to the left; the N leg drops, 2 x 49.9 ohm stand between the legs, the centre is
    biased at VIO / 3 (20 k / 10 k) and decoupled.  The hierarchical labels are at the block's left."""
    (xp, yp), (xn, yn) = j.pin("33"), j.pin("35")
    yN = yp + 35.56
    xr, xb, xc, xl = 165.1, 154.94, 144.78, 139.7
    W((xp, yp), (xl, yp))
    W((xn, yn), (182.88, yn), (182.88, yN), (xl, yN))
    hier(xl, yp, "P2C_CLK_P", "input", 180)
    hier(xl, yN, "P2C_CLK_N", "input", 180)
    ym = (yp + yN) / 2
    t1, b1 = vpart("R 49.9", "R401", xr, yp + G + 3.81, text="right")
    t2, b2 = vpart("R 49.9", "R402", xr, yN - G - 3.81, text="right")
    W((xr, yp), t1)
    W(b2, (xr, yN))
    W(b1, (xr, ym), t2)
    J(xr, yp)
    J(xr, yN)
    J(xr, ym)
    W((xr, ym), (xb, ym), (xc, ym))
    J(xb, ym)
    pu("R 20k", "R403", xb, ym, "VIO", text="left")
    pd("R 10k", "R404", xb, ym, text="right")
    pd("C 100nF", "C401", xc, ym, text="left")
    note(69.85, yp, "P2C_CLK: the LMK1D1204's LVDS, AC-coupled on the signal sheet, re-biased here: 2 x 49.9 ohm "
         "across the pair (the 100 ohm termination), its centre at VIO / 3 (20 k / 10 k; 1.1 V at VIO 3.3 V, inside "
         "LVDS_25's input range: the FPGA's DIFF_TERM stays FALSE).  With VIO off the bias is 0 V: nothing reaches the "
         "carrier before VIO is good (SYZYGY 2.5).", cols=30, size=1.0)


# ------------------------------------------------------------------------------------------------------ the pMCU
# what each pin carries.  kind: "h" a hierarchical label at the pin (the net leaves the sheet and has no part here);
# anything else is drawn by mcu() itself or by the block that owns the net
SIMPLE_A = [("16", "HEAT4_I", "input"), ("28", "HEAT1_SET", "output"), ("33", "HEAT4_SET", "output"),
            ("29", "HEAT2_SET", "output"), ("32", "HEAT3_SET", "output"), ("19", "HEAT1_I", "input"),
            ("20", "HEAT2_I", "input"), ("21", "HEAT3_I", "input"), ("44", "PLL_SYNC", "output"),
            ("47", "PLL_SYSREFREQ", "output"), ("48", "REFBUF_SEL", "output"), ("23", "THERM_N", "input")]
SIMPLE_C = [("41", "PLL_MUXOUT", "input"), ("30", "REF_FILTA", "output")]
# the fanned-out rows to the left, above the middle (each jogs UP to its own row; the top pin jogs nearest the chip)
UP_A = [("11", -121.92), ("12", -114.3), ("13", -93.98), ("14", -86.36), ("15", -76.2), ("17", -55.88), ("18", -48.26),
        ("34", -27.94)]
# and below the middle (each jogs DOWN; the bottom pin nearest the chip)
DN_A = [("26", None), ("25", None), ("24", 87.63), ("22", 54.61), ("46", 46.99), ("45", 44.45), ("43", 26.67)]


def mcu():
    """U407, mirrored (ports A and B face the connector).  Returns the part and {pin: (x, y)}: where each fanned-out
    row begins, for the blocks that own those nets."""
    title(XM - 60, YM - 136, "pMCU: STM32G071CBU6 (the pod's SYZYGY DNA, the PLL, attenuators, heaters, monitors)", size=2.0)
    m = part("STM32G071", "U407", XM, YM, mirror="y", ref_at=(XM + 17.78, YM - 49.53), val_at=(XM + 3.81, YM + 49.53))
    for n, net, shape in SIMPLE_A:
        if U.RC3 >= 1 and n == "48":
            net = "HEAT_ARM"             # RC3 item 1: PB9 arms the heaters (the heat sheet); REFBUF_SEL moves to PC14
        x, y = m.pin(n)
        W((x, y), (x - 5.08, y))
        hier(x - 5.08, y, net, shape, 180)
    for n, net, shape in SIMPLE_C:
        x, y = m.pin(n)
        W((x, y), (x + 5.08, y))
        hier(x + 5.08, y, net, shape, 0)
    row = {}
    for k, (n, dy) in enumerate(UP_A):
        x, y = m.pin(n)
        xv = XF - 2.54 * k
        W((x, y), (xv, y), (xv, YM + dy))
        row[n] = (xv, YM + dy)
    for k, (n, dy) in enumerate(DN_A):
        x, y = m.pin(n)
        xv = XF - 2.54 * k
        yt = {"26": Y_SDA, "25": Y_SCL}.get(n) or YM + dy
        W((x, y), (xv, y), (xv, yt))
        row[n] = (xv, yt)
    # supplies: VDD (100 nF, 1 uF) with VBAT joined to it; VREF+ from +3V3 with its own 100 nF and 1 uF
    vx, vy = m.pin("6")
    # (RC3 revision 7: Pod layout agent 11's PDN check on r5 found VDD 1.24 ohm at 3.5 kHz, 3.2 dB over: a 10 uF too)
    U.decouple(vx, vy, ["C 100nF", "C 1uF"] + (["C 10uF"] if U.RC3 >= 7 else []), ["C420", "C421", "C448"], "+3V3",
               side=-1, dy=12.7)
    bx, by = m.pin("4")
    W((bx, by), (bx, by - 5.08), (vx, by - 5.08))
    J(vx, by - 5.08)
    rx, ry = m.pin("5")
    xr = rx + 5.08
    W((rx, ry), (xr, ry), (xr, ry - 22.86))
    flag("+3V3", xr, ry - 22.86)
    yc = ry - 12.7
    W((xr, yc), (xr + 10.16, yc), (xr + 20.32, yc))
    J(xr, yc)
    J(xr + 10.16, yc)
    cap_at("C 100nF", "C422", xr + 10.16, yc)
    cap_at("C 1uF", "C423", xr + 20.32, yc)
    gnd(*m.pin("7"))
    return m, row


def smartvio(j, m, row):
    """The connector's own lines to the pMCU: the SmartVIO I2C (SZG_SCL, SZG_SDA: over J1's top, across, and down to
    PB6 / PB7), R_GA (the port's address resistor, read by PA0; 10 k up) and ALERT_N (S1, open drain; 10 k up to VIO)."""
    # SZG_SCL, SZG_SDA
    for n, mp, xu, yo, xe in (("1", "45", XL - 5.08, 381.0, XE1), ("3", "46", XL - 7.62, 378.46, XE2)):
        px, py = j.pin(n)
        tx, ty = row[mp]
        W((px, py), (xu, py), (xu, yo), (xe, yo), (xe, ty), (tx, ty))
    U.name(XR + 33.02, 381.0, "SZG_SCL", size=1.0)
    U.name(XR + 20.32, 378.46, "SZG_SDA", size=1.0)
    # R_GA
    px, py = j.pin("4")
    tx, ty = row["11"]
    xr = XR + 12.7
    W((px, py), (xr, py), (xr, ty), (tx, ty))
    J(320.04, ty)
    pu("R 10k", "R425", 320.04, ty, "+3V3")
    U.name(330.2, ty, "R_GA")
    # ALERT_N
    px, py = j.pin("16")
    tx, ty = row["17"]
    xc = 264.16
    W((px, py), (xc, py), (xc, ty), (tx, ty))
    J(403.86, ty)
    pu("R 10k", "R426", 403.86, ty, "VIO")
    U.name(274.32, ty, "S_ALERT_N")


def tx_en(j, row):
    """S0 (TX_EN, at VIO) through a 74LVC1T45 (A at VIO, B at 3.3 V, DIR high: A to B) to TX_EN_3V3.  1 k pulls S0
    down on the pod (stiff enough that the FPGA's configuration pull-ups, up to 330 uA, cannot lift it), 10 k pulls
    TX_EN_3V3 down: with the carrier off, configuring, or VIO off (the translator's outputs are high-impedance with
    VCCA off) the flip-flops stay reset.  TX_EN_3V3 goes on to the pMCU (PA12), to its LED, and off the sheet."""
    sx, sy = j.pin("14")
    u = U.part_at_pin("LVC1T45", "U401", "3", 304.8, sy, ref_at=(304.8 + 2.54, sy + 10.9), val_at=(304.8 + 12.7, sy + 9.5))
    ax, ay = u.pin("3")
    W((sx, sy), (ax, ay))
    J(274.32, sy)
    pd("R 1k", "R405", 274.32, sy)
    U.name(281.94, sy, "S_TX_EN")              # S0 (docs/INTERFACES.md's name)
    dx, dy = u.pin("5")                        # DIR high: A to B
    W((dx, dy), (dx - 2.54, dy), (dx - 2.54, dy + 5.08), (dx - 10.16, dy + 5.08))
    flag("VIO", dx - 10.16, dy + 5.08)
    U.decouple(*u.pin("1"), ["C 100nF"], ["C402"], "VIO", side=-1, pitch=7.62, dy=5.08)
    U.decouple(*u.pin("6"), ["C 100nF"], ["C403"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*u.pin("2"))
    bx, by = u.pin("4")
    tx, ty = row["34"]
    W((bx, by), (tx, ty))
    J(bx + 10.16, by)
    pd("R 10k", "R406", bx + 10.16, by)
    # off the sheet (the flip-flops' enable gates, signal sheet)
    xh = bx + 20.32
    J(xh, by)
    W((xh, by), (xh, by - 7.62), (xh + 2.54, by - 7.62))
    hier(xh + 2.54, by - 7.62, "TX_EN_3V3", "output", 0)
    # its LED
    xl = bx + 33.02
    yl = by + 17.78
    J(xl, by)
    W((xl, by), (xl, yl))
    a, b = rs("R 1k", "R441", xl + 7.62, yl)
    W((xl, yl), a)
    W(b, led("D404", b[0] + 7.62, yl, "TX"))
    U.name(bx + 43.18, by, "TX_EN_3V3")
    note(262, 334, "TX_EN: 74LVC1T45 level translator.  The FPGA's S0 at VIO, translated to 3.3 V for the flip-flops' "
         "enable gates and the pMCU (PA12).  Pulled down on both sides: an absent, unconfigured or VIO-off carrier "
         "leaves both outputs silent.  S0's pull-down is 1 k: the FPGA's pull-ups during configuration (up to 330 uA) "
         "reach only 0.33 V.", cols=56, size=1.27)


def mcu_left(m, row):
    """What hangs on ports A and B's fanned-out rows: the rail monitors' dividers, the detectors' 1 k, the Tag-Connect,
    the pulls of the lines that leave the sheet, SPI_MOSI's test pad."""
    xn, xs, xf = 462.28, 452.12, 443.23            # a tile's node, its lying part's centre, its left end
    # rail monitors: each rail through its divider into the ADC pin (20 k / 10 k from +5V, 10 k / 10 k the others)
    for n, rail, rtop, rt_ref, rb_ref, net in (("12", "VIO", "R 10k", "R437", "R438", "VIO_MON"),
                                               ("15", "+5V", "R 20k", "R429", "R430", "MON_5V"),
                                               ("18", "+2V5_CML", "R 10k", "R435", "R436", "MON_2V5_CML")):
        tx, ty = row[n]
        a, b = rs(rtop, rt_ref, xs, ty, above=False)
        W((tx, ty), b)
        J(xn, ty)
        pd("R 10k", rb_ref, xn, ty)
        W(a, (xf, ty))
        flag(rail, xf, ty)
        U.name(xn + 1.27, ty, net)
    # the detectors' outputs into the ADC through 1 k: the STM32's bootloader drives PA2 as USART2 TX, and 1 k keeps
    # that from pushing more than 3 mA into a detector's output (rev B: the ADL5904's VRMS)
    for n, net, ref, above in (("13", "DET_A", "R427", True), ("14", "DET_B", "R428", False)):
        tx, ty = row[n]
        a, b = rs("R 1k", ref, xs, ty, above=above)
        W((tx, ty), b)
        W(a, (xf, ty))
        hier(xf, ty, net, "input", 180)
        U.name(xn - 2.54, ty, net + "_ADC")
    # Tag-Connect TC2030 (SWD): SWDIO and SWCLK straight off PA13 / PA14; NRST by name (PF2 is on the chip's far side)
    (dx, dy), (cx, cy) = m.pin("35"), m.pin("36")
    tg = U.part_at_pin("TAGCONNECT", "J403", "2", XF - 25.4, dy, value="TC2030 SWD", ref_at=(XF - 38.1, dy - 7.3),
                       val_at=(XF - 38.1, dy - 6.0))
    W((dx, dy), tg.pin("2"))
    W((cx, cy), tg.pin("4"))
    U.name(XF - 22.86, dy, "SWDIO", size=1.0)
    U.name(XF - 12.7, cy, "SWCLK", size=1.0)
    U.S.nc(*tg.pin("6"))
    p1, p3, p5 = tg.pin("1"), tg.pin("3"), tg.pin("5")
    W(p1, (p1[0] - 5.08, p1[1]))
    flag("+3V3", p1[0] - 5.08, p1[1])
    W(p3, (p3[0] - 12.7, p3[1]))
    U.name(p3[0] - 12.7, p3[1], "NRST", justify="right bottom")
    if U.RC3 >= 1:                       # RC3 item 1: the 100 nF ST asks for on NRST (on the board it goes at the
        W((p3[0] - 12.7, p3[1]), (p3[0] - 25.4, p3[1]))    # pMCU's pin; drawn at this end of the net, where there is room)
        pd("C 100nF", "C435", p3[0] - 25.4, p3[1], text="left")
    W(p5, (p5[0] - 2.54, p5[1]))
    gnd(p5[0] - 2.54, p5[1])
    # the lines that leave the sheet and carry a pull: the state before the pMCU runs
    xh = xs
    px, py = m.pin("42")                                    # ATTB_LE: 10 k down
    W((px, py), (xh, py))
    J(xn, py)
    pd("R 10k", "R422", xn, py)
    hier(xh, py, "ATTB_LE", "output", 180)
    tx, ty = row["43"]                                      # PLL_CE: 100 k down
    W((tx, ty), (xh, ty))
    J(xn, ty)
    pd("R 100k", "R419", xn, ty)
    hier(xh, ty, "PLL_CE", "output", 180)
    tx, ty = row["22"]                                      # BAND_B_V1: 100 k down (channel B: row D, L L)
    W((tx, ty), (xh, ty))
    J(xn, ty)
    pd("R 100k", "R492", xn, ty)
    hier(xh, ty, "BAND_B_V1", "output", 180)
    tx, ty = row["24"]                                      # BAND_A_V1: 100 k up (channel A: row C, H H)
    W((tx, ty), (xh, ty))
    J(xn + 7.62, ty)
    pu("R 100k", "R490", xn + 7.62, ty, "+3V3")
    hier(xh, ty, "BAND_A_V1", "output", 180)
    # SPI_MOSI: off the sheet at the pin, and a test pad on a short branch
    px, py = m.pin("27")
    W((px, py), (px - 10.16, py))
    hier(px - 10.16, py, "SPI_MOSI", "output", 180)
    J(px - 5.08, py)
    W((px - 5.08, py), (px - 5.08, py + 5.08), (px - 27.94, py + 5.08))
    tpad("TP406", px - 27.94, py + 5.08, "MOSI", hang=True)
    U.name(px - 25.4, py + 5.08, "SPI_MOSI")


def mcu_right(m):
    """Ports C, D and F, to the right: the lines that leave the sheet with their pulls, SPI_SCK's test pad, the LEDs."""
    xo = XG + 48.26                                         # the hierarchical labels' column
    def run(n, k, y, up_):
        x, y0 = m.pin(n)
        xv = XG + 2.54 * k
        W((x, y0), (xv, y0), (xv, y))
        return xv
    # up: FF_EN_A, FF_EN_B (100 k down), PLL_CSB (10 k up to +3V3_PLL), SPI_SCK (test pad); ATTA_LE on its own row
    for n, k, dy, net, pull in (("8", 0, -81.28, "FF_EN_A", ("R 100k", "R423", "GND", 38.1)),
                                ("9", 1, -60.96, "FF_EN_B", ("R 100k", "R424", "GND", 38.1)),
                                ("38", 2, -38.1, "PLL_CSB", ("R 10k", "R420", "+3V3_PLL", 25.4)),
                                ("39", 3, -27.94, "SPI_SCK", None),
                                ("40", None, None, "ATTA_LE", ("R 10k", "R421", "GND", 20.32)),
                                ("31", 3, 1.27, "BAND_B_V2", ("R 100k", "R493", "GND", 20.32)),
                                ("3", 0, 62.23, "BAND_A_V2", ("R 100k", "R491", "+3V3", 25.4))):
        if k is None:
            xv, y = m.pin(n)
        else:
            y = YM + dy
            xv = run(n, k, y, dy < 0)
        W((xv, y), (xo, y))
        hier(xo, y, net, "output", 0)
        if pull:
            key, ref, to, dx = pull
            J(XG + dx, y)
            if to == "GND":
                pd(key, ref, XG + dx, y)
            else:
                pu(key, ref, XG + dx, y, to)
        else:
            J(XG + 20.32, y)
            W((XG + 20.32, y), (XG + 20.32, y - 2.54))
            tpad("TP405", XG + 20.32, y - 2.54, "SCK")
            U.name(XG + 27.94, y, "SPI_SCK")
    if U.RC3 >= 1:
        # RC3 item 1.  PC13, PC14 and PC15 "must not be used as current sources (for example to drive a LED)" and may
        # source 3 mA between them (stm32g071cb.txt, the pin table's note 1 and Table 52's note 2: the limit is on
        # sourcing).  So the LOCK LED hangs from +3V3 through its 1 k and PC13 sinks it (lit when the pin is low); the
        # HEAT LED is on HEAT_ARM (the heat sheet); and PC14 carries REFBUF_SEL, a static select that sinks microamps
        # into the LMK1D1204's IN_SEL (high-impedance in reset, as it was on PB9: the buffer's outputs stay static)
        y = YM + 24.13
        xv = run("1", 2, y, False)
        a, b = rs("R 1k", "R439", XG + 31.75, y)
        W((xv, y), a)
        d = part("LED_R", "D402", b[0] + 7.62, y, rot=0, ref_at=(b[0] + 4.62, y - 3.4), hide_value=True, fsize=1.0)
        W(b, d.pin("1"))
        ax, ay = d.pin("2")
        W((ax, ay), (ax + 5.08, ay))
        flag("+3V3", ax + 5.08, ay)
        T(ax + 7.5, y + 0.6, "LOCK")
        T(ax + 7.5, y + 3.2, "lit when low")
        U.name(XG + 8.89, y, "LED_LOCK")
        y = YM + 34.29
        xv = run("2", 1, y, False)
        W((xv, y), (XG + 31.75, y))
        hier(XG + 31.75, y, "REFBUF_SEL", "output", 0)
    else:
        # LEDs: PC13, PC14 (3 mA pins) through 1 k: ~1.5 mA
        for n, k, dy, net, rref, dref, what in (("1", 2, 24.13, "LED_LOCK", "R439", "D402", "LOCK"),
                                                ("2", 1, 34.29, "LED_HEAT", "R440", "D403", "HEAT")):
            y = YM + dy
            xv = run(n, k, y, False)
            a, b = rs("R 1k", rref, XG + 31.75, y)
            W((xv, y), a)
            W(b, led(dref, b[0] + 7.62, y, what))
            U.name(XG + 8.89, y, net)
    # NRST: to the Tag-Connect, by name
    x, y = m.pin("10")
    W((x, y), (x + 7.62, y))
    U.name(x + 7.62, y, "NRST")


# ----------------------------------------------------------------------------------------------- the TELEM port
def telem_port(j):
    """The Cube Orange's TELEM port (TELEMETRY.md item 13), the Pixhawk connector standard's 6-pin JST GH, a 1:1
    cable: the pins are named from the autopilot's side, so its TX (2) and RTS (5) come in and its RX (3) and CTS (4)
    go out; VCC (1, its 5 V) is not connected.

    In (above): ESD at the pin, 100 ohm, 10 k up to +3V3 (idle high with nothing plugged in; on +3V3, not VIO: a live
    autopilot's TX on a pull-up to VIO would lift VIO before the carrier's SmartVIO turns it on), a 74LVC2G17 at VIO,
    33 ohm onto S8 / S10.  Out (below): S9 / S12 with 10 k up to VIO (idle high while the carrier does not drive
    them), the other 74LVC2G17, 100 ohm, ESD at the pin."""
    xj, yj = 30.48, 430.53
    title(xj - 10, 352, "The Cube Orange's TELEM port: Pixhawk standard JST GH-6", size=1.6)
    c = part("GH6", "J406", xj, yj, value="TELEM", ref_at=(xj - 6.35, yj - 12.7), val_at=(xj - 6.35, yj - 11.43))
    U.S.nc(*c.pin("1"))
    gx, gy = c.pin("6")
    W((gx, gy), (gx + 2.54, gy))
    gnd(gx + 2.54, gy)
    gnd(*c.pin("MP"))
    (txx, txy), (rxx, rxy), (ctx, cty), (rtx, rty) = c.pin("2"), c.pin("3"), c.pin("4"), c.pin("5")
    # ---- in: the autopilot's TX and RTS, to S8 and S10
    yT, yR = 370.84, 398.78                     # TX's lane (U904's 1A row) and RTS's
    b4 = part("LVC2G17", "U904", 135.0, yT + G, ref_at=(135.0 - 16.51, yT - 1.5), val_at=(135.0 + 2.54, yT + G + 6.0))
    a1, a2, y1, y2 = b4.pin("1"), b4.pin("3"), b4.pin("6"), b4.pin("4")
    xa, xb = 49.53, 64.77
    W((txx, txy), (xa, txy), (xa, yT))
    W((rtx, rty), (xb, rty), (xb, yR))          # crosses RX's and CTS's way down
    for y, x0, esd, rser, rpu, pin_a, nm in ((yT, xa, "D405", "R442", "R443", a1, "FC_TX"),
                                             (yR, xb, "D406", "R445", "R446", a2, "FC_RTS")):
        xe, xs, xn = x0 + 11.43, x0 + 26.67, x0 + 39.37
        a, b = rs("R 100", rser, xs, y)
        W((x0, y), a)
        J(xe, y)
        pd("ESD", esd, xe, y)
        U.name(x0 + 1.27, y, nm)
        if y == pin_a[1]:
            W(b, pin_a)
        else:                                   # RTS's lane rises to U904's second gate
            W(b, (pin_a[0] - 5.08, y), (pin_a[0] - 5.08, pin_a[1]), pin_a)
        J(xn, y)
        pu("R 10k", rpu, xn, y, "+3V3")
        U.name(xn + 1.9, y, nm + "_B")
    # C424 is not fitted since RC3.1: it stands under the front of the mated TELEM plug (mech/plug_check.py)
    U.decouple(*b4.pin("5"), ["C 100nF"], ["C424"], "VIO", side=+1, pitch=7.62, dy=5.08,
               dnp=("C424",))
    gnd(*b4.pin("2"))
    for (ox, oy), rref, xt, n, nm, above in ((y1, "R444", 172.72, "23", "FC_TX", True), (y2, "R447", 170.18, "25", "FC_RTS", False)):
        a, b = rs("R 33", rref, 160.02, oy, above=above)
        W((ox, oy), a)
        px, py = j.pin(n)
        W(b, (xt, oy), (xt, py), (px, py))
        U.name(ox + 0.6, oy, nm + "_OUT", size=1.0)
        U.name(xt + (1.27 if above else 11.43), py, "S_" + nm, size=1.0)
    # ---- out: S9 (the carrier's TX, to the autopilot's RX) and S12 (to its CTS)
    yX, yC = Y_LOOP, Y_LOOP + 25.4             # RX's lane (U905's 1Y row) and CTS's
    b5 = part("LVC2G17", "U905", 106.68, yX + G, mirror="y", ref_at=(106.68 + 3.81, yX + G - 8.89), val_at=(106.68 + 2.54, yX + G + 10.16))
    i1, i2, o1, o2 = b5.pin("1"), b5.pin("3"), b5.pin("6"), b5.pin("4")
    # S9 leaves J1 on the right: down past the connector and back under it
    px, py = j.pin("24")
    xv = XR + 22.86
    W((px, py), (xv, py), (xv, yX), i1)
    J(220.98, yX)
    pu("R 10k", "R448", 220.98, yX, "VIO")
    U.name(226.06, yX, "S_FC_RX")
    # S12 leaves J1 on the left: across above the P2C block, down, and into the second gate (crossing S9's row)
    px, py = j.pin("27")
    xq = 121.92
    W((px, py), (xq, py), (xq, i2[1]), i2)
    J(152.4, py)
    pu("R 10k", "R450", 152.4, py, "VIO")
    U.name(xq + 2.54, py, "S_FC_CTS")
    xr2, xe2 = 78.74, 67.31
    for (ox, oy), yl, rref, esd, xd, (cx, cy), nm in ((o1, yX, "R449", "D407", 59.69, (rxx, rxy), "FC_RX"),
                                                     (o2, yC, "R451", "D408", 54.61, (ctx, cty), "FC_CTS")):
        a, b = rs("R 100", rref, xr2, yl, flip=True)
        if yl == oy:
            W((ox, oy), b)
        else:
            W((ox, oy), (ox - 2.54, oy), (ox - 2.54, yl), b)
        W(a, (xd, yl), (xd, cy), (cx, cy))
        J(xe2, yl)
        pd("ESD", esd, xe2, yl)
        U.name(b[0] + 0.6, yl, nm + "_OUT", size=1.0)
        U.name(xd + 0.6, yl, nm, size=1.0)
    U.decouple(*b5.pin("5"), ["C 100nF"], ["C425"], "VIO", side=-1, pitch=7.62, dy=5.08)
    gnd(*b5.pin("2"))
    note(20.32, 292, "TELEM (JST GH-6, Pixhawk connector standard, 3.3 V UART, a 1:1 cable): VCC 1 not connected (the "
         "pod takes nothing from the autopilot); its TX 2 and RTS 5 in through 100 ohm and a 74LVC2G17 Schmitt buffer at "
         "VIO, 33 ohm onto S8 and S10; S9 and S12 (the Brain-1's TX and RTS) out through the other 74LVC2G17 and 100 ohm "
         "to its RX 3 and CTS 4.  ESD at every pin; 10 k up to +3V3 at the autopilot's TX and RTS (on +3V3 so a live "
         "autopilot cannot lift VIO before SmartVIO turns it on), 10 k up to VIO on S9 and S12 (idle high, not clear to "
         "send, while the carrier does not drive them).  The Brain-1 speaks MAVLink on it.", cols=60, size=1.27)


# ------------------------------------------------------------------------------------------------ PPS and TRIG
def pps_in(j, m):
    """PPS IN: the SMA, ESD, a 50 ohm option (DNP), 100 k down (no cable: low), 1 k into a 74LVC1G17 Schmitt buffer
    on 3.3 V.  Its output, PPS_3V3, runs on to the pMCU's timer capture (PA15); a branch goes up into a 74LVC1T45
    (B at 3.3 V to A at VIO, DIR low) whose output climbs to S13 on the connector."""
    y = Y_PPS
    title(25.4, y - 17.78, "PPS input", size=2.0)
    jp = part("SMA", "J402", 40.64, y, value="PPS IN", mirror="y", ref_at=(45.72, y - 8.89), val_at=(45.72, y - 3.81))
    gnd(*jp.pin("2"))
    xs, ys = jp.pin("1")
    x1, x2, x3 = 55.88, 73.66, 88.9
    a, b2 = rs("R 1k", "R409", 104.14, ys)
    W((xs, ys), a)
    J(x1, ys)
    pd("ESD", "D401", x1, ys)
    J(x2, ys)
    t, b = vpart("R 49.9", "R407", x2, ys + G + 3.81, text="right", fsize=1.27, dnp=True)
    W((x2, ys), t)
    gnd(*b)
    J(x3, ys)
    pd("R 100k", "R408", x3, ys)
    buf = U.part_at_pin("LVC1G17", "U402", "2", b2[0] + 6.35, ys, ref_at=(b2[0] + 6.35 - 3.81, ys + 9.6), val_at=(b2[0] + 6.35 + 12.7, ys + 8.0))
    W(b2, buf.pin("2"))
    U.S.nc(*buf.pin("1"))
    U.decouple(*buf.pin("5"), ["C 100nF"], ["C404"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*buf.pin("3"))
    yx, yy = buf.pin("4")
    xn = yx + 12.7                               # the node: on to the pMCU, up to the translator
    # the translator, mirrored so its B side (3.3 V, the input here) faces the node
    yt = y - 30.48
    tr = U.part_at_pin("LVC1T45", "U403", "4", 190.5, yt, mirror="y", ref_at=(190.5 + 1.27, yt + 10.16), val_at=(190.5 + 12.7, yt + 11.43))
    W((xn, yy), (xn, yt), tr.pin("4"))
    J(xn, yy)
    dx, dy = tr.pin("5")
    W((dx, dy), (dx + 5.08, dy))
    gnd(dx + 5.08, dy)
    U.decouple(*tr.pin("1"), ["C 100nF"], ["C405"], "VIO", side=+1, pitch=7.62, dy=5.08)
    U.decouple(*tr.pin("6"), ["C 100nF"], ["C406"], "+3V3", side=-1, pitch=7.62, dy=5.08)
    gnd(*tr.pin("2"))
    ax, ay = tr.pin("3")
    px, py = j.pin("28")                         # S13 (an MRCC pin)
    xp = XR + 20.32
    W((ax, ay), (xp, ay), (xp, py), (px, py))
    U.name(ax + 2.54, ay, "S_PPS")
    # PPS_3V3 on to the pMCU: along the row, up XD, across under the Tag-Connect, into PA15
    mx, my = m.pin("37")
    yr = YM + 3.81
    W((yx, yy), (XD, yy), (XD, yr), (XF - 2.54, yr), (XF - 2.54, my), (mx, my))
    U.name(xn + 2.54, yy, "PPS_3V3")
    J(xn + 22.86, yy)
    W((xn + 22.86, yy), (xn + 22.86, yy - 2.54))
    tpad("TP407", xn + 22.86, yy - 2.54, "PPS")
    note(xs - 10, ys + 22, "PPS IN takes the GPSDO's 1PPS (3.3 V or 5 V CMOS, high impedance; fit the 49.9 ohm for a "
         "source that wants 50 ohm).  The 74LVC1G17 Schmitt buffer squares it for the pMCU's timer capture (PPS_3V3) "
         "and the 74LVC1T45 translator puts it on S13 (an MRCC pin) at VIO, high-impedance until VIO is up.", cols=60, size=1.27)


def trig_out(j):
    """TRIG OUT (TELEMETRY.md item 8): S5, 10 k down, a 74LVC1G17 on +3V3, 68 ohm (2026-11-26: 33 ohm drew 53-73 mA
    into a short, past the gate's 50 mA; 68 ohm still gives about 1.4 V into 50 ohm), an MMCX."""
    px, py = j.pin("20")
    xv, y = XR + 25.4, Y_TRIG
    b = U.part_at_pin("LVC1G17", "U415", "2", xv + 22.86, y, ref_at=(xv + 22.86 - 3.81, y + 9.6), val_at=(xv + 22.86 + 12.7, y + 8.0))
    W((px, py), (xv, py), (xv, y), b.pin("2"))
    J(xv + 10.16, y)
    pd("R 10k", "R455", xv + 10.16, y)
    U.name(xv + 1.27, y, "S_TRIG")
    U.S.nc(*b.pin("1"))
    U.decouple(*b.pin("5"), ["C 100nF"], ["C434"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*b.pin("3"))
    ox, oy = b.pin("4")
    a, b2 = rs("R 68 1206 0.5W" if U.RC3 >= 2 else "R 68", "R456", ox + 11.43, oy)     # (RC3 item 14: 0.5 W)
    W((ox, oy), a)
    U.name(ox + 0.6, oy, "TRIG_BUF", size=1.0)
    jk = U.part_at_pin("MMCX", "J404", "1", b2[0] + 12.7, oy, value="TRIG OUT", production="fit", ref_at=(b2[0] + 12.7, oy - 6.35), val_at=(b2[0] + 12.7, oy - 5.08))
    W(b2, jk.pin("1"))
    U.name(b2[0] + 0.6, oy, "TRIG_OUT", size=1.0)
    gnd(*jk.pin("2"))
    note(xv + 2, y + 16, "TRIG OUT: SYZYGY S5 (the Brain-1's gateware: pattern start, a PPS marker or a register's "
         "choice), 10 k down so an undriven line is low, a 74LVC1G17 Schmitt buffer on +3V3 and 68 ohm (short-proof; "
         "about 1.4 V into 50 ohm) to an MMCX.", cols=44, size=1.27)


# ------------------------------------------------------------------------------------------------------- power
def ina(ref, x, a0, cref):
    """An INA3221 at (x, Y_INA), mirrored: its three sense channels face right, toward the shunts; its I2C pins tap
    down to the rails under it.  Returns the part."""
    u = part("INA3221", ref, x, Y_INA, mirror="y", ref_at=(x - 11.43, Y_INA - 14.5), val_at=(x - 13.97, Y_INA + 14.5))
    tap(u.pin("7"), x - 16.51 - 10.16, YI_SDA)
    tap(u.pin("6"), x - 16.51 - 7.62, YI_SCL)                 # crosses SDA's rail
    ax, ay = u.pin("5")
    if a0 == "GND":
        W((ax, ay), (ax - 2.54, ay))
        gnd(ax - 2.54, ay)
    else:                                                     # across the two taps to its flag
        W((ax, ay), (ax - 15.24, ay))
        flag(a0, ax - 15.24, ay)
    for n in ("8", "9", "10", "13"):
        U.S.nc(*u.pin(n))
    (sx, sy), (px, py) = u.pin("4"), u.pin("16")
    U.decouple(sx, sy, ["C 100nF"], [cref], "+3V3", side=+1, pitch=7.62, dy=7.62)
    W((px, py), (px, py - 5.08), (sx, py - 5.08))
    J(sx, py - 5.08)
    U.gnd_row([u.pin("3"), u.pin("EP")])
    return u


def sense(u, chan, t_plus, t_minus, name_at):
    """Wire an INA3221 channel to a shunt's two ends: IN+ to the end the current enters (ISNS_x), IN- to the rail."""
    pp, pn = {1: ("12", "11"), 2: ("15", "14"), 3: ("2", "1")}[chan]
    for (tx, ty), n in ((t_plus, pp), (t_minus, pn)):
        px, py = u.pin(n)
        W((tx, ty), (tx, py), (px, py))
        J(tx, ty)
    U.name(name_at[0], u.pin(pp)[1], name_at[1], size=1.0)


def entry(x0, rin, key, ref, rout, sref, skey, caps):
    """One of the carrier's supplies coming in: its flag, the fuse or bead, the shunt, the rail and its capacitors.
    Returns the shunt's two ends (for the INA3221)."""
    y = Y_PWR
    flag(rin, x0, y)
    U.pwr_flag(x0 - 5.08, y)
    W((x0 - 5.08, y), (x0, y))
    a, b = rs(key, ref, x0 + 10.16, y, above=False, off=1.27)
    W((x0, y), a)
    a2, b2 = rs(skey, sref, b[0] + 13.97, y)
    W(b, a2)
    xn = b2[0] + 10.16
    W(b2, (xn, y))
    flag(rout, xn, y)
    x = xn
    for k, (ck, cr) in enumerate(caps):
        x2 = xn + (k + 1) * 12.7
        W((x, y), (x2, y))
        if k < len(caps) - 1:
            J(x2, y)
        pd(ck, cr, x2, y)
        x = x2
    J(xn, y)
    return (b[0] + 5.08, y), (b2[0] + 5.08, y)


def ldo(ref, x, rin, rout, r_ns, sref, cin, cout, r_hi, r_lo, r_nr, c_nr, sense=None):
    """A TPS7A9401 at (x, Y_PWR + 8.89): IN pins and EN_UV on the left (EN_UV tied to IN: it must not float), OUT and
    SNS on the right, FB_PG's 10 k / 1 k (current limit and power good; parallel < 12.5 k), NR/SS's resistor (Vout =
    150 uA x R) and 4.7 uF below.  SNS senses at the output node; the rail's 50 mohm shunt follows it (an INA3221
    reads both ends), so the rail sits I x R below the set voltage (about 10 mV on +3V3_PLL, 31 mV on +2V5_CML).
    Returns the shunt's two ends."""
    y = Y_PWR + 8.89
    u = part("TPS7A94", ref, x, y, val_at=(x + 7.62, y + 13.0))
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
    cap_at("C 10uF", cin, xi - 7.62, yt, text="left")
    o9, o10, o8 = u.pin("9"), u.pin("10"), u.pin("8")
    xo = o9[0] + 5.08
    yo = Y_PWR
    f5 = u.pin("5")
    if sense:
        # (RC3 revision 2, item 3; RC3_PLAN 2.3) remote sense: SNS (pin 8) is its own net, SNS_CML.  It runs under the
        # OUT bus's end to the node S: C480 (1 uF) up to OUT keeps the loop's fast path at the regulator, and R481
        # (100 ohm, on the board at the sense point beside U103) carries it to +2V5_CML.  FB_PG's 10 k then stands
        # on OUT's row to the right of S, and comes down to pin 5's row under SNS_CML.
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
        vpart("R 10k", r_hi, xf_, o8[1] + 3.81, text="left", fsize=1.27)
        W(f5, (xf_, f5[1]))
        J(xo, f5[1])
        pd("R 1k", r_lo, xo, f5[1])
        cap_at("C 10uF", cout, xc1, yo)
        cap_at("C 10uF", sense["c2"], xc2, yo)
        a, b = rs("R 0.05 SNS", sref, xo + 63.5, yo)
        W((xc2, yo), a)
        J(xc2, yo)
        xr = b[0] + 10.16
        W(b, (xr, yo), (xr + 5.08, yo))
        flag(rout, xr, yo)
        J(xr, yo)
        U.pwr_flag(xr + 5.08, yo)
    else:
        for p in (o9, o10, o8):
            W(p, (xo, p[1]))
        W((xo, o8[1]), (xo, yo), (xo + 12.7, yo))
        J(xo, o9[1])
        J(xo, o10[1])
        J(xo + 12.7, yo)
        cap_at("C 10uF", cout, xo + 12.7, yo)
        a, b = rs("R 0.05 SNS", sref, xo + 29.21, yo)
        W((xo + 12.7, yo), a)
        xr = b[0] + 10.16
        W(b, (xr, yo), (xr + 5.08, yo))
        flag(rout, xr, yo)
        J(xr, yo)
        U.pwr_flag(xr + 5.08, yo)                     # driven through the shunt (a passive): ERC needs the flag
        # FB_PG: 10 k from OUT (standing on SNS's corner), 1 k down
        J(xo, o8[1])
        t, b_ = vpart("R 10k", r_hi, xo, o8[1] + 3.81, text="right", fsize=1.27)
        W(f5, (xo, f5[1]))
        J(xo, f5[1])
        pd("R 1k", r_lo, xo, f5[1])
    U.S.nc(*u.pin("4"))
    # NR/SS
    nx, ny = u.pin("7")
    yn = ny + 2.54
    W((nx, ny), (nx, yn), (nx - 7.62, yn))
    J(nx, yn)
    cap_at(r_ns, r_nr, nx, yn)
    cap_at("C 4.7uF", c_nr, nx - 7.62, yn, text="left")
    W(u.pin("6"), (u.pin("6")[0], yn), (u.pin("EP")[0], yn), u.pin("EP"))
    W((u.pin("EP")[0], yn), (u.pin("EP")[0] + 2.54, yn))
    J(u.pin("EP")[0], yn)
    gnd(u.pin("EP")[0] + 2.54, yn)
    return (a[0] - 3.81, yo), (b[0] + 5.08, yo)


def power():
    """The power chain along the top, left to right: the carrier's 5 V through a 2 A PTC and 20 mohm, its 3.3 V through
    a ferrite and 50 mohm; then the three regulators.  U411 reads the two inputs and the GNSS LNAs' rail; U410 the
    three regulated rails."""
    title(88.9, 34, "Power: the pod's 5 V and 3.3 V from the carrier, three low-noise regulators, every rail's "
          "current and voltage read by two INA3221s", size=2.0)
    e5 = entry(101.6, "+5V_SZG", "PTC2A", "F401", "+5V", "R497", "R 0.02 SNS", [("C 22uF", "C407"), ("C 100nF", "C408")])
    e3 = entry(215.9, "+3V3_SZG", "FB600", "FB401", "+3V3", "R498", "R 0.05 SNS", [("C 10uF", "C409"), ("C 100nF", "C410")])
    if U.RC3 >= 4:
        # (RC3 revision 4; Pod layout agent 10's ruling) group 1's heater feed: its own net from J1 pin 40, joined to
        # +3V3_SZG by a net tie on that pin's pad, so it shares no copper with FB401's branch (the +3V3 that feeds U406)
        xt_, yt_ = 228.6, Y_PWR - 27.94
        nt = part("NETTIE", "NT401", xt_, yt_, value="NetTie", in_bom=False, ref_at=(xt_, yt_ - 3.81),
                  val_at=(xt_, yt_ + 3.81), justify="center", fsize=1.0)
        (l1x, l1y), (l2x, l2y) = sorted((nt.pin("1"), nt.pin("2")), key=lambda q: q[0])
        W((l1x, l1y), (l1x - 5.08, l1y))
        flag("+3V3_SZG", l1x - 5.08, l1y)
        W((l2x, l2y), (l2x + 5.08, l2y), (l2x + 10.16, l2y))
        flag("+3V3_HEAT", l2x + 5.08, l2y)
        U.pwr_flag(l2x + 10.16, l2y)
        J(l2x + 5.08, l2y)
        T(xt_ - 20.32, yt_ + 7.62, "NT401 on J1 pin 40's pad: +3V3_HEAT, heater group 1's own feed (the heat sheet's U517)")
    u411 = ina("U411", 60.96, "+3V3", "C491")
    sense(u411, 1, e5[0], e5[1], (86.36, "ISNS_5V"))
    sense(u411, 2, e3[0], e3[1], (86.36, "ISNS_3V3"))
    # channel 3: the GNSS LNAs' shunt is on the GNSS sheet; its rail side is the rail itself
    px, py = u411.pin("2")
    W((px, py), (px + 5.08, py))
    hier(px + 5.08, py, "ISNS_GNSS", "input", 0)
    px, py = u411.pin("1")
    W((px, py), (px + 33.02, py))
    flag("+2V8_GNSS", px + 33.02, py)
    # (pod power helper, 2026-11-27; P25) all three sense locally (SNS on OUT) for RC2, each with its 1 % DC rule
    # waived (SIMULATION_PLAN 5, rule (b)): U404 has no sense-line route on this placement; U406's set point is
    # raised to 2.580 V instead (R418 17.2 k).  Remote sense is an RC3 candidate (docs/LAYOUT.md).
    # (RC3 revision 2, item 4; DECISIONS A11) U404 and U405 are fed from +5V_SZG, ahead of F401 and its shunt: a
    # tripped fuse then drops only the heaters, and ISNS_5V reads the fuse's own current.  U406 senses remotely (item 3)
    feed = "+5V_SZG" if U.RC3 >= 2 else "+5V"
    s1 = ldo("U404", 469.9, feed, "+3V3_PLL", "R 22k TF", "R494", "C411", "C412", "R410", "R411", "R412", "C413")
    s2 = ldo("U405", 601.98, feed, "+3V3_RF", "R 22k TF", "R495", "C414", "C415", "R413", "R414", "R415", "C416")
    if U.RC3 >= 2:
        s3 = ldo("U406", 734.06, "+3V3", "+2V5_CML", "R 16.7k TF 0603", "R496", "C417", "C418", "R416", "R417", "R418",
                 "C419", sense=dict(c="C480", r="R481", c2="C482", net="SNS_CML"))
    else:
        s3 = ldo("U406", 734.06, "+3V3", "+2V5_CML", "R 17.2k TF", "R496", "C417", "C418", "R416", "R417", "R418", "C419")
    u410 = ina("U410", 381.0, "GND", "C490")
    sense(u410, 1, s1[0], s1[1], (406.4, "ISNS_PLL"))
    sense(u410, 2, s2[0], s2[1], (406.4, "ISNS_RF"))
    sense(u410, 3, s3[0], s3[1], (406.4, "ISNS_CML"))
    # the I2C rails under the two INA3221s, and their trunk down to the sensors' rails
    W((60.96 - 26.67, YI_SDA), (XT_SDA, YI_SDA), (XT_SDA, Y_SDA))
    W((60.96 - 24.13, YI_SCL), (XT_SCL, YI_SCL), (XT_SCL, Y_SCL))
    pw = _pow()
    if U.RC3 >= 4:       # (RC3 revision 4 on: group 1 on 3.3 V; the consistency audit, 2026-12-09, text only)
        note(144, 94, "The Brain-1 gives Port B 5 V at up to 2.5 A (shared with its USB) and 3.3 V at 2 A.  At full heat "
             "the pod draws about %.2f A from 5 V (%.2f A without groups 2-4) and %.2f A from 3.3 V (%.2f A without group 1) "
             "(sim/budget.py, typical).  The 2 A PTC (holds 2 A, trips at 3.5 A) keeps a fault on the pod from browning out "
             "the Brain-1." % (pw["from_5v_a"], pw["from_5v_without_heaters_a"], pw["from_3v3_a"],
                               pw["from_3v3_without_heaters_a"]), cols=60, size=1.27)
    else:
        note(144, 94, "The Brain-1 gives Port B 5 V at up to 2.5 A (shared with its USB) and 3.3 V at 2 A.  The pod draws "
             "about %.2f A from 5 V with the heaters at their %g W cap (%d groups; %.2f A without them) and %.2f A from 3.3 V "
             "(sim/budget.py, typical).  The 2 A PTC (holds 2 A, trips at 3.5 A) keeps a fault on the pod from browning out the Brain-1."
             % (pw["from_5v_a"], pw["heater_max_w"], pw["heater_groups"], pw["from_5v_without_heaters_a"],
                pw["from_3v3_a"]), cols=60, size=1.27)
    lt = "TPS7A9401 low-noise LDO.  "
    note(445, 112, lt + "+3V3_PLL for the LMX2572 only: 22 k on NR/SS sets 3.30 V; 4.7 uF gives the data sheet's lowest "
         "noise and a ~100 ms soft start.", cols=44, size=1.27)
    note(577, 112, lt + ("+3V3_RF: the reference buffer, detectors, attenuators, converters and tap switches.  3.30 V."
                         if U.RC3 >= 6 else "+3V3_RF: the squarer, the reference buffer, the detectors, the attenuators.  3.30 V."),
         cols=44, size=1.27)      # (the consistency audit, 2026-12-09, text only: no squarer from RC3 revision 6)
    if U.RC3 >= 2:
        note(709, 112, lt + "+2V5_CML: the four flip-flops, the fanout, their gates, chokes and VT bias (~%.2f A, sim/budget.py).  "
             "Remote sense (RC3_PLAN 2.3): SNS_CML runs on its own to R481 (100 ohm) at the sense point, the middle of "
             "the In2 plane beside U103; C480 (1 uF, SNS to OUT) keeps the loop's fast path here.  16.7 k sets 2.505 V "
             "at the sense point: the ADCLK944 93 mV above its minimum, the NB7V52M 83 mV below its maximum.  The shunt "
             "R496 is inside the loop.  Two 10 uF on OUT (C418, C482)." % (POW["rails_ma"]["+2V5_CML"] / 1e3), cols=44, size=1.27)
        note(445, 125, "RC3: U404 and U405 take +5V_SZG ahead of F401 (DECISIONS A11): a tripped fuse drops only the "
             "heaters; U411's 5 V channel reads the fuse's current (the heaters and the +5V monitor).", cols=44, size=1.27)
    else:
        note(709, 112, lt + "+2V5_CML: the four flip-flops, the fanout, their gates, chokes and VT bias (~%.2f A, sim/budget.py).  "
             "17.2 k sets 2.58 V (raised from 2.54 V for the ADCLK944's 2.375 V minimum past 0.15 V of drop: SIMULATION_PLAN "
             "5); 0.72 V headroom from +3V3." % (POW["rails_ma"]["+2V5_CML"] / 1e3), cols=44, size=1.27)
    note(262, 94, "INA3221, three-channel current and voltage monitor on the sensors' I2C bus.  U410 (0x40): +3V3_PLL, "
         "+3V3_RF and +2V5_CML, each through its 50 mohm (1 %, 50 ppm/C) "
         "after the regulator: the rail's current (40 uV shunt LSB: 0.8 mA) and voltage (8 mV LSB).  U411 (0x41): the 5 V "
         "input through 20 mohm (2 mA LSB; the heaters' 1.3 A as well), the 3.3 V input through 50 mohm, and the GNSS "
         "LNAs' +2V8_GNSS through its 50 mohm on the GNSS sheet (1 mA LSB: eight LNAs of about 5 mA).  Their alert "
         "outputs are unused: the pMCU polls them.", cols=64, size=1.27)


# ------------------------------------------------------------------------------------- the sensors' I2C bus
def join_up(pins, x, rail, text=True):
    """Supply pins along a chip's top edge (5.08 apart at most) joined on a bar 5.08 above them, one riser and one
    flag in the middle; returns (the bar's y, its left end x, its right end x)."""
    yb = pins[0][1] - 5.08
    for p in pins:
        W(p, (p[0], yb))
    xs = sorted(p[0] for p in pins)
    return yb, xs[0], xs[-1]


def sensors(row):
    """SNS_SDA and SNS_SCL: two rails from the pMCU (PB14, PB13), the sensors hanging under them, a test pad on
    each, and out to the heat sheet at the right.  The trunk up to the INA3221s is drawn with them (power())."""
    xe = 1125.22
    W(row["26"], (xe, Y_SDA))
    W(row["25"], (xe, Y_SCL))
    hier(xe, Y_SDA, "SNS_SDA", "bidirectional", 0)
    hier(xe, Y_SCL, "SNS_SCL", "output", 0)
    U.name(XF + 7.62, Y_SDA, "SNS_SDA", size=1.0)
    U.name(XF + 7.62, Y_SCL, "SNS_SCL", size=1.0)
    title(XT_SDA + 12.7, Y_SDA - 12.0, "The sensors' I2C bus: the slow ADC, environment, motion, two thermometers "
          "(and the two INA3221s above; the heat sheet's eight thermometers)", size=1.6)
    # test pads: SDA's stands on its rail, SCL's hangs under its rail
    xt = XT_SDA + 20.32
    W((xt, Y_SDA), (xt, Y_SDA - 2.54))
    tpad("TP404", xt, Y_SDA - 2.54, "SDA")
    W((xt + 10.16, Y_SCL), (xt + 10.16, Y_SCL + 2.54))
    tpad("TP403", xt + 10.16, Y_SCL + 2.54, "SCL", hang=True)
    y = Y_SENS
    # ---- the slow ADC (item 3): ADS7128 at 0x10
    x = 800.1
    adc = part("ADS7128", "U412", x, y, ref_at=(x + 4.5, y - 12.3), val_at=(x + 6.35, y + 13.0))
    tap(adc.pin("13"), x + 20.32, Y_SCL)
    tap(adc.pin("14"), x + 22.86, Y_SDA)                      # crosses SCL's rail
    for n, net in (("15", "VTUNE_MON"), ("16", "DET_REF"), ("1", "DET_CLK")):
        px, py = adc.pin(n)
        W((px, py), (px - 5.08, py))
        hier(px - 5.08, py, net, "input", 180)
    px, py = adc.pin("2")
    W((px, py), (px - 38.1, py), (px - 38.1, py - 2.54))
    tpad("TP401", px - 38.1, py - 2.54, "AIN3")
    U.name(px - 35.56, py, "ADC_AIN3", size=1.0)
    px, py = adc.pin("3")
    W((px, py), (px - 27.94, py), (px - 27.94, py + 2.54))
    tpad("TP402", px - 27.94, py + 2.54, "AIN4", hang=True)
    U.name(px - 25.4, py, "ADC_AIN4", size=1.0)
    for n in ("4", "5", "6", "11", "12"):
        U.S.nc(*adc.pin(n))
    yb, x0, x1 = join_up([adc.pin("7"), adc.pin("10")], x, "+3V3")
    W((x0 - 22.86, yb), (x1, yb))
    W((x, yb), (x, yb - 2.54))
    flag("+3V3", x, yb - 2.54)
    for q in (x0 - 7.62, x0, x):
        J(q, yb)
    cap_at("C 1uF", "C426", x0 - 7.62, yb, text="left")
    cap_at("C 1uF", "C427", x0 - 22.86, yb, text="left")
    U.gnd_row([adc.pin("9"), adc.pin("17")])
    dx, dy = adc.pin("8")                                     # DECAP: 1 uF
    W((dx, dy), (dx, dy + 5.08), (dx - 12.7, dy + 5.08))
    cap_at("C 1uF", "C428", dx - 12.7, dy + 5.08, text="left")
    U.name(dx - 11.43, dy + 5.08, "ADC_DECAP", size=1.0)
    T(x - 12.7, y + 38.0, "0x10 (ADDR open)")
    # ---- environment (item 6): BME688 (the BME680's pins) at 0x76
    x = 876.3
    be = part("BME688", "U413", x, y, ref_at=(x + 5.0, y - 11.0), val_at=(x + 6.35, y + 11.6))
    xp = be.pin("5")[0]
    a, b = rs("R 10k", "R452", xp + 13.97, be.pin("5")[1])    # SDO low through 10 k: 0x76
    W(be.pin("5"), a)
    gnd(*b)
    U.name(xp + 1.0, be.pin("5")[1], "BME_SDO", size=1.0)
    tap(be.pin("4"), xp + 25.4, Y_SCL)
    tap(be.pin("3"), xp + 27.94, Y_SDA)
    cx, cy = be.pin("2")                                      # CSB high: I2C
    W((cx, cy), (xp + 33.02, cy))
    flag("+3V3", xp + 33.02, cy)
    yb, x0, x1 = join_up([be.pin("6"), be.pin("8")], x, "+3V3")
    W((x0 - 7.62, yb), (x1, yb))
    W((x, yb), (x, yb - 2.54))
    flag("+3V3", x, yb - 2.54)
    for q in (x0, x):
        J(q, yb)
    cap_at("C 100nF", "C429", x0 - 7.62, yb, text="left")
    U.gnd_row([be.pin("1"), be.pin("7")])
    T(x - 12.7, y + 24.0, "0x76 (SDO low, CSB high)")
    # ---- motion (item 7): LSM6DSO (the LSM6DS3's pins) at 0x6A; its sensor-hub pins SDx / SCx to ground
    x = 975.36
    im = part("LSM6DSO", "U414", x, y, val_at=(x + 3.81, y + 14.3))
    xp = im.pin("1")[0]
    sx, sy = im.pin("1")                                      # SA0 low through 10 k: 0x6A
    yr = sy - 10.16
    a, b = rs("R 10k", "R453", xp - 19.05, yr, flip=True)
    W((sx, sy), (xp - 5.08, sy), (xp - 5.08, yr), b)
    gnd(*a)
    U.name(xp - 13.97, yr, "IMU_SA0", size=1.0)
    sx, sy = im.pin("2")                                      # the hub's SDx, held low through 10 k
    a, b = rs("R 10k", "R454", xp - 19.05, sy, above=False, flip=True)
    W((sx, sy), b)
    gnd(*a)
    U.name(xp - 13.97, sy, "IMU_SDX", size=1.0)
    sx, sy = im.pin("3")                                      # SCx to ground
    W((sx, sy), (sx - 2.54, sy))
    gnd(sx - 2.54, sy)
    tap(im.pin("14"), xp - 30.48, Y_SDA)                      # crosses SCL's rail
    tap(im.pin("13"), xp - 33.02, Y_SCL)
    cx, cy = im.pin("12")                                     # CS high: I2C
    W((cx, cy), (cx - 2.54, cy), (cx - 2.54, cy + 5.08), (cx - 10.16, cy + 5.08))
    flag("+3V3", cx - 10.16, cy + 5.08)
    for n in ("4", "9", "10", "11"):
        U.S.nc(*im.pin(n))
    yb, x0, x1 = join_up([im.pin("5"), im.pin("8")], x, "+3V3")
    W((x0, yb), (x1 + 20.32, yb))
    W((x0, yb), (x0, yb - 2.54))
    flag("+3V3", x0, yb - 2.54)
    for q in (x0, x1, x1 + 7.62):
        J(q, yb)
    cap_at("C 100nF", "C430", x1 + 7.62, yb)
    cap_at("C 100nF", "C431", x1 + 20.32, yb)
    gnd(*im.pin("6"))
    T(x - 12.7, y + 24.0, "0x6A (SA0 low, CS high)")
    # ---- two more TMP1075s (item 5): 0x50 (A0 to SDA) and 0x51 (A0 to SCL); A1 to SDA, A2 low
    for k, (ref, cref, a0, where) in enumerate((("U514", "C432", "SDA", "the clock section"), ("U515", "C433", "SCL", "the 5 V entry"))):
        x = 1041.4 + 55.88 * k
        t = part("TMP1075", ref, x, y, val_at=(x + 2.54, y + 7.62))
        tap(t.pin("1"), x - 17.78, Y_SDA)                     # crosses SCL's rail
        tap(t.pin("2"), x - 20.32, Y_SCL)
        U.S.nc(*t.pin("3"))
        a0p, a1p, a2p = t.pin("7"), t.pin("6"), t.pin("5")
        if a0 == "SDA":                                       # A0 and A1 share one way up to SDA
            W(a0p, (x + 17.78, a0p[1]))
            W(a1p, (x + 17.78, a1p[1]), (x + 17.78, Y_SDA))
            J(x + 17.78, a0p[1])
        else:
            tap(a0p, x + 17.78, Y_SCL)
            tap(a1p, x + 20.32, Y_SDA)
        W(a2p, (a2p[0] + 2.54, a2p[1]))
        gnd(a2p[0] + 2.54, a2p[1])
        U.decouple(*t.pin("8"), ["C 100nF"], [cref], "+3V3", side=+1, pitch=7.62, dy=7.62)
        gnd(*t.pin("4"))
        T(x - 12.7, y + 20.0, "0x5%d: %s" % (k, where))
        T(x - 12.7, y + 22.5, "(A2 low, A1 to SDA, A0 to %s)" % a0)
    note(730, Y_SENS + 48, "Slow ADC (item 3): ADS7128, 8-channel 12-bit ADC at 0x10 (ADDR open, Table 2), AVDD = DVDD = "
         "+3V3 (the reference: 0.81 mV a code).  AIN0 VTUNE_MON, AIN1 DET_REF, AIN2 DET_CLK, AIN3 and AIN4 spares on "
         "test pads, AIN5-AIN7 open.  ALERT (pin 12, the TLA2528's NC) open: the comparator is not used.", cols=60, size=1.27)
    note(850, Y_SENS + 48, "Environment (item 6): BME688, pressure, humidity, temperature and gas sensor, at 0x76 (SDO "
         "low, CSB high: I2C).  Motion (item 7): LSM6DSO, 6-axis IMU, at 0x6A (SA0 low, CS high), its sensor-hub pins "
         "grounded.  Both on the sensors' bus.", cols=60, size=1.27)
    note(1010, Y_SENS + 48, "Temperatures (item 5): TMP1075 digital thermometers, U514 at 0x50 (the clock section) and "
         "U515 at 0x51 (the 5 V entry): A2 low, A1 to SDA, A0 to SDA / SCL (tmp1075.txt Table 7-2).", cols=50, size=1.27)


# ------------------------------------------------------------------------------------------------------- the rest
def rails_and_holes():
    """A test pad on every rail and two on ground; ERC's power flags on the rails the carrier drives; the mounting
    holes."""
    x0, y0 = 300.0, 640.08
    title(x0 - 5, y0 - 14, "Test pads: every rail, and ground (1 mm pads)", size=1.6)
    for k, (ref, net, val) in enumerate((("TP408", "+5V", "5V"), ("TP409", "+3V3", "3V3"), ("TP410", "+3V3_PLL", "3V3 PLL"),
                                         ("TP411", "+3V3_RF", "3V3 RF"), ("TP412", "+2V5_CML", "2V5 CML"),
                                         ("TP413", "+2V8_GNSS", "2V8 GNSS"), ("TP414", "VIO", "VIO"))):
        x = x0 + 17.78 * k
        flag(net, x, y0)
        W((x, y0), (x, y0 + 2.54))
        tpad(ref, x, y0 + 2.54, val, hang=True)
    for k, ref in enumerate(("TP415", "TP416")):
        x = x0 + 17.78 * (7 + k)
        tpad(ref, x, y0 + 2.54, "GND")
        gnd(x, y0 + 2.54)
    if U.RC3 >= 2:
        # (RC3 revision 2, item 17; Pod layout agent 10's clusters) a ground pad within a probe's ground-spring reach of
        # every test pad: one for each cluster, placed within 5 mm of each pad in it.  TP417: TP401, TP402 (AIN3, AIN4);
        # TP418: TP403, TP404 (SCL, SDA); TP419: TP405-TP407 (SCK, MOSI, PPS); TP420: TP408, TP409 (5V, 3V3); TP421:
        # TP410 (3V3 PLL); TP422: TP411 (3V3 RF); TP423: TP412 (2V5 CML); TP424: TP413, TP414 (2V8 GNSS, VIO)
        for k in range(8):
            x = x0 + 17.78 * (9 + k)
            tpad("TP%d" % (417 + k), x, y0 + 2.54, "GND")
            gnd(x, y0 + 2.54)
    # the rails the carrier drives (and ground) carry ERC's power flags
    xf, yf = 300.0, 690.88
    T(xf - 5, yf - 9, "Power flags for ERC: the rails the carrier drives", size=1.27)
    for k, rail in enumerate(("VIO", "+5V", "+3V3", "GND")):
        x = xf + k * 25.4
        U.pwr_flag(x, yf)
        W((x, yf), (x + 7.62, yf))
        if rail == "GND":
            gnd(x + 7.62, yf)
        else:
            flag(rail, x + 7.62, yf)
    xh, yh = 40.64, 690.88
    T(xh - 12, yh - 10, "Mounting holes, plated and grounded: two M3 by the connector", size=1.27)
    T(xh - 12, yh - 7.5, "(SYZYGY figure 6), two M2 between the jacks", size=1.27)
    for k in range(4):
        h = part("HOLE" if k < 2 else "HOLE_M2", "H%d" % (k + 1), xh + k * 15.24, yh, value="M3" if k < 2 else "M2")
        gnd(*h.pin("1"))


# ---- RC3 netlist revision 9 (Pod layout agent 16, 2026-12-08; the coordinator's decision, Prompt 75): J1's single-ended
# S pins re-assigned so that on the board each line leaves the connector toward where it goes (docs/LAYOUT.md, "Pod
# layout agent 16's state"; tools/rc3/j1_*.json the candidates and their trials).  The SYZYGY standard fixes the rest;
# S17 (pin 32) stays the one left unconnected (spec 2's population rule).  On this sheet J1 is drawn mirrored, the even
# (upper-row) pins on the left, where the TELEM port's four lines now land, and the odd (lower-row) pins on the right,
# toward ALERT_N's pull-up and the pMCU, the TX_EN and PPS translators and TRIG OUT.
J1_S_RC21 = {"S_TX_EN": "14", "S_ALERT_N": "16", "S_RX_SEL": "17", "S_GNSS_EN": "18", "S_REF_MON": "19", "S_TRIG": "20",
             "S_F9PB_SDA": "21", "S_F9PA_SDA": "22", "S_FC_TX": "23", "S_FC_RX": "24", "S_FC_RTS": "25", "S_PPS_F9P": "26",
             "S_FC_CTS": "27", "S_PPS": "28", "S_F9PA_SCL": "29", "S_F9PB_SCL": "30", "S_PPS_F9PB": "31"}
J1_S_RC3 = {"S_FC_TX": "14", "S_FC_RTS": "16", "S_ALERT_N": "17", "S_FC_CTS": "18", "S_TX_EN": "19", "S_FC_RX": "20",
            "S_PPS": "21", "S_GNSS_EN": "22", "S_REF_MON": "23", "S_RX_SEL": "24", "S_PPS_F9PB": "25", "S_PPS_F9P": "26",
            "S_TRIG": "27", "S_F9PA_SDA": "28", "S_F9PB_SCL": "29", "S_F9PA_SCL": "30", "S_F9PB_SDA": "31"}
S_LINE = {"14": 0, "16": 1, "17": 2, "18": 3, "19": 4, "20": 5, "21": 6, "22": 7, "23": 8, "24": 9, "25": 10, "26": 11,
          "27": 12, "28": 13, "29": 14, "30": 15, "31": 16, "32": 17}
# the S lines that leave this sheet (a hierarchical label at J1's pin) and their shapes
S_OFF_SHEET = [("S_RX_SEL", "output"), ("S_GNSS_EN", "output"), ("S_REF_MON", "input"), ("S_F9PA_SDA", "bidirectional"),
               ("S_F9PA_SCL", "bidirectional"), ("S_F9PB_SDA", "bidirectional"), ("S_F9PB_SCL", "bidirectional"),
               ("S_PPS_F9P", "input"), ("S_PPS_F9PB", "input")]


def jpin(net):
    """J1's pin for an S line: RC3 revision 9 on, the re-assigned map; before it (and RC2.1), the first one."""
    return (J1_S_RC3 if U.RC3 >= 9 else J1_S_RC21)[net]


def sname(net):
    """'S6' for the S line a net is on (in this revision)."""
    return "S%d" % S_LINE[jpin(net)]


# right of J1 (revision 9): the columns the lower-row lines take, the TX_EN and PPS translators, TRIG OUT, P2C_CLK's bias
X9_ALERT = XR + 17.78                  # ALERT_N's way up to the pMCU's row (clear of the RX/REFCLK labels)
X9_TRIG = XR + 20.32                   # TRIG's way down to its buffer
X9_PPS = XR + 22.86                    # S_PPS's way down to its translator
X9_P2CN, X9_P2CP = XR + 12.7, XR + 15.24    # P2C_CLK's two legs down to their bias, under the TRIG and PPS blocks
Y9_PPS = YM + 3.81                     # U403's row: PPS_3V3's own row into the pMCU (the translator taps it at XD)
Y9_TRIG = 487.68                       # U415's row
Y9_P2C = 505.46                        # P2C_CLK_P's row (N 35.56 below)
X9_TX = 322.58                         # U401's A pin
X9_U403 = 271.78                       # U403's A pin
XE9_1, XE9_2 = 418.11, 420.65          # SZG_SDA's and SZG_SCL's way down to their rows (right of the translators)
Y9_SZG = 368.3                         # SZG_SCL's row over J1 (SZG_SDA's 2.54 below), above ALERT_N's pull-up
# left of J1: the TELEM port's two outgoing lines down to U905
X9_CTS, X9_RX = 162.56, 167.64         # S_FC_CTS's way down (outer), S_FC_RX's (inner)


def connector9():
    """J1 drawn mirrored (revision 9): the lanes' and the off-sheet S lines' hierarchical labels on the side their pins
    are, VIO, the supplies' flags."""
    title(XL - 1.6, Y9_SZG - 5.08, "J1: SYZYGY pod connector, Port B (drawn mirrored: the upper row left)", size=1.5)
    j = part("QTH020", "J1", XJ, YJ, mirror="y", value="SYZYGY TXR-2 (Brain-1 Port B)", ref_at=(XJ, YJ - 27.94),
             val_at=(XL + 2.54, YJ + 38.1))
    pin = j.pin

    def label(n, name, shape):
        x, y = pin(n)
        if x < XJ:
            W((x, y), (x - 5.08, y))
            hier(x - 5.08, y, name, shape, 180)
        else:
            W((x, y), (x + 2.54, y))
            hier(x + 2.54, y, name, shape, 0)
    for n, name, shape in (("5", "RX0_P", "input"), ("7", "RX0_N", "input"), ("9", "RX1_P", "input"), ("11", "RX1_N", "input"),
                           ("13", "REFCLK_P", "input"), ("15", "REFCLK_N", "input"),
                           ("6", "TX0_P", "output"), ("8", "TX0_N", "output"), ("10", "TX1_P", "output"), ("12", "TX1_N", "output")):
        label(n, name, shape)
    for name, shape in S_OFF_SHEET:
        label(jpin(name), name, shape)
    for n in ("37", "32", "34", "36", "38"):
        U.S.nc(*pin(n))
    # VIO: out of pin 39 (right), down a row and right, clear of P2C_CLK's legs above it
    vx, vy = pin("39")
    W((vx, vy), (vx + 2.54, vy), (vx + 2.54, vy + 5.08), (vx + 7.62, vy + 5.08))
    flag("VIO", vx + 7.62, vy + 5.08)
    px, py = pin("2")
    W((px, py), (px - 2.54, py))
    flag("+5V_SZG", px - 2.54, py)
    px, py = pin("40")
    W((px, py), (px - 10.16, py))
    flag("+3V3_SZG", px - 10.16, py)
    gnd(*pin("0"))
    return j


def p2c_bias9(j):
    """P2C_CLK (revision 9: pins 33/35 on J1's right): the legs drop past VIO and TRIG OUT to the bias, laid out as
    before turned toward the right: 2 x 49.9 ohm across the pair, the centre at VIO / 3 (20 k / 10 k) and decoupled,
    the hierarchical labels at the block's right."""
    (xp, yp), (xn, yn) = j.pin("33"), j.pin("35")
    yP, yN = Y9_P2C, Y9_P2C + 35.56
    xr, xb, xc, xl = 274.32, 284.48, 294.64, 307.34
    W((xp, yp), (X9_P2CP, yp), (X9_P2CP, yP), (xl, yP))
    W((xn, yn), (X9_P2CN, yn), (X9_P2CN, yN), (xl, yN))
    hier(xl, yP, "P2C_CLK_P", "input", 0)
    hier(xl, yN, "P2C_CLK_N", "input", 0)
    ym = (yP + yN) / 2
    t1, b1 = vpart("R 49.9", "R401", xr, yP + G + 3.81, text="left")
    t2, b2 = vpart("R 49.9", "R402", xr, yN - G - 3.81, text="left")
    W((xr, yP), t1)
    W(b2, (xr, yN))
    W(b1, (xr, ym), t2)
    J(xr, yP)
    J(xr, yN)
    J(xr, ym)
    W((xr, ym), (xb, ym), (xc, ym))
    J(xb, ym)
    pu("R 20k", "R403", xb, ym, "VIO", text="right")
    pd("R 10k", "R404", xb, ym, text="left")
    pd("C 100nF", "C401", xc, ym, text="right")
    note(xl + 25.4, yP, "P2C_CLK: the LMK1D1204's LVDS, AC-coupled on the signal sheet, re-biased here: 2 x 49.9 ohm "
         "across the pair (the 100 ohm termination), its centre at VIO / 3 (20 k / 10 k; 1.1 V at VIO 3.3 V, inside "
         "LVDS_25's input range: the FPGA's DIFF_TERM stays FALSE).  With VIO off the bias is 0 V: nothing reaches the "
         "carrier before VIO is good (SYZYGY 2.5).", cols=30, size=1.0)


def smartvio9(j, m, row):
    """Revision 9: the SmartVIO I2C leaves J1's right (pins 1, 3), up and over to its column and down to PB6 / PB7;
    R_GA (pin 4, now left) climbs past J1's top to the pMCU's PA0 row with its 10 k up; ALERT_N (S2, pin 17, right)
    climbs to its row with 10 k up to VIO."""
    for n, mp, xu, yo, xe in (("1", "45", XR + 5.08, Y9_SZG, XE9_2), ("3", "46", XR + 7.62, Y9_SZG + 2.54, XE9_1)):
        px, py = j.pin(n)
        tx, ty = row[mp]
        W((px, py), (xu, py), (xu, yo), (xe, yo), (xe, ty), (tx, ty))
    U.name(XR + 33.02, Y9_SZG, "SZG_SCL", size=1.0)
    U.name(XR + 20.32, Y9_SZG + 2.54, "SZG_SDA", size=1.0)
    px, py = j.pin("4")
    tx, ty = row["11"]
    xr = XL - 7.62
    W((px, py), (xr, py), (xr, ty), (tx, ty))
    J(320.04, ty)
    pu("R 10k", "R425", 320.04, ty, "+3V3")
    U.name(330.2, ty, "R_GA")
    px, py = j.pin(jpin("S_ALERT_N"))
    tx, ty = row["17"]
    W((px, py), (X9_ALERT, py), (X9_ALERT, ty), (tx, ty))
    J(403.86, ty)
    pu("R 10k", "R426", 403.86, ty, "VIO")
    U.name(X9_ALERT + 10.16, ty, "S_ALERT_N")


def tx_en9(j, row):
    """Revision 9: TX_EN as tx_en(), its translator at the pin's height right of J1; TX_EN_3V3 rises to the pMCU's
    PA12 row after its pull-down, its label and its LED (the LED's branch climbs above the line)."""
    sx, sy = j.pin(jpin("S_TX_EN"))
    u = U.part_at_pin("LVC1T45", "U401", "3", X9_TX, sy, ref_at=(X9_TX + 2.54, sy + 10.9), val_at=(X9_TX + 12.7, sy + 9.5))
    ax, ay = u.pin("3")
    W((sx, sy), (ax, ay))
    J(X9_TX - 15.24, sy)
    pd("R 1k", "R405", X9_TX - 15.24, sy)
    U.name(X9_TX - 40.64, sy, "S_TX_EN")
    dx, dy = u.pin("5")
    W((dx, dy), (dx - 2.54, dy), (dx - 2.54, dy + 5.08), (dx - 7.62, dy + 5.08))
    flag("VIO", dx - 7.62, dy + 5.08)
    U.decouple(*u.pin("1"), ["C 100nF"], ["C402"], "VIO", side=-1, pitch=7.62, dy=5.08)
    U.decouple(*u.pin("6"), ["C 100nF"], ["C403"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*u.pin("2"))
    bx, by = u.pin("4")
    tx, ty = row["34"]
    xj = bx + 66.04                              # the line's step up to PA12's row
    W((bx, by), (xj, by), (xj, ty), (tx, ty))
    J(bx + 10.16, by)
    pd("R 10k", "R406", bx + 10.16, by)
    xh = bx + 17.78                              # off the sheet (the flip-flops' enable gates, signal sheet)
    J(xh, by)
    W((xh, by), (xh, by + 7.62), (xh + 2.54, by + 7.62))
    hier(xh + 2.54, by + 7.62, "TX_EN_3V3", "output", 0)
    xl, yl = bx + 30.48, by - 12.7               # its LED, above the line
    J(xl, by)
    W((xl, by), (xl, yl))
    a, b = rs("R 1k", "R441", xl + 7.62, yl)
    W((xl, yl), a)
    W(b, led("D404", b[0] + 7.62, yl, "TX"))
    U.name(bx + 45.72, by, "TX_EN_3V3")
    note(262, 334, "TX_EN: 74LVC1T45 level translator.  The FPGA's %s at VIO, translated to 3.3 V for the flip-flops' "
         "enable gates and the pMCU (PA12).  Pulled down on both sides: an absent, unconfigured or VIO-off carrier "
         "leaves both outputs silent.  %s's pull-down is 1 k: the FPGA's pull-ups during configuration (up to 330 uA) "
         "reach only 0.33 V." % (sname("S_TX_EN"), sname("S_TX_EN")), cols=56, size=1.27)


def telem9(j):
    """Revision 9: the TELEM port as telem_port() draws it, its four S lines on J1's left (the upper row): S_FC_TX and
    S_FC_RTS from U904 over the top of the block, S_FC_CTS and S_FC_RX down to U905 (the one crossing on this sheet that
    no symbol removes: U905's gate 1 takes S_FC_RX, the lower pin, and its gate 2 S_FC_CTS)."""
    xj, yj = 30.48, 430.53
    title(xj - 10, 352, "The Cube Orange's TELEM port: Pixhawk standard JST GH-6", size=1.6)
    c = part("GH6", "J406", xj, yj, value="TELEM", ref_at=(xj - 6.35, yj - 12.7), val_at=(xj - 6.35, yj - 11.43))
    U.S.nc(*c.pin("1"))
    gx, gy = c.pin("6")
    W((gx, gy), (gx + 2.54, gy))
    gnd(gx + 2.54, gy)
    gnd(*c.pin("MP"))
    (txx, txy), (rxx, rxy), (ctx, cty), (rtx, rty) = c.pin("2"), c.pin("3"), c.pin("4"), c.pin("5")
    yT, yR = 370.84, 398.78
    b4 = part("LVC2G17", "U904", 135.0, yT + G, ref_at=(135.0 - 16.51, yT - 1.5), val_at=(135.0 + 2.54, yT + G + 6.0))
    a1, a2, y1, y2 = b4.pin("1"), b4.pin("3"), b4.pin("6"), b4.pin("4")
    xa, xb = 49.53, 64.77
    W((txx, txy), (xa, txy), (xa, yT))
    W((rtx, rty), (xb, rty), (xb, yR))
    for y, x0, esd, rser, rpu, pin_a, nm in ((yT, xa, "D405", "R442", "R443", a1, "FC_TX"),
                                             (yR, xb, "D406", "R445", "R446", a2, "FC_RTS")):
        xe, xs, xn = x0 + 11.43, x0 + 26.67, x0 + 39.37
        a, b = rs("R 100", rser, xs, y)
        W((x0, y), a)
        J(xe, y)
        pd("ESD", esd, xe, y)
        U.name(x0 + 1.27, y, nm)
        if y == pin_a[1]:
            W(b, pin_a)
        else:
            W(b, (pin_a[0] - 5.08, y), (pin_a[0] - 5.08, pin_a[1]), pin_a)
        J(xn, y)
        pu("R 10k", rpu, xn, y, "+3V3")
        U.name(xn + 1.9, y, nm + "_B")
    # C424 is not fitted since RC3.1: it stands under the front of the mated TELEM plug (mech/plug_check.py)
    U.decouple(*b4.pin("5"), ["C 100nF"], ["C424"], "VIO", side=+1, pitch=7.62, dy=5.08,
               dnp=("C424",))
    gnd(*b4.pin("2"))
    for (ox, oy), rref, xt, nm, above in ((y1, "R444", 172.72, "FC_TX", True), (y2, "R447", 170.18, "FC_RTS", False)):
        a, b = rs("R 33", rref, 160.02, oy, above=above)
        W((ox, oy), a)
        px, py = j.pin(jpin("S_" + nm))
        W(b, (xt, oy), (xt, py), (px, py))
        U.name(ox + 0.6, oy, nm + "_OUT", size=1.0)
        U.name(xt + 2.54, py, "S_" + nm, size=1.0)
    yX, yC = Y_LOOP, Y_LOOP + 25.4
    b5 = part("LVC2G17", "U905", 106.68, yX + G, mirror="y", ref_at=(106.68 + 3.81, yX + G - 8.89), val_at=(106.68 + 2.54, yX + G + 10.16))
    i1, i2, o1, o2 = b5.pin("1"), b5.pin("3"), b5.pin("6"), b5.pin("4")
    # S_FC_RX (the lower of the two pins) takes the inner column to gate 1, S_FC_CTS the outer to gate 2
    px, py = j.pin(jpin("S_FC_RX"))
    W((px, py), (X9_RX, py), (X9_RX, i1[1]), i1)
    J(X9_RX, i1[1] - 25.4)
    W((X9_RX, i1[1] - 25.4), (X9_RX + 5.08, i1[1] - 25.4))
    pu("R 10k", "R448", X9_RX + 5.08, i1[1] - 25.4, "VIO")
    U.name(X9_RX + 15.24, py, "S_FC_RX", size=1.0)
    px, py = j.pin(jpin("S_FC_CTS"))
    W((px, py), (X9_CTS, py), (X9_CTS, i2[1]), i2)
    J(X9_CTS, i2[1] - 12.7)
    W((X9_CTS, i2[1] - 12.7), (X9_CTS - 5.08, i2[1] - 12.7))
    pu("R 10k", "R450", X9_CTS - 5.08, i2[1] - 12.7, "VIO", text="left")
    U.name(X9_RX + 15.24, py, "S_FC_CTS", size=1.0)
    xr2, xe2 = 78.74, 67.31
    for (ox, oy), yl, rref, esd, xd, (cx, cy), nm in ((o1, yX, "R449", "D407", 59.69, (rxx, rxy), "FC_RX"),
                                                     (o2, yC, "R451", "D408", 54.61, (ctx, cty), "FC_CTS")):
        a, b = rs("R 100", rref, xr2, yl, flip=True)
        if yl == oy:
            W((ox, oy), b)
        else:
            W((ox, oy), (ox - 2.54, oy), (ox - 2.54, yl), b)
        W(a, (xd, yl), (xd, cy), (cx, cy))
        J(xe2, yl)
        pd("ESD", esd, xe2, yl)
        U.name(b[0] + 0.6, yl, nm + "_OUT", size=1.0)
        U.name(xd + 0.6, yl, nm, size=1.0)
    U.decouple(*b5.pin("5"), ["C 100nF"], ["C425"], "VIO", side=-1, pitch=7.62, dy=5.08)
    gnd(*b5.pin("2"))
    note(20.32, 292, "TELEM (JST GH-6, Pixhawk connector standard, 3.3 V UART, a 1:1 cable): VCC 1 not connected (the "
         "pod takes nothing from the autopilot); its TX 2 and RTS 5 in through 100 ohm and a 74LVC2G17 Schmitt buffer at "
         "VIO, 33 ohm onto %s and %s; %s and %s (the Brain-1's TX and RTS) out through the other 74LVC2G17 and 100 ohm "
         "to its RX 3 and CTS 4.  ESD at every pin; 10 k up to +3V3 at the autopilot's TX and RTS (on +3V3 so a live "
         "autopilot cannot lift VIO before SmartVIO turns it on), 10 k up to VIO on %s and %s (idle high, not clear to "
         "send, while the carrier does not drive them).  The Brain-1 speaks MAVLink on it." % (
             sname("S_FC_TX"), sname("S_FC_RTS"), sname("S_FC_RX"), sname("S_FC_CTS"), sname("S_FC_RX"),
             sname("S_FC_CTS")), cols=60, size=1.27)


def pps9(j, m):
    """Revision 9: PPS IN as pps_in() draws it, the translator (B at 3.3 V to A at VIO, DIR low) moved right of J1 onto
    PPS_3V3's own row into the pMCU: its B side taps that row at XD, its A side meets S_PPS coming down from J1."""
    y = Y_PPS
    title(25.4, y - 17.78, "PPS input", size=2.0)
    jp = part("SMA", "J402", 40.64, y, value="PPS IN", mirror="y", ref_at=(45.72, y - 8.89), val_at=(45.72, y - 3.81))
    gnd(*jp.pin("2"))
    xs, ys = jp.pin("1")
    x1, x2, x3 = 55.88, 73.66, 88.9
    a, b2 = rs("R 1k", "R409", 104.14, ys)
    W((xs, ys), a)
    J(x1, ys)
    pd("ESD", "D401", x1, ys)
    J(x2, ys)
    t, b = vpart("R 49.9", "R407", x2, ys + G + 3.81, text="right", fsize=1.27, dnp=True)
    W((x2, ys), t)
    gnd(*b)
    J(x3, ys)
    pd("R 100k", "R408", x3, ys)
    buf = U.part_at_pin("LVC1G17", "U402", "2", b2[0] + 6.35, ys, ref_at=(b2[0] + 6.35 - 3.81, ys + 9.6), val_at=(b2[0] + 6.35 + 12.7, ys + 8.0))
    W(b2, buf.pin("2"))
    U.S.nc(*buf.pin("1"))
    U.decouple(*buf.pin("5"), ["C 100nF"], ["C404"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*buf.pin("3"))
    yx, yy = buf.pin("4")
    xn = yx + 12.7
    # PPS_3V3 on to the pMCU: along the row, up XD, across under the Tag-Connect, into PA15; the translator taps it at XD
    mx, my = m.pin("37")
    yr = Y9_PPS
    W((yx, yy), (XD, yy), (XD, yr), (XF - 2.54, yr), (XF - 2.54, my), (mx, my))
    U.name(xn + 2.54, yy, "PPS_3V3")
    J(xn + 22.86, yy)
    W((xn + 22.86, yy), (xn + 22.86, yy - 2.54))
    tpad("TP407", xn + 22.86, yy - 2.54, "PPS")
    tr = U.part_at_pin("LVC1T45", "U403", "3", X9_U403, yr, ref_at=(X9_U403 + 2.54, yr + 10.9), val_at=(X9_U403 + 12.7, yr + 9.5))
    bx, by = tr.pin("4")
    W((bx, by), (XD, by))
    J(XD, by)
    dx, dy = tr.pin("5")                         # DIR low: B to A
    W((dx, dy), (dx - 2.54, dy), (dx - 2.54, dy + 5.08))
    gnd(dx - 2.54, dy + 5.08)
    U.decouple(*tr.pin("1"), ["C 100nF"], ["C405"], "VIO", side=-1, pitch=7.62, dy=5.08)
    U.decouple(*tr.pin("6"), ["C 100nF"], ["C406"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*tr.pin("2"))
    ax, ay = tr.pin("3")
    px, py = j.pin(jpin("S_PPS"))
    W((px, py), (X9_PPS, py), (X9_PPS, ay), (ax, ay))
    U.name(X9_PPS + 1.27, ay, "S_PPS")
    note(xs - 10, ys + 22, "PPS IN takes the GPSDO's 1PPS (3.3 V or 5 V CMOS, high impedance; fit the 49.9 ohm for a "
         "source that wants 50 ohm).  The 74LVC1G17 Schmitt buffer squares it for the pMCU's timer capture (PPS_3V3) "
         "and the 74LVC1T45 translator (U403, right of J1) puts it on %s at VIO, high-impedance until VIO is up." %
         sname("S_PPS"), cols=60, size=1.27)


def trig9(j):
    """Revision 9: TRIG OUT as trig_out(), its line down from J1's right to the buffer under the translators."""
    px, py = j.pin(jpin("S_TRIG"))
    xv, y = X9_TRIG, Y9_TRIG
    b = U.part_at_pin("LVC1G17", "U415", "2", xv + 22.86, y, ref_at=(xv + 22.86 - 3.81, y + 9.6), val_at=(xv + 22.86 + 12.7, y + 8.0))
    W((px, py), (xv, py), (xv, y), b.pin("2"))
    J(xv + 10.16, y)
    pd("R 10k", "R455", xv + 10.16, y)
    U.name(xv + 1.27, y, "S_TRIG")
    U.S.nc(*b.pin("1"))
    U.decouple(*b.pin("5"), ["C 100nF"], ["C434"], "+3V3", side=+1, pitch=7.62, dy=5.08)
    gnd(*b.pin("3"))
    ox, oy = b.pin("4")
    a, b2 = rs("R 68 1206 0.5W" if U.RC3 >= 2 else "R 68", "R456", ox + 11.43, oy)
    W((ox, oy), a)
    U.name(ox + 0.6, oy, "TRIG_BUF", size=1.0)
    jk = U.part_at_pin("MMCX", "J404", "1", b2[0] + 12.7, oy, value="TRIG OUT", production="fit", ref_at=(b2[0] + 12.7, oy - 6.35), val_at=(b2[0] + 12.7, oy - 5.08))
    W(b2, jk.pin("1"))
    U.name(b2[0] + 0.6, oy, "TRIG_OUT", size=1.0)
    gnd(*jk.pin("2"))
    note(xv + 60, y - 6, "TRIG OUT: SYZYGY %s (the Brain-1's gateware: pattern start, a PPS marker or a register's "
         "choice), 10 k down so an undriven line is low, a 74LVC1G17 Schmitt buffer on +3V3 and 68 ohm (short-proof; "
         "about 1.4 V into 50 ohm) to an MMCX." % sname("S_TRIG"), cols=44, size=1.27)


def build(S):
    U.begin(S, ref_base=400)
    title(20, 18, "Control: the SYZYGY connector, power, and the pod's microcontroller", size=3.0)
    if U.RC3 >= 9:                               # (agent 16: J1's S pins re-assigned, the sheet's J1 drawn mirrored)
        j = connector9()
        p2c_bias9(j)
        m, row = mcu()
        smartvio9(j, m, row)
        tx_en9(j, row)
        mcu_left(m, row)
        mcu_right(m)
        telem9(j)
        pps9(j, m)
        trig9(j)
    else:
        j = connector()
        p2c_bias(j)
        m, row = mcu()
        smartvio(j, m, row)
        tx_en(j, row)
        mcu_left(m, row)
        mcu_right(m)
        telem_port(j)
        pps_in(j, m)
        trig_out(j)
    power()
    sensors(row)
    rails_and_holes()
    band_note()
    if U.RC3 >= 3:
        level_adcs()


# ---- RC3 revision 3 (Schematic agent 3; item 4, DECISIONS A4; drawn as the ECP5's rp14 level_adc) ----------------------
LEVEL = {"A": dict(u="U416", x=800.1, strap="scl", addr="0x47", c_a="C436", c_d="C437", c_det="C438", c_cml="C439",
                   c_ref="C440", c_pair="C441", r_det="R457", r_cml="R458", r_top="R459", r_ref="R460"),
         "B": dict(u="U417", x=1000.76, strap="sda", addr="0x46", c_a="C442", c_d="C443", c_det="C444", c_cml="C445",
                   c_ref="C446", c_pair="C447", r_det="R461", r_cml="R462", r_top="R463", r_ref="R464")}
Y_LEVEL = 731.52


def level_adc(lane):
    """One lane's 16-bit converter, beside that lane's transmit flip-flop in the heated zone, on the sensors' bus.  It
    reads the flip-flop's thermometer (an NTC under the chip), a Kelvin tap of +2V5_CML at the flip-flop's VCC pin, and
    the lane's output detector.  The pMCU's 12-bit readings stay (DET_A and DET_B on PA2/PA3, MON_2V5_CML on PA7).  The
    two lanes are one drawing.  The bus and DET_x meet their other pieces on this sheet by name (the converters stand
    in clear paper below the sensors: nets joined by name SNS_SDA, SNS_SCL, DET_A, DET_B, for that)."""
    d = LEVEL[lane]
    x, y = d["x"], Y_LEVEL
    u = part("ADS112C04", d["u"], x, y, ref_at=(x + 3.81, y - 31.75), val_at=(x + 5.08, y + 31.75))
    U.S.text(x - 85, y - 58, "Lane %s: %s at %s" % (lane, d["u"], d["addr"]), size=1.6, bold=True)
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


def level_adcs():
    title(LEVEL["A"]["x"] - 100, Y_LEVEL - 72, "Level telemetry (RC3): a 16-bit converter with its own reference beside each "
          "transmit flip-flop (ADS112C04; the sensors' bus)", size=1.6)
    for lane in ("A", "B"):
        level_adc(lane)
    note(LEVEL["A"]["x"] - 90, Y_LEVEL + 45, "ADS112C04: a 16-bit delta-sigma converter with a 2.048 V reference of its own "
         "(5 ppm/C typical, 30 at most) and a reference input.  One stands beside each transmit flip-flop, in the heated "
         "zone; the pMCU reads both on the sensors' bus (U416 0x47, U417 0x46).\n"
         "AIN0 - AIN1, the flip-flop's thermometer (MUX 0000, PGA on, external reference): about 11 uA from +3V3_RF "
         "through 100 k, the 10 k NTC under the chip (2.56 k at 65 C, 0.3 uW: 0.3 mK of self-heating) and 200 k thin "
         "film, with REFP and REFN across the 200 k.  The reading is R_ntc / 200 k x gain.  The current is DC and always "
         "on.\n"
         "AIN2, +2V5_CML at the flip-flop's VCC pin (MUX 1010): 16.9 k thin film at the pin and 16.9 k here, half the "
         "rail.  AIN3, the lane's ADL5904 (MUX 1011) through 1 k with 100 nF at the pin.\n"
         "RESET is tied to DVDD and DRDY is open (its section 9.1.3); the pMCU polls the ready bit.", cols=58)


def band_note():
    import bank as BK
    codes = lambda ch: ", ".join("%s %s %s" % (r, *BK.BAND_CODE[ch][r]) for r in BK.ORDER)
    assert BK.PULL["A"] == "+3V3" and BK.PULL["B"] == "GND", "the band selects' pulls are drawn for A up, B down"
    note(420, 262, "Band select: BAND_A_V1 (PB12), BAND_A_V2 (PC15), BAND_B_V1 (PB10), BAND_B_V2 (PC7), each with 100 k.  "
         "PE42540 Table 5 (V1 V2): L L RF1, H L RF2, L H RF3, H H RF4.  The first switch of each channel "
         "takes these, the second V1's inverse and V2 itself (the band sheet).  Channel A: %s (pulled up: row C).  Channel B "
         "(mirrored): %s (pulled down: row D).  PC15 and PC7 were LED_TX and REF_FILTB: the TX LED shows TX_EN_3V3 itself, "
         "and the LTC6957's FILTB stays high (only FILTA is ever switched)." % (codes("A"), codes("B")), cols=70, size=1.27)
    note(545, 262, "The pMCU (STM32G071CBU6, Cortex-M0+ microcontroller) answers the carrier's SmartVIO controller at the "
         "DNA address R_GA sets (0x31 on Port "
         "B) and keeps the pod quiet until it has seen VIO good: REFBUF_SEL stays high-impedance (no REFCLK, no "
         "P2C_CLK), FF_EN_A / FF_EN_B low (no RF), PLL_CE low.  Firmware: firmware/; registers: docs/INTERFACES.md.", cols=60, size=1.27)
    note(300, 262, ("Pulls set the state before the pMCU runs; the heaters are held off by the arm line (HEAT_ARM, PB9: the heat sheet) until the firmware arms them.  " if U.RC3 >= 1 else "Pulls set the state before the pMCU runs: every enable but the four heater set lines (HEAT1_SET to HEAT4_SET), which have none and float until the firmware drives them (the heat sheet).  ") + "Rail monitors: +5V through 20 k / 10 k, +2V5_CML and VIO "
         "through 10 k / 10 k, into the pMCU's "
         "ADC (3.3 V reference).  Out of range: STATUS bit 6 and ALERT_N.  +3V3_PLL and +3V3_RF are no longer monitored "
         "(their pins drive the fourth heater loop); the PLL's lock and the detectors show either failing.  The "
         "detectors' outputs reach the ADC through 1 k (the bootloader drives PA2).", cols=60, size=1.27)
