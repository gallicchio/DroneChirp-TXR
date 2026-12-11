"""The symbols drawn for DroneChirp-TXR (the rest are KiCad's, vendored by gen/library.py).

Each is drawn the way the schematic flows: signal inputs on the left, outputs on the right,
supplies on top, grounds below.  Pin numbers, names and types are not typed here: they come from
gen/pintables.py, transcribed from each data sheet's pin figure and table (docs/research/PIN_TABLES.md);
a symbol only says which side each pin sits on.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, HERE)
import kisch
from kisch import _hdr, _pin, _rect, _poly

G = 2.54
B, I, O, PI, PO, PA, NC = "bidirectional", "input", "output", "power_in", "power_out", "passive", "no_connect"


def _close(out):
    out += ['(embedded_fonts no)', ')']
    return "\n".join(out)


def box_symbol(name, ref, left, right, top, bottom, w, keywords="", value=None,
               top_pitch=G, top_x=None, extra=(), bottom_x=None, bottom_pitch=None):
    """A rectangle `w` wide.  left/right: lists of (number, name, type) or None for a gap, top to
    bottom.  top/bottom: (number, name, type) left to right, at `top_pitch` (or at explicit x
    positions `top_x` / `bottom_x`).  Pins are 5.08 long on a 2.54 grid."""
    rows = max(len(left), len(right))
    hh = rows * G / 2.0 + G / 2.0
    hw = w / 2.0
    out = _hdr(name, ref, value or name, hh + 3.81, keywords=keywords)
    out.append('(symbol "%s_0_1"' % name)
    out.append(_rect(-hw, hh, hw, -hh))
    out.extend(extra)
    out.append(')')
    out.append('(symbol "%s_1_1"' % name)
    y0 = hh - G
    for i, p in enumerate(left):
        if p:
            out.append(_pin(p[0], p[1], -hw - 5.08, y0 - i * G, 0, 5.08, p[2]))
    for i, p in enumerate(right):
        if p:
            out.append(_pin(p[0], p[1], hw + 5.08, y0 - i * G, 180, 5.08, p[2]))
    def grid(v):
        return round(round(v / 1.27) * 1.27, 2)        # KiCad connects only on the 1.27 mm grid
    xs = top_x or [grid(-(len(top) - 1) * top_pitch / 2.0 + i * top_pitch) for i in range(len(top))]
    for x, p in zip(xs, top):
        out.append(_pin(p[0], p[1], x, hh + 5.08, 270, 5.08, p[2]))
    bp = bottom_pitch or 2 * G
    bx = bottom_x or [grid(-(len(bottom) - 1) * bp / 2.0 + i * bp) for i in range(len(bottom))]
    for x, p in zip(bx, bottom):
        out.append(_pin(p[0], p[1], x, -hh - 5.08, 90, 5.08, p[2]))
    out.append(')')
    return _close(out), dict(hw=hw, hh=hh, top_x=xs)



import pintables as PT

KIND = {"power_in": PI, "power_out": PO, "ground": PI, "input": I, "output": O, "bidir": B, "passive": PA, "nc": PA, "analog": PA}


def _pins(key):
    return {p["num"]: p for p in PT.PINS[key]["pins"]}


def table_symbol(name, key, left, right, top, bottom, w, keywords, ref="U", **kw):
    """A box symbol whose pins are pin numbers of PT.PINS[key]; each pin's name and type come from the table.
    Every pin of the table must be placed exactly once (asserted).  `ref`: the reference prefix (U, or FL for a filter)."""
    tab = _pins(key)
    used = [n for side in (left, right, top, bottom) for n in side if n]
    missing = set(tab) - set(used)
    extra = [n for n in used if n not in tab]
    dup = {n for n in used if used.count(n) > 1}
    assert not missing and not extra and not dup, (name, "missing", sorted(missing), "extra", extra, "dup", dup)

    def conv(side):
        return [(n, tab[n]["name"].replace(" ", "_"), KIND[tab[n]["kind"]]) if n else None for n in side]
    return box_symbol(name, ref, conv(left), conv(right), conv(top), conv(bottom), w, keywords=keywords, **kw)


# LMX2572 (TI, VQFN-40): reference and control on the left, the two RF outputs and the loop on the right,
# supplies on top, the VCO's bias and regulator pins and the grounds below.
def lmx2572():
    left = ["8", "9", None, "1", "24", "16", "17", "20", None, "5", "28", "30", "32"]
    right = ["23", "22", None, "19", "18", None, "12", "35", None, "2", "4", "6", "13", "14", "25", "31", "34", "39", "40"]
    top = ["7", "11", "15", "21", "26", "37", "10"]
    bottom = ["3", "27", "29", "33", "36", "38", "EP"]
    # (the six supplies at 12.7 mm; VregIN, the last on the top edge, 5.08 mm in from where the pitch would put it:
    # there its name stood on RFoutAP's)
    return table_symbol("LMX2572", "LMX2572", left, right, top, bottom, 91.44,
                        "TI LMX2572 6.4 GHz PLL frequency synthesizer with VCO, JESD204B SYSREF, VQFN-40",
                        top_x=[-38.1, -25.4, -12.7, 0.0, 12.7, 25.4, 33.02], bottom_pitch=12.7)


# NB7V52M (onsemi, QFN-16): D and CLK in on the left, Q out on the right; the six internal-termination pins and the
# reset pair along the bottom, where one bias bar joins the terminations and R, and R-bar leaves alone for the enable.
def nb7v52m():
    # (an empty row above and below the side pins: the ten termination and reset names stand along the bottom edge,
    # and CLK_N's ran into VTD's)
    left = [None, "2", "3", None, "6", "7", None]
    right = [None, "11", "10"]
    bottom = ["1", "4", "5", "8", "13", "14", "16", "15", "9", "EP"]
    return table_symbol("NB7V52M", "NB7V52M", left, right, ["12"], bottom, 30.48,
                        "onsemi NB7V52M 10 GHz differential D flip-flop with reset, CML outputs, QFN-16", bottom_pitch=2.54)


# PE4259 (pSemi, SC-70-6): RFC on the left, RF1 (the high band) and RF2 (the low band) on the right, VDD on top,
# GND and CTRL below; mirrored for the switch that merges the two paths.
def pe4259():
    return table_symbol("PE4259", "PE4259", [None, "5"], ["1", None, "3"], ["6"], ["2", "4"], 15.24,
                        "pSemi PE4259 SPDT RF switch, 10 MHz-3 GHz, single-pin control, SC-70-6")


# the same part drawn with RF2 on top: the switches whose high band is on RF2 (the layout puts each switch's RF1 or
# RF2 on the line by the package's corner, gen/placement.py), so the sheet's upper row is always the high band
def pe4259_r():
    return table_symbol("PE4259_R", "PE4259", [None, "5"], ["3", None, "1"], ["6"], ["2", "4"], 15.24,
                        "pSemi PE4259 SPDT RF switch drawn with RF2 on top, SC-70-6")


# 74LVC2G14 (TI, SC-70-6) as one box: the band select's two inverters in series give BAND and BAND-bar at 2.5 V
def lvc2g14():
    return table_symbol("74LVC2G14", "74LVC2G14", ["1", None, "3"], ["6", None, "4"], ["5"], ["2"], 12.7,
                        "TI SN74LVC2G14 dual Schmitt-trigger inverter, SC-70-6")


# ADRF5040 (ADI, LFCSP-24): RFC on the left; the four throws on the right in the sheet's band order (high band, low
# band, L band, broadband): RF4, RF3, RF2, RF1 for the incoming switch; the _R drawing (RF1, RF2, RF3, RF4) for the
# outgoing one, mirrored.  Supplies on top, control and grounds below.
_ADRF_GND = ["1", "2", "4", "5", "6", "7", "9", "10", "12", "13", "18", "19", "21", "22", "24", "EP"]


def adrf5040():
    return table_symbol("ADRF5040", "ADRF5040", [None, "3"], ["8", None, "11", None, "20", None, "23"], ["17", "14"],
                        ["16", "15"] + _ADRF_GND, 48.26, "ADI ADRF5040 SP4T nonreflective switch, 9 kHz-12 GHz, LFCSP-24",
                        bottom_pitch=2.54)


def adrf5040_r():
    return table_symbol("ADRF5040_R", "ADRF5040", [None, "3"], ["23", None, "20", None, "11", None, "8"], ["17", "14"],
                        ["16", "15"] + _ADRF_GND, 48.26, "ADI ADRF5040 SP4T drawn RF1-RF4 top to bottom, LFCSP-24",
                        bottom_pitch=2.54)


def lm2776():
    return table_symbol("LM2776", "LM2776", ["3", "4", None, "5"], ["1", None, None, "6"], [], ["2"], 15.24,
                        "TI LM2776 inverting charge pump, SOT-23-6")


def ina3221():
    return table_symbol("INA3221", "INA3221", ["12", "11", None, "15", "14", None, "2", "1"], ["7", "6", "5", None, "8", "9", "10", "13"],
                        ["4", "16"], ["3", "EP"], 22.86, "TI INA3221 three-channel shunt and bus voltage monitor, I2C, VQFN-16")


def tmp1075():
    return table_symbol("TMP1075", "TMP1075", ["1", "2", None, "3"], ["7", "6", "5"], ["8"], ["4"], 15.24,
                        "TI TMP1075 digital temperature sensor, I2C, VSSOP-8")


# ADCLK944 (ADI, LFCSP-16): the clock in on the left, four LVPECL pairs out on the right.
def adclk944():
    left = ["1", "4", None, "2", "3"]
    right = ["15", "14", "12", "11", "10", "9", "7", "6"]
    # (the bottom pins at 5.08: at 7.62 the pad's name, EPAD, stood on Q3_N's)
    return table_symbol("ADCLK944", "ADCLK944", left, right, ["8", "13"], ["5", "16", "EP"], 25.4,
                        "ADI ADCLK944 7 GHz 1:4 LVPECL clock fanout buffer, LFCSP-16", top_pitch=12.7, bottom_pitch=5.08)


# LTC6957-2 (ADI, MSOP-12): the reference in on the left, two LVDS pairs out on the right.
def ltc6957_2():
    # IN+ in line with OUT1 (the signal passes straight through), IN- below it (its capacitor hangs clear);
    # the filter selects, the shutdowns and ground along the bottom
    left = ["3", None, None, "4"]
    right = ["11", "10", None, "8", "9"]
    return table_symbol("LTC6957-2", "LTC6957_2", left, right, ["2"], ["1", "6", "12", "5", "7"], 17.78,
                        "ADI LTC6957-2 low phase noise clock buffer, sine or square in, two LVDS outputs, MSOP-12", bottom_pitch=2.54)


# LMK1D1204 (TI, VQFN-16): two inputs and the select on the left, four LVDS pairs out on the right.
def lmk1d1204():
    # IN0_P, VAC_REF0 and IN0_N three rows apart, so the termination (49.9 ohm, VAC_REF0, 49.9 ohm) stands between
    # the input pair's legs and its centre runs straight into VAC_REF0
    left = ["6", None, None, None, "8", None, None, None, "7", None, "2", None, "3", "4"]
    right = ["9", "10", None, None, "11", "12", None, None, "13", "14", None, "15", "16"]
    return table_symbol("LMK1D1204", "LMK1D1204", left, right, ["5"], ["1", "EP"], 17.78,
                        "TI LMK1D1204 1:4 LVDS buffer with 2:1 input mux, VQFN-16")


# LTC5582 (ADI, DFN-10): the RF in on the left, the detector output and its trims on the right.
def ltc5582():
    # IN- at the bottom of the left side (its capacitor hangs clear), EN tied to VCC above it; FLTR at the top of
    # the right side (its capacitor goes up to VCC), OUT below it, the trims (grounded) at the bottom
    left = ["2", None, None, "9", None, "3", None, "4"]    # EN's flag rises into empty rows; DEC's 10 nF below it
    right = ["10", None, "6", None, "8", "7", None, None]
    return table_symbol("LTC5582", "LTC5582", left, right, ["1"], ["5", "EP"], 15.24,
                        "ADI LTC5582 40 MHz to 10 GHz RMS power detector, 57 dB range, DFN-10")


# PE43711 (pSemi, QFN-24): RF1 in on the left with the serial interface, RF2 out on the right; the
# parallel bits (unused: serial mode) and the many grounds below.
def pe43711():
    left = ["5", None, None, "17", "18", "16", None, "1", "24", "23", "22", "21", "20", "19"]
    right = ["14", None, None, "4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "EP"]
    return table_symbol("PE43711", "PE43711", left, right, ["2", "3"], [], 22.86,
                        "pSemi PE43711 9 kHz to 6 GHz 7-bit digital step attenuator, 0.25 dB steps, QFN-24", top_pitch=10.16)


# TPS7A94 (TI, WSON-10): IN on the left, OUT on the right, NR/SS (which sets the voltage) below.
def tps7a94():
    left = ["1", "2", None, "3"]
    right = ["9", "10", "8", None, "4", "5"]
    # (the bottom pins to the left of the right side's names: at the default pitch the pad's name, Thermal_pad, ran
    # up through SNS, PG and FB_PG)
    return table_symbol("TPS7A94", "TPS7A94", left, right, [], ["7", "6", "EP"], 17.78,
                        "TI TPS7A94 1 A ultra-low-noise LDO, Vout = 150 uA x R(NR/SS), WSON-10",
                        bottom_x=[-6.35, -2.54, 1.27])


# ETC1-1-13 (MACOM 1:1 transmission-line transformer): drawn as a balun, the balanced pair (the secondary,
# 5 dot and 3) on the left, the unbalanced primary (1 dot; 2 to ground) on the right, pin 4 (no
# connection, grounded on the board as MACOM's layout does) below.
def etc1_1_13():
    # Q drives pin 3 and Q-bar pin 5: on the board the flip-flop's Q pin faces the balun's pin 3 (a sign flip,
    # the same on both channels; the other way the pair would cross between the chips)
    # (its pin names are hidden: five long names printed over each other in a 10 mm box.  The pin numbers show, and
    # the sheets' notes say which is which)
    text, info = table_symbol("ETC1-1-13", "ETC1-1-13", ["3", "5"], ["1", "2"], [], ["4"], 10.16,
                              "MACOM ETC1-1-13 1:1 transmission-line transformer 4.5-3000 MHz, used as a balun")
    assert text.count("(pin_names (offset 0.762))") == 1
    return text.replace("(pin_names (offset 0.762))", "(pin_names (offset 0.762) (hide yes))"), info


# The SYZYGY transceiver pod connector (Samtec QTH-020-01-F-D-DP-A): the spec's TXR-2 names; the centre
# ground blade (pads "0") below.
def syzygy_txr2():
    odd = [str(n) for n in range(1, 40, 2)]
    even = [str(n) for n in range(2, 41, 2)]
    return table_symbol("SYZYGY_TXR2", "QTH-020-01-F-D-DP-A", odd, even, [], ["0"], 25.4,
                        "SYZYGY transceiver (TXR-2) pod connector, Samtec QTH-020-01-F-D-DP-A, 0.5 mm, 5 mm mated height")


# A gain block in SOT-89 (Mini-Circuits PGA-103+: 1 RF-IN, 2 GND (and the tab), 3 RF-OUT and DC-IN).
def amp_sot89():
    return box_symbol("Amp_SOT89", "U", [("1", "RFIN", I)], [("3", "RFOUT", O)], [], [("2", "GND", PI)], 12.7,
                      keywords="RF gain block in SOT-89; RFOUT carries the DC bias")


# A printed open stub: one pin, drawn as a short line ending in an open circle.
def stub_sym():
    name = "Stub"
    out = _hdr(name, "TL", "stub", 2.54, keywords="printed open-circuit transmission-line stub; copper, not a part")
    out.append('(symbol "%s_0_1"' % name)
    out.append(_poly([(0.0, 0.0), (0.0, -3.81)], width=0.5))
    out.append('(circle (center 0 -4.445) (radius 0.635) (stroke (width 0.254) (type default)) (fill (type none)))')
    out.append(')')
    out.append('(symbol "%s_1_1"' % name)
    out.append(_pin("1", "1", 0.0, 2.54, 270, 2.54, PA))
    out.append(')')
    return _close(out), dict(hw=0.6, hh=4.0)


# ----------------------------------------------------------------------------------------------------------------------
# Rev B (2026-11-23, docs/research/REVB_PARTS.md).

# PE42540 (pSemi, LGA-32): RFC on the left, the four throws on the right, VDD on top, the controls, VSS_EXT (grounded:
# the internal negative generator) and 24 grounds below.
# Two body styles of the one symbol (KiCad's alternate style; the same part, pin numbers and names):
#   style 1  the throws RF1, RF3, RF4, RF2 top to bottom, the order they go round the package (pins 18, 23, 2, 7);
#   style 2  the reverse, RF2, RF4, RF3, RF1.
# Each row of a bank meets its two switches on throws whose order is reversed (gen/bank.py: V1 inverted), so the band
# sheet draws one switch of a channel in style 1 and the other in style 2 and no row's wire crosses another's.  A
# second symbol (as PE4259_R was) would do the same but change two parts' library names in the netlist.
_PE42540_GND = [p["num"] for p in PT.PINS["PE42540"]["pins"] if p["name"] == "GND"]


def pe42540():
    def one(right):
        return table_symbol("PE42540", "PE42540", [None, None, None, "13"], right, ["27"],
                            ["29", "30", "31"] + _PE42540_GND, 71.12,
                            "pSemi PE42540 SP4T absorptive RF switch, 10 Hz-8 GHz, no negative supply, LGA-32 5x5", bottom_pitch=2.54)
    # (two empty rows under the throws: the 25 ground pins' names stand along the bottom edge, and the lowest throw's
    # name ran into the nearest one)
    t1, info = one(["18", None, "23", None, "2", None, "7", None, None])
    t2, _ = one(["7", None, "2", None, "23", None, "18", None, None])
    alt = t2[t2.index('(symbol "PE42540_0_1"'):t2.rindex('(embedded_fonts no)')]
    alt = alt.replace('"PE42540_0_1"', '"PE42540_0_2"').replace('"PE42540_1_1"', '"PE42540_1_2"')
    k = t1.rindex('(embedded_fonts no)')
    return t1[:k] + alt + t1[k:], info


# ADL5904 (ADI, LFCSP-16): RF in on the left, VRMS and the comparator's outputs on the right, VPOS on top; enable,
# reset, threshold, the averaging capacitors, the grounds and the three do-not-connect pins below.
def adl5904():
    return table_symbol("ADL5904", "ADL5904", ["1"], ["10", None, "12", "13", None, "3"], ["5", "7"],
                        ["14", "15", "16", "4", "9", "11", "EP", "2", "6", "8"], 25.4,
                        "ADI ADL5904 DC-6 GHz 45 dB TruPwr RMS detector with envelope threshold, LFCSP-16 3x3",
                        top_pitch=5.08, bottom_pitch=2.54)


# LTC6957-1 (ADI, MSOP-12): the LTC6957-2's drawing, LVPECL outputs.
def ltc6957_1():
    # (an empty row above and below the side pins: SD1, GND and SD2 along the bottom ran into OUT2-)
    left = [None, "3", None, None, "4", None]
    right = [None, "11", "10", None, "8", "9", None]
    return table_symbol("LTC6957-1", "LTC6957_1", left, right, ["2"], ["1", "6", "12", "5", "7"], 17.78,
                        "ADI LTC6957-1 low phase noise clock buffer, sine or square in, two LVPECL outputs, MSOP-12", bottom_pitch=2.54)


# One drawing for every two-port filter (the Mini-Circuits LTCC low-passes, the Knowles notches): IN 1 left, OUT 2
# right, GND 3 below.  Each footprint numbers its pads to it (gen/footprints.py), as the SMA's legs are all "2".
def filter2():
    tri = _poly([(-1.27, 0.635), (1.27, 0.635)], width=0.2)
    return box_symbol("Filter2", "FL", [("1", "IN", PA)], [("2", "OUT", PA)], [], [("3", "GND", PI)], 10.16,
                      keywords="two-port RF filter (LTCC low-pass, ceramic notch): IN 1, OUT 2, GND 3", value="Filter2",
                      extra=[tri])


# B8666 (RF360 SAW extractor): ANT and CELL on one line (the row passes through it), GNSS (terminated) below CELL.
def b8666():
    return table_symbol("B8666", "B8666", ["1"], ["9", None, "4"], [], ["2"], 12.7,
                        "RF360 B39162B8666L210 SAW extractor: ANT-CELL passes 699-960 and 1427-2690 MHz, GNSS to its own port",
                        ref="FL")


# SAFFB1G56AC0F0A (Murata 1109 GNSS SAW): IN left, OUT right, the three grounds below (three rows tall, so the
# grounds' names stand clear of IN and OUT).
def saffb():
    return table_symbol("SAFFB1G56AC0F0A", "SAFFB1G56AC0F0A", [None, "1", None], [None, "4", None], [], ["2", "3", "5"], 15.24,
                        "Murata SAFFB1G56AC0F0A GNSS L1 SAW filter 1559-1606 MHz, 1.1x0.9 mm", ref="FL", bottom_pitch=2.54)


# BGA524N6 (Infineon TSNP-6): AI left, AO right, VCC and PON on top (PON is tied to the LNA's own supply: beside VCC
# the tie is one short link; below, it wrapped round the input and crossed the RF line), the grounds below.
def bga524n6():
    return table_symbol("BGA524N6", "BGA524N6", [None, "5", None], [None, "3", None], ["2", "6"], ["1", "4"], 15.24,
                        "Infineon BGA524N6 GNSS LNA 1550-1615 MHz, 19.6 dB, 0.55 dB NF, PON enable, TSNP-6",
                        top_pitch=5.08, bottom_pitch=5.08)


# HD3SS3212 (TI, VQFN-20): ports B (SEL low) and C (SEL high) on the left, the common port A on the right (to the
# connector), VCC and the reserved pins on top, SEL, OEn and the grounds below.
def hd3ss3212():
    return table_symbol("HD3SS3212", "HD3SS3212", ["19", "18", "17", "16", None, "15", "14", "13", "12"],
                        [None, None, "3", "4", None, "7", "8"], ["6", "1", "10"], ["9", "2", "5", "11", "20", "EP"], 17.78,
                        "TI HD3SS3212 two-channel differential 2:1/1:2 mux, 8 GHz, A common, SEL L = B, H = C, VQFN-20",
                        top_pitch=2.54, bottom_pitch=2.54)


# ADS7128 (TI, WQFN-16; U412 since 2026-11-27, the TLA2528's place and pins but for 12, ALERT): the eight channels on
# the left, I2C, ADDR and ALERT on the right, the supplies on top, DECAP and the grounds below.
def ads7128():
    return table_symbol("ADS7128", "ADS7128", ["15", "16", "1", "2", "3", "4", "5", "6"], ["13", "14", None, "11", None, "12"],
                        ["7", "10"], ["8", "9", "17"], 20.32,
                        "TI ADS7128 8-channel 12-bit I2C ADC with GPIO and window comparator, WQFN-16 3x3",
                        top_pitch=5.08, bottom_pitch=2.54)


# A shield frame or can: one ground pin, every land of the footprint.
def shield_frame():
    return box_symbol("ShieldFrame", "SH", [], [], [], [("1", "GND", PA)], 7.62,
                      keywords="RF shield frame or can land: pad 1 is every land segment, to GND", value="Shield")


# A shield clip (Harwin S0911-46R): one ground pin.
def shield_clip():
    return box_symbol("ShieldClip", "SH", [], [], [], [("1", "GND", PA)], 5.08,
                      keywords="SMT shield-can clip: pad 1 to GND", value="Clip")


# A U.FL (IPEX MHF1) jack: SIG 1, GND 2 (the footprint's two ground pads).
def ufl():
    return box_symbol("UFL", "J", [], [("1", "SIG", PA)], [], [("2", "GND", PA)], 7.62,
                      keywords="U.FL / IPEX MHF1 coaxial receptacle: SIG 1, GND 2", value="U.FL")


# A 2-pin JST GH header: SIG 1, GND 2, MP the two mounting pads (tie to GND).
def gh2():
    return box_symbol("GH2", "J", [], [("1", "SIG", PA), ("2", "GND", PA)], [], [("MP", "MP", PA)], 7.62,
                      keywords="JST GH 2-pin header, 1.25 mm: SIG 1, GND 2, MP mounting pads", value="GH-2")


# 74LVC2G17 (round seven): the 74LVC2G14's drawing, non-inverting.
def lvc2g17():
    return table_symbol("74LVC2G17", "74LVC2G17", ["1", None, "3"], ["6", None, "4"], ["5"], ["2"], 12.7,
                        "TI SN74LVC2G17 dual Schmitt-trigger buffer, SC-70-6")


# A 6-pin JST GH, one a ZED-F9P (round seven, after Prompts 41-42): its Qwiic port's 3.3 V 1 (sense only), SDA 2, SCL 3,
# GND 4, its TIMEPULSE 5, GND 6 (docs/research/STORAGE_AND_F9P_LINK.md 3), MP the mounting pads.
def gh6q():
    # (20.32 wide with two empty rows under the signal pins: in a 12.7 mm box QWIIC_3V3 and TIMEPULSE ran into the
    # ground pins' names)
    return box_symbol("GH6Q", "J", [], [("1", "QWIIC_3V3", PA), ("2", "SDA", PA), ("3", "SCL", PA), ("5", "TIMEPULSE", PA),
                                         None, None],
                      [], [("4", "GND", PA), ("6", "GND", PA), ("MP", "MP", PA)], 20.32,
                      keywords="JST GH 6-pin, a ZED-F9P's Qwiic I2C and TIMEPULSE: QWIIC_3V3 1, SDA 2, SCL 3, GND 4, "
                               "TIMEPULSE 5, GND 6, MP mounting pads", value="GH-6")


# TCA4307 (TI, VSSOP-8): the backplane side (IN, the S lines) on the left, the card side (OUT, the F9P's cable) on the
# right; EN and READY below the IN pins, VCC on top, GND below.
def tca4307():
    return table_symbol("TCA4307", "TCA4307", ["6", "3", None, "1"], ["7", "2", None, "5"], ["8"], ["4"], 15.24,
                        "TI TCA4307 hot-swappable I2C buffer with stuck-bus recovery, VSSOP-8")


# A 6-pin JST GH, the Pixhawk connector standard's TELEM port (round seven), named from the autopilot's side: VCC 1
# (5 V), TX 2 (its output), RX 3 (its input), CTS 4 (its input), RTS 5 (its output), GND 6; a 1:1 cable.
def gh6():
    return box_symbol("GH6", "J", [], [("1", "VCC", PA), ("2", "TX", PA), ("3", "RX", PA), ("4", "CTS", PA), ("5", "RTS", PA),
                                       ("6", "GND", PA)], [], [("MP", "MP", PA)], 12.7,
                      keywords="JST GH 6-pin, Pixhawk TELEM: VCC 1, TX 2, RX 3, CTS 4, RTS 5, GND 6 (the autopilot's "
                               "names), MP mounting pads", value="GH-6")


CUSTOM = {"INA3221": ina3221, "TMP1075": tmp1075, "ADRF5040": adrf5040, "ADRF5040_R": adrf5040_r, "LM2776": lm2776, "74LVC2G14": lvc2g14, "PE4259": pe4259, "PE4259_R": pe4259_r, "Stub": stub_sym, "Amp_SOT89": amp_sot89, "LMX2572": lmx2572, "NB7V52M": nb7v52m, "ADCLK944": adclk944, "LTC6957-2": ltc6957_2, "LMK1D1204": lmk1d1204,
          "LTC5582": ltc5582, "PE43711": pe43711, "TPS7A94": tps7a94, "ETC1-1-13": etc1_1_13, "SYZYGY_TXR2": syzygy_txr2,
          # rev B
          "PE42540": pe42540, "ADL5904": adl5904, "LTC6957-1": ltc6957_1, "Filter2": filter2, "B8666": b8666,
          "SAFFB1G56AC0F0A": saffb, "BGA524N6": bga524n6, "HD3SS3212": hd3ss3212, "ShieldFrame": shield_frame, "ShieldClip": shield_clip,
          "UFL": ufl, "GH2": gh2,
          # round seven (docs/TELEMETRY.md)
          "ADS7128": ads7128, "GH6": gh6, "GH6Q": gh6q, "TCA4307": tca4307, "74LVC2G17": lvc2g17}

# KiCad's own symbols, by our name (gen/library.py vendors them, flattened)
STOCK = {
    "R": "Device:R", "C": "Device:C", "L": "Device:L", "LED": "Device:LED", "D_TVS": "Device:D_TVS",
    "Polyfuse": "Device:Polyfuse", "Ferrite_Bead": "Device:FerriteBead",
    "Conn_Coaxial": "Connector:Conn_Coaxial", "Conn_02x03_Odd_Even": "Connector_Generic:Conn_02x03_Odd_Even",
    "MountingHole": "Mechanical:MountingHole", "MountingHole_Pad": "Mechanical:MountingHole_Pad", "PWR_FLAG": "power:PWR_FLAG", "TestPoint": "Connector:TestPoint",
    "STM32G071CBUx": "MCU_ST_STM32G0:STM32G081CBUx",        # the same 48 pins (docs/research/PIN_TABLES.md)
    "TMP117": "Sensor_Temperature:TMP102xxDRL",             # TMP117 DRV has TMP102 DRL's pins 1-6 (checked)
    "TLV9064": "Amplifier_Operational:LM2902",              # the standard quad op-amp pinout (checked)
    "BCP56": "Transistor_BJT:Q_NPN_BCE",                            # SOT-223: 1 B, 2 C (and the tab), 3 E
    "74LVC1G08": "74xGxx:74LVC1G08", "74LVC1G17": "74xGxx:74LVC1G17",
    "74LVC1T45": "Logic_LevelTranslator:SN74LVC1T45DCK",
    "LP5907MFX-2.8": "Regulator_Linear:LP5907MFX-2.8",       # TI's SOT-23-5 pins: IN 1, GND 2, EN 3, NC 4, OUT 5 (checked)
    # round seven (docs/TELEMETRY.md)
    "SN65LVDS2DBV": "Interface:SN65LVDS2DBV",                # VCC 1, GND 2, A 3, B 4, R 5 (sn65lvds2.txt Table 5-2, checked)
    "TLV9061xDBV": "Amplifier_Operational:TLV9061xDBV",      # OUT 1, V- 2, +IN 3, -IN 4, V+ 5 (the TLV906x DBV pinout)
    "BME680": "Sensor:BME680",                               # BME688: the BME680's pins (GND 1, CSB 2, SDI 3, SCK 4, SDO 5,
                                                             # VDDIO 6, GND 7, VDD 8; bme688.txt, checked)
    "LSM6DS3": "Sensor_Motion:LSM6DS3",                      # LSM6DSO: the same pins (JLCPCB's C2655100 symbol: 10 OCS_AUX,
                                                             # 11 SDO_AUX where the LSM6DS3 has NC)
}

# every power net, and whether its flag is drawn as a ground (bar below the node)
RAILS = {"+5V_SZG": False, "+5V": False, "+3V3_SZG": False, "+3V3": False, "VIO": False,
         "+3V3_PLL": False, "+3V3_RF": False, "+2V5_CML": False, "-3V3": False, "GND": True,
         "+2V8_GNSS": False}                                   # rev B: the GNSS LNAs' LP5907-2.8


if __name__ == "__main__":
    for n, fn in CUSTOM.items():
        text, geo = fn()
        print(n, len(text.splitlines()), "lines")

# ---- RC3 (Schematic agent 3): symbols only RC3's netlist uses, added by use_rc3(n) so hardware/lib cannot change ----
def ads112c04():
    # (the ECP5's drawing) like a multiplexer, each input on its own line into its pin: the thermistor's pair on AIN0 /
    # AIN1 with REFP beside AIN1 (they share a net) and REFN, then the rail tap, then the detector.  On the right RESET
    # and A1 (the straps to DVDD), SCL with A0 under it, SDA, DRDY
    return table_symbol("ADS112C04", "ADS112C04", ["9", None, None, None, "8", "7"] + [None] * 6 + ["6", None, "5"] + [None] * 6 + ["4"],
                        ["1", "16", None, None, "14", "15", None, "13", None, None, "12"], ["10", "11"], ["3", "2", "17"], 22.86,
                        "TI ADS112C04 16-bit delta-sigma I2C ADC, 2.048 V reference, 4 inputs, WQFN-16")


def tps22975():
    # IN on the left (VIN twice, ON), OUT on the right (VOUT twice, CT), VBIAS on top, ground below
    return table_symbol("TPS22975", "TPS22975", ["1", "2", None, "3"], ["8", "7", None, "6"], ["4"], ["5", "9"], 15.24,
                        "TI TPS22975 5.7 V 6 A 16 mohm load switch, adjustable rise time, WSON-8")


def tps2553():
    # (RC3 revision 10) IN and EN on the left, OUT, FAULT and ILIM on the right, ground below
    return table_symbol("TPS2553", "TPS2553", ["1", None, "3"], ["6", None, "4", "5"], [], ["2"], 15.24,
                        "TI TPS2553 current-limited power-distribution switch, adjustable limit, SOT-23-6")


def lm66100():
    # (RC3 revision 10, the ideal-diode bias) VIN on the left; CE above VOUT on the right; N/C, ST and GND
    # below (all three to ground; N/C at the end away from CE's name)
    return table_symbol("LM66100", "LM66100", [None, "1", None], ["3", "6", None], [], ["4", "5", "2"], 17.78,
                        "TI LM66100 ideal diode, 5.5 V 1.5 A, reverse current blocking, SC-70-6")


RC3_CUSTOM = {"ADS112C04": (3, ads112c04), "TPS22975": (4, tps22975), "TPS2553": (10, tps2553),
              "LM66100": (10, lm66100)}
RC3_RAILS = {"+5V_HEAT": (4, False), "+3V3_HEAT": (4, False), "+3V3_HTR": (4, False)}
RC3_STOCK = {"Thermistor_NTC": (3, "Device:Thermistor_NTC"),
             "BUK98150": (4, "Transistor_FET:Q_NMOS_GDS"),          # SC-73 (SOT-223): 1 G, 2 D, 3 S: the BCP56's places
             "NetTie_2": (4, "Device:NetTie_2"),
             # (revision 10, the GNSS bias's priority gate) the 2N7002DW's pins: unit 1 S1 1, G1 2, D1 6; unit 2 D2 3,
             # S2 4, G2 5 (Diodes DS30120 Rev. 22, its pin diagram)
             "Q_Dual_NMOS_S1G1D2S2G2D1": (10, "Transistor_FET:Q_Dual_NMOS_S1G1D2S2G2D1"),
             }


def use_rc3(n):
    for k, (first, fn) in RC3_CUSTOM.items():
        if n >= first:
            CUSTOM[k] = fn
    for k, (first, sid) in RC3_STOCK.items():
        if n >= first:
            STOCK[k] = sid
    for k, (first, down) in RC3_RAILS.items():
        if n >= first:
            RAILS[k] = down
