#!/bin/bash
# gates_planned.sh BOARD TAG [SHEETDIR] -- (Pod layout agent 9, 2026-12-01; docs/RC3_PLAN.md D4 and section 5, step 3)
# The planned-board gates: the board as it stands once every rail is whole and before any signal is routed (a build
# stopped by DRONECHIRP_STOP_AFTER_RAILS).  The supplies must pass here, on copper nothing else has had to squeeze past:
#   - sim/pi through tools/podfix/pi_post.sh: DC drop with the fault check, PDN, jitter, the ground cavities
#     (build/pi/*_pod_rc3_TAG.log); the lines that decide are printed;
#   - tools/rc3/checks.py: the audit's measurable rules that a planned board can already show (decoupling distance,
#     exposed-pad vias, via-in-pad, power vias, jack spacing, pad to slot, fiducials, layer marks);
#   - KiCad's DRC through tools/podfix/parity.sh against SHEETDIR's sheets (default: the main tree's hardware/): the
#     clearance and short counts only (a planned board has unconnected items by design).
# The pass-device junction gate (tools/podfix/heater_tj.sh) and the thermal gate join this script once RC3's heater
# placement is in (Thermal agent T1's re-rank).  Run from anywhere; two threads.
# (helper to Pod layout agent 20, 2026-12-09) Each tool's exit code and outputs are read (tools/rc3/gate_lib.sh): a tool
# error (a traceback, an exit code the tool gives no verdict with, a missing or stale output) is an "ERROR gate: reason"
# line, and the script ends with the table (build/rc3/gates/planned_TAG_table.txt) and exits 0 (all pass), 1 (a gate
# FAIL) or 2 (a tool error).  checks.py runs with --report and rules_check without --gate, so both exit 0 whatever they
# find (any other exit is an error); their verdicts are read from their summary lines.  Each tool's whole output is kept
# in build/rc3/gates/{pi,checks,jlc,drc}_TAG.txt.
set -u
B=$(readlink -f "$1"); T=$2; SD=${3:-}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
G=$M/build/rc3/gates; mkdir -p $G
. tools/rc3/gate_lib.sh
gl_init "$G/planned_$T"
[ -f "$B" ] || { gl_rec board - ERROR "no board $1"; gl_end "gates_planned.sh $T"; exit 2; }
echo "== sim/pi (build/pi/*_pod_rc3_$T.log)"
gl_pi_clean build/pi rc3_$T
DRONECHIRP_REV=rc3 bash tools/podfix/pi_post.sh "$B" rc3_$T > $G/pi_$T.txt 2>&1; rc=$?   # RC3's load table (sim/pi/cases_pod.py)
[ $rc = 0 ] && grep -q "^pi_post: .* done" $G/pi_$T.txt || gl_rec pi_post $rc ERROR "$(tail -1 $G/pi_$T.txt | cut -c1-150)"
grep -E "^\+|^[A-Z0-9+_]+ \(limit|RAIL|FAIL|not connected|in pieces" build/pi/dc_pod_rc3_$T.log | cut -c1-230
grep -iE "FAIL|PASS|worst" build/pi/pdn_pod_rc3_$T.log | tail -8 | cut -c1-200
grep -iE "flag|FAIL|PASS" build/pi/cavity_pod_rc3_$T.log | tail -4 | cut -c1-200
gl_pi build/pi rc3_$T
if [ -f tools/rc3/checks.py ]; then
  echo "== tools/rc3/checks.py"
  rm -f $G/checks_$T.json $G/checks_$T.txt
  DRONECHIRP_REV=rc3 python3 tools/rc3/checks.py "$B" --report --json $G/checks_$T.json > $G/checks_$T.txt 2>&1; rc=$?
  grep -E "^(PASS|FAIL|info)" $G/checks_$T.txt | cut -c1-200
  if why=$(gl_err checks $rc "0" $G/checks_$T.txt "^checks.py: [0-9]+ rules, [0-9]+ FAIL" $G/checks_$T.json); then gl_rec checks $rc ERROR "$why"
  else n=$(gl_first 's/^checks.py: [0-9]+ rules, ([0-9]+) FAIL.*/\1/p' $G/checks_$T.txt)
    gl_rec checks $rc "$(gl_pf "$n")" "$(grep -E '^checks.py: [0-9]+ rules' $G/checks_$T.txt) (--report)"; fi
fi
echo "== JLCPCB's multilayer guide (tools/rules_check.py, shared with the ECP5: ECP5 layout agent 12's rules)"
NL=$(dirname "$B")/checks/netlist.net; [ -f "$NL" ] || NL=$M/hardware/checks/netlist.net
ROWS=spacing_3w,acid_trap,stitch,in5_split,drill_ar
rm -f $G/jlc_$T.json $G/jlc_$T.txt
python3 tools/rules_check.py "$B" --name DroneChirp-TXR --netlist "$NL" --only $ROWS \
    --json $G/jlc_$T.json --cache $M/build/rc3/gates/rc_cache > $G/jlc_$T.txt 2>&1; rc=$?
grep -E "^[a-z_0-9]+ +(PASS|FAIL|info)" $G/jlc_$T.txt | cut -c1-200
if why=$(gl_err jlc $rc "0" $G/jlc_$T.txt "^rules_check: [0-9]+ gated rule" $G/jlc_$T.json); then gl_rec jlc $rc ERROR "$why"
else
  for r in ${ROWS//,/ }; do
    grep -qE "^$r +(PASS|FAIL|note) " $G/jlc_$T.txt || gl_rec jlc.$r $rc ERROR "no row: $(grep -m1 -E "^$r " $G/jlc_$T.txt | cut -c1-120)"
  done
  n=$(gl_first 's/^rules_check: ([0-9]+) gated rule.*/\1/p' $G/jlc_$T.txt); gl_rec jlc $rc "$(gl_pf "$n")" "$n gated rule(s) failing of $ROWS"
fi
echo "== DRC (clearance, shorts; unconnected items are expected on a planned board)"
P=$M/build/podfix/parity_rc3_$T; rm -f $P/drc.json
bash tools/podfix/parity.sh "$B" rc3_$T $SD > $G/drc_$T.txt 2>&1; rc=$?
grep -v "unconnected nets" $G/drc_$T.txt | tail -8 | cut -c1-200
if why=$(gl_err drc $rc "0" $G/drc_$T.txt "^DRC: [0-9]+ items" $P/drc.json); then gl_rec drc $rc ERROR "$why"
else n=$(python3 -c "import json, sys; print(sum(1 for v in json.load(open(sys.argv[1])).get('violations', [])
                                                   if v.get('type') in ('clearance', 'hole_clearance', 'shorting_items', 'tracks_crossing')))" $P/drc.json)
  gl_rec drc $rc "$(gl_pf "$n")" "$n clearance and short items; $(grep -E '^DRC: ' $G/drc_$T.txt)"; fi
gl_end "gates_planned.sh $T"
