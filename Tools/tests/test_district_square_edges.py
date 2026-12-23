"""Exercise a real seat group, its turning area and its signed branch off a square."""

from types import SimpleNamespace as Row
import unittest
from unittest.mock import patch

import shapely as s

from Tools.sites.city_gen_v2.districts import journeys, square_edges, streetscape
from Tools.sites.city_gen_v2.districts.grounds import Outside
from Tools.sites.city_gen_v2.districts.promenade import Lane, Street
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis


def square():
    paved, empty = s.box(-20, -15, 20, 15), s.Polygon()
    road = Lane("north", "east", ((-12.0, 0.0), (12.0, 0.0)), 4.0, "avenue")
    street = Street(paved, {}, [road], {}, {})
    climate = Row(trade="quay", density=0.75, industry=0.24, wear=0.21, wealth=0.68)
    site = Row(
        bid=1,
        district="quay",
        climate=climate,
        keep_clear=empty,
        entries_used={},
        space=lambda height: paved,
        axis=Axis(0.0, 0.0, 0.0),
        xyz=lambda x, y, z: (x, y, z),
    )
    d = Row(site=site, original=[], hub=s.box(-6.0, -5.0, 6.0, 9.0), span=(6.0, 7.0), heart=s.Point(0.0, 2.0))
    block = Row(street=Row(plane=paved, low=empty), town=Row(fronts=[], stairs=[], entries=[]))
    g = Row(
        block=block,
        d=d,
        street=street,
        estate=paved,
        high=empty,
        street_wall=empty,
        clear=empty,
        fronts=s.box(-6.0, -5.0, 6.0, 3.0),
    )
    return Outside(g, [])


def navigation():
    arrival = Row(node=(0, 0))
    return Row(issues=[], orphans=[], entrances=[arrival], identify=lambda *_: arrival)


class SquareEdges(unittest.TestCase):
    def test_longer_approach_is_measured_to_the_lane_and_split_in_the_export(self):
        out = square()
        (road,) = out.ground.street.links
        with patch.object(square_edges.pavements, "navigate", return_value=navigation()):
            updated = square_edges.fit(out)
            repeat = square_edges.fit(out)
        self.assertFalse(out.details)
        (item,) = updated.details
        self.assertEqual(item, repeat.details[0])
        self.assertTrue(out.ground.d.hub.covers(item.base))
        self.assertTrue(item.base.disjoint(road.pavement))
        self.assertGreater(item.branch.line.length, 3.75)
        point = s.Point(item.branch.path[-1])
        self.assertLess(point.distance(road.line), 1.0e-7)
        main, spur = journeys._graded_routes([road, item.branch])
        self.assertIn(spur[1][-1], main[1][1:-1])
        (place,) = streetscape.activity(updated, 17)
        self.assertEqual(place["walk"], 17)
        self.assertTrue(place["slots"])
        for slot in place["slots"]:
            self.assertEqual(slot["use"], "seat")
            self.assertTrue(item.base.covers(s.Point(slot["point"][:2])))
            self.assertTrue(item.space.covers(s.Point(slot["approach"][:2])))

    def test_blocked_floor_or_disconnected_square_is_unchanged(self):
        for failure in ("ramp", "missing floor", "ceiling", "orphan", "lost seat", "no lane"):
            with self.subTest(failure=failure):
                out, nav = square(), navigation()
                barrier = s.box(-18.0, 1.7, 18.0, 2.1)
                if failure == "ramp":
                    out.ground.block.street.low = barrier
                elif failure == "missing floor":
                    out.ground.block.street.plane = out.ground.estate.difference(barrier)
                elif failure == "ceiling":
                    out.ground.d.site.space = lambda height: out.ground.estate.difference(barrier)
                elif failure == "orphan":
                    nav.orphans.append("upper booth")
                elif failure == "lost seat":
                    nav.identify = lambda *_: Row(node=None)
                else:
                    out.ground.street.links.clear()
                with patch.object(square_edges.pavements, "navigate", return_value=nav):
                    self.assertIs(square_edges.fit(out), out)

    def test_explicit_setback_still_respects_bays_and_minimum_lane_clearance(self):
        out = square()
        (lane,) = out.ground.street.links
        frame = Axis(0.0, 0.0, 0.0)
        mood = square_edges.trade.sample(out.t)
        args = (frame, lane, "coffee", ("square", 1), mood, out.ground.estate, out.ground.estate)
        self.assertIsNone(streetscape._place(*args, [], setback=1.0))
        queue = s.box(-2.0, 1.9, 2.0, 3.1)
        self.assertIsNone(streetscape._place(*args, [queue], setback=6.0))
        distant = streetscape._place(*args, [], setback=6.0)
        self.assertEqual(distant.branch.path[-1], frame.xy(0.0, 0.0))
        self.assertAlmostEqual(distant.axis.y, 6.0)
        self.assertLessEqual(streetscape._place(*args, []).axis.y, 3.75)

    def test_no_end_extension_or_invented_intersection(self):
        out = square()
        out.ground.street.links.extend(
            [
                Lane("a", "b", ((0.0, 1.0), (2.0, 1.0)), 3.0, "avenue"),
                Lane("a", "c", ((-5.0, 2.0), (5.0, 2.0)), 3.0, "sill"),
            ]
        )
        claims = list(square_edges._anchors(out, (13.0, 4.0)))
        self.assertTrue(claims)
        for link, frame, _ in claims:
            self.assertEqual(link.source, "north")
            self.assertLess(link.line.distance(s.Point(frame.x, frame.y)), 1.0e-7)
            self.assertLessEqual(frame.x, 12.0 - 1.28 + 0.000001)
