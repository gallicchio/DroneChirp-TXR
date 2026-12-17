#!/usr/bin/env python3
"""split_fix.py BOARD OUT --netlist NET [--margin 0.35] [--rounds 3] -- (the coordinator, 2026-12-10) JLC's in5_split
(tools/rules_check.py r_in5_split, a release-bar "must pass": DECISIONS.md RC3, 08:35) brought to 0 by editing the
split plane's zone OUTLINES, not the tracks.  The check samples each fast track (RF, DIFF, HS) on In3.Cu every 0.2 mm and
reports every change of the In2.Cu zone (outlines, highest priority first) above it.  Here, per crossing net and per
connected In3 chain of it: the plane the chain mostly runs under (by length) is its plane M; every stretch under another
zone is given a corridor (the stretch's segments buffered by half their width plus --margin) that is
  - cut out of every non-GND In2 zone of another net (so the GND fill, the lowest zone, lies there), and
  - added to M's outline when M is a supply zone (so a meander poking out of M's edge stays under M).
Then every zone is refilled and rules_check runs again; up to --rounds rounds.  The track copper is not touched; DC on
the edited supplies must be re-checked (gates.sh dc).  Prints each edit (net, zone, area added or cut).
KiCad's Python (re-execs itself); rules_check runs in the system python3."""
import json, math, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(M, "gen"))]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                    # noqa: E402

mm, FM = pcbnew.ToMM, pcbnew.FromMM
SIG, PLANE, STEP = "In3.Cu", "In2.Cu", 0.2


def opt(a, k, d):
    if k in a:
        i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
    return d


def crossings(board_path, netlist):
    with tempfile.TemporaryDirectory() as t:
        j = os.path.join(t, "r.json")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "LD_LIBRARY", "APPDIR", "APPIMAGE"))}
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin"         # (KiCad's AppRun puts its own python3 first)
        subprocess.run(["/usr/bin/python3", os.path.join(M, "tools", "rules_check.py"), board_path, "--name", "DroneChirp-TXR",
                        "--netlist", netlist, "--only", "in5_split", "--json", j], cwd=M, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    def find(o):
        if isinstance(o, dict):
            if "in5_split" in o:
                return o["in5_split"]
            for v in o.values():
                r = find(v)
                if r is not None:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r is not None:
                    return r
    r = find(d.get("rules", d)) or {}
    rows = (r.get("rows") or r.get("items")) if isinstance(r, dict) else r
    return rows or []


def seg_poly(a, b, hw):
    """A rectangle with octagonal caps round a segment, as a SHAPE_POLY_SET."""
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    pts = []
    for k in range(5):                                    # cap at b
        ang = -math.pi / 2 + k * math.pi / 4
        c, s = math.cos(ang), math.sin(ang)
        pts.append((b[0] + hw * (ux * c + nx * s), b[1] + hw * (uy * c + ny * s)))
    for k in range(5):                                    # cap at a
        ang = math.pi / 2 + k * math.pi / 4
        c, s = math.cos(ang), math.sin(ang)
        pts.append((a[0] + hw * (ux * c + nx * s), a[1] + hw * (uy * c + ny * s)))
    for x, y in pts:
        ps.Append(FM(x), FM(y))
    return ps


def main(a):
    margin = float(opt(a, "--margin", "0.35"))
    rounds = int(opt(a, "--rounds", "3"))
    netlist = opt(a, "--netlist", None)
    src, out = a[0], a[1]
    b = pcbnew.LoadBoard(src)
    L3, L2 = b.GetLayerID(SIG), b.GetLayerID(PLANE)
    tmpdir = os.path.dirname(os.path.abspath(out))
    for rnd in range(1, rounds + 1):
        cur = os.path.join(tmpdir, ".split_fix_cur.kicad_pcb")
        b.Save(cur)
        for ext in ("kicad_pro", "kicad_dru"):
            s = src[:-len("kicad_pcb")] + ext
            if os.path.exists(s):
                subprocess.run(["cp", s, cur[:-len("kicad_pcb")] + ext])
        rows = crossings(cur, netlist)
        print("split_fix: round %d: %d crossings on %d nets" % (rnd, len(rows), len({r["what"] for r in rows})))
        if not rows:
            break
        zones = sorted([z for z in b.Zones() if z.IsOnLayer(L2) and not z.GetIsRuleArea()],
                       key=lambda z: -z.GetAssignedPriority())
        def under(x, y):
            v = pcbnew.VECTOR2I(FM(x), FM(y))
            for z in zones:
                if z.Outline().Contains(v):
                    return z
            return None
        edits = 0
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.BuildConnectivity()
        base_unc = b.GetConnectivity().GetUnconnectedCount(False)
        print("split_fix: KiCad's unconnected items at the start of the round: %d" % base_unc)
        for net in sorted({r["what"] for r in rows}):
            segs = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == L3 and t.GetNetname() == net]
            # connected chains by shared ends (0.01 mm)
            key = lambda p: (round(mm(p.x), 2), round(mm(p.y), 2))
            parent = list(range(len(segs)))
            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]; i = parent[i]
                return i
            ends = {}
            for i, t in enumerate(segs):
                for p in (key(t.GetStart()), key(t.GetEnd())):
                    if p in ends:
                        parent[find(i)] = find(ends[p])
                    else:
                        ends[p] = i
            chains = {}
            for i in range(len(segs)):
                chains.setdefault(find(i), []).append(segs[i])
            for chain in chains.values():
                samples = []          # (segment, x0,y0,x1,y1 piece, zone)
                length = {}
                for t in chain:
                    s, e = t.GetStart(), t.GetEnd()
                    x0, y0, x1, y1 = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
                    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / STEP))
                    for k in range(n):
                        ax, ay = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                        bx, by = x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n
                        # (as the check: the piece's two end points, each one's zone; the piece counts for both)
                        za, zb = under(ax, ay), under(bx, by)
                        for z in (za, zb):
                            zid = id(z) if z else None
                            length[zid] = length.get(zid, 0.0) + math.hypot(bx - ax, by - ay) / 2
                        samples.append((t, (ax, ay), (bx, by), (za, zb)))
                if len(length) < 2:
                    continue
                byid = {}
                for _, _, _, zz in samples:
                    for z in zz:
                        byid[id(z) if z else None] = z
                # candidate planes for the chain, longest first: the edit that leaves every net as connected as before
                done = False
                for pid in sorted(length, key=lambda k: -length[k]):
                    plane = byid[pid]
                    cut = pcbnew.SHAPE_POLY_SET()
                    for t, p0, p1, zz in samples:
                        if all((id(z) if z else None) == pid for z in zz):
                            continue
                        cut.BooleanAdd(seg_poly(p0, p1, mm(t.GetWidth()) / 2 + margin))
                    if cut.OutlineCount() == 0:
                        continue
                    cut.Simplify()
                    pnet = plane.GetNetname() if plane else "(none)"
                    saved = [(z, pcbnew.SHAPE_POLY_SET(z.Outline())) for z in zones]
                    log = []
                    for z in zones:
                        zn = z.GetNetname()
                        if zn in ("GND", "") or z is plane:
                            continue
                        inter = pcbnew.SHAPE_POLY_SET(z.Outline())
                        inter.BooleanIntersection(cut)
                        if inter.OutlineCount() == 0 or inter.Area() <= 0:
                            continue
                        z.Outline().BooleanSubtract(cut)
                        z.Outline().Simplify()
                        log.append("cut %.3f mm2 from %s" % (inter.Area() / 1e12, zn.split("/")[-1]))
                    if plane is not None and pnet not in ("GND", ""):
                        before = plane.Outline().Area()
                        plane.Outline().BooleanAdd(cut)
                        plane.Outline().Simplify()
                        if plane.Outline().Area() > before:
                            log.append("added %.3f mm2 to %s" % ((plane.Outline().Area() - before) / 1e12, pnet.split("/")[-1]))
                    if not log:
                        continue
                    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
                    b.BuildConnectivity()
                    unc = b.GetConnectivity().GetUnconnectedCount(False)
                    if unc <= base_unc:
                        edits += 1; done = True
                        print("  %s, chain under %s: %s (unconnected %d)" % (net.split("/")[-1], pnet.split("/")[-1],
                                                                             "; ".join(log), unc))
                        break
                    print("  %s, chain under %s: refused (unconnected %d > %d): %s" % (net.split("/")[-1], pnet.split("/")[-1],
                                                                                      unc, base_unc, "; ".join(log)))
                    for z, o in saved:                 # (SetOutline takes ownership of a pointer: copy in place)
                        ol = z.Outline(); ol.RemoveAllContours(); ol.BooleanAdd(o)
                    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
                if not done:
                    print("  %s: no plane choice keeps every net connected; left for the coordinator" % net.split("/")[-1])
        if not edits:
            print("split_fix: round %d: no edit possible; stopping" % rnd)
            break
    b.Save(out)
    rows = crossings(out, netlist) if os.path.exists(out) else []
    print("split_fix: %d crossings left -> %s" % (len(rows), out))
    for r in rows[:20]:
        print("  left: %s at %s %s -> %s" % (r["what"].split("/")[-1], r["at"], r["from"], r["to"]))
    return 0 if not rows else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
