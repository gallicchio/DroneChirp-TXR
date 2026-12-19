"""dclk.py BOARD (E14, agent 23f; KiCad Python, reads only): per detector net, its tracks' total length by layer and its
vias; DCLK_T/DCLK_IN as the 5 GHz path from R1429.2 to U1405.1 (track length summed, vias counted)."""
import sys, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
NETS = ("DCLK_AC", "DCLK_T", "DCLK_IN", "DCLK_VINM", "DCLK_DECL", "DCLK_CRMS", "DCLK_DECLR", "DET_CLK")
L = collections.defaultdict(lambda: collections.defaultdict(float)); V = collections.Counter()
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n not in NETS: continue
    if t.Type() == pcbnew.PCB_VIA_T: V[n] += 1
    else: L[n][b.GetLayerName(t.GetLayer())] += mm(t.GetLength())
for n in NETS:
    print("  %-11s %5.2f mm (%s), %d vias" % (n, sum(L[n].values()), " ".join("%s %.2f" % (k, v) for k, v in sorted(L[n].items())), V[n]))
print("  5 GHz path R1429.2 -> U1405.1 (DCLK_T + DCLK_IN copper): %.2f mm, %d vias" % (
    sum(L["DCLK_T"].values()) + sum(L["DCLK_IN"].values()), V["DCLK_T"] + V["DCLK_IN"]))
