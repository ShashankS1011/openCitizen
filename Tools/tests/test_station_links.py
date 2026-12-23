"""Retained rail arrivals keep their real flight, same-side street and gate."""

from copy import deepcopy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import station_access as access, station_links as links
from Tools.sites.city_gen_v2.quarters import renewal, survey


class StationLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = survey.load()
        cls.world = json.loads(survey.GEOMETRY.read_bytes())
        cls.doors = {
            d["building_id"]: d
            for d in json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
            if d["part_id"] in links.AISLES
        }

    def entrances(self, *ids, source=None, removed=(), registered=()):
        return dict(
            links.entrances(
                source or self.source, self.world, [self.doors[i] for i in ids], removed, registered
            )
        )

    def test_registered_transfer_to_real_street_without_a_lot_id_rule(self):
        entrances = self.entrances(12170, 12182, 12198, 12180, 12168)
        # Measured gate ends from the waterfront, docks and outer sorting
        # district. Renumbering receivers must not change their catchments.
        gates = {
            (1, 0): np.array([[2042.541, 883.537, 34.753], [2044.005, 883.849, 34.781]]),
            (2, 0): np.array([[2022.251, 150.494, 9.729], [2022.761, 148.094, 8.781]]),
            (3, 0): np.array([[413.44, 1800.365, 38.574], [416.528, 1800.365, 37.281]]),
        }
        choices = list(links.streets(self.world, gates, list(entrances.items())))
        self.assertEqual(
            {l: k for l, _, k, *_ in choices},
            {
                "existing door12170": (1, 0),
                "existing door12182": (2, 0),
                "existing door12198": (3, 0),
            },
        )
        for label, walk, k, ordinary, kerb, _ in choices:
            self.assertGreater(len(ordinary), 1)
            self.assertGreater(len(kerb), 1)
            self.assertIn(
                walk[0].tolist(), [t["arrival"] for t in self.source["high_line"]["transfers"]]
            )
            raw = np.array(self.doors[int(label[13:])]["route_to_pavement"])
            np.testing.assert_array_equal(walk[-3], raw[0])
            np.testing.assert_allclose(np.linalg.norm(walk[-2:, :2] - raw[1:, :2], axis=1), 0.025)
        # In the transfer terminal the train lies across the diagonal.
        terminal = entrances["existing door12170"]
        np.testing.assert_array_equal(terminal[-4], self.doors[12170]["door_world_xyz"])
        self.assertGreater(sum(np.linalg.norm(np.diff(terminal[:-3], axis=0), axis=1)), 26.0)

    def test_no_duplicate_stair_or_ghost_station(self):
        self.assertFalse(self.entrances(12182, registered={"existing door12182"}))
        self.assertFalse(self.entrances(12182, registered={"existing flight37"}))
        self.assertFalse(self.entrances(12182, removed={12215}))
        source = dict(self.source)
        source["high_line"] = deepcopy(self.source["high_line"])
        target = next(t for t in source["high_line"]["transfers"] if t["to"] == "foundry_docks")
        target["arrival"][1] += 0.01
        self.assertFalse(self.entrances(12182, source=source))
        # Matching a nearby entrance does not substitute for this stair.
        row = deepcopy(self.doors[12182])
        row["route_to_pavement"][2][0] += 0.04
        self.assertFalse(list(links.entrances(self.source, self.world, [row], (), ())))

    def test_stop_must_land_on_this_half_road_and_deck(self):
        arm = SimpleNamespace(
            curb=lambda t: (10.0 * t, 0.0, 3.0), outside=lambda t: (10.0 * t, 3.8, 3.0)
        )
        plan = SimpleNamespace(strips=[(arm, [])])
        self.assertIsNotNone(links._anchor(plan, np.array([3.0, -0.6, 2.84])))
        for q in ([3.0, 0.0, 4.2], [3.0, -5.4, 2.84], [3.0, 6.2, 3.0], [-1.0, 1.0, 3.0]):
            self.assertIsNone(links._anchor(plan, np.array(q)))

    def test_reuse_only_the_approach_to_a_built_shoulder(self):
        gate = np.array([[0.0, 0.0, 0.0], [-1.0, 0.0, 0.0]])
        kerb = np.array([[12.0, 3.0, 0.1], [11.0, 2.0, 0.1], [5.0, 1.0, 0.1], [0.2, 1.0, 0.1]])
        path = np.vstack((gate[::-1], [0.3, 1.0, 0.0], [11.0, 1.0, 0.04], [11.0, 9.0, 0.04]))
        job = dict(labels=["crossing 8/0 to 9/2"], walks=[[8, 18, *path.ravel()]], placements=[])
        self.assertFalse(list(access._prefixes(job, (8, 0), gate, kerb)))
        job["placements"].append(["ub49_lot8_curb", [11.0, 1.0, 0.0, 0.0]])
        (prefix,) = access._prefixes(job, (8, 0), gate, kerb)
        np.testing.assert_array_equal(prefix, path[-2:0:-1])
        self.assertFalse(list(access._prefixes(job, (8, 1), gate, kerb)))

    def test_do_not_walk_in_through_lanes_or_across_a_service_loop(self):
        traffic = SimpleNamespace(
            streets=[dict(width_m=12.0)],
            axes=s.STRtree([s.LineString([(0, 0), (20, 0)])]),
            routes=[],
        )
        route = s.LineString([(4.0, 6.0), (9.0, 6.0)])
        self.assertTrue(access.outside_traffic(traffic, route))
        self.assertFalse(access.outside_traffic(traffic, s.LineString([(4.0, 3.0), (9.0, 3.0)])))
        traffic.routes = [np.array([[0.0, 6.0], [0.0, 15.0], [16.0, 15.0], [16.0, 6.0]])]
        self.assertFalse(access.outside_traffic(traffic, route))

    def test_no_unverified_fallback_at_a_blocked_gate(self):
        end = (3, 0)
        station = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
        gate = np.array([[5.0, 0.0, 0.0], [6.0, 0.0, 0.0]])
        lane = np.array([[3.0, 0.0, 0.0], [4.0, 0.0, 0.0]])
        paths = [("existing door1", station, end, lane, None, object())]

        def blocked(*_):
            raise ValueError("Unsupported approach")

        with patch.object(
            access, "Traffic", return_value=SimpleNamespace(axes=s.STRtree([]), routes=[])
        ), patch.object(access.survey, "load", return_value=dict(lanes=[])):
            with self.assertRaisesRegex(ValueError, "Unsupported approach"):
                list(access.extend(None, {}, [dict(bid=3)], {end: gate}, paths, blocked))
