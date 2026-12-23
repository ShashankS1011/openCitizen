"""A retained arcade may follow a route registered before its construction."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Row
import unittest
from unittest.mock import Mock

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import promenade
from Tools.sites.city_gen_v2.quarters import envelopes
from Tools.sites.city_gen_v2.urban_blocks import kit


class CoveredExit(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        mesh = kit.studio()
        # A high roof covers both the door and a broad transverse wall.
        mesh.box(3., 0., 1., 1., 2., 2., mesh.steel, True)
        mesh.box(3., 0., 4., 8., 6., .2, mesh.steel, True)
        kit.export(mesh, 'arcade', Path(temp.name))
        proxy = Path(temp.name) / 'arcade_c.glb'
        axis = envelopes.Axis(1514.24, -437.24, 24.)
        box = axis.global_geometry(s.box(-1., -3., 7., 3.))
        other = axis.global_geometry(s.box(2.5, 1., 3.5, 5.))
        rows = [('arcade', [0, 0, axis.x, axis.y, 23., axis.angle])]
        # Build the real band mask, using the same rigid pose for the
        # survey and GLB. The second asset stays in the conservative mask.
        self.block = block = object.__new__(envelopes.Block)
        block.axis, block.z = axis, 23.
        block.surface, block._ground_cut = s.box(-2., -5., 10., 5.), s.Polygon()
        block.site_plot = axis.global_geometry(block.surface)
        self.assets = Row(site=Row(rows=rows), low=[23.], high=[27.1],
                          shapes=np.array([box, other]), collision={'arcade': proxy},
                          layer=Mock(return_value=[other]))
        block.atlas = Row(precise=True, assets=self.assets)
        block._window = Row(assets=np.array([0, 1]), layers=lambda *_args, **_kw: {'asset': box.union(other)})
        door = Row(building='kitchen', x=0., y=0., u=1., v=0.,
                   route=((0., 0., 0.), (1., 0., 0.), (9., 0., 0.)))
        self.site = Row(main=s.box(7.1, -4., 9.75, 4.), doors=[door])

    def test_route_passes_under_roof_and_around_both_walls(self):
        ((key, original),) = promenade.door_paths(self.site)
        ((name, route),) = promenade.public_exits(self.block, self.site)
        self.assertEqual((name, route[:3], route[-1]), (key, original[:3], original[-1]))
        self.assertGreater(s.LineString(route).distance(s.box(2.5, -1., 3.5, 5.)), .55)
        self.assertTrue(self.site.main.covers(s.Point(route[-1])))
        np.testing.assert_array_equal(self.assets.layer.call_args.args[0], [1])

    def test_missing_proxy_or_disabled_precision_keeps_original(self):
        original = tuple(promenade.door_paths(self.site))
        self.block.atlas.precise = False
        self.assertEqual(tuple(promenade.public_exits(self.block, self.site)), original)
        self.block.atlas.precise = True
        self.assets.collision.clear()
        self.assertEqual(tuple(promenade.public_exits(self.block, self.site)), original)
        self.assets.layer.assert_not_called()
