#!/usr/bin/env python3
"""zone_pieces.py [BOARD] [--json OUT] [--no-refill] [--nets NET,NET] -- (pod agent 24, 2026-12-13; the coordinator's
ruling on the +2V5_CML find: "GetConnectedItems treating the zone as one item hid this from every check we have")
The supply pours as their filled pieces.  Every zone with a net other than GND (In2's +2V5_CML, +3V3_PLL, +3V3_RF and
+3V3, the entry pours, the F.Cu / B.Cu rail and drain pours) is refilled (unless --no-refill: a board fill_planned.sh or
the finish filled) and each filled polygon of each layer (ZONE.GetFilledPolysList: an outline with its holes) becomes a
node of its own.  The net's copper is then joined by geometry alone (pads by their effective shapes, tracks as
segments of their width, vias as discs on every layer, fill pieces as polygons; same layer, or through a via or a
plated hole) twice: once with every piece of a zone merged into one node (what KiCad's GetConnectedItems does, and so
every check that walked a net through it), once with each piece on its own.  A net FAILS where the second gives more
pieces holding a pad or a via than the first: copper that holds loads and reaches the rest of the net only "through"
another piece of the same zone, i.e. not at all.  The pieces of each side are listed (bounding box, pads), so the feed's
side and the loads' side can be read off.  (On a plan test's board, stopped after the rails, many nets are unfinished:
those extra pieces show in both counts and do not fail.)
Exit 0 all pass, 1 a FAIL, 2 an error.  Last line: "zone_pieces: N nets with pours, M FAIL (...)".  KiCad's Python
(re-execs itself)."""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(ROOT, "gen")]
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
import pcbnew                                                           # noqa: E402

MM = 1e6
SKIP_NETS = ("GND",)
CORNER = [0, 0]                 # the outline's top-left corner on the page (tools/board_frame.corner): prints in board mm


def short(n):
    return n.split("/")[-1]


class Node:
    __slots__ = ("kind", "name", "layers", "bbox", "geo", "zone", "idx")

    def __init__(self, kind, name, layers, bbox, geo, zone=None, idx=None):
        self.kind, self.name, self.layers, self.bbox, self.geo, self.zone, self.idx = kind, name, layers, bbox, geo, zone, idx


def bb_hit(a, b, m=0):
    return a[0] - m <= b[2] and b[0] - m <= a[2] and a[1] - m <= b[3] and b[1] - m <= a[3]


def poly_bbox(ps):
    bx = ps.BBox()
    return (bx.GetX(), bx.GetY(), bx.GetRight(), bx.GetBottom())


def touch(a, b):
    """Do two copper items of one net touch (share copper)?"""
    if not (a.layers & b.layers) or not bb_hit(a.bbox, b.bbox, 1000):
        return False
    if a.kind == "piece" and b.kind == "piece":
        return False                       # two fills never overlap: a piece reaches another only by copper between
    if b.kind == "piece":
        a, b = b, a
    if a.kind == "piece":
        ps = a.geo
        if b.kind == "via":
            c, r = b.geo
            return ps.Collide(c, r)
        if b.kind == "track":
            s, e, w = b.geo
            return ps.Collide(pcbnew.SEG(s, e), w // 2)
        if b.kind == "pad":                # the pad's shape on that layer against the piece
            return any(ps.Collide(b.geo.GetEffectiveShape(L).get() if hasattr(b.geo.GetEffectiveShape(L), "get")
                                  else b.geo.GetEffectiveShape(L), 0) for L in a.layers & b.layers)
        return False
    # two plain items
    if a.kind == "pad" and b.kind == "pad":
        return False
    if b.kind == "pad":
        a, b = b, a
    if a.kind == "pad":
        L = next(iter(a.layers & b.layers))
        sh = a.geo.GetEffectiveShape(L)
        if b.kind == "via":
            c, r = b.geo
            return sh.Collide(c, r)
        s, e, w = b.geo
        return sh.Collide(pcbnew.SEG(s, e), w // 2)
    if a.kind == "via" and b.kind == "via":
        (c1, r1), (c2, r2) = a.geo, b.geo
        return math.hypot(c1.x - c2.x, c1.y - c2.y) <= r1 + r2
    if b.kind == "via":
        a, b = b, a
    if a.kind == "via":
        c, r = a.geo
        s, e, w = b.geo
        return pcbnew.SEG(s, e).Distance(c) <= r + w // 2
    s1, e1, w1 = a.geo
    s2, e2, w2 = b.geo
    return pcbnew.SEG(s1, e1).Distance(pcbnew.SEG(s2, e2)) <= (w1 + w2) // 2


def components(nodes, edges, merge):
    """Union-find over nodes; merge: extra groups of node indices joined as one (a zone's pieces, KiCad's view)."""
    par = list(range(len(nodes)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i, j in edges:
        par[f(i)] = f(j)
    for g in merge:
        for i in g[1:]:
            par[f(i)] = f(g[0])
    comp = {}
    for i in range(len(nodes)):
        comp.setdefault(f(i), []).append(i)
    return list(comp.values())


def loads(nodes, c):
    return [nodes[i] for i in c if nodes[i].kind in ("pad", "via")]


def describe(nodes, c):
    pads = sorted(nodes[i].name for i in c if nodes[i].kind == "pad")
    npc = sum(1 for i in c if nodes[i].kind == "piece")
    xs = [v for i in c for v in (nodes[i].bbox[0], nodes[i].bbox[2])]
    ys = [v for i in c for v in (nodes[i].bbox[1], nodes[i].bbox[3])]
    nv = sum(1 for i in c if nodes[i].kind == "via")
    return "(%.1f, %.1f)-(%.1f, %.1f): %d pads%s, %d vias, %d fill pieces" % (
        min(xs) / MM - CORNER[0], min(ys) / MM - CORNER[1], max(xs) / MM - CORNER[0], max(ys) / MM - CORNER[1], len(pads),
        " (" + " ".join(pads[:6]) + (" ..." if len(pads) > 6 else "") + ")" if pads else "", nv, npc)


def main(a):
    args = [x for i, x in enumerate(a) if not x.startswith("--") and not (i > 0 and a[i - 1] in ("--json", "--nets"))]
    opt = {a[i]: a[i + 1] for i in range(len(a) - 1) if a[i] in ("--json", "--nets")}
    fn = args[0] if args else os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pcb")
    board = pcbnew.LoadBoard(fn)
    try:
        import board_frame
        CORNER[:] = board_frame.corner(fn)
    except Exception:
        pass
    zones = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() and short(z.GetNetname()) not in SKIP_NETS]
    if "--no-refill" not in a:
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    want = set(opt["--nets"].split(",")) if "--nets" in opt else None
    nets = sorted({z.GetNetname() for z in zones if want is None or short(z.GetNetname()) in want})
    cu = set(board.GetEnabledLayers().CuStack())
    rows, fails = [], []
    for net in nets:
        nodes = []
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() != net:
                    continue
                ls = set(p.GetLayerSet().CuStack()) & cu
                if not ls:
                    continue
                bx = p.GetBoundingBox()
                nodes.append(Node("pad", "%s.%s" % (fp.GetReference(), p.GetNumber()), ls,
                                  (bx.GetX(), bx.GetY(), bx.GetRight(), bx.GetBottom()), p))
        for t in board.GetTracks():
            if t.GetNetname() != net:
                continue
            if isinstance(t, pcbnew.PCB_VIA):
                c = t.GetPosition(); r = t.GetWidth(pcbnew.F_Cu) // 2 if hasattr(t, "GetWidth") else t.GetWidth() // 2
                ls = set(t.GetLayerSet().CuStack()) & cu
                nodes.append(Node("via", "via", ls, (c.x - r, c.y - r, c.x + r, c.y + r), (c, r)))
            else:
                s, e, w = t.GetStart(), t.GetEnd(), t.GetWidth()
                nodes.append(Node("track", "track", {t.GetLayer()}, (min(s.x, e.x) - w // 2, min(s.y, e.y) - w // 2,
                                                                     max(s.x, e.x) + w // 2, max(s.y, e.y) + w // 2), (s, e, w)))
        groups = []
        zinfo = []
        for z in zones:
            if z.GetNetname() != net:
                continue
            g = []
            for L in z.GetLayerSet().CuStack():
                fp_ = z.GetFilledPolysList(L)
                for k in range(fp_.OutlineCount()):
                    ps = pcbnew.SHAPE_POLY_SET()
                    ps.AddOutline(fp_.Outline(k))
                    for h in range(fp_.HoleCount(k)):
                        ps.AddHole(fp_.Hole(k, h))
                    nodes.append(Node("piece", "piece", {L}, poly_bbox(ps), ps, zone=z.GetZoneName() or short(net), idx=k))
                    g.append(len(nodes) - 1)
                    bb = poly_bbox(ps)
                    zinfo.append((z.GetZoneName() or short(net), board.GetLayerName(L), k, round(ps.Area() / MM / MM, 2),
                                  "(%.1f, %.1f)-(%.1f, %.1f)" % (bb[0] / MM - CORNER[0], bb[1] / MM - CORNER[1],
                                                                 bb[2] / MM - CORNER[0], bb[3] / MM - CORNER[1])))
            if g:
                groups.append(g)
        if not groups:
            continue
        # edges by geometry, with a coarse grid on the bounding boxes
        cell = 2 * int(MM)
        grid = {}
        for i, n in enumerate(nodes):
            for gx in range(n.bbox[0] // cell, n.bbox[2] // cell + 1):
                for gy in range(n.bbox[1] // cell, n.bbox[3] // cell + 1):
                    grid.setdefault((gx, gy), []).append(i)
        seen, edges = set(), []
        for lst in grid.values():
            for x in range(len(lst)):
                for y in range(x + 1, len(lst)):
                    i, j = lst[x], lst[y]
                    if (i, j) in seen:
                        continue
                    seen.add((i, j))
                    if touch(nodes[i], nodes[j]):
                        edges.append((i, j))
        whole = [c for c in components(nodes, edges, groups) if loads(nodes, c)]
        apart = [c for c in components(nodes, edges, []) if loads(nodes, c)]
        bad = len(apart) > len(whole)
        rec = dict(net=short(net), pieces=zinfo, loaded_parts_zone_as_one=len(whole), loaded_parts_piece_by_piece=len(apart),
                   fail=bad, parts=[describe(nodes, c) for c in sorted(apart, key=len, reverse=True)])
        rows.append(rec)
        print("%-4s %-16s %d fill pieces on %d zone(s); loaded parts: %d with a zone as one item, %d piece by piece" % (
            "FAIL" if bad else "ok", short(net), len(zinfo), len(groups), len(whole), len(apart)))
        if bad:
            fails.append(short(net))
            for zz in zinfo:
                print("       piece %s %s #%d  %.2f mm2 %s" % zz)
            for c in sorted(apart, key=len, reverse=True):
                print("       part " + describe(nodes, c))
    if "--json" in opt:
        json.dump(dict(board=fn, nets=rows, fail=fails), open(opt["--json"], "w"), indent=1)
    print("zone_pieces: %d nets with pours, %d FAIL%s" % (len(rows), len(fails), (" (" + ", ".join(fails) + ")") if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        sys.exit(main([x for x in sys.argv[1:] if x != "--inside"]))
    except Exception as ex:                                           # a tool error is not a verdict
        import traceback
        traceback.print_exc()
        print("zone_pieces: ERROR %s" % ex)
        sys.exit(2)
