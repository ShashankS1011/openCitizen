"""Fit surveyed street links to the original collision, including kerb edges."""

from __future__ import annotations

import math

import numpy as np

from ..urban_blocks.verify.design import sample_floor, simplify
from ..urban_blocks.verify.geometry import dot
from ..urban_blocks.verify.replay import RADIUS, contact


def smooth_grade(middle):
    """Spread a kerb rise over adjacent stations without sinking the player.

    Each forward and reverse cone bounds the next step. Reject an envelope
    that would move either registered toe. Test support and sweep clearance
    again on the resulting path, including the end-to-end grade changes.
    """
    for route in (middle, middle[::-1]):
        for last, step in zip(route, route[1:]):
            grade = last[2] - .66 * math.dist(last[:2], step[:2])
            if grade > step[2]:
                step[2] = grade


def footprint(scene, points):
    """Lowest foot datum for the player sphere on nearby walkable faces.

    The contact for an oblique step can lie *beside* the route. Compute the
    free tangent on every floor plane, then try each finite triangle edge
    including both ends. The shipping collision sweeps still run separately.
    """
    feet = np.asarray(points, float)
    reach = np.array([RADIUS, RADIUS, .24])
    faces = scene.tri[scene.box(feet.min(0)-reach, feet.max(0)+reach, floor=True)]
    if not len(faces):
        return np.full(len(feet), -np.inf)
    a = faces[:,0]
    u = faces[:,1] - a
    v = faces[:,2] - a
    n = np.cross(u,v)
    norm = np.linalg.norm(n,axis=1)
    xy = feet[:,None,:2] - a[:,:2]
    hit = xy - RADIUS*n[:,:2]/norm[:,None]
    s = (hit[:,:,0]*v[:,1] - hit[:,:,1]*v[:,0]) / n[:,2]
    t = (u[:,0]*hit[:,:,1] - u[:,1]*hit[:,:,0]) / n[:,2]
    z = a[:,2] + s*u[:,2] + t*v[:,2] + RADIUS*(n[:,2]/norm-1.)
    best = np.where((s>=0.) & (t>=0.) & (s+t<=1.), z, -np.inf).max(1)
    for side in range(3):
        start = faces[:,side]
        edge = faces[:,(side+1)%3]-start
        length = np.hypot(edge[:,0], edge[:,1])
        axis = edge[:,:2]/length[:,None]
        grade = edge[:,2]/length
        xy = feet[:,None,:2] - start[:,:2]
        along = dot(xy,axis)
        side_dist = xy[:,:,0]*axis[:,1] - xy[:,:,1]*axis[:,0]
        # In the vertical edge plane the footprint is a smaller circle.
        r2 = RADIUS**2 - side_dist**2
        tangent = along + np.sqrt(np.maximum(0.,r2))*grade/np.hypot(1.,grade)
        at = np.clip(tangent,0.,length)
        h2 = r2 - (at-along)**2
        level = start[:,2]+at*grade+np.sqrt(np.maximum(h2,0.))-RADIUS
        best = np.maximum(best, np.where(h2>=0.,level,-np.inf).max(1))
    return best


def fitted(scene,a,b):
    """Sample a single nominal grade segment and reject real support gaps."""
    length = math.dist(a[:2], b[:2])
    if length < .005:
        return None
    points = np.linspace(a,b,max(5,math.ceil(length/.082))+1)
    heights,_,profile = sample_floor(scene,points)
    if not np.isfinite(heights).all():
        # Extend the *search* around a nominal sloped strip. sample_floor
        # clips the exact XY support intervals as well as the +/-81mm band.
        profiles=[profile]
        for shift in (-.148,.148,-.296,.296):
            h,_,p = sample_floor(scene,points+[0.,0.,shift])
            profiles.append(p)
            heights = np.maximum(heights,h)
        profile = np.concatenate(profiles)
    if not np.isfinite(heights).all():
        return None
    profile = profile[np.argsort(profile[:,0])]
    gaps = np.r_[profile[0,0], profile[1:,0]-np.maximum.accumulate(profile[:,1])[:-1],
                 1.-profile[:,1].max()]
    if gaps.max()*length > .001:
        return None
    points[:,2] = heights
    contact = footprint(scene,points)
    # On the lower side of a step the shoe still has to remain close
    # enough to its floor for the game's ground probe. The capsule has
    # an independent six-centimetre foot margin on both levels.
    points[:,2] = np.minimum(heights+.119, np.maximum(heights,contact)+.006)
    return points[simplify(points[:,2],.005)]


def floor_gaps(scene,points):
    """Intervals without upward support inside the gameplay probe band."""
    for i,(a,b) in enumerate(zip(points,points[1:])):
        # The two +/-81 mm clips together cover -140/+160 mm.
        line = np.array([a,b])
        p = np.concatenate([sample_floor(scene,line+[0.,0.,dz])[2] for dz in (-.059,.079)])
        if not len(p):
            yield i,0.,1.
            continue
        p = p[p[:,0].argsort()]
        start = np.r_[0.,np.maximum.accumulate(p[:,1])]
        end = np.r_[p[:,0],1.]
        for j in np.flatnonzero((end-start)*math.dist(a[:2],b[:2])>.001):
            yield i,start[j],end[j]


def seat(scene,points,first,last):
    """Close a floating stride at a kerb without moving either registered gate.

    The grade envelope and raised paving can lift the short chord immediately
    above a step. Even if both ends pass, the foot may be too high on the low
    side of the riser. Lower only crossing knots and require continuous support
    after rounding. The caller still sweeps the entire player against the scene.
    """
    lo,hi = len(first)-1,len(points)-len(last)
    if (lo>=hi or not np.array_equal(points[:lo+1],first[::-1])
            or not np.array_equal(points[hi:],last)):
        raise ValueError("Crossing no longer follows the entrance")
    gaps = list(floor_gaps(scene,points))
    if not gaps:
        return points
    result = points.copy()
    treads = []
    for i,s,t in gaps:
        a,b = points[i:i+2]
        eps = min(.0001,.05*(t-s))
        probes = np.linspace(a+(b-a)*(s+eps),a+(b-a)*(t-eps),9)
        offsets = contact(scene,probes)
        offset = offsets.min()
        # If a toe is fixed, the movable knot contributes only its
        # interpolation weight at the low side of this clipped interval.
        weight = 1.-t if i+1==hi else s if i==lo else 1.
        if lo < i < hi-1 and -.26 < offset < -.189:
            # At a transverse landing two short risers can share one
            # simplified chord. Preserve the last real contact on the
            # lower tread instead of dragging both endpoints through
            # the adjacent steps. A hole has no finite support to use.
            toe = probes[offsets.argmin()].copy()
            toe[2] += offset + .139
            if min(math.dist(toe[:2],p[:2]) for p in (a,b)) >= .005:
                treads.append((i,toe))
                continue
        if not lo<=i<hi or weight<=0. or not -.05*weight<=offset+.139<0.:
            raise ValueError(("Missing pedestrian surface",i,a,b))
        for j in (i,i+1):
            if lo<j<hi:
                result[j,2] = min(result[j,2],points[j,2]+(offset+.139)/weight)
    for i,toe in reversed(treads):
        result = np.insert(result,i+1,toe,axis=0)
        hi += 1
    middle = result[lo:hi+1]
    for route in (middle,middle[::-1]):
        for prev,nxt in zip(route,route[1:-1]):
            nxt[2] = min(nxt[2],prev[2]+.66*math.dist(prev[:2],nxt[:2]))
    # A very short final chord can lose a few millimetres too much
    # when weighted by the gap fraction next to a fixed gate. Keep the
    # lower grade bound from both registered toes. The full floor check
    # below rejects any remaining unsupported interval after rounding.
    for route in (middle, middle[::-1]):
        for prev,nxt in zip(route,route[1:-1]):
            nxt[2] = max(nxt[2],prev[2]-.74*math.dist(prev[:2],nxt[:2]))
    middle[1:-1,2] = np.round(middle[1:-1,2],5)
    diffs = np.diff(result,axis=0)
    if (abs(diffs[:,2])>.74*np.linalg.norm(diffs[:,:2],axis=1)+.001).any():
        raise ValueError("Kerb correction exceeds grade")
    remaining = next(floor_gaps(scene,result),None)
    if remaining is not None:
        raise ValueError(("Unsupported kerb correction",remaining))
    return result
