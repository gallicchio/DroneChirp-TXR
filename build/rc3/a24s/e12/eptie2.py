"""eptie2.py BOARD (E12 ruling task 4, agent 23f; KiCad Python, reads only): direct contacts of each F.Cu ep_ties tie
at a B-side exposed-pad chip (shapes touching it on F: pads, vias, F tracks, F zone fills), and what touches the B pin
directly on B (B tracks, vias, B fills, the paddle)."""
import sys, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
pins, paddles = {}, {}
for f in b.GetFootprints():
    if not f.IsFlipped():
        continue
    ep = [p for p in f.Pads() if min(p.GetSizeX(), p.GetSizeY()) >= MM(1.5) and p.GetNetname() == "GND"]
    if ep:
        paddles[f.GetReference()] = ep
        for p in f.Pads():
            if p.GetNetname() == "GND" and p not in ep:
                pins[(p.GetPosition().x, p.GetPosition().y)] = (f.GetReference(), p)
near = lambda q, r, tol=MM(0.002): abs(q.x - r[0]) <= tol and abs(q.y - r[1]) <= tol
ftr = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.F_Cu and t.GetNetname() == "GND"]
def touching(shape, layer, skip):
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(layer) and p.GetEffectiveShape(layer).Collide(shape, 0):
                out.append("pad %s.%s(%s)" % (f.GetReference(), p.GetNumber(), p.GetNetname().split('/')[-1][:10]))
    for t in b.GetTracks():
        u = t.m_Uuid.AsString()
        if u in skip or not t.IsOnLayer(layer):
            continue
        if t.GetEffectiveShape(layer).Collide(shape, 0):
            out.append("%s(%.2f,%.2f %s)" % ("via" if t.Type() == pcbnew.PCB_VIA_T else "trk", mm(t.GetStart().x), mm(t.GetStart().y), t.GetNetname().split('/')[-1][:10]))
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer):
            continue
        fp = z.GetFilledPolysList(layer)
        if fp.OutlineCount() and fp.Collide(shape, 0):
            out.append("fill %s(%s)" % (z.GetNetname().split('/')[-1][:10], z.GetZoneName() or "-"))
    return out
for t in ftr:
    for end, other in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
        hit = [k for k in pins if near(end, k)]
        if not hit:
            continue
        ref, pad = pins[hit[0]]
        seg2 = [u for u in ftr if u is not t and (near(u.GetStart(), (other.x, other.y)) or near(u.GetEnd(), (other.x, other.y)))][:1]
        segs = [t] + seg2; skip = {s.m_Uuid.AsString() for s in segs}
        on_f = sorted(set(x for s in segs for x in touching(s.GetEffectiveShape(pcbnew.F_Cu), pcbnew.F_Cu, skip)))
        on_b = sorted(set(touching(pad.GetEffectiveShape(pcbnew.B_Cu), pcbnew.B_Cu, set())) - {"pad %s.%s(GND)" % (ref, pad.GetNumber())})
        print("%s.%s at (%.3f,%.3f): F tie %d seg, %.2f mm | on F it touches: %s | the B pin touches on B: %s" %
              (ref, pad.GetNumber(), mm(end.x), mm(end.y), len(segs), sum(mm(s.GetLength()) for s in segs), ", ".join(on_f) or "nothing", ", ".join(on_b) or "nothing"))
