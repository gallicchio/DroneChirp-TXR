"""bank_diff.py OLD.kicad_pcb NEW.kicad_pcb [x0 y0 x1 y1] [--fills]: copper differences inside a board region (board mm, default
channel B's bank, PL.BANK_KEEP's right-hand boxes: x 48.4-79, y 68.5-108.3): tracks and vias by net, items only in one
board (rounded to 0.01 mm), and GND vias.  --fills (Pod fix agent 7, 2026-11-27) adds the zone fills and footprints:
per layer and net, the filled area in the box in each board and the area filled in only one (mm2), and every
footprint whose place or turn differs, or which is in the box in one board only.  KiCad's python."""
import sys, pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
FILLS = "--fills" in sys.argv
sys.argv = [a for a in sys.argv if a != "--fills"]
box = tuple(map(float, sys.argv[3:7])) if len(sys.argv) > 6 else (48.4, 68.5, 79.0, 108.3)
def items(path):
    b = BF.load(path); mm = pcbnew.ToMM; out = set()
    inb = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            x, y = mm(t.GetPosition().x) - O, mm(t.GetPosition().y) - O
            if inb(x, y): out.add((n, "via", round(x, 2), round(y, 2)))
        else:
            a = (round(mm(t.GetStart().x) - O, 2), round(mm(t.GetStart().y) - O, 2))
            c = (round(mm(t.GetEnd().x) - O, 2), round(mm(t.GetEnd().y) - O, 2))
            if inb(*a) or inb(*c):
                out.add((n, t.GetLayerName(), min(a, c), max(a, c), round(mm(t.GetWidth()), 3)))
    return out
A, B = items(sys.argv[1]), items(sys.argv[2])
onlyA, onlyB = A - B, B - A
nets = sorted({i[0] for i in onlyA | onlyB})
print("region x %.1f-%.1f, y %.1f-%.1f: %d items in the old, %d in the new; %d only in the old, %d only in the new" % (
    box[0], box[2], box[1], box[3], len(A), len(B), len(onlyA), len(onlyB)))
for n in nets:
    a = [i for i in onlyA if i[0] == n]; b = [i for i in onlyB if i[0] == n]
    print("  %-28s old-only %3d (vias %d)  new-only %3d (vias %d)" % (n[:28], len(a), sum(1 for i in a if i[1] == "via"),
                                                              len(b), sum(1 for i in b if i[1] == "via")))
for n in ("GND",):
    for i in sorted(onlyA):
        if i[0] == n: print("  old-only", i)
    for i in sorted(onlyB):
        if i[0] == n: print("  new-only", i)


def fills(path):
    b = BF.load(path); mm = pcbnew.ToMM
    clip = pcbnew.SHAPE_POLY_SET(); clip.NewOutline()
    for x, y in ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])):
        clip.Append(pcbnew.FromMM(x + O), pcbnew.FromMM(y + O))
    out = {}
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsFilled():
            continue
        for L in z.GetLayerSet().Seq():
            f = z.GetFilledPolysList(L).CloneDropTriangulation()
            f.BooleanIntersection(clip)
            key = (b.GetLayerName(L), z.GetNetname().split("/")[-1])
            if key in out:
                out[key].BooleanAdd(f)
            else:
                out[key] = f
    fps = {}
    for fp in b.GetFootprints():
        p = fp.GetPosition()
        x, y = mm(p.x) - O, mm(p.y) - O
        fps[fp.GetReference()] = (round(x, 3), round(y, 3), round(fp.GetOrientationDegrees(), 1), fp.IsFlipped(),
                                  box[0] <= x <= box[2] and box[1] <= y <= box[3])
    return out, fps


if FILLS:
    FA, PA = fills(sys.argv[1]); FB, PB = fills(sys.argv[2])
    print("  fills in the region (mm2: old, new, only in old, only in new):")
    for key in sorted(set(FA) | set(FB)):
        a = FA.get(key) or pcbnew.SHAPE_POLY_SET(); c = FB.get(key) or pcbnew.SHAPE_POLY_SET()
        ao = a.CloneDropTriangulation(); ao.BooleanSubtract(c)
        co = c.CloneDropTriangulation(); co.BooleanSubtract(a)
        da, dc = ao.Area() / 1e12, co.Area() / 1e12
        flag = "" if da < 0.01 and dc < 0.01 else "   <- differs"
        print("    %-7s %-24s %8.2f %8.2f %7.2f %7.2f%s" % (key[0], key[1][:24], a.Area() / 1e12, c.Area() / 1e12, da, dc, flag))
    moved = [r for r in sorted(set(PA) | set(PB)) if (PA.get(r) or PB.get(r))[4] or (PB.get(r) or PA.get(r))[4]
             if PA.get(r, (None,) * 4)[:4] != PB.get(r, (None,) * 4)[:4]]
    for r in moved:
        print("  footprint %s: old %s, new %s" % (r, PA.get(r, ("absent",))[:4], PB.get(r, ("absent",))[:4]))
    if not moved:
        print("  footprints in the region: none moved, added or removed")
