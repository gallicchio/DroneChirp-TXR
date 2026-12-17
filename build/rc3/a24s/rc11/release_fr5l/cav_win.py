"""cav_win.py PCB_JSON X0 X1 Y0 Y1 (pod agent 24): GND masks on In2/In3/In4 (sim/pi geom, as cavity.py) over a window, side by
side; '#' ground, '.' bare; the In2-In4 region (In2 and In4 ground, In3 neither ground nor another zone) as 'o'."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.expanduser("~/pcbs/DroneChirp-TXR/sim/pi"))
from geom import Board
B = Board(sys.argv[1]); g = B.grid(0.25); x0, x1, y0, y1 = map(float, sys.argv[2:6])
m = {l: B.mask(g, "GND", l, pads=False, vias=False) for l in ("In2.Cu", "In3.Cu", "In4.Cu")}
oth = np.zeros_like(m["In3.Cu"])
for (net, l), polys in B.zones.items():
    if net != "GND" and l == "In3.Cu": oth |= B.raster_polys(g, polys)
reg = m["In2.Cu"] & m["In4.Cu"] & ~m["In3.Cu"] & ~oth
ia, ja = g.ij(x0, y0); ib, jb = g.ij(x1, y1)
print("rows y %.2f..%.2f, cols x %.2f..%.2f   In2 | In3 | In4 | region" % (y0, y1, x0, x1))
for i in range(min(ia, ib), max(ia, ib) + 1):
    row = []
    for mm in (m["In2.Cu"], m["In3.Cu"], m["In4.Cu"]):
        row.append("".join("#" if mm[i, j] else "." for j in range(min(ja, jb), max(ja, jb) + 1)))
    row.append("".join("o" if reg[i, j] else " " for j in range(min(ja, jb), max(ja, jb) + 1)))
    print("  y %6.2f  " % g.xy(i, ja)[1] + " | ".join(row))
