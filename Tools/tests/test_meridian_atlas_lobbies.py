"""Inner tower shops and entrances use the original district route range."""
from unittest import TestCase

from Tools.qa import meridian_arcades as arcades, meridian_routes
from Tools.sites.city_gen_v2.districts.podia.banks import USES
from Tools.tests import test_meridian_atlas_arcades as fixtures


class Interior(fixtures.Host):
    address, bid = 53, 10
    pose = [1-USES['nl41_optic'][2], 0, 0, 0]

    def placements(self):
        return [('nl41_optic', self.pose)]

    def portals(self):
        return [(0, 0), (12, 0)]


class AtlasLobbies(TestCase):
    def setUp(self):
        f = self.f = fixtures.AtlasArcades()
        f.setUp()
        f.labels[0] = 'threshold tower53.0'
        f.layout['block_part_ids'].append('nl41_optic')
        f.layout['instances'].append([1, 0, *Interior.pose])
        f.places.append(dict(id='10/arcade/53/0', block=10, walk=2, kind='counter'))

    def draw(self):
        f = self.f
        extra = arcades.index(f.layout, f.traffic, f.streets, f.arcades, f.terraces, [fixtures.Host()])
        arcades._shops(extra, f.layout, [fixtures.Host(), Interior()], internal=True)
        arcades._lobbies(extra, f.layout, f.blocks, f.verified, f.traffic)
        return meridian_routes.visitor_map(f.layout, f.blocks, f.verified,
                                           [dict(a=20, b=10, centres=[[0, -4]])], extra, f.traffic)

    def test_only_fitted_lobby_is_public(self):
        result = self.draw()
        signed = {s[0]: s[2] for s in result['stops']}
        self.assertEqual([signed[n] for n in result['thresholds'][10]],
                         ['Optical workshop · T53', 'High street · Zenith charts', 'Tower 53 · lobby 1'])
        self.assertNotIn('Tower 53 · lobby 2', signed.values())

    def test_unfitted_mouth_is_not_a_street(self):
        self.f.labels[0] = 'threshold tower53.1'
        with self.assertRaisesRegex(ValueError, 'Changed tower lobby'):
            self.draw()
