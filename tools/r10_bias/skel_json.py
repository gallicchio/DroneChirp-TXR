"""skel_json.py R0.json R1.json OUT.json -- route.py's two lanes' output as gen/rc3_split_bias.json: the skeleton items
(revb_copper's item form), each lane's key pads, and the slow-row cut boxes (every skeleton item's box, every new or
moved part's courtyard)."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _M = _os.path.dirname(_os.path.dirname(_HERE))
import json, sys
sys.path.insert(0, _os.path.join(_M, "gen"))
import geo, rc3_split as S
LAY = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]
KEYS = {0: ["U750.1", "U751.1", "Q750.2", "U752.1", "C762.1", "FB750.2", "R757.2", "L754.2", "C756.1"],
        1: ["U850.1", "U851.1", "Q850.2", "U852.1", "C862.1", "FB850.2", "R857.2", "L854.2", "C856.1"]}
r0, r1, dst = sys.argv[1:4]
doc = ("RC3 netlist revision 10's bias skeletons (pod agent 24, 2026-12-11, Phase 2): per lane, board mm, the DC nets' "
       "planned copper from tools/r10_bias/route.py on the plan's own copper (a24s_plan_f: revb_copper's rows before "
       "the skeleton; the two lines' plans are the same there) with gen/rc3_split's rows; laid by rc3_split.copper when "
       "every key pad stands where it stood then.  Items: [\"track\", NET, LAYER (0 F.Cu, 1 In2.Cu, 2 B.Cu, 3 In3.Cu), "
       "[[x, y], ...], W] and [\"via\", NET, [x, y], [0.45, 0.25]].  cut_boxes: every skeleton item's box and every new or "
       "moved part's courtyard (board mm, both lanes), where tools/rc3/r10_gen.py cuts the line copy's slow rows "
       "(gen/rc3_slow.json form, every layer)")
out = {"key": {}, "cut_boxes": []}
for lane, f in ((0, r0), (1, r1)):
    R = json.load(open(f))
    assert not R["fail"], (f, R["fail"])
    P = S.place(lane)
    for ref, v in R["place"].items():
        q = P[ref]
        assert abs(q[0] - v[0]) < 1e-6 and abs(q[1] - v[1]) < 1e-6 and (q[2] - v[2]) % 360 == 0 and q[3] == v[3], (ref, v, q)
    key = {}
    for k in KEYS[lane]:
        r, n = k.split(".")
        x, y, rot, s = P[r]
        key[k] = [round(c[0], 3) for num, net, c, b in geo.pads_of(r, x, y, rot, s) if num == n][:1] + \
                 [round(c[1], 3) for num, net, c, b in geo.pads_of(r, x, y, rot, s) if num == n][:1]
    out["key"][str(lane)] = key
    items = []
    for it in R["sk"]:
        if it[0] == "t":
            pts = [[round(p[0], 3), round(p[1], 3)] for p in it[3]]
            items.append(["track", it[1], LAY.index(it[2]), pts, it[4]])
            h = it[4] / 2
            for a, b in zip(pts, pts[1:]):
                out["cut_boxes"].append([round(min(a[0], b[0]) - h, 2), round(min(a[1], b[1]) - h, 2),
                                         round(max(a[0], b[0]) + h, 2), round(max(a[1], b[1]) + h, 2)])
        else:
            x, y = round(it[2][0], 3), round(it[2][1], 3)
            items.append(["via", it[1], [x, y], [0.45, 0.25]])
            out["cut_boxes"].append([round(x - 0.225, 2), round(y - 0.225, 2), round(x + 0.225, 2), round(y + 0.225, 2)])
    out["lane%d" % lane] = items
    for r, (x, y, rot, s) in P.items():
        if r[0] != "J" and r not in ("R543", "R544"):
            out["cut_boxes"].append([round(v, 2) for v in geo.court(r, x, y, rot, s)])
B = out["cut_boxes"]
txt = "{\n \"_doc\": %s,\n \"key\": %s,\n \"cut_boxes\": [\n%s\n ],\n" % (
    json.dumps(doc), json.dumps(out["key"]), ",\n".join("  " + json.dumps(B[i:i + 6])[1:-1] for i in range(0, len(B), 6)))
txt += ",\n".join(" \"lane%d\": [\n" % l + ",\n".join("  " + json.dumps(i) for i in out["lane%d" % l]) + "\n ]" for l in (0, 1)) + "\n}\n"
json.loads(txt)
open(dst, "w").write(txt)
print("skel_json: lane 0 %d items, lane 1 %d items, %d cut boxes -> %s" % (len(out["lane0"]), len(out["lane1"]), len(B), dst))
