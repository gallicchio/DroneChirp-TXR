"""join_pass.py BOARD OUT (build/podfix/scripts/join_test.py until 2026-11-27; it made the freeze from fin35): stitch.join_return_vias on a filled BOARD, refill, save OUT (KiCad's python)."""
import sys, os
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [M + "/gen", M + "/tools", M + "/sim"]
import pcbnew, tune, stitch
b = pcbnew.LoadBoard(sys.argv[1])
if stitch.join_return_vias(b, stitch.fast_nets(tune.measure(b))):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
