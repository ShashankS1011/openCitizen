"""Office houses that take the place of the diagrid cube: its lobby, doors and plinth stay (up to DECK), the form above is new.

Each house is a stack of floor plates on a changing outline. The outline is a ring of points, the same number on every floor, so that
walls, slab edges and fins follow the form without gaps. Everything stays inside the plan of the old house (32 x 28 m).
"""
from __future__ import annotations

import math

import numpy as np

from ...urban_blocks import fabrication as fb

RECESS, IRON, RIB, SLATE, BLUE, CHALK, TRIM, TITAN = 0, 1, 2, 3, 4, 5, 6, 7
PANEL, PAINTED, LIT, DECK_MATT, LIGHT, TEAL, BRONZE, TEAK = 9, 11, 12, 14, 16, 17, 20, 23
CLEAR, SAND, PLASTER, LEAF, GLASS, CONCRETE, LIMESTONE = 31, 32, 34, 36, 48, 51, 54
DECK = 7.8                                              # top of the old ground floor
HALF = np.array([16.45, 14.45])                         # just over the old walls


def ring(kind, n=48, a=1., b=1., power=2., turn=0., cx=0., cy=0.):
    """A closed outline, counter-clockwise. power 2 is an ellipse, larger is squarer; "lens" has two pointed ends."""
    t = np.arange(n)/n*math.tau
    if kind == "lens":
        x = np.cos(t); y = np.sign(np.sin(t))*(1-np.abs(x)**2.1)*np.abs(np.sin(t))**.12
        p = np.stack([x*a, y*b], 1)
    else:
        c, s = np.cos(t), np.sin(t)
        r = (np.abs(c)**power+np.abs(s)**power)**(-1/power); p = np.stack([c*r*a, s*r*b], 1)
    k, q = math.cos(turn), math.sin(turn)
    return p@np.array([[k, q], [-q, k]])+(cx, cy)


def even(p, n):
    """The same outline with n points at equal distance: equal bays."""
    q = np.vstack([p, p[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    s = np.arange(n)/n*d[-1]
    return np.stack([np.interp(s, d, q[:, i]) for i in (0, 1)], 1)


def normals(p):
    e = np.roll(p, -1, 0)-np.roll(p, 1, 0); n = np.stack([e[:, 1], -e[:, 0]], 1)
    return n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def inset(p, d):
    return p-normals(p)*d


def at(p, z):
    return [(float(x), float(y), z) for x, y in p]


def cap(m, p, z, mat, down=False, solid=False):
    c = p.mean(0)
    for i in range(len(p)):
        a, b = p[i-1], p[i]; f = [(*c, z), (*a, z), (*b, z)]
        m.face(f[::-1] if down else f, mat, solid)


def slab(m, p, z0, z1, side, top, under=None, solid=False):
    m.band(at(p, z0), at(p, z1), side, solid); cap(m, p, z1, top, solid=solid); cap(m, p, z0, under or side, True)


def fin(m, p, n, z0, z1, depth, width, mat, back=.1):
    """One upright blade, square to the wall."""
    t = np.array([-n[1], n[0]])*width*.5; a, b = p-n*back, p+n*depth
    m.loft([[(*(a-t), z), (*(b-t), z), (*(b+t), z), (*(a+t), z)] for z in (z0, z1)], mat)


def storey(m, p, z, h, wall=CHALK, sill=.55, head=.45, deep=.42, fins=0, fin_mat=None, fin_depth=.45, blind=(), blind_mat=None, lit=(), glass=GLASS, slope=None):
    """One floor: a slab edge with its parapet, recessed glazing, blades, and some closed or lit bays."""
    q = p if slope is None else slope; inner, inner2 = inset(p, deep), inset(q, deep)
    m.band(at(p, z-head*.35), at(p, z+sill), wall)
    n = len(p); mid = z+sill; top = z+h-head*.35-head*.65
    for i in range(n):                                  # the sill and the head return to the glass
        a, b, c, d = p[i-1], p[i], inner[i], inner[i-1]
        m.face([(*a, mid), (*b, mid), (*c, mid), (*d, mid)], TRIM)
        mat = blind_mat if i in blind else LIT if i in lit else glass
        e, f = inner[i-1], inner[i]
        if i in blind: e, f = inset(p, .08)[i-1], inset(p, .08)[i]
        m.face([(*e, mid), (*f, mid), (*(f+(inner2[i]-inner[i])), top), (*(e+(inner2[i-1]-inner[i-1])), top)], mat)
        m.face([(*inner2[i-1], top), (*inner2[i], top), (*q[i], top), (*q[i-1], top)], wall)
    m.band(at(q, top), at(q, z+h-head*.35), wall)
    if fins:
        N = normals(p)
        for i in range(0, n, fins): fin(m, p[i], N[i], z+sill-.3, z+h-head*.2, fin_depth, .16, fin_mat or wall)


def rail(m, p, z, mat=TITAN, high=1.1, step=3, bars=3):
    """Posts, a hand rail and thin bars, along the edge of a deck."""
    q = inset(p, .18)
    for k in range(bars+1):
        w = .09 if k == bars else .035; h = z+.18+(high-.2)*k/bars; r = inset(q, w)
        m.loft([at(q, h-w), at(q, h), at(r, h), at(r, h-w), at(q, h-w)], mat, caps=False)
    for i in range(0, len(q), step): m.box(*q[i], z+high*.5, .07, .07, high, mat)


def glow(m, p, z, back=.5, wide=.16):
    """A line of warm light under an overhang."""
    a, b = inset(p, back), inset(p, back+wide)
    for i in range(len(p)): m.face([(*a[i], z), (*a[i-1], z), (*b[i-1], z), (*b[i], z)], LIT)


def bush(m, x, y, z, r, seed):
    """A planted clump of three leaning leaf bodies: reads as growth, not as a ball."""
    g = np.random.default_rng(seed)
    for _ in range(3):
        a, k = g.uniform(0, math.tau), g.uniform(.55, 1.); cx, cy = x+.4*r*math.cos(a), y+.4*r*math.sin(a); u = g.uniform(0, 1)
        o = lambda s, h: [(cx+s*r*k*math.cos(u+j*math.tau/6)*(1+.18*(j % 2)), cy+s*r*k*math.sin(u+j*math.tau/6)*(1+.18*(j % 2)), z+h*r*k) for j in range(6)]
        m.loft([o(.45, 0), o(1., .55), o(.8, 1.15), o(.15, 1.6)], LEAF)


def planter(m, p, i, j, z, seed, depth=1.1):
    """A trough along part of the edge of a terrace, inside its rail."""
    a = inset(p, .55); b = inset(p, .55+depth); n = len(p); k = [q % n for q in range(i, j+1)]
    top = z+.62
    for u, v in zip(k, k[1:]):
        m.face([(*a[u], z), (*a[v], z), (*a[v], top), (*a[u], top)], LIMESTONE); m.face([(*b[v], z), (*b[u], z), (*b[u], top), (*b[v], top)], LIMESTONE)
        m.face([(*a[u], top), (*a[v], top), (*b[v], top), (*b[u], top)], DECK_MATT)
        c = (a[u]+a[v]+b[u]+b[v])/4; bush(m, *c, top-.05, .62+.25*((seed+u*7) % 5)/4, seed+u)
    for u, s in ((k[0], 1), (k[-1], -1)):
        f = [(*b[u], z), (*a[u], z), (*a[u], top), (*b[u], top)]; m.face(f if s > 0 else f[::-1], LIMESTONE)


def plant(m, z, x, y, w, d, h=2.6, mat=PANEL):
    """A plant room with louvres, a lid and two stub pipes."""
    m.box(x, y, z+h*.5, w, d, h, mat); m.box(x, y, z+h+.09, w+.35, d+.35, .18, TRIM)
    for k in range(5):
        for s in (-1, 1): m.box(x, y+s*(d*.5+.05), z+.55+k*.36, w*.72, .09, .16, IRON)
    for k in (-1, 1): m.drum(x+k*w*.28, y, z+h+.55, .3, .3, .9, TITAN, 10)


def panels(m, z, x0, y0, cols, rows, turn=0.):
    """Tilted sun panels in rows, on feet."""
    for i in range(cols):
        for j in range(rows):
            x, y = x0+i*2.3, y0+j*2.1
            m.face([(x-1.05, y-.8, z+.35), (x+1.05, y-.8, z+.35), (x+1.05, y+.7, z+1.05), (x-1.05, y+.7, z+1.05)], BLUE)
            m.face([(x-1.05, y+.7, z+1.03), (x+1.05, y+.7, z+1.03), (x+1.05, y-.8, z+.33), (x-1.05, y-.8, z+.33)], IRON)
            m.box(x, y+.55, z+.45, .08, .08, .9, TITAN)
