"""Measure the intact Mos Karris site before cutting a single bank.

Everything here uses authored site X, Y, up, in metres. The runtime
terrace reader handles the X/north, minus Y/east rotation for us.
"""

from __future__ import annotations

import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, map_coordinates

from ..kharis_craft import survey as craft
from ..kharis_medina import APPROACHES, SIDECARS
from ..kharis_street import build as streets
from ..kharis_street.survey import Medina
from ..kharis_windworks import clearance as C
from ..kharis_windows import build as windows
from ..medina_survey import ROOT, SITE

CARAVAN = ROOT / "Content/Data/Caravan.json"
STEP = 4.0
ORIGIN = -800.0
COUNT = 401
WALL = "kwg_wall_corner_bastion_16m"
BUFFER = 1.18


def smooth(s):
    q = np.clip(s, 0.0, 1.0)
    return q * q * (3.0 - 2.0 * q)


def bounds(file):
    """Reserve both the drawing and the registered contact surface."""
    t = C.corners(file)[0]
    pair = file.with_stem(file.stem + "_c")
    if pair.exists():
        t = np.concatenate((t, C.corners(pair)[0]))
    return (t.max(0) + t.min(0)) * 0.5 + C.SIGNS * (t.max(0) - t.min(0)) * 0.5


def read_street(directory):
    # As with KharisStreet, include even the possible alternate food-cart
    # finishes. Reserve both original and cut hosts in the Souk and windows.
    view = Medina(directory, [])
    city = view.city
    for module in (streets, windows):
        src = json.loads(module.OUT.read_text())
        offset = len(city.files)
        city.ids.extend(src["block_part_ids"])
        city.files.extend(module.KIT / (name + ".glb") for name in src["block_part_ids"])
        for i, row in enumerate(src["instances"]):
            row = [row[0] + offset, *row[1:]]
            if module is streets:
                _, _, pitch, scale = src["mounts"][i]
                row.extend((pitch, 0.0, scale))
            city.rows.append(row)
    return city


def gate_clearances(scene):
    """Reserve each full gate mouth and an unobstructed 70 m outward run."""
    for gate in scene["fortified_perimeter_wall"]["gates"]:
        xy = np.array(gate["centre"][:2])
        n = np.array(gate["out_normal"])
        yield xy - 6.0 * n, xy + 70.0 * n, gate["clear_width_m"] * 0.5 + 2.0


def lanes(scene, caravan):
    yield from gate_clearances(scene)
    for x0, y0, x1, y1, r in caravan["lanes"]:
        yield np.array([x0, y0]), np.array([x1, y1]), r + 2.75


def boxes_for_spans(records):
    segments = list(records)
    a = np.asarray([r[0][:2] for r in segments])
    b = np.asarray([r[1][:2] for r in segments])
    radii = np.asarray([r[2] for r in segments])[:, None]
    return np.minimum(a, b) - radii, np.maximum(a, b) + radii


def yard_boxes(city, caravan):
    """Keep the complete influence of SpaceCaravan::Grade and its samples.

    AddYards may reject individual rows on steep ground. Protect every row
    regardless of that choice. The radial bound allows for yaw, slope and
    Nanite-expanded bounds. Grading adds a level margin of at most 1.55 m
    followed by a return of at most 6.8 m.
    """
    dims = {
        part: np.linalg.norm(np.ptp(bounds(city.files[city.ids.index(part)]), axis=0)[:2]) * 0.5
        for part in {r[0] for r in caravan["instances"]}
    }
    xy = np.asarray([r[1:3] for r in caravan["instances"]])
    radius = np.asarray([dims[k] * scale + 1.55 + 6.8 + 2.5 for k, _, _, _, scale in caravan["instances"]])[
        :, None
    ]
    return xy - radius, xy + radius


def approaches(site):
    # Primary approach to the city, then a straight corridor from the
    # advertised entry to each pad. Visitor cruise and ambient traffic
    # are higher still. The six vertical cylinders are protected separately.
    a = site["approach"]
    start = np.asarray(a["entry_point"])
    yield start, np.asarray(a["aim_point"])
    for pad in site["pads"]:
        yield start, np.asarray(pad["centre"]) + [0.0, 0.0, 0.72 * pad["clear_height_m"]]


def segment_clearance(lo, hi, start, end):
    """Height clearance over an XY box. Infinite when the ray never crosses it."""
    d = end - start
    first, last = 0.0, 1.0
    for owner in (0, 1):
        if abs(d[owner]) < 1.0e-9:
            if not lo[owner] <= start[owner] <= hi[owner]:
                return math.inf
            continue
        a = (lo[owner] - start[owner]) / d[owner]
        b = (hi[owner] - start[owner]) / d[owner]
        first, last = max(first, min(a, b)), min(last, max(a, b))
    if first > last:
        return math.inf
    return start[2] + min(first * d[2], last * d[2]) - hi[2]


def _stamp(taken, low, high, pad):
    """Vectorised closed rectangle union on the original 4 m grid."""
    size = taken.shape[0]
    x0, y0 = np.clip(np.ceil((low - ORIGIN - pad) / STEP).astype(int), 0, size).T
    x1, y1 = np.clip(np.floor((high - ORIGIN + pad) / STEP).astype(int) + 1, 0, size).T
    ink = np.zeros((size + 1, size + 1), dtype=np.int32)
    for x, y, sign in ((x0, y0, 1), (x1, y0, -1), (x0, y1, -1), (x1, y1, 1)):
        np.add.at(ink, (y, x), sign)
    taken |= np.cumsum(np.cumsum(ink[:-1, :-1], axis=0), axis=1) > 0


def payload(index):
    return index * STEP + ORIGIN


class Survey:
    def __init__(self, directory):
        self.site = json.loads(SITE.read_text())
        self.city = read_street(directory)
        self.caravan = json.loads(CARAVAN.read_text())
        self.grade = json.loads((SIDECARS / APPROACHES).read_text())["terrace_field"]
        tf = self.grade
        if (tf["grid_res_m"], tf["grid_w"], tf["grid_h"], tf["origin_x_m"], tf["origin_y_m"]) != (
            STEP,
            COUNT,
            COUNT,
            ORIGIN,
            ORIGIN,
        ) or tf["datum_z_m"] != 0.0:
            raise ValueError("Incompatible Mos Karris terrace survey")
        self.base = np.array(tf["heights_m"]).reshape(COUNT, COUNT)
        self.weight = np.array(tf["weights"]).reshape(self.base.shape)
        v, u = np.indices(self.base.shape)
        self.x, self.y = payload(u), payload(v)
        city = self.city
        self.low, self.high = craft.extents(city.rows, [bounds(p) for p in city.files])
        self.flights = list(approaches(self.site))
        self.lanes = list(lanes(self.site, self.caravan))
        pads = np.asarray(city.reserved)
        self.pad_boxes = pads[-len(self.site["pads"]) :]
        columns = self.pad_boxes
        # Tall traffic remains high until it reaches each pad. Reserve
        # 22 m of additional shoulder even outside the entire berth.
        self.obstacles = {
            "structure": (self.low[:, :2], self.high[:, :2]),
            "clear": (pads[:, 0, :2], pads[:, 1, :2]),
            "berth": (columns[:, 0, :2] - 22.0, columns[:, 1, :2] + 22.0),
            "yard": yard_boxes(city, self.caravan),
            "route": boxes_for_spans(city.routes),
            "road": boxes_for_spans(self.lanes),
        }
        self.gates = self.site["fortified_perimeter_wall"]["gates"]
        self.ring = sorted(
            [r[2:4] for r in city.rows if city.ids[r[0]] == WALL], key=lambda p: math.atan2(p[1], p[0])
        )
        if len(self.ring) != 24 or len(self.gates) != 6:
            raise ValueError("Expected the surveyed gates and 24 bastions")
        mask = Image.new("L", self.base.shape, 0)
        ImageDraw.Draw(mask).polygon([tuple(np.rint((np.array(p) - ORIGIN) / STEP)) for p in self.ring], fill=1)
        self.outside = distance_transform_edt(np.array(mask) == 0) * STEP
        # Every modified vertex influences the FOUR neighbouring cells.
        # Require clearance for that square, interpolation and the half-
        # metre QA walk probes. Never rely on where a rendered LOD lands.
        reserve = (self.outside < 10.0) | (self.weight != 255.0)
        for low, high in self.obstacles.values():
            _stamp(reserve, low, high, STEP + BUFFER)
        self.allowed = ~reserve
        self.free = distance_transform_edt(self.allowed) * STEP
        self.fade = smooth((self.free - 1.4) / 12.6)
        self.adjust = self.base.copy()

    def sample(self, x, y, field=None):
        x, y = np.broadcast_arrays(x, y)
        coord = (np.stack((y.ravel(), x.ravel())) - ORIGIN) / STEP
        a = self.adjust if field is None else field
        return map_coordinates(a, coord, order=1).reshape(x.shape)

    def flight_margin(self, lo, hi):
        arrive = min(
            segment_clearance(lo - [26.0, 26.0, 0.0], hi + [26.0, 26.0, 0.0], a, b) for a, b in self.flights
        )
        # SpaceServices::SpawnAmbientTrafficOver and ASpaceVisitor::Call.
        clear = min(p["clear_height_m"] for p in self.site["pads"])
        return min(arrive, min(320.0, max(160.0, 1.15 * clear)) - hi[2])
