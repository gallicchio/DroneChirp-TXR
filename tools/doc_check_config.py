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

PLACED = len(J("placement.json")["place"])
POW, CLK, EYE, DET, CHAIN = B["power"], B["clocks"], B["eye"], B["detector"], B["chain"]
HEAT_A = POW["heater_max_w"] / 5.0                 # the heaters run from 5 V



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
_m = re.search(r"the cover ([\d.]+) g in PETG", open(os.path.join(ROOT, "mech", "check_cover.txt"), encoding="utf-8").read())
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
    ("the board's size (gen/outline.L)", r"\*\*80 x ([\d.]+) mm\*\*", ["docs/REVB.md", "docs/LAYOUT.md"], ["%g" % O.L]),
    ("the board's size", r"80 x ([\d.]+) mm overall", ["docs/DETAILS.md"], ["%g" % O.L]),
    ("the README's size and parts (gen/outline.L, build/placement.json)", r"80 x ([\d.]+) mm, six layers, (\d+) parts",
     ["README.md"], ["%g" % O.L, "%d" % PLACED]),
    ("the README's clock (budget clocks)", r"a GPS-disciplined ([\d.]+) GHz clock", ["README.md"], [num(CLK["f_vco_hz"] / 1e9)]),
    ("the README's power (budget power)", r"at most ([\d.]+) W: 5 V (\d\.\d\d) A with ([\d.]+) W of heater, 3\.3 V (\d\.\d\d) A",
     ["README.md"], ["%.1f" % POW["total_max_w"], "%.2f" % POW["from_5v_a"], "%g" % POW["heater_max_w"], "%.2f" % POW["from_3v3_a"]]),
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
    ("the README's cover mass (mech/check_cover.txt)", r"the cover and foam ([\d.]+) g", ["README.md"], [COVER_G]),
    ("the README's cost (build/COST_ESTIMATE.md)", r"\$(\d),(\d\d\d)-(\d),(\d\d\d) at JLCPCB for five boards", ["README.md"],
     [COST_TOTAL[0][:-3], COST_TOTAL[0][-3:], COST_TOTAL[1][:-3], COST_TOTAL[1][-3:]]),
    ("the README's cost for five and twenty assembled (build/COST_ESTIMATE.md, by order size)",
     r"\$(\d+),(\d\d\d)-(\d+),(\d\d\d) for five assembled, \$(\d+),(\d\d\d)-(\d+),(\d\d\d) for twenty", ["README.md"],
     [x for v in COST_COLS[4:8] for x in (v[:-3], v[-3:])]),
    ("the parts placed (build/placement.json) and the size", r"done: (\d+) parts, 0 overlaps, 80 x ([\d.]+) mm", ["docs/DETAILS.md"],
     ["%d" % PLACED, "%g" % O.L]),
    ("the clocks (budget clocks)", r"LMX2572: ([\d.]+) GHz to the flip-flops; ([\d.]+) MHz", ["docs/DETAILS.md"],
     [num(CLK["f_vco_hz"] / 1e9), num(CLK["f_refclk_hz"] / 1e6)]),
    ("the transceiver reference (budget clocks)", r"\| ([\d.]+) MHz LVDS", ["docs/INTERFACES.md"], [num(CLK["f_refclk_hz"] / 1e6)]),
    ("the reference's divider", r"transceiver reference \| ([\d.]+) MHz = (\d+) /", ["docs/INTERFACES.md"],
     [num(CLK["f_refclk_hz"] / 1e6), num(CLK["f_vco_hz"] / 1e6)]),
    ("the eye margin (budget eye)", r"Eye margin \| (\d+) ps each side of the flip-flop's (\d+) ps setup \+ hold", ["PLAN.md"],
     ["%.0f" % EYE["margin_each_side_ps"], "%.0f" % EYE["setup_hold_ps"]]),
    ("the power (budget power)", r"5 V (\d\.\d\d) A with (\d+(?:\.\d)?) W of heater \((\d\.\d\d) A without\), 3\.3 V (\d\.\d\d) A", ["PLAN.md"],
     ["%.2f" % POW["from_5v_a"], "%g" % POW["heater_max_w"], "%.2f" % (POW["from_5v_a"] - HEAT_A), "%.2f" % POW["from_3v3_a"]]),
    ("the power totals (budget power)", r"5 V (\d\.\d\d) A plus up to (\d+(?:\.\d+)?) A of heater; 3\.3 V (\d\.\d\d) A", ["PLAN.md"],
     ["%.2f" % (POW["from_5v_a"] - HEAT_A), "%g" % HEAT_A, "%.2f" % POW["from_3v3_a"]]),
    ("the power in DETAILS.md (budget power)", r"5 V up to about (\d\.\d) A \(with up to ([\d.]+) W of heater\), 3\.3 V about (\d\.\d\d) A",
     ["docs/DETAILS.md"], ["%.1f" % POW["from_5v_a"], "%g" % POW["heater_max_w"], "%.2f" % POW["from_3v3_a"]]),
    ("the zone's own parts (budget power)", r"the zone's own parts dissipate (\d\.\d) W", ["PLAN.md"], ["%.1f" % POW["zone_parts_w"]]),
    ("the detector tap (budget detector)", r"(\d+) ohm from the line into the detector's 50 ohm input: ([\d.]+) dB down, ([\d.]+) dB of loss",
     ["PLAN.md"], ["%.0f" % DET["r_tap_ohm"], "%.1f" % DET["coupling_db"], "%.1f" % DET["tap_insertion_loss_db"]]),
    ("the output pad (budget chain)", r"(\d+) dB pi pad, thin-film ([\d.]+) / ([\d.]+) ohm", ["PLAN.md"],
     ["%.0f" % CHAIN["pad_db"], "%.1f" % CHAIN["pad_shunt_ohm"], "%.1f" % CHAIN["pad_series_ohm"]]),
    ("the order's total now (build/COST_ESTIMATE.md)", r"Rev B's build is now \*\*\$(\d+)-(\d+)\*\*", ["PLAN.md"], COST_TOTAL),
    ("a consigned part at Digi-Key (gen/parts.py consign=)", r"Digi-Key ([0-9A-Z+-]+-ND), ([\d,]+)(?: in stock)?, \$([\d.]+)",
     ["docs/research/REVB_PARTS.md"], lambda m: [m.group(1)] + DK[m.group(1)] if m.group(1) in DK else [None] * 3),
    #   (a Digi-Key number gen/parts.py does not consign, such as the shield cans fitted by hand, is not checked)
    ("a consigned part at Digi-Key", r"\*\*Digi-Key ([\d,]+) at \$([\d.]+)\*\* \([^)]*\), ([0-9A-Z+-]+-ND)",
     ["docs/research/REVB_PARTS.md"], lambda m: DK[m.group(3)] + [m.group(3)] if m.group(3) in DK else [None] * 3),
]


# ---- docs/INTERFACES.md's port table against the netlist (round seven moved a dozen S lines) -------------------------
NB = NC.Board(os.path.join(ROOT, "hardware", "checks", "netlist.net"))


# S lines the schematic leaves without a label (KiCad names the net after J1's pin), and the name the table gives them
UNLABELLED = {}                              # (S0 was, until it was labelled S_TX_EN on 2026-11-25)


def s_lines(text):
    """Each row '| pin | Sn | ball | `NET` | ...' of the port table: J1's pin carries that net (its last path part)."""
    hits, bad = 0, []
    for m in re.finditer(r"^\| (\d+) \| S(\d+) \| [^|]* \| `([A-Z0-9_]+)` \|", text["docs/INTERFACES.md"], re.M):
        hits += 1
        pin, s, net = m.group(1), int(m.group(2)), m.group(3)
        got = NC.short(NB.pin_net.get(("J1", pin), ""))
        if int(pin) != (14 if s == 0 else 15 + s):
            bad.append("S%d is pin %s in the table; the SYZYGY numbering puts it on %d" % (s, pin, 14 if s == 0 else 15 + s))
        if got != net and UNLABELLED.get(got) != net:
            bad.append("J1 pin %s (S%d): the table says %s, the netlist %s" % (pin, s, net, got or "nothing"))
    return hits, bad


CHECKS = [("docs/INTERFACES.md's S lines against the netlist", s_lines)]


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
