#!/usr/bin/env python3
"""corrpair.py TABLE_IN CORRIDOR NETS TABLE_OUT (E21, pod agent 24, 2026-12-19; DECISIONS ~23:xx item 2): a corridor that
must hold a coupled pair's channel, not one leg's.  gencorr.py cuts a corridor from a reference path's tracks, each line
at the track's own half width; a pair the coupled pass found closed (agent 25's "0 steps": G0_INJ, closed on the pair
grid by the +2V5_CML CML-W jumper's via at board (25.10, 53.70)) needs the pair's width held.  Every track line of
CORRIDOR on a net of NETS (comma separated short names) gets the coupled pair's reach as its half width:
gen/fastgap.PAIR_REACH on 8 layers, the "pair" centreline's reach to a leg's outer edge plus a mitre (F/B 0.29, the inner
layers 0.21).  A via line (zero length) keeps its own.  A line already wider keeps its width.  Writes TABLE_OUT; prints
each changed line and the corridor's via-refusal reach before and after (half width + CLEAR 0.16 + a 0.45 via's 0.225)."""
import json, sys
tin, name, nets, tout = sys.argv[1:5]
nets = set(nets.split(","))
REACH = {"F.Cu": 0.29, "B.Cu": 0.29, "In2.Cu": 0.21, "In5.Cu": 0.21, "In4.Cu": 0.21}
t = json.load(open(tin))
c = [c for c in t["corridors"] if c["name"] == name]
if len(c) != 1:
    sys.exit("corrpair: %d corridors named %r" % (len(c), name))
c = c[0]
n = 0
for l in c["lines"]:
    if l.get("net", "").split("/")[-1] not in nets or l["a"] == l["b"]:
        continue
    want = REACH.get(l["layer"])
    if want is None or l["hw"] >= want:
        continue
    print("   %s %s (%.3f, %.3f)-(%.3f, %.3f): hw %.3f -> %.3f (via refused within %.3f -> %.3f mm of its centre line)" % (
        l["layer"], l["net"].split("/")[-1], l["a"][0], l["a"][1], l["b"][0], l["b"][1], l["hw"], want,
        l["hw"] + 0.16 + 0.225, want + 0.16 + 0.225))
    l["hw"] = want
    n += 1
c["why"] = c.get("why", "") + ("; (E21, corrpair.py, DECISIONS ~23:xx item 2) the lines of %s at the coupled pair's reach "
                               "(fastgap.PAIR_REACH: F/B 0.29, inner 0.21): the coupled pass's channel, not one leg's"
                               % " ".join(sorted(nets)))
json.dump(t, open(tout, "w"), indent=1)
print("corrpair: %s: %d lines widened to the pair's reach; written %s" % (name, n, tout))
