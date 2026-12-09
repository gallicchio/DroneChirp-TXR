#!/usr/bin/env python3
"""j1_permute.py SRC_HW DST_HW PERM.json -- (Pod layout agent 16, 2026-12-08) a netlist set for routing TRIALS of a J1
pin re-assignment, made before the schematic is redrawn: DST_HW = a copy of SRC_HW (a frozen netlist set,
build/rc3/frozen_hw_rc3_N) whose checks/netlist.net has each named net's J1 node moved to its new pin (the pin's own
"pinfunction" goes with the pin).  PERM.json: {"note": ..., "pins": {"NET": "PIN", ...}}, net names short (S_PPS).

Only J1's single-ended S pins may move (SYZYGY S0..S16; S17 stays the one left unconnected, by the standard's I/O
population rule, spec 2: "lower ordinal pin numbers must be connected before higher ordinal pin numbers").  The map must
be a permutation of the pins those nets hold now.  The release's netlist comes from the schematic (gen/sch_control.py,
`gen/schematic.py --rc3 N`), never from this file; tools/rc3/j1_permute.py --check NETLIST PERM.json compares a drawn
netlist with the map."""
import json, os, re, shutil, sys

# SYZYGY TXR-2 (spec table 4): S0 14, S1 16, S2 17, S3 18, S4 19, S5 20, S6 21, S7 22, S8 23, S9 24, S10 25, S11 26,
# S12 27, S13 28, S14 29, S15 30, S16 31, S17 32
S_PINS = {"14": "S0", "16": "S1", "17": "S2", "18": "S3", "19": "S4", "20": "S5", "21": "S6", "22": "S7", "23": "S8",
          "24": "S9", "25": "S10", "26": "S11", "27": "S12", "28": "S13", "29": "S14", "30": "S15", "31": "S16"}
NODE = re.compile(r'(\(net\s*\(code "?\d+"?\)\s*\(name "([^"]+)"\).*?)(?=\(net\s*\(code|\Z)', re.S)
J1N = re.compile(r'(\(ref "J1"\)\s*\(pin ")(\d+)("\)\s*\(pinfunction ")([^"]+)(")')


def j1_pins(text):
    """{short net name: J1 pin} for every net with a J1 node."""
    out = {}
    for m in NODE.finditer(text):
        for n in J1N.finditer(m.group(1)):
            out[m.group(2).split("/")[-1]] = n.group(2)
    return out


def permute(text, perm):
    have = j1_pins(text)
    old = {have[n] for n in perm}
    new = set(perm.values())
    bad = [p for p in old | new if p not in S_PINS]
    if bad:
        raise SystemExit("j1_permute: not S pins: %s" % sorted(bad))
    if old != new or len(new) != len(perm):
        raise SystemExit("j1_permute: not a permutation of the pins held (%s vs %s)" % (sorted(old), sorted(new)))
    pf = {}
    for m in J1N.finditer(text):
        pf[m.group(2)] = m.group(4)

    def fix(m):
        name = m.group(2).split("/")[-1]
        block = m.group(1)
        if name in perm:
            block = J1N.sub(lambda n: n.group(1) + perm[name] + n.group(3) + pf[perm[name]] + n.group(5), block)
        return block
    out = NODE.sub(fix, text)
    got = j1_pins(out)
    for n, p in perm.items():
        assert got[n] == p, (n, got[n], p)
    return out


def main():
    a = sys.argv[1:]
    if a and a[0] == "--check":
        got, perm = j1_pins(open(a[1]).read()), json.load(open(a[2]))["pins"]
        bad = {n: (got.get(n), p) for n, p in perm.items() if got.get(n) != p}
        print("j1_permute --check: %s" % ("OK, %d nets on their pins" % len(perm) if not bad else "DIFFERS: %s" % bad))
        return 1 if bad else 0
    src, dst, pj = a
    perm = json.load(open(pj))["pins"]
    if os.path.exists(dst):
        raise SystemExit("j1_permute: %s exists" % dst)
    shutil.copytree(src, dst)
    net = os.path.join(dst, "checks", "netlist.net")
    t = permute(open(net).read(), perm)
    open(net, "w").write(t)
    open(os.path.join(dst, "checks", "J1_PERMUTATION.txt"), "w").write(
        "TRIAL netlist: %s with J1's pins re-assigned by %s\n%s\n" % (src, pj, json.dumps(perm, indent=1)))
    print("j1_permute: %s -> %s (%d nets moved)" % (src, dst, sum(1 for n, p in perm.items() if p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
