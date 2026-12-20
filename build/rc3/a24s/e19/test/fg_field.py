"""E19 unit test of the FAST_GAP exempt fields (gen/fastgap_exempt.json: the SerDes ball field), pcbnew stub (test/stub).
argv: GEN STUB.  Run with DRONECHIRP_FAST_GAP=0.5 and DRONECHIRP_PAIR_ROUTER=pairs.  A stub footprint U1001 with a
courtyard box (4, 1)-(12, 7); the field is that box + the json's margin (2 mm), so x 2..14, y -1..9 (round corners).
Checks:
  1. the field is read from the board: its box and that a cell inside / outside the margin is in / out;
  2. fg_exempt for a SerDes net (RX0_P): another SerDes group's (TX0) grown cells inside the field read as base; a
     SerDes group's grown cells outside the field (TX2 at x 15..19) stay; a clock group's (REFCLK) grown cells inside
     the field stay;
  3. fg_exempt for a clock net (REFCLK1_P): TX0's grown cells inside the field stay (clocks get no exemption);
  4. route_net of RX0_P between TX0_N and RX1_P (0.24 mm edge gaps, inside the field): straight through; the same with
     REFCLK_P (a clock group) in RX1_P's place: RX0_P keeps GAP from REFCLK (and may stay close to TX0);
  5. route_coupled of the TX1 pair between RX1 and TX0 (as test/fg_pair.py, all inside the field): straight through,
     closer than GAP; with REFCLK1 in RX1's place: keeps GAP from REFCLK1;
  6. every grid is the same, cell for cell, after each fg_exempt / search once the new copper is taken out.
Prints PASS/FAIL lines; exit 1 on a failure."""
import os, sys, math
sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[1])
import router as R, routing as RT, fastgap as FG, pairs as PR
fails = []
def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what); (None if ok else fails.append(what))

class Ni: pass
class BB:
    def __init__(self, x0, y0, x1, y1): self.b = (x0, y0, x1, y1)
    def GetX(self): return self.b[0]
    def GetY(self): return self.b[1]
    def GetRight(self): return self.b[2]
    def GetBottom(self): return self.b[3]
class Shape:
    def __init__(self, box, layer): self.box, self.layer = box, layer
    def GetClass(self): return "PCB_SHAPE"
    def GetLayer(self): return self.layer
    def GetBoundingBox(self): return BB(*self.box)
    def GetWidth(self): return 0
class Fp:
    def __init__(self, shapes): self.s = shapes
    def GraphicalItems(self): return self.s
import pcbnew
COURT = (4.0, 1.0, 12.0, 7.0)
class Board:
    def __init__(self, nets): self.n = {k: Ni() for k in nets}
    def GetNetsByName(self): return self.n
    def Add(self, o): pass
    def Remove(self, o): pass
    def FindFootprintByReference(self, ref):
        return Fp([Shape(COURT, pcbnew.F_CrtYd), Shape((0, 0, 1, 1), pcbnew.F_SilkS if hasattr(pcbnew, "F_SilkS") else 99)]) \
            if ref == "U1001" else None
NETS = ["TX0_P", "TX0_N", "RX0_P", "RX0_N", "RX1_P", "RX1_N", "TX1_P", "TX1_N", "TX2_P", "REFCLK_P", "REFCLK_N",
        "REFCLK1_P", "REFCLK1_N", "GND"]
print("TWIN", R.TWIN, "GAP", FG.GAP, FG.GAP_FB, "ESC", FG.ESC, "EXEMPT", [(e["name"], e["footprint"], e["margin"], e["groups"]) for e in FG.EXEMPT])
check(len(FG.EXEMPT) == 1 and FG.EXEMPT[0]["groups"] == ("TX0", "TX1", "TX2", "RX0", "RX1", "RX2"), "the exempt list loads (gen/fastgap_exempt.json)")

def new():
    rt = RT.Router(Board(NETS), lambda x, y: (x, y), lambda p: (p.x, p.y), 20.0, 10.0)
    rt.pads = None
    return rt
def snap(rt): return {k: bytes(v) for k, v in rt.g.g.items()}
def segd(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; n = ax * ax + ay * ay
    t = 0 if n == 0 else max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / n))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
def mingap(rt, ids, others):
    """Smallest edge gap from the tracks `ids` (outside ESC of their own pads) to the tracks of the nets `others`."""
    best = 9
    for i in ids:
        it = rt.items[i]
        if it.what != "track" or not it.stamp: continue
        L, a, b, w = it.seg
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))
        for q in range(k + 1):
            p = (a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k)
            if any(math.hypot(p[0] - x, p[1] - y) <= FG.ESC for x, y in rt._fg_padxy(it.net)): continue
            for j, it2 in enumerate(rt.items):
                s2 = it2.seg if it2.what == "track" and it2.stamp else None
                if not s2 or it2.net not in others or s2[0] != L: continue
                best = min(best, segd(p, s2[1], s2[2]) - w / 2 - s2[3] / 2)
    return best

# 1. the field from the board
rt = new()
fl = rt._fg_fields()
check(len(fl) == 1 and fl[0]["box"] == COURT, "field box from the courtyard: %s" % (fl[0]["box"] if fl else None,))
cells = fl[0]["cells"] if fl else set()
check(rt.g.k(13.9, 4.0) in cells and rt.g.k(14.2, 4.0) not in cells and rt.g.k(13.3, 8.3) in cells and
      rt.g.k(13.6, 8.6) not in cells, "field cells: the margin, round corners")
# 2./3. fg_exempt readings: TX0 (SerDes) and REFCLK (clock) lines inside the field, TX2 outside it
L = 1
tw = R.TWIN["fine"]
for net, y, x0, x1 in (("TX0_N", 3.0, 4.0, 12.0), ("REFCLK_P", 5.0, 4.0, 12.0), ("TX2_P", 5.0, 15.0, 19.0)):
    rt.track(net, L, (x0, y), (x1, y), 0.12)
gt, gb = rt.g.g[(L, tw)], rt.g.g[(L, "fine")]
k_tx0, k_ref, k_tx2 = rt.g.k(8.0, 3.4), rt.g.k(8.0, 5.4), rt.g.k(17.0, 5.4)
check(all(gt[k] > gb[k] for k in (k_tx0, k_ref, k_tx2)), "twin grown beside TX0, REFCLK and TX2 (0.4 c-c, gap 0.28)")
before = snap(rt)
sv = rt.fg_exempt(("RX0_P",), tw, ("RX0_P",))
check(gt[k_tx0] == gb[k_tx0], "RX0 search: TX0's grown cells inside the field read as base")
check(gt[k_tx2] > gb[k_tx2], "RX0 search: TX2's grown cells outside the field stay")
check(gt[k_ref] > gb[k_ref], "RX0 search: REFCLK's (a clock group) grown cells inside the field stay")
rt.restore_novia(sv)
check(snap(rt) == before, "restore after the RX0 window")
sv = rt.fg_exempt(("REFCLK1_P",), tw, ("REFCLK1_P",))
check(gt[k_tx0] > gb[k_tx0] and gt[k_tx2] > gb[k_tx2], "REFCLK1 (clock) search: TX0's and TX2's grown cells stay")
rt.restore_novia(sv)
sv = rt.fg_exempt(("TX0_P",), tw, ("TX0_P",))
check(gt[k_tx0] == gb[k_tx0] and gt[k_ref] > gb[k_ref], "TX0_P search: its own group's cells out, REFCLK's stay")
rt.restore_novia(sv)
check(snap(rt) == before, "restore after the clock and TX0 windows")

# 4. route_net of RX0_P through a 0.24 mm slot inside the field; its pads outside the field
def slot(upper):
    rt = new()
    for net, y in (("TX0_N", 3.6), (upper, 4.4)):
        rt.track(net, L, (4.0, y), (12.0, y), 0.2)
    for x in (0.6, 19.4):
        rt._item("RX0_P", ("rect", x, 4.0, 0.1, 0.1, 0.0), [L], what="U%d.RX0_P" % int(x))
    rt._fg_fields()
    before = snap(rt)
    n0 = len(rt.items)
    ok = rt.route_net("RX0_P", 0.12, layers=[L], allow_via=False)
    ids = [i for i in range(n0, len(rt.items)) if rt.items[i].net == "RX0_P"]
    g_tx0, g_up = mingap(rt, ids, ("TX0_N",)), mingap(rt, ids, (upper,))
    for i in ids:
        if rt.items[i].stamp: rt._kill(i)
    return ok, g_tx0, g_up, snap(rt) == before
ok, g0, g1, same = slot("RX1_P")
check(ok and g0 < FG.GAP - 0.1 and g1 < FG.GAP - 0.1 and min(g0, g1) >= R.CLEAR - 0.011,
      "RX0_P between TX0_N and RX1_P in the field: through the slot (gaps %.3f, %.3f)" % (g0, g1))
check(same, "grids as before once RX0_P's copper is out (slot, SerDes)")
ok, g0, g1, same = slot("REFCLK_P")
check(ok and g1 >= FG.GAP - 0.051, "RX0_P with REFCLK_P in RX1_P's place: keeps GAP from the clock (TX0_N %.3f, REFCLK_P %.3f)" % (g0, g1))
check(same, "grids as before once RX0_P's copper is out (slot, clock)")

# 5. the coupled router (as test/fg_pair.py, on F): TX1 between RX1 and TX0 inside the field, and with REFCLK1 for RX1
def pair(upper):
    rt = new()
    for net, x, y in (("TX1_P", 1.5, 3.7), ("TX1_N", 1.5, 4.3), ("TX1_P", 14.5, 3.7), ("TX1_N", 14.5, 4.3)):
        rt._item(net, ("rect", x, y, 0.15, 0.1, 0.0), [0], what="U%d.%s" % (int(x), net))
    up = (upper + "_P", upper + "_N")
    for net, y in ((up[0], 4.75), (up[1], 5.10), ("TX0_P", 2.90), ("TX0_N", 3.25)):
        rt.track(net, 0, (4.0, y), (12.0, y), 0.2)
    rt._fg_fields()
    before = snap(rt)
    n0 = len(rt.items)
    res = PR.route_coupled(rt, "TX1_P", "TX1_N", layers=(0,), layer_cost={0: 1.0}, w=0.2, gap=0.151, seconds=120)
    ids = [i for i in range(n0, len(rt.items)) if rt.items[i].net in ("TX1_P", "TX1_N")]
    g_tx0, g_up = mingap(rt, ids, ("TX0_P", "TX0_N")), mingap(rt, ids, up)
    for i in range(n0, len(rt.items)):
        if rt.items[i].stamp: rt._kill(i)
    return res["ok"], g_tx0, g_up, snap(rt) == before
ok, g0, g1, same = pair("RX1")
check(ok and g0 < FG.GAP_FB - 0.1 and g1 < FG.GAP_FB - 0.1, "coupled TX1 between TX0 and RX1 in the field: straight, closer than GAP (%.3f, %.3f)" % (g0, g1))
check(same, "grids as before once the pair is out (SerDes)")
ok, g0, g1, same = pair("REFCLK1")
check(ok and g1 >= FG.GAP_FB - 0.051, "coupled TX1 with REFCLK1 in RX1's place: keeps GAP from the clock (TX0 %.3f, REFCLK1 %.3f)" % (g0, g1))
check(same, "grids as before once the pair is out (clock)")
sys.exit(1 if fails else 0)
