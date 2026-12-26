"""Six centres for the city's 135 squares, which all had the same ring monument on the same steps.

Each fits the old footprint (7.6 m round its middle, ground at 0, a skirt down to -1.6 for slopes) and keeps its outer steps low.
Three carry one of the eight existing artworks (SOCKET says where), three have a middle of their own; the grove takes a linden.
"""
from __future__ import annotations

import math
from math import cos, pi, sin, sqrt, tau
from random import Random

from ...nightlane.metal import AMBER

HOST = "st2_civic_plaza_monument_16m"
PREFIX = "ub49_plaza_"
ARTS = tuple("ub49_square_"+k for k in ("orrery", "gliders", "chimes", "tideclock", "flywheel", "lanterns", "hanginggarden", "fountain"))
TREE = "meridian_next_linden"
SOCKET = {"round": (0., 0., .5), "basin": (-3.3, 0., .6), "steps": (0., -.6, .18)}      # where the artwork stands
KINDS = ("round", "basin", "steps", "grove", "stand", "bell")
FOOT, REACH = -1.6, 7.6


def circle(r, z, n=56): return [(r*cos(tau*i/n), r*sin(tau*i/n), z) for i in range(n)]
def block(r, z, n=56, p=2.8):
    """A square with soft corners."""
    o = []
    for i in range(n): c, s = cos(tau*(i+.5)/n), sin(tau*(i+.5)/n); k = (abs(c)**p+abs(s)**p)**(-1/p); o.append((r*c*k, r*s*k, z))
    return o
def lens(long, wide, z, n=26):
    """A boat's plan, pointed at both ends."""
    up = [(-long/2*cos(pi*i/n), -wide/2*sin(pi*i/n)**1.25, z) for i in range(n)]; return up+[(-x, -y, z) for x, y, _ in up]


def terrace(q, plan, sizes, mat=54, edge=50):
    """Steps, from outside in: (size, top). Each has a worn edge and a dark line before the next."""
    low = FOOT
    for i, (r, top) in enumerate(sizes):
        a = (lambda v, z: plan(*v, z)) if isinstance(r, tuple) else plan; less = (lambda d: (r[0]-2*d, r[1]-2*d)) if isinstance(r, tuple) else (lambda d: r-d)
        q.loft([a(r, low), a(r, top-.03), a(less(.03), top)], mat, False, False); q.face(a(less(.03), top), mat)
        q.loft([a(less(.12), top+.004), a(less(.19), top+.004)], edge, False, False); q.loft([a(less(.02), low), a(less(.02), top)], -1, True, True); low = top-.02


def arc(q, r0, r1, z0, z1, a0, a1, mat, n=10, solid=False, c=(0., 0.)):
    """A piece of a ring; angles in turns."""
    s = []
    for i in range(n+1): a = tau*(a0+(a1-a0)*i/n); C, S = cos(a), sin(a); s.append([(c[0]+r*C, c[1]+r*S, z) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    q.loft([p[::-1] for p in s], mat, solid)


def bush(q, x, y, z, r, seed):
    """A leafy plant for eye level: long leaves in three tiers, some with blossoms or seed heads on stalks."""
    rng = Random(seed*7919); kind = seed % 4; r *= .95; n = (15, 11, 7)
    for tier in range(3):
        for i in range(n[tier]):
            a = tau*(i+rng.uniform(-.3, .3))/n[tier]; reach = r*(1.05, .78, .42)[tier]*rng.uniform(.8, 1.15); rise = r*(.42, .95, 1.4)[tier]*rng.uniform(.8, 1.15); w = r*(.17, .11, .2, .08)[kind]*rng.uniform(.8, 1.2)
            c, s = cos(a), sin(a); b = (x+.1*r*c, y+.1*r*s, z); m = (x+.6*reach*c, y+.6*reach*s, z+rise); t = (x+1.12*reach*c, y+1.12*reach*s, z+rise*(.72, .86, 1.12)[tier]); u, v = (m[0]-w*s, m[1]+w*c, m[2]+.25*w), (m[0]+w*s, m[1]-w*c, m[2]+.25*w); mat = (36, 37, 36, 24)[(kind+(i % 5 == 0)) % 4]
            for f in ((b, v, m), (b, m, u), (v, t, m), (m, t, u)): q.face(f, mat); q.face(f[::-1], mat)
    if kind != 1:
        for i in range(5):
            a = rng.uniform(0, tau); d = r*rng.uniform(.15, .7); p = (x+d*cos(a), y+d*sin(a), z+r*rng.uniform(1.35, 1.8)); q.beam((x+.4*d*cos(a), y+.4*d*sin(a), z+.3*r), p, .011, 36, n=3); g = q.moved(*p); g.lathe([(-.03, .008), (0, .035), (.03, .042), (.06, .012)] if kind else [(-.08, .012), (0, .022), (.1, .006)], (38, 39, 19, 5)[kind], 7)


def bench(q, r0, r1, z, a0, a1, back=0, n=10, mat=23, foot=54, c=(0., 0.)):
    """A curved seat of slats on stone feet, 0.46 m high, with a rail on one side if wanted."""
    w = (r1-r0)/4
    for i in range(4): arc(q, r0+w*i+.012, r0+w*(i+1)-.012, z+.4, z+.45, a0, a1, mat, n, c=c)
    arc(q, r0+.05, r1-.05, z+.35, z+.395, a0+.001, a1-.001, 20, n, c=c); m = max(2, round((a1-a0)*tau*r0/1.4)+1)
    for i in range(m): a = a0+(a1-a0)*(.06+.88*i/(m-1)); arc(q, r0+.1, r1-.1, z, z+.36, a-.12/tau/r0, a+.12/tau/r0, foot, 1, c=c)
    arc(q, r0, r1, z, z+.45, a0, a1, -1, max(3, n//2), True, c=c)
    if back:
        r = r1-.06 if back > 0 else r0+.06; arc(q, r+.1*back-.022, r+.1*back+.022, z+.72, z+.84, a0, a1, mat, n, c=c)
        for i in range(m): a = tau*(a0+(a1-a0)*(.06+.88*i/(m-1))); q.beam((c[0]+r*cos(a), c[1]+r*sin(a), z+.36), (c[0]+(r+.1*back)*cos(a), c[1]+(r+.1*back)*sin(a), z+.8), .045, 20, n=6)


def bed(q, r0, r1, z, a0, a1, seed, high=.42, coat=54, n=6, tall=.55, c=(0., 0.)):
    """A planting bed: a stone frame, earth and shrubs of two sizes."""
    rng = Random(seed); d = .09/tau/r0; arc(q, r0, r0+.09, z, z+high, a0, a1, coat, n, c=c); arc(q, r1-.09, r1, z, z+high, a0, a1, coat, n, c=c)
    for a in (a0, a1-d): arc(q, r0+.09, r1-.09, z, z+high, a, a+d, coat, 1, c=c)
    arc(q, r0+.08, r1-.08, z+.05, z+high-.07, a0+d*.9, a1-d*.9, 35, n, c=c); arc(q, r0, r1, z, z+high, a0, a1, -1, 3, True, c=c)
    m = max(2, round((a1-a0)*tau*(r0+r1)/2/.55))
    for i in range(m): a = tau*(a0+(a1-a0)*(i+.5)/m); r = (r0+r1)/2+rng.uniform(-.1, .1); bush(q, c[0]+r*cos(a), c[1]+r*sin(a), z+high-.08, rng.uniform(.55, 1.)*tall, seed*31+i)


def lamp(q, x, y, z, high=.92, real=False):
    """A low lamp with a lit neck."""
    g = q.moved(x, y, z); g.lathe([(0, .11), (.04, .11), (.07, .07), (high-.2, .055), (high-.18, .075)], 20, 12); g.drum(0, 0, high-.12, .06, .06, .12, 28, 12); g.lathe([(high-.06, .08), (high-.03, .11), (high, .05)], 20, 12); q.drum(x, y, z+high/2, .1, .1, high, -1, 6, True)
    if real: q.fixture("lamp", (x, y, z+high+.08), (0., 0., -1.), (.3, .3), 700, 5., AMBER)


def round_(q):
    """Two round steps, four curved benches facing in, four beds between them, the artwork in the middle."""
    terrace(q, circle, [(7.4, .17), (6.75, .34), (6.1, .5)]); z = .5
    q.loft([circle(5.75, z+.004), circle(2.35, z+.004)], 15, False, False); q.loft([circle(2.35, z+.006), circle(2.2, z+.006)], 20, False, False)
    for i in range(24): a = tau*i/24; c, s = cos(a), sin(a); q.face([(r*c-t*s, r*s+t*c, z+.008) for r, t in ((2.4, -.012), (5.7, -.012), (5.7, .012), (2.4, .012))], 50)
    for i in range(4): a = i/4; bench(q, 4.1, 4.62, z, a+.045, a+.205, 1, 12); bed(q, 4.15, 5.45, z, a-.034, a+.034, 11+i, tall=.62); b = tau*(a+.0405); lamp(q, 4.7*cos(b), 4.7*sin(b), z, real=i % 2 == 0)


def basin(q):
    """A long pool in the shape of a boat, with the artwork on its island, slabs to cross and seats on the rim."""
    terrace(q, lens, [((14.9, 11.4), .17)]); z = .17
    q.loft([lens(13.6, 9.2, z-.02), lens(13.6, 9.2, .58), lens(13.5, 9.1, .6), lens(12.7, 8.2, .6), lens(12.65, 8.15, .2)], 54, False, False); q.face(lens(12.7, 8.2, .47), 50)
    q.loft([lens(12.62, 8.1, .5), lens(12.5, 7.95, .5)], 17, False, False); q.loft([lens(13.6, 9.2, z), lens(13.6, 9.2, .6)], -1, True, True)
    x, y, h = SOCKET["basin"]; q.drum(x, y, (.3+h)/2, 2.05, 2.05, h-.3, 54, 40); q.ring(x, y, .5, 2.09, 2.09, .05, .05, 20, 40); q.ring(x, y, h, 1.98, 1.98, .06, .012, 20, 40)
    for i in range(5): v = -3.05+1.525*i; q.box(2.15+.12*(-1)**i, v, .55, 1.02, 1.3, .12, 15, cut=.04); q.box(2.15+.12*(-1)**i, v, .38, .5, .6, .3, 50)
    for s in (-1, 1):
        for k in range(9):                              # teak on the rim, where it is almost straight
            u = -2.2+.55*k+.02; f = lambda x: s*(4.1*sin(math.acos(max(-1, min(1, x/6.35))))**1.25+.27); a = math.atan2(f(u+.53)-f(u), .53); g = q.moved(u+.265, (f(u)+f(u+.53))/2, 0, math.degrees(a)); [g.box(0, -.18+.12*j, .635, .53, .1, .045, 23, cut=.008) for j in range(4)]
        for i in range(7): rng = Random(70+i+s); g = (s*(5.62+.075*i), rng.uniform(-.34, .34), .46); [q.beam(g, (g[0]+rng.uniform(-.25, .25), g[1]+rng.uniform(-.25, .25), g[2]+rng.uniform(.6, 1.35)), .016, 36, n=4) for _ in range(9)]
    for i in range(5):                                  # a row of bronze spouts
        u = 3.45+.42*i; q.cable([(u, 2.35-.3*i, .4), (u, 2.35-.3*i, .95), (u-.03, 2.27-.3*i, 1.06), (u-.05, 2.14-.3*i, 1.05)], .05, 20, 8); q.cable([(u-.05, 2.12-.3*i, 1.04), (u-.09, 1.95-.3*i, .9), (u-.13, 1.8-.3*i, .48)], .03, 26, 6)
    for x, y in ((-6.1, -2.6), (6.1, 2.6), (-.4, 5.0), (-.4, -5.0)): lamp(q, x, y, z, real=abs(x) < 1)


def steps(q):
    """Three rows to sit on, in two thirds of a ring round a sunken floor, planted along the back."""
    terrace(q, circle, [(7.45, .18)]); z = .18; q.loft([circle(3.6, z+.004), circle(2.25, z+.004)], 15, False, False); q.loft([circle(2.25, z+.006), circle(2.12, z+.006)], 20, False, False)
    c = SOCKET["steps"][:2]; rows = ((3.85, 4.65, .42), (4.65, 5.45, .84), (5.45, 6.25, 1.26)); gaps = ((-.055, .125), (.155, .345), (.375, .555))
    for a0, a1 in gaps:
        for r0, r1, h in rows: arc(q, r0, r1+.02, z-.05, z+h, a0, a1, 54, 14); arc(q, r0-.02, r0+.05, z+h-.07, z+h+.012, a0, a1, 20, 14); arc(q, r0, r1, z-.05, z+h, a0, a1, -1, 7, True)
    rng = Random(5)
    for r0, r1, h in rows:                              # teak where people sit, cushions left on some
        for a0, a1 in gaps:
            for j in range(3): arc(q, r0+.08+.13*j, r0+.19+.13*j, z+h, z+h+.04, a0+.008, a1-.008, 23, 12)
            for _ in range(2): a = rng.uniform(a0+.02, a1-.02)*tau; g = q.moved((r0+.27)*cos(a), (r0+.27)*sin(a), z+h+.04, math.degrees(a)); g.taper(0, 0, 0, .42, .42, .08, ((0, .02), (.04, 0), (.09, .03)), rng.choice((39, 40, 24, 41)))
    for a in (.14, .36):                                # the two stairs between them
        for i in range(6): arc(q, 3.85+.4*i, 6.28, z-.05, z+.21*(i+1), a-.0148, a+.0148, 50 if i % 2 else 54, 3)
        for i in range(3): arc(q, 3.85+.8*i, 6.25, z-.05, z+.42*(i+1), a-.0148, a+.0148, -1, 2, True)
        b = a*tau; q.cable([(3.75*cos(b), 3.75*sin(b), z), (3.75*cos(b), 3.75*sin(b), z+.95), (6.1*cos(b), 6.1*sin(b), z+2.15), (6.1*cos(b), 6.1*sin(b), z+1.2)], .045, 20, 8)
    for i, (a0, a1) in enumerate(gaps):                 # beds along the top; their back has a seat, slats and stone piers towards the street
        bed(q, 6.28, 6.82, z, a0, a1, 40+i, 1.55, n=14, tall=.5); arc(q, 6.8, 6.9, z+1.46, z+1.56, a0, a1, 54, 14); arc(q, 6.8, 6.87, z, z+.12, a0, a1, 50, 14); n = max(3, round((a1-a0)*tau*6.85/1.25))
        for j in range(n+1): a = a0+(a1-a0)*j/n; e = .07/tau/6.85; arc(q, 6.8, 6.92, z, z+1.5, max(a0, a-e), min(a1, a+e), 54, 1)
        for j in range(n):
            u, v = a0+(a1-a0)*j/n+.0032, a0+(a1-a0)*(j+1)/n-.0032
            if (i+j) % 3 == 2: arc(q, 6.8, 6.86, z+.62, z+1.38, u, v, 24, 3); [arc(q, 6.84, 6.88, z+.7+.15*k, z+.73+.15*k, u+.002, v-.002, 21, 3) for k in range(5)]
            else: [arc(q, 6.81, 6.86, z+.6+.115*k, z+.69+.115*k, u, v, 23, 3) for k in range(7)]
        bench(q, 6.9, 7.38, z, a0+.012, a1-.012, 0, 12)
    for a in (-.1, .6): lamp(q, 5.4*cos(tau*a), 5.4*sin(tau*a), z, real=True)


def grove(q):
    """A linden with a round seat about it, lanterns on wires between four masts, two tables with a game left on them."""
    terrace(q, block, [(7.3, .17), (6.55, .34)]); z = .34; q.loft([block(6.2, z+.004), block(5.9, z+.004)], 50, False, False); q.loft([block(5.9, z+.004), circle(3.4, z+.004)], 32, False, False)
    q.ring(0, 0, z+.2, 1.95, 1.95, .07, .5, 20, 44); q.drum(0, 0, z+.16, 1.9, 1.9, .5, 35, 36); [bush(q, 1.45*cos(2.1*i), 1.45*sin(2.1*i), z+.38, .3+.06*(i % 3), 90+i) for i in range(6)]
    [bench(q, 2.12, 2.72, z, i/3+.012, (i+1)/3-.012, -1, 14, foot=50) for i in range(3)]
    tops = []
    for i in range(4):
        a = tau*(i+.5)/4; x, y = 6.7*cos(a), 6.7*sin(a); t = (1.045*x, 1.045*y, z+4.55); tops.append(t); q.beam((x, y, z), t, .1, 20, n=10); q.drum(x, y, z+.06, .2, .2, .12, 50, 14); g = q.moved(*t); g.lathe([(-.05, .06), (.0, .085), (.06, .06), (.1, .02)], 21, 12); q.drum(x, y, z+1.3, .09, .09, 2.6, -1, 6, True)
    for i in range(4):
        a, b = tops[i], tops[(i+1) % 4]; f = lambda t: (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]-.05-3.2*t*(1-t)); q.cable([f(j/14) for j in range(15)], .018, 0, 5)
        for j in range(1, 7): p = f(j/7); g = q.moved(p[0], p[1], p[2]-.34); g.lathe([(0, .05), (.03, .12), (.13, .155), (.23, .12), (.26, .05)], (28, 28, 47)[(i+j) % 3], 12); g.lathe([(.26, .055), (.3, .02), (.34, .008)], 20, 8); g.drum(0, 0, -.01, .055, .055, .02, 20, 10)
    for s in (-1, 1):
        x, y = s*4.6, -s*2.1; g = q.moved(x, y, z, 17*s); g.lathe([(0, .3), (.05, .28), (.09, .09), (.66, .08), (.7, .2)], 50, 14); g.box(0, 0, .73, .92, .92, .06, 54, cut=.06); q.box(x, y, z+.37, .9, .9, .76, -1, True)
        for i in range(8):
            for j in range(8):
                if (i+j) % 2: g.box(-.28+.08*i, -.28+.08*j, .762, .08, .08, .006, 22)
        rng = Random(s+7); [g.moved(-.28+.08*rng.randrange(8), -.28+.08*rng.randrange(8), .765).lathe([(0, .026), (.02, .024), (.05, .012), (.075, .018), (.09, .005)], (5, 20)[k % 2], 9) for k in range(11)]
        for a in (0, .25, .5, .75): c = g.moved(.8*cos(tau*a), .8*sin(tau*a), 0); c.lathe([(0, .15), (.03, .15), (.06, .05), (.38, .05), (.41, .17)], 20, 14); c.lathe([(.41, .19), (.44, .2), (.47, .17)], 23, 16)
    q.fixture("lamp", (0., -5., z+3.6), (0., 0., -1.), (2.4, .3), 1700, 8., AMBER); q.fixture("lamp", (0., 5., z+3.6), (0., 0., -1.), (2.4, .3), 1700, 8., AMBER)


def stand(q):
    """A music stand: a low boarded stage under a membrane on six leaning masts."""
    terrace(q, circle, [(7.3, .17)]); z = .17; top = .68; q.loft([circle(5.3, z-.02), circle(5.3, top-.08), circle(5.36, top-.08), circle(5.36, top)], 50, False, False); q.face(circle(5.36, top), 22); q.drum(0, 0, (z+top)/2, 5.3, 5.3, top-z, -1, 20, True)
    for i in range(37):
        x = -5.2+10.4*(i+.5)/37; r = sqrt(5.28**2-x*x); q.box(x, 0, top+.006, .262, 2*r, .012, (23, 23, 35, 23, 22)[i*7 % 5])
    q.ring(0, 0, top-.04, 5.42, 5.42, .07, .09, 20, 56)
    for i in range(2): q.box(0, -5.5-.36*(1-i), (z+z+.17*(i+1))/2, 3.4, 1.1-.36*i+.36, .17*(i+1), 54, cut=.03); q.solid(0, -5.5-.36*(1-i), (z+z+.17*(i+1))/2, 3.4, 1.1-.36*i+.36, .17*(i+1))
    masts = [tau*(i+.5)/6 for i in range(6)]
    for a in masts: c, s = cos(a), sin(a); q.cable([(4.75*c, 4.75*s, top), (4.95*c, 4.95*s, top+1.3), (5.3*c, 5.3*s, top+2.5), (5.85*c, 5.85*s, top+3.35)], .13, 20, 10); q.drum(4.75*c, 4.75*s, top+.05, .2, .2, .1, 50, 14); q.drum(4.85*c, 4.85*s, top+1.2, .1, .1, 2.4, -1, 6, True); q.cable([(5.85*c, 5.85*s, top+3.35), (7.05*c, 7.05*s, z+.05)], .02, 7, 5); q.box(7.05*c, 7.05*s, z+.05, .2, .2, .12, 7)
    n = 72; R = [.55, .8, 1.5, 2.6, 3.9, 5.1, 5.95]; H = [5.75, 5.35, 4.75, 4.3, 4.05, 3.95, 3.98]
    def ring_(k, d=0.):
        o = []
        for i in range(n):
            a = tau*i/n; w = .5-.5*cos(6*(a-masts[0])); t = R[k]/5.95; r = R[k]*(1-.13*w*t**3); o.append((r*cos(a), r*sin(a), top+H[k]-1.1+.0-.33*w*t*t-d+.42*(1-t)))
        return o
    for i in range(n):                                  # cloth in twelve lanes of two colours
        m = 38 if (i//6) % 2 else 16; j = (i+1) % n
        for k in range(len(R)-1): a, b = ring_(k), ring_(k+1); q.face([a[i], b[i], b[j], a[j]], m); a, b = ring_(k, .025), ring_(k+1, .025); q.face([a[j], b[j], b[i], a[i]], m)
    e = ring_(len(R)-1, .012); q.cable(e+[e[0]], .045, 20, 6, False); c = ring_(0, .01); q.cable(c+[c[0]], .07, 20, 8, False)
    for i in range(6): a = masts[i]; q.beam((.5*cos(a), .5*sin(a), top+5.05), (0, 0, top+5.75), .04, 20, n=6)
    g = q.moved(0, 0, top+5.7); g.lathe([(0, .05), (.1, .09), (.3, .03), (1.0, .012)], 21, 10); [g.moved(0, 0, .5, 25).box(.24, 0, 0, .46, .012, .2, 18) for _ in (0,)]
    g = q.moved(0, 0, top+3.2); g.lathe([(0, .5), (.04, .52), (.12, .4), (.26, .12), (.34, .05)], 20, 24); g.drum(0, 0, -.01, .46, .46, .02, 28, 24); g.cable([(0, 0, .3), (0, 0, 1.85)], .025, 0, 5); q.fixture("lamp", (0., 0., top+3.1), (0., 0., -1.), (.8, .8), 3200, 9., AMBER)
    for a0, a1 in ((.09, .225), (.275, .41)): bench(q, 4.05, 4.55, top, a0, a1, 1, 12, foot=20)
    for a in [(.02+.46*i/10) for i in range(11)]: b = a*tau; q.beam((5.2*cos(b), 5.2*sin(b), top), (5.2*cos(b), 5.2*sin(b), top+.95), .03, 20, n=6)
    for h in (.35, .65, .95): arc(q, 5.18, 5.225, top+h-.02, top+h+.02, .02, .48, 23 if h > .9 else 7, 24)
    arc(q, 5.15, 5.25, top, top+1., .02, .48, -1, 10, True); rng = Random(3)
    for i in range(5): a = tau*(.62+.065*i); x, y = 2.5*cos(a+pi), 2.2*sin(a+pi)-.2; g = q.moved(x, y, top, math.degrees(a)); g.lathe([(0, .16), (.03, .16), (.06, .04), (.42, .04), (.45, .17), (.49, .16)], (23, 20)[i % 2], 14)
    for x, y in ((-1.5, -.6), (.2, -.9), (1.7, -.4)): g = q.moved(x, y, top); [g.beam((0, 0, .25), (.22*cos(tau*j/3), .22*sin(tau*j/3), .01), .018, 0, n=5) for j in range(3)]; g.beam((0, 0, .2), (0, 0, 1.1), .02, 0, n=6); h = g.moved(0, 0, 1.12).pitched(62); h.box(0, 0, 0, .46, .32, .012, 13); h.box(0, 0, .009, .36, .26, .004, 38)
    g = q.moved(2.5, 1.5, top, 30); g.taper(0, 0, 0, .7, .5, .06, ((0, .03), (.05, 0), (.95, 0), (1., .03)), 13); [g.moved(0, -.26, h).pitched(90).lathe([(0, r), (.02, r), (.03, r*.7)], 7, 18) for h, r in ((.32, .19), (.72, .11))]; q.box(2.5, 1.5, top+.5, .75, .6, 1., -1, True)
    for a in (.68, .82): lamp(q, 6.3*cos(a*tau), 6.3*sin(a*tau), z)


def bell(q):
    """The engine of the first lander, stood on its cradle as a shelter: one walks in under the bell and sits round its foot."""
    terrace(q, circle, [(7.4, .17), (6.6, .34)]); z = .34; q.loft([circle(6.2, z+.004), circle(3.35, z+.004)], 15, False, False); q.loft([circle(3.35, z+.006), circle(3.15, z+.006)], 20, False, False); q.loft([circle(3.15, z+.004), circle(1.75, z+.004)], 50, False, False)
    def r(t): return .52+2.38*(1-t)**.62*(1-.12*t) if t < 1 else .52
    lo, hi = z+2.45, z+6.1; T = [i/18 for i in range(19)]; P = [(lo+(hi-lo)*t, r(t)) for t in T]; tint = [7, 7, 21, 20, 20, 3, 3, 40, 3, 3, 9, 9, 9, 9, 9, 9, 9, 9]
    def turn(a, b, mat, d=0., inside=False):
        A, B = circle(a[1]-d, a[0], 64), circle(b[1]-d, b[0], 64); q.loft([B, A] if inside else [A, B], mat, False, False)
    for i in range(18): turn(P[i], P[i+1], tint[i]); turn(P[i], P[i+1], 6 if i % 3 else 20, .06, True)
    q.ring(0, 0, lo-.02, P[0][1]+.05, P[0][1]+.05, .14, .1, 7, 64)
    for t in (.1, .24, .42, .62, .82): q.ring(0, 0, lo+(hi-lo)*t, r(t)+.06, r(t)+.06, .08, .07, 6 if t < .5 else 20, 64)
    for i in range(48):                                 # the cooling channels
        a = tau*i/48; c, s = cos(a), sin(a); q.cable([((k+.018)*c, (k+.018)*s, h) for h, k in P[1::2]], .034, 7 if i % 6 else 20, 4, False)
    q.lathe([(hi-.05, .56), (hi+.1, .72), (hi+.5, .78), (hi+.75, .7), (hi+.85, .4), (hi+1.15, .34), (hi+1.2, .1)], 9, 32); [q.ring(0, 0, hi+h, .82, .82, .1, .06, 20, 32) for h in (.14, .46)]
    [q.beam((.76*cos(tau*i/12), .76*sin(tau*i/12), hi+.1), (.76*cos(tau*i/12), .76*sin(tau*i/12), hi+.5), .045, 7, n=6) for i in range(12)]
    for i in range(2):
        a = pi*i+.5; c, s = cos(a), sin(a); g = q.moved(1.15*c, 1.15*s, hi-.15); g.lathe([(-.55, .1), (-.5, .24), (.05, .27), (.1, .33), (.24, .33), (.3, .22), (.62, .19), (.68, .06)], (9, 3)[i], 20); q.cable([(1.15*c, 1.15*s, hi+.5), (1.1*c, 1.1*s, hi+.95), (.7*c, .7*s, hi+1.08), (.3*c, .3*s, hi+1.)], .17, 7, 12)
        q.cable([(1.15*c, 1.15*s, hi-.65), (1.5*c, 1.5*s, hi-1.3), (2.2*c, 2.2*s, lo+1.05), (2.62*c, 2.62*s, lo+.55), (2.78*c, 2.78*s, lo+.25)], .14, 20, 10)
    q.ring(0, 0, lo+.22, 2.99, 2.99, .17, .17, 20, 64)
    for i in range(3):                                  # the cradle
        a = tau*(i+.25)/3; c, s = cos(a), sin(a); foot = [(3.75*c-w*s, 3.75*s+w*c, z) for w in (-.95, .95)]; up = (2.98*c, 2.98*s, lo+.3)
        for f in foot: q.beam(f, (up[0], up[1], up[2]), .17, 3, n=8); q.box(f[0], f[1], z+.05, .46, .46, .12, 6, cut=.05); q.beam(f, (1.05*c, 1.05*s, hi-.4), .07, 3, n=8); q.drum(f[0]*.95, f[1]*.95, z+1.1, .14, .14, 2.2, -1, 6, True)
        q.beam(tuple(foot[0][j]*.72+up[j]*.28 for j in range(3)), tuple(foot[1][j]*.72+up[j]*.28 for j in range(3)), .09, 20, n=8); g = q.moved(*up); g.lathe([(-.16, .13), (-.1, .19), (.1, .19), (.16, .13)], 20, 16)
    q.lathe([(z, .62), (z+.12, .62), (z+.16, .5), (z+.62, .42), (z+.68, .46), (z+.72, .3)], 54, 32); q.drum(0, 0, z+.36, .5, .5, .72, -1, 10, True); g = q.moved(0, 0, z+.72); g.lathe([(0, .3), (.05, .32), (.1, .28)], 20, 28); g.drum(0, 0, .1, .25, .25, .02, 28, 28); q.fixture("lamp", (0., 0., z+.9), (0., 0., 1.), (.45, .45), 2600, 7., AMBER)
    for i in range(3): bench(q, 1.02, 1.55, z, i/3+.03, (i+1)/3-.03, 0, 12)
    for i in range(3): a = i/3+1/12+1/6; bed(q, 4.75, 5.75, z, a-.075, a+.075, 60+i, tall=.66, n=8); [lamp(q, 5.2*cos(tau*(a+d)), 5.2*sin(tau*(a+d)), z) for d in (-.085, .085)]


DRAW = dict(round=round_, basin=basin, steps=steps, grove=grove, stand=stand, bell=bell)
def build(q, kind): DRAW[kind](q)
