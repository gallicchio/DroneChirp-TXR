#!/usr/bin/env python3
"""fork_lib.py SRC DST (E7, agent 23f): the pod's tools/rc3/neck_lib.py (v2e) -> the ECP5's tools/route_neck_lib.py.
Every replacement must hit exactly once."""
import sys
s = open(sys.argv[1]).read()
R = [
('''"""neck_lib.py -- (Pod layout agent 23f, 2026-12-17) narrow same-net joins on a KiCad board, for neck_gate.py and
fix_necks.py.  KiCad's Python.
''', '''"""route_neck_lib.py -- (Pod agent 23f, 2026-12-18, E7: the pod's tools/rc3/neck_lib.py v2e, forked for the ECP5 under
tools/route_*) narrow same-net joins on a KiCad board, for route_neck_gate.py and route_fix_necks.py.  KiCad's Python.

(ECP5) The limit is 0.127 mm (MIN_NECK) except for a track, via or pad that meets a BGA_FANOUT rule area
(gen/board.rule_areas: the FPGA's and the eMMC's ball fields), where the escapes run at 0.1 mm by the "BGA fanout" rule
and the limit is BGA_NECK, 0.1 mm, as gen/project.py's "BGA fanout escapes" rule holds KiCad's connection_width ("A.Type
!= 'Zone' && A.intersectsArea('BGA_FANOUT')": the pours keep 0.127 everywhere).  A join's limit is the lesser of its two
items' (Item.lim).  A board with no such area (the pod's) is measured exactly as the pod's neck_lib does.
'''),
('''MIN_NECK = 0.127
''', '''MIN_NECK = 0.127
BGA_AREA = "BGA_FANOUT"    # (ECP5) the rule areas whose items' limit is BGA_NECK
BGA_NECK = 0.1             # (ECP5) gen/project.py's "BGA fanout" (track_width) and "BGA fanout escapes" (connection_width)
'''),
('''    __slots__ = ("i", "kind", "net", "layers", "a", "b", "r", "obj", "zl", "poly", "box", "length")
''', '''    __slots__ = ("i", "kind", "net", "layers", "a", "b", "r", "obj", "zl", "poly", "box", "length", "lim")
'''),
('''        self.length = math.dist(a, b) if kind == "trk" else 0.0
''', '''        self.length = math.dist(a, b) if kind == "trk" else 0.0
        self.lim = MIN_NECK                      # (ECP5) BGA_NECK for a track, via or pad meeting BGA_FANOUT (Board._add)
'''),
('''    @property
    def good(self):
        return self.proper or self.neck >= MIN_NECK
''', '''    @property
    def lim(self):
        return min(self.A.lim, self.B.lim)

    @property
    def good(self):
        return self.proper or self.neck >= self.lim
'''),
('''        self.b = board
        self.cu = list(board.GetEnabledLayers().CuStack())
''', '''        self.b = board
        self.cu = list(board.GetEnabledLayers().CuStack())
        self.bga = []                            # (ECP5) the BGA_FANOUT rule areas: (box, outline polygon set)
        for z in board.Zones():
            if z.GetIsRuleArea() and z.GetZoneName() == BGA_AREA:
                bb = z.GetBoundingBox()
                self.bga.append(((T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())),
                                 pcbnew.SHAPE_POLY_SET(z.Outline())))
'''),
('''        it = Item(len(self.items), kind, net, layers, a, b, r, obj, box, zl, poly)
''', '''        it = Item(len(self.items), kind, net, layers, a, b, r, obj, box, zl, poly)
        if self.bga and kind != "fill" and self._in_bga(it):
            it.lim = BGA_NECK
'''),
('''    # ---- joins
    def _pair(self, A, B, layer):
''', '''    def _in_bga(self, it):
        """(ECP5) track, via or pad it meets a BGA_FANOUT area (on any of its layers: the areas are on every copper layer)"""
        for (x0, y0, x1, y1), P in self.bga:
            if it.box[0] > x1 or it.box[2] < x0 or it.box[1] > y1 or it.box[3] < y0:
                continue
            if it.kind == "trk":
                if P.Collide(pcbnew.SEG(V(it.a), V(it.b)), F(it.r)):
                    return True
            elif it.kind == "via":
                if P.Collide(V(it.a), F(it.r)):
                    return True
            else:
                s = pcbnew.SHAPE_POLY_SET(item_poly(it, it.layers[0]))
                try:
                    s.BooleanIntersection(P)
                except TypeError:
                    s.BooleanIntersection(P, pcbnew.SHAPE_POLY_SET.PM_FAST)
                if s.OutlineCount():
                    return True
        return False

    # ---- joins
    def _pair(self, A, B, layer):
'''),
('''                if deep_inside(X, layer, Y.a, MIN_NECK / 2):
''', '''                if deep_inside(X, layer, Y.a, min(X.lim, Y.lim) / 2):
'''),
('''            return self._join(A, B, X, Y, layer, c >= MIN_NECK, c, cen, cen, 0.0)
''', '''            return self._join(A, B, X, Y, layer, c >= min(X.lim, Y.lim), c, cen, cen, 0.0)
'''),
('''                   deep_inside(C, j.layer, p, MIN_NECK / 2) for C in its):
''', '''                   deep_inside(C, j.layer, p, j.lim / 2) for C in its):
'''),
]
for old, new in R:
    n = s.count(old)
    if n != 1:
        raise SystemExit("fork_lib: %d hits for %r" % (n, old[:80]))
    s = s.replace(old, new)
open(sys.argv[2], "w").write(s)
print("fork_lib: %d replacements -> %s" % (len(R), sys.argv[2]))
