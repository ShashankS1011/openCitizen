"""Fruit and flower market below a living tree on old verdigris hoops."""
from math import cos, pi, sin, tau
from random import Random

from . import FLOOR
from .common import TABLE, TOP
from .fittings import swag
from .stock import (ball, bucket, bush, cloth, crate, flower, heap, horn, leaf, litter, spray, stain, tumbler, turned)

STYLE = "garden"
STOOL = "tripod"


def palette(m):
    return m.woodgrain, m.bronze, m.timber, m.warm, m.hide


def coats(m):
    return dict(curb=m.bronze, block=m.bronze, lid=m.timber)


ROWS = (.2, .83, 1.46, 2.09)
TIE = 2.42


def arch(x):
    return TIE + .02 + .7 * max(0., 1. - (x / 2.09) ** 2) ** .5


def _melon(m, r, coat, stalk):
    turned(m, ((0., .45 * r), (.45 * r, .95 * r), (1.15 * r, .96 * r), (1.7 * r, .3 * r)), coat,
           lobes=5, depth=.09, n=10)
    m.beam((0., 0., 1.65 * r), (.12 * r, 0., 2.1 * r), .16 * r, stalk, n=4)


def _pear(m, r, coat, stalk):
    m.lathe(((0., .5 * r), (.5 * r, r), (1.1 * r, .8 * r), (1.8 * r, .4 * r), (2.15 * r, .2 * r)), coat, 7)
    leaf(m, (0., 0., 2.05 * r), (.9 * r, .2 * r, 2.5 * r), .6 * r, stalk)


def _urchin(m, r, coat, spine):
    ball(m, .78 * r, coat, n=6)
    for i in range(8):
        w = .95 - 1.15 * (i + .5) / 8.
        a, k = 2.4 * i, (1. - w * w) ** .5
        leaf(m, (.6 * r * k * cos(a), .6 * r * k * sin(a), .75 * r + .55 * r * w),
             (1.15 * r * k * cos(a), 1.15 * r * k * sin(a), .75 * r + 1.1 * r * w), .2 * r, spine, .5)


def _pod(m, r, coat, tip):
    horn(m, 3.1 * r, 1.25 * r, .5 * r, coat, n=6, steps=4)
    ball(m.moved(1.5 * r, 0., .1 * r), .24 * r, tip, n=5)


def _cabbage(m, r, core, frill):
    ball(m, .8 * r, core, n=7)
    for i in range(7):
        a = 2.4 * i
        leaf(m, (.35 * r * cos(a), .35 * r * sin(a), .1 * r), (1.15 * r * cos(a), 1.15 * r * sin(a), (.8 + .1 * (i % 3)) * r),
             1.1 * r, frill, .2)


def fruit(m, kind, r):
    """One of six odd crops. Colours follow the species."""
    if kind == 0:
        _melon(m, r, m.orange, m.leaf)
    elif kind == 1:
        _pear(m, .86 * r, m.sage, m.leaf)
    elif kind == 2:
        _urchin(m, r, m.wine, m.orange)
    elif kind == 3:
        _pod(m, .8 * r, m.indigo, m.sage)
    elif kind == 4:
        _cabbage(m, r, m.leaf, m.fabric)
    else:
        ball(m, .86 * r, m.wine if kind == 5 else m.linen, n=7)
        leaf(m, (0., 0., 1.5 * r), (.8 * r, .3 * r, 1.75 * r), .5 * r, m.leaf)


# ---------------------------------------------------------------- frame

def _scroll(m, r, coat):
    """Forged volute in a local XY plane, springing from the origin toward +X."""
    pts = [(0., -1.7 * r, 0.), (.1 * r, -.8 * r, 0.)]
    for i in range(9):
        a, k = pi - i * .74, r * (1. - .085 * i)
        pts.append((r + k * cos(a), k * sin(a), 0.))
    m.cable(pts, .028, coat, 4)


def _frame(m):
    for sx in (-1., 1.):
        for y in (ROWS[0], ROWS[-1]):
            p = m.moved(2.09 * sx, y)
            p.drum(0., 0., 1.24, .06, .06, 2.46, -1, 8, True)
            p.lathe(((.018, .12), (.09, .12), (.13, .075), (.36, .062), (.4, .078), (.44, .05), (2.3, .042), (2.36, .075),
                     (2.46, .08)), m.blue, 8)
            # Bare metal where trolleys and hands have rubbed the green off.
            p.ring(0., 0., .055, .124, .124, .02, .05, m.bronze, 9)
            p.ring(0., 0., 1.12 + .1 * sx, .0485, .0485, .012, .22, m.bronze, 7)
            q = p.moved(yaw=0. if sx < 0. else 180.).elevation(.03, 0., 2.12)
            _scroll(q, .17, m.blue)
        m.beam((2.09 * sx, ROWS[0], TIE), (2.09 * sx, ROWS[-1], TIE), .06, m.blue, solid=True)
    for k, y in enumerate(ROWS):
        n = 14
        m.cable([(-2.09 * cos(pi * i / n), y, arch(2.09 * cos(pi * i / n))) for i in range(n + 1)], .062, m.blue, 5)
        for i in (3, 6, 11) if k in (0, 3) else (4, 10):
            a, b = pi * i / n - .035, pi * i / n + .035
            m.beam((-2.09 * cos(a), y, arch(2.09 * cos(a))), (-2.09 * cos(b), y, arch(2.09 * cos(b))), .078, m.bronze, n=6)
        if k in (0, 3):
            m.beam((-2.09, y, TIE), (2.09, y, TIE), .05, m.blue, solid=True, n=4)
    for x in (-1.75, -1.1, -.38, .38, 1.1, 1.75):
        m.beam((x, .12, arch(x) + .03), (x, 2.17, arch(x) + .03), .036, m.bronze if x in (.38,) else m.blue, n=5)
    # Struts between tie and arch, with cast buds.
    for x in (-1.1, -.38, .38, 1.1):
        m.beam((x, ROWS[0], TIE), (x, ROWS[0], arch(x)), .026, m.blue, n=5)
        ball(m.moved(x, ROWS[0], TIE + .24), .042, m.bronze, n=6)
    # Inner rail for the hung stock.
    m.beam((-2.09, .76, TIE - .02), (2.09, .76, TIE - .02), .036, m.bronze, n=6)
    # Reed shades on the sunny end, one slipped down.
    for a, b, y0, y1, slip in ((.42, 1.12, .3, 1.4, 0.), (1.13, 1.86, .16, 1.3, .1), (.5, 1.16, 1.42, 2.1, .02)):
        rows = [[(a + (b - a) * j / 5., y0 + (y1 - y0) * i / 4. + slip * j / 5.,
                  arch(a + (b - a) * j / 5.) + .066 - .016 * (i % 2) * (1 + j % 2)) for j in range(6)] for i in range(5)]
        cloth(m, rows, .022, m.linen)
        for t in (.1, .5, .9):
            y = y0 + t * (y1 - y0)
            m.beam((a - .03, y, arch(a) + .07), (b + .03, y + slip, arch(b) + .07), .022, m.woodgrain, n=4)


def _tree(m):
    """An espaliered old trunk in a half cask. Its limbs rest on the hoops."""
    p = m.moved(-1.7, 1.88, FLOOR)
    bucket(p, .36, .5, m.woodgrain, m.bronze, n=12)
    p.drum(0., 0., .24, .3, .3, .48, -1, 9, True)
    p.drum(0., 0., .43, .325, .325, .04, m.hide, 11)
    trunk = [(-1.7, 1.88, .36), (-1.74, 1.9, .8), (-1.62, 1.86, 1.3), (-1.7, 1.9, 1.8), (-1.6, 1.8, 2.3), (-1.4, 1.62, 2.8),
             (-1.15, 1.45, 3.25)]
    m.cable(trunk, lambda t: .3 - .14 * t if t > .05 else .4, m.hide, 8)
    m.cable([(x + .1 * cos(2.2 * i), y - .1 + .05 * sin(2. * i), z) for i, (x, y, z) in enumerate(trunk[:6])],
            lambda t: .12 - .05 * t, m.hide, 6)
    for i in range(5):
        a = 1.25 * i + .4
        p.cable(((0., 0., .52), (.17 * cos(a), .17 * sin(a), .49), (.29 * cos(a), .29 * sin(a), .43)),
                lambda t: .12 - .07 * t, m.hide, 5)
    for limb in (((-1.6, 1.8, 2.3), (-1.8, 1.4, 2.8), (-1.75, .8, 3.1), (-1.6, .5, 3.3)),
                 ((-1.4, 1.62, 2.8), (-1.0, 1.1, 3.2), (-.8, .6, 3.4), (-.4, .5, 3.45)),
                 ((-1.15, 1.45, 3.25), (-.6, 1.2, 3.5), (.1, 1.05, 3.5), (.7, 1.25, 3.3), (1.2, 1.3, 3.2)),
                 ((-1.15, 1.45, 3.25), (-1.3, 1.3, 3.6), (-1.1, 1.2, 3.9))):
        m.cable(limb, lambda t: .13 - .075 * t, m.hide, 6)
    for i, (x, y, z, a, b, c, count) in enumerate((
            (-1.42, 1.22, 3.72, .55, .62, .46, 46), (-.72, 1.2, 3.96, .6, .68, .4, 48),
            (-1.64, .62, 3.34, .33, .32, .32, 28), (-.86, .59, 3.5, .5, .3, .33, 36),
            (.02, 1.02, 3.66, .52, .6, .3, 38), (.72, 1.3, 3.4, .4, .46, .22, 26), (-1.4, 1.78, 3.15, .5, .26, .34, 24),
            (1.3, 1.32, 3.22, .24, .3, .13, 14), (-1.45, .4, 2.98, .34, .2, .2, 26), (-.62, .42, 3.2, .42, .22, .2, 28),
            (.22, .47, 3.26, .38, .24, .16, 22), (-1.72, 1.3, 3.0, .28, .5, .24, 26))):
        # Rows along the hoops keep the wood visible between their masses.
        bush(m.moved(x, y, z), a, b, c, (m.fabric, m.leaf, m.sage, m.leaf, m.leaf, m.fabric, m.sage), int(1.38 * count), 11 + i, size=.2)
    # Blossom and glowing seed lamps set among the leaves.
    for i, (x, y, z) in enumerate(((-1.5, .72, 3.95), (-.55, .62, 4.0), (-1.75, .3, 3.5), (-.95, .22, 3.62), (-.41, .27, 3.54),
                                   (.2, .5, 3.7), (.55, .92, 3.52), (-1.2, .25, 3.42))):
        flower(m.moved(x, y, z, 50. * i).pitched(58.), .11, m.wine if i % 3 else m.linen, m.orange)
        m.beam((x, y - .0, z), (x + .02, y + .3, z - .12), .016, m.leaf, n=3)


def _trails(m):
    rng = Random(8)
    for i in range(15):
        x = -1.93 + .24 * i + rng.uniform(-.05, .05)
        long = (.62, .34, .5, .26, .42, .3, .2, .36, .16, .24, .12, .2, .1, .3, .14)[i]
        y = .2
        z = TIE + .02
        spray(m, [(x, y, z), (x + .03, y - .03, z - .33 * long), (x - .02, y - .01, z - .68 * long), (x + .03, y, z - long)],
              (m.leaf, m.fabric, m.sage)[i % 3], int(4 + 12 * long), .135, i, stem=m.leaf, squash=.5)
    # Creeper along the tie rail, and up two of the posts.
    path = [(-2.05 + .3 * i, .19 + .03 * sin(2.1 * i), TIE + .035 + .02 * cos(i * 1.7)) for i in range(12)]
    spray(m, path, m.leaf, 40, .17, 77, stem=m.fabric, width=.022, squash=.45)
    # Two wire baskets spill over by the working entrance and the guest.
    for x, y, z, seed, coat in ((1.96, .42, 2.08, 5, m.wine), (-1.93, 1.62, 2.08, 6, m.linen)):
        p = _hang(m, x, y, z + .3)
        m.beam((x * .98, y, TIE), (2.09 if x > 0. else -2.09, y, TIE), .03, m.bronze, n=4)
        for i in range(3):
            a = tau * i / 3. + .5
            p.beam((0., 0., 0.), (.15 * cos(a), .15 * sin(a), -.26), .009, m.bronze, n=3)
        p.lathe(((-.42, .05), (-.36, .12), (-.27, .16), (-.25, .15)), m.hide, 9)
        p.drum(0., 0., -.265, .165, .165, .02, m.bronze, 9)
        bush(p.moved(z=-.2), .17, .15, .13, (m.fabric, m.leaf, m.sage, m.leaf), 26, seed, size=.1)
        for i in range(6):
            a = 1.05 * i
            flower(p.moved(.1 * cos(a), .1 * sin(a), -.125 + .02 * (i % 2), 60. * i).pitched(25.), .06, coat, m.orange)
            p.beam((.05 * cos(a), .05 * sin(a), -.2), (.1 * cos(a), .1 * sin(a), -.12 + .02 * (i % 2)), .01, m.leaf, n=3)
        for i in range(4):
            a = 1.6 * i + .4
            spray(p, [(.1 * cos(a), .1 * sin(a), -.2), (.17 * cos(a), .17 * sin(a), -.25), (.18 * cos(a), .18 * sin(a), -.39 - .02 * i)],
                  m.leaf, 7, .07, i, stem=m.leaf)
    for x, top, count in ((-2.07, 2.4, 30), (2.07, 1.5, 15)):
        n = int(top * 6)
        spray(m, [(x + .062 * cos(1.1 * i), .2 + .062 * sin(1.1 * i), .06 + (top - .06) * i / n) for i in range(n + 1)],
              m.leaf if x < 0. else m.sage, count, .075, 5, stem=m.fabric, width=.02)
    for i, (x, z) in enumerate(((-1.8, 2.44), (-.9, 2.44), (.35, 2.45), (-1.45, 2.42), (1.2, 2.45))):
        flower(m.elevation(x, .176, z), .075, m.wine if i % 2 else m.linen, m.orange)


# ---------------------------------------------------------------- hung stock

def _hang(m, x, y, z, top=TIE):
    m.beam((x, y, z), (x, y, top), .011, m.linen, n=4)
    return m.moved(x, y, z)


def _hung(m):
    # A stem of golden horns in three whorls, partly sold.
    p = _hang(m, .62, .2, 1.98)
    p.beam((0., 0., -.24), (0., 0., .06), .04, m.leaf, n=6)
    for k, n in enumerate((6, 6, 3)):
        for i in range(n):
            a = 360. / 6. * (i + .5 * k)
            q = p.moved(0., 0., .02 - .1 * k, a)
            q.cable(((.012, 0., 0.), (.075, 0., .0), (.115, 0., -.06), (.115, 0., -.13)), lambda t: .046 * (1.1 - .75 * t * t),
                    m.orange, 5)
    # Three gourds in slings.
    for x, y, z, r, coat, kind in ((-.66, .2, 1.93, .1, m.sage, 0), (-.4, .2, 2.05, .085, m.orange, 1),
                                   (.93, .2, 2.05, .09, m.wine, 0), (1.5, .2, 2.12, .1, m.sage, 1), (-1.35, .2, 2.13, .08, m.orange, 0)):
        p = _hang(m, x, y, z + 1.6 * r)
        g = p.moved(0., 0., -1.6 * r)
        if kind:
            g.lathe(((-.8 * r, .3 * r), (-.4 * r, .9 * r), (.1 * r, r), (.8 * r, .5 * r), (1.3 * r, .34 * r), (1.7 * r, .16 * r)),
                    coat, 9)
        else:
            turned(g, ((-.7 * r, .3 * r), (-.3 * r, .85 * r), (.3 * r, 1.05 * r), (1. * r, .8 * r), (1.45 * r, .3 * r), (1.65 * r, .14 * r)),
                   coat, lobes=6, depth=.08, n=12)
        for i in range(3):
            a = tau * i / 3.
            g.cable(((0., 0., 1.62 * r), (1.07 * r * cos(a), 1.07 * r * sin(a), .3 * r), (0., 0., -.82 * r)), .009, m.linen, 3)
    # Strings of bulbs and dried heads on the inner rail.
    for x, n, coat in ((-.8, 5, m.wine), (-.1, 6, m.linen), (.36, 4, m.indigo)):
        p = _hang(m, x, .76, TIE - .1 - .075 * n)
        for i in range(n):
            q = p.moved(.028 * cos(2.3 * i), .028 * sin(2.3 * i), .075 * i, 60. * i)
            ball(q, .043, coat, n=6)
            if i % 2:
                leaf(q, (0., 0., .07), (.07, .02, .1), .03, m.leaf)
    for i, x in enumerate((-1.62, -1.05, -.5, .12, .7, 1.05, 1.36, 1.7)):
        y = .76 if i % 2 else .8
        p = _hang(m, x, y if i % 2 else .76, TIE - .13)
        p.drum(0., 0., .005, .026, .026, .05, m.linen, 6)
        for j in range(9):
            a = 2.4 * j
            r = .03 + .012 * (j % 4)
            leaf(p, (.01 * cos(a), .01 * sin(a), 0.), (1.9 * r * cos(a), 1.9 * r * sin(a), -.26 - .02 * (j % 3)), .055,
                 (m.sage, m.leaf, m.wine, m.fabric)[i % 4], .3)
    # Living lamps: translucent seed pods on brass stalks.
    for x, y, z, r in ((-1.76, .2, 2.12, .1), (.14, .2, 2.12, .11), (1.72, .2, 2.15, .1), (.0, 1.46, 2.42, .12), (-1., 1.46, 2.36, .1),
                       (1.2, 1.46, 2.4, .1)):
        roof = arch(x) if y > 1. else TIE
        p = _hang(m, x, y, z + r, roof)
        p.lathe(((-2.1 * r, .2 * r), (-1.5 * r, .8 * r), (-.8 * r, r), (-.1 * r, .5 * r)), m.warm, 9)
        p.lathe(((-.3 * r, .72 * r), (.05 * r, .42 * r), (.3 * r, .1 * r)), m.bronze, 8)
        for i in range(4):
            a = tau * i / 4.
            leaf(p, (.3 * r * cos(a), .3 * r * sin(a), .02 * r), (1.3 * r * cos(a), 1.3 * r * sin(a), -.75 * r), .7 * r, m.leaf)


# ---------------------------------------------------------------- counter

def _counter(m):
    # Weathered boards with a lattice; some slats lost, bindweed taking over.
    for i in range(11):
        x = -.84 + .165 * i
        m.box(x, .082 + .004 * (i % 3), .47, .152, .04, .58 - .012 * (i % 4), m.timber if i % 4 == 2 else m.woodgrain, cut=.008)
    for s in (-1., 1.):
        for i in range(8):
            if (s, i) in ((1., 6), (-1., 2)):
                continue
            x = -.79 + .22 * i
            a, b = (x - .24 * s, .2), (x + .24 * s, .76)
            if not -.9 < min(a[0], b[0]) or not max(a[0], b[0]) < .84:
                continue
            m.beam((a[0], .05 + .006 * s, a[1]), (b[0], .05 + .006 * s, b[1]), .026, m.blue, .018)
    for z in (.2, .765):
        m.box(-.034, .052, z, 1.74, .03, .036, m.blue)
    m.box(-.17, .06, .7, .27, .05, .15, m.bronze, cut=.02)
    spray(m, [(.8, .06, .17), (.74, .04, .35), (.8, .035, .5), (.66, .035, .62), (.6, .035, .74), (.42, .04, .79), (.24, .04, .8)],
          m.leaf, 26, .1, 3, stem=m.fabric, width=.02, wall=True)
    for x, z in ((.7, .58), (.8, .37), (.38, .8)):
        flower(m.elevation(x, .035, z), .045, m.linen, m.orange)
    # Two bunches tied to the lattice, ready to be handed over.
    for x, coat in ((-.72, m.wine), (-.5, m.orange)):
        p = m.moved(x, .055, .5)
        p.drum(0., 0., 0., .02, .02, .035, m.linen, 6)
        for j in range(6):
            a = -.6 + .24 * j
            p.beam((0., 0., 0.), (.16 * sin(a), -.008, .15 * cos(a)), .008, m.leaf, n=3)
            flower(p.elevation(.16 * sin(a), .008, .15 * cos(a)), .03, coat, m.linen, petals=4)
            p.beam((0., 0., 0.), (-.06 * sin(a), 0., -.12), .008, m.leaf, n=3)
    # Tilted crates of the best fruit either side of the scale.
    for x, y, w, d, kind, seed in ((-.68, .3, .44, .33, 0, 4), (.7, .3, .34, .33, 2, 5)):
        for s in (-1., 1.):
            m.box(x + s * (w * .5 - .04), y + .11, TOP + .055, .04, .1, .116, m.woodgrain)
        p = m.moved(x, y, TOP + .035).pitched(17.)
        z = crate(p, w, d, .12, m.timber, m.woodgrain, fill=m.hide)
        heap(p.moved(z=z), w - .05, d - .05, .062, lambda q, i, k=kind: fruit(q, k, .062), seed)
    # Counter scale: a cast stand, two pans and a stack of graded weights.
    p = m.moved(.29, .33, TOP)
    p.lathe(((-.002, .1), (.018, .1), (.034, .05), (.06, .02), (.33, .014), (.35, .03), (.39, .012)), m.bronze, 9)
    p.beam((-.2, 0., .325), (.2, 0., .355), .02, m.blue, n=5)
    p.elevation(0., -.02, .27).drum(0., 0., 0., .05, .05, .016, m.linen, 12)
    p.elevation(0., -.03, .27).beam((0., -.01, 0.), (.014, .034, 0.), .007, m.wine, n=4)
    for s in (-1., 1.):
        x, z = .19 * s, .34 + .014 * s
        q = p.moved(x, 0., z - .2)
        for i in range(3):
            a = tau * i / 3.
            q.beam((0., 0., .2), (.078 * cos(a), .078 * sin(a), .012), .006, m.bronze, n=3)
        q.lathe(((-.014, .03), (.004, .075), (.018, .09), (.012, .082)), m.bronze, 10)
        if s > 0.:
            for i in range(2):
                q.drum(-.02 + .045 * i, .01, .02 + .006 * i, .024 - .006 * i, .024 - .006 * i, .04, m.indigo, 7)
        else:
            fruit(q.moved(-.015, 0., -.004), 1, .046)
            fruit(q.moved(.035, .02, -.004), 5, .03)
    # Working side: cut stems, twine, shears, wrapping leaf.
    p = m.moved(.17, .59, TOP)
    p.lathe(((0., .03), (.006, .032), (.012, .022), (.05, .022), (.056, .032), (.062, .03)), m.linen, 8)
    p.cable(((.02, 0., .03), (.09, -.03, .003), (.15, .01, .002), (.21, -.02, .002)), .007, m.linen, 3)
    for i in range(3):
        cloth(m.moved(-.66 + .02 * i, .6 - .008 * i, TOP + .012 + .009 * i, 7. * i),
              [[(-.1, -.055, 0.), (0., -.06, .004), (.1, -.05, 0.)], [(-.1, .05, .004), (0., .055, 0.), (.1, .05, .006)]], .012,
              m.sage if i % 2 else m.leaf)
    q = m.moved(.52, .6, TOP + .005, 20.)
    for s in (-1., 1.):
        q.beam((-.1, .012 * s, 0.), (.02, -.01 * s, .002), .012, m.bronze, n=4)
        q.cable(((.02, -.01 * s, .002), (.06, -.035 * s, .002), (.1, -.03 * s, .002), (.09, -.006 * s, .002), (.03, -.004 * s, .002)), .011,
                m.wine, 4)
    for i in range(7):
        m.beam((.68 + .03 * i, .54 + .01 * (i % 3), TOP + .001), (.7 + .022 * i, .63 + .012 * (i % 2), TOP + .002), .011, m.leaf, n=4)
    # Tall cut flowers in enamel churns at the end of the counter.
    for x, y, h, coat, seed in ((1.045, .17, .42, m.wine, 1), (1.04, .43, .34, m.orange, 2)):
        p = m.moved(x, y, FLOOR if y > .3 else .0)
        z0 = 0. if y > .3 else FLOOR
        bucket(p.moved(z=z0), .105, h, m.linen if seed == 1 else m.blue, m.bronze, n=9)
        rng = Random(seed)
        for i in range(7):
            a, r = 2.4 * i, .03 + .055 * ((i + .5) / 7.) ** .5
            top = (r * cos(a), r * sin(a), h + .3 + .22 * rng.random())
            p.beam((.4 * top[0], .4 * top[1], z0 + h * .8), top, .009, m.leaf, n=3)
            flower(p.moved(*top, 40. * i).pitched(24.), .05, coat if i % 4 else m.linen, m.orange if seed == 1 else m.wine, petals=5)
            if i % 2:
                k = z0 + h * .8 + .35 * (top[2] - z0 - h * .8)
                leaf(p, (.61 * top[0], .61 * top[1], k), (1.05 * top[0], 1.05 * top[1], k + .18), .05, m.leaf)


def _table(m):
    p = m.moved(-.86, .92, TABLE, 80.)
    p.drum(0., 0., .008, .17, .15, .018, m.woodgrain, 12)
    # A split star melon, its knife and the cup it went into.
    q = p.moved(-.05, .03, .015)
    q.lathe(((0., .03), (.02, .058), (.05, .072)), m.orange, 10)
    q.drum(0., 0., .051, .064, .064, .006, m.linen, 10)
    q.drum(0., 0., .055, .04, .04, .005, m.wine, 8)
    for i in range(6):
        a = tau * i / 6.
        q.drum(.027 * cos(a), .027 * sin(a), .059, .006, .006, .006, m.indigo, 4)
    q = p.moved(.07, -.02, .014, 30.)
    for z0, z1, w in ((0., .02, 1.), (.02, .05, .55)):
        q.loft([[(-.06, -.024 * w, z0), (.06, -.024 * w, z0), (.045, .024 * w, z0), (-.045, .024 * w, z0)],
                [(-.055, -.014 * w, z1), (.055, -.014 * w, z1), (.04, .012 * w, z1), (-.04, .012 * w, z1)]],
               m.orange if z0 == 0. else m.linen)
    p.beam((-.12, -.1, .024), (.0, -.12, .024), .02, m.bronze, .006)
    p.beam((.0, -.12, .024), (.08, -.133, .024), .02, m.timber, .014)
    tumbler(m.moved(-.79, 1.21, TABLE), .1, .038, m.linen, m.wine)
    m.beam((-.78, 1.21, TABLE + .05), (-.75, 1.24, TABLE + .15), .009, m.sage, n=5)
    q = m.moved(-.9, 1.4, TABLE)
    q.lathe(((-.002, .05), (.012, .055), (.05, .095), (.07, .115), (.07, .104), (.05, .09)), m.blue, 11)
    for i, k in enumerate((2, 1, 5, 5)):
        fruit(q.moved(.05 * cos(1.7 * i), .05 * sin(1.7 * i), .045, 70. * i), k, .042)
    for i in range(5):
        leaf(m, (-.98 + .05 * i, .6 + .045 * (i % 3), TABLE - .001), (-.95 + .05 * i, .63 + .045 * (i % 3), TABLE + .008), .025, m.wine)


# ---------------------------------------------------------------- back of the stall

def _stock(m):
    rng = Random(21)
    # Rough screen of reclaimed boards, uneven tops and a missing one.
    for i in range(15):
        x = -1.24 + .232 * i
        if i == 11:
            continue
        top = 2.2 + .13 * rng.random() - (.4 if i == 5 else 0.)
        m.box(x, 2.2 + .006 * (i % 2), top * .5 + .01, .222, .04, top, (m.woodgrain, m.timber, m.woodgrain)[i % 3], cut=.006)
    for z in (.5, 1.35, 2.05):
        m.box(.38, 2.165, z, 3.42, .036, .08, m.blue, True)
    m.box(.38, 2.2, 1.1, 3.4, .06, 2.16, -1, True)
    # Bench and two raked rows of crates.
    m.box(-.03, 1.94, .3, 2.32, .46, .56, m.woodgrain, True, cut=.02)
    for i in range(6):
        m.box(-.99 + .384 * i, 1.703, .3, .35, .02, .46, m.timber if i % 3 else m.woodgrain, cut=.02)
        m.box(-.99 + .384 * i, 1.692, .42, .12, .016, .018, m.bronze)
    m.box(-.03, 1.94, .6, 2.38, .5, .05, m.blue, True)
    m.box(-.03, 2.08, .82, 2.3, .2, .4, m.woodgrain, True)
    for row, (y, z, tilt) in enumerate(((1.8, .66, 26.), (2.03, 1.045, 22.))):
        for i in range(4):
            x = -.87 + .565 * i
            p = m.moved(x, y, z).pitched(tilt)
            level = crate(p, .52, .22 if row == 0 else .25, .13, m.timber if (i + row) % 2 else m.woodgrain, m.woodgrain, fill=m.hide, back=False)
            for s in (-1., 1.):
                m.beam((x + .2 * s, y + .07, z - .1), (x + .2 * s, y + .07, z + .05), .03, m.woodgrain)
            kind = (1, 0, 3, 5, 4, 2, 6, 1)[i + 4 * row]
            r = (.068, .07, .064, .058, .076, .064, .062, .068)[i + 4 * row]
            heap(p.moved(z=level), .48, .18, r, lambda q, k, a=kind, b=r: fruit(q, a, b), 30 + i + 4 * row, crown=row == 1 and i != 2)
    # Shelf of potted plants above.
    m.box(-.03, 2.05, 1.52, 2.34, .22, .036, m.blue, True)
    for x in (-1.05, -.03, .99):
        m.beam((x, 2.15, 1.34), (x, 1.97, 1.51), .026, m.blue, n=4)
    m.box(-.03, 2.0, 1.495, 2.1, .03, .018, m.warm)
    for i in range(8):
        x = -1.06 + .294 * i
        p = m.moved(x, 2.04, 1.537, 25. * i)
        h = .12 + .03 * (i % 3)
        p.lathe(((0., .052), (h, .075), (h + .004, .085), (h + .024, .085), (h + .02, .07)), (m.orange, m.linen, m.blue)[i % 3], 8)
        p.drum(0., 0., h + .006, .074, .074, .014, m.hide, 8)
        if i % 3 == 1:
            for j in range(9):
                a = 2.4 * j
                leaf(p, (.01 * cos(a), .01 * sin(a), h), (.1 * cos(a), .08 * sin(a), h + .3 - .02 * j), .045, m.sage)
        elif i % 3 == 0:
            for j in range(4):
                a = 2.4 * j
                top = (.055 * cos(a), .055 * sin(a), h + .14 + .04 * (j % 3))
                p.beam((0., 0., h), top, .009, m.leaf, n=3)
                flower(p.moved(*top, 50. * j), .042, m.wine if i % 2 else m.linen, m.orange)
                leaf(p, (0., 0., h), (.09 * cos(a + 1.), .09 * sin(a + 1.), h + .07), .05, m.leaf)
        else:
            for j in range(3):
                a = 2. * j
                spray(p, [(0., 0., h), (.075 * cos(a), .06 * sin(a), h + .05), (.095 * cos(a), .075 * sin(a), h - .1 - .04 * j)], m.leaf, 6,
                      .06, j, stem=m.leaf)


def _nursery(m):
    """Seedling rack with grow strips and a dripping feed line."""
    p = m.moved(1.6, 1.94, FLOOR)
    for x in (-.4, .4):
        for y in (-.2, .19):
            p.box(x, y, 1.0, .036, .036, 1.98, m.blue, cut=.008)
    p.box(0., 0., .95, .84, .42, 1.86, -1, True)
    for k in range(4):
        z = .2 + .47 * k
        p.box(0., 0., z, .84, .44, .026, m.bronze if k == 1 else m.blue)
        p.box(0., 0., z + .035, .76, .37, .055, m.woodgrain)
        p.box(0., 0., z + .058, .72, .33, .02, m.hide)
        if k:
            p.box(0., -.05, z - .022, .7, .05, .02, m.warm)
        for i in range(10):
            if (i * 5 + k) % 9 == 4:
                continue
            x, y = -.3 + .148 * (i % 5) + .02 * (i // 5), -.09 + .18 * (i // 5)
            h = (.05 + .02 * (i % 3)) * (1. + .55 * (3 - k))
            p.beam((x + .01, y, z + .06), (x + .01, y, z + .07 + h), .012, m.leaf, n=3)
            for j in range(3 + (k == 0)):
                a = 2.1 * j + i
                leaf(p, (x + .01, y, z + .05 + h * (.6 + .13 * j)), (x + .01 + .075 * cos(a), y + .075 * sin(a), z + .09 + h * (.7 + .13 * j)), .042,
                     (m.leaf, m.sage, m.fabric)[(i + k) % 3])
    p.box(0., 0., 1.98, .9, .47, .04, m.blue, True, cut=.03)
    p.lathe(((2., .12), (2.03, .15), (2.24, .15), (2.28, .1), (2.29, .04)), m.bronze, 11)
    p.cable(((.14, 0., 2.1), (.45, 0., 2.1), (.45, -.02, 1.6), (.45, -.02, .3), (.4, -.02, .22)), .024, m.linen, 5)
    # A can and a folded sack left by the rack, clear of the lane.
    q = m.moved(-1.42, 1.5, FLOOR, 200.)
    q.lathe(((0., .09), (.17, .085), (.19, .05), (.19, .04)), m.blue, 9)
    q.cable(((.07, 0., .05), (.17, 0., .12), (.24, 0., .22)), lambda t: .035 - .012 * t, m.blue, 5)
    q.moved(.24, 0., .22).lathe(((-.01, .012), (.02, .034)), m.bronze, 7)
    q.cable(((-.08, 0., .05), (-.16, 0., .1), (-.12, 0., .22), (0., 0., .25), (.05, 0., .18)), .018, m.blue, 4)


def _wear(m):
    """Fallen leaves and petals, damp soil, a few berries under the hung stock."""
    rng = Random(14)
    spots = [(rng.uniform(-1.9, 1.9), rng.uniform(.3, 1.6)) for _ in range(46)]
    spots = [(x, y) for x, y in spots if not (-1.1 < x < 1. and y < .75)]
    litter(m, spots, (m.leaf, m.sage, m.wine, m.fabric, m.leaf), .062, 9, z=FLOOR)
    for x, y, r, k in ((1.42, 1.5, .17, 3), (-1.5, 1.42, .15, 5), (.6, 1.45, .13, 8)):
        stain(m.moved(x, y, FLOOR, 33. * k), r, m.hide, k, stretch=1.6)
    litter(m, [(-.45 + .09 * i, .13 + .05 * (i % 3)) for i in range(13)], (m.leaf, m.wine, m.sage), .035, 4, z=TOP)
    for x, y in ((.1, .2), (.16, .13), (-.43, .17)):
        ball(m.moved(x, y, TOP - .001), .014, m.wine, n=5)


def _rear(m):
    """Creeper and rainwater barrel on the lane side."""
    q = m.moved(1.36, 2.2)
    for x in (-1.0, .0):
        m.beam((x + .5, 2.235, .3), (x - .1, 2.235, 2.05), .036, m.blue, .024)
    for i, x in enumerate((-.9, -.35, .25, .95, 1.6)):
        pts = [(x + .11 * sin(1.3 * k + i), 2.236, .06 + (.5 + .13 * i) * .6 * k) for k in range(5)]
        spray(m, [p for p in pts if p[2] < 2.3], (m.leaf, m.fabric, m.sage)[i % 3], 20, .16, 40 + i, stem=m.fabric, width=.018, wall=True)
    m.box(1.15, 2.235, 1.0, .5, .03, .36, m.bronze, cut=.03)
    for i in range(4):
        m.box(1.15, 2.255, .88 + .08 * i, .4, .02, .03, m.blue)


def build(m):
    _frame(m)
    _tree(m)
    _trails(m)
    _hung(m)
    _counter(m)
    _table(m)
    _stock(m)
    _nursery(m)
    _wear(m)
    _rear(m)
