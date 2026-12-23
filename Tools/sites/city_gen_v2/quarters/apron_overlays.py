"""Select optional terrace sleeves against the installed terrain, one site at a time.

This module only surveys and stages. Callers choose which addresses to build.
"""

from __future__ import annotations

from collections import Counter
from itertools import chain
from dataclasses import dataclass, replace
import math
import numpy as np
import shapely as s

from . import aprons, terrain
from ._envelope_geometry import stair_clear
from ._envelope_rules import SOLID
from .renewal_space import Corridors


@dataclass(frozen=True)
class Survey:
    bid: int
    index: int
    row: dict
    host: str
    doors: int
    jump: float
    location: float
    gap: float
    clear: bool
    obstructed: bool
    reason: str
    flight: aprons.Flight | None = None

    @property
    def key(self):
        return self.bid, self.index


def contact_free(local, flight):
    """Both the visible steps and the full-width smooth collision must clear.

    Reject partial repairs, including old treads sticking through the ramp,
    handrails crossing a wing and pavement crossfall breaking the landing.
    """
    width = flight.width * 0.5
    for (x, z), (u, h) in zip(flight.bearing, flight.bearing[1:]):
        projected = local.copy()
        projected[:, :, 2] -= z + (local[:, :, 0] - x) * ((h - z) / (u - x))
        cut = terrain.section(projected, -0.006, terrain.HEAD)
        if len(cut) and s.intersects(cut, s.box(x, -width, u, width)).any():
            return False
    # The tactile rib on a legacy tread can be 9 mm above its collision.
    for x, u, z in flight.steps():
        cut = terrain.section(local, z - 0.012, z + terrain.HEAD)
        if len(cut) and s.intersects(cut, s.box(x, -width, u, width)).any():
            return False
    return True


def footprint(f):
    return f.axis.box(f.bearing[0][0], -f.width * 0.5, f.length, f.width * 0.5)


def held(atlas, flight):
    """Keep static fixtures and the original feet, actors and traffic clear."""
    shape = footprint(flight)
    low = flight.z + flight.walk[0][1] - 0.35
    high = flight.z + flight.top + terrain.HEAD
    # The plate fills its full width. Only the movement corridor requires
    # full body height. A tree crown outside the travel lane can overhang
    # without the solid sleeve or the pedestrian sweep touching it.
    static = atlas.static
    fixed = atlas._committed
    clear = terrain.CLEAR
    path = [[x, y, z + terrain.STEP - terrain.GUARD] for x, y, z in flight.course]
    sweep = Corridors([("repair", path, clear, 0.0, terrain.HEAD - terrain.STEP + 0.05, clear)])
    zone = flight.axis.box(-flight.extension, -flight.width * 0.5, flight.length, flight.width * 0.5).buffer(
        clear + 0.01
    )
    for label, source in (("asset", atlas.assets), ("static", static), ("committed", fixed)):
        ids = source.nearby(zone)
        if label == "static":
            ids = np.asarray([i for i in ids if static.keys[i] in SOLID], int)
        ids = ids[(source.low[ids] <= high) & (source.high[ids] >= low)]
        if not len(ids):
            continue
        if len(sweep.cuts(source.shapes[ids], source.low[ids], source.high[ids], False)[0]):
            return label
        for i in ids:
            g = flight.axis.local_geometry(source.shapes[i].intersection(shape))
            if g.is_empty:
                continue
            x, _, u, _ = g.bounds
            left, right = np.interp([x, u], *np.asarray(flight.bearing).T)
            if source.high[i] >= flight.z + left - 0.445 and source.low[i] <= flight.z + right + 0.1:
                return label
    for kind in sorted(atlas.routes.masks(shape, low, high)):
        if kind in {
            "walk",
            "resident_or_camera",
            "interaction",
            "signal",
            "transfer",
            "fixture_light",
            "rail",
            "guide",
            "traffic",
            "harbour",
            "door_step",
        }:
            return kind
    return None


def pavement_index(site):
    from ..street_surface import StreetNetwork

    network = StreetNetwork(site.world["chunks"], district_bridges=True)
    paths = []
    for v in network.edges.values():
        g = s.Polygon([p[:2] for p in (v.start[0], v.end[0], v.end[1], v.start[1])])
        if g.is_valid:
            paths.append(g)
    return s.STRtree(paths)


def starters(local, flight, pavements):
    """A short toe transition only where the actual sidewalk can support it."""
    if not flight.uphill or flight.cut:
        return
    width = flight.width * 0.5
    # Barycentric pavement samples, preserving crossfall across the full cap.
    a, b, c = local[:, 0], local[:, 1], local[:, 2]
    u, v = b - a, c - a
    n = np.cross(u, v)
    keep = n[:, 2] > np.linalg.norm(n[:, :2], axis=1)
    a, u, v, n = a[keep], u[keep], v[keep], n[keep, 2]
    for depth in (0.24, 0.28, 0.32, 0.38, 0.42):
        plate = flight.axis.box(-depth - 0.21, -width, 0.0, width)
        if not pavements.query(plate, predicate="covered_by").size:
            continue
        x = -depth - a[:, 0]
        y = np.linspace(-width, width, 11)[:, None] - a[:, 1]
        s1 = (x * v[:, 1] - y * v[:, 0]) / n
        s2 = (u[:, 0] * y - u[:, 1] * x) / n
        z = a[:, 2] + u[:, 2] * s1 + v[:, 2] * s2
        eligible = (s1 >= -1e-8) & (s2 >= -1e-8) & (s1 + s2 <= 1 + 1e-8) & (np.abs(z) < 0.24)
        if not eligible.any(1).all():
            continue
        heights = np.where(eligible, z, -np.inf).max(1)
        start = round(float(heights.max() + 0.024), 5)
        if not 0.0 < flight.foot - start <= 0.66 * depth:
            continue
        if start - heights.min() > 0.185:
            continue
        yield replace(flight, extension=depth, start=start)


def inspect(atlas, bid, index, row, terrain_data, limits, host, doors, pavements):
    a, b = np.asarray(row["pavement"]), np.asarray(row["terrace"])
    pad = row["width_m"] * 0.5 + 0.03
    lo, hi = np.minimum(a, b) - [pad, pad, 0.5], np.maximum(a, b) + [pad, pad, 3]
    mins, maxs = limits
    ok = np.all((mins <= hi) & (maxs >= lo), axis=1)
    faces = terrain_data[ok]
    d, dz, pts = aprons.transform(faces, row)
    crossing = aprons.profile(pts, d, dz)
    jump, where, gap = crossing or (0.0, -1.0, d)
    clear = stair_clear(faces, row)
    base = Survey(
        bid, index, row, host, doors, jump, where, gap, clear, (bid, index) in atlas.blocked, "original"
    )
    if base.obstructed:
        return replace(base, reason="blocked")
    if gap > terrain.GUARD:
        return replace(base, reason="gap")
    if clear and abs(jump) <= terrain.STEP - terrain.GUARD:
        return base
    if dz < 0:
        # Inspect in ascent coordinates to compare actual floor heights.
        pts = pts.copy()
        pts[:, :, 0] = d - pts[:, :, 0]
        pts[:, :, 1] *= -1
        pts[:, :, 2] -= dz
    options = (0.68, 0.72, 0.82, 0.92, 0.64) if dz > 0 else (0.47, 0.58, 0.68, 0.78, 0.88, 0.42)
    reason = "geometry"
    if dz > 0:
        shift = round(row["width_m"] * 0.5 - terrain.CLEAR - 0.025, 4)
        if shift > 0:
            options += tuple(dict(landing=0.68, entry_shift=v) for v in (0.0, shift, -shift))
    for spec in options:
        try:
            flight = aprons.Flight.fit(row, spec)
        except ValueError:
            continue
        for candidate in chain((flight,), starters(pts, flight, pavements)):
            repaired = dict(row, landing=candidate.landing, sleeve=candidate)
            if not stair_clear(faces, repaired, check_steps=True):
                continue
            floors = np.concatenate([pts, candidate.contact()])
            valid = True
            for y in (candidate.shift - 0.42, candidate.shift + 0.42):
                rec = aprons.profile(floors, d, abs(dz), y, candidate.extension)
                if rec is None or abs(rec[0]) > terrain.STEP - terrain.GUARD or rec[2] > terrain.GUARD:
                    valid = False
                    break
            if not valid:
                reason = "crossfall"
                continue
            if not contact_free(pts, candidate):
                reason = "exposure"
                continue
            conflict = held(atlas, candidate)
            if conflict:
                return replace(base, reason=conflict)
            return replace(base, reason="offset" if candidate.shift else "fit", flight=candidate)
    return replace(base, reason=reason)


def survey(atlas, bids=None, *, require_entry=True):
    """Measure the actual source stairs, without applying a previous schedule.

    A physically possible patch also needs an open approach beyond its mouth.
    Check the candidate set as one group so an adjacent repair cannot strand a
    previously usable gate. Disable that last check only for diagnostics.
    """
    site = atlas.site
    if any(row["sleeve"] for rows in atlas.stairs.values() for row in rows):
        raise ValueError("Run the stair survey on the site before applying its repairs")
    by_source = {
        chunk["chunk_id"]: key for chunk, (key, _) in zip(site.world["chunks"], site.hosts, strict=True)
    }
    owners = {
        tuple(r["terrace"]): by_source[c["chunk_id"]]
        for c in site.world["chunks"]
        for r in c.get("terrace_access", ())
    }
    doors = Counter(
        tuple(r["route_to_pavement"][-2]) for r in atlas.doors if len(r["route_to_pavement"]) >= 2
    )
    pavements = pavement_index(site)
    occupied = []
    result = []
    for bid in sorted(atlas.stairs if bids is None else set(bids)):
        rows = atlas.stairs.get(bid)
        if not rows:
            continue
        plot = site.poly[site.by_id[bid]]
        radius = max(math.dist(r["pavement"][:2], r["terrace"][:2]) + r["width_m"] for r in rows)
        faces = atlas.chunks.faces(plot.buffer(radius + 0.05))
        limits = faces.min(1), faces.max(1)
        for j, row in enumerate(rows):
            p = tuple(row["terrace"])
            record = inspect(atlas, bid, j, row, faces, limits, owners[p], doors[p], pavements)
            if record.flight:
                occupied.append((len(result), footprint(record.flight)))
            result.append(record)
    if occupied:
        shapes = [g for _, g in occupied]
        u, v = s.STRtree(shapes).query(shapes, predicate="intersects")
        for i in np.unique(u[u != v]):
            k = occupied[i][0]
            result[k] = replace(result[k], reason="another_stair", flight=None)
    if require_entry:
        selected = schedule(result)
        if selected:
            trial = atlas.with_regraded(selected)
            valid = set()
            for bid in sorted({b for b, _ in selected}):
                after = {p.index for p in trial.block(bid).entries}
                before = {p.index for p in atlas.block(bid).entries}
                if before <= after:
                    valid.update((bid, k) for k in after - before)
            for i, rec in enumerate(result):
                if rec.flight and rec.key not in valid:
                    result[i] = replace(rec, reason="inward", flight=None)
    return tuple(result)


def schedule(records):
    """Only enable these same addresses when the corresponding meshes are active."""
    return {r.key: r.flight.spec for r in records if r.flight}


def cast(m, records, origin):
    """Append selected flights to a Fit at a known XYZ origin with zero yaw."""
    xo, yo, zo = origin
    for record in records:
        if record.flight:
            x, y, z, yaw = record.flight.placement
            record.flight.cast(m.moved(x - xo, y - yo, z - zo, yaw))
