"""Public station exits which lie on a municipal sidewalk, outside any parcel.

Work from the active transfer, through its own retained host and flight. Only
consider a gate on that same pedestrian strip. A nearby lot on another deck
or across a carriageway does not qualify. No transit or geometry mutations.
"""

from __future__ import annotations

from collections import defaultdict
from heapq import heappop, heappush
from math import cos, dist, radians, sin

import numpy as np

from ..next_routes import transform
from ..quarters import survey
from .crossings_graph import Pavements

# The high-line arrival in next_tickets, followed by clear aisle turns in
# module space. The elevated station has a train parked across the direct
# line to the exit. Go around the end of the tactile strip and the train.
AISLES = {
    "cdi2_interior_underground_tram_station_24m": ((-0.4, -7.55, 0.01),),
    "cdi3_elevated_tram_maglev_transfer_hub_32m": (
        (-9.4, -3.95, 0.05),
        (-15.0, -3.74, 0.046),
        (-15.0, -9.58, 0.046),
    ),
}


def tread(station):
    """Avoid taking vertical floor samples exactly on the edges of risers."""
    walk = station.copy()
    along = walk[-1, :2] - walk[-2, :2]
    offset = 0.025 * along / np.linalg.norm(along)
    walk[-2, :2] += offset
    walk[-1, :2] -= offset
    walk[-4, 2] += 0.01
    walk[-1, 2] += 0.09
    return walk


def entrances(source, world, doors, removed, registered):
    """Match a unique live station, physical apron, clear door and destination."""
    hosts, flights, arrivals = defaultdict(list), defaultdict(list), defaultdict(set)
    for i, row in enumerate(source["instances"]):
        key = source["block_part_ids"][row[0]]
        if key in AISLES and len(row) == 6:
            hosts[key, tuple(row[2:])].append(i)
    for i, apron in enumerate(survey.chunks(world, "station_aprons")):
        if "origin" in apron and "link" in apron and "stair_cut" in apron:
            flights[(*apron["origin"], apron["yaw_deg"])].append((i, apron["link"]))
    for transfer in source["high_line"]["transfers"]:
        arrivals[transfer["to"]].add(tuple(transfer["arrival"]))
    for door in doors:
        module = door["part_id"]
        label = f"existing door{door['building_id']}"
        if module not in AISLES or label in registered or not door["door_vestibule_clear"]:
            continue
        origin, yaw = door["center_xyz"], door["yaw_deg"]
        pose = (*origin, yaw)
        live = hosts[module, pose]
        if len(live) != 1 or live[0] in removed or len(flights[pose]) != 1:
            continue
        ((i, link),) = flights[pose]
        path = door["route_to_pavement"]
        if (
            f"existing flight{i}" in registered
            or len(path) != 3
            or path[1:] != [link["p0"], link["p1"]]
            or dist(path[1][:2], path[2][:2]) < 0.5
        ):
            continue
        inside = [transform(origin, yaw, p) for p in AISLES[module]]
        landing = tuple(inside[0])
        matches = [points for points in arrivals.values() if landing in points]
        if matches != [{landing}]:
            continue
        angle = radians(door["door_facing_yaw_deg"])
        aisle = np.subtract(path[0], [0.82 * cos(angle), 0.82 * sin(angle), 0.0])
        # At a wide doorway, follow the clear edge of the concourse
        # through its actual centre and turn onto the offset stair axis.
        centre = np.asarray(door["door_world_xyz"])
        if dist(centre, path[0]) > 0.25:
            aisle = centre
        yield label, np.vstack((inside, aisle, path))


def same_side(graph, start, ends, limit):
    """Stop at the nearest street entrance. Never introduce a road crossing."""
    queue, visited = [(0.0, (start,))], set()
    while queue:
        cost, path = heappop(queue)
        tip = path[-1]
        if tip in ends:
            return np.array(path)
        if tip in visited:
            continue
        visited.add(tip)
        for other, length in graph.links[tip].items():
            if other not in visited and other not in graph.zebra and cost + length <= limit:
                heappush(queue, (cost + length, (*path, other)))
    return None


def _anchor(pavement, q):
    # Register a flight on an actual half-road only. A subway stair can
    # touch the gutter (16 cm lower), but not end midway across a traffic lane.
    choices = []
    for i, (arm, _) in enumerate(pavement.strips):
        a, b = np.asarray(arm.curb(0.0)), np.asarray(arm.curb(1.0))
        v = b - a
        t = float((q - a) @ v / (v @ v))
        if not 0.0 < t < 1.0:
            continue
        kerb = np.asarray(arm.curb(t))
        across = np.subtract(arm.outside(t), kerb)
        width = np.linalg.norm(across[:2])
        if width < 1.2:
            continue
        inset = (q - kerb)[:2] @ across[:2] / width
        projection = kerb[:2] + across[:2] * np.clip(inset / width, 0.0, 1.0)
        if inset <= width and dist(projection, q[:2]) <= 0.95 and abs(kerb[2] - q[2]) <= 0.2:
            choices.append((dist(q, kerb), i, t))
    return min(choices, default=None)


def streets(world, gates, stations):
    """Yield the nearest gate and two guides along its connected street edges."""
    if not gates or not stations:
        return
    pavement = Pavements(world, gates)
    toes = {}
    for n, (label, walk) in enumerate(stations):
        anchor = _anchor(pavement, walk[-1])
        if anchor is None:
            continue
        _, i, t = anchor
        key = (-1, n)
        toes[key] = label, walk
        pavement.by_strip[i].append((key, t))
    if not toes:
        return
    ordinary, inner = pavement.network(0.27), pavement.network(0.12)
    goals = {ordinary.gates[k]: k for k in sorted(gates) if k in ordinary.gates}
    for key, (label, walk) in toes.items():
        lane = same_side(ordinary, ordinary.gates[key], goals, 180.0)
        if lane is None or len(lane) < 2:
            continue
        end = goals[tuple(lane[-1])]
        kerb = same_side(inner, inner.gates[key], {inner.gates[end]}, 180.0)
        yield label, tread(walk), end, lane, kerb, pavement
