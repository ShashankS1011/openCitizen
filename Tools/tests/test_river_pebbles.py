"""Check riverbed packing, signed normals, and original scan registration."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageChops, PngImagePlugin

from Tools.assets import prepare_river_pebbles as river
from Tools.assets.prepare_surface_scans import slope_correlation


class RiverPebbles(unittest.TestCase):
    def test_all_16_bit_codes_round_to_nearest_without_wrapping(self):
        data = np.arange(65536, dtype=np.uint16).reshape((256, 256))
        masks = Image.new("RGB", (256, 256), (24, 77, 129))
        packed = river.pack_height(masks, Image.fromarray(data))
        self.assertEqual(packed.mode, "RGBA")
        self.assertEqual(packed.getpixel((0, 0)), (24, 77, 129, 0))
        self.assertEqual(packed.getpixel((255, 255)), (24, 77, 129, 255))
        error = np.asarray(packed.getchannel("A"), dtype=np.int32) * 257 - data
        self.assertLessEqual(int(np.abs(error).max()), 128)
        with self.assertRaises(ValueError):
            river.pack_height(masks, Image.new("L", masks.size))
        with self.assertRaises(ValueError):
            river.pack_height(masks, Image.fromarray(data[1:]))

    def test_rebuild_ignores_source_gamma_on_data_and_preserves_orientation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = {key: root / f"{key}.png" for key in river.SHA256}
            out = root / "outputs"
            tags = PngImagePlugin.PngInfo()
            tags.add(b"sRGB", b"\x00")
            pixels = np.arange(18, dtype=np.uint8).reshape((2, 3, 3))
            for i, kind in enumerate(("diff", "nor_dx", "arm")):
                Image.fromarray(pixels + 63 * i).save(inputs[kind], pnginfo=tags)
            height = np.array([[0, 10, 220], [64, 128, 255]], dtype=np.uint16)
            Image.fromarray(height * 257).save(inputs["disp"], pnginfo=tags)
            river.prepare(inputs, out)
            first = {path.name: path.read_bytes() for path in out.iterdir()}
            self.assertEqual(set(first), {"T_Ganges_D.png", "T_Ganges_N.png", "T_Ganges_ARMH.png"})
            river.prepare(inputs, out)
            self.assertEqual(first, {path.name: path.read_bytes() for path in out.iterdir()})
            for i, tag in enumerate(("D", "N", "ARMH")):
                with Image.open(out / f"T_Ganges_{tag}.png") as image:
                    self.assertEqual("srgb" in image.info, tag == "D")
                    self.assertNotIn("gamma", image.info)
                    np.testing.assert_array_equal(np.asarray(image)[:, :, :3], pixels + 63 * i)
                    if tag == "ARMH":
                        np.testing.assert_array_equal(np.asarray(image.getchannel("A")), height)
            with self.assertRaises(ValueError):
                river.verify(inputs["disp"], river.SHA256["disp"])

    @unittest.skipUnless(river.OUTPUT.exists() and river.SOURCE.exists(), "No local 4K Ganges pack")
    def test_original_registered_maps_and_signed_dx_slopes(self):
        inputs = {key: river.original(key) for key in river.SHA256}
        normal = river.OUTPUT / "T_Ganges_N.png"
        for suffix, key in (("D", "diff"), ("N", "nor_dx"), ("ARMH", "arm")):
            with Image.open(river.OUTPUT / f"T_Ganges_{suffix}.png") as result, \
                    Image.open(inputs[key]) as source:
                self.assertEqual(result.size, (4096, 4096))
                self.assertEqual(result.mode, "RGBA" if key == "arm" else "RGB")
                delta = ImageChops.difference(source.convert("RGB"), result.convert("RGB"))
                self.assertIsNone(delta.getbbox())
                if key == "arm":
                    with Image.open(inputs["disp"]) as height:
                        code = np.asarray(result.getchannel("A"), dtype=np.int32)
                        error = code * 257 - np.asarray(height, dtype=np.int32)
                        self.assertLessEqual(int(np.abs(error).max()), 128)
                        self.assertAlmostEqual(float(np.median(code)) / 255, .461601, delta=.002)
        dx, dy = slope_correlation(normal, inputs["disp"], 512)
        self.assertGreater(min(dx, dy), .70)


if __name__ == "__main__":
    unittest.main()
