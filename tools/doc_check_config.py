"""The pod's claims for tools/doc_check.py (forked; the checker is shared, PARITY item X1).  What the hand-written
documents quote, checked against build/budget.json (sim/budget.py), gen/outline.py, build/placement.json, gen/parts.py's
consignments, build/COST_ESTIMATE.md (mfg/cost_estimate.py) and, since 2026-11-25, the netlist (docs/INTERFACES.md's
S-line table: each row's SYZYGY pin and net).  Moved here from the pod's own doc_check.py on 2026-11-25."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "gen")]
from doc_check import num                          # noqa: E402
import net_check as NC                             # noqa: E402  (the netlist reader)


def J(name):
    return json.load(open(os.path.join(ROOT, "build", name)))


B = J("budget.json")
import outline as O                                # noqa: E402
import parts as PARTS_MOD                          # noqa: E402
import subprocess                                  # noqa: E402
# (the consistency audit, 2026-12-09) RC3's length, from gen/outline.py under RC3's switch (gen/rev.py): RC3 is the board to
# order; O.L above is RC2.1's (hardware/, build/placement.json)
L_RC3 = subprocess.check_output([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import outline; print('%%g' %% outline.L)"
                                 % os.path.join(ROOT, "gen")], env=dict(os.environ, DRONECHIRP_REV="rc3"), text=True).strip()
# (pod agent 24, 2026-12-18; docs/HANDOFF.md 3.8) RC2.1's length the same way, explicitly: the claims that name RC2.1
# (README's RC2.1 caption, docs/REVB.md's and docs/LAYOUT.md's rev B, docs/DETAILS.md's RC2.1 row) read it, so gen/rev.py's
# default flip to RC3 at the install (which moves O.L to RC3's) leaves them RC2.1's.  build/placement.json is RC2.1's.
L_RC21 = subprocess.check_output([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import outline; print('%%g' %% outline.L)"
                                  % os.path.join(ROOT, "gen")], env=dict(os.environ, DRONECHIRP_REV="rc21"), text=True).strip()

PLACED = len(J("placement.json")["place"])
POW, CLK, EYE, DET, CHAIN = B["power"], B["clocks"], B["eye"], B["detector"], B["chain"]
# (the consistency audit, 2026-12-09) budget.json's "power" is RC3's, the board to order: groups 2-4 on 5 V, group 1 on
# 3.3 V (sim/budget.py section 7); RC2.1's is "power_rc21"
HEAT_A = POW["heater_on_5v_a"]                     # the heater current on the 5 V pin



DK = {}                                            # Digi-Key number -> [stock, price] as gen/parts.py saw them
for _k, _p in {**PARTS_MOD.consigned(), **PARTS_MOD.fallback()}.items():
    _m = re.match(r"Digi-Key ([\d,]+) at \$([\d.]+)", _p["consign"]["seen"])
    if _p["consign"].get("digikey"):
        DK[_p["consign"]["digikey"]] = [_m.group(1), "%.2f" % float(_m.group(2))] if _m else ["?", "?"]

_COST = open(os.path.join(ROOT, "build", "COST_ESTIMATE.md"), encoding="utf-8").read()
_m = re.search(r"\| \*\*total\*\* \| \*\*\$(\d+)\*\* \| \*\*\$(\d+)\*\* \|", _COST)
COST_TOTAL = [_m.group(1), _m.group(2)] if _m else ["?", "?"]
# (2026-12-01) the order-size columns (mfg/cost_estimate.py COLUMNS 1, 2, 5, 20): the 5- and 20-board totals
_m = re.search(r"\| \*\*total\*\* \| \*\*\$(\d+)-(\d+)\*\* \| \*\*\$(\d+)-(\d+)\*\* \| \*\*\$(\d+)-(\d+)\*\* \| \*\*\$(\d+)-(\d+)\*\* \|", _COST)
COST_COLS = list(_m.groups()) if _m else ["?"] * 8

# (2026-12-01: the README is a first page now; what it carried, and so the claims on it, moved to docs/DETAILS.md)
# (2026-12-09) RC3's cover, regenerated for the 161.5 mm board (docs/images/rc3/mech/; mech/check_cover.txt is RC2.1's)
_m = re.search(r"the cover ([\d.]+) g in PETG", open(os.path.join(ROOT, "docs", "images", "rc3", "mech", "check_cover_rc3.txt"),
                                                    encoding="utf-8").read())
COVER_G = _m.group(1) if _m else "?"                # mech/check_cover.py's own total, foams included

# (2026-12-01, settled by S5) the transmit eye's window on the routed channel (sim/serdes_eye.py: build/serdes_eye.json) and
# the GNSS chain's gain as built (sim/gnss_chain.py: build/gnss_chain.json), so the documents cannot drift from them again
_SE = J(os.path.join("s4", "rc21", "serdes_eye.json"))["lanes"]        # S4's run on RC2.1's copper
_EYE = [v["margin_ps_vs_max"] for k in ("TX0 (to U201 D)", "TX1 (to U301 D)") for v in _SE[k].values()
        if isinstance(v, dict) and "margin_ps_vs_max" in v]
EYE_WORST, EYE_BEST = "%.0f" % min(_EYE), "%.0f" % max(_EYE)       # over both lanes, every driver case and pattern
GNSS_GAIN = "%g" % J("gnss_chain.json")["lane 0"]["gain_db"]
EYE_HALF = "%.0f" % (min(_EYE) / 2)                               # the window's margin each side of setup + hold
# (2026-12-01, S5's corrected run on RC2.1: sim/refclk_zdiff.py) the GTP's REFCLK over DS187's 350 mV, on the coupled
# sections as laid (86 ohm), at the LMK1D1204's minimum and typical output, over its two driver models
import math                                        # noqa: E402
_RC = J(os.path.join("s5", "refclk_zdiff_rc21.json"))["cases"]["coupled sections at 86 ohm diff"]
REFCLK_DB = ["%.1f" % (20 * math.log10(f(_RC[d][v]["vdiff_pp_worst_mV"] for d in ("back-matched 50 ohm", "current-mode 1 k")) / 350.0))
             for v in ("VOD 250 mV", "VOD 350 mV") for f in (min, max)]
# (2026-12-01) the set-point rule as docs/CAMPAIGN.md states it (Thermal agent T2; adopted by the coordinator)
# (2026-12-01, later) the coordinator's ruling: RC3 and the ECP5 at air + 55 C, RC2.1 at its own offset (+48 C by default)
_t = open(os.path.join(ROOT, "docs", "CAMPAIGN.md"), encoding="utf-8").read()
_m1 = re.search(r"\*\*the pod's RC3 and DroneChirp-ECP5:\*\* set point = flight air \+ (\d+) C, held between (\d+) and (\d+) C", _t)
_m2 = re.search(r"The offset is \+(\d+) C until", _t)
_m3 = re.search(r"above (\d+) C air:\*\* set point = flight air \+ (\d+) C, up to (\d+) C", _t)
RULE = ([_m2.group(1), _m1.group(1), _m1.group(2), _m1.group(3)] + list(_m3.groups()) if _m1 and _m2 and _m3
        else ["(docs/CAMPAIGN.md's rule not found)"] * 7)

DOCS = ["README.md", "docs/DETAILS.md", "docs/gnss_timing/FRONTEND.md", "PLAN.md", "docs/REVB.md", "docs/LAYOUT.md", "docs/INTERFACES.md",
        "docs/research/REVB_PARTS.md"]


def dk(m, num, stock_i, price_i):
    got = DK.get(m.group(num))
    return [None] * 3 if got is None else {num: m.group(num), stock_i: got[0], price_i: got[1]}


# (what, regular expression, documents (None: all of DOCS), the values its groups must read: a list, or a
# function of the match giving one)
CLAIMS = [
    ("the board's size (gen/outline.L)", r"\*\*80 x ([\d.]+) mm\*\*", ["docs/REVB.md", "docs/LAYOUT.md"], [L_RC21]),
    ("the board's size (RC3)", r"80 x ([\d.]+) mm overall in RC3", ["docs/DETAILS.md"], [L_RC3]),
    ("the README's size and parts (gen/outline.L, build/placement.json)", r"80 x ([\d.]+) mm, six layers, (\d+) parts",
     ["README.md"], [L_RC21, "%d" % PLACED]),
    ("the README's clock (budget clocks)", r"a GPS-disciplined ([\d.]+) GHz clock", ["README.md"], [num(CLK["f_vco_hz"] / 1e9)]),
    ("the README's power (budget power, RC3)", r"at most ([\d.]+) W: 5 V (\d\.\d\d) A with ([\d.]+) W of heater, 3\.3 V "
     r"(\d\.\d\d) A with ([\d.]+) W of heater", ["README.md"],
     ["%.1f" % POW["total_max_w"], "%.2f" % POW["from_5v_a"], "%g" % round(POW["heater_on_5v_w"] + 1e-6, 2), "%.2f" % POW["from_3v3_a"],
      "%g" % round(POW["heater_on_3v3_w"] + 1e-6, 2)]),
    ("the transmit eye's window as laid (build/serdes_eye.json)", r"a (\d+) ps window, worst case on both lanes, (\d+) ps at best",
     ["PLAN.md"], [EYE_WORST, EYE_BEST]),
    ("the GNSS chain's gain as built (build/gnss_chain.json)", r"from ([\d.]+) dB as built to", ["docs/gnss_timing/FRONTEND.md"],
     [GNSS_GAIN]),
    ("the README's transmit eye (build/s4/rc21/serdes_eye.json)", r"a (\d+) ps window, (\d+) ps each side of the flip-flop's",
     ["README.md"], [EYE_WORST, EYE_HALF]),
    ("the README's GNSS gain as built (build/gnss_chain.json)", r"([\d.]+) dB of gain as built", ["README.md"], [GNSS_GAIN]),
    ("the README's REFCLK margin (build/s5/refclk_zdiff_rc21.json)",
     r"([\d.]+)-([\d.]+) dB over the GTP's 350 mV at the buffer's minimum output, ([\d.]+)-([\d.]+) dB typical", ["README.md"],
     REFCLK_DB),
    ("the README's set-point rule (docs/CAMPAIGN.md)", r"RC2.1: flight air \+ (\d+) C until[^;]*; RC3: flight air \+ (\d+) C; "
     r"both held between (\d+) and (\d+) C; above (\d+) C air, flight air \+ (\d+) C, up to (\d+) C", ["README.md"], RULE),
    ("the README's cover mass (RC3's check_cover)", r"cover and foam ([\d.]+) g", ["README.md"], [COVER_G]),
    ("the README's cost (build/COST_ESTIMATE.md)", r"\$(\d),(\d\d\d)-(\d),(\d\d\d) at JLCPCB for five boards", ["README.md"],
     [COST_TOTAL[0][:-3], COST_TOTAL[0][-3:], COST_TOTAL[1][:-3], COST_TOTAL[1][-3:]]),
    ("the README's cost for five and twenty assembled (build/COST_ESTIMATE.md, by order size)",
     r"\$(\d+),(\d\d\d)-(\d+),(\d\d\d) for five assembled, \$(\d+),(\d\d\d)-(\d+),(\d\d\d) for twenty", ["README.md"],
     [x for v in COST_COLS[4:8] for x in (v[:-3], v[-3:])]),
    ("the parts placed (build/placement.json) and the size, RC2.1", r"RC2.1: (\d+) parts, 0 overlaps, 80 x ([\d.]+) mm", ["docs/DETAILS.md"],
     ["%d" % PLACED, L_RC21]),
    ("the clocks (budget clocks)", r"LMX2572: ([\d.]+) GHz to the flip-flops; ([\d.]+) MHz", ["docs/DETAILS.md"],
     [num(CLK["f_vco_hz"] / 1e9), num(CLK["f_refclk_hz"] / 1e6)]),
    ("the transceiver reference (budget clocks)", r"\| ([\d.]+) MHz LVDS", ["docs/INTERFACES.md"], [num(CLK["f_refclk_hz"] / 1e6)]),
    ("the reference's divider", r"transceiver reference \| ([\d.]+) MHz = (\d+) /", ["docs/INTERFACES.md"],
     [num(CLK["f_refclk_hz"] / 1e6), num(CLK["f_vco_hz"] / 1e6)]),
    ("the eye margin (budget eye)", r"Eye margin \| (\d+) ps each side of the flip-flop's (\d+) ps setup \+ hold", ["PLAN.md"],
     ["%.0f" % EYE["margin_each_side_ps"], "%.0f" % EYE["setup_hold_ps"]]),
    ("the power (budget power)", r"5 V (\d\.\d\d) A with (\d+(?:\.\d)?) W of heater \((\d\.\d\d) A without\), 3\.3 V (\d\.\d\d) A", ["PLAN.md"],
     ["%.2f" % POW["from_5v_a"], "%g" % round(POW["heater_on_5v_w"] + 1e-6, 2), "%.2f" % (POW["from_5v_a"] - HEAT_A), "%.2f" % POW["from_3v3_a"]]),
    ("the power totals (budget power)", r"5 V (\d\.\d\d) A plus up to (\d+(?:\.\d+)?) A of heater; 3\.3 V (\d\.\d\d) A", ["PLAN.md"],
     ["%.2f" % (POW["from_5v_a"] - HEAT_A), "%g" % HEAT_A, "%.2f" % POW["from_3v3_a"]]),
    ("the power in DETAILS.md (budget power, RC3)", r"5 V up to about (\d\.\d) A \(with up to ([\d.]+) W of heater\), 3\.3 V about (\d\.\d\d) A",
     ["docs/DETAILS.md"], ["%.1f" % POW["from_5v_a"], "%g" % round(POW["heater_on_5v_w"] + 1e-6, 2), "%.2f" % POW["from_3v3_a"]]),
    ("the zone's own parts (budget power)", r"the zone's own parts dissipate (\d\.\d) W", ["PLAN.md"], ["%.1f" % POW["zone_parts_w"]]),
    ("the detector tap (budget detector)", r"(\d+) ohm from the line into the detector's 50 ohm input: ([\d.]+) dB down, ([\d.]+) dB of loss",
     ["PLAN.md"], ["%.0f" % DET["r_tap_ohm"], "%.1f" % DET["coupling_db"], "%.1f" % DET["tap_insertion_loss_db"]]),
    ("the output pad (budget chain)", r"(\d+) dB pi pad, thin-film ([\d.]+) / ([\d.]+) ohm", ["PLAN.md"],
     ["%.0f" % CHAIN["pad_db"], "%.1f" % CHAIN["pad_shunt_ohm"], "%.1f" % CHAIN["pad_series_ohm"]]),
    ("the order's total now (build/COST_ESTIMATE.md)", r"Rev B's RC3 is now \*\*\$(\d+)-(\d+)\*\*", ["PLAN.md"], COST_TOTAL),
    ("a consigned part at Digi-Key (gen/parts.py consign=)", r"Digi-Key ([0-9A-Z+-]+-ND), ([\d,]+)(?: in stock)?, \$([\d.]+)",
     ["docs/research/REVB_PARTS.md"], lambda m: [m.group(1)] + DK[m.group(1)] if m.group(1) in DK else [None] * 3),
    #   (a Digi-Key number gen/parts.py does not consign, such as the shield cans fitted by hand, is not checked)
    ("a consigned part at Digi-Key", r"\*\*Digi-Key ([\d,]+) at \$([\d.]+)\*\* \([^)]*\), ([0-9A-Z+-]+-ND)",
     ["docs/research/REVB_PARTS.md"], lambda m: DK[m.group(3)] + [m.group(3)] if m.group(3) in DK else [None] * 3),
]


# ---- docs/INTERFACES.md's port table against the netlist (round seven moved a dozen S lines; RC3's rc3_9 moved 16) ------
# The table gives RC3's net on each J1 pin (the "Pod net" column: RC3 is the board to build) and, in its last column,
# RC2.1's (the released set, still in hardware/ until RC3's is installed there).  A run checks one board's column
# against that board's netlist, chosen plainly, never by which column happens to match:
#   DOC_CHECK_NETLIST=build/rc3/frozen_hw_rc3_N/checks/netlist.net   RC3's column against that netlist (N >= 9)
#   (no variable)                                                     HARDWARE_BOARD's column against hardware/
# DOC_CHECK_BOARD=RC3|RC2.1 overrides the column.  When RC3's set is installed into hardware/, set HARDWARE_BOARD to
# "RC3" (the RC2.1 column then stays as a record, unchecked).
HARDWARE_BOARD = "RC3"                     # (pod agent 24, 2026-12-18; docs/HANDOFF.md 3.8: RC3 installed)
_NL_ENV = os.environ.get("DOC_CHECK_NETLIST")
S_NETLIST = _NL_ENV or os.path.join("hardware", "checks", "netlist.net")
S_BOARD = os.environ.get("DOC_CHECK_BOARD") or ("RC3" if _NL_ENV else HARDWARE_BOARD)
if S_BOARD not in ("RC3", "RC2.1"):
    raise SystemExit("DOC_CHECK_BOARD must be RC3 or RC2.1, not %r" % S_BOARD)
NB = NC.Board(S_NETLIST if os.path.isabs(S_NETLIST) else os.path.join(ROOT, S_NETLIST))


# S lines the schematic leaves without a label (KiCad names the net after J1's pin), and the name the table gives them
UNLABELLED = {}                              # (S0 was, until it was labelled S_TX_EN on 2026-11-25)

# Opal Kelly's Brain-1 Port B balls, S line -> ball (docs/research/SYZYGY_TXR_FACTS.md section 2's table)
BALL = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\| S(\d+) \| ([A-Z]+\d+) \| IO_\w+_34 \|$", open(
    os.path.join(ROOT, "docs", "research", "SYZYGY_TXR_FACTS.md"), encoding="utf-8").read(), re.M)}
# a row '| pin | Sn | ball | `NET` | direction | use | `RC2.1 NET` |' (RC2.1's net last; the S17 row has no net)
S_ROW = re.compile(r"^\| (\d+) \| S(\d+) \| ([^|]*) \| `([A-Z0-9_]+)` \|.*\| `([A-Z0-9_]+)` \|$", re.M)


def s_rows(text):
    """[(pin, S index, ball, RC3 net, RC2.1 net)] from docs/INTERFACES.md's port table."""
    return [(m.group(1), int(m.group(2)), m.group(3).split()[0] if m.group(3).split() else "", m.group(4), m.group(5))
            for m in S_ROW.finditer(text["docs/INTERFACES.md"])]


def s_lines(text):
    """Each S row of the port table: its SYZYGY pin number and Brain-1 ball follow its S index, and J1's pin carries
    S_BOARD's net for it (its last path part) in S_NETLIST."""
    hits, bad = 0, []
    every = re.findall(r"^\| \d+ \| S\d+ \| [^|]* \| `[A-Z0-9_]+` \|", text["docs/INTERFACES.md"], re.M)
    if len(every) != len(s_rows(text)):
        bad.append("%d S rows with a net, %d of them with RC2.1's net as the last column" % (len(every), len(s_rows(text))))
    if len(BALL) != 18:
        bad.append("docs/research/SYZYGY_TXR_FACTS.md: %d of S0-S17's balls found" % len(BALL))
    for pin, s, ball, net3, net21 in s_rows(text):
        hits += 1
        net = net3 if S_BOARD == "RC3" else net21
        got = NC.short(NB.pin_net.get(("J1", pin), ""))
        if int(pin) != (14 if s == 0 else 15 + s):
            bad.append("S%d is pin %s in the table; the SYZYGY numbering puts it on %d" % (s, pin, 14 if s == 0 else 15 + s))
        if ball != BALL.get(s):
            bad.append("S%d's ball is %s in the table; the Brain-1's pin list says %s" % (s, ball, BALL.get(s)))
        if got != net and UNLABELLED.get(got) != net:
            bad.append("J1 pin %s (S%d): %s's column says %s, %s has %s" % (pin, s, S_BOARD, net, S_NETLIST, got or "nothing"))
    return hits, bad


def xdc_lines(text):
    """gateware/constraints/dctx_pins.xdc: each S-line port's ball is the one docs/INTERFACES.md's table gives its net
    (RC3's column: the gateware is built for RC3), and its comment names that row's S line and pin."""
    rows = {net3: (pin, s, ball) for pin, s, ball, net3, _ in s_rows(text)}
    hits, bad = 0, []
    xdc = open(os.path.join(ROOT, "gateware", "constraints", "dctx_pins.xdc"), encoding="utf-8").read()
    for m in re.finditer(r"^set_property PACKAGE_PIN (\w+) +\[get_ports (s_\w+)\] *;# S(\d+), +pin (\d+):", xdc, re.M):
        hits += 1
        ball, port, s, pin = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        want = rows.get(port.upper())
        if want is None:
            bad.append("dctx_pins.xdc: %s has no row in the table" % port)
        elif (pin, s, ball) != want:
            bad.append("dctx_pins.xdc: %s on %s (S%d, pin %s); the table puts %s on %s (S%d, pin %s)"
                       % (port, ball, s, pin, port.upper(), want[2], want[1], want[0]))
    return hits, bad


CHECKS = [("docs/INTERFACES.md's S lines against the netlist (%s's column)" % S_BOARD, s_lines),
          ("gateware/constraints/dctx_pins.xdc's S-line balls against docs/INTERFACES.md", xdc_lines)]


# ---- docs/CAMPAIGN.md (shared; Thermal agent T2, 2026-12-01): the firmware's set-point limits and status criteria
# (firmware/src/config.h), and this board's own set-point window (sim/thermal_window.py's run behind CAMPAIGN.md) ------
DOCS.append("docs/CAMPAIGN.md")
_CFG = {m.group(1): int(m.group(2)) for m in re.finditer(r"^#define (\w+) \(?(-?\d+)\)?", open(os.path.join(
    ROOT, "firmware", "src", "config.h"), encoding="utf-8").read(), re.M)}
_WIN = json.load(open(os.path.join(ROOT, "build", "thermal_t1", "window_rc21.json")))["ranges"]
_WIN3 = json.load(open(os.path.join(ROOT, "build", "thermal_t2", "window_podA.json")))["ranges"]
_c = lambda k: "%.2f" % (_CFG[k] / 100.0)
_w = lambda k: ["%.1f" % v for v in _WIN[k]]
CLAIMS += [
    ("CAMPAIGN: the set point's limits", r"a commanded set point between ([\d.]+) and ([\d.]+) C", ["docs/CAMPAIGN.md"],
     [_c("SETPOINT_MIN_C100"), _c("SETPOINT_MAX_C100")]),
    ("CAMPAIGN: the calibration's set-point tolerance", r"the firmware flags a\s+difference of more than ([\d.]+) C",
     ["docs/CAMPAIGN.md"], [_c("SETPOINT_CAL_TOL_C100")]),
    ("CAMPAIGN: ready to map, 10^-3", r"changed by less than (\d+) mW over the last (\d+) s", ["docs/CAMPAIGN.md"],
     [str(_CFG["HEATER_READY_MW"]), str(_CFG["HEATER_READY_S"])]),
    ("CAMPAIGN: ready to map, 3 x 10^-4", r"tighter criterion is (\d+) mW over the last (\d+) s", ["docs/CAMPAIGN.md"],
     [str(_CFG["HEATER_READY2_MW"]), str(_CFG["HEATER_READY2_S"])]),
    ("CAMPAIGN: a loop at its floor or limit", r"stayed under (\d+) mW, or over (\d+) % of\s+its group's limit, or the "
     r"heaters' total over (\d+) % of the cap, for (\d+) s", ["docs/CAMPAIGN.md"],
     [str(_CFG["HEATER_FLOOR_MW"]), str(_CFG["HEATER_LIMIT_PCT"]), str(_CFG["HEATER_LIMIT_PCT"]),
      str(_CFG["HEATER_LIMIT_HOLD_MS"] // 1000)]),
    ("CAMPAIGN: the over-temperature levels", r"stay at (\d+) C \(trip\) and (\d+) C \(clear\)", ["docs/CAMPAIGN.md"],
     [str(_CFG["HEATER_OVERTEMP_C100"] // 100), str(_CFG["HEATER_OVERTEMP_CLEAR_C100"] // 100)]),
    ("CAMPAIGN: the pod's flight band", r"\| Flight band(?: of \(set point - air\))?, pod RC2.1 \| ([\d.]+) to ([\d.]+) C \|",
     ["docs/CAMPAIGN.md"], _w("flight")),
    ("CAMPAIGN: the pod's calibration band", r"\| Calibration band, pod RC2.1 \| ([\d.]+) to ([\d.]+) C \|", ["docs/CAMPAIGN.md"],
     _w("lab")),    # RC3 (layout A, Thermal agent T2's window run)
    ("CAMPAIGN: the pod RC3's flight band", r"\| Flight band, pod RC3 \| ([\d.]+) to ([\d.]+) C \|", ["docs/CAMPAIGN.md"],
     ["%.1f" % v for v in _WIN3["flight"]]),
    ("CAMPAIGN: the pod RC3's calibration band", r"\| Calibration band, pod RC3 \| ([\d.]+) to ([\d.]+) C \|", ["docs/CAMPAIGN.md"],
     ["%.1f" % v for v in _WIN3["lab"]]),
]
