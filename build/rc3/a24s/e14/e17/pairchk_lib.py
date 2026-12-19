"""pairchk_lib.py: pairchk.py's distance helpers (segment-point, segment-segment with crossing, segment-box), importable."""
import math
def segd(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def ss(a, b, c, d):
    def inter(p1, p2, p3, p4):
        d1 = (p2[0]-p1[0])*(p3[1]-p1[1]) - (p2[1]-p1[1])*(p3[0]-p1[0]); d2 = (p2[0]-p1[0])*(p4[1]-p1[1]) - (p2[1]-p1[1])*(p4[0]-p1[0])
        d3 = (p4[0]-p3[0])*(p1[1]-p3[1]) - (p4[1]-p3[1])*(p1[0]-p3[0]); d4 = (p4[0]-p3[0])*(p2[1]-p3[1]) - (p4[1]-p3[1])*(p2[0]-p3[0])
        return d1 * d2 < 0 and d3 * d4 < 0
    if inter(a, b, c, d): return 0.0
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b))
def segbox(a, b, box):
    x0, y0, x1, y1 = box
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1: return 0.0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return min([ss(a, b, cs[k], cs[(k + 1) % 4]) for k in range(4)])
