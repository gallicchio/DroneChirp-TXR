#!/usr/bin/env python3
"""fix_vias.py IN OUT [--plan PLAN_BOARD] [--only pair,grow,ret,nudge,shove] [--narrow] [--nudge-planned] [--rounds N]
[--json OUT_JSON] [--dry] -- (helper a21h to Pod layout agent 21, 2026-12-09; the coordinator's bar for RC3's finish, DECISIONS.md "The
bar RC3's finish must reach": power_vias "grow_vias.py, then local fixes"; fast_return "every fast via outside an
EM-verified box") the local via fixes after tools/rc3/grow_vias.py, on a routed, filled RC3 board.  KiCad's Python,
DRONECHIRP_REV=rc3; the board's own .kicad_pro/.kicad_dru (and checks/) beside IN are copied beside OUT.  Idempotent:
it works only on what checks.py lists, so on a board with nothing listed it changes nothing.

What it fixes (each item named by tools/rc3/checks.py itself, --only power_vias,fast_return --json, so the tool and the
gate agree; no bound is changed):
  pair   power_vias' lone vias ("trunk with no second via within 1.5 mm", "lone on a gated rail", and a trunk via over
         current for want of a second): a second via of the net within LONE_REACH, 0.60/0.30, or 0.45/0.25 where
         neither via is trunk copper by checks.py's own test (--narrow: also beside a trunk via, joined by stubs under
         TRUNK_W so the new via is not itself trunk copper; the first via then shares its current with a smaller one:
         a ruling for the coordinator, off by default).  Its spot is searched wider than grow_vias': a ring of
         0.55-1.45 mm in 48 directions, points on the via's own tracks (its chain on each layer it joins), and the net's
         own SMD pads (a via in pad: JLCPCB fills and caps them by default on 6 layers; checks.py via_in_pad lists
         them for the order).  On each layer the first via joins, the new via lands on the same copper (the fill, the
         chain or the pad) or is joined by a stub from the first via (0.5 mm on a trunk, 0.4/0.3 where 0.5 does not
         fit; the track's own width, 0.25-0.45 mm, off a trunk).  No stub first, then short stubs, then the nearest.
  grow   power_vias' "trunk under 0.60/0.30" vias: grown in place, or moved 0.05-0.15 mm with the ends of their own
         tracks (grow_vias' nudge, 16 directions); with --plan, a router via (not in PLAN_BOARD) also 0.2-0.5 mm.
  ret    fast_return's vias (a fast net's via with no ground via within 1.0 mm, centre to centre): a ground via
         (0.45/0.25, the stitch's) 0.66-1.0 mm from it and 0.66 mm or more from every fast via (S6's AWAY rule, as
         tools/rc3/stitch_rc3.py), on the ground fill of In1 and In4 (either one where both give no spot) and of two
         layers at least (no dangling via).
  nudge  (with --plan only) for a fast via still without one: an existing router ground via (not in PLAN_BOARD)
         1.0-1.5 mm away with no track on it moved up to 0.5 mm, keeping every fast via it served within 1.0 mm and
         0.66 mm off every fast via (a spot that also serves another listed fast via first).  --nudge-planned: a
         planned ground via may be moved too (a ruling for the coordinator: on dry_z2 it closes G1_D and G0_MQB,
         0.10-0.11 mm moves of lane ground vias; off by default).  Since 2026-12-10 the pre-ruling (finish.sh passes
         it): never a planned via inside an EM box (s6_list's BOXES); and shove may then take a planned slow row's
         track or a rail's (Power, Power_5V; not Heater) round a ground via too, both its ends outside every box.
  shove  (with --plan only) an item still left whose spot is walled only by one or two router tracks (not in
         PLAN_BOARD) of slow nets (Default class, not fast by checks.py's names, not a rail): each such track taken
         round the new via by a 45-degree detour within its own segment (the track's ends stay put), the via then
         placed.  Planned copper (PLAN_BOARD's) is never moved by nudge or shove; nor is any fast, RF, DIFF or rail
         track.  (grow's 0.05-0.15 mm nudge moves any via, planned or not, with its track ends, as grow_vias does.)
How: each spot is pre-tested against the board's own rules (every other net's track, pad and via: the new via's pad +
0.15 mm on the layers it will flash (F.Cu, B.Cu, those it joins and those where a zone of its net reaches it: the
vias here keep only those), its hole + 0.20 mm on the others; 0.25 mm hole to hole, any net; 0.3 mm to the outline
and slots; rule areas that ban vias; the GNSS cans and the filter banks' keep-outs (gen/stitch.Free's); each stub
and detour the same way), then KiCad's DRC (the board's rules, zones refilled, every severity: hole_to_hole is a
warning in these rules) decides, round by round, as grow_vias' loop: a change named in a clearance, hole, short,
dangling or edge item is undone (last applied first; no two live changes touch one existing item, so each undo is
exact) and that item's next spot tried; a change that a net's grown unconnected count points to is undone the same
way.  Other nets' fills are no obstacle (they refill round the via).
Prints each item fixed and how, and each one left with what blocks its least-walled spot (by net and layer; with
--plan, P = planned copper, in PLAN_BOARD (a plan test's rails.kicad_pcb, e.g. build/rc3/runs/pb12/), R = router
copper, pad = a part's pad), checks.py's two numbers and KiCad's unconnected count before and after: exit 1 if that
count grows (do not use OUT then), else 0.  --dry: the pre-test alone (each item's first spot that passes), no DRC;
OUT is left a copy of IN.
On dry_z2 (build/rc3/a21h, 2026-12-10; 6_fence, then grow_vias with its DRC reading every severity, then this tool with
--plan build/rc3/runs/pb12/rails.kicad_pcb, about 18 minutes): power_vias 100 -> 63 (7_grow's 95), fast_return
42 -> 39; KiCad's unconnected 13 -> 13; DRC 17 items, all on the board before (7_grow's 4 hole_to_hole gone); every
other checks.py rule unchanged (via_in_pad, info, 59 -> 63: second vias in their own net's pads).  --narrow: 60;
--nudge-planned: fast_return 37.  What is left is walled by planned copper or pads (the LEFT lines name them)."""
import collections, json, math, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(M, "tools", "rc3")
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools", HERE]
import pcbnew                       # noqa: E402
import board_frame                  # noqa: E402
import kienv                        # noqa: E402

TRUNK_VIA, OTHER_VIA, GND_VIA = (0.60, 0.30), (0.45, 0.25), (0.45, 0.25)
LONE_REACH, RETURN_REACH, AWAY = 1.5, 1.0, 0.66      # checks.py LONE_REACH, RETURN_REACH; stitch_rc3 LANE_AWAY
TRUNK_W = 0.5                       # checks.py TRUNK_W
VIA_AMPS = 1.0                      # checks.py VIA_AMPS (a 0.30 mm drill)
CLR, HCLR, H2H, EDGE = 0.15, 0.20, 0.25, 0.30         # the board's rules: clearance, hole clearance, hole to hole, edge
MARGIN = 0.005                      # mm added to every pre-test distance
RING = [0.55 + 0.05 * i for i in range(19)]           # 0.55 ... 1.45
PAD_GAP = 0.05                                        # (2026-12-10) a second via's pad keeps this far off the first's
DIRS = 48
NUDGE = (0.05, 0.1, 0.15)
NUDGE_R = (0.2, 0.25, 0.3, 0.4, 0.5)                  # router vias only (--plan)
RET_RING = [round(0.66 + 0.02 * i, 3) for i in range(18)]   # 0.66 ... 1.00
DRC_KINDS = ("clearance", "hole_clearance", "hole_to_hole", "shorting_items", "tracks_crossing", "copper_edge_clearance",
             "drill_out_of_range", "via_diameter", "annular_width", "holes_co_located", "track_dangling", "via_dangling",
             "items_not_allowed", "track_width")
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def env_clean():
    return {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")}


def checks_json(board, rules):
    """checks.py --only RULES --json on the board: {rule name: its dict}"""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "c.json")
        subprocess.run(["python3", os.path.join(HERE, "checks.py"), board, "--only", ",".join(rules), "--json", j],
                       cwd=M, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env_clean())
        d = json.load(open(j))
    return {r["name"]: r for r in d["rules"]}


def drc(board):
    """{uuid: [kinds]} of every item DRC names in a DRC_KINDS violation (every severity), and the unconnected items
    (a list of their positions, mm)."""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    hit = collections.defaultdict(list)
    for v in d.get("violations", []):
        if v.get("type") in DRC_KINDS:
            its = v.get("items", [])
            for i in its:
                other = [o.get("description", "")[:60] for o in its if o is not i]
                hit[i.get("uuid")].append(v.get("type") + (" with " + other[0] if other else ""))
    unc = []                                     # [(net, [(x, y) of its items that are not zones])]
    for u in d.get("unconnected_items", []):
        its = u.get("items", [])
        net = ""
        if its:
            a_, b_ = its[0]["description"].find("["), its[0]["description"].find("]")
            net = its[0]["description"][a_ + 1:b_].split("/")[-1] if a_ >= 0 else ""
        unc.append((net, [(i["pos"]["x"], i["pos"]["y"]) for i in its if not i["description"].startswith("Zone")]))
    return hit, unc


class Board:
    """The board, a 1 mm grid of its copper items, and the pre-tests."""

    def __init__(self, path, plan=None):
        self.path = path
        self.b = pcbnew.LoadBoard(path)
        self.cx, self.cy = board_frame.corner(path)
        self.CU = list(self.b.GetEnabledLayers().CuStack())
        self.LN = {L: self.b.GetLayerName(L) for L in self.CU}
        self.grid = collections.defaultdict(list)
        self.tracks = [t for t in self.b.GetTracks()]
        for t in self.tracks:
            self.put(t)
        self.pads = [p for f in self.b.GetFootprints() for p in f.Pads() if p.IsOnCopperLayer()]
        for p in self.pads:
            self.put(p)
        self.fills = [z for z in self.b.Zones() if not z.GetIsRuleArea()]
        self.keep_v = [z for z in self.b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
        self.keep_t = [z for z in self.b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
        self.edges = [d for d in self.b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
        for f in self.b.GetFootprints():
            self.edges += [g for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
        try:                            # gen/stitch.Free's no-go boxes: the GNSS cans and the filter banks' keep-outs
            import outline as O, placement as PL, board_info as BI
            self.no = [(x0 - 0.2 + BI.ORIGIN[0], y0 - 0.2 + BI.ORIGIN[1], x1 + 0.2 + BI.ORIGIN[0], y1 + 0.2 + BI.ORIGIN[1])
                       for (x0, y0, x1, y1) in O.FRAMES.values()] + \
                      [(x0 + BI.ORIGIN[0], y0 + BI.ORIGIN[1], x1 + BI.ORIGIN[0], y1 + BI.ORIGIN[1]) for (x0, y0, x1, y1) in PL.BANK_KEEP]
        except Exception as e:          # (page mm boxes)
            print("fix_vias: gen/'s keep-out boxes not read (%s): none used" % e)
            self.no = []
        self.plan = None
        if plan:
            pb = pcbnew.LoadBoard(plan)
            px, py = board_frame.corner(plan)
            self.plan = set()
            self.plan_seg = collections.defaultdict(list)
            for t in pb.GetTracks():
                self.plan.add(self._key(t, px, py))
                if t.GetClass() == "PCB_TRACK":
                    a, e = t.GetStart(), t.GetEnd()
                    self.plan_seg[(t.GetLayer(), t.GetNetname())].append(
                        ((mm(a.x) - px, mm(a.y) - py), (mm(e.x) - px, mm(e.y) - py)))

    # ---- the grid
    def cells(self, bb, pad=0):
        x0, y0 = (bb.GetLeft() - pad) // 1000000, (bb.GetTop() - pad) // 1000000
        x1, y1 = (bb.GetRight() + pad) // 1000000, (bb.GetBottom() + pad) // 1000000
        return [(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)]

    def put(self, it):
        for c in self.cells(it.GetBoundingBox()):
            self.grid[c].append(it)

    def drop(self, it):
        for c in self.cells(it.GetBoundingBox()):
            lst = self.grid.get(c)
            if lst:
                for k, o in enumerate(lst):
                    if o is it:
                        del lst[k]
                        break

    def near(self, pt, reach):
        seen, out = set(), []
        x0, y0 = (pt.x - reach) // 1000000, (pt.y - reach) // 1000000
        x1, y1 = (pt.x + reach) // 1000000, (pt.y + reach) // 1000000
        for i in range(x0, x1 + 1):
            for j in range(y0, y1 + 1):
                for it in self.grid.get((i, j), ()):
                    if id(it) not in seen:
                        seen.add(id(it))
                        out.append(it)
        return out

    def near_seg(self, a, e, reach):
        seen, out = set(), []
        x0, y0 = (min(a.x, e.x) - reach) // 1000000, (min(a.y, e.y) - reach) // 1000000
        x1, y1 = (max(a.x, e.x) + reach) // 1000000, (max(a.y, e.y) + reach) // 1000000
        for c in [(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)]:
            for it in self.grid.get(c, ()):
                if id(it) not in seen:
                    seen.add(id(it))
                    out.append(it)
        return out

    # ---- coordinates
    def P(self, x, y):
        return pcbnew.VECTOR2I(FM(x + self.cx), FM(y + self.cy))

    def xy(self, p):
        return mm(p.x) - self.cx, mm(p.y) - self.cy

    # ---- planned or router copper
    @staticmethod
    def _key(t, ox, oy):
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            return ("via", n, round(mm(p.x) - ox, 2), round(mm(p.y) - oy, 2))
        a, e = t.GetStart(), t.GetEnd()
        q = sorted([(round(mm(a.x) - ox, 2), round(mm(a.y) - oy, 2)), (round(mm(e.x) - ox, 2), round(mm(e.y) - oy, 2))])
        return (t.GetLayer(), n, q[0], q[1], round(mm(t.GetWidth()), 2))

    def tag(self, it):
        """"pad", "P" (planned copper: in the plan board), "R" (router copper), "?" (no plan board)"""
        if it.GetClass() == "PAD":
            return "pad"
        if self.plan is None:
            return "?"
        if self._key(it, self.cx, self.cy) in self.plan:
            return "P"
        if it.GetClass() == "PCB_TRACK":
            A, E = self.xy(it.GetStart()), self.xy(it.GetEnd())
            for s in self.plan_seg.get((it.GetLayer(), it.GetNetname()), ()):
                if segd(A, s) < 0.05 and segd(E, s) < 0.05:
                    return "P"
        return "R"

    # ---- pre-tests
    @staticmethod
    def hole_of(it):
        if it.GetClass() == "PCB_VIA":
            return mm(it.GetDrillValue())
        if it.GetClass() == "PAD" and it.GetDrillSize().x > 0:
            return mm(max(it.GetDrillSize().x, it.GetDrillSize().y))
        return 0.0

    @staticmethod
    def on(it, L):
        """the item's copper on L"""
        if it.GetClass() in ("PCB_TRACK", "PCB_ARC"):
            return it.GetLayer() == L
        return it.IsOnLayer(L) and it.FlashLayer(L)

    def via_blockers(self, net, pt, d, drill, flash, ignore=(), first=True):
        """other copper a through via (pad d, hole drill, flashed on the layers `flash`) at pt would hit: a list of
        (item or a word, layer name); empty when the spot passes.  first: stop at the first."""
        out = []
        r = d / 2
        for it in self.near(pt, FM(max(r + CLR, drill / 2 + H2H, r + 0.35 + PAD_GAP) + 0.05)):
            if id(it) in ignore:
                continue
            h = self.hole_of(it)
            q = it.GetPosition()
            dist = mm((q - pt).EuclideanNorm())
            if h and dist < drill / 2 + h / 2 + H2H + MARGIN:
                out.append((it, "hole"))
                if first:
                    return out
                continue
            if it.GetNetname() == net:
                # (2026-12-10) nor a pad on one of its own net's vias: touching same-net via pads count as connected on
                # every layer, so KiCad flashes both on every plane (dry2_zv93: 6 grown or moved vias 0.56-0.59 mm
                # from a 0.60 mm neighbour)
                if it.GetClass() == "PCB_VIA" and dist < r + mm(it.GetWidth(pcbnew.F_Cu)) / 2 + PAD_GAP - 1e-6:
                    out.append((it, "own via's pad"))
                    if first:
                        return out
                continue
            for L in self.CU:
                if self.on(it, L):
                    c = (r + CLR) if L in flash else (drill / 2 + HCLR)
                    if it.GetClass() in ("PCB_TRACK", "PCB_ARC"):
                        sh = it.GetEffectiveShape()
                    else:
                        sh = it.GetEffectiveShape(L)
                    if sh.Collide(pt, FM(c + MARGIN)):
                        out.append((it, self.LN[L]))
                        break
                elif h and L in flash and it.IsOnLayer(L) and dist < h / 2 + HCLR + r + MARGIN:
                    out.append((it, self.LN[L] + " hole"))
                    break
            if out and first:
                return out
        for e in self.edges:
            if e.GetEffectiveShape().Collide(pt, FM(r + EDGE + MARGIN)):
                out.append(("edge", "all"))
                if first:
                    return out
                break
        for z in self.keep_v:
            if z.Outline().Collide(pt, FM(r)):
                out.append(("keep-out", "all"))
                break
        x, y = mm(pt.x), mm(pt.y)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for (x0, y0, x1, y1) in self.no):
            out.append(("can or bank keep-out", "all"))
        return out

    def seg_blockers(self, net, a, e, w, L, ignore=(), first=True):
        out = []
        sh = pcbnew.SHAPE_SEGMENT(a, e, FM(w))
        for it in self.near_seg(a, e, FM(w / 2 + CLR + 0.05)):
            if id(it) in ignore or it.GetNetname() == net:
                continue
            if self.on(it, L):
                s2 = it.GetEffectiveShape() if it.GetClass() in ("PCB_TRACK", "PCB_ARC") else it.GetEffectiveShape(L)
                if s2.Collide(sh, FM(CLR + MARGIN)):
                    out.append((it, self.LN[L]))
            else:
                h = self.hole_of(it)
                if h and it.IsOnLayer(L) and segd_iu(it.GetPosition(), a, e) < h / 2 + HCLR + w / 2 + MARGIN:
                    out.append((it, self.LN[L] + " hole"))
            if out and first:
                return out
        for g in self.edges:
            if g.GetEffectiveShape().Collide(sh, FM(EDGE + MARGIN)):
                out.append(("edge", self.LN[L]))
                break
        for z in self.keep_t:
            if z.IsOnLayer(L) and (z.Outline().Collide(a, FM(w / 2)) or z.Outline().Collide(e, FM(w / 2))):
                out.append(("keep-out", self.LN[L]))
                break
        return out

    def zone_layers(self, net, pt, r):
        """the layers where a zone of the net (its outline, not today's fill) reaches pt + r: a via there is joined to
        it by the refill, so it keeps its pad on that layer"""
        out = set()
        for z in self.fills:
            if z.GetNetname() == net and z.Outline().Collide(pt, FM(r)):
                out |= {L for L in self.CU if z.IsOnLayer(L)}
        return out

    def own_fill(self, net, L, pt, r=0):
        if not hasattr(self, "_fby"):
            self._fby = collections.defaultdict(list)
            for z in self.fills:
                for LL in self.CU:
                    if z.IsOnLayer(LL):
                        self._fby[(z.GetNetname(), LL)].append(z)
        for z in self._fby.get((net, L), ()):
            if True:
                fp = z.GetFilledPolysList(L)
                if (fp.Collide(pt, FM(r)) if r else fp.Contains(pt)):
                    return z
        return None

    def gnd_joined(self, L, pt, drill):
        """the via's hole ring (centre and drill/2 + 0.05 round it) inside a GND fill on L"""
        rr = FM(drill / 2 + 0.05)
        ring = [pt] + [pt + pcbnew.VECTOR2I(int(rr * math.cos(k * math.pi / 4)), int(rr * math.sin(k * math.pi / 4)))
                       for k in range(8)]
        for z in self.fills:
            if z.GetNetname() == "GND" and z.IsOnLayer(L):
                fp = z.GetFilledPolysList(L)
                if all(fp.Contains(q) for q in ring):
                    return True
        return False

    def describe(self, bl):
        out = []
        for it, L in bl:
            if isinstance(it, str):
                out.append("%s (%s)" % (it, L))
            elif it.GetClass() == "PAD":
                out.append("pad %s.%s %s (%s)" % (it.GetParentFootprint().GetReference(), it.GetNumber(),
                                                  it.GetNetname().split("/")[-1], L.replace(".Cu", "")))
            else:
                out.append("%s %s %s (%s)" % (self.tag(it), "via" if it.GetClass() == "PCB_VIA" else "track",
                                              it.GetNetname().split("/")[-1] or "(no net)", L.replace(".Cu", "")))
        return sorted(set(out))


def segd(p, s):
    (ax, ay), (bx, by) = s
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-12
    u = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(ax + u * dx - p[0], ay + u * dy - p[1])


def segd_iu(p, a, e):
    return segd((mm(p.x), mm(p.y)), ((mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))))


def new_via(B, pt, d, drill, netinfo):
    v = pcbnew.PCB_VIA(B.b)
    v.SetPosition(pt); v.SetWidth(FM(d)); v.SetDrill(FM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(netinfo)
    v.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
    return v


def new_track(B, a, e, w, L, netinfo):
    t = pcbnew.PCB_TRACK(B.b)
    t.SetStart(a); t.SetEnd(e); t.SetLayer(L); t.SetWidth(FM(w)); t.SetNet(netinfo)
    return t


GEN = [0]                           # (bumped on every change: the pre-test cache's key)


class Change:
    """one candidate fix: items to add, vias to move (with their track ends), vias to resize; apply / undo"""

    def __init__(self, item, how, add=(), move=None, size=None, trims=()):
        self.item, self.how, self.add, self.move, self.size = item, how, list(add), move, size
        self.trims = list(trims)          # [(track, "s" or "e", new point)]: an existing track's end moved (a detour)
        self.old = None
        self.old_trims = []
        self.new = set(it.m_Uuid.AsString() for it in self.add)

    def apply(self, B):
        GEN[0] += 1
        for t, se, q in self.trims:
            B.drop(t)
            e0 = t.GetStart() if se == "s" else t.GetEnd()
            self.old_trims.append((t, se, pcbnew.VECTOR2I(e0.x, e0.y)))   # (a copy: GetEnd() is a reference)
            (t.SetStart if se == "s" else t.SetEnd)(q)
            B.put(t)
        for it in self.add:
            B.b.Add(it); B.put(it)
        if self.move or self.size:
            v = (self.move or self.size)[0]
            B.drop(v)
            p0 = v.GetPosition()
            self.old = (pcbnew.VECTOR2I(p0.x, p0.y), v.GetWidth(pcbnew.F_Cu), v.GetDrillValue())
            if self.move:
                v, q, ends = self.move
                for t, se in ends:
                    B.drop(t)
                    (t.SetStart if se == "s" else t.SetEnd)(q)
                    B.put(t)
                v.SetPosition(q)
            if self.size:
                v.SetWidth(FM(self.size[1])); v.SetDrill(FM(self.size[2]))
            B.put(v)

    def undo(self, B):
        GEN[0] += 1
        for it in self.add:
            B.drop(it); B.b.Remove(it)
        for t, se, q in reversed(self.old_trims):
            B.drop(t)
            (t.SetStart if se == "s" else t.SetEnd)(q)
            B.put(t)
        self.old_trims = []
        if self.old:
            v = (self.move or self.size)[0]
            B.drop(v)
            p0, w0, d0 = self.old
            if self.move:
                for t, se in self.move[2]:
                    B.drop(t)
                    (t.SetStart if se == "s" else t.SetEnd)(p0)
                    B.put(t)
            v.SetPosition(p0); v.SetWidth(w0); v.SetDrill(d0)
            B.put(v)
            self.old = None

    def touched(self):
        """ids of the existing items this change modifies (no two changes may share one: each undo is then exact)"""
        out = {id(t) for t, _se, _q in self.trims}
        if self.move:
            out |= {id(self.move[0])} | {id(t) for t, _se in self.move[2]}
        if self.size:
            out.add(id(self.size[0]))
        return out

    def uuids(self):
        out = [it.m_Uuid.AsString() for it in self.add] + [t.m_Uuid.AsString() for t, _se, _q in self.trims]
        if self.move:
            out.append(self.move[0].m_Uuid.AsString())
            out += [t.m_Uuid.AsString() for t, _ in self.move[2]]
        elif self.size:
            out.append(self.size[0].m_Uuid.AsString())
        return out


def via_at(B, x, y, net):
    best = None
    for it in B.near(B.P(x, y), FM(0.05)):
        if it.GetClass() == "PCB_VIA" and it.GetNetname().split("/")[-1] == net:
            d = math.hypot(B.xy(it.GetPosition())[0] - x, B.xy(it.GetPosition())[1] - y)
            if d < 0.011 and (best is None or d < best[0]):
                best = (d, it)
    return best[1] if best else None


def joins(B, v):
    """{layer: (kind, width)}: the via's own net's copper touching it on each layer (kind fill, track or pad)."""
    out = {}
    p, net = v.GetPosition(), v.GetNetname()
    r = v.GetWidth(pcbnew.F_Cu) // 2
    for L in B.CU:
        if B.own_fill(net, L, p, mm(r)):
            out[L] = ("fill", 9.0)
    for it in B.near(p, r + FM(0.5)):
        if it.GetNetname() != net or it is v:
            continue
        if it.GetClass() in ("PCB_TRACK", "PCB_ARC") and it.GetEffectiveShape().Collide(p, r):
            L = it.GetLayer()
            if L not in out or (out[L][0] == "track" and out[L][1] < mm(it.GetWidth())):
                out[L] = ("track", mm(it.GetWidth()))
        elif it.GetClass() == "PAD":
            for L in B.CU:
                if B.on(it, L) and it.GetEffectiveShape(L).Collide(p, r) and L not in out:
                    out[L] = ("pad", 9.0)
    return out


def chain(B, v, L, reach=2.5):
    """own-net tracks on L joined to the via (touching it, or end to end from those), within reach mm"""
    net, p = v.GetNetname(), v.GetPosition()
    pool = [t for t in B.near(p, FM(reach)) if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and t.GetLayer() == L]
    got = [t for t in pool if t.GetEffectiveShape().Collide(p, v.GetWidth(pcbnew.F_Cu) // 2)]
    grew = True
    while grew:
        grew = False
        for t in pool:
            if any(t is g for g in got):
                continue
            for g in got:
                gs = g.GetEffectiveShape()
                if gs.Collide(t.GetStart(), 1000) or gs.Collide(t.GetEnd(), 1000) or \
                        t.GetEffectiveShape().Collide(g.GetStart(), 1000) or t.GetEffectiveShape().Collide(g.GetEnd(), 1000):
                    got.append(t)
                    grew = True
                    break
    return got


def is_trunk_contacts(kinds):
    """checks.py via_contacts' trunk test on {layer: (kind, width)}"""
    wide = [L for L, (k, w) in kinds.items() if k == "fill" or (k == "track" and w >= TRUNK_W - 1e-6)]
    return len(wide) >= 2 or (len(wide) >= 1 and len(kinds) >= 2)


NUDGE_PLANNED = [False]             # --nudge-planned: nudge may move a planned ground via too (a ruling; off by default)
# (the coordinator, 2026-12-10: the pre-ruling allows a planned via's nudge outside the EM boxes only; one inside a box
# comes to the coordinator) the boxes, board mm, as tools/rc3/s6_list.py's BOXES and plan_in.py's
EM_BOXES = {"bankA": (0.5, 68.0, 33.0, 109.5), "bankB": (47.0, 68.0, 79.5, 109.5), "lineA": (9.0, 109.5, 19.0, 155.5),
            "lineB": (61.0, 109.5, 71.0, 155.5), "legs0": (5.0, 50.0, 26.0, 68.0), "legs1": (54.0, 50.0, 75.0, 68.0),
            "lane0": (18.0, 26.0, 38.0, 60.0), "lane1": (42.0, 26.0, 62.0, 60.0)}


def in_em_box(x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in EM_BOXES.values())
NARROW = [False]                    # --narrow: a trunk via's second via may be 0.45/0.25 on stubs under TRUNK_W (not itself trunk)


def pair_cands(B, v, row, amps):
    """candidate Changes for a lone via, best first"""
    net, ni = v.GetNetname(), v.GetNet()
    p0 = v.GetPosition()
    x0, y0 = B.xy(p0)
    js = joins(B, v)
    if len(js) < 2:
        return [], "joins %d layer(s)" % len(js)
    trunk = bool(row.get("trunk"))
    chains = {L: chain(B, v, L) for L, (k, w) in js.items() if k == "track"}
    fill = {L: B.own_fill(net, L, p0, mm(v.GetWidth(pcbnew.F_Cu)) / 2) for L, (k, w) in js.items() if k == "fill"}
    # spots: the ring, points along the via's chains, the net's SMD pads near it
    spots = set()
    for rr in RING:
        for k in range(DIRS):
            a = 2 * math.pi * k / DIRS
            spots.add((round(x0 + rr * math.cos(a), 3), round(y0 + rr * math.sin(a), 3)))
    for L, ts in chains.items():
        for t in ts:
            (ax, ay), (ex, ey) = B.xy(t.GetStart()), B.xy(t.GetEnd())
            n = max(1, int(math.hypot(ex - ax, ey - ay) / 0.05))
            for i in range(n + 1):
                spots.add((round(ax + (ex - ax) * i / n, 3), round(ay + (ey - ay) * i / n, 3)))
    pads = [it for it in B.near(p0, FM(LONE_REACH + 1.0)) if it.GetClass() == "PAD" and it.GetNetname() == net and
            it.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    for pd in pads:
        bb = pd.GetBoundingBox()
        for i in range(-4, 5):
            for j in range(-4, 5):
                spots.add((round(mm(bb.GetCenter().x) - B.cx + i * mm(bb.GetWidth()) / 10, 3),
                           round(mm(bb.GetCenter().y) - B.cy + j * mm(bb.GetHeight()) / 10, 3)))
    cur = amps
    out = []
    sizes = [TRUNK_VIA] + ([OTHER_VIA] if not trunk or NARROW[0] else [])
    for (x, y) in spots:
        dd = math.hypot(x - x0, y - y0)
        if dd < 0.55 - 1e-6 or dd > LONE_REACH - 0.02:
            continue
        pt = B.P(x, y)
        # what joins the new via on each layer the first one joins
        need, kinds, inpad = [], {}, False
        for L, (k, w) in js.items():
            if k == "fill" and fill.get(L) is not None and fill[L].GetFilledPolysList(L).Contains(pt):
                kinds[L] = ("fill", 9.0)
                continue
            hitc = [t for t in chains.get(L, ()) if t.GetEffectiveShape().Collide(pt, 0)]
            if hitc:
                kinds[L] = ("track", max(mm(t.GetWidth()) for t in hitc))
                continue
            hp = [pd for pd in pads if B.on(pd, L) and pd.GetEffectiveShape(L).Collide(pt, 0)]
            if hp:
                kinds[L] = ("pad", 9.0)
                inpad = True
                continue
            need.append((L, k, w))
        for d, drill in sizes:
            # (the coordinator, 2026-12-10) the two pads apart: same-net vias whose pads touch are joined on every
            # layer in KiCad's connectivity, so both keep their pads on every plane and the planes clear 0.5 mm round
            # them (dry_zv93: 84 such pairs; G1_N1's In2 line lost its In3 reference beside one +5V pair)
            if dd < (d + max(mm(v.GetWidth(pcbnew.F_Cu)), TRUNK_VIA[0])) / 2 + PAD_GAP - 1e-6:
                continue
            if d >= TRUNK_VIA[0]:
                widths = (0.5, 0.4, 0.3)
            elif trunk:
                widths = (0.45, 0.4, 0.3)
            else:
                widths = (min(0.45, max(0.25, max(w for L, k, w in need if k == "track") if any(k == "track" for L, k, w in need) else 0.3)),)
            for ws in widths:
                kk = dict(kinds)
                for L, k, w in need:
                    kk[L] = ("track", ws if k != "track" or trunk else min(ws, max(w, 0.25)))
                new_trunk = is_trunk_contacts(kk)
                if new_trunk and d < TRUNK_VIA[0] - 1e-6:
                    continue                       # (a trunk via must be 0.60/0.30)
                if cur is not None and new_trunk and cur / 2 > VIA_AMPS * drill / 0.30 + 1e-9:
                    continue                       # (the new via would be over current)
                if cur is not None and trunk and mm(v.GetDrillValue()) >= TRUNK_VIA[1] - 1e-6 and \
                        cur / 2 > VIA_AMPS * mm(v.GetDrillValue()) / 0.30 + 1e-9:
                    continue                       # (the first via would still be over current)
                score = (len(need), sum(math.hypot(x - x0, y - y0) for _ in need), 0 if d >= TRUNK_VIA[0] else 1,
                         1 if inpad else 0, -ws, dd)
                out.append((score, x, y, d, drill, [(L, kk[L][1]) for L, k, w in need], inpad, kk))
    out.sort(key=lambda q: q[0])
    return out, None


def detours(A, E, S, need, w):
    """polylines (board mm) that take the segment A-E round the circle of radius `need` about S, each [A1, A2, B2, B1]
    with A1, B1 on the segment (A-A1 and B1-E kept) and 45-degree jogs; the side away from S first."""
    ax, ay = A; ex, ey = E; sx, sy = S
    L = math.hypot(ex - ax, ey - ay)
    if L < 1e-6:
        return []
    ux, uy = (ex - ax) / L, (ey - ay) / L
    t = (sx - ax) * ux + (sy - ay) * uy
    fx, fy = ax + t * ux, ay + t * uy
    h = math.hypot(fx - sx, fy - sy)
    if h >= need:
        return []
    nx, ny = ((fx - sx) / h, (fy - sy) / h) if h > 1e-6 else (-uy, ux)
    out = []
    for side in (1, -1):
        d = (need - h) if side == 1 else (need + h)
        mx, my = nx * side, ny * side
        for extra in (0.0, 0.05, 0.1, 0.2, 0.3):
            s0 = math.sqrt(max(need * need - h * h, 0.0)) + extra
            if side == -1:
                s0 = max(s0, need + extra)
            t1, t2 = t - s0 - d, t + s0 + d
            if t1 < 0.02 or t2 > L - 0.02:
                break
            P1 = (ax + t1 * ux, ay + t1 * uy)
            P2 = (ax + (t - s0) * ux + d * mx, ay + (t - s0) * uy + d * my)
            P3 = (ax + (t + s0) * ux + d * mx, ay + (t + s0) * uy + d * my)
            P4 = (ax + t2 * ux, ay + t2 * uy)
            pl = [P1, P2, P3, P4]
            if all(segd(S, (pl[i], pl[i + 1])) >= need - 1e-4 for i in range(3)):
                out.append((side, pl))
                break
    return out


def run(a):
    only = {"pair", "grow", "ret", "nudge", "shove"}
    if "--only" in a:
        k = a.index("--only"); only = set(a[k + 1].split(",")); del a[k:k + 2]
    plan = None
    if "--plan" in a:
        k = a.index("--plan"); plan = os.path.abspath(a[k + 1]); del a[k:k + 2]
    rounds = 10
    if "--rounds" in a:
        k = a.index("--rounds"); rounds = int(a[k + 1]); del a[k:k + 2]
    if "--nudge-planned" in a:
        a.remove("--nudge-planned"); NUDGE_PLANNED[0] = True
    if "--narrow" in a:
        a.remove("--narrow"); NARROW[0] = True
    dry = "--dry" in a
    if dry:
        a.remove("--dry")
    jout = None
    if "--json" in a:
        k = a.index("--json"); jout = os.path.abspath(a[k + 1]); del a[k:k + 2]
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(os.path.splitext(src)[0] + ext):
            shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir) and os.path.abspath(cdir) != os.path.join(os.path.dirname(dst), "checks"):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    if src != dst:
        shutil.copy(src, dst)
    pre, unc_0 = drc(dst) if not dry else ({}, [])   # (items DRC named before: not this tool's)
    n_open0 = len(unc_0)
    rows = checks_json(dst, ["power_vias", "fast_return"])
    pv, fr = rows["power_vias"], rows["fast_return"]
    print("fix_vias: power_vias %d, fast_return %d (checks.py) on %s; unconnected %d" % (
        pv["number"], fr["number"], src, n_open0), flush=True)
    B = Board(dst, plan)
    amps = {}
    for t in pv.get("table", []):
        amps[t["net"]] = t.get("current")
    # the fast nets (checks.py's test: gen/routes' names, the RF class) for the AWAY rule
    sys.argv.append("--inside")
    import checks as C              # noqa: E402
    sys.argv.remove("--inside")
    names = set(t.GetNetname() for t in B.tracks)
    rf, _src = C.rf_nets(dst, {}, names)
    fastv = [t for t in B.tracks if t.GetClass() == "PCB_VIA" and t.GetNetname().split("/")[-1] != "GND" and
             (C.is_fast(t.GetNetname()) or t.GetNetname() in rf)]
    fxy = [B.xy(t.GetPosition()) for t in fastv]
    gnd = B.b.GetNetInfo().GetNetItem("GND")
    fails_xy = [tuple(r["at"]) for r in fr.get("items", [])]
    pending = []                                      # [name, row, [candidate generator state], ...]
    report = collections.OrderedDict()
    # ---- power_vias
    from in2_guard import In2Guard                    # (2026-12-10: no grown or paired rail via by an In2 50 ohm line)
    guard = In2Guard(B.b)
    for r in pv.get("items", []):
        x, y = r["at"]
        v = via_at(B, x, y, r["net"])
        name = "%s (%.2f, %.2f)" % (r["net"], x, y)
        if v is None:
            report[name] = ("left", "via not found"); continue
        w = r["why"]
        small = any(s.startswith("trunk under") for s in w)
        lone = any(s.startswith("trunk with no") or s == "lone on a gated rail" for s in w) or \
            (any(s.startswith("trunk at") for s in w) and r.get("share", 1) < 2)
        if small and "grow" in only:
            pending.append(dict(name=name + " grow", kind="grow", v=v, row=r, cands=None))
        if lone and "pair" in only:
            pending.append(dict(name=name + " pair", kind="pair", v=v, row=r, cands=None))
        if any(s.startswith("trunk at") for s in w) and not small and not lone:
            report[name + " amps"] = ("left", "over current with %d vias within %.1f mm" % (r.get("share", 1), LONE_REACH))
    # ---- fast_return
    for r in fr.get("items", []):
        x, y = r["at"]
        v = via_at(B, x, y, r["net"])
        name = "%s (%.2f, %.2f) %.2f mm" % (r["net"], x, y, r["d"])
        if v is None:
            report[name] = ("left", "via not found"); continue
        if "ret" in only or "nudge" in only:
            pending.append(dict(name=name + " ret", kind="ret", v=v, row=r, cands=None))
    print("fix_vias: %d items: %s" % (len(pending), ", ".join("%s %d" % kv for kv in collections.Counter(
        p["kind"] for p in pending).items())), flush=True)

    def gen_cands(p):
        """a list of (Change builder) for the item, best first (lazily pre-tested each round)"""
        v, r = p["v"], p["row"]
        net, ni = v.GetNetname(), v.GetNet()
        p0 = v.GetPosition()
        x0, y0 = B.xy(p0)
        out = []
        if p["kind"] == "pair":
            cands, why = pair_cands(B, v, r, amps.get(r["net"]))
            p["why0"] = why
            for score, x, y, d, drill, stubs, inpad, kk in cands:
                out.append(("pair", x, y, d, drill, stubs, inpad))
        elif p["kind"] == "grow":
            out.append(("grow", x0, y0, 0.0))
            inpad = any(it.GetClass() == "PAD" and it.GetNetname() == net and it.HitTest(p0)
                        for it in B.near(p0, FM(0.5)))
            if not inpad:
                far = NUDGE + (NUDGE_R if B.plan is not None and B.tag(v) == "R" else ())
                for rr in far:
                    for k in range(16):
                        a = 2 * math.pi * k / 16
                        out.append(("grow", x0 + rr * math.cos(a), y0 + rr * math.sin(a), rr))
        else:
            others = [(fx, fy) for (fx, fy) in fxy if math.hypot(fx - x0, fy - y0) > 1e-3]
            if "ret" in only:
                for rr in sorted(RET_RING, key=lambda q: (abs(q - 0.95), q)):
                    for k in range(72):
                        a = 2 * math.pi * k / 72
                        x, y = x0 + rr * math.cos(a), y0 + rr * math.sin(a)
                        if all(math.hypot(x - fx, y - fy) >= AWAY - 1e-6 for fx, fy in others):
                            out.append(("ret", x, y))
            if "nudge" in only:
                for g in B.near(p0, FM(1.6)):
                    if g.GetClass() != "PCB_VIA" or g.GetNetname() != "GND" or B.plan is None or \
                            (B.tag(g) != "R" and not NUDGE_PLANNED[0]):
                        continue                   # (router ground vias only: a planned one is the plan's)
                    gx, gy = B.xy(g.GetPosition())
                    if B.tag(g) != "R" and in_em_box(gx, gy):
                        continue                   # (a planned via in an EM box is not nudged: the coordinator's)
                    dg = math.hypot(gx - x0, gy - y0)
                    if not (RETURN_REACH < dg <= 1.5):
                        continue
                    if any(t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND" and
                           (g.GetEffectiveShape(t.GetLayer()).Collide(t.GetStart(), 0) or
                            g.GetEffectiveShape(t.GetLayer()).Collide(t.GetEnd(), 0)) for t in B.near(g.GetPosition(), FM(0.5))):
                        continue                   # (a via with a track: a pad's, not a stitch)
                    served = [(fx, fy) for fx, fy in fxy if math.hypot(fx - gx, fy - gy) <= RETURN_REACH + 1e-6]
                    wanting = [(fx, fy) for fx, fy in fails_xy if math.hypot(fx - gx, fy - gy) <= 1.5 and
                               math.hypot(fx - x0, fy - y0) > 1e-3]
                    spots = []
                    for i in range(-10, 11):
                        for j in range(-10, 11):
                            x, y = gx + 0.05 * i, gy + 0.05 * j
                            dm = math.hypot(x - gx, y - gy)
                            if dm > 0.5 or math.hypot(x - x0, y - y0) > RETURN_REACH - 0.01:
                                continue
                            if any(math.hypot(x - fx, y - fy) < AWAY - 1e-6 for fx, fy in fxy):
                                continue
                            if any(math.hypot(x - fx, y - fy) > RETURN_REACH - 0.01 for fx, fy in served):
                                continue
                            more = sum(1 for fx, fy in wanting if math.hypot(x - fx, y - fy) <= RETURN_REACH - 0.01)
                            spots.append((-more, dm, x, y))
                    for _m, _d, x, y in sorted(spots):
                        out.append(("nudge", x, y, g))
        return out

    def build(p, c):
        """pre-test one candidate; a Change, or None (and the blockers)"""
        v = p["v"]
        net, ni = v.GetNetname(), v.GetNet()
        p0 = v.GetPosition()
        if c[0] in ("pair", "grow") and guard.near(B.P(c[1], c[2])):
            return None, [("within %.1f mm of an In2 50 ohm line (in2_guard.py)" % (guard.reach / 1e6), "In2")]
        if c[0] == "pair":
            _k, x, y, d, drill, stubs, inpad = c
            pt = B.P(x, y)
            if "js" not in p:
                p["js"] = set(joins(B, v))
            flash = {pcbnew.F_Cu, pcbnew.B_Cu} | B.zone_layers(net, pt, d / 2) | set(L for L, w in stubs) | p["js"]
            ck = (round(x, 3), round(y, 3), d, drill, frozenset(flash), GEN[0])
            if ck not in p["vc"]:
                p["vc"][ck] = B.via_blockers(net, pt, d, drill, flash)
            bl = p["vc"][ck]
            if bl:
                return None, bl
            adds = [new_via(B, pt, d, drill, ni)]
            for L, w in stubs:
                bl = B.seg_blockers(net, p0, pt, w, L)
                if bl:
                    return None, bl
                adds.append(new_track(B, p0, pt, w, L, ni))
            return Change(p["name"], "second via %.2f/%.2f at (%.2f, %.2f)%s%s" % (
                d, drill, x, y, (", stubs " + ", ".join("%s %.2f" % (B.LN[L].replace(".Cu", ""), w) for L, w in stubs))
                if stubs else " on its own copper", " (in pad)" if inpad else ""), add=adds), None
        if c[0] == "grow":
            _k, x, y, rr = c
            pt = B.P(x, y)
            flash = {pcbnew.F_Cu, pcbnew.B_Cu} | set(joins(B, v)) | B.zone_layers(net, pt, TRUNK_VIA[0] / 2)
            ends = []
            for t in B.near(p0, FM(0.6)):
                if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net:
                    if (t.GetStart() - p0).EuclideanNorm() < 1000:
                        ends.append((t, "s"))
                    if (t.GetEnd() - p0).EuclideanNorm() < 1000:
                        ends.append((t, "e"))
            ign = {id(v)} | {id(t) for t, _ in ends}
            bl = B.via_blockers(net, pt, TRUNK_VIA[0], TRUNK_VIA[1], flash, ignore=ign)
            if bl:
                return None, bl
            if rr:
                for t, se in ends:
                    other = t.GetEnd() if se == "s" else t.GetStart()
                    bl = B.seg_blockers(net, other, pt, mm(t.GetWidth()), t.GetLayer(), ignore=ign)
                    if bl:
                        return None, bl
                return Change(p["name"], "grown to %.2f/%.2f, moved %.2f mm with %d track ends" % (
                    TRUNK_VIA[0], TRUNK_VIA[1], rr, len(ends)), move=(v, pt, ends), size=(v, TRUNK_VIA[0], TRUNK_VIA[1])), None
            return Change(p["name"], "grown to %.2f/%.2f in place" % TRUNK_VIA, size=(v, TRUNK_VIA[0], TRUNK_VIA[1])), None
        if c[0] == "ret":
            _k, x, y = c
            pt = B.P(x, y)
            j1, j4 = B.gnd_joined(pcbnew.In1_Cu, pt, GND_VIA[1]), B.gnd_joined(pcbnew.In4_Cu, pt, GND_VIA[1])
            if not (j1 or j4):
                return None, [("no ground fill on In1 or In4", "In1/In4")]
            if sum(1 for L in B.CU if B.gnd_joined(L, pt, GND_VIA[1])) < 2:
                return None, [("ground fill on one layer only (a dangling via)", "all")]
            flash = {pcbnew.F_Cu, pcbnew.B_Cu} | B.zone_layers("GND", pt, GND_VIA[0] / 2)
            bl = B.via_blockers("GND", pt, GND_VIA[0], GND_VIA[1], flash)
            if bl:
                return None, bl
            return Change(p["name"], "ground via at (%.2f, %.2f), %.2f mm, on %s" % (
                x, y, math.hypot(x - B.xy(p0)[0], y - B.xy(p0)[1]), "In1+In4" if j1 and j4 else ("In1" if j1 else "In4")),
                add=[new_via(B, pt, GND_VIA[0], GND_VIA[1], gnd)]), (0 if j1 and j4 else 1)
        if c[0] == "shove":
            return c[3](), None
        if c[0] == "nudge":
            _k, x, y, g = c
            pt = B.P(x, y)
            if not (B.gnd_joined(pcbnew.In1_Cu, pt, mm(g.GetDrillValue())) or B.gnd_joined(pcbnew.In4_Cu, pt, mm(g.GetDrillValue()))):
                return None, [("no ground fill on In1 or In4", "In1/In4")]
            flash = {pcbnew.F_Cu, pcbnew.B_Cu} | B.zone_layers("GND", pt, mm(g.GetWidth(pcbnew.F_Cu)) / 2)
            bl = B.via_blockers("GND", pt, mm(g.GetWidth(pcbnew.F_Cu)), mm(g.GetDrillValue()), flash, ignore={id(g)})
            if bl:
                return None, bl
            gx, gy = B.xy(g.GetPosition())
            return Change(p["name"], "ground via (%.2f, %.2f) moved %.2f mm to (%.2f, %.2f)" % (
                gx, gy, math.hypot(x - gx, y - gy), x, y), move=(g, pt, [])), None
        return None, []

    pro = os.path.splitext(dst)[0] + ".kicad_pro"
    pats = json.load(open(pro))["net_settings"].get("netclass_patterns") or [] if os.path.exists(pro) else []

    def netclass(n):
        import fnmatch
        for q in pats:
            if fnmatch.fnmatchcase(n, q["pattern"]) or fnmatch.fnmatchcase(n.split("/")[-1], q["pattern"]):
                return q["netclass"]
        return "Default"

    def shoveable(t):
        n = t.GetNetname()
        if t.GetClass() != "PCB_TRACK" or not n or n.split("/")[-1] == "GND" or C.is_fast(n) or n in rf:
            return False
        cls = netclass(n)
        if B.tag(t) == "R" and cls == "Default" and not C.like(n, C.RAILS):
            return True
        # (the coordinator, 2026-12-10: --nudge-planned's pre-ruling) a planned slow row's track, or a rail's (Power,
        # Power_5V: the detour keeps its width; not Heater), may be taken round a ground via too, if both its ends lie
        # outside every EM box
        if not NUDGE_PLANNED[0] or cls not in ("Default", "Power", "Power_5V"):
            return False
        return not in_em_box(*B.xy(t.GetStart())) and not in_em_box(*B.xy(t.GetEnd()))

    def via_spec(p, c):
        """(x, y, pad, drill, flash, ignore, stubs) of a candidate's via"""
        v = p["v"]
        net = v.GetNetname()
        if c[0] == "pair":
            _k, x, y, d, drill, stubs, inpad = c
            pt = B.P(x, y)
            fl = {pcbnew.F_Cu, pcbnew.B_Cu} | B.zone_layers(net, pt, d / 2) | set(L for L, w in stubs) | \
                set(joins(B, v))
            return x, y, d, drill, fl, set(), stubs
        if c[0] == "ret":
            pt = B.P(c[1], c[2])
            if not (B.gnd_joined(pcbnew.In1_Cu, pt, GND_VIA[1]) or B.gnd_joined(pcbnew.In4_Cu, pt, GND_VIA[1])) or \
                    sum(1 for L in B.CU if B.gnd_joined(L, pt, GND_VIA[1])) < 2:
                return None
            return c[1], c[2], GND_VIA[0], GND_VIA[1], {pcbnew.F_Cu, pcbnew.B_Cu} | B.zone_layers("GND", pt, GND_VIA[0] / 2), \
                set(), []
        if c[0] == "grow" and not c[3]:
            return c[1], c[2], TRUNK_VIA[0], TRUNK_VIA[1], {pcbnew.F_Cu, pcbnew.B_Cu} | set(joins(B, v)) | \
                B.zone_layers(v.GetNetname(), B.P(c[1], c[2]), TRUNK_VIA[0] / 2), {id(v)}, []
        return None

    def shove_cands(p):
        """("shove", x, y, factory) for each spot whose via is walled only by one or two router tracks of slow nets
        (and whose stubs are clear): each track taken round the via by a 45-degree detour (detours())"""
        out = []
        v = p["v"]
        net, ni = v.GetNetname(), v.GetNet()
        for c in p["all"][:600]:
            if c[0] in ("pair", "grow") and guard.near(B.P(c[1], c[2])):
                continue                             # (in2_guard.py)
            sp = via_spec(p, c)
            if sp is None:
                continue
            x, y, d, drill, fl, ign, stubs = sp
            pt = B.P(x, y)
            bl = B.via_blockers(net if c[0] != "ret" else "GND", pt, d, drill, fl, ignore=ign, first=False)
            if not bl:
                continue
            ts = []
            for it, L in bl:
                if isinstance(it, str) or not shoveable(it) or L.endswith("hole"):
                    ts = None
                    break
                if not any(it is q for q in ts):
                    ts.append(it)
            if not ts or len(ts) > 2:
                continue
            if any(B.seg_blockers(net, v.GetPosition(), pt, w, L, ignore={id(q) for q in ts}) for L, w in stubs):
                continue

            def factory(c=c, x=x, y=y, d=d, drill=drill, fl=fl, ign=ign, stubs=stubs, ts=tuple(ts)):
                pt = B.P(x, y)
                vnet = net if c[0] != "ret" else "GND"
                plan_ = []
                for T in ts:
                    L = T.GetLayer()
                    w = mm(T.GetWidth())
                    need = (d / 2 + CLR if L in fl else drill / 2 + HCLR) + w / 2 + 0.01
                    A, E = B.xy(T.GetStart()), B.xy(T.GetEnd())
                    ok = None
                    for side, pl in detours(A, E, (x, y), need, w):
                        segs = [pl[0], pl[1], pl[2], pl[3], E]
                        if any(B.seg_blockers(T.GetNetname(), B.P(*segs[i]), B.P(*segs[i + 1]), w, L,
                                              ignore={id(q) for q in ts}) for i in range(4)):
                            continue
                        ok = (T, pl, segs)
                        break
                    if ok is None:
                        return None
                    plan_.append(ok)
                if len(plan_) == 2:                  # (two detours on one layer must keep clear of each other)
                    (T1, _p1, s1), (T2, _p2, s2) = plan_
                    if T1.GetLayer() == T2.GetLayer() and any(
                            pcbnew.SHAPE_SEGMENT(B.P(*s1[i]), B.P(*s1[i + 1]), T1.GetWidth()).Collide(
                                pcbnew.SHAPE_SEGMENT(B.P(*s2[j]), B.P(*s2[j + 1]), T2.GetWidth()), FM(CLR + MARGIN))
                            for i in range(4) for j in range(4)):
                        return None
                ign2 = set(ign) | {id(q) for q in ts}
                if B.via_blockers(vnet, pt, d, drill, fl, ignore=ign2):
                    return None
                adds, trims, how = [], [], []
                if c[0] == "grow":
                    ch_size = (v, TRUNK_VIA[0], TRUNK_VIA[1])
                    how.append("grown to %.2f/%.2f in place" % TRUNK_VIA)
                else:
                    ch_size = None
                    adds.append(new_via(B, pt, d, drill, gnd if c[0] == "ret" else ni))
                    how.append(("ground via %.2f/%.2f at (%.2f, %.2f)" if c[0] == "ret" else
                                "second via %.2f/%.2f at (%.2f, %.2f)") % (d, drill, x, y))
                    for L, w in stubs:
                        adds.append(new_track(B, v.GetPosition(), pt, w, L, ni))
                for T, pl, segs in plan_:
                    trims.append((T, "e", B.P(*segs[0])))
                    for i in range(4):
                        adds.append(new_track(B, B.P(*segs[i]), B.P(*segs[i + 1]), mm(T.GetWidth()), T.GetLayer(), T.GetNet()))
                    how.append("router track %s (%s) taken round it" % (T.GetNetname().split("/")[-1],
                                                                       B.LN[T.GetLayer()].replace(".Cu", "")))
                return Change(p["name"], "; ".join(how), add=adds, size=ch_size, trims=trims)
            out.append(("shove", x, y, factory))
        return out

    # ---- the rounds: each pending item's next candidate that passes the pre-test, then DRC
    for p in pending:
        cl = gen_cands(p)
        if p["kind"] == "ret":                          # (both planes first, then either, the ring order kept)
            ok2, ok1 = [], []
            for c in cl:
                if c[0] != "ret":
                    continue
                pt = B.P(c[1], c[2])
                (ok2 if B.gnd_joined(pcbnew.In1_Cu, pt, GND_VIA[1]) and B.gnd_joined(pcbnew.In4_Cu, pt, GND_VIA[1])
                 else ok1).append(c)
            cl = ok2 + ok1 + [c for c in cl if c[0] == "nudge"]
        p["cands"], p["all"] = cl, list(cl)
        p["vc"] = {}                                  # (the via pre-test's cache, keyed by GEN)
        p["done"], p["tried"], p["try"] = None, 0, None
    used_g = set()                                       # (a ground via moved for one item is not moved for another)
    base = collections.Counter(n for n, _ in unc_0)

    def grown(unc):
        """the unconnected items of each net whose count grew"""
        c = collections.Counter(n for n, _ in unc)
        return [(n, pts) for n, pts in unc if c[n] > base[n]]

    def blamed(trying, unc_new):
        """the changes of this round a grown net's new pieces point to: its own net's items, or anything within 3 mm
        of its items; all of them when none does"""
        nets = set(n for n, _ in unc_new)
        out = []
        for p in trying:
            ch = p["try"]
            its = list(ch.add) + [t for t, _se, _q in ch.trims] + ([ch.move[0]] if ch.move else [])
            pts = [(mm(it.GetPosition().x), mm(it.GetPosition().y)) for it in its]
            if any(it.GetNetname().split("/")[-1] in nets for it in its) or any(
                    math.hypot(px - ux, py - uy) < 3.0 for px, py in pts for _n, u in unc_new for ux, uy in u):
                out.append(p)
        return out or list(trying)

    def refused(ch, hit):
        for u in ch.uuids():
            if u in hit and (u in ch.new or u not in pre or len(hit[u]) > len(pre[u])):
                return True
        return False

    if dry:                                          # (--dry: the pre-test alone, each item's first spot that passes)
        n = collections.Counter()
        for p in pending:
            while p["cands"]:
                c = p["cands"].pop(0)
                ch, _bl = build(p, c)
                if ch is not None:
                    ch.apply(B)
                    print("  SPOT  %-46s %s" % (p["name"], ch.how))
                    n[p["kind"]] += 1
                    break
            else:
                print("  NONE  %-46s" % p["name"])
        print("fix_vias --dry: a spot passes the pre-test for %s" % ", ".join("%s %d of %d" % (
            k, n[k], sum(1 for p in pending if p["kind"] == k)) for k in ("pair", "grow", "ret")))
        return 0
    def served_now(p):
        """the item no longer fails: a ground via within RETURN_REACH (ret), a via of its net within LONE_REACH (pair)"""
        v = p["v"]
        q = v.GetPosition()
        if p["kind"] == "ret":
            return any(it.GetClass() == "PCB_VIA" and it.GetNetname() == "GND" and
                       (it.GetPosition() - q).EuclideanNorm() <= FM(RETURN_REACH) for it in B.near(q, FM(RETURN_REACH)))
        if p["kind"] == "pair":
            return any(it.GetClass() == "PCB_VIA" and it is not v and it.GetNetname() == v.GetNetname() and
                       (it.GetPosition() - q).EuclideanNorm() <= FM(LONE_REACH - 0.01) for it in B.near(q, FM(LONE_REACH)))
        return False

    TOUCHED = set()                                   # (existing items a live change modifies: one change each)
    applied = []                                      # (every live change, in the order applied: undone last first)

    def undo(p, ch):
        ch.undo(B)
        TOUCHED.difference_update(ch.touched())
        applied.remove(ch)
        if ch.move and p["kind"] == "ret":
            used_g.discard(id(ch.move[0]))

    def do_rounds(label, nrounds):
        for rnd in range(nrounds):
            trying = []
            for p in pending:
                if p["done"] is not None or not p["cands"]:
                    continue
                if served_now(p):
                    p["done"] = Change(p["name"], "served by another item's change")
                    p["served"] = True
                    continue
                while p["cands"]:
                    c = p["cands"].pop(0)
                    if c[0] == "nudge" and id(c[3]) in used_g:
                        continue
                    ch, _bl = build(p, c)
                    if ch is None or ch.touched() & TOUCHED:
                        continue
                    if c[0] == "nudge":
                        used_g.add(id(c[3]))
                    ch.apply(B)
                    TOUCHED.update(ch.touched())
                    applied.append(ch)
                    p["try"] = ch
                    p["tried"] += 1
                    trying.append(p)
                    break
            if not trying:
                break
            B.b.Save(dst)
            hit, unc = drc(dst)
            unc_new = grown(unc)
            blame = blamed(trying, unc_new) if unc_new else []
            bad = 0
            for p in reversed(trying):
                ch = p["try"]
                if refused(ch, hit) or any(p is q for q in blame):
                    kinds = [k for u in ch.uuids() if u in hit for k in hit[u]] or ["a new unconnected item"]
                    p.setdefault("drc_why", collections.Counter()).update(set(k.split(" with ")[0] for k in kinds))
                    p.setdefault("drc_eg", kinds[0])
                    undo(p, ch)
                    p["try"] = None
                    bad += 1
                else:
                    p["done"] = ch
            print("fix_vias: %s round %d: %d tried, %d kept, %d undone by DRC; unconnected %d (%d on nets whose count grew)" % (
                label, rnd + 1, len(trying), len(trying) - bad, bad, len(unc), len(unc_new)), flush=True)
            if unc_new:                               # (the blamed ones are undone: is the count back?)
                B.b.Save(dst)
                _h, unc2 = drc(dst)
                if grown(unc2):
                    kept = [p for p in trying if p["done"] is not None and p["done"] is p["try"]]
                    for p in reversed(kept):
                        undo(p, p["done"]); p["done"] = None; p["try"] = None
                    print("fix_vias: %s round %d: still %d unconnected: this round's %d other changes undone too" % (
                        label, rnd + 1, len(unc2), len(kept)), flush=True)

    do_rounds("spots", rounds)
    # ---- shove: an item still without a fix whose spot is walled only by router tracks of slow nets (with --plan)
    if B.plan is not None and "shove" in only:
        nshove = 0
        for p in pending:
            if p["done"] is not None:
                continue
            p["cands"] = shove_cands(p)
            nshove += bool(p["cands"])
        print("fix_vias: shove: %d items with a spot walled only by router tracks of slow nets" % nshove, flush=True)
        do_rounds("shove", rounds)
    # a last sweep: a change DRC still names is undone (last applied first); the unconnected count is only reported
    for _ in range(3):
        B.b.Save(dst)
        hit, unc = drc(dst)
        bad = 0
        for ch in list(reversed(applied)):
            p = next(q for q in pending if q["done"] is ch)
            if refused(ch, hit):
                undo(p, ch); p["done"] = None; bad += 1
        if grown(unc):
            print("fix_vias: the last sweep: unconnected %d against %d before" % (len(unc), n_open0), flush=True)
        if not bad:
            break
        print("fix_vias: the last sweep undid %d changes DRC named" % bad, flush=True)
    pcbnew.ZONE_FILLER(B.b).Fill(B.b.Zones())
    B.b.Save(dst)
    _hit, unc1 = drc(dst)
    n_open1 = len(unc1)
    # ---- report
    res = []
    for p in pending:
        if p["done"] is not None and p.get("served") and not served_now(p):
            p["done"] = None                           # (the change that served it was undone)
        if p["done"] is not None:
            print("  FIXED %-46s %s" % (p["name"], p["done"].how))
            res.append(dict(item=p["name"], kind=p["kind"], fixed=True, how=p["done"].how))
            continue
        why = p.get("why0") or ("no spot passes the pre-test" if not p["tried"] else
                                "%d spots refused by DRC (%s; e.g. %s), the rest by the pre-test" % (
                                    p["tried"], ", ".join("%s %d" % kv for kv in p.get("drc_why", {}).items()),
                                    p.get("drc_eg", "")))
        best = None
        vd = mm(p["v"].GetDrillValue())
        for c in p["all"][:400]:
            if c[0] == "pair" and math.hypot(c[1] - B.xy(p["v"].GetPosition())[0], c[2] - B.xy(p["v"].GetPosition())[1]) < \
                    c[4] / 2 + vd / 2 + H2H + MARGIN:
                continue                               # (a spot the first via's own hole rules out)
            bl = build_bl_all(B, p, c)
            if best is None or len(bl) < len(best[1]):
                best = (c, bl)
            if best and len(best[1]) <= 1:
                break
        blk = B.describe(best[1]) if best else []
        where = "" if not best else " at (%.2f, %.2f)" % (best[0][1], best[0][2])
        print("  LEFT  %-46s %s; the spot with the fewest blockers%s: %s" % (p["name"], why, where, "; ".join(blk) or "-"))
        res.append(dict(item=p["name"], kind=p["kind"], fixed=False, why=why, spot=where, blockers=blk))
    for k, (st, why) in report.items():
        print("  LEFT  %-46s %s" % (k, why))
        res.append(dict(item=k, kind="other", fixed=False, why=why, blockers=[]))
    rows1 = checks_json(dst, ["power_vias", "fast_return"])
    print("fix_vias: power_vias %d -> %d, fast_return %d -> %d (checks.py)" % (
        pv["number"], rows1["power_vias"]["number"], fr["number"], rows1["fast_return"]["number"]))
    print("fix_vias: unconnected items before %d, after %d%s" % (n_open0, n_open1, "" if n_open1 <= n_open0 else
                                                                 "  <- MORE: do not use this board"))
    print("fix_vias: -> %s" % dst)
    if jout:
        json.dump(dict(items=res, before=dict(power_vias=pv["number"], fast_return=fr["number"], unconnected=n_open0),
                       after=dict(power_vias=rows1["power_vias"]["number"], fast_return=rows1["fast_return"]["number"],
                                  unconnected=n_open1)), open(jout, "w"), indent=1)
    return 1 if n_open1 > n_open0 else 0


def build_bl_all(B, p, c):
    """every blocker of one candidate spot (for the report)"""
    v = p["v"]
    net = v.GetNetname()
    if c[0] == "pair":
        _k, x, y, d, drill, stubs, inpad = c
        pt = B.P(x, y)
        flash = {pcbnew.F_Cu, pcbnew.B_Cu} | set(L for L, w in stubs) | set(joins(B, v))
        out = B.via_blockers(net, pt, d, drill, flash, first=False)
        for L, w in stubs:
            out += B.seg_blockers(net, v.GetPosition(), pt, w, L, first=False)
        return out
    if c[0] == "grow":
        _k, x, y, rr = c
        return B.via_blockers(net, B.P(x, y), TRUNK_VIA[0], TRUNK_VIA[1], {pcbnew.F_Cu, pcbnew.B_Cu} | set(joins(B, v)),
                              ignore={id(v)}, first=False)
    if c[0] in ("ret", "nudge"):
        pt = B.P(c[1], c[2])
        ign = {id(c[3])} if c[0] == "nudge" else set()
        out = B.via_blockers("GND", pt, GND_VIA[0], GND_VIA[1], {pcbnew.F_Cu, pcbnew.B_Cu}, ignore=ign, first=False)
        if not (B.gnd_joined(pcbnew.In1_Cu, pt, GND_VIA[1]) or B.gnd_joined(pcbnew.In4_Cu, pt, GND_VIA[1])):
            out.append(("no ground fill on In1 or In4", "In1/In4"))
        return out
    return []


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
