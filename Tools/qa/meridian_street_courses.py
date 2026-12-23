"""Offline street mesh audit. Ray-test a finished survey against the actual visual ground.

    python3 -B -m Tools.qa.meridian_street_courses OUT --ground WORK/meridian_quarter_ground

Pass archived ground folders before the overrides. A shared position on a
bevel is not an overlap. Probe the face centres and a sample of outer edges.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import shapely as s

from ..sites.city_gen_v2.quarters import finish, survey
from ..sites.city_gen_v2.quarters.street_courses.beds import traffic
from ..sites.city_gen_v2.quarters.surface_masks import _paint
from ..unreal.import_meridian_paving import validate
from .mesh_uv_report import measure, sections


def geometry(path, origin):
    for name, idx, pts, _ in sections(path):
        local = pts[:, [0, 2, 1]].astype(float)
        local[:, 1] *= -1
        yield name, local[idx] + origin


def vertical(points, faces):
    """Unbounded vertical lines against all XY overlaps in one terrain chunk."""
    tree = s.STRtree(s.polygons(faces[:, :, :2]))
    i, j = tree.query(s.points(points[:, :2]))
    delta = points[i, :2] - faces[j, 0, :2]
    v = faces[j, 1:] - faces[j, :1]
    det = v[:, 0, 0] * v[:, 1, 1] - v[:, 1, 0] * v[:, 0, 1]
    usable = np.abs(det) > 1.0e-9
    det[~usable] = 1.0
    u = (delta[:, 0] * v[:, 1, 1] - delta[:, 1] * v[:, 1, 0]) / det
    w = (v[:, 0, 0] * delta[:, 1] - v[:, 0, 1] * delta[:, 0]) / det
    hit = usable & (u >= -1.0e-6) & (w >= -1.0e-6) & (u + w <= 1.000001)
    z = faces[j, 0, 2] + u * v[:, 0, 2] + w * v[:, 1, 2]
    return i[hit], j[hit], (points[i, 2] - z)[hit]


def bad_pairs(faces):
    # Check each projected pair on all six separating axes. Only coplanar
    # pairs or close, nearly parallel surfaces are a depth conflict.
    polygons = s.polygons(faces[:, :, :2])
    i, j = s.STRtree(polygons).query(polygons)
    a, b = i[i < j], j[i < j]
    for start in range(0, len(a), 65536):
        c, d = faces[a[start : start + 65536]], faces[b[start : start + 65536]]
        hit = np.ones(len(c), bool)
        for x, y in ((c, d), (d, c)):
            for k in range(3):
                edge = x[:, (k + 1) % 3, :2] - x[:, k, :2]
                p = y[:, :, :2] - x[:, k, None, :2]
                side = p[:, :, 1] * edge[:, None, 0] - p[:, :, 0] * edge[:, None, 1]
                hit &= side.max(1) > np.linalg.norm(edge, axis=1) * 0.0002
        if hit.any():
            c, d = c[hit], d[hit]

            def distance(x, y):
                n = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
                return np.abs(np.sum(n * (y.mean(1) - x[:, 0]), axis=1) / n[:, 2])

            close = (distance(c, d) < 0.003) & (distance(d, c) < 0.003)
            if close.any():
                raise ValueError(f"Close overlapping plates near {c[close][0].mean(0)}")


def later_surfaces(points, districts):
    """Check local Works meshes added after the fixed ground bake."""
    from scipy.spatial import cKDTree
    from ..sites.city_gen_v2.districts._walk_scene import rotation

    index = cKDTree(points[:, :2])
    plan = finish.read(districts / "architecture" / finish.LAYOUT.name)
    count = 0
    for row in plan["instances"]:
        key = plan["block_part_ids"][row[0]]
        if not key.startswith("ub49_lot") or not key.endswith(("_curb", "_grade", "_walk")):
            continue
        path = districts / "meridian_works" / (key + ".glb")
        faces = np.concatenate([m for _, m in geometry(path, np.zeros(3))])
        xyz = faces @ rotation(row) + row[2:5]
        lo, hi = xyz.min((0, 1))[:2], xyz.max((0, 1))[:2]
        near = index.query_ball_point((lo + hi) * 0.5, np.linalg.norm(hi - lo) * 0.5 + 0.01)
        count += 1
        if not near:
            continue
        a, _, dz = vertical(points[near], xyz)
        close = np.flatnonzero(np.abs(dz) < 0.00265)
        if len(close):
            raise ValueError(f"Depth conflict with {key} near {points[near[a[close[0]]]]}")
    if not count:
        raise ValueError("No assembled Works surfaces")
    return count


def inspect(work, ground, districts=None):
    folder = work / "meridian_paving"
    layout = work / "finished" / finish.LAYOUT.name
    parts = [p for p in validate(folder, layout) if p.get("streets")]
    if not parts:
        raise ValueError("No street courses")
    signed = json.loads(layout.read_bytes())
    profiles = dict(signed["paving_profiles"])
    wards = {q[0] for q in signed["wards"]}
    occupied = traffic(survey.load("streets")["lanes"])
    batches = []
    for p in parts:
        path = folder / (p["id"] + ".glb")
        if (
            profiles.get(p["path"]) != p["reference"]
            or p["reference"] not in wards
            or p["blocks"]
            or _paint(path.read_bytes(), paving=True, restore=False)
        ):
            raise ValueError("Invalid weathering on " + p["id"])
        for row in measure(path).values():
            if any(
                row[key]
                for key in ("flat_xyz", "flat_uv", "nanite_flat", "nanite_reversed", "nanite_distorted")
            ):
                raise ValueError("Degenerate projection on " + p["id"])
        triangles = np.concatenate([m for _, m in geometry(path, p["position"])])
        # The importer requests 3 fractional position bits per centimetre.
        q = np.rint(triangles * 800.0)
        if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 2] <= 0).any():
            raise ValueError("Position precision loses a plate on " + p["id"])
        if occupied.query(s.polygons(triangles[:, :, :2]), predicate="dwithin", distance=0.105).size:
            raise ValueError("Street inlay inside a swept service body on " + p["id"])
        batches.append(triangles)

    # Bound the spatial index by slices. Include both sides of every join.
    faces = np.concatenate(batches)
    count = len(faces)
    lo, hi = faces[:, :, 0].min(1), faces[:, :, 0].max(1)
    for edge in np.arange(lo.min(), hi.max() + 1.0, 270.0):
        group = faces[(lo <= edge + 270.0) & (hi >= edge)]
        if len(group):
            bad_pairs(group)
    points = np.concatenate([faces.mean(1), faces[::60].reshape(-1, 3)])
    del faces, batches
    world = finish.read(survey.GEOMETRY)
    files = survey.files(*ground)
    hit = np.zeros(len(points), dtype=bool)
    labels = {
        "mn_sidewalk_curb",
        "mer_plaza_granite",
        "mer_plaza_travertine",
        "mer_industrial_deck",
        "door_titanium_frame",
    }
    for chunk in world["chunks"]:
        groups = list(geometry(files[chunk["chunk_id"]], chunk["origin"]))
        base = np.concatenate([m for _, m in groups])
        street = np.concatenate([np.full(len(m), name in labels) for name, m in groups])
        lo, hi = base.min((0, 1))[:2], base.max((0, 1))[:2]
        take = np.flatnonzero(((points[:, :2] >= lo) & (points[:, :2] <= hi)).all(1))
        if not len(take):
            continue
        a, b, dz = vertical(points[take], base)
        hit[take[a[(dz > 0.0051) & (dz < 0.0295) & street[b]]]] = True
        conflict = np.abs(dz) < 0.00265
        if conflict.any():
            raise ValueError(f"Ground depth conflict near {points[take[a[conflict][0]]]}")
    if not hit.all():
        raise ValueError(f"{(~hit).sum()} marks off grade, first near {points[~hit][0]}")
    report = dict(sectors=len(parts), triangles=count, ground_probes=len(points), swept_body_clear=True)
    if districts:
        report["works_surfaces"] = later_surfaces(points, districts)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--ground", type=Path, action="append", default=[])
    parser.add_argument(
        "--districts", type=Path, help="Check additional kerbs and walks in an assembled Works job"
    )
    args = parser.parse_args()
    print(json.dumps(inspect(args.work, args.ground, args.districts)))
