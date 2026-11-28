"""Round seven (2026-11-25, docs/TELEMETRY.md, the pod's P column): telemetry and test access, drawn on the sheets
whose nets they touch, each in a free column of its sheet.  Every part is joined by net name (sch_util.pin_to,
series_net), so nothing here depends on where the existing drawing put a wire.

On the signal sheet (signal()):
  1. the reference, counted: the LTC6957-1's OUT2 (turned on: SD2 low), LVPECL with 150 ohm pull-downs at the
     squarer, into an SN65LVDS2 at VIO (100 ohm across its inputs), LVCMOS out to SYZYGY S4 as S_REF_MON;
  2. the LMX2572's Vtune through 100 k into a TLV9061 follower: VTUNE_MON to the slow ADC;
  4. two ADL5904 level monitors, as the output channels' (220 ohm / 49.9 ohm tap, 10 nF in, DECL, CRMS, VIN-):
     the reference at the squarer's input (a 330 ohm pick-off after the 6 dB pad: about -14 dB at the pad's
     output, -24 to -4 dBm for a -4 to +16 dBm source), and the bit clock at the fanout's Q2+ (470 ohm: about -18 dBm
     from LVPECL's 0.8 Vpp);
  9. MMCX test points, each behind a 1 k pick-off (into the scope's 50 ohm, -26.4 dB; 0.21 dB on the line: 470 ohm had
     cost 0.41 dB, the ECP5 board's correction of 2026-11-25):
     the squarer's OUT1+, the fanout's Q0+, each channel's balun output (before the rows) and its attenuator's input
     (after the rows and the stubs, at the detector tap); and the LMK1D1204's spare OUT2 (it had 100 ohm across it),
     each leg AC-coupled, + to the jack, - into 49.9 ohm.
On the control sheet (control()):
  3. an ADS7128 8-channel 12-bit ADC on the sensors' bus at 0x10 (ADDR open): AIN0 Vtune, AIN1 the reference's
     level, AIN2 the bit clock's, AIN3 and AIN4 spares on test pads, AIN5-AIN7 open;
  5. two TMP1075s at 0x50 and 0x51 (A2 low, A1 to SDA, A0 to SDA / SCL: clear of the TMP117s' 0x48-0x4B and the
     first four TMP1075s' 0x4C-0x4F): the clock section and the 5 V entry;
  6. a BME688 (the BME280's stocked equivalent, the BME680's pins) at 0x76;
  7. an LSM6DSO 6-axis IMU at 0x6A;
  8. TRIG OUT: SYZYGY S5 (10 k down) through a 74LVC1G17 on +3V3 and 68 ohm to an MMCX (short-proof);
  test pads: the slow ADC's spares, the sensors' I2C, SPI, PPS and every rail.
On the GNSS sheet (gnss()): each sampler's D input, a 1 k pick-off to an MMCX.
"""
import sch_util as U
from sch_util import G, part, gnd, flag, W, label, note, title, series_net
from sch_util import pin_to as _pin_to

X_SIG, X_CTL, X_GN = 706.12, 609.6, 916.94      # the free columns (each sheet's drawing ends to their left)


def pin_to(pl, n, net, length=7.62, shape=None):
    """sch_util.pin_to with ground on a short stub (its symbol then clears the neighbouring pins' labels, which stand
    further out)."""
    return _pin_to(pl, n, net, length=2.54 if net == "GND" else length, shape=shape)


def det(x, y, ref, src, tap, name):
    """An ADL5904 level monitor fed from net `src` through `tap` ohm into 49.9 ohm: as the output channels' (the
    signal sheet's channel()), its VRMS out as the hierarchical label `name` (to the control sheet's ADC)."""
    t, inn = name + "_T", name + "_IN"
    series_net(tap, U.nref("R"), x, y, src, t)
    series_net("R 49.9 TF", U.nref("R"), x + 25.4, y + 10.16, t, "GND")
    series_net("C 10nF C0G", U.nref("C"), x + 40.64, y, t, inn)
    d = part("ADL5904", ref, x + 88.9, y + 10.16)
    decl, declr, crms, vinm = name + "_DECL", name + "_DECLR", name + "_CRMS", name + "_VINM"
    for pin, net in (("1", inn), ("2", "NC"), ("6", "NC"), ("8", "NC"), ("3", "NC"), ("12", "NC"), ("13", "NC"),
                     ("4", decl), ("9", crms), ("5", "+3V3_RF"), ("7", "+3V3_RF"), ("14", "+3V3_RF"), ("15", "GND"),
                     ("16", vinm), ("11", "GND"), ("EP", "GND")):
        # staggered stubs: the bottom row's pins are 2.54 mm apart, their labels and flags would touch
        pin_to(d, pin, net, length={"7": 15.24, "14": 22.86, "16": 7.62, "4": 15.24, "9": 7.62}.get(pin, 7.62))
    pin_to(d, "10", name, length=7.62, shape="output")
    yd = y + 63.5
    series_net("R 4.02", U.nref("R"), x, yd, decl, declr)
    series_net("C 100nF", U.nref("C"), x + 30.48, yd, declr, "GND")
    series_net("C 100nF", U.nref("C"), x + 55.88, yd, decl, crms)
    series_net("R 10k", U.nref("R"), x + 81.28, yd, "+3V3_RF", vinm)
    series_net("C 100pF", U.nref("C"), x + 101.6, yd, "+3V3_RF", "GND")
    series_net("C 100nF", U.nref("C"), x + 116.84, yd, "+3V3_RF", "GND")
    return d


def mmcx(x, y, ref, src, value, tap="R 1k", key="MMCX"):
    """An MMCX test point behind a pick-off from net `src` (tap None: straight on, the net is the jack's own); key
    "MMCXS" (Samtec's SMT MMCX) where a through-hole one has no room on both sides; no U.FL (Prompt 45)."""
    jn = "TP_" + value.replace(" ", "_")
    if tap:
        series_net(tap, U.nref("R"), x, y, src, jn)
    else:
        jn = src
    j = part(key, ref, x + 40.64, y, value=value)
    pin_to(j, "1", jn)
    pin_to(j, "2", "GND")
    return j


def signal(S):
    x = X_SIG
    title(x, 30, "Telemetry and test access (round seven, docs/TELEMETRY.md)", size=2.0)
    # 1. REF_MON: OUT2's legs pulled down at the squarer (150 ohm, as OUT1's), 100 ohm across at the receiver
    series_net("R 150", U.nref("R"), x, 60.96, "REF_OUT2P", "GND")
    series_net("R 150", U.nref("R"), x + 10.16, 60.96, "REF_OUT2N", "GND")
    series_net("R 100", U.nref("R"), x + 25.4, 50.8, "REF_OUT2P", "REF_OUT2N")
    rx = part("SN65LVDS2", "U105", x + 66.04, 55.88)
    pin_to(rx, "3", "REF_OUT2P")
    pin_to(rx, "4", "REF_OUT2N")
    pin_to(rx, "1", "VIO")
    pin_to(rx, "2", "GND")
    pin_to(rx, "5", "S_REF_MON", length=10.16, shape="output")
    series_net("C 100nF", U.nref("C"), x + 91.44, 50.8, "VIO", "GND")
    note(x, 75, "REF_MON (TELEMETRY.md item 1): the LTC6957-1's OUT2, on since round seven (SD2 low), LVPECL with its "
         "150 ohm pull-downs, into an SN65LVDS2 (input 0.05-2.35 V, 100 mV threshold) at VIO: the reference, squared, "
         "to SYZYGY S4.  The Brain-1 counts it against its oscillator and each PPS.", cols=60)
    # 2. Vtune: 100 k into a 0.5 pA follower (TELEMETRY.md item 2)
    yv = 109.22
    series_net("R 100k", U.nref("R"), x, yv, "VTUNE", "VTUNE_BUF_IN")
    op = part("TLV9061", "U108", x + 45.72, yv + 2.54)
    pin_to(op, "3", "VTUNE_BUF_IN")
    pin_to(op, "4", "VTUNE_MON")
    pin_to(op, "1", "VTUNE_MON", length=10.16, shape="output")
    pin_to(op, "5", "+3V3")
    pin_to(op, "2", "GND")
    series_net("C 100nF", U.nref("C"), x + 76.2, yv, "+3V3", "GND")
    note(x, yv + 17, "Vtune (item 2): 100 k into a TLV9061 follower (0.5 pA bias: 50 nV across the 100 k), to the slow ADC "
         "as VTUNE_MON.  The 100 k keeps the buffer's input capacitance off the loop filter's 2.2 nF.", cols=60)
    # 4. level monitors
    det(x, 152.4, "U106", "REF_PAD", "R 330", "DET_REF")     # on the pad's output, before the DC block (the routing
                                                             # rework: on REF_SQIN it made the squarer's input a branch)
    det(x, 254.0, "U107", "CLK_Q2P", "R 470", "DET_CLK")
    note(x, 330, "Level monitors (item 4): the reference at the squarer's input (330 ohm into 49.9 ohm), the bit clock at "
         "the fanout's Q2+ (470 ohm): ADL5904s as on the output channels, to the slow ADC as DET_REF and DET_CLK.", cols=60)
    # 9. MMCX test points
    yj = 355.6
    mmcx(x, yj, "J102", "SQ_P", "REF SQ", key="MMCXS")            # SMT MMCX: a through-hole one there displaced the
                                                                  # reference's input network (the routing rework)
    mmcx(x, yj + 20.32, "J103", "CLK_Q0P", "CLK 3G75", key="MMCXS")  # SMT MMCX: no room for a through-hole one
    mmcx(x, yj + 40.64, "J202", "BANK_A_IN", "FF A")
    mmcx(x, yj + 60.96, "J302", "BANK_B_IN", "FF B")
    mmcx(x, yj + 81.28, "J203", "ATTIN_A", "POST A")
    mmcx(x, yj + 101.6, "J303", "ATTIN_B", "POST B")
    # the LMK1D1204's spare OUT2 (round seven: its 100 ohm across went): + to the jack, - into 49.9 ohm, AC-coupled
    yr = yj + 127.0
    series_net("C 100nF", U.nref("C"), x, yr, "REFCLK2_P", "TP_REFCLK")
    series_net("C 100nF", U.nref("C"), x, yr + 10.16, "REFCLK2_N", "REFCLK2_NT")
    series_net("R 49.9", U.nref("R"), x + 30.48, yr + 20.32, "REFCLK2_NT", "GND")
    j = part("MMCXS", "J104", x + 55.88, yr, value="REFCLK")    # SMT MMCX: no room for a through-hole one
    pin_to(j, "1", "TP_REFCLK")
    pin_to(j, "2", "GND")
    note(x, yr + 30, "Test points (item 9): MMCX jacks, each behind 1 k (into a 50 ohm probe: -26.4 dB; 0.21 dB on "
         "the line it watches); Samtec's SMT MMCX in the clock section, where a through-hole one has no room.  REFCLK: the "
         "LMK1D1204's OUT2 (the GTP reference's twin), AC-coupled.", cols=60)


def control(S):
    telem_port(S)
    x = X_CTL
    title(x, 30, "Telemetry and test access (round seven, docs/TELEMETRY.md)", size=2.0)
    # 3. the slow ADC
    adc = part("ADS7128", "U412", x + 40.64, 76.2)
    for pin, net in (("15", "VTUNE_MON"), ("16", "DET_REF"), ("1", "DET_CLK"), ("2", "ADC_AIN3"), ("3", "ADC_AIN4"),
                     ("4", "NC"), ("5", "NC"), ("6", "NC"), ("13", "SNS_SCL"), ("14", "SNS_SDA"), ("11", "NC"),
                     ("12", "NC"), ("7", "+3V3"), ("10", "+3V3"), ("8", "ADC_DECAP"), ("9", "GND"), ("17", "GND")):
        shape = "input" if net in ("VTUNE_MON", "DET_REF", "DET_CLK") else None
        pin_to(adc, pin, net, length=7.62, shape=shape)
    series_net("C 1uF", U.nref("C"), x + 76.2, 60.96, "+3V3", "GND")
    series_net("C 1uF", U.nref("C"), x + 86.36, 60.96, "+3V3", "GND")
    series_net("C 1uF", U.nref("C"), x + 96.52, 60.96, "ADC_DECAP", "GND")
    note(x, 105, "Slow ADC (item 3): ADS7128 at 0x10 (ADDR open, Table 2), AVDD = DVDD = +3V3 (the reference: 0.81 mV a "
         "code).  AIN0 VTUNE_MON, AIN1 DET_REF, AIN2 DET_CLK, AIN3 and AIN4 spares on test pads, AIN5-AIN7 open.  ALERT "
         "(pin 12, the TLA2528's NC) open: the comparator is not used.", cols=60)
    # 6. environment: BME688 (the BME680's pins) at 0x76
    be = part("BME688", "U413", x + 40.64, 152.4)
    for pin, net, ln in (("1", "GND", 7.62), ("7", "GND", 7.62), ("8", "+3V3", 7.62), ("6", "+3V3", 15.24),
                         ("2", "+3V3", 22.86), ("3", "SNS_SDA", 7.62), ("4", "SNS_SCL", 15.24), ("5", "BME_SDO", 22.86)):
        pin_to(be, pin, net, length=ln)
    series_net("R 10k", U.nref("R"), x + 91.44, 162.56, "BME_SDO", "GND")          # SDO low through 10 k: 0x76
    series_net("C 100nF", U.nref("C"), x + 106.68, 142.24, "+3V3", "GND")
    # 7. motion: LSM6DSO (the LSM6DS3's pins) at 0x6A, I2C (CS high); its sensor-hub pins SDx / SCx to ground, the
    # auxiliary SPI's OCS_Aux and SDO_Aux and both interrupts open
    im = part("LSM6DSO", "U414", x + 40.64, 210.82)
    for k, (pin, net) in enumerate((("8", "+3V3"), ("5", "+3V3"), ("6", "GND"), ("13", "SNS_SCL"), ("14", "SNS_SDA"),
                                    ("12", "+3V3"), ("1", "IMU_SA0"), ("2", "IMU_SDX"), ("3", "GND"), ("4", "NC"), ("9", "NC"),
                                    ("10", "NC"), ("11", "NC"))):
        pin_to(im, pin, net, length=7.62 + 7.62 * (k % 3))   # pin 7 is pin 6's twin (stacked in the symbol)
    series_net("C 100nF", U.nref("C"), x + 76.2, 200.66, "+3V3", "GND")
    series_net("C 100nF", U.nref("C"), x + 86.36, 200.66, "+3V3", "GND")
    series_net("R 10k", U.nref("R"), x + 101.6, 220.98, "IMU_SA0", "GND")           # SA0 low through 10 k: 0x6A
    series_net("R 10k", U.nref("R"), x + 116.84, 220.98, "IMU_SDX", "GND")          # the hub's SDx, held low
    note(x, 240, "Environment (item 6): BME688 at 0x76 (SDO low, CSB high: I2C).  Motion (item 7): LSM6DSO at 0x6A (SA0 "
         "low, CS high), its sensor-hub pins grounded.  Both on the sensors' bus.", cols=60)
    # 5. two more TMP1075s: 0x50 (A0 to SDA) and 0x51 (A0 to SCL); A1 to SDA, A2 low
    for k, (ref, a0, where) in enumerate((("U514", "SNS_SDA", "the clock section"), ("U515", "SNS_SCL", "the 5 V entry"))):
        t = part("TMP1075", ref, x + 40.64 + 76.2 * k, 279.4)
        for pin, net, ln in (("1", "SNS_SDA", 7.62), ("2", "SNS_SCL", 15.24), ("3", "NC", 7.62), ("4", "GND", 7.62),
                             ("5", "GND", 22.86), ("6", "SNS_SDA", 7.62), ("7", a0, 15.24), ("8", "+3V3", 7.62)):
            pin_to(t, pin, net, length=ln)
        series_net("C 100nF", U.nref("C"), x + 15.24 + 76.2 * k, 254.0, "+3V3", "GND")
    note(x, 300, "Temperatures (item 5): TMP1075 U514 at 0x50 (the clock section) and U515 at 0x51 (the 5 V entry): A2 "
         "low, A1 to SDA, A0 to SDA / SCL (tmp1075.txt Table 7-2).", cols=60)
    # 8. TRIG OUT: S5, 10 k down, a 74LVC1G17 on +3V3, 68 ohm (2026-11-26: 33 ohm drew 53-73 mA into a short, past
    # the gate's 50 mA; 68 ohm still gives about 1.4 V into 50 ohm), an MMCX
    yt = 340.36
    series_net("R 10k", U.nref("R"), x, yt + 7.62, "S_TRIG", "GND")
    b = part("LVC1G17", "U415", x + 30.48, yt)
    pin_to(b, "2", "S_TRIG")
    pin_to(b, "1", "NC")
    pin_to(b, "3", "GND", length=12.7)
    pin_to(b, "5", "+3V3")
    pin_to(b, "4", "TRIG_BUF")
    series_net("C 100nF", U.nref("C"), x + 50.8, yt - 22.86, "+3V3", "GND")
    series_net("R 68", U.nref("R"), x + 76.2, yt, "TRIG_BUF", "TRIG_OUT")
    j = part("MMCX", "J404", x + 111.76, yt, value="TRIG OUT")
    pin_to(j, "1", "TRIG_OUT")
    pin_to(j, "2", "GND")
    note(x, yt + 20, "TRIG OUT (item 8): SYZYGY S5 (the Brain-1's gateware: pattern start, a PPS marker or a register's "
         "choice), 10 k down so an undriven line is low, a 74LVC1G17 on +3V3 and 33 ohm (into 50 ohm) to an MMCX.", cols=60)
    # test pads: the slow ADC's spares, the sensors' I2C, SPI, PPS, every rail, and ground
    yp = 375.92
    pads = [("ADC_AIN3", "AIN3"), ("ADC_AIN4", "AIN4"), ("SNS_SCL", "SCL"), ("SNS_SDA", "SDA"), ("SPI_SCK", "SCK"),
            ("SPI_MOSI", "MOSI"), ("PPS_3V3", "PPS"), ("+5V", "5V"), ("+3V3", "3V3"), ("+3V3_PLL", "3V3 PLL"),
            ("+3V3_RF", "3V3 RF"), ("+2V5_CML", "2V5 CML"), ("+2V8_GNSS", "2V8 GNSS"), ("VIO", "VIO"), ("GND", "GND"),
            ("GND", "GND")]
    for k, (net, val) in enumerate(pads):
        px, py = x + 12.7 * (k % 8), yp + 20.32 * (k // 8)
        tpp = part("TP1", U.nref("TP"), px, py, value=val)
        pin_to(tpp, "1", net, length=5.08)
    note(x, yp + 45, "Test pads: the slow ADC's spare inputs, the sensors' I2C, the SPI, the PPS, every rail and ground "
         "(1 mm pads).", cols=60)


def gnss(S):
    f9p_link(S)
    x = X_GN
    title(x, 30, "Test access (round seven, docs/TELEMETRY.md item 9)", size=2.0)
    for k, lane in enumerate((0, 1)):
        y = 60.96 + 30.48 * k
        series_net("R 1k", U.nref("R"), x, y, "G%d_D" % lane, "TP_G%d_D" % lane)     # 1 k: 0.2 dB on the line (2026-11-25)
        j = part("MMCXS", "J%d02" % (7 + lane), x + 38.1, y, value="SAMP %d" % lane)   # SMT: beside its tap, below
        pin_to(j, "1", "TP_G%d_D" % lane)
        pin_to(j, "2", "GND")
    note(x, 130, "Each GNSS sampler's D input, behind 1 k, to an MMCX (bench test points; Prompt 45: no U.FL).", cols=60)


def uart_in(x, y, conn, buf_in, out_rc, s_line, r_series="R 100"):
    """A UART line from a connector into the pod: ESD at the pin, series resistance, 10 k up to +3V3 at the buffer's
    input (idle high when nothing is plugged in); the buffer's output through 33 ohm to the S line.  The pull-up is on
    +3V3, not VIO: a live autopilot's or F9P's TX on a pull-up to VIO would lift VIO before the carrier's SmartVIO
    turns it on (about 0.3 mA a line), and the pMCU's VIO-good test would see it."""
    series_net("ESD", U.nref("D"), x, y + 10.16, conn, "GND")
    series_net(r_series, U.nref("R"), x + 12.7, y, conn, buf_in)
    series_net("R 10k", U.nref("R"), x + 30.48, y - 12.7, "+3V3", buf_in)
    series_net("R 33", U.nref("R"), x + 60.96, y, out_rc, s_line)


def uart_out(x, y, conn, s_line, out_rc):
    """A UART line out of the pod: the S line 10 k up to VIO (idle high when the carrier is not driving it), the
    buffer's output through 100 ohm and ESD to the connector's pin."""
    series_net("R 10k", U.nref("R"), x + 15.24, y - 10.16, "VIO", s_line)   # clear of an input block's ESD above
    series_net("R 100", U.nref("R"), x + 38.1, y, out_rc, conn)
    series_net("ESD", U.nref("D"), x + 58.42, y + 10.16, conn, "GND")


def buf2(ref, x, y, a1, y1, a2, y2):
    """A 74LVC2G17 at VIO: 1A -> 1Y, 2A -> 2Y, 100 nF."""
    b = part("LVC2G17", ref, x, y)
    pin_to(b, "1", a1)
    pin_to(b, "6", y1)
    pin_to(b, "3", a2)
    pin_to(b, "4", y2)
    pin_to(b, "5", "VIO")
    pin_to(b, "2", "GND")
    series_net("C 100nF", U.nref("C"), x + 20.32, y - 15.24, "VIO", "GND")


def f9p_i2c(x, y, tag, uref):
    """One ZED-F9P's Qwiic bus (docs/research/STORAGE_AND_F9P_LINK.md 3): ESD at the cable's pins, a TCA4307 hot-swap
    buffer at VIO (IN to the S lines, OUT to the cable: its stuck-bus recovery clocks OUT), enabled by the cable's
    3.3 V through 10 k / 100 k, so it joins the bus only while that F9P is powered; 4.7 k up to VIO on the S lines,
    4.7 k DNP on the cable side (the SparkFun board's own pull-ups and the F9P's do it)."""
    v3, sda_c, scl_c = "F9P%s_3V3" % tag, "F9P%s_SDA_C" % tag, "F9P%s_SCL_C" % tag
    en, rdy, s_sda, s_scl = "F9P%s_EN" % tag, "F9P%s_READY" % tag, "S_F9P%s_SDA" % tag, "S_F9P%s_SCL" % tag
    for k, net in enumerate((v3, sda_c, scl_c)):
        series_net("ESD", U.nref("D"), x + 22.86 * k, y + 63.5, net, "GND")
    series_net("R 10k", U.nref("R"), x, y, v3, en)
    series_net("R 100k", U.nref("R"), x + 22.86, y + 10.16, en, "GND")
    b = part("TCA4307", uref, x + 96.52, y + 20.32)
    for pn, net in (("1", en), ("2", scl_c), ("3", s_scl), ("4", "GND"), ("5", rdy), ("6", s_sda), ("7", sda_c),
                    ("8", "VIO")):
        pin_to(b, pn, net)
    series_net("C 100nF", U.nref("C"), x + 121.92, y - 7.62, "VIO", "GND")
    series_net("R 4.7k", U.nref("R"), x + 30.48, y + 35.56, "VIO", s_sda)
    series_net("R 4.7k", U.nref("R"), x + 50.8, y + 35.56, "VIO", s_scl)
    series_net("R 4.7k", U.nref("R"), x + 142.24, y + 35.56, "VIO", sda_c, dnp=True)
    series_net("R 4.7k", U.nref("R"), x + 162.56, y + 35.56, "VIO", scl_c, dnp=True)
    series_net("R 10k", U.nref("R"), x + 182.88, y + 35.56, "VIO", rdy)
    for k, net in enumerate((s_sda, s_scl)):
        yy = y + 86.36 + 7.62 * k
        W((x, yy), (x + 15.24, yy))
        label(x, yy, net)
        U.S.hlabel(x + 15.24, yy, net, shape="bidirectional", rot=0)


def f9p_link(S):
    """Round seven (Prompts 41-42, the coordinator's spec of 2026-11-25): the two ZED-F9Ps' Qwiic I2C ports, one bus and
    one GH-6 each, both at their default 0x42; J901 (F9P A, drawn with the GNSS supplies: its TIMEPULSE to U902 and
    S11 as before) and J902 (F9P B, its TIMEPULSE through the same receiver to S16).  Their UARTs belong to the
    autopilot (UART1) and the RTK yaw link (UART2)."""
    x, y = X_GN, 190.5
    title(x, y - 25, "The ZED-F9Ps' Qwiic I2C (round seven): bus A on S7 (SDA) and S14 (SCL), bus B on S6 and S15", size=1.6)
    f9p_i2c(x, y, "A", "U903")
    f9p_i2c(x, y + 116.84, "B", "U906")
    yb = y + 233.68
    j = part("GH6Q", "J902", x + 25.4, yb + 15.24, value="F9P B")
    for pn, net in (("1", "F9PB_3V3"), ("2", "F9PB_SDA_C"), ("3", "F9PB_SCL_C"), ("4", "GND"), ("5", "F9PB_PPS_IN"),
                    ("6", "GND"), ("MP", "GND")):
        pin_to(j, pn, net)
    series_net("ESD", U.nref("D"), x + 71.12, yb + 25.4, "F9PB_PPS_IN", "GND")
    series_net("R 100", U.nref("R"), x + 91.44, yb + 15.24, "F9PB_PPS_IN", "F9PB_PPS_BUF")
    series_net("R 100k", U.nref("R"), x + 127.0, yb + 25.4, "F9PB_PPS_BUF", "GND")
    buf = part("LVC1G17", "U907", x + 162.56, yb + 15.24)
    for pn, net in (("1", "NC"), ("2", "F9PB_PPS_BUF"), ("3", "GND"), ("4", "F9PB_PPS_OUT"), ("5", "VIO")):
        pin_to(buf, pn, net)
    series_net("C 100nF", U.nref("C"), x + 185.42, yb + 2.54, "VIO", "GND")
    series_net("R 22", U.nref("R"), x + 210.82, yb + 15.24, "F9PB_PPS_OUT", "S_PPS_F9PB")
    W((x, yb + 45.72), (x + 15.24, yb + 45.72))
    label(x, yb + 45.72, "S_PPS_F9PB")
    U.S.hlabel(x + 15.24, yb + 45.72, "S_PPS_F9PB", shape="output", rot=0)
    note(x, yb + 55, "J901 (F9P A) and J902 (F9P B), JST GH-6: QWIIC_3V3 1 (sense only: the buffer's enable), SDA 2, SCL 3, "
         "GND 4, TIMEPULSE 5, GND 6; a Qwiic JST-SH 4 at the F9P's end plus a wire from the SparkFun board's PPS pin, each "
         "signal twisted with a ground, 1 m at most.  Both F9Ps stay at 0x42, one bus each, 100 kHz: the Brain-1's PL I2C "
         "masters drive S6/S7/S14/S15 open drain (both directions on SDA, so no one-way buffer).  The TCA4307s' READY "
         "pins are pulled up and not taken to the carrier (S17 stays free).  F9P B's TIMEPULSE: ESD, 100 ohm, 100 k down, "
         "a 74LVC1G17 at VIO (U907), 22 ohm onto S16, as F9P A's onto S11.", cols=70)


def telem_port(S):
    """Item 13: the Cube Orange's TELEM port, the Pixhawk connector standard's 6-pin JST GH, a 1:1 cable: the pins are
    named from the autopilot's side, so its TX (2) and RTS (5) come in, its RX (3) and CTS (4) go out; VCC (1, its 5 V)
    is not connected."""
    x, y = X_CTL, 452.12
    title(x, y - 25, "The Cube Orange's TELEM port (TELEMETRY.md item 13): Pixhawk standard JST GH-6", size=1.6)
    j = part("GH6", "J406", x + 172.72, y + 30.48, value="TELEM")
    for pn, net in (("1", "NC"), ("2", "FC_TX"), ("3", "FC_RX"), ("4", "FC_CTS"), ("5", "FC_RTS"), ("6", "GND"), ("MP", "GND")):
        pin_to(j, pn, net)
    uart_in(x, y, "FC_TX", "FC_TX_B", "FC_TX_OUT", "S_FC_TX")
    uart_in(x, y + 25.4, "FC_RTS", "FC_RTS_B", "FC_RTS_OUT", "S_FC_RTS")
    buf2("U904", x + 101.6, y + 12.7, "FC_TX_B", "FC_TX_OUT", "FC_RTS_B", "FC_RTS_OUT")
    uart_out(x, y + 55.88, "FC_RX", "S_FC_RX", "FC_RX_OUT")
    uart_out(x, y + 81.28, "FC_CTS", "S_FC_CTS", "FC_CTS_OUT")
    buf2("U905", x + 101.6, y + 68.58, "S_FC_RX", "FC_RX_OUT", "S_FC_CTS", "FC_CTS_OUT")
    note(x, y + 100, "TELEM (JST GH-6, Pixhawk connector standard, 3.3 V UART, a 1:1 cable): VCC 1 not connected (the "
         "pod takes nothing from the autopilot); its TX 2 and RTS 5 in through 100 ohm and a 74LVC2G17 at VIO, 33 ohm "
         "onto S8 and S10; S9 and S12 (the Brain-1's TX and RTS) out through the other 74LVC2G17 and 100 ohm to its RX 3 "
         "and CTS 4.  ESD at every pin; 10 k up to +3V3 at the autopilot's TX and RTS (on +3V3 so a live autopilot cannot "
         "lift VIO before SmartVIO turns it on), 10 k up to VIO on S9 and S12 (idle high, not clear to send, while the "
         "carrier does not drive them).  The Brain-1 speaks MAVLink on it.", cols=70)
