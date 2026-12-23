"""Regressions for actual skyway receptors and additive terminal geometry."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts.bridges import bridge_assembly, bridge_repair
from Tools.sites.city_gen_v2.districts.bridges.bridge_assembly import part
from Tools.sites.city_gen_v2.districts.bridges.bridge_bearings import candidates
from Tools.sites.city_gen_v2.districts.bridges.bridge_refits import FITS, positioned
from Tools.sites.city_gen_v2.districts.bridges.bridge_scan import grid_hits, project
from Tools.sites.city_gen_v2.districts.bridges.bridge_surfaces import SECTIONS, End, variants
from Tools.sites.city_gen_v2.districts.bridges.bridge_testing import headroom, pairs, reservations
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.quarters.renewal_space import Corridors
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources


def quad(a, b, c, d):
    return np.asarray([[a, b, c], [c, d, a]], dtype=float)


def wall(x):
    return quad((x, -4, -4), (x, 4, -4), (x, 4, 4), (x, -4, 4))


def end():
    return End(
        4,
        1,
        74,
        12264,
        np.array([307.12, 453.43, 20.07]),
        matrix(17.7),
        15.2,
        SECTIONS["mkvm_enclosed_glass_skybridge_8m"],
    )


def common_portico():
    e = end()
    terrace = quad((0.81, -3, -2.6), (3.45, -3, -2.6), (3.45, 3, -2.6), (0.81, 3, -2.6))
    measured = [
        project(np.vstack((wall(d), terrace)), e, name)
        for d, name in ((7.8, "stock"), (13.4, "replacement"))
    ]
    return e, candidates(e, measured)[0], terrace


class Receiver(unittest.TestCase):
    def test_rays_reach_front_skin_from_either_side_on_a_shared_edge(self):
        mesh = np.concatenate([wall(4.1), wall(2.1)[:, ::-1], wall(-1.6)])
        stops = grid_hits(mesh, np.array([-4.0, 0.0, 2.0, 6.0]), np.array([0.0, 1.0]), -0.1, 10.0)
        np.testing.assert_allclose(stops[:, :3], 2.1)
        self.assertTrue(np.isinf(stops[:, 3]).all())
        self.assertAlmostEqual(grid_hits(mesh, np.array([0.0]), np.array([0.0]), -2.0, 0.0)[0, 0], -1.6)

    def test_transformed_skyline_and_original_tower_share_the_same_street_pose(self):
        old = [0, 0, 346.34, 465.93, 5.5, 360.0]
        after = [0, 0, 344.46, 465.93, 5.5, 360.0, 0.0, 0.0, 0.94]
        city = {"instances": [old], "block_part_ids": ["meridian_next_tower_gatehouse"]}
        result = list(variants(city, [("mn35_lens_tower", after)], 0))
        self.assertEqual(result, [("mn35_lens_tower", after), ("meridian_next_tower_gatehouse", after)])
        # Window replacements can move their own pivot. Their bare version stays at its old pose.
        self.assertEqual(list(variants(city, [("wg01_exchange", after)], 0))[1][1], old)

    def test_two_incompatible_facades_seat_on_common_podium_without_a_through_door(self):
        e, choice, terrace = common_portico()
        self.assertEqual(choice.mode, "plinth")
        np.testing.assert_allclose(choice.points[:, 2], -2.6)
        fitting = part(e, 1, choice)
        self.assertLess(fitting.length, 3.45)
        local = (fitting.tri - e.origin) @ e.turn.T
        self.assertFalse(headroom(e, local))
        self.assertIsNotNone(next(pairs(local, terrace), None))

    def test_upper_ties_clear_an_oblique_cladding_and_reach_both_cornices(self):
        e = replace(end(), section=SECTIONS["mkvm_open_mezzanine_catwalk_6m"])

        def facade(x, z):
            mesh = wall(x)
            mesh[:, :, 0] -= 0.85 * mesh[:, :, 1]
            mesh[:, :, 2] = np.minimum(z, mesh[:, :, 2])
            return mesh

        hosts = [facade(x, 1.77) for x in (3.28, 3.33)]
        wrapped = np.vstack([facade(2.84, 0.58), facade(3.06, 1.16)])
        traces = [project(mesh, e, str(i)) for i, mesh in enumerate(hosts)]
        first = candidates(e, traces)[0]
        self.assertEqual(first.mode, "shoe")

        def blocked(p):
            return next(pairs(p.tri, e.put(wrapped)), None) is not None

        self.assertTrue(blocked(part(e, 1, first, traces)))
        with patch.object(bridge_assembly, "alternatives", return_value=[]):
            options = bridge_assembly.fallback(None, None, None, e, traces, first)
            chosen = next(p for p in options if not blocked(p))
        self.assertEqual(chosen.key, "tie")
        self.assertTrue(np.all(chosen.seat.points[:, 2] > 1.16))
        self.assertEqual(chosen.end.section, e.section)
        self.assertEqual(chosen.closure, "standard")
        self.assertGreater(chosen.length, 1.0)
        self.assertFalse(headroom(e, (chosen.tri - e.origin) @ e.turn.T))
        groups = chosen.groups.items()
        for faces in (
            np.vstack([v for (slot, _), v in groups if slot >= 0]),
            np.vstack([v for (_, solid), v in groups if solid]),
        ):
            for sign in (-1, 1):
                side = faces[(sign * faces[:, :, 1] > 0.5).all(axis=1)]
                for host in hosts:
                    self.assertIsNotNone(next(pairs(side, host), None))

    def test_no_high_tie_without_opposed_bearings_on_all_variants(self):
        e = replace(end(), section=SECTIONS["mkvm_open_mezzanine_catwalk_6m"])
        stock = project(wall(3.0), e, "stock")
        self.assertTrue(candidates(e, [stock], high_ties=True))
        for axis, limit in ((1, 0.0), (2, 1.21)):
            one_sided = wall(3.0)
            one_sided[:, :, axis] = np.minimum(limit, one_sided[:, :, axis])
            alias = project(one_sided, e, "partial")
            self.assertFalse(candidates(e, [stock, alias], high_ties=True))
        inset = project(wall(3.20), e, "setback")
        self.assertFalse(candidates(e, [stock, inset], high_ties=True))

    def test_an_empty_receiver_or_one_unreached_alias_has_no_seat(self):
        e = end()
        void = project(np.empty((0, 3, 3)), e, "void")
        self.assertEqual(candidates(e, [void]), [])
        self.assertEqual(candidates(e, [project(wall(3.0), e, "wall"), void]), [])

    def test_a_real_receiver_crossing_both_feet_needs_no_added_housing(self):
        e = end()
        answer = candidates(e, [project(wall(-0.43), e, "a"), project(wall(-1.2), e, "b")])[0]
        self.assertEqual(answer.mode, "nested")
        self.assertIsNone(part(e, 1, answer))

    def test_projection_overlap_needs_a_real_3d_intersection(self):
        tri = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0.0]]])
        self.assertIsNone(next(pairs(tri, tri + [0.7, 0.7, 0]), None))
        self.assertIsNone(next(pairs(tri, tri + [0, 0, 0.05]), None))
        self.assertIsNotNone(next(pairs(tri, tri + [0.15, 0.15, 0]), None))
        self.assertIsNotNone(next(pairs(tri, wall(0.72)), None))

    def test_height_clipped_movement_ignores_only_genuinely_separated_decks(self):
        route = Corridors([("person", [[0.0, 0.0, 0.0], [10.0, 0.0, 10.0]], 0.57, 0.2, 2.25, 0.57)])
        face = np.asarray([[[5.96, -0.3, 6.7], [6.1, -0.4, 6.7], [6.1, 0.4, 6.7]]])
        self.assertEqual(reservations(route, face), {"person"})
        self.assertFalse(reservations(route, face + [0, 0, 4.0]))

    def test_paired_export_is_deterministic_and_still_intersects_the_terrace(self):
        e, seat, terrace = common_portico()
        tile = part(e, 1, seat)
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            pieces = {(e.number, e.side): tile}
            first = bridge_repair._tiles(pieces, folder)
            second = bridge_repair._tiles(pieces, folder)
            self.assertEqual(first, second)
            parts, placements, _ = first
            key, pose = placements[0]
            self.assertTrue(key.startswith("ub49_span_"))
            self.assertTrue(parts[0]["collision_triangles"])
            self.assertEqual(pose[3], 0.0)
            src = Sources([folder])
            for name in (key, key + "_c"):
                world = src.triangles(folder / (name + ".glb")) + pose[:3]
                self.assertIsNotNone(next(pairs(world, e.put(terrace)), None))


class RigidRefits(unittest.TestCase):
    def test_each_run_moves_rigidly_on_the_immutable_tape_only_once(self):
        city = survey.load()
        ids = city["block_part_ids"]
        active = [(ids[r[0]], r) for r in city["instances"]]
        before = json.dumps(city["instances"])
        runs, rows = positioned(city, active, True)
        second, again = positioned(city, active, True)
        self.assertEqual(before, json.dumps(city["instances"]))
        self.assertEqual(again, rows)
        self.assertEqual(bridge_repair.changes(city), rows)
        self.assertEqual(len(runs), 306)
        self.assertEqual(len(FITS), 23)
        self.assertEqual(len(rows), 55)
        self.assertEqual([q[0] for q in rows], sorted({q[0] for q in rows}))
        for n, i, j, hosts, d in FITS:
            self.assertEqual(tuple(e.host for e in runs[n].ends), hosts)
            self.assertEqual((i, j), (runs[n].first, runs[n].last))
            np.testing.assert_allclose(runs[n].ends[0].origin, second[n].ends[0].origin)
            for index in range(i, j + 1):
                k, r = active[index]
                old = city["instances"][index]
                self.assertEqual(r[:2], old[:2])
                self.assertEqual(r[5:], old[5:])
                self.assertEqual(k, ids[old[0]])
                np.testing.assert_allclose(np.subtract(r[2:5], old[2:5]), d, atol=1.0e-9)
        active[12888][1][3] += 1.0
        with self.assertRaisesRegex(ValueError, "Conflicting bridge"):
            positioned(city, active, True)

    def test_modifying_a_pinned_base_pose_requires_another_survey(self):
        city = survey.load()
        city["instances"][12888][4] += 0.01
        with self.assertRaisesRegex(ValueError, "source poses changed"):
            bridge_repair.changes(city)
