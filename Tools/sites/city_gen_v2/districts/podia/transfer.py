"""Occupied transfer storeys at the waist of the original Meridian towers."""

from __future__ import annotations

import math

from ...waterfront_mesh import rect
from ...windward import panes
from ..crowns.saddle import ALLOY, DARK, INK, IRON, SLATE, SPAR


def facets(m, section, inset, pitch):
    """Exterior to the local south. A single run wraps each return."""
    r = section
    ring = rect(0., 0., 0., 2*(r.x-inset), 2*(r.y-inset), r.r-inset, r.n)
    for i, ((x, y, _), (u, v, _)) in enumerate(zip(ring, ring[1:]+ring[:1])):
        length = math.hypot(u-x, v-y)
        count = max(1, round(length/pitch))
        angle = math.degrees(math.atan2(v-y, u-x))
        for j in range(count):
            f = (j+.5)/count
            yield m.moved(x+(u-x)*f, y+(v-y)*f, yaw=angle), length/count, i, j, count


def ribbon(m, r, low, high, inset, coat, structural=False):
    w, d = 2*(r.x-inset), 2*(r.y-inset)
    h = high-low
    lip = min(.138, h*.22)
    m.taper(0, 0, low, w, d, r.r-inset, [
        (0., lip), (lip, 0.), (h-lip, 0.), (h, lip)
    ], coat, structural, n=r.n)


def bay(q, r, width, z0, z1, index, level):
    """Deep mullions with a separate opening light and a reveal on all sides."""
    z = (z0+z1)*.5
    h = z1-z0
    q.box(0., .16, z, width+.06, .36, h+.012, INK)
    q.box(-.5*width, -.098, z, .136, .39, h+.035, SPAR)
    q.box(-.5*width, -.307, z, .087, .06, h-.12, r.trim)
    if width > .83:
        panes.window(q, 0., -.039, z, width-.092, h-.16,
                     (index*7+level*3+index//5) % 16, (index//2+level)%4)
        if width > 2.52:
            x = width*(.23 if index % 5 else -.24)
            q.box(x, -.118, z, .052, .165, h-.06, DARK)
            q.box(0., -.119, z1-.594, width, .154, .06, SLATE)
    if index % 7 in (4, 5) and width > 2.:
        q.box(.24*width, -.162, z1-.366, .275*width, .32, .53, DARK)
        for i in range(5):
            q.box(.24*width, -.374, z1-.18-.094*i, .248*width, .139, .028, ALLOY)


def midriff(m, r):
    d = r.clear
    count = 1 if r.z-d < 6.5 else 2
    # Cap the original shaft and transfer the concentrated loads to the
    # pierced arcade below. There is no walkable deck in this volume.
    ribbon(m, r, r.z-.82, r.z+.056, -.042, r.cladding, True)
    ribbon(m, r, r.z-.795, r.z-.683, -.118, r.trim)
    ribbon(m, r, d, d+.61, .036, SPAR, True)
    ribbon(m, r, d+.322, d+.77, -.177, r.cladding)
    ribbon(m, r, d+.126, d+.247, -.121, r.trim)
    a, b = d+.624, r.z-.69
    m.box(0., 0., (a+b)*.5, (r.x-1.24)*2., (r.y-1.24)*2., b-a,
          IRON, True, cut=r.r-1.27, segments=r.n)
    if count == 2:
        z = (a+b)*.5
        ribbon(m, r, z-.24, z+.22, .339, DARK)
        ribbon(m, r, z+.041, z+.15, .09, r.trim)
    for i, (q, width, facet, j, n) in enumerate(facets(m, r, .875, 3.16)):
        index = i*5+facet*3+j
        for l in range(count):
            bay(q, r, width, a+(b-a)*l/count, a+(b-a)*(l+1)/count, index, l)
        # The housing has real depth. Work bays have louvres and services.
        blade = r.tag in ("cape", "ridge")
        if n >= 4 and ((j == n-1 or j == 0) if blade else (j % 4 == 1)):
            p = q.moved(-width*.5, -.605)
            p.box(0., 0., (a+b)*.5, .46, 1.118, b-a+.09, r.cladding, cut=.108, segments=3)
            p.box(0., -.58, (a+b)*.5, .216, .111, b-a-.42, DARK, cut=.027)
            p.box(0., -.641, (a+b)*.5, .047, .024, b-a-.734, r.trim)
        if width > 1.15:
            q.box(0., -.403, a+.159, width+.033, .774, .115, ALLOY)
        if index % 9 in (1, 2) and width > 2.82:
            for k in range(4):
                q.box(0., -.49, b-.282-k*.162, width-.19, .436, .044, r.trim)
    # Annular shadow gap and independent equipment doors in the soffit.
    for i, (q, width, f, j, n) in enumerate(facets(m, r, .9, 5.)):
        if width < .74:
            continue
        q.box(0., .21, d-.045, width-.05, 1.366, .176, DARK, cut=.065)
        k = width-.26
        q.box(0., .24, d-.143, k, 1.051, .04, SLATE, cut=.11, segments=2)
        if width > 1.29:
            q.box(0., .132, d-.182, k*.63, .38, .106, INK, cut=.091, segments=3)
            q.box(0., .13, d-.238, k*.57, .114, .021, r.lamp, cut=.051, segments=3)
            for off in (-.417, .417):
                q.box(off*k, .28, d-.174, .118, .727, .055, r.trim)

