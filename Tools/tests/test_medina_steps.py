"""Check the movement surface against the original visible Karris treads."""

import json
import math
import re
import unittest
from collections import Counter

import numpy as np

from ..sites.city_gen_v2.walkin_survey import ROOT, read_triangles
from ..qa import medina_step_report as report


class MedinaFlights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / "Source/SpaceGame/Private/SpaceMedinaSteps.h").read_text()
        cls.code = source
        cls.dimensions = dict((name, float(x)) for name, x in
                              re.findall(r"constexpr double (\w+) = ([\d.]+);", source))
        glb = ROOT / "SourceAssets/generated/loc_kit/shanty_modular/fs_int_stair_flight_4m_c.glb"
        cls.treads = read_triangles(glb.read_bytes()).reshape(16, 12, 3, 3) * 100
        approaches = ROOT / "Content/Places/CityInteriors/mos_karran_medina_v1_approaches.json"
        cls.gallery = [row[-1] for row in json.loads(approaches.read_text())["stair_substitutions"]]

    def test_original_mesh_support(self):
        width, run, rise = (self.dimensions[key] for key in ("Width", "Run", "Rise"))
        for n, step in enumerate(self.treads):
            low, high = step.min((0, 1)), step.max((0, 1))
            np.testing.assert_allclose(low, [-width / 2, (n / 16 - .5) * run, 0], atol=1.e-4)
            np.testing.assert_allclose(high, [width / 2, ((n + 1) / 16 - .5) * run, (n + 1) * rise / 16],
                                       atol=1.e-4)
        # At each midpoint the base of the moving capsule tracks the current
        # tread. At both edges the error is at most a little over half a step.
        self.assertEqual(len(self.gallery), 6)
        allowance = 34 * (math.hypot(1, rise / run) - 1)
        for row in self.gallery:
            self.assertEqual(row[:2], [65, 0])
            self.assertEqual(row[6:8], [0., 0.])
            scale = row[-1]
            self.assertLess(abs(allowance - rise / 32 * scale), 1.)
            self.assertGreater(run / math.hypot(run, rise), .72)
            self.assertGreater(width * scale, 2 * 34)
            self.assertGreater(run * scale, report.LAST_CM - report.FIRST_CM)

    def test_winding_closed(self):
        indices = self.code.split("for (const int32 I : {", 1)[1].split("}", 1)[0]
        triangles = np.array(list(map(int, re.findall(r'\d+', indices)))).reshape(8, 3)
        edges = Counter((a, b) for tri in triangles for a, b in zip(tri, np.roll(tri, -1)))
        self.assertEqual(len(edges), 24)
        for (a, b), count in edges.items():
            self.assertEqual(edges[b, a], count)
        # In UE space the triangle cross product points INTO a front face.
        v = np.array([[-1, 1, 0], [1, 1, 0], [1, -1, 1], [-1, -1, 1], [-1, -1, 0], [1, -1, 0]])
        for a, b, c in v[triangles]:
            self.assertGreater(np.cross(b-a, c-a) @ (v.mean(0)-a), 0)

    def test_timed_climb(self):
        log = ["[medina-slopes] supported 6 flights, 18 contacts, visibility=1"]
        for i in range(70):
            log.append(f"[medina-steps] leg=0 t={i/20} dt=0.05 f={8*i} z={7.2*i} "
                       f"vf={32 if i==30 else 160} falling={int(i==25)} n=.743 input=1/0")
        log.append("[auto-qa] MEDINA #98 passed=1 route 3/3 end")
        result = report.read(log)
        self.assertEqual(result["elapsed_s"], 1.875)
        self.assertEqual(result["horizontal_cm_s"], 160)
        self.assertTrue(result["landing_ok"])
        self.assertEqual(result["supported_flights"], 6)
        self.assertEqual(result["airborne_samples"], 1)
        self.assertEqual(result["low_speed_samples"], 1)
        with self.assertRaises(ValueError):
            report.read(log[:-1])
        with self.assertRaises(ValueError):
            report.read(log + log)


if __name__ == "__main__":
    unittest.main()
