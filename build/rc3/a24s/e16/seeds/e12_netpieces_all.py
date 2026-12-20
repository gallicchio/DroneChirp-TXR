"""netpieces_all.py BOARD OUT.json (E12, agent 23f; KiCad Python, reads only): netpieces.py's piece count for every net,
each piece as its sorted pad list (pieces with no pad are counted apart: 'bare')."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); b.BuildConnectivity(); c = b.GetConnectivity()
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
        u = it.m_Uuid.AsString()
        if u in seen:
            continue
        grp = [it] + [g for g in c.GetConnectedItems(it) if g.GetNetname() == net]
        for g in grp:
            seen.add(g.m_Uuid.AsString())
        pads = sorted({"%s.%s" % (g.GetParentFootprint().GetReference(), g.GetNumber()) for g in grp if g.GetClass() == "PAD"})
        if pads:
            pieces.append(pads)
        else:
            bare += 1
    out[net.split("/")[-1]] = {"pieces": sorted(pieces), "bare": bare}
json.dump(out, open(sys.argv[2], "w"))
print("nets", len(out), "in pieces", sum(1 for v in out.values() if len(v["pieces"]) > 1))
