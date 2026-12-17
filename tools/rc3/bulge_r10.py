#!/usr/bin/env python3
"""bulge_r10.py W KIND IN.json [OUT.json] [--boxes trim|shift|keep] -- (pod agent 24's build helper, 2026-12-12; the
coordinator's west-bulge ruling for RC3 netlist revision 10) one of the RC3 plan's JSON files moved to the board whose
west edge bulges W mm (gen/outline.py: DRONECHIRP_BULGE_W, BULGE_BANDS, each band (x_cut, y0, y1), board mm): every
point west of its band's cut moves W west (outline.bx), the rest stays.  tools/rc3/grow.py's twin for x.  KIND:
    placement  tools/rc3/placement_rc3_*.json: each part by its centre, so a part across a cut moves whole (the parts
               whose centre lies within 3 mm of a cut are listed: this file has no courtyards to tell a straddler)
    slow       an rc3_slow.json (gen/'s or a line copy's): every via, and every row's points.  A row that crosses a band's
               edge is cut there into rows: a piece with both ends in the band moves, one with neither stays, and the
               piece between (its ends one each side) is STRETCHED where it crosses a cut, SHEARED where it crosses a
               band's top or bottom edge (an edge point belongs to the band, a cut point does not); a row through the
               band with both ends outside is split in three or more.  A row end or via on one of placement 10f's
               four straddling pads (PADS: R543.2 and C761.1 move with their parts, east of a cut; R545.1 and L289.1
               stay with theirs, west of one) goes with its pad, not its band
    supply     an rc3_supply.py (gen/'s or a line copy's, written for revision 10): gen/rc3_supply.py's two bulge blocks
               (Q504's pour, tongue and boxes moved W west under outline.BULGE_W; copper()'s area print) inserted
               after their anchors (POURS_R10_BOXES's statement; POURS.update(POURS_R10)).  W is not used: the blocks
               read DRONECHIRP_BULGE_W at run time, and do nothing without it
    lanes      rc3_lanes.json: the key's pads and the In4 patches by point; each lane's boxes (the rows above and the
               "q501_9f" / "r10" blocks, which grow.py leaves alone) where they overlap a band, by field:
                 corridor, reserve  TRIMMED to the cut (no fast lane moves: a lane's corridor stays out of the moved
                                    block and out of the corridor the bulge opens east of it, and a reserve does not
                                    hold room there against the slow nets);
                 close, cross       KEPT (a close box only keeps its lane out; a cross window belongs to a GNSS line
                                    the lane crosses, and none of revision 10's is in a band)
               --boxes trim | shift | keep sets every field alike (shift: the piece west of the cut moved W west)
    bias       gen/rc3_split_bias.json: lane 0's table moves W west whole, as its parts all do (gen/rc3_split.skeleton
               moves it at load time when DRONECHIRP_BULGE_W is set); checks that each lane-0 item and key pad touches
               the band and no lane-1 one does, and lists the lane-0 items that reach out of it (onto a straddler's
               pad).  With OUT, writes the moved table, marked "_bulge" (rc3_split.skeleton takes it as it is), its
               cut_boxes by centre, for tools that read the table themselves (tools/rc3/r10_gen.py's slow-row cut)
Prints every group moved and every row or box across an edge, so each can be checked or re-planned.  Writes OUT only,
never IN; without OUT it only reports."""
import json, math, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import outline                                 # noqa: E402  (BULGE_BANDS: the bands are the outline's)

BANDS = tuple(outline.BULGE_BANDS)
GEN = os.path.dirname(os.path.abspath(outline.__file__))
# placement 10f's parts across a cut with a pad on the far side (the f9 board's pads, board mm, + 0.05): the part moves
# by its centre, so each pad goes with its part
PADS = [("R543.2", (15.30, 51.275, 16.625, 54.725), True), ("C761.1", (8.80, 56.69, 9.46, 57.41), True),
        ("R545.1", (11.375, 46.775, 12.70, 50.225), False), ("L289.1", (8.115, 65.27, 9.09, 66.32), False)]
W = 0.0
EDGES_Y = sorted({e for c, a, b in BANDS for e in (a, b)})


def inb(x, y):
    return any(x < c and a <= y <= b for c, a, b in BANDS)


def bx(x, y):
    return round(x - W, 4) if inb(x, y) else x


def pad_of(p):
    return next(((n, m) for n, b, m in PADS if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]), None)


def inp(p):
    """A slow row's point: in the band, or on a straddler's pad that moves."""
    o = pad_of(p)
    return o[1] if o else inb(*p)


def bxp(p):
    return round(p[0] - W, 4) if inp(p) else p[0]


def near_cut(x, y, d=3.0):
    return any(abs(x - c) < d and a - d <= y <= b + d for c, a, b in BANDS)


def on_edge(p):
    """What band edge (or straddler's pad) a row's end lies on, if any."""
    o = pad_of(p)
    if o:
        return "%s (%s with its part)" % (o[0], "moves" if o[1] else "stays")
    for c, a, b in BANDS:
        if abs(p[0] - c) < 1e-9 and a <= p[1] <= b:
            return "the cut x %.1f" % c
        for e in (a, b):
            if abs(p[1] - e) < 1e-9 and p[0] < c:
                return "y %.1f" % e
    return None


def cuts_on(p, q):
    """The points (with what they cross) where p->q crosses a band's edge, in order from p."""
    (x0, y0), (x1, y1) = p, q
    out = []
    for c, a, b in BANDS:
        if (x0 - c) * (x1 - c) < 0:
            t = (c - x0) / (x1 - x0)
            y = y0 + t * (y1 - y0)
            if a <= y <= b:
                out.append((t, (c, round(y, 4)), "the cut x %.1f" % c))
        for e in (a, b):
            if (y0 - e) * (y1 - e) < 0:
                t = (e - y0) / (y1 - y0)
                x = x0 + t * (x1 - x0)
                if x < c:
                    out.append((t, (round(x, 4), e), "y %.1f" % e))
    out.sort()
    keep = []                                   # (a corner of two bands: one point)
    for o in out:
        if not keep or abs(o[0] - keep[-1][0]) > 1e-9:
            keep.append(o)
    return keep


def ang(v):
    return math.degrees(math.atan2(v[1], v[0])) % 180.0


def slow_row(r):
    """A line row's pieces after the move and its note (None: moved whole or left)."""
    p, q = [tuple(r[3][0]), tuple(r[3][1])]
    cs = cuts_on(p, q)
    pts = [p] + [c[1] for c in cs] + [q]
    what = [on_edge(p)] + [c[2] for c in cs] + [on_edge(q)]
    mv = [inp(a) for a in pts]
    pieces = []                                  # [a, b, moved_a, moved_b, crossing]
    for i in range(len(pts) - 1):
        if math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) < 1e-9:
            continue
        cr = " and ".join(w for w in (what[i], what[i + 1]) if w) if mv[i] != mv[i + 1] else None
        if pieces and pieces[-1][2] == pieces[-1][3] == mv[i] == mv[i + 1]:
            pieces[-1][1] = pts[i + 1]           # (the same state on both sides of an edge: one piece)
            continue
        pieces.append([pts[i], pts[i + 1], mv[i], mv[i + 1], cr])
    rows = [[r[0], r[1], r[2], [[bxp(a), a[1]], [bxp(b), b[1]]]] + r[4:] for a, b, _, _, _ in pieces]
    bent = [pc for pc in pieces if pc[2] != pc[3]]
    if not bent and len(pieces) == 1:
        return rows, ("moved" if pieces[0][2] else None)
    notes = []
    for a, b, ma, mb, cr in bent:
        v0 = (b[0] - a[0], b[1] - a[1])
        v1 = (bxp(b) - bxp(a), b[1] - a[1])
        kind = "stretched" if "the cut" in (cr or "") or "with its part" in (cr or "") else "sheared"
        if abs(v0[1]) < 1e-6:
            d = "%+.1f mm" % (math.hypot(*v1) - math.hypot(*v0))
        else:
            d = "%.1f -> %.1f mm, its angle %.0f -> %.0f deg" % (math.hypot(*v0), math.hypot(*v1), ang(v0), ang(v1))
        notes.append("%s across %s (%s)" % (kind, cr or "an edge it ends on", d))
    if len(pieces) > 1:
        notes.append("cut into %d rows" % len(pieces))
    if any(off_board(tuple(x[3][0]), tuple(x[3][1])) for x in rows):
        notes.append("OFF THE BOARD: a piece runs at x < 0 outside the lobe (re-plan it)")
    if not mv[0] and not mv[-1] and any(pc[2] or pc[3] for pc in pieces):
        notes.append("through the band, both ends outside")
    return rows, "; ".join(notes)


def off_board(a, b):
    """Whether a moved row's piece a-b runs at x < 0 outside the lobe (y BULGE_Y0-BULGE_Y1): off the board."""
    (x0, y0), (x1, y1) = a, b
    if min(x0, x1) >= 0.0:
        return False
    if x0 < 0.0 and x1 < 0.0:
        ys = (y0, y1)
    else:                                       # the part with x < 0
        t = -x0 / (x1 - x0)
        yc = y0 + t * (y1 - y0)
        ys = (y0, yc) if x0 < 0.0 else (yc, y1)
    return min(ys) < BANDS[0][1] - 1e-9 or max(ys) > BANDS[-1][2] + 1e-9


def split_box(b, mode):
    """A box's pieces after the move (trim: the part west of a cut dropped; shift: moved W west; keep: as it is)."""
    x0, y0, x1, y1 = b
    ys = sorted({y0, y1} | {e for e in EDGES_Y if y0 < e < y1})
    out = []
    for ya, yb in zip(ys, ys[1:]):
        ym = (ya + yb) / 2.0
        cut = next((c for c, a, bb in BANDS if a <= ym <= bb), None)
        if cut is None or x0 >= cut or mode == "keep":
            out.append([x0, ya, x1, yb])
            continue
        if x1 > cut:
            out.append([cut, ya, x1, yb])
        if mode == "shift":
            out.append([round(x0 - W, 4), ya, round(min(x1, cut) - W, 4), yb])
    merged = []
    for o in out:                               # (pieces one above the other with the same x span: one box)
        m = next((k for k in merged if k[0] == o[0] and k[2] == o[2] and abs(k[3] - o[1]) < 1e-9), None)
        if m:
            m[3] = o[3]
        else:
            merged.append(list(o))
    return merged


def overlaps(b):
    return any(b[0] < c and b[1] < bb and b[3] > a for c, a, bb in BANDS)


POLICY = {"corridor": "trim", "reserve": "trim", "close": "keep", "cross": "keep"}
KNOWN = ("name", "pair", "layers", "cost", "corridor", "reserve", "cross", "close", "gnd", "in3_keep", "in3_clear",
         "tries", "end_grow", "note", "skip")


def lanes(d, notes, mode):
    moved = [k for k, v in d["key"].items() if inb(*v)]
    d["key"] = {k: [bx(*v), v[1]] for k, v in d["key"].items()}
    notes.append("key: %d of %d pads in a band%s" % (len(moved), len(d["key"]), (": " + " ".join(moved)) if moved else ""))
    for i, b in enumerate(d.get("in4", [])):
        if overlaps(b):
            notes.append("in4 box %s overlaps a band: kept (check it)" % (b,))
    groups = [("", ln) for ln in d["lanes"]] + [(blk + ":", ln) for blk in ("q501_9f", "r10")
                                               for k, ln in sorted(d.get(blk, {}).items()) if k != "_doc"]
    for tag, ln in groups:
        name = tag + ln.get("name", "?")
        for f in ("corridor", "reserve", "close"):
            for L, bs in ln.get(f, {}).items():
                new = []
                for b in bs:
                    if not overlaps(b):
                        new.append(b)
                        continue
                    m = mode or POLICY[f]
                    nb = split_box(b, m)
                    new += nb
                    notes.append("%s %s layer %s box (%s) overlaps a band: %s%s" % (
                        name, f, L, ", ".join("%.2f" % v for v in b), {"trim": "trimmed", "shift": "shifted",
                                                                        "keep": "kept"}[m],
                        "" if m == "keep" else " -> " + " ".join("(%s)" % ", ".join("%.2f" % v for v in x) for x in nb)))
                ln[f][L] = new
        if "cross" in ln:
            new = []
            for b in ln["cross"]:
                if overlaps(b):
                    m = mode or POLICY["cross"]
                    nb = split_box(b, m)
                    notes.append("%s cross box (%s) overlaps a band: %s" % (name, ", ".join("%.2f" % v for v in b), m))
                    new += nb
                else:
                    new.append(b)
            ln["cross"] = new
        for k in [k for k in ln if k not in KNOWN]:
            notes.append("%s: field %r left as it is (check it)" % (name, k))


def block(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a) + len(end)]


A_BOXES = "(5.5, 65.3, 6.75, 66.6)]      # (the tongue in two, clear of HEAT4_I's row by cut_box's margin)\n"
A_UPDATE = "        POURS.update(POURS_R10)\n"
TONGUE = "_R10_TONGUE_BOARD = [(4.25, 63.35), (6.75, 63.35), (6.75, 66.6), (5.32, 66.6), (4.25, 65.53)]"


def supply(src, dst):
    g = open(os.path.join(GEN, "rc3_supply.py")).read()
    b1 = block(g, "# (pod agent 24's build helper, 2026-12-12, the coordinator's west-bulge ruling) With DRONECHIRP_BULGE_W",
               "for x0, y0, x1, y1 in POURS_R10_BOXES]\n")
    b2 = block(g, "        if _BULGE_W:                        # (the west bulge: the pour moved with Q504)", "flush=True)\n")
    s = open(src).read()
    if "_BULGE_W" in s:
        raise SystemExit("bulge_r10.py: %s has the bulge's pour blocks already" % src)
    for a, what in ((A_BOXES, "POURS_R10_BOXES's last line"), (A_UPDATE, "POURS.update(POURS_R10)"), (TONGUE, "the tongue as drawn")):
        if s.count(a) != 1:
            raise SystemExit("bulge_r10.py: %s: %s found %d times (want 1): not patched" % (src, what, s.count(a)))
    s = s.replace(A_BOXES, A_BOXES + b1).replace(A_UPDATE, A_UPDATE + b2)
    print("  inserted gen/rc3_supply.py's pour block (%d lines) after POURS_R10_BOXES and its area print (%d lines) "
          "after POURS.update(POURS_R10)" % (b1.count("\n"), b2.count("\n")))
    if dst:
        open(dst + ".tmp", "w").write(s)
        os.replace(dst + ".tmp", dst)
    print("bulge_r10.py: supply %s -> %s" % (src, dst or "(report only)"))


def main():
    global W
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mode = None
    if "--boxes" in sys.argv:
        mode = sys.argv[sys.argv.index("--boxes") + 1]
        args.remove(mode)
        if mode not in ("trim", "shift", "keep"):
            raise SystemExit("bulge_r10.py: --boxes is trim, shift or keep")
    if len(args) < 3:
        raise SystemExit(__doc__)
    W, kind, src = float(args[0]), args[1], args[2]
    dst = args[3] if len(args) > 3 else None
    if W <= 0:
        raise SystemExit("bulge_r10.py: W must be above 0")
    if dst and os.path.abspath(dst) == os.path.abspath(src):
        raise SystemExit("bulge_r10.py: OUT is IN: write a new file")
    if kind == "supply":
        return supply(src, dst)
    d = json.load(open(src))
    notes = []
    if kind == "placement":
        mv, near = [], []
        for ref, v in d["place"].items():
            if inb(v[0], v[1]):
                mv.append(ref)
                v[0] = round(v[0] - W, 4)
            elif near_cut(v[0], v[1]):
                near.append(ref)
        notes.append("moved %d parts: %s" % (len(mv), " ".join(sorted(mv))))
        nm = sorted(r for r in mv if near_cut(d["place"][r][0] + W, d["place"][r][1]))
        notes.append("moved, centre within 3 mm of a cut (a straddler moves whole; check its pads and copper): %s" % " ".join(nm))
        notes.append("left, centre within 3 mm of a cut (check none reaches into the moved block): %s" % " ".join(sorted(near)))
    elif kind == "slow":
        n = dict(moved=0, vias=0, bent=0, rows_in=0, rows_out=0)
        for name, rec in d["nets"].items():
            rows = []
            for r in rec["rows"]:
                if r[0] == "via":
                    if inp(r[2]):
                        n["vias"] += 1
                        r = [r[0], r[1], [bxp(r[2]), r[2][1]]] + r[3:]
                    rows.append(r)
                    continue
                n["rows_in"] += 1
                new, note = slow_row(r)
                if note == "moved":
                    n["moved"] += 1
                elif note:
                    n["bent"] += 1
                    p, q = r[3]
                    notes.append("%s row on %s (%.2f, %.2f)-(%.2f, %.2f): %s" % (name, r[2], p[0], p[1], q[0], q[1], note))
                rows += new
                n["rows_out"] += len(new)
            rec["rows"] = rows
        notes.append("rows moved whole %d, vias moved %d, rows across an edge %d (above); %d line rows in, %d out" % (
            n["moved"], n["vias"], n["bent"], n["rows_in"], n["rows_out"]))
    elif kind == "lanes":
        lanes(d, notes, mode)
    elif kind == "bias":
        k0 = d["key"]["0"]
        out0 = [k for k, v in k0.items() if not inb(*v)]
        in1 = [k for k, v in d["key"]["1"].items() if inb(*v)]
        pts = lambda it: it[3] if it[0] == "track" else [it[2]]
        part0 = [i for i, it in enumerate(d["lane0"]) if not all(inb(*p) for p in pts(it))]
        bad0 = [i for i, it in enumerate(d["lane0"]) if not any(inb(*p) for p in pts(it))]
        bad1 = [i for i, it in enumerate(d["lane1"]) if any(inb(*p) for p in pts(it))]
        notes.append("lane 0: key pads in the band %d of %d%s; items wholly in it %d of %d, reaching out of it %d%s, "
                     "outside it %d (the table moves whole)" % (
            len(k0) - len(out0), len(k0), (" (OUT: %s)" % " ".join(out0)) if out0 else "",
            len(d["lane0"]) - len(part0), len(d["lane0"]), len(part0) - len(bad0), "".join(
                " (item %d %s: %s out)" % (i, d["lane0"][i][1], " ".join("(%.3f, %.3f)" % tuple(p) for p in pts(d["lane0"][i])
                                                                      if not inb(*p))) for i in part0 if i not in bad0),
            len(bad0)))
        notes.append("lane 1: key pads in the band %d, items touching it %d" % (len(in1), len(bad1)))
        cb = [b for b in d["cut_boxes"] if inb((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)]
        acr = [b for b in cb if not (inb(b[0], b[1]) and inb(b[2], b[3]))]
        notes.append("cut_boxes moved by centre %d of %d (%d of them reach over a band's edge, moved whole)" % (
            len(cb), len(d["cut_boxes"]), len(acr)))
        if dst:
            if d.get("_bulge"):
                raise SystemExit("bulge_r10.py: %s is moved already (_bulge %s)" % (src, d["_bulge"]))
            sh = lambda p: [round(p[0] - W, 4), p[1]]
            d["key"]["0"] = {k: sh(v) for k, v in k0.items()}
            d["lane0"] = [["track", it[1], it[2], [sh(p) for p in it[3]], it[4]] if it[0] == "track" else
                          ["via", it[1], sh(it[2]), it[3]] for it in d["lane0"]]
            d["cut_boxes"] = [[round(b[0] - W, 4), b[1], round(b[2] - W, 4), b[3]]
                              if inb((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0) else b for b in d["cut_boxes"]]
            d["_bulge"] = W
        if out0 or in1 or bad0 or bad1:
            notes.append("NOT CLEAN: a lane-0 key pad or item outside the band, or a lane-1 one in it (above)")
    else:
        raise SystemExit("bulge_r10.py: KIND is placement, slow, lanes, bias or supply")
    for x in notes:
        print("  " + x)
    if dst:
        if kind != "bias":
            d["_bulge"] = "moved by tools/rc3/bulge_r10.py: the west edge bulged %.1f mm (bands %s: x west of the cut " \
                          "- %.1f) from %s" % (W, " ".join("x<%.1f y %.1f-%.1f" % b for b in BANDS), W, src)
        tmp = dst + ".tmp"
        json.dump(d, open(tmp, "w"), indent=0 if kind == "slow" else 1)
        os.replace(tmp, dst)
    print("bulge_r10.py: %s %s -> %s (%d notes)" % (kind, src, dst or "(report only)", len(notes)))


main()
