#!/usr/bin/env python3
"""Draw the schematic: a root sheet that is the block diagram, and the sheets.

    python3 gen/schematic.py            writes hardware/DroneChirp-TXR.kicad_sch and the sheets: RC3's circuit, netlist
                                        revision NETLIST (then tools/fields_in_step.py --write)
    python3 gen/schematic.py --rc3 N    RC3's netlist revision N: a frozen set in build/rc3/frozen_hw_rc3_N/ (the
                                        sheets, a copy of the library and tables, checks/erc.json and checks/netlist.net);
                                        hardware/ is not touched.  The sheets' RC3 changes test sch_util.RC3.

The sheets meet on the root through hierarchical sheet pins.  The root is the block diagram (draw()): the control
sheet (connector, power, pMCU) on the left, the signal sheet in the middle with the band sheet under it, the GNSS
sheet on the right, the heater sheet below; facing pins stand at the same height, so every wire on the root is one
straight line.  Power nets are global flags.
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import kisch
from parts import LIB
import board_info as BI
import sch_util as U
import sch_signal
import sch_control
import sch_frames
import sch_heat
import sch_bands
import sch_gnss

HW = BI.HW
SHORT = {"signal": "signal", "control": "control", "heat": "heat", "bands": "filter bands", "gnss": "satellite receivers"}    # the title blocks' names
NETLIST = 11             # the netlist revision hardware/ holds (RC3 to RC3.2: build/rc3/frozen_hw_rc3_11), and the only one these
#                          sheets draw.  Older ones (RC2.1, rc3_1 to rc3_10) are drawn by gen/ as it stood at commit c9bd78d.

# what each sheet is for, in its box on the top sheet
SAY = {
    "ctl": ("KEEPS HOUSE", "The plug to the Brain-1, the power, and a small processor that sets clock, level, filter and heat and holds the transmitter "
            "silent until it is told.  It meters every rail, and brings the pulse per second, the autopilot's words and the weather."),
    "sig": ("MAKES IT EXACT", "One clean 3.75 GHz clock from the 125 MHz reference.  On its edge a flip-flop lets each bit go.  After the filter: stubs, "
            "level, jack."),
    "gn": ("LISTENS", "Two satellite antennas, sampled on the same clock: where the board was, and when.  In between, the way back for our own bits: the "
           "loopback, by which the FPGA finds the middle of the data eye."),
    "bands": ("SHAPES", "One of four filters a channel: only the telescope's band goes out."),
    "heat": ("HOLDS STILL", "The parts that time the bits stay at the temperature of their calibration."),
}


def rc3_arg():
    """The RC3 netlist revision asked for as a frozen set (--rc3 N, or DRONECHIRP_RC3=N); None: hardware/ itself."""
    if "--rc3" in sys.argv:
        return int(sys.argv[sys.argv.index("--rc3") + 1])
    n = os.environ.get("DRONECHIRP_RC3")
    return int(n) if n else None


def rc3_dir(n):
    """The frozen set's directory; DRONECHIRP_RC3_OUT builds it elsewhere (a scratch copy swapped in whole by
    tools/rc3/swap_dirs.py, so a tracked tree never sits half-built while launch.sh copies it)."""
    return os.environ.get("DRONECHIRP_RC3_OUT") or os.path.join(ROOT, "build", "rc3", "frozen_hw_rc3_%d" % n)


def company():
    return BI.AUTHORS


def sheet_pins(s):
    """The hierarchical labels a drawn sheet carries: [(name, shape)], each name once, in drawing order."""
    seen, out = set(), []
    for (x, y, name, kind) in s.labelpts:
        if kind == "hlabel" and name not in seen:
            seen.add(name)
            out.append(name)
    return out


SHEETS = [
    ("Signal: clock, retiming, output chains", "signal.kicad_sch", "A1", sch_signal.build),
    ("Control: connector, power, pMCU", "control.kicad_sch", "A1", sch_control.build),
    ("Heaters and sensors", "heat.kicad_sch", "A2", sch_heat.build),
    ("Bands: the four-band filter banks and their switches", "bands.kicad_sch", "A1", sch_bands.build),
    ("GNSS: front ends, samplers, RX muxes", "gnss.kicad_sch", "A1", sch_gnss.build),
]


# The top sheet's bundles: for each pair of sheets, the nets between them in the order they are drawn, in groups with a
# caption each.  A net the two sheets share that is not listed here is drawn in a last group ("other"), so a new net
# never drops off the block diagram; a listed net the sheets do not share is skipped.
BUNDLES = {
    ("ctl", "sig"): [
        ("the transceiver lanes from the Brain-1 (AC-coupled at the flip-flops)", ["TX0_P", "TX0_N", "TX1_P", "TX1_N"]),
        ("output enables: the FPGA's TX_EN and the pMCU's, ANDed at each flip-flop", ["TX_EN_3V3", "FF_EN_A", "FF_EN_B"]),
        ("SPI and the PLL's and attenuators' controls", ["SPI_SCK", "SPI_MOSI", "PLL_CSB", "PLL_CE", "PLL_SYNC",
                                                          "PLL_SYSREFREQ", "PLL_MUXOUT", "ATTA_LE", "ATTB_LE"]),
        ("reference: the squarer's filter, the buffer's select, the clocks back to the FPGA",
         ["REF_FILTA", "REFBUF_SEL", "REFCLK_P", "REFCLK_N", "P2C_CLK_P", "P2C_CLK_N"]),
        ("telemetry: the reference squared, Vtune, the four level monitors",
         ["S_REF_MON", "VTUNE_MON", "DET_REF", "DET_CLK", "DET_A", "DET_B"]),
        ("each flip-flop's thermometer and its supply, to the 16-bit converters",
         ["FF_NTC_A_P", "FF_NTC_A_N", "CML_SNS_A", "FF_NTC_B_P", "FF_NTC_B_N", "CML_SNS_B"])],
    ("ctl", "bands"): [("band select: two bits a channel", ["BAND_A_V1", "BAND_A_V2", "BAND_B_V1", "BAND_B_V2"])],
    ("ctl", "gn"): [
        ("the receive lanes, back to the Brain-1", ["RX0_P", "RX0_N", "RX1_P", "RX1_N"]),
        ("loopback / GNSS select; the LNAs' supply: enable, shunt", ["S_RX_SEL", "S_GNSS_EN", "ISNS_GNSS"]),
        ("the two ZED-F9Ps: PPS and I2C", ["S_PPS_F9P", "S_F9PA_SDA", "S_F9PA_SCL", "S_PPS_F9PB", "S_F9PB_SDA", "S_F9PB_SCL"])],
    ("ctl", "heat"): [
        ("heater set points (PWM) out, heater currents back",
         ["HEAT1_SET", "HEAT1_I", "HEAT2_SET", "HEAT2_I", "HEAT3_SET", "HEAT3_I", "HEAT4_SET", "HEAT4_I"]),
        ("the sensors' I2C bus; the thermostat's word; the heaters' arm line",
         ["SNS_SDA", "SNS_SCL", "THERM_N", "HEAT_ARM"])],
    ("sig", "gn"): [
        ("the samplers' clocks: the fanout's spare outputs", ["CLK_S0_P", "CLK_S0_N", "CLK_S1_P", "CLK_S1_N"]),
        ("injection: each flip-flop's outputs through 330 ohm", ["INJ0_P", "INJ0_N", "INJ1_P", "INJ1_N"]),
        ("the loopback taps", ["LOOP0_T_P", "LOOP0_T_N", "LOOP1_T_P", "LOOP1_T_N"])],
    ("sig", "bands"): [("", ["BANK_A_IN", "BANK_A_OUT", "BANK_B_IN", "BANK_B_OUT"])],
}
ROOT_NAMED = ("sig", "gn"), ("ctl", "gn")       # the bundles whose nets the ROOT names (a label on each wire): they were
#   joined by root labels before the redraw, so their netlist names are "/RX0_P", not "/Control.../RX0_P".  A net keeps
#   the name it had: docs/SCHEMATIC_STYLE.md section 1.


RC3_CAPTIONS = {"reference: the squarer's filter, the buffer's select, the clocks back to the FPGA":
                "reference: the (unfitted) squarer's filter, the buffer's select, the FPGA's clocks",
                "telemetry: the reference squared, Vtune, the four level monitors":
                "telemetry: the reference, Vtune, the four level monitors"}


def rows(pair, common):
    """A bundle as rows, top to bottom: ("caption", text) then ("net", name) for each net of each group."""
    out, seen = [], set()
    for cap, names in BUNDLES.get(pair, []):
        if U.RC3 >= 6:       # (the consistency audit, 2026-12-09, text only: no squarer from RC3 revision 6)
            cap = RC3_CAPTIONS.get(cap, cap)
        names = [n for n in names if n in common]
        if names:
            out.append(("caption", cap))
            out += [("net", n) for n in names]
            seen |= set(names)
    rest = [n for n in common if n not in seen]
    if rest:
        out.append(("caption", "other"))
        out += [("net", n) for n in rest]
    return out


def draw():
    """Draw the sheets, then the root as a block diagram in signal-flow order: the control sheet (the connector to the
    Brain-1, power, the pMCU) on the left, the signal sheet in the middle with the band sheet under it, the GNSS sheet
    on the right, the heater sheet at the bottom.  Every net that crosses sheets is one straight wire between facing
    pins; the receive lanes return from the GNSS sheet to the connector along the rows under the band sheet."""
    kisch.SYMS.load_library(os.path.join(LIBSRC or os.path.join(HW, "lib"), LIB + ".kicad_sym"), LIB)
    rc3 = ["Netlist revision %d, a frozen set" % U.RC3] if rc3_arg() else []
    root = kisch.Sch(BI.NAME, BI.NAME + ".kicad_sch", paper="A2", title=BI.TITLE, rev=BI.REV, date=BI.DATE,
                     company=company(), comments=["Made by gen/schematic.py from gen/parts.py and the sim/ scripts", BI.LICENCE, "https://" + BI.URL] + rc3)
    root.text(20.32, 21.59, "%s: %s" % (BI.TITLE, BI.TAGLINE), size=3.0, bold=True)
    sheets = []
    for i, (name, fn, paper, build) in enumerate(SHEETS):
        s = kisch.Sch(BI.NAME, fn, paper=paper, title="%s: %s" % (BI.TITLE, SHORT[fn[:-10]]), rev=BI.REV, date=BI.DATE,
                      company=company(), comments=["Made by gen/%s.py" % build.__module__, BI.LICENCE, "https://" + BI.URL] + rc3,
                      root=root.uuid, sheet_box_uuid=kisch.uuid_for(BI.NAME, "sheetbox", fn))
        build(s)
        for line in U.flush_notes(s):
            print(line)
        sheets.append(s)
    S = dict(zip(("sig", "ctl", "heat", "bands", "gn"), sheets))
    P = {k: sheet_pins(s) for k, s in S.items()}
    every = set().union(*P.values())
    orphans = sorted(n for n in every if sum(n in p for p in P.values()) != 2)
    if orphans:
        raise SystemExit("hierarchical labels not on exactly two sheets: %s" % orphans)
    shp = lambda k, n: S[k].hshapes.get(n, "bidirectional")
    R = {pair: rows(pair, [n for n in P[pair[0]] if n in P[pair[1]]]) for pair in BUNDLES}
    drawn = set(n for r in R.values() for kind, n in r if kind == "net")
    assert drawn == every, "nets between sheets the top sheet does not draw: %s" % sorted(every - drawn)
    PITCH = 2.54
    top = 58.42
    xc, wc = 40.64, 66.04                               # control
    xs, ws = 248.92, 71.12                              # signal; the band and heater sheets stand under it
    xg, wg = 467.36, 66.04                              # GNSS
    n_cs, n_sg = len(R[("ctl", "sig")]), len(R[("sig", "gn")])
    bank = [n for kind, n in R[("sig", "bands")] if kind == "net"]
    h_sig = PITCH * (max(n_cs, n_sg + len(bank) + 2) + 2)
    yb = top + h_sig + 20.32                            # bands
    h_bands = PITCH * (max(len(R[("ctl", "bands")]), len(bank)) + 2) + 5.08
    yg = yb + h_bands + 12.7                            # the control-GNSS rows, under the band sheet
    n_cg = len(R[("ctl", "gn")])
    yh = yg + PITCH * (n_cg + 1) + 15.24                # heat
    n_ch = len(R[("ctl", "heat")])
    h_heat = PITCH * (n_ch + 2)
    h_ctl = yh + h_heat - top + PITCH
    h_gn = yg + PITCH * (n_cg + 2) - top

    def ys(pair, y0):
        """{net: y} and [(caption, y)] for a bundle whose first row is one pitch below y0."""
        at, caps = {}, []
        for k, (kind, v) in enumerate(R[pair]):
            y = y0 + PITCH * (k + 1)
            if kind == "net":
                at[v] = y
            else:
                caps.append((v, y))
        return at, caps
    y_cs, c_cs = ys(("ctl", "sig"), top)
    y_sg, c_sg = ys(("sig", "gn"), top)
    y_cb, c_cb = ys(("ctl", "bands"), yb + 2.54)
    y_cg, c_cg = ys(("ctl", "gn"), yg)
    y_ch, c_ch = ys(("ctl", "heat"), yh)
    # the bank's nets leave the signal sheet at the bottom of its right side and enter the band sheet's right side in
    # the reverse order, so their four wires nest (the first out is the outermost) and none crosses another
    ys_bank = {n: top + h_sig - PITCH * (len(bank) - k) for k, n in enumerate(bank)}
    yb_bank = {n: yb + PITCH * (len(bank) - k) for k, n in enumerate(bank)}
    pin = lambda k, n, side, off: (n, shp(k, n), side, off)
    root.sheet(xc, top, wc, h_ctl, SHEETS[1][0], SHEETS[1][1], 3,
               pins=[pin("ctl", n, "r", y - top) for d in (y_cs, y_cb, y_cg, y_ch) for n, y in d.items()])
    root.sheet(xs, top, ws, h_sig, SHEETS[0][0], SHEETS[0][1], 2,
               pins=[pin("sig", n, "l", y - top) for n, y in y_cs.items()] +
                    [pin("sig", n, "r", y - top) for n, y in y_sg.items()] +
                    [pin("sig", n, "r", ys_bank[n] - top) for n in bank])
    root.sheet(xs, yb, ws, h_bands, SHEETS[3][0], SHEETS[3][1], 5,
               pins=[pin("bands", n, "r", yb_bank[n] - yb) for n in bank] +
                    [pin("bands", n, "l", y - yb) for n, y in y_cb.items()])
    root.sheet(xg, top, wg, h_gn, SHEETS[4][0], SHEETS[4][1], 6,
               pins=[pin("gn", n, "l", y - top) for d in (y_sg, y_cg) for n, y in d.items()])
    root.sheet(xs, yh, ws, h_heat, SHEETS[2][0], SHEETS[2][1], 4,
               pins=[pin("heat", n, "l", y - yh) for n, y in y_ch.items()])
    # the wires: every one straight
    for d, x0, x1, pair in ((y_cs, xc + wc, xs, ("ctl", "sig")), (y_cb, xc + wc, xs, ("ctl", "bands")),
                            (y_cg, xc + wc, xg, ("ctl", "gn")), (y_ch, xc + wc, xs, ("ctl", "heat")),
                            (y_sg, xs + ws, xg, ("sig", "gn"))):
        for n, y in d.items():
            root.wire(x0, y, x1, y)
            if pair in ROOT_NAMED:
                root.label(x0 + 5.08, y, n, size=1.0)
    for k, n in enumerate(bank):
        xcol = xs + ws + 7.62 + PITCH * (len(bank) - k)
        root.wires((xs + ws, ys_bank[n]), (xcol, ys_bank[n]), (xcol, yb_bank[n]), (xs + ws, yb_bank[n]))
    root.text(xs + ws + 22.86, (top + h_sig + yb) / 2 + 0.6, "to each channel's filter bank and back", size=1.27)
    # each bundle's caption on the free row above it
    for caps, x in ((c_cs, xc + wc + 30.48), (c_cb, xc + wc + 30.48), (c_cg, xc + wc + 30.48), (c_ch, xc + wc + 30.48),
                    (c_sg, xs + ws + 30.48)):
        for text, y in caps:
            if text:
                root.text(x, y + 0.6, text, size=1.27)
    # what each sheet holds, beside its box
    T = lambda x, y, lines: [root.text(x, y + 2.54 * k, ln, size=1.27) for k, ln in enumerate(lines)]
    T(xc, top - 12.7, ["The SYZYGY connector to the Brain-1, the 5 V and 3.3 V entry,",
                       "three low-noise regulators, the pMCU, the rail and",
                       "environment sensors, PPS IN, TRIG OUT, the TELEM port"])
    T(xs, top - 12.7, ["REF IN and the PLL, the clock fanout, and the two" if U.RC3 >= 6 else
                       "REF IN, the squarer and the PLL, the clock fanout, and the two",
                       "channels: flip-flop, balun, (the bank), stubs, detector,",
                       "attenuator, pad, OUT A and OUT B"])
    T(xg, top - 12.7, ["Two GNSS L1 front ends, their samplers on the",
                       "transmit clock, the RX muxes (loopback or GNSS),",
                       "the LNAs' 2.8 V, the two ZED-F9P connectors"])
    T(xs + ws + 27.94, yb + 26.67, ["Each channel's four filter rows A-D between two PE42540 switches"])
    T(xs + ws + 7.62, yh + 7.62, ["The heated zone: four linear heater loops,",
                                  "four TMP117 (the interlock), four TMP1075"])
    root.text(20.32, 30.48, "The block diagram.  Each box is a sheet; every signal that crosses between sheets is drawn here as a "
              "wire.  The signal runs left to right: connector, flip-flops, filter bank, jacks.", size=1.5)
    root.text(20.32, 34.29, "The receive lanes return from the GNSS sheet to the connector.  Supply rails "
              "(+5V, +3V3, +3V3_PLL, +3V3_RF, +2V5_CML, +2V8_GNSS, VIO) are power symbols on every sheet.", size=1.5)
    # what each sheet is for, inside its box where no pin's name stands; and how to read the drawings, along the foot
    U.S = root
    F = sch_frames
    F.why(xc + 3.81, top + 7.62, 33.02, *SAY["ctl"], size=1.7)
    F.why(xs + 27.94, y_sg[max(y_sg, key=y_sg.get)] + 6.35, ws - 31.75, *SAY["sig"], size=1.6)
    F.why(xg + 26.67, top + 7.62, wg - 30.48, *SAY["gn"], size=1.6)
    F.why(xs + ws + 27.94, yb + 5.08, 88.9, *SAY["bands"], size=1.7)
    F.why(xs + 27.94, yh + 7.62, ws - 31.75, *SAY["heat"], size=1.6)
    yf = kisch.snap(top + h_ctl + 6.35)
    h1 = F.whys(20.32, yf, 551.18, [
        ("why", "WHAT THE BOARD DOES",
         "A drone carries it through a telescope's beam.  It sends a pattern whose every line is known, and it knows when each bit left.  What the "
         "telescope receives, divided by what was sent, is the telescope itself."),
        ("why", "FOLLOW ONE BIT",
         "Control: it comes from the Brain-1's FPGA on TX0.  Signal: a flip-flop lets it go on the clock's edge.  Bands: a filter turns bits into a "
         "smooth wave.  Signal again: stubs, level, output jack."),
        ("why", "ONE CLOCK FOR ALL",
         "125 MHz comes in on the signal sheet and is made 3.75 GHz there.  What is sent and what the satellites say are both timed by it, so their "
         "differences are times."),
        ("part", "HOW IT IS DRAWN",
         "A dashed frame is one section; the line after its name is the signal's way through it.  A name in an arrow's outline leaves for another "
         "sheet.  A red cross: the part is not fitted.  The boxes say what a circuit is for; what has no code yet stands in README.md.  "
         "gen/schematic.py makes the drawings."),
    ], size=1.7)
    F.whys(20.32, yf + h1 + 3.81, 430.53, [
        ("why", "BLUE: WHY", "The reason a section is there, or is made this way."),
        ("part", "YELLOW: THE PART, THE CHOICE", "What was chosen, its values, what it can do."),
        ("level", "GREEN: A LEVEL", "What you should measure, or what was simulated."),
        ("warn", "PINK: TAKE CARE", "What has gone wrong before, or could."),
    ], size=1.7)
    return root, sheets


LIBSRC = None                                           # the library the sheets are drawn from: hardware/lib, or RC3's


def rc3_lib(out):
    """RC3 revision 2 on: build the library into the set (out/lib) from PARTS with RC3's parts added
    (parts.use_rc3), by gen/library.py's own steps, so hardware/lib is never written.  For every part RC2.1 has, the
    result is hardware/lib's: rc3_set() compares the two and stops on any difference but an added file."""
    import shutil, filecmp, kienv, library
    lib = os.path.join(out, "lib")
    shutil.rmtree(lib, ignore_errors=True)
    library.LIBDIR, library.PRETTY = lib, os.path.join(lib, LIB + ".pretty")
    library.SHAPES = os.path.join(lib, LIB + ".3dshapes")
    share = kienv.share()
    library.build_symbols(share)
    models = {}
    library.build_footprints(share, models)
    library.copy_models(share, models)
    kienv.run_cli(["fp", "upgrade", "--force", library.PRETTY])
    library.fixed_uuids(library.PRETTY)
    hw = os.path.join(HW, "lib")
    if os.path.exists(os.path.join(hw, "README.md")):
        shutil.copy2(os.path.join(hw, "README.md"), os.path.join(lib, "README.md"))
    changed, added = [], []
    for d, _, files in os.walk(lib):
        for f in files:
            new = os.path.join(d, f)
            old = os.path.join(hw, os.path.relpath(new, lib))
            if not os.path.exists(old):
                added.append(os.path.relpath(new, lib))
            elif f != LIB + ".kicad_sym" and not filecmp.cmp(old, new, shallow=False):
                changed.append(os.path.relpath(new, lib))
    gone = [os.path.relpath(os.path.join(d, f), hw) for d, _, fs in os.walk(hw) for f in fs
            if not os.path.exists(os.path.join(lib, os.path.relpath(os.path.join(d, f), hw)))]
    print("RC3 library: %d files added to hardware/lib's (%s); %d changed, %d missing"
          % (len(added), ", ".join(sorted(added)) or "none", len(changed), len(gone)))
    # (pod agent 24, revision 10) RC3's own library changes, each adopted for a frozen set: the B8666's land
    # (its margins in frozen_hw_rc3_9m, RF360's own land since 2026-12-24, gen/footprints.b8666), carried into every revision from 10 on
    rc3_changed = {"DroneChirp.pretty/RF360_SMD1713-10P_1.7x1.3mm.kicad_mod": 10}
    for f in [c for c in changed if U.RC3 >= rc3_changed.get(c, 10 ** 6)]:
        print("RC3 library: %s changed, as adopted for RC3 (revision %d on)" % (f, rc3_changed[f]))
        changed.remove(f)
    if changed or gone:
        raise SystemExit("RC3 library differs from hardware/lib beyond additions: changed %s, missing %s" % (changed, gone))
    return lib


def rc3_set(out):
    """Make `out` a KiCad project of its own beside the sheets just written: a copy of the library and its tables and
    of the project file, so the set does not move when hardware/ does; then ERC and the netlist, as tools/sch_check.py
    does for hardware/.  Returns the number of ERC items."""
    import json, shutil, kienv
    for f in ("sym-lib-table", "fp-lib-table", BI.NAME + ".kicad_pro"):
        shutil.copy2(os.path.join(HW, f), os.path.join(out, f))
    if U.RC3 < 2:                                        # revision 1: hardware/lib as it is (2 on: rc3_lib built it)
        shutil.rmtree(os.path.join(out, "lib"), ignore_errors=True)
        shutil.copytree(os.path.join(HW, "lib"), os.path.join(out, "lib"))
    sch, checks = os.path.join(out, BI.NAME + ".kicad_sch"), os.path.join(out, "checks")
    kienv.run_cli(["sch", "upgrade", "--force", sch])
    erc = os.path.join(checks, "erc.json")
    kienv.run_cli(["sch", "erc", "--format", "json", "--severity-all", "--units", "mm", "-o", erc, sch], ok=(0, 5))
    net = os.path.join(checks, "netlist.net")
    kienv.run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, sch])
    t = open(net).read()
    open(net, "w").write(re.sub(r'\(source "(/[^"]*)"\)', lambda m: '(source "%s")' % os.path.relpath(m.group(1), checks), t))
    items = [v for sh in json.load(open(erc)).get("sheets", []) for v in sh.get("violations", [])]
    for v in items[:40]:
        print("   ERC %s %s: %s" % (v.get("severity"), v.get("type"), v.get("description")))
    print("RC3 netlist revision %d: %d ERC items; netlist -> %s" % (U.RC3, len(items), os.path.relpath(net, ROOT)))
    return len(items)


def main():
    global HW, LIBSRC
    asked = rc3_arg()
    if asked not in (None, NETLIST):
        raise SystemExit("these sheets draw netlist revision %d; revision %d: gen/ at commit c9bd78d" % (NETLIST, asked))
    U.RC3 = NETLIST if asked is None else asked
    lib_hw = HW                                          # the library is hardware/'s, or (RC3 revision 2 on) the set's own
    if U.RC3 >= 2:
        import parts, symbols, footprints
        parts.use_rc3(U.RC3)
        symbols.use_rc3(U.RC3)
        footprints.use_rc3(U.RC3)
    if asked is not None and U.RC3 >= 2:
        out = rc3_dir(U.RC3)
        os.makedirs(out, exist_ok=True)
        LIBSRC = rc3_lib(out)
    root, sheets = draw()
    import json
    if asked:
        HW = rc3_dir(U.RC3)
    os.makedirs(os.path.join(HW, "checks"), exist_ok=True)
    json.dump(dict(sorted(U.ROLES.items())), open(os.path.join(HW, "checks", "roles.json"), "w"), indent=1)
    bad = 0
    for s in [root] + sheets:
        touches, nets, over = s.touches(), s.nets(), s.overlaps()
        over += U.wire_faults(s)                     # a wire through a symbol or through text fails
        over += sch_frames.faults(s)                 # nothing may stand across a section's frame
        if s is not root:                            # (the top sheet's wires end on its boxes' pins, which these do not know)
            over += sch_frames.loose(s)              # no wire may end on nothing
        named = U.joined_by_name(s)
        n_lab = sum(1 for l in s.labelpts if l[3] == "label")
        n_wire = len(s._segs)
        out = s.save(HW, is_root=(s is root))
        print("%-28s %3d accidental touches, %3d net problems, %3d overlaps; %3d labels, %3d wires, %3d nets joined by name"
              % (os.path.relpath(out, ROOT), len(touches), len(nets), len(over), n_lab, n_wire, len(named)))
        if named and "--named" in sys.argv:
            print("     joined by name: " + ", ".join("%s (%d)" % kv for kv in sorted(named.items())))
        for m in (touches + nets + over)[:80]:
            g = re.search(r"wire \(([-\d.]+),([-\d.]+)\)-\(([-\d.]+),([-\d.]+)\)", m)
            origin = ""
            if g:
                key = tuple(round(float(v), 1) for v in g.groups())
                for k, v in U.WIRE_ORIGIN.items():
                    if all(abs(a - b) < 0.11 for a, b in zip(k, key)):
                        origin = "   <- " + v
                        break
            print("    ", m + origin)
        bad += len(touches) + len(nets) + len(over)
    if asked:
        out, HW = HW, lib_hw
        bad += rc3_set(out)
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        rc = main()
    except SystemExit:
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        rc = 2
    sys.exit(rc)
