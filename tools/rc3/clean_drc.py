"""clean_drc.py BOARD OUT --netlist NET [--rounds 12]: the finish's last clean-up against KiCad's own DRC (the coordinator,
2026-12-10; the release bar's "DRC at 0": dry_zv93 had 19 items, all of these kinds).  KiCad's Python.

Each round: the board saved beside OUT with its rules, kicad-cli's DRC (zones refilled, every severity), then
  dangling        every track KiCad calls track_dangling and every via it calls via_dangling is deleted (a stub a step
                  left; a via joined on one layer only: dry_zv93's five ground vias on the cold slot's bridges, where
                  In1 alone has ground)
  zones           two zones of one net on one layer that intersect (zones_intersect) are made one: the second's
                  outline joined to the first's and the second removed (dry_zv93: the two '+5V entry' pours on F.Cu)
  vias            two vias of one net and one layer span whose holes are too close (hole_to_hole, holes_co_located:
                  dry7_zt8a's +2V5_CML pair 0.20 mm apart at (17.0, 59.3) board mm, from routing) are made one (the
                  coordinator, 2026-12-11): the bigger drill (then diameter, then more track ends on it) is kept and
                  the other deleted, when every track end on it lies inside the kept via's pad (no copper moves; a
                  track's end moved onto the kept via grew copper toward S_REF_MON there); exact doubled tracks within
                  1 mm are deleted.  A pair with an end outside that pad is left.
  silk            once, in the first round with a silk item: gen/silk.tidy_silk again (the labels, names and references
                  placed clear or hidden, as gen/board.py's refill step does, after the finish's test points moved),
                  with silk.NAMES from NET (the frozen netlist: BI.NETLIST is hardware/'s, RC2.1's); later rounds clip
                  a footprint's silk polygon that still lies on another part's exposed pad (silk_over_copper; a pin-1
                  mark: dry_zv93's U505 by J801.2) round that pad, MARGIN clear
until DRC lists none of these kinds or a round changes nothing (a dead branch goes one track a round: KiCad names
only its last track dangling).  No copper but the deleted stubs and vias, the merged vias' moved track ends and the
joined zone outline changes.  KiCad's unconnected count, and its count of clearance items (CLEAR), are read each round:
if either grows the round's removals and cut-backs are undone in memory and its items kept from then on.  (A reload
of the saved board for the undo came back as a bare SWIG pointer in the test, with every later call broken.)  Writes OUT (zones refilled); exit 0 when none of these kinds is left, else 1.
"""
import collections
import json
import os
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(M, "tools"))
sys.path.insert(0, (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(M, "gen")))
import kienv  # noqa: E402

KINDS = ("track_dangling", "via_dangling", "zones_intersect", "silk_over_copper", "silk_overlap", "hole_to_hole",
         "holes_co_located")
CLEAR = ("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance")
MARGIN = 0.12                                  # gen/silk.MARGIN
# (pod agent 24, 2026-12-16; the coordinator) DRONECHIRP_CLEAN_END=1: a dangling track's free end is the one KiCad's
# connectivity finds unjoined (CONNECTIVITY_DATA.TestTrackEndpointDangling), not the pos DRC gives (a track's start:
# s510's ESC R512.2 segment, joined at its start, was cut back from that start to the router's via on its middle and
# R512.2 lost its link), and an own-net track's end on its middle (a T joint: s510's THERM_N U505 row, 0.4 mm past the
# joint) is a point to cut back to, like a via or pad.  DRONECHIRP_CLEAN_ITEM_UNDO=1: a round that grew KiCad's
# unconnected count is undone, then its copper edits made again one at a time and each kept unless the board's
# connectivity (in memory) then has more unconnected items than the undone board; the board is checked with DRC after,
# and the whole round undone as before if it still grew (s507: 24 co-located via merges lost with one stub's deletion).
CLEAN_END = os.environ.get("DRONECHIRP_CLEAN_END") == "1"
ITEM_UNDO = os.environ.get("DRONECHIRP_CLEAN_ITEM_UNDO") == "1"
# (pod agent 24, 2026-12-16; the coordinator) DRONECHIRP_CLEAN_CHAIN=1: a dangling track that is deleted takes its whole
# dead chain with it, up to the first joint, in one round (dead_chain: by KiCad's own connectivity, in memory).  KiCad names only a dead branch's last track
# dangling, so it went one track a round: s511's +3V3 staircase at (35.9, 80.7) plan was still 1 track long after 12.
CLEAN_CHAIN = os.environ.get("DRONECHIRP_CLEAN_CHAIN") == "1"
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def opt(a, k, d):
    if k in a:
        i = a.index(k)
        v = a[i + 1]
        del a[i:i + 2]
        return v
    return d


def trim_spot(b, t, at, free=None):
    """(the coordinator, 2026-12-11) a dangling track with a via or pad of its own net on its middle (dry6_zt2s1:
    F9PA_3V3's 9.6 mm B track, a via 0.07 mm off its centre line 1.1 mm from its joined end): the point to cut the
    dangling end back to, the item nearest that end along the track; None when nothing sits on it.  at: the dangling
    end as DRC gives it, mm (the end nearest it)."""
    import math
    s, e = t.GetStart(), t.GetEnd()
    sx, sy, ex, ey = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
    L = math.hypot(ex - sx, ey - sy)
    if L < 0.05:
        return None
    if free is not None:                                 # (agent 24, CLEAN_END) the end connectivity finds unjoined
        at = free
    if at is not None and math.hypot(at[0] - ex, at[1] - ey) < math.hypot(at[0] - sx, at[1] - sy):
        sx, sy, ex, ey = ex, ey, sx, sy                  # (sx, sy) is the dangling end
    ux, uy = (ex - sx) / L, (ey - sy) / L
    w2 = mm(t.GetWidth()) / 2
    best = None
    pts = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in b.GetTracks()
           if v.GetClass() == "PCB_VIA" and v.GetNetCode() == t.GetNetCode() and v.IsOnLayer(t.GetLayer())]
    pts += [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for fp in b.GetFootprints() for p in fp.Pads()
            if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer())]
    if free is not None:                                 # (agent 24, CLEAN_END) own-net track ends on it: T joints
        for u in b.GetTracks():
            if u.GetClass() == "PCB_TRACK" and u.m_Uuid != t.m_Uuid and u.GetNetCode() == t.GetNetCode() and \
                    u.GetLayer() == t.GetLayer():
                pts += [(mm(u.GetStart().x), mm(u.GetStart().y)), (mm(u.GetEnd().x), mm(u.GetEnd().y))]
    for px, py in pts:
        along = (px - sx) * ux + (py - sy) * uy
        across = abs(-(px - sx) * uy + (py - sy) * ux)
        if 0.05 < along < L - 0.05 and across <= w2 + 0.05 and (best is None or along < best[0]):
            best = (along, px, py, (sx, sy) == (mm(s.x), mm(s.y)))
    return best


def dead_chain(b, t, at, keep=(), gone=()):
    """(pod agent 24, 2026-12-16; DRONECHIRP_CLEAN_CHAIN=1) a dangling track's dead chain, deleted in one round as KiCad's
    own rounds would delete it one track a round: the track is taken off the board, then the next track of its net and
    layer that touches the end it freed is taken off too when KiCad's connectivity (in memory, tracks in pads ignored, as
    DRC's dangling test does) now calls that track dangling at that end, and KiCad's unconnected count stays as it was
    with the track gone; then on from that track's other end.  It stops at the first track still joined there (the
    joint: a pad, a via, a zone, a branch), or one whose removal would cut a net, which goes back.  The chain's tracks
    stay off the board; a dangling track with no chain behind it is put back (the step deletes it as before).  at: the
    unjoined end, mm.  Returns ([tracks, the dangling one first], the last freed end (x, y) mm, why it stopped)."""
    import math
    net, lay = t.GetNetCode(), t.GetLayer()
    b.BuildConnectivity()
    u0 = b.GetConnectivity().GetUnconnectedCount(True)
    s, e = t.GetStart(), t.GetEnd()
    free = pcbnew.VECTOR2I(FM(at[0]), FM(at[1])) if at is not None else None
    far = s if free is not None and math.hypot(free.x - e.x, free.y - e.y) < math.hypot(free.x - s.x, free.y - s.y) \
        else e
    chain, r, why = [t], t.GetWidth() / 2, "cap"
    b.Remove(t)
    while len(chain) < 500:
        cands = [u for u in b.GetTracks() if u.GetClass() in ("PCB_TRACK", "PCB_ARC") and u.GetNetCode() == net and
                 u.GetLayer() == lay and u.m_Uuid.AsString() not in keep and u.m_Uuid.AsString() not in gone and
                 u.HitTest(far, int(r))]
        b.BuildConnectivity()
        cn = b.GetConnectivity()
        nxt = None
        for u in cands:
            q = pcbnew.VECTOR2I(0, 0)
            if cn.TestTrackEndpointDangling(u, True, q) and math.hypot(q.x - far.x, q.y - far.y) <= u.GetWidth() / 2 + r:
                nxt = (u, q)
                break
        if nxt is None:
            why = "joined" if cands else "no track on"
            break
        u, q = nxt
        b.Remove(u)
        b.BuildConnectivity()
        if b.GetConnectivity().GetUnconnectedCount(True) > u0:
            b.Add(u)
            why = "would cut a net"
            break
        chain.append(u)
        us, ue = u.GetStart(), u.GetEnd()
        far = ue if math.hypot(q.x - us.x, q.y - us.y) < math.hypot(q.x - ue.x, q.y - ue.y) else us
        r = u.GetWidth() / 2
    if len(chain) == 1:
        b.Add(t)
    b.BuildConnectivity()
    return chain, (mm(far.x), mm(far.y)), why


def merge_vias(b, v1, v2, out=print):
    """(the coordinator, 2026-12-11) two vias of one net and layer span with holes too close made one: the items removed
    (for the round's undo), or None when the pair is left.  The other via is deleted only when every track end on it
    lies inside the kept via's pad on that track's layer, so those tracks stay joined where they are; no copper moves,
    and exact doubles of a track within 1 mm are deleted."""
    import math
    if v1.GetNetCode() != v2.GetNetCode() or v1.TopLayer() != v2.TopLayer() or v1.BottomLayer() != v2.BottomLayer():
        return None
    def ends(v):
        p = v.GetPosition()
        return [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == v.GetNetCode()
                and p in (t.GetStart(), t.GetEnd())]
    def rank(v):
        return (v.GetDrillValue(), v.GetWidth(pcbnew.F_Cu), len(ends(v)))
    keep, drop = (v1, v2) if rank(v1) >= rank(v2) else (v2, v1)
    kp, dp = keep.GetPosition(), drop.GetPosition()
    d = math.hypot(mm(kp.x - dp.x), mm(kp.y - dp.y))
    name = keep.GetNetname().split("/")[-1]
    for t in ends(drop):
        if d >= mm(keep.GetWidth(t.GetLayer())) / 2 - 0.01:
            out("  vias: %s vias at (%.2f, %.2f) and (%.2f, %.2f), %.2f mm apart: a %s track end on the one to go is "
                "outside the kept via's pad, left" % (name, mm(kp.x), mm(kp.y), mm(dp.x), mm(dp.y), d, t.GetLayerName()))
            return None
    b.Remove(drop)
    gone, seen = [drop], set()
    for t in list(b.GetTracks()):
        if t.GetClass() != "PCB_TRACK" or t.GetNetCode() != keep.GetNetCode():
            continue
        s_, e_ = t.GetStart(), t.GetEnd()
        if min(math.hypot(mm(s_.x - kp.x), mm(s_.y - kp.y)), math.hypot(mm(e_.x - kp.x), mm(e_.y - kp.y))) > 1.0:
            continue                                     # only the merge's own neighbourhood
        key = (t.GetLayer(), t.GetWidth(), tuple(sorted([(s_.x, s_.y), (e_.x, e_.y)])))
        if key in seen:
            b.Remove(t)
            gone.append(t)
        else:
            seen.add(key)
    out("  vias: %s via at (%.2f, %.2f) deleted beside (%.2f, %.2f), %.2f mm away (%.2f/%.2f kept; its %d track ends "
        "inside the kept pad), %d doubled tracks deleted" % (name, mm(dp.x), mm(dp.y), mm(kp.x), mm(kp.y), d,
                                                            mm(keep.GetWidth(pcbnew.F_Cu)), mm(keep.GetDrillValue()),
                                                            len(ends(keep)), len(gone) - 1))
    return gone


def redo_items(b, groups, keep):
    """(pod agent 24, 2026-12-16; DRONECHIRP_CLEAN_ITEM_UNDO=1) a grown round, already undone: its copper edits made
    again one at a time, each undone again (its items kept from then on) when KiCad's connectivity, in memory, then
    counts more unconnected items than the undone board did.  The rest are taken out of keep.  Returns the edits made
    again, [(uuids, ops)]."""
    b.BuildConnectivity()
    u0 = b.GetConnectivity().GetUnconnectedCount(True)
    redone, back = [], []
    for uu, ops in groups:
        for op in ops:
            b.Remove(op[1]) if op[0] == "add" else (op[1].SetStart(op[4]) if op[2] else op[1].SetEnd(op[4]))
        b.BuildConnectivity()
        u = b.GetConnectivity().GetUnconnectedCount(True)
        if u > u0:
            for op in reversed(ops):
                b.Add(op[1]) if op[0] == "add" else (op[1].SetStart(op[3]) if op[2] else op[1].SetEnd(op[3]))
            back.append(uu)
            it = ops[0][1]
            p = it.GetPosition()
            print("  item undo: %s %s at (%.2f, %.2f): unconnected %d -> %d, undone and kept" % (
                it.GetClass(), it.GetNetname().split("/")[-1], mm(p.x), mm(p.y), u0, u))
        else:
            redone.append((uu, ops))
            keep -= uu
    print("clean_drc: item undo: %d of %d edits made again, %d undone and kept" % (len(redone), len(groups), len(back)))
    return redone


def drc(path, clear=False):
    """(violations of KINDS, KiCad's unconnected count[, its count of CLEAR items])"""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(path)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    r = [v for v in d.get("violations", []) if v.get("type") in KINDS], len(d.get("unconnected_items", []))
    return r + (sum(v.get("type") in CLEAR for v in d.get("violations", [])),) if clear else r


# (the coordinator, 2026-12-12) every round's item map is held for the whole run.  On a24s_e8's 14_cav board round 4
# crashed: a +3V3 track's proxy came back with a bare SWIG m_Uuid.  Round 3 had removed its neighbour on the same stub;
# when round 3's map was dropped, Python freed that removed item (b.Remove hands it to Python), and the free corrupted
# the track still on the board.  Held, nothing removed is ever freed during the run (same board: 8 rounds, unconnected
# 48 -> 48).
HELD = []


def by_uuid(b):
    m = {}
    for t in b.GetTracks():
        m[t.m_Uuid.AsString()] = t
    for z in b.Zones():
        m[z.m_Uuid.AsString()] = z
    for d in b.GetDrawings():
        m[d.m_Uuid.AsString()] = d
    for fp in b.GetFootprints():
        m[fp.m_Uuid.AsString()] = fp
        for it in fp.GraphicalItems():
            m[it.m_Uuid.AsString()] = it.Cast()
        for p in fp.Pads():
            m[p.m_Uuid.AsString()] = p
        for f in fp.GetFields():
            m[f.m_Uuid.AsString()] = f
    return m


def main(a):
    rounds = int(opt(a, "--rounds", "12"))
    netlist = opt(a, "--netlist", None)
    src, out = a[0], a[1]
    b = pcbnew.LoadBoard(src)
    cur = os.path.join(os.path.dirname(os.path.abspath(out)), ".clean_drc_cur.kicad_pcb")
    for ext in ("kicad_pro", "kicad_dru"):
        s = src[:-len("kicad_pcb")] + ext
        if os.path.exists(s):
            subprocess.run(["cp", s, cur[:-len("kicad_pcb")] + ext])
            subprocess.run(["cp", s, out[:-len("kicad_pcb")] + ext])
    silk_done = False
    base = None
    left = []
    keep, last_gone = set(), set()             # dangling items whose deletion broke a net; the last round's deletions
    undo = []
    for rnd in range(1, rounds + 1):
        b.Save(cur)
        viols, unc, ncl = drc(cur, True)
        if base is None:
            base, base_cl = unc, ncl
            print("clean_drc: KiCad's unconnected items at the start: %d; clearance items %d" % (base, base_cl))
        elif unc > base or ncl > base_cl:
            # (the coordinator, 2026-12-11) a deletion of the round before broke a net (dry6_zt2s1: an F9PA_3V3 stub KiCad
            # calls dangling).  That round is undone, its deleted items are kept from now on, and the rounds go on: the
            # other kinds' edits (silk, zones) are made again.  Before, the round was undone and the step stopped, which
            # lost them and exited 2 on a good board.
            print("clean_drc: round %d grew KiCad's unconnected items %d -> %d or clearance items %d -> %d: its %d "
                  "deletions undone and kept from now on" % (rnd - 1, base, unc, base_cl, ncl, len(last_gone)))
            keep |= last_gone
            for op in reversed(undo):          # (the coordinator, 2026-12-11) in memory: no reload
                if op[0] == "add":
                    b.Add(op[1])
                else:
                    op[1].SetStart(op[3]) if op[2] else op[1].SetEnd(op[3])
            redone = redo_items(b, groups, keep) if ITEM_UNDO and groups else []
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            b.Save(cur)
            viols, unc, ncl = drc(cur, True)
            if redone and (unc > base or ncl > base_cl):   # (agent 24, ITEM_UNDO) still grown: the whole round undone
                print("clean_drc: round %d's %d edits made again still grew KiCad's unconnected items %d -> %d or "
                      "clearance items %d -> %d: undone, as the whole round" % (rnd - 1, len(redone), base, unc, base_cl,
                                                                                 ncl))
                for uu, ops in reversed(redone):
                    for op in reversed(ops):
                        b.Add(op[1]) if op[0] == "add" else (op[1].SetStart(op[3]) if op[2] else op[1].SetEnd(op[3]))
                    keep |= uu
                pcbnew.ZONE_FILLER(b).Fill(b.Zones())
                b.Save(cur)
                viols, unc, ncl = drc(cur, True)
            if unc > base or ncl > base_cl:    # the undone removals were the round's only copper edits
                b.Save(out)
                print("clean_drc: the undone board has %d unconnected (was %d), %d clearance items (was %d) -> %s" % (
                    unc, base, ncl, base_cl, out))
                return 2
        left = viols
        print("clean_drc: round %d: %s" % (rnd, dict(collections.Counter(v["type"] for v in viols)) or "none"))
        if not viols or all(v["type"] in ("track_dangling", "via_dangling", "hole_to_hole", "holes_co_located") and
                            any(i.get("uuid") in keep for i in v.get("items", [])) for v in viols):
            break
        HELD.append(undo)
        undo = []
        groups = []                            # (agent 24, ITEM_UNDO) each copper edit: (its uuids, its ops)
        items = by_uuid(b)
        HELD.append(items)
        free = {}                              # (agent 24, CLEAN_END) dangling track uuid -> its unjoined end, mm
        if CLEAN_END or CLEAN_CHAIN:
            b.BuildConnectivity()
            cn = b.GetConnectivity()
            for v in viols:
                for i in v.get("items", []) if v["type"] == "track_dangling" else []:
                    it = items.get(i.get("uuid"))
                    if it is not None and it.GetClass() == "PCB_TRACK":
                        q = pcbnew.VECTOR2I(0, 0)
                        if cn.TestTrackEndpointDangling(it, False, q):
                            free[i.get("uuid")] = (mm(q.x), mm(q.y))
        edits = 0
        gone = set()
        last_gone = set()
        for v in viols:
            k = v["type"]
            its = [items.get(i.get("uuid")) for i in v.get("items", [])]
            if k in ("track_dangling", "via_dangling"):
                ats = [(i.get("pos") or {}) for i in v.get("items", [])]
                for it, at in zip(its, ats):
                    if it is not None and it.m_Uuid.AsString() not in gone and it.m_Uuid.AsString() not in keep:
                        p = it.GetPosition()
                        cut = trim_spot(b, it, (at["x"], at["y"]) if "x" in at else None,
                                        free.get(it.m_Uuid.AsString()) if CLEAN_END else None) \
                            if it.GetClass() == "PCB_TRACK" else None
                        if cut is not None:                 # cut back to the via or pad on its middle, not deleted
                            q = pcbnew.VECTOR2I(FM(cut[1]), FM(cut[2]))
                            undo.append(("pt", it, cut[3], pcbnew.VECTOR2I(it.GetStart()) if cut[3]
                                         else pcbnew.VECTOR2I(it.GetEnd())))
                            groups.append(({it.m_Uuid.AsString()}, [undo[-1] + (q,)]))
                            it.SetStart(q) if cut[3] else it.SetEnd(q)
                            print("  %s: PCB_TRACK %s at (%.2f, %.2f): cut back %.2f mm to its own net's item at "
                                  "(%.2f, %.2f)" % (k, it.GetNetname().split("/")[-1], mm(p.x), mm(p.y), cut[0],
                                                     cut[1], cut[2]))
                            gone.add(it.m_Uuid.AsString())
                            last_gone.add(it.m_Uuid.AsString())
                            edits += 1
                            continue
                        if CLEAN_CHAIN and it.GetClass() in ("PCB_TRACK", "PCB_ARC"):
                            fe = free.get(it.m_Uuid.AsString()) or ((at["x"], at["y"]) if "x" in at else None)
                            chain, jat, jkind = dead_chain(b, it, fe, keep, gone)
                            if len(chain) > 1:            # (agent 24, CLEAN_CHAIN) the dead chain, as one edit (off already)
                                print("  %s: PCB_TRACK %s at (%.2f, %.2f): dead chain of %d tracks (%.2f mm) deleted "
                                      "up to (%.2f, %.2f) (%s)" % (
                                          k, it.GetNetname().split("/")[-1], mm(p.x), mm(p.y), len(chain),
                                          sum(mm(c.GetLength()) for c in chain), jat[0], jat[1], jkind))
                                ops = []
                                for c in chain:
                                    gone.add(c.m_Uuid.AsString())
                                    last_gone.add(c.m_Uuid.AsString())
                                    undo.append(("add", c))
                                    ops.append(undo[-1])
                                groups.append((set(c.m_Uuid.AsString() for c in chain), ops))
                                edits += 1
                                continue
                        print("  %s: %s %s at (%.2f, %.2f) deleted" % (k, it.GetClass(), it.GetNetname().split("/")[-1],
                                                                     mm(p.x), mm(p.y)))
                        gone.add(it.m_Uuid.AsString())
                        last_gone.add(it.m_Uuid.AsString())
                        b.Remove(it)
                        undo.append(("add", it))
                        groups.append(({it.m_Uuid.AsString()}, [undo[-1]]))
                        edits += 1
            elif k in ("hole_to_hole", "holes_co_located"):
                vs = [it for it in its if it is not None and it.GetClass() == "PCB_VIA"]
                uu = [it.m_Uuid.AsString() for it in vs]
                if len(vs) != 2 or any(u in gone or u in keep for u in uu):
                    continue
                rm = merge_vias(b, vs[0], vs[1])
                if rm:
                    gone |= set(uu)
                    last_gone |= set(uu)
                    undo += [("add", it) for it in rm]
                    groups.append((set(uu), [("add", it) for it in rm]))
                    edits += 1
                else:
                    keep |= set(uu)
            elif k == "zones_intersect":
                z1, z2 = (its + [None, None])[:2]
                if z1 is None or z2 is None or z2.m_Uuid.AsString() in gone or z1.m_Uuid.AsString() in gone:
                    continue
                if z1.GetNetname() != z2.GetNetname() or [int(x) for x in z1.GetLayerSet().Seq()] != [int(x) for x in z2.GetLayerSet().Seq()]:
                    print("  zones_intersect: %s / %s: not one net and layer set, left" % (z1.GetZoneName(), z2.GetZoneName()))
                    continue
                o = z1.Outline()
                a0 = o.Area()
                o.BooleanAdd(z2.Outline())
                o.Simplify()
                print("  zones_intersect: '%s' [%s] joined to its twin (%.2f -> %.2f mm2)" % (
                    z1.GetZoneName(), z1.GetNetname().split("/")[-1], a0 / 1e12, o.Area() / 1e12))
                gone.add(z2.m_Uuid.AsString())
                b.Remove(z2)
                edits += 1
            elif k in ("silk_over_copper", "silk_overlap") and not silk_done:
                import silk
                if netlist:
                    silk.NAMES = silk._names(netlist)
                silk.tidy_silk(b, out=lambda s: print("  silk: " + s))
                silk_done = True
                edits += 1
            elif k == "silk_over_copper" and silk_done:
                shp = [it for it in its if it is not None and isinstance(it, pcbnew.PCB_SHAPE) and
                       it.GetShape() == pcbnew.SHAPE_T_POLY and it.GetParentFootprint() is not None]
                pads = [it for it in its if it is not None and isinstance(it, pcbnew.PAD)]
                for s in shp:
                    for p in pads:
                        if p.GetParentFootprint().GetReference() == s.GetParentFootprint().GetReference():
                            continue
                        hole = pcbnew.SHAPE_POLY_SET()
                        p.TransformShapeToPolygon(hole, s.GetLayer() == pcbnew.F_SilkS and pcbnew.F_Mask or pcbnew.B_Mask,
                                                  FM(MARGIN + s.GetWidth() / 2e6), FM(0.005), pcbnew.ERROR_INSIDE)
                        ps = s.GetPolyShape()
                        a0 = ps.Area()
                        ps.BooleanSubtract(hole)
                        print("  silk_over_copper: %s's silk polygon clipped round %s.%s (%.3f -> %.3f mm2)" % (
                            s.GetParentFootprint().GetReference(), p.GetParentFootprint().GetReference(), p.GetNumber(), a0 / 1e12,
                            ps.Area() / 1e12))
                        if ps.OutlineCount() == 0:
                            s.GetParentFootprint().Remove(s)
                        edits += 1
        if not edits:
            print("clean_drc: round %d: nothing more this step can do" % rnd)
            break
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(out)
    viols, unc = drc(out)
    print("clean_drc: %d items of these kinds left, KiCad's unconnected %d (was %d) -> %s" % (len(viols), unc, base, out))
    for v in viols[:20]:
        print("  left: %s: %s" % (v["type"], " | ".join(i.get("description", "")[:60] for i in v.get("items", []))))
    if unc > base:
        return 2
    return 0 if not viols else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
