"""patch_negx.py GENDIR [--check] -- (pod agent 24, 2026-12-12; the coordinator's west-bulge ruling) the router's grid
and the board's whole-board shapes made to accept a board whose least x is below 0 (gen/outline.X_MIN, -BULGE_W with
DRONECHIRP_BULGE_W set, else 0.0), applied to a line's gen copy or to gen/ itself.

The board frame stays (board mm = KiCad mm - (30, 15)); with the bulge the router's grid starts at x = X_MIN instead
of 0 (router.Grid's x0, a whole number of cells: i0 = X_MIN / PITCH), so every place that turns a cell index into board
mm, or board mm into a cell index, works in the unbulged grid's own index: a cell's board x is (i + i0) * PITCH, a board
x's cell is int(round(x / PITCH)) - i0.  So a cell east of x = 0 has, bit for bit, the board x the unbulged grid gives it
(v2, 2026-12-12 22:5x: v1's x0 + i * PITCH was 1e-15 off the unbulged product at 112 of every 801 cells, which moved
fan-out vias' snapped spots by that much and refused two +3V3_PLL rows 60 mm east of the bulge in wq1).  With X_MIN =
0.0, i0 = 0 and each edited expression is the original with an integer 0 added to an integer index (or 0 taken off an
int), so an unbulged run is byte-identical (the identity test: build/rc3/a24s/idcheck_negx/); the two whole-board
polygons are chosen by a condition.  A copy patched by v1 (its MARK) is refused: restore it first.

Edits (each by its anchor text, counted; a count outside its range stops the script and writes nothing):
  router.py     Grid(w, h, edge_clear, x0=0.0); cell() and pos(); shape_cells' rectangle and _disc's distances;
                simplify(path, nx, x0=0.0)
  routing.py    Router: the grid w - X_MIN wide from x0 = X_MIN; _poly_item; the halo's box tests; the searches'
                bounding boxes; simplify's x0; the via-reach ring; the grid dump's x0
  routes.py     via_free's board test; ground_fills' whole-board polygon; the two drill tests; the fan's via snap; the
                dear-area cells' board test
  pairs.py      the fan ring's cell position; the two searches' bounding boxes
  edge_plan.py  the copper buckets' box; _free's board test; J701's ruled via moves with J701 (outline.bp)
  board.py      planes' whole-board polygon
outline.py must be gen/'s (BULGE_W, X_MIN, bp); a copy whose outline.py is the pre-bulge one
(build/rc3/a24s/pre_bulge_outline.py, byte for byte) gets gen/'s.

--check: report the counts and whether the copy is already patched; write nothing.  Already patched: nothing to do."""
import hashlib, os, re, shutil, sys

M = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
GEN = os.path.join(M, "gen")
PRE_OUTLINE = os.path.join(M, "build", "rc3", "a24s", "pre_bulge_outline.py")
MARK = "(pod agent 24, 2026-12-12, the west bulge, v2) the grid's least x"
MARK_V1 = "(pod agent 24, 2026-12-12, the west bulge) the grid's least x"

# (file, kind, old, new, min count, max count); kind "s" an exact string, "r" a regular expression
EDITS = [
    ("router.py", "s",
     "    def __init__(self, w, h, edge_clear=0.3):\n        self.w, self.h = w, h\n",
     "    def __init__(self, w, h, edge_clear=0.3, x0=0.0):\n        self.w, self.h = w, h\n"
     "        self.x0 = x0                # " + MARK + ", board mm (0.0 unbulged)\n"
     "        self.i0 = int(round(x0 / PITCH))   # x0 in whole cells: cell i's board x is (i + i0) * PITCH, as unbulged\n"
     "        assert abs(self.i0 * PITCH - x0) < 1e-9, \"the grid's x0 is a whole number of cells\"\n", 1, 1),
    ("router.py", "s", "return (int(round(x / PITCH)), int(round(y / PITCH)))",
     "return (int(round(x / PITCH)) - self.i0, int(round(y / PITCH)))", 1, 1),
    ("router.py", "s", "return ((k % self.nx) * PITCH, (k // self.nx) * PITCH)",
     "return ((k % self.nx + self.i0) * PITCH, (k // self.nx) * PITCH)", 1, 1),
    ("router.py", "s", "dx, dy = i * PITCH - x, j * PITCH - y", "dx, dy = (i + self.i0) * PITCH - x, j * PITCH - y", 1, 1),
    ("router.py", "s", "dx2 = (i * PITCH - x) ** 2", "dx2 = ((i + self.i0) * PITCH - x) ** 2", 1, 1),
    ("router.py", "s", "def simplify(path, nx):", "def simplify(path, nx, x0=0.0):", 1, 1),
    ("router.py", "s", "pts = [(L, (k % nx) * PITCH, (k // nx) * PITCH) for L, k in path]",
     "pts = [(L, (k % nx + int(round(x0 / PITCH))) * PITCH, (k // nx) * PITCH) for L, k in path]", 1, 1),

    ("routing.py", "s", "\nimport router as R\n",
     "\nimport router as R\nimport outline as _OL_X\n"
     "_GX0 = float(getattr(_OL_X, \"X_MIN\", 0.0) or 0.0)   # " + MARK + " (gen/outline.X_MIN)\n", 1, 1),
    ("routing.py", "s", "        self.g = R.Grid(w, h)\n",
     "        self.g = R.Grid(w - _GX0, h, x0=_GX0) if _GX0 else R.Grid(w, h)\n", 1, 1),
    ("routing.py", "s", "point_in_poly(i * R.PITCH, j * R.PITCH, pts)",
     "point_in_poly((i + self.g.i0) * R.PITCH, j * R.PITCH, pts)", 1, 1),
    ("routing.py", "s", "if (max(sh[1], sh[3]) / R.PITCH < box[0] or min(sh[1], sh[3]) / R.PITCH > box[2] or",
     "if (max(sh[1], sh[3]) / R.PITCH - self.g.i0 < box[0] or min(sh[1], sh[3]) / R.PITCH - self.g.i0 > box[2] or",
     0, 1),
    ("routing.py", "s", "cx, cy = sh[1] / R.PITCH, sh[2] / R.PITCH",
     "cx, cy = sh[1] / R.PITCH - self.g.i0, sh[2] / R.PITCH", 0, 1),
    ("routing.py", "r", r"int\(\(min\(p\[0\] for p in pts\) - (\w+)\) / R\.PITCH\)",
     r"int((min(p[0] for p in pts) - \1) / R.PITCH) - self.g.i0", 1, 4),
    ("routing.py", "r", r"int\(\(max\(p\[0\] for p in pts\) \+ (\w+)\) / R\.PITCH\)",
     r"int((max(p[0] for p in pts) + \1) / R.PITCH) - self.g.i0", 1, 4),
    ("routing.py", "s", "R.simplify(path, self.g.nx)", "R.simplify(path, self.g.nx, self.g.x0)", 1, 2),
    ("routing.py", "s", "if (ii - sx / R.PITCH) ** 2", "if (ii - (sx / R.PITCH - self.g.i0)) ** 2", 0, 1),
    ("routing.py", "s", "x0=i0 * RR.PITCH, y0=", "x0=(i0 + R.g.i0) * RR.PITCH, y0=", 0, 1),
    ("routing.py", "s", "hb[0] * R.PITCH, hb[1] * R.PITCH, hb[2] * R.PITCH, hb[3] * R.PITCH",
     "(hb[0] + self.g.i0) * R.PITCH, hb[1] * R.PITCH, (hb[2] + self.g.i0) * R.PITCH, hb[3] * R.PITCH", 0, 1),

    ("routes.py", "s", "if not (1.2 < x < PL.BOARD[\"w\"] - 1.2 and",
     "if not (R.g.x0 + 1.2 < x < PL.BOARD[\"w\"] - 1.2 and", 1, 1),
    ("routes.py", "s", "    whole = [(0, 0), (W, 0), (W, H), (0, H)]\n",
     "    whole = [(0, 0), (W, 0), (W, H), (0, H)]\n"
     "    if getattr(_O, \"X_MIN\", 0.0):               # (the west bulge) the planes reach the lobe\n"
     "        whole = [(_O.X_MIN, 0), (W, 0), (W, H), (_O.X_MIN, H)]\n", 1, 1),
    ("routes.py", "s", "if not (1.0 <= x < R.g.w - 1.0 and 1.0 <= y < R.g.h - 1.0):",
     "if not (R.g.x0 + 1.0 <= x < R.g.x0 + R.g.w - 1.0 and 1.0 <= y < R.g.h - 1.0):", 2, 2),
    ("routes.py", "s", "gx, gy = math.floor(vx / RR.PITCH + 0.5 + 1e-6) * RR.PITCH, math.floor(",
     "gx, gy = math.floor(vx / RR.PITCH + 0.5 + 1e-6) * RR.PITCH, math.floor(", 1, 1),   # (v2: the global lattice, as is)
    ("routes.py", "s", "sp.Contains(_pn.VECTOR2I(int(i * RR.PITCH * 1e6), int(j * RR.PITCH * 1e6)))",
     "sp.Contains(_pn.VECTOR2I(int((i + g.i0) * RR.PITCH * 1e6), int(j * RR.PITCH * 1e6)))", 1, 1),

    ("pairs.py", "s", "x, y = ii * RR.PITCH, jj * RR.PITCH", "x, y = (ii + g.i0) * RR.PITCH, jj * RR.PITCH", 1, 1),
    ("pairs.py", "r", r"int\(\(min\(p\[0\] for p in pts\) - (\w+)\) / RR\.PITCH\)",
     r"int((min(p[0] for p in pts) - \1) / RR.PITCH) - g.i0", 1, 1),
    ("pairs.py", "r", r"int\(\(max\(p\[0\] for p in pts\) \+ (\w+)\) / RR\.PITCH\)",
     r"int((max(p[0] for p in pts) + \1) / RR.PITCH) - g.i0", 1, 1),
    ("pairs.py", "s", "int((min(xs) - mg) / RR.PITCH)", "int((min(xs) - mg) / RR.PITCH) - g.i0", 1, 1),
    ("pairs.py", "s", "int((max(xs) + mg) / RR.PITCH)", "int((max(xs) + mg) / RR.PITCH) - g.i0", 1, 1),

    ("edge_plan.py", "s", "RS.local_copper(R, L, (-1.0, -1.0, W + 1.0, H + 1.0), round_pads=True)",
     "RS.local_copper(R, L, (R.g.x0 - 1.0, -1.0, R.g.x0 + W + 1.0, H + 1.0), round_pads=True)", 1, 1),
    ("edge_plan.py", "s", "if not (0.5 <= x <= R.g.w - 0.5 and 0.5 <= y <= R.g.h - 0.5):",
     "if not (R.g.x0 + 0.5 <= x <= R.g.x0 + R.g.w - 0.5 and 0.5 <= y <= R.g.h - 0.5):", 1, 1),
    ("edge_plan.py", "s", "(\"J701's slot-side gap\", (5.4, 33.8))", "(\"J701's slot-side gap\", O.bp((5.4, 33.8)))", 1, 1),

    ("board.py", "s", "    full = [(0, 0), (O.W, 0), (O.W, O.L), (0, O.L)]\n",
     "    full = [(0, 0), (O.W, 0), (O.W, O.L), (0, O.L)]\n"
     "    if getattr(O, \"X_MIN\", 0.0):                # (the west bulge) the planes reach the lobe\n"
     "        full = [(O.X_MIN, 0), (O.W, 0), (O.W, O.L), (O.X_MIN, O.L)]\n", 1, 1),
]


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    d = os.path.abspath(sys.argv[1])
    check = "--check" in sys.argv[2:]
    if os.path.exists(os.path.join(d, "router.py")) and MARK in open(os.path.join(d, "router.py")).read():
        print("patch_negx: %s is patched already: nothing to do" % d)
        return 0
    if os.path.exists(os.path.join(d, "router.py")) and MARK_V1 in open(os.path.join(d, "router.py")).read():
        print("patch_negx: STOP, %s carries v1 of this patch (x0 + i * PITCH): restore its six files first" % d)
        return 1
    out, bad = {}, []
    for f, kind, old, new, lo, hi in EDITS:
        s = out.get(f)
        if s is None:
            s = open(os.path.join(d, f)).read()
        if kind == "s":
            n = s.count(old)
            s2 = s.replace(old, new)
        else:
            s2, n = re.subn(old, new, s)
        print("  %-12s %d  %s" % (f, n, (old if kind == "s" else "re " + old).strip()[:90]))
        if not lo <= n <= hi:
            bad.append("%s: %d of %r (allowed %d-%d)" % (f, n, old[:60], lo, hi))
        out[f] = s2
    ol = os.path.join(d, "outline.py")
    same = os.path.samefile(d, GEN)
    ol_txt = open(ol).read()
    need_ol = "def bp(" not in ol_txt
    if need_ol and (same or md5(ol) != md5(PRE_OUTLINE)):
        bad.append("outline.py has no bulge (bp) and is not the pre-bulge copy: do it by hand")
    if bad:
        print("patch_negx: STOP, nothing written:\n  " + "\n  ".join(bad))
        return 1
    if check:
        print("patch_negx: --check: every anchor found; outline.py %s" % ("would be gen/'s" if need_ol else "has the bulge"))
        return 0
    for f, s in out.items():
        p = os.path.join(d, f)
        open(p + ".new", "w").write(s)
        shutil.copymode(p, p + ".new")
        os.replace(p + ".new", p)
    if need_ol:
        shutil.copy2(os.path.join(GEN, "outline.py"), ol)
        print("  outline.py: gen/'s (the copy's was the pre-bulge one)")
    print("patch_negx: %s patched (%s)" % (d, ", ".join(sorted(out))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
