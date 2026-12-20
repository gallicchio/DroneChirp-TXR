#!/usr/bin/env python3
"""apply.py IN_DIR OUT_DIR [--scan-only] [--no-repair] (graze, ECP5 layout agent 25, 2026-12-19; KiCad's python, gen on
sys.path): gen/graze.py offline on IN_DIR's board (its .kicad_pro/.kicad_dru beside it, as gen/board.py's refill loads
them): scan, repair (unless --no-repair), the zones filled again as the build does after a tidy that joined anything,
saved to OUT_DIR (with the .kicad_pro/.kicad_dru).  (v2: the narrower scope, graze.need: SCOPE / out.)  --scan-only: the grazes listed, nothing saved."""
import os, shutil, sys, time
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tree", "gen")
sys.path.insert(0, G)
import pcbnew
import graze
args = sys.argv[1:]
src = os.path.abspath(args[0]); name = "DroneChirp-ECP5"
board = pcbnew.LoadBoard(os.path.join(src, name + ".kicad_pcb"))
t0 = time.time()
found = graze.scan(board)
fast = graze._fast(board) if hasattr(graze, "_fast") else set()
scope = (lambda g: graze.need(g, fast)) if hasattr(graze, "need") else (lambda g: True)
print("scan: %d grazes, %d under %.3f; %d in scope, %d out (%d of them on fast nets); %d joined by their pour too (%.1f s)" % (
    len(found), sum(1 for g in found if g["neck"] < graze.MINW), graze.MINW, sum(1 for g in found if scope(g)),
    sum(1 for g in found if not scope(g)), sum(1 for g in found if not scope(g) and graze.is_fast(g["net"], fast)),
    graze.LAST.get("poured", 0), time.time() - t0))
for g in found:
    print("   GRAZE %s %s %s on %s at (%.3f, %.3f): neck %.4f mm (%.2f w)%s, joint width %.3f (pad/via %.3f)%s; tracks %s" % (
        "SCOPE" if scope(g) else "out  ", g["net"], g["what"], g["lname"], (g["entry"][0] + g["exit"][0]) / 2,
        (g["entry"][1] + g["exit"][1]) / 2, g["neck"], g["neck"] / g["want"], " (KICAD)" if g["neck"] < graze.MINW else "",
        g["want"], g["size"], " FAST" if graze.is_fast(g["net"], fast) else "",
        " ".join("(%.3f, %.3f)-(%.3f, %.3f) w %.3f" % (a[0], a[1], b[0], b[1], 2 * hw) for a, b, hw in g["segs"])))
if "--scan-only" in args:
    sys.exit(0)
out = os.path.abspath(args[1]); os.makedirs(out, exist_ok=True)
n = 0 if "--no-repair" in args else graze.repair(board)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
for ext in (".kicad_pro", ".kicad_dru"):
    shutil.copy2(os.path.join(src, name + ext), os.path.join(out, name + ext))
board.Save(os.path.join(out, name + ".kicad_pcb"))
after = graze.scan(board)
print("saved %s: %d stubs added; zones filled again; grazes left on the saved board %d (%d in scope) (%.1f s)" % (
    out, n, len(after), sum(1 for g in after if scope(g)), time.time() - t0))
for g in after:
    print("   LEFT %s %s %s on %s at (%.3f, %.3f): neck %.4f mm (%.2f w)%s" % ("SCOPE" if scope(g) else "out  ", g["net"],
          g["what"], g["lname"], (g["entry"][0] + g["exit"][0]) / 2, (g["entry"][1] + g["exit"][1]) / 2, g["neck"],
          g["neck"] / g["want"], " FAST" if graze.is_fast(g["net"], fast) else ""))
