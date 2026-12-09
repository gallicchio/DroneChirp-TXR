"""prune_isns.py IN OUT: ISNS_RF's early rows less R413's branch along the x 50-62 slot's south side (the edge stitching's
band); R413.1 is left to gen/routes.sense_lines.  The vertical to R495.1 trimmed to start at the east run's join."""
import json, sys
d = json.load(open(sys.argv[1]))
rec = d["nets"]["ISNS_RF"]
drop = [[[44.7, 21.7], [44.7, 22.9]], [[44.7, 22.9], [49.6, 33.8]], [[49.6, 33.8], [62.4, 33.8]], [[62.4, 33.8], [62.8, 33.4]]]
rows, n = [], 0
for r in rec["rows"]:
    if r[0] == "line" and r[3] in drop:
        n += 1
        continue
    if r[0] == "line" and r[3] == [[62.8, 33.4], [62.8, 30.6]]:
        r = ["line", r[1], r[2], [[62.8, 32.8], [62.8, 30.6]], r[4]]
        n += 1
    rows.append(r)
assert n == 5, n
rec["rows"] = rows
rec["from"] = rec.get("from", "") + "; plan g7 helper (2026-12-09): R413's branch along the x 50-62 slot's south side taken out (the edge stitching's band), R413.1 left to sense_lines"
json.dump(d, open(sys.argv[2], "w"), indent=0)
print("prune_isns: ISNS_RF %d rows (4 dropped, 1 trimmed) -> %s" % (len(rows), sys.argv[2]))
