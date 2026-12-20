#!/usr/bin/env python3
"""relreason.py DUMP CFG TABLE LANES VARIANT [VARIANT ...] (E16 v11b, pod agent 24, 2026-12-19; KiCad python, reads only): the
coordinator's DECISIONS ~22:xx ruling 2 (minimal release): for every net the cfg releases, what of the change its base
copper meets.  Its base copper is DUMP's (the base plan's dump, KiCad page nm); the change is:
  (a) the change's new copper: TABLE's corridor and crossing lines of other nets (timing_corridors.json), LANES' fixed
      path lanes of other nets, and on each VARIANT plan board the copper of the cfg's change nets (release_drop's nets:
      SMP_FBPG's E17 re-lay) that the base dump has not;
  (b) moved pads: any pad (another net's or its own) whose place on the first VARIANT differs from DUMP's by > 0.02 mm;
  (c) targets: the cfg's "targets" (E14's) when the net is one.
"Meets": closer than CLEAR (0.16 mm) edge to edge on the same layer (a via on any layer).  Prints per net what it meets
(or "meets nothing of the change: not needed"), with where.  Board frame in the output (page - (30, 97))."""
import sys, json, math, collections
import pcbnew
dump_p, cfg_p, table_p, lanes_p = sys.argv[1:5]
variants = sys.argv[5:]
CLEAR, MOVED = 0.16, 0.02
dump = json.load(open(dump_p)); cfg = json.load(open(cfg_p))
short = lambda n: n.split("/")[-1]
rel = [short(n) for n in cfg.get("release", [])]
change_nets = {short(n) for n in cfg.get("release_drop", {})}
LAYERS = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In5.Cu", 4: "In4.Cu"}


def pseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def sseg(a, c, p, q):
    def s(o, x, y):
        return (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0])
    if s(a, c, p) * s(a, c, q) < 0 and s(p, q, a) * s(p, q, c) < 0:
        return 0.0
    return min(pseg(a, p, q), pseg(c, p, q), pseg(p, a, c), pseg(q, a, c))


# base copper per net from the dump: ["t", net, layer_id, x0, y0, x1, y1, w, ...] / ["v", net, x, y, size, drill, ...]
lname = {}
b0 = pcbnew.LoadBoard(variants[0])
for i in range(64):
    try:
        lname[i] = b0.GetLayerName(i)
    except Exception:
        pass
base = collections.defaultdict(list)       # net -> (layer or 'all', a, b, hw) board mm
for e in dump["copper"]:
    n = short(e[1])
    if e[0] == "t":
        base[n].append((lname.get(e[2], str(e[2])), (e[3] / 1e6 - 30, e[4] / 1e6 - 97), (e[5] / 1e6 - 30, e[6] / 1e6 - 97), e[7] / 2e6))
    elif e[0] == "v":
        p = (e[2] / 1e6 - 30, e[3] / 1e6 - 97)
        base[n].append(("all", p, p, e[4] / 2e6))
basekeys = set()
for e in dump["copper"]:
    basekeys.add(json.dumps(e[:8]))
# (a) the change's new copper
chg = []                                    # (what, net, layer, a, b, hw)
tab = json.load(open(table_p))
for c in tab["corridors"] + tab.get("crossings", []):
    for l in c["lines"]:
        chg.append(("corridor " + c["name"], short(l["net"]), "all" if l.get("via") and False else l["layer"], tuple(l["a"]), tuple(l["b"]), l["hw"]))
for lane in json.load(open(lanes_p))["lanes"]:
    if "path" not in lane:
        continue
    for n, L, pts, w in lane["path"]["tracks"]:
        for a, c in zip(pts, pts[1:]):
            chg.append(("lane " + lane["name"], short(n), L, tuple(a), tuple(c), w / 2))
    for n, x, y, d, dr in lane["path"]["vias"]:
        chg.append(("lane " + lane["name"], short(n), "all", (x, y), (x, y), d / 2))
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
for vp in variants:
    b = pcbnew.LoadBoard(vp)
    for t in b.GetTracks():
        n = short(t.GetNetname())
        if n not in change_nets:
            continue
        if t.GetClass() == "PCB_VIA":
            p = mm(t.GetPosition())
            chg.append(("%s's new copper (%s)" % (n, vp.split("/")[-2]), n, "all", p, p, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2))
        else:
            chg.append(("%s's new copper (%s)" % (n, vp.split("/")[-2]), n, b.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()),
                        pcbnew.ToMM(t.GetWidth()) / 2))
# (b) moved pads
dpads = collections.defaultdict(list)       # a pad number may stand for several pads (an EP's parts, a hole's ring)
for p in dump["pads"]:
    dpads[(p[0], str(p[1]))].append((p[3] / 1e6 - 30, p[4] / 1e6 - 97))
moved = []
for fp in b0.GetFootprints():
    for pd in fp.Pads():
        k = (fp.GetReference(), pd.GetNumber())
        q = mm(pd.GetPosition())
        if k in dpads and min(math.hypot(q[0] - e[0], q[1] - e[1]) for e in dpads[k]) > MOVED:
            bb = pd.GetBoundingBox()
            x0, y0 = mm(pcbnew.VECTOR2I(bb.GetX(), bb.GetY())); x1, y1 = mm(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
            ls = {b0.GetLayerName(L) for L in pd.GetLayerSet().CuStack()}
            moved.append(("%s.%s" % k, short(pd.GetNetname()), ls, (x0, y0, x1, y1)))
targets = {short(t): "the cfg's targets" for t in cfg.get("targets", [])}
for lane in json.load(open(lanes_p))["lanes"]:      # a fixed path lane's nets: the lane is their re-lay
    if "path" in lane:
        for n_ in lane.get("pair") or [lane.get("net")]:
            targets[short(n_)] = "a planned lane's net (%s: laid pad to pad on its fixed path)" % lane["name"]
for n_ in change_nets:
    targets[n_] = "the change's own re-lay (release_drop: %s)" % str(cfg["release_drop"].get(n_, ""))[:60]
print("change: %d corridor/lane/new-copper pieces (change nets %s), %d moved pads, targets %s" % (
    len(chg), " ".join(sorted(change_nets)) or "-", len(moved), " ".join(sorted(targets)) or "-"))


def d_item(L1, a1, b1, h1, L2, a2, b2, h2):
    if L1 != "all" and L2 != "all" and L1 != L2:
        return 9e9
    return sseg(a1, b1, a2, b2) - h1 - h2


for n in rel:
    hits = collections.Counter()
    where = {}
    for (L, a, b, h) in base.get(n, []):
        for what, m, L2, a2, b2, h2 in chg:
            if m == n:
                continue
            d = d_item(L, a, b, h, L2, a2, b2, h2)
            if d < CLEAR:
                k = "%s (%s)" % (what, m)
                hits[k] += 1
                where.setdefault(k, (round(d, 3), L if L != "all" else "via", a))
        for ref, m, ls, r in moved:
            if L != "all" and L not in ls:
                continue
            pts = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
            inside = r[0] <= a[0] <= r[2] and r[1] <= a[1] <= r[3]
            d = 0.0 if inside else min(sseg(a, b, pts[i - 1], pts[i]) for i in range(4)) - h
            if d < CLEAR:
                k = "moved pad %s (%s)" % (ref, m)
                hits[k] += 1
                where.setdefault(k, (round(d, 3), L if L != "all" else "via", a))
    for ref, m, ls, r in moved:
        if m == n:
            k = "its own pad %s moved" % ref
            hits[k] += 1
            where.setdefault(k, (0.0, "pad", ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)))
    tg = n in targets
    items = len(base.get(n, []))
    # where its base copper lies against the cfg's boxes (not grown): a held net with copper across an edge is cut there
    bx = [tuple(v - o for v, o in zip(b_, (30, 97, 30, 97))) for b_ in cfg["boxes"]]
    inb = lambda p_: any(b_[0] <= p_[0] <= b_[2] and b_[1] <= p_[1] <= b_[3] for b_ in bx)
    nin = sum(1 for (L, a, b, h) in base.get(n, []) if inb(a) and inb(b))
    print("%-16s base copper against the boxes: %d of %d items wholly inside, %d crossing or outside%s" % (
        n, nin, items, items - nin, "" if nin == items else ": " + ", ".join(
            "%s (%.2f, %.2f)-(%.2f, %.2f)" % (L, a[0], a[1], b[0], b[1]) for (L, a, b, h) in base.get(n, [])
            if not (inb(a) and inb(b)))[:400]))
    if not hits and not tg:
        print("%-16s base %3d items: meets nothing of the change: NOT NEEDED" % (n, items))
        continue
    print("%-16s base %3d items: %s%s" % (n, items, ("a target: %s; " % targets[n]) if tg else "",
                                         "; ".join("%s: %d of its items, closest %.3f mm on %s at (%.2f, %.2f)" % (
                                             k, v, where[k][0], where[k][1], where[k][2][0], where[k][2][1])
                                             for k, v in hits.most_common())))
