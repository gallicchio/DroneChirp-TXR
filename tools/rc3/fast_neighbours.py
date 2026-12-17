"""fast_neighbours.py BOARD [--gap 0.55] [--run 1.0] [--only TX] -- (the coordinator, 2026-12-12) other nets' tracks
that run beside a fast net's track on the same layer: edge-to-edge gap under --gap mm, roughly parallel (within 20 deg),
over a summed overlap longer than --run mm.  GND is left out (it is the return), and so are other fast nets (pair
partners, whose names don't always pair up).  Prompted by revision 10's f7, where +5V_HEAT ran on F.Cu 0.2 mm from TX1's pair for 11.6 mm.
--gate MM: exit 1 if any run is longer than MM (the release gate: --gap 0.30 --run 2.0 --gate 4.0; the coordinator,
2026-12-12).  Fast nets are gen/routes.FAST_NAMES (copied here).  Board mm in the report (KiCad - (30, 15)).  KiCad's Python.
--also-fast A,B: more fast nets (name contains A), checked against every non-fast net; they stay "other" nets for the
  fast nets above (pod agent 24, 2026-12-16: the coordinator counts S_REF_MON as fast from fr5 on).
--except F:O,..: runs of fast net F (last path element) beside net O, listed but not gated (a ruling: S_REF_MON:R_GA,
  S_REF_MON:VIO in the corridor bus).  Without these two options the output is as before."""
import sys, math, argparse, os, subprocess
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__" and "--inside" not in sys.argv:
    sys.path.insert(0, os.path.dirname(HERE))
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
import pcbnew

FAST_NAMES = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK",
              "U301-CLK", "_MQ", "G0_Q", "G1_Q", "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2",
              "C308-Pad2", "C310-Pad2", "T201-Secondary", "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK",
              "U104-IN", "U104-OUT", "U201-D", "U301-D", "REF_OUT", "SQ_")

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--gap", type=float, default=0.55)
ap.add_argument("--run", type=float, default=1.0)
ap.add_argument("--only", default="", help="only fast nets whose name contains this")
ap.add_argument("--gate", type=float, default=0.0, help="exit 1 if any run is longer than this (mm); 0: list only")
ap.add_argument("--also-fast", default="", help="more fast nets (comma-separated name parts)")
ap.add_argument("--except", dest="exc", default="", help="FAST:OTHER pairs (last path elements) listed, not gated")
ap.add_argument("--inside", action="store_true")
a = ap.parse_args()
EXTRA = tuple(x for x in a.also_fast.split(",") if x)
EXC = set(tuple(p.split(":", 1)) for p in a.exc.split(",") if ":" in p)
mm = pcbnew.ToMM


def is_fast(n):
    return any(s in n for s in FAST_NAMES)


def partner(n):
    for x, y in (("_P", "_N"), ("_N", "_P"), ("P", "N"), ("N", "P")):
        if n.endswith(x):
            return n[: -len(x)] + y
    return None


B = pcbnew.LoadBoard(a.board)
segs = defaultdict(list)          # layer -> [(net, x1, y1, x2, y2, w)]
for t in B.GetTracks():
    if t.GetClass() != "PCB_TRACK":
        continue
    s, e = t.GetStart(), t.GetEnd()
    segs[t.GetLayer()].append((t.GetNetname(), mm(s.x) - 30, mm(s.y) - 15, mm(e.x) - 30, mm(e.y) - 15, mm(t.GetWidth())))

found = defaultdict(lambda: [0.0, 9.9, None])   # (fast, other, layer) -> [overlap mm, min gap, where]
for L, ss in segs.items():
    is_extra = lambda n: any(x in n for x in EXTRA) and not is_fast(n)
    fast = [s for s in ss if (is_fast(s[0]) or is_extra(s[0])) and (not a.only or a.only in s[0])]
    other = [s for s in ss if s[0] not in ("GND", "") and not is_fast(s[0])]     # fast beside fast: pairs, left out
    for f in fast:
        n, x1, y1, x2, y2, w = f
        L1 = math.hypot(x2 - x1, y2 - y1)
        if L1 < 1e-6:
            continue
        ux, uy = (x2 - x1) / L1, (y2 - y1) / L1
        for o in other:
            on, a1, b1, a2, b2, wo = o
            if on == n or on == partner(n):
                continue
            if is_extra(n) and is_extra(on):          # (an added fast net beside another added one: as pairs)
                continue
            L2 = math.hypot(a2 - a1, b2 - b1)
            if L2 < 1e-6:
                continue
            vx, vy = (a2 - a1) / L2, (b2 - b1) / L2
            if abs(ux * vx + uy * vy) < math.cos(math.radians(20)):
                continue
            # project the other segment's ends onto the fast segment's line
            t1 = (a1 - x1) * ux + (b1 - y1) * uy
            t2 = (a2 - x1) * ux + (b2 - y1) * uy
            lo, hi = max(0.0, min(t1, t2)), min(L1, max(t1, t2))
            if hi - lo <= 0.05:
                continue
            d1 = abs((a1 - x1) * uy - (b1 - y1) * ux)
            d2 = abs((a2 - x1) * uy - (b2 - y1) * ux)
            gap = min(d1, d2) - (w + wo) / 2
            if gap >= a.gap:
                continue
            k = (n, on, B.GetLayerName(L))
            found[k][0] += hi - lo
            if gap < found[k][1]:
                found[k][1] = gap
                found[k][2] = (round(x1 + ux * lo, 1), round(y1 + uy * lo, 1))

rows = sorted(((v[0], k, v) for k, v in found.items() if v[0] > a.run), reverse=True)
print("fast_neighbours %s: %d fast/other pairs over %.1f mm within %.2f mm (edge to edge)" % (
    a.board.split("/")[-3] if a.board.count("/") > 2 else a.board, len(rows), a.run, a.gap))
for run, (fn, on, ln), v in rows:
    xc = (fn.split("/")[-1], on.split("/")[-1]) in EXC
    print("  %-22s beside %-26s on %-6s %5.1f mm, gap %.2f at %s%s" % (fn[-22:], on[-26:], ln, run, v[1], v[2],
                                                                    "  (excepted by ruling)" if xc else ""))
if a.gate:
    bad = [r for r in rows if r[0] > a.gate and (r[1][0].split("/")[-1], r[1][1].split("/")[-1]) not in EXC]
    print("fast_neighbours: %d run(s) longer than %.1f mm within %.2f mm of a fast net (RC2.1's longest: 3.3 mm)" % (
        len(bad), a.gate, a.gap))
    sys.exit(1 if bad else 0)
