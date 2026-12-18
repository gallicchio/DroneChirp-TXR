#!/bin/bash
# e7run_i.sh (E7, agent 23f, 2026-12-18): the final tools' readings.  Phase 1 (4 cores): route_neck_gate --all on the two
# pod boards (the identity test against run_d's pod readings) and on la12q_v6h and c3s1.  Phase 2 (cores 24-27):
# route_fix_necks on la12q_v6h -> fix/la12q_v6h_fn3 and its checks against run_e's IN readings; KiCad's DRC with the
# release rules gen/project.py would write (prj/after) on IN, OUT and c3s1; the zone fill hashed under those rules.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_i.log; O=$E7/out; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27
export KICAD_APPRUN=$E7/AppRunG
S514=$M/build/rc3/finish/f_a24s_r10s514/16_fields/DroneChirp-TXR.kicad_pcb
R1=$M/build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw/DroneChirp-TXR.kicad_pcb
IN=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb
OD=$E7/fix/la12q_v6h_fn3; OUT=$OD/DroneChirp-ECP5.kicad_pcb; RD=$E7/prj/after/DroneChirp-ECP5.kicad_dru
GATE=t/DroneChirp-ECP5/tools/route_neck_gate.py
echo "$(date '+%F %H:%M:%S') run_i start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
gate() { until bash $M/build/rc3/cores_ok.sh $1 > $E7/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E7/cores.txt)" >> $L; }
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
p() { local n=$1; shift; g $n taskset -c 24-27 "$@"; }
SPY="env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7"
gate 4
g fgate3_s514 $KPY $E7/guard.py $E7 $GATE $S514 --all &
g fgate3_r1 $KPY $E7/guard.py $E7 $GATE $R1 --all &
g fgate3_la $KPY $E7/guard.py $E7 $GATE $IN --all &
g fgate3_c3 $KPY $E7/guard.py $E7 $GATE $C3 --all &
wait
gate 4
mkdir -p $OD
p fn3_la $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_fix_necks.py $IN $OUT --drc-json $O/fn3_la
[ -f $OUT ] || { echo "$(date '+%F %H:%M:%S') no OUT: stop" >> $L; exit 1; }
md5sum $IN $OUT >> $L
gate 4
p drcgate_out3 $SPY t/DroneChirp-ECP5/tools/route_drc_gate.py $OUT --refill --base $O/drcgate_in.json --json $O/drcgate_out3.json
p pieces_out3  $SPY t/DroneChirp-ECP5/tools/route_kicad_pieces.py $OUT --refill --base $O/pieces_in.json --json $O/pieces_out3.json
p cw_rel_in    $SPY drc_cw.py $IN $O/drc_rel_in.json --dru $RD
p cw_rel_out3  $SPY drc_cw.py $OUT $O/drc_rel_out3.json --dru $RD
p cw_rel_c3    $SPY drc_cw.py $C3 $O/drc_rel_c3.json --dru $RD
p cw_bare_out3 $SPY drc_cw.py $OUT $O/drc_bare_out3.json
p ps_la_out3   $SPY t/DroneChirp-ECP5/sim/pair_skew.py --name DroneChirp-ECP5 --board $OUT --out $O/ps_la_out3.json --gate
p fill_rel_in  $KPY $E7/guard.py $E7 fillhash.py $IN --min 0.127 --dru $RD
p fgate3_la_out $KPY $E7/guard.py $E7 $GATE $OUT --all
echo "$(date '+%F %H:%M:%S') run_i done" >> $L
