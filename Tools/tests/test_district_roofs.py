from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, roofscape, rooftops
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio


def slab(x0, y0, x1, y1, z):
    a, b, c, d = (x0,y0,z), (x1,y0,z), (x1,y1,z), (x0,y1,z)
    return [[a,b,c],[a,c,d]]


class Roofs(TestCase):
    def test_render_and_collision_fit_their_mounting_envelope(self):
        for style in roofscape.STYLES:
            for size, (w, d) in enumerate(roofscape.SIZES):
                with self.subTest(style=style, size=size):
                    m = studio()
                    rooftops.build(m,style,size)
                    groups = m.mesh.triangles()
                    for physical in (True, False):
                        triangles = np.concatenate([t for (slot,solid), t in groups.items()
                                                    if (solid if physical else slot>=0)])
                        self.assertTrue(np.isfinite(triangles).all())
                        self.assertTrue((np.abs(triangles[:,:,:2]) <= [w/2,d/2]).all())
                        height = triangles[:,:,2]
                        self.assertGreater(height.max(), 1.)
                        self.assertLess(height.max(), 2.)
                        # The base collision overlaps the old roof by half a
                        # millimetre. The visible isolators sit exactly on it.
                        self.assertAlmostEqual(height.min(), -.0005 if physical else 0., places=4)

    def test_raised_hatch_between_supports_remains_accessible(self):
        # The four corners all stand on the main roof. A corner-only test
        # would straddle the existing stairwell.
        slab_with_hatch = slab(0.,0.,22.,17.,12.) + slab(10.,7.,12.,10.,13.)
        sections = list(roofscape.landings(np.array(slab_with_hatch)))
        self.assertEqual(len(sections), 1)
        z, floor = sections[0]
        self.assertEqual(z, 12.)
        seat = roofscape.mount(floor,z)
        self.assertIsNotNone(seat)
        self.assertTrue(floor.covers(seat.footprint(.45)))
        self.assertFalse(seat.footprint().intersects(s.box(10.,7.,12.,10.)))
        self.assertIsNone(roofscape.mount(s.box(0,0,7,4.9),z))

    def test_underside_platforms_and_internal_floors_are_excluded(self):
        for triangles in (np.array(slab(0,0,18,18,5.))[:,::-1,:],
                          np.array(slab(0,0,18,18,1.)),
                          np.array(slab(0,0,18,18,5.)+slab(0,0,2,2,31.))):
            self.assertEqual(list(roofscape.landings(triangles)), [])

    def test_real_host_rotation_plot_and_rail_clearance(self):
        host = casings.Shell(13, 'ms01_arcade',(8.,10.,23.,88.))
        axis = Axis(8.,10.,88.)
        site = SimpleNamespace(bid=25,axis=axis,plot=s.box(-20,-20,20,20),district='port')
        block = SimpleNamespace(id=25, district=SimpleNamespace(site=site,
                                parcel=SimpleNamespace(removed=(),sources=())))
        seat = roofscape.Seat(0, Axis(-5.,1.,90.), 7.)
        with patch.object(casings, 'plots', return_value={25:(host,)}), \
             patch.object(roofscape, 'seats', return_value=(seat,)), \
             patch.object(casings, 'overhead', return_value=s.STRtree([])) as wires:
            [(key,pose,style,size)] = list(roofscape.installed(block))
            np.testing.assert_allclose(pose, (*axis.xy(-5.,1.), 30.,178.))
            self.assertEqual(key, 'ub49_roof_'+style+str(size))
            wires.return_value = s.STRtree([s.Point(*pose[:2])])
            self.assertEqual(list(roofscape.installed(block)), [])
            wires.return_value = s.STRtree([])
            site.plot = s.box(-5,-5,10,10)
            self.assertEqual(list(roofscape.installed(block)), [])

    def test_carrier_uses_the_same_verified_export_as_the_survey(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/'ref.glb'
            path.write_bytes(b'verified mesh')
            signature = sha256(path.read_bytes()).hexdigest()
            def refs(folders):
                return {'building': {'path': str(path),
                                     'sha256':signature if folders else '0'*64}}
            self.addCleanup(casings.carrier.cache_clear)
            with patch.object(casings, 'sources', side_effect=refs):
                self.assertIsNone(casings.carrier('building'))
                self.assertEqual(casings.carrier('building',(Path(temp),)), path)
                self.assertIsNone(casings.carrier('building',()))
