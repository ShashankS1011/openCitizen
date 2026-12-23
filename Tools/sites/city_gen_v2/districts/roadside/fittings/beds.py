"""Fit an unscaled pair of live Nursery crowns to each street bed."""

from __future__ import annotations

from math import cos, radians, sin
from pathlib import Path

import numpy as np

from ....walkin_survey import read_triangles
from .planters import BEDS


# Yaw about the root which gives the narrow face of each real crown.
ANGLES = {"mg39_v_mallow": 29, "mg39_v_clover": 176, "mg39_v_mat": 123}
PAIR = {
    "pearl": ("mallow", "mat"),
    "garden": ("clover", "mallow"),
    "wharf": ("mat", "clover"),
    "dusk": ("mat", "mallow"),
}


def rotate(deg):
    a = radians(deg)
    return np.array(((cos(a), sin(a)), (-sin(a), cos(a))))


def measured(source):
    # Use the same nine signed species and texture set as the UE importer.
    from ......unreal import import_meridian_nursery

    folder = Path(source) if source else import_meridian_nursery.SOURCE
    import_meridian_nursery.validate(folder)
    bounds = {}
    for name, angle in ANGLES.items():
        pts = read_triangles((folder / (name + ".glb")).read_bytes()).reshape(-1, 3)
        xy = pts[:, :2] @ rotate(angle)
        bounds[name] = (*np.abs(xy).max(axis=0), pts[:, 2].min(), pts[:, 2].max())
    return bounds


def pair(row, kind, bounds):
    x, y, z, yaw = row["pose"]
    # For a tight walk use mat only, with its root set back 39 mm.
    # Every leaf stays inside the extra 90 mm reserved in uses.available
    # and 150 mm physical allowance in measure._tests. No collider changes.
    tight = row["clear_walk_m"] < 1.79
    names = ("mat", "mat") if tight else PAIR[kind]
    for i, (species, soil) in enumerate(zip(names, BEDS[kind], strict=True)):
        name = "mg39_v_" + species
        dx, dy = (-0.249 if i == 0 else 0.249), (0.039 if tight else 0.0)
        rx, ry, low, high = bounds[name]
        retreat = max(0.0, ry - dy - 0.275)
        if not (
            rx + abs(dx) < 0.698
            and ry + dy < 0.354
            and min(row["clear_walk_m"] - retreat, row["clear_walk_m"]) >= 1.72
            and row["margin_m"] - max(0.0, ry + dy - 0.275) > 0.12
            and -0.032 < low < 0.0
            and 0.0 < high < 2.10 - soil
        ):
            raise ValueError(("Crown does not fit roadside clearance", name, row["bid"], row["road"]))
        east, north = np.array([dx, dy]) @ rotate(yaw)
        pose = [x + east, y + north, z + soil - 0.002, (yaw + ANGLES[name] + 180.0 * i) % 360.0]
        yield [name, [round(float(v), 6) for v in pose]]
