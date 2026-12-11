"""clean_drc.py BOARD OUT --netlist NET [--rounds 12]: the finish's last clean-up against KiCad's own DRC (the coordinator,
2026-12-10; the release bar's "DRC at 0": dry_zv93 had 19 items, all of these kinds).  KiCad's Python.

Each round: the board saved beside OUT with its rules, kicad-cli's DRC (zones refilled, every severity), then
  dangling        every track KiCad calls track_dangling and every via it calls via_dangling is deleted (a stub a step
                  left; a via joined on one layer only: dry_zv93's five ground vias on the cold slot's bridges, where
                  In1 alone has ground)
  zones           two zones of one net on one layer that intersect (zones_intersect) are made one: the second's
                  outline joined to the first's and the second removed (dry_zv93: the two '+5V entry' pours on F.Cu)
  silk            once, in the first round with a silk item: gen/silk.tidy_silk again (the labels, names and references
                  placed clear or hidden, as gen/board.py's refill step does, after the finish's test points moved),
                  with silk.NAMES from NET (the frozen netlist: BI.NETLIST is hardware/'s, RC2.1's); later rounds clip
                  a footprint's silk polygon that still lies on another part's exposed pad (silk_over_copper; a pin-1
                  mark: dry_zv93's U505 by J801.2) round that pad, MARGIN clear
until DRC lists none of these kinds or a round changes nothing (a dead branch goes one track a round: KiCad names
only its last track dangling).  No copper but the deleted stubs and vias and the
joined zone outline changes.  KiCad's unconnected count is read each round: if it grows the round is undone and the
step stops (exit 2).  Writes OUT (zones refilled); exit 0 when none of these kinds is left, else 1.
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
sys.path.insert(0, os.path.join(M, "gen"))
import kienv  # noqa: E402

KINDS = ("track_dangling", "via_dangling", "zones_intersect", "silk_over_copper", "silk_overlap")
MARGIN = 0.12                                  # gen/silk.MARGIN
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def opt(a, k, d):
    if k in a:
        i = a.index(k)
        v = a[i + 1]
        del a[i:i + 2]
        return v
    return d


def trim_spot(b, t, at):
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
    if at is not None and math.hypot(at[0] - ex, at[1] - ey) < math.hypot(at[0] - sx, at[1] - sy):
        sx, sy, ex, ey = ex, ey, sx, sy                  # (sx, sy) is the dangling end
    ux, uy = (ex - sx) / L, (ey - sy) / L
    w2 = mm(t.GetWidth()) / 2
    best = None
    pts = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in b.GetTracks()
           if v.GetClass() == "PCB_VIA" and v.GetNetCode() == t.GetNetCode() and v.IsOnLayer(t.GetLayer())]
    pts += [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for fp in b.GetFootprints() for p in fp.Pads()
            if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer())]
    for px, py in pts:
        along = (px - sx) * ux + (py - sy) * uy
        across = abs(-(px - sx) * uy + (py - sy) * ux)
        if 0.05 < along < L - 0.05 and across <= w2 + 0.05 and (best is None or along < best[0]):
            best = (along, px, py, (sx, sy) == (mm(s.x), mm(s.y)))
    return best


def drc(path):
    """(violations of KINDS, KiCad's unconnected count)"""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(path)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    return [v for v in d.get("violations", []) if v.get("type") in KINDS], len(d.get("unconnected_items", []))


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
    for rnd in range(1, rounds + 1):
        b.Save(cur)
        viols, unc = drc(cur)
        if base is None:
            base = unc
            print("clean_drc: KiCad's unconnected items at the start: %d" % base)
        elif unc > base:
            # (the coordinator, 2026-12-11) a deletion of the round before broke a net (dry6_zt2s1: an F9PA_3V3 stub KiCad
            # calls dangling).  That round is undone, its deleted items are kept from now on, and the rounds go on: the
            # other kinds' edits (silk, zones) are made again.  Before, the round was undone and the step stopped, which
            # lost them and exited 2 on a good board.
            print("clean_drc: round %d grew KiCad's unconnected items %d -> %d: its %d deletions undone and kept from now "
                  "on" % (rnd - 1, base, unc, len(last_gone)))
            keep |= last_gone
            b = pcbnew.LoadBoard(prev)
            b.Save(cur)
            viols, unc = drc(cur)
            if unc > base:                     # cannot happen: prev is the board the round before measured
                b.Save(out)
                print("clean_drc: the undone board has %d unconnected (was %d) -> %s" % (unc, base, out))
                return 2
        left = viols
        print("clean_drc: round %d: %s" % (rnd, dict(collections.Counter(v["type"] for v in viols)) or "none"))
        if not viols or all(v["type"] in ("track_dangling", "via_dangling") and
                            all(i.get("uuid") in keep for i in v.get("items", [])) for v in viols):
            break
        prev = cur[:-len(".kicad_pcb")] + ".prev.kicad_pcb"
        b.Save(prev)
        items = by_uuid(b)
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
                        cut = trim_spot(b, it, (at["x"], at["y"]) if "x" in at else None) \
                            if it.GetClass() == "PCB_TRACK" else None
                        if cut is not None:                 # cut back to the via or pad on its middle, not deleted
                            q = pcbnew.VECTOR2I(FM(cut[1]), FM(cut[2]))
                            it.SetStart(q) if cut[3] else it.SetEnd(q)
                            print("  %s: PCB_TRACK %s at (%.2f, %.2f): cut back %.2f mm to its own net's item at "
                                  "(%.2f, %.2f)" % (k, it.GetNetname().split("/")[-1], mm(p.x), mm(p.y), cut[0],
                                                     cut[1], cut[2]))
                            gone.add(it.m_Uuid.AsString())
                            last_gone.add(it.m_Uuid.AsString())
                            edits += 1
                            continue
                        print("  %s: %s %s at (%.2f, %.2f) deleted" % (k, it.GetClass(), it.GetNetname().split("/")[-1],
                                                                     mm(p.x), mm(p.y)))
                        gone.add(it.m_Uuid.AsString())
                        last_gone.add(it.m_Uuid.AsString())
                        b.Remove(it)
                        edits += 1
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
