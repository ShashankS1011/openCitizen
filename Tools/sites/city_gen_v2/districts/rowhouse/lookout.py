"""Join a public Lantern lookout to a surveyed street or an existing tower court.

Each destination has one ordinary walk back to a specific, previously issued
node. The lookout is a public stopping point, not an extra resident entrance.
A stair on a block outside the signed district stays physically walkable only.
"""

from __future__ import annotations

import math

from itertools import pairwise

import numpy as np
from scipy.spatial import cKDTree

from ...quarters import renewal, survey
from ...quarters.publish import packed
from ...urban_blocks.verify.geometry import body_hits, matrix
from ...urban_blocks.verify.replay import contact
from .. import terrace_life
from ..crossings_grade import floor_gaps
from ..legacy_links.geometry import Geometry
from ..podia import joint
from . import access, porch
from .source import HOST, PREFIX


def route():
    """Walk both street flights, the open transfer bay and four gallery returns."""
    yield from porch.approach()
    for j in range(4):
        side = (-1) ** j
        x, y, z = 7.728 - 1.207 * side, 1.177, 7.16 + 3.74 * j
        yield (x, y - side * 4.39, z)
        yield (x, y - side * (3.344 + 0.125 / 3.74 * 6.688), z)
        yield (x, y + side * (3.344 - 0.125 / 3.74 * 6.688), z + 3.74)
        yield (x, y + side * 4.39, z + 3.74)
    yield from [
        (10.03, -3.52, 22.12),
        (10.533, -3.566, 22.225),
        (10.862, -3.581, 22.258),
        (11.126, -3.596, 22.328),
        (12.209, -3.602, 22.315),
        (13.126, -6.427, 22.315),
        (18.22, -6.427, 22.315),
    ]


def buildings(data):
    keys = data["block_part_ids"]
    poses = [tuple(r[2:]) for r in data["instances"] if keys[r[0]] == PREFIX + "lantern"]
    if not poses:
        return []
    removed = {r[0] for r in data["renewal"]["rows"]}
    stock = survey.instances(survey.load())[0]
    source = {
        tuple(r[2:]): i for i, (key, r) in enumerate(stock) if key == HOST and i not in removed
    }
    if len(poses) != len(set(poses)) or not set(poses) <= set(source):
        raise ValueError("Lantern stair has no unique matching arcade")
    lots = renewal.load()
    return sorted((source[p], lots.block(source[p]), p) for p in poses)


class Addresses:
    def __init__(self, data):
        rows = data["walks"]
        self.xyz, self.refs = [], []
        for r, *ids in data["walkways"]["points"]:
            for step in ids:
                self.xyz.append(rows[r][2 + 3 * step : 5 + 3 * step])
                self.refs.append((r, step, rows[r][0], rows[r][1]))
        self.xyz = np.asarray(self.xyz, float)
        self.tree = cKDTree(self.xyz[:, :2])

    def near(self, point):
        near = self.tree.query_ball_point(point[:2], 18.0)
        seen = []
        for i in sorted(near, key=lambda n: (math.dist(self.xyz[n, :2], point[:2]), n)):
            if self.refs[i][3] not in (14, 15, 18) or abs(self.xyz[i, 2] - point[2]) > 0.56:
                continue
            if any(math.dist(self.xyz[i], p) < 0.51 for p in seen):
                continue
            seen.append(self.xyz[i])
            yield i, self.xyz[i]
            if len(seen) >= 18:
                break


def _turns():
    # Try the open approach and each side of the corner. When paving stops
    # before a drain, look for a continuous bearing near the lower landing.
    x, y, _ = porch.approach()[0]
    yield []
    yield [(x + 1.693, y, 0.311)]
    yield [(x, y + 1.471, 0.311)]
    for offset in (4.83, 5.48, 6.13):
        yield [(x, y + 1.372, 0.313), (x - offset, y + 1.372, 0.326), (x - offset, y + 3.034, 0.42)]


def _approaches(tour, pose, addresses):
    options = list(addresses.near(tour[0]))
    for turns in _turns():
        middle = np.array(turns).reshape(-1, 3) @ matrix(pose[3]) + pose[:3]
        for i, p in options:
            corners = np.vstack((tour[0], middle, p))
            # A detour to the landing should not double back across the same tread.
            if len(turns) > 1 and np.linalg.norm(corners[-1] - corners[-2]) > 6.0:
                continue
            yield i, corners


def _clear(scene, line):
    # Forward and reverse replay, continuous bearing, then a zero-penetration
    # capsule sweep. The regular replay tests counter limits and heights too.
    if not joint._both(scene, line) or next(floor_gaps(scene, line[::-1]), None) is not None:
        return False
    delta = np.diff(line, axis=0)
    grade = delta[:, 2] / np.linalg.norm(delta[:, :2], axis=1)
    lift = 0.34 * (np.hypot(1.0, grade) - 1.0)
    elevated = line.copy()
    elevated[:, 2] += 0.06 + np.maximum(np.r_[lift, 0.0], np.r_[0.0, lift])
    spans = np.stack((elevated[:-1], elevated[1:]), axis=1)
    if next(body_hits(scene, spans, 0.34, 1.76, tolerance=0), None) is not None:
        return False
    for a, b in pairwise(line):
        gaps = contact(scene, np.linspace(a, b, math.ceil(math.dist(a[:2], b[:2]) / 0.028) + 1))
        if gaps.min() < -0.14 or gaps.max() > 0.16:
            return False
    return True


def view(world, point, yaw):
    """Check the eye has a real view over the railing, even with a neighbour."""
    eye = point + [0.0, 0.0, 1.64]
    rays = []
    for degrees in (0, -28, 28, -48, 48):
        theta = math.radians(degrees)
        aim = np.array([math.sin(theta), -math.cos(theta), -0.058]) @ matrix(yaw)
        rays.append(np.array([eye, eye + 24.0 * aim]))
    scene = world.scene(rays)
    result = []
    for a, b in rays:
        distance, _ = scene.ray(a, b - a, 24.0)
        result.append((24.0 if distance is None else distance, (a, b)))
    span, (a, b) = max(result, key=lambda q: q[0])
    if span >= 10.0:
        return dict(clear_m=round(span, 3), eye=a.round(5).tolist(), aim=b.round(5).tolist())


def link(world, addresses, pose):
    tour = (np.array(list(route())) @ matrix(pose[3]) + pose[:3]).round(5)
    if not _clear(world.scene([tour]), tour):
        return None, "stair"
    outlook = view(world, tour[-1], pose[3])
    if not outlook:
        return None, "outlook"
    candidates = list(_approaches(tour, pose, addresses))
    if not candidates:
        return None, "street"
    scene = world.scene([line for i, line in candidates])
    for i, corners in candidates:
        if world.occupants.intersects(corners[-2:]):
            continue
        line = access.drape(scene, corners)
        if line is None or not np.array_equal(line[-1], addresses.xyz[i]):
            continue
        if not _clear(scene, line):
            continue
        whole = np.vstack((tour[:0:-1], line))
        if any(world.occupants.intersects(whole[j : j + 2]) for j in range(len(whole) - 1)):
            continue
        if not _clear(world.scene([whole]), whole):
            continue
        witness = dict(
            anchor=i,
            source=list(addresses.refs[i]),
            view=outlook,
            length_m=round(float(np.linalg.norm(np.diff(whole, axis=0), axis=1).sum()), 3),
        )
        return whole, witness
    return None, "approach"


def stage(data, traffic, *, folders, external=()):
    allowed = set(data["sections"]) | set(external)
    sites = buildings(data)
    deferred = [bid for _, bid, _ in sites if bid not in allowed]
    eligible = [(row, bid, pose) for row, bid, pose in sites if bid in allowed]
    first = len(data["walks"])
    walks, signed, held = [], [], []
    if eligible:
        world = Geometry(data, folders)
        addresses = Addresses(data)
        stops = set(map(tuple, addresses.xyz))
        for row, bid, pose in eligible:
            line, detail = link(world, addresses, pose)
            if line is None:
                held.append(dict(row=row, bid=bid, reason=detail))
                continue
            key = tuple(line[0])
            if key in stops:
                raise ValueError("Duplicate lookout destination")
            stops.add(key)
            signed.append(dict(row=row, bid=bid, walk=first + len(walks), **detail))
            walks.append([bid, 15, *line.ravel().tolist()])
        world.check()
        if walks:
            candidate, index = data.copy(), traffic.copy()
            terrace_life.commit(candidate, index, walks, [])
            graph = candidate["walkways"]
            if graph["trips"] != data["walkways"]["trips"]:
                raise ValueError("Unexpected change to existing street visits")
            numbers = {}
            total = 0
            for r, *steps in graph["points"]:
                if r >= first and steps[0] == 0:
                    numbers[r] = total
                total += len(steps)
            for site in signed:
                number = numbers.get(site["walk"])
                if number not in graph["market"]:
                    raise ValueError("Unregistered balcony")
                site["destination"] = number
            data.update(candidate)
            traffic.update(index)
    return dict(
        first=first,
        summary=dict(
            physical=len(sites),
            eligible=len(eligible),
            signed=len(walks),
            held=len(held),
            deferred=len(deferred),
        ),
        sites=signed,
        held=held,
        deferred=deferred,
    )


def install(district, data, traffic, hosts):
    report = stage(data, traffic, folders=district.folders, external={h.bid for h in hosts})
    (district.work / "rowhouse_walks.json").write_bytes(packed(report))
    print("Lantern lookouts", report["summary"], flush=True)
