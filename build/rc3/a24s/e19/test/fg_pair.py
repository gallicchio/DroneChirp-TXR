"""E19 unit test of the coupled router under FAST_GAP (pcbnew stub).  argv: GEN STUB.  TX1 is laid coupled from pads at
x 1 to pads at x 13 on F with RX1 (another group) laid first straight across the middle at y 4.6 and TX0 at y 3.4 (both
on F, 1.2 mm apart, centre y 4): the TX1 pair must keep GAP (F/B: GAP_FB) from both outside its escapes, or detour.
Also checks every grid is put back after the call, but for the new copper."""
import os, sys, math
sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[1])
import router as R, routing as RT, fastgap as FG, pairs as PR
class Ni: pass
class Board:
    def __init__(self, nets): self.n = {k: Ni() for k in nets}
    def GetNetsByName(self): return self.n
    def Add(self, o): pass
    def Remove(self, o): pass
    def FindFootprintByReference(self, ref): return None    # (exempt fields: no footprint here, so none applies)
NETS = ["TX1_P", "TX1_N", "RX1_P", "RX1_N", "TX0_P", "TX0_N", "GND"]
rt = RT.Router(Board(NETS), lambda x, y: (x, y), lambda p: p, 16.0, 10.0)
rt.pads = None
for net, x, y in (("TX1_P", 1.5, 3.7), ("TX1_N", 1.5, 4.3), ("TX1_P", 14.5, 3.7), ("TX1_N", 14.5, 4.3)):
    rt._item(net, ("rect", x, y, 0.15, 0.1, 0.0), [0], what="U%d.%s" % (int(x), net))
# RX1 and TX0 straight lines on F across x 4..12, not near their (absent) pads: whole length grown
for net, y in (("RX1_P", 4.75), ("RX1_N", 5.10), ("TX0_P", 2.90), ("TX0_N", 3.25)):
    rt.track(net, 0, (4.0, y), (12.0, y), 0.2)
def snap(): return {k: bytes(v) for k, v in rt.g.g.items()}
before = snap()
n0 = len(rt.items)
res = PR.route_coupled(rt, "TX1_P", "TX1_N", layers=(0,), layer_cost={0: 1.0}, w=0.2, gap=0.151, seconds=120)
print("ok", res["ok"], res.get("why", "")[:300], "centre %.1f" % res.get("centre", 0))
def segd(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; n = ax * ax + ay * ay
    t = 0 if n == 0 else max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / n))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
pads = {n: rt._fg_padxy(n) for n in NETS}
worst = 9
for i in range(n0, len(rt.items)):
    it = rt.items[i]
    if it.what != "track" or not it.stamp or it.net not in ("TX1_P", "TX1_N"): continue
    L, a, b, w = it.seg
    k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))
    for q in range(k + 1):
        p = (a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k)
        if any(math.hypot(p[0] - x, p[1] - y) <= FG.ESC for x, y in pads[it.net]): continue
        for j in range(n0):
            s2 = rt.items[j].seg
            if not s2 or s2[0] == "via" or rt.items[j].net not in ("RX1_P", "RX1_N", "TX0_P", "TX0_N"): continue
            worst = min(worst, segd(p, s2[1], s2[2]) - w / 2 - s2[3] / 2)
legs = [(rt.items[i].net, rt.items[i].seg[1], rt.items[i].seg[2]) for i in range(n0, len(rt.items))
        if rt.items[i].what == "track" and rt.items[i].stamp]
print("legs", [(n, tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in b)) for n, a, b in legs][:12])
ok1 = res["ok"] and worst >= FG.GAP_FB - 0.051
print(("PASS" if ok1 else "FAIL") + " coupled TX1 keeps %.2f from RX1/TX0 outside its escapes: worst %.3f" % (FG.GAP_FB, worst))
for i in range(n0, len(rt.items)):
    if rt.items[i].stamp: rt._kill(i)
ok2 = snap() == before
print(("PASS" if ok2 else "FAIL") + " every grid as before, once the pair's copper is taken out")
sys.exit(0 if ok1 and ok2 else 1)
