#!/usr/bin/env python3
"""plan_rows.py BOARD OLD_SLOW NEW_SLOW [--all] [--json OUT] -- (Pod layout agent 22, 2026-12-10; the coordinator's 04:30
ruling: the closing board's plan, no g9b write-back) which plan a routed board's planned copper comes from.

Each row of the two plans (gen/rc3_slow.json's form: ["line", net, layer, [[x, y], ...], width] and ["via", net, [x, y],
[dia, drill]], board mm) is split into its segments and vias, and each one is looked for on BOARD: a track of the same
net, layer and width with both ends within 0.012 mm (either way round), or a via of the net within 0.012 mm.  Per net,
three counts: the OLD-only items (rows NEW changed or dropped), the NEW-only items (rows NEW added) and the common ones.
A board built on NEW has its NEW-only items and few OLD-only ones; one built on OLD the other way round; a board whose
common rows are largely missing had them re-routed (a rework's repair, soft rows routed free) and fits neither plan.
Calibration (2026-12-10, g8b -> g9: 25 OLD-only, 326 NEW-only, 2340 common items): pb12's plan board 25 / 74 / 2312
(28 rails-stage items refused), pb13's 2 / 326 / 2340, c16_s22 (a full build on g9) 2 / 326 / 2278 (tidy and tune trim
1-2 items a net).  Plan_in.py answers the other question (the planned items of one plan board, box by box).
Printed: the nets with an OLD-only or NEW-only item, or a common item missing (--all: every net), then the totals.
KiCad's Python (re-execs itself); the board is read in the design frame (tools/board_frame.load), so a moved board
(translate_board.py) reads the same."""
import collections, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
TOL = 0.012
LAYERS = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]          # gen/router.LAYERS: a row's layer index


def units(rows):
    out = set()
    for r in rows:
        if r[0] == "via":
            out.add(("via", r[1], round(r[2][0], 3), round(r[2][1], 3)))
        elif r[0] == "line":
            for p, q in zip(r[3], r[3][1:]):
                out.add(("seg", r[1], r[2], round(p[0], 3), round(p[1], 3), round(q[0], 3), round(q[1], 3), round(r[4], 3)))
    return out


def main(a):
    a = [x for x in a if x != "--inside"]
    if len(a) < 3:
        print(__doc__)
        return 2
    import pcbnew
    import board_frame as BF
    mm = pcbnew.ToMM
    O = BF.DESIGN_CORNER
    b = BF.load(a[0])
    old = json.load(open(a[1]))["nets"]
    new = json.load(open(a[2]))["nets"]
    segs, vias = collections.defaultdict(list), collections.defaultdict(list)
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            vias[n].append((mm(t.GetPosition().x) - O[0], mm(t.GetPosition().y) - O[1]))
        elif t.GetClass() == "PCB_TRACK":
            segs[(n, t.GetLayerName())].append(((mm(t.GetStart().x) - O[0], mm(t.GetStart().y) - O[1]),
                                                (mm(t.GetEnd().x) - O[0], mm(t.GetEnd().y) - O[1]), round(mm(t.GetWidth()), 3)))
    d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])

    def has(u):
        net = u[1].split("/")[-1]
        if u[0] == "via":
            return any(d(v, (u[2], u[3])) <= TOL for v in vias[net])
        p, q = (u[3], u[4]), (u[5], u[6])
        return any(abs(w - u[7]) <= 0.001 and (max(d(s, p), d(e, q)) <= TOL or max(d(s, q), d(e, p)) <= TOL)
                   for s, e, w in segs[(net, LAYERS[u[2]])])
    rows, tot = {}, collections.Counter()
    print("%s: plan rows found on the board (OLD %s, NEW %s)" % (a[0], os.path.basename(a[1]), os.path.basename(a[2])))
    print("  %-22s %11s %11s %11s" % ("net", "OLD-only", "NEW-only", "common"))
    for n in sorted(set(old) | set(new)):
        uo, un = units(old.get(n, {}).get("rows", [])), units(new.get(n, {}).get("rows", []))
        oo, nn, cc = uo - un, un - uo, uo & un
        ho, hn, hc = sum(map(has, oo)), sum(map(has, nn)), sum(map(has, cc))
        rows[n] = dict(old_only=[ho, len(oo)], new_only=[hn, len(nn)], common=[hc, len(cc)])
        for k, v in (("o", ho), ("O", len(oo)), ("n", hn), ("N", len(nn)), ("c", hc), ("C", len(cc))):
            tot[k] += v
        if oo or nn or hc < len(cc) or "--all" in a:
            print("  %-22s %4d/%-6d %4d/%-6d %4d/%-6d" % (n[:22], ho, len(oo), hn, len(nn), hc, len(cc)))
    print("TOTAL OLD-only %d/%d  NEW-only %d/%d  common %d/%d" % (tot["o"], tot["O"], tot["n"], tot["N"], tot["c"], tot["C"]))
    if "--json" in a:
        json.dump(dict(board=a[0], old=a[1], new=a[2], nets=rows, total=dict(tot)), open(a[a.index("--json") + 1], "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
