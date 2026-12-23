"""Physical right-of-way and civic constraints, in absolute site coordinates."""

from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import shapely as s

from . import plan, renewal_space, reserve, survey, viaduct
from ._envelope_geometry import grouped
from .aprons import Flight


def mouths(site, regraded):
    """Source rows grouped without deduplicating distinct stairs on one edge."""
    rows = defaultdict(list)
    for row in survey.chunks(site.world, "terrace_access"):
        group = rows[row["block_id"]]
        key = row["block_id"], len(group)
        spec = regraded.get(key, 0.0)
        flight = Flight.fit(row, spec) if spec else None
        path = flight.course if flight else [row["pavement"], row["terrace"]]
        group.append(dict(row, landing=flight.landing if flight else 0.0, course=path, sleeve=flight))
    keys = {(bid, j) for bid, g in rows.items() for j, _ in enumerate(g)}
    if set(regraded) - keys:
        raise ValueError("Unknown terrace stair")
    return rows


def moving(site, stairs, doors):
    """Retain the swept approach, even when its floor is above another street."""
    active, _ = survey.instances(site.city)
    for record in renewal_space.activities(site.city, doors, active):
        # Use the oriented flight rectangle (including the 13 m wingspan
        # allowance) and the unlimited vertical approach in civic() below.
        if record[0] != "landing":
            yield record
    for rows in stairs.values():
        for row in rows:
            radius = (row["width_m"] + 2.35) / 2
            yield "stair", [row["pavement"], row["terrace"]], radius, 0.84, 2.45, radius
            if row["sleeve"]:
                yield "stair", row["course"], radius, 0.84, 2.45, radius
    for row in survey.chunks(site.world, "alleys"):
        radius = (row["width_m"] + 0.55) / 2
        yield "alley", [row["p0"], row["p1"]], radius, 0.84, 2.45, radius
    for row in survey.chunks(site.world, "interchange_links"):
        radius = (row["width_m"] + 3) / 2
        a, b = row["p0"], row["p1"]
        pts = [a, b]
        if row["kind"] == "elevated_stair_bridge":
            d = math.dist(a[:2], b[:2])
            if d > 1.5:
                # First section is a horizontal landing, not a constant slope.
                f = min(4.5 / d, 0.24)
                pts.insert(1, [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), a[2]])
        yield "interchange", pts, radius, 0.84, 4.2, radius
    for row in survey.chunks(site.world, "quay_walls"):
        a, b = row["p0"], row["p1"]
        x, y = row["inward_n"]
        pts = [[p[0] + x * 1.4, p[1] + y * 1.4, p[2]] for p in (a, b)]
        yield "quay", pts, 1.8, 10.5, 2.45, 1.8
    for line in survey.chunks(site.world, "rail_splines"):
        # Preserve the carriage and both directions of the guideway. This is
        # distinct from the high_line service route above and also covers
        # guideways without a train in the present timetable.
        radius = viaduct.GUIDE_M + 0.10
        pts = line["points"]
        yield "guide", pts + pts[: int(line["is_closed"])], radius, 3.2, 6.2, radius
    streets = survey.load("streets")
    for mark in streets.get("signals", ()):
        yield "signal", [mark["mark"], mark["button"]], 0.65, 0.2, 2.25, 0.65
    for traffic in streets.get("lanes", ()):
        yield "traffic", traffic["samples"], 2.8, 0.45, 4.5, 2.8


def concourse(site, catalogue):
    """Keep both fitted and original hub poses and all three door lines."""
    from ..urban_blocks import concourse as hall

    if hall.STATION not in catalogue:
        return
    extent = {hall.STATION: catalogue[hall.STATION]["extent"]}
    for entry, idx, axis, z, old in hall.survey(site, catalogue):
        row = site.city["instances"][idx].copy()
        row[4] = round(z + hall.CROWN - hall.NAVE, 5)
        shape, low, high = survey.obbs([(hall.STATION, row)], extent)
        yield "fitted_hall", shape[0], low[0], high[0]
        if entry.steps:
            yield "fitted_stair", axis.box(-7.28, 23.93, 7.28, entry.last + 0.08), z - 4.0, z + 1.4
        # 1.89 m either side of the central aisle plus .57 m radius,
        # beyond both ends and down to the lower street.
        yield (
            "hall_gate",
            axis.box(-2.5, -26.8, 2.5, max(26.8, entry.last + 1.32)),
            z + min(entry.toe, default=0) - 0.2,
            z + 2.45,
        )


def civic(site, catalogue):
    """Fixed shafts, apertures, protected views, and actual street edges."""
    from ..street_surface import StreetNetwork

    yield "vista", plan.parade(), -math.inf, math.inf
    # Same open-sky approach as reserve.civic. Its first len(pads) shapes are
    # the landing rectangles with margin, without the extended capsule ends.
    pads = iter(reserve.civic(site.city, site.world))
    for _ in site.city["pads"]:
        yield "landing", next(pads), -math.inf, math.inf
    for key in ("station_cuts", "station_aprons"):
        for row in survey.chunks(site.world, key):
            yield "station", s.Polygon(row["ring"]).buffer(2.25), -math.inf, math.inf
    for key in ("parks", "courtyards"):
        for row in survey.chunks(site.world, key):
            yield "court", s.Polygon(row["poly"]).buffer(0.55), -math.inf, math.inf
    for a, b, half, depth in survey.chunks(site.world, "plinths"):
        yield "plinth", reserve.lane([a, b], 2 * half + 0.4), min(a[2], b[2]) - depth, max(a[2], b[2]) + 2.25
    for row in survey.chunks(site.world, "markers"):
        x, y, z = row["base"]
        yield "marker", s.Point(x, y).buffer(1.52), z - 0.3, z + 4
    for k, row in site.shells:
        if k == reserve.FOUNDRY:
            for g in reserve.thresholds([(k, row)]):
                yield "hall_gate", g, row[4] - 0.2, row[4] + 2.45
    net = StreetNetwork(site.world["chunks"], district_bridges=True)
    for road in survey.chunks(site.world, "streets"):
        left, right = net.halves(road)
        # Each outer corner is a measured miter. End caps on a centreline
        # buffer would consume land across every skewed junction.
        p = np.asarray([left.a, left.b, left.start[1], left.end[1], right.start[1], right.end[1]])
        shape = s.convex_hull(s.multipoints(p[:, :2]))
        yield "street", shape, p[:, 2].min() - (3.26 if road["is_bridge"] else 0.24), p[:, 2].max() + 4.5
    for row in survey.chunks(site.world, "rail_splines"):
        for a in row["points"][:-1]:
            if a[7] and not a[4]:
                point = s.Point(*a[:2])
                foot = min(a[2] - 4.0, a[3] - 3.5)
                yield "pier", point.buffer(1.82), foot, a[2] - 2
                yield "pier", point.buffer(3.63), a[2] - 5.55, a[2]
    yield from concourse(site, catalogue)
    for g, low, high in zip(*grouped(site, catalogue), strict=True):
        yield "skin", g, low, high


SOLID = frozenset(("pier", "skin", "fitted_hall", "fitted_stair"))
SWEPT = frozenset(("rail", "guide", "traffic", "harbour"))


class Zones:
    """Immutable index of absolute-height static volumes."""

    def __init__(self, rows):
        keys, areas, low, high = [], [], [], []
        for k, g, a, b in rows:
            if not a <= b or g.is_empty or not g.is_valid:
                raise ValueError("Invalid envelope on " + k)
            keys.append(k)
            areas.append(g)
            low.append(a)
            high.append(b)
        self.keys = keys
        self.shapes = np.asarray(areas, object)
        self.low = np.asarray(low)
        self.high = np.asarray(high)
        self.index = s.STRtree(self.shapes)

    def nearby(self, zone):
        return self.index.query(zone, predicate="intersects")

    def masks(self, ids, low, high, only=None):
        groups = defaultdict(list)
        use = ids[(self.high[ids] >= low) & (self.low[ids] <= high)]
        for i in use:
            k = self.keys[i]
            if only is None or k in only:
                groups[k].append(self.shapes[i])
        # Skin strips within a stratum do not overlap, but adjacent strata
        # can. A robust union must not leave inaccessible hairline seams.
        return {k: s.union_all(v) if len(v) > 1 else v[0] for k, v in groups.items()}


class Approaches:
    """Check the sloping approach *outside* a terrace against fixed assets.

    Reserving a stair does not prove the pavement end can be walked. Sweep the
    body above the actual endpoint grade, not above the nominal terrace level.
    """

    def __init__(self, stairs, assets, static):
        from .terrain import CLEAR, STEP, HEAD, GUARD

        index = []
        records = []
        for bid, rows in stairs.items():
            for j, row in enumerate(rows):
                pts = [[x, y, z + STEP - GUARD] for x, y, z in row["course"]]
                index.extend([(bid, j)] * (len(pts) - 1))
                records.append(("stair", pts, CLEAR, 0.0, HEAD - STEP + 0.04 + 2 * GUARD, CLEAR))
        self.index = index
        self.sweep = renewal_space.Corridors(records)
        self.blocked = self.contacts(assets, lambda i: not assets.site.overhead.grouped[i])
        self.blocked.update(self.contacts(static, lambda i: static.keys[i] in SOLID))

    def contacts(self, source, solid=None):
        a, b, _, _ = self.sweep.cuts(source.shapes, source.low, source.high, False)
        return {self.index[j] for i, j in zip(a, b, strict=True) if solid is None or solid(i)}
