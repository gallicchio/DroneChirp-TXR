#!/bin/bash
# build_bare.sh [share|five|slow] - make the bench build's sources (make_bare.py) and its bitstream in Vivado 2024.1, the design's
# version.  Everything goes to gateware/build/brain1_bare/<lanes2|share|five|slow>/, which git ignores.  CPUS=8-13, VIVADO_SETTINGS.
set -e
here=$(cd "$(dirname "$0")" && pwd)
v=${1:-lanes2}
out=$here/../../build/brain1_bare/$v; mkdir -p "$out/viv"; out=$(cd "$out" && pwd)
python3 "$here/make_bare.py" "$out/src" "$1"
. "${VIVADO_SETTINGS:-$HOME/Downloads/Xilinx/Vivado/2024.1/settings64.sh}"
cd "$out/viv"
export OMP_NUM_THREADS=2
exec nice -n 15 taskset -c "${CPUS:-8-13}" vivado -mode batch -nojournal -log "$out/viv/build.log" -source "$out/src/build.tcl" -tclargs "$out/viv" 1
