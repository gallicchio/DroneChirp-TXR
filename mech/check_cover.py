#!/usr/bin/env python3
"""(DroneChirp-TXR: the mech agent's port of DroneChirp-ECP5's mech/check_cover.py, 2026-11-26.  The foams and the caps
as obstacles, and the zone's h with the foams' cut-outs: the mech helper (foam), 2026-11-26.)
Check the printed cover (the STLs) against the placement: every part's clearance to the shells, to the foams and to
the caps as fitted, every connector's opening (its plug against the shells and the foams, its cap out), the regulated
zone's enclosure, the foams' fit in their shells, the mid-span supports (cover.scad's PROPS: each post's tip, the
bare board under its disc, the heat it leaks; the lugs on the pod's mounting holes), the screws, and the cover's mass.
Any interference is a failure (exit 1).

    python3 mech/check_cover.py [--placement build/la6/pl_la6a.json] [--top mech/cover_top.stl]
                                [--bottom mech/cover_bottom.stl] [--foam-roof mech/cover_foam_roof.stl]
                                [--foam-floor mech/cover_foam_floor.stl] [--caps-fitted mech/cover_caps_fitted.stl]
                                [--out mech/check_cover.txt]

The parts are mech/parts.py's: each part a set of boxes from its 3D model (or data sheet), each connector a mating
envelope (the plug, or the lid / tool that must reach it).  The cover is read from the STLs alone, un-mirrored into the
board's frame (cover.scad mirrors y to make them right-handed).

Clearance is the L-infinity distance (the largest of the x, y and z gaps) from a part's box to the nearest triangle of
either shell, found by bisection on exact box-triangle overlap tests (separating axes).  It is never larger than the
true distance, so it errs safe; it is exact for faces square to the axes, which is nearly all of this cover.  A box with
no triangle crossing it is also tested for lying wholly inside a shell.  "Above" is the vertical gap from a part's top
(a bottom part's underside) to the shell over (under) it.
"""
import argparse
import math
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts as M  # noqa: E402

O = M.O
PETG = 1.27            # g/cm3, printed solid (PETG 1.27; ASA 1.07)
PE = 0.030             # g/cm3, the foams (closed-cell PE, about 30 kg/m3)
TALL = 1.5             # a "tall" part, mm
WARN = 0.3             # a clearance under this is listed as tight
DMAX = 20.0            # clearances are reported up to this


# ---- STL ------------------------------------------------------------------------------------------------------------------
def load_stl(path):
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = np.array(re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data), dtype=float).reshape(-1, 3, 3)
    else:
        n = struct.unpack("<I", data[80:84])[0]
        rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        v = rec["v"].astype(float)
    v[:, :, 1] *= -1.0               # un-mirror: the board's frame
    v = v[:, ::-1, :]                # and keep the triangles' winding outward
    return v


def volume(v):
    return float(np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6.0)


def manifold(v):
    from collections import Counter
    e = Counter()
    k = np.round(v, 4)
    for t in k:
        a, b, c = map(tuple, t)
        for p, q in ((a, b), (b, c), (c, a)):
            e[(p, q) if p < q else (q, p)] += 1
    return sum(1 for n in e.values() if n != 2)


# ---- geometry ---------------------------------------------------------------------------------------------------------------
class Shell:
    def __init__(self, name, v):
        self.name, self.v = name, v
        self.lo, self.hi = v.min(axis=1), v.max(axis=1)

    def near(self, box, d):
        lo, hi = np.array(box[:3]) - d, np.array(box[3:]) + d
        m = np.all(self.hi >= lo, axis=1) & np.all(self.lo <= hi, axis=1)
        return self.v[m]


def overlap(tris, c, h):
    """Which triangles (N,3,3) overlap the box centre c, half sizes h (separating axes, Akenine-Moller)."""
    if len(tris) == 0:
        return np.zeros(0, bool)
    v = tris - c
    sep = np.zeros(len(v), bool)
    for i in range(3):
        sep |= (v[:, :, i].min(axis=1) > h[i]) | (v[:, :, i].max(axis=1) < -h[i])
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]
    n = np.cross(e[0], e[1])
    d = np.einsum("ij,ij->i", n, v[:, 0])
    r = np.abs(n) @ h
    sep |= np.abs(d) > r + 1e-12
    for ej in e:
        z = np.zeros(len(ej))
        for a in (np.stack([z, -ej[:, 2], ej[:, 1]], 1), np.stack([ej[:, 2], z, -ej[:, 0]], 1),
                  np.stack([-ej[:, 1], ej[:, 0], z], 1)):
            p = np.einsum("ij,ikj->ik", a, v)
            r = np.abs(a) @ h
            sep |= (p.min(axis=1) > r + 1e-12) | (p.max(axis=1) < -r - 1e-12)
    return ~sep


def inside(tris, p):
    """Is point p inside the closed surface (ray parity along a skew direction)?"""
    dvec = np.array([0.5773, 0.6123, 0.5401])
    dvec /= np.linalg.norm(dvec)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    pv = np.cross(dvec, e2)
    det = np.einsum("ij,ij->i", e1, pv)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = p - v0
    u = np.einsum("ij,ij->i", tv, pv) * inv
    qv = np.cross(tv, e1)
    w = (qv @ dvec) * inv
    t = np.einsum("ij,ij->i", e2, qv) * inv
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0)
    return int(hit.sum()) % 2 == 1


def clearance(shells, box, dmax=DMAX):
    """L-infinity clearance from a box to the shells: > 0 clear, < 0 the depth of an interference, dmax if farther."""
    box = np.array(box, float)
    c, h = (box[:3] + box[3:]) / 2, np.maximum((box[3:] - box[:3]) / 2, 1e-4)
    tris = np.concatenate([s.near(box, dmax) for s in shells]) if shells else np.zeros((0, 3, 3))
    if len(tris) == 0:
        return dmax
    if overlap(tris, c, h).any():
        lo, hi = 0.0, float(h.min())                  # shrink until it stops touching: the interference's depth
        for _ in range(14):
            mid = (lo + hi) / 2
            (lo, hi) = (mid, hi) if overlap(tris, c, np.maximum(h - mid, 1e-4)).any() else (lo, mid)
        return -max(lo, 0.01)
    for s in shells:                                   # wholly inside a shell?
        if len(s.v) and np.all(box[:3] > s.lo.min(axis=0)) and np.all(box[3:] < s.hi.max(axis=0)) and inside(s.v, c):
            return -float(h.min())
    if not overlap(tris, c, h + dmax).any():
        return dmax
    lo, hi = 0.0, dmax
    for _ in range(16):
        mid = (lo + hi) / 2
        (lo, hi) = (lo, mid) if overlap(tris, c, h + mid).any() else (mid, hi)
    return hi


def ray_z(tris, x, y, z0, up=True):
    """The first surface a vertical ray from (x, y, z0) meets going up (down): its z, or None."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    l1 = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / det
    l2 = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / det
    m = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l1 + l2 <= 1 + 1e-9)
    z = a[:, 2] + l1 * (b[:, 2] - a[:, 2]) + l2 * (c[:, 2] - a[:, 2])
    z = z[m & ((z > z0) if up else (z < z0))]
    if len(z) == 0:
        return None
    return float(z.min() if up else z.max())


def above(shells, box, side):
    """Vertical gap from the part's top (bottom part: its underside) to the shell over (under) it, on a grid."""
    up = side == "F"
    z0 = box[5] if up else box[2]
    best = None
    tris = np.concatenate([s.near([box[0], box[1], -60, box[3], box[4], 60], 0.01) for s in shells])
    for x in np.linspace(box[0], box[3], 5):
        for y in np.linspace(box[1], box[4], 5):
            z = ray_z(tris, x, y, z0, up)
            if z is not None:
                g = (z - z0) if up else (z0 - z)
                best = g if best is None else min(best, g)
    return best


# ---- the regulated zone ---------------------------------------------------------------------------------------------------
def h_eff(gap_mm, foam_mm, h_out, wall=1.6):
    """A 1-D estimate of the cover's effective h over the zone, per face (W/m2 K): board -> air gap (conduction, no
    convection: Ra < 1708 for these gaps; radiation board to foam, both e 0.9) -> foam (PE, k 0.038) -> PETG
    (k 0.20) -> the outside air (h_out, sim/thermal.py's bare-board h for the case)."""
    return h_stack(gap_mm, foam_mm, wall, h_out)


def h_stack(gap_mm, foam_mm, petg_mm, h_out, e=0.9):
    """h_eff's stack with any thickness of PETG (a cap's stem and flange, or the wall), and the emissivity e of what is
    under the air gap (the board and plastic parts 0.9, against the foam's or the PETG's 0.9)."""
    t_mean = 273.15 + 55.0
    h_rad = 4 * 5.67e-8 * t_mean ** 3 / (1 / e + 1 / 0.9 - 1)
    r = (1.0 / (0.028 / (max(gap_mm, 0.05) / 1000.0) + h_rad) + (foam_mm / 1000.0) / 0.038 + (petg_mm / 1000.0) / 0.20
         + 1.0 / h_out)
    return 1.0 / r


def ray_in(tris, x, y, z0, up):
    """Along a vertical ray from (x, y, z0): the first surface it meets, and the length it runs inside the solid."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    l1 = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / det
    l2 = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / det
    m = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l1 + l2 <= 1 + 1e-9)
    z = a[:, 2] + l1 * (b[:, 2] - a[:, 2]) + l2 * (c[:, 2] - a[:, 2])
    z = np.unique(np.round(z[m & ((z > z0) if up else (z < z0))], 5))
    if len(z) < 2:
        return None, 0.0
    z = z if up else z[::-1]
    return float(z[0]), float(np.abs(z[1::2] - z[0::2][:len(z[1::2])]).sum())


METAL = ("Harwin_S03", "MMCX_", "SMA_")     # parts whose tops are bare metal (the cans, the jacks): e about 0.1
E_METAL = 0.1


def zone_cells(P, top, bot, froof, ffloor, caps):
    """The 1-D stack per 1 mm cell of the zone, each face: (air gap from the part's top or the board, foam, PETG, the
    emissivity under the gap)."""
    xs, ys = np.arange(1.5, O.W - 1.0, 1.0), np.arange(O.ZONE[2] + 0.5, O.ZONE[3], 1.0)
    B = np.array([b + [E_METAL if p["fp"].startswith(METAL) else 0.9] for p in P.values() for b in p["boxes"]]
                 or [[0] * 7], float)
    out = {"F": [], "B": []}
    for x in xs:
        col = B[(B[:, 0] <= x) & (B[:, 3] >= x)]
        for y in ys:
            here = col[(col[:, 1] <= y) & (col[:, 4] >= y)]
            for face, sh, fo in (("F", top, froof), ("B", bot, ffloor)):
                up = face == "F"
                k = here[:, 5] > 0.01 if up else here[:, 2] < -M.T - 0.01
                if k.any():
                    i = int(here[k, 5].argmax()) if up else int(here[k, 2].argmin())
                    z0, e = (here[k][i, 5] if up else here[k][i, 2]), here[k][i, 6]
                else:
                    z0, e = (0.0 if up else -M.T), 0.9
                hits = {}
                for k, s in (("shell", sh), ("foam", fo), ("cap", caps)):
                    hits[k] = ray_in(s.near([x, y, -60, x, y, 60], 0.01), x, y, z0, up)
                first = [h[0] for h in hits.values() if h[0] is not None]
                if not first:
                    continue
                z1 = min(first) if up else max(first)
                out[face].append((abs(z1 - z0), hits["foam"][1], hits["shell"][1] + hits["cap"][1], e))
    return out


def zone_check(top, bot, lines):
    zy0, zy1 = O.ZONE[2], O.ZONE[3]
    xs = np.arange(1.5, O.W - 1.0, 1.0)
    ys = np.arange(zy0 + 0.5, zy1, 1.0)
    roofs, floors, open_top, open_bot = [], [], [], []
    for x in xs:
        for y in ys:
            zt = ray_z(top.near([x, y, -60, x, y, 60], 0.01), x, y, 0.01, True)
            zb = ray_z(bot.near([x, y, -60, x, y, 60], 0.01), x, y, -M.T - 0.01, False)
            (open_top.append((x, y)) if zt is None else roofs.append(zt))
            (open_bot.append((x, y)) if zb is None else floors.append(zb))
    n = len(xs) * len(ys)
    # the end walls (over the slots) and the side walls: rays from the zone's middle outward
    ends, sides = [], []
    zt_s = np.arange(1.2, 11.5, 1.0)
    for x in np.arange(2.0, O.W - 1.5, 2.0):
        for z in list(zt_s) + list(-M.T - np.arange(1.5, 7.5, 1.0)):
            sh = top if z > 0 else bot
            for y0, d in ((zy0 + 10, -1), (zy1 - 10, 1)):
                hit = _ray_h(sh, np.array([x, y0, z]), np.array([0.0, d, 0.0]))
                ends.append(hit is not None and abs(hit - y0) < 20)
    for y in np.arange(zy0 + 1.0, zy1, 2.0):
        for z in list(zt_s) + list(-M.T - np.arange(1.5, 7.5, 1.0)):
            sh = top if z > 0 else bot
            for d in (-1, 1):
                hit = _ray_h(sh, np.array([O.W / 2, y, z]), np.array([d, 0.0, 0.0]))
                sides.append(hit is not None and abs(hit - O.W / 2) < O.W / 2 + 2.5)
    lines.append("")
    lines.append("THE REGULATED ZONE (x 0-%g, y %g-%g, both faces), as sim/thermal.py's cover cases assume it" % (O.W, zy0, zy1))
    lines.append("  roof over the board:  %5.1f %% of a 1 mm grid covered; openings at %d points (the capped ports)"
                 % (100.0 * len(roofs) / n, len(open_top)))
    lines.append("  floor under it:       %5.1f %% covered; openings at %d points" % (100.0 * len(floors) / n, len(open_bot)))
    lines.append("  end walls over the slots: %5.1f %% of rays stopped; side walls: %5.1f %% (the rest: the GNSS SMA notches)"
                 % (100.0 * np.mean(ends), 100.0 * np.mean(sides)))
    zr, zf = float(np.median(roofs)), float(np.median(floors))
    # the side walls' openings into the zone (the GNSS jacks' notches), on a 0.5 mm grid of rays outward
    for d, name in ((-1, "left"), (1, "right")):
        opn = 0
        for y in np.arange(zy0 + 0.25, zy1, 0.5):
            for z in np.arange(-M.T / 2 - 0.25, zr, 0.5):
                sh = top if z > -M.T / 2 else bot
                hit = _ray_h(sh, np.array([O.W / 2, y, z]), np.array([d, 0.0, 0.0]))
                opn += hit is None
        lines.append("  the %-5s side wall: %5.1f mm2 open (its GNSS jack's notch; a plug's 8 mm hex nut fills 55.4 mm2 of it)"
                     % (name, opn * 0.25))
    # under the end walls: rays along y at 0.5 mm from the board's faces, from inside the zone outward
    for y0, d, name in ((zy0 + 6, -1, "cold-end"), (zy1 - 6, 1, "jack-end")):
        for z, sh, face in ((0.5, top, "top"), (-M.T - 0.5, bot, "bottom")):
            xs_open = [x for x in np.arange(0.125, O.W, 0.25)
                       if (lambda h: h is None or abs(h - y0) > 12)(_ray_h(sh, np.array([x, y0, z]), np.array([0.0, d, 0.0])))]
            runs, start, prev = [], None, None
            for x in xs_open:
                if start is None or x - prev > 0.3:
                    if start is not None:
                        runs.append((start - 0.125, prev + 0.125))
                    start = x
                prev = x
            if start is not None:
                runs.append((start - 0.125, prev + 0.125))
            lines.append("  under the %s wall, %-6s face: %4.1f mm of its width open at 0.5 mm from the board (%s): the "
                         "gasket's length" % (name, face, 0.25 * len(xs_open), ", ".join("%.1f-%.1f" % r for r in runs)))
    return zr, zf, open_top, open_bot


def end_walls(top, bot):
    """The end walls' y ranges and how far the top (bottom) one stands from the board, measured on the STLs at x 40."""
    out = []
    for yo, d, br in ((0.0, 1, O.COLD_BRIDGES), (O.L - 2.0, -1, O.SMA_BRIDGES)):
        xb = min(((b[0] + b[1]) / 2 for b in br), key=lambda x: abs(x - 40.0))
        a = _ray_h(top, np.array([xb, yo, 5.0]), np.array([0.0, d, 0.0]))
        b = _ray_h(top, np.array([xb, a + d * 0.05, 5.0]), np.array([0.0, d, 0.0]))
        y0, y1 = min(a, b), max(a, b)
        yc = (y0 + y1) / 2
        zt = ray_z(top.near([xb, yc, -60, xb, yc, 60], 0.01), xb, yc, 0.01, True)
        zb = ray_z(bot.near([xb, yc, -60, xb, yc, 60], 0.01), xb, yc, -M.T - 0.01, False)
        out.append((y0, y1, zt, -M.T - zb))
    return out


def _ray_h(shell, p, d):
    """Distance along a horizontal axis ray to the first triangle; returns the hit coordinate on that axis."""
    ax = 0 if d[0] else 1
    box = [p[0] - 0.01, p[1] - 0.01, p[2] - 0.01, p[0] + 0.01, p[1] + 0.01, p[2] + 0.01]
    if d[ax] > 0:
        box[3 + ax] = 400
    else:
        box[ax] = -400
    tris = shell.near(box, 0.0)
    if len(tris) == 0:
        return None
    # intersect: solve in the plane perpendicular to the axis
    o = [i for i in range(3) if i != ax]
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = (b[:, o[0]] - a[:, o[0]]) * (c[:, o[1]] - a[:, o[1]]) - (c[:, o[0]] - a[:, o[0]]) * (b[:, o[1]] - a[:, o[1]])
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    X, Y = p[o[0]], p[o[1]]
    l1 = ((X - a[:, o[0]]) * (c[:, o[1]] - a[:, o[1]]) - (c[:, o[0]] - a[:, o[0]]) * (Y - a[:, o[1]])) / det
    l2 = ((b[:, o[0]] - a[:, o[0]]) * (Y - a[:, o[1]]) - (X - a[:, o[0]]) * (b[:, o[1]] - a[:, o[1]])) / det
    m = ok & (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
    w = a[:, ax] + l1 * (b[:, ax] - a[:, ax]) + l2 * (c[:, ax] - a[:, ax])
    w = w[m & ((w > p[ax]) if d[ax] > 0 else (w < p[ax]))]
    if len(w) == 0:
        return None
    return float(w.min() if d[ax] > 0 else w.max())


# ---- the mid-span supports (cover.scad's PROPS; the mode helper, 2026-12-01, review finding B7) -----------------------------
K_PETG, K_PAD = 0.20, 0.30     # W/m K: PETG, and silicone rubber (0.2-0.3; the higher figure, so the leak errs high)
PROP_DT = 65.0                 # K: a 65 C board against 0 C air
PROP_BUDGET = 0.05             # W: all the props together
PROP_CLEAR = 0.5               # mm: the least bare board round each disc
HEATERS = ("R_2512", "SOT-223")            # footprints: the heater resistors and their BCP56s
SCAD = os.path.join(HERE, "cover.scad")


def scad(name, default=None):
    """A value from cover.scad: a number, true/false, or a list of rows of numbers (PROPS)."""
    m = re.search(r"(?:^|;)[ \t]*%s\s*=\s*([^;]+);" % name, open(SCAD).read(), re.M)
    if not m:
        return default
    v = m.group(1).strip()
    if v in ("true", "false"):
        return v == "true"
    if v.startswith("["):
        return [[float(x) for x in r.split(",")] for r in re.findall(r"\[([^\[\]]*)\]", v[1:-1]) if r.strip()]
    return float(v)


def routed_tracks(path):
    """The segments and vias of a routed board on F.Cu and B.Cu, in the board's frame: (face, x1, y1, x2, y2, half
    width, net).  The board's offset in the file is found from the first slot's Edge.Cuts rectangle."""
    t = open(path).read()
    rects = [tuple(map(float, m.groups())) for m in re.finditer(
        r'\(gr_rect\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)(?:(?!\(gr_|\(uuid).)*?\(layer "Edge\.Cuts"\)', t, re.S)]
    if not rects:
        return []
    s0 = min(O.SLOTS)
    r0 = min((min(r[0], r[2]), min(r[1], r[3])) for r in rects)
    ox, oy = r0[0] - s0[0], r0[1] - s0[1]
    out = []
    for m in re.finditer(r'\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)\s*\(width ([-\d.]+)\)\s*'
                         r'\(layer "([FB])\.Cu"\)\s*\(net "([^"]*)"\)', t):
        x1, y1, x2, y2, w = map(float, m.groups()[:5])
        out.append((m.group(6), x1 - ox, y1 - oy, x2 - ox, y2 - oy, w / 2, m.group(7)))
    for m in re.finditer(r'\(via\s*(?:\(type [a-z_]+\)\s*)?\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([-\d.]+)\)(?:(?!\(uuid).)*?\(net "([^"]*)"\)', t, re.S):
        x, y, s = map(float, m.groups()[:3])
        out += [(f, x - ox, y - oy, x - ox, y - oy, s / 2, m.group(4)) for f in "FB"]
    return out


def _d_rect(x, y, r):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def _d_seg(x, y, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    l2 = vx * vx + vy * vy
    t = min(1.0, max(0.0, ((x - x1) * vx + (y - y1) * vy) / l2)) if l2 > 0 else 0.0
    return math.hypot(x - x1 - t * vx, y - y1 - t * vy)


def on_face(P, face):
    """Everything a part puts on that face of the board, as rectangles (x0, y0, x1, y1) by ref: its solids there, its
    courtyard, its pads (a through-hole part's on both faces)."""
    out = {}
    for ref, p in P.items():
        rects = [(b[0], b[1], b[3], b[4]) for b in p["boxes"]
                 if (face == "F" and b[5] > 0.01) or (face == "B" and b[2] < -M.T - 0.01)]
        fp = M.footprint(p["fp"])
        tht = any(pd[1] == "thru_hole" for pd in fp["pads"])
        if p["side"] == face or tht:
            if fp["crtyd"] is not None:
                b = M.to_board([fp["crtyd"][0], fp["crtyd"][1], 0, fp["crtyd"][2], fp["crtyd"][3], 0], p["x"], p["y"], p["rot"], p["side"])
                rects.append((b[0], b[1], b[3], b[4]))
            for pd in fp["pads"]:
                if tht or pd[1] != "thru_hole":
                    hw = max(pd[4], pd[5]) / 2
                    b = M.to_board([pd[2] - hw, pd[3] - hw, 0, pd[2] + hw, pd[3] + hw, 0], p["x"], p["y"], p["rot"], p["side"])
                    rects.append((b[0], b[1], b[3], b[4]))
        if rects:
            out[ref] = rects
    return out


def solid_columns(shell, x, y, half, step=0.1):
    """Round (x, y), on a grid of pitch step out to the radius `half`: each column's solid intervals along z."""
    tris = shell.near([x - half, y - half, -60, x + half, y + half, 60], 0.01)
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    g = np.arange(-half + step / 2, half, step) + 0.0113            # off the faces that lie on round numbers
    cols = []
    for dx in g:
        for dy in g:
            if dx * dx + dy * dy > half * half:
                continue
            px, py = x + dx, y + dy
            l1 = ((px - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (py - a[:, 1])) / det
            l2 = ((b[:, 0] - a[:, 0]) * (py - a[:, 1]) - (px - a[:, 0]) * (b[:, 1] - a[:, 1])) / det
            m = ok & (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
            z = np.sort(a[m, 2] + l1[m] * (b[m, 2] - a[m, 2]) + l2[m] * (c[m, 2] - a[m, 2]))
            if len(z) % 2 == 0 and len(z):
                cols.append((z[0::2], z[1::2]))
    return cols, step * step


def prop_check(P, top, bot, lines, fails, routed=None):
    """cover.scad's props: each post's tip against the board, the bare board under its disc, and the heat it leaks."""
    props = scad("PROPS") if scad("props", False) else None
    if not props:
        return []
    pad_d, pad_t, squeeze = scad("pad_d"), scad("pad_t"), scad("pad_squeeze")
    face = "B"                                                     # the props stand on the bottom shell's floor
    rects = on_face(P, face)
    trk = [t for t in (routed_tracks(routed) if routed else []) if t[0] == face and t[6] not in ("GND", "")]
    lines.append("")
    lines.append("THE MID-SPAN SUPPORTS (cover.scad PROPS: posts from the bottom shell's floor, a %.1f x %.1f mm silicone disc on each "
                 "tip, pressed in %.1f mm; they press the board up against the top shell's ledge)" % (pad_d, pad_t, squeeze))
    total, feats = 0.0, []
    for x, y in props:
        near = lambda s, px, py: s.near([px, py, -60, px, py, 60], 0.01)
        zt = ray_z(near(bot, x, y), x, y, -M.T - 0.001, False)            # the post's tip
        zfl = ray_z(near(bot, x, y + 4.0), x, y + 4.0, -M.T - 0.001, False)   # the floor's inside, beside it
        if zt is None or zfl is None:
            fails.append("no prop at (%.2f, %.2f) in the bottom shell" % (x, y))
            continue
        gap = -M.T - zt
        xe = 0.6 if x < O.W / 2 else O.W - 0.6
        ledge = ray_z(near(top, xe, y), xe, y, -0.3, True)                 # the top shell's ledge on the board beside it
        seated = ledge is not None and abs(ledge) < 0.05
        if abs(gap - (pad_t - squeeze)) > 0.05:
            fails.append("the prop at (%.2f, %.2f) stops %.2f mm from the board, not %.2f" % (x, y, gap, pad_t - squeeze))
        if not seated:
            fails.append("no top ledge on the board beside the prop at (%.2f, %.2f)" % (x, y))
        # the bare board under the disc
        d = sorted((min(_d_rect(x, y, r) for r in rl) - pad_d / 2, ref) for ref, rl in rects.items())
        who = lambda test: min(((min(_d_rect(x, y, (b[0], b[1], b[3], b[4])) for b in p["boxes"]) - pad_d / 2, ref)
                                for ref, p in P.items() if p["boxes"] and test(p)), default=(99.0, "none"))
        heat = who(lambda p: p["fp"].startswith(HEATERS))
        sens = who(lambda p: "TMP117" in p["value"])
        if d and d[0][0] < PROP_CLEAR:
            fails.append("the prop's disc at (%.2f, %.2f) is %.2f mm from %s" % (x, y, d[0][0], d[0][1]))
        tk = min(((_d_seg(x, y, t[1], t[2], t[3], t[4]) - t[5] - pad_d / 2, t[6]) for t in trk), default=None)
        if tk is not None and tk[0] < 0.3:
            fails.append("the prop's disc at (%.2f, %.2f) is %.2f mm from a track of %s" % (x, y, tk[0], tk[1]))
        # the heat: the post from its tip down to the rib's top, in slices of 0.1 mm, within 2.6 mm of its axis
        cols, da = solid_columns(bot, x, y, 2.6)
        zs = np.arange(zt - 0.05, zfl + scad("rib_h"), -0.1)
        area = np.array([sum(da for z0, z1 in cols if np.any((z0 <= z) & (z1 >= z))) for z in zs])
        amin, n = float(area.min()), len(zs)
        r_post = float(np.sum(0.1e-3 / (K_PETG * area * 1e-6)))
        r_pad = (pad_t - squeeze) * 1e-3 / (K_PAD * math.pi * (pad_d * 1e-3) ** 2 / 4)
        g = 1.0 / (r_post + r_pad)
        total += g * PROP_DT
        lines.append("  (%5.2f, %6.2f): tip %.2f mm from the board (the disc, pressed in %.2f); the top ledge beside it bears on the "
                     "board: %s" % (x, y, gap, pad_t - gap, "yes" if seated else "NO"))
        lines.append("      bare board round the disc, bottom face: %.2f mm to %s, then %s; the nearest heater %s %.2f mm, the nearest "
                     "loop sensor %s %.2f mm%s" % (d[0][0], d[0][1], ", ".join("%s %.2f" % (r, v) for v, r in d[1:3]), heat[1], heat[0],
                                                  sens[1], sens[0],
                                                  "; the nearest signal track on that face %.2f mm (%s)" % tk if tk else ""))
        lines.append("      the post: least section %.2f mm2, %.1f mm from its tip to the rib; %.0f K/W of PETG (k %.2f) and %.0f K/W of disc "
                     "(k %.2f): %.3f mW/K, %.1f mW at a %.0f C board in 0 C air. Behind the disc the post is at about %.0f C then, "
                     "%.0f C on a 35 C day" % (amin, n * 0.1, r_post, K_PETG, r_pad, K_PAD, g * 1e3, g * PROP_DT * 1e3, PROP_DT,
                                               PROP_DT * (1 - r_pad * g), 35 + (PROP_DT - 35) * (1 - r_pad * g)))
        # for the foam's checks: the box that holds the prop, and its post and seat as a round (the rib sits in a slit)
        xw, sd = (-0.75 if x < O.W / 2 else O.W + 0.75), scad("seat_d") / 2
        feats.append(dict(shell="bottom", name="the prop's post at (%.2f, %.2f)" % (x, y),
                          hold=[min(xw, x - sd) - 0.05, y - sd - 0.05, zfl - 0.02, max(xw, x + sd) + 0.05, y + sd + 0.05, zt + 0.02],
                          solids=M._round(sd, x, y, zfl, zt, "z")))
    lines.append("  all the props: %.1f mW of %.0f allowed (the rib taken to be at the air's temperature, so this errs high)"
                 % (total * 1e3, PROP_BUDGET * 1e3))
    if total > PROP_BUDGET:
        fails.append("the props leak %.1f mW, over %.0f" % (total * 1e3, PROP_BUDGET * 1e3))
    return feats


def without(shell, boxes):
    """The shell less every triangle that lies wholly inside one of the boxes (a prop): for the check that takes the
    foam's outline as a box, in which the props stand."""
    v, keep = shell.v, np.ones(len(shell.v), bool)
    for b in boxes:
        keep &= ~(np.all(v >= np.array(b[:3]), axis=(1, 2)) & np.all(v <= np.array(b[3:]), axis=(1, 2)))
    return Shell(shell.name, v[keep])


# ---- main ----------------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--placement", default=M.PLACEMENT)
    ap.add_argument("--top", default=os.path.join(HERE, "cover_top.stl"))
    ap.add_argument("--bottom", default=os.path.join(HERE, "cover_bottom.stl"))
    ap.add_argument("--caps", default=os.path.join(HERE, "cover_caps.stl"))
    ap.add_argument("--caps-fitted", default=os.path.join(HERE, "cover_caps_fitted.stl"))
    ap.add_argument("--foam-roof", default=os.path.join(HERE, "cover_foam_roof.stl"))
    ap.add_argument("--foam-floor", default=os.path.join(HERE, "cover_foam_floor.stl"))
    ap.add_argument("--out", default=os.path.join(HERE, "check_cover.txt"))
    ap.add_argument("--routed", default=os.path.join(M.ROOT, "hardware", "DroneChirp-TXR.kicad_pcb"),
                    help="the routed board: its bottom-face tracks are checked against the props' discs ('' for none)")
    a = ap.parse_args()

    top = Shell("top", load_stl(a.top))
    bot = Shell("bottom", load_stl(a.bottom))
    froof = Shell("roof foam", load_stl(a.foam_roof))
    ffloor = Shell("floor foam", load_stl(a.foam_floor))
    capf = Shell("caps", load_stl(a.caps_fitted))
    shells, foams, capl = [top, bot], [froof, ffloor], [capf]
    P = M.parts(a.placement)
    lines, fails = [], []
    rel = lambda p: os.path.relpath(p, M.ROOT)
    lines.append("mech/check_cover.py: %s, %s, the foams (%s, %s) and the caps as fitted (%s) against %s (%d parts)"
                 % (rel(a.top), rel(a.bottom), os.path.basename(a.foam_roof), os.path.basename(a.foam_floor),
                    os.path.basename(a.caps_fitted), rel(a.placement), len(P)))

    # -- the shells
    lines.append("")
    lines.append("THE SHELLS")
    tot = 0.0
    for s, path in ((top, a.top), (bot, a.bottom)):
        vol = abs(volume(s.v)) / 1000.0
        nm = manifold(s.v)
        tot += vol
        lo, hi = s.v.reshape(-1, 3).min(axis=0), s.v.reshape(-1, 3).max(axis=0)
        lines.append("  %-7s %6d triangles, %s; %6.1f cm3 = %5.1f g PETG; x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"
                     % (s.name, len(s.v), "closed" if nm == 0 else "%d NON-MANIFOLD EDGES" % nm, vol, vol * PETG,
                        lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        if nm:
            fails.append("%s: %d non-manifold edges" % (s.name, nm))
    capv = 0.0
    if os.path.exists(a.caps):
        cv = load_stl(a.caps)
        capv = abs(volume(cv)) / 1000.0
        lines.append("  caps    %6d triangles; %6.2f cm3 = %5.1f g (as fitted: %.2f cm3)" % (len(cv), capv, capv * PETG,
                                                                                   abs(volume(capf.v)) / 1000.0))
    if abs(abs(volume(capf.v)) / 1000.0 - capv) > 0.01:
        fails.append("the caps as printed and as fitted differ (%.2f, %.2f cm3)" % (capv, abs(volume(capf.v)) / 1000.0))
    foam_v = sum(abs(volume(f.v)) / 1000.0 for f in foams)
    printed = (tot + capv) * PETG
    mass = printed + foam_v * PE
    lines.append("  printed %6.1f cm3 = %5.1f g PETG printed solid (ASA: %.1f g), the caps included (%.1f g)"
                 % (tot + capv, printed, (tot + capv) * 1.07, capv * PETG))
    lines.append("  foams   %6.1f cm3 = %5.1f g closed-cell PE at %.0f kg/m3"
                 % (foam_v, foam_v * PE, PE * 1000))
    lines.append("  the cover %.1f g in PETG (%.1f g in ASA), foams included; the gaskets and glands not (under 1 g)"
                 % (mass, (tot + capv) * 1.07 + foam_v * PE))

    # -- every part, against the shells, the foams and the caps as fitted
    rows = []
    for ref, p in sorted(P.items()):
        if not p["boxes"] and not p["mate"]:
            continue
        tall = p["height"] >= TALL or p["mate"]
        dm = DMAX if tall else 2.0
        cl = min([clearance(shells, b, dm) for b in p["boxes"]], default=DMAX)       # (a part with no solid: its mate alone)
        clf = min([clearance(foams, b, dm) for b in p["boxes"]], default=DMAX)
        clc = min([clearance(capl, b, dm) for b in p["boxes"]], default=DMAX)
        ab = None
        if tall and p["boxes"]:
            top_box = max(p["boxes"], key=lambda b: b[5]) if p["side"] == "F" else min(p["boxes"], key=lambda b: b[2])
            ab = above(shells + foams + capl, top_box, p["side"])
        rows.append((ref, p, cl, ab, clf, clc))
        for c, what in ((cl, "the shells"), (clf, "the foam"), (clc, "a cap")):
            if c < 0:
                fails.append("%s (%s) touches %s: %.2f mm deep" % (ref, p["fp"], what, -c))
    near_any = lambda r: min(r[2], r[4], r[5])

    lines.append("")
    lines.append("CONNECTORS: the part, and its mating plug / lid / tool (clearances: the L-inf gap to the shells, to the "
                 "foams and to the caps as fitted; above: to whatever is over it; a plug's with its cap out)")
    lines.append("  %-7s %-22s %-4s %-6s  %6s %6s %6s %6s   %-30s %6s %6s" % (
        "ref", "value", "side", "exit", "shell", "foam", "caps", "above", "mating envelope", "shell", "foam"))
    conn = []
    for ref, p, cl, ab, clf, clc in rows:
        if not p["mate"]:
            continue
        for kind, what, bl in p["mate"]:
            ms = min(clearance(shells, b, DMAX) for b in bl)
            mf = min(clearance(foams, b, DMAX) for b in bl)
            conn.append((ref, min(ms, mf)))
            if ms < 0 or mf < 0:
                fails.append("%s's %s meets the %s: %.2f mm" % (ref, what, "shell" if ms < mf else "foam", -min(ms, mf)))
            lines.append("  %-7s %-22s %-4s %-6s  %6.2f %6.2f %6.2f %6s   %-30s %6.2f %6.2f%s" % (
                ref, p["value"][:22], p["side"], M.edge_of(p), cl, clf, clc, "%.2f" % ab if ab is not None else "open",
                what[:30], ms, mf, "  FAIL" if min(ms, mf) < 0 else ("  tight" if min(ms, mf) < WARN else "")))

    lines.append("")
    lines.append("TALL PARTS (%.1f mm or more), not connectors" % TALL)
    lines.append("  %-7s %-22s %-4s %6s %6s %6s %6s %6s  %s" % ("ref", "value", "side", "h", "shell", "foam", "caps", "above",
                                                             "where from"))
    for ref, p, cl, ab, clf, clc in sorted(rows, key=lambda r: -r[1]["height"]):
        if p["mate"] or p["height"] < TALL:
            continue
        lines.append("  %-7s %-22s %-4s %6.2f %6.2f %6.2f %6.2f %6s  %s" % (ref, p["value"][:22], p["side"], p["height"], cl,
                                                                         clf, clc, "%.2f" % ab if ab is not None else "open",
                                                                         p["src"][:40]))

    small = [r for r in rows if not (r[1]["mate"] or r[1]["height"] >= TALL)]
    near = sorted([r for r in small if near_any(r) < 2.0], key=near_any)
    lines.append("")
    lines.append("THE OTHER %d PARTS: %d within 2 mm of the cover or the foams; the closest (shell / foam / caps):"
                 % (len(small), len(near)))
    for ref, p, cl, ab, clf, clc in near[:8]:
        lines.append("  %-7s %-24s %s h %.2f at (%.1f, %.1f): %5.2f %5.2f %5.2f"
                     % (ref, p["value"][:24], p["side"], p["height"], p["x"], p["y"], cl, clf, clc))

    # -- the mid-span supports: worked out here, for the foams' checks; printed after the zone
    plines = []
    feats = prop_check(P, top, bot, plines, fails, a.routed if a.routed and os.path.exists(a.routed) else None)

    # -- the foams
    lines.append("")
    lines.append("THE FOAMS (cover.scad's foam_roof and foam_floor, from the STLs; closed-cell PE, %.0f kg/m3)" % (PE * 1000))
    ft = {}
    for f, sh, face in ((froof, top, "F"), (ffloor, bot, "B")):
        lo, hi = f.v.reshape(-1, 3).min(axis=0), f.v.reshape(-1, 3).max(axis=0)
        t = hi[2] - lo[2]
        vol = abs(volume(f.v)) / 1000.0
        area, full = vol * 1000.0 / t, (hi[0] - lo[0]) * (hi[1] - lo[1])
        gap = lo[2] if face == "F" else -M.T - hi[2]
        ft[face] = (t, gap)
        nm = manifold(f.v)
        if nm:
            fails.append("%s: %d non-manifold edges" % (f.name, nm))
        # the foam in its shell: its outline's box, less 0.5 mm at the roof (floor) it is stuck to, against the walls
        bx = [lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]]
        bx[5 if face == "F" else 2] += -0.5 if face == "F" else 0.5
        mine = [ft_ for ft_ in feats if ft_["shell"] == sh.name]
        cw = clearance([without(sh, [ft_["hold"] for ft_ in mine])], bx, 5.0)      # (the props stand inside that box)
        if cw < 0:
            fails.append("the %s meets its shell: %.2f mm" % (f.name, -cw))
        for ft_ in mine:
            ft_["foam"] = min(clearance([f], b, 5.0) for b in ft_["solids"])
            if ft_["foam"] < 0:
                fails.append("the %s meets %s: %.2f mm" % (f.name, ft_["name"], -ft_["foam"]))
        lines.append("  %-10s %4.1f mm thick, its face %.2f mm from the board (the air gap); outline %.1f x %.1f mm "
                     "(x %.2f-%.2f, y %.2f-%.2f); %s"
                     % (f.name, t, gap, hi[0] - lo[0], hi[1] - lo[1], lo[0], hi[0], lo[1], hi[1],
                        "closed" if nm == 0 else "%d NON-MANIFOLD EDGES" % nm))
        lines.append("             %.0f mm2 of foam, %.0f mm2 (%.1f %%) cut out; %.1f cm3 = %.2f g; clear of its shell's "
                     "walls and the ledge's chamfer by %.2f (L-inf)" % (area, full - area, 100 * (full - area) / full,
                                                                             vol, vol * PE, cw))
        # what its cut-outs clear: the parts (and the GNSS plugs) that would reach into it uncut
        zf = lo[2] if face == "F" else hi[2]
        own = lambda p: min([clearance([f], b, DMAX) for b in p["boxes"]], default=DMAX)     # to this foam alone
        inn = []
        for ref, p, cl, ab, clf, clc in rows:
            for b in p["boxes"] + ([bb for m in p["mate"] for bb in m[2]] if M.edge_of(p) in ("left", "right") else []):
                if b[4] > lo[1] and b[1] < hi[1] and b[3] > lo[0] and b[0] < hi[0] and \
                        ((face == "F" and b[5] > zf - 0.5 and b[2] < hi[2]) or (face == "B" and b[2] < zf + 0.5 and b[5] > lo[2])):
                    inn.append((ref, p, cl, own(p), clc))
                    break
        lines.append("             its cut-outs, and the parts in them (or within 0.5 mm of its face): ref h, clearance to "
                     "this foam / the shells / the caps")
        for k in range(0, len(inn), 3):
            lines.append("             " + "   ".join("%-6s %5.2f: %5.2f / %5.2f / %5.2f" % (r, p["height"], clf, cl, clc)
                                                      for r, p, cl, clf, clc in inn[k:k + 3]))
        uncut = sorted([(own(r[1]), r) for r in rows if r[0] not in {i[0] for i in inn} and
                        ((face == "F") == (r[1]["side"] == "F")) and r[4] < 2.0], key=lambda t: t[0])
        lines.append("             the closest parts under it, uncut: " + ", ".join(
            "%s (h %.2f) %.2f" % (r[0], r[1]["height"], c) for c, r in uncut[:5]))
        if mine:
            lines.append("             cut round the cover's own: " + ", ".join("%s %.2f" % (ft_["name"], ft_["foam"]) for ft_ in mine)
                         + " (L-inf; a round taken as boxes, so up to 0.3 under the true gap); each prop's rib sits in a slit")
    cap_rows = sorted([r for r in rows if r[5] < DMAX], key=lambda r: r[5])
    lines.append("  the caps as fitted (each stem 4.0 mm past the wall, and at least 0.5 mm short of the foam's face and of "
                 "the part under its port): the closest parts " + ", ".join("%s %.2f" % (r[0], r[5]) for r in cap_rows[:6]))

    # -- the zone
    zr, zf, open_top, open_bot = zone_check(top, bot, lines)
    (t_top, gap_t), (t_bot, gap_b) = ft["F"], ft["B"]
    lines.append("  roof underside %.2f above the board, %.1f mm foam: an air gap of %.2f mm; floor %.2f below, %.1f mm foam: %.2f mm"
                 % (zr, t_top, gap_t, -M.T - zf, t_bot, gap_b))
    cells = zone_cells(P, top, bot, froof, ffloor, capf)
    for case, h_out in (("flight, prop wash (outside h 35)", 35.0), ("lab, still air (outside h 9)", 9.0)):
        ht, hb = h_eff(gap_t, t_top, h_out), h_eff(gap_b, t_bot, h_out)
        ct, cb = (float(np.mean([h_stack(g, tf, tp, h_out, e) for g, tf, tp, e in cells[k]])) for k in ("F", "B"))
        ut, ub = (float(np.mean([h_stack(g, tf, tp, h_out) for g, tf, tp, e in cells[k]])) for k in ("F", "B"))
        lines.append("  effective h, %-33s uncut: top %.2f, bottom %.2f, mean %.2f W/m2 K; with the cut-outs and the caps: "
                     "top %.2f, bottom %.2f, mean %.2f (%.2f with e 0.9 everywhere)"
                     % (case + ":", ht, hb, (ht + hb) / 2, ct, cb, (ct + cb) / 2, (ut + ub) / 2))
    lines.append("  (uncut: sim/thermal.py's 1-D h_cover, each foam whole. With the cut-outs: the same 1-D stack in each 1 mm "
                 "cell of the zone, from the STLs: the air from the part's top or the board to the foam, the cap or the roof, "
                 "the foam, the PETG; the cans' and jacks' metal tops at e %.1f)" % E_METAL)
    # the parts under the end walls (on the slots' bridges): what the gasket meets
    for (y0, y1, gt, gb), name in zip(end_walls(top, bot), ("cold-end", "jack-end")):
        under = []
        for ref, p in sorted(P.items()):
            for b in p["boxes"]:
                if b[1] < y1 and b[4] > y0 and (b[5] > 0.01 or b[2] < -M.T - 0.01):
                    h = b[5] if b[5] > 0.01 else -M.T - b[2]
                    under.append((ref, p["side"], h))
                    break
        hmax = max([h for _, _, h in under], default=0.0)
        lines.append("  the %s wall, y %.2f-%.2f, stands %.2f (top) / %.2f (bottom) off the board over its bridges; on them, "
                     "under it: %s; tallest %.2f mm" % (name, y0, y1, gt, gb, ", ".join("%s(%s %.2f)" % u for u in under)
                                                        or "nothing", hmax))

    lines += plines

    # -- the screws
    lines.append("")
    lines.append("MOUNTING (the board's holes: a boss on each pad under the cover; outside it, a lug of the top shell if "
                 "cover.scad's lugs is on, else left alone)")
    near = lambda s, x, y: s.near([x, y, -60, x, y, 60], 0.01)
    lug_on = bool(scad("lugs", False))
    ya, yb = O.COLD_SLOT_Y + scad("slot_clr"), O.SMA_SLOT_Y + O.SLOT_W - scad("slot_clr")
    for (x, y) in O.HOLES:
        if lug_on and not ya <= y <= yb:
            # the pod's holes: M3 at the SYZYGY end, M2 at the far end.  A ray between the screw's hole and its
            # counterbore meets the boss's face on the pad, then the screw head's seat
            name, rs, lens = ("M3", 2.4, (8, 10, 12, 16, 20)) if y < ya else ("M2", 1.7, (6, 8, 10, 12, 16))
            zt = ray_z(near(top, x + rs, y), x + rs, y, -0.3, True)
            seat = ray_z(near(top, x + rs, y), x + rs, y, zt + 0.01, True) if zt is not None else None
            ok = zt is not None and abs(zt) < 0.05 and seat is not None
            grip = (seat or 0.0) + M.T
            std = [l for l in lens if 2.5 <= l - grip <= 5.0]
            lines.append("  (%5.1f, %6.1f): a lug of the top shell; its boss on the board's pad: %s; the screw's seat %.2f mm above the "
                         "board, so %.2f mm of grip with the board: %s x %s (%.1f mm of thread past the board)"
                         % (x, y, "yes" if ok else "NO", seat or float("nan"), grip, name, std[0] if std else "?",
                            (std[0] - grip) if std else 0.0))
            if not ok:
                fails.append("the lug at (%.1f, %.1f) does not bear on the board's pad" % (x, y))
            continue
        zt = ray_z(near(top, x + 2.4, y), x + 2.4, y, -0.3, True)                # the top boss's face on the board
        if zt is None and ray_z(near(bot, x + 2.4, y), x + 2.4, y, -M.T + 0.3, False) is None:
            lines.append("  (%5.1f, %6.1f): outside the cover" % (x, y))
            continue
        zt2 = ray_z(near(top, x + 2.4, y), x + 2.4, y, zt + 0.01, True) if zt is not None else None   # the roof's top
        zb = ray_z(near(bot, x + 2.4, y), x + 2.4, y, -M.T + 0.3, False)         # a PETG boss's face, if any
        top_ok = zt is not None and abs(zt) < 0.05
        if zb is None:                                                          # a hex socket: the brass standoff
            xp = x + (3.8 if x < O.W / 2 else -3.8)                             # in the sleeve, toward the board's middle
            zs = ray_z(near(bot, xp, y), xp, y, -M.T - 0.01, False)              # the sleeve's top
            zf = ray_z(near(bot, xp, y), xp, y, zs - 0.01, False) if zs is not None else None   # the floor's outside
            ls = -M.T - zf if zf is not None else float("nan")
            grip = (zt2 or 0) + M.T
            std = [l for l in (16, 20, 25, 30) if grip + 4.0 <= l <= grip + ls / 2 + 0.01]
            ok = top_ok and abs(ls - 10.0) < 0.05 and std
            lines.append("  (%5.1f, %6.1f): top boss on the board %s; brass standoff M3 x %.1f (board to the floor's outside: "
                         "%.2f mm; its sleeve %.2f mm short of the board); screw from the roof: M3 x %s (%.1f mm into "
                         "the standoff)" % (x, y, "yes" if top_ok else "NO", ls, ls, -M.T - zs if zs else float("nan"),
                                            std[0] if std else "?", (std[0] - grip) if std else 0))
            if not ok:
                fails.append("the mounting at (%.1f, %.1f) does not stack up" % (x, y))
        else:
            zb2 = ray_z(near(bot, x + 2.4, y), x + 2.4, y, zb - 0.01, False)
            ok = top_ok and abs(zb + M.T) < 0.05
            grip = (zt2 or 0) - (zb2 or 0)
            need = grip + 2.4 + 1.0                       # a nut (2.4) and a thread past it
            std = [l for l in (16, 20, 25, 30, 35, 40) if l >= need]
            lines.append("  (%5.1f, %6.1f): bosses on the board %s; grip %.2f mm; with a nut: M3 x %s (%.1f past the nut)"
                         % (x, y, "both" if ok else "NOT BOTH", grip, std[0] if std else "?",
                            (std[0] - grip - 2.4) if std else 0))
            if not ok:
                fails.append("the bosses at (%.1f, %.1f) do not both bear on the board" % (x, y))
    lines.append("")
    if fails:
        lines.append("FAIL (%d):" % len(fails))
        lines += ["  " + f for f in fails]
    else:
        mn = lambda k: min(r[k] for r in rows)
        lines.append("PASS: nothing touches the cover, the foams or the caps. Smallest part clearance to the shells %.2f mm, "
                     "to the foams %.2f, to the caps %.2f; smallest mating clearance %.2f mm; mass %.1f g"
                     % (mn(2), mn(4), mn(5), min(c for _, c in conn), mass))
    txt = "\n".join(lines) + "\n"
    open(a.out, "w").write(txt)
    print(txt)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
