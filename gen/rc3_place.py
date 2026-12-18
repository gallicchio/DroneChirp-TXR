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
    ("R481", "C298", "+2V5_CML", 3.0, "BF", 0.2),      # N2: the sense point, at the fanout's supply pin; (rc3_11 /
    # placement 10f9, the coordinator 2026-12-16) at U201's +2V5_CML cap C298 (R481 at R496/the shunt failed dc by
    # 27.9 mV; beside U201 every IC pin passes), sensing through C298's +2V5_CML via
    ("R154", "U105", "REF_MON_SRC", 2.0, "B", 0.2),    # rc3_11: S_REF_MON's series resistor at U105.5 (skipped on rc3_10)
    ("C380", "R301", "+2V5_CML", 2.5, "FB", 0.2),      # N3
    ("C736", "R715", "+2V5_CML", 2.5, "FB", 0.2), ("C836", "R815", "+2V5_CML", 2.5, "FB", 0.2),
    ("C839", "R816", "+2V5_CML", 2.5, "FB", 0.2),     # (C739: CONVERTERS below, agent 12)
    ("C837", "R810", "+2V5_CML", 2.5, "FB", 0.2),
    ("C738", "R710", "+2V5_CML", 2.5, "FB", 0.2),   # (C838: CONVERTERS below, agent 12)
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
    # the pulls (100 k to ground, for a host that is absent), never under a fine-pitch chip (Pod layout agent 12,
    # 2026-12-02: at the PLL, R147 sat on B under U102's exposed pad, R148 over U416, R145/R146 where SPI_SCK leaves
    # U102.16; campaign c1 left PLL_SYNC, PLL_SYSREFREQ and SPI_SCK in pieces in all 8 seeds, their via spots shut)
    ("R145", "TP405", "SPI_SCK", 4.0, "FB", 0.2), ("R146", "TP406", "SPI_MOSI", 4.0, "FB", 0.2),
    ("R147", "U102.5", "PLL_SYNC", 5.0, "FB", 0.2), ("R148", "U102.28", "PLL_SYSREFREQ", 5.0, "FB", 0.2),
    # netlist rc3_3 (list N rows 4, 5): each lane's ADS112C04 near its transmit flip-flop, its parts at its pins, the
    # Kelvin resistor at the flip-flop's own pin-12 pad.  (The NTCs are anchored below, under the chips.)
    # (the coordinator, 20:00: the converters need not sit at the flip-flops; inside the zone, on the bottom under the
    # flip-flop row is fine, lines up to about 40 mm, run over solid ground as pairs, off heater copper and the lanes)
    # (Pod layout agent 12, 2026-12-02) U416 keeps its spot but is anchored turned 90 (CONVERTERS), so its inputs (pins
    # 5-9) face west, toward U201 and away from the PLL; and every part of both converters goes on B beside its chip.
    # On placement 8a NEAR had put R459, C441, C436 (U416) and R461, R462, C442, C443 (U417) on F straight over the
    # chip's B pins, and R458/C439 on B under U102's north pins: each pad then had no via spot on any layer (the via
    # through one face meets the other face's pads), and c1 left CML_SNS_A/B, FF_NTC_A_P/N, +3V3_RF, SNS_SCL and
    # U104's input pair (behind U417's F parts) in pieces in all 8 seeds
    ("U417", "U104", "*", 10.0, "B", 0.3),
    ("R295", "U201.12", "+2V5_CML", 1.5, "FB", 0.2), ("R395", "U301.12", "+2V5_CML", 1.5, "FB", 0.2),
    ("C437", "U416", "+3V3_RF", 4.0, "B", 0.2), ("C443", "U417", "+3V3_RF", 4.0, "B", 0.2),   # (the supply pins first)
    ("C436", "U416", "+3V3_RF", 4.0, "B", 0.2), ("C442", "U417", "+3V3_RF", 4.0, "B", 0.2),
    ("R459", "U416", "FF_NTC_A_P", 5.0, "B", 0.2), ("R463", "U417", "FF_NTC_B_P", 5.0, "B", 0.2),
    ("C441", "U416", "FF_NTC_A_P", 5.0, "B", 0.2), ("C447", "U417", "FF_NTC_B_P", 5.0, "B", 0.2),
    ("R460", "U416", "FF_NTC_A_N", 5.0, "B", 0.2), ("R464", "U417", "FF_NTC_B_N", 5.0, "B", 0.2),
    ("C440", "U416", "FF_NTC_A_N", 6.0, "B", 0.2), ("C446", "U417", "FF_NTC_B_N", 6.0, "B", 0.2),
    ("R458", "U416", "CML_SNS_A", 5.0, "B", 0.2), ("R462", "U417", "CML_SNS_B", 5.0, "B", 0.2),
    ("C439", "U416", "CML_SNS_A", 6.0, "B", 0.2), ("C445", "U417", "CML_SNS_B", 6.0, "B", 0.2),
    ("R457", "U416", "Net-(U416-AIN3)", 6.0, "B", 0.2), ("R461", "U417", "Net-(U417-AIN3)", 5.0, "B", 0.2),
    ("C438", "U416", "Net-(U416-AIN3)", 6.0, "B", 0.2), ("C444", "U417", "Net-(U417-AIN3)", 6.0, "B", 0.2),
    # netlist rc3_4 (the heater feeds' high-side switches and the 3.3 V string's own path)
    ("NT401", "J1.40", "+3V3_SZG", 1.5, "BF", 0.2),
    # (the switches stand where their feeds enter the heater area, at the strings' tops in the zone's centre column:
    # +5V_HEAT's three string tops R522.2, R533.2, R547.2; +3V3_HTR's R511.2; the tongue has no room for them)
    # (agent 11: U516 and U517 are anchored now, at the sites NEAR gave them on placement 5b/6a: gen/rc3_supply's heater
    # bus is drawn round them, and the placer keeps every other part off its rows; see SWITCHES below)
    # (agent 11: C539 off the spot under U516's pins 3-4, where HEAT_EN leaves pin 3 southwards; rc3_supply.heater_bus)
    # (C538, C539, R553, R554 anchored in SWITCHES at their placement-6c spots: rc3_7's new capacitors moved them)
    ("C541", "U517", "+5V", 4.0, "B", 0.2),          # (C540 is anchored with the switches: SWITCHES)

    # netlist rc3_6 (no squarer: U101 DNP on its land, R143/R144 fitted; REF_MON's re-bias from the bypass node).  C153
    # taps SQ_P at R143; REF_OUT2P/N still run from U101's OUT2 pads to U105 as on RC2.1.  The bias network goes at U105's
    # inputs (Pod layout agent 11, 2026-12-01)
    # (rc3_8: C155, a 12 pF speed-up across R149, matched to U105's input: R149 and C155 go at U105's pin 3, so REF_OUT2P
    # is short and the long run is REF_MON_AC, driven from SQ_P through C153)
    ("C139", "U105", "VIO", 3.0, "FB", 0.2),         # (U105's own VIO capacitor first: the bias network crowds the spot)
    ("C153", "R143", "SQ_P", 2.5, "FB", 0.2), ("R149", "U105", "REF_OUT2P", 3.0, "BF", 0.2),
    ("C155", "R149", "REF_OUT2P", 2.0, "BF", 0.2),
    ("R150", "U105", "REF_OUT2P", 3.0, "BF", 0.2), ("R153", "U105", "REF_OUT2N", 3.0, "BF", 0.2),
    ("R151", "R150", "REF_MON_BIAS", 2.5, "BF", 0.2), ("R152", "R153", "REF_MON_BIAS", 2.5, "BF", 0.2),
    ("C154", "R150", "REF_MON_BIAS", 2.5, "BF", 0.2),
    # audit item 8 / list N9 ("every VIO chip already has a capacitor of its own; only their placement was wrong"): each chip's
    # own capacitor, the one drawn beside it on its sheet (nearest symbol on the net), placed again at the pin that
    # tools/rc3/checks.py decoupling found over 3 mm on r4 (Pod layout agent 11, 2026-12-01)
    ("C424", "U904", "VIO", 3.0, "FB", 0.2), ("C425", "U905", "VIO", 3.0, "FB", 0.2),
    ("C905", "U903", "VIO", 3.0, "FB", 0.2), ("C906", "U906", "VIO", 3.0, "FB", 0.2), ("C907", "U907", "VIO", 3.0, "FB", 0.2),
    ("C904", "U902", "VIO", 3.0, "FB", 0.2), ("C405", "U403", "VIO", 3.0, "FB", 0.2),
    ("C144", "U106.5", "+3V3_RF", 3.0, "FB", 0.2), ("C145", "U106.7", "+3V3_RF", 3.0, "FB", 0.2),
    ("C213", "U203.5", "+3V3_RF", 3.0, "FB", 0.2), ("C214", "U203.7", "+3V3_RF", 3.0, "FB", 0.2),
    ("C313", "U303.5", "+3V3_RF", 3.0, "FB", 0.2), ("C314", "U303.7", "+3V3_RF", 3.0, "FB", 0.2),
    ("C832", "U811.6", "+3V3", 3.0, "FB", 0.2), ("C491", "U411.4", "+3V3", 3.0, "FB", 0.2),
    ("C433", "U515.8", "+3V3", 3.0, "FB", 0.2), ("C532", "U512.8", "+3V3", 3.0, "FB", 0.2),
    ("C427", "U412.7", "+3V3", 3.0, "FB", 0.2), ("C434", "U415.5", "+3V3", 3.0, "FB", 0.2),
    ("C429", "U413.6", "+3V3", 3.0, "FB", 0.2),
    ("C266", "U206.27", "+3V3", 3.0, "FB", 0.2), ("C366", "U306.27", "+3V3", 3.0, "FB", 0.2),
    ("C268", "U207.27", "+3V3", 3.0, "FB", 0.2), ("C368", "U307.27", "+3V3", 3.0, "FB", 0.2),
    ("C411", "U404.1", "+5V_SZG", 3.0, "FB", 0.2), ("C414", "U405.1", "+5V_SZG", 3.0, "FB", 0.2),
    ("C417", "U406.2", "+3V3", 3.0, "FB", 0.2),
    # netlist rc3_7 (the coordinator's batch after r5's PDN misses): 10 uF at the pMCU's VDD, 1 uF at the op-amp's V+
    ("C448", "U407.6", "+3V3", 3.0, "FB", 0.2),     # (C542 is anchored: SWITCHES)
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

# (pod agent 24, 2026-12-17; fr5m, the coordinator: the repo's NEAR rows that Phase 2's install of the release gen took
# out, back behind a flag) DRONECHIRP_NEAR_AUDIT=1: placement 10f10's R506 row (agent 23's moves_10f10, DECISIONS
# a122209: loop 1's 1 k input resistor at U501C's inverting input); the placement audit's faces (agent 23f, 2026-12-15:
# C436 / C442 on F over their converters as placement 9e chose, C442 with a via in its pad; C541 on F, where the placer
# put it when no B spot lay within 4 mm); and the NR/SS rows (the coordinator's ruling: each TPS7A94's reference-noise
# capacitor within 3.0 mm of its NR/SS pin, pad centre to pad centre, as tools/rc3/near_audit.py measures).  The list
# is then the pre-install gen's NEAR row for row (rc11/phase2/pre_install_gen/rc3_place.py 35c0907e39e0).  Unset: as before.
import os as _os_na
if _os_na.environ.get("DRONECHIRP_NEAR_AUDIT", "") == "1":
    _NA_FACE = {"C436": "F", "C442": "F", "C541": "F"}
    NEAR = [r[:4] + (_NA_FACE[r[0]],) + r[5:] if r[0] in _NA_FACE else r for r in NEAR]
    _i = [r[0] for r in NEAR].index("R154") + 1
    NEAR[_i:_i] = [("R506", "U501.9", "Net-(U501C--)", 3.0, "F", 0.2)]
    _i = [r[0] for r in NEAR].index("R103") + 1
    NEAR[_i:_i] = [("C413", "U404.7", "Net-(U404-NR{slash}SS)", 3.0, "FB", 0.2),
                   ("C416", "U405.7", "Net-(U405-NR{slash}SS)", 3.0, "FB", 0.2),
                   ("C419", "U406.7", "Net-(U406-NR{slash}SS)", 3.0, "FB", 0.2)]
    del _i

FREE = [
    "C510", "C511", "C512", "C513",          # (placed again by NEAR, at their moved sensors)
    "R101", "R103", "R418", "R456",          # (rc3_2's larger packages, placed again by NEAR)
    # (agent 11: each chip's own capacitor, placed again by NEAR at its pin)
    "C139", "C424", "C425", "C905", "C906", "C907", "C904", "C405", "C144", "C145", "C213", "C214", "C313", "C314",
    "C832", "C491", "C433", "C532", "C427", "C434", "C429", "C266", "C366", "C268", "C368", "C411", "C414", "C417",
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
    # (Q501: 9e's spot; placement 9f, agent 23: board (56.5, 59.1) on B, turned 90, tools/rc3/moves_9f.json:
    #  27.0 mm from U505, the gate's P2f 2.80 ps; the placement file's row rules)
    "Q501": (70.0, 47.5, 0), "Q502": (29.0, 134.0, 0), "Q503": (60.5, 131.5, 90), "Q504": (5.5, 56.0, 90),
    "R507": (62.5, 48.0, 90), "R508": (67.0, 39.0, 90), "R509": (66.0, 30.0, 0), "R510": (62.5, 39.0, 90),
    "R511": (38.5, 45.0, 90),
    # (agent 12: R521 1.5 mm south of T2's spot, RC2.1's y: its pad 1 had sat under U407's pin 8, FF_EN_A in pieces in
    # every c1 seed)
    "R518": (17.5, 126.5, 90), "R519": (19.5, 138.0, 0), "R520": (41.5, 116.5, 90), "R521": (36.0, 111.0, 90),
    "R522": (38.5, 37.0, 90),
    "R529": (71.0, 132.0, 90), "R530": (72.0, 124.0, 90), "R531": (52.0, 114.0, 0), "R532": (45.0, 93.0, 90),
    "R533": (36.5, 88.5, 0),      # (agent 12: 2 mm west of T2's spot, within its +-2 mm: its pad 2 had sat under U101's
    #                               pins 1-4, and REF_SQIN_N at U101.4 found no via spot in any c1 seed)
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


# (Pod layout agent 11, 2026-12-01) the heater feeds' high-side switches, where NEAR put them on placement 5b/6a (U516 on
# F with its VOUT pins over R522's pad 2, U517 on B 3.4 mm from R511's pad 2): x, y, turn, face
SWITCHES = {"U516": (38.75, 34.988, 90.0, "F"), "U517": (42.05, 41.087, 270.0, "B"),
            "C540": (41.3, 38.457, 90.0, "B"),       # U517's VIN capacitor, inside the +3V3_HEAT pour (rc3_supply)
            # U516's neighbours as placement 6c had them (its VIN capacitors and HEAT_EN's two resistors)
            "C538": (37.3, 38.818, 270.0, "F"), "C539": (38.5, 39.448, 270.0, "F"),
            "R553": (40.7, 36.448, 90.0, "F"), "R554": (41.21, 34.838, 0.0, "F"),
            # rc3_7's 1 uF at U501's V+: on B under C514 (NEAR put it under U501's body on B, where the + inputs' vias go,
            # and found no spot on F)
            "C542": (40.0, 102.9, 270.0, "B")}


# (Pod layout agent 12, 2026-12-02) U416 on its 8a spot, turned so its inputs face west (NEAR row note above)
CONVERTERS = {"U416": (36.312, 69.206, 90.0, "B"),
              # C838 (+2V5_CML at R810.1, list N3) turned north-south 0.47 mm west of where NEAR put it (no F spot within
              # 5 mm): across, its +2V5_CML pad sat on G1_VT's way out of R810.2 on B (RC2.1's route), G1_VT in pieces in
              # every c1 seed
              "C838": (42.45, 55.39, 90.0, "B"),
              # (S6's P30 rule 1, corrected, 2026-12-02) lane 1's sampler-output blocks where lane 0's stand against their
              # mux: C730/C731's offsets from U711.14 (-1.104, +1.10 / +2.15), turned the same way, from U811.14 (53.75,
              # 59.55); gen/revb_plan.mux_lines then lays lane 0's crossing on lane 1
              "C830": (52.646, 60.65, 0.0, "F"), "C831": (52.646, 61.70, 0.0, "F"),
              # INJ1_N's block 0.9 mm east, off G1_MQB's lane-0 via spot below C831
              "C826": (55.505, 61.994, 180.0, "F"),
              # C739 (+2V5_CML at R716.1, list N3) where 8a had it: the opposite-face rule moved it 0.7 mm and +2V5_CML
              # could not reach its pad there (r8, r9)
              "C739": (37.726, 58.54, 0.0, "B"),
              # (agent 12, the coordinator's "REFCLK/P2C_CLK as planned lanes", 2026-12-02) R924 (F9P B's PPS series
              # resistor) turned north-south above U907's pin 4: across at (40.18, 20.35) it shut the one B.Cu column
              # between the cans (U907 west, R918/R915 east), the only way left for REFCLK's lane once In2/In3 there are
              # RX0/RX1's (S6's P30 rule 3: In3 kept whole ground under them)
              "R924": (38.75, 18.45, 90.0, "B")}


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
    for ref, (x, y, rot, side) in SWITCHES.items():
        out[ref] = at(x, y, rot, side)
    for ref, (x, y, rot, side) in CONVERTERS.items():
        out[ref] = at(x, y, rot, side)
    for ref, (x, y) in SENSORS.items():
        if ref in base:
            out[ref] = at(x, y, base[ref][2], base[ref][3])
    return out
