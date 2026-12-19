#!/bin/bash
# mktree.sh NAME (E9, agent 23f, 2026-12-18; base b1251b3 since 15:42, the coordinator's rebase): a scratch ECP5 tree e9/NAME at b1251b3 that is its own git root (git init,
# one commit of the archive, so a patch shows as a diff), as agent 24's e6/setup.sh makes its tree: git archive, the
# gitignored top-level build/ inputs under 5 MB, the vendor models.  No symlinks.  Reads ~/pcbs/DroneChirp-ECP5 only.
set -e
S=$HOME/pcbs/DroneChirp-ECP5; E=$(cd "$(dirname "$0")" && pwd); T=$E/$1
[ -e "$T" ] && { echo "$T exists"; exit 1; }
BASE=${E9_BASE:-b1251b3}
mkdir -p "$T"
git -C "$S" archive $BASE | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T"; git init -q; git add -A gen tools sim hardware >/dev/null 2>&1; git -c user.name=e9 -c user.email=e9@localhost commit -qm $BASE >/dev/null
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { echo "not its own git root"; exit 1; }
echo "$1: $(du -sh "$T" | cut -f1), symlinks $(find "$T" -type l | wc -l)"
