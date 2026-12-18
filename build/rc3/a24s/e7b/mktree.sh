#!/bin/bash
# mktree.sh (E7b, agent 23f, 2026-12-18): a scratch ECP5 tree that is its own git root: git archive a78c236 (as agent
# 24's e6/setup.sh does f80f09c), the gitignored top-level build/ inputs under 5 MB, then git init in it and the held
# e7_project_min_connection.patch applied with git apply (checked: gen/project.py's md5 after it must be 5764690a6b85).
# Nothing is written in ~/pcbs/DroneChirp-ECP5 (archive and ls-files only read it).
set -e
S=$HOME/pcbs/DroneChirp-ECP5; E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; T=$E/t/DroneChirp-ECP5
[ -e "$T" ] && { echo "$T exists"; exit 1; }
[ "$(git -C $S rev-parse --short HEAD)" = a78c236 ] || { echo "ECP5 HEAD is not a78c236"; exit 1; }
mkdir -p "$T"
git -C "$S" archive a78c236 | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cd "$T"; git init -q; [ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { echo "not its own git root"; exit 1; }
md5sum gen/project.py | cut -c1-12
git apply --check -v $E/../e7/e7_project_min_connection.patch && git apply -v $E/../e7/e7_project_min_connection.patch
[ "$(md5sum gen/project.py | cut -c1-12)" = 5764690a6b85 ] && echo "gen/project.py patched: 5764690a6b85"
echo "tree: $(du -sh "$T" | cut -f1), symlinks $(find "$T" -type l | wc -l)"
