#!/bin/bash
# check_ept.sh NAME (E12, agent 23f): a batch variant's plan (runs/NAME) judged by the ruling's (a)-(c) against the
# control a0b7a6d7 (e9c allc; its drc.json e11/boards/base) and against d1 (c90da9e8), plus the ep_ties pins' state.
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e12; n=${1:?}; cd $E || exit 1
K="nice -n 19 taskset -c 24 env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
S="env -u PYTHONHOME -u PYTHONPATH python3"
F='^swig\|Debug\|assert\|webkit\|^ln:'
B=runs/$n/DroneChirp-ECP5.kicad_pcb; CTL=../e9c/runs/allc/DroneChirp-ECP5.kicad_pcb
echo "## $n pcb $(md5sum < $B | cut -c1-12); gate: $(tail -2 out/pc_$n.txt | head -1 | cut -c1-120)"
echo "## (b) gate items vs control"; $S gatediff.py ../e11/boards/base/drc.json boards/$n/drc.json
echo "## (b) gate items vs d1"; $S gatediff.py boards/d1/drc.json boards/$n/drc.json
$K netpieces_all.py $B out/np_$n.json 2>&1 | grep -v "$F"
echo "## (c) pieces vs control"; $S npdiff.py out/np_ctl.json out/np_$n.json
echo "## (c) pieces vs d1"; $S npdiff.py out/np_d1.json out/np_$n.json
BX="71.9,158.1,81.9,168.1 63.3,184.1,73.3,194.1 96.2,204.6,106.2,214.6"
TX="65,215.5,75,225.5 55.5,213.5,65.5,223.5 89.4,109,99.4,119 97.1,109,107.1,119 63.25,180.75,73.25,190.75 72,155.75,82,165.75"
echo "## (a) ripple vs control, boxes R121/R1428/U303 + the six tie chips"; $K ripple_box.py $CTL $B $BX $TX 2>&1 | grep -v "$F"
echo "## (a) ripple vs d1, the six tie chips' boxes"; $K ripple_box.py runs/d1/DroneChirp-ECP5.kicad_pcb $B $TX 2>&1 | grep -v "$F"
echo "## ep_ties pins"; grep -n "paddle ties left" runs/$n/log.txt | cut -c1-200; $K eptie3.py $B 2>&1 | grep -v "$F"
