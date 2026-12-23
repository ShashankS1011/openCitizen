"""Geometry, source orientation and channels of the ornamental plant collection."""

from hashlib import sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from Tools.sites.city_gen_v2.nursery import charts
from Tools.sites.city_gen_v2.nursery.__main__ import export, verify_surface
from Tools.unreal import import_meridian_nursery as nursery


class Nursery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # No downloaded art or UE editor is necessary for this round trip.
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.addClassCleanup(charts.profile.cache_clear)
        cls.addClassCleanup(charts.mask.cache_clear)
        cls.raw = Path(temp.name)
        cls.dest = cls.raw / "out"
        for i, name in enumerate(charts.SOURCES):
            folder = cls.raw / name / "textures"
            folder.mkdir(parents=True)
            for k, raw in enumerate(charts.MAPS.values()):
                im = Image.new("RGB", (1024, 1024), (43 + i * 31, 53 + k * 19, 233 - i))
                im.paste((0, 0, 0), (0, 0, 8, 1024))
                im.save(folder / f"{name}_{raw}_1k.jpg", quality=100, subsampling=0)
            alpha = Image.new("L", (1024, 1024), 255)
            alpha.paste(0, (0, 0, 16, 1024))
            key = "alpha" if i == 1 else "opacity"
            alpha.save(folder / f"{name}_{key}_1k.jpg", quality=100)
        export(cls.dest, cls.raw)
        cls.file = cls.dest / "meridian_nursery.json"
        cls.manifest = cls.file.read_bytes()

    def test_original_texels_borders_and_ue_normal(self):
        for tag, source in charts.MAPS.items():
            with Image.open(self.dest / f"T_Nursery_{tag}.png") as im:
                self.assertEqual(im.size, (2048, 2048))
                for i in range(4):
                    with Image.open(charts.tissue(self.raw, i, source)) as original:
                        r, g, b = original.getpixel((225, 573))
                    expected = r, (255 - g if tag == "N" else g), b
                    for x in (0, 225, 1023):
                        u, v = (charts.uv(i, np.array((x, 573))) * 2048).astype(int)
                        self.assertEqual(im.getpixel((u, v)), expected)

    def test_all_nine_survive_import_checks(self):
        parts = nursery.validate(self.dest)
        self.assertEqual({p["id"] for p in parts}, set(nursery.HOST))
        self.assertEqual(sum(p["materials"] == [nursery.MARSH] for p in parts), 2)

    def test_leaf_cannot_encroach_even_if_manifest_is_resigned(self):
        data = json.loads(self.manifest)
        p = data["parts"][0]
        file = self.dest / (p["id"] + ".glb")
        raw = file.read_bytes()
        self.addCleanup(self.file.write_bytes, self.manifest)
        self.addCleanup(file.write_bytes, raw)
        (length,) = struct.unpack_from("<I", raw, 12)
        doc = json.loads(raw[20 : 20 + length])
        pos = doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
        view = doc["accessors"][pos]["bufferView"]
        at = 28 + length + doc["bufferViews"][view]["byteOffset"]
        damaged = bytearray(raw)
        struct.pack_into("<f", damaged, at, 12.0)
        file.write_bytes(damaged)
        with self.assertRaisesRegex(ValueError, "Stale art"):
            nursery.validate(self.dest)
        p["sha256"] = sha256(damaged).hexdigest()
        self.file.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "outside surveyed clearance"):
            nursery.validate(self.dest)

    def test_half_uv_packing_and_position_precision(self):
        v = dict(
            POSITION=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
            NORMAL=[[0, 0, 1]] * 3,
            TEXCOORD_0=[[0.8, 0.2], [0.800001, 0.2], [0.2, 0.8]],
        )
        ix = np.array([[0, 1, 2]])
        with self.assertRaisesRegex(ValueError, "Collapsed UV"):
            verify_surface(v, ix)
        v["TEXCOORD_0"][1][0] = 0.85
        verify_surface(v, ix)
        v["POSITION"][1][0] = 0.000001
        with self.assertRaisesRegex(ValueError, "Nanite grid"):
            verify_surface(v, ix)
