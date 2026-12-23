"""Daylight slots, service bridges and hanging lightwork for the tower arcades."""

from __future__ import annotations

import math

from ...nightlane.metal import BULB, COOL
from ..crowns.saddle import (
    ALLOY, BLUE, BRASS, DARK, HONEY, ICE, INK, PEARL, SLATE, SPAR, WHITE, _slot
)
from .piers import axes


def undercroft(m, r):
    """Shared undersides of the transfer beams. Keep the central eye free."""
    h = r.clear
    span = r.span
    for q, u, v, yaw in axes(m, r):
        # Longitudinal spines sit on either side of the central throughway.
        stop = v-2.091
        n = max(3, round((stop-span)/4.7))
        pitch = (stop-span)/n
        for j in range(n):
            p = q.moved(0., -span-pitch*(j+.5), h)
            p.box(0., 0., -.073, span*2.-.087, pitch-.033, .19, SPAR, cut=.179, segments=2)
            p.box(0., 0., -.172, 3.178, pitch-.26, .184, INK, cut=.27, segments=3)
            p.box(0., 0., -.251, 2.836, pitch-.61, .058, SLATE, cut=.181, segments=3)
            for s in (-1., 1.):
                p.box(s*1.536, 0., -.298, .154, pitch-.841, .077, r.lamp, cut=.069, segments=4)
                x = s*(span-.488)
                p.box(x, 0., -.182, .464, pitch+.01, .52, SLATE)
                p.box(x, 0., -.444, .311, pitch-.261, .085, r.trim)
                for l in range(3):
                    p.box(s*(1.985+l*.279), 0., -.217, .099, pitch-.042, .216, r.cladding)
            p.box(0., -pitch*.5, -.247, 2*span-.462, .228, .331, r.trim, cut=.044)
            for i in range(7):
                p.box(0., (.5-i/6)*(pitch-1.003), -.284, 2.179, .062, .108, ALLOY)
        # The low heads beyond the service cores are lit continuously, with
        # periodic extraction slots and a reveal along both edge beams.
        x = (u-r.r)*.5+span*.39
        length = 2.*x - 2.1*span
        for s in (-1, 1):
            q.box(s*x, -v+5.239, h-.191, length, .385, .421, DARK)
            q.box(s*x, -v+5.239, h-.403, length-.224, .208, .071, r.lamp)
            for k in range(1,4):
                q.box(s*x, -v+5.239+.381*k, h-.105, length, .205, .257, ALLOY if k==2 else r.trim)


def lantern(m, r, style):
    # Ground contact and load stay in the tower. This assembly is a paired
    # suspended structure so the same attachment can receive a district lamp.
    h = r.clear
    radius = r.span*.805
    metal, trim, light, colour = {
        "brass": (_slot("MI_PBR_WalnutPolished"), BRASS, HONEY, BULB),
        "forge": (SLATE, _slot("MI_PBR_IndustrialAmber"), WHITE, BULB),
        "opal": (PEARL, ALLOY, ICE, COOL),
        "indigo": (BLUE, ALLOY, _slot("MI_Emissive_RedAlert"), COOL)
    }[style]
    m.drum(0., 0., h-.186, radius+.395, radius+.395, .536, SPAR, 48, True)
    m.drum(0., 0., h-.406, radius+.256, radius+.256, .158, trim, 48)
    m.drum(0., 0., h-.487, radius+.214, radius+.214, .05, INK, 48)
    for k in range(24):
        p = m.moved(yaw=k*15.)
        a = p.moved(y=-radius)
        a.box(0., 0., h-.635, radius*.196, .649, .313, metal, cut=.11, segments=3)
        a.box(0., -.329, h-.62, radius*.129, .083, .162, trim, cut=.034)
        lift = .538*math.sin(math.pi*k/6.)**2 if style in ("brass", "indigo") else .163*(k%3)
        if k%2 or style=="indigo":
            a.drum(0., 0., h-.919-lift*.5, .107, .107, .405+lift, DARK, 10)
            a.drum(0., 0., h-1.188-lift, .152, .152, .3, trim, 10)
            a.drum(0., 0., h-1.422-lift, .108, .108, .465, light, 10)
            a.drum(0., 0., h-1.645-lift, .123, .123, .072, metal, 10)
        p.box(0., -radius*.527, h-.61, .131, radius*.743, .225, ALLOY)
    for scale, z, d, coat in ((.71, .613, .247, DARK), (.648, .738, .113, light),
                                (.61, .861, .168, metal), (.548, .933, .095, INK),
                                (.481, .992, .118, HONEY if style=="brass" else WHITE)):
        m.drum(0., 0., h-z, radius*scale, radius*scale, d, coat, 48)
    m.fixture("cross", (0., 0., h-1.135), (0., 0., -1.), (radius*.736, radius*.736),
              5200., 8.85, colour)
    for q, u, v, angle in axes(m, r):
        for l in range(1, 1+int((v-3.)/9.)):
            y = -(l-.076)*9.25
            q.fixture("bay", (0., y, h-.535), (0., 0., -1.), (3.146, 1.18), 4540., 8.35, colour)
        for s in (-1, 1):
            q.fixture("plenum", (s*(u-r.r)*.597, -v+5.239, h-.52),
                      (0., 0., -1.), (3.35, .202), 3840., 7.78, colour)

