"""Public businesses below the older walkable terraces."""

from collections import Counter
from dataclasses import replace
from math import dist
import unittest

import numpy as np
from shapely import STRtree

from Tools.sites.city_gen_v2.districts.lower_city import (
    addresses,
    neighbors,
    tenants,
)


class TestStreetBusinesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doors = list(tenants.doors())

    def test_cuts_keep_the_original_floor_and_paving(self):
        self.assertEqual(len(self.doors), 189)
        self.assertEqual(len({h.span.bid for _, h, _ in self.doors}), 65)
        self.assertEqual(sum(h.loft for _, h, _ in self.doors), 3)
        for _, h, _ in self.doors:
            cut = h.slot()
            self.assertLess(cut.head, h.span.z)
            self.assertGreater(cut.head - max(cut.sill), 2.95)
            self.assertGreater(cut.end - cut.start, 3.6)
            self.assertLess(cut.end - cut.start, h.width)
        areas = STRtree([h.floorplan() for _, h, _ in self.doors])
        a, b = areas.query(areas.geometries, predicate="intersects")
        np.testing.assert_array_equal(a, b)
        self.assertEqual(len(a), len(self.doors))

    def test_cannot_cut_unknown_or_excessive_volume(self):
        slot = self.doors[0][1].slot()
        for kw in (
            dict(head=slot.span.z),
            dict(head=float("nan")),
            dict(start=slot.end),
            dict(sill=(-999.0, slot.sill[1])),
            dict(end=slot.span.width),
            dict(span=replace(slot.span, hosts=())),
        ):
            with self.subTest(kw=kw):
                with self.assertRaises(ValueError):
                    replace(slot, **kw)

    def test_addresses_stable_across_enumeration(self):
        _, rooms = addresses.lots()
        homes = addresses.homes(reversed(rooms))

        def keys(seq):
            return sorted((h.span.bid, h.span.edge, h.seed, h.a, h.b) for h in seq)

        self.assertEqual(keys(homes), keys(h for _, h, _ in self.doors))
        self.assertEqual(len({key for key, _, _ in self.doors}), len(self.doors))

    def test_real_opposite_counter_positions_and_independent_queue(self):
        activity = []
        for i, (key, h, v) in enumerate(self.doors):
            paths = tenants.floorplan(h)
            place = tenants.activity(key, h, v, paths, i)
            self.assertEqual(place["walk"], i)
            self.assertEqual(place["block"], h.span.bid)
            self.assertEqual(place["district"], h.span.zone)
            activity.append(place)
            front, staff, *other = place["slots"]
            np.testing.assert_allclose(front["point"], paths["counter"][-1])
            np.testing.assert_allclose(staff["point"], paths["staff"][-1])
            np.testing.assert_allclose(front["facing"], -np.asarray(staff["facing"]))
            self.assertGreater(dist(front["point"], staff["point"]), 1.25)
            if other:
                self.assertEqual(other[0]["use"], "queue")
                self.assertGreater(dist(front["point"], other[0]["point"]), 0.72)
            self.assertGreater(place["day"], 0.0)
            self.assertGreater(place["night"], 0.0)
            self.assertLessEqual(place["night"], place["day"])
        self.assertEqual(len(Counter(p["kind"] for p in activity)), 8)
        self.assertEqual(sum(len(p["slots"]) for p in activity), 508)

    def test_a_shared_walk_requires_a_real_street_contact(self):
        chain = [(1, 2, "two"), (2, 3, "three"), (5, 4, "dead"), (3, 6, "six")]
        served, paths = neighbors.connected({6: object()}, chain)
        self.assertEqual(served, {1, 2, 3, 6})
        self.assertEqual([tag for _, _, tag in paths], ["six", "three", "two"])
        self.assertEqual(neighbors.connected({}, chain), (set(), []))
