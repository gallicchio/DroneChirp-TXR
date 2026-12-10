#!/usr/bin/env python3
"""analog_ref.py BOARD [--json OUT] [--min 0.5] -- (Pod layout agent 19, 2026-12-09; the coordinator's finish item (b),
CostasLink-FMC rev B's lesson "a post-route supply pour reaches the layer next to it, over the accurate analog lines
there")

On the JLC06161H stack the inner signal layers In2 and In3 face each other with no plane between (In1 and In4 are the
ground planes), so a line on In2 or In3 returns half its current on whatever the other one holds over it.  For each
accurate analog net (ANALOG: REF_MON_AC, the ADS112C04s' inputs, the heater sense lines, the PLL's tuning node and loop
filter), every track on In2 or In3 is sampled every 0.1 mm; a sample is "under a rail"
where a supply net's copper (a track, or a filled zone) on the facing layer lies within the line's half width + 0.1 mm
of it.  Prints each net's length under each rail, and fails a net with --min mm (default 0.5) or more under rails.
Lines on F.Cu and B.Cu face In1 and In4 (ground) and are not counted.  KiCad's Python (re-execs itself)."""
import collections, fnmatch, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402

F, mm = pcbnew.FromMM, pcbnew.ToMM
# the coordinator's list (2026-12-09): REF_MON_AC; the ADS112C04s' inputs (U416/U417 pins 4, 5, 7-9: Net-(U41x-AIN3),
# CML_SNS_A/B, FF_NTC_A/B_N/P); the heater sense lines (HEATn_I); the PLL's tuning node and loop filter (VTUNE, the
# charge pump's output Net-(U102-CPout), Net-(C122-Pad1))
ANALOG = ("REF_MON_AC", "Net-(U416-AIN3)", "Net-(U417-AIN3)", "CML_SNS_A", "CML_SNS_B", "FF_NTC_?_?", "HEAT?_I", "VTUNE",
          "Net-(U102-CPout)", "Net-(C122-Pad1)")
RAIL = re.compile(r"^(\+|VIO$)")
FACING = {"In2.Cu": "In3.Cu", "In3.Cu": "In2.Cu"}
STEP = 0.1


def dseg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def main(a):
    opt = {}
    for k in ("--json", "--min"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    lim = float(opt.get("--min", 0.5))
    b = pcbnew.LoadBoard(a[0])
    ox, oy = BI.ORIGIN
    short = lambda n: n.split("/")[-1]
    is_an = lambda n: any(fnmatch.fnmatchcase(short(n), p) for p in ANALOG)
    lines, rails = [], collections.defaultdict(list)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        L = t.GetLayerName()
        if L not in FACING:
            continue
        n = t.GetNetname()
        s, e = t.GetStart(), t.GetEnd()
        seg = ((mm(s.x), mm(s.y)), (mm(e.x), mm(e.y)), mm(t.GetWidth()) / 2)
        if is_an(n):
            lines.append((short(n), L, seg))
        elif RAIL.match(short(n)):
            rails[L].append((short(n), seg))
    fills = collections.defaultdict(list)
    for z in b.Zones():
        if z.GetIsRuleArea() or not RAIL.match(short(z.GetNetname())):
            continue
        for Ln in FACING:
            Lid = b.GetLayerID(Ln)
            if z.IsOnLayer(Lid):
                fp = z.GetFilledPolysList(Lid)
                if fp.OutlineCount():
                    fills[Ln].append((short(z.GetNetname()), fp))
    under = collections.defaultdict(float)
    where = {}
    for n, L, (p0, p1, hw) in lines:
        oL = FACING[L]
        k = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / STEP))
        for i in range(k):
            p = (p0[0] + (p1[0] - p0[0]) * (i + 0.5) / k, p0[1] + (p1[1] - p0[1]) * (i + 0.5) / k)
            r = hw + 0.1
            hit = None
            for rn, (a0, a1, rhw) in rails[oL]:
                if dseg(p, a0, a1) < r + rhw:
                    hit = rn
                    break
            if hit is None:
                v = pcbnew.VECTOR2I(F(p[0]), F(p[1]))
                for rn, fp in fills[oL]:
                    if fp.Collide(v, F(r)):
                        hit = rn
                        break
            if hit:
                key = (n, L, hit, oL)
                under[key] += math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / k
                where.setdefault(key, (round(p[0] - ox, 2), round(p[1] - oy, 2)))
    per_net = collections.defaultdict(float)
    for (n, L, rn, oL), v in under.items():
        per_net[n] += v
    bad = {n for n, v in per_net.items() if v >= lim}
    for key, v in sorted(under.items(), key=lambda kv: -kv[1]):
        n, L, rn, oL = key
        print("%s %-18s on %-6s %.1f mm under %-12s on %s, first at (%.2f, %.2f)" % (
            "FAIL" if n in bad else "    ", n, L, v, rn, oL, where[key][0], where[key][1]))
    an_nets = sorted({n for n, _, _ in lines})
    print("analog_ref: %d accurate analog nets with In2/In3 copper; %d with %.1f mm or more under a rail on the facing "
          "layer: %s" % (len(an_nets), len(bad), lim, ", ".join(sorted(bad)) or "none"))
    if "--json" in opt:
        json.dump([dict(net=k[0], layer=k[1], rail=k[2], rail_layer=k[3], mm=round(v, 2), at=where[k], fail=k[0] in bad)
                   for k, v in sorted(under.items(), key=lambda kv: -kv[1])], open(opt["--json"], "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
