#!/bin/bash
# md5 of a .kicad_pcb with every (uuid "...") and (tstamp ...) value blanked: the build seeds no KIIDs, so two
# builds of the same copper differ in uuids alone.  Prints "<md5 of the blanked text>  <file>  (<N> lines differ ...)".
for f in "$@"; do
  echo "$(sed -E 's/\(uuid "[^"]*"\)/(uuid "-")/g; s/\(tstamp [^)]*\)/(tstamp -)/g' "$f" | md5sum | cut -c1-32)  $f"
done
