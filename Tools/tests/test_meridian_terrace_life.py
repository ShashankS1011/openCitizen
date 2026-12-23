"""Guest turns, cushion support and walk identity on the high street terraces."""

from dataclasses import replace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import street_trade, terrace_life as terrace
from Tools.sites.city_gen_v2.districts.terrace_life import choose, seats, shade, tables
from Tools.sites.city_gen_v2.quarters.plan import Axis


def make_bay(role="coffee", angle=22.2):
    climate = street_trade.Character("night", 0.28, 0.82, 0.84, 0.09, 0.91)
    return tables.Bay(
        712, 5, 8, Axis(93.0, -205.0, angle), 12.08, role, "neon_underworld", climate
    )


def entry(q):
    return seats.local(q, 0.0, -6.0)


class TowerTerraces(unittest.TestCase):
    def test_all_finishes_support_every_seat_and_clear_the_sitting_motion(self):
        for role in seats.ADVANCE:
            for finish in ("pearl", "wharf", "dusk", "garden"):
                with self.subTest(role=role, finish=finish):
                    seats.proof(shade.model(role, finish), role)

    def test_approach_faces_the_other_chair_and_follows_the_street_turn(self):
        for angle in (0.0, 17.0, 90.0, 187.5):
            q = make_bay(angle=angle)
            left, right = seats.slots(q)
            along = np.subtract(right["point"], left["point"])
            unit = along / np.linalg.norm(along)
            for place, heading in ((left, unit), (right, -unit)):
                np.testing.assert_allclose(place["facing"], heading, atol=0.00001)
                self.assertGreater(
                    np.linalg.norm(np.subtract(place["point"], place["approach"])), 1.0
                )
                self.assertEqual(place["seat_height"], 0.46)
                self.assertEqual(place["approach"][2], q.z)

    def test_no_backdoor_or_storey_jump_and_no_seat_as_public_target(self):
        q = make_bay()
        nearby = [
            entry(q),
            seats.local(q, 0.0, 4.0),
            seats.local(q, 0.01, -1.31),
            (*entry(q)[:2], q.z - 0.25),
            seats.local(q, 0.0, -36.0),
        ]
        ((_, paths),) = choose.links(q, nearby)
        self.assertEqual(len(paths), 2)
        self.assertEqual([list(path[-1]) for path in paths], [list(entry(q))] * 2)
        walks, places, labels = terrace.stage(
            dict(walks=[[0, 0]]),
            [choose.Setting(q, paths), choose.Setting(make_bay("garden"), [])],
        )
        self.assertEqual(len(places), 1)
        self.assertEqual(len(walks), 2)
        (place,) = places
        self.assertEqual(place["id"], "712/terrace/5-8")
        self.assertEqual(place["walk"], 1)
        self.assertEqual(len(labels[712]), 2)
        for row, slot in zip(walks, place["slots"], strict=True):
            self.assertEqual(row[:2], [712, 15])
            self.assertEqual(row[2:5], slot["approach"])
            self.assertNotEqual(row[2:5], slot["point"])
        with self.assertRaisesRegex(ValueError, "Wrong side"):
            terrace.stage(dict(walks=[]), [choose.Setting(q, paths[::-1])])
        with self.assertRaises(ValueError):
            terrace.stage(dict(walks=[]), [choose.Setting(q, paths[:-1])])

    def test_existing_entrances_and_tables_cannot_be_overwritten(self):
        q = make_bay("bench")
        ((_, paths),) = choose.links(q, [entry(q)])
        data = dict(
            walks=[[q.bid, 15, *entry(q), *seats.local(q, 2.0, -6.0)]],
            activity=dict(places=[]),
            walkways=dict(points=[[0, 0]], portals=[], doors=[], upper=[]),
        )
        routes = dict(paths=[0], stops=[])
        walks, places, _ = terrace.stage(data, [choose.Setting(q, paths)])
        bad = [row[:-1] + [row[-1] + 0.01] for row in walks]
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            terrace.commit(data, routes, bad, places)
        with self.assertRaisesRegex(ValueError, "Repeated"):
            terrace.commit(data, routes, walks, places + places)
        with patch.object(
            terrace.verify,
            "graph",
            return_value=dict(data["walkways"], doors=["moved"]),
        ):
            with self.assertRaisesRegex(ValueError, "public entrance moved"):
                terrace.commit(data, routes, walks, places)
        self.assertEqual(len(data["walks"]), 1)
        self.assertEqual(routes, dict(paths=[0], stops=[]))

    def test_part_identity_tracks_finish_and_pose(self):
        a = make_bay()
        b = replace(
            a,
            zone="grand_starport",
            mood=street_trade.Character("business", 0.93, 0.2, 0.1, 0.12, 0.28),
        )
        parts, poses, descriptions = terrace.compose(
            [choose.Setting(q, []) for q in (a, b)]
        )
        self.assertEqual({d["finish"] for d in descriptions}, {"pearl", "dusk"})
        self.assertEqual(len(parts), 2)
        data = dict(
            block_part_ids=list(parts),
            instances=[[i, 0, *p] for i, (_, p) in enumerate(poses)],
        )
        terrace._matches(data, 0, poses)
        data["instances"][1][-1] += 0.18
        with self.assertRaisesRegex(ValueError, "Changed terrace fitting"):
            terrace._matches(data, 0, poses)


if __name__ == "__main__":
    unittest.main()
