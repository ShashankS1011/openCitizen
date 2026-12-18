"""Read back the real compiled Meridian weather halls, including the glass companion."""

from __future__ import annotations

import math
import unittest
from collections import Counter
from itertools import pairwise

import numpy as np

from ..qa.mesh_uv_report import measure, sections
from ..sites.city_gen_v2.canal_bark import read
from ..sites.city_gen_v2.exchange44 import catalogue as cat
from ..sites.city_gen_v2.exchange44 import kit
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_exchange44 as installer
from ..world.orbital_decks.clearance import intersects


def glb(hall, suffix=""):
    return kit.DEST / (hall.id + suffix + ".glb")


def faces(hall, solid=False):
    parts = ["_c"] if solid else (["", "_glass"] if hall.plates else [""])
    return np.concatenate([read_triangles(glb(hall, key).read_bytes()) for key in parts])


def box(t, lo, hi):
    return t[((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)]


def stations(path):
    """The full route, including a square shoulder swing at every turn."""
    r = path["width_m"] * 0.5
    for a, b in pairwise(path["points"]):
        lo = np.minimum(a, b) - [r, r, 0.0]
        hi = np.maximum(a, b) + [r, r, path["height_m"]]
        yield lo, hi


def contact(t, a, b):
    first = np.array(a)
    vector = np.subtract(b, a)
    hits = rays(t, first, first + vector)
    if not len(hits):
        raise AssertionError(f"Missing surface between {a} and {b}")
    return first + hits.min() * vector


class TestExchange44(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = installer.validate(kit.DEST, placement=cat.inventory())

    def test_independent_entrances(self):
        for hall in cat.HALLS:
            entries = cat.thresholds(hall.id)
            self.assertEqual(len(entries), 6)
            self.assertEqual(sum(q.width == cat.AVENUE for q in entries), 4)
            self.assertEqual({q.role for q in entries if q.width < cat.AVENUE},
                             {"foil", "tidebow"} if hall.aviary else {"orchard", "brine"})
            for q in entries:
                self.assertTrue(q.dx * q.x == hall.a or q.dy * q.y == hall.b)
                lo, hi = np.split(np.asarray(q.apron(2.18, 0.11)), 2)
                self.assertAlmostEqual(float(np.prod(hi - lo)), 2.18 * (q.width + 0.22))
                np.testing.assert_allclose((lo + hi) * 0.5, q.outside(1.09))
                self.assertTrue(any(a >= b or c <= -b for a, b, c in zip(lo, (hall.a, hall.b), hi)))
                with self.assertRaises(ValueError):
                    q.apron(margin=-0.1)
        with self.assertRaises(KeyError):
            cat.thresholds("ex44_aviary_glass")

    def test_build_contract(self):
        self.assertEqual(kit.DEST, installer.KIT)
        self.assertEqual({part["id"] for part in self.parts}, set(installer.SHELLS) | {installer.PANE})
        survey = cat.inventory()
        survey["parts"][0]["lights"][1]["point"][2] += 0.1
        with self.assertRaisesRegex(ValueError, "lights"):
            installer.layout(self.parts, survey)
        for part in self.parts:
            self.assertLessEqual(len(part["materials"]), 24)
            self.assertEqual(part["glass"], part["id"] == installer.PANE)
            self.assertLess(part["triangles"], (8000 if part["glass"] else 280000))
            self.assertLess(part["collision_triangles"], 12500)
            for suffix in ("",) if part["glass"] else ("", "_c"):
                t = read_triangles((kit.DEST / (part["id"] + suffix + ".glb")).read_bytes())
                lo, hi = t.min((0, 1)), t.max((0, 1))
                np.testing.assert_allclose(lo, part["bounds_min"], rtol=0.0, atol=6.0e-6)
                np.testing.assert_allclose(hi, part["bounds_max"], rtol=0.0, atol=6.0e-6)
                self.assertTrue(np.isfinite(t).all())
                if part["glass"]:
                    self.assertTrue((lo >= (-16.0, -9.0, 0.0)).all() and (hi <= (16.0, 9.0, 11.5)).all())

    def test_enter_every_room_from_the_street(self):
        for hall in cat.HALLS:
            p = hall.entry()
            paths = {r["role"]: r for r in p["routes"]}
            for i, r in enumerate(p["routes"]):
                self.assertGreaterEqual(r["width_m"], 3.6 if i < 2 else 1.52)
                self.assertGreaterEqual(r["height_m"], 3.55 if i < 2 else 2.68)
                self.assertTrue(all(pt[2] == 0.04 for pt in r["points"]))
                self.assertTrue(all((a[0] == b[0]) != (a[1] == b[1]) for a, b in pairwise(r["points"])))
                if i >= 2:
                    self.assertEqual(r["points"][0][1], 0.0)
                    end = r["points"][-1]
                    self.assertTrue(end[1] == 0.0 or abs(end[1]) == hall.b or abs(end[0]) == hall.a)
            self.assertEqual(
                {tuple(e["facing"]) for e in p["exits"]}, {(-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0)}
            )
            for door in p["doors"] + p["exits"]:
                path = paths[door["role"]]
                self.assertIn(door["point"], path["points"])
                self.assertEqual(door["width_m"], path["width_m"])
            # Include true pane/detail triangles and the complete physical mesh.
            for solid in (True, False):
                t = faces(hall, solid)
                below = t[t[:, :, 2].min(1) < 3.6]
                low, high = below.min(1), below.max(1)
                for path in p["routes"]:
                    for a, b in stations(path):
                        a[2] += 0.0002 if solid else 0.012
                        close = below[((high >= a) & (low <= b)).all(1)]
                        self.assertFalse(intersects(close, a, b), (hall.id, solid, path["role"], a, b))

    def test_foot_contact_and_shelter(self):
        for hall in cat.HALLS:
            for solid in (True, False):
                t = faces(hall, solid)
                floor = box(t, [-hall.a, -hall.b, 0.0], [hall.a, hall.b, 0.112])
                for r in hall.entry()["routes"]:
                    half = r["width_m"] * 0.5 - 0.109
                    for a, b in pairwise(r["points"]):
                        d = np.subtract(b, a)
                        side = np.zeros(3)
                        side[int(np.argmin(abs(d[:2])))] = half
                        nearby = box(floor, np.minimum(a, b) - side - 0.098, np.maximum(a, b) + side + 0.098)
                        for u in np.linspace(0.0, 1.0, math.ceil(np.linalg.norm(d) / 0.143) + 1):
                            for s in (-1.0, 0.0, 1.0):
                                p = a + u * d + s * side
                                top = contact(nearby, p + [0.0, 0.0, 0.064], p - [0.0, 0.0, 0.054])
                                self.assertLess(abs(top[2] - 0.04), 0.0002 if solid else 0.0192, (hall.id, p))
                # Sky visible between the market halls is intentional. Every work
                # area and its connecting passage are under a physical cover.
                roof = t[t[:, :, 2].min(1) > 3.0]
                for room in hall.rooms:
                    x0, x1 = sorted((room.start * room.sx, room.end * room.sx))
                    yc = room.lane * room.sy
                    nearby = box(roof, [x0, yc - 1.0, 3.0], [x1, yc + 1.0, hall.height])
                    for x in np.linspace(x0, x1, 9):
                        for y in np.linspace(yc - 1.0, yc + 1.0, 7):
                            contact(nearby, (x, y, 3.0), (x, y, hall.height + 1.0))

    def test_aviary_screen_contact_from_the_outer_pavement(self):
        hall = next(h for h in cat.HALLS if h.aviary)
        art = faces(hall)
        collision = faces(hall, True)
        # Louvered trellis, pressure wall and the three specimen cases.
        for x, y, outward in (
            (-5.944, -8.337, -1.0),
            (5.815, 7.859, 1.0),
            (-10.467, -6.853, -1.0),
            (-10.818, 2.914, 1.0),
            (3.056, 5.231, 1.0),
        ):
            a = (x, y + outward * 0.876, 1.34)
            b = (x, y - outward * 0.178, 1.34)
            visible = contact(art, a, b)
            physical = contact(collision, a, b)
            self.assertLess(np.linalg.norm(visible - physical), 0.084, (x, y))

    def test_light_origins_and_open_throw(self):
        for hall in cat.HALLS:
            t = faces(hall)
            lamps = []
            for mat, idx, pos, _ in sections(glb(hall)):
                if mat.startswith("MI_Emissive_"):
                    lamps.append((pos[:, [0, 2, 1]] * (1.0, -1.0, 1.0))[idx])
            emit = np.concatenate(lamps)
            for lamp in hall.entry()["lights"]:
                p, v, u = [np.array(lamp[key]) for key in ("point", "aim", "axis")]
                near = box(t, p - 4.4, p + 1.9)
                for x in (-0.4, 0.0, 0.4):
                    for y in (-0.375, 0.0, 0.375):
                        origin = p + u * x * lamp["width_m"] + np.cross(v, u) * y * lamp["height_m"]
                        for region in (emit, near):
                            target = contact(region, origin, origin - 0.06 * v)
                            self.assertAlmostEqual(np.linalg.norm(origin - target), 0.036, delta=0.0001)
                        self.assertFalse(len(rays(near, origin, origin + 3.2 * v)), (hall.id, lamp["id"]))

    def test_precision_and_normals_on_curved_fittings(self):
        scale = 100.0 * (1 << installer.PRECISION)
        for part in self.parts:
            path = kit.DEST / (part["id"] + ".glb")
            report = sum(measure(path).values(), Counter())
            self.assertEqual(report["triangles"], part["triangles"])
            for key in (
                "missing_uv",
                "flat_xyz",
                "flat_uv",
                "half_flat",
                "half_reversed",
                "nanite_flat",
                "nanite_reversed",
            ):
                self.assertEqual(0, report[key], (part["id"], key))
            for material, attrs, indices in read(path):
                tri = indices.reshape(-1, 3)
                pts = attrs["POSITION"][tri]
                if not part["glass"]:
                    pts = np.rint(scale * pts) / scale
                normals = attrs["NORMAL"][tri]
                axis = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
                self.assertGreater(float((axis[:, None, :] * normals).sum(2).min()), 0.0, material["name"])
                np.testing.assert_allclose(np.linalg.norm(normals, axis=2), 1.0, atol=1.0e-5)

    def test_botanical_charts(self):
        hall = next(h for h in cat.HALLS if h.aviary)
        for mat, ids, _, uv in sections(glb(hall)):
            if mat == "MI_MeridianLeaf":
                charts = uv.astype("f2").astype(float)
                tile = np.floor(charts)
                self.assertGreater(np.minimum(charts - tile, 1.0 - charts + tile).min(), 0.07)
                self.assertTrue((tile[ids] == tile[ids[:, :1]]).all())
                self.assertEqual(
                    {tuple(x) for x in np.unique(tile, axis=0)}, {(i, j) for i in range(16) for j in range(4)}
                )
            elif mat == "MI_MeridianBark":
                # The bark runs along the branches, with a periodic wrap
                # around the real circumference rather than a box projection.
                self.assertGreater(np.ptp(uv[:, 1]), 8.0)
                self.assertGreater(np.ptp(uv[:, 0]), 1.0)
                self.assertLess(np.ptp(uv[ids, 0], axis=1).max(), 0.52)


if __name__ == "__main__":
    unittest.main()
