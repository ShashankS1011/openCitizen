"""Check adapted original concourses against the published pedestrian graph."""
from unittest import TestCase
from unittest.mock import patch

from Tools.qa import meridian_arcades, meridian_landmarks, meridian_routes
from Tools.sites.city_gen_v2.districts import pedestrian


class Tower:
    bid, address = 701, 176
    pose = [7.69, 3, 1, 0]

    def portals(self):
        return [(4, 2), (6, 2), (9, 2), (8, 2)]

    def xyz(self, x, y):
        return x, y, 1

    def placements(self):
        return [['tn50_apothecary', self.pose]]


class Calyx(TestCase):
    def setUp(self):
        # Both approaches start at the same signed junction, not a gate.
        # A concourse of the original city precedes the ordinary block.
        spine = [4, 1, 1, 4.4, 1, 1.16, 4.8, 1, 1, 6, 1, 1, 8, 1, 1]
        rows = [
            [701, 10, *spine],
            [7, 15, 0, 0, 0, 1, 0, 0],
            [20, 14, 1, 0, 0, 2, 0, 0],
            [701, 15, 1, 0, 0, 2, 1, .03, 3, 1, 1, 4, 1, 1],
            [701, 15, 1, 0, 0, 2, -1, 0, 3, -1, 1, 8, 1, 1],
            [701, 15, 4, 2, 1, 4, 1, 1],
            [701, 15, 6, 2, 1, 6, 1, 1],
            [701, 15, 8, 2, 1, 8, 1, 1],
            [701, 15, *spine],
            [701, 15, 4, 2, 1, 6, 2, 1, 8, 2, 1],
            [701, 14, 6, 2, 1, 7, 3, 1, 7, 4, 1],
            [701, 4, 7, 3, 1, 7, 5, 1],
            [701, 15, 5, 3, 1, 6, 2, 1],
        ]
        places = [
            dict(id='701/arcade/176/0', block=701, walk=10, kind='counter',
                 slots=[dict(use='customer', approach=rows[10][-3:])]),
            dict(id='701/arcade/176/loggia/3', block=701, walk=12, kind='waiting',
                 slots=[dict(use='seat', approach=rows[12][2:5])]),
        ]
        self.layout = dict(walks=rows, sections=[7, 701], counters=[[11, 'tn50_apothecary']],
                           block_part_ids=['tn50_apothecary'], instances=[[0, 0, *Tower.pose]],
                           activity=dict(places=places), street_links=[])
        self.traffic = dict(version=1, paths=[*range(1, 11), 12], splits=[], stops=[12], gates=[1],
                            retained=[5, 6, 7], live_portals=[1], doors=[10], market=[])
        self.streets = dict(first=2, blocks=[], streets=[], doors=[], checked={},
                            summary=dict(walks=1, entrances=0, links=0))
        self.shops = dict(summary=dict(hosts=1, walks=4, counters=1, places=2, slots=dict(customer=1, seat=1)),
                          labels=[[9, 176, 'arcade 176'], [10, 176, '176.0 tn50_apothecary booth'],
                                  [11, 176, 'tn50_apothecary at counter'], [12, 176, '176 loggia 3.1']])
        self.block = dict(bid=701, knots=5, segments=4, dropped=0, courses=[8],
                          streets=[dict(walk=3, stair=0, existing=False), dict(walk=4, stair=1, existing=False)],
                          entrances=[dict(address=176, doors=[[0, 5], [1, 6], [3, 7]])])
        access = [dict(block_id=701, pavement=[2, y, 0], terrace=[3, y, 1]) for y in (1, -1)]
        self.enterContext(patch.object(meridian_landmarks, '_access', return_value=access))

    def draw(self):
        report = dict(blocks=[self.block], shops=self.shops)
        self.layout['walkways'] = pedestrian.graph(self.layout, self.traffic)
        empty = dict(labels=[], summary=dict(walks=0, counters=0, places=0))
        extra = meridian_arcades.index(self.layout, self.traffic, self.streets, empty, dict(summary={}), [],
                                       ordinary={7}, landmarks=report, landmark_hosts=[Tower()])
        meridian_arcades._shops(extra, self.layout, [Tower()])
        checked = {7: dict(ok=True, usable_walks=[0], labels=['entrance 1'], doors=[])}
        result = meridian_routes.visitor_map(self.layout, [dict(bid=7, z=0)], checked, [], extra, self.traffic)
        return extra, result

    def test_shared_pavement_two_flights_three_real_mouths(self):
        extra, result = self.draw()
        self.assertEqual(extra.public[701], [*range(3, 11), 12])
        first, second = result['landings'][701]
        self.assertEqual(first[:2], second[:2])
        self.assertEqual(first[0], 7)
        self.assertNotEqual(first[2], second[2])
        self.assertEqual(len(result['stairs']), 4)  # two street flights and two curved treads
        stops = {s[0]: s[2] for s in result['stops']}
        self.assertEqual([stops[k] for k in result['thresholds'][701]], [
            'Tower 176 · lobby 1', 'Tower 176 · lobby 2', 'Tower 176 · lobby 4',
            'Tidegarden pharmacy · T176 · bay 1'])
        self.assertIn('Waiting area · T176 · 4', stops.values())
        self.assertNotIn('Tower 176 · lobby 3', stops.values())

    def test_stale_stair_or_concourse(self):
        self.block['streets'][0]['stair'] = 1
        with self.assertRaisesRegex(ValueError, 'stair contact'):
            self.draw()
        self.block['streets'][0]['stair'] = 0
        self.layout['walks'][0][5] += .01
        with self.assertRaisesRegex(ValueError, 'concourse edge'):
            self.draw()

    def test_reject_unregistered_join_or_lobby(self):
        self.layout['walks'][3][2] += .01
        with self.assertRaisesRegex(ValueError, 'Disconnected landmark stair'):
            self.draw()
        self.layout['walks'][3][2] = 1
        self.block['entrances'][0]['doors'][2][0] = 2
        with self.assertRaisesRegex(ValueError, 'lobby mouth'):
            self.draw()

    def test_mismatched_lease_receipt(self):
        self.shops['labels'][1][2] = '176.9 tn50_apothecary booth'
        with self.assertRaisesRegex(ValueError, 'shop bay'):
            self.draw()
        self.shops['summary']['slots']['seat'] = 2
        with self.assertRaisesRegex(ValueError, 'landmark appointments'):
            self.draw()


class LandmarkSection(TestCase):
    def test_signed_wall_at_world_pose_and_retired_envelope(self):
        from hashlib import sha256
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        import numpy as np
        import shapely as s
        from Tools.sites.city_gen_v2.chunk_mesh import _GLB
        from Tools.sites.city_gen_v2.urban_blocks.kit import MANIFEST

        work = Path(self.enterContext(TemporaryDirectory()))
        source = work/'meridian_works'
        source.mkdir()
        pose = [3, 4, 1, 90]
        faces = np.asarray([[[0., 0., 0.], [2., 0., 0.], [0., 0., 3.]]])
        proxy = _GLB('wall_c')
        proxy.primitive(faces, None)
        path = source/'wall_c.glb'
        proxy.write(path)
        visual = source/'wall.glb'
        visual.write_bytes(b'visible')
        part = dict(id='wall', collision_triangles=1, signature=sha256(visual.read_bytes()+path.read_bytes()).hexdigest())
        assembly = dict(block=701, placements=[['wall', pose]])
        raw = json.dumps(dict(parts=[part], assemblies=[assembly])).encode()
        (source/MANIFEST).write_bytes(raw)
        layout = dict(works=sha256(raw).hexdigest(), renewal=dict(
            groups=[[701, 177]], rows=[[177, 'old', 0, 0, 1, 1, 0, 0]]))
        poses = {('wall', tuple(pose))}
        catalog = {'old': {'1.75': [(0, 0), (1, 0), (0, 1)]}}

        def section():
            return meridian_landmarks.section(work, layout, 701, poses, s.box(0, 0, 10, 10), 1, catalog)

        current, old = section()
        self.assertTrue(current.covers(s.Point(3., 4.5)))
        self.assertFalse(current.covers(s.Point(3.5, 4.)))
        self.assertTrue(old.covers(s.Point(1.25, 1.25)))
        path.write_bytes(b'stale')
        with self.assertRaisesRegex(ValueError, 'Changed landmark geometry'):
            section()
        poses.clear()
        with self.assertRaisesRegex(ValueError, 'Missing landmark placement'):
            section()
