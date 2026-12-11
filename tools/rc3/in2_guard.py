"""in2_guard.py - (the coordinator, 2026-12-10) keep the via tools off the In2 50 ohm lines' reference fill.

launch_check --in2 asks In3's GND fill under every In2 50 ohm line (width sim/rf_lines.IN2_W) and IN2_REF_K = 3 line
widths beyond each edge: 3.5 widths (0.77 mm) from the centreline.  A rail via there that grows, moves, or gains a
partner cuts that fill with its antipad, or leaves a sliver the fill drops: on the rehearsal dry4_zv93, grow_vias'
nudge-and-grow of the +3V3_RF via at (70.5, 60.3) to 0.60 mm left G1_N1's line at (69.86, 60.46) without In3 under it,
where the 0.45 mm vias had passed.  So grow_vias and fix_vias leave alone any via within REACH of such a line:
0.77 mm (the corridor) + 0.30 (a 0.60 mm pad) + 0.20 (the fill's clearance) + 0.23 (the fill's minimum width and a
margin) = 1.5 mm, centreline to via centre.

  guard = In2Guard(board)          # a pcbnew BOARD
  guard.near(pos)                  # pos a VECTOR2I (board nm): True within REACH of an In2 50 ohm line
"""
import math
import os
import sys

import pcbnew

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if M + "/sim" not in sys.path:
    sys.path.append(M + "/sim")
import rf_lines                     # noqa: E402

REACH = 1.5                         # mm, centreline to via centre


class In2Guard:
    def __init__(self, board, reach=REACH):
        self.reach = reach * 1e6
        w0 = rf_lines.IN2_W * 1e6
        self.segs = [(t.GetStart(), t.GetEnd()) for t in board.GetTracks()
                     if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.In2_Cu and abs(t.GetWidth() - w0) < 3000]

    def near(self, p):
        r = self.reach
        for a, b in self.segs:
            if p.x < min(a.x, b.x) - r or p.x > max(a.x, b.x) + r or p.y < min(a.y, b.y) - r or p.y > max(a.y, b.y) + r:
                continue
            dx, dy = b.x - a.x, b.y - a.y
            L2 = float(dx * dx + dy * dy)
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / L2))
            if math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy)) < r:
                return True
        return False
