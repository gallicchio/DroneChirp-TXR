#!/usr/bin/env python3
"""checks.py [BOARD] [--netlist FILE] [--pair-skew JSON] [--json OUT] [--only NAME,NAME] [--report]
checks.py A B --compare [--netlist NA,NB] [--pair-skew JA,JB] [--json OUT] [--only ...] [--report]
-- RC3's layout gate (2026-12-01).

Read-only (it never saves a board).  Measures a routed (or planned) .kicad_pcb against the layout rules that the
2026-12-01 audit of release candidate 2.1 (docs/CLAUDE_PCB_AUDIT.md, "For RC3"; its scratch rows in
build/pod8/audit/rows_A.md, rows_B.md, rows_C.md) found open, and exits 1 if a gated rule fails (--report: prints only,
always exits 0).  Every position printed is in board mm (from the outline's top-left corner, tools/board_frame.corner),
every distance in mm.

    BOARD       default hardware/DroneChirp-TXR.kicad_pcb
    --netlist   default hardware/checks/netlist.net; for a board elsewhere, ../checks/netlist.net or checks/netlist.net
                beside it when there is one.  It gives each pin's net, pin type, each net's class, each part's value and
                DNP mark (KiCad's dnp, or a Production field reading DNP).
    --pair-skew sim/pair_skew.py's --out JSON for rule 23 (default: build/pair_skew.json, only when it measured this
                board and is newer than it)
    --json      write every rule's numbers and its whole list of offenders there
    --only      run these rules only (names below)
    --compare   A B: every rule on both boards, one line a rule (A's number, B's, which is better), then whether B beats
                A on every gate (no gated rule worse, none failing on B); exit 1 unless it does.  RC3 against RC2.1:
                `python3 tools/rc3/checks.py hardware/DroneChirp-TXR.kicad_pcb RC3.kicad_pcb --compare
                --netlist hardware/checks/netlist.net,RC3_SET/checks/netlist.net --pair-skew J21,J3`

One line per rule:   PASS|FAIL|info  name: number against limit; worst three with reference/net and position.
tools/rc3/checks_proof.py plants one fault per rule on a copy of RC2.1 and shows each rule turn (its table:
build/rc3/checks_proof/proof.txt).

  #  rule          what is measured                                        RC2.1 (750ab94f9d44)        RC3's limit
  1 decoupling    each IC supply pin to the nearest capacitor (to GND) on  36 of 82 pins over 3 mm     0 over 3.0 mm
                  its rail, centre to centre                               (20 over 5)
  2 ep_vias       ground vias inside each exposed pad, against EP_MIN      19 of 28 pads short          0 short
  3 via_in_pad    via holes inside ordinary SMD pads                       12                           0
  4 fast_return   each fast-net via to its nearest ground via              40 of 142 over 1 mm          0 over 1.0 mm
  5 power_vias    the shared via rule: trunk vias (rail copper wide on two  283 vias (264 trunk vias all  0
                  layers) 0.60/0.30, a second via within 1.5 mm, 1.0 A a   0.45/0.25, 198 of them alone,
                  0.30 mm drill at sim/pi's currents; other power and      30 over current; 120 lone on
                  ground vias 0.45/0.25; none lone on +5V, +2V5_CML, heater the gated rails)
  6 gnd_pad_via   each SMD ground pad to its nearest ground via            17 of 859 at 3 mm or more    0 at 3.0 mm
  7 sma_legs      another net's track or via inside a through-hole SMA's   4 nets (J402, J801, J301 x2) 0
                  legs (the circle through the legs)
  8 jack_spacing  edge SMA jacks' pitch along one edge                     12.0 mm (J101-J402)          14.0 mm or more
  9 pad_to_slot   connectors' mounting tabs' copper to slots and outline   0.38 mm (J901)               1.0 mm or more
 10 fiducials     fiducials on each face that carries parts                B.Cu 0                       3 a face
 11 layer_marks   a text on each copper layer; a (stackup) block           0 of 6, no block             6 of 6 and a block
 12 shunt_gnd     RF shunt parts' ground pad edge to a ground via centre   18 of 18 over 0.3 mm         0 over 0.3 mm
 13 rail_width    each rail's track length by width (info)                 14 rails with thin track     (info)
 14 kelvin        each +2V5_CML Kelvin tap (a 16.9k at U201/U301 pin 12)   info: no tap in the netlist  0 taps joined to the
                  reaches the rail only through its pin-12 pad                                          rail off the pad
 15 heat33_path   the 3.3 V heater string's feed copper meets the rest of  info: no 3.3 V string       0 strings sharing
                  its net only at J1's pads (no regulator feed shares it)                               copper
 16 drain_pour    each heater pass device's drain/collector copper, all    49.6 mm2 (Q501; Q503 87.8,   120 mm2 or more each
                  layers joined to the tab                                 Q504 126.5, Q502 139.1)
 17 edge_stitch   ground vias within 1.5 mm of the outline and the slots,  718 of 730 mm of edge in     0 mm in gaps
                  gaps along the edge over 4.0 mm                          17 gaps (28 stitches)        over 4.0 mm
 18 tp_ground     fast/RF test points: MMCX, DNP, grounded legs; DC test   23 of 23 short (9 jacks      0
                  pads: a ground test pad within 10 mm                     fitted, 14 pads 16-93 mm)
 19 spare_caps    a capacitor within 1.0 mm (edge to edge) of each flip-   4 of 4 strings (L291/L391:   0
                  flop feed string's rail-end pad, its ground via 1.5 mm   C286/C386 1.05 mm; L288/L388:
                                                                           6.9 mm)
 20 cp_ground     the PLL's charge-pump node and loop filter: no other     5.8 mm (In3 under In2's      0 mm
                  net's copper on an adjacent layer, ground on one         +3V3_PLL and VTUNE_MON)
 21 pulldowns     100 k to GND on PLL_SYNC, PLL_SYSREFREQ, SPI_SCK,        4 of 4 missing (RC3 rev 2's  0 missing
                  SPI_MOSI (the netlist)                                   netlist: 0, R145-R148)
 22 void_size     the plane under MMCX signal pads and fast 0402 pads      5 voided (5 of 10 MMCX,      (info: S6 sets them)
                  (info)                                                   0 of 280 0402)
 23 lane_match    sim/pair_skew.py's lane row, read from its JSON          45.2 ps (35.9-52.9)          5.0 ps, range too
 24 drain_guard   supply copper (+5V, the heater bus, +3V3_SZG/+3V3_HEAT,  2 (+5V 0.6 mm track 0.28 mm  0
                  the strings' feeds) on B.Cu or In4 within 0.5 mm of a    from Q504's pour)
                  heater drain net's B.Cu copper; supply pads by drain pads
 25 copper_short  KiCad's DRC (the board's own rules beside it, else       0                            0
                  hardware/'s): two nets' copper shorted, crossing or
                  under clearance (shorting_items, tracks_crossing,
                  clearance, hole_clearance); every one listed
 26 fence_density ground vias (and plated ground holes) within 1.2 mm of   median 1.07 a mm (29 nets;   0 nets under 1.5 a mm
                  each RF-class net's F.Cu/B.Cu run, per mm of run, nets   FFQB_B 0 in 8.0 mm; the       (longest gap a side:
                  with 4 mm or more; each side's longest gap between       audit's 0.25 mm and wider)    1.2 mm, reported)
                  fence vias reported
 27 uncoupled     sim/pair_skew.py's uncoupled column, read from its      -                            0 gated pairs with a
                  JSON: each gated pair's (the lanes TX0/TX1/RX0/RX1/                                   leg's longest stretch
                  LOOP0/LOOP1 and the 3.75 GHz clocks) legs' longest                                    over 1.5 mm
                  uncoupled stretch, coupled meaning the pair's own
                  designed gap + 0.05 mm; every other pair reported

Each limit is a constant below with its reason (CLAUDE_PCB.md's section or gate, the audit row, RC3_PLAN, the
coordinator's ruling).  Rule 5's via sizes and rule 24 were asked by Pod layout agent 10 (T2, the coordinator and
SIMULATION_PLAN 5's shared via rule, 2026-12-01).  Rules 1-13 are the audit's own measures (its scratch scripts build/pod8/audit/B/m1.py ... m11.py
and C/geo2.py), rewritten here on pcbnew with spatial buckets; 14-23 were added for RC3_PLAN sections 3 and 7 and the
coordinator's rulings of 2026-12-01; 26 and 27 for the coordinator's ruling of 2026-12-09 ("Two gates Pod layout agent 20
found unwritten").  Nothing is imported from build/.
"""
import collections, fnmatch, heapq, json, math, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(ROOT, "gen")))
if "--inside" not in sys.argv:
    import subprocess, kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
import pcbnew
import board_frame
import sexp

# ---------------------------------------------------------------------------------------------------------------------
# the limits, each with its reason (CLAUDE_PCB.md's section or gate, and the audit row that measured RC2.1)
# ---------------------------------------------------------------------------------------------------------------------
DECOUPLE_MAX = 3.0        # mm, supply pin to its capacitor's pad, centre to centre: "decoupling at the pins" (rows_B 181)
DECOUPLE_FAR = 5.0        # mm: counted apart, the audit's "none within 5 mm" figure (rows_A 35: 21 of 111)
# (agent 23f, 2026-12-15, the coordinator's ruling: decoupling is judged by the copper path from the pin to the capacitor's
# pad, vias counted, not by centre distance; for the caps moved in 10f7d, <= 4 mm of copper path) each gated pin's shortest
# copper path to a capacitor of its net (an ISNS_ OUT pin: to each), pad edge to pad edge (cu_path); a pin whose capacitor
# is not yet joined to it by copper (a planned board) is counted apart, not gated
DECOUPLE_PATH_MAX = 4.0
# (the coordinator, 2026-12-15) gated by rail: every pin on the low-noise rails below, every ISNS_ OUT pin to each of its
# capacitors and every NR/SS pin to each capacitor on its net; every other rail's pins reported (info), worst first
DECOUPLE_PATH_RAILS = ("+3V3_PLL", "+3V3_RF", "+2V5_CML")
DECOUPLE_PATH_NRSS = ("NR{slash}SS", "NR/SS")
DECOUPLE_PATH_WIN = 6.0   # mm: the copper read round the pin and the capacitor, and the capacitors tried (centre within it)
DECOUPLE_PATH_FAR = 80.0  # mm: the window when no path lies within DECOUPLE_PATH_WIN (a router's long way round: C482 on fr1)
# (agent 11; the coordinator's ruling, 2026-12-01) reported, not gated: the targets beside the 3 mm gate, 1 mm at the RF and
# clock chips (by value), 2 mm at the rest
DECOUPLE_TARGET_RF, DECOUPLE_TARGET = 1.0, 2.0
DECOUPLE_RF = r"LMX|ADCLK|LMK1D|NB7V|LTC6957|ADL59|PE437|BGA524|SN65LVDS|HD3SS|PGA-1|B39|MAX2|SKY"
# pins whose data sheet makes the capacitor optional, listed with the not-gated pins rather than gated: the heater feeds'
# load switches' VOUT (tps22975.pdf 10.1.3, "Output Capacitor (CL) (Optional)"; each feeds a heater string's resistor)
DECOUPLE_OPTIONAL = {("TPS22975", "7"), ("TPS22975", "8")}
EP_BIG_AREA = 2.0         # mm2: an exposed pad this large asks EP_DEFAULT_BIG vias when EP_MIN has no row for the part
EP_DEFAULT_BIG = 4        # vias (a guess: 2 x 2 is the least any land pattern in datasheets/ draws for such a pad)
EP_DEFAULT_SMALL = 2      # vias, for a pad under EP_BIG_AREA (a guess)
EP_PAD_MIN = 1.2          # mm: an exposed pad or tab is larger than 1.2 x 1.2 mm ...
EP_PAD_RATIO = 2.5        # ... and at least this many times its footprint's median SMD pad (the audit's test, C/geo2.py)
EP_EDGE = 0.05            # mm: a via centre this far outside the pad's edge still counts as in it (the audit's buffer)
# Ground vias asked inside each part's exposed pad (gate 21: "every exposed pad's and tab's via count against its data
# sheet's land pattern").  Key: the footprint's value (its start is enough) or a piece of its library name.
# "ds": counted in the data sheet's land-pattern drawing (datasheets/, page given); "guess": no drawing read, a floor.
EP_MIN = {
    "TPS7A94": (4, "ds"),         # tps7a94.pdf p. 56, DSC0010J: four 0.2 mm vias in a diamond in the 1.65 x 2.4 mm pad
    "HD3SS3212": (3, "ds"),       # revb/hd3ss3212.pdf p. 21, RKS0020A: three in a row at 1.25 mm ("vias are optional")
    "LMK1D1204": (5, "ds"),       # lmk1d1204.pdf p. 33, RGT0016C: four at +-0.58 mm and one at the centre (optional)
    "INA3221": (5, "ds"),         # ina3221.pdf p. 48, RGV0016A: a cross of five at 0.83 mm (optional)
    # (the coordinator's ruling, 2026-12-09, DECISIONS.md RC3, after U517; Pod layout agent 18's data-sheet reading)
    # ADCLK944: p. 10 "This requires a grid of vias from the top layer of the PCB down to the VEE power plane (see Figure
    # 17)"; 2 x 2 is the least grid; 0.35 W with theta-JC 1.5 C/W to the paddle, an 85 C part in the zone
    "ADCLK944": (4, "ds"),
    # NB7V52M: "The exposed pad must be attached to a heat-sinking conduit"; theta-JA 42 C/W is rated "with 8 filled thermal
    # vias under exposed pad" (note 3); 0.27 W, an 85 C part in the zone: half the rating board's eight
    "NB7V52M": (4, "ds"),
    # ADL5904: "Connect Pin 11 (GND) and the exposed pad to a ground plane with low electrical and thermal impedance"; no
    # land pattern or count; 12 mW (any count < 0.5 C).  A part with more keeps them (gen/routes' fill only adds)
    "ADL5904": (2, "ds"),
    "LMX2572": (9, "guess"),      # "well-grounded with many vias" (data sheet 11.1); the board has 26
    "STM32G071": (9, "guess"),    # ST draws none; the pad is the part's ground; the board has 27
    "PE42540": (9, "guess"),      # pSemi's LGA-32 drawing not read; the board has 3 x 3
    # (the coordinator's ruling, 2026-12-09, DECISIONS.md RC3; Pod layout agent 17) the TPS22975 heater load switches
    # (U516, U517): tps22975.pdf pin table "Thermal pad ... Tie to GND", DSG0008A land pattern note 5 "Vias are optional
    # depending on application"; about 12 mW in the switch (0.75 A at about 22 mOhm).  U517's pad lies over RX1's planned
    # In2 lane, so no through via can stand in it.  0 vias asked IN the pad, and EP_POUR's condition instead
    "TPS22975": (0, "ds"),
    # (the coordinator's ruling, 2026-12-09, DECISIONS.md RC3 "Four finish questions"; Pod layout agent 19) ADS112C04
    # (U416, U417): ads112c04.pdf pin table "Thermal power pad. Connect to AVSS"; its 0.8 x 0.8 mm pad.  1 via in the pad
    # (filled and capped; preferred: the pad is the converter's analog ground), or EP_EITHER's pour condition
    "ADS112C04": (1, "ds"),
}
# (the same ruling) parts whose EP_MIN count may instead be met by EP_POUR's condition (N vias in the face's GND pour
# within D mm of the pad's edge, the pad joined solidly): either passes
EP_EITHER = {"ADS112C04": (2, 1.5)}
# (the same ruling) a part whose exposed pad needs no via of its own must, instead: join its face's GND pour solidly
# (the effective zone connection full, no thermal relief, and the fill touching the pad), with at least N ground vias
# in that pour (the fill on the pad's layer under the via's centre) within D mm of the pad's edge
EP_POUR = {"TPS22975": (2, 1.5)}
# (the CostasLink paddle lesson, the coordinator 2026-12-09: "ep_vias must count every ground pad under a chip, named
# in EP_MIN or not"; Pod layout agent 19) a GND SMD pad of an EP_REFS part with 4 or more SMD pads, whose centre lies
# inside the box of the part's other SMD pads' centres by EP_UNDER_INSET or more on every side, is a ground paddle
# whatever its size (ADS112C04's 0.8 mm pad).  Gated when EP_MIN has the part's row, else listed with its count
EP_UNDER_INSET = 0.2
EP_REFS = r"(U|Q)\d"          # the parts whose exposed pad is gated (QFN, DFN, LGA and the like); the large ground pads
EP_OTHER = r"(FL|T)\d"        # of filters and transformers are counted and listed, not gated (no drawing read)
VIA_IN_PAD_OK = ("exposed",)   # footprint kinds whose pads may hold a via hole (gate 29): "exposed" is every exposed
                               # pad and tab (the test above, any reference); any other entry is a piece of a
                               # footprint's library name
VIA_IN_PAD_NEAR = 0.05    # mm: holes this near an ordinary pad's edge are counted apart (info), as the audit did
RETURN_REACH = 1.0        # mm, fast via to ground via, centre to centre (tools/launch_check.py RETURN_REACH; rows_B 170)
# gen/routes.py FAST_NAMES, copied 2026-12-01 (line 2783; is_fast(net) = any of these in the net's name).  The RF
# class's nets are added to it here (the netlist's classes, the board's .kicad_pro, build/netclasses.json).
FAST_NAMES = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK",
              "U301-CLK", "_MQ", "G0_Q", "G1_Q",
              "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2", "C308-Pad2", "C310-Pad2", "T201-Secondary",
              "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK", "U104-IN", "U104-OUT", "U201-D", "U301-D",
              "REF_OUT", "SQ_")
# The supply nets of rules 5 and 13, by the net's last name (wildcards); the last three are the heater nets.
RAILS = ("GND", "+5V", "+5V_SZG", "+3V3", "+3V3_SZG", "+3V3_RF", "+3V3_PLL", "+2V5_CML", "+2V8_GNSS", "VIO", "ISNS_*",
         "HEAT*_I", "Net-(R5??-Pad2)", "Net-(Q50?-C)")
HEATER = ("HEAT*_I", "Net-(R5??-Pad2)", "Net-(Q50?-C)")
POWER_VIA = (0.6, 0.3)    # mm pad, drill: the .kicad_pro's Power, Heater and GND classes ask this (rows_A 11)
# the shared via rule (SIMULATION_PLAN 5, written by ECP5 layout agent 12; audit item 17 rows "5 routing: vias as large
# as the room allows" and "15 vias: two vias at every layer change"; Pod layout agent 10, 2026-12-01), gated in rule 5
TRUNK_VIA = POWER_VIA     # (a) a trunk via: 0.60/0.30 or larger, two or more a layer change ...
VIA_AMPS = 1.0            # ... and 1.0 A or less a 0.30 mm drill (scaled with the drill), at sim/pi's rail current
TRUNK_W = 0.5             # mm: a rail track this wide is trunk copper; a via joining it (or a fill) to another layer is a trunk via
OTHER_VIA = (0.45, 0.25)  # (b) every other power or ground via
VIA_SMALL_OK = {}         # (c) a power or ground via under OTHER_VIA passes only with its reason here: net or "x,y" -> why
# rule 24 (Pod layout agent 10, from T2 and the coordinator, 2026-12-01): no supply copper beside or under a drain pour
DRAIN_SUPPLY = ("+5V", "+5V_HEAT*", "HEAT_BUS*", "+3V3_SZG", "+3V3_HEAT*")   # and every heater string's feed net
DRAIN_GAP = 0.5           # mm, supply copper on B.Cu or the layer next to it to the drain net's B.Cu copper
LONE_REACH = 1.5          # mm: a rail via with no second via of its net this near carries the current alone (m5.py)
LONE_GATED = ("+5V", "+2V5_CML") + HEATER      # the rails whose lone vias fail the gate (the highest currents)
GND_PAD_MAX = 3.0         # mm, SMD ground pad centre to its nearest ground via: none at this or more (rows_A 13)
GND_PAD_NEAR = 1.5        # mm: counted apart ("each ground pad gets its own via at the pad")
JACK_PITCH = 14.0         # mm, SMA to SMA along an edge, for a torque wrench (CLAUDE_PCB.md 6279; rows_C 11)
TAB_TO_EDGE = 1.0         # mm, a connector's mounting tab's copper to a slot or the outline (rows_C 18; DECISIONS B13)
# (the coordinator, 2026-12-01, audit B13) an EDGE-MOUNTED connector's mounting tabs sit about 0.4 mm from the board's
# edge by design, and a routed slot is the same milling as the outline: such tabs need 0.35 mm or more to any routed
# edge (slot or outline), above JLCPCB's 0.3 mm copper to routed edge; each is listed by name.  J901 (F9P A's GH-6 on
# the east edge, 0.38 mm from the cold slot) is accepted so, its P2f margin being worth more than a bridge under it
EDGE_TABS = {"J901": 0.35, "J902": 0.35, "J406": 0.35}
TAB_NAMES = r"^(|MP\d*|SH\d*|S\d+|MH\d*|SHIELD\d*|TAB\d*)$"     # a mounting tab: a pad with no number, or one named so
FIDUCIALS = 3             # per face that carries parts (rows_A 20, rows_B 102)
SHUNT_REACH = 0.3         # mm: gate 27, "a via in, or touching, its ground pad (centre within 0.3 mm of the pad's edge)"
SHUNT_TO = "centre"       # "centre": the handbook's and the audit's measure (pad edge to via centre).  "edge": pad edge
                          # to the via pad's edge, 0.225 mm less for a 0.45 mm via, which lets a via 0.2 mm off pass
RAIL_MIN_W = 0.2          # mm: thinner rail track is listed (info)
RAIL_MIN_W_NET = {"VIO": 0.3}   # VIO is 258 mm long and feeds nine chips (rows_A 16)
SMA_NAME = "SMA"          # a through-hole SMA jack: this in its footprint's name, and through-hole pads
# --- rules 14-23 (RC3 checks helper 2, 2026-12-01): docs/RC3_PLAN.md sections 3 and 7 and the coordinator's rulings of
# 2026-12-01 (docs/CLAUDE_PCB_AUDIT.md, "For RC3"; "item N" below is the audit's item)
KELVIN_R = "16.9k"        # a Kelvin tap of +2V5_CML: this resistor with a pad on a flip-flop's pin-12 net (the coordinator,
                          # 2026-12-01: "the Kelvin taps of +2V5_CML each its own net through its resistor at the flip-flop's
                          # pin 12"; item 4, RC3_PLAN item 4: "Kelvin taps as 0.15 mm lines from each flip-flop's pin 12 pad,
                          # not from the plane")
KELVIN_PINS = (("U201", "12"), ("U301", "12"))    # the transmit flip-flops' VCC pins the taps sense
HEAT_I = ("HEAT*_I",)     # a heater pass device: a Q part with a pin on one of these nets (its sense resistor's top)
HEAT33 = "3V3"            # the heater string whose feed net's name holds this is the 3.3 V string (RC3_PLAN section 3,
                          # row T: "the 3.3 V string has its own path from J1's 3.3 V pins: no copper shared with any rail
                          # that feeds the clock, PLL or RF regulators")
FEED_CONN = r"J1$"        # the carrier connector: the 3.3 V string's copper may meet its feed's other copper at its pads only
SERIES = r"^(TPS22975|NetTie)"   # (agent 11, RC3 rc3_4+) parts the 3.3 V string's own path passes through on its way to
#                           the connector: its high-side switch (U517) and the net tie at J1.40 (NT401); the walk steps
#                           through each to the part's other net with the most of its pins (VIN, not ON or VBIAS)
DRAIN_MIN = 120.0         # mm2 of drain/collector copper joined to each pass device's tab, all layers (RC3_PLAN D3: "each
                          # one's drain pour is a placement rule: 120 mm2 or more of compact B.Cu"; item 3, rows 12 and 15)
EDGE_PITCH = 4.0          # mm, ground via to ground via along the outline and each slot (items 17 "13 EMC" and "14
                          # stitching", the coordinator: "the edge band gets ground vias at 4 mm or closer"; CLAUDE_PCB.md
                          # gate 30, lambda/6 away from RF)
EDGE_BAND = 1.5           # mm: a ground via, or a plated ground hole, whose centre is this near an edge stitches it (the
                          # audit's band, row "13 EMC": "within 1.5 mm of the outline")
PROBE_REACH = 10.0        # mm, a DC test pad's centre to the nearest ground test pad's centre.  The coordinator's words are
                          # "a ground pad within a probe's ground-spring reach" (item 17, row "9 test points"); 10 mm is my
                          # figure for the longer ground springs sold for 5 mm passive probes (the short ones reach about
                          # 5 mm): a reach to be confirmed, not a measured one
TP_FAST = ("TP_",)        # a test point on a net named so, on an RF-class net or on a fast net must be an MMCX jack
SPARE_REACH = 1.0         # mm, a flip-flop feed string's rail-end pad to its capacitor's pad, edge to edge (item 15, the
                          # coordinator: a capacitor "at the rail end of each string, with its ground via"; CLAUDE_PCB.md
                          # gate 28: "an RF bypass on its cold pad, within 1 mm"); its ground pad to a ground via within
                          # GND_PAD_NEAR
FF_PART = "NB7V52M"       # the flip-flops whose outputs' feed strings (inductors in series to a rail) are walked
PLL_PART = "LMX2572"      # the PLL (U102 in RC2.1 and in RC3 revisions 1 and 2)
CP_FUNC = "cpout"         # its charge-pump pin's netlist function (CPout_12)
CP_VIA_CLEAR = 0.3        # mm: samples within the line's own via's radius plus this are its antipad (the layer change), skipped
CP_STEP = 0.2             # mm between samples along the charge-pump node's and the loop filter's tracks (item 12, row "14a
                          # ground": the coordinator, "the charge-pump node and the loop filter run over solid ground ...
                          # never over a power island")
PULLDOWNS = ("PLL_SYNC", "PLL_SYSREFREQ", "SPI_SCK", "SPI_MOSI")   # item 1, row "31 host absent": "adopted by the
PULLDOWN_OHMS = 100e3     # coordinator, 2026-12-01: 100 k to ground on PLL_SYNC, PLL_SYSREFREQ, SPI_SCK and SPI_MOSI"
VOID_PKG = "0402"         # rule 22 (info): fast-line pads of this package, and every MMCX jack's signal pad (item 17, rows
                          # "13 wide pads", "14 SMA launch", "46 RF": S5/S6 size the voids from the EM launch model)
LANE_LIMIT = 5.0          # ps, the lane match (RC3_PLAN D6; sim/pair_skew.py LANES), read from pair_skew's --out JSON
# --- rules 26-27 (helper to Pod layout agent 20, 2026-12-09; the coordinator's ruling "Two gates Pod layout agent 20 found
# unwritten", docs/review/DECISIONS.md)
FENCE_MIN = 1.5           # ground vias a mm of outer RF run within FENCE_REACH of it: CLAUDE_PCB.md gate 32 ("1.5 per mm at
                          # 5.8 GHz"), not loosened; RC2.1 read a median of 1.07, FFQB_B 0 in 8.0 mm (the audit's B/m3.py)
FENCE_REACH = 1.2         # mm, a ground via's (or plated ground hole's) centre to the run's centre line: the audit's measure
FENCE_RUN = 4.0           # mm of RF-class track on F.Cu or B.Cu: a net with less is not measured (the audit's floor)
FENCE_MIN_W = 0.25        # mm: the track measured, 0.25 mm and wider, as the audit's script (B/m3.py) measured, so RC2.1
                          # compares like for like (the coordinator, "Agent 20's two follow-ups").  Narrower RF-class copper
                          # on the outer layers (pair legs, bias feeds) is reported net by net, not gated
FENCE_GAP = 1.2           # mm, the longest stretch of run between fence vias on one side, reported against RC3_PLAN item 17's
                          # "fences at 1.2 mm on outer RF runs" (a target: the gate is FENCE_MIN)
UNC_LIMIT = 1.5           # mm, a gated pair's leg's longest uncoupled stretch (sim/pair_skew.py's uncoupled column, read from
                          # its --out JSON): RC3_PLAN item 7's "breakouts under 1.5 mm a leg"
UNC_LANES = ("TX0", "TX1", "RX0", "RX1", "LOOP0", "LOOP1")   # gated: the transceiver's lanes and the loop lines (the
                          # same 3.75 Gb/s stream: the coordinator, "Agent 20's two follow-ups"), by their names in
                          # gen/rc3_lanes.json's lane table (each pair's nets read from there); its injection and reference
                          # lanes are reported
UNC_CLOCK_HZ = 3.75e9     # gated: pair_skew's "clock" pairs at this frequency (its own list: the TX, sampler and PLL clocks)
UNC_MARGIN = 0.05         # mm: a leg is coupled where it runs at its pair's own designed gap within this, on the same layer
                          # (the coordinator, "What counts as coupled"): a lane's gap is gen/pairs.py's GAP (gen/rc3_lanes.json
                          # lays every lane at it); any other pair's, its net class's diff-pair gap in the board's .kicad_pro
                          # (gen/project.py CLASSES; a net in no class takes Default's)
RULES = ("decoupling", "ep_vias", "via_in_pad", "fast_return", "power_vias", "gnd_pad_via", "sma_legs", "jack_spacing",
         "pad_to_slot", "fiducials", "layer_marks", "shunt_gnd", "rail_width",
         "kelvin", "heat33_path", "drain_pour", "edge_stitch", "tp_ground", "spare_caps", "cp_ground", "pulldowns",
         "void_size", "lane_match", "drain_guard", "copper_short", "fence_density", "uncoupled")
# --compare: a rule whose number is better high (the rest: better low)
HIGH_BETTER = ("jack_spacing", "pad_to_slot", "fiducials", "layer_marks", "drain_pour")


# ---------------------------------------------------------------------------------------------------------------------
# geometry, without numpy or shapely (KiCad's Python has neither)
# ---------------------------------------------------------------------------------------------------------------------
def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _cross(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def seg_seg(a, b, c, d):
    d1, d2 = _cross(c[0], c[1], d[0], d[1], a[0], a[1]), _cross(c[0], c[1], d[0], d[1], b[0], b[1])
    d3, d4 = _cross(a[0], a[1], b[0], b[1], c[0], c[1]), _cross(a[0], a[1], b[0], b[1], d[0], d[1])
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt_seg(a[0], a[1], c[0], c[1], d[0], d[1]), pt_seg(b[0], b[1], c[0], c[1], d[0], d[1]),
               pt_seg(c[0], c[1], a[0], a[1], b[0], b[1]), pt_seg(d[0], d[1], a[0], a[1], b[0], b[1]))


def in_poly(poly, x, y):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def pt_poly(poly, x, y):
    """Distance from a point to a filled polygon: 0 inside."""
    if in_poly(poly, x, y):
        return 0.0
    return min(pt_seg(x, y, poly[i - 1][0], poly[i - 1][1], poly[i][0], poly[i][1]) for i in range(len(poly)))


def poly_seg(poly, a, b):
    """Distance from a filled polygon to a segment."""
    if in_poly(poly, a[0], a[1]):
        return 0.0
    return min(seg_seg(poly[i - 1], poly[i], a, b) for i in range(len(poly)))


def poly_poly(p, q):
    """Distance between two filled polygons."""
    if in_poly(q, p[0][0], p[0][1]) or in_poly(p, q[0][0], q[0][1]):
        return 0.0
    return min(seg_seg(p[i - 1], p[i], q[j - 1], q[j]) for i in range(len(p)) for j in range(len(q)))


def arc_pts(s, m, e, n=12):
    """The arc through s, m, e as n chords."""
    ax, ay = s; bx, by = m; cx, cy = e
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return [s, e]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, a1, a2 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))
    two = 2 * math.pi
    sweep = (a2 - a0) % two
    if (a1 - a0) % two > sweep:                 # the middle point is on the other way round
        sweep -= two
    return [(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]


class Grid:
    """Points (x, y, payload) in square buckets: the nearest one, and all within a radius."""

    def __init__(self, pts, cell=1.0):
        self.c, self.d, self.n = cell, {}, len(pts)
        for p in pts:
            self.d.setdefault((math.floor(p[0] / cell), math.floor(p[1] / cell)), []).append(p)
        ks = list(self.d)
        self.box = (min(k[0] for k in ks), min(k[1] for k in ks), max(k[0] for k in ks), max(k[1] for k in ks)) if ks else None

    def nearest(self, x, y, skip=None):
        """(distance, point), or (None, None) with no point (skip: a point to leave out, by identity)."""
        if self.box is None:
            return None, None
        c, d = self.c, self.d
        gx, gy = math.floor(x / c), math.floor(y / c)
        i0, j0, i1, j1 = self.box
        first = max(i0 - gx, gx - i1, j0 - gy, gy - j1, 0)                 # the first ring that can hold a point
        last = max(abs(gx - i0), abs(gx - i1), abs(gy - j0), abs(gy - j1))  # the last that can
        best, bp = None, None
        for k in range(first, last + 1):
            cells = [(i, j) for i in range(gx - k, gx + k + 1) for j in ((gy - k, gy + k) if k else (gy,))]
            cells += [(i, j) for j in range(gy - k + 1, gy + k) for i in (gx - k, gx + k)]
            for cell in cells:
                for p in d.get(cell, ()):
                    if p is not skip:
                        q = math.hypot(p[0] - x, p[1] - y)
                        if best is None or q < best:
                            best, bp = q, p
            if best is not None and best <= k * c:      # every bucket not yet read is farther than k cells
                break
        return best, bp

    def within(self, x, y, r):
        c, out = self.c, []
        for i in range(math.floor((x - r) / c), math.floor((x + r) / c) + 1):
            for j in range(math.floor((y - r) / c), math.floor((y + r) / c) + 1):
                for p in self.d.get((i, j), ()):
                    if math.hypot(p[0] - x, p[1] - y) <= r:
                        out.append(p)
        return out


def median(v):
    v = sorted(v)
    n = len(v)
    return 0.0 if not n else v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def short(net):
    return net.split("/")[-1]


def is_fast(net):
    return any(s in net for s in FAST_NAMES)


def like(net, patterns):
    s = short(net)
    return any(fnmatch.fnmatchcase(s, p) for p in patterns)


def at(x, y):
    return "(%.1f, %.1f)" % (x, y)


# ---------------------------------------------------------------------------------------------------------------------
# the board and the netlist as plain lists
# ---------------------------------------------------------------------------------------------------------------------
class Pad:
    __slots__ = ("fp", "ref", "num", "net", "x", "y", "w", "h", "kind", "front", "back", "drill", "obj", "_poly", "ep",
                 "cu", "flash")
    XY = None                                    # page position to board mm: the Board sets it

    def poly(self):
        if self._poly is None:
            L = pcbnew.F_Cu if self.front else pcbnew.B_Cu
            s = self.obj.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
            o = s.Outline(0) if s.OutlineCount() else None
            self._poly = [Pad.XY(o.CPoint(i)) for i in range(o.PointCount())] if o else []
            if len(self._poly) < 3:              # no shape on that layer: the pad's box
                w, h = self.w / 2, self.h / 2
                self._poly = [(self.x - w, self.y - h), (self.x + w, self.y - h), (self.x + w, self.y + h), (self.x - w, self.y + h)]
        return self._poly

    def name(self):
        return "%s.%s" % (self.ref, self.num or "-")


LOADS = [0]


def load_board(path):
    """pcbnew.LoadBoard; a second board in one process (--compare) has wx's image-handler notes sent to /dev/null."""
    if not LOADS[0]:
        LOADS[0] += 1
        return pcbnew.LoadBoard(path)
    sys.stderr.flush()
    keep, null = os.dup(2), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 2)
    try:
        return pcbnew.LoadBoard(path)
    finally:
        os.dup2(keep, 2)
        os.close(null)
        os.close(keep)


class Board:
    def __init__(self, path, pin):
        self.path = path
        self.cx, self.cy = board_frame.corner(path)
        b = self.b = load_board(path)
        to = pcbnew.ToMM
        self.xy = lambda v: (to(v.x) - self.cx, to(v.y) - self.cy)
        Pad.XY = staticmethod(self.xy)
        lay = b.GetLayerName
        self.stack = [lay(L) for L in b.GetEnabledLayers().CuStack()]          # copper layers, top to bottom
        self.lid = dict((lay(L), L) for L in b.GetEnabledLayers().CuStack())
        kinds = {pcbnew.PAD_ATTRIB_PTH: "pth", pcbnew.PAD_ATTRIB_SMD: "smd", pcbnew.PAD_ATTRIB_CONN: "smd",
                 pcbnew.PAD_ATTRIB_NPTH: "npth"}
        self.fps, self.pads, self.mismatch, self.unlisted = [], [], [], 0
        for f in b.GetFootprints():
            ref = f.GetReference()
            x, y = self.xy(f.GetPosition())
            fp = dict(ref=ref, value=f.GetValue(), lib=str(f.GetFPID().GetLibItemName()), side="B" if f.IsFlipped() else "F",
                      x=x, y=y, dnp=bool(f.IsDNP()), nopos=bool(f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES),
                      pads=[], obj=f)
            for p in f.Pads():
                if not p.IsOnCopperLayer():
                    continue                      # a paste or mask window: no copper
                q = Pad()
                q.fp, q.ref, q.num, q.obj, q._poly, q.ep = fp, ref, p.GetNumber(), p, None, False
                q.x, q.y = self.xy(p.GetPosition())
                q.front, q.back = p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu)
                sz = p.GetSize(pcbnew.F_Cu if q.front else pcbnew.B_Cu)
                q.w, q.h = to(sz.x), to(sz.y)
                q.kind = kinds.get(p.GetAttribute(), "smd")
                q.drill = to(p.GetDrillSize().x)
                q.cu = frozenset(L for L in self.stack if p.IsOnLayer(self.lid[L]))     # its copper (a hole's barrel)
                q.flash = frozenset(L for L in q.cu if q.kind != "pth" or p.FlashLayer(self.lid[L]))  # its lands
                bn = p.GetNetname()
                nn = pin.get((ref, q.num))
                if nn is None:
                    self.unlisted += 1 if bn else 0
                elif nn[0] != bn:
                    self.mismatch.append((q.name(), bn, nn[0]))
                q.net = nn[0] if nn is not None else bn      # the netlist's net for the pin; the board's without one
                fp["pads"].append(q)
                self.pads.append(q)
            self.fps.append(fp)
        self.vias, self.segs, self.tracks = [], [], []
        for t in b.GetTracks():
            net = t.GetNetname()
            c = t.GetClass()
            if c == "PCB_VIA":
                x, y = self.xy(t.GetPosition())
                i0, i1 = sorted((self.stack.index(lay(t.TopLayer())), self.stack.index(lay(t.BottomLayer()))))
                self.vias.append((x, y, dict(net=net, size=to(t.GetWidth(t.TopLayer())), drill=to(t.GetDrillValue()),
                                             top=t.TopLayer(), bot=t.BottomLayer(), span=frozenset(self.stack[i0:i1 + 1]),
                                             obj=t)))
            else:
                self.tracks.append((t, net, lay(t.GetLayer())))
                pts = [self.xy(t.GetStart()), self.xy(t.GetEnd())]
                if c == "PCB_ARC":
                    pts = arc_pts(pts[0], self.xy(t.GetMid()), pts[1])
                for a, e in zip(pts, pts[1:]):
                    self.segs.append((a, e, to(t.GetWidth()), lay(t.GetLayer()), net))
        self.by_net = collections.defaultdict(list)          # the pads of each net (the netlist's net)
        for q in self.pads:
            self.by_net[q.net].append(q)
        self._fills = self._sgrid = self._vgrid = self._pgrid = None
        self.gnd = Grid([v for v in self.vias if short(v[2]["net"]) == "GND"], 1.0)
        # Edge.Cuts: every shape as segments, chained into loops; the loop with the largest box is the outline
        loops = []
        shapes = [d for d in b.GetDrawings() if d.GetClass() == "PCB_SHAPE"]
        shapes += [g for f in b.GetFootprints() for g in f.GraphicalItems() if g.GetClass() == "PCB_SHAPE"]
        open_ = []
        self.shapes = shapes
        for d in shapes:
            if lay(d.GetLayer()) != "Edge.Cuts":
                continue
            k = d.GetShape()
            if k == pcbnew.SHAPE_T_SEGMENT:
                open_.append([self.xy(d.GetStart()), self.xy(d.GetEnd())])
            elif k == pcbnew.SHAPE_T_ARC:
                open_.append(arc_pts(self.xy(d.GetStart()), self.xy(d.GetArcMid()), self.xy(d.GetEnd())))
            elif k == pcbnew.SHAPE_T_RECT:
                (x0, y0), (x1, y1) = self.xy(d.GetStart()), self.xy(d.GetEnd())
                loops.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
            elif k == pcbnew.SHAPE_T_CIRCLE:
                (x0, y0), r = self.xy(d.GetCenter()), to(d.GetRadius())
                loops.append([(x0 + r * math.cos(i * math.pi / 16), y0 + r * math.sin(i * math.pi / 16)) for i in range(33)])
            elif k == pcbnew.SHAPE_T_POLY:
                ps = d.GetPolyShape()
                for i in range(ps.OutlineCount()):
                    o = ps.Outline(i)
                    pts = [self.xy(o.CPoint(j)) for j in range(o.PointCount())]
                    loops.append(pts + pts[:1])
        # chain the open pieces by their ends
        key = lambda p: (round(p[0], 3), round(p[1], 3))
        parent = {}

        def find(a):
            while parent.setdefault(a, a) != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for pts in open_:
            parent[find(key(pts[0]))] = find(key(pts[-1]))
        groups = collections.defaultdict(list)
        for pts in open_:
            groups[find(key(pts[0]))].append(pts)
        chains = [[(a, e) for pts in g for a, e in zip(pts, pts[1:])] for g in groups.values()]
        chains += [[(a, e) for a, e in zip(pts, pts[1:])] for pts in loops]

        def box(ch):
            xs = [p[0] for s in ch for p in s]; ys = [p[1] for s in ch for p in s]
            return min(xs), min(ys), max(xs), max(ys)
        chains.sort(key=lambda ch: -(box(ch)[2] - box(ch)[0]) * (box(ch)[3] - box(ch)[1]))
        self.outline = chains[0] if chains else []
        self.obox = box(chains[0]) if chains else (0, 0, 0, 0)
        self.slots = [(box(ch), ch) for ch in chains[1:]]
        self.edges = [(a, e, "the outline") for a, e in self.outline]
        for bx, ch in self.slots:
            self.edges += [(a, e, "the slot at x %.1f-%.1f, y %.1f-%.1f" % (bx[0], bx[2], bx[1], bx[3])) for a, e in ch]
        self._mark_exposed()

    def _mark_exposed(self):
        """Exposed pads and tabs: an SMD pad over EP_PAD_MIN square and EP_PAD_RATIO times its footprint's median SMD
        pad, on a part with three or more SMD pads (the audit's test, C/geo2.py)."""
        for fp in self.fps:
            smd = [p for p in fp["pads"] if p.kind == "smd"]
            if len(smd) < 3:
                continue
            med = sorted(p.w * p.h for p in smd)[len(smd) // 2]
            big = [p for p in smd if p.w * p.h > EP_PAD_MIN * EP_PAD_MIN and p.w * p.h >= EP_PAD_RATIO * med]
            for p in big:
                p.ep = True
            # (agent 19) a ground pad under the body, whatever its size: inside the other SMD pads' centres' box
            if len(smd) >= 4 and re.match(EP_REFS, fp["ref"]):
                for p in smd:
                    if p.ep or not p.net or short(p.net) != "GND":
                        continue
                    o = [q for q in smd if q.num != p.num]
                    if len(o) < 3:
                        continue
                    x0, x1 = min(q.x for q in o), max(q.x for q in o)
                    y0, y1 = min(q.y for q in o), max(q.y for q in o)
                    if x0 + EP_UNDER_INSET <= p.x <= x1 - EP_UNDER_INSET and y0 + EP_UNDER_INSET <= p.y <= y1 - EP_UNDER_INSET:
                        p.ep = True
                        big.append(p)
            # an exposed pad drawn as several pads (TPS7A94's ears, a filter's ground land): the pads of its number and
            # net that touch it are part of it (not a SOT-223's middle pin, which only shares its tab's number)
            grew = bool(big)
            while grew:
                grew = False
                for p in smd:
                    if not p.ep and p.num and any(
                            p.num == q.num and p.net == q.net and abs(p.x - q.x) <= (p.w + p.h + q.w + q.h) / 2
                            and abs(p.y - q.y) <= (p.w + p.h + q.w + q.h) / 2 and poly_poly(p.poly(), q.poly()) <= EP_EDGE
                            for q in smd if q.ep):
                        p.ep = grew = True


def read_netlist(path):
    """({(ref, pin): (net, pin function, pin type)}, {net: class}, {ref: dict(value, footprint, dnp)}).  dnp: KiCad's own
    "dnp" property, or a "Production" field reading DNP (how gen/ marks a part fitted on the prototype only)."""
    with open(path, encoding="utf-8") as fh:
        doc = sexp.parse(fh.read())[0]
    k, ks, v = sexp.kid, sexp.kids, sexp.val
    pin, cls, comp = {}, {}, {}
    for n in ks(k(doc, "nets"), "net"):
        name = v(k(n, "name"))
        cls[name] = v(k(n, "class")) if k(n, "class") else None
        for x in ks(n, "node"):
            pin[(v(k(x, "ref")), v(k(x, "pin")))] = (name, v(k(x, "pinfunction")) if k(x, "pinfunction") else "",
                                                     v(k(x, "pintype")) if k(x, "pintype") else "")
    for c in ks(k(doc, "components") or [], "comp"):
        fields = dict((v(k(f, "name")), v(f, 2) if len(f) > 2 else "") for f in ks(k(c, "fields") or [], "field"))
        props = set(v(k(q, "name")) for q in ks(c, "property"))
        comp[v(k(c, "ref"))] = dict(value=v(k(c, "value")) if k(c, "value") else "",
                                    footprint=v(k(c, "footprint")) if k(c, "footprint") else "",
                                    dnp="dnp" in props or fields.get("Production", "").upper() == "DNP")
    return pin, cls, comp


def rf_nets(board_path, cls, names):
    """The RF class's nets among `names`, and where they came from: the netlist's classes, the .kicad_pro beside the
    board (its patterns), build/netclasses.json."""
    rf, src = set(n for n in names if cls.get(n) == "RF"), []
    if rf:
        src.append("netlist %d" % len(rf))
    pro = os.path.splitext(board_path)[0] + ".kicad_pro"
    if os.path.exists(pro):
        try:
            pats = [p["pattern"] for p in json.load(open(pro))["net_settings"].get("netclass_patterns") or []
                    if p.get("netclass") == "RF"]
            hit = set(n for n in names if any(n == p or fnmatch.fnmatchcase(n, p) for p in pats))
            src.append(".kicad_pro %d" % len(hit))
            rf |= hit
        except (ValueError, KeyError):
            pass
    nc = os.path.join(ROOT, "build", "netclasses.json")
    if os.path.exists(nc):
        try:
            hit = set(json.load(open(nc)).get("RF", [])) & set(names)
            src.append("netclasses.json %d" % len(hit))
            rf |= hit
        except ValueError:
            pass
    return rf, ", ".join(src) or "no source"


# ---------------------------------------------------------------------------------------------------------------------
# the rules.  Each returns dict(status, text, number, limit, items...) ; status "PASS", "FAIL" or "info"
# ---------------------------------------------------------------------------------------------------------------------
def R(ok, text, **kw):
    kw.update(status="info" if ok is None else "PASS" if ok else "FAIL", text=text)
    return kw


# ---------------------------------------------------------------------------------------------------------------------
# (agent 23f, 2026-12-15, the coordinator's ruling) decoupling by copper path: the shortest copper from a supply pin's pad
# to its capacitor's pad, vias counted, as build/rc3/a23/r10/cappath/cap_path.py measures it on a pi extract (C415 stood
# 2.1 mm, centre to centre, from U405's OUT pins on 10f7d and its planned copper ran 14.3 mm; the centre rule passed it)
# ---------------------------------------------------------------------------------------------------------------------
def cu_path(net, pa, pb, win=None):
    """(mm, vias) of the shortest copper path on `net` from pad pa's edge to pad pb's edge, or None with no copper between
    them: tracks as centre lines split at every contact (an end on another track, a via, a pad, a fill), a track's run
    inside a pad counting 0; vias joining the layers they span; zone fills joining their contacts by straight lines (a
    plane's shortest path with nothing standing between them: a lower bound past an obstacle).  Only the copper within
    `win` mm (DECOUPLE_PATH_WIN) of the box round the two pads is read: a path that leaves it is far over the bar."""
    win = DECOUPLE_PATH_WIN if win is None else win
    x0, y0 = min(pa.x, pb.x) - win, min(pa.y, pb.y) - win
    x1, y1 = max(pa.x, pb.x) + win, max(pa.y, pb.y) + win
    sn = short(net)
    if getattr(BRD, "_cu_net", None) is None:
        BRD._cu_net = collections.defaultdict(lambda: ([], [], []))
        for (a, e, w, L, n) in BRD.segs:
            BRD._cu_net[short(n)][0].append((a, e, w, L))
        for (x, y, v) in BRD.vias:
            BRD._cu_net[short(v["net"])][1].append((x, y, v["size"] / 2, v["span"]))
        for q in BRD.pads:
            BRD._cu_net[short(q.net)][2].append(q)
    segs_, vias_, pads_ = BRD._cu_net[sn]
    inwin = lambda x, y, r=0.0: x0 - r <= x <= x1 + r and y0 - r <= y <= y1 + r
    T = [s_ for s_ in segs_ if inwin(*s_[0], s_[2]) or inwin(*s_[1], s_[2])]
    Vs = [v_ for v_ in vias_ if inwin(v_[0], v_[1], v_[2])]
    P = [q for q in pads_ if inwin(q.x, q.y, max(q.w, q.h))]
    if pa not in P:
        P.append(pa)
    if pb not in P:
        P.append(pb)
    fills()
    Z = [f for L in BRD._fill_on for f in BRD._fill_on[L] if short(f.net) == sn and
         f.box[0] <= x1 and f.box[2] >= x0 and f.box[1] <= y1 and f.box[3] >= y0]
    G = collections.defaultdict(list)
    split = [dict() for _ in T]
    zc = collections.defaultdict(list)                  # fill index -> [(node, x, y, pad or None)]

    def edge(a, b, d):
        G[a].append((b, d))
        G[b].append((a, d))

    def tn(i, s):
        s = round(s, 4)
        split[i][s] = True
        return ("t", i, s)

    def proj(i, x, y):
        (ax, ay), (ex, ey) = T[i][0], T[i][1]
        dx, dy = ex - ax, ey - ay
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        return t * math.sqrt(L2), (ax + t * dx, ay + t * dy)

    def exit_s(i, poly):
        """The track's run inside the pad: (s_in, s_out) of the part inside, by bisection from an inside end."""
        (ax, ay), (ex, ey) = T[i][0], T[i][1]
        n = math.hypot(ex - ax, ey - ay)
        ina, ine = in_poly(poly, ax, ay), in_poly(poly, ex, ey)
        if ina and ine:
            return 0.0, n
        lo, hi = (0.0, 1.0) if ina else (1.0, 0.0)      # lo inside, hi outside
        for _ in range(20):
            m = (lo + hi) / 2
            if in_poly(poly, ax + m * (ex - ax), ay + m * (ey - ay)):
                lo = m
            else:
                hi = m
        return (0.0, lo * n) if ina else (lo * n, n)

    for i, (a, e, w, L) in enumerate(T):
        n = math.hypot(e[0] - a[0], e[1] - a[1])
        tn(i, 0.0)
        tn(i, n)
        for j, (a2, e2, w2, L2) in enumerate(T):        # this track's ends on the other tracks of its layer
            if j == i or L2 != L:
                continue
            for (px, py), se in ((a, 0.0), (e, n)):
                d = pt_seg(px, py, a2[0], a2[1], e2[0], e2[1])
                if d <= (w + w2) / 2 + EPS:
                    edge(tn(i, se), tn(j, proj(j, px, py)[0]), d)
        for k, (vx, vy, r, span) in enumerate(Vs):
            if L in span:
                d = pt_seg(vx, vy, a[0], a[1], e[0], e[1])
                if d <= r + w / 2 + EPS:
                    edge(("v", k), tn(i, proj(i, vx, vy)[0]), d)
        for m, q in enumerate(P):
            if L not in q.cu:
                continue
            poly = q.poly()
            if poly_seg(poly, a, e) > w / 2 + EPS:
                continue
            if in_poly(poly, a[0], a[1]) or in_poly(poly, e[0], e[1]):
                for s in exit_s(i, poly):
                    edge(("p", m), tn(i, s), 0.0)
            else:                                        # a track that only touches the pad
                s, (px, py) = proj(i, q.x, q.y)
                edge(("p", m), tn(i, s), max(0.0, pt_poly(poly, px, py) - w / 2))
        for k, f in enumerate(Z):
            if f.layer == L:
                for (px, py), se in ((a, 0.0), (e, n)):
                    if fill_hit(f, px, py, w / 2):
                        zc[k].append((tn(i, se), px, py, None))
    for k, (vx, vy, r, span) in enumerate(Vs):
        for m, q in enumerate(P):
            if q.cu & span and pt_poly(q.poly(), vx, vy) <= r + EPS:
                edge(("v", k), ("p", m), 0.0)
        for z, f in enumerate(Z):
            if f.layer in span and fill_hit(f, vx, vy, r):
                zc[z].append((("v", k), vx, vy, None))
    for m, q in enumerate(P):
        for z, f in enumerate(Z):
            if f.layer in q.cu and fill_hit(f, q.x, q.y, min(q.w, q.h) / 2):
                zc[z].append((("p", m), q.x, q.y, q))
    for z, cs in zc.items():                             # a fill: its contacts joined by straight lines
        for u in range(len(cs)):
            for v in range(u + 1, len(cs)):
                (na, xa, ya, qa), (nb, xb, yb, qb) = cs[u], cs[v]
                if na == nb:
                    continue
                if qa is not None and qb is not None:
                    d = poly_poly(qa.poly(), qb.poly())
                elif qa is not None:
                    d = pt_poly(qa.poly(), xb, yb)
                elif qb is not None:
                    d = pt_poly(qb.poly(), xa, ya)
                else:
                    d = math.hypot(xa - xb, ya - yb)
                edge(na, nb, d)
    for i in range(len(T)):
        ss = sorted(split[i])
        for s0, s1 in zip(ss, ss[1:]):
            edge(("t", i, s0), ("t", i, s1), s1 - s0)
    src, dst = ("p", P.index(pa)), ("p", P.index(pb))
    best, prev, h = {src: 0.0}, {}, [(0.0, 0, src)]
    c = 1
    while h:
        d, _, u = heapq.heappop(h)
        if u == dst:
            nv, x = 0, u
            while x in prev:
                x = prev[x]
                nv += x[0] == "v"
            return round(d, 2), nv
        if d > best.get(u, 1e9):
            continue
        for v, w in G[u]:
            if d + w < best.get(v, 1e9):
                best[v], prev[v] = d + w, u
                c += 1
                heapq.heappush(h, (d + w, c, v))
    return None


def decoupling():
    """Rule 1.  A supply pin: a numbered pad of a U part whose net's name starts with "+" or is VIO (ISNS_ nets, the
    shunts' upstream side, left out) and which the netlist types power_in or power_out; a pin with no pin type in the
    netlist counts.  Pins the netlist types otherwise on those nets (INA3221 sense inputs, straps, pull-ups to a rail)
    are counted apart and not gated: a capacitor at them decouples nothing.  Capacitors: fitted C parts with one pad on
    the pin's net and the other on GND, either face.
    (Agent 23f, 2026-12-15, the coordinator's ruling on the placement audit: C482 had drifted 8 mm from U406's output
    unseen, the ISNS_ nets being left out.)  An ISNS_ net is a regulator's output before its shunt: its power_out pin
    (the LDO's OUT) is gated too, against EVERY capacitor to GND on the net, not only the nearest (each is an output
    capacitor of that regulator, and each must stand at its pin), at the same DECOUPLE_MAX.  Its other pins (the
    INA3221's IN+, the LDO's SNS and second OUT pad, typed input or passive) are not gated."""
    rail = lambda n: (short(n).startswith("+") or short(n) == "VIO") and "ISNS_" not in n
    caps = collections.defaultdict(list)
    for fp in BRD.fps:
        if re.match(r"C\d", fp["ref"]) and not fp["dnp"] and len(fp["pads"]) == 2:
            a, b = fp["pads"]
            for p, o in ((a, b), (b, a)):
                if short(o.net) == "GND" and rail(p.net):
                    caps[p.net].append((p.x, p.y, fp, p))
    caps = {n: Grid(v, 2.0) for n, v in caps.items()}
    rows, other, seen = [], [], set()
    for fp in BRD.fps:
        if not re.match(r"U\d", fp["ref"]):
            continue
        for p in fp["pads"]:
            if not p.num or not rail(p.net) or (fp["ref"], p.num) in seen:
                continue
            seen.add((fp["ref"], p.num))
            fn, pt = PIN.get((fp["ref"], p.num), ("", "", ""))[1:]
            g = caps.get(p.net)
            d, c = g.nearest(p.x, p.y) if g else (None, None)
            row = dict(d=round(d, 2) if d is not None else 999.0, pin=p.name(), part=fp["value"], fn=fn, net=short(p.net),
                       cap=(c[2]["ref"] + ("" if c[2]["side"] == fp["side"] else " (other face)")) if c else "none on the net",
                       at=(round(p.x, 2), round(p.y, 2)))
            if g and pt in ("power_in", "power_out", ""):     # (agent 23f) the shortest copper path to a capacitor of the net
                best_ = None
                for c_ in g.within(p.x, p.y, DECOUPLE_PATH_WIN):
                    r_ = cu_path(p.net, p, c_[3])
                    if r_ is not None and (best_ is None or r_[0] < best_[0]):
                        best_ = (r_[0], r_[1], c_[2]["ref"])
                if best_ is None:                         # none within the window: the nearest, over the board
                    c_ = g.nearest(p.x, p.y)[1]
                    r_ = cu_path(p.net, p, c_[3], win=DECOUPLE_PATH_FAR) if c_ else None
                    best_ = (r_[0], r_[1], c_[2]["ref"]) if r_ else None
                row["path"], row["path_vias"], row["path_cap"] = best_ if best_ else (None, None, None)
                row["path_gate"] = short(p.net) in DECOUPLE_PATH_RAILS
            opt = any(fp["value"].startswith(v) and p.num == n for v, n in DECOUPLE_OPTIONAL)
            if opt:
                row["why"] = "capacitor optional (data sheet)"
            (rows if pt in ("power_in", "power_out", "") and not opt else other).append(row)
    isns = collections.defaultdict(list)          # (agent 23f) each ISNS_ net's capacitors to GND: the regulator's outputs
    for fp in BRD.fps:
        if re.match(r"C\d", fp["ref"]) and not fp["dnp"] and len(fp["pads"]) == 2:
            a, b = fp["pads"]
            for p, o in ((a, b), (b, a)):
                if short(o.net) == "GND" and short(p.net).startswith("ISNS_"):
                    isns[p.net].append((p, fp))
    for fp in BRD.fps:
        if not re.match(r"U\d", fp["ref"]):
            continue
        for p in fp["pads"]:
            if not p.num or not short(p.net).startswith("ISNS_") or (fp["ref"], p.num, "isns") in seen:
                continue
            seen.add((fp["ref"], p.num, "isns"))
            fn, pt = PIN.get((fp["ref"], p.num), ("", "", ""))[1:]
            if pt != "power_out":
                continue
            for c, cfp in (isns.get(p.net) or [(None, None)]):
                d = math.hypot(c.x - p.x, c.y - p.y) if c is not None else None
                r_ = cu_path(p.net, p, c) if c is not None else None      # (agent 23f) this capacitor's own copper path
                if c is not None and r_ is None:
                    r_ = cu_path(p.net, p, c, win=DECOUPLE_PATH_FAR)     # (it leaves the window: over the board)
                rows.append(dict(d=round(d, 2) if d is not None else 999.0, pin=p.name(), part=fp["value"], fn=fn,
                                 net=short(p.net), at=(round(p.x, 2), round(p.y, 2)),
                                 cap=(cfp["ref"] + ("" if cfp["side"] == fp["side"] else " (other face)")) if cfp else
                                 "none on the net", why="regulator output before its shunt: every capacitor on it",
                                 path=r_[0] if r_ else None, path_vias=r_[1] if r_ else None,
                                 path_cap=cfp["ref"] if (cfp and r_) else None, path_gate=True))
    nrss = []                                     # (agent 23f) each NR/SS pin to each capacitor to GND on its net
    ncap = collections.defaultdict(list)
    for fp in BRD.fps:
        if re.match(r"C\d", fp["ref"]) and not fp["dnp"] and len(fp["pads"]) == 2:
            a, b = fp["pads"]
            for p, o in ((a, b), (b, a)):
                if short(o.net) == "GND" and any(k in p.net for k in DECOUPLE_PATH_NRSS):
                    ncap[p.net].append((p, fp))
    for fp in BRD.fps:
        if not re.match(r"U\d", fp["ref"]):
            continue
        for p in fp["pads"]:
            if not p.num or not any(k in p.net for k in DECOUPLE_PATH_NRSS) or (fp["ref"], p.num, "nrss") in seen:
                continue
            seen.add((fp["ref"], p.num, "nrss"))
            for c, cfp in (ncap.get(p.net) or [(None, None)]):
                r_ = cu_path(p.net, p, c) if c is not None else None
                if c is not None and r_ is None:
                    r_ = cu_path(p.net, p, c, win=DECOUPLE_PATH_FAR)
                nrss.append(dict(d=round(math.hypot(c.x - p.x, c.y - p.y), 2) if c is not None else 999.0, pin=p.name(),
                                 part=fp["value"], net=short(p.net), at=(round(p.x, 2), round(p.y, 2)),
                                 cap=cfp["ref"] if cfp else "none on the net", why="NR/SS: every capacitor on it",
                                 path=r_[0] if r_ else None, path_vias=r_[1] if r_ else None,
                                 path_cap=cfp["ref"] if (cfp and r_) else None, path_gate=True))
    rows.sort(key=lambda r: -r["d"])
    d = [r["d"] for r in rows]
    n3, n5 = sum(1 for v in d if v > DECOUPLE_MAX), sum(1 for v in d if v > DECOUPLE_FAR)
    worst = "; ".join("%s %s %s %.1f mm to %s at %s" % (r["pin"], r["part"][:10], r["net"], r["d"], r["cap"], at(*r["at"]))
                      for r in rows[:3])
    for r in rows:
        r["target"] = DECOUPLE_TARGET_RF if re.search(DECOUPLE_RF, r["part"]) else DECOUPLE_TARGET
    t_rf = [r for r in rows if r["target"] == DECOUPLE_TARGET_RF]
    o_rf = sum(1 for r in t_rf if r["d"] > r["target"])
    allp = rows + nrss                            # (agent 23f) copper path: gated (low-noise rails, ISNS_ OUT, NR/SS) and info
    pm = sorted([r for r in allp if r.get("path") is not None and r.get("path_gate")], key=lambda r: -r["path"])
    pi_ = sorted([r for r in allp if r.get("path") is not None and not r.get("path_gate")], key=lambda r: -r["path"])
    np_ = sum(1 for r in pm if r["path"] > DECOUPLE_PATH_MAX)
    ni = sum(1 for r in pi_ if r["path"] > DECOUPLE_PATH_MAX)
    nj = sum(1 for r in allp if r.get("path_gate") and r.get("path") is None and r["cap"] != "none on the net")
    fmt = lambda r: "%s %s %.1f mm, %d via(s), to %s" % (r["pin"], r["net"], r["path"], r["path_vias"], r["path_cap"])
    pworst = "; ".join(fmt(r) for r in pm if r["path"] > DECOUPLE_PATH_MAX) or (
        "worst %s" % fmt(pm[0]) if pm else "none measured")
    iworst = "; ".join(fmt(r) for r in pi_ if r["path"] > DECOUPLE_PATH_MAX)
    o_rest = sum(1 for r in rows if r["target"] == DECOUPLE_TARGET and r["d"] > r["target"])
    return R(n3 == 0 and np_ == 0, ("%d supply pins, median %.2f mm, %d over %.1f mm and %d over %.1f mm against 0 over %.1f; "
                       "copper path, pad edge to pad edge with vias, gated (%s, ISNS_ OUT, NR/SS; %d pins): %d over %.1f mm "
                       "against 0 (%s), %d not yet joined (not gated); other rails' pins (info): %d over %.1f mm (%s); targets "
                       "(reported): %d of %d RF and clock pins over %.0f mm, %d of %d others over %.0f mm; worst: %s") % (
                 len(rows), median(d), n3, DECOUPLE_MAX, n5, DECOUPLE_FAR, DECOUPLE_MAX, ", ".join(DECOUPLE_PATH_RAILS),
                 len(pm), np_, DECOUPLE_PATH_MAX, pworst, nj, ni, DECOUPLE_PATH_MAX, iworst or "none", o_rf, len(t_rf),
                 DECOUPLE_TARGET_RF, o_rest, len(rows) - len(t_rf), DECOUPLE_TARGET, worst) + (
             " (%d more U pins sit on rails but are not typed as supply in the netlist, %d of them over %.1f mm: not gated)" % (
                 len(other), sum(1 for r in other if r["d"] > DECOUPLE_MAX), DECOUPLE_MAX)),
             number=n3 + np_, limit=0, pins=len(rows), median=round(median(d), 2), over3=n3, over5=n5, over_target_rf=o_rf,
             over_path=np_, path_unjoined=nj, path_median=round(median([r["path"] for r in pm]), 2) if pm else None,
             path_gated=pm, path_info=pi_, over_path_info=ni, nrss=nrss,
             over_target=o_rest, items=rows,
             not_gated=sorted(other, key=lambda r: -r["d"]))


def ep_min(fp, area):
    """(vias asked, EP_MIN's key or "default", "ds" or "guess")"""
    for k, (n, basis) in EP_MIN.items():
        if fp["value"].upper().startswith(k.upper()) or k.upper() in fp["lib"].upper():
            return n, k, basis
    return (EP_DEFAULT_BIG if area >= EP_BIG_AREA else EP_DEFAULT_SMALL), "default", "guess"


def exposed():
    """Each EP_REFS or EP_OTHER footprint's exposed pad on GND (its largest), with the ground vias inside it."""
    out = []
    for fp in BRD.fps:
        gated = bool(re.match(EP_REFS, fp["ref"]))
        if not gated and not re.match(EP_OTHER, fp["ref"]):
            continue                              # (a connector's blades and tabs are large ground pads too: not these)
        eps = [p for p in fp["pads"] if p.ep and short(p.net) == "GND"]
        if not eps:
            continue
        ep = max(eps, key=lambda p: p.w * p.h)
        polys = [p.poly() for p in eps if p.num == ep.num]           # (the pad and the pieces drawn onto it)
        r = max(math.hypot(p.x - ep.x, p.y - ep.y) + math.hypot(p.w, p.h) / 2 for p in eps if p.num == ep.num) + EP_EDGE
        inside = lambda x, y: any(pt_poly(q, x, y) <= EP_EDGE for q in polys)
        n = sum(1 for v in BRD.gnd.within(ep.x, ep.y, r) if inside(v[0], v[1]))
        own = sum(1 for p in fp["pads"] if p.kind == "pth" and short(p.net) == "GND" and inside(p.x, p.y))
        out.append((fp, ep, n + own, gated))
    return out


def ep_pour(fp, ep, nvias, dist):
    """EP_POUR's condition for one exposed pad: (ok, why, vias found).  The pad's face's GND zones: the effective
    connection (the pad's own override, else its footprint's, else the zone's) must be full, and the zone's fill must
    touch the pad; then the ground vias whose centre lies in that fill and within `dist` of the pad's edge are counted."""
    fills()
    L = pcbnew.F_Cu if ep.front else pcbnew.B_Cu
    lname = BRD.b.GetLayerName(L)
    P = ep.obj
    shape = P.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
    full = pcbnew.ZONE_CONNECTION_FULL
    inh = pcbnew.ZONE_CONNECTION_INHERITED
    touched, conn_bad, nv = [], [], 0
    for z in BRD.b.Zones():
        if z.GetIsRuleArea() or short(z.GetNetname()) != "GND" or not z.IsOnLayer(L):
            continue
        fill = z.GetFilledPolysList(L)
        hit = fill.OutlineCount() and fill.Collide(shape, int(0.01 * IU))
        if not hit:
            continue
        c = P.GetLocalZoneConnection()
        if c == inh:
            c = fp["obj"].GetLocalZoneConnection()
        if c == inh:
            c = z.GetPadConnection()
        (touched if c == full else conn_bad).append(z.GetZoneName() or "GND")
        if c != full:
            continue
        poly = ep.poly()
        for v in BRD.gnd.within(ep.x, ep.y, math.hypot(ep.w, ep.h) / 2 + dist + 0.5):
            x, y = v[0], v[1]
            if lname not in v[2]["span"]:
                continue
            d = pt_poly(poly, x, y)
            if d <= 0 or d > dist:
                continue
            if fill.Contains(pcbnew.VECTOR2I(int((x + BRD.cx) * IU), int((y + BRD.cy) * IU))):
                nv += 1
    if not touched:
        return False, ("the %s fill does not join the pad solidly (%s)" % (lname, "thermal relief: " + ", ".join(conn_bad)
                                                                         if conn_bad else "no GND fill touches it")), nv
    if nv < nvias:
        return False, "%d ground vias in the %s fill within %.1f mm of the pad's edge, against %d" % (nv, lname, dist, nvias), nv
    return True, "joined solidly to the %s fill, %d ground vias in it within %.1f mm" % (lname, nv, dist), nv


def ep_vias():
    """Rule 2.  Ground vias (and the footprint's own plated ground holes) whose centre lies in the exposed pad, against
    EP_MIN's row for the part, or the default for its pad's area.  Gated for EP_REFS parts; EP_OTHER's are listed.
    A part in EP_POUR (no via of its own asked) must meet ep_pour's condition instead (the coordinator, 2026-12-09)."""
    rows = []
    for fp, ep, n, gated in exposed():
        need, key, basis = ep_min(fp, ep.w * ep.h)
        row = dict(ref=fp["ref"], part=fp["value"], lib=fp["lib"], pad=ep.num, size=(round(ep.w, 2), round(ep.h, 2)),
                   vias=n, need=need, rule=key, basis=basis, gated=gated, at=(round(ep.x, 2), round(ep.y, 2)))
        pour = next((v for k, v in EP_POUR.items() if fp["value"].upper().startswith(k.upper())), None)
        if pour is not None:
            ok, why, nv = ep_pour(fp, ep, *pour)
            row.update(pour_ok=ok, pour=why, pour_vias=nv)
        either = next((v for k, v in EP_EITHER.items() if fp["value"].upper().startswith(k.upper())), None)
        if either is not None and n < need:       # (agent 19) the via count missed: the pour's condition may meet it
            ok, why, nv = ep_pour(fp, ep, *either)
            row.update(pour_ok=ok, pour=("or: " if ok else "nor: ") + why, pour_vias=nv)
            if ok:
                row["need"] = n                   # met by the pour instead
        small = ep.w * ep.h <= EP_PAD_MIN * EP_PAD_MIN
        if small and key == "default" and gated:  # (agent 19) a small paddle with no data-sheet row: listed, not gated
            row.update(gated=False, why="a ground pad under the body with no EP_MIN row (listed)")
        rows.append(row)
    rows.sort(key=lambda r: (r["vias"] - r["need"] - (0 if r.get("pour_ok", True) else 100), r["ref"]))
    bad = [r for r in rows if r["gated"] and (r["vias"] < r["need"] or not r.get("pour_ok", True))]

    def table(sel):
        kinds = collections.OrderedDict()
        for r in sel:
            kinds.setdefault((r["part"], r["need"], r["basis"]), []).append(r)
        return ", ".join("%s x%d: %s of %d%s" % (k[0][:12], len(v), "/".join(str(c) for c in sorted(set(r["vias"] for r in v))),
                                                 k[1], "" if k[2] == "ds" else "?") for k, v in kinds.items())
    gat = [r for r in rows if r["gated"]]
    oth = [r for r in rows if not r["gated"]]
    worst = "; ".join("%s %s %d of %d at %s%s" % (r["ref"], r["part"][:12], r["vias"], r["need"], at(*r["at"]),
                                                   (": " + r["pour"]) if not r.get("pour_ok", True) else "") for r in bad[:3])
    pours = [r for r in gat if "pour" in r]
    return R(not bad, "%d of %d exposed ground pads under their via count against 0 (\"?\": the count asked is a guess)%s; %s%s%s" % (
        len(bad), len(gat), ("; worst: " + worst) if bad else "", table(gat),
        ("; EP_POUR: " + "; ".join("%s %s" % (r["ref"], r["pour"]) for r in pours)) if pours else "",
        ("; not gated, filters' and transformers' large ground pads: " + table(oth)) if oth else ""),
             number=len(bad), limit=0, items=rows)


def via_in_pad():
    """Rule 3.  A via whose hole's edge reaches inside an SMD pad's copper (any net), the pad not an exposed pad or tab
    and not netless."""
    cell, grid = 3.0, collections.defaultdict(list)
    for p in BRD.pads:
        if p.kind != "smd" or not p.net or ("exposed" in VIA_IN_PAD_OK and p.ep) or any(
                k != "exposed" and k.upper() in p.fp["lib"].upper() for k in VIA_IN_PAD_OK):
            continue
        r = math.hypot(p.w, p.h) / 2
        for i in range(math.floor((p.x - r) / cell), math.floor((p.x + r) / cell) + 1):
            for j in range(math.floor((p.y - r) / cell), math.floor((p.y + r) / cell) + 1):
                grid[(i, j)].append(p)
    rows, near = [], set()
    for x, y, v in BRD.vias:
        gx, gy = math.floor(x / cell), math.floor(y / cell)
        reach = v["drill"] / 2 + VIA_IN_PAD_NEAR
        for i in (gx - 1, gx, gx + 1):
            for j in (gy - 1, gy, gy + 1):
                for p in grid.get((i, j), ()):
                    if math.hypot(p.x - x, p.y - y) > math.hypot(p.w, p.h) / 2 + reach:
                        continue
                    if not ((p.front and v["top"] == pcbnew.F_Cu) or (p.back and v["bot"] == pcbnew.B_Cu)):
                        continue
                    d = pt_poly(p.poly(), x, y) - v["drill"] / 2
                    if d < 0:
                        rows.append(dict(d=round(d, 3), pad=p.name(), part=p.fp["lib"], net=short(p.net),
                                         via_net=short(v["net"]), at=(round(x, 2), round(y, 2))))
                    elif d < VIA_IN_PAD_NEAR:
                        near.add((x, y, id(p)))
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: r["d"]):       # (a pad bucketed twice is one case)
        if (r["pad"], r["at"]) not in seen:
            seen.add((r["pad"], r["at"]))
            uniq.append(r)
    worst = "; ".join("%s %s at %s%s" % (r["pad"], r["net"], at(*r["at"]), "" if r["net"] == r["via_net"] else " (via of %s)" % r["via_net"])
                      for r in uniq[:3])
    # (the owner, 2026-12-01: via in pad is allowed; JLCPCB's Epoxy Filled & Capped is the six-layer default) listed for
    # the order's notes, not a failure
    return R(None, "%d via holes in ordinary SMD pads, listed for the order (filled and capped)%s (%d more within %.2f mm "
             "of a pad's edge)" % (
        len(uniq), ("; " + worst + "; all: " + ", ".join(sorted(set(r["pad"] for r in uniq)))) if uniq else "", len(near),
        VIA_IN_PAD_NEAR), number=len(uniq), limit=None, items=uniq, near=len(near))


def fast_return():
    """Rule 4.  Every via of a fast net (gen/routes.py's is_fast, and the RF class) to the nearest ground via, centre
    to centre.  The plain distance rule: whether that ground via joins each fill is launch_check --return-vias' job."""
    rows = []
    for x, y, v in BRD.vias:
        n = v["net"]
        if short(n) == "GND" or not (is_fast(n) or n in RF):
            continue
        d, _ = BRD.gnd.nearest(x, y)
        rows.append(dict(d=round(d, 2) if d is not None else 999.0, net=short(n), at=(round(x, 2), round(y, 2)),
                         why="name" if is_fast(n) else "RF class"))
    rows.sort(key=lambda r: -r["d"])
    bad = [r for r in rows if r["d"] > RETURN_REACH]
    byname = [r for r in rows if r["why"] == "name"]
    worst = "; ".join("%s %.2f mm at %s" % (r["net"], r["d"], at(*r["at"])) for r in bad[:3])
    return R(not bad, "%d of %d fast-net vias over %.1f mm from a ground via against 0 (by gen/routes.py's names alone "
             "%d of %d; RF-class nets not in those names %d of %d)%s" % (
                 len(bad), len(rows), RETURN_REACH, sum(1 for r in byname if r["d"] > RETURN_REACH), len(byname),
                 sum(1 for r in rows if r["why"] != "name" and r["d"] > RETURN_REACH), len(rows) - len(byname),
                 ("; worst: " + worst) if bad else ""), number=len(bad), limit=0, vias=len(rows), items=bad,
             rf_source=RF_SRC)


def rail_nets():
    names = set(v[2]["net"] for v in BRD.vias) | set(s[4] for s in BRD.segs) | set(p.net for p in BRD.pads)
    return sorted(n for n in names if n and like(n, RAILS))


def rail_amps():
    """({net's last name: amps}, source) from sim/pi/cases_pod.py: each rail case's sinks summed onto every net it lists
    (the regulator's input, shunt and output nets carry the same current), the heater nets at its string current.
    ({}, why) when it cannot be read."""
    try:
        import importlib.util                    # (by its path: sim/pi's modules stay off sys.path)
        spec = importlib.util.spec_from_file_location("cases_pod", os.path.join(ROOT, "sim", "pi", "cases_pod.py"))
        cases_pod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cases_pod)
        cs = cases_pod.cases(ROOT)
    except Exception as e:                       # (a missing build/budget.json, a sim/ in flux)
        return {}, "sim/pi/cases_pod.py unreadable (%s: %s)" % (type(e).__name__, e)
    amps = {}
    for cs_ in cs:
        if cs_.get("sinks"):
            opt = set(cs_.get("optional", ())) - {p.ref for p in BRD.pads}   # (pod agent 24) revision-10 loads absent
            tot = sum(s[2] for s in cs_["sinks"] if s[0] not in opt)
            for n in cs_["nets"]:
                amps[short(n)] = max(amps.get(short(n), 0.0), tot)
        if cs_.get("strings"):
            a_ = cs_["amps"]                     # (agent 17: RC3's cases give each group its own current, a dict; the
            amps["heater"] = max(a_.values()) if isinstance(a_, dict) else a_     # largest is the gate's case)
    return amps, "sim/pi/cases_pod.py"


def via_contacts(v):
    """{layer: kinds} of the via's own net's copper touching it: "wide" (a track of TRUNK_W or more), "track", "fill",
    "pad"."""
    fills()
    _grids()
    x, y, d = v
    net, r = d["net"], d["size"] / 2
    out = collections.defaultdict(set)
    for L in d["span"]:
        seen = set()
        for c in _cells((x - r, y - r, x + r, y + r)):
            for i in BRD._sgrid.get((L,) + c, ()):
                if i in seen:
                    continue
                seen.add(i)
                a, e, w, LL, n = BRD.segs[i]
                if n == net and pt_seg(x, y, a[0], a[1], e[0], e[1]) <= w / 2 + r + EPS:
                    out[L].add("wide" if w >= TRUNK_W - 1e-6 else "track")
        for f in BRD._fill_on.get(L, ()):
            if f.net == net and fill_hit(f, x, y, r):
                out[L].add("fill")
        for q in BRD._pgrid.within(x, y, r + BRD._prad):
            p = q[2]
            if p.net == net and L in p.flash and pt_poly(p.poly(), x, y) <= r + EPS:
                out[L].add("pad")
    return out


def power_vias():
    """Rule 5, the shared via rule (SIMULATION_PLAN 5, audit item 17; Pod layout agent 10, 2026-12-01).  Power vias are
    vias of a RAILS net, ground vias of GND.
      (a) a trunk via (a rail via joining wide copper, a fill or a track of TRUNK_W or more, on two layers, or a TRUNK_W
          track to any copper on another layer: regulator outputs, plane spines, hops) is TRUNK_VIA or larger, has a
          second via of its net within LONE_REACH, and carries VIA_AMPS or less a 0.30 mm of drill: its rail's current
          (sim/pi/cases_pod.py) shared by the net's vias within LONE_REACH;
      (b) every other power or ground via is OTHER_VIA or larger;
      (c) a smaller one passes only when VIA_SMALL_OK gives its reason;
    and, as before, no via on LONE_GATED with no second via of its net within LONE_REACH.  Without sim/pi's currents the
    trunk vias are listed for a hand check of (a)'s current."""
    amps, src = rail_amps()
    by = collections.defaultdict(list)
    for v in BRD.vias:
        if like(v[2]["net"], RAILS):
            by[v[2]["net"]].append(v)
    table, rows, tot, big = [], [], 0, 0
    nstack = 0
    for n in sorted(by, key=lambda n: (short(n) != "GND", like(n, HEATER), short(n))):
        vs = by[n]
        stacked = []
        if os.environ.get("DRONECHIRP_PV_STACKED") == "1":
            # (pod agent 24, 2026-12-16) two vias of one net at one spot (fr5h's planned board: 37 such pairs, 17 on
            # +3V3_RF) are one via for the rule, listed once, and the second is its own fault (a second drill hit);
            # without this each pair was two rows, each the other's "second via within 1.5 mm"
            seen, uv = set(), []
            for v in vs:
                k = (round(v[0], 3), round(v[1], 3))
                (stacked if k in seen else uv).append(v)
                seen.add(k)
            vs = uv
        g = Grid(vs, LONE_REACH)
        gnd = short(n) == "GND"
        cur = amps.get("heater") if like(n, HEATER) else amps.get(short(n))
        nb = sum(1 for v in vs if v[2]["size"] >= TRUNK_VIA[0] - 1e-6 and v[2]["drill"] >= TRUNK_VIA[1] - 1e-6)
        tot += len(vs); big += nb
        t = collections.Counter()
        for v in vs:
            x, y, d = v
            why = []
            share = len(g.within(x, y, LONE_REACH))           # this via and the others of its net within LONE_REACH
            if not gnd and share < 2 and like(n, LONE_GATED):
                why.append("lone on a gated rail")
            trunk = False
            if not gnd:
                con = via_contacts(v)
                wide = [L for L, k in con.items() if k & {"wide", "fill"}]
                trunk = len(wide) >= 2 or (any("wide" in k for k in con.values()) and len(con) >= 2)
            per = None
            if trunk:
                t["trunk"] += 1
                if d["size"] < TRUNK_VIA[0] - 1e-6 or d["drill"] < TRUNK_VIA[1] - 1e-6:
                    why.append("trunk under %.2f/%.2f" % TRUNK_VIA)
                    t["small"] += 1
                if share < 2:
                    why.append("trunk with no second via within %.1f mm" % LONE_REACH)
                    t["lone"] += 1
                if cur is not None:
                    per = cur / share
                    if per > VIA_AMPS * d["drill"] / 0.30 + 1e-9:
                        why.append("trunk at %.2f A against %.2f" % (per, VIA_AMPS * d["drill"] / 0.30))
                        t["amps"] += 1
            elif d["size"] < OTHER_VIA[0] - 1e-6 or d["drill"] < OTHER_VIA[1] - 1e-6:
                ok = VIA_SMALL_OK.get(short(n)) or VIA_SMALL_OK.get("%.1f,%.1f" % (x, y))
                if not ok:
                    why.append("under %.2f/%.2f" % OTHER_VIA)
                    t["other"] += 1
            if why or trunk:
                rows.append(dict(net=short(n), at=(round(x, 2), round(y, 2)), size="%.2f/%.2f" % (d["size"], d["drill"]),
                                 trunk=trunk, share=share, amps=round(per, 3) if per is not None else None, why=why))
        for x, y, d in stacked:
            nstack += 1
            rows.append(dict(net=short(n), at=(round(x, 2), round(y, 2)), size="%.2f/%.2f" % (d["size"], d["drill"]),
                             trunk=False, share=None, amps=None, why=["stacked on a via of its net at the same spot"]))
        sizes = collections.Counter("%.2f/%.2f" % (v[2]["size"], v[2]["drill"]) for v in vs)
        table.append(dict(net=short(n), vias=len(vs), big=nb, trunk=t["trunk"], small=t["small"], lone=t["lone"], amps=t["amps"],
                          other=t["other"], gated_lone=sum(1 for r in rows if r["net"] == short(n) and "lone on a gated rail" in r["why"]),
                          heater=like(n, HEATER), current=cur, sizes=", ".join("%d at %s" % (c_, s) for s, c_ in sorted(sizes.items()))))
    bad = [r for r in rows if r["why"]]
    k = lambda s: sum(1 for r in bad if any(w.startswith(s) for w in r["why"]))
    trunks = [r for r in rows if r["trunk"]]
    worst = sorted(bad, key=lambda r: (-len(r["why"]), r["net"]))[:3]
    text = ("%d power and ground vias short of the via rule against 0: of %d trunk vias, %d under %.2f/%.2f, %d with no second via "
            "within %.1f mm, %s; %d lone on the gated rails (%s); %d other vias under %.2f/%.2f; %d of %d at %.2f/%.2f or larger; "
            "currents: %s%s" % (
                len(bad), len(trunks), k("trunk under"), TRUNK_VIA[0], TRUNK_VIA[1], k("trunk with no"), LONE_REACH,
                ("%d over %.1f A a 0.30 mm drill" % (k("trunk at"), VIA_AMPS)) if amps else "their current NOT checked (hand check: the "
                "trunk vias are in the JSON)", k("lone on"), ", ".join(short(x) for x in LONE_GATED[:2]) + ", heater nets",
                k("under"), OTHER_VIA[0], OTHER_VIA[1], big, tot, TRUNK_VIA[0], TRUNK_VIA[1], src,
                ("; worst: " + "; ".join("%s at %s (%s): %s" % (r["net"], at(*r["at"]), r["size"], ", ".join(r["why"])) for r in worst))
                if worst else ""))
    if os.environ.get("DRONECHIRP_PV_STACKED") == "1":
        text += "; %d stacked on a via of their net (counted once above, each a fault)" % nstack
    heat = [t_ for t_ in table if t_["heater"]]
    show = [t_ for t_ in table if not t_["heater"]]
    if heat:
        show.append(dict(net="%d heater nets" % len(heat), vias=sum(t_["vias"] for t_ in heat), big=sum(t_["big"] for t_ in heat),
                         trunk=sum(t_["trunk"] for t_ in heat), small=sum(t_["small"] for t_ in heat), lone=sum(t_["lone"] for t_ in heat),
                         amps=sum(t_["amps"] for t_ in heat), other=sum(t_["other"] for t_ in heat),
                         gated_lone=sum(t_["gated_lone"] for t_ in heat), current=heat[0]["current"],
                         sizes=", ".join("%d at %s" % (c_, s) for s, c_ in sorted(collections.Counter(
                             "%.2f/%.2f" % (v[2]["size"], v[2]["drill"]) for n in by if like(n, HEATER) for v in by[n]).items()))))
    return R(not bad, text, number=len(bad), limit=0, big=big, vias=tot, table=table, items=bad, trunk_vias=trunks,
             current_source=src,
             lines=["%-14s %4d vias (%s); trunk %d: %d small, %d alone, %d over current%s; %d lone on a gated rail; %d other small" % (
                 t_["net"], t_["vias"], t_["sizes"], t_["trunk"], t_["small"], t_["lone"], t_["amps"],
                 (" (%.2f A)" % t_["current"]) if t_["current"] is not None else "", t_["gated_lone"], t_["other"]) for t_ in show])


def layer_poly(net, L):
    """The net's copper on one layer (fills, tracks, pad lands, vias) as one SHAPE_POLY_SET, merged and fractured."""
    fills()
    lid = BRD.lid[L]
    ps = pcbnew.SHAPE_POLY_SET()
    for n, LL, f in BRD._fillsets:
        if n == net and LL == L:
            ps.Append(f)
    for t, n, LL in BRD.tracks:
        if n == net and LL == L:
            t.TransformShapeToPolygon(ps, lid, 0, int(0.005 * IU), pcbnew.ERROR_INSIDE)
    for p in BRD.by_net.get(net, ()):
        if L in p.flash:
            p.obj.TransformShapeToPolygon(ps, lid, 0, int(0.005 * IU), pcbnew.ERROR_INSIDE)
    for v in BRD.vias:
        if v[2]["net"] == net and L in v[2]["span"]:
            v[2]["obj"].TransformShapeToPolygon(ps, lid, 0, int(0.005 * IU), pcbnew.ERROR_INSIDE)
    if ps.OutlineCount():
        ps.Simplify()
        ps.Fracture()
    return ps


COPPER_SHORT_TYPES = ("shorting_items", "tracks_crossing", "clearance", "hole_clearance")


def copper_short():
    """Rule 25 (Pod layout agent 15, 2026-12-08).  KiCad's own DRC, errors only, with the board's .kicad_pro/.kicad_dru
    when they sit beside it (else hardware/'s): every short, crossing and clearance or hole-clearance violation between
    copper items, gated at 0 and each listed with its nets and board-mm position.  Added after c7_s3's refill (and so
    e1) carried a 6.6 mm GND track across RX0_P/RX0_N, laid by gen/tidy.py's near-miss join to a shield can's centre,
    and a ground step 0.07 mm from FL2301's pad 9: a board that reached the release would have been caught only by
    the release's own DRC run."""
    import shutil, subprocess, tempfile, kienv
    d = tempfile.mkdtemp(prefix="checks_drc_")
    try:
        stem = os.path.splitext(BRD.path)[0]
        shutil.copy(BRD.path, os.path.join(d, "b.kicad_pcb"))
        for ext in (".kicad_pro", ".kicad_dru"):
            src = stem + ext if os.path.exists(stem + ext) else os.path.join(ROOT, "hardware", "DroneChirp-TXR" + ext)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(d, "b" + ext))
        js = os.path.join(d, "drc.json")
        kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-error", "-o", js, os.path.join(d, "b.kicad_pcb")],
                      ok=(0, 5))
        rep = json.load(open(js))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    rows = []
    for v in rep.get("violations", []):
        if v.get("type") not in COPPER_SHORT_TYPES:
            continue
        items = v.get("items", [])
        nets = []
        for i in items:
            m = re.search(r"\[([^\]]+)\]", i.get("description", ""))
            nets.append(short(m.group(1)) if m else "?")
        p = items[0].get("pos", {}) if items else {}
        rows.append(dict(type=v["type"], nets=nets, at=(round(p.get("x", 0) - BRD.cx, 2), round(p.get("y", 0) - BRD.cy, 2)),
                         what=" | ".join(i.get("description", "")[:70] for i in items)))
    worst = "; ".join("%s %s at %s" % (r["type"], "/".join(r["nets"]), at(*r["at"])) for r in rows[:3])
    by = collections.Counter(r["type"] for r in rows)
    return R(not rows, "%d copper shorts, crossings or clearance errors (KiCad's DRC%s)%s" % (
        len(rows), (": " + ", ".join("%s %d" % kv for kv in sorted(by.items()))) if by else "",
        ("; " + worst) if rows else ""), number=len(rows), limit=0, items=rows,
        lines=["%s %s at %s: %s" % (r["type"], "/".join(r["nets"]), at(*r["at"]), r["what"]) for r in rows[3:40]])


def drain_guard():
    """Rule 24 (Pod layout agent 10, from T2 and the coordinator, 2026-12-01).  Each heater pass device's drain or
    collector net (heater_strings) against the supply nets (DRAIN_SUPPLY and every heater string's feed): supply copper
    (tracks, vias, pad lands, fills) on B.Cu or on the layer next to it within DRAIN_GAP of the drain net's B.Cu copper,
    and supply pads within DRAIN_GAP of a drain pad on its face."""
    fills()
    strings = heater_strings()
    if not strings:
        return R(None, "no heater pass device", number=None, limit=0, items=[])
    supply = set(s["feed"] for s in strings if s["feed"])
    names = set(v[2]["net"] for v in BRD.vias) | set(s[4] for s in BRD.segs) | set(p.net for p in BRD.pads)
    supply |= set(n for n in names if n and like(n, DRAIN_SUPPLY))
    bot, nxt = BRD.stack[-1], BRD.stack[-2]
    gap = int(DRAIN_GAP * IU)
    rows = []
    for s in strings:
        net = s["drain"]
        dpads = [p for p in BRD.by_net.get(net, ())]
        ps = layer_poly(net, bot)
        if not ps.OutlineCount():
            continue
        bb = ps.BBox()
        box = (bb.GetX() / IU - BRD.cx - DRAIN_GAP - 1, bb.GetY() / IU - BRD.cy - DRAIN_GAP - 1,
               bb.GetRight() / IU - BRD.cx + DRAIN_GAP + 1, bb.GetBottom() / IU - BRD.cy + DRAIN_GAP + 1)
        inbox = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
        dist = lambda x, y: math.sqrt(ps.SquaredDistance(V(x, y))) / IU

        def add(kind, sn, L, x, y, d):
            rows.append(dict(q=s["q"], drain=short(net), supply=short(sn), what=kind, layer=L, d=round(max(d, 0.0), 2),
                             at=(round(x, 2), round(y, 2))))
        for a, e, w, L, n in BRD.segs:
            if n in supply and L in (bot, nxt) and (inbox(*a) or inbox(*e) or seg_box(a, e, *box)):
                if ps.Collide(pcbnew.SEG(V(*a), V(*e)), int((w / 2) * IU) + gap) or ps.Contains(V(*a)):
                    d = math.sqrt(ps.SquaredDistanceToSeg(pcbnew.SEG(V(*a), V(*e)))) / IU - w / 2
                    add("track %.2f mm" % w, n, L, (a[0] + e[0]) / 2, (a[1] + e[1]) / 2, d)
        for x, y, d_ in BRD.vias:
            if d_["net"] in supply and (bot in d_["span"] or nxt in d_["span"]) and inbox(x, y):
                dd = dist(x, y) - d_["size"] / 2
                if dd <= DRAIN_GAP + EPS:
                    add("via", d_["net"], "via", x, y, dd)
        for p in BRD.pads:
            if p.net in supply and (bot in p.flash or nxt in p.flash) and inbox(p.x, p.y):
                dd = min(dist(*q) for q in p.poly() + [(p.x, p.y)]) if not ps.Contains(V(p.x, p.y)) else 0.0
                near_pad = any(poly_poly(p.poly(), q.poly()) <= DRAIN_GAP + EPS for q in dpads if (q.front and p.front) or (q.back and p.back))
                if dd <= DRAIN_GAP + EPS or near_pad:
                    add("pad %s" % p.name(), p.net, bot if bot in p.flash else nxt, p.x, p.y, dd)
        for f in fills():
            if f.net in supply and f.layer in (bot, nxt) and not (f.box[0] > box[2] or f.box[2] < box[0] or f.box[1] > box[3] or f.box[3] < box[1]):
                hit = None
                for i in range(ps.OutlineCount()):
                    o = ps.Outline(i)
                    for j in range(o.PointCount()):
                        a = o.CPoint(j)
                        b = o.CPoint((j + 1) % o.PointCount())
                        if f.chain.PointInside(a) or f.chain.Collide(pcbnew.SEG(a, b), gap):
                            hit = BRD.xy(a)
                            break
                    if hit:
                        break
                if hit:
                    add("fill", f.net, f.layer, hit[0], hit[1], 0.0)
    rows.sort(key=lambda r: (r["d"], r["q"]))
    byq = collections.Counter(r["q"] for r in rows)
    return R(not rows, "%d supply items within %.1f mm of a heater drain pour (B.Cu, or %s under it) against 0 (supply nets: %s)%s" % (
        len(rows), DRAIN_GAP, nxt, ", ".join(sorted(short(n) for n in supply)) or "-",
        ("; by device: %s; nearest: %s" % (", ".join("%s %d" % kv for kv in sorted(byq.items())), "; ".join(
            "%s %s on %s %.2f mm from %s's at %s" % (r["supply"], r["what"], r["layer"], r["d"], r["drain"], at(*r["at"]))
            for r in rows[:3]))) if rows else ""), number=len(rows), limit=0, items=rows)


def gnd_pad_via():
    """Rule 6.  Every SMD pad on GND: its centre to the nearest ground via's centre."""
    rows = []
    for p in BRD.pads:
        if p.kind == "smd" and short(p.net) == "GND":
            d, _ = BRD.gnd.nearest(p.x, p.y)
            rows.append(dict(d=round(d, 2) if d is not None else 999.0, pad=p.name(), part=p.fp["value"], at=(round(p.x, 2), round(p.y, 2))))
    rows.sort(key=lambda r: -r["d"])
    d = [r["d"] for r in rows]
    far = [r for r in rows if r["d"] >= GND_PAD_MAX]
    n15 = sum(1 for v in d if v > GND_PAD_NEAR)
    first = collections.OrderedDict()
    for r in rows:
        first.setdefault(r["pad"].split(".")[0], r)
    worst = "; ".join("%s %s %.2f mm at %s" % (r["pad"], r["part"][:12], r["d"], at(*r["at"])) for r in list(first.values())[:3])
    return R(not far, "%d of %d SMD ground pads %.1f mm or more from a ground via against 0; median %.2f mm, %d over %.1f mm; "
             "worst: %s" % (len(far), len(rows), GND_PAD_MAX, median(d), n15, GND_PAD_NEAR, worst),
             number=len(far), limit=0, pads=len(rows), median=round(median(d), 2), over1_5=n15, items=[r for r in rows if r["d"] > GND_PAD_NEAR])


def smas():
    """Through-hole SMA jacks: (footprint, signal pad, ground legs)."""
    out = []
    for fp in BRD.fps:
        if SMA_NAME not in fp["lib"].upper():
            continue
        th = [p for p in fp["pads"] if p.kind == "pth"]
        sig = [p for p in th if short(p.net) != "GND"]
        legs = [p for p in th if short(p.net) == "GND"]
        if sig and legs:
            out.append((fp, sig[0], legs))
    return sorted(out, key=lambda t: t[0]["ref"])


def sma_legs():
    """Rule 7.  Round each through-hole SMA's signal pin, the circle through its ground legs' centres (the nearest
    leg's, if they differ): no copper of a track or via of a third net inside it, on any layer."""
    rows, radii = [], []
    for fp, sig, legs in smas():
        r = min(math.hypot(p.x - sig.x, p.y - sig.y) for p in legs)
        half = max(max(abs(p.x - sig.x), abs(p.y - sig.y)) for p in legs)     # the legs' square, as the audit drew it
        radii.append(r)
        own = (sig.net, "GND")
        for a, e, w, L, net in BRD.segs:
            if net in own or short(net) == "GND":
                continue
            if min(a[0], e[0]) - w > sig.x + r or max(a[0], e[0]) + w < sig.x - r or min(a[1], e[1]) - w > sig.y + r or max(a[1], e[1]) + w < sig.y - r:
                continue
            d = pt_seg(sig.x, sig.y, a[0], a[1], e[0], e[1])
            if d - w / 2 < r:
                sq = seg_box(a, e, sig.x - half, sig.y - half, sig.x + half, sig.y + half)
                rows.append(dict(jack=fp["ref"], what="track", net=short(net), layer=L, w=w, d=round(d, 2), in_square=sq,
                                 rf=sig.net in RF, at=(round((a[0] + e[0]) / 2, 2), round((a[1] + e[1]) / 2, 2))))
        for x, y, v in BRD.vias:
            if v["net"] in own or short(v["net"]) == "GND":
                continue
            d = math.hypot(x - sig.x, y - sig.y)
            if d - v["size"] / 2 < r:
                rows.append(dict(jack=fp["ref"], what="via", net=short(v["net"]), layer="", w=v["size"], d=round(d, 2), rf=sig.net in RF,
                                 in_square=abs(x - sig.x) <= half and abs(y - sig.y) <= half, at=(round(x, 2), round(y, 2))))
    rows.sort(key=lambda r: r["d"])
    cases = collections.OrderedDict()
    for r in rows:
        c = cases.setdefault((r["jack"], r["net"]), dict(jack=r["jack"], net=r["net"], d=r["d"], at=r["at"], where=[], in_square=False,
                                                         launch="RF class" if r["rf"] else "slow jack"))
        c["in_square"] = c["in_square"] or r["in_square"]
        w = r["layer"] or "via"
        if w not in c["where"]:
            c["where"].append(w)
    cases = list(cases.values())
    insq = sum(1 for c in cases if c["in_square"])
    worst = "; ".join("%s (%s): %s on %s, %.2f mm from the pin at %s%s" % (
        c["jack"], c["launch"], c["net"], "/".join(c["where"]), c["d"], at(*c["at"]), "" if c["in_square"] else ", outside the square")
        for c in cases[:4])
    return R(not rows, "%d other nets inside the legs' circle (r %s mm round the pin) of %d SMA jacks against 0 (%d inside "
             "the legs' square too, the audit's test)%s" % (len(cases), "/".join(sorted(set("%.2f" % r for r in radii))) or "-",
                                                             len(radii), insq, ("; " + worst) if rows else ""),
             number=len(cases), limit=0, items=cases, pieces=rows)


def seg_box(a, e, x0, y0, x1, y1):
    """Does the segment's centre line enter the box?"""
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1 or x0 <= e[0] <= x1 and y0 <= e[1] <= y1:
        return True
    c = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return any(seg_seg(a, e, c[i - 1], c[i]) == 0.0 for i in range(4))


def jack_spacing():
    """Rule 8.  SMA jacks whose pin is nearest the same straight piece of the outline's box side: centre to centre."""
    x0, y0, x1, y1 = BRD.obox
    side = collections.defaultdict(list)
    for fp, sig, legs in smas():
        d = {"x %.1f" % x0: sig.x - x0, "x %.1f" % x1: x1 - sig.x, "y %.1f" % y0: sig.y - y0, "y %.1f" % y1: y1 - sig.y}
        k = min(d, key=d.get)
        side[k].append((fp["ref"], sig.x, sig.y, fp["value"]))
    rows = []
    for k, js in side.items():
        for i in range(len(js)):
            for j in range(i + 1, len(js)):
                a, b = js[i], js[j]
                rows.append(dict(d=round(math.hypot(a[1] - b[1], a[2] - b[2]), 2), a=a[0], b=b[0], edge=k,
                                 at=(round(a[1], 2), round(a[2], 2)), at_b=(round(b[1], 2), round(b[2], 2))))
    rows.sort(key=lambda r: r["d"])
    bad = [r for r in rows if r["d"] < JACK_PITCH - 1e-6]
    worst = "; ".join("%s %s to %s %s on the edge %s: %.1f mm" % (r["a"], at(*r["at"]), r["b"], at(*r["at_b"]), r["edge"], r["d"])
                      for r in rows[:3])
    n = sum(len(v) for v in side.values())
    other = min(((math.hypot(fp["x"] - sig.x, fp["y"] - sig.y), fp["ref"], s["ref"]) for fp in BRD.fps if "MMCX" in fp["lib"].upper()
                 for s, sig, _ in smas()), default=None)
    note = ("; nearest MMCX jack to an SMA: %s to %s %.1f mm (info)" % (other[1], other[2], other[0])) if other else ""
    if not rows:
        return R(True, "%d SMA jacks, no two on one edge%s" % (n, note), number=None, limit=JACK_PITCH, items=[])
    return R(not bad, "smallest pitch %.1f mm against %.1f or more, %d of %d pairs under it (%d SMA jacks); nearest: %s%s" % (
        rows[0]["d"], JACK_PITCH, len(bad), len(rows), n, worst, note), number=rows[0]["d"], limit=JACK_PITCH, items=rows)


def pad_to_slot():
    """Rule 9.  Each J part's pads' copper to the nearest Edge.Cuts segment (the outline or a slot).  Gated for mounting
    tabs (TAB_NAMES); the rest (signal pads, a jack's own legs at the edge) are info."""
    tabs, rest = [], []
    for fp in BRD.fps:
        if not re.match(r"J\d", fp["ref"]):
            continue
        for p in fp["pads"]:
            poly, r = p.poly(), math.hypot(p.w, p.h) / 2
            best = None
            for a, e, what in BRD.edges:
                if pt_seg(p.x, p.y, a[0], a[1], e[0], e[1]) - r > (best[0] if best else 1e9):
                    continue
                d = poly_seg(poly, a, e)
                if best is None or d < best[0]:
                    best = (d, what)
            if best is None:
                continue
            row = dict(d=round(best[0], 2), pad=p.name(), part=fp["lib"], net=short(p.net), to=best[1], at=(round(p.x, 2), round(p.y, 2)))
            (tabs if re.match(TAB_NAMES, p.num) else rest).append(row)
    tabs.sort(key=lambda r: r["d"]); rest.sort(key=lambda r: r["d"])
    lim = lambda r: EDGE_TABS.get(r["pad"].split(".")[0], TAB_TO_EDGE)
    bad = [r for r in tabs if r["d"] < lim(r) - 1e-6]
    tabs.sort(key=lambda r: r["d"] - lim(r))
    worst = "; ".join("%s %.2f mm from %s, pad at %s" % (r["pad"], r["d"], r["to"], at(*r["at"])) for r in tabs[:3])
    other = ("%s %s %.2f mm from %s" % (rest[0]["pad"], rest[0]["net"], rest[0]["d"], rest[0]["to"])) if rest else "none"
    if not tabs:
        return R(True, "no connector mounting tab on the board; nearest other connector pad: %s (info)" % other,
                 number=None, limit=TAB_TO_EDGE, items=[], rest=rest[:20])
    return R(not bad, "tightest mounting tab %.2f mm against %.2f or more (%.1f; edge-mounted connectors' tabs %.2f: %s), "
             "%d of %d tabs under their limit; nearest: %s; nearest other connector pad: %s (info)" % (
                 tabs[0]["d"], lim(tabs[0]), TAB_TO_EDGE, min(EDGE_TABS.values()), ", ".join(sorted(EDGE_TABS)), len(bad),
                 len(tabs), worst, other),
             number=tabs[0]["d"], limit=TAB_TO_EDGE, items=tabs, rest=rest[:20])


def fiducials():
    """Rule 10.  A fiducial: a netless filled copper circle with a larger mask circle on its centre (how gen/ draws
    them), or a footprint whose reference starts with FID or whose name holds "Fiducial"."""
    to = pcbnew.ToMM
    lay = BRD.b.GetLayerName
    circ = collections.defaultdict(list)
    for d in BRD.shapes:
        if d.GetShape() == pcbnew.SHAPE_T_CIRCLE and lay(d.GetLayer()) in ("F.Cu", "B.Cu", "F.Mask", "B.Mask"):
            if lay(d.GetLayer()).endswith(".Cu") and d.GetNetCode() > 0:
                continue
            x, y = BRD.xy(d.GetCenter())
            circ[lay(d.GetLayer())].append((x, y, to(d.GetRadius())))
    found = {"F": [], "B": []}
    for s in "FB":
        for x, y, r in circ[s + ".Cu"]:
            if any(math.hypot(x - mx, y - my) < 0.05 and mr > r for mx, my, mr in circ[s + ".Mask"]):
                found[s].append((round(x, 2), round(y, 2)))
    parts = {"F": 0, "B": 0}
    for fp in BRD.fps:
        if fp["ref"].startswith("FID") or "FIDUCIAL" in fp["lib"].upper():
            found[fp["side"]].append((round(fp["x"], 2), round(fp["y"], 2)))
        elif not fp["dnp"] and not fp["nopos"] and any(p.kind == "smd" and p.num for p in fp["pads"]):
            parts[fp["side"]] += 1
    need = [s for s in "FB" if parts[s]]
    bad = [s for s in need if len(found[s]) < FIDUCIALS]
    name = {"F": "F.Cu", "B": "B.Cu"}
    text = "; ".join("%s %d fiducials%s, %d placed SMD parts" % (name[s], len(found[s]), (" at " + ", ".join(at(*p) for p in found[s])) if found[s] else "",
                                                                 parts[s]) for s in "FB")
    return R(not bad, "%s; against %d or more on each face with parts" % (text, FIDUCIALS),
             number=min(len(found[s]) for s in need) if need else None, limit=FIDUCIALS, found=found, parts=parts)


def layer_marks():
    """Rule 11.  A text item on every copper layer (the layer-number ladder), and a (stackup ...) block in the file."""
    b = BRD.b
    lay = b.GetLayerName
    texts = collections.defaultdict(list)
    items = list(b.GetDrawings()) + [g for f in b.GetFootprints() for g in f.GraphicalItems()]
    for d in items:
        if d.GetClass() in ("PCB_TEXT", "PCB_TEXTBOX") and pcbnew.IsCopperLayer(d.GetLayer()):
            x, y = BRD.xy(d.GetPosition())
            texts[lay(d.GetLayer())].append((d.GetText(), round(x, 2), round(y, 2)))
    layers = [lay(L) for L in b.GetEnabledLayers().CuStack()]
    marked = [L for L in layers if texts[L]]
    with open(BRD.path, encoding="utf-8") as fh:
        stack = bool(re.search(r"\(stackup\b", fh.read()))
    ok = len(marked) == len(layers) and stack
    seen = "; ".join("%s '%s' at %s" % (L, texts[L][0][0][:12], at(*texts[L][0][1:])) for L in marked[:6])
    return R(ok, "text on %d of %d copper layers (%s without); (stackup) block %s%s" % (
        len(marked), len(layers), ", ".join(L for L in layers if L not in marked) or "none", "present" if stack else "ABSENT",
        ("; " + seen) if seen else ""), number=len(marked), limit=len(layers), stackup=stack,
             texts={L: texts[L] for L in layers})


def shunt_gnd():
    """Rule 12.  Two-pad parts with one pad on GND and the other on an RF-class net: the ground pad's edge to the
    nearest ground via (to its centre, gate 27's measure; SHUNT_TO = "edge" takes the via's pad off)."""
    rows = []
    for fp in BRD.fps:
        if len(fp["pads"]) != 2:
            continue
        a, b = fp["pads"]
        for g, o in ((a, b), (b, a)):
            if short(g.net) == "GND" and o.net in RF:
                poly = g.poly()
                best = None
                for v in BRD.gnd.within(g.x, g.y, math.hypot(g.w, g.h) / 2 + 4.0):
                    if not ((g.front and v[2]["top"] == pcbnew.F_Cu) or (g.back and v[2]["bot"] == pcbnew.B_Cu)):
                        continue
                    c = pt_poly(poly, v[0], v[1])
                    if best is None or c < best[0]:
                        best = (c, max(0.0, c - v[2]["size"] / 2), v)
                c, e = (best[0], best[1]) if best else (999.0, 999.0)
                rows.append(dict(d=round(c if SHUNT_TO == "centre" else e, 2), centre=round(c, 2), edge=round(e, 2), ref=fp["ref"],
                                 part=fp["value"], net=short(o.net), dnp=fp["dnp"], at=(round(g.x, 2), round(g.y, 2))))
    rows.sort(key=lambda r: -r["d"])
    bad = [r for r in rows if r["d"] > SHUNT_REACH + 1e-6]
    if not rows:
        return R(True, "no two-pad part from an RF-class net to ground (RF class: %s)" % RF_SRC, number=None, limit=SHUNT_REACH, items=[])
    worst = "; ".join("%s %s on %s %.2f mm at %s" % (r["ref"], r["part"][:8], r["net"], r["d"], at(*r["at"])) for r in rows[:3])
    return R(not bad, "%d of %d RF shunt parts' ground pads over %.1f mm (pad edge to via %s) from a ground via against 0; "
             "%.2f-%.2f mm (pad edge to via centre %.2f-%.2f, to via pad's edge %.2f-%.2f); worst: %s" % (
                 len(bad), len(rows), SHUNT_REACH, SHUNT_TO, rows[-1]["d"], rows[0]["d"],
                 min(r["centre"] for r in rows), max(r["centre"] for r in rows), min(r["edge"] for r in rows),
                 max(r["edge"] for r in rows), worst), number=len(bad), limit=0, items=rows)


def rail_width():
    """Rule 13 (info).  Each rail's track length at each width; stretches under RAIL_MIN_W (RAIL_MIN_W_NET) listed."""
    wl = collections.defaultdict(lambda: collections.defaultdict(float))
    thin = collections.defaultdict(list)
    for a, e, w, L, net in BRD.segs:
        if not like(net, RAILS) or short(net) == "GND":
            continue
        n = short(net)
        d = math.hypot(e[0] - a[0], e[1] - a[1])
        wl[n][round(w, 3)] += d
        if w < RAIL_MIN_W_NET.get(n, RAIL_MIN_W) - 1e-6:
            thin[n].append((d, L, a))
    lines, table, flagged = [], [], []
    heat = collections.defaultdict(float)
    heat_thin = 0.0
    for n in sorted(wl):
        lim = RAIL_MIN_W_NET.get(n, RAIL_MIN_W)
        t = sum(d for d, _, _ in thin[n])
        table.append(dict(net=n, widths={"%.2f" % w: round(v, 1) for w, v in sorted(wl[n].items())}, under=round(t, 1), limit=lim))
        if like(n, HEATER):                      # the heater nets: one row for all of them
            for w, v in wl[n].items():
                heat[w] += v
            heat_thin += t
            continue
        lines.append("%-12s %s%s" % (n, ", ".join("%.1f mm at %.2f" % (v, w) for w, v in sorted(wl[n].items())),
                                     ("   <-- %.1f mm under %.2f mm" % (t, lim)) if t > 0.05 else ""))
        if t > 0.05:
            flagged.append((t, n, lim))
    if heat:
        lines.append("%-12s %s%s" % ("heater nets", ", ".join("%.1f mm at %.2f" % (v, w) for w, v in sorted(heat.items())),
                                     ("   <-- %.1f mm under %.2f mm" % (heat_thin, RAIL_MIN_W)) if heat_thin > 0.05 else ""))
        if heat_thin > 0.05:
            flagged.append((heat_thin, "heater nets", RAIL_MIN_W))
    flagged.sort(reverse=True)
    return R(None, "%d rails with track under their floor (%.2f mm; VIO %.2f): %s" % (
        len(flagged), RAIL_MIN_W, RAIL_MIN_W_NET.get("VIO", RAIL_MIN_W),
        "; ".join("%s %.1f mm under %.2f" % (n, t, lim) for t, n, lim in flagged) or "none"),
             number=len(flagged), limit=None, table=table, lines=lines)


# ---------------------------------------------------------------------------------------------------------------------
# copper queries for rules 14-23: zone fills, the copper on a layer at a point, one net's copper as a graph
# ---------------------------------------------------------------------------------------------------------------------
IU = 1e6                  # pcbnew's internal units a mm
EPS = 0.001               # mm: copper this near counts as touching
AT_PIN = 0.1              # mm: two pieces of copper that touch within this of a pin's pad meet at the pin (rules 14, 15)


def V(x, y):
    """Board mm to a page VECTOR2I."""
    return pcbnew.VECTOR2I(int(round((x + BRD.cx) * IU)), int(round((y + BRD.cy) * IU)))


class Fill:
    """One filled outline of a zone on one layer (the fill as stored in the file: fractured, so no holes)."""
    __slots__ = ("net", "layer", "chain", "box", "owner")


def fills():
    """Every zone's fill with a net, outline by outline; BRD._fillsets: (net, layer, SHAPE_POLY_SET) a zone and layer."""
    if BRD._fills is None:
        out, sets = [], []
        for z in BRD.b.Zones():
            net = z.GetNetname()
            if not net or z.GetIsRuleArea():
                continue
            for L in z.GetLayerSet().CuStack():
                ps = z.GetFilledPolysList(L)
                name = BRD.b.GetLayerName(L)
                sets.append((net, name, ps))
                for i in range(ps.OutlineCount()):
                    f = Fill()
                    f.net, f.layer, f.chain, f.owner = net, name, ps.Outline(i), ps
                    bb = f.chain.BBox()
                    f.box = (bb.GetX() / IU - BRD.cx, bb.GetY() / IU - BRD.cy, bb.GetRight() / IU - BRD.cx,
                             bb.GetBottom() / IU - BRD.cy)
                    out.append(f)
        BRD._fills, BRD._fillsets = out, sets
        BRD._fill_on = collections.defaultdict(list)
        for f in out:
            BRD._fill_on[f.layer].append(f)
    return BRD._fills


def fill_hit(f, x, y, r=0.0):
    b = f.box
    if x < b[0] - r or x > b[2] + r or y < b[1] - r or y > b[3] + r:
        return False
    v = V(x, y)
    return f.chain.PointInside(v) or (r > 0 and f.chain.Collide(v, int(r * IU)))


def _grids():
    if BRD._sgrid is None:
        g = collections.defaultdict(list)
        for i, (a, e, w, L, net) in enumerate(BRD.segs):
            for c in _cells((min(a[0], e[0]) - w / 2, min(a[1], e[1]) - w / 2, max(a[0], e[0]) + w / 2, max(a[1], e[1]) + w / 2)):
                g[(L,) + c].append(i)
        BRD._sgrid = g
        BRD._vgrid = Grid(BRD.vias, 1.0)
        BRD._pgrid = Grid([(p.x, p.y, p) for p in BRD.pads], 2.0)
        BRD._prad = max([math.hypot(p.w, p.h) / 2 for p in BRD.pads] or [0.0])


CELL = 1.0


def _cells(box, cell=CELL):
    return [(i, j) for i in range(math.floor(box[0] / cell), math.floor(box[2] / cell) + 1)
            for j in range(math.floor(box[1] / cell), math.floor(box[3] / cell) + 1)]


def nets_at(layer, x, y, r=0.0):
    """{net: what} for the copper on `layer` within r of (x, y): fills, tracks, vias (through their span), pad lands."""
    fills()
    _grids()
    out = {}
    for f in BRD._fill_on.get(layer, ()):
        if f.net not in out and fill_hit(f, x, y, r):
            out[f.net] = "fill"
    seen = set()
    for c in _cells((x - r, y - r, x + r, y + r)):
        for i in BRD._sgrid.get((layer,) + c, ()):
            if i in seen:
                continue
            seen.add(i)
            a, e, w, L, net = BRD.segs[i]
            if net not in out and pt_seg(x, y, a[0], a[1], e[0], e[1]) <= w / 2 + r:
                out[net] = "track"
    for v in BRD._vgrid.within(x, y, r + 0.5):
        if layer in v[2]["span"] and v[2]["net"] not in out and math.hypot(v[0] - x, v[1] - y) <= v[2]["size"] / 2 + r:
            out[v[2]["net"]] = "via"
    for q in BRD._pgrid.within(x, y, r + BRD._prad):
        p = q[2]
        if layer in p.flash and p.net not in out and pt_poly(p.poly(), x, y) <= r:
            out[p.net] = "pad"
    return out


def proj(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return (a[0] + t * dx, a[1] + t * dy)


def seg_pts(a, b, c, d):
    """(distance, point on ab, point on cd) between two segments."""
    d1, d2 = _cross(c[0], c[1], d[0], d[1], a[0], a[1]), _cross(c[0], c[1], d[0], d[1], b[0], b[1])
    d3, d4 = _cross(a[0], a[1], b[0], b[1], c[0], c[1]), _cross(a[0], a[1], b[0], b[1], d[0], d[1])
    if d1 * d2 < 0 and d3 * d4 < 0:
        t = d1 / (d1 - d2)
        p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        return 0.0, p, p
    best = None
    for p, s, e, first in ((a, c, d, True), (b, c, d, True), (c, a, b, False), (d, a, b, False)):
        q = proj(p, s, e)
        dd = math.hypot(p[0] - q[0], p[1] - q[1])
        if best is None or dd < best[0]:
            best = (dd, p, q) if first else (dd, q, p)
    return best


class Item:
    """A copper item of one net: kind "fill", "pad", "seg" or "via"; layers it conducts on; box; geometry."""
    __slots__ = ("kind", "obj", "layers", "box", "geo")

    def __init__(self, kind, obj, layers, box, geo):
        self.kind, self.obj, self.layers, self.box, self.geo = kind, obj, layers, box, geo

    def where(self):
        if self.kind == "pad":
            return "pad %s" % self.obj.name()
        if self.kind == "via":
            return "via at %s" % at(self.geo[0], self.geo[1])
        if self.kind == "seg":
            a, e, w = self.geo
            return "%.2f mm track on %s at %s" % (w, list(self.layers)[0], at((a[0] + e[0]) / 2, (a[1] + e[1]) / 2))
        return "%s fill at x %.1f-%.1f, y %.1f-%.1f" % (self.obj.layer, self.box[0], self.box[2], self.box[1], self.box[3])


RANK = {"fill": 0, "pad": 1, "seg": 2, "via": 3}


def net_items(net):
    fills()
    out = []
    for i, (a, e, w, L, n) in enumerate(BRD.segs):
        if n == net:
            out.append(Item("seg", i, frozenset([L]), (min(a[0], e[0]) - w / 2, min(a[1], e[1]) - w / 2, max(a[0], e[0]) + w / 2,
                                                         max(a[1], e[1]) + w / 2), (a, e, w)))
    for v in BRD.vias:
        if v[2]["net"] == net:
            r = v[2]["size"] / 2
            out.append(Item("via", v, v[2]["span"], (v[0] - r, v[1] - r, v[0] + r, v[1] + r), (v[0], v[1], v[2]["size"])))
    for p in BRD.by_net.get(net, ()):
        poly = p.poly()
        out.append(Item("pad", p, p.cu, (min(q[0] for q in poly), min(q[1] for q in poly), max(q[0] for q in poly),
                                          max(q[1] for q in poly)), poly))
    for f in BRD._fills:
        if f.net == net:
            out.append(Item("fill", f, frozenset([f.layer]), f.box, f.chain))
    return out


def touch(A, B):
    """Where two copper items of one net meet on a layer both conduct on (a point in board mm), or None."""
    if not (A.layers & B.layers):
        return None
    a, b = A.box, B.box
    if a[0] > b[2] + EPS or b[0] > a[2] + EPS or a[1] > b[3] + EPS or b[1] > a[3] + EPS:
        return None
    if RANK[A.kind] > RANK[B.kind]:
        A, B = B, A
    k = (A.kind, B.kind)
    if k == ("fill", "fill"):
        return None
    if A.kind == "fill":
        ch = A.geo
        if B.kind == "pad":
            p = B.obj
            if ch.PointInside(V(p.x, p.y)):
                return (p.x, p.y)
            poly = B.geo
            for i in range(len(poly)):
                if ch.Collide(pcbnew.SEG(V(*poly[i - 1]), V(*poly[i])), 0):
                    return (p.x, p.y)
            return None
        if B.kind == "seg":
            s, e, w = B.geo
            for q in (s, e):
                if ch.PointInside(V(*q)):
                    return q
            if ch.Collide(pcbnew.SEG(V(*s), V(*e)), int(w / 2 * IU)):
                return ((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)
            return None
        x, y, sz = B.geo
        return (x, y) if ch.PointInside(V(x, y)) or ch.Collide(V(x, y), int(sz / 2 * IU)) else None
    if A.kind == "pad":
        p = A.obj
        if B.kind == "pad":
            return ((p.x + B.obj.x) / 2, (p.y + B.obj.y) / 2) if poly_poly(A.geo, B.geo) <= EPS else None
        if B.kind == "seg":
            s, e, w = B.geo
            return proj((p.x, p.y), s, e) if poly_seg(A.geo, s, e) <= w / 2 + EPS else None
        x, y, sz = B.geo
        return (x, y) if pt_poly(A.geo, x, y) <= sz / 2 + EPS else None
    if A.kind == "seg":
        s, e, w = A.geo
        if B.kind == "seg":
            d, p, q = seg_pts(s, e, B.geo[0], B.geo[1])
            return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) if d <= (w + B.geo[2]) / 2 + EPS else None
        x, y, sz = B.geo
        q = proj((x, y), s, e)
        return q if math.hypot(q[0] - x, q[1] - y) <= w / 2 + sz / 2 + EPS else None
    x, y, sz = A.geo
    return ((x + B.geo[0]) / 2, (y + B.geo[1]) / 2) if math.hypot(x - B.geo[0], y - B.geo[1]) <= (sz + B.geo[2]) / 2 + EPS else None


def island(start, cut):
    """The copper of start's net that start reaches without passing through a pad of `cut` (pads): (items, cut pads
    touched).  Two items that meet only on top of a cut pad, or within AT_PIN of its edge (two tracks leaving one pin),
    are not joined: they meet at the pin."""
    items = net_items(start.net)
    grid = collections.defaultdict(list)
    for it in items:
        for c in _cells(it.box, 2.0):
            grid[c].append(it)
    first = next(it for it in items if it.kind == "pad" and it.obj is start)
    cutset = set(id(p) for p in cut)
    seen, out, todo, hit = {id(first)}, [first], [first], []
    while todo:
        A = todo.pop()
        cand = {}
        for c in _cells(A.box, 2.0):
            for B in grid[c]:
                cand[id(B)] = B
        for B in cand.values():
            if id(B) in seen:
                continue
            c = touch(A, B)
            if c is None:
                continue
            if B.kind == "pad" and id(B.obj) in cutset:
                if B.obj not in hit:
                    hit.append(B.obj)
                continue
            both = A.layers & B.layers
            if any(p.cu & both and pt_poly(p.poly(), c[0], c[1]) <= AT_PIN for p in cut):
                continue
            seen.add(id(B))
            out.append(B)
            todo.append(B)
    return out, hit


def ohms(text):
    """A resistor's value as ohms ("16.9k", "16k9", "100k", "2.2k", "0.02", "1M"), or None."""
    t = (text or "").strip().replace(" ", "").replace("Ω", "").replace("ohm", "").replace("R", ".").rstrip(".")
    m = re.match(r"^(\d*\.?\d*)([kKmM]?)(\d*)$", t)
    if not m or not (m.group(1) or m.group(3)):
        return None
    num = m.group(1) + ("." + m.group(3) if m.group(3) else "")
    try:
        v = float(num.replace("..", "."))
    except ValueError:
        return None
    return v * {"": 1, "k": 1e3, "K": 1e3, "m": 1e-3, "M": 1e6}[m.group(2)]


def rail(net):
    return short(net).startswith("+")


def parts_on(net, refpat):
    """(footprint, its pad on net, its other pad) for each two-pad part matching refpat with a pad on net."""
    out = []
    for p in BRD.by_net.get(net, ()):
        fp = p.fp
        if re.match(refpat, fp["ref"]) and len(fp["pads"]) == 2:
            o = fp["pads"][1] if fp["pads"][0] is p else fp["pads"][0]
            out.append((fp, p, o))
    return out


def heater_strings():
    """Each heater string, from the netlist's nets on the board's pads: the pass device (a Q part with a pin on HEAT_I),
    its drain or collector net (the pin whose function is C or D), the resistors in series from it to the first net that
    is not a resistor-to-resistor node (the feed), and the pad of the string on that feed."""
    out = []
    for fp in BRD.fps:
        if not re.match(r"Q\d", fp["ref"]) or not any(like(p.net, HEAT_I) for p in fp["pads"]):
            continue
        dpads = [p for p in fp["pads"] if PIN.get((fp["ref"], p.num), ("", "", ""))[1].split("_")[0].upper() in ("C", "D")]
        if not dpads:
            dpads = [p for p in fp["pads"] if re.search(r"-(C|D)\)$", p.net)]
        if not dpads:
            continue
        drain = dpads[0].net
        tab = max([p for p in fp["pads"] if p.net == drain], key=lambda p: p.w * p.h)
        rs, cur, top = [], drain, None
        for _ in range(40):
            nxt = [(f, p, o) for f, p, o in parts_on(cur, r"R\d") if f["ref"] not in rs]
            if len(nxt) != 1:
                break
            f, p, o = nxt[0]
            rs.append(f["ref"])
            others = [q for q in BRD.by_net.get(o.net, ()) if q.fp is not f]
            if rail(o.net) or len(others) != 1 or not re.match(r"R\d", others[0].ref):
                top, cur = o, o.net
                break
            cur = o.net
        out.append(dict(q=fp["ref"], part=fp["value"], drain=drain, tab=tab, rs=rs, feed=cur if top else None, top=top))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# rules 14-23
# ---------------------------------------------------------------------------------------------------------------------
def kelvin():
    """Rule 14.  Each Kelvin tap: a KELVIN_R resistor with a pad on a KELVIN_PINS pin's net.  The copper from that pad
    must reach the rest of the rail only through the pin's own pad: walking the net's copper (tracks, vias, pad lands,
    fills) from the resistor's pad without passing through a flip-flop's pin-12 pad reaches no fill and no other pad,
    and touches exactly one pin-12 pad.  Every flip-flop gets a tap once any tap exists."""
    pins = [p for ref, num in KELVIN_PINS for p in BRD.pads if p.ref == ref and p.num == num]
    if not pins:
        return R(None, "no %s on this board" % "/".join("%s.%s" % k for k in KELVIN_PINS), number=None, limit=0, items=[])
    want = ohms(KELVIN_R)
    taps = []
    for fp in BRD.fps:
        if re.match(r"R\d", fp["ref"]) and len(fp["pads"]) == 2 and ohms(fp["value"]) == want:
            for p in fp["pads"]:
                if any(p.net == q.net for q in pins):
                    taps.append((fp, p, fp["pads"][1] if fp["pads"][0] is p else fp["pads"][0]))
    if not taps:
        return R(None, "no tap nets in this netlist (no %s resistor on %s's net)" % (
            KELVIN_R, " or ".join("%s pin %s" % k for k in KELVIN_PINS)), number=None, limit=0, items=[])
    rows = []
    for fp, a, b in taps:
        own = min(pins, key=lambda p: math.hypot(p.x - a.x, p.y - a.y))      # the tap's flip-flop: the nearest pin 12
        got, hit = island(a, pins)
        bad = [it for it in got if it.kind == "fill" or (it.kind == "pad" and it.obj is not a)]
        length = sum(math.hypot(it.geo[1][0] - it.geo[0][0], it.geo[1][1] - it.geo[0][1]) for it in got if it.kind == "seg")
        nv = sum(1 for it in got if it.kind == "via")
        ok = not bad and hit == [own]
        why = ("joins %s" % "; ".join(it.where() for it in bad[:3]) if bad else "" if ok else
               "reaches %s, not %s alone" % (" and ".join(p.name() for p in hit) or "no pin-12 pad", own.name()))
        rows.append(dict(tap=fp["ref"], tap_net=short(b.net), pin=own.name(), ok=ok, why=why,
                         track_mm=round(length, 2), vias=nv, at=(round(a.x, 2), round(a.y, 2))))
    missing = [p.name() for p in pins if not any(r["pin"] == p.name() for r in rows)]
    nbad = sum(1 for r in rows if not r["ok"])
    text = "%d of %d Kelvin taps not from their pin-12 pad alone, %d flip-flop pins without a good tap, against 0; %s" % (
        nbad, len(rows), len(missing), "; ".join("%s (%s) %s%s" % (
            r["tap"], r["tap_net"], ("from %s, %.1f mm of track, %d vias" % (r["pin"], r["track_mm"], r["vias"])) if r["ok"] else
            "FAILS: " + r["why"], "" if r["ok"] else " at %s" % at(*r["at"])) for r in rows))
    if missing:
        text += "; without: " + ", ".join(missing)
    return R(nbad == 0 and not missing, text, number=nbad + len(missing), limit=0, items=rows, missing=missing)


def heat33_path():
    """Rule 15.  The heater string whose feed net's name holds HEAT33: walking its feed's copper from the string's pad
    without passing through a FEED_CONN pad reaches no pad of any other part, and touches a FEED_CONN pad (its own path
    from the connector's 3.3 V pins; nothing shared with the regulators' feeds)."""
    strings = heater_strings()
    s33 = [s for s in strings if s["feed"] and HEAT33 in short(s["feed"])]
    if not s33:
        return R(None, "no 3.3 V heater string in this netlist (%d strings, fed from %s)" % (
            len(strings), ", ".join(sorted(set(short(s["feed"]) for s in strings if s["feed"]))) or "-"), number=None, limit=0,
            items=[])
    rows = []
    for s in s33:
        own, net, start, bad, hit, via = set(s["rs"]), s["feed"], s["top"], [], [], []
        for _ in range(4):                           # the string's net, then through its switch and net tie, if any
            cut = [p for p in BRD.by_net.get(net, ()) if re.match(FEED_CONN, p.ref)]
            got, hit = island(start, cut)
            pads = [it.obj for it in got if it.kind == "pad" and it.obj.ref not in own]
            ser = sorted(set(p.ref for p in pads if re.match(SERIES, p.fp["value"])))
            # a capacitor from the walked net to ground at a series part is its decoupling, not a shared load
            caps = [p for p in pads if p.ref.startswith("C") and ser]
            bad += [p for p in pads if p.ref not in ser and p not in caps]
            if hit or len(ser) != 1:
                break
            own.add(ser[0])
            mine = [p for p in BRD.pads if p.ref == ser[0] and p.net and p.net != net and short(p.net) != "GND"]
            if not mine:
                break
            cnt = collections.Counter(p.net for p in mine)
            net = max(cnt, key=lambda n: cnt[n])
            start = next(p for p in mine if p.net == net)
            via.append("%s to %s" % (ser[0], short(net)))
        ok = not bad and bool(hit)
        rows.append(dict(q=s["q"], feed=short(s["feed"]), top=s["top"].name(), ok=ok, conn=[p.name() for p in hit],
                         through=via, shared=["%s %s" % (p.name(), p.fp["value"][:14]) for p in bad],
                         at=(round(s["top"].x, 2), round(s["top"].y, 2))))
    nbad = sum(1 for r in rows if not r["ok"])
    return R(nbad == 0, "%d of %d 3.3 V heater strings sharing copper or not fed from %s's pins, against 0; %s" % (
        nbad, len(rows), FEED_CONN.strip("$"), "; ".join("%s's string (%s at %s on %s): %s" % (
            r["q"], r["top"], at(*r["at"]), r["feed"], ("own path from " + ", ".join(r["conn"]) + (
                " through " + ", ".join(r["through"]) if r["through"] else "")) if r["ok"] else
            ("meets %d other pads: %s" % (len(r["shared"]), ", ".join(r["shared"][:4])) if r["shared"] else
             "touches no %s pad" % FEED_CONN.strip("$"))) for r in rows)), number=nbad, limit=0, items=rows)


def net_area(net, tab):
    """{layer: mm2} of the net's copper (fills, tracks, pad lands, vias) joined to the tab pad: the pieces on the tab's
    layer that hold it, then every piece that holds a via of the net that a counted piece holds, until none is added."""
    fills()
    to_iu = int(0.005 * IU)
    pieces = {}
    for L in BRD.stack:
        lid = BRD.lid[L]
        ps = pcbnew.SHAPE_POLY_SET()
        for n, lay_, s in BRD._fillsets:
            if n == net and lay_ == L:
                ps.Append(s)
        for t, n, lay_ in BRD.tracks:
            if n == net and lay_ == L:
                t.TransformShapeToPolygon(ps, lid, 0, to_iu, pcbnew.ERROR_INSIDE)
        for p in BRD.by_net.get(net, ()):
            if L in p.flash:
                p.obj.TransformShapeToPolygon(ps, lid, 0, to_iu, pcbnew.ERROR_INSIDE)
        for v in BRD.vias:
            if v[2]["net"] == net and L in v[2]["span"]:
                v[2]["obj"].TransformShapeToPolygon(ps, lid, 0, to_iu, pcbnew.ERROR_INSIDE)
        if ps.OutlineCount():
            ps.Simplify()
            ps.Fracture()
            pieces[L] = (ps, [ps.Outline(i) for i in range(ps.OutlineCount())])
    vias = [(v[0], v[1]) for v in BRD.vias if v[2]["net"] == net]
    keep = set()
    for L in tab.flash:
        if L in pieces:
            keep |= set((L, i) for i, o in enumerate(pieces[L][1]) if o.PointInside(V(tab.x, tab.y)))
    held = set()
    while True:
        new = set(j for j, (x, y) in enumerate(vias) if j not in held and any(pieces[L][1][i].PointInside(V(x, y)) for L, i in keep))
        if not new:
            break
        held |= new
        for L, (ps, outs) in pieces.items():
            for i, o in enumerate(outs):
                if (L, i) not in keep and any(o.PointInside(V(*vias[j])) for j in new):
                    keep.add((L, i))
    area = collections.defaultdict(float)
    for L, i in keep:
        area[L] += pieces[L][1][i].Area() / (IU * IU)
    return dict(area)


def drain_pour():
    """Rule 16.  Each heater pass device's drain or collector net: its copper on every layer joined to the tab, in mm2,
    against DRAIN_MIN.  (The fill alone is listed too: RC2.1's audit quoted the fill, 46 mm2 for Q501.)"""
    rows = []
    for s in heater_strings():
        a = net_area(s["drain"], s["tab"])
        zone = sum(f.chain.Area() / (IU * IU) for f in fills() if f.net == s["drain"])
        rows.append(dict(q=s["q"], part=s["part"], net=short(s["drain"]), mm2=round(sum(a.values()), 1),
                         layers={L: round(v, 1) for L, v in sorted(a.items())}, fill_mm2=round(zone, 1),
                         at=(round(s["tab"].x, 2), round(s["tab"].y, 2))))
    if not rows:
        return R(None, "no heater pass device (a Q part with a pin on %s)" % "/".join(HEAT_I), number=None, limit=DRAIN_MIN, items=[])
    rows.sort(key=lambda r: r["mm2"])
    bad = [r for r in rows if r["mm2"] < DRAIN_MIN - 1e-6]
    return R(not bad, "smallest %.1f mm2 against %.0f or more, %d of %d pass devices under it; %s" % (
        rows[0]["mm2"], DRAIN_MIN, len(bad), len(rows), "; ".join("%s %s %.1f mm2 (%s; fill alone %.1f) tab at %s" % (
            r["q"], r["part"][:10], r["mm2"], ", ".join("%s %.1f" % kv for kv in r["layers"].items()), r["fill_mm2"], at(*r["at"]))
            for r in rows)), number=rows[0]["mm2"], limit=DRAIN_MIN, items=rows)


def loop_order(segs):
    """An Edge.Cuts chain's segments as one ordered list of points (the chain's pieces are stored in any order)."""
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    ends = collections.defaultdict(list)
    for i, (a, e) in enumerate(segs):
        ends[key(a)].append(i)
        ends[key(e)].append(i)
    used, pts = {0}, [segs[0][0], segs[0][1]]
    while True:
        nxt = [i for i in ends[key(pts[-1])] if i not in used]
        if not nxt:
            break
        i = nxt[0]
        used.add(i)
        a, e = segs[i]
        pts.append(e if key(a) == key(pts[-1]) else a)
    if len(used) < len(segs):                     # pieces that do not chain: append them as they are
        for i, (a, e) in enumerate(segs):
            if i not in used:
                pts += [a, e]
    return pts


def edge_stitch():
    """Rule 17.  Along the outline and each slot: the ground vias and plated ground holes whose centre lies within
    EDGE_BAND of it, placed at their nearest point along it; every gap between neighbours (round the loop) over
    EDGE_PITCH is listed with its middle."""
    marks = [(v[0], v[1]) for v in BRD.vias if short(v[2]["net"]) == "GND"]
    marks += [(p.x, p.y) for p in BRD.pads if p.kind == "pth" and short(p.net) == "GND"]
    g = Grid([(x, y, None) for x, y in marks], 2.0)
    loops = [("the outline", BRD.outline)] + [("the slot at x %.1f-%.1f, y %.1f-%.1f" % (b[0], b[2], b[1], b[3]), ch)
                                             for b, ch in BRD.slots]
    gaps, total, stitched, edge_len = [], 0, 0, 0.0
    for name, segs in loops:
        if not segs:
            continue
        pts = loop_order(segs)
        cum = [0.0]
        for a, e in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.hypot(e[0] - a[0], e[1] - a[1]))
        L = cum[-1]
        edge_len += L
        pos = []
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        cand = [m for m in marks if x0 - EDGE_BAND <= m[0] <= x1 + EDGE_BAND and y0 - EDGE_BAND <= m[1] <= y1 + EDGE_BAND]
        for x, y in cand:
            best = None
            for i, (a, e) in enumerate(zip(pts, pts[1:])):
                q = proj((x, y), a, e)
                d = math.hypot(q[0] - x, q[1] - y)
                if best is None or d < best[0]:
                    best = (d, cum[i] + math.hypot(q[0] - a[0], q[1] - a[1]))
            if best and best[0] <= EDGE_BAND:
                pos.append(best[1])
        pos.sort()
        total += len(pos)

        def point(s):
            s %= L
            for i in range(len(cum) - 1):
                if cum[i + 1] >= s:
                    a, e = pts[i], pts[i + 1]
                    t = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
                    return (a[0] + t * (e[0] - a[0]), a[1] + t * (e[1] - a[1]))
            return pts[-1]
        if not pos:
            gaps.append(dict(edge=name, gap=round(L, 2), at=tuple(round(c, 2) for c in point(0)), whole=True))
            continue
        for i, s in enumerate(pos):
            nxt = pos[i + 1] if i + 1 < len(pos) else pos[0] + L
            d = nxt - s
            if d > EDGE_PITCH + 1e-6:
                gaps.append(dict(edge=name, gap=round(d, 2), at=tuple(round(c, 2) for c in point(s + d / 2)), whole=False))
            else:
                stitched += d
    gaps.sort(key=lambda r: -r["gap"])
    over = sum(r["gap"] for r in gaps)
    return R(not gaps, "%.0f of %.0f mm of edge in %d gaps over %.1f mm between edge ground vias (centres within %.1f mm of the "
             "outline or a slot) against 0; %d stitches; worst: %s" % (
                 over, edge_len, len(gaps), EDGE_PITCH, EDGE_BAND, total,
                 "; ".join("%.1f mm on %s at %s%s" % (r["gap"], r["edge"], at(*r["at"]), " (no stitch at all)" if r["whole"] else "")
                           for r in gaps[:3]) or "none"),
             number=round(over, 1), limit=0, items=gaps, gaps=len(gaps), edge_mm=round(edge_len, 1))


def tp_ground():
    """Rule 18.  Test points: TP parts (or TestPoint footprints) and MMCX jacks on a TP_FAST net.  One on a TP_FAST,
    RF-class or fast net must be an MMCX jack, DNP (on the board or in the netlist), with ground legs, each SMD leg with a
    ground via within GND_PAD_NEAR.  Each other (DC) test pad needs a ground test pad within PROBE_REACH."""
    fast = lambda n: short(n).startswith(TP_FAST) or n in RF or is_fast(n)
    jacks, pads, gpads = [], [], []
    for fp in BRD.fps:
        tp = fp["ref"].startswith("TP") or "TESTPOINT" in fp["lib"].upper()
        mmcx = "MMCX" in fp["lib"].upper()
        sig = [p for p in fp["pads"] if p.num and p.net and short(p.net) != "GND"]
        if mmcx and sig and short(sig[0].net).startswith(TP_FAST):
            jacks.append((fp, sig[0]))
        elif tp and sig:
            pads.append((fp, sig[0]))
        elif tp and any(short(p.net) == "GND" for p in fp["pads"]):
            gpads.append(fp)
    rows = []
    for fp, s in jacks:
        legs = [p for p in fp["pads"] if short(p.net) == "GND"]
        far = []
        for p in legs:
            if p.kind != "pth":
                d, _ = BRD.gnd.nearest(p.x, p.y)
                if d is None or d > GND_PAD_NEAR:
                    far.append((p.name(), round(d, 2) if d is not None else 999.0))
        dnp = fp["dnp"] or COMP.get(fp["ref"], {}).get("dnp", False)
        why = [w for w, bad in (("fitted, not DNP", not dnp), ("no ground leg", not legs),
                                ("legs with no ground via within %.1f mm: %s" % (GND_PAD_NEAR, ", ".join("%s %.2f" % f for f in far)), far))
               if bad]
        rows.append(dict(tp=fp["ref"], net=short(s.net), kind="jack", ok=not why, why="; ".join(why), at=(round(s.x, 2), round(s.y, 2))))
    for fp, s in pads:
        if fast(s.net):
            rows.append(dict(tp=fp["ref"], net=short(s.net), kind="pad", ok=False, why="a pad on a fast or RF net (an MMCX jack is asked)",
                             at=(round(s.x, 2), round(s.y, 2))))
            continue
        d = min([math.hypot(g["x"] - s.x, g["y"] - s.y) for g in gpads] or [999.0])
        g = min(gpads, key=lambda g: math.hypot(g["x"] - s.x, g["y"] - s.y))["ref"] if gpads else "none"
        rows.append(dict(tp=fp["ref"], net=short(s.net), kind="pad", ok=d <= PROBE_REACH, d=round(d, 2), gnd=g,
                         why="" if d <= PROBE_REACH else "nearest ground test pad %s %.1f mm" % (g, d), at=(round(s.x, 2), round(s.y, 2))))
    if not rows:
        return R(None, "no test points", number=None, limit=0, items=[])
    bad = [r for r in rows if not r["ok"]]
    nj = sum(1 for r in rows if r["kind"] == "jack")
    return R(not bad, "%d of %d test points short of their rule against 0 (%d MMCX test jacks: DNP, ground legs with vias; %d DC "
             "pads: a ground test pad within %.0f mm, %d ground test pads)%s" % (
                 len(bad), len(rows), nj, len(rows) - nj, PROBE_REACH, len(gpads),
                 ("; worst: " + "; ".join("%s %s: %s" % (r["tp"], r["net"], r["why"]) for r in
                                          sorted(bad, key=lambda r: (r["kind"], -r.get("d", 0)))[:4])) if bad else ""),
             number=len(bad), limit=0, items=rows)


def feed_strings():
    """Each FF_PART output's feed string: inductors in series from the output's net to a rail; (flip-flop, its pin, the
    inductors, the rail-end pad)."""
    out = []
    for fp in BRD.fps:
        if not fp["value"].upper().startswith(FF_PART.upper()):
            continue
        for p in fp["pads"]:
            if not p.num or not p.net or rail(p.net) or short(p.net) == "GND":
                continue
            chain, cur, end = [], p.net, None
            for _ in range(8):
                nxt = [(f, a, b) for f, a, b in parts_on(cur, r"L\d") if f["ref"] not in chain]
                if not nxt:
                    break
                f, a, b = nxt[0]
                chain.append(f["ref"])
                cur = b.net
                if rail(cur):
                    end = b
                    break
            if end is not None:
                out.append(dict(ff=fp["ref"], pin=p.num, out=short(p.net), chokes=chain, rail=end.net, end=end))
    return out


def spare_caps():
    """Rule 19.  At each flip-flop feed string's rail end (the last inductor's pad on the rail): the nearest capacitor
    (fitted or DNP) from that rail to GND, pad edge to pad edge, against SPARE_REACH; and its ground pad's nearest ground
    via against GND_PAD_NEAR."""
    rows = []
    for s in feed_strings():
        e = s["end"]
        best = None
        for fp, p, o in parts_on(s["rail"], r"C\d"):
            if short(o.net) != "GND":
                continue
            d = poly_poly(e.poly(), p.poly()) if math.hypot(p.x - e.x, p.y - e.y) < 15 else math.hypot(p.x - e.x, p.y - e.y)
            if best is None or d < best[0]:
                best = (d, fp, o)
        if best:
            gv, _ = BRD.gnd.nearest(best[2].x, best[2].y)
            gv = round(gv, 2) if gv is not None else 999.0
        ok = bool(best) and best[0] <= SPARE_REACH + 1e-6 and gv <= GND_PAD_NEAR + 1e-6
        rows.append(dict(ff=s["ff"], out=s["out"], chokes=s["chokes"], end=e.name(), cap=best[1]["ref"] if best else None,
                         d=round(best[0], 2) if best else 999.0, gnd_via=gv if best else None, ok=ok,
                         at=(round(e.x, 2), round(e.y, 2))))
    if not rows:
        return R(None, "no %s feed string (inductors from an output to a rail)" % FF_PART, number=None, limit=0, items=[])
    bad = [r for r in rows if not r["ok"]]
    return R(not bad, "%d of %d flip-flop feed strings without a capacitor within %.1f mm of the rail-end pad (edge to edge; its ground "
             "via within %.1f mm) against 0; %s" % (
                 len(bad), len(rows), SPARE_REACH, GND_PAD_NEAR, "; ".join("%s %s via %s: %s %s" % (
                     r["ff"], r["out"], "-".join(r["chokes"]), r["end"], ("%s %.2f mm, ground via %.2f" % (r["cap"], r["d"], r["gnd_via"]))
                     if r["cap"] else "no capacitor on the rail") for r in rows)), number=len(bad), limit=0, items=rows)


def cp_ground():
    """Rule 20.  The PLL's charge-pump node and its loop filter (the nets reached from the CPout pin through two-pad R
    and C parts, never through GND or a rail): every 0.2 mm of their tracks, and each of their pads, has no other net's
    copper on an adjacent copper layer within the track's half width (the pad's land), and ground on at least one."""
    pll = [fp for fp in BRD.fps if fp["value"].upper().startswith(PLL_PART.upper())]
    if not pll:
        return R(None, "no %s" % PLL_PART, number=None, limit=0, items=[])
    rows, nets, parts = [], set(), set()
    for fp in pll:
        cp = [p for p in fp["pads"] if PIN.get((fp["ref"], p.num), ("", "", ""))[1].lower().startswith(CP_FUNC)]
        if not cp:
            continue
        todo = [cp[0].net]
        nets.add(cp[0].net)
        while todo and len(nets) < 10:
            n = todo.pop()
            for f, a, b in parts_on(n, r"(R|C)\d"):
                parts.add(f["ref"])
                if short(b.net) != "GND" and not rail(b.net) and b.net not in nets:
                    nets.add(b.net)
                    todo.append(b.net)
    if not nets:
        return R(None, "no %s pin on %s" % (CP_FUNC, PLL_PART), number=None, limit=0, items=[])
    st = BRD.stack
    samples = []
    for a, e, w, L, n in BRD.segs:
        if n in nets:
            k = max(1, int(math.ceil(math.hypot(e[0] - a[0], e[1] - a[1]) / CP_STEP)))
            for i in range(k + 1):
                t = i / k
                samples.append(("track", n, L, a[0] + t * (e[0] - a[0]), a[1] + t * (e[1] - a[1]), w / 2, CP_STEP if i < k else 0.0))
    for n in nets:
        for p in BRD.by_net.get(n, ()):
            for L in p.flash:
                samples.append(("pad " + p.name(), n, L, p.x, p.y, min(p.w, p.h) / 2, 0.0))
    bad_mm, bad_pads, total_mm, skipped = 0.0, set(), 0.0, 0
    own = [(v[0], v[1], v[2]["size"] / 2 + CP_VIA_CLEAR) for v in BRD.vias if v[2]["net"] in nets]
    for what, n, L, x, y, r, step in samples:
        if any(math.hypot(x - vx, y - vy) <= vr for vx, vy, vr in own):
            skipped += 1                         # at the line's own via: its antipad, the layer change, not the line
            continue
        total_mm += step
        i = st.index(L)
        adj = [st[j] for j in (i - 1, i + 1) if 0 <= j < len(st)]
        foreign, ground = [], False
        for A in adj:
            got = nets_at(A, x, y, r)
            foreign += ["%s %s on %s" % (short(m), k, A) for m, k in got.items() if short(m) != "GND" and m not in nets]
            ground = ground or any(short(m) == "GND" for m in nets_at(A, x, y, 0.0))
        if foreign or not ground:
            rows.append(dict(what=what, net=short(n), layer=L, at=(round(x, 2), round(y, 2)),
                             why=", ".join(sorted(set(foreign))) if foreign else "no ground on %s" % " or ".join(adj)))
            if step:
                bad_mm += step
            elif what != "track":
                bad_pads.add(what)
    worst = collections.OrderedDict()
    for r in rows:
        worst.setdefault((r["net"], r["layer"], r["why"]), r)
    return R(not rows, "%.1f of %.1f mm of charge-pump and loop-filter track and %d of their pads over another net's copper or "
             "no ground against 0 (nets %s; parts %s; %d samples at the lines' own vias not counted); %s" % (
                 bad_mm, total_mm, len(bad_pads), ", ".join(sorted(short(n) for n in nets)), ", ".join(sorted(parts)) or "-", skipped,
                 "; ".join("%s on %s at %s: %s" % (r["net"], r["layer"], at(*r["at"]), r["why"]) for r in list(worst.values())[:3])
                 or "all over ground"), number=round(bad_mm + len(bad_pads), 1), limit=0, items=rows,
             nets=sorted(short(n) for n in nets), mm=round(bad_mm, 1), pads=sorted(bad_pads))


def pulldowns():
    """Rule 21 (the netlist).  Each PULLDOWNS net has a resistor of PULLDOWN_OHMS to GND."""
    refpins = collections.defaultdict(dict)
    for (ref, num), (net, fn, pt) in PIN.items():
        refpins[ref][num] = net
    rows = []
    for name in PULLDOWNS:
        nets = [n for n in CLS if short(n) == name]
        rs = []
        for n in nets:
            for ref, pins in refpins.items():
                if re.match(r"R\d", ref) and len(pins) == 2 and n in pins.values() and any(short(m) == "GND" for m in pins.values()):
                    rs.append((ref, COMP.get(ref, {}).get("value", "?")))
        good = [r for r in rs if ohms(r[1]) == PULLDOWN_OHMS]
        rows.append(dict(net=name, found=bool(nets), to_gnd=["%s %s" % r for r in rs], ok=bool(good)))
    bad = [r for r in rows if not r["ok"]]
    return R(not bad, "%d of %d lines without %.0f k to ground against 0: %s" % (
        len(bad), len(rows), PULLDOWN_OHMS / 1e3, "; ".join("%s %s" % (r["net"], ", ".join(r["to_gnd"]) if r["to_gnd"] else
                                                                       ("none" if r["found"] else "no such net")) for r in rows)),
             number=len(bad), limit=0, items=rows)


def void_size():
    """Rule 22 (info).  Each MMCX jack's signal pad and each VOID_PKG pad on a fast or RF net: on the next copper layer
    inward (every inner layer for a through-hole pin), the share of the pad's area with ground under it and the distance
    from the pad's centre to that ground.  S6 sets the voids; this reports them."""
    fills()
    gsets = collections.defaultdict(list)
    for n, L, ps in BRD._fillsets:
        if short(n) == "GND":
            gsets[L].append(ps)
    rows = []
    for fp in BRD.fps:
        mmcx = "MMCX" in fp["lib"].upper()
        small = VOID_PKG in fp["lib"]
        if not mmcx and not small:
            continue
        for p in fp["pads"]:
            if not p.net or short(p.net) == "GND" or (not mmcx and not (p.net in RF or is_fast(p.net))):
                continue
            st = BRD.stack
            under = st[1:-1] if p.kind == "pth" else [st[1]] if p.front else [st[-2]]
            poly = p.poly()
            x0, y0 = min(q[0] for q in poly), min(q[1] for q in poly)
            x1, y1 = max(q[0] for q in poly), max(q[1] for q in poly)
            grid = [(x0 + (x1 - x0) * (i + 0.5) / 5, y0 + (y1 - y0) * (j + 0.5) / 5) for i in range(5) for j in range(5)]
            grid = [g for g in grid if in_poly(poly, g[0], g[1])] or [(p.x, p.y)]
            per = []
            for L in under:
                cov = sum(1 for g in grid if any(s.Contains(V(*g)) for s in gsets[L])) / len(grid)
                d2 = [s.SquaredDistance(V(p.x, p.y)) for s in gsets[L] if s.OutlineCount()]
                clear = math.sqrt(min(d2)) / IU if d2 else 999.0
                per.append((L, cov, clear))
            L, cov, clear = min(per, key=lambda t: t[1])
            rows.append(dict(pad=p.name(), part=fp["lib"][:24], net=short(p.net), layer=L, ground_under=round(cov, 2),
                             clear=round(clear, 2), void=cov < 0.5, at=(round(p.x, 2), round(p.y, 2))))
    if not rows:
        return R(None, "no MMCX or fast %s pad" % VOID_PKG, number=None, limit=None, items=[])
    jk = [r for r in rows if "MMCX" in r["part"].upper()]
    sm = [r for r in rows if r not in jk]
    rng = lambda rs: ("%.2f-%.2f mm" % (min(r["clear"] for r in rs), max(r["clear"] for r in rs))) if rs else "-"
    return R(None, "%d pads with a void under them (ground under less than half the pad); MMCX signal pads %d of %d voided, "
             "centre to ground %s; fast %s pads %d of %d voided, centre to ground %s" % (
                 sum(r["void"] for r in rows), sum(r["void"] for r in jk), len(jk), rng(jk), VOID_PKG,
                 sum(r["void"] for r in sm), len(sm), rng(sm)), number=sum(r["void"] for r in rows), limit=None, items=rows)


def lane_match():
    """Rule 23.  sim/pair_skew.py's lane row, read from its --out JSON (--pair-skew FILE; without it, build/pair_skew.json
    when that measured this board and is newer than it).  Not recomputed.  Gate: the mismatch and its eps_eff range
    within LANE_LIMIT, as pair_skew's own test."""
    src = OPT.get("pair_skew")
    auto = os.path.join(ROOT, "build", "pair_skew.json")
    if not src and os.path.exists(auto):
        try:
            b = json.load(open(auto)).get("board")
        except ValueError:
            b = None
        if b and os.path.abspath(b) == BRD.path and os.path.getmtime(auto) >= os.path.getmtime(BRD.path):
            src = auto
    if not src:
        return R(None, "no pair_skew JSON for this board (python3 sim/pair_skew.py --board B --out J; then --pair-skew J)",
                 number=None, limit=LANE_LIMIT, items=[])
    d = json.load(open(src))
    rows = d.get("lanes") or []
    rel = os.path.relpath(src, ROOT) if os.path.abspath(src).startswith(ROOT + os.sep) else src
    if not rows:
        return R(False, "%s has no lane row" % rel, number=None, limit=LANE_LIMIT, items=[])
    r = rows[0]
    if r.get("error"):
        return R(False, "%s: %s" % (rel, r["error"]), number=None, limit=LANE_LIMIT, items=rows)
    other = d.get("board") and os.path.abspath(d["board"]) != BRD.path
    mm_, rng = r["mismatch_ps"], r.get("mismatch_range_ps") or [r["mismatch_ps"]] * 2
    ok = mm_ <= LANE_LIMIT + 1e-9 and rng[1] <= LANE_LIMIT + 1e-9 and not other
    return R(ok, "mismatch %.1f ps (eps_eff corners %.1f-%.1f) against %.1f ps; %s; from %s%s" % (
        mm_, rng[0], rng[1], LANE_LIMIT, "  ".join("%s %.1f ps" % (x["lane"], x["data_minus_clock_ps"]) for x in r.get("lanes", [])),
        rel, ("; FAILS: the JSON measured %s, not this board" % d["board"]) if other else
        ("; note: the JSON is older than the board" if os.path.getmtime(src) < os.path.getmtime(BRD.path) else "")),
             number=mm_, limit=LANE_LIMIT, items=rows, source=rel)


def _chains(segs):
    """Segments [(a, e)] joined end to end into polylines (a joint of three or more ends one): [[point, ...], ...]."""
    key = lambda p: (round(p[0], 2), round(p[1], 2))
    adj = collections.defaultdict(list)
    for i, (a, e) in enumerate(segs):
        adj[key(a)].append(i)
        adj[key(e)].append(i)
    used, out = set(), []

    def walk(node, i):
        pts = [segs[i][0] if key(segs[i][0]) == node else segs[i][1]]
        while True:
            used.add(i)
            a, e = segs[i]
            nxt = e if key(a) == node else a
            pts.append(nxt)
            node = key(nxt)
            more = [k for k in adj[node] if k not in used]
            if len(adj[node]) != 2 or not more:
                return pts
            i = more[0]
    for node in [n for n, l in adj.items() if len(l) != 2]:
        for i in adj[node]:
            if i not in used:
                out.append(walk(node, i))
    for i in range(len(segs)):                  # closed loops
        if i not in used:
            out.append(walk(key(segs[i][0]), i))
    return out


def fence_density():
    """Rule 26 (the coordinator's ruling of 2026-12-09; CLAUDE_PCB.md gate 32; RC3_PLAN item 17, section 9 rows 61 and 64).
    Each RF-class net with FENCE_RUN mm or more of track FENCE_MIN_W or wider on F.Cu and B.Cu: the ground vias and plated
    ground holes whose centre lies within FENCE_REACH of that run's centre line, per mm of run (the audit's measure,
    build/pod8/audit/B/m3.py), against FENCE_MIN.  Each net also reports, for each side of its run, the longest stretch
    between neighbouring fence vias (each placed at its nearest point on the run, on the side it stands; a piece of run
    with fewer than two on a side counts its whole length), against FENCE_GAP (reported).  A failing net is listed with
    its run's box, for the EM boxes.  RF-class copper on the outer layers narrower than FENCE_MIN_W is reported per net
    (its length), not measured or gated."""
    outer = (BRD.stack[0], BRD.stack[-1])
    byn = collections.defaultdict(list)
    thin = collections.defaultdict(float)
    for a, e, w, L, n in BRD.segs:
        if n in RF and L in outer and (a[0] != e[0] or a[1] != e[1]):
            if w >= FENCE_MIN_W - 1e-6:
                byn[n].append((a, e, L))
            else:
                thin[short(n)] += math.hypot(e[0] - a[0], e[1] - a[1])
    thin = sorted(((n, round(v, 2)) for n, v in thin.items()), key=lambda t: -t[1])
    marks = [(v[0], v[1], None) for v in BRD.vias if short(v[2]["net"]) == "GND"]
    marks += [(p.x, p.y, None) for p in BRD.pads if p.kind == "pth" and short(p.net) == "GND"]
    g = Grid(marks, 2.0)
    rows = []
    for n, ss in byn.items():
        run = sum(math.hypot(e[0] - a[0], e[1] - a[1]) for a, e, _ in ss)
        if run < FENCE_RUN - 1e-9:
            continue
        near = {}
        for a, e, _ in ss:
            L = math.hypot(e[0] - a[0], e[1] - a[1])
            for k in range(int(L / 1.0) + 1):        # the marks within reach of the segment, found from points along it
                t = min(1.0, k / max(L, 1e-9))
                x, y = a[0] + t * (e[0] - a[0]), a[1] + t * (e[1] - a[1])
                for m in g.within(x, y, FENCE_REACH + 1.0):
                    if pt_seg(m[0], m[1], a[0], a[1], e[0], e[1]) <= FENCE_REACH + 1e-9:
                        near[(m[0], m[1])] = m
        gaps = {1: (0.0, None), -1: (0.0, None)}      # side: (longest, its middle)
        layers = sorted(set(L for _, _, L in ss))
        for lay in layers:
            for pts in _chains([(a, e) for a, e, L in ss if L == lay]):
                cum = [0.0]
                for a, e in zip(pts, pts[1:]):
                    cum.append(cum[-1] + math.hypot(e[0] - a[0], e[1] - a[1]))
                pos = {1: [], -1: []}
                for x, y in near:
                    best = None
                    for i, (a, e) in enumerate(zip(pts, pts[1:])):
                        d = pt_seg(x, y, a[0], a[1], e[0], e[1])
                        if best is None or d < best[0]:
                            q = proj((x, y), a, e)
                            best = (d, cum[i] + math.hypot(q[0] - a[0], q[1] - a[1]), 1 if _cross(a[0], a[1], e[0], e[1], x, y) > 0 else -1)
                    if best and best[0] <= FENCE_REACH + 1e-9:
                        pos[best[2]].append(best[1])

                def point(s):
                    for i in range(len(cum) - 1):
                        if cum[i + 1] >= s:
                            a, e = pts[i], pts[i + 1]
                            t = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
                            return (round(a[0] + t * (e[0] - a[0]), 2), round(a[1] + t * (e[1] - a[1]), 2))
                    return (round(pts[-1][0], 2), round(pts[-1][1], 2))
                for sd in (1, -1):
                    ps = sorted(pos[sd])
                    # between fence vias (the ruling's words); a side with fewer than two along this piece of run is
                    # unfenced along all of it
                    spans = list(zip(ps, ps[1:])) if len(ps) >= 2 else [(0.0, cum[-1])]
                    for s0, s1 in spans:
                        if s1 - s0 > gaps[sd][0]:
                            gaps[sd] = (s1 - s0, point((s0 + s1) / 2))
        xs = [p[0] for a, e, _ in ss for p in (a, e)]
        ys = [p[1] for a, e, _ in ss for p in (a, e)]
        dens = len(near) / run
        rows.append(dict(net=short(n), run_mm=round(run, 2), vias=len(near), per_mm=round(dens, 3), layers=layers,
                         box=(round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)),
                         gap_left=round(gaps[1][0], 2), gap_left_at=gaps[1][1], gap_right=round(gaps[-1][0], 2),
                         gap_right_at=gaps[-1][1], fail=dens < FENCE_MIN - 1e-9))
    if not rows:
        return R(None, "no RF-class net with %.0f mm or more on the outer layers (RF class: %s)" % (FENCE_RUN, RF_SRC),
                 number=None, limit=0, items=[])
    rows.sort(key=lambda r: r["per_mm"])
    bad = [r for r in rows if r["fail"]]
    gap = lambda r: max(r["gap_left"], r["gap_right"])
    wide = [r for r in rows if gap(r) > FENCE_GAP + 1e-9]
    box = lambda b: "x %.1f-%.1f, y %.1f-%.1f" % (b[0], b[2], b[1], b[3])
    fmt = lambda r: "%s %.2f a mm (%d in %.1f mm, %s, %s; longest gap a side %.1f / %.1f mm)" % (
        r["net"], r["per_mm"], r["vias"], r["run_mm"], "/".join(r["layers"]), box(r["box"]), r["gap_left"], r["gap_right"])
    return R(not bad, "%d of %d RF-class nets' outer runs (%.0f mm or more on F.Cu/B.Cu, %.2f mm or wider) under %.1f ground "
             "vias a mm within %.1f mm against 0; median %.2f a mm; %d nets with a gap over %.1f mm between fence vias on a side (target, "
             "reported; longest %.1f mm, %s); worst: %s" % (
                 len(bad), len(rows), FENCE_RUN, FENCE_MIN_W, FENCE_MIN, FENCE_REACH, median([r["per_mm"] for r in rows]), len(wide),
                 FENCE_GAP, max(gap(r) for r in rows), max(rows, key=gap)["net"], "; ".join(fmt(r) for r in rows[:3])),
             number=len(bad), limit=0, items=rows, median=round(median([r["per_mm"] for r in rows]), 3),
             thin=[dict(net=n, mm=v) for n, v in thin],
             lines=["under %.1f: %s; longest gaps at %s / %s" % (FENCE_MIN, fmt(r), r["gap_left_at"], r["gap_right_at"])
                    for r in bad[3:]] +
                   (["narrower than %.2f mm (reported, not gated): %d nets, %.1f mm: %s" % (
                       FENCE_MIN_W, len(thin), sum(v for _, v in thin), ", ".join("%s %.1f" % t for t in thin))] if thin else []))


def _const(path, name):
    """A module-level number NAME = value in a source file (read, not imported: sim/ and gen/ need modules KiCad's Python
    lacks)."""
    try:
        m = re.search(r"^%s\s*=\s*([0-9.]+)" % name, open(path).read(), re.M)
        return float(m.group(1)) if m else None
    except OSError:
        return None


def _class_gaps():
    """({class: diff-pair gap}, net short name -> class) from the board's .kicad_pro beside it (else hardware/'s), with
    the netlist's classes first."""
    pro = os.path.splitext(BRD.path)[0] + ".kicad_pro"
    if not os.path.exists(pro):
        pro = os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pro")
    ns = json.load(open(pro))["net_settings"]
    gaps = dict((c["name"], c.get("diff_pair_gap")) for c in ns.get("classes", []))
    pats = [(p["pattern"], p["netclass"]) for p in ns.get("netclass_patterns") or []]
    by_short = dict((short(n), c) for n, c in CLS.items() if c)

    def cls(n):
        if n in by_short:
            return by_short[n]
        for pat, c in pats:
            if fnmatch.fnmatchcase(n, pat) or fnmatch.fnmatchcase(n, short(pat)):
                return c
        return "Default"
    return gaps, cls


_RECOMPUTE = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import pair_skew as PS
bd = PS.Board(sys.argv[2])
want = json.loads(sys.argv[3])
org = bd.B.get("origin") or (0.0, 0.0)
orig = PS._coupled_spans
out = {}
for name, kind, f, P, N in PS.pairs_for("DroneChirp-TXR", bd):
    if name not in want:
        continue
    T = want[name]
    PS._coupled_spans = lambda a, b, w, o, gap_max=None, T=T: orig(a, b, w, o, T)
    try:
        hp, hn = bd.pair(P, N)
    except Exception as e:
        out[name] = dict(error=str(e)[:120]); continue
    up, sp = PS.uncoupled(hp, hn, org)
    un, sn = PS.uncoupled(hn, hp, org)
    out[name] = dict(p_uncoupled_mm=up, n_uncoupled_mm=un, p_stretch_mm=max([x["mm"] for x in sp] or [0.0]),
                     n_stretch_mm=max([x["mm"] for x in sn] or [0.0]), uncoupled_stretches=dict(p=sp, n=sn))
print(json.dumps(out))
"""


def uncoupled():
    """Rule 27 (the coordinator's ruling of 2026-12-09: "pair_skew's uncoupled column (row 30) is gated for the fast pairs
    only"; RC3_PLAN item 7; "What counts as coupled", the same evening).  sim/pair_skew.py's uncoupled column, read from
    its --out JSON as rule 23 reads it: each leg's longest stretch of copper not beside its partner.  Gated at UNC_LIMIT:
    the transceiver's lanes (UNC_LANES, their nets from gen/rc3_lanes.json) and pair_skew's clock pairs at UNC_CLOCK_HZ;
    a gated pair pair_skew could not follow fails (not measured).  Coupled is each pair's own designed gap + UNC_MARGIN
    (the lane table's pairs.GAP for a lane, else its class's diff-pair gap): pair_skew measures at its PAIR_GAP_MAX, so a
    gated pair whose own threshold differs is measured again by pair_skew's own code at that threshold (a python3
    subprocess: sim/ needs numpy).  Every other pair is reported at pair_skew's threshold.  Each failing pair is listed
    with its longest stretch's position and layers, for the EM boxes (a stretch inside one goes to S6)."""
    src = OPT.get("pair_skew")
    auto = os.path.join(ROOT, "build", "pair_skew.json")
    if not src and os.path.exists(auto):
        try:
            b = json.load(open(auto)).get("board")
        except ValueError:
            b = None
        if b and os.path.abspath(b) == BRD.path and os.path.getmtime(auto) >= os.path.getmtime(BRD.path):
            src = auto
    if not src:
        return R(None, "no pair_skew JSON for this board (python3 sim/pair_skew.py --board B --out J; then --pair-skew J)",
                 number=None, limit=UNC_LIMIT, items=[])
    d = json.load(open(src))
    rel_ = os.path.relpath(src, ROOT) if os.path.abspath(src).startswith(ROOT + os.sep) else src
    pairs = d.get("pairs") or []
    if not any("p_stretch_mm" in r for r in pairs):
        return R(None, "%s has no uncoupled column (sim/pair_skew.py from before 2026-12-09)" % rel_, number=None,
                 limit=UNC_LIMIT, items=[])
    lj = (os.path.join(os.environ["DRONECHIRP_FINISH_GEN"], "rc3_lanes.json") if os.environ.get("DRONECHIRP_FINISH_GEN") else os.path.join(ROOT, "gen", "rc3_lanes.json"))
    try:
        lanes = dict((l["name"], l["pair"]) for l in json.load(open(lj))["lanes"])
    except (OSError, ValueError, KeyError):
        return R(None, "no lane table (%s): the transceiver's lanes cannot be named" % os.path.relpath(lj, ROOT),
                 number=None, limit=UNC_LIMIT, items=[])
    missing = [n for n in UNC_LANES if n not in lanes]
    if missing:
        return R(None, "gen/rc3_lanes.json has no lane %s" % ", ".join(missing), number=None, limit=UNC_LIMIT, items=[])
    lane_p = dict((lanes[n][0], n) for n in UNC_LANES)
    lane_any = set(p[0] for p in lanes.values())             # every lane of the table is laid at pairs.GAP
    json_gap = _const(os.path.join(ROOT, "sim", "pair_skew.py"), "PAIR_GAP_MAX")
    lane_gap = _const((os.path.join(os.environ["DRONECHIRP_FINISH_GEN"], "pairs.py") if os.environ.get("DRONECHIRP_FINISH_GEN") else os.path.join(ROOT, "gen", "pairs.py")), "GAP")
    if json_gap is None or lane_gap is None:
        return R(None, "cannot read pair_skew.py's PAIR_GAP_MAX or gen/pairs.py's GAP", number=None, limit=UNC_LIMIT,
                 items=[])
    cgaps, ncls = _class_gaps()
    rows, seen = [], set()
    for r in pairs:
        if "through" in r or " + " in r["pair"]:
            continue                                  # a sum through a mux (pair_skew's THROUGH, named "A + B"): its parts
                                                      # are rows of their own
        lane = next((lane_p[n] for n in r.get("p_nets", []) if n in lane_p), None)
        if lane is None and "error" in r:             # a row not followed has no nets: its lane by the name's word
            lane = next((n for n in UNC_LANES if re.search(r"\b%s\b" % n, r["pair"])), None)
        clock = r.get("kind") == "clock" and abs((r.get("f_hz") or 0) - UNC_CLOCK_HZ) < 1.0
        gated = bool(lane) or clock
        why = ("lane %s" % lane) if lane else ("%.2f GHz clock" % (UNC_CLOCK_HZ / 1e9)) if clock else "reported"
        if lane:
            seen.add(lane)
        if "error" in r:
            rows.append(dict(pair=r["pair"], gated=gated, why=why, error=r["error"][:120], worst=None, fail=gated))
            continue
        pn = (r.get("p_nets") or [""])[0]
        if any(n in lane_any for n in r.get("p_nets", [])):
            gap, gsrc = lane_gap, "lane"
        else:
            c = ncls(pn)
            gap, gsrc = cgaps.get(c) if cgaps.get(c) is not None else cgaps.get("Default", 0.15), "class " + c
        gap = round(gap, 2)                           # (pairs.GAP is 0.151: "0.15, and 1 um so nm rounding never makes 0.1499")
        thr = round(gap + UNC_MARGIN, 4)
        r = dict(r, _gap=gap, _gsrc=gsrc, _thr=thr)
        rows.append(r)
    # the gated pairs whose own threshold is not pair_skew's: measured again at theirs
    out = list(rows)
    rows = []
    again = {}
    want = {}
    for r in out:
        if "_thr" not in r:
            rows.append(r)
            continue
        lane = next((lane_p[n] for n in r.get("p_nets", []) if n in lane_p), None)
        clock = r.get("kind") == "clock" and abs((r.get("f_hz") or 0) - UNC_CLOCK_HZ) < 1.0
        if (lane or clock) and abs(r["_thr"] - json_gap) > 1e-6:
            want[r["pair"]] = r["_thr"]
    if want:
        import subprocess
        env = dict((k, v) for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH"))
        pr = subprocess.run(["python3", "-c", _RECOMPUTE, os.path.join(ROOT, "sim"), BRD.path, json.dumps(want)],
                            capture_output=True, text=True, env=env, cwd=ROOT)
        try:
            again = json.loads(pr.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return R(None, "the re-measure at the pairs' own gaps failed: %s" % (pr.stderr.strip().splitlines() or ["?"])[-1][:150],
                     number=None, limit=UNC_LIMIT, items=[])
    for r in out:
        if "_thr" not in r:
            continue
        lane = next((lane_p[n] for n in r.get("p_nets", []) if n in lane_p), None)
        clock = r.get("kind") == "clock" and abs((r.get("f_hz") or 0) - UNC_CLOCK_HZ) < 1.0
        gated = bool(lane) or clock
        why = ("lane %s" % lane) if lane else ("%.2f GHz clock" % (UNC_CLOCK_HZ / 1e9)) if clock else "reported"
        meas = "pair_skew's JSON at %.2f mm" % json_gap
        if r["pair"] in again:
            if "error" in again[r["pair"]]:
                rows.append(dict(pair=r["pair"], gated=gated, why=why, error=again[r["pair"]]["error"], worst=None,
                                 fail=gated, gap=r["_gap"], gap_from=r["_gsrc"]))
                continue
            r = dict(r, **again[r["pair"]])
            meas = "measured again at %.3f mm" % r["_thr"]
        legs = []
        for leg in ("p", "n"):
            st = (r.get("uncoupled_stretches") or {}).get(leg) or []
            top = max(st, key=lambda x: x["mm"]) if st else None
            legs.append((leg.upper(), r.get("%s_stretch_mm" % leg, 0.0), r.get("%s_uncoupled_mm" % leg, 0.0), top))
        w = max(legs, key=lambda t: t[1])
        rows.append(dict(pair=r["pair"], gated=gated, why=why, worst=w[1], leg=w[0], total=round(legs[0][2] + legs[1][2], 2),
                         at=tuple(w[3]["at"]) if w[3] else None, layers=w[3]["layers"] if w[3] else [],
                         legs=dict((l, dict(longest=x, total=t)) for l, x, t, _ in legs), gap=r["_gap"], gap_from=r["_gsrc"],
                         coupled_within=(r["_thr"] if gated else json_gap), measured=meas,
                         fail=gated and w[1] > UNC_LIMIT + 1e-9))
    for n in UNC_LANES:                               # a lane pair_skew does not list at all
        if n not in seen:
            rows.append(dict(pair="%s (not in the JSON)" % n, gated=True, why="lane %s" % n,
                             error="no row in %s" % rel_, worst=None, fail=True))
    other = d.get("board") and os.path.abspath(d["board"]) != BRD.path
    g = [r for r in rows if r["gated"]]
    bad = [r for r in g if r["fail"]]
    rep = [r for r in rows if not r["gated"] and r["worst"] is not None]
    rep.sort(key=lambda r: -r["worst"])
    bad.sort(key=lambda r: -(r["worst"] or 99))
    fmt = lambda r: ("%s %s leg %.2f mm at %s (%s)" % (r["pair"], r["leg"], r["worst"], at(*r["at"]) if r["at"] else "-",
                                                     "/".join(r["layers"])) if r["worst"] is not None
                     else "%s not measured (%s)" % (r["pair"], r["error"]))
    return R(not bad and not other, "%d of %d gated pairs (the lanes %s, the %.2f GHz clocks) with a leg's longest "
             "uncoupled stretch over %.1f mm or not measured, against 0%s; worst: %s; reported, not gated: %d other pairs, "
             "longest %s; from %s%s" % (
                 len(bad), len(g), "/".join(UNC_LANES), UNC_CLOCK_HZ / 1e9, UNC_LIMIT,
                 "" if bad else " (largest %.2f mm, %s)" % max(((r["worst"] or 0.0), r["pair"]) for r in g) if g else "",
                 "; ".join(fmt(r) for r in bad[:3]) or "none", len(rep), fmt(rep[0]) if rep else "-", rel_,
                 ("; FAILS: the JSON measured %s, not this board" % d["board"]) if other else ""),
             number=len(bad), limit=0, items=rows, source=rel_, lines=["over: " + fmt(r) for r in bad[3:]])


# ---------------------------------------------------------------------------------------------------------------------
OPT = {}


def find_netlist(path, given=None):
    d = os.path.dirname(path)
    cands = [given] if given else [os.path.join(d, "checks", "netlist.net"), os.path.join(d, "..", "checks", "netlist.net"),
                                   os.path.join(ROOT, "hardware", "checks", "netlist.net")]
    nl = next((os.path.abspath(c) for c in cands if os.path.exists(c)), None)
    if nl is None:
        raise SystemExit("checks.py: no netlist (%s)" % ", ".join(cands))
    return nl


def rel(p):
    return os.path.relpath(p, ROOT) if p.startswith(ROOT + os.sep) else p


def run(path, nl, only=(), pair_skew=None, quiet=False):
    """Every rule (or `only`) on one board: the list of results.  Loads the board and netlist into the module's globals."""
    global BRD, PIN, CLS, COMP, RF, RF_SRC
    say = (lambda s: None) if quiet else print
    OPT["pair_skew"] = os.path.abspath(pair_skew) if pair_skew else None
    t0 = time.time()
    PIN, CLS, COMP = read_netlist(nl)
    BRD = Board(path, PIN)
    names = set(v[2]["net"] for v in BRD.vias) | set(s[4] for s in BRD.segs) | set(p.net for p in BRD.pads) | set(CLS)
    RF, RF_SRC = rf_nets(path, CLS, names)
    say("checks.py: %s (%d parts, %d copper pads, %d vias, %d track pieces); netlist %s" % (
        rel(path), len(BRD.fps), len(BRD.pads), len(BRD.vias), len(BRD.segs), rel(nl)))
    say("  board mm from the outline's corner at page (%g, %g); RF class: %d nets (%s); pads whose net differs from the "
        "netlist's: %d%s; netted pads not in the netlist: %d" % (
            BRD.cx, BRD.cy, len(RF), RF_SRC, len(BRD.mismatch),
            (" (" + ", ".join("%s board %s, netlist %s" % (a, short(b) or "none", short(c)) for a, b, c in BRD.mismatch[:3]) + ")")
            if BRD.mismatch else "", BRD.unlisted))
    out = []
    for name in RULES:
        if only and name not in only:
            continue
        t = time.time()
        r = globals()[name]()
        r["name"], r["seconds"] = name, round(time.time() - t, 2)
        r["better"] = "high" if name in HIGH_BETTER else "low"
        say("%-4s  %s: %s" % (r["status"], name, r["text"]))
        for line in r.get("lines", []):
            say("        " + line)
        out.append(r)
    say("checks.py: %d rules, %d FAIL, %d PASS, %d info; %.0f s" % (
        len(out), sum(r["status"] == "FAIL" for r in out), sum(r["status"] == "PASS" for r in out),
        sum(r["status"] == "info" for r in out), time.time() - t0))
    meta = dict(board=rel(path), netlist=rel(nl), corner=[BRD.cx, BRD.cy], rf_class=RF_SRC, net_mismatches=BRD.mismatch,
                fails=sum(r["status"] == "FAIL" for r in out))
    return meta, out


def better(r, a, b):
    """Which of two numbers of one rule is better: "A", "B", "same" or "n/a"."""
    if a is None or b is None:
        return "n/a"
    if abs(a - b) < 1e-9:
        return "same"
    return ("A" if a > b else "B") if r == "high" else ("A" if a < b else "B")


def fmt(r):
    if r is None:
        return "-"
    n = r.get("number")
    v = "-" if n is None else ("%g" % n if isinstance(n, int) or float(n).is_integer() else "%.2f" % n)
    return "%s %s" % (r["status"], v)


def compare(ra, rb, na, nb):
    """One line a rule: its number on A and on B, which is better; then the verdict (B beats A on every gate?)."""
    A, B = dict((r["name"], r) for r in ra), dict((r["name"], r) for r in rb)
    print("checks.py --compare:  A = %s   B = %s" % (na, nb))
    print("%-13s %-8s %-14s %-14s %s" % ("rule", "limit", "A", "B", "better"))
    tally, worse, bfail = collections.Counter(), [], []
    for name in RULES:
        if name not in A and name not in B:
            continue
        a, b = A.get(name), B.get(name)
        sense = (a or b)["better"]
        w = better(sense, a and a.get("number"), b and b.get("number"))
        if w == "same" and a and b and a["status"] != b["status"]:
            w = "B" if b["status"] == "PASS" else "A" if a["status"] == "PASS" else "same"
        gated = any(r and r["status"] != "info" for r in (a, b))
        if gated:
            tally[w] += 1
            if w == "A":
                worse.append(name)
            if b and b["status"] == "FAIL":
                bfail.append(name)
        lim = (a or b).get("limit")
        print("%-13s %-8s %-14s %-14s %s%s" % (name, "-" if lim is None else ("%g" % lim), fmt(a), fmt(b), w,
                                              "" if gated else " (info)"))
    ok = not worse and not bfail
    print("checks.py --compare: on the gated rules B is better on %d, A on %d, the same on %d, n/a on %d; B fails %d%s. "
          "B beats A on every gate: %s" % (tally["B"], tally["A"], tally["same"], tally["n/a"], len(bfail),
                                           (" (%s)" % ", ".join(bfail)) if bfail else "", "yes" if ok else
                                           "NO (worse: %s; failing: %s)" % (", ".join(worse) or "none", ", ".join(bfail) or "none")))
    return ok


def main():
    args = [a for a in sys.argv[1:] if a != "--inside"]
    opt = {}
    for k in ("--netlist", "--json", "--only", "--pair-skew"):
        if k in args:
            i = args.index(k)
            if i + 1 >= len(args):
                raise SystemExit("checks.py: %s needs a value" % k)
            opt[k] = args[i + 1]
            del args[i:i + 2]
    report = "--report" in args
    cmp_ = "--compare" in args
    args = [a for a in args if a not in ("--report", "--compare")]
    if len(args) > (2 if cmp_ else 1) or (cmp_ and len(args) != 2) or any(a.startswith("-") for a in args):
        raise SystemExit(__doc__.split("\n\n")[0] + "\n\nrules: " + ", ".join(RULES))
    paths = [os.path.abspath(a) for a in args] or [os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pcb")]
    for path in paths:
        if not os.path.exists(path):
            raise SystemExit("checks.py: no board %s" % path)
    only = [n for n in opt.get("--only", "").split(",") if n]
    for n in only:
        if n not in RULES:
            raise SystemExit("checks.py: no rule '%s' (rules: %s)" % (n, ", ".join(RULES)))
    nls = opt["--netlist"].split(",") if "--netlist" in opt else [None] * len(paths)
    pss = opt["--pair-skew"].split(",") if "--pair-skew" in opt else [None] * len(paths)
    if len(nls) != len(paths) or len(pss) != len(paths):
        raise SystemExit("checks.py: give --netlist and --pair-skew one value a board, joined by a comma")
    if not cmp_:
        meta, out = run(paths[0], find_netlist(paths[0], nls[0]), only, pss[0])
        if report:
            print("checks.py: --report: exit 0")
        if "--json" in opt:
            with open(opt["--json"], "w") as fh:
                json.dump(dict(meta, rules=out), fh, indent=1)
                fh.write("\n")
        return 0 if report or not meta["fails"] else 1
    res = []
    for path, nl, ps in zip(paths, nls, pss):
        res.append(run(path, find_netlist(path, nl), only, ps, quiet=True))
    ok = compare(res[0][1], res[1][1], res[0][0]["board"], res[1][0]["board"])
    if "--json" in opt:
        with open(opt["--json"], "w") as fh:
            json.dump(dict(A=dict(res[0][0], rules=res[0][1]), B=dict(res[1][0], rules=res[1][1]), b_beats_a=ok), fh, indent=1)
            fh.write("\n")
    return 0 if report or ok else 1


if __name__ == "__main__":
    sys.exit(main())
