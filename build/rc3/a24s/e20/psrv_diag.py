# psrv_diag.py (Task 2, ECP5 layout agent 25, 2026-12-19): a "patch" file for routes._pair_server's requests (exec'd in
# gen/routes.py's namespace after gen/pairs.py's reload; nothing in the tree changes).  It re-defines pairs._centreline
# from the tree's own source with one line added after the start loop: when no start state was pushed (the "0 steps"
# case) _a25_diag(locals()) reports why, for the pairs named in A25_DIAG (short P names, comma separated; empty: all).
#   - the start counters (why0: wrong side, no fan-out, no run, unreached, pushed), the end cells, the field's reach;
#   - a flood from the start states (the field's own moves: 8 directions, no corner cutting, a layer change where
#     pv_ok) with all the field's walls, then with each kind of wall lifted: 1 the search box's edge, 2 other copper (the
#     pair class grid), 4 the centre keep-outs (centre_keep: grown keeps, bridges), 8 other nets' pours, 16 the In2 rule
#     (in2_keep, strict tries), 32 the layer-change rule (pv_ok); per variant: cells reached and whether an end-B centre
#     cell is reached;
#   - the walls on the start component's edge by kind, and for the copper walls the nets whose pair-class stamps make
#     them (cells each), then per net whether lifting that net's copper alone joins the ends.
import os as _os, re as _re, collections as _co
import pairs as _PRD

_A25_SEEN = _co.Counter()


def _a25_diag(v):
    import time as _t
    t0 = _t.time()
    want = [x for x in _os.environ.get("A25_DIAG", "").split(",") if x]
    eA, eB = v["eA"], v["eB"]
    name = eA.get("name", "?")
    if want and name not in want:
        return
    key_ = (name, bool(v["extra"]), v["lam"])
    if not v["need_rv"] or _A25_SEEN[key_]:
        return                                    # (once per pair, rule and polarity: the first, grow 0 / margin 8)
    _A25_SEEN[key_] += 1
    R, g = v["R"], v["g"]
    use, blk, togo, inbox = v["use"], v["blk"], v["togo"], v["inbox"]
    kd, pg, extra = v["kd"], v["pg"], (v["extra"] or {})
    zone, diag, dk, li = g.zone, v["diag"], v["dk"], v["li"]
    pv_ok, INFF, lam, run, fan = v["pv_ok"], v["INFF"], v["lam"], v["run"], v["fan"]
    i0, j0, i1, j1 = v["bbox"]
    nx = g.nx
    P = lambda k: g.pos(k)
    pr = lambda m: print("      A25DIAG %s lam %+d: %s" % (name, lam, m), flush=True)
    pr("why0 (wrong side, no fan-out, no run, unreached, pushed) = %s; start cells %d, goal cells %d; box (%.2f, %.2f)-"
       "(%.2f, %.2f); layers %s; need_rv %s; In2 rule %s" % (
           v["why0"], len(eA["cells"]), len(eB["cells"]), *P(j0 * nx + i0), *P(j1 * nx + i1), use, v["need_rv"],
           bool(extra)))
    ab_ = (eB["m"][0] - eA["m"][0], eB["m"][1] - eA["m"][1])
    la_, lb_ = _PRD._side(ab_, eA["s"]), _PRD._side(ab_, eB["s"])
    pr("ends: A centre (%.2f, %.2f) s_A (P-N) (%+.2f, %+.2f); B centre (%.2f, %.2f) s_B (%+.2f, %+.2f); P's side of A->B "
       "at A %+d, at B %+d (%s); start directions on side %+d: %s" % (
           eA["m"][0], eA["m"][1], eA["s"][0], eA["s"][1], eB["m"][0], eB["m"][1], eB["s"][0], eB["s"][1], la_, lb_,
           "TWISTED: P/N swap between the ends" if (la_ and lb_ and la_ != lb_) else "not twisted", lam,
           " ".join(str(_PRD.DIRS[d]) for d in range(8) if _PRD._side(_PRD.DIRS[d], eA["s"]) == lam)))
    reach = sum(1 for L in use for j in range(j0, j1 + 1) for k in range(j * nx + i0, j * nx + i1 + 1)
                if togo[L][k] < INFF)
    pr("field (from end B) reaches %d cells in the box; edge count %d" % (reach, v["edge"][0]))
    # the start states the A* would push if h were finite (side, fan, run all pass)
    starts = set()
    for (L, k) in eA["cells"]:
        if L not in li:
            continue
        for d in range(8):
            if _PRD._side(_PRD.DIRS[d], eA["s"]) != lam or fan(eA, L, k, d) is None:
                continue
            k2, _ = run(L, k, d, _PRD.START_RUN)
            if k2 >= 0:
                starts.add((L, k2))
    goalset = set(eB["cells"])
    pr("start states after the start run: %d (cells %s)" % (len(starts), " ".join(
        "L%d(%.2f,%.2f)" % (L, *P(k)) for (L, k) in sorted(starts)[:6])))
    if not starts:
        # which of the start cells' runs failed, and on what
        hist = _co.Counter()
        for (L, k) in list(eA["cells"])[:400]:
            for d in range(8):
                if _PRD._side(_PRD.DIRS[d], eA["s"]) != lam or fan(eA, L, k, d) is None:
                    continue
                kk = k
                for _ in range(_PRD.START_RUN):
                    kk += dk[d]
                    c = _a25_cause(L, kk, inbox, pg, kd, zone, extra)
                    if c:
                        hist[c] += 1
                        break
        pr("start runs stopped by (wall bits: 1 box, 2 copper, 4 keep, 8 pour, 16 In2): %s" % dict(hist))
        return

    def cause_(L, k):
        return _a25_cause(L, k, inbox, pg, kd, zone, extra)

    def flood(ign, lift_cells=None):
        seen = set(starts)
        st = list(starts)
        hitB = None
        while st:
            L, k = st.pop()
            if (L, k) in goalset:
                return seen, (L, k)               # (stops at the first end-B cell)
            for d in range(8):
                kk = k + dk[d]
                if (L, kk) in seen:
                    continue
                c = cause_(L, kk) & ~ign
                if c and lift_cells is not None and (L, kk) in lift_cells and c == 2:
                    c = 0
                if c:
                    continue
                dd = diag[d]
                if dd:
                    ok = True
                    for kc in (k + dd[0], k + dd[1]):
                        cc = cause_(L, kc) & ~ign
                        if cc and lift_cells is not None and (L, kc) in lift_cells and cc == 2:
                            cc = 0
                        if cc:
                            ok = False
                    if not ok:
                        continue
                seen.add((L, kk))
                st.append((L, kk))
            if ign & 32 or pv_ok(k):
                for LL in use:
                    if LL != L and (LL, k) not in seen:
                        c = cause_(LL, k) & ~ign
                        if c and lift_cells is not None and (LL, k) in lift_cells and c == 2:
                            c = 0
                        if not c:
                            seen.add((LL, k))
                            st.append((LL, k))
        return seen, hitB
    seen0, hit0 = flood(0)
    xs = [P(k)[0] for (_, k) in seen0]
    ys = [P(k)[1] for (_, k) in seen0]
    pr("flood with every wall: %d cells (layers %s), x %.2f..%.2f y %.2f..%.2f, end B %s" % (
        len(seen0), sorted(_co.Counter(L for L, _ in seen0).items()), min(xs), max(xs), min(ys), max(ys),
        "REACHED at L%d (%.2f, %.2f)" % (hit0[0], *P(hit0[1])) if hit0 else "not reached"))
    edge = _co.Counter()
    edge_cells = []
    for (L, k) in seen0:
        for d in range(8):
            kk = k + dk[d]
            if (L, kk) in seen0:
                continue
            c = cause_(L, kk)
            if c:
                edge[c] += 1
                if c & 2:
                    edge_cells.append((L, kk))
    pr("walls on the start component's edge (bits 1 box, 2 copper, 4 keep, 8 pour, 16 In2): %s" % (
        sorted(edge.items(), key=lambda t: -t[1])))
    for ign, nm in ((1, "box"), (2, "copper"), (4, "keep-outs"), (8, "pours"), (16, "In2 rule"), (32, "via rule"),
                    (2 | 4, "copper+keep"), (2 | 16, "copper+In2"), (4 | 16, "keep+In2"), (2 | 4 | 16, "copper+keep+In2"),
                    (2 | 32, "copper+via"), (63, "all")):
        if ign == 16 and not extra:
            continue
        s, hb = flood(ign)
        pr("lift %-16s: %7d cells, end B %s" % (nm, len(s), "REACHED at L%d (%.2f, %.2f)" % (hb[0], *P(hb[1]))
                                                       if hb else "not reached"))
    # the copper walls: whose stamps (pair class) cover the edge cells
    ecL = _co.defaultdict(set)
    for (L_, k_) in edge_cells:
        ecL[L_].add(k_)
    own = _co.defaultdict(set)
    what = _co.defaultdict(_co.Counter)
    cls = _PRD.PAIR_CLS
    nets_pn = set()
    for it in R.items:
        if not it.stamp or it.what == "dead":
            continue
        for L in use:
            cs = it.stamp.get((L, cls))
            if not cs:
                continue
            hit = ecL[L].intersection(cs) if L in ecL else None
            if hit:
                own[it.net] |= {(L, k) for k in hit}
                what[it.net][("routed " if it.routed else "") + str(it.what)] += 1
    rows = sorted(own.items(), key=lambda t: -len(t[1]))
    pr("copper walls on the edge by net (edge cells, item kinds): %s" % "; ".join(
        "%s%s %d %s at %s" % (n.split("/")[-1], " (THE PAIR'S OWN)" if n in (v["eA"].get("_P"), ) else "", len(c),
                              dict(what[n]), " ".join("L%d(%.2f,%.2f)" % (L_, *P(k_)) for (L_, k_) in sorted(c)[:3]))
        for n, c in rows[:14]))
    unk = set(edge_cells) - set().union(*own.values()) if own else set(edge_cells)
    pr("copper wall cells on the edge with no item's stamp: %d %s" % (len(unk), " ".join(
        "L%d(%.2f,%.2f)" % (L_, *P(k_)) for (L_, k_) in sorted(unk)[:4])))
    # per net: lift that net's whole pair-class stamp in the box
    for n, _c in rows[:10]:
        cells = set()
        for it in R.items:
            if it.net != n or not it.stamp or it.what == "dead":
                continue
            for L in use:
                cells |= {(L, k) for k in it.stamp.get((L, cls), ())}
        s, hb = flood(0, lift_cells=cells)
        pr("lift %s's copper alone: %d cells, end B %s" % (
            n.split("/")[-1], len(s), "REACHED at L%d (%.2f, %.2f)" % (hb[0], *P(hb[1])) if hb else "not reached"))
        if hb and _os.environ.get("A25_ITEMS", "1") == "1":
            # which one item of that net opens the way alone (the items whose stamps touch the edge)
            ones = []
            for i_, it in enumerate(R.items):
                if it.net != n or not it.stamp or it.what == "dead":
                    continue
                c1 = set()
                for L in use:
                    c1 |= {(L, k) for k in it.stamp.get((L, cls), ())}
                if not (c1 & own[n]):
                    continue
                s1, hb1 = flood(0, lift_cells=c1)
                d_ = ("%s %s" % (it.what, "(%.2f, %.2f)" % (it.seg[1], it.seg[2]) if it.seg and it.seg[0] == "via" else
                                 "%s (%.2f, %.2f)-(%.2f, %.2f) w %.2f" % (RR.LAYERS[it.seg[0]], it.seg[1][0], it.seg[1][1],
                                                                          it.seg[2][0], it.seg[2][1], it.seg[3])
                                 if it.seg else "")) + (" routed" if it.routed else "")
                ones.append("%s%s" % (d_, " OPENS ALONE" if hb1 else ""))
            pr("   %s's edge items: %s" % (n.split("/")[-1], "; ".join(ones[:12])))
    pn_ = _A25_PN.get(name, ())
    cells = set()
    for it in R.items:
        if it.net in pn_ and it.stamp and it.what != "dead":
            for L in use:
                cells |= {(L, k) for k in it.stamp.get((L, cls), ())}
    s, hb = flood(0, lift_cells=cells)
    pr("lift the pair's own copper (both legs): %d cells, end B %s" % (
        len(s), "REACHED at L%d (%.2f, %.2f)" % (hb[0], *P(hb[1])) if hb else "not reached"))
    cells = set()
    for it in R.items:
        if it.routed and it.net not in pn_ and it.stamp and it.what != "dead":
            for L in use:
                cells |= {(L, k) for k in it.stamp.get((L, cls), ())}
    s, hb = flood(0, lift_cells=cells)
    pr("lift every router (routed=True) item of other nets: %d cells, end B %s" % (
        len(s), "REACHED at L%d (%.2f, %.2f)" % (hb[0], *P(hb[1])) if hb else "not reached"))
    pr("diag %.1f s" % (_t.time() - t0))


def _a25_cause(L, k, inbox, pg, kd, zone, extra):
    if k < 0 or k >= len(inbox):
        return 64                                 # (off the grid: never lifted)
    c = 0
    if not inbox[k]:
        c |= 1
    if pg[L][k]:
        c |= 2
    if kd[L][k]:
        c |= 4
    if zone[L][k]:
        c |= 8
    xl = extra.get(L)
    if xl is not None and xl[k]:
        c |= 16
    return c


_A25_PN = {}


def _a25_soft_install():
    # A25_SOFT=P,...: those pairs, when the coupled try fails with every search at 0 steps, are tried once more with
    # rip_ok (every other net's router copper a soft wall, GND's never): a test of a soft-wall retry; the result and the
    # nets it would rip are printed, then the pair is ripped again so the pass goes on as before
    import routes as _RS_
    g_ = globals()
    orig = g_["_coupled_one"]
    soft = [x for x in _os.environ.get("A25_SOFT", "").split(",") if x]

    def _coupled_one_a25(R, P_, N_, layers, cost, widths, rip_ok=None):
        _A25_PN[P_.split("/")[-1]] = (P_, N_)
        res = orig(R, P_, N_, layers, cost, widths, rip_ok=rip_ok)
        if res["ok"] or P_.split("/")[-1] not in soft or rip_ok is not None:
            return res
        n0 = len(R.items)
        res2 = orig(R, P_, N_, layers, cost, widths, rip_ok=lambda n: n not in (P_, N_) and n.split("/")[-1] != "GND")
        print("      A25SOFT %s: soft-wall retry %s: %s; would rip: %s" % (
            P_.split("/")[-1], "COUPLED" if res2["ok"] else "not coupled",
            ("centreline %.1f mm, %d via pairs" % (res2["centre"], res2["vias"])) if res2["ok"] else res2["why"][:300],
            " ".join(n.split("/")[-1] for n in res2.get("ripped", [])) or "-"), flush=True)
        if res2["ok"]:
            R.rip(P_)
            R.rip(N_)
        return res
    g_["_coupled_one"] = _coupled_one_a25


def _a25_install():
    src = open(_PRD.__file__).read()
    m = _re.search(r"^def _centreline\(.*?(?=^\S)", src, _re.S | _re.M)
    body = m.group(0)
    anchor = "    found, total, pops = -1, INF, 0\n"
    assert body.count(anchor) == 1
    body = body.replace(anchor, "    if not pq and _a25_diag is not None:\n        _a25_diag(locals())\n" + anchor)
    _PRD.__dict__["_a25_diag"] = _a25_diag
    _PRD.__dict__["_a25_cause"] = _a25_cause
    exec(compile(body, _PRD.__file__, "exec"), _PRD.__dict__)
    print("      A25DIAG installed in pairs._centreline (%s)" % _PRD.__file__, flush=True)


_a25_install()
_a25_soft_install()
