"""E19 unit test of the FAST_GAP twin grids (no KiCad: a pcbnew stub).  argv: GEN_DIR STUB_DIR.
Lays pads and tracks on a 12 x 8 mm grid and checks:
  1. a non-fast net's twin cells are its base cells; a fast track's twin cells grow to GAP + half width, not within ESC
     of its own pads;
  2. route_net of the partner leg (same group) may run at the grid's clearance beside the first leg; a leg of another
     fast group keeps GAP; a non-fast net keeps only the clearance;
  3. every grid is the same, cell for cell, before and after each search (fg_exempt / restore_novia).
Prints PASS/FAIL lines; exit 1 on a failure."""
import os, sys, math
sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[1])
import router as R, routing as RT, fastgap as FG
fails = []
def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what); (None if ok else fails.append(what))

class Ni: pass
class Board:
    def __init__(self, nets): self.n = {k: Ni() for k in nets}
    def GetNetsByName(self): return self.n
    def Add(self, o): pass
    def Remove(self, o): pass
    def FindFootprintByReference(self, ref): return None    # (exempt fields: no footprint here, so none applies)
NETS = ["TX0_P", "TX0_N", "RX0_P", "RX0_N", "SIG", "GND"]
rt = RT.Router(Board(NETS), lambda x, y: (x, y), lambda p: p, 12.0, 8.0)
print("TWIN", R.TWIN, "GAP", FG.GAP, FG.GAP_FB, "ESC", FG.ESC)
# pads: TX0_P / TX0_N at x 1, y 2.0 / 2.35; RX0 pads at x 11
for net, x, y in (("TX0_P", 1.0, 2.0), ("TX0_N", 1.0, 2.35), ("RX0_P", 11.0, 6.0), ("RX0_N", 11.0, 6.35),
                  ("SIG", 1.0, 7.0), ("SIG", 11.0, 7.0)):
    rt._item(net, ("rect", x, y, 0.15, 0.1, 0.0), [0, 1, 2, 3, 4], what="U%d.%s" % (int(x), net))
rt.pads = None
L = 1    # In2
def snap(): return {k: bytes(v) for k, v in rt.g.g.items()}
# 1. TX0_P from its pad along y 2.0 to x 10 on In2
t = rt.track("TX0_P", L, (1.0, 2.0), (10.0, 2.0), 0.12)
it = rt.items[-1]
tw = R.TWIN["fine"]
base, twin = set(it.stamp[(L, "fine")]), set(it.stamp[(L, tw)])
check(base <= twin and len(twin) > len(base), "fast track: twin cells grow over base (%d > %d)" % (len(twin), len(base)))
# the grown cells: none within ESC (2 mm) of the pad at (1, 2) minus the reach (the cells of samples within ESC are base)
ext = twin - base
xs = [rt.g.pos(k)[0] for k in ext]
check(min(xs) >= 1.0 + FG.ESC - (FG.GAP + R.CLASSES["fine"] + 0.06) - 0.11, "grown cells start past the escape (min x %.2f)" % min(xs))
ys = [rt.g.pos(k)[1] for k in ext]
check(abs(max(ys) - 2.0 - (FG.GAP + R.CLASSES["fine"] + 0.06)) < 0.11, "grown reach y %.2f = gap + class + hw" % (max(ys) - 2.0))
rt.track("SIG", L, (1.0, 7.0), (11.0, 7.0), 0.15)
it2 = rt.items[-1]
check(it2.stamp[(L, tw)] is it2.stamp[(L, "thin" if False else "fine")], "non-fast track: twin list is the base list")
# 2a. the partner TX0_N, from its pad to a target pad at (10, 2.35): may run 0.35 c-c beside TX0_P
rt._item("TX0_N", ("rect", 10.0, 2.35, 0.1, 0.1, 0.0), [L], what="U10.TX0_N")
rt._fg_pads.clear() if hasattr(rt, "_fg_pads") else None
rt._fg_escs.clear() if hasattr(rt, "_fg_escs") else None
s0 = snap()
ok = rt.route_net("TX0_N", 0.12, layers=[L], allow_via=False)
s1 = {k: v for k, v in snap().items()}
segs = [rt.items[i].seg for i in rt.by_net["TX0_N"] if rt.items[i].seg]
yy = [s[1][1] for s in segs] + [s[2][1] for s in segs]
check(ok and max(abs(y - 2.35) for y in yy) < 0.06, "partner leg routed straight beside its leg (y %s)" % sorted(set(round(y, 2) for y in yy)))
# 2b. RX0_P: from (11, 6) to a pad at (2, 2.9) on In2 only: must keep GAP from TX0's legs past their escapes
rt._item("RX0_P", ("rect", 2.0, 2.9, 0.1, 0.1, 0.0), [L], what="U2.RX0_P")
rt._fg_pads.clear(); rt._fg_escs.clear()
before = snap()
ok = rt.route_net("RX0_P", 0.12, layers=[L], allow_via=False)
# measure: RX0_P track edges vs TX0_N / TX0_P tracks, outside ESC of both nets' pads
def segd(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; n = ax * ax + ay * ay
    t = 0 if n == 0 else max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / n))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
def pads_of(n): return rt._fg_padxy(n)
def mingap(na, nb):
    best = 9
    for i in rt.by_net[na]:
        s = rt.items[i].seg
        if not s or s[0] == "via": continue
        La, a, b, wa = s
        ln = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(ln / 0.02))
        for q in range(k + 1):
            p = (a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k)
            if any(math.hypot(p[0] - x, p[1] - y) <= FG.ESC for x, y in pads_of(na)): continue
            for j in rt.by_net[nb]:
                s2 = rt.items[j].seg
                if not s2 or s2[0] == "via" or s2[0] != La: continue
                d = segd(p, s2[1], s2[2]) - wa / 2 - s2[3] / 2
                best = min(best, d)
    return best
g1 = min(mingap("RX0_P", "TX0_P"), mingap("RX0_P", "TX0_N"))
check(ok and g1 >= FG.GAP - 0.051, "other group keeps GAP from TX0 outside the escapes: %.3f" % g1)
# the twin as a fine-class search of another group reads it, at x 6 (outside TX0's escapes), above TX0_P (y 2.0, 0.12)
# and below TX0_N (y 2.4): blocked to a centre 0.25 mm and 0.55 mm from TX0_N's edge (gap 0.25 < 0.5), free at 0.65
a_t, a_b = rt.g.g[(L, tw)], rt.g.g[(L, "fine")]
def at(y): return rt.g.k(6.0, y)
check(a_b[at(2.4 + 0.06 + 0.25 + 0.06)] == 0 and a_t[at(2.4 + 0.06 + 0.25 + 0.06)] > 0, "gap 0.25 from TX0_N: base free, twin blocked")
check(a_t[at(2.4 + 0.06 + 0.45 + 0.06)] > 0, "gap 0.45: twin blocked")
check(a_t[at(2.4 + 0.06 + 0.6 + 0.06)] == 0, "gap 0.60: twin free")
# fg_exempt for RX0_P: inside its escape (pad (2, 2.9)) the twin reads base; outside, TX0 still grown; restored after
before2 = snap()
sv = rt.fg_exempt(("RX0_P",), tw, ("RX0_P",))
k_in, k_out = rt.g.k(2.6, 2.9), rt.g.k(6.0, 2.9)
check(a_t[k_in] == a_b[k_in], "fg_exempt: inside RX0_P's escape the twin reads its base")
check(a_t[k_out] > a_b[k_out], "fg_exempt: outside, TX0's grown cells stay")
sv2 = rt.fg_exempt(("TX0_N",), tw, ("TX0_N",))
k_mate = rt.g.k(6.0, 2.0 - 0.06 - 0.3 - 0.06)
check(a_t[k_mate] == a_b[k_mate], "fg_exempt for TX0_N: TX0_P's grown cells out of the twin")
rt.restore_novia(sv2); rt.restore_novia(sv)
check(snap() == before2, "restore_novia puts every grid back")
after = snap()
lay_changed = [k for k in before if before[k] != after[k]]
# 3. exact restore: re-lift RX0_P's new copper and compare with `before`
for i in rt.by_net["RX0_P"]:
    if rt.items[i].what == "track": rt._kill(i)
check(snap() == before, "grids cell for cell as before the search, once RX0_P's track is taken out")
# 2c. SIG2, a non-fast net beside TX0_P (pad (3, 1.45) to (9, 1.45) on In2): the grid's clearance only
rt.nets["SIG2"] = Ni()
rt._item("SIG2", ("rect", 3.0, 1.45, 0.1, 0.1, 0.0), [L], what="U3.SIG2")
rt._item("SIG2", ("rect", 9.0, 1.45, 0.1, 0.1, 0.0), [L], what="U9.SIG2")
ok = rt.route_net("SIG2", 0.15, layers=[L], allow_via=False)
segs = [rt.items[i].seg for i in rt.by_net["SIG2"] if rt.items[i].seg]
check(ok and all(abs(s[1][1] - 1.45) < 0.06 and abs(s[2][1] - 1.45) < 0.06 for s in segs), "non-fast net runs at the clearance beside a fast leg")
print("fg_no_twin", rt.__dict__.get("fg_no_twin"))
sys.exit(1 if fails else 0)
