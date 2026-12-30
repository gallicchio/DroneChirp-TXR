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
NETLIST = os.environ.get("DRONECHIRP_NETLIST") or os.path.join(CHECKS, "netlist.net")   # (pod agent 24, 2026-12-15;
#   the coordinator) DRONECHIRP_NETLIST: a gate run on a board built from another netlist (a revision-10 run, a planned
#   board) reads that board's own; tools/rc3/plan_gates.sh and gates.sh set it to the netlist beside the board.  Unset: hardware/'s.
RELEASE = os.path.join(ROOT, "mfg", "release")
IMAGE_PREFIX = ""
SCRATCH = os.path.join(ROOT, "build", NAME)
LIB = "DroneChirp"                      # the project library's nickname (hardware/lib/DroneChirp.*)
# The PCB's sheet (2026-12-01): KiCad's page, where the board sits on it, and its title block, as ONE constant.
# gen/board.py makes a new board with it; `tools/translate_board.py IN OUT --sheet` moves a routed one to it;
# tools/pcb_check.py checks the board in hardware/ against it.
# - The page hugs the board (the owner: "make the sheet of the PCB the correct size"), by one rule for both DroneChirp
#   boards, tools/board_frame.hug_sheet: as wide as the wider of the whole drawing and the title block, plus the frame
#   and 2 mm of air each side, the drawing centred; as high as the frame, 2 mm, the drawing, 3 mm, the title block and
#   the frame, so the title block sits below the board; each rounded up to 5 mm; the outline's corner on a whole mm.
# - The numbers below are that rule's for this board, whose whole drawing is 92.43 x 160.44 mm (the edge SMAs' bodies
#   reach 6.2 mm past the left and right edges and 4.6 mm past the bottom): a 140 x 225 mm User page, the outline's
#   top-left corner at (30, 15).  They are written out because the generator needs the page and the origin before it
#   has a board; `tools/translate_board.py --check BOARD` (and pcb_check, and --sheet) compare them with the rule on the
#   board as it is, and `--fit BOARD` prints the rule's numbers.
# - Until 2026-12-01 the corner was at (25, 25) on A4 landscape: tools/board_frame.py's design frame, in which every
#   tool still reads a routed board.
# - rev and date are those of the copper in hardware/ (moving the board on its sheet changes neither).
SHEET = dict(paper="User", size=(140.0, 225.0), rule="hug", origin=(30.0, 15.0),
             title=TITLE, rev=REV + " RC2.1", date="2026-11-27", company=AUTHORS,
             comments=["SYZYGY TXR-2 pod for the Opal Kelly Brain-1; 80 x 155.5 mm, 6 layers", LICENCE, "https://" + URL])
import rev as _REV                      # noqa: E402  (gen/rev.py, the one switch; docs/HANDOFF.md 3.8)
if _REV.RC3:                            # (gen/rev.py: an RC3 build names itself on its sheet and its back)
    # (pod agent 24, 2026-12-18; docs/HANDOFF.md 3.8, at the install) RC3's sheet is the hug's: 140 x 235 mm with the
    # corner at (25, 15), where release_hug.sh's translate_board.py --hug puts the board; the date is the release's
    # (release_hug.sh DATE, the title block's and the silk's stamp)
    SHEET = dict(SHEET, size=(140.0, 235.0), origin=(25.0, 15.0), rev=REV + " RC3.2", date="2026-12-18",
                 comments=["SYZYGY TXR-2 pod for the Opal Kelly Brain-1; 80 x 161.5 mm, 6 layers"] + SHEET["comments"][1:])
ORIGIN = SHEET["origin"]                # the board's top-left corner on KiCad's page
BUDGET = os.path.join(ROOT, "build", "budget.json")
FILTER = os.path.join(ROOT, "build", "filter_hb_switched.json")   # the high band as refitted round the band switches
                                                                    # (sim/filters_lb.py; sim/filters.py's unswitched fit is
                                                                    # build/filter_design.json, its starting point)

# The bare board, for the shared mfg/cost_estimate.py (docs/PARITY.md rule 4: the board's own figures, explicitly): six
# layers since round seven (JLC06161H-7628, DroneChirp-ECP5's stack and its 6-layer price model: about $2 a board for the
# first 100 cm2 at JLCPCB's 6-layer base, rising to about $0.06 a cm2 a board on large panels; ENIG), no via-in-pad, the T
PCB_LAYERS = 6                          # JLC06161H-7628 since round seven (2026-11-25), DroneChirp-ECP5's stack
VIA_IN_PAD = False
OUTLINE_DESC = ("an 80 x 161.5 mm T (a 50 mm tongue over the Brain-1)" if _REV.RC3
                else "an 80 x 155.5 mm T (a 50 mm tongue over the Brain-1)")      # (2026-12-09: RC3's length)
PCB_MODEL = dict(ref_price=60.0, ref_area_cm2=100.0, per_m2_low=300.0, per_m2_high=900.0, enig_extra=(0.0, 25.0),
                 via_in_pad=(0.0, 40.0))

# The order's choices that are this board's own, for mfg/fab_notes.py (FABRICATION_NOTES.txt: JLCPCB's order form field
# by field; 2026-12-01, the audit against CLAUDE_PCB.md section 8).  They are the release notes' "Order settings" as
# they stood on 2026-12-01.  What the board file and the release say is computed there and is NOT repeated here: the
# size, the layer count, the smallest via and its form option, the via covering, the sides that carry parts, the counts.
ORDER = dict(
    pcb_qty=5, pcba_qty=2,              # "5 PCBs, 2 assembled": mfg/cost_estimate.py's default order
    thickness="1.6mm",
    stackup="JLC06161H-7628",           # since round seven: gen/board.STACKUP, sim/rf_lines.STACK6, sim/em_lib/stacks.py
    impedance_control="+-10%",          # the release notes' "impedance control: yes" (sim/PARTS_STABILITY.md: in the
                                        # high band the board's etch and laminate spread rivals all the parts)
    impedance_for=("single",),          # the 50 ohm lines (F.Cu coplanar over In1, In2 stripline), as those notes said.
                                        # The pairs are built as drawn: mfg/release_blockers.md, "RC2's pairs are
                                        # accepted as laid" (the coordinator, 2026-11-27).  Adding "pairs" asks JLCPCB
                                        # to hold them to 100 ohm, which lets it resize them: a person's decision
    outer_copper="1 oz", inner_copper="0.5 oz",
    surface_finish="ENIG", gold_thickness='1 U"', color="Green", silkscreen="White",
    pcba_type="Standard",               # both sides (computed), and JLCPCB's Economic assembly takes no special stack-up
    why={"Surface Finish": "flat pads for the 0.5 mm-pitch QFNs and the 0402 RF parts",
         # the audit of 2026-12-01 found via holes cutting pads on RC2.1 (fab_notes.py counts and lists them); the
         # coordinator's ruling the same day: filled and capped, not plugged
         "Via Covering": "RC2.1 is ordered with every via filled and capped, and RC3 moves the vias off the pads"},
    # (2026-12-01, the coordinator) accepted for RC2.1 and stated in FABRICATION_NOTES.txt, not left open.  Each text
    # quotes its figure, so a changed solve or count is open again.
    accepted=[
        ("impedance row 1 (F.Cu, 0.29 mm): the design's own solve of the line as drawn is 52.7 ohm",
         "52.7 ohm is inside +-10 % of 50 ohm, and the 0.29 mm line with its 0.25 mm gap is what the EM runs and the eyes "
         "used; if JLCPCB asks, the answer is to build it as drawn"),
        ("impedance row 2 (In2.Cu, 0.22 mm): the pour sits 0.25 mm from the line as filled, and the stack table's solve "
         "(48.9 ohm) is for 0.2 mm",
         "48.9 ohm at the table's 0.2 mm gap, a little higher at the 0.25 mm as filled: both inside +-10 % of 50 ohm, and "
         "the six In2 nets run 31 mm in all"),
        ("differential pairs are NOT in the impedance order",
         "the pairs are built as laid and simulated (mfg/release_blockers.md: RC2's pairs are accepted as laid, the "
         "coordinator, 2026-11-27); only the two 50 ohm rows are controlled"),
        ("the zip's job file states KiCad's default dielectrics",
         "the form's stack-up governs what JLCPCB builds; RC2.1's board file carries no stack-up of its own, and the "
         "generator writes one into the board file from RC3"),
    ],
    # what holds the board by its edges, for the stack-up's "actual thickness 1.5544 mm" dialog (mech/README.md)
    edge_note="the printed cover's shells bear on the board's faces along a ledge and are zip-tied: no slot grips an edge",
)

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

# Items a release gate finds that DECISIONS accepts, each keyed narrowly (pod agent 24, 2026-12-18; DECISIONS
# 2026-12-18, blocker 1, option ii).  tools/launch_check.py (shared; getattr, none by default) prints each as ACCEPTED
# with its reference, and lists an entry that matches nothing.  Any other item, or this one grown, still fails.
# - in2: the net (its last path part), the line's layer, the reference layer it lacks, the segment's two ends within
#   tol mm (either way round) and at most max_points failing points.  The frame is the one launch_check reports in:
#   the board file read in tools/board_frame.py's design frame (the outline's top-left corner at (25, 25)), not the
#   Gerbers' drill-origin frame.  RC3's hugged file holds this segment at y 74.91-79.35 (its corner at (25, 15)).
ACCEPTED = []
if _REV.RC3:
    ACCEPTED = [
        # G1_INJP's In3 row crosses about 0.5 mm under G1_D's In2 line: 39 of 303 points without In3 GND on release
        # candidate R1 (a24s_n2s517r1); In1 GND is unbroken over it (the acceptance's condition a)
        dict(check="in2", net="G1_D", layer="In2.Cu", ref_layer="In3.Cu", segment=((69.49, 84.91), (69.49, 89.35)),
             tol=0.01, max_points=39, ref="DECISIONS 2026-12-16 in2 (G1_D)"),
    ]

# Copper of another net under a part's metal body (tools/under_metal.py, a release gate since 2026-12-24): each with why it is no danger.
# H1 and H2 are judged with a 7 mm washer; a screw head or a standoff (up to 6.35 mm across) stays on the hole's 6.4 mm ground pad.
UNDER_METAL = {}
if _REV.RC3:
    _H = "only a washer over 6.4 mm reaches it: none may be used (docs/HARNESS.md, Mounting)"
    _C = "beside the body, not under it"
    UNDER_METAL = {
        ("H1", "ISNS_5V"): _H, ("H1", "FC_RTS_OUT"): _H, ("H1", "S_FC_CTS"): _H, ("H1", "SNS_CML"): _H,
        ("H2", "SNS_SCL"): _H, ("H2", "+3V3_PLL"): _H, ("H2", "ISNS_PLL"): _H,
        ("J202", "R_GA"): _C, ("J202", "SNS_SDA"): _C, ("J302", "Net-(Q501-G)"): _C,
        ("J302", "+5V"): "beside the body by 0.07 mm or more: two vias (RC3's third, 0.125 mm under the rim, is out since RC3.1)",
    }

# Release gates that this board has beside make_release.GATES: none.  DroneChirp-ECP5 has its heated zone's there (2026-12-29).  The pod's zone fails the same
# test at every offset tried, with four side jacks in it (docs/THERMAL.md 17): that is an open fault of this board, to be settled before its release.
RELEASE_GATES_MORE = []
