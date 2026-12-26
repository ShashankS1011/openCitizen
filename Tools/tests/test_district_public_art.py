"""Proof against the exported shapes, including the original night plaza bay."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from Tools.sites.city_gen_v2.districts import pavilions, public_art, squares
from Tools.sites.city_gen_v2.nightlane.verify import faces
from Tools.sites.city_gen_v2.urban_blocks import kit


class PublicArtTests(unittest.TestCase):
    def test_one_shared_envelope_on_actual_meshes(self):
        ref = squares.SIZES[public_art.ORIGINAL]
        self.assertEqual(len(public_art.EXHIBITS), 8)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for key in sorted(public_art.EXHIBITS):
                with self.subTest(name=key):
                    self.assertEqual(squares.SIZES[key], ref)
                    m = kit.studio()
                    pavilions.MODELS[key](m)
                    rec = kit.export(m, key, folder)
                    self.assertTrue(0 < len(rec["lights"]) <= 2)
                    for solid in (True, False):
                        t = faces(folder, key, solid)
                        self.assertTrue(0 < len(t) <= (1400 if solid else 25000))
                        self.assertTrue(np.isfinite(t).all())
                        lo = t.min((0, 1))
                        hi = t.max((0, 1))
                        self.assertLessEqual(lo[2], 0.001)
                        self.assertGreater(lo[2], -0.04)
                        # The inherited brass orrery has 9 mm of trim beyond the kerb.
                        tol = (
                            0.01 if key == public_art.ORIGINAL and not solid else 0.001
                        )
                        self.assertLessEqual(
                            np.abs(t[:, :, 0]).max(), ref.width / 2 + tol
                        )
                        self.assertLessEqual(
                            np.abs(t[:, :, 1]).max(), ref.depth / 2 + tol
                        )
                        self.assertLessEqual(hi[2], ref.height)
                        self.assertGreater(hi[2], 3.0)
                        self.assertTrue((hi[:2] > 0.75).all())
                        self.assertTrue((lo[:2] < -0.75).all())

    def test_two_bays_keep_approaches_and_stock_furniture(self):
        q = squares.Stand(public_art.ORIGINAL, object(), object(), object(), object())
        bar = squares.Stand("ub49_square_tea", object(), object(), object(), object())
        items = [q, bar, q]
        a, b, c = public_art.assign(items, ("tideclock", "fountain"))
        self.assertIs(b, bar)
        self.assertEqual(a.key, "ub49_square_tideclock")
        self.assertEqual(c.key, "ub49_square_fountain")
        self.assertEqual(q.key, public_art.ORIGINAL)
        for r in [a, c]:
            for k in ("axis", "base", "queue", "canopy"):
                self.assertIs(getattr(r, k), getattr(q, k))
        with self.assertRaises(ValueError):
            public_art.assign(items, ("missing",))

    def test_exhibit_choice_uses_whole_survey_independent_of_iteration_order(self):
        rows = {
            i: dict(
                centre=(i * 98.0, 20.0, 12.0), zone="maritime_harbor", trade="tackle"
            )
            for i in range(32)
        }
        briefs = {i: dict(form="plaza" if i else "edge") for i in rows}
        chosen = public_art.programme(rows, briefs)
        flipped = public_art.programme(dict(reversed(rows.items())), briefs)
        self.assertEqual(chosen, flipped)
        self.assertNotIn(0, chosen)
        self.assertGreaterEqual(len({v[0] for v in chosen.values()}), 6)
        for rank in chosen.values():
            self.assertEqual(sorted(rank), sorted(public_art.FAMILIES))
        self.assertEqual(public_art.programme({}, {}), {})


if __name__ == "__main__":
    unittest.main()
