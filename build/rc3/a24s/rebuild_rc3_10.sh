#!/bin/bash
# Rebuild build/rc3/frozen_hw_rc3_10 in scratch and swap it in whole (pod agent 24; the coordinator's 12:10 note).
set -euo pipefail
cd ~/pcbs/DroneChirp-TXR
S=build/rc3/a24s/scratch_rc3_10
rm -rf build/rc3/a24s/scratch_rc3_10
mkdir -p build/rc3/a24s/scratch_rc3_10
DRONECHIRP_RC3_OUT="$PWD/$S" nice -n 10 python3 gen/schematic.py --rc3 10 > build/rc3/a24s/rebuild_rc3_10.log 2>&1 || { tail -5 build/rc3/a24s/rebuild_rc3_10.log; exit 1; }
grep -q "RC3 netlist revision 10: 0 ERC items" build/rc3/a24s/rebuild_rc3_10.log || { echo "ERC not clean"; tail -3 build/rc3/a24s/rebuild_rc3_10.log; exit 1; }
if grep -rl "a24s/scratch_rc3_10" "$S" --include='*.kicad_*' --include='*-lib-table' >/dev/null 2>&1; then echo "scratch path leaked into the set"; exit 1; fi
# the comparison against rc3_9m (tools/netlist_freeze.py's diff and tools/netlist_same.py), then the hand-written README
python3 - "$S" <<'PY'
import os, subprocess, sys
sys.path.insert(0, "tools")
import netlist_freeze
s = sys.argv[1]
old, new = "build/rc3/frozen_hw_rc3_9m/checks/netlist.net", os.path.join(s, "checks", "netlist.net")
open(os.path.join(s, "rc3_10_vs_rc3_9m.txt"), "w").write(netlist_freeze.diff(old, new, "rc3_9m", "rc3_10",
    "RC3 netlist revision 10: the on-board GNSS splitter and the antenna bias (pod agent 24)"))
r = subprocess.run([sys.executable, "tools/netlist_same.py", old, new], capture_output=True, text=True)
open(os.path.join(s, "netlist_same_full.txt"), "w").write(r.stdout + r.stderr)
PY
cp -p build/rc3/a24s/README_rc3_10.txt "$S/README.txt"
[ -e build/rc3/frozen_hw_rc3_10/DroneChirp-TXR.kicad_prl ] && [ ! -e "$S/DroneChirp-TXR.kicad_prl" ] && cp -p build/rc3/frozen_hw_rc3_10/DroneChirp-TXR.kicad_prl "$S/"
python3 tools/rc3/swap_dirs.py "$S" build/rc3/frozen_hw_rc3_10
rm -rf build/rc3/a24s/scratch_rc3_10
grep -E "gnss.kicad_sch|RC3 netlist revision 10" build/rc3/a24s/rebuild_rc3_10.log | tail -2
