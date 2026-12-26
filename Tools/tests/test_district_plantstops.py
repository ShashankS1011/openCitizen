"""A usable instrument is reachable from the old gate with real foot and hand contacts."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import aisle_clearance as ac, pedestrian
from Tools.sites.city_gen_v2.districts.plantrooms import console, instruments, models
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


POSE = [0.0, 0.0, 0.38555, 0.0]
START = (0.051963, -5.47, 0.0)


def _job():
    return dict(
        bid=98,
        labels=["entrance 0", "other passage"],
        walks=[
            [98, 15, 0.1, -6.0, 0.0, *START],
            [98, 15, 0.6, -4.43, 0.0, 0.68, -3.98, 0.0],
        ],
    )


def _floor(front=0.0):
    t = np.array([[-4.0, -8.0, 0.0], [4.0, -8.0, 0.0], [4.0, front, 0.0], [-4.0, front, 0.0]])
    return t[[[0, 1, 2], [0, 2, 3]]]


class InstrumentsTest(unittest.TestCase):
    def test_stand_uses_an_exact_existing_knot_and_one_new_walk(self):
        job = _job()
        original = deepcopy(job)
        plan = dict(bid=98, z=0.0)
        starts = instruments.stops._starts(job, 0.0)
        paths = list(instruments.lanes(POSE, starts))
        self.assertEqual(len(paths), 2)
        path = paths[0]
        self.assertEqual(tuple(path[0]), START)
        place = dict(id="98/test", block=98, walk=2, slots=[dict(approach=path[1].tolist())])
        walk = [98, 14, *path[:-1].ravel().tolist()]
        with self.assertRaisesRegex(ValueError, "connection"):
            instruments._commit(job, plan, place, [98, 14, 0.68, -3.98, 0.0, *walk[-3:]])
        self.assertEqual(job, original)
        instruments._commit(job, plan, place, walk)
        with self.assertRaisesRegex(ValueError, "connection"):
            instruments._commit(job, plan, place, walk)
        self.assertEqual(job["walks"][:-1], original["walks"])
        self.assertEqual(job["labels"][:-1], original["labels"])
        graph = pedestrian.graph(
            job, dict(version=1, paths=[0, 2], splits=[], gates=[0], retained=[], doors=[])
        )
        self.assertEqual(graph["points"][-1], [2, 1])
        self.assertEqual(len(graph["edges"]), 4)

    def test_two_real_hand_heights_visible_surface_and_full_disk(self):
        empty = ac.Occupants([])
        art = ac.Furnishings(SimpleNamespace(assets=None), [])
        for style in ("sampler", "console"):
            with self.subTest(style=style), TemporaryDirectory() as tmp:
                spec = (style, console.LEAN)
                slot = SimpleNamespace(pose=lambda: POSE, recipe=spec)
                key = models.name(spec)
                kit.export(models.build(spec), key, Path(tmp))
                visible = read_triangles((Path(tmp) / (key + ".glb")).read_bytes())
                proxy = read_triangles((Path(tmp) / (key + "_c.glb")).read_bytes()) + POSE[:3]
                scene = ac.Triangles()
                scene.owner = lambda i: SimpleNamespace(key=key)
                metal = ac.Triangles()
                metal.index_faces(visible)
                path = next(instruments.lanes(POSE, {START}))

                def valid():
                    return instruments._inspect(scene, art, empty, {key: metal}, path.copy(), slot, 0.0)

                scene.index_faces(np.concatenate((proxy, _floor())))
                self.assertTrue(valid())
                # The collision is still perfect, but the actual control
                # has been pulled away from the measured hand contact.
                metal.index_faces(visible + [0.0, 0.071, 0.0])
                self.assertFalse(valid())
                metal.index_faces(visible)
                scene.owner = lambda i: SimpleNamespace(key="other")
                self.assertFalse(valid())
                scene.owner = lambda i: SimpleNamespace(key=key)
                # The foot centre is on solid pavement. Its outer edge
                # would have to step down onto the old apron.
                scene.index_faces(np.concatenate((proxy, _floor(-console.SETBACK + 0.11))))
                self.assertFalse(valid())
                scene.index_faces(np.concatenate((proxy, _floor())))
                busy = ac.Occupants(
                    [dict(activity=[dict(id="queue", slots=[dict(use="seat", point=path[-1])])])]
                )
                self.assertFalse(
                    instruments._inspect(scene, art, busy, {key: metal}, path.copy(), slot, 0.0)
                )


if __name__ == "__main__":
    unittest.main()
