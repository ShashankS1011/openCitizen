"""A real front for the research labs: their upper block was a smooth box with four painted bands.

Each of the four faces of the block gets glazing with posts and blinds, deep blades against the sun, groups of tall fins, and on it rounded bays
of two floors or a glazed stair tower. Three designs (a, b, c) and a shallow one (x) for faces with a close neighbour.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ..offices import BRONZE, CHALK, GLASS, IRON, LIGHT, LIT, PAINTED, PANEL, RECESS, SLATE, TEAL, TITAN
from ..sidewalls import Pen
from ...quarters.wards import unit

HOST = "cdi2_cantilever_research_lab_32m"
PREFIX = "ub49_wallfront_sides_labskin_"
BANDS = ((18.33, 20.87), (23.13, 25.67), (27.93, 30.47), (32.33, 34.87))
FACES = {0: (11.4, -14.59, 14.59), 90: (15.8, -9.99, 9.59), 180: (11.0, -14.59, 14.59), 270: (15.8, -9.59, 9.99)}   # wall, from and to along it
COAT = dict(a=BRONZE, b=TITAN, c=TEAL, x=TITAN)
LOW, HIGH = 17.5, 35.7

# (middle as a share of the length, half the width, first band, last band, how far out) and stair towers (middle, radius)
BAYS = {("a", 0): [(.24, 3.1, 0, 1, 1.7), (.70, 4.2, 2, 3, 1.9)], ("a", 90): [(.5, 3.4, 1, 2, 1.6)], ("a", 180): [(.72, 3.1, 1, 2, 1.6)], ("a", 270): [(.38, 3., 2, 3, 1.6)],
        ("b", 0): [(.5, 5.4, 1, 2, 1.9)], ("b", 90): [(.34, 2.7, 2, 3, 1.6)], ("b", 180): [(.2, 2.9, 0, 1, 1.5), (.55, 2.9, 2, 3, 1.5)], ("b", 270): [(.6, 3.2, 0, 1, 1.6)],
        ("c", 0): [(.8, 3.2, 0, 2, 1.8), (.45, 2.8, 3, 3, 1.4)], ("c", 90): [(.62, 3.2, 0, 1, 1.6)], ("c", 180): [(.4, 4.6, 0, 1, 1.7)], ("c", 270): [(.4, 2.8, 1, 3, 1.6)]}
STAIRS = {("a", 180): (.24, 2.7), ("b", 270): (.2, 2.4), ("c", 180): (.84, 2.7)}


def curve(u, half, out, power=4., n=18):
    """Outline of a bay seen from above, from wall to wall: a rounded box, or a half circle with power 2."""
    a = np.linspace(math.pi, 0., n+1); c, s = np.cos(a), np.sin(a); r = (np.abs(c)**power+np.abs(s)**power)**(-1/power)
    return [(u+half*float(x), out*float(y)) for x, y in zip(c*r, s*r)]


def wall(q, pts, w, h0, h1, mat, only=None):
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if only is None or only(i): q.m.face([q.p(a[0], w+a[1], h0), q.p(b[0], w+b[1], h0), q.p(b[0], w+b[1], h1), q.p(a[0], w+a[1], h1)], mat)


def lid(q, pts, w, h, mat, up=True):
    c = q.p(sum(p[0] for p in pts)/len(pts), w, h)
    for a, b in zip(pts, pts[1:]): f = [c, q.p(a[0], w+a[1], h), q.p(b[0], w+b[1], h)]; q.m.face(f if up else f[::-1], mat)


def grown(pts, u, k): return [(u+(x-u)*k, y+(.10 if y > .05 else 0.)) for x, y in pts]


def bay(q, w, u, half, h0, h1, floors, out, coat, seed):
    """A rounded glass room standing out of the front: soffit with a light, floor edges, posts, and people's rooms lit here and there."""
    pts = curve(u, half, out); lip = grown(pts, u, 1.03)
    for z0, z1 in [(h0-.42, h0)]+[(z-.16, z+.16) for z in floors]+[(h1, h1+.38)]: wall(q, lip, w, z0, z1, coat); lid(q, lip, w, z1, LIGHT); lid(q, lip, w, z0, SLATE, False)
    e = [h0]+list(floors)+[h1]; glow = curve(u, half*.72, out*.72); wall(q, glow, w, h0-.45, h0-.42, LIT)
    for f, (z0, z1) in enumerate(zip(e, e[1:])):
        lit = unit(seed, f"lit{f}") < .4; wall(q, pts, w, z0, z1, LIT if lit else GLASS, lambda i: 4 < i < 13 and lit); wall(q, pts, w, z0, z1, GLASS, lambda i: not (4 < i < 13 and lit))
    for i in range(1, len(pts)-1, 2):
        x, y = pts[i]; q.box(x-.04, x+.04, w+y-.02, w+y+.09, h0, h1, IRON)
    k = max(3, int(half*2/.9))                       # a row of thin blades over the upper half, so that no two bays look alike
    if unit(seed, "blades") < .5:
        for i in range(k): x = u-half*.7+i*half*1.4/(k-1); q.box(x-.03, x+.03, w+out+.05, w+out+.42, (h0+h1)/2, h1+.3, coat)


def stair(q, w, u, r, coat, seed):
    """A glazed stair tower: a half round shaft with a lit flight winding up in it, from under the block to above its roof."""
    pts = curve(u, r, r, 2., 16); lip = grown(pts, u, 1.05); z0, z1 = 16.2, 39.6
    foot = [(u+(x-u)*.35, y*.35) for x, y in pts]
    for a, b, c, d in zip(pts, pts[1:], foot, foot[1:]): q.m.face([q.p(c[0], w+c[1], z0-1.6), q.p(d[0], w+d[1], z0-1.6), q.p(b[0], w+b[1], z0), q.p(a[0], w+a[1], z0)], coat)
    wall(q, lip, w, z0-.05, z0+.4, coat); lid(q, lip, w, z0+.4, LIGHT); wall(q, pts, w, z0+.4, z1, GLASS); wall(q, lip, w, z1, z1+.5, coat); lid(q, lip, w, z1+.5, LIGHT)
    back = [(u-r, 0.), (u+r, 0.)]; q.m.face([q.p(u+r, w, HIGH), q.p(u-r, w, HIGH), q.p(u-r, w, z1), q.p(u+r, w, z1)], PANEL)
    turns = (z1-z0-1.)/3.6; n = len(pts)-1                 # the flight runs to and fro behind the glass
    for k in range(int(turns*2)):
        a, b = (pts[1:n] if k % 2 else pts[1:n][::-1]), z0+.7+k*1.8
        for i, (c, d) in enumerate(zip(a, a[1:])):
            e, f = b+1.8*i/(n-2), b+1.8*(i+1)/(n-2); s = 1.012; g = [q.p(u+(c[0]-u)*s, w+c[1]*s, e), q.p(u+(d[0]-u)*s, w+d[1]*s, f), q.p(u+(d[0]-u)*s, w+d[1]*s, f+.22), q.p(u+(c[0]-u)*s, w+c[1]*s, e+.22)]
            q.m.face(g if k % 2 else [g[1], g[0], g[3], g[2]], LIT)
    for i in range(1, n, 3): x, y = pts[i]; q.box(x-.05, x+.05, w+y-.03, w+y+.1, z0+.4, z1, coat)
    for z in np.arange(z0+3.6, z1-1., 3.6): wall(q, grown(pts, u, 1.02), w, z, z+.14, IRON)


def boxes(face, variant):
    """What stands out more than half a metre: (u0, u1, h0, h1, out)."""
    w, a, b = FACES[face]; L = b-a; r = [(a+L*c-h, a+L*c+h, BANDS[i][0]-.9, BANDS[j][1]+.8, o+.5) for c, h, i, j, o in BAYS.get((variant, face), ())]
    if (variant, face) in STAIRS: c, rad = STAIRS[variant, face]; r.append((a+L*c-rad-.1, a+L*c+rad+.1, 14.5, 40.2, rad+.15))
    return r


def build(m, face, variant):
    w, a, b = FACES[face]; an = math.radians(face-90); n = np.array([math.cos(an), math.sin(an)]); q = Pen(m, SimpleNamespace(n=n, t=np.array([-n[1], n[0]])))
    coat, L, seed = COAT[variant], b-a, 900+face+7*"abcx".index(variant); busy = boxes(face, variant); hit = lambda u0, u1, h0, h1: any(u0 < y and u1 > x and h0 < z1 and h1 > z0 for x, y, z0, z1, _ in busy)
    for f, (h0, h1) in enumerate(BANDS):
        k = round(L/1.62); s = L/k
        for i in range(k):
            u0, u1 = a+i*s, a+(i+1)*s
            if hit(u0+.1, u1-.1, h0, h1): continue
            c = unit(seed, f"pane{f}.{i//2}"); q.pane(u0, u1, w+.15, h0, h1, LIT if c < .16 else GLASS); q.box(u0-.035, u0+.035, w+.12, w+.24, h0, h1, IRON)
            if c > .6:                                  # an outside blind let down part of the way
                d = (h1-h0)*(.25+.6*unit(seed, f"blind{f}.{i}")); g = int(d/.16)
                for j in range(g): z = h1-.05-j*.16; q.m.face([q.p(u0+.06, w+.3, z-.1), q.p(u1-.06, w+.3, z-.1), q.p(u1-.06, w+.2, z), q.p(u0+.06, w+.2, z)], CHALK if c > .8 else coat)
        q.box(a, b, w, w+.2, h0-.12, h0, coat)
        # the blade above the glass, cut where a bay stands
        cuts = sorted([(x-.15, y+.15) for x, y, z0, z1, _ in busy if h1+.1 < z1 and h1+.35 > z0]); u = a-.6; reach = .34 if variant == "x" else (1.25, .95, 1.1)["abc".index(variant)]
        for x, y in cuts+[(b+.6, b+.6)]:
            if x-u > .5:
                z = h1+.14; A, B = [(u, z), (x, z)], reach
                P = lambda e, o, h: q.p(e, w+o, h); q.m.face([P(u, .05, z+.2), P(u, B, z+.02), P(x, B, z+.02), P(x, .05, z+.2)], coat); q.m.face([P(u, .05, z), P(x, .05, z), P(x, B, z-.04), P(u, B, z-.04)], LIGHT); q.m.face([P(u, B, z-.04), P(x, B, z-.04), P(x, B, z+.02), P(u, B, z+.02)], coat)
                for e in (u, x): g = [P(e, .05, z), P(e, B, z-.04), P(e, B, z+.02), P(e, .05, z+.2)]; q.m.face(g if e == u else g[::-1], coat)
                if variant != "x":
                    for e in np.arange(u+1., x-.5, 3.24): q.box(e-.04, e+.04, w, w+B*.8, z-.16, z, IRON)
            u = max(u, y)
    # tall fins in groups, dense at one end and thinning out
    if variant != "x":
        flip = (face//90+"abc".index(variant)) % 2; e = 0.
        for i in range(26):
            e += .42+.085*i*(1 if i % 4 else 1.9)
            if e > L-.3: break
            u = b-e if flip else a+e; z0 = LOW+(0, 2.4, 0, 5.4)[i % 4]; z1 = HIGH+.9-(0, 0, 4.8, 0)[(i+1) % 4]
            for lo, hi in clear(z0, z1, [(p, r) for x, y, p, r, _ in busy if x-.1 < u < y+.1]): q.box(u-.045, u+.045, w, w+.52, lo, hi, coat if i % 3 else LIGHT)
        # panels with fine joints on the solid bands between
        for h0, h1 in zip([LOW]+[t+.45 for _, t in BANDS], [z-.2 for z, _ in BANDS]+[HIGH]):
            for u in np.arange(a+2.43, b-1., 3.24):
                if not hit(u-.1, u+.1, h0, h1): q.box(u-.012, u+.012, w, w+.02, h0, h1, IRON)
    for c, half, i, j, out in BAYS.get((variant, face), ()): bay(q, w, a+L*c, half, BANDS[i][0]-.35, BANDS[j][1]+.3, [BANDS[k][0]-.9 for k in range(i+1, j+1)], out, coat, seed+i+int(100*c))
    if (variant, face) in STAIRS: c, rad = STAIRS[variant, face]; stair(q, w, a+L*c, rad, coat, seed)


def clear(lo, hi, gaps):
    out = [(lo, hi)]
    for x, y in gaps: out = [(p, r) for u, v in out for p, r in ((u, min(v, x)), (max(u, y), v)) if r-p > .4]
    return out
