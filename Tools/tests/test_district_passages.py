"""Covered streets must physically and topologically join both existing frontages."""
from __future__ import annotations

from copy import deepcopy
from itertools import pairwise
from math import dist
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import passages, pedestrian, through_graph, walkways
from Tools.sites.city_gen_v2.districts.podia import joint
from Tools.sites.city_gen_v2.urban_blocks import spines
from Tools.sites.city_gen_v2.urban_blocks.fabrication import plate, studio
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, clean
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact


def town(bid):
    """Reconstruct the unleased service volume between two measured wall planes."""
    a, b = passages.BEARINGS[bid]
    basis = Axis((a[0] + b[0]) * .5, (a[1] + b[1]) * .5, 32.)
    walls = []
    for x, y, angle, _, _ in (a, b):
        p = basis.local_geometry(s.Point(x, y))
        walls.append((Axis(p.x, p.y, angle - basis.angle), 7.))
    spine = s.intersection_all([w.box(-70., 0., 70., 70.) for w, _ in walls])
    return SimpleNamespace(bid=bid, basis=basis, exposed={0: walls}, walls=[], entries=[],
                           attachments=[], footings={0: clean(spine)})


def streets(bid, group=14):
    z = 9.832
    job = dict(bid=bid, labels=[], walks=[], placements=[[f"ub49_lot{bid}_body", [0., 0., z, 0.]]])
    for i, (*_, x, y) in enumerate(passages.BEARINGS[bid]):
        job["walks"].append([bid, 15, x - 2., y, z, x - 1., y, z])
        job["walks"].append([bid, group, x - 1., y, z, x + 1., y, z + .068])
        job["labels"].extend([f"entrance {i}", f"lane {i}"])
    return job


def graph(job):
    # The landmark preceding the batch deliberately shifts every local index.
    data = dict(walks=[[113, 10, 0, 0, 0, -4, 0, 0], *job["walks"]], street_links=[])
    plan = dict(bid=job["bid"], gates=[0, 1], z=9.64)
    survey = dict(bid=job["bid"], ok=True, labels=job["labels"],
                  usable_walks=list(range(len(job["walks"]))), doors=[])
    idx = walkways.build(data, [job], [plan], dict(blocks=[survey], ok=True, base=True))
    return idx, pedestrian.graph(data, idx)


class Passages(unittest.TestCase):
    def test_openings_preserve_leases_machines_and_unrelated_wall_indices(self):
        original = town(711)
        original.bid = 731
        self.assertEqual(passages.open_shell(original), (original, None))
        original.bid = 711
        before = deepcopy(original)
        shell, gallery = passages.open_shell(original)
        self.assertEqual(original, before)
        self.assertIsNotNone(gallery.recess)
        self.assertTrue(shell.footings[0].is_valid)
        self.assertTrue(shell.footings[0].intersection(gallery.volume).area < .00001)
        self.assertEqual([w for _, w in shell.exposed[0][:2]], [0., 0.])
        self.assertEqual(len(shell.exposed[0]), 6)
        fixture = SimpleNamespace(level=0, role="machine", axis=gallery.ends[0].subframe(0., -.25))
        original.attachments.append(fixture)
        with self.assertRaisesRegex(ValueError, "appliance"):
            passages.open_shell(original)
        original.attachments.clear()
        original.footings[0] = original.footings[0].difference(gallery.centre.box(-1., -1., 1., 1.))
        with self.assertRaisesRegex(ValueError, "lease"):
            passages.open_shell(original)
        original.exposed[0].pop()
        with self.assertRaisesRegex(ValueError, "unleased"):
            passages.open_shell(original)

    def test_same_splits_on_public_arcades_and_ordinary_branches(self):
        for bid in passages.BEARINGS:
            for group in (14, 15):
                job = streets(bid, group)
                before = deepcopy(job)
                with self.assertRaisesRegex(ValueError, "Unconnected pedestrian"):
                    graph(job)
                first = deepcopy(passages.attach(job))
                self.assertEqual(passages.attach(job), first)
                self.assertEqual(job["walks"][:-2], before["walks"])
                self.assertEqual(job["labels"][:-2], before["labels"])
                self.assertEqual(len(passages.contacts(job)), 2 if group == 14 else 0)
                idx, city = graph(job)
                self.assertEqual(idx["splits"], [[2, 0, 5], [4, 0, 6]])
                self.assertEqual(len(city["portals"]), 2)
                current = dict(enumerate(through_graph._routes(job, 9.64)))
                reached = walkways._flood(current, current[0][0])
                self.assertIn(current[2][0], reached)
                self.assertEqual(current[1][1], current[4][-1])
                self.assertEqual(current[3][1], current[5][-1])

    def test_later_promenade_sharing_a_knot_leaves_the_original_witness_intact(self):
        job = passages.attach(streets(711))
        links = deepcopy(job["passage_links"])
        x, y, z = job["walks"][-1][-3:]
        job["walks"].append([711, 15, x, y + .87, z, x, y, z])
        job["labels"].append("visit new bench")
        self.assertEqual(passages.contacts(job), links)
        idx, _ = graph(job)
        self.assertEqual(idx["stops"], [7])
        self.assertEqual(idx["splits"], [[2, 0, 5], [4, 0, 6]])

    def test_stale_contacts_wrong_elevation_and_incomplete_pairs_fail_closed(self):
        job = passages.attach(streets(441))
        forged = deepcopy(job)
        forged["walks"][-1][-1] += .002
        with self.assertRaisesRegex(ValueError, "changed"):
            graph(forged)
        job["passage_links"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "changed"):
            graph(job)
        job["labels"].pop()
        job["walks"].pop()
        with self.assertRaisesRegex(ValueError, "half"):
            graph(job)
        job = streets(441)
        job["walks"][1][-1] += 2.
        with self.assertRaisesRegex(ValueError, "Missing public"):
            passages.attach(job)

    def test_walkable_beneath_vault_and_past_side_pockets_on_both_meshes(self):
        for bid, zone in ((711, "capitol_civic"), (1210, "hillside_oldtown"),
                          (114, "east_foundry"), (619, "midtown_residential"), (441, "maritime_harbor")):
            shell, hall = passages.open_shell(town(bid))
            m = studio()
            plate(m, s.box(-50., -50., 50., 50.), -.14, 0., m.slate, solid=True)
            spines.core(m, shell, 0, wall=lambda *_: None)
            passages.dress(m, hall, zone)
            self.assertEqual(m.lights, [])
            paths = [walkways._points(row) for row in passages.attach(streets(bid))["walks"][-2:]]
            line = paths[0][::-1] + paths[1][1:]
            points = np.array([[*shell.basis.local_geometry(s.Point(x, y)).coords[0], 0.]
                               for x, y, _ in line])
            groups = m.mesh.triangles()
            for collision in (True, False):
                scene = Triangles()
                scene.index_faces(np.concatenate([faces for (k, solid), faces in groups.items()
                                                  if (solid if collision else k >= 0)]))
                self.assertTrue(joint._both(scene, points), (bid, collision))
                for p, q in pairwise(points):
                    samples = np.linspace(p, q, 2 + int(dist(p, q) / .08))
                    self.assertLess(abs(contact(scene, samples)).max(), .04)


if __name__ == "__main__":
    unittest.main()
