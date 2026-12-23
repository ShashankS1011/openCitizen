"""Hulls of flat planes and straight lines, for ships that are square where the Shrike is round. NumPy only, metres, +X forward, +Y port, +Z up.

A Prism is the table of half sections of ship_lines.Body with straight lines between its stations and sharp corners at its
knots, so every field between two stations and two knots is one plane. Plates are cut from those planes: their edges are
bevelled in metres, their normals are flat, and a line runs as straight as it was drawn.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .ship_lines import Blade, Body
    from .shrike_skin import Surface, ears, inset, _area
except ImportError:
    from ship_lines import Blade, Body
    from shrike_skin import Surface, ears, inset, _area

X, Y, Z = np.eye(3)


def slab(skin, corners, tone, out, *, gap=.006, edge=.012, deep=.014, lift=0., rim=None):
    """One flat plate on nearly flat corners (n, 3). out: any direction on its outer side. edge: the width of the bevel."""
    p = np.asarray(corners, float)
    c = p.mean(0)
    n = np.cross(p-c, np.roll(p, -1, 0)-c).sum(0)
    size = np.linalg.norm(n)
    if size < 1.e-9:
        return
    n /= size
    if n@np.asarray(out, float) < 0.:
        p, n = p[::-1], -n
    a = p[1]-p[0]
    a = a-n*(a@n)
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    q, h = np.column_stack(((p-c)@a, (p-c)@b)), (p-c)@n
    q0, q1 = inset(q, gap), inset(q, gap+edge)
    if _area(q1) <= 1.e-6:
        return
    at = lambda k, d: c+k[:, :1]*a+k[:, 1:]*b+(h+d)[:, None]*n
    low, mid, top = at(q0, -deep), at(q0, lift-edge), at(q1, lift)
    d = np.roll(q, -1, 0)-q
    away = np.column_stack((d[:, 1], -d[:, 0]))
    away = away[:, :1]*a+away[:, 1:]*b
    away /= np.maximum(np.linalg.norm(away, axis=1), 1.e-9)[:, None]
    for u, v, way in ((low, mid, away), (mid, top, away+n)):
        u2, v2 = np.roll(u, -1, 0), np.roll(v, -1, 0)
        skin.flat(rim or tone, np.concatenate([np.stack((u, u2, v2), 1), np.stack((u, v2, v), 1)]), np.tile(way, (2, 1)))
    f = np.array(ears(q1))
    skin.flat(tone, top[f], np.tile(n, (len(f), 1)))


class Flat(Surface):
    """A chart whose panels are flat slabs. No panel may cross a line where the surface folds; lay() cuts them there."""
    folds = ((), ())

    def panel(self, skin, outline, paint, *, gap=.006, edge=.010, deep=.014, lift=0., rim=None):
        q = np.asarray(outline, float)
        _, n, _, _ = self.frame(q.mean(0)[None])
        slab(skin, self.at(q[:, 0], q[:, 1]), paint, n[0], gap=gap, edge=edge, deep=deep, lift=lift, rim=rim)

    def lay(self, skin, a0, a1, b0, b1, paint, **kw):
        """A plate from a0 to a1 and b0 to b1, in as many pieces as there are planes under it."""
        cuts = [[lo, *(k for k in folds if lo+1.e-6 < k < hi-1.e-6), hi] for lo, hi, folds in ((a0, a1, self.folds[0]), (b0, b1, self.folds[1]))]
        for u0, u1 in zip(cuts[0][:-1], cuts[0][1:]):
            for v0, v1 in zip(cuts[1][:-1], cuts[1][1:]):
                self.panel(skin, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], paint, **kw)


def lines(rows, at):
    """Straight between the stations. rows: x and columns."""
    at = np.asarray(at, float)
    return np.stack([np.interp(at, rows[:, 0], rows[:, k]) for k in range(1, rows.shape[1])], -1)


class Prism(Body):
    """rows: x, y_b, z_bel, y_ch, z_ch, y_s, z_s, y_sp, z_sp (the top is flat). middle: (x, y) of the centreline, straight between its points."""

    def __init__(self, rows, middle=((0., 0.),)):
        super().__init__([(*r, r[-1]) if len(r) == 9 else r for r in rows], middle)
        stations = sorted({*self.rows[:, 0], *self.middle[:, 0]})
        make = lambda at, side, folds: self._flat(at, side, (stations, folds))
        self.port, self.starboard = make(lambda x, s: self._half(x, s, 1.), -1., (1., 2., 3., 4.)), make(lambda x, s: self._half(x, s, -1.), 1., (1., 2., 3., 4.))
        self.halves = (self.port, self.starboard)
        self.back, self.under = make(self._over, -1., (1., 2., 3., 4., 6., 7., 8., 9.)), make(self._below, -1., (-1., 1.))
        self.stations = stations

    @staticmethod
    def _flat(at, side, folds):
        out = Flat(at, (9., 9.), side)
        out.folds = folds
        return out

    def line(self, x):
        return np.interp(np.asarray(x, float), self.middle[:, 0], self.middle[:, 1])

    def section(self, x, s):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        k = lines(self.rows, x)
        zero = np.zeros_like(x)
        knots = np.stack([np.stack(c, -1) for c in ((zero, k[..., 1]), (k[..., 0], k[..., 1]), (k[..., 2], k[..., 3]), (k[..., 4], k[..., 5]), (k[..., 6], k[..., 7]), (zero, k[..., 8]))], -2)
        i = np.clip(np.floor(s), 0, 4).astype(int)
        pick = lambda j: np.take_along_axis(knots, j[..., None, None].repeat(2, -1), -2)[..., 0, :]
        t = (s-i)[..., None]
        return x, pick(i)*(1.-t)+pick(i+1)*t

    def dark(self, skin, windows=(), depth=.014, across=None):
        """The skin under the plates. windows: (x0, x1, s0, s1) of either half that stay open."""
        a = sorted({*(x for x in self.stations if self.aft < x < self.bow), self.aft, self.bow, *(w[0] for w in windows), *(w[1] for w in windows)})
        for half in self.halves:
            for a0, a1 in zip(a[:-1], a[1:]):
                open_ = [(w[2], w[3]) for w in windows if w[0] < a1-1.e-6 and w[1] > a0+1.e-6]
                s = sorted({0., 1., 2., 3., 4., 5., *(k for w in open_ for k in w)})
                for s0, s1 in zip(s[:-1], s[1:]):
                    if any(lo-1.e-6 <= s0 and s1 <= hi+1.e-6 for lo, hi in open_):
                        continue
                    # (A little wider than the field, so that two neighbours meet behind the corner.)
                    half.panel(skin, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)], "Seal", gap=-depth, edge=0., deep=depth, lift=-depth)

    def close(self, skin, x, tone, **kw):
        """A flat end across the ship."""
        s = np.array((0., 1., 2., 3., 4., 5., 6., 7., 8., 9., 10.))
        p = self._over(np.full_like(s, x), s)[1:-1]
        slab(skin, p, tone, X if x > self.rows[:, 0].mean() else -X, **kw)

    def twist(self):
        """The largest distance in metres of a corner from the plane of its field: how flat the table really is."""
        worst = 0.
        for a0, a1 in zip(self.stations[:-1], self.stations[1:]):
            for s in range(5):
                p = self._half(np.array((a0, a1, a1, a0)), np.array((s, s, s+1., s+1.)), 1.)
                n = np.cross(p[2]-p[0], p[3]-p[1])
                if np.linalg.norm(n) > 1.e-6:
                    worst = max(worst, float(abs((p-p.mean(0))@(n/np.linalg.norm(n))).max()))
        return worst


class Vane(Blade):
    """A blade cut from plate: a bevel in front, a flat middle, a bevel behind. fold: the shares of the chord where it bends."""
    FOLD = (.22, .74)

    def __init__(self, rows, step=(.5, 9.), nose=.12, tail=.10, belly=.9):
        self.nose = nose
        super().__init__(rows, step, tail=tail, belly=belly)
        for old in (self.over, self.beneath):
            old.__class__ = Flat
            old.folds = (self.FOLD, tuple(self.span[1:-1]))

    def at(self, f, u, face):
        f, u = np.broadcast_arrays(np.asarray(f, float), np.asarray(u, float))
        v = np.clip(u, 0., self.tip)
        a, b = self.of(v, (0, 1, 2)), self.of(v, (3, 4, 5))
        high = np.interp(f, (0., *self.FOLD, 1.), (self.nose, 1., 1., self.tail))
        out = np.stack([np.gradient(self.rows[:, i], self.span)[-1]*(u > self.tip)+np.gradient(self.rows[:, i], self.span)[0]*(u < 0.) for i in (0, 1, 2)], -1)
        return a+(b-a)*f[..., None]+out*(u-v)[..., None]+self.normal(v)*(high*self.of(v, (6,))[..., 0]*(1. if face > 0. else self.belly)*face)[..., None]

    def dark(self, skin, depth=.010):
        for face in self.faces:
            for f0, f1 in zip((0., *self.FOLD), (*self.FOLD, 1.)):
                for u0, u1 in zip(self.span[:-1], self.span[1:]):
                    face.panel(skin, [(f0, u0), (f1, u0), (f1, u1), (f0, u1)], "Seal", gap=-depth*.5, edge=0., deep=0., lift=-depth)


def box8(x, centre, wide, high, cut):
    """An upright rectangle across the ship with its corners cut. wide, high: halves."""
    y, z = centre
    return np.array([(x, y+a, z+b) for a, b in ((wide, high-cut), (wide-cut, high), (-wide+cut, high), (-wide, high-cut), (-wide, -high+cut), (-wide+cut, -high), (wide-cut, -high), (wide, -high+cut))])


def bar(skin, a, b, wide, high, tone, up=Z, cut=0.):
    """A straight bar from a to b. up: the way its height runs. cut: its long edges taken off."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b-a)/np.linalg.norm(b-a)
    v = np.cross(np.asarray(up, float), d)
    v /= np.linalg.norm(v)
    w = np.cross(d, v)
    k = cut
    ring = [(wide/2., high/2.-k), (wide/2.-k, high/2.), (-wide/2.+k, high/2.), (-wide/2., high/2.-k), (-wide/2., -high/2.+k), (-wide/2.+k, -high/2.), (wide/2.-k, -high/2.), (wide/2., -high/2.+k)] if k else \
        [(wide/2., high/2.), (-wide/2., high/2.), (-wide/2., -high/2.), (wide/2., -high/2.)]
    ring = np.array([v*p+w*q for p, q in ring])
    nxt = np.roll(ring, -1, 0)
    skin.flat(tone, np.concatenate([np.stack((a+ring, a+nxt, b+nxt), 1), np.stack((a+ring, b+nxt, b+ring), 1)]), np.tile(ring+nxt, (2, 1)))
    for end, way in ((a, -d), (b, d)):
        i = np.arange(1, len(ring)-1)
        skin.flat(tone, np.stack((np.repeat(end+ring[:1], len(i), 0), end+ring[i], end+ring[i+1]), 1), np.tile(way, (len(i), 1)))


def outlet(skin, x, centre, wide, high, *, long=1.45, throat=1.7):
    """A square engine: a frame, two flaps that hinge above and below, fixed cheeks, a ribbed throat with the flame behind bars.

    x: the end of the flaps; everything lies ahead of it. wide, high: half the mouth.
    """
    try:
        from .shrike_hull import _tube, skin_box
    except ImportError:
        from shrike_hull import _tube, skin_box
    y, z = centre
    ring = lambda at, dw, dh, cut=.05: box8(at, centre, wide+dw, high+dh, cut)
    root = x+long*.62
    _tube(skin, [ring(x+long, .10, .10), ring(root+.03, .10, .10), ring(root, .07, .07)], "Graphite")
    _tube(skin, [ring(root, .07, .07), ring(root, .0, .0)], "Worn")
    for k in np.linspace(root+.12, x+long-.10, 3):
        _tube(skin, [ring(k-.012, .10, .10), ring(k-.012, .112, .112), ring(k+.012, .112, .112), ring(k+.012, .10, .10)], "Slate")
    # Flaps: three strips each, thick at the hinge, thin at the lip, with the colours of heat towards the end.
    for way in (1., -1.):
        for i in range(4):
            y0, y1 = y+wide*(-.97+1.94*(i+.03)/4.), y+wide*(-.97+1.94*(i+.97)/4.)
            hinge, lip, mid = high+.045, high*.80, high*.80+.62*(high+.045-high*.80)
            for (xa, ha), (xb, hb), tone in (((root+.01, hinge), (x+long*.24, mid), "Slate"), ((x+long*.24, mid), (x+long*.09, lip+.05), "Straw"), ((x+long*.09, lip+.05), (x, lip), "Blued")):
                skin.flat(tone, [((xa, y0, z+way*ha), (xa, y1, z+way*ha), (xb, y1, z+way*hb)), ((xa, y0, z+way*ha), (xb, y1, z+way*hb), (xb, y0, z+way*hb))], np.tile((0., 0., way), (2, 1)))
            for (xa, ha), (xb, hb) in (((root+.01, high-.02), (x, lip-.022)), ):
                skin.flat("Scorched", [((xa, y0, z+way*ha), (xa, y1, z+way*ha), (xb, y1, z+way*hb)), ((xa, y0, z+way*ha), (xb, y1, z+way*hb), (xb, y0, z+way*hb))], np.tile((0., 0., -way), (2, 1)))
            skin.flat("Worn", [((x, y0, z+way*lip), (x, y1, z+way*lip), (x, y1, z+way*(lip-.022))), ((x, y0, z+way*lip), (x, y1, z+way*(lip-.022)), (x, y0, z+way*(lip-.022)))], np.tile(-X, (2, 1)))
            for yy, side in ((y0, -1.), (y1, 1.)):
                q = [(root+.01, yy, z+way*hinge), (x+long*.24, yy, z+way*mid), (x+long*.09, yy, z+way*(lip+.05)), (x, yy, z+way*lip), (x, yy, z+way*(lip-.022)), (root+.01, yy, z+way*(high-.02))]
                skin.flat("Seal", [(q[0], q[k], q[k+1]) for k in range(1, 5)], np.tile((0., side, 0.), (4, 1)))
        for yy in (-.55, .55):
            skin_box(skin, (root-.04, y+yy*wide, z+way*(high+.075)), (.30, .06, .05), "Steel")
    # Cheeks, cut back at a slant.
    for side in (1., -1.):
        f = [(root+.02, high+.02), (x+long*.30, high*.86), (x+long*.16, high*.30), (x+long*.16, -high*.30), (x+long*.30, -high*.86), (root+.02, -high-.02)]
        slab(skin, [(a, y+side*(wide+.045), z+b) for a, b in f], "Graphite", (0., side, 0.), gap=0., edge=.012, deep=.060)
        slab(skin, [(a, y+side*(wide-.012), z+b) for a, b in f], "Scorched", (0., -side, 0.), gap=0., edge=.004, deep=.02)
    # Throat: hoops, darker the deeper, and the burning wall behind bars.
    at = np.linspace(root, x+throat, 7)
    for k, (a, b) in enumerate(zip(at[:-1], at[1:])):
        s0, s1 = -.012*k-.012, -.012*k-.024
        _tube(skin, [ring(a, s0, s0), ring(b-.05, s1, s1), ring(b-.04, s1-.035, s1-.035), ring(b, s1-.035, s1-.035)], "Scorched" if k < 3 else "Carbon", inward=True)
    end = x+throat
    for k in (-.5, 0., .5):
        skin_box(skin, (end-.12, y, z+k*high), (.05, 2.*wide*.86, .045), "Gun")
    for k in (-.66, -.33, 0., .33, .66):
        skin_box(skin, (end-.09, y+k*wide, z), (.05, .035, 2.*high*.84), "Gun")
    m = ring(end, -.10, -.10)
    i = np.arange(1, 7)
    skin.flat("Drive", np.stack((np.repeat(m[:1], 6, 0), m[i], m[i+1]), 1), np.tile(-X, (6, 1)))
