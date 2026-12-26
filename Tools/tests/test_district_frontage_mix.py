"""The optional design pass should preserve survey, neighbours and local trade."""

import unittest
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from Tools.sites.city_gen_v2.districts import frontage_mix


def row(i):
    return dict(
        bid=i,
        zone="maritime_harbor",
        trade="pier",
        area=5000.0,
        rail=0.0,
        reach=2700.0,
        low=2200.0,
        diameter=32.0,
        fixed=1260.0,
        centre=(65.0 * i, 0.0),
        entries=[[0, True], [1, True]],
        adjacent=[] if i == 10 else [[i + 1, 12.0, 20.0]],
    )


def survey(plots, pins=None):
    plots = list(plots)
    pins = pins or {}
    return {
        p["bid"]: dict(
            form=pins.get(p["bid"], "yard" if p["bid"] <= 6 else "court"),
            directed=(p["bid"] in pins),
            intensity=0.48,
            opposite=[],
        )
        for p in plots
    }, []


class Exchange(unittest.TestCase):
    def setUp(self):
        self.rows = {i: row(i) for i in range(1, 11)}

    def choose(self, **kwargs):
        with patch.object(frontage_mix.fabric, "compose", side_effect=survey):
            return frontage_mix.rebalance(self.rows, available=range(1, 11), **kwargs)

    def test_break_long_working_run_and_keep_street_contract(self):
        copy = deepcopy(self.rows)
        revised, changes = self.choose(preserve={1, 2, 4, 5, 6, 7, 8, 10})
        self.assertEqual(changes, ((3, 9),))
        self.assertEqual(self.rows, copy)
        old, _ = survey(self.rows.values())
        self.assertEqual(
            Counter(b["form"] for b in old.values()), Counter(b["form"] for b in revised.values())
        )
        self.assertEqual({i for i in old if old[i] != revised[i]}, {3, 9})
        self.rows = dict(reversed(tuple(self.rows.items())))
        self.assertEqual(self.choose(preserve={1, 2, 4, 5, 6, 7, 8, 10}), (revised, changes))

    def test_keep_small_pairs_and_hold_unsuitable_sites(self):
        for change in [
            dict(trade="works"),
            dict(zone="east_foundry"),
            dict(fixed=2650.0),
            dict(rail=1580.0),
            dict(centre=(2010.0, 30.0)),
            dict(diameter=19.0),
            dict(reach=1500.0),
            dict(entries=[[0, True]]),
        ]:
            self.rows[9] = dict(row(9), **change)
            with self.subTest(change=change):
                self.assertFalse(self.choose(preserve={1, 2, 4, 5, 6, 7, 8, 10})[1])
        self.rows[9] = row(9)
        self.assertFalse(self.choose(preserve=set(self.rows))[1])
        self.rows[3]["adjacent"].clear()
        self.assertFalse(self.choose(preserve={1, 2, 4, 5, 6, 7, 8, 10})[1])
        with self.assertRaises(ValueError):
            self.choose(preserve={23456})


if __name__ == "__main__":
    unittest.main()
