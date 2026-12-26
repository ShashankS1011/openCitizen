"""Eleven islands for the middle of the wide avenues (the five of `midway` and six more), so that no two in sight are the same.

Each is 14 m long and 4.4 m wide along X, ground at 0, a skirt down to -0.7. No letters, no light strips on the ground.
"""
from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from ...nightlane.metal import AMBER, cubic
from .. import midway
from ..midway import BRONZE, DARK, GLOW, PAVE, SOIL, STONE, TEAK, base, leafage, pill, seat
from ..plazas import bush, lamp

PLANTS = {}                                             # by kind: what grows on an island, as the city's own plants: (part, x, y, z, yaw)
KIND = [None, None]


def plant(part, x, y, z, yaw): PLANTS[KIND[0]].append((part, round(x, 3), round(y, 3), round(z, 3), round(yaw % 360, 1)))


def tree(q, x, y, z, h, seed, spread=1.25):
    """A real tree or, in a tub, a tall shrub."""
    big = h >= 4.2; plant('meridian_next_linden' if big else 'mg39_v_quince', x, y, z-(.34 if big else .02), 137.*seed)
    if big: q.solid(x, y, z+1.2, .34, .34, 2.4)


def bed(q, x, y, z, size, seed):
    """Low plants in a bed, no closer than they need; in tubs the shrubs of the part itself."""
    if q is not KIND[1]: return bush(q, x, y, z, size, seed)
    if any((x-a)**2+(y-b)**2 < .3 for p, a, b, *_ in PLANTS[KIND[0]] if p[:7] == 'mg39_v_'): return
    r = Random(seed*7+3); plant('mg39_v_'+r.choice(('mallow', 'mallow', 'maiden', 'maiden', 'mat', 'clover', 'broom') if size > .4 else ('mat', 'clover', 'mallow', 'maiden')), x, y, z, r.uniform(0, 360))


midway.tree, midway.bush = tree, bed
frame = midway.frame

LEAF = (36, 36, 37)


def bloom(q, x, y, z, r, mat, rng, stem=.3):
    """One cut flower: a stem that leans, six petals round a small eye."""
    a = rng.uniform(0, tau); d = .28*stem; t = (x+d*cos(a), y+d*sin(a), z+stem); f = [(x-.004, y, z), (x+.004, y, z), t]; q.face(f, 36); q.face(f[::-1], 36)
    for k in range(6):
        b, c = tau*k/6, tau*(k+.8)/6; f = [t, (t[0]+r*cos(b), t[1]+r*sin(b), t[2]+.35*r), (t[0]+1.12*r*cos((b+c)/2), t[1]+1.12*r*sin((b+c)/2), t[2]+.3*r), (t[0]+r*cos(c), t[1]+r*sin(c), t[2]+.35*r)]; q.face(f, mat); q.face([(u, v, w-.002) for u, v, w in f[::-1]], mat)


def tub(q, x, y, z, r, seed, high=.5, n=5, size=.42):
    """A round stone tub with shrubs."""
    t = q.moved(x, y, z); t.lathe([(0, r*.76), (.04, r*.79), (high-.06, r), (high, r), (high+.01, r*.88), (high-.08, r*.85)], STONE, 26); t.drum(0, 0, high-.1, r*.86, r*.86, .04, SOIL, 24); t.solid(0, 0, high/2, r*1.7, r*1.7, high)
    for i in range(n): bush(t, .5*r*cos(2.1*i), .5*r*sin(2.1*i), high-.09, size, seed+i)


def oldtree(q):
    """One spreading tree in a round bed, a bench all the way round it, two low beds at the ends."""
    z = base(q); C = lambda off, h: [((1.12-off)*cos(tau*i/32), (1.12-off)*sin(tau*i/32), h) for i in range(32)]
    frame(q, C, z, .42, 71, .42)
    tree(q, 0, 0, z+.36, 7., 5)
    for i in range(12):                                 # the bench: twelve slatted sections in a ring
        a, b = tau*(i+.03)/12, tau*(i+.97)/12
        if i in (2, 8): continue
        for r in (1.3, 1.43, 1.56, 1.69): q.loft([[(p*cos(t), p*sin(t), h) for p, h in ((r, z+.43), (r+.112, z+.43), (r+.112, z+.475), (r, z+.475))] for t in (a, (a+b)/2, b)], TEAK)
        for t in (a+.05, b-.05): g = q.moved(1.55*cos(t), 1.55*sin(t), z, 360*t/tau); g.box(0, 0, .21, .44, .05, .42, DARK, cut=.015)
        t = (a+b)/2; q.moved(1.55*cos(t), 1.55*sin(t), z, 360*t/tau).solid(0, 0, .23, .5, .78, .46)
    for s in (-1, 1):
        O = lambda off, h, s=s: [(s*4.35+p[0], p[1], h) for p in pill(2.7-2*off, 1.9-2*off, 0, 9)]; frame(q, O, z, .3, 73+s, .62); lamp(q, s*2.55, -s*1.45, z, 1.0, s > 0)


def grove(q):
    """Two long beds, set off against each other, a linden in each, and a way between them with two facing benches."""
    z = base(q)
    for s in (-1, 1):
        O = lambda off, h, s=s: [(s*2.35+p[0], s*.98+p[1], h) for p in pill(7.6-2*off, 1.3-2*off, 0, 9)]; frame(q, O, z, .3, 81+s, .7, gap=.5); tree(q, s*3.4, s*.98, z+.26, 6., 41+s)
        for x in (s*.3, s*1.5): plant('mg39_v_quince' if x*s < 1 else 'mg39_v_broom', x, s*.98, z+.22, 71*x)
    seat(q, -3.5, .95, z, 2.6, 0., True); seat(q, 3.5, -.95, z, 2.6, 180., True)
    for s in (-1, 1): lamp(q, s*5.6, -s*.75, z, 1.0, s > 0)


def bowls(q):
    """Water that spills from bowl to bowl down four stone steps into a pebbled bed, and sword reeds behind."""
    z = base(q); P = lambda l, w, h: pill(l, w, h, 14, .2, .1)
    q.loft([P(11.6, 2.5, z-.02), P(11.6, 2.5, z+.26), P(11.54, 2.44, z+.29), P(11., 1.9, z+.29), P(10.96, 1.86, z+.08)], STONE, False, False); q.face(P(11., 1.9, z+.13), DARK); q.face(P(11., 1.88, z+.17), 48); q.loft([P(11.6, 2.5, z), P(11.6, 2.5, z+.29)], -1, True, True); rng = Random(6)
    for i in range(150):                                # pebbles that just break the surface
        x, y = rng.uniform(-5.1, 5.5), .1+rng.uniform(-.86, .86); r = rng.uniform(.05, .13)
        if abs(x-.2) < 4.6 or abs(y-.1) < .5: q.moved(x, y, z+.13, rng.uniform(0, 360)).drum(0, 0, r*.25, r*1.3, r, r*.6, (STONE, 50, 15, 50)[i % 4], 7)
    for i in range(4):
        x = -3.4+2.05*i; h = 1.5-.34*i; r = .78+.05*i; g = q.moved(x, .1+.12*(-1)**i, z+.1); g.lathe([(0, .3), (.05, .32), (h-.42, .2+.03*i), (h-.38, .26)], STONE, 22)
        g.lathe([(h-.4, .12), (h-.36, .3), (h-.2, r*.82), (h-.03, r), (h, r-.02), (h-.02, r-.07), (h-.16, r*.74), (h-.3, .3), (h-.32, .02)], 21 if i % 2 else BRONZE, 34); g.face([((r-.09)*cos(tau*k/34), (r-.09)*sin(tau*k/34), h-.045) for k in range(34)], 48); g.solid(0, 0, h/2, r*1.5, r*1.5, h)
        a = [(r-.04, h-.03), (r+.06, h-.05), (r+.16, h-.2), (r+.2, .06)] if i < 3 else [(r-.04, h-.03), (r+.05, h-.05), (r+.11, h-.16), (r+.13, .06)]
        for (u0, w0), (u1, w1) in zip(a, a[1:]): f = [(u0, -.13, w0), (u1, -.1, w1), (u1, .1, w1), (u0, .13, w0)]; g.face(f, 49); g.face(f[::-1], 49)
    for x, y in ((-5., .5), (-4.7, -.3), (-2.3, .75), (-.4, -.62), (1.7, .78), (4.6, .3), (4.9, -.35), (4.2, .72)):
        for _ in range(20): a = rng.uniform(0, tau); d = .2*rng.random()**.5; h = rng.uniform(.6, 1.5); p = (x+d*cos(a), y+d*sin(a), z+.12); t = (p[0]+.2*h*cos(a), p[1]+.2*h*sin(a), p[2]+h); f = [(p[0]-.016, p[1], p[2]), (p[0]+.016, p[1], p[2]), t]; m = 37 if rng.random() < .5 else 36; q.face(f, m); q.face(f[::-1], m)
    seat(q, -1.6, -1.62, z, 2.8, 180.); seat(q, 2.9, -1.62, z, 2.2, 180.)
    for x in (-5.4, .75): lamp(q, x, -1.62, z, 1.0, x < 0)


def vine(q, x, y, z, r, seed, n):
    """Broad leaves in a loose clump, hanging, each folded along its middle."""
    rng = Random(seed)
    for i in range(n):
        a = i*2.39996+rng.uniform(-.4, .4); d = r*rng.random()**.5; c, s = cos(a), sin(a); p = (x+d*c, y+d*s, z+rng.uniform(-.1, .1)); l = rng.uniform(.17, .28); w = l*.42; h = -rng.uniform(.15, .7); m = LEAF[i % 3]
        t = (p[0]+l*c, p[1]+l*s, p[2]+l*h); e = (p[0]+.42*l*c, p[1]+.42*l*s, p[2]+.42*l*h-.02); u, v = (e[0]-w*s, e[1]+w*c, e[2]+.03), (e[0]+w*s, e[1]-w*c, e[2]+.03)
        for f in ((p, e, u), (u, e, t), (p, v, e), (v, t, e)): q.face(f, m); q.face(f[::-1], m)


def tunnel(q):
    """Hoops grown over from end to end; one walks through under leaves, past two hanging benches."""
    z = base(q); E = []
    for i in range(8):
        x = -5.25+1.5*i; h = 2.95+.2*sin(1.7*i); w = [(x, 1.5*cos(pi*k/18), z+.05+h*sin(pi*k/18)**.8) for k in range(19)]; E.append(w); q.cable(w, .065, BRONZE, 8)
        for s in (-1, 1): q.drum(x, 1.5*s, z+.04, .15, .15, .08, DARK, 12); q.solid(x, 1.48*s, z+1., .14, .14, 2.)
    for k in (4, 7, 9, 11, 14): q.cable([w[k] for w in E], .03, BRONZE, 6)
    rng = Random(31)
    for i in range(7):
        for k in range(1, 18):
            for j in range(2):
                thick = .55+.45*sin(.9*i+.5*k+j)
                if k in (1, 2, 16, 17) and thick < .55: continue
                side = k < 5 or k > 13; t = (.04*j if i < 6 or j < 1 else .98) if side else (j+rng.uniform(.2, .8))/2; p = [E[i][k][c]*(1-t)+E[i+1][k][c]*t for c in range(3)]; vine(q, p[0], p[1]*1.03, p[2]+.05, .2 if side else .4+.2*thick, 3000+100*i+3*k+j, 9 if side else 29)
                if thick > .72 and k > 3 and k < 15:
                    for _ in range(3): bloom(q, p[0]+rng.uniform(-.25, .25), p[1]+rng.uniform(-.2, .2), p[2]-.16, .055, (24, 49, 24)[(i+k) % 3], rng, -.14)
    for x, s in ((-1.5, 1), (2.9, -1)):                 # the hanging benches
        g = q.moved(x, .62*s, z, 0 if s > 0 else 180); [g.box(0, -.2+.13*j, .47, 1.5, .115, .035, TEAK, cut=.01) for j in range(4)]; [g.box(0, .27+.03*j, .6+.14*j, 1.5, .03, .11, TEAK, cut=.01) for j in range(3)]; g.solid(0, 0, .3, 1.5, .5, .5)
        for u in (-.7, .7): g.cable([(u, -.22, .49), (u, .02, 2.5)], .012, 7, 5); g.cable([(u, .32, .9), (u, .02, 2.5)], .012, 7, 5); g.box(u, .02, .44, .05, .6, .04, 1)
    for i in (2, 5): p = E[i][9]; q.cable([p, (p[0], p[1], p[2]-.42)], .01, 1, 4); g = q.moved(p[0], p[1], p[2]-.7); g.lathe([(0, .06), (.03, .13), (.15, .17), (.25, .12), (.28, .05)], GLOW, 14); g.lathe([(.28, .055), (.33, .02)], BRONZE, 10)
    q.fixture("lamp", (-2.25, 0., z+2.2), (0., 0., -1.), (.5, .3), 800, 5., AMBER)
    for i in (1, 3, 4, 6):                              # shrubs at the feet
        x = -5.25+1.5*i; plant('mg39_v_mallow' if i % 2 else 'mg39_v_maiden', x+.35, 1.72*(-1)**i, z, 77*i); q.moved(x+.35, 1.72*(-1)**i, z).drum(0, 0, .012, .34, .3, .024, SOIL, 14)
    for s in (-1, 1): tub(q, s*6.0, -.6*s, z, .42, 330+s, .42, 4, .34)


def awning(q, x0, x1, y0, y1, h0, h1, mats, scallop=.16):
    """A cloth in stripes from the high edge y1 to the low edge y0, with a hanging border, seen from both sides."""
    n = 12
    for i in range(n):
        a, b = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n; m = mats[i % len(mats)]; s = [[(x, y1+(y0-y1)*t, h1+(h0-h1)*t-.16*4*t*(1-t)*.5) for x in (a, b)] for t in (0, .25, .5, .75, 1.)]
        for p, r in zip(s, s[1:]): f = [p[0], p[1], r[1], r[0]]; q.face(f[::-1], m); q.face([(u, v, w-.01) for u, v, w in f], m)
        c = (a+b)/2; f = [(a, y0, h0), (b, y0, h0), (b, y0-.01, h0-scallop*.7), (c, y0-.015, h0-scallop), (a, y0-.01, h0-scallop*.7)]; q.face(f, m); q.face(f[::-1], m)


def tea(q):
    """A tea kiosk: a round-backed counter under a shell roof, copper urns, shelves of cups, stools on the street's side, two small tables."""
    z = base(q, floor=32); rng = Random(17); k = q.moved(-2.6, .1, z)
    arc = lambda r, a0, a1, n=16: [(r*cos(a0+(a1-a0)*i/n), .62*r*sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
    front = arc(1.95, -pi+.25, -.25); back = arc(1.9, .35, pi-.35)
    for (x0, y0), (x1, y1) in zip(front, front[1:]):    # the counter: upright boards, a stone top that overhangs
        for t in (0, .5): u0, v0, u1, v1 = x0+(x1-x0)*t, y0+(y1-y0)*t, x0+(x1-x0)*(t+.47), y0+(y1-y0)*(t+.47); q0 = [(u0, v0), (u1, v1), (u1*.93, v1*.93), (u0*.93, v0*.93)]; k.loft([[(a, b, h) for a, b in q0] for h in (.08, .98)], 39)
        k.loft([[(x0*f, y0*f, h) for f, h in ((1.1, .98), (.8, .98), (.8, 1.04), (1.1, 1.04))], [(x1*f, y1*f, h) for f, h in ((1.1, .98), (.8, .98), (.8, 1.04), (1.1, 1.04))]], STONE); k.solid((x0+x1)/2, (y0+y1)/2, .5, .5, .4, 1.04)
    for (x0, y0), (x1, y1) in zip(back, back[1:]):      # behind: shelves
        k.loft([[(x0, y0, h), (x1, y1, h), (x1*.97, y1*.97, h), (x0*.97, y0*.97, h)] for h in (.0, 2.3)], 22)
        for h in (.95, 1.4, 1.85): k.loft([[(x0*.97, y0*.97, h), (x1*.97, y1*.97, h), (x1*.8, y1*.8, h), (x0*.8, y0*.8, h)], [(x0*.97, y0*.97, h+.03), (x1*.97, y1*.97, h+.03), (x1*.8, y1*.8, h+.03), (x0*.8, y0*.8, h+.03)]], TEAK)
        for h in (.98, 1.43, 1.88):
            for t in (.25, .75): m = rng.choice((49, 39, 21, 49, 41, 38)); r = rng.uniform(.04, .07); g = k.moved((x0+(x1-x0)*t)*.88, (y0+(y1-y0)*t)*.88, h); g.lathe([(0, r*.7), (.02, r*.8), (r*1.5, r), (r*1.6, r*.9)] if rng.random() < .6 else [(0, r), (.16, r), (.2, r*.5), (.25, r*.5)], m, 10)
    k.solid(0, 1.1, 1.2, 3., .3, 2.4)
    for x, y, h in ((-.75, -.86, 1.04), (.1, -.98, 1.04)): g = k.moved(x, y, h); g.lathe([(0, .11), (.03, .12), (.06, .08), (.12, .16), (.34, .18), (.44, .13), (.47, .14), (.5, .05), (.56, .03), (.58, .05), (.62, .02)], 21, 20); g.beam((0, -.17, .16), (0, -.27, .16), .025, BRONZE, n=6)
    g = k.moved(.85, -.88, 1.04); g.lathe([(0, .17), (.02, .19), (.03, .17)], TEAK, 18); [g.moved(.1*cos(2.1*i), .1*sin(2.1*i), .03).lathe([(0, .025), (.05, .04), (.055, .035)], 49, 9) for i in range(4)]
    for x in (-1.75, 1.75): k.beam((x, .3, 0), (x*.98, .1, 2.62), .09, BRONZE, .055, 8)
    top = [[(r*2.45*cos(tau*i/36), r*1.9*sin(tau*i/36)-.15, 2.62+.62*(1-r**2.2)+.1*r*sin(tau*i/36)) for i in range(36)] for r in (1., .92, .7, .4, .12)]    # the shell of the roof with its wooden inside
    k.loft(top, 20, False, False); k.face(top[-1], 20); low = [[(x, y, h-.06) for x, y, h in s] for s in top]; k.loft([s[::-1] for s in low], TEAK, False, False); k.face(low[-1][::-1], TEAK); k.loft([low[0], top[0]], BRONZE, False, False); k.moved(0, -.15, 3.22).lathe([(0, .16), (.16, .14), (.2, .24), (.24, .05)], 20, 14)
    for x in (-.9, 0, .9): k.cable([(x, -.55, 3.1), (x, -.55, 2.5)], .008, 1, 4); g = k.moved(x, -.55, 2.3); g.lathe([(0, .05), (.03, .11), (.12, .12), (.2, .04)], GLOW, 12)
    q.fixture("lamp", (-2.6, -.6, z+2.25), (0., 0., -1.), (.6, .4), 1100, 6., AMBER)
    for i in range(4): a = -pi+.62+.63*i; s = k.moved(2.46*cos(a), .62*2.46*sin(a)-.11); s.lathe([(0, .19), (.03, .19), (.06, .05), (.62, .045), (.66, .16)], DARK, 14); s.lathe([(.66, .17), (.69, .185), (.73, .17), (.735, .08)], TEAK, 18); s.solid(0, 0, .36, .3, .3, .72)
    for i, (x, y) in enumerate(((1.7, -.35), (3.95, .4))):
        g = q.moved(x, y, z); g.lathe([(0, .26), (.03, .26), (.06, .05), (.68, .045), (.7, .18)], DARK, 16); g.lathe([(.7, .4), (.71, .41), (.74, .41), (.75, .39)], (39, 21)[i], 26); g.solid(0, 0, .38, .6, .6, .75); [g.moved(.2*cos(3*j+i), .2*sin(3*j+i), .75).lathe([(0, .025), (.05, .04), (.055, .035)], 49, 9) for j in range(2)]
        for j in range(3): a = tau*j/3+.8*i; s = g.moved(.72*cos(a), .72*sin(a)); s.lathe([(0, .16), (.03, .16), (.07, .06), (.39, .07), (.42, .18)], DARK, 14); s.lathe([(.42, .19), (.45, .2), (.48, .18), (.485, .1)], TEAK, 16); s.solid(0, 0, .24, .32, .32, .48)
    p = q.moved(1.75, 1.2, z); p.beam((0, 0, 0), (0, 0, 2.7), .06, BRONZE, n=8); p.solid(0, 0, 1.3, .15, .15, 2.6)     # a sail over the first table
    for f in ([(0, 0, 2.7), (-1.5, -2.2, 2.35), (1.35, -2.35, 2.5)],): p.face(f, 24); p.face([(x, y, h-.012) for x, y, h in f[::-1]], 24)
    for u, v in ((-1.5, -2.2), (1.35, -2.35)): p.cable([(u, v, 2.35 if u < 0 else 2.5), (u*1.12, v*1.12, .02)], .012, 7, 5)
    tub(q, 5.85, -.5, z, .45, 61); tree(q, 5.85, -.5, z+.42, 3.2, 63, .85); tub(q, -5.9, .5, z, .42, 67, .42, 5, .36)


def flowers(q):
    """A flower stand: stepped racks of buckets under a striped cloth, a potting bench, a handcart with the day's last pots."""
    z = base(q); rng = Random(23); MIX = (49, 38, 41, 21, 49, 38, 41, 49)
    for x in (-4.9, -1.9, 1.1): q.beam((x, 1.15, z), (x, 1.15, z+2.75), .07, 1, n=8); q.beam((x, -1.05, z), (x, -1.05, z+2.3), .06, 1, n=8); q.cable([(x, 1.15, z+2.75), (x, .1, z+2.62), (x, -1.45, z+2.28)], .03, 1, 6); [q.solid(x, y, z+1.1, .12, .12, 2.2) for y in (1.15, -1.05)]
    awning(q, -5.2, 1.4, z*0-1.5, 1.35, z+2.3, z+2.8, (24, 38)); q.cable([(-5.1, -.4, z+2.38), (-3.4, -.4, z+2.25), (-1.9, -.4, z+2.4), (-.4, -.4, z+2.25), (1.2, -.4, z+2.38)], .01, 1, 4)
    for x in (-3.4, -.4): g = q.moved(x, -.4, z+1.98); g.lathe([(0, .05), (.03, .12), (.14, .14), (.24, .04)], GLOW, 12)
    q.fixture("lamp", (-1.9, -.3, z+2.1), (0., 0., -1.), (1.2, .4), 1100, 6., AMBER)
    for j, (y, h) in enumerate(((-.62, .18), (-.12, .46), (.38, .76))):
        q.box(-1.9, y, z+h-.03, 5.8, .46, .04, TEAK, cut=.01); [q.box(x, y, z+h/2-.03, .06, .4, h, 35) for x in (-4.7, -2.8, -1., .9)]; q.solid(-1.9, y, z+h/2, 5.8, .46, h); x = -4.55
        while x < .8:
            r = rng.uniform(.13, .19); hh = rng.uniform(.24, .36); g = q.moved(x, y+rng.uniform(-.04, .04), z+h-.01); g.lathe([(0, r*.78), (hh, r), (hh+.012, r*1.04), (hh+.012, r*.93), (hh-.05, r*.9)], rng.choice((7, 7, 1, 21, 39)), 13); g.drum(0, 0, hh-.06, r*.88, r*.88, .01, 36, 10); m = MIX[int(rng.random()*8)]; tall = rng.uniform(.2, .42)
            for _ in range(15): a = rng.uniform(0, tau); d = r*.8*rng.random()**.5; bloom(g, d*cos(a), d*sin(a), hh-.05, rng.uniform(.06, .1), m, rng, tall*rng.uniform(.8, 1.2))
            leafage(g, 0, 0, hh+.03, r*.95, int(x*97+j*7) % 9973, 20); x += r*2+rng.uniform(.03, .12)
    b = q.moved(2.75, .75, z); b.box(0, 0, .86, 2., .7, .06, TEAK, cut=.02); [b.box(u, 0, .43, .08, .6, .82, 1) for u in (-.9, .9)]; b.box(0, 0, .25, 1.8, .55, .03, 35); b.solid(0, 0, .45, 2., .7, .9)     # the potting bench
    for i in range(6): g = b.moved(-.8+.18*i, .12+.05*(i % 2), .89); r = .075; [g.lathe([(.05*k, r*.7), (.05*k+.13, r), (.05*k+.14, r*.85)], 22 if i % 3 else 21, 11) for k in range(1+i % 3)]
    b.moved(.55, 0, .89).lathe([(0, .16), (.03, .17), (.1, .22), (.11, .2), (.04, .14)], 7, 18); b.moved(.55, 0, .93).drum(0, 0, 0, .16, .16, .02, SOIL, 14); g = b.moved(.1, -.18, .89, 25.); g.box(0, 0, .02, .28, .03, .025, TEAK); g.box(.2, 0, .02, .13, .07, .012, 7)
    c = q.moved(4.75, -.45, z, 12.)                     # the handcart
    c.box(0, 0, .52, 1.5, .8, .06, TEAK, cut=.015); [c.box(0, s*.4, .66, 1.5, .03, .22, 39) for s in (-1, 1)]; c.box(-.74, 0, .66, .03, .8, .22, 39); c.solid(0, 0, .45, 1.5, .85, .8)
    for s in (-1, 1): w = c.moved(-.2, s*.49, .36).elevation(); w.ring(0, 0, 0, .36, .36, .045, .05, 1, 26); w.drum(0, 0, 0, .06, .06, .09, BRONZE, 10); [w.beam((0, 0, 0), (.33*cos(tau*i/8), .33*sin(tau*i/8), 0), .018, BRONZE, n=5) for i in range(8)]; c.beam((.7, s*.3, .5), (1.35, s*.27, .82), .04, TEAK, n=6); c.beam((.55, s*.3, .5), (.6, s*.3, 0), .04, 1, n=6)
    c.beam((1.35, -.27, .82), (1.35, .27, .82), .035, TEAK, n=6)
    for i in range(8): g = c.moved(-.56+.36*(i % 4), -.2+.4*(i//4), .55); g.lathe([(0, .09), (.17, .13), (.18, .11)], 22, 12); leafage(g, 0, 0, .28, .17, 600+i, 26); [bloom(g, rng.uniform(-.08, .08), rng.uniform(-.08, .08), .2, .05, MIX[i], rng, .2) for _ in range(7)]
    tub(q, -5.95, -.1, z, .42, 91, .42, 5, .4); lamp(q, 3.6, -1.6, z, 1.0, True); tub(q, 6.05, .75, z, .33, 95, .36, 3, .3)


def arbour2(q):
    """The arbour with its cloths in other colours."""
    face = q.face; swap = {24: 39, 39: 38, 41: 24, 40: 38}; q.face = lambda p, m, *r: face(p, swap.get(m, m), *r); midway.arbour(q); q.face = face


SETTS, UP, HALF_A, SIDE = 32, .035, 7.6, 2.8          # the flush surround: its paving, how far it stands over the road, half its length and width
NOSE, TIP, STEP = 3., .62, 17.                       # the point at a free end, half the width of the road's brown strip, the distance of two linked islands


def surround(q):
    """A flush band of setts round the kerb, inside the avenue's yellow lines, with a bronze line in it."""
    L, W = 2*HALF_A, 2*SIDE
    q.loft([pill(L, W, -.35), pill(L, W, .015), pill(L-.08, W-.08, UP)], STONE, False, False); q.loft([pill(L-.08, W-.08, UP), pill(L-.5, W-.5, UP)], STONE, False, False)
    q.loft([pill(L-.5, W-.5, UP), pill(L-.62, W-.62, UP)], BRONZE, False, False); q.loft([pill(L-.62, W-.62, UP), pill(13.94, 4.34, UP)], SETTS, False, False)


def bow(y):
    """How far the surround's round end reaches at a distance y from the axis."""
    return HALF_A-1.25*SIDE*(1-max(0., 1-(y/SIDE)**2)**.5)


def point(q):
    """The surround's tapered end: it takes up the brown strip of the avenue. It belongs to an island's own origin, beyond x = 7.6."""
    n = 28; Y = [SIDE*.995*sin(pi*(i/n-.5)) for i in range(n+1)]; tip = HALF_A+NOSE; root = bow(SIDE*.995)

    def far(y):
        t = min(1., max(0., (SIDE*.995-abs(y))/(SIDE*.995-TIP))); return max(bow(y)+.002, root+(tip-root)*(t*t*(3-2*t)*.55+.45*t))
    for a, b in zip(Y, Y[1:]):
        near, out = (bow(a), bow(b)), (far(a), far(b)); k = lambda i, d: out[i]-min(d, out[i]-near[i])
        q.face([(near[0], a, UP), (out[0], a, UP), (out[1], b, UP), (near[1], b, UP)], SETTS)
        q.face([(out[0], a, UP), (out[0]+.03, a, -.35), (out[1]+.03, b, -.35), (out[1], b, UP)], STONE)
        for d0, d1, m in ((.24, 0., STONE), (.30, .24, BRONZE)): q.face([(k(0, d0), a, UP+.003), (k(0, d1), a, UP+.003), (k(1, d1), b, UP+.003), (k(1, d0), b, UP+.003)], m)


def link(q):
    """The surround from one island to the next, 17 m on along x."""
    n = 28; Y = [SIDE*.995*sin(pi*(i/n-.5)) for i in range(n+1)]
    for a, b in zip(Y, Y[1:]): q.face([(bow(a), a, UP), (STEP-bow(a), a, UP), (STEP-bow(b), b, UP), (bow(b), b, UP)], SETTS)
    x0, x1 = bow(SIDE*.995), STEP-bow(SIDE*.995)
    for s in (-1, 1):
        y = s*SIDE*.995; f = [(x0, y, -.35), (x1, y, -.35), (x1, y, UP), (x0, y, UP)]; q.face(f if s < 0 else f[::-1], STONE)
        for u, w, m in ((.0, .22, STONE), (.22, .28, BRONZE)): g = [(x0, y-s*u, UP+.003), (x1, y-s*u, UP+.003), (x1, y-s*w, UP+.003), (x0, y-s*w, UP+.003)]; q.face(g if s < 0 else g[::-1], m)


def grown(kind, make):
    def run(q):
        KIND[:] = kind, q; PLANTS[kind] = []; make(q)
        if kind not in ('isle_point', 'isle_link'): surround(q)
    return run


PARTS = {'isle_'+k: grown('isle_'+k, f) for k, f in dict(garden=midway.garden, oldtree=oldtree, grove=grove, water=midway.water, bowls=bowls, arbour=midway.arbour, arbour2=arbour2, tunnel=tunnel, games=midway.games, tea=tea, flowers=flowers, works=midway.works, point=point, link=link).items()}
