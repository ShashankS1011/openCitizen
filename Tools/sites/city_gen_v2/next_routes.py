"""Connect surveyed Meridian entrances to real street edges.

The parcel packer owns the building OBBs. This pass can turn a building
around its axis by 180 degrees to face a better frontage, preserving that
reservation. It only publishes a door where a player-sized route actually
exists from the sidewalk to a walkable island inside the mesh.
"""

from __future__ import annotations

from collections import defaultdict
import heapq
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from .city_profile import REGISTRY_PATH
from .geom2d import OBB2D, OBBIndex, point_to_segment_dist
from .street_surface import StreetNetwork, lerp


SURVEY = Path(__file__).with_name("walkin_survey.json")
RES = .40


def turn(x, y, yaw):
    t = math.radians(yaw)
    return x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)


def transform(origin, yaw, local):
    u, v = turn(local[0], local[1], yaw)
    return [round(origin[0] + u, 3), round(origin[1] + v, 3), round(origin[2] + local[2], 3)]


def footprint_index(site, profile, surveys):
    """Conservative woodwork, street props and tower footprints in plan."""
    master = json.loads(REGISTRY_PATH.read_text())
    parts = {a["id"]: a for kit in master["modular_kits"] for a in kit["parts"]}
    index = OBBIndex(32)
    for row_no, row in enumerate(site["instances"]):
        pid = site["block_part_ids"][row[0]]
        if pid.startswith("meridian_next_chunk_"):
            continue
        x, y, z, yaw = row[2:6]
        scale = row[8] if len(row) > 8 else 1
        bounds = surveys.get(pid) or parts.get(pid)
        if bounds and bounds.get("bounds_min"):
            lo, hi = bounds["bounds_min"], bounds["bounds_max"]
            if pid in surveys:
                # Both yaw choices fit this conservative envelope.
                hx, hy = (max(abs(a), abs(b)) for a, b in zip(lo[:2], hi[:2]))
            else:
                hx, hy = ((b-a) * .5 * scale for a, b in zip(lo[:2], hi[:2]))
                dx, dy = turn((lo[0]+hi[0])*.5*scale, (lo[1]+hi[1])*.5*scale, yaw)
                x, y = x + dx, y + dy
            low, high = z + lo[2]*scale, z + hi[2]*scale
        elif pid in profile.assets:
            spec = profile.assets[pid]
            hx, hy = spec.sx * .5, spec.sy * .5
            low, high = z + spec.zmin, z + spec.zmin + spec.sz
        else:
            continue
        index.add(OBB2D.create(x, y, hx, hy, yaw, tag=pid, meta=(low, high, row_no)))
    return index


def blocked(index, box, low, high, ignore=None):
    for other in index.intersecting_items(box):
        z0, z1, row_no = other.meta
        if row_no != ignore and z0 < high and z1 > low:
            return True
    return False


class Pavements:
    def __init__(self, network):
        samples = []
        self.edges = []
        for arm in network.edges.values():
            a, b = arm.outside(0), arm.outside(1)
            length = math.dist(a[:2], b[:2])
            if length < 2.8 or arm.chainage(b) <= arm.chainage(a):
                continue
            for t in range(math.ceil(length/3)):
                samples.append(lerp(a, b, (t + .5) / math.ceil(length/3))[:2])
                self.edges.append(arm)
        self.tree = cKDTree(samples)

    def nearest(self, x, y, dx, dy):
        # Only use the sidewalk on the correct side of the road. Match
        # the actual mitered edge rather than the source road centerline.
        _, ids = self.tree.query((x, y), k=4)
        for i in ids:
            edge = self.edges[i]
            if edge.dx * dx + edge.dy * dy < .77:
                continue
            a, b = edge.outside(0), edge.outside(1)
            dist, q, _ = point_to_segment_dist(x, y, a[0], a[1], b[0], b[1])
            if dist < .65 and .045 <= q <= .955:
                return edge, q
        return None


class Lot:
    def __init__(self, terrace, scene):
        self.z = terrace["z"]
        self.poly = terrace["poly"]
        x0, y0 = map(min, zip(*self.poly))
        x1, y1 = map(max, zip(*self.poly))
        self.x0, self.y0 = x0 - 2, y0 - 2
        size = math.ceil((x1 - x0 + 4) / RES), math.ceil((y1 - y0 + 4) / RES)
        image = Image.new("1", size, 0)
        draw = ImageDraw.Draw(image)
        draw.polygon([self.cell(*p) for p in self.poly], fill=1)
        for idx in scene.query_indices(x0, y0, x1, y1):
            obj = scene.items[idx]
            z0, z1, _ = obj.meta
            if z0 < self.z + 2.1 and z1 > self.z + .24:
                draw.polygon([self.cell(*p) for p in obj.corners()], fill=0)
        # The source floor must have walking clearance on all four sides
        # and across diagonal neighbors. Every output turn has the same test.
        self.floor = ndimage.binary_erosion(np.asarray(image), np.ones((3, 3)))
        self.labels, _ = ndimage.label(self.floor)
        self.gates = defaultdict(list)

    def cell(self, x, y):
        return round((x - self.x0) / RES), round((y - self.y0) / RES)

    def xyz(self, c):
        return [round(self.x0 + c[0] * RES, 3), round(self.y0 + c[1] * RES, 3), self.z]

    def region(self, p):
        i, j = self.cell(*p[:2])
        if i < 0 or j < 0 or i >= self.floor.shape[1] or j >= self.floor.shape[0]:
            return 0
        return self.labels[j, i]

    def access(self, pavements, scene):
        for a, b in zip(self.poly, self.poly[1:] + self.poly[:1]):
            length = math.dist(a, b)
            if length < 3.6:
                continue
            dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
            samples = max(1, math.ceil(length / 6.0))
            for i in range(samples):
                u = (i + .5) / samples
                x, y = a[0] + dx*length*u, a[1] + dy*length*u
                found = pavements.nearest(x, y, dx, dy)
                if not found:
                    continue
                edge, q = found
                ox, oy, oz = edge.outside(q)
                cx, cy, _ = edge.curb(q)
                dz = self.z - oz
                run = max(.8, abs(dz) * 1.85)
                if run > min(4.8, math.hypot(cx-ox, cy-oy) - .55 if dz > 0 else 4.8):
                    continue
                # The upper lip has to meet the higher of the two surfaces
                # without a retaining wall projecting through the low end.
                inside = .42 if dz >= 0 else run + .32
                outside = run + .28 if dz >= 0 else .36
                tx, ty = dy, -dx
                lot = [round(x - tx*inside, 3), round(y - ty*inside, 3), self.z]
                landing = [round(ox + tx*outside, 3), round(oy + ty*outside, 3), round(oz, 3)]
                start = [round(lot[0] - tx*.64, 3), round(lot[1] - ty*.64, 3), self.z]
                region = self.region(start)
                if not region:
                    continue
                box = OBB2D.create((start[0]+landing[0])*.5, (start[1]+landing[1])*.5,
                                    math.dist(start[:2], landing[:2])*.5+.57, 1.18,
                                    math.degrees(math.atan2(ty, tx)))
                if blocked(scene, box, min(self.z, oz) + .22, max(self.z, oz) + 2.):
                    continue
                self.gates[region].append(dict(start=start, terrace=lot, pavement=landing,
                                               width_m=2.25, used=False))

    def line(self, a, b):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for i in range(1, n):
            t = i / n
            if not self.floor[round(a[1] + (b[1]-a[1])*t), round(a[0] + (b[0]-a[0])*t)]:
                return False
        return True

    def route(self, start, gates):
        origin = self.cell(*start[:2])
        targets = {self.cell(*g["start"][:2]): g for g in gates}
        ordered = sorted(targets, key=lambda p: math.dist(origin, p))
        for end in ordered[:6]:
            if self.line(origin, end):
                return targets[end], []
        # Walk around occluding corners on a clearance-eroded occupancy
        # grid. The search cannot cross a wall diagonally.
        target = ordered[0]
        frontier = [(math.dist(origin, target), 0, origin)]
        previous = {origin: None}
        costs = {origin: 0}
        while frontier:
            _, cost, p = heapq.heappop(frontier)
            if p in targets:
                trail = [p]
                while previous[trail[-1]] is not None:
                    trail.append(previous[trail[-1]])
                simplified = [origin]
                idx = len(trail)-1
                while idx > 0:
                    nxt = idx - 1
                    while nxt > 0 and self.line(trail[idx], trail[nxt-1]):
                        nxt -= 1
                    simplified.append(trail[nxt])
                    idx = nxt
                return targets[p], [self.xyz(c) for c in simplified[1:-1]]
            if cost > costs[p]:
                continue
            x, y = p
            for q in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if self.floor[q[1], q[0]] and cost + 1 < costs.get(q, math.inf):
                    costs[q] = cost + 1
                    previous[q] = p
                    h = abs(q[0]-target[0]) + abs(q[1]-target[1])
                    heapq.heappush(frontier, (cost + 1 + h, cost + 1, q))
        return None

    def door(self, row_no, row, survey, scene):
        options = []
        for yaw in (row[5], round((row[5]+180) % 360, 2)):
            for entry in survey["entries"]:
                x = entry["approach_x"]
                door = transform(row[2:5], yaw, [x, entry["pos"][1], 0.])
                # Stand just beyond the real awning, facade and planters.
                for front in (.90, 1.3, 1.75):
                    p = transform(row[2:5], yaw, [x, survey["bounds_min"][1] - front, 0.])
                    p[2] = self.z
                    gates = self.gates.get(self.region(p))
                    if not gates:
                        continue
                    box = OBB2D.create((door[0]+p[0])*.5, (door[1]+p[1])*.5, .56,
                                       .5*math.dist(door[:2], p[:2]) + .12, yaw)
                    if blocked(scene, box, self.z + .22, self.z + 2., row_no):
                        continue
                    result = self.route(p, gates)
                    if result:
                        gate, via = result
                        path = [door, p, *via, gate["start"], gate["terrace"], gate["pavement"]]
                        distance = sum(math.dist(a,b) for a, b in zip(path, path[1:]))
                        options.append((distance, yaw, entry, path, gate))
                    break
        if options:
            dist, yaw, entry, path, gate = min(options, key=lambda v: v[0])
            row[5] = yaw
            gate["used"] = True
            return entry, path, round(dist, 2)
        return None


def route_walkins(site, geometry, profile, buildings):
    surveys = json.loads(SURVEY.read_text())
    chunks = geometry["chunks"]
    rows = site["instances"]
    by_lot = defaultdict(list)
    for row_no, building in enumerate(buildings, start=len(chunks)):
        row = rows[row_no]
        assert site["block_part_ids"][row[0]] == building.part_id
        if building.part_id in surveys:
            # The source model has its finished floor at local Z=0. The
            # terrace is 14 cm above the parcel, so lift finished floors by
            # 17 cm to preserve both the floor detailing and a low sill.
            row[4] = round(row[4] + .17, 2)
            by_lot[building.block_id].append((row_no, building))
    scene = footprint_index(site, profile, surveys)
    roads = StreetNetwork(chunks)
    pavements = Pavements(roads)
    entries = []
    for chunk in chunks:
        access = []
        for terrace in chunk["terraces"]:
            lot = Lot(terrace, scene)
            lot.access(pavements, scene)
            for row_no, building in by_lot[terrace["block_id"]]:
                row = rows[row_no]
                survey = surveys[building.part_id]
                result = lot.door(row_no, row, survey, scene)
                if result:
                    entry, path, distance = result
                    entries.append((building, row, survey, entry, path, distance))
            # Retain every needed stair, plus occasional connections on
            # quieter frontages to avoid dead-end courtyards.
            for gates in lot.gates.values():
                used = [g for g in gates if g["used"]]
                for gate in gates:
                    if all(math.dist(gate["start"], v["start"]) > 28 for v in used):
                        used.append(gate)
                for gate in used:
                    access.append({k: v for k, v in gate.items() if k not in ("used", "start")})
                    access[-1]["block_id"] = terrace["block_id"]
        chunk["terrace_access"] = access
    return entries, scene, roads
