"""Look across a real grade-checked lane for a pair of opposing wall patches."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from math import ceil, floor, log

import numpy as np

from ...quarters.wards import unit
from .frame import LENGTHS, Span, Anchor

LIFTS = (5.27,5.77,6.39,6.98,7.68,8.42,9.49,10.43,11.66)
OFFSETS = np.radians([0.,17.,-17.,32.,-32.])
# What a ward hangs over its alleys, by trade. Washing goes wherever people
# live above the shop, nets and tubes where they work.
WEIGHTS = {
    "lantern": {"hem": 7.0, "loom": 4.0, "sail": 1.0},
    "terrace": {"brise": 4.0, "hem": 2.0, "pearl": 2.0, "loom": 1.0},
    "bazaar": {"sail": 5.0, "hem": 4.0, "loom": 4.0},
    "kitchen": {"loom": 7.0, "hem": 2.0, "sail": 2.0},
    "pottery": {"sail": 5.0, "hem": 4.0, "loom": 2.0},
    "after": {"loom": 8.0, "hem": 2.0, "duct": 1.0},
    "spark": {"loom": 7.0, "duct": 2.0, "hem": 1.0},
    "council": {"brise": 7.0, "pearl": 3.0},
    "bourse": {"brise": 8.0, "pearl": 2.0},
    "quay": {"pearl": 6.0, "sail": 3.0, "brise": 2.0},
    "pier": {"pearl": 5.0, "hem": 3.0, "sail": 3.0},
    "tackle": {"duct": 4.0, "hem": 4.0, "sail": 1.5, "loom": 1.0},
    "freight": {"duct": 7.0, "sail": 1.0, "loom": 1.0},
    "hangar": {"duct": 7.0, "sail": 1.5},
    "works": {"duct": 7.0, "hem": 1.5, "loom": 1.0},
    "kiln": {"duct": 6.0, "hem": 3.0},
}
HOMES = (
    "townhouse", "apartment", "residential", "_loft", "tenement", "_flats",
    "townhomes", "workers_block", "th01_house",
)


def material(edition, a, b, houses):
    """Styles in order of preference. One lane keeps one identity."""
    chance = dict(WEIGHTS[edition.profile.trade])
    if "hem" in chance:
        chance["hem"] *= 2.0 if houses.intersection((a, b)) else 0.6
        chance["hem"] *= 1.35 - 0.7 * edition.mood.wealth
    seed = edition.block, min(a, b), max(a, b)
    return sorted(chance, key=lambda k: -log(max(1.0e-12, unit(seed, k, "tension"))) / chance[k])


def samples(routes):
    """At most 2 m apart, witnessed by the exact path segment below each."""
    bins=defaultdict(list)
    for kind,_,points in routes:
        if kind not in ("lane","through"):
            continue
        points = np.asarray(points)
        dist = np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)
        total = dist.sum()
        if total < 3.75:
            continue
        for a,b,d in zip(points,points[1:],dist):
            if d < 1.15 or abs(b[2]-a[2])>.105*d:
                continue
            parts = ceil(d/1.92)
            nx,ny=(a[1]-b[1])/d,(b[0]-a[0])/d
            grade = min(d,20.)+.49*min(total,32.)
            for j in range(parts):
                x,y,z = a+(j+.5)/parts*(b-a)
                bins[round(float(z),1)].append((x,y,z,nx,ny,grade))
    for height,tests in sorted(bins.items()):
        p = np.asarray(tests)
        x,y = p[:,3:4],p[:,4:5]
        c,t = np.cos(OFFSETS),np.sin(OFFSETS)
        r = np.repeat(p,len(c),axis=0)
        r[:,3] = (x*c-y*t).ravel()
        r[:,4] = (y*c+x*t).ravel()
        r[:,5] -= np.tile(np.abs(OFFSETS)*4.2,len(p))
        yield height,r


def _cast(points, strips):
    """Nearest forward and reverse intersections with usable support intervals."""
    nx,ny,depth,low,high,address = strips.T
    px,py,pz,dx,dy,priority = points.T
    dot = dx[:,None]*nx + dy[:,None]*ny
    t = depth - px[:,None]*nx - py[:,None]*ny
    mask = ((np.abs(dot) >= .852) & (t <= -.86) & (t >= -14.85))
    j,k = np.nonzero(mask)
    if not len(j):
        return
    side = t[j,k]/dot[j,k]
    x = px[j] + dx[j]*side
    y = py[j] + dy[j]*side
    v = y*nx[k]-x*ny[k]
    valid = (low[k]<=v) & (v<=high[k]) & (abs(side)>=1.03)
    if not valid.any():
        return
    j,k,side = j[valid],k[valid],side[valid]
    # Group before sorting. Rows without a wall on *both* sides get no chord.
    groups = j*2 + (side>0)
    idx = np.lexsort((abs(side),groups))
    picks = idx[np.r_[True,np.diff(groups[idx])!=0]]
    pairs = np.flatnonzero(np.diff(j[picks]) == 0)
    if not len(pairs):
        return
    i0,i1=picks[pairs],picks[pairs+1]
    wall0,wall1=k[i0],k[i1]
    ray=j[i0]
    wide = side[i1]-side[i0]
    good = ((address[wall0]!=address[wall1]) & (wide>=3.65) & (wide<=16.43))
    score = (priority[ray] - .68*abs(wide-7.4) - .48*abs(side[i0]+side[i1])
             + 8.*(dot[ray,wall0]-dot[ray,wall1]-2.))
    for i in np.flatnonzero(good):
        r=ray[i]
        a,b=wall0[i],wall1[i]
        yield (float(score[i]),int(address[a]),int(address[b]),r,
               (a,float(side[i0[i]])),(b,float(side[i1[i]])))


def _anchor(point, row, d, address):
    return Anchor(address,float(point[0]+point[3]*d),float(point[1]+point[4]*d),
                  float(row[0]),float(row[1]))


def candidates(edition, routes, homes, sections, *, limit=30):
    """Rank by path, angle and width. Keep alternate heights, gaps and blocks."""
    if len(homes)<2:
        return []
    houses={h.address for h in homes if any(w in h.key for w in HOMES)}
    styles={}
    best={}
    for ground,tests in samples(routes):
        for rise in LIFTS:
            z = round(ground+rise,5)
            rows = [r for h in homes if (r:=sections.section(h,z)) is not None]
            if len(rows)<2:
                continue
            slots = np.concatenate(rows)
            for start in range(0,len(tests),300):
                batch = tests[start:start+300]
                for score,a,b,i,v0,v1 in _cast(batch,slots):
                    p = batch[i]
                    rank=score-1.57*abs(rise-5.97)
                    key=(min(a,b),max(a,b),floor(p[0]*.5),floor(p[1]*.5),floor(rise))
                    if key in best and rank<=best[key][0]:
                        continue
                    left = _anchor(p,slots[v0[0]],v0[1],a)
                    right = _anchor(p,slots[v1[0]],v1[1],b)
                    if (a,b) not in styles:
                        styles[a,b]=material(edition,a,b,houses)
                    span=Span(edition.block,left,right,z,tuple(map(float,p[:3])),"")
                    if any(span.length in LENGTHS[k] for k in styles[a,b]):
                        best[key]=(rank,span)
    offered=[]
    used=defaultdict(int)
    for rank,span in sorted(best.values(),key=lambda row:-row[0]):
        key = tuple(sorted((span.a.address,span.b.address)))
        group = ("place", *(floor(v/4.) for v in span.centre))
        merit=rank-used[key]*1.15-used[group]*3.66
        used[key]+=1
        used[group]+=1
        offered.append((merit,span))
    offered.sort(key=lambda row:-row[0])
    rows=[]
    for merit,span in offered[:limit]:
        order = [k for k in styles[span.a.address,span.b.address] if span.length in LENGTHS[k]]
        # Every fourth hanger or so breaks the rhythm of its lane.
        if len(order)>1 and unit(edition.block,span.a.address,round(span.centre[0]),round(span.centre[1]),"break")>.74:
            order[:2] = order[1::-1]
        for i,style in enumerate(order[:3]):
            rows.append((merit-2.4*i,replace(span,style=style)))
    return rows
