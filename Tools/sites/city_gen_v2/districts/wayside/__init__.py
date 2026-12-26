"""Eight small things by the way, for the places where 751 equal museum cases stood. Each fits a circle of 0.75 m; -Y is its front."""
from __future__ import annotations

import math
from math import cos, pi, sin, tau
from random import Random

from ..plazas import bush

HOST = "mkhs_holo_art_pedestal_2m"
PREFIX = "ub49_streetgoods_way_"
FOOT = -.35                                             # below the ground, for slopes


def base(q, r, mat=50, top=.1): q.lathe([(FOOT, r), (top-.02, r), (top, r-.02)], mat, 28); q.drum(0, 0, (FOOT+top)/2, r, r, top-FOOT, -1, 8, True)


def buoy(q):
    """A retired harbour buoy with flowers in its cut-open float."""
    base(q, .66); q.lathe([(.1, .3), (.16, .5), (.42, .62), (.62, .62), (.66, .58), (.66, .54), (.55, .52)], 18, 28); q.lathe([(.4, .625), (.52, .632)], 5, 28, False); q.drum(0, 0, .38, .6, .6, .6, -1, 8, True); q.drum(0, 0, .57, .53, .53, .04, 35, 24); q.ring(0, 0, .3, .605, .605, .05, .05, 1, 28)
    for i in range(4): a = tau*(i+.5)/4; q.beam((.5*cos(a), .5*sin(a), .6), (.16*cos(a), .16*sin(a), 1.95), .035, 6, n=8); q.moved(.62*cos(a), .62*sin(a), .3, math.degrees(a)).pitched(0).ring(0, 0, 0, .07, .07, .02, .03, 1, 14)
    for h, r in ((1.05, .385), (1.5, .27)): q.ring(0, 0, h, r, r, .03, .03, 6, 24)
    q.lathe([(1.93, .19), (1.98, .19), (2.0, .1), (2.2, .1), (2.22, .13), (2.27, .02)], 6, 16); q.drum(0, 0, 2.1, .104, .104, .15, 28, 16)
    for i in range(5): a = tau*i/5+.3; bush(q, .3*cos(a), .3*sin(a), .56, .27+.05*(i % 3), 300+i)


def viewer(q):
    """A pair of harbour glasses on a pillar, with a step for children."""
    base(q, .5); q.lathe([(.1, .2), (.14, .22), (.2, .12), (.9, .085), (1.0, .11), (1.06, .11)], 20, 20); q.drum(0, 0, .6, .15, .15, 1.0, -1, 8, True); q.box(.36, -.24, .2, .34, .3, .22, 54, cut=.03); q.solid(.36, -.24, .2, .34, .3, .22)
    for s in (-1, 1): q.beam((s*.17, 0, 1.0), (s*.2, 0, 1.36), .035, 7, n=8); q.moved(s*.2, 0, 1.36).beam((-.03, 0, 0), (.03, 0, 0), .11, 20, n=14)
    g = q.moved(0, 0, 1.38).pitched(-6)
    for s in (-1, 1): h = g.moved(s*.095, 0, 0).pitched(90); h.lathe([(-.34, .085), (-.3, .1), (-.05, .095), (.1, .07), (.26, .055), (.28, .062), (.31, .062)], 4, 18); h.lathe([(-.35, .088), (-.33, .1), (-.31, .1)], 21, 18); h.drum(0, 0, -.336, .078, .078, .008, 0, 18)
    g.box(0, .02, .01, .16, .26, .09, 4, cut=.02); g.beam((-.2, .22, -.03), (.2, .22, -.03), .025, 21, n=8); q.box(0, -.12, .82, .15, .05, .2, 6, cut=.02); q.box(0, -.148, .86, .05, .008, .012, 0)


def chart(q):
    """The harbour in bronze relief on a slanted table: made for the hands of people who cannot see it."""
    base(q, .72, 54); [q.box(s*.4, .06, .46, .12, .5, .74, 50, cut=.03) for s in (-1, 1)]; q.solid(0, .06, .46, .92, .5, .74); q.box(0, .1, .4, .7, .05, .3, 20)
    g = q.moved(0, 0, .95).pitched(24); g.box(0, 0, 0, 1.2, .86, .07, 23, cut=.03); g.box(0, 0, .04, 1.1, .76, .012, 50); q.solid(0, 0, .93, 1.2, .8, .12)
    rng = Random(9); shore = [(-.55+.11*i, .05+.12*sin(i*.9)+.05*sin(i*2.3)) for i in range(11)]
    for k in range(3): d = .075*k; g.loft([[(x, min(.37, y+d), .046), (x, .375, .046), (x, .375, .062+.014*k), (x, min(.37, y+d), .062+.014*k)] for x, y in shore], 20)
    for i in range(46): x = rng.uniform(-.5, .5); y = rng.uniform(.17, .34); h = rng.uniform(.015, .07)*(1.4-abs(x)); g.box(x, y, .085+h/2, .028, .028, h, (20, 21, 7)[i % 3])
    for i in range(4): x = -.36+.23*i; g.box(x, -.02+.02*(i % 2), .058, .03, .2, .02, 21); g.box(x+.05, -.13, .058, .07, .02, .016, 21)
    for i in range(9): g.box(-.42+.1*i, -.29, .048, .06, .012, .006, 21)
    h = g.moved(.4, -.24, .05); h.lathe([(0, .07), (.006, .07)], 21, 20); [h.beam((0, 0, .01), (.065*cos(tau*i/4), .065*sin(tau*i/4), .01), .01, 0, n=4) for i in range(4)]


def weather(q):
    """The weather post of the block: a wind vane, turning cups, a dial and a rain glass."""
    base(q, .42); q.lathe([(.1, .16), (.16, .18), (.24, .09), (2.3, .05), (2.34, .07)], 3, 18); q.drum(0, 0, 1.2, .12, .12, 2.2, -1, 8, True)
    g = q.moved(0, -.1, 1.5).pitched(90); g.lathe([(-.05, .2), (.03, .21), (.05, .19)], 20, 30); g.lathe([(.045, .175), (.05, .01)], 38, 30); [g.beam((.13*cos(a), .13*sin(a), .055), (.16*cos(a), .16*sin(a), .055), .008, 0, n=4) for a in [pi*(i/11*1.5-.25) for i in range(12)]]; g.beam((-.03, -.02, .06), (.1, .09, .06), .012, 18, n=4)
    q.beam((-.05, 0, 1.95), (-.4, 0, 1.95), .025, 7, n=8); q.lathe([(2.34, .03), (2.5, .02)], 7, 10); h = q.moved(-.4, 0, 1.78); h.lathe([(0, .055), (.02, .06), (.32, .06), (.36, .085), (.37, .08)], 31, 14); h.lathe([(.01, .05), (.13, .05)], 27, 14); h.ring(0, 0, .16, .068, .068, .012, .03, 7, 14)
    q.beam((0, 0, 2.42), (.42, 0, 2.42), .025, 7, n=8); q.beam((.42, 0, 2.38), (.42, 0, 2.6), .022, 7, n=8)
    for i in range(3): a = tau*i/3+.4; x, y = .42+.17*cos(a), .17*sin(a); q.beam((.42, 0, 2.6), (x, y, 2.6), .012, 7, n=6); k = q.moved(x, y, 2.6, math.degrees(a)).pitched(90); k.lathe([(-.05, .012), (-.035, .045), (.0, .06), (.005, .052), (-.03, .03)], 20, 12)
    q.beam((0, 0, 2.45), (0, 0, 2.86), .02, 7, n=8); q.beam((-.3, 0, 2.86), (.34, 0, 2.86), .018, 21, n=8); q.loft([[(x, y, z) for x, z in ((-.52, 2.76), (-.28, 2.84), (-.28, 2.89), (-.46, 3.0))] for y in (-.006, .006)], 17); q.moved(.34, 0, 2.86).beam((0, 0, 0), (.1, 0, 0), .05, 21, n=8)
    q.box(.0, .1, 1.05, .26, .14, .36, 5, cut=.03); [q.box(0, .178, .94+.05*i, .2, .015, .02, 6) for i in range(5)]


def capstan(q):
    """An old capstan and its rope, worn smooth by people sitting on it."""
    base(q, .72, 54); q.lathe([(.1, .36), (.15, .38), (.2, .25), (.32, .2), (.44, .21), (.5, .33), (.54, .36), (.58, .35), (.6, .3)], 20, 32); q.drum(0, 0, .34, .34, .34, .5, -1, 10, True)
    for i in range(8): a = tau*i/8; q.box(.33*cos(a), .33*sin(a), .545, .1, .1, .05, 0, cut=.02); q.beam((.24*cos(a), .24*sin(a), .2), (.23*cos(a), .23*sin(a), .47), .05, 20, n=6)
    pts = [((.27+.004*(i % 20)/20)*cos(tau*i/20), (.27+.004*(i % 20)/20)*sin(tau*i/20), .24+.052*i/20) for i in range(70)]; q.cable(pts, .05, 38, 6)
    q.lathe([(.6, .29), (.63, .3), (.65, .27)], 23, 28)
    coil = [((.17+.00085*i)*cos(tau*i/18)+.38, (.17+.00085*i)*sin(tau*i/18)-.4, .13+.001*i) for i in range(20*5)]; q.cable([(p[0]*.85, p[1]*.85, p[2]) for p in coil], .045, 38, 6); q.cable([(-.42, .32, .1), (-.5, .2, .2), (-.44, .1, .28)], .06, 7, 8)


def birds(q):
    """A tower of small houses for the terns, with a bath under it."""
    base(q, .5); q.lathe([(.1, .13), (.2, .07), (2.1, .05)], 23, 12); q.drum(0, 0, 1.2, .12, .12, 2.2, -1, 8, True); q.lathe([(.84, .06), (.88, .3), (.94, .36), (.96, .36), (.93, .3), (.9, .05)], 54, 26); q.drum(0, 0, .925, .3, .3, .008, 17, 26)
    for k, (z, r) in enumerate(((1.62, .3), (1.95, .25), (2.24, .19))):
        q.lathe([(z, r+.05), (z+.02, r+.05)], 23, 6); q.lathe([(z+.02, r), (z+.22, r*.96)], (5, 17, 38)[k], 6); q.lathe([(z+.21, r+.09), (z+.24, r+.09), (z+.32, r*.72)], 22, 6)
        for i in range(6): a = tau*(i+.5)/6; d = r*.872; g = q.moved(d*cos(a), d*sin(a), z+.12, math.degrees(a)+90).pitched(90); g.lathe([(.0, .048), (.006, .048)], 0, 12); g.ring(0, 0, .008, .056, .056, .01, .014, 21, 12); q.beam((d*cos(a), d*sin(a), z+.045), ((d+.09)*cos(a), (d+.09)*sin(a), z+.045), .012, 22, n=6)
    q.lathe([(2.55, .09), (2.75, .012)], 20, 8)
    for x, y, z, a in ((.27, .1, .965, 40), (-.2, -.36, 1.665, 200), (.1, -.02, 2.75, 100)):   # three terns
        g = q.moved(x, y, z, a); g.loft([[(u, w*cos(t), .055+h+w*.9*sin(t)) for t in [tau*i/8 for i in range(8)]] for u, w, h in ((-.11, .006, .02), (-.04, .026, .005), (.03, .03, .01), (.07, .016, .035))], 5); g.moved(.085, 0, .1).lathe([(-.022, .008), (0, .021), (.02, .008)], 1, 8); g.beam((.1, 0, .1), (.135, 0, .095), .007, 18, n=4); [g.beam((0, s*.01, 0), (0, s*.01, .04), .005, 18, n=4) for s in (-1, 1)]


def news(q):
    """A rack of printed news sheets and tide tables under a small roof; an honesty box takes the coins."""
    base(q, .6, 50, .06)
    for s in (-1, 1): q.box(s*.42, .1, .95, .05, .4, 1.8, 23, cut=.015)
    q.box(0, .27, .95, .84, .04, 1.7, 22); q.solid(0, .08, .95, .92, .46, 1.8); q.loft([[(x, -.3, 1.8), (x, .36, 1.98), (x, .36, 2.02), (x, -.3, 1.84)] for x in (-.54, .54)], 17); q.box(0, -.31, 1.82, 1.1, .03, .06, 21)
    rng = Random(4)
    for k in range(4):
        z = .42+.33*k; g = q.moved(0, .12, z).pitched(62); g.box(0, 0, 0, .78, .3, .015, 23); q.box(0, .045, z-.115, .8, .03, .05, 21)
        for i in range(3): x = -.26+.26*i; n = rng.randrange(2, 7); g.box(x, .01, .008+.004*n, .215, .29, .008*n, (38, 5, 16)[(i+k) % 3]); g.box(x, .1, .009+.008*n, .18, .035, .002, (0, 40, 39, 24)[rng.randrange(4)]); [g.box(x-.045+.09*(j % 2), .04-.032*(j//2), .009+.008*n, .075, .016, .002, 6) for j in range(6)]
    for h in (.3, .95, 1.6): q.box(0, .3, h, .86, .03, .07, 23)
    for i in range(9): x, z = rng.uniform(-.3, .3), rng.uniform(1.06, 1.46) if i < 6 else rng.uniform(.5, .82); w, h = rng.uniform(.09, .15), rng.uniform(.12, .2); q.moved(x, .293+.002*i, z).box(0, 0, 0, w, .004, h, (38, 5, 34, 16)[i % 4]); q.box(x, .297+.002*i, z+h*.4, .016, .008, .016, 18); [q.box(x, .296+.002*i, z+h*.2-.025*j, w*.7, .003, .008, 6) for j in range(3)]
    q.box(.36, -.12, .92, .13, .14, .2, 19, cut=.02); q.box(.36, -.12, 1.022, .06, .012, .006, 0); q.box(0, .1, 1.74, .7, .06, .03, 28); q.fixture("lamp", (0., .1, 1.7), (0., -.25, -1.), (.7, .05), 260, 2.6, (1., .72, .42))


def bottles(q):
    """A glass garden: plants under two bells, warm from the street's waste heat."""
    base(q, .7, 54); q.lathe([(.1, .6), (.14, .63), (.44, .66), (.48, .63), (.48, .56), (.4, .55)], 49, 32); q.drum(0, 0, .3, .62, .62, .42, -1, 10, True); q.drum(0, 0, .41, .57, .57, .03, 35, 28); q.ring(0, 0, .3, .668, .668, .02, .03, 21, 32)
    for x, y, r, h, n in ((-.2, .1, .29, 1.15, 3), (.3, -.12, .21, .78, 2)):
        z = .43; q.ring(x, y, z+.02, r+.02, r+.02, .04, .05, 20, 26); q.moved(x, y, z).lathe([(.03, r), (h*.62, r), (h*.8, r*.86), (h*.92, r*.55), (h, r*.12)], 31, 24, False); q.moved(x, y, z+h).lathe([(-.01, .05), (.03, .06), (.05, .025), (.08, .035), (.11, .02)], 21, 12); q.drum(x, y, z+h/2, r, r, h, -1, 8, True)
        for i in range(n): bush(q, x+.08*cos(2.2*i), y+.08*sin(2.2*i), z+.24*i, r*.62, 340+i+int(10*r)); q.beam((x, y, z), (x, y, z+h*.6), .018, 23, n=6)
    for i in range(5): a = tau*(i*.17+.52); bush(q, .43*cos(a), .43*sin(a), .4, .17, 360+i)
    q.cable([(.55, .3, .1), (.62, .32, .3), (.5, .3, .56), (.42, .2, .5)], .035, 20, 8); q.moved(.6, .33, .22).pitched(90).lathe([(-.02, .05), (0, .055), (.02, .05)], 18, 12)


DRAW = dict(buoy=buoy, viewer=viewer, chart=chart, weather=weather, capstan=capstan, birds=birds, news=news, bottles=bottles)
KINDS = tuple(DRAW)
def build(q, kind): DRAW[kind](q)
