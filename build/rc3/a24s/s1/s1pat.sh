#!/bin/bash
# s1pat.sh NAME PATCH (S1, agent 23f, 2026-12-18): a fresh tree NAME (mktree.sh), PATCH applied (patch -p1), then
# s1ctl.sh's pipeline with the patched rebuild's netlist; then the identity comparisons against the control tree.
cd ~/pcbs/DroneChirp-TXR; M=$PWD; S1=$M/build/rc3/a24s/s1; N=$1; P=$2; T=$S1/$N; L=$S1/$N.cmp.txt
bash $S1/mktree.sh $N > $S1/$N.mktree.txt 2>&1 || { echo "mktree failed" > $L; exit 1; }
(cd $T && patch -p1 --no-backup-if-mismatch < $P) > $S1/$N.patch.txt 2>&1; _rc=$?
echo "$(date '+%F %H:%M:%S') patch $(md5sum < $P | cut -c1-12) applied exit $_rc: $(tr '\n' ' ' < $S1/$N.patch.txt)" > $L
[ $_rc = 0 ] || exit 1
cp -p $S1/tree/tools/jlc_cache.json $T/tools/jlc_cache.json
bash $S1/s1ctl.sh $N $T/build/rc3/frozen_hw_rc3_11/checks/netlist.net
cat $S1/$N.log >> $L
echo "== netlist fields: control rebuild vs patched rebuild" >> $L
python3 $S1/nlfields.py $S1/tree/build/rc3/frozen_hw_rc3_11/checks/netlist.net $T/build/rc3/frozen_hw_rc3_11/checks/netlist.net >> $L 2>&1; echo "nlfields exit $?" >> $L
echo "== board fields: control board vs patched board (KiCad)" >> $L
(cd $M && nice -n 19 $HOME/.local/kicad10/AppDir/AppRun python3.11 $S1/boardfields.py $S1/tree/hardware/DroneChirp-TXR.kicad_pcb $T/hardware/DroneChirp-TXR.kicad_pcb >> $L 2>&1); echo "boardfields exit $?" >> $L
echo "== release outputs: control tree vs patched tree" >> $L
for f in $(cd $S1/tree/mfg/release && ls); do
  [ -d $S1/tree/mfg/release/$f ] && continue
  if [ -f $T/mfg/release/$f ]; then cmp -s $S1/tree/mfg/release/$f $T/mfg/release/$f && echo "  $f: same" >> $L || { echo "  $f: DIFF" >> $L; diff $S1/tree/mfg/release/$f $T/mfg/release/$f | grep '^[<>]' | cut -c1-260 | head -40 | sed 's/^/      /' >> $L; }; else echo "  $f: missing" >> $L; fi
done
echo "== gerbers: control vs patched, creation dates dropped" >> $L
diff <(cd $S1/tree/mfg/release/gerbers && for f in *; do echo "$f $(grep -v 'CreationDate\|^; DRILL file KiCad\|^G04 Created by KiCad' $f | md5sum | cut -c1-12)"; done) <(cd $T/mfg/release/gerbers && for f in *; do echo "$f $(grep -v 'CreationDate\|^; DRILL file KiCad\|^G04 Created by KiCad' $f | md5sum | cut -c1-12)"; done) >> $L 2>&1 && echo "  gerbers: same but for creation dates ($(ls $T/mfg/release/gerbers | wc -l) files)" >> $L
echo "$(date '+%F %H:%M:%S') s1pat done" >> $L
