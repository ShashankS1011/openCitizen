"""Exercise the actual fitted geometry, material provenance and opt-in survey.

Runs without Unreal or meshes from the editor. For a read-only check of a
published kit, set FRONTIER_MARGINS_KIT and FRONTIER_MARGINS_PLAN together.
"""

from __future__ import annotations

import collections
import itertools
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure, sections
from Tools.sites.frontier_margins import build, grade, stock, threshold, wear
from Tools.sites.frontier_works.clearance import Passage, read_triangles, transformed
from Tools.unreal import import_frontier_margins as importer


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Source/SpaceGame/Private"


def instances(folder, records, key, solid=False):
    path = folder / (key + ("_c" if solid else "") + ".glb")
    tri = read_triangles(path.read_bytes())
    for row in records["parts"][key]:
        yield transformed(tri, row)


def surfacing(folder, records, key, names):
    """GLTF metres with an independent vertex reader, including material splits."""
    for name, face, xyz, uv in sections(folder / (key + ".glb")):
        if name not in names:
            continue
        raw = (xyz * [1.0, 1.0, -1.0])[:, [0, 2, 1]]
        for pose in records["parts"][key]:
            yield transformed(raw[face], pose), uv[face]


def apertures(site):
    for bar in site["lights"]:
        n = np.array(bar["aim"])
        a = np.array(bar["axis"])
        b = np.cross(n, a)
        back = np.array(bar["point"]) - 0.010 * n
        corners = [
            back + x * bar["width_m"] * a + y * bar["height_m"] * b
            for x, y in itertools.product((-0.5, 0.5), repeat=2)
        ]
        yield bar, np.array(corners), np.array([a, b, n])


def cameras():
    rows = (SOURCE / "SpaceFrontierMarginsSurvey.h").read_text()
    poses = re.findall(r"\{(43[135]), \{([^{}]+)\}, \{([^{}]+)\}, (.+?)f, ([^{}]+)\}", rows)
    for host, eye, aim, fov, totals in poses:
        yield (
            int(host),
            np.fromstring(eye, sep=","),
            np.fromstring(aim, sep=","),
            float(fov),
            np.fromstring(totals, sep=","),
        )


class Margins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.temp = Path(scratch.name)
        if os.getenv("FRONTIER_MARGINS_KIT") or os.getenv("FRONTIER_MARGINS_PLAN"):
            cls.kit = Path(os.environ["FRONTIER_MARGINS_KIT"])
            cls.plan = Path(os.environ["FRONTIER_MARGINS_PLAN"])
        else:
            cls.kit = cls.temp / "frontier_margins"
            cls.plan = cls.temp / "frontier_margins_v1.json"
            build.build(cls.kit, cls.plan)
        cls.sites = json.loads(cls.plan.read_bytes())["sites"]
        cls.parts = importer.validate(cls.kit)

    def test_published_collision_routes_and_limits(self):
        sig, placed = build.check(self.kit, self.plan)
        self.assertIn(sig, (SOURCE / "SpaceFrontierMargins.cpp").read_text())
        self.assertEqual(set(placed), {stock.HALE, stock.TIDE, stock.PALE})
        totals = collections.Counter()
        for data in placed.values():
            totals.update(data)
        self.assertEqual([totals[k] for k in ("volumes", "paths", "people", "pads")], [439, 50, 191, 4])
        self.assertEqual([totals[k] for k in ("modules", "visual", "solid", "lamps")], [12, 16, 14, 24])
        self.assertLess(totals["visual_tris"], 160_000)
        self.assertLess(totals["solid_tris"], 14_000)
        self.assertTrue(all(not s["moving"] and not s["glass"] for s in self.parts))

    def test_plate_grade_and_walk_surface_agree(self):
        for dust, key, ceiling in ((False, "fm01_tailings", 34.0), (True, "fm01_fines", 30.0)):
            records = self.sites[stock.PALE if dust else stock.HALE]
            v, f = grade.grade(dust)
            # Reconstruct the exported contact surface, then its four-to-one visual split.
            for solid in (True, False):
                tri = next(instances(self.kit, records, key, solid))
                np.testing.assert_allclose(tri, v[f[:, ::-1]], rtol=0, atol=0.00001)
                n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                # The single legacy-site reflection reverses the transformed winding.
                up = -n[:, 2] / np.linalg.norm(n, axis=1)
                self.assertGreater(up.min(), np.cos(np.radians(ceiling if solid else ceiling + 4)))
                edges = np.sort(f[:, [[0, 1], [1, 2], [2, 0]]], axis=2).reshape(-1, 2)
                edge, incidence = np.unique(edges, return_counts=True, axis=0)
                self.assertLessEqual(incidence.max(), 2)
                self.assertLess(v[edge[incidence == 1], 2].max(), -0.003)
                if solid:
                    points, f = grade.fine_mesh(v, f, dust)
                    self.assertLess(np.max(np.abs(points[len(v) :, 2] - v[edge, 2].mean(1))), 0.01901)
                    v = points

    def test_scans_retain_physical_scale_and_lane_alignment(self):
        for name, site, key in (
            ("IceTailings", stock.HALE, "fm01_tailings"),
            ("SinterFines", stock.PALE, "fm01_fines"),
        ):
            q, t = next(surfacing(self.kit, self.sites[site], key, {"MI_PBR_FM_" + name}))
            # Integer UV island shifts do not alter a physical 2 m repeat.
            np.testing.assert_allclose(
                np.diff(q[:, :, :2], axis=1) * [0.5, -0.5], np.diff(t, axis=1), atol=0.00001
            )
        q, t = next(surfacing(self.kit, self.sites[stock.HALE], "fm01_wheelhouse", {"MI_PBR_FM_CompactedIce"}))
        x, y, z = q.reshape(-1, 3).T
        relief = z - wear.asphalt(x, y)
        self.assertLess(relief.max(), 0.0271)
        self.assertGreater((relief > 0.001).mean(), 0.5)
        # 4 x 16 m scan. At the active gate both tyre centres in the original
        # photograph land on a distinct raised trace outside the swept middle.
        apron = (y > 41) & (y < 45) & (x > 130) & (x < 134) & (relief > 0.001)
        for side, centre in ((1, 0.16), (-1, 0.63)):
            stripe = apron & (abs(x - 131.95 - 0.94 * side) < 0.22)
            self.assertGreater(stripe.sum(), 100)
            self.assertAlmostEqual(float(np.median(t.reshape(-1, 2)[stripe, 0] % 1)), centre, delta=0.03)
        self.assertLess(
            (apron & (abs(x - 131.95) < 0.18)).sum(), (apron & (abs(x - 131.01) < 0.18)).sum() * 0.55
        )

    def test_half_and_nanite_uv_channels(self):
        totals = collections.Counter()
        for rec in self.parts:
            for m in measure(self.kit / (rec["id"] + ".glb")).values():
                totals.update(m)
        self.assertEqual(totals["triangles"], sum(s["triangles"] for s in self.parts))
        for key in (
            "missing_uv",
            "flat_uv",
            "flat_xyz",
            "nanite_flat",
            "nanite_reversed",
            "half_flat",
            "half_reversed",
        ):
            self.assertEqual(totals[key], 0, key)
        for key in ("nanite_distorted", "half_distorted"):
            self.assertLess(totals[key] / totals["triangles"], 0.00001, key)

    def sweep(self, name, volume):
        data = self.sites[name]
        low, high = volume.bounds()
        for key in data["parts"]:
            for solid in (False, True) if key in data["solid"] else (False,):
                for q in instances(self.kit, data, key, solid):
                    if (q.min((0, 1)) < high).all() and (q.max((0, 1)) > low).all():
                        self.assertFalse(volume.hits(q), f"{volume.name} blocked by {key} solid={solid}")

    def test_transfers_and_pressure_cassette(self):
        self.sweep(stock.HALE, Passage("bridge", (91.95, 0, 0.06), (96.4, 0, 0.06), 2.10, 2.4, 0.044))
        self.sweep(stock.HALE, Passage("gate", (132, 39, 0.06), (132, 50, 0.06), 2.0, 2.4, 0.03))
        self.sweep(stock.HALE, Passage("return", (144, -17.5, 0.06), (156, -17.5, 0.06), 2.0, 2.4, 0.03))
        self.sweep(stock.PALE, Passage("lock", (-22, 40.6, 0.06), (-22, 47.4, 0.06), 1.25, 2.30, 0.025))

    def test_registration_to_the_four_lens_corners(self):
        for site in self.sites.values():
            fits = {}
            for bar, corners, basis in apertures(site):
                key = bar["module"]
                if key not in fits:
                    surfaces = surfacing(self.kit, site, key, {"MI_PBR_FM_Lens", "MI_PBR_FM_Guide"})
                    fits[key] = np.vstack([q.reshape(-1, 3) for q, uv in surfaces])
                np.testing.assert_allclose(basis @ basis.T, np.eye(3), atol=1.0e-6)
                self.assertTrue(1 <= bar["reach_m"] < 9)
                self.assertTrue(0 < bar["lumens"] <= 110000.0)
                distances = np.linalg.norm(fits[key][:, None, :] - corners, axis=2)
                self.assertLess(distances.min(axis=0).max(), 0.00001, key)

    def test_existing_lintels_with_solid_enamel_letters(self):
        site = self.sites[stock.PALE]
        self.assertEqual({x[0] for x in threshold.PORTALS}, {"SURFACE", "HALL", "AIRLOCK", "PAD 02"})
        faces = surfacing(self.kit, site, "fm01_visor", {"MI_PBR_FM_Lens"})
        points = np.vstack([q.reshape(-1, 3) for q, uv in faces]) - [-22.0, 47.0, 0.0]
        for title, pivot, angle, width in threshold.PORTALS:
            c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
            x, z, depth = ((points - pivot) @ np.array([[c, 0, -s], [s, 0, c], [0, 1, 0]])).T
            # Omit the two pilot lights, include both faces of each real contour.
            letters = (abs(x) < width / 2 - 0.20) & (abs(z) < 0.14) & (depth > 0.034) & (depth < 0.047)
            self.assertAlmostEqual(
                np.ptp(x[letters]),
                {"SURFACE": 1.411, "HALL": 0.920, "AIRLOCK": 1.523, "PAD 02": 1.283}[title],
                delta=0.001,
            )
            self.assertGreater(np.ptp(z[letters]), 0.19, title)
            self.assertAlmostEqual(float(depth[letters].max()), 0.045, delta=0.00001)
            self.assertAlmostEqual(float(depth[letters].min()), 0.036, delta=0.00001)

    def test_reject_receipt_drift_and_material_loss(self):
        output = self.temp / "test_changed.json"
        shifted = json.loads(self.plan.read_bytes())
        shifted["sites"][stock.PALE]["lights"][0]["point"][2] += 0.02
        output.write_bytes(build.encoded(shifted))
        with self.assertRaisesRegex(ValueError, "Wrong placements"):
            build.check(self.kit, output)
        with self.assertRaisesRegex(ValueError, "separate directory"):
            build.build(self.temp / "frontier_works", output)
        present = {Path(p).name for p in importer.originals(self.parts)}
        self.assertEqual(importer.validate(self.kit, present), self.parts)
        with self.assertRaisesRegex(ValueError, "Original materials absent"):
            importer.validate(self.kit, present - {"MI_MS_SnowRoadUexmcaer"})

    def test_fixed_lenses_and_receipts(self):
        poses = list(cameras())
        self.assertEqual([p[0] for p in poses], [431, 431, 435, 433])
        for i, (host, eye, aim, fov, inventory) in enumerate(poses, 484):
            site = {431: stock.HALE, 433: stock.TIDE, 435: stock.PALE}[host]
            data = self.sites[site]
            parts = data["parts"]
            lights = data["lights"]
            local = {m for group in data["materials"].values() for m in group if m.startswith("MI_PBR_FM_")}
            actual = [
                len(parts),
                sum(map(len, parts.values())),
                sum(len(parts[k]) for k in data["solid"]),
                len(lights),
                len(local),
                sum(x["lumens"] for x in lights),
                sum(x["width_m"] * x["height_m"] for x in lights),
            ]
            np.testing.assert_allclose(inventory, actual, rtol=0, atol=0.00001)
            self.assertTrue(70 <= fov <= 94)
            far = eye + 2.5 * (aim - eye) / np.linalg.norm(aim - eye)
            self.sweep(site, Passage(str(i), eye, far, 0.065, 0.09, -0.09))
        qa = (SOURCE / "SpaceAutoQA.cpp").read_text()
        for i in range(484, 488):
            self.assertEqual(qa.count(f'{{{i}, TEXT("frontier_margins"),'), 1)
        self.assertIn("SpaceFrontierMarginsSurvey::Frame", qa)
        self.assertIn("SpaceFrontierMarginsSurvey::Verify", qa)
        self.assertIn("margin_ok=1", qa)
        runner = (ROOT / "Tools/qa/auto_qa_runner.py").read_text()
        self.assertIn("sheet_104_frontier_margins.jpg", runner)
        self.assertIn("margin_ok=1", runner)

    def test_editor_only_creates_verified_children_and_reruns_idempotently(self):
        ue = EditorDouble(self.parts)
        before = set(ue.storage)
        importer.prepare(ue, self.parts)
        expected = {importer.MI_ROOT + "/" + x for x in importer.CHILDREN}
        self.assertEqual(set(ue.storage) - before, expected)
        self.assertEqual(set(ue.saves), expected)
        importer.prepare(ue, self.parts)
        self.assertEqual(len(ue.saves), 5)
        child = ue.storage[importer.MI_ROOT + "/MI_PBR_FM_Guide"]
        child.fields["EmissiveStrength"] = 1.0
        child.owner = ""
        with self.assertRaisesRegex(RuntimeError, "unowned"):
            importer.prepare(ue, self.parts)
        self.assertEqual(len(ue.saves), 5)
        self.assertEqual(child.fields["EmissiveStrength"], 1.0)

    def test_wrong_maps_or_silent_editor_failures_never_pass(self):
        swapped = EditorDouble(self.parts)
        scan = swapped.storage[importer.SCANS["MI_PBR_FM_SinterFines"][0]]
        scan.fields["NormalMap"] = scan.fields["BaseColorMap"]
        with self.assertRaisesRegex(RuntimeError, "scan maps"):
            importer.prepare(swapped, self.parts)
        self.assertFalse(swapped.saves)
        bad = EditorDouble(self.parts)
        bad.set_material_instance_vector_parameter_value = lambda *a: False
        with self.assertRaisesRegex(RuntimeError, "verification failed"):
            importer.prepare(bad, self.parts)
        self.assertFalse(bad.saves)


class EditorDouble:
    """Model inherited parameter values and UE's inconclusive setter return values."""

    class MaterialInstanceConstant:
        def __init__(self, path):
            self.path = path
            self.fields = {}
            self.owner = ""

        def get_path_name(self):
            return self.path + "." + Path(self.path).name

        def get_editor_property(self, key):
            return self.fields.get(key)

    MaterialInstanceConstantFactoryNew = object

    def __init__(self, parts):
        self.EditorAssetLibrary = self.MaterialEditingLibrary = self.AssetToolsHelpers = self
        self.storage = {p: self.MaterialInstanceConstant(p) for p in importer.originals(parts)}
        self.saves = []
        for key, (parent_path, _) in importer.CHILDREN.items():
            fields = self.storage[parent_path].fields
            if key in importer.SCANS:
                fields.update(
                    parent=self.MaterialInstanceConstant("/Game/Materials/Megascans/M_MS_Base"),
                    Tint=self.LinearColor(1.0, 1.0, 1.0, 1.0),
                    UVScale=0.5,
                    RoughnessScale=0.78,
                    MetallicScale=0.22,
                )
                fields.update(
                    {
                        k: self.MaterialInstanceConstant(p)
                        for k, p in importer.expected_maps(parent_path).items()
                    }
                )
            else:
                fields.update(
                    parent=self.MaterialInstanceConstant("/Game/Materials/PBR/M_SpaceGame_Emissive"),
                    EmissiveColor=self.LinearColor(0.75, 0.7, 0.6, 1.0),
                    EmissiveStrength=35.0,
                )

    def get_asset_tools(self):
        return self

    def does_asset_exist(self, path):
        return path in self.storage

    def load_asset(self, path):
        return self.storage[path]

    def create_asset(self, name, root, kind, factory):
        key = root + "/" + name
        if key in self.storage:
            raise ValueError("overwriting an existing asset")
        self.storage[key] = kind(key)
        return self.storage[key]

    def get_metadata_tag(self, obj, key):
        return obj.owner

    def set_metadata_tag(self, obj, key, tag):
        obj.owner = tag

    def save_loaded_asset(self, obj, **kw):
        self.saves.append(obj.path)
        return True

    def set_material_instance_parent(self, child, parent):
        child.fields["parent"] = parent

    def set_material_instance_scalar_parameter_value(self, mi, key, value):
        mi.fields[key] = value
        return False

    set_material_instance_vector_parameter_value = set_material_instance_scalar_parameter_value

    def get_material_instance_scalar_parameter_value(self, mi, key):
        return mi.fields[key] if key in mi.fields else mi.fields["parent"].fields[key]

    get_material_instance_texture_parameter_value = get_material_instance_scalar_parameter_value
    get_material_instance_vector_parameter_value = get_material_instance_scalar_parameter_value

    def LinearColor(self, r, g, b, a):
        return SimpleNamespace(r=r, g=g, b=b, a=a)

    def update_material_instance(self, obj):
        pass

    def log(self, s):
        pass


if __name__ == "__main__":
    unittest.main()
