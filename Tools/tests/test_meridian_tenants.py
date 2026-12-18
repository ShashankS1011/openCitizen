"""Contract tests for the six new occupied storefronts."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import gc
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.nightlane import catalogue as nl, verify as nv
from Tools.sites.city_gen_v2.tenants50 import catalogue as cat, publish as export, verify as proof
from Tools.unreal import import_meridian_tenants as editor


class TenantChecks(unittest.TestCase):
    def test_matching_envelopes(self):
        by_name = dict(
            apothecary="dye", chart="splice", oven="broth", cast="optic", dive="overhaul", chandler="overhaul"
        )
        self.assertEqual(set(by_name), set(cat.UNITS))
        self.assertEqual(Counter(p["width_m"] for p in cat.pieces()), {4: 2, 6: 2, 8: 2})
        for row in cat.pieces():
            name = row["id"].removeprefix(cat.PREFIX)
            w, d, x, width, reach = nl.UNITS[by_name[name]]
            if name == "chandler":
                x = -x
            self.assertEqual(cat.UNITS[name], (w, d, x, width, reach))
            self.assertEqual(row["bounds_min"], [-w / 2, -0.18, nl.SKIRT])
            self.assertEqual(row["bounds_max"], [w / 2, d, nl.ROOF])
            self.assertEqual(row["family"], "workshop")
            self.assertEqual(row["pivot"], "front")
            self.assertFalse(row["through"])
            self.assertFalse(row["companions"])
            start = (x, 0.0, nl.CURB)
            self.assertEqual(row["doors"], [nl.door(name, start, (0, -1, 0), width)])
            self.assertEqual(row["exits"], row["doors"])
            self.assertEqual(row["routes"], [nl.route(name, start, (x, reach, nl.CURB), width, 2.41)])
            self.assertEqual(set(row["canopy_choices"]), set(nl.shades(by_name[name])))
            self.assertEqual(row["canopy_choices"][0], row["canopy"])

    def test_preflight(self):
        rows = editor.validate()
        self.assertEqual(len(rows), 6)
        lamps = {tuple(next(lamp for lamp in r["lights"] if lamp["id"] == "task")["colour"]) for r in rows}
        self.assertEqual(len(lamps), 6)
        with self.assertRaisesRegex(ValueError, "Material not present"):
            editor.validate(inventory=set())
        for k, value, msg in (
            ("collision_triangles", 0, "Missing tenant body"),
            ("path", "wrong", "invalid identity"),
            ("bounds_max", [4, 30, 5], "bounds exceeded"),
        ):
            sample = deepcopy(rows)
            sample[0][k] = value
            with patch.object(editor, "validate_kit", return_value=sample):
                with self.assertRaisesRegex(ValueError, msg):
                    editor.validate()
        sample = deepcopy(rows)
        sample[0]["lights"][0]["point"][0] = 6246.0
        with patch.object(editor, "validate_kit", return_value=sample):
            with self.assertRaisesRegex(ValueError, "inventory does not match"):
                editor.validate()

    def test_remanufacture(self):
        """Compare bytes one shop at a time to bound temporary disk size."""
        rows = []
        for p in cat.pieces():
            key = p["id"]
            with tempfile.TemporaryDirectory() as output:
                dest = Path(output)
                rows.append(export.emit(export.build(key), key, dest))
                for suffix in (".glb", "_c.glb"):
                    a = sha256((editor.SOURCE / (key + suffix)).read_bytes()).digest()
                    b = sha256((dest / (key + suffix)).read_bytes()).digest()
                    self.assertEqual(a, b, key + suffix)
            gc.collect()
        with tempfile.TemporaryDirectory() as output:
            dest = Path(output)
            export.index(dest, rows)
            for name in (cat.MANIFEST, "inventory.json"):
                self.assertEqual((editor.SOURCE / name).read_bytes(), (dest / name).read_bytes())
            with self.assertRaisesRegex(ValueError, "empty folder"):
                export.generate(dest)

    def test_geometry(self):
        summary = proof.audit()
        self.assertEqual(summary["visual_triangles"], 270392)
        self.assertEqual(summary["body_triangles"], 2612)
        self.assertEqual(summary["lamps"], 18)
        self.assertEqual(summary["awnings"], 20)
        self.assertEqual(summary["connected_shops"], 6)
        for column in ("visual_", "body_"):
            self.assertEqual(summary[column + "counters"], 6)
            self.assertEqual(summary[column + "routes"], 6)
            self.assertEqual(summary[column + "side_aisles"], 4)
            self.assertEqual(summary[column + "stacks"], 16)

    def test_reject_blocked_aisle_and_staff_position(self):
        name = cat.PREFIX + "dive"
        data = editor.ENTRIES[name]
        t = nv.faces(editor.SOURCE, name, True)
        for lowx, lowy, msg in ((-2.47, 4.33, "staff envelope"), (0.371, 2.261, "side aisle")):
            obstruction = np.array(
                [
                    [[lowx, lowy, z], [lowx + 0.117, lowy, z], [lowx + 0.117, lowy + 0.183, z]]
                    for z in (1.0, 1.2)
                ]
            )
            with self.assertRaisesRegex(ValueError, msg):
                proof.visit(np.concatenate((t, obstruction)), data)

    def test_tiered_attributes(self):
        seen = set()
        emitters = set()
        peak = np.zeros(2, dtype=np.uint8)
        for row in editor.validate():
            raw = (editor.SOURCE / (row["id"] + ".glb")).read_bytes()
            end = 20 + struct.unpack_from("<I", raw, 12)[0]
            doc = json.loads(raw[20:end])
            for primitive in doc["meshes"][0]["primitives"]:
                material = doc["materials"][primitive["material"]]
                name = material["name"]
                a = doc["accessors"][primitive["attributes"]["COLOR_0"]]
                b = doc["bufferViews"][a["bufferView"]]
                self.assertEqual((a["type"], a["componentType"], a["normalized"]), ("VEC4", 5121, True))
                rgba = np.frombuffer(raw, np.uint8, a["count"] * 4, end + 8 + b["byteOffset"]).reshape(-1, 4)
                if name in export.FINISH:
                    seen.add(name)
                    limits = export.FINISH[name]
                    if limits is None:
                        self.assertTrue((rgba == 255).all(), name)
                    else:
                        self.assertTrue((rgba[:, 2:] == (0, 255)).all(), name)
                        self.assertTrue((rgba[:, :2] <= np.rint(np.array(limits) * 255)).all(), name)
                        peak = np.maximum(peak, rgba[:, :2].max(axis=0))
                else:
                    emitters.add(name)
                    swatch = np.array(material["pbrMetallicRoughness"]["baseColorFactor"])
                    self.assertTrue((rgba == np.rint(swatch * 255)).all(), name)
        self.assertEqual(seen, set(export.FINISH))
        self.assertEqual(emitters, {n[0] for n in nl.SOURCES.values()})
        self.assertTrue((peak > 50).all())


if __name__ == "__main__":
    unittest.main()
