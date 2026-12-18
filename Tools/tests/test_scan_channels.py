"""Check the signed surface-scan convention and the real packed material data."""
import json
import tempfile
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from Tools.assets import prepare_surface_scans as pack
from Tools.assets import prepare_surface_optics as optics


class ScanChannels(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.dir = Path(scratch.name)

    def image(self, name, pixels):
        path = self.dir / (name + ".png")
        Image.fromarray(pixels).save(path)
        return path

    def test_signs_from_height_or_normal_only(self):
        # Non-separable, so the normal-only mixed derivatives carry a sign.
        y, x = np.mgrid[:96, :96] * (2 * np.pi / 96)
        height = .5 + .31 * np.sin(2*x + .15) * np.cos(3*y - .7)
        ref = self.image("height", np.rint(65535 * height).astype(np.uint16))
        np.testing.assert_allclose(pack.channel(ref, 96), height, atol=1/65535)
        dy, dx = np.gradient(height)
        for direction in (-1, 1):
            normal = np.dstack((-dx, -direction*dy, np.full_like(dx, .115)))
            normal /= np.linalg.norm(normal, axis=2)[:, :, None]
            path = self.image("normal", pack.quantize(.5 + .5*normal))
            horizontal, vertical = pack.slope_correlation(path, ref, 96)
            self.assertGreater(horizontal, .99)
            self.assertGreater(vertical * direction, .99)
            self.assertGreater(pack.cross_slope(path, 96) * direction, .93)

    def test_each_channel_stays_independent(self):
        ao = np.asarray([[1., .75], [.5, 0.]])
        packed = pack.combine(ao, .35+ao*.1, 1.-ao, 1.-ao, np.flipud(ao))
        self.assertEqual(packed.dtype, np.uint8)
        np.testing.assert_array_equal(packed[:, :, 0], pack.quantize(ao*(1.-.26*ao)))
        np.testing.assert_array_equal(packed[:, :, 1], pack.quantize(.35+ao*.1))
        np.testing.assert_array_equal(packed[:, :, 2], pack.quantize(1.-ao))
        np.testing.assert_array_equal(packed[:, :, 3], pack.quantize(np.flipud(ao)))

    def test_spectral_maps_use_source_colour_space_once(self):
        spec = self.image("forest_specular", np.full((48,48), 56, np.uint8))
        snow = self.image("Snow_4K_T", np.full((48,48), 128, np.uint8))
        spot = np.zeros((48,48), dtype=np.uint8)
        spot[12:36,12:36] = 220
        bump = self.image("Bump", spot)
        channels = optics.optics({"specular": str(spec), "other": str(snow), "bump": str(bump),
                                  "displacement": "height.exr"}, 48)
        # 56 sRGB is ~4% reflectance. UE Specular 0.5 represents 4%.
        self.assertAlmostEqual(float(channels[0,0,0])/255., .495, delta=.006)
        self.assertAlmostEqual(float(channels[0,0,1])/255., .216, delta=.003)
        self.assertGreater(channels[12,12,2], 128)
        self.assertLess(channels[11,11,2], 128)
        self.assertIsNone(optics.optics({"other":"unknown.png", "bump":str(bump)}, 48))
        self.assertIsNone(optics.optics({"gloss":"auxiliary.jpg"}, 48))

    def test_native_rectangular_scan_keeps_pixel_registration_and_metres(self):
        y, x = np.mgrid[:96, :24] * (2 * np.pi / 24)
        height = .5 + .32 * np.sin(x) * np.cos(y)
        dy, dx = np.gradient(height)
        normal = np.dstack((-dx, dy, np.full_like(dx, .22)))
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        raw = np.rint(height * 65535).astype(np.uint16)
        orm = pack.quantize(np.dstack((height, 1-height, height*.4)))
        inputs = {"displacement": self.image("height", raw),
                  "normal": self.image("normal", pack.quantize(.5 + .5 * normal)),
                  "orm": self.image("orm", orm), "bump": self.image("fine", raw),
                  "other": self.image("Snow_T", raw)}
        asset = {"asset_id": "snow_road", "category": "surfaces", "staged_dir": str(self.dir),
                 "planned_ue_path": "/Game/Soil/Snow.MI", "texture_maps": {k: str(p) for k,p in inputs.items()}}
        (self.dir / "meta.json").write_text(json.dumps(
            {"maps": [{"physicalSize": "4x16"}], "displacementScale": 3.5}))
        record = pack.generate(asset, None, self.dir, False)
        self.assertTrue(record["flip_green"])
        self.assertEqual(record["resolution"], 96)
        self.assertEqual(record["size_px"], (24, 96))
        self.assertEqual(record["slope_size_px"], (24, 96))
        with Image.open(self.dir / record["packed"]) as packed:
            pixels = np.asarray(packed)
            np.testing.assert_array_equal(pixels[:, :, :3], orm)
            np.testing.assert_array_equal(pixels[:, :, 3], np.rint(raw / 257.))
        optical = optics.optics(asset["texture_maps"])
        self.assertEqual(optical.shape, (96, 24, 3))
        np.testing.assert_array_equal(optical[:, :, 1], pack.quantize(optics.linearize(raw / 65535.)))
        override = pack.generate(asset, 32, self.dir, False)
        self.assertEqual(override["size_px"], (32, 32))
        with Image.open(self.dir / override["packed"]) as packed:
            self.assertEqual(packed.size, (32,32))
        calibration = self.dir / "surface_scales.json"
        pack.write_calibration({"snow_road": record}, calibration)
        entry = json.loads(calibration.read_text())["T_SnowRoad_BC"]
        self.assertEqual((entry["width"], entry["height"], entry["range"]), (4.,16.,.035))
        self.assertEqual(entry["size_px"], [24, 96])
        self.assertEqual(entry["resolution"], 96)

    def test_lower_resolution_channels_are_not_upsampled_by_default(self):
        small = self.image("spec", np.full((64, 32), 55, np.uint8))
        large = self.image("Ice_T", np.full((128, 64), 98, np.uint8))
        native = optics.optics({"specular": str(small), "other": str(large)})
        self.assertEqual(native.shape, (64, 32, 3))
        self.assertEqual(pack.probe_size((1024,4096),1024), (256,1024))
        self.assertEqual(pack.probe_size((128,64),512), (128,64))
        square = self.image("square",np.full((64,64), 123, np.uint8))
        with self.assertRaises(ValueError):
            pack.native_size([small, square])

    def test_fine_relief_retries_only_an_ambiguous_orientation(self):
        # At 2.5 pixels per groove a 512-pixel probe aliases this signal
        # and reverses X. Sampling the actual grid restores both signs.
        uv = np.arange(768, dtype=np.float32) * (2*np.pi)
        (self.dir / "meta.json").write_text(json.dumps({"physicalSize": "2x2"}))
        orm = self.image("masks", np.zeros((768, 768, 3), np.uint8))
        for period, probe in ((12., 512), (2.5, 768)):
            with self.subTest(period=period):
                h = .5 + .24*np.cos(uv[None, :]/period) + .24*np.sin(uv[:, None]/period)
                dy, dx = np.gradient(h)
                n = np.dstack((-dx, dy, np.full_like(dx, .25)))
                n /= np.linalg.norm(n, axis=2, keepdims=True)
                asset = {"asset_id": "fine", "category": "surfaces", "staged_dir": str(self.dir),
                         "planned_ue_path": "/Game/Soil/Fine.MI",
                         "texture_maps": {"orm": str(orm),
                                          "normal": str(self.image("n", pack.quantize(.5+.5*n))),
                                          "bump": str(self.image("b", pack.quantize(h)))}}
                result = pack.generate(asset, None, self.dir, True)
                self.assertEqual(result["slope_size_px"], (probe, probe))
                self.assertTrue(result["flip_green"])
                self.assertGreater(result["slope"][0], .95)
                self.assertLess(result["slope"][1], -.95)
                self.assertFalse((self.dir / "T_Fine_ORM.png").exists())

    @unittest.skipUnless((optics.OUT/"manifest.json").exists(), "No extra optical maps installed")
    def test_measured_auxiliary_maps_bind_by_exact_prefix(self):
        table = json.loads(pack.CALIBRATION.read_text())
        assets = json.loads(pack.INVENTORY.read_text())["assets"]
        manifest = json.loads((optics.OUT/"manifest.json").read_text())
        needed = {a["asset_id"]: optics.select(a["texture_maps"]) for a in assets if a["category"] == "surfaces"}
        self.assertEqual(set(manifest), {k for k, v in needed.items() if any(v.values())})
        for key, data in manifest.items():
            name = data["name"]
            self.assertEqual(set(data["channels"]), {k for k, v in needed[key].items() if v})
            self.assertEqual(table[name.removesuffix("_Optics") + "_BC"]["path"] + "_Optics",
                             data["folder"] + "/" + name)
            with Image.open(optics.OUT/data["file"]) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertEqual(im.size, tuple(data.get("size_px", (2048, 2048))))
                self.assertEqual(max(im.size), data.get("resolution", 2048))
                for i, tag in enumerate(("specular", "transmission", "bump")):
                    if tag in data["channels"]:
                        lo, hi = im.getchannel(i).getextrema()
                        self.assertGreater(hi-lo, 4)

    def test_physical_units_and_metadata_fallback(self):
        path = self.dir / "scan.json"
        path.write_text(json.dumps({"maps": [{"physicalSize":"3.6x3.6"}], "displacementScale":4.3}))
        width, height, depth = pack.dimensions(self.dir)
        self.assertAlmostEqual(width, 3.6)
        self.assertAlmostEqual(height, 3.6)
        self.assertAlmostEqual(depth, .043)
        path.write_text(json.dumps({"physicalSize":"1.25x1.25"}))
        self.assertEqual(pack.dimensions(self.dir), (1.25, 1.25, 0.))

    def test_all_surface_keys_resolve_in_runtime(self):
        catalog = json.loads(pack.INVENTORY.read_text())["assets"]
        table = json.loads(pack.CALIBRATION.read_text())
        surfaces = [r for r in catalog if r["category"] == "surfaces"]
        self.assertGreaterEqual(len(surfaces), 20)
        self.assertEqual(len(surfaces), len(table))
        for r in surfaces:
            key = "T_" + "".join(s.capitalize() for s in r["asset_id"].split("_"))
            with self.subTest(key=key):
                row = table[key+"_BC"]
                self.assertTrue(row["path"].startswith("/Game/Materials/Megascans/Surfaces/"))
                self.assertEqual(row["path"].split("/")[-1], key)
                self.assertTrue(.05 <= row["width"] <= 40.)
                self.assertTrue(0. <= row["datum"] <= 1.)
                self.assertTrue(0. <= row["range"] < 2.)
                self.assertEqual(row["range"] > 0., bool(r["texture_maps"].get("displacement")
                                                          or r["texture_maps"].get("bump")))

    @unittest.skipUnless((pack.OUT/"manifest.json").exists(), "No generated scan packs installed")
    def test_installed_masks_match_calibrations(self):
        manifest = json.loads((pack.OUT/"manifest.json").read_text())
        table = json.loads(pack.CALIBRATION.read_text())
        size = manifest["resolution"]
        self.assertGreaterEqual(size, 2048)
        catalog = json.loads(pack.INVENTORY.read_text())["assets"]
        expected = {a["asset_id"] for a in catalog if a["category"] in ("surfaces", "cloth")}
        self.assertEqual(expected, set(manifest["assets"]))
        for key, record in manifest["assets"].items():
            with self.subTest(scan=key):
                if "slope" in record:
                    r, g = record["slope"]
                    self.assertGreater(r, .18)
                    self.assertGreater(-g if record["flip_green"] else g, .18)
                else:
                    sign = record["cross_slope"] * (-1 if record["flip_green"] else 1)
                    self.assertGreater(sign, .25)
                with Image.open(pack.OUT / record["packed"]) as im:
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.size, tuple(record.get("size_px", (size, size))))
                    self.assertEqual(max(im.size), record.get("resolution", size))
                    lo, hi = im.getchannel(3).getextrema()
                    if record["source"] == "none":
                        self.assertEqual((lo,hi), (128,128))
                    else:
                        self.assertGreater(hi-lo, 8)
                if record["kind"] == "surfaces":
                    row = table[record["texture"] + "_BC"]
                    self.assertEqual(row["datum"], record["datum"])
                    self.assertEqual(row["range"], record["scale_m"])
                    if "size_px" in record:
                        self.assertEqual(row["size_px"], record["size_px"])
                        self.assertEqual(row["resolution"], record["resolution"])
                        self.assertEqual(row.get("height", row["width"]), record["height_m"])


if __name__ == "__main__":
    unittest.main()
