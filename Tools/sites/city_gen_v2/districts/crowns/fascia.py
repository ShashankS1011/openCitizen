"""Rounded coping connections between the two pressure shoes."""

from __future__ import annotations

import math

from .saddle import ALLOY, DARK, SPAR, INK


def fascia(m, roof, height, coat, trim, light):
    """Roll a continuous screen around the service deck with concentric rails.

    In plan the straight legs return onto the two shoes. The arc centres
    sit well outside the parapet so neither rolled corner cuts into a door.
    """
    line = {"pier": 19.31, "hall": 20.41, "cape": 12.96, "ridge": 10.18}[roof.tag]
    reach = roof.cx
    radius = {"pier": 5.92, "hall": 3.63, "cape": 3.9, "ridge": 2.24}[roof.tag]
    depth = min(1.34, roof.width*.487)
    a = reach-radius

    def track(x, y, cosine, sine):
        return (x, y), (cosine, sine)

    def bends(sign):
        # Ordered towards positive X at the nose.
        for i in range(15):
            angle = .5*math.pi*(i/14 if sign > 0 else i/14 - 1.)
            u, v = math.sin(angle), -math.cos(angle)
            yield track(sign*a+u*radius, -line+radius*(v+1.), u, v)

    axis = [track(-reach, -.217*roof.depth, -1., 0.), *bends(-1), *bends(1),
            track(reach, -.217*roof.depth, 1., 0.)]
    def run(first, last, inner, outer, mat, solid=False):
        corners = ((outer, first), (inner, first), (inner, last), (outer, last))
        rings = [[(x+u*b, y+v*b, z) for b, z in corners] for (x, y), (u, v) in axis]
        m.loft(rings, mat, solid)

    r = depth*.5
    run(1.37, height, -r, r, DARK, True)
    run(1.32, 1.97, -r-.214, r+.312, trim, True)
    run(height-.389, height+.182, -r-.31, r+.74, coat, True)
    run(height-1., height-.495, -r-.09, r+.16, SPAR)
    run(height-.562, height-.405, r-.09, r+.204, light)
    pitch = 2.18
    count = round(2*a/pitch)
    pitch = 2*a/count
    rise = height - 3.21
    for i in range(count):
        u = (i-.5*(count-1))*pitch
        q = m.moved(u, -line-r, 2.076)
        if (i < 2 or i+2 >= count) or (i+1) % 6 == 0:
            q.taper(0, -.136, -.204, pitch-.051, .772, .22,
                    [(0., .21), (.361, 0.), (rise+.226, 0.), (rise+.712, .108)], coat)
            q.box(0, -.537, rise*.723, pitch-.44, .17, .133, ALLOY, cut=.062)
        else:
            q.box(0, -.017, rise*.5, pitch-.075, .26, rise, INK)
            n = max(3, int(rise/.371))
            for j in range(n):
                q.moved(0, -.203, (j+.5)*rise/n).pitched(27.).box(
                    0, 0, 0, pitch-.189, .41, .128, trim)
            q.box(-pitch*.5, -.117, .5*rise, .134, .56, rise+.337, coat)
    for j in (0, 1):
        run(1.87+j*.297, 2.014+j*.297, r-.18, r+.108, ALLOY)
    # The return runs into a bolted cheek rather than ending at the fan guard.
    for sign in (-1, 1):
        m.box(sign*reach, -roof.depth*.24, height*.53+.62,
              depth+.381, 1.21, height-.63, SPAR, True, cut=.19, segments=3)

