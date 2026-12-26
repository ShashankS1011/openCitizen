"""Islands for the middle of the wide avenues, which lie empty since nothing drives on them.

Each is 14 m long and 4.4 m wide, lies along X on the avenue's middle band, ground at 0, a skirt down to -0.7 for the grade.
The way past it on both sides stays the full carriageway. Kinds by quarter: garden and water for the well-kept ones, pergola and
games for the lived-in ones, works for the industrial ones. No letters, no light strips on the ground.
"""
from __future__ import annotations

import math
from math import cos, pi, sin, tau
from random import Random

from ...nightlane.metal import AMBER, cubic
from ..plazas import bush, lamp

PREFIX = "ub49_plaza_mid_"
KINDS = ("garden", "water", "arbour", "games", "works")
LONG, WIDE, FOOT = 14., 4.4, -.7
STONE, DARK, PAVE, BRONZE, TEAK, SOIL, STALK, WATER, GLOW = 54, 50, 15, 20, 23, 35, 36, 17, 28


def pill(l, w, z, n=14, x=0., y=0.):
    """A long plan with soft, slightly pointed ends."""
    r = w/2; e = l/2-r*1.25; o = []
    for s, a0 in ((1, -pi/2), (-1, pi/2)):
        for i in range(n+1): a = a0+pi*i/n; o.append((x+s*e+1.25*r*cos(a), y+r*sin(a), z))
    return o


def base(q, top=.15, floor=PAVE):
    """Kerb with a worn edge, a dark joint and a paved floor. One low step, so that nobody trips and nothing rolls in."""
    q.loft([pill(LONG, WIDE, FOOT), pill(LONG, WIDE, top-.03), pill(LONG-.06, WIDE-.06, top)], STONE, False, False); q.loft([pill(LONG-.06, WIDE-.06, top), pill(LONG-.62, WIDE-.62, top)], STONE, False, False)
    q.loft([pill(LONG-.62, WIDE-.62, top+.001), pill(LONG-.7, WIDE-.7, top+.001)], DARK, False, False); q.face(pill(LONG-.7, WIDE-.7, top), floor); q.loft([pill(LONG-.05, WIDE-.05, FOOT, 5), pill(LONG-.05, WIDE-.05, top, 5)], -1, True, True)
    for i in range(1, 9): x = -LONG/2+LONG*i/9; q.box(x, 0, top+.002, .014, WIDE-.76, .003, DARK)
    return top


def seat(q, x, y, z, l, yaw=0., back=False):
    """A slatted bench on cast feet, 0.46 m high; the last slat of the back leans."""
    g = q.moved(x, y, z, yaw)
    for j in range(4): g.box(0, -.21+.14*j, .435, l, .122, .045, TEAK, cut=.012)
    g.box(0, 0, .395, l-.12, .4, .035, BRONZE); n = max(2, round(l/1.3)+1)
    for i in range(n):
        u = -l/2+.22+(l-.44)*i/(n-1); g.box(u, 0, .19, .07, .44, .39, DARK, cut=.02); g.box(u, 0, .02, .1, .52, .04, DARK, cut=.01)
        if back: g.beam((u, .22, .4), (u, .34, .88), .045, BRONZE, n=6)
    if back:
        for h, d in ((.62, .275), (.8, .32)): g.box(0, d, h, l, .035, .12, TEAK, cut=.01)
    g.solid(0, 0, .23, l, .56, .46)


def leafage(q, x, y, z, r, seed, n=120, mats=(36, 36, 37)):
    """A loose ball of leaves: small folded blades, denser at the rim, hanging outwards."""
    rng = Random(seed)
    for i in range(n):
        a = i*2.39996+rng.uniform(-.3, .3); h = rng.uniform(-.75, 1.); k = r*(1-.35*h*h)*rng.uniform(.72, 1.08); c, s = cos(a), sin(a); p = (x+k*c, y+k*s, z+.72*r*h); l = r*rng.uniform(.26, .42); w = l*.3; d = -.3-.35*rng.random()
        t = (p[0]+l*c, p[1]+l*s, p[2]+l*d); m = (p[0]+.5*l*c, p[1]+.5*l*s, p[2]+.5*l*d+.12*l); u, v = (m[0]-w*s, m[1]+w*c, m[2]-.1*l), (m[0]+w*s, m[1]-w*c, m[2]-.1*l); mat = mats[i % len(mats)]
        for f in ((p, v, t), (p, t, u)): q.face(f, mat); q.face(f[::-1], mat)


def tree(q, x, y, z, h, seed, spread=1.25):
    """A small many-stemmed tree: three leaning stems that fork once, leaves in open clouds. Trunks are solid."""
    rng = Random(seed)
    for k in range(3):
        a = tau*k/3+rng.uniform(-.4, .4); c, s = cos(a), sin(a); lean = rng.uniform(.35, .6)*spread; top = h*rng.uniform(.72, .9)
        pts = cubic((x+.08*c, y+.08*s, z), (x+.1*c, y+.1*s, z+.35*top), (x+.55*lean*c-.12*s, y+.55*lean*s+.12*c, z+.62*top), (x+lean*c, y+lean*s, z+top), 9); q.cable(pts, lambda t: .13-.09*t, 35, 8); e = pts[-1]
        for j in range(3):
            b = a+(-1, .1, 1.1)[j]+rng.uniform(-.3, .3); f = pts[5+j]; t = (f[0]+.62*spread*cos(b), f[1]+.62*spread*sin(b), f[2]+rng.uniform(.45, .75)); q.cable([f, ((f[0]+t[0])/2, (f[1]+t[1])/2, (f[2]+t[2])/2+.09), t], lambda t: .045-.025*t, 35, 5)
            leafage(q, *t, rng.uniform(.5, .68)*spread*.8, seed*31+k*5+j, 90)
        leafage(q, *e, .62*spread*.85, seed*17+k, 110)
    q.solid(x, y, z+1.2, .34, .34, 2.4)


def frame(q, outline, z, high, seed, tall=.6, cap=None, gap=.52):
    """A planting bed from an outline function f(offset, height): stone wall with a rounded lip, earth and shrubs that touch each other."""
    q.loft([outline(0, z), outline(0, z+high-.05), outline(.02, z+high), outline(.13, z+high), outline(.13, z+high-.1)], STONE, False, False); q.face(outline(.12, z+high-.08), SOIL); q.loft([outline(0, z), outline(0, z+high)], -1, True, True)
    q.loft([outline(-.012, z+.02), outline(-.012, z+.07)], DARK, False, False)
    import shapely as sh
    p = sh.make_valid(sh.Polygon([(a, b) for a, b, _ in outline(.3, 0)])); x0, y0, x1, y1 = p.bounds; rng = Random(seed); i = 0; x = x0
    while x <= x1:
        y = y0+(i % 2)*gap/2
        while y <= y1:
            u, v = x+rng.uniform(-.13, .13), y+rng.uniform(-.13, .13)
            if p.contains(sh.Point(u, v)): bush(q, u, v, z+high-.1, tall*rng.uniform(.55, 1.05), seed*37+int(u*10)*3+int(v*10))
            y += gap
        x += gap*.9; i += 1


def garden(q):
    """A bed that winds down the island like a river, seats in its two bays, three small trees."""
    z = base(q); N = 40
    def outline(off, h):
        up, low = [], []
        for i in range(N+1):
            t = i/N; x = -5.75+11.5*t; e = max(0., 1-(2*t-1)**6)**.5; m = .42*sin(tau*1.02*t+.4); w = (.62+.32*cos(tau*2*t+.6)**2)*e; up.append((x*(1-off/5.75), m+max(.0, w-off), h)); low.append((x*(1-off/5.75), m-max(.0, w-off), h))
        return low[::1]+up[::-1]
    frame(q, outline, z, .5, 3, .74)
    for x, y, h, s in ((-3.7, .42, 4.3, 5), (.35, -.12, 5., 8), (4.1, -.05, 4., 12)): tree(q, x, y, z+.4, h, s)
    seat(q, -1.75, -1.42, z, 2.5, 180., True); seat(q, 2.35, 1.5, z, 2.5, 0., True)
    for x, y in ((-3.65, -1.5), (4.35, 1.5)): lamp(q, x, y, z, 1.0, True)


def water(q):
    """A long runnel with stepping slabs, reeds, and a file of bronze fins that rise and turn; a teak rim to sit on."""
    z = base(q); P = lambda l, w, h: pill(l, w, h, 14, 0, .28)
    q.loft([P(11.9, 2.3, z-.02), P(11.9, 2.3, z+.42), P(11.84, 2.24, z+.45), P(11.2, 1.66, z+.45), P(11.16, 1.62, z+.1)], STONE, False, False); q.face(P(11.2, 1.7, z+.29), DARK); q.face(P(11.2, 1.66, z+.33), 48); q.loft([P(11.9, 2.3, z), P(11.9, 2.3, z+.45)], -1, True, True)
    for i in range(3): x = 3.2+.95*i; q.box(x, .28+.1*(-1)**i, z+.39, .74, 1.86, .1, PAVE, cut=.03); q.box(x, .28, z+.2, .3, .6, .3, DARK)
    for i in range(7):
        x = -4.3+.92*i; h = .9+1.55*sin(pi*(i+.7)/7.6); g = q.moved(x, .3, z+.3, 58-17*i); r = [[(-.02+.05*t-.22*(1-t)*s_*(1-.55*t)+.12*sin(2.4*t), th, h*t) for s_, th in ((-1, .012), (1, .012), (1, -.012), (-1, -.012))] for t in [j/10 for j in range(11)]]
        g.loft(r, BRONZE, False, True); g.cable([(a[1][0], 0, a[1][2]) for a in r], .022, 21, 6); q.drum(x, .3, z+.34, .2, .2, .06, DARK, 16); q.solid(x, .3, z+.3+h/2, .3, .3, h)
        q.ring(x, .3, z+.335, .34, .34, .02, .006, 4, 22)
    rng = Random(9)
    for x, y in ((-5.0, .45), (-3.4, .82), (1.9, -.2), (2.05, .78), (5.35, .35)):
        for _ in range(26): a = rng.uniform(0, tau); d = .26*rng.random()**.5; h = rng.uniform(.55, 1.35); p = (x+d*cos(a), y+d*sin(a), z+.3); t = (p[0]+.16*h*cos(a), p[1]+.16*h*sin(a), p[2]+h); w = .012; m = 37 if rng.random() < .6 else 36; f = [(p[0]-w, p[1], p[2]), (p[0]+w, p[1], p[2]), t]; q.face(f, m); q.face(f[::-1], m)
    for k in range(3): q.box(-1.2, -.86+.1*k, z+.475, 5.6, .085, .04, TEAK, cut=.01)
    for x in (-4.6, 2.2): lamp(q, x, -1.55, z, 1.0, x < 0)


def arbour(q):
    """Seven leaning ribs carry slats and sun cloths over two benches and a long table; creepers climb at one end."""
    z = base(q); ends = []
    for i in range(7):
        x = -5.1+1.7*i; h = 2.95+.42*sin(pi*i/6); pts = cubic((x, 1.55, z), (x-.05, 1.95, z+1.7), (x+.05, 1.25, z+h+.35), (x, -1.75, z+h-.12), 16); ends.append(pts); q.cable(pts, lambda t: .15-.075*t, BRONZE, 10); q.drum(x, 1.55, z+.05, .19, .19, .1, DARK, 14); q.solid(x, 1.62, z+1.1, .18, .3, 2.2)
        q.cable([(x, .7, z+.02), (x, 1.25, z+.9), pts[5]], .05, BRONZE, 6)
    for k in (7, 9, 11, 13, 15): q.cable([p[k] for p in ends], .045, 1, 6)
    for i in range(6):
        a, b = ends[i], ends[i+1]
        if i in (1, 2, 4):
            mat = (24, 39, 24, 41, 40, 24)[i]
            for k in range(6, 15):
                for j in range(4):
                    f = lambda u, v: tuple(a[k+v][c]*(1-u)+b[k+v][c]*u+(-.17*4*u*(1-u) if c == 2 else 0) for c in range(3)); s = [f(j/4, 0), f((j+1)/4, 0), f((j+1)/4, 1), f(j/4, 1)]; q.face(s[::-1], mat); q.face([(p[0], p[1], p[2]-.012) for p in s], mat)
        else:
            for k in range(7, 16): p, r = a[k], b[k]; q.beam((p[0]-.05, p[1], p[2]+.05), (r[0]+.05, r[1], r[2]+.05), .05, TEAK, .1)
    q.box(-1.9, -.1, z+.74, 3.6, .72, .06, TEAK, cut=.02); q.box(-1.9, -.1, z+.69, 3.4, .5, .05, BRONZE)
    for x in (-3.3, -.5): q.box(x, -.1, z+.35, .1, .5, .7, DARK, cut=.03)
    q.solid(-1.9, -.1, z+.38, 3.6, .7, .76); seat(q, -1.9, .59, z, 3.4); seat(q, -1.9, -.79, z, 3.4); seat(q, 2.7, .75, z, 2.6, 0., True)
    rng = Random(4)                                     # what is left on the table
    for x, y, m in ((-2.9, -.2, 49), (-1.7, .05, 39), (-1.2, -.25, 49)): g = q.moved(x, y, z+.77); g.lathe([(0, .035), (.02, .04), (.09, .05), (.1, .044)], m, 14)
    q.moved(-2.2, -.12, z+.77).lathe([(0, .09), (.02, .1), (.07, .17), (.08, .16)], 22, 18); [q.moved(-2.2+.07*cos(2*i), -.12+.07*sin(2*i), z+.83).lathe([(0, .02), (.03, .04), (.07, .02)], (41, 39, 21)[i % 3], 9) for i in range(5)]
    O = lambda off, h: pill(2.3-2*off, 1.3-2*off, h, 8, 5.0, -.6); frame(q, O, z, .5, 21, .7)
    for i in range(3):                                  # creepers up the last ribs
        p = ends[6-i//2]; w = [(a[0]+.09*sin(3*j+i), a[1]-.05+.07*cos(3*j+i), a[2]) for j, a in enumerate(p[:12])]; q.cable(w, .022, 35, 4); [leafage(q, *w[j], .2, 60+11*i+j, 26) for j in range(1, 12)]
    for i in (1, 3, 5): p = ends[i][11]; q.cable([p, (p[0], p[1], p[2]-.5)], .01, 1, 4); g = q.moved(p[0], p[1], p[2]-.78); g.lathe([(0, .06), (.03, .13), (.15, .17), (.25, .12), (.28, .05)], GLOW, 14); g.lathe([(.28, .055), (.33, .02)], BRONZE, 10)
    q.fixture("lamp", (-1.7, -.2, z+2.4), (0., 0., -1.), (.5, .3), 900, 5.5, AMBER)


def games(q):
    """Three round tables with stools and a board on each, a lamp with five arms, a case of borrowed books, tubs with trees."""
    z = base(q, floor=32); rng = Random(12)
    for i, x in enumerate((-3.7, -.35, 3.0)):
        y = (.25, -.3, .3)[i]; g = q.moved(x, y, z, 17.*i); g.lathe([(0, .3), (.03, .3), (.06, .09), (.66, .07), (.7, .22)], DARK, 20); g.lathe([(.7, .5), (.71, .52), (.75, .52), (.76, .5)], STONE, 28); g.solid(0, 0, .38, .8, .8, .76)
        for a in range(8):
            for b in range(8): g.box(-.21+.06*a, -.21+.06*b, .763, .058, .058, .006, 22 if (a+b) % 2 else 38)
        for k in range(9): u, v = rng.randrange(8), rng.randrange(8); p = g.moved(-.21+.06*u, -.21+.06*v, .766); p.lathe([(0, .02), (.012, .02), (.03, .009), (.055+.02*(k % 2), .013), (.075+.02*(k % 2), .004)], BRONZE if k % 2 else 49, 10)
        for j in range(4):
            a = tau*(j+.5)/4; s = g.moved(.84*cos(a), .84*sin(a)); s.lathe([(0, .17), (.03, .17), (.07, .08), (.36, .09), (.4, .19)], DARK, 16); s.lathe([(.4, .2), (.43, .215), (.47, .2), (.475, .1)], (TEAK, 24, TEAK, 39)[(i+j) % 4], 18); s.solid(0, 0, .23, .34, .34, .46)
    m = q.moved(1.35, 1.35, z); m.lathe([(0, .2), (.1, .19), (.2, .085), (3.2, .05), (3.35, .02)], BRONZE, 14); m.solid(0, 0, 1.6, .2, .2, 3.2)
    for h, r_, t in ((2.5, .62, 9.), (2.92, .46, -12.), (3.28, .3, 16.)):
        g = m.moved(0, 0, h).pitched(t); g.ring(0, 0, 0, r_, r_, .045, .07, BRONZE, 40); g.ring(0, 0, -.03, r_-.012, r_-.012, .022, .05, GLOW, 40); [g.beam((0, 0, 0), ((r_-.03)*cos(tau*k/3), (r_-.03)*sin(tau*k/3), 0), .018, BRONZE, n=5) for k in range(3)]
    q.fixture("lamp", (1.35, .9, z+3.), (0., 0., -1.), (.5, .5), 1000, 6., AMBER)
    c = q.moved(-1.95, 1.42, z); c.box(0, 0, .95, 1.1, .4, 1.5, 22, cut=.05); c.box(0, -.18, .98, .98, .08, 1.3, DARK); c.box(0, .02, 1.74, 1.26, .56, .07, BRONZE, cut=.03); c.solid(0, 0, .9, 1.1, .42, 1.8); [c.box(s*.42, 0, .1, .09, .34, .2, DARK) for s in (-1, 1)]
    for r in range(3):
        x = -.45
        while x < .42: w = rng.uniform(.025, .06); h = rng.uniform(.22, .33); c.box(x+w/2, -.2, .42+.44*r+h/2, w*.92, .13, h, rng.choice((24, 39, 40, 41, 35, 38))); x += w
        c.box(0, -.18, .4+.44*r, 1., .16, .03, TEAK)
    for x, y, s in ((-5.6, 0., 31), (5.35, -.1, 34)): t = q.moved(x, y, z); t.lathe([(0, .5), (.04, .52), (.5, .66), (.56, .66), (.57, .58), (.48, .56)], STONE, 26); t.drum(0, 0, .46, .57, .57, .04, SOIL, 24); [bush(t, .33*cos(2.1*i), .33*sin(2.1*i), .47, .42, s+i) for i in range(5)]; tree(q, x, y, z+.46, 3.5, s, .95); t.solid(0, 0, .28, 1.1, 1.1, .56)
    seat(q, -5.0, -1.45, z, 1.6, 180.); seat(q, 4.4, 1.45, z, 1.8)


def works(q):
    """A repair stop: a roofed bench with a vice, a charging post, a rack of pipes, reels and bottles, crates under a cloth."""
    z = base(q, floor=51); a, b = -5.2, -.6
    for x in (a, (a+b)/2, b): q.beam((x, .95, z), (x, .8, z+2.6), .1, 1, n=8); q.drum(x, .95, z+.03, .16, .16, .06, 0, 12); q.beam((x, .8, z+2.55), (x, -1.15, z+2.95), .08, 1, n=6); q.beam((x, .87, z+1.75), (x, -.1, z+2.7), .05, 1, n=6); q.solid(x, .9, z+1.3, .16, .2, 2.6)
    n = 26
    for i in range(n):                                  # a folded sheet roof, two sheets newer than the rest
        x = a-.35+(b-a+.7)*i/n; w = (b-a+.7)/n; h = .035*(i % 2); mat = 11 if i in (7, 8, 9, 10, 18, 19) else 10; f = [(x, 1.05, z+2.56+h), (x, -1.3, z+3.04+h), (x+w, -1.3, z+3.04+.035*(1-i % 2)), (x+w, 1.05, z+2.56+.035*(1-i % 2))]; q.face(f, mat); q.face([(p[0], p[1], p[2]-.012) for p in f[::-1]], 0)
    q.box(-3.3, .35, z+.87, 3.3, .75, .07, TEAK, cut=.015); q.box(-3.3, .7, z+1.55, 3.3, .03, .8, 13); [q.box(x, .35, z+.42, .08, .62, .84, 1) for x in (-4.85, -3.3, -1.75)]; [q.beam((a, .86, z+h), (b, .86, z+h), .05, 1, n=6) for h in (1.2, 1.9)]; [q.box(x, .78, z+1.55, .05, .16, .78, 1) for x in (-4.7, -3.3, -1.9)]; q.box(-3.3, .38, z+.28, 3.1, .55, .04, 1); q.solid(-3.3, .35, z+.45, 3.3, .75, .9)
    rng = Random(3)
    for i in range(15): x = -4.75+.2*i+rng.uniform(-.03, .03); h = rng.uniform(.18, .42); q.box(x, .67, z+1.86-h/2, .045, .02, h, rng.choice((20, 7, 22))); q.box(x, .665, z+1.86-h, .03+.07*(i % 3 == 0), .025, .06, 7); q.drum(x, .675, z+1.88, .012, .012, .05, 7, 6)
    g = q.moved(-4.3, .12, z+.9, 8.); g.box(0, 0, .05, .16, .2, .1, 1, cut=.02); g.box(0, -.09, .16, .2, .06, .13, 1, cut=.015); g.box(0, .05, .16, .2, .08, .13, 1, cut=.015); g.beam((0, -.1, .14), (0, -.3, .14), .03, 7, n=8); g.beam((-.11, -.29, .14), (.11, -.29, .14), .016, 7, n=6)
    g = q.moved(-3.1, .3, z+.9, -20.); g.box(0, 0, .11, .46, .32, .2, 39, cut=.03); g.box(.02, -.02, .23, .3, .2, .05, 13, cut=.02); g.cable([(.2, .1, .1), (.5, .05, .04), (.6, .2, .02), (.9, .1, .02)], .018, 41, 6)
    for x in (-2.35, -2.1): q.moved(x, .4, z+.9).lathe([(0, .07), (.2, .07), (.23, .02), (.27, .02)], 41 if x < -2.2 else 11, 12)
    q.box(-3.3, -.35, z+2.72, 2.2, .12, .05, 28); q.fixture("lamp", (-3.3, -.35, z+2.65), (0., 0., -1.), (1.6, .2), 1100, 5., AMBER)
    for i, (x, y, r, m) in enumerate(((1.0, .75, .42, 41), (1.05, -.5, .34, 39), (1.95, .85, .36, 1))):         # cable reels lying and standing
        g = q.moved(x, y, z+r, 15.*i).elevation() if i < 2 else q.moved(x, y, z+.21)
        for s in (-.17, .17): g.drum(0, 0, s, r, r, .045, 35, 22); g.drum(0, 0, s*1.16, r*.3, r*.3, .03, 1, 12)
        [g.ring(0, 0, -.12+.048*k, r*.82, r*.82, r*.3, .046, m, 20) for k in range(6)]; q.solid(x, y, z+r*.9, .6, .5, r*1.8)
    for i in range(5): x = 2.75+.29*(i % 3); y = .55+.3*(i//3); g = q.moved(x, y, z); g.lathe([(0, .11), (.02, .125), (1.05, .125), (1.17, .05), (1.24, .04), (1.27, .06), (1.33, .05)], (40, 19, 40, 11, 19)[i], 16); g.ring(0, 0, .72, .132, .132, .012, .09, 38, 16)
    [q.cable([(2.55, .35, z+h), (3.55, .35, z+h), (3.6, .7, z+h), (3.55, 1.05, z+h), (2.55, 1.05, z+h), (2.5, .7, z+h), (2.55, .35, z+h)], .03, 1, 6) for h in (.4, .95)]; q.solid(3.05, .72, z+.65, 1.05, .75, 1.3)
    r = q.moved(4.4, -.75, z, 4.)                       # pipes on a rack
    for x in (-.95, .95): r.beam((x, -.35, 0), (x, -.35, 1.15), .07, 1, n=6); r.beam((x, .35, 0), (x, .35, 1.15), .07, 1, n=6); [r.beam((x, -.35, h), (x, .35, h), .05, 1, n=6) for h in (.25, .7)]
    for i in range(16): h = .31+.45*(i//8); k = i % 8; d = (.05, .035, .06, .045)[k % 4]; r.beam((-1.35+rng.uniform(-.12, .12), -.27+.077*k, h+d/2), (1.3+rng.uniform(-.1, .2), -.27+.077*k, h+d/2), d, (7, 20, 11, 21)[(k*3+i//8) % 4], n=9)
    r.solid(0, 0, .55, 2.5, .8, 1.1)
    c = q.moved(4.7, .85, z); c.box(0, 0, 0+.55, .34, .3, 1.1, 19, cut=.06); c.box(0, -.15, .86, .22, .03, .26, 13); c.box(0, -.168, .9, .15, .01, .1, 29); c.lathe([(1.1, .13), (1.14, .13), (1.2, .06)], BRONZE, 14); c.cable(cubic((.17, -.05, .8), (.6, -.3, .75), (.55, -.35, .02), (.15, -.5, .03), 14), .035, 1, 8); c.solid(0, 0, .6, .36, .32, 1.2)
    k = q.moved(-1.1, -1.25, z, 6.)                     # crates, one still open
    k.box(-.8, 0, .24, .8, .55, .48, 35, cut=.02); k.box(.1, .05, .2, .7, .5, .4, 11, cut=.03); k.box(-.72, .02, .62, .6, .42, .28, 40, cut=.03); [k.box(-.8, -.285, .1+.13*i, .82, .02, .03, 1) for i in range(3)]; k.solid(-.35, 0, .3, 1.7, .56, .6)
    s = [pill(1.1, .62, .4, 6, .1, .05), pill(1.14, .66, .3, 6, .1, .05), pill(1.24, .74, .02, 6, .12, .05)]; k.loft(s[::-1], 24, False, False); k.face(s[0], 24)
    seat(q, 2.0, -1.35, z, 1.7, 180.)
    for x in (-6.05, 6.05): [q.cable([(x, y-.5, z), (x, y-.5, z+.55), (x, y-.4, z+.65), (x, y+.4, z+.65), (x, y+.5, z+.55), (x, y+.5, z)], .07, 41, 8) for y in (0,)]; q.solid(x, 0, z+.33, .12, 1., .66)


def build(m, kind): dict(garden=garden, water=water, arbour=arbour, games=games, works=works)[kind](m)
