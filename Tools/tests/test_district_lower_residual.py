"""Municipal returns preserve the rings, corners and collision of the old wall."""

import unittest
from types import SimpleNamespace

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.build_meridian_next_chunks import SLOTS, SLOT_IDX
from Tools.sites.city_gen_v2.chunk_mesh import ChunkMesh
from Tools.sites.city_gen_v2.districts.lower_city import cutting
from Tools.sites.city_gen_v2.districts.lower_city.facades import residual
from Tools.sites.city_gen_v2.districts.lower_city.survey import Span
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix


WALL = SLOT_IDX["mn_retaining_wall"]
HOST = "meridian_next_chunk_01"
ZONE = "hillside_oldtown"


class Municipal(unittest.TestCase):
    def setUp(self):
        self.axis = Axis(422.05, 638.7, 64.685)
        self.level = 11.0
        self.origin = (210.0, 311.0, 1.0)
        self.frame = np.array([self.axis.x, self.axis.y, 0]) - self.origin
        self.turn = matrix(self.axis.angle)
        self.span = Span(
            19,
            2,
            ZONE,
            self.axis,
            self.level,
            -18.0,
            18.0,
            4.0,
            5.0,
            3.25,
            4.0,
            ((-18.0, 4.0), (18.0, 5.0)),
            4.0,
            5.0,
            (HOST,),
        )
        street = SimpleNamespace(
            pavement=3.4,
            start=((0,),),
            end=((36,),),
            chainage=lambda p: p[0],
            outside=lambda t: (*self.axis.xy(-18.0 + 36.0 * t, 0.0), 4.0 + t),
        )
        self.net = SimpleNamespace(edges={0: street})
        self.chunk = dict(
            chunk_id=HOST,
            origin=self.origin,
            terraces=[
                dict(
                    block_id=19,
                    district=ZONE,
                    z=self.level,
                    poly=[
                        self.axis.xy(x, y)
                        for x, y in ((-18.0, 0.0), (18.0, 0.0), (18.0, 10.0), (-18.0, 10.0))
                    ],
                )
            ],
        )

    def surface(self, runs=((-18.0, 18.0),)):
        mesh = ChunkMesh(SLOTS)
        for left, right in runs:
            verts = [
                (x, 0.0, z) for x, z in ((left, 11.0), (left, 1.0), (right, 1.0), (right, 11.0))
            ]
            mesh.face(np.asarray(verts) @ self.turn + self.frame, WALL)
        return mesh

    def inspect(self, mesh, baseline):
        tris = np.concatenate(list(mesh.triangles().values()))
        self.assertEqual(residual.membrane._boundary(tris), residual.membrane._boundary(baseline))
        x, y, z = ((tris - self.frame) @ self.turn.T).transpose(2, 0, 1)
        self.assertLess(abs(y).max(), 0.015)
        self.assertLess(y.min(), -0.010)
        self.assertLess(y.max(), 0.0001)
        area = (x[:, 1] - x[:, 0]) * (z[:, 2] - z[:, 0]) - (x[:, 2] - x[:, 0]) * (z[:, 1] - z[:, 0])
        self.assertGreater(area.min(), 1.0e-6)
        return np.stack([x, z], axis=2), y

    def test_closed_rim_after_replacing_both_shoulders(self):
        cut = cutting.Slot(self.span, -2.2, 2.2, (4.36, 4.53), 8.9)
        skin = residual.Skin(self.net, [self.span], [(self.span, 6.0, 11.0)])
        visual = self.surface()
        body = self.surface()
        expected = cutting.carve(body, [cut], chunk=self.chunk)
        before = body.triangles()[WALL, True].copy()
        actual = cutting.carve(visual, [cut], chunk=self.chunk)
        result = skin.finish(visual, [cut], chunk=self.chunk)
        self.assertFalse(result.untreated)
        self.assertEqual(result.fields, 3)
        cutting.verify([cut], [expected], paired=[actual])
        np.testing.assert_array_equal(body.triangles()[WALL, True], before)
        xz, depth = self.inspect(visual, before)
        fresh = xz[depth.min(1) < -0.001]
        footprint = s.union_all(s.polygons(fresh))
        self.assertGreater(footprint.distance(cut.opening), 0.24)
        self.assertFalse(footprint.intersects(s.box(6.0, 0.0, 11.0, 12.0)))
        mesh = visual.triangles()[WALL, True].astype(float)
        project = cutting._project(mesh, self.origin, self.axis)
        self.assertTrue(cutting._closed(cutting._rims(project), cut.opening))

    def test_unregistered_wall_preserves_old_station_void(self):
        # There is no approved shop or special facade here. A tall sloping
        # sidewalk still qualifies the intact parts on both sides of the station.
        visual = self.surface(((-18.0, -5.0), (6.0, 18.0)))
        before = visual.triangles()[WALL, True].copy()
        result = residual.Skin(self.net, []).finish(visual, [], chunk=self.chunk)
        self.assertFalse(result.untreated)
        self.assertEqual(result.featured, 0)
        self.assertEqual(result.fields, 2)
        self.assertGreater(result.masked_m2, 55.0)
        xz, _ = self.inspect(visual, before)
        self.assertFalse(s.union_all(s.polygons(xz)).intersects(s.box(-4.999, 0.0, 5.999, 13.0)))

    def test_buried_edge_and_remote_pavement_do_not_pay_for_a_skin(self):
        skin = residual.Skin(self.net, [])
        self.chunk["terraces"][0]["z"] = 5.36
        self.assertEqual(list(skin.walls([], chunk=self.chunk)), [])
        self.chunk["terraces"][0]["z"] = 11.0
        self.net.edges[0].outside = lambda t: (*self.axis.xy(36.0 * t - 18.0, -1.0), 4.0)
        skin = residual.Skin(self.net, [])
        self.assertEqual(list(skin.walls([], chunk=self.chunk)), [])

    def test_marine_trim_uses_an_existing_slot(self):
        mesh = self.surface()
        stone = SLOT_IDX["mn_alley_pave"]
        mesh.face([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)], stone)
        self.chunk["terraces"][0]["district"] = "maritime_harbor"
        registered = {s for s, _ in mesh.triangles()}
        result = residual.Skin(self.net, []).finish(mesh, [], chunk=self.chunk)
        self.assertGreater(result.area, 0.0)
        self.assertEqual({s for s, _ in mesh.triangles()}, registered)
        self.assertTrue(len(mesh.faces[stone, False]) > 0)
