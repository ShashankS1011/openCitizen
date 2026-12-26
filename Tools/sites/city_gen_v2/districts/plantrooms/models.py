"""Manufacture each section once for the actual inclination of its seating."""

from __future__ import annotations

from math import asin, degrees

import numpy as np

from . import SIZES, PREFIX, crowns, joints, inspection, gantry, console
from ...urban_blocks import kit


BUILDERS = {
    "console": console.transmitter,
    "sampler": console.sampler,
    "controls": inspection.controls,
    "feed": inspection.feed,
    "dampers": inspection.dampers,
    "visor": crowns.visor,
    "hood": crowns.hood,
    "stack": crowns.stack,
    "drum": crowns.drum,
    "branch": crowns.branch,
    "return": joints.return_leg,
    "tie": gantry.tie,
    "lip": gantry.lip,
    "plinth": gantry.plinth,
    "shoe": gantry.shoe,
    "joint": gantry.joint,
    "upright": gantry.upright,
    "jacket": gantry.jacket,
    "brake": gantry.brake,
    "cowl": gantry.cowl,
    "yoke": gantry.yoke,
}


def name(spec):
    style, angle = spec
    return f"{PREFIX}{style}_{angle}"


def build(spec):
    style, angle = spec
    w, h, d = SIZES[style]
    m = kit.studio()
    sine = angle * 1.0e-6
    cosine = (1.0 - sine * sine) ** 0.5
    BUILDERS[style](m.pitched(-degrees(asin(sine))).elevation())
    groups = m.mesh.triangles()
    turn = np.array(((1.0, 0.0, 0.0), (0.0, sine, -cosine), (0.0, cosine, sine)))
    # Check the visible and collision envelopes independently. Both need a
    # positive attachment behind the surface and must remain in their socket.
    for tri in (
        [t for (slot, _), t in groups.items() if slot >= 0],
        [t for (_, solid), t in groups.items() if solid],
    ):
        t = np.concatenate(tri) @ turn
        lo, hi = t.min((0, 1)), t.max((0, 1))
        if (
            not np.isfinite(t).all()
            or lo[2] > -0.001
            or (lo < [-0.5 * w, 0.0, -0.016]).any()
            or (hi > [0.5 * w, h, d]).any()
        ):
            raise ValueError(("Unseated wall fitting", spec, lo, hi))
    return m


def make(folder, fitted):
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Build pressure fittings only in a staging folder")
    parts = [kit.export(build(spec), name(spec), folder) for spec in sorted({s.recipe for s in fitted})]
    poses = [[name(slot.recipe), slot.pose()] for slot in fitted]
    return parts, poses
