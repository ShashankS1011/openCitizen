"""Tall elevations for the long plain warehouses.

One part is 12.6 m wide and 11.4 m high. It hangs over the ground storey and
ends below the coping. `hall` has glazed bays over a gantry; `plant` carries
the air handling. A long side reads hall, plant, hall with bare wall between.
"""
from __future__ import annotations

from . import airworks, forge as f, workshop

WIDTH, HEIGHT = 12.6, 11.4
BAY = 4.05
BAYS = (-BAY, 0., BAY)
CLEAR = BAY-.44
DECK = 4.42             # Top of the gantry.
SILL = 5.02             # Foot of the high windows.
LINTEL = 9.30
EAVES = 10.78


def _carcass(p, coat, trim, line):
    """Piers, sill beam and crane girder. Both drawings share these datums."""
    a, b = -.5*WIDTH, .5*WIDTH
    f.course(p, ((0., f.SEAT), (0., .20), (.06, .27), (.36, .27), (.46, .16), (.46, f.SEAT)), a, b, trim)
    f.course(p, ((.17, .26), (.175, .285), (.245, .285), (.25, .26)), a+.08, b-.08, line)
    for i in range(4):
        x = (i-1.5)*BAY
        f.post(p, ((x-.22, f.SEAT), (x-.22, .19), (x-.14, .29), (x+.14, .29), (x+.22, .19), (x+.22, f.SEAT)),
               .44, EAVES+.02, trim, ends=False)
        # Web plates stiffen the pier where it carries a load.
        for y in (.95, 3.55, SILL+.10, 7.20, LINTEL+.10):
            f.course(p, ((y-.07, .10), (y-.07, .305), (y+.07, .305), (y+.07, .10)), x-.17, x+.17, coat)
    f.course(p, ((EAVES, f.SEAT), (EAVES, .24), (EAVES+.10, .40), (HEIGHT-.12, .44), (HEIGHT, .36), (HEIGHT, f.SEAT)), a, b, trim)
    f.course(p, ((EAVES+.22, .39), (EAVES+.225, .449), (EAVES+.295, .449), (EAVES+.30, .39)), a+.08, b-.08, line)


def _sheets(p, x, y0, y1, coat, trim, spare, *, patch=None, lost=None):
    """Four folded sheets between two piers, lapped once at mid height."""
    u = CLEAR/4.
    for j in range(4):
        v = x+(j-1.5)*u
        if j != lost:
            workshop._fold(p, v, u, y0, y1, .016, spare if j == patch else coat, depth=.08)
            continue
        mid = y0+.45*(y1-y0)
        workshop._fold(p, v, u, y0, mid, .016, coat, depth=.08)
        f.back(p, v, .5*(mid+y1), u, y1-mid, .006, f.INK, 0.)
        for k in (.25, .75):
            y = mid+k*(y1-mid)
            f.course(p, ((y-.035, 0.), (y-.035, .045), (y+.035, .045), (y+.035, 0.)), v-.5*u, v+.5*u, trim)
        for s in (-.25, .25):
            f.post(p, ((v+s-.02, 0.), (v+s-.02, .03), (v+s+.02, .03), (v+s+.02, 0.)), mid, y1, f.ALLOY, ends=False)
        p.face(((v-.5*u, mid-.01, .07), (v+.5*u, mid-.01, .07), (v+.5*u, mid+.10, .075), (v+.1, mid+.24, .12),
                (v-.08, mid+.08, .08), (v-.5*u, mid+.30, .065)), coat)


def _window(p, x, trim, bar, spare, *, repair=()):
    """Steel sash, four lights by six, deep in its frame."""
    w, h, y = CLEAR-.10, LINTEL-SILL, .5*(SILL+LINTEL)
    f.frame(p, x, y, w, h, .11, f.SEAT, .20, trim, cut=0., edge=.02, splay=.02)
    f.back(p, x, y, w-.18, h-.18, .012, f.INK, 0.)
    iw, ih = w-.22, h-.22
    for i in range(1, 4):
        u, d = x-.5*iw+i*iw/4., .135 if i == 2 else .085
        t = .045 if i == 2 else .022
        f.post(p, ((u-t, .0), (u-t, d), (u+t, d), (u+t, .0)), y-.5*ih, y+.5*ih, bar, ends=False)
    for j in range(1, 6):
        v, d = y-.5*ih+j*ih/6., .125 if j == 4 else .075
        t = .040 if j == 4 else .020
        f.course(p, ((v-t, .0), (v-t, d), (v+t, d), (v+t, .0)), x-.5*iw, x+.5*iw, bar, ends=False)
    for i, j in repair:
        f.block(p, x-.5*iw+(i+.5)*iw/4., y-.5*ih+(j+.5)*ih/6., iw/4.-.05, ih/6.-.05, .01, .055, spare)
    # A top-hung vent stands open over the transom.
    u, v0, v1 = x+iw/8., y-.5*ih+4.*ih/6.+.04, y-.5*ih+5.*ih/6.-.02
    q = iw/8.-.03
    p.face(((u-q, v0+.04, .30), (u+q, v0+.04, .30), (u+q, v1, .09), (u-q, v1, .09)), f.INK)
    for a, b in ((-q, -q+.05), (q-.05, q)):
        p.face(((u+a, v0+.04, .31), (u+b, v0+.04, .31), (u+b, v1, .10), (u+a, v1, .10)), bar)
    f.course(p, ((v0, .285), (v0, .325), (v0+.05, .325), (v0+.05, .285)), u-q, u+q, bar)
    f.course(p, ((LINTEL+.02, .0), (LINTEL-.02, .33), (LINTEL+.02, .34), (LINTEL+.12, .0)), x-.5*w-.02, x+.5*w+.02, trim)
    f.course(p, ((SILL-.14, .0), (SILL-.14, .25), (SILL-.10, .30), (SILL-.05, .30), (SILL, .0)), x-.5*w-.02, x+.5*w+.02, trim)


def _gantry(p, trim, line):
    """Service walk over the full width, with rails, toe board and gussets."""
    a, b = -.5*WIDTH+.02, .5*WIDTH-.02
    f.course(p, ((DECK-.09, .0), (DECK-.09, .435), (DECK, .435), (DECK, .0)), a, b, trim)
    f.course(p, ((DECK-.13, .425), (DECK-.13, .449), (DECK+.10, .449), (DECK+.10, .425)), a, b, line)
    n = 12
    for i in range(n+1):
        x = a+.03+(b-a-.06)*i/n
        f.post(p, ((x-.02, .40), (x-.02, .44), (x+.02, .44), (x+.02, .40)), DECK, DECK+1.06, line, ends=False)
        if i % 2 == 0:
            f.course(p, ((DECK-.09, f.SEAT), (DECK-.09, .40), (DECK-.16, .40), (DECK-.62, .05), (DECK-.62, f.SEAT)), x-.022, x+.022, trim)
    for y in (DECK+.55, DECK+1.06):
        f.course(p, ((y-.022, .396), (y-.022, .444), (y+.022, .444), (y+.022, .396)), a, b, line)


def _ladder(p, x, y0, y1, coat):
    for s in (-.21, .21):
        f.post(p, ((x+s-.02, .30), (x+s-.02, .37), (x+s+.02, .37), (x+s+.02, .30)), y0, y1, coat)
    n = round((y1-y0)/.36)
    for i in range(n):
        y = y0+(i+.5)*(y1-y0)/n
        f.course(p, ((y-.014, .32), (y-.014, .348), (y+.014, .348), (y+.014, .32)), x-.2, x+.2, coat, ends=False)
    for y in (y0+.5, .5*(y0+y1), y1-.3):
        f.course(p, ((y-.02, .0), (y-.02, .33), (y+.02, .33), (y+.02, .0)), x-.23, x+.23, coat)


def _vents(p, x, coat, trim, *, bent=None):
    y0, y1 = LINTEL+.24, EAVES-.06
    f.frame(p, x, .5*(y0+y1), CLEAR-.10, y1-y0, .08, f.SEAT, .17, trim, cut=0., edge=.014)
    f.back(p, x, .5*(y0+y1), CLEAR-.22, y1-y0-.12, .008, f.INK, 0.)
    f.louvres(p, x, .5*(y0+y1), CLEAR-.26, y1-y0-.16, 6, coat, z0=.02, z1=.15, bent=bent)


def hall(p, w, h, finish):
    coat, trim, line, spare = f.SLATE, f.SPAR, f.AMBER, f.PANEL
    _carcass(p, coat, trim, line)
    _sheets(p, BAYS[0], .44, 3.72, coat, trim, spare, patch=1)
    _sheets(p, BAYS[2], .44, 3.72, coat, trim, spare, lost=2)
    # Intake bank between the sheeted bays.
    f.frame(p, 0., 2.10, CLEAR-.06, 3.22, .13, f.SEAT, .22, trim, cut=0., edge=.02)
    f.back(p, 0., 2.10, CLEAR-.26, 3.02, .010, f.INK, 0.)
    f.louvres(p, 0., 2.10, CLEAR-.30, 2.98, 11, coat, z0=.03, z1=.19, bent=(3, .10))
    f.post(p, ((-.05, .10), (-.05, .215), (.05, .215), (.05, .10)), .55, 3.66, trim, ends=False)
    _gantry(p, trim, line)
    for i, x in enumerate(BAYS):
        _window(p, x, trim, trim, spare, repair=((0, 1), (3, 3)) if i == 0 else ((2, 2),) if i == 2 else ((1, 0),))
        _vents(p, x, coat, trim, bent=(2, .06) if i == 2 else None)


def plant(p, w, h, finish):
    coat, trim, line, spare = f.SLATE, f.SPAR, f.AMBER, f.PANEL
    _carcass(p, coat, trim, line)
    for i in (0, 2):
        x = BAYS[i]
        f.back(p, x, 7.28, CLEAR+.02, 3.70, .012, trim, 0.)
        f.frame(p, x, 7.28, 3.46, 3.46, .16, f.SEAT, .26, coat, cut=.42, edge=.025, splay=.05)
        airworks.rotor(f.shallow(p, 1.35), x, 7.28, 1.30, coat, trim, f.ALLOY, sides=20)
        f.frame(p, x, 2.32, 3.46, 3.46, .14, f.SEAT, .24, coat, cut=0., edge=.025)
        f.back(p, x, 2.32, 3.24, 3.24, .012, f.INK, 0.)
        for s in (-1., 1.):
            f.louvres(p, x+s*.80, 2.32, 1.52, 3.14, 10, f.ALLOY, z0=.03, z1=.20, bent=(4, .09) if (i, s) == (0, 1.) else None)
        f.post(p, ((x-.05, .10), (x-.05, .225), (x+.05, .225), (x+.05, .10)), .73, 3.91, trim, ends=False)
        f.block(p, x, 4.78, CLEAR, .62, .0, .16, spare if i == 2 else coat, edge=.02)
        _vents(p, x, coat, trim, bent=(4, .06) if i == 0 else None)
    # A duct climbs the middle bay and gathers both fans and both coils.
    f.block(p, 0., 5.60, 1.70, 10.24, .0, .40, coat, cut=.10, edge=.03)
    for y in (.95, 2.32, 4.02, 5.60, 7.28, 9.40):
        f.course(p, ((y-.05, .0), (y-.05, .447), (y+.05, .447), (y+.05, .0)), -.90, .90, trim)
    for y in (2.32, 7.28):
        for s in (-1., 1.):
            f.course(p, ((y-.40, .0), (y-.40, .32), (y+.40, .32), (y+.40, .0)), s*1.32-.50, s*1.32+.50, coat)
            f.course(p, ((y-.46, .0), (y-.46, .36), (y+.46, .36), (y+.46, .0)), s*1.32-.04, s*1.32+.04, trim)
    for s in (-1., 1.):
        for k, (d, c) in enumerate(((.16, line), (.10, f.ALLOY))):
            x = s*(1.10+.20*k)
            for y0, y1 in ((.44, 1.88), (2.76, 6.84), (7.72, EAVES)):
                f.pipe(p, [(x, y0, .14), (x, y1, .14)], d, c, n=6 if k else 8)
    _ladder(p, 1.66, 2.80, 6.80, line)

