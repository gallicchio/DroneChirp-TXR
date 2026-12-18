#!/bin/bash
# s1ctl.sh (S1, agent 23f, 2026-12-18): the control run in build/rc3/a24s/s1/tree (no patch): 1 the rc3_11 schematic
# rebuilt; 2 board.py --sync-values from it on the tree's board, then copper_same against the release board (hw md5
# 20138fa784f4); 3 make_release's main (bomcpl_driver.py, board gates stubbed); 4 the tree's mfg/release vs the repo's.
cd ~/pcbs/DroneChirp-TXR; M=$PWD; S1=$M/build/rc3/a24s/s1; T=$S1/${1:-tree}; L=$S1/${1:-tree}.log
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; REL=$M/build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw/DroneChirp-TXR.kicad_pcb
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "$(date '+%F %H:%M:%S') start $T" > $L
(cd $T && env -u DRONECHIRP_RC3_OUT -u DRONECHIRP_NETLIST -u DRONECHIRP_REV nice -n 19 python3 $S1/guard.py $T gen/schematic.py --rc3 11 > $S1/${1:-tree}_sch.log 2>&1); _rc=$?
echo "$(date '+%H:%M:%S') schematic exit $_rc; guard refusals $(grep -c '^GUARD' $S1/${1:-tree}_sch.log); $(grep 'ERC items' $S1/${1:-tree}_sch.log | tail -1)" >> $L
NL=$T/build/rc3/frozen_hw_rc3_11/checks/netlist.net
(cd $T && DRONECHIRP_NETLIST=$NL nice -n 19 $KP $S1/guard.py $T gen/board.py --sync-values > $S1/${1:-tree}_sync.log 2>&1); _rc=$?
echo "$(date '+%H:%M:%S') sync exit $_rc: $(grep -v '^GUARD' $S1/${1:-tree}_sync.log | tail -2 | tr '\n' ' ' | cut -c1-200); refusals $(grep -c '^GUARD' $S1/${1:-tree}_sync.log)" >> $L
(cd $M/build/rc3/a24s/rc11/silk && nice -n 19 $KP copper_same.py $REL $T/hardware/DroneChirp-TXR.kicad_pcb > $S1/${1:-tree}_copper.txt 2>&1); _rc=$?
echo "$(date '+%H:%M:%S') copper_same exit $_rc: $(tail -1 $S1/${1:-tree}_copper.txt | cut -c1-160)" >> $L
[ -f $T/tools/jlc_cache.json ] || cp -p $M/tools/jlc_cache.json $T/tools/jlc_cache.json
(cd $T && env ${2:+DRONECHIRP_NETLIST=$2} nice -n 19 python3 $S1/guard.py $T $S1/bomcpl_driver.py > $S1/${1:-tree}_rel.log 2>&1); _rc=$?
echo "$(date '+%H:%M:%S') make_release (driver) exit $_rc; refusals $(grep -c '^GUARD' $S1/${1:-tree}_rel.log); $(tail -1 $S1/${1:-tree}_rel.log | cut -c1-160)" >> $L
for f in $(cd $M/mfg/release && ls); do
  if [ -f $T/mfg/release/$f ]; then cmp -s $M/mfg/release/$f $T/mfg/release/$f && s=same || s="DIFF $(diff $M/mfg/release/$f $T/mfg/release/$f | grep -c '^[<>]')"; else s=missing; fi
  echo "  $f: $s" >> $L
done
echo "$(date '+%F %H:%M:%S') done" >> $L
