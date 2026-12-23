"""Exercise the physical distinction between an open landing and a blind shoulder."""

from __future__ import annotations

import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts.bridges.bridge_assembly import part
from Tools.sites.city_gen_v2.districts.bridges.bridge_bearings import Seat
from Tools.sites.city_gen_v2.districts.bridges.bridge_fabric import termination
from Tools.sites.city_gen_v2.districts.bridges.bridge_scan import project
from Tools.sites.city_gen_v2.districts.bridges.bridge_surfaces import End, SECTIONS
from Tools.sites.city_gen_v2.districts.bridges.bridge_testing import headroom
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits


def plate(x0, x1, z=0.0):
    a, b, c, d = (x0, -2, z), (x1, -2, z), (x1, 2, z), (x0, 2, z)
    return np.array([[a, b, c], [c, d, a]], float)


def receiver(key):
    return End(82, 0, 60, 101, np.array([0.0, 0.0, 10.0]), np.eye(3), 12.0, SECTIONS[key])


def supports(x):
    roots = np.array([[x, -0.94, -0.32], [x, 0.94, -0.32]])
    return Seat("shoe", roots, roots[:, :1], x + 0.28)


class EndReturns(unittest.TestCase):
    def test_low_ledge_does_not_advertise_a_route(self):
        for key in SECTIONS:
            e = receiver(key)
            grille = project(plate(0.34, 0.65), e, "short ledge")
            self.assertEqual(termination(0.0, [grille]), "short")
            face = part(e, 0, supports(0.24), [grille])
            self.assertFalse(headroom(e, face.tri - e.origin))
            scene = Triangles()
            scene.index_faces(np.concatenate([q for (_, solid), q in face.groups.items() if solid]))
            # The capsule can approach the original end. Attempting to
            # continue straight into open air now meets the guard.
            beyond = list(
                body_hits(scene, [[[0.0, 0.0, 0.06], [0.88, 0.0, 0.06]]], 0.34, 1.76, tolerance=0.0)
            )
            self.assertTrue(beyond, key)

    def test_a_real_level_approach_is_not_closed_by_one_alternate_skin(self):
        e = receiver("mkvm_open_mezzanine_catwalk_6m")
        short = project(plate(0.22, 0.36), e, "short ledge")
        landing = project(plate(-0.2, 6.5), e, "upper landing")
        for dx in (0.22, 2.81):
            q = part(e, 0, supports(dx), [short, landing])
            self.assertEqual(q.closure, "opening")
            scene = Triangles()
            scene.index_faces(np.concatenate([q for (_, solid), q in q.groups.items() if solid]))
            self.assertFalse(
                list(
                    body_hits(
                        scene, [[[-0.4, 0.0, 0.06], [dx + 0.55, 0.0, 0.06]]], 0.34, 1.76, tolerance=0.0
                    )
                )
            )

    def test_a_ledge_one_storey_below_cannot_be_an_exit(self):
        e = receiver("mkvm_open_mezzanine_catwalk_6m")
        low = project(plate(-0.2, 6.5, -3.8), e, "lower apron")
        self.assertEqual(termination(0.0, [low]), "short")


class Understructure(unittest.TestCase):
    def test_a_recessed_shoe_runs_back_to_the_original_end_beam(self):
        e = receiver("mkvm_open_mezzanine_catwalk_6m")
        floor = part(e, 0, supports(-1.24))
        local = floor.tri - e.origin
        for sign in (-1.0, 1.0):
            for x in (-1.0, -0.68, -0.29):
                crossed = (local[:, :, 0].min(axis=1) < x) & (local[:, :, 0].max(axis=1) > x)
                self.assertTrue(np.any(crossed & (local[:, :, 1].mean(axis=1) * sign > 0.65)))

    def test_grating_support_reaches_both_original_end_planes(self):
        from Tools.sites.city_gen_v2.districts.crossings_grade import floor_gaps

        e = receiver("mkvm_open_mezzanine_catwalk_6m")
        underside = part(e, 2)
        index = Triangles()
        index.index_faces(np.concatenate([a for (_, solid), a in underside.groups.items() if solid]))
        for y in (-0.40, 0.0, 0.40):
            p = np.array([[-e.length, y, 0.0], [0.0, y, 0.0]])
            self.assertFalse(list(floor_gaps(index, p)))


class ObliqueReveals(unittest.TestCase):
    @staticmethod
    def barrier(y):
        a, b, c, d = (0.16, -2.0, 0.0), (0.16, y, 0.0), (0.16, y, 2.1), (0.16, -2.0, 2.1)
        return np.array([[a, b, c], [c, d, a]], float)

    def test_an_exposed_side_gets_a_return_even_when_the_axis_is_closed(self):
        from Tools.sites.city_gen_v2.districts.bridges.bridge_scan import blind_edge

        e = receiver("mkvm_enclosed_glass_skybridge_8m")
        wall = self.barrier(0.21)
        profile = project(wall, e, "partial wall")
        self.assertEqual(termination(0.0, [profile]), "reveal")
        profile.edge = blind_edge(e, wall)
        self.assertEqual(termination(0.0, [profile]), "short")
        solid = self.barrier(2.0)
        self.assertEqual(blind_edge(e, solid), "")

    def test_an_offset_landing_takes_precedence_over_a_guard(self):
        from Tools.sites.city_gen_v2.districts.bridges.bridge_scan import blind_edge

        e = receiver("mkvm_enclosed_glass_skybridge_8m")
        wall = self.barrier(0.21)
        platform = plate(-0.12, 1.95)
        platform[:, :, 1] = np.maximum(platform[:, :, 1], 0.24)
        hull = np.vstack((wall, platform))
        profile = project(hull, e, "side return")
        profile.edge = blind_edge(e, hull)
        self.assertEqual(termination(0.0, [profile]), "opening")

    def test_gaps_in_a_collision_panel_get_a_physical_guard(self):
        from Tools.sites.city_gen_v2.districts.bridges.bridge_scan import blind_edge

        e = receiver("mkvm_open_mezzanine_catwalk_6m")
        visible = self.barrier(2.0)
        profile = project(visible, e, "render panel")
        profile.edge = blind_edge(e, np.empty((0, 3, 3)))
        self.assertEqual(termination(0.0, [profile]), "short")
