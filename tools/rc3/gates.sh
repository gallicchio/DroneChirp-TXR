#!/bin/bash
# gates.sh BOARD OUTDIR [PLACEMENT] -- (helper to Pod layout agent 20, 2026-12-09; docs/RC3_PLAN.md section 7 and
# section 5 step 8) RC3's gates on a routed board, each into its own log in OUTDIR, and OUTDIR/gates.txt: the verdict
# lines tools/rc3/finish.sh wrote until today (agent 19's gate block, moved here), then the lines of the gates added
# here, then the table of every gate (its exit code and verdict) and one "ERROR gate: reason" line for each tool error.
#
# A verdict (PASS, FAIL, info) is a result and goes in the table.  A tool error (a traceback, an exit code the tool
# does not use for a verdict, a missing, empty or stale output, no summary line, a verdict that disagrees with the exit
# code, a rule or rail the tool could not measure) is an ERROR.  Exit: 0 every gate passed, 1 a gate FAILed, 2 a tool
# error (tools/rc3/gate_lib.sh).  How each tool gives its verdict, which decides what counts as an error:
#   kicad_pieces.py         exit 0 always (2 usage); the count of nets in pieces is the verdict (0 to pass)
#   sim/pair_skew.py --gate exit 1 on a pair over its limit, a leg not followed or the lane row; sys.exit's message too
#   tools/rc3/checks.py     exit 1 when a gated rule fails (without --report); a usage error exits 1 too: the summary
#                           line "checks.py: N rules, F FAIL" decides; a rule that should gate and comes back "info"
#                           (it found nothing to measure: no pair_skew JSON, a part not on the board) is an ERROR
#   clk_clear, analog_ref, mask_dams, anchor_check: exit 1 on a FAIL; their last line carries the count
#   tools/rules_check.py    run without --gate, so it exits 0 whatever it finds: any other exit is an error; a rule
#                           asked for and skipped (no netlist, no board) is an ERROR
#   tools/podfix/pi_post.sh exit 0 always: each model's log and JSON are read (dc.py's "-> PASS/FAIL" lines, its "FAIL
#                           IPC" and "via over 1.0 A" lines; "NOT SOLVED" or "MODEL GAP" is an ERROR; pdn.py's
#                           "-> FAIL" lines; cavity.py's "flagged" count; jitter.py prints no verdict: info)
#   heater_tj.sh, thermal_gate.sh: exit 1 on a FAIL and on most tool errors (set -e): the verdict line decides
#   launch_check --return-vias/--in2/--gnss-keepout, pair_planes --gate, label_check, translate_board --check: exit 1 on
#                           a FAIL; their summary line must be there
#   tools/podfix/parity.sh  exit 0 always: pcb_check's "DRC: N items" line is the verdict (0 to pass)
# The added gates (section 7 and the documents' rows that no script ran): rules_check's float_ctl, r_power, jack_dc,
# choke_bypass, fiducials, netclass and bom; launch_check's return vias, --in2 and GNSS keep-out; pair_planes --gate;
# label_check; detour_check (make_release's); translate_board --check; KiCad's DRC with schematic parity against the frozen sheets whose netlist is
# the board's (or $GATES_SHEETS); the cavities' flags; jitter's report; (2026-12-17) neck_gate's narrow same-net joins.
#   tools/rc3/neck_gate.py  exit 0 PASS, 1 FAIL, 2 a tool error; its summary line "PASS|FAIL  necks: N load-bearing"
# Not run here: tools/podfix/bank_diff.py per kept box (RC3_PLAN section 4: a changed box goes to S6, a ruling per box)
# and checks.py --compare against RC2.1 (section 7's last table).
#
# OUTDIR's name tags the sim/pi run: build/pi/*_pod_rc3_fin_NAME.* (NAME the parent's name when OUTDIR is .../gates, as
# finish.sh's is); $GATES_TAG overrides.  $ANCHOR_ALLOW: anchor_check's --allow (default TP424, moved by the finish).
# PLACEMENT (default tools/rc3/placement_rc3_9e.json): anchor_check's, heater_tj.sh's and thermal_gate.sh's.
# Niced; about 10 minutes; run it in its own process group (setsid) and record the PGID.  Nothing goes into hardware/.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
[ $# -ge 2 ] || { echo "usage: gates.sh BOARD OUTDIR [PLACEMENT]"; exit 2; }
[ -f "$1" ] || { echo "gates.sh: no board $1"; exit 2; }
B=$(readlink -f "$1"); mkdir -p "$2"; G=$(readlink -f "$2")
PL=$(readlink -f "${3:-tools/rc3/placement_rc3_9e.json}"); [ -f "$PL" ] || { echo "gates.sh: no placement ${3:-}"; exit 2; }
NL=$(dirname "$B")/checks/netlist.net; [ -f "$NL" ] || { echo "gates.sh: no netlist beside the board ($NL)"; exit 2; }
export DRONECHIRP_NETLIST="$NL"   # (pod agent 24, 2026-12-15) sim/thermal.py (heater_tj, thermal) and sim/power_paths.py read the board's own
NAME=$(basename "$G"); [ "$NAME" = gates ] && NAME=$(basename "$(dirname "$G")")
TAG=${GATES_TAG:-rc3_fin_$NAME}
ALLOW=${ANCHOR_ALLOW-TP424:moved by the finish (tp_ground)}
EM=${PI_PYTHON:-$HOME/.local/micromamba/envs/em/bin/python}          # shapely, for pair_planes
export DRONECHIRP_REV=${GATES_REV-rc3}   # (agent 21, 2026-12-10: GATES_REV= measures RC2.1 by the same gates; default rc3)
[ -n "$DRONECHIRP_REV" ] || DRONECHIRP_REV=rc21   # (pod agent 24, 2026-12-18; HANDOFF 3.8) GATES_REV= and GATES_REV=rc21 both
                                                  # name RC2.1 explicitly, so gen/rev.py's default flip leaves them RC2.1
. tools/rc3/gate_lib.sh
gl_init "$G/gate"
PI=$M/build/pi

run() {   # run LOG CMD...: niced, stdout and stderr into LOG, the exit code in RC
  local log=$1; shift
  echo "gates.sh: $(basename "$log") ..."
  nice -n 15 "$@" > "$log" 2>&1; RC=$?
}
judge_rc() { gl_rc "$1" "$RC" "$3" "$4"; }   # judge_rc NAME LOG COUNT NOTE: the exit code is the verdict (0 PASS, 1 FAIL)

# ---- the finish's gates (finish.sh's block until 2026-12-09) ----------------------------------------------------------
rm -f "$G"/pieces.{txt,json}
run "$G/pieces.txt" python3 tools/rc3/kicad_pieces.py "$B" --refill --json "$G/pieces.json"
if why=$(gl_err pieces $RC "0" "$G/pieces.txt" ": [0-9]+ nets in pieces" "$G/pieces.json"); then gl_rec pieces $RC ERROR "$why"
else n=$(gl_first 's/.*: ([0-9]+) nets in pieces.*/\1/p' "$G/pieces.txt"); gl_rec pieces $RC "$(gl_pf "$n")" "$(head -1 "$G/pieces.txt")"; fi

rm -f "$G"/pair_skew.{txt,json,log}
run "$G/pair_skew.log" python3 sim/pair_skew.py --board "$B" --out "$G/pair_skew.json" --gate
if why=$(gl_err pair_skew $RC "0 1" "$G/pair_skew.log" "pairs and sums measured" "$G/pair_skew.json" "$G/pair_skew.txt")
then gl_rec pair_skew $RC ERROR "$why"
else n=$(gl_first 's/.*measured; ([0-9]+) over the limit.*/\1/p' "$G/pair_skew.log")
  judge_rc pair_skew "$G/pair_skew.log" "$n" "$(grep -E 'pairs and sums measured' "$G/pair_skew.log")"; fi

rm -f "$G"/checks.{txt,json}
PS=(); gl_fresh "$G/pair_skew.json" && PS=(--pair-skew "$G/pair_skew.json")   # (a missing one would stop every rule)
run "$G/checks.txt" python3 tools/rc3/checks.py "$B" --netlist "$NL" "${PS[@]}" --json "$G/checks.json"
if why=$(gl_err checks $RC "0 1" "$G/checks.txt" "^checks.py: [0-9]+ rules, [0-9]+ FAIL" "$G/checks.json")
then gl_rec checks $RC ERROR "$why"
else n=$(gl_first 's/^checks.py: [0-9]+ rules, ([0-9]+) FAIL.*/\1/p' "$G/checks.txt")
  judge_rc checks "$G/checks.txt" "$n" "$(grep -E '^checks.py: [0-9]+ rules' "$G/checks.txt")"
  # a rule that gates and came back "info" measured nothing; via_in_pad (the 2026-12-01 ruling), rail_width and void_size
  # are info by design
  grep -E "^info  [a-z_0-9]+:" "$G/checks.txt" | grep -vE "^info  (via_in_pad|rail_width|void_size):" | while read -r _ r t; do
    echo "${r%:} $t"; done > "$G/.checks_info"
  while read -r r t; do gl_rec "checks.$r" "$RC" ERROR "measured nothing: $(echo "$t" | cut -c1-150)"; done < "$G/.checks_info"
  rm -f "$G/.checks_info"
  if grep -q "unreadable" "$G/checks.txt"; then
    gl_rec checks.input "$RC" ERROR "$(grep -m1 -oE '[^;(]*unreadable[^;)]*' "$G/checks.txt")"; fi
fi

for t in "clk_clear clk clk_clear.py" "analog_ref analog analog_ref.py" "mask_dams mask mask_dams.py"; do
  set -- $t; rm -f "$G/$2.txt" "$G/$2.json"
  run "$G/$2.txt" python3 "tools/rc3/$3" "$B" --json "$G/$2.json"
  if why=$(gl_err "$1" $RC "0 1" "$G/$2.txt" "^$1: " "$G/$2.json"); then gl_rec "$1" $RC ERROR "$why"
  else
    case $1 in
      clk_clear) n=$(gl_first 's/.*switching nets [0-9]+ stretches, ([0-9]+) FAIL.*/\1/p' "$G/$2.txt");;
      analog_ref) n=$(gl_first 's/^analog_ref: .*; ([0-9]+) with .*/\1/p' "$G/$2.txt");;
      mask_dams) n=$(gl_first 's/^mask_dams: ([0-9]+) pad pairs.*/\1/p' "$G/$2.txt");;
    esac
    judge_rc "$1" "$G/$2.txt" "$n" "$(tail -1 "$G/$2.txt")"
  fi
done

rm -f "$G/anchor.txt"
AL=(); [ -n "$ALLOW" ] && AL=(--allow "$ALLOW")
run "$G/anchor.txt" python3 tools/rc3/anchor_check.py "$B" "$PL" "${AL[@]}"
if why=$(gl_err anchor $RC "0 1" "$G/anchor.txt" "^anchor_check: .*: [0-9]+ drifted"); then gl_rec anchor $RC ERROR "$why"
else n=$(gl_first 's/^anchor_check: .*: ([0-9]+) drifted.*/\1/p' "$G/anchor.txt"); judge_rc anchor "$G/anchor.txt" "$n" "$(tail -1 "$G/anchor.txt")"; fi

rules() {   # rules NAME OUT ROWS: rules_check's ROWS without --gate (exit 0 whatever it finds)
  local n=$1 o=$2 rows=$3 r bad=0; rm -f "$G/$o.txt" "$G/$o.json"
  run "$G/$o.txt" python3 tools/rules_check.py "$B" --name DroneChirp-TXR --netlist "$NL" --only "$rows" \
      --json "$G/$o.json" --cache "$M/build/rc3/gates/rc_cache"
  if why=$(gl_err "$n" $RC "0" "$G/$o.txt" "^rules_check: [0-9]+ gated rule" "$G/$o.json"); then gl_rec "$n" $RC ERROR "$why"; return; fi
  for r in ${rows//,/ }; do
    grep -qE "^$r +(PASS|FAIL|note) " "$G/$o.txt" || { gl_rec "$n.$r" $RC ERROR "no row: $(grep -m1 -E "^$r " "$G/$o.txt" | cut -c1-120)"; bad=1; }
  done
  local f; f=$(gl_first 's/^rules_check: ([0-9]+) gated rule.*/\1/p' "$G/$o.txt")
  gl_rec "$n" $RC "$(gl_pf "$f")" "$f gated rule(s) failing of $rows: $(grep -E "^[a-z_0-9]+ +FAIL " "$G/$o.txt" | awk '{print $1}' | paste -sd, -)"
}
rules jlc jlc spacing_3w,acid_trap,stitch,in5_split,drill_ar

gl_pi_clean "$PI" "$TAG"
run "$G/pi.txt" bash tools/podfix/pi_post.sh "$B" "$TAG"
if [ $RC != 0 ] || ! grep -q "^pi_post: .* done" "$G/pi.txt"; then gl_rec pi_post $RC ERROR "$(tail -1 "$G/pi.txt" | cut -c1-150)"; fi
gl_pi "$PI" "$TAG"

# (the coordinator, 2026-12-10; DECISIONS "power_vias by dc.py's solved current") checks.py's power_vias items judged
# by dc.py's solved via currents: an item carrying at most half its drill's limit passes; the rest are listed
rm -f "$G/pvdc.txt"
run "$G/pvdc.txt" python3 tools/rc3/power_vias_dc.py "$G/checks.json" "$PI/dc_pod_$TAG.json" "$PI/pod_$TAG.json"
if why=$(gl_err power_vias_dc $RC "0 1" "$G/pvdc.txt" "^power_vias by dc.py: [0-9]+ of"); then gl_rec power_vias_dc $RC ERROR "$why"
else n=$(gl_first 's/^power_vias by dc.py: ([0-9]+) of.*/\1/p' "$G/pvdc.txt")
  judge_rc power_vias_dc "$G/pvdc.txt" "$n" "$(grep -E '^power_vias by dc.py' "$G/pvdc.txt")"; fi

rm -rf "$G/tj" "$G/tj.txt"
run "$G/tj.txt" bash tools/podfix/heater_tj.sh "$B" "$G/tj" "" "$PL"
gl_heater heater_tj $RC "$G/tj.txt" "$G/tj"

rm -rf "$G/therm" "$G/therm.txt"
run "$G/therm.txt" bash tools/podfix/thermal_gate.sh "$B" "$G/therm" "" "$PL"
gl_thermal thermal $RC "$G/therm"

# ---- added: the documents' gates that no script ran (RC3_PLAN section 7; section 9's rules_check rows) --------------
rules rules rules float_ctl,r_power,jack_dc,choke_bypass,fiducials,netclass,bom

for t in "return_vias rv --return-vias" "in2 in2 --in2"; do
  set -- $t; rm -f "$G/$2.txt"
  run "$G/$2.txt" python3 tools/launch_check.py "$3" "$B"
  if why=$(gl_err "$1" $RC "0 1" "$G/$2.txt" "^launch_check $3: ([0-9]+ failure|every one)"); then gl_rec "$1" $RC ERROR "$why"
  else n=$(gl_first "s/^launch_check $3: ([0-9]+) failure.*/\1/p" "$G/$2.txt")
    judge_rc "$1" "$G/$2.txt" "${n:-0}" "$(grep -E "^launch_check $3: ([0-9]+ failure|every one)" "$G/$2.txt")"; fi
done

rm -f "$G"/gk.{txt,json}
run "$G/gk.txt" python3 tools/launch_check.py --gnss-keepout "$B" --json "$G/gk.json"
if why=$(gl_err gnss_keepout $RC "0 1" "$G/gk.txt" "^launch_check --gnss-keepout: ([0-9]+ violation|no fast net)" "$G/gk.json")
then gl_rec gnss_keepout $RC ERROR "$why"
else n=$(gl_first 's/^launch_check --gnss-keepout: ([0-9]+) violation.*/\1/p' "$G/gk.txt")
  judge_rc gnss_keepout "$G/gk.txt" "${n:-$RC}" "$(tail -1 "$G/gk.txt")"; fi

rm -f "$G"/pp.{txt,json}
run "$G/pp.txt" env OMP_NUM_THREADS=2 "$EM" tools/pair_planes.py "$B" --gate --json "$G/pp.json"
if why=$(gl_err pair_planes $RC "0 1" "$G/pp.txt" "^pair_planes: [0-9]+ of [0-9]+ pairs" "$G/pp.json"); then gl_rec pair_planes $RC ERROR "$why"
else n=$(gl_first 's/^pair_planes: ([0-9]+) of .*/\1/p' "$G/pp.txt"); judge_rc pair_planes "$G/pp.txt" "$n" "$(grep -E '^pair_planes: [0-9]+ of' "$G/pp.txt")"; fi

rm -f "$G"/labels.{txt,json}
run "$G/labels.txt" python3 tools/label_check.py --board "$B" --json "$G/labels.json"
if why=$(gl_err labels $RC "0 1" "$G/labels.txt" "^label_check: .* ([0-9]+) failure" "$G/labels.json"); then gl_rec labels $RC ERROR "$why"
else n=$(gl_first 's/^label_check: .*, ([0-9]+) failure.*/\1/p' "$G/labels.txt"); judge_rc labels "$G/labels.txt" "$n" "$(grep -E '^label_check: [0-9]+ line' "$G/labels.txt")"; fi

# detour_check (the coordinator, 2026-12-10): make_release.py's gate, run here so a closed board meets it before the
# release does (zy95's TP_FF_A, an MMCX test jack's net, 58.5 mm on a 7.8 mm tree, failed it); exit 1 on an RF net
rm -f "$G/detour.txt"
run "$G/detour.txt" python3 tools/detour_check.py "$B"
if why=$(gl_err detour $RC "0 1" "$G/detour.txt" "^[0-9]+ RF net\(s\) detoured"); then gl_rec detour $RC ERROR "$why"
else n=$(gl_first 's/^([0-9]+) RF net\(s\) detoured.*/\1/p' "$G/detour.txt")
  judge_rc detour "$G/detour.txt" "$n" "$(grep -E '^[0-9]+ RF net\(s\) detoured' "$G/detour.txt" | head -1) $(grep -E '<- RF: FAIL' "$G/detour.txt" | awk '{print $(NF-3)}' | sed 's#.*/##' | tr '\n' ' ')"; fi

# fast_neighbours (the coordinator, 2026-12-12): no other net's track runs beside a fast net's track on its layer nearer
# than 0.30 mm edge to edge for more than 4 mm (RC2.1's longest such run is 3.3 mm); finish.sh's spread step moves them
rm -f "$G/fastnb.txt"
run "$G/fastnb.txt" python3 tools/rc3/fast_neighbours.py "$B" --gap 0.30 --run 2.0 --gate 4.0
if why=$(gl_err fast_nb $RC "0 1" "$G/fastnb.txt" "^fast_neighbours: [0-9]+ run"); then gl_rec fast_nb $RC ERROR "$why"
else n=$(gl_first 's/^fast_neighbours: ([0-9]+) run.*/\1/p' "$G/fastnb.txt")
  judge_rc fast_nb "$G/fastnb.txt" "$n" "$(grep -E '^fast_neighbours: [0-9]+ run' "$G/fastnb.txt")"; fi

rm -f "$G/sheet.txt"
run "$G/sheet.txt" python3 tools/translate_board.py --check "$B"
if why=$(gl_err sheet $RC "0 1" "$G/sheet.txt" "^translate_board --check: "); then gl_rec sheet $RC ERROR "$why"
else judge_rc sheet "$G/sheet.txt" "$RC" "$(grep -E '^translate_board --check: ' "$G/sheet.txt" | sed 's/^translate_board --check: //' | cut -c1-160)"; fi

# DRC with schematic parity: the sheets beside the board, $GATES_SHEETS, or the frozen set whose netlist is the board's
SD=${GATES_SHEETS:-}
if [ -z "$SD" ]; then
  if ls "$(dirname "$B")"/*.kicad_sch > /dev/null 2>&1; then SD=$(dirname "$B")
  else h=$(md5sum < "$NL" | cut -c1-32)
    for d in $(ls -d "$M"/build/rc3/frozen_hw_rc3_* 2>/dev/null | sort -V); do
      [ -f "$d/checks/netlist.net" ] && [ "$(md5sum < "$d/checks/netlist.net" | cut -c1-32)" = "$h" ] && SD=$d
    done
  fi
fi
rm -f "$G"/drc.{txt,json}
if [ -z "$SD" ] || ! ls "$SD"/*.kicad_sch > /dev/null 2>&1; then
  gl_rec drc - ERROR "no schematic sheets for the board's netlist (none beside it; no build/rc3/frozen_hw_rc3_* with its md5; set GATES_SHEETS)"
else
  run "$G/drc.txt" bash tools/podfix/parity.sh "$B" "gates_$TAG" "$SD"
  P=$M/build/podfix/parity_gates_$TAG; [ -f "$P/drc.json" ] && cp "$P/drc.json" "$G/drc.json"; rm -rf "$P"
  if why=$(gl_err drc $RC "0" "$G/drc.txt" "^DRC: [0-9]+ items" "$G/drc.json"); then gl_rec drc $RC ERROR "$why"
  else n=$(gl_first 's/^DRC: ([0-9]+) items.*/\1/p' "$G/drc.txt")
    gl_rec drc $RC "$(gl_pf "$n")" "$(grep -E '^DRC: ' "$G/drc.txt"); sheets $(basename "$SD")$(grep -q 'RELEASE BLOCKER' "$G/drc.txt" && echo '; RELEASE BLOCKER: a heater net in pieces')"; fi
fi

# ---- (agent 23f, 2026-12-17; the coordinator's fix_necks order) narrow same-net joins: tools/rc3/neck_gate.py, KiCad's
# Python; exit 0 PASS, 1 FAIL (a load-bearing neck under 0.127 mm of tracks, vias and pads that KiCad's own measure
# confirms), 2 a tool error; zone-fill spots and the count of all narrow joins are information
KPG=$(python3 -c "import sys; sys.path.insert(0, 'tools'); import kienv; print(' '.join(kienv.python()))")
rm -f "$G/necks.txt"
run "$G/necks.txt" $KPG tools/rc3/neck_gate.py "$B"
if why=$(gl_err necks $RC "0 1" "$G/necks.txt" "^(PASS|FAIL)  necks: [0-9]+ load-bearing"); then gl_rec necks $RC ERROR "$why"
else n=$(gl_first 's/^(PASS|FAIL)  necks: ([0-9]+) load-bearing.*/\2/p' "$G/necks.txt")
  judge_rc necks "$G/necks.txt" "$n" "$(grep -E '^(PASS|FAIL)  necks: ' "$G/necks.txt")"; fi

# ---- gates.txt: finish.sh's lines as they were, the added gates' lines, the table and the errors ----------------------
{
  echo "gates on $(md5sum < "$B" | cut -c1-12) $B"
  head -1 "$G/pieces.txt"
  grep -E "^(PASS|FAIL|info) " "$G/checks.txt" | cut -c1-200
  for f in clk analog mask anchor; do tail -1 "$G/$f.txt" | cut -c1-200; done
  grep -E "^[a-z_0-9]+ +(PASS|FAIL|info)" "$G/jlc.txt" | cut -c1-200
  grep -iE "lane match|over the limit" "$G/pair_skew.txt" | cut -c1-200
  grep -E "limit|IPC" "$PI/dc_pod_$TAG.log" 2>/dev/null | cut -c1-200
  grep -E "FAIL" "$PI/pdn_pod_$TAG.log" 2>/dev/null | cut -c1-160
  grep -E "gate.*(PASS|FAIL)" "$G/tj.txt" | cut -c1-200
  grep -E "^GATE" "$G/therm.txt" | cut -c1-200
  echo "-- added by gates.sh (2026-12-09)"
  grep -E "^uncoupled column" "$G/pair_skew.txt" | cut -c1-200
  grep -E "^(MODEL GAP|.*NOT SOLVED)|via over 1.0 A" "$PI/dc_pod_$TAG.log" 2>/dev/null | cut -c1-200
  grep -E " flagged$|^   FLAG" "$PI/cavity_pod_$TAG.log" 2>/dev/null | grep -vE " 0 flagged$" | cut -c1-200
  grep -E "^[a-z_0-9]+ +(PASS|FAIL|note) " "$G/rules.txt" | cut -c1-200
  grep -hE "^launch_check --(return-vias|in2|gnss-keepout): ([0-9]+ (failure|violation)|every|no fast)" "$G/rv.txt" "$G/in2.txt" "$G/gk.txt" 2>/dev/null | cut -c1-200
  grep -hE "^pair_planes: [0-9]+ of|^label_check: [0-9]+ line|^translate_board --check: |^DRC: |RELEASE BLOCKER" "$G/pp.txt" "$G/labels.txt" "$G/sheet.txt" "$G/drc.txt" 2>/dev/null | cut -c1-200
  grep -E "^(PASS|FAIL)  necks: " "$G/necks.txt" 2>/dev/null | cut -c1-200
  gl_end "gates.sh $NAME"
} > "$G/gates.txt"
rc=0; [ "$GL_FAIL" -gt 0 ] && rc=1; [ "$GL_ERR" -gt 0 ] && rc=2
sed -n '/^== gates.sh /,$p' "$G/gates.txt"
echo "gates.sh: $G/gates.txt (exit $rc)"
exit "$rc"
