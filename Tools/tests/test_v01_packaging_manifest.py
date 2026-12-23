#!/usr/bin/env python3
"""Automated verification suite for Build v0.1 Linux Vulkan SM6 packaging manifest & tooling.

Validates:
- Config/DefaultGame.ini syntax, flags, MapsToCook, DirectoriesToAlwaysCook,
  DirectoriesToAlwaysStageAsUFS, and DirectoriesToAlwaysStageAsNonUFS.
- Complete coverage of every runtime FPaths::ProjectContentDir() read in Source/SpaceGame/
  and PlanetCore std::fopen() directories.
- Config/DefaultEngine.ini and Config/Linux/LinuxEngine.ini Vulkan SM6 / Lumen / Nanite /
  VSM / SkinCache integrity with zero M1 Mac quality nerfs.
- SpaceGame.uproject, Source/SpaceGame.Target.cs, and Source/SpaceGame/SpaceGame.Build.cs
  non-editor standalone packaging sanity.
- Tools/build_v01_linux.py local check, command builders, and smoke-test log analyzer.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "Tools"))

import build_v01_linux as pkg  # noqa: E402


class TestV01PackagingManifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.default_game_path = REPO_ROOT / "Config" / "DefaultGame.ini"
        cls.default_engine_path = REPO_ROOT / "Config" / "DefaultEngine.ini"
        cls.linux_engine_path = REPO_ROOT / "Config" / "Linux" / "LinuxEngine.ini"
        cls.uproject_path = REPO_ROOT / "SpaceGame.uproject"
        cls.game_target_path = REPO_ROOT / "Source" / "SpaceGame.Target.cs"
        cls.build_cs_path = REPO_ROOT / "Source" / "SpaceGame" / "SpaceGame.Build.cs"

        cls.dg = pkg.parse_ue_ini(cls.default_game_path)
        cls.de = pkg.parse_ue_ini(cls.default_engine_path)
        cls.le = pkg.parse_ue_ini(cls.linux_engine_path)
        cls.uproject = json.loads(cls.uproject_path.read_text(encoding="utf-8"))

    def test_default_game_ini_syntax_and_core_flags(self) -> None:
        self.assertIn(pkg.PACKAGING_SECTION, self.dg)
        self.assertEqual(
            (pkg.get_ini_scalar(self.dg, pkg.PACKAGING_SECTION, "bCookAll") or "").lower(),
            "false",
        )
        self.assertEqual(
            (pkg.get_ini_scalar(self.dg, pkg.PACKAGING_SECTION, "bCompressed") or "").lower(),
            "true",
        )
        self.assertEqual(
            (pkg.get_ini_scalar(self.dg, pkg.PACKAGING_SECTION, "UsePakFile") or "").lower(),
            "true",
        )

    def test_maps_to_cook_matches_default_engine_map(self) -> None:
        default_map = pkg.get_ini_scalar(self.de, pkg.GAME_MAPS_SECTION, "GameDefaultMap")
        self.assertEqual(default_map, "/Engine/Maps/Entry")
        maps_to_cook = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "MapsToCook", field_name="FilePath"
        )
        self.assertIn(default_map, maps_to_cook)

    def test_directories_to_always_cook_exist_and_cover_runtime_assets(self) -> None:
        cook_dirs = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "DirectoriesToAlwaysCook", field_name="Path"
        )
        self.assertGreaterEqual(len(cook_dirs), 15)
        self.assertEqual(len(cook_dirs), len(set(cook_dirs)), "Duplicate entries in DirectoriesToAlwaysCook")

        for mount in cook_dirs:
            disk = pkg.resolve_ue_mount_to_disk(REPO_ROOT, mount)
            self.assertIsNotNone(disk, f"Unrecognized UE mount path: {mount}")
            assert disk is not None
            if mount in pkg.CLOUD_ONLY_COOK_MOUNTS and not disk.is_dir():
                continue
            self.assertTrue(disk.is_dir(), f"DirectoriesToAlwaysCook missing on disk: {mount} -> {disk}")

        required_game_roots = {
            "/Game/Animation/Blueprints",
            "/Game/Animation/GASP/Databases",
            "/Game/Animation/MetaHuman",
            "/Game/Art",  # recursively covers Modular, Ships, Cities, Megascans, AND /Game/Art/Orbital
            "/Game/Blocks",
            "/Game/Characters/People",
            "/Game/Fab",
            "/Game/Materials",
            "/Game/MetaHumans",
            "/Game/Places",
            "/Game/Planet",
            "/Game/Ships",
            "/Game/Space",
            "/Game/Vehicles",
            "/Game/Weapons",
        }
        missing = required_game_roots - set(cook_dirs)
        self.assertFalse(missing, f"Missing required runtime cook roots: {sorted(missing)}")

        # MetaHumanCrowdContent plugin content must also be cooked when bCookAll=False
        self.assertIn("/MetaHumanCrowdContent/Characters", cook_dirs)
        self.assertIn("/MetaHumanCrowdContent/Outfits", cook_dirs)

        # Editor-only authoring/source & template folders MUST NOT be cooked
        never_cook = set(
            pkg.get_ini_struct_paths(
                self.dg, pkg.PACKAGING_SECTION, "DirectoriesToNeverCook", field_name="Path"
            )
        )
        self.assertIn("/Game/Animation/GASP/RawClips", never_cook)
        self.assertIn("/Game/Characters/MetaHumans", never_cook)
        self.assertIn("/Game/Megaplant_Library", never_cook)
        self.assertNotIn("/Game/FirstPerson", cook_dirs)
        self.assertNotIn("/Game/Variant_Shooter", cook_dirs)

    def test_stage_as_ufs_and_non_ufs_paths_exist_on_disk(self) -> None:
        ufs_dirs = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "DirectoriesToAlwaysStageAsUFS", field_name="Path"
        )
        non_ufs_dirs = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "DirectoriesToAlwaysStageAsNonUFS", field_name="Path"
        )
        self.assertTrue(ufs_dirs, "DirectoriesToAlwaysStageAsUFS must not be empty")
        self.assertTrue(non_ufs_dirs, "DirectoriesToAlwaysStageAsNonUFS must not be empty")
        self.assertEqual(len(ufs_dirs), len(set(ufs_dirs)), "Duplicate DirectoriesToAlwaysStageAsUFS entries")
        self.assertEqual(len(non_ufs_dirs), len(set(non_ufs_dirs)), "Duplicate DirectoriesToAlwaysStageAsNonUFS entries")

        for rel in ufs_dirs + non_ufs_dirs:
            self.assertFalse(rel.startswith("/Game"), f"Stage path must be Content-relative: {rel}")
            self.assertFalse(rel.startswith("/"), f"Stage path must not have leading slash: {rel}")
            disk = REPO_ROOT / "Content" / rel
            self.assertTrue(disk.is_dir(), f"Staged directory does not exist on disk: Content/{rel}")

    def test_every_runtime_project_content_dir_read_is_covered_by_staging(self) -> None:
        ufs_dirs = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "DirectoriesToAlwaysStageAsUFS", field_name="Path"
        )
        non_ufs_dirs = pkg.get_ini_struct_paths(
            self.dg, pkg.PACKAGING_SECTION, "DirectoriesToAlwaysStageAsNonUFS", field_name="Path"
        )
        all_staged = ufs_dirs + non_ufs_dirs

        runtime_reads = pkg.extract_runtime_content_dir_subpaths(REPO_ROOT)
        self.assertGreaterEqual(len(runtime_reads), 20, "Expected >= 20 runtime ProjectContentDir() reads in Source/SpaceGame/")

        uncovered: list[str] = []
        for src_rel, lineno, subpath in runtime_reads:
            self.assertFalse(
                subpath.startswith("<dynamic:"),
                f"Unresolved dynamic ProjectContentDir read in {src_rel}:{lineno}: {subpath}",
            )
            if not pkg.is_subpath_covered(subpath, all_staged):
                uncovered.append(f"{src_rel}:{lineno} -> Content/{subpath}")
        self.assertFalse(uncovered, f"Runtime ProjectContentDir reads uncovered by staging:\n" + "\n".join(uncovered))

        # PlanetCore opens Terrain/Stamps/*.pstamp and Data/Planets/planet_biomes.json via std::fopen()
        self.assertTrue(
            pkg.is_subpath_covered("Terrain/Stamps", non_ufs_dirs),
            "Terrain/Stamps must be in DirectoriesToAlwaysStageAsNonUFS for PlanetStamps.cpp std::fopen()",
        )
        self.assertTrue(
            pkg.is_subpath_covered("Data/Planets/planet_biomes.json", non_ufs_dirs),
            "Data/Planets must be in DirectoriesToAlwaysStageAsNonUFS for PlanetBiomes.cpp std::fopen()",
        )

    def test_linux_vulkan_sm6_and_zero_m1_mac_nerfs(self) -> None:
        targeted_rhis = [
            v for op, k, v in self.de.get(pkg.LINUX_TARGET_SECTION, [])
            if k == "TargetedRHIs" and op != "-"
        ]
        self.assertIn("SF_VULKAN_SM6", targeted_rhis)

        # DefaultEngine.ini renderer fundamentals
        self.assertEqual(pkg.get_ini_scalar(self.de, pkg.RENDERER_SECTION, "r.DynamicGlobalIlluminationMethod"), "1")
        self.assertEqual(pkg.get_ini_scalar(self.de, pkg.RENDERER_SECTION, "r.ReflectionMethod"), "1")
        self.assertEqual((pkg.get_ini_scalar(self.de, pkg.RENDERER_SECTION, "r.Nanite.ProjectEnabled") or "").lower(), "true")
        self.assertEqual(pkg.get_ini_scalar(self.de, pkg.RENDERER_SECTION, "r.Shadow.Virtual.Enable"), "1")
        self.assertEqual((pkg.get_ini_scalar(self.de, pkg.RENDERER_SECTION, "r.SkinCache.CompileShaders") or "").lower(), "true")

        # LinuxEngine.ini high-end NVIDIA L4 / Vulkan SM6 settings & zero M1 Mac nerfs
        # Light, reflections and fog are the engine's own quality groups now: a line here would beat the player's choice, so there is none.
        for key in ("r.Lumen.TraceMeshSDFs", "r.Lumen.Reflections.DownsampleFactor", "r.VolumetricFog"):
            for ini in (self.de, self.le):
                self.assertIsNone(pkg.get_ini_scalar(ini, pkg.SYSTEM_SETTINGS_SECTION, key), key)

        # Linux reads DefaultEngine.ini too and LinuxEngine.ini on top of it: what counts is what is left after both.
        def on_linux(key: str) -> str | None:
            own = pkg.get_ini_scalar(self.le, pkg.SYSTEM_SETTINGS_SECTION, key)
            return own if own is not None else pkg.get_ini_scalar(self.de, pkg.SYSTEM_SETTINGS_SECTION, key)

        self.assertEqual(on_linux("r.MaxAnisotropy"), "16")
        self.assertEqual(on_linux("r.MipMapLODBias"), "0")
        self.assertGreaterEqual(int(on_linux("r.Streaming.PoolSize") or "0"), 6144)

        for ini_name, parsed in (("DefaultEngine.ini", self.de), ("LinuxEngine.ini", self.le)):
            for sec in (pkg.RENDERER_SECTION, pkg.SYSTEM_SETTINGS_SECTION):
                for key, forbidden_vals in pkg.FORBIDDEN_M1_NERF_SETTINGS.items():
                    got = pkg.get_ini_scalar(parsed, sec, key)
                    if got is not None:
                        self.assertNotIn(
                            got.lower(),
                            forbidden_vals,
                            f"Forbidden M1 Mac nerf in {ini_name} [{sec}]: {key}={got}",
                        )

    def test_uproject_and_target_cs_sanity(self) -> None:
        self.assertEqual(self.uproject.get("EngineAssociation"), "5.8")
        modules = {m["Name"]: m for m in self.uproject.get("Modules", [])}
        self.assertIn("PlanetCore", modules)
        self.assertIn("SpaceGame", modules)
        self.assertEqual(modules["PlanetCore"]["Type"], "Runtime")
        self.assertEqual(modules["SpaceGame"]["Type"], "Runtime")

        plugins = {p["Name"]: p for p in self.uproject.get("Plugins", [])}
        for editor_plugin in (
            "PythonScriptPlugin",
            "EditorScriptingUtilities",
            "ProceduralVegetationEditor",
            "Fab",
            "MetaHumanCharacter",
        ):
            self.assertIn(editor_plugin, plugins)
            self.assertEqual(
                plugins[editor_plugin].get("TargetAllowList"),
                ["Editor"],
                f"Editor-only plugin {editor_plugin} must restrict TargetAllowList to ['Editor']",
            )

        target_src = self.game_target_path.read_text(encoding="utf-8")
        self.assertIn("Type = TargetType.Game;", target_src)
        self.assertIn('ExtraModuleNames.Add("PlanetCore");', target_src)
        self.assertIn('ExtraModuleNames.Add("SpaceGame");', target_src)

        build_src = self.build_cs_path.read_text(encoding="utf-8")
        self.assertIn("if (Target.bBuildEditor)", build_src)
        self.assertIn('"MetaHumanCharacter"', build_src)

    def test_build_v01_linux_cli_local_check_and_command_builders(self) -> None:
        report = pkg.run_local_checks(REPO_ROOT, strict_cpp=False)
        self.assertTrue(report.ok, f"run_local_checks failed with errors: {report.errors}")

        compile_cmd = pkg.build_game_compile_command("/home/ubuntu/work")
        self.assertIn("Build.sh SpaceGame Linux Development", compile_cmd)
        self.assertIn("-Project=/home/ubuntu/work/SpaceGame.uproject", compile_cmd)

        uat_cmd = pkg.build_uat_package_command("/home/ubuntu/work")
        self.assertIn("RunUAT.sh BuildCookRun", uat_cmd)
        self.assertIn("-platform=Linux", uat_cmd)
        self.assertIn("-clientconfig=Development", uat_cmd)
        self.assertIn("-cook -stage -pak -archive", uat_cmd)
        self.assertIn(f"-archivedirectory={pkg.DEFAULT_ARCHIVE_DIR}", uat_cmd)

        smoke_args = pkg.build_smoke_test_args("/home/ubuntu/work/Saved/Logs/v01_smoke_test.log")
        self.assertIn("-RenderOffScreen", smoke_args)
        self.assertIn("-vulkan", smoke_args)
        self.assertIn("-sm6", smoke_args)
        self.assertIn("-NoNpcs", smoke_args)

        # Log analyzer checks
        ok_clean, probs_clean = pkg.analyze_smoke_test_log(
            "LogInit: Display: Engine is initialized.\nLogSpaceGame: Display: [stamps] loaded 14 Lidar stamps\n"
        )
        self.assertTrue(ok_clean)
        self.assertEqual(probs_clean, [])

        ok_bad, probs_bad = pkg.analyze_smoke_test_log(
            "LogSpaceGame: Warning: fallback to /Engine/BasicShapes/Cube\nLogCore: Error: Fatal error!\n"
        )
        self.assertFalse(ok_bad)
        self.assertEqual(len(probs_bad), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
