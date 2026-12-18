"""Which revision the generator builds (Pod layout agent 9, 2026-12-01; docs/RC3_PLAN.md D10).

hardware/ holds release candidate 2.1 until RC3 passes its gates, so the generator must still read RC2.1's netlist and
make RC2.1's geometry by default.  RC3's changes to the outline, the placement and the planned copper stand behind this
one switch:

    DRONECHIRP_REV=rc3      set by tools/rc3/launch.sh for an RC3 build (and by hand for mech/ or sim/ on RC3's outline)

When RC3 became the board in hardware/ (its install, docs/HANDOFF.md 3.8), the default flipped here and nowhere else:
DEFAULT below.  The paragraph above is RC2.1's time; RC2.1 is now DRONECHIRP_REV=rc21.

(pod agent 24, 2026-12-18; docs/HANDOFF.md 3.8) Every reader follows this file:
- Python in gen/ imports rev; sim/thermal.py, sim/thermal_timing.py and firmware/tools/heater_design.py put gen/ on
  their path and import it; sim/pi/cases_pod.py (shared with DroneChirp-ECP5) loads it by its path;
- shell scripts run `python3 gen/rev.py`, which prints rc3 or rc21.
DRONECHIRP_REV=rc3 builds RC3 and DRONECHIRP_REV=rc21 builds RC2.1 whatever the default; unset or empty gives DEFAULT;
any other value is read as RC2.1 (the rule before this file had a default).
"""
import os

DEFAULT = "rc3"                         # the board in hardware/: RC3 since its install (DRONECHIRP_REV=rc21: RC2.1)
RC3 = (os.environ.get("DRONECHIRP_REV", "") or DEFAULT) == "rc3"
NAME = "RC3" if RC3 else "RC2.1"
REV = "rc3" if RC3 else "rc21"          # the value a shell script compares

if __name__ == "__main__":
    print(REV)
