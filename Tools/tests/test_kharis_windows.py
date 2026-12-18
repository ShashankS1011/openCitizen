"""Window geometry replay and sightlines through the exported wall at both faces."""
from collections import Counter
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from Tools.sites.city_gen_v2.kharis_windows import build, shell, shades
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal.import_kharis_windows import validate


def seen(mesh):
    # Cast an orthographic X-Z lattice through the actual triangles. The
    # collision sheet is deliberately intact. Only the optical opening changes.
    tri = mesh[:, :, [0, 2]].astype(float)
    lo, hi = tri.min(1), tri.max(1)
    valid = np.all(lo < [.76, 2.32], axis=1) & np.all(hi > [-.76, 1.18], axis=1)
    q = tri[valid]
    edge = q[:, 1:]-q[:, :1]
    det = edge[:,0,0]*edge[:,1,1]-edge[:,0,1]*edge[:,1,0]
    use = np.abs(det)>1.e-10
    x = np.linspace(-.755, .755, 96)
    y = np.linspace(1.187, 2.313, 72)
    grid = np.stack(np.meshgrid(x,y), -1)
    blocked = np.zeros(grid.shape[:2], dtype=bool)
    for v,l,h,s in zip(q[use], lo[valid][use], hi[valid][use], det[use]):
        i, j = x.searchsorted((l[0], h[0]))
        k, m = y.searchsorted((l[1], h[1]))
        if i==j or k==m:
            continue
        d = grid[k:m,i:j]-v[0]
        a,b = v[1:]-v[0]
        u = (d[:,:,0]*b[1]-d[:,:,1]*b[0])/s
        t = (a[0]*d[:,:,1]-a[1]*d[:,:,0])/s
        blocked[k:m,i:j] |= (u>=0.) & (t>=0.) & (u+t<=1.)
    return (~blocked).mean()


class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = build.layer()

    def test_all_trades_and_street_transforms(self):
        self.assertEqual(self.plan,json.loads(build.OUT.read_text()))
        self.assertEqual(self.plan["occupied"],1754)
        self.assertEqual(self.plan["addresses"],1031)
        scene = build.survey.street()
        anchors, seats = self.plan["anchors"], self.plan["instances"]
        self.assertEqual(len(anchors),4249)
        self.assertEqual([r[0] for r in anchors], [i for i,r in enumerate(scene["instances"])
            if scene["block_part_ids"][r[0]]==shell.HOST])
        self.assertEqual(len(seats),len(anchors))
        for a,b in zip(anchors,seats):
            self.assertEqual(b[1:],scene["instances"][a[0]][1:])
        self.assertEqual(Counter(shades.KEYS[r[0]] for r in seats),self.plan["finishes"])

    def test_keep_every_authored_stream_and_collider(self):
        base, solid = shell.base()
        for record in validate(build.KIT):
            key = record["id"]
            self.assertEqual((build.KIT/(key+"_c.glb")).read_bytes(),solid)
            fitted = {n:(a,i) for n,a,i in shell._read((build.KIT/(key+".glb")).read_bytes())}
            self.assertNotIn("MI_PBR_Glass_Tinted",fitted)
            offset, element = Counter(), Counter()
            for name,values,i in base:
                after, indexes = fitted[name]
                count = len(values["POSITION"])
                for k,v in values.items():
                    np.testing.assert_array_equal(v,after[k][offset[name]:offset[name]+count])
                np.testing.assert_array_equal(i+offset[name],indexes[element[name]:element[name]+len(i)])
                offset[name] += count
                element[name] += len(i)
            self.assertEqual(sum(element.values()),19624*3)

    def test_cut_is_private_or_looks_right_through(self):
        for key in shades.KEYS:
            data = (build.KIT/(build.module(key)+".glb")).read_bytes()
            fraction = seen(read_triangles(data))
            if key in shades.PRIVACY:
                self.assertEqual(fraction,0.,key)
            else:
                self.assertGreater(fraction,.34,key)
                self.assertLess(fraction,.70,key)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            for key in shades.KEYS:
                name = build.module(key)
                info = shell.fit(Path(folder),name,shades.make(key))
                self.assertLess(info["triangles"],32000)
                for ending in (".glb","_c.glb"):
                    equal = (Path(folder)/(name+ending)).read_bytes()==(build.KIT/(name+ending)).read_bytes()
                    self.assertTrue(equal, name+ending)


if __name__ == "__main__":
    unittest.main()
