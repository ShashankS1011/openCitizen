"""Read the finished market in site metres, including its optional layers.

The 140 shop shells are very large furnished meshes. Reading only each
GLB's vertex bounds for the broad phase lets us keep individual triangles
for a small set of obstacles at a time. Points from the Medina survey use
right-handed site XYZ. X runs to the right for a visitor facing a front,
the exterior lies on negative Y. Every related prop inherits the shop scale.
"""

from __future__ import annotations

import json
import struct
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from ....world.orbital_decks.deck_survey import runtime_row
from ..baked_furniture import stand_points
from ..kharis_craft import homes, survey
from ..kharis_medina import SIDECARS
from ..kharis_windworks import clearance as C
from ..rain_house import plan as rain
from ..wall_walk.survey import source


@dataclass(frozen=True)
class Building:
    index: int
    part: str
    row: tuple
    address: str
    district: str

    @property
    def scale(self):
        return self.row[8]

    @property
    def centre(self):
        return np.array(self.row[2:5])

    @property
    def angle(self):
        return self.row[5]


def bounds(file):
    """Full triangle envelope, including glass, ornaments and foundations."""
    with file.open("rb") as f:
        header = f.read(20)
        if header[:4] != b"glTF" or header[16:] != b"JSON":
            raise ValueError("Expected glTF 2 binary mesh at " + str(file))
        obj = json.loads(f.read(struct.unpack_from("<I", header, 12)[0]))
    if len(obj["nodes"]) != 1 or set(obj["nodes"][0]) - {"name", "mesh", "extras"}:
        raise ValueError("Unbaked geometry at " + str(file))
    a = [obj["accessors"][q["attributes"]["POSITION"]] for q in obj["meshes"][0]["primitives"]]
    low = np.min([q["min"] for q in a], axis=0)
    high = np.max([q["max"] for q in a], axis=0)
    a, b = np.asarray([[low[0], -high[2], low[1]], [high[0], -low[2], high[1]]])
    return (a + b) * 0.5 + C.SIGNS * (b - a) * 0.5


def _lod(plan):
    return json.loads((SIDECARS / ("mos_karran_" + plan + "_v1.json")).read_text())


def _rows(group, plan, offset):
    for i, (model, colour, *pose) in enumerate(plan["instances"]):
        if group in ("roofs", "windworks"):
            seat = plan["anchors"][i if group == "roofs" else plan["mounts"][i]]
            if len(seat) == 9:
                pose.extend((0.0, 0.0, seat[8]))
        if group == "street":
            a, b, pitch, scale = plan["mounts"][i]
            pose.extend((pitch, 0.0, scale))
        yield [offset + model, colour, *pose]


def _hosts(city, rows, ids, units):
    by_origin = {tuple(u["origin"]): u for u in units.values() if u["parent_part_id"].startswith("cdi")}
    by_xy = {tuple(u["centre"][:2]): u for u in city["enterable"].values()}
    for i, r in enumerate(rows):
        part = ids[r[0]]
        if not part.startswith("cdi"):
            continue
        u = by_origin.pop(tuple(r[2:5]))
        if (
            u["parent_part_id"] != part
            or u["yaw_deg"] != r[5]
            or len(r) != 9
            or r[6:8] != [0.0, 0.0]
            or not 0.87 <= r[8] <= 0.97
        ):
            raise ValueError("Resurvey CDI transform at " + u["unit_id"])
        address = by_xy[tuple(r[2:4])]
        if address["archetype"] != part:
            raise ValueError("Ambiguous market address at " + u["unit_id"])
        yield Building(i, part, tuple(r), u["unit_id"], address["district"])
    if by_origin:
        raise ValueError("Unmatched market address")


class Obstacles:
    """Compact broad phase. A bridge may span many cells. Store its
    complete three-dimensional envelope just once, including the gap.
    """

    def __init__(self, low, high, gap):
        self.low = low - gap[:, None]
        self.high = high + gap[:, None]
        self.grid = defaultdict(list)
        for i, (a, b) in enumerate(zip(self.low, self.high)):
            for key in C._cells(a, b):
                self.grid[key].append(i)

    def find(self, low, high):
        nearby = sorted({i for key in C._cells(low, high) for i in self.grid.get(key, ())})
        if not nearby:
            return []
        candidates = np.asarray(nearby)
        mask = np.all((self.low[candidates] <= high) & (self.high[candidates] >= low), axis=1)
        return candidates[mask].tolist()


def _interior_slots(units):
    """Use the authored scale and the registry's downscaled stand distance.

    The existing shops already embed furniture in their GLBs. Their
    smart-object entry points are loaded by the interior streaming pass,
    independently of the loose market fittings in the streets.
    """
    file = C.ROOT / "Content/Animation/SmartObjects/prop_interaction_registry.json"
    inventory = {d["part_id"]: d for d in json.loads(file.read_text())["props"]}
    for unit in units.values():
        if not unit["parent_part_id"].startswith("cdi"):
            continue
        for prop in unit["props"]:
            desc = inventory[prop["part_id"]]
            origin = prop["world_pos"]
            yaw = prop["yaw_deg"]
            scale = prop["scale"]
            starts = stand_points(desc, origin, yaw, scale)
            for slot, p in zip(desc["slots"], starts, strict=True):
                start = np.asarray(p)
                yield start, start, 0.46, C.HEAD
                hand = slot.get("hand_ik_target_local_m")
                if hand is not None:
                    end = C.turn(yaw) @ np.asarray(hand) * scale + origin
                    yield start + [0.0, 0.0, 1.08], end, 0.18, 0.245


def _bearing(units):
    """Full streamed tread, floor, parapet and soffit extents.

    Local positions and sizes here have already been scaled. Preserve the
    standing volume above each complete tread, including the side strips
    outside the centreline with which the approach path was surveyed.
    """
    for unit in units.values():
        yaw = unit["yaw_deg"]
        basis = C.turn(yaw)
        for detail in unit.get("structural_details", ()):
            kind = detail["kind"]
            if kind not in ("medina_step", "medina_floor", "medina_parapet", "medina_soffit"):
                continue
            reach = np.maximum(np.asarray(detail["size_m"]) * 0.5, 0.01)
            point = basis @ detail["local_center"] + unit["origin"]
            axes = C.turn(yaw + detail.get("local_yaw_deg", 0.0))
            if kind == "medina_step":
                point[2] += C.HEAD * 0.5
                reach[2] += C.HEAD * 0.5
            yield point, axes, reach + C.STRUCTURE_GAP


class Survey:
    def __init__(self):
        base, units, _ = homes.catalog()
        host = survey.street()
        files = source().sources
        self.ids = list(host["block_part_ids"])
        boxes = [bounds(files[name]) for name in self.ids]
        bottom = [float(p[:, 2].min()) for p in boxes]
        self.rows = [
            C._calibrated(self.ids[r[0]], runtime_row(self.ids[r[0]], r), bottom[r[0]]) for r in host["instances"]
        ]
        self.buildings = list(_hosts(base, self.rows, self.ids, units))
        self.reserved = list(C._exclusions(base))
        house = json.loads(rain.DATA.read_text())
        self.routes = list(C._routes(base, units, house))
        lights = [*base["lights"], *house.get("lights", [])]
        self.routes.extend(C._sockets(self.rows, self.ids))
        self.shop_slots = list(_interior_slots(units))
        self.routes.extend(self.shop_slots)
        self.bearing = list(_bearing(units))
        centres = np.asarray([c for c, _, _ in self.bearing])
        extents = np.asarray([np.abs(a) @ r for _, a, r in self.bearing])
        self.loads = Obstacles(centres - extents, centres + extents, np.zeros(len(centres)))
        self.replaced = {}
        # Preserve original and replacement envelopes simultaneously.
        for name in ("craft", "windworks", "souk", "street", "skyline", "windows", "roofs", "fringe", "eaves"):
            plan = _lod(name)
            lights.extend(plan.get("lights", []))
            if name in ("windows", "roofs"):
                for j, a in enumerate(plan["anchors"]):
                    self.replaced[a[0]] = len(self.rows) + j
            if name == "souk":
                for change in plan["cuts"]:
                    self.replaced[change["index"]] = len(self.rows) + change["entry"]
                self.routes.extend(C._routes(dict(walk_paths=[], player_spots={}, npc_spots=[]), {}, plan))
            self.rows.extend(_rows(name, plan, len(self.ids)))
            self.ids.extend(plan["block_part_ids"])
        cart = self.ids.index("mkst_street_food_synth_cart_3m")
        templates = [r[1:] for r in self.rows if r[0] == cart]
        for k in range(3):
            self.rows.extend([len(self.ids), *a] for a in templates)
            self.ids.append("pp01_cart_" + str(k))
        self.files = [files[n] for n in self.ids]
        boxes.extend(bounds(f) for f in self.files[len(boxes) :])
        # A neighbouring collision mesh can reach beyond the visible hull.
        # Include those points in broad phase, then inspect the actual faces.
        self.hulls = [files.get(f.stem + "_c") for f in self.files]
        for i, hull in enumerate(self.hulls):
            if hull:
                pair = np.vstack((boxes[i], bounds(hull)))
                a, b = pair.min(0), pair.max(0)
                boxes[i] = (a + b) * 0.5 + C.SIGNS * (b - a) * 0.5
        # A light point is a protected physical bulb. Keep its
        # 24 cm envelope free in the start scene and optional layers.
        self.bulbs = len(lights)
        for bulb in lights:
            point = np.asarray(bulb["point"]) - [0.0, 0.0, 0.16]
            self.routes.append((point, point, 0.24, 0.4))
        self.paths = C.Index()
        # Extra tolerance for plan coordinates and instance packing.
        self.routes = [(a, b, r + 0.009, h + 0.009) for a, b, r, h in self.routes]
        for j, (a, b, r, h) in enumerate(self.routes):
            self.paths.add(j, np.minimum(a, b) - [r, r, 0.08], np.maximum(a, b) + [r, r, h])
        self.low, self.high = survey.extents(self.rows, boxes)
        gap = np.array(
            [
                C.CRAFT_GAP if self.ids[row[0]].startswith(("kh01_", "pp01_cart_")) else C.STRUCTURE_GAP
                for row in self.rows
            ]
        )
        self.solid = Obstacles(self.low, self.high, gap)
