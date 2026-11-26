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

DOCS = ["README.md", "PLAN.md", "docs/REVB.md", "docs/LAYOUT.md", "docs/INTERFACES.md", "docs/research/REVB_PARTS.md"]


def dk(m, num, stock_i, price_i):
    got = DK.get(m.group(num))
    return [None] * 3 if got is None else {num: m.group(num), stock_i: got[0], price_i: got[1]}


# (what, regular expression, documents (None: all of DOCS), the values its groups must read: a list, or a
# function of the match giving one)
CLAIMS = [
    ("the board's size (gen/outline.L)", r"\*\*80 x ([\d.]+) mm\*\*", ["docs/REVB.md", "docs/LAYOUT.md"], ["%g" % O.L]),
    ("the board's size", r"80 x ([\d.]+) mm overall", ["README.md"], ["%g" % O.L]),
    ("the parts placed (build/placement.json) and the size", r"done: (\d+) parts, 0 overlaps, 80 x ([\d.]+) mm", ["README.md"],
     ["%d" % PLACED, "%g" % O.L]),
    ("the clocks (budget clocks)", r"LMX2572: ([\d.]+) GHz to the flip-flops; ([\d.]+) MHz", ["README.md"],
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
    ("the power in the README (budget power)", r"5 V up to about (\d\.\d) A \(with up to ([\d.]+) W of heater\), 3\.3 V about (\d\.\d\d) A",
     ["README.md"], ["%.1f" % POW["from_5v_a"], "%g" % POW["heater_max_w"], "%.2f" % POW["from_3v3_a"]]),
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
