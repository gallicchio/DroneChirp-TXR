#!/bin/bash
# j1_trial.sh NAME HW DOG_PINS "PLAN_ORDER" "RAILS_ORDER" [VAR=VALUE ...] -- (Pod layout agent 16, 2026-12-08) one trial
# of a J1 pin assignment on the J1 plan: placement 9c (U401/U902 and their passives off the field above J1's lower
# row), +5V_SZG's In2 run under J1, TX1 kept off In3 south of the lower row (build/rc3/gen_a16's lanes), a dogbone for
# each pin in DOG_PINS, every J1 S net's old planned row (and VIO's and F9P_PPS_IN's, whose pads moved) left out and
# routed again as a trial: PLAN_ORDER at the plan point, RAILS_ORDER after the rails, each kept for the next and dumped
# to build/rc3/runs/NAME/NAME_rows.json.  HW: a netlist set (tools/rc3/j1_permute.py's for a candidate).  Background,
# nice 15 (tools/rc3/launch.sh); its process group in build/rc3/runs/NAME/run.pid.
set -e
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
N=$1; HW=$2; DOG=$3; PLAN=$4; RAILS=$5; shift 5
SKIP=S_TX_EN,S_F9PA_SCL,S_F9PA_SDA,S_F9PB_SDA,S_PPS,S_FC_RTS,S_F9PB_SCL,S_GNSS_EN,S_REF_MON,S_RX_SEL,S_TRIG,VIO,F9P_PPS_IN
GEN=${J1_GEN:-build/rc3/gen_a16}
cp -p gen/*.py $GEN/          # the code is the main tree's; the copy keeps its own tables (rc3_lanes.json, rc3_slow.json)
bash tools/rc3/launch.sh $N HW=$HW PLACEMENT=${J1_PLACEMENT:-tools/rc3/placement_rc3_9c.json} GEN=$GEN SEED=1 \
    DRONECHIRP_REV=rc3 DRONECHIRP_SZG_UNDER_J1=1 DRONECHIRP_J1_DOG_PINS=$DOG DRONECHIRP_SLOW_SKIP=$SKIP \
    DRONECHIRP_TRIAL_PLAN=$PLAN DRONECHIRP_TRIAL=$RAILS DRONECHIRP_TRIAL_AFTER_RAILS=1 \
    DRONECHIRP_TRIAL_KEEP=$PLAN,$RAILS DRONECHIRP_TRIAL_INNER=${J1_INNER:-S_GNSS_EN,S_ALERT_N} \
    DRONECHIRP_TRIAL_NOEDGE=${J1_NOEDGE:-S_GNSS_EN,S_ALERT_N,S_TRIG,S_REF_MON} DRONECHIRP_TRIAL_WHY=1 \
    DRONECHIRP_TRIAL_DUMP=$M/build/rc3/runs/$N/${N}_rows.json "$@" -- python3 gen/board.py
