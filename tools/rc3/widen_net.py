#!/usr/bin/env python3
"""widen_net.py IN OUT NET [--widths 1.6,1.2,1.0] [--min 0.35] [--chunk 2.0] [--layers F.Cu,B.Cu] [--rounds 8]
-- (Pod layout agent 20, 2026-12-09; DECISIONS.md RC3 "+3V3_PLL's 1 % drop: copper first") one net's tracks widened on a
routed, filled board, past the router's 1.0 mm widest class: each track of NET at least --min wide (the trunk, not the
pin necks) on --layers is cut into pieces about --chunk mm long, every piece set to the first width, and KiCad's DRC
(the board's own rules beside IN, zones refilled) decides: a piece in any clearance, hole, short or edge violation steps
down to the next width, and finally back to its own; DRC runs again until clean.  Nothing of another net is moved.
Then the zones are refilled; KiCad's unconnected count before and after is printed and must not grow (exit 1 if it
does).  KiCad's Python, DRONECHIRP_REV=rc3.
(agent 23, 2026-12-12; the coordinator's ruling on pb28) --box X0,Y0,X1,Y1 (board mm, the outline's corner at (0, 0)):
only tracks with both ends inside the box: +3V3_RF's east trunk (55, 29)-(79, 76), not the whole rail."""
import json, math, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools"]
import pcbnew                       # noqa: E402
import kienv                        # noqa: E402

DRC_KINDS = ("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance",
             "track_width", "connection_width")
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def drc_json(board, severity="--severity-error"):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", severity, "--units", "mm",
                                      "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.load(open(j))


def hits(board, net):
    """The uuids of every item in a DRC violation, and the positions (sheet mm) of the NET's items in them: KiCad may
    name one of several overlapping tracks of a net, not the wide one that offends, so the pieces near a position are
    stepped down too."""
    d = drc_json(board)
    out, where = set(), []
    for v in d.get("violations", []):
        if v.get("type") in DRC_KINDS:
            for i in v.get("items", []):
                out.add(i.get("uuid"))
                if "[%s]" % net in i.get("description", "") or "/%s]" % net in i.get("description", ""):
                    where.append((i["pos"]["x"], i["pos"]["y"]))
    return out, where


def seg_dist(px, py, a, b):
    ax, ay, bx, by = mm(a.x), mm(a.y), mm(b.x), mm(b.y)
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-12
    u = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(ax + u * dx - px, ay + u * dy - py)


def unconnected(board):
    return len(drc_json(board, "--severity-all").get("unconnected_items", []))


def main():
    a = sys.argv[1:]
    opt = {"--widths": "1.6,1.2,1.0", "--min": "0.35", "--chunk": "2.0", "--layers": "F.Cu,B.Cu", "--rounds": "8",
           "--box": ""}
    for k in list(opt):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst, net = os.path.abspath(a[0]), os.path.abspath(a[1]), a[2]
    widths = [float(w) for w in opt["--widths"].split(",")]
    wmin, chunk, rounds = float(opt["--min"]), float(opt["--chunk"]), int(opt["--rounds"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    shutil.copy(src, dst)
    n0 = unconnected(dst)
    b = pcbnew.LoadBoard(dst)
    layers = {b.GetLayerID(L) for L in opt["--layers"].split(",")}
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname().split("/")[-1] == net
              and t.GetLayer() in layers and mm(t.GetWidth()) >= wmin - 1e-6]
    if opt["--box"]:
        x0, y0, x1, y1 = [float(v) for v in opt["--box"].split(",")]
        inb = lambda p: x0 <= mm(p.x) - 30 <= x1 and y0 <= mm(p.y) - 15 <= y1      # board mm: KiCad - (30, 15)
        tracks = [t for t in tracks if inb(t.GetStart()) and inb(t.GetEnd())]
    pieces = []                                 # (track, its own width)
    for t in tracks:
        s, e, w = t.GetStart(), t.GetEnd(), t.GetWidth()
        L = mm(t.GetLength())
        n = max(1, int(round(L / chunk)))
        if n == 1:
            pieces.append((t, w))
            continue
        pts = [pcbnew.VECTOR2I(int(s.x + (e.x - s.x) * k / n), int(s.y + (e.y - s.y) * k / n)) for k in range(n + 1)]
        t.SetEnd(pts[1])
        pieces.append((t, w))
        for k in range(1, n):
            u = pcbnew.PCB_TRACK(b)
            u.SetLayer(t.GetLayer()); u.SetNet(t.GetNet()); u.SetWidth(w)
            u.SetStart(pts[k]); u.SetEnd(pts[k + 1])
            b.Add(u)
            pieces.append((u, w))
    total = sum(mm(p.GetLength()) for p, _ in pieces)
    print("widen_net: %s: %d tracks of %.2f mm or more on %s%s, %.1f mm, cut into %d pieces" % (
        net, len(tracks), wmin, opt["--layers"], (" in the box " + opt["--box"]) if opt["--box"] else "", total,
        len(pieces)), flush=True)
    # (the router's keep_narrow) a piece with an end within NARROW mm of a fine-pitch chip's pad (pads under 0.8 mm
    # apart, centre to centre) keeps its own width: at a fine pin the pad's width is the rule (CLAUDE_PCB.md section 5)
    fine = []
    for f in b.GetFootprints():
        ps = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        cs = [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in ps]
        pitch = min([math.hypot(a[0] - c[0], a[1] - c[1]) for i, a in enumerate(cs) for c in cs[i + 1:]] or [9.0])
        if pitch < 0.8 and len(ps) >= 6:
            fine += cs
    NARROW = 1.0
    def near_fine(p):
        for e in (p.GetStart(), p.GetEnd()):
            x, y = mm(e.x), mm(e.y)
            if any(abs(x - fx) < NARROW and abs(y - fy) < NARROW for fx, fy in fine):
                return True
        return False
    narrow = [(p, w) for p, w in pieces if near_fine(p)]
    pieces = [(p, w) for p, w in pieces if not near_fine(p)]
    print("widen_net: %d pieces within %.1f mm of a fine-pitch chip's pads keep their width" % (len(narrow), NARROW),
          flush=True)
    step = {p.m_Uuid.AsString(): 0 for p, _ in pieces}
    own = {p.m_Uuid.AsString(): (p, w) for p, w in pieces}
    for u, (p, w) in own.items():
        p.SetWidth(max(w, FM(widths[0])))
    b.Save(dst)
    base_hit, base_where = hits(src, net)     # (violations the source already has are not the widening's)
    def offenders():
        hit, where = hits(dst, net)
        where = [w_ for w_ in where if not any(abs(w_[0] - x) < 0.01 and abs(w_[1] - y) < 0.01 for x, y in base_where)]
        bad = set(u for u in own if u in hit and u not in base_hit)
        for u, (p, w) in own.items():       # a widened piece near an offending position of the net
            if p.GetWidth() > w and any(seg_dist(x, y, p.GetStart(), p.GetEnd()) < mm(p.GetWidth()) / 2 + 0.5
                                        for x, y in where):
                bad.add(u)
        return [u for u in bad if own[u][0].GetWidth() > own[u][1]], len(where)
    for r in range(rounds + len(widths)):
        bad, nwhere = offenders()
        if not bad:
            break
        for u in bad:
            p, w = own[u]
            step[u] += 1
            nw = FM(widths[step[u]]) if step[u] < len(widths) else w
            p.SetWidth(max(w, nw))
        b.Save(dst)
        print("widen_net: round %d: %d pieces stepped down (%d offending positions)" % (r + 1, len(bad), nwhere), flush=True)
    bad, nwhere = offenders()
    if bad or nwhere:                          # whatever still offends goes back to its own width
        for u, (p, w) in own.items():
            if p.GetWidth() > w and (u in bad or any(seg_dist(x, y, p.GetStart(), p.GetEnd()) < 1.5 for x, y in
                                                      hits(dst, net)[1])):
                p.SetWidth(w)
        b.Save(dst)
        bad, nwhere = offenders()
        print("widen_net: after the last sweep %d offending positions of %s remain" % (nwhere, net), flush=True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    by = {}
    for u, (p, w) in own.items():
        k = round(mm(p.GetWidth()), 2)
        by[k] = by.get(k, 0.0) + mm(p.GetLength())
    print("widen_net: %s now %s (was %.1f mm at %s)" % (
        net, ", ".join("%.1f mm at %.2f" % (v, k) for k, v in sorted(by.items(), reverse=True)), total,
        ", ".join(sorted({"%.2f" % mm(w) for _, w in pieces}))), flush=True)
    n1 = unconnected(dst)
    print("widen_net: KiCad's unconnected items before %d, after %d -> %s" % (n0, n1, dst), flush=True)
    return 1 if n1 > n0 else 0


if __name__ == "__main__":
    sys.exit(main())
