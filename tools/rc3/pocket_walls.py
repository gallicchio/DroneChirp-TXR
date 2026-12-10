"""pocket_walls.py BOARD PLAN_BOARD RUN_LOG [--pad 0.6] -- (Pod layout agent 20, 2026-12-09) what walls each pocket a
rework's first pass named.  RUN_LOG's "POCKET NET: LAYER cells (x0,y0)-(x1,y1) ..." lines give each walled net's
pocket boxes (router frame, board mm).  Every track and via within PAD mm of a box, on any copper layer, is listed by
net and layer, and marked P when PLAN_BOARD (a plan test's rails.kicad_pcb: the plan's rows and fan-outs and the rails
stage's copper) has the same item, R when it is router copper.  The R nets are what a closure step can rip; a P net
that walls a pocket needs its row moved or skipped (DRONECHIRP_SLOW_SKIP).  KiCad's Python
(~/.local/kicad10/AppDir/AppRun python3.11)."""
import collections, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import pcbnew                # noqa: E402

mm = pcbnew.ToMM


def items(b):
    ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
    out = []
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
            out.append(("via", n, round(x, 2), round(y, 2), round(x, 2), round(y, 2), round(mm(t.GetWidth(pcbnew.F_Cu)), 2)))
        else:
            a, e = t.GetStart(), t.GetEnd()
            p = sorted([(round(mm(a.x) - OX, 2), round(mm(a.y) - OY, 2)), (round(mm(e.x) - OX, 2), round(mm(e.y) - OY, 2))])
            out.append((b.GetLayerName(t.GetLayer()), n, p[0][0], p[0][1], p[1][0], p[1][1], round(mm(t.GetWidth()), 2)))
    return out


def near_box(it, box, pad):
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    _, _, ax, ay, bx, by, w = it
    # segment-box overlap by sampling (short segments; fine for a diagnosis)
    k = max(1, int(max(abs(bx - ax), abs(by - ay)) / 0.1))
    for i in range(k + 1):
        x, y = ax + (bx - ax) * i / k, ay + (by - ay) * i / k
        if x0 - w / 2 <= x <= x1 + w / 2 and y0 - w / 2 <= y <= y1 + w / 2:
            return True
    return False


def main(a):
    pad = 0.6
    if "--pad" in a:
        k = a.index("--pad"); pad = float(a[k + 1]); del a[k:k + 2]
    b = pcbnew.LoadBoard(a[0]); pb = pcbnew.LoadBoard(a[1])
    plan = set(items(pb)); its = items(b)
    pockets = collections.defaultdict(list)
    for ln in open(a[2]):
        m = re.match(r"\s*POCKET (?!ESCAPE)(\S+): (.*)", ln)
        if not m:
            continue
        for L, x0, y0, x1, y1 in re.findall(r"(\S+) \d+ cells \(([-\d.]+),([-\d.]+)\)-\(([-\d.]+),([-\d.]+)\)", m.group(2)):
            pockets[m.group(1)].append((L, tuple(map(float, (x0, y0, x1, y1)))))
    rip = collections.Counter()
    for net, boxes in pockets.items():
        print("== %s: %s" % (net, "; ".join("%s (%.1f,%.1f)-(%.1f,%.1f)" % ((L,) + bx) for L, bx in boxes)))
        by = collections.defaultdict(lambda: [0, 0.0, set()])
        for L, bx in boxes:
            for it in its:
                if it[1] in (net, "GND") or not near_box(it, bx, pad):
                    continue
                key = (it[1], "P" if it in plan else "R")
                ln = 0.0 if it[0] == "via" else ((it[4] - it[2]) ** 2 + (it[5] - it[3]) ** 2) ** 0.5
                by[key][0] += 1; by[key][1] += ln; by[key][2].add(it[0].replace(".Cu", ""))
        for (n, k), (c, ln, Ls) in sorted(by.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            print("   %s %-26s %3d items %6.1f mm  %s" % (k, n, c, ln, ",".join(sorted(Ls))))
            if k == "R":
                rip[n] += 1
    print("router nets walling the pockets (pockets each):", ",".join("%s(%d)" % kv for kv in rip.most_common()))


if __name__ == "__main__":
    main(sys.argv[1:])
