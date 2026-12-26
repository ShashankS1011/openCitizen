"""Bays for the ribbed flanks of the customs warehouse.

Seven steel ribs stand 55 cm proud of a plain wall and leave six equal bays.
Nobody can walk between them, so a drawing may use the full depth from the
ground up. `glass` is a tall works window over sheeting, `fans` an air bank and
`dock` a closed goods shutter. A flank reads the same from either end.
"""
from __future__ import annotations

from . import airworks, forge as f, halls, workshop

WIDTH, HEIGHT = 3.12, 5.9     # Clear of the cast boots of the ribs.
PITCH = 4.2
CENTRES = tuple((i-2.5)*PITCH for i in range(6))
FOOT = .22              # Over the kerb of the slab.
GABLE = .78             # Foot of the raised panel on the closed gable.
SIDE = .12
CLEAR = WIDTH-2.*SIDE
LINTEL = 5.36
ORDER = ("dock", "glass", "fans"), ("glass", "fans", "dock")

FINISHES = {"slate": (f.SLATE, f.SPAR, f.AMBER, f.PANEL), "rust": (f.RUST, f.IRON, f.TEAL, f.PAINT)}


def _case(p, coat, trim, line):
    """Toe, jambs and head shared by all three, so a flank keeps its lines."""
    a, b = -.5*WIDTH, .5*WIDTH
    f.course(p, ((0., f.SEAT), (0., .26), (.05, .32), (.24, .32), (.32, .20), (.32, f.SEAT)), a, b, trim)
    f.course(p, ((.13, .31), (.135, .338), (.185, .338), (.19, .31)), a+.06, b-.06, line)
    for s in (-1., 1.):
        x = s*(.5*WIDTH-.5*SIDE)
        f.post(p, ((x-.06, f.SEAT), (x-.06, .20), (x-.03, .24), (x+.03, .24), (x+.06, .20), (x+.06, f.SEAT)),
               .31, HEIGHT-.30, trim, ends=False)
    f.course(p, ((LINTEL, f.SEAT), (LINTEL, .22), (LINTEL+.08, .30), (LINTEL+.40, .34), (HEIGHT, .22), (HEIGHT, f.SEAT)), a, b, trim)
    f.course(p, ((LINTEL+.18, .305), (LINTEL+.185, .345), (LINTEL+.245, .345), (LINTEL+.25, .32)), a+.06, b-.06, line)


def _sheeting(p, y0, y1, coat, spare, patch):
    u = CLEAR/4.
    for j in range(4):
        workshop._fold(p, (j-1.5)*u, u, y0, y1, .016, spare if j == patch else coat, depth=.075)


def glass(p, w, h, finish):
    coat, trim, line, spare = FINISHES[finish]
    _case(p, coat, trim, line)
    _sheeting(p, .30, 1.92, coat, spare, 2)
    # Deep steel sash, five lights by six. Two panes were made good in sheet.
    low, high, wide = 2.06, 5.30, CLEAR-.06
    y, tall = .5*(low+high), high-low
    f.frame(p, 0., y, wide, tall, .11, f.SEAT, .22, trim, cut=0., edge=.02, splay=.02)
    f.back(p, 0., y, wide-.18, tall-.18, .012, f.INK, 0.)
    iw, ih = wide-.22, tall-.22
    for i in range(1, 5):
        u = -.5*iw+i*iw/5.
        f.post(p, ((u-.022, 0.), (u-.022, .10), (u+.022, .10), (u+.022, 0.)), y-.5*ih, y+.5*ih, trim, ends=False)
    for j in range(1, 6):
        v, t, d = y-.5*ih+j*ih/6., .042 if j == 4 else .020, .15 if j == 4 else .085
        f.course(p, ((v-t, 0.), (v-t, d), (v+t, d), (v+t, 0.)), -.5*iw, .5*iw, trim, ends=False)
    for i, j in ((0, 1), (3, 3)):
        f.block(p, -.5*iw+(i+.5)*iw/5., y-.5*ih+(j+.5)*ih/6., iw/5.-.05, ih/6.-.05, .01, .055, spare)
    # Lit offices behind the top row. The panes are frosted.
    for i in (1, 2):
        f.back(p, -.5*iw+(i+.5)*iw/5., y-.5*ih+5.5*ih/6., iw/5.-.06, ih/6.-.06, .02, f.HONEY, 0.)
    f.course(p, ((1.90, f.SEAT), (1.90, .27), (1.95, .33), (2.01, .33), (2.08, .05), (2.08, f.SEAT)), -.5*CLEAR, .5*CLEAR, trim)
    # Two mains run low across the sheeting and turn down at one end.
    for y0, d, c, x in ((1.52, .11, line, 1.18), (1.30, .075, trim, .98)):
        f.pipe(p, [(-.5*CLEAR, y0, .20), (x, y0, .20), (x, .34, .20)], d, c, n=8, k=3)
    for x in (-1.1, 0.):
        f.course(p, ((1.20, .08), (1.20, .265), (1.23, .275), (1.60, .275), (1.63, .265), (1.63, .08)), x-.03, x+.03, trim)


def fans(p, w, h, finish):
    coat, trim, line, spare = FINISHES[finish]
    _case(p, coat, trim, line)
    f.back(p, 0., 3.86, CLEAR+.02, 3.02, .012, trim, 0.)
    f.frame(p, 0., 3.86, CLEAR-.06, 2.94, .15, f.SEAT, .27, coat, cut=.38, edge=.025, splay=.05)
    airworks.rotor(f.shallow(p, 1.35), 0., 3.86, 1.16, coat, trim, f.ALLOY, sides=24)
    f.frame(p, 0., 1.32, CLEAR-.06, 1.94, .12, f.SEAT, .25, coat, cut=0., edge=.02)
    f.back(p, 0., 1.32, CLEAR-.26, 1.74, .012, f.INK, 0.)
    for s in (-1., 1.):
        f.louvres(p, s*.65, 1.32, 1.22, 1.68, 7, f.ALLOY, z0=.03, z1=.20, bent=(2, .08) if s > 0. else None)
    f.post(p, ((-.045, .10), (-.045, .235), (.045, .235), (.045, .10)), .46, 2.18, trim, ends=False)
    for s in (-1., 1.):
        for t in (-1., 1.):
            f.bolt(p, s*1.27, 3.86+t*1.20, .255, .035, f.ALLOY)
    # Condensate line and its trap.
    f.pipe(p, [(-1.32, 2.40, .30), (1.36, 2.40, .30), (1.36, .34, .30)], .07, line, n=8, k=3)


def dock(p, w, h, finish):
    coat, trim, line, spare = FINISHES[finish]
    _case(p, coat, trim, line)
    top, wide = 3.42, 2.50
    # Rolled shutter between guides, dented once near the ground.
    f.back(p, 0., .5*(top+.32), wide, top-.32, .010, f.INK, 0.)
    n = 17
    for i in range(n):
        y = .36+(i+.5)*(top-.40)/n
        q = .43*(top-.40)/n
        z = .072 if i == 3 else .105
        f.course(p, ((y-q, .02), (y-.55*q, z), (y+.55*q, z), (y+q, .02)), -.5*wide, .5*wide, spare if i in (9, 10) else coat, ends=False)
    f.course(p, ((.33, .02), (.33, .14), (.42, .14), (.42, .02)), -.5*wide, .5*wide, line)
    for s in (-1., 1.):
        x = s*(.5*wide+.10)
        f.post(p, ((x-.11, f.SEAT), (x-.11, .19), (x+.11, .19), (x+.11, f.SEAT)), .30, top+.04, trim, ends=False)
        # Rubbing strip, worn by every barrow that came in crooked.
        f.block(p, x, .86, .15, .98, .18, .235, line, cut=.03, edge=.012)
    f.block(p, 0., top+.24, CLEAR, .46, f.SEAT, .33, trim, cut=.06, edge=.03)
    # Rain hood on gussets with a lamp under its throat.
    y = top+.88
    f.course(p, ((y, .01), (y+.03, .01), (y-.20, .436), (y-.24, .430)), -.5*CLEAR, .5*CLEAR, coat)
    for i in range(4):
        x = (i-1.5)*.96
        f.course(p, ((y-.01, f.SEAT), (y-.23, .40), (y-.28, .34), (y-.40, .02), (y-.40, f.SEAT)), x-.015, x+.015, trim)
    f.course(p, ((y-.14, .18), (y-.10, .18), (y-.13, .28), (y-.17, .28)), -.62, .62, f.HONEY)
    f.frame(p, 0., 4.86, CLEAR-.10, .84, .07, f.SEAT, .17, trim, cut=0., edge=.014)
    f.back(p, 0., 4.86, CLEAR-.22, .72, .008, f.INK, 0.)
    f.louvres(p, 0., 4.86, CLEAR-.26, .68, 5, coat, z0=.02, z1=.15, bent=(1, .05))


BUILD = {"glass": glass, "fans": fans, "dock": dock}


def drawing(turn, column):
    """Name for one bay. Columns count from either end to the middle."""
    return ORDER[turn % 2][min(column, len(CENTRES)-1-column)]
