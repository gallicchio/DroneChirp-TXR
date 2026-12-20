#!/usr/bin/env python3
"""four.py PIECES_JSON BOARD [LOG]: the E6 nets' own state on BOARD, from route_kicad_pieces' --json.
Each leg must be a net on BOARD's pads with two or more pads, and the JSON must have measured the board (nets > 0,
the same board): otherwise exit 1 (a run that measured nothing must not pass).  LOG: the build's log, for the lane lines."""
import json, os, re, sys
T = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sde17", "DroneChirp-ECP5", "tools")   # (pod agent 24, 20:4x: seeds/ has no plan/ tree; test 5's tree, read only)
sys.path.insert(0, T)
import route_kicad_pieces as K
LEGS = ["REF_MON_P", "REF_MON_N", "Net-(U104-OUT3_P)", "Net-(U104-OUT3_N)", "DLY_OUT_P", "DLY_OUT_N"]
j = json.load(open(sys.argv[1]))
board = sys.argv[2]
if j.get("nets", 0) <= 0 or os.path.realpath(j["board"]) != os.path.realpath(board):
    sys.exit("four.py: %s did not measure %s" % (sys.argv[1], board))
nets = K.board_nets(board)
txt = open(board).read()
bad = 0
for leg in LEGS:
    full = [n for n in nets if n == leg or n.split("/")[-1] == leg]
    if len(full) != 1 or nets[full[0]] < 2:
        print("%-20s NOT FOUND on the board's pads (%s)" % (leg, full)); bad += 1; continue
    n = full[0]
    esc = n.replace("/", "{slash}") if "{slash}" in txt and n not in txt else n
    items = len(re.findall(r'\(net "%s"\)' % re.escape(n), txt))
    k = j["links"].get(n, 0)
    print("%-20s pads %d, copper items naming it %d, links %d: %s" % (leg, nets[n], items, k, "WHOLE" if not k else "IN PIECES"))
if len(sys.argv) > 3:
    for ln in open(sys.argv[3], errors="replace"):
        if re.search(r"lane (OUT3|REF_MON|DLY_OUT):|planned lanes laid", ln):
            print("log: " + ln.strip()[:230])
sys.exit(1 if bad else 0)
