"""The pod's net check configuration (PARITY item X1: tools/net_check.py is the shared checker, this file is the pod's):
the signal paths it walks, as (ref, pin) hops (net_check.py's docstring has the hop forms), the paths that may cross a
DNP part, and the pads with no net that are deliberate.  Moved here from the pod's own net_check.py on 2026-11-25."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "gen")]

NETLIST = os.environ.get("NET_CHECK_NETLIST", os.path.join("hardware", "checks", "netlist.net"))   # RC3's sets: build/rc3/frozen_hw_rc3_N/checks/netlist.net
DNP_OK = {"RC3-2 squarer bypass +", "RC3-2 squarer bypass -"}      # (RC3: the LTC6957-1's unfitted links)
NC_PADS = {}


# ---- J1's S lines: the pin is looked up by net name in the netlist being checked.  RC3 (netlist rc3_9 on, Pod layout
# agent 16, 2026-12-08) put the S lines on other J1 pins than RC2.1 (hardware/), so a path names the S line's net and
# reaches J1 on whichever pin carries it there.  Which pin each net should be on is docs/INTERFACES.md section 1's
# table (RC3's nets, RC2.1's in its last column), and tools/doc_check_config.py checks that table against the netlist;
# these paths check the wiring from each chip to the connector.
def _j1_pins():
    from net_check import read_netlist, short
    _, _, pins = read_netlist(os.path.join(ROOT, NETLIST))
    out = {}
    for (ref, pin), (net, _f, _t) in pins.items():
        if ref == "J1":
            out.setdefault(short(net), []).append(pin)
    return out


J1_PINS = _j1_pins()


def S(net):
    """The hop at J1's pin on the S line `net` in the netlist being checked.  A net J1 does not carry on exactly one pin
    gives a pin no netlist has, so the path reports it MISSING."""
    pins = J1_PINS.get(net, [])
    return ("J1", pins[0] if len(pins) == 1 else "%s on %d pins" % (net, len(pins)))


# the paths, as (ref, pin) hops; each consecutive pair must share a net, through two-pin parts
def bank_paths():
    """Each channel's four rows, flip-flop to jack (rev B): the balun, the incoming PE42540 (U?06) from RFC (13) to the
    row's throw, the row's series parts in order (gen/levels.row_items: the LC sections' series steps, then the
    integrated parts through their in and out pins, gen/bank.INLINE_PARTS), the outgoing PE42540 (U?07) from its throw
    to RFC, the stub section's series inductors (gen/levels.stub_items), the PE43711 (U?04, RF1 5 to RF2 14), the jack.
    And the band select: V1 (29) and V2 (30) at both switches, V1 through the 74LVC2G14 (U?08) to the outgoing one."""
    sys.path.insert(0, os.path.join(ROOT, "gen"))
    import levels as LV
    import bank as SB
    out = {}
    for ch, h in (("A", 2), ("B", 3)):
        for key in SB.ORDER:
            p1, p2, _ = SB.CHANNELS[ch][key]
            seq = [("U%d01" % h, "11"), ("T%d01" % h, "3"), ("T%d01" % h, "1"), ("U%d06" % h, SB.SW_RFC), ("U%d06" % h, p1)]
            for it in LV.row_items(key, h):
                if it[0] in ("S", "T"):
                    seq += [(it[2], "1"), (it[2], "2")]
                elif it[0] in ("X", "X3"):
                    seq += [(it[2], SB.INLINE_PARTS[it[1]][0]), (it[2], SB.INLINE_PARTS[it[1]][1])]
            seq += [("U%d07" % h, p2), ("U%d07" % h, SB.SW_RFC)]
            for it in LV.stub_items(h * 100):                 # the stub section's series inductors
                if it[0] == "S":
                    seq += [(it[2], "1"), (it[2], "2")]
            seq += [("U%d04" % h, "5"), ("U%d04" % h, "14"), ("J%d01" % h, "1")]
            out["ch %s out, row %s" % (ch, key)] = seq
        v1, v2 = {"A": ("24", "3"), "B": ("22", "31")}[ch]
        out["ch %s band V1" % ch] = [("U407", v1), ("U%d06" % h, SB.SW_V1)]
        out["ch %s band V1 inverted" % ch] = [("U407", v1), ("U%d08" % h, "1"), ("U%d08" % h, "6"), ("U%d07" % h, SB.SW_V1)]
        out["ch %s band V2" % ch] = [("U407", v2), ("U%d06" % h, SB.SW_V2)]
        out["ch %s band V2, SW2" % ch] = [("U407", v2), ("U%d07" % h, SB.SW_V2)]
    return out


def gnss_paths():
    """Rev B's GNSS timing receiver (gen/sch_gnss.py), lanes 0 and 1 (references 7xx and 8xx): the front end from its
    jack through SAW, LNA, SAW, LNA, the pi-pad, SAW, LNA, SAW, LNA to the sampler's D; the sampler's clock from the
    ADCLK944's Q1 / Q3; its outputs through 100 nF to the HD3SS3212's C0 pair and on to the Brain-1's RX lane (A0);
    the channel's loopback through its 22 ohm taps to the mux's B0 pair; the injection from the transmit flip-flop
    through 330 ohm, 1 nF and 1.8 k into D and D-bar; the mux select and the LNAs' enable from the Brain-1."""
    out = {}
    for lane, (g, ff, rx, ck) in enumerate((("7", "U201", ("5", "7"), ("12", "11")), ("8", "U301", ("9", "11"), ("7", "6")))):
        U, FL = (lambda n, g=g: "U%s%02d" % (g, n)), (lambda n, g=g: "FL%s%02d" % (g, n))
        fe = [("J%s01" % g, "1")]
        for k in range(4):                                     # SAW k+1 (in 1, out 4), then LNA k+2 (in 5, out 3)
            fe += [(FL(k + 1), "1"), (FL(k + 1), "4"), (U(k + 2), "5"), (U(k + 2), "3")]
        out["GNSS %d front end" % lane] = fe + [(U(10), "2")]
        out["GNSS %d sampler clock" % lane] = [("U103", ck[0]), (U(10), "6"), (U(10), "7"), ("U103", ck[1])]
        # (2026-11-26: the mux's COM pair swapped, pin 3 to RXn_N, pin 4 to RXn_P; the GTP's RXPOLARITY inverts it back)
        out["GNSS %d sampler out" % lane] = [(U(10), "11"), (U(11), "15"), (U(11), "3"), ("J1", rx[1]), ("J1", rx[0]),
                                             (U(11), "4"), (U(11), "14"), (U(10), "10")]
        # (P28 option Y, 2026-11-26: through the tap's own switch U?12, A to B; its C to the 49.9 ohm dummies)
        #  (its p and n legs swapped: A0n/B0n/C0n carry the P leg)
        out["ch %s loopback" % "AB"[lane]] = [(ff, "11"), (U(12), "4"), (U(12), "18"), (U(11), "19"), (U(11), "3"),
                                              ("J1", rx[1]), ("J1", rx[0]), (U(11), "4"), (U(11), "18"), (U(12), "19"),
                                              (U(12), "3"), (ff, "10")]
        out["ch %s loop dummy" % "AB"[lane]] = [(ff, "11"), (U(12), "4"), (U(12), "14"), ("R%s20" % g, "1"),
                                                ("R%s20" % g, "2"), ("R%s21" % g, "2"), ("R%s21" % g, "1"), (U(12), "15"),
                                                (U(12), "3"), (ff, "10")]
        out["GNSS %d injection" % lane] = [(ff, "11"), (U(10), "2"), (U(10), "3"), (ff, "10")]
        out["GNSS %d RX select" % lane] = [S("S_RX_SEL"), (U(11), "9")]
        out["ch %s tap switch select" % "AB"[lane]] = [S("S_RX_SEL"), (U(12), "9")]
    out["GNSS LNAs' enable"] = [S("S_GNSS_EN"), ("U901", "3")]
    # round seven (docs/TELEMETRY.md items 1, 8, 12, 13): REF_MON, TRIG OUT, the F9P's UART, the autopilot's TELEM
    out["REF_MON"] = [("U101", "8"), ("U105", "3"), ("U105", "5"), S("S_REF_MON")]
    out["TRIG OUT"] = [S("S_TRIG"), ("U415", "2"), ("U415", "4"), ("J404", "1")]
    # the ZED-F9Ps' Qwiic buses (round seven, docs/research/STORAGE_AND_F9P_LINK.md 3): each TCA4307's OUT side on the
    # cable, its IN side on the S line (stuck-bus recovery clocks OUT); its EN from the cable's 3.3 V
    out["F9P A SDA"] = [("J901", "2"), ("U903", "7"), ("U903", "6"), S("S_F9PA_SDA")]
    out["F9P A SCL"] = [("J901", "3"), ("U903", "2"), ("U903", "3"), S("S_F9PA_SCL")]
    out["F9P B SDA"] = [("J902", "2"), ("U906", "7"), ("U906", "6"), S("S_F9PB_SDA")]
    out["F9P B SCL"] = [("J902", "3"), ("U906", "2"), ("U906", "3"), S("S_F9PB_SCL")]
    out["F9P A enable"] = [("J901", "1"), ("U903", "1")]
    out["F9P B enable"] = [("J902", "1"), ("U906", "1")]
    out["F9P B PPS"] = [("J902", "5"), ("U907", "2"), ("U907", "4"), S("S_PPS_F9PB")]
    out["TELEM TX in"] = [("J406", "2"), ("U904", "1"), ("U904", "6"), S("S_FC_TX")]
    out["TELEM RTS in"] = [("J406", "5"), ("U904", "3"), ("U904", "4"), S("S_FC_RTS")]
    out["TELEM RX out"] = [S("S_FC_RX"), ("U905", "1"), ("U905", "6"), ("J406", "3")]
    out["TELEM CTS out"] = [S("S_FC_CTS"), ("U905", "3"), ("U905", "4"), ("J406", "4")]
    out["Vtune buffer"] = [("U102", "35"), ("U108", "3"), ("U108", "1"), ("U412", "15")]
    out["F9P PPS"] = [("J901", "5"), ("U902", "2"), ("U902", "4"), S("S_PPS_F9P")]     # F9P A's TIMEPULSE (GH-6 pin 5)
    return out


PATHS = {
    'ch A data': [('J1', '6'), ('U201', '3'), ('U201', '2'), ('J1', '8')],     # (P to D-bar: TXPOLARITY, 2026-11-26)
    'ch A clock': [('U103', '15'), ('U201', '6'), ('U201', '7'), ('U103', '14')],
    'ch A out-bar': [('U201', '10'), ('T201', '5')],
    # rev B: the ADL5904 (RFIN 1, VRMS 10) behind the 220 ohm tap at the attenuator's RF1; the loopback is gnss_paths'
    'ch A detector': [('U204', '5'), ('U203', '1'), ('U203', '10'), ('U407', '13')],
    'ch A enable': [('U401', '4'), ('U202', '1'), ('U202', '4'), ('U201', '15')],
    'ch B data': [('J1', '10'), ('U301', '3'), ('U301', '2'), ('J1', '12')],   # (P to D-bar: TXPOLARITY, 2026-11-26)
    'ch B clock': [('U103', '10'), ('U301', '6'), ('U301', '7'), ('U103', '9')],
    'ch B out-bar': [('U301', '10'), ('T301', '5')],
    'ch B detector': [('U304', '5'), ('U303', '1'), ('U303', '10'), ('U407', '14')],
    'ch B enable': [('U401', '4'), ('U302', '1'), ('U302', '4'), ('U301', '15')],
    "reference": [("J101", "1"), ("U101", "3"), ("U101", "11"), ("U102", "8"), ("U102", "9"), ("U101", "10")],
    "bit clock": [("U102", "23"), ("U103", "1"), ("U103", "4"), ("U102", "22")],
    "REFCLK": [("U102", "19"), ("U104", "6"), ("U104", "9"), ("J1", "13"), ("J1", "15"), ("U104", "10")],
    "P2C_CLK": [("U104", "11"), ("J1", "33"), ("J1", "35"), ("U104", "12")],
    "PPS": [("J402", "1"), ("U402", "2"), ("U402", "4"), ("U403", "4"), ("U403", "3"), S("S_PPS")],
    "PPS to pMCU": [("U402", "4"), ("U407", "37")],
    "TX_EN": [S("S_TX_EN"), ("U401", "3"), ("U401", "4"), ("U407", "34")],
    "SYZYGY I2C": [("J1", "1"), ("U407", "45"), ("U407", "46"), ("J1", "3")],
    "5 V": [("J1", "2"), ("F401", "1"), ("F401", "2"), ("U404", "1")],
    # loop 1 on the TLV9064's section C since 2026-11-25 (gen/sch_heat.UNIT): + pin 10, out pin 8
    "heater 1": [("U407", "28"), ("U502", "1"), ("U502", "4"), ("U501", "10"), ("U501", "8"), ("Q501", "1"), ("Q501", "3"), ("U407", "19")],
    "heater 4": [("U407", "33"), ("U509", "1"), ("U509", "4"), ("U501", "12"), ("U501", "14"), ("Q504", "1"), ("Q504", "3"), ("U407", "16")],
}
PATHS.update(bank_paths())
PATHS.update(gnss_paths())


def rc3_paths():
    """RC3's netlist items (docs/review/DECISIONS.md, "The pod's RC3"), a path each.  Each applies once the netlist it is
    run on holds the item's part, so RC2.1's netlist keeps its 69 paths and an RC3 revision gains its own."""
    text = open(os.path.join(ROOT, NETLIST), encoding="utf-8").read()
    has = lambda ref: '(ref "%s")' % ref in text
    out = {}
    if has("R552"):                      # item 1: the heater arm line, the set lines' pull-downs, NRST's capacitor
        out["RC3-1 arm line to the gates"] = [("U407", "48"), ("U502", "2", r"^R536 2\.2k$")]
        out["RC3-1 arm line to the sensors"] = [("U407", "48"), ("U505", "3", r"^R536 2\.2k$")]
        out["RC3-1 arm pull-down"] = [("U407", "48"), ("=NET", "GND", r"^R552 1k$")]
        for k, (gate, r) in enumerate((("U502", "R548"), ("U503", "R549"), ("U504", "R550"), ("U509", "R551")), 1):
            out["RC3-1 set line %d pull-down" % k] = [(gate, "1"), ("=NET", "GND", r"^%s 100k$" % r)]
        out["RC3-1 NRST capacitor"] = [("U407", "10"), ("=NET", "GND", r"^C435 100nF$")]
        out["RC3-1 REFBUF_SEL on PC14"] = [("U407", "2"), ("U104", "2")]
        out["RC3-1 LOCK LED sinks"] = [("U407", "1"), ("=NET", "+3V3", r"^D402 ")]
    if has("C480"):                      # revision 2 (Schematic agent 3): list N rows 2, 3, 6-13 and the audit's pulls
        # N2: +2V5_CML's remote sense, its set point, the second output capacitor
        out["RC3-2 sense line to the sense point"] = [("U406", "8"), ("=NET", "+2V5_CML", r"^R481 100$")]
        out["RC3-2 sense line's capacitor to OUT"] = [("U406", "8"), ("C480", "2"), ("C480", "1"), ("U406", "9")]
        out["RC3-2 second output capacitor"] = [("U406", "9"), ("C482", "1"), ("C482", "2"), ("=NET", "GND")]
        out["RC3-2 set point 16.7 k"] = [("U406", "7"), ("R418", "1"), ("R418", "2"), ("=NET", "GND")]
        # N8: U404 and U405 ahead of F401; the fuse then feeds the heaters' rail through its shunt
        out["5 V"] = [("J1", "2"), ("F401", "1"), ("F401", "2"), ("R497", "1")]
        out["RC3-2 U404 ahead of F401"] = [("J1", "2"), ("U404", "1")]
        out["RC3-2 U405 ahead of F401"] = [("J1", "2"), ("U405", "1")]
        # N6: the P28 tap switches on +3V3_RF
        out["RC3-2 tap switch 0 on +3V3_RF"] = [("U712", "6"), ("=NET", "+3V3_RF")]
        out["RC3-2 tap switch 1 on +3V3_RF"] = [("U812", "6"), ("=NET", "+3V3_RF")]
        # N7: the LTC6957-1's two unfitted links
        out["RC3-2 squarer bypass +"] = [("U101", "3"), ("R143", "1"), ("R143", "2"), ("U101", "11")]
        out["RC3-2 squarer bypass -"] = [("U101", "4"), ("R144", "2"), ("R144", "1"), ("U101", "10")]
        # N10: the sampler taps' series capacitors
        out["RC3-2 sampler tap 0 DC block"] = [("U710", "2"), ("J702", "1", r"^C740 100pF$")]
        out["RC3-2 sampler tap 1 DC block"] = [("U810", "2"), ("J802", "1", r"^C840 100pF$")]
        # the audit's pulls (item 1, adopted): lines from the pMCU held low at the PLL
        for net_pin, r in ((("U102", "16"), "R145"), (("U102", "17"), "R146"), (("U102", "5"), "R147"),
                           (("U102", "28"), "R148")):
            out["RC3-2 %s pull-down" % r] = [net_pin, ("=NET", "GND", r"^%s 100k$" % r)]
    if has("U416"):                      # revision 3: the level converters, the flip-flops' NTCs, the Kelvin taps (N4, N5)
        for ln, u, ff, th, rk, rref, rtop, rdet, det, addr in (
                ("A", "U416", "U201", "TH201", "R295", "R460", "R459", "R457", "U203", "SNS_SCL"),
                ("B", "U417", "U301", "TH301", "R395", "R464", "R463", "R461", "U303", "SNS_SDA")):
            out["RC3-3 lane %s NTC across AIN0-AIN1" % ln] = [(u, "9"), (th, "1"), (th, "2"), (u, "8")]
            out["RC3-3 lane %s NTC's feed from +3V3_RF" % ln] = [(u, "9"), (rtop, "1"), (rtop, "2"), ("=NET", "+3V3_RF")]
            out["RC3-3 lane %s REFP over the 200 k" % ln] = [(u, "7"), (rref, "1"), (rref, "2"), ("=NET", "GND")]
            out["RC3-3 lane %s REFN on ground" % ln] = [(u, "6"), ("=NET", "GND")]
            out["RC3-3 lane %s Kelvin tap at the flip-flop" % ln] = [(ff, "12"), (rk, "1"), (rk, "2"), (u, "5")]
            out["RC3-3 lane %s detector" % ln] = [(det, "10"), (u, "4", r"^%s 1k$" % rdet)]
            out["RC3-3 lane %s address strap A0" % ln] = [(u, "15"), ("=NET", addr)]
            out["RC3-3 lane %s address strap A1 on DVDD" % ln] = [(u, "16"), ("=NET", "+3V3_RF")]
            out["RC3-3 lane %s on the sensors' bus" % ln] = [(u, "14"), ("=NET", "SNS_SCL")]
    if has("U516"):                      # revision 4: the heaters (N15, S6's set) and their feeds' high-side switches
        for g, q, rs_, top, rail in (("1", "Q501", "R505", "R511", "+3V3_HTR"), ("2", "Q502", "R516", "R522", "+5V_HEAT"),
                                     ("3", "Q503", "R527", "R533", "+5V_HEAT"), ("4", "Q504", "R541", "R547", "+5V_HEAT")):
            out["RC3-4 group %s sense 0.5 ohm" % g] = [(q, "3"), ("=NET", "GND", r"^%s 0\.5$" % rs_)]
            out["RC3-4 group %s string to its feed" % g] = [(top, "2"), ("=NET", rail)]
        out["RC3-4 5 V heater bus switch"] = [("R497", "2"), ("U516", "1"), ("U516", "8"), ("R522", "2")]
        out["RC3-4 group 1 feed from J1 pin 40"] = [("J1", "40"), ("NT401", "1"), ("NT401", "2"), ("U517", "1"),
                                                     ("U517", "8"), ("R511", "2")]
        out["RC3-4 switches enabled by THERM_N"] = [("U505", "3"), ("U516", "3", r"^R553 100k$")]
        out["RC3-4 U517 on HEAT_EN"] = [("U516", "3"), ("U517", "3")]
        out["RC3-4 HEAT_EN pull-down"] = [("U516", "3"), ("=NET", "GND", r"^R554 100k$")]
        out["RC3-4 U501 on +5V"] = [("U501", "4"), ("=NET", "+5V")]
    if has("C155"):                      # revision 8: REF_MON's speed-up across R149
        out["RC3-8 REF_MON speed-up"] = [("C153", "2"), ("C155", "1"), ("C155", "2"), ("U105", "3")]
    if has("C448"):                      # revision 7: Pod layout agent 11's PDN misses on r5
        out["RC3-7 pMCU VDD 10 uF"] = [("U407", "6"), ("C448", "1"), ("C448", "2"), ("=NET", "GND")]
        out["RC3-7 U501 V+ 1 uF"] = [("U501", "4"), ("C542", "1"), ("C542", "2"), ("=NET", "GND")]
    if has("C153"):                      # revision 6: no squarer (U101 DNP, R143/R144 fitted); REF_MON fed from the bypass
        out["reference"] = [("J101", "1"), ("U101", "3"), ("R143", "1"), ("R143", "2"), ("U102", "8")]
        out["RC3-6 reference's N side"] = [("U102", "9", r"^C106 "), ("U101", "10"), ("R144", "1"), ("R144", "2"),
                                           ("C102", "1")]
        out["RC3-6 REF_MON from the bypass"] = [("U102", "8", r"^C105 "), ("U101", "11"), ("C153", "1"), ("C153", "2"),
                                                ("R149", "1"), ("R149", "2"), ("U105", "3")]
        out["RC3-6 REF_MON's P bias"] = [("U105", "3"), ("R150", "1"), ("R150", "2"), ("R151", "2"), ("R151", "1"),
                                         ("=NET", "VIO")]
        out["RC3-6 REF_MON's N bias"] = [("U105", "4"), ("R153", "1"), ("R153", "2"), ("R152", "1"), ("R152", "2"),
                                         ("=NET", "GND")]
    if has("U750"):                      # item 10 (pod agent 24, 2026-12-11): the GNSS splitter and the antenna bias
        for lane, g in enumerate("78"):
            out["RC3-10 GNSS %d UBLOX branch" % lane] = [("J%s01" % g, "1", r"^L%s5[02] " % g),
                                                         ("J%s03" % g, "1", r"^C%s55 33pF$" % g)]
            out["RC3-10 GNSS %d isolation resistors" % lane] = [("L%s50" % g, "2"), ("R%s50" % g, "1"), ("R%s50" % g, "2"),
                                                               ("L%s52" % g, "2")]
            out["RC3-10 GNSS %d pod bias" % lane] = [("=NET", "+3V3"), ("U%s50" % g, "1"), ("U%s50" % g, "6"),
                                                     ("U%s52" % g, "1", r"^FB%s50 " % g), ("U%s52" % g, "6"),
                                                     ("U%s51" % g, "6", r"^R%s56 1\.5$" % g),
                                                     ("J%s01" % g, "1", r"^L%s54 39nH$" % g)]
            out["RC3-10 GNSS %d receiver bias" % lane] = [("J%s03" % g, "1"), ("U%s51" % g, "1", r"^L%s55 39nH$" % g),
                                                          ("U%s51" % g, "6"), ("J%s01" % g, "1", r"^L%s54 39nH$" % g)]
            # the pod's ideal diode: CE on the node's side of R?56 (reverse blocking with a 1.6 ohm sense)
            out["RC3-10 GNSS %d U%s52 CE on the node" % (lane, g)] = [("U%s52" % g, "3"), ("U%s51" % g, "6")]
            # the priority gate: BP -> Q a's gate; Q a's drain -> Q b's gate (10 k up to +5V); Q b's drain -> U?51 CE
            # (10 k up to +5V); both sources to ground; BP's bleed
            out["RC3-10 GNSS %d gate input" % lane] = [("U%s52" % g, "1"), ("Q%s50" % g, "2")]
            out["RC3-10 GNSS %d gate inverter" % lane] = [("Q%s50" % g, "6"), ("Q%s50" % g, "5")]
            out["RC3-10 GNSS %d gate pull-up a" % lane] = [("Q%s50" % g, "6"), ("=NET", "+5V", r"^R%s57 10k$" % g)]
            out["RC3-10 GNSS %d gate to CE" % lane] = [("Q%s50" % g, "3"), ("U%s51" % g, "3")]
            out["RC3-10 GNSS %d gate pull-up b" % lane] = [("U%s51" % g, "3"), ("=NET", "+5V", r"^R%s58 10k$" % g)]
            out["RC3-10 GNSS %d gate sources" % lane] = [("Q%s50" % g, "1"), ("=NET", "GND")]
            out["RC3-10 GNSS %d gate source b" % lane] = [("Q%s50" % g, "4"), ("=NET", "GND")]
            out["RC3-10 GNSS %d BP bleed" % lane] = [("U%s52" % g, "1"), ("R%s59" % g, "1"), ("R%s59" % g, "2"),
                                                     ("=NET", "GND")]
            out["RC3-10 GNSS %d bleed" % lane] = [("U%s51" % g, "1"), ("R%s52" % g, "1"), ("R%s52" % g, "2"),
                                                  ("=NET", "GND")]
            out["RC3-10 GNSS %d limit" % lane] = [("U%s50" % g, "5"), ("=NET", "GND", r"^R%s53 210k$" % g)]
            out["RC3-10 GNSS %d enable" % lane] = [("U%s50" % g, "3"), ("=NET", "+3V3")]
            out["RC3-10 GNSS %d fault" % lane] = [("U%s50" % g, "4"), ("TP%s50" % g, "1")]
            out["RC3-10 GNSS %d fault pull-up" % lane] = [("U%s50" % g, "4"), ("=NET", "+3V3", r"^R%s54 100k$" % g)]
    return out


PATHS.update(rc3_paths())


# ---- every pin of the chips that neither PATHS nor pin_audit holds (2026-12-24) --------------------------------------
# Of 1654 planted wiring faults (every exchange of two neighbouring pins, every part removed) 204 passed both checks:
# exchanged SDA and SCL, shunt taps, thermistor taps, unused pins, LEDs, connectors.  Here each such pin is written
# from the maker's pin table (the file and table named) with the net the design wants on it; None = left open.  Strict:
# the pin itself is on the net, no part in between.  J1's S lines are doc_check's (INTERFACES against the netlist),
# U407's pins firmware/test/test_netlist.py's.
def _tmp1075(a2, a1, a0):               # tmp1075.txt table 5-1, VSSOP
    return {1: "SNS_SDA", 2: "SNS_SCL", 3: None, 4: "GND", 5: a2, 6: a1, 7: a0, 8: "+3V3"}


def _ina3221(a0, load1, sup1, load2, sup2, load3, sup3):    # ina3221.txt table 5-1: IN- at the load side, IN+ at the supply's
    return {1: load3, 2: sup3, 3: "GND", 4: "+3V3", 5: a0, 6: "SNS_SCL", 7: "SNS_SDA", 8: None, 9: None, 10: None, 11: load1,
            12: sup1, 13: None, 14: load2, 15: sup2, 16: "+3V3"}


def _adl5904(rf, stem, out):            # adl5904.txt table 4: VCAL and both Q open, RST and VIN- as the monitor use wants
    return {1: rf, 2: None, 3: None, 4: "DET_DECL_" + stem if len(stem) == 1 else "DET_%s_DECL" % stem, 5: "+3V3_RF", 6: None,
            7: "+3V3_RF", 8: None, 9: "DET_CRMS_" + stem if len(stem) == 1 else "DET_%s_CRMS" % stem, 10: out, 11: "GND",
            12: None, 13: None, 14: "+3V3_RF", 15: "GND",
            16: "DET_VINM_" + stem if len(stem) == 1 else "DET_%s_VINM" % stem}


def _ads112(lane, a0):                  # ads112c04.txt, RTE column: the thermistor AIN0-AIN1, the reference REFP-REFN
    n = "FF_NTC_%s_" % lane
    return {1: "+3V3_RF", 2: "GND", 3: "GND", 5: "CML_SNS_" + lane, 6: "GND", 7: n + "N", 8: n + "N", 9: n + "P", 10: "+3V3_RF",
            11: "+3V3_RF", 12: None, 13: "SNS_SDA", 14: "SNS_SCL", 15: a0, 16: "+3V3_RF"}


def _mux(a_p, a_n, b_p, b_n, c_p, c_n, vcc):                # hd3ss3212.txt: A0/B0/C0 used, every second port and RSVD open
    return {1: None, 2: "GND", 3: a_p, 4: a_n, 5: "GND", 6: vcc, 7: None, 8: None, 9: "S_RX_SEL", 10: None, 11: "GND", 12: None,
            13: None, 14: c_n, 15: c_p, 16: None, 17: None, 18: b_n, 19: b_p, 20: "GND"}


_LDO = lambda u, vin, out: {1: vin, 2: vin, 3: vin, 4: None, 5: "Net-(%s-FB_PG)" % u, 6: "GND", 7: "Net-(%s-NR{slash}SS)" % u,
                            8: out, 9: out, 10: out}        # tps7a94.txt: SNS at the output, PG open
_SW = lambda vin, out: {1: vin, 2: vin, 3: "HEAT_EN", 4: "+5V", 5: "GND", 6: None, 7: out, 8: out}      # tps22975.txt: CT open
_ATT = lambda rf1, le: dict({p: "GND" for p in (1, 4, 6, 7, 8, 9, 10, 11, 12, 13, 15, 19, 20, 21, 22, 23, 24)} |
                            {2: "+3V3_RF", 3: "+3V3_RF", 5: rf1, 16: le, 17: "SPI_SCK", 18: "SPI_MOSI"})     # pe43711.txt table 9
_F9P = lambda c, pps: {1: "F9P%s_3V3" % c, 2: "F9P%s_SDA_C" % c, 3: "F9P%s_SCL_C" % c, 4: "GND", 5: pps, 6: "GND"}  # HARNESS
_LVC14 = lambda i, o: {1: i, 2: "GND", 3: "GND", 4: None, 5: "+3V3", 6: o}      # 74LVC2G14: 1A GND 2A 2Y VCC 1Y

PINS = {
    "U510": _tmp1075("+3V3", "GND", "GND"), "U511": _tmp1075("+3V3", "GND", "+3V3"), "U512": _tmp1075("+3V3", "+3V3", "GND"),
    "U513": _tmp1075("+3V3", "+3V3", "+3V3"), "U514": _tmp1075("GND", "SNS_SDA", "SNS_SDA"),
    "U515": _tmp1075("GND", "SNS_SDA", "SNS_SCL"),
    "U410": _ina3221("GND", "+3V3_PLL", "ISNS_PLL", "+3V3_RF", "ISNS_RF", "+2V5_CML", "ISNS_CML"),
    "U411": _ina3221("+3V3", "+5V", "ISNS_5V", "+3V3", "ISNS_3V3", "+2V8_GNSS", "ISNS_GNSS"),
    "U106": _adl5904("DET_REF_IN", "REF", "DET_REF"), "U107": _adl5904("DET_CLK_IN", "CLK", "DET_CLK"),
    "U203": _adl5904("DETIN_A", "A", "DET_A"), "U303": _adl5904("DETIN_B", "B", "DET_B"),
    "U416": _ads112("A", "SNS_SCL"), "U417": _ads112("B", "SNS_SDA"),
    # ads7128.txt: AIN2-AIN7 1-6, AVDD, DECAP, GND, DVDD, ADDR open (0x10), ALERT open, SCL, SDA, AIN0, AIN1
    "U412": {1: "DET_CLK", 2: "ADC_AIN3", 3: "ADC_AIN4", 4: None, 5: None, 6: None, 7: "+3V3", 8: "ADC_DECAP", 9: "GND",
             10: "+3V3", 11: None, 12: None, 13: "SNS_SCL", 14: "SNS_SDA", 15: "VTUNE_MON", 16: "DET_REF"},
    # bme688.txt: GND, CSB high = I2C, SDI = SDA, SCK = SCL, SDO = address, VDDIO, GND, VDD
    "U413": {1: "GND", 2: "+3V3", 3: "SNS_SDA", 4: "SNS_SCL", 5: "BME_SDO", 6: "+3V3", 7: "GND", 8: "+3V3"},
    # LSM6DSO: its sheet is not here; the pins are the path walk's reading of ST's public pin list (2026-12-24)
    "U414": {1: "IMU_SA0", 2: "IMU_SDX", 3: "GND", 4: None, 5: "+3V3", 6: "GND", 7: "GND", 8: "+3V3", 9: None, 10: None, 11: None,
             12: "+3V3", 13: "SNS_SCL", 14: "SNS_SDA"},
    "U711": _mux("RX0_N", "RX0_P", "LOOP0_P", "LOOP0_N", "G0_MQ", "G0_MQB", "+3V3"),
    "U811": _mux("RX1_N", "RX1_P", "LOOP1_P", "LOOP1_N", "G1_MQ", "G1_MQB", "+3V3"),
    "U712": _mux("LOOP0_T_N", "LOOP0_T_P", "LOOP0_N", "LOOP0_P", "G0_LDUM_N", "G0_LDUM_P", "+3V3_RF"),
    "U812": _mux("LOOP1_T_N", "LOOP1_T_P", "LOOP1_N", "LOOP1_P", "G1_LDUM_N", "G1_LDUM_P", "+3V3_RF"),
    "U404": _LDO("U404", "+5V_SZG", "ISNS_PLL"), "U405": _LDO("U405", "+5V_SZG", "ISNS_RF"),
    "U516": _SW("+5V", "+5V_HEAT"), "U517": _SW("+3V3_HEAT", "+3V3_HTR"),
    "U204": _ATT("ATTIN_A", "ATTA_LE"), "U304": _ATT("ATTIN_B", "ATTB_LE"),
    "U208": _LVC14("BAND_A_V1", "BAND_A_V1N"), "U308": _LVC14("BAND_B_V1", "BAND_B_V1N"),
    "U401": {1: "VIO", 2: "GND", 3: "S_TX_EN", 4: "TX_EN_3V3", 5: "VIO", 6: "+3V3"},      # sn74lvc1t45.txt: A to B with DIR high
    # lmk1d1204.txt table 5-1
    "U104": {1: "GND", 2: "REFBUF_SEL", 3: "Net-(U104-IN1_P)", 4: "Net-(U104-IN1_N)", 5: "+3V3_RF", 6: "Net-(U104-IN0_P)",
             7: "Net-(U104-IN0_N)", 8: "Net-(U104-VAC_REF0)", 13: "REFCLK2_P", 14: "REFCLK2_N", 15: "Net-(U104-OUT3_P)",
             16: "Net-(U104-OUT3_N)"},
    # tlv9064.txt, the 14-pin packages: OUT -IN +IN of A, V+, +IN -IN OUT of B, OUT -IN +IN of C, V-, +IN -IN OUT of D
    "U501": {2: "Net-(U501A--)", 3: "Net-(U501A-+)", 4: "+5V", 5: "Net-(U501B-+)", 6: "Net-(U501B--)", 9: "Net-(U501C--)",
             10: "Net-(U501C-+)", 11: "GND", 12: "Net-(U501D-+)", 13: "Net-(U501D--)"},
    # nb7v52m.txt: Q_N 10, Q 11, VTR 13, R 14, R_N 15, VTR_N 16
    "U710": {13: "G0_VT", 14: "G0_VT", 15: "G0_RB", 16: None}, "U810": {13: "G1_VT", 14: "G1_VT", 15: "G1_RB", 16: None},
    "Q502": {1: "Net-(Q502-G)", 2: "Net-(Q502-D)", 3: "HEAT2_I"}, "Q503": {1: "Net-(Q503-G)", 2: "Net-(Q503-D)", 3: "HEAT3_I"},
    "Q750": {1: "GND", 2: "G0_BP", 3: "G0_CE"}, "Q850": {1: "GND", 2: "G1_BP", 3: "G1_CE"},    # 2N7002DW: S1 G1 D1
    "J403": {1: "+3V3", 2: "SWDIO", 3: "NRST", 4: "SWCLK", 5: "GND"},     # Tag-Connect TC2030 for SWD
    "U407": {35: "SWDIO", 36: "SWCLK"},         # stm32g071cb.txt table 12, UFQFPN48: PA13, PA14 (the rest: test_netlist.py)
    "J901": _F9P("A", "F9P_PPS_IN"), "J902": _F9P("B", "F9PB_PPS_IN"),
    # LEDs: 1 the cathode
    "D402": {1: "Net-(D402-K)", 2: "+3V3"}, "D403": {1: "GND", 2: "Net-(D403-A)"}, "D404": {1: "GND", 2: "Net-(D404-A)"},
    # B8666: 1 antenna, 4 GNSS, 9 cellular, the rest ground; SAFFB1G56AC0F0A: 1 in, 4 out
    "FL2301": {1: "Net-(FL2301-ANT)", 2: "GND", 4: "Net-(FL2301-GNSS)", 9: "Net-(FL2301-CELL)"},
    "FL2302": {1: "Net-(FL2301-CELL)", 2: "GND", 4: "Net-(FL2302-GNSS)"}, "FL2303": {2: "GND", 4: "Net-(FL2303-GNSS)"},
    "FL3301": {1: "Net-(FL3301-ANT)", 2: "GND", 4: "Net-(FL3301-GNSS)", 9: "Net-(FL3301-CELL)"},
    "FL3302": {1: "Net-(FL3301-CELL)", 2: "GND", 4: "Net-(FL3302-GNSS)"}, "FL3303": {2: "GND", 4: "Net-(FL3303-GNSS)"},
    "FL701": {1: "G0_N1", 2: "GND", 4: "G0_S0"}, "FL703": {1: "G0_P", 2: "GND", 4: "G0_S2"},
    "FL801": {1: "G1_N1", 2: "GND", 4: "G1_S0"}, "FL803": {1: "G1_P", 2: "GND", 4: "G1_S2"},
}


def pins_check(path):
    """The faults of PINS against the netlist at `path`, as lines."""
    text = open(path, encoding="utf-8").read()
    at = {}
    for b in re.split(r"\n\t\t\(net\b", text[text.index("(nets"):])[1:]:
        n = re.search(r'\(name "([^"]*)"', b).group(1)
        nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', b)
        for r, p in nodes:
            at[(r, p)] = (n, len(nodes))
    out, held = [], 0
    for ref in sorted(PINS):
        for pin, want in sorted(PINS[ref].items()):
            net, k = at.get((ref, str(pin)), (None, 0))
            held += 1
            if net is None:
                out.append("PINS %s.%s: no such pin in the netlist" % (ref, pin))
            elif want is None and not (net.startswith("unconnected-") and k == 1):
                out.append("PINS %s.%s: should be open, is on %s" % (ref, pin, net))
            elif want is not None and net.rsplit("/", 1)[-1] != want:
                out.append("PINS %s.%s: on %s, should be on %s" % (ref, pin, net, want))
    if held < 300:
        out.append("PINS: only %d pins held (a table that holds nothing must not pass)" % held)
    return out, held


def _run():
    path = os.path.join(ROOT, NETLIST)
    if '"C480"' not in open(path, encoding="utf-8").read():
        return                                      # RC2.1 and older: other chips on other pins
    bad, held = pins_check(path)
    if bad:
        raise SystemExit("\n".join("  " + x for x in bad) + "\nnet check: %d of %d pins not on their nets (net_check_config.PINS)"
                         % (len(bad), held))
    print("  %d pins of %d slow chips, connectors and filters on their nets (net_check_config.PINS)" % (held, len(PINS)))


_run()
