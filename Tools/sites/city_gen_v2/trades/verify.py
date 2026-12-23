"""Check every delivered room, including the side aisle around the till.

These tests read the manufactured visual and collision GLBs. They complement
the district's customer and staff reservations, whose transformed endpoints
must also pass the whole-street checks after the lot is fitted.
"""

import argparse
from collections import Counter
import gc
import json
from pathlib import Path

import numpy as np

from Tools.unreal import import_meridian_trades as editor
from ..nightlane.verify import faces, require
from ..tenants50.verify import check as shell, STOCK
from ..urban_blocks.verify.design import sample_floor
from ..urban_blocks.verify.geometry import Triangles, body_hits
from ..urban_blocks.verify.replay import HEIGHT, RADIUS, REACH, SHOE
from . import catalogue as cat


def circulation(scene, key, spec):
    """Prove the full staff passage and that both people can reach the counter."""
    name = key.removeprefix(cat.PREFIX)
    _, _, x, _, reach = cat.UNITS[name]
    if x is None:
        require(not any(spec[f] for f in ("doors", "routes", "staff_aisle", "exits")), "false entrance", key)
        for u in np.linspace(-2.58, 2.58, 11):
            dist, _ = scene.ray(np.array([u, -0.189, 0.264]), [0.0, 1.0, 0.0], 0.328)
            require(dist is not None, "hole in service plinth", key)
        return False
    path = np.asarray(spec["staff_aisle"], dtype=float)
    require(
        len(path) >= 2 and np.allclose(path[0], spec["doors"][0]["point"]), "unreachable staff start", key
    )
    for a, b in zip(path, path[1:]):
        heights, _, spans = sample_floor(scene, np.array([a, b]))
        near = spans[np.max(np.abs(spans[:, 2:] - cat.FLOOR), axis=1) < 0.02]
        lo, hi = near[near[:, 0].argsort(), :2].T
        require(
            np.isfinite(heights).all()
            and len(near) > 0
            and lo[0] < 1.0e-6
            and hi.max() > 1.0 - 1.0e-6
            and np.all(lo[1:] <= np.maximum.accumulate(hi)[:-1] + 1.0e-6),
            "unsupported staff aisle",
            key,
        )
    lift = np.array([0.0, 0.0, SHOE])
    steps = np.stack((path[:-1], path[1:]), axis=1) + lift
    require(not list(body_hits(scene, steps, RADIUS, HEIGHT, tolerance=0.0)), "staff aisle blocked", key)
    customer = np.array([x, reach - 0.46, cat.FLOOR])
    staff = path[-1]
    # Do not allow replacing a working counter by a doorway or an open island.
    across = np.array([[customer, staff]]) + lift
    require(bool(list(body_hits(scene, across, RADIUS, HEIGHT))), "counter has no barrier", key)
    for foot, sign in ((staff, -1.0), (customer, 1.0)):
        dist, _ = scene.ray(foot + [0.0, 0.0, 0.70], [0.0, sign, 0.0], REACH)
        require(dist is not None and dist >= RADIUS, "cannot reach worktop", key)
    return True


def audit(directory=editor.SOURCE, stock=STOCK, *, full=True):
    results = Counter()
    for row in editor.validate(directory):
        key = row["id"]
        results.update(shell(directory, row, stock, full=full, inventory=editor.ENTRIES, units=cat.UNITS))
        for solid in (False, True):
            scene = Triangles()
            scene.index_faces(faces(directory, key, solid))
            opened = circulation(scene, key, editor.ENTRIES[key])
            metric = "staff_aisles" if opened else "closed_bays"
            results[("body_" if solid else "visual_") + metric] += 1
            del scene
        gc.collect()
    return dict(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=editor.SOURCE)
    parser.add_argument("--stock", type=Path, default=STOCK)
    args = parser.parse_args()
    print(json.dumps(audit(args.source, args.stock), indent=2))
