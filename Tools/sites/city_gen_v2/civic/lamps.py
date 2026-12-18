"""Practical lighting fitted to the orrery, gallery rails, tidal relief and portico.

Lengths in metres in the *room* frame until placement. Group lamps only
when all faces share the same colour and fixture. The portal is open to
the sun. Light from the inner banks stops short of the outer colonnade.
"""

from math import hypot

AMBER = (1.0, 0.706, 0.434)
IVORY = (1.0, 0.873, 0.742)
SKY = (0.687, 0.841, 1.0)
X = (1, 0, 0)
Y = (0, 1, 0)
Z = (0, 0, 1)


def practicals():
    """Point, normal, long axis, size, flux, reach, colour and contact shadow."""
    # Lower amber globe, then four segments of the outer luminous ring.
    yield (0, 15, 12.625), (0, 0, -1), X, 1.16, 1.16, 42800, 10.8, AMBER, True
    for s in (-1, 1):
        yield (s * 4.26, 15, 14.829), (s * 0.47, 0, -1), Y, 2.2, 0.18, 43900, 13.2, IVORY, False
        yield (0, 15 + s * 4.26, 14.829), (0, s * 0.45, -1), X, 2.2, 0.18, 42300, 12.6, IVORY, False
        # Only bays 1 and 3 have luminous glass. Light across the edge of
        # the benches in a cooler white, with a warm rail at aisle height.
        for y in (17.125 - 5.146, 17.125 + 5.146):
            yield (s * 17.606, y, 13.837), (-s, 0, -1.09), Y, 4.2, 0.455, 46800, 13.4, SKY, False
        yield (s * 17.561, 17.125, 8.589), (-s, 0, -0.58), Y, 4.13, 0.087, 9100, 8.4, AMBER, False
        # The inner sun is recessed above the rostrum. Twin curved sides
        # light the cedar lectern rather than passing through the inlay.
        yield (s * 2.182, 29.414, 13.063), (-s * 0.28, -1, -0.86), (0, -0.86, 1), 1.28, 0.06, 14600, 8.72, IVORY, False
        yield (s * 6.406, 0.148, 10.676), (-s, 0.27, 0), Z, 6.98, 0.176, 19100, 10.25, IVORY, False
        for x in (4.2, 15.0):
            yield (s * x, -7.216, 9.91), (0, -1, 0), Z, 2.1, 0.37, 10400, 8.7, AMBER, False


def installed(origin):
    if origin[3] != 0:
        raise ValueError("Capitol long axes require the surveyed north frontage")
    for pos, normal, axis, w, h, lumens, reach, colour, shadow in practicals():
        point = [round(a + b, 5) for a, b in zip(origin, pos)]
        aim = [round(x / hypot(*normal), 8) for x in normal]
        panel = dict(point=point, aim=aim, axis=[round(a / hypot(*axis), 8) for a in axis], width_m=w, height_m=h,
                     lumens=lumens, reach_m=reach, shadow=shadow)
        yield dict(kind="meridian_fixture", point=point, panels=[panel], colour=list(colour),
                   lumens_suggested=round(lumens / 2.8), radius_m=reach, source_radius_m=min(w * 0.36, 0.81))
