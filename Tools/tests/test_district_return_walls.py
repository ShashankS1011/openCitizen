"""Service wall geometry remains inside the existing public clearance."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import return_walls
from Tools.sites.city_gen_v2.urban_blocks import kit, spines, stalls
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, Project


def site(width=22.0, yaw=0.0, bid=32):
    origin = Axis(0.0, 0.0, yaw)
    town = Project(bid, origin, 0.0, "street", "pier")
    town.footings[0] = []
    town.exposed[0] = [(origin, width)]
    stalls.panels(town)
    return town


def visual(m):
    return np.concatenate([t for (slot, c), t in m.mesh.triangles().items() if slot >= 0])


def permitted(x, y, z, mounts, width):
    ok = (
        (np.abs(x) <= width * 0.5 - 0.011)
        & (y >= -0.2185)
        & (y <= 0.0265)
        & (z >= -0.018)
        & (z <= 4.316)
    )
    for centre, key in mounts:
        # Convex XY bevels and vertical bounds of the two real machine proxies.
        # Use both chamfers. A guard cannot eat into a neighbouring walk.
        if key == "ub49_extractor":
            mid, deep, half_height, tip, side = 2.219, 0.632, 0.985, 0.771, 0.955
        else:
            mid, deep, half_height, tip, side = 2.206, 0.626, 1.09, 0.845, 0.96
        limit = np.minimum(side, tip + np.minimum(deep + y, -0.162 - y))
        ok |= (
            (np.abs(x - centre) <= limit)
            & (np.abs(z - mid) <= half_height)
            & (y >= -deep)
            & (y <= -0.162)
        )
    return ok


class Returns(unittest.TestCase):
    def test_all_profiles_keep_the_existing_clearance(self):
        for zone in return_walls.SECTIONS:
            for width in (0.17, 0.42, 0.86, 1.25, 2.46, 3.95, 4.01, 6.6, 9.0, 18.8, 35.0, 57.0):
                with self.subTest(zone=zone, width=width):
                    town = site(width)
                    pose, _ = town.exposed[0][0]
                    draw = return_walls.Street(town, zone)
                    mounts = list(draw.mounted(pose, width))
                    self.assertEqual(len(mounts), len(town.attachments))
                    m = kit.studio()
                    draw(m, pose, width, 0, 0)
                    self.assertFalse(m.lights)
                    self.assertFalse(any(c for slot, c in m.mesh.faces))
                    faces = visual(m)
                    self.assertEqual(len(faces), sum(map(len, m.mesh.faces.values())))
                    allowed = permitted(*faces.reshape(-1, 3).T, mounts, width)
                    self.assertTrue(allowed.all())

    def test_equipment_removed_to_clear_a_pavement_gets_no_guard(self):
        town = site(23.0, yaw=29.0)
        pose, width = town.exposed[0][0]
        self.assertGreater(len(town.attachments), 1)
        town.attachments.pop(0)
        draw = return_walls.Street(town, "capitol_civic")
        self.assertEqual(len(list(draw.mounted(pose, width))), len(town.attachments))
        self.assertEqual(list(draw.mounted(pose.subframe(0.0, 0.04), width)), [])
        town.attachments.clear()
        draw = return_walls.Street(town, "capitol_civic")
        m = kit.studio()
        draw(m, pose, width, 0, 0)
        c, s = pose.rotation
        x, y, _ = visual(m).reshape(-1, 3).T
        self.assertGreater(float((-s * x + c * y).min()), -0.2185)

    def test_repeated_span_has_distinct_architectural_sections_and_stable_output(self):
        town = site()
        pose, width = town.exposed[0][0]

        def skin(zone):
            m = kit.studio()
            return_walls.Street(town, zone)(m, pose, width, 0, 0)
            # Compare positions rather than a change of paint or assignment order.
            xyz = np.rint(visual(m).reshape(-1, 3) * 100.0).astype("<i2")
            return np.unique(xyz.view("V6")).tobytes()

        initial = {zone: skin(zone) for zone in return_walls.SECTIONS}
        self.assertEqual(len(set(initial.values())), len(initial))
        self.assertEqual(initial, {zone: skin(zone) for zone in reversed(initial)})

    def test_real_export_has_identical_proxy_lights_and_tenancies(self):
        town = site(14.68, yaw=31.0)
        town.entries.append((0, Axis(34.0, 6.0, 22.0), 7.2, 4.4, "passage"))
        attachments = list(town.attachments)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)

            def body(wall):
                m = kit.studio()
                spines.core(m, town, 0, wall=wall)
                rec = kit.export(m, "ub49_lot32_body", out)
                return rec, (out / "ub49_lot32_body_c.glb").read_bytes()

            old, proxy = body(None)
            new, candidate = body(return_walls.Street(town, "maritime_harbor"))
            self.assertTrue(old["lights"])
            self.assertNotEqual(new["signature"], old["signature"])
            self.assertEqual(new["lights"], old["lights"])
            self.assertEqual(candidate, proxy)
        self.assertEqual(town.attachments, attachments)


if __name__ == "__main__":
    unittest.main()
