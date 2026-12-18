"""Nine short-range work lights, paired with physical lenses on the quay.

The old point-light fallback receives the same intended source flux and
radius. No shadow-casting or volumetric lamps over the shipping lane.
Distant channels, spar tops and starboard bearings rely on emissive trim.
"""

from __future__ import annotations

import math

from . import layout, wing, canal, wall, ladder
from ..civic.lamps import AMBER, IVORY, X


def turn(pose, v):
    t = math.radians(pose[3])
    c, s = math.cos(t), math.sin(t)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, float(v[2]))


def offset(pose, delta):
    return tuple(a + b for a, b in zip(pose, turn(pose, delta)))


def fittings():
    jetty = layout.pier_pose()
    # Stair and two diagonal pools on the launch deck. Slant the long
    # axis toward the keel while retaining the real lens positions.
    yield (
        "wing",
        jetty,
        wing.loft_point(0.0, -0.012, -0.882),
        (0.0, 0.582, -1.0),
        X,
        1.256,
        0.173,
        4940,
        6.351,
        AMBER,
    )
    for sign, t in ((-1.0, 0.221), (1.0, 0.772)):
        yield (
            "wing",
            jetty,
            wing.loft_point(0.763 * sign, t, -0.567),
            (-sign * 0.542, 0.0, -1.0),
            (0, 1.0, 0),
            0.203,
            0.203,
            6430,
            6.771,
            IVORY,
        )

    # Low emergency housings above the ring at each end of the wet wall.
    for _, pose in ladder.positions():
        yield "return", pose, (0.498, -0.082, 1.663), (0.0, 1.0, -0.721), X, 0.583, 0.061, 826, 3.783, AMBER
    pose = layout.bank(*wall.DAVIT[:2]).pose(wall.DAVIT[-1])
    pivot = (0.0, -3.17, 0.012, -8.6)
    yield (
        "davit",
        pose,
        offset(pivot, (0.0, -5.181, 9.141)),
        turn(pivot, (0.0, 1.026, -1.0)),
        turn(pivot, X),
        0.819,
        0.158,
        9830,
        10.26,
        IVORY,
    )
    pose = layout.bank(*wall.FORK[:2]).pose(wall.FORK[-1])
    yield "hoist", pose, (3.482, -5.885, 3.168), (0.0, 0.693, -1.0), X, 1.621, 0.079, 2480, 5.218, AMBER

    # Two landward-facing windows of the light wells. Alternate sides
    # of the garden rather than flooding the whole canal.
    for number, x, h, hand in canal.BEACONS[::2]:
        q = layout.bank(17, number)
        pose = q.pose(x)
        yield (
            "canal",
            pose,
            (0.409 * hand, -0.896, h - 0.568 + 0.409 * hand * q.rise),
            (0.0, 1.0, -0.643),
            X,
            0.159,
            0.282,
            1810,
            5.343,
            AMBER,
        )


def installed():
    def unit(v):
        return [round(x / math.hypot(*v), 8) for x in v]

    for name, pose, p, normal, u, w, h, lumens, reach, colour in fittings():
        aim = unit(turn(pose, normal))
        axis = unit(turn(pose, u))
        point = [round(float(x), 5) for x in offset(pose, p)]
        panel = dict(
            point=point, aim=aim, axis=axis, width_m=w, height_m=h, lumens=lumens, reach_m=reach, shadow=False
        )
        yield dict(
            kind="meridian_fixture",
            point=point,
            panels=[panel],
            colour=list(colour),
            lumens_suggested=round(lumens / 2.8),
            radius_m=reach,
            source_radius_m=min(w * 0.36, 0.55),
        )
