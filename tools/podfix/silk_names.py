"""silk_names.py IN OUT -- (Pod agent 8's silkscreen fixer, 2026-12-01, the audit against CLAUDE_PCB.md) what the board
is and the names of its cable connectors, LEDs and test pads, ADDED to the silkscreen of a routed board: gen/silk.py's
place_names() and nothing else of the refill step.  KiCad's python; OUT gets IN's .kicad_pro/.kicad_dru beside it.

Add-only: every pad opening, courtyard, footprint silk item, connector label and printed reference of IN is an obstacle
and stays exactly where it is; no copper, footprint or rule is touched and nothing is refilled, so OUT differs from IN
by the added gr_text items alone (two Gerbers: the silkscreens).  What finds no clean spot is left off and listed.
Names an earlier run of this laid are taken off first, so the pass can be rerun on its own output (on a board that
never had them that removes nothing, and the count is printed).  The texts' uuids are the same each run.
The board must sit where the generator puts it: gen/silk.py turns page into board coordinates with board_info.ORIGIN
(what the cover leaves in view, and the table's positions)."""
import os
import shutil
import sys

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [M + "/gen", M + "/tools"]
import pcbnew                       # noqa: E402
import board_frame                  # noqa: E402
import board_info as BI             # noqa: E402
import silk as SK                   # noqa: E402

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
if src == dst:
    raise SystemExit("silk_names: OUT is IN: the board it reads is never the one it writes")
board_frame.need_generator_frame(src, BI, "silk_names")
for ext in (".kicad_pro", ".kicad_dru"):
    a = os.path.splitext(src)[0] + ext
    if os.path.exists(a):
        shutil.copy(a, os.path.splitext(dst)[0] + ext)
board = pcbnew.LoadBoard(src)
pcbnew.KIID.SeedGenerator(5031)     # the new texts' uuids, the same each run (heater_pours.py seeds 5021)
print("silk_names: %d of this step's texts from an earlier run taken off first" % SK._drop_names(board))
outline = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(outline, True)
# The board as it is, each face: the pads its mask leaves bare, every footprint's silk (graphics, texts and the
# references that are printed), the board's own silk and mask drawings (the connector labels, the fiducials' windows),
# each MARGIN clear as tidy_silk() has them; and, apart, the words among them the board's drawings do not hold: the
# printed references.  (The courtyards are place_names()'s own.)
fields = {pcbnew.F_SilkS: SK._Field(), pcbnew.B_SilkS: SK._Field()}
texts = {pcbnew.F_SilkS: SK._Field(), pcbnew.B_SilkS: SK._Field()}
count = dict(pads=0, silk=0, refs=0, drawings=0)
for layer, mask in ((pcbnew.F_SilkS, pcbnew.F_Mask), (pcbnew.B_SilkS, pcbnew.B_Mask)):
    f = fields[layer]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(mask):
                f.add(SK._box(p.GetBoundingBox(), SK.MARGIN))
                count["pads"] += 1
        for it in fp.GraphicalItems():
            if it.Type() == pcbnew.PCB_FIELD_T or (isinstance(it, pcbnew.PCB_TEXT) and not it.IsVisible()):
                continue
            if it.GetLayer() in (layer, mask):
                f.add(SK._box(it.GetBoundingBox(), SK.MARGIN))
                count["silk"] += 1
        for it in fp.GetFields():
            if it.GetLayer() == layer and it.IsVisible() and it.GetText():
                f.add(SK._box(it.GetBoundingBox(), SK.MARGIN))
                texts[layer].add(SK._box(it.GetBoundingBox()))
                count["refs"] += 1
    for d in board.GetDrawings():
        if d.GetLayer() in (layer, mask):
            f.add(SK._box(d.GetBoundingBox(), SK.MARGIN))
            count["drawings"] += 1
print("silk_names: the obstacles, both faces: %(pads)d pad openings, %(silk)d footprint silk and mask items, %(refs)d "
      "printed references, %(drawings)d board silk and mask drawings; all left where they are" % count)
done = SK.place_names(board, fields, outline, texts=texts)
pcbnew.SaveBoard(dst, board, True)  # (True: the board alone; the project and rules beside it are IN's, copied above)
print("silk_names: %d text(s) added; wrote %s" % (sum(1 for v in done.values() if v), os.path.relpath(dst, M)))
