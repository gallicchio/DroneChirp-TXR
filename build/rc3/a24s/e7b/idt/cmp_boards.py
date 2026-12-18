#!/usr/bin/env python3
"""cmp_boards.py A B: compare two .kicad_pcb files modulo UUIDs (every (uuid "...") and (tstamp ...) blanked) and
dates, with GNU diff on the normalised text.  Prints the diff's size, its first hunks, and the zone names that appear
on either side of it.  Exit 0 when the boards are equal modulo UUIDs, 1 otherwise, 2 on an error."""
import os, re, subprocess, sys, tempfile

U = re.compile(r'\((uuid|tstamp) "?[0-9a-fA-F-]{8,}"?\)')
D = re.compile(r'\(date "[^"]*"\)')


def norm(p, out):
    with open(p, encoding="utf-8") as f, open(out, "w", encoding="utf-8") as g:
        for l in f:
            g.write(D.sub('(date "-")', U.sub(r'(\1 -)', l)))


if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(2)
d = tempfile.mkdtemp(prefix="cmpb_")
try:
    na, nb = os.path.join(d, "a"), os.path.join(d, "b")
    norm(sys.argv[1], na)
    norm(sys.argv[2], nb)
    r = subprocess.run(["diff", na, nb], capture_output=True, text=True)
    if r.returncode > 1:
        print("cmp_boards: diff failed: %s" % r.stderr)
        sys.exit(2)
    lines = r.stdout.split("\n")
    only_a = [l for l in lines if l.startswith("< ")]
    only_b = [l for l in lines if l.startswith("> ")]
    hunks = [l for l in lines if l and l[0].isdigit()]
    print("%d hunks: %d lines only in A, %d only in B" % (len(hunks), len(only_a), len(only_b)))
    za = [m.group(1) for l in only_a for m in [re.search(r'\(name "([^"]*)"\)', l)] if m]
    zb = [m.group(1) for l in only_b for m in [re.search(r'\(name "([^"]*)"\)', l)] if m]
    print("names only in A: %s; only in B: %s" % (za or "-", zb or "-"))
    print("\n".join(l[:150] for l in lines[:60]))
    sys.exit(0 if r.returncode == 0 else 1)
finally:
    subprocess.run(["rm", "-rf", "--", d])
