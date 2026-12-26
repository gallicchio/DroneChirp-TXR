#!/bin/sh
# run_tests.sh - every testbench, with Icarus Verilog. Run from anywhere.
#   tb/run_tests.sh            # prints each testbench's summary, exits non-zero on a failure
set -e
cd "$(dirname "$0")/.."
OUT=tb/out
mkdir -p "$OUT"
python3 tb/gen_mem.py
status=0
run() {
    name=$1; shift
    iverilog -g2005 -Wall -o "$OUT/$name.vvp" "$@" 2>&1 | grep -v "timescale\|inherit" || true
    log="$OUT/$name.log"
    vvp -n "$OUT/$name.vvp" > "$log" 2>&1 || true
    if grep -q "ALL TESTS PASSED" "$log"; then
        echo "$name: PASS"
    else
        echo "$name: FAIL (see $log)"
        status=1
    fi
}
run tb_lb_checker     tb/tb_lb_checker.v     rtl/lb_checker.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
run tb_pattern_switch tb/tb_pattern_switch.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
run tb_pps_tagger     tb/tb_pps_tagger.v     rtl/pps_tagger.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
run tb_refmon_trig    tb/tb_refmon_trig.v    rtl/refmon_trig.v rtl/cdc.v
run tb_mem_gate       tb/tb_mem_gate.v       rtl/mem_gate.v rtl/cdc.v
run tb_alert_mon      tb/tb_alert_mon.v      rtl/alert_mon.v rtl/cdc.v
exit $status
