"""Source preservation and editor contracts for the planted micro-kits."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import det, nanite_uv
from Tools.sites.city_gen_v2.topiary.__main__ import export
from Tools.sites.city_gen_v2.topiary import graft
from Tools.unreal import import_meridian_topiary as importer
from Tools.unreal import meridian_topiary_receipt as receipt
from Tools.unreal.import_meridian_homes import mapping

ROOT = Path(__file__).resolve().parents[2]


class PropertyBag:
    """Only the get/set API used by the importer. Identity matters for assets."""

    def __init__(self, name, **attrs):
        self.name = name
        self.attrs = attrs

    def get_editor_property(self, key):
        return self.attrs[key]

    def set_editor_property(self, key, value):
        self.attrs[key] = value

    def get_name(self):
        return self.name

    def get_path_name(self):
        return "/Game/" + self.name

    def get_material(self, i):
        return self.attrs["static_materials"][i].get_editor_property("material_interface")

    def get_bounding_box(self):
        return SimpleNamespace(
            min=SimpleNamespace(x=-144.0, y=-144.0, z=0.0), max=SimpleNamespace(x=144.0, y=144.0, z=347.0)
        )


def vessel(mesh, names, proxy=None):
    materials = [
        PropertyBag(n, material_slot_name=n, material_interface=PropertyBag(n + " finish")) for n in names
    ]
    setup = PropertyBag(
        "body",
        agg_geom=["cylinder", "seat"],
        collision_trace_flag="default",
        phys_material=PropertyBag("stone"),
        double_sided_geometry=True,
    )
    return PropertyBag(
        mesh,
        body_setup=setup,
        complex_collision_mesh=proxy,
        static_materials=materials,
        nanite_settings=PropertyBag("settings", enabled=True, position_precision=6, shape_preservation=1),
    )


class EditorContract(unittest.TestCase):
    def test_copy_collision_and_change_only_plant_slots(self):
        names = ["stone", "wood", "brass", "rim", "light", "soil", "foliage", "bark", "water", "strut"]
        row = dict(id="tree", kind="olive", materials=names)
        leaf, bark = PropertyBag("leaf"), PropertyBag("bark")
        ue = SimpleNamespace(NaniteShapePreservation=SimpleNamespace(PRESERVE_AREA=1))
        ed = SimpleNamespace(
            get_simple_collision_count=lambda x: len(importer.body(x).attrs["agg_geom"]),
            get_convex_collision_count=lambda _: 0,
        )
        for proxy in (None, PropertyBag("walkable_proxy")):
            with self.subTest(custom_proxy=bool(proxy)):
                source = vessel("old", names, proxy)
                original = [source.get_material(i) for i in range(len(names))]
                target = vessel("new", names)
                importer.body(target).attrs.update(agg_geom=["bad hull"], collision_trace_flag="complex")
                plan = importer.materials(source, row, mapping, leaf, bark)
                importer.fit(target, source, mapping, row, plan)

                def check():
                    importer.verify(ue, target, source, ed, mapping, row, plan)

                check()
                self.assertIs(importer.provider(target), proxy or source)
                self.assertEqual(importer.body(target).attrs, importer.body(source).attrs)
                for i, mi in enumerate(original):
                    self.assertIs(source.get_material(i), mi)
                    self.assertIs(target.get_material(i), {6: leaf, 7: bark}.get(i, mi))
                target.attrs["complex_collision_mesh"] = None
                with self.assertRaisesRegex(RuntimeError, "collision"):
                    check()
                target.attrs["complex_collision_mesh"] = proxy or source
                target.attrs["static_materials"][1].attrs["material_interface"] = leaf
                with self.assertRaisesRegex(RuntimeError, "finishes"):
                    check()
                with self.assertRaisesRegex(RuntimeError, "order"):
                    importer.fit(vessel("wrong", names[::-1]), source, mapping, row, plan)
                with self.assertRaisesRegex(RuntimeError, "original"):
                    importer.attach(source, source)

    def test_legacy_civic_glass_is_appended_after_existing_sections(self):
        # An older build still uses slot 5 for the light strip. All authored
        # indices and the reference collision must keep their meaning there.
        directory = ROOT / "SourceAssets/generated/districts/meridian_topiary"
        if not directory.is_dir():
            self.skipTest("The signed street kit is external")
        doc = json.loads((directory / receipt.MANIFEST).read_bytes())
        row = next(part for part in doc["parts"] if part["kind"] == "civic")
        names = row["materials"]
        glass = PropertyBag(importer.GLAZING.removeprefix("/Game/"))
        lib = SimpleNamespace(load_asset=lambda path: glass if path == importer.GLAZING else None)
        complete = vessel("new civic", names)
        prior = [k for k in names if k != importer.GLASS]
        old = vessel("old civic", prior)
        leaf, bark = PropertyBag("leaf"), PropertyBag("bark")
        self.assertFalse(importer.civic_v1(complete, row))
        self.assertTrue(importer.civic_v1(old, row))
        order, plan = importer.materials(old, row, mapping, leaf, bark, lib)
        self.assertEqual(order, [*prior, importer.GLASS])
        self.assertIs(plan[prior[5]], old.get_material(5))
        self.assertIs(plan[importer.GLASS], glass)
        self.assertIs(plan[names[11]], bark)
        target = vessel("new foliage", order)
        importer.fit(target, old, mapping, row, (order, plan))
        self.assertIs(importer.provider(target), old)
        self.assertIs(target.get_material(5), old.get_material(5))
        self.assertIs(target.get_material(14), glass)
        path = directory / (row["id"] + ".glb")
        before, data = receipt.read(path)
        with TemporaryDirectory() as tmp:
            after, payload = receipt.read(importer.ordered_file(path, tmp, order))
            self.assertEqual(payload, data)
        self.assertEqual([m["name"] for m in after["materials"]], order)
        for i, name in enumerate(order):
            src = before["meshes"][0]["primitives"][names.index(name)]
            self.assertEqual(after["meshes"][0]["primitives"][i], dict(src, material=i))
        with self.assertRaisesRegex(RuntimeError, "Unknown slot"):
            importer.materials(vessel("unknown", names[1:]), row, mapping, leaf, bark, lib)

    def test_render_bounds_cannot_hide_a_source_vertex_mismatch(self):
        class Geometry:
            SUCCESS = object()
            query = None

            @staticmethod
            def copy_mesh_from_static_mesh(mesh, output, options, lod):
                output.bounds = mesh.get_bounding_box()
                return output, Geometry.SUCCESS

            @staticmethod
            def get_mesh_bounding_box(dynamic):
                return dynamic.bounds

        ue = SimpleNamespace(
            DynamicMesh=SimpleNamespace,
            GeometryScriptCopyMeshFromAssetOptions=SimpleNamespace,
            GeometryScriptMeshReadLOD=SimpleNamespace,
            GeometryScript_AssetUtils=Geometry,
            GeometryScript_MeshQueries=Geometry,
            GeometryScriptOutcomePins=Geometry,
        )
        old = vessel("tree", ["stone"])
        self.assertEqual(importer.source_bounds(ue, old).min.z, 0.)
        ue.GeometryScriptOutcomePins = SimpleNamespace(SUCCESS=None)
        with self.assertRaisesRegex(RuntimeError, "source vertices"):
            importer.source_bounds(ue, old)

    def test_graft_addresses_keep_original_mesh_names(self):
        paths = set()
        for host in receipt.KINDS.values():
            for i in range(host.count):
                name = receipt.asset(host, i)
                self.assertTrue(name.startswith(receipt.FOLDER + "/"))
                self.assertEqual(name.split("/")[-1], host.package.split("/")[-1])
                self.assertNotEqual(name, host.package)
                paths.add(name)
        self.assertEqual(len(paths), 18)


def arrays(doc, data, i):
    dims = {"POSITION": 3, "NORMAL": 3, "TEXCOORD_0": 2, "indices": 3}
    return {
        k: np.frombuffer(raw, dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[meta["componentType"]]).reshape(
            -1, dims[k]
        )
        for k, meta, raw in receipt.streams(doc, data, i)
    }


class SourceRoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kits = ROOT / "SourceAssets/generated/loc_kit"
        cls.scans = ROOT / "SourceAssets/polyhaven"
        if not cls.scans.is_dir() or not cls.kits.is_dir():
            raise unittest.SkipTest("Requires source micro-kit GLBs and Nursery scans")
        work = TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.out = Path(work.name)
        cls.rows = export(cls.out, cls.kits, cls.scans)

    def test_all_eighteen_drawable_and_fixed(self):
        self.assertEqual(len(self.rows), 18)
        for row in self.rows:
            with self.subTest(row=row["id"]):
                host = receipt.KINDS[row["kind"]]
                orig = receipt.read(host.file(self.kits))
                actual = receipt.read(self.out / (row["id"] + ".glb"))
                self.assertEqual(receipt.envelope(*actual), receipt.envelope(*orig))
                for i, name in enumerate(row["materials"]):
                    if i not in host.crowns and i != host.wood:
                        self.assertEqual(receipt.signature(*actual, i), receipt.signature(*orig, i), name)
                        continue
                    self.assertNotEqual(receipt.signature(*actual, i), receipt.signature(*orig, i), name)
                    a = arrays(*actual, i)
                    ix = a["indices"]
                    xyz = a["POSITION"][ix]
                    uv = a["TEXCOORD_0"][ix]
                    face = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
                    self.assertTrue(np.all((face[:, None, :] * a["NORMAL"][ix]).sum(axis=-1) > 0.0))
                    for grid in (3200, 6400):
                        pos = np.floor(xyz * grid + 0.5)
                        snapped = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
                        self.assertTrue(np.all((face * snapped).sum(axis=-1) > 0.0))
                    for encoded in (nanite_uv(uv), uv.astype("<f2").astype(float)):
                        self.assertTrue(np.all(det(uv) * det(encoded) > 0.0))

    def test_walking_height_radii_and_floor(self):
        for row in self.rows:
            host = receipt.KINDS[row["kind"]]
            if row["kind"] not in graft.BEARINGS:
                continue
            with self.subTest(row=row["id"]):

                def radial(tree):
                    leaf = np.vstack([arrays(*tree, i)["POSITION"] for i in host.crowns])
                    cloud = np.vstack([leaf, arrays(*tree, host.wood)["POSITION"]])
                    cuts = (1.24, 1.6, 2.0, 10.0) if row["kind"] == "palm" else (1.6, 2.0, 10.0)
                    radius = np.linalg.norm(cloud[:, [0, 2]], axis=1)
                    return leaf[:, 1].min(), [radius[cloud[:, 1] <= h].max() for h in cuts]

                old, limits = radial(receipt.read(host.file(self.kits)))
                low, measured = radial(receipt.read(self.out / (row["id"] + ".glb")))
                self.assertTrue(np.all(np.asarray(measured) <= limits), [measured, limits])
                # Palm understory petioles start in the soil, all other leaf
                # sections keep precisely the surveyed clearance beneath them.
                if row["kind"] != "palm":
                    self.assertEqual(old, low)

    def test_repeatable_export_independent_of_order(self):
        for row in reversed(self.rows):
            with self.subTest(row=row["id"]):
                again = graft.export(self.out, row["kind"], row["variant"], self.kits, self.scans)
                self.assertEqual(row, again)

    def test_resigned_pot_change_is_rejected(self):
        mf = self.out / receipt.MANIFEST
        original = mf.read_bytes()
        self.addCleanup(mf.write_bytes, original)
        doc = json.loads(original)
        first = doc["parts"][0]
        f = self.out / (first["id"] + ".glb")
        source = f.read_bytes()
        self.addCleanup(f.write_bytes, source)
        mesh, _ = receipt.read(f)
        k = mesh["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"]
        start = (
            28
            + struct.unpack_from("<I", source, 12)[0]
            + mesh["bufferViews"][mesh["accessors"][k]["bufferView"]]["byteOffset"]
        )
        broken = bytearray(source)
        broken[start] ^= 1
        f.write_bytes(broken)
        first["signature"] = sha256(broken).hexdigest()
        mf.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "Changed vessel"):
            receipt.validate(self.out)


if __name__ == "__main__":
    unittest.main()
