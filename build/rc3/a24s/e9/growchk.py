"""growchk.py BOARD (E9, agent 23f; KiCad Python; reads only): every 0.60 mm via judged by patch 6's rule against its
net's other copper as the finished board has it (pads as boxes, tracks, vias), page mm; prints the failures and what
they fail on, under two track models: disc (the patch: a track as the disc of its half width at its nearest point) and
strip (a track's side as a straight edge, its ends as discs)."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
APART, CHORD = 0.02, 0.15
def pt_seg(p, a, c):
    ax, ay = a; bx, by = c; px, py = p
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if L2 < 1e-12 else max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)), t
cu = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        cu.setdefault(t.GetNetname(), []).append(("disc", "all", (x, y, mm(t.GetWidth(pcbnew.F_Cu)) / 2)))
    else:
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        cu.setdefault(t.GetNetname(), []).append(("seg", t.GetLayer(), (a, c, mm(t.GetWidth()) / 2)))
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        cu.setdefault(p.GetNetname(), []).append(("rect", p.GetLayerSet(), (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), "%s.%s" % (f.GetReference(), p.GetNumber())))
def chord(d, r, r2):
    q = (-d + r - r2) * (-d - r + r2) * (-d + r + r2) * (d + r + r2)
    return math.sqrt(q) / d if q > 0 else 0.0
def on(e, L):
    return e[1] == "all" or (e[0] == "seg" and e[1] == L) or (e[0] == "rect" and e[1].Contains(L))
def covered(c, items, skip):
    for e in items:
        if e is skip:
            continue
        if e[0] == "disc":
            if math.hypot(c[0] - e[2][0], c[1] - e[2][1]) <= e[2][2] - 0.05:
                return True
        elif e[0] == "seg":
            if pt_seg(c, e[2][0], e[2][1])[0] <= e[2][2] - 0.05:
                return True
        else:
            x0, y0, x1, y1 = e[2]
            if x0 + 0.05 <= c[0] <= x1 - 0.05 and y0 + 0.05 <= c[1] <= y1 - 0.05:
                return True
    return False
def judge(net, x, y, r, model, L=None):
    bad = []
    items = [e for e in cu.get(net, []) if L is None or on(e, L)]
    me = [e for e in items if e[0] == "disc" and math.hypot(e[2][0] - x, e[2][1] - y) < 0.01]
    for e in items:
        k = e[0]
        if model == "cover":
            if k == "disc":
                q = (e[2][0], e[2][1])
            elif k == "seg":
                d_, t_ = pt_seg((x, y), e[2][0], e[2][1]); a_, c_ = e[2][0], e[2][1]
                q = (a_[0] + t_ * (c_[0] - a_[0]), a_[1] + t_ * (c_[1] - a_[1]))
            else:
                q = (min(max(x, e[2][0]), e[2][2]), min(max(y, e[2][1]), e[2][3]))
            dq = math.hypot(q[0] - x, q[1] - y)
            c = (x + r * (q[0] - x) / dq, y + r * (q[1] - y) / dq) if dq > 1e-9 else (x, y)
            if covered(c, items, e) and not covered(c, me, None) or covered(c, [z for z in items if z is not e and z not in me], None):
                continue
        if k == "disc":
            d, r2 = math.hypot(e[2][0] - x, e[2][1] - y), e[2][2]
            if d < 0.01:
                continue
            if d >= r + r2 + APART or d <= abs(r - r2):
                continue
            if chord(d, r, r2) < CHORD:
                bad.append("via (%.2f,%.2f) d%.3f" % (e[2][0], e[2][1], d))
        elif k == "seg":
            a, c, hw = e[2]
            d, t = pt_seg((x, y), a, c)
            if d >= r + hw + APART or d <= abs(r - hw):
                continue
            if model == "strip" and 0 < t < 1:
                # the via against the strip's side: a straight edge hw from the centre line
                dd = d - hw
                ch = 2 * math.sqrt(max(r * r - dd * dd, 0.0)) if dd > 0 else 99
            else:
                ch = chord(d, r, hw)
            if ch < CHORD:
                bad.append("track (%.2f,%.2f)-(%.2f,%.2f) w%.2f d%.3f" % (a[0], a[1], c[0], c[1], 2 * hw, d))
        else:
            x0, y0, x1, y1 = e[2]
            dx, dy = max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)
            d = math.hypot(dx, dy)
            if d <= 1e-9 or d >= r + APART:
                continue
            if 2 * math.sqrt(max(r * r - d * d, 0.0)) < CHORD:
                bad.append("pad %s d%.3f" % (e[3], d))
    return bad
n = {"disc": 0, "strip": 0, "cover": 0}; tot = 0
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA" or abs(mm(t.GetWidth(pcbnew.F_Cu)) - 0.6) > 1e-3:
        continue
    tot += 1
    x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
    for model in ("disc", "strip", "cover"):
        bad = []
        for L in b.GetEnabledLayers().CuStack():
            bl = judge(t.GetNetname(), x, y, 0.3, model, L)
            bad += ["%s %s" % (b.GetLayerName(L), z) for z in bl]
        if bad:
            n[model] += 1
            if model == "cover" or "-v" in sys.argv:
                print("%-5s %-10s (%.3f,%.3f): %s" % (model, t.GetNetname().split("/")[-1][:10], x, y, "; ".join(bad[:3])))
print("0.60 vias %d; failing: disc model %d, strip model %d, cover model %d" % (tot, n["disc"], n["strip"], n["cover"]))
