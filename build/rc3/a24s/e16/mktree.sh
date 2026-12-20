#!/bin/bash
# mktree.sh NAME (E16, pod agent 24, 2026-12-19): e16/NAME/DroneChirp-ECP5 = ECP5 0207c6e (git archive, read only) plus
# build/'s small files and the vendored models, as the coordinator's e13i/run.sh; its own git root (git init + add, no
# commit: the index is the base, patches come from git diff).
set -u
E=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$E/$1/DroneChirp-ECP5
[ -e "$T" ] && { echo "tree exists: $T"; exit 1; }
mkdir -p "$T"
git -C "$S" archive 0207c6e | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T" && GIT_CEILING_DIRECTORIES=$E git init -q && git add -A gen tools sim hardware >/dev/null 2>&1
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { echo "not its own git root"; exit 1; }
echo "tree $T: symlinks $(find "$T" -type l | wc -l); md5 $(md5sum hardware/placement.json gen/in4_plan_v6.json gen/routes.py gen/routing.py gen/railplan.py gen/router.py | cut -c1-8 | tr '\n' ' ')"
