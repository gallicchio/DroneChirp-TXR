"""kelvin_fix.py BOARD PLAN OUT [--r 1.2]  -- (the coordinator, 2026-12-11) the Kelvin taps' pin feeds put back from the
plan.  checks.py rule 14 (kelvin) wants each tap resistor's pad (KELVIN_R on a KELVIN_PINS pin's net) to reach the rail
only through the flip-flop's pin-12 pad.  A closure step that rips and re-routes +2V5_CML near U201/U301 can drop the
plan's own feed (pb24 and zt_tx1_p9e: F rows from pin 12 to a +2V5_CML via) and feed the pin instead through the tap's
via, with an inner-layer stub into the plane: a24_zt8a and a23f_d3s195 both fail kelvin so, though their plan tests pass.

For each KELVIN_PINS pad: the plan's tracks and vias on its net within R mm (--r, 3.2: a24_zt8a lost the plan's B feed from
C306's via west to (65.5, 65.1), 3.1 mm away) of the pad that the board lacks are added; the board's inner-layer tracks on
that net within --rdel mm (1.3) that the plan lacks are deleted.  The zones are refilled and the
board written to OUT.  It prints what it did; run checks.py --only kelvin, tools/rc3/kicad_pieces.py and the DRC on OUT
Guard: KiCad's DRC (refilled) on the input and on the result; if the result has more nets in pieces or more clearance
items (clearance, hole_clearance, shorting_items, tracks_crossing, copper_edge_clearance, hole_to_hole), the input is
written to OUT unchanged and the exit is 1.  Dangling plan stubs are left for the finish's clean step.
(agent 23, 2026-12-12) A plan item whose copper meets another net's track, via or pad on the board (--clear, 0.15 mm,
the netclass clearance) is not added, and is printed as skipped: a23f_f2_d3s195's kelvin step took pb26's dangling
(69.1, 64.8) via and its F stub (g10.2 left them out of the hard rows; the rails router lays them on the plan test) onto
d3s195's +3V3_RF via (69.3, 64.9), and the guard threw the whole repair away.
KiCad's Python (tools/kienv.py)."""
import os, sys, json, math, shutil, argparse, tempfile, subprocess, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import kienv                                        # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("board"); ap.add_argument("plan"); ap.add_argument("out")
ap.add_argument("--r", type=float, default=3.2, help="plan copper within this of the pin is put back (mm)")
ap.add_argument("--rdel", type=float, default=1.3, help="board inner-layer copper within this of the pin, not in the plan, is deleted")
ap.add_argument("--clear", type=float, default=0.15, help="a plan item nearer another net's copper than this is skipped (mm)")
ap.add_argument("--pins", default="U201.12,U301.12", help="the pins to repair (default checks.py KELVIN_PINS)")
a = ap.parse_args()
PINS = [tuple(p.split(".")) for p in a.pins.split(",")]
mm, iu = pcbnew.ToMM, pcbnew.FromMM
B, P = pcbnew.LoadBoard(a.board), pcbnew.LoadBoard(a.plan)
INNER = {pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu}


def pad_xy(brd, ref, num):
    fp = brd.FindFootprintByReference(ref)
    p = [q for q in fp.Pads() if q.GetNumber() == num][0]
    return mm(p.GetPosition().x), mm(p.GetPosition().y), p.GetNetname()


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ("via", round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2))
    s, e = t.GetStart(), t.GetEnd()
    ends = sorted([(round(mm(s.x), 2), round(mm(s.y), 2)), (round(mm(e.x), 2), round(mm(e.y), 2))])
    return ("trk", t.GetLayer(), tuple(ends))


def near(t, x, y, r=None):
    r = a.r if r is None else r
    if t.GetClass() == "PCB_VIA":
        return math.hypot(mm(t.GetPosition().x) - x, mm(t.GetPosition().y) - y) < r
    s, e = t.GetStart(), t.GetEnd()
    return min(math.hypot(mm(s.x) - x, mm(s.y) - y), math.hypot(mm(e.x) - x, mm(e.y) - y)) < r


CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)


def meets(t, net):
    """The board's copper of another net that plan item T (a PCB_TRACK or PCB_VIA of the plan) comes within --clear of."""
    layers = [L for L in CU if t.IsOnLayer(L)] if t.GetClass() == "PCB_VIA" else [t.GetLayer()]
    gap = iu(a.clear) - 1
    for L in layers:
        sh = t.GetEffectiveShape(L)
        for o in B.GetTracks():
            if o.GetNetname() != net and o.IsOnLayer(L) and o.GetEffectiveShape(L).Collide(sh, gap):
                return "%s %s on %s" % (o.GetClass()[4:].lower(), o.GetNetname(), B.GetLayerName(L))
        for fp in B.GetFootprints():
            for q in fp.Pads():
                if q.GetNetname() != net and q.IsOnLayer(L) and q.GetEffectiveShape(L).Collide(sh, gap):
                    return "pad %s.%s %s on %s" % (fp.GetReference(), q.GetNumber(), q.GetNetname(), B.GetLayerName(L))
    return None


added = deleted = skipped = 0
for ref, num in PINS:
    x, y, net = pad_xy(B, ref, num)
    px, py, pnet = pad_xy(P, ref, num)
    if (round(px, 2), round(py, 2)) != (round(x, 2), round(y, 2)) or pnet != net:
        print("kelvin_fix: %s.%s differs between board and plan (%.2f, %.2f %s / %.2f, %.2f %s): skipped" % (
            ref, num, x, y, net, px, py, pnet))
        continue
    mine = [t for t in B.GetTracks() if t.GetNetname() == net and near(t, x, y)]
    plan = [t for t in P.GetTracks() if t.GetNetname() == net and near(t, x, y)]
    mk, pk = {key(t): t for t in mine}, {key(t): t for t in plan}
    nc = B.FindNet(net)
    for k, t in pk.items():
        if k in mk:
            continue
        why = meets(t, net)
        if why:
            skipped += 1
            print("kelvin_fix: %s.%s skip %s (meets %s)" % (ref, num, k, why))
            continue
        if t.GetClass() == "PCB_VIA":
            n = pcbnew.PCB_VIA(B)
            n.SetPosition(t.GetPosition()); n.SetDrill(t.GetDrill()); n.SetWidth(t.GetWidth(pcbnew.F_Cu))
            n.SetViaType(t.GetViaType()); n.SetLayerPair(t.TopLayer(), t.BottomLayer())
        else:
            n = pcbnew.PCB_TRACK(B)
            n.SetStart(t.GetStart()); n.SetEnd(t.GetEnd()); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer())
        n.SetNet(nc); B.Add(n); added += 1
        print("kelvin_fix: %s.%s add %s" % (ref, num, k))
    for k, t in mk.items():
        if k not in pk and k[0] == "trk" and k[1] in INNER and near(t, x, y, a.rdel):
            B.Remove(t); deleted += 1
            print("kelvin_fix: %s.%s delete %s" % (ref, num, k))
pcbnew.ZONE_FILLER(B).Fill(B.Zones())
B.Save(a.out)
print("kelvin_fix: %d plan items added, %d skipped (another net's copper), %d inner-layer items deleted -> %s" % (
    added, skipped, deleted, a.out))

CLR = {"clearance", "hole_clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance", "hole_to_hole"}


def drc(board, rules):
    """(nets in pieces, clearance items) by kicad-cli's DRC on a refilled copy, with RULES' .kicad_pro/.kicad_dru."""
    d = tempfile.mkdtemp(prefix="kfix_")
    try:
        n = "DroneChirp-TXR"
        shutil.copy(board, os.path.join(d, n + ".kicad_pcb"))
        for ext in (".kicad_pro", ".kicad_dru"):
            src = [f for f in os.listdir(rules) if f.endswith(ext)]
            if src:
                shutil.copy(os.path.join(rules, src[0]), os.path.join(d, n + ext))
        out = os.path.join(d, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--format", "json", "--output", out, "--refill-zones",
                                      os.path.join(d, n + ".kicad_pcb")], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
        rep = json.load(open(out))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    nets = set()
    for it in rep.get("unconnected_items", []):
        desc = (it.get("items") or [{}])[0].get("description", "")
        nets.add(desc.split("[", 1)[1].split("]", 1)[0] if "[" in desc else "?")
    clr = [(v["type"], v["items"][0]["description"][:60]) for v in rep.get("violations", []) if v["type"] in CLR]
    return nets, clr


if added or deleted:
    rules = os.path.dirname(os.path.abspath(a.board))
    n0, c0 = drc(a.board, rules)
    n1, c1 = drc(a.out, rules)
    print("kelvin_fix: nets in pieces %d -> %d, clearance items %d -> %d" % (len(n0), len(n1), len(c0), len(c1)))
    if len(n1) > len(n0) or len(c1) > len(c0):
        for x in sorted(n1 - n0):
            print("kelvin_fix:   new piece: %s" % x)
        for x in c1:
            if x not in c0:
                print("kelvin_fix:   new clearance item: %s %s" % x)
        shutil.copy(a.board, a.out)
        print("kelvin_fix: the result was worse; the input written unchanged")
        sys.exit(1)
