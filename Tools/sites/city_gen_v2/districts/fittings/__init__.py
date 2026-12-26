"""Nine things for the frames in the street walls that held 6,843 fans and heat exchangers of two kinds.

The frame is 2.06 m wide, from 1.04 to 3.40 m above the pavement, and 0.47 m deep. The wall is Y 0, the street -Y.
"""
from __future__ import annotations

import math
from math import cos, pi, sin, tau
from random import Random

from ..plazas import bush

OLD = ("ub49_extractor", "ub49_interchanger")
PREFIX = "ub49_streetgoods_fit_"
LOW, HIGH, HALF, DEEP = 1.05, 3.39, 1.02, .47


def frame(q, back, trim, deep=.12, solid=.46):
    q.box(0, -.02, 2.22, 2.02, .04, 2.32, back)
    for s in (-1, 1): q.box(s*.985, -deep/2, 2.22, .07, deep, 2.32, trim, cut=.012); q.box(0, -deep/2, 2.22+s*1.13, 2.04, deep, .07, trim, cut=.012)
    q.solid(0, -solid/2, 2.22, 1.92, solid, 2.1)


def garden(q):
    """Three troughs of herbs and ferns with their watering pipe."""
    frame(q, 23, 20); [q.box(-.92+.115*i, -.046, 2.22, .1, .012, 2.2, 35 if i % 3 else 23) for i in range(17)]
    for k, z in enumerate((1.2, 1.93, 2.66)):
        q.taper(0, -.235, z-.1, 1.84, .34, .05, ((0, .05), (.02, .03), (.2, 0), (.22, 0)), 20 if k != 1 else 17); q.box(0, -.235, z+.115, 1.76, .27, .02, 35)
        for i in range(6): bush(q, -.7+.28*i, -.23, z+.11, .16+.034*((i*3+k) % 4), 500+17*k+i)
        for s in (-.7, .7): q.beam((s, -.05, z-.12), (s, -.32, z-.1), .03, 1, n=6)
    q.cable([(.93, -.1, 1.12), (.93, -.1, 3.2), (.85, -.14, 3.27), (-.85, -.14, 3.27)], .035, 21, 8); [q.moved(-.7+.35*i, -.14, 3.25).lathe([(-.05, .012), (-.02, .028), (0, .02)], 21, 8) for i in range(5)]
    g = q.moved(.93, -.13, 1.5).pitched(90); g.ring(0, 0, .03, .07, .07, .014, .016, 18, 16); g.beam((-.06, 0, .03), (.06, 0, .03), .014, 18, n=5); g.lathe([(-.02, .03), (.03, .02)], 21, 10)


def lockers(q):
    """The parcel lockers of the house, one left open."""
    rng = Random(12); q.box(0, -.17, 2.22, 2.04, .34, 2.32, 2, cut=.03); q.solid(0, -.2, 2.22, 2.0, .4, 2.3); q.box(0, -.2, 3.33, 2.06, .4, .06, 3, cut=.015); q.box(0, -.375, 3.29, 1.7, .03, .02, 26)
    x = -.95
    for c, w in enumerate((.42, .42, .3, .42, .34)):
        z = 1.12
        for h in {0: (.34, .34, .7, .34, .34), 1: (.7, .34, .34, .34, .34), 2: (.52, .62, .92), 3: (.34, .34, .34, .34, .7), 4: (.7, .7, .66)}[c]:
            m, y = x+w/2, -.345; coat = (17, 9, 4, 9, 20, 9)[rng.randrange(6)] if c != 2 else 13
            if (c, round(z, 2)) == (1, 1.82): q.box(m, -.342, z+h/2, w-.05, .012, h-.05, 0); q.box(m-.03, -.36, z+.11, .22, .06, .16, 41, cut=.01); q.box(m-.03, -.392, z+.11, .035, .004, .165, 38); q.moved(x+.02, -.35, z+h/2, -68).box(w/2-.03, 0, 0, w-.05, .018, h-.04, coat, cut=.008)
            elif c == 2 and z > 1.3 and h < .7: q.box(m, y-.01, z+h/2, w-.04, .035, h-.04, 13, cut=.012); q.box(m, y-.03, z+h*.72, w-.12, .008, .16, 27); [q.box(m-.05+.05*(i % 3), y-.031, z+h*.44-.045*(i//3), .032, .01, .028, 7) for i in range(9)]
            else:
                q.box(m, y-.008, z+h/2, w-.03, .03, h-.03, coat, cut=.012); q.box(x+w-.075, y-.028, z+h/2, .025, .012, .09, 0); q.box(m-.03, y-.026, z+h-.07, .07, .006, .028, 38)
                if rng.random() < .4: [q.box(m, y-.026, z+h*.36-.025*i, w*.45, .006, .009, 0) for i in range(3)]
                if rng.random() < .25: q.moved(m, y-.027, z+h*.42, 0).box(0, 0, 0, .1, .004, .07, rng.choice((39, 38, 19)))
            z += h
        x += w


def window(q, cat=False):
    """A kitchen window with its light on: half a curtain, herbs on the sill, and behind one in fourteen a cat."""
    q.box(0, -.02, 2.22, 2.02, .04, 2.32, 34); q.solid(0, -.19, 2.2, 1.9, .38, 2.2); q.box(0, -.06, 2.3, 1.62, .02, 1.7, 12)
    for s in (-1, 1): q.box(s*.86, -.15, 2.3, .11, .3, 1.86, 22, cut=.02); q.box(0, -.15, 2.3+s*.88, 1.83, .3, .1, 22, cut=.02)
    q.box(0, -.21, 1.38, 1.98, .4, .06, 54, cut=.015); q.box(0, -.22, 3.27, 2.02, .42, .05, 20, cut=.012); q.loft([[(x, -.02, 3.36), (x, -.44, 3.25), (x, -.44, 3.22), (x, -.02, 3.3)] for x in (-1.01, 1.01)], 20)
    for x in (-.27, .27): q.box(x, -.12, 2.3, .045, .06, 1.66, 22)
    q.box(0, -.12, 2.66, 1.62, .06, .045, 22); q.box(.0, -.085, 1.62, 1.6, .05, .03, 23)
    for s in (-1, 1):                                   # gathered cloth on a rail
        for i in range(9): x = s*(.29+.058*i); q.moved(x, -.095, 0).loft([[(.03*cos(t), .014*sin(t)-.004*(i % 2), z) for t in [tau*j/8 for j in range(8)]] for z in ((1.72, 2.62) if s < 0 else (2.3, 2.62))], 38 if (i+s) % 4 else 39, False, False)
    q.beam((-.8, -.11, 2.6), (.8, -.11, 2.6), .016, 21, n=6)
    for i, x in enumerate((-.6, -.38, .72)): g = q.moved(x, -.28, 1.41); g.lathe([(0, .055), (.13, .08), (.15, .083), (.15, .07), (.12, .065)], (10, 17, 5)[i], 14); bush(q, x, -.28, 1.51, .12, 600+i)
    if cat:
        c = q.moved(.24, -.27, 1.41, 160); c.lathe([(0, .085), (.03, .1), (.1, .09), (.19, .055), (.25, .04)], 53, 14); h = c.moved(0, .02, .29); h.lathe([(-.055, .02), (-.035, .05), (0, .06), (.035, .048), (.052, .015)], 53, 14)
        for s in (-1, 1): h.loft([[(s*.018, -.01, .035), (s*.052, -.01, .03), (s*.052, .012, .03), (s*.018, .012, .035)], [(s*.034, -.002, .092), (s*.039, -.002, .09), (s*.039, .003, .09), (s*.034, .003, .092)]], 53)
        c.cable([(.07, -.02, .03), (.14, .03, .02), (.16, .1, .03), (.1, .14, .035)], .028, 53, 7)
    for s in (-1, 1): q.box(s*.95, -.09, 2.3, .11, .05, 1.7, 17); [q.box(s*.95, -.12, 1.55+.115*i, .09, .012, .07, 17) for i in range(14)]


def notice(q):
    """The notices of the quarter behind glass: a harbour chart, tide tables, pinned sheets."""
    rng = Random(77); frame(q, 23, 20, .2, .24); q.box(0, -.05, 2.3, 1.82, .02, 1.86, 35); q.box(-.36, -.065, 2.62, 1.02, .012, 1.1, 4); q.box(-.36, -.072, 2.62, .96, .006, 1.04, 40)
    for k in range(4): pts = [(-.82+.092*i, -.077-.001*k, 2.42+.12*k+.07*sin(i*.8+k*.4)+.03*sin(i*2.1)) for i in range(11)]; q.cable(pts, .009, (21, 7, 7, 7)[k], 4)
    for i in range(9): q.box(-.8+.1*i, -.077, 2.94+.05*(i % 3), .035, .004, .035, 21)
    for i in range(5): q.box(-.36, -.077, 2.2-.024*i, .7-.1*(i % 2), .004, .008, 38)
    for i in range(3): x = .4+.235*i-.02; q.box(x, -.064, 2.83, .2, .008, .62, (38, 16, 5)[i]); q.box(x, -.07, 3.08, .16, .004, .05, (39, 40, 24)[i]); [q.box(x-.03, -.07, 3.0-.045*j, .1, .004, .012, 6) for j in range(10)]; [q.box(x+.06, -.07, 3.0-.045*j, .03, .004, .012, 0) for j in range(10)]
    for i in range(14):
        x, z = -.78+.12*i+rng.uniform(-.02, .02), rng.uniform(1.55, 1.9) if i < 9 else rng.uniform(2.1, 2.36); w, h = rng.uniform(.13, .21), rng.uniform(.16, .26); g = q.moved(x, -.064-.003*(i % 4), z)
        g.box(0, 0, 0, w, .004, h, (38, 16, 5, 34, 19)[rng.randrange(5)]); g.box(0, -.006, h*.42, .018, .01, .018, 18); g.box(0, -.004, h*.12, w*.7, .003, h*.3, (3, 17, 20, 40)[i % 4]) if i % 3 == 0 else [g.box(0, -.004, h*.22-.028*j, w*.7, .003, .01, 6) for j in range(4)]
    q.box(0, -.27, 3.33, 1.96, .36, .04, 20, cut=.012); q.box(0, -.3, 3.3, 1.7, .05, .025, 28); q.fixture("lamp", (0., -.3, 3.28), (0., .12, -1.), (1.6, .05), 300, 2.6, (1., .74, .45))
    q.box(0, -.17, 1.18, 1.8, .22, .03, 23); [q.box(-.7+.2*i, -.17, 1.24+.02*(i % 3), .15, .1, .1+.03*(i % 2), (38, 5, 16, 34)[i % 4]) for i in range(7)]


def tools(q):
    """The street's shared tools: each has its painted place on the board."""
    frame(q, 22, 6); q.box(0, -.05, 2.42, 1.86, .02, 1.6, 17); q.box(0, -.25, 1.42, 1.9, .42, .06, 23, cut=.012); q.box(0, -.2, 1.24, 1.84, .3, .26, 3, cut=.015); [q.box(-.62+.62*i, -.36, 1.24, .56, .02, .2, 11, cut=.01) for i in range(3)]; [q.box(-.62+.62*i, -.378, 1.28, .2, .02, .025, 7) for i in range(3)]
    for i, h in enumerate((.42, .5, .36, .44, .3)):     # spanners
        x = -.8+.11*i; q.box(x, -.065, 2.85-h/2, .035, .012, h+.1, 5); q.beam((x, -.085, 2.85), (x, -.085, 2.85-h), .022, 7, n=6); [q.moved(x, -.085, z).pitched(90).ring(0, 0, 0, .042, .042, .018, .02, 7, 12) for z in (2.88, 2.82-h)]
    for i, h in enumerate((.32, .38, .3)): x = -.18+.15*i; q.box(x, -.065, 2.86-h/2, .05, .01, h, 5); q.beam((x, -.09, 2.98), (x, -.09, 2.98-h), .03, 23, n=8); q.box(x, -.09, 2.96, .15, .045, .05, 1, cut=.008)    # hammers
    g = q.moved(.55, -.09, 2.72).pitched(90)
    for k in range(4): g.ring(0, 0, .012+.022*k, .25-.012*(k % 2), .25-.012*(k % 2), .034, .026, 18, 28)          # a coiled hose
    g.lathe([(0, .09), (.12, .09), (.13, .11), (.15, .11)], 6, 16); q.cable([(.55, -.16, 2.48), (.62, -.17, 2.2), (.5, -.2, 2.0), (.58, -.3, 1.6)], .034, 18, 7); q.moved(.58, -.3, 1.46).lathe([(0, .02), (.06, .03), (.14, .03)], 21, 10)
    for i in range(6): x = -.8+.13*i; h = .2+.03*(i % 3); q.beam((x, -.09, 2.2), (x, -.09, 2.2-h), .012, 7, n=6); q.beam((x, -.09, 2.32), (x, -.09, 2.2), .036, (18, 19, 4)[i % 3], n=8)      # drivers
    q.beam((-.88, -.075, 2.24), (.06, -.075, 2.24), .02, 6, n=6); v = q.moved(-.6, -.32, 1.45); v.box(0, 0, .04, .16, .14, .08, 4, cut=.015); v.box(-.05, 0, .13, .05, .13, .12, 4, cut=.01); v.box(.06, 0, .13, .04, .13, .12, 4, cut=.01); v.beam((.05, 0, .12), (.2, 0, .12), .025, 7, n=8); v.beam((.2, -.07, .12), (.2, .07, .12), .014, 7, n=6)
    for i, (x, c) in enumerate(((-.2, 19), (-.05, 18), (.12, 5))): q.moved(x, -.2, 1.45).lathe([(0, .055), (.13, .055), (.14, .045), (.16, .045)], c, 14)
    q.box(0, -.2, 3.31, 1.86, .34, .04, 6); q.box(0, -.26, 3.28, 1.5, .05, .025, 28); [q.box(.42+.13*i, -.075, 2.18, .1, .012, .14, (38, 34, 16)[i]) for i in range(3)]


def tanks(q):
    """Two tanks that gather the dew of the roofs, with their gauges and a tap at the foot."""
    frame(q, 3, 6); [q.box(0, -.045, 1.2+.17*i, 1.86, .012, .02, 2) for i in range(13)]
    for z, coat, a in ((2.86, 5, 21), (2.12, 4, 21)):
        g = q.moved(0, -.25, z); n = 26
        def hoop(x, r): return [(x, r*cos(tau*j/n), r*sin(tau*j/n)) for j in range(n)]
        g.loft([hoop(x, r) for x, r in ((-.86, .02), (-.85, .1), (-.8, .19), (-.74, .215), (.74, .215), (.8, .19), (.85, .1), (.86, .02))], coat); [g.loft([hoop(x-.02, .222), hoop(x+.02, .222)], a, False, False) for x in (-.6, -.05, .5)]; [g.box(x, .16, -.2, .05, .18, .1, 6) for x in (-.6, .5)]
        d = g.moved(.23, -.2, .02).pitched(90); d.lathe([(0, .07), (.03, .075), (.04, .065)], 20, 20); d.drum(0, 0, .042, .06, .06, .004, 38, 18); d.beam((0, 0, .047), (.035, .025, .047), .008, 18, n=4)
        g.box(-.33, -.216, 0, .05, .015, .26, 0); g.box(-.33, -.226, -.03, .022, .008, .18, 27)
    for x in (-.72, .7): q.cable([(x, -.25, 2.66), (x, -.25, 2.32)], .05, 21, 8)
    q.cable([(.7, -.25, 1.92), (.7, -.25, 1.7), (.6, -.22, 1.62), (-.3, -.22, 1.62), (-.4, -.25, 1.54), (-.4, -.3, 1.44)], .045, 21, 8); q.moved(-.4, -.3, 1.36).lathe([(0, .02), (.06, .026), (.1, .035)], 21, 10); q.cable([(-.72, -.25, 3.06), (-.72, -.2, 3.2), (-.6, -.12, 3.3), (.6, -.12, 3.3)], .045, 21, 8)
    for x, z in ((.2, 1.62), (-.1, 1.62)): v = q.moved(x, -.26, z).pitched(90); v.lathe([(-.03, .04), (.03, .022), (.06, .018)], 21, 10); v.ring(0, 0, .07, .075, .075, .014, .016, 18, 16); [v.beam((.07*cos(t), .07*sin(t), .07), (-.07*cos(t), -.07*sin(t), .07), .01, 18, n=4) for t in (0, pi/2)]
    g = q.moved(-.4, -.25, 1.08); g.lathe([(0, .12), (.02, .16), (.17, .2), (.19, .21), (.19, .18), (.05, .14)], 7, 20); q.box(.42, -.12, 1.32, .7, .14, .3, 9, cut=.02); [q.box(.42, -.195, 1.22+.045*i, .56, .012, .016, 6) for i in range(5)]


def picture(q):
    """A picture in glazed tiles: a ship over the waves, made by the neighbours, so no two tiles are quite alike."""
    rng = Random(21); frame(q, 54, 54, .1, .14); nx, nz = 15, 17; w, h = 1.84/nx, 2.12/nz
    def tone(u, v): return 38 if v < .5+.06*sin(u*7) else 49 if v < .8+.05*sin(u*5+1) else 54
    for i in range(nx):
        for j in range(nz):
            x, z = -.92+w*(i+.5), 1.16+h*(j+.5); d = .012+rng.uniform(0, .014); t = tone((i+.5)/nx, (j+.5)/nz)
            if rng.random() < .012: continue
            q.box(x, -.04-d/2, z, w-.01, d, h-.01, t, cut=.006)
    def flat(pts, y, d, mat): q.loft([[(x, y, z) for x, z in pts], [(x, y-d, z) for x, z in pts]], mat)     # a cut shape on the tiles; points run so that its face looks at the street
    for k, (c, z0) in enumerate(((4, 1.86), (17, 1.66), (40, 1.44))):
        n = 16; top = [(-.91+1.82*i/n, z0+.07*sin(i*.95+k*1.9)+.025*sin(i*2.3+k)) for i in range(n+1)]
        for a, b in zip(top, top[1:]): flat([(a[0], 1.17), (b[0], 1.17), b, a], -.066-.012*k, .012, c)
    flat([(-.55, 2.12), (-.3, 1.97), (.35, 1.97), (.68, 2.2), (.4, 2.16), (-.2, 2.13)], -.066, .018, 5); flat([(-.5, 2.16), (-.12, 2.18), (-.2, 2.62)], -.066, .014, 21); flat([(-.06, 2.18), (.42, 2.21), (.02, 2.86)], -.066, .014, 39); flat([(-.09, 2.13), (-.07, 2.13), (-.05, 2.92), (-.07, 2.92)], -.066, .024, 22)
    g = q.moved(.62, -.066, 2.92).pitched(90); g.lathe([(0, .15), (.014, .15)], 21, 28); [flat([(.62+.19*cos(a-.05), 2.92+.19*sin(a-.05)), (.62+.26*cos(a), 2.92+.26*sin(a)), (.62+.19*cos(a+.05), 2.92+.19*sin(a+.05))], -.066, .01, 19) for a in [tau*i/14 for i in range(14)]]
    q.box(0, -.16, 3.33, 1.96, .2, .04, 20, cut=.01); q.box(0, -.2, 3.3, 1.5, .04, .02, 28); q.box(0, -.12, 1.1, 1.94, .16, .05, 54, cut=.012)


def meters(q):
    """The meters of the houses above: rows of round dials, breakers and a tangle of tidy cables."""
    rng = Random(31); frame(q, 2, 9); q.box(0, -.1, 2.3, 1.84, .14, 2.06, 9, cut=.02)
    for i in range(5):
        for j in range(3):
            x, z = -.7+.35*i, 3.06-.36*j; q.box(x, -.19, z, .29, .06, .31, 5 if (i+j) % 3 else 17, cut=.02); g = q.moved(x, -.22, z+.03).pitched(90); g.lathe([(0, .1), (.05, .1), (.065, .085)], 7, 18); g.drum(0, 0, .067, .08, .08, .004, 38, 16); a = rng.uniform(.4, 2.7); g.beam((0, 0, .072), (.06*cos(a), .06*sin(a), .072), .008, 18, n=4); q.box(x, -.222, z-.105, .14, .008, .035, 0)
    for i in range(12): x = -.8+.145*i; q.box(x, -.185, 1.95, .1, .05, .2, 0, cut=.008); q.box(x, -.22, 1.95+(.03 if i % 5 else -.03), .04, .04, .06, 18 if i % 5 == 0 else 5); q.box(x, -.212, 2.035, .025, .006, .014, 45 if i % 5 else 29)
    for i in range(11): x = -.75+.15*i; q.cable([(x, -.17, 1.84), (x, -.2, 1.7), (x*.55, -.2, 1.5), (x*.42, -.16, 1.3), (x*.42, -.16, 1.1)], .03, (0, 18, 4, 19, 0, 11)[i % 6], 6, False)
    q.box(0, -.2, 1.3, .84, .1, .06, 6); q.box(.72, -.15, 1.4, .34, .16, .42, 19, cut=.02); q.box(.72, -.236, 1.45, .16, .008, .14, 0); q.loft([[(.72+a, y, 1.45+b) for a, b in ((-.02, -.055), (.03, .0), (.0, .005), (.02, .055), (-.03, .0), (.0, -.005))] for y in (-.24, -.246)], 19)


def boiler(q):
    """A standing boiler that warms the street's water from the works' waste heat, with its pump and manifold."""
    frame(q, 50, 6); [q.box(-.86+.215*i, -.045, 2.22, .2, .012, 2.2, 49) for i in range(9)]; g = q.moved(-.48, -.25, 0)
    g.lathe([(1.16, .1), (1.2, .19), (1.28, .215), (2.86, .215), (2.96, .19), (3.03, .1), (3.06, .03)], 20, 26); [g.lathe([(z, .222), (z+.05, .222)], 21, 26, False) for z in (1.42, 2.0, 2.7)]
    d = g.moved(0, -.2, 2.38).pitched(90); d.lathe([(0, .1), (.04, .1), (.05, .085)], 7, 20); d.drum(0, 0, .052, .08, .08, .004, 38, 18); d.beam((0, 0, .058), (-.045, .04, .058), .009, 18, n=4); g.box(0, -.215, 1.72, .17, .03, .2, 1, cut=.02); g.box(0, -.235, 1.72, .11, .012, .11, 47); [g.box(.0, -.22, 1.52+.03*i, .13, .02, .012, 0) for i in range(3)]
    for k, (x, c) in enumerate(((.02, 21), (.2, 21), (.38, 4), (.56, 4), (.74, 18))): q.cable([(x, -.2, 1.12), (x, -.2, 3.2-.07*k)], .05, c, 8); q.cable([(x, -.2, 3.2-.07*k), (x-.03, -.2, 3.24-.07*k), (-.2+.02*k, -.2, 3.24-.07*k)], .04, c, 8) if k < 2 else None; v = q.moved(x, -.22, 1.75+.22*(k % 3)).pitched(90); v.lathe([(-.03, .045), (.03, .03), (.05, .018)], 6, 10); v.ring(0, 0, .06, .075, .075, .015, .016, (18, 19, 4)[k % 3], 16); v.beam((-.065, 0, .06), (.065, 0, .06), .012, (18, 19, 4)[k % 3], n=4); q.box(x, -.12, 2.9-.04*k, .09, .12, .04, 6)
    q.cable([(-.27, -.25, 1.6), (-.1, -.25, 1.6), (-.02, -.2, 1.5)], .06, 21, 8); q.moved(.38, -.24, 1.32).beam((-.42, 0, 0), (.42, 0, 0), .13, 6, n=14); q.moved(.38, -.24, 1.32).beam((-.2, 0, 0), (.2, 0, 0), .19, 4, n=16); q.box(.38, -.24, 1.17, .3, .2, .06, 1)
    q.box(.6, -.09, 2.62, .5, .06, .36, 3, cut=.02); q.box(.6, -.125, 2.68, .3, .01, .1, 27); [q.box(.46+.09*i, -.125, 2.53, .045, .014, .045, (45, 29, 18, 5)[i]) for i in range(4)]


def cat(q): window(q, True)


DRAW = dict(cat=cat, meters=meters, boiler=boiler, garden=garden, lockers=lockers, window=window, notice=notice, tools=tools, tanks=tanks, picture=picture)
KINDS = tuple(DRAW); COMMON = KINDS[1:]; MACHINES = ("tanks", "meters", "boiler")
def build(q, kind): DRAW[kind](q)
