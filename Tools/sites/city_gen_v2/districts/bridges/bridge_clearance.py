"""Retain the site's three-dimensional pedestrian, aircraft, rail and furnishing clearances."""

from __future__ import annotations
from collections import defaultdict
import json
import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.quarters import renewal, renewal_space, survey
from Tools.sites.city_gen_v2.districts import _walk_scene
from .bridge_surfaces import variants
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles


def protected(city, active, layout):
    """Load the same swept uses as the retirement planner, plus all new paths."""
    doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
    yield from renewal_space.activities(city, doors, active)
    for group in ("walks", "survey_walks"):
        for walk in layout.get(group, ()):
            yield group, np.reshape(walk[2:], (-1, 3)).tolist(), 0.57, 0.20, 2.25, 0.57
    for route in layout.get("walkways", {}).get("approaches", ()):
        pts = route["points"]
        yield "approach", pts + pts[: int(route["closed"])], 0.57, 0.20, 2.25, 0.57


def envelope(points):
    p = np.asarray(points).reshape((-1, 3))
    return s.MultiPoint(p[:, :2]).convex_hull, p[:, 2].min(), p[:, 2].max()


def _visible(assets, layout, active):
    retired = {int(r[0]) for r in layout.get("renewal", {}).get("rows", ())}
    city = assets.city()
    for key, row, tag in _walk_scene.retained(assets, retired, layout.get("concourse_floors", ())):
        i = int(tag.split("[")[1][:-1])
        if tag.startswith("base[") and active[i] != assets.active()[i]:
            key, row = active[i]
        yield key, row, tag
        if tag.startswith("base[") and i < len(city["instances"]):
            for bare, pose in list(variants(city, active, i))[1:]:
                yield bare, pose, f"fallback[{i}]"
    names = layout["block_part_ids"]
    for i, row in enumerate(layout["instances"]):
        yield names[row[0]], row, f"quarter[{i}]"


def others(assets, layout, active, bridges, volumes):
    """Report conservative whole-asset contacts; caller resolves actual faces."""
    existing = []
    factors = _walk_scene.calibration(assets)
    for key, row, tag in _visible(assets, layout, active):
        if key in factors or "bollard" in key or "_curb_" in key:
            row = list(row)
            scale = row[8] if len(row) == 9 else 1.0
            if scale > 1.05:
                row[8] = scale = 1.0
            if key in factors:
                z = assets.bounds(assets.files[key])[0, 2]
                if abs(z) > 0.005:
                    row[4] += z * scale * (1.0 - factors[key][2])
        existing.append((key, row, tag))
    files = assets.files
    extents = {}
    for key in sorted(set(k for k, r, t in existing)):
        bounds = [assets.bounds(files[n]) for n in (key, key + "_c") if n in files]
        if not bounds:
            raise ValueError(f"No source for {key}")
        extents[key] = np.r_[np.min(bounds, axis=0)[0], np.max(bounds, axis=0)[1]]
        if key in factors:
            extents[key] *= np.tile(factors[key], 2)
    labels = list(volumes)
    areas, low, high = map(np.asarray, zip(*volumes.values()))
    tree = s.STRtree(areas)
    contacts = defaultdict(list)
    # Bound temporary memory on builds with hundreds of thousands of placements.
    for start in range(0, len(existing), 12000):
        chunk = existing[start : start + 12000]
        pieces, bottom, top = survey.obbs([(k, r) for k, r, t in chunk], extents)
        j, k = tree.query(pieces, predicate="intersects")
        for a, b in zip(j, k):
            if bottom[a] > high[b] or top[a] < low[b]:
                continue
            which = labels[b]
            span = bridges[which[0]]
            row = chunk[a]
            if row[2].startswith(("base[", "fallback[")):
                owner = int(row[2].split("[")[1][:-1])
                if span.first <= owner <= span.last or owner in {end.host for end in span.ends}:
                    continue
            contacts[which].append(row)
    return contacts


def subset(assets, contacts, volumes):
    """Narrow phase over both render surfaces and the actual collision assets."""
    from Tools.sites.city_gen_v2.quarters.existing import meshes

    jobs = defaultdict(list)
    factors = _walk_scene.calibration(assets)
    for which, rows in contacts.items():
        shape, bottom, top = volumes[which]
        x0, y0, x1, y1 = shape.bounds
        low, high = np.array([x0, y0, bottom]), np.array([x1, y1, top])
        for key, row, role in rows:
            scale = row[8] if len(row) == 9 else 1.0
            turn = _walk_scene.rotation(row) * scale
            if key in factors:
                turn = factors[key][:, None] * turn
            inverse = np.linalg.inv(turn)
            for kind in (key, key + "_c"):
                path = assets.files.get(kind)
                if path is None:
                    continue
                centre = ((low + high) * 0.5 - row[2:5]) @ inverse
                radius = ((high - low) * 0.5) @ abs(inverse)
                jobs[kind].append(
                    (which, role, centre - radius, centre + radius, turn, row[2:5], low, high)
                )
    for kind in sorted(jobs):
        path = assets.files[kind]
        assets.watch(path)
        for tri in meshes(path):
            u, v = tri.min((0, 1)), tri.max((0, 1))
            nearby = [r for r in jobs[kind] if np.all((r[3] >= u) & (r[2] <= v))]
            if not nearby:
                continue
            faces = Triangles()
            faces.index_faces(tri)
            for which, role, lo, hi, turn, offset, low, high in nearby:
                ix = faces.box(lo, hi)
                if len(ix):
                    world = tri[ix] @ turn + offset
                    match = ((world.max(1) >= low) & (world.min(1) <= high)).all(1)
                    if match.any():
                        yield which, kind, role, world[match]
            del faces
