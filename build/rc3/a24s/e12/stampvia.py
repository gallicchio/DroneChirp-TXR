"""stampvia.py STAMP.json (E12, agent 23f; system python + numpy): for a walled-in stamp, the explored cells by via
code (0 a via could stand, 1 a drill's / pad's no-via cell, 2 another net's copper on some layer), and for code 2 the
owners blocking on each layer."""
import sys, json, zlib, base64, numpy as np, collections
d = json.load(open(sys.argv[1]))
W, H, x0, y0, p = d['W'], d['H'], d['x0'], d['y0'], d['pitch']
v = np.frombuffer(zlib.decompress(base64.b64decode(d['vias'])), dtype=np.uint8).reshape(H, W)
arr = {int(L): np.frombuffer(zlib.decompress(base64.b64decode(cc)), dtype=np.uint16).reshape(H, W) for L, cc in d['codes'].items()}
own = d['owners']; LN = ("F", "In2", "B", "In3", "In4", "In5")
cells = [(L, k // W, k % W) for L, k in d['region']]
print(d['src'], d['cls'], d['why'], 'layers', d['layers'], 'explored', len(cells))
print('explored by via code:', dict(collections.Counter(int(v[j, i]) for L, j, i in cells)))
blk = collections.Counter(); free = []
for L, j, i in cells:
    if v[j, i] == 0:
        free.append((round(x0 + i * p + 30, 2), round(y0 + j * p + 97, 2)))
    if v[j, i] != 2:
        continue
    for LL, a in arr.items():
        k = int(a[j, i])
        if k >= 8:
            o = own[k - 8]; blk[(LN[LL], o if isinstance(o, str) else json.dumps(o)[:70])] += 1
        elif k in (2, 3, 4):
            blk[(LN[LL], {2: 'keep-out', 3: "another net's pour", 4: 'bare'}[k])] += 1
print('via-free explored cells (page):', free[:12], '...' if len(free) > 12 else '')
for k, n in blk.most_common(14):
    print('  %4d  %s' % (n, k))
