#!/bin/sh
# old_gate.sh [commit] - tb_mem_gate.v against the gate of an older commit (6f353aa): it must FAIL there, or the test tests nothing.
set -e
cd "$(dirname "$0")/.."
mkdir -p tb/out
git show "${1:-6f353aa}:./rtl/mem_gate.v" > tb/out/old_mem_gate.v
iverilog -g2005 -o tb/out/old_gate.vvp tb/tb_mem_gate.v tb/mem_gates_6f353aa.v tb/out/old_mem_gate.v rtl/cdc.v 2>&1 | grep -v "timescale\|inherit" || true
vvp -n tb/out/old_gate.vvp | tee tb/out/old_gate.log
if grep -q "FAIL" tb/out/old_gate.log; then echo "old_gate: the old gate fails, as it should"; else echo "old_gate: the old gate PASSES: the test is blind"; exit 1; fi
