"""Signs of people beside the sheds and in the yards: a potting table, a stove with stools, a barrow, tools left in the earth; corner posts and gates.
Metres, z = 0 the ground, x along the wall behind it, -y towards the viewer. Sizes are those of real things."""
from __future__ import annotations

import math
import random

from . import AMBERP, BRONZE, CHALK, CONCRETE, GREEN, IRON, LANTERN, RECESS, RIB, RUST, SLATE, TEAL, TITAN, path
from .yards import CANVAS, SOIL, WOOD, blade, head


def cone(m, x, y, z0, z1, r0, r1, mat, n=14):
    at = lambda r, z: [(x+r*math.cos(k*math.tau/n), y+r*math.sin(k*math.tau/n), z) for k in range(n)]
    m.loft([at(r0, z0), at(r1, z1)], mat)


def pot(m, x, y, z, q, r, mat=RUST, green=True):
    cone(m, x, y, z, z+q*1.12, q*.66, q*.93, mat)
    m.drum(x, y, z+q*1.2, q*.98, q, q*.16, mat, 12); m.drum(x, y, z+q*1.27, q*.84, q*.84, .01, SOIL, 10)
    if green: head(m, x, y, z+q*1.25, q*r.uniform(1.2, 1.7), r)


def can(m, x, y, z, mat=TEAL):
    """A watering can: body, spout with a rose, a hoop to carry it by."""
    cone(m, x, y, z, z+.3, .125, .105, mat); m.beam((x+.1, y, z+.07), (x+.36, y, z+.33), .035, mat, n=7); m.drum(x+.37, y, z+.34, .045, .045, .04, BRONZE, 8)
    path(m, [(x-.11, y, z+.08), (x-.24, y, z+.2), (x-.16, y, z+.36), (x, y, z+.42), (x+.1, y, z+.3)], .02, BRONZE, n=5)


def stool(m, x, y, h, mat):
    m.drum(x, y, h, .18, .19, .045, mat, 16)
    for k in range(3): t = k*math.tau/3+.4; m.beam((x+.11*math.cos(t), y+.11*math.sin(t), h), (x+.19*math.cos(t), y+.19*math.sin(t), 0), .028, SLATE, n=6)


def spade(m, x, y, turn, fork=False):
    """Left standing in the earth."""
    c, s = math.cos(turn), math.sin(turn); a, b = (x, y, .16), (x+.22*c, y+.22*s, 1.08); m.beam(a, b, .032, WOOD, n=6); m.beam((b[0]-.07*s, b[1]+.07*c, 1.1), (b[0]+.07*s, b[1]-.07*c, 1.1), .03, SLATE, n=6)
    if fork:
        for k in range(4): q = (k-1.5)*.055; m.beam((x-q*s, y+q*c, .2), (x-.05*c-q*s, y-.05*s+q*c, -.06), .013, TITAN, n=4)
        m.beam((x+.09*s, y-.09*c, .2), (x-.09*s, y+.09*c, .2), .018, TITAN, n=4)
    else: m.loft([[(x-.09*s, y+.09*c, z), (x+.09*s, y-.09*c, z), (x+.09*s+.02*c, y-.09*c+.02*s, z), (x-.09*s+.02*c, y+.09*c+.02*s, z)] for z in (-.1, .2)], TITAN)


def potting(m):
    """A long table against the wall: seedlings in trays, pots, twine, a lamp on a bent arm; sacks of earth below."""
    r = random.Random(3); w = 2.1
    for k in range(4): m.box(0, -.27+k*.18, .86, w, .165, .04, WOOD, cut=.008, solid=k == 0)
    for x in (-w/2+.12, w/2-.12):
        for y in (-.3, .3): m.box(x, y, .33, .07, .07, 1.05, SLATE)
    m.box(0, 0, .22, w-.2, .6, .03, WOOD); m.box(0, .37, 1.06, w, .04, .38, WOOD, cut=.01); m.solid(0, 0, .45, w, .72, .9)
    for i in range(3):                                                                         # trays of seedlings
        x = -.78+i*.44; m.box(x, .05, .91, .38, .3, .06, RECESS if i % 2 else TEAL)
        for a in range(4):
            for b in range(3): blade(m, (x-.14+a*.093, -.05+b*.1, .93), r.uniform(0, 6), .07, r.uniform(.05, .1), .04, GREEN)
    for x, q in ((.5, .1), (.72, .085), (.9, .12)): pot(m, x, .14, .88, q, r, r.choice((RUST, CHALK)))
    for k in range(4): cone(m, .58, -.17, .885+k*.035, .975+k*.035, .062, .09, RUST)                  # empty ones, one in the other
    m.drum(.86, -.16, .93, .05, .05, .09, AMBERP, 12); spin = [(.3, -.12), (.24, -.2)]
    for x, y in spin: m.beam((x, y, .895), (x+.26, y+.03, .895), .022, WOOD, n=5); m.box(x-.06, y, .895, .12, .05, .015, TITAN)
    path(m, [(-1., .33, .88), (-1., .33, 1.6), (-.86, .2, 1.74), (-.7, .05, 1.68)], .03, SLATE); cone(m, -.68, .03, 1.57, 1.68, .11, .035, BRONZE); m.drum(-.68, .03, 1.565, .07, .07, .02, LANTERN, 12)
    for x, y, t in ((-.6, .02, .2), (-.1, .05, -.15)):                                            # sacks
        for h, q in ((.31, 1.), (.43, .92)): m.box(x, y, h, .62*q, .4*q, .13, CANVAS if h < .4 else CHALK, cut=.05)
    can(m, .62, -.02, .235); can(m, 1.32, -.1, 0., RUST); pot(m, 1.35, .32, 0., .2, r, CHALK); pot(m, -1.35, .2, 0., .24, r)


def stove(m):
    """Where they sit: a round stove with a kettle, two stools and a crate as a table, cups on it."""
    m.box(0, -.2, -.17, 2.3, 1.9, .38, CONCRETE, solid=True, cut=.06)
    cone(m, 0, .2, .1, .6, .23, .29, IRON, 18); m.solid(0, .2, .35, .55, .55, .7); m.drum(0, .2, .61, .31, .31, .04, SLATE, 18); m.box(0, -.075, .36, .22, .03, .13, LANTERN, cut=.02); m.drum(0, .2, .13, .1, .1, .06, IRON, 10)
    for k in range(3): t = k*math.tau/3+.5; m.beam((.2*math.cos(t), .2+.2*math.sin(t), .15), (.27*math.cos(t), .2+.27*math.sin(t), 0), .035, SLATE, n=6)
    path(m, [(0, .42, .5), (0, .55, .75), (0, .55, 2.15)], .11, IRON, n=12); cone(m, 0, .55, 2.2, 2.3, .14, .04, IRON)
    cone(m, .05, .17, .63, .77, .115, .075, TITAN); cone(m, .05, .17, .77, .8, .06, .02, SLATE); m.beam((.14, .17, .7), (.24, .13, .78), .025, TITAN, n=6); path(m, [(-.04, .17, .77), (-.02, .17, .88), (.12, .17, .88), (.14, .17, .77)], .014, SLATE, n=5)
    stool(m, -.8, -.35, .46, WOOD); stool(m, .75, -.55, .42, AMBERP)
    for z in (.05, .19, .33): m.box(-.02, -.95, z, .55, .38, .1, WOOD, cut=.008)
    m.box(-.02, -.95, .19, .5, .33, .3, RECESS); m.box(-.02, -.95, .385, .58, .4, .02, WOOD); m.solid(-.02, -.95, .2, .55, .38, .4)
    for x, y, q in ((-.15, -.9, CHALK), (.12, -1.02, TEAL)): cone(m, x, y, .395, .485, .032, .043, q, 12)
    cone(m, .02, -.86, .396, .43, .06, .11, BRONZE)
    for k in range(7): m.beam((-.9+(k % 3)*.09, .5, .06+.09*(k//3)), (-.38+(k % 3)*.03, .52, .06+.09*(k//3)), .085, WOOD, n=7)


def barrow(m):
    """A barrow on one broad wheel, half full of earth, with a spade across; fork and spade in the ground beside it."""
    m.loft([[(-.18, -.28, .38), (.18, -.28, .38), (.18, .3, .38), (-.18, .3, .38)], [(-.32, -.46, .68), (.32, -.46, .68), (.32, .42, .68), (-.32, .42, .68)]], TEAL)
    m.loft([[(-.29, -.42, .66), (.29, -.42, .66), (.29, .38, .66), (-.29, .38, .66)], [(-.14, -.2, .8), (.12, -.16, .82), (.12, .18, .8), (-.14, .16, .78)]], SOIL)
    for x in (-.32, .32): m.beam((x, -.46, .68), (x, .42, .68), .03, SLATE, n=6)
    for y in (-.46, .42): m.beam((-.32, y, .68), (.32, y, .68), .03, SLATE, n=6)
    for s in (-1, 1): path(m, [(s*.1, -.62, .2), (s*.22, -.3, .4), (s*.27, .5, .56), (s*.29, 1.02, .66)], .035, SLATE); path(m, [(s*.22, .28, .4), (s*.26, .4, .02)], .03, SLATE); m.beam((s*.29, .9, .64), (s*.29, 1.04, .665), .045, RECESS, n=8)
    w = m.moved(0, -.62, .2, 0)
    for k in range(18): a, b = k*math.tau/18, (k+1)*math.tau/18; w.beam((0, .17*math.cos(a), .17*math.sin(a)), (0, .17*math.cos(b), .17*math.sin(b)), .085, RECESS, n=6)
    w.beam((-.1, 0, 0), (.1, 0, 0), .06, TITAN, n=8); m.solid(0, 0, .4, .7, 1.3, .8); m.beam((.12, -.5, .8), (-.05, .62, .86), .03, WOOD, n=6)
    spade(m, .95, -.2, 1.9); spade(m, 1.25, .15, 1.2, True); can(m, -.75, .25, 0.)
    m.box(-.8, -.35, .13, .5, .34, .24, WOOD, cut=.01); r = random.Random(8)
    for k in range(7): head(m, -.98+.12*(k % 4), -.44+.17*(k//4), .25, .11, r, GREEN)


def reel(m):
    """A hose on its reel by a stand-pipe, one length left lying in the grass."""
    m.beam((0, .1, -.3), (0, .1, 1.), .06, TITAN, n=8, solid=True); m.beam((0, .1, .92), (0, -.1, .9), .04, BRONZE, n=8); m.beam((0, -.1, .92), (0, -.11, .8), .035, BRONZE, n=8); m.drum(0, .1, 1.04, .055, .055, .03, AMBERP, 10)
    for s in (-1, 1): m.beam((.5+s*.16, 0, 0), (.5+s*.16, 0, .5), .035, SLATE, n=6);
    for k in range(6):
        for j in range(20):
            a, b = j*math.tau/20, (j+1)*math.tau/20; q = .2+.03*(k % 2); x = .37+k*.05; m.beam((x, q*math.cos(a), .5+q*math.sin(a)), (x+.05*(j == 19), q*math.cos(b), .5+q*math.sin(b)), .034, GREEN if k % 3 else TEAL, n=5)
    path(m, [(.62, -.2, .45), (.75, -.4, .06), (1.2, -.7, .02), (1.9, -.55, .02), (2.3, -.95, .02), (1.9, -1.4, .02), (1.2, -1.25, .02), (.9, -1.6, .02)], .034, TEAL, n=6); m.beam((.9, -1.6, .02), (.82, -1.74, .03), .045, BRONZE, n=8)


def post(m):
    """Stands where two yard walls meet or end: a pier with a small lamp."""
    m.box(0, 0, -.25, .5, .5, 1.7, CONCRETE, solid=True, cut=.04); m.box(0, 0, 1.45, .34, .34, 1.75, SLATE, solid=True, cut=.04); m.box(0, 0, 2.36, .44, .44, .08, RIB, cut=.03); m.box(0, 0, 2.27, .3, .3, .07, LANTERN)


def gate_5(m):
    """A sliding gate, two thirds open: a rail in the ground, the leaf drawn back past its post."""
    m.box(0, 0, .015, 5.4, .16, .05, TITAN)
    for x in (-2.6, 2.6): m.box(x, 0, 1.1, .22, .22, 2.5, SLATE, solid=True, cut=.03); m.box(x, 0, 2.38, .28, .28, .07, RIB)
    m.box(2.6, -.13, 1.25, .13, .05, .22, TEAL); y = .22; x0, x1 = -4.7, -1.2
    for z in (.18, 2.): m.beam((x0, y, z), (x1, y, z), .07, SLATE, n=6)
    for x in (x0, (x0+x1)/2, x1): m.beam((x, y, .18), (x, y, 2.), .06, SLATE, n=6)
    for i in range(16): x = x0+.15+i*(x1-x0-.3)/15; m.beam((x, y, .22), (x+.1, y, 1.96), .035, RIB if i % 5 else TEAL, n=5)
    m.solid((x0+x1)/2, y, 1.1, x1-x0, .1, 1.9)
    for x in (x0+.4, x1-.4): m.beam((x, y-.04, .1), (x, y+.04, .1), .14, IRON, n=12)


PARTS = dict(potting=potting, stove=stove, barrow=barrow, reel=reel, post=post, gate_5=gate_5)
