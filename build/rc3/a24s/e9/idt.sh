#!/bin/bash
# idt.sh NAME (E9, agent 23f, 2026-12-18): runs/NAME's board against the b1251b3 control (the coordinator's
# e7b/idt/runs/v2 board): cmp_items.py (top-level items modulo UUIDs) and boardsig.py/sigdiff.py (copper, parts and fills
# as lines), into out/idt_NAME.txt.  KiCad Python on core 27 at nice 19.
E=$(cd "$(dirname "$0")" && pwd); n=$1; C=$E/../e7b/idt/runs/v2/DroneChirp-ECP5.kicad_pcb
K="nice -n 19 taskset -c 27 env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
[ -s $E/sig/ctl_b.txt ] || $K $E/boardsig.py $C $E/sig/ctl_b.txt > /dev/null 2>&1
$K $E/boardsig.py $E/runs/$n/DroneChirp-ECP5.kicad_pcb $E/sig/$n.txt > /dev/null 2>&1
{ echo "== cmp_items control (fd4ca5b9) vs $n ($(md5sum < $E/runs/$n/DroneChirp-ECP5.kicad_pcb | cut -c1-12))"
  nice -n 19 env -u PYTHONHOME -u PYTHONPATH python3 $E/../e7b/idt/cmp_items.py $C $E/runs/$n/DroneChirp-ECP5.kicad_pcb | head -60; echo "exit ${PIPESTATUS[0]}"
  echo "== sigdiff control vs $n"; env -u PYTHONHOME -u PYTHONPATH python3 $E/sigdiff.py $E/sig/ctl_b.txt $E/sig/$n.txt 40; } > $E/out/idt_$n.txt 2>&1
grep "^only in\|^lines\|^ [-+] by\|span" $E/out/idt_$n.txt
