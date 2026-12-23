"""Check Meridian activity against the actual worktops, aprons and street kits."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from math import dist
from types import SimpleNamespace as NS
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import (
    pavilions, sites, squares, street_trade, streetscape, vendors,
)
from Tools.sites.city_gen_v2.districts.formation import LIFT
from Tools.sites.city_gen_v2.nightlane import catalogue as lane, verify
from Tools.sites.city_gen_v2.quarters import wards
from Tools.sites.city_gen_v2.tenants50 import catalogue as tenants
from Tools.sites.city_gen_v2.trades import catalogue as trades
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.interiors import rooms
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, Let
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles


ORIGIN = Axis(0., 0., 0.)


class _Site(NS):
    xyz = sites.Site.xyz


class _Fixture(Triangles):
    """Keep the whole local GLB in scope. Narrow-phase tests run unmodified."""

    def __init__(self, key, *meshes):
        self.key = key
        self.index_faces(np.concatenate(meshes))

    def scene(self, walks):
        return self

    def owner(self, face):
        return self

    def who(self, face):
        return self.key


def _floor(x0=-5., x1=5., z=0.):
    a, b, c, d = (x0, -5., z), (x1, -5., z), (x1, 5., z), (x0, 5., z)
    return [[a, b, c], [a, c, d]]


def _job(homes=(), stands=(), axis=ORIGIN, z=-LIFT):
    t = _Site(bid=78, axis=axis, z=z, district="neon_underworld", climate=wards.STYLES["spark"])
    g = NS(d=NS(site=t), block=NS(town=NS(homes=homes), outside=NS(stands=stands)))
    walks, labels, counters = [], [], []

    def add(label, points, group=14):
        labels.append(label)
        h = LIFT + (.034 if group == 14 else 0.)
        walks.append([t.bid, group, *(round(c, 5) for p in points for c in t.xyz(*p, h))])

    for i, stand in enumerate(stands):
        name, p = stand.stop(NS(identify=lambda level, xy, name: (name, xy)), i)
        add(name, [stand.axis.xy(0., -3.), p])
    for item, _, _, points in rooms(g.block.town, 0):
        end = s.LineString(points).interpolate(-.68)
        add(f"{item.plot} {item.key} booth", [points[0], (end.x, end.y)])
        counters.append([len(walks), item.key])
        add(item.key + " at counter", points, 4)
    return g, walks, labels, counters


def _shop(key, pose=ORIGIN):
    return Let(key, pose, 0, "booth", "wing2")


class Vendors(unittest.TestCase):
    def test_public_arrivals_are_matched_by_geometry_in_site_metres(self):
        a = Axis(5., -8., 57.)
        homes = [_shop("tn50_dive", a), _shop("tn50_dive", Axis(-8., 5., 11.))]
        g, walks, labels, counters = _job(homes, axis=Axis(126., 273., 33.), z=7.)
        walks[0], walks[2] = walks[2], walks[0]  # same label, different doors
        walks.append([*walks[0][:-1], walks[0][-1] + 4.32])
        labels.append(labels[0])
        places = vendors.opportunities(g, walks, labels, counters)
        self.assertEqual([(p["id"], p["walk"]) for p in places], [("78/counter/0", 2), ("78/counter/1", 0)])
        p, t = places[0], g.d.site
        c, q, staff = p["slots"]
        np.testing.assert_allclose(c["facing"], [-1., 0., 0.], atol=1.e-6)
        np.testing.assert_allclose(staff["facing"], [1., 0., 0.], atol=1.e-6)
        self.assertEqual(c["approach"][:2], walks[2][-3:-1])
        self.assertAlmostEqual(c["point"][2], 7. + LIFT + tenants.FLOOR)
        self.assertGreater(dist(c["point"], q["point"]), .9)
        mood = street_trade.sample(t, *a.xy(-2.33, 3.61 - .46))
        self.assertEqual((p["district"], p["trade"], p["seediness"]), (t.district, "spark", mood.seediness))
        self.assertGreater(p["night"], p["day"])
        counters.append(counters[0])
        self.assertEqual(vendors.opportunities(g, walks, labels, counters), places)
        walks[2][-3] += .3
        walks[counters[1][0]][-1] += 4.32
        self.assertEqual(vendors.opportunities(g, walks, labels, counters), [])

    def test_all_service_rooms_clear_both_the_proxy_and_the_visible_art(self):
        self.assertEqual(len(vendors.BOOTHS), 24)
        for key in vendors.BOOTHS:
            folder = kit.KIT / (lane.KIT if key.startswith("nl41_") else tenants.KIT)
            if key in trades.OPEN:
                folder = kit.KIT / trades.KIT
            place, = vendors.opportunities(*_job([_shop(key)]))
            uses = [s["use"] for s in place["slots"]]
            self.assertEqual(uses[0], "customer")
            self.assertEqual("staff" in uses, key in trades.OPEN or key in ("tn50_chandler", "tn50_dive"))
            self.assertEqual("queue" in uses, key not in trades.OPEN and
                             key not in ("nl41_dye", "nl41_splice", "tn50_apothecary", "tn50_chart"))
            for solid in (True, False):
                with self.subTest(key=key, collision=solid):
                    mesh = _Fixture(key, verify.faces(folder, key, solid))
                    self.assertEqual(vendors.validate(mesh, [place]), [])
        self.assertEqual(vendors.opportunities(*_job([_shop("nl41_dispatch")])), [])

    def test_only_market_counters_with_reserved_floor(self):
        art = "ub49_square_orrery"
        for key, kind in vendors.MARKETS.items():
            a = squares.SIZES[art].place(art, Axis(12., 0., 0.))
            b = squares.SIZES[key].place(key, ORIGIN)
            p, = vendors.opportunities(*_job(stands=[a, b]))
            self.assertEqual((p["id"], p["walk"], p["kind"]), ("78/stall/1", 1, kind))
            self.assertEqual([s["use"] for s in p["slots"]], ["customer", "queue"])
            m = kit.studio()
            pavilions.MODELS[key](m)
            parts = m.mesh.triangles()
            for solid in (True, False):
                with self.subTest(key=key, collision=solid):
                    faces = [f for (material, proxy), f in parts.items() if (proxy if solid else material >= 0)]
                    self.assertEqual(vendors.validate(_Fixture(key, _floor(), *faces), [p]), [])
            narrow = replace(b, queue=b.queue.intersection(s.box(-.5, -4., .5, 0.)))
            p, = vendors.opportunities(*_job(stands=[narrow]))
            self.assertEqual([s["use"] for s in p["slots"]], ["customer"])
            empty = replace(b, queue=s.Polygon())
            self.assertEqual(vendors.opportunities(*_job(stands=[empty])), [])

    def test_seat_transfer_and_standing_at_real_street_furniture(self):
        t = _job()[0].d.site
        for role in sorted(streetscape.VISITS):
            detail = streetscape.Detail(role, ORIGIN, None, None, object(), street_trade.sample(t))
            p, = streetscape.activity(NS(t=t, details=[detail]), 8)
            m = kit.studio()
            detail.builder(m)
            body = [f for (_, solid), f in m.mesh.triangles().items() if solid]
            mesh = _Fixture(detail.key, _floor(), *body)
            with self.subTest(role=role):
                self.assertEqual(vendors.validate(mesh, [p]), [])
                if role == "bench":
                    # A standing sweep through the cushion must still fail.
                    p["slots"][0].update(use="stand", seat_height=0.)
                    fail, = vendors.validate(mesh, [p])
                    self.assertEqual((fail["slot"], fail["kind"]), (0, "collision"))

    def test_missing_contact_headroom_and_intermediate_floor(self):
        p, = vendors.opportunities(*_job([_shop("nl41_dye")]))
        fail, = vendors.validate(_Fixture("empty", _floor(z=lane.CURB)), [p])
        self.assertEqual(fail["kind"], "reach")
        slot = p["slots"][0]
        slot.update(use="stand", point=[1., 0., 0.], approach=[-1., 0., 0.])
        gap = _Fixture("paving", _floor(-2., .361), _floor(.369, 2.))
        self.assertEqual(vendors.validate(gap, [p]), [dict(id=p["id"], slot=0, use="stand", kind="floor")])
        roof = _Fixture("beam", _floor(), _floor(-.1, .1, 1.62))
        fail, = vendors.validate(roof, [p])
        self.assertEqual((fail["kind"], fail["owner"]), ("collision", "beam"))
        self.assertGreater(fail["penetration_m"], .15)
        mesh = _Fixture("paving", _floor(z=-.06))
        fail, = vendors.validate(mesh, [p])
        self.assertEqual((fail["kind"], fail["offset_m"]), ("floor", .06))

    def test_reservations_are_distinct_and_well_formed(self):
        p, = vendors.opportunities(*_job([_shop("tn50_dive")]))
        mesh = _Fixture("tn50_dive", verify.faces(kit.KIT / tenants.KIT, "tn50_dive", True))
        clone = deepcopy(p)
        clone["slots"][1] = deepcopy(p["slots"][0])
        fail, = vendors.validate(mesh, [clone])
        self.assertEqual((fail["kind"], fail["slot"], fail["other_slot"]), ("overlap", 1, 0))
        with self.assertRaises(ValueError):
            vendors.validate(mesh, [p, clone])
        with self.assertRaises(ValueError):
            vendors.validate(mesh, [dict(p, wealth=1.1)])
        p["slots"][0]["facing"] = [0., 1., 1.]
        with self.assertRaises(ValueError):
            vendors.validate(mesh, [p])
