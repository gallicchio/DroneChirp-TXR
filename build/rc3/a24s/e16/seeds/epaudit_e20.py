#!/usr/bin/env python3
"""epaudit.py BOARD [BOARD ...] (E20, ECP5 layout agent 25, 2026-12-19; KiCad python): every GND exposed pad, its vias
against its target.

An exposed pad is routing.Router's: an SMD pad of GND, rect or rounded rect, its narrow side 1.5 mm or more (a smaller
GND pad wholly inside one is a piece of it, not counted).  Its vias: the vias whose centre lies on the pad's copper (any
net; a non-GND one is listed), and the footprint's own plated GND holes there.  Its target: routing.Router.ep_vias with four=True and keep=(U201, U301), the
coordinator's 2026-12-01 rule ("four ground vias under every exposed pad that can take them"; U201 / U301 one centre
via, the thermistors): the 0.8 mm grid 0.45 mm in from the edges (nx x ny), and where that is under four and the part
is not kept, the first of 2x2, 1x4, 4x1, 2x3, 3x2 that fits at a pitch from 0.8 down to 0.55 mm with the 0.45 mm vias
0.05 mm inside; the LM76005 buck (Texas_RNP0030B, routes.buck_ep_vias) 3 x 7.  Status: OK at that count (the grid
ep_vias aims at), RULE at four or more (or one, kept) but under the grid, SHORT under the rule.  Smaller GND paddles and tabs (0.75 mm
to 1.5 mm, a U part: routing.tab_vias) are listed after, with their vias only.
Prints one line an exposed pad (SHORT / RULE / OK / EXEMPT: SKIP's parts) and a summary; exit 0."""
import sys, math
import pcbnew

VIA = (0.45, 0.25)
KEEP = ("U201", "U301")
SKIP = ("H", "SH", "TP", "J", "FID")   # exempt: a connector's shield tab and the like (DECISIONS ~21:xx: J1501; rules_check skips them)
BUCK = ("Texas_RNP0030B", 21)
TAB_MIN = 0.75


def target(ref, fpname, hw, hh, pitch=0.8, inset=0.45):
    if fpname.startswith(BUCK[0]):
        return BUCK[1], "buck 3x7"
    nx = max(1, int((2 * hw - 2 * inset) / pitch) + 1)
    ny = max(1, int((2 * hh - 2 * inset) / pitch) + 1)
    if nx * ny >= 4 or ref in KEEP:
        return nx * ny, "%dx%d grid%s" % (nx, ny, ", kept" if ref in KEEP and nx * ny < 4 else "")
    for p_ in (0.8, 0.75, 0.7, 0.65, 0.6, 0.55):
        for ax, ay in ((2, 2), (1, 4), (4, 1), (2, 3), (3, 2)):
            if (ax - 1) * p_ + VIA[0] + 0.1 <= 2 * hw + 1e-9 and (ay - 1) * p_ + VIA[0] + 0.1 <= 2 * hh + 1e-9:
                return ax * ay, "%dx%d at %.2f" % (ax, ay, p_)
    return nx * ny, "%dx%d grid (four do not fit)" % (nx, ny)


def audit(path):
    b = pcbnew.LoadBoard(path)
    vias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
    rows, tabs = [], []
    for fp in b.GetFootprints():
        pads = list(fp.Pads())
        big = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() == "GND"
               and min(pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).x), pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).y)) >= 1.5
               and p.GetShape(pcbnew.F_Cu) in (pcbnew.PAD_SHAPE_RECTANGLE, pcbnew.PAD_SHAPE_ROUNDRECT)]
        for p in pads:
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or p.GetNetname() != "GND":
                continue
            sz = p.GetSize(pcbnew.F_Cu)
            w, h = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
            side = "B.Cu" if p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu) else "F.Cu"   # (GetLayer: F.Cu for both)
            on = [v for v in vias if p.HitTest(v.GetPosition(), 0)]
            # the footprint's own plated GND holes inside the pad count too (the LFCV-1450+'s centre pad has four)
            fpv = sum(1 for q in pads if q is not p and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                      and q.GetNetname() == "GND" and p.HitTest(q.GetPosition(), 0))
            gnd = sum(1 for v in on if v.GetNetname() == "GND") + fpv
            other = ["%s (%.2f, %.2f)" % (v.GetNetname(), pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y))
                     for v in on if v.GetNetname() != "GND"]
            pos = p.GetPosition()
            where = "%s (%.2f, %.2f) %s" % (p.GetNumber() or "-", pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), side)
            if p in big:
                t, how = target(fp.GetReference(), str(fp.GetFPID().GetLibItemName()), w / 2, h / 2)
                rule = 1 if fp.GetReference() in KEEP else min(4, t)
                st = "OK" if gnd >= t else ("RULE" if gnd >= rule else "SHORT")
                if fp.GetReference().startswith(SKIP):
                    st = "EXEMPT"
                rows.append((st, fp.GetReference(), fp.GetValue()[:22], w, h, gnd, t, how + (", %d the footprint's" % fpv if fpv else ""), where, other, rule))
            elif min(w, h) >= TAB_MIN and fp.GetReference().startswith("U") and not any(
                    q is not p and q.HitTest(pos, 0) for q in big):
                tabs.append((fp.GetReference(), fp.GetValue()[:22], w, h, gnd, where))
    print("== %s" % path)
    order = {"SHORT": 0, "RULE": 1, "OK": 2, "EXEMPT": 3}
    for st, ref, val, w, h, gnd, t, how, where, other, rule in sorted(rows, key=lambda r: (order[r[0]], r[1], r[8])):
        print("  %-5s %-7s %-22s %4.2f x %4.2f  vias %2d / %2d (rule %d; %s)  pad %s%s" % (
            st, ref, val, w, h, gnd, t, rule, how, where,
            ("; OTHER-NET VIAS: " + ", ".join(other)) if other else ""))
    for ref, val, w, h, gnd, where in sorted(tabs):
        print("  tab   %-7s %-22s %4.2f x %4.2f  vias %2d       pad %s" % (ref, val, w, h, gnd, where))
    n = {k: sum(1 for r in rows if r[0] == k) for k in order}
    print("  summary: %d exposed pads on %d parts: %d OK, %d RULE (four or more, under the grid), %d EXEMPT, %d SHORT (under "
          "four, or one where kept) on %d parts; vias %d, grid targets %d; %d smaller paddles / tabs" % (
              len(rows), len(set(r[1] for r in rows)), n["OK"], n["RULE"], n["EXEMPT"], n["SHORT"],
              len(set(r[1] for r in rows if r[0] == "SHORT")), sum(r[5] for r in rows), sum(r[6] for r in rows), len(tabs)))


if __name__ == "__main__":
    for p in sys.argv[1:]:
        audit(p)
