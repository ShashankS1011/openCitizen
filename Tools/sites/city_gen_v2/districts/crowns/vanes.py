"""Tapered heat shields and asymmetric condenser banks for exposed roofs."""

from __future__ import annotations

import math

from ...waterfront_mesh import rect
from .fascia import fascia
from .saddle import (
    ALLOY, BRASS, BLUE, COPPER, DARK, HONEY, ICE, INK, IRON,
    PAINT, PEARL, SLATE, SPAR, WHITE, foil, pair, tip,
)


def _blade(q, w, d, h, coat, trim, lens):
    """Swept, tapering weather shield with a replaceable leading edge."""
    def line(t):
        return (.16*w + .135*h*t*t, (.23*t**2-.09*t)*d, 1.84 + t*h,
                (.86-.41*t*t)*w, d*(1.-.59*t**1.52))

    def edge(t, sign=-1):
        x, y, z, width, chord = line(t)
        return x, y + sign*chord*.495, z

    foil(q, [line(j/18) for j in range(19)], coat)
    for sign in (-1, 1):
        path = [edge(j/18, sign) for j in range(19)]
        q.cable(path, .16, trim)
        for k in range(4):
            a = .41 + k*.146
            q.cable([(x, y+.065*sign, z) for x, y, z in (edge(a+j*.026, sign) for j in range(6))],
                    .087, lens if k in (1, 3) else INK)
    # Horizontal fin breaks on the outer flank. Cap the leading and trailing
    # edges before the corner rounds rather than hanging the fins in space.
    for j in range(17):
        t = .105 + .049*j
        x, y, z, width, chord = line(t)
        r = q.moved(x+width*.5, y, z)
        length = chord - min(width, chord)*.67
        r.box(0, 0, 0, .145, length, .14, SPAR, cut=.042)
        if j in (3, 11, 12):
            r.box(.063, 0, .04, .115, length-.19, .066, lens if j == 12 else trim)
    x, y, z, width, chord = line(1.)
    q.box(x, y, z, width+.047, chord+.08, .148, trim, cut=width*.25, segments=3)
    tip(q, x, y, z+.14)


def sail(m, roof):
    """Two unequal ribs on either side of a return-air slot."""
    _sweep(m, roof)
    fascia(m, roof, 9.36, BLUE, BRASS, WHITE)
    for q, side in pair(m, roof, BLUE, BRASS):
        w, d = roof.width, roof.depth
        scale = 1. if side < 0 else .59
        for k, (y, chord, h) in enumerate(((-.19, .472, 1.), (.209, .28, .565))):
            _blade(q.moved(y=y*d), w*.87, d*chord, scale*h*roof.top,
                   PEARL if k == 0 else SLATE, BRASS, WHITE)
        # An open cooling slot runs the full length of the inside face.
        x = -.326*w
        q.box(x, 0, 2.93, w*.213, d*.79, 2.06, DARK, True, cut=.14)
        for j in range(5):
            q.box(x-w*.124, 0, 2.27+.357*j, .215, d*.75, .122, ALLOY, cut=.035)
        q.box(x, d*.361, 3.952, w*.193, .35, .098, ICE)


def condenser(m, roof):
    """A hot supply header and a cold return bank with different service heights."""
    _hot_return(m, roof)
    fascia(m, roof, 6.82, SLATE, ALLOY, HONEY)
    for q, side in pair(m, roof, SLATE, ALLOY):
        w, d = roof.width, roof.depth
        count = 5 if d > 23 else 4
        pitch = (d-3.)/count
        r = min(.368*w, .378*pitch)
        q.box(0, 0, 2.58, w*.78, d-2.61, 1.36, DARK, True, cut=.4, segments=3)
        for j in range(count):
            y = pitch*(j-(count-1)*.5)
            h = roof.top*(.385 + .327*((j*7+3) % 5)/4.)
            if side < 0:
                h *= .697
            q.drum(0, y, (h+3.)*.5, r*.89, r*.89, h-3., IRON, 18, True)
            # A rolled annular stack with a real open mouth, dark insert and lip.
            c = q.moved(y=y, z=h)
            c.lathe([(-.84*r, .87*r), (-.52*r, 1.14*r), (.33*r, 1.14*r),
                     (.49*r, 1.02*r), (.49*r, .78*r), (-.69*r, .75*r)], ALLOY, n=24, caps=False)
            c.drum(0, 0, .021, .761*r, .761*r, .048, INK, 24)
            c.drum(0, 0, -.33*r, 1.163*r, 1.163*r, .233*r, COPPER, 24)
            for k in range(5):
                c.drum(0, 0, -(1.+k*.268)*r, .96*r, .96*r, .114*r,
                       HONEY if k == 2 and (j+side) % 2 == 0 else SPAR)
            q.drum(0, y, 3.6, r*1.09, r*1.09, 1., PAINT, 20)
            for k in range(7):
                angle = math.tau*k/7.
                x0, y0 = r*.91*math.sin(angle), y+r*.91*math.cos(angle)
                q.beam((x0, y0, 4.), (x0, y0, h-1.13*r), .13, SLATE, n=6)
            if j == (count-1 if side > 0 else 0):
                tip(c, 0, -.93*r, .53*r)
            if j:
                z = 5.208
                q.beam((0, y-pitch, z), (0, y, z), r*.85, COPPER, n=12)
                q.beam((0, y-pitch*.6, z), (0, y-pitch*.4, z), r*1.05, SPAR, n=12)


def _sweep(m, roof):
    """Scoop the exposed fan line into a pair of asymmetric intake shoulders."""
    clear = 11.37 if roof.tag in ("pier", "hall") else 8.
    for side in (-1, 1):
        # Sweep outboard, from the central cut up to the fin. Narrower on
        # the leeward side. The pitched returns carry the crown onto its pier.
        length = roof.cx
        depth = roof.depth
        y = -max(4.44, depth*.253)
        w = depth*.349
        gap = .071 if side < 0 else .271
        rise = (.464 if side < 0 else .118) * roof.top
        model = m.moved(side=side)
        q = model.section()
        def run(t):
            return y+.054*depth*t, clear+rise*t*t, length*(gap+(1-gap)*t)
        def shell(z, width, dz, mat, solid):
            sections = []
            for j in range(17):
                v, h, x = run(j/16)
                sections.append(rect(v, h+z, x, width, dz, .231, 3))
            q.loft(sections, mat, solid)
        shell(0., w, 1.66, BLUE, True)
        shell(.963, w+.188, .496, PEARL, True)
        shell(-.53, w+.136, .297, BRASS, False)
        for b in (-1, 1):
            q.cable([(v+b*w*.5, h+.119, x) for v, h, x in (run(j/16) for j in range(17))], .137, ICE)
        for j in range(12):
            i = j/12
            q.loft([rect(v, h+1.249, x, w-.548, .149, .064, 2)
                    for v, h, x in (run(i+t/12) for t in (.027, .51, .973))], SLATE)
        model.beam((length, y, 3.), (length, y+depth*.054, clear+rise),
                   .53*roof.width, DARK, .174*depth, True)
        # Banking spars are inset so the mast and radome behind remain clear.
        model.beam((length, y, clear-3.), (.55*length, y, clear+rise*.244),
                   .81, ALLOY, .64, True)


def _hot_return(m, roof):
    """Alternating insulated cross-drums meet a pressure header above the fans."""
    span = roof.cx
    deck = 10.86 if roof.tag in ("pier", "hall") else 7.46
    y = -.23*roof.depth
    length = span*2
    for i, (t, r) in enumerate(((0., 1.02), (2.16, .725), (-1.938, .613))):
        q = m.section(-span, y+t, deck-r*.45)
        q.drum(0, 0, span, r, r, length, SPAR if i else IRON, 16, True)
        for j in range(11):
            at = length*(j+1)/12
            q.drum(0, 0, at, r*1.17, r*1.17, .187, ALLOY, 16)
            if not i or j % 2:
                q.drum(0, 0, at+.361, r*1.071, r*1.071, .259, PAINT, 16)
    for x in (-1, 1):
        q = m.moved(x*span, y, deck-.783)
        q.box(0, 0., 0., roof.width*.844, 6.161, 3.47, SLATE, True, cut=.51, segments=2)
        q.box(x*roof.width*.417, 0., .041, .224, 4.87, 2.56, INK, cut=.084)
        for j in range(14):
            q.box(x*(roof.width*.417+.16), (j-6.5)*.346, .12, .213, .269, 2.066, ALLOY)
    for i in range(3):
        x = (i-1)*.44*span
        q = m.moved(x, y+.12, deck+.361)
        q.box(0, 0., .041, 2.63, 6.294, .54, DARK, True, cut=.36)
        q.box(0, 0., .401, 1.84, 5.73, .347, PAINT, cut=.28)
        for j in range(7):
            q.box(0., (j-3)*.706, .578, 1.68, .538, .096, SPAR)

