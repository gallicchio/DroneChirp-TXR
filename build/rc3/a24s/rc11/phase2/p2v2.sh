#!/bin/bash
# p2v2.sh (pod agent 24, 2026-12-16 23:0x; the coordinator's (a)/(b) rule): three runs, 1 core each, through cores_ok:
#   a24s_p2v2    gen_p2 (mk_gen_p2v2.py), pt11.sh's env, stopped after the rails  -> boardcmp vs a23f_b507k's rails
#   a24s_p2v2fr  gen_p2, s514's env (runs/a24s_r10s514/run.sh), full route SEED=514 -> boardcmp vs a24s_r10s514's routed board
#   a24s_p2ctl   the release gen itself, s514's env, SEED=514 (control: is the full route repeatable?) -> the same boardcmp
cd ~/pcbs/DroneChirp-TXR; H=build/rc3/a24s/rc11/phase2; KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"
COMMON="DRONECHIRP_HEAT33_VIA=resite DRONECHIRP_VIA_NOSTACK=1 DRONECHIRP_TRACK_NOSTACK=1 DRONECHIRP_TIDY_DEDUP=1 DRONECHIRP_LANE_MID=1 DRONECHIRP_IN4_STRIP=1
 DRONECHIRP_P2V8_POWER=1 DRONECHIRP_FANOUT_SKIP=R435.1 DRONECHIRP_RAIL_TRIM=1 DRONECHIRP_HALO_GNSS=1 DRONECHIRP_IN2_KEEPOUT_SQP=1 DRONECHIRP_Q501D_TRIM=1 DRONECHIRP_LANE_PIN=1
 DRONECHIRP_C381_NONE=1 DRONECHIRP_TIDY_HARD=1 DRONECHIRP_REV=rc3 DRONECHIRP_R10_LINE=none DRONECHIRP_RV_KEEP_PLANNED=1 DRONECHIRP_TROM_HMAX=6.3
 DRONECHIRP_EARLY=SPI_SCK,DET_CLK DRONECHIRP_HALO=1 DRONECHIRP_HALO_SPAN=1 DRONECHIRP_ANALOG_OUTER=1 DRONECHIRP_HALO_TX=1 DRONECHIRP_HALO_POD=1
 DRONECHIRP_HALO_POD_NETS=S_TRIG,SNS_SCL,SNS_SDA,THERM_N"
for v in p2v2 p2v2fr p2ctl; do
  R=a24s_$v; G=$H/gen_p2; [ $v = p2ctl ] && G=build/rc3/runs/a23f_b507k/gen
  if [ $v = p2v2 ]; then X="SEED=1 DRONECHIRP_CAVITY_K=24 DRONECHIRP_STOP_AFTER_RAILS=$PWD/build/rc3/runs/$R/rails.kicad_pcb DRONECHIRP_BANDUMP=$PWD/build/rc3/runs/$R/bans.npz"
  else X="SEED=514 DRONECHIRP_NEGOTIATE=1 DRONECHIRP_SNAPSHOT=$PWD/build/rc3/runs/$R/first_pass.kicad_pcb"; fi
  for i in $(seq 1 240); do bash build/rc3/cores_ok.sh 1 > $H/cores_$v.txt 2>&1 && break; timeout 30 tail -f /dev/null; done
  nice -n 19 bash tools/rc3/launch.sh $R HW=build/rc3/frozen_hw_rc3_11 PLACEMENT=tools/rc3/placement_rc3_10f12.json GEN=$G $X $COMMON \
    -- python3 gen/board.py > $H/launch_$v.out 2>&1
  P=$(cat build/rc3/runs/$R/run.pid); renice -n 19 -g $P > /dev/null
  echo "$(date +%H:%M) $P $R RUNNING (Phase 2 (a)/(b) test: GEN $G; rc11/phase2/p2v2.sh)" >> build/rc3/a24s_pgids.txt
  timeout 30 tail -f /dev/null
done
for v in p2v2 p2v2fr p2ctl; do
  R=a24s_$v; P=$(cat build/rc3/runs/$R/run.pid)
  until ! kill -0 -- -$P 2>/dev/null; do timeout 30 tail -f /dev/null; done
  if [ $v = p2v2 ]; then A=build/rc3/runs/a23f_b507k/rails.kicad_pcb; B=build/rc3/runs/$R/rails.kicad_pcb
  else A=build/rc3/runs/a24s_r10s514/hardware/DroneChirp-TXR.kicad_pcb; B=build/rc3/runs/$R/hardware/DroneChirp-TXR.kicad_pcb; fi
  if [ -f $B ]; then
    nice -n 19 $KP build/rc3/a24s/rc11/cleanchain/boardcmp.py $A $B > $H/cmp_$v.txt 2>&1
    echo "$v boardcmp exit $?: $(grep -v "Debug:" $H/cmp_$v.txt | head -1 | cut -c1-200)" >> $H/p2v2.done
  else
    echo "$v: no board ($(tail -2 build/rc3/runs/$R/run.log 2>/dev/null | tr '\n' ' ' | cut -c1-200))" >> $H/p2v2.done
  fi
  echo "$(date +%H:%M) $v ended" >> $H/p2v2.done
done
echo "ALL $(date +%H:%M)" >> $H/p2v2.done
