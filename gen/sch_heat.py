"""The heater sheet (A2): four linear heater loops, their four TMP117s and four TMP1075s.

Each loop: the pMCU's PWM (HEATn_SET), gated by THERM_N (any TMP117 over its limit cuts every heater, in hardware),
filtered by two RC poles and scaled to 0-0.40 V; a TLV9064 op-amp drives a BCP56 so that the 1 ohm emitter
resistor carries the set point as current (0-0.40 A); the collector pulls that current from +5V through five
2 ohm 2512 resistors (1.6 W at full current), which are the heater.  Linear, not switched: no heater edges near
the RF; the transistor's own heat (up to 0.6 W) lands in the zone too.  HEATn_I reads the emitter back.
HEATn_SET has no pull-down (rev B, RC2.1): each net is the pMCU's pin and a gate input, floating until the firmware
drives it.  References 5xx.

The drawing (docs/SCHEMATIC_STYLE.md): the eight thermometers in a row along the top, hanging from the sensors' I2C
bus (two rails, entered once at the left edge); the TMP117s' ALERT outputs joined on the THERM_N rail under them,
which turns down the left side into every loop's gate; the four loops below, each left to right from its set point to
its heater.  Nothing on the sheet is joined by a net name.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import json
_BUD = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "budget.json")))
# (the consistency audit, 2026-12-09) budget.json's "power" is RC3's since then, "power_rc21" RC2.1's; the one note that
# reads it (the BCP56 loop) is RC2.1's drawing
POW = _BUD.get("power_rc21", _BUD["power"])
import sch_util as U
from sch_util import G, part, hpart, vpart, gnd, flag, W, J, label, note, title, box, series, down, up, hier, tap

GROUPS = [("1", "its sites and sensor from sim/thermal_layout.py (sim/THERMAL_LAYOUT.md)"),
          ("2", "its sites and sensor from sim/thermal_layout.py"),
          ("3", "its sites and sensor from sim/thermal_layout.py"),
          ("4", "its sites and sensor (U508) from sim/thermal_layout.py: the zone at 80 x 82 mm needs about 6.5 W in "
                "prop wash, more than three groups give")]

# (RC3 revision 4, Schematic agent 3) the heater loops as S6 set them and the coordinator adopted (2026-12-01; the pod's
# build/s6/heater/, sim/spice/heater_headroom.py and heater_pm.py): a BUK98150-55A pass device through 220 ohm, 0.5 ohm
# sense, and each ladder's full scale reached at +3V3 = 3.0 V (the 74LVC1G08's high level is the ladder's top).  Group 1
# is fed from 3.3 V on its own net (+3V3_HEAT, net-tied to +3V3_SZG at J1 pin 40); groups 2-4 from +5V (after F401, which
# since revision 2 feeds only the heaters).  One row a group, so a group's values change in one place.
HTR = {"1": dict(rail="+3V3_HTR", elem="R 0.56 2512", ohm="0.56", ladder="R 4.87k", vfs="0.416", ifs="0.83", ides="0.75",
                 p="2.48"),
       "2": dict(rail="+5V_HEAT", elem="R 1.5 2512", ohm="1.5", ladder="R 3.09k", vfs="0.276", ifs="0.55", ides="0.50", p="2.5"),
       "3": dict(rail="+5V_HEAT", elem="R 1.5 2512", ohm="1.5", ladder="R 3.09k", vfs="0.276", ifs="0.55", ides="0.50", p="2.5"),
       "4": dict(rail="+5V_HEAT", elem="R 1.5 2512", ohm="1.5", ladder="R 3.09k", vfs="0.276", ifs="0.55", ides="0.50", p="2.5")}
PASS_KEY, GATE_R, SENSE_R = "BUK98150", "R 220", "R 0.5 1206 1W"
X_TH = 20.32                                   # THERM_N's rail down the left side, into every gate
Y_SDA, Y_SCL = 45.72, 50.8                     # the sensors' I2C bus: two rails above the row of thermometers
Y_CHIP = 81.28                                 # the row of thermometers
Y_TH = 104.14                                  # THERM_N's rail under the TMP117s
X_117 = [76.2 + 55.88 * k for k in range(4)]
X_1075 = [345.44 + 55.88 * k for k in range(4)]
X_GATE = 55.88                                 # each gate's pin 1
Y_LOOP = [149.86 + 62.23 * k for k in range(4)]


def loop(n, yc, unit, where, gate=None):
    """Heater loop n with its set-point row just above yc; the op-amp unit `unit` of U501; its gate U50(n+1), or
    `gate` (loop 4's is U509: U505-U508 are the TMP117s).  Left to right: the set point in, the gate (THERM_N comes
    in from the rail at the left), the two-pole filter and divider, the amplifier, the transistor, the heater string
    up to +5V; HEATn_I leaves at the right."""
    title(X_TH + 7.62, yc - 25, "Heater group %s: %s" % (n, where) + (" (from 3.3 V: +3V3_HTR)" if U.RC3 >= 4 and
                                                                     HTR[n]["rail"] == "+3V3_HTR" else ""), size=1.6)
    h4 = HTR[n] if U.RC3 >= 4 else None
    ys = yc - G
    # the gate: HEATn_SET AND THERM_N
    g = U.part_at_pin("LVC1G08", gate or "U50%d" % (1 + int(n)), "1", X_GATE, ys, val_at=(X_GATE + 17.78, yc + 6.6))
    W((X_GATE - 15.24, ys), g.pin("1"))
    hier(X_GATE - 15.24, ys, "HEAT%s_SET" % n, "input", 180)
    ty = g.pin("2")[1]                                         # the row THERM_N comes in on, from the rail
    if U.RC3 >= 1:
        # RC3 item 1: 100 k to ground on the set line, at the gate (the line was only the pMCU's pin and this input:
        # it floated in reset); THERM_N's tap then passes under it
        xp = X_GATE - 7.62
        J(xp, ys)
        down("R 100k", xp, ys, ref="R%d" % (547 + int(n)), text="left", fsize=1.27)
        ty = yc + 17.78
        bx, by = g.pin("2")
        W((bx, by), (bx - 2.54, by), (bx - 2.54, ty), (X_TH, ty))
    else:
        W(g.pin("2"), (X_TH, ty))
    if U.RC3 >= 2:                       # (RC3 item 8) the gate's own 100 nF at its supply pin (C534-C537, loop order)
        U.decouple(*g.pin("5"), ["C 100nF"], ["C%d" % (533 + int(n))], "+3V3", side=+1, pitch=7.62, dy=5.08, fsize=1.27)
    else:
        flag("+3V3", *g.pin("5"))
    gnd(*g.pin("3"))
    ox, oy = g.pin("4")
    # the filter: 16.9 k, 1 uF, 16.9 k, 1 uF || 4.7 k: 3.3 V of PWM -> 0.403 V, poles near 10 Hz
    r169 = "R 16.9k TF" if U.RC3 >= 5 else "R 16.9k"         # (RC3 revision 5, the Basic-parts pass: one line with the
    a, b = series(r169, ox + 7.62, oy, fsize=1.27)             # Kelvin taps' and NR/SS's 0.1 % part; the same value)
    W((ox, oy), a)
    n1 = b[0] + 6.35
    W(b, (n1, oy))
    J(n1, oy)
    down("C 1uF", n1, oy, text="right", fsize=1.27)
    a, b = series(r169, n1 + 13.97, oy, fsize=1.27)
    W((n1, oy), a)
    n2 = b[0] + 6.35
    W(b, (n2, oy))
    J(n2, oy)
    down("C 1uF", n2, oy, text="right", fsize=1.27)
    n3 = n2 + 12.7
    W((n2, oy), (n3, oy))
    J(n3, oy)
    down(h4["ladder"] if h4 else "R 4.7k", n3, oy, text="right", fsize=1.27)
    xo = n3 + 27.94
    op = part("TLV9064", "U501", xo, yc, unit=unit, ref_at=(xo - 2.54, yc - 7.0), hide_value=True)
    px, py = op.pin({1: "3", 2: "5", 3: "10", 4: "12"}[unit])
    nx, ny = op.pin({1: "2", 2: "6", 3: "9", 4: "13"}[unit])
    qx, qy = op.pin({1: "1", 2: "7", 3: "8", 4: "14"}[unit])
    W((n3, oy), (px - 7.62, oy), (px - 7.62, py), (px, py))
    # the output: 47 ohm into the BCP56's base (RC2.1, 2026-11-27; was 100 ohm: at hFE 25 and 0.40 A the base takes
    # 16 mA, so the op-amp must reach 0.40 + 1.0-1.1 + 16 mA x (R_B + 5) V: 3.08-3.18 V with 100 ohm, more than a
    # TLV9064 on +3V3 gives at that current (about 2.7-2.9 V); 2.23-2.33 V with 47.  Phase margin: tools/podfix/heater_loop.py)
    a, b = series(GATE_R if h4 else "R 47", qx + 10.16, qy, above=True, fsize=1.27)
    W((qx, qy), a)
    q = U.part_at_pin(PASS_KEY if h4 else "BCP56", "Q50%d" % int(n), "1", b[0] + 5.08, qy, ref_at=(b[0] + 16.0, qy - 1.27),
                      val_at=(b[0] + 16.0, qy))
    W(b, q.pin("1"))
    (cx, cy), (ex, ey) = q.pin("2"), q.pin("3")
    # compensation: 1 nF from the output to the inverting input, under the op-amp
    xt = qx + 2.54
    J(xt, qy)
    yk = qy + 8.89
    xl = nx - 3.81
    W((xt, qy), (xt, yk))
    a, b = series("C 1nF C0G", (xt + xl) / 2, yk, above=False, fsize=1.27)
    W((xt, yk), b)
    W(a, (xl, yk))
    W((nx, ny), (xl, ny), (xl, yk))
    J(xl, yk)
    # the emitter: the 1 ohm sense resistor down, the 1 k feedback back along a row below, HEATn_I out to the right
    yf = ey + 12.7
    W((ex, ey), (ex, yf))
    J(ex, yf)
    down(SENSE_R if h4 else "R 1 1206", ex, yf, text="right", fsize=1.27)
    a, b = series("R 1k", (ex + xl) / 2, yf, above=False, fsize=1.27)
    W((ex, yf), b)
    W(a, (xl, yf), (xl, yk))
    # the collector: five 2 ohm 2512 in series up to +5V
    yh = cy - 7.62
    W((cx, cy), (cx, yh))
    x = cx
    for k in range(5):
        a, b = series(h4["elem"] if h4 else "R 2 2512", x + 6.35, yh, fsize=1.27)
        W((x, yh), a)
        x = b[0]
    W((x, yh), (x + 5.08, yh))
    flag(h4["rail"] if h4 else "+5V", x + 5.08, yh)
    xout = x + 12.7
    W((ex, yf), (xout, yf))
    hier(xout, yf, "HEAT%s_I" % n, "output", 0)
    # what is on each node
    T = U.S.text
    T(ox + 1.0, oy + 3.6, "PWM, 3.3 V", size=1.0)
    if h4:
        T(n3 + 4.5, oy - 1.0, "0-%s V" % h4["vfs"], size=1.0)
        T(ex + 14.0, yf - 1.0, "0.5 V/A: 0-%s A" % h4["ifs"], size=1.0)
        T(cx + 5.0, yh + 5.6, "the heater: 5 x %s ohm 2512, %s A design, %s W cap" % (h4["ohm"], h4["ides"], h4["p"]), size=1.0)
    else:
        T(n3 + 4.5, oy - 1.0, "0-0.40 V", size=1.0)
        T(ex + 14.0, yf - 1.0, "1 V/A: 0-0.40 V", size=1.0)
        T(cx + 5.0, yh + 5.6, "the heater: 5 x 2 ohm 2512, 0-0.40 A, 0-1.6 W", size=1.0)
    return g, ty


def bus():
    """The sensors' I2C bus: SNS_SDA and SNS_SCL enter once, at the left edge, and run as two rails over the whole row
    of thermometers; each chip taps down from them.  The two 4.7 k pull-ups stand at the entry."""
    r_scl, r_sda = U.take("R R")                               # (R534 SCL, R535 SDA: the order they were first drawn in)
    x0 = 30.48
    W((x0, Y_SDA), (X_1075[-1] - 17.78, Y_SDA))
    W((x0, Y_SCL), (X_1075[-1] - 22.86, Y_SCL))
    hier(x0, Y_SDA, "SNS_SDA", "bidirectional", 180)
    hier(x0, Y_SCL, "SNS_SCL", "bidirectional", 180)
    up("R 4.7k", x0 + 10.16, Y_SDA, "+3V3", ref=r_sda, fsize=1.27)
    up("R 4.7k", x0 + 22.86, Y_SCL, "+3V3", ref=r_scl, rise=G + Y_SCL - Y_SDA, fsize=1.27)     # its wire crosses SDA's rail


def sensors():
    """The four TMP117s (the loops' own thermometers): on the bus, their ALERT outputs joined on THERM_N's rail."""
    title(X_117[0] - 7.62, 31.5, "Temperature: four TMP117 (+-0.1 C), one in each heater group, on the sensors' I2C bus", size=1.6)
    where = [("0x48", "GND", "loop 1's sensor"), ("0x49", "+3V3", "loop 2's sensor"),
             ("0x4A", "SNS_SDA", "loop 3's sensor"), ("0x4B", "SNS_SCL", "loop 4's sensor")]
    caps = U.take("C C C C")
    for k, (addr, add0, what) in enumerate(where):
        x = X_117[k]
        s = part("TMP117", "U5%02d" % (5 + k), x, Y_CHIP, val_at=(x + 2.54, Y_CHIP + 8.89))
        sda = tap(s.pin("6"), x - 15.24, Y_SDA)
        scl = tap(s.pin("1"), x - 20.32, Y_SCL)
        ax, ay = s.pin("4")
        if add0 == "GND":
            W((ax, ay), (ax - 2.54, ay))
            gnd(ax - 2.54, ay)
        elif add0 == "+3V3":
            W((ax, ay), (ax - 15.24, ay))
            flag("+3V3", ax - 15.24, ay)
        elif add0 == "SNS_SDA":                                # up to SDA's tap, where it turns into the pin
            W((ax, ay), (sda[0], ay), (sda[0], s.pin("6")[1]))
            J(sda[0], s.pin("6")[1])
        else:                                                  # up to SCL's tap
            W((ax, ay), (scl[0], ay), (scl[0], s.pin("1")[1]))
            J(scl[0], s.pin("1")[1])
        U.decouple(*s.pin("5"), ["C 100nF"], [caps[k]], "+3V3", pitch=7.62, dy=10.16)
        gnd(*s.pin("2"))
        tap(s.pin("3"), x + 15.24, Y_TH)                       # ALERT (open drain) down to THERM_N's rail
        U.S.text(x - 22.86, Y_CHIP + 18.0, "%s: %s (ADD0 to %s)" % (addr, what, add0.replace("SNS_", "")), size=1.27)
    # THERM_N: the rail under the four, its 10 k pull-up, out to the pMCU on the right, and down the left side to the gates
    r_th, = U.take("R")
    xe = X_117[-1] + 15.24
    W((X_TH, Y_TH), (xe, Y_TH), (xe + 15.24, Y_TH), (xe + 27.94, Y_TH))
    J(xe, Y_TH)
    if U.RC3 >= 1:
        arm(r_th, xe + 15.24)
    else:
        up("R 10k", xe + 15.24, Y_TH, "+3V3", ref=r_th, fsize=1.27)
    hier(xe + 27.94, Y_TH, "THERM_N", "output", 0)
    U.name(X_TH + 7.62, Y_TH, "THERM_N")


def arm(r_th, xa):
    """RC3 item 1, the heater arm line.  THERM_N's pull-up (R536, now 2.2 k) is fed from HEAT_ARM, a pMCU pin (PB9),
    not from +3V3, and HEAT_ARM has 1 k to ground: with the pMCU blank, in reset or in its ROM bootloader the pin is
    high-impedance, THERM_N sits low and every gate holds its heater off, whatever the set lines do.  The values beat
    the bootloader's own pull-up on PB11 (THERM_N's pMCU pin; 25 k at least): 3.3 V x 3.2 k / 28.2 k = 0.37 V against the
    gate's 0.8 V.  The HEAT LED hangs on HEAT_ARM too (it was on PC14, a pin that may not source current)."""
    ya = Y_TH - 15.24
    t, b = vpart("R 2.2k", r_th, xa, Y_TH - G - 3.81, text="right", fsize=1.27)
    W(b, (xa, Y_TH))
    xr, xl, xh = xa + 22.86, xa + 35.56, xa + 45.72
    W(t, (xa, ya), (xr, ya), (xl, ya), (xh, ya))
    J(xr, ya)
    J(xl, ya)
    down("R 1k", xr, ya, ref="R552", text="right", fsize=1.27)
    r, rb = down("R 1k", xl, ya, net=None, ref="R440", text="right", fsize=1.27)
    rot = next(r_ for r_ in (90, 270) if U.pin_at("LED_R", "1", 0, 0, rot=r_)[1] > U.pin_at("LED_R", "2", 0, 0, rot=r_)[1])
    d = U.part_at_pin("LED_R", "D403", "2", rb[0], rb[1] + G, rot=rot, ref_at=(rb[0] + 3.4, rb[1] + 5.08), hide_value=True)
    W(rb, d.pin("2"))
    gnd(*d.pin("1"))
    U.S.text(rb[0] + 3.4, rb[1] + 8.5, "HEAT: lit while armed", size=1.0)
    hier(xh, ya, "HEAT_ARM", "input", 0)
    U.S.text(xa + 2.0, ya - 1.0, "from the pMCU (PB9)", size=1.0)


def monitors():
    """Four more thermometers for telemetry, not control: TMP1075 (+-1 C max, 0.0625 C steps) at 0x4C-0x4F (A2 high), on
    the same bus.  They show the gradients the loops do not regulate: the cold end, each filter bank, the far end."""
    title(X_1075[0] - 22.86, 31.5, "Temperature telemetry: four TMP1075 (0x4C-0x4F) where the loops do not look", size=1.6)
    where = [("0x4C", ("GND", "GND"), "the cold end, by the regulators", "(outside the zone)"),
             ("0x4D", ("GND", "+3V3"), "channel A's filter bank", ""),
             ("0x4E", ("+3V3", "GND"), "channel B's filter bank", ""),
             ("0x4F", ("+3V3", "+3V3"), "the far end, by the jacks", "(outside the zone)")]
    for k, (addr, (a1, a0), what, more) in enumerate(where):
        x = X_1075[k]
        s = part("TMP1075", "U%d" % (510 + k), x, Y_CHIP, val_at=(x + 2.54, Y_CHIP + 7.62))
        tap(s.pin("1"), x - 17.78, Y_SDA)
        tap(s.pin("2"), x - 22.86, Y_SCL)
        U.S.nc(*s.pin("3"))
        # the address straps: the pins tied high meet one column up to a +3V3 flag, the pins tied low one column
        # down to a ground
        xh, xg = x + 20.32, x + 25.4
        straps = (("5", "+3V3"), ("6", a1), ("7", a0))
        hi = [s.pin(p) for p, net in straps if net == "+3V3"]
        lo = [s.pin(p) for p, net in straps if net == "GND"]
        ytop = s.pin("8")[1]
        W((xh, max(p[1] for p in hi)), (xh, ytop))
        flag("+3V3", xh, ytop)
        for p in hi:
            W(p, (xh, p[1]))
        if lo:
            ybot = s.pin("4")[1] - 2.54
            W((xg, min(p[1] for p in lo)), (xg, ybot))
            gnd(xg, ybot)
            for p in lo:
                W(p, (xg, p[1]))
        U.decouple(*s.pin("8"), ["C 100nF"], ["C%d" % (530 + k)], "+3V3", pitch=7.62, dy=10.16)
        gnd(*s.pin("4"))
        U.S.text(x - 22.86, Y_CHIP + 18.0, "%s: %s" % (addr, what), size=1.27)
        if more:
            U.S.text(x - 22.86, Y_CHIP + 20.5, more, size=1.27)


def feeds(xj):
    """(RC3 revision 4; the coordinator, on T2's shorted-pass-device result) the heater feeds' high-side switches.  A
    shorted pass device bypasses THERM_N, which acts only on the gates; with one group shorted, cover on, on a 40 C day,
    18-32 parts in the zone pass their 85 C rating.  So each feed is switched: U516 from +5V to +5V_HEAT (groups 2-4,
    1.5 A) and U517 from +3V3_HEAT to +3V3_HTR (group 1, 0.75 A), TPS22975N (16 mohm typical, 25 at 105 C).  Both ON
    pins take HEAT_EN, THERM_N halved by 100 k / 100 k: THERM_N is high only while the pMCU has armed the heaters
    (HEAT_ARM) and no TMP117 alerts.  Halved because the switch's VIL is 0.5 V and THERM_N may sit at 0.46 V in the ROM
    bootloader (PB11's pull-up against 2.2 k and 1 k): 0.23 V; armed, about 3.2 V gives 1.6 V against VIH 1.2 V.  The
    divider draws 16 uA through R536's 2.2 k (35 mV).  xj: where THERM_N's rail is tapped."""
    x0, y0 = 430.0, 160.02
    title(x0 - 17.78, y0 - 50.8, "Heater feeds (RC3): high-side switches, on only while THERM_N is high", size=1.6)
    yr = 118.11                                             # THERM_N's branch from its rail, right to the divider
    J(xj, Y_TH)
    W((xj, Y_TH), (xj, yr), (x0, yr))
    U.S.text(x0 - 20.0, yr - 1.0, "THERM_N", size=1.0)
    xs = [x0 + 45.72, x0 + 109.22]
    # the switches first, so that HEAT_EN's row is the ON pins' row
    pins_on = []
    for k, (ref, vin, vout, cin, cb, what) in enumerate((("U516", "+5V", "+5V_HEAT", "C538", "C539", "groups 2-4, 1.5 A"),
                                                       ("U517", "+3V3_HEAT", "+3V3_HTR", "C540", "C541", "group 1, 0.75 A"))):
        xu = xs[k]
        u = part("TPS22975N", ref, xu, y0, ref_at=(xu + 10.16, y0 + 12.7), val_at=(xu + 10.16, y0 + 13.97))
        U.S.text(xu - 12.7, y0 - 33.02, "%s: %s to %s, %s" % (ref, vin, vout, what), size=1.0)
        p1, p2 = u.pin("1"), u.pin("2")
        xi = p1[0] - 5.08
        W(p1, (xi, p1[1]))
        W(p2, (xi, p2[1]), (xi, p1[1]), (xi, p1[1] - 7.62))
        J(xi, p1[1])
        flag(vin, xi, p1[1] - 7.62)
        J(xi, p1[1] - 5.08)
        W((xi, p1[1] - 5.08), (xi - 7.62, p1[1] - 5.08))
        down("C 1uF", xi - 7.62, p1[1] - 5.08, ref=cin, text="left", drop=0, fsize=1.27)
        pins_on.append(u.pin("3"))
        U.decouple(*u.pin("4"), ["C 100nF"], [cb], "+5V", side=+1, pitch=5.08, dy=10.16, fsize=1.27)
        o8, o7 = u.pin("8"), u.pin("7")
        xo = o8[0] + 5.08
        W(o8, (xo, o8[1]))
        W(o7, (xo, o7[1]), (xo, o8[1]), (xo + 7.62, o8[1]))
        J(xo, o8[1])
        flag(vout, xo + 7.62, o8[1])
        U.S.nc(*u.pin("6"))
        U.gnd_row([u.pin("5"), u.pin("9")])
    # the divider: R553 from THERM_N down to HEAT_EN, on the ON pins' row; R554 to ground
    yen = pins_on[0][1]
    a, b = U.vpart("R 100k", "R553", x0, (yr + yen) / 2, text="right", fsize=1.27)
    W((x0, yr), a)
    W(b, (x0, yen))
    J(x0, yen)
    down("R 100k", x0, yen, ref="R554", text="left", fsize=1.27)
    W((x0, yen), pins_on[0])
    U.name(x0 + 1.27, yen, "HEAT_EN", size=1.0)
    # on to U517's ON: down under U516, across, and up into the pin
    xa, xb_ = pins_on[0][0] - 7.62, pins_on[1][0] - 5.08
    ylow = yen + 22.86
    J(xa, yen)
    W((xa, yen), (xa, ylow), (xb_, ylow), (xb_, yen), pins_on[1])


def opamp_rest():
    """U501's power unit (its four amplifiers are the four loops)."""
    x, y = 312.42, 160.02
    p = part("TLV9064", "U501", x, y, unit=5, text="hide")
    U.decouple(*p.pin("4"), ["C 100nF"] + (["C 1uF X7R 16V 0603"] if U.RC3 >= 7 else []), [U.nref("C"), "C542"],
               "+5V" if U.RC3 >= 4 else "+3V3", pitch=12.7 if U.RC3 >= 7 else 7.62)   # (RC3: the gates' drive; rc3_7 the 1 uF)
    gnd(*p.pin("11"))
    U.S.text(x - 12.7, y - 27.5, "U501, TLV9064: quad rail-to-rail op amp.  Its supply" + (" (+5V)" if U.RC3 >= 4 else "") + ";",
             size=1.27)
    U.S.text(x - 12.7, y - 25.0, "units A-D are the four loops' amplifiers.", size=1.27)


# each loop's TLV9064 section (1 A, 2 B, 3 C, 4 D), by where the loop's lines go on the board (2026-11-25, approved:
# CLAUDE_CODE_CHAT.md Prompt 32): the op-amp lies with pins 1-7 (A, B) facing south, toward the feedback resistors,
# and 8-14 (C, D) north; A's output is pin 1 at the west end, B's pin 7 at the east end, C's pin 8 east, D's pin 14
# west.  Loop 1's transistor (Q501) is north-east: C.  Loop 2's (Q502) south-west: A.  Loop 3's (Q503) south-east: B.
# Loop 4's (Q504) west: D, as before.  Until 2026-11-25 loop n had section n, and loop 1's output and loop 3's ran
# round the chip.  Net names: HEATn_SET, HEATn_I and THERM_N are unchanged; only the unnamed Net-(U501x-...) move.
UNIT = {"1": 3, "2": 1, "3": 2, "4": 4}


def build(S):
    U.begin(S, ref_base=500)
    title(20, 18, "Heaters and sensors: the regulated zone's four loops and eight thermometers", size=3.0)
    # (the order of these calls is the order the references were first numbered in: loops 1-3, the TMP117s and the
    # pulls, U501's supply, loop 4, the TMP1075s.  Keep it; where each lands on the sheet is free)
    gates = [loop(n, Y_LOOP[k], UNIT[n], where) for k, (n, where) in enumerate(GROUPS[:3])]    # (gate, THERM_N's row)
    bus()
    sensors()
    opamp_rest()
    gates.append(loop("4", Y_LOOP[3], UNIT["4"], GROUPS[3][1], gate="U509"))      # drawn last: no earlier reference moves
    monitors()
    if U.RC3 >= 4:
        feeds(X_117[-1] + 15.24 + 7.62)
    # THERM_N's rail down the left: from under the TMP117s to the last gate
    rows = [ty for g, ty in gates]
    W((X_TH, Y_TH), (X_TH, rows[-1]))
    for y in rows[:-1]:
        J(X_TH, y)
    xn = 300.0
    if U.RC3 >= 4:
        note(xn, 185, "The loop, left to right (RC3).  74LVC1G08 AND gate: the pMCU's PWM (HEATn_SET) passes only while "
             "THERM_N is high.  Two RC poles near 10 Hz and the ladder's foot (3.09 k; 4.87 k on group 1) turn the gate's "
             "PWM into the set point: full scale 0.276 V (0.416 V) at a 3.3 V high level, so the design current, 0.50 A "
             "(0.75 A), is reached with +3V3 at 3.0 V.  One section of the TLV9064 (on +5V) drives a BUK98150-55A "
             "(N-MOSFET, SOT-223) through 220 ohm so that the 0.5 ohm source resistor sits at the set point; the drain "
             "pulls that current through five 2512s: 1.5 ohm from +5V_HEAT on groups 2-4, 0.56 ohm from +3V3_HTR on "
             "group 1.  Those are the heater.  Linear, not switched: no heater edges near the RF.  1 nF and 1 k close "
             "the loop round the op amp (S6: 72.5-76.6 degrees of phase margin; sim/spice/heater_pm.py).", cols=64, size=1.27)
        note(xn, 235, "Each loop holds HEATn_I (0.5 V/A) at its set point; the pMCU closes the temperature loop (65 C) "
             "by moving the set points and caps each group (2.5 W on groups 2-4, 2.48 W on group 1; firmware's "
             "constants).  With the gate's output low the ladder holds the set point at 0 V and the heater is off.  "
             "100 k holds each set line low at its gate.  THERM_N's pull-up comes from HEAT_ARM (the pMCU's PB9, 1 k to "
             "ground): blank, in reset or in the bootloader the pin is high-impedance, THERM_N stays under 0.4 V and "
             "every gate is shut.  THERM_N also enables the two heater feeds' high-side switches, so a shorted pass "
             "device is cut too: the 5 V heater bus (+5V to +5V_HEAT) and group 1's 3.3 V branch (+3V3_HEAT to "
             "+3V3_HTR, from J1 pin 40 through its own net tie).", cols=64, size=1.27)
    else:
     note(xn, 185, "The loop, left to right.  74LVC1G08 AND gate: the pMCU's PWM (HEATn_SET) passes only while THERM_N is "
         "high.  Two RC poles near 10 Hz and the 4.7 k divider turn 3.3 V of PWM into a 0-0.40 V set point.  One "
         "section of the TLV9064 drives a BCP56 (NPN, SOT-223) so that the 1 ohm emitter resistor sits at the set "
         "point: 0-0.40 A, which the collector pulls from +5V through five 2 ohm 2512 resistors.  Those are the "
         "heater: 0-1.6 W a group.  Linear, not switched: no heater edges near the RF.  47 ohm limits the base drive; "
         "1 nF and 1 k close the loop round the op amp (tools/podfix/heater_loop.py).", cols=64, size=1.27)
     note(xn, 235, "Each loop holds HEATn_I (V across 1 ohm) at its set point.  The pMCU closes the temperature loop "
         "(65 C, firmware/heater.c) by moving the set points; "
         "HEATER_MAX_MW caps the sum (%g W, at most %g W a group: the four groups' prop-wash need, "
         "sim/THERMAL_LAYOUT.md; about %.2f A of the SYZYGY 5 V in all, sim/budget.py).  " % (POW["heater_max_w"], POW["heater_group_max_w"], POW["from_5v_a"]) + "The BCP56 dissipates up to 0.6 W at 0.23 A.  "
         "With the gate's output low the 4.7 k holds the set point at 0 V and the heater is off.  " + (
             "100 k holds each set line low at its gate.  The pMCU's ROM bootloader drives PA9 (HEAT2_SET) and pulls "
             "PA10 (HEAT3_SET) high (AN2606 Table 108), so the set lines are not the protection: the arm line is.  "
             "THERM_N's pull-up comes from HEAT_ARM (the pMCU's PB9, 1 k to ground): blank, in reset or in the "
             "bootloader the pin is high-impedance, THERM_N stays under 0.4 V and every gate is shut.  The firmware "
             "drives HEAT_ARM high once it has checked the sensors' limits; THERM_N low while disarmed is not a trip."
             if U.RC3 >= 1 else
             "HEATn_SET itself has "
             "no pull-down: it is only the pMCU's pin and the gate's input, so with the pMCU in reset the line floats, "
             "the gate's output is undefined and a loop can turn on.  In the pMCU's ROM bootloader PA9 and PA10, which "
             "carry HEAT2_SET and HEAT3_SET, may be driven high (docs/INTERFACES.md 3.5).  The set lines are safe only "
             "once the firmware drives them (first power: docs/BRINGUP.md)."), cols=64, size=1.27)
    note(xn, 280 if not U.RC3 else 290, "THERM_N: the four TMP117 ALERT outputs (open drain) wired together, " +
         ("2.2 k up to HEAT_ARM" if U.RC3 >= 1 else "10 k up") + ".  The pMCU writes each "
         "TMP117's limits into its EEPROM once (therm mode, 85 C / 80 C), so from then on any sensor over 85 C cuts "
         "every heater's PWM at the gates, with no firmware running (a crashed pMCU, the bootloader).  The pMCU reads "
         "THERM_N too.", cols=64, size=1.27)
