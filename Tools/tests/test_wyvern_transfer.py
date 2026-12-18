"""Check fitted chair switches and shoe slides on the exported hardware."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "Tools" / "blender", ROOT / "Tools" / "unreal"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

try:
    import numpy as np
except ImportError:
    np = None
else:
    from ships_v7 import build_wyvern_transfer as gear
    import import_wyvern_refit as importer
    if __package__:
        from .test_wyvern_induction import _crosses, _triangles
    else:
        from test_wyvern_induction import _crosses, _triangles


@unittest.skipIf(np is None, "NumPy required for reading GLB buffers")
class WyvernTransferTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.src = Path(tmp.name)
        cls.manifest = gear.build(cls.src)
        cls.parts = {key:_triangles(cls.src / info["filename"])*1000.
                     for key,info in cls.manifest["meshes"].items()}

    def test_import(self):
        _, items = importer.prepare(self.src, transfer_only=True)
        self.assertEqual({i["suffix"] for i in items}, {"braces","paddle","footwell","pedal"})
        rendered = sum(len(p)*(2 if k in ("pedal","paddle") else 1) for k,p in self.parts.items())
        self.assertLessEqual(rendered, 16000)
        for key,faces in self.parts.items():
            self.assertTrue(np.isfinite(faces).all(),key)
            x,y,z = faces.transpose(1,0,2)
            self.assertGreater(np.linalg.norm(np.cross(y-x,z-x),axis=1).min(),1.e-6,key)

    def test_armrest_switches(self):
        pair = self.parts["braces"]
        p = self.parts["paddle"]
        self.assertAlmostEqual(p[:,:,2].max(),0.,places=3)
        for side in (-1.,1.):
            adjacent = pair[(pair[:,:,1]*side > 0.).all(axis=1)]
            self.assertEqual(len(adjacent),len(pair)//2)
            for depth in np.linspace(0.,1.,11):
                press = gear.PRESS*(1.,side,1.)-gear.Z*depth*gear.STROKE
                self.assertFalse(_crosses(adjacent,p+press),(side,depth))
                # The tips never go down inside the bezel.
                self.assertGreater(press[2],694.5)

    def test_steering_slide(self):
        a,b = gear.pin(-1.),gear.pin(1.)
        self.assertGreater(b[0]-a[0],81.)
        self.assertLess(b[2]-a[2],-26.)
        p = self.parts["pedal"]
        well = self.parts["footwell"]
        for u in np.linspace(-1.,1.,31):
            ankle,frame = gear.slide(u)
            self.assertAlmostEqual(np.linalg.det(frame),1.)
            shape = ankle + p@frame
            self.assertLess(shape[:,:,0].max(),7610.)
            self.assertGreater(shape[:,:,2].min(),6.)
            self.assertGreater(shape[:,:,1].min(),50.)
            self.assertFalse(_crosses(shape,well),u)
            axis = (b-a)/np.linalg.norm(b-a)
            offset = gear.pin(u)-a
            self.assertLess(np.linalg.norm(offset-axis*(offset@axis)),.14)

    def test_boot_contact(self):
        p = self.parts["pedal"].reshape(-1,3)
        # The suit ankle is at the origin. Millimetres to the heel
        # tread, the ball and the toe differ in the scanned boot.
        for x,y,z in ((15.,40.,-80.1),(109.,73.7,-83.),(132.,64.,-82.)):
            patch = p[(abs(p[:,0]-x)<14.) & (abs(abs(p[:,1])-y)<13.)]
            self.assertGreater(len(patch),0)
            self.assertGreaterEqual(z-patch[:,2].max(),-.2)
            self.assertLess(z-patch[:,2].max(),1.8)


if __name__ == "__main__":
    unittest.main()
