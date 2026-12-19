#!/bin/bash
# mkbt.sh NAME (E15 seed check, pod agent 24, 2026-12-19; the coordinator's ruling 10:1x): a scratch ECP5 tree e15/NAME at
# 30143d8, its own git root (git init, the archive staged, no commit), the gitignored top-level build/ inputs under 5 MB
# and the vendor models, no symlinks; then the batch's patches in the ruled order (copies of e12/patches and
# e13/patches in e15/patches/batch), each git apply --check'ed first.  Draft b is applied separately, after the checks.
set -e
E=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$E/$1/DroneChirp-ECP5
[ -e "$E/$1" ] && { echo "$E/$1 exists"; exit 1; }
mkdir -p "$T"
git -C "$S" archive 30143d8 | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T"; git init -q; git add -A gen tools sim hardware
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { echo "not its own git root"; exit 1; }
export GIT_CEILING_DIRECTORIES=$E
for p in r121_place r121_gen d1_r1428_u303 ep_ties_side trace_u712 e13_placement e13_in4_c1476; do
    git apply --check "$E/patches/batch/$p.patch" && git apply "$E/patches/batch/$p.patch" && echo "applied $p ($(md5sum < $E/patches/batch/$p.patch | cut -c1-8))"
done
echo "symlinks: $(find "$E/$1" -type l | wc -l); $(du -sh "$E/$1" | cut -f1)"
