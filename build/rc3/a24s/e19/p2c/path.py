import sys, os
sys.path.insert(0, "/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e19/idt/tree/sim")
from net_path import NetPaths
for f in sys.argv[1:]:
    N = NetPaths(f)
    G = N.graph("/P2C_CLK_P")
    try:
        p = N.path("/P2C_CLK_P", ("C137", "2"), ("U1001", "G2")); print(os.path.basename(f), "path OK,", len(p["pieces"]), "pieces")
    except ValueError as e:
        print(os.path.basename(f), "ERROR", e)
    sv = [e for e in G.edges if e["kind"] == "short_via"]
    for e in sv:
        a, b = e["n"]; print("   short_via", [tuple(round(c, 2) for c in G.nodes[x][:2]) + (G.nodes[x][3],) for x in (a, b)])
