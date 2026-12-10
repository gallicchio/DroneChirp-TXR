"""link_walls.py BOARD PIECES_JSON R SLOW_JSON -- (Pod layout agent 22, 2026-12-10) the walls of a closure step: other nets'
copper within R mm (1.2 in the closure steps) of each end of each KiCad link (PIECES_JSON: tools/rc3/kicad_pieces.py
BOARD --json OUT; page mm), by net and layer, classed as box_nets.py does (ground, rail, fast, sense, a planned row of
SLOW_JSON with its stage, or "sig": a router signal net a closure step may rip).  The last line counts the router
signal walls by how many link ends they wall.  KiCad's Python (~/.local/kicad10/AppDir/AppRun python3.11)."""
import os, sys, json, math, collections, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from box_nets import FAST, SENSE
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1]); pcs = json.load(open(sys.argv[2])); R = float(sys.argv[3])
slow = json.load(open(sys.argv[4]))['nets']
def segd(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy or 1e-12; u=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2)); return math.hypot(ax+u*dx-px,ay+u*dy-py)
def cls(s):
    return ("ground" if s=="GND" else "rail" if s.startswith("+") or s.startswith("ISNS_") else
            "fast" if any(f in s for f in FAST) else "sense" if s in SENSE else ("slow:"+str(slow[s].get('stage') or 'plan')) if s in slow else "sig")
tracks = list(b.GetTracks())
allw = collections.Counter()
for net, links in pcs.items():
    own = net
    for link in links:
        for (x, y, desc) in link:
            by = collections.defaultdict(set)
            for t in tracks:
                n = t.GetNetname()
                if n == own or n.split('/')[-1] == 'GND': continue
                if t.GetClass() == 'PCB_VIA':
                    d = math.hypot(mm(t.GetPosition().x)-x, mm(t.GetPosition().y)-y) - mm(t.GetWidth(pcbnew.F_Cu))/2
                    if d < R: by[n.split('/')[-1]].add('via')
                else:
                    a, e = t.GetStart(), t.GetEnd()
                    d = segd(x, y, mm(a.x), mm(a.y), mm(e.x), mm(e.y)) - mm(t.GetWidth())/2
                    if d < R: by[n.split('/')[-1]].add(b.GetLayerName(t.GetLayer()).replace('.Cu', ''))
            print('%-16s (%.2f,%.2f) %s' % (net.split('/')[-1], x, y, desc[:50]))
            for n, v in sorted(by.items()):
                print('      %-22s %-12s %s' % (n, cls(n), ','.join(sorted(v))))
                if cls(n) == 'sig': allw[n] += 1
print('router-signal walls (count of ends):', dict(allw))
