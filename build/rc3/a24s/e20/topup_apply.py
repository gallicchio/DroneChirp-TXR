#!/usr/bin/env python3
"""topup_apply.py IN_DIR OUT_DIR [--dry] (E20b, ECP5 layout agent 25, 2026-12-19; KiCad's python, e20/tree/gen on
sys.path): gen/eptopup.py offline on IN_DIR's finished board (its .kicad_pro / .kicad_dru beside it, as the build's
refill loads them): the top-up, the zones filled again as the build does after a tidy that joined anything (tidy's
callers: j or r -> ZONE_FILLER), saved to OUT_DIR with the .kicad_pro / .kicad_dru.  --dry: the top-up's log only."""
import os, shutil, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tree", "gen"))
import pcbnew
import eptopup
args = sys.argv[1:]
src = os.path.abspath(args[0]); name = "DroneChirp-ECP5"
board = pcbnew.LoadBoard(os.path.join(src, name + ".kicad_pcb"))
t0 = time.time()
n = eptopup.topup(board, lambda m: print(m, flush=True))
print("top-up: %d vias (%.1f s)" % (n, time.time() - t0))
if "--dry" in args:
    sys.exit(0)
out = os.path.abspath(args[1]); os.makedirs(out, exist_ok=True)
if n:
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
for ext in (".kicad_pro", ".kicad_dru"):
    shutil.copy2(os.path.join(src, name + ext), os.path.join(out, name + ext))
board.Save(os.path.join(out, name + ".kicad_pcb"))
print("saved %s: %d vias added, zones filled again (%.1f s)" % (out, n, time.time() - t0))
