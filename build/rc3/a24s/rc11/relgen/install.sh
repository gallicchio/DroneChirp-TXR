#!/bin/bash
# install.sh (pod agent 24, 2026-12-17 18:2x; for the coordinator to run, not run by me): the release gen into main's gen/
# by mv, file by file: each of MANIFEST.txt's 9 files is copied to gen/F.relgen.new beside its target, checked against
# files.md5, then moved over gen/F.  Refuses (changes nothing) unless every target is still MANIFEST's "main now" md5.
# Then check_relgen.sh.  project.py and tidy.py are not touched.
M=$HOME/pcbs/DroneChirp-TXR; cd $M; G=build/rc3/a24s/rc11/relgen
FILES="lanes.py placement.py rc3_lanes.json rc3_place.py rc3_slow.json revb_plan.py routing.py silk.py tune.py"
m() { md5sum < $1 | cut -c1-12; }
bad=0
for f in $FILES; do
  want=$(awk -v f=$f '$1==f {print $2}' $G/MANIFEST.txt); [ "$(m gen/$f)" = "$want" ] || { echo "gen/$f is $(m gen/$f), not MANIFEST's $want"; bad=1; }
done
( cd $G/files/gen && md5sum -c --quiet ../../files.md5 ) || { echo "relgen/files changed against files.md5"; bad=1; }
[ $bad = 0 ] || { echo "install.sh: nothing installed"; exit 1; }
for f in $FILES; do cp -p $G/files/gen/$f gen/$f.relgen.new && [ "$(m gen/$f.relgen.new)" = "$(m $G/files/gen/$f)" ] && mv gen/$f.relgen.new gen/$f || { echo "install.sh: $f failed"; exit 1; }; done
echo "install.sh: 9 files installed $(date +%H:%M)"; bash $G/check_relgen.sh
