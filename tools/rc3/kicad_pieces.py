#!/usr/bin/env python3
"""kicad_pieces.py BOARD [--rules DIR] [--refill] [--json OUT] [--nets A,B]  (Pod layout agent 18, 2026-12-09)

KiCad's own count of nets in pieces: kicad-cli's DRC on BOARD (staged in a scratch directory beside the project file
and .kicad_dru from DIR, default BOARD's directory, so the fill and the rules are the run's), its unconnected items
grouped by net.  The router's count (gen/routes, route_report.json) is taken before tidy, drcfix and the refill and
cannot see a link they remove; this one is the board as it will be made.  --refill fills the zones first (a board
saved before its fill: the router's snapshots).  Prints one line a net: NET  LINKS  (x, y) of the first item."""
import collections, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import kienv


def pieces(board, rules=None, refill=False):
    board = os.path.abspath(board)
    rules = os.path.abspath(rules or os.path.dirname(board))
    d = tempfile.mkdtemp(prefix="kpieces_")
    try:
        name = "DroneChirp-TXR"
        shutil.copy(board, os.path.join(d, name + ".kicad_pcb"))
        for ext in (".kicad_pro", ".kicad_dru"):
            src = [f for f in os.listdir(rules) if f.endswith(ext)]
            if src:
                shutil.copy(os.path.join(rules, src[0]), os.path.join(d, name + ext))
            elif refill:   # (coordinator, 2026-12-13) a refill under KiCad's default rules draws pours back by mm and
                # invents links (agent 24's +2V5_CML item at (48.4, 63.3)): refuse rather than answer wrongly
                raise SystemExit("kicad_pieces: --refill needs the run's %s in %s (a run's rails.kicad_pcb has none "
                                 "beside it: pass --rules RUN/hardware, or use the filled board fill_planned.sh writes)"
                                 % (ext, rules))
        out = os.path.join(d, "drc.json")
        cmd = kienv.cli() + ["pcb", "drc", "--format", "json", "--output", out] + (["--refill-zones"] if refill else []) \
            + [os.path.join(d, name + ".kicad_pcb")]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        rep = json.load(open(out))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    by = collections.OrderedDict()
    for it in rep.get("unconnected_items", []):
        items = it.get("items", [])
        if not items:
            continue
        desc = items[0].get("description", "")
        net = desc.split("[", 1)[1].split("]", 1)[0] if "[" in desc else "?"
        by.setdefault(net, []).append([(round(i["pos"]["x"], 2), round(i["pos"]["y"], 2), i.get("description", "")[:80])
                                       for i in items])
    return by


def main(a):
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    rules = a[a.index("--rules") + 1] if "--rules" in a else None
    only = set(a[a.index("--nets") + 1].split(",")) if "--nets" in a else None
    by = pieces(a[0], rules, "--refill" in a)
    if only:
        by = collections.OrderedDict((n, v) for n, v in by.items() if n.split("/")[-1] in only or n in only)
    print("%s: %d nets in pieces, %d links (KiCad's DRC)" % (os.path.basename(a[0]), len(by), sum(map(len, by.values()))))
    for n, v in by.items():
        print("  %-28s %2d  (%.2f, %.2f)" % (n.split("/")[-1], len(v), v[0][0][0], v[0][0][1]))
    if "--json" in a:
        json.dump(by, open(a[a.index("--json") + 1], "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
