# Copper clearing for the mains zone (both sides) + the four isolation slots, 2 mm flat end mill.
import json,math,sys
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
D=0.15; T=2.0; W,H=162.0,118.0; X1=52.4; PIN=(-2.75,57.0)
G=json.load(open('geom.json'))
def polys(g): return [] if g.is_empty else [p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>1e-4]
def region(L):
    cu=unary_union([Polygon(p).buffer(0) for p in G[L]]); keep=[cu,Point(PIN).buffer(5.2)]
    return box(-1.2,-1.2,X1,H+1.2),cu,unary_union(keep)
def program(L,back):
    R,cu,keep=region(L)
    edge=R.buffer(0).difference(Point(0,0).buffer(0.0001))
    A=box(-1.2+0,-1.2,X1-1.0,H+1.2)                                   # tool-centre limits (kerf stops at the pour)
    cen=A.difference(keep.buffer(T/2+0.1,quad_segs=24)); loops=[]
    c=cen
    while not c.is_empty:
        for p in polys(c): loops.append(list(p.exterior.coords)); loops += [list(i.coords) for i in p.interiors]
        c=c.buffer(-0.95)
    nar=A.difference(keep.buffer(T/2-0.012,quad_segs=24)).difference(cen.buffer(0.13))     # 2.0 mm gaps: one pass down the middle
    for p in polys(nar): loops.append(list(p.exterior.coords)); loops += [list(i.coords) for i in p.interiors]
    loops=[list(LineString(l).simplify(0.004).coords) for l in loops]
    K=unary_union([LineString(l).buffer(T/2) for l in loops]); left=R.intersection(box(0,0,W,H)).difference(cu.buffer(0.2)).difference(K)
    hit=K.intersection(cu).area
    # greedy order, keeping each loop closed and starting at its nearest vertex
    out=[];pos=(0,0);todo=loops[:]
    while todo:
        b=min(((math.dist(pos,q),i,j) for i,l in enumerate(todo) for j,q in enumerate(l[:-1])),key=lambda z:z[0]); l=todo.pop(b[1]); l=l[b[2]:-1]+l[:b[2]+1]; out.append(l); pos=l[-1]
    m=(lambda x:W-x) if back else (lambda x:x)
    n=head(f'Clear mains copper ({"back" if back else "front"}), 2 mm flat end mill, {D} mm deep'); 
    for l in out:
        n+=[f'G0 X{m(l[0][0]):.3f} Y{l[0][1]:.3f}','G1 Z0.200 F180','G1 Z%.3f F100'%-D]+[f'G1 X{m(x):.3f} Y{y:.3f} F550' for x,y in l[1:]]+['G0 Z2.000']
    ln=sum(LineString(l).length for l in out)
    fl=[p for p in polys(left) if p.area>0.02]
    print(L,'loops',len(out),'mm',round(ln),'min',round(ln/550,1),'| copper touched mm2',round(hit,3),'| left uncleared:',len(fl),round(sum(p.area for p in fl),2),[(round(p.area,2),[round(v,1) for v in p.bounds]) for p in sorted(fl,key=lambda p:-p.area)[:8]])
    return '\n'.join(n+tail())+'\n',K
def head(t): return [f'; {t}','G21','G90','G94','G0 Z10.000','M5','T1 M6','M3 S12000','G4 P1','G0 Z2.000']
def tail(): return ['G0 Z10.000','M5','M30']
f,KF=program('F',False); b,KB=program('B',True); open('clear-front.nc','w').write(f); open('clear-back.nc','w').write(b)
n=head('Isolation slots from the back, 2 mm flat end mill, ramped')
for y0,y1 in ((3,25),(30,56),(61,88),(92,114)):
    x=W-47; ys=[y0,y1]; z=0.0; i=0
    n+=[f'G0 X{x:.3f} Y{y0:.3f}','G1 Z0.000 F180']
    while z>-1.8: z=max(-1.8,z-0.2); i^=1; n.append(f'G1 X{x:.3f} Y{ys[i]:.3f} Z{z:.3f} F450')
    i^=1; n+= [f'G1 X{x:.3f} Y{ys[i]:.3f} F550','G0 Z2.000']
open('slots-back.nc','w').write('\n'.join(n+tail())+'\n')
