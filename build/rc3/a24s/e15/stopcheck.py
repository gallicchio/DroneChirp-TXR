"""stopcheck.py BOARD NP_VAR NP_BATCH LOG [BATCH_BOARD] (E15b stop rule, pod agent 24; KiCad python): the nets in more pieces on the
variant seed than on the batch's same seed (netpieces_all JSONs), each with its pads' least distance (pad centre to
centreline, mm) to draft b's moved trunk (the 11 B.Cu 1.5 mm segments of the U1419 hop only p15c has, netgraph) and
the old trunk (the 5 e13p has), and the log's walled-in / search lines for the net with their blockers.  A net with a pad
within 3 mm of the moved trunk, or walled by +3V3's planned track, is flagged for the stop rule.  With BATCH_BOARD: the
batch seed's routed copper of each such net on B.Cu (tracks; vias on every layer) whose edge comes within 0.16 mm of the
moved trunk's 1.5 mm copper (the trunk now lies where the batch routed it) is flagged too."""
import json, math, re, sys, pcbnew
MOVED = [(92.6, 55.6, 91.4, 56.8), (91.4, 56.8, 86.0, 56.8), (86.0, 56.8, 84.94, 55.74), (84.94, 55.74, 78.66, 49.46),
         (78.66, 49.46, 77.6, 48.4), (77.6, 48.4, 77.6, 44.9), (77.6, 44.9, 77.0, 44.3)]   # y 44.3 west of x 77.0 is in both
OLD = [(92.1, 55.6, 91.04, 54.54), (91.04, 54.54, 81.86, 45.36), (81.86, 45.36, 80.8, 44.3), (80.8, 44.3, 77.0, 44.3)]
def dseg(p, s):
    ax, ay, bx, by = s; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L)); return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)
bd, nv, nb, lg = sys.argv[1:5]; bb = sys.argv[5] if len(sys.argv) > 5 else None
V = json.load(open(nv)); B = json.load(open(nb)); log = open(lg).read().split("\n")
worse = sorted(n for n in V if len(V[n]["pieces"]) > len(B.get(n, {"pieces": [[]]})["pieces"]))
better = sorted(n for n in B if len(B[n]["pieces"]) > len(V.get(n, {"pieces": [[]]})["pieces"]))
b = pcbnew.LoadBoard(bd)
pads = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname().split("/")[-1]
        if n: pads.setdefault(n, []).append((fp.GetReference() + "." + p.GetNumber(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
def batch_hits(board, nets):
    out = {n: [] for n in nets}; LB = board.GetLayerID("B.Cu")
    for tr in board.GetTracks():
        n = tr.GetNetname().split("/")[-1]
        if n not in out: continue
        if tr.GetClass() == "PCB_VIA":
            c = (pcbnew.ToMM(tr.GetPosition().x), pcbnew.ToMM(tr.GetPosition().y)); r = pcbnew.ToMM(tr.GetWidth(tr.TopLayer())) / 2
            d = min(dseg(c, s) for s in MOVED) - 0.75 - r
        elif tr.GetLayer() == LB:
            a = (pcbnew.ToMM(tr.GetStart().x), pcbnew.ToMM(tr.GetStart().y)); e = (pcbnew.ToMM(tr.GetEnd().x), pcbnew.ToMM(tr.GetEnd().y)); r = pcbnew.ToMM(tr.GetWidth()) / 2
            d = min(min(dseg(a, s), dseg(e, s), dseg((s[0], s[1]), a + e), dseg((s[2], s[3]), a + e)) for s in MOVED) - 0.75 - r
        else: continue
        if d < 0.16: out[n].append("%s (%.2f,%.2f) gap %.2f" % ("via" if tr.GetClass() == "PCB_VIA" else "B track", pcbnew.ToMM(tr.GetPosition().x) if tr.GetClass() == "PCB_VIA" else pcbnew.ToMM(tr.GetStart().x), pcbnew.ToMM(tr.GetPosition().y) if tr.GetClass() == "PCB_VIA" else pcbnew.ToMM(tr.GetStart().y), d))
    return out
BH = batch_hits(pcbnew.LoadBoard(bb), worse) if bb else {}
print("nets in more pieces than the batch's same seed: %d; in fewer: %d (%s)" % (len(worse), len(better), " ".join(better)[:300]))
flag = 0
for n in worse:
    pp = pads.get(n, [])
    dm = min(((min(dseg((x, y), s) for s in MOVED), r) for r, x, y in pp), default=(99, "-"))
    do = min(((min(dseg((x, y), s) for s in OLD), r) for r, x, y in pp), default=(99, "-"))
    wl = [l.strip() for l in log if re.search(r"STAMP %s \[|walled in.*\b%s\b|neg %s:" % (re.escape(n), re.escape(n), re.escape(n)), l) and ("walled" in l or "budget" in l)]
    by3 = [l for l in wl if "+3V3(planned track)" in l]
    bh = BH.get(n, []); f = dm[0] <= 3.0 or bool(by3) or bool(bh)
    flag += f
    print("  %-22s pieces %d -> %d  pads %d; to the moved trunk %.2f mm (%s), to the old %.2f mm (%s)%s" % (
        n, len(B.get(n, {"pieces": [[]]})["pieces"]), len(V[n]["pieces"]), len(pp), dm[0], dm[1], do[0], do[1], "   <== FLAG" if f else ""))
    if bb: print("      batch routed copper within 0.16 mm of the moved trunk: %s" % ("; ".join(bh[:4]) if bh else "none"))
    for l in wl[:3]: print("      " + l[:230])
print("flagged for the stop rule: %d" % flag)
