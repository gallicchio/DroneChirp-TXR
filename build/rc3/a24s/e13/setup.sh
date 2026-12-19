#!/bin/bash
# E13 (pod agent 24, 2026-12-18): a scratch ECP5 tree at ad833b7 (E9, E10 installed), its own git root (git init, no commit), no symlinks, plus the
# gitignored inputs the board flow reads (top-level build/ files under 5 MB) and the vendor models.
set -e
E=$(cd "$(dirname "$0")" && pwd)/${1:-.}; S=$HOME/pcbs/DroneChirp-ECP5; mkdir -p "$E"
[ -e "$E/DroneChirp-ECP5" ] && { echo "exists"; exit 1; }
mkdir "$E/DroneChirp-ECP5"
git -C "$S" archive ad833b7 | tar -x -C "$E/DroneChirp-ECP5"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | \
  ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$E/DroneChirp-ECP5/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$E/DroneChirp-ECP5/gen/vendored/"
git init -q "$E/DroneChirp-ECP5" && ( cd "$E/DroneChirp-ECP5" && git add -A gen tools sim hardware )   # the archive staged as the baseline (no commit)
echo "symlinks: $(find "$E/DroneChirp-ECP5" -type l | wc -l)"
du -sh "$E/DroneChirp-ECP5"
