"""One drawing for the whole upper wall of a plain corner building.

A coat is a single part, 13.22 m by 3.2 m, that starts over the ground storey
and stops below the eaves. Five bays between six ribs are mirrored about the
centre line, except for a few signs of wear. High walls carry two coats.
"""
from __future__ import annotations

from . import airworks, forge as f, household, workshop

WIDTH, HEIGHT = 13.22, 3.2
PITCH = 2.60
RIBS = tuple((i-2.5)*PITCH for i in range(6))
BAYS = tuple((i-2.)*PITCH for i in range(5))
LOW, HIGH = .17, 3.02
CLEAR = PITCH-.22


def _order(p, coat, line, *, rib=.125, sill=.17, head=.24):
    """Sill, ribs and head shared by every coat."""
    a, b = -.5*WIDTH, .5*WIDTH
    f.course(p, ((0., f.SEAT), (0., sill-.05), (.045, sill), (.12, sill), (LOW, .06), (LOW, f.SEAT)), a, b, coat)
    f.course(p, ((.062, sill-.01), (.066, sill+.012), (.094, sill+.012), (.098, sill-.01)), a+.06, b-.06, line)
    for x in RIBS:
        f.post(p, ((x-.11, f.SEAT), (x-.11, rib-.045), (x-.065, rib), (x+.065, rib), (x+.11, rib-.045), (x+.11, f.SEAT)),
               LOW-.01, HIGH+.01, coat, ends=False)
        f.post(p, ((x-.014, rib-.01), (x-.014, rib+.012), (x+.014, rib+.012), (x+.014, rib-.01)), LOW+.22, HIGH-.22, line)
    f.course(p, ((HIGH, f.SEAT), (HIGH, head-.08), (HIGH+.06, head), (HEIGHT-.05, head), (HEIGHT, .06), (HEIGHT, f.SEAT)), a, b, coat)


def _opening(p, x, coat, trim, wall, *, ajar=0., lost=None):
    """Shuttered window on the household pattern, at the same scale as below."""
    w, tall, mid = 1.30, 1.40, 1.78
    f.frame(p, x, mid, w+.24, tall+.24, .115, .0, .10, wall, cut=.13, edge=.014, splay=.004)
    f.back(p, x, mid, w+.02, tall+.02, .022, f.INK, 0.)
    for s in (-1., 1.):
        household.leaf(p, x+s*w*.25, mid, .5*w-.012, tall-.012, coat, trim, hinge=s,
                       ajar=ajar if s > 0. else 0., lost=lost if s < 0. else None)
    f.course(p, ((2.60, .01), (2.575, .19), (2.59, .20), (2.64, .015)), x-.5*w-.18, x+.5*w+.18, trim)


def _loggia(p, x, coat, trim):
    """Dark drying loggia. Slats close it below, a rail and fixed blades above."""
    f.frame(p, x, 1.60, 1.98, 2.52, .055, .0, .13, trim, cut=0., edge=.012)
    f.back(p, x, 1.60, 1.90, 2.44, .006, f.INK, 0.)
    n = 13
    for i in range(n):
        u = x+(i+.5-n*.5)*1.84/n
        f.post(p, ((u-.045, .10), (u-.036, .15), (u+.036, .15), (u+.045, .10)), .40, 1.22, coat, ends=False)
    for y in (.50, 1.16):
        f.course(p, ((y-.022, .14), (y-.022, .175), (y+.022, .175), (y+.022, .14)), x-.96, x+.96, trim)
    f.louvres(p, x, 2.60, 1.84, .42, 4, coat, z0=.02, z1=.11)


def living(p, finish):
    coat, trim, wall, soft = {
        "teak": (f.TEAK, f.IRON, f.LINEN, f.CRIMSON),
        "chalk": (f.BLUE, f.BRONZE, f.CHALK, f.LINEN),
    }[finish]
    _order(p, wall, trim)
    for i in (0, 2, 4):
        x = BAYS[i]
        _opening(p, x, coat, trim, wall, ajar=.075 if i == 4 else 0., lost=(7, 2) if i == 0 else None)
        if i != 2:
            household.box(f.shallow(p.moved(y=-1.965), .86), x, 1.62, 3.16, coat, trim, soft, f"{finish} {i}", lush=.36)
        else:
            f.course(p, ((.94, .01), (.94, .16), (.955, .175), (.985, .175), (1.00, .015)), x-.85, x+.85, trim)
    for i in (1, 3):
        _loggia(p, BAYS[i], coat, trim)
        household.rack(f.shallow(p.moved(y=-.87), .90), BAYS[i], 2.88, 1.74, trim,
                       ((f.CRIMSON, f.LINEN) if finish == "teak" else (f.LINEN, f.BLUE))[::1 if i == 1 else -1], f"{finish} rack {i}", folds=3)


def working(p, finish):
    coat, trim, line, spare = {
        "slate": (f.SLATE, f.SPAR, f.AMBER, f.PANEL),
        "rust": (f.RUST, f.IRON, f.TEAL, f.PAINT),
    }[finish]
    _order(p, trim, line)
    for i, x in enumerate(BAYS):
        u = CLEAR/3.
        for j in range(3):
            v = x+(j-1.)*u
            if (i, j) == (3, 1):
                # Stripped sheet: rails, studs and the torn edge of its foot.
                f.back(p, v, 1.20, u, 2.06, .004, f.INK, 0.)
                for y in (.62, 1.20, 1.78):
                    f.course(p, ((y-.028, 0.), (y-.028, .034), (y+.028, .034), (y+.028, 0.)), v-.5*u, v+.5*u, trim)
                for s in (-.2, .2):
                    f.post(p, ((v+s-.018, 0.), (v+s-.018, .024), (v+s+.018, .024), (v+s+.018, 0.)), LOW, 2.2, f.ALLOY)
                p.face(((v-.5*u, LOW, .05), (v+.5*u, LOW, .05), (v+.5*u, .43, .05), (v+.12, .30, .075), (v-.10, .37, .05), (v-.5*u, .28, .045)), coat)
                continue
            workshop._fold(p, v, u, LOW-.01, 2.22, .016, spare if (i, j) in ((1, 0), (4, 2)) else coat, depth=.06)
        f.course(p, ((2.18, 0.), (2.18, .11), (2.20, .13), (2.26, .13), (2.28, .11), (2.28, 0.)), x-.5*CLEAR, x+.5*CLEAR, trim)
        for s in (-.5, .5):
            f.frame(p, x+s*.5*CLEAR, 2.65, .5*CLEAR-.04, .66, .045, .0, .115, trim, cut=0., edge=.010)
            f.back(p, x+s*.5*CLEAR, 2.65, .5*CLEAR-.10, .58, .006, f.INK, 0.)
            f.louvres(p, x+s*.5*CLEAR, 2.65, .5*CLEAR-.12, .56, 5, coat, z0=.014, z1=.10,
                      bent=(2, .05) if (i, s) == (1, .5) else None)
    # A pair of mains crosses all five bays and drops once at each end.
    for y, d, c in ((1.02, .105, line), (.84, .070, f.ALLOY)):
        f.pipe(p, [(-.5*WIDTH+.02, y, .20), (.5*WIDTH-.02, y, .20)], d, c)
    for x in RIBS:
        f.block(p, x, .93, .15, .42, .10, .175, trim, cut=.03, edge=.01)
        f.course(p, ((.77, .17), (.77, .262), (.79, .272), (1.07, .272), (1.09, .262), (1.09, .17)), x-.030, x+.030, trim)
    f.block(p, BAYS[2]-.42, 1.62, .62, .46, .05, .20, trim, cut=.05, edge=.014)
    f.louvres(p, BAYS[2]-.42, 1.62, .42, .26, 4, coat, z0=.19, z1=.225)
    f.pipe(p, [(BAYS[2]-.42, 1.42, .11), (BAYS[2]-.42, 1.06, .11)], .05, f.ALLOY, n=8)
    f.hood(p, WIDTH, HEIGHT-.055, coat, trim, line, reach=.43, drop=.14)


def service(p, finish):
    coat, trim, vane, pipe = {
        "blue": (f.BLUE, f.SPAR, f.ALLOY, f.COPPER),
        "chalk": (f.CHALK, f.SLATE, f.ALLOY, f.BRONZE),
    }[finish]
    _order(p, trim, pipe)
    y = 1.22
    for i in (1, 3):
        x = BAYS[i]
        f.frame(p, x, y, 2.02, 1.86, .11, .0, .12, coat, cut=.18, edge=.014, splay=.03)
        f.back(p, x, y, 1.84, 1.68, .012, trim, .12)
        airworks.rotor(p, x, y, .74, coat, trim, vane, sides=22)
        for s in (-1., 1.):
            for t in (-1., 1.):
                f.bolt(p, x+s*.86, y+t*.78, .115, .022, f.ALLOY)
    for i in (0, 4):
        airworks.coil(p, BAYS[i], y, 2.02, 1.86, coat, trim, vane, bent=(5, .06) if i == 0 else None)
    # Exchanger between the rotors, with a flow and return on either hand.
    f.block(p, 0., y, 1.02, 1.86, .0, .19, coat, cut=.10, edge=.018)
    f.block(p, 0., 1.50, .74, .98, .18, .215, trim, cut=.06, edge=.010, front=f.INK)
    for i in range(6):
        v = 1.13+.148*i
        f.course(p, ((v-.028, .20), (v-.045, .245), (v+.012, .255), (v+.028, .20)), -.33, .33, vane)
    f.block(p, 0., .62, .66, .34, .18, .21, trim, cut=.04, edge=.008)
    for s in (-1., 1.):
        for k, (d, c) in enumerate(((.10, pipe), (.066, f.ALLOY))):
            u = s*(.70+.155*k)
            f.pipe(p, [(u, LOW-.01, .085), (u, 2.45, .085)], d, c)
        for v in (.62, 1.74):
            f.course(p, ((v-.025, 0.), (v-.025, .143), (v-.015, .15), (v+.015, .15), (v+.025, .143), (v+.025, 0.)),
                     s*.775-.17, s*.775+.17, trim)
    airworks.duct(p, -.5*WIDTH+.05, .5*WIDTH-.05, 2.62, .52, .05, .40, coat, trim, joints=5)
    for x in RIBS:
        f.course(p, ((2.19, f.SEAT), (2.19, .13), (2.32, .41), (2.35, .41), (2.35, f.SEAT)), x-.03, x+.03, trim)


BUILD = {"living": living, "working": working, "service": service}


def coat(p, w, h, design_finish):
    design, finish = design_finish.split("-")
    BUILD[design](p, finish)
