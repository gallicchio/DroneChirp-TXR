#!/bin/bash
# sheet_verify.sh OLD NEW [TAG] -- (Pod agent 8, 2026-12-01) prove that NEW is OLD moved on its sheet and nothing else:
# the table behind recipe row 15 (docs/LAYOUT.md).  OLD and NEW are .kicad_pcb files with their .kicad_pro/.kicad_dru
# beside them (OLD: e.g. build/podfix/rc2_1/, RC2.1 as frozen).  Everything is written under build/sheet_verify/TAG/;
# neither board, nothing in hardware/ and no tracked file is touched.  One line per check; exit 1 if any fails.
#   1 translate_board.py --verify            every position moved by one vector, nothing else differs
#   2 translate_board.py --check             NEW sits on the sheet that hugs it
#   3 DRC with schematic parity              parity.sh against the committed sheets (git HEAD), and today's
#   4 sim/pair_skew.py --gate                both pass, and the tables are the same
#   5 make_release's exports                 Gerbers, drill, placement list: the same but for date/revision headers
#   6 the same in page coordinates           every Gerber point is off by the vector (y up)
#   7 the tools' own readings                close4_dump, heater_tj_dump, bridge_copper, sim/pi/extract.py: same bytes
#   8 bank_diff over the whole board         0 items and 0 mm2 differ
#   9 sim/em_region, GNSS lane 0             the model's geometry XML is byte-identical
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); OLD=$(readlink -f $1); NEW=$(readlink -f $2); T=${3:-run}
W=$M/build/sheet_verify/$T; rm -rf $W; mkdir -p $W/old $W/new $W/sch; cd $M
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; K="$HOME/.local/kicad10/AppDir/AppRun kicad-cli"
PY=~/.local/micromamba/envs/em/bin/python; FAIL=0
row() { printf '  %-4s %-34s %s\n' "$1" "$2" "$3"; [ "$1" = FAIL ] && FAIL=1; return 0; }
for s in old new; do                      # staged copies: kicad-cli and the caches write beside a board
    B=$OLD; [ $s = new ] && B=$NEW
    cp $B $W/$s/DroneChirp-TXR.kicad_pcb
    for e in kicad_pro kicad_dru; do cp ${B%.kicad_pcb}.$e $W/$s/DroneChirp-TXR.$e; done
done
A=$W/old/DroneChirp-TXR.kicad_pcb; B=$W/new/DroneChirp-TXR.kicad_pcb
echo "sheet_verify: $(md5sum < $OLD | cut -c1-12) -> $(md5sum < $NEW | cut -c1-12)  ($(python3 tools/board_frame.py $B | tail -1 | sed 's/^ *//'))"
# 1, 2
python3 tools/translate_board.py --verify $A $B > $W/verify.txt 2>&1 && row ok "1 a pure move" "$(head -1 $W/verify.txt | sed 's/^ *//' | cut -c1-150)" || row FAIL "1 a pure move" "$(tail -1 $W/verify.txt)"
python3 tools/translate_board.py --check $B > $W/check.txt 2>&1 && row ok "2 on the sheet that hugs it" "$(sed 's/.*is on //; s/; the sheet.*//' $W/check.txt)" || row FAIL "2 on the sheet that hugs it" "$(cat $W/check.txt | cut -c1-200)"
# 3
for f in $(git ls-files 'hardware/*.kicad_sch'); do git show HEAD:$f > $W/sch/$(basename $f); done
d1=$(bash tools/podfix/parity.sh $B sv_${T}_head $W/sch 2>&1 | grep '^DRC'); d2=$(bash tools/podfix/parity.sh $B sv_${T}_now 2>&1 | grep '^DRC')
case "$d1" in *"0 items (0 violations, 0 unconnected, 0 parity); 0 copper"*) row ok "3 DRC, the committed sheets" "$d1";; *) row FAIL "3 DRC, the committed sheets" "$d1";; esac
case "$d2" in *"0 items (0 violations, 0 unconnected, 0 parity); 0 copper"*) row ok "3 DRC, today's sheets" "$d2";; *) row FAIL "3 DRC, today's sheets (another agent may be writing them)" "$d2";; esac
# 4
for s in old new; do python3 sim/pair_skew.py --board $W/$s/DroneChirp-TXR.kicad_pcb --out $W/$s/ps.json --gate > $W/$s/ps.txt 2>&1; echo $? > $W/$s/ps.rc; done
if [ "$(cat $W/old/ps.rc)$(cat $W/new/ps.rc)" = 00 ] && diff -q <(sed 1d $W/old/ps.txt | grep -v '^wrote') <(sed 1d $W/new/ps.txt | grep -v '^wrote') > /dev/null; then
    row ok "4 pair_skew" "$(grep 'pairs and sums measured' $W/new/ps.txt | cut -c1-80); the two tables are identical"
else row FAIL "4 pair_skew" "exit $(cat $W/old/ps.rc)/$(cat $W/new/ps.rc); $(grep 'pairs and sums measured' $W/new/ps.txt | cut -c1-120)"; fi
# 5, 6
L="F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
for s in old new; do
    P=$W/$s/DroneChirp-TXR.kicad_pcb; mkdir -p $W/$s/g $W/$s/abs
    { $K pcb export gerbers --layers "$L" --use-drill-file-origin -o $W/$s/g/ $P
      $K pcb export drill --format excellon --excellon-separate-th --drill-origin plot --excellon-units mm -o $W/$s/g/ $P
      $K pcb export pos --format csv --units mm --side both --use-drill-file-origin -o $W/$s/pos.csv $P
      $K pcb export gerbers --layers "F.Cu,B.Cu,Edge.Cuts" -o $W/$s/abs/ $P; } > $W/$s/export.log 2>&1
done
H='CreationDate\|TF.ProjectId\|^G04 Created by\|; DRILL file\|"Revision"'
n=0; nf=0; for f in $W/old/g/*; do nf=$((nf+1)); n=$((n + $(diff <(grep -v "$H" $f) <(grep -v "$H" $W/new/g/$(basename $f)) | wc -l))); done
if [ $n = 0 ] && [ $nf = 16 ] && cmp -s $W/old/pos.csv $W/new/pos.csv; then row ok "5 Gerbers, drill, placement" "$nf files and $(($(wc -l < $W/new/pos.csv) - 1)) placements: 0 lines differ but the date and revision headers"
else row FAIL "5 Gerbers, drill, placement" "$n differing lines in $nf files; placement list $(cmp -s $W/old/pos.csv $W/new/pos.csv && echo same || echo DIFFERS)"; fi
off=$(python3 - $W <<'PY'
import re, sys, glob, os
W = sys.argv[1]; offs = set(); n = other = 0
for a in sorted(glob.glob(W + "/old/abs/*.g*")):
    if a.endswith(".gbrjob"): continue
    A = open(a).read().split("\n"); B = open(W + "/new/abs/" + os.path.basename(a)).read().split("\n")
    if len(A) != len(B): other += 1; continue
    for x, y in zip(A, B):
        if x == y: continue
        p = re.fullmatch(r"X(-?\d+)Y(-?\d+)(I-?\d+J-?\d+)?(D0[123])\*", x); q = re.fullmatch(r"X(-?\d+)Y(-?\d+)(I-?\d+J-?\d+)?(D0[123])\*", y)
        if p and q and p.group(3, 4) == q.group(3, 4): offs.add((int(q.group(1)) - int(p.group(1)), int(q.group(2)) - int(p.group(2)))); n += 1
        elif not re.search("CreationDate|ProjectId|Created by", x): other += 1
print("%d points, offsets %s mm, %d other lines" % (n, sorted((dx / 1e6, dy / 1e6) for dx, dy in offs), other))
PY
)
case "$off" in *"offsets [("*")] mm, 0 other lines") row ok "6 the same, in page coordinates" "$off";; *) row FAIL "6 the same, in page coordinates" "$off";; esac
# 7
for s in old new; do
    P=$W/$s/DroneChirp-TXR.kicad_pcb
    { $KP tools/podfix/close4_dump.py $P $W/$s/geom.json; $KP tools/podfix/heater_tj_dump.py $P $W/$s/tj_dump.json
      $KP tools/podfix/bridge_copper.py $P $W/$s/bridges.json; $KP sim/pi/extract.py $P $W/$s/pi.json; } > $W/$s/dumps.log 2>&1
    sed -i 's#"pcb": "[^"]*"#"pcb": "X"#' $W/$s/pi.json
done
bad=""; for f in geom.json tj_dump.json bridges.json pi.json; do cmp -s $W/old/$f $W/new/$f || bad="$bad $f"; done
[ -z "$bad" ] && row ok "7 the tools' own readings" "close4_dump, heater_tj_dump, bridge_copper, sim/pi/extract.py: byte-identical" || row FAIL "7 the tools' own readings" "differ:$bad"
# 8
$KP tools/podfix/bank_diff.py $A $B 0 0 80 155.5 --fills 2>&1 | grep -v "swig\|Debug" > $W/bank_diff.txt
bd=$(head -1 $W/bank_diff.txt); fd=$(awk 'NF>=6 && ($(NF-1)+0 != 0 || $NF+0 != 0) && $1 ~ /Cu$/' $W/bank_diff.txt | wc -l)
case "$bd" in *"; 0 only in the old, 0 only in the new") [ $fd = 0 ] && row ok "8 bank_diff, the whole board" "$(echo $bd | sed 's/^region[^:]*: //'); every fill 0.00 mm2 apart" || row FAIL "8 bank_diff" "$fd fills differ";; *) row FAIL "8 bank_diff" "$bd";; esac
# 9
for s in old new; do EM_SCRATCH=$W/$s/em $PY sim/em_region/strip_iso.py gnss --board $W/$s/DroneChirp-TXR.kicad_pcb --setup-only --tag sv > $W/$s/em.log 2>&1; done
if cmp -s $W/old/em/emr_sv_p1/model.xml $W/new/em/emr_sv_p1/model.xml; then row ok "9 em_region, GNSS lane 0" "model.xml byte-identical, $(stat -c %s $W/new/em/emr_sv_p1/model.xml) bytes ($(grep -o '[0-9]* x [0-9]* x [0-9]* = [0-9.]* M cells' $W/new/em.log | head -1))"
else row FAIL "9 em_region, GNSS lane 0" "model.xml differs or is missing"; fi
rm -rf $W/old/em $W/new/em $W/old/g $W/new/g $W/old/abs $W/new/abs $W/*/DroneChirp-TXR.kicad_pcb.pkl
[ $FAIL = 0 ] && echo "sheet_verify: every check passes" || echo "sheet_verify: FAILED"
exit $FAIL
