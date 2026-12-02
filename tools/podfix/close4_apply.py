"""close4_apply.py BOARD PATHS.json OUT [--swap OLD=NEW ...] [--remove REF ...] [--drop-net NET ...] [--renet REF ...] [--track L:x0,y0,x1,y1:W:NET]
[--width L:x0,y0,x1,y1:W:NET]
[--netlist NET]
[--sync-values] [--restore NET=REF.kicad_pcb ...] [--nofill]
-- (Pod fix agent 5) --swap first replaces footprint OLD by NEW as the netlist (default hardware/checks/netlist.net)
gives it: its footprint copied from one of that name on the same side, at OLD's place and turn (or turned 180 degrees),
its pins' nets from the netlist, and every pad within 0.03 mm of OLD's pad on the same net (else it stops).  Then it
lays
close4.py's paths (board mm) on BOARD as tracks and 0.45/0.25 mm through vias of their nets; --restore replaces a net's
tracks and vias with REF's (a small local net a refill broke, e.g. Net-(L286-Pad1) from the freeze); then the zones
are refilled and the board saved as OUT (.kicad_pro/.kicad_dru copied beside it).  A path's via whose copper meets it
on one layer only (a waypoint leg's two legs on the same layer) is left out (Pod fix agent 6).  KiCad's python."""
import sys, os, json, shutil, math
import pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
args = sys.argv[1:]
nofill = "--nofill" in args
args = [a for a in args if a != "--nofill"]
rest = []
while "--restore" in args:
    k = args.index("--restore"); rest.append(args[k + 1]); del args[k:k + 2]
swaps = []
while "--swap" in args:
    k = args.index("--swap"); swaps.append(args[k + 1]); del args[k:k + 2]
NETLIST = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "hardware", "checks", "netlist.net")
if "--netlist" in args:
    k = args.index("--netlist"); NETLIST = args[k + 1]; del args[k:k + 2]
sync = "--sync-values" in args
args = [a for a in args if a != "--sync-values"]
def _multi(flag):
    out = []
    while flag in args:
        k = args.index(flag); out.append(args[k + 1]); del args[k:k + 2]
    return out
removes, renets, dropnets, extra = _multi("--remove"), _multi("--renet"), _multi("--drop-net"), _multi("--track")
widths = _multi("--width")
src, paths, out = args
b = BF.load(src)
for ext in (".kicad_pro", ".kicad_dru"):
    a = os.path.splitext(src)[0] + ext
    if os.path.exists(a) and os.path.abspath(a) != os.path.abspath(os.path.splitext(out)[0] + ext):
        shutil.copy(a, os.path.splitext(out)[0] + ext)
F = pcbnew.FromMM
mm = pcbnew.ToMM
LID = {b.GetLayerName(l): l for l in b.GetEnabledLayers().CuStack()}
nets = b.GetNetsByName()


def net_of(name):
    for n, ni in nets.items():
        if str(n) == name or str(n).split("/")[-1] == name:
            return ni
    raise KeyError(name)


def add_track(ni, layer, a, bb, w):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(F(a[0] + O), F(a[1] + O))); t.SetEnd(pcbnew.VECTOR2I(F(bb[0] + O), F(bb[1] + O)))
    t.SetWidth(F(w)); t.SetLayer(LID[layer]); t.SetNet(ni); b.Add(t)


def add_via(ni, x, y, d=0.45, drill=0.25):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(F(x + O), F(y + O))); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu, F(d)) if hasattr(v, "SetWidth") else None
    try:
        v.SetWidth(F(d))
    except TypeError:
        pass
    v.SetDrill(F(drill)); v.SetNet(ni); b.Add(v)
    return v


def netlist_part(path, ref):
    """(value, footprint name, {field: text}, {pin: net}) of ref in a KiCad netlist"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from sexp import parse, kids, kid, val, head
    root = parse(open(path).read())
    root = next(r for r in root if head(r) == "export")
    comp = None
    for c in kids(kid(root, "components"), "comp"):
        if val(kid(c, "ref")) == ref:
            comp = c
    if comp is None:
        sys.exit("close4_apply: %s is not in %s" % (ref, path))
    fields = {}
    fs = kid(comp, "fields")
    for f in (kids(fs, "field") if fs else []):
        fields[val(kid(f, "name"))] = val(f, 2) if len(f) > 2 else ""
    pins = {}
    for n in kids(kid(root, "nets"), "net"):
        for nd in kids(n, "node"):
            if val(kid(nd, "ref")) == ref:
                pins[val(kid(nd, "pin"))] = val(kid(n, "name"))
    return val(kid(comp, "value")), val(kid(comp, "footprint")).split(":")[-1], fields, pins


for spec in swaps:      # a footprint swap the schematic made (same spot, a new part)
    old_ref, new_ref = spec.split("=")
    old = b.FindFootprintByReference(old_ref)
    if old is None:
        sys.exit("close4_apply: no %s on the board" % old_ref)
    value, fpname, fields, pins = netlist_part(NETLIST, new_ref)
    tmpl = next((f for f in b.GetFootprints() if str(f.GetFPID().GetLibItemName()) == fpname and f.GetLayer() == old.GetLayer()), None)
    if tmpl is None:
        sys.exit("close4_apply: no %s on %s to copy for %s" % (fpname, old.GetLayerName(), new_ref))
    oldpads = [(p.GetNetname(), p.GetPosition()) for p in old.Pads()]
    best = None
    for turn in (0.0, 180.0):
        new = tmpl.Duplicate(False)
        new = pcbnew.Cast_to_FOOTPRINT(new) if hasattr(pcbnew, "Cast_to_FOOTPRINT") else new
        new.SetPosition(old.GetPosition())
        new.SetOrientationDegrees((old.GetOrientationDegrees() + turn) % 360)
        worst = 0.0
        for p in new.Pads():
            net = pins.get(p.GetNumber())
            cand = [q for nn, q in oldpads if nn == net]
            d = min((math.hypot(mm(q.x - p.GetPosition().x), mm(q.y - p.GetPosition().y)) for q in cand), default=9.9)
            worst = max(worst, d)
        if best is None or worst < best[0]:
            best = (worst, turn, new)
    worst, turn, new = best
    if worst > 0.031:      # 0.03 mm asked (an R_0402 pad centre at 0.51 against a C_0402 at 0.48)
        sys.exit("close4_apply: %s -> %s: a pad lands %.3f mm from %s's pad on its net (0.03 allowed)" % (old_ref, new_ref, worst, old_ref))
    new.SetReference(new_ref); new.SetValue(value)
    for fld in new.GetFields():         # the part's order codes from the netlist (--sync-values sets them again)
        if fld.GetName() in ("LCSC", "MPN") and fld.GetName() in fields:
            fld.SetText(fields[fld.GetName()])
    for p in new.Pads():
        net = pins.get(p.GetNumber())
        p.SetNet(b.FindNet(net) if net else b.FindNet(""))
    b.Remove(old); b.Add(new)
    print("close4_apply: %s (%s) -> %s %s %s, turned %+.0f, pads within %.3f mm; pins %s" % (
        old_ref, str(old.GetFPID().GetLibItemName()), new_ref, fpname, value, turn, worst,
        ", ".join("%s=%s" % (k, v.split("/")[-1]) for k, v in sorted(pins.items()))))


for name in dropnets:   # a net the schematic no longer has (or re-drawn from scratch): all its tracks and vias out
    gone = [t for t in b.GetTracks() if t.GetNetname() == name or t.GetNetname().split("/")[-1] == name]
    for t in gone:
        b.Remove(t)
    print("close4_apply: --drop-net %s: %d tracks/vias out" % (name, len(gone)))
for ref in removes:     # a part the schematic dropped: the footprint, then its nets' copper left touching no pad
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        sys.exit("close4_apply: no %s on the board to remove" % ref)
    nets = {p.GetNetname() for p in fp.Pads() if p.GetNetname()}
    b.Remove(fp)
    n_out = 0
    zoned = {z.GetNetname() for z in b.Zones() if not z.GetIsRuleArea()}
    for net in nets:
        if net in zoned:        # a pour can join copper the pad test cannot see: leave that net's copper alone
            print("close4_apply: --remove %s: %s owns a pour; its copper is left as it is" % (ref, net.split("/")[-1]))
            continue
        items = [t for t in b.GetTracks() if t.GetNetname() == net]
        pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
        par = list(range(len(items)))
        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        def touch(x, y):
            for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
                if x.IsOnLayer(L) and y.IsOnLayer(L) and x.GetEffectiveShape(L).Collide(y.GetEffectiveShape(L), 0):
                    return True
            return False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if touch(items[i], items[j]):
                    par[find(i)] = find(j)
        live = {find(i) for i in range(len(items)) if any(touch(items[i], p) for p in pads)}
        for i, t in enumerate(items):
            if find(i) not in live:
                b.Remove(t); n_out += 1
    print("close4_apply: --remove %s: footprint out, %d tracks/vias of %s left touching no pad out" % (
        ref, n_out, ", ".join(sorted(n.split("/")[-1] for n in nets))))
if renets:              # pads' nets from the netlist (a pin the schematic moved to another net)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from sexp import parse, kids, kid, val, head
    root = next(r for r in parse(open(NETLIST).read()) if head(r) == "export")
    pin_net = {}
    for n in kids(kid(root, "nets"), "net"):
        for nd in kids(n, "node"):
            pin_net[(val(kid(nd, "ref")), val(kid(nd, "pin")))] = val(kid(n, "name"))
    for ref in renets:
        fp = b.FindFootprintByReference(ref)
        for p in fp.Pads():
            want = pin_net.get((ref, p.GetNumber()))
            if want and p.GetNetname() != want:
                ni = b.FindNet(want)
                if ni is None:
                    sys.exit("close4_apply: net %s is not on the board" % want)
                print("close4_apply: --renet %s.%s: %s -> %s" % (ref, p.GetNumber(), p.GetNetname().split("/")[-1], want.split("/")[-1]))
                p.SetNet(ni)
for spec in extra:      # --track LAYER:x0,y0,x1,y1:W:NET  (board mm): a planned stub, e.g. U404.8 to pin 9
    L, xy, w, net = spec.split(":", 3)
    x0, y0, x1, y1 = map(float, xy.split(","))
    ni = b.FindNet(net) or next((v for k, v in b.GetNetsByName().items() if str(k).split("/")[-1] == net), None)
    if ni is None:
        sys.exit("close4_apply: --track: no net %s" % net)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(F(x0 + O), F(y0 + O))); t.SetEnd(pcbnew.VECTOR2I(F(x1 + O), F(y1 + O)))
    t.SetWidth(F(float(w))); t.SetLayer(LID[L]); t.SetNet(ni); b.Add(t)
    print("close4_apply: --track %s (%.3f, %.3f)-(%.3f, %.3f) %.2f mm on %s" % (L, x0, y0, x1, y1, float(w), net.split("/")[-1]))
for spec in widths:     # --width LAYER:x0,y0,x1,y1:W:NET (Pod fix agent 6): that one track of NET (either way round,
    #                       ends within 2 um) set to W mm, e.g. CLK_S1_P's 0.2 mm jog back to pol's 0.19 (DRC clearance)
    L, xy, w, net = spec.split(":", 3)
    x0, y0, x1, y1 = map(float, xy.split(","))
    hit = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayerName() == L
           and t.GetNetname().split("/")[-1] == net.split("/")[-1]
           and ((abs(mm(t.GetStart().x) - O - x0) < 2e-3 and abs(mm(t.GetStart().y) - O - y0) < 2e-3 and
                 abs(mm(t.GetEnd().x) - O - x1) < 2e-3 and abs(mm(t.GetEnd().y) - O - y1) < 2e-3) or
                (abs(mm(t.GetStart().x) - O - x1) < 2e-3 and abs(mm(t.GetStart().y) - O - y1) < 2e-3 and
                 abs(mm(t.GetEnd().x) - O - x0) < 2e-3 and abs(mm(t.GetEnd().y) - O - y0) < 2e-3))]
    if len(hit) != 1:
        sys.exit("close4_apply: --width %s: %d tracks match" % (spec, len(hit)))
    print("close4_apply: --width %s (%.3f, %.3f)-(%.3f, %.3f) on %s: %.3f -> %s mm" % (
        L, x0, y0, x1, y1, net.split("/")[-1], mm(hit[0].GetWidth()), w))
    hit[0].SetWidth(F(float(w)))
if sync:       # gen/board.py --sync-values' rule on this board: values and LCSC/MPN fields from the netlist, copper untouched
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from sexp import parse, kids, kid, val, head
    root = next(r for r in parse(open(NETLIST).read()) if head(r) == "export")
    want = {}
    for c in kids(kid(root, "components"), "comp"):
        fs = kid(c, "fields")
        want[val(kid(c, "ref"))] = (val(kid(c, "value")), {val(kid(f, "name")): val(f, 2) for f in (kids(fs, "field") if fs else []) if len(f) > 2})
    nchg = []
    for fp in b.GetFootprints():
        w = want.get(fp.GetReference())
        if not w:
            continue
        ch = fp.GetValue() != w[0]
        fp.SetValue(w[0])
        for fld in fp.GetFields():
            if fld.GetName() in ("LCSC", "MPN") and fld.GetName() in w[1] and fld.GetText() != w[1][fld.GetName()]:
                fld.SetText(w[1][fld.GetName()]); ch = True
        if ch:
            nchg.append(fp.GetReference())
    print("close4_apply: --sync-values: %d footprints' values or order codes brought up to the netlist (%s)" % (len(nchg), " ".join(nchg[:12])))


n_t = n_v = n_r = 0
P = json.load(open(paths))
mm = pcbnew.ToMM


def near(p, x, y):
    return abs(mm(p.x) - O - x) < 2e-3 and abs(mm(p.y) - O - y) < 2e-3


# the soft copper close4 ripped (re-laid in "add"): found on one snapshot of the board's tracks, then removed together
# (Pod fix agent 6: removing while looking up left later proxies as bare SwigPyObjects); a via by its start point
snap = list(b.GetTracks()); hits = []
for it in P.get("rip", []):
    hit = None
    for k, t in enumerate(snap):
        if k in hits or t.GetNetname() != it["net"]:
            continue
        if it["k"] == "v" and t.Type() == pcbnew.PCB_VIA_T and near(t.GetStart(), it["x"], it["y"]):
            hit = k; break
        if it["k"] == "t" and t.Type() == pcbnew.PCB_TRACE_T and t.GetLayerName() == it["layer"] and (
                (near(t.GetStart(), *it["a"]) and near(t.GetEnd(), *it["b"])) or (near(t.GetStart(), *it["b"]) and near(t.GetEnd(), *it["a"]))):
            hit = k; break
    if hit is None:
        sys.exit("close4_apply: ripped item not found on the board: %r" % (it,))
    hits.append(hit)
for k in hits:
    b.Remove(snap[k]); n_r += 1
def via_layers(net, x, y):
    """(Pod fix agent 6) the copper layers a new via at (x, y) joins: the paths' track ends there, and the net's board
    tracks and pads under it.  A waypoint leg's via whose two legs meet on one layer joins only that one (KiCad's
    via_dangling), so it is left out."""
    Ls = {L for r in P.get("add", []) if r["net"] == net for L, x0, y0, x1, y1, w in r["tracks"]
          if math.hypot(x0 - x, y0 - y) < 0.05 or math.hypot(x1 - x, y1 - y) < 0.05}
    pt = pcbnew.VECTOR2I(F(x + O), F(y + O))
    for t in b.GetTracks():
        if t.GetNetname() == net and t.Type() == pcbnew.PCB_TRACE_T and t.HitTest(pt, F(0.2)):
            Ls.add(t.GetLayerName())
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetname() == net and pd.GetBoundingBox().Contains(pt):
                Ls.update(b.GetLayerName(l) for l in pd.GetLayerSet().CuStack())
    return Ls


for r in P.get("add", []):
    ni = net_of(r["net"])
    for L, x0, y0, x1, y1, w in r["tracks"]:
        add_track(ni, L, (x0, y0), (x1, y1), w); n_t += 1
    for x, y in r["vias"]:
        Ls = via_layers(r["net"], x, y)
        if len(Ls) <= 1:
            print("close4_apply: %s's via at (%.3f, %.3f) left out: its copper meets it on %s only" % (
                r["net"].split("/")[-1], x, y, ", ".join(sorted(Ls)) or "no layer"))
            continue
        add_via(ni, x, y); n_v += 1
    print("close4_apply: %s: %d tracks, %d vias (%.1f mm)" % (r["net"].split("/")[-1], len(r["tracks"]), len(r["vias"]), r["len"]))
def prune(names):
    """(Pod fix agent 6) the ripped soft nets' leftovers: the re-lay joins the pieces by new paths, so the ripped route's
    dead ends stay.  KiCad's own test (TestTrackEndpointDangling with tracks in pads ignored, as its DRC runs it) finds
    them, plus vias whose net's copper meets them on one layer or none; each goes only if the board's unconnected count
    does not rise (else it is kept and said aloud).  Repeated until nothing changes."""
    gone = 0
    while True:
        b.BuildConnectivity(); c = b.GetConnectivity(); base = c.GetUnconnectedCount(False)
        items = [t for t in b.GetTracks() if t.GetNetname() in names]
        segs = [t for t in items if t.Type() == pcbnew.PCB_TRACE_T]
        pads = [pd for fp in b.GetFootprints() for pd in fp.Pads() if pd.GetNetname() in names]
        cands = [t for t in items if c.TestTrackEndpointDangling(t, True)]
        for v in items:
            if v.Type() == pcbnew.PCB_VIA_T and v not in cands:
                r = v.GetWidth(pcbnew.F_Cu) // 2
                Ls = {t.GetLayer() for t in segs if t.GetNetname() == v.GetNetname() and t.HitTest(v.GetStart(), r)}
                Ls |= {l for pd in pads if pd.GetNetname() == v.GetNetname() and pd.HitTest(v.GetStart(), r)
                       for l in pd.GetLayerSet().CuStack()}
                if len(Ls) <= 1:
                    cands.append(v)
        changed = False
        for t in cands:
            p_ = t.GetStart(); nm = t.GetNetname().split("/")[-1]
            what = "via" if t.Type() == pcbnew.PCB_VIA_T else "dead-end track on " + t.GetLayerName()
            b.Remove(t); b.BuildConnectivity()
            if b.GetConnectivity().GetUnconnectedCount(False) > base:
                b.Add(t)
                print("close4_apply: %s: the %s at (%.3f, %.3f) kept (taking it out breaks the net)" % (nm, what, mm(p_.x) - O, mm(p_.y) - O))
                continue
            print("close4_apply: %s: a leftover %s at (%.3f, %.3f) taken out" % (nm, what, mm(p_.x) - O, mm(p_.y) - O))
            gone += 1; changed = True
        if not changed:
            return gone


if P.get("rip"):
    prune({it["net"] for it in P["rip"]})
for name in P.get("fail", []):
    print("close4_apply: %s NOT closed by close4" % name.split("/")[-1])
for spec in rest:
    name, ref = spec.split("=", 1)
    rb = BF.load(ref); ni = net_of(name)
    old = [t for t in b.GetTracks() if t.GetNetname() == ni.GetNetname()]
    for t in old:
        b.Remove(t)
    new_items = []
    for t in rb.GetTracks():
        if t.GetNetname() != ni.GetNetname():
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            new_items.append(add_via(ni, mm(p.x) - O, mm(p.y) - O, mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrillValue())))
        else:
            s_, e_ = t.GetStart(), t.GetEnd()
            add_track(ni, t.GetLayerName(), (mm(s_.x) - O, mm(s_.y) - O), (mm(e_.x) - O, mm(e_.y) - O), mm(t.GetWidth()))
    # a GND via the refill laid in the restored copper's room goes (said aloud); anything else stops the apply
    restored = [t for t in b.GetTracks() if t.GetNetname() == ni.GetNetname()]
    for t in list(b.GetTracks()):
        if t.GetNetname() == ni.GetNetname() or t.Type() != pcbnew.PCB_VIA_T:
            continue
        for u in restored:
            if t.GetEffectiveShape(pcbnew.F_Cu).Collide(u.GetEffectiveShape(u.GetLayer() if u.Type() != pcbnew.PCB_VIA_T else pcbnew.F_Cu), pcbnew.FromMM(0.15)):
                p = t.GetPosition()
                if t.GetNetname() != "GND":
                    sys.exit("close4_apply: %s's restored copper meets %s's via at (%.3f, %.3f)" % (name, t.GetNetname(), mm(p.x) - O, mm(p.y) - O))
                print("close4_apply: GND via at (%.3f, %.3f) taken out (it stands in %s's restored copper)" % (mm(p.x) - O, mm(p.y) - O, name))
                b.Remove(t); break
    print("close4_apply: %s restored from %s: %d items out, %d in" % (name, os.path.basename(ref), len(old), len(restored)))
if not nofill:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.SetFileName(out)
BF.save(b, out)
print("close4_apply: %d tracks, %d vias added, %d items ripped -> %s" % (n_t, n_v, n_r, out))
