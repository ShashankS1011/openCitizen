"""The two raised wings and the covered approach below the conserved concourse."""
from __future__ import annotations

import math

from ....waterfront_mesh import rect
from .arcade import bow, hall, pier
from .material import (ALLOY, BLUE, BRASS, COPPER, DARK, DECK, HONEY, PEARL, SLATE, SPAR, STONE, WHITE)
from .skin import loop, rim, stacks, strip

# Elevation, overall width, depth and rounding in original MC6 metres.
WING = (
    (10.21, 55.32, 78.8, 10.4), (15.7, 54.25, 78.1, 10.1),
    (21.2, 53.24, 77.0, 9.83), (26.8, 51.8, 75.4, 9.62),
    (32.7, 48.31, 72.26, 9.17), (38.2, 44.75, 69.82, 8.94),
    (44.1, 40.77, 66.05, 8.6), (50.15, 36.14, 61.94, 8.24))
FORECOURT = ((30.64, 31.82, 54.2, 5.56), (36.71, 37.19, 57.75, 6.1),
             (42.53, 39.72, 58.89, 5.2), (47.96, 38.42, 58.42, 4.05))


def wing(m, seed):
    hall(m)
    stacks(m, WING, seed)
    rim(m, WING[0], ((-.65, -.19), (-.51, .74), (.32, .74), (.54, .065)), SPAR,
        solid=True)
    rim(m, WING[0], ((-.24, .793), (-.081, .793)), BRASS)
    m.loft([loop((z, *WING[0][1:]), span) for z, span in (
        (9.568, .629), (9.706, .629), (9.706, .441),
        (9.568, .441), (9.568, .629))], HONEY, caps=False)
    rim(m, WING[-1], ((-.97, .59), (-.31, 1.02), (.08, .97), (.44, .06)),
        PEARL, solid=True)
    for side in (-1., 1.):
        # The strakes converge on the narrower upper shafts. The lower
        # roots spread the load between pairs of staggered arcade piers.
        q = m.moved(0., WING[3][2]*.5*side, WING[3][0], 90.+side*90.)
        q.box(0., -1.098, -.147, 19.21, .194, .194, ALLOY)
        q.box(0., -1.21, -.147, 18.6, .07, .072, HONEY)
        for bearing in (-1., 1.):
            courses = []
            trim = []
            for z, w, d, r in WING:
                x = side*(w*.5-r-.97)
                y = bearing*(d*.5+.373)
                breadth = 1.04 + (z-30.)**2*.0029
                courses.append(rect(x, y, z, breadth, 1.445, .21, 2))
                trim.append(rect(x, y+bearing*.729, z, .391, .16, .054))
            m.loft(courses, PEARL, True)
            m.loft(trim, BRASS)
        m.loft([rect(side*(w*.5+.24), .0, z, 1.34, 3.04+(z-28.)**2*.012, .4, 2)
                for z, w, d, r in WING], BLUE, True)
        for v in (-1., 1.):
            m.loft([rect(side*(w*.5+.929), v*1.201, z, .25, .293, .094)
                    for z, w, d, r in WING], ALLOY)


def _keel(m):
    """Offset landing shoe, waisted pylon and the bracket under a corner bay."""
    frame = ((-.47, .0, .0, 7.28, 8.31), (1.08, .0, .0, 7.28, 8.31),
             (2.3, .0, .0, 6.6, 7.49), (8.13, .0, .0, 5.74, 6.3),
             (15.07, -.38, .519, 3.97, 5.24), (22.52, -1.12, 1.11, 4.41, 5.92),
             (27.72, -1.67, 1.158, 5.15, 8.89), (30.46, -2.16, 1.91, 6.02, 11.71))
    m.loft([rect(x, y, z, w, d, 1.47, 4) for z, x, y, w, d in frame], PEARL, True)
    m.box(0., 0., .639, 7.478, 8.49, 1.073, SPAR, True, cut=1.57, segments=4)
    m.box(0., 0., 1.244, 7.422, 8.423, .179, ALLOY, cut=1.55, segments=4)
    for side in (-1., 1.):
        m.loft([rect(x+side*w*.5, y, z, .62, d-3.3, .171, 2)
                for z, x, y, w, d in frame[1:]], SLATE, True)
        m.loft([rect(x+side*(w*.5+.31), y, z, .143, .34, .041)
                for z, x, y, w, d in frame[1:]], BRASS)
        m.loft([rect(x+side*(w*.5+.391), y, z, .041, .085, .01)
                for z, x, y, w, d in frame[1:]], WHITE)
    for x in (-.74, .74):
        m.loft([rect(cx+x, y-d*.5, z, .69, .295, .051)
                for z, cx, y, w, d in frame[1:]], SPAR)
    m.loft([rect(cx, y-d*.5-.118, z, .299, .131, .035)
            for z, cx, y, w, d in frame[1:]], COPPER)
    for z in (1.74, 1.99, 2.24):
        m.box(0., -4.01, z, 3.892, .54, .104, DARK, cut=.122)
    for s in (-1., 1.):
        m.beam((-1., .81, 19.47), (-2.09, 1.25+8.3*s, 30.4), .948, ALLOY,
               depth=1.65, solid=True, n=6)


def _covered_walk(m):
    # Folding aluminium shell over the public path. Broad ribs arch clear
    # of people and enter the side piers on both sides of the concourse.
    spring = ((-15.61, 9.17), (-11.497, 9.57), (-8.04, 10.792), (-4.16, 11.635),
              (0., 11.863), (4.16, 11.635), (8.04, 10.792), (11.497, 9.57),
              (15.61, 9.17))
    bow(m, spring, -61.56, 39.57, .498, BLUE, solid=True)
    for j in range(11):
        y = -81.4+j*3.96
        size = .61 if j % 5 == 0 else .262
        bow(m, spring, y, size+.12, size+1.08, ALLOY)
        bow(m, [(x, z-size*.5-.53) for x, z in spring], y, size*.74, .104,
            HONEY if j % 5 else WHITE)
    bow(m, spring, -81.726, .21, .764, SPAR)
    bow(m, spring, -81.838, .059, .352, BRASS)
    bow(m, spring, -81.871, .071, .105, HONEY)
    for side in (-1., 1.):
        q = m.moved(14.81*side, -61.56, 0., 90.*side)
        pier(q)
        q.box(0., 0., 9.451, 39.892, 2.17, .907, SPAR, True, cut=.628, segments=2)
        q.box(0., -1.124, 9.457, 38.796, .119, .314, BRASS)
        for sign in (-1., 1.):
            q.beam((2.*sign, 0., 9.31), (10.92*sign, 0., 19.36),
                   1.01, SLATE, 1.34, solid=True, n=6)


def _pendant(m):
    """Suspended armillary at the front of the raised terminal."""
    m.beam((0., 0., 5.97), (0., 0., 9.6), .48, SLATE, n=12)
    m.drum(0., 0., 6.516, .98, .98, .7, BRASS, 16)
    m.drum(0., 0., 9.115, 1.54, 1.54, 1.28, SPAR, 16)
    for tilt, radius, depth, slot in ((74., 6.51, .504, BRASS),
                                      (74., 6.076, .21, HONEY),
                                      (-37., 5.72, .574, ALLOY),
                                      (14., 4.782, .236, COPPER)):
        q = m.pitched(tilt)
        q.ring(0., 0., 0., radius, radius, .374, depth, slot, 56)
    m.drum(0., 0., .0, .265, .265, 12.693, SPAR, 12)
    m.beam((-6.417, 0., 0.), (6.417, 0., 0.), .229, BRASS, n=8)
    for x in (-6.36, 6.36):
        m.drum(x, 0., .0, .376, .376, .467, ALLOY, 12)
    m.loft([[(1.335*math.sin(math.pi*k/12)*math.cos(math.tau*i/24),
              1.335*math.sin(math.pi*k/12)*math.sin(math.tau*i/24),
              -2.695*math.cos(math.pi*k/12)) for i in range(24)]
            for k in range(1, 12)], WHITE)
    for z in (-2.697, 2.697):
        m.drum(0., 0., z, .581, .581, .438, BRASS, 16)


def _landing(m):
    """Keep the 48.8 m terminal level. Two real stair flights reach the
    55.6 m observation ledge, either side of the original central aisle."""
    m.box(0., -55.92, 47.898, 37.89, 58.352, .392, SLATE, True, cut=2.2, segments=3)
    m.box(0., -27.01, 48.327, 29.92, 2.168, .899, STONE, True)
    m.box(0., -26.83, 55.234, 29.54, 1.94, .682, SPAR, True, cut=.395)
    m.box(0., -27.76, 55.174, 27.091, .184, .206, BRASS)
    strip(m.moved(0., -26., 51.898), 0., 13.4, 4.571, 3, 37)
    for s in (-1., 1.):
        q = m.moved(10.78*s, -44.04, 48.8, side=s)
        q.box(5.124, -11.86, -.538, 1.889, 55.64, 1.001, DECK, True)
        for step in range(48):
            h = (step+1)*(6.8/48)
            q.box(0., (step+.5)*.34, (h-.05)*.5, 4.86, .34, h+.05,
                  STONE if step % 5 else ALLOY, True)
        for edge in (-2.54, 2.54):
            q.beam((edge, 0., 0.), (edge, 16.32, 6.8), .436, SLATE, .482, solid=True)
            q.beam((edge, 0., 1.62), (edge, 16.32, 8.42), .169, BRASS, .217, solid=True)
            for j in range(9):
                q.box(edge, j*2.04, j*.85+.827, .143, .179, 1.66, SPAR)
            q.beam((edge, 0., .196), (edge, 16.32, 6.996), .061, HONEY, .137)
        m.box(s*7.25, -26.37, 52.09, 1.101, .982, 6.913, PEARL, True, cut=.19)


def concourse(m):
    _covered_walk(m)
    for side in (-1., 1.):
        _keel(m.moved(14.53*side, -75.14, 0., side=side))
        _keel(m.moved(14.53*side, -49.48, 0., 180., -side))
    _pendant(m.moved(0., -75., 21.071))
    frame = m.moved(0., -56.25)
    stacks(frame, FORECOURT, 53)
    rim(frame, FORECOURT[0], ((-.778, -.22), (-.254, .962), (.1, .962), (.722, .51)),
        SLATE, solid=True)
    rim(frame, FORECOURT[0], ((-.184, .998), (.018, .998)), BRASS)
    rim(frame, FORECOURT[2], ((-.413, .43), (-.362, .67), (.133, .67), (.231, .197)),
        PEARL)
    rim(frame, FORECOURT[-1], ((-.358, .71), (-.04, .79), (.225, .701)), ALLOY)
    _landing(m)
