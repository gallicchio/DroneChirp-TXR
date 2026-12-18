#!/usr/bin/env python3
"""Make hardware/DroneChirp-TXR.kicad_pcb from the netlist and the placement plan (build/placement.json, made by
gen/placement.py), with the planned copper and the pours (gen/routes.py).

    python3 gen/board.py --place      outline, slots, marks, every part placed with its nets, the planes: no tracks
    python3 gen/board.py              the same, then the planned copper and the router (gen/routes.py)
    python3 gen/board.py --rework SRC [--rip NET,NET]  the same plan, then SRC's router copper put back but for those
                                      nets and whatever meets the new plan, and the router for the rest (gen/rework.py)
    python3 gen/board.py --sync-values  only the routed board's values and LCSC/MPN fields, from a new netlist (a change
                                      of part values only, such as the filter refit: no re-route)

Runs inside KiCad's own Python (it relaunches itself there through tools/kienv.py), so pcbnew does every rotation
and flip, and the plan's model of them is checked against pcbnew's result (J1's pads against the SYZYGY template,
the RF pads against their lines) before any copper is laid.  Board coordinates are millimetres from the board's
top-left corner, x right, y down (gen/outline.py); board_info.ORIGIN puts that corner on KiCad's page.
After CostasLink-PYNQ-Z2's gen/board.py.
"""
import json, math, os, sys, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)

if "--inside" not in sys.argv:
    import subprocess, kienv
    p = subprocess.Popen(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:],
                         cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1,
                         env=dict(os.environ, PYTHONHASHSEED="0", PYTHONUNBUFFERED="1"))
    for line in p.stdout:
        if "Font '" not in line:
            sys.stdout.write(line); sys.stdout.flush()
    sys.exit(p.wait())

import pcbnew
from sexp import parse, kids, kid, val
import board_info as BI
import outline as O
import placement as PL

HW = BI.HW
PCB = BI.PCB
NETLIST = BI.NETLIST
LIBDIR = os.path.join(HW, "lib", BI.LIB + ".pretty")
ORIGIN = BI.ORIGIN
PLAN = os.path.join(ROOT, "build", "placement.json")


def mm(v):
    return pcbnew.FromMM(float(v))


def P(x, y):
    """Board coordinates (mm from the top-left corner) to KiCad's."""
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def B(v):
    """KiCad's coordinates back to board millimetres."""
    return (pcbnew.ToMM(v.x) - ORIGIN[0], pcbnew.ToMM(v.y) - ORIGIN[1])


def read_netlist(path):
    doc = parse(open(path, encoding="utf-8").read())[0]
    comps = {}
    for c in kids(kid(doc, "components"), "comp"):
        ref = val(kid(c, "ref"))
        fields = {}
        fl = kid(c, "fields")
        for f in kids(fl, "field") if fl else []:
            if len(f) > 2:
                fields[val(kid(f, "name"))] = val(f, 2)
        props = {}
        for p in kids(c, "property"):
            nm = kid(p, "name")
            if nm:
                props[val(nm)] = val(kid(p, "value")) if kid(p, "value") else ""
        comps[ref] = dict(value=val(kid(c, "value")), footprint=val(kid(c, "footprint")), fields=fields, dnp="dnp" in props)
    nets = {}
    for n in kids(kid(doc, "nets"), "net"):
        nets[val(kid(n, "name"))] = [(val(kid(x, "ref")), val(kid(x, "pin"))) for x in kids(n, "node")]
    return comps, nets


# JLCPCB's JLC06161H-7628, 1.6 mm, six layers since round seven (2026-11-25; DroneChirp-ECP5's stack, sim/rf_lines.STACK6):
# F.Cu the RF lines (CPWG over In1 at 0.2104 mm, as on the four-layer JLC04161H-7628 before) and signals, In1 a solid
# ground, In2 signals with the supplies' pours and the chains' In2 crossings, In3 signals under a ground fill (In2's
# crossings' near reference, kept clear under them), In4 a solid ground, B.Cu the heaters, the connector, signals
# under a ground fill
STACKUP = [("F.Cu", "copper", 0.035), ("dielectric 1", "prepreg", 0.2104),
           ("In1.Cu", "copper", 0.0152), ("dielectric 2", "core", 0.4),
           ("In2.Cu", "copper", 0.0152), ("dielectric 3", "prepreg", 0.2028),
           ("In3.Cu", "copper", 0.0152), ("dielectric 4", "core", 0.4),
           ("In4.Cu", "copper", 0.0152), ("dielectric 5", "prepreg", 0.2104),
           ("B.Cu", "copper", 0.035)]


def setup(board):
    board.SetCopperLayerCount(BI.PCB_LAYERS)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.15)
    ds.m_HoleClearance = mm(0.2)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_MinThroughDrill = mm(0.25)
    ds.m_SolderMaskMinWidth = mm(0.0)
    ds.m_SolderMaskExpansion = mm(0.0)
    for name in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu"):
        board.SetLayerType(board.GetLayerID(name), pcbnew.LT_SIGNAL)
    ds.SetAuxOrigin(P(0, O.L))
    ds.SetGridOrigin(P(0, O.L))
    # the sheet (board_info.SHEET, 2026-12-01): the title block here; the paper on the saved file (set_sheet_paper),
    # because pcbnew's Python has no PAGE_INFO
    S = BI.SHEET
    t = board.GetTitleBlock()
    t.SetTitle(S["title"]); t.SetRevision(S["rev"]); t.SetDate(S["date"]); t.SetCompany(S["company"])
    for k, c in enumerate(S["comments"]):
        t.SetComment(k, c)
    board.SetTitleBlock(t)


def set_sheet_paper():
    """The saved board's page, from board_info.SHEET (a board loaded and saved again keeps it)."""
    import translate_board
    translate_board.set_paper(PCB, BI.SHEET["paper"], bool(BI.SHEET.get("portrait")), BI.SHEET.get("size"))


def same_sheet(src):
    """A routed board whose copper is reused or refilled must sit where this generator puts its own.  A board from
    before a move (2026-12-01: (25, 25) -> board_info.SHEET's origin) is moved first, with
    `tools/translate_board.py SRC OUT --sheet`."""
    import board_frame
    board_frame.need_generator_frame(src, BI, "board")


def edge_segment(board, a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


def outline(board):
    """The pod's outline (O.OUTLINE, the T: rounded at its convex corners, sharp at the two inside corners, which the
    router's bit rounds) and the milled slots round the regulated zone (closed rectangles inside it)."""
    r = O.CORNER_R
    pts = O.OUTLINE
    n = len(pts)
    ends = []                                      # each corner's (in, out) points after its fillet
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d_in = ((p1[0] - p0[0]), (p1[1] - p0[1]))
        d_out = ((p2[0] - p1[0]), (p2[1] - p1[1]))
        ln_in, ln_out = math.hypot(*d_in), math.hypot(*d_out)
        u_in = (d_in[0] / ln_in, d_in[1] / ln_in)
        u_out = (d_out[0] / ln_out, d_out[1] / ln_out)
        convex = u_in[0] * u_out[1] - u_in[1] * u_out[0] > 0          # clockwise on a y-down page: a right turn
        if convex:
            a = (p1[0] - u_in[0] * r, p1[1] - u_in[1] * r)
            c = (p1[0] + u_out[0] * r, p1[1] + u_out[1] * r)
            centre = (a[0] + u_out[0] * r, a[1] + u_out[1] * r)
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetCenter(P(*centre))
            s.SetStart(P(*a))
            s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
            board.Add(s)
            ends.append((a, c))
        else:
            ends.append((p1, p1))
    for i in range(n):
        edge_segment(board, ends[i][1], ends[(i + 1) % n][0])
    for (x0, y0, x1, y1) in O.SLOTS:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s)


def marks(board):
    """Fiducials: a 1 mm copper disc in a 2 mm mask opening, a rule area keeping the pour 1.5 mm off."""
    def disc(layer, x, y, r):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(P(x, y)); s.SetEnd(P(x + r, y))
        s.SetFilled(True); s.SetWidth(0)
        s.SetLayer(layer)
        board.Add(s)
    import rev
    faces = ((pcbnew.F_Cu, pcbnew.F_Mask), (pcbnew.B_Cu, pcbnew.B_Mask)) if rev.RC3 else ((pcbnew.F_Cu, pcbnew.F_Mask),)
    for (x, y), (cu, mask) in [(p, f) for p in PL.FIDUCIALS for f in faces]:   # (RC3, review B12: three on each face)
        disc(cu, x, y, 0.5)
        disc(mask, x, y, 1.0)
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetLayer(cu)
        z.SetZoneName("fiducial")
        ol = z.Outline()
        ol.NewOutline()
        for k in range(16):
            a = 2 * math.pi * k / 16
            v = P(x + 1.5 * math.cos(a), y + 1.5 * math.sin(a))
            ol.Append(v.x, v.y)
        board.Add(z)
    if rev.RC3:                       # (review B12: the layer numbers and the stack-up block)
        ladder(board)
        stackup_block(board)


def ladder(board):
    """(RC3, review B12; ported from DroneChirp-ECP5's gen/board.py, Pod layout agent 12, 2026-12-02) the copper layer
    numbers (gen/outline.LADDER): each copper layer's number, top down, in copper on that layer, in a strip where no
    layer has fill, track or via (a rule area on every copper layer; gen/routes.plan_and_route keeps the router out)."""
    if not hasattr(O, "LADDER"):
        return
    x, y0, pitch, h = O.LADDER
    cu = [name for name, kind, _ in STACKUP if kind == "copper"]
    for k, name in enumerate(cu):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(str(k + 1))
        t.SetLayer(board.GetLayerID(name))
        t.SetPosition(P(x, y0 + k * pitch))
        t.SetTextSize(pcbnew.VECTOR2I(mm(h * 0.8), mm(h)))
        t.SetTextThickness(mm(0.2))
        t.SetMirrored(name == "B.Cu")
        board.Add(t)
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for name in cu:
        ls.AddLayer(board.GetLayerID(name))
    z.SetLayerSet(ls)
    z.SetZoneName("layer numbers")
    ol = z.Outline()
    ol.NewOutline()
    x0, ya, x1, yb = O.LADDER_BOX
    for px, py in ((x0, ya), (x1, ya), (x1, yb), (x0, yb)):
        v = P(px, py)
        ol.Append(v.x, v.y)
    board.Add(z)


def stackup_block(board):
    """(RC3, review B12) the stack-up as a printed block on User.Comments, on the sheet right of the outline, from
    STACKUP (what set_stackup writes into the file's (setup (stackup ...))).  Nothing on copper, mask or silk."""
    rows = ["STACK-UP", BI.ORDER.get("stackup", "JLC06161H-7628"), "%.2f mm, 6 layers, FR4 TG170" % sum(t for _, _, t in STACKUP)]
    role = {"In1.Cu": "GND", "In4.Cu": "GND", "In2.Cu": "sig, supplies", "In3.Cu": "sig, GND fill"}
    k = 0
    for name, kind, th in STACKUP:
        if kind == "copper":
            k += 1
            outer = name in ("F.Cu", "B.Cu")
            rows.append("%d %s %s" % (k, name if outer else name.split(".")[0],
                                      "%gum" % round(th * 1000) if outer else role.get(name, "sig")))
        else:
            rows.append("  %s %g" % ("7628" if kind == "prepreg" else "core", th))
    t = pcbnew.PCB_TEXT(board)
    t.SetText("\n".join(rows))
    t.SetLayer(pcbnew.Cmts_User)
    t.SetPosition(P(*STACKUP_AT))
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
    t.SetTextThickness(mm(0.09))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
    board.Add(t)


STACKUP_AT = (81.0, 66.0)          # board mm: the block's top-left, right of the outline on the sheet


def stackup_text():
    """The board's stack-up as KiCad stores it in (setup ...), from STACKUP (review B12: the file had none, so KiCad
    showed its default).  JLC06161H-7628: 7628 prepreg er 4.4, cores 4.6; the mask 0.01 mm nominal (as the ECP5's)."""
    er = {"prepreg": 4.4, "core": 4.6}
    rows = ['(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Paste" (type "Top Solder Paste"))',
            '(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))']
    for name, kind, t in STACKUP:
        if kind == "copper":
            rows.append('(layer "%s" (type "copper") (thickness %g))' % (name, t))
        else:
            rows.append('(layer "%s" (type "%s") (thickness %g) (material "FR4") (epsilon_r %g) (loss_tangent 0.02))' % (
                name, kind, t, er[kind]))
    rows += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))', '(layer "B.Paste" (type "Bottom Solder Paste"))',
             '(layer "B.SilkS" (type "Bottom Silk Screen"))', '(copper_finish "ENIG")', '(dielectric_constraints yes)']
    return "\t\t(stackup\n" + "".join("\t\t\t%s\n" % r for r in rows) + "\t\t)\n"


def set_stackup(path=None):
    """(RC3) Write the stack-up into the saved board's (setup ...) where it has none (pcbnew's Python builds none)."""
    import rev
    if not rev.RC3:
        return False
    path = path or PCB
    text = open(path, encoding="utf-8").read()
    if "(stackup" in text:
        return False
    i = text.find("\n\t(setup\n")
    if i < 0:
        print("board: no (setup ...) to put the stack-up in")
        return False
    j = i + len("\n\t(setup\n")
    open(path, "w", encoding="utf-8").write(text[:j] + stackup_text() + text[j:])
    return True


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    fp = pcbnew.FootprintLoad(LIBDIR, name)
    if fp is None:
        raise SystemExit("footprint %s not found in %s" % (fpid, LIBDIR))
    return fp


SEEDS = set()


def seed(what):
    n = zlib.crc32(("dronechirp:" + what).encode()) or 1
    assert n not in SEEDS, "two seeds collide: %s" % what
    SEEDS.add(n)
    pcbnew.KIID.SeedGenerator(n)


def place_parts(board, comps, nets, plan):
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pin_net = {(ref, pin): name for name, nodes in nets.items() for ref, pin in nodes}
    fps, missing = {}, []
    for ref, c in sorted(comps.items()):
        if not c["footprint"] or c["footprint"].endswith(":"):
            continue
        seed(ref)
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        for k, v in c["fields"].items():
            if k in ("LCSC", "MPN", "Production"):   # (2026-12-10: Production too, the DRC parity check)
                fp.SetField(k, v)
                f = fp.GetField(k) if hasattr(fp, "GetField") else fp.GetFieldByName(k)
                f.SetVisible(False)
                f.SetLayer(pcbnew.F_Fab)
        if c["dnp"]:
            fp.SetDNP(True)
            fp.SetExcludedFromPosFiles(True)
            fp.SetExcludedFromBOM(True)
        board.Add(fp)
        if ref not in plan:
            missing.append(ref)
            x, y, rot, side = 60.0, 3.0 * len(missing), 0, "F"
        else:
            x, y, rot, side = plan[ref]
        fp.SetPosition(P(x, y))
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            n = pin_net.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        fps[ref] = fp
    return fps, netinfo, missing


def pad_xy(fps, ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            return B(p.GetPosition())
    raise KeyError((ref, num))


def verify(fps):
    """pcbnew's pads where the plan says: J1 on the SYZYGY template (pad 1, 2, 39, 40), the RF pads on their lines."""
    probs = []
    want = O.J1_PADS
    for n, (wx, wy) in want.items():
        x, y = pad_xy(fps, "J1", n)
        if abs(x - wx) > 0.05 or abs(y - wy) > 0.05:
            probs.append("J1 pad %s at (%.2f, %.2f), the SYZYGY template's at (%.2f, %.2f)" % (n, x, y, wx, wy))
    for ref, num, xw in (("T201", "1", O.LINE_X["A"]), ("U204", "5", O.LINE_X["A"]), ("U204", "14", O.LINE_X["A"]), ("J201", "1", O.LINE_X["A"]),
                         ("T301", "1", O.LINE_X["B"]), ("U304", "5", O.LINE_X["B"]), ("U304", "14", O.LINE_X["B"]), ("J301", "1", O.LINE_X["B"])):
        x, y = pad_xy(fps, ref, num)
        if abs(x - xw) > 0.05:
            probs.append("%s.%s at x %.2f, its line is at %.2f" % (ref, num, x, xw))
    # the plan's own pad model against pcbnew's, for every pad of every part: a rotation or flip modelled wrong
    plan = PL.Plan()
    plan.pos = {r: tuple(v) for r, v in json.load(open(PLAN))["place"].items()}
    worst = (0.0, None)
    for ref, fp in fps.items():
        if ref not in plan.pos:
            continue
        nums = [p.GetNumber() for p in fp.Pads()]
        for p in fp.Pads():
            num = p.GetNumber()
            if not num or num not in plan.fp(ref)["pads"] or nums.count(num) > 1:
                continue                         # a number on several pads (a ground blade, a jack's legs): ambiguous
            px, py = plan.pad_xy(ref, num)
            x, y = B(p.GetPosition())
            d = math.hypot(px - x, py - y)
            if d > worst[0]:
                worst = (d, "%s.%s" % (ref, num))
    if worst[0] > 0.02:
        probs.append("the plan's pad model is off by %.3f mm at %s" % worst)
    return probs


def zone(board, net, layer, poly, name, priority=0, clearance=0.2, min_w=0.2):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetZoneName(name)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(min_w))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in poly:
        v = P(x, y)
        ol.Append(v.x, v.y)
    board.Add(z)
    return z


def planes(board, netinfo):
    """Ground on every layer over the whole board (In1 solid; the others round the copper laid on them).
    The supplies' pours on In2 come with the routing (gen/routes.py)."""
    full = [(0, 0), (O.W, 0), (O.W, O.L), (0, O.L)]
    if getattr(O, "X_MIN", 0.0):                # (the west bulge) the planes reach the lobe
        full = [(O.X_MIN, 0), (O.W, 0), (O.W, O.L), (O.X_MIN, O.L)]
    g = netinfo["GND"]
    for layer, name in ((pcbnew.In1_Cu, "GND In1"), (pcbnew.F_Cu, "GND top"), (pcbnew.In2_Cu, "GND In2"), (pcbnew.B_Cu, "GND bottom")):
        zone(board, g, layer, full, name, priority=0)
    # six layers: In3's ground over the regulated zone, In4's over it less BI.IN4_BELT along each slot (gen/board_info.py)
    zx0, zx1, zy0, zy1 = O.ZONE
    for layer, name, b4 in ((pcbnew.In3_Cu, "GND In3", 0.0), (pcbnew.In4_Cu, "GND In4", BI.IN4_BELT)):
        zone(board, g, layer, [(zx0, zy0 + b4), (zx1, zy0 + b4), (zx1, zy1 - b4), (zx0, zy1 - b4)], name, priority=0)


def refill_by_project():
    """Refill the pours in a process of its own with the project's rules loaded (the RF nets' CPWG gap is a project
    rule on their net class, which the empty board this build starts from does not have)."""
    import subprocess, kienv
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside", "--refill"], cwd=ROOT)
    if r.returncode:
        raise SystemExit("board: the refill failed")


def refill_only():
    same_sheet(PCB)
    board = pcbnew.LoadBoard(PCB)
    # round five (2026-11-25), on the routed board before its last fill; neither moves any other net's copper, so the
    # route is the same with them or without: every differential pair's legs matched in delay (2026-11-26; until then
    # the clock pairs alone, in length) by meanders on the leg that arrives first, measured by sim/pair_skew.py itself
    # (gen/tune.py), and the silkscreen made DRC-clean (gen/silk.py: references placed clear, or hidden)
    import tune, silk
    print("differential pairs, as routed (gen/tune.py, by sim/pair_skew.py):")
    tune.report(board)
    tune.match(board)
    # a ground via beside every fast via, and stitching where the inner fills resonated (gen/stitch.py, 2026-11-26)
    for z in board.Zones():                       # the 5 V entry's small pours: no islands (routes.revb_copper)
        if z.GetZoneName().endswith(" entry"):
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    import stitch
    stitch.return_vias(board, stitch.fast_nets(tune.measure(board)))
    stitch.ep_vias(board)                         # (the P28 tap switches' exposed pads: no fill reaches them)
    stitch.corridors(board)
    stitch.antipads(board)                        # (S1b: the fast pairs' via stubs cleared on the planes past their exit)
    import tidy
    tidy.snap_ends(board)                         # (an end 0.1 mm off its neighbour's: pair_skew's walker parts them)
    silk.tidy_silk(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # (a fast via whose ground vias all miss a fill on some layer: one more where the fills reach, Pod fix agent 4)
    if stitch.join_return_vias(board, stitch.fast_nets(tune.measure(board))):
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    import tidy
    if tidy.stitch_islands(board):                # ground islands holding a pad and no via (gen/tidy.py)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # and the dangling-end pass again on this fill: the router's fill had touched stubs that the project's rules' fill
    # (the CPWG gap) backs off from, so 0.1-0.2 mm stubs came out dangling (2026-11-24)
    j, r = tidy.tidy(board)
    if j or r:
        print("refill: tidy joined %d and removed %d on the final fill" % (j, r))
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # KiCad's own DRC on the result, and the narrowest repair of each clearance it reports (gen/drcfix.py)
    import drcfix
    board.SetFileName(PCB)
    if drcfix.fix(board):
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB)
    print("refill: %d zones filled with the project's rules" % len(list(board.Zones())))
    print("differential pairs, matched (the release gate is sim/pair_skew.py --gate on this board):")
    tune.report(board)
    return 0


def sync_values():
    """The routed board's values and LCSC/MPN fields brought up to the netlist, nothing else touched: for a change of
    part values only (the filter refit, sim/refit_layout.py), which must not cost a re-route.  Refuses if any
    footprint, reference or net differs: that needs a build."""
    comps, nets = read_netlist(NETLIST)
    board = pcbnew.LoadBoard(PCB)
    have = {fp.GetReference(): fp for fp in board.GetFootprints()}
    want = {r: c for r, c in comps.items() if c["footprint"] and not c["footprint"].endswith(":")}
    if set(have) != set(want):
        raise SystemExit("sync: references differ (%s): rebuild the board" % " ".join(sorted(set(have) ^ set(want))[:10]))
    n = 0
    for ref, c in want.items():
        fp = have[ref]
        if str(fp.GetFPID().GetLibItemName()) != c["footprint"].split(":")[-1]:
            raise SystemExit("sync: %s's footprint is now %s: rebuild the board" % (ref, c["footprint"]))
        changed = fp.GetValue() != c["value"]
        fp.SetValue(c["value"])
        for k, v in c["fields"].items():
            if k in ("LCSC", "MPN", "Production"):   # (2026-12-10: Production too, the DRC parity check)
                f = fp.GetField(k) if hasattr(fp, "GetField") else fp.GetFieldByName(k)
                if f is not None and f.GetText() == v:
                    continue                    # untouched (it once moved every B-side part's fields to F.Fab)
                changed = True
                fp.SetField(k, v)
                f = fp.GetField(k) if hasattr(fp, "GetField") else fp.GetFieldByName(k)
                f.SetVisible(False)
                f.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
        n += bool(changed)
    pin_net = {(ref, pin): name for name, nodes in nets.items() for ref, pin in nodes}
    renamed = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            want_net = pin_net.get((fp.GetReference(), p.GetNumber()), "")
            if p.GetNumber() and want_net and p.GetNetname() != want_net:
                old = p.GetNetname()
                if not _rename_open_pad(board, fp, p, want_net, nets):
                    raise SystemExit("sync: %s.%s is now on %s: rebuild the board" % (fp.GetReference(), p.GetNumber(), want_net))
                renamed.append("%s.%s %s -> %s" % (fp.GetReference(), p.GetNumber(), old, want_net))
    board.Save(PCB)
    print("sync: %d footprints' values or fields brought up to the netlist; copper untouched" % n)
    for r in renamed:
        print("sync: an open pin's net renamed (no copper on it): %s" % r)
    return 0


def _rename_open_pad(board, fp, pad, want_net, nets):
    """(2026-11-27, U412's TLA2528 -> ADS7128, whose pin 12 is ALERT, not NC) An open pin's single-pad net takes the
    name KiCad gives it from the new pin name, "unconnected-(REF-NAME-PadN)", when nothing else is on it: old and new
    are both that pin's own unconnected net, the new one holds this pad alone in the netlist and is not on the board
    yet, and the old one holds no other pad and no track, via or zone.  Anything else is a real net change: a build."""
    ref, num, old = fp.GetReference(), pad.GetNumber(), pad.GetNetname()
    tail = "-Pad%s)" % num
    if not (old.startswith("unconnected-(%s-" % ref) and old.endswith(tail) and
            want_net.startswith("unconnected-(%s-" % ref) and want_net.endswith(tail)):
        return False
    if nets.get(want_net) != [(ref, num)] or board.FindNet(want_net) is not None:
        return False
    code = pad.GetNetCode()
    if sum(q.GetNetCode() == code for f in board.GetFootprints() for q in f.Pads()) != 1:
        return False
    if any(t.GetNetCode() == code for t in board.GetTracks()) or any(z.GetNetCode() == code for z in board.Zones()):
        return False
    old_ni = pad.GetNet()
    ni = pcbnew.NETINFO_ITEM(board, want_net)
    board.Add(ni)
    pad.SetNet(ni)
    board.Remove(old_ni)
    return True


def main():
    args = [a for a in sys.argv[1:] if a != "--inside"]
    t0 = time.time()
    if "--refill" in args:
        return refill_only()
    if "--sync-values" in args:
        return sync_values()
    pcbnew.KIID.SeedGenerator(4881)
    comps, nets = read_netlist(NETLIST)
    plan = json.load(open(PLAN))["place"]
    board = pcbnew.CreateEmptyBoard()
    setup(board)
    outline(board)
    marks(board)
    fps, netinfo, missing = place_parts(board, comps, nets, plan)
    probs = verify(fps)
    for p in probs:
        print("   PLACEMENT: " + p)
    if probs:
        board.Save(PCB)
        set_sheet_paper()
        raise SystemExit("board: the placement plan and pcbnew disagree; fix gen/placement.py's model")
    import rev
    if rev.RC3:                                     # (gen/rev.py, the one switch; docs/HANDOFF.md 3.8)
        # (Pod layout agent 19, 2026-12-09; the CostasLink-FMC lesson, the coordinator's finish checklist item 1) every
        # part at its frozen placement row, or the run stops before routing (tools/rc3/anchor_check.py)
        sys.path.insert(0, os.path.join(ROOT, "tools", "rc3"))
        import anchor_check
        import board_info as _BI
        drift = anchor_check.check(board, plan, _BI.ORIGIN)
        for ref, why in drift:
            print("   ANCHOR DRIFT %s: %s" % (ref, why))
        if drift:
            board.Save(PCB)
            raise SystemExit("board: %d parts off their placement rows (anchor drift): the run is refused" % len(drift))
        print("board: anchors: %d parts at their placement rows" % len(plan))
        # (Pod layout agent 19, 2026-12-09; the coordinator's finish item (c), tools/rc3/mask_dams.py) J1's Samtec QTH pads,
        # 0.2 mm apart, at the board's 0.0508 mm mask expansion left 0.098 mm dams (JLCPCB green: 0.10); a local 0.04 mm
        # expansion on its SMD pads makes them 0.12 mm.  Copper unchanged.
        _j1 = board.FindFootprintByReference("J1")
        if _j1 is not None:
            for _p in _j1.Pads():
                if _p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    _p.SetLocalSolderMaskMargin(pcbnew.FromMM(0.04))
    R = None
    if "--place" in args:
        seed("planes")
        planes(board, netinfo)
    else:
        import routes as RS
        seed("copper")
        rework = None
        if "--rework" in args:                    # gen/rework.py: SRC's route, but for the nets named (and the pairs')
            src = os.path.abspath(args[args.index("--rework") + 1])
            same_sheet(src)
            names = [n for n in os.environ.get("DRONECHIRP_REWORK_NETS", "").split(",") if n]
            if "--rip" in args:
                names += [n for n in args[args.index("--rip") + 1].split(",") if n]
            rework = (src, names)
        R = RS.build(board, fps, netinfo, P, B, planned_only="--planned" in args, rework=rework)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    if R is not None:
        import tidy
        j, r = tidy.tidy(board) if "--planned" not in args else (0, 0)
        print("tidy: %d near misses joined, %d dead stubs and vias removed" % (j, r))
        if j or r:
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        left = {n: R.unrouted(n) for n in R.by_net if not n.startswith("<") and R.unrouted(n)}
        json.dump(dict(tracks=R.n_tracks, vias=R.n_vias, unrouted=left, failed=[list(f) for f in R.failed]),
                  open(os.path.join(ROOT, "build", "route_report.json"), "w"), indent=1)
        for net, why in R.failed[:40]:
            print("   UNROUTED %s: %s" % (net, why))
        print("copper: %d tracks, %d vias; %d nets with unjoined pieces%s" % (R.n_tracks, R.n_vias, len(left),
              (": " + ", ".join(sorted(left))[:600]) if left else ""))
    board.Save(PCB)
    set_sheet_paper()
    set_stackup()
    import project
    project.write(HW)
    if R is not None:
        refill_by_project()
        set_stackup()
        project.write(HW)
    print("board: %d footprints placed%s -> %s (%.0f s)" % (len(fps), ("; NOT IN THE PLAN: " + " ".join(missing)) if missing else "",
                                                           os.path.relpath(PCB, ROOT), time.time() - t0))
    if R is not None and "--planned" not in args and os.environ.get("DRONECHIRP_KICAD_PIECES", "1") == "1" \
            and os.path.exists(os.path.join(ROOT, "tools", "rc3", "kicad_pieces.py")):
        # (Pod layout agent 18, 2026-12-09; the coordinator) the count of nets in pieces taken again on the finished
        # board, by KiCad's DRC: the router's own ("copper: ... nets with unjoined pieces") is taken before tidy,
        # drcfix and the refill, and called +2V5_CML and +3V3_RF whole on every c13 board where KiCad found them broken.
        # A report only: the copper is not touched.  Written to build/route_report.json as "kicad".
        import subprocess
        env_ = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "LD_LIBRARY", "APPDIR", "APPIMAGE"))}
        r = subprocess.run(["/usr/bin/env", "python3", os.path.join(ROOT, "tools", "rc3", "kicad_pieces.py"), PCB, "--json",
                            os.path.join(ROOT, "build", "kicad_pieces.json")], capture_output=True, text=True, env=env_)
        # (the system python3, with KiCad's AppImage settings taken out of its environment: under them it fails at once,
        # "Failed to import encodings module", every c14 seed)
        lines = r.stdout.strip().splitlines()
        print("kicad: " + (lines[0] if lines else "kicad_pieces.py gave nothing: " + r.stderr.strip()[-300:]))
        for ln in lines[1:]:
            print("kicad:" + ln)
        try:
            rep = json.load(open(os.path.join(ROOT, "build", "route_report.json")))
            rep["kicad"] = json.load(open(os.path.join(ROOT, "build", "kicad_pieces.json")))
            json.dump(rep, open(os.path.join(ROOT, "build", "route_report.json"), "w"), indent=1)
        except (OSError, ValueError):
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
