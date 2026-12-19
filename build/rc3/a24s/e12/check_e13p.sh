#!/bin/bash
# check_e13p.sh (E13, agent 23f): the batch plan runs/e13p judged by the ruling's (a)-(c) against the control a0b7a6d7
# (b with the coordinator's moved-not-new refinement: gatemove.py) and against ept, plus four.py and E13's targets.
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e12; n=e13p; cd $E || exit 1
K="nice -n 19 taskset -c 27 env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
B=runs/$n/DroneChirp-ECP5.kicad_pcb; CTL=../e9c/runs/allc/DroneChirp-ECP5.kicad_pcb
echo "## $n pcb $(md5sum < $B | cut -c1-12); $(grep "gate $n" progress.txt | tail -1 | cut -c21-160)"
grep -n "IN4 PLAN\|POURS DROPPED\|PLANNED COPPER REFUSED" runs/$n/log.txt | cut -c1-200 | head -8
echo "## (b) vs control (moved-not-new)"; $S gatemove.py ../e11/boards/base/drc.json boards/$n/drc.json
echo "## (b) vs ept (moved-not-new)"; $S gatemove.py boards/ept/drc.json boards/$n/drc.json
$K netpieces_all.py $B out/np_$n.json 2>&1 | grep -v "$F"
echo "## (c) pieces vs control"; $S npdiff.py out/np_ctl.json out/np_$n.json
echo "## (c) pieces vs ept"; $S npdiff.py out/np_ept.json out/np_$n.json
BX="71.9,158.1,81.9,168.1 63.3,184.1,73.3,194.1 96.2,204.6,106.2,214.6"
TX="65,215.5,75,225.5 55.5,213.5,65.5,223.5 89.4,109,99.4,119 97.1,109,107.1,119 63.25,180.75,73.25,190.75 72,155.75,82,165.75"
XX="36.3,154.2,48.0,165.6 71.07,190.92,81.07,200.92 76.4,197.45,86.4,207.45"
echo "## (a) ripple vs control; boxes: R121/R1428/U303 + tie chips + E13 (R440/R442, C1476 old and new)"; $K ripple_box.py $CTL $B $BX $TX $XX 2>&1 | grep -v "$F"
echo "## (a) ripple vs ept; E13 boxes only"; $K ripple_box.py runs/ept/DroneChirp-ECP5.kicad_pcb $B $XX 2>&1 | grep -v "$F"
echo "## E13 targets and the batch's targets (pads of each net's pieces, from np_$n.json)"
$S - out/np_$n.json out/np_ept.json <<'PY'
import json, sys
V, A = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
for net, want in (("+3V3_RF", ["U1405.14", "U1404.14", "U303.14", "U1405.5", "C1437.1"]),
                  ("GND", ["R1430.2", "C732.2", "R121.2", "C132.1"]),
                  ("Net-(U412-AIN3)", None), ("PHY_RX_CTL", None), ("SM_VT", None), ("THERM_N", None), ("DET_A", None),
                  ("CML_SNS_A", None), ("+2V5_SMP", None)):
    for tag, D in (("e13p", V), ("ept", A)):
        pcs = D.get(net, {"pieces": []})["pieces"]
        main = max(pcs, key=len) if pcs else []
        if want is None:
            print("  %-16s %-5s pieces %d: %s" % (net, tag, len(pcs), " | ".join(" ".join(p[:5]) + (" +%d" % (len(p) - 5) if len(p) > 5 else "") for p in pcs)[:200]))
        else:
            print("  %-16s %-5s pieces %d; in the main piece: %s" % (net, tag, len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
PY
echo "## four.py (measure_seed.sh e13p, core 27)"; FG_SLICE=27 bash measure_seed.sh e13p runs/e13p - ; cat m/e13p/rc.txt; cat m/e13p/four.txt | head -30
