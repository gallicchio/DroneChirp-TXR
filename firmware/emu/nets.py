#!/usr/bin/env python3
"""nets.py OUT.h [NETLIST] - the pMCU's pins as KiCad's netlist has them, for the emulator: port and pin -> net, and the
level the net rests at when nothing drives it (a resistor to ground or to a rail).  The pin numbers are DS12232's
(test/test_netlist.py PKG).  Nothing here is read from the firmware."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "test"))
import test_netlist as t

val, net = t.read_netlist(sys.argv[2] if len(sys.argv) > 2 else t.NETLIST)
two = {}
for (r, p), n in net.items():
    two.setdefault(r, {})[p] = n


def rests(n):
    """1, 0 or -1 (nothing holds it)"""
    lv = set()
    for r, d in two.items():
        if re.match(r"R\d", r) and len(d) == 2 and n in d.values():
            o = [x for x in d.values() if x != n]
            if o == ["GND"]:
                lv.add(0)
            elif o and re.match(r"\+3V3|VIO$", o[0]):
                lv.add(1)
    return lv.pop() if len(lv) == 1 else -1


with open(sys.argv[1], "w") as f:
    f.write("/* made by nets.py from KiCad's netlist: port, pin, net, resting level */\n")
    for port, pk in t.PKG.items():
        n = net.get(("U407", str(pk)), "")
        f.write('{ %d, %2d, "%s", %d },\n' % ("ABCDEF".index(port[0]), int(port[1:]), n, rests(n)))
