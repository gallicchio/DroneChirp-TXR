#!/bin/bash
# pc.sh NAME PCB CORE (E13, copied for E15 and E16, pod agent 24; a copy of e11/pc.sh): pcb_check --placement on a copy of PCB in e13/boards/NAME,
# with the run's .kicad_pro/.kicad_dru and 30143d8's frozen_hw_rp18 schematics, lib tables and lib/ copied (no symlinks);
# pcb_check from e13/gt (git archive 30143d8, as e11/gt) under guard.py (no write outside e13).  kicad-cli through AppRunG
# (its lock: one at a time).  Output out/pc_NAME.txt; the .kicad_pcb copy is removed after.
E=$(cd "$(dirname "$0")" && pwd); n=$1; src=$2; core=${3:-23}; D=$E/boards/$n; mkdir -p $D $E/out
S=$E/gt/build/frozen_hw_rp18
cp -p "$src" $D/DroneChirp-ECP5.kicad_pcb
sd=$(dirname "$src"); cp -p $sd/DroneChirp-ECP5.kicad_pro $sd/DroneChirp-ECP5.kicad_dru $D/
for f in $S/*.kicad_sch; do b=$(basename $f); [ "$b" = DroneChirp-ECP5.kicad_sch ] || cp -p $f $D/; done
cp -p $S/DroneChirp-ECP5.kicad_sch $S/fp-lib-table $S/sym-lib-table $D/; rm -rf "${D:?}/lib"; cp -rp $S/lib $D/lib
md5sum < $D/DroneChirp-ECP5.kicad_pcb | cut -c1-12 > $D/pcb_md5.txt
cd $E
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=$core \
    KICAD_APPRUN=$E/AppRunG \
    DRONECHIRP_LAYERS=8 nice -n 19 taskset -c $core env -u PYTHONHOME -u PYTHONPATH python3 $E/guard.py $E gt/tools/pcb_check.py \
    --placement --board boards/$n/DroneChirp-ECP5.kicad_pcb --list items_not_allowed --max 20 > out/pc_$n.txt 2>&1
_rc=$?
echo "pc.sh $n exit $_rc; pcb $(cat $D/pcb_md5.txt) ($src); guard refusals $(grep -c 'GUARD' out/pc_$n.txt)" >> out/pc_$n.txt
rm -f "${D:?}/DroneChirp-ECP5.kicad_pcb"; rm -rf "${D:?}/lib"
tail -1 out/pc_$n.txt
