"""spread_fast.py IN OUT [--mode fast|clock] [--gap] [--target] [--run] [--angle] [--layers F.Cu,B.Cu] -- (the coordinator, 2026-12-12)
move other nets' tracks off a fast net's track where they run beside it on the same layer (fast_neighbours.py's case):
a track of a non-ground, non-fast net, roughly parallel (within 20 deg) to a fast net's track, nearer than --gap mm edge
to edge over more than --run mm summed, is cut into three: a 45-degree jog out at each end and its middle moved away by
(--target - gap), so its ends, and any via or pad there, stay where they were.  A track with fast copper on both sides
is left alone.  The board goes to OUT with its rules beside it.  KiCad's DRC (zones refilled, every severity) on IN and
on OUT: if OUT has more unconnected items or more clearance-type items than IN, the moves are tried one at a time and
only those that add nothing are kept; a move refused at --target is tried again at the least move that clears --gap.  Prompted by dry8_zt8a's +3V3 beside TX1_P (F.Cu, 11.3 mm at 0.20 mm) and
both lines' F9PB_3V3 beside REFCLK_N (B.Cu, 13.1 mm at 0.25 mm), which RC2.1 doesn't have.  KiCad's Python."""
import argparse
import fnmatch
import math
import os
import shutil
import sys
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from clean_drc import drc  # noqa: E402
FAST_NAMES = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK",
              "U301-CLK", "_MQ", "G0_Q", "G1_Q", "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2",
              "C308-Pad2", "C310-Pad2", "T201-Secondary", "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK",
              "U104-IN", "U104-OUT", "U201-D", "U301-D", "REF_OUT", "SQ_")       # gen/routes.FAST_NAMES


# --mode clock (the coordinator, 2026-12-12, after a23f_g2f_s208's REF_OUT2N beside SNS_SCL, In3 3.3 mm within 0.50):
# clk_clear.py's rule instead -- a switching net's track off a clock's, gap 0.50, run 1.0, 30 deg (lists copied from it)
CLOCKS = ("*REFCLK_P", "*REFCLK_N", "*P2C_CLK_P", "*P2C_CLK_N", "*CLK_Q0P", "*U103-Q0_N*", "*CLK_Q2P", "*U103-Q2_N*",
          "*CLK_S0_P", "*CLK_S0_N", "*CLK_S1_P", "*CLK_S1_N", "*U102-RFout*", "*U103-CLK*", "*REFCLK2_P", "*REFCLK2_N",
          "*REF_OUT2P", "*REF_OUT2N", "*REF_SQIN*", "*U104-OUT*", "*U104-IN*")
SWITCHING = ("*SPI_SCK", "*SPI_MOSI", "*PLL_CSB", "*SNS_SCL", "*SZG_SCL", "*PWM*")


def is_fast(n):
    if MODE == "clock":
        return any(fnmatch.fnmatch(n, p) for p in CLOCKS)
    return any(s in n for s in FAST_NAMES)


def is_other(n):
    if MODE == "clock":
        return any(fnmatch.fnmatch(n, p) for p in SWITCHING)
    return n not in ("GND", "") and not is_fast(n)

mm, FM = pcbnew.ToMM, pcbnew.FromMM

ap = argparse.ArgumentParser()
ap.add_argument("inp")
ap.add_argument("out")
ap.add_argument("--mode", choices=("fast", "clock"), default="fast")
ap.add_argument("--gap", type=float, default=None, help="fast 0.30, clock 0.50")
ap.add_argument("--target", type=float, default=None, help="fast 0.36, clock 0.56")
ap.add_argument("--run", type=float, default=None, help="fast 2.0, clock 1.0")
ap.add_argument("--angle", type=float, default=None, help="degrees from parallel: fast 20, clock 30")
ap.add_argument("--layers", default="F.Cu,B.Cu")
a = ap.parse_args()
MODE = a.mode
for k, f, c in (("gap", 0.30, 0.50), ("target", 0.36, 0.56), ("run", 2.0, 1.0), ("angle", 20.0, 30.0)):
    if getattr(a, k) is None:
        setattr(a, k, f if MODE == "fast" else c)


def save(b, path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    stem = os.path.splitext(a.inp)[0]
    for e in ("kicad_pro", "kicad_dru"):
        if os.path.exists(stem + "." + e):
            shutil.copy(stem + "." + e, os.path.splitext(path)[0] + "." + e)
    b.Save(path)


def candidates(b):
    """{other-net track: (unit normal away from the fast copper, shift mm, fast net)}"""
    want = {b.GetLayerID(n) for n in a.layers.split(",")}
    by_layer = defaultdict(list)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetLayer() in want:
            by_layer[t.GetLayer()].append(t)
    hits = defaultdict(list)                  # track's uuid -> [(side, gap, overlap, fast net)]
    obj = {}
    for L, ts in by_layer.items():
        fast = [t for t in ts if is_fast(t.GetNetname())]
        other = [t for t in ts if is_other(t.GetNetname())]
        for f in fast:
            x1, y1, x2, y2 = mm(f.GetStart().x), mm(f.GetStart().y), mm(f.GetEnd().x), mm(f.GetEnd().y)
            L1 = math.hypot(x2 - x1, y2 - y1)
            if L1 < 1e-6:
                continue
            ux, uy = (x2 - x1) / L1, (y2 - y1) / L1
            for o in other:
                a1, b1, a2, b2 = mm(o.GetStart().x), mm(o.GetStart().y), mm(o.GetEnd().x), mm(o.GetEnd().y)
                L2 = math.hypot(a2 - a1, b2 - b1)
                if L2 < 1e-6 or abs(ux * (a2 - a1) / L2 + uy * (b2 - b1) / L2) < math.cos(math.radians(a.angle)):
                    continue
                t1, t2 = (a1 - x1) * ux + (b1 - y1) * uy, (a2 - x1) * ux + (b2 - y1) * uy
                lo, hi = max(0.0, min(t1, t2)), min(L1, max(t1, t2))
                if hi - lo <= 0.05:
                    continue
                c1, c2 = (a1 - x1) * uy - (b1 - y1) * ux, (a2 - x1) * uy - (b2 - y1) * ux    # signed offsets
                gap = min(abs(c1), abs(c2)) - (mm(f.GetWidth()) + mm(o.GetWidth())) / 2
                if gap < a.gap:
                    k = o.m_Uuid.AsString()
                    obj[k] = o
                    hits[k].append((1 if c1 + c2 > 0 else -1, gap, hi - lo, f.GetNetname(), (uy, -ux)))
    out = {}
    run = defaultdict(float)
    for k, hs in hits.items():
        run[obj[k].GetNetname()] += sum(h[2] for h in hs)
    for k, hs in hits.items():
        o = obj[k]
        if run[o.GetNetname()] <= a.run or sum(h[2] for h in hs) < 0.5:
            continue
        vecs = [(h[0] * h[4][0], h[0] * h[4][1]) for h in hs]     # each: from that fast track towards this one
        if any(v[0] * w[0] + v[1] * w[1] < 0 for v in vecs for w in vecs):
            continue                          # fast copper on both sides
        s, gap, _, fn, (nx, ny) = min(hs, key=lambda h: h[1])
        out[k] = (o, (s * nx, s * ny), a.target - gap, fn)
    return out


def jog(b, t, nrm, d):
    """t cut into three, its middle moved by d along nrm; returns the new tracks (or None if too short)"""
    A, B_ = t.GetStart(), t.GetEnd()
    ax, ay, bx, by = mm(A.x), mm(A.y), mm(B_.x), mm(B_.y)
    L = math.hypot(bx - ax, by - ay)
    if L < 2 * d + 0.4:
        return None
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = nrm
    pa = (ax + d * ux + d * nx, ay + d * uy + d * ny)
    pb = (bx - d * ux + d * nx, by - d * uy + d * ny)
    new = []
    for p, q in (((ax, ay), pa), (pa, pb), (pb, (bx, by))):
        n = pcbnew.PCB_TRACK(b)
        n.SetStart(pcbnew.VECTOR2I(FM(p[0]), FM(p[1])))
        n.SetEnd(pcbnew.VECTOR2I(FM(q[0]), FM(q[1])))
        n.SetWidth(t.GetWidth())
        n.SetLayer(t.GetLayer())
        n.SetNet(t.GetNet())
        b.Add(n)
        new.append(n)
    b.Remove(t)
    return new


def undo(b, t, new):
    for n in new:
        b.Remove(n)
    b.Add(t)


def main():
    b = pcbnew.LoadBoard(a.inp)
    base = drc(a.inp, clear=True)
    base_u, base_c = base[1], base[2]
    cand = candidates(b)
    print("spread_fast %s: %d tracks to move (gap under %.2f mm, run over %.1f mm, %s); IN unconnected %d, clearance %d" % (
        MODE, len(cand), a.gap, a.run, a.layers, base_u, base_c), flush=True)
    done = []
    for k, (t, nrm, d, fn) in cand.items():
        net, at = t.GetNetname(), (round(mm(t.GetStart().x) - 30, 2), round(mm(t.GetStart().y) - 15, 2))
        new = jog(b, t, nrm, d)
        if new is None:
            print("  skip %s at %s (too short for a %.2f mm jog)" % (net, at, d))
            continue
        done.append((t, new, net, at, d, fn, nrm))
    save(b, a.out)
    r = drc(a.out, clear=True)
    if r[1] <= base_u and r[2] <= base_c:
        kept = done
    else:
        print("spread_fast: all at once: unconnected %d, clearance %d: one at a time" % (r[1], r[2]), flush=True)
        for t, new, *_ in done:
            undo(b, t, new)
        kept = []
        for t, _, net, at, d, fn, nrm in done:
            new = jog(b, t, nrm, d)
            save(b, a.out)
            r = drc(a.out, clear=True)
            if r[1] <= base_u and r[2] <= base_c:
                kept.append((t, new, net, at, d, fn, nrm))
            else:
                undo(b, t, new)
                d2 = d - (a.target - a.gap - 0.01)            # the least move that still clears --gap
                new = jog(b, t, nrm, d2) if d2 > 0.02 else None
                if new is not None:
                    save(b, a.out)
                    r = drc(a.out, clear=True)
                    if r[1] <= base_u and r[2] <= base_c:
                        kept.append((t, new, net, at, d2, fn, nrm))
                        continue
                    undo(b, t, new)
                print("  undone %s at %s (unconnected %d, clearance %d)" % (net, at, r[1], r[2]), flush=True)
        save(b, a.out)
        r = drc(a.out, clear=True)
    for _, _, net, at, d, fn, _n in kept:
        print("  moved %s at %s by %.2f mm off %s" % (net, at, d, fn.split("/")[-1]))
    print("spread_fast %s: %d of %d moved; OUT unconnected %d, clearance %d -> %s" % (MODE, len(kept), len(cand), r[1], r[2], a.out))


main()
