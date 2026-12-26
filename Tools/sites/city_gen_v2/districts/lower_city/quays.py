"""Salvage individual stretches of exposed, low retaining wall.

This is a late Works pass. Keep the existing lot parts, occupied vaults,
signed terrain and business choices intact. A strip needs a real street, a
clear walking band, a complete collision backing and a still-unfinished
outward render face. Split at obstructions before fitting the hardware.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json
import struct

import numpy as np
import shapely as s

from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from ...walkin_survey import read_triangles
from . import addresses, survey

PREFIX = "ub49_vault_quay_"
MINIMUM = 3.10
# Leave the whole standing capsule clear where the walk reaches a planter or stair.
END_MARGIN = 0.36


@dataclass(frozen=True)
class Strip:
    span: survey.Span
    left: float
    right: float

    @property
    def centre(self):
        return (self.left + self.right) * 0.5

    @property
    def width(self):
        return self.right - self.left

    @property
    def pose(self):
        axis = self.span.axis
        return [*axis.xy(self.centre, 0.0), self.span.z, axis.angle]


def _raw(path):
    """Use the unmodified municipal concrete only. The carved ground kit
    also contains inset panels whose furthest vertices lie on this plane.
    """
    raw = path.read_bytes()
    faces = read_triangles(raw)
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    groups = []
    i = 0
    for part in doc["meshes"][0]["primitives"]:
        n = doc["accessors"][part["indices"]]["count"] // 3
        if doc["materials"][part["material"]]["name"] == "mn_retaining_wall":
            groups.append(faces[i : i + n])
        i += n
    if i != len(faces):
        raise ValueError("Mismatched retaining face inventory")
    return np.concatenate(groups) if groups else np.empty((0, 3, 3))


def _backing(span, origin, faces):
    """Project actual outward triangles, rejecting inward returns and parallel skins."""
    a = span.axis
    c, u = a.rotation
    t = (faces + (np.asarray(origin) - [a.x, a.y, span.z])) @ np.array(
        ((c, -u, 0.0), (u, c, 0.0), (0.0, 0.0, 1.0))
    )
    t = t[np.abs(t[:, :, 1]).max(1) < 0.0003]
    if not len(t):
        return s.Polygon()
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    front = t[n[:, 1] < -1.0e-7]
    return s.union_all(s.polygons(front[:, :, [0, 2]]), grid_size=0.0001)


def receivers(spans, folders):
    assets = Sources(folders)
    hosts = dict(assets.active()[: assets.city()["counts"]["procedural_ground_chunks"]])
    by = defaultdict(list)
    for q in spans:
        for key in q.hosts:
            by[key].append(q)
    backing = defaultdict(list)
    for key, group in sorted(by.items()):
        row = hosts[key]
        if len(row) != 6 or row[5]:
            raise ValueError(("Rotated ground", key))
        skin = _raw(assets.files[key])
        proxy = assets.proxy(assets.files[key + "_c"])
        for q in group:
            backing[q].append(_backing(q, row[2:5], skin).intersection(_backing(q, row[2:5], proxy)))
    return {q: s.union_all(shapes) for q, shapes in backing.items()}


def plan(spans, backing, reservations):
    """A missing piece only vetoes its own X range. Preserve the complete
    raked skirt above a 10 cm pavement joint and under the coping.
    """
    booked = s.STRtree(reservations)
    previous = []
    for q in sorted(spans, key=lambda v: (-v.width, v.bid, v.edge, v.x0)):
        shape = backing.get(q)
        if shape is None or shape.is_empty:
            continue
        band = s.Polygon(
            [*((x, z - q.z + 0.10) for x, z in q.profile), (q.x1, -0.10), (q.x0, -0.10)]
        )
        refused = list(survey._zones(band.difference(shape.buffer(0.0004))))
        # Upper walls get their own frontage and occupancy pass. Never
        # scale a low service screen to cover an unplanned storey.
        tall = s.LineString(q.profile).intersection(s.box(q.x0, q.z - 20.0, q.x1, q.z - 3.50))
        refused.extend(survey._zones(tall))
        region = q.axis.box(q.x0, -0.205, q.x1, 0.009)
        ids = booked.query(region, predicate="intersects")
        for old in [*booked.geometries[ids], *previous]:
            if region.intersects(old):
                refused.extend(survey._zones(q.axis.local_geometry(region.intersection(old))))
        for left, right in survey._free(
            q.x0 + END_MARGIN,
            q.x1 - END_MARGIN,
            ((a - END_MARGIN, b + END_MARGIN) for a, b in refused),
        ):
            if right - left < MINIMUM:
                continue
            previous.append(q.axis.box(left, -0.205, right, 0.009))
            yield Strip(q, left, right)


def _pending(data, jobs, poses):
    """This hook runs before local walks and the just-built inventory
    have been appended to the signed arrays. Include both in the survey.
    """
    keys = list(data["block_part_ids"])
    ids = {k: i for i, k in enumerate(keys)}
    if any(k.startswith(PREFIX) for k in keys):
        raise ValueError("Quay relief already installed")
    instances = list(data["instances"])
    for key, pose in poses:
        if key not in ids:
            ids[key] = len(keys)
            keys.append(key)
        instances.append([ids[key], 0, *pose])
    paths = [w for j in jobs for w in j["walks"]]
    places = [p for j in jobs for p in j.get("activity", ())]
    return dict(
        data,
        block_part_ids=keys,
        instances=instances,
        walks=[*data["walks"], *paths],
        activity={"places": [*data.get("activity", {}).get("places", ()), *places]},
    )


def select(data, jobs, poses, folders):
    # Retain all the high-front reserves, including empty setback at corners
    # and the spaces between individual chamber reveals and their returns.
    fronts, houses = addresses.site_plan()
    reserved = [h.floorplan() for h in houses]
    reserved.extend(q.axis.box(q.x0, -0.208, q.x1, 0.04) for q in fronts)
    rows = _pending(data, jobs, poses)
    measured = survey.scan(
        rows, folders=folders, bids=[j["bid"] for j in jobs], minimum=1.32, min_width=MINIMUM
    )
    backing = receivers(measured.fronts, folders)
    return tuple(plan(measured.fronts, backing, reserved))


def bays(strip):
    """Follow the crossfall and leave a clear joint over every bend.
    The two neighbours share exactly the same sill height at each post.
    """
    q = strip.span
    n = max(1, round(strip.width / 3.8))
    xs = np.linspace(strip.left, strip.right, n + 1)
    joints = q.z - q.floor(xs)
    knots = [x for x, z in q.profile if strip.left < x < strip.right]
    clearance = 0.155
    if knots:
        miss = np.interp(knots, xs, joints) - (q.z - q.floor(knots))
        clearance += max(0.0, float(miss.max()))
    drops = joints - clearance
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        if min(drops[i : i + 2]) < 1.03:
            continue
        yield ((a + b) * 0.5 - strip.centre, b - a, *drops[i : i + 2])


def model(strip):
    from . import quay_relief

    m = kit.studio()
    seed = addresses.salt(strip.span, strip.left)
    for index, (x, w, d0, d1) in enumerate(bays(strip)):
        quay_relief.bay(m.moved(x), w, d0, d1, strip.span.zone, seed % 12 + index)
    return m


def assemble(folder, strips):
    """Add paired runs to the late Works batch without recasting any lot."""
    for i, strip in enumerate(strips):
        if not any(bays(strip)):
            continue
        key = f"{PREFIX}{strip.span.bid}_{strip.span.edge}_{i}"
        record = kit.export(model(strip), key, folder)
        yield record, [key, strip.pose]


def extend(district, data, parts, poses):
    strips = select(data, district.jobs, poses, district.folders)
    for record, pose in assemble(district.work / "meridian_works", strips):
        parts.append(record)
        poses.append(pose)
    lengths = [w for strip in strips for _, w, _, _ in bays(strip)]
    print("Lower quay relief", len(lengths), "bays", round(sum(lengths), 1), "m", flush=True)
