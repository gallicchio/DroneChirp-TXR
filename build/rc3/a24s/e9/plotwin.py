"""plotwin.py IN.json OUT.png [MARK_X MARK_Y ...] (E9, agent 23f; em python): the dumped items, one colour per net
(fills pale), points marked."""
import sys, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = d["win"]
nets = sorted({it["net"] for it in d["items"]})
cmap = plt.get_cmap("tab10")
col = {n: cmap(i % 10) for i, n in enumerate(nets)}
fig, ax = plt.subplots(figsize=(7, 7 * (y1 - y0) / (x1 - x0)))
for it in sorted(d["items"], key=lambda it: it["kind"] != "fill"):
    for p in it["polys"]:
        ax.add_patch(Polygon(p, closed=True, fc=col[it["net"]], ec="k", lw=0.3, alpha=0.25 if it["kind"] == "fill" else 0.6))
    if it["kind"] == "pad" and it["polys"]:
        xs = [q[0] for q in it["polys"][0]]; ys = [q[1] for q in it["polys"][0]]
        ax.text(sum(xs) / len(xs), sum(ys) / len(ys), it["desc"], fontsize=6, ha="center")
m = [float(v) for v in sys.argv[3:]]
for i in range(0, len(m) - 1, 2):
    ax.plot(m[i], m[i + 1], "rx", ms=8)
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal")
ax.legend(handles=[plt.Line2D([], [], color=col[n], lw=4, label=n.split("/")[-1][:20]) for n in nets], fontsize=6, loc="upper right")
ax.set_title("%s %s" % (d["layer"], sys.argv[1].split("/")[-1]), fontsize=8)
fig.savefig(sys.argv[2], dpi=110); print(sys.argv[2])
