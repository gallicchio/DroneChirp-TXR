#!/usr/bin/env python3
"""prjwrite.py PROJECT_PY HW (E7, agent 23f): gen/project.py's write(HW) from PROJECT_PY (the tree's, or the patched
copy), its imports from the scratch tree: the release .kicad_pro and .kicad_dru it writes."""
import importlib.util, os, sys
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "DroneChirp-ECP5")  # (E7b: this folder's tree)
sys.path[:0] = [os.path.join(T, "gen"), os.path.join(T, "sim")]
spec = importlib.util.spec_from_file_location("project", os.path.abspath(sys.argv[1]))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
print(m.write(os.path.abspath(sys.argv[2])))
