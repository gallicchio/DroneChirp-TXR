"""The board's identity, in one place: the schematic's title block, the silkscreen, the
release files and the firmware read it.  Every path a step reads or writes comes from here.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FAMILY = "DroneChirp"
NAME = "DroneChirp-TXR"                 # its files' name
TITLE = "DroneChirp-TXR"                # what it calls itself
TAGLINE = "Two calibrated 10-1875 MHz test signals from the Brain-1's transceivers, retimed and held at one temperature"
REV = "B"
DATE = "2026-11-24"          # the design date; a release made before it is ordered is a DRAFT
AUTHORS = "Jason Gallicchio and Claude"
URL = "github.com/gallicchio/DroneChirp-TXR"
LICENCE = "Hardware CERN-OHL-P-2.0, software MIT"

HW = os.path.join(ROOT, "hardware")
PCB = os.path.join(HW, NAME + ".kicad_pcb")
SCH = os.path.join(HW, NAME + ".kicad_sch")
CHECKS = os.path.join(HW, "checks")
NETLIST = os.path.join(CHECKS, "netlist.net")
RELEASE = os.path.join(ROOT, "mfg", "release")
IMAGE_PREFIX = ""
SCRATCH = os.path.join(ROOT, "build", NAME)
LIB = "DroneChirp"                      # the project library's nickname (hardware/lib/DroneChirp.*)
ORIGIN = (25.0, 25.0)                   # the board's top-left corner on KiCad's page
BUDGET = os.path.join(ROOT, "build", "budget.json")
FILTER = os.path.join(ROOT, "build", "filter_hb_switched.json")   # the high band as refitted round the band switches
                                                                    # (sim/filters_lb.py; sim/filters.py's unswitched fit is
                                                                    # build/filter_design.json, its starting point)

# The bare board, for the shared mfg/cost_estimate.py (docs/PARITY.md rule 4: the board's own figures, explicitly): six
# layers since round seven (JLC06161H-7628, DroneChirp-ECP5's stack and its 6-layer price model: about $2 a board for the
# first 100 cm2 at JLCPCB's 6-layer base, rising to about $0.06 a cm2 a board on large panels; ENIG), no via-in-pad, the T
PCB_LAYERS = 6                          # JLC06161H-7628 since round seven (2026-11-25), DroneChirp-ECP5's stack
VIA_IN_PAD = False
OUTLINE_DESC = "an 80 x 155.5 mm T (a 50 mm tongue over the Brain-1)"
PCB_MODEL = dict(ref_price=60.0, ref_area_cm2=100.0, per_m2_low=300.0, per_m2_high=900.0, enig_extra=(0.0, 25.0),
                 via_in_pad=(0.0, 40.0))

# Six layers' inner ground fills (round seven, 2026-11-25; gen/routes.ground_fills lays them, sim/thermal.assemble models
# them): In3's over the regulated zone (gen/outline.ZONE), In4's over the zone less IN4_BELT mm along each slot.  Over the
# whole board the cold end and the SMA end became better fins and the four loops needed 7.56 W in prop wash at 0 C
# against the 7.2 W budget; with In3 and In4 in the zone 7.22 W; with In4 held 8 mm off the slots 7.05 W (the four-layer
# board 7.09), worst lab-to-flight 1.40 C, hottest part 80.5 C.  No B.Cu line that wants In4 under it lies in the belts.
IN4_BELT = 8.0

# The board's height for the Gerber frame (tools/launch_check.py: the plot's origin is the drill/aux origin, gen/board.py
# setup(): the body's bottom-left corner, y up).  Without it the check took 100 mm and measured the launches 55 mm off
# the board, where everything is ">4 mm" (2026-11-25)
import outline as _O  # noqa: E402
BOARD_H = _O.L
