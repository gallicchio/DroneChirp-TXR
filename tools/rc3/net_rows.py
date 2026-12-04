"""net_rows.py BOARD NET[,NET...] [--box x0,y0,x1,y1] [--out FILE.json] -- (Pod layout agent 13, 2026-12-02) a routed
board's copper of some nets as planned-row tuples in gen/rc3_slow.json's form (line: router layer index 0 F, 1 In2, 2 B,
3 In3, board mm; via: its position and size), whole or only the items with an end inside the box.  KiCad's Python.
For freezing copper a good build found (the rails c5_s2 routed) as rows laid before the plan's lanes."""
import json, os, sys
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, M + "/gen")
import pcbnew                # noqa: E402
import board_info as BI      # noqa: E402

a = sys.argv[1:]
box = out = None
if "--box" in a:
    k = a.index("--box"); box = [float(v) for v in a[k + 1].split(",")]; del a[k:k + 2]
if "--out" in a:
    k = a.index("--out"); out = a[k + 1]; del a[k:k + 2]
b = pcbnew.LoadBoard(a[0])
want = a[1].split(",")
OX, OY = BI.ORIGIN
mm = pcbnew.ToMM
LI = {pcbnew.F_Cu: 0, pcbnew.In2_Cu: 1, pcbnew.B_Cu: 2, pcbnew.In3_Cu: 3}
inside = (lambda x, y: True) if box is None else (lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3])
res = {}
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n not in want:
        continue
    if t.GetClass() == "PCB_VIA":
        x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
        if inside(x, y):
            res.setdefault(n, []).append(["via", n, [round(x, 3), round(y, 3)], [round(mm(t.GetWidth(pcbnew.F_Cu)), 3),
                                                                             round(mm(t.GetDrillValue()), 3)]])
    else:
        if t.GetLayer() not in LI:
            continue
        p = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY)
        q = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
        if inside(*p) or inside(*q):
            res.setdefault(n, []).append(["line", n, LI[t.GetLayer()], [[round(p[0], 3), round(p[1], 3)],
                                                                        [round(q[0], 3), round(q[1], 3)]], round(mm(t.GetWidth()), 3)])
for n, r in res.items():
    print("%s: %d lines, %d vias" % (n, sum(1 for x in r if x[0] == "line"), sum(1 for x in r if x[0] == "via")))
if out:
    json.dump(res, open(out, "w"), indent=0)
