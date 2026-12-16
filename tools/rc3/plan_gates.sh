#!/bin/bash
# plan_gates.sh TAG PLACEMENT -- (Pod layout agent 16, 2026-12-08) the planned-board gates on a plan test run
# build/rc3/runs/TAG (a build stopped by DRONECHIRP_STOP_AFTER_RAILS=.../rails.kicad_pcb): the board filled with the
# run's own rules (tools/rc3/fill_planned.sh -> build/rc3/planned/TAG), then tools/rc3/gates_planned.sh (DC with the
# fault check, PDN, jitter, the ground cavities, checks.py, JLC's rules, DRC), the pass devices' junction gate
# (tools/podfix/heater_tj.sh), the thermal gate (tools/podfix/thermal_gate.sh) and the sealed-pad gate
# (tools/rc3/sealed_gate.sh), the zone-piece gate (tools/rc3/zone_pieces.py) and the KiCad rail gate
# (tools/rc3/kicad_rails.py), each into build/rc3/gates/*_TAG*.
# Niced; as agent 15's pb1_gates.sh / pb2_gates.sh did by hand.
# (helper to Pod layout agent 20, 2026-12-09) Each step's exit code and outputs are read (tools/rc3/gate_lib.sh): a fill
# that writes no board stops here; gates_planned.sh's own tool errors (its exit 2) and heater_tj.sh's and
# thermal_gate.sh's (no verdict line, no output, an exit that disagrees with the verdict) are "ERROR gate: reason" lines.
# Prints the table (build/rc3/gates/plan_TAG_table.txt) and exits 0 (all pass), 1 (a gate FAIL) or 2 (a tool error).
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
T=$1; P=$2
R=build/rc3/runs/$T; D=build/rc3/planned/$T; G=build/rc3/gates
[ -f $R/rails.kicad_pcb ] || { echo "plan_gates: no $R/rails.kicad_pcb"; exit 2; }
[ -f "$P" ] || { echo "plan_gates: no placement $P"; exit 2; }
. tools/rc3/gate_lib.sh
gl_init "$G/plan_$T"
B=$D/DroneChirp-TXR.kicad_pcb
rm -f $B
nice -n 15 bash tools/rc3/fill_planned.sh $R $R/rails.kicad_pcb $D > $G/fill_$T.txt 2>&1; rc=$?
tail -1 $G/fill_$T.txt
if why=$(gl_err fill $rc "0" $G/fill_$T.txt "^fill_planned: [0-9]+ zones filled" $B); then
  gl_rec fill $rc ERROR "$why"; gl_end "plan_gates.sh $T"; echo "plan_gates $T stopped: no filled board"; exit 2
fi
gl_rec fill $rc info "$(grep -E '^fill_planned: [0-9]+ zones' $G/fill_$T.txt | sed 's/ ->.*//')"
# (pod agent 24, 2026-12-15; the coordinator) every netlist-reading gate below reads the run's own netlist (fill_planned.sh
# copies it beside the planned board), not hardware/'s: checks.py and rules_check find it beside the board already;
# sim/thermal.py (heater_tj, thermal: gen/placement.load_netlist -> gen/board_info.NETLIST) and sim/power_paths.py (jitter)
# read DRONECHIRP_NETLIST
[ -f $D/checks/netlist.net ] || { gl_rec netlist 2 ERROR "no $D/checks/netlist.net"; gl_end "plan_gates.sh $T"; exit 2; }
export DRONECHIRP_NETLIST=$M/$D/checks/netlist.net
gl_rec netlist 0 info "$(md5sum < $DRONECHIRP_NETLIST | cut -c1-12) ($D/checks/netlist.net)"
nice -n 15 bash tools/rc3/gates_planned.sh $B $T > $G/planned_$T.txt 2>&1; rc=$?
case $rc in
  0|1) gl_rec gates_planned $rc "$(gl_pf $rc)" "$(grep -E '^== gates_planned.sh ' $G/planned_$T.txt | cut -c1-150)";;
  *) gl_rec gates_planned $rc ERROR "$(grep -E '^ERROR ' $G/planned_$T.txt | paste -sd';' - | cut -c1-190)";;
esac
rm -rf $G/tj_$T
DRONECHIRP_REV=rc3 nice -n 15 bash tools/podfix/heater_tj.sh $B $G/tj_$T "" $P > $G/tj_$T.txt 2>&1; rc=$?
gl_heater heater_tj $rc $G/tj_$T.txt $G/tj_$T
rm -rf $G/therm_$T
DRONECHIRP_REV=rc3 nice -n 15 bash tools/podfix/thermal_gate.sh $B $G/therm_$T "" $P > $G/therm_$T.txt 2>&1; rc=$?
gl_thermal thermal $rc $G/therm_$T
# (agent 23, 2026-12-12; the coordinator) the sealed-pad gate: tools/rc3/sealed_gate.sh (strict model) on the run's own
# rails.kicad_pcb and plan; FAIL on any pad the plan walls in (sealed_pads.py: no way out to the net's other copper nor
# 3 mm clear of the pad), ERROR on a tool error.  From g10.7 on every plan passes it with 0 sealed pads.
nice -n 15 bash ${SEALED_GATE:-tools/rc3/sealed_gate.sh} $T > $G/sealed_gate_$T.txt 2>&1; rc=$?
case $rc in
  0|1) gl_rec sealed $rc "$(gl_pf $rc)" "$(grep -E '^sealed_gate ' $G/sealed_gate_$T.txt | sed 's/ -> .*//' | cut -c1-150)";;
  *) gl_rec sealed $rc ERROR "$(tail -1 $G/sealed_gate_$T.txt | cut -c1-150)";;
esac
# (pod agent 24, 2026-12-13; the coordinator) the zone-piece gate: tools/rc3/zone_pieces.py on the filled board (refilled with
# the project rules beside it): FAIL where a supply pour's filled pieces leave a pad or via of its net no way to the rest of
# the net but "through" another piece of the same zone (GetConnectedItems' blind spot), ERROR on a tool error
nice -n 15 python3 tools/rc3/zone_pieces.py $B --json $G/zone_pieces_$T.json > $G/zone_pieces_$T.txt 2>&1; rc=$?
case $rc in
  0|1) gl_rec zone_pieces $rc "$(gl_pf $rc)" "$(tail -1 $G/zone_pieces_$T.txt | cut -c1-150)";;
  *) gl_rec zone_pieces $rc ERROR "$(tail -1 $G/zone_pieces_$T.txt | cut -c1-150)";;
esac
# (pod agent 24, 2026-12-13; the coordinator's ruling on the +2V5_CML item) the KiCad rail gate: tools/rc3/kicad_rails.py on
# the filled board (the run's own rules beside it, no refill): kicad-cli's DRC unconnected items on the rail nets ("+*",
# ISNS_*, the heater nets).  The router, zone_pieces and laycheck join copper by geometry, KiCad by anchors: a router join
# that grazes a planned row is whole to them and open to KiCad and the finish (nr4b: C738.1's via on +2V5_CML's In2 row).
nice -n 15 python3 tools/rc3/kicad_rails.py $B --json $G/kicad_rails_$T.json > $G/kicad_rails_$T.txt 2>&1; rc=$?
case $rc in
  0|1) gl_rec kicad_rails $rc "$(gl_pf $rc)" "$(tail -1 $G/kicad_rails_$T.txt | cut -c1-150)";;
  *) gl_rec kicad_rails $rc ERROR "$(tail -1 $G/kicad_rails_$T.txt | cut -c1-150)";;
esac
gl_end "plan_gates.sh $T"; rc=$?
echo "plan_gates $T done (exit $rc: 0 all pass, 1 a gate FAIL, 2 a tool error; build/rc3/gates/planned_$T.txt for its table)"
exit $rc
