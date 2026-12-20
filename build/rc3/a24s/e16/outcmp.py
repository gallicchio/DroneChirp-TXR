#!/usr/bin/env python3
"""outcmp.py BASE NEW --boxes "x0,y0,x1,y1;..." [--release NET,NET,...] [--json OUT] (E16, pod agent 24, 2026-12-19): the
locality test.

Every top-level item of the two boards, its text with uuid/tstamp blanked (as e7b/idt/cmp_items.py), sorted by where it
lies against the change boxes (KiCad page mm, closed):
  segment: "in" if its centre line meets a box, else "out";  via: "in" if its centre lies in a box, else "out";
  zone: "in" if its outline meets a box, else "out" (its fill compared on its own: the fill follows the copper);
  footprint and graphics: compared whole.
The "out" items of the two boards are compared as multisets.  A net "crosses a box edge" if either board has an item of
it that meets a box and also runs outside it (a segment, a via's disc, a zone's outline), or a segment of it ends within
a box's edge band.  The test: every "out" segment or via only one board has belongs to a net that crosses a box edge.
Prints the counts, every crossing net with its differing items, and every VIOLATION (an out item of a net that does not
cross).  Exit 0 if no violation, 1 if any, 2 on an error or an empty board.

(v11, the coordinator's DECISIONS ~22:xx) --release: the cfg's released nets (its "release", release_drop's included).
A released net's base copper is removed on purpose, so its out items only the base has are listed apart, as INTENDED
REMOVALS (a released net), and are neither crossing rows nor violations; its out items only the new board has are judged
as any net's."""
import collections, json, re, sys

U = re.compile(r'\((uuid|tstamp) "?[0-9a-fA-F-]{8,}"?\)')
D = re.compile(r'\(date "[^"]*"\)')
NUM = r'(-?[0-9.]+)'


def items(p):
    out, cur = [], None
    for l in open(p, encoding="utf-8"):
        if l.startswith("\t(") and not l.startswith("\t\t"):
            if cur is not None:
                out.append("".join(cur))
            cur = [l]
        elif cur is not None:
            cur.append(l)
    if cur is not None:
        out.append("".join(cur))
    return [D.sub('(date "-")', U.sub(r'(\1 -)', b)) for b in out]


def kind(b):
    return b.lstrip("\t(").split(None, 1)[0].rstrip(")")


def net(b):
    m = re.search(r'\(net "([^"]*)"\)', b)
    return m.group(1) if m else ""


def clip_t(p0, p1, b):
    t0, t1 = 0.0, 1.0
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    for p, q in ((-dx, p0[0] - b[0]), (dx, b[2] - p0[0]), (-dy, p0[1] - b[1]), (dy, b[3] - p0[1])):
        if p == 0:
            if q < 0:
                return None
        else:
            r = q / float(p)
            if p < 0:
                if r > t1:
                    return None
                t0 = max(t0, r)
            else:
                if r < t0:
                    return None
                t1 = min(t1, r)
    return (t0, t1) if t1 >= t0 else None


def inbox(x, y, b, m=0.0):
    return b[0] - m <= x <= b[2] + m and b[1] - m <= y <= b[3] + m


def pip(x, y, pts):
    ins, n = False, len(pts)
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
        if (ya > y) != (yb > y) and x < xa + (y - ya) * (xb - xa) / (yb - ya):
            ins = not ins
    return ins


def poly_meets(pts, b):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if max(xs) < b[0] or min(xs) > b[2] or max(ys) < b[1] or min(ys) > b[3]:
        return False
    if any(inbox(x, y, b) for x, y in pts):
        return True
    if any(pip(x, y, pts) for x, y in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))):
        return True
    return any(clip_t(pts[i], pts[(i + 1) % len(pts)], b) is not None for i in range(len(pts)))


def poly_within(pts, b):
    return all(inbox(x, y, b) for x, y in pts)


def zone_split(b):
    """(definition text without fills, fill text, outline points)"""
    lines = b.splitlines(True)
    dfn, fill, depth_fill = [], [], None
    for l in lines:
        if depth_fill is None and l.startswith("\t\t(filled_polygon"):
            depth_fill = True
            fill.append(l)
            continue
        if depth_fill:
            fill.append(l)
            if l.startswith("\t\t)"):
                depth_fill = None
            continue
        dfn.append(l)
    d = "".join(dfn)
    m = re.search(r'\t\t\(polygon\s*\(pts(.*?)\)\s*\)', d, re.S)
    pts = [(float(x), float(y)) for x, y in re.findall(r'\(xy ' + NUM + ' ' + NUM + r'\)', m.group(1))] if m else []
    return d, "".join(fill), pts


def classify(b, boxes):
    """('in' | 'out', crosses_edge, geometry)"""
    k = kind(b)
    if k == "segment":
        s = tuple(map(float, re.search(r'\(start ' + NUM + ' ' + NUM + r'\)', b).groups()))
        e = tuple(map(float, re.search(r'\(end ' + NUM + ' ' + NUM + r'\)', b).groups()))
        w = float(re.search(r'\(width ' + NUM + r'\)', b).group(1))
        meets = [x for x in (clip_t(s, e, bx) for bx in boxes) if x is not None]
        if not meets:
            return "out", False, (s, e, w)
        inside_all = any(x[0] <= 0.0 and x[1] >= 1.0 for x in meets)
        return "in", not inside_all, (s, e, w)
    if k == "via":
        c = tuple(map(float, re.search(r'\(at ' + NUM + ' ' + NUM + r'\)', b).groups()))
        r = float(re.search(r'\(size ' + NUM + r'\)', b).group(1)) / 2
        cin = any(inbox(c[0], c[1], bx) for bx in boxes)
        near = any(inbox(c[0], c[1], bx, r) for bx in boxes)
        full = any(inbox(c[0], c[1], (bx[0] + r, bx[1] + r, bx[2] - r, bx[3] - r)) for bx in boxes)
        return ("in" if cin else "out"), (near and not full), (c, r)
    if k == "zone":
        d, f, pts = zone_split(b)
        if not pts:
            return "out", False, None
        meets = any(poly_meets(pts, bx) for bx in boxes)
        within = any(poly_within(pts, bx) for bx in boxes)
        return ("in" if meets else "out"), (meets and not within), pts
    return "whole", False, None


def main():
    a = sys.argv[1:]
    if len(a) < 2 or "--boxes" not in a:
        print(__doc__)
        return 2
    base, new = a[0], a[1]
    boxes = []
    for s in a[a.index("--boxes") + 1].split(";"):
        if s.strip():
            x0, y0, x1, y1 = map(float, s.split(","))
            boxes.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    jout = a[a.index("--json") + 1] if "--json" in a else None
    rel = set(x for x in (a[a.index("--release") + 1].split(",") if "--release" in a else []) if x)
    rel_s = {x.split("/")[-1] for x in rel}
    A, B = items(base), items(new)
    if not A or not B:
        print("a board is empty")
        return 2
    print("boards: base %s (%d items), new %s (%d items); %d boxes: %s" % (base, len(A), new, len(B), len(boxes),
          " ".join("[%.3f %.3f %.3f %.3f]" % bx for bx in boxes)))
    cross = collections.defaultdict(set)          # net -> {"base"/"new"}
    side = {}
    for tag, L in (("base", A), ("new", B)):
        out_c, zfill, whole, inc = collections.Counter(), {}, collections.Counter(), collections.Counter()
        for b in L:
            k = kind(b)
            where, cr, geo = classify(b, boxes)
            n = net(b)
            if cr and n:
                cross[n].add(tag)
            if where == "whole":
                whole[b] += 1
            elif where == "out":
                if k == "zone":
                    d, f, _ = zone_split(b)
                    out_c[d] += 1
                    zfill.setdefault(d, []).append(f)
                else:
                    out_c[b] += 1
            else:
                inc[(k, n)] += 1
        side[tag] = (out_c, zfill, whole, inc)
    (oa, za, wa, ia), (ob, zb, wb, ib) = side["base"], side["new"]
    only_a, only_b = oa - ob, ob - oa
    kinds = lambda c: collections.Counter(kind(b) for b in c.elements())
    print("out items: base %d, new %d; only base %d (%s), only new %d (%s)" % (
        sum(oa.values()), sum(ob.values()), sum(only_a.values()), dict(kinds(only_a)), sum(only_b.values()),
        dict(kinds(only_b))))
    wd_a, wd_b = wa - wb, wb - wa
    print("footprints and graphics (whole): only base %d (%s), only new %d (%s)" % (
        sum(wd_a.values()), dict(kinds(wd_a)), sum(wd_b.values()), dict(kinds(wd_b))))
    for tag, c in (("base", wd_a), ("new", wd_b)):
        for b in list(c.elements())[:10]:
            m = re.search(r'\(property "Reference" "([^"]*)"', b)
            print("   only %s: %s %s" % (tag, kind(b), m.group(1) if m else b.splitlines()[0].strip()[:60]))
    zf = sum(1 for d in set(za) & set(zb) if sorted(za[d]) != sorted(zb[d]))
    print("out zones with the same outline: %d; of them with a different fill: %d" % (len(set(za) & set(zb)), zf))
    for d in sorted(set(za) & set(zb)):
        if sorted(za[d]) != sorted(zb[d]):
            m = re.search(r'\(name "([^"]*)"\)', d)
            print("   fill differs: %s (net %s)" % (m.group(1) if m else "-", net(d) or "-"))
    by = collections.defaultdict(lambda: [[], []])
    for i, c in enumerate((only_a, only_b)):
        for b in c.elements():
            by[net(b) if kind(b) != "zone" else "zone:" + net(b)][i].append(b)
    viol = 0
    print("nets that cross a box edge: %s" % " ".join(sorted(n.split("/")[-1] for n in cross)))
    rows, intended = [], []
    for n in sorted(by):                          # (v11) a released net's removed base copper: intended, listed apart
        if n.split("/")[-1] in rel_s and by[n][0]:
            intended.append((n, by[n][0]))
            by[n][0] = []
    print("INTENDED REMOVALS (a released net's base copper outside the boxes, --release): %d items of %d nets" % (
        sum(len(L) for n, L in intended), len(intended)))
    for n, L in intended:
        segs = [b for b in L if kind(b) == "segment"]
        mm_ = 0.0
        for b in segs:
            (s_, e_, w_) = classify(b, boxes)[2]
            mm_ += ((e_[0] - s_[0]) ** 2 + (e_[1] - s_[1]) ** 2) ** 0.5
        print("  released  %-34s only base %3d (%s; %.1f mm of track)" % (n.split("/")[-1][:34], len(L),
              dict(collections.Counter(kind(b) for b in L)), mm_))
    for n in sorted(by):
        if not by[n][0] and not by[n][1]:
            continue
        nn = n[5:] if n.startswith("zone:") else n
        ok = nn in cross
        la, lb = by[n]
        viol += 0 if ok else len(la) + len(lb)
        rows.append({"net": n, "crosses": ok, "only_base": len(la), "only_new": len(lb)})
        print("  %-9s %-34s only base %3d, only new %3d" % ("crossing" if ok else "VIOLATION", n.split("/")[-1][:34],
                                                               len(la), len(lb)))
        for tag, L in (("base", la), ("new", lb)):
            for b in L[:6]:
                where, cr, geo = classify(b, boxes)
                if kind(b) == "segment":
                    (s, e, w) = geo
                    lay = re.search(r'\(layer "([^"]*)"\)', b).group(1)
                    print("      %s segment %s (%.4f, %.4f)-(%.4f, %.4f) w %.3f" % (tag, lay, s[0], s[1], e[0], e[1], w))
                elif kind(b) == "via":
                    print("      %s via (%.4f, %.4f)" % (tag, geo[0][0], geo[0][1]))
                else:
                    m = re.search(r'\(name "([^"]*)"\)', b)
                    print("      %s %s %s" % (tag, kind(b), m.group(1) if m else ""))
    inside = collections.Counter()
    for (k, n), c in ia.items():
        inside[k] += 0
    print("in items (meeting a box): base %s, new %s" % (
        dict(collections.Counter(k for (k, n), c in ia.items() for _ in range(c))),
        dict(collections.Counter(k for (k, n), c in ib.items() for _ in range(c)))))
    print("VIOLATIONS (out items of nets that do not cross a box edge): %d" % viol)
    if jout:
        json.dump({"rows": rows, "violations": viol, "cross": sorted(cross),
                   "intended": [{"net": n, "only_base": len(L)} for n, L in intended]}, open(jout, "w"), indent=1)
    return 0 if viol == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
