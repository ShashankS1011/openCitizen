"""Backs and flanks for the crescent towers: 41 m of blank wall behind a rich front, on 379 copies.

The hollow back gets open galleries, floor by floor, with the front doors of the flats, a stair in the middle, plants, washing and screens between
neighbours. The straight flanks get bays by use with balconies. Everything stays within the horns of the crescent. Three looks (a, b, c); the
shallow one (x) has no galleries or balconies, for backs with a close neighbour. The house door at the back stays free.
"""
from __future__ import annotations

import math
from random import Random

import numpy as np

from ..offices import BRONZE, CHALK, GLASS, IRON, LEAF, LIGHT, LIMESTONE, LIT, PANEL, PLASTER, SAND, SLATE, TEAK, TEAL, TITAN, TRIM, bush
from ..sidewalls import CELL, Pen, Side
from ..sidewalls import bays

HOST = "cdi2_artdeco_residential_crescent_32m"
PREFIX = "ub49_wallfront_sides_crescent_"
DEEP = 1.3                                              # galleries and balconies
FACES = dict(                                           # outline from right to left as seen from outside, from and to in height, ledges
    east=([(15.1, -3.89), (8.75, 4.57)], 0., 25.45, (5.4, 5.85)), west=([(-8.65, 4.65), (-15.1, -3.89)], 0., 25.45, (5.4, 5.85)),
    back=([(8.5, 4.6), (6.65, 3.24), (5.05, 2.36), (3.45, 1.77), (1.75, 1.39), (0., 1.27), (-1.75, 1.39), (-3.45, 1.77), (-5.05, 2.36), (-6.6, 3.2), (-8.45, 4.6)], 0., 25.45, (5.4, 5.85)),
    crowneast=([(9.3, -5.58), (6.3, 1.97)], 25.75, 33.5, None), crownwest=([(-6.3, 1.97), (-9.3, -5.58)], 25.75, 33.5, None),
    crownback=([(6., 2.1), (3.8, 1.24), (1.95, .81), (0., .66), (-1.95, .81), (-3.8, 1.24), (-6., 2.1)], 25.75, 33.5, None),
    topback=([(4., .43), (1.9, 0.), (0., -.13), (-1.9, 0.), (-4., .43)], 33.75, 39.3, None))
DOOR = (1.35, 4.45, 5.4)                                   # the back door: from and to in x, and how high to keep free
LOOKS = dict(a=dict(skin=CHALK, tower=PLASTER, base=LIMESTONE, frame=BRONZE, sill=LIMESTONE, loose=BRONZE, rail=BRONZE, deck=LIMESTONE, under=TEAK),
             b=dict(skin=PLASTER, tower=SAND, base=LIMESTONE, frame=IRON, sill=LIMESTONE, loose=IRON, rail=IRON, deck=CHALK, under=CHALK),
             c=dict(skin=LIMESTONE, tower=TITAN, base=PANEL, frame=SLATE, sill=TITAN, loose=SLATE, rail=TITAN, deck=PANEL, under=TEAK))
ROOMS = dict(stair="store", flat="wash", bath=None, shaft=None, living="wash", bed="wash", kitchen="wash")   # the ground floor: laundries and workrooms
BACK = ("stair", ("flat", "bath", "flat", "shaft"))
FLANK = dict(a=("living", ("bed", "bath")), b=("bath", ("living",)), c=("living", ("kitchen", "bath")))


class Bent(Side):
    """A wall along an outline: u is measured along it, out is square to it, and at its corners half way between."""

    def __init__(self, pts, z0, z1, ledge=None, door=None):
        self.pts = np.array(pts, float); d = np.diff(self.pts, axis=0); self.at_ = np.r_[0, np.cumsum(np.hypot(*d.T))]; t = d/np.hypot(*d.T)[:, None]
        n = np.stack([t[:, 1], -t[:, 0]], 1); m = np.vstack([n[:1], n[:-1]+n[1:], n[-1:]]); m /= np.hypot(*m.T)[:, None]; k = np.r_[1., (m[1:-1]*n[1:]).sum(1), 1.]
        self.norm = m/k[:, None]; self.u0, self.u1, self.top, self.foot = 0., float(self.at_[-1]), z1, z0
        self.U = np.arange(CELL/2, self.u1, CELL); self.H = np.arange(CELL/2, z1, CELL); self.D = np.zeros((len(self.H), len(self.U))); self.D[self.H < z0] = -1e3
        if ledge: self.D[(self.H > ledge[0]) & (self.H < ledge[1])] = -1e3
        if door:
            x = np.array([self.place(u, 0.)[0] for u in self.U]); self.D[np.ix_(self.H < door[2], (x > door[0]) & (x < door[1]))] = -1e3
        self.used = np.zeros(self.D.shape, bool); self.openings = []

    def place(self, u, w):
        i = int(np.clip(np.searchsorted(self.at_, u, side="right")-1, 0, len(self.at_)-2)); f = (u-self.at_[i])/(self.at_[i+1]-self.at_[i])
        return self.pts[i]*(1-f)+self.pts[i+1]*f+(self.norm[i]*(1-f)+self.norm[i+1]*f)*w

    def along(self, x, y):
        best = None
        for i in range(len(self.pts)-1):
            a, b = self.pts[i], self.pts[i+1]; e = b-a; f = float(np.clip(((x-a[0])*e[0]+(y-a[1])*e[1])/(e@e), 0, 1)); g = math.hypot(x-a[0]-f*e[0], y-a[1]-f*e[1])
            if best is None or g < best[0]: best = (g, self.at_[i]+f*(self.at_[i+1]-self.at_[i]))
        return best[1]

    def steps(self, a, b): return [a]+[float(u) for u in self.at_ if a+.05 < u < b-.05]+[b]


def slab(q, a, b, w0, w1, h0, h1, top, edge, under):
    """A deck along the wall, following its bends."""
    for u, v in zip(q.s.steps(a, b), q.s.steps(a, b)[1:]):
        P = q.p; f = lambda m, *z: q.m.face([P(*x) for x in z], m)
        f(top, (u, w0, h1), (u, w1, h1), (v, w1, h1), (v, w0, h1)); f(under, (u, w0, h0), (v, w0, h0), (v, w1, h0), (u, w1, h0)); f(edge, (u, w1, h0), (v, w1, h0), (v, w1, h1), (u, w1, h1))
    for u, k in ((a, 0), (b, 1)): z = [q.p(u, w0, h0), q.p(u, w1, h0), q.p(u, w1, h1), q.p(u, w0, h1)]; q.m.face(z[::-1] if k else z, edge)


def rail(q, a, b, w, z, style, solid=()):
    """Posts and two rails; the bays named in solid have a closed panel instead of bars."""
    r = style["rail"]; s = q.s.steps(a, b)
    for u, v in zip(s, s[1:]):
        for h, t in ((.1, .04), (1.04, .055)): q.box(u, v, w-.03, w+.03, z+h, z+h+t, r)
    n = max(1, round((b-a)/1.25)); e = (b-a)/n
    for i in range(n+1): x = a+i*e; q.box(max(a, x-.025), min(b, x+.025), w-.025, w+.025, z, z+1.06, r)
    for i in range(n):
        x = a+i*e
        if i in solid: q.box(x+.05, x+e-.05, w-.015, w+.015, z+.16, z+1.02, style["tower"])
        else:
            for k in range(1, 9): y = x+e*k/9; q.box(y-.008, y+.008, w-.008, w+.008, z+.14, z+1.04, r)


def ends(q, a, b, w0, w1, z, style):
    for u in (a, b): q.box(u-.02, u+.02, w0, w1, z+.1, z+1.08, style["tower"])


def life(q, a, b, z, rnd):
    """What people leave on a gallery: a trough with plants, a line of washing, a bench, a crate."""
    u = a+.5
    while u < b-1.2:
        k = rnd.random()
        if k < .3:
            q.box(u, u+.95, DEEP-.36, DEEP-.08, z, z+.38, rnd.choice((TEAK, SLATE, TITAN)))
            for i in range(3): bush(q.m, *q.p(u+.18+i*.3, DEEP-.22, z+.36), rnd.uniform(.2, .32), rnd.randrange(999))
        elif k < .5:
            q.box(u, u+1.5, DEEP-.2, DEEP-.185, z+1.75, z+1.765, IRON)
            for x in (u, u+1.5): q.box(x-.015, x+.015, DEEP-.205, DEEP-.175, z+1.05, z+1.77, IRON)
            x = u+.08
            while x < u+1.25: w = rnd.uniform(.22, .45); q.box(x, min(x+w, u+1.45), DEEP-.2, DEEP-.18, z+1.75-rnd.uniform(.45, .85), z+1.75, rnd.choice((CHALK, SAND, PLASTER, SLATE, TEAL))); x += w+.07
        elif k < .62: q.box(u, u+1.05, .32, .68, z+.38, z+.44, TEAK); [q.box(x, x+.06, .36, .64, z, z+.38, IRON) for x in (u+.08, u+.9)]
        elif k < .7: q.box(u, u+.5, .3, .7, z, z+.42, rnd.choice((TEAK, PANEL))); q.box(u+.05, u+.4, .34, .64, z+.42, z+.7, rnd.choice((SAND, TITAN)))
        u += rnd.uniform(1.5, 3.4)


def build(m, face, look, half):
    """half: low is the ground floor (nobody's way is narrowed), high is the rest. look x is a without depth."""
    pts, z0, z1, ledge = FACES[face]; deep = look != "x"; style = dict(LOOKS["a" if look == "x" else look]); back = face.endswith("back")
    style.update(bays=BACK if back else FLANK["a" if look == "x" else look], floors=(), storey=3.5, blank=True, whole=True, ground=ROOMS)
    side = Bent(pts, z0, z1, ledge, DOOR if face == "back" else None); seed = sum(map(ord, face+look)); bays.dress(m, side, style, seed=seed, half=half)
    q = Pen(m, side)
    if half == "low" and face == "back": porch(q, style)
    if half == "low" or not deep: return side
    rnd = Random(seed); probe = Bent(pts, z0, z1, ledge)
    storeys = [z for z, _, _ in bays.storeys(probe, .4, 1.8, 3.5) if z > 2.5]
    for n, z in enumerate(storeys):
        if back:
            a, b = .45, side.u1-.45; slab(q, a, b, .02, DEEP, z-.2, z, style["deck"], style["deck"], style["under"]); k = max(1, round((b-a)/1.25)); rail(q, a, b, DEEP-.06, z, style, {i for i in range(k) if rnd.random() < .22}); ends(q, a+.03, b-.03, .1, DEEP-.05, z, style)
            life(q, a+.3, b-.3, z, rnd)
            for u in np.arange(a+2.2, b-1, 4.4): q.box(u-.35, u+.35, .5, .62, z-.225, z-.2, LIGHT)
            for u in (.27, .73): x = side.u1*u; q.box(x-.03, x+.03, .22, DEEP-.25, z, z+2.05, style["tower"])      # a screen between two flats
        else:
            for use, a, b in bays.plan(style["bays"], side.u1-.5, Random(seed)):
                a, b = a+.25, b+.25
                if use != "living" or (look == "b" and (n+round(a)) % 2): continue
                a, b = a+.12, b-.12; slab(q, a, b, .02, DEEP-.1, z-.18, z, style["deck"], style["deck"], style["under"]); rail(q, a, b, DEEP-.16, z, style, {0} if (n+seed) % 3 == 0 else ()); ends(q, a+.03, b-.03, .1, DEEP-.15, z, style)
                if rnd.random() < .7: life(q, a+.1, b+.6, z, rnd)
    return side


def porch(q, style):
    """A frame and a canopy for the back door, with a light under it. The way itself stays 2.3 m wide."""
    u = [q.s.along(x, 1.6) for x in (DOOR[1], DOOR[0])]; a, b = u[0]+.12, u[1]-.12
    for x in (a, b-.2): q.box(x, x+.2, .0, .3, 0., 5.3, style["tower"])
    slab(q, a-.3, b+.3, .02, 1.15, 3.05, 3.2, style["deck"], style["frame"], style["under"]); q.box((a+b)/2-.5, (a+b)/2+.5, .45, .6, 3.02, 3.05, LIGHT)
    q.box(a+.2, b-.2, .0, .1, 3.35, 3.45, style["frame"]); q.box(a+.2, b-.2, .0, .1, 5.1, 5.2, style["frame"]); q.pane(a+.2, b-.2, .03, 3.45, 5.1, LIT)
    for k in (1, 2, 3): x = a+.2+(b-a-.4)*k/4; q.box(x-.03, x+.03, .03, .1, 3.45, 5.1, style["frame"])


def pieces(look):
    for face in FACES:
        for half in (("low", "high") if FACES[face][1] < 1 else ("high",)): yield face, half


def name(face, look, half): return f"{PREFIX}{face}_{look}_{half}"
