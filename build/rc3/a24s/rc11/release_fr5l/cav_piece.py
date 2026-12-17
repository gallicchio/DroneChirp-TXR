"""cav_piece.py PCB_JSON (pod agent 24, 2026-12-16): sim/pi/cavity.py's In2-In4 region (imported, unchanged), its connected
pieces, and for each fast via in it: the piece's cells, area, bounding box, ground-via shorts, and the static C (eps A/d)
with its 1/(wC) at the clocks, against cavity.py's driven |Z|; plus what bounds the piece on In3 (the copper in it)."""
import sys, os, math, json
import numpy as np
from scipy import ndimage
M = os.path.expanduser("~/pcbs/DroneChirp-TXR")
sys.path.insert(0, M + "/sim/pi")
import cavity as CV, stack as S
from geom import Board
B = Board(sys.argv[1]); g = B.grid(0.25)
for la, lb, region in CV.cavities(B, g):
    if (la, lb) != ("In2.Cu", "In4.Cu"):
        continue
    d = S.gap(la, lb)
    sh = CV.shorts(B, g, la, lb, region)
    lab, n = ndimage.label(region & ~sh)
    print("%s-%s: d %.3f mm, %d cells (%.1f mm2), %d pieces, %d ground-via cells" % (la, lb, d, region.sum(), region.sum() * 0.0625, n, sh.sum()))
    for name, x, y in CV.fast_vias(B, la, lb):
        i, j = g.ij(x, y)
        if not (g.inside(i, j) and region[i, j] and not sh[i, j]):
            continue
        k = lab[i, j]; m = lab == k
        ii, jj = np.nonzero(m)
        xs = [g.xy(a, b) for a, b in zip(ii, jj)]
        px, py = [p[0] for p in xs], [p[1] for p in xs]
        # shorts touching the piece (4-neighbour)
        grow = ndimage.binary_dilation(m)
        nsh = int((grow & sh).sum())
        C = S.EPS0 * S.ER * (m.sum() * 0.25e-3 ** 2) / (d * 1e-3)
        print("  via %s@%.1f,%.1f: piece %d cells = %.3f mm2, x %.2f..%.2f y %.2f..%.2f, %d ground-via cells beside it; C = eps A/d = %.2f fF -> 1/(wC) %s ohm" % (
            name, x, y, m.sum(), m.sum() * 0.0625, min(px), max(px), min(py), max(py), nsh, C * 1e15,
            ", ".join("%.0f" % (1 / (2 * math.pi * f * C)) for f in (3.75e9, 7.5e9, 11.25e9))))
        # In3's copper in/next to the piece: which nets' zones/tracks clear the In3 GND fill there
        for net, vs in B.vias.items():
            for (vx, vy, dr, dia, t, b) in vs:
                if min(px) - 0.5 <= vx <= max(px) + 0.5 and min(py) - 0.5 <= vy <= max(py) + 0.5:
                    print("     via %s (%.2f, %.2f) d %.2f %s-%s" % (net.split("/")[-1], vx, vy, dia, t, b))
