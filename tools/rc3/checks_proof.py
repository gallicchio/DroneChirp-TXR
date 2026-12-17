#!/usr/bin/env python3
"""checks_proof.py [--work DIR] [--only RULE,RULE] [--keep] -- a planted-fault proof for every rule of tools/rc3/checks.py.

For each rule, on copies of RC2.1 (hardware/DroneChirp-TXR.kicad_pcb, never written):

    RC2.1   the rule's number and status on the plain copy
    clean   a copy with that rule's findings put right crudely (no DRC care: copper may overlap other nets), or, for a
            netlist rule, RC3's netlist; the rule must PASS (an info rule's number must move)
    fault   the clean copy with ONE fault planted; the rule must FAIL, its number moved the bad way from clean

Each case is the real command, `python3 tools/rc3/checks.py COPY --only RULE --netlist NET --json OUT`, run through
KiCad's Python.  Copies go in DIR (default build/rc3/checks_proof), each deleted once checked (--keep keeps them);
DIR/proof.txt and DIR/proof.json hold the table.  Read-only on hardware/, gen/ and every tracked file.

The cases (one line a rule; "fix" makes the clean copy, "fault" is the one fault planted on it):
  decoupling    fix: a copy of C405 on each pin over 3 mm         fault: the one at U105.1 moved 4 mm away
  ep_vias       fix: the missing ground vias inside each pad       fault: U404's exposed-pad vias deleted
  via_in_pad    fix: the 12 vias in pads deleted                   fault: a ground via in C286's ground pad
  fast_return   fix: a ground via 0.6 mm from each far fast via    fault: the worst one's ground vias deleted
  power_vias    fix: trunk vias 0.60/0.30, enough twins            fault: one trunk via back to 0.45/0.25
  gnd_pad_via   fix: a ground via 1.4 mm from each far ground pad  fault: the ground vias round C286.2 deleted
  sma_legs      fix: the other nets' copper inside the legs gone   fault: a +3V3 track 1.5 mm from J201's pin
  jack_spacing  fix: J402 2 mm east (14.0 mm)                      fault: J101 1 mm east (13.0 mm)
  pad_to_slot   fix: J901 1 mm west and 16 mm south                fault: J901 1.1 mm east again (0.29 mm)
  fiducials     fix: three on B.Cu                                 fault: one deleted
  layer_marks   fix: a text on each copper layer, the stack-up     fault: In3.Cu's text deleted
  shunt_gnd     fix: a via 0.2 mm off each shunt's ground pad      fault: L2101's deleted
  rail_width    fix: every thin rail track widened (info)          fault: 5 mm of 0.15 mm +3V3_SZG track
  kelvin        fix: a 16.9k tap at U201 and U301 pin 12           fault: U301's tap joined to a +2V5_CML via
  heat33_path   fix: R511's top on +3V3_SZG, its own path to J1.40 fault: a track from it to FB401.1
  drain_pour    fix: 5 x 30 mm of collector copper at each tab     fault: Q503's taken off again
  edge_stitch   fix: ground vias at 3 mm or closer round each edge fault: two neighbours deleted on the west edge
  tp_ground     fix: the MMCX test jacks DNP, a ground pad by each fault: J202 fitted again
  spare_caps    fix: a capacitor at each feed string's rail end    fault: the one at L291.1 moved 4 mm away
  cp_ground     fix: In2's +3V3_PLL zone and VTUNE_MON off it      fault: a +3V3 track on In2 over the In3 run
  pulldowns     clean: RC3 revision 2's netlist                    fault: its R146 taken off GND
  void_size     (info) the RC2.1 count                             fault: a 1.6 mm void cut in In1 under a fast 0402 pad
  lane_match    clean: a pair_skew JSON at 3 ps                    fault: the same at 6 ps (RC2.1's own: 45.2 ps)
  drain_guard   fix: the +5V pieces by Q504's pour deleted          fault: a +5V via 0.2 mm off Q501's collector copper
  copper_short  (RC2.1 passes as it is)                            fault: a GND track across RX0_P/RX0_N on F.Cu (e1's)
  fence_density fix: ground vias 0.6 mm off each outer RF run, 0.5  fault: every ground via within 1.2 mm of FFQB_B's
                mm apart, both sides                               run deleted
  uncoupled     clean: a pair_skew JSON, every gated leg 1.0 mm    fault: the same with TX0's P leg at 2.0 mm
                (and a reported pair at 13.6 mm)
"""
import json, math, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, HERE)
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
import pcbnew
import kienv
import board_frame
import sexp
import checks as C

SRC = os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pcb")
NETLIST = os.path.join(ROOT, "hardware", "checks", "netlist.net")
NETLIST_RC3 = os.path.join(ROOT, "build", "rc3", "frozen_hw_rc3_2", "checks", "netlist.net")
CHECKS = os.path.join(HERE, "checks.py")


# ---------------------------------------------------------------------------------------------------------------------
class Ed:
    """A copy of a board being edited with pcbnew, positions in board mm."""

    def __init__(self, src):
        self.b = C.load_board(src)
        self.cx, self.cy = board_frame.corner(src)
        self.fps = dict((f.GetReference(), f) for f in self.b.GetFootprints())
        self.codes = {}
        for p in (q for f in self.b.GetFootprints() for q in f.Pads()):
            self.codes.setdefault(p.GetNetname(), p.GetNetCode())
        for t in self.b.GetTracks():
            self.codes.setdefault(t.GetNetname(), t.GetNetCode())

    def P(self, x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(x + self.cx), pcbnew.FromMM(y + self.cy))

    def xy(self, v):
        return (pcbnew.ToMM(v.x) - self.cx, pcbnew.ToMM(v.y) - self.cy)

    def net(self, name):
        """A net code by full or short name; a new net if none."""
        if name in self.codes:
            return self.codes[name]
        for full, code in self.codes.items():
            if full.split("/")[-1] == name:
                return code
        ni = pcbnew.NETINFO_ITEM(self.b, name)
        self.b.Add(ni)
        self.codes[name] = ni.GetNetCode()
        return self.codes[name]

    def via(self, x, y, net, size=0.45, drill=0.25):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(self.P(x, y))
        v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(size))
        v.SetDrill(pcbnew.FromMM(drill))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNetCode(self.net(net) if isinstance(net, str) else net)
        v.SetIsFree(True)              # keep the net given: a via that is not "free" takes a touching track's net on save
        self.b.Add(v)
        return v

    def track(self, a, e, net, layer, w):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(self.P(*a))
        t.SetEnd(self.P(*e))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(self.b.GetLayerID(layer) if isinstance(layer, str) else layer)
        t.SetNetCode(self.net(net) if isinstance(net, str) else net)
        self.b.Add(t)
        return t

    def copy_fp(self, tmpl, ref, x, y, side=None, deg=None):
        f = pcbnew.FOOTPRINT(self.fps[tmpl])
        f.SetReference(ref)
        self.b.Add(f)
        if side and (side == "B") != f.IsFlipped():
            f.SetLayerAndFlip(pcbnew.B_Cu if side == "B" else pcbnew.F_Cu)
        if deg is not None:
            f.SetOrientationDegrees(deg)
        f.SetPosition(self.P(x, y))
        self.fps[ref] = f
        return f

    def pad(self, ref, num):
        return [p for p in self.fps[ref].Pads() if p.GetNumber() == num][0]

    def vias(self):
        return [(t, self.xy(t.GetPosition())) for t in self.b.GetTracks() if t.GetClass() == "PCB_VIA"]

    def move(self, ref, dx, dy):
        f = self.fps[ref]
        f.SetPosition(f.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(dx), pcbnew.FromMM(dy)))

    def save(self, path):
        pcbnew.SaveBoard(path, self.b, True)
        return path


def near(a, b, tol=0.02):
    return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol


def gnd_vias_within(ed, x, y, r):
    return [t for t, q in ed.vias() if t.GetNetname() == "GND" and math.hypot(q[0] - x, q[1] - y) <= r]


# ---------------------------------------------------------------------------------------------------------------------
# the cases: each returns (clean board path or None, fault board path, what was done, extra checks.py arguments)
# ---------------------------------------------------------------------------------------------------------------------
def case_decoupling(base, R):
    ed = Ed(base)
    added = {}
    for k, r in enumerate(x for x in R["decoupling"]["items"] if x["d"] > C.DECOUPLE_MAX):
        ref, num = r["pin"].split(".")
        p = ed.pad(ref, num)
        c = ed.copy_fp("C405", "C9%03d" % k, *ed.xy(p.GetPosition()))
        a, b = list(c.Pads())
        a.SetNetCode(p.GetNetCode())
        b.SetNetCode(ed.net("GND"))
        added[r["pin"]] = c.GetReference()
    clean = ed.save(path("decoupling_clean"))
    ed.move(added["U105.1"], 4.0, 0.0)
    return clean, ed.save(path("decoupling_fault")), "fix: %d capacitors placed at their pins; fault: %s (at U105.1) moved 4 mm" % (
        len(added), added["U105.1"]), []


def case_ep_vias(base, R):
    ed = Ed(base)
    n = 0
    for r in R["ep_vias"]["items"]:
        k = r["need"] - r["vias"] if r["gated"] else 0
        for i in range(max(0, k)):
            ed.via(r["at"][0] + 0.3 * math.cos(2 * math.pi * i / k), r["at"][1] + 0.3 * math.sin(2 * math.pi * i / k), "GND")
            n += 1
    clean = ed.save(path("ep_vias_clean"))
    r = [x for x in R["ep_vias"]["items"] if x["ref"] == "U404"][0]
    w, h = r["size"]
    gone = [t for t, q in ed.vias() if t.GetNetname() == "GND" and abs(q[0] - r["at"][0]) <= max(w, h) / 2 + 0.05
            and abs(q[1] - r["at"][1]) <= max(w, h) / 2 + 0.05]
    for t in gone:
        ed.b.Delete(t)
    return clean, ed.save(path("ep_vias_fault")), "fix: %d ground vias added inside exposed pads; fault: U404's %d deleted" % (
        n, len(gone)), []


def case_via_in_pad(base, R):
    ed = Ed(base)
    kill = [tuple(r["at"]) for r in R["via_in_pad"]["items"]]
    n = 0
    for t, q in ed.vias():
        if any(near(q, k) for k in kill):
            ed.b.Delete(t)
            n += 1
    clean = ed.save(path("via_in_pad_clean"))
    p = ed.pad("C286", "2")
    ed.via(*ed.xy(p.GetPosition()), net="GND")
    return clean, ed.save(path("via_in_pad_fault")), "fix: the %d vias in pads deleted; fault: a ground via at C286.2's centre" % n, []


def case_fast_return(base, R):
    ed = Ed(base)
    items = R["fast_return"]["items"]
    for r in items:
        ed.via(r["at"][0] + 0.6, r["at"][1], "GND")
    clean = ed.save(path("fast_return_clean"))
    r = items[0]
    gone = gnd_vias_within(ed, r["at"][0], r["at"][1], C.RETURN_REACH)
    for t in gone:
        ed.b.Delete(t)
    return clean, ed.save(path("fast_return_fault")), "fix: a ground via 0.6 mm from each of %d far fast vias; fault: the %d " \
        "ground vias within 1 mm of %s at %s deleted" % (len(items), len(gone), r["net"], C.at(*r["at"])), []


def case_gnd_pad_via(base, R):
    ed = Ed(base)
    far = [r for r in R["gnd_pad_via"]["items"] if r["d"] >= C.GND_PAD_MAX]
    for r in far:
        ed.via(r["at"][0] + 1.0, r["at"][1] + 1.0, "GND")
    clean = ed.save(path("gnd_pad_via_clean"))
    x, y = ed.xy(ed.pad("C286", "2").GetPosition())
    gone = gnd_vias_within(ed, x, y, C.GND_PAD_MAX + 0.01)
    for t in gone:
        ed.b.Delete(t)
    return clean, ed.save(path("gnd_pad_via_fault")), "fix: a ground via 1.4 mm from each of %d far ground pads; fault: the %d " \
        "ground vias within 3 mm of C286.2 deleted" % (len(far), len(gone)), []


def case_sma_legs(base, R):
    ed = Ed(base)
    cases = R["sma_legs"]["items"]
    n = 0
    for c in cases:
        f = ed.fps[c["jack"]]
        th = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
        sig = [p for p in th if p.GetNetname() != "GND"][0]
        sx, sy = ed.xy(sig.GetPosition())
        r = min(math.hypot(*(a - b for a, b in zip(ed.xy(p.GetPosition()), (sx, sy)))) for p in th if p.GetNetname() == "GND")
        for t in list(ed.b.GetTracks()):
            if t.GetNetname().split("/")[-1] != c["net"]:
                continue
            if t.GetClass() == "PCB_VIA":
                x, y = ed.xy(t.GetPosition())
                if math.hypot(x - sx, y - sy) - pcbnew.ToMM(t.GetWidth(t.TopLayer())) / 2 < r:
                    ed.b.Delete(t)
                    n += 1
            else:
                a, e = ed.xy(t.GetStart()), ed.xy(t.GetEnd())
                pts = C.arc_pts(a, ed.xy(t.GetMid()), e) if t.GetClass() == "PCB_ARC" else [a, e]
                if any(C.pt_seg(sx, sy, p[0], p[1], q[0], q[1]) - pcbnew.ToMM(t.GetWidth()) / 2 < r for p, q in zip(pts, pts[1:])):
                    ed.b.Delete(t)
                    n += 1
    clean = ed.save(path("sma_legs_clean"))
    sx, sy = ed.xy([p for p in ed.fps["J201"].Pads() if p.GetNetname() != "GND"][0].GetPosition())
    ed.track((sx - 1.5, sy - 1.0), (sx - 1.5, sy + 1.0), "+3V3", "F.Cu", 0.2)
    return clean, ed.save(path("sma_legs_fault")), "fix: %d pieces of %d nets inside the legs deleted; fault: a 0.2 mm +3V3 " \
        "track 1.5 mm from J201's pin" % (n, len(cases)), []


def case_jack_spacing(base, R):
    ed = Ed(base)
    ed.move("J402", 2.0, 0.0)
    clean = ed.save(path("jack_spacing_clean"))
    ed.move("J101", 1.0, 0.0)
    return clean, ed.save(path("jack_spacing_fault")), "fix: J402 2 mm east; fault: J101 1 mm east", []


def case_pad_to_slot(base, R):
    ed = Ed(base)
    ed.move("J901", -1.0, 16.0)
    clean = ed.save(path("pad_to_slot_clean"))
    ed.move("J901", 1.1, 0.0)        # (an edge-mounted tab's own limit is 0.35 mm since the coordinator's B13 ruling)
    return clean, ed.save(path("pad_to_slot_fault")), "fix: J901 1 mm west, 16 mm south (out of the 12 mm band between the " \
        "y 12 edge and the y 24 slot); fault: J901 1.1 mm east again (its tabs 0.29 mm from the outline, under 0.35)", []


def fiducial(ed, x, y, side):
    out = []
    for L, r in ((pcbnew.B_Cu if side == "B" else pcbnew.F_Cu, 0.5), (pcbnew.B_Mask if side == "B" else pcbnew.F_Mask, 1.0)):
        c = pcbnew.PCB_SHAPE(ed.b)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE)
        c.SetCenter(ed.P(x, y))
        c.SetEnd(ed.P(x + r, y))
        c.SetLayer(L)
        c.SetFilled(True)
        c.SetWidth(0)
        ed.b.Add(c)
        out.append(c)
    return out


def case_fiducials(base, R):
    ed = Ed(base)
    made = [fiducial(ed, x, y, "B") for x, y in ((17.5, 4.0), (62.5, 4.0), (40.0, 151.0))]
    clean = ed.save(path("fiducials_clean"))
    for s in made[0]:
        ed.b.Delete(s)
    return clean, ed.save(path("fiducials_fault")), "fix: three B.Cu fiducials (1 mm copper, 2 mm mask); fault: the one at " \
        "(17.5, 4.0) deleted", []


def case_layer_marks(base, R):
    ed = Ed(base)
    texts = {}
    for i, L in enumerate(ed.b.GetEnabledLayers().CuStack()):
        t = pcbnew.PCB_TEXT(ed.b)
        t.SetText(str(i + 1))
        t.SetLayer(L)
        t.SetPosition(ed.P(5.0 + 2 * i, 150.0))
        ed.b.Add(t)
        texts[ed.b.GetLayerName(L)] = t
    ed.b.GetDesignSettings().m_HasStackup = True
    clean = ed.save(path("layer_marks_clean"))
    ed.b.Delete(texts["In3.Cu"])
    return clean, ed.save(path("layer_marks_fault")), "fix: a number on each copper layer and the (stackup) block; fault: In3.Cu's " \
        "number deleted", []


def case_shunt_gnd(base, R):
    ed = Ed(base)
    made = {}
    for r in R["shunt_gnd"]["items"]:
        f = ed.fps[r["ref"]]
        g = [p for p in f.Pads() if p.GetNetname() == "GND"][0]
        o = [p for p in f.Pads() if p.GetNetname() != "GND"][0]
        gx, gy = ed.xy(g.GetPosition())
        ox, oy = ed.xy(o.GetPosition())
        L = math.hypot(gx - ox, gy - oy)
        ux, uy = (gx - ox) / L, (gy - oy) / L
        poly = g.GetEffectivePolygon(pcbnew.F_Cu if g.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu, pcbnew.ERROR_INSIDE)
        d = 0.0
        while poly.Contains(ed.P(gx + ux * d, gy + uy * d)) and d < 5:
            d += 0.01
        made[r["ref"]] = ed.via(gx + ux * (d + 0.2), gy + uy * (d + 0.2), "GND")
    clean = ed.save(path("shunt_gnd_clean"))
    ed.b.Delete(made["L2101"])
    return clean, ed.save(path("shunt_gnd_fault")), "fix: a ground via 0.2 mm off each of %d shunt ground pads; fault: L2101's " \
        "deleted" % len(made), []


def case_rail_width(base, R):
    ed = Ed(base)
    n = 0
    for t in ed.b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        net = t.GetNetname()
        s = net.split("/")[-1]
        if not C.like(net, C.RAILS) or s == "GND":
            continue
        floor = C.RAIL_MIN_W_NET.get(s, C.RAIL_MIN_W)
        if pcbnew.ToMM(t.GetWidth()) < floor - 1e-6:
            t.SetWidth(pcbnew.FromMM(floor))
            n += 1
    clean = ed.save(path("rail_width_clean"))
    ed.track((5.0, 140.0), (10.0, 140.0), "+3V3_SZG", "B.Cu", 0.15)
    return clean, ed.save(path("rail_width_fault")), "fix: %d thin rail tracks widened to their floor; fault: 5 mm of 0.15 mm " \
        "+3V3_SZG track" % n, []


def net_near(face, x, y, r, net, skip):
    """Is any of the net's copper on `face` (but the pad `skip`) within r of (x, y)?  On the base board loaded in checks."""
    for a, e, w, L, n in C.BRD.segs:
        if n == net and L == face and C.pt_seg(x, y, a[0], a[1], e[0], e[1]) <= w / 2 + r:
            return True
    for v in C.BRD.vias:
        if v[2]["net"] == net and face in v[2]["span"] and math.hypot(v[0] - x, v[1] - y) <= v[2]["size"] / 2 + r:
            return True
    for p in C.BRD.by_net.get(net, ()):
        if p is not skip and face in p.flash and C.pt_poly(p.poly(), x, y) <= r:
            return True
    return any(f.net == net and f.layer == face and C.fill_hit(f, x, y, r) for f in C.fills())


def free_site(pin, net):
    """A spot for a 0402 tap resistor beside a pin's pad, on the pin's face and outside its part, whose pads and track
    from the pin touch none of the net's other copper (measured on the base board loaded in checks):
    (resistor centre, direction, pad A, pad B, orientation)."""
    face = "F.Cu" if pin.front else "B.Cu"
    out = (pin.x - pin.fp["x"], pin.y - pin.fp["y"])
    r2 = math.sqrt(0.5)
    dirs = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (r2, r2), (-r2, r2), (r2, -r2), (-r2, -r2))
            if d[0] * out[0] + d[1] * out[1] > 0]
    dirs.sort(key=lambda d: -(d[0] * out[0] + d[1] * out[1]))
    for D in (1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0):
        for dx, dy in dirs:
            cx, cy = pin.x + dx * D, pin.y + dy * D
            a, b = (cx - dx * 0.5, cy - dy * 0.5), (cx + dx * 0.5, cy + dy * 0.5)
            bad = any(net_near(face, q[0], q[1], 0.4, net, pin) for q in (a, b))
            k = int(D / 0.05)
            for i in range(k + 1):
                x, y = pin.x + (a[0] - pin.x) * i / k, pin.y + (a[1] - pin.y) * i / k
                if C.pt_poly(pin.poly(), x, y) > C.AT_PIN and net_near(face, x, y, 0.1, net, pin):
                    bad = True
                    break
            if not bad:
                return (cx, cy), (dx, dy), a, b, -math.degrees(math.atan2(dy, dx))
    raise SystemExit("checks_proof: no free site beside %s" % pin.name())


def case_kelvin(base, R):
    C.run(base, NETLIST, ["kelvin"], quiet=True)           # the base board in checks' globals, for nets_at
    tmpl = next(f["ref"] for f in C.BRD.fps if f["lib"] == "R_0402_1005Metric" and f["side"] == "F" and f["ref"].startswith("R"))
    sites = []
    for ref, num in C.KELVIN_PINS:
        pin = next(p for p in C.BRD.pads if p.ref == ref and p.num == num)
        sites.append((ref, pin) + free_site(pin, pin.net))
    ed = Ed(base)
    pads_a = {}
    for k, (ref, pin, c, d, a, b, deg) in enumerate(sites):
        f = ed.copy_fp(tmpl, "R99%02d" % k, c[0], c[1], side="F", deg=deg)
        f.SetValue(C.KELVIN_R)
        p1, p2 = list(f.Pads())
        pa, pb = sorted((p1, p2), key=lambda p: math.hypot(*(u - v for u, v in zip(ed.xy(p.GetPosition()), (pin.x, pin.y)))))
        pa.SetNetCode(ed.net(pin.net))
        pb.SetNetCode(ed.net("KTAP_" + ref))
        ax, ay = ed.xy(pa.GetPosition())
        ed.track((pin.x, pin.y), (ax, ay), pin.net, "F.Cu", 0.15)
        pads_a[ref] = (ax, ay)
    clean = ed.save(path("kelvin_clean"))
    ax, ay = pads_a["U301"]
    v = min((v for v in C.BRD.vias if v[2]["net"] == next(p.net for p in C.BRD.pads if p.ref == "U301" and p.num == "12")),
            key=lambda v: math.hypot(v[0] - ax, v[1] - ay))
    ed.track((ax, ay), (v[0], v[1]), "+2V5_CML", "F.Cu", 0.15)
    return clean, ed.save(path("kelvin_fault")), "fix: a 16.9k 0402 at U201 and U301 pin 12 (sites %s), a 0.15 mm F.Cu track from " \
        "each pin's pad; fault: U301's tap pad joined by a track to the +2V5_CML via at %s" % (
            ", ".join(C.at(*s[2]) for s in sites), C.at(v[0], v[1])), []


def netlist_move(src, dst, ref, pin, to_net):
    """Write a copy of a netlist with (ref, pin) moved to another net (or to none, to_net None)."""
    doc = sexp.parse(open(src, encoding="utf-8").read())
    nets = sexp.kid(doc[0], "nets")
    node = None
    for n in sexp.kids(nets, "net"):
        for x in sexp.kids(n, "node"):
            if sexp.val(sexp.kid(x, "ref")) == ref and sexp.val(sexp.kid(x, "pin")) == pin:
                n.remove(x)
                node = x
    if to_net:
        tgt = next(n for n in sexp.kids(nets, "net") if sexp.val(sexp.kid(n, "name")) == to_net)
        tgt.append(node)
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(sexp.ser(doc[0]) + "\n")
    return dst


def case_heat33_path(base, R):
    nl = netlist_move(NETLIST, path("heat33_netlist", ".net"), "R511", "2", "+3V3_SZG")
    ed = Ed(base)
    p = ed.pad("R511", "2")
    rx, ry = ed.xy(p.GetPosition())
    n = 0
    for t in list(ed.b.GetTracks()):
        if t.GetNetname() != "+5V":
            continue
        ends = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
        if any(p.HitTest(e) for e in ends):
            ed.b.Delete(t)
            n += 1
    p.SetNetCode(ed.net("+3V3_SZG"))
    jx, jy = ed.xy(ed.pad("J1", "40").GetPosition())
    ed.via(rx, ry, "+3V3_SZG")
    ed.via(jx, jy, "+3V3_SZG")
    ed.track((rx, ry), (jx, jy), "+3V3_SZG", "In3.Cu", 0.6)
    clean = ed.save(path("heat33_clean"))
    fx, fy = ed.xy(ed.pad("FB401", "1").GetPosition())
    ed.via(fx, fy, "+3V3_SZG")
    ed.track((rx, ry), (fx, fy), "+3V3_SZG", "In3.Cu", 0.6)
    return clean, ed.save(path("heat33_fault")), "fix: group 1's string (R511.2) moved from +5V to +3V3_SZG in a netlist copy and " \
        "on the board (%d +5V pieces at the pad deleted), fed by its own In3 track and vias from J1.40; fault: an In3 track " \
        "from R511.2 to FB401.1 (the +3V3 feed)" % n, ["--netlist", nl]


def case_drain_pour(base, R):
    C.run(base, NETLIST, ["drain_pour"], quiet=True)
    strings = C.heater_strings()
    ed = Ed(base)
    made = {}
    for s in strings:
        x, y = s["tab"].x, s["tab"].y
        sgn = 1 if y < 77 else -1
        made[s["q"]] = ed.track((x, y), (x, y + sgn * 30.0), s["drain"], "B.Cu", 5.0)
    clean = ed.save(path("drain_pour_clean"))
    ed.b.Delete(made["Q503"])
    return clean, ed.save(path("drain_pour_fault")), "fix: a 5 mm x 30 mm B.Cu strip of each pass device's collector net from its " \
        "tab; fault: Q503's strip deleted", []


def case_edge_stitch(base, R):
    C.run(base, NETLIST, ["edge_stitch"], quiet=True)
    ed = Ed(base)
    west = []
    loops = [("outline", C.BRD.outline)] + [("slot", ch) for b, ch in C.BRD.slots]
    n = 0
    for kind, segs in loops:
        pts = C.loop_order(segs)
        cum = [0.0]
        for a, e in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.hypot(e[0] - a[0], e[1] - a[1]))
        L = cum[-1]
        k = int(math.ceil(L / 3.0))
        for j in range(k):
            s = j * L / k
            i = max(i for i in range(len(cum) - 1) if cum[i] <= s)
            a, e = pts[i], pts[i + 1]
            ln = max(math.hypot(e[0] - a[0], e[1] - a[1]), 1e-9)
            tx, ty = (e[0] - a[0]) / ln, (e[1] - a[1]) / ln
            q0 = (a[0] + tx * (s - cum[i]), a[1] + ty * (s - cum[i]))
            for sgn in (1, -1):
                q = (q0[0] - ty * 0.8 * sgn, q0[1] + tx * 0.8 * sgn)
                inside = C.in_poly(pts, q[0], q[1])
                if inside == (kind == "outline"):
                    v = ed.via(q[0], q[1], "GND")
                    n += 1
                    if kind == "outline" and q[0] < 2 and 85 < q[1] < 105:
                        west.append((q[1], v))
                    break
    clean = ed.save(path("edge_stitch_clean"))
    west.sort(key=lambda t: t[0])
    for _, v in west[:2]:
        ed.b.Delete(v)
    return clean, ed.save(path("edge_stitch_fault")), "fix: %d ground vias 0.8 mm in from every edge at 3 mm or closer; fault: two " \
        "neighbours on the west edge at y %.1f and %.1f deleted" % (n, west[0][0], west[1][0]), []


def case_tp_ground(base, R):
    ed = Ed(base)
    jacks = [r["tp"] for r in R["tp_ground"]["items"] if r["kind"] == "jack"]
    for j in jacks:
        ed.fps[j].SetDNP(True)
    pads = [r for r in R["tp_ground"]["items"] if r["kind"] == "pad"]
    for k, r in enumerate(pads):
        c = ed.copy_fp("TP415", "TP9%02d" % k, r["at"][0] + 2.5, r["at"][1])
        for p in c.Pads():
            p.SetNetCode(ed.net("GND"))
    clean = ed.save(path("tp_ground_clean"))
    ed.fps["J202"].SetDNP(False)
    return clean, ed.save(path("tp_ground_fault")), "fix: the %d MMCX test jacks marked DNP, a ground test pad 2.5 mm from each of " \
        "%d DC test pads; fault: J202 fitted again" % (len(jacks), len(pads)), []


def case_spare_caps(base, R):
    C.run(base, NETLIST, ["spare_caps"], quiet=True)
    ed = Ed(base)
    made = {}
    for k, s in enumerate(C.feed_strings()):
        e = s["end"]
        fx, fy = e.fp["x"], e.fp["y"]
        ux, uy = e.x - fx, e.y - fy
        L = math.hypot(ux, uy) or 1.0
        ux, uy = ux / L, uy / L
        cx, cy = e.x + ux * 1.3, e.y + uy * 1.3
        c = ed.copy_fp("C286", "C98%02d" % k, cx, cy, side=e.fp["side"], deg=0.0 if abs(ux) > abs(uy) else 90.0)
        pa, pb = sorted(c.Pads(), key=lambda p: math.hypot(*(u - v for u, v in zip(ed.xy(p.GetPosition()), (e.x, e.y)))))
        pa.SetNetCode(ed.net(s["rail"]))
        pb.SetNetCode(ed.net("GND"))
        gx, gy = ed.xy(pb.GetPosition())
        ed.via(gx + ux * 0.7, gy + uy * 0.7, "GND")
        made[e.name()] = c.GetReference()
    clean = ed.save(path("spare_caps_clean"))
    ed.move(made["L291.1"], 4.0, 0.0)
    return clean, ed.save(path("spare_caps_fault")), "fix: a 0402 capacitor and its ground via beyond each of %d rail-end pads " \
        "(%s); fault: %s (at L291.1) moved 4 mm" % (len(made), ", ".join(sorted(made)), made["L291.1"]), []


def case_power_vias(base, R):
    ed = Ed(base)
    allv = ed.vias()
    n_big = n_twin = 0
    for r in R["power_vias"]["items"]:
        t = next(t for t, q in allv if near(q, r["at"]) and t.GetNetname().split("/")[-1] == r["net"])
        need = 2
        if r["trunk"]:
            t.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(C.TRUNK_VIA[0]))
            t.SetDrill(pcbnew.FromMM(C.TRUNK_VIA[1]))
            n_big += 1
            if r["amps"] is not None:
                need = max(2, int(math.ceil(r["amps"] * r["share"] / C.VIA_AMPS - 1e-9)))
        for k in range(max(0, need - r["share"])):
            a = 2 * math.pi * k / max(1, need - 1) + 0.4
            ed.via(r["at"][0] + 0.7 * math.cos(a), r["at"][1] + 0.7 * math.sin(a), t.GetNetCode(), *C.TRUNK_VIA)
            n_twin += 1
    clean = ed.save(path("power_vias_clean"))
    r = next(r for r in R["power_vias"]["items"] if r["trunk"])
    t = next(t for t, q in ed.vias() if near(q, r["at"]) and t.GetNetname().split("/")[-1] == r["net"])
    t.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(C.OTHER_VIA[0]))
    t.SetDrill(pcbnew.FromMM(C.OTHER_VIA[1]))
    return clean, ed.save(path("power_vias_fault")), "fix: %d trunk vias grown to 0.60/0.30 and %d 0.60/0.30 vias added beside " \
        "lone ones (enough for 1.0 A each at sim/pi's currents); fault: the %s trunk via at %s shrunk to 0.45/0.25" % (
            n_big, n_twin, r["net"], C.at(*r["at"])), []


def case_drain_guard(base, R):
    ed = Ed(base)
    n = 0
    for r in R["drain_guard"]["items"]:
        if not r["what"].startswith(("track", "via")):
            raise SystemExit("checks_proof: drain_guard's clean case deletes tracks and vias only; RC2.1 has a %s" % r["what"])
        for t in list(ed.b.GetTracks()):
            if t.GetNetname().split("/")[-1] != r["supply"]:
                continue
            if t.GetClass() == "PCB_VIA":
                hit = near(ed.xy(t.GetPosition()), r["at"])
            else:
                a, e = ed.xy(t.GetStart()), ed.xy(t.GetEnd())
                hit = r["layer"] == ed.b.GetLayerName(t.GetLayer()) and C.pt_seg(r["at"][0], r["at"][1], a[0], a[1], e[0], e[1]) < 0.05
            if hit:
                ed.b.Delete(t)
                n += 1
    clean = ed.save(path("drain_guard_clean"))
    C.run(base, NETLIST, ["drain_guard"], quiet=True)
    s = next(s for s in C.heater_strings() if s["q"] == "Q501")
    ps = C.layer_poly(s["drain"], C.BRD.stack[-1])
    x, y = s["tab"].x, s["tab"].y
    while ps.Contains(C.V(x, y)) or math.sqrt(ps.SquaredDistance(C.V(x, y))) / C.IU < 0.425:
        x += 0.02
    ed.via(x, y, "+5V")
    return clean, ed.save(path("drain_guard_fault")), "fix: the %d supply pieces by the pours deleted; fault: a +5V via 0.2 mm " \
        "(edge to edge) east of Q501's collector copper on B.Cu, at %s" % (n, C.at(x, y)), []


def case_copper_short(base, R):
    """(Pod layout agent 15) RC2.1 passes KiCad's DRC as it is; the fault is e1's: a 3 mm GND track on F.Cu laid across
    the middle of RX0_P's longest F.Cu piece and on over RX0_N."""
    ed = Ed(base)
    segs = [t for t in ed.b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.F_Cu
            and t.GetNetname().split("/")[-1] == "RX0_P"]
    t = max(segs, key=lambda t: t.GetLength())
    (ax, ay), (bx, by) = ed.xy(t.GetStart()), ed.xy(t.GetEnd())
    mx_, my_ = (ax + bx) / 2, (ay + by) / 2
    L = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / L, (bx - ax) / L
    ed.track((mx_ - 1.5 * nx, my_ - 1.5 * ny), (mx_ + 1.5 * nx, my_ + 1.5 * ny), "GND", "F.Cu", 0.15)
    return None, ed.save(path("copper_short_fault")), "fault: a 3 mm 0.15 mm GND track on F.Cu across RX0_P's %.1f mm " \
        "F.Cu piece at %s, on over RX0_N (e1's short)" % (L, C.at(mx_, my_)), []


def case_fence_density(base, R):
    C.run(base, NETLIST, ["fence_density"], quiet=True)
    ed = Ed(base)
    outer = (C.BRD.stack[0], C.BRD.stack[-1])
    nets = set(r["net"] for r in R["fence_density"]["items"])
    added, near_ffqb = 0, []
    ffqb = [(a, e) for a, e, w, L, n in C.BRD.segs if L in outer and C.short(n) == "FFQB_B"]
    for a, e, w, L, n in C.BRD.segs:
        if L not in outer or n not in C.RF or C.short(n) not in nets:
            continue
        ln = math.hypot(e[0] - a[0], e[1] - a[1])
        if ln < 1e-6:
            continue
        tx, ty = (e[0] - a[0]) / ln, (e[1] - a[1]) / ln
        for k in range(int(ln / 0.5) + 1):
            s = min(ln, k * 0.5)
            for sg in (1, -1):
                x, y = a[0] + tx * s - ty * 0.6 * sg, a[1] + ty * s + tx * 0.6 * sg
                ed.via(x, y, "GND")
                added += 1
    clean = ed.save(path("fence_density_clean"))
    gone = 0
    for t, q in ed.vias():
        if t.GetNetname() == "GND" and any(C.pt_seg(q[0], q[1], a[0], a[1], e[0], e[1]) <= C.FENCE_REACH + 0.01 for a, e in ffqb):
            ed.b.Delete(t)
            gone += 1
    return clean, ed.save(path("fence_density_fault")), "fix: %d ground vias 0.6 mm off each side of the %d measured nets' " \
        "outer runs, 0.5 mm apart; fault: the %d ground vias within %.1f mm of FFQB_B's run deleted" % (
            added, len(nets), gone, C.FENCE_REACH), []


def unc_json(name, board, worst):
    """A pair_skew JSON with the uncoupled column: every gated pair's legs at 1.0 mm (TX0's P leg at `worst`), and a
    reported pair at 13.6 mm (the OSCin links' reading on c15h_s13)."""
    lanes = dict((l["name"], l["pair"]) for l in json.load(open((os.path.join(os.environ["DRONECHIRP_FINISH_GEN"], "rc3_lanes.json") if os.environ.get("DRONECHIRP_FINISH_GEN") else os.path.join(ROOT, "gen", "rc3_lanes.json"))))["lanes"])

    def row(name_, kind, f, pnet, p, n):
        st = lambda mm: [dict(mm=mm, layers=["F.Cu"], at=[10.0, 10.0])]
        return dict(pair=name_, kind=kind, f_hz=f, p_nets=[pnet], p_stretch_mm=p, n_stretch_mm=n, p_uncoupled_mm=p,
                    n_uncoupled_mm=n, uncoupled_stretches=dict(p=st(p), n=st(n)), skew_ps=0.0, **{"pass": True})
    rows = [row("GTP %s" % n, "data", 3.75e9, lanes[n][0], worst if n == "TX0" else 1.0, 1.0) for n in C.UNC_LANES]
    rows.append(row("TX clock, lane 0", "clock", 3.75e9, "CLK_Q0P", 1.0, 1.0))
    rows.append(row("bypass links to OSCin", "clock", 200e6, "SQ_P", 13.6, 1.0))
    p = path(name, ".json")
    json.dump(dict(board=board, pairs=rows, lanes=[]), open(p, "w"), indent=1)
    return p


def case_cp_ground(base, R):
    C.run(base, NETLIST, ["cp_ground"], quiet=True)
    cp = [n for n in set(s[4] for s in C.BRD.segs) if C.short(n) == "Net-(U102-CPout)"][0]
    run = max((s for s in C.BRD.segs if s[4] == cp and s[3] == "In3.Cu"), key=lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
    ed = Ed(base)
    nz = 0
    for z in list(ed.b.Zones()):
        if z.GetNetname().split("/")[-1] == "+3V3_PLL" and z.GetLayerSet().Contains(pcbnew.In2_Cu):
            ed.b.Delete(z)
            nz += 1
    nt = 0
    for t in list(ed.b.GetTracks()):
        if t.GetNetname().split("/")[-1] == "VTUNE_MON" and t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.In2_Cu:
            ed.b.Delete(t)
            nt += 1
    clean = ed.save(path("cp_ground_clean"))
    (ax, ay), (bx, by) = run[0], run[1]
    L = math.hypot(bx - ax, by - ay)
    k = 0.7 / L                                # clear of the run's own vias: a track that ends on a via takes its net on save
    ed.track((ax + (bx - ax) * k, ay + (by - ay) * k), (bx - (bx - ax) * k, by - (by - ay) * k), "+3V3", "In2.Cu", 0.3)
    return clean, ed.save(path("cp_ground_fault")), "fix: In2's +3V3_PLL zone (%d) and VTUNE_MON's %d In2 tracks deleted; fault: a " \
        "0.3 mm +3V3 track on In2 over the charge pump's %.1f mm In3 run from %s" % (
            nz, nt, math.hypot(run[1][0] - run[0][0], run[1][1] - run[0][1]), C.at(*run[0])), []


def case_void_size(base, R):
    pick = next(r for r in R["void_size"]["items"] if not r["void"] and r["layer"] == "In1.Cu" and "0402" in r["part"])
    ed = Ed(base)
    z = next(z for z in ed.b.Zones() if z.GetNetname() == "GND" and z.GetLayerSet().Contains(pcbnew.In1_Cu))
    fill = z.GetFilledPolysList(pcbnew.In1_Cu)
    hole = pcbnew.SHAPE_POLY_SET()
    hole.NewOutline()
    x, y = pick["at"]
    for i in range(32):
        q = ed.P(x + 0.8 * math.cos(2 * math.pi * i / 32), y + 0.8 * math.sin(2 * math.pi * i / 32))
        hole.Append(q.x, q.y)
    new = pcbnew.SHAPE_POLY_SET(fill)
    try:
        new.BooleanSubtract(hole)
    except TypeError:
        new.BooleanSubtract(hole, pcbnew.SHAPE_POLY_SET.PM_FAST)
    new.Fracture()
    z.SetFilledPolysList(pcbnew.In1_Cu, new)
    return None, ed.save(path("void_size_fault")), "fault: a 1.6 mm void cut in In1's ground fill under %s (%s)" % (
        pick["pad"], pick["net"]), []


# ---------------------------------------------------------------------------------------------------------------------
WORK = None


def path(name, ext=".kicad_pcb"):
    return os.path.join(WORK, name + ext)


def check(board, rule, extra=()):
    out = path("out_" + rule, ".json")
    args = list(extra)
    if "--netlist" not in args:
        args += ["--netlist", NETLIST]
    cmd = kienv.python() + [CHECKS, "--inside", board, "--report", "--only", rule, "--json", out] + args
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    try:
        r = json.load(open(out))["rules"][0]
    except (OSError, ValueError, IndexError):
        raise SystemExit("checks_proof: checks.py failed on %s %s:\n%s" % (board, rule, p.stdout[-3000:]))
    os.remove(out)
    return dict(status=r["status"], number=r.get("number"), text=r["text"])


def moved(rule, clean, fault):
    """Did the fault move the number the bad way from clean?"""
    a, b = clean["number"], fault["number"]
    if a is None or b is None:
        return False
    return b < a if rule in C.HIGH_BETTER else b > a


def lane_json(name, board, mm, rng):
    d = dict(board=board, lanes=[dict(row="lane match (data minus clock at the flip-flops, lane to lane)", limit_ps=5.0, gated=True,
                                      lanes=[dict(lane="lane 0", data_minus_clock_ps=200.0, data_ps=400.0, clock_ps=200.0),
                                             dict(lane="lane 1", data_minus_clock_ps=200.0 + mm, data_ps=400.0 + mm, clock_ps=200.0)],
                                      mismatch_ps=mm, mismatch_range_ps=rng)])
    p = path(name, ".json")
    json.dump(d, open(p, "w"), indent=1)
    return p


def main():
    global WORK
    args = [a for a in sys.argv[1:] if a != "--inside"]
    WORK = os.path.abspath(args[args.index("--work") + 1]) if "--work" in args else os.path.join(ROOT, "build", "rc3", "checks_proof")
    only = args[args.index("--only") + 1].split(",") if "--only" in args else list(C.RULES)
    keep = "--keep" in args
    os.makedirs(WORK, exist_ok=True)
    t0 = time.time()
    base = path("base")
    shutil.copyfile(SRC, base)
    print("checks_proof: RC2.1 copied to %s (md5 of the source is checked by nothing here: hardware/ is only read)" % C.rel(base))
    bj = path("base", ".json")
    subprocess.run(kienv.python() + [CHECKS, "--inside", base, "--report", "--netlist", NETLIST, "--json", bj], cwd=ROOT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    B = json.load(open(bj))
    R = dict((r["name"], r) for r in B["rules"])
    rows = []
    for rule in only:
        t = time.time()
        base_r = dict(status=R[rule]["status"], number=R[rule].get("number"), text=R[rule]["text"])
        if rule == "pulldowns":
            nl = netlist_move(NETLIST_RC3, path("pulldowns_netlist", ".net"), "R146", "2", None)
            clean = check(base, rule, ["--netlist", NETLIST_RC3])
            fault = check(base, rule, ["--netlist", nl])
            what = "clean: RC3 revision 2's netlist (R145-R148); fault: a copy of it with R146.2 taken off GND"
            os.remove(nl)
        elif rule == "uncoupled":
            base_r = check(base, rule, ["--pair-skew", unc_json("unc_base", base, 1.0)])
            clean = base_r
            fault = check(base, rule, ["--pair-skew", unc_json("unc_fault", base, 2.0)])
            what = "clean: a pair_skew JSON for the copy with every gated pair's legs' longest stretch 1.0 mm and the " \
                   "OSCin links (reported) at 13.6 mm; fault: the same with GTP TX0's P leg at 2.0 mm"
            for n in ("unc_base", "unc_fault"):
                os.remove(path(n, ".json"))
        elif rule == "lane_match":
            base_r = check(base, rule, ["--pair-skew", lane_json("lane_rc21", base, 45.21, [35.9, 52.9])])
            other = check(base, rule, ["--pair-skew", lane_json("lane_other", SRC, 3.0, [2.5, 3.5])])
            clean = check(base, rule, ["--pair-skew", lane_json("lane_clean", base, 3.0, [2.5, 3.5])])
            fault = check(base, rule, ["--pair-skew", lane_json("lane_fault", base, 6.0, [5.5, 6.5])])
            what = "RC2.1: its build/pair_skew.json figures (45.21 ps, 35.9-52.9) written for the copy; clean: 3.0 ps " \
                   "(2.5-3.5); fault: 6.0 ps (5.5-6.5); and the clean figures with another board's path: %s" % other["status"]
            for n in ("lane_rc21", "lane_other", "lane_clean", "lane_fault"):
                os.remove(path(n, ".json"))
        else:
            cb, fb, what, extra = globals()["case_" + rule](base, R)
            clean = check(cb, rule, extra) if cb else base_r
            fault = check(fb, rule, extra)
            if not keep:
                for b in (cb, fb):
                    if b and os.path.exists(b):
                        os.remove(b)
                for a in extra:
                    if a.endswith(".net") and a.startswith(WORK):
                        os.remove(a)
        info = rule in ("rail_width", "void_size")
        if info:
            ok = moved(rule, clean, fault) and fault["status"] == "info"
        else:
            ok = clean["status"] == "PASS" and fault["status"] == "FAIL" and (moved(rule, clean, fault) or rule == "lane_match")
        rows.append(dict(rule=rule, rc21=base_r, clean=clean, fault=fault, what=what, ok=ok, seconds=round(time.time() - t, 1)))
        f = lambda r: "%s %s" % (r["status"], "-" if r["number"] is None else "%g" % r["number"])
        print("%-4s %-13s RC2.1 %-12s clean %-12s fault %-12s %s" % ("ok" if ok else "BAD", rule, f(base_r), f(clean), f(fault), what))
        sys.stdout.flush()
    if not keep:
        os.remove(base)
    os.remove(bj) if not keep else None
    nbad = sum(1 for r in rows if not r["ok"])
    print("checks_proof: %d rules, %d proved, %d not; %.0f s" % (len(rows), len(rows) - nbad, nbad, time.time() - t0))
    with open(path("proof", ".json"), "w") as fh:
        json.dump(rows, fh, indent=1)
    with open(path("proof", ".txt"), "w") as fh:
        for r in rows:
            fh.write("%s %s\n  RC2.1: %s %s\n  clean: %s %s\n  fault: %s %s\n  %s\n" % (
                "ok " if r["ok"] else "BAD", r["rule"], r["rc21"]["status"], r["rc21"]["text"], r["clean"]["status"], r["clean"]["text"],
                r["fault"]["status"], r["fault"]["text"], r["what"]))
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main())
