"""Build or audit the independent Night Lane kit without an Unreal session.

MERIDIAN_NIGHT_LANE_SOURCE can select a previously exported kit. Set
NIGHT_LANE_FULL_CONTACTS=1 to exercise the more expensive triangle SAT
check on every visual part. Contact between all attachments and all
compatible hosts is checked even in the quick run.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.sites.city_gen_v2.nightlane import catalogue as cat, publish, verify
from Tools.unreal import import_meridian_night_lane as imp


class NightLane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("MERIDIAN_NIGHT_LANE_SOURCE") or (imp.SOURCE / cat.MANIFEST).is_file():
            cls.source = imp.SOURCE
        else:
            temp = TemporaryDirectory()
            cls.addClassCleanup(temp.cleanup)
            cls.source = Path(temp.name)
            publish.generate(cls.source)
        cls.records = imp.validate(cls.source)
        cls.stock = {p["id"]: p for p in cls.records}

    def test_coverage_and_placement_contract(self):
        wanted = Counter(
            workshop=7,
            service=7,
            upper=5,
            roof=3,
            cart=5,
            awning=10,
            bridge=4,
            duct=4,
            word=27,
            glazing=1,
        )
        self.assertEqual(Counter(p["family"] for p in self.records), wanted)
        self.assertEqual(len(imp.SOLID), 35)
        self.assertEqual(set(self.stock), imp.REQUIRED)
        self.assertEqual({k for k, p in self.stock.items() if cat.PANE in p["materials"]}, set(cat.BAYS))
        self.assertTrue(all(imp.ENTRIES[k]["family"] == "upper" for k in cat.BAYS))
        self.assertEqual(sum(len(v) for v in cat.BAYS.values()), 12)
        shops = {s["id"]: s for s in cat.units()}
        self.assertEqual([k for k, s in shops.items() if s["through"]], ["nl41_dispatch"])
        self.assertEqual(len(shops["nl41_dispatch"]["doors"]), 2)
        self.assertEqual(len({s["canopy"] for s in list(shops.values())[:10]}), 10)
        self.assertEqual(len({self.stock[s["canopy"]]["signature"] for s in shops.values()}), 10)
        for record in shops.values():
            self.assertEqual(record["roof_m"], cat.ROOF)
            self.assertEqual(record["pavement_z_m"], 0.04)
            self.assertEqual(record["canopy"], record["canopy_choices"][0])
            self.assertEqual(len(set(record["canopy_choices"])), len(record["canopy_choices"]))
            for k in record["canopy_choices"]:
                self.assertEqual(record["width_m"], imp.ENTRIES[k]["width_m"])
            for door in record["doors"]:
                self.assertGreaterEqual(door["width_m"], 1.34)
        for span in cat.spans():
            self.assertAlmostEqual(span["routes"][0]["width_m"], span["span_m"] - 0.8)
            self.assertEqual(span["routes"][0]["height_m"], 3.52)
        for host, variants in cat.inventory()["legends"].items():
            self.assertEqual(len({s["text"] for s in variants}), 3)
            self.assertEqual(len({self.stock[s["id"]]["signature"] for s in variants}), 3)
            self.assertTrue(all(s["host"] == host for s in variants))
            self.assertTrue(all(s["id"] not in imp.SOLID for s in variants))

    def test_geometry_light_paths_and_capsule_envelopes(self):
        full = os.environ.get("NIGHT_LANE_FULL_CONTACTS") == "1"
        audit = verify.audit(self.source, full=full)
        n = audit["counts"]
        charts = audit["aperture_samples_of_35"]
        self.assertEqual({k: len(v) for k, v in charts.items()}, {k: len(v) for k, v in cat.BAYS.items()})
        self.assertTrue(all(len(pair) == 2 and min(pair) >= 7 for room in charts.values() for pair in room))
        self.assertEqual(n["visual_routes"], 15)
        self.assertEqual(n["physical_routes"], 15)
        self.assertEqual(n["physical_decks"], 6)
        self.assertEqual(n["visual_decks"], 6)
        self.assertEqual(n["visual_stacks"], 61)
        self.assertEqual(n["physical_stacks"], 61)
        self.assertEqual(n["lamps"], sum(len(p["lights"]) for p in self.records))
        if full:
            self.assertEqual(n["connected_parts"], len(imp.REQUIRED))
            count = n["attachments"]
        else:
            count = sum(
                verify.fittings(self.source, s, verify.faces(self.source, s["id"])) for s in cat.units()
            )
        total = sum(len(s["canopy_choices"]) + len(s["companions"]) for s in cat.units())
        self.assertEqual(count, total + len(list(cat.words())))
        self.assertEqual(audit["uv"]["triangles"], n["visual_triangles"])
        self.assertEqual(audit["uv"]["nanite_flat"] + audit["uv"]["nanite_reversed"], 0)

    def test_invalid_door_blocker_or_floating_trim_is_rejected(self):
        key = "nl41_dispatch"
        c = verify.faces(self.source, key, True)
        spec = imp.ENTRIES[key]
        bad = np.array([[[-0.5, 3.0, 1.88], [0.4, 3.0, 1.88], [0.1, 3.0, 0.76]]])
        with self.assertRaisesRegex(ValueError, "obstruction"):
            verify.access(np.concatenate((c, bad)), spec, key)
        letters = verify.faces(self.source, "nl41_word_dispatch_2")
        self.assertFalse(verify.meets(letters - [0.0, 2.0, 0.0], verify.faces(self.source, key)))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify.geometry(np.concatenate((letters, letters[:1, ::-1])), spec, key)
        with self.assertRaisesRegex(ValueError, "outside"):
            verify.geometry(letters + [0.0, 0.0, cat.ROOF], spec, key)

    def test_blocked_bay_landing_and_unsupported_cap(self):
        key = "nl41_balcony"
        spec = imp.ENTRIES[key]
        t = verify.faces(self.source, key)
        # A hanging shelf through the access line at chest level.
        shelf = np.array([[[-0.08, -0.81, 1.53], [0.46, -0.84, 1.49], [0.08, -0.64, 1.52]]])
        with self.assertRaisesRegex(ValueError, "upper deck"):
            verify.landing(np.concatenate((shelf, t)), spec, key)
        # An unrelated flat cover in front of both rear windows.
        y = spec["depth_m"] + 0.03
        points = np.array([[-5, y, -0.01], [5, y, -0.01], [5, y, 4.0], [-5, y, 4.0]])
        obstruction = points[[[0, 1, 2], [0, 2, 3]]]
        with self.assertRaisesRegex(ValueError, "occludes"):
            verify.glazing(self.source, key, np.concatenate((t, obstruction)))
        # Visual roof reports still pass in isolation when a whole plant
        # floats, so check the mating surfaces against an actual host.
        feet, seats = {}, {}
        for module in ("nl41_galley", "nl41_flue"):
            t = verify.faces(self.source, module)
            verify.stack_planes(t, imp.ENTRIES[module], module, feet, seats)
        self.assertEqual(verify.stack_checks(feet, seats), 2)
        feet["nl41_flue"] += [0.0, 0.0, 0.11]
        with self.assertRaisesRegex(ValueError, "detached upper"):
            verify.stack_checks(feet, seats)

    def test_materials_have_originals_and_stable_bindings(self):
        names = {Path(path).name for path in imp.originals(self.records)}
        self.assertEqual(len(imp.CHILDREN), 6)
        self.assertFalse(set(imp.CHILDREN) & names)
        self.assertEqual(imp.validate(self.source, names), self.records)
        for name, (path, rgb, intensity) in imp.CHILDREN.items():
            self.assertTrue(path.startswith(imp.MI_ROOT + "/MI_Emissive_"))
            self.assertTrue(name.startswith("MI_NL41_"))
            self.assertLessEqual(max(rgb), 1.0)
            self.assertGreater(intensity, 0.0)
        with self.assertRaisesRegex(ValueError, "Missing source"):
            imp.validate(self.source, names - {"MI_Emissive_Magenta"})
        with self.assertRaisesRegex(ValueError, "fresh directory"):
            publish.generate(self.source)

    def test_scoped_light_changes_and_stale_inventory(self):
        key = "nl41_broth"
        spec = imp.ENTRIES[key]
        recipe = self.stock[key]
        ids = {f["id"]: f["priority"] for f in recipe["lights"]}
        self.assertGreater(ids["serving"], ids["mark"])
        erroneous = deepcopy(recipe["lights"])
        erroneous[0]["aim"] = [0.0, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "light frame"):
            imp.check_lights(key, erroneous, spec)
        erroneous = deepcopy(recipe)
        erroneous["lights"][0]["priority"] = 99
        with self.assertRaisesRegex(ValueError, "fixture"):
            imp.check_lights(key, erroneous["lights"], spec)
        self.assertNotEqual(
            cat.inventory([recipe] + [r for r in self.records if r != recipe]),
            cat.inventory([erroneous] + [r for r in self.records if r != recipe]),
        )

    def test_reproducible_material_and_triangle_rosters(self):
        # Do not depend on binary float equality between CPU architectures.
        with TemporaryDirectory() as d:
            for name in ("nl41_optic", "nl41_cape04_tap", "nl41_valve", "nl41_word_broth_1"):
                for p in publish.export_one(imp.ENTRIES[name], Path(d)):
                    actual = self.stock[p["id"]]
                    for field in ("family", "materials", "triangles", "collision_triangles", "glass"):
                        self.assertEqual(actual.get(field), p.get(field), p["id"])
                    np.testing.assert_allclose(actual["bounds_max"], p["bounds_max"], atol=0.00011)

    def test_wrong_owner_stops_before_any_change(self):
        calls = []
        assets = {}

        class Instance:
            def __init__(self, name, parent=None):
                self.path, self.parent = name, parent

            def get_editor_property(self, prop):
                if prop == "parent":
                    return self.parent
                raise KeyError(prop)

            def get_path_name(self):
                return self.path + "." + Path(self.path).name

        master = Instance(imp.PARENT)
        for path in imp.originals(self.records):
            assets[path] = Instance(path, master)
        name = list(imp.CHILDREN)[-1]
        key = imp.MI_ROOT + "/" + name
        assets[key] = Instance(key, assets[imp.CHILDREN[name][0]])
        editor = SimpleNamespace(
            does_asset_exist=assets.__contains__,
            load_asset=assets.get,
            get_metadata_tag=lambda item, field: "other-owner",
            save_loaded_asset=lambda item, **opts: calls.append(item),
        )
        params = SimpleNamespace(
            get_material_instance_vector_parameter_value=lambda *args: SimpleNamespace(r=1.0, g=0.9, b=0.8),
            set_material_instance_scalar_parameter_value=lambda *args: calls.append(args),
        )
        ue = SimpleNamespace(
            EditorAssetLibrary=editor, MaterialEditingLibrary=params, MaterialInstanceConstant=Instance
        )
        with self.assertRaisesRegex(RuntimeError, "Unexpected owner"):
            imp.prepare(ue, self.records)
        self.assertFalse(calls)


if __name__ == "__main__":
    unittest.main()
