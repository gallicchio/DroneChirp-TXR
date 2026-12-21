#!/bin/bash
# apply_r10.sh LINE NAME SRC SEED GEN=DIR [NETS] [VAR=VALUE ...] -- (pod agent 24, 2026-12-11) RC3 netlist revision 10
# (the on-board GNSS splitters, the antenna bias, the UBLOX jacks J703/J803) applied to a closed RC3 board of either line,
# as one rework step (tools/rc3/rework.sh, RC3_NL=10) in build/rc3/runs/NAME:
#   LINE  9e or 9f: the placement tools/rc3/placement_rc3_10e.json or 10f.json (tools/rc3/place_r10.py wrote both from
#         gen/rc3_split.py; they are the same rows today: revision 10 takes 9f's Q501 site on both lines, the
#         coordinator's ruling of 2026-12-11, so on the 9e line Q501 and C836 move with it).
#   GEN   the line's own gen copy, the one SRC was built from: build/rc3/a23/gen_zt_tx1 for the zt boards (9e line),
#         agent 23's build/rc3/a23/gen_g101* for 9f's.  It is copied to build/rc3/gen_r10/NAME and made revision 10's
#         there by tools/rc3/r10_gen.py (never DIR itself).  On a 9e copy that includes the Q501 move's code (R803's
#         ground via, C827's escape, Q501's pour, the RX1 / LOOP1 / REFCLK lanes planned round it: rc3_lanes.json
#         q501_9f); on both, P2C_CLK's revision-10 row (rc3_lanes.json r10).
#   SRC   the closed board (its .kicad_pro and .kicad_dru beside it); read only.
#   NETS  the nets named for re-routing (comma list, 15 at most: rework.sh).  Default: TX0_P,TX0_N (TX0's trombones lay
#         where the limiter and the BU parts now stand) and P2C_CLK_P,P2C_CLK_N (its revision-10 lane); on the 9e line
#         also RX1_P,RX1_N,LOOP1_P,LOOP1_N,REFCLK_P,REFCLK_N (their lanes planned round 9f's Q501).  A lane whose plan
#         changed must be named: rework.sh runs DRONECHIRP_REWORK_ONLY=1, so an unnamed pair keeps SRC's copper beside
#         the new lane's, and the pair router joins SRC's leftover pieces (the first dry runs, 2026-12-11 13:40).
#         Every net of a new or moved pad, and every net with copper meeting the new plan, is re-routed besides
#         (gen/rework.py); the run's log lists them ("rework: ...").
#   VAR=VALUE  passed to the rework (rework.sh).  The rails are ripped by default (DRONECHIRP_REWORK_KEEP_RAILS unset).
#         KEEP_RAILS=auto came out 4 nets better at import on the 9f dry runs (2026-12-11, the old bias cluster: f3 68
#         nets touched, 46 in pieces, against f2's 72 and 50).  But a kept rail's planned items that SRC lacks are
#         dropped unless they lie within 1.5 mm of a moved pad, and on revision 10 that drops one of the bias
#         skeleton's +5V vias (lane 0, (10.3, 46.55)).  So the default stays the rip; DRONECHIRP_REWORK_KEEP_RAILS=auto
#         is the option.
# Afterwards: tools/rc3/gates.sh build/rc3/runs/NAME/hardware/DroneChirp-TXR.kicad_pcb OUTDIR
# tools/rc3/placement_rc3_10e.json, tools/podfix/thermal_gate.sh and heater_tj.sh with that placement.
set -eu
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
LINE=$1; N=$2; SRC=$(readlink -f "$3"); SEED=$4; shift 4
NETS=""
GEN=""; REST=()
for a in "$@"; do
  case $a in
    GEN=*) GEN=$(readlink -f "${a#GEN=}") ;;
    *=*) REST+=("$a") ;;
    *) NETS=$a ;;
  esac
done
case $LINE in 9e) PT=10e ;; 9f) PT=10f ;; *) echo "apply_r10.sh: LINE is 9e or 9f"; exit 2 ;; esac
# (2026-12-12) R10_PT=NAME: tools/rc3/placement_rc3_NAME.json instead (10f6: place_r10.py 9f on placement 9f as of
# g10.6, C836 / R395 0.10-0.15 mm east of where 10f has them); unset, 10e / 10f as above
[ -n "${R10_PT:-}" ] && PT=$R10_PT
if [ -z "$NETS" ]; then
  NETS=TX0_P,TX0_N,P2C_CLK_P,P2C_CLK_N
  [ "$LINE" = 9e ] && NETS=$NETS,RX1_P,RX1_N,LOOP1_P,LOOP1_N,REFCLK_P,REFCLK_N
fi
[ -n "$GEN" ] && [ -f "$GEN/lanes.py" ] || { echo "apply_r10.sh: GEN=DIR (the line's gen copy) is required"; exit 2; }
[ -f $M/tools/rc3/placement_rc3_$PT.json ] || { echo "apply_r10.sh: no tools/rc3/placement_rc3_$PT.json (tools/rc3/place_r10.py)"; exit 2; }
G=$M/build/rc3/gen_r10/$N
[ -e "$G" ] && { echo "apply_r10.sh: $G exists (remove it or pick another name)"; exit 1; }
mkdir -p "$G"; cp -p "$GEN"/*.py "$GEN"/*.json "$G"/
# (pod agent 24, 2026-12-12; the west bulge) DRONECHIRP_BULGE_W=W, on the command line or in the environment, reaches
# both r10_gen.py (which moves the copy's plan into the bulged frame) and the build (gen/outline.py reads it at import);
# a placement with the bulge's moved parts goes with it (R10_PT=10g).  Unset or 0: as before.
BW=${DRONECHIRP_BULGE_W:-}
for a in "${REST[@]}"; do case $a in DRONECHIRP_BULGE_W=*) BW=${a#DRONECHIRP_BULGE_W=} ;; esac; done
if [ -n "$BW" ] && [ "$BW" != 0 ]; then
  case " ${REST[*]-} " in *" DRONECHIRP_BULGE_W="*) ;; *) REST+=("DRONECHIRP_BULGE_W=$BW") ;; esac
  case $PT in 10e|10f) echo "apply_r10.sh: DRONECHIRP_BULGE_W=$BW with placement $PT (not the bulge's: set R10_PT, e.g. 10g)"; exit 2 ;; esac
  DRONECHIRP_BULGE_W=$BW python3 $M/tools/rc3/r10_gen.py "$G" || { echo "apply_r10.sh: r10_gen.py failed"; exit 1; }
else
  python3 $M/tools/rc3/r10_gen.py "$G"
fi
grep -q '"(57.7, 48.42)"\|(57.7, 48.42)' "$G/revb_plan.py" || { echo "apply_r10.sh: $G lacks the Q501 move's code"; exit 1; }
# both lines' closure recipe (a24_zt4s2's run.sh, a23f_d1s191's): a VAR given on the command line wins
# (2026-12-12, f8 / e8) the line and SRC for gen/rc3_split's closure rows (rc3_split_close.json, per line)
for kv in DRONECHIRP_TROM_HMAX=6.3 DRONECHIRP_NEGOTIATE=1 DRONECHIRP_HALO=1 DRONECHIRP_ANALOG_OUTER=1 \
          DRONECHIRP_R10_LINE=$LINE DRONECHIRP_REWORK_SRC_MD5=$(md5sum < "$SRC" | cut -c1-12); do
  case " ${REST[*]-} " in *" ${kv%%=*}="*) ;; *) REST+=("$kv") ;; esac
done
echo "apply_r10.sh: $LINE line, SRC $SRC, GEN $GEN (copy $G), rip $NETS, placement_rc3_$PT.json, ${REST[*]}"
RC3_NL=10 bash $M/tools/rc3/rework.sh "$N" "$SRC" "$SEED" "$NETS" "$PT" "GEN=$G" "${REST[@]}"
