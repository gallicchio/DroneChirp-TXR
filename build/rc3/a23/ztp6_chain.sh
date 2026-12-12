#!/bin/bash
# (the coordinator, 2026-12-12) zt's plan test for gen_zt_tx6: gen_zt_tx5 with DET_CLK's and FF_NTC_A_N's rows taken
# whole from agent 23's g10.4 (DET_CLK west of the NTC caps).  The full flow on placement 9e, netlist 9m, stopped
# after the rails (as zt_tx1_p9e); then plan_gates, then pll_test against zt_tx1_p9e (+3V3_PLL 0.962 %, +3V3_RF 0.627 %)
cd ~/pcbs/DroneChirp-TXR
echo "ztp6_chain: launching ztp6 $(date +%H:%M:%S)"
bash tools/rc3/launch.sh ztp6 HW=build/rc3/frozen_hw_rc3_9m PLACEMENT=tools/rc3/placement_rc3_9e.json GEN=build/rc3/a23/gen_zt_tx6 SEED=1 \
    DRONECHIRP_REV=rc3 DRONECHIRP_STOP_AFTER_RAILS=$PWD/build/rc3/runs/ztp6/rails.kicad_pcb -- python3 gen/board.py
echo "ztp6: plan $(md5sum < build/rc3/runs/ztp6/gen/rc3_slow.json | cut -c1-12) (GEN=build/rc3/a23/gen_zt_tx6); placement $(md5sum < tools/rc3/placement_rc3_9e.json | cut -c1-12)" >> build/rc3/runs/ztp6/INPUTS.txt
P=$(cat build/rc3/runs/ztp6/run.pid); echo "ztp6 PGID $P"
while ps -o pid= -g $P >/dev/null 2>&1; do sleep 30; done
echo "ztp6 ended $(date +%H:%M:%S): $(tail -1 build/rc3/runs/ztp6/run.log | cut -c1-150)"
bash tools/rc3/plan_gates.sh ztp6 tools/rc3/placement_rc3_9e.json > build/rc3/a23/plan_gates_ztp6.log 2>&1
bash build/rc3/a23/pll_test_9e.sh pllt_ztp6 build/rc3/planned/ztp6/DroneChirp-TXR.kicad_pcb > build/rc3/a23/pll_test_ztp6.log 2>&1
echo "ztp6_chain done $(date +%H:%M)"
