"""Final Lantern access is optional, physical and attached at an existing address."""

from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from Tools.sites.city_gen_v2.districts import pedestrian
from Tools.sites.city_gen_v2.districts.rowhouse import access, lookout, mounts, porch, shell
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.unreal import import_meridian_podia as receiver
from Tools.tests.source_models import needs_models


def fixture():
    data = {
        "sections": [671],
        "activity": {"version": 1, "places": []},
        "walks": [[671, 15, 25.688, 12.326, 0.22, 26.91, 12.326, 0.22]],
    }
    index = dict(
        version=1,
        paths=[0],
        gates=[0],
        galleries=[],
        splits=[],
        retained=[],
        upper=[],
        doors=[],
        market=[],
        stops=[],
    )
    data["walkways"] = dict(pedestrian.graph(data, index), approaches=[])
    return data, index


def pavement(a, b, h):
    p = np.array([[a, 10, h], [b, 10, h], [b, 15, h], [a, 15, h]])
    return p[[[0, 1, 2], [0, 2, 3]]]


def world(extra=(), occupied=False):
    path = receiver.SOURCE.parents[1] / "loc_kit" / "urban_street_kit" / (mounts.HOST + ".glb")
    entities = (shell(path), mounts.assembly("lantern", path).model)
    triangles = [t for p in entities for (_, c), t in p.mesh.triangles().items() if c]
    geo = Triangles()
    geo.index_faces(np.concatenate([*triangles, pavement(23.99, 27.612, porch.SILL), *extra]))
    occupants = SimpleNamespace(intersects=lambda p: occupied)
    return SimpleNamespace(scene=lambda paths: geo, occupants=occupants, check=lambda: None)


class Lookout(unittest.TestCase):
    def setUp(self):
        self.data, self.index = fixture()
        self.saved = deepcopy((self.data, self.index))
        self.one = (31, 671, [0, 0, 0, 0])
        self.other = (50, 694, [90, 0, 0, 0])

    def proposal(self, scene):
        with (
            patch.object(lookout, "buildings", return_value=[self.one, self.other]),
            patch.object(lookout, "Geometry", return_value=scene),
        ):
            return lookout.stage(self.data, self.index, folders=())

    @needs_models("loc_kit/urban_street_kit")
    def test_signed_stop_has_public_way_down(self):
        result = self.proposal(world())
        self.assertEqual(result["deferred"], [694])
        self.assertEqual(result["held"], [])
        (site,) = result["sites"]
        self.assertGreaterEqual(site["view"]["clear_m"], 10.0)
        self.assertGreater(site["length_m"], 93.0)
        line = self.data["walks"][site["walk"]]
        self.assertEqual(line[:2], [671, 15])
        self.assertEqual(line[-3:], self.saved[0]["walks"][0][2:5])
        self.assertEqual(line[2:5], [*list(lookout.route())[-1]])
        network = self.data["walkways"]
        self.assertEqual(network["market"], [site["destination"]])
        self.assertEqual(network["points"][0], [0, 0, 1])
        for key in ("portals", "doors", "upper", "approaches", "trips"):
            self.assertEqual(network[key], self.saved[0]["walkways"][key])

    @needs_models("loc_kit/urban_street_kit")
    def test_external_tower_adds_only_the_granted_block(self):
        self.data["sections"] = []
        with (
            patch.object(lookout, "buildings", return_value=[self.one, self.other]),
            patch.object(lookout, "Geometry", return_value=world()),
        ):
            result = lookout.stage(self.data, self.index, folders=(), external={671})
        self.assertEqual([r["bid"] for r in result["sites"]], [671])

    @needs_models("loc_kit/urban_street_kit")
    def test_held_approach_cannot_overwrite_prior_links(self):
        result = self.proposal(world(occupied=True))
        self.assertEqual(result["held"][0]["reason"], "approach")
        self.assertEqual(self.saved, (self.data, self.index))

    @needs_models("loc_kit/urban_street_kit")
    def test_blind_court_is_not_a_lookout(self):
        p = np.array([[-50, -10, 17], [75, -10, 17], [75, -10, 30], [-50, -10, 30]])
        result = self.proposal(world([p[[[0, 1, 2], [0, 2, 3]]]]))
        self.assertEqual(result["held"][0]["reason"], "outlook")
        self.assertEqual(self.saved, (self.data, self.index))

    def test_crossing_a_missing_tread_cannot_generate_a_pavement(self):
        geo = Triangles()
        geo.index_faces(np.concatenate((pavement(23, 24.717, 0.22), pavement(24.811, 27.2, 0.332))))
        path = np.array([[23.3, 12.5, 0.22], [26.6, 12.5, 0.332]])
        self.assertIsNone(access.drape(geo, path))

    def test_missing_flight_support_refuses_registration(self):
        geo = Triangles()
        geo.index_faces(pavement(-28, 28, 0.22))
        result = self.proposal(SimpleNamespace(scene=lambda paths: geo, check=lambda: None))
        self.assertEqual(result["held"][0]["reason"], "stair")
        self.assertEqual(self.saved, (self.data, self.index))
