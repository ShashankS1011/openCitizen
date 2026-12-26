"""A door for the cut corner of the narrow arcade house: until now a bare dark plate, 2.77 x 3.46 m, under a canopy.

Drawn before the plate: the plate is Y 0, the street is -Y, the pavement 0. Nothing stands out more than 0.34 m, so the walk stays free.
Four trades: a tea room, a practice, a workshop with a shutter, a serving hatch.
"""
from __future__ import annotations

import math
from math import cos, pi, sin, tau
from random import Random

HOST = "st2_arcade_townhouse_narrow_12m"
PREFIX = "ub49_wallfront_corner_"
KINDS = ("tea", "practice", "works", "hatch")
SPOT, TURN = (-4.94, -4.54), -45.                      # the plate's middle in the house, and its turn
HALF, HIGH, OUT = 1.385, 3.3, .34


def case(q, x0, x1, z0, z1, frame, back, shelves, seed, stock_):
    """A lit case in the wall: back, reveal, shelves with goods, slim bars."""
    rng = Random(seed); q.box((x0+x1)/2, -.025, (z0+z1)/2, x1-x0, .03, z1-z0, back)
    for x in (x0, x1): q.box(x, -.13, (z0+z1)/2, .06, .24, z1-z0+.06, frame)
    for z in (z0, z1): q.box((x0+x1)/2, -.13, z, x1-x0+.06, .24, .06, frame)
    for k in range(shelves):
        z = z0+(z1-z0)*k/shelves+.03
        if k: q.box((x0+x1)/2, -.12, z-.012, x1-x0-.06, .17, .024, 21)
        x = x0+.1
        while x < x1-.08:
            r = rng.uniform(.035, .062); h = min(rng.uniform(.1, .26), (z1-z0)/shelves-.1); g = q.moved(x+r, -.12, z); c = rng.choice(stock_)
            if rng.random() < .7: g.lathe([(0, r*.8), (h*.15, r), (h*.62, r), (h*.8, r*.45), (h, r*.5)], c, 12)
            else: g.box(0, 0, h*.4, r*1.9, .1, h*.8, c, cut=.01)
            x += 2*r+rng.uniform(.02, .07)


def leaf(q, x0, x1, z1, coat, frame, light, rail=True, round_=False):
    """One door leaf with its window, kick plate and handle."""
    w = x1-x0; m = (x0+x1)/2; q.box(m, -.07, z1/2+.03, w-.03, .07, z1-.06, coat, cut=.015)
    if round_: g = q.moved(m, -.105, z1*.66).pitched(90); g.lathe([(-.005, .27), (.035, .27), (.035, .22), (.012, .21), (.012, .01)], frame, 26); g.lathe([(.013, .2), (.014, .01)], light, 26)
    else:
        q.box(m, -.108, z1*.62, w-.26, .012, z1*.5, light)
        for z in (z1*.37, z1*.87): q.box(m, -.118, z, w-.2, .03, .05, frame)
        for x in (x0+.13, m, x1-.13): q.box(x, -.118, z1*.62, .035, .03, z1*.5, frame)
    q.box(m, -.11, .2, w-.12, .014, .26, 7)
    if rail: q.beam((x1-.12, -.15, .82), (x1-.12, -.15, 1.5), .035, 21, n=8); [q.beam((x1-.12, -.1, z), (x1-.12, -.155, z), .025, 21, n=6) for z in (.9, 1.42)]


def surround(q, coat, trim, plinth, width=.17):
    for s in (-1, 1): x = s*(HALF-width/2); q.box(x, -.12, 1.64, width, .22, 3.24, coat, cut=.03); q.box(x, -.14, .2, width+.05, .27, .4, plinth, cut=.02); q.box(x, -.145, 3.02, width+.06, .27, .1, trim)
    q.box(0, -.13, 3.23, 2*HALF, .24, .13, coat, cut=.02); q.box(0, -.16, .035, 2*HALF-.1, .32, .07, 54, cut=.015)


def build(q, kind):
    rng = Random(kind)
    if kind == "tea":
        surround(q, 23, 21, 54); leaf(q, -1.18, -.5, 2.36, 24, 23, 12); leaf(q, -.5, .18, 2.36, 24, 23, 12, rail=False); q.beam((-.4, -.15, .82), (-.4, -.15, 1.5), .035, 21, n=8); q.box(.24, -.11, 1.2, .1, .2, 2.4, 23)
        case(q, .34, 1.17, .92, 2.36, 23, 12, 4, "tea goods", (17, 21, 39, 5, 24, 20)); q.box(.755, -.12, .46, .86, .2, .8, 24, cut=.02); [q.box(.42+.168*i, -.225, .46, .02, .02, .7, 21) for i in range(5)]
        q.box(0, -.12, 2.44, 2.4, .22, .09, 23); q.box(0, -.03, 2.82, 2.36, .03, .66, 28)                       # the light above the door, behind rays of teak
        for i in range(13): t = pi*(i+.5)/13; q.beam((.13*cos(t), -.1, 2.5+.1*sin(t)), (1.16*cos(t)/max(abs(cos(t)), .58)*.98 if abs(cos(t)) > .5 else 1.16*cos(t)/.5*.9, -.1, 2.5+min(.64, 1.2*sin(t))), .035, 23, n=6)
        q.moved(0, -.1, 2.5).ring(0, 0, 0, .15, .15, .05, .05, 21, 16)
        g = q.moved(.78, -.27, .84); g.box(0, 0, 0, .8, .14, .14, 20, cut=.02)
        for i in range(9): x = -.34+.085*i; [g.beam((x, 0, .05), (x+rng.uniform(-.07, .07), rng.uniform(-.05, .04), .05+rng.uniform(.1, .22)), .012, 36, n=5) for _ in range(3)]; g.moved(x, rng.uniform(-.03, .03), .2).lathe([(0, .012), (.02, .035), (.045, .01)], rng.choice((39, 38, 44)), 8)
    elif kind == "practice":
        surround(q, 5, 7, 3, .2); [leaf(q, x, x+.8, 2.3, 17, 7, 26, rail=False, round_=True) for x in (-1.12, -.3)]; [q.box(-.3+s*.07, -.14, 1.15, .035, .06, .5, 7, cut=.01) for s in (-1, 1)]
        q.box(0, -.13, 2.38, 2.36, .22, .1, 5, cut=.02); q.box(-.31, -.245, 2.38, 1.5, .012, .035, 27); q.box(.86, -.06, 1.2, .62, .09, 2.24, 5, cut=.03)
        for i in range(6): z = .5+.17*i; q.box(.86, -.115, z, .46, .03, .15, (3, 9)[i % 2], cut=.01); q.box(.86, -.133, z+.035, .26, .01, .018, 0)          # letter boxes
        q.box(.86, -.115, 1.78, .24, .035, .4, 13, cut=.015); q.box(.86, -.135, 1.88, .17, .008, .12, 27); [q.box(.80+.06*(i % 3), -.136, 1.75-.05*(i//3), .03, .012, .025, 7) for i in range(6)]
        q.box(0, -.04, 2.8, 2.34, .05, .7, 3); [q.box(0, -.09, 2.52+.085*i, 2.3, .07, .02, 7) for i in range(8)]; g = q.moved(.86, -.12, 2.2).pitched(90); g.lathe([(0, .1), (.05, .1), (.07, .07)], 26, 18)
    elif kind == "works":
        surround(q, 3, 19, 1, .16); q.box(-.36, -.04, 1.22, 1.62, .05, 2.42, 0)
        for i in range(17): z = .1+i*.128; q.box(-.36, -.085-(.012 if i % 2 else 0), z, 1.6, .05, .115, 9 if i % 6 else 6, cut=.012)
        for s in (-1, 1): q.box(-.36+s*.83, -.12, 1.25, .08, .16, 2.46, 6)
        q.moved(-1.2, -.16, 2.5).beam((0, 0, 0), (1.68, 0, 0), .24, 6, n=14); q.box(-.36, -.17, .13, 1.58, .05, .1, 19); [q.box(-1.05+.23*i, -.198, .13, .1, .008, .1, 1) for i in range(7)]
        leaf(q, .56, 1.2, 2.2, 10, 6, 12, rail=True); q.box(.88, -.11, 2.3, .72, .18, .1, 6)
        for x in (-1.0, .28): g = q.moved(x, -.1, 2.86).pitched(90); g.lathe([(0, .13), (.06, .13), (.09, .1)], 6, 16); g.lathe([(.09, .095), (.14, .07), (.15, .01)], 28, 16); g.ring(0, 0, .15, .11, .11, .015, .02, 1, 14)
        q.cable([(-1.0, -.1, 2.98), (-1., -.09, 3.15), (.28, -.09, 3.15), (.28, -.1, 2.98)], .03, 1, 6); q.cable([(.28, -.09, 3.15), (1.1, -.09, 3.14), (1.12, -.1, 2.4)], .03, 1, 6); q.box(.88, -.1, 2.8, .5, .12, .5, 13, cut=.02); [q.box(.88, -.17, 2.62+.07*i, .42, .02, .03, 6) for i in range(6)]
    else:
        surround(q, 20, 21, 50); q.box(-.2, -.1, .52, 1.9, .18, .96, 4, cut=.02); [q.box(-1.02+.205*i, -.2, .52, .1, .025, .84, 23, cut=.008) for i in range(9)]; q.box(-.2, -.18, 1.04, 2.0, .32, .06, 22, cut=.012)
        case(q, -1.12, .72, 1.12, 2.3, 20, 28, 2, "cups", (5, 21, 38, 17, 18, 41)); g = q.moved(-.62, -.2, 1.07); g.lathe([(0, .11), (.05, .12), (.3, .12), (.36, .06), (.42, .02)], 21, 18); g.beam((.1, 0, .18), (.17, -.03, .16), .025, 21, n=6)
        for i in range(3): q.moved(.1+.15*i, -.22, 1.07).lathe([(0, .035), (.015, .04), (.08, .05), (.08, .042), (.02, .03)], 5, 14)
        for i in range(4): x = -.97+.51*i; g = q.moved(x, -.2, 2.42).pitched(-68); g.box(0, 0, 0, .47, .03, .46, (4, 17)[i % 2], cut=.01); q.beam((x+.2, -.1, 2.3), (x+.2, -.31, 2.52), .014, 7, n=5)      # the shutters, folded up
        leaf(q, .8, 1.2, 2.2, 22, 21, 12, rail=False); q.box(0, -.05, 2.86, 2.34, .06, .56, 4)
        for i in range(3): x = -.78+.78*i; q.box(x, -.1, 2.86, .62, .04, .42, 53, cut=.01); q.box(x, -.1, 3.08, .66, .06, .03, 21); [q.box(x-.03-.02*(j % 3), -.125, 2.98-.075*j, .4-.06*(j*i % 3), .006, .014, 38) for j in range(4)]
