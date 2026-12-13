#!/usr/bin/env python3
"""kicad_rails.py BOARD [--json OUT] -- (pod agent 24, 2026-12-13; the coordinator's ruling on the +2V5_CML item)
KiCad's own connectivity of the rail nets on a board filled with the run's own rules (build/rc3/planned/TAG, which
fill_planned.sh writes with its .kicad_pro and .kicad_dru beside it; no refill here, so the fill is the run's).
The router, zone_pieces.py and laycheck join copper by geometry: two items of a net whose copper overlaps at all are
one piece to them.  KiCad joins items only through anchors (a track's end inside the other item, a via or pad centre
inside a track, a fill piece's spokes), so a router join that grazes a planned row (nr4b: C738.1's via at
(29.2, 60.2) overlapping +2V5_CML's In2 row by 0.0015 mm2) is a whole net to every tool but an unconnected item in
KiCad's DRC, and in the finish's.  This gate reads kicad-cli's DRC (tools/rc3/kicad_pieces.py) and FAILs on any rail
net with unconnected items: names starting "+", ISNS_*, and the heater nets (every net on a 2512 heater's pad or a
SOT-223's non-gate pad, as gen/routes.net_kind's "heat").  Signal nets are left out: a plan test stops after the rails.
Exit 0 none, 1 some, 2 a tool error.  Last line: "kicad_rails: N rail nets in pieces (NET LINKS, ...)"."""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def heater_nets(board):
    """Nets on a 2512 resistor's pads or a SOT-223's non-gate pads, read from the board file's text."""
    txt = open(board).read()
    nets = set()
    for m in re.finditer(r'\(footprint "([^"]*)"(.*?)\n\t\)', txt, re.S):
        fpid, body = m.group(1), m.group(2)
        lib = fpid.split(":")[-1]
        if not (lib.startswith("R_2512") or lib.startswith("SOT-223")):
            continue
        for pm in re.finditer(r'\(pad "([^"]*)".*?\(net (?:\d+ )?"([^"]*)"\)', body, re.S):
            num, net = pm.group(1), pm.group(2)
            if lib.startswith("SOT-223") and num == "1":
                continue
            nets.add(net.split("/")[-1])
    return nets


def main(a):
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 2
    board = a[0]
    out = a[a.index("--json") + 1] if "--json" in a else None
    try:
        import kicad_pieces
        by = kicad_pieces.pieces(board)
    except Exception as e:
        print("kicad_rails: ERROR %s: %s" % (type(e).__name__, e))
        return 2
    heat = heater_nets(board)
    rail = lambda n: n.startswith("+") or n.startswith("ISNS_") or n in heat
    bad = [(n.split("/")[-1], v) for n, v in by.items() if rail(n.split("/")[-1])]
    for n, v in bad:
        for pair in v:
            print("  %-22s %s" % (n, "  |  ".join("(%.2f, %.2f) %s" % (x, y, d) for x, y, d in pair)))
    if out:
        json.dump({n: v for n, v in bad}, open(out, "w"), indent=1)
    print("kicad_rails: %d rail nets in pieces (%s); %d nets in pieces in all (KiCad's DRC on the run-rules fill)" % (
        len(bad), ", ".join("%s %d" % (n, len(v)) for n, v in bad) or "none", len(by)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
