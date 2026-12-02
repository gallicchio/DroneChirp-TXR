"""RC3's hand placement (Pod layout agent 9, 2026-12-01; docs/RC3_PLAN.md section 3).  Read by gen/placement.py only
when gen/rev.RC3 is set, on top of RC2.1's placement held by DRONECHIRP_PLACE_BASE (Plan.pin_base).

Three tables, each row with the plan item it serves:
  NEAR      a part placed AT a pad it serves: (ref, host, host's net, reach mm, faces, gap).  Plan.place_near puts the
            part's pad on that net as close to the host's pad on it as the courtyards allow, on the first face of
            `faces` that has a spot within `reach` ("FB": top first, "BF": bottom first).  A row whose ref or host is
            not in the netlist read is skipped, so one table serves every netlist revision rc3_N.
  anchors   a part at a position written here: ref -> at(x, y, rot, side).
  FREE      parts of RC2.1 released from the base placement for the placer to put again.
"""

NEAR = [
    # item 1, the heater arm line (netlist rc3_1): each set line's 100 k at its gate's input, HEAT_ARM's 1 k at
    # THERM_N's pull-up, NRST's 100 nF at the pMCU's pin
    ("R548", "U502", "HEAT1_SET", 2.5, "FB", 0.2),
    ("R549", "U503", "HEAT2_SET", 2.5, "FB", 0.2),
    ("R550", "U504", "HEAT3_SET", 2.5, "FB", 0.2),
    ("R551", "U509", "HEAT4_SET", 2.5, "FB", 0.2),
    ("R552", "R536", "HEAT_ARM", 2.5, "FB", 0.2),
    ("C435", "U407", "NRST", 3.0, "FB", 0.2),
    # item T (Thermal agent T2's layout A, 2026-12-01): each loop sensor's +3V3 capacitor follows its sensor
    ("C510", "U505", "+3V3", 2.5, "FB", 0.2),
    ("C511", "U506", "+3V3", 2.5, "FB", 0.2),
    ("C512", "U507", "+3V3", 2.5, "FB", 0.2),
    ("C513", "U508", "+3V3", 2.5, "FB", 0.2),
    # netlist rc3_2 (Schematic agent 3, 2026-12-01; list N rows 2, 3, 7, 9, 10, 12, 13 and the audit's pulls)
    ("C480", "U406", "SNS_CML", 2.5, "FB", 0.2),       # N2: SNS to OUT at the regulator
    ("C482", "C418", "ISNS_CML", 2.5, "FB", 0.2),      # N2: the second 10 uF beside C418
    ("R481", "U103", "+2V5_CML", 3.0, "BF", 0.2),      # N2: the sense point, at the fanout's supply pin
    ("C380", "R301", "+2V5_CML", 2.5, "FB", 0.2),      # N3
    ("C736", "R715", "+2V5_CML", 2.5, "FB", 0.2), ("C836", "R815", "+2V5_CML", 2.5, "FB", 0.2),
    ("C739", "R716", "+2V5_CML", 2.5, "FB", 0.2), ("C839", "R816", "+2V5_CML", 2.5, "FB", 0.2),
    ("C837", "R810", "+2V5_CML", 2.5, "FB", 0.2),
    ("C738", "R710", "+2V5_CML", 2.5, "FB", 0.2), ("C838", "R810", "+2V5_CML", 2.5, "FB", 0.2),
    ("C216", "U202", "+2V5_CML", 2.5, "FB", 0.2), ("C316", "U302", "+2V5_CML", 2.5, "FB", 0.2),     # N9
    ("C217", "U204", "+3V3_RF", 2.5, "FB", 0.2), ("C317", "U304", "+3V3_RF", 2.5, "FB", 0.2),
    ("C534", "U502", "+3V3", 2.5, "FB", 0.2), ("C535", "U503", "+3V3", 2.5, "FB", 0.2),
    ("C536", "U504", "+3V3", 2.5, "FB", 0.2), ("C537", "U509", "+3V3", 2.5, "FB", 0.2),
    # N10's C740 and C840 are placed in line by gen/revb_plan.taps (the tap's 1 k, then the 100 pF, end to end)
    # N12: C286 and C386 already stand 1.05 mm from the Q-BAR strings' rail ends (L291.1, L391.1); the Q strings' ends
    # (L288.1, L388.1, on B) have nothing within 6.9 mm (checks.py spare_caps), so the new pair goes there
    ("C289", "L288.1", "+2V5_CML", 2.5, "BF", 0.2), ("C389", "L388.1", "+2V5_CML", 2.5, "BF", 0.2),
    ("C218", "C286", "+2V5_CML", 2.5, "FB", 0.2), ("C219", "C289", "+2V5_CML", 2.5, "FB", 0.2),
    ("C318", "C386", "+2V5_CML", 2.5, "FB", 0.2), ("C319", "C389", "+2V5_CML", 2.5, "FB", 0.2),
    ("R143", "U101", "REF_SQIN", 2.5, "FB", 0.2), ("R144", "U101", "SQ_N", 2.5, "FB", 0.2),      # N7
    ("R145", "U102", "SPI_SCK", 2.5, "FB", 0.2), ("R146", "U102", "SPI_MOSI", 2.5, "FB", 0.2),   # the pulls
    ("R147", "U102", "PLL_SYNC", 2.5, "FB", 0.2), ("R148", "U102", "PLL_SYSREFREQ", 2.5, "FB", 0.2),
    # netlist rc3_3 (list N rows 4, 5): each lane's ADS112C04 near its transmit flip-flop, its parts at its pins, the
    # Kelvin resistor at the flip-flop's own pin-12 pad.  (The NTCs are anchored below, under the chips.)
    # (the coordinator, 20:00: the converters need not sit at the flip-flops; inside the zone, on the bottom under the
    # flip-flop row is fine, lines up to about 40 mm, run over solid ground as pairs, off heater copper and the lanes)
    ("U416", "U103", "*", 10.0, "B", 0.3), ("U417", "U104", "*", 10.0, "B", 0.3),
    ("R295", "U201.12", "+2V5_CML", 1.5, "FB", 0.2), ("R395", "U301.12", "+2V5_CML", 1.5, "FB", 0.2),
    ("R459", "U416", "FF_NTC_A_P", 2.5, "FB", 0.2), ("R463", "U417", "FF_NTC_B_P", 2.5, "FB", 0.2),
    ("C441", "U416", "FF_NTC_A_P", 2.5, "FB", 0.2), ("C447", "U417", "FF_NTC_B_P", 2.5, "FB", 0.2),
    ("R460", "U416", "FF_NTC_A_N", 2.5, "FB", 0.2), ("R464", "U417", "FF_NTC_B_N", 2.5, "FB", 0.2),
    ("C440", "U416", "FF_NTC_A_N", 6.0, "BF", 0.2), ("C446", "U417", "FF_NTC_B_N", 6.0, "BF", 0.2),
    ("R458", "U416", "CML_SNS_A", 2.5, "FB", 0.2), ("R462", "U417", "CML_SNS_B", 2.5, "FB", 0.2),
    ("C439", "U416", "CML_SNS_A", 6.0, "BF", 0.2), ("C445", "U417", "CML_SNS_B", 6.0, "BF", 0.2),
    ("R457", "U416", "Net-(U416-AIN3)", 6.0, "BF", 0.2), ("R461", "U417", "Net-(U417-AIN3)", 2.5, "FB", 0.2),
    ("C438", "U416", "Net-(U416-AIN3)", 6.0, "BF", 0.2), ("C444", "U417", "Net-(U417-AIN3)", 6.0, "BF", 0.2),
    ("C436", "U416", "+3V3_RF", 2.5, "FB", 0.2), ("C442", "U417", "+3V3_RF", 2.5, "FB", 0.2),
    ("C437", "U416", "+3V3_RF", 2.5, "FB", 0.2), ("C443", "U417", "+3V3_RF", 2.5, "FB", 0.2),
    # netlist rc3_4 (the heater feeds' high-side switches and the 3.3 V string's own path)
    ("NT401", "J1.40", "+3V3_SZG", 1.5, "BF", 0.2),
    # (the switches stand where their feeds enter the heater area, at the strings' tops in the zone's centre column:
    # +5V_HEAT's three string tops R522.2, R533.2, R547.2; +3V3_HTR's R511.2; the tongue has no room for them)
    ("U516", "R522", "+5V_HEAT", 8.0, "BF", 0.3), ("U517", "R511", "+3V3_HTR", 8.0, "BF", 0.3),
    ("C538", "U516", "+5V", 4.0, "BF", 0.2), ("C539", "U516", "+5V", 4.0, "BF", 0.2),
    ("C540", "U517", "+3V3_HEAT", 4.0, "BF", 0.2), ("C541", "U517", "+5V", 4.0, "BF", 0.2),
    ("R553", "U516", "HEAT_EN", 3.0, "FB", 0.2), ("R554", "U516", "HEAT_EN", 3.0, "FB", 0.2),
    # N11: the parts given larger packages, placed again at the pad they serve (their RC2.1 spots overlapped)
    ("R101", "D101", "Net-(D101-A1)", 3.0, "FB", 0.2),
    ("R103", "C101", "REF_PAD", 3.0, "FB", 0.2),
    ("R418", "C419", "Net-(U406-NR{slash}SS)", 3.0, "FB", 0.2),
    ("R456", "J404", "TRIG_OUT", 4.0, "FB", 0.2),
    # N13: a ground test pad within 5 mm of each pad of its cluster, on the cluster's face
    ("TP417", "TP401", "*", 4.0, "BF", 0.3), ("TP418", "TP404", "*", 4.0, "FB", 0.3),
    ("TP419", "TP406", "*", 4.0, "FB", 0.3), ("TP420", "TP408", "*", 4.0, "FB", 0.3),
    ("TP421", "TP410", "*", 4.0, "BF", 0.3), ("TP422", "TP411", "*", 4.0, "BF", 0.3),
    ("TP423", "TP412", "*", 4.0, "BF", 0.3), ("TP424", "TP413", "*", 4.0, "BF", 0.3),
]

FREE = [
    "C510", "C511", "C512", "C513",          # (placed again by NEAR, at their moved sensors)
    "R101", "R103", "R418", "R456",          # (rc3_2's larger packages, placed again by NEAR)
]

# Item T, the heaters (Thermal agent T2, 2026-12-01, "layout A": build/thermal_t2/, g_rc3.json layout 24, every element
# free; the gate sim/thermal_timing.py --level --gate with RC3's 1.5 ohm strings: P2f 4.08 ps of 4.6, Ls 0.0151 dB of
# 0.030).  Board mm, all on B but the sensors (which keep their face and turn).  A group's string resistors are
# interchangeable; each ref took the spot nearest its RC2.1 place.  T2's tolerance: string resistors, Q502, Q503 +-2 mm;
# U506, U507 +-1 mm; Q501 x 68.0-70.5, y 47.0-49.5; Q504 x 4.5-7.5, y 56.0-58.5; U505 x 75.5-79.5, y 34.0-36.5; U508
# x 2.0-6.0, y 39.0-41.5 (each tight the bad way only: four at 1 mm the bad way at once give P2f 4.79 ps).  Each pass
# device's drain pour: 120 mm2 or more, net path at most Q501 31 / Q502 37 / Q503 41 / Q504 27 K/W (T2's limits for the
# BUK98150-55A, 15 K/W junction to solder point).
HEAT = {
    "Q501": (70.0, 47.5, 0), "Q502": (29.0, 134.0, 0), "Q503": (60.5, 131.5, 90), "Q504": (5.5, 56.0, 90),
    "R507": (62.5, 48.0, 90), "R508": (67.0, 39.0, 90), "R509": (66.0, 30.0, 0), "R510": (62.5, 39.0, 90),
    "R511": (38.5, 45.0, 90),
    "R518": (17.5, 126.5, 90), "R519": (19.5, 138.0, 0), "R520": (41.5, 116.5, 90), "R521": (36.0, 109.5, 90),
    "R522": (38.5, 37.0, 90),
    "R529": (71.0, 132.0, 90), "R530": (72.0, 124.0, 90), "R531": (52.0, 114.0, 0), "R532": (45.0, 93.0, 90),
    "R533": (38.5, 88.5, 0),
    "R543": (11.0, 47.0, 0), "R544": (17.5, 49.0, 90), "R545": (15.0, 42.5, 0), "R546": (17.5, 36.0, 90),
    "R547": (13.0, 33.5, 90),
}
SENSORS = {"U505": (77.5, 36.0), "U506": (28.0, 116.0), "U507": (56.0, 118.0), "U508": (4.0, 41.0)}
# rc3_3 row 5: an NTC under each transmit flip-flop on B, 1.2 mm from the chip's centre on the east-west axis (T2: within
# 1.2 mm; U201's west, U301's east, mirror images), turned east-west, both pads clear of the exposed pad's centre via
NTC = {"TH201": ("U201", -1.2), "TH301": ("U301", 1.2)}


# (Pod layout agent 10, 2026-12-01) D7: the parts between each moved jack and its bridge go with the jack, by the jack's
# own shift (REF IN 1 mm west, PPS IN 1 mm east), from where the base placement has them; item 6: J901 1 mm north
# (its mounting tab was 0.38 mm from the cold slot)
SHIFT = {
    "J101": (-1.0, 0.0), "D101": (-1.0, 0.0), "R101": (-1.0, 0.0),
    "J402": (1.0, 0.0), "D401": (1.0, 0.0), "R407": (1.0, 0.0), "R408": (1.0, 0.0), "R409": (1.0, 0.0),
    "U402": (1.0, 0.0), "C404": (1.0, 0.0),
    # (J901's 1 mm north is withdrawn: its tabs span 10.94 mm of the 12.0 mm between the y 12 edge and the cold slot, so
    # north puts the north tab 0.32 mm past the edge (RC3 checks helper 2); it needs another site or turn: open)
    "J702": (-2.2, 0.0),                     # rc3_2 N10: the tap's series 100 pF (C740) now stands where J702's pads were
    "R102": (0.0, 0.86),                     # rc3_2: 0603 now; 0.86 mm south its courtyard clears R429's and R436's
}


def anchors(at):
    import json, os
    path = os.environ.get("DRONECHIRP_PLACE_BASE", "")
    if not path:
        return {}
    base = json.load(open(path))["place"]
    out = {}
    for ref, (dx, dy) in SHIFT.items():
        if ref in base:
            x, y, rot, side = base[ref]
            out[ref] = at(round(x + dx, 3), round(y + dy, 3), rot, side)
    for ref, (x, y, rot) in HEAT.items():
        out[ref] = at(x, y, rot, "B")
    for ref, (host, dx) in NTC.items():
        if host in base:
            out[ref] = at(round(base[host][0] + dx, 3), base[host][1], 0, "B")
    for ref, (x, y) in SENSORS.items():
        if ref in base:
            out[ref] = at(x, y, base[ref][2], base[ref][3])
    return out
