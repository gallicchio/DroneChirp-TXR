"""postfix.py BOARD OUT: on a routed, refilled board (main tree's gen/): stitch.ep_vias, stitch.join_return_vias,
the fill, drcfix.fix (its fine repairs), the fill again; saved as OUT (the .kicad_pro/.kicad_dru copied beside it)."""
import sys, os, shutil
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [M + "/gen", M + "/tools", M + "/sim"]
import pcbnew, tune, stitch, drcfix
src, out = sys.argv[1], sys.argv[2]
for ext in (".kicad_pro", ".kicad_dru"):
    a = os.path.splitext(src)[0] + ext
    if os.path.exists(a) and os.path.abspath(a) != os.path.abspath(os.path.splitext(out)[0] + ext):
        shutil.copy(a, os.path.splitext(out)[0] + ext)
import board_frame, board_info      # gen/stitch.py and gen/drcfix.py place by board_info.ORIGIN: the board must sit there
board_frame.need_generator_frame(src, board_info, "postfix")
b = pcbnew.LoadBoard(src)
stitch.ep_vias(b)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
stitch.join_return_vias(b, stitch.fast_nets(tune.measure(b)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.SetFileName(out)
for _ in range(3):
    if not drcfix.fix(b):
        break
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(out)
