"""Offline checks for the seven generic terrain textures. No editor or network required."""
from __future__ import annotations

import functools
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

import numpy as np
from PIL import Image, PngImagePlugin

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Tools.assets import prepare_ground_foundation as ground


def gray_alpha16(height, alpha):
    """An LA16 PNG with a vertical prediction filter and independent alpha."""
    def chunk(name, data):
        return (struct.pack(">I", len(data)) + name + data
                + struct.pack(">I", zlib.crc32(name + data)))

    h, w = height.shape
    codes = np.dstack((height, alpha)).astype(">u2").view(np.uint8).reshape(h, 4*w)
    filtered = np.vstack((codes[:1], codes[1:] - codes[:-1]))
    header = struct.pack(">IIBBBBB", w, h, 16, 4, 0, 0, 0)
    lines = b"".join(b"\x02" + row.tobytes() for row in filtered)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(lines)) + chunk(b"IEND", b""))


def pin(data):
    return len(data), hashlib.md5(data, usedforsecurity=False).hexdigest()


class GroundFoundation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def material(self, size=64):
        y, x = np.mgrid[:size, :size]
        h = .5 + .35*np.sin(x * (2*np.pi/size)) * np.cos(y * (6*np.pi/size))
        v, u = np.gradient(h * size)
        n = np.dstack((-.07*u, -.07*v, np.ones_like(h)))
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        values = {
            "nor_dx": np.rint(127.5 * (1+n)).astype(np.uint8),
            "diff": np.dstack((x*3, y*3, 255-x, (x+y)*2)).astype(np.uint8),
            "arm": np.dstack((255-y, x * 2, x+y)).astype(np.uint8),
            "disp": np.rint(h * 65535).astype(np.uint16),
        }
        tags = PngImagePlugin.PngInfo()
        tags.add(b"sRGB", b"\x00")
        paths = {}
        for kind, pixels in values.items():
            paths[kind] = self.root / (kind + ".png")
            Image.fromarray(pixels).save(paths[kind], pnginfo=tags)
        return paths, values

    def test_originals_pinned_with_matching_masks_and_height(self):
        self.assertEqual(set(ground.LAYERS), {"Grass", "Forest", "Rock", "Sand", "Snow", "Dry", "Bare"})
        for spec in ground.LAYERS.values():
            self.assertEqual(set(spec["pins"]), {"diff", "nor_dx", "arm", "disp"})
            self.assertGreater(spec["width_m"], 0.)
            for size, digest in spec["pins"].values():
                self.assertGreater(size, 0)
                self.assertRegex(digest, r"^[0-9a-f]{32}$")
        self.assertEqual(ground.LAYERS["Forest"]["asset"], "forrest_ground_01")
        self.assertEqual(ground.LAYERS["Rock"]["width_m"], 2.7)
        self.assertEqual(ground.LAYERS["Bare"]["width_m"], 1.5)

    def test_all_gray_alpha_codes_keep_low_byte_and_ignore_alpha(self):
        height = np.arange(65536, dtype=np.uint16).reshape(256, 256)
        payload = gray_alpha16(height, np.rot90(height))
        path = self.root / "snow.png"
        path.write_bytes(payload)
        np.testing.assert_array_equal(ground.displacement(path), height)
        self.assertEqual(path.read_bytes(), payload)
        Image.new("L", (8, 8)).save(path)
        with self.assertRaises(ValueError):
            ground.displacement(path)

    def test_dx_registration_scale_and_linear_mean(self):
        paths, values = self.material()
        summary = ground.prepare("Rock", paths, self.root, edge=64)
        self.assertEqual(summary["size_px"], [64, 64])
        self.assertAlmostEqual(summary["scale_per_m"], .07, delta=.0002)
        self.assertAlmostEqual(summary["datum"], .5, delta=1/65535)
        self.assertGreater(min(summary["normal_agreement"]), .999)
        d = values["diff"][:, :, :3].astype(np.float64)/255.
        linear = np.where(d <= .04045, d/12.92, ((d+.055)/1.055)**2.4)
        np.testing.assert_allclose(summary["mean_linear"], linear.mean((0, 1)), atol=1.e-7)
        for suffix, kind in (("D", "diff"), ("N", "nor_dx"), ("A", "arm")):
            self.assertEqual(summary["files"][suffix], f"T_Rock_{suffix}.png")
            with Image.open(self.root / summary["files"][suffix]) as result:
                self.assertEqual("srgb" in result.info, suffix == "D")
                self.assertEqual(result.mode, "RGBA" if suffix == "A" else "RGB")
                np.testing.assert_array_equal(np.asarray(result)[:, :, :3], values[kind][:, :, :3])
                if suffix == "A":
                    expected = np.rint(values["disp"] / 257.).astype(np.uint8)
                    np.testing.assert_array_equal(np.asarray(result.getchannel("A")), expected)
        flipped = values["nor_dx"].copy()
        flipped[:, :, 1] = 255 - flipped[:, :, 1]
        with self.assertRaisesRegex(ValueError, "DirectX"):
            ground.profile(Image.fromarray(flipped), values["disp"])
        with self.assertRaisesRegex(ValueError, "size"):
            ground.prepare("Rock", paths, self.root, edge=32)

    def test_cache_verification_and_atomic_publication(self):
        paths, _ = self.material()
        data = {k: p.read_bytes() for k, p in paths.items()}
        spec = dict(ground.LAYERS["Forest"], pins={k: pin(b) for k, b in data.items()})
        out = self.root / "output"
        cache = self.root / "cache"

        def fetch(request, timeout):
            self.assertGreater(timeout, 0)
            for key, payload in data.items():
                if request.full_url == f"{ground.CDN}/forrest_ground_01/forrest_ground_01_{key}_4k.png":
                    return io.BytesIO(payload)
            self.fail(request.full_url)

        small = functools.partial(ground.prepare, edge=64)
        with (patch.dict(ground.LAYERS, {"Forest": spec}),
              patch.object(ground, "prepare", small),
              patch.object(ground, "urlopen", side_effect=fetch) as get):
            manifest = ground.build(["Forest"], out, cache, True)
            self.assertEqual(get.call_count, 4)
            self.assertEqual(manifest, json.loads((out / "manifest.json").read_text()))
            hashes = manifest["layers"]["Forest"]["source_sha256"]
            self.assertEqual(hashes, {k: hashlib.sha256(v).hexdigest() for k, v in data.items()})
            first = {p.name: p.read_bytes() for p in out.iterdir()}
            ground.build(["Forest"], out, cache, False)
            self.assertEqual(get.call_count, 4)
            self.assertEqual(first, {p.name: p.read_bytes() for p in out.iterdir()})
            original = cache / spec["asset"] / "forrest_ground_01_arm_4k.png"
            original.write_bytes(b"incorrect")
            with self.assertRaisesRegex(ValueError, "pinned"):
                ground.build(["Forest"], out, cache, True)
            self.assertEqual(first, {p.name: p.read_bytes() for p in out.iterdir()})
            self.assertEqual(original.read_bytes(), b"incorrect")

    def test_failed_download_leaves_no_partial_file(self):
        with patch.object(ground, "urlopen", return_value=io.BytesIO(b"truncated")):
            with self.assertRaises(ValueError):
                ground.original(self.root, "rock_face_03", "disp", pin(b"complete"), True)
        self.assertFalse(any(p.is_file() for p in self.root.rglob("*")))


if __name__ == "__main__":
    unittest.main()
