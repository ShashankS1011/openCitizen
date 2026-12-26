"""Physical and placement contracts for the East Foundry pressure towers."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts.refinery import (
    HOST,
    PREFIX,
    core,
    fit,
    machinery,
    sequence,
)
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit


def station(i, parcel, x, y=0.0):
    return i, parcel, (float(x), float(y), -1.0, 17.0)


class Pairing(unittest.TestCase):
    def test_keep_repeats_apart_even_with_uneven_sites(self):
        stations = [
            station(i, 10 if i < 3 else 11, x)
            for i, x in enumerate((6, 16, 25, 27, 37, 46))
        ]
        heights = dict(high=200.0, low=110.0, mid=150.0)
        result = sequence.schedule(stations, heights)
        self.assertEqual(
            result,
            sequence.schedule(
                reversed(stations), dict(reversed(list(heights.items())))
            ),
        )
        self.assertCountEqual(result, range(6))
        self.assertEqual(set(result.values()), set(heights))
        for k in range(3):
            self.assertEqual(result[k], result[k + 3])
        self.assertEqual(sequence.schedule([], heights), {})
        self.assertEqual(len(set(sequence.schedule(stations[:2], heights).values())), 2)
        self.assertEqual(
            len(sequence.schedule(stations + [station(7, 51, 78)], heights)), 7
        )
        with self.assertRaisesRegex(ValueError, "Duplicate address"):
            sequence.schedule([stations[0], stations[0]], heights)
        with self.assertRaises(ValueError):
            sequence.schedule(stations, {})

    def test_neighbouring_units_split_the_silhouette(self):
        sites = [station(0, 1, 0), station(1, 1, 1), station(2, 1, 300)]
        chosen = sequence.schedule(sites, dict(high=200.0, low=110.0, mid=155.0))
        self.assertEqual({chosen[0], chosen[1]}, {"high", "low"})


class Assemblies(unittest.TestCase):
    def test_every_profile_seats_on_the_retained_platform(self):
        masks = []
        for name in fit.DESIGNS:
            with self.subTest(name=name):
                part = fit.form(name)
                self.assertEqual(part.name, PREFIX + name)
                t = part.body.mesh.triangles()
                collision = np.concatenate(
                    [arr for (slot, solid), arr in t.items() if solid]
                )
                for faces in (part.t, collision):
                    xyz = faces.reshape(-1, 3)
                    self.assertLess(xyz[:, 2].min(), machinery.SEAT)
                    self.assertGreater(xyz[:, 2].min(), machinery.SEAT - 0.05)
                    self.assertLessEqual(
                        np.linalg.norm(xyz[:, :2], axis=1).max(), 17.68
                    )
                    self.assertEqual(len(np.unique(groups(faces))), 1)
                masks.append(float(part.t[:, :, 2].max()))
        self.assertEqual(len(masks), 6)
        self.assertGreater(np.diff(sorted(masks)).min(), 5)
        self.assertGreater(max(masks) - min(masks), 85)

    def test_different_source_cannot_be_cut(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / (HOST + ".glb")
            path.write_bytes(b"glTF")
            with self.assertRaises(ValueError):
                core.retain(kit.studio(), path)

    def test_every_base_requires_one_correctly_placed_upper_structure(self):
        site = station(64, 906, 731, 115)
        name = PREFIX + "hearth"
        mesh = kit.FOLDER + "/SM_" + name
        pose = [0, 0, *site[2]]
        plan = dict(
            tower_refits={"parts": [HOST]},
            block_part_ids=[name],
            blocks=[mesh + ".SM_" + name],
            required=[mesh, mesh + "_c"],
            instances=[pose],
        )
        with patch.object(fit, "addresses", return_value=(site,)):
            self.assertEqual(fit.check(plan), 1)
            for field, change in [
                ("instances", []),
                ("instances", [pose, pose]),
                ("required", [mesh]),
                ("block_part_ids", [PREFIX + "gone"]),
                ("blocks", [mesh + ".SM_other"]),
            ]:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    fit.check(dict(plan, **{field: change}))
            for index in range(2, 6):
                moved = deepcopy(plan)
                moved["instances"][0][index] += 0.0001
                with self.assertRaises(ValueError):
                    fit.check(moved)
        self.assertEqual(fit.check({}), 0)
