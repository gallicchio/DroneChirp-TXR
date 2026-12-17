"""A small, targeted re-route of a routed board (2026-11-26, the pair-skew fix): `python3 gen/board.py --rework SRC`.

A full campaign re-routes ~200 nets to change a dozen, and the board is near what the router can finish (sixth
campaign: one seed of ten joined everything).  The rework instead:
1. builds the board exactly as a full build does up to the router (placement, the planned copper of gen/revb_plan.py
   and gen/routes.py, fan-outs, keep-outs, pours): the new plan, with whatever it now adds;
2. takes the router's copper of SRC (a routed board: every track and via that the plan did not lay) and puts it back
   item for item, as the router's (so the repair may rip it up), except
   - the nets named for re-routing (REWORK_NETS and --rip), and
   - any net whose copper now meets the new plan's copper (a new planned line, a part moved): the grid's own test,
     each imported item's centre-line cells against the new copper's clearance for that width class;
   a planned item of any other net that SRC no longer has (the old flow's prune, tidy and widening took it out) is
   taken out here too, so every other net is copper for copper what SRC had;
3. routes what is left in pieces with the full build's own order and widths (routes.autoroute, rework=True: the
   imported nets carry their kind's spec, so the repair can rip them up as walls), the pairs first as pairs
   (routes.ROUTE_PAIRS: the P leg, then the N leg along it).
The refill step after it (tune by delay, silk, fill, tidy) is the full build's.  The result is SRC's route but for the
nets named and what the repair had to move: build/rework_report.json lists both.
"""
import json, math, os, time
import pcbnew
import router as RR
import routing as RT

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# the nets the pair-skew fix re-routes (docs/LAYOUT.md, 2026-11-26): each pair in routes.ROUTE_PAIRS, both legs
REWORK_NETS = ("G0_MQ,G0_MQB,G1_MQ,G1_MQB,+5V_SZG,ISNS_5V,"      # with routes.ROUTE_PAIRS' nets: the sampler outputs'
               "Net-(D201-A1),Net-(D301-A1)")     # planned crossings, the 5 V entry's pours, the output jacks' 0.15 mm
#   feeds (S2c).  (Not the TX clocks' DC blocks to their flip-flops: lane 0's joins the pin's planned neck 0.05 mm off
#   the grid, which only tidy's near-miss join reaches; the router alone cannot redraw it.  Kept as SRC has it, the grid
#   reads it as two pieces and DRC as one.)
AUGMENT = {"GND"}           # nets whose new planned copper is added to SRC's (the decoupling's ground vias), not
#                             in place of it


def _key_track(L, a, b, w):
    p, q = (round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))
    if q < p:
        p, q = q, p
    return ("t", L, p, q, round(w, 3))


def _key_via(x, y):
    return ("v", round(x, 3), round(y, 3))


def _short(n):
    return n.split("/")[-1]


KEEP_NEAR = 1.5     # mm: a kept rail's planned item SRC lacks comes in if it ends (or sits) this near a moved pad of it


def _near(seg, pts):
    """seg (a router item's: ("via", x, y, ...) or (L, a, b, w)) has an end or centre within KEEP_NEAR of a point."""
    if not seg or not pts:
        return False
    ends = [(seg[1], seg[2])] if seg[0] == "via" else [seg[1], seg[2]]
    return any(math.hypot(e[0] - x, e[1] - y) <= KEEP_NEAR for e in ends for x, y in pts)


def _exact_out(R, new_items, met, log, clear=0.15):
    """Kill every routed (imported) track or via that comes within `clear` of a new item's copper of another net
    (pcbnew's own shape test, on each copper layer both are on).  Returns how many."""
    news = [R.items[i] for i in new_items if R.items[i].obj is not None and R.items[i].what != "dead"]
    # the new pads too (moved or new parts: their pad items carry no pcbnew object; use the footprints' pads)
    moved_refs = {R.items[i].what.split(".")[0] for i in new_items if "." in R.items[i].what}
    pads = [p for fp in R.board.GetFootprints() if fp.GetReference() in moved_refs for p in fp.Pads()]
    buckets = {}

    def put(obj, net):
        bb = obj.GetBoundingBox()
        for cx in range(int(bb.GetX() // 1000000), int(bb.GetRight() // 1000000) + 1):
            for cy in range(int(bb.GetY() // 1000000), int(bb.GetBottom() // 1000000) + 1):
                buckets.setdefault((cx, cy), []).append((obj, net))
    for it in news:
        put(it.obj, it.net)
    for p in pads:
        put(p, p.GetNetname())
    cl = pcbnew.FromMM(clear) - 1000                  # (1 um under the rule: round-off)
    layers = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu, pcbnew.In3_Cu]
    n = 0
    for i, it in enumerate(R.items):
        if not it.routed or it.obj is None or it.what == "dead":
            continue
        o = it.obj
        bb = o.GetBoundingBox()
        hit = False
        seen = set()
        for cx in range(int((bb.GetX() - cl) // 1000000), int((bb.GetRight() + cl) // 1000000) + 1):
            for cy in range(int((bb.GetY() - cl) // 1000000), int((bb.GetBottom() + cl) // 1000000) + 1):
                for other, onet in buckets.get((cx, cy), ()):
                    if onet == it.net or id(other) in seen:
                        continue
                    seen.add(id(other))
                    for L in layers:
                        if o.IsOnLayer(L) and other.IsOnLayer(L) and \
                                o.GetEffectiveShape(L).Collide(other.GetEffectiveShape(L), cl):
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    break
            if hit:
                break
        if hit:
            R._kill(i)
            if it.net != "GND":                  # (a ground via or track just goes: the fills join the rest)
                met.add(it.net)
            n += 1
    if n:
        log("rework: %d imported items within %.2f mm of new copper (exact test) left out" % (n, clear))
    return n


def run(R, pads, src, rip_names, log=print):
    """Import SRC's router copper into R (the planned board).  Returns the set of nets left to route (full names)."""
    t0 = time.time()
    B, P = R.B, R.P
    full = {}
    for name in R.nets:
        full.setdefault(_short(name), name)
    import routes as RS
    rip = set()
    names = list(rip_names)
    if os.environ.get("DRONECHIRP_REWORK_ONLY", "0") != "1":      # (=1: only the nets named with --rip)
        names += [n for n in REWORK_NETS.split(",") if n]
        names += [x for p, n, _, _ in RS.ROUTE_PAIRS for x in (p, n)]
    for n in names:
        if n in full:
            rip.add(full[n])
        elif n:
            log("rework: no net %s" % n)
    # the plan's copper: tracks and vias with a pcbnew object
    planned = {}
    for i, it in enumerate(R.items):
        if it.obj is None or not it.seg or it.what == "dead":
            continue
        if it.seg[0] == "via":
            k = (it.net, _key_via(it.seg[1], it.seg[2]))
        else:
            L, a, b, w = it.seg
            k = (it.net, _key_track(L, a, b, w))
        planned.setdefault(k, []).append(i)
    sb = pcbnew.LoadBoard(src)
    # pads that moved since SRC: their nets are re-routed, their new copper is checked against
    # (every pad of a number, as a set: a footprint may have several pads of one number, or unnumbered ones)
    def pad_sets(board):
        out = {}
        for fp in board.GetFootprints():
            for p in fp.Pads():
                x, y = B(p.GetPosition())
                out.setdefault((fp.GetReference(), p.GetNumber()), set()).add((round(x, 3), round(y, 3)))
        return out
    src_pad, new_pad = pad_sets(sb), pad_sets(R.board)
    moved = sorted(k for k, xy in new_pad.items() if src_pad.get(k) != xy)
    # (pod agent 24, 2026-12-11; the coordinator's rail-preserving variant) DRONECHIRP_REWORK_KEEP_RAILS: a rail that
    # gains or moves pads is not ripped.  SRC's copper of it stays; of the plan's copper of it that SRC lacks, only the
    # moved pads' own stubs and vias come in (an item with an end or centre within KEEP_NEAR mm of such a pad), the
    # rest goes as for any unripped net; the router joins the new pads to the rail (a via meets an inner pour by
    # itself).  "auto": every net of a moved pad named "+..." or "-..." and VIO; else a comma list of short names.
    # Nets named for re-routing and AUGMENT's are never kept.  Unset (the default): every moved pad's net is ripped.
    keep, keep_pts = set(), {}
    kr = os.environ.get("DRONECHIRP_REWORK_KEEP_RAILS", "")
    if kr:
        named = {_short(n) for n in rip}
        cand = {_short(pads.net.get(k) or "") for k in moved} - {""}
        keep = ({n for n in cand if n[0] in "+-" or n == "VIO"} if kr == "auto" else
                {n for n in kr.split(",") if n}) - named - {_short(a) for a in AUGMENT}
        for k in moved:
            n = _short(pads.net.get(k) or "")
            if n in keep:
                keep_pts.setdefault(n, []).extend(new_pad.get(k, ()))
    for k in moved:
        n = pads.net.get(k)
        if n and _short(n) not in AUGMENT and _short(n) not in keep:   # (a ground pad that moved: its copper is
            rip.add(n)                                                 # checked item by item)
    if moved:
        log("rework: %d pads moved or new since SRC: %s" % (len(moved), " ".join("%s.%s" % k for k in moved[:30])))
    # SRC's copper
    srcs, matched = [], set()
    for t in sb.GetTracks():
        net = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            x, y = B(t.GetPosition())
            k = (net, _key_via(x, y))
            if k in planned:
                matched.add(k)
                continue
            srcs.append((net, ("via", x, y, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), pcbnew.ToMM(t.GetDrillValue()))))
        else:
            if t.GetLayer() not in RT.LIDX:
                log("rework: a track of %s on %s is not on a routing layer: left out" % (net, t.GetLayerName()))
                continue
            L = RT.LIDX[t.GetLayer()]
            a, b, w = B(t.GetStart()), B(t.GetEnd()), pcbnew.ToMM(t.GetWidth())
            if t.GetClass() == "PCB_ARC":
                log("rework: an arc of %s: left out" % net)
                continue
            k = (net, _key_track(L, a, b, w))
            if k in planned:
                matched.add(k)
                continue
            srcs.append((net, ("track", L, a, b, w)))
    # the plan's copper that SRC lacks: new (kept: a ripped net's, or a moved pad's) or taken out by the old flow
    new_items, killed = [], 0
    kept_in = kept_out = 0
    for k, ids in planned.items():
        if k in matched:
            continue
        for i in ids:
            if keep and _short(R.items[i].net) in keep:
                if _near(R.items[i].seg, keep_pts.get(_short(R.items[i].net), ())):
                    new_items.append(i)
                    kept_in += 1
                else:
                    R._kill(i)
                    killed += 1
                    kept_out += 1
                continue
            if R.items[i].net in rip or _short(R.items[i].net) in AUGMENT or i < getattr(R, "plan_end", 0) or \
                    i in getattr(R, "rework_keep", ()):  # (agent 13: DRONECHIRP_REWORK_ROWS' rows, gen/routes.py)
                new_items.append(i)              # (a ripped net's, ground's, or the plan's own: new copper)
            else:
                R._kill(i)
                killed += 1
    for k in moved:
        new_items += [i for i in R.by_net.get(pads.net.get(k, ""), []) if R.items[i].what == "%s.%s" % k]
    rip.discard("GND")
    # a ripped net's pours are new copper too (a power net's new pour: what crosses it is routed again)
    new_items += [i for n in rip for i in R.by_net.get(n, []) if R.items[i].what == "zone"]
    # the new copper's clearance cells, by (layer, class), with its net
    block = {}
    for i in new_items:
        it = R.items[i]
        for key, cells in it.stamp.items():
            d = block.setdefault(key, {})
            for c in cells:
                d.setdefault(c, set()).add(it.net)
    g = R.g

    why = {}

    def meets(net, cu):
        if cu[0] == "via":
            _, x, y, size, drill = cu
            cells = g._disc(x, y, 0.0) or [g.k(x, y)]
            keys = [(L, "via") for L in range(RR.NL)]
        else:
            _, L, a, b, w = cu
            cells = g.shape_cells(("seg", a[0], a[1], b[0], b[1], 0.0), 0.0)
            try:
                keys = [(L, RR.width_class(w))]
            except ValueError:                    # (RC3, agent 12: a planned row wider than the widest class, e.g.
                keys = [(L, "huge")]              # the heater bus's 1.8 mm In3 trunk, that SRC's tidy moved by a hair)
        for key in keys:
            d = block.get(key)
            if not d:
                continue
            for c in cells:
                owners = d.get(c)
                if owners and (owners - {net}):
                    x, y = g.pos(c)
                    why.setdefault(net, "%s at (%.1f, %.1f) on %s" % (_short(sorted(owners - {net})[0]), x, y,
                                                                     RR.LAYERS[key[0]]))
                    return True
        return False
    met, gnd_out = set(), 0
    skip = set()
    # a ground via of SRC's beside a new planned ground via (a fan-out via moved by the new copper): the new one stays
    new_gnd = [R.items[i].seg[1:3] for i in new_items if _short(R.items[i].net) == "GND" and R.items[i].seg
               and R.items[i].seg[0] == "via"]
    for j, (net, cu) in enumerate(srcs):
        if _short(net) == "GND" and cu[0] == "via" and any(math.hypot(cu[1] - x, cu[2] - y) < 0.55 for x, y in new_gnd):
            skip.add(j)
            gnd_out += 1
    for j, (net, cu) in enumerate(srcs):
        if j in skip or net in rip or not meets(net, cu):
            continue
        # only the items that meet the new copper are left out (2026-11-26: ripping the whole net, a long signal met by
        # a new capacitor's via 40 mm away had to be routed again from J1, where the pairs now leave, and was walled
        # in there); the router joins what is left of the net round the new copper, prune and sweep tidy the stubs
        skip.add(j)
        if net == "GND":
            gnd_out += 1
        else:
            met.add(net)
    r10_out = _r10_out(R, pads, srcs, rip, skip, src_pad, new_pad, log)   # (RC3 netlist revision 10, Phase 2)
    _bulge_out(srcs, rip, skip, log)            # (the west bulge: nothing unless gen/outline.BULGE_W)
    boxed = _box_rip(R, pads, srcs, rip, skip, log)
    n_in = 0
    for j, (net, cu) in enumerate(srcs):
        if net in rip or net not in R.nets or j in skip:
            continue
        if cu[0] == "via":
            _, x, y, size, drill = cu
            R.via(net, x, y, size=(size, drill))
        else:
            _, L, a, b, w = cu
            R.track(net, L, a, b, w)
        R.items[-1].routed = True
        n_in += 1
    # and exactly, by pcbnew's shapes: an imported item that comes within the rules' clearance of a new planned item
    # of another net goes too (2026-11-26: the grid's test had let an imported In3 track run 0.15 mm from a new
    # decoupling capacitor's ground via: a short)
    n_exact = _exact_out(R, new_items, met, log)
    left = {n for n in R.by_net if not n.startswith("<") and n != "GND" and R.unrouted(n)}
    extra = left - rip
    log("rework: from %s: %d of the router's items put back, %d planned items matched, %d planned items SRC had taken "
        "out removed; ripped: %d named; %d nets with items meeting the new copper, those items left out (%s), %d ground items left out; %d nets in pieces now%s "
        "(%.0f s)" % (
            os.path.basename(src), n_in, len(matched), killed, len(rip), len(met),
            " ".join(sorted(_short(n) for n in met)) or "none", gnd_out, len(left),
            ("; not ripped yet in pieces: " + " ".join(sorted(_short(n) for n in extra))) if extra else "", time.time() - t0))
    if keep:
        log("rework: rails kept (DRONECHIRP_REWORK_KEEP_RAILS=%s): %s; %d of their planned items SRC lacks came in "
            "(the moved pads' stubs and vias), %d went" % (kr, " ".join(sorted(keep)), kept_in, kept_out))
    for n in sorted(met):
        log("   rework: %s meets %s" % (_short(n), why.get(n, "?")))
    if os.environ.get("DRONECHIRP_REWORK_SNAPSHOT"):   # the board as imported, before anything is routed
        R.board.Save(os.environ["DRONECHIRP_REWORK_SNAPSHOT"])
    R.rework_ripped = sorted(rip | extra)
    R.rework_met = sorted(met)
    R.rework_boxed = sorted(boxed)
    R.rework_r10_out = r10_out
    R.rework_kept_rails = sorted(keep)
    return rip | extra


# (pod agent 24, 2026-12-11, RC3 netlist revision 10's Phase 2; the coordinator's rulings (a) and (b), revision-10 boards
# only: the netlist has J703) SRC's router copper that may not survive the new plan, any net's, ground's included:
#   (a) inside a launch SMA's keep-out boxes (gen/routes.launch_keepout: half 3.1, and RC3's 3.9 x 1.6, 1.6 x 3.9,
#       2.8 x 2.8 round the pin, every layer) when the jack's pin is new or moved since SRC;
#   (b) inside a re-routed lane's reserve (gen/lanes: R.lane_reserves, the room kept for its trombone; a lane whose pair is
#       ripped): the reserve layer's tracks and every via.  The stitch step refills the reserve's unused room with ground
#       vias.
# The nets of what goes are joined again by the router (as for the items that meet new copper).  Returns {why: {net: n}}.
R10_LAUNCH_BOXES = ((3.1, 3.1), (3.9, 1.6), (1.6, 3.9), (2.8, 2.8))


def _r10_out(R, pads, srcs, rip, skip, src_pad, new_pad, log):
    if ("J703", "1") not in pads.xy:
        return {}
    import routes as RS
    boxes = []
    for ref in getattr(RS, "LAUNCH_SMAS", ("J701", "J801", "J703", "J803")):
        k = (ref, "1")
        if k in pads.xy and src_pad.get(k) != new_pad.get(k):
            cx, cy = pads.xy[k]
            boxes += [(None, (cx - hx, cy - hy, cx + hx, cy + hy), "launch " + ref) for hx, hy in R10_LAUNCH_BOXES]
    ripped = {_short(n) for n in rip}
    for name, pair, L, b in getattr(R, "lane_reserves", ()):
        if set(pair) & ripped:
            boxes.append((L, b, "reserve " + name))
    out = {}
    for j, (net, cu) in enumerate(srcs):
        if j in skip or net in rip:
            continue
        for L, (x0, y0, x1, y1), why in boxes:
            if cu[0] == "via":
                r = cu[3] / 2
                hit = x0 - r <= cu[1] <= x1 + r and y0 - r <= cu[2] <= y1 + r
            else:
                if L is not None and cu[1] != L:
                    continue
                h = cu[4] / 2
                hit = _in_boxes(cu, [(x0 - h, y0 - h, x1 + h, y1 + h)])
            if hit:
                skip.add(j)
                d = out.setdefault(why, {})
                d[net] = d.get(net, 0) + 1
                break
    for why in sorted(out):
        log("rework: r10 %s: %d SRC items left out: %s" % (why, sum(out[why].values()), " ".join(
            "%s(%d)" % (_short(n), c) for n, c in sorted(out[why].items(), key=lambda q: _short(q[0])))))
    if not out:
        log("rework: r10: no SRC copper in the new launch boxes or the re-routed lanes' reserves")
    return out


def _in_boxes(cu, boxes):
    if cu[0] == "via":
        pts = [(cu[1], cu[2])]
    else:
        (ax, ay), (bx, by) = cu[2], cu[3]
        n = max(1, int(max(abs(bx - ax), abs(by - ay)) / 0.05))
        pts = [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts for x0, y0, x1, y1 in boxes)


# (pod agent 24, 2026-12-12; the coordinator's west-bulge rulings) with gen/outline.BULGE_W set, SRC (an unbulged board)
# has every item of the band -- west of a band's cut in its y range, the room the moved block and the new corridor now
# hold -- at its old place: each SRC router item (any net, ground's too) with a point there is left out; the router routes
# those nets' pieces again, gen/edge_plan stitches the new edge.  A fast or paired net's item there is named (the bulge
# moves none).  Nothing without the bulge.
def _bulge_out(srcs, rip, skip, log):
    import outline as _OB
    if not getattr(_OB, "BULGE_W", 0.0):
        return set()
    bands = [(-1.0, a, c, b) for c, a, b in _OB.BULGE_BANDS]
    out = {}
    for j, (net, cu) in enumerate(srcs):
        if j in skip or net in rip or not _in_boxes(cu, bands):
            continue
        skip.add(j)
        out[_short(net)] = out.get(_short(net), 0) + 1
    import routes as RS
    fast = sorted(n for n in out if RS.is_fast(n))
    log("rework: the bulge (W %.1f): %d SRC router items of %d nets in the band left out: %s%s" % (
        _OB.BULGE_W, sum(out.values()), len(out), " ".join("%s(%d)" % kv for kv in sorted(out.items())),
        ("; FAST NETS among them: " + " ".join(fast)) if fast else ""))
    return set(out)


def _box_rip(R, pads, srcs, rip, skip, log):
    """DRONECHIRP_REWORK_BOX="x0,y0,x1,y1[;...]" (Pod layout agent 14, 2026-12-03; the regional rip-up): every SRC track
    and via of the router's that lies in a box (board mm, the router's frame) is left out, for the signal nets only (the
    router's kind "sig", or the kinds DRONECHIRP_REWORK_BOX_KINDS names): never ground, a rail, a fast or paired net, a
    sense line or a planned slow-row net (gen/rc3_slow.json), whose copper is the plan's.  A net with copper both in and
    out of the box keeps the rest; the router joins its pieces again (as for the items that meet new copper), prune and
    tidy take the stubs.  With DRONECHIRP_EARLY naming the stuck nets, those go first into the emptied box.  Returns the
    nets whose items were left out."""
    spec = os.environ.get("DRONECHIRP_REWORK_BOX", "")
    boxes = [tuple(map(float, b.split(","))) for b in spec.split(";") if b.strip()]
    if not boxes:
        return set()
    import routes as RS
    kinds = set(os.environ.get("DRONECHIRP_REWORK_BOX_KINDS", "sig").split(","))
    slow = set()
    if os.path.exists(RS.SLOW_FILE):
        slow = set(json.load(open(RS.SLOW_FILE)).get("nets", {}))
    paired = {x for p, n, _, _ in RS.ROUTE_PAIRS for x in (p, n)}
    ok = {}
    # DRONECHIRP_REWORK_BOX_NETS=NET,...: nets the box may take besides (a named slow row or a fast net's router copper that
    # walls a stuck pin: a small, local plan change, listed in the log); never ground or a rail, never a paired lane
    named = {n for n in os.environ.get("DRONECHIRP_REWORK_BOX_NETS", "").split(",") if n}

    def boxable(net):
        if net not in ok:
            s = _short(net)
            if net == "GND" or RS.is_rail(net) or s in paired or s.startswith("ISNS_"):
                ok[net] = False
            elif s in named:
                ok[net] = True
            else:
                ok[net] = (RS.net_kind(pads, net) in kinds and not RS.is_fast(net) and s not in slow
                           and s not in RS.SENSE_NETS)
        return ok[net]
    boxed, n = {}, 0
    for j, (net, cu) in enumerate(srcs):
        if j in skip or net in rip or not boxable(net) or not _in_boxes(cu, boxes):
            continue
        skip.add(j)
        boxed[net] = boxed.get(net, 0) + 1
        n += 1
    log("rework: box rip %s: %d router items of %d signal nets left out: %s" % (
        spec, n, len(boxed), " ".join("%s(%d)" % (_short(k), v) for k, v in sorted(boxed.items(), key=lambda q: _short(q[0])))))
    return set(boxed)
