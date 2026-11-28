"""close4_pocket.py GEOM.json NET[=W] [R] -- (Pod fix agent 5) why a walled-in pad has no way out: the free cells its own
layer reaches from the pad (close4's rules), and for each 0.1 mm spot there, the other nets' copper a via (or the track
to it) would meet on each layer.  Lists the spots blocked by the fewest nets, with those nets and their kind (fast,
pour, GND, sense, signal).  The em env's python."""
import sys, os, json, math, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import close4 as C
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
D = json.load(open(sys.argv[1])); n, _, w = sys.argv[2].partition("="); W = float(w) if w else C.W
R = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
names = {C.short(p["net"]): p["net"] for p in D["pads"] if p["net"]}; net = names.get(n, n)
items = C.item_geoms(D, net); comps = C.pieces(items); src = comps[0]
pads = [items[i] for i in src if items[i][0] == "p"]
cx, cy = (pads[0][3]["x"], pads[0][3]["y"]) if pads else items[src[0]][2].centroid.coords[0]
lay = pads[0][1] if pads else items[src[0]][1]
print("%s: piece of %d items at (%.2f, %.2f) on %s" % (C.short(net), len(src), cx, cy, lay))
geo = collections.defaultdict(list)       # layer -> [(geom, net, kind)]
def kind(nm):
    if nm == "GND": return "GND"
    if C.short(nm).startswith("SNS_"): return "sense"
    if C.is_fast(D, nm): return "fast"
    if nm.startswith("+") or C.short(nm).startswith("ISNS"): return "power"
    return "sig"
box = (cx - R - 1, cy - R - 1, cx + R + 1, cy + R + 1)
inb = lambda g: g.intersects(Polygon([(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]))
for t in D["tracks"]:
    if t["net"] != net:
        g = LineString([t["a"], t["b"]]).buffer(t["w"] / 2)
        if inb(g): geo[t["layer"]].append((g, t["net"], kind(t["net"])))
for v in D["vias"]:
    if v["net"] != net:
        g = Point(v["x"], v["y"]).buffer(v["d"] / 2)
        if inb(g):
            for L in D["layers"]: geo[L].append((g, v["net"], kind(v["net"]) + "-via"))
for p in D["pads"]:
    if p["net"] != net:
        for pl in p["polys"]:
            if len(pl["outer"]) >= 3:
                g = Polygon(pl["outer"]).buffer(0)
                if inb(g): geo[p["layer"]].append((g, p["net"] or "nonet", "pad " + p["ref"] + "." + p["num"]))
for z in D["zones"]:
    if z["net"] not in ("GND", net):
        for pl in z["polys"]:
            if len(pl["outer"]) >= 3:
                g = Polygon(pl["outer"], [h for h in pl["holes"] if len(h) >= 3]).buffer(0)
                if inb(g): geo[z["layer"]].append((g, z["net"], "pour"))
trees = {L: STRtree([g for g, _, _ in geo[L]]) for L in geo}
def hits(L, shape, clr):
    if L not in trees: return []
    q = shape.buffer(clr)
    return [geo[L][int(k)] for k in trees[L].query(q) if geo[L][int(k)][0].intersects(q)]
spots = []
r = C.route(D, net, None, log=lambda *a: None, W=W)
reach = [(x, y) for L, x, y in (r or {}).get("reach", []) if L == lay and math.hypot(x - cx, y - cy) <= R]
print("  %d cells reachable on %s within %.1f mm" % (len(reach), lay, R))
for x, y in reach:
        dx, dy = x - cx, y - cy
        block = set()
        vc = Point(x, y).buffer(C.VIA_D / 2)
        if any(items[i][0] == "p" and items[i][2].distance(vc) < 0.1 for i in src):
            continue                    # no via in or against its own SMD pad (solder wicking at a fine-pitch pin)
        for L in D["layers"]:
            for g, nm, k in hits(L, vc, C.CLR_FAST + 0.01):
                if g.distance(vc) >= (C.CLR_FAST if k.startswith("fast") else C.CLR) + 0.01: continue
                if k == "pour": continue          # a via only punches a hole in a pour
                block.add((L[:3], C.short(nm), k))
        nets_b = {b[1] for b in block}
        spots.append((len(nets_b), math.hypot(dx, dy), x, y, sorted(block)))
spots.sort(key=lambda s: (s[0], s[1]))
seen = set()
for s in spots[:400]:
    key = tuple(sorted({b[1] for b in s[4]}))
    if key in seen: continue
    seen.add(key)
    print("  (%.2f, %.2f) %.2f mm, %d nets: %s" % (s[2], s[3], s[1], s[0], "; ".join("%s %s [%s]" % b for b in s[4])))
    if len(seen) >= 12: break
