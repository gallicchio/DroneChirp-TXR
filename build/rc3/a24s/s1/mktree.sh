#!/bin/bash
# mktree.sh NAME (S1, 2026-12-18; agent 24's schiso/mktree.sh widened for make_release): an isolated copy of the repo's
# working files at build/rc3/a24s/s1/NAME, no symlink into the repo: gen/, tools/ (without its 218 MB jlc_cache.json),
# mfg/, hardware/, sim/ (without em outputs and caches), docs/, the root's *.md/*.py, build/'s top-level small files,
# SYZYGY.pretty.  Read-only use of the repo; everything a run writes lands in the tree (guard.py enforces it).
set -e
R=~/pcbs/DroneChirp-TXR; T=$R/build/rc3/a24s/s1/$1
[ -e "$T" ] && { echo "$T exists"; exit 1; }
mkdir -p "$T"/build "$T"/datasheets/syzygy-github/pcb-templates/KiCAD/lib
rsync -a --exclude __pycache__ $R/gen/ "$T"/gen/
rsync -a --exclude __pycache__ --exclude jlc_cache.json $R/tools/ "$T"/tools/
rsync -a --exclude __pycache__ $R/mfg/ "$T"/mfg/
rsync -a $R/hardware/ "$T"/hardware/
rsync -a --exclude __pycache__ --exclude 'em_region/out/' --exclude 'em_stubs/out/' $R/sim/ "$T"/sim/
rsync -a $R/docs/ "$T"/docs/
cp -p $R/*.md $R/*.py "$T"/ 2>/dev/null || true
cp -rp $R/datasheets/syzygy-github/pcb-templates/KiCAD/lib/SYZYGY.pretty "$T"/datasheets/syzygy-github/pcb-templates/KiCAD/lib/
find $R/build -maxdepth 1 -type f -size -2M -exec cp -p {} "$T"/build/ \;
n=$(find "$T" -type l | wc -l); echo "$1: $(du -sh "$T" | cut -f1), symlinks $n"; [ "$n" = 0 ]
