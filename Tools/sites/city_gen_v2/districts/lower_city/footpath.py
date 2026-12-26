"""Walk from the public lower sidewalk into each cut with a full capsule."""

from __future__ import annotations
from math import dist
from types import SimpleNamespace

import numpy as np

from ...urban_blocks.verify.replay import contact
from .. import crossings_missing
from ..legacy_links import geometry
from ..podia import joint


def apron(world, h, path):
    """Measure the actual pavement under foot. The surveyed sill is not the street."""
    mouth = path[0]
    inside = h.level(0.0)
    for offset in (1.18, 0.94, 1.37):
        toe = np.array([*h.axis.xy(0.0, -offset), inside])
        walk = np.vstack((toe, mouth))
        scene = world.scene([walk])
        rise = float(contact(scene, walk[:1])[0])
        if not np.isfinite(rise) or abs(rise) > 0.144:
            continue
        walk[0, 2] += rise + 0.011
        walk = walk.round(5)
        if joint._both(scene, walk):
            return walk
        trial = joint._fit(geometry.Local(scene), walk)
        if trial is not None and np.array_equal(trial[[0, -1]], walk):
            return trial


def prepare(world, stores):
    public = []
    faults = []
    for key, h, v, paths in stores:
        edge = apron(world, h, paths["counter"])
        if edge is None:
            faults.append(key)
            continue
        joined = dict(paths)
        for role in ("counter", "gallery"):
            if role in paths:
                joined[role] = np.vstack((edge[:-1], paths[role]))
        public.append((key, h, v, joined))
    if faults:
        raise ValueError(("No pavement outside the door", len(faults), faults[:10]))
    return public


def exchange(world, first, last):
    """A same-frontage path follows the lower pavement, not the host deck."""
    if dist(first[:2], last[:2]) < 0.1:
        return None
    points = np.asarray([first, last])
    if world.occupants.intersects(points):
        return
    scene = world.scene([points])
    if joint._both(scene, points):
        return points
    fitted = crossings_missing._fit(
        geometry.Local(scene),
        SimpleNamespace(a=points[:1], b=points[-1:]),
        np.empty((0, 3)),
        pin_addresses=True,
    )
    if (
        fitted is not None
        and not world.occupants.intersects(fitted)
        and joint._both(scene, fitted)
    ):
        return fitted
