"""Plan both sides of a pedestrian street as one frontage.

A retained tower can already occupy most of a block. Using only footprint
as a limit then leaves the new ground wall well behind the street that
was meant to serve it. Find places where two real buildings can face each
other, and reserve those two sites together before allocating the backs.
The test has no dependence on the lot number or its compass orientation.
"""
from __future__ import annotations

from collections import defaultdict
from math import ceil

import numpy as np
import shapely as s


# Only the four building-led forms compete for street walls. Preserve the
# full outdoor briefs of parks, civic squares, docks and working yards.
SHARES = {'stack': .76, 'arcade': .70, 'row': .59, 'court': .44}


def stretches(d):
    """Unit-length samples with the local normal, including at a bend."""
    for link in d.lanes.links:
        if link.kind not in ('lane','avenue') or link.line.length<5.:
            continue
        # Rigid rotation can put a 50 m line a few ulps over 50. Use
        # the same station count on every bearing, including the endpoints.
        n=ceil(round(link.line.length, 8))
        step=link.line.length/n
        along=(np.arange(n)+.5)*step
        def points(delta):
            return s.get_coordinates(s.line_interpolate_point(
                link.line, np.clip(along+delta,0.,link.line.length)))
        direction=points(.62)-points(-.62)
        normal=direction[:,::-1]*np.array([-1.,1.])
        normal/=np.maximum(np.linalg.norm(normal,axis=1),1.e-6)[:,None]
        yield points(0.), normal, step


def fronts(d, pockets):
    """Measure uninterrupted pairs. Credit only the side we can build.

    The inner probe needs a real wall edge. The second must land far enough
    inside the same foundation to support a tenant. One retained building
    can complete a pair on a street with just one buildable side.
    """
    if d.key not in SHARES or not pockets:
        return {}
    solids=[q.shape for q in pockets]
    saved=len(solids)
    tree=s.STRtree([*solids,d.parcel.keep])
    result=defaultdict(float)
    for center,normal,step in stretches(d):
        offsets=np.array([-4.85,-3.22,3.22,4.85])
        tests=center[:,None,:]+normal[:,None,:]*offsets[None,:,None]
        nearest=np.full(tests.shape[:2],-1,int)
        sample,body=tree.query(s.points(tests.reshape((-1,2))),predicate='within')
        nearest.ravel()[sample]=body
        matched=(nearest[:,0]==nearest[:,1])&(nearest[:,2]==nearest[:,3])
        pairs=nearest[:,1:3].copy()
        pairs[~matched|(pairs[:,0]==pairs[:,1])]=-1
        changes=np.where(np.any(pairs[1:]!=pairs[:-1],axis=1))[0]+1
        for run in np.split(pairs,changes):
            left,right=run[0]
            length=len(run)*step
            if min(left,right)<0 or length<4.43:
                continue
            for index in (left,right):
                if index!=saved:
                    result[int(index)]+=length
    return dict(result)


def priority(d, pockets):
    """Keep a run intact, including both sides of its short returns."""
    pairs=fronts(d,pockets)
    def order(i):
        p=pockets[i]
        return (i not in pairs, -(p.rank+4.2*pairs.get(i,0.)), i)
    return [(pockets[i],pairs.get(i,0.)) for i in sorted(range(len(pockets)),key=order)]


def facing(axis, length, solids, street):
    """Find a run of lettable wall facing another wall across public ground.

    Test along each frontage. A close party wall behind a shop does not
    qualify. A closed service yard away from the walk does not either.
    """
    if length<4.17:
        return False
    half=length*.5-.48
    sample=axis.line(-half,-1.85,half,-1.85)
    public=sample.intersection(street)
    if public.length<min(length*.49,4.):
        return False
    for depth in (4.4,5.9,7.):
        other=axis.line(-half,-depth,half,-depth)
        if other.intersection(solids).length>min(length*.62,5.3):
            return True
    return False

