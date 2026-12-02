#!/usr/bin/env python3
"""ffrow_study.py [BOARD] [--box x0,y0,x1,y1] -- the flip-flop row's numbers for docs/RC3_PLAN.md (Pod layout agent 9,
2026-12-01; strategy review B6).  Read-only: it measures a routed board (default hardware/'s) in board mm.

Prints, for the box (default x 28-52, y 53.5-70): parts, pads and courtyard cover per face; vias by kind; track length
per layer; each net's filled copper per layer; +2V5_CML's copper over the whole board (tracks by layer and width, fills
by layer); and, for each decoupling capacitor RC2 could not place and each flip-flop NTC, how many 0402 sites are free
of every courtyard within reach of its target pad.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "gen"))
if "--inside" not in sys.argv:
    import subprocess, kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=ROOT))
import pcbnew
import board_frame

args = [a for a in sys.argv[1:] if a != "--inside"]
BOX = (28.0, 53.5, 52.0, 70.0)
if "--box" in args:
    BOX = tuple(float(v) for v in args[args.index("--box") + 1].split(","))
    del args[args.index("--box"):args.index("--box") + 2]
PATH = os.path.abspath(args[0]) if args else os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pcb")
cx, cy = board_frame.corner(PATH)                 # the outline's top-left corner on the file's own page
board = pcbnew.LoadBoard(PATH)
mm, to = pcbnew.FromMM, pcbnew.ToMM


def bxy(v):
    return (to(v.x) - cx, to(v.y) - cy)


def rect(x0, y0, x1, y1):
    s = pcbnew.SHAPE_POLY_SET(); s.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        s.Append(mm(x + cx), mm(y + cy))
    return s


def area(s):
    return s.Area() / 1e12


def clip(s, r):
    c = pcbnew.SHAPE_POLY_SET(s); c.BooleanIntersection(r); return c


R = rect(*BOX)
A = (BOX[2] - BOX[0]) * (BOX[3] - BOX[1])
inside = lambda x, y: BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]
print("board %s; box x %.1f-%.1f, y %.1f-%.1f = %.0f mm2" % (os.path.relpath(PATH, ROOT), BOX[0], BOX[2], BOX[1], BOX[3], A))

# parts, pads, courtyards
court = {"F": pcbnew.SHAPE_POLY_SET(), "B": pcbnew.SHAPE_POLY_SET()}
allcourt = {"F": pcbnew.SHAPE_POLY_SET(), "B": pcbnew.SHAPE_POLY_SET()}
n = {"F": [0, 0], "B": [0, 0]}
fps = {}
for fp in board.GetFootprints():
    side = "B" if fp.IsFlipped() else "F"
    fps[fp.GetReference()] = fp
    x, y = bxy(fp.GetPosition())
    c = pcbnew.SHAPE_POLY_SET(fp.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd))
    if c.OutlineCount():
        allcourt[side].BooleanAdd(c)
    if inside(x, y):
        n[side][0] += 1
        n[side][1] += sum(1 for p in fp.Pads() if p.GetNumber())
for side in "FB":
    c = clip(allcourt[side], R)
    print("%s: %d parts, %d pads (%.0f /cm2), courtyards %.0f mm2 = %.0f %% of the box" %
          (side, n[side][0], n[side][1], 100 * n[side][1] / A, area(c), 100 * area(c) / A))
both = pcbnew.SHAPE_POLY_SET(allcourt["F"]); both.BooleanAdd(allcourt["B"])
print("either face's courtyard: %.0f %% of the box; free on both faces: %.0f mm2" %
      (100 * area(clip(both, R)) / A, A - area(clip(both, R))))

# vias and tracks
lay = lambda l: board.GetLayerName(l)
vias = {}; tl = {}; cml_t = {}; cml_v = 0
for t in board.GetTracks():
    net = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        x, y = bxy(t.GetPosition())
        if net == "+2V5_CML":
            cml_v += 1
        if inside(x, y):
            k = "GND" if net == "GND" else "rail" if net.startswith("+") or net.startswith("ISNS") else "signal"
            vias[k] = vias.get(k, 0) + 1
        continue
    a, b = bxy(t.GetStart()), bxy(t.GetEnd())
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if net == "+2V5_CML":
        k = (lay(t.GetLayer()), round(to(t.GetWidth()), 2))
        cml_t[k] = cml_t.get(k, 0) + L
    # the part of the segment inside the box, by 0.1 mm samples
    m = max(1, int(L / 0.1))
    ins = sum(inside(a[0] + (b[0] - a[0]) * (i + .5) / m, a[1] + (b[1] - a[1]) * (i + .5) / m) for i in range(m)) * L / m
    if ins:
        k = (lay(t.GetLayer()), "GND" if net == "GND" else "rail" if net.startswith("+") else "signal")
        tl[k] = tl.get(k, 0) + ins
print("vias in the box: %s = %.0f /cm2" % (", ".join("%s %d" % kv for kv in sorted(vias.items())), 100 * sum(vias.values()) / A))
for l in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
    print("  tracks on %-6s: %s" % (l, ", ".join("%s %.0f mm" % (k[1], v) for k, v in sorted(tl.items()) if k[0] == l) or "none"))

# fills
fill = {}; cml_f = {}
for z in board.Zones():
    if z.GetIsRuleArea():
        continue
    net = z.GetNetname()
    for l in z.GetLayerSet().Seq():
        try:
            f = z.GetFilledPolysList(l)
        except Exception:
            continue
        if net == "+2V5_CML":
            cml_f[lay(l)] = cml_f.get(lay(l), 0) + area(f)
        a_ = area(clip(f, R))
        if a_ > 0.5:
            fill[(lay(l), net)] = fill.get((lay(l), net), 0) + a_
for l in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
    print("  fills on %-6s: %s" % (l, ", ".join("%s %.0f mm2 (%.0f %%)" % (k[1], v, 100 * v / A) for k, v in sorted(fill.items(), key=lambda kv: -kv[1]) if k[0] == l) or "none"))
print("+2V5_CML, whole board: %d vias; fills %s" % (cml_v, ", ".join("%s %.0f mm2" % kv for kv in sorted(cml_f.items()))))
print("  tracks (layer, width: mm): " + ", ".join("%s %.2f: %.1f" % (k[0], k[1], v) for k, v in sorted(cml_t.items())))

# free 0402 sites near each target pad: a 1.9 x 1.0 mm courtyard (either way round), on a 0.1 mm grid, on each face
def free_sites(ref, pin, reach):
    fp = fps.get(ref)
    if fp is None:
        return None
    pad = next((p for p in fp.Pads() if p.GetNumber() == pin), None)
    px, py = bxy(pad.GetPosition()) if pad else bxy(fp.GetPosition())
    out = {}
    for side in "FB":
        k = 0; best = None
        for i in range(-int(reach * 10), int(reach * 10) + 1, 2):
            for j in range(-int(reach * 10), int(reach * 10) + 1, 2):
                x, y = px + i / 10.0, py + j / 10.0
                d = math.hypot(i, j) / 10.0
                if d > reach:
                    continue
                for w, h in ((1.9, 1.0), (1.0, 1.9)):
                    r = rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                    r.BooleanIntersection(allcourt[side])
                    if area(r) < 1e-4:
                        k += 1
                        if best is None or d < best[0]:
                            best = (d, x, y)
                        break
        out[side] = (k, best)
    return (px, py), out


print("free 0402 sites (courtyard-free, 0.2 mm grid) within reach of each target:")
for name, ref, pin, reach in (("C380 at R301.1", "R301", "1", 2.2), ("C739 at R715.1", "R715", "1", 2.2),
                              ("C736/C738 at R716.1", "R716", "1", 2.2), ("C837 at R810.1", "R810", "1", 2.2),
                              ("C839 at R816.1", "R816", "1", 2.2), ("NTC under U201", "U201", None, 1.5),
                              ("NTC under U301", "U301", None, 1.5), ("C at U103.8", "U103", "8", 1.5),
                              ("C at U103.13", "U103", "13", 1.5)):
    r = free_sites(ref, pin, reach)
    if r is None:
        print("  %s: no %s" % (name, ref)); continue
    (px, py), out = r
    print("  %-22s (%.1f, %.1f) reach %.1f: %s" % (name, px, py, reach, "; ".join(
        "%s %d sites%s" % (s, out[s][0], (", nearest %.1f mm at (%.1f, %.1f)" % out[s][1]) if out[s][1] else "") for s in "FB")))
