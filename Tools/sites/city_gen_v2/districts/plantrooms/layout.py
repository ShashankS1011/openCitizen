"""Fit complete service fronts before their individual fallback pieces.

Every upper module is independently carried by the casting, so losing
an occupied lower bay never leaves a canopy suspended over a missing post.
"""

from __future__ import annotations

import json
from math import floor
import numpy as np
import shapely as s

from . import HOSTS, SIZES, CRACKER, PREFIX
from .bearings import bearings
from .. import casings
from ..footings import clearance, faces
from ..foundry_walls import survey as installed
from ..uppers.clearance import context
from ..crossings_traffic import Traffic
from ...quarters import renewal, survey
from ...urban_blocks.verify.sources import Sources


class Panel(faces.Bay):
    @property
    def depth(self):
        return SIZES[self.style][2]


class Fitting(installed.Slot):
    @property
    def recipe(self):
        return self.bay.style, round(self.bay.plane.normal[2] * 1.0e6)

    @property
    def address(self):
        return self.building.row


def _rhythm(key, face):
    if key == CRACKER:
        # The south return has two original elbows at ±7 m. The opposite
        # wall carries a continuous line at 1.2 m and a central air intake.
        if face.edge == 0:
            return (-3.03, 3.03)
        if face.edge == 4:
            return (-6.73, 0.0, 6.73)
        return (-6.73, 6.73)
    span = face.support.bounds[2] - face.support.bounds[0]
    count = max(1, floor((span - 0.85) / 6.35))
    return tuple(6.35 * (j - 0.5 * (count - 1)) for j in range(count))


def _field(building, bid, face, commissioned=False):
    """Proposals in preference order. Each ordinal reserves its whole bay."""
    edge = face.edge
    seed = building.row + 5 * edge + 3 * bid
    shoe = 1.63 if building.key == CRACKER and edge == 4 else 0.72
    lifting = shoe + 2.942

    def offer(style, x, z, group):
        if not face.clear(style, x, z):
            return
        w, h, _ = SIZES[style]
        ordinal = edge * 1000 + group[0]
        bay = Panel(face.plane, x, z, w, h, style, seed)
        slot = Fitting.at(building, bid, ordinal, bay)
        yield (slot, tuple((building.row, edge, j) for j in group))

    if edge % 2:
        # Return the corner to the parent wall. Preserve the large paired
        # vertical pipes on the short bevels of the pressure towers.
        x, _, u, _ = face.support.bounds
        yield from offer("return", 0.5 * (x + u), 0.69, (0,))
        return
    front = _rhythm(building.key, face)
    broad = building.key != CRACKER
    if broad:
        for j in range((seed + 1) % 3, len(front) - 1, 4):
            yield from offer("jacket", 0.5 * (front[j] + front[j + 1]), shoe, (j, j + 1, 81 + j))
    cycle = ("controls", "dampers", "feed", "dampers", "feed", "controls", "feed", "dampers", "feed")
    for j, x in enumerate(front):
        service = cycle[(seed + j) % len(cycle)]
        if not broad:
            service = ("controls", "feed", "dampers")[(seed + j) % 3]
        yield from offer(service, x, shoe, (j,))
        if service != "dampers":
            yield from offer("dampers", x, shoe, (j,))
        if commissioned and not broad and shoe < 1.0:
            yield from offer("sampler" if service == "feed" else "console", x, shoe, (j,))
        yield from offer("tie" if broad else "lip", x, shoe + 2.354, (160 + j,))
        yield from offer("plinth" if broad else "shoe", x, shoe - 0.209, (200 + j,))
    if building.key == CRACKER and edge == 4:
        # Keep the original inspection grille at 5.2–7.6 m and the narrow
        # exposed pipe at 1.2 m open between their new upper/lower carriers.
        yield from offer("cowl", 0.0, 7.794, (240,))
        for j, x in enumerate(front):
            yield from offer("brake", x, 0.50, (250 + j,))
    # Pairing the upper returns changes the structural rhythm. A preserved
    # duct or private bridge can interrupt a pair at either end.
    if broad:
        for j in range(seed % 2, len(front) - 1, 2):
            style = "drum" if (seed + j // 2) % 3 else "branch"
            centre = 0.5 * (front[j] + front[j + 1])
            yield from offer(style, centre, lifting, (40 + j, 41 + j, 121 + j))
    for j, x in enumerate(front):
        first = "stack" if (seed + 3 * j) % 5 < 3 else "hood"
        for style in (first, "hood" if first == "stack" else "stack", "visor"):
            yield from offer(style, x, lifting, (40 + j,))
    # An uninterrupted load path between working bays, leaving the public aisle open.
    if broad:
        piers = tuple(front[0] - 3.175 + j * 6.35 for j in range(len(front) + 1))
    elif edge == 4:
        piers = (-3.466, 3.466)
    elif edge == 0:
        piers = (-6.30, 6.30)
    else:
        piers = ()
    for j, x in enumerate(piers):
        yield from offer("joint", x, shoe - 0.009, (80 + j,))
        yield from offer("upright", x, lifting, (120 + j,))
        if not broad:
            yield from offer("yoke", x, lifting, (120 + j,))


def candidates(assets, rows, commissioned=()):
    registry = renewal.load()
    surfaces = {}
    found = set()
    for key, pose, label in rows:
        if key.startswith(PREFIX):
            raise ValueError("Plantroom pass already installed")
        if key not in HOSTS:
            continue
        if (
            not label.startswith("base[")
            or not label.endswith("]")
            or len(pose) != 6
            or not np.isfinite(pose[2:]).all()
        ):
            raise ValueError("Missing original casting or changed scale at " + label)
        row = int(label[5:-1])
        if row in found:
            raise ValueError("Duplicate foundry host " + label)
        found.add(row)
        if key not in surfaces:
            surfaces[key] = list(bearings(assets, key))
        building = casings.Shell(row, key, tuple(pose[2:]))
        bid = registry.block(row)
        for face in surfaces[key]:
            yield from _field(building, bid, face, bid in commissioned)


def choose(groups, blocked):
    used = set()
    for i, (slot, reservations) in enumerate(groups):
        if i in blocked or used.intersection(reservations):
            continue
        used.update(reservations)
        yield slot


def _vehicles(slots, outlines):
    traffic = Traffic(json.loads(survey.GEOMETRY.read_bytes()), survey.load("streets")["lanes"])
    near = {}
    for i, slot in enumerate(slots):
        row = slot.address
        if row not in near:
            host = [outlines[j] for j, p in enumerate(slots) if p.address == row]
            near[row] = traffic.reserve(s.box(*s.total_bounds(host)))
        if outlines[i].distance(near[row]) <= 0.22:
            yield i


def select(plan, jobs, proposed, folders, reserved=(), *, instruments=None):
    assets = Sources(folders)
    rows = list(context(assets, plan, jobs, proposed, ()))
    approved = {job["bid"] for job in jobs} if instruments is not None else ()
    groups = list(candidates(assets, rows, approved))
    if not groups:
        return [], {}
    slots = [slot for slot, _ in groups]
    xyz = np.stack([p.corners for p in slots])
    tree = s.STRtree(s.convex_hull(s.multipoints(xyz[:, :, :2])))
    lo, hi = xyz[:, :, 2].min(1), xyz[:, :, 2].max(1)
    busy = clearance.pedestrians(tree, lo, hi, installed.all_legs(plan, jobs, reserved))
    walks = len(busy)
    busy.update(_vehicles(slots, tree.geometries))
    roads = len(busy) - walks
    clearance.neighbors(assets, rows, slots, tree, lo, hi, busy)
    # The clearance box of a projecting instrument contains that of a normal bay.
    # Offer the clear service front independently of its walk-up alternative.
    raised = {i for i, slot in enumerate(slots) if slot.bay.style in ("console", "sampler")}
    fitted = list(choose(groups, busy | raised))
    if instruments is not None:
        for i in sorted(raised - busy):
            slot = slots[i]
            instruments[(slot.address, slot.ordinal)] = slot
    installed.independent(fitted)
    if list(assets.changed()):
        raise ValueError("Changed equipment host while fitting service returns")
    return fitted, dict(
        proposals=len(groups), walk=walks, traffic=roads, occupied=len(busy) - walks - roads
    )
