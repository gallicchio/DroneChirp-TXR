#!/usr/bin/env python3
"""rail_ends.py PLAN PI_JSON [--json OUT] [--all-nets] -- (pod agent 24, 2026-12-15; the coordinator's +3V3_RF ruling)
What the router's end-of-route prune (gen/routing.py Router.prune, then sweep) would take out of the planned rail rows:
  a line row with an end that touches no other copper of its net on its layer within max(w/2, 0.1) mm (a "loose" end:
      prune removes the WHOLE row when the net keeps its piece count, i.e. whenever another path exists, and the removal
      cascades along whatever it fed: s301 lost +3V3_RF's east link that way, from a 2.3 mm stub past a T);
  a via row whose copper meets other copper of its net on fewer than two layers (prune's "changes no layer");
  (20:5x) a RING end: an inner-layer row end whose only contact is a via's annular ring, on a via KiCad does not flash
      on that layer (remove_unused_layers: an inner ring is kept only if a track of the net there reaches the drill, or a
      pour of the net holds the via): KiCad's connectivity then sees the row apart from the via (fr4: +3V3 box rails' In3
      jog ended 0.224 mm from the via (62.7,53.7) at w 0.15, kicad_rails FAIL; fr3's w 0.2 reached the drill by 1 um).
PI_JSON is the planned board's pi extract (build/pi/pod_rc3_TAG.json, rails stop: every rail laid, no signals); its
frame is plan + 25.  Rail nets: "+...", "ISNS_...", HEAT?_I, Net-(Q50?-D).  Info for the plan author, and the list the
rail_cover check reads against after routing.  Exit 1 if any loose rail row end or one-layer rail via, else 0."""
import json, math, re, sys
from collections import defaultdict

O = 25.0
LAY = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
VR = 0.225


def is_rail(n):
    n = n.split("/")[-1]
    return n.startswith("+") or n.startswith("ISNS_") or re.fullmatch(r"HEAT\d_I", n) is not None or \
        re.fullmatch(r"Net-\(Q50\d-D\)", n) is not None


def segd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def pip(px, py, poly):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def pad_near(px, py, poly, r):
    if pip(px, py, poly):
        return True
    return min(segd(px, py, x0, y0, x1, y1) for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1])) <= r


def main():
    a = sys.argv[1:]
    out = None
    if "--json" in a:
        i = a.index("--json"); out = a[i + 1]; del a[i:i + 2]
    alln = "--all-nets" in a
    a = [q for q in a if q != "--all-nets"]
    P = json.load(open(a[0]))["nets"]
    B = json.load(open(a[1]))
    tr = defaultdict(list)
    for t in B["tracks"]:
        tr[(t[0].split("/")[-1], t[1])].append((t[2] - O, t[3] - O, t[4] - O, t[5] - O, t[6]))
    vi = defaultdict(list)
    for v in B["vias"]:
        vi[v[0].split("/")[-1]].append((v[1] - O, v[2] - O, v[4] / 2 if len(v) > 4 else VR, v[3] / 2 if len(v) > 3 else 0.125))
    pd = defaultdict(list)
    for p in B["pads"]:
        n = p["net"].split("/")[-1]
        poly = [(q[0] - O, q[1] - O) for q in p["poly"]]
        for L in p["layers"]:
            pd[(n, L)].append((p["ref"] + "." + p["num"], poly))
        if not p.get("smd", True):
            for L in LAY.values():
                if L not in p["layers"]:
                    pd[(n, L)].append((p["ref"] + "." + p["num"], poly))
    zn = defaultdict(list)          # same-net pours (the router's pour items touch what lies in their outline)
    for z in B.get("zones", []):
        n = z.get("net", "").split("/")[-1]
        for poly in z.get("polys", []):
            ring = poly[0] if poly and isinstance(poly[0][0], (list, tuple)) else poly
            zn[(n, z["layer"])].append([(q[0] - O, q[1] - O) for q in ring])
    loose, onel, ring = [], [], []

    def flashed(net, L, x, y, dr):
        """KiCad keeps an inner via ring on L when a track of the net there reaches the drill or a pour of the net holds it"""
        if L in ("F.Cu", "B.Cu"):
            return True
        return any(segd(x, y, *s[:4]) - s[4] / 2 < dr for s in tr.get((net, L), [])) or \
            any(pip(x, y, rg) for rg in zn.get((net, L), []))
    for e, v in P.items():
        for r in v.get("rows", []):
            net = r[1].split("/")[-1]
            if not (alln or is_rail(net)):
                continue
            if r[0] == "line":
                L = LAY[r[2]]; w = r[4]; pts = r[3]
                me = (pts[0][0], pts[0][1], pts[-1][0], pts[-1][1])
                reach = max(w / 2, 0.1)
                for k, (px, py) in enumerate((pts[0], pts[-1])):
                    hit = False
                    selfseen = False
                    for s in tr.get((net, L), []):
                        same = (abs(s[0] - me[0]) < 1e-3 and abs(s[1] - me[1]) < 1e-3 and abs(s[2] - me[2]) < 1e-3 and abs(s[3] - me[3]) < 1e-3) or \
                               (abs(s[0] - me[2]) < 1e-3 and abs(s[1] - me[3]) < 1e-3 and abs(s[2] - me[0]) < 1e-3 and abs(s[3] - me[1]) < 1e-3)
                        if same and not selfseen:
                            selfseen = True
                            continue          # itself, once (a duplicate copy is other copper to the router's prune)
                        if segd(px, py, *s[:4]) <= s[4] / 2 + reach:
                            hit = True; break
                    if not hit:
                        hit = any(pad_near(px, py, poly, reach) for _, poly in pd.get((net, L), []))
                    if not hit:
                        hit = any(pip(px, py, rg) for rg in zn.get((net, L), []))
                    if not hit:
                        vh = [(x, y, rv, dr) for x, y, rv, dr in vi.get(net, []) if math.hypot(px - x, py - y) <= rv + reach]
                        hit = bool(vh)
                        reaches = any(math.hypot(px - x, py - y) - w / 2 < dr for x, y, rv, dr in vh)   # the row itself flashes it
                        if vh and not reaches and not any(flashed(net, L, x, y, dr) for x, y, rv, dr in vh):
                            x, y, rv, dr = min(vh, key=lambda q: math.hypot(px - q[0], py - q[1]))
                            ring.append({"entry": e, "net": net, "layer": L, "end": [px, py], "row": pts, "w": w,
                                         "via": [x, y], "gap": round(math.hypot(px - x, py - y) - w / 2 - dr, 4)})
                    if not hit:
                        loose.append({"entry": e, "net": net, "layer": L, "end": [px, py], "row": pts, "w": w,
                                      "mm": round(sum(math.hypot(b[0] - a_[0], b[1] - a_[1]) for a_, b in zip(pts, pts[1:])), 2)})
            elif r[0] == "via":
                x, y = r[2]
                used = []
                for L in LAY.values():
                    if any(segd(x, y, *s[:4]) <= s[4] / 2 + VR for s in tr.get((net, L), [])) or \
                            any(pad_near(x, y, poly, VR) for _, poly in pd.get((net, L), [])) or \
                            any(pip(x, y, ring) for ring in zn.get((net, L), [])):
                        used.append(L)
                if len(used) < 2:
                    onel.append({"entry": e, "net": net, "at": [x, y], "layers": used})
    byn = defaultdict(lambda: [0, 0, 0.0])
    for q in loose:
        byn[q["net"]][0] += 1; byn[q["net"]][2] += q["mm"]
    for q in onel:
        byn[q["net"]][1] += 1
    for q in ring:
        byn[q["net"]][0] += 1
    print("rail_ends: %s on %s" % (a[0], a[1]))
    for q in sorted(loose, key=lambda q: (q["net"], -q["mm"])):
        print("  LOOSE %-14s %-6s end (%.2f,%.2f)  row (%.2f,%.2f)-(%.2f,%.2f) w%.2f %.2f mm  [%s]" % (
            q["net"], q["layer"][:-3], q["end"][0], q["end"][1], q["row"][0][0], q["row"][0][1], q["row"][-1][0],
            q["row"][-1][1], q["w"], q["mm"], q["entry"]))
    for q in sorted(onel, key=lambda q: q["net"]):
        print("  VIA1  %-14s at (%.2f,%.2f) joins %s  [%s]" % (q["net"], q["at"][0], q["at"][1], "/".join(q["layers"]) or "nothing", q["entry"]))
    for q in sorted(ring, key=lambda q: q["net"]):
        print("  RING  %-14s %-6s end (%.2f,%.2f) on via (%.2f,%.2f)'s unflashed ring, %.3f mm short of its drill  row (%.2f,%.2f)-(%.2f,%.2f) w%.2f  [%s]" % (
            q["net"], q["layer"][:-3], q["end"][0], q["end"][1], q["via"][0], q["via"][1], q["gap"], q["row"][0][0],
            q["row"][0][1], q["row"][-1][0], q["row"][-1][1], q["w"], q["entry"]))
    print("rail_ends: %d loose rail row ends, %d one-layer rail vias, %d ends on an unflashed via ring, on %d nets (%s)" % (
        len(loose), len(onel), len(ring), len(byn), ", ".join("%s %d/%d" % (n, v[0], v[1]) for n, v in sorted(byn.items()))))
    if out:
        json.dump({"loose": loose, "one_layer_vias": onel, "ring": ring}, open(out, "w"), indent=1)
    sys.exit(1 if (loose or onel or ring) else 0)


if __name__ == "__main__":
    main()
