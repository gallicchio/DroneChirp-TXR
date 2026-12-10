#!/usr/bin/env python3
"""cut_rows.py SLOW_IN SLOW_OUT BOARD --pads REF.PAD[,...] --nets NET[,...] [--r 1.3] [--layers-only]
-- (Pod layout agent 21, 2026-12-09) a pad walled in by planned rows, freed locally: every row item (line or via) of the
named nets whose copper comes within R mm of one of the named pads' centres is taken out of the plan (SLOW_IN ->
SLOW_OUT, gen/rc3_slow.json's form), so that a plan trial can route the walled pad's net first and then rejoin only the
cut nets' gaps round it (DRONECHIRP_TRIAL_PLAN = the walled nets, then the cut nets; tools/rc3/fold_stages.py --plan
for the walled nets, --append for the cut ones).  Why not re-plan the walling rows whole: agent 21's trial a21_g9a
re-routed SNS_SDA's 150 items (with FF_NTC_B_N, MON_2V5_CML, Net-(U501B--)) round the four walled pads; the plan
point refused nothing, but the rails then routed elsewhere: 149 rails-stage items refused (pb12 28) and five heater
and sense rails in pieces.  A local cut leaves the rest of every row, and so the rails, where they were.

BOARD gives the pads' positions (any RC3 board on the same placement: a plan test's rails.kicad_pcb).  The distance is
copper to the pad's centre: a line's centre-line distance less its half width, a via's centre distance less its pad's
radius.  --layers-only: a line counts only on the pad's own copper layers (vias always).  Prints each cut item by net,
pad and layer, and each cut net's items before and after.  KiCad's Python for BOARD (re-execs itself)."""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(M, "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew               # noqa: E402
import board_info as BI     # noqa: E402

LNAME = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}


def segd(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy or 1e-12
    u = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / L2))
    return math.hypot(a[0] + u * dx - px, a[1] + u * dy - py)


def main(a):
    opt = {}
    for k in ("--pads", "--nets", "--r"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    layers_only = "--layers-only" in a
    if layers_only:
        a.remove("--layers-only")
    src, dst, brd = a
    R = float(opt.get("--r", "1.3"))
    nets = [n for n in opt["--nets"].split(",") if n]
    b = pcbnew.LoadBoard(brd)
    OX, OY = BI.ORIGIN
    mm = pcbnew.ToMM
    pads = []
    for spec in opt["--pads"].split(","):
        ref, num = spec.rsplit(".", 1)
        f = b.FindFootprintByReference(ref)
        ps = [p for p in f.Pads() if p.GetNumber() == num] if f else []
        if not ps:
            sys.exit("cut_rows: no pad %s on %s" % (spec, brd))
        p = ps[0]
        lay = {L for L, c in ((0, pcbnew.F_Cu), (1, pcbnew.In2_Cu), (2, pcbnew.B_Cu), (3, pcbnew.In3_Cu)) if p.IsOnLayer(c)}
        pads.append((spec, mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY, lay))
    d = json.load(open(src))
    total = 0
    for n in nets:
        v = d["nets"].get(n)
        if v is None:
            print("cut_rows: %s has no rows: skipped" % n)
            continue
        keep, cut = [], []
        for r in v["rows"]:
            hit = None
            for spec, px, py, lay in pads:
                if r[0] == "line":
                    if layers_only and r[2] not in lay:
                        continue
                    pts = r[3]
                    dd = min(segd(px, py, pts[k], pts[k + 1]) for k in range(len(pts) - 1)) - r[4] / 2
                    where = LNAME.get(r[2], str(r[2]))
                else:
                    dd = math.hypot(r[2][0] - px, r[2][1] - py) - r[3][0] / 2
                    where = "via"
                if dd < R:
                    hit = (spec, where, dd)
                    break
            (cut if hit else keep).append((r, hit))
        for r, (spec, where, dd) in cut:
            print("   cut %-16s at %-8s %-7s %.2f mm  %s" % (n, spec, where, dd, json.dumps(r[2:4] if r[0] == "line" else r[2])))
        print("cut_rows: %s: %d of %d items cut" % (n, len(cut), len(v["rows"])))
        total += len(cut)
        v["rows"] = [r for r, _ in keep]
        if cut:
            v["from"] = v.get("from", "") + " (agent 21: %d items within %.2f mm of %s cut, cut_rows.py)" % (
                len(cut), R, ",".join(sorted({h[0] for _, h in cut})))
    json.dump(d, open(dst, "w"), indent=0)
    print("cut_rows: %d items cut -> %s" % (total, dst))


if __name__ == "__main__":
    main(sys.argv[1:])
