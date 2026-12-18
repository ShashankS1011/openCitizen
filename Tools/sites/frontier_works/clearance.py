"""Measure the installed GLBs in the actual ASpaceSite::InstanceLocalTransform frame."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import numpy as np

from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.world.orbital_decks.clearance import intersects
from .stock import turn


@dataclass
class Passage:
    name: str
    start: np.ndarray
    end: np.ndarray
    radius: float
    height: float = 2.12
    step: float = 0.047

    def hits(self, tri):
        a, b = np.asarray(self.start), np.asarray(self.end)
        d = b - a
        row = np.hypot(d[0], d[1])
        u, v = d[:2] / row if row > 1.0e-6 else (1.0, 0.0)
        # Preserve the floor gradient on the gallery ramp. Check the whole
        # segment, including end caps and turn overlaps, without point sampling.
        along = d[2] / row if row > 1.0e-6 else 0.0
        q = (tri - a) @ np.array([[u, -v, -along * u], [v, u, -along * v], [0.0, 0.0, 1.0]])
        return intersects(
            q,
            np.array([-self.radius, -self.radius, self.step]),
            np.array([row + self.radius, self.radius, self.height]),
        )

    def bounds(self):
        lo = np.minimum(self.start, self.end) - [self.radius, self.radius, 0.14]
        hi = np.maximum(self.start, self.end) + [self.radius, self.radius, self.height + 0.14]
        return lo, hi


def passages(d):
    for pad in d["pads"]:
        size = pad["size_m"]
        width = max(size) if isinstance(size, list) else size
        centre = pad["centre"]
        yield Passage(pad["name"], centre, centre, width * 0.5 + 0.5, pad["clear_height_m"], -0.11)
        # Keep the inbound half-cylinder open for 150 m past each apron.
        end = np.array(centre) + np.array(pad["nose"]) * 150.0
        yield Passage(pad["name"] + "_approach", centre, end, width * 0.5, 180.0, -0.08)
    for name, spot in d["player_spots"].items():
        p = spot["point"]
        yield Passage(name, p, p, 0.65)
    for j, spot in enumerate(d["npc_spots"]):
        p = spot["point"]
        yield Passage(f"person_{j}", p, p, 0.425)
    for route in d["walk_paths"]:
        pts = route["points"]
        for a, b in zip(pts, pts[1:] + (pts[:1] if route["closed"] else [])):
            yield Passage(route["name"], a, b, 0.425)
    if d["name"] == "tycho":
        # Walk a 2.7 metre-wide corridor up to the aperture plinth.
        def mid(t):
            return (-21.55 - 6.0 * t * t * (3.0 - 2.0 * t), 67.031 + 38.39 * t, 0.067)

        for t in range(7):
            yield Passage("dish_service", mid(t / 8), mid((t + 1) / 8), 1.35, 2.4)
        # Full widths of both field roads, the exterior airlock and its connector.
        for a, b, w in (
            ((-76.0, 64.25), (53.25, 64.25), 2.74),
            ((-59.0, -79.0), (31.0, -79.0), 2.99),
            ((-22.0, 41.0), (-22.0, 61.5), 1.35),
            ((-21.0, 57.5), (-21.0, 61.5), 2.68),
        ):
            yield Passage("outside", (*a, 0.06), (*b, 0.06), w, 3.2 if w > 2.7 else 2.28)
    else:
        for row in d["instances"]:
            k = d["blocks"][row[0]]
            if k in ("plaza_wall_door", "hab_wall_door", "plaza_wall_front", "hab_wall_front"):
                a = np.asarray(row[2:5])
                axis = turn(row[5])[:, 1]
                yield Passage(k, a - 1.1 * axis, a + 1.47 * axis, 0.875, 2.2)
        # Keep 4.2 m clear through the entire approach. A broad square walk
        # goes either side of Tidewatch's existing monument.
        for a, b in ((-5.0, 89.0),) if d["name"] == "world_frosthold" else ((-5.0, 37.0), (51.0, 84.0)):
            yield Passage("centre", (a, 0.0, 0.06), (b, 0.0, 0.06), 2.1, 4.6)


def transformed(raw, row):
    # Interchange flips Blender Y. Legacy meshes then take yaw - 90 deg.
    return raw @ np.diag([1.0, -1.0, 1.0]) @ turn(row[3] - 90.0).T + np.asarray(row[:3])


def check(site, record, kit):
    tests = list(passages(site.d))
    extents = np.array([test.bounds() for test in tests])
    counts = Counter(
        volumes=len(tests),
        paths=len(site.d["walk_paths"]),
        people=len(site.d["npc_spots"]),
        pads=len(site.d["pads"]),
    )
    for key, rows in record["parts"].items():
        for suffix in ("", "_c") if key in record["solid"] else ("",):
            raw = read_triangles((kit / (key + suffix + ".glb")).read_bytes())
            tag = "solid" if suffix else "visual"
            counts[tag] += len(rows)
            counts[tag + "_tris"] += len(rows) * len(raw)
            for row in rows:
                tri = transformed(raw, row)
                if not np.isfinite(tri).all():
                    raise ValueError(f"Invalid geometry {key}")
                low, high = tri.min(axis=(0, 1)), tri.max(axis=(0, 1))
                candidates = np.flatnonzero(np.all((extents[:, 0] < high) & (extents[:, 1] > low), axis=1))
                for i in candidates:
                    if tests[i].hits(tri):
                        raise ValueError(
                            f"{site.name} {key}{suffix}@{row} blocks {tests[i].name} {tests[i].start}"
                        )
    return dict(counts)
