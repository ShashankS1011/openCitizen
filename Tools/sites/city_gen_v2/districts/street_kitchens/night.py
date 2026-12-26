"""Evening bar under a cantilevered blade and a neon moon with a wading heron."""
from math import cos, pi, sin, tau
from random import Random

from . import FLOOR
from .common import TABLE, TOP
from .stock import ball, bottle, drape, glass, leaf, litter, stain, tilted, towel, tray, tumbler, turned

STYLE = "night"
STOOL = "stem"


def palette(m):
    return m.darkport, m.graphite, m.slip, m.rose, m.indigo


def coats(m):
    return dict(deck=m.graphite, curb=m.brass, block=m.brass, lid=m.slip, stool=m.silver)


def smooth(points, n=5):
    """Catmull-Rom through drawing points; ends are kept."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(.5 * (2. * v + (w - u) * t + (2. * u - 5. * v + 4. * w - x) * t * t
                                   + (3. * v - u - 3. * w + x) * t ** 3) for u, v, w, x in zip(a, b, c, d)))
    return [*out, points[-1]]


def neon(q, points, coat, *, width=.028, n=4, back=.06, pegs=2, raw=False):
    """A bent tube standing off its backing on small clips. Local +Z is out."""
    line = [(x, y, 0.) for x, y in (points if raw else smooth(points, n))]
    q.cable(line, width, coat, 5)
    for i in range(pegs):
        x, y, _ = line[int((i + .5) / pegs * (len(line) - 1))]
        q.box(x, y, -.5 * back, .02, .02, back + .01, q.silver)
    for x, y, _ in (line[0], line[-1]):
        q.box(x, y, -.3 * back, .034, .034, .6 * back + .03, q.graphite)


# ---------------------------------------------------------------- architecture

ROOF_L, ROOF_R = 2.72, 2.98


def under(x):
    """Lower face of the roof blade."""
    t = (x + 2.2) / 4.4
    return ROOF_L + (ROOF_R - ROOF_L) * t - (.17 - .12 * t)


def _blade(m):
    # Leaning side pylon, the only heavy support.
    rows = []
    for z, y0, y1, w in ((.0, .06, 2.22, .26), (1.2, .1, 2.22, .25), (2.5, .22, 2.22, .24), (3.5, .75, 2.2, .18), (3.95, 1.1, 2.16, .1)):
        x0, x1 = -2.225, -2.225 + w
        c = .035
        rows.append([(x0 + c, y0, z), (x1 - c, y0, z), (x1, y0 + 2. * c, z), (x1, y1, z), (x0, y1, z), (x0, y0 + 2. * c, z)])
    m.loft(rows, m.darkport)
    m.box(-2.1, 1.2, 1.3, .24, 1.96, 2.6, -1, True)
    m.cable([(-2.1, .055, .05), (-2.1, .085, 1.2), (-2.105, .205, 2.5), (-2.135, .735, 3.5), (-2.175, 1.085, 3.95)], .03, m.rose, 5)
    for z in (.28, .34, .4):
        m.box(-2.1, 1.2, z, .262, 1.9, .018, m.brass)
    # Tufted backrest beside the guest.
    for j in range(3):
        for i in range(4):
            y = .46 + .24 * i
            q = m.moved(-1.978, y, .72 + .26 * j, 90.).elevation()
            q.taper(0., 0., 0., .232, .252, .05, ((-.01, 0.), (.012, .0), (.03, .045)), m.indigo, n=1)
            if i and j:
                m.moved(-1.978, y - .12, .59 + .26 * j, 90.).elevation().drum(0., 0., .01, .013, .013, .02, m.brass, 6)
    # Moon phases over the bench: a row of small lamps in brass rims.
    for i, k in enumerate((-.9, -.35, 0., .35, .9)):
        q = m.moved(-1.985, .4 + .23 * i, 1.86 + .05 * sin(pi * i / 4.), 90.).elevation()
        q.drum(0., 0., .0, .088, .088, .03, m.brass, 14)
        q.drum(0., 0., .012, .072, .072, .02, m.slip, 14)
        pts = [(.07 * cos(a), .07 * sin(a)) for a in (pi * (.5 + j / 7.) for j in range(8))]
        if k == 0.:
            q.drum(0., 0., .018, .07, .07, .02, m.honey, 14)
        else:
            s = 1. if k < 0. else -1.
            for (x, y), (u, v) in zip(pts, pts[1:]):
                w = abs(k)
                f = [(s * x, y, 0.), (s * x * w, y, 0.), (s * u * w, v, 0.), (s * u, v, 0.)]
                f = f if s < 0. else f[::-1]
                if abs(y - v) > .001:
                    q.loft([[(a, b, z) for a, b, _ in f] for z in (.018, .029)], m.honey)
    m.box(-1.965, .82, 1.4, .034, 1.02, .03, m.brass)
    m.box(-1.965, .82, .58, .034, 1.02, .03, m.brass)

    # Cantilevered roof, thin at the free edge. Its nose is a long lamp.
    n = 8
    rows = []
    for i in range(n + 1):
        t = i / n
        x = -2.2 + 4.4 * t
        lo, hi = under(x), ROOF_L + (ROOF_R - ROOF_L) * t + .02
        y0 = .17 + .1 * sin(pi * t)
        rows.append([(y0 + .1, lo, x), (2.2, lo, x), (2.24, .5 * (lo + hi), x), (2.2, hi, x), (y0 + .1, hi, x), (y0, .5 * (lo + hi), x)])
    m.section().loft(rows, m.darkport, True)
    m.cable([(-2.19 + 4.38 * i / n, .165 + .1 * sin(pi * i / n), .5 * (under(-2.2 + 4.4 * i / n) + ROOF_L + .28 * i / n)) for i in range(n + 1)],
            .036, m.rose, 5)
    for y in (.75, 1.3, 1.85):
        m.beam((-2.1, y, ROOF_L + .035), (2.18, y, ROOF_R + .032), .05, m.graphite)
    # Slender props on the working side.
    for y in (.33, 2.05):
        m.moved(2.09, y).lathe(((.018, .075), (.05, .075), (.08, .035), (2.6, .03), (under(2.09) - .05, .06), (under(2.09) + .02, .07)), m.silver, 9)
        m.drum(2.09, y, 1.45, .04, .04, 2.85, -1, 8, True)
        m.drum(2.09, y, 1.12, .042, .042, .3, m.brass, 9)
    m.beam((2.09, .33, .55), (2.09, 2.05, 2.5), .016, m.silver, n=5)
    # A star map in the ceiling: small lamps joined by drawn wires.
    stars = ((-1.7, .75), (-1.25, 1.15), (-.85, .8), (-.35, 1.2), (.0, .85), (.3, 1.45), (.75, 1.1), (1.15, 1.5), (1.55, .95), (-1.05, 1.6),
             (.9, .7), (-.2, 1.7))
    for i, (x, y) in enumerate(stars):
        r = .034 if i % 4 == 0 else .022
        m.drum(x, y, under(x) - .002, r + .012, r + .012, .024, m.brass, 7)
        m.drum(x, y, under(x) - .012, r, r, .018, m.honey if i % 3 else m.arc, 7)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (1, 9), (6, 10), (3, 11)):
        (x, y), (u, v) = stars[a], stars[b]
        m.beam((x, y, under(x) - .001), (u, v, under(u) - .001), .009, m.brass, n=4)


MOON = (.5, .085, 3.28)
R = 1.1


def _moon(m):
    q = m.elevation(*MOON)
    ring = lambda r, n, z=0.: [(r * cos(tau * i / n), r * sin(tau * i / n), z) for i in range(n + 1)]
    q.cable(ring(R, 36, -.02), .12, m.darkport, 6)
    q.cable(ring(R, 36, .035), .045, m.rose, 5)
    q.cable(ring(R - .1, 32, -.01), .026, m.arc, 5)
    # Backing slats inside the disc, over the roof only.
    for i in range(9):
        z = -.18 + .135 * i
        half = (max(.02, (R - .015) ** 2 - z * z)) ** .5
        q.box(0., z, -.062, 2. * half, .085, .022, m.graphite)
    for x in (-.62, -.05, .5):
        top = ((R - .01) ** 2 - x * x) ** .5
        q.box(x, .5 * (top - .55), -.08, .04, top + .55, .03, m.darkport)
    # Stays to the roof, stiffened with a truss behind.
    for x in (-.62, .5):
        m.beam((MOON[0] + x, .17, MOON[2] + .5), (MOON[0] + x, .85, under(MOON[0] + x) + .18), .04, m.graphite, n=5)
        m.box(MOON[0] + x, .2, MOON[2] - .42, .05, .12, .16, m.graphite)
    for a in (22., 158., 205., 335.):
        q.moved(R * cos(a * pi / 180.), R * sin(a * pi / 180.), 0., a).box(0., 0., .01, .1, .055, .09, m.silver, cut=.014)
    # The heron, drawn in three gases.
    q = m.elevation(MOON[0], MOON[1] - .005, MOON[2])
    neon(q, ((-.68, .43), (-.44, .56), (-.3, .56), (-.24, .44), (-.34, .27), (-.33, .1), (-.18, -.02), (-.05, -.12), (.18, -.2), (.46, -.17), (.74, -.27)),
         m.arc, n=4, pegs=4)
    neon(q, ((-.66, .41), (-.42, .5), (-.36, .4), (-.45, .24), (-.42, .06)), m.arc, width=.02, n=4)
    neon(q, ((-.27, .3), (-.12, .19), (.14, .19), (.44, .02), (.74, -.27)), m.arc, n=4, pegs=3)
    neon(q, ((-.4, .6), (-.2, .66), (.02, .55)), m.rose, width=.022)
    for k in range(3):
        neon(q, ((-.12 + .1 * k, .11 - .035 * k), (.1 + .1 * k, .06 - .05 * k), (.3 + .1 * k, -.08 - .03 * k)), m.rose, width=.024)
    neon(q, ((.12, -.2), (.09, -.4), (.14, -.62)), m.honey, width=.022, pegs=1)
    neon(q, ((.27, -.2), (.4, -.36), (.24, -.44), (.2, -.4)), m.honey, width=.022, pegs=1)
    q.drum(-.36, .53, -.025, .019, .019, .075, m.honey, 7)
    for k, (x, h) in enumerate(((.62, .6), (.76, .42), (.86, .2))):
        neon(q, ((x - .03, -.5), (x, -.1), (x + (.05 if k % 2 else -.05), h - .1)), m.arc, width=.02, pegs=2)
        q.cable(((x + (.05 if k % 2 else -.05), h - .1, 0.), (x + (.055 if k % 2 else -.06), h + .06, 0.)), .045, m.honey, 6)
    for k in range(3):
        z, w = -.6 - .055 * k, .62 - .13 * k
        neon(q, [(-w + 2. * w * i / 8., z + .016 * (-1) ** i) for i in range(9)], m.arc if k % 2 else m.arc, width=.018, n=2, pegs=2)


# ---------------------------------------------------------------- bar front

def _counter(m):
    # Walnut staves with one replaced, a brass foot rail and low light.
    for i in range(23):
        x = -.875 + .0765 * i
        if abs(x + .17) < .19:
            continue
        m.box(x, .076, .47, .056, .05, .6, m.graphite if i == 17 else m.wood, cut=.018)
    m.box(-.17, .073, .47, .37, .05, .6, m.slip, cut=.02)
    for z, c in ((.165, m.brass), (.776, m.brass)):
        m.box(-.034, .06, z, 1.75, .05, .016, c)
    m.box(-.034, .05, .148, 1.72, .022, .014, m.rose)
    m.box(-.034, .062, .84, 1.79, .036, .02, m.rose)
    m.cable(((-.93, .1, .24), (-.93, .034, .24), (0., .034, .24), (.86, .034, .24), (.86, .1, .24)), .034, m.brass, 7)
    for x in (-.6, .3):
        m.beam((x, .034, .24), (x, .1, .28), .026, m.brass, n=5)
    # A drawn glass below the latch.
    q = m.elevation(-.17, .03, .42)
    neon(q, ((-.095, .16), (.095, .16), (.0, .02), (-.095, .16)), m.arc, width=.014, raw=True, back=.03)
    neon(q, ((0., .02), (0., -.11)), m.arc, width=.014, raw=True, back=.03, pegs=1)
    neon(q, ((-.055, -.12), (.055, -.12)), m.arc, width=.014, raw=True, back=.03, pegs=1)
    neon(q, ((.015, .1), (.075, .215)), m.rose, width=.011, raw=True, back=.03, pegs=1)
    q.drum(.012, .095, 0., .018, .018, .02, m.honey, 8)
    for s, x in ((-1., -.918), (1., .85)):
        for i in range(5):
            m.box(x, .17 + .096 * i, .47, .05, .07, .6, m.wood, cut=.018)
    # Four-way tap bridge. Each handle glows with its own spirit.
    p = m.moved(.45, .37, TOP)
    p.box(0., -.09, .008, .56, .2, .02, m.silver, cut=.02)
    p.box(0., -.09, .02, .52, .16, .008, m.graphite)
    for i in range(9):
        p.box(-.23 + .0575 * i, -.09, .025, .012, .15, .006, m.silver)
    for x in (-.2, .2):
        p.lathe(((-.002, .055), (.02, .055), (.035, .034), (.26, .034), (.3, .045)), m.silver, 10)
    p.cable(((-.29, 0., .32), (.29, 0., .32)), .1, m.silver, 9)
    for s in (-1., 1.):
        ball(p.moved(.29 * s, 0., .275), .045, m.brass, n=8)
    for i, c in enumerate((m.rose, m.arc, m.honey, m.arc)):
        t = p.moved(-.21 + .14 * i, 0., .32)
        t.cable(((0., -.03, 0.), (0., -.09, .0), (0., -.105, -.05)), .028, m.silver, 6)
        t.beam((0., -.07, .01), (0., -.07 - (.045 if i == 2 else 0.), .055), .018, m.brass, n=6)
        k = t.moved(0., -.07 - (.045 if i == 2 else 0.), .05).pitched(24. if i == 2 else 0.)
        k.lathe(((0., .014), (.02, .022), (.12, .017), (.15, .01)), c, 7)
        k.drum(0., 0., .0, .02, .02, .012, m.brass, 7)
    tumbler(p.moved(.07, -.1, .027), .1, .034, m.silver, m.arc, n=9)
    # Two finished drinks, a shaker, bitters and a bucket on ice.
    glass(m.moved(-.55, .2, TOP), .17, .052, m.silver, m.rose, n=10)
    m.moved(-.55, .2, TOP + .15).beam((-.02, 0., 0.), (.055, .01, .06), .007, m.brass, n=4)
    ball(m.moved(-.525, .2, TOP + .145), .013, m.wine, n=6)
    m.moved(-.55, .2, TOP).drum(0., 0., .002, .06, .06, .006, m.wine, 10)
    p = m.moved(-.79, .27, TOP)
    p.lathe(((-.002, .075), (.02, .08), (.17, .112), (.178, .118), (.18, .1), (.14, .1)), m.silver, 12)
    p.drum(0., 0., .14, .1, .1, .02, m.slip, 10)
    for i in range(7):
        a = 2.4 * i
        p.moved(.026 * i ** .5 * 1.2 * cos(a), .026 * i ** .5 * 1.2 * sin(a), .152, 40. * i).pitched(20.).box(0., 0., 0., .036, .034, .034, m.silver)
    b = tilted(p.moved(.02, .02, .05, 40.), 17.)
    bottle(b, .3, .042, m.arc, m.brass, kind=0, band=m.brass)
    for s in (-1., 1.):
        p.moved(.112 * s, 0., .14).elevation().ring(0., 0., 0., .026, .026, .007, .012, m.brass, 8)
    p = m.moved(-.61, .5, TOP)
    p.lathe(((-.002, .034), (.12, .045), (.15, .04), (.185, .02), (.21, .018)), m.silver, 9)
    p.drum(0., 0., .125, .047, .047, .012, m.brass, 9)
    p = m.moved(-.47, .56, TOP)
    p.lathe(((-.002, .02), (.04, .004), (.046, .004), (.075, .024)), m.brass, 8)
    for i, c in enumerate((m.wine, m.wood)):
        bottle(m.moved(-.88 + .07 * i, .5 + .03 * i, TOP), .15, .026, c, m.brass, kind=2, band=m.linen, n=7)
    # Bartender's side: board, peel spirals, a knife and a wet cloth.
    p = m.moved(.36, .585, TOP, 4.)
    p.box(0., 0., .009, .24, .12, .018, m.wood, cut=.018)
    for i in range(3):
        q = p.moved(-.07 + .046 * i, .012 * (-1) ** i, .018)
        q.lathe(((0., .012), (.014, .022), (.022, .023)), m.orange, 8)
        q.drum(0., 0., .023, .019, .019, .003, m.linen, 8)
    p.cable([(.05 + .017 * cos(1.1 * i), .018 * sin(1.1 * i), .021 + .003 * i) for i in range(10)], .008, m.orange, 4)
    p.beam((-.02, -.045, .022), (.06, -.05, .022), .016, m.silver, .004)
    p.beam((.06, -.05, .022), (.12, -.053, .022), .016, m.wine, .012)
    towel(m.moved(.914, .4, .82, 90.), .2, .34, m.linen, m.wine)
    m.beam((.916, .27, .825), (.916, .53, .825), .02, m.brass, n=6)
    for y in (.28, .52):
        m.beam((.86, y, .825), (.922, y, .825), .018, m.brass, n=5)
    q = m.moved(.7, .59, TOP, 20.)
    for i in range(2):
        q.moved(yaw=9. * i).box(0., 0., .006 + .01 * i, .15 - .02 * i, .1, .012, m.linen)


def _rack(m):
    """Stemware hung from the roof over the counter."""
    x0, x1, z = -.88, .84, 2.2
    for y in (.4, .6):
        m.beam((x0, y, z), (x1, y, z), .018, m.brass, n=6)
    for x in (x0, -.02, x1):
        m.beam((x, .36, z), (x, .64, z), .022, m.brass, n=5)
        m.beam((x, .5, z), (x, .5, under(x) + .02), .018, m.brass, n=6)
    for i in range(9):
        if i in (3, 7):
            continue
        x = -.78 + .19 * i
        for y in ((.4, .6) if i % 2 == 0 else (.5,)):
            h, r = (.17, .046) if i % 3 else (.2, .034)
            q = m.moved(x, y if y != .5 else .4, z + .015)
            q.lathe(((-h, .96 * r), (-h, 1.02 * r), (-.8 * h, .92 * r), (-.55 * h, .4 * r), (-.48 * h, .1 * r), (-.06 * h, .12 * r), (-.01 * h, .7 * r),
                     (.03 * h, .7 * r)), m.silver, 7)


def _table(m):
    # Tea-light under a cut shade, one finished glass and one half full.
    p = m.moved(-.9, 1.33, TABLE)
    p.lathe(((-.002, .05), (.015, .055), (.03, .03)), m.brass, 9)
    p.lathe(((.028, .034), (.07, .046), (.13, .03)), m.honey, 8)
    for i in range(6):
        a = tau * i / 6.
        p.beam((.042 * cos(a), .042 * sin(a), .02), (.036 * cos(a + .4), .036 * sin(a + .4), .15), .009, m.brass, n=3)
    p.drum(0., 0., .15, .045, .045, .012, m.brass, 9)
    p = m.moved(-.88, .92, TABLE)
    p.drum(0., 0., .004, .058, .058, .01, m.wine, 12)
    glass(p.moved(z=.008), .18, .056, m.silver, m.honey, n=11)
    p.beam((.0, .01, .16), (-.045, .05, .27), .009, m.rose, n=5)
    q = p.moved(.05, 0., .185, 90.).elevation()
    q.drum(0., 0., 0., .03, .03, .008, m.orange, 9)
    tumbler(m.moved(-.8, 1.12, TABLE), .075, .038, m.silver, m.wood, n=9)
    p = m.moved(-.95, .68, TABLE)
    p.lathe(((-.002, .04), (.012, .045), (.045, .078), (.045, .07), (.03, .06)), m.slip, 11)
    p.drum(0., 0., .034, .066, .066, .01, m.wood, 10)
    for i in range(9):
        a = 2.4 * i
        ball(p.moved(.02 * i ** .5 * 1.05 * cos(a), .02 * i ** .5 * 1.05 * sin(a), .036), .013, m.brass if i % 3 else m.arc, n=5)
    for i in range(3):
        m.drum(-.79 + .034 * i, .66 + .02 * (i % 2), TABLE + .002 + .004 * (i == 2), .017, .017, .006, m.brass, 8)
    m.box(-.93, 1.12, TABLE + .003, .1, .1, .008, m.linen)


# ---------------------------------------------------------------- back bar

HUB = (-.14, 1.63)
RAD = .98


def _bottles(m):
    # Dark ribbed wall with a round, back-lit niche.
    m.box(.02, 2.17, 1.35, 3.98, .1, 2.68, m.darkport, True)
    for i in range(13):
        x = -1.86 + .307 * i
        if abs(x - HUB[0]) < RAD + .02:
            for z0, z1 in ((.9, HUB[1] - ((RAD + .1) ** 2 - (x - HUB[0]) ** 2) ** .5), (HUB[1] + ((RAD + .1) ** 2 - (x - HUB[0]) ** 2) ** .5, 2.62)):
                if z1 - z0 > .06:
                    m.box(x, 2.11, .5 * (z0 + z1), .12, .04, z1 - z0, m.graphite, cut=.012)
        else:
            m.box(x, 2.11, 1.32, .12, .04, 2.6, m.graphite, cut=.012)
    q = m.elevation(HUB[0], 2.115, HUB[1])
    q.drum(0., 0., .0, RAD, RAD, .03, m.indigo, 28)
    q.cable([((RAD + .01) * cos(tau * i / 28.), (RAD + .01) * sin(tau * i / 28.), .03) for i in range(29)], .09, m.brass, 5)
    q.cable([((RAD - .06) * cos(tau * i / 28.), (RAD - .06) * sin(tau * i / 28.), .028) for i in range(29)], .032, m.honey, 5)
    for i in range(7):
        x = -.72 + .24 * i
        half = (RAD * RAD * .84 - x * x) ** .5
        q.box(x, 0., .018, .036, 2. * half, .014, m.honey if i % 2 else m.rose)
    # Back counter with sliding fronts.
    m.box(-.14, 1.9, .46, 2.5, .44, .84, m.darkport, True, cut=.03)
    m.box(-.14, 1.9, .895, 2.58, .47, .05, m.slip, True, cut=.03)
    m.box(-.14, 1.668, .855, 2.4, .03, .016, m.rose)
    for i in range(6):
        x = -1.14 + .4 * i
        m.box(x, 1.68 - (.012 if i == 3 else 0.), .47, .37, .026, .66, m.wood if i % 2 else m.graphite, cut=.02)
        m.box(x + .14, 1.665 - (.012 if i == 3 else 0.), .52, .016, .02, .16, m.brass)
    # Bottles, no two neighbours alike. Gaps mark tonight's favourites.
    rng = Random(9)
    glow = (m.wine, m.wood, m.arc, m.brass, m.indigo, m.honey, m.slip, m.wine, m.silver, m.orange, m.rose, m.wood)
    k = 0
    for row, z in enumerate((.92, 1.29, 1.64, 1.99)):
        half = (max(.1, (RAD - .1) ** 2 - (z + .02 - HUB[1]) ** 2)) ** .5
        if row:
            m.box(HUB[0], 2.0, z - .014, 2. * half + .06, .2, .026, m.slip, True)
            m.box(HUB[0], 1.897, z - .014, 2. * half + .04, .014, .022, m.arc if row == 2 else m.rose)
        n = int(2. * half / .142)
        for i in range(n):
            k += 1
            if rng.random() < .1:
                continue
            x = HUB[0] + (i - .5 * (n - 1)) * 2. * half / n + rng.uniform(-.012, .012)
            h = rng.uniform(.2, .31) * (.9 if row == 3 else 1.)
            c = glow[(k * 5 + row) % 12]
            bottle(m.moved(x, 1.99 + rng.uniform(-.03, .03), z - .001, 40. * i), h, rng.uniform(.034, .046), c,
                   m.brass if k % 3 else m.silver, kind=(k * 7 + row) % 5, band=m.linen if k % 4 == 1 else None, n=6)
    # Mixing tins and a lemon press left on the back counter.
    for x, y, h in ((-1.24, 1.8, .15), (-1.12, 1.76, .12)):
        m.moved(x, y, .92).lathe(((-.002, .036), (h, .048), (h, .042), (.8 * h, .04)), m.silver, 9)
    p = m.moved(.98, 1.86, .92)
    p.box(0., 0., .012, .16, .2, .026, m.graphite, cut=.02)
    p.beam((0., .06, .02), (0., .06, .3), .034, m.brass, n=7)
    p.beam((0., .06, .29), (0., -.13, .36), .026, m.brass, n=6)
    ball(p.moved(0., -.13, .33), .026, m.wine, n=7)
    p.lathe(((.09, .02), (.13, .05), (.14, .05)), m.silver, 9)
    p.beam((0., .06, .12), (0., 0., .12), .022, m.brass, n=5)
    p.beam((0., 0., .14), (0., 0., .325), .016, m.brass, n=5)


def _infusers(m):
    """Three slow glass columns where tomorrow's spirits take their colour."""
    p = m.moved(1.6, 1.93, FLOOR)
    p.box(0., 0., .2, .84, .42, .4, m.graphite, True, cut=.05)
    p.box(0., -.19, .2, .7, .06, .24, m.wood, cut=.02)
    p.box(0., 0., 1.0, .78, .3, 1.7, -1, True)
    for i, (x, c, top) in enumerate(((-.28, m.arc, 1.86), (0., m.rose, 2.1), (.28, m.arc, 1.74))):
        q = p.moved(x, .0)
        q.lathe(((.38, .125), (.42, .125), (.47, .1)), m.brass, 11)
        q.drum(0., 0., .5 * (.46 + top), .082, .082, top - .46, c, 11)
        for k in range(5):
            z = .55 + (top - .62) * k / 4.
            q.drum(0., 0., z, .098, .098, .03 if k % 2 else .05, m.silver if k % 2 else m.brass, 11)
        for s in (0., 120., 240.):
            r = q.moved(yaw=s + 30.)
            r.beam((.096, 0., .45), (.096, 0., top), .016, m.silver, n=4)
        q.lathe(((top - .02, .1), (top + .03, .11), (top + .09, .05), (top + .17, .03)), m.brass, 11)
        # Botanicals resting against the light.
        for k in range(6):
            a = 2.4 * k
            z = .62 + (top - .8) * k / 6.
            leaf(q, (.07 * cos(a), .07 * sin(a), z), (.094 * cos(a + .7), .094 * sin(a + .7), z + .15), .085, m.wood if i == 1 else m.indigo, .2)
        q.cable(((0., -.1, .4), (0., -.17, .42), (0., -.19, .36)), .022, m.brass, 5)
        q.box(0., -.165, .436, .05, .018, .022, m.wood)
    p.cable(((-.28, 0., 2.02), (-.24, 0., 2.16), (-.1, 0., 2.27), (0., 0., 2.25)), .022, m.brass, 5)
    p.cable(((.28, 0., 1.9), (.27, .02, 2.12), (.12, .02, 2.3), (0., 0., 2.26)), .022, m.brass, 5)


def _music(m):
    """A horn player on a walnut cabinet, in the corner behind the guest."""
    p = m.moved(-1.63, 1.84, FLOOR, 12.)
    p.box(0., 0., .4, .58, .5, .76, m.wood, True, cut=.04)
    p.box(0., 0., .03, .62, .54, .07, m.graphite, cut=.05)
    p.box(0., 0., .79, .64, .56, .04, m.wood, True, cut=.05)
    for i in range(5):
        p.box(0., -.252, .2 + .1 * i, .44, .02, .04, m.graphite)
    p.elevation(.0, -.255, .4).ring(0., 0., 0., .17, .17, .022, .03, m.brass, 16)
    p.box(0., 0., .85, .46, .42, .09, m.graphite, True, cut=.05)
    p.drum(.0, -.01, .905, .18, .18, .022, m.darkport, 16)
    p.ring(0., -.01, .918, .12, .12, .012, .006, m.rose, 14)
    p.drum(0., -.01, .92, .05, .05, .012, m.wine, 9)
    p.cable(((.18, .15, .89), (.18, .15, .98), (.12, .06, .97), (.07, -.03, .925)), .018, m.brass, 5)
    p.cable(((.17, .15, .97), (.14, .19, 1.12), (.02, .16, 1.22)), lambda t: .035 + .035 * t, m.brass, 7)
    a, b = (.03, .165, 1.21), (-.05, -.09, 1.5)
    q = p.along(a, b)
    turned_ = ((0., .034), (.1, .05), (.2, .085), (.29, .14), (.36, .23), (.375, .29), (.37, .285), (.345, .22), (.27, .13))
    turned(q, turned_, m.brass, lobes=8, depth=.05, n=16)
    q.drum(0., 0., .275, .13, .13, .012, m.wine, 12)


def _soft(m):
    """Velvet at both working corners, tied back with brass."""
    q = m.moved(2.1, 1.2, 0., 90.)
    top = under(2.1) + .01
    q.beam((-.5, 0., top - .06), (.8, 0., top - .06), .026, m.brass, n=6)
    drape(q, (.32, 0., top - .06), (.82, 0., top - .06), 1.55, 5, m.wine, depth=.03, gather=.42, hem=.01)
    drape(q.moved(.0, 0., 0.), (.46, 0., top - 1.6), (.68, 0., top - 1.6), 1.12, 5, m.wine, depth=.026, gather=1.5, hem=.012)
    q.box(.57, 0., top - 1.6, .25, .1, .06, m.brass, cut=.03)
    # Pendant over the guest, a small copy of the moon.
    for x, y, z, r in ((-1.5, 1.25, 2.12, .13), (1.3, .4, 2.2, .1)):
        m.beam((x, y, z + r), (x, y, under(x) + .01), .012, m.brass, n=5)
        k = m.elevation(x, y, z)
        ring = [(r * cos(tau * i / 14.), r * sin(tau * i / 14.), 0.) for i in range(15)]
        k.cable(ring, .03, m.brass, 5)
        ball(m.moved(x, y, z - .055 - .4 * r), .055, m.honey, n=9)
        m.beam((x, y, z - r), (x, y, z - .05 - .4 * r), .014, m.brass, n=5)


def _wear(m):
    """The evening so far: rings, a spill, citrus twists and a trodden coaster."""
    for x, y, r in ((-.47, .33, .042), (-.44, .29, .036), (.14, .16, .038)):
        m.ring(x, y, TOP + .0005, r, r, .004, .003, m.graphite, 12)
    stain(m.moved(.09, .52, TOP), .03, m.graphite, 3, stretch=1.5)
    for x, y, r, c, k in ((-1.5, .42, .13, m.graphite, 4), (1.2, 1.32, .17, m.slip, 6), (.3, 1.2, .13, m.slip, 8)):
        stain(m.moved(x, y, FLOOR, 40. * k), r, c, k, stretch=1.5)
    m.moved(1.62, .96, FLOOR, 25.).drum(0., 0., .002, .05, .05, .006, m.wine, 10)
    m.moved(.92, 1.12, FLOOR + .002, 25.).box(0., 0., 0., .1, .1, .006, m.linen)
    litter(m, [(-.4 + .22 * i, 1.02 + .4 * ((i * 3) % 7) / 7.) for i in range(7)], (m.orange, m.linen), .035, 3, z=FLOOR)


def _rear(m):
    """Lane side: one long wave of light, a cellar hatch, kegs' ports and vents."""
    q = m.moved(0., 2.222, 0., 180.).elevation()
    for i in range(12):
        x = -1.84 + .334 * i
        q.box(x, 1.32, .0, .16, 2.56, .034, m.graphite, cut=.012)
    neon(q.moved(z=.03), [(-1.7 + .34 * i, 1.75 + .2 * sin(1.15 * i)) for i in range(11)], m.rose, width=.022, n=3, back=.03, pegs=5)
    neon(q.moved(z=.03), [(-1.5 + .34 * i, 1.6 + .2 * sin(1.15 * i + .5)) for i in range(9)], m.arc, width=.018, n=3, back=.03, pegs=4)
    q.box(.9, .62, .016, .74, .74, .03, m.slip, cut=.05)
    q.box(.9, .62, .02, .66, .66, .034, m.darkport, cut=.05)
    q.box(.62, .62, .03, .03, .2, .04, m.brass)
    for i in range(3):
        q.drum(-.4 + .24 * i, .5, .015, .075, .075, .034, m.brass, 10)
        q.drum(-.4 + .24 * i, .5, .025, .045, .045, .026, m.graphite, 8)
    for i in range(6):
        q.box(-1.3, .34 + .075 * i, .018, .6, .034, .03, m.silver if i == 4 else m.slip)


def build(m):
    _blade(m)
    _moon(m)
    _counter(m)
    _rack(m)
    _table(m)
    _bottles(m)
    _infusers(m)
    _music(m)
    _soft(m)
    _wear(m)
    _rear(m)
