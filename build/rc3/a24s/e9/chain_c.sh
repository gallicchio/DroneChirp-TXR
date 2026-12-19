#!/bin/bash
# E9 (agent 23f): all_c (p1 p2b p3 p4 p5 p6 p7) on core 24 once p2's chain (PGID 259183) has ended.
E=$(cd "$(dirname "$0")" && pwd)
while kill -0 -- -259183 2>/dev/null; do sleep 20; done
exec "$E/run_var.sh" all_c 24 e9_p1_production_field.patch e9_p2b_fiducial_keepouts.patch e9_p3_r405_bridge.patch e9_p4_orphan_pours.patch e9_p5_gnd_stub_centre.patch e9_p6_via_grow_apart.patch e9_p7_fatten_apart.patch
