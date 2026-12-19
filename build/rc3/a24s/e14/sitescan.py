"""sitescan.py BOARD OUT.txt (E14, agent 23f, 2026-12-19; KiCad Python, reads only; page mm): a site search for U1405
(ADL5904, B) on the batch's plan.  Every centre on a 0.2 mm grid and every rotation (0/90/180/270) whose pin 1 (DCLK_IN)
lies within REACH of DCLK_T's planned via (the 5 GHz input's start on B) is scored:
  - courtyard: U1405's courtyard against every other B part's courtyard, the group's own parts left out;
  - pads: U1405's B pads against fixed B copper (0.16 mm), the group's nets and parts left out;
  - paddle: fixed copper on any inner layer inside the paddle (its vias pierce every layer): count of items;
  - pocket: a 0.3/0.15 +3V3_RF via spot (clear of fixed copper on every layer, 0.16 mm, 0.25 mm hole to hole, and on a
    +3V3_RF fill) in the VPOS pocket: 0.35-1.30 mm outward of the VPOS row (pins 5-8), between pin 5 and pin 8;
  - pin 14: the nearest such spot to pin 14 outside the chip;
  - DCLK_IN: pin 1 to DCLK_T's via, straight line (today's 3.9 mm through C1434 is the bar: no worse).
Fixed copper: everything but the group's parts (U1405 C1436 R1431 C1435 C1437 R1432 C1434 R1430) and its nets
(DCLK_DECL DCLK_CRMS DCLK_DECLR DCLK_VINM DET_CLK DCLK_IN +3V3_RF); DCLK_T's planned copper (R1429.2's via) stays fixed."""
import sys, math, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); out = open(sys.argv[2], "w")
MOVE_NETS = {"DCLK_DECL", "DCLK_CRMS", "DCLK_DECLR", "DCLK_VINM", "DET_CLK", "DCLK_IN", "+3V3_RF"}
MOVE_REFS = {"U1405", "C1436", "R1431", "C1435", "C1437", "R1432", "C1434", "R1430", "C1438"}   # (C1438: U1405's 100 nF)
import os
EXTRA = set(filter(None, os.environ.get("EXTRA_MOVE", "").split(",")))   # neighbours allowed to move (their pads and courtyards left out)
MOVE_REFS |= EXTRA
REACH = 4.0
VR, VD, CL = 0.15, 0.075, 0.16
short = lambda n: n.split("/")[-1]
cu = list(b.GetEnabledLayers().CuStack())
BIN = 1.0
def bkey(x, y): return (int(math.floor(x / BIN)), int(math.floor(y / BIN)))
bins = {}
def put(item, kind, L):
    bb = item.GetBoundingBox()
    for i in range(int(math.floor(mm(bb.GetLeft()) / BIN)) - 1, int(math.floor(mm(bb.GetRight()) / BIN)) + 2):
        for j in range(int(math.floor(mm(bb.GetTop()) / BIN)) - 1, int(math.floor(mm(bb.GetBottom()) / BIN)) + 2):
            bins.setdefault((i, j), []).append((kind, L, item))
U = None; dclk_via = None; crt = []; rf_anchor = []; rf_fixed = []
for f in b.GetFootprints():
    r = f.GetReference()
    if r == "U1405":
        U = f; continue
    if f.GetLayer() == pcbnew.B_Cu and r not in MOVE_REFS:
        try:
            crt.append((r, f.GetCourtyard(pcbnew.B_CrtYd).BBox()))
        except Exception:
            pass
    for p in f.Pads():
        if r not in MOVE_REFS and short(p.GetNetname()) == "+3V3_RF":
            rf_anchor.append((mm(p.GetPosition().x), mm(p.GetPosition().y)))
        if r in MOVE_REFS or short(p.GetNetname()) in MOVE_NETS:
            continue
        for L in cu:
            if p.IsOnLayer(L):
                put(p, "pad", L)
for t in b.GetTracks():
    n = short(t.GetNetname())
    if t.Type() == pcbnew.PCB_VIA_T and n == "DCLK_T":
        dclk_via = (mm(t.GetPosition().x), mm(t.GetPosition().y))
    if n in MOVE_NETS:
        # (+3V3_RF vias within 0.9 mm of a part that stays, e.g. U104.5's supply via 0.74 mm below the pin (revb_plan
        # u104_supply), are fixed: they stand wherever U1405 goes)
        if n == "+3V3_RF" and t.Type() == pcbnew.PCB_VIA_T:
            vx, vy = mm(t.GetPosition().x), mm(t.GetPosition().y)
            if any(math.hypot(vx - ax, vy - ay) < 0.9 for ax, ay in rf_anchor):
                put(t, "via", None); rf_fixed.append((round(vx, 2), round(vy, 2)))
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if n == "GND":                                 # U1405's paddle vias move with it
            x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
            if 75.9 <= x <= 78.1 and 159.65 <= y <= 161.85:
                continue
        put(t, "via", None)
    else:
        put(t, "seg", t.GetLayer())
fills = [z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea() and short(z.GetNetname()) == "+3V3_RF"]
_vc = {}
def via_ok(x, y):
    x, y = round(x * 20) / 20, round(y * 20) / 20        # (snapped to 0.05 mm)
    k = (x, y)
    if k in _vc:
        return _vc[k]
    c = pcbnew.VECTOR2I(MM(x), MM(y)); res = "o"
    for kind, L, it in bins.get(bkey(x, y), []):
        ib = it.GetBoundingBox()
        if mm(ib.GetLeft()) > x + 0.6 or mm(ib.GetRight()) < x - 0.6 or mm(ib.GetTop()) > y + 0.6 or mm(ib.GetBottom()) < y - 0.6:
            continue
        if kind == "via":
            vx, vy = mm(it.GetPosition().x), mm(it.GetPosition().y)
            d = math.hypot(vx - x, vy - y)
            same = short(it.GetNetname()) == "+3V3_RF"
            if (not same and d < VR + mm(it.GetWidth(pcbnew.F_Cu)) / 2 + CL) or d < VD + mm(it.GetDrillValue()) / 2 + 0.25:
                res = ""; break
        elif it.GetEffectiveShape(L).Collide(c, MM(VR + CL)):
            res = ""; break
    if res and any(f.Contains(c) for f in fills):
        res = "R"
    _vc[k] = res
    return res
def ep_ok(cx, cy):
    """routing.ep_vias' one paddle via (0.45/0.25) at the centre or 0.1 / 0.15 mm off it, clear of fixed copper of
    other nets than GND on every layer (0.16 mm; 0.25 mm hole to hole)"""
    for ex, ey in ((0, 0), (0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1), (0.15, 0.15), (-0.15, 0.15), (0.15, -0.15), (-0.15, -0.15)):
        x, y = cx + ex, cy + ey; c = pcbnew.VECTOR2I(MM(x), MM(y)); ok = True
        for kind, L, it in bins.get(bkey(x, y), []):
            if short(it.GetNetname()) == "GND":
                continue
            ib = it.GetBoundingBox()
            if mm(ib.GetLeft()) > x + 0.8 or mm(ib.GetRight()) < x - 0.8 or mm(ib.GetTop()) > y + 0.8 or mm(ib.GetBottom()) < y - 0.8:
                continue
            if kind == "via":
                d = math.hypot(mm(it.GetPosition().x) - x, mm(it.GetPosition().y) - y)
                if d < 0.225 + mm(it.GetWidth(pcbnew.F_Cu)) / 2 + CL or d < 0.125 + mm(it.GetDrillValue()) / 2 + 0.25:
                    ok = False; break
            elif it.GetEffectiveShape(L).Collide(c, MM(0.225 + CL)):
                ok = False; break
        if ok:
            return (round(x, 2), round(y, 2))
    return None
def pad_hits(p):
    """fixed B copper of another net within 0.16 mm of U1405's pad p"""
    sh = p.GetEffectiveShape(pcbnew.B_Cu); bb = p.GetBoundingBox(); n = 0; seen = set(); pn = p.GetNetname()
    for i in range(int(math.floor(mm(bb.GetLeft()) / BIN)), int(math.floor(mm(bb.GetRight()) / BIN)) + 1):
        for j in range(int(math.floor(mm(bb.GetTop()) / BIN)), int(math.floor(mm(bb.GetBottom()) / BIN)) + 1):
            for kind, L, it in bins.get((i, j), []):
                if id(it) in seen or not (kind == "via" or L == pcbnew.B_Cu) or it.GetNetname() == pn:
                    continue
                seen.add(id(it))
                o = it.GetEffectiveShape(pcbnew.B_Cu if kind == "via" else L)
                if sh.Collide(o if not hasattr(o, "get") else o.get(), MM(CL)):
                    n += 1
    return n
def inner_in(bbx):
    n = 0; seen = set(); x0, y0, x1, y1 = bbx
    for i in range(int(math.floor(x0 / BIN)), int(math.floor(x1 / BIN)) + 1):
        for j in range(int(math.floor(y0 / BIN)), int(math.floor(y1 / BIN)) + 1):
            for kind, L, it in bins.get((i, j), []):
                if id(it) in seen or kind == "pad" or (kind == "seg" and L in (pcbnew.F_Cu, pcbnew.B_Cu)):
                    continue
                seen.add(id(it)); ib = it.GetBoundingBox()
                if mm(ib.GetRight()) > x0 and mm(ib.GetLeft()) < x1 and mm(ib.GetBottom()) > y0 and mm(ib.GetTop()) < y1:
                    n += 1
    return n
pos0, rot0 = U.GetPosition(), U.GetOrientationDegrees()
P = lambda num: next(p for p in U.Pads() if p.GetNumber() == num)
print("DCLK_T via (page):", dclk_via, "; fixed +3V3_RF vias:", rf_fixed, file=out)
rows = []
# (env SCAN="x0,x1,y0,y1,step,rot[/rot...]" narrows the scan; default: +-8 mm round today's site, 0.2 mm, every rot)
_sc = os.environ.get("SCAN")
if _sc:
    _a = _sc.split(","); _x0, _x1, _y0, _y1, _st = map(float, _a[:5]); ROTS = [int(r) for r in _a[5].split("/")]
    GRID = [(_x0 + i * _st, _y0 + j * _st) for i in range(int(round((_x1 - _x0) / _st)) + 1)
            for j in range(int(round((_y1 - _y0) / _st)) + 1)]
else:
    ROTS = (0, 90, 180, 270); GRID = [(77.0 + i * 0.2, 160.75 + j * 0.2) for i in range(-40, 41) for j in range(-40, 41)]
for rot in ROTS:
    for cx, cy in GRID:
        if True:
            U.SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy))); U.SetOrientationDegrees(rot)
            p1 = P("1"); q1 = (mm(p1.GetPosition().x), mm(p1.GetPosition().y))
            dl = math.hypot(q1[0] - dclk_via[0], q1[1] - dclk_via[1])
            if dl > REACH:
                continue
            cb = U.GetCourtyard(pcbnew.B_CrtYd).BBox()
            ov = [r for r, bb in crt if bb.Intersects(cb)]
            if len(ov) > 2:
                continue
            if ov:
                rows.append((None, None, len(ov), round(dl, 2), rot, round(cx, 2), round(cy, 2), None, None, None, ov)); continue
            ph = sum(pad_hits(p) for p in U.Pads() if p.GetNumber() != "")
            if ph:
                rows.append((None, ph, 0, round(dl, 2), rot, round(cx, 2), round(cy, 2), None, None, None, [])); continue
            # the VPOS row: pins 5..8; outward = away from the chip centre
            v = [(mm(P(n).GetPosition().x), mm(P(n).GetPosition().y)) for n in ("5", "6", "7", "8")]
            mx, my = sum(q[0] for q in v) / 4, sum(q[1] for q in v) / 4
            ox, oy = mx - cx, my - cy; on = math.hypot(ox, oy); ox, oy = ox / on, oy / on
            lx, ly = -oy, ox
            span = [((q[0] - mx) * lx + (q[1] - my) * ly) for q in (v[0], v[3])]
            s0, s1 = min(span) - 0.2, max(span) + 0.2
            pocket = []
            for k in range(int(round((s1 - s0) / 0.1)) + 1):
                s = s0 + k * 0.1
                for d in (0.35, 0.45, 0.55, 0.60, 0.65, 0.70, 0.75, 0.85, 0.95, 1.05, 1.15, 1.30):
                    x, y = mx + lx * s + ox * d, my + ly * s + oy * d
                    cpt = pcbnew.VECTOR2I(MM(x), MM(y))   # clear of U1405's own pads of other nets (real shapes, 0.16 mm)
                    if any(p.GetNumber() != "" and short(p.GetNetname()) != "+3V3_RF" and
                           p.GetEffectiveShape(pcbnew.B_Cu).Collide(cpt, MM(VR + CL)) for p in U.Pads()):
                        continue
                    vk = via_ok(x, y)
                    if vk:
                        pocket.append((vk, round(x, 2), round(y, 2), d))
            q14 = (mm(P("14").GetPosition().x), mm(P("14").GetPosition().y))
            best14 = None
            for a in range(0, 360, 15):
                for d in (0.5, 0.7, 0.9, 1.2, 1.5, 2.0):
                    x, y = q14[0] + d * math.cos(math.radians(a)), q14[1] + d * math.sin(math.radians(a))
                    if math.hypot(x - cx, y - cy) < 1.6:
                        continue
                    cpt = pcbnew.VECTOR2I(MM(x), MM(y))
                    if any(p.GetNumber() != "" and short(p.GetNetname()) != "+3V3_RF" and
                           p.GetEffectiveShape(pcbnew.B_Cu).Collide(cpt, MM(VR + CL)) for p in U.Pads()):
                        continue
                    if via_ok(x, y) == "R" and (best14 is None or d < best14[2]):
                        best14 = (round(x, 2), round(y, 2), d)
            ep = P("17") if any(p.GetNumber() == "17" for p in U.Pads()) else None
            eb = (cx - 1.1, cy - 1.1, cx + 1.1, cy + 1.1)
            pR = [q for q in pocket if q[0] == "R"]
            rows.append(("R" if pR else ("o" if pocket else ""), ph, len(ov), round(dl, 2), rot, round(cx, 2), round(cy, 2), (pR or pocket)[:3], best14,
                         inner_in(eb), ov, ep_ok(cx, cy)))
U.SetPosition(pos0); U.SetOrientationDegrees(rot0)
rows.sort(key=lambda r: ({"R": 0, "o": 1}.get(r[0], 2), r[1] if r[1] is not None else 99, r[2], r[3]))
print("candidates scored: %d; clear (0 pad hits, 0 courtyard overlaps) with an R pocket spot: %d; with only an o spot: %d" % (
    len(rows), sum(1 for r in rows if r[0] == "R"), sum(1 for r in rows if r[0] == "o")), file=out)
print("(columns: pocket R = a +3V3_RF-filled via spot, o = a clear spot with no +3V3_RF fill; extra movers: %s)" % (",".join(sorted(EXTRA)) or "none"), file=out)
print("pocket  padhits  crtyd  dclk_mm  rot  centre  pocket_spots  pin14_spot  paddle_inner_items  overlaps  ep_via_spot", file=out)
for r in rows:
    print(r, file=out)
out.close()
