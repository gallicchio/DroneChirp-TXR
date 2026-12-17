#!/usr/bin/env python3
"""grow_vias.py IN OUT [--rounds N] -- (Pod layout agent 17, 2026-12-09; RC3_PLAN section 5 step 8, "via growing") the
power vias of a routed, filled RC3 board brought to tools/rc3/checks.py rule 5 (power_vias, the shared via rule): each
trunk via that checks.py lists as under TRUNK_VIA (0.60/0.30) is grown to it (where it stands, else nudged up to
0.15 mm with its own tracks' ends), and each trunk via with no second via of
its net within LONE_REACH (1.5 mm) gets a second one beside it.  KiCad's Python, DRONECHIRP_REV=rc3; the board's own
.kicad_pro/.kicad_dru beside IN are copied beside OUT.

How: checks.py --only power_vias --json names the vias (its own trunk test, so the tool and the gate agree).  Growing:
every listed via set to 0.60/0.30 at once, then KiCad's DRC with the board's rules; a grown via in any clearance,
hole or short item goes back to its size, and DRC runs again until clean (each change is undone, never forced).
Pairing: for a lone trunk via, spots 0.65-1.3 mm away in 24 directions, nearest first; a new via of the trunk size
goes where the via's own net's copper already covers the spot on every layer the first via joins (a fill or a wide
track), else it is joined to the first via by a short track on each of those layers at the narrower of 0.5 mm and the
widest track there; DRC decides as above, a refused spot gives way to the next.  Then every zone is refilled.  Nothing
of another net is moved.  Prints what it grew and added and what found no room."""
import json, math, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools"]
import pcbnew                       # noqa: E402
import kienv                        # noqa: E402

TRUNK_VIA = (0.60, 0.30)
LONE_REACH = 1.5
RINGS = (0.6, 0.7, 0.85, 1.0, 1.15, 1.3, 1.45)
NUDGE = (0.05, 0.1, 0.15)      # mm: how far a via that cannot grow where it stands may move with its tracks' ends
DIRS = 32
PAD_GAP = 0.05                 # (2026-12-10) a new via's pad keeps this far off every via of its own net: touching same-net
                               # pads count as connected on every layer, so KiCad flashes both on every plane (0.5 mm
                               # antipads; dry2_zv93's 74 pairs from RINGS' 0.6 mm, launch_check --in2's G1_N1 failures)
CLR = 0.17                     # mm: a pairing spot's quick pre-test, other nets' copper to the new via's pad (DRC decides)
DRC_KINDS = ("clearance", "hole_clearance", "hole_to_hole", "shorting_items", "tracks_crossing", "copper_edge_clearance",
             "drill_out_of_range", "via_diameter", "annular_width", "holes_co_located",
             "items_not_allowed")    # (agent 23, 2026-12-11: f1's grow put ISNS_5V's via at (18.3, 4.1) into the fiducial
                                     # keep-out at (17.5, 2.5) -- 0.45 -> 0.60 mm and nudged; fix_vias.py has it already)
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def checks_rows(board):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "pv.json")
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")}
        subprocess.run(["python3", os.path.join(M, "tools/rc3/checks.py"), board, "--only", "power_vias", "--json", j],
                       cwd=M, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)   # (system python: it
        #                                                       relaunches itself in KiCad's; AppRun's env breaks it)
        d = json.load(open(j))
    for r in d["rules"]:
        if r["name"] == "power_vias":
            return [i for i in r.get("items", []) if isinstance(i, dict) and "why" in i and "at" in i]
    return []


def drc(board):
    """The uuids of every item in a DRC clearance, hole or short violation (the board's own rules beside it).  Every
    severity is read (helper a21h, 2026-12-09): the board's rules make hole_to_hole a warning, and with
    --severity-error this loop never saw it, so dry_z2's 7_grow kept 4 same-net vias 0.18-0.23 mm hole to hole
    (against 0.25) that its growing and pairing had made."""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units", "mm", "-o", j,
                                      board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    hit = set()
    for v in d.get("violations", []):
        if v.get("type") in DRC_KINDS:
            for i in v.get("items", []):
                hit.add(i.get("uuid"))
    return hit


def unconnected(board):
    """KiCad's DRC count of unconnected items (the board's own rules beside it, zones refilled)."""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units", "mm",
                                      "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return len(json.load(open(j)).get("unconnected_items", []))


def main():
    a = sys.argv[1:]
    rounds = 4
    if "--rounds" in a:
        k = a.index("--rounds"); rounds = int(a[k + 1]); del a[k:k + 2]
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    shutil.copy(src, dst)
    n_open0 = unconnected(dst)
    rows = checks_rows(dst)
    b = pcbnew.LoadBoard(dst)
    import board_frame
    cx, cy = board_frame.corner(dst)
    vias = {}
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            vias[(round(mm(p.x) - cx, 2), round(mm(p.y) - cy, 2), t.GetNetname().split("/")[-1])] = t
    grow, lone = [], []
    for r in rows:
        v = vias.get((r["at"][0], r["at"][1], r["net"]))
        if v is None:
            continue
        if any(w.startswith("trunk under") for w in r["why"]):
            grow.append(v)
        if any(w.startswith("trunk with no second via") or w == "lone on a gated rail" for w in r["why"]):
            lone.append(v)
    if os.environ.get("DRONECHIRP_GROW_DEDUP") == "1":
        # (pod agent 24, 2026-12-16: s503/s504's finishes) checks.py's power_vias can list one via twice (18 +3V3_RF vias
        # on s504's 10_fence board); a via twice in grow had its "old" size read after its first growing, so every undo
        # put it back to 0.60/0.30 and it left kept unseen by the last sweep: 34 clearance faults on the finished board
        # (plan_drc 10_fence 6 -> 11_grow 40).  Each via once, in its first place.
        seen = set()
        grow = [v for v in grow if not (v.m_Uuid.AsString() in seen or seen.add(v.m_Uuid.AsString()))]
        seen = set()
        lone = [v for v in lone if not (v.m_Uuid.AsString() in seen or seen.add(v.m_Uuid.AsString()))]
    print("grow_vias: %d trunk vias to grow, %d lone vias to pair (checks.py power_vias)" % (len(grow), len(lone)), flush=True)
    from in2_guard import In2Guard            # (2026-12-10: dry4's G1_N1 line lost its In3 reference to a second via
    guard = In2Guard(b)                        # added 0.3 mm from it): no via grown, moved or added by an In2 50 ohm line
    g0 = len(grow)
    grow = [v for v in grow if not guard.near(v.GetPosition())]
    print("grow_vias: %d to grow left alone: within %.1f mm of an In2 50 ohm line (in2_guard.py)" % (
        g0 - len(grow), guard.reach / 1e6), flush=True)
    # growing, undone where DRC objects
    bynet = {}                                 # net -> its vias (positions and sizes read live)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            bynet.setdefault(t.GetNetname(), []).append(t)

    def touches(v):
        """(2026-12-10) v's pad within PAD_GAP of another via's pad of its own net, at their sizes now: KiCad would join
        the two on every layer and flash both (dry2's +3V3_RF diamonds at a 0.57 mm pitch, grown to 0.60, did)"""
        p, w, u = v.GetPosition(), v.GetWidth(pcbnew.F_Cu), v.m_Uuid.AsString()
        for o in bynet.get(v.GetNetname(), []):
            q = o.GetPosition()
            if abs(q.x - p.x) > FM(1.0) or abs(q.y - p.y) > FM(1.0) or o.m_Uuid.AsString() == u:
                continue
            if (q - p).EuclideanNorm() < (w + o.GetWidth(pcbnew.F_Cu)) / 2 + FM(PAD_GAP) - 10:
                return True
        return False
    old = {}                                   # (uuid: (via, width, drill); a PCB_VIA is not hashable)
    for v in grow:
        old[v.m_Uuid.AsString()] = (v, v.GetWidth(pcbnew.F_Cu), v.GetDrillValue())
        v.SetWidth(FM(TRUNK_VIA[0])); v.SetDrill(FM(TRUNK_VIA[1]))
    kept = set(old)
    tb = 0
    for u in sorted(kept):                     # one at a time: of two grown vias that touch, one goes back
        v, w, d = old[u]
        if touches(v):
            v.SetWidth(w); v.SetDrill(d); kept.discard(u); tb += 1
    print("grow_vias: %d not grown: at 0.60 their pad would touch one of their own net's vias" % tb, flush=True)
    for _ in range(rounds):
        b.Save(dst)
        hit = drc(dst)
        back = [u for u in kept if u in hit]
        if not back:
            break
        for u in back:
            v, w, d = old[u]
            v.SetWidth(w); v.SetDrill(d); kept.discard(u)
    print("grow_vias: %d grown to %.2f/%.2f in place, %d left" % (len(kept), TRUNK_VIA[0], TRUNK_VIA[1], len(grow) - len(kept)),
          flush=True)
    # nudging: a via that could not grow in place is moved up to NUDGE mm (8 directions, nearest first) with the ends of
    # its own net's tracks that meet its centre, and grown there; DRC decides each round, a refused spot is undone and the
    # next one tried
    moved = {}
    cand = {}
    padded = []
    for f in b.GetFootprints():
        for pd in f.Pads():
            padded.append(pd)
    for u, (v, w, d) in old.items():
        if u in kept:
            continue
        p = v.GetPosition()
        if any(pd.HitTest(p) for pd in padded if pd.GetNetname() == v.GetNetname()):
            continue                          # (a via in its own pad stays: moving it could leave the pad)
        ends = []
        for t in b.GetTracks():
            if t.GetClass() == "PCB_TRACK" and t.GetNetname() == v.GetNetname():
                if (t.GetStart() - p).EuclideanNorm() < 1000:
                    ends.append((t, "s"))
                if (t.GetEnd() - p).EuclideanNorm() < 1000:
                    ends.append((t, "e"))
        cand[u] = (p, ends, [(r_, k) for r_ in NUDGE for k in range(8)])
    for _ in range(len(NUDGE) * 8):
        trying, popped = [], False
        for u, (p0, ends, spots) in cand.items():
            if u in kept or not spots:
                continue
            r_, k = spots.pop(0); popped = True
            a_ = math.pi * k / 4
            q = pcbnew.VECTOR2I(int(p0.x + FM(r_ * math.cos(a_))), int(p0.y + FM(r_ * math.sin(a_))))
            v, w0, d0 = old[u]
            v.SetPosition(q); v.SetWidth(FM(TRUNK_VIA[0])); v.SetDrill(FM(TRUNK_VIA[1]))
            if touches(v) or guard.near(q):    # (its own net's via pad in the way, or an In2 line: the next spot)
                v.SetPosition(p0); v.SetWidth(w0); v.SetDrill(d0)
                continue
            for t, se in ends:
                (t.SetStart if se == "s" else t.SetEnd)(q)
            trying.append(u)
        if not popped:
            break
        if not trying:                         # (every spot tried this round touched its own net's via)
            continue
        b.Save(dst)
        hit = drc(dst)
        for u in trying:
            p0, ends, spots = cand[u]
            v, w, d = old[u]
            if u in hit or any(t.m_Uuid.AsString() in hit for t, _se in ends):
                v.SetPosition(p0); v.SetWidth(w); v.SetDrill(d)
                for t, se in ends:
                    (t.SetStart if se == "s" else t.SetEnd)(p0)
            else:
                kept.add(u)
                moved[u] = p0
    print("grow_vias: %d more grown after a nudge of %s mm or less; %d left (no room)" % (
        len(moved), NUDGE[-1], len(grow) - len(kept)), flush=True)
    # pairing
    stack = list(b.GetEnabledLayers().CuStack())

    def copper_at(net, L, x, y):
        """the net's own fill or a track of 0.5 mm or more covers (x, y) on L (KiCad iu)"""
        pt = pcbnew.VECTOR2I(x, y)
        for z in b.Zones():
            if z.GetNetname() == net and not z.GetIsRuleArea() and z.IsOnLayer(L) and z.GetFilledPolysList(L).Contains(pt):
                return True
        for t in b.GetTracks():
            if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and t.GetLayer() == L and mm(t.GetWidth()) >= 0.5 - 1e-6 \
                    and t.HitTest(pt, FM(0.01)):
                return True
        return False

    def joins(v):
        """the layers where the via meets its own net's copper, with the widest track there (0 for a fill)"""
        out = {}
        p = v.GetPosition()
        for L in stack:
            if not v.IsOnLayer(L):
                continue
            for z in b.Zones():
                if z.GetNetname() == v.GetNetname() and not z.GetIsRuleArea() and z.IsOnLayer(L) and \
                        z.GetFilledPolysList(L).Collide(p, v.GetWidth(L) // 2):
                    out[L] = max(out.get(L, 0), 0.5)
            for t in b.GetTracks():
                if t.GetClass() == "PCB_TRACK" and t.GetNetname() == v.GetNetname() and t.GetLayer() == L and \
                        t.HitTest(p, v.GetWidth(L) // 2):
                    out[L] = max(out.get(L, 0), mm(t.GetWidth()))
        return out
    # a quick pre-test of each spot against other nets' copper (a 1 mm grid of tracks, vias and pads, every layer: the
    # new via goes through them all), so each DRC round tries spots that may pass
    cell = FM(1.0)
    grid = {}

    def put(item, bb):
        for i in range(bb.GetLeft() // cell, bb.GetRight() // cell + 1):
            for j in range(bb.GetTop() // cell, bb.GetBottom() // cell + 1):
                grid.setdefault((i, j), []).append(item)
    for t in b.GetTracks():
        put(t, t.GetBoundingBox())
    for f in b.GetFootprints():
        for pd in f.Pads():
            put(pd, pd.GetBoundingBox())

    def spot_ok(net, x, y):
        pt = pcbnew.VECTOR2I(x, y)
        r = FM(TRUNK_VIA[0] / 2 + CLR)
        seen = set()
        for c in {(x // cell + di, y // cell + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1)}:
            for it in grid.get(c, ()):
                if id(it) in seen:
                    continue
                seen.add(id(it))
                d_ = (it.GetPosition() - pt).EuclideanNorm()
                if it.GetClass() == "PCB_VIA":
                    if it.GetNetname() == net:          # (hole to hole 0.25 mm)
                        if d_ < FM(TRUNK_VIA[1] / 2 + 0.25) + it.GetDrillValue() // 2:
                            return False
                    elif d_ < r + it.GetWidth(pcbnew.F_Cu) // 2:
                        return False
                elif it.GetNetname() != net and it.HitTest(pt, r):
                    return False
        return True
    pending = []
    for v in lone:
        js = joins(v)
        if len(js) < 2:
            continue
        spots = []
        p0 = v.GetPosition()
        for rr in RINGS:
            for k in range(DIRS):
                ang = 2 * math.pi * k / DIRS
                x, y = int(p0.x + FM(rr * math.cos(ang))), int(p0.y + FM(rr * math.sin(ang)))
                if spot_ok(v.GetNetname(), x, y):
                    inpad = any(pd.HitTest(pcbnew.VECTOR2I(x, y), FM(TRUNK_VIA[1] / 2)) for pd in padded
                                if pd.GetNetname() == v.GetNetname() and pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)
                    spots.append((rr + (10.0 if inpad else 0.0), x, y))
        spots.sort()
        pending.append([v, js, spots, None, []])
    print("grow_vias: %d lone vias with %d spots that pass the quick test" % (len(pending), sum(len(q[2]) for q in pending)),
          flush=True)
    added = 0
    own = {}                                           # net -> [(x, y, pad width)] of its vias, as they stand now
    for o in b.GetTracks():
        if o.GetClass() == "PCB_VIA":
            p = o.GetPosition()
            own.setdefault(o.GetNetname(), []).append([o, p.x, p.y, o.GetWidth(pcbnew.F_Cu)])

    def clear_of_own(net, x, y):
        """the new via's pad PAD_GAP or more off every via of its own net (those added this run too)"""
        return all(math.hypot(x - ox, y - oy) >= (ow + FM(TRUNK_VIA[0])) / 2 + FM(PAD_GAP) - 10
                   for o, ox, oy, ow in own.get(net, []))
    for _ in range(rounds * 8):
        todo = [q for q in pending if q[3] is None and q[2]]
        if not todo:
            break
        for q in todo:
            v, js, spots = q[0], q[1], q[2]
            while spots and (not clear_of_own(v.GetNetname(), spots[0][1], spots[0][2]) or
                             guard.near(pcbnew.VECTOR2I(int(spots[0][1]), int(spots[0][2])))):
                spots.pop(0)
            if not spots:
                continue
            rr, x, y = spots.pop(0)
            nv = pcbnew.PCB_VIA(b)
            nv.SetPosition(pcbnew.VECTOR2I(x, y)); nv.SetWidth(FM(TRUNK_VIA[0])); nv.SetDrill(FM(TRUNK_VIA[1]))
            nv.SetViaType(pcbnew.VIATYPE_THROUGH); nv.SetNet(v.GetNet())
            nv.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
            b.Add(nv)
            own.setdefault(v.GetNetname(), []).append([nv, x, y, FM(TRUNK_VIA[0])])
            stubs = []
            for L, w in js.items():
                if not copper_at(v.GetNetname(), L, x, y):
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(v.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(x, y)); t.SetLayer(L)
                    t.SetWidth(FM(min(0.5, max(w, 0.25)))); t.SetNet(v.GetNet())
                    b.Add(t); stubs.append(t)
            q[3], q[4] = nv, stubs
        b.Save(dst)
        hit = drc(dst)
        for q in todo:
            nv, stubs = q[3], q[4]
            if nv is None:                             # no spot clear of its own net's vias was left: nothing placed
                continue
            items = [nv] + stubs
            bad = any(it.m_Uuid.AsString() in hit for it in items)
            if bad:
                for it in items:
                    b.Remove(it)
                own[nv.GetNetname()] = [e for e in own.get(nv.GetNetname(), []) if e[0] is not nv]
                q[3], q[4] = None, []
            else:
                added += 1
                q[2] = []
    # a last sweep over everything this run changed, until DRC names none of it (a vigil: one pairing via of a16_w1's
    # test run shorted an In3 track and stayed)
    for _ in range(4):
        b.Save(dst)
        hit = drc(dst)
        bad_n = 0
        for q in pending:
            if q[3] is not None and any(it.m_Uuid.AsString() in hit for it in [q[3]] + q[4]):
                for it in [q[3]] + q[4]:
                    b.Remove(it)
                q[3], q[4] = None, []
                added -= 1
                bad_n += 1
        for u in list(kept):
            if u in hit:
                v, w, d = old[u]
                v.SetWidth(w); v.SetDrill(d); kept.discard(u)
                if u in moved:
                    p0, ends, _s = cand[u]
                    v.SetPosition(p0)
                    for t, se in ends:
                        (t.SetStart if se == "s" else t.SetEnd)(p0)
                bad_n += 1
        if not bad_n:
            break
        print("grow_vias: the last sweep undid %d changes DRC named" % bad_n, flush=True)
    left = [q for q in pending if q[3] is None]
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    print("grow_vias: %d second vias added beside lone trunk vias, %d found no room%s" % (
        added, len(left), (": " + ", ".join("%s (%.2f, %.2f)" % (q[0].GetNetname().split("/")[-1],
                                                                   mm(q[0].GetPosition().x) - cx, mm(q[0].GetPosition().y) - cy)
                                            for q in left[:20])) if left else ""), flush=True)
    n_open1 = unconnected(dst)
    print("grow_vias: unconnected items before %d, after %d%s" % (n_open0, n_open1, "" if n_open1 <= n_open0 else
                                                                    "  <- MORE: do not use this board"), flush=True)
    print("grow_vias: -> %s" % dst)


if __name__ == "__main__":
    main()
