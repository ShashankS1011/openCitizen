"""Scavenger's repair booth: a wing for a roof, a crane mast for a corner post."""
from math import cos, pi, sin, tau
from random import Random

from . import FLOOR
from .common import TABLE, TOP
from .fittings import coil, swag
from .stock import ball, bottle, bucket, cloth, hank, leaf, mug, patch, stain, tilted, towel, tray, turned

STYLE = "salvage"
STOOL = "reel"


def palette(m):
    return m.weathered, m.oxide, m.steel, m.honey, m.hide


def coats(m):
    return dict(deck=m.weathered, curb=m.oxide, block=m.tire, lid=m.woodgrain, table=m.woodgrain, stool=m.orange)


# ---------------------------------------------------------------- small parts

def gear(m, r, h, coat, hub, *, teeth=9, n=10):
    m.drum(0., 0., .5 * h, .86 * r, .86 * r, h, coat, n)
    for i in range(teeth):
        m.moved(yaw=360. * i / teeth).box(.9 * r, 0., .5 * h, .24 * r, .26 * r, .96 * h, coat)
    m.drum(0., 0., .55 * h, .3 * r, .3 * r, 1.25 * h, hub, 7)


def bolt(m, r, length, coat):
    m.drum(0., 0., .35 * r, r, r, .7 * r, coat, 6)
    m.drum(0., 0., .5 * length + .5 * r, .5 * r, .5 * r, length, coat, 5)


def odd(m, k, s):
    """One loose component from a sorting bin, roughly s across."""
    k %= 7
    if k == 0:
        bolt(tilted(m.moved(-.3 * s, 0., .3 * s), 80.), .24 * s, .8 * s, m.steel)
    elif k == 1:
        m.pitched(60.).ring(0., 0., .15 * s, .42 * s, .42 * s, .17 * s, .22 * s, m.brass, 8)
    elif k == 2:
        m.box(0., 0., .12 * s, .85 * s, .6 * s, .1 * s, m.tire)
        m.box(.1 * s, 0., .22 * s, .3 * s, .3 * s, .16 * s, m.arc)
        m.box(-.25 * s, .1 * s, .22 * s, .16 * s, .16 * s, .14 * s, m.brass)
    elif k == 3:
        q = tilted(m.moved(-.4 * s, 0., .25 * s), 74.)
        q.drum(0., 0., .4 * s, .2 * s, .2 * s, .8 * s, m.orange, 7)
        q.drum(0., 0., .84 * s, .09 * s, .09 * s, .12 * s, m.steel, 5)
    elif k == 4:
        m.pitched(35.).lathe(((0., .16 * s), (.2 * s, .16 * s), (.3 * s, .3 * s), (.55 * s, .34 * s), (.75 * s, .1 * s)), m.hull, 7)
    elif k == 5:
        m.pitched(50.).drum(0., 0., .2 * s, .4 * s, .4 * s, .2 * s, m.tire, 8)
        m.pitched(50.).drum(0., 0., .22 * s, .2 * s, .2 * s, .24 * s, m.steel, 6)
    else:
        m.cable(((-.4 * s, -.1 * s, .1 * s), (-.1 * s, .2 * s, .35 * s), (.2 * s, -.1 * s, .3 * s), (.45 * s, .15 * s, .12 * s)), .11 * s, m.red, 4)


def bulb(m, r, glow, cap):
    m.lathe(((-1.5 * r, .3 * r), (-1.1 * r, .85 * r), (-.4 * r, r), (.4 * r, .5 * r)), glow, 7)
    m.drum(0., 0., .55 * r, .5 * r, .5 * r, .6 * r, cap, 7)


# ---------------------------------------------------------------- structure

def _lattice(m, a, b, w, coat, bays, *, up=(0., 1., 0.)):
    """Square truss between two points: four chords and alternating lacing."""
    q = m.along(a, b)
    length = sum((v - u) ** 2 for u, v in zip(a, b)) ** .5
    c = ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))
    for x, y in c:
        q.beam((x * w, y * w, 0.), (x * w, y * w, length), .034, coat)
    for i in range(bays):
        z0, z1 = length * i / bays, length * (i + 1) / bays
        for k in range(4):
            u, v = c[k], c[(k + 1) % 4]
            if i % 2:
                u, v = v, u
            q.beam((u[0] * w, u[1] * w, z0), (v[0] * w, v[1] * w, z1), .02, coat, n=3)


def _crane(m):
    m.box(-2.09, .22, .05, .27, .3, .1, m.steel, True, cut=.02)
    _lattice(m, (-2.09, .22, .05), (-2.09, .22, 4.1), .18, m.orange, 11)
    m.box(-2.09, .22, 1.3, .19, .2, 2.56, -1, True)
    m.box(-2.09, .22, 1.32, .23, .23, .1, m.steel, cut=.015)
    m.box(-2.09, .22, 4.12, .26, .26, .08, m.steel, cut=.02)
    # Jib, backstay, sheave and a turbine still on the hook.
    a, b = (-2.09, .22, 4.12), (.55, 1.06, 4.3)
    _lattice(m, a, b, .13, m.orange, 9)
    m.beam((-2.09, .22, 4.12), (-2.09, .22, 4.5), .05, m.steel)
    m.cable(((-2.09, .22, 4.48), (-.8, .63, 4.43), (.5, 1.04, 4.37)), .018, m.tire, 4)
    m.cable(((-2.09, .22, 4.48), (-2.13, 1.4, 3.4), (-2.12, 2.06, 2.55)), .018, m.tire, 4)
    q = m.moved(.48, 1.04, 4.22)
    q.elevation().drum(0., 0., 0., .075, .075, .05, m.steel, 10)
    q.beam((0., 0., 0.), (0., 0., .1), .05, m.steel)
    for s in (-1., 1.):
        q.beam((.03 * s, 0., -.02), (.03 * s, 0., -.34), .012, m.tire, n=4)
    q.box(0., 0., -.36, .11, .06, .1, m.orange, cut=.02)
    q.cable(((0., 0., -.38), (0., 0., -.46), (.05, 0., -.5), (.07, 0., -.45)), .026, m.steel, 5)
    t = q.moved(.03, 0., -.78, -18.)
    for s in (-1., 1.):
        t.beam((0., 0., .29), (.17 * s, 0., .16), .014, m.tire, n=4)
    _turbine(tilted(t.moved(-.32, 0., 0.), 90.), .19, .64)


def _turbine(m, r, length):
    """Axis on local Z, intake at the foot."""
    m.lathe(((0., .8 * r), (.02 * length, r), (.14 * length, 1.02 * r), (.2 * length, .84 * r), (.52 * length, .8 * r),
             (.56 * length, .94 * r), (.62 * length, .94 * r), (.68 * length, .7 * r), (length, .46 * r), (.98 * length, .36 * r)), m.steel, 12)
    m.ring(0., 0., .0, .98 * r, .98 * r, .16 * r, .07 * length, m.brass, 12)
    m.drum(0., 0., -.006, .85 * r, .85 * r, .02, m.tire, 12)
    for i in range(9):
        q = m.moved(yaw=40. * i)
        q.loft([[(.2 * r, -.05 * r, -.03), (.2 * r, .16 * r, -.012), (.2 * r, .16 * r, -.004), (.2 * r, -.05 * r, -.02)],
                [(.84 * r, -.12 * r, -.034), (.84 * r, .2 * r, -.01), (.84 * r, .2 * r, -.003), (.84 * r, -.12 * r, -.026)]], m.hull)
    m.lathe(((-.32 * r, .03 * r), (-.2 * r, .17 * r), (.02, .24 * r)), m.red, 8)
    for i in range(5):
        a = 1.3 * i
        m.cable(((.8 * r * cos(a), .8 * r * sin(a), .25 * length), (1.0 * r * cos(a + .3), 1.0 * r * sin(a + .3), .38 * length),
                 (.84 * r * cos(a + .2), .84 * r * sin(a + .2), .54 * length)), .09 * r, m.brass if i % 2 else m.red, 4)


def _foil(t, *, deep=1.):
    """Aerofoil section at span t: (y, z) points, nose toward the street."""
    x = -2.2 + 4.38 * t
    nose, tail = .05 + .32 * t, 1.86 - .3 * t
    c, z = tail - nose, 2.52 + .42 * t
    form = ((0., .0), (.05, -.045), (.3, -.075), (.7, -.045), (1., -.008), (1., .012), (.7, .055), (.3, .1), (.08, .07))
    return x, [(nose + c * u, z + (1. - .35 * t) * deep * v * 1.15) for u, v in form]


def _roof(m):
    sec = m.section()
    # Skinned wing with a stripped bay near the root: ribs, spars, fuel lines.
    def skin(a, b, coat, n, solid=False, deep=1.):
        rows = []
        for i in range(n + 1):
            x, pts = _foil(a + (b - a) * i / n, deep=deep)
            rows.append([(y, z, x) for y, z in pts])
        sec.loft(rows, coat, solid)
    skin(0., .16, m.hull, 2)
    skin(.36, .62, m.hull, 3)
    skin(.62, .655, m.red, 1, deep=1.03)
    skin(.655, .68, m.hull, 1)
    skin(.68, .74, m.red, 1, deep=1.03)
    skin(.74, .9, m.hull, 2)
    skin(.9, 1., m.cobalt, 1, deep=1.02)
    skin(0., 1., -1, 3, True, .7)
    for t in (.2, .25, .3):
        x, pts = _foil(t, deep=.93)
        sec.loft([[(y, z, x + d) for y, z in pts] for d in (-.012, .012)], m.orange)
    for u in (.12, .42, .74):
        a, b = _foil(.14), _foil(.38)
        ya, yb = (p[1][0][0] + (p[1][4][0] - p[1][0][0]) * u for p in (a, b))
        m.beam((a[0], ya, a[1][0][1] + .03), (b[0], yb, b[1][0][1] + .03), .06, m.steel, .035)
    m.cable(((-1.52, .62, 2.62), (-1.2, .7, 2.66), (-.95, .6, 2.66), (-.6, .66, 2.7)), .036, m.brass, 5)
    m.cable(((-1.52, .9, 2.62), (-1.15, .84, 2.64), (-.6, .95, 2.7)), .026, m.red, 5)
    # Winglet, bent at the tip where it once met a dock.
    m.loft([[(2.12, .42, 2.92), (2.19, .42, 2.92), (2.19, 1.52, 2.92), (2.12, 1.52, 2.92)],
            [(2.15, .72, 3.3), (2.2, .72, 3.3), (2.2, 1.5, 3.3), (2.15, 1.5, 3.3)],
            [(2.11, 1.02, 3.66), (2.145, 1.02, 3.66), (2.145, 1.46, 3.66), (2.11, 1.46, 3.66)]], m.cobalt)
    m.box(2.17, 1.1, 3.12, .066, .62, .07, m.red)
    # Flap, control rods and three patches.
    for a, b, c in ((-1.95, -.72, m.weathered), (-.66, .62, m.hull)):
        ta, tb = ((v + 2.2) / 4.38 for v in (a, b))
        za, zb = _foil(ta)[1][4][1], _foil(tb)[1][4][1]
        ya, yb = _foil(ta)[1][4][0], _foil(tb)[1][4][0]
        m.loft([[(a, ya - .02, za - .02), (a, ya + .3, za - .11), (a, ya + .3, za - .095), (a, ya - .02, za + .02)],
                [(b, yb - .02, zb - .02), (b, yb + .3, zb - .11), (b, yb + .3, zb - .095), (b, yb - .02, zb + .02)]], c)
    # Rusted sheets cover what the wing leaves open at the back.
    _sheet(m, -2.12, -.1, 1.72, 2.25, .15, .055, m.oxide, 15)
    _sheet(m, -.2, 2.12, 1.62, 2.25, .22, .075, m.weathered, 17)
    for a, b, y, up in ((-2.12, -.1, 1.76, .1), (-.2, 2.12, 1.67, .17)):
        m.beam((a, y, 2.375 + .0401 * a + up), (b, y, 2.375 + .0401 * b + up), .05, m.steel, .06)
        for x in (a + .24, b - .24):
            m.beam((x, y, 2.375 + .0401 * x + up), (x, y - .05, _foil((x + 2.2) / 4.38)[1][3][1] + .03), .036, m.oxide)
    for x, z in ((-2.09, 2.32), (2.09, 2.49)):
        m.beam((x, 2.1, .02), (x, 2.1, z), .1, m.oxide, .1, solid=True)
        m.box(x, 2.1, .04, .2, .2, .06, m.steel, cut=.02)
    m.beam((-2.12, 2.1, 2.29), (2.12, 2.1, 2.46), .07, m.oxide, .08)
    # Landing leg from the same ship carries the free corner.
    p = m.moved(2.09, .32)
    p.lathe(((.018, .12), (.05, .12), (.09, .07), (.13, .05)), m.steel, 9)
    p.drum(0., 0., .7, .044, .044, 1.25, m.steel, 9)
    p.lathe(((1.18, .05), (1.2, .082), (1.75, .082), (1.8, .095), (2.6, .09), (2.68, .06), (2.92, .055)), m.hull, 9)
    p.drum(0., 0., 1.45, .078, .078, 2.85, -1, 8, True)
    for z, c in ((1.28, m.red), (1.79, m.steel), (2.5, m.red)):
        p.drum(0., 0., z, .1, .1, .05, c, 9)
    p.cable(((.07, .03, 1.4), (.09, .07, .9), (.06, .07, .4), (.03, .06, .14)), .026, m.tire, 5)
    p.beam((0., .1, 1.9), (0., .62, 2.84), .05, m.steel, n=6)
    p.beam((0., .06, 1.9), (0., .13, 1.9), .06, m.steel, n=6)


def _sheet(m, x0, x1, y0, y1, z0, z1, coat, waves):
    n = waves * 2
    rows = [[(x0 + (x1 - x0) * j / n, y, z + (.018 if j % 2 else -.018) + 2.375 + .0401 * (x0 + (x1 - x0) * j / n)) for j in range(n + 1)]
            for y, z in ((y0, z0), (y1, z1))]
    cloth(m, rows, .012, coat)


def _topside(m):
    # Dish, whip aerials, a cracked solar panel, an air mover.
    p = m.moved(-1.5, 1.5, 2.6)
    p.drum(0., 0., .0, .13, .13, .1, m.steel, 9)
    p.beam((0., 0., 0.), (0., 0., .5), .07, m.steel, n=7)
    q = p.moved(0., -.02, .52, 24.).pitched(52.)
    q.lathe(((-.05, .06), (-.02, .16), (.06, .36), (.15, .52), (.165, .52), (.075, .34), (.0, .12)), m.hull, 16)
    for i in range(3):
        a = tau * i / 3. + .5
        q.beam((.4 * cos(a), .4 * sin(a), .1), (0., 0., .46), .016, m.steel, n=4)
    q.drum(0., 0., .45, .05, .05, .09, m.red, 8)
    q.moved(yaw=100.).loft([[(.2, -.12, .035), (.42, -.09, .115), (.42, .1, .115), (.2, .12, .035)], [(.2, -.12, .043), (.42, -.09, .123), (.42, .1, .123), (.2, .12, .043)]],
                           m.oxide)
    q = m.moved(1.2, 1.02, 2.98, -8.).pitched(24.)
    q.box(0., 0., .1, .98, .66, .03, m.steel)
    for j in range(3):
        for i in range(4):
            if (i, j) != (3, 0):
                q.box(-.354 + .236 * i, -.2 + .2 * j, .118, .216, .18, .014, m.cobalt)
    for s in (-1., 1.):
        m.beam((1.2 + .36 * s, 1.24, 2.86), (1.2 + .36 * s, 1.25, 3.2), .036, m.steel)
        m.beam((1.2 + .36 * s, .78, 2.84), (1.2 + .36 * s, .78, 2.98), .036, m.steel)
    m.beam((1.86, 1.5, 2.8), (1.9, 1.5, 4.1), .03, m.steel, n=5)
    for i in range(5):
        z = 3.3 + .17 * i
        m.beam((1.88 - .19 + .025 * i, 1.5, z), (1.89 + .19 - .025 * i, 1.5, z), .015, m.brass, n=4)
    ball(m.moved(1.9, 1.5, 4.07), .028, m.red, n=6)
    p = m.moved(.0, 1.9, 2.45)
    p.box(0., 0., .13, .46, .4, .34, m.weathered, cut=.03)
    p.drum(0., 0., .31, .17, .17, .05, m.tire, 12)
    for i in range(4):
        p.moved(0., 0., .335, 45. * i).box(0., 0., 0., .33, .02, .016, m.steel)
    # Tarpaulin gathered at the stripped bay, lashed over the leading edge.
    rows = []
    for i in range(6):
        v = i / 5.
        row = []
        for j in range(15):
            u = j / 14.
            fall = max(0., 1. - v / .4)
            fold = sin(2.6 * pi * u + .6) * (1.2 - v)
            x = -1.62 + 1.2 * u + .05 * v * sin(3. * u)
            y = .045 + .028 * sin(4. * pi * u) * fall + .92 * max(0., v - .4) / .6
            z = 2.655 + .23 * u - (.2 + .055 * abs(sin(2. * pi * u)) + .05 * u) * fall + .012 * fold
            row.append((x, max(.015, y), z))
        rows.append(row)
    cloth(m, rows, .012, m.hide, (0., -.5, .85))
    for j in (1, 7, 13):
        x, y, z = rows[0][j]
        m.cable(((x, y + .004, z + .012), (x + .02, .1, z - .06), (x - .02, .2, 2.5 + .01 * j)), .012, m.tire, 3)


# ---------------------------------------------------------------- counter

def _counter(m):
    # Locker door, pressure hatch and a hauler's grille on one frame.
    q = m.elevation(-.62, .1, .47)
    q.plate(.54, .6, .03, m.cobalt, cut=.03, n=1)
    for i in range(5):
        q.moved(0., .2 - .04 * i, .032).pitched(30.).box(0., 0., 0., .34, .034, .008, m.cobalt)
    q.box(.2, -.05, .035, .03, .12, .03, m.steel)
    for y in (-.21, .21):
        q.box(-.26, y, .03, .04, .09, .03, m.steel)
    patch(q.moved(-.06, -.17, .03), .26, .16, m.oxide, m.steel, 2, thick=.008)
    q = m.elevation(-.12, .1, .43)
    q.plate(.42, .52, .028, m.weathered, cut=.1, n=1)
    q.drum(0., -.03, .03, .165, .165, .03, m.steel, 14)
    q.drum(0., -.03, .045, .13, .13, .022, m.orange, 14)
    q.moved(0., -.03, .062).ring(0., 0., 0., .085, .085, .016, .018, m.tire, 12)
    for a in (0., 120., 240.):
        q.moved(0., -.03, .06, a).box(.04, 0., 0., .08, .014, .014, m.tire)
    for i in range(6):
        a = tau * i / 6.
        q.drum(.148 * cos(a), -.03 + .148 * sin(a), .048, .012, .012, .014, m.steel, 6)
    q = m.elevation(.47, .1, .45)
    q.plate(.7, .5, .03, m.oxide, cut=.06, n=1)
    q.plate(.36, .3, .042, m.tire, cut=.04, n=1)
    for i in range(7):
        if i != 4:
            q.box(-.14 + .047 * i, 0., .048, .02, .29, .02, m.steel)
    q.moved(.0, .0, .046).pitched(0.).box(.05, -.05, 0., .02, .2, .02, m.steel)
    for s in (-1., 1.):
        q.drum(.265 * s, .06, .036, .072, .072, .04, m.steel, 12)
        q.drum(.265 * s, .06, .052, .055, .055, .018, m.honey if s < 0. else m.tire, 11)
    q.box(-.02, -.21, .05, .66, .05, .04, m.steel, cut=.015)
    m.cable(((-.86, .05, .135), (-.5, .04, .13), (.5, .04, .13), (.83, .05, .15)), .05, m.steel, 7)
    m.box(-.034, .06, .775, 1.76, .03, .02, m.honey)
    # Spares slung on the guest's end; long stock in a drum on the other.
    g = m.moved(-1.06, .28, .27, -90.).elevation()
    gear(g, .2, .05, m.oxide, m.steel, teeth=11, n=12)
    m.beam((-1.13, .28, .27), (-.89, .28, .27), .04, m.steel, n=6)
    p = m.moved(1.04, .32, .0)
    p.lathe(((.018, .115), (.42, .115), (.42, .1), (.36, .1)), m.cobalt, 10)
    for z in (.1, .3):
        p.drum(0., 0., z, .121, .121, .024, m.steel, 10)
    p.drum(0., 0., .36, .105, .105, .02, m.tire, 9)
    rng = Random(4)
    for i in range(8):
        a, r = 2.4 * i, .028 * i ** .5
        top = (1.4 * r * cos(a), 1.4 * r * sin(a), .75 + .5 * rng.random())
        p.beam((r * cos(a), r * sin(a), .3), top, .016 + .008 * (i % 3), (m.steel, m.brass, m.oxide, m.tire)[i % 4], n=5)


def _drone(m):
    """Survey drone, lid off, one arm removed and its loom drawn out."""
    m.box(.47, .335, TOP + .003, .76, .52, .008, m.tire, cut=.03)
    p = m.moved(.44, .34, TOP + .006, 14.)
    for x in (-.07, .07):
        p.cable(((x, -.12, .008), (x, -.05, .03), (x, .05, .03), (x, .12, .008)), .014, m.steel, 5)
    p.loft([[(a * .8 * cos(t), a * .55 * sin(t), z) for t in (tau * i / 12. for i in range(12))]
            for z, a in ((.03, .12), (.045, .17), (.085, .19), (.088, .17), (.07, .165))], m.hull)
    p.box(0., 0., .078, .262, .15, .012, m.tire, cut=.045)
    for x, y, w, d, h, c in ((-.05, .02, .07, .05, .03, m.orange), (.045, .03, .04, .04, .014, m.brass), (.05, -.03, .05, .03, .02, m.steel),
                             (-.02, -.04, .03, .02, .018, m.arc), (.0, .045, .018, .018, .03, m.red)):
        p.box(x, y, .083 + .5 * h, w, d, h, c)
    # The drawn loom spills over the rim and lies on the mat.
    for x, y, bend, c in ((.02, -.045, .02, m.red), (-.05, -.03, -.03, m.brass), (.06, -.03, .045, m.red)):
        p.cable(((x, y, .083), (x + .3 * bend, y - .035, .112), (x + .8 * bend, -.112, .096), (x + bend, -.136, .04),
                 (x + 1.5 * bend, -.158, .008), (x + 2.6 * bend, -.185 - .3 * abs(bend), .0065)), .0085, c, 4)
    for sx, sy in ((-1., -1.), (-1., 1.), (1., 1.)):
        x, y = .22 * sx, .15 * sy
        p.beam((.1 * sx, .05 * sy, .065), (x, y, .085), .026, m.tire, .02)
        p.drum(x, y, .095, .026, .026, .05, m.steel, 9)
        p.drum(x, y, .12, .012, .012, .02, m.red, 6)
        r = p.moved(x, y, .126, 35. * sx + 60. * sy)
        for s in (0., 180.):
            r.moved(yaw=s).loft([[(.0, -.007, 0.), (.0, .008, .0), (.0, .008, .004), (.0, -.007, .004)],
                                 [(.05, -.014, .004), (.05, .012, -.003), (.05, .012, .0), (.05, -.014, .008)],
                                 [(.12, -.007, .002), (.12, .006, .0), (.12, .006, .003), (.12, -.007, .005)]], m.tire)
    # The fourth arm, screws and the upturned lid.
    q = m.moved(.72, .15, TOP + .02, -24.)
    q.beam((-.11, 0., .0), (.08, 0., .0), .026, m.tire, .02)
    q.drum(.08, 0., .008, .026, .026, .05, m.steel, 9)
    q.cable(((-.11, 0., 0.), (-.15, .02, .0), (-.17, -.01, -.006), (-.2, .01, -.008)), .008, m.red, 4)
    q = m.moved(.77, .46, TOP + .005, 40.)
    q.loft([[(a * .8 * cos(t), a * .55 * sin(t), z) for t in (tau * i / 11. for i in range(11))]
            for z, a in ((0., .07), (.012, .12), (.05, .165), (.052, .15), (.02, .11))], m.hull)
    q.box(0., 0., .022, .1, .024, .006, m.red)
    q = m.moved(.2, .57, TOP)
    q.lathe(((-.001, .05), (.004, .055), (.018, .062), (.018, .054), (.008, .045)), m.steel, 10)
    for i in range(6):
        a = 2.4 * i
        bolt(q.moved(.013 * i ** .5 * 1.2 * cos(a), .013 * i ** .5 * 1.2 * sin(a), .005), .007, .012, m.brass)
    for x, y, a, c, long in ((.39, .575, 8., m.orange, .1), (.52, .565, -12., m.red, .085)):
        q = m.moved(x, y, TOP + .016, a)
        q.beam((-.055, 0., 0.), (.03, 0., 0.), .026, c, n=7)
        q.beam((.03, 0., 0.), (.03 + long, 0., -.006), .01, m.steel, n=5)


def _bench(m):
    # Jointed work lamp clamped at the end, leaning over the job.
    m.box(-.86, .6, TOP + .012, .12, .12, .03, m.steel, cut=.02)
    m.drum(-.86, .6, TOP + .04, .04, .04, .06, m.tire, 9)
    a, b, c = (-.86, .6, TOP + .05), (-.93, .5, TOP + .48), (-.52, .4, TOP + .73)
    for s in (-1., 1.):
        m.beam((a[0], a[1] + .02 * s, a[2]), (b[0], b[1] + .02 * s, b[2]), .016, m.orange, n=5)
        m.beam((b[0], b[1] + .02 * s, b[2]), (c[0], c[1] + .02 * s, c[2]), .016, m.orange, n=5)
    for p, r in ((b, .032), (c, .028)):
        m.elevation(*p).drum(0., 0., 0., r, r, .07, m.steel, 8)
    m.cable((a, (-.98, .56, TOP + .25), b, (-.72, .43, TOP + .66), c), .01, m.tire, 4)
    q = m.along(c, (-.39, .35, TOP + .54))
    q.lathe(((-.05, .025), (.03, .04), (.06, .06), (.15, .125), (.155, .125), (.1, .08)), m.orange, 12)
    q.lathe(((.09, .06), (.125, .075), (.15, .05)), m.honey, 9)
    # Compartment tray, meter with a live trace, iron in its spring, tea.
    p = m.moved(-.7, .2, TOP, -4.)
    p.box(0., 0., .008, .34, .2, .016, m.cobalt)
    for y in (-.1, 0., .1):
        p.box(0., y, .02, .345, .008, .034, m.cobalt)
    for x in (-.17, -.057, .057, .17):
        p.box(x, 0., .02, .008, .205, .034, m.cobalt)
    for i in range(6):
        c = p.moved(-.113 + .113 * (i % 3), -.05 + .1 * (i // 3), .013)
        for k in range(3 if i != 4 else 1):
            odd(c.moved(-.026 + .026 * k, .02 * (-1) ** k, 0., 70. * k + 30. * i), (0, 1, 4, 0, 2, 3)[i], .038)
    p = m.moved(-.66, .43, TOP, -12.).pitched(0.)
    p.box(0., 0., .055, .16, .1, .11, m.orange, cut=.02)
    f = p.elevation(0., -.05, .065)
    f.box(0., .01, .0, .12, .06, .008, m.tire)
    f.cable([(-.05 + .0125 * i, .01 + .018 * sin(1.7 * i), .006) for i in range(9)], .005, m.arc, 4)
    for i in range(3):
        f.drum(-.045 + .045 * i, -.042, .004, .011, .011, .016, m.tire if i else m.red, 6)
    p.cable(((.05, -.05, .02), (.09, -.12, .004), (.17, -.12, .004), (.21, -.05, .004)), .009, m.red, 4)
    p.cable(((-.05, .05, .02), (-.02, .11, .004), (.08, .14, .004), (.16, .12, .004)), .009, m.tire, 4)
    p.box(0., 0., .115, .1, .02, .024, m.tire, cut=.008)
    mug(m.moved(-.48, .16, TOP, 200.), .036, .08, m.red, m.woodgrain, n=9)
    # Oily rag on the rail and a vice on the working edge.
    towel(m.moved(.918, .52, .78, 90.), .19, .3, m.hide, m.tire)
    m.beam((.92, .41, .785), (.92, .63, .785), .018, m.steel, n=5)
    for y in (.42, .62):
        m.beam((.86, y, .785), (.925, y, .785), .018, m.steel, n=5)


def _table(m):
    # The customer's trade: a robot head, a cell, and lunch from a tin.
    p = m.moved(-.86, .82, TABLE, 60.)
    p.drum(0., 0., .012, .06, .06, .026, m.tire, 10)
    p.lathe(((.02, .05), (.035, .085), (.1, .1), (.155, .085), (.19, .035)), m.hull, 11)
    p.drum(0., 0., .1, .102, .102, .02, m.orange, 11)
    for s in (-1., 1.):
        e = p.elevation(.038 * s, -.078, .125)
        e.drum(0., 0., .0, .026, .026, .03, m.tire, 9)
        e.drum(0., 0., .012, .016, .016, .02, m.arc if s < 0. else m.steel, 8)
        p.moved(.1 * s, 0., .12, 90.).elevation().drum(0., 0., 0., .024, .024, .03, m.steel, 8)
    p.beam((.05, .03, .17), (.075, .04, .27), .008, m.steel, n=4)
    ball(p.moved(.075, .04, .262), .011, m.red, n=5)
    for i in range(3):
        p.cable(((-.02 + .02 * i, .05, .02), (-.05 + .04 * i, .1, .012), (-.02 + .03 * i, .15, .006)), .008, (m.red, m.brass, m.arc)[i], 4)
    q = m.moved(-.95, 1.13, TABLE, 82.)
    q.box(0., 0., .02, .2, .13, .04, m.steel, cut=.025)
    q.box(0., 0., .042, .175, .105, .006, m.tire, cut=.02)
    for i in range(2):
        q.moved(-.04 + .075 * i, 0., .045, 8. * i).loft([[(-.035, -.035, 0.), (.035, -.035, 0.), (.035, .035, 0.), (-.035, .035, 0.)],
                                                       [(-.03, -.03, .036), (.032, -.033, .036), (.03, .033, .036), (-.033, .03, .036)]], m.hide)
    q = m.moved(-.76, 1.3, TABLE)
    q.drum(0., 0., .055, .032, .032, .11, m.cobalt, 9)
    q.drum(0., 0., .055, .034, .034, .05, m.arc, 9)
    for z in (.006, .112):
        q.drum(0., 0., z, .037, .037, .016, m.steel, 9)
    mug(m.moved(-.95, 1.4, TABLE, 130.), .04, .075, m.steel, m.woodgrain, n=9)
    m.drum(-.77, 1.08, TABLE + .003, .017, .017, .008, m.brass, 8)
    m.drum(-.8, 1.1, TABLE + .003, .017, .017, .008, m.brass, 8)


# ---------------------------------------------------------------- stores

def _wall(m):
    m.box(0., 2.19, 1.13, 4.1, .05, 2.24, -1, True)
    for x0, x1, top, coat, waves in ((-2.04, -.72, 2.2, m.oxide, 9), (-.8, .74, 2.3, m.weathered, 10), (.66, 2.05, 2.4, m.cobalt, 9)):
        n = 2 * waves
        rows = [[(x0 + (x1 - x0) * j / n, 2.17 + (.02 if j % 2 else -.02), z) for j in range(n + 1)] for z in (.03, top)]
        cloth(m, rows, .012, coat, (0., -1., 0.))
    for z in (.5, 1.5, 2.16):
        m.beam((-2.09, 2.12, z), (2.09, 2.12, z), .05, m.steel, .034)


def _bins(m):
    # Bench with drawers, then a rack of tilted bins, sorted by kind.
    m.box(-.3, 1.92, .44, 1.96, .46, .8, m.tire, True, cut=.02)
    m.box(-.3, 1.91, .87, 2.04, .52, .06, m.woodgrain, True, cut=.02)
    for i in range(4):
        for j in range(2):
            out = .012 if (i, j) == (2, 1) else 0.
            m.box(-1.02 + .48 * i, 1.68 - .5 * out, .25 + .36 * j, .45, .03 + out, .33, (m.weathered, m.orange, m.cobalt, m.oxide)[(i + 2 * j) % 4], cut=.01)
            m.box(-1.02 + .48 * i, 1.669 - out, .3 + .36 * j, .16, .026, .024, m.steel)
    for x in (-1.26, -.3, .66):
        m.box(x, 2.0, 1.57, .035, .22, 1.36, m.steel)
        m.beam((x, 1.9, .9), (x, 1.9, 2.24), .035, m.steel)
    palette_ = (m.orange, m.cobalt, m.weathered, m.red, m.orange, m.cobalt)
    rng = Random(17)
    for row in range(4):
        z = 1.0 + .31 * row
        m.box(-.3, 1.96, z - .02, 1.94, .3, .018, m.steel)
        for i in range(6):
            x = -1.1 + .32 * i
            q = m.moved(x, 1.94, z).pitched(-9.)
            coat = palette_[(i + 2 * row) % 6]
            w = .27
            q.box(0., .02, .006, w, .26, .014, coat)
            q.box(0., -.108, .05, w, .014, .1, coat)
            q.box(0., .145, .09, w, .014, .18, coat)
            for s in (-1., 1.):
                side = [(-.115, 0.), (.15, 0.), (.15, .18), (.05, .18), (-.115, .1)]
                q.section().loft([[(y, h, s * w * .5 + d) for y, h in side] for d in (-.006, .006)], coat)
            q.elevation(0., -.112, .05).box(0., 0., .004, .09, .034, .01, m.hull)
            q.box(0., .015, .05, w - .01, .23, .085, m.tire)
            kind = (i * 3 + row * 2) % 7
            if (i, row) == (4, 1):
                continue
            for k in range(4 if row < 3 else 2):
                odd(q.moved(-.078 + .052 * k, -.06 + .07 * (k % 2) + .02 * rng.random(), .082, 50. * k + 20. * i), kind, .1)
    # A cat-sized service robot sleeping on the top board.
    m.box(-.3, 1.97, 2.25, 2.0, .3, .026, m.woodgrain)
    p = m.moved(-.72, 1.96, 2.262, 12.)
    p.box(0., 0., .05, .3, .18, .07, m.weathered, cut=.03)
    p.box(.17, 0., .07, .1, .13, .09, m.hull, cut=.03)
    for s in (-1., 1.):
        p.elevation(.06 * s, -.09, .03).drum(0., 0., 0., .035, .035, .03, m.tire, 8)
    p = m.moved(.1, 1.97, 2.262)
    p.drum(0., 0., .06, .13, .13, .12, m.red, 10)
    p.drum(0., 0., .06, .135, .135, .02, m.steel, 10)


def _tool(q, kind, c):
    """Tools hang from local (0, 0), drawn facing +Z."""
    q.drum(0., .0, .012, .008, .008, .05, q.steel, 5)
    if kind == 0:
        q.box(0., -.13, .02, .026, .2, .012, q.steel)
        for y, r in ((-.01, .028), (-.25, .034)):
            q.ring(0., y, .02, r, r, .014, .016, q.steel, 8)
    elif kind == 1:
        q.beam((0., .01, .02), (0., -.24, .02), .024, q.woodgrain, n=6)
        q.box(0., -.0, .024, .13, .04, .04, q.tire, cut=.01)
    elif kind == 2:
        for s in (-1., 1.):
            q.cable(((.008 * s, .02, .02), (.0, -.05, .02), (.032 * s, -.12, .02), (.026 * s, -.21, .02)), .017, c, 5)
        q.drum(0., -.05, .022, .018, .018, .02, q.steel, 7)
    elif kind == 3:
        q.beam((0., -.0, .02), (0., -.1, .02), .032, c, n=7)
        q.beam((0., -.1, .02), (0., -.25, .02), .011, q.steel, n=5)
    else:
        q.cable(((-.02, 0., .02), (.24, 0., .02), (.24, -.1, .02)), .014, q.steel, 5)
        q.beam((.0, -.09, .02), (.24, -.09, .02), .006, q.steel, .018)
        q.beam((-.01, .02, .02), (-.05, -.12, .02), .03, c, n=6)


def _tools(m):
    m.box(1.06, 2.1, 1.62, .66, .03, 1.02, m.woodgrain)
    q = m.elevation(1.06, 2.083, 1.62)
    q.rim(0., 0., -.01, .69, 1.05, .03, .02, .028, m.steel, 1)
    layout = ((-.24, .44, 0), (-.15, .44, 0), (-.04, .44, 1), (.12, .44, 2), (.24, .44, 2), (-.25, .11, 3), (-.17, .11, 3), (-.09, .11, 3),
              (.04, .1, 4), (-.22, -.24, 1), (-.02, -.2, 0), (.1, -.2, 2), (.24, -.2, 3))
    for i, (x, y, k) in enumerate(layout):
        q2 = q.moved(x, y, .0, 5. * sin(4. * i))
        _tool(q2, k, (m.red, m.orange, m.cobalt)[i % 3])
    # Cable hanks on pegs, four colours.
    m.box(1.72, 2.13, 1.86, .62, .07, .07, m.steel)
    m.box(1.72, 2.13, 1.32, .62, .07, .07, m.steel)
    for x, z, r, c in ((1.56, 1.7, .14, m.red), (1.87, 1.7, .15, m.tire), (1.56, 1.16, .15, m.orange), (1.87, 1.15, .14, m.arc)):
        m.beam((x, 2.11, z + r + .02), (x, 1.98, z + r + .03), .022, m.steel, n=5)
        hank(m.elevation(x, 2.06, z), r, c if c != m.arc else m.brass, m.steel, turns=3, cord=.026, n=10, seed=int(100. * z + 10. * x))
    # Oscilloscope and amplifier on a crate of motors.
    p = m.moved(1.36, 1.92, FLOOR)
    p.box(0., 0., .3, 1.16, .44, .58, m.weathered, True, cut=.015)
    for i in range(3):
        p.box(-.38 + .38 * i, -.225, .3, .34, .02, .46, m.oxide if i == 1 else m.weathered, cut=.02)
        for k in range(4):
            p.box(-.38 + .38 * i, -.235, .16 + .07 * k, .24, .02, .026, m.tire)
    p.box(0., 0., .6, 1.2, .48, .04, m.woodgrain, True)
    s = p.moved(-.3, .02, .62, 6.)
    s.box(0., 0., .15, .42, .32, .3, m.tire, cut=.02)
    f = s.elevation(-.05, -.16, .16)
    f.plate(.26, .2, .016, m.steel, cut=.03, n=1)
    f.box(0., 0., .014, .22, .16, .008, m.tire)
    f.cable([(-.1 + .0167 * i, .05 * sin(1.05 * i) * (1. if i < 7 else .5), .02) for i in range(13)], .008, m.arc, 4)
    for i in range(4):
        f.drum(.18, .075 - .05 * i, .008, .016, .016, .026, m.hull if i % 2 else m.orange, 7)
    s.cable(((-.12, 0., .3), (-.12, 0., .35), (0., 0., .35), (.12, 0., .35), (.12, 0., .3)), .02, m.steel, 5)
    # Electric motors with bright windings.
    for i, (x, y) in enumerate(((.12, -.08), (.42, .02))):
        r = .1 - .015 * i
        q = tilted(p.moved(x - .12, y, .62 + r), 90.)
        q.drum(0., 0., .12, r, r, .2, m.cobalt if i else m.red, 11)
        q.drum(0., 0., .12, .84 * r, .84 * r, .24, m.brass, 10)
        q.drum(0., 0., .14, .02, .02, .34, m.steel, 6)
        for k in range(6):
            q.moved(yaw=60. * k).box(r, 0., .12, .02, .026, .19, m.cobalt if i else m.red)
    odd(p.moved(.3, -.16, .62), 5, .12)
    coil(p.moved(.1, -.18, .624), .035, .1, 4, .012, m.steel, n=7)


def _heap(m):
    """Finds not sorted yet, stacked behind the guest."""
    p = m.moved(-1.68, 1.86, FLOOR)
    p.box(0., .04, .42, .56, .36, .84, -1, True)
    for i in range(3):
        q = p.moved(.02 * sin(4. * i), .02 * cos(3. * i), .165 * i, 25. * i)
        q.lathe(((.0, .2), (.03, .27), (.08, .285), (.13, .27), (.16, .2), (.15, .14), (.01, .14)), m.tire, 13)
        q.ring(0., 0., .08, .292, .292, .02, .03, m.tire, 13)
    p.drum(0., 0., .25, .15, .15, .46, m.steel, 10)
    _turbine(p.moved(.02, .02, .54, 20.), .23, .62)
    for x, y, h, c in ((-.31, .16, 1.25, m.red), (.33, .15, 1.05, m.hull)):
        q = p.moved(x, y)
        q.lathe(((0., .075), (.03, .085), (h - .16, .085), (h - .06, .04), (h, .034)), c, 9)
        q.drum(0., 0., h, .045, .045, .04, m.brass, 8)
        q.ring(0., 0., .22, .088, .088, .01, .05, m.steel, 9)
    # Folded walker leg and a bent panel leaning on the sheet wall.
    m.cable(((-1.24, 1.62, .06), (-1.3, 1.9, .5), (-1.22, 1.78, .95), (-1.3, 2.08, 1.45)), .07, m.tire, 6)
    for y, z in ((1.9, .5), (1.78, .95)):
        m.moved(-1.3 if y > 1.8 else -1.22, y, z, 90.).elevation().drum(0., 0., 0., .06, .06, .12, m.orange, 9)
    m.box(-1.24, 1.62, .045, .14, .18, .05, m.steel, cut=.03)
    m.loft([[(-1.98, 1.98, .03), (-1.9, 1.98, .03), (-1.9, 2.0, .03), (-1.98, 2.0, .03)], [(-2., 2.1, 1.8), (-1.4, 2.1, 1.7), (-1.4, 2.12, 1.7), (-2., 2.12, 1.8)]],
           m.hull)


def _lamps(m):
    line = swag(m, (-1.95, .16, 2.36), (.1, .24, 2.48), .1, m.tire, diameter=.014, steps=10)
    for i in range(6):
        x, y, z = line((i + .5) / 6.)
        bulb(m.moved(x, y, z - .035), .038, m.honey if i != 3 else m.tire, m.tire)
    line = swag(m, (.1, .24, 2.48), (2.03, .3, 2.6), .12, m.tire, diameter=.014, steps=10)
    for i in range(5):
        x, y, z = line((i + .5) / 5.)
        bulb(m.moved(x, y, z - .035), .038, m.honey, m.tire)
    for x, y in ((-1.95, .16), (.1, .24), (2.03, .3)):
        z = 2.36 if x < -1. else 2.48 if x < 1. else 2.6
        m.beam((x, y, z - .02), (x + (.02 if x > 1. else 0.), y + .08, z + .28), .016, m.steel, n=4)
    # Tube lights fixed to the ribs, one hanging by its lead.
    for x, y, a in ((-.5, 1.1, 0.), (.95, 1.15, 0.)):
        z = 2.52 + .42 * (x + 2.2) / 4.38 - .1
        m.box(x, y, z + .02, .9, .09, .05, m.tire)
        m.box(x, y, z - .014, .82, .04, .03, m.arc)
        for s in (-1., 1.):
            m.box(x + .4 * s, y, z + .08, .03, .05, .14, m.steel)


def _wear(m):
    """Oil, a drained battery, dropped fixings and the lamp's extension lead."""
    for x, y, r, c, k, s in ((.35, 1.28, .27, m.tire, 3, 1.5), (1.52, .86, .2, m.tire, 5, 1.2), (.86, 1.12, .1, m.tire, 8, 1.), (1.36, 1.5, .13, m.oxide, 6, 1.5),
                             (-1.52, .42, .17, m.tire, 11, 1.3)):
        stain(m.moved(x, y, FLOOR, 31. * k), r, c, k, stretch=s)
    for i in range(7):
        x, y = .05 + .27 * i, 1.0 + .47 * ((i * 5) % 7) / 7.
        if i % 2:
            m.drum(x, y, FLOOR + .004, .016, .016, .01, m.brass, 6)
        else:
            m.moved(x, y, FLOOR + .005, 50. * i).box(0., 0., 0., .05, .011, .011, m.steel)
    # Scratches and burn marks around the job.
    for i in range(6):
        m.moved(-.3 + .19 * i if i > 1 else -.9 + .1 * i, .115 + .012 * (i % 3), TOP, 24. * i).box(0., 0., 0., .08, .003, .003, m.tire)
    stain(m.moved(-.44, .56, TOP), .045, m.tire, 4, stretch=1.4)


def _rear(m):
    """Lane side: generator, patches, coax and stacked sheet."""
    q = m.moved(1.1, 2.19, .0, 180.)
    e = q.elevation()
    e.box(0., .5, .02, .8, .62, .07, m.orange, cut=.03)
    for i in range(6):
        e.box(-.1, .36 + .055 * i, .058, .46, .024, .014, m.tire)
    e.drum(.27, .6, .05, .07, .07, .03, m.steel, 10)
    e.drum(.27, .4, .05, .05, .05, .03, m.red, 8)
    e.cable(((-.3, .8, .03), (-.3, 1.3, .04), (-.24, 1.9, .04), (-.24, 2.3, .04)), .05, m.tire, 6)
    e.cable(((.3, .8, .02), (.36, 1.2, .03), (.9, 1.36, .02), (1.4, 1.3, .03), (1.7, 1.7, .02), (1.72, 2.25, .02)), .03, m.red, 5)
    e = m.moved(0., 2.2, 0., 180.).elevation()
    patch(e.moved(.4, 1.55, .0), .56, .48, m.hull, m.steel, 5, thick=.014)
    patch(e.moved(1.5, .9, .0), .5, .7, m.weathered, m.steel, 6, thick=.014)
    patch(e.moved(-1.3, 1.6, .0), .46, .4, m.oxide, m.steel, 7, thick=.014)
    hank(e.moved(.1, .75, -.008), .2, m.tire, m.steel, turns=3, cord=.022, n=11, seed=9)


def build(m):
    _crane(m)
    _roof(m)
    _topside(m)
    _counter(m)
    _drone(m)
    _bench(m)
    _table(m)
    _wall(m)
    _bins(m)
    _tools(m)
    _heap(m)
    _lamps(m)
    _wear(m)
    _rear(m)
