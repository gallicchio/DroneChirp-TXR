"""pad_walls.py BOARD R REF.PAD ... -- (Pod layout agent 20, 2026-12-09) other nets' copper within R mm of each named pad, by net and layer (GND left out): what walls a pad on a planned board.  KiCad's Python."""
import sys, pcbnew, math, collections
mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1]); R=float(sys.argv[2])
ob=b.GetBoardEdgesBoundingBox(); OX,OY=mm(ob.GetLeft())+0.05, mm(ob.GetTop())+0.05
def segd(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy or 1e-12; u=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2)); return math.hypot(ax+u*dx-px,ay+u*dy-py)
for spec in sys.argv[3:]:
    ref,num=spec.split('.'); f=b.FindFootprintByReference(ref); p=[q for q in f.Pads() if q.GetNumber()==num][0]
    x,y=mm(p.GetPosition().x),mm(p.GetPosition().y); own=p.GetNetname()
    by=collections.defaultdict(set)
    for t in b.GetTracks():
        n=t.GetNetname().split('/')[-1]
        if t.GetNetname()==own or n=='GND': continue
        if t.GetClass()=='PCB_VIA':
            d=math.hypot(mm(t.GetPosition().x)-x,mm(t.GetPosition().y)-y)
            if d<R: by[n].add('via')
        else:
            a,e=t.GetStart(),t.GetEnd(); d=segd(x,y,mm(a.x),mm(a.y),mm(e.x),mm(e.y))-mm(t.GetWidth())/2
            if d<R: by[n].add(b.GetLayerName(t.GetLayer()).replace('.Cu',''))
    print('%s (%s) at (%.2f, %.2f) %s side %s: %s'%(spec, own.split('/')[-1], x-OX, y-OY, 'B' if f.IsFlipped() else 'F', '', '; '.join('%s[%s]'%(n,','.join(sorted(v))) for n,v in sorted(by.items()))))
