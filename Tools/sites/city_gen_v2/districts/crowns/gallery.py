"""Facade returns around the fan galleries, hoods and sunscreens."""

from __future__ import annotations

import math

from ...waterfront_mesh import rect
from ...windward import panes
from .fascia import fascia
from .saddle import (
    ALLOY, BLUE, BRASS, DARK, HONEY, ICE, INK, PEARL, SLATE, SPAR, WHITE,
    foil, pair, tip,
)


def surround(q, width, depth, radius, pitch, height, tint):
    """Follow the tangent of every facet, including the rolled corners."""
    run = rect(0., 0., 0., width, depth, radius, 6)
    k = 0
    for (x, y, _), (a, b, _) in zip(run, run[1:] + run[:1]):
        u, v = a-x, b-y
        yaw = math.degrees(math.atan2(v, u))
        length = math.hypot(u, v)
        n = max(1, round(length/pitch))
        step = length/n
        for i in range(n):
            f = (i+.5)/n
            p = q.moved(x+u*f, y+v*f, height*.5, yaw)
            p.box(0, 0., 0, step+.064, .348, height, INK)
            p.box(-.5*step, -.203, 0, .125, .32, height, tint)
            if step >= .82:
                panes.window(p, 0., -.19, 0., step-.087, height-.158,
                             (k*23+k//8) % 16, (k*k+k//6) % 4)
                if step > 2.6:
                    p.box(.13*step, -.236, 0., .063, .184, height, SPAR)
            elif i % 2 == 0:
                p.box(0., -.16, 0., step*.57, .216, height, ALLOY)
            if k % 7 == 0:
                p.box(-.41*step, -.224, height*.273, .126, .44, height*.405, ALLOY)
            k += 1


def storey(q, width, depth, height, bevel, shell, trim, glow):
    q.taper(0, 0, -.636, width+.97, depth+.97, bevel+.485,
            [(0., .81), (.46, 0.), (.698, 0.)], shell, True, n=6)
    q.box(0, 0, height*.5, width-.19, depth-.19, height, DARK, True, cut=bevel-.095, segments=6)
    surround(q, width, depth, bevel, 2.79, height, trim)
    q.taper(0, 0, height-.067, width+1.57, depth+1.57, bevel+.785,
            [(0., .38), (.29, 0.), (.633, 0.), (.82, .25)], shell, True, n=6)
    q.rim(0, 0, height+.362, width+1.59, depth+1.59, .213, bevel+.795, .094, glow, segs=6)
    for x in (-1, 1):
        for y in (-1, 1):
            q.box((.5*width-bevel-.64)*x, (depth*.5+.197)*y, height*.43,
                  .39, .51, height*.94, shell, cut=.087, segments=2)
    q.taper(0, 0, height+.72, width-.16, depth-.16, bevel-.08,
            [(0., .24), (.158, .37), (.249, .51)], trim, n=6)


def gallery(m, roof):
    """A setback penthouse over the plant, on a pair of flared pier caps."""
    x, d = roof.cx, roof.depth
    length = x*2 + roof.width + 1.48
    depth = min(17.2, max(10.5, d*.67))
    rise = 11.5 if roof.tag in ("pier", "hall") else 8.68
    y = -depth*.5-.05
    fascia(m, roof, rise-.81, PEARL, BRASS, HONEY)
    m.mesh.bays = []
    for q, side in pair(m, roof, SLATE, BRASS):
        w = roof.width
        foil(q, [(0., -.16*d, 1.85, w*.87, d*.56),
                 (.14*w, -.17*d, rise*.59, w*.65, d*.473),
                 (-.145*w, y, rise-.061, w*1.37, depth*.91)], PEARL)
        q.beam((.07*w, .34*d, 1.95), (0., -.036*d, rise-.69), w*.61, SPAR, w*.72, True)
        for s in (-1, 1):
            q.beam((s*.266*w, .31*d, 1.95), (s*.296*w, .009*d, rise-.47), .317, BRASS, n=8)
        for k in range(4):
            q.box(.419*w, -.2*d, 2.57+.4*k, .264*w, d*.189, .11, SPAR)
    first = m.moved(0, y, rise)
    storey(first, length, depth, 3.28, depth*.366, PEARL, BRASS, HONEY)
    # A continuous sill wraps the soffit, with ducts above the original fans.
    q = first.moved(-.143*length, .52, 4.59)
    storey(q, length*.671, depth-.96, 3.815, depth*.299, BLUE, ALLOY, WHITE)
    cap = q.moved(z=4.7)
    cap.taper(0, 0, -.251, length*.645, depth-1.82, depth*.264,
              [(0., .567), (.998, 1.206), (1.441, 2.637)], PEARL, True, n=6)
    panel = cap.moved(z=1.014)
    for i in range(14):
        xp = (i-6.5)*length*.029
        panel.box(xp, 0., .216, length*.027, depth*.246, .124, DARK, cut=.09)
        for j in (-1, 1):
            panel.box(xp, j*depth*.111, .276, length*.023, .155, .089, ALLOY)
    for sign in (-1, 1):
        wing = first.moved(.372*length, sign*.186*depth, 4.196)
        wing.taper(0, 0, 0, length*.164, depth*.299, .76,
                   [(0., 0.), (.896, .237), (1.17, .533)], SLATE, True, n=4)
        for i in range(6):
            wing.box((i-2.5)*length*.021, 0., 1.171, .317, depth*.203, .183, DARK)
        wing.box(length*.068, 0, .84, .533, depth*.279, .089, ICE)
        tip(wing, length*.069, 0, 1.085)

