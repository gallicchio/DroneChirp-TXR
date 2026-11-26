#!/bin/bash
# build.sh - run tcl/build.tcl in Vivado 2024.1.
#   tcl/build.sh [build dir] [iserdes 1|0]
# Sources ~/Downloads/Xilinx/Vivado/2024.1/settings64.sh (where the bench
# design's README puts it) even if another Vivado is first on the PATH (on
# the lab PC 2022.1 is); override with VIVADO_SETTINGS=... build.tcl itself
# refuses to run in any other version.
set -e
here=$(cd "$(dirname "$0")" && pwd)
settings=${VIVADO_SETTINGS:-$HOME/Downloads/Xilinx/Vivado/2024.1/settings64.sh}
[ -f "$settings" ] || { echo "$settings not found (set VIVADO_SETTINGS)" >&2; exit 1; }
. "$settings"
bdir=${1:-$here/../build/dctx_3g75}
mkdir -p "$bdir"
cd "$bdir"
exec vivado -mode batch -nojournal -log "$bdir/build.log" -source "$here/build.tcl" -tclargs "$bdir" "${2:-1}"
