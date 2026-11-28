"""loop_eye.py TAG [TAG...]: the loopback eye (loop on) of each gated board, from its pair_skew rows (gates/ps_TAG.json:
the loop line's routed length and the loopback-plus-RX sum's skew) through the tap helper's leg model (models/
pod_legs.py's pod() legs, legmodel.run's chain), the skew applied as a delay on the Q-bar leg.  Prints, per lane, the
eye height (mV) and width (ps) with the board's skew and with none."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # legmodel.py beside it
import numpy as np
from legmodel import *
TB.CFG.update(board="pod", rate=3.75e9)
G = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "build", "podfix", "gates")

def pod(post=2.28):
    q = [L(1.40, 0.20), L(0.40), S(P4, ("tap", 20, "loop"), tag="loop"), L(2.08), S(P4, ("tap", 330, "inj")), L(1.78),
         S(P6, CH), L(2.73)]
    return {"Q": (q, post), "Q-bar": (list(q), post)}

def eye(loop_mm, skew_ps):
    TB.CFG["loop_mm"] = loop_mm
    H = {k: chain_h(c, pm, True) for k, (c, pm) in pod().items()}
    hp = TB.ff_rx_h(H["Q"][1], 1.0)
    hn = TB.ff_rx_h(H["Q-bar"][1], 1.0) * np.exp(-1j * TB.W * skew_ps * 1e-12)
    h, w = TB.eye_of(hp, hn, vth=0.075)
    return 1e3 * h, w * 1e12

for tag in sys.argv[1:]:
    rows = {r["pair"]: r for r in json.load(open(os.path.join(G, "ps_%s.json" % tag)))["pairs"]}
    for lane in (0, 1):
        line = next((r for k, r in rows.items() if k.startswith("loop line, lane %d" % lane)), None)
        tot = next((r for k, r in rows.items() if k.startswith("loopback %d + RX%d" % (lane, lane))), None)
        if not line or "p_len_mm" not in line:
            print(tag, "lane", lane, "loop line not measured"); continue
        mm = (line["p_len_mm"] + line["n_len_mm"]) / 2
        sk = tot.get("skew_ps") if tot and "skew_ps" in tot else None
        h0, w0 = eye(mm, 0.0)
        out = "%s lane %d: loop line %.1f mm (skew %+.1f ps); eye with no skew %.0f mV / %.0f ps" % (
            tag, lane, mm, line["skew_ps"], h0, w0)
        if sk is not None:
            h1, w1 = eye(mm, sk)
            out += "; with the loopback + RX sum's %+.1f ps: %.0f mV / %.0f ps" % (sk, h1, w1)
        else:
            out += "; loopback + RX sum not measured (%s)" % (tot or {}).get("error", "?")
        print(out)
