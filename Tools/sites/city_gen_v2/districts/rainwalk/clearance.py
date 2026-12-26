"""Broad and narrow clearance tests, including provisional upper-storey parts.

Use full 3D bounds and the actual selected visual and physical meshes. Reduce
large hosts one GLB at a time so an atrium or an underpass is measured without
treating the entire structure as a solid block.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import islice

import numpy as np
import shapely as s

from ...quarters import survey, existing
from ...urban_blocks.verify.geometry import intersects
from .. import _walk_scene as scene


def installed(assets, data, poses):
    omitted = {row[0] for row in data["renewal"]["rows"]}
    yield from scene.retained(
        assets,
        omitted,
        data["concourse_floors"],
        data.get("span_refits", ()),
        data.get("fixture_refits", ()),
    )
    names = data["block_part_ids"]
    for i, r in enumerate(data["instances"]):
        yield names[r[0]], r, f"quarter[{i}]"
    # lookouts.install() has appended these plates to the local jobs, but
    # has not signed them into the global layout yet.
    for i, (key, p) in enumerate(poses):
        yield key, [0, 0, *p], f"staged[{i}]"


def parts(assets, key):
    keys = key, scene.CANOPY.get(key, key) + "_c"
    files = tuple(assets.files[k] for k in keys if k in assets.files)
    if not files:
        raise FileNotFoundError("Missing rainwalk clearance source " + key)
    return files


def calibrated(assets, rows, factors):
    for key, row, label in rows:
        if key in factors or "bollard" in key or "_curb_" in key:
            row = list(row)
            scale = row[8] if len(row) == 9 else 1.0
            if scale > 1.05:
                row[8] = scale = 1.0
            if key in factors:
                z = assets.bounds(parts(assets, key)[0])[0, 2]
                if abs(z) > 0.005:
                    row[4] += float(z * scale * (1.0 - factors[key][2]))
        yield key, row, label


def envelope(assets, key, factors):
    boxes = [assets.bounds(p) for p in parts(assets, key)]
    bounds = np.r_[np.min(boxes, axis=0)[0], np.max(boxes, axis=0)[1]]
    if key in factors:
        bounds *= np.tile(factors[key], 2)
    return bounds


def _overlap(faces, shape):
    exact = s.convex_hull(s.multipoints(faces[:, :, :2]))
    return bool(s.intersects(exact, shape).any())


def intruders(assets, data, poses, sites, skip, *, host=None):
    """Reject every uncovered or blocked mounting, including visual-only awnings."""
    boxes = []
    hosts = []
    bases = set()
    stairs = set()
    for i, site in enumerate(sites):
        if i in skip:
            continue
        for shape, z0, z1 in site.volumes():
            boxes.append((shape, z0, z1))
            hosts.append(i)
    if not boxes:
        return {}
    footprints, low, high = map(np.asarray, zip(*boxes))
    index = s.STRtree(footprints)
    xy = s.bounds(footprints)
    lo = np.c_[xy[:, :2], low]
    hi = np.c_[xy[:, 2:], high]
    blocked = {}
    requests = defaultdict(lambda: defaultdict(list))
    factors = scene.calibration(assets)
    rows = calibrated(assets, installed(assets, data, poses), factors)
    spans = {}
    while batch := list(islice(rows, 8192)):
        for k, r, _ in batch:
            if k not in spans:
                spans[k] = envelope(assets, k, factors)
        shape, z0, z1 = survey.obbs([(k, r) for k, r, _ in batch], spans)
        a, b = index.query(shape, predicate="intersects")
        good = (z0[a] <= high[b]) & (z1[a] >= low[b])
        for j, v in zip(a[good], b[good]):
            i = hosts[v]
            if i in blocked:
                continue
            q = sites[i]
            key, r, label = batch[j]
            here = tuple(r[2:])
            if q.kind == "flight" and key == "ub49_stair" and here == q.pose:
                # The visual and proxy must match the source flight exactly.
                stairs.add(i)
                continue
            if key == q.mount:
                # A repeated structural host can be measured once in its own
                # frame. Never exempt another occurrence of that same module.
                if host is None or host(q, label, here):
                    bases.add(i)
                    if host is not None:
                        continue
            else:
                size = spans[key][3:] - spans[key][:3]
                # Keep whole store, station, stall and small furnishing envelopes,
                # including their interiors. Resolve a district-scale street shell
                # only when its bounding rectangle has swallowed the public lane.
                if key.startswith(
                    (
                        "tn50_",
                        "nl41_",
                        "fr46_",
                        "cr48_",
                        "cc41_",
                        "cdi",
                        "ub49_station_",
                        "sub_",
                        "ub49_streetlife_deck_",
                    )
                ) or (max(size[:2]) < 7.0 and key != "ub49_stair"):
                    blocked[i] = key
                    continue
            requests[key][here].append(v)
    # Keep the work proportional to the affected hosts. A small tenant rejected
    # above normally removes several large structures from the exact tests.
    for key, positions in sorted(requests.items()):
        files = parts(assets, key)
        for pose, ids in positions.items():
            query = [v for v in ids if hosts[v] not in blocked]
            if not query:
                continue
            row = (0, 0, *pose)
            turn = scene.rotation(row) * (row[8] if len(row) == 9 else 1.0)
            if key in factors:
                turn = factors[key][:, None] * turn
            # A bearing may pierce its host face, but not a transverse beam,
            # a guard above it or the trim of a different kit.
            bottom = lo[query].copy()
            top = hi[query].copy()
            for a, v in enumerate(query):
                site = sites[hosts[v]]
                if key == site.mount:
                    z = site.pose[2]
                    if site.kind == "well":
                        top[a, 2] = min(top[a, 2], z - 0.001)
                    else:
                        bottom[a, 2] = max(bottom[a, 2], z + 0.008)
            for source in reversed(files):
                if all(hosts[v] in blocked for v in query):
                    break
                assets.watch(source)
                for local in existing.meshes(source):
                    faces = local @ turn + pose[:3]
                    least = np.minimum(np.minimum(faces[:, 0], faces[:, 1]), faces[:, 2])
                    most = np.maximum(np.maximum(faces[:, 0], faces[:, 1]), faces[:, 2])
                    bound0, bound1 = least.min(0), most.max(0)
                    matches = intersects(bottom, top, bound0, bound1)
                    for k in np.flatnonzero(matches):
                        v = query[k]
                        i = hosts[v]
                        if i in blocked:
                            continue
                        u, vv = bottom[k], top[k]
                        use = (
                            (least[:, 0] <= vv[0])
                            & (least[:, 1] <= vv[1])
                            & (least[:, 2] <= vv[2])
                            & (most[:, 0] >= u[0])
                            & (most[:, 1] >= u[1])
                            & (most[:, 2] >= u[2])
                        )
                        near = faces[use]
                        if len(near) and _overlap(near, footprints[v]):
                            blocked[i] = source.stem
    for i in set(hosts) - set(blocked):
        if i not in bases or (sites[i].kind == "flight" and i not in stairs):
            blocked[i] = "absent installed support"
    return blocked
