"""Append measured lower shops and an ordinary lot stair after a tower release."""
from __future__ import annotations

from math import dist
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from Tools.qa import meridian_arcades as arcades, meridian_routes
from Tools.sites.city_gen_v2.districts import pedestrian
from Tools.sites.city_gen_v2.districts.legacy_links import live
from Tools.sites.city_gen_v2.districts.lower_city import register, tenants
from Tools.sites.city_gen_v2.districts.rowhouse import lookout
from Tools.tests import test_meridian_atlas_arcades as fixtures


class AtlasAnnexes(TestCase):
    def setUp(self):
        f = self.f = fixtures.AtlasArcades()
        f.setUp()
        # A stair returns to the first existing portal of the ordinary lot.
        f.layout['walks'].append([10, 15, 0, -2, 1, 0, 0, 0])
        f.traffic['paths'].append(19)
        f.traffic['stops'].append(19)
        graph = f.layout['walkways'] = pedestrian.graph(f.layout, f.traffic)
        graph['approaches'] = []
        dest = sum(len(row)-1 for row in graph['points'] if row[0] < 19)
        self.stairs = dict(first=19, summary=dict(signed=1), sites=[
            dict(anchor=0, row=42, bid=10, source=[1, 0, 10, 15], walk=19, destination=dest,
                 length_m=2.236, view=dict(eye=[0, -2, 2.64]))])
        self.enterContext(patch.object(lookout, 'buildings', return_value=[(42, 10, None)]))

        # Use the production appointment generator, both clerk paths, and a
        # real gallery. Only the street contact and outside apron are fixtures.
        all_houses = list(tenants.doors())
        homes = next([a, b] for a, b in zip(all_houses, all_houses[1:])
                     if a[1].loft and not b[1].loft and a[1].span.bid == b[1].span.bid and a[1].span.edge == b[1].span.edge)
        self.enterContext(patch.object(tenants, 'doors', return_value=homes))
        self.enterContext(patch.object(live, 'old_nodes', return_value=set()))
        self.bid = homes[0][1].span.bid
        doors, stores = [], []
        for i, (key, h, v) in enumerate(homes):
            body = tenants.floorplan(h)
            toe = np.round(h.xy(0, -1.18), 5)
            for name in ('counter', 'gallery'):
                if name in body:
                    body[name] = np.vstack((toe, body[name]))
            stores.append((key, h, v, body))
            doors.append(dict(address=i, key=key, bid=self.bid, shop=v.trade,
                              opening=toe.tolist(), edge=h.span.edge, loft=h.loft, depth=h.depth,
                              counter=body['counter'][-1].tolist(), signed=True, direct=not i))
        self.sill = tuple(stores[0][3]['counter'][2])
        a, b = [row['opening'] for row in doors]
        contacts = {0: (np.array([a, [0, 0, 0]]), False)}
        paths = [(0, 1, np.array([a, b]))]
        register.append(f.layout, f.traffic, stores, contacts, paths)
        slots = sum(len(p['slots']) for p in f.layout['activity']['places'][-2:])
        self.lower = dict(first=20, doors=doors, pavements=[[0, 1, round(dist(a, b), 2)]],
                          summary=dict(active=2, places=2, walks=7, active_slots=slots,
                                       public_contacts=dict(quarter=1)))

    def draw(self):
        f = self.f
        x = arcades.index(f.layout, f.traffic, f.streets, f.arcades, f.terraces, [fixtures.Host()],
                          lookouts=self.stairs, lower=self.lower)
        arcades._shops(x, f.layout, [fixtures.Host()])
        links = [dict(a=20, b=10, centres=[[0, -4]])]
        return x, meridian_routes.visitor_map(f.layout, f.blocks, f.verified, links, x, f.traffic)

    def test_two_street_fronts_and_new_stop_on_original_block(self):
        extra, result = self.draw()
        self.assertEqual(extra.supplements, 1)
        self.assertEqual(extra.fronts[self.bid][0][1], self.sill)
        self.assertNotEqual(self.sill, tuple(self.lower['doors'][0]['opening']))
        self.assertEqual(extra.public[self.bid], list(range(20, 27)))
        stops = {row[0]: row for row in result['stops']}
        self.assertEqual(stops[self.stairs['sites'][0]['destination']][1:4],
                         [10, 'Lantern lookout', 'lookout'])
        self.assertEqual([stops[i][3:] for i in result['thresholds'][self.bid]],
                         [['counter', 0], ['counter', 1]])
        self.assertEqual([r[3] for r in stops.values() if r[1] == self.bid].count('upper'), 1)
        self.assertGreater(len(result['stairs']), 2)

    def test_municipal_pavement_requires_an_actual_live_portal(self):
        f = self.f
        f.layout['walks'][20][2:5] = [90, 7, 4]
        f.traffic['retained'].append(20)
        f.traffic['live_portals'].append(20)
        self.lower['summary']['public_contacts'] = dict(municipal=1)
        f.layout['walkways'] = pedestrian.graph(f.layout, f.traffic)
        with self.assertRaisesRegex(ValueError, 'contact'):
            self.draw()
        with patch.object(live, 'old_nodes', return_value={(90, 7, 4)}):
            extra, result = self.draw()
        self.assertIn(20, extra.gates)
        self.assertTrue(any(r[1] == self.bid and r[3] == 'gate' for r in result['stops']))

    def test_stale_or_absent_surveys(self):
        for problem, change in (
            ('Lantern', lambda: self.stairs['sites'][0].update(source=[1, 1, 10, 15])),
            ('pavement', lambda: self.lower['pavements'][0].__setitem__(2, 0.1)),
            ('appointment', lambda: self.f.layout['activity']['places'][-1].update(walk=23)),
            ('contact', lambda: self.lower['doors'][0].update(opening=[0, 0, 0])),
            ('Unassigned', lambda: setattr(self, 'lower', None)),
        ):
            with self.subTest(problem=problem):
                with self.assertRaisesRegex(ValueError, problem):
                    change()
                    self.draw()
                self.doCleanups()
                self.setUp()
