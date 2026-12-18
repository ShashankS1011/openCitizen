"""Validate the physical tiles before and after an approximate BC5 encode."""
import unittest

import numpy as np
from PIL import Image

from Tools.assets import alloy_work as lab
from Tools.unreal import install_city_finishes as installer


def compress(source):
    # Conservative BC4 per channel. Use each 4 x 4 block's min and max
    # and the six interpolated steps. This does not replace a Vulkan test.
    h,w=source.shape[:2]
    blocks=source.reshape(h//4,4,w//4,4,2)
    a=blocks.min((1,3),keepdims=True)
    b=blocks.max((1,3),keepdims=True)
    step=(b-a)/7.
    c=a+np.rint((blocks-a)/np.maximum(step,1.e-8))*step
    return c.reshape(source.shape)


def gradient(p):
    u=p*(2./255.)-1.
    return u/np.sqrt(np.maximum(.04,1.-np.square(u).sum(axis=-1,keepdims=True)))/lab.NORMAL_GAIN


class CityFinishes(unittest.TestCase):
    def test_tiles(self):
        installer.validate()
        self.assertEqual(installer.PITCH,lab.PITCH)
        for key in lab.PITCH:
            x=lab.SOURCE/f"{key}_Normal.png"
            raw=np.asarray(Image.open(x),dtype=np.float32)[:,:,:2]
            g=gradient(raw)
            restore=gradient(compress(raw))
            err=float(np.sqrt(np.mean(np.square(restore-g))))
            level=np.sqrt(np.mean(g*g))
            self.assertLess(err,.007,key)
            self.assertGreater(level,.01,key)
            print(f"{key} • BC5 slope RMS {level:.5f} • approximation error {err:.5f}")
            # The boundary must wrap like an interior swath on both axes.
            for suffix in ("Surface","Normal"):
                data=np.asarray(Image.open(lab.SOURCE/f"{key}_{suffix}.png"),dtype=np.float32)
                for axis in range(2):
                    edges=np.abs(data-np.roll(data,1,axis=axis))
                    seam=edges.take(0,axis=axis).mean()
                    self.assertLess(seam,edges.mean()*1.47,key)
            if key=="Turned":
                self.assertGreater(np.std(g[:,:,1]),1.7*np.std(g[:,:,0]))

    def test_curves(self):
        self.assertEqual(len(installer.LOOKS),11)
        for name,(key,tint,age,metal,rough,relief) in installer.LOOKS.items():
            self.assertIn(key,lab.PITCH)
            for v in (*tint,*age,metal,rough):
                self.assertTrue(0.<=v<=1.,name)
            self.assertTrue(.5<relief<1.5)
            if key=="Kiln":
                self.assertEqual(metal,0.)
            else:
                self.assertGreater(metal,.6)

    def test_replay(self):
        for key in lab.PITCH:
            for suffix,data in zip(("Surface","Normal"),lab.make(key),strict=True):
                published=np.asarray(Image.open(lab.SOURCE/f"{key}_{suffix}.png"),dtype=np.uint8)
                np.testing.assert_array_equal(data,published)

