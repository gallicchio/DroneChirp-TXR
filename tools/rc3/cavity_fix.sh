#!/bin/bash
# cavity_fix.sh IN OUT TAG [ROUNDS] -- (the coordinator, 2026-12-11) the finish's "cav" step: sim/pi/cavity.py's flagged
# plane-pair modes, each stitched with ground vias and checked again.
#   1. sim/pi/extract.py and sim/pi/cavity.py on the board (build/pi/pod_cavfix_TAG_rN.json, cavity_pod_cavfix_TAG_rN.*)
#   2. a box round each flagged mode, in board mm (cavity.py's centroids are in board_frame's design frame; the offset is
#      the extract's outline corner): the centroid +- max(3.0, 1.5 x sqrt(extent_mm2)) mm, grown to hold the strongest
#      driving fast via +- 1.5 mm
#   3. tools/rc3/stitch_rc3.py --only cavity with DRONECHIRP_CAVITY_BOXES set to those boxes (a ground via within
#      DRONECHIRP_CAVITY_MM, default here 2.0 mm, of every point; 0.85 mm off every fast via; 0.5 mm off other nets'
#      F/B zones), then back to 1, up to ROUNDS (default 2) stitch rounds.
# dry5 (9e, under Q501's drain pour) and dry6b_zt2s1 (In2-In4 by SQ_P, In3-In4 by INJ0_N) are why: a closure step moves
# copper and the flags move with it, so a fixed box per board does not keep up.
# Prints one line per round ("cavity_fix: round N: F modes flagged: ...") and the last: "cavity_fix: F modes flagged
# left -> OUT".  Exit 0 none left, 1 some left (OUT is still written: the stitched board), 2 a tool error.
set -u
IN=$(readlink -f "$1"); OUT=$2; T=$3; ROUNDS=${4:-2}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
PY=${PI_PYTHON:-$HOME/.local/micromamba/envs/em/bin/python}
KP=${KICAD_PYTHON:-"$HOME/.local/kicad10/AppDir/AppRun python3.11"}
export DRONECHIRP_REV=${DRONECHIRP_REV:-rc3} OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
W=$(dirname "$(readlink -f "$OUT")")/cavfix; mkdir -p "$W"
cur=$IN
measure() {   # measure BOARD N -> $W/flags_N.txt (the boxes, one per line, or empty)
  local b=$1 n=$2 tg=cavfix_${T}_r$2
  $KP sim/pi/extract.py "$b" build/pi/pod_$tg.json > "$W/extract_r$n.log" 2>&1 || { echo "cavity_fix: extract failed (see $W/extract_r$n.log)"; exit 2; }
  nice -n 5 $PY sim/pi/cavity.py --board pod --pcb-json build/pi/pod_$tg.json --tag $tg --plots "$W" > "$W/cavity_r$n.log" 2>&1 \
    || { echo "cavity_fix: cavity.py failed (see $W/cavity_r$n.log)"; exit 2; }
  python3 - build/pi/pod_$tg.json build/pi/cavity_pod_$tg.json "$W/flags_r$n.txt" <<'EOF' || exit 2
import json, math, sys
pts = [p for ring in json.load(open(sys.argv[1]))["outline"] for poly in ring for p in poly]
ox, oy = min(p[0] for p in pts), min(p[1] for p in pts)
out = []
for c in json.load(open(sys.argv[2]))["cavities"]:
    for f in c.get("flags") or []:
        cx, cy = f["centroid"][0] - ox, f["centroid"][1] - oy
        h = max(3.0, 1.5 * math.sqrt(f.get("extent_mm2", 0.0)))
        x0, y0, x1, y1 = cx - h, cy - h, cx + h, cy + h
        sv = f.get("strongest_fast_vias") or []
        if sv:
            vx, vy = sv[0][2][0] - ox, sv[0][2][1] - oy
            x0, y0, x1, y1 = min(x0, vx - 1.5), min(y0, vy - 1.5), max(x1, vx + 1.5), max(y1, vy + 1.5)
        out.append("%.1f,%.1f,%.1f,%.1f %s %.3f GHz %.1f mm2 by %s" % (x0, y0, x1, y1, c["cavity"], f["f_ghz"],
                   f.get("extent_mm2", 0.0), sv[0][0] if sv else "-"))
open(sys.argv[3], "w").write("".join(l + "\n" for l in out))
EOF
}
for r in $(seq 0 "$ROUNDS"); do
  measure "$cur" $r
  nf=$(grep -c . "$W/flags_r$r.txt")
  echo "cavity_fix: round $r: $nf modes flagged$( [ "$nf" -gt 0 ] && echo ': '$(cut -d' ' -f2- "$W/flags_r$r.txt" | tr '\n' ';'))"
  [ "$nf" -eq 0 ] && break
  [ "$r" -eq "$ROUNDS" ] && break
  BOXES=$(cut -d' ' -f1 "$W/flags_r$r.txt" | paste -sd';')
  nxt=$W/r$((r + 1))/$(basename "$OUT"); mkdir -p "$(dirname "$nxt")"
  DRONECHIRP_CAVITY_BOXES="$BOXES" DRONECHIRP_CAVITY_MM=${DRONECHIRP_CAVITY_MM:-2.0} \
    nice -n 15 $KP tools/rc3/stitch_rc3.py "$cur" "$nxt" --only cavity > "$W/stitch_r$((r + 1)).log" 2>&1
  [ -f "$nxt" ] || { echo "cavity_fix: stitch wrote no board (see $W/stitch_r$((r + 1)).log)"; exit 2; }
  grep "^stitch_rc3: cavity" "$W/stitch_r$((r + 1)).log" | cut -c1-200
  cur=$nxt
done
if [ "$cur" != "$(readlink -f "$OUT")" ]; then
  for e in kicad_pcb kicad_pro kicad_dru; do cp "${cur%.kicad_pcb}.$e" "${OUT%.kicad_pcb}.$e" 2>/dev/null; done
fi
for f in build/pi/pod_cavfix_${T}_r*.json; do rm -f "$f"; done
echo "cavity_fix: $nf modes flagged left -> $OUT"
[ "$nf" -eq 0 ]
