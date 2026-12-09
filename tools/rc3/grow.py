#!/usr/bin/env python3
"""grow.py DELTA KIND IN.json OUT.json [CUT] -- (Pod layout agent 15, 2026-12-08; RC3 phase B) one of the RC3 plan's JSON
files moved to the board whose cold end has grown DELTA mm (gen/outline.py: COLD_GROW, COLD_CUT): every y from COLD_CUT
down moves DELTA mm down, the rest stays.  KIND:
    placement   tools/rc3/placement_rc3_*.json: each part's centre (its "place" rows; "board" h grows)
    slow        gen/rc3_slow.json: every row's points (a line crossing COLD_CUT is stretched along its length)
    lanes       gen/rc3_lanes.json: the key's pads, each lane's corridor, cross, reserve and close boxes, the In4 patches
                (a box spanning COLD_CUT is stretched to cover the new band)
Prints what crossed the cut (rows stretched, boxes stretched), so each can be checked or re-planned."""
import json, sys
CUT = 23.5                    # gen/outline.COLD_CUT's default


def main():
    global CUT
    d_, kind, src, dst = float(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    if len(sys.argv) > 5:
        CUT = float(sys.argv[5])
    gy = lambda y: y + d_ if y >= CUT else y
    d = json.load(open(src))
    notes = []
    if kind == "placement":
        for ref, v in d["place"].items():
            v[1] = gy(v[1])
        d["board"]["h"] = d["board"]["h"] + d_
    elif kind == "slow":
        for name, rec in d["nets"].items():
            for r in rec["rows"]:
                if r[0] == "via":
                    r[2] = [r[2][0], gy(r[2][1])]
                else:
                    p, q = r[3]
                    if (p[1] < CUT) != (q[1] < CUT):
                        notes.append("%s row %s on %s (%.2f, %.2f)-(%.2f, %.2f) stretched%s" % (
                            name, r[0], r[2], p[0], p[1], q[0], q[1], "" if abs(p[0] - q[0]) < 1e-6 else " (not straight down: its angle changes)"))
                    r[3] = [[p[0], gy(p[1])], [q[0], gy(q[1])]]
    elif kind == "lanes":
        d["key"] = {k: [v[0], gy(v[1])] for k, v in d["key"].items()}
        box = lambda b: [b[0], gy(b[1]), b[2], gy(b[3])]
        d["in4"] = [box(b) for b in d["in4"]]
        for ln in d["lanes"]:
            for f in ("corridor", "reserve", "close"):
                for L, bs in ln.get(f, {}).items():
                    for b in bs:
                        if b[1] < CUT <= b[3]:
                            notes.append("%s %s layer %s box (%.1f, %.1f, %.1f, %.1f) stretched" % (ln["name"], f, L, *b))
                    ln[f][L] = [box(b) for b in bs]
            if "cross" in ln:
                ln["cross"] = [box(b) for b in ln["cross"]]
            for k in [k for k in ln if k not in ("name", "pair", "layers", "cost", "corridor", "reserve", "cross", "close",
                                                 "gnd", "in3_keep", "in3_clear", "tries", "end_grow", "note", "skip")]:
                notes.append("%s: field %r left as it is (check it)" % (ln["name"], k))
    else:
        raise SystemExit("grow.py: KIND is placement, slow or lanes")
    d["_grow"] = "moved by tools/rc3/grow.py: the cold end grown %.1f mm (y from %.1f down + %.1f) from %s" % (d_, CUT, d_, src)
    json.dump(d, open(dst, "w"), indent=0 if kind == "slow" else 1)
    for n in notes:
        print("  " + n)
    print("grow.py: %s %s -> %s (%d notes)" % (kind, src, dst, len(notes)))


main()
