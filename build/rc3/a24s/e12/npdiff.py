"""npdiff.py A.json B.json (E12, agent 23f): nets whose pad pieces differ between two netpieces_all.py outputs: newly in
pieces, more pieces, fewer pieces, or regrouped."""
import sys, json
A, B = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
worse, better, regroup = [], [], []
for n in sorted(set(A) | set(B)):
    a, b = A.get(n, {"pieces": []})["pieces"], B.get(n, {"pieces": []})["pieces"]
    if a == b:
        continue
    if len(b) > len(a):
        worse.append((n, len(a), len(b)))
    elif len(b) < len(a):
        better.append((n, len(a), len(b)))
    else:
        regroup.append((n, len(a)))
print("newly in pieces or more pieces (%d):" % len(worse))
for n, x, y in worse:
    lone = [p for p in B[n]["pieces"] if p not in A[n]["pieces"]] if n in A else B[n]["pieces"]
    print("   %s %d -> %d   new pieces: %s" % (n, x, y, "; ".join(" ".join(p[:6]) for p in lone[:4])))
print("fewer pieces (%d): %s" % (len(better), ", ".join("%s %d->%d" % t for t in better)))
print("same count, regrouped (%d): %s" % (len(regroup), ", ".join("%s %d" % t for t in regroup)))
