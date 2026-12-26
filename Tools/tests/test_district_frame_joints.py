"""Regression tests for the physical joint between new street bases and upper floors."""

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import crowns
from Tools.sites.city_gen_v2.districts.crowns import frames, joints
from Tools.sites.city_gen_v2.districts.uppers import profiles


def normal(tris):
    a, b, c = tris.astype(float).transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def seam(tris, z):
    p = tris.reshape(-1, 3)
    return {v.tobytes() for v in p[p[:, 2] == np.float32(z)]}


class Joint(unittest.TestCase):
    def test_either_winding_matches_the_other_half(self):
        a, b, c, d = [0, 1, 0], [21, 1, 0], [19, 1, 23], [6, 1, 22]
        for z in (1.0, 2.457, 20.78):
            for triangle in (np.array([a, b, c]), np.array([c, b, d])):
                for face in (triangle, triangle[::-1]):
                    source = face[None].astype("<f4")
                    low = joints.clip(source, z)
                    top = joints.clip(source, z, above=True)
                    self.assertEqual(len(low) + len(top), 3)
                    self.assertEqual(len(seam(low, z)), 2)
                    self.assertEqual(seam(low, z), seam(top, z))
                    self.assertLessEqual(low[:, :, 2].max(), np.float32(z))
                    self.assertGreaterEqual(top[:, :, 2].min(), np.float32(z))
                    t = np.concatenate([low, top])
                    n = normal(source)[0]
                    self.assertTrue((normal(t).dot(n) > 0).all())
                    np.testing.assert_allclose(normal(t).sum(0), n, rtol=1e-6)

    def test_coplanar_cap_remains_on_lower_shell(self):
        face = np.array([[[0, 0, 4], [0, 2, 4], [2, 0, 4]]], dtype="<f4")
        self.assertEqual(len(joints.clip(face, 4, above=True)), 0)
        np.testing.assert_array_equal(joints.clip(face, 4), face)
        face[0, 1, 2] = 6
        self.assertEqual(len(joints.clip(face, 4)), 0)
        top = joints.clip(face, 4, above=True)
        # Clipping rotates a triangle to start at its unmatched corner.
        self.assertEqual(len(top), 1)
        self.assertTrue(
            any(np.array_equal(top, np.roll(face, i, axis=1)) for i in range(3))
        )

    def test_storey_trim_never_bisects_a_window(self):
        for tag, joint in joints.JOINTS.items():

            def pane(at):
                return (
                    [[0, 0, at], [1, 0, at], [1, 0, at + 1], [0, 0, at + 1]],
                    0,
                    False,
                )

            profile = profiles.Profile(
                "walls", {}, [pane(joint.z - 2), pane(joint.z + 1)], None
            )
            kept = joints.lower(profile, tag)
            self.assertEqual(kept.name, "walls_low")
            self.assertEqual(kept.bays, profile.bays[:1])
            self.assertEqual(len(kept.t), 2)
            profile.bays.append(pane(joint.z - 0.25))
            with self.assertRaisesRegex(ValueError, "cuts through glass"):
                joints.lower(profile, tag)

    def test_each_replacement_reaches_its_bearing(self):
        for roof in crowns.ROOFS.values():
            for design in sorted(crowns.REBUILT):
                with self.subTest(roof=roof.tag, design=design):
                    top = crowns.Crown.make(roof, design, [])
                    collision = [
                        f
                        for (_, solid), f in top.model.mesh.triangles().items()
                        if solid
                    ]
                    self.assertTrue(collision)
                    self.assertGreater(len(top.bays), 40)
                    self.assertGreater(np.ptp(top.t[:, :, 2]), 25)
                    self.assertAlmostEqual(
                        top.t[:, :, 2].min(),
                        joints.JOINTS[roof.tag].bearing - 0.046,
                        delta=0.003,
                    )
                    self.assertTrue(np.isfinite(np.concatenate(collision)).all())


class Registration(unittest.TestCase):
    def setUp(self):
        self.towers = []
        keys = []
        rows = []
        slots = []
        required = []
        for i, roof in enumerate(crowns.ROOFS.values()):
            design = ("twins", "stock", "cascade", "needle")[i]
            style = profiles.RECIPES[roof.key][0] + (
                "_low" if design in crowns.REBUILT else ""
            )
            pose = (i * 100.0, i * 120.0, i * 4.0, 360.0 if i == 0 else i * 65.0)
            self.towers.append(SimpleNamespace(address=i, pose=pose, key=roof.key))
            for key in (
                "ub49_crown_" + roof.tag + "_" + design,
                "ub49_upper_" + style,
                "ub49_riser_" + style,
            ):
                package = "/Game/Art/Modular/MeridianWorks/SM_" + key
                required.append(package)
                if crowns.is_top(key):
                    required.append(package + "_c")
                slots.append(package + ".SM_" + key)
                rows.append([len(keys), 0, *pose])
                keys.append(key)
        self.doc = dict(
            instances=rows, block_part_ids=keys, blocks=slots, required=required
        )

    def test_exact_pair(self):
        self.assertEqual(frames.check(self.doc, self.towers), 4)

    def test_installed_lobbies_and_retained_arcades(self):
        from Tools.sites.city_gen_v2.districts import podia, rowhouse

        name = "ub49_crown_row_quay"
        package = "/Game/Art/Modular/MeridianWorks/SM_" + name
        pose = [18., 24., 5., 90.]
        rows = [(t.key, [0, 0, *t.pose]) for t in self.towers]
        rows += [(rowhouse.HOST, [0, 0, *pose]), (rowhouse.HOST, [0, 0, 0., 1., 0., 90.])]
        plan = self.doc
        plan["renewal"] = dict(rows=[[len(rows)-1]])
        plan["instances"].append([len(plan["blocks"]), 0, *pose])
        plan["block_part_ids"].append(name)
        plan["blocks"].append(package + ".SM_" + name)
        plan["required"].extend((package, package + "_c"))
        # Replay the serialized install path as well as the in-memory assembly.
        registry = SimpleNamespace(block=lambda i: 42)
        with (
            patch.object(podia.city, "load", return_value={}),
            patch.object(podia.city, "instances", return_value=(rows, [])),
            patch.object(podia.city, "chunks", return_value=[dict(block_id=42, district="east_foundry")]),
            patch.object(podia.renewal, "load", return_value=registry),
            patch.object(podia, "read", return_value={}),
        ):
            self.assertEqual(podia.check_frames(plan, self.towers), (4, 1))
            self.assertEqual(podia.check_frames(plan), (4, 1))
            plan["instances"].pop()
            with self.assertRaisesRegex(ValueError, "Incomplete midrise pairs"):
                podia.check_frames(plan)

    def test_missing_doubled_misplaced_or_unprotected(self):
        for name in (
            "missing",
            "doubled",
            "yaw",
            "height",
            "swapped",
            "glass",
            "missing_asset",
            "collision",
            "retired",
        ):
            d = deepcopy(self.doc)
            rows = d["instances"]
            hosts = list(self.towers)
            with self.subTest(name=name):
                if name == "missing":
                    rows.pop(0)
                if name == "doubled":
                    rows.append(rows[0])
                if name == "yaw":
                    rows[0][-1] = 0.0
                if name == "height":
                    rows[0][4] += 0.01
                if name == "swapped":
                    rows[0][0], rows[3][0] = rows[3][0], rows[0][0]
                if name == "glass":
                    rows[1][0] = rows[4][0]
                if name == "missing_asset":
                    d["blocks"][0] = d["blocks"][3]
                if name == "collision":
                    d["required"].pop(1)
                if name == "retired":
                    hosts.pop(0)
                with self.assertRaises(ValueError):
                    frames.check(d, hosts)
