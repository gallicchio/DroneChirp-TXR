"""plotgeo.py GEO.json OUT.png X0 Y0 X1 Y1 LAYER [HILITE_NET...] (E12, agent 23f; em python): one copper layer (B.Cu or
F.Cu) with its side's pads, all vias, non-GND zone outlines dashed; HILITE nets coloured, labels on pads."""
import sys, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
g = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[3:7]); L = sys.argv[7]; hl = sys.argv[8:]
cols = ["tab:red", "tab:blue", "tab:green", "tab:purple", "tab:orange", "tab:brown"]
col = lambda n: cols[hl.index(n) % len(cols)] if n in hl else ("0.75" if n == "GND" else "0.45")
fig, ax = plt.subplots(figsize=(12, 12 * (y1 - y0) / (x1 - x0)))
side = L[0]
for z in g["zones"]:
    ax.add_patch(Polygon(z["pts"], fill=False, ls="--", lw=1.0, ec=col(z["net"])))
    cx = sum(p[0] for p in z["pts"]) / len(z["pts"]); cy = sum(p[1] for p in z["pts"]) / len(z["pts"])
    if x0 < cx < x1 and y0 < cy < y1:
        ax.text(cx, cy, "%s %s" % (z["name"], z["layer"]), fontsize=7, color=col(z["net"]))
for p in g["pads"]:
    if p["side"] != side and not p["th"]:
        continue
    ax.add_patch(Polygon(p["pts"], fc=col(p["net"]), alpha=0.6, ec="k", lw=0.3))
    cx = sum(q[0] for q in p["pts"]) / len(p["pts"]); cy = sum(q[1] for q in p["pts"]) / len(p["pts"])
    if x0 < cx < x1 and y0 < cy < y1:
        ax.text(cx, cy, p["ref"], fontsize=5, ha="center", va="center")
for t in g["trk"]:
    if t["layer"] != L:
        continue
    ax.plot([t["a"][0], t["b"][0]], [t["a"][1], t["b"][1]], color=col(t["net"]), lw=t["w"] * 72 * 12 / (x1 - x0) / 1.0 * 0.9 / 1.0 * 0.6 * 1.6, solid_capstyle="round", alpha=0.85)
for v in g["via"]:
    ax.add_patch(Circle(v["at"], v["d"] / 2, fc=col(v["net"]), ec="k", lw=0.5))
    ax.text(v["at"][0], v["at"][1] - 0.25, v["net"][:10], fontsize=5, ha="center")
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(True, lw=0.2); ax.set_title("%s %s" % (sys.argv[1], L))
fig.savefig(sys.argv[2], dpi=110, bbox_inches="tight")
