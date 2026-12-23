"""Edge goods, side paving and service fittings on the two transfer levels."""
from __future__ import annotations

from ....waterfront_mesh import rect
from .material import (ALLOY, BLUE, BRASS, DECK, HONEY, INK,
                       SLATE, SPAR, WHITE)
from .arcade import settee


def _apron(m, y, width, length, wide):
    # The same municipal surface sits at two different local levels.
    # Bury the flared bottom in both. Keep pedestrian centrelines on the
    # actual survey tile, with a gently bevelled service shoulder beside it.
    m.loft([rect(0., y, z, width+r, length+r, .25+r*.5, 2)
            for z, r in ((.076, .982), (.248, .0))], DECK if wide else SLATE, True)
    for side in (-1., 1.):
        m.box(side*(width*.5-.149), y, .239, .125, length-.53, .057,
              BRASS if side < 0. else SPAR)
    if wide:
        m.box(-.51*width*.5, y, .24, .707, length-.043, .043, SPAR)
        for end in (-1., 1.):
            p = m.moved(.58, y+end*(length*.5-.557))
            p.box(0., 0., .232, 1.536, .55, .069, INK, cut=.13)
            for j in range(6):
                p.box((j-2.5)*.23, 0., .265, .119, .391, .039, ALLOY)
    else:
        for j in (-1., 0., 1.):
            m.box(0., y+j*.356, .237, .476, .179, .071, INK, cut=.056)


def ground(m):
    for side in (-1., 1.):
        for half in (-1., 1.):
            for angle, n in ((0., 5), (90., 4)):
                q = m.moved(42.*side, 0., 0., angle + 90.-90.*half)
                for s in (-1., 1.):
                    p = q.moved(s*3.05, 0., side=s)
                    for i in range(n):
                        if not angle and i == 1:
                            continue  # Keep the seat approach on the municipal floor.
                        _apron(p, -7.41-i*6.108, 1.19, 5.23, False)
        walk = m.moved(7.506*side, -61.536, side=side)
        for i in (-3, -2, -1, 1, 2, 3):
            _apron(walk, i*5.288, 5.032, 4.246, True)
        # Built-in waiting seats behind the boarding apron. Neither the
        # inlaid strips nor the furniture blocks either approach.
        q = m.moved(side*13.89, -61.56, yaw=-90.*side)
        q.box(0., -.264, 1.273, 7.36, 1.26, 2.582, BLUE, True, cut=.52, segments=3)
        q.box(0., -.221, 2.596, 7.207, 1.328, .193, ALLOY, cut=.53, segments=3)
        q.box(0., -.878, 2.439, 5.759, .09, .119, WHITE)
        settee(q.moved(y=-.916))
        for x in (-3.16, 3.16):
            q.box(x, -.42, 1.486, .174, .956, 2.46, BRASS)
            q.box(x, -.915, 1.653, .106, .055, 1.408, HONEY)


def _bollard(p):
    p.loft([rect(0., -.11*h, z, w, h, .17, 2) for z, w, h in (
        (48.35, .85, 1.373), (50.53, .85, 1.373), (51.307, .42, .713))],
        SLATE, True)
    p.box(0., .0, 51.124, .26, 1.011, .394, HONEY, cut=.087, segments=2)
    p.box(0., -.079, 51.375, .475, 1.055, .119, BRASS, cut=.188, segments=2)


def terrace(m):
    for side in (-1., 1.):
        q = m.moved(17.5*side, -56., 0., side=side)
        q.box(0., .0, 50.273, .546, 52.14, .123, ALLOY)
        for j in (-2., -1., 0., 1., 2.):
            _bollard(q.moved(y=11.926*j))
        # Service lanes flank the open deck. Keep the conserved mooring
        # couplings, centre aisle and both stair landings free.
        p = m.moved(8.258*side, -64.91, 48.8, side=side)
        for k in range(-2, 3):
            lane = p.moved(y=k*7.119)
            lane.box(0., .0, -.071, 4.377, 6.989, .224, SLATE, True, cut=.676, segments=3)
            lane.box(0., .0, .026, 3.916, 6.466, .06, DECK, cut=.47)
            lane.box(-1.562, .0, .054, .129, 6.097, .047, BRASS)
            for edge in (-1., 1.):
                lane.box(.5, edge*2.594, .055, 1.62, .304, .038, SPAR)
        # An underlit valance is built into the upper bridge.
        q = m.moved(side*7.17, -26.921, 51.913, side=side)
        q.box(.0, -.438, .0, .764, 1.665, 6.458, BLUE, True, cut=.193)
        q.box(.0, -1.302, .0, .283, .171, 5.46, ALLOY)
        q.box(.0, -1.419, .0, .085, .119, 4.83, HONEY)
    m.box(0., -27.136, 54.571, 15.368, 3.041, .584, SPAR, True, cut=.697, segments=3)
    m.box(0., -28.585, 54.531, 13.71, .293, .186, BRASS, cut=.123)
    m.box(0., -27.87, 54.261, 12.553, .37, .147, WHITE)
    for x in (-2.235, 2.235):
        m.box(x, -26.461, 51.355, .167, 1.113, 5.667, ALLOY)


def antennae(m):
    """Seat the conserved mast rings on paired cross braces."""
    for x, y, scale, rows in (
        (-26.5, 2., .64, (397.36, 403.12, 408.24)),
        (26.5, -2., 1., (406., 415., 423.))):
        for z, length in zip(rows, (2.73, 1.993, 1.31)):
            m.beam((x-.5*length*scale, y, z), (x+.5*length*scale, y, z),
                   .17, ALLOY, n=6)
