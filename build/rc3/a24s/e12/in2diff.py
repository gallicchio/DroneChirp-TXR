import sys, pcbnew, collections
def items(f, x0, y0, x1, y1):
    b = pcbnew.LoadBoard(f); out = set()
    for t in b.GetTracks():
        if b.GetLayerName(t.GetLayer()) != "In2.Cu" and t.GetClass() != "PCB_VIA": continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); pts = [p]
            if not t.IsOnLayer(b.GetLayerID("In2.Cu")): continue
        else: pts = [t.GetStart(), t.GetEnd()]
        if any(x0 <= pcbnew.ToMM(p.x) - 30 <= x1 and y0 <= pcbnew.ToMM(p.y) - 97 <= y1 for p in pts):
            out.add((t.GetNetname().split("/")[-1], t.GetClass(), tuple((round(pcbnew.ToMM(p.x) - 30, 2), round(pcbnew.ToMM(p.y) - 97, 2)) for p in pts)))
    zs = collections.Counter()
    for z in b.Zones():
        if z.IsOnLayer(b.GetLayerID("In2.Cu")):
            bb = z.GetBoundingBox()
            if pcbnew.ToMM(bb.GetRight()) - 30 >= x0 and pcbnew.ToMM(bb.GetLeft()) - 30 <= x1 and pcbnew.ToMM(bb.GetBottom()) - 97 >= y0 and pcbnew.ToMM(bb.GetTop()) - 97 <= y1:
                zs[(z.GetNetname().split("/")[-1] or "-", "rule" if z.GetIsRuleArea() else "pour", z.GetZoneName())] += 1
    return out, zs
x0, y0, x1, y1 = map(float, sys.argv[3:7])
A, za = items(sys.argv[1], x0, y0, x1, y1); B, zb = items(sys.argv[2], x0, y0, x1, y1)
for tag, S in (("only A", A - B), ("only B", B - A)):
    c = collections.Counter((n, k) for n, k, _ in S)
    print(tag, len(S), dict(c.most_common(12)))
print("zones A-B:", dict(za - zb), " B-A:", dict(zb - za))
