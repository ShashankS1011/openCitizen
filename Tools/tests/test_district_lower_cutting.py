"""Exercise the real Z-up ground writer with exposed and partial wall cuts."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.chunk_mesh import ChunkMesh
from Tools.sites.city_gen_v2.districts.lower_city import cutting, survey

A = "meridian_next_chunk_22"
B = "meridian_next_chunk_26"
WALL = (0, True)
FRONT = survey.Span(
    bid=12,
    edge=5,
    zone="harbor",
    axis=survey.Axis(1377.152, -601.931, -12.153),
    z=22.0,
    x0=-6.0,
    x1=8.0,
    left=15.9,
    right=16.18,
    pavement=2.6,
    depth=4.0,
    profile=((-6.0, 15.9), (8.0, 16.18)),
    sill_left=15.9,
    sill_right=16.18,
    hosts=(A,),
)
CHUNK = dict(chunk_id=A, origin=[921.0, -900.0, 0.17])
MATERIALS = [("mn_retaining_wall", (0.3, 0.3, 0.32)), ("mn_sidewalk_curb", (0.4, 0.4, 0.42))]


def panel(
    mesh,
    a=-9.0,
    b=10.0,
    bottom=12.0,
    top=22.0,
    *,
    axis=None,
    layer=0.0,
    reverse=False,
    material=0,
    collide=True,
    cut=CHUNK,
):
    def point(x, z):
        return tuple(v - w for v, w in zip((*(axis or FRONT.axis).xy(x, layer), z), cut["origin"]))

    face = [point(a, top), point(a, bottom), point(b, bottom), point(b, top)]
    mesh.face(face[::-1] if reverse else face, material, collide=collide)


def simple(*args, **kwargs):
    m = ChunkMesh(MATERIALS)
    panel(m, *args, **kwargs)
    return m


def shape(m):
    t = cutting._project(m.triangles()[WALL], CHUNK["origin"], FRONT.axis)
    return s.union_all(s.polygons(t[:, :, [0, 2]]))


def unpaired(m):
    edges = Counter()
    for triangle in m.triangles()[WALL]:
        for a, b in zip(triangle, np.roll(triangle, 1, axis=0)):
            edges[tuple(a), tuple(b)] += 1
    boundary = Counter()
    for (a, b), n in edges.items():
        if n != edges.get((b, a), 0):
            boundary[a] += 1
            boundary[b] += 1
    return boundary


class LowerCutTests(unittest.TestCase):
    def test_taper_across_both_original_triangles(self):
        m = simple()
        before = shape(m)
        slot = cutting.Slot(FRONT, -3.0, 3.0, (15.9, 16.3), 19.73)
        self.assertEqual(slot.opening.bounds, (-2.0, 15.9, 4.0, 19.73))
        r = cutting.carve(m, [slot], chunk=CHUNK)
        cutting.verify([slot], [r])
        self.assertEqual(r.changed, 2)
        expected = before.difference(slot.opening)
        self.assertLess(shape(m).symmetric_difference(expected).area, 0.0005)
        self.assertEqual(set(unpaired(m).values()), {2})

    def test_hole_wholly_within_one_triangle(self):
        m = simple()
        original = tuple(m.faces[WALL])
        slot = cutting.Slot(FRONT, -5.0, -4.0, 19.65, 20.6)
        r = cutting.carve(m, [slot], chunk=CHUNK)
        cutting.verify([slot], [r])
        self.assertEqual(r.changed, 1)
        self.assertEqual(sum(any(t is old for old in original) for t in m.faces[WALL]), 1)
        self.assertEqual(len(shape(m).interiors), 1)
        self.assertEqual(set(unpaired(m).values()), {2})

    def test_coping_rails_skirts_and_deck_are_unchanged(self):
        m = simple()
        panel(m, top=22.1, bottom=21.95)
        panel(m, layer=0.15)
        panel(m, material=1)
        panel(m, collide=False)
        keep = [*m.faces[WALL][2:]]
        other = {k: v for k, v in m.faces.items() if k != WALL}
        slot = cutting.Slot(FRONT, -1.0, 1.0, 16.0, 19.2)
        r = cutting.carve(m, [slot], chunk=CHUNK)
        cutting.verify([slot], [r])
        self.assertTrue(all(m.faces[k] is f for k, f in other.items()))
        self.assertTrue(all(a is b for a, b in zip(keep, m.faces[WALL][-len(keep) :])))

    def test_partial_split_hosts_and_missing_partner(self):
        q = replace(FRONT, hosts=(A, B))
        slot = cutting.Slot(q, -3.0, 2.0, (16.0, 16.2), 19.8)
        chunk_b = dict(chunk_id=B, origin=[1800.0, -300.0, 1.22])
        left = simple(b=0.0)
        right = simple(a=0.0, cut=chunk_b)
        a = cutting.carve(left, [slot], chunk=CHUNK)
        b = cutting.carve(right, [slot], chunk=chunk_b)
        cutting.verify([slot], [a, b], paired=[b, a])
        with self.assertRaisesRegex(ValueError, "Missing ground pass"):
            cutting.verify([slot], [a])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            cutting.verify([slot], [a, b, b])

    def test_secondary_pavement_cannot_replace_primary_wall(self):
        q = replace(FRONT, hosts=(A, B))
        slot = cutting.Slot(q, -2.0, 2.0, (15.84, 15.89), 20.1)
        a = cutting.carve(simple(), [slot], chunk=CHUNK)
        curb = simple(bottom=12.7, top=16.2, reverse=True, layer=0.004)
        b = cutting.carve(curb, [slot], chunk={**CHUNK, "chunk_id": B})
        self.assertGreater(b.changed, 0)
        self.assertTrue(shape(curb).intersection(slot.opening.buffer(-0.001)).is_empty)
        cutting.verify([slot], [a, b])
        empty = cutting.carve(ChunkMesh(MATERIALS), [slot], chunk=CHUNK)
        with self.assertRaisesRegex(ValueError, "backing"):
            cutting.verify([slot], [empty, b])

    def test_reject_a_stale_unsealed_or_occupied_lintel(self):
        slot = cutting.Slot(FRONT, -1.0, 1.0, 16.0, 19.4)
        a = cutting.carve(simple(), [slot], chunk=CHUNK)
        (w,) = a.witnesses
        for after, why in [(w.before, "Residual"), (s.Polygon(), "Unsealed")]:
            with self.assertRaisesRegex(ValueError, why):
                d = replace(a, witnesses=(replace(w, after=after),))
                cutting.verify([slot], [a], paired=[d])
        with self.assertRaisesRegex(ValueError, "Missing"):
            cutting.verify([replace(slot, head=20.0)], [a])

    def test_one_shot_reproducible_order(self):
        slots = [cutting.Slot(FRONT, x, x + 2.0, 15.96, 19.0) for x in (-6.0, -2.0, 2.0)]
        a, b = simple(), simple()
        ra = cutting.carve(a, slots, chunk=CHUNK)
        rb = cutting.carve(b, reversed(slots), chunk=CHUNK)
        cutting.verify(slots, [ra], paired=[rb])
        self.assertEqual(a.triangles()[WALL].tobytes(), b.triangles()[WALL].tobytes())
        self.assertEqual(len(shape(a).interiors), 3)
        self.assertEqual(set(unpaired(a).values()), {2})

    def test_invalid_limits_and_transactional_rejection(self):
        for args in [
            (-8.0, 0.0, 17.0, 20.0),
            (-2.0, 2.0, 14.0, 18.0),
            (3.0, 2.0, 18.0, 19.0),
            (-1.0, 1.0, 16.0, 22.0),
            (-1.0, 1.0, 16.0, np.nan),
        ]:
            with self.assertRaises(ValueError):
                cutting.Slot(FRONT, *args)
        m = simple()
        original = m.faces[WALL]
        slots = [cutting.Slot(FRONT, -1.0, 1.0, 16.0, 19.0), cutting.Slot(FRONT, 1.01, 3.0, 16.0, 19.0)]
        with self.assertRaisesRegex(ValueError, "thin web"):
            cutting.carve(m, slots, chunk=CHUNK)
        self.assertIs(original, m.faces[WALL])
        no = cutting.carve(m, slots[:1], chunk={**CHUNK, "chunk_id": B})
        self.assertEqual(no.changed, 0)
        self.assertIs(original, m.faces[WALL])

    def test_corner_on_a_diagonal_and_uv_axis_tie(self):
        for angle in (12.0, -168.002, 45.0, -45.0):
            frame = replace(FRONT, axis=replace(FRONT.axis, angle=angle))
            # The lower-left corner sits on the diagonal of the old quad.
            # Sub-millimetre offsets can round either way at tile precision.
            for offset in (-0.001, -1.0e-6, 0.0, 1.0e-6, 0.001):
                m = simple(axis=frame.axis)
                old = m.triangles()[WALL]
                head = 20.0
                slot = cutting.Slot(frame, -1.0, 3.0, 22.0 - 10.0 * 9.0 / 19.0 + offset, head)
                r = cutting.carve(m, [slot], chunk=CHUNK)
                cutting.verify([slot], [r])
                self.assertEqual(set(unpaired(m).values()), {2})
                self.assertIsNone(cutting._attributes(m.triangles()[WALL], old[0]))

    def test_tern_house_uses_its_precursor(self):
        slot = cutting.Slot(replace(FRONT, hosts=("th01_pier",)), -1.0, 1.0, 16.0, 19.0)
        r = cutting.carve(simple(), [slot], chunk={**CHUNK, "chunk_id": "meridian_next_chunk_17"})
        cutting.verify([slot], [r])
        self.assertGreater(r.changed, 0)
