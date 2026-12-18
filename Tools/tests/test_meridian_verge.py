"""Exercise every repeatable planted edge against the actual Works GLBs."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import verge
from Tools.sites.city_gen_v2.nightlane import verify as nv
from Tools.sites.city_gen_v2.urban_blocks import fabrication, kit
from Tools.sites.city_gen_v2.urban_blocks.finish import STRENGTH


# Clear sitting positions in local metres. X runs along the curb, feet face -Y.
SITTING = {
    "seat": ((-1.097, 0.389, 0.493), (0.018, 0.331, 0.493), (0.919, 0.385, 0.493)),
    "tea": ((-1.39, 0.788, 0.551), (1.365, 0.788, 0.551)),
    "stoop": ((-0.464, 0.636, 0.557),),
}


def reserve(triangles, dimensions):
    width, depth, height = dimensions
    nv.geometry(
        triangles,
        dict(bounds_min=[-width * 0.5, 0.0, -0.08], bounds_max=[width * 0.5, depth, height]),
        "verge",
    )
    p, q = triangles.min((0, 1)), triangles.max((0, 1))
    # Leave expansion joints to every neighbour, even when a cap is repeated.
    if p[0] < -width * 0.5 + 0.01 or q[0] > width * 0.5 - 0.01 or p[1] < 0.01 or q[1] > depth - 0.01:
        raise ValueError("Overlapping frontage")
    if p[2] >= 0.0 or q[2] <= 0.04:
        raise ValueError("No root in slab")


class PlantedVerge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builders = {"ub49_" + short: build for short, build in verge.fittings()}
        if source := os.environ.get("VERGE_SOURCE"):
            cls.folder = Path(source)
            inventory = cls.folder / kit.MANIFEST
            if inventory.is_file():
                parts = json.loads(inventory.read_bytes())["parts"]
                cls.rows = {row["id"]: row for row in parts if row["id"] in cls.builders}
            else:
                cls.rows = {
                    name: json.loads((cls.folder / (name + ".json")).read_bytes()) for name in cls.builders
                }
        else:
            temp = tempfile.TemporaryDirectory()
            cls.addClassCleanup(temp.cleanup)
            cls.folder = Path(temp.name)
            cls.rows = {}
            for name, builder in cls.builders.items():
                m = fabrication.studio()
                builder(m)
                cls.rows[name] = kit.export(m, name, cls.folder)
        cls.art = {k: nv.faces(cls.folder, k) for k in cls.builders}
        cls.body = {k: nv.faces(cls.folder, k, True) for k in cls.builders}

    def test_catalogue_and_repeat_pitch(self):
        self.assertEqual(set(self.builders), set(verge.SIZES))
        self.assertEqual(set(verge.SIZES), set(verge.ROLES))
        self.assertEqual(set(verge.ROLES.values()), {"seat", "terrace", "tea", "service", "herbs", "stoop"})
        for name, role in verge.ROLES.items():
            w, d, h = verge.SIZES[name]
            self.assertEqual(w, 3.0 if role in ("herbs", "stoop") else 6.0)
            self.assertLessEqual(d, 2.2)
            self.assertLessEqual(h, 3.9)
        for arts in (self.body, self.art):
            bounds = {k: (t[:, :, 0].min(), t[:, :, 0].max()) for k, t in arts.items()}
            for left, (_, hi) in bounds.items():
                for right, (lo, _) in bounds.items():
                    pitch = 0.5 * (verge.SIZES[left][0] + verge.SIZES[right][0])
                    self.assertGreater(pitch + lo - hi, 0.02, (left, right))

    def test_pairs_fit_and_touch_the_paving(self):
        for key, dims in verge.SIZES.items():
            with self.subTest(key=key):
                row = self.rows[key]
                self.assertEqual(row["id"], key)
                self.assertFalse(row["glass"] or row["moving"])
                self.assertLessEqual(row["triangles"], 15000)
                self.assertLessEqual(row["collision_triangles"], 400)
                self.assertLessEqual(len(row["lights"]), 2)
                self.assertLessEqual(len(row["materials"]), 12)
                nv.lights(self.art[key], row)
                digest = hashlib.sha256()
                for t, field, suffix in (
                    (self.art[key], "triangles", ".glb"),
                    (self.body[key], "collision_triangles", "_c.glb"),
                ):
                    digest.update((self.folder / (key + suffix)).read_bytes())
                    self.assertEqual(len(t), row[field])
                    reserve(t, dims)
                    self.assertTrue(nv.connected(t), key + suffix)
                    # Actual triangles cross the local paving, instead of
                    # merely touching a bounding box with a decorative leaf.
                    self.assertTrue(np.any((t[:, :, 2].min(1) < 0.039) & (t[:, :, 2].max(1) > 0.041)))
                self.assertEqual(digest.hexdigest(), row["signature"])

    def test_clear_front_and_seat_heights(self):
        for key, role in verge.ROLES.items():
            w, _, _ = verge.SIZES[key]
            for t in (self.art[key], self.body[key]):
                lo, hi = np.array([-0.5 * w, -1.47, 0.04]), np.array([0.5 * w, 0.009, 2.14])
                self.assertFalse(nv.intersects(nv.near(t, lo, hi), lo, hi), key)
                for x, y, z in SITTING.get(role, ()):
                    lo = np.array([x - 0.292, y - 0.169, z + 0.034])
                    hi = np.array([x + 0.292, y + 0.116, z + 1.186])
                    self.assertFalse(nv.intersects(nv.near(t, lo, hi), lo, hi), key)
                    self.assertTrue(
                        nv.ray_hit(t, np.array([x, y, z + 0.036]), np.array([0.0, 0.0, -0.105])), key
                    )

    def test_uvs_materials_and_wear(self):
        for key in self.builders:
            with self.subTest(key=key):
                path = self.folder / (key + ".glb")
                for slot, values in measure(path).items():
                    for field, amount in values.items():
                        if field not in ("area_m2", "triangles"):
                            self.assertFalse(amount, (key, slot, field))
                raw = path.read_bytes()
                end = 20 + struct.unpack_from("<I", raw, 12)[0]
                doc = json.loads(raw[20:end])
                peak = np.zeros(2)
                for prim in doc["meshes"][0]["primitives"]:
                    material = doc["materials"][prim["material"]]
                    name = material["name"]
                    a = doc["accessors"][prim["attributes"]["COLOR_0"]]
                    b = doc["bufferViews"][a["bufferView"]]
                    self.assertEqual((a["type"], a["componentType"], a["normalized"]), ("VEC4", 5121, True))
                    rgba = np.frombuffer(raw, np.uint8, a["count"] * 4, end + 8 + b["byteOffset"]).reshape(
                        -1, 4
                    )
                    if name.startswith("MI_NL41_") or name == "MI_PBR_FoliageGreen":
                        paint = np.asarray(material["pbrMetallicRoughness"]["baseColorFactor"])
                        self.assertTrue((rgba == np.rint(paint * 255)).all(), name)
                    elif limits := STRENGTH.get(name.removeprefix("MI_PBR_")):
                        self.assertTrue((rgba[:, 2:] == (0, 255)).all(), name)
                        value = rgba[:, :2].max(axis=0)
                        self.assertTrue((value <= np.rint(np.asarray(limits) * 255)).all(), name)
                        peak = np.maximum(peak, value)
                    else:
                        self.assertTrue((rgba == 255).all(), name)
                self.assertTrue((peak > 40).all(), peak)

    def test_reject_unseated_or_oversize_parts(self):
        key = "ub49_verge_tea"
        t = self.art[key]
        w, d, h = verge.SIZES[key]
        with self.assertRaisesRegex(ValueError, "No root"):
            reserve(t + [0.0, 0.0, 0.08], (w, d, h))
        with self.assertRaisesRegex(ValueError, "outside the reserved envelope"):
            reserve(t + [0.113, 0.0, 0.0], (w, d, h))
        with self.assertRaisesRegex(ValueError, "outside the reserved envelope"):
            reserve(t + [0.0, -0.24, 0.0], (w, d, h))


if __name__ == "__main__":
    unittest.main()
