"""Physical and ledger checks on the Meridian terrace replacements."""

import math
import unittest
from unittest.mock import patch

import numpy as np
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_meridian_podia as receiver

from Tools.sites.city_gen_v2.districts.rowhouse import lookout, mounts, porch
from Tools.sites.city_gen_v2.districts.rowhouse.source import (
    HOST,
    JOIN,
    PREFIX,
    TOPS,
    shell,
)
from Tools.tests.source_models import needs_models


def solid(studio):
    return np.concatenate(
        [faces for (_, physical), faces in studio.mesh.triangles().items() if physical]
    )


def area(tris):
    a, b, c = np.asarray(tris, float).transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() * 0.5


def seam(tris):
    v = tris.astype("<f4").reshape(-1, 3)
    return {tuple(q) for q in v[v[:, 2] == np.float32(JOIN)]}


@needs_models("loc_kit/urban_street_kit")
class Terrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = receiver.SOURCE.parents[1] / "loc_kit" / "urban_street_kit" / (HOST + ".glb")
        cls.tops = {k: mounts.assembly(k, cls.path) for k in TOPS}

    def test_original_arcade_and_spare_top_are_complementary(self):
        studio = shell(self.path)
        low = solid(studio)
        top = solid(self.tops["kept"].model)
        source = read_triangles(self.path.read_bytes())
        self.assertAlmostEqual(float(low[:, :, 2].max()), JOIN, places=5)
        self.assertAlmostEqual(float(top[:, :, 2].min()), JOIN, places=5)
        self.assertGreater(len(seam(low)), 100)
        self.assertEqual(seam(low), seam(top))
        self.assertAlmostEqual((area(low) + area(top)) / area(source), 1.0, places=6)

        # Every original paving, lamp, canopy or shop face below the seam survives.
        def below(t):
            return {v.tobytes() for v in t[t[:, :, 2].max(1) < JOIN - 0.0001].astype("<f4")}

        unfiltered = np.concatenate(
            [np.asarray(t) for (_, physical), t in studio.mesh.faces.items() if physical]
        )
        self.assertEqual(below(unfiltered), below(source))
        # The existing exporter culls coincident and sub-millimetre bevels on
        # all meshes. No signed support can be lost at normal import scale.
        q = source.astype("<f4")
        edge = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        self.assertEqual(below(low), below(q[np.linalg.norm(edge, axis=1) > 1e-6]))

    def test_cutouts_are_real_both_in_collision_and_in_daylight(self):
        for label, (x, z) in {
            "quay": (2.3, 12.0),
            "lantern": (7.72, 29.0),
            "strand": (2.3, 12.0),
            "weir": (2.3, 12.0),
        }.items():
            with self.subTest(name=label):
                new = self.tops[label]
                old = self.tops["kept"]
                for faces, blocked in (
                    (new.t, False),
                    (solid(new.model), False),
                    (old.t, True),
                    (solid(old.model), True),
                ):
                    scene = Triangles()
                    scene.index_faces(faces)
                    distance, _ = scene.ray(np.array([x, -13, z]), (0, 1, 0), 29.0)
                    self.assertEqual(distance is not None, blocked)

    def test_structures_have_one_connected_body_and_a_shoe(self):
        self.assertEqual(set(mounts.DESIGNS), set(TOPS) - {"kept"})
        for label in mounts.DESIGNS:
            with self.subTest(name=label):
                part = self.tops[label]
                self.assertGreater(len(part.bays), 80)
                self.assertLessEqual(len(part.t), 42_000)
                self.assertEqual(len(set(groups(part.t))), 1)
                structural = solid(part.model)
                self.assertGreater(len(structural), 800)
                bottom = porch.BOTTOM if label == "lantern" else JOIN - 0.051
                self.assertAlmostEqual(float(structural[:, :, 2].min()), bottom, places=5)
                self.assertTrue(np.any(abs(structural[:, :, 2] - (JOIN - 0.051)) < 0.0001))
                self.assertLessEqual(float(part.t[:, :, 2].max()), 50.21)

    def test_multiple_skyline_heights_on_a_single_street(self):
        roof = {name: part.t[:, :, 2].max() for name, part in self.tops.items()}
        self.assertGreater(roof["weir"] - roof["strand"], 7.0)
        self.assertGreater(roof["lantern"] - roof["weir"], 7.0)
        self.assertGreater(roof["kept"] - roof["quay"], 1.9)

    def test_sheltered_deck_aisles_keep_the_sweep_and_bearing(self):
        for name, half, low, high in (
            ("strand", 3.24, -8.67, 11.275),
            ("weir", 0.659, -6.43, 9.16),
        ):
            scene = Triangles()
            scene.index_faces(solid(self.tops[name].model))
            legs = np.array(
                [[[x, low, 7.16], [x, high, 7.16]] for x in np.linspace(-half, half, 7)]
            )
            for x, y in legs:
                gap = contact(scene, np.linspace(x, y, 732))
                self.assertTrue(np.isfinite(gap).all())
                self.assertLessEqual(np.max(np.abs(gap)), 0.05)
            self.assertFalse(
                list(body_hits(scene, legs + [0.0, 0.0, 0.065], 0.52, 2.18, tolerance=0))
            )

    def test_glassworks_stair_bearing_grade_and_clearance(self):
        scene = Triangles()
        scene.index_faces(
            np.concatenate([solid(shell(self.path)), solid(self.tops["lantern"].model)])
        )
        pts = np.array(list(lookout.route()))
        self.assertTrue(lookout._clear(scene, pts))
        delta = np.diff(pts, axis=0)
        length = np.linalg.norm(delta[:, :2], axis=1)
        self.assertGreater(np.linalg.norm(delta, axis=1).sum(), 91.0)
        grade = np.abs(delta[:, 2]) / length
        self.assertLessEqual(max(grade), 0.58)
        lift = 0.34 * (np.sqrt(1 + grade * grade) - 1)
        at = pts.copy()
        at[:, 2] += 0.06 + np.maximum(np.r_[lift, 0.0], np.r_[0.0, lift])
        gaps = np.concatenate(
            [
                contact(scene, np.linspace(a, b, math.ceil(interval / 0.028) + 1))
                for a, b, interval in zip(pts, pts[1:], length)
            ]
        )
        self.assertGreater(len(gaps), 3000)
        self.assertTrue(np.isfinite(gaps).all())
        self.assertGreaterEqual(gaps.min(), -0.13)
        self.assertLessEqual(gaps.max(), 0.05)
        spans = np.stack((at[:-1], at[1:]), axis=1)
        self.assertFalse(list(body_hits(scene, spans, 0.34, 1.76, tolerance=0)))


class Ledger(unittest.TestCase):
    def test_check_supplement_retirements_and_duplicates(self):
        key = PREFIX + "quay"
        path = kit.FOLDER + "/SM_" + key
        seed = [0, 0, 2.0, 1.0, 0.5, 0.0]
        extra = [0, 0, 1.0, 3.0, 0.5, 135.0]
        rows = [(HOST, seed), (HOST, [0, 0, 0.0, 0.0, 0.0, 90.0])]
        plan = dict(
            block_part_ids=[HOST, key],
            blocks=[None, path + ".SM_" + key],
            instances=[extra, [1, 0, *seed[2:]], [1, 0, *extra[2:]]],
            required=[path, path + "_c"],
            renewal=dict(rows=[[1]]),
        )
        with (
            patch.object(mounts.survey, "load", return_value={}),
            patch.object(mounts.survey, "instances", return_value=(rows, None)),
        ):
            self.assertEqual(mounts.check(plan), 2)
            poses = plan["instances"]
            for invalid in (
                poses[:2],
                poses + [poses[-1]],
                [*poses[:2], [1, 0, *extra[2:-1], 134.0]],
            ):
                with self.assertRaises(ValueError):
                    mounts.check(dict(plan, instances=invalid))
            with self.assertRaises(ValueError):
                mounts.check(dict(plan, required=[path]))

    def test_nearby_buildings_choose_different_designs(self):
        site = (1.5, 2.0, 0, 90.0)
        first = mounts.choose(100, 32, "maritime_harbor", site, [])
        nearby = [(32, site, first)]
        second = mounts.choose(101, 32, "maritime_harbor", (50.0, 2.0, 0.0, 90.0), nearby)
        self.assertNotEqual(first, second)
        nearby.append((32, (50.0, 2.0, 0.0, 90.0), second))
        for i in (2, 3):
            # A tight four-way junction has one unambiguous use of each body.
            pose = (i * 14.0, 31.0, 0.0, 90.0)
            design = mounts.choose(100 + i, 32, "maritime_harbor", pose, nearby)
            nearby.append((32, pose, design))
        self.assertEqual(set(mounts.DESIGNS), {name for _, _, name in nearby})


if __name__ == "__main__":
    unittest.main()
