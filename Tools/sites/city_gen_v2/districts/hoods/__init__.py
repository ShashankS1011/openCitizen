"""Floors in the great plain hoods of the bevelled towers: stepped terraces on both slopes, windows in the gables, sun panels on the top.

All in the tower's own frame, front at -Y. The slopes are the ones of the kept top (ub49_crown_ridge_stock); every storey starts on its slope,
so its roof is the terrace of the next. The bronze relief in the middle of the front keeps its field.
"""
from __future__ import annotations

from random import Random

from ..offices import BRONZE, CHALK, GLASS, IRON, LIMESTONE, LIT, PLASTER, RECESS, SLATE, TEAK, TITAN, bush
from ..sidewalls import Pen, Side
from ..sidewalls.bays import HOMES, Dirt, field

TOP = "ub49_crown_ridge_stock"
PREFIX = "ub49_hood_ridge_"
LOOKS = ("a", "b")
HUNG = ("ub49_upper_cape", "ub49_riser_cape")            # what already hangs on these towers: the gables leave it free
SPAN = 43.2                                             # half the width between the gables
EMBLEM = (31.5, 101.5, 120.5)                           # half width and heights kept free on the front


def front(z): return (.33*z-59.62)/.94                   # where the slope lies at a height
def back(z): return (83.66-.53*z)/.85


def terraces(q, slope, s, z0, n, high, seed, green, skip=None):
    """n storeys up one slope. s: -1 for the front, 1 for the back."""
    rng = Random(seed); bays = 16; wide = 2*SPAN/bays
    for k in range(n):
        z, up = z0+k*high, z0+(k+1)*high; y = slope(z)+s*.04; deep = slope(up)-s*.3; free = [i for i in range(bays) if not (skip and abs(-SPAN+(i+.5)*wide) < skip[0] and up > skip[1] and z < skip[2])]
        runs, a = [], None
        for i in range(bays+1):
            if i in free and a is None: a = i
            if i not in free and a is not None: runs.append((a, i)); a = None
        box = lambda x0, x1, y0, y1, a, b, m, solid=False: q.box((x0+x1)/2, (y0+y1)/2, (a+b)/2, abs(x1-x0), abs(y1-y0), b-a, m, solid)
        for a, b in runs:
            x0, x1 = -SPAN+a*wide, -SPAN+b*wide
            box(x0-.15, x1+.15, deep, y+s*.42, up-.32, up, CHALK, True); box(x0-.15, x1+.15, y+s*.3, y+s*.5, up-.42, up-.26, BRONZE)   # the roof slab and its nosing
            box(x0-.15, x1+.15, deep, y+s*.2, z-.02, z+.16, LIMESTONE)
            if k < n-1:                                 # the terrace on it
                box(x0, x1, y+s*.2, y+s*.25, up+.1, up+.92, GLASS); box(x0, x1, y+s*.17, y+s*.28, up+.92, up+.99, BRONZE)
                x = x0+.6
                while x < x1-1.4:
                    l = min(rng.uniform(1.6, 4.4), x1-x-.3)
                    if rng.random() < (.75 if green else .4):
                        box(x, x+l, y-s*.05, y-s*.6, up, up+.5, rng.choice((SLATE, LIMESTONE, TEAK)))
                        for j in range(int(l/.55)): bush(q, x+.3+j*.55, y-s*.32, up+.5, rng.uniform(.26, .5), rng.randrange(9999))
                    x += l+rng.uniform(.4, 2.6)
        for i in free:
            x0, x1 = -SPAN+i*wide, -SPAN+(i+1)*wide; kind = rng.random(); f = y-s*.3; top = up-.32; c = (x0+x1)/2
            for x in (x0, x1): box(x-.2, x+.2, deep, y+s*(.3 if i % 2 else .22), z, top, CHALK)
            if kind < .13:                              # a wall with one small window
                box(x0, x1, y-s*.4, y-s*.06, z, top, PLASTER); a = c+rng.uniform(-.7, .7); box(a-.55, a+.55, y-s*.06, y-s*.02, z+1.2, z+2.5, LIT if rng.random() < .3 else GLASS); box(a-.7, a+.7, y-s*.06, y+s*.06, z+1.1, z+1.2, LIMESTONE); continue
            box(x0, x1, f-s*.05, f, z+.16, top, LIT if rng.random() < .12 else GLASS); m = 4 if rng.random() < .6 else 3
            for j in range(1, m): x = x0+(x1-x0)*j/m; box(x-.045, x+.045, f, f+s*.12, z+.16, top, BRONZE)
            box(x0, x1, f, f+s*.09, z+2.55, z+2.63, BRONZE); box(x0, x1, f, f+s*.09, z+.16, z+.24, BRONZE); box(x0, x1, f, f+s*.12, top-.14, top, BRONZE)
            if kind > .72:                              # a screen of slats slid before part of it
                a = x0+.3+rng.random()*(x1-x0-2.6)
                for j in range(9): box(a+j*.22, a+j*.22+.1, y-s*.1, y-s*.02, z+.2, top-.05, TEAK)
            elif kind > .6: box(x0+.3, x1-.3, f+s*.02, f+s*.05, z+1.5, top-.1, rng.choice((CHALK, PLASTER)))


def panels(q, seed):
    """Sun panels in frames on the gentle slope over the front, with clear ways between them."""
    rng = Random(seed); a, b = (-18.4, 125.75), (-7.2, 130.35); n = 14
    import math
    t = math.atan2(b[1]-a[1], b[0]-a[0]); c, s = math.cos(t), math.sin(t); L = math.hypot(b[0]-a[0], b[1]-a[1])
    for i in range(n):
        x0 = -39.2+i*5.7
        if i % 5 == 4: continue
        for j in range(3):
            u0, u1 = L*j/3+.15, L*(j+1)/3-.15; P = lambda x, u, h: (x, a[0]+u*c-h*s, a[1]+u*s+h*c); lift = .3
            q.face([P(x0, u0, lift), P(x0+5., u0, lift), P(x0+5., u1, lift), P(x0, u1, lift)], GLASS if rng.random() > .1 else SLATE)
            for e, d, g, h in ((x0-.06, x0+.02, u0, u1), (x0+4.98, x0+5.06, u0, u1), (x0+2.46, x0+2.54, u0, u1), (x0, x0+5., u0-.06, u0+.02), (x0, x0+5., u1-.02, u1+.06)):
                q.face([P(e, g, lift+.05), P(d, g, lift+.05), P(d, h, lift+.05), P(e, h, lift+.05)], TITAN)
                q.face([P(e, g, .02), P(d, g, .02), P(d, g, lift+.05), P(e, g, lift+.05)], TITAN)


def gable(q, shape, angle, seed):
    """Windows in the end walls, wherever the wall between its struts is one flat face."""
    side = Side(shape, angle); pen = Pen(q, side); dirt = Dirt(side); q.grime = dirt.at; rng = Random(seed); style = dict(HOMES, skin=CHALK, tower=PLASTER, sill=LIMESTONE); n = 0
    for k in range(12):
        z = 79.+4.1*k; use = "office" if k < 4 else "living"
        for i in range(17):
            a = -28.+3.3*i; b = a+3.2; w = side.plane(a-.02, b+.02, z, z+4.0, .05)
            if w is None or w < 43.: continue
            wide = rng.choice((2.3, 2.5, 1.5)); c = (a+b)/2; holes = [(c-wide/2, c+wide/2, z+.9, z+3.1)] if rng.random() > .1 else []
            n += field(pen, side, dirt, use, a, b, w, z, z+4.0, holes, CHALK if (i+k) % 5 else PLASTER, style, rng, True, False)
    return n


def build(m, look, shape):
    green = look == "a"; seed = 11 if green else 47
    terraces(m, front, -1, 96.75, 7, 3.9, seed, green, EMBLEM); terraces(m, back, 1, 113.2, 4, 4.15, seed+1, green); panels(m, seed+2)
    n = gable(m, shape, 90, seed+3)+gable(m, shape, 270, seed+4); return n
