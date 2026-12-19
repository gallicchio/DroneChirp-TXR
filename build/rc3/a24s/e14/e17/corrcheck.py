"""corrcheck.py PLAN CORRIDORS.json (E17 draft, agent 23f; KiCad Python, reads only): each corridor's lines held as
obstacles on PLAN: the other nets' copper they would refuse (tracks on the line's layer, vias on any layer, closer than
CLEAR edge to edge: these are the blockers the hold moves), and the other nets' pads closer than CLEAR + 0.10 to a line
on its layer (a pad that close would lose that side's exits while the corridor is held).  Board frame."""
import sys, json, math, collections, pcbnew
CLEAR = 0.16
def segd(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def ss(a, b, c, d):
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b))
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
b = pcbnew.LoadBoard(sys.argv[1]); C = json.load(open(sys.argv[2]))["corridors"]
items = []
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        items.append((n, None, mm(t.GetPosition()), mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(t.TopLayer())) / 2, "via"))
    else:
        items.append((n, b.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2, "track"))
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); x0, y0 = mm(bb.GetOrigin()); x1, y1 = x0 + pcbnew.ToMM(bb.GetWidth()), y0 + pcbnew.ToMM(bb.GetHeight())
        lays = [b.GetLayerName(l) for l in p.GetLayerSet().CuStack()]
        pads.append((p.GetNetname().split("/")[-1], "%s.%s" % (f.GetReference(), p.GetNumber()), (x0, y0, x1, y1), lays))
for c in C:
    own = set(c["for"]); hit = collections.defaultdict(list); near = {}
    for l in c["lines"]:
        a, bb_, hw, L = tuple(l["a"]), tuple(l["b"]), l["hw"], l["layer"]
        for n, IL, p, q, r, k in items:
            if n in own or (k == "track" and IL != L): continue
            d = ss(a, bb_, p, q) - hw - r
            if d < CLEAR:
                hit[(n, k)].append("(%.2f,%.2f)%s %.3f" % (p[0], p[1], "" if k == "via" else " " + IL[:3], d))
        for n, ref, (x0, y0, x1, y1), lays in pads:
            if n in own or L not in lays: continue
            # distance from the line to the pad's box (sampled)
            m = 30; d = 1e9
            for s in range(m + 1):
                t = s / m; px, py = a[0] + (bb_[0] - a[0]) * t, a[1] + (bb_[1] - a[1]) * t
                dx = max(x0 - px, 0, px - x1); dy = max(y0 - py, 0, py - y1); d = min(d, math.hypot(dx, dy))
            d -= hw
            if d < CLEAR + 0.10:
                near[ref] = min(near.get(ref, 9), d)
    print("== %s (held for %s): refuses %s" % (c["name"], " ".join(c["passes"]),
          "; ".join("%s %s x%d e.g. %s" % (n, k, len(v), " ".join(sorted(set(v))[:3])) for (n, k), v in sorted(hit.items())) or "nothing"))
    print("   other nets' pads within CLEAR + 0.10 of a line: %s" % (" ".join("%s %.3f" % kv for kv in sorted(near.items())) or "none"))
