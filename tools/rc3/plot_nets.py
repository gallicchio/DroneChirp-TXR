"""plot_nets.py PCB.json NET[,NET...] x0 y0 x1 y1 OUT.png [--layers F.Cu,In2.Cu,...] -- (Pod layout agent 10, 2026-12-01)
a look at some nets' copper in a box, one panel a copper layer: the named nets in colour (tracks, vias, fills, pads), every
other net's copper in grey, the outline and slots in black.  Reads sim/pi/extract.py's JSON (design frame: board + 25);
the box and the axes are board mm.  For designing and showing RC3's planned supplies."""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

a = sys.argv[1:]
lay = ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
if "--layers" in a:
    k = a.index("--layers"); lay = a[k + 1].split(","); del a[k:k + 2]
src, nets, x0, y0, x1, y1, out = a[0], a[1].split(","), *map(float, a[2:6]), a[6]
d = json.load(open(src))
O = 25.0
short = lambda n: n.split("/")[-1]
col = {n: c for n, c in zip(nets, ["tab:red", "tab:blue", "tab:green", "tab:orange", "tab:purple", "tab:brown",
                                    "tab:pink", "tab:cyan", "tab:olive"])}
fig, axs = plt.subplots(1, len(lay), figsize=(4.2 * len(lay), 4.2 * (y1 - y0) / (x1 - x0) + 0.8), squeeze=False)
for ax, L in zip(axs[0], lay):
    ax.set_title(L)
    for z in d["zones"]:
        if z["layer"] != L:
            continue
        c = col.get(short(z["net"]))
        for poly in z["polys"]:
            ax.add_patch(Polygon([(x - O, y - O) for x, y in poly[0]], closed=True, fc=c or "0.88", ec="none",
                                 alpha=0.55 if c else 1.0, zorder=1 if not c else 2))
    for t in d["tracks"]:
        if t[1] != L:
            continue
        c = col.get(short(t[0]))
        ax.plot([t[2] - O, t[4] - O], [t[3] - O, t[5] - O], color=c or "0.55", lw=max(0.4, t[6] * 72 * 4.2 / (x1 - x0) / 25.4 * 25.4 / 4),
                solid_capstyle="round", zorder=3 if c else 2)
    for v in d["vias"]:
        c = col.get(short(v[0]))
        ax.add_patch(plt.Circle((v[1] - O, v[2] - O), v[4] / 2, fc=c or "0.45", ec="k", lw=0.2, zorder=4))
    for p in d["pads"]:
        if L not in p["layers"] and not ("*.Cu" in p["layers"]):
            continue
        c = col.get(short(p["net"]))
        ax.add_patch(Polygon([(x - O, y - O) for x, y in p["poly"]], closed=True, fc=c or "none", ec=c or "0.3", lw=0.3,
                             alpha=0.8, zorder=5))
    for ring in [r for grp in d["outline"] for r in (grp if grp and isinstance(grp[0][0], list) else [grp])]:
        xs, ys = zip(*[(x - O, y - O) for x, y in ring])
        ax.plot(xs + xs[:1], ys + ys[:1], "k-", lw=0.8, zorder=6)
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.tick_params(labelsize=6)
    ax.grid(True, lw=0.2)
for n, c in col.items():
    axs[0][0].plot([], [], color=c, lw=3, label=n)
axs[0][0].legend(fontsize=6, loc="lower left")
fig.suptitle("%s: %s, board mm (x %.0f-%.0f, y %.0f-%.0f)" % (d["pcb"].split("/")[-1], ", ".join(nets), x0, x1, y0, y1), fontsize=8)
fig.tight_layout()
fig.savefig(out, dpi=170)
print("plot_nets: " + out)
