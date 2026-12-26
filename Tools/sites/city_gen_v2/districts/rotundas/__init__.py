"""Round houses that take the place of the 48 equal drum towers: the old round lobby, its doors and its plinth stay (up to CUT), the form above is new.

All forms stay inside the plan of the old tower (radius 14.9 m), so neighbours, streets and walks are not touched. Two of the 48 carry
footbridges at the fifth floor: those keep the old form.
"""
from __future__ import annotations

import math

import numpy as np

from .. import offices as o
from ..offices import (RECESS, IRON, RIB, SLATE, BLUE, CHALK, TRIM, TITAN, PANEL, PAINTED, LIT, DECK_MATT, LIGHT, TEAL, BRONZE, TEAK, CLEAR, SAND,
                       PLASTER, LEAF, GLASS, CONCRETE, LIMESTONE, even, normals, inset, at, cap, slab, fin, storey, rail, glow, bush, planter, plant, panels)

HOST = "cdi_cylindrical_atrium_tower_32m"
CUT, DECK = 8.9, 9.1
RIM = 14.9


def polar(f, n=48, fine=720, turn=0., cx=0., cy=0.):
    """An outline from a radius that depends on the angle; n points at equal distance."""
    t = np.arange(fine)/fine*math.tau; r = np.array([f(a) for a in t]); return even(np.stack([cx+r*np.cos(t+turn), cy+r*np.sin(t+turn)], 1), n)


def disc(r, n=48, cx=0., cy=0., turn=0.): return polar(lambda a: r, n, 360, turn, cx, cy)


def base(m, wall=LIMESTONE, r=RIM):
    """The deck over the old lobby: a deep coping with a shadow gap under it, paving and a low rail."""
    p = disc(r, 72); slab(m, p, DECK-.5, DECK+.02, wall, DECK_MATT, solid=True); q = inset(p, .32)
    m.band(at(inset(p, .3), DECK-.85), at(inset(p, .3), DECK-.5), RECESS)
    m.band(at(p, DECK), at(p, DECK+.42), wall); m.band(at(q[::-1], DECK), at(q[::-1], DECK+.42), wall)
    for i in range(72): m.face([(*p[i-1], DECK+.42), (*p[i], DECK+.42), (*q[i], DECK+.42), (*q[i-1], DECK+.42)], wall)
    rail(m, inset(p, .1), DECK+.4, high=.75, step=4); return p


def closed(n, a, b, k=2): return {i for i in range(n) if (i*a+b) % 11 < k}
def lights(n, a, b, k=17): return {i for i in range(n) if (i*a+b) % k == 0}


def lean(m, p, q, n0, n1, z0, z1, depth, width, mat, back=.1):
    """An upright blade that follows a turning wall: its foot at p, its head at q."""
    rings = []
    for x, n, z in ((p, n0, z0), (q, n1, z1)): t = np.array([-n[1], n[0]])*width*.5; a, b = x-n*back, x+n*depth; rings.append([(*(a-t), z), (*(b-t), z), (*(b+t), z), (*(a+t), z)])
    m.loft(rings, mat)


def twist(m):
    """TREFOIL: three rounded lobes that turn a third of the way round while they rise; a slim shade blade on every bay line. 62 m."""
    base(m, CHALK); h, floors, n = 3.6, 14, 54; z = DECK
    def plan(f):
        t = f/floors; k = (13.7-2.6*t**1.6)/1.135; a = np.arange(720)/720*math.tau; r = k*(1+.135*np.cos(3*a))
        return even(np.stack([r*np.cos(a), r*np.sin(a)], 1), n)@np.array([[math.cos(1.05*t), math.sin(1.05*t)], [-math.sin(1.05*t), math.cos(1.05*t)]])
    for f in range(floors):
        p, q = plan(f), plan(f+1); hall = f == 9
        if hall:                                        # an open garden floor breaks the shaft
            slab(m, p, z-.1, z+.22, LIGHT, TEAK); rail(m, p, z+.2, step=2); glow(m, q, z+h-.1, 1., .3)
            for i in range(0, n, 9): m.beam((*inset(p, 1.6)[i], z), (*inset(q, 1.6)[i], z+h), .34, LIGHT, n=8)
            m.drum(0, 0, z+h/2, 5.2, 5.2, h, GLASS, 24)
            for i in range(2, n, 11): planter(m, p, i, i+6, z+.22, 300+i)
        else:
            storey(m, p, z+.1, h, wall=LIGHT, sill=.42, head=.4, deep=.38, blind=closed(n, 7, f*3, 1), blind_mat=PLASTER, lit=lights(n, 13, f*5), slope=q); N, M = normals(p), normals(q)
            for i in range(n): lean(m, p[i], q[i], N[i], M[i], z+.25, z+h-.05, .5, .15, BRONZE if i % 9 == 0 else CHALK)
        z += h
    p = plan(floors); slab(m, inset(p, -.25), z-.05, z+.3, LIGHT, DECK_MATT, solid=True); z += .3
    N = normals(p)
    for i in range(n): fin(m, inset(p, .5)[i], N[i], z, z+1.3+2.4*(.5+.5*math.cos(math.tau*3*i/n)), .4, .14, CHALK)
    plant(m, z, 0, 0, 6., 5., 2.6)
    for i in (4, 22, 40): planter(m, inset(p, 1.2), i, i+6, z, 330+i)


def stack(m):
    """STACKED DISCS: four round blocks, each smaller and pushed to another side; planted decks where one steps back behind the other. 46 m."""
    base(m, SAND); z = DECK; h = 3.5
    for k, (r, cx, cy, floors) in enumerate(((13.6, 0., 0., 2), (11.4, 1.9, .9, 3), (9.3, -1.7, -1.3, 3), (6.8, .7, 1.6, 2))):
        n = [54, 46, 38, 28][k]; p = disc(r, n, cx, cy); wall = [SAND, LIGHT, PLASTER, LIGHT][k]
        for f in range(floors):
            storey(m, p, z+.15, h, wall=wall, sill=.8 if k % 2 == 0 else .5, head=.45, deep=.55, fins=1 if k % 2 else 0, fin_mat=TEAK, fin_depth=.3, blind=closed(n, 5, k+2*f, 3 if k == 0 else 2), blind_mat=[PLASTER, SAND, LIGHT, SAND][k], lit=lights(n, 11, f*7+k)); z += h
        z += .1; q = inset(p, -.55); slab(m, q, z-.2, z+.16, LIGHT, DECK_MATT, solid=True); glow(m, q, z-.24, .25); z += .16
        rail(m, inset(q, .05), z-.02, mat=BRONZE, step=3)
        if k < 3:
            c = np.array([((11.4, 1.9, .9), (9.3, -1.7, -1.3), (6.8, .7, 1.6))[k][1]-cx, ((11.4, 1.9, .9), (9.3, -1.7, -1.3), (6.8, .7, 1.6))[k][2]-cy]); away = np.argsort((q-q.mean(0))@c)[:n//3]
            for i in sorted(away)[::1]:
                if i % 7 == 0: planter(m, q, i, i+5, z, 400+20*k+i)
        else:
            plant(m, z, cx-.8, cy, 4., 3.4, 2.3); panels(m, z, cx+2.6, cy-1.6, 1, 2)


def prism(m):
    """CRYSTAL: six flat faces that lean out to the middle and in again to a slanting crown; every second corner is a solid pier. 74 m."""
    base(m, CHALK); h, floors, n = 3.65, 17, 48; z = DECK
    def plan(t):
        a = 10.9+2.4*math.sin(math.pi*min(1., .16+t*.86))-1.3*t; c = [(a*1.06*math.cos(math.tau*(i+.5)/6), a*1.06*math.sin(math.tau*(i+.5)/6)) for i in range(6)]; q = []
        for i in range(6): u, v = np.array(c[i]), np.array(c[(i+1) % 6]); q += [u+(v-u)*(j/8) for j in range(8)]
        return np.array(q)
    pier = {i for i in range(n) if i % 16 in (0, 1)}
    for f in range(floors):
        p, q = plan(f/floors), plan((f+1)/floors); belt = f in (5, 11)
        storey(m, p, z+.1, h, wall=TITAN if belt else CHALK, sill=.3 if not belt else 1.5, head=.3, deep=.26, fins=2, fin_mat=TITAN, fin_depth=.34, blind=pier | closed(n, 7, 5*f, 1), blind_mat=LIGHT, lit=lights(n, 11, 5*f, 21), slope=q)
        if belt: glow(m, inset(p, -.02), z+.06, .02, .1)
        z += h
    p = plan(1.); slab(m, p, z-.05, z+.25, CHALK, DECK_MATT, solid=True); plant(m, z+.25, 0, 0, 6., 4.6, 2.5); N = normals(p)
    up = lambda x: 2.2+(x[0]*.8+x[1]*.35+10.)*.32
    for i in range(n): m.loft([[(*(p[i]+d), z), (*(p[(i+1) % n]+e), z), (*(p[(i+1) % n]+e), zz(p[(i+1) % n])), (*(p[i]+d), zz(p[i]))] for d, e in ((-N[i]*.18, -N[(i+1) % n]*.18), (N[i]*0, N[(i+1) % n]*0)) for zz in (lambda x: z+up(x),)], GLASS if i not in pier else LIGHT)
    for i in range(0, n, 2): fin(m, p[i], N[i], z-.2, z+up(p[i])+.25, .34, .16, TITAN)
    k = int(np.argmax([up(x) for x in p])); m.beam((*inset(p, .6)[k], z), (*inset(p, .6)[k], z+up(p[k])+8.5), .14, TITAN, n=6)


def sector(r0, r1, a0, a1, n):
    """A piece of a ring, as an outline of equal bays."""
    a = np.linspace(a0, a1, 60); q = np.vstack([np.stack([r1*np.cos(a), r1*np.sin(a)], 1), np.stack([r0*np.cos(a[::-1]), r0*np.sin(a[::-1])], 1)])
    full = np.vstack([np.linspace(q[i], q[(i+1) % len(q)], 9)[:-1] for i in range(len(q))]); return even(full, n)


def crescent(m):
    """CRESCENT: a ring of dwellings opened towards the street round a garden on the deck, falling in steps to both ends. 32 m."""
    base(m, SAND); h = 3.45; start = math.radians(-52); wide = math.radians(284/5)
    for k, floors in enumerate((3, 5, 6, 4, 2)):
        a0 = start+k*wide; p = sector(6.7, 13.9, a0+.012, a0+wide-.012, 26); z = DECK; wall = [PLASTER, LIGHT, PLASTER, SAND, PLASTER][k]
        for f in range(floors):
            storey(m, p, z+.1, h, wall=wall, sill=.8, head=.5, deep=.6, fins=2 if k % 2 else 0, fin_mat=TEAK, fin_depth=.22, blind=closed(26, 5, k+f, 3), blind_mat=[SAND, PLASTER, LIGHT, PLASTER, SAND][k], lit=lights(26, 7, 3*f+k, 15)); z += h
        slab(m, inset(p, -.14), z-.02, z+.24, LIMESTONE, DECK_MATT, solid=True); rail(m, p, z+.22, mat=BRONZE, high=.95, step=2)
        for i in (1, 8, 17): planter(m, p, i, i+4, z+.24, 500+31*k+i)
        if k == 2: plant(m, z+.24, *(p.mean(0)), 3.4, 3., 2.1)
        for f in range(1, floors):                      # small balconies to the garden
            c = (a0+wide*(.3 if f % 2 else .7)); x, y = 6.1*math.cos(c), 6.1*math.sin(c); b = m.moved(x, y, DECK+f*h+.12, yaw=math.degrees(c)+90); b.box(0, 0, 0, 2.6, 1.3, .14, CHALK); b.box(0, .62, .55, 2.6, .05, .95, BRONZE)
    for i, (x, y) in enumerate(((-1.5, 1.), (1.8, 2.6), (2.4, -1.7), (-2.6, -2.8), (.2, -5.4), (3.4, -7.8))): bush(m, x, y, DECK, 1.1+.35*(i % 3), 540+i)
    m.box(.4, -8., DECK+.05, 1.9, 11., .1, TEAK)


def holder(m):
    """GASHOLDER: a tall ring of iron columns from the harbour's first years; workshops below, a banded tank turned into dwellings hangs in it. 40 m."""
    base(m, CONCRETE); z = DECK; n = 48; top = DECK+29.5; ring = disc(14.1, 12, turn=math.pi/12)
    p = disc(11.9, n)
    for f in range(2): storey(m, p, z+.1, 4., wall=CONCRETE, sill=1.1, head=.7, deep=.5, blind=closed(n, 5, 4*f, 4), blind_mat=PAINTED, lit=lights(n, 7, f, 13)); z += 4.
    slab(m, inset(p, -.2), z-.05, z+.3, IRON, DECK_MATT, solid=True); rail(m, inset(p, -.15), z+.28, step=3); glow(m, inset(p, -.2), z-.1, .3); z += 2.6
    c = disc(10.9, n); m.drum(0, 0, z-1.2, 7., 7., 2.5, RECESS, 32); slab(m, c, z-.3, z, IRON, IRON, solid=True)
    for f in range(4):                                  # the tank: plates between hoops, a strip of windows in every ring
        m.band(at(inset(c, -.12), z), at(inset(c, -.12), z+.3), BRONZE); m.band(at(c, z+.3), at(c, z+1.15), TEAL if f == 1 else PAINTED); q = inset(c, .22)
        for i in range(n):
            g = LIT if (i*11+f*5) % 19 == 0 else GLASS
            if (i+f*4) % 12 < 3: m.face([(*c[i-1], z+1.15), (*c[i], z+1.15), (*c[i], z+2.95), (*c[i-1], z+2.95)], TEAL if f == 1 else PAINTED); continue
            m.face([(*q[i-1], z+1.15), (*q[i], z+1.15), (*q[i], z+2.95), (*q[i-1], z+2.95)], g)
            m.face([(*c[i-1], z+1.15), (*c[i], z+1.15), (*q[i], z+1.15), (*q[i-1], z+1.15)], TRIM); m.face([(*q[i-1], z+2.95), (*q[i], z+2.95), (*c[i], z+2.95), (*c[i-1], z+2.95)], TRIM)
        for i in range(0, n, 2): fin(m, c[i], normals(c)[i], z+1.15, z+2.95, .02, .12, IRON, back=.24)
        m.band(at(c, z+2.95), at(c, z+3.7), TEAL if f == 1 else PAINTED); z += 3.7
    slab(m, inset(c, -.35), z, z+.3, BRONZE, DECK_MATT, solid=True); rail(m, inset(c, -.3), z+.28, step=3)
    for i in range(0, n, 12): planter(m, c, i, i+7, z+.3, 600+i)
    g = [disc(r, 24, 0, 0) for r in (5.2, 4.9, 3.6, 1.2)]; zz = [z+.3, z+1.7, z+3.2, z+3.9]                      # the glass cap: a winter garden
    m.loft([at(a, b) for a, b in zip(g, zz)], GLASS, True)
    for i in range(0, 24, 2):
        for j in range(3): m.beam((*g[j][i], zz[j]), (*g[j+1][i], zz[j+1]), .07, IRON, n=5)
    for i in range(12):                                 # the old frame
        x = ring[i]; m.box(*x, DECK+.5, .95, .95, 1., CONCRETE); m.beam((*x, DECK), (*x, top), .26, IRON, n=8); m.drum(*x, top+.25, .42, .42, .5, IRON, 10)
        for k, zz_ in enumerate((DECK+8.8, DECK+19., top-.3)):
            a, b = ring[i], ring[(i+1) % 12]; m.beam((*a, zz_), (*b, zz_), .15, IRON, n=6); m.beam((*a, zz_-1.1), (*b, zz_-1.1), .1, IRON, n=6)
            for s in (.25, .5, .75): c0 = a+(b-a)*s; m.beam((*c0, zz_-1.1), (*c0, zz_), .05, IRON, n=5)
        if i % 2 == 0:
            for lo, hi in ((DECK+8.8, DECK+17.9), (DECK+19., top-1.4)):
                a, b = ring[i], ring[(i+1) % 12]; m.beam((*a, lo), (*b, hi), .045, TITAN, n=5); m.beam((*b, lo), (*a, hi), .045, TITAN, n=5)
        if i % 3 == 0:
            for zz_ in (DECK+10.9, DECK+24.): u = x/np.linalg.norm(x); m.beam((*(u*10.8), zz_), (*x, zz_), .12, IRON, n=6)


def halves(m):
    """SPLIT DRUM: two half-discs slid along each other with a glazed street of stairs between them, one much higher. 45 and 66 m."""
    base(m, LIMESTONE); h = 3.55; pieces = []
    for s, floors, slide in ((1, 16, 1.5), (-1, 10, -1.9)):
        a = np.linspace(-math.pi/2, math.pi/2, 80); r = 12.6; q = np.stack([s*(1.25+(r-1.25)*np.cos(a)), s*r*np.sin(a)+slide], 1); full = np.vstack([np.linspace(q[i], q[(i+1) % 80], 7)[:-1] for i in range(79)]+[np.linspace(q[-1], q[0], 200)[:-1]]); n = 44; p = even(full, n)
        N = normals(p); flat = {i for i in range(n) if N[i][0]*s < -.7}; z = DECK
        for f in range(floors):
            storey(m, p, z+.1, h, wall=CHALK if s > 0 else TEAL if f < 1 else LIGHT, sill=.55 if s > 0 else .85, head=.4, deep=.45, fins=2, fin_mat=BRONZE if s > 0 else TEAK, fin_depth=.42 if s > 0 else .2, blind=flat | closed(n, 7, f*3, 1 if s > 0 else 3), blind_mat=LIMESTONE if s > 0 else PLASTER, lit=lights(n, 13, f*5+s)); z += h
        slab(m, inset(p, -.2), z-.02, z+.3, CHALK if s > 0 else LIGHT, DECK_MATT, solid=True); rail(m, inset(p, -.12), z+.28, step=3); glow(m, inset(p, -.2), z-.06, .2)
        if s < 0:
            for i in range(0, n, 9): planter(m, p, i, i+5, z+.3, 700+i)
        else: plant(m, z+.3, 6.2, slide, 5., 6., 2.6)
        pieces.append(z)
    top = pieces[1]+4.; m.box(0, 0, (DECK+top)/2, 1.7, 17., top-DECK, GLASS)
    for k in range(int((top-DECK)/h)+1): m.box(0, 0, DECK+k*h+.05, 1.95, 17.3, .22, CHALK)
    for y in (-8.65, 8.65): m.box(0, y, (DECK+top)/2, .5, .3, top-DECK, BRONZE)
    m.box(0, 0, top+.12, 2.3, 17.8, .26, BRONZE)


FORMS = {"twist": twist, "stack": stack, "prism": prism, "crescent": crescent, "holder": holder, "halves": halves}
