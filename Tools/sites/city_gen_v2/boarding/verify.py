"""Independent boarding house checks on the actual exported collision and art."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from shapely import polygons, union_all

from ..soundhall import verify as survey
from ..urban_blocks.kit import DEST, MANIFEST
from ..nightlane import verify as nv
from ..urban_blocks.plans import Axis, Let
from ..urban_blocks.verify import Scene, Trace, design
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import measure
from .plan import ROUTES, DOORS, KEYS, ROOF


def walkers(folder, key, footprints=ROUTES, *, angle=0.0):
    """Sweep both the engine character and the larger design capsule."""
    basis = Axis(0.0, 0.0, 0.0)
    project = SimpleNamespace(bid=0, basis=basis, ground=0.0)
    site = Axis(17.149, 16.672, angle) if angle else basis
    scene = Scene(project, [Let(key, site, 0, "venue", "rooms")], ground=False, folders=[folder])
    notes = scene.summary()
    nv.require(not notes["missing"] and not notes["notes"], str(notes), key)
    poses = [Trace("room", r["role"], [(*site.xy(x, y), z) for x, y, z in r["points"]]) for r in footprints]
    walks = [Walk(i, 10, r.array(), None) for i, r in enumerate(poses)]
    first = measure(scene, walks)
    second = design(scene, poses, radius=0.49, height=2.0, spacing=0.032)
    for trial in (first, second):
        nv.require(not trial["failures"], str(trial["failures"][:3]), key)
    return second["floor_samples"]


def seams(t, key):
    """Support feet at each ramp joint, including round-off on either side.

    Barycentric interpolation here is deliberately strict. Snapping a seam to
    within a small epsilon would hide a one-ULP crack in the exported ramp.
    """
    from .plan import AXIS, START, END, FLOOR, MID, PITCH

    checks = 0
    for x, y, z in ((-AXIS, START, FLOOR), (-AXIS, END, MID), (AXIS, END, MID), (AXIS, START, PITCH)):
        p = np.array([x, y, z])
        band = np.array([0.568, 0.012, 0.014])
        local = nv.near(t, p - band, p + band).astype(float)
        u = local[:, 1] - local[:, 0]
        v = local[:, 2] - local[:, 0]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        top = det > 1e-9
        o, u, v, det = local[top, 0], u[top], v[top], det[top]
        for dx in (-0.549, 0.0, 0.549):
            for dy in (-0.008, -0.000001, 0.0, 0.000001, 0.008):
                d = p + [dx, dy, 0.0] - o
                a = (d[:, 0] * v[:, 1] - d[:, 1] * v[:, 0]) / det
                b = (d[:, 1] * u[:, 0] - d[:, 0] * u[:, 1]) / det
                dz = d[:, 2] - a * u[:, 2] - b * v[:, 2]
                supported = (a >= 0.0) & (b >= 0.0) & (a + b <= 1.0) & (np.abs(dz) <= 0.008)
                nv.require(supported.any(), f"stair seam at {x + dx},{y + dy},{z}", key)
                checks += 1
    return checks


def portals(t, key):
    """Keep the full public opening clear and provide real daylight paths."""
    for door in DOORS:
        p = np.asarray(door["point"])
        half = 0.5 * door["width_m"] - 0.0001
        lo = p + [-half, 0.0, 0.07]
        hi = p + [half, 1.401, 2.86]
        nv.require(not nv.intersects(nv.near(t, lo, hi), lo, hi), door["role"] + " obstructed opening", key)
        # The opposite bay is open to direct sky between the window piers.
        sign = -1.0 if p[2] > 1.0 else 1.0
        a, b = sorted((1.197 * sign, 2.728 * sign))
        lo = np.array([a, -0.03, p[2] + 1.58])
        hi = np.array([b, 2.608, p[2] + 2.18])
        nv.require(not nv.intersects(nv.near(t, lo, hi), lo, hi), "shutter closed the daylight opening", key)


def plane(t, key, axis, limit, dimensions):
    flat = t[np.max(np.abs(t[:, :, axis] - limit), axis=1) < 0.0001]
    projected = np.delete(flat, axis, axis=2)
    whole = union_all(polygons(projected))
    nv.require(abs(whole.area - dimensions) < 0.001, f"gap at wall or bearing {axis}={limit}", key)
    return round(whole.area, 3)


def shell(t, key):
    # The corners of a neighbouring tenement can abut any of these planes.
    plane(t, key, 0, -6.0, 10.0 * ROOF)
    plane(t, key, 0, 6.0, 10.0 * ROOF)
    plane(t, key, 1, 10.0, 12.0 * ROOF)
    plane(t, key, 2, 0.0, 120.0)
    return plane(t, key, 2, ROOF, 120.0)


def read(folder, key):
    path = folder / MANIFEST
    if path.is_file():
        return next(p for p in json.loads(path.read_bytes())["parts"] if p["id"] == key)
    return json.loads((folder / (key + ".json")).read_bytes())


def audit(folder, key, row=None):
    folder = Path(folder)
    row = row or read(folder, key)
    visual = folder / (key + ".glb")
    stamp = hashlib.sha256(visual.read_bytes())
    stamp.update((folder / (key + "_c.glb")).read_bytes())
    nv.require(row["id"] == key and stamp.hexdigest() == row["signature"], "stale pair", key)
    result = dict(
        routes=len(ROUTES), doors=len(DOORS), nodes=survey.links(DOORS, ROUTES), **survey.materials(visual)
    )
    bounds = dict(bounds_min=[-6.0, 0.0, 0.0], bounds_max=[6.0, 10.0, ROOF])
    for solid, tag in ((True, "body"), (False, "visual")):
        t = nv.faces(folder, key, solid)
        nv.geometry(t, bounds, key, solid)
        nv.require(
            len(t) == row["collision_triangles" if solid else "triangles"], tag + " count changed", key
        )
        nv.require(nv.connected(t), tag + " has a detached component", key)
        result[tag + "_bearing_m2"] = shell(t, key)
        portals(t, key)
        result[tag + "_floor_probes"] = survey.sweep(t, solid, ROUTES)
        survey.stops(t, solid, ROUTES)
        result[tag + "_triangles"] = len(t)
        if solid:
            result["seam_probes"] = seams(t, key)
        else:
            result["lights"] = survey.fixtures(t, row)
    result["capsule_samples"] = walkers(folder, key)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=DEST)
    cli.add_argument("--key", choices=KEYS)
    opts = cli.parse_args()
    print(json.dumps({k: audit(opts.source, k) for k in KEYS if not opts.key or opts.key == k}, indent=2))
