"""Bank vegetation asset checks after float32 encoding and glTF axis conversion."""
import unittest

import numpy as np

from Tools.assets.build_bank_plants import models


class MarshPlantTest(unittest.TestCase):
    def test_tissue_atlas_and_roots(self):
        names = set()
        for mesh,record in models():
            tag = record['item']
            names.add(tag)
            with self.subTest(item=tag):
                tall = tag.startswith('rush')
                primitive = mesh.doc['meshes'][0]['primitives'][0]
                self.assertTrue(mesh.doc['materials'][primitive['material']]['doubleSided'])
                self.assertEqual(mesh.doc["nodes"][0]["name"], tag)
                xyz, normals, uv = [mesh.read(primitive["attributes"][key])
                                    for key in ("POSITION","NORMAL","TEXCOORD_0")]
                indices = mesh.read(primitive["indices"]).reshape(-1,3)
                self.assertEqual(len(indices),record["triangles"])
                self.assertLess(len(indices),3500)
                self.assertGreater(len(indices),1500)
                self.assertLess(indices.max(),len(xyz))
                self.assertLess(xyz[:,1].min(),-.07)
                self.assertAlmostEqual(xyz[:,1].min()*100,record["bottom_cm"],delta=.001)
                self.assertGreater(xyz[:,1].max(),1.20 if tall else .40)
                self.assertLess(xyz[:,1].max(),1.80 if tall else 1.)
                np.testing.assert_allclose(np.linalg.norm(normals,axis=1),1.,atol=1.e-6)
                self.assertTrue(np.all((uv>0)&(uv<1)))
                # UE may read half precision UVs. No triangle may cross a tissue boundary.
                chart = (uv[:,0].astype(np.float16)*8).astype(int)
                self.assertTrue(np.all(np.ptp(chart[indices],axis=1)==0))
                self.assertTrue(set(range(8 if tall else 4)).issubset(set(chart)))
        self.assertEqual(names,{'rush_01','rush_02','sedge_01','sedge_02','sedge_03'})

    def test_reproducible_generation(self):
        first = [(bytes(m.extra), r) for m,r in models()]
        self.assertEqual(first,[(bytes(m.extra),r) for m,r in models()])
        self.assertEqual(len({b for b,_ in first}),5)

