"""Grill kitchen sheltered by one half of a fishing skiff, served over the other."""
from math import atan2, cos, degrees, pi, sin, tau
from random import Random

from . import FLOOR
from .common import TABLE, TOP
from .fittings import cold_bin, swag
from .stock import (ball, bottle, crate, fish, hank, leaf, litter, mug, net, patch, stain, tilted, towel, tray)

STYLE = "quay"
STOOL = "cask"


def palette(m):
    return m.timber, m.steel, m.woodgrain, m.warm, m.hide


def coats(m):
    return dict(deck=m.woodgrain, curb=m.oxide, block=m.steel, table=m.timber)


# ---------------------------------------------------------------- upturned hull

AFT, BOW, MID = -2.2, 2.2, 1.15


def _beam(s):
    return 1.02 * (1. - ((s - .4) / .6) ** 2.6) + .05 if s > .4 else 1.07 - .24 * ((.4 - s) / .4) ** 2


def _gunwale(s):
    return 2.47 - .2 * s ** 2.2


def _keel(s):
    return 3.34 - .06 * (1. - s) ** 2 - .86 * max(0., (s - .66) / .34) ** 2.3


def hull(s, u, out=0.):
    """Point on either flank: u runs from the gunwale (0) to the keel (1)."""
    a = .5 * pi * u
    b, g, k = _beam(s), _gunwale(s), _keel(s)
    y, z = b * cos(a) ** .82 if u < 1. else 0., g + (k - g) * sin(a) ** .94
    return y + out * cos(a), z + out * sin(a)


def _strake(m, side, u0, u1, s0, s1, coat, *, lap=.024, count=11):
    rows = []
    for i in range(count + 1):
        s = s0 + (s1 - s0) * i / count
        x = AFT + (BOW - AFT) * s
        ring = [hull(s, u0, lap), hull(s, u1, .004), hull(s, u1, -.02), hull(s, u0, lap - .026)]
        rows.append([(MID + side * y, z, x) for y, z in (ring if side > 0. else ring[::-1])])
    m.section().loft(rows, coat)


def _hull(m):
    lines = (0., .15, .32, .49, .66, .83, 1.)
    colours = (m.hull, m.cobalt, m.cobalt, m.cobalt, m.oxide, m.oxide)
    for side in (-1., 1.):
        for i, coat in enumerate(colours):
            if side < 0. and i == 2:
                # One plank was replaced and never painted.
                _strake(m, side, lines[i], lines[i + 1] + .02, 0., .46, coat, count=5)
                _strake(m, side, lines[i], lines[i + 1] + .02, .46, .74, m.timber, count=4, lap=.03)
                _strake(m, side, lines[i], lines[i + 1] + .02, .74, 1., coat, count=4)
            else:
                _strake(m, side, lines[i], min(1., lines[i + 1] + .02), 0., 1., coat)
        # Rubbing strake and inwale.
        m.cable([(AFT + 4.4 * s, MID + side * (_beam(s) + .012), _gunwale(s) - .01) for s in (i / 11. for i in range(12))],
                .075, m.timber, 4)
    # Keel, skeg and the old screw.
    m.cable([(AFT + 4.4 * s, MID, _keel(s) + .025) for s in (i / 12. for i in range(13))], .085, m.woodgrain, 4)
    m.cable(((2.16, MID, 2.5), (2.2, MID, 2.36), (2.19, MID, 2.2)), .085, m.timber, 4)
    m.loft([[(-2.12, MID - .025, 3.27), (-2.12, MID + .025, 3.27), (-2.12, MID + .025, 3.66), (-2.12, MID - .025, 3.66)],
            [(-1.98, MID - .025, 3.27), (-1.98, MID + .025, 3.27), (-1.98, MID + .025, 3.66), (-1.98, MID - .025, 3.66)],
            [(-1.2, MID - .025, 3.27), (-1.2, MID + .025, 3.27), (-1.2, MID + .025, 3.36), (-1.2, MID - .025, 3.36)]], m.oxide)
    p = tilted(m.moved(-2.13, MID, 3.52), -90.)
    p.lathe(((-.07, .035), (.02, .045), (.07, .03)), m.steel, 8)
    for i in range(3):
        q = p.moved(yaw=120. * i + 20.)
        q.loft([[(.03, -.02, -.02), (.03, .02, .0), (.03, .02, .016), (.03, -.02, -.004)],
                [(.13, -.07, -.03), (.13, .05, .02), (.13, .05, .034), (.13, -.07, -.016)],
                [(.21, -.045, -.02), (.21, .03, .01), (.21, .03, .02), (.21, -.045, -.01)]], m.steel)
    # Transom with its iron straps and a drain bung.
    edge = [hull(0., u / 6.) for u in range(7)]
    outline = [(MID + y, z) for y, z in edge] + [(MID - y, z) for y, z in edge[-2::-1]]
    m.section().loft([[(y, z, x) for y, z in outline] for x in (AFT - .012, AFT + .05)], m.timber)
    for y in (-.5, .5):
        m.box(AFT - .014, MID + y, 2.74, .024, .06, .46, m.steel)
    q = m.moved(AFT - .01, MID + .02, 2.9, -90.).elevation()
    q.drum(0., 0., 0., .11, .11, .03, m.steel, 10)
    q.drum(0., 0., .012, .06, .06, .026, m.tire, 8)
    # Bent frames, thwarts and a stringer seen from below.
    for s in (.09, .24, .39, .54, .69, .83):
        x = AFT + 4.4 * s
        rib = [hull(s, u / 5., -.045) for u in range(6)]
        path = [(x, MID + y, z) for y, z in rib] + [(x, MID - y, z) for y, z in rib[-2::-1]]
        m.cable(path, .06, m.timber, 4)
    for s in (.2, .5, .74):
        x, b, z = AFT + 4.4 * s, _beam(s), _gunwale(s) + .06
        m.box(x, MID, z, .24, 2. * b - .02, .045, m.woodgrain)
    m.beam((-2.1, MID, 3.2), (1.5, MID, 3.16), .09, m.timber)
    # Tin tingles over the sprung laps, fixed with copper-dark tacks.
    for s, u, w, h, seed in ((.3, .24, .34, .2, 3), (.63, .42, .26, .22, 4), (.16, .56, .24, .2, 5), (.82, .22, .22, .16, 6)):
        y, z = hull(s, u, .024)
        y1, z1 = hull(s, u + .06, .02)
        tilt = degrees(atan2(z1 - z, y - y1))
        q = m.moved(AFT + 4.4 * s, MID - y, z).elevation().pitched(-(90. - tilt))
        patch(q, w, h, m.steel if seed % 2 else m.oxide, m.tire, seed, thick=.012)


def _posts(m):
    for x, top in ((-2.09, 2.44), (2.09, 2.24)):
        for y in (.2, 2.08):
            p = m.moved(x, y)
            p.drum(0., 0., top * .5 + .01, .085, .085, top, -1, 8, True)
            p.lathe(((.0, .112), (.12, .108), (.5, .094), (1.4, .088), (top - .06, .083), (top + .05, .087), (top + .09, .06)),
                    m.woodgrain, 8)
            # Weed line, iron shoe and rope whippings.
            p.lathe(((.018, .118), (.1, .118), (.12, .108)), m.oxide, 8)
            for k in range(4):
                p.drum(0., 0., top - .22 + .034 * k, .101, .101, .03, m.hide, 8)
        m.beam((x, .1, top - .01), (x, 2.18, top - .01), .13, m.timber, solid=True)
    m.beam((-2.18, .215, 2.37), (2.18, .215, 2.16), .1, m.timber, solid=True)
    m.beam((-2.18, 2.07, 2.37), (2.18, 2.07, 2.16), .1, m.timber, solid=True)
    m.box(0., MID, 2.85, 2.9, 1.5, .5, -1, True)
    # A spent tyre fender and a ring buoy.
    q = m.moved(2.07, .112, .64).elevation()
    ring = [(.12 * cos(tau * i / 12.), .12 * sin(tau * i / 12.), .0) for i in range(13)]
    q.cable(ring, .1, m.tire, 7)
    m.cable(((2.09, .1, .74), (2.11, .09, 1.0), (2.06, .1, 1.3)), .02, m.hide, 5)
    q = m.moved(-2.09, .1, 1.42).elevation()
    for i in range(4):
        arc = [(.115 * cos(pi * .5 * (i + t / 3.)), .115 * sin(pi * .5 * (i + t / 3.)), 0.) for t in range(4)]
        q.cable(arc, .068, m.orange if i % 2 else m.hull, 6)
    m.cable(((-2.09, .1, 1.53), (-2.08, .085, 1.7), (-2.1, .1, 1.82)), .016, m.hide, 4)


def _rig(m):
    """Derrick on the keel, its net hung out to dry over the planking."""
    m.cable(((-1.3, MID, 3.26), (-1.3, MID, 3.9), (-1.32, MID, 4.44)), lambda t: .11 - .035 * t, m.timber, 8)
    m.drum(-1.3, MID, 3.4, .1, .1, .12, m.steel, 9)
    m.drum(-1.32, MID, 4.36, .055, .055, .05, m.steel, 8)
    a, b = (-1.27, MID, 3.55), (1.7, MID, 4.12)
    m.cable((a, (.2, MID, 3.85), b), lambda t: .09 - .03 * t, m.timber, 7)
    m.drum(b[0] - .06, MID, 4.11, .045, .045, .09, m.steel, 7)
    m.cable(((-1.32, MID, 4.36), (.1, MID, 4.2), (1.64, MID, 4.13)), .016, m.hide, 4)
    m.cable(((-1.32, MID, 4.36), (-1.75, MID, 3.8), (-2.06, MID, 3.62)), .016, m.hide, 4)
    m.cable(((1.64, MID, 4.12), (1.8, MID, 3.4), (1.96, MID, 2.86)), .018, m.hide, 4)

    def drape(u, v):
        x = -.95 + 2.3 * u + .07 * sin(5. * v)
        s = (x - AFT) / 4.4
        zb = 3.55 + (4.12 - 3.55) * (x - a[0]) / (b[0] - a[0]) - .03
        k = v ** .8
        edge, low = hull(min(.99, s), .36 + .13 * sin(6. * u + .6), .05)
        y = MID - k * edge - .06 * sin(pi * v)
        return x + .05 * sin(9. * u) * v, y, zb + (low - zb) * v - .11 * sin(pi * v) * (1. + .5 * sin(7. * u))
    net(m, drape, 15, 8, .013, m.hide)
    for i in range(8):
        x, y, z = drape((i + .5) / 8., 1.)
        ball(m.moved(x, y + .015, z - .05), .058, m.orange if i % 3 else m.hull, n=7)
    # Signal bunting on the stay and a masthead lamp.
    for i, coat in enumerate((m.red, m.hull, m.cobalt, m.orange)):
        t = .16 + .17 * i
        x, z = -1.32 + 2.96 * t, 4.36 - .16 * t - .055
        m.loft([[(x + .02, MID - .02, z - .2 - .03 * (i % 2)), (x + .15, MID - .02, z - .17), (x + .15, MID - .008, z - .17),
                 (x + .02, MID - .008, z - .2 - .03 * (i % 2))],
                [(x, MID - .006, z + .05), (x + .15, MID - .006, z + .045), (x + .15, MID + .006, z + .045), (x, MID + .006, z + .05)]],
               coat)
    p = m.moved(-1.18, MID, 4.16)
    p.beam((-.14, 0., .102), (.02, 0., .102), .024, m.steel, n=5)
    p.lathe(((-.09, .05), (-.07, .06), (.03, .06), (.05, .05)), m.warm, 8)
    for z, r in ((-.1, .068), (.06, .068), (.09, .035)):
        p.drum(0., 0., z, r, r, .035, m.steel, 8)


# ---------------------------------------------------------------- the serving half

def _side(v, t):
    """Lower half of the boat, wrapped round the guest's end of the counter.

    v rises from the plinth to the sheer; t runs from the sawn stern at the
    right (0) to the stem at the left (1).
    """
    y = .038 - .012 * v
    z = .13 + .725 * v
    if t < .7:
        return .88 - (.88 + .78) * t / .7, y, z
    a = .5 * pi * (t - .7) / .3
    return -.78 - .385 * sin(a) * (.6 + .4 * v), y + .4 * (1. - cos(a)), z + .36 * v * v * (1. - cos(a)) ** 1.3


def _bow(m):
    lines = (0., .2, .4, .6, .8, 1.)
    steps = [0., .2, .4, .6, .7, .76, .82, .88, .94, 1.]
    for i, coat in enumerate((m.oxide, m.oxide, m.cobalt, m.cobalt, m.hull)):
        rows = []
        for t in steps:
            out = -.015 if t < .85 else -.015 * (1. - (t - .85) / .15)
            low, high = _side(lines[i], t), _side(min(1., lines[i + 1] + .03), t)
            side = -.022 * max(0., (t - .7) / .3)
            # Give each plank its lap: the upper edge stands proud of the next.
            ring = [(low[0], low[1] + .03, low[2]), (low[0] + .4 * side, low[1], low[2]),
                    (high[0] + side, high[1] + out, high[2]), (high[0], high[1] + .03, high[2])]
            rows.append(ring)
        m.loft(rows, coat)
    m.cable([_side(1.02, t) for t in steps], .05, m.timber, 4)
    stem = [_side(v, 1.) for v in (0., .25, .5, .75, 1., 1.08)]
    m.cable([(x - .012, y, z) for x, y, z in stem], .075, m.timber, 6)
    m.box(-1.0, .33, .08, .1, .1, .13, m.timber)
    m.beam((-1.165, .5, 1.19), (-.95, .5, .87), .05, m.timber)
    # Sawn stern: the ribs and thickness of the planks stay visible.
    m.box(.875, .13, .49, .036, .24, .74, m.timber, cut=.01)
    for z in (.25, .5, .74):
        m.box(.893, .3, z, .02, .36, .05, m.steel)
    # A good-luck eye, the oldest kind of boat sign.
    q = m.elevation(-.66, .024, .745)
    q.drum(0., 0., -.012, .075, .046, .022, m.tire, 14)
    q.drum(0., 0., -.007, .062, .036, .022, m.hull, 14)
    q.drum(0., -.002, -.002, .028, .028, .022, m.cobalt, 10)
    q.drum(0., -.002, .002, .013, .013, .022, m.tire, 7)
    # Rope fender with floats, repaired planks and limpets along the weed line.
    line = swag(m, (-.62, .018, .845), (.84, .018, .845), .1, m.hide, diameter=.022, steps=10)
    for t in (.12, .52, .87):
        x, y, z = line(t)
        ball(m.moved(x, .052, z - .1), .05, m.orange if t < .8 else m.hull, n=8)
    patch(m.elevation(.44, .06, .42).pitched(-4.), .24, .17, m.steel, m.tire, 9, thick=.014)
    rng = Random(3)
    for i in range(16):
        v = rng.uniform(.02, .28)
        x, y, z = _side(v, rng.uniform(.02, .78))
        m.elevation(x, y + .004, z).lathe(((0., .019), (.012, .012), (.018, .005)), m.hull if i % 3 else m.hide, 5)


def _crab(m, r, coat, tip):
    m.lathe(((.2 * r, .6 * r), (.4 * r, r), (.62 * r, .82 * r), (.74 * r, .3 * r)), coat, 8)
    for s in (-1., 1.):
        for i in range(3):
            a = (20. - 34. * i) * pi / 180.
            c, d = s * cos(a), sin(a)
            m.cable(((.8 * r * c, .8 * r * d, .4 * r), (1.45 * r * c, 1.3 * r * d, .75 * r), (1.95 * r * c, 1.8 * r * d, .02 * r)),
                    .16 * r, coat, 3)
        m.cable(((.7 * r * s, -.6 * r, .42 * r), (1.15 * r * s, -1.05 * r, .5 * r), (.75 * r * s, -1.4 * r, .4 * r)), .24 * r, coat, 4)
        for k in (-1., 1.):
            leaf(m, (.8 * r * s, -1.3 * r, .4 * r), (.35 * r * s + .1 * r * k, (-1.75 + .12 * k) * r, .42 * r), .3 * r, tip, .3)
        m.beam((.2 * r * s, -.75 * r, .55 * r), (.24 * r * s, -.9 * r, .85 * r), .09 * r, tip, n=4)


def _squid(m, r, coat, glow):
    """Deep-water lantern squid: a finned mantle, arms and light spots. +X is the tail."""
    q = m.section()
    q.loft([[(k * r * cos(tau * j / 7.), .62 * r + .55 * k * r * sin(tau * j / 7.), x * r) for j in range(7)]
            for x, k in ((-1.2, .45), (-.6, .72), (.6, .9), (1.7, .6), (2.7, .12))], coat)
    for s in (-1., 1.):
        leaf(m, (1.2 * r, .3 * r * s, .6 * r), (2.3 * r, 1.25 * r * s, .5 * r), 1.1 * r, coat, .1)
        m.drum(-1.05 * r, .42 * r * s, .75 * r, .2 * r, .2 * r, .2 * r, glow, 6)
    for i in range(6):
        y = (-.35 + .14 * i) * r
        m.cable(((-1.1 * r, y, .5 * r), (-1.9 * r, 1.7 * y, .2 * r), (-2.6 * r, 2.1 * y + .1 * r * (-1) ** i, .12 * r), (-3.1 * r, 2.1 * y, .3 * r)),
                lambda t: r * (.2 - .13 * t), coat, 3)


def _ice(m, w, d, seed, coat, *, count=20):
    rng = Random(seed)
    m.box(0., 0., .012, w - .02, d - .02, .03, coat)
    for i in range(count):
        q = m.moved(rng.uniform(-.46, .46) * w, rng.uniform(-.43, .43) * d, .026, rng.uniform(0., 90.)).pitched(rng.uniform(-24., 24.))
        s = rng.uniform(.03, .052)
        q.box(0., 0., 0., s, s * .9, s * .8, coat)


def _counter(m):
    # Drained tray of ice with the morning's catch, tipped slightly to the street.
    p = m.moved(.49, .295, TOP + .02).pitched(5.)
    for x in (-.3, .3):
        m.box(.49 + x, .44, TOP + .018, .05, .06, .044, m.steel)
        m.box(.49 + x, .14, TOP + .006, .05, .06, .02, m.steel)
    tray(p, .72, .4, .042, m.steel)
    _ice(p.moved(z=.01), .7, .38, 6, m.enamel, count=26)
    q = p.moved(z=.036)
    fish(q.moved(-.16, -.08, 0., 174.), .34, m.silver, m.cobalt, bend=.05, eye=m.tire)
    fish(q.moved(-.13, .02, 0., 186.), .31, m.silver, m.cobalt, bend=-.04, eye=m.tire)
    fish(q.moved(.13, .1, .004, 198.), .3, m.red, m.orange, girth=.24, bend=.03, eye=m.tire)
    _crab(q.moved(.25, -.06, .0, 14.), .06, m.orange, m.hull)
    _squid(q.moved(-.21, .125, 0., 8.), .04, m.hull, m.warm)
    for i in range(4):
        # Fluted clams between the fish.
        c = q.moved(.02 + .044 * (i % 2), -.12 + .04 * (i // 2), .004, 70. * i)
        c.lathe(((0., .012), (.01, .024), (.02, .014)), m.hide, 7)
    # Fruit, sauce, tins and clean plates at the guest's end.
    q = m.moved(-.82, .21, TOP)
    q.lathe(((-.002, .05), (.012, .06), (.05, .1), (.056, .1), (.05, .088)), m.steel, 11)
    for i in range(5):
        a = tau * i / 5.
        ball(q.moved(.045 * cos(a) * (i > 0), .045 * sin(a) * (i > 0), .03 + .03 * (i == 0)), .034, m.orange, n=6)
    for i, (x, y, h, c) in enumerate(((-.63, .16, .19, m.red), (-.55, .2, .22, m.hide), (-.66, .25, .17, m.steel))):
        bottle(m.moved(x, y, TOP), h, .03, c, m.steel if c != m.steel else m.red, kind=2 if i != 2 else 0, n=7)
    q = m.moved(-.79, .53, TOP)
    for i in range(6):
        q.moved(.004 * sin(3. * i), .004 * cos(2. * i)).lathe(((.012 * i - .002, .07), (.012 * i + .012, .105)), m.hull if i % 3 else m.cobalt, 11)
    # Landing side: knife, gutted fillet, halved fruit and a bloody rag.
    q = m.moved(-.52, .52, TOP, 34.)
    q.box(0., 0., .012, .26, .17, .024, m.timber, cut=.02)
    q.loft([[(-.09, -.03, .023), (.08, -.02, .023), (.09, .02, .023), (-.07, .04, .023)],
            [(-.075, -.02, .042), (.065, -.013, .036), (.07, .012, .036), (-.06, .026, .042)]], m.red)
    q.beam((-.02, -.06, .03), (.1, -.067, .03), .022, m.silver, .005)
    q.beam((-.12, -.055, .03), (-.02, -.06, .03), .022, m.tire, .016)
    for i in range(2):
        q = m.moved(.2 + .07 * i, .585 + .02 * i, TOP)
        q.lathe(((-.001, .012), (.012, .026), (.028, .033)), m.orange, 8)
        q.drum(0., 0., .03, .029, .029, .004, m.hull, 8)
    q = m.moved(.66, .59, TOP, 8.)
    for i in range(3):
        q.box(-.05 + .055 * i, .006 * (-1) ** i, .008 + .003 * (i % 2), .066, .12 - .014 * i, .017, m.hull if i != 1 else m.red)
    towel(m.moved(.91, .42, .74, 90.), .22, .3, m.hull, m.cobalt)
    m.beam((.914, .28, .745), (.914, .56, .745), .02, m.steel, n=6)
    for y in (.29, .55):
        m.beam((.86, y, .745), (.92, y, .745), .018, m.steel, n=5)


def _table(m):
    t = m.moved(-.87, .94, TABLE, 82.)
    t.drum(0., 0., .008, .17, .125, .018, m.hull, 14)
    t.drum(0., 0., .016, .14, .098, .008, m.cobalt, 14)
    # One flank eaten to the bone.
    q = t.moved(-.01, .015, .017, 8.)
    ball(q.moved(.1, 0., -.004), .026, m.silver, h=.017, n=6)
    q.beam((-.09, 0., .012), (.09, 0., .012), .008, m.hull, n=4)
    for i in range(7):
        x = -.055 + .02 * i
        q.beam((x, -.02 - .003 * (i % 3), .01), (x + .006, .02, .01), .005, m.hull, n=3)
    for s in (-1., 1.):
        leaf(q, (-.085, 0., .012), (-.125, .028 * s, .012), .03, m.silver)
    fish_side = [(-.05, .012), (.06, .016), (.075, .03), (-.03, .034)]
    q.loft([[(x, y, z) for x, y in fish_side] for z in (.004, .022)], m.hide)
    for i in range(7):
        a = 2.4 * i
        t.moved(-.02 + .03 * cos(a), -.066 + .013 * sin(a), .022 + .006 * (i % 3), 55. * i).box(0., 0., 0., .055, .012, .012, m.orange)
    t.moved(.11, .055, .018).lathe(((0., .014), (.02, .024)), m.orange, 7)
    mug(m.moved(-.8, 1.25, TABLE, 160.), .045, .1, m.steel, m.hide, n=9)
    m.beam((-1.0, .78, TABLE + .004), (-.86, .72, TABLE + .004), .01, m.steel, n=4)
    for i in range(3):
        m.beam((-.86, .72, TABLE + .004), (-.815, .69 + .012 * i, TABLE + .004), .005, m.steel, n=3)
    q = m.moved(-.88, 1.4, TABLE)
    q.lathe(((-.002, .045), (.07, .045), (.075, .05), (.09, .05)), m.tire, 8)
    # A small deck lamp: wick, bars and a folded cap with its carrying loop.
    q.lathe(((.085, .032), (.12, .036), (.155, .028)), m.warm, 7)
    q.lathe(((.15, .05), (.158, .054), (.185, .02), (.2, .016)), m.oxide, 8)
    for i in range(4):
        a = tau * (i + .5) / 4.
        q.beam((.042 * cos(a), .042 * sin(a), .085), (.042 * cos(a), .042 * sin(a), .156), .007, m.steel, n=3)
    q.elevation(0., 0., .212).ring(0., 0., 0., .02, .02, .005, .006, m.steel, 7)


# ---------------------------------------------------------------- behind the counter

def _back(m):
    # Clinker screen of hull planks from other wrecks.
    rng = Random(12)
    m.box(.44, 2.17, 1.14, 3.28, .05, 2.2, -1, True)
    for i in range(10):
        z = .13 + .218 * i
        a, b = -1.2 + rng.uniform(0., .05), 2.02
        cut = (.3, -.4, .9, None, .1, 1.3, -.2, None, .7, .35)[i]
        coats_ = (m.oxide, m.oxide, m.cobalt, m.woodgrain, m.hull, m.woodgrain, m.cobalt, m.timber, m.woodgrain, m.hull)
        spans = [(a, b)] if cut is None else [(a, cut), (cut + .006, b)]
        for k, (x0, x1) in enumerate(spans):
            c = coats_[(i + 3 * k) % 10]
            m.section().loft([[(2.19 - .022, z - .115, x), (2.19 + .012, z - .115, x), (2.19 + .002, z + .12, x), (2.19 - .012, z + .12, x)]
                              for x in (x0, x1)], c)
    for x in (-1.12, -.1, .95, 1.95):
        m.box(x, 2.15, 1.16, .07, .05, 2.24, m.timber, True)

    # Plates, jars and a lantern on a driftwood shelf.
    m.box(1.02, 2.06, 1.5, 1.7, .2, .036, m.woodgrain)
    for x in (.3, 1.02, 1.74):
        m.beam((x, 2.16, 1.3), (x, 2.0, 1.485), .03, m.timber)
    for i in range(3):
        q = m.moved(.32 + .2 * i, 2.143, 1.515 + .09).elevation().pitched(-9.)
        q.lathe(((-.004, .05), (.008, .088), (.014, .092), (.009, .076)), (m.hull, m.cobalt, m.hull)[i % 3], 11)
    for i in range(4):
        q = m.moved(.98 + .13 * i, 2.05, 1.517)
        h = .15 + .03 * (i % 2)
        q.drum(0., 0., .5 * h, .05, .05, h, (m.orange, m.hide, m.red, m.enamel)[i], 8)
        q.drum(0., 0., h, .054, .054, .024, m.steel, 8)
    bucket_ = m.moved(1.6, 2.05, 1.517)
    bucket_.lathe(((0., .07), (.12, .085), (.12, .07)), m.steel, 9)
    for i in range(6):
        bucket_.beam((.02 * cos(2.4 * i), .02 * sin(2.4 * i), .05), (.07 * cos(2.4 * i), .05 * sin(2.4 * i), .24 + .02 * (i % 3)), .012,
                     (m.timber, m.steel)[i % 2], n=4)

    # Oil-drum grill under a riveted hood.
    p = m.moved(-.28, 1.93, FLOOR)
    drum_ = [(.25 * cos(pi + pi * i / 8.), .84 + .25 * sin(pi + pi * i / 8.)) for i in range(9)]
    p.section().loft([[(y, z, x) for y, z in drum_] for x in (-.66, .66)], m.tire)
    p.box(0., 0., .7, 1.3, .42, .26, -1, True)
    for x in (-.66, -.22, .22, .66):
        band = [(.262 * cos(pi + pi * i / 8.), .84 + .262 * sin(pi + pi * i / 8.)) for i in range(9)]
        p.section().loft([[(y, z, x + d) for y, z in band] for d in (-.02, .02)], m.oxide)
    for x in (-.52, .52):
        for y in (-.16, .16):
            p.beam((x * 1.12, y * 1.15, 0.), (x, y, .64), .045, m.steel, n=5)
        p.beam((x * 1.07, -.17, .22), (x * 1.07, .17, .22), .026, m.steel, n=5)
    p.box(0., 0., .2, 1.2, .3, .03, m.woodgrain)
    p.box(0., 0., .845, 1.28, .46, .02, m.tire)
    rng = Random(5)
    for i in range(20):
        q = p.moved(rng.uniform(-.58, .58), rng.uniform(-.18, .18), .86, 40. * i).pitched(20. * sin(i))
        q.box(0., 0., 0., .07, .055, .035, m.warm if i % 3 else m.tire, cut=.012)
    for i in range(17):
        x = -.6 + .075 * i
        p.beam((x, -.24, .905), (x, .24, .905), .011, m.steel, n=3)
    for y in (-.235, .235):
        p.box(0., y, .895, 1.34, .022, .05, m.steel)
    fish(p.moved(-.42, -.05, .904, 96.), .33, m.silver, m.tire, bend=.03)
    fish(p.moved(-.27, .0, .896, 84.), .3, m.red, m.tire, bend=-.03)
    for i in range(3):
        x = -.1 + .085 * i
        p.beam((x, -.265, .915), (x + .02, .17, .912), .011, m.timber, n=4)
        for k in range(4):
            p.moved(x + .003 * k, -.12 + .066 * k, .925, 30. * k).box(0., 0., 0., .044, .042, .038, (m.orange, m.hull, m.red)[(i + k) % 3], cut=.01)
    q = p.moved(.38, .02, .908)
    q.lathe(((0., .13), (.05, .16), (.058, .16), (.05, .148), (.03, .14)), m.tire, 13)
    q.drum(0., 0., .034, .142, .142, .01, m.orange, 12)
    for i in range(9):
        a = 2.4 * i
        c = q.moved(.034 * i ** .5 * 1.1 * cos(a), .034 * i ** .5 * 1.1 * sin(a), .034, 50. * i)
        for s in (-1., 1.):
            leaf(c, (0., 0., .0), (.05, .012 * s, .02 + .01 * s), .034, m.tire if i % 4 else m.hull, .5)
    q.beam((.08, -.125, .045), (.27, -.26, .08), .026, m.timber, n=6)
    # Hood, soot curtain and the stack through the hull.
    h = m.moved(-.28, 1.8)
    def rect_(w, d, y, z):
        return [(-w, y - d, z), (w, y - d, z), (w, y + d, z), (-w, y + d, z)]
    h.loft([rect_(.72, .34, 0., 1.93), rect_(.72, .34, 0., 2.0), rect_(.17, .15, .03, 2.52), rect_(.14, .13, .03, 2.6)], m.steel)
    h.box(0., 0., 1.96, 1.5, .72, .036, m.tire)
    for x in (-.5, -.17, .17, .5):
        h.beam((x * 1.42, -.345, 1.99), (x * .33, -.128, 2.5), .02, m.oxide, n=4)
    h.box(0., -.03, 1.93, 1.1, .1, .03, m.warm)
    h.drum(0., .03, 3.4, .12, .12, 1.7, m.tire, 10, True)
    h.drum(0., .03, 3.16, .2, .2, .05, m.steel, 10)
    for z in (3.55, 3.95):
        h.drum(0., .03, z, .13, .13, .04, m.oxide, 10)
    h.lathe(((4.2, .14), (4.23, .22), (4.36, .04)), m.oxide, 10)
    for i in range(3):
        a = tau * i / 3.
        h.beam((.105 * cos(a), .03 + .105 * sin(a), 4.2), (.13 * cos(a), .13 * sin(a), 4.24), .022, m.steel, n=4)
    # Tools on a rail behind the coals, within the cook's reach.
    m.beam((-.98, 2.125, 1.74), (.4, 2.125, 1.74), .024, m.steel, n=6)
    for x in (-.9, -.28, .34):
        m.beam((x, 2.125, 1.74), (x, 2.17, 1.74), .02, m.steel, n=4)
    h = m.moved(-.28, 2.47)
    for i, x in enumerate((-.6, -.42, -.2, .1, .3, .5)):
        end = 1.34 if i % 2 else 1.4
        h.beam((x, -.351, 1.76), (x, -.368, end), .018, m.timber if i % 2 else m.steel, n=5)
        if i % 2:
            h.box(x, -.37, end - .05, .075, .014, .12, m.steel, cut=.015)
        else:
            h.moved(x, -.37, end - .03).lathe(((-.03, .02), (.0, .05), (.03, .05)), m.steel, 7)


def _wash(m):
    """Cleaning bench, iced boxes and the drying line."""
    p = m.moved(.86, 1.94, FLOOR)
    p.box(0., 0., .83, .72, .44, .06, m.steel, True, cut=.02)
    p.box(0., 0., .4, .62, .36, .8, -1, True)
    for x in (-.31, .31):
        for y in (-.17, .17):
            p.box(x, y, .4, .05, .05, .8, m.timber)
    p.box(0., 0., .26, .66, .38, .03, m.woodgrain)
    bucket_ = p.moved(-.13, .0, .275)
    bucket_.lathe(((-.002, .1), (.22, .14), (.22, .125), (.17, .12)), m.oxide, 9)
    for i in range(3):
        fish(tilted(bucket_.moved(-.02 + .045 * i, -.03 + .03 * i, .2, 60. * i), -72.), .22, m.silver, m.cobalt)
    p.moved(.19, .02, .275).lathe(((-.002, .09), (.14, .09), (.16, .07), (.2, .07)), m.cobalt, 9)
    q = p.moved(-.05, -.02, .86)
    q.rim(0., 0., 0., .44, .32, .02, .04, .05, m.steel, 1)
    q.drum(0., 0., .006, .19, .13, .014, m.tire, 12)
    q.moved(.02, .19, .0).cable(((0., 0., 0.), (0., 0., .28), (0., -.05, .33), (0., -.13, .33), (0., -.16, .28)), .03, m.steel, 6)
    q.moved(.02, .19, .12).beam((-.05, 0., 0.), (.05, 0., 0.), .018, m.red, n=5)
    fish(q.moved(-.02, -.02, .012, 24.), .24, m.silver, m.cobalt, eye=m.tire)
    # Two chests, then slatted boxes heaped with ice.
    c = m.moved(1.64, 1.935, FLOOR)
    cold_bin(c, .78, .43, .5, m.cobalt, m.hull, strap=m.oxide)
    b = c.moved(-.02, -.02, .505, 2.)
    level = crate(b, .68, .4, .2, m.timber, m.woodgrain, fill=m.enamel, level=.72)
    _ice(b.moved(z=level - .012), .62, .35, 8, m.enamel, count=14)
    for i in range(5):
        fish(b.moved(-.23 + .115 * i, .01 * (-1) ** i, level + .012, 90. + 7. * (-1) ** i), .32, m.silver if i % 3 else m.red,
             m.cobalt if i % 3 else m.orange, bend=.03 * (-1) ** i, eye=m.tire)
    b = c.moved(.04, .1, .72, -3.)
    b.box(-.3, 0., .0, .04, .2, .05, m.woodgrain)
    b.box(.27, 0., .0, .04, .2, .05, m.woodgrain)
    level = crate(b.moved(0., .0, .02), .66, .2, .2, m.woodgrain, m.timber, fill=m.enamel, level=.8)
    for i in range(4):
        _crab(b.moved(-.24 + .16 * i, 0., .02 + level - .01, 15. * (-1) ** i), .048, m.orange, m.hull)
    for s in (-1., 1.):
        c.box(.36 * s, .19, 1.0, .05, .05, 1.96, m.timber)
    # Split fish on the drying line, tail up.
    line = swag(m, (.52, 1.96, 2.12), (2.02, 1.98, 2.07), .05, m.hide, diameter=.014, steps=8)
    for x, y, z in ((.52, 2.06, 2.12), (2.02, 2.07, 2.07)):
        m.beam((x, y + .07, z), (x, y - .1, z), .03, m.timber)
    for i in range(7):
        if i == 4:
            continue
        x, y, z = line((i + .6) / 7.4)
        q = tilted(m.moved(x, y - .03, z - .15, 8. * sin(3. * i)), 90.).moved(z=-.03)
        fish(q, .27 + .03 * (i % 2), (m.hide, m.silver, m.hull)[i % 3], m.oxide, girth=.23)
        m.beam((x - .02, y, z), (x + .02, y - .015, z - .035), .012, m.timber, n=3)


def _gear(m):
    """Pots, cask, warp and oars behind the guest."""
    p = m.moved(-1.62, 1.9, FLOOR)
    for k, (dx, yaw, h, w) in enumerate(((0., 0., .4, .74), (.03, 9., .36, .66))):
        q = p.moved(dx, 0., .41 * k, yaw)
        d = .5
        for x in (-.5, .5):
            for y in (-.5, .5):
                q.beam((x * w, y * d, 0.), (x * w, y * d, h), .034, m.timber)
            q.beam((x * w, -.5 * d, h), (x * w, .5 * d, h), .034, m.timber)
            q.beam((x * w, -.5 * d, .02), (x * w, .5 * d, .02), .034, m.timber)
        for y in (-.5, .5):
            q.beam((-.5 * w, y * d, h), (.5 * w, y * d, h), .034, m.timber)
            q.beam((-.5 * w, y * d, .02), (.5 * w, y * d, .02), .034, m.timber)
        net(q, lambda u, v, w=w, d=d, h=h: ((u - .5) * w, -.5 * d, .02 + v * (h - .02)), 8, 4, .012, m.hide)
        net(q, lambda u, v, w=w, d=d, h=h: (-.5 * w, (u - .5) * d, .02 + v * (h - .02)), 5, 4, .012, m.hide)
        net(q, lambda u, v, w=w, d=d, h=h: ((u - .5) * w, (v - .5) * d, h), 8, 5, .012, m.hide)
        q.moved(0., -.5 * d, .22).elevation().ring(0., 0., 0., .1, .1, .018, .03, m.steel, 10)
    p.box(0., 0., .4, .7, .46, .78, -1, True)
    _crab(p.moved(-.1, -.02, -.002, 40.), .08, m.orange, m.hull)
    for i in range(3):
        n = 11
        r = .17 - .012 * i
        ring = [(r * cos(tau * j / n + i), r * sin(tau * j / n + i), .79 + .034 * i) for j in range(n)]
        p.cable([*ring, ring[0]], .042, m.hide, 5)
    p.cable(((.15, -.05, .86), (.24, -.14, .82), (.29, -.27, .72), (.27, -.3, .4), (.24, -.33, .05), (.1, -.36, .02)), .036, m.hide, 5)
    for i, coat in enumerate((m.orange, m.hull, m.orange)):
        ball(p.moved(-.27 + .02 * i, .13 - .13 * i, .77), .075 - .01 * i, coat, n=7)
    # Oars, blades up, crossed against the frame.
    for x0, x1, coat in ((-1.93, -1.6, m.hull), (-1.44, -1.76, m.cobalt)):
        m.beam((x0, 2.14, .06), (x1, 2.1, 2.0), .042, m.timber, n=6)
        dx = (x1 - x0) / 1.94
        a, b = (x1 - .02 * dx, 2.1, 1.96), (x1 + .5 * dx, 2.12, 2.4)
        m.loft([[(a[0] - .03, a[1] - .012, a[2]), (a[0] + .03, a[1] - .012, a[2]), (a[0] + .03, a[1] + .012, a[2]), (a[0] - .03, a[1] + .012, a[2])],
                [(a[0] - .07 + .2 * dx, a[1] - .01, a[2] + .13), (a[0] + .07 + .2 * dx, a[1] - .01, a[2] + .13),
                 (a[0] + .07 + .2 * dx, a[1] + .01, a[2] + .13), (a[0] - .07 + .2 * dx, a[1] + .01, a[2] + .13)],
                [(b[0] - .07, b[1] - .008, b[2]), (b[0] + .07, b[1] - .008, b[2]), (b[0] + .07, b[1] + .008, b[2]), (b[0] - .07, b[1] + .008, b[2])]],
               coat)


def _lamps(m):
    for x, y, z in ((-1.62, .215, 2.0), (.42, .215, 1.95), (1.5, .215, 1.98), (.0, 1.15, 2.2), (-1.32, 1.15, 2.2)):
        top = 2.3 if y < 1. else 2.5
        m.beam((x, y, z + .1), (x, y, top + .02), .014, m.tire, n=5)
        p = m.moved(x, y, z)
        p.lathe(((-.11, .05), (-.09, .07), (.01, .07), (.03, .05)), m.warm, 8)
        for z0, r in ((-.12, .076), (.035, .08)):
            p.drum(0., 0., z0, r, r, .028, m.steel, 8)
        p.lathe(((.04, .13), (.05, .13), (.1, .03), (.13, .025)), m.oxide, 9)
        for i in range(4):
            a = tau * (i + .5) / 4.
            p.beam((.072 * cos(a), .072 * sin(a), -.12), (.072 * cos(a), .072 * sin(a), .04), .01, m.steel, n=3)


def _wear(m):
    """Melt water, scales and rope dust where the boxes are dragged through."""
    for x, y, r, c, k, s in ((1.5, 1.42, .2, m.timber, 3, 1.5), (.62, 1.3, .15, m.timber, 5, 1.3), (-.3, 1.34, .26, m.tire, 7, 1.7),
                             (1.3, .62, .13, m.oxide, 9, 1.2)):
        stain(m.moved(x, y, FLOOR, 20. * k), r, c, k, stretch=s)
    litter(m, [(.2 + .19 * i, 1.02 + .37 * ((i * 7) % 5) / 5.) for i in range(9)], (m.silver, m.hull), .03, 5, z=FLOOR)
    # Knife scars and a damp ring on the counter.
    for i in range(5):
        m.moved(-.44 + .02 * i, .24 + .02 * (i % 3), TOP, 62. + 9. * (i % 3)).box(0., 0., 0., .07 + .01 * i, .003, .003, m.timber)
    m.ring(-.47, .4, TOP + .0005, .04, .04, .005, .003, m.timber, 11)


def _rear(m):
    """Lane side: gutters, a hung skiff lamp, rope and the stack stay."""
    hank(m.moved(1.5, 2.19, 1.36, 180.).elevation(), .2, m.hide, m.steel, turns=3, cord=.022, n=12, seed=4)
    patch(m.moved(.36, 2.202, .92, 180.).elevation(), .5, .36, m.steel, m.tire, 7, thick=.014)
    patch(m.moved(-.62, 2.202, 1.62, 180.).elevation(), .3, .42, m.oxide, m.tire, 8, thick=.014)
    q = m.moved(-.7, 2.2, .62, 180.).elevation()
    ring = [(.17 * cos(tau * i / 12.), .17 * sin(tau * i / 12.), .035) for i in range(13)]
    for i in range(4):
        q.cable(ring[3 * i:3 * i + 4], .08, m.orange if i % 2 else m.hull, 6)


def build(m):
    _hull(m)
    _posts(m)
    _rig(m)
    _bow(m)
    _counter(m)
    _table(m)
    _back(m)
    _wash(m)
    _gear(m)
    _lamps(m)
    _wear(m)
    _rear(m)
