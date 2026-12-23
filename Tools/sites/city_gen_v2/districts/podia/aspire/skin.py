"""The running fascias, reveals and recessed exterior bays of the station."""
from __future__ import annotations

import math

from ....nightlane.metal import Fit
from ....waterfront_mesh import rect
from ....windward.panes import window
from .material import ALLOY, BRASS, DARK, HONEY, INK, PEARL, SLATE, SPAR


def loop(level, extra=0., n=5):
    z, width, depth, r = level
    return rect(0., 0., z, width+2*extra, depth+2*extra, r+extra, n)


def rim(m, level, profile, mat, *, solid=False, n=5):
    """Horizontal return. Its depth follows the curve round corners."""
    z, *shape = level
    m.loft([loop((z+dz, *shape), out, n) for dz, out in profile], mat, solid)


def strip(m, x, width, height, number, seed, *, framed=True):
    """One row of closed, UV-charted rooms on a dark backing wall."""
    pitch = width/number
    for j in range(number):
        u = x - width*.5 + pitch*(j+.5)
        room = (seed*3 + j*7 + (j*seed) % 5) % 16
        screen = (2 if (j+seed) % 17 == 1 else 1 if (j*7+seed) % 11 < 2 else 0)
        window(m, u, -.104, 0., pitch-.155, height, room, screen)
        if j and framed:
            m.box(u-pitch*.5, -.138, 0., .105, .292, height+.111, SPAR)
    if framed:
        m.box(x, -.183, -.5*height-.078, width+.024, .406, .157, SLATE)


def gallery(m, a, b, seed, *, spacing=4.85, n=5):
    """Fit individual, planar window rows to a tapered rounded rectangle.

    The gradient of a storey is constant on each component facet. The
    two openings at its ends must fit the *narrower* of the two edges.
    """
    low, high = loop(a, n=n), loop(b, n=n)
    rise = b[0]-a[0]
    for i, (p, q) in enumerate(zip(low, high)):
        left, right = low[i-1], high[i-1]
        dx, dy = p[0]-left[0], p[1]-left[1]
        w = math.hypot(dx, dy)
        span = math.dist(right, q)
        u, v = dx/w, dy/w
        tilt = ((q[0]-p[0])*v - (q[1]-p[1])*u)
        crown = ((q[0]-p[0])*u + (q[1]-p[1])*v)
        sweep = crown + .5*(w-span)
        width = min(w, span)-.13
        if width < .74:
            continue
        cx, cy = (p[0] + .5*((sweep-w)*u + tilt*v),
                  p[1] + .5*((sweep-w)*v - tilt*u))
        wall = m.moved(cx, cy, a[0]+.5*rise, math.degrees(math.atan2(dy, dx)))
        # A sloped corner recedes in both axes. Its vertical edges follow
        # the same rake as the return, so the glazing is still planar.
        plane = wall.pitched(math.degrees(math.atan2(tilt, rise)))
        shift = sweep / math.hypot(tilt, rise)
        face = Fit(plane.mesh, lambda x, y, z: plane.pt(x+shift*z, y, z), plane.flip, plane.lights)
        height = math.hypot(tilt, rise)-1.54
        count = max(1, round(width/spacing))
        strip(face, 0., width, height, count, i*73+seed, framed=w>5.)
        if w > 7.5:
            # Projecting end stiles with bronze edges. Daylight reaches the
            # ceiling via the slot behind the blade above the window row.
            for side in (-1., 1.):
                x = side*(width*.5+.016)
                face.box(x, -.196, 0., .23, .53, height+.60, ALLOY)
                face.box(x, -.486, 0., .09, .075, height+.24, BRASS)
            if (seed+i) % 3 == 0:
                face.box(0., -.145, height*.5+.16, width-.75, .47, .14, INK)
                face.box(0., -.32, height*.5+.075, width-1., .114, .036, HONEY)


def stacks(m, courses, seed):
    """A high transfer deck held between two stepped balconies."""
    m.loft([loop(row) for row in courses], DARK, True)
    for j, (a, b) in enumerate(zip(courses, courses[1:])):
        gallery(m, a, b, seed+11*j)
        if j in (0, len(courses)-1):
            continue
        if j % 3:
            rim(m, a, ((-.31, .14), (-.19, .54), (.046, .54), (.18, .25)), SLATE)
        else:
            rim(m, a, ((-.61, .16), (-.31, 1.12), (.03, 1.12), (.42, .33)),
                PEARL, solid=True)
            rim(m, a, ((-.36, 1.155), (-.24, 1.155)), BRASS)
