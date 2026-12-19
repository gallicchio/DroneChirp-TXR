"""sigdiff.py A.txt B.txt [N] (E9, agent 23f): the lines only in A (-) and only in B (+) of two boardsig.py files, counted
by kind and net, the first N of each listed, and the box (page mm) the changed copper spans."""
import sys, re, collections
a = open(sys.argv[1]).read().splitlines(); b = open(sys.argv[2]).read().splitlines(); n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
ca, cb = collections.Counter(a), collections.Counter(b)
only_a = sorted((ca - cb).elements()); only_b = sorted((cb - ca).elements())
def key(l):
    f = l.split()
    return f[0] + " " + (f[1] if f[0] in ("track", "via") else "")
print("lines %d / %d; only in A %d, only in B %d" % (len(a), len(b), len(only_a), len(only_b)))
for tag, L in (("-", only_a), ("+", only_b)):
    c = collections.Counter(key(l) for l in L)
    print(" %s by kind/net: %s" % (tag, ", ".join("%s %d" % (k.replace("/Power: drone input, 5 V, 3.3 V, the FPGA's rails, monitors/", ""), v) for k, v in c.most_common(25))))
pts = [tuple(map(float, m)) for l in only_a + only_b if l.split()[0] in ("track", "via", "pad", "fp") for m in re.findall(r"\(([-\d.]+),([-\d.]+)\)", l)]
if pts:
    print(" changed copper/parts span x %.2f-%.2f, y %.2f-%.2f (page mm)" % (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
for tag, L in (("-", only_a), ("+", only_b)):
    for l in L[:n]:
        print("  %s %s" % (tag, l[:230]))
