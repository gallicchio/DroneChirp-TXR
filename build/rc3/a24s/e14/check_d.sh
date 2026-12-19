#!/bin/bash
# check_d.sh NAME (E14 draft, agent 23f; check_site.sh plus epv.py's local items: paddle vias, DCLK_T's planned via,
# U1405.5's VPOS via, vias in pads): the site plan e14/runs/NAME judged against the batch plan e13p (1f3b8493): (b) gate
# under the moved-not-new rule (e12/gatemove.py), (c) nets newly in pieces (netpieces_all + npdiff), (a) ripple in and
# out of the site box, E14's targets, the detector nets (dclk.py), four.py (e12/measure_seed.sh, core 24), and (e) the
# plan copper of other nets on the batch's s4 routed paths of the timing nets (blockers_all.py), NAME against e13p.
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e14; E12=$E/../e12; n=$1; cd $E || exit 1
K="nice -n 19 taskset -c 24 env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
B=$E/runs/$n/DroneChirp-ECP5.kicad_pcb; P=$E12/runs/e13p/DroneChirp-ECP5.kicad_pcb; S4=$E12/camp/build/campaign/e12/s4/DroneChirp-ECP5.kicad_pcb
echo "## $n pcb $(md5sum < $B | cut -c1-12) (base e13p $(md5sum < $P | cut -c1-12)); $(grep "gate $n" progress.txt | tail -1 | cut -c21-160)"
grep -n "IN4 PLAN\|POURS DROPPED\|PLANNED COPPER REFUSED\|IN4 JUMPER RF-A\|spine RF-A\|RAIL PLAN LEFT +3V3_RF\|STAMP +3V3_RF.*U1405\|STAMP +3V3_RF.*C1437\|U1405:\|U1405 \|local net DCLK\|DCLK" runs/$n/log.txt | cut -c1-220 | head -40
BX="72.0,155.75,82.0,165.75 71.5,158.15,81.5,168.15 77.1,160.9,87.1,170.9 71.1,152.4,81.1,162.4"   # (the change's 10 mm boxes: U1405 old / new site, C134 new, RF-A-3)
echo "## (b) vs e13p (moved-not-new + displaced outside the boxes)"; $S $E12/gatemove.py $E12/boards/e13p/drc.json boards/$n/drc.json $BX
$K $E12/netpieces_all.py $B out/np_$n.json 2>&1 | grep -v "$F"
echo "## (c) pieces vs e13p"; $S $E12/npdiff.py $E12/out/np_e13p.json out/np_$n.json
echo "## (a) ripple vs e13p; box: the site 71.9,158.1,83.5,168.5"; $K $E12/ripple_box.py $P $B 71.9,158.1,83.5,168.5 2>&1 | grep -v "$F"
echo "## E14 targets (+3V3_RF pieces, from np_$n.json and np_e13p.json)"
$S - out/np_$n.json $E12/out/np_e13p.json <<'PY'
import json, sys
V, A = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
want = ["U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14", "C1438.1", "R1432.1", "C134.1", "C133.1", "U104.5"]
for tag, D in (("site", V), ("e13p", A)):
    pcs = D.get("+3V3_RF", {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    print("  +3V3_RF %-4s pieces %d; in the main piece: %s" % (tag, len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
    print("     others: %s" % " | ".join(" ".join(p) for p in pcs if p is not main))
    for net in ("DCLK_T", "DCLK_IN", "DCLK_DECL", "DCLK_CRMS", "DCLK_VINM", "DCLK_DECLR", "DET_CLK"):
        print("     %-10s %s" % (net, " | ".join(" ".join(p) for p in D.get(net, {"pieces": [["(whole or absent)"]]})["pieces"])))
PY
echo "## local items (epv.py), site"; $K $E/epv.py $B 2>&1 | grep -v "$F"
grep -n "EP VIAS SHORT U1405\|EP VIAS SHORT U104:" runs/$n/log.txt || echo "  (no EP VIAS SHORT line for U1405 or U104)"
echo "## detector nets, site"; $K $E/dclk.py $B 2>&1 | grep -v "$F"
echo "## detector nets, e13p"; $K $E/dclk.py $P 2>&1 | grep -v "$F"
TN="Net-(U103-Q0) Net-(U103-Q0_N) Net-(U103-Q2) Net-(U103-Q2_N) LOOP0_P LOOP0_N LOOP1_P LOOP1_N LOOP0_T_P LOOP0_T_N LOOP1_T_P LOOP1_T_N SQ_P SQ_N CLK_SM_P CLK_SM_N INJ0_P INJ0_N INJ1_P INJ1_N G0_INJP G0_INJN G1_INJP G1_INJN"
echo "## (e) blockers_all on camp s4's timing paths: site"; $K $E12/blockers_all.py $S4 $B $TN 2>&1 | grep -v "$F" > out/blk_$n.txt; cat out/blk_$n.txt
echo "## (e) blockers_all on camp s4's timing paths: e13p"; $K $E12/blockers_all.py $S4 $P $TN 2>&1 | grep -v "$F" > out/blk_e13p.txt; cat out/blk_e13p.txt
echo "## (e) lines only the site has:"; diff <(sort out/blk_e13p.txt) <(sort out/blk_$n.txt) | grep '^>' || echo "  (none)"
echo "## four.py (e12/measure_seed.sh $n, core 24)"; (cd $E12 && FG_SLICE=24 bash measure_seed.sh $n $E/runs/$n - ); cat $E12/m/$n/rc.txt; head -30 $E12/m/$n/four.txt
