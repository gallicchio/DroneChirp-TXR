#!/usr/bin/env python3
"""narrow_track.py IN OUT NET LAYER X0,X1,Y_OLD Y_NEW WIDTH [--diag-width W] -- (agent 23, 2026-12-12; the coordinator's
ruling on the CLK_Q0P/+3V3_RF wall, option (2)) one straight horizontal track of NET on LAYER, from (X0, Y_OLD) to
(X1, Y_OLD) (board mm: KiCad - (30, 15)), moved to Y_NEW and set to WIDTH.  Each end must join exactly one other
track of NET on LAYER (a slanted one, not horizontal) and no via or pad: that track's end slides along its own line to
y = Y_NEW, so the path stays joined and keeps its angles.  --diag-width sets those two joining tracks' width too.
Then KiCad's DRC (zones refilled) before and after: copper clearance/short/crossing items and unconnected items must
not grow (exit 1 if either does; OUT is written anyway, for a look).  KiCad's Python (tools/kienv)."""
import json, os, shutil, subprocess, sys, tempfile

M = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [M + "/tools"]
import pcbnew   # noqa: E402
import kienv    # noqa: E402

mm, FM = pcbnew.ToMM, pcbnew.FromMM
OX, OY = 30.0, 15.0
KINDS = ("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance")


def drc(board):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(board))) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    v = [x for x in d.get("violations", []) if x.get("type") in KINDS]
    return len(v), len(d.get("unconnected_items", [])), v


def main():
    a = sys.argv[1:]
    dw = None
    if "--diag-width" in a:
        i = a.index("--diag-width"); dw = float(a[i + 1]); del a[i:i + 2]
    src, dst, net, layer = os.path.abspath(a[0]), os.path.abspath(a[1]), a[2], a[3]
    x0, x1, yo = map(float, a[4].split(","))
    yn, w = float(a[5]), float(a[6])
    if os.path.abspath(src) != os.path.abspath(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        for ext in (".kicad_pro", ".kicad_dru"):
            s = os.path.splitext(src)[0] + ext
            if os.path.exists(s):
                shutil.copy(s, os.path.splitext(dst)[0] + ext)
        shutil.copy(src, dst)
    c0, u0, _ = drc(dst)
    b = pcbnew.LoadBoard(dst)
    L = b.GetLayerID(layer)

    def P(p):
        return (mm(p.x) - OX, mm(p.y) - OY)

    def at(p, q, tol=0.005):
        return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol

    mine = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname().split("/")[-1] == net
            and t.GetLayer() == L]
    ea, eb = (x0, yo), (x1, yo)
    trunk = [t for t in mine if (at(P(t.GetStart()), ea) and at(P(t.GetEnd()), eb)) or
             (at(P(t.GetStart()), eb) and at(P(t.GetEnd()), ea))]
    if len(trunk) != 1:
        sys.exit("narrow_track: %d tracks of %s on %s from %s to %s (want 1)" % (len(trunk), net, layer, ea, eb))
    trunk = trunk[0]
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname().split("/")[-1] == net]
    pads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname().split("/")[-1] == net]
    moves = []
    for e in (ea, eb):
        if any(at(P(v.GetPosition()), e, 0.01) for v in vias) or any(at(P(p.GetPosition()), e, 0.01) for p in pads):
            sys.exit("narrow_track: a via or pad of %s at %s: not a plain bend" % (net, e))
        j = [t for t in mine if t is not trunk and (at(P(t.GetStart()), e) or at(P(t.GetEnd()), e))]
        if len(j) != 1:
            sys.exit("narrow_track: %d other tracks of %s end at %s (want 1)" % (len(j), net, e))
        t = j[0]
        s_end = at(P(t.GetStart()), e)
        far = P(t.GetEnd()) if s_end else P(t.GetStart())
        if abs(far[1] - yo) < 1e-6:
            sys.exit("narrow_track: the track joining %s is horizontal" % (e,))
        nx = e[0] + (yn - yo) * (far[0] - e[0]) / (far[1] - yo)
        moves.append((t, s_end, (nx, yn), far))
    for t, s_end, p, far in moves:
        v = pcbnew.VECTOR2I(FM(p[0] + OX), FM(p[1] + OY))
        (t.SetStart if s_end else t.SetEnd)(v)
        if dw:
            t.SetWidth(FM(dw))
        print("narrow_track: joining track now (%.3f, %.3f)-(%.3f, %.3f) w %.3f" % (p[0], p[1], far[0], far[1],
                                                                                    mm(t.GetWidth())))
    na, nb = moves[0][2], moves[1][2]
    s_is_a = at(P(trunk.GetStart()), ea)
    trunk.SetStart(pcbnew.VECTOR2I(FM((na if s_is_a else nb)[0] + OX), FM(yn + OY)))
    trunk.SetEnd(pcbnew.VECTOR2I(FM((nb if s_is_a else na)[0] + OX), FM(yn + OY)))
    trunk.SetWidth(FM(w))
    print("narrow_track: %s %s trunk now (%.3f, %.3f)-(%.3f, %.3f) w %.3f (was y %.3f)" % (
        net, layer, na[0], yn, nb[0], yn, w, yo))
    b.Save(dst)
    c1, u1, v1 = drc(dst)
    print("narrow_track: KiCad copper items %d -> %d, unconnected %d -> %d -> %s" % (c0, c1, u0, u1, dst))
    if c1 > c0 or u1 > u0:
        for x in v1:
            print("   ", x.get("type"), "; ".join(i.get("description", "") for i in x.get("items", []))[:200])
        sys.exit(1)


if __name__ == "__main__":
    main()
