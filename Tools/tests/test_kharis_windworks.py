"""CPU checks of the Mos Karris Windworks source meshes and site sidecar."""
from __future__ import annotations

from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ..sites.city_gen_v2.kharis_craft import survey
from ..sites.city_gen_v2.kharis_medina import SIDECARS, MANIFEST
from ..sites.city_gen_v2.kharis_windworks import build, clearance, layout
from ..sites.city_gen_v2.kharis_windworks.clay import Kiln, turn
from ..unreal.import_kharis_windworks import FOLDER, REQUIRED
from ..world.orbital_decks.clearance import intersects
from ..world.orbital_decks.deck_survey import mesh


def _model(name):
    return build.KIT/("kw01_"+name+".glb")


def _attributes(source):
    """Read the actual exported precision, including split UV seams."""
    data = source.read_bytes()
    end = 20+struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:end])

    def array(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        dtype = {5126:"<f4", 5121:"u1", 5125:"<u4"}[a["componentType"]]
        size = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4}[a["type"]]
        raw = np.frombuffer(data, dtype=dtype, offset=end+8+v["byteOffset"], count=size*a["count"])
        return raw.reshape(-1, size)

    for primitive in doc["meshes"][0]["primitives"]:
        i = array(primitive["indices"]).reshape(-1, 3)
        yield tuple(array(primitive["attributes"][key])[i].astype(float)
                    for key in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"))


class WindworksMath(unittest.TestCase):
    def test_segment_tangencies_and_zero_length_marks(self):
        box = np.array([[0., 0., 0.], [2., 2., 2.]])
        hit = clearance._slab
        self.assertTrue(hit(np.array([-5., .5, .5]), [6., .5, .5], box, box+1))
        self.assertTrue(hit(np.array([2., 2., 2.]), [2., 2., 2.], box, box+1))
        self.assertFalse(hit(np.array([-4., 1.2, .5]), [5., 1.2, .5], box, box+1))
        self.assertFalse(hit(np.array([0., 1.1, 0.]), [0., 1.1, 0.], box, box+1))

    def test_host_transforms_and_scaled_rail(self):
        row = [0, 0, 111., 65., 23., 90., 0., 0., 1.34]
        for side in (-1, 1):
            i, name, pose, scale = layout.mount(17, row, "vent", side, 2)
            np.testing.assert_allclose(pose, [111., 65.+side*3.375*1.34, 23., 270.])
            self.assertEqual((i, name, scale), (17, "vent", 1.34))
        np.testing.assert_allclose(clearance._calibrated(layout.RAIL, row, 0.)[8], [1., .90, .86])
        self.assertEqual(row[-1], 1.34)
        row[6] = 11.
        with self.assertRaises(ValueError):
            layout.mount(17, row, "vent", 1, 2)

    def test_repeatable_recipe(self):
        # Re-run the same source on the same platform without writing in
        # SourceAssets, and independently verify each file stamp.
        with TemporaryDirectory() as tmp:
            for name, make in build.PIECES.items():
                with self.subTest(name=name):
                    a, b = Kiln(), Kiln()
                    make(a)
                    make(b)
                    model = "kw01_"+name
                    left = a.export(model, Path(tmp))
                    right = b.export(model, Path(tmp))
                    self.assertEqual(left, right)
                    binary = (Path(tmp)/(model+".glb")).read_bytes()
                    self.assertEqual(left["signature"], sha256(binary).hexdigest())
                    (Path(tmp)/(model+".glb")).unlink()


class WindworksSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not build.KIT.exists() and not build.OUT.exists():
            raise unittest.SkipTest("Generate the optional Windworks kit first")
        cls.records = build.installed(build.KIT)
        cls.data = json.loads(build.OUT.read_text())

    def test_surface_bases_no_card_duplicates_or_collider(self):
        self.assertEqual({q["id"] for q in self.records}, REQUIRED)
        for record in self.records:
            name = record["id"]
            with self.subTest(name=name):
                file = build.KIT/(name+".glb")
                self.assertFalse(record["moving"] or record["glass"] or record.get("collision_triangles"))
                self.assertFalse((build.KIT/(name+"_c.glb")).exists())
                self.assertLessEqual(len(record["materials"]), 8)
                t, n, uv, c = (np.concatenate(x) for x in zip(*_attributes(file)))
                self.assertEqual(len(t), record["triangles"])
                self.assertTrue(np.all(c[:, :, 3] == 255))
                np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1., atol=2.e-6)
                face = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
                area = np.linalg.norm(face, axis=1)
                self.assertGreater(area.min(), 1.e-9)
                # Curved tubes have deliberately shared normals. All three
                # corners must remain in the face's forward hemisphere.
                agreement = np.einsum("ijk,ik->ij", n, face/area[:, None])
                self.assertGreater(agreement.min(), .12)
                u, v = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
                self.assertGreater(np.min(abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0])/area), .05)
                _, indices = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
                distinct = np.unique(np.sort(indices.reshape(-1, 3), axis=1), axis=0)
                self.assertEqual(len(distinct), len(t))

    def test_maintenance_and_foot_clearance(self):
        for name in layout.FITTINGS[layout.DOOR]:
            t = mesh(_model(name))
            self.assertFalse(intersects(t, [-.951, -.3, 0.], [.951, .55, 2.55]))
            self.assertFalse(intersects(t, [-.137, .203, 2.625], [.137, .845, 3.31]))
        for name in ("sail", "blue_sail", "lath"):
            # The original rolled lip reaches out to .824. Beyond its
            # bindings the projection leaves pedestrian headroom.
            t = mesh(_model(name))
            self.assertFalse(intersects(t, [-2., .9, 0.], [2., 2., 2.18]))
        for name in layout.FITTINGS[layout.ROOF]:
            t = mesh(_model(name)).reshape(-1, 3)
            r = np.linalg.norm(t[:, :2], axis=1)
            self.assertGreater(np.min(r), .52)
            self.assertLess(np.max(r), 1.86)
        rail = mesh(_model("turn"))
        self.assertLess(abs(rail[:, :, 1]).max(), .09)

    def test_live_walks_markers_cart_menus_and_occupied_seats(self):
        world = clearance.Street(build.KIT, build.PIECES)
        scene = survey.street()
        self.assertGreater(len(world.routes), len(scene["instances"])//4)
        def occupied(host, name):
            row = scene["instances"][host]
            return world.consider(layout.mount(host, row, name, 0, 0), add=False)
        self.assertIn("fs_street_lantern_post", occupied(2794, "sail"))
        self.assertIn("sh2_cantilever_balcony", occupied(2185, "blue_sail"))
        self.assertFalse(occupied(56068, "synth"))
        self.assertFalse(occupied(56163, "turn"))
        self.assertFalse(occupied(2950, "tidal"))

    def test_all_host_anchors_match_scaled_originals(self):
        source = survey.street()
        data = self.data
        self.assertEqual(data["schema"], "mos_karran_windworks_v1")
        self.assertEqual(data["interiors_sha1"], sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest())
        self.assertFalse(set(data) & {"walk_paths", "npc_spots", "player_spots", "homes", "lights"})
        self.assertEqual(len(data["instances"]), len(data["mounts"]))
        self.assertEqual(len(data["anchors"]), len({a[0] for a in data["anchors"]}))
        self.assertEqual(data["required"], [FOLDER+"/SM_"+q for q in data["block_part_ids"]])
        self.assertEqual(data["block_part_ids"], [q["id"] for q in self.records])
        for a in data["anchors"]:
            r = source["instances"][a[0]]
            self.assertEqual(a[1:], [source["block_part_ids"][r[0]], *r[2:]])
        counts = Counter()
        for row, owner in zip(data["instances"], data["mounts"]):
            a = data["anchors"][owner]
            self.assertEqual((len(row), row[1]), (6, 0))
            part = data["block_part_ids"][row[0]][5:]
            self.assertIn(part, layout.FITTINGS[a[1]])
            counts[part] += 1
            local = (np.array(row[2:5])-a[2:5]) @ turn(a[5])
            if a[1] == layout.GATE:
                self.assertAlmostEqual(abs(local[0]), 3.375*(a[8] if len(a)==9 else 1.), places=5)
                self.assertLess(np.linalg.norm(local[1:]), .00001)
            else:
                self.assertLess(np.linalg.norm(local), .00001)
            step = 90. if a[1] == layout.ROOF else 180. if a[1] == layout.GATE else 360.
            self.assertAlmostEqual((a[5]-row[5])/step, round((a[5]-row[5])/step), places=6)
        self.assertEqual(set(counts), set(build.PIECES))

    def test_replay_full_site(self):
        self.assertEqual(build.packed(build.layer(build.KIT)), build.OUT.read_text())
