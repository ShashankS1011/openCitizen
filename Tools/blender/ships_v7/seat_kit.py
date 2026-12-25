"""What the seats of the armoured ships have in common: a padded, sewn cover with a hood over the displays, switches, keys, knobs,
labels. NumPy only; metres, +X forward, +Y port, +Z up. (wyvern3_dash.py, fighter3_dash.py)
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

import numpy as np

from armour_kit import Plating, Ring, Z, bar, block, bolts, flush, lathe, low, plane, rect, relief, route, shaped, soft, soft_line, sunk, tube, unit
from shrike_skin import Surface, pchip, smooth
from wyvern_ink import engrave

PAD = lambda up, gap=.0025: [Ring(gap, -.010, dirt=.4), Ring(gap, up-.0055), Ring(gap+.0022, up-.0022), Ring(gap+.0065, up), Ring(gap+.03, up)]


def stitch(cover, skin, line, by=0.):
    """Two threads run along a seam: short stitches, each a grain of rice."""
    line = soft_line(line, .02, .02)
    d = np.linalg.norm(np.diff(line, axis=0), axis=1)
    at = np.concatenate(([0.], np.cumsum(d)))
    pitch, long = .0115, .0068
    way = np.gradient(line, at, axis=0)
    for side in ((-1., 1.) if by else (0.,)):
        for a in np.arange(.02, at[-1]-.02, pitch):
            p = np.array([np.interp(a+k, at, line[:, i]) for k in (0., long) for i in (0, 1)]).reshape(2, 2)
            w = unit(np.array([np.interp(a, at, way[:, i]) for i in (0, 1)]))
            p = p+side*by*np.array((-w[1], w[0]))
            q, n, _, _ = cover.frame(p)
            m = q.mean(0)+n[0]*.0092
            x = unit(q[1]-q[0])
            block(plane(m, x, np.cross(n[0], x)), skin, (0., 0.), (long, .0017), "Thread", foot=-.002, top=.0010, bevel=.0004)


@dataclass
class Cover:
    """The cover over a dash as a field of heights. `rim`: rows of (|y|, x of the pilot's edge, height there). `old`: the height of
    the shelf it runs out into, `wide`: half its width at x. Seams are lines from edge to glass at |y| in `seams`, crossed at `rows`."""
    rim: tuple
    old: Callable
    wide: Callable
    end: float                                  # where it meets the glass
    seams: tuple = (.150, .452, .600)
    rows: tuple = (8.02, 7.92, 7.86)            # x of the first cross seam at each of the seams
    aft: tuple = (8.44, 8.36)                   # of the second one, at the first and the last seam
    foot: float = 8.64                          # where the sewn pieces end
    blend: float = .62                          # how far the hood runs out into the shelf
    hollow: float = .47                         # half the width that is closed from below: what the displays stand under
    slot: bool = True                           # the slot for warm air at the foot of the glass
    lid: Callable = None                        # how high it may stand at (x, y): under the rolled edge of the sill
    flat: bool = False                          # hard plates with straight edges and screws in place of sewn pads

    def __post_init__(self):
        self.rim = np.array(self.rim, float).T
        self.at = Surface(lambda x, y: np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), self.top(x, y)), -1), (.045, .035), 1.)
        self.frame = self.at.frame

    def _along(self, v, y):
        return np.interp(np.abs(y), self.rim[0], v) if self.flat else pchip(self.rim[0], v, np.abs(y))

    def edge(self, y):
        return self._along(self.rim[1], y)

    def high(self, y):
        return self._along(self.rim[2], y)

    def top(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        e = self.edge(y)
        t = smooth(x, e+.06, e+self.blend)
        z = self.high(y)*(1.-t)+self.old(x, y)*t
        if self.lid:
            z = np.minimum(z, self.lid(x, y))
        # The rim turns down in a small radius.
        return z-.010*np.clip(1.-(x-e)/.020, 0., 1.)**2

    def pads(self, skin):
        """The padded pieces over a dark bed, and the seams sewn."""
        out = float(self.rim[0][-1])
        edge, top, wide, end = self.edge, self.top, self.wide, self.end
        ys = np.unique(np.concatenate((np.linspace(-out, out, 73), *(s*np.linspace(self.seams[1]-.05, self.seams[2], 14) for s in (-1., 1.)))))
        # The bed follows the edge, so its lines run from edge to glass.
        def bed(a, y):
            a, y = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float))
            x = edge(y)+.002+(end-edge(y)-.002)*a
            yy = np.clip(y, -wide(x)*.995, wide(x)*.995)
            return np.stack((x, yy, top(x, yy)-.009), -1)
        old = Plating()
        Surface(bed, (.05, .05), 1.).grid(old, "Seal", np.linspace(0., 1., 60), ys, 0.)
        skin.add(old.both())
        A, B, C = self.seams
        a1, b1, c1 = self.rows
        a2, c2 = self.aft
        f = self.foot
        e = lambda *y: [(float(edge(k))+.004, k) for k in y]
        rim = lambda x, y: (x, float(math.copysign(min(abs(y), wide(x)-.018), y)))
        run = lambda x0, x1, s: [rim(x, s*9.) for x in np.linspace(x0, x1, 7)]
        side = float(edge(out))+.04
        pieces = [e(*np.linspace(-A, A, 7))+[(a1, A), (a1+.04, 0.), (a1, -A)], [(a1, A), (a1+.04, 0.), (a1, -A), (a2, -A), (a2+.03, 0.), (a2, A)]]
        if f > a2+.05:
            pieces.append([(a2, A), (a2+.03, 0.), (a2, -A), (f, -A), (f+.01, 0.), (f, A)])
        for s in (-1., 1.):
            pieces += [e(*(s*np.linspace(A, B, 9)))+[(b1, s*B), (a1, s*A)],
                       e(*(s*np.linspace(B, C, 7)))+[(c1, s*C), (b1, s*B)],
                       e(*(s*np.linspace(C, out-.055, 7)))+run(side, c1-.06, s)+[(c1, s*C)],
                       [(a1, s*A), (b1, s*B), (c1, s*C), (c2, s*C), (a2, s*A)],
                       [(c1, s*C)]+run(c1-.06, c2, s)[1:]+[(c2, s*C)]]
            if f > a2+.05:
                pieces.append([(a2, s*A), (c2, s*C)]+run(c2, f-.02, s)+[(f, s*A)])
        if self.flat:
            for q in pieces:
                relief(self.at, skin, q, [Ring(.003, -.010, dirt=.5), Ring(.003, .0045, rub=.4), Ring(.0065, .008, rub=.6), Ring(.03, .008)], "Hood")
                q, m = np.array(q), np.mean(q, 0)
                turn = np.abs(np.cross(q-np.roll(q, 1, 0), np.roll(q, -1, 0)-q)) > 2.e-3
                flush(self.at, skin, [k+(m-k)*min(.4, .026/np.linalg.norm(m-k)) for k in q[turn]], .008, .0042)
            pieces = ()
        for q in pieces:
            relief(self.at, skin, q, PAD(.008), "Hood")
        for s in () if self.flat else (-1., 1.):
            lines = [[(float(edge(A))+.03, s*A), (a1, s*A), (a2, s*A)]+([(f-.01, s*A)] if f > a2+.05 else []), [(float(edge(B))+.03, s*B), (b1-.01, s*B)], [(float(edge(C))+.03, s*C), (c1, s*C), (c2-.01, s*C)],
                     [(a1, s*A), (b1, s*B), (c1, s*C), (c1-.06, s*(float(wide(c1-.06))-.05))]]
            if f > a2+.05:
                lines.append([(a2, s*A), (c2, s*C), (c2, s*(float(wide(c2))-.05))])
            for line in lines:
                stitch(self, skin, line, .010)
        if self.slot:
            self.warm(skin)

    def warm(self, skin):
        """Behind the pads a frame of metal with one long slot each side: warm air for the glass."""
        x = self.foot
        for s in (-1., 1.):
            a, b = (x+.025, x+.260), (s*.03, s*(float(self.wide(x+.16))-.04))
            q = [(a[0], b[0]), (a[1], b[0]), (a[1], b[1]*.93), (a[0], b[1])]
            slot = rect(x+.095, x+.150, min(b[0]+s*.05, b[1]*.86), max(b[0]+s*.05, b[1]*.86), .012)
            relief(self.at, skin, q, low(.004, -.010, .003, .003), "Carbon", [(slot, sunk(.004, -.016, .002), "Seal")])
            for d in (.110, .123, .136):
                bar(self.at, skin, [(x+d, b[0]+s*.055), (x+d, b[1]*.855)], shaped(.0028, -.014, .001, .0008), "Graphite", fine=.08)
            bolts(self.at, skin, [(x+.06, s*k) for k in np.arange(.09, abs(b[1])-.05, .14)]+[(x+.21, s*k) for k in np.arange(.09, abs(b[1])*.9, .14)], .004, .0042)

    def lip(self, skin):
        """The rolled edge of the cover and the shadow under it."""
        out = float(self.rim[0][-1])-.04
        y = np.linspace(-out, out, 129)
        e, z = self.edge(y), self.high(y)
        p = np.stack((e+.004, y, z-.0145), -1)
        if self.flat:
            # A bent sheet: a straight front edge with a chamfer, no roll.
            for y0, y1 in zip(*(lambda k: (k[:-1], k[1:]))(np.unique(np.concatenate((-self.rim[0], self.rim[0]))).clip(-out, out))):
                if y1-y0 < .004:
                    continue
                a, b = (np.array((float(self.edge(k))+.004, k, float(self.high(k))-.014)) for k in (y0, y1))
                way, deep = unit(b-a), np.linalg.norm(b-a)/2.
                n = unit(np.cross(way, Z))*(1. if np.cross(way, Z)[0] < 0. else -1.)
                low_edge = plane((a+b)/2., way if np.cross(way, np.cross(n, way))@n > 0. else -way, np.cross(n, way) if np.cross(way, np.cross(n, way))@n > 0. else -np.cross(n, way))
                relief(low_edge, skin, rect(-deep, deep, -.011, .011), [Ring(0., -.02), Ring(0., .0075, rub=.4), Ring(.003, .0105, rub=.8), Ring(.006, .0105)], "Hood", shade=False)
        else:
            tube(skin, p, .0115, "Hood", 16, 0., .1)
        for s in () if self.flat else (-1., 1.):         # its seam lies underneath, a piping along the front
            tube(skin, np.stack((e-.0078, y, z-.0150), -1)[(y*s) >= 0.], .0022, "Thread", 8, 0., 0.)
        rows = [p+(.004, 0., -.010), p+(.050, 0., -.014), p+(.110, 0., -.016)]
        among = np.abs(y) < self.hollow
        for a, b in zip(rows[:-1], rows[1:]):
            a, b = a[among], b[among]
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            old = Plating()
            old.tris("Seal", t, np.tile((0., 0., -1.), (len(t), 3, 1)))
            skin.add(old.both())


def toggle(chart, skin, at, guard=False, up=True, tip="Steel", cage="Guard"):
    o, n, da, db = (k[0] for k in chart.frame([at]))
    lathe(skin, o, n, [(.0105, 0.), (.0105, .0022), (.0085, .0030), (.0085, .0062), (.0060, .0070), (.0048, .0100), (0., .0100)], "Steel", 6, .5, .2, unit(da))
    d = unit(n+unit(db)*(.42 if up else -.42))
    lathe(skin, o+n*.008, d, [(.0024, 0.), (.0030, .015), (.0048, .0200), (.0050, .0245), (.0036, .0275), (0., .0280)], tip, 14, .5, .1)
    if guard:
        for k in (-1., 1.):
            q = [(at[0]+k*.0155, at[1]-.017, 0.), (at[0]+k*.0155, at[1]-.017, .024), (at[0]+k*.0155, at[1]+.017, .024), (at[0]+k*.0155, at[1]+.017, 0.)]
            tube(skin, route(chart, q, .010, .01), .0021, cage, 8, .4, .1)


def knob(chart, skin, at, r=.015, turn=.5):
    o, n, da, db = (k[0] for k in chart.frame([at]))
    way = unit(da)*math.sin(turn)+unit(db)*math.cos(turn)
    lathe(skin, o, n, [(1.45*r, 0.), (1.45*r, .0018), (1.32*r, .0030), (1.06*r, .0030), (1.06*r, .0060), (r, .0072), (.95*r, .0190), (.84*r, .0210), (0., .0210)], "Carbon", 12, .5, .1, way)
    c = plane(o+n*.0210, np.cross(way, n), way)
    block(c, skin, (0., r*.42), (.0026, r*.72), "Mark", foot=-.001, top=.0008, bevel=.0003)
    for k in np.linspace(-2.3, 2.3, 9):
        d = np.array((math.sin(k), math.cos(k)))
        block(chart, skin, np.asarray(at)+d*r*1.75, (.0014, .0042), "Mark", foot=0., top=.0006, turn=-k, bevel=.0002)


def key(chart, skin, at, lamp, size=(.024, .019)):
    """A push key in its own well; a thin line of light under the legend."""
    a, b = size
    relief(chart, skin, soft(rect(at[0]-a/2-.0030, at[0]+a/2+.0030, at[1]-b/2-.0030, at[1]+b/2+.0030), .004), [Ring(0., .0002), Ring(0., .0010), Ring(.0008, .0014, rub=.6), Ring(.0020, .0014)], "Seal", shade=False)
    relief(chart, skin, soft(rect(at[0]-a/2, at[0]+a/2, at[1]-b/2, at[1]+b/2), .003), [Ring(0., 0.), Ring(0., .0052, rub=.4), Ring(.0012, .0064, rub=.9), Ring(.004, .0062)], "Slate", shade=False)
    block(chart, skin, (at[0], at[1]-b*.26), (a*.55, .0016), lamp, foot=.005, top=.0068, bevel=.0002)


def word(marks, chart, text, at, tall=.0052, paint="Mark"):
    o, n, da, db = (k[0] for k in chart.frame([at]))
    engrave(marks, text, o+n*.0006, unit(da), unit(db), tall, paint, 13., .24)


