"""Exercise the final atlas against an ordinary street followed by all three tower commits."""
from __future__ import annotations

from collections import Counter
from hashlib import sha1
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from Tools.qa import meridian_arcades as arcades
from Tools.qa.meridian_districts import game_walk
from Tools.qa.meridian_routes import visitor_map
from Tools.sites.city_gen_v2.districts import pedestrian


class Host:
    address, bid = 42, 20
    pose = [13.69, 0, 0, 0]

    def portals(self):
        return [(11, 0)]

    def xyz(self, x, y):
        return x, y, 0

    def placements(self):
        return [['tn50_apothecary', self.pose]]


class AtlasArcades(TestCase):
    def setUp(self):
        # A legacy room precedes the measured jobs. Its signed sill reappears
        # in walk 11. Only the group 15 tower gate uses a sub-grid kerb point.
        walks = [
            [20, 2, 9, 1, 0, 9, 3, 0],
            [10, 15, 0, 0, 0, 1, 0, 0],
            [10, 14, 1, 0, 0, 2, 0, 0],
            [10, 4, 1, 0, 0, 3, 0, 0],
            [10, 14, 1, 0, 0, 1, 5, 4],
            [10, 16, 1, 5, 4, 1, 6, 4],
            [10, 14, 1, 5, 4, 2, 5, 4],
            [10, 14, 2, 5, 4, 2, 7, 4],
            [10, 14, 2, 5, 4, 2, 4, 4],
            [20, 15, 8, 0, 0, 8.20123456, 0, .02, 9, 0, 0],
            [20, 15, 11, 0, 0, 9, 0, 0],
            [20, 14, 9, 0, 0, 9, 1, 0, 9, 3, 0],
            [20, 14, 8, 0, 0, 0, 0, 0],
            [20, 15, 11, 0, 0, 12, 0, 0],
            [20, 14, 12, 0, 0, 13, 0, 0, 13, 1, 0],
            [20, 4, 13, 0, 0, 13, 2, 0],
            [20, 15, 12, 1, 0, 12, 0, 0],
            [20, 15, 10, 1, 0, 9, 0, 0],
            [20, 15, 10, 2, 0, 9, 0, 0],
        ]
        self.blocks = [dict(bid=10, z=0)]
        self.labels = ['entrance 1', 'wing0 nl41_optic booth', 'nl41_optic at counter',
                       'high street 0 rise1', 'high street 0 tn50_chart chart',
                       *(f'gallery rest 1-0 branch {i}' for i in range(3))]
        self.doors = [dict(status='usable', point=[1, 0, 0], clear_walks=[1, 2]),
                      dict(status='usable', point=[1, 5, 4], clear_walks=[4])]
        self.verified = {10: dict(ok=True, usable_walks=list(range(8)), labels=self.labels, doors=self.doors)}
        self.street = dict(a=[20, 4], b=[-1, 1], route=3, centres=[[4, 0, 0]])
        self.streets = dict(first=9, blocks=[20], streets=[self.street], checked=dict(gate=1, room=1),
                            doors=[dict(address=42, bid=20, portals=[0], offered=1)],
                            summary=dict(walks=4, entrances=1, links=1))
        self.arcades = dict(summary=dict(walks=4, counters=1, places=2), labels=[
            [13, 42, 'arcade 42'], [14, 42, '42.0 tn50_apothecary booth'],
            [15, 42, 'tn50_apothecary at counter'], [16, 42, 'visit 42 waiting 0.0']])
        self.terraces = dict(summary=dict(groups=1, seats=2))
        self.traffic = dict(version=1, paths=[1, 2, 9, 10, 11, 12, 13, 14, 16, 17, 18],
                            gates=[1, 9], retained=[10], live_portals=[1], splits=[], galleries=[4, 5, 6, 7, 8],
                            upper=[[5, 1]], doors=[2, 11, 14], market=[], stops=[16, 17, 18])
        self.places = [
            dict(id='10/gallery/1-0', block=10, walk=6, kind='loge',
                 slots=[dict(use='seat', approach=walks[i][-3:]) for i in (7, 8)]),
            dict(id='20/arcade/42/0', block=20, walk=14, kind='counter'),
            dict(id='20/arcade/42/waiting/0', block=20, walk=16, kind='waiting'),
            dict(id='20/terrace/1-4', block=20, walk=17, kind='bench',
                 slots=[dict(use='seat', approach=walks[i][2:5]) for i in (17, 18)])]
        self.layout = dict(walks=walks, sections=[10], activity=dict(places=self.places),
                           block_part_ids=['tn50_apothecary'], instances=[[0, 0, *Host.pose]],
                           street_links=[], counters=[[3, 'nl41_optic'], [15, 'tn50_apothecary']])
        self.layout['walkways'] = pedestrian.graph(self.layout, self.traffic)

    def draw(self):
        extra = arcades.index(self.layout, self.traffic, self.streets, self.arcades, self.terraces, [Host()])
        arcades._shops(extra, self.layout, [Host()])
        links = [dict(a=20, b=10, centres=[[0, -4]])]
        return visitor_map(self.layout, self.blocks, self.verified, links, extra, self.traffic)

    def test_public_walks_and_distinct_appointments(self):
        result = self.draw()
        stops = {row[0]: row[1:] for row in result['stops']}
        self.assertEqual(Counter(row[2] for row in stops.values()), dict(
            gate=2, upper=1, counter=2, room=1, lobby=1, square=3, lookout=2))
        self.assertEqual(result['crossings'][0][2:], [20, 10, 1])
        self.assertEqual(len(result['stairs']), 1)
        self.assertEqual([stops[i][2] for i in result['thresholds'][10]], ['counter', 'upper'])
        self.assertEqual([stops[i][2] for i in result['thresholds'][20]], ['lobby', 'counter', 'room'])
        self.assertEqual(Counter((s[0], s[3]) for s in stops.values() if len(s)>3 and s[3] >= 0),
                         {(10, 0): 2, (20, 0): 1, (20, 1): 1, (20, 2): 2})
        self.assertNotIn('Shop counter', [s[1] for s in stops.values()])

    def test_lower_arcade_counter_is_not_a_tower_lease(self):
        self.places.append(dict(id='10/arcade/ceramics', block=10, walk=2, kind='counter'))
        extra = arcades.index(self.layout, self.traffic, self.streets, self.arcades, self.terraces, [Host()])
        arcades._shops(extra, self.layout, [Host()])
        self.assertEqual(set(extra.shops), {20})
        self.assertEqual(len(extra.shops[20]), 1)

    def test_signed_customer_approach_beyond_shared_landing(self):
        stop = dict(use='customer', approach=[1, 6, 4])
        self.places.append(dict(id='10/arcade/chart', block=10, walk=4, kind='counter', slots=[stop]))
        shops = [s for s in self.draw()['stops'] if s[1] == 10 and s[3] == 'upper']
        self.assertEqual(len(shops), 1)
        self.assertEqual(shops[0][-1], 1)
        stop['approach'] = [1, 5, 4]
        with self.assertRaisesRegex(ValueError, "Broken connection"):
            self.draw()

    def test_existing_tower_inside_ordinary_job_keeps_its_booth(self):
        self.places.append(dict(id='10/arcade/295/0', block=10, walk=2, kind='counter'))
        shops = [s for s in self.draw()['stops'] if s[1] == 10 and s[3] == 'counter']
        self.assertEqual([s[-1] for s in shops], [1])

    def test_two_covered_seats_share_an_appointment(self):
        self.labels[6:] = ['arcade seat seat 0', 'arcade seat seat 1']
        self.places[0].update(id='10/arcade/seat', walk=7)
        seats = [s for s in self.draw()['stops'] if s[1] == 10 and s[3] == 'square']
        self.assertEqual([s[-1] for s in seats], [0, 0])
        self.assertNotEqual(seats[0][0], seats[1][0])
        self.labels[7] = 'arcade stall staff 1'
        with self.assertRaisesRegex(ValueError, 'Changed arcade branch'):
            self.draw()

    def test_two_mouths_of_a_through_room(self):
        self.layout['walks'][11].extend([9, 4, 0])
        self.traffic['doors'].remove(11)
        self.streets['checked'].update(through=1, room=0)
        self.layout['walkways'] = pedestrian.graph(self.layout, self.traffic)
        result = self.draw()
        self.assertEqual(len(result['thresholds'][20]), 4)
        self.assertEqual(sum(row[2] == 'Courtyard passage' for row in result['stops']), 2)

    def test_reject_changed_inputs(self):
        for message, change in [
            ('graph', lambda: self.layout['walkways']['edges'].pop()),
            ('arcade walk', lambda: self.arcades['labels'][0].__setitem__(1, 99)),
            ('counter probe', lambda: self.arcades['labels'][2].__setitem__(2, 'other counter')),
            ('landing', lambda: self.street.update(b=[-1, 9])),
            ('original sill', lambda: self.layout['walks'][0].__setitem__(2, 8)),
            ('seat approach', lambda: self.places[-1]['slots'][1].update(approach=[11, 2, 0])),
            ('gallery branch', lambda: self.places[0]['slots'][0].update(approach=[2, 5, 4])),
            ('shop entrance', lambda: self.layout['instances'][0].__setitem__(2, 13.7)),
            ('precision', lambda: self.layout['walks'][9].__setitem__(7, .020001)),
            ('doorway', lambda: self.doors[1].update(clear_walks=[3])),
        ]:
            with self.subTest(reason=message):
                self.setUp()
                change()
                with self.assertRaisesRegex(ValueError, message):
                    self.draw()

    def test_filtered_sweep_and_whole_city_doors(self):
        with TemporaryDirectory() as folder:
            work = Path(folder)
            layout = work/'layout.json'
            layout.write_text(json.dumps(self.layout))
            fields = dict(layout=sha1(layout.read_bytes()).hexdigest(), quarter_ok=1, level=3, mismatch=0,
                          nulls=0, street_access=1, requested_blocks=1, walked_blocks=1, route_count=8,
                          sweeps_blocked=0, steps_lost=0, zero_steps=0, unreachable=0, floor_samples=43,
                          connected_gates=1, visits=2, upper_access='1/1', door_access='3/3', counters=1)
            for change in ({}, {'counters': 3}, {'door_access': '1/1'}, {'upper_access': '0/1'}):
                note = ' '.join(f'{k}={v}' for k, v in {**fields, **change}.items())
                views = [dict(skipped=False, frames=8, note=note)]
                (work/'auto_qa_metrics.json').write_text(json.dumps(dict(suite='district_blocks', views=views)))
                if change:
                    with self.assertRaises(ValueError):
                        game_walk(work, layout, 1, 8, ordinary={10})
                else:
                    self.assertEqual(game_walk(work, layout, 1, 8, ordinary={10})['doors'], 3)
