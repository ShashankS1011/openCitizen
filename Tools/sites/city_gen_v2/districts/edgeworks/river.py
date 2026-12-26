"""Where the two river streets end: a terrace with a kiosk under a tree, a lookout with tiers of seats, and the walls that carry the streets there
and die into the slope. Metres; terraces: +x is out over the land, -x the street; walls: x east, y north, from the terrace's middle and floor."""
from __future__ import annotations

import math
import random

from . import AMBERP, BRONZE, CHALK, CONCRETE, GRATE, GREEN, LANTERN, RECESS, RUST, SLATE, TEAL, TITAN, path
from .lived import cone, stool
from .yards import CANVAS, SOIL, WOOD, blade, head

N = 64
BED, SLAB = 0, 50
at = lambda k, r, z: (r*math.cos(k*math.tau/N), r*math.sin(k*math.tau/N), z)
full = lambda r, z, x=0., y=0., n=N: [(x+r*math.cos(k*math.tau/n), y+r*math.sin(k*math.tau/n), z) for k in range(n)]
R0 = 15.


def under(r, R=R0):
    """Height of the shell's underside at so many metres from the stem."""
    if r <= 4.45: return -9.5
    if r >= R: return -.5
    q = 1-(r-4.4)/(R-4.1); return -9.5+8.7*math.sqrt(max(0., 1-q*q))


def paving(m, R=R0):
    """The floor in the hand of somebody who lays stone: curved courses of slabs in bond, a few mended in another stone, two bands of small setts,
    a drain round the edge with four gullies, and a worn track of close-laid stone from the ramp inwards. Joints are the dark bed that shows between."""
    rn = random.Random(int(R*10)); Z = .031; f = lambda r, a, z=Z: (r*math.cos(a), r*math.sin(a), z)
    m.face(full(R-1.15, .022), BED); m.drum(0, 0, .027, .62, .62, .012, BRONZE, 28)
    def slab(r0, r1, a0, a1, mat, gap=.011):
        n = max(1, round((a1-a0)*r1/.95)); d0, d1 = gap/r0, gap/r1; t = [k/n for k in range(n+1)]
        for u, v in zip(t, t[1:]): m.face([f(r0+gap, a0+d0+(a1-a0-2*d0)*u), f(r1-gap, a0+d1+(a1-a0-2*d1)*u), f(r1-gap, a0+d1+(a1-a0-2*d1)*v), f(r0+gap, a0+d0+(a1-a0-2*d0)*v)], mat)
    bands = {4.55: 3, 9.05: 3}; r0 = .64; row = 0
    while r0 < R-2.35:
        k = next((b for b in bands if abs(r0-b) < .36 and bands[b]), None)
        if k:                                                                              # small setts, three rows deep
            for _ in range(bands[k]):
                n = round(math.tau*(r0+.08)/.3); row += 1
                for i in range(n): slab(r0, r0+.165, (i+.5*(row % 2))*math.tau/n, (i+1+.5*(row % 2))*math.tau/n, CONCRETE if rn.random() < .9 else SLAB, .008)
                r0 += .165
            bands[k] = 0; continue
        h = min((.62, .78, .7)[row % 3], R-2.3-r0); row += 1
        if h < .2: break
        n = max(6, round(math.tau*(r0+h/2)/(1.05 if row % 2 else 1.32))); off = rn.random()
        for i in range(n):
            a0, a1 = (i+off)*math.tau/n, (i+1+off)*math.tau/n; mid = ((a0+a1)/2+math.pi) % math.tau-math.pi; track = abs(abs(mid)-math.pi)*(r0+h/2) < 1.7 and r0 > 4.6; u = rn.random()
            if track:                                                                      # the way everybody walks: halved stones, now and then a new one
                c = (a0+a1)/2; slab(r0, r0+h/2, a0, c, SLAB if u < .965 else CONCRETE, .008); slab(r0, r0+h/2, c, a1, SLAB if u > .025 else CONCRETE, .008); slab(r0+h/2, r0+h, a0, a1, SLAB if u < .985 else CONCRETE, .008)
            elif u < .02: c = a0+(a1-a0)*rn.uniform(.35, .65); slab(r0, r0+h, a0, c, CONCRETE); slab(r0, r0+h, c, a1, SLAB)     # a mended place
            else: slab(r0, r0+h, a0, a1, SLAB if u < .982 else CONCRETE)
        r0 += h
    r1 = R-2.3; n = 180                                                                    # the drain: a grate between two edges of stone
    for i in range(n): a0, a1 = i*math.tau/n, (i+1)*math.tau/n; slab(r1, r1+.12, a0, a1, CONCRETE, .004); slab(r1+.12, r1+.3, a0, a1, GRATE, .004); slab(r1+.3, r1+.42, a0, a1, CONCRETE, .004)
    for i in range(5): a = math.pi/4+i*math.tau/5; q = f(r1+.21, a); m.drum(q[0], q[1], .034, .19, .19, .014, BRONZE, 18)
    r2 = r1+.42; n = 100
    for i in range(n): slab(r2, R-1.72, i*math.tau/n, (i+1)*math.tau/n, SLAB if rn.random() < .98 else CONCRETE)
    x0 = R+1.35                                                                            # the ramp: slabs across it and a grate at its head
    for i in range(7):
        x = R-.45+i*.62; z = lambda x: (.036-.25*(x-R+.6)/2. if x < R+1.4 else -.214-.4*(x-R-1.4)/2.8)
        for j in range(6): y0, y1 = -1.36+j*1.12+(.3 if i % 2 and j else 0), -1.36+(j+1)*1.12+(.3 if i % 2 and j < 5 else 0); m.face([(-x-.6, y0+.012, z(x+.6)), (-x-.012, y0+.012, z(x+.012)), (-x-.012, min(y1, 5.36)-.012, z(x+.012)), (-x-.6, min(y1, 5.36)-.012, z(x+.6))], (GRATE if i == 0 else CONCRETE if (i*5+j*3) % 23 == 7 else SLAB))


def shell(m, R=R0, gap=(23., 11.), deep=26., seat=15):
    """The round floor on its stem, with ribs, ramp, joints and parapet; `seat`: how far the long seat reaches to either side of the far end."""
    S = lambda t: 4.4+(R-4.1)*(1-math.sqrt(max(0., 1-t*t))); ts = [0, .25, .5, .7, .85, .95, 1.]
    m.loft([full(5.6, -deep), full(4.6, -13.), full(4.4, -9.5)]+[full(S(t), -9.5+8.7*t) for t in ts[1:]]+[full(R+.15, -.55)], CONCRETE, solid=True)
    for k in range(0, N, 4):
        a = (k+2)*math.tau/N; c, s_ = math.cos(a), math.sin(a); p = [(5.75, -deep), (4.85, -13.), (4.7, -9.5)]+[(min(R+.05, S(t)+.35*(1-.4*t)), -9.5+8.7*t-.25*t) for t in ts[1:]]
        for (r0, z0), (r1, z1) in zip(p, p[1:]): m.beam((r0*c, r0*s_, z0), (r1*c, r1*s_, z1), .42, CHALK, n=6)
    m.ring(0, 0, -9.5, 5.0, 5.0, .5, .5, BRONZE, segments=N)
    for k in range(0, N, 8): a = k*math.tau/N; m.box((R-1.6)*math.cos(a), (R-1.6)*math.sin(a), -1.45, .3, .3, .1, LANTERN)
    m.loft([full(R+.32, -.55), full(R+.32, -.2)], SLATE, solid=True); m.loft([full(R+.1, -.2), full(R+.1, .02)], CONCRETE, solid=True)
    for x0, x1, z0, z1 in ((R-.6, R+1.4, .03, -.22), (R+1.4, R+4.2, -.22, -.62)):
        m.loft([[(-x0, y, z0-.6), (-x1, y, z1-.6), (-x1, y, z1), (-x0, y, z0)] for y in (-1.4, 5.4)], CONCRETE, solid=True)
    m.ring(0, 0, .03, R-1.2, R-1.2, .55, .03, RUST, segments=N)
    paving(m, R)
    hi, lo = (math.pi-math.radians(g) for g in gap); ks = [k for k in range(-N//2, N//2) if -lo < (k+.5)*math.tau/N < hi]
    for a in ks:
        b = a+1
        for r0, r1, z0, z1, mt in ((R-.35, R-.05, .02, .48, CONCRETE), (R-.42, R+.02, .48, .55, SLATE), (R-.28, R-.12, 1.1, 1.17, BRONZE)):
            m.loft([[at(a, r0, z), at(a, r1, z), at(b, r1, z), at(b, r0, z)] for z in (z0, z1)], mt, solid=z0 < 1)
        p = at(a, R-.2, .5); m.beam(p, (p[0], p[1], 1.12), .06, SLATE)
        for j in range(1, 8): q = at(a+j/8, R-.2, .55); m.beam(q, (q[0], q[1], 1.1), .018, TITAN)
    c = [at(k+.5, R-.2, .8) for k in ks]
    for p, q in zip(c, c[1:]): m.beam(p, q, .02, TITAN)
    for k in (k for k in ks if abs(k+.5) < seat):
        for i in range(3): r = R-1.62+i*.2; m.loft([[at(k, r, z), at(k, r+.17, z), at(k+1, r+.17, z), at(k+1, r, z)] for z in (.44, .485)], WOOD)
        if k % 3 == 0: m.loft([[at(k-.06, R-1.59, z), at(k-.06, R-1.08, z), at(k+.06, R-1.08, z), at(k+.06, R-1.59, z)] for z in (.02, .44)], SLATE)
        if k % 2: q = at(k, R-1.5, .4); m.box(q[0], q[1], .40, .1, .1, .04, LANTERN)


def _leaf(c0, w, R=R0):
    return lambda u, o: ((R-3.9+o*.95*math.sin(math.pi*u)**.7), c0-w+2*w*u)


def leafbeds(m, middles, R=R0):
    """Beds in the shape of leaves, knee high; what grows in them is set by planting()."""
    k0 = 14
    for c0, w in middles:
        def P(z, q=1.):
            f = _leaf(c0, w*q, R); return [(e*math.cos(t), e*math.sin(t), z) for e, t in (f(u/k0, o*q) for o, us in ((1, range(k0+1)), (-1, range(k0-1, 0, -1))) for u in us)]
        m.loft([P(-.05), P(.4)], CONCRETE, solid=True); m.loft([P(.4, 1.02), P(.47, 1.02)], SLATE); m.face(P(.476, .88), SOIL)


BEDS = dict(riverhead=((-1.95, .42), (1.95, .42)), riverlook=((-2.12, .34), (2.12, .34)))
LOW = ('mg39_v_maiden', 'mg39_v_maiden', 'mg39_v_mallow', 'mg39_v_mallow', 'mg39_v_mat')


def planting(name):
    """The city's own plants for the beds of a part: (part, x, y, z, turn in degrees)."""
    r = random.Random(name); out = []; put = lambda p, x, y, z: out.append((p, round(x, 3), round(y, 3), round(z, 3), round(r.uniform(0, 360), 1)))
    def fill(n, spot, kinds, gap):
        done = []
        for _ in range(n*12):
            x, y, z = spot()
            if len(done) >= n: break
            if min((math.dist((x, y), d) for d in done), default=9) < gap: continue
            done.append((x, y)); put(r.choice(kinds), x, y, z)
    for c0, w in BEDS.get(name, ()):
        def spot(): f = _leaf(c0, w*.86); q, t = f(r.uniform(.08, .92), r.uniform(-.62, .62)); return q*math.cos(t), q*math.sin(t), .47
        fill(20, spot, LOW, .5)
    if name == 'riverlook':
        def spot(): t, q = math.pi+r.uniform(-.88, .88), 8.45+r.uniform(.42, .86); return 5.4+q*math.cos(t), q*math.sin(t), .42
        fill(34, spot, LOW+('mg39_v_broom',), .42)
    if name in STRIPS:
        S, trees = STRIPS[name]
        def spot():
            while True:
                i = r.randrange(len(S)-1); a, b = S[i], S[i+1]; t, w = r.random(), r.uniform(.1, .9); y0, y1 = a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t
                if r.random() < abs(y1-y0)/11: return a[0]+(b[0]-a[0])*t, y0+(y1-y0)*w, a[3]+(b[3]-a[3])*t
        fill(46, spot, ('mg39_v_quince', 'mg39_v_broom', 'mg39_v_broom'), 1.7); fill(190, spot, LOW+('mg39_v_clover', 'mg39_v_mat'), .75)
        for p, x, y, z in trees: put(p, x, y, z)
        SPOTS.clear(); PARTS[name](Still()); L = list(SPOTS)
        for x, y, z in L: put(r.choice(('mg39_v_maiden', 'mg39_v_clover', 'mg39_v_mat', 'mg39_v_broom', 'mg39_v_quince')), x+r.uniform(-.1, .1), y+r.uniform(-.1, .1), z)
    return out


def lamp(m, a, R=R0):
    x, y = (R-2.4)*math.cos(a), (R-2.4)*math.sin(a); m.drum(x, y, .12, .2, .2, .2, SLATE, 12, True); m.beam((x, y, .1), (x, y, 4.1), .11, SLATE, n=8, solid=True)
    path(m, [(x, y, 4.05), (x*.97, y*.97, 4.3), (x*.9, y*.9, 4.34)], .07, SLATE, n=6); m.box(x*.9, y*.9, 4.28, .34, .34, .04, LANTERN)


def treebed(m, X, Y, q=1.9):
    m.ring(X, Y, .25, q, q, .24, .5, CONCRETE, segments=28, solid=True); m.ring(X, Y, .52, q+.06, q+.06, .36, .06, SLATE, segments=28); m.drum(X, Y, .32, q-.22, q-.22, .2, SOIL, 24); r = random.Random(4)
    for k in range(26): a, p = r.uniform(0, 6.28), r.uniform(.6, q-.45); head(m, X+p*math.cos(a), Y+p*math.sin(a), .42, r.uniform(.18, .32), r)
    f = lambda e, t, z: (X+e*math.cos(t), Y+e*math.sin(t), z)
    for i in range(20):
        if i % 5 == 4: continue
        a, b = i*math.tau/20+.02, (i+1)*math.tau/20-.02; t = (a+b)/2
        for j in range(3): p = q+.1+j*.17; m.loft([[f(p, a, z), f(p+.14, a, z), f(p+.14, b, z), f(p, b, z)] for z in (.43, .47)], WOOD)
        m.beam(f(q+.12, t, .4), f(q+.56, t, .4), .06, SLATE); m.beam(f(q+.48, t, .02), f(q+.48, t, .4), .06, SLATE)


def kiosk(m, X, Y, turn):
    """A round tea kiosk: a counter one can walk round, a lens for a roof on six thin ribs, its lamps under the eave. `turn`: where the stools stand."""
    f = lambda r, a, z: (X+r*math.cos(a), Y+r*math.sin(a), z); n = 36; door = lambda a: abs((a-turn-math.pi+math.pi) % math.tau-math.pi) < .3
    for k in range(n):
        a, b = k*math.tau/n, (k+1)*math.tau/n
        if door((a+b)/2): continue
        m.loft([[f(1.34, a, z), f(1.5, a, z), f(1.5, b, z), f(1.34, b, z)] for z in (.02, 1.02)], TEAL, solid=True); m.loft([[f(1.2, a, z), f(1.78, a, z), f(1.78, b, z), f(1.2, b, z)] for z in (1.02, 1.08)], WOOD, solid=True)
        m.loft([[f(1.49, a, z), f(1.53, a, z), f(1.53, b, z), f(1.49, b, z)] for z in (.02, .16)], SLATE)
        if k % 2 == 0: m.beam(f(1.515, a, .2), f(1.515, a, .98), .035, BRONZE, n=5)
    roof = [(2.75, 2.62), (2.82, 2.68), (2.6, 2.86), (1.9, 3.16), (.95, 3.36), (.32, 3.42)]
    m.loft([full(r, z, X, Y, 40) for r, z in roof], CHALK, solid=True); m.loft([full(.9, 2.47, X, Y, 40), full(2.0, 2.52, X, Y, 40), full(2.74, 2.63, X, Y, 40)], WOOD); m.ring(X, Y, 2.67, 2.86, 2.86, .1, .09, BRONZE, segments=40)
    m.drum(X, Y, 3.6, .2, .2, .4, SLATE, 14); cone(m, X, Y, 3.8, 3.98, .34, .05, BRONZE, 14)
    for k in range(6):
        a = turn+(k+.5)*math.tau/6; path(m, [f(1.62, a, 1.05), f(1.64, a, 1.9), f(1.95, a, 2.55)], .055, SLATE, n=7); m.beam(f(1.42, a, .02), f(1.62, a, 1.05), .055, SLATE, n=7)
    for k in range(12): a = k*math.tau/12; m.drum(*f(2.3, a, 2.53), .07, .07, .05, LANTERN, 10)
    a0 = turn+math.pi*.55                                                                  # what is worked with: an urn, a shelf of jars, cups on the counter
    x, y, _ = f(.75, a0, 0); m.box(x, y, .45, .62, .62, .9, SLATE, solid=True, cut=.05); m.drum(x, y, 1.2, .19, .19, .56, TITAN, 18); cone(m, x, y, 1.48, 1.62, .19, .04, BRONZE, 18); m.beam((x, y, 1.05), f(.42, a0, 1.02), .03, BRONZE, n=6)
    r = random.Random(9)
    for k in range(9):
        a = turn-1.9+k*.13; m.drum(*f(1.34, a, 1.08+.09), .055, .055, .18, (AMBERP, CHALK, RUST, TEAL)[k % 4], 10); m.drum(*f(1.34, a, 1.28), .058, .058, .03, WOOD, 10)
    for k in range(7): a = turn+r.uniform(-.9, .9); m.drum(*f(r.uniform(1.4, 1.66), a, 1.12), .036, .03, .08, CHALK, 9)
    for k in (-2, -1, 0, 1, 2): p = f(2.08, turn+k*.36, 0); stool(m, p[0], p[1], .74, WOOD)
    p, q = f(2.55, turn+1.35, .02), f(2.95, turn+1.1, .02); m.beam(p, (p[0], p[1], 1.15), .04, WOOD); m.beam(q, (q[0], q[1], 1.15), .04, WOOD); m.loft([[(p[0], p[1], z), (q[0], q[1], z), (q[0]+.02, q[1]+.02, z), (p[0]+.02, p[1]+.02, z)] for z in (.35, 1.1)], RECESS)
    for j in range(4): z = 1.0-j*.14; e = .72 if j % 2 else .5; m.beam((p[0]+(q[0]-p[0])*.15-.012, p[1]+(q[1]-p[1])*.15-.012, z), (p[0]+(q[0]-p[0])*e-.012, p[1]+(q[1]-p[1])*e-.012, z), .018, CHALK)


def table(m, x, y, seed, seats=3):
    """A small table somebody has just left, or is about to use."""
    r = random.Random(seed); m.drum(x, y, .74, .44, .44, .035, WOOD, 24, True); m.ring(x, y, .735, .455, .455, .02, .05, BRONZE, segments=24); m.beam((x, y, .03), (x, y, .73), .07, SLATE, n=8); m.drum(x, y, .035, .27, .27, .03, SLATE, 18)
    t = r.uniform(0, 6)
    for k in range(seats): a = t+k*math.tau/seats+r.uniform(-.25, .25); q = r.uniform(.76, .82); stool(m, x+q*math.cos(a), y+q*math.sin(a), .45, WOOD)
    for k in range(r.choice((1, 2, 3))): a = r.uniform(0, 6.3); m.drum(x+.24*math.cos(a), y+.24*math.sin(a), .8, .036, .03, .08, (CHALK, TEAL, AMBERP)[k], 9)
    m.drum(x+.03, y-.05, .81, .03, .045, .1, BRONZE, 10)


def flow(p, k=4):
    """The points of a line made smooth: a curve through all of them, k steps from one to the next."""
    q = [tuple(2*a-b for a, b in zip(p[0], p[1]))]+list(p)+[tuple(2*a-b for a, b in zip(p[-1], p[-2]))]; out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(k): t = i/k; out.append(tuple(.5*(2*v+(w-u)*t+(2*u-5*v+4*w-x)*t*t+(3*v-u-3*w+x)*t**3) for u, v, w, x in zip(a, b, c, d)))
    return out+[tuple(p[-1])]


def stem(m, pts, r0, r1, mat, n=12, solid=False):
    """One round stem along a line that rises in a plane of constant y: no knees, thinner towards its end."""
    S = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i-1)], pts[min(len(pts)-1, i+1)]; d = math.hypot(b[0]-a[0], b[2]-a[2]); nx, nz = -(b[2]-a[2])/d, (b[0]-a[0])/d; r = r0+(r1-r0)*i/(len(pts)-1)
        S.append([(p[0]+nx*r*math.cos(k*math.tau/n), p[1]+r*math.sin(k*math.tau/n), p[2]+nz*r*math.cos(k*math.tau/n)) for k in range(n)])
    m.loft(S, mat, solid=solid)


def shade(m, x, y, turn, r=1.75):
    """A round of cloth on a leaning mast, bent like a petal."""
    k = 24; c, s = math.cos(turn), math.sin(turn); m.drum(x, y, .1, .3, .3, .12, SLATE, 18, True); p = (x+.25*c, y+.25*s, 2.72); path(m, [(x, y, .1), (x+.02*c, y+.02*s, 1.5), p], .06, CHALK, n=8, solid=True)
    f = lambda q, i, d=0.: (p[0]+q*r*math.cos(i*math.tau/k), p[1]+q*r*math.sin(i*math.tau/k), p[2]+.06-.30*q*q+.13*q*q*math.cos(2*i*math.tau/k-2*turn)+d)
    for i in range(k):
        for a, b in ((.03, .5), (.5, 1.)): u = [f(a, i), f(b, i), f(b, i+1), f(a, i+1)]; m.face(u, CANVAS); m.face([(v[0], v[1], v[2]-.012) for v in u[::-1]], CANVAS)
        m.beam(f(1., i, -.006), f(1., i+1, -.006), .035, BRONZE, n=5)
        if i % 4 == 0: path(m, [f(.03, i, -.03), f(.5, i, -.03), f(.97, i, -.03)], .022, SLATE, n=4)
    m.drum(p[0], p[1], p[2]-.1, .07, .07, .05, LANTERN, 10)


def riverhead(m):
    """The first terrace: a tea kiosk, tables in the shade of a tree, a long seat with the view."""
    shell(m); treebed(m, 3.4, -4.4); kiosk(m, 2.2, 5.9, -math.pi/2-.35)
    q = 5.5
    for i in range(-16, 17):                                                               # a round of boards to sit on, in the stone
        y = i*q/16.5; h = [math.sqrt(max(0., (q+.05)**2-u*u)) for u in (y-.158, y+.158)]
        if min(h) > .3: m.loft([[(-.6-h[0], y-.658, z), (-.6+h[0], y-.658, z), (-.6+h[1], y-.342, z), (-.6-h[1], y-.342, z)] for z in (.013, .048)], WOOD, solid=True)
    m.ring(-.6, -.5, .03, q+.1, q+.1, .12, .06, BRONZE, segments=64)
    for x, y, t in ((-2.9, -.4, .3), (1.6, -1.3, 2.2)): shade(m, x, y, t)
    for i, (x, y) in enumerate(((-1.6, 1.2), (.9, .6), (-2.3, -2.6), (5.4, .9), (-.4, -5.6))): table(m, x, y, 20+i, 3 if i % 2 else 2)
    leafbeds(m, BEDS['riverhead']); lamp(m, -.95); lamp(m, .95)


def glass(m, a, R=R0, low=False):
    """A looking glass on a stand; the low one has a step."""
    x, y, h = (R-1.75)*math.cos(a), (R-1.75)*math.sin(a), 1.22 if low else 1.56; c, s = math.cos(a), math.sin(a); g = lambda u, v, z: (x+u*c-v*s, y+u*s+v*c, z)
    cone(m, x, y, .02, .12, .3, .22, SLATE, 18); m.beam((x, y, .1), (x, y, h-.14), .11, BRONZE, n=12, solid=True); m.beam(g(-.02, -.13, h-.12), g(-.02, .13, h-.12), .07, SLATE, n=8)
    for v in (-.13, .13): m.beam(g(-.02, v, h-.14), g(0, v, h+.06), .03, SLATE, n=6)
    m.beam(g(-.34, 0, h-.03), g(.34, 0, h+.05), .19, TEAL, n=16); m.beam(g(.34, 0, h+.05), g(.47, 0, h+.065), .24, BRONZE, n=16); m.beam(g(-.42, 0, h-.04), g(-.34, 0, h-.03), .13, SLATE, n=12); m.beam(g(.474, 0, h+.066), g(.478, 0, h+.067), .19, RECESS, n=16)
    if low: m.loft([[g(u, v, z) for u, v in ((-1.05, -.4), (-.35, -.4), (-.35, .4), (-1.05, .4))] for z in (.02, .2)], CONCRETE, solid=True)


def riverlook(m):
    """The second terrace: three tiers to sit on under a leaf of a roof, looking down the river to the sea; a table that tells what one sees; three glasses."""
    shell(m, seat=0); cx = 5.4; arc = lambda r, t, z: (cx+r*math.cos(t), r*math.sin(t), z); n = 24; t0, t1 = math.pi-.92, math.pi+.92; T = [t0+(t1-t0)*k/n for k in range(n+1)]
    for i in range(3):                                                                     # stone tiers with boards on them, a gap in the middle to go up by
        r, z1 = 5.6+i*.95, .43*(i+1)
        for a, b in zip(T, T[1:]):
            mid = (a+b)/2; go = abs(mid-math.pi) < .1; h = z1-.215 if go else z1; m.loft([[arc(r+.95, a, z), arc(r, a, z), arc(r, b, z), arc(r+.95, b, z)] for z in (.0, h-(0 if go else .04))], CONCRETE, solid=True)
            if go: m.loft([[arc(r+.95, a, z), arc(r+.47, a, z), arc(r+.47, b, z), arc(r+.95, b, z)] for z in (h, z1)], CONCRETE, solid=True)
            else:
                for j in range(3): q = r+.03+j*.16; m.loft([[arc(q+.14, a, z), arc(q, a, z), arc(q, b, z), arc(q+.14, b, z)] for z in (z1-.04, z1)], WOOD)
        for a in T[2:-1:6]: m.box(*arc(r-.012, a, z1-.12), .05, .05, .05, LANTERN)
    r = 5.6+3*.95; rn = random.Random(12)                                                  # its back: a bed towards the street, so that nobody looks at a bare step
    for a, b in zip(T, T[1:]):
        m.loft([[arc(r+.18, a, z), arc(r, a, z), arc(r, b, z), arc(r+.18, b, z)] for z in (0., 1.66)], CONCRETE, solid=True); m.loft([[arc(r+.22, a, z), arc(r-.04, a, z), arc(r-.04, b, z), arc(r+.22, b, z)] for z in (1.66, 1.72)], BRONZE)
        for z in (.62, .8, .98, 1.16, 1.34, 1.52): m.loft([[arc(r+.24, a+.004, z+d), arc(r+.18, a+.004, z+d), arc(r+.18, b-.004, z+d), arc(r+.24, b-.004, z+d)] for d in (-.06, .06)], WOOD)
        m.loft([[arc(r+1.2, a, z), arc(r+1.04, a, z), arc(r+1.04, b, z), arc(r+1.2, b, z)] for z in (0., .5)], CONCRETE, solid=True); m.face([arc(r+1.06, a, .42), arc(r+1.06, b, .42), arc(r+.17, b, .42), arc(r+.17, a, .42)], SOIL)
    for t in (t0, t1): m.loft([[arc(r+1.2, t+d, z) for d in (0,)]+[arc(r, t, z), arc(r, t+(.02 if t == t0 else -.02), z), arc(r+1.2, t+(.02 if t == t0 else -.02), z)] for z in (0., .5)][::1], CONCRETE)
    # the leaf: rises out of the bed on two stems and bends over the tiers
    P = [(-3.9, .5), (-4.1, 1.9), (-3.7, 3.2), (-2.6, 4.15), (-1., 4.7), (.8, 4.95), (2.5, 4.9)]
    for s in (-1, 1):
        q = [(x, s*(1.5+.5*i/6), z) for i, (x, z) in enumerate(P)]
        stem(m, flow(q), .15, .06, CHALK, solid=True)
    U = [(-2.9, 4.05), (-1.9, 4.5), (-.6, 4.86), (.9, 5.06), (2.4, 5.04), (3.6, 4.86)]; half = [2.1, 3.9, 5.1, 5.4, 4.4, 1.6]; U = flow([(a, b, h) for (a, b), h in zip(U, half)], 3); half = [u[2] for u in U]; K = 18; J = len(U)-1
    g = lambda i, j, d: (U[i][0]-.35*(2*j/K-1)**2, (2*j/K-1)*half[i], U[i][1]+.42*(2*j/K-1)**2+d)
    for i in range(J):
        for j in range(K):
            a, b, c, d = (g(i, j, 0), g(i+1, j, 0), g(i+1, j+1, 0), g(i, j+1, 0)); m.face([a, b, c, d], WOOD if j % 3 else BRONZE); e = [g(i, j, -.07), g(i, j+1, -.07), g(i+1, j+1, -.07), g(i+1, j, -.07)]; m.face(e, WOOD)
    rim = [g(i, 0, -.035) for i in range(J+1)]+[g(J, j, -.035) for j in range(1, K+1)]+[g(i, K, -.035) for i in range(J-1, -1, -1)]+[g(0, j, -.035) for j in range(K-1, -1, -1)]
    for a, b in zip(rim, rim[1:]): m.beam(a, b, .13, CHALK, n=7)
    for i in range(2, J, 3): path(m, [g(i, j, -.1) for j in range(K+1)], .07, CHALK, n=5)
    for i, j in ((5, 6), (5, 12), (11, 4), (11, 9), (11, 14)): p = g(i, j, -.1); m.drum(p[0], p[1], p[2], .12, .12, .05, LANTERN, 12)
    x = 7.; m.beam((x, 0, .02), (x, 0, .84), .34, SLATE, n=14, solid=True); m.loft([full(.5, .8, x, 0, 32), full(.86, .92, x, 0, 32)], SLATE); m.drum(x, 0, .94, .88, .88, .04, BRONZE, 32, True)   # the coast in relief
    for i in range(14): a = rn.uniform(1.7, 4.6); q = rn.uniform(.2, .72); cone(m, x+q*math.cos(a), q*math.sin(a), .96, .96+rn.uniform(.03, .1), rn.uniform(.07, .16), .02, TITAN, 7)
    m.drum(x+.3, 0, .962, .42, .62, .006, TEAL, 22)
    glass(m, -.62); glass(m, .04, low=True); glass(m, .66)
    for a in (-1.28, 1.3):                                                                 # two plain benches
        c, s = math.cos(a), math.sin(a); g2 = lambda u, v, z: (u*c-v*s, u*s+v*c, z)
        for j in range(3): m.loft([[g2(u, v, z) for u, v in ((12.6+j*.17, -1.1), (12.74+j*.17, -1.1), (12.74+j*.17, 1.1), (12.6+j*.17, 1.1))] for z in (.43, .47)], WOOD, solid=j == 1)
        for v in (-.8, .8): m.loft([[g2(u, w, z) for u, w in ((12.62, v-.05), (13.06, v-.05), (13.06, v+.05), (12.62, v+.05))] for z in (.02, .43)], SLATE)
    leafbeds(m, BEDS['riverlook']); lamp(m, -.95); lamp(m, .95)


# ---------------------------------------------------------------- the walls below the streets
def soft(p, times=2):
    for _ in range(times): p = [p[0]]+[tuple(a[i]*w+b[i]*(1-w) for i in range(len(a))) for a, b in zip(p, p[1:]) for w in (.75, .25)]+[p[-1]]
    return p


def trail(m, p, nx, ny, length, r):
    """One strand of green that hangs over the edge of a ledge; (nx, ny) points out from the wall."""
    tx, ty = -ny, nx; n = max(4, int(length/.105)); sway, lean = r.uniform(-.14, .14), r.uniform(.5, 2.6); q = []
    for i in range(n+1): t = i/n; q.append((.02+.1*math.sin(min(1., t*n*.105/.3)*math.pi/2), sway*math.sin(t*lean), .05*math.sin(min(1., t*4)*math.pi)-length*t))
    P = lambda o, u, z: (p[0]+nx*o+tx*u, p[1]+ny*o+ty*u, p[2]+z)
    for i in range(1, n+1):
        o, u, z = q[i]; k = 1 if i % 2 else -1; w = r.uniform(.035, .06)*(1.15-.55*i/n); l = w*r.uniform(1.7, 2.3); d = k*r.uniform(.3, .9); c, s = math.sin(d), -math.cos(d); up = r.uniform(.02, .06)
        f = [P(o, u, z), P(o+up, u+c*l*.45-s*w*.6, z+s*l*.45+c*w*.6), P(o+up*1.4, u+c*l, z+s*l), P(o+up, u+c*l*.45+s*w*.6, z+s*l*.45-c*w*.6)]
        a, b = [f[1][v]-f[0][v] for v in range(3)], [f[3][v]-f[0][v] for v in range(3)]; out = (a[1]*b[2]-a[2]*b[1])*nx+(a[2]*b[0]-a[0]*b[2])*ny; m.face(f if out > 0 else f[::-1], GREEN)


LEDGE = .72
SPOTS = []


class Still:
    """Takes every order to build and builds nothing: for asking a part where its ledges are."""
    def __getattr__(self, name): return lambda *a, **k: None


def ledges(p, H, side):
    """Where a wall is high enough for planted ledges: (first, last point, depth below the top, -)."""
    out = []; run = []
    for d in (3.1, 7.4):
        run = []
        for i in range(len(p)+1):
            if i < len(p) and H[i][0] > -1.2 and (not run or sum(math.dist(p[j][:2], p[j+1][:2]) for j in range(run[0], i)) < (6.4 if d < 5 else 4.2)): run.append(i); continue
            if len(run) > 1 and math.dist(p[run[0]][:2], p[run[-1]][:2]) > 1.6: out.append((run[0], run[-1], d, 0.))
            run = [i] if i < len(p) and H[i][0] > -1.2 else []
    return out[::2] if len(out) > 3 else out


def bank(m, pts, side, bot=-26., batter=.05, ribs=2.6, coping=False, parapet=0., reach=99., smooth=2):
    """A wall along a line (x, y, top, thickness) of its outer face; side: 1 if the open slope is to the left as one walks the line. Under a terrace it hides in the shell."""
    p = soft(pts, smooth); n = len(p); nr = []
    for i in range(n):
        a, b = p[max(0, i-1)], p[min(n-1, i+1)]; dx, dy = b[0]-a[0], b[1]-a[1]; q = math.hypot(dx, dy); nr.append((-dy/q*side, dx/q*side))
    def top(x, y, z): r = math.hypot(x, y); return z if r > reach else min(z, under(r)+.7)
    def P(i, out, z): return (p[i][0]+nr[i][0]*out, p[i][1]+nr[i][1]*out, z)
    H = []
    for i in range(n): o, k = P(i, 0, 0), P(i, -p[i][3], 0); H.append((top(o[0], o[1], p[i][2]), top(k[0], k[1], p[i][2])))
    secs = [[P(i, -p[i][3], bot), P(i, batter*(H[i][0]-bot), bot), P(i, 0, H[i][0]), P(i, -p[i][3], H[i][1])] for i in range(n)]
    m.loft(secs if side > 0 else [s[::-1] for s in secs], CONCRETE, solid=True)
    free = [i for i in range(n) if math.hypot(*p[i][:2]) > reach+.35 or reach > 90]
    if coping:
        ring = [[P(i, -p[i][3]-.02, p[i][2]-.02), P(i, .16, p[i][2]-.02), P(i, .16, p[i][2]+.16), P(i, -p[i][3]-.02, p[i][2]+.16)] for i in free]; m.loft(ring if side > 0 else [s[::-1] for s in ring], SLATE)
    if parapet:
        ring = [[P(i, -.55, p[i][2]), P(i, -.27, p[i][2]), P(i, -.27, p[i][2]+parapet), P(i, -.55, p[i][2]+parapet)] for i in free]; m.loft(ring if side > 0 else [s[::-1] for s in ring], CONCRETE, solid=True)
        path(m, [P(i, -.41, p[i][2]+parapet+.05) for i in free], .1, BRONZE, n=6)
    for d in (3.4, 6.8, 10.2):                                                             # courses that follow the wall
        for i in range(n-1):
            a, b = H[i][0]-d, H[i+1][0]-d; m.beam(P(i, batter*d+.0, a), P(i+1, batter*d+.0, b), .09, SLATE)
    s = 0.; nxt = 1.2; no = 0
    for i0, i1, d, o0 in ledges(p, H, side):
        A, B = P(i0, batter*d-.1, H[i0][0]-d), P(i1, batter*d-.1, H[i1][0]-d); w = LEDGE; Q = lambda i, o, z: P(i, batter*d+o, H[i][0]-d+z); S = range(i0, i1+1)
        sec = [[Q(i, -.12, -.62), Q(i, w*.62, -.3), Q(i, w, -.05), Q(i, w, .34), Q(i, w-.11, .34), Q(i, w-.11, .16), Q(i, -.12, .16)] for i in S]; m.loft(sec if side > 0 else [q[::-1] for q in sec], CONCRETE, solid=True)
        for a, b in zip(S, S[1:]):
            q = [Q(a, w-.11, .2), Q(b, w-.11, .2), Q(b, -.06, .2), Q(a, -.06, .2)]; u, v = (q[1][0]-q[0][0], q[1][1]-q[0][1]), (q[3][0]-q[0][0], q[3][1]-q[0][1]); m.face(q if u[0]*v[1]-u[1]*v[0] > 0 else q[::-1], SOIL)
        SPOTS.extend((*(q[c]+(z[c]-q[c])*t for c in range(3)),) for a, b in zip(S, S[1:]) for t in (.2, .7) for q, z in ((Q(a, .3, .19), Q(b, .3, .19)),))
        gr = random.Random(int(abs(A[0]*31+A[1]*7+d*3)))                                      # green that spills over the front, thick in places
        for a, b in zip(S, S[1:]):
            u, v = Q(a, w-.1, .33), Q(b, w-.1, .33); far = math.dist(u, v); k0 = math.floor(far*11)
            for k in range(k0):
                t = (k+gr.random())/max(1, k0); thick = .5+.5*math.sin((u[0]+(v[0]-u[0])*t)*2.1+u[1]*1.7+(v[1]-u[1])*t*1.7+d)
                if gr.random() < .25+.75*thick: trail(m, tuple(u[c]+(v[c]-u[c])*t for c in range(3)), nr[a][0], nr[a][1], gr.uniform(.35, .8)+1.7*thick*gr.random(), gr)
        k = (i0+i1)//2; m.beam(Q(k, w-.06, -.12), Q(k, w+.22, -.17), .09, SLATE, n=8)
    for i in range(1, n):
        s += math.dist(p[i][:2], p[i-1][:2])
        if s < nxt or H[i][0] < -7: continue
        nxt = s+ribs; no += 1; k_ = 1. if no % 2 else .55; z = H[i][0]-(.0 if coping else .1); d = (nr[i][1], -nr[i][0]); f = lambda o, w, z: (p[i][0]+nr[i][0]*o+d[0]*w, p[i][1]+nr[i][1]*o+d[1]*w, z)
        r = [[f(-.1, -.3*k_, z), f(-.1, .3*k_, z), f(.12*k_, .2*k_, z), f(.12*k_, -.2*k_, z)], [f(batter*(z-bot)-.1, -.55*k_, bot), f(batter*(z-bot)-.1, .55*k_, bot), f(batter*(z-bot)+.75*k_, .42*k_, bot), f(batter*(z-bot)+.75*k_, -.42*k_, bot)]]
        m.loft([q if side > 0 else q[::-1] for q in r[::-1]] if side > 0 else [q[::-1] for q in r[::-1]][::1], CHALK, solid=True)
    return p


def bed(m, strip):
    """Earth between a street and the river wall: (x, y at the street, y at the wall, height)."""
    for a, b in zip(strip, strip[1:]):
        q = [(a[0], a[1], a[3]), (b[0], b[1], b[3]), (b[0], b[2], b[3]), (a[0], a[2], a[3])]; u, v = (q[1][0]-q[0][0], q[1][1]-q[0][1]), (q[3][0]-q[0][0], q[3][1]-q[0][1]); m.face(q if u[0]*v[1]-u[1]*v[0] > 0 else q[::-1], SOIL, solid=True)


def _to(cx, cy, cz): return lambda e, h, z=None, w=None: (round(e-cx, 3), round(h-cy, 3)) + (() if z is None else (round(z-cz, 3),)) + (() if w is None else (w,))


_n0 = lambda e: 1733+.1096*(e+2663) if e < -2590 else 1741.+.107*(e+2590)
STRIPS = dict(
    quayhead_a=([(round(e+2655.5, 2), round(_n0(e)-.1-1732.8, 2), round((1746.4 if e < -2600 else 1745.2)-1732.8, 2), round(z-34.72, 2)) for e, z in ((-2644, 34.42), (-2633, 34.42), (-2622, 34.42), (-2611, 34.42), (-2600, 34.6), (-2590, 34.95), (-2580, 35.4), (-2566, 36.))],
                [('BlackAlder_Forest_07', 27.5, 8.4, -.4), ('BlackAlder_Sapling_06', 34., 9.6, -.38), ('BlackAlder_Forest_09', 42., 9.8, -.38), ('BlackAlder_Forest_08', 72., 10.6, .4)]),
    quayhead_b=([(round(e+2621.5, 2), round(1881-.35*(e+2620)+.1-1884.3, 2), round(1866.1-1884.3, 2), -.45) for e in (-2614, -2607, -2600, -2593, -2586, -2579)],
                [('BlackAlder_Forest_08', 14.5, -13.6, -.5), ('BlackAlder_Sapling_06', 22., -15.6, -.5), ('BlackAlder_Forest_09', 28., -16.2, -.5)]))


def quayhead_a(m):
    g = _to(-2655.5, 1732.8, 34.72)
    bank(m, [g(-2627., 1749.3, 34.84, 3.4), g(-2633.6, 1749.63, 34.84, 3.4), g(-2638.5, 1749.3, 34.82, 3.0), g(-2643., 1748., 34.8, 2.4), g(-2647., 1745.4, 34.76, 2.), g(-2650.5, 1741.8, 34.7, 1.8), g(-2653., 1738.2, 34.6, 1.6), g(-2654.4, 1735.4, 34.6, 1.5)], -1, coping=True, parapet=.8, reach=15.3)
    bank(m, [g(-2574.5, 1716.85, 33.8, 1.6), g(-2587., 1716.85, 32.6, 1.6), g(-2600., 1716.85, 31.5, 1.6), g(-2612., 1719.85, 31.35, 1.6), g(-2630., 1724.4, 31.35, 1.6), g(-2641., 1727.2, 31.35, 1.6), g(-2648., 1729.1, 31.3, 1.6), g(-2653.5, 1731.3, 31.3, 1.4)], 1, reach=15.3)
    bed(m, STRIPS['quayhead_a'][0])


def quayhead_b(m):
    g = _to(-2621.5, 1884.3, 34.86)
    bank(m, [g(-2595.5, 1862.9, 34.8, 3.4), g(-2600.2, 1862.88, 34.8, 3.4), g(-2605., 1863.2, 34.8, 3.), g(-2609.6, 1864.7, 34.78, 2.4), g(-2613.4, 1867.4, 34.76, 2.), g(-2616.3, 1871.2, 34.72, 1.8), g(-2618.6, 1875.6, 34.6, 1.6), g(-2620.6, 1881., 34.6, 1.5)], 1, coping=True, parapet=.8, reach=15.3)
    bank(m, [g(-2571., 1894.2, 31.8, 1.6), g(-2585., 1891.7, 31.6, 1.6), g(-2600., 1889.25, 31.5, 1.6), g(-2611., 1887.6, 31.5, 1.6), g(-2617., 1886.8, 31.5, 1.5), g(-2620., 1886.2, 31.5, 1.4)], -1, reach=15.3)
    bed(m, STRIPS['quayhead_b'][0])
    # a corner of the crossing stands out over the slope: it gets a wall of its own
    bank(m, [g(-2572., 1863.4, 31.4, 1.6), g(-2563., 1860.55, 31.4, 1.6), g(-2545., 1854.2, 31.35, 1.6), g(-2533., 1850., 31.3, 1.6), g(-2529.1, 1848.7, 31.3, 1.4), g(-2527.7, 1850.2, 31.3, 1.4), g(-2528.5, 1857., 31.3, 1.6), g(-2530.1, 1865.8, 31.3, 1.6)], 1, bot=-27., smooth=1)


def quayfoot(m, kind=0, L=8.7):
    """8 m of footing for a quay wall that ends above the land: from 9.6 m below its edge down into the slope. y = 0 is the wall's line, -y the water.
    One strong rib in the middle runs the whole height, two slight ones end at the footing's ledge. kind 1: a planted trough on the ledge; 2: a ladder, mooring rings and timber fenders."""
    pr = [(-.62, -9.6), (-.98, -9.85), (-.98, -10.3), (-.75, -10.5), (-1.9, -27.), (3., -27.), (3., -9.6)]                # (y, z)
    m.loft([[(x, y, z) for y, z in pr] for x in (-L/2, L/2)], CONCRETE, solid=True); face = lambda z: .75+1.15*(-10.5-z)/16.5
    m.loft([[(a, y, z) for a, y in ((-w, -u-e), (w, -u-e), (w, -u+.3), (-w, -u+.3))] for z, u, e, w in ((-27., 1.9, .85, .62), (-10.2, .75, .3, .36), (-3.2, .45, .12, .26), (-.45, .3, .07, .22))], CHALK, solid=True)
    for x in (-2.2, 2.2): m.loft([[(x+a, y, z) for a, y in ((-w, -u-e), (w, -u-e), (w, -u+.3), (-w, -u+.3))] for z, u, e, w in ((-27., 1.9, .4, .3), (-10.45, .75, .2, .2))], CONCRETE, solid=True)
    for z in (-13.6, -17., -20.4): m.beam((-L/2, -face(z)-.02, z), (L/2, -face(z)-.02, z), .1, SLATE)
    x = 3.2 if kind == 1 else 1.2; m.beam((x, -.5, -11.5), (x, -1.35, -11.6), .42, SLATE, n=14); m.beam((x, -1.34, -11.6), (x, -1.36, -11.6), .3, RECESS, n=14)
    if kind == 1:
        gr = random.Random(5)
        for a, b in ((-3.9, -.55), (.55, 2.7)):
            m.loft([[(q, y, z) for y, z in ((-.3, -9.9), (-1.32, -9.72), (-1.42, -9.2), (-1.31, -9.2), (-1.31, -9.36), (-.3, -9.36))] for q in (a, b)], CONCRETE, solid=True); m.face([(a+.05, -1.31, -9.33), (b-.05, -1.31, -9.33), (b-.05, -.3, -9.33), (a+.05, -.3, -9.33)], SOIL)
            for k in range(int((b-a)*12)):
                u = a+.1+(b-a-.2)*gr.random(); thick = .5+.5*math.sin(u*2.3+1.)
                if gr.random() < .3+.7*thick: trail(m, (u, -1.42, -9.19), 0., -1., gr.uniform(.4, 1.)+2.3*thick*gr.random(), gr)
            for k in range(int((b-a)*2.2)): head(m, a+.25+(b-a-.5)*(k+gr.uniform(.2, .8))/int((b-a)*2.2), gr.uniform(-1.05, -.6), -9.34, gr.uniform(.3, .62), gr)
    if kind == 2:
        for x in (-1.75, -1.33): m.beam((x, -.72, -.3), (x, -1.25, -10.2), .06, SLATE, n=8); m.beam((x, -1.25, -10.2), (x, -face(-22.)-.35, -22.), .06, SLATE, n=8)
        for k in range(66): z = -.7-k*.32; y = -.72-.053*(-z-.3) if z > -10.2 else -1.25-(face(-22.)+.35-1.25)*(-10.2-z)/11.8; m.beam((-1.75, y, z), (-1.33, y, z), .035, SLATE, n=6)
        for z in (-3., -6.5, -9.2): m.beam((-1.54, -.1, z), (-1.54, -.72-.053*(-z-.3), z), .05, SLATE, n=6)
        for x in (1.5, 3.3): m.loft([[(x+a, -face(z)-b, z) for a, b in ((-.17, .3), (.17, .3), (.17, -.1), (-.17, -.1))] for z in (-24., -11.6)], WOOD, solid=True)
        for z in (-12.3, -15.6): m.ring(2.4, -face(z)-.12, z, .3, .3, .06, .07, BRONZE, segments=20); m.box(2.4, -face(z)-.06, z+.02, .26, .2, .26, SLATE, cut=.03)


def lookout(m, deep=31.):
    """A tower in front of a high quay wall, where the railing has an opening: a small deck over the river under a bent roof, on a round-cornered shaft with a lit slot.
    y = 0 is the wall's line, -y the water, z = 0 the promenade. The shaft hides the bare ramp that the ground has there."""
    A, B0, B1 = 2.95, .25, -7.3; n = 40; cy, ry = (B0+B1)/2, (B0-B1)/2; Q = 5.
    def ring(g, z, cut=0.):
        o = []
        for k in range(n):
            t = (k+.5)*math.tau/n; c, s_ = math.cos(t), math.sin(t); o.append((math.copysign(abs(c)**(2/Q), c)*(A+g), cy+math.copysign(abs(s_)**(2/Q), s_)*(ry+g), z))
        return o
    m.loft([ring(.55, -deep), ring(.12, -14.), ring(0., -8.), ring(0., -2.2), ring(.5, -.75), ring(.62, -.5)], CONCRETE, solid=True)
    m.loft([ring(.7, -.5), ring(.7, -.12)], SLATE, solid=True); m.loft([ring(.5, -.12), ring(.5, .02)], CONCRETE, solid=True)
    for k in range(6): z = -4.3-3.55*k; g = .02+max(0., (-z-8.)*.018); m.loft([ring(g+.07, z-.09), ring(g+.07, z+.09)], BRONZE)
    f = lambda z: B1-(max(0., (-z-8.)*.018) if z > -14 else .12+(-z-14)*.0253)                  # the shaft's face towards the water
    for x in (-1.02, 1.02): m.loft([[(x-.16, f(z)+.1, z), (x+.16, f(z)+.1, z), (x+.16, f(z)-.24, z), (x-.16, f(z)-.24, z)] for z in (-deep, -14., -8., -1.5)], CHALK, solid=True)
    for k in range(8):                                                                     # behind the slot goes a stair: a lit window on every landing, set in dark panels
        z = -2.1-3.55*k
        m.loft([[(a, f(q)-.03, q), (a, f(q)+.05, q), (b, f(q)+.05, q), (b, f(q)-.03, q)] for a, b in ((-.86, .86),) for q in (z-3.4, z)], RECESS)
        for j in range(5): a = -.72+j*.3; u = z-2.75+j*.38; m.box(a+.12, f(u)-.05, u, .24, .05, 1.05, LANTERN if (k+j) % 3 else TITAN)
    fl = .02                                                                              # the floor: boards across, a stone edge, a rail with slim uprights
    for k in range(20):
        y = -.55-k*.335; w = 2.62 if y > -6.5 else 2.62-.55*((-y-6.5)/.6)**2
        if w > 1.2: m.box(0, y, fl+.02, 2*w, .315, .035, WOOD, solid=True)
    rail = [q for q in ring(.36, 0.) if q[1] < -.45]
    rail = sorted(rail, key=lambda q: ((math.atan2(q[1]-cy, q[0])-math.pi/2) % math.tau))
    for a, b in zip(rail, rail[1:]):
        if math.dist(a, b) > 3.: continue
        m.beam((a[0], a[1], 1.1), (b[0], b[1], 1.1), .1, BRONZE, n=8); m.beam((a[0], a[1], .16), (b[0], b[1], .16), .06, SLATE, n=6); k = max(1, round(math.dist(a, b)/.14))
        for i in range(k): t = i/k; x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t; m.beam((x, y, .03), (x, y, 1.08), .05 if i == 0 else .022, SLATE, n=6 if i == 0 else 4, solid=False)
    m.box(-1.75, -2.9, 1.45, 1.5, 3., 2.9, CONCRETE, solid=True, cut=.12); m.box(-.985, -2.9, 1.15, .06, 1.5, 2.3, SLATE); m.box(-.95, -2.9, 1.12, .03, 1.24, 2.16, TITAN); m.box(-.93, -2.9, 1.12, .02, .03, 2.16, RECESS); m.box(-.95, -1.95, 1.2, .04, .14, .26, TEAL)   # the lift's head
    m.box(-1.75, -2.9, 2.93, 1.62, 3.12, .1, SLATE, cut=.03); m.box(-.93, -2.9, 2.42, .05, 1.5, .06, LANTERN)
    for k in range(9): m.box(-2.42+k*.168, -1.37, 1.62, .085, .06, 2.36, WOOD)                      # its street side: slats, and a map of the river cast in bronze
    for k in range(17): m.box(-2.53, -4.3+k*.175, 1.62, .06, .085, 2.36, WOOD)
    m.box(-1.75, -1.33, 1.62, .98, .05, .74, SLATE, solid=True, cut=.02); river = flow([(-2.16, 1.86), (-1.98, 1.72), (-1.8, 1.74), (-1.62, 1.55), (-1.46, 1.5), (-1.32, 1.36)], 5)
    for a, b in zip(river, river[1:]): m.beam((a[0], -1.3, a[1]), (b[0], -1.3, b[1]), .045, TEAL, n=6)
    for i, (dx, dz) in enumerate(((-.02, .1), (.1, -.13), (.06, .12), (-.05, -.12), (.09, .1), (0., -.11))): q = river[3+i*4]; m.drum(q[0]+dx, -1.3, q[1]+dz, .022, .022, .02, BRONZE, 10); m.box(q[0]+dx+.05, -1.3, q[1]+dz, .06, .012, .012, BRONZE)
    m.box(-1.75, -1.3, 2.04, 1.02, .09, .05, BRONZE); m.box(-1.75, -1.29, 2.005, .9, .05, .02, LANTERN)
    m.box(-1.75, -1.08, .24, 1.4, .46, .44, CONCRETE, solid=True, cut=.04); m.box(-1.75, -1.08, .455, 1.26, .34, .02, SOIL)
    gh = random.Random(12)
    for k in range(5): head(m, -2.28+k*.265, -1.08+gh.uniform(-.06, .06), .46, gh.uniform(.2, .32), gh)
    P = [(.2, 0.), (.05, 1.5), (-.6, 2.75), (-2.2, 3.55), (-4.2, 3.8), (-6.4, 3.6)]
    st = [(1.9, y-1.1, z) for y, z in flow(P)]; S = []
    for i, p in enumerate(st):
        a, b = st[max(0, i-1)], st[min(len(st)-1, i+1)]; d = math.hypot(b[1]-a[1], b[2]-a[2]); ny, nz = -(b[2]-a[2])/d, (b[1]-a[1])/d; r = .13-.075*i/(len(st)-1); S.append([(p[0]+r*math.sin(k*math.tau/12), p[1]+ny*r*math.cos(k*math.tau/12), p[2]+nz*r*math.cos(k*math.tau/12)) for k in range(12)])
    m.loft(S, CHALK, solid=True)
    V = flow([(-.7, 3.2, 1.3), (-2.2, 3.62, 2.5), (-4.2, 3.92, 2.9), (-6.2, 3.86, 2.4), (-7.9, 3.5, 1.)], 4); K = 14; J = len(V)-1; g = lambda i, j, d=0.: (.15+(2*j/K-1)*V[i][2], V[i][0]-1.1+.55*(2*j/K-1)**2, V[i][1]+.3*(2*j/K-1)**2+d)
    for i in range(J):
        for j in range(K): m.face([g(i, j), g(i+1, j), g(i+1, j+1), g(i, j+1)], WOOD if j % 3 else BRONZE); m.face([g(i, j, -.06), g(i, j+1, -.06), g(i+1, j+1, -.06), g(i+1, j, -.06)], WOOD)
    rim = [g(i, 0, -.03) for i in range(J+1)]+[g(J, j, -.03) for j in range(1, K+1)]+[g(i, K, -.03) for i in range(J-1, -1, -1)]+[g(0, j, -.03) for j in range(K-1, -1, -1)]
    for a, b in zip(rim, rim[1:]): m.beam(a, b, .1, CHALK, n=7)
    for i in range(2, J, 3): path(m, [g(i, j, -.09) for j in range(K+1)], .055, CHALK, n=5)
    for i, j in ((5, 4), (5, 10), (10, 7)): q = g(i, j, -.1); m.drum(q[0], q[1], q[2], .1, .1, .05, LANTERN, 12)
    for a, b in ((-1.9, .1), (.35, 2.05)): m.box((a+b)/2, -6.35, .43, b-a, .42, .05, WOOD, solid=True); [m.box(x, -6.35, .22, .07, .34, .38, SLATE) for x in (a+.25, b-.25)]
    gr = random.Random(8)                                                                  # green that hangs from the deck's edge on one side
    for k in range(70):
        y = -1.2-gr.random()*4.4; thick = .5+.5*math.sin(y*1.9)
        if gr.random() < .25+.75*thick: trail(m, (A+.6, y, -.12), 1., 0., gr.uniform(.5, 1.2)+3.2*thick*gr.random(), gr)


def jetty(m):
    """The landing stage at the foot of a lookout: z = 0 is the old bare block's top, 3.4 m to either side, from 6.2 to 14.5 m out."""
    for k in range(20): m.box(0, -7.68-k*.355, .05, 7.1, .335, .07, WOOD, solid=k % 3 == 0)
    for s_ in (-1, 1): m.box(s_*3.52, -10.95, -.38, .16, 7.5, .95, SLATE, solid=True, cut=.03)
    m.box(0, -14.72, -.38, 7.2, .16, .95, SLATE, solid=True, cut=.03)
    for x, y in ((-3.62, -8.), (-3.62, -11.3), (-3.62, -14.4), (3.62, -8.), (3.62, -11.3), (3.62, -14.4)): m.drum(x, y, -1.4, .17, .17, 5.2, WOOD, 14, True); cone(m, x, y, 1.18, 1.32, .19, .1, BRONZE, 14)
    for x, y in ((-2.9, -9.6), (2.9, -9.6), (-2.9, -13.2), (2.9, -13.2)): m.drum(x, y, .26, .11, .11, .36, SLATE, 12); m.drum(x, y, .45, .2, .2, .07, SLATE, 12)
    m.box(0, -7.62, 1.35, 1.9, .3, 2.7, CHALK, solid=True, cut=.08); m.box(0, -7.78, 1.2, 1.3, .06, 2.3, SLATE); m.box(0, -7.8, 1.2, .03, .06, 2.3, RECESS); m.box(0, -7.8, 2.5, 1.4, .06, .07, LANTERN)
    m.loft([[(x, -7.7, 2.74), (x, -9.5, 2.95), (x, -9.5, 3.02), (x, -7.7, 2.86)] for x in (-1.5, 1.5)], WOOD, solid=True)
    m.beam((2.6, -14.1, .08), (2.6, -14.1, 3.3), .1, SLATE, n=8, solid=True); m.beam((2.6, -14.1, 3.26), (2.05, -13.7, 3.4), .07, SLATE, n=6); m.drum(2.05, -13.7, 3.35, .15, .15, .05, LANTERN, 12)
    m.box(-2.5, -12., .3, .62, 1.05, .46, TEAL, solid=True, cut=.05); m.box(-2.45, -10.85, .28, .5, .6, .42, WOOD, solid=True, cut=.03)
    path(m, [(-2.5+.33*math.cos(t*.7), -9.0+.33*math.sin(t*.7), .11+.012*t) for t in range(26)], .045, CHALK, n=5)


def tubeskin(m, L=30.2):
    """What a metro tunnel wears where it crosses the river in the open: x runs along it, z = 0 is the tunnel's floor. The bare tube is 12 m wide and 6.5 m high, with a lit slot along its roof."""
    rn = random.Random(3); n = 8; w = L/n
    side = [(6.02, -.45), (6.5, .1), (6.86, 1.15), (6.9, 2.05), (6.42, 2.12), (6.42, 3.5), (6.86, 3.57), (6.72, 4.9), (6.36, 6.1), (6.2, 6.72), (5.3, 6.86), (5.3, 6.5)]
    for s_ in (-1, 1):
        for (y0, z0), (y1, z1), mat in zip(side, side[1:], (SLATE, SLATE, SLATE, BRONZE, RECESS, BRONZE, TITAN, TITAN, SLATE, SLATE, SLATE)):
            for k in range(n):
                a, b = -L/2+k*w+(.012 if k else 0), -L/2+(k+1)*w-(.012 if k < n-1 else 0); q = [(a, s_*y0, z0), (b, s_*y0, z0), (b, s_*y1, z1), (a, s_*y1, z1)]; m.face(q[::-1] if s_ > 0 else q, mat)
        for k in range(n):                                                                 # behind the band runs the train: panes, a few of them dark
            for j in range(3):
                x = -L/2+k*w+.5+j*(w-1.)/3+(w-1.)/6; m.box(x, s_*6.45, 2.81, (w-1.)/3-.1, .05, 1.16, LANTERN if rn.random() < .3 else 48)
        for k in range(n+1):                                                               # ribs, strong at the joints of the lengths and in the middle
            x = max(-L/2+.14, min(L/2-.14, -L/2+k*w)); g = .3 if k % 4 == 0 else .16; o = [(y+(.26 if k % 4 == 0 else .14), z) for y, z in ((6., -.62), (6.55, .02), (6.92, 1.1), (6.98, 2.05), (6.98, 3.57), (6.8, 4.9), (6.42, 6.12), (6.2, 6.95))]
            m.loft([[(x-g/2, s_*(y-.55), z), (x-g/2, s_*y, z), (x+g/2, s_*y, z), (x+g/2, s_*(y-.55), z)][::s_] for y, z in o], CHALK, solid=k % 4 == 0)
        m.beam((-L/2, s_*7.02, 3.62), (L/2, s_*7.02, 3.62), .07, BRONZE, n=6)
    belly = [(-6.02, -.45), (-4.4, -.82), (0., -1.), (4.4, -.82), (6.02, -.45)]
    for (y0, z0), (y1, z1) in zip(belly, belly[1:]): m.face([(-L/2, y0, z0), (-L/2, y1, z1), (L/2, y1, z1), (L/2, y0, z0)], CONCRETE)
    for k in range(5): x = -L/2+.2+k*(L-.4)/4; m.loft([[(x+g, y, z) for y, z in ((-6.1, -.5), (-4.4, -.95), (0., -1.18), (4.4, -.95), (6.1, -.5), (4.4, -.7), (0., -.9), (-4.4, -.7))] for g in (-.16, .16)], CHALK)
    # the roof: two long beds beside the lit slot, and a narrow walk for the people who look after it
    m.face([(-L/2, -5.3, 6.54), (L/2, -5.3, 6.54), (L/2, -1.5, 6.54), (-L/2, -1.5, 6.54)], CONCRETE); m.face([(-L/2, 1.5, 6.54), (L/2, 1.5, 6.54), (L/2, 5.3, 6.54), (-L/2, 5.3, 6.54)], CONCRETE)
    for y0, y1 in ((-5.25, -3.1), (2.2, 5.25)):
        for a, b in ((-L/2+.5, -.6), (.6, L/2-.5)):
            for u0, u1, v0, v1 in ((a, b, y0, y0+.14), (a, b, y1-.14, y1), (a, a+.14, y0+.14, y1-.14), (b-.14, b, y0+.14, y1-.14)): m.box((u0+u1)/2, (v0+v1)/2, 6.72, u1-u0, v1-v0, .42, SLATE)
            m.face([(a+.1, y0+.1, 6.84), (b-.1, y0+.1, 6.84), (b-.1, y1-.1, 6.84), (a+.1, y1-.1, 6.84)], SOIL)
            for k in range(int((b-a)*(y1-y0)*.85)): head(m, a+.35+(b-a-.7)*rn.random(), y0+.4+(y1-y0-.8)*rn.random(), 6.84, rn.uniform(.22, .55), rn)
    for y, s_ in ((-5.27, -1), (5.27, 1)):
        for k in range(150):
            x = -L/2+.7+(L-1.4)*rn.random(); thick = .5+.5*math.sin(x*.83+s_)
            if abs(x) > .7 and rn.random() < .1+.8*thick**2: trail(m, (x, y+s_*.98, 6.78), 0., s_, rn.uniform(.4, .9)+2.2*thick**2*rn.random(), rn)
    m.box(0, -2.3, 6.6, L, 1.3, .05, GRATE)
    for y in (-2.95, -1.62):
        m.beam((-L/2, y, 7.62), (L/2, y, 7.62), .05, BRONZE, n=6); m.beam((-L/2, y, 7.1), (L/2, y, 7.1), .03, SLATE, n=5)
        for k in range(13): x = -L/2+.1+k*(L-.2)/12; m.beam((x, y, 6.55), (x, y, 7.62), .045, SLATE, n=6)


def tubelegs(m, deep=30.):
    """Two pairs of legs that carry the metro bridge at a joint; z = 0 is the tunnel's floor."""
    for s_ in (-1, 1):
        for d in (-1, 1):
            m.loft([[(x+a, s_*y+b, z) for a, b in ((-r, -r*.6), (-r*.6, -r), (r*.6, -r), (r, -r*.6), (r, r*.6), (r*.6, r), (-r*.6, r), (-r, r*.6))] for z, x, y, r in ((-deep, d*.7, 3.1, 1.15), (-13., d*.55, 3.1, .85), (-7.5, d*.75, 3.6, .68), (-3.6, d*1.9, 4.5, .56), (-.7, d*3.5, 5.4, .5))], CHALK, solid=True)
        m.box(0, s_*3.12, -13.4, 3.1, 2.1, .7, SLATE, solid=True, cut=.12)
    m.loft([[(0+a, y, z+b) for a, b in ((-.45, -.4), (.45, -.4), (.45, .4), (-.45, .4))] for y, z in ((-3.1, -8.4), (0., -8.), (3.1, -8.4))], CHALK, solid=True)
    m.box(0, 0, -.95, 7.8, 11.4, .34, SLATE, solid=True, cut=.08)


PARTS = dict(riverhead=riverhead, riverlook=riverlook, quayhead_a=quayhead_a, quayhead_b=quayhead_b, quayfoot=quayfoot, quayfoot2=lambda m: quayfoot(m, 1), quayfoot3=lambda m: quayfoot(m, 2), lookout=lookout, jetty=jetty, tubeskin=tubeskin, tubelegs=tubelegs)
