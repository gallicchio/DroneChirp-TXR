#!/usr/bin/env python3
"""gnd_join.py BOARD REF.PIN[@X,Y] [REF.PIN ...] [--w 0.2] [--clear 0.2] [--reach 4.0] [--layers B.Cu] -- (Pod layout
agent 19, 2026-12-09) a ground track for each ground pad that has no spot for a via of its own: the shortest path on
the pad's own layer (or --layers), from the pad to an existing GND via, on a 0.05 mm grid, every point of the track
(width --w) --clear mm or more from every other net's pad, track and via on that layer and outside every rule area that
bans tracks there.  Searched within --reach mm of the pad.  Prints each path as board points (outline frame, as
gen/rc3_supply's tables), simplified to its corners, for a planned row (rc3_supply.GND_ISLAND_TRACKS, laid and checked
exactly by gen/routes._lay_cu).  @X,Y picks one of several pads of that number (board frame).  Fills are not obstacles
(a pour gives way to a track).  KiCad's Python (re-execs itself)."""
import heapq, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402

F, mm = pcbnew.FromMM, pcbnew.ToMM
STEP = 0.05


def dseg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def main(a):
    opt = {}
    for k in ("--w", "--clear", "--reach", "--layers"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    w = float(opt.get("--w", 0.2)); clr = float(opt.get("--clear", 0.2)); reach = float(opt.get("--reach", 4.0))
    b = pcbnew.LoadBoard(a[0])
    ox, oy = BI.ORIGIN
    to_b = lambda v: (mm(v.x) - ox, mm(v.y) - oy)
    to_i = lambda x, y: pcbnew.VECTOR2I(F(x + ox), F(y + oy))
    for spec in a[1:]:
        near = None
        if "@" in spec:
            spec, xy = spec.split("@"); near = tuple(map(float, xy.split(",")))
        ref, pin = spec.split(".")
        fp = b.FindFootprintByReference(ref)
        ps = [p for p in fp.Pads() if p.GetNumber() == pin]
        pad = min(ps, key=lambda p: math.hypot(to_b(p.GetPosition())[0] - near[0], to_b(p.GetPosition())[1] - near[1])) \
            if near else ps[0]
        net = pad.GetNetname()
        layers = [b.GetLayerID(n) for n in opt["--layers"].split(",")] if "--layers" in opt else \
            [pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu]
        px, py = to_b(pad.GetPosition())
        for L in layers:
            obst_poly, obst_seg, goals = [], [], []
            box = (px - reach - 1, py - reach - 1, px + reach + 1, py + reach + 1)
            inb = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
            for f in b.GetFootprints():
                for q in f.Pads():
                    if not q.IsOnLayer(L):
                        continue
                    x, y = to_b(q.GetPosition())
                    if not inb(x, y):
                        continue
                    if q.GetNetname() == net and q.GetNetname():
                        continue
                    obst_poly.append(q.GetEffectivePolygon(L, pcbnew.ERROR_OUTSIDE))
            for t in b.GetTracks():
                if t.GetClass() == "PCB_VIA":
                    x, y = to_b(t.GetPosition())
                    if not inb(x, y):
                        continue
                    if t.GetNetname() == net:
                        goals.append((x, y, mm(t.GetWidth(L)) / 2))
                    else:
                        r = max(mm(t.GetWidth(L)), mm(t.GetDrill()) + 0.1) / 2
                        obst_seg.append(((x, y), (x, y), r))
                elif t.GetLayer() == L and t.GetNetname() != net:
                    s, e = to_b(t.GetStart()), to_b(t.GetEnd())
                    if inb(*s) or inb(*e) or dseg(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), s, e) < reach + 2:
                        obst_seg.append((s, e, mm(t.GetWidth()) / 2))
            keep = []
            for z in b.Zones():
                if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(L):
                    keep.append(z.Outline())
            need = clr + w / 2

            def free(x, y):
                for s, e, r in obst_seg:
                    if dseg((x, y), s, e) < need + r:
                        return False
                v = to_i(x, y)
                for poly in obst_poly:
                    if poly.Collide(v, F(need)):
                        return False
                for k in keep:
                    if k.Collide(v, F(w / 2)):
                        return False
                return True
            own = pad.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
            n = int((reach + 0.5) / STEP)
            start = []
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    x, y = px + i * STEP, py + j * STEP
                    if own.Contains(to_i(x, y)) and free(x, y):
                        start.append((i, j))
            cache = {}

            def ok(i, j):
                if (i, j) not in cache:
                    x, y = px + i * STEP, py + j * STEP
                    cache[(i, j)] = math.hypot(i * STEP, j * STEP) <= reach + 0.3 and free(x, y)
                return cache[(i, j)]

            def goal(i, j):
                x, y = px + i * STEP, py + j * STEP
                return next(((gx, gy) for gx, gy, gr in goals if math.hypot(x - gx, y - gy) <= max(0.05, gr - w / 2 - 0.02)),
                            None)
            dist = {s: 0.0 for s in start}
            prev = {}
            hq = [(0.0, s) for s in start]
            heapq.heapify(hq)
            found = None
            while hq:
                d, c = heapq.heappop(hq)
                if d > dist.get(c, 1e9):
                    continue
                g = goal(*c)
                if g:
                    found = (c, g)
                    break
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    nb = (c[0] + di, c[1] + dj)
                    nd = d + math.hypot(di, dj) * STEP + (0.02 if prev.get(c) and (c[0] - prev[c][0], c[1] - prev[c][1]) != (di, dj) else 0)
                    if nd < dist.get(nb, 1e9) and ok(*nb):
                        dist[nb] = nd; prev[nb] = c
                        heapq.heappush(hq, (nd, nb))
            name = b.GetLayerName(L)
            if not found:
                print("%s.%s (%.2f, %.2f) on %s: no path within %.1f mm (%d start cells)" % (ref, pin, px, py, name, reach,
                                                                                             len(start)))
                continue
            c, g = found
            path = [c]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            path.reverse()
            keep_ = [path[0]]                     # corners only (by the grid's integer steps)
            for k in range(1, len(path) - 1):
                if (path[k][0] - path[k - 1][0], path[k][1] - path[k - 1][1]) != \
                        (path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1]):
                    keep_.append(path[k])
            keep_.append(path[-1])
            simp = [(round(px + i * STEP, 3), round(py + j * STEP, 3)) for i, j in keep_]
            simp.append(g)
            ln = sum(math.hypot(simp[k + 1][0] - simp[k][0], simp[k + 1][1] - simp[k][1]) for k in range(len(simp) - 1))
            print("%s.%s (%.2f, %.2f) on %s: %.2f mm to the GND via at (%.2f, %.2f): %s" % (
                ref, pin, px, py, name, ln, g[0], g[1], [tuple(p) for p in simp]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
