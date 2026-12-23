"""Regression checks for walls, roof plant and sorting hall receivers."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, roofscape, fascia
from Tools.sites.city_gen_v2.districts.bridges import reservation as fit
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix


def volume(frame, lo, hi, z=0.):
    return fit.Volume(frame.box(*lo[:2],*hi[:2]),lo[2]+z,hi[2]+z,
                      np.array([frame.x,frame.y,z]),matrix(frame.angle),(np.array(lo),np.array(hi)))


class BridgeFittings(TestCase):
    def test_keep_both_sides_of_a_raised_entry(self):
        f = casings.Facet(Axis(0.,-6.,0.),16.,.2,15.,8)
        for angle in (0.,13.25,93.,-150.,181.):
            host = Axis(284.2,-113.8,angle)
            collar = volume(host,(-1.65,-8.,4.7),(1.73,-5.,9.9),13.)
            with self.subTest(angle=angle):
                walls = fit.clip_wall(f,host,13.,fit.Index([collar]))
                self.assertGreaterEqual(len(walls),2)
                a = sum(w.span*(w.high-w.low) for w in walls)
                self.assertGreater(a, f.span*(f.high-f.low)*.65)
                m = studio()
                fascia.build(m,walls,1)
                groups = m.mesh.triangles()
                self.assertTrue(any(c for _,c in groups))
                self.assertFalse(any(collar.blocks(t,(host.x,host.y,13.,angle))
                                     for t in groups.values()))

    def test_no_clipping_below_a_high_span_or_on_the_other_face(self):
        host = Axis(23.,43.,31.)
        walls = casings.Facet(Axis(0.,-4.,0.),11.,.2,8.9,1)
        spans = [volume(host,(-4.,-6.,19.),(2.,-3.,25.)),
                 volume(host,(-4.,2.,8.),(3.,6.,21.))]
        self.assertEqual(fit.clip_wall(walls,host,7.,fit.Index(spans)),(walls,))

    def test_remounting_uses_the_same_support_and_avoids_the_neighbour(self):
        pose = (32.,43.,11.,87.)
        host = casings.Shell(50,'building',pose)
        axis = Axis(*pose[:2],pose[-1])
        old = roofscape.Seat(2,Axis(0.,0.,0.),8.)
        kept = roofscape.Seat(0,Axis(-11.,0.,0.),8.)
        roof = s.box(-15.,-6.,14.,6.)
        bridge = volume(axis,(-2.,-7.,19.6),(2.,7.,25.))
        with patch.object(casings,'carrier',return_value=Path('plate')), \
             patch.object(Path,'read_bytes',return_value=b''), \
             patch.object(roofscape,'read_triangles',return_value=[]), \
             patch.object(roofscape,'landings',return_value=[(8.,roof)]):
            placed = roofscape.remount(host,(old,kept),(),fit.Index([bridge]))
        self.assertEqual(len(placed),2)
        new, retained = placed
        self.assertEqual(retained,kept)
        self.assertEqual(new.z,old.z)
        self.assertLess(new.size, old.size)
        self.assertTrue(roof.covers(new.footprint(.45)))
        self.assertFalse(kept.footprint(.6).intersects(new.footprint(.6)))
        self.assertFalse(axis.global_geometry(new.footprint(.22)).intersects(bridge.shape))

    def test_same_plan_with_a_different_attachment_keeps_a_separate_mesh(self):
        self.assertNotEqual(fit.key_for('wall',(4.,7.)),fit.key_for('wall',(4.,8.)))
        self.assertEqual(fit.key_for('wall',(4.,7.)),fit.key_for('wall',(4.,7.)))

    def test_bearing_contact_respects_its_three_dimensional_faces(self):
        tri = np.array([[[-1.,0.,2.],[1.,0.,2.],[0.,1.,2.]]])
        bearing = fit.Bearing(s.box(-1.,0.,1.,1.),2.,2.,tri)
        self.assertTrue(bearing.blocks(tri,[0.,0.,0.,0.]))
        self.assertFalse(bearing.blocks(tri,[0.,0.,.11,0.]))
        self.assertFalse(bearing.blocks(tri,[15.,8.,0.,12.]))


    def test_oblique_short_return_reaches_further_than_the_deck_envelope(self):
        """A guildhouse's venetian blades used to cut across the +40 cm body sweep."""
        from Tools.sites.city_gen_v2.districts.bridges import bridge_scan
        from Tools.sites.city_gen_v2.districts.bridges.bridge_surfaces import End, Span, SECTIONS
        from Tools.sites.city_gen_v2.districts.bridges.bridge_testing import headroom

        self.addCleanup(fit.walls.cache_clear)
        self.addCleanup(fit.receivers.cache_clear)
        key = "mkvm_open_mezzanine_catwalk_6m"
        tip = np.array([12.14513, 10.46798, 9.723])
        turn = np.degrees(np.arctan2(-.802297, -.596925))
        e = End(0, 0, 7, 11, tip, matrix(turn), 11.028, SECTIONS[key])
        span = Span(0, key, 11, 12, (e,))
        host = casings.Shell(e.host, "guildhouse", (0., 0., 0., 0.))
        facet = casings.Facet(Axis(6.7265, 9.65, 180.), 13.937, .19, 12.448, 6)
        axis = Axis(0., 0., 0.)
        box = volume(Axis(*tip[:2], turn), (-11.122, -1.36, -1.013), (.0945, 1.388, 2.05), tip[2])
        stock = fit.Index([box])
        original = fit.clip_wall(facet, axis, 0., stock)
        # Project an opaque wall. Keep the real stock support solver and guard mesh.
        wall = np.array([[-14., 9.65, 0.], [14., 9.65, 0.], [14., 9.65, 13.], [-14., 9.65, 13.]])
        trace = bridge_scan.project((wall[[[0,1,2],[2,3,0]]] - tip) @ e.turn.T, e, host.key)
        with patch.object(fit, "index", return_value=stock), \
             patch.object(fit, "Sources"), \
             patch.object(fit.bridge_refits, "positioned", return_value=([span], [])), \
             patch.object(bridge_scan, "survey_all", return_value={(0, 0): [trace]}):
            adjusted = fit.walls(host, (facet,), ("oblique",))
            guard, = fit.receivers(("oblique",), return_host=host.row).volumes
            self.assertFalse(fit.receivers(("oblique",), return_host=host.row + 1).volumes)
        self.assertGreater(sum(p.span for p in adjusted), .70 * facet.span)
        for profile, blocked in ((original, True), (adjusted, False)):
            m = studio()
            fascia.build(m, profile, 2)
            tri = np.concatenate(list(m.mesh.triangles().values()))
            self.assertEqual(guard.blocks(tri, host.pose), blocked)
            self.assertEqual(bool(headroom(e, (tri - tip) @ e.turn.T)), blocked)
