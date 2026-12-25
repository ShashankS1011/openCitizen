"""What one sees in the intakes of the armoured Wyvern (port; NumPy only): frames that step inwards, two vanes and a splitter with
worn leading edges, and two metres in a fan with a thin light round it. From ten metres the first ship's mouths were black holes.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k, wyvern2_hull as first, wyvern3_lines as body
except ImportError:
    import armour_kit as k
    import wyvern2_hull as first
    import wyvern3_lines as body

X, Y, Z = np.eye(3)
FAN = 2.10                       # where its blades stand; the old one, deep in the dark, was at .66
HUB = np.array((FAN, first.ENGINE_AT, 1.36))
S = np.linspace(0., 10., 97)[:-1]


def ring(x, by, on=0.):
    """The body's section at x, drawn in by so much, as wyvern2_hull._engine draws it."""
    p = body.ENGINE_PORT._over(np.full_like(S, x), S)
    d = (p-p.mean(0))*(0., 1., 1.)
    return p-d/np.linalg.norm(d, axis=1)[:, None]*by+X*on


def _hoop(skin, rows, paint, rub=(0., 0.)):
    """Rings joined to a band that faces the middle or the way out."""
    for a, b, wear in zip(rows[:-1], rows[1:], rub):
        j = (np.arange(len(a))+1) % len(a)
        t = np.concatenate([np.stack((a, a[j], b[j]), 1), np.stack((a, b[j], b), 1)])
        n = k.unit(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]))
        mid = (a.mean(0)+b.mean(0))/2.
        way = (mid-t.mean(1))*(0., 1., 1.)
        ahead = abs(float((a-b).mean(0)[0])) < .004
        n *= np.sign(n[:, 0] if ahead else np.sum(n*way, 1))[:, None]+1e-9
        skin.tris(paint, t, np.repeat(k.unit(n)[:, None], 3, 1), np.tile((wear, .35), (len(t), 3, 1)))


def _vane(skin, a, b, out, paint="Ash"):
    """An upright or a shelf from a to b (its leading edge), .8 m deep, with a worn nose of bare metal."""
    way = k.unit(b-a)
    side = k.unit(np.cross(way, out))
    long = np.linalg.norm(b-a)
    c = k.plane(a, way, out)
    face = [(-.80, .010), (-.62, .034), (-.10, .034), (0., .010)]
    for s in (-1., 1.):
        for (d0, w0), (d1, w1) in zip(face[:-1], face[1:]):
            q = np.array([a+out*d0+side*s*w0, b+out*d0+side*s*w0, b+out*d1+side*s*w1, a+out*d1+side*s*w1])
            t = np.array((q[[0, 1, 2]], q[[0, 2, 3]]))
            n = k.unit(np.cross(t[0, 1]-t[0, 0], t[0, 2]-t[0, 0]))
            n = n*np.sign(n@side*s)
            skin.tris("Steel" if d1 == 0. else paint, t, np.tile(n, (2, 3, 1)), np.tile((.8 if d1 == 0. else .25, .2), (2, 3, 1)))
        for u in np.arange(.12, long-.08, .22):
            p = a+way*u+side*s*.034-out*.20
            k.lathe(skin, p, side*s, [(.011, 0.), (.011, .003), (.005, .004), (0., .003)], "Fastener", 10, .5, .2)
    k.tube(skin, np.array((a, b)), .011, "Steel", 12, .9, .1)
    return c


def build(skin):
    # Four frames, each reaching further in than the one before it, joined by stringers.
    for i, x in enumerate((3.72, 3.34, 2.96, 2.58)):
        by = .088+.026*i
        _hoop(skin, [ring(x, .060, .030), ring(x, by+.030, .030)], "Ash", (.5,))
        _hoop(skin, [ring(x, by+.030, .030), ring(x, by+.030, -.030)], "Ash", (.9,))
    q = np.array([ring(x, .125) for x in np.linspace(3.70, 2.20, 6)])
    for i in range(3, 96, 6):
        k.tube(skin, q[:, i], .013, "Gun", 8, .4, .4)
    # The splitter lies level across the mouth, two uprights stand on it.
    out = k.unit(X-Y*0.)
    def edge(y):
        return 3.30-first.SWEEP*(y-first.ENGINE_AT+.75)/1.6
    a, b = np.array((0., first.ENGINE_AT-1.02, 1.30)), np.array((0., first.ENGINE_AT+1.02, 1.30))
    a[0], b[0] = edge(a[1])+.24, edge(b[1])+.24
    _vane(skin, a, b, out)
    for y in (-.40, .40):
        x = edge(first.ENGINE_AT+y)
        _vane(skin, np.array((x-.10, first.ENGINE_AT+y, .46)), np.array((x+.10, first.ENGINE_AT+y, 2.18)), out)
    # The wall in which the fan runs, its collar, a thin light round it, blades and the hub.
    r = .86
    c = k.plane(HUB-X*.10, Y, Z)
    rim = ring(FAN-.02, .06)
    outline = np.column_stack(((rim-c.at(0., 0.))@Y, (rim-c.at(0., 0.))@Z)) if hasattr(c, "at") else (rim-(HUB-X*.10))[:, 1:]
    k.relief(c, skin, outline, [k.Ring(0., .0), k.Ring(0., .10), k.Ring(.02, .10)], "Dusk", [(k.round_hole((0., 0.), r, 64), [k.Ring(0., .10), k.Ring(-.012, .085), k.Ring(-.012, -.10)], "Seal")])
    k.lathe(skin, HUB, X, [(r+.075, 0.), (r+.075, .030), (r+.060, .045), (r+.018, .045), (r+.004, .030), (r+.004, -.02)], "Stone", 72, .8, .2)
    k.lathe(skin, HUB-X*.020, X, [(r+.003, 0.), (r+.003, .012), (r-.012, .012), (r-.012, 0.)], "Lamp", 72, 0., 0.)
    n = 24
    for i in range(n):
        t = math.tau*i/n
        o, w = np.array((0., math.cos(t), math.sin(t))), np.array((0., -math.sin(t), math.cos(t)))
        rows = []
        for h, twist, chord in ((.25, .55, .115), (.45, .80, .145), (.66, 1.02, .175), (r-.018, 1.18, .190)):
            d = X*math.cos(twist)+w*math.sin(twist)      # along the blade, from its trailing to its leading edge
            m = HUB-X*.075+o*h
            up = k.unit(np.cross(o, d))
            rows.append([m-d*chord*.5, m-d*chord*.1+up*.012, m+d*chord*.5, m-d*chord*.1-up*.004])
        rows = np.array(rows)
        for a, b, front in ((0, 1, 1.), (1, 2, 1.), (2, 3, -1.), (3, 0, -1.)):
            for lo, hi in zip(rows[:-1], rows[1:]):
                t3 = np.array(((lo[a], lo[b], hi[b]), (lo[a], hi[b], hi[a])))
                m = k.unit(np.cross(t3[:, 1]-t3[:, 0], t3[:, 2]-t3[:, 0]))
                centre = np.concatenate((lo, hi)).mean(0)
                m *= np.sign(np.sum(m*(t3.mean(1)-centre), 1))[:, None]
                skin.tris("Steel", t3, np.repeat(m[:, None], 3, 1), np.tile((.7 if b == 2 or a == 2 else .2, .1), (2, 3, 1)))
    k.lathe(skin, HUB-X*.14, X, [(.262, 0.), (.262, .10), (.240, .155), (.185, .250), (.105, .325), (.035, .352), (0., .355)], "Stone", 48, .4, .2)
    k.lathe(skin, HUB-X*.14, X, [(.2645, .060), (.2645, .078)], "Ash", 48, .4, .2)
    # One lamp in the roof to see all this by, sunk between two frames.
    for y in (-.45, .45):
        p = body.ENGINE_PORT._over(np.array((2.77,)), np.array((5.+y,)))[0]-Z*.11
        k.relief(k.plane(p, Y, X), skin, k.rect(-.16, .16, -.05, .05, .015), k.low(.012, -.06, .004), "Gun", [(k.rect(-.14, .14, -.030, .030, .010), k.sunk(.012, .004, .003), "Lamp")])
