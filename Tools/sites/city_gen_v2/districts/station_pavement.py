"""Exit a roadside station onto the *same* sidewalk as a signed street gate.

Keep Midtown West's established itinerary. Discover the other apron-to-gate
links from surveyed transfer locations and assembled pavement geometry.
"""

from __future__ import annotations

import json
import math

import numpy as np

from ..quarters import renewal, survey
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import measure
from . import station_access, station_links
from ._walk_scene import District
from .crossings_grade import fitted, floor_gaps, seat
from .crossings_graph import Pavements

BLOCK = 640
ENTRY = 2
UNIT = 12191


def _station(source, world, doors, removed):
    # Require the exact surveyed station and its own physical stair.
    (row,) = (r for r in doors if r["building_id"] == UNIT and r["door_vestibule_clear"])
    origin = row["center_xyz"]
    key = row["part_id"]
    (host,) = (
        i
        for i, p in enumerate(source["instances"])
        if source["block_part_ids"][p[0]] == key
        and p[2:5] == origin
        and len(p) == 6
        and p[5] == row["yaw_deg"]
    )
    transfers = {
        tuple(t["arrival"]) for t in source["high_line"]["transfers"] if t["to"] == "midtown_west"
    }
    approach = np.asarray(row["route_to_pavement"], dtype=float)
    angle = math.radians(row["door_facing_yaw_deg"])
    aisle = approach[0] - [0.82 * math.cos(angle), 0.82 * math.sin(angle), 0.0]
    if host in removed or len(transfers) != 1 or math.dist(next(iter(transfers)), aisle) > 0.65:
        raise ValueError("Midtown West transfer no longer matches its measured aisle")
    (apron,) = (a for a in survey.chunks(world, "station_aprons") if a.get("origin") == origin)
    p, q = apron["link"]["p0"], apron["link"]["p1"]
    if (
        len(approach) != 3
        or not np.array_equal(approach[-2:], [p, q])
        or not 0.0 < p[2] - q[2] < 0.55
    ):
        raise ValueError("Changed station flight")
    return np.vstack((aisle, approach))


def _same_side(graph, start, end):
    """Pavement junctions only. A zebra would enter another street."""
    path = station_links.same_side(graph, start, {end}, 55.0)
    if path is not None:
        return path
    raise ValueError("No continuous same-side footway")


def _guides(world, station, gate):
    # The existing stair toe meets the *inner* side of the pavement.
    # Ordinary gates face away from its outer side. Use the surveyed
    # toe to register a lane knot on the actual kerb strip.
    entry, stair = (BLOCK, ENTRY), (0, UNIT)
    pavement = Pavements(world, {entry: gate})
    q = station[-1]
    choices = []
    for i, (arm, _) in enumerate(pavement.strips):
        a, b = np.asarray(arm.start[1]), np.asarray(arm.end[1])
        delta = b - a
        t = float((q - a) @ delta / (delta @ delta))
        if 0.0 < t < 1.0 and math.dist(arm.curb(t), q) < 0.45 and arm.pavement > 3.0:
            choices.append((i, t))
    if len(choices) != 1:
        raise ValueError("Missing or ambiguous Midtown West kerb")
    i, t = choices[0]
    pavement.by_strip[i].append((stair, t))
    # Stay outside the deep planter and the public bench beside it.
    graph = pavement.network(0.80)
    road = _same_side(graph, graph.gates[stair], graph.gates[entry])
    # Follow the centre of the existing flight, taking the samples on
    # actual treads instead of exactly on vertical riser edges.
    walk = station_links.tread(station)
    return np.round(np.vstack((walk, road, gate[0])), 5)


def _drape(scene, guides):
    path = [guides[0].copy()]
    for i, (a, b) in enumerate(zip(guides, guides[1:])):
        part = fitted(scene, a, b)
        if part is None:
            raise ValueError(("Missing station footway", i))
        if i:
            path[-1][2] = max(path[-1][2], part[0, 2])
        path.extend(part[1:])
    path[-1] = guides[-1]
    result = np.asarray(path)
    for order in (result, result[::-1]):
        for a, b in zip(order, order[1:]):
            b[2] = max(b[2], a[2] - 0.56 * math.dist(a[:2], b[:2]))
    result = seat(scene, result.round(5), guides[:1], guides[-1:])
    if result is None or next(floor_gaps(scene, result), None) is not None:
        raise ValueError("Interrupted station floor")
    return result


def _signed(district, guides):
    scene = district.scene([Walk(0, 15, guides, None)])
    path = _drape(scene, guides)
    dense = []
    for a, b in zip(path, path[1:]):
        span = math.dist(a[:2], b[:2])
        if span < 0.001 or abs(a[2] - b[2]) > 0.58 * span + 0.00002:
            raise ValueError("Unsafe station grade")
        dense.extend(np.linspace(a, b, 1 + math.ceil(span / 0.08))[:-1])
    dense = np.array([*dense, path[-1]])
    walks = [Walk(i, 15, p, None) for i, p in enumerate((path, path[::-1], dense, dense[::-1]))]
    result = measure(district.scene(walks), walks)
    if result["failures"]:
        raise ValueError(("Blocked station exit", result["failures"][0]))
    return path


def connect(data, jobs, *, folders=()):
    rows = [job for job in jobs if job["bid"] == BLOCK]
    gates = {}
    registered = set()
    for job in jobs:
        for label, raw in zip(job.get("labels", ()), job.get("walks", ()), strict=True):
            if raw[1] == 15 and label.startswith("entrance "):
                gate = (job["bid"], int(label.split()[1]))
                if gate in gates or raw[0] != job["bid"]:
                    raise ValueError(("Ambiguous municipal entrance", gate))
                gates[gate] = np.array(raw[2:]).reshape(-1, 3)
            registered.add(label)
    if not rows and not gates:
        return
    removed = {r[0] for r in data["renewal"]["rows"]}
    world = json.loads(survey.GEOMETRY.read_bytes())
    doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
    source = survey.load()
    label = f"existing door{UNIT}"
    if rows:
        (job,) = rows
        if label in registered:
            raise ValueError("Duplicate Midtown West station route")
        station = _station(source, world, doors, removed)
        guides = _guides(world, station, gates[BLOCK, ENTRY])
        registered.add(label)
    stations = list(station_links.entrances(source, world, doors, removed, registered))
    if len({k for k, _ in stations}) != len(stations):
        raise ValueError("Ambiguous station doorway")
    proposals = list(station_links.streets(world, gates, stations))
    if not rows and not proposals:
        return
    keys = data["block_part_ids"]
    fixtures = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    district = District(
        folders,
        fixtures,
        removed,
        data["concourse_floors"],
        True,
        fixtures=data.get("fixture_refits", ()),
        refits=data.get("span_refits", ()),
    )
    # Commit the new routes only after all affected approaches pass. Keep
    # every earlier job row, including indices used by crossing receipts.
    extra = [(job, label, _signed(district, guides))] if rows else []
    if proposals:
        extra.extend(station_access.extend(district, world, jobs, gates, proposals, _signed))
    for owner, name, path in extra:
        owner["labels"].append(name)
        owner["walks"].append([owner["bid"], 15, *path.ravel().tolist()])
