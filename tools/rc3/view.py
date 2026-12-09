#!/usr/bin/env python3
"""view.py BOARD x0 y0 x1 y1 OUT.png [--nets NET,NET...] [--layers F.Cu,In2.Cu,In3.Cu,B.Cu] [--title TEXT]
-- (Pod layout agent 15, 2026-12-08) a look at a box of a board, board mm (from the outline's top-left corner): one
panel a copper layer, every track, via and pad in grey, the named nets in colour, each footprint's courtyard and
reference on its own face's panels (F parts on F.Cu, B parts on B.Cu, both faces' outlines faint on the inner layers).
Reads the board with KiCad's Python (a JSON dump), draws with the system's matplotlib."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DUMP = r'''
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6]); mm = pcbnew.ToMM
ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
inb = lambda x, y, m=2.0: x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
P = lambda v: (round(mm(v.x) - OX, 3), round(mm(v.y) - OY, 3))
L = {pcbnew.F_Cu: "F.Cu", pcbnew.In1_Cu: "In1.Cu", pcbnew.In2_Cu: "In2.Cu", pcbnew.In3_Cu: "In3.Cu", pcbnew.In4_Cu: "In4.Cu", pcbnew.B_Cu: "B.Cu"}
out = dict(tracks=[], vias=[], pads=[], fps=[], edges=[])
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        x, y = P(t.GetPosition())
        if inb(x, y):
            out["vias"].append((x, y, mm(t.GetWidth(pcbnew.F_Cu)), n))
    elif t.GetLayer() in L:
        a, c = P(t.GetStart()), P(t.GetEnd())
        if inb(*a) or inb(*c):
            out["tracks"].append((L[t.GetLayer()], a, c, mm(t.GetWidth()), n))
for fp in b.GetFootprints():
    x, y = P(fp.GetPosition())
    if not inb(x, y, 4):
        continue
    side = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd)
    poly = []
    if cy.OutlineCount():
        o = cy.Outline(0); poly = [P(o.CPoint(i)) for i in range(o.PointCount())]
    out["fps"].append((fp.GetReference(), side, x, y, poly))
    for p in fp.Pads():
        lays = [L[l] for l in L if p.IsOnLayer(l)]
        s = p.GetEffectivePolygon(pcbnew.F_Cu if "F.Cu" in lays else pcbnew.B_Cu, pcbnew.ERROR_INSIDE)
        if s.OutlineCount():
            o = s.Outline(0)
            out["pads"].append((lays, [P(o.CPoint(i)) for i in range(o.PointCount())], p.GetNetname().split("/")[-1],
                                "%s.%s" % (fp.GetReference(), p.GetNumber())))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE":
        try:
            out["edges"].append([P(q) for q in d.GetCorners()] if d.GetShape() == pcbnew.SHAPE_T_RECT else [P(d.GetStart()), P(d.GetEnd())])
        except Exception:
            pass
json.dump(out, open(sys.argv[6], "w"))
'''
def main():
    a = sys.argv[1:]
    opt = {}
    for k in ("--nets", "--layers", "--title"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    board, (x0, y0, x1, y1), png = a[0], map(float, a[1:5]), a[5]
    nets = [n for n in opt.get("--nets", "").split(",") if n]
    lays = opt.get("--layers", "F.Cu,In2.Cu,In3.Cu,B.Cu").split(",")
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import kienv
    with tempfile.TemporaryDirectory() as d:
        s, js = os.path.join(d, "dump.py"), os.path.join(d, "g.json")
        open(s, "w").write(DUMP)
        subprocess.run(kienv.python() + [s, os.path.abspath(board), str(x0), str(y0), str(x1), str(y1), js],
                       check=True, capture_output=True)
        g = json.load(open(js))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Circle
    cols = ["tab:red", "tab:blue", "tab:green", "tab:orange", "tab:purple", "tab:brown", "tab:pink", "tab:cyan",
            "tab:olive", "gold", "lime", "navy"]
    col = {n: cols[i % len(cols)] for i, n in enumerate(nets)}
    nc = 2 if len(lays) > 2 else len(lays)
    nr = (len(lays) + nc - 1) // nc
    pw = 9.0                                      # inches a panel across
    ph = pw * (y1 - y0) / max(1.0, (x1 - x0))
    fig, axs = plt.subplots(nr, nc, figsize=(pw * nc, ph * nr + 0.9), squeeze=False)
    for ax in axs.flat[len(lays):]:
        ax.axis("off")
    for ax, L in zip(axs.flat, lays):
        ax.set_title(L, fontsize=9)
        for lays_, poly, n, nm in g["pads"]:
            if L in lays_:
                c = col.get(n)
                ax.add_patch(Polygon(poly, closed=True, fc=c or "0.75", ec="none", alpha=0.9 if c else 0.8, zorder=3 if c else 1))
        for l_, a_, b_, wd, n in g["tracks"]:
            if l_ == L:
                c = col.get(n)
                ax.plot([a_[0], b_[0]], [a_[1], b_[1]], color=c or "0.55", lw=max(0.5, wd * 72 * pw / (x1 - x0)),
                        solid_capstyle="round", zorder=4 if c else 2, alpha=0.95 if c else 0.7)
        for x, y, dia, n in g["vias"]:
            c = col.get(n)
            ax.add_patch(Circle((x, y), dia / 2, fc=c or "0.35", ec="k" if c else "none", lw=0.3, zorder=5 if c else 2))
        for ref, side, x, y, poly in g["fps"]:
            own = (side == "F" and L == "F.Cu") or (side == "B" and L == "B.Cu")
            if poly:
                ax.add_patch(Polygon(poly, closed=True, fill=False, ec="tab:gray" if own else "0.85", lw=0.5 if own else 0.3,
                                     zorder=6))
            if own and x0 <= x <= x1 and y0 <= y <= y1:
                ax.text(x, y, ref, fontsize=5.5, ha="center", va="center", zorder=7, color="k")
        for e in g["edges"]:
            xs, ys = zip(*(e + [e[0]] if len(e) > 2 else e))
            ax.plot(xs, ys, color="k", lw=0.8, zorder=8)
        ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.tick_params(labelsize=6)
        ax.grid(True, lw=0.2, alpha=0.5)
    if nets:
        from matplotlib.lines import Line2D
        fig.legend([Line2D([0], [0], color=col[n], lw=3) for n in nets], nets, loc="lower center", ncol=min(6, len(nets)),
                   fontsize=7, frameon=False)
    fig.suptitle(opt.get("--title", os.path.basename(board)) + "  (board mm)", fontsize=9)
    fig.tight_layout(rect=(0, 0.05 if nets else 0, 1, 0.96))
    fig.savefig(png, dpi=170)
    print("view.py ->", png)


main()
