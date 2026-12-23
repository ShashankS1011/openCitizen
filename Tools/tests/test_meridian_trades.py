"""Contract tests on the actual fitted and manufactured rooms."""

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

from Tools.sites.city_gen_v2.nightlane import catalogue as lane, verify as survey
from Tools.sites.city_gen_v2.tenants50 import catalogue as tenants
from Tools.sites.city_gen_v2.tenants50.publish import FINISH
from Tools.sites.city_gen_v2.trades import catalogue as cat, publish, verify
from Tools.sites.city_gen_v2.trades.merchants import HANDED, OPTIONS
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.unreal import import_meridian_trades as editor


class Trades(unittest.TestCase):
    def test_fits_the_original_reveals(self):
        all_ids = {p["id"] for p in (*lane.units(), *tenants.pieces())}
        self.assertTrue(all_ids.isdisjoint(editor.ENTRIES))
        self.assertEqual(Counter(cat.UNITS.values()), {cat.LEFT: 6, cat.RIGHT: 6, cat.DISPLAY: 3})
        originals = {p["id"]: p for p in (*lane.units(), *tenants.pieces())}
        for key, profile in HANDED.items():
            slug = key[5:]
            library = tenants if key.startswith("tn50_") else lane
            self.assertEqual(profile, library.UNITS[slug])
            for replacement in OPTIONS[profile]:
                if replacement not in editor.ENTRIES:
                    continue
                other = editor.ENTRIES[replacement]
                old = originals[key]
                for field in (
                    "width_m",
                    "depth_m",
                    "pavement_z_m",
                    "bounds_min",
                    "bounds_max",
                    "family",
                    "pivot",
                    "through",
                ):
                    self.assertEqual(old[field], other[field], (key, replacement, field))
                self.assertEqual(set(old["canopy_choices"]), set(other["canopy_choices"]))
                self.assertEqual(other["exits"], other["doors"])
                self.assertEqual(bool(other["doors"]), replacement in cat.OPEN)
                if old["doors"]:
                    _, _, x, w, d = profile
                    name = replacement[5:]
                    entry = (x, 0.0, cat.FLOOR)
                    self.assertEqual(other["doors"], [lane.door(name, entry, (0, -1, 0), w)])
                    self.assertEqual(other["routes"], [lane.route(name, entry, (x, d, cat.FLOOR), w, 2.41)])
                    self.assertEqual(tuple(other["staff_aisle"][0]), entry)
                    self.assertAlmostEqual(other["staff_aisle"][-1][1], d + 0.62)
                    self.assertEqual(other["staff_aisle"][-1][0], x)
                else:
                    self.assertEqual((other["doors"], other["routes"], other["staff_aisle"]), ([], [], []))

    def test_installer(self):
        stock = {m for row in editor.base.validate() for m in row["materials"]}
        rows = editor.validate(inventory=stock)
        self.assertEqual(len(rows), 15)
        self.assertEqual(len(set(r["signature"] for r in rows)), 15)
        self.assertEqual({r["path"].split("/")[4] for r in rows}, {"MeridianTrades"})
        with self.assertRaisesRegex(ValueError, "Material not present"):
            editor.validate(inventory=set())
        changed = deepcopy(rows)
        changed[0]["collision_triangles"] = 0
        with patch.object(editor.base, "validate_kit", return_value=changed):
            with self.assertRaisesRegex(ValueError, "Missing tenant body"):
                editor.validate()
        with patch.object(editor.cat, "inventory", return_value={}):
            with self.assertRaisesRegex(ValueError, "inventory does not match"):
                editor.validate()

    def test_real_room_sweeps_and_fixtures(self):
        stats = verify.audit()
        self.assertEqual(stats["connected_shops"], 15)
        self.assertEqual(stats["lamps"], 42)
        self.assertEqual(stats["awnings"], 60)
        for prefix in ("visual_", "body_"):
            self.assertEqual(stats[prefix + "routes"], 12)
            self.assertEqual(stats[prefix + "staff_aisles"], 12)
            self.assertEqual(stats[prefix + "counters"], 12)
            self.assertEqual(stats[prefix + "closed_bays"], 3)
            self.assertGreater(stats[prefix + "stacks"], 0)
        self.assertLess(stats["visual_triangles"], 540000)
        self.assertLess(stats["body_triangles"], 9600)

    def test_side_aisle_is_really_swept(self):
        for key in ("tn50_luthier", "tn50_relay"):
            row = editor.ENTRIES[key]
            scene = Triangles()
            t = survey.faces(editor.SOURCE, key, True)
            scene.index_faces(t)
            self.assertTrue(verify.circulation(scene, key, row))
            x = row["staff_aisle"][2][0]
            obstacle = np.asarray([[[x - 0.05, 1.68, 0.96], [x + 0.06, 1.68, 0.96], [x, 1.74, 1.12]]])
            scene.index_faces(np.concatenate((t, obstacle)))
            with self.assertRaisesRegex(ValueError, "staff aisle blocked"):
                verify.circulation(scene, key, row)

    def test_reproducible_pair_signatures(self):
        """At most one temporary room on disk, irrespective of kit size."""
        rows = []
        for spec in cat.pieces():
            with tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp)
                rows.append(publish.emit(spec, dest))
                for suffix in (".glb", "_c.glb"):
                    name = spec["id"] + suffix
                    self.assertEqual(
                        sha256((dest / name).read_bytes()).digest(),
                        sha256((editor.SOURCE / name).read_bytes()).digest(),
                        name,
                    )
            gc.collect()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            publish.index(dest, rows)
            for name in ("inventory.json", cat.MANIFEST):
                self.assertEqual((dest / name).read_bytes(), (editor.SOURCE / name).read_bytes())
            with self.assertRaisesRegex(ValueError, "empty folder"):
                publish.generate(dest)

    def test_tiered_wear_and_sources(self):
        lamps = {q[0] for q in lane.SOURCES.values()}
        for row in editor.validate():
            raw = (editor.SOURCE / (row["id"] + ".glb")).read_bytes()
            end = 20 + struct.unpack_from("<I", raw, 12)[0]
            data = json.loads(raw[20:end])
            peak = np.zeros(2, dtype=np.uint8)
            lit = False
            for p in data["meshes"][0]["primitives"]:
                mat = data["materials"][p["material"]]
                name = mat["name"]
                attrs = data["accessors"][p["attributes"]["COLOR_0"]]
                view = data["bufferViews"][attrs["bufferView"]]
                self.assertEqual(
                    (attrs["type"], attrs["componentType"], attrs["normalized"]), ("VEC4", 5121, True)
                )
                rgba = np.frombuffer(raw, np.uint8, attrs["count"] * 4, end + 8 + view["byteOffset"]).reshape(
                    -1, 4
                )
                if name in lamps:
                    lit = True
                    swatch = np.asarray(mat["pbrMetallicRoughness"]["baseColorFactor"])
                    self.assertTrue((rgba == np.rint(swatch * 255)).all(), name)
                elif FINISH[name] is None:
                    self.assertTrue((rgba == 255).all(), name)
                else:
                    self.assertTrue((rgba[:, 2:] == (0, 255)).all(), name)
                    self.assertTrue((rgba[:, :2] <= np.rint(np.array(FINISH[name]) * 255)).all(), name)
                    peak = np.maximum(peak, rgba[:, :2].max(axis=0))
            self.assertTrue(lit, row["id"])
            self.assertTrue((peak > 35).all(), row["id"])


if __name__ == "__main__":
    unittest.main()
