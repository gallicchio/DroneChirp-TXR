#!/usr/bin/env python3
"""fork_gate.py SRC DST (E7, agent 23f): the pod's tools/rc3/neck_gate.py -> the ECP5's tools/route_neck_gate.py."""
import sys
s = open(sys.argv[1]).read()
R = [
('''"""neck_gate.py BOARD [--all] [--no-pours] -- (Pod layout agent 23f, 2026-12-17; the coordinator's order "fix_necks",
after C447.1's 0.064 mm neck on every finished board) narrow same-net joins (neck_lib.py): FAIL on any load-bearing''',
'''"""route_neck_gate.py BOARD [--all] [--no-pours] -- (Pod agent 23f, 2026-12-18, E7: the pod's tools/rc3/neck_gate.py,
forked for the ECP5 under tools/route_*; the pod's version: 2026-12-17, the coordinator's order "fix_necks", after
C447.1's 0.064 mm neck on every finished board) narrow same-net joins (route_neck_lib.py; under 0.127 mm, or 0.1 mm
where an item meets a BGA_FANOUT rule area, as the "BGA fanout" rule holds connection_width): FAIL on any load-bearing'''),
('''import neck_lib as NL            # noqa: E402''', '''import route_neck_lib as NL      # noqa: E402'''),
('''        sp = [s for s in cache[(n, j.layer)] if math.dist(s[1], p) < 0.4]''',
 '''        sp = [s for s in cache[(n, j.layer)] if math.dist(s[1], p) < 0.4 and s[0] < j.lim]   # (ECP5) under its limit'''),
('''        print("  info, the merged copper is %.3f mm or more there: %s" % (NL.MIN_NECK, NL.describe(NB, *r)))''',
 '''        print("  info, the merged copper is %.3f mm or more there: %s" % (r[1].lim, NL.describe(NB, *r)))'''),
('''    print("neck_gate: %s" % path)''', '''    print("route_neck_gate: %s" % path)'''),
('''    print("%s  necks: %d load-bearing narrow join(s) of tracks, vias and pads (under %.3f mm by KiCad's measure: %d the "
          "only join, %d a loop short-cut over %.1f mm) against 0; %d on zone fills and %d the merged copper clears "
          "(info); %d narrow joins in all; %.0f s" % (
              v, len(fail), NL.MIN_NECK, only, len(fail) - only, NL.LOOP_MM, len(fills), len(unconf), len(rows),
              time.time() - t0))''',
 '''    print("%s  necks: %d load-bearing narrow join(s) of tracks, vias and pads (under %.3f mm by KiCad's measure, %.3f "
          "where an item meets %s (%d such area(s)): %d the only join, %d a loop short-cut over %.1f mm) against 0; %d on "
          "zone fills and %d the merged copper clears (info); %d narrow joins in all; %.0f s" % (
              v, len(fail), NL.MIN_NECK, NL.BGA_NECK, NL.BGA_AREA, len(NB.bga), only, len(fail) - only, NL.LOOP_MM,
              len(fills), len(unconf), len(rows), time.time() - t0))'''),
('''        print("ERROR neck_gate: %s" % e)''', '''        print("ERROR route_neck_gate: %s" % e)'''),
]
for old, new in R:
    n = s.count(old)
    if n != 1:
        raise SystemExit("fork_gate: %d hits for %r" % (n, old[:80]))
    s = s.replace(old, new)
open(sys.argv[2], "w").write(s)
print("fork_gate: %d replacements -> %s" % (len(R), sys.argv[2]))
