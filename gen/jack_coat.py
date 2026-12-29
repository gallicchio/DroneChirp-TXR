"""A coat of silkscreen ink over the lines that pass under a jack's grounded metal.

The SMA and MMCX jacks here stand with a flat, grounded metal base on the board (tools/under_metal.py has the parts' drawings).  Their own line has to
leave the centre pin under that base, and only the solder mask, some 20 um of paint, keeps the two apart: one scratch and the output is a short.  The ink is
a second coat (CostasLink-FMC's cure, tools/shell_ink.py, 2026-12-24).  It stays CLEAR of every opening in the mask, so nothing solderable is covered.
It lies on 2 mm of line at the SMA jacks and under 1 mm at the MMCX ones; an estimate says well under 1 ohm of change in the line's impedance there.

The Ethernet jack (its walls and the tabs by its posts) and the USB-C jack (its shell) are metal on ground too, 0.15 to 0.25 mm over the board as drawn,
give or take 0.25: every line and via of another net under them gets the same coat (2026-12-29; the metal's outline is DroneSAR's reading of the makers'
drawings, its tools/under_metal.py).

    coat(board)        lays it anew (called by gen/silk.tidy_silk); returns [(jack, net, mm2)]
    python3 gen/jack_coat.py IN.kicad_pcb OUT.kicad_pcb      this alone, on a finished board (KiCad's Python)

Shared by the two DroneChirp boards.
"""
import math
import pcbnew

BASE = {"SMA_BWSMA-KWE-Z001": 3.2, "MMCX_BWMMCX-KE_Vertical": 1.8}      # half the base's square, mm (3.0 in under_metal.py's drawing, plus the jack's play)
SHELL = {       # pieces of metal close over the board, mm from the footprint's origin: x0, y0, x1, y1
    "RJ45_Hanrun_HR911130A": ((-8.1, -10.92, -7.6, 10.5), (7.6, -10.92, 8.1, 10.5), (-8.1, 10.0, 8.1, 10.5), (-8.1, -3.0, -6.6, 3.0), (6.6, -3.0, 8.1, 3.0),
                              (-7.6, -10.92, 7.6, -8.1)),
    "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal": ((-4.47, -3.1, 4.47, 3.675),),
}
OVER, REACH, CLEAR, LEAST, INK = 0.20, 0.30, 0.15, 0.03, 0.01           # ink past the line's edge; past the base's rim; off a mask opening; smallest piece, mm2;
#                                                                         off other ink (the base's printed outline crosses the line: the two print as one)
GROUP = "jack coat"


def _mm(v):
    return int(round(v * 1e6))


def bare(board):
    """[(jack, net, mm2)]: lines and vias of other nets under a SHELL's metal, as drawn, with neither ink on them nor a mask opening beside them (tools/under_metal.py asks)."""
    rows, err = [], _mm(0.005)
    for fp in board.GetFootprints():
        shell = SHELL.get(str(fp.GetFPID().GetLibItemName()))
        if shell is None:
            continue
        cu, mask, ink = ((pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS) if fp.IsFlipped() else (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS))
        c, a, metal, off = fp.GetPosition(), math.radians(fp.GetOrientationDegrees()), pcbnew.SHAPE_POLY_SET(), pcbnew.SHAPE_POLY_SET()
        for x0, y0, x1, y1 in shell:
            one = pcbnew.SHAPE_POLY_SET()
            one.NewOutline()
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                x, y = _mm(x), _mm(y)
                one.Append(int(c.x + x * math.cos(a) + y * math.sin(a)), int(c.y - x * math.sin(a) + y * math.cos(a)))
            metal.BooleanAdd(one)
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(mask) and (p.GetPosition() - c).EuclideanNorm() < _mm(26):
                    p.TransformShapeToPolygon(off, mask, max(0, p.GetSolderMaskExpansion(mask)) + _mm(CLEAR + 0.03), err, pcbnew.ERROR_OUTSIDE)
        for it in [i for f in board.GetFootprints() for i in f.GraphicalItems()] + list(board.GetDrawings()):
            if it.GetLayer() == ink and (it.GetBoundingBox().GetCenter() - c).EuclideanNorm() < _mm(26):
                it.TransformShapeToPolygon(off, ink, _mm(0.02), err, pcbnew.ERROR_OUTSIDE)
        off.Simplify()
        for t in board.GetTracks():
            if t.IsOnLayer(cu) and t.GetNetname() not in ("", "GND") and t.GetBoundingBox().Intersects(metal.BBox()):
                one = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(one, cu, 0, err, pcbnew.ERROR_INSIDE)
                one.BooleanIntersection(metal)
                one.BooleanSubtract(off)
                if one.Area() > LEAST * 1e12:
                    rows.append((fp.GetReference(), t.GetNetname().split("/")[-1], round(one.Area() / 1e12, 3)))
    return rows


def coat(board, out=print):
    for g in list(board.Groups()):
        if g.GetName() == GROUP:
            for it in list(g.GetItems()):
                board.Delete(it)
            board.Delete(g)
    done, shapes, err = [], [], _mm(0.005)
    for fp in board.GetFootprints():
        half, shell = BASE.get(str(fp.GetFPID().GetLibItemName())), SHELL.get(str(fp.GetFPID().GetLibItemName()))
        if half is None and shell is None:
            continue
        cu, mask, ink = ((pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS) if fp.IsFlipped() else (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS))
        pin = [p for p in fp.Pads() if p.GetNumber() == "1"][0] if half else None
        c = pin.GetPosition() if half else fp.GetPosition()
        far = 12 if half else 26
        a = math.radians(fp.GetOrientationDegrees())
        sq = pcbnew.SHAPE_POLY_SET()
        for x0, y0, x1, y1 in ((-half, -half, half, half),) if half else shell:
            x0, y0, x1, y1 = _mm(x0 - REACH), _mm(y0 - REACH), _mm(x1 + REACH), _mm(y1 + REACH)
            one = pcbnew.SHAPE_POLY_SET()
            one.NewOutline()
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                one.Append(int(c.x + x * math.cos(a) + y * math.sin(a)), int(c.y - x * math.sin(a) + y * math.cos(a)))
            sq.BooleanAdd(one)
        lines = pcbnew.SHAPE_POLY_SET()
        for t in board.GetTracks():
            if (t.GetNetCode() == pin.GetNetCode() if half else t.GetNetname() not in ("", "GND")) and t.IsOnLayer(cu) and (t.GetPosition() - c).EuclideanNorm() < _mm(30):
                t.TransformShapeToPolygon(lines, cu, _mm(OVER), err, pcbnew.ERROR_OUTSIDE)
        lines.Simplify()
        lines.BooleanIntersection(sq)
        holes = pcbnew.SHAPE_POLY_SET()
        for f in board.GetFootprints():
            if (f.GetPosition() - c).EuclideanNorm() > _mm(40):
                continue
            for p in f.Pads():
                if p.IsOnLayer(mask) and (p.GetPosition() - c).EuclideanNorm() < _mm(far):
                    p.TransformShapeToPolygon(holes, mask, max(0, p.GetSolderMaskExpansion(mask)) + _mm(CLEAR), err, pcbnew.ERROR_OUTSIDE)
        for it in [i for i in fp.GraphicalItems()] + [d for d in board.GetDrawings() if d not in shapes]:       # other ink: up to it, not over it
            if it.GetLayer() == ink and (it.GetBoundingBox().GetCenter() - c).EuclideanNorm() < _mm(far):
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
            done.append((fp.GetReference(), pin.GetNetname().split("/")[-1] if half else "lines under its shell", round(one.Area() / 1e12, 2)))
    if shapes:
        g = pcbnew.PCB_GROUP(board)
        g.SetName(GROUP)
        board.Add(g)
        for s in shapes:
            g.AddItem(s)
    area = {}
    for ref, _, mm2 in done:
        area[ref] = area.get(ref, 0) + mm2
    out("silk: the lines under %d jacks' grounded metal coated with ink: %s" % (len(area), ", ".join("%s %.2f mm2" % i for i in sorted(area.items()))))
    return done


if __name__ == "__main__":
    import sys
    b = pcbnew.LoadBoard(sys.argv[1])
    coat(b)
    b.Save(sys.argv[2])
