"""plan_in.py PLANNED.kicad_pcb ROUTED.kicad_pcb [--box NAME|all] [--nets A,B] [--tol MM] -- (Pod layout agent 10, 2026-12-01; RC3 step 0,
docs/RC3_PLAN.md D8 and section 4) whether a planned board's copper is all in a routed board, box by box.

A planned board (gen/board.py --planned) holds only the generator's planned copper and the fan-outs; the routed board
also has everything the router and the post-passes laid.  bank_diff.py counts both directions, so on such a pair it
lists every routed net.  This counts one direction: each track and via of PLANNED inside a box that ROUTED does not
have (ends within --tol mm, default 0.012, same layer, net and width; a via by centre and net).  An item missing from
ROUTED is printed with what ROUTED has nearest on its net.  Rails (gen/routes.IN2_POURS's nets and the heater nets)
are counted apart: RC3 re-lays them as planned copper (D4), so they are not "kept".

The boxes are RC3_PLAN section 4's kept regions, as bank_diff ran them for RC2.1 (build/podfix/rc2_1/bank_diff_rc2.txt)
plus the flip-flops' legs and the channel lines.  Board mm from the outline's top-left corner.  (Pod layout agent 22,
2026-12-10: --box all is the whole board, for the closing board's electrically planned rows outside the boxes too;
--nets keeps only the named nets' planned items.)  KiCad's python; exit 1 if any non-rail item is missing."""
import math, os, sys
import pcbnew
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import board_frame as BF
O = BF.DESIGN_CORNER[0]

BOXES = {
    "bankA": (0.5, 68.0, 33.0, 109.5),        # the filter rows, arms, ties and ground vias (routes.row_ties, bank_rows)
    "bankB": (47.0, 68.0, 79.5, 109.5),
    "lineA": (9.0, 109.5, 19.0, 155.5),       # each channel's line south of the bank: switches, stubs, attenuator, jack
    "lineB": (61.0, 109.5, 71.0, 155.5),
    "legs0": (5.0, 50.0, 26.0, 68.0),         # P27/P28: the transmit flip-flop's legs and taps (U201)
    "legs1": (54.0, 50.0, 75.0, 68.0),        # (U301)
    "lane0": (18.0, 26.0, 38.0, 60.0),        # P30: the GNSS chains in their cans
    "lane1": (42.0, 26.0, 62.0, 60.0),
}
args = sys.argv[1:]
tol = 0.012
if "--tol" in args:
    k = args.index("--tol"); tol = float(args[k + 1]); del args[k:k + 2]
only = None
if "--box" in args:
    k = args.index("--box"); only = args[k + 1].split(","); del args[k:k + 2]
if only == ["all"]:
    BOXES = {"all": (-5.0, -5.0, 200.0, 300.0)}
nets_only = None
if "--nets" in args:
    k = args.index("--nets"); nets_only = set(args[k + 1].split(",")); del args[k:k + 2]
pa, pb = args[:2]
RAILS = {"+2V5_CML", "+3V3", "+3V3_RF", "+3V3_PLL", "+5V", "+5V_HEAT", "+2V8_GNSS", "VIO", "+3V3_SZG"}
is_rail = lambda n: n in RAILS or n.startswith("ISNS_") or n.startswith("HEAT") or n.startswith("Net-(Q50") \
    or n.startswith("Net-(R50") or n.startswith("Net-(R51") or n.startswith("Net-(R52") or n.startswith("Net-(R53")


def items(path):
    b = BF.load(path); mm = pcbnew.ToMM; out = []
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            out.append((n, "via", (mm(t.GetPosition().x) - O, mm(t.GetPosition().y) - O), None, round(mm(t.GetWidth(pcbnew.F_Cu)), 3)))
        elif t.GetClass() == "PCB_TRACK":
            out.append((n, t.GetLayerName(), (mm(t.GetStart().x) - O, mm(t.GetStart().y) - O),
                        (mm(t.GetEnd().x) - O, mm(t.GetEnd().y) - O), round(mm(t.GetWidth()), 3)))
    return out


A, B = items(pa), items(pb)
if nets_only:
    A = [it for it in A if it[0] in nets_only]
byB = {}
for it in B:
    byB.setdefault((it[0], it[1]), []).append(it)
d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])


def match(it):
    best = 1e9
    for o in byB.get((it[0], it[1]), ()):
        if it[1] == "via":
            e = d(it[2], o[2])
        else:
            e = min(max(d(it[2], o[2]), d(it[3], o[3])), max(d(it[2], o[3]), d(it[3], o[2])))
            if abs(o[4] - it[4]) > 0.001:
                e = max(e, 1e6)
        best = min(best, e)
    return best


bad = 0
for name, (x0, y0, x1, y1) in BOXES.items():
    if only and name not in only:
        continue
    inb = lambda p: p is not None and x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    mine = [it for it in A if inb(it[2]) or inb(it[3])]
    miss = [(it, match(it)) for it in mine]
    miss = [(it, e) for it, e in miss if e > tol]
    rail = [m for m in miss if is_rail(m[0][0])]
    other = [m for m in miss if not is_rail(m[0][0])]
    bad += len(other)
    nets = {}
    for it, e in other:
        nets.setdefault(it[0], []).append((it, e))
    print("%-6s x %.1f-%.1f y %.1f-%.1f: %d planned items, %d not in the routed board (%d on rails, re-laid in RC3; %d other)%s"
          % (name, x0, x1, y0, y1, len(mine), len(miss), len(rail), len(other), "" if other else "  OK"))
    for n, lst in sorted(nets.items()):
        print("    %-26s %3d missing; e.g. %s %s-%s w %.3f (nearest on its net %.3f mm)" % (
            n[:26], len(lst), lst[0][0][1], tuple(round(v, 2) for v in lst[0][0][2]),
            tuple(round(v, 2) for v in lst[0][0][3]) if lst[0][0][3] else "", lst[0][0][4], lst[0][1]))
print("plan_in: %d non-rail planned items missing from the routed board" % bad)
sys.exit(1 if bad else 0)
