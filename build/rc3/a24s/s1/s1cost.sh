#!/bin/bash
# s1cost.sh (S1, 23f, 2026-12-18): one fresh read of JLCPCB's parts API for both cost estimates.  treeR (the patched
# netlist) runs mfg/cost_estimate.py from an EMPTY cache (every code fetched now; a small cache file, not the 228 MB copy
# that --refresh rewrote per query); the control tree then runs from a copy of that cache (all entries minutes old).
cd ~/pcbs/DroneChirp-TXR; S1=$PWD/build/rc3/a24s/s1; T=$S1/treeR; C=$S1/tree; L=$S1/s1cost.log
echo "$(date '+%F %H:%M:%S') start" > $L
rm -f "${T:?}/tools/jlc_cache.json"
(cd $T && DRONECHIRP_NETLIST=$T/build/rc3/frozen_hw_rc3_11/checks/netlist.net nice -n 19 python3 $S1/guard.py $T mfg/cost_estimate.py --out $T/build/COST_ESTIMATE_s1.md > $S1/cost_treeR.log 2>&1); _rc=$?
echo "$(date '+%F %H:%M:%S') patched (treeR) exit $_rc refusals $(grep -c '^GUARD' $S1/cost_treeR.log)" >> $L
mv "${C:?}/tools/jlc_cache.json" $C/tools/jlc_cache_old.json; cp -p $T/tools/jlc_cache.json $C/tools/jlc_cache.json
(cd $C && nice -n 19 python3 $S1/guard.py $C mfg/cost_estimate.py --out $C/build/COST_ESTIMATE_s1.md > $S1/cost_tree.log 2>&1); _rc=$?
echo "$(date '+%F %H:%M:%S') control (tree) exit $_rc refusals $(grep -c '^GUARD' $S1/cost_tree.log)" >> $L
echo "$(date '+%F %H:%M:%S') done" >> $L
