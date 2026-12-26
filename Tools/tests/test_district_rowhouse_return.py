"""The lightwell fittings next to the stair must not encroach on its clear width."""

import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts.rowhouse import porch, return_wall
from Tools.sites.city_gen_v2.districts.uppers.profiles import pane_faces
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits


class ReturnWall(unittest.TestCase):
    def test_ventilated_fittings_in_the_stair_reveal(self):
        shell = kit.studio()
        shell.mesh.bays = []
        return_wall.entrance(shell)
        self.assertEqual(len(shell.mesh.bays), 3)
        parts = [v for (slot, _), v in shell.mesh.triangles().items() if slot >= 0]
        triangles = np.concatenate([*parts, pane_faces(shell.mesh.bays)])
        self.assertEqual(len(set(groups(triangles))), 1)
        scene = Triangles()
        scene.index_faces(triangles)
        points = np.asarray(porch.approach())
        spans = np.stack((points[:-1], points[1:]), axis=1)
        # Include visible frames, exposed valves and hoods, as well as their
        # collision mesh. Reserve extra shoulder space at the exposed turn.
        self.assertFalse(list(body_hits(scene, spans, 0.46, 2.16, tolerance=0)))
        eye = points[0] + [0, 0, 1.65]
        target = points[3] + [0, 0, 1.65]
        self.assertIsNone(scene.ray(eye, target - eye, np.linalg.norm(target - eye))[0])
