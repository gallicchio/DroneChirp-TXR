#!/usr/bin/env python3
"""join_ends.py IN OUT [--nets A,B,...] [--lo 0.03] [--hi 0.30] -- (Pod layout agent 20, 2026-12-09; DECISIONS.md RC3,
"The uncoupled stretches outside the EM boxes stay as laid", the near-miss ends) a near-miss end is a track end that
meets nothing of its own net (no other track's end, no via's centre, no pad of the net under it) while another such
end of the same net and layer lies LO-HI mm away: KiCad joins the overlapping copper, but sim/pair_skew's walker parts
it (RX0_P's 0.175 mm at J1's breakout, P2C_CLK_N's 0.150 mm; tidy took the piece between).  Each pair found on --nets
(default: every net) gets a jog track between the two ends at the narrower width; KiCad's DRC (the board's rules
beside IN) must stay as clean as before, else the jog is taken out again.  Prints every pair found on any net and what
was joined.  KiCad's Python."""
import json, math, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools"]
import pcbnew                       # noqa: E402
import kienv                        # noqa: E402

mm, FM = pcbnew.ToMM, pcbnew.FromMM
KINDS = ("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance")


def drc(board):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units", "mm",
                                      "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    bad = set()
    for v in d.get("violations", []):
        if v.get("type") in KINDS:
            for i in v.get("items", []):
                bad.add(i.get("uuid"))
    return bad, len(d.get("unconnected_items", []))


def main():
    a = sys.argv[1:]
    opt = {"--nets": "", "--lo": "0.03", "--hi": "0.30"}
    for k in list(opt):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    nets = {n for n in opt["--nets"].split(",") if n}
    lo, hi = float(opt["--lo"]), float(opt["--hi"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    shutil.copy(src, dst)
    bad0, open0 = drc(dst)
    b = pcbnew.LoadBoard(dst)
    ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
    tracks, vias = {}, {}
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            vias.setdefault(n, []).append((mm(t.GetPosition().x), mm(t.GetPosition().y)))
        elif t.GetClass() == "PCB_TRACK":
            tracks.setdefault(n, []).append(t)
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            pads.setdefault(p.GetNetname(), []).append(p)
    found, added = [], []
    for n, ts in tracks.items():
        ends = []                                  # (x, y, layer, track)
        for t in ts:
            for e in (t.GetStart(), t.GetEnd()):
                ends.append((mm(e.x), mm(e.y), t.GetLayer(), t))
        def joined(x, y, L, t):
            for x2, y2, L2, t2 in ends:
                if t2 is not t and L2 == L and abs(x2 - x) < 0.005 and abs(y2 - y) < 0.005:
                    return True
            for vx, vy in vias.get(n, []):
                if abs(vx - x) < 0.005 and abs(vy - y) < 0.005:
                    return True
            pt = pcbnew.VECTOR2I(FM(x), FM(y))
            return any(p.IsOnLayer(L) and p.HitTest(pt) for p in pads.get(n, []))
        loose = [e for e in ends if not joined(*e)]
        used = set()
        for i, (x, y, L, t) in enumerate(loose):
            for j in range(i + 1, len(loose)):
                x2, y2, L2, t2 = loose[j]
                d = math.hypot(x2 - x, y2 - y)
                if L2 == L and t2 is not t and lo <= d <= hi and i not in used and j not in used:
                    used |= {i, j}
                    found.append((n.split("/")[-1], b.GetLayerName(L), (round(x - OX, 3), round(y - OY, 3)),
                                  (round(x2 - OX, 3), round(y2 - OY, 3)), round(d, 3), t, t2))
    for n, L, p, q, d, t, t2 in found:
        if nets and n not in nets:
            continue
        u = pcbnew.PCB_TRACK(b)
        u.SetLayer(t.GetLayer()); u.SetNet(t.GetNet()); u.SetWidth(min(t.GetWidth(), t2.GetWidth()))
        u.SetStart(pcbnew.VECTOR2I(FM(p[0] + OX), FM(p[1] + OY))); u.SetEnd(pcbnew.VECTOR2I(FM(q[0] + OX), FM(q[1] + OY)))
        b.Add(u)
        added.append((n, L, p, q, d, u))
    b.Save(dst)
    bad1, open1 = drc(dst)
    kept = []
    for n, L, p, q, d, u in added:
        if u.m_Uuid.AsString() in bad1 - bad0:
            b.Remove(u)
            print("join_ends: %s %s %s-%s %.3f mm: DRC refused, taken out" % (n, L, p, q, d))
        else:
            kept.append((n, L, p, q, d))
    b.Save(dst)
    for n, L, p, q, d, *_ in found:
        print("join_ends: near-miss %-20s %-7s %s - %s  %.3f mm%s" % (n, L, p, q, d,
              "  JOINED" if any(k[0] == n and k[2] == p for k in kept) else ""))
    _, open2 = drc(dst)
    print("join_ends: %d near-miss pairs, %d joined; KiCad's unconnected items %d before, %d after -> %s"
          % (len(found), len(kept), open0, open2, dst))
    return 1 if open2 > open0 else 0


if __name__ == "__main__":
    sys.exit(main())
