"""Physical regressions for pedestrian returns above a ground-floor street."""

from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import gallery, pedestrian, podia
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles


def quad(a, b, c, d):
    return np.array([[a, b, c], [a, c, d]], dtype=float)


def floor(lo, hi):
    return quad((lo, 0.0, 0.0), (hi, 0.0, 0.0), (hi, 13.0, 0.0), (lo, 13.0, 0.0))


def panel(x, lo, hi):
    return quad((x, lo, 0.0), (x, hi, 0.0), (x, hi, 3.0), (x, lo, 3.0))


class Scene(Triangles):
    def who(self, _):
        return "partition"


class Block:
    """Two public flights flank an occupied narrow unit. Test the actual triangle sweeps."""

    def __init__(self, *, gap=None, barrier=False):
        deck = (
            np.vstack((floor(0.0, 8.0 - gap), floor(8.0 + gap, 16.0))) if gap else floor(0.0, 16.0)
        )
        wall = panel(8.0, 3.0, 8.0)
        self.files = {"ub49_lot9_walk": deck, "tenant": wall}
        self.assets = self
        self.collision = Scene()
        parts = [deck, wall, *([panel(6.0, 0.0, 13.0)] if barrier else [])]
        self.collision.index_faces(np.vstack(parts) + [0.0, 0.0, 5.24])

    def scene(self, walks):
        return self.collision

    def proxy(self, path):
        return path

    def changed(self):
        return ()

    def job(self):
        # The return is the only leg being fitted. Its signed anchors are
        # literal upper knots, and the probe starts on the street below.
        pose = [0.0, 0.0, 5.24, 0.0]
        return dict(
            bid=9,
            placements=[[k, pose] for k in self.files],
            walks=[[9, 14, x, -8.0, 0.0, x, 5.0, 5.24] for x in (2.0, 14.0)],
            labels=["stair0", "stair1"],
        )


def add(district, job):
    with patch.object(podia, "scene", return_value=district):
        (report,) = gallery.connect({}, [job])
        return report


class Gallery(TestCase):
    def test_returns_use_exact_stair_knots_and_clear_the_real_partition(self):
        d = Block()
        job = d.job()
        prior = deepcopy(job["walks"])
        report = add(d, job)
        self.assertEqual(report["state"], "new")
        self.assertEqual(job["walks"][:2], prior)
        self.assertEqual(report["points"][0], prior[0][-3:])
        self.assertEqual(report["points"][-1], prior[1][-3:])
        self.assertTrue(all(p[2] == 5.24 for p in report["points"]))
        self.assertTrue(gallery._test(d, np.array(report["top"])))
        self.assertFalse(gallery._test(d, np.array(report["points"])))
        self.assertEqual(add(d, job)["state"], "existing")
        self.assertEqual(len(job["walks"]), 3)
        # These are the groups and exact point indices read by the site graph.
        graph = pedestrian.graph(
            job,
            dict(
                version=1,
                paths=[],
                galleries=[0, 1, 2],
                splits=[],
                gates=[0],
                retained=[],
                doors=[],
            ),
        )
        self.assertEqual(len(graph["edges"]) // 2, len(report["points"]) + 1)

    def test_an_uncovered_strip_is_not_a_landing(self):
        d = Block(gap=0.01)
        job = d.job()
        self.assertEqual(add(d, job)["state"], "split")
        self.assertEqual(len(job["walks"]), 2)

    def test_measured_neighbour_can_veto_a_perfectly_connected_plan(self):
        d = Block(barrier=True)
        job = d.job()
        self.assertEqual(add(d, job)["state"], "blocked")
        self.assertEqual(len(job["walks"]), 2)

    def test_avoid_repeating_a_return_when_a_shorter_arcade_crosses_a_shop(self):
        d = Block()
        job = d.job()
        job["walks"].append([9, 14, 2.0, 5.0, 5.24, 14.0, 5.0, 5.24])
        job["labels"].append("enclosed service route")
        self.assertEqual(add(d, job)["state"], "bypass")
        self.assertEqual(add(d, job)["state"], "existing")
        self.assertEqual(len(job["walks"]), 4)

    def test_a_missing_flight_is_not_a_paired_access(self):
        d = Block()
        job = d.job()
        job["walks"].pop()
        job["labels"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete gallery pair"):
            add(d, job)
