"""Reproduce the optional fitted-source comparison from actual street inputs."""
from copy import deepcopy
import json
import math
from pathlib import Path
import unittest

from ..sites.city_gen_v2.conservation import case_lights as cases


class CaseLights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        where = Path(__file__).resolve().parents[2] / "Content/Places"
        cls.hosts = cases.read(where)
        cls.survey = json.loads((where / cases.TRIAL).read_bytes())

    def test_published_and_no_extra_lights(self):
        originals = deepcopy(self.hosts)
        data, variant = cases.trial(self.hosts)
        self.assertEqual(self.survey, data)
        self.assertEqual(originals, self.hosts)
        self.assertEqual(len(data["pairs"]), 17)
        # No meshes, furnishing, routes, or functional surfaces change.
        for a, b, count in zip(self.hosts, variant, (10, 7)):
            self.assertEqual({k: v for k, v in a.items() if k != "lights"},
                             {k: v for k, v in b.items() if k != "lights"})
            self.assertEqual(len(a["lights"]), len(b["lights"]))
            self.assertEqual(sum(u != v for u, v in zip(a["lights"], b["lights"])), count)
        before = [lamp for h in self.hosts for lamp in h["lights"]]
        after = [lamp for h in variant for lamp in h["lights"]]
        self.assertEqual(len(before), 116)
        for old, new in data["pairs"]:
            self.assertEqual(before.count(old), 1)
            self.assertEqual(after[before.index(old)], new)
            self.assertEqual(old["kind"], new["kind"])
            self.assertLessEqual(new["radius_m"], old["radius_m"])
            self.assertEqual(len(new["panels"]), 1)
            panel = new["panels"][0]
            self.assertEqual(panel["point"], new["point"])
            self.assertEqual(panel["reach_m"], new["radius_m"])
            self.assertTrue(.5 <= panel["reach_m"] <= 16.)
            self.assertTrue(.02 <= panel["width_m"] <= 11.)
            self.assertTrue(.02 <= panel["height_m"] <= 3.)
            self.assertTrue(0 < panel["lumens"] <= 50000)
            self.assertFalse(panel.get("shadow"))
            axis, aim = panel["axis"], panel["aim"]
            self.assertAlmostEqual(math.hypot(*aim), 1., places=6)
            self.assertAlmostEqual(math.hypot(*axis), 1., places=6)
            self.assertLess(abs(sum(u*v for u, v in zip(axis, aim))), .3)

    def test_rotated_mail_shelf_and_valance(self):
        pairs = self.survey["pairs"]
        carts = [new["panels"][0] for old, new in pairs if old["kind"] == "street"]
        self.assertEqual(len(carts), 1)
        cart = cases.frame(self.hosts[0], "sl01_barrow")
        self.assertEqual(carts[0]["point"], cart((0., -.916, 2.309)))
        self.assertGreater(carts[0]["aim"][1], .5)
        self.assertLess(carts[0]["aim"][2], -.7)
        cases_here = [new["panels"][0] for _, new in pairs if new["panels"][0]["width_m"] == 3.713]
        self.assertEqual(len(cases_here), 3)
        for strip in cases_here:
            self.assertEqual(strip["axis"], [0., -1., 0.])
            self.assertGreater(strip["aim"][0], .20)
            self.assertAlmostEqual(strip["aim"][1], 0.)
            self.assertLess(strip["aim"][2], -.95)

    def test_stale_ambiguous_and_wrong_site(self):
        for mutate in ("foreign", "moved", "ambiguous", "wrong_housing"):
            hosts = deepcopy(self.hosts)
            lamps = hosts[0]["lights"]
            if mutate == "foreign":
                hosts[1]["site"] = "meridian_v2"
            elif mutate == "moved":
                lamps[lamps.index(self.survey["pairs"][0][0])]["point"][1] += .9
            elif mutate == "ambiguous":
                lamps.append(self.survey["pairs"][0][0])
            else:
                lamps[lamps.index(self.survey["pairs"][1][0])]["panels"][0]["width_m"] *= .5
            with self.assertRaises(ValueError):
                cases.trial(hosts)

