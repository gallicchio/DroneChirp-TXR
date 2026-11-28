#!/bin/bash
# gates.sh BOARD TAG -- the routed-board gates (from the main tree): pair_skew, return vias, --in2, --gnss-keepout, DRC.
# Details in build/podfix/gates/{ps,rv,gk}_TAG.*
B=$(readlink -f $1); T=$2; M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); G=$M/build/podfix/gates; mkdir -p $G
cd $M
echo "== pair_skew"; python3 sim/pair_skew.py --board $B --out $G/ps_$T.json --gate > $G/ps_$T.txt 2>&1; grep -i "FAIL\|pairs and sums" $G/ps_$T.txt | cut -c1-200 | tail -8
echo "== return vias"; python3 tools/launch_check.py --return-vias $B > $G/rv_$T.txt 2>&1; grep "UNJOINED: \|failure\|every one" $G/rv_$T.txt | tail -2
echo "== in2"; python3 tools/launch_check.py --in2 $B 2>&1 | grep -i "failure\|every one" | tail -2
echo "== gnss keepout"; python3 tools/launch_check.py --gnss-keepout $B --json $G/gk_$T.json > $G/gk_$T.txt 2>&1; tail -4 $G/gk_$T.txt | cut -c1-200
echo "== drc (with schematic parity against the main tree's sheets: tools/podfix/parity.sh)"; bash $M/tools/podfix/parity.sh $B gate_$T 2>&1 | tail -16
