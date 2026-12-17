#!/usr/bin/env python3
"""fix_necks.py IN OUT [--no-drc] -- (Pod layout agent 23f, 2026-12-17; the coordinator's order "fix_necks", finish.sh's
"necks" step under DRONECHIRP_FIX_NECKS=1) same-net copper narrower than 0.127 mm made solid or opened, so KiCad's DRC
reads no connection_width item once gen's min_connection is 0.127.  KiCad's Python.

TARGETS: KiCad's own connection_width items (kicad-cli's DRC on a copy whose .kicad_pro says min_connection 0.127), each
located by its width on its net and layer with neck_lib's reproduction of KiCad's measure (the net's copper merged from
ERROR_OUTSIDE polygons: it gives KiCad's widths to 0.1 um), and the two items whose outlines make it; and neck_gate's
load-bearing list where that measure confirms a neck.
FIXES, each one spot (X and Y the two items):
  BRIDGE  (a solid join) a short track of the net through the spot from deep in X to deep in Y (a track's centre-line, a
          via's centre, a pad's inside at half the bridge's width), width min(0.20, the items') and 0.127 at least.
          Nothing moves.
  GAP     (a clear gap of 0.127 mm at least) for a loop short-cut on a net of sim/pair_skew.py's PAIRS or of netclass DIFF
          or RF (impedance-controlled: a loop there is opened, never made solid): tune's length
          model (pair_skew's walker, extract_rf.NetGraph) never joins a narrow graze, so the line it tuned is the loop.
          The via, or the touching track (with the ends it shares), moves straight off (another net's track short of
          clearance by 10 um or less is pushed off with it); of the candidates that clear the other nets the one
          changing pair_skew's path least is taken, and what it changes there is put back by moving the nearest U-turn
          top of the net (a track whose two neighbours turn the same way) out or in, so pair_skew's reading stays put.
          (pair_skew's walker takes a via's entry track whose far end reaches the via's copper as the via itself, so a
          via move changes the copper by more than pair_skew sees: both are logged.)
  zone fills are not moved: a spot on a fill is reported (a zone setting or the fill's neighbours, not a track).
Each fix is checked against other nets' tracks, vias and pads (netclass clearance) before it is made; then KiCad's DRC
(refilled) judges: a fix near any new violation, or that grows the unconnected count, is taken back and the DRC run
again (up to 3 rounds).  The zones are refilled before OUT is written.  Exit 0 done, 1 a spot left (listed), 2 KiCad's
unconnected count grew (OUT not written)."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
M = HERE                         # the tree: the first folder up holding gen/ and sim/ (tools/rc3/ once installed)
while M != "/" and not (os.path.isdir(os.path.join(M, "gen")) and os.path.isdir(os.path.join(M, "sim"))):
    M = os.path.dirname(M)
sys.path[:0] = [HERE, M + "/tools"]
import pcbnew                    # noqa: E402
import neck_lib as NL            # noqa: E402

F, T, V = NL.F, NL.T, NL.V
HELD = []                        # removed items held for the run (clean_drc.py's note: never freed)


def tuned_nets():
    """the leg nets of sim/pair_skew.py's PAIRS (read as text: KiCad's Python has no numpy for its imports)"""
    src = open(os.path.join(M, "sim", "pair_skew.py")).read()
    s = src[src.index("PAIRS = ["):src.index("ECP5_PAIRS = [")]
    return set(re.findall(r'\(\s*"([^"]+)",\s*"[^"]+",\s*\[', s))


def kicad_drc(board_path, min_conn=None):
    import kienv
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(board_path))) as t:
        base = os.path.splitext(board_path)[0]
        for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
            if os.path.exists(base + ext):
                shutil.copy(base + ext, os.path.join(t, "b" + ext))
        if min_conn is not None:
            pj = os.path.join(t, "b.kicad_pro")
            d = json.load(open(pj))
            d["board"]["design_settings"]["rules"]["min_connection"] = min_conn
            json.dump(d, open(pj, "w"), indent=2)
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, os.path.join(t, "b.kicad_pcb")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.load(open(j))


def vkey(v):
    return (v["type"], tuple(sorted(i["uuid"] for i in v["items"])))


def actual(v):
    m = re.search(r"actual ([0-9.]+) mm", v["description"])
    return float(m.group(1)) if m else None


def vlayer(v):
    m = re.search(r"\(([A-Za-z0-9.]+\.Cu)\)\s*$", v["description"])
    return m.group(1) if m else None


def clear(NB, net, layer, segs, cl):
    """segs [(a, b, r)] of net on layer clear every other net's track, via and pad by cl (mm); else what they hit"""
    bx = (min(min(a[0], c[0]) - r for a, c, r in segs) - 1.0, min(min(a[1], c[1]) - r for a, c, r in segs) - 1.0,
          max(max(a[0], c[0]) + r for a, c, r in segs) + 1.0, max(max(a[1], c[1]) + r for a, c, r in segs) + 1.0)
    for it in NB.items:
        if it.net == net or it.kind == "fill" or layer not in it.layers:
            continue
        if it.box[0] > bx[2] or it.box[2] < bx[0] or it.box[1] > bx[3] or it.box[3] < bx[1]:
            continue
        c2 = max(cl, T(it.obj.GetOwnClearance(layer)))
        for a, c, r in segs:
            if it.kind == "trk":
                d = NL.seg_seg(a, c, it.a, it.b)[0] - it.r - r
            elif it.kind == "via":
                d = NL.sd(it.a, a, c)[0] - it.r - r
            else:
                if NL.item_poly(it, layer).Collide(pcbnew.SEG(V(a), V(c)), F(r + c2)):
                    return "%s (%s)" % (it.name(NB.b), it.net.split("/")[-1])
                continue
            if d < c2 - 1e-4:
                return "%s (%s) %.3f mm" % (it.name(NB.b), it.net.split("/")[-1], d)
    return None


def clear_all(NB, net, layer, segs, cl):
    """[(item, deficit mm)] of every other net's track or via the segs come nearer than its clearance (pads: deficit
    None)"""
    out = []
    bx = (min(min(a[0], c[0]) - r for a, c, r in segs) - 1.0, min(min(a[1], c[1]) - r for a, c, r in segs) - 1.0,
          max(max(a[0], c[0]) + r for a, c, r in segs) + 1.0, max(max(a[1], c[1]) + r for a, c, r in segs) + 1.0)
    for it in NB.items:
        if it.net == net or it.kind == "fill" or layer not in it.layers:
            continue
        if it.box[0] > bx[2] or it.box[2] < bx[0] or it.box[1] > bx[3] or it.box[3] < bx[1]:
            continue
        c2 = max(cl, T(it.obj.GetOwnClearance(layer)))
        worst = None
        for a, c, r in segs:
            if it.kind == "trk":
                d = NL.seg_seg(a, c, it.a, it.b)[0] - it.r - r
            elif it.kind == "via":
                d = NL.sd(it.a, a, c)[0] - it.r - r
            else:
                if NL.item_poly(it, layer).Collide(pcbnew.SEG(V(a), V(c)), F(r + c2)):
                    worst = 9.0
                continue
            if d < c2 - 1e-4:
                worst = max(worst or 0.0, c2 - d)
        if worst is not None:
            out.append((it, worst if it.kind != "pad" else None))
    return out


def push(NB, Q, segs, layer, deficit, cl):
    """another net's track Q moved straight off segs by deficit + 1 um, the ends it shares with it: (moves, its net's
    copper change) or None (a via or pad at its ends, or it then hits something)"""
    (a, c, r) = min(segs, key=lambda s: NL.seg_seg(s[0], s[1], Q.a, Q.b)[0])
    d, pq, ps = NL.seg_seg(Q.a, Q.b, a, c)
    if d < 1e-6:
        return None
    m = deficit + 0.001
    vec = ((pq[0] - ps[0]) / d * m, (pq[1] - ps[1]) / d * m)
    g = moved_geometry(NB, Q, vec)
    if g is None:
        return None
    tr, _ = g
    for it, na, nb in tr:
        if clear_all(NB, Q.net, it.layers[0], [(na, nb, it.r)], T(Q.obj.GetOwnClearance(layer))):
            return None
    return tr, sum(math.dist(na, nb) - it.length for it, na, nb in tr)


def width_of(it):
    if it.kind in ("trk", "via"):
        return 2 * it.r
    try:
        s = it.obj.GetSize(it.layers[0])
        return min(T(s.x), T(s.y))
    except Exception:                            # noqa: BLE001
        return 0.2


def deep_point(it, p, layer, w):
    """the point of item it nearest p with copper w/2 all round it"""
    if it.kind == "trk":
        d, u = NL.sd(p, it.a, it.b)
        return (it.a[0] + u * (it.b[0] - it.a[0]), it.a[1] + u * (it.b[1] - it.a[1]))
    if it.kind == "via":
        return it.a
    P = pcbnew.SHAPE_POLY_SET(NL.item_poly(it, layer))
    if it.kind == "fill":
        P.Unfracture()                           # (fills are stored fractured: a slit would open into a channel)
    P.Inflate(-F(w / 2 + 0.005), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.002))
    if P.OutlineCount() == 0:
        return it.a
    if P.Contains(V(p)):
        return p
    es = NL._edges(P, (-1e9, -1e9, 1e9, 1e9))
    best = min(((NL.sd(p, a, c), a, c) for a, c in es), key=lambda r: r[0][0])
    (d, u), a, c = best
    return (a[0] + u * (c[0] - a[0]), a[1] + u * (c[1] - a[1]))


# ---- zone fills: nothing of the zone moves; a track of the net makes the copper solid
def fill_fix(b, NB, net, L, mid, X, Y, cl):
    """a via or pad that reaches a fill through a neck: BRIDGE from deep in it to deep in the fill's body beyond the
    neck; a crack or pinch inside one fill: PATCH, a 0.15 mm track inside the fill laid over it along the fill's edge.
    (track, how, points) or the reason none fits"""
    F_ = X if X.kind == "fill" else Y
    O = Y if F_ is X else X
    if O.kind != "fill" and O is not F_:
        bw = max(NL.MIN_NECK, min(0.20, width_of(O)))
        p = deep_point(O, mid, L, bw)
        c = O.a if O.kind != "trk" else p
        dc = math.dist(c, mid)
        u = ((mid[0] - c[0]) / dc, (mid[1] - c[1]) / dc) if dc > 1e-6 else (0.0, 0.0)
        tries = []
        for far in (0.15, 0.25, 0.35, 0.5):
            q = deep_point(F_, (mid[0] + u[0] * far, mid[1] + u[1] * far), L, bw + 0.02)
            if math.dist(p, q) > 1.2 or math.dist(q, mid) > 0.8:
                continue
            bad = clear(NB, net, L, [(p, q, bw / 2)], cl)
            if not bad:
                return _track(b, O, L, p, q, bw), "BRIDGE into the fill (%.3f,%.3f)-(%.3f,%.3f) w%.3f" % (
                    p[0], p[1], q[0], q[1], bw), [p, q, mid]
            tries.append(bad)
        return "no bridge into the fill clears: " + (tries[0] if tries else "no fill body near")
    # a crack in the fill (or between two fills): a patch along its edge
    w = 0.15
    c = deep_point(F_, mid, L, 2 * (w / 2 - 0.004) - 0.010)    # deflated by w/2 - 4 um: the patch overhangs the edge 4 um
    dc = math.dist(c, mid)
    if dc < 1e-6:
        return "the spot is inside the fill"
    n = ((c[0] - mid[0]) / dc, (c[1] - mid[1]) / dc)
    t = (-n[1], n[0])
    for half in (0.10, 0.07, 0.05):
        p = (c[0] - t[0] * half, c[1] - t[1] * half)
        q = (c[0] + t[0] * half, c[1] + t[1] * half)
        bad = clear(NB, net, L, [(p, q, w / 2)], cl)
        if not bad:
            return _track(b, F_, L, p, q, w), "PATCH over the crack (%.3f,%.3f)-(%.3f,%.3f) w%.3f" % (
                p[0], p[1], q[0], q[1], w), [p, q, mid]
    return "no patch clears: " + bad


def _track(b, it, L, p, q, w):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(p))
    t.SetEnd(V(q))
    t.SetWidth(F(w))
    t.SetLayer(L)
    t.SetNet(it.obj.GetNet() if it.kind != "fill" else it.obj.GetNet())
    b.Add(t)
    return t


# ---- GAP: moves
def moved_geometry(NB, X, vec):
    """[(track item, new a, new b)] and (via item, new centre) or None for a move of X by vec; None if an end would
    leave a via or a pad"""
    its = NB.by_net[X.net]
    near = lambda p, q: math.dist(p, q) < 0.001   # noqa: E731
    sh = lambda p: (p[0] + vec[0], p[1] + vec[1])  # noqa: E731
    tr = []
    if X.kind == "via":
        for it in its:
            if it.kind == "trk":
                na = sh(it.a) if near(it.a, X.a) else it.a
                nb = sh(it.b) if near(it.b, X.a) else it.b
                if na != it.a or nb != it.b:
                    tr.append((it, na, nb))
        return tr, (X, sh(X.a))
    ends = (X.a, X.b)
    for it in its:
        if it is X:
            continue
        for e in ends:
            if (it.kind == "via" and near(it.a, e)) or (it.kind == "pad" and it.obj.HitTest(V(e))):
                return None
    tr.append((X, sh(X.a), sh(X.b)))
    for it in its:
        if it.kind == "trk" and it is not X:
            na = sh(it.a) if any(near(it.a, e) for e in ends) else it.a
            nb = sh(it.b) if any(near(it.b, e) for e in ends) else it.b
            if na != it.a or nb != it.b:
                tr.append((it, na, nb))
    return tr, None


def gap_moves(X, Y, layer):
    """[(item to move, vector)]: X or Y straight off the other by what a 0.128 mm gap needs"""
    out = []
    for A, B in ((X, Y), (Y, X)):
        if A.kind not in ("via", "trk") or B.kind not in ("via", "trk"):
            continue
        if A.kind == "via" and B.kind == "via":
            pa, pb = A.a, B.a
        elif A.kind == "via":
            pa = A.a
            d, u = NL.sd(pa, B.a, B.b)
            pb = (B.a[0] + u * (B.b[0] - B.a[0]), B.a[1] + u * (B.b[1] - B.a[1]))
        elif B.kind == "via":
            pb = B.a
            d, u = NL.sd(pb, A.a, A.b)
            pa = (A.a[0] + u * (A.b[0] - A.a[0]), A.a[1] + u * (A.b[1] - A.a[1]))
        else:
            d, pa, pb = NL.seg_seg(A.a, A.b, B.a, B.b)
        dc = math.dist(pa, pb)
        if dc < 1e-6:
            continue
        need = NL.MIN_NECK + 0.001 - (dc - A.r - B.r)
        need = math.ceil(need / 0.001) * 0.001
        out.append((A, ((pa[0] - pb[0]) / dc * need, (pa[1] - pb[1]) / dc * need)))
    return out


def stub_shorted(NB, it, new, via):
    """pair_skew's walker (extract_rf.NetGraph) takes a track end whose copper reaches a via's copper as the via itself
    (a "short"): a via's entry track whose far end lies within the via's radius plus its half width is not in its path.
    True when that holds for track it before and after the move (new: its new ends; via: (via item, new centre))"""
    if it.kind != "trk":
        return False
    for V_ in [x for x in NB.by_net[it.net] if x.kind == "via"]:
        c0 = V_.a
        c1 = via[1] if via is not None and via[0] is V_ else V_.a
        lim = V_.r + it.r
        for (a, b_), c in (((it.a, it.b), c0), (new, c1)):
            if math.dist(a, c) < 0.001:
                far = b_
            elif math.dist(b_, c) < 0.001:
                far = a
            else:
                break
            if math.dist(far, c) > lim:
                break
        else:
            return True
    return False


def uturn_fix(NB, net, near_p, dl, cl, skip, pushed=()):
    """put dl mm of copper back on net: a U-turn top (a track whose two neighbours share its ends and turn the same way,
    no via or pad at its ends) within 3 mm moved out (or in); [(track, a, b)] or None"""
    its = NB.by_net[net]
    trs = [it for it in its if it.kind == "trk"]
    near = lambda p, q: math.dist(p, q) < 0.001   # noqa: E731
    cands = []
    for S in trs:
        if S in skip or min(math.dist(S.a, near_p), math.dist(S.b, near_p)) > 3.0:
            continue
        n1 = [t for t in trs if t is not S and (near(t.a, S.a) or near(t.b, S.a))]
        n2 = [t for t in trs if t is not S and (near(t.a, S.b) or near(t.b, S.b))]
        if len(n1) != 1 or len(n2) != 1 or n1[0] is n2[0] or n1[0] in skip or n2[0] in skip:
            continue
        if any((it.kind == "via" and (near(it.a, S.a) or near(it.a, S.b))) or
               (it.kind == "pad" and (it.obj.HitTest(V(S.a)) or it.obj.HitTest(V(S.b)))) for it in its):
            continue
        N1, N2 = n1[0], n2[0]
        f1 = N1.b if near(N1.a, S.a) else N1.a
        f2 = N2.b if near(N2.a, S.b) else N2.a
        dx, dy = S.b[0] - S.a[0], S.b[1] - S.a[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        nx, ny = -dy / L, dx / L
        s1 = (f1[0] - S.a[0]) * nx + (f1[1] - S.a[1]) * ny
        s2 = (f2[0] - S.b[0]) * nx + (f2[1] - S.b[1]) * ny
        if s1 * s2 <= 0:
            continue                             # not a U-turn
        out = (-nx, -ny) if s1 > 0 else (nx, ny)   # away from the far ends

        def lens(dlt):
            a = (S.a[0] + out[0] * dlt, S.a[1] + out[1] * dlt)
            c = (S.b[0] + out[0] * dlt, S.b[1] + out[1] * dlt)
            return math.dist(f1, a) + math.dist(f2, c) - N1.length - N2.length, a, c
        lo, hi = -0.25, 0.6
        if not (lens(lo)[0] <= dl <= lens(hi)[0]):
            continue
        for _ in range(60):
            mid = (lo + hi) / 2
            if lens(mid)[0] < dl:
                lo = mid
            else:
                hi = mid
        g, a, c = lens((lo + hi) / 2)
        na1 = (a if near(N1.a, S.a) else N1.a, a if near(N1.b, S.a) else N1.b)
        na2 = (c if near(N2.a, S.b) else N2.a, c if near(N2.b, S.b) else N2.b)
        moves = [(S, a, c), (N1, na1[0], na1[1]), (N2, na2[0], na2[1])]
        bad = None
        for it, p, q in moves:
            bad = bad or clear(NB, net, it.layers[0], [(p, q, it.r)], cl)
        cands.append((bad is not None, abs((lo + hi) / 2), moves, bad, S))
    cands.sort(key=lambda r: (r[0], r[1]))
    for c in cands:
        print("     U-turn %s by %.3f: %s" % (c[4].name(NB.b), c[1], c[3] or "clear"), flush=True)
    return cands[0] if cands else None


def apply_tracks(moves, via=None):
    undo = []
    for it, na, nb in moves:
        undo.append(("trk", it.obj, it.obj.GetStart(), it.obj.GetEnd()))
        it.obj.SetStart(V(na))
        it.obj.SetEnd(V(nb))
    if via is not None:
        undo.append(("via", via[0].obj, via[0].obj.GetPosition(), None))
        via[0].obj.SetPosition(V(via[1]))
    return ("move", undo)


def undo_fix(b, fx):
    if fx[0] == "bridge":
        b.Remove(fx[1])
        HELD.append(fx[1])
    else:
        for kind, o, p, q in reversed(fx[1]):
            if kind == "trk":
                o.SetStart(p)
                o.SetEnd(q)
            else:
                o.SetPosition(p)


def main(a):
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    drc_on = "--no-drc" not in a
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(os.path.splitext(src)[0] + ext):
            shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir) and os.path.abspath(cdir) != os.path.abspath(os.path.join(os.path.dirname(dst), "checks")):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    tuned = tuned_nets()
    b = pcbnew.LoadBoard(src)
    for name, ni in b.GetNetsByName().items():      # and every impedance-controlled net: its loops are opened, not made
        try:                                        # solid (a series part's far net is not in PAIRS' leg names)
            nc = ni.GetNetClassName()
        except AttributeError:
            nc = ni.GetNetClass().GetName()
        if any(c in str(nc).split(",") for c in ("DIFF", "RF")):
            tuned.add(str(name).split("/")[-1])
    d0 = kicad_drc(src, NL.MIN_NECK) if drc_on else {"violations": [], "unconnected_items": []}
    u0 = len(d0.get("unconnected_items", []))
    cw0 = [v for v in d0["violations"] if v["type"] == "connection_width"]
    print("fix_necks: %s: KiCad (min_connection %.3f): %d connection_width item(s), %d unconnected, %d other violation(s)"
          % (src, NL.MIN_NECK, len(cw0), u0, len(d0["violations"]) - len(cw0)), flush=True)
    NB = NL.Board(b)
    obj_net, by_uuid = {}, {}
    for it in NB.items:
        obj_net[it.obj.m_Uuid.AsString()] = it.net
        if it.kind != "fill":
            by_uuid[it.obj.m_Uuid.AsString()] = it
    for z in b.Zones():
        obj_net[z.m_Uuid.AsString()] = z.GetNetname()
    spots_c = {}

    def spots(net, L):
        if (net, L) not in spots_c:
            spots_c[(net, L)] = NL.union_spots(b, net, L, sep=0.0005)   # every vertex pair: KiCad lists some twice
        return spots_c[(net, L)]
    targets = []                                 # (net, layer, width, mid, X, Y, why)
    for v in cw0:
        net = next((obj_net[i["uuid"]] for i in v["items"] if i["uuid"] in obj_net), None)
        ln, w = vlayer(v), actual(v)
        if net is None or ln is None or w is None:
            targets.append((None, None, w, None, None, None, "KiCad, unlocated: " + v["description"][:100]))
            continue
        L = b.GetLayerID(ln)
        near_it = [by_uuid[i["uuid"]] for i in v["items"] if i["uuid"] in by_uuid]
        sp = [s for s in spots(net, L) if not near_it or any(
            it.box[0] - 0.3 <= s[1][0] <= it.box[2] + 0.3 and it.box[1] - 0.3 <= s[1][1] <= it.box[3] + 0.3 for it in near_it)]
        sp = sorted(sp, key=lambda s: abs(s[0] - w))
        if near_it and sp and abs(sp[0][0] - w) > 0.002:
            # KiCad measures vertex to vertex, this measure vertex to edge: where its vertices fall the other way (s501's
            # U811.5: KiCad 0.1145, this 0.0833 at the same place) take the narrowest spot by the items it names
            sp = sorted((s for s in sp if s[0] <= w + 0.002), key=lambda s: s[0]) or sp
        if not sp or (abs(sp[0][0] - w) > 0.002 and not (near_it and sp[0][0] <= w + 0.002)):
            targets.append((net, L, w, None, None, None, "KiCad %.4f mm, not found by the measure" % w))
            continue
        d, mid, u, vv = sp[0]
        if any(t[3] is not None and t[0] == net and t[1] == L and math.dist(t[3], mid) < 0.05 for t in targets):
            print("   KiCad %.4f mm on %s %s at (%.3f,%.3f): the same spot as one before" % (w, net.split("/")[-1],
                                                                                         ln, mid[0], mid[1]))
            continue
        X, Y = NL.spot_items(NB, net, L, u, vv)
        targets.append((net, L, d, mid, X, Y, "KiCad %.4f mm" % w))
    NBn, rows = NL.scan(b)
    for n, j, vd, f in rows:
        if not vd or j.A.kind == "fill" or j.B.kind == "fill":
            continue
        p = ((j.ca[0] + j.cb[0]) / 2, (j.ca[1] + j.cb[1]) / 2)
        sp = [s for s in spots(n, j.layer) if math.dist(s[1], p) < 0.4]
        if not sp or any(t[3] is not None and t[0] == n and t[1] == j.layer and math.dist(t[3], sp[0][1]) < 0.05
                         for t in targets):
            continue
        d, mid, u, vv = sp[0]
        X, Y = NL.spot_items(NB, n, j.layer, u, vv)
        targets.append((n, j.layer, d, mid, X, Y, "gate %s" % vd))
    print("fix_necks: %d spot(s) to fix (KiCad's items and the gate's load-bearing ones its measure confirms)" % len(targets),
          flush=True)
    fixes, left = [], []
    for net, L, w, mid, X, Y, why in targets:
        if mid is None:
            left.append("UNLOCATED %s" % why)
            continue
        sn = net.split("/")[-1]
        desc = "%s %s %.4f mm at (%.3f,%.3f) [%s]: %s / %s" % (sn, b.GetLayerName(L), w, mid[0], mid[1], why,
                                                              X.name(b) if X else "?", Y.name(b) if Y else "?")
        if X is None or Y is None:
            left.append("UNLOCATED " + desc)
            continue
        cl = max(T(x.obj.GetOwnClearance(L)) for x in (X, Y))
        if X.kind == "fill" or Y.kind == "fill":
            fx = fill_fix(b, NB, net, L, mid, X, Y, cl)
            if isinstance(fx, str):
                left.append("FILL? " + desc + "  (" + fx + ")")
            else:
                fixes.append((("bridge", fx[0]), desc, fx[1], fx[2]))
            continue
        geo = NL.geodesic(NB, net, X, Y, mid)
        if sn in tuned and geo is not None and geo > NL.LOOP_MM:
            best = None
            for Z, vec in gap_moves(X, Y, L):
                g = moved_geometry(NB, Z, vec)
                if g is None:
                    continue
                tr, via = g
                hits = []
                for it, na, nb in tr:
                    hits += [(h, dd, it.layers[0], [(na, nb, it.r)]) for h, dd in clear_all(NB, net, it.layers[0], [(na, nb, it.r)], cl)]
                if via is not None:
                    for LL in via[0].layers:
                        hits += [(h, dd, LL, [(via[1], via[1], via[0].r)]) for h, dd in clear_all(NB, net, LL, [(via[1], via[1], via[0].r)], cl)]
                dl = sum(math.dist(na, nb) - it.length for it, na, nb in tr)
                dlv = sum(math.dist(na, nb) - it.length for it, na, nb in tr if not stub_shorted(NB, it, (na, nb), via))
                pushed, bad = [], None
                for h, dd, LL, sg in hits:
                    if any(h is p[0] for p in pushed):
                        continue
                    pr = push(NB, h, sg, LL, dd, cl) if (h.kind == "trk" and dd is not None and dd <= 0.010) else None
                    if pr is None or abs(pr[1]) > 0.02:
                        bad = "%s (%s) short by %s" % (h.name(b), h.net.split("/")[-1], "%.3f mm" % dd if dd else "a pad")
                        break
                    pushed.append((h, pr))
                if bad:
                    print("   gap move %s by (%.3f,%.3f): %s" % (Z.name(b), vec[0], vec[1], bad), flush=True)
                    continue
                for h, pr in pushed:
                    print("   gap move %s by (%.3f,%.3f): %s pushed off, its net's copper %+.4f mm" % (
                        Z.name(b), vec[0], vec[1], h.name(b), pr[1]), flush=True)
                    tr = tr + pr[0]
                comp = None
                want = -dlv                              # tune's model (pair_skew's walker) kept: what tune matched in
                if abs(want) > 0.02:
                    comp = uturn_fix(NB, net, mid, want, cl, [it for it, _, _ in tr], pushed=[it for it, _, _ in tr if it.net != net])
                    if comp is None or comp[0]:
                        print("   gap move %s by (%.3f,%.3f): copper %+.3f mm and no U-turn takes it back (%s)" % (
                            Z.name(b), vec[0], vec[1], dl, comp[3] if comp else "none near"), flush=True)
                        continue
                cost = 10 * abs(dlv) + abs(dl) + (comp[1] if comp else 0)
                if best is None or cost < best[0]:
                    best = (cost, Z, vec, tr, via, (dl, dlv), comp)
            if best is None:
                left.append("GAP?  " + desc + "  (geodesic %.2f mm; no move clears the other nets)" % geo)
                continue
            cost, Z, vec, tr, via, dl, comp = best
            moves = tr + (comp[2] if comp else [])
            fx = apply_tracks(moves, via)
            dl, dlv = dl
            how = "GAP: %s moved (%.3f,%.3f): copper %+.3f mm, pair_skew's path %+.3f mm" % (Z.name(b), vec[0], vec[1], dl, dlv)
            if comp:
                S = comp[4]
                dc = sum(math.dist(p, q) - it.length for it, p, q in comp[2])
                how += "; U-turn top %s moved %.3f mm (%+.3f): copper %+.4f mm, pair_skew's path %+.4f mm" % (
                    S.name(b), comp[1], dc, dl + dc, dlv + dc)
            fixes.append((fx, desc, how, [p for it, p, q in moves] + [q for it, p, q in moves]))
            continue
        bw = max(NL.MIN_NECK, min(0.20, width_of(X), width_of(Y)))
        p = deep_point(X, mid, L, bw)
        q = deep_point(Y, mid, L, bw)
        bad = clear(NB, net, L, [(p, q, bw / 2)], cl)
        if bad:
            left.append("BRIDGE? " + desc + "  (%s)" % bad)
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(p))
        t.SetEnd(V(q))
        t.SetWidth(F(bw))
        t.SetLayer(L)
        t.SetNet(X.obj.GetNet())
        b.Add(t)
        fixes.append((("bridge", t), desc, "BRIDGE (%.3f,%.3f)-(%.3f,%.3f) w%.3f%s" % (
            p[0], p[1], q[0], q[1], bw, "" if geo is None or geo <= NL.LOOP_MM else " (a loop of %.2f mm made solid)" % geo),
            [p, q]))
    print("fix_necks: %d fix(es) made, %d spot(s) left" % (len(fixes), len(left)), flush=True)

    def save(path):
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(path, b)
    save(dst)
    for rnd in range(1, 4 if drc_on else 1):
        d1 = kicad_drc(dst, NL.MIN_NECK)
        u1 = len(d1.get("unconnected_items", []))
        old = {vkey(v) for v in d0["violations"]}
        new = [v for v in d1["violations"] if v["type"] != "connection_width" and vkey(v) not in old]
        cw1 = [v for v in d1["violations"] if v["type"] == "connection_width"]
        print("fix_necks: DRC round %d: connection_width %d -> %d, unconnected %d -> %d, %d new violation(s)" % (
            rnd, len(cw0), len(cw1), u0, u1, len(new)), flush=True)
        if not new and u1 <= u0:
            break
        pts = [(i["pos"]["x"], i["pos"]["y"]) for v in new for i in v["items"]]
        back = [k for k, f in enumerate(fixes) if any(math.dist(p, q) < 1.5 for p in pts for q in f[3])] if pts else \
            list(range(len(fixes)))
        for v in new:
            print("   new: %s %s" % (v["type"], " / ".join(i["description"][:50] + " @(%.2f,%.2f)" % (
                i["pos"]["x"], i["pos"]["y"]) for i in v["items"])), flush=True)
        for k in sorted(back, reverse=True):
            undo_fix(b, fixes[k][0])
            left.append("UNDONE " + fixes[k][1] + "  (" + fixes[k][2] + ": KiCad's DRC)")
            del fixes[k]
        save(dst)
    for _, desc, how, _ in fixes:
        print("  FIXED %s  ->  %s" % (desc, how))
    for s in left:
        print("  LEFT  %s" % s)
    if drc_on:
        d2 = kicad_drc(dst, NL.MIN_NECK)
        u2 = len(d2.get("unconnected_items", []))
        cw2 = [v for v in d2["violations"] if v["type"] == "connection_width"]
        print("fix_necks: %d fixed; KiCad on OUT: connection_width %d -> %d, unconnected %d -> %d, violations %d -> %d" % (
            len(fixes), len(cw0), len(cw2), u0, u2, len(d0["violations"]), len(d2["violations"])))
        for v in cw2:
            print("  KiCad left: %s  %s" % (" / ".join(i["description"][:50] + " @(%.2f,%.2f)" % (
                i["pos"]["x"], i["pos"]["y"]) for i in v["items"]), v["description"].split("actual ")[-1].split(")")[0]))
        if u2 > u0:
            os.remove(dst)
            print("fix_necks: KiCad's unconnected count grew: OUT not written")
            return 2
        if cw2:
            return 1
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
