"""eptie3.py BOARD (E12, agent 23f; KiCad Python, reads only): for every GND pin (not the paddle) of a B-side
exposed-pad chip: the B.Cu GND tracks that start on it (an ep_ties tie on B), whether that tie also touches the paddle,
any F.Cu GND track starting at the pin's spot (an old F tie), and whether the pin is in the board's largest GND piece."""
import sys, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); b.BuildConnectivity(); c = b.GetConnectivity()
gnd = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "GND"]
best = set()
seen = set()
for p in gnd:
    if p.m_Uuid.AsString() in seen:
        continue
    grp = {g.m_Uuid.AsString() for g in c.GetConnectedItems(p)} | {p.m_Uuid.AsString()}
    seen |= grp
    if len(grp) > len(best):
        best = grp
trk = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == "GND"]
for f in b.GetFootprints():
    if not f.IsFlipped():
        continue
    ep = [p for p in f.Pads() if min(p.GetSizeX(), p.GetSizeY()) >= MM(1.5) and p.GetNetname() == "GND"]
    if not ep:
        continue
    for p in f.Pads():
        if p.GetNetname() != "GND" or p in ep:
            continue
        q = p.GetPosition()
        at = lambda t: any(abs(e.x - q.x) <= MM(0.002) and abs(e.y - q.y) <= MM(0.002) for e in (t.GetStart(), t.GetEnd()))
        bt = [t for t in trk if t.GetLayer() == pcbnew.B_Cu and at(t)]
        ft = [t for t in trk if t.GetLayer() == pcbnew.F_Cu and at(t)]
        # the tie's second segment: a B GND track from the first one's far end
        reach = False
        for t in bt:
            far = t.GetEnd() if abs(t.GetStart().x - q.x) <= MM(0.002) and abs(t.GetStart().y - q.y) <= MM(0.002) else t.GetStart()
            segs = [t] + [u for u in trk if u is not t and u.GetLayer() == pcbnew.B_Cu and any(abs(e.x - far.x) <= MM(0.002) and abs(e.y - far.y) <= MM(0.002) for e in (u.GetStart(), u.GetEnd()))]
            reach |= any(e.GetEffectiveShape(pcbnew.B_Cu).Collide(s.GetEffectiveShape(pcbnew.B_Cu), 0) for e in ep for s in segs)
        print("%s.%s (%.3f,%.3f): B tie %s%s | F track at the pin %d | in the main GND piece: %s" % (
            f.GetReference(), p.GetNumber(), mm(q.x), mm(q.y), len(bt), " (reaches the paddle)" if reach else "", len(ft), p.m_Uuid.AsString() in best))
