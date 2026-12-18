#!/usr/bin/env python3
"""jointab.py GATE.txt OUT.tsv (E7): every narrow join a neck gate --all listed, one row each: net, layer, kinds, neck mm,
verdict, class, KiCad's measure (load-bearing ones), the two items; and a per-net count by kind to stdout."""
import collections, re, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
RX = re.compile(r"^\s+(LOAD-BEARING \(KiCad's measure ([0-9.]+) mm\)|info, on a zone fill:|info, the merged copper is [0-9.]+ mm or more there:|info) "
                r"(\S+)\s+(\S+)\s+neck ([0-9.]+) mm\s+(ONLY JOIN|LOOP [0-9.]+ mm|redundant)\s+(.*)$")
rows = []
for ln in open(sys.argv[1]):
    m = RX.match(ln.rstrip("\n"))
    if not m:
        continue
    c = "load-bearing" if m.group(1).startswith("LOAD") else ("fill" if "zone fill" in m.group(1) else ("cleared" if "merged" in m.group(1) else "redundant"))
    a, b = m.group(7).split("  /  ")
    rows.append((m.group(3), m.group(4), "-".join(sorted((a.split()[0], b.split()[0]))), m.group(5), m.group(6), c, m.group(2) or "", a.strip(), b.strip()))
with open(sys.argv[2], "w") as f:
    f.write("net\tlayer\tkinds\tneck_mm\tverdict\tclass\tkicad_mm\titem_a\titem_b\n")
    for r in sorted(rows):
        f.write("\t".join(r) + "\n")
per = collections.defaultdict(collections.Counter)
only = collections.Counter()
for r in rows:
    per[r[0]][r[2]] += 1
    only[r[0]] += r[4] == "ONLY JOIN"
print("%d narrow joins on %d nets -> %s" % (len(rows), len(per), sys.argv[2]))
for n, c in sorted(per.items(), key=lambda x: -sum(x[1].values())):
    print("  %-26s %3d  %s%s" % (n[:26], sum(c.values()), ", ".join("%s %d" % kv for kv in c.most_common()), "  (only join: %d)" % only[n] if only[n] else ""))
