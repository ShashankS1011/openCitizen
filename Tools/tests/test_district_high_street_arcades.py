"""Physical joins, staff routes, shoulders and occupancy below the raised street."""

from copy import deepcopy
from itertools import pairwise
from unittest import TestCase

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import (
    aisle_clearance as ac,
    high_streets as high,
    vendors,
    walkways,
)
from Tools.sites.city_gen_v2.districts.high_streets import (
    arcade,
    colonnade,
    routes,
    service,
    structure,
    survey,
)
from Tools.sites.city_gen_v2.quarters.renewal_space import Corridors
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis
from Tools.tests.source_models import needs_models


def _index(m, visual):
    mesh = ac.Triangles()
    mesh.index_faces(
        np.concatenate(
            [t for (slot, solid), t in m.mesh.triangles().items() if (slot >= 0 if visual else solid)]
        )
    )
    return mesh


def _arcade(span, wing, style):
    bays = tuple(
        arcade.Bay(x, y, w, name)
        for (x, y, w), name in zip(
            arcade._sites(span, wing), ("stall", "seat", "service", "screen"), strict=True
        )
    )
    return arcade.Scheme(style, wing, bays, True)


def _proposal():
    base = dict(
        bid=711,
        walks=[[711, 14, -8.0, -4.65, 3.0, 8.0, 4.65, 3.0]],
        labels=["prior"],
        placements=[],
        counters=[],
        activity=[dict(id="old", walk=0)],
    )
    start, end = walkways._points(base["walks"][0])
    span = structure.Span(4, 4)
    pick = survey.Candidate(Axis(0.0, 0.0, 0.0), span, 0.0, (start, end))
    lanes = [np.array([a, (*toe, 3.0)]) for a, (toe, _) in zip((start, end), span.outside, strict=True)]
    r = routes._receipt(
        711, base, dict(pair=0), pick, 3.0, ("tn50_apothecary", "tn50_chart"), [], lanes
    )
    arcade._upper(r, "capitol_civic")
    toe = lanes[0][-1].tolist()
    first = len(r["walks"])
    crossing = [-4.0, 0.0, 3.0]
    arcade._add(r, 14, "through", [toe, [-6.71, 0.0, 3.0], crossing, [4.0, 0.0, 3.0]])
    bay = arcade.Bay(-4.0, 1, 3.42, "stall")
    service.at_bay(r, "capitol_civic", pick.pose, 3.0, bay, crossing, arcade._add)
    arcade._add(r, 14, "street return", [r["walks"][first][-3:], list(end)])
    r["arcade"] = dict(return_node=[0, 1])
    return base, r


class ArcadeFitting(TestCase):
    @needs_models("modular_master_registry.json")
    def test_ordinary_and_ornamental_frames_preserve_the_same_public_clearance(self):
        for span in survey.PROFILES:
            keys = routes.studios(span, dict(bid=711, placements=[]), "capitol_civic")
            for wing in (1, -1) if span.twin else (0, 1):
                with self.subTest(profile=span.name, landing=wing):
                    scheme = _arcade(span, wing, "jade" if wing else "forge")
                    m = structure.module(span, keys, scheme)
                    upper = next(
                        np.array(path)
                        for _, label, path in structure.track(span, keys)
                        if label == "upper"
                    )
                    # Two broad shoulder lines along the lower aisle. One
                    # unobstructed turn at its centre. Keep the same landings.
                    lines = [np.array([(-6.58, y, 0.0), (6.58, y, 0.0)]) for y in (-0.92, 0.0, 0.92)]
                    lines.extend((np.array([[0.0, -2.78, 0.0], [0.0, 2.78, 0.0]]), upper))
                    tests = np.array([ab for v in lines for ab in pairwise(v)]) + [0.0, 0.0, ac.SHOE]
                    for visual in (True, False):
                        scene = _index(m, visual)
                        self.assertIsNone(
                            next(ac.body_hits(scene, tests, ac.RADIUS, ac.HEIGHT, tolerance=0.0), None)
                        )
                        if not visual:
                            self.assertFalse(ac.supported(scene, upper))

    def test_kiosk_requires_real_headroom_and_unoccupied_wing(self):
        root = Axis(-36.0, 44.0, 21.0)
        q = arcade.kiosk(root, structure.Span(4, 4), 1)
        body = q.box(-2.16, -0.33, 2.16, 3.08)
        crossing = q.line(-3.0, 2.0, 3.0, 2.0)

        def test(z):
            line = [(*p, z) for p in crossing.coords]
            uses = Corridors([("walks", line, 0.57, 0.2, 2.25, 0.68)])
            return arcade._occupied(uses, [], body, -0.49, 4.60)

        self.assertTrue(test(0.0))
        self.assertFalse(test(6.0))
        self.assertTrue(arcade._occupied(Corridors([]), [crossing], body, -0.49, 4.60))

    def test_return_matches_an_adjacent_wall_and_stops_for_an_obstruction(self):
        class Space:
            def hit(self, g, a, b):
                return self.key

        root = Axis(0.0, 0.0, 0.0)
        span = structure.Span(4, 4, False)
        hosts = s.box(-13.5, -5.0, -9.5, 5.0)
        plate = s.box(-15.0, -10.0, 15.0, 10.0)
        space = Space()

        def probe():
            return arcade._hood(Corridors([]), space, root, span, plate, hosts, 0.0)

        space.key = None
        self.assertEqual(probe(), (-1, 0.0, 2.68))
        space.key = "old canopy"
        self.assertFalse(probe())
        space.key = None
        hosts = s.box(-20.0, -5.0, -15.0, 5.0)
        self.assertFalse(probe())

    def test_real_service_faces_and_signed_staff_detour(self):
        _, r = _proposal()
        place = r["activity"][-1]
        self.assertEqual(place["kind"], vendors.WORKTOPS[service.TEA])
        self.assertEqual([s["use"] for s in place["slots"]], ["customer", "queue", "staff"])
        q = arcade.Bay(-4.0, 1, 3.42, "stall").axis
        origin = [q.x, q.y, 3.0]
        for visual in (True, False):
            mesh = _index(colonnade.tea(), visual)
            for slot, k in zip(place["slots"], r["branches"][-1], strict=True):
                points = np.array([*walkways._points(r["walks"][k]), slot["point"]]) - origin
                self.assertEqual(points[-2].tolist(), (np.array(slot["approach"]) - origin).tolist())
                legs = np.asarray(list(pairwise(points))) + [0.0, 0.0, ac.SHOE]
                self.assertIsNone(
                    next(ac.body_hits(mesh, legs, ac.RADIUS, ac.HEIGHT, tolerance=0.0), None)
                )
                if slot["use"] != "queue":
                    depth, face = mesh.ray(points[-1] + [0.0, 0.0, 0.7], slot["facing"], vendors.REACH)
                    self.assertIsNotNone(face)
                    self.assertGreater(depth, ac.RADIUS)

    def test_style_and_occupancy_are_part_of_the_frame_identity(self):
        span = structure.Span(8, 8)
        names = {
            _arcade(span, s, k).name(span)
            for s in (-1, 0, 1)
            for k in ("forge", "jade", "brass", "ceramic")
        }
        self.assertEqual(len(names), 12)
        self.assertTrue(all(k.startswith("ub49_highwalk_") for k in names))


class ArcadeRegistration(TestCase):
    def test_offsets_preserve_every_prior_row(self):
        job, r = _proposal()
        plan = dict(bid=711, stairs=1, shops=5, floors=2)
        job["walks"].append([711, 14, 1.0, 3.0, 4.0, 2.0, 3.0, 4.0])
        job["labels"].append("another addition")
        before = deepcopy(job)
        high.append([job], [plan], dict(records=[r]))
        for k in ("walks", "labels", "placements", "activity", "counters"):
            self.assertEqual(job[k][: len(before[k])], before[k])
        self.assertEqual(len(job["activity"]), 4)
        for place, branches in zip(job["activity"][1:], r["branches"], strict=True):
            self.assertEqual(job["walks"][place["walk"]][1], 14)
            for slot, index in zip(place["slots"], branches, strict=True):
                self.assertEqual(job["walks"][2 + index][-3:], slot["approach"])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            high.append([job], [plan], dict(records=[r]))

    def test_moved_street_return_or_staff_aisle_is_rejected(self):
        job, r = _proposal()
        high._validate(job, r)
        for index in (-1, r["branches"][-1][-1]):
            victim = deepcopy(r)
            victim["walks"][index][-3 if index == -1 else 2] += 0.01
            with self.assertRaisesRegex(ValueError, "Shifted|Detached"):
                high._validate(job, victim)

    def test_forged_slot_and_reused_activity_are_rejected(self):
        job, r = _proposal()
        r["activity"][0]["slots"][0]["approach"] = list(r["walks"][0][2:5])
        with self.assertRaisesRegex(ValueError, "Unsigned"):
            high._validate(job, r)
        job, r = _proposal()
        r["activity"][0]["id"] = "old"
        with self.assertRaisesRegex(ValueError, "Repeated"):
            high._validate(job, r)


class ServiceReveals(TestCase):
    def test_rear_fittings_bear_on_the_actual_walls_and_clear_the_rail(self):
        for room in (False, True):
            m = colonnade.kit.studio()
            f = colonnade.finish(m, "jade")
            if room:
                colonnade._landing_return(m.moved(5.929, -3.81, yaw=-90.0), f)
            else:
                colonnade._pair_return(m.moved(0.0, -2.494), f)
            groups = m.mesh.triangles()
            self.assertFalse(any(solid for _, solid in groups))
            xyz = np.vstack(list(groups.values())).reshape(-1, 3)
            self.assertGreater(xyz[:, 2].min(), 0.0)
            self.assertLess(xyz[:, 2].max(), 4.32)
            if room:
                self.assertGreater(xyz[:, 0].min(), 5.84)
                self.assertGreater(xyz[:, 0].max(), 5.93)
                self.assertLess(xyz[:, 0].max(), 5.98)
            else:
                self.assertGreater(xyz[:, 1].min(), -2.75)
                self.assertGreater(xyz[:, 1].max(), -2.5125)
                self.assertLess(xyz[:, 1].max(), -2.42)
