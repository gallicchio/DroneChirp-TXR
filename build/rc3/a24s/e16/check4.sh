#!/bin/bash
# check4.sh NAME CORE (E16, pod agent 24): E14's local targets on the held build runs/NAME, as agent 23's e14/check_site.sh
# reads them (copied steps, outputs in e16/out): +3V3_RF's main piece and the DCLK nets' pieces (e12/netpieces_all.py,
# read only), the detector nets (e14/dclk.py, read only), and the planned vias E14 names (the U1405 and U104 paddle vias,
# DCLK_T's planned via), for the held build and the base ff206d00.  Output out/check4_NAME.txt.
E=$(cd "$(dirname "$0")" && pwd); n=$1; c=${2:-24}; E12=$E/../e12; E14=$E/../e14; cd $E || exit 2
K="nice -n 19 taskset -c $c env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
B=$E/runs/$n/DroneChirp-ECP5.kicad_pcb; P=$E/../e13i/runs/plan/DroneChirp-ECP5.kicad_pcb
{
echo "## check4 $n: board $(md5sum < $B | cut -c1-12), base ff206d00 $(md5sum < $P | cut -c1-12)"
$K $E12/netpieces_all.py $B out/np_$n.json 2>&1 | grep -v "$F"; x=$?
[ -s out/np_base.json ] || $K $E12/netpieces_all.py $P out/np_base.json 2>&1 | grep -v "$F"
echo "## E14 targets (+3V3_RF pieces; DCLK nets)"
$S - out/np_$n.json out/np_base.json <<'PY'
import json, sys
V, A = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
want = ["U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14", "C1438.1", "R1432.1", "C134.1", "C133.1", "U104.5"]
for tag, D in (("held", V), ("base", A)):
    pcs = D.get("+3V3_RF", {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    print("  +3V3_RF %-4s pieces %d; in the main piece: %s" % (tag, len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
    print("     others: %s" % " | ".join(" ".join(p) for p in pcs if p is not main))
    for net in ("DCLK_T", "DCLK_IN", "DCLK_DECL", "DCLK_CRMS", "DCLK_VINM", "DCLK_DECLR", "DET_CLK"):
        print("     %-10s %s" % (net, " | ".join(" ".join(p) for p in D.get(net, {"pieces": [["(whole or absent)"]]})["pieces"])))
PY
echo "## detector nets (e14/dclk.py), held"; $K $E14/dclk.py $B 2>&1 | grep -v "$F"
echo "## detector nets (e14/dclk.py), base"; $K $E14/dclk.py $P 2>&1 | grep -v "$F"
echo "## E14's planned vias (U1405 paddle (76.50, 163.15) GND, U104 paddle (80.00, 162.80) GND, DCLK_T (75.50, 165.40))"
for b in $B $P; do
  echo "  $(basename $(dirname $b)):"
  $S - $b <<'PY'
import re, sys
want = [((76.50, 163.15), "GND"), ((80.00, 162.80), "GND"), ((75.50, 165.40), "DCLK_T")]
cur, out = None, []
for l in open(sys.argv[1], encoding="utf-8"):
    if l.startswith("\t(") and not l.startswith("\t\t"):
        if cur: out.append("".join(cur))
        cur = [l]
    elif cur is not None: cur.append(l)
if cur: out.append("".join(cur))
vias = []
for b in out:
    if b.startswith("\t(via"):
        m = re.search(r'\(at ([-0-9.]+) ([-0-9.]+)\)', b); s = re.search(r'\(size ([0-9.]+)\)', b); d = re.search(r'\(drill ([0-9.]+)\)', b)
        n = re.search(r'\(net "([^"]*)"\)', b)
        vias.append((float(m.group(1)), float(m.group(2)), s.group(1) if s else "?", d.group(1) if d else "?", n.group(1).split("/")[-1] if n else "?"))
for (x, y), net in want:
    hit = [v for v in vias if abs(v[0] - x) < 0.051 and abs(v[1] - y) < 0.051]
    print("    %-7s (%.2f, %.2f): %s" % (net, x, y, ", ".join("%s %s/%s at (%.2f, %.2f)" % (v[4], v[2], v[3], v[0], v[1]) for v in hit) or "NONE"))
PY
done
echo "## log lines (U1405 fan-out, EP VIAS, local DCLK nets)"
grep -n "U1405:\|U1405 \|EP VIAS\|local net DCLK\|IN4 JUMPER RF-A\|spine RF-A\|RAIL PLAN LEFT +3V3_RF\|IN4 PLAN" runs/$n/log.txt | cut -c1-220 | head -30
} > out/check4_$n.txt 2>&1
echo "check4 $n done: out/check4_$n.txt"
