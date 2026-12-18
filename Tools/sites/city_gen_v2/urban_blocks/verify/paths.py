"""Probe only declared doors, usable rooms and physical links between floors."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
import numpy as np

from ..plans import PITCH, RISE, RUN, TREAD
from .geometry import matrix

DEFAULT_LANES = (0.0, -0.4, 0.4, -0.8, 0.8)
DENSE_LANES = (0.0, -0.21, 0.21, -0.42, 0.42, -0.62, 0.62, -0.82, 0.82)


@dataclass(frozen=True)
class Service:
    key: str
    start: tuple
    limit: tuple


@dataclass(frozen=True)
class Trace:
    """Foot coordinates in local metres. A single point tests standing clearance."""

    kind: str
    name: str
    points: tuple
    stair: int | None = None
    offset: float = 0.0
    service: Service | None = None

    def array(self):
        p = np.asarray(self.points, dtype=float)
        if p.ndim != 2 or p.shape[1] != 3 or not len(p) or not np.isfinite(p).all():
            raise ValueError("Expected local XYZ floor points for " + self.name)
        return p

    @classmethod
    def counter(cls, name, points, key=None):
        """An aisle ending at the service lip. Verify the reach only for a declared host."""
        p = np.array(points, dtype=float)
        if len(p) < 2:
            raise ValueError("Missing counter approach " + name)
        job = Service(key, tuple(p[-2]), tuple(p[-1])) if key else None
        remaining = 0.68
        for i in range(len(p) - 1, 0, -1):
            span = math.dist(p[i], p[i - 1])
            if span > remaining:
                p[i] += (p[i - 1] - p[i]) * (remaining / span)
                return cls("counter", name, tuple(map(tuple, p[: i + 1])), service=job)
            remaining -= span
        raise ValueError("Counter aisle too short " + name)


def booth_plan(scene, part):
    """Known shop sills follow the design catalogue independently of the mesh."""
    from ...nightlane.catalogue import UNITS as NIGHT
    from ...tenants50.catalogue import UNITS as TENANTS

    prefix, _, slug = part.key.partition("_")
    unit = {"nl41": NIGHT, "tn50": TENANTS}.get(prefix, {}).get(slug)
    info = scene.spec[part.key]
    if unit is None:
        if "routes" not in info:
            scene.notes.append("Missing booth route contract for " + part.key)
        return info.get("routes", ())
    _, _, x, _, depth = unit
    if "routes" in info:
        expected = [] if x is None else [[x, depth]]
        actual = [route["points"][-1][:2] for route in info["routes"]]
        if actual != expected:
            scene.notes.append("Booth inventory disagrees with UNITS for " + part.key)
    if x is None:
        return ()
    return [{"role": "booth", "points": [[x, -0.18, 0.0], [x, depth, 0.0]]}]


def room_paths(scene, gates):
    for p in scene.parts:
        info = scene.spec[p.key]
        rotation = matrix(p.pose[3])
        offset = np.array(p.pose[:3])
        name = f"{p.plot}/{p.key}"
        if p.role == "venue":
            yield from venue(scene, p, info, rotation, offset, gates)
            continue
        if p.role not in {"court", "booth"}:
            yield from equipment(p, info, rotation, offset)
            continue
        # The room floor is the plate datum. Inventory points 4 cm above
        # that datum record the shop's finished sill, verified on the GLB.
        if p.role == "court":
            if "routes" not in info:
                scene.notes.append("Missing court route contract for " + p.key)
            for door in info.get("exits", ()):
                point = np.array(door["point"], float)
                if abs(point[2] - 0.04) < 0.0001:
                    point[2] = 0.0
                threshold = point @ rotation + offset
                outside = threshold + 1.06 * np.asarray(door["facing"]) @ rotation
                gates[p.key, p.plot].append((threshold, outside, door["role"]))
        routes = booth_plan(scene, p) if p.role == "booth" else info.get("routes", ())
        for row in routes:
            xyz = np.asarray(row["points"], float).copy()
            if np.allclose(xyz[:, 2], 0.04, rtol=0.0, atol=0.0001):
                xyz[:, 2] = 0.0
            points = xyz @ rotation + offset
            role = row["role"]
            label = f"{name}/{role}"
            if p.role == "booth":
                outside = np.array([xyz[0, 0], -1.35, xyz[0, 2]]) @ rotation + offset
                gates[p.key, p.plot].append((points[0], outside, "booth"))
            if role in {"passage", "arcade"} or row.get("through"):
                yield Trace("interior", label, tuple(map(tuple, points)))
            else:
                # A room endpoint need not be a counter. Only booths and
                # explicitly annotated service points assert a mesh hit.
                service = p.key if p.role == "booth" or row.get("service") else None
                yield Trace.counter(label, points, service)


def venue(scene, part, info, rotation, offset, gates):
    """Independently probe room paths and every named exterior sill in a venue."""
    from ... import boarding, soundhall

    if part.key == soundhall.KEY:
        doors, routes = soundhall.DOORS, soundhall.ROUTES
    elif part.key in boarding.KEYS:
        doors, routes = boarding.DOORS, boarding.ROUTES
    else:
        doors, routes = info.get("exits", ()), info.get("routes", ())
    if not doors or not routes:
        scene.notes.append("Missing venue route or exit contract for " + part.key)
    points = []
    for row in routes:
        local = np.asarray(row["points"], float) @ rotation + offset
        points.extend(local)
        label = f"{part.plot}/{part.key}/{row['role']}"
        yield Trace("venue", label, tuple(map(tuple, local)))
    for door in doors:
        p = np.array(door["point"], float) @ rotation + offset
        xy = door["facing"][:2]
        distance = door.get("outside_m", 1.17)
        outer = p + distance * np.array((*xy, 0.0)) @ rotation
        if not any(math.dist(p, pt) < 0.01 for pt in points):
            scene.notes.append(f"Disconnected venue threshold {part.key}/{door['role']}")
        gates[part.key, part.plot].append((p, outer, door["role"]))


def equipment(part, info, rotation, offset):
    """Walk declared landmarks and across the real deck/bridge handoffs."""
    ring = part.key.endswith("_circuit")
    if ring and not info.get("routes"):
        raise ValueError("Missing inspection route contract " + part.key)
    exits = {door["role"]: door for door in info.get("exits", ())}
    for row in info.get("routes", ()):
        points = list(row["points"])
        role = row["role"]
        if role in exits:
            door = exits[role]
            if math.dist(door["point"], points[-1]) < 0.01:
                points.append(np.add(door["point"], np.array(door["facing"]) * 1.21))
            elif ring:
                raise ValueError(f"Disconnected inspection bridge {part.key}/{role}")
        local = np.asarray(points, float) @ rotation + offset
        yield Trace(
            "ring" if ring else "interior",
            f"{part.plot}/{part.key}/{role}",
            tuple(map(tuple, local)),
        )


def entry_points(scene, ingress=None):
    town = scene.town
    if ingress is None:
        ingress = getattr(town, "ingress", None)
    if ingress is None and scene.block == 113 and getattr(town, "style", None) == "works":
        from ..east_foundry import INGRESS

        ingress = INGRESS
    if ingress is None and scene.block == 701 and getattr(town, "style", None) == "spark":
        from ..night_market import INGRESS

        ingress = INGRESS
    return () if ingress is None else tuple(ingress)


def paths(scene, *, ingress=None, lanes=DEFAULT_LANES):
    town = scene.town
    ingress = entry_points(scene, ingress)
    for i, p in enumerate(ingress):
        yield Trace("ingress", f"entry_{i}", (tuple(p) if len(p) == 3 else (*p, 0.0),))
    gates = defaultdict(list)
    yield from room_paths(scene, gates)
    for field, kind in (("through", "through"), ("rooms", "room")):
        for name, points in getattr(town, field, ()):
            yield Trace(kind, name, tuple(map(tuple, points)))
    for index, (level, point, key, plot) in enumerate(getattr(town, "ports", ())):
        p = (*point, level * PITCH)
        options = gates[key, plot]
        if options:
            i = min(range(len(options)), key=lambda j: math.dist(options[j][1], p))
            threshold, outside, role = options.pop(i)
            if math.dist(p, outside) > 0.07:
                raise ValueError(f"Unmatched gate {index} {plot}/{key} {p} {outside}")
            yield Trace("gate", f"{plot}/{key}/{role} #{index}", (p, tuple(threshold)))
        else:
            yield Trace("gate", f"{plot}/{key} #{index}", (p,))
    if hasattr(town, "ports") and any(gates.values()):
        raise ValueError(
            "Unmatched exterior thresholds: " + str([k for k, v in gates.items() if v])
        )
    for (key, plot), doors in gates.items():
        for threshold, outside, role in doors:
            yield Trace("gate", f"{plot}/{key}/{role}", (tuple(outside), tuple(threshold)))
    for level, frame, span, _, label in getattr(town, "entries", ()):
        pts = tuple((*frame.xy(0.0, sign * span * 0.5), level * PITCH) for sign in (-1, 1))
        yield Trace("underpass", label, pts)
    for i, flight in enumerate(getattr(town, "stairs", ())):
        half = RISE * TREAD * 0.5
        # Independent drawing dimensions, including the approaches at both ends.
        knots = (
            (-1.11, 0.0),
            (0.0, 0.0),
            (half, PITCH * 0.5),
            (RUN - half, PITCH * 0.5),
            (RUN, PITCH),
            (RUN + 1.11, PITCH),
        )
        for y in lanes:
            pts = tuple((*flight.axis.xy(x, y), flight.lower * PITCH + z) for x, z in knots)
            yield Trace("stair", f"flight{i} {y:+.2f}m", pts, i, y)
