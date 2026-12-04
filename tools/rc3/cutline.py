"""cutline.py BOARD Y[,Y...] -- (Pod layout agent 13, 2026-12-03; CLAUDE_PCB.md "Before growing a board, measure its
cut-line capacity") on each routing layer, along the board-frame line y = Y, the length not within 0.225 mm (a 0.15 mm
track's half width plus 0.15 mm) of any track, via or pad edge, and how many more 0.15 mm tracks at 0.3 mm pitch that
leaves (fills ignored: a pour yields to a track).  KiCad's Python."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import pcbnew                 # noqa: E402
import board_info as BI       # noqa: E402
b = pcbnew.LoadBoard(sys.argv[1]); OX, OY = BI.ORIGIN; mm = pcbnew.ToMM
Ys = [float(v) for v in sys.argv[2].split(",")]
LAY = {pcbnew.F_Cu: "F", pcbnew.In2_Cu: "In2", pcbnew.In3_Cu: "In3", pcbnew.B_Cu: "B"}
C = 0.225
ob = b.GetBoardEdgesBoundingBox()
X0, X1 = mm(ob.GetLeft()) - OX, mm(ob.GetRight()) - OX
for Y in Ys:
    out = []
    for L, ln in LAY.items():
        iv = []
        for t in b.GetTracks():
            if t.GetClass() == "PCB_VIA":
                x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
                r = mm(t.GetWidth(L)) / 2 + C
                if abs(y - Y) < r:
                    d = (r * r - (y - Y) ** 2) ** 0.5; iv.append((x - d, x + d))
            elif t.GetLayer() == L:
                ax, ay = mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY
                bx, by = mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY
                hw = mm(t.GetWidth()) / 2 + C
                if min(ay, by) - hw <= Y <= max(ay, by) + hw:
                    if abs(by - ay) < 1e-6:
                        iv.append((min(ax, bx) - hw, max(ax, bx) + hw))
                    else:
                        u = (Y - ay) / (by - ay); u = max(0, min(1, u)); x = ax + u * (bx - ax)
                        iv.append((x - hw * 1.5, x + hw * 1.5))
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if not p.IsOnLayer(L):
                    continue
                bb = p.GetBoundingBox()
                x0, x1, y0, y1 = mm(bb.GetLeft()) - OX, mm(bb.GetRight()) - OX, mm(bb.GetTop()) - OY, mm(bb.GetBottom()) - OY
                if y0 - C <= Y <= y1 + C:
                    iv.append((x0 - C, x1 + C))
        for z in b.Zones():            # keep-outs that ban tracks on this layer
            if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(L):
                bb = z.GetBoundingBox()
                if mm(bb.GetTop()) - OY <= Y <= mm(bb.GetBottom()) - OY:
                    iv.append((mm(bb.GetLeft()) - OX, mm(bb.GetRight()) - OX))
        iv.sort(); free = 0.0; cur = X0; tracks = 0
        for a, e in iv + [(X1, X1)]:
            if a > cur:
                g = a - cur; free += g; tracks += int(g // 0.3)
            cur = max(cur, e)
        out.append("%s %.1f mm (%d tracks)" % (ln, free, tracks))
    print("y %5.1f: " % Y + "; ".join(out))
