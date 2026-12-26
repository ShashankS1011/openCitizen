"""Serviceable storm galleries and keyed pedestrian decks, in site metres.

The half-road is on the left of arm.a -> arm.b. The signed vehicle
lanes keep right, so the forward end of each traction shoe is at low x.
Split triangles on the original diagonal. Every ribbon and key below is a
piece of the surface itself, with neither a hidden back plate nor an offset.
"""

from __future__ import annotations

from math import ceil, dist


def longitudinal(d, a, b, low, *pieces):
    """Tessellate a section. Across-coordinates at x=a and x=b may differ."""
    start, end = low if isinstance(low, tuple) else (low, low)
    x, y = a / d.length, b / d.length
    for stop, material in pieces:
        lo, hi = stop if isinstance(stop, tuple) else (stop, stop)
        d.cut(
            ((x, start / d.depth), (y, end / d.depth), (y, hi / d.depth), (x, lo / d.depth)), material, 0.0
        )
        start, end = lo, hi


def transverse(d, low, high, at, *pieces):
    """A run of adjacent plates across a dropped crossing."""
    a, b = at if isinstance(at, tuple) else (at, at)
    y, z = low / d.depth, high / d.depth
    for stop, material in pieces:
        c, e = stop if isinstance(stop, tuple) else (stop, stop)
        d.cut(((a / d.length, y), (c / d.length, y), (e / d.length, z), (b / d.length, z)), material, 0.0)
        a, b = c, e


def crossing(d, m, style):
    """Two lock beams bridge a storm gallery at the actual dropped kerb."""
    w, x = d.depth, d.length
    clasp = m.bronze if style.polished else m.steel
    stone = m.pearl if style.polished else m.granite
    # Invert the stone at the tactile transition: light towards a dark
    # industrial crossing, dark beside the pearl civic paving.
    toe = m.granite if style.polished else m.pearl
    # A pair of 28 cm rails. The chamfered brass terminates at both cane strips.
    for start, end in ((0.0, 0.28), (x - 0.28, x)):
        outer = start == 0.0
        i, j = (start, start + 0.155) if outer else (end - 0.155, end)
        d.panel(i / x, j / x, 0.0, w, m.iron)
        i, j = (j, end) if outer else (start, i)
        d.panel(i / x, j / x, 0.0, w, clasp)
    # The raised clean-out castings and illuminated storm gutter keys in
    # street_courses own the ends. Seat each of them in a full backing.
    head, foot = 1.04, w - 2.17
    d.panel(0.28 / x, 1.0 - 0.28 / x, 0.0, head, m.housing)
    d.panel(0.28 / x, 1.0 - 0.28 / x, foot, w, toe)
    n = max(1, round((foot - head) / (2.18 if style.main else 2.7)))
    for i in range(n):
        low, high = head + (foot - head) * i / n, head + (foot - head) * (i + 1) / n
        alloy = m.steel if (i + style.gate) % 3 == 0 else clasp
        tread = m.aggregate if style.repair and i == style.gate % n else stone
        # The clamp tail is offset to the opposite bank at the next tile.
        if (i + style.gate) % 2:
            transverse(d, low, low + 0.13, 0.28, (x - 0.98, m.housing), (x - 0.28, alloy))
        else:
            transverse(d, low, low + 0.13, 0.28, (0.98, alloy), (x - 0.28, m.housing))
        transverse(
            d,
            low + 0.13,
            high,
            0.28,
            ((0.80, 0.38), m.iron),
            ((0.97, 0.55), clasp),
            ((x - 0.40, x - 0.78), tread),
            (x - 0.28, m.housing),
        )


def sill_return(d, m, style):
    """Close the chassis above the 80 cm ramp. No raised lips over the lane."""
    w = d.depth
    d.ribbon(0.0, 0.54, m.grate)
    d.ribbon(0.54, 3.135, m.iron)
    d.ribbon(3.135, w, m.aggregate)


def rail(d, m, style):
    """Conduit flanges aligned with the original powered guides."""
    x = d.length
    d.ribbon(0.0, 0.54, m.grate)
    d.ribbon(0.54, 0.69, m.housing)
    if x < 7.5 or not style.main:
        d.ribbon(0.69, 2.86, m.iron)
    else:
        accent = m.bronze if style.polished else m.steel
        # The angle of the lift wedge reads in the travel direction.
        # A continuous metal scarf runs back from the leading clamp.
        tip = min(1.8, x * 0.17)
        longitudinal(d, 0.0, tip, 0.69, ((1.03, 1.19), m.steel), ((1.69, 1.35), m.housing), (2.86, m.iron))
        longitudinal(d, tip, x, 0.69, (1.19, m.iron), (1.35, accent), (2.86, m.iron))
    d.ribbon(2.86, 3.045, m.bronze if style.main else m.steel)
    n = min(5, max(1, round(x / 13.0)))
    lead = 0.0
    for i in range(n):
        u, t = (i + 0.115) / n, (i + 0.567) / n
        d.panel(lead, u, 3.045, 3.135, m.iron)
        d.panel(u, t, 3.045, 3.135, style.lamp)
        lead = t
    d.panel(lead, 1.0, 3.045, 3.135, m.iron)


def runner(w):
    # The signed right-hand service paths are offset 4.731 m on the wide
    # approaches and 2.897 m on local streets. A composite traffic joint
    # passes outside that path, inside the existing apron hardware.
    return 6.25 if w >= 9.8 else 5.85 if w >= 8.0 else 4.55


def wheelway(d, m, style):
    x, w = d.length, d.depth
    stop = w - 0.52
    r = runner(w)
    shoe = m.granite if style.repair else m.aggregate
    alloy = m.bronze if style.polished else m.steel
    trim = 0.18
    # Cross-staples break up the exposed apron. The lock always returns
    # to the standard flange at the hand-off to the next slab or mitre.
    lead = 0.0
    if x >= 6.0 and style.main:
        lead = min(2.08, x * 0.21)
        longitudinal(
            d, 0.0, lead, 3.135, ((r - 0.61, r - 0.28), shoe), ((r - 0.39, r - 0.13), alloy), (r, m.iron)
        )
    d.ribbon(r, r + trim, m.housing)
    outer = m.granite if style.main else m.aggregate
    n = min(6, max(1, ceil(x / (13.5 if style.main else 17.0))))
    last = 0.0
    for i in range(1, n):
        # The two ends of the cast tie turn back in line with the rain
        # gullies. Sink the clamps into the slab, clear of passing traffic.
        u = x * i / n
        nose = u - (0.52 if style.main else 0.18)
        transverse(d, r + trim, stop, last, ((nose, u), outer), ((nose + 0.21, u + 0.12), m.iron))
        last = (nose + 0.21, u + 0.12)
        if style.main:
            transverse(d, 3.135, r, lead, ((u, nose), shoe), ((u + 0.12, nose + 0.21), m.housing))
            lead = (u + 0.12, nose + 0.21)
    transverse(d, 3.135, r, lead, (x, shoe))
    transverse(d, r + trim, stop, last, (x, outer))
    d.ribbon(stop, w - 0.32, m.iron)
    d.ribbon(w - 0.32, w, m.curb)


def deck(d, m, style, dipped):
    if dipped:
        crossing(d, m, style)
    elif d.length < 1.0:
        sill_return(d, m, style)
    else:
        rail(d, m, style)
        wheelway(d, m, style)


def turn(emit, points, width, m, style):
    """A radial expansion wedge between two carriageways, through the mitre.

    points run from the inside radius to the kerb, each station starting on
    the shared radial seam, ending on the outgoing service lane.
    """
    a, b, c, d = points

    # Irregular shoulder mitres at slip streets should keep their old surface.
    def bend(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    area = [bend(*[points[j % 4] for j in range(i, i + 3)]) for i in range(4)]
    if (
        min(dist(a, b), dist(b, c)) < 1.8
        or dist(c, d) < 0.12
        or min(area) <= 1.0e-4
        and max(area) >= -1.0e-4
    ):
        return False

    def across(u, v):
        return tuple(
            (1 - v) * ((1 - u) * x + u * y) + v * ((1 - u) * q + u * z) for x, y, z, q in zip(a, b, c, d)
        )

    def step(v0, v1, *ends):
        u = t = 0.0
        for stop, slot in ends:
            r, s = stop if isinstance(stop, tuple) else (stop, stop)
            emit((across(u, v0), across(r, v0), across(s, v1), across(t, v1)), slot)
            u, t = r, s

    # Continue the wheel path through each grade change. The visible
    # shoulder panels key directly into the neighbouring mitre rib.
    outer = width - 0.52
    y = (runner(width) - 3.135) / (outer - 3.135)
    h = 0.18 / (outer - 3.135)
    metal = m.bronze if style.polished else m.steel
    # The forging broadens near the mitre and slips underneath the
    # centre of the corner clasp. Avoid metre-wide bright corner paint.
    if not style.main:
        step(0.0, y, ((0.11, 0.16), m.iron), (1.0, m.aggregate))
        step(y, y + h, (1.0, m.housing))
        step(y + h, 1.0, ((0.16, 0.42), m.housing), (1.0, m.aggregate))
        return True
    step(
        0.0,
        y,
        ((0.032, 0.054), m.housing),
        ((0.083, 0.128), metal),
        ((0.215, 0.166), m.iron),
        (1.0, m.aggregate),
    )
    step(y, y + h, (0.30, m.steel), (1.0, m.housing))
    step(y + h, 1.0, ((0.16, 0.48), m.housing), (1.0, m.granite))
    return True
