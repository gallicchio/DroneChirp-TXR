"""mkcorr.py E11_ROUTED PLAN OUT.json (E17 draft, agent 23f; KiCad Python, reads only): gen/timing_corridors.json.  Per timing
group: E11 s4's routed segments of its nets clipped to the blocker box grown by GROW (the E11-style path there), each a
corridor line (layer, ends, half width = the track's half width + MARGIN); the box (the clipped corridor's bbox + BOX_M:
the change box E16 re-lays inside); anchors: the group's pads on the plan board within ANCH mm of the box (refused if one
moves, as the table's polygons are).  Board frame (KiCad - (30, 97))."""
import sys, json, math, pcbnew
mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 3), round(pcbnew.ToMM(p.y) - 97, 3))
e11 = pcbnew.LoadBoard(sys.argv[1]); plan = pcbnew.LoadBoard(sys.argv[2])
GROW, MARGIN, BOX_M, ANCH = 1.0, 0.0, 1.5, 6.0
STAGES = ["lanes", "power", "plan"]    # every corridor in all three of routes.py's holds (railplan.corridors_hold)
G = {"Q2 lane 1": (["Net-(U103-Q2)", "Net-(U301-CLK)", "Net-(U103-Q2_N)", "Net-(U301-CLK_N)"], (46.70, 93.50, 48.70, 95.30),
                   "HEAT3_S4's layer change (48.00, 94.40) and In2 jog (railplan.rail_pass -> RS.route_power, heat) and its "
                   "companion via (46.75, 94.40) with B/In2 stubs (railplan.trunk_vias -> routes.power_stitch(at=)) on "
                   "E11's In2/F path", STAGES),
     "LOOP1": (["LOOP1_P", "LOOP1_N"], (56.26, 58.96, 61.40, 66.40),
               "+3V3's 0.2 mm B run (railplan.rail_pass -> RS.route_power, pwr at PWR_W) on E11's B path", STAGES),
     "SQ_N": (["SQ_P", "SQ_N", "Net-(U102-OSCinP)", "Net-(U102-OSCinM)"], (41.10, 82.50, 46.20, 89.00),
              "REF_MON_P's lane via (44.90, 85.80) (planned_lanes' search), SQ2_P's B join at x 42.40 from U101.8's fan-out "
              "via (fan + local_first), +3V3_RF's B jog at y 88.4 (power_hops, the searched hop's In4-B-In4 step) on E11's "
              "path to R181.2", STAGES),
     "CLK_SM": (["CLK_SM_P", "SM_CKB", "CLK_SM_N", "SM_CK"], (43.70, 98.70, 45.40, 101.60),
                "HEAT2_S4's In2 run (railplan.rail_pass -> RS.route_power, heat) as E15's re-lay put it (p15c), on the "
                "batch's In2 path; not on it in e13p", STAGES)}
def clip(a, b, box):
    x0, y0, x1, y1 = box; t0, t1 = 0.0, 1.0; dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0: return None
        else:
            r = q / p
            if p < 0: t0 = max(t0, r)
            else: t1 = min(t1, r)
    if t0 > t1: return None
    return [round(a[0] + t0 * dx, 3), round(a[1] + t0 * dy, 3)], [round(a[0] + t1 * dx, 3), round(a[1] + t1 * dy, 3)]
out = {"note": "E17 draft (pod agent 23f, 2026-12-19): timing corridors, each line an obstacle on its own layer (the class "
               "grids and local_copper) while routes.py's three plan stages run (planned_lanes; power_stages; the fan-outs "
               "through railplan.rail_pass to the fast vias), lifted after; build/rc3/a24s/e14/e17/E17_DESIGN.md",
       "corridors": []}
for name, (nets, bb, why, passes) in G.items():
    box = (bb[0] - GROW, bb[1] - GROW, bb[2] + GROW, bb[3] + GROW)
    lines = []
    for t in e11.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if n not in nets or t.GetClass() == "PCB_VIA": continue
        c = clip(mm(t.GetStart()), mm(t.GetEnd()), box)
        if c and math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]) > 0.01:
            lines.append({"net": n, "layer": e11.GetLayerName(t.GetLayer()), "a": c[0], "b": c[1],
                          "hw": round(pcbnew.ToMM(t.GetWidth()) / 2 + MARGIN, 3)})
    xs = [l["a"][0] for l in lines] + [l["b"][0] for l in lines]; ys = [l["a"][1] for l in lines] + [l["b"][1] for l in lines]
    cb = [round(min(xs) - BOX_M, 2), round(min(ys) - BOX_M, 2), round(max(xs) + BOX_M, 2), round(max(ys) + BOX_M, 2)]
    pe = {(f.GetReference(), p.GetNumber()): mm(p.GetPosition()) for f in e11.GetFootprints() for p in f.Pads()
          if p.GetNetname().split("/")[-1] in nets}
    anchors = []
    for f in plan.GetFootprints():
        for p in f.Pads():
            if p.GetNetname().split("/")[-1] in nets:
                x, y = mm(p.GetPosition())
                if cb[0] - ANCH <= x <= cb[2] + ANCH and cb[1] - ANCH <= y <= cb[3] + ANCH:
                    anchors.append([f.GetReference(), p.GetNumber(), x, y])
                    q = pe.get((f.GetReference(), p.GetNumber()))
                    if q is None or math.hypot(q[0] - x, q[1] - y) > 0.05:
                        print("   %s: pad %s.%s at (%.2f, %.2f) in the plan, %s in E11" % (name, f.GetReference(), p.GetNumber(), x, y,
                              "(%.2f, %.2f)" % q if q else "absent"))
    if len(anchors) < 2:                              # none near: the group's two pads nearest the box
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        allp = sorted(([f.GetReference(), p.GetNumber()] + list(mm(p.GetPosition())) for f in plan.GetFootprints()
                       for p in f.Pads() if p.GetNetname().split("/")[-1] in nets), key=lambda a: math.hypot(a[2] - cx, a[3] - cy))
        anchors = allp[:2]
    out["corridors"].append({"name": name, "for": nets, "why": why, "passes": passes,
                             "box": cb, "anchors": anchors[:6], "lines": lines})
    print("%-9s %2d lines (%s), box %s, anchors %s" % (name, len(lines), ",".join(sorted({l["layer"] for l in lines})), cb,
          " ".join("%s.%s" % (a[0], a[1]) for a in anchors[:6])))
json.dump(out, open(sys.argv[3], "w"), indent=1)
