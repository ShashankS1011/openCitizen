"""Survey the published body and visual triangles, independently of construction."""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from math import ceil
from pathlib import Path
import struct
import numpy as np

from Tools.qa.mesh_uv_report import measure

from ..nightlane import verify as survey
from .plan import DOORS, ROUTES, KEY, ROOF


def sweep(faces, solid=False, routes=ROUTES):
    """Clear the *sloping* standing prism of each link and probe both feet.

    A spiral stair has no globally flat section. Rotate each chord onto Y,
    shear the vertical coordinate along that chord, then intersect triangles
    and probe the independent top surface locally. Sampling the two shoulders
    catches short treads and a pole landing just outside a single centre ray.
    """
    floor = faces.min(axis=1)
    ceiling = faces.max(axis=1)
    hits = 0
    for route in routes:
        half = 0.5 * route["width_m"]
        h = route["height_m"]
        pts = np.asarray(route["points"], float)
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            delta = b - a
            run = np.linalg.norm(delta[:2])
            name = f"{route['role']}.{k}"
            if run < 0.011:
                raise ValueError(f"{name} segment too short")
            grade = delta[2] / run
            if abs(grade) > 0.598:
                raise ValueError(f"{name} invalid gradient {grade}")
            dx, dy = delta[:2] / run
            pad = (abs(dy) * half + 0.01, abs(dx) * half + 0.01, 0.17)
            want = (ceiling >= np.minimum(a, b) - pad) & (floor <= np.maximum(a, b) + pad + [0.0, 0.0, h])
            t = (faces[want.all(1)].astype(float) - a) @ np.array(
                [[dy, dx, -dx * grade], [-dx, dy, -dy * grade], [0.0, 0.0, 1.0]]
            )
            # The nearest tread nose can overlap an adjacent floor by a few cm.
            tol = 0.037 if solid else 0.113
            lo, hi = np.array([-half, 0.0, tol]), np.array([half, run, h])
            if survey.intersects(t, lo, hi):
                culprit = next(
                    tri for tri in survey.near(t, lo, hi) if survey.intersects(tri[None, ...], lo, hi)
                )
                centre = culprit.mean(0)
                raise ValueError(f"{name} obstructed next to {a}, local {centre}")
            top = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            if abs(grade) < 0.09:
                tol = 0.037
            t = survey.near(t[top[:, 2] > 1.0e-9], [-half, 0.0, -tol], [half, run, tol])
            count = max(1, ceil(run / 0.174))
            for y in (np.arange(count) + 0.5) * run / count:
                for offset in (-0.874, 0.0, 0.874):
                    p = np.array([half * offset, y, tol])
                    if not survey.ray_hit(t, p, [0.0, 0.0, -tol * 2.0]):
                        raise ValueError(f"{name} no floor by {a}, offset {p}")
                    hits += 1
    return hits


def stops(faces, solid=False, routes=ROUTES):
    """Reserve the end of each aisle where a guest can stop and turn.

    Earlier prisms ended on a plane through the final point. A character's
    shoulders extend beyond that plane. Protect the full 49 cm radius on
    the floor side of the nearest table, microphone stand or seat.
    """
    from shapely import Point, distance, polygons

    lo, hi = faces.min(1), faces.max(1)
    for route in routes:
        p = np.asarray(route["points"][-1])
        low = p + [-0.491, -0.491, 0.051 if solid else 0.114]
        high = p + [0.491, 0.491, 2.0]
        t = faces[((hi >= low) & (lo <= high)).all(1)]
        if len(t):
            gap = distance(Point(*p[:2]), polygons(t[:, :, :2])).min()
            check(gap >= 0.49, route["role"] + " blocked stop")


def landing(body):
    """Probe exactly at both rounded landing joints as well as either side."""
    from .plan import MID, walk

    turn = np.asarray([p for p in walk("balcony") if p[2] == MID])
    for point in turn[[0, -1]]:
        local = survey.near(body, point - [0.009, 0.009, 0.019], point + [0.009, 0.009, 0.019])
        u = local[:, 1].astype(float) - local[:, 0]
        v = local[:, 2].astype(float) - local[:, 0]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        top = det > 1.0e-9
        u, v, det = u[top], v[top], det[top]
        for x in (-0.001, -0.000001, 0.0, 0.000001, 0.001):
            d = point + [x, 0.0, 0.0] - local[top, 0].astype(float)
            a = (d[:, 0] * v[:, 1] - d[:, 1] * v[:, 0]) / det
            b = (d[:, 1] * u[:, 0] - d[:, 0] * u[:, 1]) / det
            gap = d[:, 2] - a * u[:, 2] - b * v[:, 2]
            ok = (a >= 0.0) & (b >= 0.0) & (a + b <= 1.0) & (abs(gap) < 0.01)
            check(ok.any(), "unsupported stair landing seam")


def check(test, reason):
    survey.require(bool(test), reason, KEY)


def links(doors=DOORS, routes=ROUTES):
    """Every advertised landing and dining aisle belongs to one walking graph."""
    adjacency = defaultdict(set)
    for route in routes:
        points = list(map(tuple, route["points"]))
        check(len(points) >= 2 and route["width_m"] >= 1.0 and route["height_m"] >= 2.16, "undersized route")
        for a, b in zip(points, points[1:]):
            adjacency[a].add(b)
            adjacency[b].add(a)
    seen = set()
    todo = [tuple(doors[0]["point"])]
    while todo:
        v = todo.pop()
        if v not in seen:
            seen.add(v)
            todo.extend(adjacency.get(v, ()))
    check(seen == set(adjacency), "isolated aisle")
    for door in doors:
        check(tuple(door["point"]) in seen, door["role"] + " has no route")
    return len(seen)


def thresholds(t):
    """Test the whole opening including its recess, not only the smaller walk."""
    for door in DOORS:
        p = np.asarray(door["point"])
        n = np.asarray([*door["facing"], 0.0])
        side = np.asarray([n[1], -n[0], 0.0]) * (door["width_m"] * 0.5 - 0.0001)
        a, b = p - side, p + side - 1.4 * n
        lo = np.minimum(a, b) + [0.0, 0.0, 0.065]
        hi = np.maximum(a, b) + [0.0, 0.0, 3.164]
        check(not survey.intersects(survey.near(t, lo, hi), lo, hi), door["role"] + " door obstructed")


def bearing(t):
    """The complete upper face must receive the district's next public deck."""
    from shapely import polygons, union_all

    top = t[t[:, :, 2].min(1) > ROOF - 0.0002]
    cross = np.cross(top[:, 1] - top[:, 0], top[:, 2] - top[:, 0])
    up = top[cross[:, 2] > 0.0]
    face = union_all(polygons(up[:, :, :2]))
    check(abs(face.area - 528.0) < 0.001, "incomplete roof bearing")
    return round(face.area, 3)


def fixtures(t, row):
    lo, hi = t.min(1), t.max(1)
    for lamp in row["lights"]:
        key = lamp["id"]
        p = np.asarray(lamp["point"])
        n = np.asarray(lamp["aim"])
        axis = np.asarray(lamp["axis"])
        check(abs(n @ axis) < 1.0e-4 and abs(n @ n - 1.0) < 1.0e-4, key + " fixture points off axis")
        r = 0.29 + lamp["width_m"] * 0.4
        local = t[((hi >= p - r) & (lo <= p + r)).all(1)]
        survey.lights(local, dict(id=KEY, lights=[lamp]))
    return len(row["lights"])


def materials(path):
    """Check actual packed charts and wear independently of surface generation."""
    from ..urban_blocks.finish import STRENGTH

    report = measure(path)
    for name, m in report.items():
        for k, v in m.items():
            if k not in ("area_m2", "triangles"):
                check(not v, f"{name} {k} ({v})")
    raw = path.read_bytes()
    end = 20 + struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:end])
    peak = np.zeros(2)
    wear = emitters = 0
    for prim in doc["meshes"][0]["primitives"]:
        material = doc["materials"][prim["material"]]
        name = material["name"]
        a = doc["accessors"][prim["attributes"]["COLOR_0"]]
        b = doc["bufferViews"][a["bufferView"]]
        check(
            (a["type"], a["componentType"], a["normalized"]) == ("VEC4", 5121, True), name + " colour packing"
        )
        rgba = np.frombuffer(raw, np.uint8, a["count"] * 4, end + 8 + b["byteOffset"]).reshape(-1, 4)
        if name.startswith("MI_PBR_"):
            limits = STRENGTH.get(name[7:])
            if limits is None:
                check((rgba == 255).all(), name + " neutral mask")
            else:
                check((rgba[:, 2:] == (0, 255)).all(), name + " reserved channels")
                maxima = rgba[:, :2].max(0)
                check((maxima <= np.rint(np.array(limits) * 255)).all(), name + " mask exceeds strength")
                peak = np.maximum(peak, maxima)
                wear += 1
        else:
            swatch = np.asarray(material["pbrMetallicRoughness"]["baseColorFactor"])
            check((rgba == np.rint(swatch * 255)).all(), name + " lamp colour changed")
            emitters += 1
    check((peak > 50).all(), "missing edge or cavity masks")
    return dict(materials=len(report), wear_surfaces=wear, emissives=emitters)


def audit(folder, row=None):
    """Check the final, wear-baked export. A partial export can pass its row."""
    from ..urban_blocks.kit import MANIFEST

    folder = Path(folder)
    if row is None:
        path = folder / MANIFEST
        if path.exists():
            doc = json.loads(path.read_bytes())
            row = next(p for p in doc["parts"] if p["id"] == KEY)
        else:
            row = json.loads((folder / "row.json").read_bytes())
    visual = folder / (KEY + ".glb")
    stamp = hashlib.sha256(visual.read_bytes())
    stamp.update((folder / (KEY + "_c.glb")).read_bytes())
    check(row["id"] == KEY and row["signature"] == stamp.hexdigest(), "stale GLB pair")
    answer = dict(routes=len(ROUTES), nodes=links(), doors=len(DOORS), **materials(visual))
    spec = dict(bounds_min=[-12.0, 0.0, 0.0], bounds_max=[12.0, 22.0, ROOF])
    for solid, label in ((True, "body"), (False, "visual")):
        t = survey.faces(folder, KEY, solid)
        survey.geometry(t, spec, KEY, solid)
        check(
            len(t) == row["collision_triangles" if solid else "triangles"], label + " triangle count changed"
        )
        check(survey.connected(t), label + " detached part")
        thresholds(t)
        stops(t, solid)
        if solid:
            landing(t)
        answer[label + "_bearing_m2"] = bearing(t)
        answer[label + "_foot_probes"] = sweep(t, solid)
        answer[label + "_triangles"] = len(t)
        if not solid:
            answer["lamps"] = fixtures(t, row)
    return answer


if __name__ == "__main__":
    from ..urban_blocks.kit import DEST

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=DEST)
    print(json.dumps(audit(cli.parse_args().source), indent=2))
