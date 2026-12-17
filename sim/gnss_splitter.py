#!/usr/bin/env python3
"""gnss_splitter.py - RC3 netlist revision 10's on-board GNSS splitter, one lane, as a circuit (pod agent 24, 2026-12-11).

Each lane (docs/EXTENSIONS.md 1; docs/review/DECISIONS.md, 2026-12-11):

    ANT jack (J701) -> ESD (D701) -> antenna node --[bias choke to the diode-OR's cathode]
        -> a two-section lumped Wilkinson (TOPO "w2"; VALUES): Cc shunt at the common port; in each arm L1, a Cm shunt
           at the middle node, L2, a Co shunt at the output; R1 across the middle nodes, R2 across the outputs
        output 1 -> the pod's existing chain: C701 (33 pF), SAW0 (FL701) ...
        output 2 -> DC block (33 pF) -> UBLOX node --[choke to the diode-OR's anode 1] -> ESD -> UBLOX jack
The one-section Wilkinson ("w1": 8.2 nH, 3.3 / 1.6 pF, 100 ohm) and the stocked chip splitters (Mini-Circuits GP2S+,
GP2S1+, NP2G+: "s3p:FILE") were judged too and fail the 4.0 dB loss bar against the SAW's out-of-band reflection
(ALTERNATIVES below); two sections give the isolation (28 dB and more) that keeps the reflection's ripple small.

The UBLOX path carries 1160-1615 MHz as one band (the owner, Prompt 93): L5/E5a/B2a, E5b/B2I/G3, L2/G2, E6/B3, the L-band
correction services and L1/E1/B1/G1.  The pod's port is SAW0's input: matched in 1559-1610 MHz, a near-total reflection
outside it.  With no S-parameters for the SAFFB1G56AC0F0A (docs/TO_FETCH.md), the SAW is a load of |Gamma| from its data
sheet's VSWR in band (1.2 typical, 1.8 maximum) and |Gamma| = 1 outside, every phase swept: each figure below is the worst
over the SAW's phase.

Models: Murata's own S-parameters for every L and C (datasheets/em_models, fetched from Murata's PIM API, series-mode
files, de-embedded to the part); the GNSS SMA launch of sim/gnss_chain.py (openEMS, with the launch voids) at both jacks;
the 50 ohm CPWG of sim/filters_bank.py for the copper; the ESD part as esd_y below (revision 10's ESD103-B1-02EL at
both jacks: 0.13 pF + 0.3 nH, its data sheet; gnss_chain.esd_y, a parity file, keeps the PESD0402V05's 0.05 pF); the
resistors as rfparts.Resistor.
The copper lengths are LAYOUT: the placed board's walk (gen/rc3_split.py, phase 2), each shunt at its own tap; the
first estimate's lengths are LAYOUT_PHASE1.

    ~/.local/micromamba/envs/em/bin/python sim/gnss_splitter.py [--opt]     -> build/gnss_splitter.json, docs/images/sim/
                                                                            gnss_splitter.png
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gnss_chain as GC         # noqa: E402
import rfparts as rp            # noqa: E402

TP = GC.CP.TP
EM = os.path.join(ROOT, "datasheets", "em_models")
OUT = os.path.join(ROOT, "build", "gnss_splitter.json")
PNG = os.path.join(ROOT, "docs", "images", "sim", "gnss_splitter.png")
Z0 = 50.0

BAND = (1160e6, 1615e6)                      # the UBLOX path's band (Prompt 93)
L1 = (1559e6, 1610e6)                        # the pod's SAW pass band (SAFFB1G56AC0F0A: 1559-1606, read to 1610)
SUBBANDS = {"L5/E5a/B2a": (1164e6, 1191e6), "E5b/B2I/G3": (1195e6, 1219e6), "L2/G2": (1215e6, 1256e6),
            "E6/B3": (1258e6, 1300e6), "L-band corrections": (1525e6, 1559e6), "L1/E1/B1/G1": (1559e6, 1610e6)}
F = np.arange(1000e6, 1800e6 + 1, 2.5e6)
F = np.union1d(F, [1160e6, 1164.45e6, 1176.45e6, 1207.14e6, 1227.6e6, 1246e6, 1278.75e6, 1575.42e6, 1602e6, 1615e6])
INB = (F >= BAND[0]) & (F <= BAND[1])
INL1 = (F >= L1[0]) & (F <= L1[1])

BARS = dict(loss_db=4.0, isolation_db=15.0, return_loss_db=15.0)

# The parts, each with its Murata model (series-mode two-port, the part between the ports).  The JLCPCB lines are
# gen/parts.py's: the 8.2 nH, 1.6 pF and 3.3 pF are already on the BOM (the LNAs' input match, the filter rows).
MODELS = {
    "8.2nH": "Murata_LQW15AN8N2G00D/LQW15AN8N2G00.s2p",
    "1.6pF": "Murata_GJM1555C1H1R6WB01D/GJM1555C1H1R6WB01_DC0V_25degC.s2p",
    "3.3pF": "Murata_GJM1555C1H3R3WB01D/GJM1555C1H3R3WB01_DC0V_25degC.s2p",
    "33pF": "Murata_GRM1555C1H330JA01D/GRM1555C1H330JA01.s2p",      # the 0402 C0G 33 pF (C1562's stand-in)
    "100pF": "Murata_GRM1555C1H101JA01D/GRM1555C1H101JA01.s2p",    # the 0402 C0G 100 pF (C1546's stand-in)
    "47nH": "Murata_LQW15AN47NG8ZD/LQW15AN47NG8Z.s2p",
    "33nH": "Murata_LQW15AN33NG8ZD/LQW15AN33NG8Z.s2p",              # LQW15AN33NG80D, 0.336 ohm max
    "47nH 0603": "Murata_LQW18AN47NG8ZD/LQW18AN47NG8Z.s2p",         # LQW18AN47NG80D, 0.23 ohm max: the bias chokes
    "39nH 0603": "Murata_LQW18AN39NG8ZD/LQW18AN39NG8Z.s2p",         # LQW18AN39NG80D, 0.16 ohm max
    "39nH": "Murata_LQW15AN39NG00D/LQW15AN39NG00.s2p",
    "43nH": "Murata_LQW15AN43NG8ZD/LQW15AN43NG8Z.s2p",
    "56nH": "Murata_LQW15AN56NG00D/LQW15AN56NG00.s2p",
    "68nH": "Murata_LQW15AN68NG00D/LQW15AN68NG00.s2p",
}


def _scan_models():
    """Every Murata LQW15AN and GJM1555 model under datasheets/em_models, by value ("9.1nH", "1.8pF")."""
    import glob
    import re
    out = {}
    for d in sorted(glob.glob(os.path.join(EM, "Murata_*"))):
        n = os.path.basename(d)[7:]
        f = sorted(glob.glob(os.path.join(d, "*.s2p")))
        if not f:
            continue
        m = re.match(r"LQW15AN(\d+)N(\d)", n) or re.match(r"LQW15AN(\d+)N()G", n)
        if m:
            out.setdefault("%s.%snH" % (m.group(1), m.group(2) or "0"), os.path.relpath(f[0], EM))
            continue
        m = re.match(r"GJM1555C1H(\d)R(\d)", n) or re.match(r"GJM1555C1H()R(\d)0", n)
        if m:
            out.setdefault("%s.%spF" % (m.group(1) or "0", m.group(2)), os.path.relpath(f[0], EM))
    return out


for _k, _v in _scan_models().items():
    MODELS.setdefault(_k, _v)
# The copper (mm of 50 ohm CPWG on F.Cu).  Phase 1's estimate: the splitter's parts end to end with 0.5 mm of line
# between pads, the ESD part and the choke at the jack.
LAYOUT_PHASE1 = dict(jack_to_node=2.0, node_to_split=1.5, split_gap=0.5, pod_to_c701=27.0, c701_to_saw=2.0,
                     ub_to_block=4.0, block_to_jack=3.0)
# (pod agent 24, 2026-12-11) the placed walk, gen/rc3_split.py (lane 0; lane 1 its mirror): J701's pin south 4.2 mm to
# D701's pad, 1.35 mm on to L754's (the node), 0.93 mm south and 1.2 mm east to C750 (Cc), 1.02 mm to the bar where
# the arms part; the arms' gaps 1.45 / 1.02 / 0 mm (1.0 each here); the pod's output north, west, north and east to
# C701 (27 mm, its old run's length); the receiver's output 0.94 mm to C755, 1.84 mm on to L755's pad, 4.085 mm on to
# D702's, J703's pin 4.35 mm on (10.28 mm from C755).  Against Phase 1's lengths it costs 0.26 dB of margin with the
# first values (the ESD part and the choke 4.2-5.55 mm down the line, not at the pin); the values were retuned for it.
# (20:40: J703 at 14.0 mm below J701, the owner's torque-wrench pitch, not 12.7: the run south 1.3 mm longer, D702 with
# the jack; it was 2.785 / 8.98 mm, LAYOUT_12P7)
LAYOUT = dict(jack_to_esd=4.2, jack_to_node=1.35, node_to_split=2.13, cc_to_tee=1.02, split_gap=1.0, pod_to_c701=27.0,
              c701_to_saw=2.0, ub_to_block=0.94, block_to_jack=10.28, ub_block_to_choke=1.84, ub_choke_to_esd=4.085)
LAYOUT_12P7 = dict(LAYOUT, block_to_jack=8.98, ub_choke_to_esd=2.785)
CHOKE_PAD_K = lambda name: 2.4 if "0603" in name else 1.0   # an 0603's pad (0.8 x 0.9 mm) against an 0402's (0.5 x 0.6)
PAD_C = 0.03e-12                       # each 0402 pad's excess capacitance on the line, beyond the vendor's de-embedding
CHOKE = "39nH 0603"  # (2026-12-11, the ideal-diode bias: LQW18AN39NG80D, 0.16 ohm max; 47 nH 0402 was 0.648)
TOPO = "w2"
# (2026-12-11, the placed walk) Cc 1.6 -> 1.5 pF, Cm 1.9 -> 1.6, Co 1.0 -> 0.7, L2 7.5 -> 7.6 nH: a search over the
# stocked Murata steps (worst of the SAW's VSWR 1.2 and 1.8, then 200 tolerance draws); Phase 1's values on the placed
# walk: margin 0.05 dB, worst draw -0.12, at VSWR 1.8 -0.88
VALUES = dict(L1="9.5nH", L2="7.6nH", Cc="1.5pF", Cm="1.6pF", Co="0.7pF", R1=120.0, R2=270.0)
VALUES_PHASE1 = dict(L1="9.5nH", L2="7.5nH", Cc="1.6pF", Cm="1.9pF", Co="1.0pF", R1=120.0, R2=270.0)
TOL_C = {}                             # pF, where a stocked grade is wider than W (+-0.05 pF): none now
ALTERNATIVES = {
    "w1 one section (8.2 nH, 3.3/1.6 pF, 100 ohm)": dict(topo="w1", values=dict(L="8.2nH", Cc="3.3pF", Co="1.6pF", R=100.0)),
    "GP2S+ (Mini-Circuits, C3155018)": dict(topo="s3p:" + os.path.join(ROOT, "datasheets/minicircuits/GP2S+/GP2S+.S3P")),
    "GP2S1+ (Mini-Circuits, C879828)": dict(topo="s3p:" + os.path.join(
        ROOT, "datasheets/minicircuits/GP2S1+/GP2S1+_UNIT1_PLUS25.s3p")),
    "NP2G+ (Mini-Circuits, C5833705)": dict(topo="s3p:" + os.path.join(
        ROOT, "datasheets/minicircuits/NP2G+/NP2G+_Plus25DegC_Unit1.s3p")),
}


# the ESD part at both jacks (revision 10): Infineon ESD103-B1-02EL, 0.09 pF typical at 1 GHz; 0.13 pF + 0.3 nH as the
# bias fork read its curves, 0.2 pF the worst it allows (datasheets/gnss_bias/Infineon_ESD103-B1-02EL)
ESD_C, ESD_L = 0.13e-12, 0.3e-9


def esd_y(f, c=None):
    w = 2 * np.pi * f
    return 1 / (1 / (1j * w * (ESD_C if c is None else c)) + 1j * w * ESD_L)


# ---- parts ----------------------------------------------------------------------------------------------------------
_Z = {}


def part_z(name, f=F):
    """The part's impedance on f, from its series-mode two-port: S21 = 2 Z0 / (2 Z0 + Z)."""
    key = (name, len(f), float(f[0]), float(f[-1]))
    if key not in _Z:
        fs, S = TP.read_s2p(os.path.join(EM, MODELS[name]))
        z = 2 * Z0 * (1 / S[:, 1, 0] - 1)
        _Z[key] = np.interp(f, fs, z.real) + 1j * np.interp(f, fs, z.imag)
    return _Z[key]


def ideal(kind, v, f=F, q=None):
    w = 2 * np.pi * f
    if kind == "L":
        return 1j * w * v + (w * v / q if q else 0)
    return 1 / (1j * w * v)


# ---- a nodal solver ---------------------------------------------------------------------------------------------------
class Net:
    """Nodes, elements, ports: Y over frequency, reduced to the ports, then S in 50 ohm."""

    def __init__(self, f=F):
        self.f, self.nodes, self.el = f, {}, []

    def n(self, name):
        if name == "gnd":
            return -1
        return self.nodes.setdefault(name, len(self.nodes))

    def z(self, a, b, z):                              # a series impedance between two nodes (b may be "gnd")
        self.el.append(("y", self.n(a), self.n(b), 1 / z))

    def y2(self, a, b, Y):                             # a two-port's Y (2, 2, F) between nodes a (port 1) and b
        self.el.append(("y2", self.n(a), self.n(b), Y))

    def abcd(self, a, b, M):
        A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
        self.y2(a, b, np.array([[D / B, (B * C - A * D) / B], [-1 / B, A / B]]))

    def line(self, a, b, mm):
        self.abcd(a, b, TP.line(self.f, mm))

    def solve(self, ports):
        N, nf = len(self.nodes), len(self.f)
        Y = np.zeros((nf, N, N), complex)
        for e in self.el:
            if e[0] == "y":
                _, i, j, y = e
                for (p, q, s) in ((i, i, 1), (j, j, 1), (i, j, -1), (j, i, -1)):
                    if p >= 0 and q >= 0:
                        Y[:, p, q] += s * y
            elif e[0] == "y3":
                _, idx, M = e
                for a, p in enumerate(idx):
                    for b, q in enumerate(idx):
                        Y[:, p, q] += M[:, a, b]
            else:
                _, i, j, M = e
                for (p, a) in ((i, 0), (j, 1)):
                    for (q, b) in ((i, 0), (j, 1)):
                        if p >= 0 and q >= 0:
                            Y[:, p, q] += M[a, b]
        P = [self.nodes[p] for p in ports]
        I = [k for k in range(N) if k not in P]
        Ypp = Y[:, P][:, :, P]
        if I:
            Ypi, Yip, Yii = Y[:, P][:, :, I], Y[:, I][:, :, P], Y[:, I][:, :, I]
            Ypp = Ypp - Ypi @ np.linalg.solve(Yii, Yip)
        E = np.eye(len(P))[None]
        return (E - Z0 * Ypp) @ np.linalg.inv(E + Z0 * Ypp)


def read_s3p(path):
    """(f, S (F, 3, 3)) of a three-port Touchstone file (any unit, S, RI/MA/DB, R 50; rows may wrap)."""
    unit, fmt, nums = 1e9, "MA", []
    for ln in open(path, encoding="latin-1"):
        ln = ln.split("!")[0].strip()
        if not ln:
            continue
        if ln.startswith("#"):
            t = ln[1:].upper().split()
            unit = {"HZ": 1.0, "KHZ": 1e3, "MHZ": 1e6, "GHZ": 1e9}.get(t[0], 1e9)
            fmt = next((x for x in t if x in ("RI", "MA", "DB")), "MA")
            continue
        nums += [float(x) for x in ln.split()]
    a = np.array(nums).reshape(-1, 19)
    f, p, q = a[:, 0] * unit, a[:, 1::2], a[:, 2::2]
    v = {"RI": lambda: p + 1j * q, "MA": lambda: p * np.exp(1j * np.radians(q)),
         "DB": lambda: 10 ** (p / 20) * np.exp(1j * np.radians(q))}[fmt]()
    return f, v.reshape(-1, 3, 3)


def s3p_y(path, f):
    fs, S = read_s3p(path)
    Si = np.zeros((len(f), 3, 3), complex)
    for i in range(3):
        for j in range(3):
            Si[:, i, j] = np.interp(f, fs, S[:, i, j].real) + 1j * np.interp(f, fs, S[:, i, j].imag)
    E = np.eye(3)[None]
    return (E - Si) @ np.linalg.inv(E + Si) / Z0           # Y of the three ports, each to ground


def pi_pad(db):
    """An ideal 50 ohm pi pad of db: (shunt, series, shunt) ohm."""
    k = 10 ** (db / 20)
    return Z0 * (k + 1) / (k - 1), Z0 * (k * k - 1) / (2 * k)


def lane(values=VALUES, layout=LAYOUT, choke=CHOKE, f=F, ideal_parts=False, splitter=True, topo=TOPO, pod_pad_db=0.0,
         q_l=None, zscale=None):
    """The lane's input network: ports 1 ANT (the coax at the jack), 2 the SAW's input plane, 3 UBLOX (its coax).
    topo: "w1" the one-section lumped Wilkinson (VALUES: L, Cc, Co, R); "w2" two sections (L1, L2, Cc, Cm, Co, R1, R2:
    R1 across the middle nodes, R2 across the outputs); "s3p:FILE" a chip splitter's own three-port (1 sum, 2 and 3 out).
    ideal_parts: lossless ideal L and C (q_l: a Q for the L's), else Murata's model of each value.
    zscale(key, arm): a factor on a splitter part's impedance (the tolerance check), arm 0 the common port."""
    lay = dict(LAYOUT, **layout)
    N = Net(f)
    w = 2 * np.pi * f
    padc = lambda node, k=1: N.z(node, "gnd", 1 / (1j * w * PAD_C * k))
    # the ANT jack: the launch with its voids, the ESD part at the pin (gnss_chain's model, as its input_net)
    N.abcd("antc", "jp", rp.cascade(TP.launch_abcd(f, GC.LAUNCH["void"], from_board=False), TP.line(f, -TP.LAUNCH_PAD_MM)))
    # (phase 2, the placed walk) the ESD part "jack_to_esd" mm down the line from the pin (0: at the pin)
    je = "jp"
    if lay.get("jack_to_esd", 0.0) > 0:
        je = "je"
        N.line("jp", je, lay["jack_to_esd"])
    N.z(je, "gnd", 1 / esd_y(f))
    N.line(je, "node", lay["jack_to_node"])
    # the bias choke to the cathode, which its 100 nF and 100 pF hold at RF ground (the 100 pF's model; the 100 nF in
    # parallel makes it lower still below its own resonance, so the 100 pF alone is the worse case)
    if choke:
        N.z("node", "cath", part_z(choke, f))
        N.z("cath", "gnd", part_z("100pF", f))
        padc("node", CHOKE_PAD_K(choke))

    def val(k, arm=0):
        v = values[k]
        sc = zscale(k, arm) if zscale else 1.0
        if isinstance(v, (int, float)):
            return rp.Resistor(v).z(f) * sc
        if ideal_parts or v not in MODELS:
            x = float(v[:-2])
            return sc * (ideal("L", x * 1e-9, f, q_l) if v.endswith("nH") else ideal("C", x * 1e-12, f))
        return part_z(v, f) * sc
    if not splitter:                                   # today's lane: the jack straight to C701
        N.line("node", "o1", lay["node_to_split"])
    elif topo.startswith("s3p:"):
        N.line("node", "s", lay["node_to_split"])
        Y = s3p_y(topo[4:], f)
        idx = [N.n("s"), N.n("o1"), N.n("o2")]
        N.el.append(("y3", idx, Y))
        for nd in ("s", "o1", "o2"):
            padc(nd, 2)
    else:
        # (phase 2) Cc "cc_to_tee" mm short of the point where the arms part (0: at it)
        sc_ = "s" if lay.get("cc_to_tee", 0.0) <= 0 else "sc"
        N.line("node", sc_, lay["node_to_split"])
        gl = lay["split_gap"]
        N.z(sc_, "gnd", val("Cc"))
        padc(sc_, 2)
        if sc_ != "s":
            N.line(sc_, "s", lay["cc_to_tee"])
        secs = [("L", None)] if topo == "w1" else [("L1", "Cm"), ("L2", None)]
        for k, o in ((1, "o1"), (2, "o2")):
            prev = "s"
            for j, (lk, ck) in enumerate(secs):
                a, b = "%s_%d_%da" % ("x", k, j), "%s_%d_%db" % ("x", k, j)
                N.line(prev, a, gl)
                N.z(a, b, val(lk, k))
                nxt = o if ck is None else "m%d" % k
                N.line(b, nxt, gl)
                if ck is not None:
                    N.z(nxt, "gnd", val(ck, k))
                    padc(nxt, 3)
                prev = nxt
            N.z(o, "gnd", val("Co", k))
            padc(o, 3)                                 # the L's far pad, the C's, the resistor's
        if topo == "w1":
            N.z("o1", "o2", val("R"))
        else:
            N.z("m1", "m2", val("R1"))
            N.z("o1", "o2", val("R2"))
    po = "o1"
    if splitter and pod_pad_db > 0:                   # an ideal pi pad in the pod's branch, at the splitter's output
        rsh, rse = pi_pad(pod_pad_db)
        N.line("o1", "pd1", lay["split_gap"])
        N.z("pd1", "gnd", rp.Resistor(rsh).z(f))
        N.z("pd1", "pd2", rp.Resistor(rse).z(f))
        N.z("pd2", "gnd", rp.Resistor(rsh).z(f))
        po = "pd2"
    N.line(po, "c7a", lay["pod_to_c701"])
    # the pod's branch: C701 and on to the SAW's input plane
    N.z("c7a", "c7b", part_z("33pF", f))
    padc("c7a"); padc("c7b")
    N.line("c7b", "saw", lay["c701_to_saw"])
    if not splitter:
        return N, ["antc", "saw"]
    # the UBLOX branch: the DC block, the choke to anode 1 (its 100 pF holds the cold end), the ESD part, the launch
    N.line("o2", "b1", lay["ub_to_block"])
    N.z("b1", "b2", part_z("33pF", f))
    padc("b1"); padc("b2")
    # (phase 2, the placed walk) the choke "ub_block_to_choke" mm past the block and the ESD part "ub_choke_to_esd"
    # mm past the choke, block_to_jack the whole run (None: both at the jack, as drawn first)
    if lay.get("ub_block_to_choke") is None:
        N.line("b2", "u", lay["block_to_jack"])
        uc = ue = "u"
    else:
        uc, ue = "uc", "ue"
        N.line("b2", uc, lay["ub_block_to_choke"])
        N.line(uc, ue, lay["ub_choke_to_esd"])
        N.line(ue, "u", lay["block_to_jack"] - lay["ub_block_to_choke"] - lay["ub_choke_to_esd"])
    if choke:
        N.z(uc, "an1", part_z(choke, f))
        N.z("an1", "gnd", part_z("100pF", f))
        padc(uc, CHOKE_PAD_K(choke))
    N.z(ue, "gnd", 1 / esd_y(f))
    N.abcd("u", "ubc", rp.cascade(TP.line(f, TP.LAUNCH_PAD_MM), TP.launch_abcd(f, GC.LAUNCH["void"], from_board=True)))
    return N, ["antc", "saw", "ubc"]


# ---- the SAW as a load, and the figures -----------------------------------------------------------------------------
def saw_gamma_mag(f, vswr_in=1.2):
    g_in = (vswr_in - 1) / (vswr_in + 1)
    return np.where((f >= L1[0]) & (f <= L1[1]), g_in, 1.0)


PHASES = np.radians(np.arange(0, 360, 10))


def figures(S, f=F, vswr_in=1.2):
    """Worst over the SAW's phase, per frequency: the UBLOX path's loss, the power into the SAW (pod loss), the outputs'
    isolation, and each port's return loss with the other two as they are (antenna 50 ohm, receiver 50 ohm, SAW)."""
    gm = saw_gamma_mag(f, vswr_in)
    s = lambda i, j: S[:, i, j]
    ub_loss, pod_loss, rl1, rl3 = (np.full(len(f), -np.inf) for _ in range(4))
    for ph in PHASES:
        G = gm * np.exp(1j * ph)
        d = 1 - s(1, 1) * G
        s31 = s(2, 0) + s(2, 1) * G * s(1, 0) / d
        s11 = s(0, 0) + s(0, 1) * G * s(1, 0) / d
        s33 = s(2, 2) + s(2, 1) * G * s(1, 2) / d
        b2 = s(1, 0) / d
        p_saw = np.abs(b2) ** 2 * (1 - np.abs(G) ** 2)
        ub_loss = np.maximum(ub_loss, -20 * np.log10(np.abs(s31)))
        pod_loss = np.maximum(pod_loss, -10 * np.log10(np.maximum(p_saw, 1e-30)))
        rl1 = np.maximum(rl1, 20 * np.log10(np.abs(s11)))
        rl3 = np.maximum(rl3, 20 * np.log10(np.abs(s33)))
    iso = -20 * np.log10(np.abs(s(2, 1)))
    return dict(ub_loss_db=ub_loss, pod_loss_db=pod_loss, iso_db=iso, rl_ant_db=-rl1, rl_ublox_db=-rl3,
                rl_pod_db=-20 * np.log10(np.abs(s(1, 1))), s21_pod_50_db=-20 * np.log10(np.abs(s(1, 0))))


def summary(fig, f=F):
    def worst(key, mask, fn=np.min):
        v = fig[key][mask]
        i = int(np.argmin(v) if fn is np.min else np.argmax(v))
        return dict(db=round(float(v[i]), 2), at_mhz=round(float(f[mask][i] / 1e6), 1))
    out = dict(
        ublox_loss_max=worst("ub_loss_db", INB, np.max),
        pod_loss_L1_max=worst("pod_loss_db", INL1, np.max),
        isolation_min=worst("iso_db", INB),
        rl_ublox_min=worst("rl_ublox_db", INB),
        rl_pod_min=worst("rl_pod_db", INB),
        rl_ant_min_L1=worst("rl_ant_db", INL1),
        rl_ant_min_band=worst("rl_ant_db", INB),
        pod_s21_50ohm_max_band=worst("s21_pod_50_db", INB, np.max))
    out["by_subband"] = {}
    for nm, (lo, hi) in SUBBANDS.items():
        m = (f >= lo) & (f <= hi)
        out["by_subband"][nm] = dict(ublox_loss_max_db=round(float(fig["ub_loss_db"][m].max()), 2),
                                     isolation_min_db=round(float(fig["iso_db"][m].min()), 1),
                                     rl_ublox_min_db=round(float(fig["rl_ublox_db"][m].min()), 1),
                                     rl_ant_min_db=round(float(fig["rl_ant_db"][m].min()), 1))
    return out


def margin(fig):
    """The smallest margin to the bars, dB (the antenna port's return loss judged in L1, where the pod's port is matched:
    outside it half the SAW's reflection comes back whatever the splitter, see the module notes)."""
    return min(BARS["loss_db"] - fig["ub_loss_db"][INB].max(), BARS["loss_db"] - fig["pod_loss_db"][INL1].max(),
               fig["iso_db"][INB].min() - BARS["isolation_db"], fig["rl_ublox_db"][INB].min() - BARS["return_loss_db"],
               fig["rl_pod_db"][INB].min() - BARS["return_loss_db"], fig["rl_ant_db"][INL1].min() - BARS["return_loss_db"])


# ---- choke check: the shunt loss of each candidate on a matched line -------------------------------------------------
def choke_loading(names=("33nH", "39nH", "43nH", "47nH", "56nH", "68nH", "47nH 0603", "39nH 0603")):
    out = {}
    for nm in names:
        z = part_z(nm)
        zsh = z + part_z("100pF")                      # the choke to its RF-grounded cold end
        s21 = 2 / (2 + Z0 / zsh)
        loss = -20 * np.log10(np.abs(s21))
        out[nm] = dict(loss_max_db=round(float(loss[INB].max()), 3), at_mhz=round(float(F[INB][np.argmax(loss[INB])] / 1e6)),
                       z_min_ohm=round(float(np.abs(z[INB]).min())), z_at_1160_ohm=round(float(abs(z[F == 1160e6][0]))),
                       z_at_1615_ohm=round(float(abs(z[F == 1615e6][0]))))
    return out


# ---- the values: a search on Murata's stocked steps -------------------------------------------------------------------


def search():
    """The one-section Wilkinson (w1), ideal parts swept on a fine grid: what that topology can do with these copper
    lengths (it cannot pass the loss bar against the SAW's reflection; the two-section values came from a
    differential-evolution search on ideal parts, then the nearest Murata steps, judged with Murata's models)."""
    best = None
    for L in np.arange(6.8, 9.6, 0.2):
        for Cc in np.arange(2.4, 3.9, 0.1):
            for Co in np.arange(1.1, 2.0, 0.1):
                for R in (91.0, 100.0, 110.0):
                    v = dict(L="%.1fnH" % L, Cc="%.1fpF" % Cc, Co="%.1fpF" % Co, R=R)
                    N, P = lane(v, ideal_parts=True, topo="w1")
                    m = margin(figures(N.solve(P)))
                    if best is None or m > best[0]:
                        best = (m, v)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--opt", action="store_true", help="also sweep ideal values (slow: about 2,000 solves)")
    ap.add_argument("--vswr", type=float, default=1.2, help="the SAW's in-band VSWR (data sheet 1.2 typical, 1.8 max)")
    a = ap.parse_args()
    res = dict(models={k: v for k, v in MODELS.items()}, layout=LAYOUT, pad_c_pf=PAD_C * 1e12, choke=CHOKE,
               topo=TOPO, values=VALUES, bars=BARS, band_mhz=[BAND[0] / 1e6, BAND[1] / 1e6], saw_vswr_in_band=a.vswr,
               saw_note="the SAW out of band as |Gamma| = 1, worst over phase (no vendor S-parameters: docs/TO_FETCH.md)")
    res["chokes"] = choke_loading()
    for k, v in res["chokes"].items():
        print("choke %-5s shunt loss %.3f dB max (at %d MHz), |Z| %d..%d ohm" % (k, v["loss_max_db"], v["at_mhz"],
              v["z_at_1160_ohm"], v["z_at_1615_ohm"]))
    if a.opt:
        m, v = search()
        res["ideal_search"] = dict(margin_db=round(m, 2), values=v)
        print("ideal search: margin %.2f dB at %s" % (m, v))
    figs = {}
    for name, kw in (("chosen", dict(values=VALUES)), ("ideal parts", dict(values=VALUES, ideal_parts=True))):
        N, P = lane(**kw)
        S = N.solve(P)
        fg = figures(S, vswr_in=a.vswr)
        figs[name] = fg
        res[name] = dict(summary(fg), margin_db=round(margin(fg), 2))
        print(name, json.dumps(res[name]))
    # the SAW at its data sheet's worst in-band VSWR (1.8); the antenna port with the pod's port at 50 ohm
    N, P = lane()
    S = N.solve(P)
    fg18 = figures(S, vswr_in=1.8)
    res["chosen_saw_vswr_1.8"] = dict(summary(fg18), margin_db=round(margin(fg18), 2))
    rl50 = -20 * np.log10(np.abs(S[:, 0, 0]))
    res["chosen"]["rl_ant_min_band_pod_50ohm"] = dict(db=round(float(rl50[INB].min()), 1),
                                                      at_mhz=round(float(F[INB][np.argmin(rl50[INB])] / 1e6), 1))
    print("SAW VSWR 1.8: margin %.2f dB; antenna RL over the band with the pod port at 50 ohm: %.1f dB" % (
        res["chosen_saw_vswr_1.8"]["margin_db"], rl50[INB].min()))
    # Phase 1's values on the placed walk, and on Phase 1's own lengths (what the retune answered)
    for key, kw in (("phase1_values_placed_walk", dict(values=VALUES_PHASE1)),
                    ("phase1_values_phase1_layout", dict(values=VALUES_PHASE1, layout=LAYOUT_PHASE1))):
        lay_ = dict(LAYOUT_PHASE1, **kw["layout"]) if "layout" in kw else LAYOUT
        if "layout" in kw:      # Phase 1's lengths: none of the walk's tap keys
            globals()["LAYOUT"], keep = lay_, LAYOUT
        N, P = lane(values=kw["values"], layout=lay_)
        S_ = N.solve(P)
        res[key] = dict(margin_db=round(margin(figures(S_, vswr_in=a.vswr)), 2),
                        margin_saw_vswr_1_8_db=round(margin(figures(S_, vswr_in=1.8)), 2))
        if "layout" in kw:
            globals()["LAYOUT"] = keep
        print(key, json.dumps(res[key]))
    # tolerance: every L +-2 % (the G grade), every C +-0.05 pF (the W grade), every R +-1 %, each part on its own,
    # each pad's excess capacitance 0.6..1.6 times PAD_C; 200 draws
    rng = np.random.default_rng(10)
    mc = []
    pad0 = PAD_C
    for _ in range(200):
        draw = {}

        def zs(k, arm):
            if (k, arm) not in draw:
                v = VALUES[k]
                if isinstance(v, float):
                    draw[(k, arm)] = 1 + rng.uniform(-0.01, 0.01)
                elif v.endswith("nH"):
                    draw[(k, arm)] = 1 + rng.uniform(-0.02, 0.02)
                else:
                    c = float(v[:-2])
                    t = TOL_C.get(v, 0.05)
                    draw[(k, arm)] = c / (c + rng.uniform(-t, t))
            return draw[(k, arm)]
        globals()["PAD_C"] = pad0 * rng.uniform(0.6, 1.6)
        N, P = lane(zscale=zs)
        mc.append(margin(figures(N.solve(P), vswr_in=a.vswr)))
    globals()["PAD_C"] = pad0
    res["tolerance_margin_db"] = dict(draws=len(mc), worst=round(min(mc), 2), median=round(float(np.median(mc)), 2),
                                      note="L +-2 %, C +-0.05 pF, R +-1 %, pad C x0.6..1.6, SAW worst phase")
    print("tolerance (200 draws): margin worst %.2f, median %.2f dB" % (min(mc), float(np.median(mc))))
    # the alternatives judged
    alts = {}
    for nm, kw in ALTERNATIVES.items():
        path = kw["topo"][4:] if kw["topo"].startswith("s3p:") else None
        if path and not os.path.exists(path):
            continue
        N, P = lane(**kw)
        fg = figures(N.solve(P), vswr_in=a.vswr)
        sm = summary(fg)
        alts[nm] = dict(margin_db=round(margin(fg), 2), ublox_loss_max=sm["ublox_loss_max"],
                        pod_loss_L1_max=sm["pod_loss_L1_max"], isolation_min=sm["isolation_min"])
        print("alternative %-46s margin %6.2f dB, UBLOX loss %.2f dB at %s MHz" % (
            nm, alts[nm]["margin_db"], sm["ublox_loss_max"]["db"], sm["ublox_loss_max"]["at_mhz"]))
    res["alternatives"] = alts
    # today's lane (no splitter) for the pod's change: the jack to the SAW
    N, P = lane(splitter=False, choke=None)
    S0 = N.solve(P)
    s21 = S0[:, 1, 0]
    i = int(np.argmin(abs(F - 1575.42e6)))
    N, P = lane()
    S1 = N.solve(P)
    # with the antenna and the receiver matched, the pod's transducer loss at L1 into a matched SAW
    pre0 = -20 * math.log10(abs(s21[i]))
    pre1 = -20 * math.log10(abs(S1[i, 1, 0]))
    nf0, nfs0, g0 = GC.friis(pre0)
    res["pod_L1"] = dict(today_input_loss_db=round(pre0, 3), splitter_input_loss_db=round(pre1, 3),
                         added_db=round(pre1 - pre0, 3))
    # the system: today an external splitter (budget.py's cable 0.6, splitter 3.7, cable 0.4, connectors 0.3) ahead of
    # the pod; with the splitter on the pod, the antenna's cable and connectors only (0.6 + 0.3), the split inside
    BG = GC._gnss_budget()
    cab0 = -sum(g for _, g in BG.CABLE_SPLIT)
    cab1 = 0.6 + 0.3
    fpod = lambda pre: 10 ** (GC.friis(pre)[0] / 10)
    g_ant = 28.0
    sysnf = lambda cab, pre: 10 * math.log10(10 ** (BG.NF_SYS_ANT / 10) + (10 ** (cab / 10) * fpod(pre) - 1) / 10 ** (g_ant / 10))
    res["system"] = dict(
        pod_nf_at_its_jack_today_db=round(nf0, 3), pod_nf_at_its_jack_splitter_db=round(GC.friis(pre1)[0], 3),
        pod_gain_today_db=round(g0, 1), pod_gain_splitter_db=round(GC.friis(pre1)[2], 1),
        ahead_of_pod_today_db=round(cab0, 2), ahead_of_pod_splitter_db=cab1,
        sys_nf_today_db=round(sysnf(cab0, pre0), 3), sys_nf_splitter_db=round(sysnf(cab1, pre1), 3),
        level_at_sampler_change_db=round((cab0 + pre0) - (cab1 + pre1), 2), antenna_gain_db=g_ant)
    print("pod", json.dumps(res["pod_L1"]), json.dumps(res["system"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    plot(figs["chosen"])
    print("wrote", os.path.relpath(OUT, ROOT), os.path.relpath(PNG, ROOT))


def plot(fg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = F / 1e6
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    ax[0].plot(g, -fg["ub_loss_db"], "C0", label="ANT to UBLOX (worst over the SAW's phase)")
    ax[0].plot(g[INL1], -fg["pod_loss_db"][INL1], "C1", lw=2, label="ANT into the SAW (pod), L1")
    ax[0].plot(g, -fg["s21_pod_50_db"], "C1", lw=0.8, ls=":", label="ANT to the pod's port, 50 ohm")
    ax[0].axhline(-BARS["loss_db"], color="k", ls="--", lw=0.8, label="-4.0 dB bar")
    ax[0].set_ylim(-6, -2.5)
    ax[0].set_ylabel("dB")
    ax[1].plot(g, -fg["iso_db"], "C2", label="UBLOX to pod port (isolation)")
    ax[1].plot(g, -fg["rl_ublox_db"], "C0", label="UBLOX port S33 (worst over SAW phase)")
    ax[1].plot(g, -fg["rl_pod_db"], "C1", label="pod port S22 (what the SAW sees)")
    ax[1].plot(g, -fg["rl_ant_db"], "C3", label="ANT port S11 (worst over SAW phase)")
    ax[1].axhline(-15, color="k", ls="--", lw=0.8, label="-15 dB bar")
    ax[1].set_ylim(-50, 0)
    for a in ax:
        for (lo, hi) in SUBBANDS.values():
            a.axvspan(lo / 1e6, hi / 1e6, color="0.9", lw=0)
        a.axvline(BAND[0] / 1e6, color="0.5", lw=0.6)
        a.axvline(BAND[1] / 1e6, color="0.5", lw=0.6)
        a.set_xlim(1100, 1700)
        a.grid(alpha=0.3)
        a.set_xlabel("MHz")
        a.legend(fontsize=7, loc="lower left")
    ax[0].set_title("RC3 rev 10 GNSS splitter, one lane: loss (Murata models, SAW |Gamma|=1 out of L1)", fontsize=9)
    ax[1].set_title("isolation and return loss; GNSS bands shaded, 1160-1615 MHz marked", fontsize=9)
    fig.tight_layout()
    os.makedirs(os.path.dirname(PNG), exist_ok=True)
    fig.savefig(PNG, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
