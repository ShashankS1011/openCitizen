"""Read the actual pair of closed shells back out of their glTF files."""
from pathlib import Path
import unittest

import numpy as np

from Tools.assets import sculpt_bedrock as bed
from Tools.unreal import import_bedrock as publish


class BedrockTest(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(publish.EXPECTED,set(bed.PARTS))
        self.assertFalse(any("spire" in name for name in bed.PARTS))
        actor = (Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private/PlanetActor.cpp").read_text()
        self.assertIn('if (Bedrock.Num() != 8) { Bedrock.Reset(); }', actor)
        self.assertIn("Solid && Solid->HasValidNaniteData()", actor)

    def test_missing_edges_are_rejected(self):
        points = np.asarray([[1,0,0],[0,1,0],[0,0,1],[0,0,0]],dtype="d")
        t = points[[[0,1,2],[0,2,3],[1,0,3],[2,1,3]]]
        self.assertEqual(bed.topology(t)["euler"],2)
        with self.assertRaises(ValueError):
            bed.topology(t[:-1])
        with self.assertRaises(ValueError):
            bed.topology(np.r_[t,t[:1]])

    @unittest.skipUnless((bed.OUT/"manifest.json").is_file(),"Bedrock kit is generated on demand")
    def test_winding_roots_and_original_profile(self):
        for p in publish.validate():
            with self.subTest(part=p["name"]):
                old = bed.read_triangles((bed.OLD/p["file"]).read_bytes())
                triangles = bed.read_triangles((bed.OUT/p["file"]).read_bytes())
                measured = bed.topology(triangles)
                self.assertGreater(measured["triangles"],len(old)*20)
                for k, value in measured.items():
                    if k=="volume_m3":
                        self.assertAlmostEqual(value,p[k],places=4)
                    else:
                        self.assertEqual(value,p[k])
                self.assertTrue(.68<measured["volume_m3"]/bed.volume(old)<1.17)
                self.assertLess(measured["bounds_min"][2],old[:,:,2].min()*1.8)
                self.assertLess(abs(measured["bounds_max"][2]-old[:,:,2].max()),
                                np.ptp(old[:,:,2])*.061)
                foot=triangles[triangles[:,:,2] < measured["bounds_min"][2]*.87]
                self.assertTrue((np.ptp(foot[:,:2],axis=0)<np.ptp(old[:,:,:2].reshape(-1,2),axis=0)*.54).all())
                # Look for a horizontal planar closure left over at the root.
                h=np.round(triangles[:,:,2],3)
                self.assertLess(np.sum((np.ptp(h,axis=1)==0)&(h[:,0]<0)),12)


if __name__=="__main__":
    unittest.main()
