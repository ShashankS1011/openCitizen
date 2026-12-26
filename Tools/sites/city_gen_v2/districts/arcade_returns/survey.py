"""Fit exterior returns between the existing reveals, windows and light bars.

All dimensions are in local metres from the asset origin. The measured wall
must still cover a complete rectangular seat and expose its whole depth.
The central stair, the existing vents and all the door apertures stay open.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json

import numpy as np
import shapely as s

from ...quarters import existing, renewal, survey
from ...quarters.plan import Axis
from ...quarters.wards import local
from .. import _walk_scene as scene
from ...urban_blocks.verify.geometry import matrix
from ..rainwalk import clearance

PREFIX = "ub49_archivolt_"
GALLERIA = "cdi3_skybridge_arcade_galleria_28m"
EMBASSY = "cdi3_high_society_embassy_pavilion_32m"

# Pitches include installation clearance on all four sides.
PROFILES = {
    # usable width, height and maximum outward reach
    "case": (3.09, 3.70, 0.318),
    "alcove": (2.52, 2.82, 0.286),
    "insert": (2.52, 1.28, 0.189),
    "brow": (3.09, 3.22, 0.518),
    "louver": (2.52, 3.22, 0.471),
    "cornice": (5.89, 0.706, 0.336),
    "retail": (7.226, 3.91, 0.733),
    "vault": (5.604, 3.80, 2.04),
    "soffit": (7.394, 0.718, 6.14),
}


@dataclass(frozen=True)
class Seat:
    face: str
    wing: int
    bay: int
    axis: Axis
    z: float
    profile: str

    @property
    def address(self):
        level = self.profile in ("brow", "louver")
        return self.face, self.wing, self.bay, level

    def regions(self):
        width, height, reach = self.extents
        w = width * 0.5
        if self.profile == "cornice":
            # The unmodified louvred vent lies in the open notch.
            yield -w, w, 0.463, height, reach
            yield -w, -0.542, 0.0, height, reach
            yield 0.542, w, 0.0, height, reach
        elif self.profile == "vault":
            # Only the soffit and its cantilever sit over the open gallery.
            yield -w, w, 0.0, height, 0.29
            yield -w, w, 2.58, height, reach
        else:
            yield -w, w, 0.0, height, reach

    @property
    def extents(self):
        return PROFILES[self.profile]


def sockets(key):
    if key == EMBASSY:
        # The pair of curved side walls return across the central slab.
        for n in (-1, 0, 1):
            a = Axis(n * 3.33, 11.125, 180.0)
            yield Seat("embassy", 0, n, a, 0.45, "case")
            yield Seat("embassy", 0, n, a, 1.25, "case")
            for level, z in enumerate((5.14, 8.69, 12.24, 15.79)):
                yield Seat("lantern", level, n, a, z, "brow")
        return
    if key != GALLERIA:
        raise ValueError("Unspecified host " + key)
    yield Seat("arcade", 0, 2, Axis(0.0, 8.78, 0.0), 3.39, "soffit")
    for wing in (-1, 1):
        # Recessed, open-front retail rooms have a deep back wall behind
        # a 2.4 m display and a 2.8 m portal. Do not fill the openings.
        yield Seat("retail", wing, 0, Axis(wing * 9.7, -4.2, 0.0), 0.19, "retail")
        a = Axis(wing * 5.8, -2.36, -wing * 90.0)
        yield Seat("arcade", wing, 0, a, 0.45, "alcove")
        a = Axis(wing * 5.8, 4.74, -wing * 90.0)
        yield Seat("arcade", wing, 1, a, 0.24, "vault")
        # Asymmetric bays around the old titanium pilaster.
        for bay, x in enumerate((10.75, 7.29)):
            a = Axis(wing * x, 9.40, 180.0)
            if bay == 0:
                yield Seat("rear", wing, bay, a, 0.38, "case")
            else:
                yield Seat("rear", wing, bay, a, 0.51, "alcove")
            yield Seat("rear", wing, bay, a, 1.98, "insert")
            yield Seat("rear", wing, bay, a, 4.63, "brow" if bay == 0 else "louver")
        yield Seat("flank", wing, 4, Axis(wing * 13.6, 3.196, wing * 90.0), 3.498, "cornice")
        # Keep the light bar at 3.40 m, side vents, controls, gold cap
        # and the perpendicular skywalk splice at 7.94 m completely free.
        for bay, y in enumerate((-1.61, 1.61, 4.78, 7.95)):
            a = Axis(wing * 13.6, y, wing * 90.0)
            if bay != 2:
                yield Seat("flank", wing, bay, a, 0.39, "alcove")
            yield Seat("flank", wing, bay, a, 1.98, "insert")
            if bay != 0:
                yield Seat("flank", wing, bay, a, 4.63, "louver")


def exposed(face, mounting, stone=None):
    """Full coplanar triangle union and a conservative outward prism test."""
    a = mounting.axis
    t = (face - [a.x, a.y, mounting.z]) @ matrix(-a.angle)
    if mounting.profile == "soffit":
        # Map vertical down onto the test's outward (-Y) axis. The ceiling
        # is 690 mm above this module's lowest datum.
        width, _, reach = mounting.extents
        c = t[:, :, (0, 2, 1)] * [1.0, 1.0, -1.0] - [0.0, 0.69, 0.0]
        return _base(c, -0.5 * width, 0.5 * width, 0.0, reach, 0.69, stone)
    for region in mounting.regions():
        if issue := _base(t, *region, stone):
            return issue
    return ""


def _base(t, left, right, z, top, reach, stone=None):
    near = ((t.max(axis=1) >= [left, -reach, z]) & (t.min(axis=1) <= [right, 0.0005, top])).all(1)
    t = t[near]
    seated = np.abs(t[:, :, 1]).max(axis=1) < 0.0002
    if stone is not None:
        seated &= stone[near]
    flat = t[seated]
    n = np.cross(flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0])
    plates = flat[n[:, 1] < -1.0e-7]
    if not len(plates):
        return "missing seat"
    trim = s.union_all(s.polygons(plates[:, :, (0, 2)]))
    if not trim.covers(s.box(left, z, right, top)):
        return "partial seat"
    if (t[:, :, 1].min(axis=1) < -0.0002).any():
        return "existing relief"
    return ""


def _stone(path, bodies):
    """A new window, door or even an exactly flush poster is not masonry."""
    with path.open("rb") as stream:
        header = stream.read(20)
        doc = json.loads(stream.read(int.from_bytes(header[12:16], "little")))
    materials = doc.get("materials", ())
    faces = doc["meshes"][0]["primitives"]
    return np.concatenate(
        [
            np.full(
                len(group),
                "material" in primitive
                and materials[primitive["material"]].get("name") == "CDI3_Day_TravertineSciFi",
                dtype=bool,
            )
            for group, primitive in zip(bodies, faces, strict=True)
        ]
    )


def measure(assets, key):
    if key not in assets.files:
        return [], Counter({"missing host": 1})
    files = clearance.parts(assets, key)
    candidates = list(sockets(key))
    missing = Counter()
    for path in files:
        assets.watch(path)
        bodies = list(existing.meshes(path))
        stone = _stone(path, bodies) if path == assets.files[key] else None
        wall = np.concatenate(bodies)
        del bodies
        # The host contains hundreds of thousands of triangles. First bound
        # each prism in host coordinates, then transform the small exact set.
        low = wall.min(1).T
        high = wall.max(1).T
        good = []
        for seat in candidates:
            width, height, reach = seat.extents
            x, y, u, v = seat.axis.box(-width * 0.5, -reach, width * 0.5, 0.001).bounds
            keep = (
                (high[0] >= x - 0.001)
                & (low[0] <= u + 0.001)
                & (high[1] >= y - 0.001)
                & (low[1] <= v + 0.001)
                & (high[2] >= seat.z - 0.001)
                & (low[2] <= seat.z + height + 0.001)
            )
            reason = exposed(wall[keep], seat, None if stone is None else stone[keep])
            if reason:
                missing[reason] += 1
            else:
                good.append(seat)
        candidates = good
    return candidates, missing


@dataclass(frozen=True)
class Fit:
    index: int
    bid: int
    mount: str
    source: tuple
    socket: Seat
    trade: str
    district: str = ""
    kind = "facade"

    @property
    def axis(self):
        x, y, _, a = self.source
        b = self.socket.axis
        return Axis(x, y, a).subframe(b.x, b.y, b.angle)

    @property
    def pose(self):
        a = self.axis
        return tuple(
            round(float(v), 6) for v in (a.x, a.y, self.source[2] + self.socket.z, a.angle % 360)
        )

    def volumes(self):
        z = self.pose[2]
        for left, right, lo, hi, reach in self.socket.regions():
            yield self.axis.box(left, -reach, right, 0.028), z + max(0.01, lo), z + hi


def bearing(q, label, pose):
    return label == f"base[{q.index}]" and pose == q.source


def _streets(world, jobs):
    # The main base tape contains long unbroken sidewalks with no route knot
    # for tens of metres. Test the segment, not the nearest supplied vertex.
    for run in survey.chunks(world, "streets"):
        ends = np.asarray((run["p0"], run["p1"]))
        delta = ends[1] - ends[0]
        length = float(np.linalg.norm(delta[:2]))
        if length < 0.01:
            continue
        half = 0.5 * (run["width_m"] + run["sidewalk_m"])
        offset = np.array([delta[1], -delta[0], 0.0]) * (half / length)
        yield ends - offset
        yield ends + offset
    for run in survey.chunks(world, "alleys"):
        yield run["p0"], run["p1"]
    for job in jobs:
        for row in job["walks"]:
            pts = list(zip(row[2::3], row[3::3], row[4::3], strict=True))
            yield from zip(pts, pts[1:])


class Fronts:
    """Choose full piers or runs when a public frontage passes in front of them."""

    def __init__(self, world, jobs):
        self.active = {j["bid"] for j in jobs}
        self.lines = np.asarray(list(_streets(world, jobs))).reshape(-1, 2, 3)
        self.tree = s.STRtree(s.linestrings(self.lines[:, :, :2]))
        self.exposed = {}

    def facing(self, q):
        if q.mount == EMBASSY:
            return True
        wing = q.socket.wing
        tag = q.index, q.socket.face, wing
        if tag not in self.exposed:
            self.exposed[tag] = self._street(q, wing)
        return self.exposed[tag]

    def _street(self, q, wing):
        if q.socket.face in ("retail", "arcade"):
            return q.bid in self.active
        x, y, z, yaw = q.source
        key = Axis(x, y, yaw)
        if q.socket.face == "rear":
            frame = key.subframe(wing * 9.7, 9.4, 180.0)
            width = 4.4
        else:
            frame = key.subframe(wing * 13.6, 2.6, wing * 90.0)
            width = 7.3
        query = frame.box(-width, -11.5, width, -0.61)
        ids = self.tree.query(query, predicate="intersects")
        if not len(ids):
            return False
        legs = self.lines[ids]
        ab = legs[:, 1] - legs[:, 0]
        to = np.asarray((frame.x, frame.y)) - legs[:, 0, :2]
        f = (to * ab[:, :2]).sum(1) / ((ab[:, :2] ** 2).sum(1) + 1.0e-9)
        heights = legs[:, 0, 2] + np.clip(f, 0.0, 1.0) * ab[:, 2] - z
        return bool(np.any((heights > -2.75) & (heights < 4.65)))


def offer(assets, data, jobs, retail=False):
    omitted = {r[0] for r in data["renewal"]["rows"]}
    assets.watch(survey.GEOMETRY)
    world = json.loads(survey.GEOMETRY.read_bytes())
    blocks = {b["block_id"]: b["district"] for b in survey.chunks(world, "terraces")}
    fronts = Fronts(world, jobs)
    del world
    active = assets.city()
    calibration = scene.calibration(assets)
    catalog = renewal.load()
    by = {}
    proposals = []
    exclude = Counter()
    for key, row, label in scene.retained(
        assets,
        omitted,
        data["concourse_floors"],
        data.get("span_refits", ()),
        data.get("fixture_refits", ()),
    ):
        if key not in (GALLERIA, EMBASSY) or not label.startswith("base["):
            continue
        if len(row) != 6:
            exclude["non-rigid placement"] += 1
            continue
        index = int(label[5:-1])
        nominal = active["instances"][index]
        if (
            key in calibration
            or active["block_part_ids"][nominal[0]] != key
            or tuple(nominal[2:]) != tuple(row[2:])
        ):
            exclude["variable host"] += 1
            continue
        bid = catalog.block(index)
        if key not in by:
            by[key], missing = measure(assets, key)
            exclude.update(missing)
        trade = local(blocks[bid], bid, *row[2:4]).trade
        for seat in by[key]:
            q = Fit(index, bid, key, tuple(row[2:]), seat, trade, blocks[bid])
            if not fronts.facing(q):
                exclude["inward"] += 1
            elif seat.profile == "retail" and not retail:
                exclude["no cabinet kit"] += 1
            else:
                proposals.append(q)
    return proposals, exclude


def approve(sites):
    """A high transom can survive a rising pavement even where the case cannot."""
    chosen = []
    addresses = set()
    for q in sites:
        address = q.index, q.socket.address
        if address in addresses:
            continue
        addresses.add(address)
        chosen.append(q)
    return chosen
