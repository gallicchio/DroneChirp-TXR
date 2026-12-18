#!/bin/bash
# mktree.sh (E7, agent 23f, 2026-12-18): an isolated copy of the ECP5 repo (HEAD f905d1d) for the neck tools, no symlink:
# gen/, tools/ (without the 289 MB jlc_cache.json), sim/ (but __pycache__), hardware/, build/'s top-level files under
# 2 MB and build/trials/la12q_v6h/.  Named DroneChirp-ECP5 so pair_skew's board name is the ECP5's.  Nothing is written
# in ~/pcbs/DroneChirp-ECP5.
set -e
R=~/pcbs/DroneChirp-ECP5; T=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7/t/DroneChirp-ECP5
[ -e "$T" ] && { echo "$T exists"; exit 1; }
[ "$(git -C $R rev-parse --short HEAD)" = f905d1d ] || { echo "ECP5 HEAD is not f905d1d"; exit 1; }
mkdir -p "$T"/build/trials
rsync -a --exclude __pycache__ $R/gen/ "$T"/gen/
rsync -a --exclude __pycache__ --exclude jlc_cache.json $R/tools/ "$T"/tools/
rsync -a --exclude __pycache__ $R/sim/ "$T"/sim/
rsync -a $R/hardware/ "$T"/hardware/
rsync -a $R/build/trials/la12q_v6h/ "$T"/build/trials/la12q_v6h/
find $R/build -maxdepth 1 -type f -size -2M -exec cp -p {} "$T"/build/ \;
n=$(find "$T" -type l | wc -l); echo "tree: $(du -sh "$T" | cut -f1), symlinks $n"; [ "$n" = 0 ]
(cd $R && git status --short gen tools sim hardware | head -5)
