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
set -u
B=$(readlink -f "$1"); T=$2; SD=${3:-}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
G=$M/build/rc3/gates; mkdir -p $G
echo "== sim/pi (build/pi/*_pod_rc3_$T.log)"
DRONECHIRP_REV=rc3 bash tools/podfix/pi_post.sh "$B" rc3_$T > $G/pi_$T.txt 2>&1    # RC3's load table (sim/pi/cases_pod.py)
grep -E "^\+|^[A-Z0-9+_]+ \(limit|RAIL|FAIL|not connected|in pieces" build/pi/dc_pod_rc3_$T.log | cut -c1-230
grep -iE "FAIL|PASS|worst" build/pi/pdn_pod_rc3_$T.log | tail -8 | cut -c1-200
grep -iE "flag|FAIL|PASS" build/pi/cavity_pod_rc3_$T.log | tail -4 | cut -c1-200
if [ -f tools/rc3/checks.py ]; then
  echo "== tools/rc3/checks.py"
  DRONECHIRP_REV=rc3 python3 tools/rc3/checks.py "$B" --report --json $G/checks_$T.json 2>&1 | grep -E "^(PASS|FAIL|info)" | cut -c1-200
fi
echo "== JLCPCB's multilayer guide (tools/rules_check.py, shared with the ECP5: ECP5 layout agent 12's rules)"
NL=$(dirname "$B")/checks/netlist.net; [ -f "$NL" ] || NL=$M/hardware/checks/netlist.net
python3 tools/rules_check.py "$B" --name DroneChirp-TXR --netlist "$NL" --only spacing_3w,acid_trap,stitch,in5_split,drill_ar \
    --json $G/jlc_$T.json --cache $M/build/rc3/gates/rc_cache 2>&1 | grep -E "^[a-z_0-9]+ +(PASS|FAIL|info)" | cut -c1-200
echo "== DRC (clearance, shorts; unconnected items are expected on a planned board)"
bash tools/podfix/parity.sh "$B" rc3_$T $SD 2>&1 | grep -v "unconnected nets" | tail -8 | cut -c1-200
