"""Rebuild the optional static span kit entirely in memory and check its contract."""

from collections import Counter
import json
import math
import unittest

import numpy as np

from ..sites.city_gen_v2.viaduct import crossheads, flutes, foundry, keel, kit, survey
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_viaduct as importer
from .test_meridian_fittings import Directory


class Export(Directory):
    def __truediv__(self, name):
        return Export(self.data, name)

    def exists(self):
        return self.name in self.data


def triangles(blob):
    end = 20 + int.from_bytes(blob[12:16], "little")
    doc = json.loads(blob[20:end])

    def read(i, count, dtype="<f4"):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        offset = end + 8 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(blob, dtype, a["count"] * count, offset).reshape(-1, count)

    for p in doc["meshes"][0]["primitives"]:
        attr = p["attributes"]
        ix = read(p["indices"], 1, "<u4").reshape(-1, 3)
        yield (read(attr["POSITION"], 3)[ix], read(attr["NORMAL"], 3)[ix], read(attr["TEXCOORD_0"], 2)[ix])


def area(uv):
    u, v = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]


class Viaduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = Export()
        cls.parts = kit.compile_kit(cls.files)
        cls.lines, cls.origins = survey.collect()
        cls.city = json.loads(survey.BASE.read_bytes())
        cls.layer = kit.layer()

    def test_only_matching_decks_and_poses(self):
        data = self.layer
        rows = data["instances"]
        angles = data["slopes"]
        if kit.LAYER.is_file():
            self.assertEqual(data, json.loads(kit.LAYER.read_bytes()))
        self.assertEqual(set(data), {"schema", "required", "blocks", "block_part_ids", "instances", "slopes"})
        self.assertEqual((len(rows), len(angles)), (1519, 1519))
        names = data["block_part_ids"]
        self.assertEqual([p["id"] for p in self.parts], names)
        self.assertEqual(data["blocks"], [f"{kit.FOLDER}/SM_{k}.SM_{k}" for k in names])
        for i, key in enumerate(survey.TILES):
            row = self.city["instances"][key]
            self.assertEqual(self.city["block_part_ids"][row[0]], f"meridian_next_chunk_{key:02d}")
            self.assertEqual(rows[i][2:], row[2:])
            self.assertEqual(angles[i], 0.0)
        tracks = self.city["high_line"]["lines"]
        expected = 0xCE555717DBCFCAA5
        self.assertEqual(kit.fingerprint(tracks, rows, angles), expected)
        altered = [*angles]
        altered[43] += 0.003
        self.assertNotEqual(kit.fingerprint(tracks, rows, altered), expected)
        route = [dict(tracks[0], track=tracks[0]["track"][1:]), *tracks[1:]]
        self.assertNotEqual(kit.fingerprint(route, rows, angles), expected)
        self.assertTrue(all(len(r) == 6 and r[1] == 0 and np.isfinite(r).all() for r in rows))

    def test_materials_and_budget(self):
        self.assertEqual(importer.validate(self.files), self.parts)
        count = Counter(r[0] for r in self.layer["instances"])
        self.assertEqual(len(count), 20)
        self.assertLess(sum(len(v) for v in self.files.data.values()), 21 * 1024**2)
        self.assertLess(sum(p["triangles"] for p in self.parts), 245000)
        self.assertLess(sum(p["triangles"] * count[i] for i, p in enumerate(self.parts)), 1900000)
        self.assertLessEqual(max(len(p["materials"]) for p in self.parts), 10)
        for p in self.parts:
            if p["id"] in importer.SKINS:
                self.assertEqual(len(p["materials"]), 6)
            self.assertFalse(p["glass"] or p["moving"] or p.get("collision_triangles"))
        blob = self.files.data
        extra = Export({**blob, "hv37_return_c.glb": b"unasked physics"})
        with self.assertRaises(ValueError):
            importer.validate(extra)
        with self.assertRaises(ValueError):
            importer.validate(self.files, {"MI_PBR_PaintedSteel"})

    def test_normals_and_metric_uvs_survive_half_precision(self):
        for p in self.parts:
            skin = p["id"] in importer.SKINS
            for t, n, uv in triangles(self.files.data[p["id"] + ".glb"]):
                self.assertTrue(np.isfinite(np.concatenate((t, n, uv), axis=2)).all())
                geometric = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                twice_area = np.linalg.norm(geometric, axis=1)
                self.assertGreater(twice_area.min(), 0.00035)
                self.assertLess(np.abs(np.linalg.norm(n, axis=2) - 1.0).max(), 2.0e-6)
                cosine = (geometric[:, None, :] * n).sum(2) / twice_area[:, None]
                self.assertGreater(cosine.min(), 0.995)
                # One tile covers four metres. Bent shells carry the grain
                # along their arc. The blocks use strongest-axis projection.
                density = np.abs(area(uv)) * 16.0 / twice_area
                self.assertGreater(density.min(), 0.95 if skin else 0.57)
                self.assertLess(density.max(), 1.06)
                for v in (0.0, 1.0):
                    chart = uv - np.float32([0.0, v])
                    self.assertGreater(np.min(area(chart) * area(chart.astype("f2").astype("f4"))), 0.0)

    def test_sweep_and_tile_seams(self):
        self.assertEqual(sum(len(v.tiles) for v in self.lines), 6439)
        self.assertAlmostEqual(sum(line.run[-1] for line in self.lines), 22556.0, delta=1.0)
        for line in self.lines:
            kept = line.knots()
            self.assertTrue(set(np.flatnonzero(np.diff(line.tiles)) + 1) <= set(kept))
            for y in (-5.7, 0.0, 5.7):
                path = line.samples[:, :3] + y * line.normal()
                for a, b in zip(kept, kept[1:]):
                    self.assertLessEqual(b - a, 5)
                    p = path[a:b] - path[a]
                    direction = path[b] - path[a]
                    distance = np.linalg.norm(np.cross(p, direction), axis=1) / np.linalg.norm(direction)
                    self.assertLessEqual(distance.max(), survey.FIT + 1.0e-7)
            for key, slot, p, n, uv in keel.courses(line):
                self.assertTrue(np.array_equal(key, line.tiles[np.asarray(kept[:-1])]))
                for table in (p, n, uv):
                    first = table[:, (1, 2)]
                    second = np.roll(table[:, (0, 3)], -1, axis=0)
                    error = first - second
                    if not line.closed:
                        error = error[:-1]
                    if table is uv:
                        error -= np.round(error)
                    self.assertLess(np.abs(error).max(), 0.000001)
            self.assertLess(max(z for shape, _ in keel.profiles() for _, z in shape), 0.71)

    def test_support_connection_and_street_clearance(self):
        anchors = {}
        for line in self.lines:
            columns = set(np.flatnonzero(line.samples[:-1, 7]))
            frames = list(kit.frames(line))
            self.assertEqual(len(dict(frames)), len(frames))
            self.assertEqual({i for i, k in frames if k in ("seat", "crown")}, columns)
            self.assertEqual([i for i, k in frames if k == "return"], [] if line.closed else [0, len(line.tiles)])
            self.assertFalse(line.samples[list(columns), 4].any())
            for i in columns:
                anchors[(line.name, i)] = line.samples[i]
        posts = list(flutes.panels())
        self.assertEqual((len(anchors), len(posts)), (533, 523))
        beds = flutes.floors()
        for line, i, h in posts:
            s = anchors[(line.name, i)]
            for landmark in ((-359.89, 805.91), (-307.72, 857.70)):
                self.assertGreater(math.dist(s[:2], landmark), 0.1)
            self.assertGreater(h - beds[(line.name, i)], 0.255)
            # The original cast post changes section between its buried
            # foundation and the throat. Check every front and folded arris
            # against that actual section rather than an average box.
            points = np.asarray([p for _, p in flutes.plates(line, i, h, s[:3])]).reshape(-1, 3)
            a, b = s[5:7]
            xy = points[:, :2] @ np.array(((a, -b), (b, a)))
            v = (-5.2 - points[:, 2]) / (s[2] - s[3] - 1.70)
            section = np.column_stack((0.95 + 0.1 * v, 1.35 - 0.2 * v))
            delta = (np.abs(xy) - section).max(1)
            self.assertLess(delta.max(), 0.052)
            self.assertLess(delta.min(), -0.011)
            self.assertGreater(points[:, 2].min() + s[2], h - 0.0001)

    def test_each_hanger_is_keyed_into_the_original_girder(self):
        # Use the exported vertices, including mirroring and span-local axes.
        # The original side face slopes from 5.25 m at -0.75 to 5.55 at 1.35.
        # Both end shoes and all intermediate keys seat through the new skin.
        tested = 0
        for span in foundry.BRIDGES:
            p = foundry.sample(span)
            vertex = read_triangles(self.files.data["hv37_" + span.name + ".glb"]).reshape(-1, 3)
            n = len(p)
            panels = round(n / 4)
            for j in range(panels + 1):
                row = p[round(j * (n - 1) / panels)]
                x, y, z = (vertex - (row[:3] - span.origin)).T
                u = x * row[5] + y * row[6]
                v = y * row[5] - x * row[6]
                width = 1.49 if j in (0, panels) else 0.31
                for hand in (-1, 1):
                    inside = (np.abs(u) < width) & (v * hand > 4.75) & (z > -0.82) & (z < -0.12)
                    depth = (5.25 + (0.75 + z) / 7.0 - hand * v)[inside]
                    self.assertGreater(depth.size, 0)
                    self.assertGreater(depth.max(), 0.085)
                    tested += 1
        self.assertEqual(tested, 54)

    def test_transfer_arms_share_existing_bearings(self):
        joints = list(crossheads.joints())
        self.assertEqual(len(joints), 13)
        for joint in joints:
            self.assertTrue(self.lines[0].samples[joint.pier, 7])
            self.assertGreater(joint.lift, 8.1)
            self.assertLess(abs(joint.offset), 11.1)
        ring = self.lines[1]
        old = ring.run[np.array([2553, 2735])]
        active = np.array([j.run for j in joints if j.upper == ring.name])
        self.assertGreater(old[1] - old[0], 637.0)
        self.assertLess(np.diff(np.sort(np.r_[old, active])).max(), 78.0)
        for span in foundry.BRIDGES:
            support = foundry.abutment(span)
            self.assertGreater(support.lift, 7.7)
            p, y, z = foundry.profile(span)
            self.assertGreater(y.min(), 5.97)
            self.assertGreater((z - p[:, 2]).min(), 0.7)
            self.assertTrue(np.all((z - p[:, 2]) < 25.0))
            mesh = read_triangles(self.files.data["hv37_" + span.name + ".glb"])
            # The upstream girder can descend below ring grade. Check both
            # reference floors and the higher ring-specific floor at the portal.
            xyz = mesh.reshape(-1, 3) + span.origin
            at_ring = np.linalg.norm(xyz[:, :2] - support.base[:2], axis=1) < 14.0
            self.assertTrue(at_ring.any())
            self.assertGreater(xyz[at_ring, 2].min(), support.base[2] - 2.05)
            self.assertGreater(xyz[~at_ring, 2].min(), p[:, 2].min() - 1.52)


if __name__ == "__main__":
    unittest.main()
