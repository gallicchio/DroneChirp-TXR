"""eptie.py BOARD MODE OUT.json (E12 ruling task 4, agent 23f; KiCad Python, reads only, writes OUT.json): the F.Cu ties
gen/routes.ep_ties laid from GND pins of B-side exposed-pad chips.  MODE base: the board's zones refilled as they are;
noties: the ties deleted, then refilled; bties: each tie moved to B.Cu where it clears every other net's B copper by
the board's clearance (else dropped), then refilled.  Prints each tie's contacts (base) and writes every net's pieces
after the refill (as netpieces_all.py) for npdiff.py."""
import sys, json, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); mode = sys.argv[2]
CLR = b.GetDesignSettings().m_MinClearance
pins, paddles = {}, {}
for f in b.GetFootprints():
    if not f.IsFlipped():
        continue
    ep = [p for p in f.Pads() if min(p.GetSizeX(), p.GetSizeY()) >= MM(1.5) and p.GetNetname() == "GND"]
    if not ep:
        continue
    paddles[f.GetReference()] = ep
    for p in f.Pads():
        if p.GetNetname() == "GND" and p not in ep:
            pins[(p.GetPosition().x, p.GetPosition().y)] = (f.GetReference(), p)
def near(q, r, tol=MM(0.002)):
    return abs(q.x - r[0]) <= tol and abs(q.y - r[1]) <= tol
ties = []
ftr = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.F_Cu and t.GetNetname() == "GND"]
for t in ftr:
    for end, other in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
        hit = [k for k in pins if near(end, k)]
        if hit:
            ref, pad = pins[hit[0]]
            seg2 = [u for u in ftr if u is not t and (near(u.GetStart(), (other.x, other.y)) or near(u.GetEnd(), (other.x, other.y)))]
            ties.append((ref, pad, [t] + seg2[:1]))
b.BuildConnectivity(); c = b.GetConnectivity()
def name(g):
    if g.GetClass() == "PAD":
        return "pad %s.%s" % (g.GetParentFootprint().GetReference(), g.GetNumber())
    if g.GetClass() == "PCB_VIA":
        return "via (%.2f,%.2f)" % (mm(g.GetPosition().x), mm(g.GetPosition().y))
    if g.GetClass() == "ZONE":
        return "zone %s %s" % (g.GetZoneName() or "-", b.GetLayerName(g.GetLayer()))
    return "%s trk" % g.GetLayerName()
if mode == "base":
    print("B-side EP chips with GND pins:", sorted(paddles))
    for ref, pad, segs in ties:
        ids = {s.m_Uuid.AsString() for s in segs}
        con = sorted({name(g) for s in segs for g in c.GetConnectedItems(s) if g.m_Uuid.AsString() not in ids})
        pc = {g.m_Uuid.AsString() for g in c.GetConnectedItems(pad)}
        on_pad = any(s.m_Uuid.AsString() in pc for s in segs)
        ep_joined = any(e.m_Uuid.AsString() in pc for e in paddles[ref])
        pts = [(round(mm(s.GetStart().x), 3), round(mm(s.GetStart().y), 3), round(mm(s.GetEnd().x), 3), round(mm(s.GetEnd().y), 3)) for s in segs]
        print("tie %s.%s %s: touches %s | pin touches tie: %s | pin joined to its paddle: %s" %
              (ref, pad.GetNumber(), pts, ", ".join(con) or "nothing", on_pad, ep_joined))
    print("ties found: %d" % len(ties))
elif mode in ("noties", "bties"):
    for ref, pad, segs in ties:
        new = []
        for s in segs:
            if mode == "bties":
                n = pcbnew.PCB_TRACK(b); n.SetStart(s.GetStart()); n.SetEnd(s.GetEnd()); n.SetWidth(s.GetWidth())
                n.SetLayer(pcbnew.B_Cu); n.SetNet(s.GetNet()); new.append(n)
            b.Remove(s)
        if mode == "bties":
            ok = True
            for n in new:
                sh = n.GetEffectiveShape(pcbnew.B_Cu)
                for f in b.GetFootprints():
                    for p in f.Pads():
                        if p.GetNetname() != "GND" and p.IsOnLayer(pcbnew.B_Cu) and p.GetEffectiveShape(pcbnew.B_Cu).Collide(sh, CLR):
                            ok = False; print("  B tie %s.%s blocked by pad %s.%s %s" % (ref, pad.GetNumber(), f.GetReference(), p.GetNumber(), p.GetNetname()))
                for t in b.GetTracks():
                    if t.GetNetname() != "GND" and t.IsOnLayer(pcbnew.B_Cu) and t.GetEffectiveShape(pcbnew.B_Cu).Collide(sh, CLR):
                        ok = False; print("  B tie %s.%s blocked by %s %s" % (ref, pad.GetNumber(), name(t), t.GetNetname()))
            if ok:
                for n in new:
                    b.Add(n)
            print("tie %s.%s on B: %s" % (ref, pad.GetNumber(), "laid" if ok else "not laid (blocked)"))
    print("ties %s: %d" % (mode, len(ties)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity(); c = b.GetConnectivity()
by = {}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname():
            by.setdefault(p.GetNetname(), []).append(p)
for t in b.GetTracks():
    if t.GetNetname():
        by.setdefault(t.GetNetname(), []).append(t)
for z in b.Zones():
    if z.GetNetname() and not z.GetIsRuleArea():
        by.setdefault(z.GetNetname(), []).append(z)
out = {}
for net, items in by.items():
    seen = set(); pieces = []; bare = 0
    for it in items:
        if it.m_Uuid.AsString() in seen:
            continue
        grp = [it] + [g for g in c.GetConnectedItems(it) if g.GetNetname() == net]
        seen.update(g.m_Uuid.AsString() for g in grp)
        pads = sorted({"%s.%s" % (g.GetParentFootprint().GetReference(), g.GetNumber()) for g in grp if g.GetClass() == "PAD"})
        if pads:
            pieces.append(pads)
        else:
            bare += 1
    out[net.split("/")[-1]] = {"pieces": sorted(pieces), "bare": bare}
json.dump(out, open(sys.argv[3], "w"))
print("refilled; nets %d, in pieces %d, GND pieces %d" % (len(out), sum(1 for v in out.values() if len(v["pieces"]) > 1), len(out["GND"]["pieces"])))
