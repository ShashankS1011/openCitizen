"""The same merchant pose must work in a deep workshop and a narrow hatch."""

from __future__ import annotations

import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import vendors
from Tools.sites.city_gen_v2.districts.lower_city import (
    addresses,
    backbar,
    bake,
    cabinets,
    compact,
    furnish,
    interior,
    lining,
    merchants,
    operators,
    shelving,
    stalls,
)
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits


def surfaces(model):
    parts = model.mesh.triangles()
    solid = np.concatenate([p for (_, hit), p in parts.items() if hit])
    visible = np.concatenate([p for (slot, _), p in parts.items() if slot >= 0])
    return solid, visible


class DisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rooms = tuple(operators.lets(addresses.site_plan()[1]))

    def inside(self, proxy, points):
        self.assertGreater(len(points), 0)
        self.assertTrue((points >= proxy.min((0, 1)) - 1.0e-6).all())
        self.assertTrue((points <= proxy.max((0, 1)) + 1.0e-6).all())

    def test_replacements_keep_every_measured_pose(self):
        for room, vendor in self.rooms:
            with self.subTest(block=room.span.bid, seed=room.seed):
                racks = tuple(shelving.displays(room, vendor))
                desk, *fixtures = furnish.fixtures(room, vendor)
                self.assertEqual(vendors.WORKTOPS[desk[0]], vendor.trade)
                self.assertEqual(desk[1], (*stalls.pos(room), 0.0, 0.0))
                self.assertEqual([p for _, p in fixtures], [p for _, p in racks])
                self.assertEqual(fixtures, list(furnish.fixtures(room, vendor))[1:])
                special = [
                    key.removeprefix(cabinets.PREFIX)
                    for key, _ in fixtures
                    if key.startswith(cabinets.PREFIX)
                ]
                self.assertEqual(len(special), int(bool(racks)) + int(len(racks) >= 4))
                if room.loft:
                    self.assertTrue(racks)
                if racks:
                    self.assertIn(vendor.trade, special)
                    self.assertEqual(len(special), len(set(special)))
                    self.assertTrue(set(special) <= set(merchants.KINDS))

    def test_light_rails_and_operator_panels_meet_the_structural_shell(self):
        # Omit the floor with its intentionally depth-biased striping. Wall
        # mounts must hold independently of both flooring and furniture.
        choices = (
            min(
                (pair for pair in self.rooms if not any(shelving.displays(*pair))),
                key=lambda pair: pair[0].head,
            ),
            max(
                (pair for pair in self.rooms if pair[0].loft),
                key=lambda pair: pair[0].span.z - pair[0].high,
            ),
            min(
                (pair for pair in self.rooms if not pair[0].loft and any(shelving.displays(*pair))),
                key=lambda pair: pair[0].head,
            ),
        )
        for room, vendor in choices:
            with self.subTest(block=room.span.bid, seed=room.seed):
                p = kit.studio()
                lining._envelope(p, room, vendor)
                furnish._rear(p, room, vendor)
                furnish._side(p, room, vendor)
                self.assertEqual(len(set(groups(surfaces(p)[1]))), 1)

    def test_shelf_and_workstation_share_one_supported_envelope(self):
        for trade in merchants.KINDS:
            with self.subTest(trade=trade):
                stock, a = surfaces(bake.stock(shelving.PREFIX + trade))
                bench, b = surfaces(bake.stock(cabinets.PREFIX + trade))
                np.testing.assert_array_equal(stock, bench)
                for visual in (a, b):
                    self.assertEqual(len(set(groups(visual))), 1)
                    self.inside(stock, visual.reshape(-1, 3))

    def test_both_sides_can_reach_past_the_merchandise(self):
        for trade in merchants.KINDS:
            with self.subTest(trade=trade):
                room = next(q for q, v in self.rooms if v.trade == trade)
                proxy, visual = surfaces(bake.stock(stalls.PREFIX + trade))
                plain = kit.studio()
                stalls._base(plain, *stalls.DESKS[trade], trade)
                np.testing.assert_array_equal(proxy, surfaces(plain)[0])
                self.assertEqual(len(set(groups(visual))), 1)
                # Fit all samples over the 1.729 x 0.647 m countertop.
                p = visual.reshape(-1, 3)
                samples = p[p[:, 2] > 0.9871]
                self.assertTrue((np.abs(samples[:, :2]) < [0.8645, 0.3235]).all())
                # Sweep two 80 mm palms from each actor to the centre of the tray.
                index = Triangles()
                index.index_faces(visual)
                for anchor in (interior.customer(room), interior.server(room)):
                    y = anchor[1] - stalls.pos(room)[1]
                    hands = [((x, y, 1.093), (x, 0.0, 1.092)) for x in (-0.105, 0.105)]
                    self.assertEqual(list(body_hits(index, hands, 0.08, 0.161, tolerance=0.0)), [])

    def test_equipment_attached_and_inside_the_service_chase(self):
        for trade in merchants.KINDS:
            with self.subTest(trade=trade):
                # A compact room can sit at the lower bound of _divide.
                # A loft always has at least one rack on its balcony.
                room, vendor = next((q, v) for q, v in self.rooms if v.trade == trade)
                cases = [(backbar, 3.015 - 0.104 - 0.164)]
                if trade != merchants.GROW:
                    cases.append((compact, cases[0][1]))
                if trade in (merchants.TEA, merchants.FOLIO):
                    cases.append((backbar, addresses.LOFT - 0.43 - 0.164))
                stock = {}
                for model, height in cases:
                    panel = kit.studio()
                    model.back(panel, vendor, height, room.seed % 83)
                    proxy, visual = surfaces(panel)
                    np.testing.assert_array_equal(proxy, stock.setdefault(height, proxy))
                    self.assertEqual(len(set(groups(visual))), 1)
                    # The flat backing embeds into the wall. Check all projections forward of it.
                    front = -0.1365 if trade == merchants.GAUGE else -0.0755
                    p = visual.reshape(-1, 3)
                    self.inside(proxy, p[p[:, 1] < front - 1.0e-5])


if __name__ == "__main__":
    unittest.main()
