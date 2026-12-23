"""The lower arcade. Viable aisle widths are set before placing bearings."""

from __future__ import annotations

from ..crowns.saddle import (
    ALLOY, DARK, INK, IRON, SLATE, SPAR, _slot
)

STONE = _slot("MI_PBR_TerrazzoTile")
TILE = _slot("MI_PBR_CeramicSlateTile")
MATT = _slot("MI_PBR_SCInt_FloorDeckMatte")
WALK = .157


def foundation(m, r):
    # The original bottom is retained at -20 m, well below the street.
    # At the road a shallow 17 mm nosing ends on the public terrace.
    m.taper(0., 0., -20., r.x*2., r.y*2., r.r,
            [(0., .246), (20.067, .246), (20.135, .24), (20.+WALK, .335)],
            TILE if r.tag in ("ridge", "cape") else STONE, True, n=r.n)
    # Flooring is expressed as flush insets with no raised collision seams.
    for x, y, angle in ((r.x, r.y, 0.), (r.y, r.x, 90.)):
        q = m.moved(yaw=angle)
        w = r.span
        for sign in (-1., 1.):
            q.box(0., sign*(w-.76), WALK+.003, 2*x-1.9, .038, .007, r.trim)
            q.box(0., sign*(w-.43), WALK+.004, 2*x-1.88, .116, .01, INK)
            length = x-w-1.61
            start = w+.55
            n = int(length/1.79)
            for i in range(n):
                s = (start+(i+.5)*length/n)*sign
                q.box(s, 0., WALK+.001, length/n-.026, w*2.-2.38, .009,
                      STONE if r.tag in ("ridge", "cape") else MATT, cut=.13, segments=2)
                for side in (-1., 1.):
                    q.box(s, side*(w-.941), WALK+.004, length/n-.171, .139, .011, SLATE)
    m.drum(0., 0., WALK+.012, r.span+.294, r.span+.294, .011, DARK, 48)
    for radius, h, mat in ((.96, .02, r.trim), (.916, .024, SPAR), (.84, .027, MATT)):
        m.drum(0., 0., WALK+h, radius*r.span, radius*r.span, .005, mat, 56)


def pier(q, r, weight=1., joint=True):
    """Splayed head, twin laminations, and a light recessed into the outer rib."""
    h = r.clear
    width = weight*1.72
    depth = 1.91
    q.taper(0., 0., WALK-.044, width+.575, depth+.52, .54,
            [(0., 0.), (.227, 0.), (.31, .08), (.48, .083), (.607, .221)], IRON, True, n=3)
    q.taper(0., 0., .634, width+.139, depth+.124, .418,
            [(0., 0.), (.42, .008), (.61, .127), (1.66, .155),
             (h-2.28, .155), (h-1.64, .045), (h-1.19, -.12), (h-.618, -.33)],
            r.cladding, True, n=3)
    for rot in (0., 180.):
        p = q.moved(yaw=rot)
        centre = (h-1.39)*.5+1.064
        face = -.5*depth+.103
        p.box(0., face, centre, .639, .29, h-1.74, SPAR, cut=.092, segments=3)
        p.box(0., face-.148, centre, .433, .059, h-2.026, INK, cut=.026)
        p.box(0., face-.19, 2.971, .138, .048, 2.315, r.lamp, cut=.022)
        for sign in (-1., 1.):
            p.box(.294*sign, face-.115, centre, .073, .114, h-2.052, r.trim, cut=.021)
        for i in range(3):
            p.box(0., face-.203, 1.38+.138*i, .312, .056, .05, ALLOY)
    if joint:
        # Outward struts only start above the pedestrian envelope.
        for d in (-1., 1.):
            for y in (-.485, .485):
                a = (d*.42, y, h-2.286)
                b = (d*2.57, y, h-.295)
                q.beam(a, b, .358, SPAR, depth=.306, solid=True)
                q.beam((a[0]+d*.17, y, a[2]), (b[0]+d*.17, y, b[2]), .084, r.trim, depth=.32)
    q.box(0., 0., h-.206, width+2.69 if joint else width+.901, 2.67, .425, DARK, True, cut=.36, segments=3)
    q.box(0., 0., h-.418, width+1.16, 2.351, .12, r.trim, cut=.34, segments=3)


def axes(m, r):
    for width, depth, angle in ((r.x, r.y, 0.), (r.y, r.x, 90.), (r.x, r.y, 180.), (r.y, r.x, 270.)):
        yield m.moved(yaw=angle), width, depth, angle


def sides(m, r):
    for q, u, v, yaw in axes(m, r):
        x0 = r.span+1.573
        # Space each bay out from the mouth of the arcade. Never stretch a
        # decorative module to its new pitch or place a pier on the diagonal.
        distance = u-r.r+.355-x0
        count = max(1, round(distance/9.6))
        for j in range(count+1):
            x = x0 + j*distance/count
            for sign in (-1., 1.):
                pier(q.moved(sign*x, -v+2.884), r, 1.218 if not j else .917)
        p = q.moved(0., -v+2.884)
        length = (u-r.r)*2.+2.
        p.box(0., 0., r.clear-.21, length, 1.73, .493, IRON, True, cut=.16)
        p.box(0., -.937, r.clear-.255, length, .182, .472, r.cladding, cut=.083)
        p.box(0., -1.04, r.clear-.208, length-.12, .04, .071, r.trim)
        if r.n == 1:
            # One diagonal rib right on the bevel, facing the cross street.
            t = .5*r.r + 2.11
            pier(q.moved(u-t, -v+t, yaw=45.), r, .82, False)

