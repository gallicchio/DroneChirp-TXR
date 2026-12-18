"""esc.py BOARD [OUT.json]  (E7b, agent 23f, 2026-12-18; KiCad Python; reads only)
Tracks narrower than the board setup's 0.127 mm against the BGA_FANOUT rule areas, as KiCad's intersectsArea() sees
them (the track's own shape, its width included, against the area's outline): those that touch an area take the
escape rules (track_width, clearance, and with the held patch connection_width, all 0.1 mm); those that touch none
take the board setup's.  Lists the latter (net, layer, ends, width, how far past the area's edge) and counts by
board.  Positions are KiCad page millimetres, as the DRC reports them."""
import sys, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "BGA_FANOUT"]
boxes = []
for z in areas:
    bb = z.Outline().BBox()
    boxes.append((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
def touches(t, z):
    return z.Outline().Collide(pcbnew.SEG(t.GetStart(), t.GetEnd()), int(t.GetWidth() / 2))
def past(x, y):
    d = []
    for (x0, y0, x1, y1) in boxes:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        d.append((dx * dx + dy * dy) ** 0.5)
    return min(d)
narrow, inside, outside = 0, 0, []
widths = collections.Counter()
for t in b.GetTracks():
    if t.GetClass() not in ("PCB_TRACK", "PCB_ARC"):
        continue
    w = mm(t.GetWidth())
    if w >= 0.127 - 1e-6:
        continue
    narrow += 1; widths[round(w, 4)] += 1
    if any(touches(t, z) for z in areas):
        inside += 1
        continue
    s, e = t.GetStart(), t.GetEnd()
    sx, sy, ex, ey = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
    outside.append({"net": t.GetNetname(), "layer": t.GetLayerName(), "start": (round(sx, 4), round(sy, 4)),
                    "end": (round(ex, 4), round(ey, 4)), "width": round(w, 4), "len": round(mm(t.GetLength()), 4),
                    "past_mm": round(max(past(sx, sy), past(ex, ey)), 4), "near_mm": round(min(past(sx, sy), past(ex, ey)), 4),
                    "locked": bool(t.IsLocked())})
r = {"board": sys.argv[1], "areas": boxes, "narrow_tracks": narrow, "widths": dict(widths), "touching_area": inside,
     "outside": len(outside), "outside_nets": sorted(set(o["net"] for o in outside)),
     "outside_far": sum(1 for o in outside if o["past_mm"] > 1.05 + 1e-6), "rows": outside}
print("areas", boxes)
print("tracks < 0.127: %d (widths %s); touching a BGA_FANOUT area %d; touching none %d on %d nets; ending > 1.05 mm past"
      " an area %d" % (narrow, dict(widths), inside, len(outside), len(r["outside_nets"]), r["outside_far"]))
for o in sorted(outside, key=lambda o: (o["net"], o["layer"])):
    print("  %-22s %-6s %s-%s w%.3f len %.3f near %.3f past %.3f%s" % (o["net"], o["layer"], o["start"], o["end"],
          o["width"], o["len"], o["near_mm"], o["past_mm"], " locked" if o["locked"] else ""))
if len(sys.argv) > 2:
    json.dump(r, open(sys.argv[2], "w"), indent=1)
