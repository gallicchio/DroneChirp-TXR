#!/bin/bash
# release_hug.sh RUN DATE [OUT] (pod agent 24, 2026-12-16; DECISIONS 2026-12-16 21:51, ruling 3: "the release hug sets
# [the title block's date] (translate_board.py --date). Approved.")  The release copy of a finished board, from
# finish/f_RUN/16_fields, as the s514 dry run made it, with one DATE for both stamps:
#   1. in/: a copy of 16_fields (its .kicad_pro, .kicad_dru and checks/ too);
#   2. out/: the release silk pass, gen/silk.tidy_silk with DRONECHIRP_SILK_FIX=1 and DRONECHIRP_RELEASE_DATE=DATE (the
#      silk's ident text), un-hugged; copper must be the same as in/ (copper_same), with KiCad DRC and plan_drc on out/;
#   3. hw/: translate_board.py out hw --hug --date DATE (the title block's date), then --verify out hw (nothing but the
#      move, page and title block differs) and --check hw (on the sheet that hugs it);
#   4. the stamps: the title block's date and the silk's ident text both read DATE, and no other YYYY-MM-DD in either;
#   5. silk_audit and silk_audit2 on hw/; tools/rc3/gates.sh on hw/ after cores_ok 4 (GATES=0 skips it, for a test);
#      anchor, analog_ref and mask_dams are read from the un-hugged gates (finish/f_RUN/gates), by the hugged-frame
#      ruling; a render of hw/.
# Every step's result is one line of OUT/done.txt; STAMPS FAIL, a copper difference, or a failed verify/check stops it
# before the gates.  Nothing is written in hardware/ or gen/; the coordinator copies hw/ where the release goes.
# DATE has no default: the release names its own.
# (.new, 2026-12-17 18:2x; the coordinator: the release gen and the release .kicad_pro) the silk pass reads main's gen/silk.py,
# which must be the release gen's b77729ea9c1e (fr5n2's, SILK_FARPAD; relgen/), run with DRONECHIRP_SILK_FARPAD=1 as the finish
# ran it (stops otherwise); out/'s .kicad_pro gets min_connection 0.127 (the finish's boards carry the routed board's 0.0;
# the finish itself stays at 0.0, as tested: fix_necks and neck_gate cover the necks), then KiCad's DRC on in/ (0.0) and
# on out/ (0.127), each through AppRunG (its lock, cores_ok 4, slice 28-31): out/ must give 0 violations of every type and
# 0 unconnected, or it stops before the hug; hw/ takes out/'s .kicad_pro.  Default placement 10f14_q2 (fr5n2's).
R=${1:?RUN, e.g. a24s_r10s514}; DATE=${2:?DATE YYYY-MM-DD}; S=${R#a24s_}
[[ $DATE =~ ^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$ ]] || { echo "DATE must be YYYY-MM-DD, not $DATE"; exit 2; }
M=$HOME/pcbs/DroneChirp-TXR; H=$M/build/rc3/a24s/rc11/silk
O=${3:-$M/build/rc3/a24s/rc11/release/${S}_$DATE}; PL=${PLACEMENT:-tools/rc3/placement_rc3_10f14_q2.json}
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; K="$M/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG kicad-cli"
NET=${NETLIST:-$M/build/rc3/frozen_hw_rc3_11/checks/netlist.net}
export DRONECHIRP_REV=rc3
F=$M/build/rc3/finish/f_$R/16_fields; P=DroneChirp-TXR
mkdir -p $O/in $O/out $O/hw; D=$O/done.txt
echo "$R release copy, DATE $DATE, start $(date '+%F %H:%M')" > $D
stop() { echo "STOPPED: $1" >> $D; echo "ALL $(date +%H:%M)" >> $D; exit 1; }
[ -f $F/$P.kicad_pcb ] || stop "no $F/$P.kicad_pcb"
echo "gen/silk.py $(md5sum < $M/gen/silk.py | cut -c1-12) (the release gen's b77729ea9c1e); netlist $(md5sum < $NET | cut -c1-12)" >> $D
[ "$(md5sum < $M/gen/silk.py | cut -c1-12)" = b77729ea9c1e ] || stop "gen/silk.py is not the release gen's b77729ea9c1e"
# 1. in/
cp $F/$P.kicad_{pcb,pro,dru} $O/in/; cp -r $F/checks $O/in/
echo "in $(md5sum < $O/in/$P.kicad_pcb | cut -c1-12) from $F" >> $D
# 2. out/: the silk pass, un-hugged
DRONECHIRP_SILK_FIX=1 DRONECHIRP_SILK_FARPAD=1 DRONECHIRP_RELEASE_DATE=$DATE OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 nice -n 19 \
  $KP $H/run_silk.py $M/gen $O/in/$P.kicad_pcb $O/out/$P.kicad_pcb $NET > $O/silk_log.txt 2>&1 || stop "silk pass exit $?"
cp -r $F/checks $O/out/
nice -n 19 $KP $H/copper_same.py $O/in/$P.kicad_pcb $O/out/$P.kicad_pcb > $O/copper_in_out.txt 2>&1
c=$?; echo "copper_same in out exit $c: $(tail -1 $O/copper_in_out.txt | cut -c1-120)" >> $D; [ $c = 0 ] || stop "copper differs"
# the release .kicad_pro: min_connection 0.127 in out/ (in/ keeps the finish's 0.0)
python3 - $O/out/$P.kicad_pro > $O/min_connection.txt 2>&1 <<'PY'
import re, sys
p = sys.argv[1]; t = open(p).read()
old = re.findall(r'"min_connection":\s*([0-9.]+)', t)
t2, n = re.subn(r'("min_connection":\s*)[0-9.]+', r'\g<1>0.127', t)
if n != 1:
    print("min_connection: %d entries in %s: not set" % (n, p)); sys.exit(1)
open(p, "w").write(t2)
print("min_connection %s -> 0.127 in out/'s .kicad_pro" % old[0])
PY
c=$?; echo "$(cat $O/min_connection.txt)" >> $D; [ $c = 0 ] || stop "min_connection not set"
DS() { python3 -c "import json,collections,sys; d=json.load(open(sys.argv[1])); v=dict(collections.Counter(x['type'] for x in d['violations'])); u=len(d.get('unconnected_items', [])); print('%s unconnected %d' % (v, u)); sys.exit(0 if not v and u == 0 else 1)" $1; }
for w in in out; do nice -n 19 $K pcb drc --format json --severity-all --units mm -o $O/drc_$w.json $O/$w/$P.kicad_pcb > /dev/null 2>&1; done
echo "drc in (min_connection $(grep -oE '"min_connection": *[0-9.]+' $O/in/$P.kicad_pro | grep -oE '[0-9.]+$')): $(DS $O/drc_in.json 2>&1 | cut -c1-200)" >> $D
o=$(DS $O/drc_out.json 2>&1); c=$?
echo "drc out (min_connection $(grep -oE '"min_connection": *[0-9.]+' $O/out/$P.kicad_pro | grep -oE '[0-9.]+$')): $(echo "$o" | cut -c1-200) -> $([ $c = 0 ] && echo PASS || echo FAIL)" >> $D
[ $c = 0 ] || stop "KiCad DRC on out/ at min_connection 0.127 is not 0 / 0"
( cd $M && nice -n 19 python3 tools/rc3/plan_drc.py $O/out/$P.kicad_pcb --rules $O/out > $O/plan_drc_out.txt 2>&1 )
echo "plan_drc out exit $?: $(head -1 $O/plan_drc_out.txt | cut -c1-120)" >> $D
# 3. hw/: the hug, with the date
rm -f $O/hw/$P.kicad_pcb
( cd $M && nice -n 19 python3 tools/translate_board.py $O/out/$P.kicad_pcb $O/hw/$P.kicad_pcb --hug --date $DATE > $O/hug.txt 2>&1 ) || stop "hug exit $?"
cp $O/out/$P.kicad_{pro,dru} $O/hw/; cp -r $O/out/checks $O/hw/
( cd $M && python3 tools/translate_board.py --verify $O/out/$P.kicad_pcb $O/hw/$P.kicad_pcb > $O/hug_verify.txt 2>&1 ) || stop "verify exit $?"
echo "verify: $(grep -m1 "B is A moved\|differ" $O/hug_verify.txt | cut -c1-120)" >> $D
( cd $M && python3 tools/translate_board.py --check $O/hw/$P.kicad_pcb > $O/hug_check.txt 2>&1 ) || stop "check exit $?"
echo "check: $(head -1 $O/hug_check.txt | cut -c1-160)" >> $D
# 4. the stamps
python3 - $O/hw/$P.kicad_pcb $DATE > $O/stamps.txt 2>&1 <<'PY'
import re, sys
t = open(sys.argv[1]).read(); d = sys.argv[2]
tb = re.search(r'\(title_block\s.*?\(date "([^"]*)"\)', t, re.S)
idt = [m.group(1) for m in re.finditer(r'\(gr_text "([^"]*\d{4}-\d\d-\d\d[^"]*)"', t)]
other = sorted({x for s in idt for x in re.findall(r"\d{4}-\d\d-\d\d", s)} - {d})
ok = tb is not None and tb.group(1) == d and idt and not other
print("title block date %s; silk ident texts with a date %d (%s); other dates %s -> STAMPS %s" % (
    tb.group(1) if tb else None, len(idt), " | ".join(s.replace("\\n", " / ") for s in idt), other or "none", "OK" if ok else "FAIL"))
sys.exit(0 if ok else 1)
PY
s=$?; echo "$(cat $O/stamps.txt | cut -c1-300)" >> $D; [ $s = 0 ] || stop "STAMPS FAIL"
# 5. audits, gates, render
nice -n 19 $KP $M/build/rc3/a24s/rc11/release_dry/silk_audit.py $O/hw/$P.kicad_pcb > $O/silk_audit.txt 2>&1; echo "silk_audit exit $?: $(tail -1 $O/silk_audit.txt | cut -c1-120)" >> $D
nice -n 19 $KP $H/silk_audit2.py $O/hw/$P.kicad_pcb > $O/silk_audit2.txt 2>&1; echo "silk_audit2 exit $?: $(tail -1 $O/silk_audit2.txt | cut -c1-120)" >> $D
if [ "${GATES:-1}" != 0 ]; then
  for i in $(seq 1 240); do bash $M/build/rc3/cores_ok.sh 4 > $O/cores_g.txt 2>&1 && break; timeout 30 tail -f /dev/null; done
  ( cd $M && GATES_TAG=rc3_rel_${S} nice -n 19 bash tools/rc3/gates.sh $O/hw/$P.kicad_pcb $O/gates $PL > $O/gates.log 2>&1 )
  echo "gates.sh (hugged, silked, dated) exit $?; FAIL rows: $(grep -c "FAIL" $O/gates/gate_table.txt 2>/dev/null)" >> $D
else
  echo "gates skipped (GATES=0)" >> $D
fi
( cd $H && nice -n 19 ./render.sh $O/hw/$P.kicad_pcb $O/after > /dev/null 2>&1 ); echo "render exit $?" >> $D
echo "hw $(md5sum < $O/hw/$P.kicad_pcb | cut -c1-12) $O/hw/$P.kicad_pcb" >> $D
echo "ALL $(date +%H:%M)" >> $D
