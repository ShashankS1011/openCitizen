"""Build occupied ground by subtracting circulation and daylight from the lot.

The lattice belongs to the architecture. It regulates room depth, beam spans
and wall returns. It does not determine street positions or the old buildings.
Several adjoining rooms can share a single irregular foundation across a lane.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from math import floor,ceil

import numpy as np
from scipy import ndimage
import shapely as s

from .commons import inside,lattice
from . import shop_streets
from .promenade import join,parts,containing
from ..urban_blocks.plans import Axis,edges,clean,union,contour
from ..quarters.wards import unit


@dataclass(frozen=True)
class Island:
    shape:object
    shade:object
    rank:float
    roof:bool=False

    @property
    def area(self):return self.shape.area


def opening(a,w,d=None):
    return ndimage.binary_opening(a,np.ones((w,d or w),bool))


def remove_steps(support, narrow=False):
    """Close one metre wall rebates only where the complete bay still fits."""
    a=opening(support,6,8)|opening(support,8,6)|opening(support,10,5)|opening(support,5,10)
    if narrow:
        a |= opening(support,4,6) | opening(support,6,4)
    # A one-metre void pinched between two bodies makes an unusable slot.
    # Give the missing width back to the street along the shorter wall.
    blocked=~a
    xx=opening(blocked,1,3)
    yy=opening(blocked,3,1)
    slit=(~xx|~yy)&blocked
    test=a&~ndimage.binary_dilation(slit,iterations=1)
    if narrow:
        return opening(test,4,6)|opening(test,6,4)
    return opening(test,5,7)|opening(test,7,5)


def patches(a,x,y):
    """Build maximal horizontal runs. The topological union includes any holes."""
    row,col=np.nonzero(np.diff(np.pad(a,((0,0),(1,1))),axis=1))
    if not len(col):return s.Polygon()
    y0=y[row[::2],0]
    x0=x[0,col[::2]]
    x1=x[0,col[1::2]-1]
    return clean(s.union_all(s.box(x0-.5,y0-.5,x1+.5,y0+.5)))


def fair(g,available,tolerance=1.08):
    """Join short returns into real diagonal walls, inside the surveyed volume."""
    for eps in (tolerance,.91,.73,.57):
        q=clean(g.simplify(eps,preserve_topology=True))
        if not q.is_empty and q.is_valid and available.covers(q):
            return q
    return g


def castable(mask,step=.5):
    """Test the entire square, including thin geometry between sample points."""
    if mask.is_empty:return s.Polygon()
    x,y=lattice(mask.bounds,1.)
    # A conservative half-diagonal distinguishes the broad interior. Refine
    # boundary cells against the actual mesh envelope.
    core=inside(mask.buffer(-.711,quad_segs=3),x,y)
    boundary=inside(mask,x,y)&~core
    a,b=x[boundary],y[boundary]
    core[boundary]=s.covers(mask,s.box(a-step,b-step,a+step,b+step))
    return x,y,core


def bare(d):
    p=d.parcel
    # Vertical separation above the designated alley is permitted. All
    # ground supports must carry load, and must miss door and traffic sweeps.
    narrow = d.key in shop_streets.SHARES
    void=join([d.lanes.walk.buffer(.18 if narrow else .43,quad_segs=3),d.hub.buffer(.64,quad_segs=3),
               *(l.buffer(1.62,quad_segs=3) for _,l in d.original)])
    site=d.site
    envelope=p.loose.intersection(p.overhead).intersection(site.ground)
    room=envelope.difference(void)
    if room.is_empty or room.area<39:return s.Polygon()
    x,y,good=castable(room)
    # Bring a primary wall close to an active shop street. Thin, leftover
    # strips are used later for thresholds and planting.
    built=patches(remove_steps(good,narrow),x,y)
    trim=envelope.buffer(-.008,quad_segs=2).difference(
        d.frontage.buffer(.023,quad_segs=2))
    return union(fair(section,trim)for section in parts(built))


def score(d,shape):
    frontage=shape.boundary.intersection(d.frontage.buffer(4.,quad_segs=3)).length
    attached=shape.boundary.intersection(d.parcel.keep.buffer(4.,quad_segs=3)).length
    return ((.88*frontage+.30*attached+shape.area**.65)*
            (1.+.11/(1.+shape.distance(d.hub)/6.)))


def ordered(d):
    space=bare(d)
    pockets=[]
    for g in parts(space):
        if g.area<46:continue
        # Keep corners planar where adjacent wings touch. Determine the
        # usable cantilever from the height band, not the ground footprint.
        ledge=contour(g,3.32).intersection(d.parcel.overhead.buffer(-.42,quad_segs=2))
        ledge=ledge.difference(d.hub.buffer(-.55,quad_segs=2))
        pockets.append(Island(g,ledge,score(d,g)))
    return sorted(pockets,key=lambda x:(-x.rank,x.shape.bounds))


def trim(d,g,limit):
    """Hold one coherent occupied end instead of shaving every street edge."""
    if g.area<=limit*1.15:return g
    a,b,u,v=g.bounds
    variants=[]
    for j,(x,y) in enumerate(((a,u),(b,v))):
        length=round(y-x)
        if length<8:continue
        for end in (0,1):
            lo,hi=5,length
            while hi-lo>1:
                mid=(lo+hi)//2
                i,k=(x,x+mid)if not end else (y-mid,y)
                f=g.intersection(s.box(i,b-1,k,v+1) if j==0 else s.box(a-1,i,u+1,k))
                if f.area<limit:lo=mid
                else:hi=mid
            selected=max(parts(f),key=lambda h:h.area,default=None)
            if selected is None or selected.area<32:continue
            decision=clean(contour(contour(selected,-2.42),2.42).intersection(selected))
            for group in parts(decision):
                if group.area>34:
                    variants.append((score(d,group)/(1.+abs(group.area-limit)/max(limit,1.)),group))
    return max(variants,key=lambda a:a[0])[1] if variants else s.Polygon()


def frontage(d,body,others):
    """Reachable length of wall that can address a shop or workshop."""
    route=d.site.main.difference(union((body,others)).buffer(.94,quad_segs=4))
    live=containing(route,d.heart.coords[0])
    s.prepare(live)
    length=0.
    for a,w in edges(body):
        if w<4.15:continue
        line=a.line(-w*.5,-1.44,w*.5,-1.44)
        if not live.intersects(line):continue
        run=line.intersection(live).length
        if run>=3.6:length+=run
    return length


def recess(d,wing,others):
    """Return a long street around a retained building where the turn fits.

    The outside of the upper gallery can stay put when its ground floor
    recedes. The resulting covered lane shares both party lines. It earns
    the lost floor area only if there is useful, reachable frontage on it.
    """
    g=wing.shape
    hosts=d.parcel.keep
    if g.area<214. or hosts.is_empty or g.distance(hosts)>3.13:return wing
    old=frontage(d,g,others)
    if old>g.length*.64:return wing
    best=wing
    benefit=7.
    for offset in (3.74,4.79):
        buffer=hosts.buffer(offset,join_style='mitre',mitre_limit=1.57)
        shape=clean(g.difference(buffer))
        if shape.area<g.area*.66:continue
        inner=contour(shape,-2.05)
        if inner.is_empty:continue
        alt=clean(contour(inner,2.05).intersection(shape))
        alt=max(parts(alt),key=lambda v:v.area,default=s.Polygon())
        if alt.area<g.area*.67:continue
        active=frontage(d,alt,others)
        value=active-old-.052*(g.area-alt.area)
        if value<benefit:continue
        ledge=clean(contour(alt,3.22).intersection(wing.shade))
        best=Island(alt,ledge,wing.rank)
        benefit=value
    return best


def sweep(d):
    """Choose buildable islands together, with more land held open around a square."""
    if d.key=='edge':return []
    p=d.parcel
    area=d.site.plot.area
    target=max(d.form.street,d.brief['target'])
    remaining=max(area*target-p.keep.area,.084*d.site.free.area)
    pockets=ordered(d)
    # Keep a local street allowance even when the inherited tower uses
    # the whole urban target. Public courts stay open by construction.
    if d.key in shop_streets.SHARES:
        share=shop_streets.SHARES[d.key]
        remaining=max(remaining, share*sum(q.area for q in pockets))
    outline=[]
    for pocket,paired in shop_streets.priority(d,pockets):
        if not paired and remaining<44.:break
        g=pocket.shape if paired else trim(d,pocket.shape,remaining)
        if not g.is_empty and not pocket.shape.buffer(.002).covers(g):continue
        if g.is_empty:continue
        if any(g.distance(item.shape)<2.7 for item in outline):
            continue
        remaining-=g.area
        shade=contour(g,3.18).intersection(pocket.shade)
        outline.append(Island(g,shade,pocket.rank))
    return [recess(d,q,union(item.shape for item in outline if item is not q))for q in outline]
