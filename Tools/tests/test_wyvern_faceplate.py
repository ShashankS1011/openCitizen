"""Pilot optics, sockets, material mapping, and swept key clearance.

Only the exported GLBs are used to recover positions and check contacts.
No editor, renderer or source hull is needed.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "Tools" / "blender", ROOT / "Tools" / "unreal"):
    if str(folder) not in sys.path:
        sys.path.insert(0,str(folder))

try:
    import numpy as np
except ImportError:
    np=None
else:
    from ships_v7 import build_wyvern_faceplate as kit
    from ships_v7 import wyvern_ink as ink
    import import_wyvern_refit as importer
    if __package__:
        from .test_wyvern_induction import _crosses, _rotate, _triangles
    else:
        from test_wyvern_induction import _crosses, _rotate, _triangles


def _front(plate):
    """Conservative projection of geometry in front of the glass.

    Clip triangles that straddle the screen before testing. Checking only
    the front vertices misses the common case of an overhanging bezel.
    """
    depth=plate[:,:,0]
    front=plate[(depth>=0.).all(axis=1)]
    mixed=plate[(depth<0.).any(axis=1)&(depth>=0.).any(axis=1)]
    cut=[]
    for tri in mixed:
        points=[]
        for i,b in enumerate(tri):
            a=tri[i-1]
            if (a[0]<0.) != (b[0]<0.):
                points.append(a+(b-a)*(a[0]/(a[0]-b[0])))
            if b[0]>=0.:
                points.append(b)
        for i in range(2,len(points)):
            cut.append((points[0],points[i-1],points[i]))
    return np.concatenate((front,np.asarray(cut))) if cut else front


@unittest.skipIf(np is None, "NumPy required to rebuild and read the GLBs")
class WyvernFaceplate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.src=Path(tmp.name)
        cls.manifest=kit.build(cls.src)
        cls.shapes={k:1000.*_triangles(cls.src/v["filename"]) for k,v in cls.manifest["meshes"].items()}

    def frames(self):
        for s in (1,-1):
            p,r,u,f=kit.mfd_frame(s)
            to_local=np.asarray([f,r,u]).T
            self.assertAlmostEqual(np.linalg.det(to_local),1.)
            yield s,1000.*p,to_local,(self.shapes["faceplate"]-1000.*p)@to_local

    def test_export_and_slots(self):
        _,parts=importer.prepare(self.src,faceplate_only=True)
        self.assertEqual({p["suffix"] for p in parts},{"faceplate","selector","tactile"})
        lamps={"Drive","Lock","Stbd","Amber"}
        count=0
        for part in parts:
            key=part["suffix"]
            mesh=self.shapes[key]
            a,b,c=mesh.transpose(1,0,2)
            self.assertGreater(np.linalg.norm(np.cross(b-a,c-a),axis=1).min(),1.e-6,key)
            self.assertTrue(np.isfinite(mesh).all())
            self.assertLessEqual(len(part["slots"]),11)
            count+=len(mesh)*{"faceplate":1,"selector":2,"tactile":4}[key]
            for slot in (lamps if key=="faceplate" else {"Cool"}):
                path=part["materials"]["tyr_"+slot.lower()]
                self.assertEqual(Path(path).name,"MI_Wyv_"+slot)
        self.assertLess(count,55000)

    def test_active_glass(self):
        # Enclose the eye's travel under acceleration and the pilot's
        # deeper forward lean. Bounds cover both left and right glass.
        for side,p,axes,assembly in self.frames():
            screen=_front(assembly)
            for xyz in product((6967.,7000.,7055.),(-28.,0.,28.),(1288.,1320.,1356.)):
                eye=(np.asarray(xyz)-p)@axes
                d=screen[:,:,:1]
                self.assertLess(d.max(),eye[0])
                xy=(screen[:,:,1:]*eye[0]-d*eye[1:])/(eye[0]-d)
                edge=(xy.min(axis=1)<(170.,110.))&(xy.max(axis=1)>(-170.,-110.))
                self.assertFalse(edge.all(axis=1).any(),(side,xyz))

    def test_contact_plane(self):
        # The fingertip starts at centre but sweeps a 9.3 mm circle with
        # the rotary. Its pad and the small moulded ridge must both stay
        # within 0.25 mm of the nominal press depth at every detent.
        for k,z,d in (("tactile",0.,15.),("selector",0.,24.5),
                      ("selector",7.3,24.58),("selector",9.3,24.74),("selector",11.,24.74)):
            a,b,c=(self.shapes[k]-[0.,0.,z]).transpose(1,0,2)
            det=np.cross(b-a,c-a)[:,0]
            ok=abs(det)>1.e-5
            scale=np.divide(1.,det,out=np.zeros_like(det),where=ok)
            u=np.cross(-a,c-a)[:,0]*scale
            v=np.cross(b-a,-a)[:,0]*scale
            hit=ok&(u>=-1.e-5)&(v>=-1.e-5)&(u+v<=1.00001)
            depth=(a[:,0]+u*(b-a)[:,0]+v*(c-a)[:,0])[hit]
            self.assertTrue(len(depth))
            self.assertAlmostEqual(depth.max(),d,places=3)
            if z:
                self.assertLess(abs(depth.max()-kit.SELECTOR_CONTACT),.25)

    def test_hardware_sweep(self):
        # Transform the frame into each socket in panel space. Repeat
        # with the inverted lateral socket offsets on the opposite side.
        for side,_,_,assembly in self.frames():
            for k,h in enumerate((-116.,-8.,100.)):
                a=assembly-np.array([0.,side*h,-174.])
                crop=(a.min(axis=1)<[27.,34.,27.])&(a.max(axis=1)>[-4.2,-34.,-27.])
                a=a[crop.all(axis=1)]
                self.assertGreater(len(a),350)
                b=self.shapes["selector" if k==1 else "tactile"]
                # The selector has 24 ribs. Sample a full revolution,
                # including detents and intermediate flank positions.
                angles=range(-180,180,12) if k==1 else (0.,)
                for angle in angles:
                    rotated=_rotate(b,[1.,0.,0.],angle)
                    for stroke in (0.,1.41,2.74,4.2):
                        self.assertFalse(_crosses(a,rotated-[stroke,0.,0.]),(k,side,angle,stroke))


@unittest.skipIf(np is None, "NumPy required to verify the instrument sheet")
class WyvernInk(unittest.TestCase):
    def test_label_coverage_and_gutter_on_sheet(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow required to bake the lettering")
        with tempfile.TemporaryDirectory() as folder:
            with Image.open(ink.stamp(Path(folder)/ink.SHEET_NAME)) as sheet:
                self.assertEqual(sheet.mode,"RGBA")
                self.assertEqual(sheet.size,(512,512))
                self.assertEqual(ink.ALPHABET,"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-+/%")
                self.assertEqual(len(ink.PICTOGRAMS),8)
                # FPrint::Stamp addresses 56 of each 64 texels. A dark
                # transparent pixel here would grey the edges at mips.
                self.assertEqual(np.asarray(sheet)[:,:,:3].min(),255)
                for i,ch in enumerate((ink.ALPHABET.ljust(48)+ink.PICTOGRAMS).ljust(64)):
                    x,y=i%8*64,i//8*64
                    alpha=sheet.crop((x,y,x+64,y+64)).getchannel("A")
                    if ch==" ":
                        self.assertEqual(alpha.getbbox(),None,i)
                        continue
                    row,col=np.where(np.asarray(alpha)>=8)
                    self.assertGreater(len(row),24,ch)
                    self.assertGreaterEqual(min(row.min(),col.min(),63-row.max(),63-col.max()),4,ch)
                    # Readability at the smallest cap height after filtering.
                    reduced=np.asarray(alpha.resize((16,16),Image.Resampling.BOX))
                    self.assertGreater(int(reduced.max()),150,ch)


if __name__=="__main__":
    unittest.main()

