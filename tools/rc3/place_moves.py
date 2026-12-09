#!/usr/bin/env python3
"""place_moves.py IN.json OUT.json MOVES.json [--hw DIR] -- (Pod layout agent 15, 2026-12-08; RC3 phase B) a placement
with some parts moved by hand: MOVES.json {"note": ..., "moves": [[REF, dx, dy], ...] or [REF, "at", x, y, rot, side]}.
Prints each move; refuses an unknown reference.

(Pod layout agent 16, 2026-12-09) and refuses a move that lands a part too near a hole: tools/rc3/place_holes.py, in
KiCad's Python, places every part as gen/board.py does and tests each moved part's pads against every other part's
holes (NPTH, and PTH of another net) at the board's min_hole_clearance, its holes against their pads, and hole to hole
at min_hole_to_hole.  Nothing is written when a moved part fails.  --hw: the netlist set whose footprints and nets are
used (default build/rc3/frozen_hw_rc3_$RC3_NL, RC3_NL default 9).  The cause: 9c's C410 at (48.5, 9.4) had its ground
pad on J1's east peg hole (pb3's DRC hole_clearance), which nothing here looked at."""
import json, os, subprocess, sys, tempfile
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(M, "tools"))
import kienv                                # noqa: E402
a = sys.argv[1:]
hw = os.path.join(M, "build", "rc3", "frozen_hw_rc3_" + os.environ.get("RC3_NL", "9m"))
if "--hw" in a:
    k = a.index("--hw"); hw = os.path.abspath(a[k + 1]); del a[k:k + 2]
src, dst, mv = a[0:3]
d = json.load(open(src)); m = json.load(open(mv))
moved = []
for row in m["moves"]:
    ref = row[0]
    if ref not in d["place"]:
        raise SystemExit("place_moves: no part %s" % ref)
    v = d["place"][ref]
    old = list(v)
    if row[1] == "at":
        v[0], v[1] = row[2], row[3]
        if len(row) > 4:
            v[2] = row[4]
        if len(row) > 5:
            v[3] = row[5]
    else:
        v[0] += row[1]; v[1] += row[2]
    moved.append(ref)
    print("  %-6s (%.2f, %.2f, %g, %s) -> (%.2f, %.2f, %g, %s)" % (ref, old[0], old[1], old[2], old[3], v[0], v[1], v[2], v[3]))
d["_moves"] = "tools/rc3/place_moves.py: %s on %s (%s)" % (mv, src, m.get("note", ""))
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(d, f, indent=1)
try:
    r = subprocess.run(kienv.python() + [os.path.join(M, "tools", "rc3", "place_holes.py"), f.name, hw, ",".join(moved)],
                       capture_output=True, text=True)
finally:
    os.unlink(f.name)
for line in r.stdout.splitlines():
    if line.strip():
        print(line)
if r.returncode != 0:
    if r.returncode != 1:
        sys.stderr.write(r.stderr[-2000:])
    raise SystemExit("place_moves: REFUSED, a moved part too near a hole (or the hole check failed); %s not written" % dst)
json.dump(d, open(dst, "w"), indent=1)
print("place_moves: %d parts moved -> %s" % (len(m["moves"]), dst))
