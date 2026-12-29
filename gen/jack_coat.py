"""A coat of silkscreen ink over each coaxial jack's own signal line where it passes under the jack's grounded body.

The SMA and MMCX jacks here stand with a flat, grounded metal base on the board (tools/under_metal.py has the parts' drawings).  Their own line has to
leave the centre pin under that base, and only the solder mask, some 20 um of paint, keeps the two apart: one scratch and the output is a short.  The ink is
a second coat (CostasLink-FMC's cure, tools/shell_ink.py, 2026-12-24).  It stays CLEAR of every opening in the mask, so nothing solderable is covered.
It lies on 2 mm of line at the SMA jacks and under 1 mm at the MMCX ones; an estimate says well under 1 ohm of change in the line's impedance there.

    coat(board)        lays it anew (called by gen/silk.tidy_silk); returns [(jack, net, mm2)]
    python3 gen/jack_coat.py IN.kicad_pcb OUT.kicad_pcb      this alone, on a finished board (KiCad's Python)

Shared by the two DroneChirp boards.
"""
import math
import pcbnew

BASE = {"SMA_BWSMA-KWE-Z001": 3.2, "MMCX_BWMMCX-KE_Vertical": 1.8}      # half the base's square, mm (3.0 in under_metal.py's drawing, plus the jack's play)
OVER, REACH, CLEAR, LEAST, INK = 0.20, 0.30, 0.15, 0.03, 0.01           # ink past the line's edge; past the base's rim; off a mask opening; smallest piece, mm2;
#                                                                         off other ink (the base's printed outline crosses the line: the two print as one)
GROUP = "jack coat"


def _mm(v):
    return int(round(v * 1e6))


def coat(board, out=print):
    for g in list(board.Groups()):
        if g.GetName() == GROUP:
            for it in list(g.GetItems()):
                board.Delete(it)
            board.Delete(g)
    done, shapes, err = [], [], _mm(0.005)
    for fp in board.GetFootprints():
        half = BASE.get(str(fp.GetFPID().GetLibItemName()))
        if half is None:
            continue
        cu, mask, ink = ((pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS) if fp.IsFlipped() else (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS))
        pin = [p for p in fp.Pads() if p.GetNumber() == "1"][0]
        c, net, h = pin.GetPosition(), pin.GetNetCode(), _mm(half + REACH)
        a = math.radians(fp.GetOrientationDegrees())
        sq = pcbnew.SHAPE_POLY_SET()
        sq.NewOutline()
        for x, y in ((-h, -h), (h, -h), (h, h), (-h, h)):
            sq.Append(int(c.x + x * math.cos(a) + y * math.sin(a)), int(c.y - x * math.sin(a) + y * math.cos(a)))
        lines = pcbnew.SHAPE_POLY_SET()
        for t in board.GetTracks():
            if t.GetNetCode() == net and t.IsOnLayer(cu) and (t.GetPosition() - c).EuclideanNorm() < _mm(30):
                t.TransformShapeToPolygon(lines, cu, _mm(OVER), err, pcbnew.ERROR_OUTSIDE)
        lines.Simplify()
        lines.BooleanIntersection(sq)
        holes = pcbnew.SHAPE_POLY_SET()
        for f in board.GetFootprints():
            if (f.GetPosition() - c).EuclideanNorm() > _mm(40):
                continue
            for p in f.Pads():
                if p.IsOnLayer(mask) and (p.GetPosition() - c).EuclideanNorm() < _mm(12):
                    p.TransformShapeToPolygon(holes, mask, max(0, p.GetSolderMaskExpansion(mask)) + _mm(CLEAR), err, pcbnew.ERROR_OUTSIDE)
        for it in [i for i in fp.GraphicalItems()] + [d for d in board.GetDrawings() if d not in shapes]:       # other ink: up to it, not over it
            if it.GetLayer() == ink and (it.GetBoundingBox().GetCenter() - c).EuclideanNorm() < _mm(12):
                it.TransformShapeToPolygon(holes, ink, _mm(INK), err, pcbnew.ERROR_OUTSIDE)
        holes.Simplify()
        lines.BooleanSubtract(holes)
        for k in range(lines.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET(lines.Outline(k))
            if one.Area() < LEAST * 1e12:
                continue
            s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
            s.SetPolyShape(one)
            s.SetFilled(True)
            s.SetWidth(0)
            s.SetLayer(ink)
            board.Add(s)
            shapes.append(s)
            done.append((fp.GetReference(), pin.GetNetname().split("/")[-1], round(one.Area() / 1e12, 2)))
    if shapes:
        g = pcbnew.PCB_GROUP(board)
        g.SetName(GROUP)
        board.Add(g)
        for s in shapes:
            g.AddItem(s)
    out("silk: %d jacks' own lines coated with ink under the grounded base: %s" % (len({d[0] for d in done}), ", ".join("%s %.2f mm2" % (r, a) for r, _, a in sorted(done))))
    return done


if __name__ == "__main__":
    import sys
    b = pcbnew.LoadBoard(sys.argv[1])
    coat(b)
    b.Save(sys.argv[2])
