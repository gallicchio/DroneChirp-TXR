# Pod agent 24: GNSS splitter and bias (state, 2026-12-11 11:13)

Phase 1 done, not committed (the coordinator commits):
- sim: sim/gnss_splitter.py (w2, Cc 1.6 pF), sim/gnss_ripple.py, sim/gnss_bias.py -> build/gnss_*.json, docs/images/sim/
- gen/: parts.py (r10 block), symbols.py (TPS2553, D_Schottky, D_Schottky_SOT23), pintables.py (TPS2553),
  footprints.py (TSLP-2-20, RC3-only via use_rc3), schematic.py (footprints.use_rc3; rc3_changed), sch_gnss.py
  (splitter(), the bias), silk.py (R10_LABELS), rf_launch.py (J703, J803)
- build/rc3/frozen_hw_rc3_10 (README.txt, rc3_10_vs_rc3_9m.txt); RC2.1 hardware/ unchanged (sch_gates IDENTICAL)
- sim/budget.py: antennas 2 x 50 mA on +3V3 -> 1.55 A
- docs: HARNESS (shared with ECP5: copy needed), INTERFACES, DETAILS, BRINGUP (6.7, 6.10, new 6.16, kit list),
  EXTENSIONS 1 status, review/DECISIONS (agent 24's calls), TO_FETCH
Phase 2 next: placement on a copy of a24_zt4s2 (jack pitch >= 12.7 mm, TMP117s moved), RF copper, strip_iso EM
(1160-1615 continuous, E6 separately, 125 MHz aggressors, item 11 paths >= 89 dB), gates, thermal, rework.sh script.
PGIDs: build/rc3/a24s_pgids.txt (none running).
