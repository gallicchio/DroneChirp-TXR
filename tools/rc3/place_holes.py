"""place_holes.py PLACEMENT.json HW_DIR REF[,REF...] [--json OUT] -- (Pod layout agent 16, 2026-12-09) the hole check
tools/rc3/place_moves.py runs on the parts it moves.  KiCad's Python (tools/kienv.python()).

Every part of PLACEMENT is placed as gen/board.place_parts places it (its footprint from HW_DIR/lib/DroneChirp.pretty by
the netlist HW_DIR/checks/netlist.net, at (x, y), flipped for B, then turned).  For each part in REF, three tests against
every other part's holes and pads, at the board's own rules (gen/project.py, hardware/DroneChirp-TXR.kicad_pro):
  - each of its copper pads against every hole of the other parts, NPTH always and PTH of another net:
    min_hole_clearance (0.2 mm, copper edge to hole edge; KiCad's DRC "hole_clearance");
  - each of its holes against every copper pad of the other parts (another net, or any for an NPTH): the same;
  - each of its holes against every hole of the other parts: min_hole_to_hole (0.25 mm, edge to edge).
A pad's copper is its outline on its own layers (KiCad's effective shape); a hole is KiCad's effective hole shape (a
slot as a segment).  The holes of a placement are the footprints' (mounting holes, connector pegs, through-hole pins):
vias come later, with the copper.  Prints each failure with the gap found and exits 1 if there is any (the reason: 9c's
move of C410 to (48.5, 9.4) put its ground pad 0.4 mm from J1's 1.02 mm peg hole at (49.29, 9.09), centre to centre,
which nothing caught before pb3's DRC)."""
import json, os, sys
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(M, "tools"))
import pcbnew                               # noqa: E402
from sexp import parse, kids, kid, val      # noqa: E402

HOLE_CLEAR = 0.2      # mm, min_hole_clearance (gen/project.py; hardware/DroneChirp-TXR.kicad_pro)
HOLE_TO_HOLE = 0.25   # mm, min_hole_to_hole (the same)
OX, OY = 100.0, 100.0  # any page offset: the test is relative

a = sys.argv[1:]
out = None
if "--json" in a:
    k = a.index("--json"); out = a[k + 1]; del a[k:k + 2]
plan_path, hw, refs = a[0], a[1], [r for r in a[2].split(",") if r]
plan = json.load(open(plan_path))["place"]
doc = parse(open(os.path.join(hw, "checks", "netlist.net"), encoding="utf-8").read())[0]
fpid = {val(kid(c, "ref")): val(kid(c, "footprint")) for c in kids(kid(doc, "components"), "comp")}
pin_net = {}
for n in kids(kid(doc, "nets"), "net"):
    for x in kids(n, "node"):
        pin_net[(val(kid(x, "ref")), val(kid(x, "pin")))] = val(kid(n, "name"))
libdir = os.path.join(hw, "lib", "DroneChirp.pretty")
iu = pcbnew.FromMM
fps, missing = {}, [r for r in refs if r not in plan or not fpid.get(r)]
if missing:
    raise SystemExit("place_holes: not in the placement or the netlist: %s" % ", ".join(missing))
board = pcbnew.BOARD()                      # (a footprint's shapes want a board, as gen/board.place_parts has)
for ref, (x, y, rot, side) in plan.items():
    f = fpid.get(ref)
    if not f or f.endswith(":"):
        continue
    fp = pcbnew.FootprintLoad(libdir, f.split(":", 1)[1])
    if fp is None:
        raise SystemExit("place_holes: footprint %s not in %s" % (f, libdir))
    board.Add(fp)
    fp.SetPosition(pcbnew.VECTOR2I(iu(OX + x), iu(OY + y)))
    if side == "B":
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fps[ref] = fp


def pads_of(ref):
    """(label, net or None, copper shape or None, hole shape or None, hole is plated) for each pad of a part"""
    res = []
    for p in fps[ref].Pads():
        num = p.GetNumber()
        net = pin_net.get((ref, num)) if num else None
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        cu = None
        lays = [L for L in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(L)]
        if lays and not (npth and p.GetSizeX() <= p.GetDrillSizeX()):
            cu = p.GetEffectiveShape(lays[0])
        hole = p.GetEffectiveHoleShape() if p.HasHole() else None
        c = p.GetPosition()
        res.append(("%s.%s" % (ref, num or "hole"), net, cu, hole, not npth, (c.x / 1e6 - OX, c.y / 1e6 - OY)))
    return res


def gap(a_, b_):
    """the edge-to-edge distance of two shapes, mm (0 when they touch or overlap), by halving on Collide"""
    if a_.Collide(b_, 0):
        return 0.0
    lo, hi = 0.0, 10.0
    if not a_.Collide(b_, iu(hi)):
        return hi
    for _ in range(24):
        mid = (lo + hi) / 2
        if a_.Collide(b_, iu(mid)):
            hi = mid
        else:
            lo = mid
    return round(lo, 3)


bad = []
others = [r for r in fps if r not in refs]
near = 6.0                                  # mm: only parts whose origin is this close plus their size are compared
for ref in refs:
    mine = pads_of(ref)
    bb = fps[ref].GetBoundingBox(False)
    for o in list(fps):
        if o == ref:
            continue
        ob = fps[o].GetBoundingBox(False)
        if (ob.GetLeft() > bb.GetRight() + iu(near) or ob.GetRight() < bb.GetLeft() - iu(near) or
                ob.GetTop() > bb.GetBottom() + iu(near) or ob.GetBottom() < bb.GetTop() - iu(near)):
            continue
        theirs = pads_of(o)
        for la, na, cua, ha, pla, xya in mine:
            for lb, nb, cub, hb, plb, xyb in theirs:
                tests = []
                if cua is not None and hb is not None and (not plb or na != nb or na is None):
                    tests.append(("copper to hole", cua, hb, HOLE_CLEAR, lb, xyb))
                if ha is not None and cub is not None and (not pla or na != nb or na is None):
                    tests.append(("hole to copper", ha, cub, HOLE_CLEAR, lb, xyb))
                if ha is not None and hb is not None:
                    tests.append(("hole to hole", ha, hb, HOLE_TO_HOLE, lb, xyb))
                for what, s1, s2, rule, lab, xy in tests:
                    if s1.Collide(s2, iu(rule)):
                        g = gap(s1, s2)
                        bad.append(dict(part=ref, pad=la, net=na, what=what, other=lab, other_net=nb, at=xy, gap=g,
                                        rule=rule, plated=plb if what != "hole to copper" else pla))
for b in bad:
    print("   HOLE: %s %s (%s) %s %s%s at (%.2f, %.2f): %.3f mm, rule %.2f" % (
        b["part"], b["pad"], b["net"] or "no net", b["what"], b["other"],
        "" if b["what"] == "hole to copper" else (" (PTH)" if b["plated"] else " (NPTH)"), b["at"][0], b["at"][1],
        b["gap"], b["rule"]))
print("place_holes: %d moved part(s), %d hole clearance failure(s) (copper to hole %.2f mm, hole to hole %.2f mm)" % (
    len(refs), len(bad), HOLE_CLEAR, HOLE_TO_HOLE))
if out:
    json.dump(bad, open(out, "w"), indent=1)
sys.exit(1 if bad else 0)
