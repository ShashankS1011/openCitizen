"""Actual station grades remain beneath the commissioned pavement."""

from types import SimpleNamespace as Row
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import formation, sites, station_exits
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact


def measured(low, obstruction=(), registered=True, peers=(), neighbour=None):
    # The stair begins beyond a flat landing and ends at the terrace.
    points = ((-2., 0., low+.024), (0., 0., low), (3., 0., 0.))
    apron = dict(ring=list(s.box(-4., -2., 0., 2.).exterior.coords),
                 stair_cut=list(s.box(0., -1.45, 3., 1.45).exterior.coords),
                 link=dict(p0=points[1], p1=points[2], width_m=2.85))
    door = Row(x=-2., y=0., u=1., v=0., route=points, building=11)
    plot = s.box(-4., -6., 10., 6.)
    street = Row(index=1, seed=(8., 4.), x=9., y=4., u=-1., v=0., width=1.8,
                 landing=True, retained_step=False, course=((9., 4., .12),), toe=(9.7, 4.), at=lambda d:(9.-d,4.))
    axis = Axis(0.,0.,0.)
    atlas = Row(site=Row(world=dict(chunks=[dict(station_aprons=[apron])])))
    if peers:
        apron.update(origin=(-3.,0.,low+.024), yaw_deg=90.)
        atlas.site.rows = [('station',(0,0,*apron['origin'],90.))]
        atlas.assets = Row(site=atlas.site, nearby=lambda zone:[0], catalogue={'station':{}})
        atlas.doors = [dict(part_id='station', door_vestibule_clear=True,
                            center_xyz=(n,2.,0.), yaw_deg=0.,
                            route_to_pavement=[(n,2.-v,0.)]) for n,v in enumerate(peers)]
        if neighbour is not None:
            # Only the landing belongs to this parcel, the station does not.
            plot = s.box(1., -6., 10., 6.)
            door = dict(part_id='station', door_vestibule_clear=True, building_id=27,
                        center_xyz=apron['origin'], yaw_deg=90., route_to_pavement=points)
            door.update(neighbour)
            atlas.doors.append(door)
    faces = np.asarray(obstruction, dtype=float).reshape(-1, 3, 3)
    block = Row(bid=7, z=0., axis=axis, atlas=atlas, site_plot=plot, local=axis.local_geometry,
                global_geometry=axis.global_geometry, _window=Row(faces=faces))
    site = sites.Site(bid=7, axis=axis, z=0., district='test', plot=plot, surface=plot,
                      ground=plot, raised=plot, walk=plot, flat_walk=plot, entries=(street,),
                      doors=(door,) if registered else (), landings=(), masks={}, free=plot,
                      blocked={}, climate=None)
    return station_exits.register(block,site)


class StationExit(unittest.TestCase):
    def test_level_street_reaches_both_rising_and_falling_stations(self):
        for low in (-.944, .386):
            with self.subTest(low=low):
                site = measured(low)
                ((name, points),) = site.public_exits
                self.assertEqual((name, points[1]), ('door11', (-2., 0.)))
                self.assertTrue(site.main.covers(s.Point(points[-1])))
                self.assertFalse(site.main.covers(s.Point(1.5, 0.)))
                floor = formation.Formation(Row(site=site, parcel=Row(concourse=()), original=[(name, s.LineString(points))]))
                for x, h in ((-1., low), (1.5, low*.5)):
                    self.assertFalse(floor.surface.covers(s.Point(x, 0.)))
                    self.assertAlmostEqual(floor.height(x,0.), h)
                self.assertAlmostEqual(floor.height(*points[-1]), formation.LIFT)
                self.assertEqual(site.entries_used.keys(), {1})

    def test_partial_obstruction_changes_only_the_passage_between_landings(self):
        normal = measured(-.944).public_exits[0][1]
        wall = [[(.2, -1.5, 0.), (.2, 0., 0.), (.201, -1.5, 0.)]]
        other = measured(-.944, wall).public_exits[0][1]
        self.assertEqual(normal[:2], other[:2])
        self.assertEqual(normal[-1], other[-1])
        self.assertGreater(min(p[1] for p in other[2:4]), .57)
        with self.assertRaisesRegex(ValueError, 'obstructed station stair'):
            measured(-.944, [[(.2, -1.5, 0.), (.2, 1.5, 0.), (.201, -1.5, 0.)]])

    def test_neighbouring_lower_station_protects_the_stair_without_a_new_door(self):
        site = measured(-.944, registered=False)
        self.assertFalse(site.ground.covers(s.Point(1., 0.)))
        self.assertFalse(site.raised.covers(s.Point(1., 0.)))
        self.assertEqual(site.public_exits, ())

    def test_unregistered_aisle_requires_a_checked_pose_and_consistent_peers(self):
        with patch.object(station_exits,'checked',return_value=None):
            self.assertFalse(measured(-.8, registered=False, peers=(1.8,1.8)).public_exits)
        with patch.object(station_exits,'checked',return_value=True):
            for peers in ((1.8,), (1.8,1.84)):
                self.assertFalse(measured(-.8, registered=False, peers=peers).public_exits)
            active = measured(-.8, registered=False, peers=(1.8,1.8))
        ((name,path),) = active.public_exits
        self.assertEqual(name,'flight0')
        np.testing.assert_allclose(path[:2],[(-2.02,0.),(-1.2,0.)],atol=.001)
        self.assertTrue(active.main.covers(s.Point(path[-1])))
        self.assertFalse(active.station_links[0].plated)

    def test_descending_exit_in_a_neighbouring_lot_needs_same_door_stair_and_floor(self):
        def visit(**changes):
            return measured(.49, registered=False, peers=(1., 1.), neighbour=changes)
        with patch.object(station_exits, 'checked', return_value=None):
            self.assertFalse(visit().public_exits)
        with patch.object(station_exits, 'checked', return_value=True):
            active = visit()
            for changes in (dict(part_id='other'), dict(door_vestibule_clear=False),
                            dict(yaw_deg=89.), dict(center_xyz=(-3.2,0.,.514)),
                            dict(route_to_pavement=[(-2.,0.,.514),(0.,0.,.69),(3.,0.,0.)])):
                with self.subTest(changes=changes):
                    self.assertFalse(visit(**changes).public_exits)
        ((name, path),) = active.public_exits
        self.assertEqual(name, 'door27')
        np.testing.assert_allclose(path[:2], [(-2.82,0.),(-2.,0.)], atol=.001)
        self.assertTrue(active.main.covers(s.Point(path[-1])))
        self.assertFalse(active.ground.covers(s.Point(1.5,0.)))
        floor = formation.Formation(Row(site=active, parcel=Row(concourse=()),
                                        original=[(name,s.LineString(path))]))
        self.assertAlmostEqual(floor.height(1.5,0.), .245)
        self.assertAlmostEqual(floor.height(*path[-1]), formation.LIFT)

    def test_ribbed_repair_bears_on_both_sides_of_a_terrace_seam(self):
        seam = [[(-.0005,-1.5,0.), (-.0001,1.5,0.), (.0002,-1.5,0.)]]
        with patch.object(station_exits,'checked',return_value=True):
            active = measured(-.404, seam, False, (1.8,1.8))
            for obstacle in (seam, [[(-.0005,-1.5,.4), (-.0001,1.5,.4), (.0002,-1.5,.4)]]):
                low = -1.21 if obstacle is seam else -.404
                with self.assertRaisesRegex(ValueError,'obstructed station stair'):
                    measured(low, obstacle, False, (1.8,1.8))
        ((name,path),) = active.public_exits
        floor = formation.Formation(Row(site=active, parcel=Row(concourse=()), original=[(name,s.LineString(path))]))
        self.assertGreater(floor.links[0].plated,1.)
        m = studio()
        floor.cast(m)
        scene = Triangles()
        solids = [t for (_,solid),t in m.mesh.triangles().items() if solid]
        scene.index_faces(np.concatenate(solids)+[0.,0.,formation.LIFT])
        probes = np.asarray([(x,y,floor.height(x,y)) for x in np.linspace(-1.,2.95,93)
                             for y in (-.39,0.,.39)])
        np.testing.assert_allclose(contact(scene,probes),0.,atol=.001)
