"""Measure the two exported East Foundry assemblies in metres.

The centre paving is a separate city module at 4 cm. Its entire footprint
is checked for kit intrusions before supplying the floor for the walk test.
"""

from __future__ import annotations

from collections import Counter
from itertools import pairwise
import math
import unittest

import numpy as np

from ..qa.mesh_uv_report import measure, sections
from ..sites.city_gen_v2 import stair_court as sc
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_stair_court as installer
from ..world.orbital_decks.clearance import intersects


def glb(b, solid):
    return sc.DEST / (b.id + ("_c" if solid else "") + ".glb")


def faces(b, solid):
    return read_triangles(glb(b, solid).read_bytes())


def intervals(b):
    """Publish reservations for entire legs, aperture depth and full stair width."""
    data = b.entry()
    for route in data["routes"]:
        for start, end in pairwise(route["points"]):
            yield route["role"], start, end, route["width_m"], route["height_m"]
    for step in data["stairs"]:
        yield "grade", step["base"], step["top"], step["clear_width_m"], 2.36
    for d in data["doors"] + [j["threshold"] for j in data["stairs"]]:
        p = np.array(d["point"])
        v = np.array(d["facing"])
        depth = 1.218 if d["role"] == "stair" else 0.879 if v[1] else 0.681
        yield "door " + d["role"], p + 0.517 * v, p - depth * v, d["width_m"], 2.36


def obstructed(t, start, end, width, height, solid):
    """Shear a constant-grade prism to a box before triangle clipping.

    Testing only bounding boxes against the sloping floor either reports
    the rising stair as an obstruction or misses a hanging duct above it.
    """
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    d = b - a
    axis = int(np.abs(d[:2]).argmax())
    slope = d[2] / d[axis]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    lo[1 - axis] -= width * 0.5
    hi[1 - axis] += width * 0.5
    gap = 0.0003 if solid else 0.097 if slope else 0.022
    # Submillimetre inset only at a shared boundary between two panels.
    lo[:2] += 0.0002
    hi[:2] -= 0.0002
    lo[2] = a[2] + gap
    hi[2] = a[2] + height
    if slope:
        t = t.copy()
        t[:, :, 2] -= (t[:, :, axis] - a[axis]) * slope
    return intersects(t, lo, hi)


def vertical(t, point, offset=0.22):
    """First face under the centre of the expected foot path."""
    offset = np.array((0.0, 0.0, offset))
    d = rays(t, point + offset, point - offset)
    if not len(d):
        return None
    return (1.0 - 2.0 * d.min()) * offset[2]


def floor_quad():
    row = [(-9.0, -1.9, 0.04), (9.0, -1.9, 0.04), (9.0, 1.9, 0.04), (-9.0, 1.9, 0.04)]
    return np.asarray([[row[i] for i in j] for j in ((0, 1, 2), (2, 3, 0))])


def box(t, low, high):
    return t[((t.min(1) <= high) & (t.max(1) >= low)).all(1)]


class TestStairCourt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = {r["id"]: r for r in installer.validate(sc.DEST)}

    def test_package_contract(self):
        self.assertEqual(set(self.records), {"sc42_bath", "sc42_works"})
        for c in sc.COURTS:
            entry = c.entry()
            published = self.records[c.id]
            self.assertEqual(entry, {k: published[k] for k in entry})
            self.assertLess(len(published["materials"]), 23)
            self.assertLess(published["collision_triangles"], 8000)
            self.assertLess(published["triangles"], 150000)
            self.assertEqual(
                {d["role"] for d in entry["doors"]},
                {r["role"] for r in entry["routes"]} - {"alley", "stairs"},
            )
            self.assertTrue(3.8 <= entry["bridge_z_m"] <= 4.4)
            self.assertEqual(entry["paving_by_site"], [[-9.0, -1.9, 0.04], [9.0, 1.9, 0.04]])
            self.assertEqual(len(entry["routes"][1]["points"]), 25)
            for step in entry["stairs"]:
                self.assertEqual((step["risers"], step["treads"]), (25, 24))
                self.assertLess(math.degrees(math.atan(step["rise_m"] / step["going_m"])), 34.0)

    def test_full_extent_and_reserved_street(self):
        for b in sc.COURTS:
            for solid in (False, True):
                with self.subTest(court=b.id, solid=solid):
                    t = faces(b, solid)
                    self.assertTrue(np.isfinite(t).all())
                    np.testing.assert_allclose(t.min((0, 1)), [-9.0, -4.6, -0.76], rtol=0.0, atol=1.0e-5)
                    np.testing.assert_allclose(t.max((0, 1)), [9.0, 4.6, b.height], rtol=0.0, atol=1.0e-5)
                    self.assertFalse(intersects(t, [-9.01, -1.89998, -0.8], [9.01, 1.89998, 3.13999]))

    def test_clear_paths_landings_and_door_depths(self):
        for b in sc.COURTS:
            for solid in (False, True):
                t = faces(b, solid)
                t = t[t[:, :, 2].min(1) < b.bridge + 2.39]
                for role, u, v, w, h in intervals(b):
                    with self.subTest(court=b.id, solid=solid, role=role, start=u):
                        self.assertFalse(obstructed(t, u, v, w, h, solid))
                # Include the end of the customer's reach and turning radius.
                # Check shoulders and head over the grade changes too.
                for entry in b.entry()["routes"]:
                    for x, y, z in entry["points"]:
                        low = 0.422 if abs(x) in (7.4, 1.15) else 0.0003 if solid else 0.022
                        if z not in (0.04, b.bridge):
                            low = 0.422
                        self.assertFalse(
                            intersects(t, [x - 0.45, y - 0.45, z + low], [x + 0.45, y + 0.45, z + 1.9]),
                            (b.id, solid, entry["role"], x, y, z),
                        )

    def test_smooth_physical_floor_and_uniform_rises(self):
        for b in sc.COURTS:
            t = np.concatenate([faces(b, True), floor_quad()])
            for route in b.entry()["routes"]:
                for u, v in pairwise(route["points"]):
                    a, d = np.asarray(u), np.asarray(v) - u
                    axis = int(np.abs(d[:2]).argmax())
                    sub = box(t, np.minimum(u, v) - [0.43, 0.43, 0.24], np.maximum(u, v) + [0.43, 0.43, 0.24])
                    for f in np.linspace(0.0, 1.0, math.ceil(np.linalg.norm(d) / 0.078) + 1):
                        for off in (-0.402, 0.0, 0.402):
                            foot = a + f * d
                            foot[1 - axis] += off
                            gap = vertical(sub, foot)
                            self.assertIsNotNone(gap, (b.id, route["role"], foot))
                            self.assertLess(abs(gap), 0.0003, (b.id, route["role"], foot))
            art = faces(b, False)
            for step in b.entry()["stairs"]:
                centre = np.asarray(step["centreline"])
                sub = box(art, centre.min(0) - 0.22, centre.max(0) + 0.22)
                for foot in centre[1:-1]:
                    self.assertLess(abs(vertical(sub, foot, 0.141)), 0.014, (b.id, foot))

    def test_open_grating_over_a_single_collision_surface(self):
        for b in sc.COURTS:
            t = box(faces(b, False), [-0.601, -1.321, b.bridge - 0.461], [0.601, 1.321, b.bridge + 0.031])
            # The crossing lets light through without losing the walk surface.
            samples = [
                (x, y, b.bridge - 0.181)
                for x in np.linspace(-0.59, 0.59, 17)
                for y in np.linspace(-1.29, 1.29, 21)
            ]
            open_count = sum(vertical(t, np.asarray(q), 0.225) is None for q in samples)
            self.assertTrue(0.15 * len(samples) < open_count < 0.81 * len(samples), (b.id, open_count))

    def test_emitter_beams_and_source_surfaces(self):
        for b in sc.COURTS:
            t = faces(b, False)
            live = []
            for name, ids, pos, _ in sections(glb(b, False)):
                if name.startswith("MI_Emissive_"):
                    u = pos[:, [0, 2, 1]].copy()
                    u[:, 1] *= -1.0
                    live.append(u[ids])
            e = np.concatenate(live)
            for f in self.records[b.id]["lights"]:
                p, v, u = (np.asarray(f[k]) for k in ("point", "aim", "axis"))
                with self.subTest(court=b.id, lamp=f["id"]):
                    self.assertTrue(len(rays(e, p, p - 0.093 * v)))
                    near = box(t, p - 1.88, p + 1.88)
                    for s in (-0.37, 0.0, 0.37):
                        start = p + f["width_m"] * s * u
                        self.assertFalse(len(rays(near, start, start + 0.86 * v)))

    def test_uv_coverage_and_rounding(self):
        for b in sc.COURTS:
            counts = sum(measure(glb(b, False)).values(), Counter())
            self.assertEqual(counts["triangles"], self.records[b.id]["triangles"])
            for key in (
                "missing_uv",
                "flat_uv",
                "flat_xyz",
                "nanite_flat",
                "nanite_reversed",
                "half_flat",
                "half_reversed",
            ):
                self.assertEqual(counts[key], 0, (b.id, key))


if __name__ == "__main__":
    unittest.main()
