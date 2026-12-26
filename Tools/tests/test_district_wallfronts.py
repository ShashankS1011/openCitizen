"""Contract of the relief on blank side walls."""
from __future__ import annotations

from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import wallfronts
from Tools.sites.city_gen_v2.districts.roadside.fittings import _surfacing
from Tools.sites.city_gen_v2.districts.wallfronts import choose, coats, layout, stock
from Tools.sites.city_gen_v2.quarters.plan import Axis


def frame(index, seat, rank, count, style="tall", *, mount="st2_hall", angle=180., bid=5, x=0., distance=2., trade="tackle"):
    run = SimpleNamespace(angle=angle, left=x, right=x+count*3.5, width=count*3.5)
    return layout.Fit(index, bid, mount, (0., 0., 0., 0.), "maritime_harbor", trade, seat, run, rank, count, style,
                      (x+rank*3.5, 40.*index, 0., 0.), distance)


def coat(index, column=0, columns=1, tier=0, *, mount="cdi_interior_apartment_lobby_stairs_16m", angle=90., distance=3.):
    return coats.Coat(index, 5, mount, (0., 0., 0., 0.), "maritime_harbor", "tackle", angle, tier, column, columns,
                      coats.measure(mount), (20.*column, 40.*index, coats.BASE+tier*coats.STEP, 0.), distance)


class WallReliefs(unittest.TestCase):
    def test_stock_is_small_light_and_inside_its_cleared_volume(self):
        self.assertLessEqual(len(stock.STOCK), 30)
        keys = [stock.PREFIX+k for k in stock.STOCK]
        with TemporaryDirectory() as folder:
            # The export itself refuses bodies, lights and stray geometry.
            records = list(stock.export(Path(folder), keys))
            self.assertEqual(sorted(keys), [r["id"] for r in records])
            for r in records:
                with self.subTest(part=r["id"]):
                    self.assertTrue(re.fullmatch(r"ub49_wallfront_[a-z]+_[a-z]+", r["id"]))
                    self.assertTrue(_surfacing(r["id"]))
                    self.assertFalse(r["collision_triangles"] or r["lights"])
                    self.assertLessEqual(r["triangles"], stock.TRIANGLES)
                    for metrics in measure(Path(folder)/(r["id"]+".glb")).values():
                        self.assertFalse(metrics["missing_uv"] or metrics["flat_xyz"])

    def test_envelope_reports_each_way_out(self):
        def plate(y, z0, z1):
            return [[[0., y, z0], [.1, y, z0], [0., y, z1]]]
        self.assertFalse(stock.envelope("shop_slate", plate(-.10, .5, 1.)))
        self.assertIn("heel", stock.envelope("shop_slate", plate(-.20, .5, 1.)))
        self.assertIn("hood", stock.envelope("living_teak", plate(-.47, .5, 1.)))
        self.assertFalse(stock.envelope("living_teak", plate(-.40, .5, 1.)))
        # An edge that only crosses the headroom line counts as well.
        slope = [[[0., 0., 2.5], [.1, 0., 2.5], [0., -.5, 2.7]]]
        self.assertIn("heel", stock.envelope("shop_slate", slope))
        self.assertGreater(coats.BASE, layout.PROFILES["tall"].height)
        self.assertGreater(coats.BASE, 3.)

    def test_every_named_part_exists_and_fits_its_frame(self):
        for name, look in choose.THEMES.items():
            for style in ("tall", "bay", "slim"):
                for part in getattr(look, style):
                    with self.subTest(theme=name, part=part):
                        w, h = stock.SIZES[stock.STOCK[part][1]]
                        self.assertLessEqual(w, layout.PROFILES[style].width)
                        self.assertLessEqual(h, layout.PROFILES[style].height)
        for shares in (*choose.TRADES.values(), choose.HOUSES):
            self.assertAlmostEqual(1., sum(v for _, v in shares))
            self.assertLessEqual({k for k, _ in shares}, set(choose.THEMES))
        for upper, ground in coats.BOXES.values():
            self.assertTrue(upper or ground)
            self.assertLessEqual({*upper}, set(stock.STOCK))
            self.assertLessEqual({*ground, *(coats.GROUND[k] for k in upper)}, set(choose.THEMES))

    def test_rows_are_mirrored(self):
        for n in range(1, 12):
            self.assertEqual(choose.rhythm(n), choose.rhythm(n)[::-1])

    def test_only_whole_clear_rows_are_dressed(self):
        fits = [frame(1, 0, i, 4) for i in range(4)]
        first = choose.select(fits, {})
        self.assertEqual([0, 1, 2, 3], [i for i, _ in first])
        self.assertEqual([k for _, k in first], [k for _, k in first][::-1])
        self.assertEqual(first, choose.select(fits, {}))
        self.assertEqual([], choose.select(fits, {2: "drain"}))
        self.assertEqual([], choose.select([frame(1, 0, 0, 1, "slim")], {}))
        self.assertEqual([], choose.select([frame(1, 0, i, 4, distance=15.) for i in range(4)], {}))

    def test_each_block_has_a_share(self):
        fits = [frame(h, 0, i, 4) for h in range(1, 9) for i in range(4)]
        self.assertLessEqual(len(choose.select(fits, {})), choose.BLOCK)

    def test_rows_of_houses_do_not_use_up_the_share_of_a_block(self):
        house = "cdi3_hillside_terrace_townhomes_24m"
        rows = [frame(i, 0, r, 3, mount=house) for i in range(8) for r in range(3)]
        rest = [frame(20, 0, r, 3) for r in range(3)]
        chosen = {(rows+rest)[i].index for i, _ in choose.select(rows+rest, {})}
        self.assertEqual(chosen, {*range(8), 20})

    def test_walls_behind_shops_stay_plain(self):
        row = [frame(1, 0, r, 3) for r in range(3)]
        self.assertTrue(choose.select(row, {}, {0}))
        self.assertFalse(choose.select(row, {}, {0, 1}))

    def test_coats_keep_their_partner_and_their_lower_storey(self):
        hall = "cg1_sorting_warehouse_interior_44m"
        row = [coat(1, c, 3, mount=hall) for c in range(3)]
        self.assertEqual([(0, "hall_slate"), (1, "plant_slate"), (2, "hall_slate")], coats.select(row, {}))
        self.assertEqual([(1, "plant_slate")], coats.select(row, {0: "pole"}))
        pair = [coat(2), coat(2, tier=1)]
        self.assertEqual(2, len(coats.select(pair, {})))
        self.assertEqual([], coats.select(pair, {0: "pole"}))
        self.assertEqual([], coats.select([coat(3, distance=None)], {}))

    def test_the_ribbed_shed_reads_the_same_from_either_end(self):
        row = [coat(1, c, 6, mount=coats.FLANK, distance=None) for c in range(6)]
        names = [n for _, n in coats.select(row, {})]
        self.assertEqual(6, len(names))
        self.assertEqual(names, names[::-1])
        self.assertEqual(3, len(set(names)))
        self.assertEqual([1, 2, 3, 4], [i for i, _ in coats.select(row, {0: "pole"})])
        # Its ground storey belongs to the same drawing.
        self.assertEqual([], choose.select([frame(1, 0, i, 2, mount=coats.FLANK) for i in range(2)], {}))

    def test_a_wall_has_one_trade_from_the_ground_up(self):
        for key, (upper, _) in coats.BOXES.items():
            for index in range(6 if upper else 0):
                for angle in (90., 180., 270.):
                    name, trade = coats.design(key, 5, index, angle)
                    self.assertEqual(coats.GROUND[name], trade)
                    self.assertEqual(trade, choose.theme(frame(index, 0, 0, 1, mount=key, angle=angle)))

    def test_planned_street_furniture_is_avoided(self):
        fits = [frame(1, 0, i, 4) for i in range(4)]
        assets = SimpleNamespace(files={})
        saved, wallfronts.scene = wallfronts.scene, SimpleNamespace(calibration=lambda _: {})
        try:
            # An unknown part gets a generous reserve in front of the wall.
            hit = wallfronts.beside(assets, fits, {}, [("new_kiosk", [3.5, 39., 0., 0.])])
            self.assertEqual({}, wallfronts.beside(assets, fits, {}, []))
        finally:
            wallfronts.scene = saved
        self.assertIn(1, hit)
        self.assertNotIn(3, hit)

    def test_facing_reliefs_do_not_meet(self):
        one, other = coat(1), coat(2)
        x, y, z, _ = one.pose
        other = coats.Coat(**{**other.__dict__, "pose": (x, y-.5, z, 180.)})
        self.assertEqual({1: "opposite relief"}, wallfronts.crossed([one, other], {}))
        self.assertEqual({}, wallfronts.crossed([one, other], {0: "held"}))

    def test_routes_come_as_points_or_signed_rows(self):
        points = [[0., 1., 2.], [3., 4., 5.]]
        a, b = wallfronts._lines([points, [7, 0, *np.ravel(points)]])
        np.testing.assert_array_equal(a, b)

    def test_volumes_stand_in_front_of_the_wall(self):
        for q in (coat(1), frame(1, 0, 0, 1)):
            for shape, low, high in q.volumes():
                self.assertLess(low, high)
                self.assertLess(shape.centroid.y, q.pose[1])
        self.assertEqual(Axis(0., 0., 0.).box(-1., -.5, 1., 0.).bounds, (-1., -.5, 1., 0.))


if __name__ == "__main__":
    unittest.main()
