#!/usr/bin/env python3
"""Offline unit tests for `Tools/unreal/stage_fab_gasp_and_lyra_clips.py`.

All tests run strictly inside `tempfile.TemporaryDirectory()` with isolated destination
and content directories — never mutating `Content/Animation/GASP/RawClips/` or
`SourceAssets/generated/mocap_staged/`.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import stage_fab_gasp_and_lyra_clips as stager  # noqa: E402

SCRIPT_PATH = UNREAL_TOOLS_DIR / "stage_fab_gasp_and_lyra_clips.py"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"


def _write_bytes(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


class TestStageFabGaspAndLyraClips(unittest.TestCase):
    def test_anti_bloat_filter_skips_maps_meshes_textures_ddc_and_oversized(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            gasp = root / "GameAnimationSample"
            lyra = root / "LyraStarterGame"

            # --- Excluded multi-GB bloat across GASP ---
            _write_bytes(gasp / "DerivedDataCache" / "A_Cached.uasset", b"ddc")
            _write_bytes(gasp / "Saved" / "Autosaves" / "A_Auto.uasset", b"saved")
            _write_bytes(gasp / "Intermediate" / "A_Interm.uasset", b"interm")
            _write_bytes(gasp / "Content" / "Maps" / "L_Sandbox.umap", b"map-data")
            _write_bytes(gasp / "Content" / "Maps" / "A_MapAnim.uasset", b"map-dir")
            _write_bytes(gasp / "Content" / "Textures" / "T_Floor_D.uasset", b"tex")
            _write_bytes(gasp / "Content" / "Materials" / "M_Mannequin.uasset", b"mat")
            _write_bytes(gasp / "Content" / "Meshes" / "SKM_UEFN_Mannequin.uasset", b"mesh")
            _write_bytes(gasp / "Content" / "Audio" / "SFX_Footstep.uasset", b"sfx")
            _write_bytes(gasp / "Content" / "VFX" / "NS_Dust.uasset", b"vfx")
            _write_bytes(gasp / "Content" / "UI" / "WBP_Debug.uasset", b"ui")
            _write_bytes(gasp / "Content" / "__ExternalActors__" / "A_Ext.uasset", b"ext")

            # Non-animation prefixes & bad files INSIDE an Animations/ directory
            anim_dir = gasp / "Content" / "Characters" / "UEFN_Mannequin" / "Animations"
            _write_bytes(anim_dir / "SM_TestProp.uasset", b"static-mesh")
            _write_bytes(anim_dir / "SK_UEFN_Mannequin.uasset", b"skeleton")
            _write_bytes(anim_dir / "T_Normal.uasset", b"texture")
            _write_bytes(anim_dir / "MI_Cloth.uasset", b"material-inst")
            _write_bytes(anim_dir / "BP_SandboxChar.uasset", b"blueprint")
            _write_bytes(anim_dir / "ABP_SandboxChar.uasset", b"anim-bp")
            _write_bytes(anim_dir / "DA_ChooserData.uasset", b"data-asset")
            _write_bytes(anim_dir / "NS_StepPuff.uasset", b"niagara")
            _write_bytes(anim_dir / "A_EmptyClip.uasset", b"")
            _write_bytes(anim_dir / "README.txt", b"readme")
            _write_bytes(anim_dir / "A_OversizedClip.uasset", b"x" * (128 * 1024))  # 128 KB > 64 KB test limit

            # Valid GASP animation clips (including `MF_` prefix which must NOT be skipped!)
            _write_bytes(anim_dir / "Unarmed" / "Walk" / "MF_Walk_Fwd.uasset", b"mf-walk-bytes")
            _write_bytes(anim_dir / "Unarmed" / "Walk" / "A_Walk_Relaxed_Fwd.uasset", b"walk-relaxed-bytes")
            _write_bytes(anim_dir / "Unarmed" / "Jog" / "MM_Jog_Fwd.uasset", b"jog-bytes")
            _write_bytes(
                gasp / "Content" / "PoseSearch" / "PSD_Unarmed_WalkRelaxed.uasset",
                b"psd-bytes",
            )

            # Valid Lyra clips inside BOTH `Content/` AND `Plugins/GameFeatures/ShooterCore/Content/`!
            _write_bytes(
                lyra / "Content" / "Characters" / "Heroes" / "Mannequin" / "Animations" / "A_Walk_Brisk_Fwd.uasset",
                b"lyra-walk-brisk",
            )
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Animations" / "Rifle" / "A_Rifle_ADS_Strafe.uasset",
                b"lyra-rifle-ads",
            )
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Maps" / "L_Expanse.umap",
                b"lyra-map",
            )

            # Max file size 0.0625 MB (64 KB) to exercise size cap cleanly in memory
            gasp_cands, gasp_skipped = stager.discover_uasset_clips(gasp, "gasp", max_file_mb=0.0625)
            gasp_names = sorted(fp.name for fp, _rel, _b in gasp_cands)
            self.assertEqual(
                gasp_names,
                [
                    "A_Walk_Relaxed_Fwd.uasset",
                    "MF_Walk_Fwd.uasset",
                    "MM_Jog_Fwd.uasset",
                    "PSD_Unarmed_WalkRelaxed.uasset",
                ],
            )
            self.assertGreaterEqual(gasp_skipped.get("excluded_map", 0), 1)
            self.assertGreaterEqual(gasp_skipped.get("excluded_dir", 0), 8)
            self.assertGreaterEqual(gasp_skipped.get("non_anim_prefix", 0), 8)
            self.assertEqual(gasp_skipped.get("empty_file", 0), 1)
            self.assertEqual(gasp_skipped.get("exceeds_size_limit", 0), 1)
            self.assertEqual(gasp_skipped.get("non_uasset", 0), 1)

            # Verify GASP unarmed walk clips are NOT misclassified into Combat/Rifle!
            by_name_bucket = {fp.name: bucket for fp, _rel, bucket in gasp_cands}
            self.assertEqual(by_name_bucket["MF_Walk_Fwd.uasset"], "Locomotion/Walk")
            self.assertEqual(by_name_bucket["A_Walk_Relaxed_Fwd.uasset"], "Locomotion/Walk")
            self.assertEqual(by_name_bucket["MM_Jog_Fwd.uasset"], "Locomotion/Jog")

            lyra_cands, lyra_skipped = stager.discover_uasset_clips(lyra, "lyra", max_file_mb=1.0)
            lyra_by_name = {fp.name: bucket for fp, _rel, bucket in lyra_cands}
            self.assertEqual(
                lyra_by_name,
                {
                    "A_Walk_Brisk_Fwd.uasset": "Locomotion/Walk",
                    "A_Rifle_ADS_Strafe.uasset": "Combat/Rifle",
                },
            )
            self.assertEqual(lyra_skipped.get("excluded_map", 0), 1)

    def test_all_9_canonical_buckets_and_manifest_overlay_parity(self) -> None:
        # 1. Every RawClips path declared in metahuman_anim_manifest.json must route to its exact canonical bucket.
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        raw_prefix = "/Game/Animation/GASP/RawClips/"
        manifest_raw_checked = 0
        seen_buckets = set()
        for ov in manifest["locomotion_and_combat_overlays"]:
            for raw_path in ov.get("expected_gasp_import_paths", []):
                if not raw_path.startswith(raw_prefix):
                    continue
                tail = raw_path[len(raw_prefix):]
                expected_bucket, stem = tail.rsplit("/", 1)
                self.assertIn(expected_bucket, stager.CANONICAL_BUCKETS)
                actual = stager.classify_clip_bucket(f"Animations/{stem}.uasset", stem, "gasp")
                self.assertEqual(
                    actual,
                    expected_bucket,
                    f"Manifest RawClip {raw_path} misclassified as {actual} (expected {expected_bucket})",
                )
                seen_buckets.add(actual)
                manifest_raw_checked += 1

        self.assertGreaterEqual(manifest_raw_checked, 16)
        self.assertEqual(seen_buckets, set(stager.CANONICAL_BUCKETS))

        # 2. Tricky substring-collision & CamelCase regression checks.
        cases = [
            ("Content/Characters/UEFN_Mannequin/Animations/Unarmed/Walk/MF_Walk_Fwd.uasset", "MF_Walk_Fwd", "gasp", "Locomotion/Walk"),
            ("Animations/Idle/A_Idle_Breathing.uasset", "A_Idle_Breathing", "gasp", "Locomotion/Walk"),
            ("Animations/Locomotion/A_Walk_Heads_Turn.uasset", "A_Walk_Heads_Turn", "gasp", "Locomotion/Walk"),
            ("Animations/Locomotion/A_Walk_Brisk_Fwd.uasset", "A_Walk_Brisk_Fwd", "gasp", "Locomotion/Walk"),
            ("Animations/Traversal/MM_VaultHurdle_01.uasset", "MM_VaultHurdle_01", "gasp", "Locomotion/Jog"),
            ("Animations/Ship/A_Sit_Turret_Gunner.uasset", "A_Sit_Turret_Gunner", "gasp", "ShipCrew"),
            ("Animations/Ship/A_Pilot_HOTAS_Idle.uasset", "A_Pilot_HOTAS_Idle", "gasp", "ShipCrew"),
            ("Animations/Props/A_CarryCrate_Walk_Fwd.uasset", "A_CarryCrate_Walk_Fwd", "gasp", "Carry"),
            ("Animations/Social/A_MH_SitBooth_Idle.uasset", "A_MH_SitBooth_Idle", "gasp", "Social"),
            ("Animations/Interact/A_Console_Typing.uasset", "A_Console_Typing", "gasp", "Interact"),
            ("Animations/Combat/A_RifleAimOffset.uasset", "A_RifleAimOffset", "lyra", "Combat/Rifle"),
            ("Animations/Combat/A_CoverLow_BlindFire.uasset", "A_CoverLow_BlindFire", "lyra", "Combat/Cover"),
            ("Animations/Combat/AM_HandToHand_Parry.uasset", "AM_HandToHand_Parry", "lyra", "Combat/CQC"),
        ]
        for rel_p, stem, pack, expected in cases:
            self.assertEqual(
                stager.classify_clip_bucket(rel_p, stem, pack),
                expected,
                f"Failed bucket classification for {rel_p}",
            )

    def test_dry_run_vs_apply_manifests_idempotency_and_collision_disambiguation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            gasp = root / "GameAnimationSample"
            lyra = root / "LyraStarterGame"
            mixamo = root / "mocap_fbx"
            fake_content = root / "SpaceGameContent"
            dest_dir = fake_content / "Animation" / "GASP" / "RawClips"
            fbx_dest_dir = root / "mocap_staged"

            # GASP clips (VS1 stems across Walk, Jog, Carry, Social, ShipCrew)
            gasp_walk = _write_bytes(
                gasp / "Content" / "Animations" / "Unarmed" / "A_Walk_Relaxed_Fwd.uasset",
                b"gasp-walk-v1",
            )
            _write_bytes(gasp / "Content" / "Animations" / "Unarmed" / "A_Jog_Fwd.uasset", b"gasp-jog-v1")
            _write_bytes(gasp / "Content" / "Animations" / "Carry" / "A_CarryCrate_Walk_Fwd.uasset", b"gasp-carry-v1")
            _write_bytes(gasp / "Content" / "Animations" / "Social" / "A_HoldDrinkGlass_Pose.uasset", b"gasp-drink-v1")
            _write_bytes(gasp / "Content" / "Animations" / "ShipCrew" / "A_Pilot_Hotas_Loop.uasset", b"gasp-pilot-v1")

            # Lyra clips (VS2 combat stems + intentional same-name collision on `A_Walk_Relaxed_Fwd.uasset`!)
            _write_bytes(
                lyra / "Content" / "Animations" / "Unarmed" / "A_Walk_Relaxed_Fwd.uasset",
                b"lyra-walk-collision-v1",
            )
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Animations" / "Rifle" / "A_Rifle_LowReady_Walk.uasset",
                b"lyra-rifle-v1",
            )
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Animations" / "Cover" / "A_CoverLow_Idle_Peek.uasset",
                b"lyra-cover-v1",
            )
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Animations" / "CQC" / "A_CQC_Guard_Strafe.uasset",
                b"lyra-cqc-v1",
            )

            # Mixamo FBX clips (VS1 Interact + Social)
            mixamo_panel = _write_bytes(mixamo / "Interact" / "A_OperateWallPanel_Loop.fbx", b"mixamo-panel-v1")
            _write_bytes(mixamo / "Social" / "A_Seated_DinerEat_Loop.fbx", b"mixamo-diner-v1")

            # --- PASS 0: --dry-run (zero mutations, exact projected coverage) ---
            dry = stager.run_staging(
                gasp_dir=gasp,
                lyra_dir=lyra,
                mixamo_fbx_dir=mixamo,
                dest_dir=dest_dir,
                fbx_dest_dir=fbx_dest_dir,
                content_root=fake_content,
                apply_changes=False,
            )
            self.assertEqual(dry["mode"], "dry_run")
            self.assertEqual(dry["written_manifests"], [])
            self.assertFalse(dest_dir.exists())
            self.assertFalse(fbx_dest_dir.exists())
            self.assertEqual(dry["fab_uassets"]["summary"]["total_uassets_staged"], 9)
            self.assertEqual(dry["fab_uassets"]["summary"]["actions"]["WOULD_COPY"], 9)
            self.assertEqual(dry["fab_uassets"]["summary"]["actions"]["COPIED"], 0)
            self.assertEqual(dry["mixamo_fbx"]["summary"]["total_fbx_staged"], 2)
            self.assertEqual(dry["mixamo_fbx"]["summary"]["actions"]["WOULD_COPY"], 2)

            # Coverage math: 7 VS1 stems + 3 VS2 stems = 10 present out of 184 (141 VS1 / 43 VS2)
            dry_cov = dry["manifest_coverage"]
            self.assertEqual(dry_cov["mode"], "dry_run_projected")
            self.assertEqual(dry_cov["total_required"], 184)
            self.assertEqual(dry_cov["present"], 10)
            self.assertEqual(dry_cov["vs1"]["total"], 141)
            self.assertEqual(dry_cov["vs1"]["present"], 7)
            self.assertEqual(dry_cov["vs2"]["total"], 43)
            self.assertEqual(dry_cov["vs2"]["present"], 3)

            # --- PASS 1: --apply (copies clips, disambiguates collision, writes both manifests) ---
            run1 = stager.run_staging(
                gasp_dir=gasp,
                lyra_dir=lyra,
                mixamo_fbx_dir=mixamo,
                dest_dir=dest_dir,
                fbx_dest_dir=fbx_dest_dir,
                content_root=fake_content,
                apply_changes=True,
            )
            self.assertEqual(run1["mode"], "apply")
            self.assertEqual(run1["fab_uassets"]["summary"]["actions"]["COPIED"], 9)
            self.assertEqual(run1["fab_uassets"]["summary"]["actions"]["UPDATED"], 0)
            self.assertEqual(run1["fab_uassets"]["summary"]["actions"]["UNCHANGED"], 0)
            self.assertEqual(run1["mixamo_fbx"]["summary"]["actions"]["COPIED"], 2)

            # Verify cross-pack collision disambiguation preserved BOTH GASP and Lyra files cleanly
            gasp_dst = dest_dir / "Locomotion" / "Walk" / "A_Walk_Relaxed_Fwd.uasset"
            lyra_dst = dest_dir / "Locomotion" / "Walk" / "A_Walk_Relaxed_Fwd__lyra.uasset"
            self.assertTrue(gasp_dst.is_file())
            self.assertTrue(lyra_dst.is_file())
            self.assertEqual(gasp_dst.read_bytes(), b"gasp-walk-v1")
            self.assertEqual(lyra_dst.read_bytes(), b"lyra-walk-collision-v1")

            # Verify both manifests written with expected schemas & retargeter metadata
            fab_manifest_fp = dest_dir / stager.FAB_MANIFEST_FILENAME
            mix_manifest_fp = fbx_dest_dir / stager.MIXAMO_MANIFEST_FILENAME
            self.assertTrue(fab_manifest_fp.is_file())
            self.assertTrue(mix_manifest_fp.is_file())
            fab_manifest = json.loads(fab_manifest_fp.read_text(encoding="utf-8"))
            mix_manifest = json.loads(mix_manifest_fp.read_text(encoding="utf-8"))
            self.assertEqual(fab_manifest["schema"], "spacegame_staged_fab_clips_v1")
            self.assertEqual(mix_manifest["schema"], "spacegame_staged_mixamo_fbx_v1")
            self.assertEqual(mix_manifest["target_ue_import_root"], "/Game/Animation/GASP/RawClips")
            self.assertEqual(mix_manifest["target_retargeter"], "/Game/Animation/Retargeting/RTG_GASP_To_MetaHuman")

            # Verify live applied coverage matches dry-run projection identically!
            cov1 = run1["manifest_coverage"]
            self.assertEqual(cov1["mode"], "applied_on_disk")
            self.assertEqual(cov1["present"], dry_cov["present"])
            self.assertEqual(cov1["vs1"]["present"], dry_cov["vs1"]["present"])
            self.assertEqual(cov1["vs2"]["present"], dry_cov["vs2"]["present"])
            self.assertEqual(set(cov1["vs1"].keys()), set(dry_cov["vs1"].keys()))

            # --- PASS 2: Idempotent re-apply (0 copied, 0 updated, all unchanged) ---
            run2 = stager.run_staging(
                gasp_dir=gasp,
                lyra_dir=lyra,
                mixamo_fbx_dir=mixamo,
                dest_dir=dest_dir,
                fbx_dest_dir=fbx_dest_dir,
                content_root=fake_content,
                apply_changes=True,
            )
            self.assertEqual(run2["fab_uassets"]["summary"]["actions"]["COPIED"], 0)
            self.assertEqual(run2["fab_uassets"]["summary"]["actions"]["UPDATED"], 0)
            self.assertEqual(run2["fab_uassets"]["summary"]["actions"]["UNCHANGED"], 9)
            self.assertEqual(run2["mixamo_fbx"]["summary"]["actions"]["COPIED"], 0)
            self.assertEqual(run2["mixamo_fbx"]["summary"]["actions"]["UPDATED"], 0)
            self.assertEqual(run2["mixamo_fbx"]["summary"]["actions"]["UNCHANGED"], 2)

            # --- PASS 3: Modify 1 .uasset and 1 .fbx -> triggers UPDATED=1 cleanly ---
            gasp_walk.write_bytes(b"gasp-walk-v2-updated-payload")
            mixamo_panel.write_bytes(b"mixamo-panel-v2-updated-payload")
            run3 = stager.run_staging(
                gasp_dir=gasp,
                lyra_dir=lyra,
                mixamo_fbx_dir=mixamo,
                dest_dir=dest_dir,
                fbx_dest_dir=fbx_dest_dir,
                content_root=fake_content,
                apply_changes=True,
            )
            self.assertEqual(run3["fab_uassets"]["summary"]["actions"]["UPDATED"], 1)
            self.assertEqual(run3["fab_uassets"]["summary"]["actions"]["UNCHANGED"], 8)
            self.assertEqual(run3["mixamo_fbx"]["summary"]["actions"]["UPDATED"], 1)
            self.assertEqual(run3["mixamo_fbx"]["summary"]["actions"]["UNCHANGED"], 1)
            self.assertEqual(gasp_dst.read_bytes(), b"gasp-walk-v2-updated-payload")

    def test_mixamo_fbx_filter_skips_macos_junk_empty_and_oversized(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mixamo = Path(td) / "mocap_fbx"
            _write_bytes(mixamo / ".DS_Store", b"ds")
            _write_bytes(mixamo / "._A_Sit.fbx", b"appledouble")
            _write_bytes(mixamo / "__MACOSX" / "A_Junk.fbx", b"macosx")
            _write_bytes(mixamo / "notes.txt", b"notes")
            _write_bytes(mixamo / "A_Empty.fbx", b"")
            _write_bytes(mixamo / "A_Huge.fbx", b"z" * (128 * 1024))
            _write_bytes(mixamo / "A_CarryCrate_Walk_Fwd.fbx", b"valid-carry-fbx")
            _write_bytes(mixamo / "A_Talk_Cheerful.fbx", b"valid-social-fbx")

            cands, skipped = stager.discover_mixamo_fbx_clips(mixamo, max_file_mb=0.0625)
            by_name = {fp.name: bucket for fp, _rel, bucket in cands}
            self.assertEqual(
                by_name,
                {
                    "A_CarryCrate_Walk_Fwd.fbx": "Carry",
                    "A_Talk_Cheerful.fbx": "Social",
                },
            )
            self.assertEqual(skipped.get("hidden_metadata", 0), 2)
            self.assertEqual(skipped.get("excluded_dir", 0), 1)
            self.assertEqual(skipped.get("non_fbx", 0), 1)
            self.assertEqual(skipped.get("empty_file", 0), 1)
            self.assertEqual(skipped.get("exceeds_size_limit", 0), 1)

    def test_cli_end_to_end_and_error_handling(self) -> None:
        # 1. Missing all source args -> clean rc=2 error
        err_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(err_proc.returncode, 2)
        self.assertIn("Provide at least one of", err_proc.stderr)

        # 2. Full CLI --apply run into temporary directories + JSON report + 3 AWS next steps
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            gasp = root / "GASP"
            lyra = root / "Lyra"
            mixamo = root / "Mixamo"
            dest = root / "staged_rawclips"
            fbx_dest = root / "staged_fbx"
            json_out = root / "reports" / "fab_staging.json"

            _write_bytes(gasp / "Content" / "Animations" / "A_Walk_Relaxed_Fwd.uasset", b"walk")
            _write_bytes(
                lyra / "Plugins" / "GameFeatures" / "ShooterCore" / "Content" / "Animations" / "A_Rifle_ADS_Strafe.uasset",
                b"rifle",
            )
            _write_bytes(mixamo / "A_OperateWallPanel_Loop.fbx", b"panel")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "--gasp-dir",
                    str(gasp),
                    "--lyra-dir",
                    str(lyra),
                    "--mixamo-fbx-dir",
                    str(mixamo),
                    "--dest-dir",
                    str(dest),
                    "--fbx-dest-dir",
                    str(fbx_dest),
                    "--apply",
                    "--json-out",
                    str(json_out),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"CLI failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            self.assertTrue(json_out.is_file())
            report = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(report["schema"], "spacegame_fab_gasp_lyra_staging_report_v1")
            self.assertEqual(report["manifest_coverage"]["total_required"], 184)
            self.assertEqual(report["manifest_coverage"]["vs1"]["total"], 141)
            self.assertEqual(report["manifest_coverage"]["vs2"]["total"], 43)
            self.assertGreaterEqual(report["manifest_coverage"]["present"], 3)

            for expected_cmd in stager.NEXT_STEP_AWS_COMMANDS:
                self.assertIn(expected_cmd, proc.stdout)


if __name__ == "__main__":
    unittest.main()
