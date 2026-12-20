"""table.py DUMP.json (system python): per exposed pad, ep_vias' vias as built and in the three other modes"""
import sys, json, math
d = json.load(open(sys.argv[1])); OX, OY = 30.0, 97.0
cnt = {}
for ref, sh in d["eps"]:
    cnt[ref] = cnt.get(ref, 0) + 1
keys = []
for ref, sh in d["eps"]:
    keys.append((ref if cnt[ref] == 1 else "%s/(%.2f,%.2f)" % (ref, sh[0] + OX, sh[1] + OY), sh))
def owner(x, y):
    for k, (cx, cy, hw, hh, ang) in keys:
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ux, uy = (x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca
        if abs(ux) <= hw + 1e-3 and abs(uy) <= hh + 1e-3:
            return k
M = ["four=0 same=0", "four=0 same=1", "four=1 same=0", "four=1 same=1"]
c = {m: {} for m in M}; s2 = {m: {} for m in M}
for m in M:
    for x, y, nv, *_ in d["modes"][m]:
        k = owner(x, y); c[m][k] = c[m].get(k, 0) + 1
        if nv == 2: s2[m][k] = s2[m].get(k, 0) + 1
print("%-24s %5s %5s %5s %5s   (GND-pad-ban vias in the samenet modes)" % ("paddle", "built", "+same", "four", "4+same"))
for k, sh in sorted(keys):
    row = [c[m].get(k, 0) for m in M]
    if row[0] == row[1] == row[2] == row[3] and row[0] >= 4:
        continue
    print("%-24s %5d %5d %5d %5d   %s" % (k, row[0], row[1], row[2], row[3],
          " ".join("%s:%d" % (m.replace(" ", ","), s2[m][k]) for m in M if s2[m].get(k))))
print("totals: " + ", ".join("%s %d" % (m, sum(c[m].values())) for m in M))
under = [k for k, sh in keys if c["four=1 same=1"].get(k, 0) < 4 and not k.startswith(("U201", "U301", "U1303", "U1313"))]
print("under four with four+samenet (not U201/U301 kept, not the bucks' own 21): %d: %s" % (len(under), " ".join(
    "%s %d" % (k, c["four=1 same=1"].get(k, 0)) for k in sorted(under))))
# per paddle cell census: why the rest fail (cells inside the paddle: free / 1 / 2 ok / 2 blocked)
print("cell census for those (cells inside the paddle at 0.1 mm: free, banned, GND-pad-only and clear, GND-pad-only "
      "but another net's copper or a keep-out):")
cells = d["cells"]
for k in sorted(under):
    ref = k.split("/")[0]
    if cnt[ref] > 1:
        continue
    cs = cells.get(ref, [])
    f = sum(1 for x, y, nv, ok in cs if nv == 0); b1 = sum(1 for x, y, nv, ok in cs if nv == 1)
    ok2 = sum(1 for x, y, nv, ok in cs if nv == 2 and ok); bad2 = sum(1 for x, y, nv, ok in cs if nv == 2 and not ok)
    print("   %-8s %3d cells: free %d, banned %d, GND-pad-only clear %d, GND-pad-only blocked %d" % (k, len(cs), f, b1, ok2, bad2))
