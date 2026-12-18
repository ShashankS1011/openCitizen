"""Offline tests for original-source checks and the Cheiridopsis texture pack."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import prepare_desert_succulent_maps as maps


class SucculentMaps(unittest.TestCase):
    def test_listing_rejects_changed_atlas_or_uvs(self):
        listing = {key: {"4k": {"png": maps.source_info(tag)}} for tag, (key, *_) in maps.MAPS.items()}
        listing["gltf"] = {s: {"gltf": {"include": {maps.ASSET + ".bin": {"md5": maps.MESH_MD5}}}}
                           for s in ("1k", "4k")}
        maps.check_listing(listing)
        listing["gltf"]["4k"]["gltf"]["include"][maps.ASSET + ".bin"]["md5"] = "other"
        with self.assertRaisesRegex(ValueError, "different geometry"):
            maps.check_listing(listing)
        listing["arm"]["4k"]["png"]["md5"] = "other"
        with self.assertRaisesRegex(ValueError, "revision changed"):
            maps.check_listing(listing)

    def test_verified_cache_and_failed_download(self):
        buffer = io.BytesIO()
        Image.fromarray(np.array([[65535]], dtype=np.uint16)).save(buffer, format="PNG")
        raw = buffer.getvalue()
        info = dict(url="https://example.invalid/alpha.png", size=len(raw), md5=hashlib.md5(raw).hexdigest())
        with tempfile.TemporaryDirectory() as folder, patch.object(maps, "source_info", return_value=info):
            cache = Path(folder)
            with self.assertRaises(FileNotFoundError):
                maps.original("Alpha", cache, False)
            with patch.object(maps, "request", return_value=io.BytesIO(raw[:-1] + b"x")):
                with self.assertRaisesRegex(ValueError, "MD5"):
                    maps.original("Alpha", cache, True)
            self.assertEqual(list(cache.iterdir()), [])
            with patch.object(maps, "request", return_value=io.BytesIO(raw)) as remote:
                path = maps.original("Alpha", cache, True)
                self.assertEqual(maps.original("Alpha", cache, False), path)
                self.assertEqual(path.read_bytes(), raw)
                remote.assert_called_once()

    def test_alpha_rounds_all_codes(self):
        values = np.arange(65536, dtype=np.uint16).reshape(256, 256)
        result = maps.alpha_codes(Image.fromarray(values))
        np.testing.assert_array_equal(result, np.rint(values / 257.).astype(np.uint8))

    def test_hidden_rgb_only_no_wrap(self):
        rgb = np.full((8, 10, 3), [128, 72, 32], dtype=np.uint8)
        alpha = np.full((8, 10), 255, dtype=np.uint8)
        alpha[:, :2] = 0
        rgb[:, :2] = 0
        rgb[:, -1] = [20, 255, 0]
        rgb[:, 2] = [0, 2, 0]
        alpha[:, 2] = 20
        original = rgb.copy()
        self.assertEqual(maps.extend_petals(rgb, alpha), 16)
        np.testing.assert_array_equal(rgb[:, 2:], original[:, 2:])
        np.testing.assert_array_equal(rgb[:, :2], original[:, 3:5])

    def test_registration_orientation_colorspace(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inputs = {tag: root / (tag + ".png") for tag in maps.MAPS}
            pixels = np.arange(48, dtype=np.uint8).reshape(4, 4, 3) + 32
            alpha = np.full((4, 4), 255, np.uint8)
            alpha[1, 1] = 0
            alpha[2, 1] = 63
            tags = PngImagePlugin.PngInfo()
            tags.add(b"sRGB", b"\x00")
            Image.fromarray(np.dstack([pixels, alpha])).save(inputs["D"])
            Image.fromarray(alpha.astype(np.uint16) * 257).save(inputs["Alpha"], pnginfo=tags)
            for tag in ("N", "ARM"):
                Image.fromarray(pixels).save(inputs[tag], pnginfo=tags)
            report = maps.prepare(inputs, root / "output", size=4)
            for tag, meta in report["maps"].items():
                with Image.open(root / "output" / meta["file"]) as result:
                    self.assertEqual(result.mode, "L" if tag == "Alpha" else "RGB")
                    self.assertEqual("srgb" in result.info, tag == "D")
                    if tag == "D":
                        np.testing.assert_array_equal(np.asarray(result)[alpha > 0], pixels[alpha > 0])
                    else:
                        np.testing.assert_array_equal(np.asarray(result), alpha if tag == "Alpha" else pixels)
            Image.fromarray(np.full((4, 4), 65535, np.uint16)).save(inputs["Alpha"])
            with self.assertRaisesRegex(ValueError, "not registered"):
                maps.prepare(inputs, root / "misaligned", size=4)

    @unittest.skipUnless((maps.OUTPUT / "manifest.json").exists(), "requires generated Cheiridopsis maps")
    def test_generated_maps_match_manifest(self):
        manifest = json.loads((maps.OUTPUT / "manifest.json").read_text())
        self.assertEqual(set(manifest["maps"]), set(maps.MAPS))
        for tag, meta in manifest["maps"].items():
            path = maps.OUTPUT / meta["file"]
            self.assertEqual(maps.digest(path, "sha256"), meta["sha256"])
            self.assertEqual(meta["source"]["md5"], maps.source_info(tag)["md5"])
            with Image.open(path) as image:
                self.assertEqual(image.size, (4096, 4096))
                self.assertEqual(image.mode, "L" if tag == "Alpha" else "RGB")
                self.assertEqual("srgb" in image.info, tag == "D")
                self.assertNotIn("gamma", image.info)
                for index, channel in enumerate(meta["channels"]):
                    self.assertEqual(list(image.getchannel(index).getextrema()), meta["ranges_unorm8"][channel])
        self.assertEqual(manifest["maps"]["D"]["transparent_texels_filled"], 110354)
        self.assertEqual(manifest["maps"]["ARM"]["ranges_unorm8"]["metalness"], [0, 0])


if __name__ == "__main__":
    unittest.main()
