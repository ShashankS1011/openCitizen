"""Regression tests for the live forest to distant canopy transition."""
import json
from pathlib import Path
import sys
from unittest import TestCase

import numpy as np
from PIL import Image

from Tools.assets import build_arden_crowns as source
from Tools.tests.test_arden_grove import grove, sward, living_ground

saved = sys.path[:]
try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"unreal"))
    import install_arden_crowns as crowns
finally:
    sys.path[:] = saved


class CrownTest(TestCase):
    def test_installed_mask_and_mip_conservation(self):
        path, _ = crowns.check_data()
        expected = json.loads((source.DEST/"optics.json").read_text())
        with Image.open(path) as img:
            self.assertEqual(img.mode, "RGBA")
            data = np.asarray(img).astype(np.float32)/255.
        self.assertEqual(data.shape,(2048,2048,4))
        self.assertLessEqual(float((data[:,:,2]-data[:,:,3]).max()), .004)
        self.assertLess(float(np.abs(data[:,:,:2][data[:,:,3]==0.]-.5).max()), .002)
        self.assertAlmostEqual(float(data[:,:,3].std()), expected["rms"], 5)
        # In each 2x2 footprint preserve area, premultiplied leaf colour
        # and the average tangent. The transferred field must not darken
        # for coarser terrain or the last mip at the horizon.
        for size in (1024,512,256,128,64,32,16,8,4,2,1):
            data = data.reshape(size,2,size,2,4).mean((1,3))
            alpha = float(data[:,:,3].mean())
            brightness = float(data[:,:,2].mean()) / alpha
            self.assertAlmostEqual(alpha, .40516, 5)
            self.assertAlmostEqual(brightness, .482036, 5)
            for ch in (0,1):
                self.assertLess(abs(float(data[:,:,ch].mean())-.5),.003)

    def test_repeatable_generation(self):
        np.testing.assert_array_equal(source.optics(96), source.optics(96))
        for size in (0, 48, 79):
            with self.assertRaises(ValueError):
                source.optics(size)

    def test_only_exchange_the_optical_response(self):
        raw = living_ground()
        self.assertEqual(set(grove.FAMILY.values()), set(crowns.FAMILY))
        for suffix, target in grove.FAMILY.items():
            parent = grove.transform(sward.transform(raw,suffix),suffix)
            projected = crowns.transform(parent,target)
            self.assertEqual(projected.count("Texture2DSampleLevel(TCrowns34,"),4)
            self.assertEqual(projected.count("Texture2DSampleLevel(TMeadowLive,TGrassDSampler"),1)
            self.assertEqual(projected.count(sward.TRANSFER),1)
            self.assertEqual(projected.count("{"),projected.count("}"))
            before = parent.split("                // One metric crown field")[0]
            self.assertTrue(projected.split("\n",1)[1].startswith(before))
            self.assertIn("smoothstep(450000.,471000.,Dist)", projected)
            self.assertIn("alpha = missing*closure;", projected)
            wrong = "_Grove31"
            for code, name in ((parent,wrong), (projected,target), (parent.replace("float pxMinor =", "float deleted ="),target)):
                with self.assertRaises(ValueError):
                    crowns.transform(code,name)
