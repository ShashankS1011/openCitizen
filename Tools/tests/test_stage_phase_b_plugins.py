#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/unreal/stage_phase_b_metahuman_plugins.py`.

`Tools/tests/test_stage_phase_b_plugins.py`

Pure CPU verification (< 0.5s, zero live repo edits!) enforcing:
  1. Valid Python syntax (`py_compile`).
  2. `--dry-run` against live `SpaceGame.uproject` & `Source/SpaceGame/SpaceGame.Build.cs`
     leaves both live files 100% byte-identical while generating exact unified diff previews
     and `Saved/Reports/phase_b_plugin_preflight.json`.
  3. Strict idempotency on isolated temporary copies: applying `--apply` twice produces
     byte-identical output on the second run (`changed == False`, `0` duplicate entries)
     while preserving all existing plugins, runtime modules, and `Target.bBuildEditor` block.
  4. Flipping a pre-existing disabled plugin (`"Enabled": false`) to `true` without duplication.
  5. `--check-engine-plugins <ue_root>` accurately detects built-in vs missing `.uplugin` files.
"""

from __future__ import annotations

import hashlib
import json
import py_compile
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
SCRIPT_PATH = UNREAL_TOOLS_DIR / "stage_phase_b_metahuman_plugins.py"
LIVE_UPROJECT = REPO_ROOT / "SpaceGame.uproject"
LIVE_BUILD_CS = REPO_ROOT / "Source" / "SpaceGame" / "SpaceGame.Build.cs"
DEFAULT_REPORT = REPO_ROOT / "Saved" / "Reports" / "phase_b_plugin_preflight.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import stage_phase_b_metahuman_plugins as spb  # noqa: E402

EXPECTED_12_PLUGINS = (
    "PoseSearch",
    "MotionTrajectory",
    "MotionWarping",
    "Chooser",
    "IKRig",
    "ControlRig",
    "RigLogic",
    "MetaHumanCoreTech",
    "ContextualAnimation",
    "SmartObjects",
    "StateTree",
    "GameplayStateTree",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_synthetic_unpatched_project(tmp: Path) -> tuple[Path, Path]:
    """Builds a clean pre-Step-0 SpaceGame.uproject & SpaceGame.Build.cs pair inside tmp."""
    uproj_doc = json.loads(LIVE_UPROJECT.read_text(encoding="utf-8"))
    phase_b_set = set(EXPECTED_12_PLUGINS)
    uproj_doc["Plugins"] = [p for p in uproj_doc.get("Plugins", []) if p.get("Name") not in phase_b_set]
    tmp_uproj = tmp / "SpaceGame.uproject"
    tmp_uproj.write_text(json.dumps(uproj_doc, indent=2) + "\n", encoding="utf-8")

    # Strip the Phase B PrivateDependencyModuleNames block while preserving original modules & Target.bBuildEditor.
    build_src = LIVE_BUILD_CS.read_text(encoding="utf-8")
    marker_idx = build_src.find(spb.PHASE_B_BLOCK_MARKER)
    if marker_idx != -1:
        editor_idx = build_src.find("if (Target.bBuildEditor)", marker_idx)
        line_start = build_src.rfind("\n", 0, marker_idx)
        cut_start = (line_start + 1) if line_start != -1 else marker_idx
        if editor_idx != -1:
            editor_line_start = build_src.rfind("\n", 0, editor_idx)
            cut_end = (editor_line_start + 1) if editor_line_start != -1 else editor_idx
            build_src = build_src[:cut_start] + build_src[cut_end:]
    tmp_build = tmp / "SpaceGame.Build.cs"
    tmp_build.write_text(build_src, encoding="utf-8")
    return tmp_uproj, tmp_build


class TestStagePhaseBPlugins(unittest.TestCase):
    def test_01_py_compile_and_dry_run_never_mutates_live_files(self) -> None:
        py_compile.compile(str(SCRIPT_PATH), doraise=True)

        before_uproj = _sha256(LIVE_UPROJECT)
        before_build = _sha256(LIVE_BUILD_CS)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--dry-run", "--out", str(DEFAULT_REPORT)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"--dry-run failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )

        # Guarantee zero mutation to live repo files!
        self.assertEqual(_sha256(LIVE_UPROJECT), before_uproj, "Dry-run mutated live SpaceGame.uproject!")
        self.assertEqual(_sha256(LIVE_BUILD_CS), before_build, "Dry-run mutated live SpaceGame.Build.cs!")
        self.assertTrue(DEFAULT_REPORT.is_file(), "Expected Saved/Reports/phase_b_plugin_preflight.json")

        rep = json.loads(DEFAULT_REPORT.read_text(encoding="utf-8"))
        self.assertEqual(rep["schema"], "spacegame_phase_b_plugin_preflight_v1")
        self.assertEqual(rep["mode"], "dry_run")
        self.assertEqual(rep["applied_files"], [])
        self.assertEqual(rep["uproject_patch"]["required_count"], 12)
        self.assertEqual(rep["build_cs_patch"]["required_count"], 13)
        self.assertEqual(rep["content_staging_layout"]["expected_dir_count"], 14)

        # Post-Step-0 live repo must already have all 12 plugins and 13 Build.cs modules enabled idempotently!
        self.assertFalse(rep["uproject_patch"]["changed"], "Live SpaceGame.uproject has unapplied Phase B plugin changes")
        self.assertFalse(rep["build_cs_patch"]["changed"], "Live SpaceGame.Build.cs has unapplied Phase B module changes")
        self.assertEqual(len(rep["uproject_patch"]["already_enabled"]), 12)
        self.assertEqual(len(rep["build_cs_patch"]["already_present"]), 13)
        self.assertEqual(rep["uproject_patch"]["to_add"], [])
        self.assertEqual(rep["uproject_patch"]["to_enable_existing"], [])
        self.assertEqual(rep["build_cs_patch"]["to_add"], [])

        # Also verify non-empty unified_diff previews against an unpatched synthetic baseline.
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_uproj, tmp_build = _write_synthetic_unpatched_project(Path(tmpdir))
            rep_unpatched = spb.run_preflight(
                uproject_path=tmp_uproj,
                build_cs_path=tmp_build,
                apply_changes=False,
            )
            self.assertTrue(rep_unpatched["uproject_patch"]["changed"])
            self.assertTrue(rep_unpatched["build_cs_patch"]["changed"])
            self.assertTrue(rep_unpatched["uproject_patch"]["unified_diff"])
            self.assertTrue(rep_unpatched["build_cs_patch"]["unified_diff"])

    def test_02_apply_is_strictly_idempotent_on_synthetic_copies(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_uproj, tmp_build = _write_synthetic_unpatched_project(Path(tmpdir))

            # Pass 1: apply patch
            rep1 = spb.run_preflight(
                uproject_path=tmp_uproj,
                build_cs_path=tmp_build,
                apply_changes=True,
            )
            self.assertEqual(rep1["mode"], "apply")
            self.assertTrue(rep1["uproject_patch"]["changed"])
            self.assertTrue(rep1["build_cs_patch"]["changed"])
            self.assertEqual(len(rep1["applied_files"]), 2)

            # Verify valid JSON & all 12 Phase B plugins + all original 9 plugins enabled
            patched_uproj = json.loads(tmp_uproj.read_text(encoding="utf-8"))
            plugin_names = [p["Name"] for p in patched_uproj["Plugins"]]
            self.assertEqual(len(plugin_names), len(set(plugin_names)), "Duplicate plugins in patched .uproject")
            enabled_map = {p["Name"]: p["Enabled"] for p in patched_uproj["Plugins"]}
            for pname in EXPECTED_12_PLUGINS:
                self.assertTrue(enabled_map.get(pname, False), f"Missing/disabled plugin {pname}")
            for orig in ("ProceduralMeshComponent", "MetaHumanCharacter", "HairStrands", "ChaosClothAsset"):
                self.assertTrue(enabled_map.get(orig, False), f"Existing plugin {orig} disturbed!")

            # Verify balanced braces & preserved editor block in patched SpaceGame.Build.cs
            build_text = tmp_build.read_text(encoding="utf-8")
            self.assertEqual(build_text.count("{"), build_text.count("}"), "Unbalanced C# braces in Build.cs")
            self.assertIn("Target.bBuildEditor", build_text)
            self.assertIn("HairStrandsCore", build_text)
            self.assertIn("PoseSearch", build_text)
            self.assertIn("RigLogicModule", build_text)
            self.assertIn("GameplayTags", build_text)

            hash_uproj_1 = _sha256(tmp_uproj)
            hash_build_1 = _sha256(tmp_build)

            # Pass 2: apply again -> MUST be byte-identical no-op!
            rep2 = spb.run_preflight(
                uproject_path=tmp_uproj,
                build_cs_path=tmp_build,
                apply_changes=True,
            )
            self.assertFalse(rep2["uproject_patch"]["changed"])
            self.assertFalse(rep2["build_cs_patch"]["changed"])
            self.assertEqual(rep2["uproject_patch"]["to_add"], [])
            self.assertEqual(rep2["build_cs_patch"]["to_add"], [])
            self.assertEqual(rep2["applied_files"], [])
            self.assertEqual(_sha256(tmp_uproj), hash_uproj_1, "Second apply was not byte-identical on .uproject")
            self.assertEqual(_sha256(tmp_build), hash_build_1, "Second apply was not byte-identical on Build.cs")

    def test_03_enables_existing_disabled_plugin_without_duplication(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_uproj, _ = _write_synthetic_unpatched_project(Path(tmpdir))
            doc = json.loads(tmp_uproj.read_text(encoding="utf-8"))
            doc["Plugins"].append({"Name": "PoseSearch", "Enabled": False})
            tmp_uproj.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

            req_plugins, _ = spb.load_phase_b_requirements()
            patch = spb.compute_uproject_patch(tmp_uproj, req_plugins)
            self.assertEqual(patch["to_enable_existing"], ["PoseSearch"])
            self.assertNotIn("PoseSearch", patch["to_add"])

            patched_doc = json.loads(patch["patched_text"])
            pose_entries = [p for p in patched_doc["Plugins"] if p["Name"] == "PoseSearch"]
            self.assertEqual(len(pose_entries), 1, "PoseSearch duplicated instead of flipped to Enabled=true")
            self.assertTrue(pose_entries[0]["Enabled"])

    def test_04_check_engine_plugins_detects_missing_and_present_uplugins(self) -> None:
        req_plugins, _ = spb.load_phase_b_requirements()

        with tempfile.TemporaryDirectory() as tmpdir:
            ue_root = Path(tmpdir) / "UnrealEngine"
            plugins_dir = ue_root / "Engine" / "Plugins"
            # Populate 10 of 12 plugins, intentionally omitting PoseSearch and MetaHumanCoreTech
            omitted = {"PoseSearch", "MetaHumanCoreTech"}
            for pname in EXPECTED_12_PLUGINS:
                if pname in omitted:
                    continue
                pdir = plugins_dir / "Animation" / pname
                pdir.mkdir(parents=True, exist_ok=True)
                (pdir / f"{pname}.uplugin").write_text("{}", encoding="utf-8")

            # Verify direct check detects exact 2 missing plugins
            res_partial = spb.check_engine_plugins(ue_root, req_plugins)
            self.assertTrue(res_partial["search_root_exists"])
            self.assertEqual(res_partial["found_count"], 10)
            self.assertEqual(res_partial["missing_count"], 2)
            self.assertEqual(set(res_partial["missing_plugins"]), omitted)

            # Verify CLI exits with code 2 when engine plugins are missing
            proc_missing = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "--dry-run",
                    "--check-engine-plugins",
                    str(ue_root),
                    "--out",
                    str(Path(tmpdir) / "preflight_missing.json"),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_missing.returncode, 2)
            self.assertIn("missing=['PoseSearch', 'MetaHumanCoreTech']", proc_missing.stdout)

            # Now add the remaining 2 plugins -> 12/12 found, exit 0!
            for pname in omitted:
                pdir = plugins_dir / "Experimental" / pname
                pdir.mkdir(parents=True, exist_ok=True)
                (pdir / f"{pname}.uplugin").write_text("{}", encoding="utf-8")

            res_full = spb.check_engine_plugins(plugins_dir, req_plugins)
            self.assertEqual(res_full["found_count"], 12)
            self.assertEqual(res_full["missing_count"], 0)
            self.assertEqual(res_full["missing_plugins"], [])


if __name__ == "__main__":
    unittest.main()
