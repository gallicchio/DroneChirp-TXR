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
# (sitemap: via_ok over a box, the group's parts and nets left out, as sitescan sees it; args BOARD OUT x0 y0 x1 y1 step)
x0, y0, x1, y1, st = map(float, sys.argv[3:8])
nx, ny = int(round((x1 - x0) / st)) + 1, int(round((y1 - y0) / st)) + 1
out.write("       " + "".join(("%-10d" % int(x0 + i * st)) if abs((x0 + i * st) - round(x0 + i * st)) < 1e-6 else "" if False else "" for i in range(0)) + "\n")
out.write("x0 %.2f step %.2f: R = clear +3V3_RF-filled via spot, o = clear (no +3V3_RF fill), # = blocked\n" % (x0, st))
out.write("       " + "".join(("|" if abs((x0 + i * st) - round(x0 + i * st)) < 1e-6 else " ") for i in range(nx)) + "\n")
for j in range(ny):
    y = y0 + j * st
    out.write("%7.2f " % y + "".join({"R": "R", "o": "o", "": "#"}[via_ok(x0 + i * st, y)] for i in range(nx)) + "\n")
