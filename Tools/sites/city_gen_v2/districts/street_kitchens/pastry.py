"""Tea and pastry under a porcelain fan vault, crowned by three scallop shells."""
from math import cos, pi, sin, tau
from random import Random

from . import FLOOR
from .common import TABLE, TOP
from .fittings import pantry
from .stock import (ball, bottle, cake, horn, leaf, litter, mug, shell, stain, stand, teapot, towel, tray, turned)

STYLE = "pastry"
STOOL = "stem"


def palette(m):
    return m.enamel, m.brass, m.stone, m.warm, m.fabric


def coats(m):
    return dict(deck=m.stone, curb=m.brass, block=m.brass, lid=m.stone, stool=m.enamel)


SPRING, CROWN, BAY, HALF = 1.93, 3.03, 1.04, .95
FRONT, REAR = .17, 2.07


def _fan(m, x, y, a0, a1, *, start=0., ribs=3, arcs=5):
    """One conoid of the vault. The flat back closes the arch spandrel."""
    def ring(t):
        th = .5 * pi * t
        k = 1. - cos(th)
        return .07 + (BAY - .07) * k, .07 + (HALF - .07) * k, SPRING + (CROWN - SPRING) * sin(th)
    steps = 5 if y > 1. else 6
    ts = [start + (1. - start) * i / steps for i in range(steps + 1)]
    arcs -= y > 1.
    n = arcs if a1 - a0 < 100. else 2 * arcs - 2
    rows = []
    for t in ts:
        rx, ry, z = ring(t)
        rows.append([(x, y, z), *((x + rx * cos(a), y + ry * sin(a), z)
                                  for a in ((a0 + (a1 - a0) * j / n) * pi / 180. for j in range(n + 1)))])
    m.loft(rows, m.enamel)
    count = ribs if a1 - a0 < 100. else 2 * ribs - 1
    for i in range(count):
        a = (a0 + (a1 - a0) * i / (count - 1)) * pi / 180.
        path = [(x + rx * cos(a), y + ry * sin(a), z) for rx, ry, z in map(ring, ts)]
        edge = i in (0, count - 1)
        m.cable(path, .052 if edge else .026, m.brass, 4 if edge else 3)


def _column(m, x, y):
    p = m.moved(x, y)
    p.drum(0., 0., .97, .085, .085, 1.96, -1, 8, True)
    n = 9 if y < 1. else 7
    p.lathe(((.018, .118), (.1, .118), (.17, .08), (.3, .105), (.52, .112), (.74, .082), (.86, .058),
             (1.5, .055), (1.86, .098), (1.95, .1)), m.enamel, n)
    for z, r, h in ((.12, .124, .035), (.86, .07, .035), (1.83, .1, .034)):
        p.drum(0., 0., z, r, r, h, m.brass, n)
    if y == REAR:
        return
    # Hand-painted glaze: one broad belly band and falling drops.
    p.drum(0., 0., .5, .1165, .1165, .1, m.cobalt, 9)
    for i in range(5):
        a = tau * (i + .5) / 5.
        p.beam((.108 * cos(a), .108 * sin(a), .44), (.1 * cos(a), .1 * sin(a), .3), .022, m.cobalt, n=4)


def _vault(m):
    for sx, a in ((-1., 0.), (1., 90.)):
        _column(m, sx * 2.09, FRONT)
        _column(m, sx * 2.09, REAR)
        _fan(m, sx * 2.09, FRONT, a, a + 90.)
        _fan(m, sx * 2.09, REAR, a - 90. if sx < 0. else 180., 0. if sx < 0. else 270.)
    _fan(m, 0., FRONT, 0., 180., start=.24)
    _fan(m, 0., REAR, 180., 360., start=.24)
    # The pendant ends in a boss with a glowing tea-blossom lamp.
    p = m.moved(0., FRONT + .03)
    p.lathe(((2.2, .03), (2.24, .09), (2.3, .12), (2.36, .14)), m.brass, 12)
    p.drum(0., 0., 2.13, .014, .014, .2, m.brass, 6)
    p.lathe(((1.93, .05), (1.97, .1), (2.03, .115), (2.08, .08), (2.1, .04)), m.warm, 10)
    for i in range(4):
        q = p.moved(yaw=90. * i)
        q.cable(((.03, 0., 2.11), (.13, 0., 2.06), (.12, 0., 1.98), (.05, 0., 1.92)), .014, m.brass, 3)
    # Roof plate and cornice.
    m.box(0., 1.13, 3.1, 4.38, 2.18, .16, m.enamel, True, cut=.1)
    m.box(0., 1.13, 3.045, 4.44, 2.24, .036, m.brass, cut=.12)
    m.box(0., 1.13, 3.19, 4.3, 2.1, .03, m.brass, cut=.08)
    for i in range(17):
        x = -2.0 + .25 * i
        q = m.elevation(x, .052, 3.13)
        q.drum(0., 0., 0., .127, .127, .036, m.cobalt if i % 2 else m.enamel, 8)
        if i % 2 == 0:
            q.drum(0., 0., .02, .04, .04, .014, m.brass, 6)
        if i % 2:
            m.box(x + .125, 2.21, 3.14, .24, .034, .2, m.cobalt if i % 4 == 1 else m.enamel)
    for s in (-1., 1.):
        for j in range(7):
            q = m.moved(s * 2.188, .37 + .25 * j, 3.13, 90. * s).elevation()
            q.drum(0., 0., 0., .127, .127, .036, m.enamel if j % 2 else m.cobalt, 7)
    # A luminous rosette in the middle of either bay.
    for x in (-1.045, 1.045):
        m.drum(x, 1.12, 3.02, .3, .3, .04, m.brass, 14)
        m.drum(x, 1.12, 3.005, .26, .26, .03, m.warm, 12)
        for i in range(6):
            m.moved(x, 1.12, 3.0, 60. * i).box(.15, 0., -.01, .27, .02, .02, m.brass)


def _glaze(m):
    """Painted sprigs in the spandrels and gold seams where porcelain was mended."""
    def seam(q, pts, w=.012):
        for a, b in zip(pts, pts[1:]):
            q.beam((*a, 0.), (*b, 0.), w, m.brass, n=4)
    for x, s in ((-1.93, 1.), (1.93, -1.)):
        q = m.elevation(x, FRONT, 2.79)
        q.drum(0., 0., .002, .115, .115, .016, m.cobalt, 14)
        q.drum(0., 0., .008, .085, .085, .016, m.enamel, 12)
        for i in range(6):
            q.moved(yaw=60. * i).box(.045, 0., .016, .056, .024, .008, m.cobalt)
        q.drum(0., 0., .02, .018, .018, .008, m.brass, 7)
        q.cable(((0., -.11, .004), (.02 * s, -.24, .004), (-.04 * s, -.37, .004), (-.055 * s, -.52, .004)), .014, m.cobalt, 4)
        for i in range(4):
            y = -.18 - .09 * i
            side = (-1.) ** i
            leaf(q, (-.012 * i * s, y, .0), (-.012 * i * s + .085 * side, y + .05, .008), .05, m.cobalt, .1)
    q = m.elevation(0., FRONT, 2.62)
    q.drum(0., .12, .002, .085, .085, .016, m.cobalt, 12)
    q.drum(0., .12, .01, .05, .05, .014, m.brass, 8)
    for s in (-1., 1.):
        q.cable(((.08 * s, .12, .004), (.2 * s, .2, .004), (.34 * s, .22, .004), (.45 * s, .29, .004)), .014, m.cobalt, 4)
        for i in range(4):
            x, y, k = s * (.15 + .08 * i), .175 + .025 * i, (-1.) ** i
            leaf(q, (x, y, .0), (x + .05 * s, y + .065 * k, .008), .045, m.cobalt, .1)
    seam(m.elevation(1.78, FRONT - .001, 2.95), ((.0, .05), (.05, -.03), (.03, -.1), (.1, -.19), (.09, -.26), (.17, -.35)))
    seam(m.elevation(1.78, FRONT - .001, 2.95), ((.03, -.1), (-.05, -.13), (-.07, -.05)))
    seam(m.elevation(-2.09, FRONT - .106, .5), ((-.03, -.16), (.0, -.06), (-.02, .03), (.03, .12), (.01, .2)), .01)
    # The same blue band runs round the inner wall, over the shelves.
    m.box(0., 2.108, 2.5, 3.9, .02, .06, m.cobalt)
    m.box(0., 2.106, 2.55, 3.9, .024, .02, m.brass)
    for i in range(15):
        m.elevation(-1.82 + .26 * i, 2.106, 2.5).drum(0., 0., 0., .026, .026, .02, m.enamel, 6)


def _crown(m):
    for x, z, r, n in ((0., 3.19, 1.13, 11), (-1.36, 3.18, .62, 9), (1.36, 3.18, .62, 9)):
        q = m.elevation(x, .3, z)
        shell(q, r, n, (m.enamel, m.linen), m.brass if r > 1. else None, thick=.1 * r + .02, hub=m.cobalt)
        # Shallow reveal lamp at the foot, plus the cast rear stays.
        m.box(x, .16, z + .02, 1.5 * r, .07, .05, m.brass)
        m.box(x, .15, z + .05, 1.35 * r, .04, .025, m.warm)
        for s in (-1., 1.):
            m.beam((x + .35 * r * s, .31, z + .62 * r), (x + .45 * r * s, .36 + .55 * r, z - .02), .034, m.brass, n=6)
        m.box(x, .3, z + .3 * r, .9 * r, .09, .05, m.brass)
    for sx in (-1., 1.):
        for y in (FRONT, REAR):
            m.moved(sx * 2.06, y).lathe(((3.18, .09), (3.23, .09), (3.26, .045), (3.33, .1), (3.42, .115), (3.5, .06),
                                         (3.57, .02), (3.68, .012)), m.brass if y == REAR else m.cobalt, 8)
    # Samovar flue with a rain cap, soot-dark at the lip.
    p = m.moved(.52, 1.93)
    p.drum(0., 0., 3.0, .062, .062, 1.9, m.brass, 10, True)
    p.lathe(((2.0, .155), (2.03, .155), (2.09, .12), (2.18, .06)), m.brass, 12)
    p.drum(0., 0., 3.2, .13, .13, .05, m.brass, 12)
    p.drum(0., 0., 3.9, .072, .072, .13, m.wood, 10)
    p.lathe(((4.0, .15), (4.02, .155), (4.12, .03)), m.brass, 12)
    for i in range(3):
        q = p.moved(yaw=120. * i)
        q.beam((.06, 0., 3.9), (.1, 0., 4.02), .016, m.brass, n=4)


def _tart(m, r, crust, fill, berry, n=9):
    m.lathe(((-.002, .72 * r), (.4 * r, r), (.44 * r, .95 * r), (.34 * r, .86 * r)), crust, n)
    m.drum(0., 0., .35 * r, .87 * r, .87 * r, .08 * r, fill, n)
    if berry is not None:
        for i in range(4):
            a = tau * i / 4. + .4
            m.drum(.45 * r * cos(a), .45 * r * sin(a), .46 * r, .25 * r, .25 * r, .3 * r, berry, 5)


def _croissant(m, size, coat):
    m.cable([(size * .5 * cos(a), size * .42 * sin(a), .17 * size) for a in
             (pi * (.02 + .96 * i / 5.) for i in range(6))],
            lambda t: size * (.13 + .24 * sin(pi * t)) * (1. if int(t * 5. + .5) % 2 else .86), coat, 5)


def _eclair(m, length, coat, glaze):
    m.cable(((-.5 * length, 0., .024), (-.42 * length, 0., .024), (.42 * length, 0., .024), (.5 * length, 0., .024)),
            lambda t: .054 if .2 < t < .8 else .03, coat, 6)
    m.box(0., 0., .05, .84 * length, .036, .012, glaze)


def _macaron(m, r, coat, cream):
    m.lathe(((0., .8 * r), (.42 * r, r)), coat, 7)
    m.drum(0., 0., .5 * r, .9 * r, .9 * r, .2 * r, cream, 6)
    m.lathe(((.58 * r, r), (1. * r, .74 * r)), coat, 7)


def _tower(m, r, coat, glaze):
    """Choux buns built up on a cone."""
    m.lathe(((0., .8 * r), (2.2 * r, .1 * r)), glaze, 7)
    for k, (n, a, z) in enumerate(((7, .84, .0), (5, .64, .64), (3, .42, 1.24), (1, 0., 1.82))):
        for i in range(n):
            t = tau * (i + .5 * (k % 2)) / n
            ball(m.moved(a * r * cos(t), a * r * sin(t), z * r), .33 * r, coat, n=7)
    for i in range(3):
        t = tau * i / 4.
        m.beam((.26 * r * cos(t), .26 * r * sin(t), 1.75 * r), (.84 * r * cos(t + 1.), .84 * r * sin(t + 1.), .8 * r),
               .008, m.brass, n=4)


def _flute(m, coat):
    """The visible half of a turned porcelain stave, flat side to +Y."""
    m.loft([[(r * cos(a), r * sin(a) + (0. if 0 < i < 4 else .012), z)
             for i, a in enumerate(pi + pi * i / 4. for i in range(5))]
            for z, r in ((.165, .036), (.2, .051), (.72, .051), (.762, .034))], coat)


def _counter(m):
    # Fluted porcelain apron with a brass belt and a glazed shell under the latch.
    for i in range(17):
        x = -.86 + .1035 * i
        if abs(x + .17) < .26:
            continue
        _flute(m.moved(x, .098), m.enamel)
    m.box(-.17, .078, .47, .5, .06, .58, m.enamel, cut=.024)
    for z in (.19, .755):
        m.box(-.17, .056, z, .5, .035, .022, m.brass)
    shell(m.elevation(-.17, .05, .3), .22, 9, (m.cobalt, m.enamel), m.brass, thick=.028, hub=m.brass)
    for i in range(13):
        x = -.85 + .136 * i
        m.elevation(x, .078, .838).drum(0., 0., 0., .029, .029, .026, m.enamel if i % 2 else m.cobalt, 7)
    m.box(-.034, .066, .787, 1.8, .03, .014, m.warm)
    for s, x in ((-1., -.92), (1., .85)):
        q = m.moved(x, .37, 0., 90. * s)
        for i in range(4):
            _flute(q.moved(-.18 + .12 * i, .004), m.enamel)
    # Two-tier stand: tarts below, macarons above, one gap already sold.
    p = m.moved(-.7, .33, TOP)
    stand(p, .19, .09, m.enamel, m.brass)
    p.drum(0., 0., .26, .009, .009, .36, m.brass, 6)
    for i in range(6):
        a = tau * i / 7. + .3
        _tart(p.moved(.125 * cos(a), .125 * sin(a), .09), .047, m.sand, m.linen if i % 2 else m.wine,
              m.wine if i % 2 else None, 7)
    p.lathe(((.255, .1), (.275, .14), (.266, .12)), m.enamel, 11)
    for i in range(6):
        a = tau * i / 7.
        _macaron(p.moved(.087 * cos(a), .087 * sin(a), .266), .031, (m.wine, m.fabric, m.linen)[i % 3], m.linen)
    p.elevation(0., 0., .455).ring(0., 0., 0., .03, .03, .009, .014, m.brass, 8)
    # Tea for the next guest and a folded cloth.
    q = m.moved(-.845, .575, TOP)
    for i in range(4):
        q.lathe(((.011 * i - .002, .05), (.011 * i + .011, .078)), m.enamel, 10)
    mug(q.moved(0., 0., .044, 200.), .036, .05, m.enamel, m.bronze)
    q = m.moved(-.55, .59, TOP - .002, 12.)
    for i in range(3):
        q.moved(yaw=4. * i).box(0., 0., .008 + .012 * i, .15, .1, .013, m.linen if i != 1 else m.cobalt)
    # Choux tower and a slate of eclairs, with the tongs left across it.
    _tower(m.moved(.73, .27, TOP), .13, m.sand, m.wood)
    m.moved(.73, .27, TOP - .002).drum(0., 0., .006, .15, .15, .014, m.enamel, 14)
    p = m.moved(.345, .235, TOP, 4.)
    tray(p, .36, .23, .022, m.brass, m.wood)
    for i in range(6):
        if i == 4:
            continue
        _eclair(p.moved(-.14 + .056 * i, .004 * (-1) ** i, .0, 90. + 3. * sin(i * 4.)), .17, m.sand,
                m.wood if i % 2 else m.wine)
    for s in (-1., 1.):
        p.beam((.105 + .012 * s, -.09, .03), (.09 + .022 * s, .06, .052), .009, m.brass, n=5)
    p.beam((.09, -.092, .026), (.12, -.092, .026), .02, m.brass, n=5)
    # The baker's side: dough, three cut rounds, cutter, pin and flour.
    p = m.moved(.44, .54, TOP)
    turned(p, ((-.001, .13), (.012, .135), (.016, .12)), m.linen, lobes=5, depth=.12, n=15)
    for x, y in ((-.05, .02), (.035, -.03), (.03, .05)):
        p.ring(x, y, .017, .031, .031, .004, .006, m.sand, 8)
    p.ring(-.03, -.045, .032, .033, .033, .004, .035, m.brass, 12)
    turned(p.moved(.17, -.01), ((-.001, .07), (.0025, .06)), m.enamel, lobes=5, depth=.3, n=15)
    for i in range(4):
        p.drum(.2 + .05 * (i % 2), -.035 + .05 * (i // 2), .008, .031, .031, .016, m.linen, 9)
    q = p.moved(-.245, .02, .0235, 78.)
    q.beam((-.1, 0., 0.), (.1, 0., 0.), .052, m.wood, n=9)
    q.beam((-.15, 0., 0.), (.15, 0., 0.), .02, m.brass, n=6)


def _table(m):
    t = m.moved(-.87, .94, TABLE, 90.)
    t.drum(0., 0., .004, .13, .13, .01, m.enamel, 14)
    t.ring(0., 0., .01, .134, .134, .02, .012, m.brass, 14)
    # A slice, half eaten, with crumbs and a fork.
    q = t.moved(-.01, .02, .008, 25.)
    for z0, z1, c in ((0., .024, m.sand), (.024, .034, m.linen), (.034, .058, m.sand), (.058, .07, m.wine)):
        q.loft([[(x, y, z) for x, y in ((-.035, -.02), (.02, -.045), (.055, -.01), (.05, .035), (-.03, .025))]
                for z in (z0, z1)], c)
    ball(q.moved(.02, -.005, .068), .012, m.enamel, n=5)
    for i in range(6):
        t.box(-.07 + .021 * i, -.065 + .012 * sin(i * 3.), .012, .007, .008, .007, m.sand)
    t.beam((.085, -.06, .017), (.05, .1, .014), .009, m.brass, n=4)
    t.box(.09, -.082, .017, .02, .05, .006, m.brass)
    q = m.moved(-.79, 1.22, TABLE)
    q.drum(0., 0., .005, .066, .066, .012, m.enamel, 12)
    mug(q.moved(0., 0., .01, 150.), .043, .056, m.enamel, m.bronze, n=10)
    teapot(m.moved(-.88, 1.4, TABLE, 60.), .068, m.cobalt, m.brass)
    m.moved(-.96, .72, TABLE).drum(0., 0., .03, .034, .034, .062, m.brass, 9)
    ball(m.moved(-.96, .72, TABLE + .05), .024, m.linen, n=6)


def _shelves(m):
    m.box(0., 2.17, 1.56, 4.12, .12, 3.05, m.enamel, True)
    pantry(m.moved(-.08, 1.94, FLOOR), 2.42, .44, .86, m.brass, m.enamel, m.brass, count=5)
    m.box(-.08, 1.93, .885, 2.5, .5, .05, m.stone, True, cut=.03)
    # Glazed tile ground behind the shelf, one tile lost.
    for j in range(6):
        for i in range(8):
            # White squares are the glazed wall itself. One blue tile is lost.
            if (i, j) != (6, 3) and (i + j) % 2:
                m.box(-1.165 + .19 * i, 2.108, 1.0 + .19 * j, .178, .02, .178, m.cobalt)
    p = m.moved(-.5, 1.98)
    for x in (-.77, 0., .77):
        p.beam((x, -.12, .9), (x, -.12, 2.12), .026, m.brass, n=7)
        for z in (1.3, 1.7):
            p.beam((x, -.13, z - .02), (x, .15, z - .02), .02, m.brass, n=5)
    for z in (1.3, 1.7):
        p.box(0., 0., z, 1.6, .29, .026, m.stone, True)
        p.box(0., -.147, z, 1.62, .016, .034, m.brass)
        p.box(0., .02, z - .022, 1.5, .04, .02, m.warm)
    # An arched pediment, finishing the bay like a small stage.
    arch = [(.8 * cos(a), .0, 2.1 + .34 * sin(a)) for a in (pi * i / 14. for i in range(15))]
    p.moved(0., -.12).cable(arch, .045, m.brass, 5)
    p.moved(0., -.12).beam((-.8, 0., 2.1), (.8, 0., 2.1), .035, m.brass, n=6)
    shell(p.elevation(0., -.1, 2.1), .3, 7, (m.enamel, m.linen), None, thick=.05, hub=m.brass)
    for s in (-1., 1.):
        p.beam((.77 * s, -.12, 2.1), (.77 * s, .14, 2.1), .03, m.brass, n=5)
    # Bottom: whole cakes. Middle: tarts and bread. Top: tins and the good pot.
    for x, r, kind in ((-.56, .135, 0), (-.2, .115, 1), (.2, .13, 2), (.57, .12, 3)):
        q = p.moved(x, -.03, .91)
        stand(q, r + .025, .075 if kind % 2 else .11, m.enamel, m.brass, n=10)
        q = q.moved(z=.075 if kind % 2 else .11, yaw=(20., -14., 8., 0.)[kind])
        if kind == 0:
            cake(q, r, .13, m.sand, m.linen, m.enamel, m.wine, cut=70., tiers=3, n=11)
        elif kind == 1:
            turned(q, ((0., .8 * r), (.05, r), (.1, .9 * r), (.12, .5 * r), (.08, .2 * r)), m.wood, lobes=8, depth=.1, n=16)
            turned(q, ((.096, .93 * r), (.128, .55 * r), (.13, .3 * r)), m.enamel, lobes=5, depth=.12, n=10)
        elif kind == 2:
            cake(q, r, .085, m.wood, m.linen, m.wood, m.sand, tiers=2, cut=118., n=10)
        else:
            cake(q, r, .1, m.fabric, m.linen, m.linen, m.wine, tiers=2, n=11)
    for x, kind in ((-.55, 0), (-.18, 1), (.2, 2), (.57, 3)):
        q = p.moved(x, -.015, 1.313)
        tray(q, .3, .21, .02, m.brass, sheet=True)
        for i in range(5):
            r = q.moved(-.093 + .093 * (i % 3), -.05 + .1 * (i // 3), .01, 20. * sin(i * 5.))
            if kind == 0 and i != 1:
                _croissant(r.moved(0., -.025, -.002), .085, m.sand)
            elif kind == 1 and i not in (2, 5):
                _tart(r, .04, m.sand, m.wine if i % 2 else m.linen, None)
            elif kind == 2:
                ball(r, .038, m.sand, h=.028, n=6)
            elif kind == 3 and i < 4:
                _eclair(r.moved(yaw=90.), .085, m.sand, m.enamel)
    for i in range(6):
        q = p.moved(-.64 + .16 * i, 0., 1.713, 13. * i)
        h = (.17, .13, .19, .15, .17, .12)[i]
        q.drum(0., 0., .5 * h, .056, .056, h, (m.cobalt, m.wine, m.fabric)[i % 3], 8)
        q.drum(0., 0., h, .06, .06, .024, m.brass, 8)
        q.drum(0., 0., .42 * h, .0585, .0585, .06, m.linen, 8)
    teapot(p.moved(.5, -.01, 1.713, 35.), .1, m.enamel, m.brass)


def _samovar(m):
    p = m.moved(.52, 1.93, .91)
    p.box(0., 0., .02, .3, .3, .045, m.wood, cut=.05)
    p.lathe(((.04, .12), (.07, .12), (.1, .06), (.14, .06), (.19, .13), (.27, .18), (.42, .195), (.52, .17), (.56, .19),
             (.58, .19), (.62, .1), (.72, .085), (.74, .11), (.77, .11), (.78, .06)), m.brass, 12)
    p.drum(0., 0., .36, .199, .199, .05, m.cobalt, 12)
    for s in (-1., 1.):
        p.cable(((.17 * s, 0., .5), (.27 * s, 0., .52), (.29 * s, 0., .4), (.19 * s, 0., .3)), .025, m.wood, 6)
    p.cable(((0., -.16, .24), (0., -.24, .24), (0., -.255, .2)), .034, m.brass, 7)
    p.beam((0., -.21, .24), (0., -.21, .3), .014, m.brass, n=6)
    p.box(0., -.21, .305, .07, .018, .018, m.wood)
    teapot(p.moved(.0, 0., .775, 200.), .075, m.enamel, m.brass)
    mug(m.moved(.52, 1.715, .91, 30.), .04, .055, m.enamel, m.bronze)
    # Bamboo steamers, the top one ajar on three buns.
    q = m.moved(.95, 1.93, .91)
    q.drum(0., 0., .02, .19, .19, .045, m.brass, 14)
    for i in range(3):
        q.drum(.006 * (-1) ** i, 0., .085 + .094 * i, .17, .17, .1, m.sand, 12)
        q.drum(.006 * (-1) ** i, 0., .115 + .094 * i, .177, .177, .02, m.wood, 12)
    lid = q.moved(.01, .0, .318, 25.)
    lid.lathe(((0., .174), (.022, .172), (.055, .05)), m.sand, 11)
    lid.drum(0., 0., .062, .025, .025, .03, m.wood, 8)
    # Cups on hooks between shelf and oven, on a rail under a small hood lamp.
    m.beam((.36, 2.04, 1.99), (1.16, 2.04, 1.99), .024, m.brass, n=6)
    for x in (.38, 1.14):
        m.beam((x, 2.04, 1.99), (x, 2.12, 1.99), .024, m.brass, n=5)
    for i in range(6):
        if i == 1:
            continue
        x = .42 + .125 * i
        m.beam((x, 2.04, 1.99), (x + .04, 2.012, 1.915), .012, m.brass, n=4)
        q = m.moved(x, 2.01, 1.872, 90.).pitched(8.)
        mug(q, .038, .055, (m.enamel, m.cobalt)[i % 2], n=6, handle=i % 2 == 0)


def _oven(m):
    """Proofing rack, open for the next tray. Warmth comes from its back."""
    p = m.moved(1.64, 1.96, FLOOR)
    for s in (-1., 1.):
        p.box(.4 * s, 0., 1.02, .06, .5, 2.04, m.enamel, True, cut=.02)
        p.box(.4 * s, -.255, 1.02, .066, .02, 1.9, m.brass)
    p.box(0., .13, 1.02, .8, .06, 2.0, m.brass, True)
    p.box(0., .095, 1.24, .69, .014, 1.42, m.enamel)
    for x in (-.2, .2):
        p.box(x, .087, 1.24, .1, .012, 1.4, m.warm)
    p.box(0., 0., 2.06, .92, .56, .07, m.brass, True, cut=.05)
    p.lathe(((2.09, .3), (2.14, .28), (2.22, .16), (2.25, .05)), m.enamel, 14)
    p.box(0., 0., .24, .76, .48, .46, m.enamel, True)
    q = p.elevation(0., -.24, .24)
    q.plate(.6, .34, .02, m.cobalt, cut=.05)
    q.box(0., .1, .035, .3, .03, .03, m.brass, cut=.012)
    for i in range(3):
        q.box(0., -.02 - .045 * i, .022, .4, .014, .01, m.brass)
    for k in range(5):
        z = .56 + .29 * k
        for s in (-1., 1.):
            p.box(.355 * s, -.06, z - .01, .04, .38, .02, m.brass)
        t = p.moved(0., -.11 if k == 2 else -.06, z - .002)
        tray(t, .715, .31, .022, m.brass, m.bronze, sheet=True)
        for i in range(8):
            if (k * 3 + i) % 8 in (3, 6) or k == 4 and i > 3 or k == 0 and i > 5:
                continue
            r = t.moved(-.24 + .16 * (i % 4), -.07 + .14 * (i // 4), .01, 30. * i)
            if k % 2:
                ball(r, .056, m.sand, h=.042, n=6)
            else:
                _croissant(r.moved(0., -.03, 0., 0.), .14, m.sand)
    # Cloth over the side, next to the peel.
    towel(m.moved(1.19, 1.8, 1.31, 90.), .26, .4, m.linen, m.cobalt)
    m.beam((1.225, 1.66, 1.325), (1.225, 1.94, 1.325), .02, m.brass, n=6)


def _drawers(m):
    """Apothecary chest of loose teas, one drawer open, behind the guest."""
    p = m.moved(-1.66, 1.93, FLOOR)
    p.box(0., .02, .9, .78, .4, 1.78, m.wood, True, cut=.02)
    p.box(0., 0., .05, .82, .46, .1, m.brass, True)
    p.box(0., 0., 1.81, .84, .47, .05, m.stone, True, cut=.03)
    for j in range(7):
        for i in range(3):
            out = .11 if (i, j) == (2, 4) else .012 if (i + 2 * j) % 5 == 0 else 0.
            x, z = -.246 + .246 * i, .22 + .225 * j
            p.box(x, -.19 - .5 * out, z, .228, .03 + out, .2, m.enamel if (i + j) % 2 else m.wood)
            q = p.elevation(x, -.202 - out, z)
            q.drum(0., -.02, .012, .019, .019, .03, m.brass, 5)
            if (3 * i + j) % 4:
                q.box(0., .045, .004, .08, .036, .009, m.brass)
            if (i, j) == (2, 4):
                for k in range(9):
                    leaf(p, (x - .06 + .015 * k, -.27, z + .09), (x - .07 + .018 * k, -.28 + .03 * sin(k * 3.), z + .125),
                         .03, m.fabric)
    teapot(p.moved(-.2, 0., 1.832, -30.), .11, m.cobalt, m.brass)
    for i, (h, r) in enumerate(((.26, .07), (.2, .06))):
        bottle(p.moved(.06 + .2 * i, .03, 1.832), h, r, m.enamel if i else m.fabric, m.brass, kind=3, n=9, band=m.brass)
    for i in range(7):
        a = 2.4 * i
        leaf(p, (.06, .03, 2.06), (.06 + .13 * cos(a), .03 + .1 * sin(a), 2.2 + .05 * sin(3. * a)), .06, m.fabric)


def _wear(m):
    """Flour, sugar, tea and crumbs. The day is well under way."""
    for x, y, r, c, k, s in ((.35, 1.2, .13, m.linen, 3, 1.6), (.9, 1.45, .08, m.linen, 5, 1.4), (1.5, 1.36, .09, m.linen, 7, 1.7)):
        stain(m.moved(x, y, FLOOR, 25. * k), r, c, k, stretch=s)
    litter(m, [(-.98 + .02 * i, .8 + .06 * ((i * 3) % 5)) for i in range(8)], (m.sand,), .012, 3, z=TABLE)
    litter(m, [(.17 + .055 * i, .1 + .02 * (i % 3)) for i in range(8)], (m.sand, m.wood), .013, 5, z=TOP)
    litter(m, [(-.3 + .23 * i, 1.0 + .5 * ((i * 4) % 7) / 7.) for i in range(9)], (m.sand, m.fabric), .026, 7, z=FLOOR)
    for x, y, r in ((-.45, .47, .032), (-.43, .5, .032)):
        m.ring(x, y, TOP + .0005, r, r, .004, .003, m.sand, 10)


def _rear(m):
    """Service side: tiled panels, a hatch, meters and the flue drain."""
    for s in (-1., 1.):
        q = m.moved(1.03 * s, 2.225, 0., 180.).elevation(0., 0., 1.6)
        q.plate(1.86, 2.5, .016, m.cobalt, cut=.2)
        q.rim(0., 0., -.002, 1.9, 2.54, .05, .22, .03, m.brass, 2)
        for z in (-.92, .16):
            shell(q.moved(0., z, .012), .92, 7, (m.enamel, m.linen), None, thick=.026, hub=m.brass)
    q = m.moved(.0, 2.235, 0., 180.).elevation(0., 0., .0)
    q.box(0., 1.6, 0., .12, 2.9, .05, m.brass, cut=.02)
    q.box(.52, .3, .004, .5, .36, .04, m.brass, cut=.05)
    for i in range(4):
        q.box(.52, .18 + .08 * i, .024, .4, .03, .014, m.wood)
    for x in (-.62, -.42):
        q.drum(x, .62, .012, .075, .075, .04, m.brass, 12)
        q.drum(x, .62, .032, .055, .055, .01, m.enamel, 10)
        q.beam((x, .62, .037), (x + .03, .65, .037), .008, m.wood, n=4)
    q.cable(((-.52, .3, .01), (-.52, .42, .02), (-.52, .5, .02), (-.42, .56, .02)), .025, m.brass, 5)


def build(m):
    _vault(m)
    _glaze(m)
    _crown(m)
    _counter(m)
    _table(m)
    _shelves(m)
    _samovar(m)
    _oven(m)
    _drawers(m)
    _wear(m)
    _rear(m)
