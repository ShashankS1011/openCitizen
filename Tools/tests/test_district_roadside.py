"""Roadside placements use signed trajectories, real slopes and split physical edges."""

from __future__ import annotations

import math
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import roadside
from Tools.sites.city_gen_v2.districts.roadside import measure, network, spacing, uses
from Tools.sites.city_gen_v2.street_surface import HalfRoad


def panel(i=0, *, grade=1.0, turns=(False, False)):
    x = i * 22
    curb = np.array([[v, 0.0, 1.0 + 0.03 * v] for v in (x, x + 22)])
    outer = curb + [0.0, 3.8, 0.0]
    return network.Panel(
        i,
        1,
        101,
        "midtown_residential",
        grade,
        20.0,
        3.8,
        curb,
        outer,
        turns,
        s.box(x, 0.0, x + 22, 3.8),
        22.0,
    )


def plane(z=0.0, slope=0.03):
    vertices = np.asarray([(x, y, 1.0 + slope * x + z) for x, y in ((-10, -1), (90, -1), (90, 8), (-10, 8))])
    return vertices[[[0, 1, 2], [2, 3, 0]]]


def ground(physical, visual):
    table = {"p": visual, "p_c": physical}

    def bounds(k):
        return np.stack([table[k].min((0, 1)), table[k].max((0, 1))])

    return NS(
        assets=NS(files={k: k for k in table}, bounds=bounds, triangles=table.get),
        ground=[("p", np.zeros(3))],
    )


class MeasuredStreet(unittest.TestCase):
    def test_empty_chains_cross_only_nonjunctions(self):
        chain = [panel(), panel(1, turns=(False, True)), panel(2, turns=(True, False))]
        self.assertEqual([len(x) for x in network.runs(chain)], [2, 1])
        for b in network.samples(chain):
            self.assertTrue(b.panel.outline.contains(b.footprint))
            self.assertGreaterEqual(b.walk, 1.72)
            self.assertGreaterEqual(b.corner, 6.0)
            self.assertEqual(b.back[1], 1.0 if b.edge == "outer" else -1.0)

    def test_drop_cut_includes_both_kerb_slopes(self):
        arm = HalfRoad((0, 0, 0), (32, 0, 0), 10.0, 3.8)
        arm.start = ((0, 10, 0), (0, 13.8, 0))
        arm.end = ((32, 10, 0), (32, 13.8, 0))
        cuts = []
        network._MarkedStreets._surface(cuts, arm, [8.0], {}, {})
        np.testing.assert_allclose(cuts[0].bounds, (5.8, 10.0, 10.2, 13.8))

    def test_both_meshes_must_support_the_full_base(self):
        b = next(network.samples([panel()]))
        found = measure._deck(ground(plane(), plane(0.013)), [b])
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(b.high - b.low, 0.03 * 1.4 + 0.013, places=6)
        self.assertAlmostEqual(b.center[2], b.high + 0.003, places=6)
        self.assertLess(b.center[2] - b.low, network.BURIAL)
        for other in (plane(0.06), plane() + [0.0, 10.0, 0.0]):
            self.assertFalse(measure._deck(ground(plane(), other), [next(network.samples([panel()]))]))

    def test_trim_at_grade_fits_a_shoe_but_a_bevel_or_high_surface_does_not(self):
        b = next(network.samples([panel()]))
        measure._deck(ground(plane(), plane()), [b])
        label, prism = next(measure._tests([b]))
        x, y = b.center[:2]
        z = 1.0 + .03*x
        tri = np.asarray([[[x-.3, y-.2, z-.009], [x+.3, y-.2, z+.009], [x, y+.2, z]]])
        flush = tri + [0., 0., .022]

        def hits(faces, signed=True):
            return list(measure._contacts(faces, [(label, prism)], course=signed))

        self.assertFalse(hits(flush))
        self.assertTrue(hits(flush, False))
        self.assertTrue(hits(flush + [0.,0.,.041]))
        rim = flush.copy()
        rim[0, 0] = [x-.06, y-.1, z+.006]
        rim[0, 1] = [x+.06, y-.1, z+.026]
        self.assertTrue(hits(rim))
        self.assertTrue(hits(flush[:, ::-1]))
        prism.plane = None
        self.assertTrue(hits(flush))

    def test_sparse_large_mesh_does_not_hide_a_clear_gap(self):
        # The projected bounds intersect but the first triangle misses the box.
        out = np.array([[[0.95, 1.5, 0.4], [1.5, 0.95, 0.4], [1.6, 1.6, 0.4]]])
        self.assertFalse(measure._box_hit(out, np.ones(3)))
        self.assertTrue(measure._box_hit(out - [0.5, 0.5, 0.0], np.ones(3)))

    def test_protect_a_turn_boarding_stop_slot_and_signed_branch(self):
        b = next(network.samples([panel()]))
        x, y, z = b.center
        landing = [[x, y - 3.0, z], [x, y + 3.0, z]]
        layout = {"walkways": {}, "activity": {}}
        city = NS(assets=NS(city=lambda: None), active=[])

        def free(data, *, extra=(), lanes=(), turn=False, tracks=()):
            with (
                patch.object(uses, "protected", return_value=iter(tracks)),
                patch.object(uses.survey, "load", return_value={"lanes": lanes}),
                patch.object(uses, "Traffic") as traffic,
            ):
                traffic.return_value.reserve.return_value = b.footprint if turn else s.box(-20, -20, -10, -10)
                return uses.available({}, city, data, [b], extra)

        self.assertEqual(len(free(layout)), 1)
        self.assertFalse(free(layout, extra=[s.Point(x, y).buffer(0.02)]))
        self.assertFalse(free(layout, turn=True))
        self.assertFalse(free(layout, lanes=[dict(stop=0, samples=[(x, y - 5.0, z)])]))
        self.assertFalse(free(layout, tracks=[("access", landing, 0.57, 0.2, 2.25, 1.3)]))
        self.assertEqual(
            len(
                free(
                    layout,
                    tracks=[("above", (np.asarray(landing) + [0, 0, 7]).tolist(), 0.57, 0.2, 2.25, 1.3)],
                )
            ),
            1,
        )
        self.assertFalse(
            free(
                dict(layout, activity={"places": [{"slots": [dict(approach=landing[0], point=landing[1])]}]})
            )
        )
        branch = dict(
            walks=[[101, 18, *landing[0]], [101, 18, *landing[1]]],
            walkways=dict(points=[[0, 0], [1, 0]], edges=[0, 1]),
        )
        self.assertFalse(free(branch))

    def test_wall_and_drop_require_different_uses_and_respect_each_other(self):
        bays = list(network.samples([panel(i, grade=-3.0) for i in range(3)]))
        for b in bays:
            b.low = float(b.center[2] - 0.02)
            b.high = b.low + 0.04
            b.wall = 30.0 < b.station < 45.0
            b.seat = bool(b.wall)
        rows = spacing.compose(bays)
        self.assertEqual(rows, spacing.compose(bays))
        self.assertTrue(any(r["role"] == "guard" for r in rows))
        self.assertTrue(any(r["role"] != "guard" for r in rows))
        for i, r in enumerate(rows):
            self.assertEqual(r["role"] == "guard", r["condition"] == "drop")
            self.assertGreaterEqual(r["clear_walk_m"], 1.72)
            for t in rows[:i]:
                dist = math.dist(r["pose"][:2], t["pose"][:2])
                self.assertGreater(dist, 1.449)
                if dist < 4.34:
                    self.assertEqual((r["role"], t["role"]), ("guard", "guard"))

    def test_ignore_landmarks_and_require_completed_layout(self):
        layout = {"block_part_ids": ["ub49_landing1", "ub49_701_grade"]}
        self.assertEqual(roadside.select(layout), [])
        layout["block_part_ids"].append("ub49_lot641_base")
        self.assertEqual(roadside.select(layout, bids={642}), [])
        with self.assertRaisesRegex(ValueError, "resident approaches"):
            roadside.select(layout)
