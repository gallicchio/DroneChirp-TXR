"""edit_padkeep.py ROUTES_PY (E16 v11b, pod agent 24, 2026-12-19, after p5l): _pad_keeps tests the pad keeps exactly as the
grid sets them (routing.py: router.shape_cells(pad, VIA[0] / 2 + CLEAR) at the cell's centre, router.Grid.cell's rounding),
not with a pitch's margin round the via spot (p5l named R117.2 GND, 0.396 mm off at the spot, 0.426 at the cell's centre,
outside its 0.385 keep: the cell is R113.2's, Q2_N's own).  Writes .new."""
import sys
p = sys.argv[1]
s = open(p).read()
old = '''    r = RT.VIA[0] / 2 + RR.CLEAR if r is None else r
    out = []
    for it in R.items:
        sh = getattr(it, "shape", None)
        if it.obj is None and sh and "." in (it.what or "") and sh[0] in ("rect", "disc"):
            if sh[0] == "disc":
                g = math.hypot(x - sh[1], y - sh[2]) - sh[3]
            else:
                _, cx, cy, hw, hh, ang = sh
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                dx, dy = x - cx, y - cy
                ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
                g = math.hypot(max(0.0, abs(ux) - hw), max(0.0, abs(uy) - hh))
            if g < r + RR.PITCH:
                out.append((it.what, it.net.split("/")[-1], g))
    return out
'''
new = '''    r = RT.VIA[0] / 2 + RR.CLEAR if r is None else r
    i_, j_ = R.g.cell(x, y)                       # the cell the via's novia test reads, at its centre (the grid's rule)
    qx, qy = R.g.x0 + i_ * RR.PITCH, R.g.y0 + j_ * RR.PITCH

    def gap(sh, px, py):
        if sh[0] == "disc":
            return math.hypot(px - sh[1], py - sh[2]) - sh[3]
        _, cx, cy, hw, hh, ang = sh
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        dx, dy = px - cx, py - cy
        ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
        return math.hypot(max(0.0, abs(ux) - hw), max(0.0, abs(uy) - hh))
    out = []
    for it in R.items:
        sh = getattr(it, "shape", None)
        if it.obj is None and sh and "." in (it.what or "") and sh[0] in ("rect", "disc"):
            if gap(sh, qx, qy) <= r + 1e-9:            # router.shape_cells: gx^2 + gy^2 <= r^2 at the cell's centre
                out.append((it.what, it.net.split("/")[-1], gap(sh, x, y)))
    return out
'''
assert s.count(old) == 1
s = s.replace(old, new)
s = s.replace('''    """(E16 v11b) The pads whose via keep (routing: the pad grown by a via's radius and CLEAR, any net) covers (x, y):
    [(what, net short name, gap mm from the pad's edge)]."""''', '''    """(E16 v11b) The pads whose via keep (routing: the pad grown by a via's radius and CLEAR, any net) covers the grid cell
    (x, y) falls in, tested as the grid sets it: [(what, net short name, gap mm from the pad's edge to (x, y))]."""''')
open(p + ".new", "w").write(s)
print("ok")
