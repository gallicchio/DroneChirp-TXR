"""(tap helper; tracked from the session scratchpad 2026-11-27, Pod fix agent 5, for loop_eye.py) A flip-flop leg as a line with its taps' pads on it: pin -> [line | shunt]... -> C?09 -> post -> 25 ohm.
Uses sim/tap_branches.py's parts, far networks, ff_rx_h and eye_of; S2d's ideal from its GEOM for comparison."""
import sys, os, json, copy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sim"))
import numpy as np
import tap_branches as TB
import rfparts as rp
W, F = TB.W, TB.F

def chain_h(chain, post_mm, loop_on):
    """chain: [("line", mm, w) | ("shunt", [parts], tag)].  Returns (V at the balun, V at the "loop" shunt) per V open."""
    zsrc = 1 / (1 / 50.0 + 1j * W * 0.4e-12)
    post = rp.cascade(rp.series(TB.cap(10e-9)), rp.shunt(TB.pad()), TB.ln(post_mm, 0.29))
    z = TB.zl_of(post, 25.0 + 0j * W)
    zs = []
    for e in reversed(chain):          # impedance looking toward the load, after each element
        zs.append(z)
        if e[0] == "line":
            z = TB.zl_of(TB.ln(e[1], e[2]), z)
        else:
            y = sum((TB.part_y(p, loop_on) for p in e[1]), 0 * W + 0j)
            if len(e) > 3:                      # an arm: (mm, w) of line from the node to the parts
                y = 1 / TB.zl_of(TB.ln(e[3][0], e[3][1]), 1 / y)
            z = 1 / (1 / z + y)
    zs = zs[::-1]
    v = z / (zsrc + z)
    vloop = None
    for e, zb in zip(chain, zs):
        if e[0] == "line":
            v = v * TB.vt(TB.ln(e[1], e[2]), zb)
        elif len(e) > 2 and e[2] == "loop":
            vloop = v
    return v * TB.vt(post, 25.0 + 0j * W), vloop

def run(legs, loop_mm, label):
    TB.CFG["loop_mm"] = loop_mm
    res = {}
    for loop_on in (False, True):
        H = {k: chain_h(c, pm, loop_on) for k, (c, pm) in legs.items()}
        hb, _ = TB.eye_of(H["Q"][0], H["Q-bar"][0])
        r = {"balun_mV": round(1e3 * hb, 1)}
        if loop_on:
            hp = TB.ff_rx_h(H["Q"][1], 1.0); hn = TB.ff_rx_h(H["Q-bar"][1], 1.0)
            h, w = TB.eye_of(hp, hn, vth=0.075)
            r.update(loop_mV=round(1e3 * h, 1), loop_ps=round(w * 1e12, 1))
        res["loop on" if loop_on else "loop off"] = r
    print(label, "loop_mm", loop_mm, json.dumps(res))
    return res

P4, P6, CH = ("pad", "0402"), ("pad", "0603"), ("choke",)
def S(*parts, tag=None):
    return ("shunt", [list(p) for p in parts], tag)
L = lambda mm, w=0.29: ("line", mm, w)

def ideal():
    q = [L(1.40, 0.20), L(0.79), S(P6, CH, P4, ("tap", 20, "loop"), P4, ("tap", 330, "inj"), P4, ("tap", 1000, "tp"), tag="loop")]
    qb = [L(1.40, 0.20), L(0.79), S(P6, CH, P4, ("tap", 20, "loop"), P4, ("tap", 330, "inj"), tag="loop")]
    return {"Q": (q, 0.5), "Q-bar": (qb, 0.5)}

if __name__ == "__main__":
    geo = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None
    for lm in (10.0, 5.0):
        run(ideal(), lm, "S2d ideal")
