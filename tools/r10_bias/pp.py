import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _M = _os.path.dirname(_os.path.dirname(_HERE))
import sys, geo
# pp.py REF x y rot side ...: pads (num, net, centre, box) and courtyard; refs are the real lane's (U851 etc.)
a = sys.argv[1:]
for i in range(0, len(a), 5):
    r, x, y, rot, s = a[i], float(a[i+1]), float(a[i+2]), float(a[i+3]), a[i+4]
    print(r, "court", [round(v, 2) for v in geo.court(r, x, y, rot, s)])
    for num, net, c, b in geo.pads_of(r, x, y, rot, s):
        print("   ", num, net, [round(v, 3) for v in c], [round(v, 2) for v in b])
