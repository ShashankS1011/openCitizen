"""Public turns behind the slope of a vault. The clerk can get behind the
register by going around the actual worktop, without walking through it.
Independent of the connection between this house and the street network."""

from __future__ import annotations

from . import gallery, lining, stalls


def customer(h):
    x, y = stalls.pos(h)
    return x, y - 0.818, 0.0


def server(h):
    x, y = stalls.pos(h)
    return x, y + 0.812, 0.0


def entrance(h):
    """First point is inside the municipal pavement overlap."""
    x, y, z = customer(h)
    for p in [(0.0, lining.LIP + 0.027), (0.0, 0.0)]:
        yield *p, lining.ramp_z(h, *p)
    for k in range(1, 5):
        p = (x * k / 4.0, lining.THROAT * k / 4.0)
        yield *p, lining.ramp_z(h, *p)
    if h.depth > 5.0:
        yield x, y - 0.994, z
    yield x, y - 0.064, z
    yield x, y, z


def counter(h):
    x, y, z = customer(h)
    aisle = min(1.351, 0.25 * h.width + 0.253)
    steps = [
        (x, y, z),
        (x + aisle, y, 0.0),
        (x + aisle, h.depth - 1.157, 0.0),
        (x + 1.242, h.depth - 0.909, 0.0),
        (x + 0.976, h.depth - 0.719, 0.0),
        server(h),
    ]
    return steps


def overlook(h):
    if not h.loft:
        return
    lane = entrance(h)
    yield next(lane)
    yield next(lane)
    yield (0.0, lining.THROAT, 0.0)
    yield (0.0, 2.413, 0.0)
    yield from gallery.route(h)


def routes(h):
    yield "counter", list(entrance(h))
    yield "staff", counter(h)
    if h.loft:
        yield "gallery", list(overlook(h))
