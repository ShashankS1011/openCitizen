"""Geometry-derived weathering, external material slots and archive replay."""
import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.courtcity import catalog, kit
from Tools.sites.city_gen_v2.nightlane import publish
from Tools.sites.city_gen_v2.quarters import paving, surface_masks, upgrade_masks
from Tools.sites.city_gen_v2.quarters.publish import LAYOUT, STAMP, header, packed, source


def channels(data):
    end = 20 + int.from_bytes(data[12:16], "little")
    doc = json.loads(data[20:end])
    for q in doc["meshes"][0]["primitives"]:
        acc = doc["accessors"][q["attributes"]["COLOR_0"]]
        view = doc["bufferViews"][acc["bufferView"]]
        name = doc["materials"][q["material"]]["name"]
        yield name, np.frombuffer(data, "u1", count=4*acc["count"],
                                  offset=end+8+view["byteOffset"]).reshape(-1, 4)


class TestQuarterMasks(unittest.TestCase):
    def test_keep_lamps_glazing_foliage_and_source_swatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bay.glb"
            doc = _GLB("bay")
            tri = np.array([[[0, 0, 0], [.6, 0, 0], [0, .025, 0]],
                            [[.6, 0, 0], [0, 0, 0], [0, 0, .025]]])
            for i, name in enumerate(("MI_PBR_CopperBrass", "MI_PBR_FoliageGreen",
                                      "MI_PBR_ArchGlass_CurtainWall", "MI_NL41_Ember")):
                doc.primitive(tri + i, (name, (.72, .32, .27)))
            doc.write(path)
            raw = path.read_bytes()
            self.assertEqual(surface_masks.coat(path), 1)
            new = path.read_bytes()
            old, fitted = dict(channels(raw)), dict(channels(new))
            copper = fitted.pop("MI_PBR_CopperBrass")
            self.assertGreater(np.ptp(copper[:, 1]), 0)
            self.assertTrue(np.all(copper[:, 2:] == (0, 255)))
            for name, colours in fitted.items():
                np.testing.assert_array_equal(colours, old[name])
            self.assertEqual(surface_masks.coat(path), 0)
            self.assertEqual(path.read_bytes(), new)
            surface_masks.coat(path, restore=True)
            self.assertEqual(path.read_bytes(), raw)
            bad = bytearray(raw)
            bad[raw.index(old["MI_PBR_CopperBrass"].tobytes())] ^= 1
            path.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, "authored vertex layer"):
                surface_masks.coat(path)
            self.assertEqual(path.read_bytes(), bad)

    def test_generated_house_and_workshop(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            lot = next(lot for lot in catalog.lots() if lot.id == "cc41_cove_10")
            workshop = next(item for item in publish.spec() if item["id"] == "nl41_splice")
            for item in (kit.export(kit.model(lot), dest), publish.export_one(workshop, dest)[0]):
                key = item["id"]
                path = dest / (key + ".glb")
                raw = path.read_bytes()
                proxy = (dest / (key + "_c.glb")).read_bytes()
                self.assertEqual(sha256(raw + proxy).hexdigest(), item["signature"])
                steel = dict(channels(raw))["MI_PBR_SCInt_StructuralRib"]
                self.assertTrue((np.ptp(steel[:, :2], axis=0) > 0).all())
                self.assertTrue((steel[:, 2] == 0).all())
                self.assertEqual(surface_masks.coat(path), 0)
                surface_masks.coat(path, restore=True)
                self.assertNotEqual(path.read_bytes(), raw)
                surface_masks.coat(path)
                self.assertEqual(path.read_bytes(), raw)
            self.assertFalse(surface_masks.host("nl41_splice_glass"))
            self.assertFalse(surface_masks.host("nl41_word_dye_1"))

    def test_rebind_only_the_paving_receipt_and_restore_both_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            old, new, replay = out/"legacy", out/"upgrade", out/"replay"
            decks = old / "meridian_paving"
            decks.mkdir(parents=True)
            doc = _GLB("mp45_000")
            values = np.array([[0, 0, 0, 0, 0], [0, 0, -1, 0, 1], [1, 0, 0, 1, 0]])
            paving.store_piece(doc, [values], ("MI_PBR_CopperBrass", (.71, .51, .21)), (0, 0, 0))
            record = paving.write_visual(doc, decks)
            visual = decks / "mp45_000.glb"
            expected = visual.read_bytes()
            self.assertTrue((dict(channels(expected))["MI_PBR_CopperBrass"] == 255).all())
            surface_masks.coat(visual, paving=True, restore=True)
            path = paving.FOLDER + "/SM_mp45_000.SM_mp45_000"
            record.update(path=path, blocks=[11], position=[0, 0, 0], signature=sha256(visual.read_bytes()).hexdigest())
            receipt = packed(dict(folder=paving.FOLDER, schema="meridian_paving_v1", sections={"blocks": 1}, parts=[record]))
            (decks / "meridian_paving.json").write_bytes(receipt)
            plan = dict(paving=sha256(receipt).hexdigest(), cuts=[1], block_part_ids=["mp45_000"],
                        blocks=[path], instances=[[0, 0, 0, 0, 0, 0.]])
            for folder in ("finished", "architecture"):
                (old / folder).mkdir()
                data = packed(dict(plan, edition=folder))
                (old / folder / LAYOUT.name).write_bytes(data)
                (old / folder / STAMP.name).write_text(header(source().read_bytes(), data))
            self.assertEqual(upgrade_masks.stage(new, work=old), 1)
            self.assertEqual((new / "meridian_paving" / visual.name).read_bytes(), expected)
            self.assertEqual(upgrade_masks.stage(replay, work=new, restore=True), 1)
            for parent in old.rglob("*"):
                if parent.is_file():
                    self.assertEqual(parent.read_bytes(), (replay / parent.relative_to(old)).read_bytes())
            (old / "finished" / STAMP.name).write_text("stale")
            with self.assertRaisesRegex(ValueError, "Stale"):
                upgrade_masks.stage(out / "foreign", work=old)
