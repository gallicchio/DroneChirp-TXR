"""p6test.py BOARD RAILPLAN_PY (E9; KiCad Python; reads only): patch 6's _apart_or_merged, as written in RAILPLAN_PY, run on
every 0.60 mm via of a finished board against local_copper-like lists (pads as boxes) per copper layer."""
import sys, math, types, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
src = open(sys.argv[2]).read(); i = src.index("VIA_APART = "); j = src.index("def _grow(")
def pt_seg(p, a, c):
    ax, ay = a; bx, by = c; px, py = p
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if L2 < 1e-12 else max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))
ns = {"math": math, "RT": types.SimpleNamespace(pt_seg=pt_seg)}; exec(src[i:j], ns); f = ns["_apart_or_merged"]
layers = list(b.GetEnabledLayers().CuStack())
cu = {L: [] for L in layers}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        x, y, r = mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)) / 2
        for L in layers:
            cu[L].append((t.GetNetname(), "disc", (x, y, r), (x - r, y - r, x + r, y + r), "via"))
    else:
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y)); hw = mm(t.GetWidth()) / 2
        cu[t.GetLayer()].append((t.GetNetname(), "seg", (a, c, hw), (min(a[0], c[0]) - hw, min(a[1], c[1]) - hw, max(a[0], c[0]) + hw, max(a[1], c[1]) + hw), "track"))
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox(); box = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        for L in layers:
            if p.IsOnLayer(L):
                cu[L].append((p.GetNetname(), "rect", box, box, "%s.%s" % (fp.GetReference(), p.GetNumber())))
bad = 0; tot = 0
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA" or abs(mm(t.GetWidth(pcbnew.F_Cu)) - 0.6) > 1e-3:
        continue
    tot += 1
    x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
    fl = [b.GetLayerName(L) for L in layers if not f(cu[L], t.GetNetname(), x, y, 0.3)]
    if fl:
        bad += 1
        print("refused %-10s (%.3f,%.3f) on %s" % (t.GetNetname().split("/")[-1][:10], x, y, " ".join(fl)))
print("0.60 vias %d; the rule refuses %d" % (tot, bad))
