"""bom_diff.py OLD_BOM.csv NEW_BOM.csv: JLCPCB BOM (Comment, Designator, Footprint, LCSC) differences by designator."""
import csv, sys, re
def load(p):
    out = {}
    for r in csv.DictReader(open(p)):
        for d in r["Designator"].split(","):
            if d.strip():
                out[d.strip()] = (r["Comment"], r["Footprint"], r["LCSC"])
    return out
def key(d):
    m = re.match(r"([A-Z]+)(\d+)", d)
    return (m.group(1), int(m.group(2))) if m else (d, 0)
a, b = load(sys.argv[1]), load(sys.argv[2])
add = sorted(set(b) - set(a), key=key); rem = sorted(set(a) - set(b), key=key)
chg = sorted((d for d in set(a) & set(b) if a[d] != b[d]), key=key)
print("BOM lines: %d designators in the old, %d in the new" % (len(a), len(b)))
print("Added (%d):" % len(add))
for d in add: print("  %-6s %s  %s  %s" % ((d,) + b[d]))
print("Removed (%d):" % len(rem))
for d in rem: print("  %-6s %s  %s  %s" % ((d,) + a[d]))
print("Changed (%d):" % len(chg))
for d in chg: print("  %-6s %s %s %s  ->  %s %s %s" % ((d,) + a[d] + b[d]))
