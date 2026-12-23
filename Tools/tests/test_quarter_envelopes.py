"""Height clipping, support, physical access and inherited movement contracts."""

from __future__ import annotations

from pathlib import Path
from collections import Counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from ..sites.city_gen_v2.quarters import envelopes as e, reserve
from ..sites.city_gen_v2.quarters._envelope_geometry import Assets, Profile, band_tops, stair_clear
from ..sites.city_gen_v2.quarters._envelope_rules import Approaches, Zones, mouths
from ..sites.city_gen_v2.quarters.renewal_space import Corridors
from ..sites.city_gen_v2.quarters import aprons


def panel(x0, x1, y0, y1, z):
    return [[[x0, y0, z], [x1, y0, z], [x1, y1, z]], [[x0, y0, z], [x1, y1, z], [x0, y1, z]]]


def atlas(*, steps=True, faces=(), static=(), routes=(), regraded=None, cut=False):
    # Identity frame for metric assertions but deliberately offset absolute Z.
    shape = s.box(0, 0, 20, 12)
    block = dict(
        block_id=74,
        z=31.0,
        poly=list(shape.exterior.coords)[:-1],
        district="harbour",
        tris=[[0, 1, 2], [0, 2, 3]],
    )
    if cut:
        block["cut_surface"] = panel(0, 9, 0, 12, 31.0) + panel(10, 20, 0, 12, 31.0)
    rows = (
        [dict(block_id=74, terrace=[0.42, 6, 31.0], pavement=[-3.58, 6, 29.3], width_m=2.25)] if steps else []
    )
    # Measured continuous support below the external stair test.
    ramp = panel(-3.58, 0.42, 4.8, 7.2, 29.3)
    for tri in ramp:
        for p in tri:
            if p[0] > 0.4:
                p[2] = 31.0
    faces = [*faces, *ramp, *panel(-4.0, -3.58, 4.8, 7.2, 29.3), *panel(0.42, 1.0, 4.8, 7.2, 31.0)]
    site = SimpleNamespace(
        blocks=[block],
        by_id={74: 0},
        poly=[shape],
        primary=reserve.Layer([]),
        rows=[],
        shells=[],
        lo=np.empty(0),
        hi=np.empty(0),
        assets=reserve.Layer([]),
        world=dict(chunks=[dict(terrace_access=rows)]),
        overhead=SimpleNamespace(grouped=np.empty(0, dtype=bool)),
    )
    a = e.Atlas.__new__(e.Atlas)
    a.site = site
    a.precise = False
    a.assets = Assets(site, {})
    a.chunks = SimpleNamespace(faces=lambda _: np.asarray(faces, dtype=float).reshape(-1, 3, 3))
    a.stairs = mouths(site, regraded or {})
    a.static = Zones(static)
    a.routes = Corridors(routes)
    a.committed = ()
    a._committed = Zones([])
    a.approaches = Approaches(a.stairs, a.assets, a.static)
    a.blocked = a.approaches.blocked
    return a


class EnvelopeTests(unittest.TestCase):
    def test_grade_coordinates_and_committed_tiers(self):
        a = atlas()
        b = a.block(74, e.Axis(10.0, 6.0, 26.0))
        slab = s.box(-2.0, -1.0, 2.0, 1.0)
        deck = b.volume(slab, 6.0, 7.0, "gallery")
        self.assertEqual((deck.low, deck.high), (37.0, 38.0))
        b2 = a.with_committed([deck]).block(74, b.axis)
        for lo, hi in ((0, 5.99), (7.01, 90)):
            self.assertTrue(b2.free(lo, hi).covers(slab))
        for lo, hi in ((6, 7), (7, 8), (-1, 6)):
            self.assertTrue(b2.free(lo, hi).disjoint(slab))
        self.assertTrue(b.free(5, 8).covers(slab))
        self.assertIn("committed/gallery", b2.masks(6, 6))
        self.assertAlmostEqual(b2.atlas.conflicts(deck)["committed/gallery"].area, slab.area)
        self.assertAlmostEqual(b2.global_geometry(b2.plot).symmetric_difference(b.site_plot).area, 0.0)
        self.assertEqual(a.committed, ())

    def test_support_clipping_and_anisotropic_setbacks(self):
        b = atlas(cut=True).block(74, e.SITE)
        self.assertAlmostEqual(b.surface.area, 228.0)
        for low, high in ((0.0, 4.0), (21.0, 25.0)):
            self.assertAlmostEqual(b.masks(low, high)["unsupported"].area, 12.0)
            area = b.free(low, high, inset=0, clear=0)
            self.assertAlmostEqual(area.area, 228.0)
            self.assertTrue(area.disjoint(s.Point(9.5, 5)))
        edge = next(e for e in b.edges if e.u > 0.9)
        setback = b.free(0, 5, inset=0.25, setbacks={edge.index: 2})
        self.assertGreaterEqual(setback.bounds[0], 2.0)
        self.assertTrue(setback.covers(s.Point(2.10, 5.0)))
        self.assertTrue(setback.covers(s.Point(19.7, 5.0)))
        self.assertTrue(setback.disjoint(s.Point(8.85, 5.0)))

    def test_limited_rail_height_and_tower(self):
        guide = [[-5.0, 3.0, 45.0], [25.0, 3.0, 45.0]]
        routes = [("rail", guide, 1.0, 3.2, 6.2, 1.0)]
        tower = s.box(15, 7, 17, 10)
        b = atlas(static=[("tower", tower, 30.0, 381.0)], routes=routes).block(74, e.SITE)
        center = s.Point(6.0, 3.0)
        self.assertTrue(b.free(0, 10.7).covers(center))
        self.assertFalse(b.free(10.8, 11).covers(center))
        self.assertFalse(b.free(19, 20.2).covers(center))
        self.assertTrue(b.free(20.3, 25).covers(center))
        self.assertTrue(b.free(349, 350).disjoint(tower))
        self.assertTrue(b.free(351, 354).covers(tower))

    def test_sloping_public_approach_survives_under_bridge(self):
        path = [[0.0, 4.0, 31.0], [20.0, 4.0, 51.0]]
        b = atlas(routes=[("door_route", path, 0.57, 0.2, 2.25, 1.225)]).block(74, e.SITE)
        masks = b.masks(8.0, 9.0)
        route = masks["door_route"]
        self.assertTrue(route.covers(s.Point(6.0, 4.0)))
        self.assertTrue(route.covers(s.Point(9.0, 5.225)))
        self.assertFalse(route.intersects(s.Point(14.0, 4.0)))
        self.assertTrue(b.free(23, 28).covers(s.Point(8.0, 4.0)))
        self.assertTrue(b.walk.covers(s.Point(8.0, 4.0)))

    def test_traffic_and_static_obstacles_on_neighbouring_site(self):
        a = atlas()
        g = e.Volume(s.box(20.05, 5, 21.0, 6), 31.0, 40.0)
        b = a.with_committed([g]).block(74, e.SITE)
        self.assertFalse(b.free(0, 2, inset=0, clear=1.6).covers(s.Point(18.8, 5.5)))
        self.assertTrue(b.free(0, 2, inset=0, clear=0.01).covers(s.Point(19.9, 5.5)))
        self.assertFalse(b.atlas.free(s.box(18, 3, 25, 8), 34, 35).covers(s.Point(20.8, 5.5)))

    def test_public_entries_and_severance(self):
        b = atlas().block(74, e.SITE)
        self.assertEqual(len(b.entries), 1)
        p = b.entries[0]
        self.assertAlmostEqual(p.u, 1.0)
        self.assertAlmostEqual(p.v, 0.0)
        self.assertAlmostEqual(p.mouth.length, 2.25)
        self.assertTrue(b.reachable().contains(s.Point(p.seed)))
        self.assertTrue(b.reachable().covers(s.Point(18.0, 6.0)))
        split = b.reachable(s.box(9.0, 0.0, 11.0, 12.0))
        self.assertTrue(split.covers(s.Point(5.0, 6.0)))
        self.assertFalse(split.covers(s.Point(18.0, 6.0)))
        self.assertTrue(b.reachable(s.box(0.6, 5.0, 0.8, 8.0)).is_empty)
        island = atlas(steps=False).block(74, e.SITE)
        self.assertFalse(island.walk.is_empty)
        self.assertTrue(island.reachable().is_empty)

    def test_external_stair_choke_and_regrading(self):
        # Coping on the outer edge of the terrace, .61 m from the nominal
        # landing on a steep rise. Regrading leaves all mesh tests enabled.
        faces = panel(-0.19, 0.19, 0.0, 12.0, 31.022)
        a = atlas(faces=faces)
        b = a.block(74, e.SITE)
        self.assertEqual(len(b.landings), 1)
        self.assertFalse(b.exterior)
        self.assertFalse(b.entries)
        revised = atlas(faces=faces, regraded={(74, 0): 0.68})
        b = revised.block(74, e.SITE)
        self.assertEqual(b.exterior, {0})
        self.assertEqual(len(b.entries[0].course), 3)
        # A different obstruction at the pavement end is still rejected.
        blocked = revised.with_committed([e.Volume(s.box(-3.3, 5.0, -2.9, 7.0), 29.7, 31.0)])
        self.assertFalse(blocked.block(74, e.SITE).entries)
        self.assertTrue(revised.block(74, e.SITE).entries)
        with self.assertRaises(ValueError):
            atlas(regraded={(74, 1): 0.66})

    def test_barrier_crossing_treads_and_header_clearance(self):
        row = dict(terrace=[0.0, 6.0, 31.0], pavement=[-4.0, 6.0, 29.3])
        self.assertTrue(stair_clear(np.array(panel(-4.0, 0.0, 2.0, 9.0, 35.0)), row))
        self.assertFalse(stair_clear(np.array(panel(-2.1, -1.9, 2.0, 9.0, 31.0)), row))
        self.assertFalse(stair_clear(np.array(panel(-4.0, -3.9, 2.0, 9.0, 30.0)), row))

    def test_paving_abuts_low_kerb_without_covering_tread_or_down_stair(self):
        rim = panel(3., 5., 2., 9., 31.22)
        side = [[[3., 2., 31.22], [3., 2., 30.6], [3., 9., 31.22]]]
        down = panel(9., 10., 2., 9., 31.)
        for tri in down:
            for p in tri:
                if p[0] == 10.:
                    p[2] -= .42
        b = atlas(faces=rim + side + down, cut=True).block(74, e.SITE)
        for paving in (b.ground, b.paving_at(.18)):
            self.assertTrue(paving.covers(s.LineString([(2., 6.), (3., 6.)])))
            self.assertEqual(paving.intersection(s.box(3., 2., 5., 9.)).area, 0.)
            self.assertTrue(paving.disjoint(s.Point(9.5, 6.)))
        self.assertFalse(b.walk.covers(s.Point(2.8, 6.)))

    def test_paving_preserves_walls_and_steep_ramp_guard(self):
        rim = panel(3., 5., 2., 9., 31.22)
        wall = [[[7., 0., 31.], [7., 12., 31.], [7., 12., 35.]]]
        ramp = panel(10., 12., 2., 9., 31.22)
        for tri in ramp:
            for p in tri:
                if p[0] == 12.:
                    p[2] += .68
        b = atlas(faces=rim + wall + ramp).block(74, e.SITE)
        for x in (7., 10.):
            self.assertTrue(b.ground.disjoint(s.Point(x - .002, 6.)))
            self.assertTrue(b.ground.covers(s.Point(x - .004, 6.)))

    def test_toe_kerb_vertical_strut_and_support_surface(self):
        cap = panel(0, 20, 0, 12, 31.0)
        kerb = panel(3.0, 4.0, 3.0, 7.0, 31.16)
        wall = [
            [[11.0, 0.0, 31.0], [11.0, 12.0, 31.0], [11.0, 12.0, 39.0]],
            [[11.0, 12.0, 39.0], [11.0, 0.0, 39.0], [11.0, 0.0, 31.0]],
        ]
        b = atlas(faces=cap + kerb + wall).block(74, e.SITE)
        self.assertTrue(b.walk.covers(s.Point(3.5, 6)))
        self.assertFalse(b.flat_walk.covers(s.Point(3.5, 6)))
        self.assertFalse(b.walk.covers(s.Point(11.3, 4)))
        self.assertFalse(b.free(0.0, 5.0).covers(s.Point(11.0, 4)))
        self.assertTrue(b.free(9.0, 10.0).covers(s.Point(11.0, 4)))
        self.assertFalse(b.reachable().covers(s.Point(16.0, 6)))
        self.assertTrue(b.free(0.0, 5.0).covers(s.Point(8.0, 4)))
        self.assertTrue(b.atlas.free(s.box(1.0, 1.0, 3.0, 3.0), 31.0, 32.0).is_empty)

    def test_true_3d_hull_contains_intermediate_eaves(self):
        # A narrow roof above a broad first-floor eave.
        pts = np.array(
            [
                [a * r, b * r, z]
                for z, r in ((0, 2), (3, 4), (12, 0.5))
                for a in (-1.0, 1.0)
                for b in (-1.0, 1.0)
            ]
        )
        profile = Profile(pts)
        self.assertTrue(profile.slice(2, 7).covers(s.Point(4, 4)))
        self.assertFalse(profile.slice(9, 12).covers(s.Point(3, 3)))
        self.assertTrue(profile.slice(3, 3).covers(s.Point(4, 4)))

    def test_single_rail_triangle_crossing_many_strata(self):
        from ..sites.city_gen_v2.quarters import existing

        t = np.array(
            [
                [[0.0, 0.0, 3.0], [1.0, 0.0, 15.0], [0.0, 1.0, 26.0]],
                [[5.0, 0.0, 3.0], [6.0, 0.0, 4.0], [5.0, 1.0, 3.0]],
            ]
        )
        meta = dict(extent=[0, 0, 3, 6, 1, 26], bands={"2": [[0, 0, 1, 1], [5, 0, 6, 1]]})
        with patch.object(existing, "meshes", return_value=[t]):
            np.testing.assert_array_equal(band_tops(Path("skin.glb"), meta), [26, 4])
        np.testing.assert_array_equal(band_tops(None, meta), [26, 26])

    def test_invalid_input_rejected(self):
        b = atlas().block(74)
        for lo, hi in ((2.0, 1.0), (0.0, float("inf")), (float("nan"), 4.0)):
            with self.assertRaises(ValueError):
                b.free(lo, hi)
        for options in (dict(inset=-1), dict(clear=-0.1), dict(setbacks={73: 0.2})):
            with self.assertRaises(ValueError):
                b.free(0, 1, **options)
        with self.assertRaises(ValueError):
            e.Volume(s.Polygon(), 31.0, 32.0)
        with self.assertRaises(TypeError):
            b.atlas.with_committed([s.box(0, 0, 1, 1)])


class StairRepairs(unittest.TestCase):
    def test_closed_sleeve_width_and_reverse_grade(self):
        for row,plan in (
            (dict(pavement=[0.,1.,29.],terrace=[4.,1.,30.72],width_m=2.25),.68),
            (dict(terrace=[0.,1.,29.],pavement=[4.,1.,30.72],width_m=3.1),.47),
            (dict(pavement=[0.,1.,29.],terrace=[4.,1.,30.72],width_m=2.25),
             dict(landing=.68,entry_shift=.53)),
            (dict(pavement=[0.,1.,29.],terrace=[4.,1.,30.72],width_m=2.25),(.68,.32,.04)),
        ):
            f=aprons.Flight.fit(row,plan)
            self.assertEqual(aprons.Flight.fit(row,f.spec),f)
            t=f.collision()
            self.assertAlmostEqual(np.ptp(t[:,:,1]),row["width_m"])
            edges=Counter((tuple(a),tuple(b)) for tri in t for a,b in zip(tri,np.roll(tri,-1,axis=0)))
            self.assertTrue(all(c==1 and edges[b,a]==1 for (a,b),c in edges.items()))
            self.assertGreater(np.einsum("ij,ij->",t[:,0],np.cross(t[:,1],t[:,2])),0.)
            self.assertTrue(all(u>x for x,u,z in f.steps()))
            self.assertAlmostEqual(f.course[0][0],-f.extension if f.uphill else f.length)
            self.assertAlmostEqual(f.course[-1][0],f.length if f.uphill else 0.)

    def test_step_missed_by_ideal_approach_plane(self):
        row=dict(pavement=[0.,0.,0.],terrace=[1.,0.,.3],width_m=2.25)
        # Each surface lies within .21 m of the ideal slope, but one real
        # discontinuity is 23 cm high. No centre may be seeded across it.
        surfaces=panel(-.2,.52,-1.,1.,.04)+panel(.52,1.2,-1.,1.,.27)
        faces=np.asarray(surfaces)
        self.assertTrue(stair_clear(faces,row))
        self.assertFalse(stair_clear(faces,row,check_steps=True))
        jump,x,gap=aprons.profile(faces,1.,.3)
        np.testing.assert_allclose([jump,x,gap],[.23,.52,0.])

    def test_original_floor_drains_and_cutback(self):
        row=dict(pavement=[0.,0.,0.],terrace=[2.911,0.,1.195],width_m=2.25)
        f=aprons.Flight.fit(row,dict(landing=.68,entry_shift=.53))
        self.assertAlmostEqual(f.cut,2.911/7.-.008)
        # Retain the old first tread rather than replacing its entry face.
        self.assertGreater(float(f.contact()[:,:,0].min()),.4)
        with self.assertRaises(ValueError):
            aprons.Flight.fit(row,dict(landing=.68,entry_shift=.62))
        with self.assertRaises(ValueError):
            aprons.Flight.fit(row,2.85)
        partial=np.asarray(panel(-.4,.7,-.8,.8,0.)+panel(.8,1.2,-.8,.8,0.))
        self.assertFalse(stair_clear(partial,dict(pavement=[0.,0.,0.],terrace=[1.,0.,0.]),check_steps=True))


if __name__ == "__main__":
    unittest.main()
