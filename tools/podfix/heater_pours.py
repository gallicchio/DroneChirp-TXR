"""heater_pours.py IN OUT [Q50x,...] -- (Pod fix agent 7, 2026-11-27, RC2.1) the heater pass transistors' collector
pours on B.Cu: one zone per Q501-Q504 on its collector net Net-(Q50x-C), outlined in POURS below, then every zone
refilled.  KiCad's python; IN needs its .kicad_pro/.kicad_dru beside it (the refill uses the board's rules).

Each pour is a small power-entry pour after gen/routes.py's: priority 3 (over the GND fills' 0), 0.2 mm clearance,
0.2 mm minimum width, pads joined solid (the tab's heat), islands removed (a sliver cut off by a via is no pour).
The outlines keep to free B.Cu by hand (Pod fix agent 7's site notes in docs/LAYOUT.md); the fill backs off every
other net by the board's rules, and the launches' and fast vias' antipad rule areas keep it out.  A zone already
named "Q50x collector" is replaced, so the pass can be rerun.  tools/podfix/heater_tj.sh gives each pour's Tj."""
import sys, os, re
import pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
# board mm (x right, y down from the board's top-left corner); see docs/LAYOUT.md, Pod fix agent 7's state
POURS = {
    # Q502 (31.0, 135.5), tab x 33.15-35.15, y 133.6-137.4: free GND fill to the east, above the SMA slot (y 141.3),
    # below Net-(R518-Pad2) and R519 (y <= 129.8)
    "Q501": [(53.4, 50.6), (66.4, 50.6), (66.4, 60.0), (53.4, 60.0)],
    "Q502": [(31.2, 130.3), (43.0, 130.3), (43.0, 140.6), (31.2, 140.6)],
    # Q503 (56.5, 133.5), tab x 58.65-60.65, y 131.6-135.4: south and east of the tab, west of OUT B's fence vias
    # (x 65.1), below SPI/ATTB_LE's B.Cu (y <= 130.5), east of PPS_3V3/Net-(C509-Pad2) (x <= 55.2), above the slot
    "Q503": [(55.9, 131.0), (63.4, 131.0), (63.4, 140.6), (55.9, 140.6)],
    # Q504 (5.0, 118.5), rot 90, tab x 3.1-6.9, y 114.35-116.35: south of the GND via row at y 110.8 (bank A's box
    # ends at y 109.5), west of Net-(Q504-B) (x 12.9 and its diagonal), east of SNS_SDA's diagonal, above the pins
    "Q504": [(5.85, 111.4), (12.2, 111.4), (12.2, 115.6), (7.25, 120.4), (1.4, 120.4), (1.4, 115.95)],
}
# Q501 stays where it is (the coordinator's decision (b), 2026-11-27): its pour is carved at run time to keep CARVE mm
# off every fast net's copper (B.Cu tracks and pads, every via) and off every B.Cu rule area (the fast vias' antipads);
# the zone's own 0.2 mm clearance holds for the rest.  Fast: close4.py's FAST_RE (lanes, pairs, legs, taps, clocks, the
# GNSS chain), the RF and DIFF classes, and the loopback chokes' cold ends Net-(L3xx-Pad1).  Its outline is the box it
# may take, x 53.4-66.4, y 50.6-60.0 (y 60 is lane 1's window's edge; LOOP1/INJ1 lie south of it).
CARVE = {"Q501": 0.4}
FAST_RE = re.compile(r"(^|/)(TX\d|RX\d|LOOP\d|REFCLK|P2C_CLK|INJ\d|CLK_|SQ_|REF_OUT|FFQ|G[01]_|ROW_|TAP|LO_|"
                     r"OUT_[AB]|BAL|Net-\(U10[2-4]-|Net-\(U[2-3]0\d-Q|Net-\(L2[0-9][0-9]-Pad2|Net-\(C[2-3]\d\d-Pad|Net-\(L3\d\d-Pad1)")


def fast(ni):
    return bool(FAST_RE.search(ni.GetNetname())) or ni.GetNetClassName() in ("RF", "DIFF")
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else sorted(POURS)
b = BF.load(sys.argv[1])
pcbnew.KIID.SeedGenerator(5021)     # the new zones' uuids, the same each run (gen/board.py seeds 4881)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + O), pcbnew.FromMM(y + O))
old = [z for z in b.Zones() if z.GetZoneName().split(" collector")[0] in ONLY and " collector" in z.GetZoneName()]
for z in old:
    b.Remove(z)
gnd = b.FindNet("GND").GetNetCode()
rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.IsOnLayer(pcbnew.B_Cu)]
for q in ONLY:
    net = b.FindNet("Net-(%s-C)" % q)
    if net is None:
        raise SystemExit("no net Net-(%s-C)" % q)
    ol = pcbnew.SHAPE_POLY_SET()
    ol.NewOutline()
    for x, y in POURS[q]:
        ol.Append(P(x, y))
    if q in CARVE:
        # carved 0.02 mm wider than the rule: the arcs' polygons otherwise leave the fill 0.396-0.398 mm off
        cut, c, err = pcbnew.SHAPE_POLY_SET(), pcbnew.FromMM(CARVE[q] + 0.02), pcbnew.FromMM(0.005)
        for t in b.GetTracks():
            if not fast(t.GetNet()) or not (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu):
                continue
            t.TransformShapeToPolygon(cut, pcbnew.B_Cu, c, err, pcbnew.ERROR_OUTSIDE)
        for f in b.GetFootprints():
            for pd in f.Pads():
                if fast(pd.GetNet()) and pd.IsOnLayer(pcbnew.B_Cu):
                    pd.TransformShapeToPolygon(cut, pcbnew.B_Cu, c, err, pcbnew.ERROR_OUTSIDE)
        for r in rules:
            a = r.Outline().CloneDropTriangulation()
            a.Inflate(c, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, err)
            cut.BooleanAdd(a)
        ol.BooleanSubtract(cut)
        ol.Simplify()
        print("%s: outline carved %.2f mm off the fast nets' copper and the antipads: %d piece(s), %.1f mm2" % (
            q, CARVE[q], ol.OutlineCount(), ol.Area() / 1e12))
    # a zone's outline is saved as one polygon with no holes (KiCad drops further outlines and holes on save), so
    # each piece is its own zone, its holes joined to its edge by zero-width slits (Fracture), as KiCad's own fills are
    # (a carved piece that meets none of the net's own copper is dropped: it would be isolated copper)
    own = [t.GetEffectiveShape(pcbnew.B_Cu) for t in b.GetTracks() if t.GetNetCode() == net.GetNetCode() and
           (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu)]
    own += [pd.GetEffectiveShape(pcbnew.B_Cu) for f in b.GetFootprints() for pd in f.Pads()
            if pd.GetNetCode() == net.GetNetCode() and pd.IsOnLayer(pcbnew.B_Cu)]
    pieces = []
    for k in range(ol.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET(ol.UnitSet(k))
        if one.Area() / 1e12 < 1.0 or not any(one.Collide(sh, 0) for sh in own):
            continue
        one.Fracture()
        pieces.append(one)
    for k, one in enumerate(pieces):
        z = pcbnew.ZONE(b)
        z.SetLayer(pcbnew.B_Cu)
        z.SetNet(net)
        z.SetAssignedPriority(3)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName("%s collector" % q + (" %d" % (k + 1) if k else ""))
        z.SetOutline(one)
        one.thisown = 0         # the zone keeps the outline: Python must not free it (a later fill read freed memory)
        b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
BF.save(b, sys.argv[2])
for q in ONLY:
    zs = [z for z in b.Zones() if z.GetZoneName().startswith(q + " collector")]
    fp = pcbnew.SHAPE_POLY_SET()
    for z in zs:
        fp.BooleanAdd(z.GetFilledPolysList(pcbnew.B_Cu))
    print("%s collector: %.1f mm2 filled in %d piece(s), %d zone(s)" % (q, fp.Area() / 1e12, fp.OutlineCount(), len(zs)))
    if q in CARVE:              # the check: nothing fast, and no antipad, within CARVE of the fill
        lim, bad = pcbnew.FromMM(CARVE[q]), []
        for t in b.GetTracks():
            if fast(t.GetNet()) and (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu) and \
                    fp.Collide(t.GetEffectiveShape(pcbnew.B_Cu), lim):
                bad.append(t.GetNetname().split("/")[-1])
        for f in b.GetFootprints():
            for pd in f.Pads():
                if fast(pd.GetNet()) and pd.IsOnLayer(pcbnew.B_Cu) and fp.Collide(pd.GetEffectiveShape(pcbnew.B_Cu), lim):
                    bad.append("%s.%s" % (f.GetReference(), pd.GetNumber()))
        for r in rules:
            ro = r.Outline()
            for k in range(ro.OutlineCount()):
                if fp.Collide(ro.COutline(k), lim):
                    bad.append("rule area " + r.GetZoneName())
        print("%s collector: %s" % (q, "nothing fast and no antipad within %.2f mm of the fill" % CARVE[q] if not bad
                                    else "WITHIN %.2f mm: %s" % (CARVE[q], ", ".join(sorted(set(bad))))))
