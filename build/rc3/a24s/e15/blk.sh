#!/bin/bash
# blk.sh (E15b item (e), pod agent 24, 2026-12-19; the coordinator 11:0x): agent 23's e12/blockers.py (In2) and
# blockers_all.py (all layers), unchanged, run as `AppRun python3.11 blockers.py OLD_ROUTED PLAN NET...` with
# OLD_ROUTED = the batch's s4 board (e12/camp/build/campaign/e12/s4) and PLAN = p15c (the batch + draft b), plus e13p
# (the batch's own plan) as the control; one run per timing group.  nice 19, ionice -c3, core ${CORE:-25}.
A=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s; E=$A/e15; C=${CORE:-25}
REF=$A/e12/camp/build/campaign/e12/s4/DroneChirp-ECP5.kicad_pcb
K="nice -n 19 ionice -c3 taskset -c $C $HOME/.local/kicad10/AppDir/AppRun python3.11"
declare -A G
G[Q0]="Net-(U103-Q0) Net-(U201-CLK) Net-(U103-Q0_N) Net-(U201-CLK_N)"
G[Q2]="Net-(U103-Q2) Net-(U301-CLK) Net-(U103-Q2_N) Net-(U301-CLK_N)"
G[LOOP0]="LOOP0_P LOOP0_N"
G[LOOP1]="LOOP1_P LOOP1_N"
G[SQ]="SQ_P SQ_N Net-(U102-OSCinP) Net-(U102-OSCinM)"
G[CLK_SM]="CLK_SM_P SM_CKB CLK_SM_N SM_CK"
G[INJ0]="FFQ_A INJ0_P G0_INJP G0_D FFQB_A INJ0_N G0_INJN G0_DB"
G[INJ1]="FFQ_B INJ1_P G1_INJP G1_D FFQB_B INJ1_N G1_INJN G1_DB"
mkdir -p $E/out/blk
echo "$(date '+%F %T') blk start (ref $(md5sum < $REF | cut -c1-8))" >> $E/logs/progress.txt
for plan in p15c:$E/runs/p15c e13p:$A/e12/runs/e13p; do
  nm=${plan%%:*}; P=${plan#*:}/DroneChirp-ECP5.kicad_pcb
  for g in Q0 Q2 LOOP0 LOOP1 SQ CLK_SM INJ0 INJ1; do
    for s in blockers blockers_all; do
      o=$E/out/blk/${nm}_${g}_${s}.txt
      $K $A/e12/$s.py $REF $P ${G[$g]} > $o 2>&1
      x=$?; echo "exit $x" >> $o
      echo "$(date '+%T') blk $nm $g $s exit $x" >> $E/logs/progress.txt
    done
  done
done
echo "$(date '+%F %T') blk done" >> $E/logs/progress.txt
