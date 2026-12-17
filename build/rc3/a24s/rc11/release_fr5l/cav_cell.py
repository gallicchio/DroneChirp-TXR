"""cav_cell.py PCB_JSON X Y [NET] (pod agent 24): the GND masks (sim/pi geom, as cavity.py builds them) on In2/In3/In4 in the 5x5
cells round (X, Y) (extract frame), and NET's own copper on In3 near it (tracks, via sizes)."""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.expanduser("~/pcbs/DroneChirp-TXR/sim/pi"))
import stack as S
from geom import Board
B = Board(sys.argv[1]); g = B.grid(0.25); X, Y = float(sys.argv[2]), float(sys.argv[3]); net = sys.argv[4] if len(sys.argv) > 4 else None
i0, j0 = g.ij(X, Y)
for l in ("In2.Cu", "In3.Cu", "In4.Cu"):
    m = B.mask(g, "GND", l, pads=False, vias=False)
    print(l, "GND (rows y, cols x; via cell centre marked *):")
    for di in range(-2, 3):
        print("   " + " ".join(("#" if m[i0 + di, j0 + dj] else ".") + ("*" if (di, dj) == (0, 0) else " ") for dj in range(-2, 3)))
if net:
    for n, vs in B.vias.items():
        if n.split("/")[-1] == net:
            for v in vs:
                if math.hypot(v[0] - X, v[1] - Y) < 1.0: print("  via", n.split("/")[-1], v)
    for k in ("tracks", "segments"):
        T = getattr(B, k, None)
        if isinstance(T, dict):
            for (n, l), segs in T.items() if isinstance(next(iter(T), None), tuple) else []:
                pass
