#!/bin/bash
# parity.sh BOARD [TAG] [SHEETDIR] -- (Pod fix agent 5) KiCad's DRC with schematic parity on a board outside hardware/: kicad-cli
# reads the schematic beside the board, so the board is staged in build/podfix/parity_TAG/ next to links to hardware/'s
# sheets, libraries and tables (the main tree's current schematic, i.e. its current netlist), or SHEETDIR's sheets
# (e.g. a rework run's hardware/, the schematic that board was routed from).  Prints pcb_check's
# summary and the parity items; the staged drc.json is kept.
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); B=$(readlink -f $1); T=${2:-stage}; P=$M/build/podfix/parity_$T; SD=$(readlink -f ${3:-$M/hardware})
rm -rf $P; mkdir -p $P
for f in $SD/*.kicad_sch $M/hardware/sym-lib-table $M/hardware/fp-lib-table $M/hardware/lib; do ln -s $f $P/; done
# (Pod release agent, 2026-11-27) the board's own project and rules when they sit beside it (as every staged board's
# must: docs/LAYOUT.md, RC2's recipe), else hardware/'s.  RC2's gates had run with hardware/'s RC1 project, which
# lacks 14 of RC2's RF net names, so the CPWG and antipad rules skipped those nets.
BP=${B%.kicad_pcb}
if [ -f $BP.kicad_pro ] && [ -f $BP.kicad_dru ]; then PRJ=$BP; else PRJ=$M/hardware/DroneChirp-TXR; fi
echo "  project and rules: $PRJ.kicad_pro/.kicad_dru"
cp $PRJ.kicad_pro $P/DroneChirp-TXR.kicad_pro; cp $PRJ.kicad_dru $P/DroneChirp-TXR.kicad_dru
cp $B $P/DroneChirp-TXR.kicad_pcb
cd $M
python3 tools/pcb_check.py --board $P/DroneChirp-TXR.kicad_pcb 2>&1 | tail -6
python3 - $P/drc.json <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
import re
HEAT = re.compile(r"^(\+5V|HEAT\d_I|Net-\(R5\d\d-Pad2\)|Net-\(Q50\d-C\))$")   # the heater strings (coordinator: a link in pieces blocks release)
nets = {}
for u in d.get("unconnected_items", []):
    for i in u.get("items", []):
        m = re.search(r"\[([^\]]+)\]", i.get("description", ""))
        if m:
            nets.setdefault(m.group(1).split("/")[-1], 0); nets[m.group(1).split("/")[-1]] += 1; break
if nets:
    print("  unconnected nets: " + ", ".join("%s (%d)" % (n, k) for n, k in sorted(nets.items())))
    for n in sorted(nets):
        if HEAT.match(n):
            print("  RELEASE BLOCKER: heater net %s in pieces" % n)
for v in d.get("schematic_parity", []):
    print("  parity:", v.get("type"), "|", v.get("description", "")[:80], "|",
          "; ".join(i.get("description", "")[:60] for i in v.get("items", [])))
EOF
