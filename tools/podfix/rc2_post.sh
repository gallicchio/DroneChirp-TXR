#!/bin/bash
# [POSTFIX=1] rc2_post.sh RUN [DIR] -- (Pod fix agent 6, 2026-11-27) RC2's post-pass on a rework run's board, end to end:
# the board copied with its .kicad_pro/.kicad_dru (DIR/src_RUN/; without them close4_apply's refill runs without the
# board's rules), or with POSTFIX=1 tools/podfix/postfix.py's output of it,
# its dump, J1.27's exact pocket exit (pocket_exit.py -> PRE --track), close4.sh with RC2's specs into DIR/c4_RUN/, then
# gates.sh (build/podfix/gates/gate_c4_RUN.txt), rv_classes.py, loop_eye.py against frz35 and bridge_copper.py
# (DIR/bridges_c4_RUN.json).  DIR defaults to build/podfix/rc2post.  Writes its PID to DIR/run.pid.
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); R=$1; D=${2:-$M/build/podfix/rc2post}
mkdir -p $D; D=$(readlink -f $D); echo $$ > $D/run.pid
cd $M
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; PY=~/.local/micromamba/envs/em/bin/python
H=build/podfix/runs/$R/hardware
echo "== $R md5 $(md5sum < $H/DroneChirp-TXR.kicad_pcb | cut -c1-12) ($(date +%H:%M))"
if [ -n "$POSTFIX" ]; then      # POSTFIX=1: tools/podfix/postfix.py first (stitch.ep_vias, join_return_vias, drcfix, fills),
    #                             as recipe step 5 made pol: on pw5d it puts CLK_S1_P's jog back to pol's 0.19 mm
    mkdir -p $D/src_$R && $KP tools/podfix/postfix.py $H/DroneChirp-TXR.kicad_pcb $D/src_$R/DroneChirp-TXR.kicad_pcb 2>&1 | grep -v "swig\|Debug" | tail -5
    echo "== postfix: md5 $(md5sum < $D/src_$R/DroneChirp-TXR.kicad_pcb | cut -c1-12) (gen/ $(cat gen/*.py | md5sum | cut -c1-12))"
else
    mkdir -p $D/src_$R && cp $H/DroneChirp-TXR.{kicad_pcb,kicad_pro,kicad_dru} $D/src_$R/
fi
$KP tools/podfix/close4_dump.py $D/src_$R/DroneChirp-TXR.kicad_pcb $D/src_$R/geom.json 2>&1 | grep -v "swig\|Debug"
PRE=$($PY tools/podfix/pocket_exit.py $D/src_$R/geom.json S_FC_CTS B.Cu 9.6 42.15:42.36 41.98:42.12 9.05:9.35 42.025,8.475 | tee /dev/stderr | sed -n 's/^PRE: //p')
# the order matters (pw5d): F9PB_SCL_C first (F9PB_PPS_IN soft, its re-lay may rip the neck's slow lines), then S_RX_SEL
# with F9PB_PPS_IN soft (its first leg crosses PPS_IN's re-laid line by R922), then S_FC_CTS
SPECS="F9PB_SCL_C@36,2,78,30~S_REF_MON,F9PB_PPS_IN#relaysoft=S_TRIG/SNS_SCL/SNS_SDA/S_F9PB_SCL/S_F9PB_SDA/F9PB_SDA_C/F9PB_READY/S_GNSS_EN/F9P_PPS_IN/S_PPS_F9P S_RX_SEL@28,3,47,26~F9PB_PPS_IN%32,21,2 S_FC_CTS@3,3,48,26"
echo "SPECS: $SPECS"; echo "PRE: $PRE"
bash tools/podfix/close4.sh $D/src_$R/DroneChirp-TXR.kicad_pcb $D/c4_$R "$SPECS" "$PRE"
B=$D/c4_$R/DroneChirp-TXR.kicad_pcb
bash tools/podfix/gates.sh $B c4_$R > build/podfix/gates/gate_c4_$R.txt 2>&1; cat build/podfix/gates/gate_c4_$R.txt
python3 tools/podfix/rv_classes.py $B build/podfix/gates/rv_c4_$R.txt > build/podfix/gates/rvc_c4_$R.txt 2>&1; grep -v "^    " build/podfix/gates/rvc_c4_$R.txt
$PY tools/podfix/loop_eye.py frz35 c4_$R 2>&1 | grep -v Deprec
$KP tools/podfix/bridge_copper.py $B $D/bridges_c4_$R.json 2>&1 | grep -v "swig\|Debug"
echo "== done ($(date +%H:%M)); md5 $(md5sum < $B | cut -c1-12)"
