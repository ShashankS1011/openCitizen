"""Geometry controls for stair repairs and split street surfaces."""
from __future__ import annotations

from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings, crossings_kerbs
from Tools.sites.city_gen_v2.quarters.aprons import Flight
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


class ContactGeometry(unittest.TestCase):
    def test_full_transfer_core_precedes_undersized_collision_proxy(self):
        from pathlib import Path
        from Tools.sites.city_gen_v2.districts._walk_scene import District
        key = "sub_vertical_transfer_core_12m"
        path, proxy = Path(key+".glb"), Path(key+"_c.glb")
        assets = SimpleNamespace(files={key: path, key+"_c": proxy})
        district = SimpleNamespace(assets=assets, legacy={key: {}})
        self.assertEqual(District._resolve(district, key), (path, "legacy_complex"))
        del assets.files[key]
        with self.assertRaises(FileNotFoundError):
            District._resolve(district, key)

    def test_repeated_pavement_fits_preserve_trailing_station_instances(self):
        from Tools.sites.city_gen_v2.districts.publish import _with_curbs
        doc = dict(assemblies=[dict(block=641, placements=["ticket"])],
                   placements=["ticket", "hall", "stairs"], parts=[])
        job = dict(bid=641, placements=["ticket", "awning"])
        update = dict(jobs=[job], parts=[])
        _with_curbs(doc, update)
        job["placements"].extend(["waiting room", "ramp"])
        _with_curbs(doc, update)
        self.assertEqual(doc["placements"], [*job["placements"], "hall", "stairs"])

    def test_landing_and_unextended_toe_have_real_interior_support(self):
        row = dict(pavement=[0., 0., 0.], terrace=[2.348, 0., .891], width_m=2.25)
        flight = Flight.fit(row, .68)
        collider = scene(flight.collision())
        self.assertEqual(flight.walk, flight.section)
        for x, z in flight.walk[:2]:
            for delta in (-.009, 0., .009):
                point = np.array([x+delta, 0., z+.42])
                distance, face = collider.ray(point, (0, 0, -1), 1.03)
                self.assertLess(abs(distance-.42), .012)
                shape = s.Polygon(collider.tri[face, :, :2])
                self.assertTrue(shape.contains(s.Point(*point[:2])))
                self.assertGreater(shape.boundary.distance(s.Point(*point[:2])), .004)

    def test_preserve_partial_first_step_and_existing_landing(self):
        row = dict(pavement=[0., 0., 0.], terrace=[4., 0., 1.72], width_m=2.25)
        for spec in (dict(landing=.68, entry_shift=.53), (.68, .32, .04)):
            flight = Flight.fit(row, spec)
            self.assertEqual(flight.bearing[0], flight.section[0])
            self.assertEqual(flight.bearing[-1], flight.section[-1])
            self.assertEqual(flight.bearing[0][0], flight.contact()[:, :, 0].min())

    def test_extended_transit_roof_is_counted_only_on_the_active_level(self):
        key = "sub_entrance_portal_12m"
        surfaces = {
            "proxy": quad((-6., -3., 1.), (6., -3., 1.), (6., 3., 1.), (-6., 3., 1.)),
            "visual": quad((-6.2, -3.2, 3.), (6.2, -3.2, 3.), (6.2, 3.2, 3.), (-6.2, 3.2, 3.)),
        }
        assets = SimpleNamespace(files={key: "visual"}, proxy=lambda k: np.asarray(surfaces[k]))
        district = SimpleNamespace(rows=[(key, [0, 0, 11., 5., 0., 90.])],
                                   tree=s.STRtree([s.box(8., -1., 14., 11.)]),
                                   bottom=[0.], top=[3.], calibrated={}, assets=assets, files={key: "proxy"})
        street = s.LineString([(6., 11., 0.), (16., 11., 0.)])
        overhead = s.LineString([(6., 11., 5.), (16., 11., 5.)])
        cache = {}
        shape, = crossings._fixtures(district, street, cache)
        np.testing.assert_allclose(shape.bounds, (7.8, -1.2, 14.2, 11.2))
        self.assertEqual(list(crossings._fixtures(district, overhead, cache)), [])

    def test_road_crown_cover_rejects_unsupported_or_unpaired_arms(self):
        a, b = (-10., 0., 0.), (10., 0., 0.)
        arm = HalfRoad(a, b, 6., 3., ((-10., 6., 0.), None), ((10., 6., 0.), None))
        other = HalfRoad(b, a, 6., 3., ((10., -6., 0.), None), ((-10., -6., 0.), None))
        plan = SimpleNamespace(strips=[(arm, [.5]), (other, [.5])])
        points = np.array([[.015, y, .006] for y in (-1., 0., 1.)])
        walk = Walk(0, 18, points, None)
        entry = dict(a=9, b=14, walk=0, centre=[0., 0., 0.])
        parsed = {9: (None, [walk])}
        joint, = crossings_kerbs._joints(plan, [entry, entry], parsed)
        _, _, surface = joint
        self.assertGreater(s.Polygon(surface[:3, :2]).boundary.distance(s.Point(.015, 0.)), .02)
        district = SimpleNamespace(scene=lambda _: scene(floor(-2., 2.)))
        self.assertTrue(crossings_kerbs._supported(district, walk, surface))
        district.scene = lambda _: scene(floor(-2., -.3)+floor(.3, 2.))
        self.assertFalse(crossings_kerbs._supported(district, walk, surface))
        plan.strips.pop()
        self.assertEqual(list(crossings_kerbs._joints(plan, [entry], parsed)), [])


if __name__ == "__main__":
    unittest.main()
