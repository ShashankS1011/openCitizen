"""Third Bell's trading pennants, suspended from the four faces of the rail pier.

The cloth is a cut and sewn shell on both faces. The drape runs into the
split hem and through the raised type. The gilded sprigs are pinned to it.
"""
from __future__ import annotations

from bisect import bisect_left
from itertools import pairwise
import math

from Tools.site_letters import outline

# Real clearances on the taper in meridian_next_chunk_14. The boundary
# of the girder runs between (2.30, 2.10) and (2.70, 1.90) in plan.
def depth(i, z):
    t=(z+5.21)/11.958
    return (1.15+.20*t) if i%2 else (1.05-.10*t)


def _folds(i):
    tail=1 if i%2 else -1
    # The gathered head remains straight at its pole. Narrow, closely
    # spaced seams and a wider alternating belly below the pin.
    phase=i*1.633
    grid=sorted({s*x for x in (.0,.101,.21,.294,.382,.494,.567,.624,.643,.675) for s in (-1.,1.)})
    profile=[]
    for x in grid:
        u=x/.675
        d=.077+.029*math.cos(13.*x+phase)+.017*math.sin(24.*x-phase)
        if i<2:
            lower=.839+.184*(1.-abs(u))+.026*math.cos(5.*u)+tail*.061*u
        else:
            lower=.836+.207*abs(u)+.025*math.sin(7.*u+phase)
        drift=tail*.078+.022*math.sin(4.*u+phase)
        spread=.019*math.sin(7.*u-phase)
        def p(z,h,slip=.0):
            return x+drift*slip,-depth(i,z)-h,z
        row=[p(2.632,.079), p(2.58,.079), p(2.559,.081),
             p(2.487,.048+d*.48), p(2.371,d*.667+.031),
             p(2.091,.078+.22*spread), p(1.707,.056+d*.372),
             p(1.548,d), p(1.219,d)]
        for slack,rise in ((.36,.091),(.72,.058),(.86,.032),(1.,.0)):
            row.append(p(lower+rise,d+slack*(spread+.045),slack))
        profile.append(row)
    return grid,profile


def _cloth(m, i, rows):
    cloth=m.wine if i<2 else m.indigo
    def rear(v):
        return [(x,y+.006,z) for x,y,z in v]
    def patch(a,b,c,d,slot):
        m.face((a,b,c,d),slot)
        m.face(rear((d,c,b,a)),slot)
    # Share the visible embroidery edges with the neighbouring mantle.
    for x,(a,b) in enumerate(pairwise(rows)):
        for k in range(len(a)-1):
            slot=cloth
            if x in (1,len(rows)-3) or k in (1,10):
                slot=m.brass
            patch(a[k],a[k+1],b[k+1],b[k],slot)
    edge=[*rows[0],*(r[-1] for r in rows[1:]),*reversed(rows[-1][:-1]),
          *(r[0] for r in reversed(rows[1:-1])),rows[0][0]]
    for a,b in pairwise(edge):
        m.face([b,a,*rear([a,b])],cloth)
    # Short paired tufts of turned thread, set into the lower seam.
    for k,row in enumerate(rows[2:-2]):
        x,y,z=row[-1]
        t=.054+.016*math.sin(k*.663+i)
        if k%3==0:
            m.drum(x,y+.001,z,.02,.02,.017,m.brass,n=8)
        for s in (-1.,1.):
            m.beam((x,y+.003,z+.009),(x+s*.013-.011,y-.018,z-t),.012,
                   m.brass if k%3==0 else m.linen,depth=.009)


def _half(poly, u, right):
    row=[]
    for (a,b),(c,d) in pairwise((*poly,poly[0])):
        if (a>=u if right else a<=u):
            row.append((a,b))
        if (a<u<c) or (c<u<a):
            row.append((u,b+(d-b)*(u-a)/(c-a)))
    return row


def _thread(m, i, grid, rows, text):
    """Clip the word into strips, giving it the exact folds of the weave."""
    def point(x,z,thickness):
        k=bisect_left(grid,x)
        t=(x-grid[k-1])/(grid[k]-grid[k-1])
        y=(1.-t)*rows[k-1][7][1]+t*rows[k][7][1]
        return x,y-depth(i,z)+depth(i,1.548)-thickness,z
    vertices,faces=outline(text,1.099,.277 if i<2 else .241)
    points=[(x,z+1.391) for x,z in vertices]
    edges=set()
    for a,b,c in faces:
        for p,q in ((a,b),(b,c),(c,a)):
            if (q,p) in edges:
                edges.remove((q,p))
            else:
                edges.add((p,q))
        tri=[points[a],points[b],points[c]]
        for u in grid:
            if not tri:
                break
            face=_half(tri,u,False)
            if len(face)>2:
                m.face([point(x,z,.004) for x,z in face],m.linen)
            tri=_half(tri,u,True)
    for a,b in sorted(edges):
        (x,y),(u,v)=points[a],points[b]
        path=[(x,y)]+[(t,y+(v-y)*(t-x)/(u-x)) for t in grid if min(x,u)<t<max(x,u)]+[(u,v)]
        if x!=u:
            path.sort(reverse=x>u)
        for p,q in pairwise(path):
            m.face([point(*p,-.002),point(*q,-.002),
                    point(*q,.004),point(*p,.004)],m.linen)


def hang(m,i,badge):
    grid,rows=_folds(i)
    _cloth(m,i,rows)
    _thread(m,i,grid,rows,("TEA","TEA","TRADE","SPICE")[i])
    d=depth(i,2.684)
    m.beam((-.752,-d-.076,2.684),(.752,-d-.076,2.684),.055,m.brass,n=10)
    for x in (-.704,.704):
        m.box(x,-d-.036,2.683,.059,.128,.138,m.bronze,cut=.014)
    for x in (-.59,-.294,.0,.294,.59):
        m.box(x,-d-.076,2.641,.066,.038,.128,m.wine if i<2 else m.indigo,cut=.008)
        m.box(x,-d-.086,2.625,.041,.028,.015,m.brass)
    # The old three-leaf crests sit ahead of the shallow central pleat.
    # A pin through the common stem and two standoffs hold each casting.
    y=-depth(i,2.014)-.146
    badge(m,.0,y,2.014,.393)
    q=m.elevation(.0,y,2.014)
    q.drum(.0,-.162,.001,.027,.027,.037,m.brass,12)
    for x in (-.204,.204):
        q.drum(x,.0,-.047,.039,.039,.089,m.bronze,10)

