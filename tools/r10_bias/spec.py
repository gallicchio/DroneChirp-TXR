# tools/r10_bias/spec.py -- (pod agent 24, 2026-12-11, RC3 netlist revision 10's Phase 2) the bias block's layout
# and nets for route.py; gen/rc3_split.py's LANE0 / LANE1_ROWS rows are these.  The recipe that wrote
# gen/rc3_split_bias.json (micromamba env "em": shapely 2, numpy, matplotlib; pcbnew for dump.py):
#   dump.py BOARD x0 y0 x1 y1 OUT.json            (KiCad's python) the plan-only board (a24s_plan_g, 20:30: launch.sh
#       with DRONECHIRP_STOP_AFTER_PLAN, a gen copy whose rc3_split_bias.json has no skeleton and cuts the bias's rooms)
#       -> PD_L0 (0 36 22 68), PD_L1 (58 36 80 68); a planned trial board the same -> T2_L0, T2_L1 (its later rows:
#       soft, for the check's notes; at 20:45 the plan's dumps stood in for them)
#   PLANDUMP=PD_L0 python route.py T2_L0 0 spec.py R0.json [R0.png]; PLANDUMP=PD_L1 ... 1 ... R1.json
#   PLANDUMP=PD_Ln python check.py T2_Ln n CHK.py (a spec with SKJSON = Rn.json): 0 problems but "(soft)" ones (a pad
#       beside a jack leg's bounding box is not one: the plan checks copper, not pads)
#   python skel_json.py R0.json R1.json gen/rc3_split_bias.json
# then the plan-only build again with the table: no "PLANNED COPPER REFUSED".
# lane 0 frame.  North (B.Cu, under the splitter): the receiver's ideal diode U751 and the priority gate Q750, R757, R758,
# BK's bulk C762.  South (F.Cu over Q504's pour): the limiter and the pod's ideal diode U752 with R756.  BK and BP cross on In2.
PLACE0 = {
    "U508": (4.8, 45.0, 0, "F"), "C513": (6.6, 45.1, 90, "F"), "C756": (2.15, 41.5, 180, "F"),
    "U751": (8.6, 43.0, 180, "B"), "Q750": (9.8, 45.3, 0, "B"), "R757": (11.75, 45.5, 90, "B"), "R758": (7.85, 45.15, 90, "B"),
    "C762": (5.0, 42.8, 180, "B"),
    "C763": (13.8, 49.0, 90, "F"), "R752": (14.05, 50.4, 0, "F"),
    # limiter row
    # (20:40, the UBLOX jack at 14.0 mm below J701: its legs and launch boxes reach y 55.0, so the row starts lower; C759 at
    # U750's IN pin, west of J703's leg; FLT's test pad TP750 and its ground pad TP751 south; 21:31: the pads' courtyards
    # (2.1 mm square) side by side below R754 and R759, clear of U750's, R754's and each other's)
    "C759": (2.3, 55.45, 0, "F"), "U750": (3.6, 57.8, 0, "F"), "R755": (6.6, 55.85, 0, "F"), "FB750": (9.15, 55.85, 0, "F"),
    "R753": (6.6, 57.05, 0, "F"), "R754": (3.3, 60.0, 180, "F"), "TP750": (4.4, 61.75, 0, "F"), "TP751": (6.65, 61.75, 0, "F"),
    "C761": (8.65, 57.05, 180, "F"), "C760": (8.0, 58.8, 0, "F"), "R759": (8.0, 60.05, 0, "F"),
    # the pod's ideal diode
    "U752": (11.8, 52.6, 0, "F"), "R756": (13.8, 52.5, 270, "F"),
}
DC = ["Q750", "U751", "U752", "C762", "C760", "R756", "C756", "R757", "R758", "U750", "R753", "C759", "R754", "TP750", "TP751", "R755",
      "FB750", "C761", "R759", "C763", "R752", "U508", "C513"]
PLACE = {r: PLACE0.get(r) for r in DC}
W = 0.25
U508_ROOM = [(1.3, 43.6, 7.4, 46.2)]          # U508's escapes (the main router's): no bias copper there
NOPOUR = [(0.0, 49.3, 16.0, 66.5)]            # +5V: the drain guard (Q504's pour's box and 1.2 mm)
FBI = ("F.Cu", "B.Cu", "In2.Cu")
NETS = [
    ("G0_BL", 0.3, ("F.Cu",), [("U750", "6"), ("R755", "1")], 9),
    ("G0_BR", 0.3, ("F.Cu",), [("R755", "2"), ("FB750", "1")], 9),
    ("G0_BO", 0.3, ("F.Cu",), [("U752", "6"), ("R756", "1")], 9),
    ("G0_ILIM", W, ("F.Cu",), [("U750", "5"), ("R753", "1")], 9),
    ("G0_FLT", W, ("F.Cu",), [("U750", "4"), ("R754", "1"), ("TP750", "1")], 9),
    ("+3V3", 0.3, ("F.Cu",), [("U750", "1"), ("C759", "1"), ("U750", "3"), ("R754", "2"), ("via", (1.35, 54.35))], 9),
    ("GND", 0.3, ("B.Cu",), [("U751", "2"), ("U751", "4"), ("U751", "5"), ("Q750", "4"), ("gvia", 1.4)], 9, U508_ROOM),
    ("G0_BU", 0.3, FBI, [("L755", "2"), ("C758", "1"), ("C763", "1"), ("R752", "1"), ("U751", "1")], 2.5, U508_ROOM),
    ("G0_CE", W, ("B.Cu",), [("U751", "3"), ("Q750", "3"), ("R758", "2")], 9),
    ("G0_QG", W, ("B.Cu",), [("Q750", "5"), ("Q750", "6"), ("R757", "2")], 9),
    ("+5V", W, ("B.Cu", "In2.Cu"), [("R757", "1"), ("R758", "1"), ("gvia", 1.6)], 2.5, NOPOUR + U508_ROOM),
    ("G0_BP", 0.3, ("F.Cu", "In2.Cu", "B.Cu"), [("FB750", "2"), ("C761", "1"), ("U752", "1"), ("R759", "1"), ("C760", "1"), ("Q750", "2")], 2.5, U508_ROOM),
    ("G0_BK", 0.3, FBI, [("L754", "2"), ("C757", "1"), ("C756", "1"), ("via", (4.4, 41.6)), ("C762", "1"), ("U751", "6"),
                         ("R756", "2"), ("U752", "3")], 2.5, U508_ROOM),
    # ground: each group to a via of its own
    ("GND", 0.3, ("F.Cu",), [("C756", "2"), ("C757", "2")], 9),
    ("GND", 0.3, ("B.Cu",), [("C762", "2"), ("gvia", 1.2)], 9, U508_ROOM),
    ("GND", 0.3, ("B.Cu",), [("Q750", "1"), ("gvia", 1.4)], 9, U508_ROOM),
    ("GND", 0.3, ("F.Cu",), [("C759", "2"), ("gvia", 1.2)], 9),
    ("GND", 0.3, ("F.Cu",), [("U750", "2"), ("gvia", 1.2)], 9),
    ("GND", 0.3, ("F.Cu",), [("R753", "2"), ("C761", "2"), ("gvia", 1.4)], 9),
    ("GND", 0.3, ("F.Cu",), [("R759", "2"), ("C760", "2"), ("gvia", 1.4)], 9),
    ("GND", 0.3, ("F.Cu",), [("U752", "2"), ("U752", "4"), ("U752", "5"), ("gvia", 1.6)], 9),
    ("GND", 0.3, ("F.Cu",), [("C763", "2"), ("R752", "2"), ("gvia", 1.4)], 9),
    ("GND", 0.3, ("F.Cu",), [("TP751", "1"), ("gvia", 1.2)], 9),
]
AREA = [(1.2, 40.6, 15.0, 47.0), (9.2, 40.6, 15.0, 57.2), (1.2, 53.6, 15.0, 57.2), (1.2, 53.6, 9.6, 63.2)]
VIEW = (0, 40, 16, 61)
LAYS = ("F.Cu", "B.Cu", "In2.Cu")
import rc3_supply as _S3
POUR = [_S3._R10_Q504_BOARD]
# lane 1 (board mm, real refs): R508's body (B.Cu, x 65.1-68.9, y 41.2-48.8) closes the band's west end, J302 the south,
# TX1 the pocket's south-west; U505 stays in its THERMAL 12 box (x 75.5-79.5, y 40.0-42.5), so C857 and C856 go south
PLACE1 = {
    "U505": (78.25, 42.0, 0, "F"), "C510": (77.9, 43.75, 0, "F"),
    "C857": (76.175, 44.35, 90, "F"), "C856": (75.2, 44.45, 90, "F"),
    "Q850": (70.4, 42.65, 180, "B"), "U851": (71.9, 44.95, 0, "B"), "R857": (69.9, 40.85, 180, "B"), "R858": (72.75, 43.4, 180, "B"),
    "C862": (75.3, 42.6, 0, "B"),
    # the limiter: TPS2553 turned 180 (IN east, its outputs west), as close under J803's launch boxes as C859 below it and
    # J302's courtyard allow (20:40, the jack at 14.0 mm); FLT's pull-up R854 on B.Cu under it, from FLT's via north-west of
    # U850 to +3V3's via.  21:31 (KiCad's courtyard test on the plan): C859 turned 90 east of U850, its pads facing U850.1
    # (+3V3) and U850.2 (GND) on F.Cu, clear of J302's courtyard; FLT's test pad TP850 and its ground pad TP851 on B.Cu
    # under U850, south of R854 (F.Cu between U301, R303, R859 and J302 holds one 2.1 mm courtyard, not two)
    "U850": (76.4, 56.4, 180, "F"), "C859": (79.15, 56.9, 90, "F"),
    "R854": (76.4, 55.5, 0, "B"), "TP850": (75.0, 57.45, 0, "B"), "TP851": (77.6, 57.9, 0, "B"), "R853": (73.4, 56.3, 180, "F"),
    "R855": (73.4, 57.5, 180, "F"), "FB850": (70.95, 57.4, 180, "F"),
    "C861": (69.7, 55.75, 90, "F"), "C860": (70.6, 58.9, 0, "F"), "R859": (72.55, 59.07, 90, "F"),
    "U852": (68.2, 52.6, 180, "F"), "R856": (66.2, 52.5, 90, "F"),
}
U505_ROOM1 = [(76.7, 43.3, 79.2, 46.0)]
U505_ROOM1_L0 = [(80.0 - x1, y0, 80.0 - x0, y1) for x0, y0, x1, y1 in U505_ROOM1]   # (the router mirrors avoid boxes)


def _lane1(n):
    n = list(n)
    if len(n) > 5:
        av = []
        for b in n[5]:
            if b in U508_ROOM:
                av += U505_ROOM1_L0
            else:
                av.append(b)
        n[5] = av
    return tuple(n)


NETS1 = [_lane1(n) for n in NETS]
AREA1 = [(1.2, 40.6, 15.0, 47.0), (9.2, 40.6, 15.0, 57.2), (1.2, 53.6, 12.4, 61.0), (6.4, 59.0, 10.7, 62.1), (0.3, 55.5, 1.6, 58.5)]   # lane-0 frame; the router mirrors
# lane 1: Q850 sits north-west of U851 (Q850.3 over U851.3), so the B.Cu ground groups differ from lane 0's
_av = U505_ROOM1_L0
NETS1 = [n for n in NETS1 if not (n[0] == "GND" and set(n[3]) & {("Q750", "1"), ("Q750", "4"), ("U751", "2")})]
NETS1 = [("GND", 0.3, ("B.Cu",), [("Q750", "1"), ("gvia", 1.2)], 9, _av),
         ("GND", 0.3, ("B.Cu",), [("Q750", "4"), ("U751", "2"), ("gvia", 1.4)], 9, _av),
         ("GND", 0.3, ("B.Cu",), [("U751", "4"), ("U751", "5"), ("gvia", 1.4)], 9, _av)] + NETS1
PLACE1["R858"] = (72.8, 43.35, 180, "B")
# lane 1: BP takes its via by Q850.2 before CE, QG and +5V close round it
_bp = [n for n in NETS1 if n[0] == "G0_BP"][0]
NETS1.remove(_bp); NETS1.insert(3, _bp)
# lane 1: C857 turned 90 north of its old site (U505's box): its ground via is the skeleton's, not rc3_split's shunt via
_c7 = [n for n in NETS1 if n[0] == "GND" and ("C757", "2") in n[3]][0]
NETS1[NETS1.index(_c7)] = ("GND", 0.3, ("F.Cu",), [("C756", "2"), ("C757", "2"), ("gvia", 1.2)], 9)
# lane 1 on the plan's own copper (a24s_plan_f): C852's and D802's shunt vias (70.44, 47.1), (70.25, 48.55) narrow the
# In2 channel west of J803's leg: BP keeps to x 69.0 or west there so that BK passes between; +5V's two resistors each
# get a via (D801's shunt vias at (73.4, 41.3 / 41.95) and BP's via close the B.Cu way between them)
_bp1 = [n for n in NETS1 if n[0] == "G0_BP"][0]
NETS1[NETS1.index(_bp1)] = _bp1[:5] + (list(_bp1[5]) + [(80.0 - 70.6, 46.0, 80.0 - 69.05, 50.5)],)
_p5 = [n for n in NETS1 if n[0] == "+5V"][0]
_i5 = NETS1.index(_p5)
NETS1[_i5:_i5 + 1] = [("+5V", W, ("B.Cu", "In2.Cu"), [("R757", "1"), ("gvia", 1.2)], 2.5, _p5[5]),
                      ("+5V", W, ("B.Cu", "In2.Cu"), [("R758", "1"), ("gvia", 1.2)], 2.5, _p5[5])]
# lane 1, 20:40 (the jack at 14.0 mm): FLT leaves U850 by a via north-west of it to R854 (B.Cu) and the test pad TP850
# south-west; +3V3 meets R854's other end on B.Cu at its via
_fl = [n for n in NETS1 if n[0] == "G0_FLT"][0]
NETS1[NETS1.index(_fl)] = ("G0_FLT", W, ("F.Cu", "B.Cu"), [("U750", "4"), ("R754", "1"), ("TP750", "1")], 9)
_p3 = [n for n in NETS1 if n[0] == "+3V3"][0]
NETS1[NETS1.index(_p3)] = ("+3V3", 0.3, ("F.Cu", "B.Cu"), _p3[3], 9)
# lane 0, 20:45: Q750.1's ground via before +5V (on the new plan +5V's run from R758 to R757 closed round Q750.1 first)
_q1 = [n for n in NETS if n[0] == "GND" and ("Q750", "1") in n[3]][0]
NETS.remove(_q1)
NETS.insert(NETS.index([n for n in NETS if n[0] == "+5V"][0]), _q1)
# lane 1, 21:31: C859 east of U850 (F.Cu): its ground pad and U850.2 share one ground via; TP851 on B.Cu
_g9 = [n for n in NETS1 if n[0] == "GND" and ("C759", "2") in n[3]][0]
_g0 = [n for n in NETS1 if n[0] == "GND" and ("U750", "2") in n[3]][0]
NETS1[NETS1.index(_g9)] = ("GND", 0.3, ("F.Cu",), [("U750", "2"), ("C759", "2"), ("gvia", 1.2)], 9)
NETS1.remove(_g0)
_t1 = [n for n in NETS1 if n[0] == "GND" and ("TP751", "1") in n[3]][0]
NETS1[NETS1.index(_t1)] = ("GND", 0.3, ("B.Cu",), [("TP751", "1"), ("gvia", 1.2)], 9)
