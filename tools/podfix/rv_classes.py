"""rv_classes.py BOARD RV.txt: launch_check --return-vias' failures sorted into the coordinator's classes (2026-11-26):
(a) vias of the differential pairs routes.ROUTE_PAIRS lays: accepted with a ground via within 1.5 mm or the partner's
via within PARTNER mm (subject to sim/pi/cavity.py on the frozen board); (b) every other fast net: a ground via within
1.0 mm, no exception.  UNJOINED rows (a ground via within 1.0 mm that joins no fill on some layer) are listed apart."""
import sys, re, math, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sim"))
import extract_rf as X
PAIRS = [("LOOP0_P", "LOOP0_N"), ("LOOP1_P", "LOOP1_N"), ("CLK_Q0P", "Net-(U103-Q0_N)"), ("CLK_Q2P", "Net-(U103-Q2_N)"),
         ("TX0_P", "TX0_N"), ("TX1_P", "TX1_N"), ("RX0_P", "RX0_N"), ("RX1_P", "RX1_N"), ("REFCLK_P", "REFCLK_N"),
         ("P2C_CLK_P", "P2C_CLK_N")]
PARTNER = 1.0
partner = {}
for p, n in PAIRS:
    partner[p], partner[n] = n, p
B = X.load(sys.argv[1]); ox, oy = B.get("origin", (0.0, 0.0))
sh = lambda n: n.split("/")[-1]
vias = [(sh(v["net"]), v["x"] - ox, v["y"] - oy) for v in B["vias"]]
# (the coordinator, 2026-11-26: a net that is really one leg of a differential pair, routed as two legs, is class (a)
# too: its partner by name, X_P/X_N, XP/XN, XM/XP)
allnets = {n for n, _, _ in vias}
def name_partner(n):
    if n + "B" in allnets:
        return n + "B"                            # (the samplers' MQ / MQB)
    if n.endswith("B") and n[:-1] in allnets:
        return n[:-1]
    for a, b in (("_P", "_N"), ("_N", "_P"), ("P", "N"), ("N", "P"), ("M", "P")):
        base = n[:-len(a)] if n.endswith(a) else None
        if base is not None and n.endswith(a):
            q = base + b
            if q in allnets and q != n:
                return q
        if n.endswith(a + ")"):
            q = n[:-len(a) - 1] + b + ")"
            if q in allnets:
                return q
    return None
for n in sorted(allnets):
    if n not in partner and name_partner(n):
        partner[n] = name_partner(n)
segs = [(sh(g["net"]), g["layer"], (g["a"][0] - ox, g["a"][1] - oy), (g["b"][0] - ox, g["b"][1] - oy), g["w"])
        for g in B["segs"]]
pads = [(sh(p["net"]), p.get("ref", "?") + "." + str(p.get("num", "?")), p["x"] - ox, p["y"] - oy,
         max(p["w"], p["h"]) / 2) for p in B["pads"].values()]
def segd(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / L))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)
def blockers(net, x, y):
    out = set()
    for k in range(16):
        px, py = x + 0.92 * math.cos(k * math.pi / 8), y + 0.92 * math.sin(k * math.pi / 8)
        for n, L, a, b, w in segs:
            if n not in (net, "GND") and segd(px, py, a, b) < w / 2 + 0.225 + 0.15:
                out.add("%s %s" % (n[:18], L.split(".")[0]))
        for n, x2, y2 in vias:
            if n not in (net, "GND") and math.hypot(px - x2, py - y2) < 0.45 + 0.15:
                out.add("%s via" % n[:18])
        for n, ref, x2, y2, r in pads:
            if n != net and math.hypot(px - x2, py - y2) < r + 0.225 + 0.15:
                out.add("pad %s" % ref)
    return ", ".join(sorted(out)[:8])
gnd = [(x, y) for n, x, y in vias if n == "GND"]
rows = {"a ok (GND <= 1.5)": [], "a ok (partner via)": [], "a FAIL": [], "b FAIL": [], "UNJOINED a": [], "UNJOINED b": []}
for line in open(sys.argv[2]):
    m = re.match(r"\s*- (GND VIA UNJOINED: )?(\S+) via at \(([-\d.]+), ([-\d.]+)\)", line)
    if not m:
        continue
    un, net, x, y = bool(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4))
    cls = "a" if net in partner else "b"
    if un:
        rows["UNJOINED " + cls].append("%s (%.2f, %.2f)" % (net, x, y))
        continue
    dg = min(math.hypot(x - a, y - b) for a, b in gnd)
    dp = min([math.hypot(x - a, y - b) for n, a, b in vias if n == partner.get(net)] or [99])
    tag = "%s (%.2f, %.2f): ground %.2f, partner %.2f" % (net, x, y, dg, dp)
    if cls == "b":
        rows["b FAIL"].append(tag + "; in the way: " + blockers(net, x, y))
    elif dg <= 1.5:
        rows["a ok (GND <= 1.5)"].append(tag)
    elif dp <= PARTNER:
        rows["a ok (partner via)"].append(tag)
    else:
        rows["a FAIL"].append(tag + "; in the way: " + blockers(net, x, y))
for k, v in rows.items():
    print("%-20s %d" % (k, len(v)))
    for t in v:
        print("    " + t)
