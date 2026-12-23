"""Signed ground, source preservation and publication integrity for the NEXT district."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Tools.sites.city_gen_v2 import publish_quarter_ground as publisher
from Tools.sites.city_gen_v2 import publish_plating as original
from Tools.unreal import quarter_ground_receipt as receipt


class QuarterGround(unittest.TestCase):
    def test_reviewed_pair_inventory_and_receipt_pin(self):
        contract = receipt.read_receipt(publisher.RECIPE)
        self.assertEqual(contract["schema"], "meridian_quarter_ground_v1")
        hosts = {f"meridian_next_chunk_{n}" for n in (14, 17, 19, 21, 22, 23, 25, 26, 27)}
        self.assertEqual({p["id"] for p in contract["parts"]}, hosts | {"th01_pier"})
        self.assertEqual(len(contract["parts"]), 10)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            contract["parts"].pop()
            (output / receipt.RECEIPT).write_text(json.dumps(contract, indent=2) + "\n")
            with self.assertRaisesRegex(ValueError, "Unapproved"):
                receipt.validate(output)

    def test_failed_publication_leaves_no_partial_overlay_or_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "new"

            def fail(source, stage):
                (stage / "one-file").write_bytes(b"incomplete")
                raise ValueError("Broken tile")

            with patch.object(publisher, "_build", side_effect=fail):
                with self.assertRaisesRegex(ValueError, "Broken tile"):
                    publisher.publish(output)
                self.assertFalse(list(Path(temp).iterdir()))
                output.mkdir()
                existing = output / "keep"
                existing.write_bytes(b"parent")
                with self.assertRaisesRegex(ValueError, "new ground staging"):
                    publisher.publish(output)
                self.assertEqual(existing.read_bytes(), b"parent")

    def test_signed_overlay_and_independent_import_validation(self):
        # Regenerate the exact reviewed pairs, including the pier subtraction
        # from the same in-memory tile 17. Never write to the installed kits.
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "overlay"
            rows = publisher.publish(stage)
            self.assertEqual(receipt.validate(stage), rows)
            self.assertEqual(len(list(stage.glob("*/*.glb"))), 20)
            docs = receipt.checked_kits(stage, receipt.read_receipt(publisher.RECIPE), allow_original=True)
            self.assertEqual(len(docs[original.GROUND.name]["modules"]), 46)
            self.assertEqual(len(docs[original.house.KIT.name]["parts"]), 36)
            pier = stage / original.house.KIT.name / "th01_pier_c.glb"
            with pier.open("r+b") as stream:
                stream.seek(-1, 2)
                last = stream.read(1)
                stream.seek(-1, 2)
                stream.write(bytes([last[0] ^ 1]))
            with self.assertRaisesRegex(ValueError, "th01_pier_c"):
                receipt.validate(stage)
            with self.assertRaisesRegex(ValueError, "th01_pier_c"):
                publisher.publish(source=stage)

    def test_unfitted_street_export_keeps_original_bridge_colliders(self):
        # The old lettering and berth recipes must keep reproducing their
        # own hosts. Tile 27 exercises the seam and both collapsed miters.
        spec = json.loads(original.ground.DEFAULT_SPEC.read_bytes())
        contract = receipt.read_receipt(publisher.RECIPE)
        host = next(p for p in contract["parts"] if p["id"] == "meridian_next_chunk_27")
        files = original._Files()
        row, = original.ground.road_tiles(spec["chunks"], files, plated=True, select={27})
        self.assertEqual(row["id"], host["id"])
        self.assertEqual(row["collision_tris"], host["before"]["collision_triangles"])
        for suffix, field in ((".glb", "visual"), ("_c.glb", "collision")):
            data = files.data[host["id"] + suffix]
            self.assertEqual(sha256(data).hexdigest(), host["base"][field])


if __name__ == "__main__":
    unittest.main()
