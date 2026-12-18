"""marker.py BOARD OUT.json [--at X Y R] [--nofill]  (E7b, agent 23f, 2026-12-18; KiCad Python, pinned with taskset)
Runs KiCad's own DRC through pcbnew (zone refill first, as kicad-cli --refill-zones does, then pcbnew.WriteDRCReport),
then reads the markers it left on the board: for each connection_width marker (or every marker with --all) its
position, layer, message, the items it names (resolved by UUID: type, net, layer, endpoints, width) and the shapes
KiCad drew for it (PCB_MARKER.GetShapes: what it measured).  --at X Y R keeps the markers within R mm of (X, Y).
The board file is only read."""
import sys, json, math, pcbnew
a = sys.argv[1:]
board_path, out = a[0], a[1]
at = (float(a[a.index("--at") + 1]), float(a[a.index("--at") + 2]), float(a[a.index("--at") + 3])) if "--at" in a else None
b = pcbnew.LoadBoard(board_path)
if "--nofill" not in a:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = lambda v: round(pcbnew.ToMM(v), 4)
pt = lambda p: (mm(p.x), mm(p.y))
rep = out + ".rpt"
ok = pcbnew.WriteDRCReport(b, rep, pcbnew.EDA_UNITS_MM, True)
def desc(it):
    d = {"class": it.GetClass(), "uuid": it.m_Uuid.AsString()}
    for k, f in (("net", lambda: it.GetNetname()), ("layer", lambda: it.GetLayerName()),
                 ("start", lambda: pt(it.GetStart())), ("end", lambda: pt(it.GetEnd())),
                 ("width", lambda: mm(it.GetWidth())), ("pos", lambda: pt(it.GetPosition())),
                 ("parent", lambda: it.GetParentFootprint().GetReference() if it.GetParentFootprint() else None),
                 ("pad", lambda: it.GetNumber() if it.GetClass() == "PAD" else None),
                 ("zone", lambda: it.GetZoneName() if it.GetClass() == "ZONE" else None)):
        try:
            v = f()
            if v not in (None, ""):
                d[k] = v
        except Exception:
            pass
    return d
res = []
for m in b.Markers():
    rc = m.GetRCItem()
    try:
        key = rc.GetSettingsKey()
    except Exception as e:
        key = "?"; print("RC item has no GetSettingsKey:", type(rc), [n for n in dir(rc) if not n.startswith("_")][:40])
    if key != "connection_width" and "--all" not in a:
        continue
    p = pt(m.GetPosition())
    if at and math.hypot(p[0] - at[0], p[1] - at[1]) > at[2]:
        continue
    r = {"key": key, "pos": p, "layer": m.GetLayerName(), "msg": (rc.GetErrorMessage(True) if hasattr(rc, "GetErrorMessage") else str(m.GetComment()
         if hasattr(m, "GetComment") else "")),
         "severity": int(m.GetSeverity())}
    items = []
    for g in ("GetMainItemID", "GetAuxItemID", "GetAuxItem2ID", "GetAuxItem3ID"):
        if hasattr(rc, g):
            u = getattr(rc, g)()
            if u.AsString() != "00000000-0000-0000-0000-000000000000":
                it = b.ResolveItem(u, True) if hasattr(b, "ResolveItem") else b.GetItem(u)
                items.append(desc(it) if it else {"uuid": u.AsString(), "class": None})
    r["items"] = items
    shapes = []
    try:
        for s in m.GetShapes():
            sd = {"shape": s.SHAPE_T_asString() if hasattr(s, "SHAPE_T_asString") else str(s.GetShape()),
                  "start": pt(s.GetStart()), "end": pt(s.GetEnd()), "width": mm(s.GetWidth())}
            shapes.append(sd)
    except Exception as e:
        shapes.append({"error": repr(e)})
    r["shapes"] = shapes
    res.append(r)
json.dump({"board": board_path, "report_ok": bool(ok), "markers_total": len(list(b.Markers())), "kept": res},
          open(out, "w"), indent=1)
print("report_ok", ok, "markers", len(list(b.Markers())), "kept", len(res))
for r in res:
    print(r["key"], r["layer"], r["pos"], r["msg"][:120], "| items:", [(i.get("class"), i.get("net"), i.get("layer"),
          i.get("start"), i.get("end"), i.get("width"), i.get("parent"), i.get("pad")) for i in r["items"]],
          "| shapes:", r["shapes"])
