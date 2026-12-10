#!/bin/bash
# moved_board.sh BOARD TAG -- (Pod layout agent 22, 2026-12-10) the zt line's moved rows against g8b, as run on zt91 and
# zv93: the planned nets the board re-routed (plan_rows.py against c15h_s13, the g8 full build the line started from:
# 2 or more of g8b's row items fewer), their copper frozen as rows (net_rows.py) into a copy of g8b, then moved_rows.py
# against pb12's plan board.  Writes build/rc3/a22/{rows,slow,moved}_TAG.* ; s6_list.py takes moved_TAG.json=zt-line.
set -eu
cd "$(dirname "$(readlink -f "$0")")/../../.."
B=$1; T=$2; O=build/rc3/a22; K="$HOME/.local/kicad10/AppDir/AppRun python3.11"
python3 tools/rc3/plan_rows.py $B build/rc3/rc3_slow_g8b.json build/rc3/rc3_slow_g9.json --json $O/rows_$T.json > /dev/null 2>&1
[ -f $O/rows_c15h_s13.json ] || python3 tools/rc3/plan_rows.py build/rc3/runs/c15h_s13/hardware/DroneChirp-TXR.kicad_pcb \
    build/rc3/rc3_slow_g8b.json build/rc3/rc3_slow_g9.json --json $O/rows_c15h_s13.json > /dev/null 2>&1
NETS=$(python3 -c "
import json
z=json.load(open('$O/rows_$T.json'))['nets']; c=json.load(open('$O/rows_c15h_s13.json'))['nets']
g=json.load(open('build/rc3/rc3_slow_g8b.json'))['nets']
k=lambda d,n: d[n]['common'][0]+d[n]['old_only'][0]
print(','.join(n for n in g if k(c,n)-k(z,n)>=2))")
echo "re-routed planned nets: $NETS"
$K tools/rc3/net_rows.py $B "$NETS" --out $O/netrows_$T.json > /dev/null 2>&1
python3 -c "
import json
g=json.load(open('build/rc3/rc3_slow_g8b.json')); r=json.load(open('$O/netrows_$T.json'))
for n in '$NETS'.split(','): g['nets'].setdefault(n,{})['rows']=r.get(n,[])
json.dump(g,open('$O/slow_${T}_copper.json','w'))"
python3 tools/rc3/moved_rows.py build/rc3/rc3_slow_g8b.json $O/slow_${T}_copper.json build/rc3/runs/pb12/rails.kicad_pcb $B \
    --nets "$NETS" --json $O/moved_$T.json > $O/moved_$T.txt 2>&1 || true
tail -1 $O/moved_$T.txt
