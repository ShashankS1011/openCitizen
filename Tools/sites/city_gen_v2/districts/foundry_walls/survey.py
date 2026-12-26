"""Map equipment to exposed inclined concrete on decorated industrial shells."""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import atan2, degrees, floor
import numpy as np
import shapely as s

from . import tea
from .. import casings
from ..aisle_clearance import RADIUS, matrix
from ..footings import clearance, faces
from ..roadside.measure import _box_hit
from ..uppers.clearance import context
from ...quarters import renewal
from ...urban_blocks.verify.sources import Sources

HOST = "indc_stepped_workers_block_96m"
HOSTS = {HOST, "indc_double_wide_customs_hall_80m"}
PITCH = 6.24
SPAN = 6.12
HEAD = 3.10


@dataclass(frozen=True)
class Course(faces.Bay):
    holes: tuple

    @property
    def depth(self):
        return {"toe": 0.47, "riser": 0.47, "high": 0.97, "kiosk": 1.16, "cover": 2.54}[self.style]


@dataclass
class Slot(clearance.Slot):
    """Both visible and collision geometry stay entirely in this wall socket."""

    counters: tuple = tea.POINTS

    def waiting(self, counter):
        x, y, z, a = self.pose()
        centre = np.array([x, y, z])
        # Nominal one metre countertop. A service route needs the actual
        # ground grade at both these points before it can be signed.
        p = np.array([counter, -tea.FRONT - 0.552, tea.TABLE - 1.0])
        return (np.array([p - [0.0, 0.232, 0.0], p]) @ matrix(a) + centre).round(5)

    def intersects(self, triangles, *, on_backing=False):
        b = self.bay
        local = (triangles - self.origin) @ self.axes.T
        low = np.array([-b.span * 0.5 - 0.025, -0.025, -0.04])
        high = np.array([b.span * 0.5 + 0.025, b.rise + 0.025, b.depth + 0.035])
        return _box_hit(local - (low + high) * 0.5, (high - low) * 0.5)

    def pose(self):
        u, v, _ = self.axes[0]
        return [round(float(k), 5) for k in (*self.origin, degrees(atan2(v, u)))]


def compatible(openings, mid):
    """Two clear pockets for the original operator wheel and shutter."""
    if len(openings) != 2 or not mid:
        return False
    holes = sorted((a, b, c, d) if mid > 0 else (-c, b, -a, d) for a, b, c, d in openings)
    slots = [(-1.55, 2.01, -0.16, 2.67), (1.581, 0.778, 2.255, 1.459)]
    return all(
        x >= left and y >= bottom and u <= right and v <= top
        for (x, y, u, v), (left, bottom, right, top) in zip(holes, slots)
    )


def panels(path):
    """Seat a fixed pitch across the actual solids between chamfers."""
    for fi, (plane, face, masks) in enumerate(faces.planes(path)):
        a, b, x, y = face.bounds
        if b > 0.68 or y < 7.52 or x - a < PITCH or plane.normal[2] < 0.025:
            continue
        # Derive width at the head, allowing for the battered corners.
        interval = face.buffer(-0.055).intersection(s.LineString([(a, 7.46), (x, 7.46)]))
        if interval.is_empty:
            continue
        left, _, right, _ = interval.bounds
        count = floor((right - left) / PITCH)
        pockets = ()
        if len(masks):
            pockets = tuple(part.bounds for part in s.get_parts(s.union_all(s.box(*masks.T))))
        for j in range(count):
            mid = (left + right) * 0.5 + (j - (count - 1) * 0.5) * PITCH
            x0, x1 = mid - SPAN * 0.5, mid + SPAN * 0.5
            for style, sill, top in (
                ("toe", 0.78, HEAD - 0.012),
                ("high", HEAD + 0.012, 7.44),
                ("riser", 0.78, 7.44),
            ):
                if not face.covers(s.box(x0 - 0.035, sill - 0.035, x1 + 0.035, top + 0.035)):
                    continue
                openings = tuple(
                    (l - mid, v - sill, r - mid, w - sill)
                    for l, v, r, w in pockets
                    if r > x0 and l < x1 and w > sill and v < top
                )
                # Only the original pressure pair has sockets for pre-existing
                # machinery. Every other interruption keeps the whole bay open.
                if openings and not (path.stem == HOST and style == "high" and compatible(openings, mid)):
                    continue
                yield fi, j, Course(plane, mid, sill, SPAN, top - sill, style, fi * 5 + j, openings)


def candidates(assets, rows, folders, districts):
    permitted = tuple(folders)
    blocks = renewal.load()
    inventory = {}
    for key, row, label in rows:
        if key not in HOSTS or not label.startswith("base["):
            continue
        if key not in inventory:
            path = casings.carrier(key, permitted)
            if not path or path.resolve() != assets.files[key].resolve() or key + "_c" in assets.files:
                raise ValueError("Cooling equipment needs the checked concrete shell")
            assets.watch(path)
            inventory[key] = list(panels(path))
        address = int(label[5:-1])
        if len(row) != 6:
            raise ValueError("Cannot seat utility walls on a tilted or scaled host")
        building = casings.Shell(address, key, tuple(row[2:]))
        bid = blocks.block(address)
        for fi, j, b in inventory[key]:
            if b.style == "riser":
                # Two or three vertical groups on a long return. Alternate
                # cadence on adjacent buildings, including mirrored castings.
                if (address + 2 * fi + j) % 4 != 0 or round(b.plane.normal[2] * 1.0e6) != tea.LEAN:
                    continue
                yield Slot.at(building, bid, fi * 100 + j, b)
                continue
            yield Slot.at(building, bid, fi * 100 + j, b)
            if bid in districts and not b.holes and round(b.plane.normal[2] * 1.0e6) == tea.LEAN:
                public = replace(b, style="kiosk" if b.style == "toe" else "cover")
                yield Slot.at(building, bid, fi * 100 + j, public)


def all_legs(plan, jobs, reserved):
    yield from clearance.legs(plan, jobs)
    for job in jobs:
        for r in job["walks"]:
            yield np.asarray(r[2:], float).reshape(-1, 3)
    for path in reserved:
        yield np.asarray(path, float)
    for cam in plan.get("survey", ()):
        a = np.asarray(cam[2:5], float) - [0.0, 0.0, 1.48]
        yield np.array([a, a])


def reservations(slots, footprints, low, high, legs):
    """Reserve the turning customer as well as the actual kiosk.

    Run the same pedestrian pass once for the sockets and all waiting poses.
    A route between two seats, a retained turn or the next block's crossing
    can rule out one tap even if the actual canopy and worktop are clear.
    """
    spaces = list(footprints)
    lo, hi = list(low), list(high)
    waiting = []
    for i, slot in enumerate(slots):
        if slot.bay.style != "kiosk":
            continue
        for counter in slot.counters:
            line = slot.waiting(counter)
            spaces.append(s.LineString(line).buffer(RADIUS + 0.002, quad_segs=24))
            lo.append(line[0, 2] - 0.04)
            hi.append(line[0, 2] + 0.04)
            waiting.append((i, counter))
    busy = clearance.pedestrians(s.STRtree(spaces), np.asarray(lo), np.asarray(hi), legs)
    for index in sorted(busy):
        if index < len(slots):
            continue
        i, counter = waiting[index - len(slots)]
        slots[i].counters = tuple(x for x in slots[i].counters if x != counter)
    return {i for i in busy if i < len(slots)}


def fit(plan, jobs, *, folders, reserved=()):
    assets = Sources(tuple(folders))
    rows = list(context(assets, plan, jobs, (), ()))
    proposals = list(candidates(assets, rows, folders, {j["bid"] for j in jobs}))
    if not proposals:
        return [], {}
    xyz = np.stack([p.corners for p in proposals])
    tree = s.STRtree(s.convex_hull(s.multipoints(xyz[:, :, :2])))
    lo, hi = xyz[:, :, 2].min(1), xyz[:, :, 2].max(1)
    stops = reservations(proposals, tree.geometries, lo, hi, all_legs(plan, jobs, reserved))
    reason = {k: "walk" for k in stops}
    clearance.neighbors(assets, rows, proposals, tree, lo, hi, stops)
    for k in stops:
        reason.setdefault(k, "occupied")
    if list(assets.changed()):
        raise ValueError("City changed during equipment survey")
    return proposals, reason


def independent(fitted):
    """Keep every pair of mounted volumes separated, including at chamfers.

    The conservative tests above compare against the existing city. Separating
    axes here also catch a collision between *new* panels on adjacent faces.
    """
    if not fitted:
        return
    xyz = np.stack([p.corners for p in fitted])
    tree = s.STRtree(s.convex_hull(s.multipoints(xyz[:, :, :2])))
    left, right = tree.query(tree.geometries, predicate="dwithin", distance=0.006)
    for i, j in zip(left, right):
        if i >= j:
            continue
        a, b = fitted[i].axes, fitted[j].axes
        directions = np.vstack((a, b, np.cross(a[:, None, :], b).reshape(-1, 3)))
        n = np.linalg.norm(directions, axis=1)
        directions = directions[n > 1e-6] / n[n > 1e-6, None]
        u = xyz[i] @ directions.T
        v = xyz[j] @ directions.T
        if not (np.any(u.max(0) + 0.005 < v.min(0)) or np.any(v.max(0) + 0.005 < u.min(0))):
            raise ValueError(("Intersecting wall mountings", fitted[i].pose(), fitted[j].pose()))
