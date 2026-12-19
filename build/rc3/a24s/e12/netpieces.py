"""netpieces.py BOARD NET (E11, agent 23f; KiCad Python, reads only): NET's connected pieces by KiCad's connectivity, each
with its pads and the box of its tracks and vias (page mm)."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]; mm = pcbnew.ToMM
net = next((n for n in b.GetNetsByName().keys() if str(n) == net or str(n).split("/")[-1] == net), net); net = str(net)
b.BuildConnectivity(); c = b.GetConnectivity()
items = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net] + \
        [t for t in b.GetTracks() if t.GetNetname() == net] + [z for z in b.Zones() if z.GetNetname() == net and not z.GetIsRuleArea()]
seen = {}; pieces = []
for it in items:
    if it.m_Uuid.AsString() in seen:
        continue
    grp = [it] + list(c.GetConnectedItems(it))
    grp = [g for g in grp if g.GetNetname() == net]
    k = len(pieces); pieces.append(grp)
    for g in grp:
        seen.setdefault(g.m_Uuid.AsString(), k)
print("%s: %d pieces" % (net, len(pieces)))
for k, grp in enumerate(pieces):
    pads = sorted({"%s.%s" % (g.GetParentFootprint().GetReference(), g.GetNumber()) for g in grp if g.GetClass() == "PAD"})
    cu = [g for g in grp if g.GetClass() in ("PCB_TRACK", "PCB_VIA", "PCB_ARC")]
    zs = sorted({"%s %s" % (g.GetZoneName() or "-", b.GetLayerName(g.GetFirstLayer())) for g in grp if g.GetClass() == "ZONE"})
    if cu:
        bb = [mm(min(g.GetBoundingBox().GetLeft() for g in cu)), mm(min(g.GetBoundingBox().GetTop() for g in cu)),
              mm(max(g.GetBoundingBox().GetRight() for g in cu)), mm(max(g.GetBoundingBox().GetBottom() for g in cu))]
    else:
        bb = []
    print("  piece %d: %d pads, %d tracks/vias, zones %s, box %s\n     %s" % (k, len(pads), len(cu), zs, ["%.1f" % v for v in bb], " ".join(pads[:40]) + (" ..." if len(pads) > 40 else "")))
