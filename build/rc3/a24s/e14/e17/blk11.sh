#!/bin/bash
# blk11.sh (E17 design, agent 23f, 2026-12-19): e12/blockers_all.py with OLD_ROUTED = E11 s4 (the E11-style paths) and
# PLAN = e13p (the batch's plan), one run per timing group; core 25, nice 19.  Reads only.
A=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s; O=$A/e14/e17/out
REF=$A/e11/camp/build/campaign/e11/s4/DroneChirp-ECP5.kicad_pcb; P=$A/e12/runs/e13p/DroneChirp-ECP5.kicad_pcb
K="nice -n 19 ionice -c3 taskset -c 25 env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
declare -A G
G[Q2]="Net-(U103-Q2) Net-(U301-CLK) Net-(U103-Q2_N) Net-(U301-CLK_N)"
G[LOOP1]="LOOP1_P LOOP1_N"
G[SQ]="SQ_P SQ_N Net-(U102-OSCinP) Net-(U102-OSCinM)"
G[CLK_SM]="CLK_SM_P SM_CKB CLK_SM_N SM_CK"
G[INJ1]="FFQ_B INJ1_P G1_INJP G1_D FFQB_B INJ1_N G1_INJN G1_DB"
for g in Q2 LOOP1 SQ CLK_SM INJ1; do
  $K $A/e12/blockers_all.py $REF $P ${G[$g]} 2>&1 | grep -v '^swig\|Debug\|assert\|webkit\|^ln:' > $O/e11s4_e13p_$g.txt
done
echo done > $O/blk11.done
