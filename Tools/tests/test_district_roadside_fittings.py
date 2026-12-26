"""Contract of the fitted, late-published level-three pedestrian fixtures."""

from __future__ import annotations

import copy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.qa.mesh_uv_report import measure, sections
from Tools.sites.city_gen_v2.districts.roadside import fittings
from Tools.sites.city_gen_v2.districts.roadside.fittings import collection, beds
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.quarters.publish import packed, read
from Tools.sites.city_gen_v2.urban_blocks import kit


def station(role, x, zone="maritime_harbor"):
    return dict(
        bid=114,
        road=7,
        half=1,
        zone=zone,
        role=role,
        pose=[x, 5.0, 8.0, 90.0],
        clear_walk_m=2.87,
        margin_m=0.2,
    )


def library(initial, roots, stairs):
    """Resolve aliases from a small fixture library using the real stock data."""

    class Kit:
        def stock(self, folder, name):
            parts = read(roots[0] / folder / name)["parts"]
            self.paths = {p["id"]: p["path"] for p in parts}
            self.paired = {p["id"] for p in parts if p["collision_triangles"]}
            for key in beds.ANGLES:
                self.paths[key] = f"/Game/Art/Modular/MeridianGalleries/SM_{key}.SM_{key}"

        def lookup(self, key):
            return self.paths[key]

        def panels(self, indices):
            return ()

    return Kit()


class StreetFixtures(unittest.TestCase):
    def test_all_twenty_four_visible_and_physical_meshes(self):
        forms = {
            collection.PREFIX + role + "_" + f: (role, f) for role in (*collection.BUILDERS, *collection.COVERED) for f in beds.PAIR
        }
        self.assertEqual(24, len(forms))
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            for p in collection.export(folder, forms):
                with self.subTest(name=p["id"]):
                    self.assertFalse(p["lights"])
                    shelter = forms[p["id"]][0] in collection.COVERED
                    self.assertLess(p["triangles"], 10000 if shelter else 9000)
                    self.assertLessEqual(p["collision_triangles"], 288 if shelter else 240)
                    spec = dict(bounds_min=[-0.7, -0.275, -0.14], bounds_max=[0.7, 0.275, 2.1])
                    if shelter:
                        spec = dict(bounds_min=[-1.54, -2.015, -0.14], bounds_max=[1.54, 0.275, 4.58])
                    for collision in (False, True):
                        faces = verify.faces(folder, p["id"], collision)
                        verify.geometry(faces, spec, p["id"], solid=collision)
                        if shelter:
                            clear = faces[faces[:, :, 2].min(axis=1) < 2.65]
                            np.testing.assert_array_less(np.abs(clear[:, :, 0]), 0.70)
                            np.testing.assert_array_less(np.abs(clear[:, :, 1]), 0.275)
                            self.assertLess(faces[:, :, 1].min(), -1.75)
                            self.assertGreater(faces[:, :, 2].max(), 3.2)
                        self.assertEqual(1, len(set(groups(faces))))
                        self.assertLess(float(faces[:, :, 2].min()), -0.131)
                    source = folder / (p["id"] + ".glb")
                    for _, indexes, positions, _ in sections(source):
                        # Nanite rounds the shared structure kit to 1/16 cm.
                        xyz = positions[indexes].astype("f4") * 100.0
                        snap = np.floor(xyz * 16.0 + 0.5)
                        original = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
                        fitted = np.cross(snap[:, 1] - snap[:, 0], snap[:, 2] - snap[:, 0])
                        self.assertTrue(((original * fitted).sum(axis=1) > 0.0).all())
                    for metrics in measure(source).values():
                        for key in ("flat_xyz", "flat_uv", "nanite_flat", "half_flat", "missing_uv"):
                            self.assertFalse(metrics[key])

    def test_foliage_uses_the_extra_clearance_without_changing_scale(self):
        row = station("planter", 2.0)
        dimensions = {k: (0.4, 0.333, -0.018, 0.641) for k in beds.ANGLES}
        dimensions["mg39_v_mat"] = (0.36, 0.313, -0.016, 0.327)
        for finish in beds.PAIR:
            pair = list(beds.pair(row, finish, dimensions))
            self.assertEqual(2, len(pair))
            for key, pose in pair:
                self.assertIn(key, beds.ANGLES)
                self.assertEqual(4, len(pose))
                self.assertAlmostEqual(2.0, pose[0])
                self.assertAlmostEqual(0.249, abs(pose[1] - 5.0))
        tight = dict(row, clear_walk_m=1.722)
        for key, pose in beds.pair(tight, "pearl", dimensions):
            self.assertEqual(key, "mg39_v_mat")
            self.assertAlmostEqual(2.0 - 0.039, pose[0])
        dimensions["mg39_v_mat"] = (0.36, 0.345, -0.016, 0.327)
        with self.assertRaisesRegex(ValueError, "Crown"):
            list(beds.pair(tight, "garden", dimensions))

    def test_neighbourhood_changes_distributions_and_guards_match(self):
        def finishes(zone, weather):
            return [
                collection.choose(dict(station("guard", i * 8.0, zone), road=i), weather) for i in range(220)
            ]

        civic = finishes("capitol_civic", (0.92, 0.08, 0.1, 0.7))
        wharf = finishes("east_foundry", (0.24, 0.87, 0.91, 1.04))
        self.assertGreater(civic.count("pearl"), 100)
        self.assertGreater(wharf.count("wharf"), 100)
        self.assertGreater(len(set(civic)), 1)
        rows = [station("guard", 4.0), station("guard", 5.5)]
        doc = {"wards": [[114, 0.46, 0.37, 0.51, 0.97]]}
        _, placements, _ = collection.compose(doc, rows, None)
        self.assertEqual(placements[0][0], placements[1][0])

    def test_signed_replay_preserves_spans_counts_and_unrelated_plants(self):
        with TemporaryDirectory() as directory:
            work = Path(directory)
            folder = work / "meridian_works"
            folder.mkdir()
            manifest = folder / kit.MANIFEST
            plant = "mg39_v_mat"
            poses = [
                ["old", [0.0, 0.0, 0.0, 0.0]],
                [plant, [1.0, 1.0, 0.0, 0.0]],
                ["ub49_span_70", [2.0, 0.0, 0.0, 0.0]],
            ]
            doc = dict(assemblies=[dict(block=114, placements=poses[:1])], placements=poses, parts=[])
            q = dict(
                works=fittings._digest(doc),
                block_part_ids=[r[0] for r in poses],
                blocks=["a", f"/Game/Art/Modular/MeridianGalleries/SM_{plant}.SM_{plant}", "b"],
                instances=[[i, 0, *p] for i, (_, p) in enumerate(poses)],
                wards=[[114, 0.4, 0.39, 0.62, 0.81]],
                package_count=3,
                required=["a", "b", "plant"],
                cuts=[1, 1, 3],
                luminaires=[],
            )
            rows = [station("beacon", 8.0), dict(station("planter", 16.0), clear_walk_m=1.746)]
            source = packed(doc)
            manifest.write_bytes(source)
            observed = []
            for _ in range(2):
                district = SimpleNamespace(
                    work=work, manifest=manifest, works=q["works"], folders=(), rows={114}
                )
                layout = copy.deepcopy(q)
                with (
                    patch.object(fittings, "select", return_value=rows),
                    patch.object(fittings, "Library", side_effect=library),
                    patch.object(fittings.survey, "load", return_value={}),
                    patch.object(beds, "measured", return_value={plant: (0.36, 0.313, -0.016, 0.327)}),
                ):
                    fittings.install(district, layout)
                current = read(manifest)
                observed.append(
                    (manifest.read_bytes(), packed(layout), (work / "roadside.json").read_bytes())
                )
                self.assertEqual([1, 1, 7], layout["cuts"])
                self.assertEqual(7, layout["package_count"])
                self.assertEqual(layout["instances"][-1], q["instances"][-1])
                self.assertTrue(all(len(r) == 6 for r in layout["instances"]))
                self.assertEqual(layout["works"], fittings._digest(current))
                altered = copy.deepcopy(current)
                altered["placements"][-2][1][0] += 1.0
                with self.assertRaisesRegex(ValueError, "Changed roadside"):
                    fittings.strip(altered)
                fittings.strip(current)
                self.assertEqual(source, packed(current))
                manifest.write_bytes(packed(current))
            self.assertEqual(observed[0], observed[1])
