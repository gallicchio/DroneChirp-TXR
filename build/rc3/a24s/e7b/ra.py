"""ra.py BOARD REF_BOARD  (E7b; KiCad Python, run inside the scratch tree's guard): the v2 patch's gen/board.rule_areas
on BOARD in place: its BGA_FANOUT areas taken out, rule_areas(board, fps) run from the tree's patched gen/board.py, the
new areas compared to the old BGA_FANOUT (exactly, in nm) and to REF_BOARD's BGA_EXITS (addarea.py 5.0), then BOARD
saved.  Exit 1 on any difference.  (gen/board.py relaunches itself as a whole build at import unless
sys.argv holds --inside: ra.py sets it for the import only.)"""
import sys, os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "DroneChirp-ECP5")
sys.path.insert(0, os.path.join(T, "gen"))
import pcbnew
ARGS = sys.argv[1:]
sys.argv = [sys.argv[0], "--inside"]   # gen/board.py relaunches itself (a whole build) unless --inside is there
import board as GB
sys.argv = [sys.argv[0]] + ARGS
KEEP = []
def areas(b):
    out = {}
    for z in b.Zones():
        if z.GetIsRuleArea() and z.GetZoneName() in ("BGA_FANOUT", "BGA_EXITS"):
            o = z.Outline().Outline(0)
            pts = tuple(sorted((o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())))
            out.setdefault(z.GetZoneName(), set()).add((pts, z.GetLayerSet().Seq().size() if hasattr(z.GetLayerSet().Seq(), "size") else len(z.GetLayerSet().Seq())))
    return out
b = pcbnew.LoadBoard(sys.argv[1]); KEEP.append(b)
ref = areas(pcbnew.LoadBoard(sys.argv[2]))
old = areas(b)
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName() in ("BGA_FANOUT", "BGA_EXITS"):
        b.Remove(z); KEEP.append(z)
fps = {f.GetReference(): f for f in b.GetFootprints()}
GB.rule_areas(b, fps)
new = areas(b)
ok = new.get("BGA_FANOUT") == old.get("BGA_FANOUT") and new.get("BGA_EXITS") == ref.get("BGA_EXITS") and "BGA_EXITS" not in old
print("BGA_FANOUT as before:", new.get("BGA_FANOUT") == old.get("BGA_FANOUT"), "| BGA_EXITS as addarea 5.0:", new.get("BGA_EXITS") == ref.get("BGA_EXITS"),
      "| areas:", {k: len(v) for k, v in new.items()}, "| layers per area:", sorted(set(n for v in new.values() for _, n in v)))
for k, v in sorted(new.items()):
    for pts, n in sorted(v):
        xs = [pcbnew.ToMM(p[0]) for p in pts]; ys = [pcbnew.ToMM(p[1]) for p in pts]
        print("  %-10s (%.2f, %.2f)-(%.2f, %.2f) %d layers" % (k, min(xs), min(ys), max(xs), max(ys), n))
pcbnew.SaveBoard(sys.argv[1], b)
sys.exit(0 if ok else 1)
