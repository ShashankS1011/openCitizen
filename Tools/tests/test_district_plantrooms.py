"""Installed casting seats, retained openings and complete contact in both GLBs."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, plantrooms as gallery
from Tools.sites.city_gen_v2.districts.lookouts import layout as manifest
from Tools.sites.city_gen_v2.districts.plantrooms import bearings, layout, models
from Tools.sites.city_gen_v2.districts.refinery import core
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.tests.source_models import needs_models


class PlantroomTest(unittest.TestCase):
    def test_backing_and_projection_depth_are_both_mandatory(self):
        # A high pressure main passes *in front* of the shutter but through
        # a deeper rain hood. Its bounding box alone is ambiguous.
        wall = s.box(-10.0, 0.0, 10.0, 15.0)
        plane = layout.faces.Plane((0.0, -0.99679486355, 0.08), 14.0)
        pipe = np.array([[[-4.0, 1.0, 0.75], [3.0, 1.0, 0.68], [2.0, 2.0, 0.79]]])
        panel = bearings.Bearing(0, plane, wall, pipe)
        self.assertFalse(panel.clear("feed", 0.0, 0.72))
        self.assertTrue(panel.clear("dampers", 0.0, 0.72))
        hole = wall.difference(s.box(-0.32, 1.0, 0.27, 1.1))
        self.assertFalse(replace(panel, support=hole).clear("dampers", 0.0, 0.72))
        self.assertFalse(panel.clear("dampers", 9.0, 0.72))
        shell = casings.Shell(4, gallery.CRACKER, (1.0, 2.0, 0.0, 17.0))
        bay = layout.Panel(plane, 0.0, 0.72, 5.4, 2.28, "feed", 3)
        slot = layout.Fitting.at(shell, 1, 0, bay)
        self.assertTrue(slot.intersects(pipe @ slot.axes + slot.origin))
        self.assertFalse(slot.intersects((pipe + [0.0, 0.0, 2.0]) @ slot.axes + slot.origin))
        # Preserve even a crossing on the other side of the street where
        # the customer turns into this corner.
        p = np.array([[-8.0, -0.61, 0.5], [8.0, -0.61, 0.5]]) @ slot.axes + slot.origin
        tree = s.STRtree([s.MultiPoint(slot.corners[:, :2]).convex_hull])
        lo = np.array([slot.corners[:, 2].min()])
        hi = np.array([slot.corners[:, 2].max()])
        self.assertEqual(layout.clearance.pedestrians(tree, lo, hi, [p]), {0})
        self.assertFalse(layout.clearance.pedestrians(tree, lo, hi, [p + [0.0, 0.0, 6.0]]))

    @needs_models("districts/meridian_survey")
    def test_paired_install_and_all_real_lower_hosts(self):
        high = survey.ASSETS / "districts/meridian_survey"
        with TemporaryDirectory() as where:
            # Derive a local low slice from the same sanctioned recast as
            # production. All contacts in the basement survive this crop.
            raw = kit.studio()
            core.retain(raw, high / (gallery.CRACKER + ".glb"))
            low = kit.studio()
            for spec, t in raw.mesh.triangles().items():
                if t[:, :, 2].min() < 18.0:
                    low.mesh.faces[spec].extend(t[t[:, :, 2].min(1) < 18.0])
            kit.export(low, gallery.CRACKER, Path(where))
            assets = Sources((high, Path(where)))
            rows = [
                (k, r, f"base[{i}]") for i, (k, r) in enumerate(assets.active()) if k in gallery.HOSTS
            ]
            offers = list(layout.candidates(assets, rows))
            chosen = list(layout.choose(offers, ()))
            self.assertEqual({f.address for f in chosen}, {int(v[5:-1]) for _, _, v in rows})
            self.assertEqual({f.building.key for f in chosen}, set(gallery.HOSTS))
            self.assertTrue(
                {"drum", "branch", "jacket", "cowl", "return"} <= {f.bay.style for f in chosen}
            )
            layout.installed.independent(chosen)
            # Reject a missing proxy and transformed, reused or duplicate hosts.
            k, pose, label = rows[0]
            for corrupt in (
                [(k, [*pose, 0.0, 0.0, 0.91], label)],
                [rows[0], rows[0]],
                [(gallery.PREFIX + "trial", pose, label)],
            ):
                with self.assertRaises(ValueError):
                    list(layout.candidates(assets, corrupt))
            del assets.files[gallery.CRACKER + "_c"]
            with self.assertRaisesRegex(ValueError, "collision source"):
                list(bearings.bearings(assets, gallery.CRACKER))

    def test_sockets_do_not_allow_a_second_service_or_riser(self):
        proposals = [("double", ("a", "b")), ("small1", ("a",)), ("small2", ("b",))]
        self.assertEqual(list(layout.choose(proposals, set())), ["double"])
        self.assertEqual(list(layout.choose(proposals, {0})), ["small1", "small2"])
        self.assertEqual(list(layout.choose(proposals, {0, 2})), ["small1"])

    def test_every_exported_island_is_anchored_and_the_batch_is_reversible(self):
        records, poses = [], []
        self.assertEqual(set(models.BUILDERS), set(gallery.SIZES))
        lean = 0.082411
        slope = np.sqrt(1.0 - lean * lean)
        to_wall = np.array([[1.0, 0.0, 0.0], [0.0, lean, -slope], [0.0, slope, lean]])
        for kind, (width, height, depth) in gallery.SIZES.items():
            spec = kind, 82411
            part = models.name(spec)
            with self.subTest(kind=kind), TemporaryDirectory() as where:
                rec = kit.export(models.build(spec), part, Path(where))
                self.assertFalse(rec["lights"])
                for ext, count in ((".glb", "triangles"), ("_c.glb", "collision_triangles")):
                    faces = read_triangles((Path(where) / (part + ext)).read_bytes())
                    self.assertGreater(len(faces), 0)
                    self.assertEqual(len(faces), rec[count])
                    local = faces @ to_wall
                    self.assertTrue((local >= [-width * 0.5, 0.0, -0.016]).all())
                    self.assertTrue((local <= [width * 0.5, height, depth]).all())
                    connected = groups(faces, 0.000225)
                    for n in np.unique(connected):
                        self.assertLess(local[connected == n, :, 2].min(), -0.00055, (kind, ext, n))
                records.append(rec)
                poses.append([part, [8.0 * len(records), 0.0, 0.0, 0.0]])
        original = dict(parts=[], placements=[["ub49_span_test", [0.0, 0.0, 0.0, 0.0]]], assemblies=[])
        works = deepcopy(original)
        manifest._place(works, records, poses)
        manifest.strip(works)
        self.assertEqual(works, original)


if __name__ == "__main__":
    unittest.main()
