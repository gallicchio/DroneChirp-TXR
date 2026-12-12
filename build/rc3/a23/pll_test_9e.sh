#!/bin/bash
# pll_test.sh TAG BOARD -- (agent 23) finish.sh's pll step alone on BOARD (a filled planned board), then extract + dc.py:
# +3V3_PLL's copper drop after the widening, as the coordinator's pll_test on pb17 (2.369 -> 1.282 %)
cd ~/pcbs/DroneChirp-TXR
T=$1; B0=$2
FINISH_LINE=9e bash tools/rc3/finish.sh $T $B0 pll > build/rc3/a23/${T}_finish.log 2>&1
B=build/rc3/finish/$T/1_pll/DroneChirp-TXR.kicad_pcb
[ -f $B ] || { echo "pll_test: no widened board"; tail -3 build/rc3/a23/${T}_finish.log; exit 2; }
tail -2 build/rc3/finish/$T/1_pll/log.txt | cut -c1-200
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; PY=${PI_PYTHON:-$HOME/.local/micromamba/envs/em/bin/python}
export DRONECHIRP_REV=rc3
$KP sim/pi/extract.py "$B" build/pi/pod_$T.json > build/pi/extract_pod_$T.log 2>&1
nice -n 5 $PY sim/pi/dc.py --board pod --pcb-json build/pi/pod_$T.json --landing --tag $T --plots build/rc3/a23/plots > build/pi/dc_pod_$T.log 2>&1
grep -E "^\+3V3_PLL|^\+2V5_CML|^\+3V3_RF" build/pi/dc_pod_$T.log | cut -c1-160
echo "pll_test done $(date +%H:%M)"
