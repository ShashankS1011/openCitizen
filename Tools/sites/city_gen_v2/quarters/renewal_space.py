"""Occupied movement, interaction and view bands of the original site.

Site metres throughout. Clip the 3D centerline to the height of a proposed
construction before projecting. A roof deck above an existing street is
possible. A beam cutting through the opening of that street is not.
"""

from __future__ import annotations

from collections import defaultdict
import json
import math

import numpy as np
import shapely as s

from . import survey
from .renewal import ENVELOPES, INTERACTIONS
from .viaduct import GUIDE_M
from ..baked_furniture import stand_points


def activities(city, doors, active, *, live=False):
    """Yield (use, route, body radius, below, above, full approach radius)."""
    for layer in (None, *survey.LAYERS):
        doc = survey.load(layer) if layer else city
        for mark in [*doc.get("npc_spots", ()), *doc.get("player_spots", {}).values()]:
            yield "resident_or_camera", [mark["point"]], 2.15, 0.2, 2.25, 2.15
        for lamp in doc.get("lights", ()):
            yield "fixture_light", [lamp["point"]], 0.35, 0.5, 0.5, 0.35
        for route in doc.get("walk_paths", ()):
            p = route["points"]
            yield "walk", p + p[: int(bool(route.get("closed")))], 0.57, 0.2, 2.25, 1.30 if layer else 1.55
        for transfer in doc.get("transfers", ()):
            for field in ("arrival", "reader"):
                if isinstance(transfer.get(field), list):
                    yield "transfer", [transfer[field]], 2.7, 0.2, 2.25, 2.7
    for pair in survey.load("case_lights")["pairs"]:
        for lamp in pair:
            yield "fixture_light", [lamp["point"]], 0.35, 0.5, 0.5, 0.35
    for row in doors:
        p = row["door_world_xyz"]
        a = math.radians(row["door_facing_yaw_deg"])
        lead = [p[0] + 3.25 * math.cos(a), p[1] + 3.25 * math.sin(a), p[2]]
        yield "door_step", [p, lead], 0.57, 0.20, 2.25, 1.95
        yield "door_route", row["route_to_pavement"], 0.57, 0.20, 2.25, 1.225
    for hub in city["hubs"]:
        yield "hub", [[*hub["xy"], 0.0]], 10.0, 100.0, 1000.0, 10.0
    for mark in city["showcase_anchors"].values():
        if "xy" in mark:
            goal = [*mark["xy"], mark["z"]]
            r = max(5.0, mark.get("radius_m", 0.0))
            yield "showcase", [goal], r, 0.20, 2.25, r
            if "eye" in mark:
                yield "showcase", [mark["eye"], goal], 0.57, 0.4, 0.4, 0.57
        else:
            yield "showcase", [[*mark[k], mark["z"]] for k in ("p0", "p1")], 5.0, 0.20, 2.25, 5.0
    yield "resident_or_camera", [city["approach"]["point"]], 0.57, 0.57, 0.57, 0.57
    transit = city["high_line"]
    for line in transit["lines"]:
        track = line["track"]
        yield "rail", track + track[: int(line["closed"])], GUIDE_M, 3.2, 6.2, GUIDE_M
    for trip in transit["harbour_traffic"]:
        yield "harbour", trip["track"], 8.0, 2.0, 9.0, 8.0
    for trip in transit["scenic"]["departures"]:
        yield "harbour", trip, 8.0, 2.0, 9.0, 8.0
    for t in [*transit["transfers"], *transit["ferry_transfers"]]:
        for field in ("arrival", "reader"):
            if isinstance(t.get(field), list):
                yield "transfer", [t[field]], 2.7, 0.2, 2.25, 2.7
    for pad in city["pads"]:
        x, y, z = pad["centre"]
        u, v = pad["nose"][:2]
        w, d = pad["size_m"][:2]
        # The centreline capsule contains the entire rectangular ship pad
        # and the original 13 metre clearance around its four corners.
        r = w * 0.5 + 13.0
        yield (
            "landing",
            [[x - u * d * 0.5, y - v * d * 0.5, z], [x + u * d * 0.5, y + v * d * 0.5, z]],
            r,
            0.2,
            pad["clear_height_m"],
            r,
        )
    definitions = {p["part_id"]: p for p in json.loads(INTERACTIONS.read_bytes())["props"]}

    # Keep both the active and dormant street layouts. Empty slots in
    # street overlays have two fields and are intentionally not re-indexed.
    def instances():
        if live:
            # A completed level has already selected each overlay. Do not
            # reserve another occupied seat where a bench used to be.
            yield from ((k, row) for k, row in active if len(row) >= 6)
            return
        for i, row in enumerate(city["instances"]):
            key = city["block_part_ids"][row[0]]
            yield key, row
            if active[i] != (key, row) and len(active[i][1]) >= 6:
                yield active[i]
        yield from active[len(city["instances"]) :]

    for key, row in instances():
        # The Saffron shelf and its two bars register selected cocktail-bar
        # slots in ASpaceSite, despite the different mesh ids.
        slots = None
        if key in ("sm01_handoff", "sm01_counter", "sm01_marketbar"):
            slots = {"bartender_station"}
            if key != "sm01_handoff":
                slots.update(("bar_stool_0", "bar_stool_2"))
            key = "mkhs_upscale_cocktail_bar_4m"
        if key in definitions:
            if len(row) != 6:
                raise ValueError("Remeasure transformed interaction " + key)
            definition = definitions[key]
            stands = stand_points(definition, row[2:5], row[5], 1.0)
            for entry, stand in zip(definition["slots"], stands, strict=True):
                if slots is None or entry["slot_name"] in slots:
                    yield "interaction", [stand], 0.57, 0.20, 2.25, 0.65


class Corridors:
    """Retained use across all tiers, independent of a retirement selection."""

    @classmethod
    def from_city(cls, city, doors=None, active=None):
        if doors is None:
            doors = json.loads(ENVELOPES.read_bytes())["envelopes"]
        if active is None:
            active, _ = survey.instances(city)
        return cls(activities(city, doors, active))

    def __init__(self, records):
        tags, data = [], []
        for key, pts, r, bottom, top, planned in records:
            if planned < r or min(r, bottom, top) < 0:
                raise ValueError("Invalid movement band")
            for a, b in zip(pts, pts[1:] or pts):
                if len(a) < 3 or len(b) < 3:
                    raise ValueError("Missing height on " + key)
                tags.append(key)
                data.append((*a[:3], *b[:3], r, bottom, top, planned))
        self.use = tags
        self.data = np.asarray(data, float).reshape(-1, 10)
        if not np.isfinite(self.data).all():
            raise ValueError("Nonfinite movement band")
        a, b = self.data[:, :2], self.data[:, 3:5]
        padding = self.data[:, 9:10]
        self.tree = s.STRtree(s.box(*(np.minimum(a, b) - padding).T, *(np.maximum(a, b) + padding).T))

    def cuts(self, areas, lo, hi, approach):
        """Return area/line pairs after exact elevation clipping."""
        area, segment = self.tree.query(areas)
        data = self.data[segment]
        bottom = lo[area] - data[:, 8]
        top = hi[area] + data[:, 7]
        left, right = data[:, 2], data[:, 5]
        use = (np.minimum(left, right) <= top) & (np.maximum(left, right) >= bottom)
        area, segment = area[use], segment[use]
        if not len(area):
            return area, segment, np.empty(0, object), np.empty(0)
        data = data[use]
        a, b = data[:, :3], data[:, 3:6]
        dz = b[:, 2] - a[:, 2]

        def fraction(z, flat):
            return np.clip(np.divide(z[use] - a[:, 2], dz, out=np.full_like(dz, flat), where=dz != 0), 0, 1)

        start, finish = fraction(bottom, 0.0), fraction(top, 1.0)
        p = a[:, :2] + start[:, None] * (b[:, :2] - a[:, :2])
        q = a[:, :2] + finish[:, None] * (b[:, :2] - a[:, :2])
        line = np.any(p != q, axis=1)
        shape = s.points(p)
        shape[line] = s.linestrings(np.stack([p[line], q[line]], axis=1))
        radius = data[:, 9 if approach else 6]
        match = s.dwithin(shape, areas[area], radius)
        return area[match], segment[match], shape[match], radius[match]

    def contacts(self, footprints, lo, hi):
        """Physical contacts only, for withdrawal dependency checks."""
        i, j, _, _ = self.cuts(np.asarray(footprints), np.asarray(lo), np.asarray(hi), False)
        for k, v in zip(i, j, strict=True):
            yield int(k), self.use[v]

    def masks(self, outline, lo, hi):
        """Keep full approach widths in the proposed build band, keyed by use.

        These are forbidden building areas, before any additional setback.
        Leave them available to existing passengers and retained devices.
        """
        if not lo <= hi or outline.is_empty or not outline.is_valid:
            raise ValueError("Invalid construction envelope")
        _, j, shape, radius = self.cuts(np.asarray([outline]), np.array([lo]), np.array([hi]), True)
        layers = defaultdict(list)
        # Enclose the requested round caps, including chord error.
        for i, g in zip(j, s.buffer(shape, radius / math.cos(math.pi / 32), quad_segs=8), strict=True):
            layers[self.use[i]].append(g)
        return {name: s.union_all(group) for name, group in sorted(layers.items())}
