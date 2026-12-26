"""The four houses. Heights are above the street; each stands on the old ground floor."""
from __future__ import annotations

import math

import numpy as np

from . import *
from . import ring, even, inset, normals, at, cap, slab, fin, storey, rail, glow, bush, planter, plant, panels
from ...urban_blocks import fabrication as fb


def base(m, wall=LIMESTONE):
    """The deck over the old ground floor: a coping, paving, planting at the corners."""
    p = even(ring("oval", 96, *HALF, 9.), 64)
    slab(m, p, DECK-.55, DECK+.02, wall, DECK_MATT, solid=True)
    m.band(at(p, DECK), at(p, DECK+.45), wall); q = inset(p, .35)
    for i in range(64): m.face([(*p[i-1], DECK+.45), (*p[i], DECK+.45), (*q[i], DECK+.45), (*q[i-1], DECK+.45)], wall)
    m.band(at(q[::-1], DECK), at(q[::-1], DECK+.45), wall)
    rail(m, inset(p, .1), DECK+.43, high=.75, step=4)
    return p


def terraces(m):
    """TERRACE HOUSE: four blocks of three floors, each smaller, turned a little and pushed aside; planted decks between them. 47 m."""
    base(m); z = DECK; h = 3.55
    steps = [(13.6, 11.6, 0., 0., 0.), (11.7, 10.2, -1.5, .9, .07), (9.6, 8.7, -2.6, 1.6, -.06), (7.0, 6.9, -3.5, 2., .10)]
    for k, (a, b, cx, cy, turn) in enumerate(steps):
        n = 44 if k < 2 else 36; p = even(ring("oval", 240, a, b, 4.6, turn, cx, cy), n)
        shade = [LIGHT, LIGHT, CHALK, CHALK][k]
        for f in range(3 if k else 2):
            closed = {i for i in range(n) if (i*7+k*3) % 11 in (0, 1)}
            lit = {i for i in range(n) if (i*13+f*5+k) % 17 == 0}
            storey(m, p, z+.2, h, wall=shade, fins=1, fin_mat=BRONZE if k % 2 == 0 else TEAK, fin_depth=.34, blind=closed, blind_mat=PLASTER, lit=lit); z += h
        roof = p*1.; z += .05
        slab(m, inset(p, -.25), z-.2, z+.2, shade, DECK_MATT, solid=True); z += .2
        rail(m, inset(p, -.2), z-.02, step=3); glow(m, inset(p, -.25), z-.42, .2)
        if k < 3:
            for i in range(0, n, 9): planter(m, p, i, i+5, z, 31*k+i)
        else:
            cx, cy = p.mean(0); plant(m, z, cx+1.5, cy, 5., 4.2, 2.8); panels(m, z, cx-4.6, cy-2.4, 1, 3)
            for i in (0, 12, 24): planter(m, p, i, i+5, z, 7+i)
        z -= .2


def link(m):
    """BRIDGE HOUSE: for the few that the old footbridges run into at the fourth floor. A full block takes the bridges, two smaller ones stand on it. 47 m."""
    base(m); z = DECK; h = 3.55
    for k, (a, b, cx, cy, e, floors) in enumerate(((16.3, 14.3, 0., 0., 26., 3), (11.6, 9.4, -3., 2.6, 5., 4), (8., 7., 3.4, -2.2, 5., 4))):
        n = 48 if not k else 36; p = even(ring("oval", 400, a, b, e, 0., cx, cy), n); z0 = z if k < 2 else DECK+3*h+.05; shade = [LIGHT, CHALK, PLASTER][k]
        if k == 2: z = z0
        for f in range(floors if k < 2 else 7):
            storey(m, p, z+.2, h, wall=shade, sill=.7, fins=2 if not k else 1, fin_mat=TITAN if not k else BRONZE, fin_depth=.3, blind={i for i in range(n) if (i*7+k*3) % 9 < 2}, blind_mat=LIGHT if not k else PLASTER, lit={i for i in range(n) if (i*13+f*5+k) % 17 == 0}); z += h
        z += .05; slab(m, inset(p, -.1), z-.2, z+.2, shade, DECK_MATT, solid=True); rail(m, p, z+.18, step=3); glow(m, inset(p, -.1), z-.42, .16)
        for i in range(0, n, 12): planter(m, p, i, i+5, z+.2, 51*k+i)
        if k: q = p.mean(0); plant(m, z+.2, q[0], q[1], 5., 4., 2.6)


def blade(m):
    """BLADE HOUSE: a slim lens that leans in towards the top, between two tall end walls; a planted hall is cut through at two thirds. 70 m."""
    base(m); h = 3.6; floors = 16; n = 52; z = DECK
    def plan(t): return even(ring("lens", 400, 14.6-2.6*t, 9.2-3.3*t**1.4), n)
    for f in range(floors):
        t0, t1 = f/floors, (f+1)/floors; p, q = plan(t0), plan(t1)
        if f in (9, 10):                                # the open hall, two floors high
            if f == 9:
                glow(m, p, z+2*h-.02, 1.2, .3); slab(m, p, z-.1, z+.25, CHALK, TEAK); rail(m, p, z+.23, step=2)
                for i in range(3, n, 13): planter(m, p, i, i+6, z+.25, 90+i)
                for x in (-6.5, 0., 6.5): m.drum(x, 0, z+h, .55, .55, 2*h, LIGHT, 14)
                m.box(0, 0, z+h, 5.4, 3.6, 2*h, GLASS)
            z += h; continue
        side = {i for i in range(n) if abs(p[i][0]) > 11.4-2.2*t0}
        storey(m, p, z+.1, h, wall=CHALK, sill=.35, head=.35, deep=.3, fins=2, fin_mat=TITAN, fin_depth=.62, blind=side, blind_mat=LIGHT, lit={i for i in range(n) if (i*11+f*7) % 23 == 0}, slope=q); z += h
    top = z
    p = plan(1.); slab(m, p, top-.05, top+.3, CHALK, DECK_MATT)
    plant(m, top+.3, 1.5, 0, 6.4, 4., 2.6)
    for s in (-1, 1):                                   # end walls: two swept blades, higher than the roof, not alike
        up = 6.5 if s > 0 else 2.6
        for z0, z1, w0, w1 in ((DECK, top*.55, 15.1, 13.9), (top*.55, top+up, 13.9, 12.1)):
            m.loft([[(s*(w-.95), -d, zz), (s*w, -d*.55, zz), (s*w, d*.55, zz), (s*(w-.95), d, zz)][::s] for zz, w, d in ((z0, w0, 3.6-1.1*z0/top), (z1, w1, 3.6-1.1*z1/top))], LIMESTONE, True)
        m.box(s*12.05, 0, top+up+.12, .8, 3., .24, BRONZE)
    for k in range(6):                                  # the crown: slats between the end walls
        zz = top+1.1+k*.42; y = 5.6-.12*k
        for s in (-1, 1): m.beam((-11.4, s*.6*y*.55, zz), (11.4, s*.6*y*.55, zz), .1, TITAN)
    m.beam((12.0, 0, top+6.6), (12.0, 0, top+13.), .16, TITAN, n=6); m.drum(12.0, 0, top+13.1, .16, .16, .22, 30, 8)


def trio(m):
    """THREE DRUMS: round shafts of different height round a glass core, joined by bridges; bronze sun hoops. 34, 50 and 62 m."""
    base(m); h = 3.5
    core = even(ring("oval", 200, 3.6, 3.6, 2.6), 16); m.loft([at(core, DECK), at(core, 54.)], GLASS, False)
    for zz in np.arange(DECK+3.5, 54, 3.5): m.loft([at(inset(core, -.12), zz-.16), at(inset(core, -.12), zz+.16)], CHALK)
    cap_ = inset(core, -.3); slab(m, cap_, 54., 54.35, CHALK, DECK_MATT)
    for k, (cx, cy, r, floors) in enumerate(((-7.6, -4.3, 6.9, 15), (7.7, -3.6, 6.5, 12), (.4, 6.9, 6.1, 7))):
        n = 30; p = even(ring("oval", 240, r, r, 2., .3*k, cx, cy), n); N = normals(p); z = DECK
        for f in range(floors):
            back = {i for i in range(n) if N[i]@(np.array([0, 0])-(cx, cy))/math.hypot(cx, cy) > .55}
            storey(m, p, z+.1, h, wall=[LIGHT, CHALK, LIGHT][k], sill=.8, head=.3, deep=.5, blind=back, blind_mat=[LIGHT, CHALK, LIGHT][k], lit={i for i in range(n) if (i*7+f*11+k) % 19 == 0})
            hoop = inset(p, -.55)
            m.loft([at(hoop, z+h-.35), at(hoop, z+h-.22), at(inset(hoop, .28), z+h-.22), at(inset(hoop, .28), z+h-.35), at(hoop, z+h-.35)], BRONZE, caps=False)
            for i in range(0, n, 3):
                if i not in back: m.beam((*p[i], z+h-.28), (*hoop[i], z+h-.28), .08, BRONZE)
            z += h
        slab(m, inset(p, -.3), z, z+.35, CHALK, DECK_MATT); z += .35
        if k == 2:
            rail(m, p, z-.02)
            for i in range(0, n, 10): planter(m, p, i, i+6, z, 60+i)
        else:                                           # a drum of slats hides the plant
            c = inset(p, 1.4)
            for i in range(n): fin(m, c[i], N[i], z, z+3.1, .3, .12, TITAN)
            q = inset(c, -.3); m.loft([at(q, z+3.05), at(q, z+3.25), at(inset(q, .5), z+3.25), at(inset(q, .5), z+3.05), at(q, z+3.05)], BRONZE, caps=False)
            m.drum(cx, cy, z+1.2, r*.5, r*.5, 2.4, PANEL, 18); m.drum(cx+1., cy, z+2.9, .8, .8, 1., IRON, 12)
    for zz in (DECK+4*h, DECK+9*h):                     # bridges between the two tall ones
        m.box(0., -5.2, zz+.1, 4.4, 2.6, .3, CHALK); m.box(0, -5.2, zz+1.5, 4.2, 2.3, 2.5, GLASS); m.box(0, -5.2, zz+2.9, 4.4, 2.7, .22, BRONZE)


def court(m):
    """COURT HOUSE: a low horseshoe round a raised garden, falling in steps from the back to the street; saw-tooth lights on the roof. 29 m."""
    p0 = base(m, SAND); h = 3.6
    def shoe(a, b, w, notch):                           # outline of the horseshoe, open to -y
        return np.array([(-a, -b), (-a+w, -b), (-a+w, notch), (a-w, notch), (a-w, -b), (a, -b), (a, b), (-a, b)], float)
    z = DECK
    for f, (back, front) in enumerate(((12.4, -12.2), (12.4, -12.2), (12.4, -7.6), (12.4, -2.6), (12.4, 3.2))):
        for part, (x0, x1, y0, y1) in enumerate(((-14.2, -5.4, front, 5.), (5.4, 14.2, front if f < 3 else front+2.4, 5.), (-14.2, 14.2, 4.8, back))):
            if y1-y0 < 2.5: continue
            a, b = (x1-x0)/2, (y1-y0)/2; n = max(12, int((a+b)*4/2.4)); p = even(ring("oval", 400, a, b, 14., 0., (x0+x1)/2, (y0+y1)/2), n)
            storey(m, p, z+.1, h, wall=PLASTER if part < 2 else LIGHT, sill=.75, head=.5, deep=.55, fins=2, fin_mat=TEAK, fin_depth=.2,
                   blind={i for i in range(n) if (i*5+f) % 7 < 2}, blind_mat=SAND if part < 2 else PLASTER, lit={i for i in range(n) if (i*7+f*3) % 16 == 0})
            slab(m, inset(p, -.12), z+h-.05, z+h+.2, LIMESTONE, DECK_MATT); glow(m, p, z+.62, .06, .12) if f == 0 else None
            if part < 2 and f in (1, 2, 3):
                rail(m, p, z+h+.18, mat=BRONZE, high=.95, step=2)
                for i in range(0, n, max(n//2, 6)): planter(m, p, i, i+3, z+h+.2, 17*f+i+part)
        z += h
    for k in range(5):                                  # saw-tooth lights along the back wing
        x = -11.4+k*4.7; q = [(x-1.9, 6.), (x+1.9, 6.), (x+1.9, 11.4), (x-1.9, 11.4)]
        m.face([(x-1.9, 6., z+.2), (x-1.9, 11.4, z+.2), (x-1.9, 11.4, z+2.4), (x-1.9, 6., z+2.4)][::-1], GLASS)
        m.face([(x-1.9, 6., z+2.4), (x+1.9, 6., z+.3), (x+1.9, 11.4, z+.3), (x-1.9, 11.4, z+2.4)], BRONZE)
        for y in (6., 11.4):
            f = [(x-1.9, y, z+.2), (x+1.9, y, z+.2), (x-1.9, y, z+2.4)]; m.face(f if y < 8 else f[::-1], LIGHT)
    for i, (x, y) in enumerate(((-2.6, -8), (2.4, -3.5), (-1.2, .8), (2.8, -10.), (-3., -3.2))): bush(m, x, y, DECK, 1.3+.3*(i % 2), 200+i)
    m.box(0, -5., DECK+.05, 2.2, 14., .12, TEAK)


HOUSES = {"link": link, "terrace": terraces, "blade": blade, "trio": trio, "court": court}
