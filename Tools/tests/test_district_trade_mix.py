"""District choices preserve every leased interior opening and public stop."""

from collections import Counter
from types import SimpleNamespace as NS
import unittest

from Tools.sites.city_gen_v2.districts import tenure
from Tools.sites.city_gen_v2.quarters import wards
from Tools.sites.city_gen_v2.trades import catalogue as cat
from Tools.sites.city_gen_v2.trades.merchants import HANDED, Leases, NEARBY, OPTIONS, TRADES
from Tools.sites.city_gen_v2.urban_blocks.interiors import rooms
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, Let


def site_fixture(zone="east_foundry", trade="works", bid=105):
    return NS(bid=bid, axis=Axis(-53.0, 205.0, 79.0), district=zone, climate=wards.STYLES[trade])


class TradeMix(unittest.TestCase):
    def test_repeatable_and_spaced(self):
        def choices(site, key, step=3.0):
            market = Leases(site)
            return [market.choose(key, Axis(i * step, 12.0, 0.0)) for i in range(15)]

        for u in tenure.units():
            batch = choices(site_fixture(), u.key)
            self.assertEqual(batch, choices(site_fixture(), u.key))
            if u.key not in HANDED:
                self.assertEqual(set(batch), {u.key})
                continue
            domain = set(OPTIONS[HANDED[u.key]])
            self.assertLessEqual(set(batch), domain)
            n = min(len(domain), 4)
            for i in range(len(batch) - n):
                self.assertEqual(len(set(batch[i : i + n])), n)

    def test_publication_registers_collision_and_real_lights(self):
        from Tools.sites.city_gen_v2.quarters.publish import Library
        from Tools.sites.city_gen_v2.urban_blocks import publish

        tape = dict(block_part_ids=[], blocks=[], required=[], luminaires=[], instances=[], cuts=[0])
        library = Library(tape, stairs=True)
        publish.stock(library)
        placements = [[spec["id"], [8.0 * i, 0.0, 0.0, 0.0]] for i, spec in enumerate(cat.pieces())]
        publish.attach(tape, library, placements)
        self.assertEqual(tape["blocks"], [spec["path"] for spec in cat.pieces()])
        self.assertEqual(tape["cuts"], [len(placements)])
        self.assertEqual(tape["package_count"], len(placements) * 2)
        for path in tape["blocks"]:
            package = path.split(".", 1)[0]
            self.assertIn(package, tape["required"])
            self.assertIn(package + "_c", tape["required"])
        counts = Counter(row[0] for row in tape["luminaires"])
        for n, (key, _) in enumerate(placements):
            self.assertEqual(counts[n], 3 if key in cat.OPEN else 2)

    def test_equal_aisles_and_directions(self):
        for u in tenure.units():
            if u.key not in HANDED:
                continue
            for key in OPTIONS[HANDED[u.key]]:
                a = Axis(2.3, 17.48, 38.5)
                item = Let(key, a, 0, "booth", "wing1")
                entries = list(rooms(NS(homes=[item]), 0))
                if u.entry is None:
                    self.assertEqual(entries, [])
                else:
                    self.assertEqual(
                        entries,
                        [
                            (
                                item,
                                "booth",
                                u.opening,
                                [a.xy(u.entry, -0.18), a.xy(u.entry, HANDED[u.key][-1])],
                            )
                        ],
                    )

    def test_district_preferences_across_all_neighbourhoods(self):
        self.assertEqual(set(NEARBY), set(wards.NEIGHBOURS))
        self.assertEqual(set(TRADES), set(wards.STYLES))
        self.assertTrue(
            {k[5:] for group in OPTIONS.values() for k in group}.issuperset(
                {k for table in (NEARBY, TRADES) for items in table.values() for k in items}
            )
        )
        changed = Counter()
        for zone, trades in wards.NEIGHBOURS.items():
            for trade in trades:
                group = Counter()
                for i in range(100):
                    lease = Leases(site_fixture(zone, trade, 73 + i))
                    for key in ("tn50_apothecary", "tn50_chart", "nl41_ice"):
                        group[lease.choose(key, Axis(i * 0.9, 87.0, 0.0))] += 1
                changed.update(group)
                self.assertGreater(sum(n for k, n in group.items() if k[5:] in NEARBY[zone]), 99, zone)
        self.assertTrue(cat.OPEN.issubset(changed))
        self.assertTrue(set(HANDED).issubset(changed))


if __name__ == "__main__":
    unittest.main()
