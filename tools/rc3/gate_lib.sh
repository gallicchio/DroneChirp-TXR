#!/bin/bash
# gate_lib.sh -- (helper to Pod layout agent 20, 2026-12-09) sourced by tools/rc3/gates.sh, gates_planned.sh and
# plan_gates.sh: each gate's exit code read and recorded, and a tool's error told apart from its verdict.
#   verdict  PASS, FAIL or info: the tool ran and measured (FAIL is a result: it goes in the table)
#   ERROR    the tool did not measure: a traceback, an exit code the tool does not use for a verdict, a missing or empty
#            output, no summary line, a verdict line that disagrees with the exit code.  Any ERROR makes the runner exit 2.
# The table: BASE_table.txt, one line a gate ("gate NAME  exit RC  VERDICT  note"); the errors: BASE_errors.txt
# ("ERROR NAME: reason").  gl_end prints both and returns 0 (all PASS or info), 1 (a FAIL) or 2 (an ERROR).

gl_init() {   # gl_init BASE: a new table (BASE a path prefix); outputs older than the stamp (one second before now) are stale
  mkdir -p "$(dirname "$1")"
  GL_TABLE=$1_table.txt; GL_ERRS=$1_errors.txt; : > "$GL_TABLE"; : > "$GL_ERRS"
  GL_STAMP=$1.stamp; touch -d "@$(( $(date +%s) - 1 ))" "$GL_STAMP"
  GL_N=0; GL_FAIL=0; GL_ERR=0
}

gl_fresh() {  # gl_fresh FILE...: every FILE exists, is not empty and was written after gl_init
  local f
  for f in "$@"; do [ -s "$f" ] && [ "$f" -nt "$GL_STAMP" ] || return 1; done
}

gl_tb() {     # gl_tb LOG: the exception line of a Python traceback in LOG (exit 0), else exit 1
  [ -f "$1" ] && grep -q "^Traceback (most recent call last)" "$1" || return 1
  awk '/^Traceback \(most recent call last\)/{t=1; next} t && /^[^ ]/{print; t=0}' "$1" | tail -1 | cut -c1-160
}

gl_rec() {    # gl_rec NAME RC VERDICT NOTE
  local n=$1 rc=$2 v=$3 note=${4:-}
  GL_N=$((GL_N + 1))
  printf "gate %-13s exit %-3s %-5s %s\n" "$n" "$rc" "$v" "$(echo "$note" | tr '\n' ' ' | cut -c1-170)" >> "$GL_TABLE"
  case $v in
    FAIL) GL_FAIL=$((GL_FAIL + 1));;
    ERROR) GL_ERR=$((GL_ERR + 1)); echo "ERROR $n: $(echo "$note" | tr '\n' ' ' | cut -c1-200)" >> "$GL_ERRS";;
  esac
}

gl_err() {    # gl_err NAME RC "OKCODES" LOG SUMMARY_ERE [OUTPUT...]: the tool-error tests common to every gate; prints
              # the reason and returns 0 if one fails (the caller records ERROR), 1 if the run is good
  local n=$1 rc=$2 ok=" $3 " log=$4 ere=$5 tb f; shift 5
  if [ ! -s "$log" ]; then echo "no output (log $log empty or missing)"; return 0; fi
  if tb=$(gl_tb "$log"); then echo "traceback: $tb"; return 0; fi
  case "$ok" in *" $rc "*) ;; *) echo "exit $rc, not one the tool gives with a verdict (exit${ok% }); $(tail -1 "$log" | cut -c1-120)"; return 0;; esac
  if [ -n "$ere" ] && ! grep -qE -e "$ere" "$log"; then echo "no summary line (/$ere/) in $log; $(tail -1 "$log" | cut -c1-120)"; return 0; fi
  for f in "$@"; do gl_fresh "$f" || { echo "no fresh output $f"; return 0; }; done
  return 1
}

gl_same() {   # gl_same RC VERDICT: an exit code of 0 with PASS, 1 with FAIL (for tools whose exit code is the verdict)
  { [ "$2" = PASS ] && [ "$1" = 0 ]; } || { [ "$2" = FAIL ] && [ "$1" = 1 ]; }
}

gl_first() { sed -nE "$1" "$2" 2>/dev/null | head -1; }            # gl_first SED-EXPR FILE: the first capture
gl_pf() { [ "${1:-x}" = 0 ] && echo PASS || echo FAIL; }              # gl_pf COUNT: PASS on 0, FAIL otherwise

gl_rc() {     # gl_rc NAME RC COUNT NOTE: a tool whose exit code is its verdict (0 PASS, 1 FAIL), COUNT its own fails
  local v; v=$(gl_pf "$3")
  if gl_same "$2" "$v"; then gl_rec "$1" "$2" "$v" "$4"
  else gl_rec "$1" "$2" ERROR "exit $2 disagrees with its own count (${3:-none}): $4"; fi
}

gl_pi() {     # gl_pi PIDIR TAG [PREFIX]: tools/podfix/pi_post.sh's models, read from their logs and JSON (pi_post.sh
              # exits 0 whatever they do).  dc.py: its rails' "(limit ...) -> PASS/FAIL" rows, "FAIL IPC" and "via over
              # 1.0 A" are its verdicts, "NOT SOLVED" and "MODEL GAP" errors; its pin rows (dc_pin) a verdict of their
              # own; pdn.py's "-> FAIL" ports; jitter.py gives no verdict (info); cavity.py's "N flagged" (a mode within
              # 5 % of a clock harmonic a fast via drives over 30 %)
  local P=$1 T=$2 x=${3:-} L n why
  if why=$(gl_err ${x}pi_extract - "-" "$P/extract_pod_$T.log" "-> build/pi/pod_$T.json" "$P/pod_$T.json"); then
    gl_rec ${x}pi_extract - ERROR "$why"
  else gl_rec ${x}pi_extract - info "$(tail -1 "$P/extract_pod_$T.log" | sed 's/.*kicad_pcb: //' | cut -c1-120)"; fi
  L=$P/dc_pod_$T.log
  if why=$(gl_err ${x}dc - "-" "$L" "^-> .*dc_pod_$T.json" "$P/dc_pod_$T.json"); then gl_rec ${x}dc - ERROR "$why"
  elif grep -qE "NOT SOLVED|MODEL GAP" "$L"; then
    gl_rec ${x}dc - ERROR "$(grep -E "NOT SOLVED|MODEL GAP" "$L" | cut -c1-90 | paste -sd';' - | cut -c1-190)"
  else
    n=$(grep -cE "^[^ ]+ \(limit .*-> (FAIL|WAIVED)|FAIL IPC|via over 1.0 A" "$L")
    gl_rec ${x}dc - "$(gl_pf "$n")" "$(grep -cE '^[^ ]+ \(limit ' "$L") rail rows, $n over: $(grep -E '^[^ ]+ \(limit .*-> (FAIL|WAIVED)' "$L" | sed -E 's/ \(limit.*//' | paste -sd, -)$(grep -qE 'FAIL IPC|via over 1.0 A' "$L" && echo "; $(grep -cE 'FAIL IPC|via over 1.0 A' "$L") IPC or via rows")"
  fi
  # (2026-12-09) dc.py's pin rows (sim/pi/cases_pod.py's pin_total: J1's 3.3 V pin at full heat against 1.6 A), their
  # own verdict: "RAIL pin PIN (limit X A ...): total Y A -> PASS/FAIL".  RC3's cases always have one: none is an error
  if [ -s "$L" ] && grep -q "^-> " "$L"; then
    n=$(grep -cE '^[^ ]+ pin .*\(limit [0-9.]+ A' "$L")
    if [ "$n" = 0 ]; then gl_rec ${x}dc_pin - ERROR "no pin row in $L (sim/pi/cases_pod.py's +3V3 pin_total, DRONECHIRP_REV=rc3)"
    else gl_rec ${x}dc_pin - "$(gl_pf "$(grep -E '^[^ ]+ pin .*\(limit [0-9.]+ A' "$L" | grep -c -- '-> FAIL')")" \
        "$(grep -E '^[^ ]+ pin .*\(limit [0-9.]+ A' "$L" | sed -E 's/; .*//' | paste -sd';' - | cut -c1-170)"; fi
  fi
  L=$P/pdn_pod_$T.log
  if why=$(gl_err ${x}pdn - "-" "$L" "^-> .*pdn_pod_$T.json" "$P/pdn_pod_$T.json"); then gl_rec ${x}pdn - ERROR "$why"
  else n=$(grep -c -- "-> FAIL" "$L"); gl_rec ${x}pdn - "$(gl_pf "$n")" "$n of $(grep -cE -- '-> (PASS|FAIL)' "$L") ports over their target"; fi
  L=$P/jitter_pod_$T.log
  if why=$(gl_err ${x}jitter - "-" "$L" "^-> .*jitter_bound.json" "$P/jitter_pod_$T.json"); then gl_rec ${x}jitter - ERROR "$why"
  else gl_rec ${x}jitter - info "$(grep -cE '^\+' "$L") clock parts; jitter.py prints no verdict (SIMULATION_PLAN 5's proposed specs)"; fi
  L=$P/cavity_pod_$T.log
  if why=$(gl_err ${x}cavity - "-" "$L" "^-> .*cavity_pod_$T.json" "$P/cavity_pod_$T.json"); then gl_rec ${x}cavity - ERROR "$why"
  else n=$(sed -nE 's/.* ([0-9]+) flagged$/\1/p' "$L" | awk '{s += $1} END {print s + 0}')
    gl_rec ${x}cavity - "$(gl_pf "$n")" "$(grep -c ' flagged$' "$L") cavities, $n modes flagged"; fi
}

gl_pi_clean() {  # gl_pi_clean PIDIR TAG: the tag's old pi outputs removed, so a model that writes nothing is seen
  local f
  for f in extract_pod_$2.log pod_$2.json dc_pod_$2.log dc_pod_$2.json pdn_pod_$2.log pdn_pod_$2.json jitter_pod_$2.log \
           jitter_pod_$2.json cavity_pod_$2.log cavity_pod_$2.json; do rm -f "$1/$f"; done
}

gl_heater() { # gl_heater NAME RC LOG OUTDIR: tools/podfix/heater_tj.sh (exit 1 on a FAIL and on its set -e errors)
  local why v
  if why=$(gl_err "$1" "$2" "0 1" "$3" "heater Tj gate.*: (PASS|FAIL)" "$4/tj.json" "$4/tj_dump.json"); then gl_rec "$1" "$2" ERROR "$why"
  else v=$(grep -oE "heater Tj gate.*: (PASS|FAIL)" "$3" | tail -1 | grep -oE "(PASS|FAIL)$")
    gl_rc "$1" "$2" "$([ "$v" = PASS ] && echo 0 || echo 1)" "$(grep -E 'heater Tj gate' "$3" | tail -1)"; fi
}

gl_thermal() {  # gl_thermal NAME RC OUTDIR: tools/podfix/thermal_gate.sh (its OUTDIR/p2f.log holds thermal_timing's run)
  local why
  if why=$(gl_err "$1" "$2" "0 1" "$3/p2f.log" "^GATE " "$3/p2f.json" "$3/bridges.json"); then
    [ -f "$3/p2f.log" ] || why="$why; bridge_copper: $(tail -1 "$3/bridges.txt" 2>/dev/null | cut -c1-100)"
    gl_rec "$1" "$2" ERROR "$why"
  else gl_rc "$1" "$2" "$(grep -E '^GATE ' "$3/p2f.log" | grep -c FAIL)" "$(grep -E '^GATE ' "$3/p2f.log" | head -1)"; fi
}

gl_end() {    # gl_end LABEL: the summary line, the table and the error lines to stdout; 0, 1 (a FAIL) or 2 (an ERROR)
  echo "== $1: $GL_N gates; $GL_FAIL FAIL, $GL_ERR ERROR (exit code: 0 all pass, 1 a gate FAIL, 2 a tool error)"
  cat "$GL_TABLE"
  cat "$GL_ERRS"
  rm -f "$GL_STAMP"
  [ "$GL_ERR" -gt 0 ] && return 2
  [ "$GL_FAIL" -gt 0 ] && return 1
  return 0
}
