#!/usr/bin/env python3
"""close_r10.py LINE RUNDIR NET[,NET...] [--partial NET,...] [--out FILE] -- (pod agent 24, 2026-12-12; RC3 netlist
revision 10's closure step, the coordinator's approval for f8 / e8) a rework trial's bridges as planned copper: the
items the trial (DRONECHIRP_TRIAL=..., DRONECHIRP_TRIAL_REWORK=1: RUNDIR/trial_rework.kicad_pcb) laid for each named
net that its imported board (RUNDIR/imported.kicad_pcb, DRONECHIRP_REWORK_SNAPSHOT) lacks, written as LINE's table in
gen/rc3_split_close.json (revb_copper's item form, board mm: ["track", NET, L (0 F.Cu, 1 In2.Cu, 2 B.Cu, 3 In3.Cu),
[[x, y], [x, y]], W], ["via", NET, [x, y], [D, DRILL]]), with the SRC the run reworked (its md5, from RUNDIR/INPUTS.txt).
gen/rc3_split.close_rows lays them on a run of that line and SRC.  Only nets the trial left whole (its log's TRIAL
lines) are taken, but for --partial ones.  Writes FILE (default gen/rc3_split_close.json.new; mv by hand), the other
lines' tables kept.  KiCad's Python (re-execs itself)."""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(M, "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew               # noqa: E402
import board_info as BI     # noqa: E402

a = sys.argv[1:]
partial, out = set(), os.path.join(M, "gen", "rc3_split_close.json.new")
if "--partial" in a:
    k = a.index("--partial"); partial = set(a[k + 1].split(",")); del a[k:k + 2]
if "--out" in a:
    k = a.index("--out"); out = a[k + 1]; del a[k:k + 2]
line, run, nets = a[0], a[1], a[2].split(",")
OX, OY = BI.ORIGIN
mm = pcbnew.ToMM
LI = {pcbnew.F_Cu: 0, pcbnew.In2_Cu: 1, pcbnew.B_Cu: 2, pcbnew.In3_Cu: 3}


def items(path):
    b = pcbnew.LoadBoard(path)
    res = {}
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if n not in nets:
            continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            it = ("via", n, (round(mm(p.x) - OX, 3), round(mm(p.y) - OY, 3)),
                  (round(mm(t.GetWidth(pcbnew.F_Cu)), 3), round(mm(t.GetDrillValue()), 3)))
            key = ("v", n, round(it[2][0], 2), round(it[2][1], 2))
        else:
            if t.GetLayer() not in LI:
                continue
            s, e = t.GetStart(), t.GetEnd()
            pa = (round(mm(s.x) - OX, 3), round(mm(s.y) - OY, 3)); pb = (round(mm(e.x) - OX, 3), round(mm(e.y) - OY, 3))
            it = ("track", n, LI[t.GetLayer()], [pa, pb], round(mm(t.GetWidth()), 3))
            ends = tuple(sorted([(round(pa[0], 2), round(pa[1], 2)), (round(pb[0], 2), round(pb[1], 2))]))
            key = ("t", n, LI[t.GetLayer()], ends)
        res[key] = it
    return res


log = open(os.path.join(run, "run.log")).read()
whole = {}
for n in nets:
    m = re.findall(r"TRIAL %s \([a-z0-9]+\): ([^\n]*)" % re.escape(n), log)
    whole[n] = bool(m) and ("whole" in m[-1].lower() and "pieces" not in m[-1].lower())
    print("%-16s trial: %s" % (n, m[-1][:120] if m else "(no TRIAL line)"))
src = ""
for ln in open(os.path.join(run, "INPUTS.txt")):
    mm_ = re.search(r"SRC ([0-9a-f]{12}) ", ln)
    if mm_:
        src = mm_.group(1)
imp, tri = items(os.path.join(run, "imported.kicad_pcb")), items(os.path.join(run, "trial_rework.kicad_pcb"))
new = []
for n in nets:
    got = [it for k, it in tri.items() if k[1] == n and k not in imp]
    gone = [k for k in imp if k[1] == n and k not in tri]
    take = whole[n] or n in partial
    L = sum(((it[3][1][0] - it[3][0][0]) ** 2 + (it[3][1][1] - it[3][0][1]) ** 2) ** 0.5 for it in got if it[0] == "track")
    print("%-16s %s: %d new items (%.1f mm of track, %d vias)%s" % (
        n, "TAKEN" if take else "left (not whole)", len(got), L, sum(1 for it in got if it[0] == "via"),
        "; %d imported items gone in the trial" % len(gone) if gone else ""))
    if take:
        new += got
P = os.path.join(M, "gen", "rc3_split_close.json")
tab = json.load(open(P)) if os.path.exists(P) else {}
tab.setdefault("_doc", "RC3 netlist revision 10's closure rows, one table per line (tools/rc3/close_r10.py; laid by "
               "gen/rc3_split.close_rows when DRONECHIRP_R10_LINE names the line and SRC is the run's)")
tab[line] = {"src": src, "from": os.path.basename(os.path.normpath(run)), "nets": [n for n in nets if whole[n] or n in partial],
             "items": [[it[0], it[1], it[2], [list(p) for p in it[3]], it[4]] if it[0] == "track" else
                       [it[0], it[1], list(it[2]), list(it[3])] for it in new]}
txt = "{\n" + ",\n".join(" %s: %s" % (json.dumps(k), json.dumps(v) if k == "_doc" else
                                      "{" + ", ".join("%s: %s" % (json.dumps(kk), json.dumps(vv)) for kk, vv in v.items() if kk != "items") +
                                      ", \"items\": [\n" + ",\n".join("  " + json.dumps(i) for i in v["items"]) + "\n ]}")
                         for k, v in tab.items()) + "\n}\n"
json.loads(txt)
open(out, "w").write(txt)
print("close_r10: line %s (SRC %s, from %s): %d items -> %s" % (line, src, run, len(new), out))
