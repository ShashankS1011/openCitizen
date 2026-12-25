"""The armoured Wyvern as build_wyvern3.py writes her: every piece fits its joint, faces agree with their normals, sheets have two sides."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/"SourceAssets/generated/ships_v7/wyvern_mk3"
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import wyvern3_backs as backs
from wyvern_refit_mesh import Glb


def sheet():
    """One square in a file of its own."""
    doc = Glb()
    prim = {"material": doc.material("TYA_Seal"), "attributes": {
        "POSITION": doc.add(np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], "<f4"), "POSITION"), "NORMAL": doc.add(np.tile(np.array((0, 0, 1), "<f4"), (4, 1)), "NORMAL")},
        "indices": doc.add(np.array((0, 1, 2, 0, 2, 3), "<u4"), "indices")}
    doc.doc["nodes"].append({"name": "sheet", "mesh": 0})
    doc.doc["meshes"].append({"name": "sheet", "primitives": [prim]})
    return doc, prim


class SecondSide(unittest.TestCase):
    def test_a_sheet_gets_its_back(self):
        doc, prim = sheet()
        # (The points come from Blender, whose up is Z: the middle of the first triangle, there.)
        added, lost = backs.line(doc, [["", "sheet", "TYA_Seal", 2/3, 0., 1/3], ["", "sheet", "TYA_Seal", 5., 5., 5.]])
        self.assertEqual((added, len(lost)), (2, 1))
        v, n = (np.array(doc.read(prim["attributes"][k])) for k in ("POSITION", "NORMAL"))
        tri = np.array(doc.read(prim["indices"])).reshape(-1, 3)
        faces = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]])
        self.assertTrue((np.einsum("ij,ij->i", faces, n[tri].mean(1)) > 0).all())
        self.assertAlmostEqual(float(v[4:, 2].max()), -backs.APART, places=5)


@unittest.skipUnless((SOURCE/"manifest.json").exists(), "the ship is not built here")
class Armour(unittest.TestCase):
    def test_every_piece_is_ready_for_the_editor(self):
        import import_wyvern3 as job
        items = {rec["suffix"]: rec for rec in job.prepare()}
        self.assertEqual(set(items), set(job.PARTS))
        self.assertLessEqual(len(items["hull_static"]["slots"]), 64)
        self.assertLess(json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["triangles"], 1_250_000)

    def test_faces_agree_with_their_normals(self):
        for name in ("landing_seal", "landing_shoe_main", "turret_guns", "ramp_main", "spoiler_port"):
            doc = Glb(SOURCE/f"{name}.glb")
            for mesh in doc.doc["meshes"]:
                for prim in mesh["primitives"]:
                    v, n = (np.array(doc.read(prim["attributes"][k]), float) for k in ("POSITION", "NORMAL"))
                    tri = np.array(doc.read(prim["indices"])).reshape(-1, 3).astype(int)
                    flat = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]])
                    size = np.linalg.norm(flat, axis=1)
                    self.assertLess(float((np.einsum("ij,ij->i", flat, n[tri].mean(1))[size > 1e-7] < 0).mean()), .002, name)


if __name__ == "__main__":
    unittest.main()
