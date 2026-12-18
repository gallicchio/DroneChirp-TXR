#!/bin/bash
# r1_release.sh (coordinator, 2026-12-18): the real release_hug.sh c00ffb3c4205 run on R1 (finish f_a24s_n2s517r1,
# 16_fields 70758afa0a0c), DATE 2026-12-18, into release/n2s517r1_2026-12-18 (the script's default OUT), with its gates
# (tag rc3_rel_n2s517r1). Every kicad-cli goes through AppRunG (its lock, cores_ok 4). Nice 19.
M=$HOME/pcbs/DroneChirp-TXR; cd $M; Rd=build/rc3/a24s/rc11/release; O=$M/$Rd/n2s517r1_2026-12-18
[ "$(md5sum < $Rd/release_hug.sh | cut -c1-12)" = c00ffb3c4205 ] || { echo "release_hug.sh not c00ffb3c4205"; exit 1; }
[ -e $O ] && { echo "$O exists"; exit 1; }
until bash build/rc3/cores_ok.sh 4 > /dev/null 2>&1; do timeout 30 tail -f /dev/null; done
export KICAD_APPRUN=$M/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
nice -n 19 bash $Rd/release_hug.sh a24s_n2s517r1 2026-12-18 > $Rd/r1_release.out 2>&1; x=$?
echo "release_hug exit $x $(date '+%F %H:%M')" >> $Rd/r1_release.out
