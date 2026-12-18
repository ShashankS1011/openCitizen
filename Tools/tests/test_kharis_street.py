"""Verify the street layer against the source Medina, in site metres."""

from __future__ import annotations

from collections import Counter
from hashlib import sha1
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..sites.city_gen_v2.kharis_craft import survey as craft
from ..sites.city_gen_v2.kharis_medina import SIDECARS, MANIFEST
from ..sites.city_gen_v2.kharis_street import build, rigging, stays
from ..sites.city_gen_v2.kharis_street.survey import C, DECK, FABRIC, LAMP, WINDOW, Medina, Mount
from ..sites.city_gen_v2.kharis_windworks.clay import MATERIALS
from ..unreal.import_kharis_street import FOLDER, REQUIRED, SCHEMA
from .test_kharis_windworks import _attributes


class StreetKit(unittest.TestCase):
    def test_native_recipe_replays(self):
        original = dict(MATERIALS)
        installed = build.installed(build.KIT)
        self.assertEqual(len(installed), 24)
        self.assertEqual({p["id"] for p in installed}, REQUIRED)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            build.compile_kit(path)
            self.assertEqual(installed, build.installed(path))
            for record in installed:
                key = record["id"]
                self.assertEqual(
                    (build.KIT / f"{key}.glb").read_bytes(), (path / f"{key}.glb").read_bytes(), key
                )
                self.assertFalse(record.get("collision_triangles"))
                self.assertFalse(record["moving"] or record["glass"])
        self.assertEqual(original, MATERIALS)

    def test_construction(self):
        for p in build.installed(build.KIT):
            name = p["id"]
            path = build.KIT / (name + ".glb")
            with self.subTest(part=name):
                faces = 0
                for t, n, uv, rgb in _attributes(path):
                    faces += len(t)
                    norm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                    area = np.linalg.norm(norm, axis=1)
                    self.assertTrue(np.all(area > 1.0e-9))
                    self.assertTrue(np.all(np.sum(n.mean(1) * norm, axis=1) > -area * 0.05))
                    self.assertTrue(np.allclose(np.linalg.norm(n, axis=-1), 1.0, atol=0.001))
                    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
                    self.assertTrue(np.all(abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1.0e-10))
                    self.assertTrue(np.isfinite(rgb).all())
                self.assertEqual(faces, p["triangles"])
                # Detect overlapping bolts, double-sided duplicates and
                # coincident end caps across material boundaries.
                t = np.round(C.mesh(path).astype(float), 5)
                indices = np.lexsort((t[:, :, 2], t[:, :, 1], t[:, :, 0]), axis=1)
                ordered = np.take_along_axis(t, indices[:, :, None], axis=1).reshape(-1, 9)
                self.assertEqual(len(np.unique(ordered, axis=0)), faces)

    def test_seated_people_and_walkable_surfaces(self):
        for part in ("iris", "lattice"):
            t = C.mesh(build.KIT / f"kt01_{part}.glb")
            self.assertLessEqual(t[:, :, 2].max(), 0.02)
            self.assertGreater(t[:, :, 2].min(), -0.014)
            self.assertLess(abs(t[:, :, :2]).max(), 0.986)
        seat = C.mesh(build.KIT / "kt01_basin.glb")
        self.assertGreater(seat[:, :, 1].min(), 0.09)
        self.assertLessEqual(seat[:, :, 1].max(), 1.14)
        self.assertLessEqual(abs(seat[:, :, 0]).max(), 1.977)

    def test_hit_order_and_shared_edge(self):
        q = np.array([[1.0, -1.0, -1.0], [1.0, 1.0, -1.0], [1.0, 1.0, 1.0], [1.0, -1.0, 1.0]])
        front = q[[[0, 1, 2], [2, 3, 0]]]
        planes = np.vstack((front + [3.0, 0.0, 0.0], front, front - [2.0, 0.0, 0.0]))
        rays = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, -0.23, 0.1]])
        distance, cosine = stays.intersect(planes, np.zeros(3), rays)
        self.assertEqual(distance[0], 1.0)
        self.assertEqual(cosine[0], 1.0)
        self.assertEqual(distance[2], 1.0)
        self.assertTrue(np.isinf(distance[1]))


class StreetSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads(build.OUT.read_text())

    def test_binding(self):
        doc = self.plan
        self.assertEqual(doc["schema"], SCHEMA)
        self.assertEqual(doc["site"], "mos_karran_v2")
        self.assertEqual(doc["base_seed"], 202612)
        self.assertEqual(doc["interiors_sha1"], sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest())
        ids = doc["block_part_ids"]
        self.assertEqual(ids, ["kt01_" + k for k in build.PIECES])
        self.assertEqual(doc["required"], [FOLDER + "/SM_" + k for k in ids])
        self.assertEqual(doc["blocks"], [FOLDER + "/SM_" + k + ".SM_" + k for k in ids])
        self.assertEqual(len(doc["instances"]), 2304)
        self.assertEqual(len(doc["mounts"]), len(doc["instances"]))
        live = craft.street()
        for i, label, *pose in doc["anchors"]:
            row = live["instances"][i]
            self.assertEqual(label, live["block_part_ids"][row[0]])
            self.assertEqual(row[2:], pose)
            self.assertNotEqual(label, WINDOW)
        self.assertFalse(any(k in doc for k in ("lights", "player_spots", "npc_spots", "walk_paths", "cuts")))

    def test_street_clearance_and_bearings(self):
        """Replay the accepted kit without repeating the search for rejected anchors."""
        s = Medina(build.KIT, list(build.PIECES))
        doc = self.plan
        marks = doc["anchors"]
        self.assertGreaterEqual(s.queries, 19495)
        self.assertTrue(len(s.volumes))
        active = Counter()
        before = Counter()
        occupied = {}
        for i in s.valid_anchors(FABRIC):
            contacts = list(stays.direct(s, i))
            occupied[i] = contacts
            active[i] = sum(map(bool, contacts))
            before[active[i]] += 1
        self.assertEqual(before, Counter({0: 83, 1: 70, 2: 44, 3: 8, 4: 6}))
        pending = None
        links = 0
        sockets = 0
        post_feet = 0
        pins = set()
        stock = dict(zip(stays.STOCK, rigging.BARS))
        parts = Counter()
        for row, details in zip(doc["instances"], doc["mounts"], strict=True):
            module, palette, x, y, z, yaw = row
            owner, other, pitch, scale = details
            name = doc["block_part_ids"][module][5:]
            host = marks[owner][0]
            mate = -1 if other == -1 else marks[other][0]
            self.assertEqual(palette, 0)
            self.assertNotIn(host, s.locked)
            self.assertNotIn(mate, s.locked)
            self.assertTrue(0.69 < scale < 1.35)
            m = Mount(host, name, (x, y, z), yaw, pitch, scale, mate)
            self.assertEqual(m, m.packed())
            exclusions = ()
            if pending is not None:
                self.assertIn(name, stock)
                self.assertEqual(host, pending.owner)
                self.assertTrue(0 <= mate < s.n and s.key(mate) in stays.WALLS)
                self.assertLessEqual(abs(m.pitch), 35.001)
                self.assertLessEqual(abs((m.yaw - pending.yaw + 180.0) % 360.0 - 180.0), 72.001)
                eye = pending.centre + pending.axes() @ rigging.EYE * pending.scale
                np.testing.assert_allclose(m.centre, eye, rtol=0.0, atol=1.1e-6)
                stop = np.asarray(m.centre) + m.axes()[:, 0] * stock[name] * scale
                # Verify the *serialized* end with an independent box/face
                # intersection in the bearing's local coordinates, not
                # another call to the rays used to find the bearing.
                point = np.linalg.solve(s.matrix(mate), stop - s.origin(mate))
                tri, lo, hi = C._record(s.city.files[s.pose(mate)[0]])
                margin = 0.00012
                mask = ((lo < point + margin) & (hi > point - margin)).all(1)
                self.assertTrue(C.intersects(tri[mask], point - margin, point + margin), (host, name, mate))
                self.assertGreater(stop[2] - s.origin(host)[2], 2.569)
                exclusions = (len(s.city.rows) - 1,)
                active[host] += 1
                links += 1
                pending = None
            elif name in ("pulley", "journal"):
                sockets += 1
                self.assertEqual(s.key(host), FABRIC)
                self.assertEqual(pitch, 0.0)
                pos = np.linalg.solve(s.matrix(host), m.centre - s.origin(host))
                corner = int(np.argmin(np.linalg.norm(stays.ENDS - pos, axis=1)))
                np.testing.assert_allclose(stays.ENDS[corner], pos, rtol=0.0, atol=1.1e-6)
                self.assertNotIn((host, corner), pins)
                pins.add((host, corner))
                existing = occupied[host][corner]
                if mate < 0:
                    self.assertFalse(existing)
                    pending = m
                else:
                    self.assertEqual(name, "pulley")
                    self.assertEqual(existing, [mate])
                    self.assertEqual(s.key(mate), LAMP)
                    post_feet += 1
            else:
                self.assertNotIn(name, stock)
                self.assertEqual(m, s.original(host, name).packed())
            reason = s.check(m, partner=mate, extra=exclusions, floorplate=s.key(host) == DECK)
            self.assertFalse(reason, (name, host, reason))
            parts[name] += 1
        self.assertIsNone(pending)
        self.assertEqual((sockets, links, post_feet), (429, 409, 20))
        self.assertEqual(Counter(active.values()), Counter({0: 2, 1: 3, 2: 77, 3: 58, 4: 71}))
        self.assertEqual(set(parts), set(build.PIECES))
        seats = {(m.owner, m.name) for m in s.used}
        for expected in (
            (1626, "madder"),
            (1626, "spill"),
            (2259, "scuppers"),
            (56043, "span"),
            (56070, "basin"),
            (2744, "winding"),
            (50685, "iris"),
            (2727, "rain"),
            (52971, "outrigger"),
        ):
            self.assertIn(expected, seats)
