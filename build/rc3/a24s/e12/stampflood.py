"""stampflood.py STAMP.json [NET_TO_FREE ...] (E12, agent 23f; system python + numpy): flood the stamp's B.Cu panel
from its start cells over free / own cells, also over the named nets' planned copper; report the cells reached, other
own-net copper reached, via spots (via code 0) reached, and whether the window edge is reached.  The via grid is the
stamp's (the freed nets' via halos still count as no-via): a lower bound on what freeing them opens."""
import sys, json, zlib, base64, numpy as np, collections
d = json.load(open(sys.argv[1])); free_nets = set(sys.argv[2:])
W, H, x0, y0, p = d['W'], d['H'], d['x0'], d['y0'], d['pitch']
v = np.frombuffer(zlib.decompress(base64.b64decode(d['vias'])), dtype=np.uint8).reshape(H, W)
B = np.frombuffer(zlib.decompress(base64.b64decode(d['codes']['2'])), dtype=np.uint16).reshape(H, W)
own = d['owners']
ok = np.zeros((H, W), bool)
ok |= (B == 0) | (B == 1)
for k, o in enumerate(own):
    if (o[0] if isinstance(o, list) else o) in free_nets:
        ok |= (B == k + 8)
starts = [(k // W, k % W) for L, k in d['starts'] if L == 2] if d['starts'] and isinstance(d['starts'][0], list) else []
if not starts:
    starts = [(k // W, k % W) for L, k in d['region'] if L == 2][:1]
seen = set(starts); q = list(starts)
while q:
    j, i = q.pop()
    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = j + dj, i + di
        if 0 <= a < H and 0 <= b < W and (a, b) not in seen and ok[a, b]:
            seen.add((a, b)); q.append((a, b))
pg = lambda j, i: (round(x0 + i * p + 30, 1), round(y0 + j * p + 97, 1))
start_set = set(starts)
own_cells = [c for c in seen if B[c] == 1]
vs = [pg(*c) for c in seen if v[c] == 0]
edge = any(j in (0, H - 1) or i in (0, W - 1) for j, i in seen)
print('%s free %s: reached %d cells (stamp explored %d); own-copper cells %d; via spots %d %s; window edge %s'
      % (d['src'], sorted(free_nets) or '-', len(seen), len(d['region']), len(own_cells), len(vs), vs[:6], edge))
# (detail) own-copper cells reached, in 0.5 mm bins, and the edge cells reached, in 0.5 mm bins
bins = collections.Counter((round(pg(*c)[0] * 2) / 2, round(pg(*c)[1] * 2) / 2) for c in own_cells)
print('  own copper reached (0.5 mm bins, page):', sorted(bins.items())[:30])
eb = collections.Counter((round(pg(j, i)[0] * 2) / 2, round(pg(j, i)[1] * 2) / 2) for j, i in seen if j in (0, H - 1) or i in (0, W - 1))
print('  window edge reached (0.5 mm bins, page):', sorted(eb.items()))
