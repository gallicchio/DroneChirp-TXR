#!/bin/bash
# run_marker.sh BOARD OUT.json [marker.py args]  (E7b): KiCad's DRC through pcbnew, under the same lock as kicad-cli
# (one DRC at a time), pinned to 24-27, nice 19.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b
exec flock $HOME/.cache/a24s_kicad_cli.lock nice -n 19 taskset -c 24-27 env PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 "$HOME/.local/kicad10/AppDir/AppRun" python3.11 $E/marker.py "$@"
