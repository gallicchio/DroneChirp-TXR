#!/bin/bash
# e7run_e.sh (E7, agent 23f, 2026-12-18): route_fix_necks on la12q_v6h in scratch, then its checks.  Everything pinned
# to cores 24-27 (FG_SLICE for AppRunG's kicad-cli, taskset for KiCad's Python, whose zone fill is multithreaded);
# kicad-cli one at a time through AppRunG's lock, cores_ok.sh 4 before each.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_e.log; O=$E7/out; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27
export KICAD_APPRUN=$E7/AppRunG
IN=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; OD=$E7/fix/la12q_v6h_fn; OUT=$OD/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_e start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
gate() { until bash $M/build/rc3/cores_ok.sh $1 > $E7/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E7/cores.txt)" >> $L; }
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 taskset -c 24-27 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
SPY="env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7"
gate 4
mkdir -p $OD
g fn_la $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_fix_necks.py $IN $OUT --drc-json $O/fn_la
[ -f $OUT ] || { echo "$(date '+%F %H:%M:%S') no OUT: stop" >> $L; exit 1; }
md5sum $IN $OUT >> $L
gate 4
g drcgate_in  $SPY t/DroneChirp-ECP5/tools/route_drc_gate.py $IN --refill --json $O/drcgate_in.json
g drcgate_out $SPY t/DroneChirp-ECP5/tools/route_drc_gate.py $OUT --refill --base $O/drcgate_in.json --json $O/drcgate_out.json
g pieces_in   $SPY t/DroneChirp-ECP5/tools/route_kicad_pieces.py $IN --refill --json $O/pieces_in.json
g pieces_out  $SPY t/DroneChirp-ECP5/tools/route_kicad_pieces.py $OUT --refill --base $O/pieces_in.json --json $O/pieces_out.json
g cw_la_out_bare $SPY drc_cw.py $OUT $O/drc_la_out_bare.json
g ps_la_out $SPY t/DroneChirp-ECP5/sim/pair_skew.py --name DroneChirp-ECP5 --board $OUT --out $O/ps_la_out.json --gate
g forkgate_la_out $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_neck_gate.py $OUT --all
echo "$(date '+%F %H:%M:%S') run_e done" >> $L
