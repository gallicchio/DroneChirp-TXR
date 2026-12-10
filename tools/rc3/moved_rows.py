#!/usr/bin/env python3
"""moved_rows.py OLD_SLOW NEW_SLOW OLD_BOARD NEW_BOARD [--nets A,B] [--gap 0.5] [--run 1.0] [--json OUT]
-- (Pod layout agent 21, 2026-12-10; the coordinator's ruling on plan g9's moved rows, DECISIONS.md RC3) what a plan
change moves inside the EM-verified boxes, and whether a moved row comes beside or across an RF, lane or clock
structure where the old plan had none.

1. Per box (tools/rc3/plan_in.py BOXES), each net's row items (gen/rc3_slow.json's form) removed and added between
   OLD_SLOW and NEW_SLOW: the counts S6's list asks for (the ruling's item (c)).
2. For every ADDED line of a changed net (or of --nets), the structures near it on NEW_BOARD (a planned board built
   on NEW_SLOW: a plan test's rails.kicad_pcb or a trial's board), and for every REMOVED line the same on OLD_BOARD:
   copper of an RF- or DIFF-class net, a lane (gen/rc3_lanes.json's nets) or a clock (tools/rc3/clk_clear.CLOCKS) on
   the row's layer, or on the facing inner layer (In2/In3; F and B face their ground planes), within --gap mm edge to
   edge.  A "run" is near-parallel (within 30 degrees) for --run mm or more of the row's length; a "crossing" is a
   steeper pass within the gap.  A run or crossing (net, layer pair) that the new rows have and the old rows do not is
   NEW (the ruling's item (b)): printed with its length and smallest gap, for S6 and the coordinator.
KiCad's Python (re-execs itself).  Exit 1 if any NEW run or crossing is found."""
import fnmatch, json, math, os, subprocess, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(ROOT, "gen")]
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
sys.argv.remove("--inside")
import pcbnew               # noqa: E402
import board_info as BI     # noqa: E402

BOXES = {"bankA": (0.5, 68.0, 33.0, 109.5), "bankB": (47.0, 68.0, 79.5, 109.5), "lineA": (9.0, 109.5, 19.0, 155.5),
         "lineB": (61.0, 109.5, 71.0, 155.5), "legs0": (5.0, 50.0, 26.0, 68.0), "legs1": (54.0, 50.0, 75.0, 68.0),
         "lane0": (18.0, 26.0, 38.0, 60.0), "lane1": (42.0, 26.0, 62.0, 60.0)}   # (= plan_in.py's; kept in step)
CLOCKS = ("*REFCLK_P", "*REFCLK_N", "*P2C_CLK_P", "*P2C_CLK_N", "*CLK_Q0P", "*U103-Q0_N*", "*CLK_Q2P", "*U103-Q2_N*",
          "*CLK_S0_P", "*CLK_S0_N", "*CLK_S1_P", "*CLK_S1_N", "*U102-RFout*", "*U103-CLK*", "*REFCLK2_P", "*REFCLK2_N",
          "*REF_OUT2P", "*REF_OUT2N", "*REF_SQIN*", "*U104-OUT*", "*U104-IN*")   # (= clk_clear.CLOCKS)
LI = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
FACING = {"F.Cu": ("F.Cu",), "B.Cu": ("B.Cu",), "In2.Cu": ("In2.Cu", "In3.Cu"), "In3.Cu": ("In3.Cu", "In2.Cu")}
STEP = 0.1


def lanes():
    try:
        d = json.load(open(os.path.join(ROOT, "gen", "rc3_lanes.json")))
    except OSError:
        return set()
    out = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("net", "p", "n", "nets", "P", "N") and isinstance(v, str):
                    out.add(v)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                if isinstance(v, str) and (v.endswith("_P") or v.endswith("_N")):
                    out.add(v)
                walk(v)
    walk(d)
    return out


def structures(path, lane_nets):
    """the RF/DIFF/lane/clock tracks of a board, in board-frame mm: [(net, layer, a, b, half width)]"""
    b = pcbnew.LoadBoard(path)
    OX, OY = BI.ORIGIN
    mm = pcbnew.ToMM
    out = []
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK":
            continue
        n = t.GetNetname().split("/")[-1]
        cls = t.GetNetClassName() if hasattr(t, "GetNetClassName") else ""
        if not (cls.split(",")[0] in ("RF", "DIFF") or n in lane_nets or any(fnmatch.fnmatchcase(n, p) for p in CLOCKS)):
            continue
        a = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY)
        c = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
        out.append((n, t.GetLayerName(), a, c, mm(t.GetWidth()) / 2))
    return out


def segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy or 1e-12
    u = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(a[0] + u * dx - p[0], a[1] + u * dy - p[1])


def angle(a, b, c, d):
    t1 = math.atan2(b[1] - a[1], b[0] - a[0]); t2 = math.atan2(d[1] - c[1], d[0] - c[0])
    x = abs((t1 - t2) % math.pi)
    return math.degrees(min(x, math.pi - x))


def near(rows, struct, gap):
    """{(row net, structure net, layer pair): [run mm, cross mm, min gap]} for the row lines"""
    res = collections.defaultdict(lambda: [0.0, 0.0, 9.9])
    by_layer = collections.defaultdict(list)
    for s in struct:
        by_layer[s[1]].append(s)
    for r in rows:
        if r[0] != "line":
            continue
        L = LI[r[2]]
        a, b = r[3]
        hw = r[4] / 2
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(ln / STEP))
        for k in range(n):
            p = (a[0] + (b[0] - a[0]) * (k + 0.5) / n, a[1] + (b[1] - a[1]) * (k + 0.5) / n)
            for FL in FACING[L]:
                best = None
                for s in by_layer[FL]:
                    if abs(s[2][0] - p[0]) > 3 and abs(s[3][0] - p[0]) > 3 and abs(s[2][1] - p[1]) > 3 and abs(s[3][1] - p[1]) > 3:
                        continue
                    e = segd(p, s[2], s[3]) - s[4] - hw
                    if e < gap and (best is None or e < best[0]):
                        best = (e, s)
                if best:
                    e, s = best
                    key = (r[1], s[0], L + "/" + FL)
                    v = res[key]
                    if angle(a, b, s[2], s[3]) <= 30.0:
                        v[0] += ln / n
                    else:
                        v[1] += ln / n
                    v[2] = min(v[2], e)
    return res


def main(a):
    opt = {}
    for k in ("--nets", "--gap", "--run", "--json"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    old_s, new_s, old_b, new_b = a
    gap, run = float(opt.get("--gap", "0.5")), float(opt.get("--run", "1.0"))
    A = json.load(open(old_s))["nets"]; B = json.load(open(new_s))["nets"]
    key = lambda r: json.dumps(r)
    changed = [n for n in sorted(set(A) | set(B)) if [key(r) for r in A.get(n, {}).get("rows", [])] !=
               [key(r) for r in B.get(n, {}).get("rows", [])]]
    want = opt["--nets"].split(",") if "--nets" in opt else changed
    report = {"boxes": {}, "new": [], "nets": want}
    print("moved_rows: %d nets' rows differ; checked: %s" % (len(changed), ", ".join(want)))
    for n in changed:
        ra = {key(r) for r in A.get(n, {}).get("rows", [])}; rb = {key(r) for r in B.get(n, {}).get("rows", [])}
        for s_, i in ((ra - rb, 0), (rb - ra, 1)):
            for k in s_:
                r = json.loads(k)
                pts = r[3] if r[0] == "line" else [r[2]]
                for bx, (x0, y0, x1, y1) in BOXES.items():
                    if any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in pts):
                        report["boxes"].setdefault(bx, {}).setdefault(n, [0, 0])[i] += 1
    for bx in BOXES:
        for n, (rm, ad) in sorted(report["boxes"].get(bx, {}).items()):
            print("   box %-6s %-18s removed %3d added %3d" % (bx, n, rm, ad))
    ln = lanes()
    so, sn = structures(old_b, ln), structures(new_b, ln)
    old_rows = [r for n in want for r in A.get(n, {}).get("rows", []) if key(r) not in {key(q) for q in B.get(n, {}).get("rows", [])}]
    new_rows = [r for n in want for r in B.get(n, {}).get("rows", []) if key(r) not in {key(q) for q in A.get(n, {}).get("rows", [])}]
    no, nn = near(old_rows, so, gap), near(new_rows, sn, gap)
    print("moved_rows: removed lines near structures on OLD_BOARD (for reference):")
    for k, (r_, c_, g_) in sorted(no.items()):
        if r_ >= run or c_ > 0:
            print("   old %-14s by %-16s %-13s run %.2f mm cross %.2f mm min gap %.2f" % (k[0], k[1], k[2], r_, c_, g_))
    print("moved_rows: added lines near structures on NEW_BOARD:")
    bad = 0
    for k, (r_, c_, g_) in sorted(nn.items()):
        if not (r_ >= run or c_ > 0):
            continue
        o = no.get(k)
        is_new = o is None or (r_ >= run and o[0] < run) or (c_ > 0 and o[1] == 0)
        tag = "NEW" if is_new else "as before"
        bad += is_new
        print("   %-9s %-14s by %-16s %-13s run %.2f mm cross %.2f mm min gap %.2f" % (tag, k[0], k[1], k[2], r_, c_, g_))
        if is_new:
            report["new"].append({"row": k[0], "structure": k[1], "layers": k[2], "run": round(r_, 2), "cross": round(c_, 2),
                                  "gap": round(g_, 3)})
    print("moved_rows: %d new run(s) or crossing(s) beside an RF, lane or clock structure" % bad)
    if "--json" in opt:
        json.dump(report, open(opt["--json"], "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
