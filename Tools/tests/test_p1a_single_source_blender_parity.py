#!/usr/bin/env python3
"""Unit tests for Phase P1A Single-Source Blender-to-UE 5.8 Parity Pipeline.

Verifies (100% pure-Python on Mac — ZERO local Blender execution):
  1. Python syntax (`py_compile`) across all Phase P1A Blender scripts & loader.
  2. `Tools/blender/shared_material_spec_loader.py`:
     - Exact 1:1 parity with `Content/Data/material_spec.json`, `Content/Data/World/weathering_profiles.json`,
       and `Tools/unreal/tiered_materials.py` (linear RGB tints, albedo calibration, roughness bounds,
       metallic overrides, calm normal strengths, wet-puddle roughness 0.016, 72 Culture x Climate x Wealth MIs).
     - 100% of PBR recipes resolve to real on-disk Poly Haven 2K or `ship_hull_composite` texture sets.
     - Byte-for-byte parity between Blender and UE procedural woven rug PNG generators.
     - Complete floor/detail/room-palette/street-part/GLB-slot mapping coverage into `material_spec.json`.
  3. `Tools/blender/render_street_vibe_and_jakku_showcase.py --parity-mode`:
     - Strict ZERO Blender-only ground planes (`MeridianWetAsphaltGround` / `KharisDesertSandGround`).
     - Strict ZERO Blender-only 3D weathering debris scatter.
     - Strict `shared_material_spec_loader.py` (`Content/Data/material_spec.json`) material routing.
  4. `Tools/blender/render_interior_24_showcase.py --parity-mode`:
     - Consumes `envelope{}` (`slab_thickness_m >= 0.20`, `exterior_window_bays[]`, `street_door_anchors[]`,
       zero windows on `party_wall_sides`).
     - Loads surrounding real city block (`meridian_v2.json` / `mos_karran_v2.json`) transformed into
       building-local coordinates so aligned windows genuinely look out onto real streets.
     - Strict ZERO Blender-only 3D debris scatter & 100% `material_spec.json` shader routing.
  5. `Tools/blender/bake_p1_hero_parity_assets.py`:
     - Reuses `Tools/blender/export_interior_luminaires.py` (`arch_hanging_lantern_kharis`,
       `arch_pendant_dome_industrial`) without duplicating luminaire geometry.
     - Full catalog coverage (29 `arch_interior_furniture` + 2 luminaires + ~52 eye-level signage,
       lanterns, stalls, patterns, tiles & rugs) with 0 missing source GLBs.
     - Exact glTF 2.0 ORM channel packing (`R=AO, G=Roughness, B=Metallic`) & binary GLB ORM validator.
"""

from __future__ import annotations

import json
import py_compile
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
for _p in (str(BLENDER_DIR), str(UNREAL_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bake_p1_hero_parity_assets as baker  # noqa: E402
import render_interior_24_showcase as int_sc  # noqa: E402
import render_street_vibe_and_jakku_showcase as street_sc  # noqa: E402
import shared_material_spec_loader as smsl  # noqa: E402
import tiered_materials as tm  # noqa: E402


def _write_synthetic_glb(path: Path, gltf_doc: dict[str, Any]) -> None:
    jbytes = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    bdata = b"\x00\x00\x00\x00"
    total = 12 + 8 + len(jbytes) + 8 + len(bdata)
    raw = (
        struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A)
        + jbytes
        + struct.pack("<II", len(bdata), 0x004E4942)
        + bdata
    )
    path.write_bytes(raw)


class TestP1ASyntaxAndFiles(unittest.TestCase):
    def test_01_all_owned_and_referenced_scripts_compile_cleanly(self) -> None:
        targets = (
            BLENDER_DIR / "shared_material_spec_loader.py",
            BLENDER_DIR / "render_street_vibe_and_jakku_showcase.py",
            BLENDER_DIR / "render_interior_24_showcase.py",
            BLENDER_DIR / "bake_p1_hero_parity_assets.py",
            BLENDER_DIR / "export_interior_luminaires.py",
            REPO_ROOT / "Tools" / "tests" / "test_p1a_single_source_blender_parity.py",
        )
        for fp in targets:
            self.assertTrue(fp.is_file(), f"Missing expected file: {fp}")
            py_compile.compile(str(fp), doraise=True)


class TestSharedMaterialSpecLoaderParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = smsl.load_material_spec(force_reload=True)
        cls.weather = smsl.load_weathering_profiles(force_reload=True)
        cls.catalog = smsl.build_material_catalog(force_reload=True)

    def test_02_exact_1to1_parity_with_tiered_materials_and_material_spec(self) -> None:
        sc = smsl.get_shader_calibration(self.spec)
        self.assertAlmostEqual(float(sc["puddle_mirror_roughness"]), 0.016, places=6)
        self.assertAlmostEqual(float(sc["normal_scale_triplanar"]), 0.65, places=6)
        self.assertAlmostEqual(float(sc["puddle_halo_albedo_darken"]), 0.58, places=6)
        self.assertAlmostEqual(float(sc["puddle_normal_flatten"]), 0.98, places=6)

        # Every base PBR entry matches tiered_materials.BASE_PBR_SPECS 1:1
        for mid, ue_spec in tm.BASE_PBR_SPECS.items():
            rec = smsl.get_material_recipe(mid, catalog=self.catalog)
            self.assertEqual(rec.tint, ue_spec["tint"], f"Tint mismatch for {mid}")
            self.assertAlmostEqual(rec.albedo_cal, float(ue_spec["albedo_cal"]), places=6)
            self.assertAlmostEqual(rec.rmin, float(ue_spec["rmin"]), places=6)
            self.assertAlmostEqual(rec.rmax, float(ue_spec["rmax"]), places=6)
            self.assertAlmostEqual(rec.rbias, float(ue_spec["rbias"]), places=6)
            self.assertAlmostEqual(rec.metallic, float(ue_spec["metallic"]), places=6)
            self.assertAlmostEqual(rec.normal_str, float(ue_spec["normal_str"]), places=6)
            self.assertAlmostEqual(rec.effective_normal_str, round(float(ue_spec["normal_str"]) * 0.65, 4), places=4)
            self.assertTrue(rec.texture_paths, f"Missing resolved Poly Haven textures for {mid}")

        # Forged gunmetal matches tiered_materials.FORGED_GUNMETAL_SPEC 1:1
        fg = smsl.get_material_recipe("MI_PBR_ForgedGunmetal", catalog=self.catalog)
        self.assertEqual(fg.tint, tm.FORGED_GUNMETAL_SPEC["tint"])
        self.assertAlmostEqual(fg.metallic, float(tm.FORGED_GUNMETAL_SPEC["metallic_override"]), places=6)
        self.assertAlmostEqual(fg.rmin, float(tm.FORGED_GUNMETAL_SPEC["rough_min"]), places=6)
        self.assertAlmostEqual(fg.rmax, float(tm.FORGED_GUNMETAL_SPEC["rough_max"]), places=6)
        self.assertTrue(fg.is_normal_dx, "aerospace_panel / forged_gunmetal must flip DX normal G in Cycles")

        # All specialized, SC ship interior, and semantic interior MIs match 1:1
        for ue_rec in (*tm.SPECIALIZED_PBR_RECIPES, *tm.SC_SHIP_INTERIOR_RECIPES, *tm.SEMANTIC_INTERIOR_RECIPES):
            rec = smsl.get_material_recipe(ue_rec["name"], catalog=self.catalog)
            self.assertEqual(rec.tint, ue_rec["tint"], f"Tint mismatch for {ue_rec['name']}")
            self.assertAlmostEqual(rec.albedo_cal, float(ue_rec["albedo_cal"]), places=6)
            self.assertAlmostEqual(rec.metallic, float(ue_rec["metallic"]), places=6)
            self.assertAlmostEqual(rec.rmin, float(ue_rec["rmin"]), places=6)
            self.assertAlmostEqual(rec.rmax, float(ue_rec["rmax"]), places=6)
            self.assertTrue(rec.texture_paths, f"Missing resolved textures for {ue_rec['name']}")

        # All 72 Culture x Climate x Wealth MIs exist and match dry-biome lock
        ccw_count = 0
        for cult in tm.CULTURE_BASE_RECIPES:
            for clim in tm.CLIMATE_PRESETS:
                for wlth in tm.WEALTH_PRESETS:
                    mi = f"MI_{cult}_{clim}_{wlth}"
                    rec = smsl.get_material_recipe(mi, catalog=self.catalog)
                    ccw_count += 1
                    if clim in ("Arid", "Volcanic"):
                        self.assertEqual(rec.default_weathering["WetPuddleSheen"], 0.0)
        self.assertEqual(ccw_count, 72)

        # All emissive & glass instances match 1:1
        for ename, rgba, strength, rough, metal, bscale in tm.EMISSIVE_PRESETS:
            rec = smsl.get_material_recipe(ename, catalog=self.catalog)
            self.assertEqual(rec.kind, "emissive")
            self.assertEqual(rec.emission_color, rgba)
            self.assertAlmostEqual(rec.emission_strength, strength, places=6)
            self.assertAlmostEqual(rec.roughness_target, rough, places=6)
            self.assertAlmostEqual(rec.metallic, metal, places=6)
            self.assertAlmostEqual(rec.base_color_scale, bscale, places=6)

        for gname, tint, rough, op, ior in tm.GLASS_PRESETS:
            rec = smsl.get_material_recipe(gname, catalog=self.catalog)
            self.assertEqual(rec.kind, "glass")
            self.assertEqual(rec.tint, tint)
            self.assertAlmostEqual(rec.roughness_target, rough, places=6)
            self.assertAlmostEqual(rec.opacity, op, places=6)
            self.assertAlmostEqual(rec.ior, ior, places=6)

    def test_03_all_pbr_entries_have_real_on_disk_textures_and_non_metallic_rugs(self) -> None:
        summary = smsl.summarize_spec_parity()
        pbr_total = (
            summary["by_section"]["base_pbr"]
            + summary["by_section"]["forged_gunmetal"]
            + summary["by_section"]["culture_override"]
            + summary["by_section"]["culture_climate_wealth"]
            + summary["by_section"]["specialized_pbr"]
            + summary["by_section"]["sc_ship_interior_pbr"]
            + summary["by_section"]["semantic_interior_pbr"]
        )
        self.assertEqual(summary["pbr_with_resolved_textures"], pbr_total)
        self.assertGreaterEqual(pbr_total, 140)

        for rug_mi in ("MI_PBR_KilimRug", "MI_PBR_EmeraldGoldRug", "MI_PBR_WovenWoolRug", "MI_PBR_OfficeCarpet"):
            rec = smsl.get_material_recipe(rug_mi, catalog=self.catalog)
            self.assertEqual(rec.metallic, 0.0)
            self.assertGreaterEqual(rec.rmin, 0.84)

    def test_04_procedural_rug_png_byte_for_byte_parity_with_ue_tiered_materials(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            bl_kilim = smsl.ensure_procedural_rug_png("kilim_rug", out_dir=td_p / "bl", size=64)
            ue_kilim = tm.generate_kilim_rug_png(td_p / "ue" / "kilim.png", size=64)
            self.assertIsNotNone(bl_kilim)
            self.assertEqual(bl_kilim.read_bytes(), ue_kilim.read_bytes())

            bl_emer = smsl.ensure_procedural_rug_png("emerald_gold_rug", out_dir=td_p / "bl", size=64)
            ue_emer = tm.generate_emerald_gold_rug_png(td_p / "ue" / "emerald.png", size=64)
            self.assertIsNotNone(bl_emer)
            self.assertEqual(bl_emer.read_bytes(), ue_emer.read_bytes())

    def test_05_token_and_palette_mappers_resolve_valid_canonical_specs(self) -> None:
        for tok in smsl.FLOOR_TOKEN_TO_SPEC_MI:
            mi = smsl.resolve_spec_name_for_floor_token(tok)
            self.assertIsNotNone(smsl.get_material_recipe(mi, catalog=self.catalog))

        for tok in smsl.DETAIL_TOKEN_TO_SPEC_MI:
            mi = smsl.resolve_spec_name_for_detail_token(tok)
            self.assertIsNotNone(smsl.get_material_recipe(mi, catalog=self.catalog))

        for theme in ("kharis", "luxury", "underworld", "market"):
            for is_sub in (False, True):
                pmap = smsl.resolve_room_palette_spec_names(theme, "mos_karran_adobe_poor" if theme == "kharis" else "arden_industrial_gritty", is_sub)
                for role, mi in pmap.items():
                    if mi is not None:
                        self.assertIsNotNone(smsl.get_material_recipe(mi, catalog=self.catalog), f"{theme}/{role}->{mi}")

        for pid, pal, mood in (
            ("mku_vertical_neon_blade_sign_3m", "arden_shanty_working", "meridian_dusk"),
            ("cdi_brutalist_concrete_tenement_32m", "arden_shanty_working", "meridian_dusk"),
            ("fs_wall_adobe_4m", "mos_karran_adobe_poor", "desert_golden"),
            ("jv_tarp_pavilion_market_8m", "kharis_arid_adobe_shanty", "desert_golden"),
            ("mkhs_tiered_marble_fountain_6m", "arden_civic_limestone", "meridian_dusk"),
        ):
            mi = smsl.resolve_spec_name_for_street_part(pid, pal, mood)
            self.assertIsNotNone(smsl.get_material_recipe(mi, catalog=self.catalog))

        # UE AlbedoCalibration parity formula check (dielectric vs metal)
        self.assertAlmostEqual(smsl.compute_ue_albedo_cal_scale(0.72, 0.0), 0.72, places=6)
        self.assertAlmostEqual(smsl.compute_ue_albedo_cal_scale(0.74, 0.82), 0.74 + (0.92 - 0.74) * 0.55, places=6)


class TestStreetShowcaseParityMode(unittest.TestCase):
    def test_06_cli_and_dry_run_parity_mode_flags(self) -> None:
        args = street_sc._parse_args(["--parity-mode", "--dry-run", "--only", "meridian"])
        self.assertTrue(args.parity_mode)
        self.assertTrue(args.dry_run)
        self.assertEqual(args.only, "meridian")

        dry = street_sc.run_dry_check(only="all", parity_mode=True)
        self.assertTrue(dry["parity_mode"])
        self.assertTrue(dry["zero_blender_only_ground_planes"])
        self.assertTrue(dry["zero_blender_only_scatter"])
        self.assertEqual(dry["material_source"], "Content/Data/material_spec.json")
        self.assertEqual(dry["shot_count"], 8)
        self.assertIn("spec_summary", dry)
        self.assertAlmostEqual(dry["spec_summary"]["puddle_mirror_roughness"], 0.016, places=6)

        # CLI subprocess execution works cleanly without Blender
        proc = subprocess.run(
            [sys.executable, str(BLENDER_DIR / "render_street_vibe_and_jakku_showcase.py"), "--dry-run", "--parity-mode"],
            capture_output=True,
            text=True,
            check=True,
        )
        parsed = json.loads(proc.stdout)
        self.assertTrue(parsed["parity_mode"])
        self.assertTrue(parsed["zero_blender_only_ground_planes"])

    def test_07_zero_blender_only_ground_planes_and_scatter_in_parity_mode(self) -> None:
        # Build minimal fake bpy stub to execute setup_world_and_ground(..., parity_mode=True) directly!
        plane_calls: list[Any] = []

        class _DummyColorRampElem:
            def __init__(self, pos: float = 0.0) -> None:
                self.position = pos
                self.color = (0.0, 0.0, 0.0, 1.0)

        class _DummyColorRamp:
            def __init__(self) -> None:
                self.elements = [_DummyColorRampElem(0.0), _DummyColorRampElem(1.0)]
                self._list = self.elements

            def new(self, pos: float) -> _DummyColorRampElem:
                e = _DummyColorRampElem(pos)
                self.elements.insert(-1, e)
                return e

        class _DummyElements(list):
            def new(self, pos: float) -> _DummyColorRampElem:
                e = _DummyColorRampElem(pos)
                self.insert(-1, e)
                return e

        class _DummySocket:
            def __init__(self) -> None:
                self.default_value = 0.0

        class _DummyNode:
            def __init__(self, ntype: str) -> None:
                self.type = ntype
                self.inputs = {k: _DummySocket() for k in ("Surface", "Vector", "Fac", "Color", "Strength", "Background")}
                self.outputs = {k: _DummySocket() for k in ("Background", "Generated", "Z", "Color", "Object")}
                self.color_ramp = types.SimpleNamespace(elements=_DummyElements([_DummyColorRampElem(0.0), _DummyColorRampElem(1.0)]))

        class _DummyNodes(list):
            def new(self, ntype: str) -> _DummyNode:
                n = _DummyNode(ntype)
                self.append(n)
                return n

        class _DummyLinks:
            def new(self, a: Any, b: Any) -> None:
                pass

        class _DummyWorld:
            def __init__(self, name: str) -> None:
                self.name = name
                self.use_nodes = True
                self.node_tree = types.SimpleNamespace(nodes=_DummyNodes(), links=_DummyLinks())

        class _DummyColl:
            def __init__(self) -> None:
                self.objects = types.SimpleNamespace(link=lambda o: None)

        fake_scene = types.SimpleNamespace(collection=_DummyColl(), world=None)
        fake_bpy = types.SimpleNamespace(
            context=types.SimpleNamespace(scene=fake_scene),
            data=types.SimpleNamespace(
                worlds=types.SimpleNamespace(new=lambda name: _DummyWorld(name)),
                lights=types.SimpleNamespace(new=lambda name, type="SUN": types.SimpleNamespace(energy=1.0, color=(1, 1, 1), angle=0.1)),
                objects=types.SimpleNamespace(new=lambda name, data: types.SimpleNamespace(name=name, data=data, rotation_euler=(0, 0, 0))),
            ),
            ops=types.SimpleNamespace(
                mesh=types.SimpleNamespace(primitive_plane_add=lambda **kw: plane_calls.append(kw)),
            ),
        )

        orig_bpy = street_sc.bpy
        try:
            street_sc.bpy = fake_bpy
            for mood in ("meridian_dusk", "desert_golden"):
                spawned = street_sc.setup_world_and_ground(mood, 45.0, profile={"WetPuddleSheen": 0.9}, parity_mode=True)
                self.assertFalse(spawned, f"Ground plane must NOT spawn in parity_mode for {mood}")
            self.assertEqual(plane_calls, [], "primitive_plane_add must NEVER be called under --parity-mode!")
        finally:
            street_sc.bpy = orig_bpy

        # Verify source enforces scatter gate & spec-loader wiring
        src = (BLENDER_DIR / "render_street_vibe_and_jakku_showcase.py").read_text(encoding="utf-8")
        self.assertIn("if not parity_mode and weathering_mode != \"clean\":", src)
        self.assertIn("smsl.build_cycles_material_for_street_part", src)
        self.assertIn("smsl.upgrade_scene_materials_from_spec", src)


class TestInterior24ShowcaseParityMode(unittest.TestCase):
    def test_08_cli_and_dry_run_parity_mode_envelope_contract(self) -> None:
        args = int_sc._parse_args(["--parity-mode", "--dry-run"])
        self.assertTrue(args.parity_mode)
        self.assertTrue(args.dry_run)

        dry = int_sc.run_dry_check(parity_mode=True)
        self.assertTrue(dry["parity_mode"])
        self.assertTrue(dry["uses_envelope_contract"])
        self.assertTrue(dry["zero_blender_only_scatter"])
        self.assertEqual(dry["material_source"], "Content/Data/material_spec.json")
        self.assertEqual(dry["room_count"], 24)

        # Every single one of the 24 curated rooms must have a valid envelope + Lumen >= 0.20m slab + companion city JSON!
        for sid, rinfo in dry["rooms"].items():
            es = rinfo["envelope_summary"]
            self.assertTrue(es["has_envelope"], f"{sid} missing envelope")
            self.assertGreaterEqual(es["slab_thickness_m"], 0.20, f"{sid} slab < 0.20m Lumen rule")
            self.assertTrue(es["companion_city_json_exists"], f"{sid} missing companion city JSON")
            # Party walls and open facade sides must be disjoint
            self.assertTrue(
                set(es["open_facade_sides"]).isdisjoint(set(es["party_wall_sides"])),
                f"{sid} overlapping open & party walls: {es}",
            )

    def test_09_exterior_city_context_transform_puts_real_street_outside_windows(self) -> None:
        mer_man = json.loads((REPO_ROOT / "Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json").read_text(encoding="utf-8"))
        mer_city = json.loads((REPO_ROOT / "Content/Places/meridian_v2.json").read_text(encoding="utf-8"))
        shell = mer_man["full_shells"][0]

        env = int_sc.parse_shell_envelope_for_floor(shell, 0)
        self.assertTrue(env["has_envelope"])
        self.assertEqual(env["schema"], "spacegame_building_envelope_v1")
        for pside in env["party_wall_sides"]:
            self.assertEqual(env["window_bays_by_side"][pside], [], f"Party wall {pside} must have 0 windows!")

        ext_insts = int_sc.collect_exterior_city_context_instances(shell, mer_city, bubble_radius_m=48.0)
        self.assertGreater(len(ext_insts), 10, "Expected real neighboring Meridian city instances outside building windows!")
        # Own monolithic parent shell near origin must be excluded so windows stay open!
        parent_pid = shell["parent_part_id"]
        self.assertFalse(
            any(
                r["part_id"] == parent_pid and (r["local_pos"][0] ** 2 + r["local_pos"][1] ** 2) < 9.0
                for r in ext_insts
            ),
            "Building's own opaque parent shell must not plug its interior window apertures!",
        )

        # Verify source wires real luminaire GLBs & suppresses interior scatter in parity mode
        src = (BLENDER_DIR / "render_interior_24_showcase.py").read_text(encoding="utf-8")
        self.assertIn("arch_hanging_lantern_kharis.glb", src)
        self.assertIn("arch_pendant_dome_industrial.glb", src)
        self.assertIn("load_exterior_city_context_for_shell", src)
        self.assertIn("smsl.build_room_palette_mats_from_spec", src)
        self.assertIn("smsl.upgrade_scene_materials_from_spec", src)


class TestP1HeroOrmBakerCatalogAndContract(unittest.TestCase):
    def test_10_catalog_coverage_luminaire_reuse_and_zero_missing_sources(self) -> None:
        dry = baker.run_dry_check()
        self.assertEqual(dry["schema"], "spacegame_p1_hero_orm_bake_v1")
        self.assertTrue(dry["luminaire_exporter_exists"])
        self.assertEqual(dry["missing_non_luminaire_sources"], [])
        self.assertEqual(dry["by_category"]["interior_luminaire"], 2)
        # The 29 pieces of furniture, and the two sliding doors of export_tier3_interior_doors.py that lie in the same folder since.
        furniture = {a["part_id"] for a in dry["assets"] if a.get("category") == "arch_interior_furniture"}
        doors = {"arch_door_kharis_cantina_sliding", "arch_door_meridian_scifi_sliding"}
        self.assertLessEqual(doors, furniture)
        self.assertEqual(len(furniture - doors), 29)
        self.assertEqual(dry["by_category"]["arch_interior_furniture"], len(furniture))

        eye_level_total = sum(
            v for k, v in dry["by_category"].items()
            if k not in ("interior_luminaire", "arch_interior_furniture")
        )
        self.assertGreaterEqual(eye_level_total, 48, f"Expected ~50 eye-level assets, got {eye_level_total}")
        self.assertGreaterEqual(dry["total_assets"], 80)

        # Confirm luminaires are tagged as reused from export_interior_luminaires.py
        by_id = {a["part_id"]: a for a in dry["assets"]}
        for lid in ("arch_hanging_lantern_kharis", "arch_pendant_dome_industrial"):
            self.assertIn(lid, by_id)
            self.assertEqual(by_id[lid]["source_kind"], "luminaire_reused")

        # Confirm CLI --dry-run succeeds cleanly
        proc = subprocess.run(
            [sys.executable, str(BLENDER_DIR / "bake_p1_hero_parity_assets.py"), "--dry-run"],
            capture_output=True,
            text=True,
            check=True,
        )
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["total_assets"], dry["total_assets"])

    def test_11_orm_channel_packing_and_gltf2_validator(self) -> None:
        # 2 pixels of AO, Roughness, Metallic
        ao = [0.85, 0.85, 0.85, 1.0, 0.40, 0.40, 0.40, 1.0]
        rgh = [0.32, 0.32, 0.32, 1.0, 0.91, 0.91, 0.91, 1.0]
        met = [0.90, 0.90, 0.90, 1.0, 0.00, 0.00, 0.00, 1.0]
        orm = baker.pack_orm_rgba_buffers(ao, rgh, met)
        self.assertAlmostEqual(orm[0], 0.85, places=5)  # R = AO
        self.assertAlmostEqual(orm[1], 0.32, places=5)  # G = Roughness
        self.assertAlmostEqual(orm[2], 0.90, places=5)  # B = Metallic
        self.assertAlmostEqual(orm[3], 1.00, places=5)  # A = 1.0
        self.assertAlmostEqual(orm[4], 0.40, places=5)
        self.assertAlmostEqual(orm[5], 0.91, places=5)
        self.assertAlmostEqual(orm[6], 0.00, places=5)

        with tempfile.TemporaryDirectory() as td:
            good_glb = Path(td) / "good_hero.glb"
            _write_synthetic_glb(
                good_glb,
                {
                    "asset": {"version": "2.0"},
                    "images": [{"name": "basecol"}, {"name": "orm"}, {"name": "normal"}],
                    "textures": [{"source": 0}, {"source": 1}, {"source": 2}],
                    "materials": [
                        {
                            "name": "M_BakedORM_test",
                            "pbrMetallicRoughness": {
                                "baseColorTexture": {"index": 0},
                                "metallicRoughnessTexture": {"index": 1},
                            },
                            "occlusionTexture": {"index": 1},
                            "normalTexture": {"index": 2},
                        }
                    ],
                    "meshes": [
                        {
                            "primitives": [
                                {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3, "TANGENT": 4}}
                            ]
                        }
                    ],
                },
            )
            res_ok = baker.validate_baked_glb_orm_contract(good_glb)
            self.assertTrue(res_ok["passed"], f"Expected valid ORM GLB to pass: {res_ok}")
            self.assertTrue(res_ok["has_packed_orm_texture"])
            self.assertTrue(res_ok["has_color_0"])
            self.assertTrue(res_ok["has_tangent"])

            # Bad GLB: separate images for occlusion vs metallicRoughness and missing COLOR_0/TANGENT
            bad_glb = Path(td) / "bad_hero.glb"
            _write_synthetic_glb(
                bad_glb,
                {
                    "asset": {"version": "2.0"},
                    "images": [{"name": "basecol"}, {"name": "mr"}, {"name": "occ"}],
                    "textures": [{"source": 0}, {"source": 1}, {"source": 2}],
                    "materials": [
                        {
                            "name": "M_Unpacked",
                            "pbrMetallicRoughness": {
                                "baseColorTexture": {"index": 0},
                                "metallicRoughnessTexture": {"index": 1},
                            },
                            "occlusionTexture": {"index": 2},
                        }
                    ],
                    "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}}]}],
                },
            )
            res_bad = baker.validate_baked_glb_orm_contract(bad_glb)
            self.assertFalse(res_bad["passed"])
            self.assertGreaterEqual(len(res_bad["errors"]), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
