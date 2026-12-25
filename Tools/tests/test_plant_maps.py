"""CPU checks for the scanned plant import and material repair. No Unreal dependency."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/unreal"))
import build_groundcover as growth
import import_downloaded_megascans as importer
import plant_maps as maps
import repair_plant_maps as repair


class PlantMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = importer.load_staged_inventory()["assets"]
        cls.assets = {row["asset_id"]: row for row in cls.all}
        cls.records = maps.records()

    def test_staged_identity(self):
        self.assertEqual(len(self.records), 9)
        self.assertEqual(sum(len(row["bindings"]) for row in self.records.values()), 14)
        self.assertEqual({row["bindings"][1].split("MI_MS_")[-1] for row in self.records.values()
                          if len(row["bindings"]) == 2}, set(growth.PLANTS))
        confirmed = set()
        for key, row in self.records.items():
            asset = self.assets[key]
            output = maps.policy(asset, ROOT)
            if output["kind"] == "normal_gl":
                confirmed.add(key)
            for source, md5 in [(row["source"], row["normal_md5"]), (maps.ort_file(row), row["ort_md5"])]:
                self.assertEqual(hashlib.md5((ROOT / source).read_bytes()).hexdigest(), md5)
            # The first material is the real mesh. The separate billboard
            # packs opacity and transmission in entirely different channels.
            data = json.loads(next((ROOT / row["source"]).parents[1].glob("*tier_1.gltf")).read_text())
            leaf = data["materials"][0]
            for texture in (leaf["occlusionTexture"], leaf["pbrMetallicRoughness"]["metallicRoughnessTexture"]):
                name = data["images"][data["textures"][texture["index"]]["source"]]["uri"]
                self.assertTrue(maps.ort_file(row).endswith(name))
        self.assertEqual(confirmed, {"dead_shrubs_vdknafgha", "dry_grass_tbbqejqr", "grass_slbm1",
                                     "lady_fern_wdvlditia", "swamp_grass_tefocd1r", "wild_grass_vlkhcbxia"})
        for asset in self.all:
            if asset["asset_id"] not in self.records:
                self.assertIsNone(maps.policy(asset, ROOT))

    def test_rule_invalidates_stamp_and_refuses_unknown_inputs(self):
        key = "lady_fern_wdvlditia"
        rec = self.assets[key]
        other = deepcopy(self.records)
        other[key]["group"] = "review_only"
        stamp = importer.compute_asset_stamp(rec, 0, .15)
        self.assertEqual(stamp, importer.compute_asset_stamp(rec, 0, .15))
        with patch.object(maps, "records", return_value=other):
            self.assertNotEqual(stamp, importer.compute_asset_stamp(rec, 0, .15))
        for field in ("sha256", "ort_sha256"):
            changed = deepcopy(self.records)
            changed[key][field] = "0" * 64
            with patch.object(maps, "records", return_value=changed), self.assertRaises(ValueError):
                importer.compute_asset_stamp(rec, 0, .15)
        for role in ("normal", "ort", "orm"):
            wrong = dict(rec, texture_maps={**rec["texture_maps"], role: "unknown.png"})
            with self.assertRaises(ValueError):
                importer.compute_asset_stamp(wrong, 0, .15)

    def test_legacy_groundcover_only_differs_in_transmission(self):
        code = growth.LEAF_CODE
        a, b = code.index("// The leaf atlas"), code.index("Gloss =")
        # And in how pale dry straw is, since: and how much shade a blade may carry: all of it is taken back here, so that another change would show.
        straw = "// Straw is much paler than the green leaf it was: with its water and its green gone nothing in it takes up light.\n"
        pale = "pigment*lerp(float3(1.4,.955,.486),float3(3.05,2.42,1.22),smoothstep(.35,.85,dry)),browning*.80)"
        self.assertEqual((code.count(straw), code.count(pale)), (1, 1))
        code = code.replace(straw, "").replace(pale, "pigment*float3(1.4,.955,.486),browning*.76)")
        start = code.index("// Between the blades of the scan's picture")
        code = code[:start] + code[code.index("float film =", start):]
        self.assertEqual(code.count("open"), 3)
        code = code.replace("lerp(.72,1.,open)", "lerp(.72,1.,Packed.r)").replace(".45*open)", ".45*Packed.r)").replace("saturate(open *", "saturate(Packed.r *")
        a, b = code.index("// The leaf atlas"), code.index("Gloss =")
        old = code[:a] + "Diffusion = leaf * lerp(.27,.14,dry) * (.64+.36*root) * (1.-.72*ice);\n" + code[b:]
        self.assertEqual(hashlib.sha256(old.encode()).hexdigest(), repair.OLD_LEAF)
        self.assertIn("saturate(Packed.b)", code[a:b])
        self.assertIn("PlantMasks.b", maps.RESPONSE)
        self.assertIn("saturate(ActiveORT)", maps.RESPONSE)

    def test_no_packaged_mesh_import_or_master_replacement_in_repair(self):
        source = Path(repair.__file__).read_text()
        self.assertIn("editor_snapshot", source)
        for token in ("delete_asset", "import_asset", "delete_all_material_expressions", "set_material_instance_parent"):
            self.assertNotIn(token, source)
        source = Path(importer.__file__).read_text().split("def ensure_master_materials", 1)[1].split("def import_scan_texture", 1)[0]
        self.assertNotIn("delete_asset", source)


if __name__ == "__main__":
    unittest.main()
