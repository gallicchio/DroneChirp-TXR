#!/bin/bash
# det.sh (E17 design, agent 23f): blkdetail.py per timing group: E11 s4's paths on e13p's plan; and CLK_SM / INJ1 on the batch's
# s4 paths with p15c (E15b's (e) case).  core 25, nice 19; reads only.
A=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s; O=$A/e14/e17/out
E11=$A/e11/camp/build/campaign/e11/s4/DroneChirp-ECP5.kicad_pcb; S4=$A/e12/camp/build/campaign/e12/s4/DroneChirp-ECP5.kicad_pcb
P=$A/e12/runs/e13p/DroneChirp-ECP5.kicad_pcb; P15=$A/e15/runs/p15c/DroneChirp-ECP5.kicad_pcb
K="nice -n 19 ionice -c3 taskset -c 25 env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
F='^swig\|Debug\|assert\|webkit\|^ln:'
declare -A G
G[Q2]="Net-(U103-Q2) Net-(U301-CLK) Net-(U103-Q2_N) Net-(U301-CLK_N)"
G[LOOP1]="LOOP1_P LOOP1_N"
G[SQ]="SQ_P SQ_N Net-(U102-OSCinP) Net-(U102-OSCinM)"
G[CLK_SM]="CLK_SM_P SM_CKB CLK_SM_N SM_CK"
G[INJ1]="FFQ_B INJ1_P G1_INJP G1_D FFQB_B INJ1_N G1_INJN G1_DB"
for g in Q2 LOOP1 SQ INJ1; do $K $O/../blkdetail.py $E11 $P ${G[$g]} 2>&1 | grep -v "$F" > $O/det_e11_e13p_$g.txt; done
for g in CLK_SM INJ1; do $K $O/../blkdetail.py $S4 $P15 ${G[$g]} 2>&1 | grep -v "$F" > $O/det_s4_p15c_$g.txt; done
echo done > $O/det.done
