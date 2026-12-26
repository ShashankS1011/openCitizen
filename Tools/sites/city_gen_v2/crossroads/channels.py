"""Draw the fitted letter channels and rolled sections in the face's own XY plane.

Lengths in metres. A word is a set of closed individual castings. Its local
+Z is the outward face normal. Rings are shared through the body, ferrule
and opal shoulder, including every counter. No sign surface or font file.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import pairwise
import math

import numpy as np
from scipy.spatial import Delaunay

from Tools.site_letters import outline
from Tools.sites.city_gen_v2 import quiet_signs


# Original capitals for this building. One cap is 100 units. An extra pair
# on a knot specifies a quadratic control. Secondary contours are counters.
# The cut foot, dipped middle bar and open shoulders follow the cornice.
CAST = {
    "A": (((0,0), (18,0), (26,20), (66,20), (74,0), (93,0), (52,100), (41,100)),
          ((32,35), (46,73), (60,35))),
    "R": (((0,0), (16,0), (16,35), (41,35), (68,0), (88,0),
           (59,37), (82,42,82,68), (82,100,46,100), (0,100)),
          ((16,50), (16,85), (45,85), (65,85,65,68), (65,50,45,50))),
    "D": (((0,0), (37,0), (87,0,87,49), (87,100,37,100), (0,100)),
          ((16,15), (16,85), (35,85), (70,85,70,50), (70,15,35,15))),
    "E": (((0,0), (74,0), (74,15), (16,15), (16,43), (57,43),
           (64,58), (16,58), (16,85), (73,85), (73,100), (0,100)),),
    "N": (((0,0), (16,0), (16,71), (70,0), (85,0), (85,100),
           (69,100), (69,29), (15,100), (0,100)),),
    "L": (((0,0), (65,0), (72,15), (16,15), (16,100), (0,100)),),
    "I": (((0,0), (16,0), (16,100), (0,100)),),
    "B": (((0,0), (50,0), (83,0,83,28), (83,44,69,52),
           (79,60,79,73), (79,100,46,100), (0,100)),
          ((16,15), (16,43), (48,43), (66,43,66,29), (66,15,49,15)),
          ((16,58), (16,85), (45,85), (62,85,62,72), (62,58,45,58))),
    "Y": (((36,0), (52,0), (52,40), (89,100), (70,100), (44,58),
           (18,100), (0,100), (36,40)),),
    "1": (((28,0), (49,0), (49,100), (34,100), (0,79), (0,59), (28,74)),),
    "4": (((53,0), (72,0), (72,20), (86,20), (86,37), (72,37),
           (72,100), (54,100), (0,34), (0,20), (53,20)),
          ((25,37), (53,72), (53,37))),
    # Third Bell. A long curved T crosspiece and E foot sweep toward
    # the uphill approach. Cast these again on the other side of the stem.
    "t": (((38,0), (55,6), (55,81), (76,81,92,72), (87,96),
           (45,105,5,96), (0,72), (18,81,38,81)),),
    "e": (((0,3), (44,-4,81,6), (86,28), (58,16,18,18),
           (18,44), (57,44), (68,60), (18,60), (18,82),
           (56,84,82,73), (77,95), (41,104,0,96)),),
    "a": (((0,0), (21,4), (27,23), (61,23), (67,4), (88,0),
           (52,99), (44,104,36,99)),
          ((32,39), (44,74), (56,39)))
}


def area(r):
    x, y = r.T
    return np.sum(x*np.roll(y, -1) - y*np.roll(x, -1))


def _loop(knots, outside, quality):
    row = []
    for k in knots:
        if len(k)==2:
            row.append(k)
        else:
            a,b = row[-1]
            x,y,u,v = k
            for i in range(1, quality+1):
                t = i/quality
                s = 1-t
                row.append((s*s*a+2*s*t*x+t*t*u, s*s*b+2*s*t*y+t*t*v))
    r = np.asarray(row, dtype=float)*.01
    return r if (area(r)>0)==outside else r[::-1].copy()


def _bevel(r):
    # Intersect adjacent side planes, clamping mitres at acute terminals.
    d = np.roll(r, -1, axis=0)-r
    n = d[:,::-1] * (1., -1.) / np.linalg.norm(d, axis=1)[:,None]
    m = (n+np.roll(n, 1, axis=0))*.5
    return m / np.maximum(.405, (m*m).sum(axis=1))[:,None]


def _triangles(rings):
    # Split long boundary segments that would otherwise lose a corner in
    # a Delaunay cap. Parity preserves the A and both chambers of the B.
    for _ in range(8):
        xy = np.concatenate(rings)
        faces = Delaunay(xy).simplices
        edges = {tuple(sorted(edge)) for tri in faces
                 for edge in pairwise((*tri, tri[0]))}
        n = 0
        new = []
        for r in rings:
            row = []
            for j,a in enumerate(r):
                k = n + (j+1)%len(r)
                row.append(a)
                if tuple(sorted((n+j, k))) not in edges:
                    row.append(.5*(a+xy[k]))
            n += len(r)
            new.append(np.asarray(row))
        if sum(map(len, new)) == len(xy):
            break
        rings = new
    else:
        raise ValueError("Unsupported casting edge")
    x,y = xy[faces].mean(axis=1).T
    mask = np.zeros(len(x), dtype=bool)
    for r in rings:
        for (a,b),(c,d) in pairwise((*r, r[0])):
            if b!=d:
                mask ^= ((b>y)!=(d>y)) & (x < (c-a)*(y-b)/(d-b)+a)
    faces = faces[mask]
    if abs(sum(area(t) for t in xy[faces]) - sum(map(area,rings)))>1.e-8:
        raise ValueError("Open letter face")
    return rings, faces


@lru_cache(None)
def _shape(key, quality):
    rings, faces = _triangles([_loop(k, i==0, quality) for i,k in enumerate(CAST[key])])
    xy = np.concatenate(rings)
    bevel = np.concatenate([_bevel(r) for r in rings])
    width = np.ptp(xy[:,0])
    xy -= ((xy[:,0].min()+xy[:,0].max())*.5,.5)
    edges = []
    n = 0
    for ring in rings:
        edges.extend((n+j,n+(j+1)%len(ring)) for j in range(len(ring)))
        n += len(ring)
    return xy, bevel, faces, edges, width


def _shell(m, rows, faces, edges, slots):
    # Oriented data in the local face plane. The inner lip is part of
    # the metal, so there are no duplicated surfaces below the glass.
    for a,b,c in faces:
        m.face((rows[0][c], rows[0][b], rows[0][a]), slots[0])
        m.face((rows[-1][a], rows[-1][b], rows[-1][c]), slots[-1])
    for slot, front, back in zip(slots, rows[1:], rows):
        for a,b in edges:
            m.face((back[a], back[b], front[b], front[a]), slot)


def set_type(m, title, width, height, relief, track=.21, blank=.68,
             *, edge=None, rim=None, face=None, swell=.047, quality=4, aspect=1.):
    """Set a measured row on a rail. Return the actual outer width."""
    letters = []
    start = 0.
    for ch in title:
        if ch==" ":
            start += blank
            continue
        shape = _shape(ch, quality)
        letters.append((start+shape[-1]*.5, shape))
        start += shape[-1]+track
    span = (start-track)*aspect
    scale = min(height, width/(span+2.4*swell))
    slots = (m.black if edge is None else edge,
             m.brass if rim is None else rim,
             m.bronze, m.white if face is None else face)
    for center,(xy, bevel, faces, edges, _) in letters:
        p = xy+(center, .0)
        rows = []
        for z,w in ((.0,1.),(.61,1.),(.78,.6),(.84,.0),(1.,.0)):
            r = ((p+bevel*(swell*w))*(aspect,1.)-(span*.5,.0))*scale
            rows.append([(x,y,z*relief) for x,y in r.tolist()])
        _shell(m, rows, faces, edges, slots)
    return (span+2*swell)*scale


def legend(m, title, width, height, depth, face, side=None):
    """The city's small type, closed with metal returns on its own channel."""
    if quiet_signs.replaces(title, width, height):
        # A slim plate seated on the rails which carried the channel letters.
        return quiet_signs.on(m, title, width, height, min(depth, .04), face, look="enamel")
    pts, faces = outline(title, width, height)
    edges = set()
    for a,b,c in faces:
        for i,j in ((a,b),(b,c),(c,a)):
            if (j,i) in edges:
                edges.remove((j,i))
            else:
                edges.add((i,j))
    _shell(m, [[(x,y,z) for x,y in pts] for z in (.0,depth)], faces,
           sorted(edges), (m.bronze if side is None else side,face))


def cubic(a,b,c,d,n=12):
    return [tuple((1-t)**3*x+3.*(1-t)**2*t*y+3.*(1-t)*t*t*z+t**3*w
                  for x,y,z,w in zip(a,b,c,d)) for t in (j/n for j in range(n+1))]


def ribbon(m, points, thickness, stock, slot, rise=.0, taper=None):
    """Sweep an upright solid rolled edge along a planar line in XY."""
    rows = []
    for i,(x,y) in enumerate(points):
        a,b = points[max(0,i-1)],points[min(len(points)-1,i+1)]
        dx,dy = b[0]-a[0], b[1]-a[1]
        r = .5*thickness/math.hypot(dx,dy)
        if taper:
            r *= taper(i/(len(points)-1))
        u,v = -dy*r,dx*r
        rows.append([(x+sx*u,y+sx*v,rise+sz*stock*.5)
                     for sx,sz in ((-1.,-1.), (1.,-1.), (1.,1.), (-1.,1.))])
    m.loft(rows, slot)

