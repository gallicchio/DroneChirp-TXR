import sys
p = sys.argv[1]
s = open(p).read()
n0 = len(s)

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (old[:80], s.count(old))
    s = s.replace(old, new)

# 1. revb_copper records the vias of the pieces it leaves out (the lane's inherited spots)
rep("""        if c[1].split("/")[-1] in lane_own:
            skipped[c[1].split("/")[-1]] += 1
            continue
""", """        if c[1].split("/")[-1] in lane_own:
            skipped[c[1].split("/")[-1]] += 1
            if c[0] == "via":                     # (E16 v11b) the lane's inherited via spots (_lane_path tests them as here)
                R.__dict__.setdefault("_revb_lane_vias", []).append(
                    (c[1].split("/")[-1], c[2][0], c[2][1], tuple(c[3]) if len(c) > 3 else RT.VIA))
            continue
""")

# 2. _lane_path: a via on an inherited spot is tested as revb_copper tests its planned via, plus the hole rule and the
#    In2 via ban (not the grid's net-blind no-via cell, which its own net's pad keep sets)
rep("""        if own_:                                  # (E16 v11b) a via of its own net already there: reused, not laid
            reuse.append((net, x, y))
            continue
        if not _via_free(R, copper, net, x, y, r=size[0] / 2):
            why.append("the via spot (%.2f, %.2f): %s" % (x, y, "; ".join(_via_why(R, copper, net, x, y, size[0] / 2))))
""", """        if own_:                                  # (E16 v11b) a via of its own net already there: reused, not laid
            reuse.append((net, x, y))
            continue
        if _revb_spot(R, net, x, y, size):
            # (E16 v11b, pod agent 24, 2026-12-19) a via where rev B's plan has this net's via (the planned start this
            # lane replaces, revb_copper): tested as revb_copper tests that via (exactly against other nets' copper on
            # every layer), with the hole rule and the In2 via ban; not by the grid's no-via cell, which is net-blind
            # (Q2_N's (42.83, 64.84) sits 0.33 mm from its own R113.2, inside that pad's 0.385 mm via keep, as in every
            # batch board).  Anything else the cell holds is named (_via_why) and refuses it.
            bad = _revb_via_why(R, copper, net, x, y, size)
            if bad:
                why.append("the via spot (%.2f, %.2f) (rev B's): %s" % (x, y, "; ".join(bad)))
            else:
                inherited.append((net, x, y))
        elif not _via_free(R, copper, net, x, y, r=size[0] / 2):
            why.append("the via spot (%.2f, %.2f): %s" % (x, y, "; ".join(_via_why(R, copper, net, x, y, size[0] / 2))))
""")
rep("""    reuse = []
    for net, x, y, size in vias:
        own_ = [i for i in R.by_net.get(net, [])""", """    reuse, inherited = [], []
    for net, x, y, size in vias:
        own_ = [i for i in R.by_net.get(net, [])""")
rep("""    if reuse:
        print("   lane path: %d vias of its own nets already standing at its via spots, reused: %s" % (
            len(reuse), ", ".join("%s (%.2f, %.2f)" % (n.split("/")[-1], x, y) for n, x, y in reuse)), flush=True)
""", """    if reuse:
        print("   lane path: %d vias of its own nets already standing at its via spots, reused: %s" % (
            len(reuse), ", ".join("%s (%.2f, %.2f)" % (n.split("/")[-1], x, y) for n, x, y in reuse)), flush=True)
    if inherited:
        print("   lane path: %d vias on rev B's planned via spots (the start it replaces), tested as rev B's (exact "
              "clearance, hole rule, In2 ban; not the grid's no-via cell): %s" % (
                  len(inherited), ", ".join("%s (%.2f, %.2f)" % (n.split("/")[-1], x, y) for n, x, y in inherited)),
              flush=True)
""")

# 3. the helpers, and _via_why names the pad keeps over a no-via cell
rep('''def _lane_path(R, pads, lane, nets):''', '''def _pad_keeps(R, x, y, r=None):
    """(E16 v11b) The pads whose via keep (routing: the pad grown by a via's radius and CLEAR, any net) covers (x, y):
    [(what, net short name, gap mm from the pad's edge)]."""
    r = RT.VIA[0] / 2 + RR.CLEAR if r is None else r
    out = []
    for it in R.items:
        sh = getattr(it, "shape", None)
        if it.obj is None and sh and "." in (it.what or "") and sh[0] in ("rect", "disc"):
            if sh[0] == "disc":
                g = math.hypot(x - sh[1], y - sh[2]) - sh[3]
            else:
                _, cx, cy, hw, hh, ang = sh
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                dx, dy = x - cx, y - cy
                ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
                g = math.hypot(max(0.0, abs(ux) - hw), max(0.0, abs(uy) - hh))
            if g < r + RR.PITCH:
                out.append((it.what, it.net.split("/")[-1], g))
    return out


def _revb_spot(R, net, x, y, size):
    """(E16 v11b) Whether rev B's plan has a via of `net` at (x, y) of this size that revb_copper left out for a path
    lane (R._revb_lane_vias)."""
    me = net.split("/")[-1]
    return any(n_ == me and abs(x_ - x) < 0.01 and abs(y_ - y) < 0.01 and abs(s_[0] - size[0]) < 0.01
               for n_, x_, y_, s_ in R.__dict__.get("_revb_lane_vias", []))


def _revb_via_why(R, copper, net, x, y, size):
    """(E16 v11b) revb_copper's test of a planned via (exact clearance to other nets' copper, every layer), with the hole
    rule, the In2 via ban, the board's edge and (GND) a fast via's halo; and a no-via cell explained by anything but its
    own net's pads (another net's pad keep is named; a cell no pad explains is a keep-out, a drill's or a rule area's)."""
    r = size[0] / 2
    out = []
    if not (R.g.x0 + 1.0 <= x < R.g.x0 + R.g.w - 1.0 and R.g.y0 + 1.0 <= y < R.g.y0 + R.g.h - 1.0):
        out.append("off the board's inner edge")
    why = []
    for L in range(RR.NL):
        _clear_of(copper[L], net, (x, y), (x, y), r + RR.CLEAR, why)
    out += sorted(set(why))
    if HOLE_EXACT and not HL.hole_free(copper[0], net, x, y, r):
        out.append("the hole-to-hole rule")
    if not in2_via_ok(R, net, x, y, r):
        out.append("the In2 line via ban")
    if net == "GND" and not gnd_halo_ok(R, x, y):
        out.append("a fast via's halo")
    if R.g.novia[R.g.k(x, y)]:
        keeps = _pad_keeps(R, x, y)
        me = net.split("/")[-1]
        other = [k for k in keeps if k[1] != me]
        if other:
            out.append("a no-via cell: another net's pad keep (%s)" % ", ".join(
                "%s %s %.2f mm" % k for k in other))
        elif not keeps:
            out.append("a no-via cell no pad explains (a keep-out, a drill's or a rule area's)")
        else:
            # own pads only: logged, not refused (rev B's via stands there in every batch board)
            print("   lane path: via %s at (%.2f, %.2f) in its own pads' via keep only (%s): not refused" % (
                me, x, y, ", ".join("%s %.2f mm" % (k[0], k[2]) for k in keeps)), flush=True)
    return out


def _lane_path(R, pads, lane, nets):''')
rep('''    elif R.g.novia[R.g.k(x, y)]:
        out.append("a no-via cell (a drill's or pad's keep)")
''', '''    elif R.g.novia[R.g.k(x, y)]:
        keeps = _pad_keeps(R, x, y)                # (E16 v11b) the pads whose via keep covers it, named
        out.append("a no-via cell (a drill's or pad's keep)%s" % (
            (": pads " + ", ".join("%s %s %.2f mm" % k for k in keeps)) if keeps else ": no pad's (a keep-out or drill)"))
''')
open(p + ".new", "w").write(s)
print("ok", n0, len(s))
