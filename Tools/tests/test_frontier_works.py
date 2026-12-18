"""A from-source geometry, clearance and importer rehearsal. No editor required."""

from __future__ import annotations

from hashlib import sha1
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.sites.frontier_works import build, clearance, pale, pelagos, plan, stock
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_frontier_works as importer


def channels(glb):
    """Read these GLBs in interchange space, separately from the survey reader."""
    size = struct.unpack_from("<I", glb, 12)[0]
    data = json.loads(glb[20 : 20 + size])

    def load(index):
        a = data["accessors"][index]
        v = data["bufferViews"][a["bufferView"]]
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        offset = 28 + size + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        columns = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        step = np.dtype(dtype).itemsize
        return np.ndarray(
            (a["count"], columns),
            dtype=dtype,
            buffer=glb,
            offset=offset,
            strides=(v.get("byteStride", columns * step), step),
        )

    for primitive in data["meshes"][0]["primitives"]:
        indices = load(primitive["indices"]).reshape(-1, 3)
        attrs = primitive["attributes"]
        yield tuple(load(attrs[key])[indices] for key in ("POSITION", "NORMAL", "TEXCOORD_0"))


class FrontierWorks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        cls.kit = cls.base / "kit"
        cls.side = cls.base / "frontier_works_v1.json"
        cls.source = plan.SOURCES
        cls.parts, cls.ready = plan.generate(cls.kit, cls.side, cls.source)
        cls.records = cls.ready["sites"]

    def test_approved_sites_and_exchanges_only(self):
        expectations = {
            "world_frosthold": ({"hab_canopy", "planter"}, 11, 25, 126, 80),
            "world_tidewatch": ({"hab_canopy", "plaza_canopy", "planter"}, 15, 24, 97, 65),
            "tycho": (set(), 0, 19, 60, 37),
        }
        self.assertEqual(set(self.records), set(expectations))
        for key, site in self.records.items():
            source = (self.source / (key + ".json")).read_bytes()
            self.assertEqual(sha1(source).hexdigest(), site["sha1"])
            self.assertEqual(site["sha1"], plan.PARENTS[key])
            parts = site["parts"]
            self.assertEqual(
                (
                    set(site["remove"]),
                    site["removed_count"],
                    len(parts),
                    sum(map(len, parts.values())),
                    sum(len(parts[k]) for k in site["solid"]),
                ),
                expectations[key],
            )
            for rows in parts.values():
                self.assertEqual(len(rows), len({tuple(r) for r in rows}))
                self.assertTrue(np.isfinite(rows).all())

    def test_reject_layout_drift_before_output(self):
        original = self.source / "world_frosthold.json"
        migrated = self.base / "changed"
        migrated.mkdir()
        (migrated / original.name).write_bytes(original.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "has changed"):
            plan.generate(migrated / "kit", migrated / "sidecar.json", migrated)
        self.assertFalse((migrated / "kit").exists())
        with self.assertRaisesRegex(ValueError, "Unknown frontier"):
            plan.Yard("unapproved", migrated)
        with self.assertRaisesRegex(ValueError, "Unsafe substitution"):
            plan.Yard("world_tidewatch", self.source).exchange("hab_wall_door")

    def test_each_continuous_walk_aperture_and_approach(self):
        inventory = {f.stem for f in (self.source.parent / "Materials/PBR/Instances").glob("MI_*.uasset")}
        checked = build.validate(self.kit, self.side, self.source, inventory or None)
        self.assertEqual(
            [(q["volumes"], q["paths"], q["people"], q["pads"]) for q in checked.values()],
            [(134, 20, 71, 1), (175, 26, 94, 1), (130, 4, 26, 2)],
        )
        self.assertEqual(sum(q["solid"] for q in checked.values()), 182)
        self.assertLess(sum(q["solid_tris"] for q in checked.values()), 7200)
        self.assertLess(sum(q["visual_tris"] for q in checked.values()), 1_010_000)

    def test_no_hidden_paper_or_reversed_faces(self):
        seen = 0
        for path in sorted(self.kit.glob("*.glb")):
            with self.subTest(mesh=path.name):
                for xyz, n, uv in channels(path.read_bytes()):
                    face = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
                    self.assertGreater(np.min(np.sum(face * n.mean(1), axis=-1)), 0.0)
                    self.assertTrue(np.isfinite(uv).all())
                    np.testing.assert_allclose(np.linalg.norm(n, axis=-1), 1.0, atol=1e-5)
                    u, v = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
                    self.assertGreater(np.min(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])), 1.0e-10)
                    if not path.stem.endswith("_c"):
                        seen += len(xyz)
        self.assertEqual(seen, sum(p["triangles"] for p in self.parts))

    def test_packing_slots_and_determinism(self):
        self.assertEqual(len(importer.SOLID), 48)
        self.assertEqual(len(importer.DECORATIVE), 20)
        self.assertEqual(importer.validate(self.kit), self.parts)
        self.assertEqual({p["id"] for p in self.parts}, importer.SOLID | importer.DECORATIVE)
        mats = {m for p in self.parts for m in p["materials"]}
        self.assertEqual(len(mats), 19)
        self.assertLessEqual(
            {
                "MI_PBR_IndustrialAmber",
                "MI_PBR_AccentTeal",
                "MI_PBR_SCHull_PolarisBlue",
                "MI_Emissive_Amber",
                "MI_Emissive_BioTeal",
            },
            mats,
        )
        with self.assertRaisesRegex(ValueError, "Material not present"):
            importer.validate(self.kit, mats - {"MI_Emissive_Amber"})
        before = dict(stock.MATERIALS)
        before_metal = set(stock.METAL)
        replay = stock.bake("fw01_lily", self.base / "sample", pelagos.garden, False)
        self.assertIn(replay, self.parts)
        self.assertEqual(stock.MATERIALS, before)
        self.assertEqual(stock.METAL, before_metal)

    def test_reject_tampered_collision_and_placement(self):
        path = self.kit / "fw01_helm_c.glb"
        saved = path.read_bytes()
        try:
            path.write_bytes(saved[:-1] + bytes((saved[-1] ^ 1,)))
            with self.assertRaisesRegex(ValueError, "signature mismatch"):
                importer.validate(self.kit)
        finally:
            path.write_bytes(saved)
        changed = json.loads(self.side.read_bytes())
        changed["sites"]["tycho"]["parts"]["fw01_dish"][0][0] += 4.0
        target = self.base / "altered.json"
        target.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "Outdated"):
            build.validate(self.kit, target, self.source)

    def test_inclined_sweep_and_legacy_placement(self):
        # All vertices are outside the foot prism. A tip or sample-only
        # broad phase would miss the narrow diagonal obstruction.
        passage = clearance.Passage("ramp", (0.0, 0.0, 0.0), (6.0, 8.0, 8.0), 0.42)
        tri = np.array([[[0.6, 5.8, 4.8], [5.4, 2.2, 4.8], [6.0, 2.5, 5.6]]])
        self.assertTrue(passage.hits(tri))
        self.assertFalse(passage.hits(tri - [0.0, 0.0, 2.0]))
        self.assertFalse(passage.hits(tri + [0.0, 0.0, 3.0]))
        raw = tri @ stock.LEGACY
        np.testing.assert_allclose(clearance.transformed(raw, (0.0, 0.0, 0.0, 0.0)), tri, atol=1.0e-6)
        expected = tri[:, :, [1, 0, 2]] * [-1.0, 1.0, 1.0] + [2.0, -1.0, 0.34]
        np.testing.assert_allclose(clearance.transformed(raw, (2.0, -1.0, 0.34, 90.0)), expected)

    def test_gravity_fall_and_aperture_focus(self):
        for high in (False, True):
            cloth = pelagos._canvas(
                np.linspace(-1.0, 1.0, 161)[None, :], np.linspace(0.0, 1.0, 113)[:, None], high
            )
            self.assertGreater(np.min(np.diff(cloth[:, :, 2], axis=0)), 0.012)
            normal = np.cross(np.gradient(cloth, axis=1), np.gradient(cloth, axis=0))
            self.assertGreater(normal[:, :, 2].min(), 0.004)
            self.assertGreater(cloth[:, :, 2].min(), 6.5)
        r = np.linspace(0.01, pale.RIM, 71)
        z = pale._height(r) - pale.WEB
        distance = np.hypot(r, pale.FOCUS - z)
        np.testing.assert_allclose(distance - z, pale.FOCUS, atol=1e-9)

    def test_six_lenses_start_clear(self):
        probe = plan.ROOT / "Source/SpaceGame/Private/SpaceFrontierSurvey.h"
        if not probe.is_file():
            self.skipTest("The independent QA camera patch is not installed")
        lenses = re.findall(r"\{\{([^}]+)\}, \{([^}]+)\}, (\d+)\.f\}", probe.read_text())
        self.assertEqual(len(lenses), 6)
        for i, (eye, look, fov) in enumerate(lenses):
            site = self.records[plan.NAMES[i // 2]]
            a = np.fromstring(eye, sep=",")
            b = np.fromstring(look, sep=",")
            if i % 2:
                a[2] += 1.66
            self.assertTrue(60 <= int(fov) <= 87)
            line = clearance.Passage(str(430 + i), a, a + stock.unit(b - a) * 2.5, 0.075, 0.095, -0.095)
            low, high = line.bounds()
            for key, rows in site["parts"].items():
                for suffix in ("", "_c") if key in site["solid"] else ("",):
                    raw = read_triangles((self.kit / (key + suffix + ".glb")).read_bytes())
                    for row in rows:
                        tri = clearance.transformed(raw, row)
                        if np.all(tri.min((0, 1)) < high) and np.all(tri.max((0, 1)) > low):
                            self.assertFalse(line.hits(tri), f"{line.name} blocked by {key}{suffix}")


if __name__ == "__main__":
    unittest.main()
