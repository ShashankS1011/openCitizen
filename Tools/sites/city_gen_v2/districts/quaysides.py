"""Find exposed retaining walls between real, differently graded streets.

All dimensions are local metres. A supported wall needs both the original
vertical collision face and a walkable floor on the low side. The projection
of an existing landing, ramp or step takes precedence over a fitting.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, hypot

import numpy as np
import shapely as s

from ..urban_blocks.plans import Axis, edges


@dataclass(frozen=True)
class Run:
    axis: Axis
    length: float
    # Drop from the wall coping to the lower street at each joint.
    drops: tuple[float, ...]


def sections(runs):
    """Bundle adjacent walls without putting a lamp outside its mesh's local envelope.

    A whole quay may be over 210 m square. Retain the lot origin on
    smaller parcels. Divide oversize runs only at existing panel seams.
    All wall coordinates remain in the lot frame until the mesh is cast.
    """
    def segments():
        for run in runs:
            n = len(run.drops)-1
            pitch = run.length/n
            size = max(1, int(190/pitch))
            for i in range(0, n, size):
                j = min(i+size, n)
                if j-i == n:
                    yield run
                else:
                    axis = run.axis.subframe((i+j-n)*pitch*.5,0.)
                    yield Run(axis,(j-i)*pitch,run.drops[i:j+1])

    def origin(points):
        # Keep several metres spare for the coping, backing and vertical
        # offsets under the 20,000 square metre fixture distance check.
        if max(hypot(x,y) for x,y in points) <= 137:
            return Axis(0.,0.,0.)
        xs,ys = zip(*points)
        x,y = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
        if max(hypot(a-x,b-y) for a,b in points) <= 137:
            return Axis(x,y,0.)
        return None

    group, ends = [], []
    for run in segments():
        pair = [run.axis.xy(t*run.length,0.) for t in (-.5,.5)]
        if group and origin(ends+pair) is None:
            yield origin(ends),group
            group, ends = [], []
        group.append(run)
        ends.extend(pair)
    if group:
        yield origin(ends),group


def intersections(t, x, y):
    """Highest upward contact below the coping on each plumb line."""
    if not len(t):
        return np.full_like(x, -np.inf)
    a, b, c = t[:,0], t[:,1]-t[:,0], t[:,2]-t[:,0]
    cross = np.cross(b,c)
    use = cross[:, 2] > .67 * np.linalg.norm(cross,axis=1)
    if not use.any():
        return np.full_like(x,-np.inf)
    a, b, c, nz = (q[use] for q in (a,b,c,cross[:,2]))
    dx, dy = x[:,None]-a[:,0], y-a[:,1]
    u, v = (dx*c[:,1]-dy*c[:,0])/nz, (dy*b[:,0]-dx*b[:,1])/nz
    z = a[:,2]+u*b[:,2]+v*c[:,2]
    valid = (u>=-.00001) & (v>=-.00001) & (u+v<=1.00001) & (z<.47)
    return np.where(valid,z,-np.inf).max(axis=1)


def panels(t, span):
    """Work in the vertical frame of a single straight terrace edge."""
    if span<3.8:
        return
    x,y,z = t.transpose(2,0,1)
    face = (np.abs(y).max(axis=1)<.014) & (z.max(axis=1)>=-.012) & (z.min(axis=1)<-1.2)
    if not face.any():
        return
    # Atop a sloping pavement the lower joint follows the grade. The
    # maximum projection is 18 cm, inside the 19 cm coping above.
    wall = s.union_all(s.polygons(t[face][:,:,[0,2]]),grid_size=.002)
    s.prepare(wall)
    n = ceil((span-.44)/.27)
    at = np.linspace(.22-span/2,span/2-.22,n+1)
    floor = (x.min(1)<span/2) & (x.max(1)>-span/2)
    floor &= (y.max(1)>=-1.46) & (y.min(1)<=-.35) & (z.min(1)<.47)
    low = t[floor]
    near = intersections(low,at,-.36)
    far = intersections(low,at,-1.37)
    present = np.isfinite(near) & np.isfinite(far)
    through = np.abs(np.subtract(near,far,where=present,out=np.zeros_like(near))) < .22
    valid = present & through & (near< -1.28) & (near>=-7.6)
    # Clip back before every access stair and any riser that is too tall
    # to be part of a continuous pavement, even on a descending road.
    steps = np.flatnonzero(valid[1:] & valid[:-1])
    edges_ok = np.zeros(n,dtype=bool)
    edges_ok[steps] = np.abs(near[steps]-near[steps+1]) < .10
    cuts = np.flatnonzero(np.diff(np.r_[False,edges_ok,False])).reshape(-1,2)
    for i,j in cuts:
        lo, hi = at[i]+.075, at[j]-.075
        length = hi-lo
        if length<3.1:
            continue
        joints = np.linspace(lo,hi,1+max(1,round(length/3.83)))
        # In case a shallow piece of curved kerb falls between two joints,
        # always leave a continuous shadow gap above the lower street.
        pavement = np.maximum(near[i:j+1],far[i:j+1])
        sampled = np.interp(joints,at[i:j+1],pavement)
        miss = np.max(pavement-np.interp(at[i:j+1],joints,sampled))
        depth = -sampled - max(.12,.08+miss)
        if depth.min()<1.09 or not wall.covers(s.box(lo,-depth.max(),hi,-.04)):
            continue
        yield (lo+hi)*.5,length,tuple(map(float,depth))


def survey(plot,datum,triangles):
    if not len(triangles):
        return
    # Do not fit a rail hung above open water or bridge two different walls.
    low, high = triangles.min(axis=1), triangles.max(axis=1)
    for frame, length in edges(plot):
        if length<3.8:
            continue
        x0, y0, x1, y1 = frame.box(-length/2,-1.6,length/2,.04).bounds
        keep = (low[:,0]<=x1) & (high[:,0]>=x0) & (low[:,1]<=y1) & (high[:,1]>=y0)
        keep &= (low[:,2]<datum+.42) & (high[:,2]>datum-8.)
        if not keep.any():
            continue
        c, u = frame.rotation
        local = (triangles[keep] - [frame.x,frame.y,datum]) @ np.array([[c,-u,0.],[u,c,0.],[0.,0.,1.]])
        for x,n,h in panels(local,length):
            yield Run(frame.subframe(x,0.),n,h)


def assess(block):
    """Register the fitting in the same frame as the lot foundation mesh."""
    plot = block.site_plot
    t = block.atlas.chunks.faces(plot.buffer(1.65,quad_segs=2))
    for run in survey(plot,block.z,t):
        p = block.local(s.Point(run.axis.x,run.axis.y))
        q = Axis(p.x,p.y,(run.axis.angle-block.axis.angle+180.)%360.-180.)
        yield Run(q,run.length,run.drops)
