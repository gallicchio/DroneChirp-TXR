"""Shared geometry: footprints (fplib), pad placement, obstacle loading, launch boxes."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _M = _os.path.dirname(_os.path.dirname(_HERE))
import json, math, re
FPL = json.load(open(_os.path.join(_HERE, "fplib.json")))
NET = open(_os.path.join(_M, "build", "rc3", "frozen_hw_rc3_10", "checks", "netlist.net")).read()
COMPS = dict((r, f.split(":")[-1]) for r, v, f in re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', NET))
VALS = dict((r, v) for r, v, f in re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', NET))
PINNET = {}
for m in re.finditer(r'\(net\s*\(code "?\d+"?\)\s*\(name "([^"]*)"\)(.*?)\n\t\t\)', NET, re.S):
    for r, n in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', m.group(2)):
        PINNET[(r, n)] = m.group(1).split("/")[-1]


def xf(dx, dy, rot, side):
    if side == "B":
        dy = -dy
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return (dx * c + dy * s, -dx * s + dy * c)


def pads_of(ref, x, y, rot, side):
    """[(num, net, (cx, cy), (x0, y0, x1, y1))] board mm."""
    f = FPL[COMPS[ref]]
    out = []
    for num, (dx, dy), (w, h) in f["pads"]:
        ox, oy = xf(dx, dy, rot, side)
        ww, hh = (w, h) if round(rot) % 180 == 0 else (h, w)
        cx, cy = x + ox, y + oy
        out.append((num, PINNET.get((ref, num), ""), (cx, cy), (cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2)))
    return out


def court(ref, x, y, rot, side):
    f = FPL[COMPS[ref]]
    a, b, c, d = f["crt"] if f["crt"] else (-0.6, -0.6, 0.6, 0.6)
    pts = [xf(u, v, rot, side) for u, v in ((a, b), (c, d), (a, d), (c, b))]
    return (x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts), y + max(p[1] for p in pts))


def launch_boxes(cx, cy):
    return [(cx - h, cy - k, cx + h, cy + k) for h, k in ((3.1, 3.1), (3.9, 1.6), (1.6, 3.9), (2.8, 2.8))]
