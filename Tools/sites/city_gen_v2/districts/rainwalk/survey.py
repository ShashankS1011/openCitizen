"""Find hosts on actual supported slab faces and signed, public walk segments."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import atan2, cos, degrees, dist, floor, pi

import numpy as np
import shapely as s
from shapely.ops import nearest_points

from ...urban_blocks import steps
from ...urban_blocks.fabrication import studio
from ...urban_blocks.plans import Axis, BEAM, PITCH, RUN, edges
from ...urban_blocks.verify.geometry import matrix
from ...quarters.wards import unit
from . import shoulders

PREFIX = "ub49_rainwalk_"

# Frequent, occasional and rare choices, in that order. The three pieces of
# a stair share a language. A garden is never a free-standing placement.
PATTERNS = {
    "capitol_civic": ("cascade silt turbine", "gimbal combs gill", "orchard rill", "veranda"),
    "hillside_oldtown": ("cascade turbine silt", "combs gimbal gill", "rill orchard", "veranda"),
    "midtown_residential": ("cascade silt turbine", "gimbal combs gill", "orchard rill", "veranda"),
    "grand_starport": ("silt turbine cascade", "gill gimbal combs", "rill orchard", "worktop"),
    "neon_underworld": ("turbine cascade silt", "gill combs gimbal", "rill orchard", "veranda"),
    "east_foundry": ("turbine silt cascade", "combs gill gimbal", "rill orchard", "worktop"),
    "maritime_harbor": ("silt cascade turbine", "combs gimbal gill", "rill orchard", "worktop"),
}


@dataclass(frozen=True)
class Site:
    bid: int
    kind: str
    style: str
    pose: tuple
    mount: str
    reach: tuple = ()
    priority: float = 0.0

    @property
    def part(self):
        return PREFIX + self.style

    @property
    def axis(self):
        return Axis(*self.pose[:2], self.pose[3])

    def volumes(self):
        """Conservative world volumes for physical scenery, including the access aisle."""
        a = self.axis
        z = self.pose[2]
        if self.kind == "flight":
            yield a.box(0.971, -1.25, 3.198, 1.25), z - 0.016, z + 1.32
            yield a.box(5.015, -0.19, 6.185, 0.19), z + 2.25, z + 2.38
            for y in (-0.649, 0.649):
                yield a.box(7.27, y - 0.193, 10.695, y + 0.193), z + 2.549, z + 4.644
        elif self.kind == "well":
            yield a.box(-1.36, -0.342, 1.36, 0.342), z - 0.339, z + 0.015
        else:
            yield (
                a.box(-1.55, 0.355, 1.55, 1.789),
                z - 0.016,
                z + (2.76 if self.style in shoulders.TABLES else 1.0),
            )
            # Build a full-width maintenance aisle in addition to reserving the body.
            yield access(self.reach), z + 0.026, z + 2.26
            if self.style in shoulders.TABLES:
                # Cover the person at the table as well as the work surface.
                yield a.box(-1.55, 0.532, 1.55, 2.948), z + 2.332, z + 2.76


def access(points):
    # Circumscribe the desired circular caps, including chord error.
    return s.LineString(points).buffer(0.56 / cos(pi / 32), quad_segs=8)


def _choice(zone, kind, value):
    pattern = PATTERNS[zone][kind].split()
    return pattern[min(len(pattern) - 1, int(value > 0.579) + int(value > 0.882))]


def _pose(axis, z):
    return tuple(round(float(q), 6) for q in (axis.x, axis.y, z, axis.angle))


def sheet(tri, pose, z=0.0):
    """Never use a convex hull or a building roof to span a hole in a deck."""
    if len(pose) != 4:
        raise ValueError("Expected a horizontal unscaled plate")
    faces = tri[np.max(np.abs(tri[:, :, 2] - z), axis=1) < 0.0007]
    if not len(faces):
        return s.Polygon()
    xy = (faces @ matrix(pose[3]) + pose[:3])[:, :, :2]
    # Adjacent triangles share exactly the same vertices even on an oblique corner.
    return s.union_all(s.polygons(xy))


def _signature(faces):
    """Ignore material partition and winding, retain the complete triangulation."""
    xyz, ids = np.unique(faces.reshape(-1, 3).astype("<f4"), axis=0, return_inverse=True)
    faces, count = np.unique(np.sort(ids.reshape(-1, 3), axis=1), axis=0, return_counts=True)
    return xyz, faces, count


def stock_flight(assets):
    """Re-measure any change to a stringer, landing or tread before fitting it."""
    if abs(PITCH - 5.24) > 0.0001 or abs(RUN - 11.2) > 0.0001:
        return False
    m = studio()
    steps.flight(m)
    for solid in (True, False):
        key = "ub49_stair" + ("_c" if solid else "")
        built = np.concatenate(
            [v for (slot, c), v in m.mesh.triangles().items() if c]
            if solid
            else [v for (slot, c), v in m.mesh.triangles().items() if slot >= 0]
        )
        if key not in assets.files:
            return False
        actual = assets.proxy(assets.files[key])
        if len(built) != len(actual) or any(
            not np.array_equal(a, b) for a, b in zip(_signature(built), _signature(actual))
        ):
            return False
    return True


def _lines(job, z, groups, clearance=0.003):
    """All endpoints come from the signed layout. Never infer lanes from a bare slab."""
    selected = []
    for row in job["walks"]:
        if row[1] not in groups:
            continue
        values = np.asarray(row[2:]).reshape(-1, 3)
        for a, b in zip(values, values[1:]):
            if (
                abs(a[2] - z) < clearance
                and abs(b[2] - z) < clearance
                and dist(a[:2], b[:2]) > 0.01
            ):
                selected.append((tuple(a[:2]), tuple(b[:2])))
    return s.MultiLineString(sorted(set(selected)))


def flight_sites(job, known, levels, zone, skips):
    bid = job["bid"]
    stairs = sorted(tuple(p) for k, p in job["placements"] if k == "ub49_stair")
    for i, pose in enumerate(stairs):
        if not known or len(pose) != 4:
            skips["unmeasured flight"] += 1
            continue
        a = Axis(*pose[:2], pose[3])
        floor = a.box(0.969, -1.25, 3.2, 1.25)
        support = next(
            (k for k, h, face in levels if abs(pose[2] - h) < 0.001 and face.covers(floor)), None
        )
        if not support:
            skips["missing stair bearing"] += 1
            continue
        chance = (unit("flight", bid) + 0.57 * i) % 1.0
        yield Site(bid, "flight", _choice(zone, 0, chance), pose, support)


def well_sites(job, zone, name, level, soffit, street):
    """Mount the fixture on the soffit above a real, supported lane below."""
    bid = job["bid"]
    grade = level - PITCH
    plane = soffit.intersection(street)
    room = plane.buffer(-0.6, quad_segs=4)
    if room.is_empty:
        return
    s.prepare(room)
    # The lower paving sits 34 mm over most of the cast deck.
    runs = _lines(job, grade, (14, 15, 17, 18), clearance=0.053)
    long = s.get_parts(runs)
    inside = s.union_all(long[s.length(long) > 2.4], grid_size=0.001).intersection(room)
    for part in s.get_parts(inside):
        if part.geom_type != "LineString" or part.length < 3.25:
            continue
        a, b = part.coords[0], part.coords[-1]
        angle = degrees(atan2(b[1] - a[1], b[0] - a[0]))
        n = 1 + floor((part.length - 3.25) / 9.05)
        for i in range(n):
            x, y = part.interpolate((i + 0.5) / n, normalized=True).coords[0]
            p = _pose(Axis(x, y, angle), level - BEAM)
            t = unit("well", bid, round(x, 2), round(y, 2))
            candidate = Site(
                bid, "well", _choice(zone, 1, t), p, name, priority=part.length + 0.6 * t
            )
            if room.covers(next(candidate.volumes())[0]):
                yield candidate


def edge_sites(job, zone, name, z, top, guard, heads):
    """Look *along* uninterrupted rails. Keep the stair fan and entire aisle clear."""
    bid = job["bid"]
    lines = _lines(job, z, (14, 17))
    if lines.is_empty or guard.is_empty:
        return
    stair = s.multipoints(heads)
    s.prepare(top)
    s.prepare(guard)
    for frame, width in edges(top.simplify(0.004)):
        if width < 4.53:
            continue
        n = max(1, floor((width - 0.96) / 3.67))
        for j in range(n):
            p = _pose(frame.subframe((j - (n - 1) * 0.5) * 3.67, 0.0), z)
            a = Axis(*p[:2], p[3])
            if not guard.covers(a.box(-1.978, 0.091, 1.978, 0.121)):
                continue
            pad = a.box(-1.55, 0.355, 1.55, 1.789)
            if not top.covers(pad) or stair.distance(pad) < 3.1:
                continue
            target = s.Point(a.xy(0.0, 2.491))
            near = nearest_points(lines, target)[0]
            travel = near.distance(target)
            if travel > 6.0:
                continue
            reach = (tuple(target.coords[0]), tuple(near.coords[0]))
            aisle = access(reach)
            if not top.covers(aisle) or aisle.intersects(pad) or aisle.distance(stair) < 0.74:
                continue
            t = unit("terrace", bid, round(p[0], 3), round(p[1], 3))
            # A larger awning needs a deep shoulder at the approach and a long
            # section of uninterrupted parapet. Shorter lips get lower planting.
            ample = width >= 6.4 and top.covers(a.box(-1.65, 0.41, 1.65, 3.385))
            kind = 3 if ample and t > 0.632 else 2
            style = _choice(zone, kind, unit("return", bid, *p))
            yield Site(
                bid,
                "edge",
                style,
                p,
                name,
                reach,
                priority=min(width, 14) * 0.133 + 2.57 * t - travel * 0.24,
            )


def propose(assets, jobs, plans, galleries):
    zones = {q["bid"]: q["zone"] for q in plans}
    active = defaultdict(list)
    for q in galleries:
        if q.get("points"):
            active[q["bid"]].extend(q["top"])
    known = stock_flight(assets) if active else False
    skipped = Counter()
    items = []
    for job in sorted(jobs, key=lambda q: q["bid"]):
        bid = job["bid"]
        if bid not in active:
            continue
        zone = zones.get(bid)
        if zone not in PATTERNS:
            skipped["unmeasured ward"] += 1
            continue
        lower, upper = f"ub49_lot{bid}_base", f"ub49_lot{bid}_walk"
        hosts = {k: p for k, p in job["placements"] if k in (lower, upper)}
        if len(hosts) != 2 or any(
            len(p) != 4 or k + "_c" not in assets.files or k not in assets.files
            for k, p in hosts.items()
        ):
            skipped["missing plate"] += 1
            continue
        z = hosts[upper][2]
        if abs(z - hosts[lower][2] - PITCH) > 0.001:
            skipped["unmeasured storey"] += 1
            continue
        base = sheet(assets.proxy(assets.files[lower + "_c"]), hosts[lower])
        tri = assets.proxy(assets.files[upper + "_c"])
        top = sheet(tri, hosts[upper])
        under = sheet(tri, hosts[upper], -BEAM)
        guard = sheet(tri, hosts[upper], 1.104)
        levels = ((lower, hosts[lower][2], base), (upper, z, top))
        heads = [t[:2] for t in active[bid] if abs(t[2] - z) < 0.001]
        for k, p in job["placements"]:
            if k == "ub49_stair" and len(p) == 4:
                a = Axis(*p[:2], p[3])
                if abs(p[2] - z) < 0.001:
                    heads.append(a.xy(0.0, 0.0))
                elif abs(p[2] + PITCH - z) < 0.001:
                    heads.append(a.xy(RUN, 0.0))
        items.extend(flight_sites(job, known, levels, zone, skipped))
        items.extend(well_sites(job, zone, upper, z, under, base))
        if heads:
            items.extend(edge_sites(job, zone, upper, z, top, guard, heads))
    return items, skipped
