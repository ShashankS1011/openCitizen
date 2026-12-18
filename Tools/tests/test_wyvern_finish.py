"""Headless coverage for physical-space wear and the optional paint import."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/unreal"))
import wyvern_finish_material as material

HAVE_BAKE = all(importlib.util.find_spec(name) for name in ("numpy","scipy","numba","PIL"))
if HAVE_BAKE:
    import numpy as np
    from PIL import Image
    from Tools.blender.ships_v7 import build_wyvern_finish as bake


class MaterialTest(unittest.TestCase):
    def test_projection_and_sampler_budget(self):
        code = material.COAT
        self.assertEqual(code.count("Texture2DSampleGrad(TMap,"),3)
        self.assertEqual(code.count("Texture2DSample(TFinish,"),3)
        # Existing 4K panel scans stay in use, including the normal and
        # roughness fields. No extra virtual-texture or scene sampler.
        for name in ("TCol","TAO","TRough","TNor"):
            self.assertEqual(code.count(f"Texture2DSample({name},"),3)
        self.assertIn("NormalLS = normalize(",code)
        self.assertIn("float3(25.6,22.4,6.)",code)
        self.assertIn("float3(11.2,11.2,1.)",code)
        self.assertNotIn("SceneTexture",code)

    @unittest.skipUnless((material.SOURCE / "manifest.json").exists(),"full art install only")
    def test_import_verifies_complete_packed_images(self):
        palette, maps = material.validate()
        self.assertIn("Keel",palette)
        self.assertEqual(set(maps),{"Flightline","Residue"})
        self.assertLess(sum((material.SOURCE / item["filename"]).stat().st_size for item in maps.values()),16_000_000)


@unittest.skipUnless(HAVE_BAKE,"finish baking requires NumPy, SciPy, Numba and Pillow")
class BakeTest(unittest.TestCase):
    def test_window_rejects_underlying_display(self):
        # Two coincident squares in projection, as with the cockpit under
        # a sloping clear pane. Retain the nearer surface on each face.
        corners = np.array([(-3.,-3.),(-3.,3.),(3.,3.),(3.,-3.)],dtype=np.float32)
        near = np.column_stack((corners,1.89+.08*corners[:,0]))
        far = np.column_stack((corners,.29+corners[:,0]*.015))
        xyz = np.concatenate((near,far))
        idx = np.array([(0,1,2),(0,2,3),(4,6,5),(4,7,6)],dtype=np.int32)
        top, underside = bake.project(xyz,idx,(0,1,2),(256,256))
        i, j = 127, 116
        x = (j+.5)/256*bake.SPAN[0]+bake.LOW[0]
        self.assertAlmostEqual(float(top[i,j]),1.89+.08*x,places=5)
        self.assertAlmostEqual(float(underside[i,j]),.29+.015*x,places=5)
        self.assertLess(top[0,0],-90.)
        self.assertGreater(underside[0,0],90.)

    def test_smooth_slope_and_lipped_plate(self):
        y,x = np.mgrid[0:128,0:128].astype(np.float32)
        tilted = .003*x+.002*y
        raised = tilted.copy()
        raised[x>67]+=.068
        valid = np.ones_like(x,dtype=bool)
        for channel in bake._edges(tilted,valid,.01,.01,1.):
            self.assertLess(np.abs(channel[12:-12,12:-12]).max(),.001)
        edge, grime, pockets = bake._edges(raised,valid,.01,.01,1.)
        self.assertGreater(edge[64,68],.6)
        self.assertGreater(grime[64,67],.89)
        self.assertGreater(pockets[64,64],.35)
        self.assertLess(edge[64,64],.01)
        self.assertLess(grime[64,72],.01)

    def test_flow_respects_fairing_gaps(self):
        droplets = np.zeros((63,63),dtype=np.float32)
        droplets[15,48]=1.
        mask = np.ones_like(droplets,dtype=bool)
        mask[:,24]=False
        mask[37,:]=False
        fore = bake._runoff(droplets,mask,False,.96)
        side = bake._runoff(droplets,mask,True,.96)
        self.assertAlmostEqual(float(fore[15,38]),.96**10,places=6)
        self.assertAlmostEqual(float(side[25,48]),.96**10,places=6)
        self.assertEqual(float(fore[15,21]),0.)
        self.assertEqual(float(side[40,48]),0.)
        self.assertEqual(float(fore[15,52]),0.)

    def test_wrapped_abrasion_and_beads(self):
        marks = np.zeros((96,96),dtype=np.float32)
        stroke = np.array([(1.,42.,1.,0.,7.,.6,.94,0.)])
        bake._hairlines(marks,stroke)
        self.assertGreater(marks[42,-2],.6)
        self.assertGreater(marks[42,3],.6)
        drops = np.zeros_like(marks)
        bake._beads(drops,np.array([(0.,0.,4.,1.4,.03)]))
        for row in (1,-1):
            for col in (1,-1):
                self.assertGreater(drops[row,col],2.6)
        with tempfile.TemporaryDirectory() as out:
            image = bake.residue(128)
            entry = bake.save(Path(out),"beads",image)
            copy = np.asarray(Image.open(Path(out)/entry["filename"]))
            self.assertTrue(np.array_equal(image,copy))
            self.assertTrue(np.array_equal(image,bake.residue(128)))

    @unittest.skipUnless((material.SOURCE / "wyvern_flightline.png").exists(),"full art install only")
    def test_existing_markings_match_ship_coordinates(self):
        with Image.open(material.SOURCE/"wyvern_flightline.png") as atlas:
            def roof(x,y):
                i = int((x+11.2)*2048/25.6)
                j = int((11.2-y)*2048/22.4)
                return np.asarray(atlas.crop((i-5,j-5,i+5,j+5))).mean(axis=(0,1))
            self.assertGreater(roof(-1.92,6.96)[2]-roof(-1.92,-6.96)[2],40.)
            self.assertAlmostEqual(roof(-2.184,5.64)[3]/255.*6.-1.,1.87,delta=.05)
            self.assertAlmostEqual(roof(7.72,.17)[3]/255.*6.-1.,1.72,delta=.05)
            self.assertAlmostEqual(roof(7.,-.4)[3]/255.*6.-1.,2.05,delta=.05)


if __name__ == "__main__":
    unittest.main()
