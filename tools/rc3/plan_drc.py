#!/usr/bin/env python3
"""plan_drc.py BOARD [--rules DIR] [--all]

KiCad's own DRC on a planned or routed board, keeping only the conflicts that survive to the release: copper to copper
(clearance, shorts, crossings), copper to a hole (hole_clearance: NPTH pegs and drills), copper to the board edge, and
hole to hole.  A plan model that leaves out holes or the outline passes rows KiCad then fails at the finish (fr5c's
S_REF_MON and S_ALERT_N rows by J1's NPTH peg, SNS_SDA's via 0.5 mm from the edge; coordinator, 2026-12-16).

Left out, as the stage that follows mends them: dangling tracks and vias (a plan's rows wait for the router), silk,
and text.  Same-net vias 0.001-0.10 mm apart count too (they were skipped as "tidy merges them" until fr5l v6 carried
three SPI_SCK pairs 0.015 mm apart, plan beside gen fan-out, that TIDY_HARD would keep; coordinator, 2026-12-16;
DRONECHIRP_PLAN_DRC_MERGE=1 restores the old skip).  Co-located holes count: two vias of one net at one
spot are two drill hits, and under DRONECHIRP_TIDY_HARD tidy no longer merges planned ones (s504's finished board kept
26; coordinator, 2026-12-16).  Same-net zones that overlap are
listed as info.  Positions are board mm (KiCad - (30, 15)).

--rules DIR: where the run's .kicad_pro and .kicad_dru are (a run's rails.kicad_pcb has none beside it: pass
RUN/hardware).  Without them KiCad's defaults apply and the custom rules (the SMA antipads) are not checked.
--all: print every violation KiCad reports, unfiltered.

Exit 0 with no conflict, 1 with any, 2 on a tool error."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import kienv  # noqa: E402

SKIP = {"track_dangling", "via_dangling", "silk_over_copper", "silk_overlap", "silk_edge_clearance",
        "silk_clearance", "text_height", "text_thickness", "unconnected_items",
        "isolated_copper", "starved_thermal", "lib_footprint_mismatch", "lib_footprint_issues"}
MERGE = 0.10   # same-net vias nearer than this are merged by tidy


def drc(board, rules):
    d = tempfile.mkdtemp(prefix="plan_drc_")
    try:
        name = "DroneChirp-TXR"
        shutil.copy(board, os.path.join(d, name + ".kicad_pcb"))
        have = []
        for ext in (".kicad_pro", ".kicad_dru"):
            src = [f for f in os.listdir(rules) if f.endswith(ext)]
            if src:
                shutil.copy(os.path.join(rules, src[0]), os.path.join(d, name + ext))
                have.append(ext)
        out = os.path.join(d, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--format", "json", "--output", out,
                                      os.path.join(d, name + ".kicad_pcb")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if not os.path.exists(out):
            raise SystemExit("plan_drc: KiCad wrote no report")
        return json.load(open(out)), have
    finally:
        shutil.rmtree(d, ignore_errors=True)


def show(it):
    p = it.get("pos", {})
    return "%s @(%.2f,%.2f)" % (it.get("description", "")[:90], p.get("x", 0) - 30, p.get("y", 0) - 15)


def main(a):
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    board = os.path.abspath(a[0])
    rules = os.path.abspath(a[a.index("--rules") + 1]) if "--rules" in a else os.path.dirname(board)
    rep, have = drc(board, rules)
    v = rep.get("violations", [])
    if "--all" in a:
        for x in v:
            print(x.get("type"), "|", " ;; ".join(show(i) for i in x.get("items", [])))
    bad, info = [], []
    for x in v:
        t = x.get("type", "")
        items = x.get("items", [])
        nets = [re.findall(r"\[([^\]]*)\]", i.get("description", "")) for i in items]
        nets = [n[0] if n else None for n in nets]
        same = len(nets) == 2 and nets[0] is not None and nets[0] == nets[1]
        if t in SKIP:
            continue
        if t == "zones_intersect" and same:
            info.append((t, items))
            continue
        if t == "hole_to_hole" and same and len(items) == 2:
            p, q = items[0].get("pos", {}), items[1].get("pos", {})
            if os.environ.get("DRONECHIRP_PLAN_DRC_MERGE") == "1" and \
                    math.hypot(p.get("x", 0) - q.get("x", 0), p.get("y", 0) - q.get("y", 0)) < MERGE:
                continue
        bad.append((t, items))
    print("plan_drc: %s: %d conflicts (copper, holes, edge), %d info; %d violations from KiCad in all%s"
          % (os.path.basename(board), len(bad), len(info), len(v),
             "" if len(have) == 2 else "; WARNING: no %s in %s, KiCad's defaults used"
             % (" or ".join(e for e in (".kicad_pro", ".kicad_dru") if e not in have), rules)))
    for t, items in bad:
        print("  FAIL %-22s %s" % (t, " ;; ".join(show(i) for i in items)))
    for t, items in info:
        print("  info %-22s %s" % (t, " ;; ".join(show(i) for i in items)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
