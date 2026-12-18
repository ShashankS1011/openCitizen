"""The port wardrobe must fit the body that will actually wear it."""
import json
from pathlib import Path
import unittest

from Tools import orbital_fabrics as suits

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "SourceAssets/generated/orbital_workwear"
REFERENCE = ROOT / "SourceAssets/reference/tailoring/forms.json"


def port_roles():
    for dept, bodies in suits.PORT_FORMS.items():
        for body in bodies:
            yield dept + "_" + body, body


class PortWardrobe(unittest.TestCase):
    def test_assignments_keep_the_body(self):
        self.assertEqual(suits.PORT_FORMS["quay"], ("dock_master",))
        self.assertEqual(set(suits.PORT_FORMS["shop"]), {"mechanic", "engineer", *suits.FORMS})
        self.assertEqual(set(suits.PORT_FORMS["folio"]), {"medbay_medic", "senate_aide", "engineer", *suits.FORMS})
        expected = set()
        for role, body in port_roles():
            with self.subTest(role=role):
                self.assertNotIn(role, expected)
                expected.add(role)
                self.assertTrue(suits.local_wear(role))
                self.assertEqual(suits.form_name(role), suits.form_name(body))
                self.assertIn(suits.PROFILES[role][0], suits.CIVILIAN)
                self.assertEqual(tuple(suits.palette(role)), tuple(name for name, *_ in suits.SWATCHES))
        self.assertEqual(len(expected), 22)
        self.assertTrue(suits.local_wear("flight_pilot"))
        for role in ("engineer", "dock_master", "caravan_heavysetfemale", "packet_pilot", "pilot"):
            self.assertFalse(suits.local_wear(role))
        for body in suits.FORMS:
            self.assertNotEqual(suits.palette("shop_" + body), suits.palette("folio_" + body))

    @unittest.skipUnless(REFERENCE.is_file() and OUT.is_dir(), "Requires the generated wardrobe and fitting reference")
    def test_all_bodies_have_a_fitted_export(self):
        forms = json.loads(REFERENCE.read_text())
        for role, body in port_roles():
            with self.subTest(role=role):
                source = forms[suits.form_name(role)]["Body"]
                self.assertTrue(source["package"] and source["skeleton"])
                if body in suits.FORMS:
                    self.assertIn(suits.FORMS[body], source["package"])
                info = json.loads((OUT / f"{role}.json").read_text())
                self.assertEqual(info["role"], role)
                self.assertEqual(info["profile"], suits.PROFILES[role][0])
                self.assertEqual(info["uv_sets"], 3)
                self.assertEqual(info["bones"], 341)
                self.assertGreater(info["shoulder_samples"], 100)
                self.assertGreater(info["hand_triangles"], 5000)
                self.assertLess(info["hand_triangles"], info["triangles"])
                self.assertTrue(set(info["surfaces"]) <= set(range(len(suits.SWATCHES))))
                fbx = OUT / f"SKM_Orbital_{role}.fbx"
                with fbx.open("rb") as fh:
                    self.assertEqual(fh.read(18), b"Kaydara FBX Binary")
                self.assertGreater(fbx.stat().st_size, info["vertices"] * 12)


if __name__ == "__main__":
    unittest.main()
