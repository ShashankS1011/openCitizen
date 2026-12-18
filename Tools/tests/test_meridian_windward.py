"""Run the production room atlas, import and architectural fit contracts offline."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from Tools.qa.mesh_uv_report import measure, nanite_uv, sections
from Tools.sites.city_gen_v2.windward import atlas, panes, publish, survey
from Tools.sites.city_gen_v2.shops import layout
from Tools.unreal import import_meridian_windward as importer, install_meridian_bays as material


class Windward(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = importer.validate()
        cls.assets = json.loads((publish.KIT/publish.MANIFEST).read_bytes())

    def test_rooms_and_layers(self):
        receipt = material.validate()
        self.assertEqual(len(receipt["rooms"]), 16)
        self.assertGreaterEqual(receipt["samples"], 36)
        rear, front = [np.array(Image.open(atlas.DEST/(name+".png"))) for name in atlas.IMAGES]
        unique = set()
        for i in range(16):
            x, y = (i%4)*512, (i//4)*512
            core = np.s_[y+16:y+496,x+16:x+496]
            self.assertGreater(rear[core].std(), 4.)
            unique.add(rear[core].tobytes())
            mask = front[core][:,:,3]
            self.assertGreater((mask >= 128).mean(), .01)
            self.assertLess((mask >= 128).mean(), .87)
        self.assertEqual(len(unique),16)

    def test_contact_receipts_cover_all_variants(self):
        self.assertEqual(set(importer.TARGETS), set(publish.HOSTS))
        for name, (part_id, _) in publish.HOSTS.items():
            self.assertEqual(part_id, importer.TARGETS[name])
            record = self.assets["hosts"][name]
            self.assertEqual(set(record), set(publish.host_files(part_id)))
            part = next(p for p in self.parts if p["id"] == "mw37_"+name)
            self.assertEqual(part["materials"].count(panes.BASE_GLASS),1)
            for photos in record.values():
                for result in photos.values():
                    self.assertEqual(result["rays"],part["bays"]*9)
                    self.assertGreaterEqual(result["min_mm"],1)
                    self.assertLessEqual(result["max_mm"],1000)

    def test_baked_glazing_survives_narrow_panels_and_nanite(self):
        rooms, blinds = set(), set()
        for part in self.parts:
            path = publish.KIT/(part["id"]+".glb")
            for slot, index, xyz, uv in sections(path):
                if slot != panes.BASE_GLASS:
                    continue
                self.assertEqual(len(index), part["bays"]*2)
                quads = xyz.reshape(-1,4,3)
                uv = uv.reshape(-1,4,2)
                # Never stretch furniture across a wide floor or narrow return.
                width = np.linalg.norm(quads[:,1]-quads[:,0],axis=1)
                height = np.linalg.norm(quads[:,3]-quads[:,0],axis=1)
                ratio = (np.ptp(uv[:,:,0],axis=1)*5.)/(np.ptp(uv[:,:,1],axis=1)*3.1)
                np.testing.assert_allclose(ratio, width/height, rtol=1.e-4)
                ids = np.floor(uv*.5+.125)
                rooms.update(ids[:,0,0])
                blinds.update(ids[:,0,1])
                for rounding in (nanite_uv, lambda a:a.astype("f2").astype("f4")):
                    cooked = rounding(uv)
                    samples = np.floor(cooked*.5+.125)
                    self.assertTrue((samples == ids[:,:1]).all())
                    self.assertTrue((np.ptp(cooked,axis=1) > .1).all())
                    self.assertTrue((cooked[:,0,1] > cooked[:,3,1]).all())
        self.assertEqual(rooms, set(range(16)))
        self.assertEqual(blinds, set(range(4)))

    def test_anchored_texels(self):
        counts = Counter()
        for p in self.parts:
            for group in measure(publish.KIT/(p["id"]+".glb")).values():
                counts.update(group)
        self.assertEqual(counts["triangles"],sum(p["triangles"] for p in self.parts))
        for key in ("flat_xyz","missing_uv","flat_uv","nanite_flat","nanite_reversed","nanite_distorted"):
            self.assertEqual(counts[key],0,key)
        self.assertLess(counts["half_distorted_m2"], .01)

    def test_exact_site_coverage(self):
        site = json.loads(layout.BASE.read_bytes())
        family = site["block_part_ids"]
        active = [r for r in site["instances"] if family[r[0]] in importer.TARGETS.values()]
        self.assertTrue(all(len(r)==6 for r in active))
        self.assertGreaterEqual(len(active), 433)
        counts = Counter(family[r[0]] for r in active)
        self.assertEqual(set(counts),set(importer.TARGETS.values()))
        self.assertEqual(counts[importer.CRESCENT],379)
        self.assertEqual(len(set(tuple(r[2:]) for r in active)),len(active))

    def test_fit_and_rejection_on_actual_shells(self):
        with TemporaryDirectory() as scratch:
            exe = atlas.compile_renderer(Path(scratch))
            for name, (host, generate) in publish.HOSTS.items():
                part = panes.start()
                generate(part)
                rays = survey.verify(exe,part.mesh.bays,[publish.BASE],publish.host_files(host))
                for path, samples in rays.items():
                    for signature, result in samples.items():
                        self.assertEqual(result, self.assets["hosts"][name][path][signature])
                if name == "wing":
                    # A false opening placed several metres off its proper support must fail.
                    q = np.array(part.mesh.bays[0][0])
                    n = np.cross(q[1]-q[0],q[3]-q[0])
                    with self.assertRaisesRegex(ValueError,"unsupported"):
                        survey.verify(exe,[(q+2*n/np.linalg.norm(n),0,0)], [publish.BASE],publish.host_files(host))


if __name__ == "__main__":
    unittest.main()
