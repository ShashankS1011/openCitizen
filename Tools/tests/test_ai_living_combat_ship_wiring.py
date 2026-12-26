"""Static audit & regression gate for Wave 1 Track 1 Item 6:
GASP + Lyra Animation Wiring & Live World AI Baseline across:
  1. City Living AI (walk/stroll, benches, diners, cantinas, workbenches, stalls, terminals, conversations)
  2. Tactical Combat AI (patrol -> alert -> Division cover -> peek & ADS rifle/pistol -> fire -> reload -> hit react -> death)
  3. Ship Crew & Flight AI (cockpit HOTAS, turret gunner, engineering stations, crew bunks, corridor ops, ambient traffic)

Enforces:
  - 995+ verified retargeted Epic GASP + Lyra MetaHuman animations on disk
  - ZERO broken /Game/Animation/... (or Mannequin/FirstPerson/Shooter Anim) paths in live gameplay/AI C++ code
  - ZERO Kimodo clip references anywhere in live gameplay/NPC/combat/ship C++ code
  - Complete state-to-clip and runtime hook coverage across all 3 AI domains.
"""

from __future__ import annotations

import json
import os
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPO_ROOT / "Source" / "SpaceGame"
CONTENT_ROOT = REPO_ROOT / "Content"
RETARGETED_ROOT = CONTENT_ROOT / "Animation" / "MetaHuman" / "Retargeted"
MANNEQUIN_ANIMS_ROOT = CONTENT_ROOT / "Characters" / "Mannequins" / "Anims"
SMART_OBJECTS_JSON = CONTENT_ROOT / "Animation" / "SmartObjects" / "prop_interaction_registry.json"

ANIM_PATH_RE = re.compile(r"/Game/[A-Za-z0-9_/\.\-]+")
ANIM_PATH_PREFIXES = (
    "/Game/Animation/",
    "/Game/Characters/Mannequins/Anims/",
    "/Game/FirstPerson/Anims/",
    "/Game/Variant_Shooter/Anims/",
)

# Files explicitly permitted to carry historical PoC Kimodo showcase code (never used in gameplay).
KIMODO_EXEMPT_FILES = {
    "Source/SpaceGame/Public/SpaceAnimGymShowcase.h",
    "Source/SpaceGame/Private/SpaceAnimGymShowcase.cpp",
}


def _collect_uasset_stems(root_dir: Path) -> set[str]:
    stems: set[str] = set()
    if not root_dir.is_dir():
        return stems
    for dp, _dn, fn in os.walk(root_dir):
        for name in fn:
            if name.endswith(".uasset"):
                stems.add(name[:-7])
    return stems


def _count_uassets(root_dir: Path) -> int:
    total = 0
    if not root_dir.is_dir():
        return 0
    for _dp, _dn, fn in os.walk(root_dir):
        total += sum(1 for name in fn if name.endswith(".uasset"))
    return total


def _strip_cpp_comments(src: str) -> str:
    # Remove /* ... */ block comments and // ... line comments while preserving line count.
    def _blank_block(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    no_block = re.sub(r"/\*.*?\*/", _blank_block, src, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", no_block)


def _game_path_exists_on_disk(game_path: str) -> bool:
    pkg = game_path.split(".")[0]
    rel = pkg[len("/Game/") :]
    if pkg.endswith("/"):
        return (CONTENT_ROOT / rel).is_dir()
    return (CONTENT_ROOT / (rel + ".uasset")).is_file() or (CONTENT_ROOT / rel).is_dir()


def _comes_with_the_asset_package(game_path: str) -> bool:
    # Captured clips are never in the repository: an import script makes them for the package. Only while their folder is not installed here at all is the
    # script's word taken for them; once it is, every clip in it must be there.
    folder = "/Game/Animation/MetaHuman/Retargeted/Acts"
    if not (game_path + "/").startswith(folder + "/") or (CONTENT_ROOT / folder[len("/Game/"):]).is_dir():
        return False
    name = game_path.split(".")[0][len(folder) + 1:]
    scripts = [(REPO_ROOT / "Tools" / "unreal" / f).read_text(encoding="utf-8") for f in ("import_acts.py", "import_performances.py")]
    return any(folder in s and (not name or f"/{name}\"" in s) for s in scripts)


class TestAiLivingCombatShipWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mh_retargeted_stems = _collect_uasset_stems(RETARGETED_ROOT)
        cls.mannequin_stems = _collect_uasset_stems(MANNEQUIN_ANIMS_ROOT)
        cls.anim_inst_h = (SOURCE_ROOT / "Public" / "SpaceAnimInstance.h").read_text(encoding="utf-8")
        cls.anim_inst_cpp = (SOURCE_ROOT / "Private" / "SpaceAnimInstance.cpp").read_text(encoding="utf-8")
        cls.npc_mind_cpp = (SOURCE_ROOT / "Private" / "SpaceNpcMind.cpp").read_text(encoding="utf-8")
        cls.npc_life_cpp = (SOURCE_ROOT / "Private" / "SpaceNpcLife.cpp").read_text(encoding="utf-8")
        cls.site_cpp = (SOURCE_ROOT / "Private" / "SpaceSite.cpp").read_text(encoding="utf-8")
        cls.ship_cpp = (SOURCE_ROOT / "Private" / "SpaceShip.cpp").read_text(encoding="utf-8")
        cls.aboard_cpp = (SOURCE_ROOT / "Private" / "SpaceAboard.cpp").read_text(encoding="utf-8")
        cls.character_cpp = (SOURCE_ROOT / "Private" / "SpaceCharacter.cpp").read_text(encoding="utf-8")
        cls.living_showcase_cpp = (SOURCE_ROOT / "Private" / "SpaceNpcLivingShowcase.cpp").read_text(encoding="utf-8")

    # -------------------------------------------------------------------------
    # 1. Verified GASP + Lyra Library & Zero Broken Paths / Zero Kimodo
    # -------------------------------------------------------------------------

    def test_verified_gasp_lyra_retargeted_clip_count(self) -> None:
        total_retargeted = _count_uassets(RETARGETED_ROOT)
        self.assertGreaterEqual(
            total_retargeted,
            995,
            f"Expected >= 995 verified Epic GASP + Lyra retargeted clips under {RETARGETED_ROOT}, found {total_retargeted}",
        )

    def test_all_11_canonical_pose_search_databases_exist(self) -> None:
        db_paths = re.findall(r'TEXT\("(/Game/Animation/GASP/Databases/PSD_[A-Za-z0-9_]+)"\)', self.anim_inst_cpp)
        unique_dbs = sorted(set(db_paths))
        self.assertEqual(len(unique_dbs), 11, f"Expected 11 canonical PSD_* databases, found {unique_dbs}")
        for db_path in unique_dbs:
            self.assertTrue(_game_path_exists_on_disk(db_path), f"Missing PoseSearchDatabase asset on disk: {db_path}")

    def test_zero_broken_animation_paths_in_live_cpp(self) -> None:
        missing: list[str] = []
        for root, _dirs, files in os.walk(SOURCE_ROOT):
            for fname in sorted(files):
                if not (fname.endswith(".cpp") or fname.endswith(".h")):
                    continue
                full_path = Path(root) / fname
                rel_path = full_path.relative_to(REPO_ROOT).as_posix()
                if rel_path in KIMODO_EXEMPT_FILES:
                    continue
                # Skip editor-only generator tools & tests that construct synthetic paths.
                if "/Tests/" in rel_path or fname == "SpaceAnimEditorTools.cpp":
                    continue
                code_only = _strip_cpp_comments(full_path.read_text(encoding="utf-8", errors="ignore"))
                for lineno, line in enumerate(code_only.splitlines(), 1):
                    for match in ANIM_PATH_RE.finditer(line):
                        gp = match.group(0)
                        if not gp.startswith(ANIM_PATH_PREFIXES):
                            continue
                        # Ignore pure directory prefixes ending in '_' used in dynamic Printf templates (none expected in live code).
                        if gp.endswith("_"):
                            continue
                        if not (_game_path_exists_on_disk(gp) or _comes_with_the_asset_package(gp)):
                            missing.append(f"{rel_path}:L{lineno}: {gp}")
        self.assertEqual(missing, [], "Broken animation asset paths in live C++:\n" + "\n".join(missing))

    def test_zero_kimodo_references_in_gameplay_ai_cpp(self) -> None:
        violations: list[str] = []
        for root, _dirs, files in os.walk(SOURCE_ROOT):
            for fname in sorted(files):
                if not (fname.endswith(".cpp") or fname.endswith(".h")):
                    continue
                full_path = Path(root) / fname
                rel_path = full_path.relative_to(REPO_ROOT).as_posix()
                if rel_path in KIMODO_EXEMPT_FILES:
                    continue
                text = full_path.read_text(encoding="utf-8", errors="ignore")
                for lineno, line in enumerate(text.splitlines(), 1):
                    if "kimodo" in line.lower():
                        violations.append(f"{rel_path}:L{lineno}: {line.strip()}")
        self.assertEqual(violations, [], "Kimodo references found in live gameplay/AI C++:\n" + "\n".join(violations))

    def test_prop_interaction_registry_contextual_anims_all_exist(self) -> None:
        self.assertTrue(SMART_OBJECTS_JSON.is_file(), f"Missing {SMART_OBJECTS_JSON}")
        data = json.loads(SMART_OBJECTS_JSON.read_text(encoding="utf-8"))
        paths: set[str] = set()

        def _walk(obj: object) -> None:
            if isinstance(obj, dict):
                for val in obj.values():
                    _walk(val)
            elif isinstance(obj, list):
                for item in obj:
                    _walk(item)
            elif isinstance(obj, str) and obj.startswith(ANIM_PATH_PREFIXES):
                paths.add(obj)

        _walk(data)
        self.assertGreaterEqual(len(paths), 17, "Expected >= 17 contextual animation assets in prop_interaction_registry.json")
        missing = [p for p in sorted(paths) if not _game_path_exists_on_disk(p)]
        self.assertEqual(missing, [], f"Missing SmartObject contextual anim assets on disk: {missing}")

    # -------------------------------------------------------------------------
    # 2. Domain 1 — City Living AI Coverage
    # -------------------------------------------------------------------------

    def test_city_living_clip_and_hook_coverage(self) -> None:
        required_city_clips = [
            "MH_M_Relaxed_Stand_Idle_Loop",
            "MH_M_Relaxed_Walk_Loop_F",
            "MH_M_Relaxed_Walk_Loop_B",
            "MH_M_Neutral_Run_Loop_F",
            "MH_M_interaction_bench_idle_loop",
            "MH_int_sit_bench_sit_idle_loop",
            "MH_int_sit_bench_sit_convo_L",
            "MH_int_sit_bench_sit_convo_R",
            "MH_int_sit_bench_sit_idle_twitch_v1",
            "MH_LookAtPOI_test_relaxed_gesture_agree_v2",
            "MH_LookAtPOI_test_relaxed_gesture_disagree_v2",
            "MH_LookAtPOI_test_relaxed_gesture_come_on_in",
            "MH_M_Relaxed_Stand_Idle_Break_v01",
            "MH_MM_Unarmed_IdleBreak_Scan",
        ]
        for clip in required_city_clips:
            self.assertIn(clip, self.mh_retargeted_stems, f"Missing City Living retargeted clip on disk: {clip}")
            self.assertIn(clip, self.anim_inst_cpp, f"City Living clip not bound in SpaceAnimInstance.cpp: {clip}")

        # Foot-lock IK, turn-in-place trajectory, and living director hooks must be wired.
        self.assertIn("ApplyUniversalFootLockIK", self.anim_inst_cpp)
        self.assertIn("BuildTangentTrajectory", self.anim_inst_cpp)
        self.assertIn("FacingYawDeltaRad", self.anim_inst_cpp)
        self.assertIn("ApplyLivingDirectorToAnimBridge", self.npc_mind_cpp)
        self.assertIn("ApplyLivingDirectorToAnimBridge", self.npc_life_cpp)
        self.assertIn("/Game/Animation/Contextual/CA_stand_crate_pickup_drop", self.living_showcase_cpp)
        self.assertNotIn("/Game/Animation/Contextual/CA_Crate_PickupDrop\"", self.living_showcase_cpp)

    # -------------------------------------------------------------------------
    # 3. Domain 2 — Tactical Combat AI Coverage (including Division Cover + Death)
    # -------------------------------------------------------------------------

    def test_tactical_combat_clip_coverage_rifle_pistol_hitreact_death(self) -> None:
        required_combat_clips = [
            # Rifle
            "MH_MM_Rifle_Idle_ADS",
            "MH_MM_Rifle_Idle_Hipfire",
            "MH_MM_Rifle_Crouch_Idle",
            "MH_MM_Rifle_Walk_Fwd",
            "MH_MM_Rifle_Jog_Fwd",
            "MH_MM_Rifle_Fire",
            "MH_MM_Rifle_DryFire",
            "MH_MM_Rifle_Reload",
            "MH_MM_Rifle_Equip",
            # Pistol
            "MH_MM_Pistol_Idle_ADS",
            "MH_MM_Pistol_Idle_Hipfire",
            "MH_MM_Pistol_Crouch_Idle",
            "MH_MM_Pistol_Walk_Fwd",
            "MH_MM_Pistol_Jog_Fwd",
            "MH_MM_Pistol_Fire",
            "MH_MM_Pistol_DryFire",
            "MH_MM_Pistol_Reload",
            "MH_MM_Pistol_Equip",
            # Directional HitReacts (4 quadrants)
            "MH_MM_HitReact_Front_Lgt_01",
            "MH_MM_HitReact_Front_Hvy_01",
            "MH_MM_HitReact_Back_Lgt_01",
            "MH_MM_HitReact_Left_Lgt_01",
            "MH_MM_HitReact_Right_Lgt_01",
            # Directional Deaths (all 6 retargeted Lyra clips)
            "MH_MM_Death_Front_01",
            "MH_MM_Death_Front_02",
            "MH_MM_Death_Front_03",
            "MH_MM_Death_Back_01",
            "MH_MM_Death_Left_01",
            "MH_MM_Death_Right_01",
        ]
        for clip in required_combat_clips:
            self.assertIn(clip, self.mh_retargeted_stems, f"Missing Combat retargeted clip on disk: {clip}")

        # Verify all 6 Death clips are explicitly bound in SpaceAnimInstance.cpp and have legacy Mannequin equivalents.
        for death_clip in (
            "MH_MM_Death_Front_01",
            "MH_MM_Death_Front_02",
            "MH_MM_Death_Front_03",
            "MH_MM_Death_Back_01",
            "MH_MM_Death_Left_01",
            "MH_MM_Death_Right_01",
        ):
            self.assertIn(death_clip, self.anim_inst_cpp, f"Death clip not bound in SpaceAnimInstance.cpp: {death_clip}")
            legacy_name = death_clip[3:]
            self.assertIn(legacy_name, self.mannequin_stems, f"Missing Mannequin death fallback: {legacy_name}")

        # Verify live Combat AI hooks in SpaceNpcMind.cpp and SpaceSite.cpp.
        self.assertIn("Pose->SetDivisionCoverSnapshot(", self.npc_mind_cpp)
        self.assertIn("Pose->bPlayingReload =", self.npc_mind_cpp)
        self.assertIn("Pose->bPlayingEquip =", self.npc_mind_cpp)
        self.assertIn("Pose->bPlayingUnequip =", self.npc_mind_cpp)
        self.assertIn("Pose->HitReactPulseId =", self.npc_mind_cpp)
        self.assertIn("RecoilPulseId", self.npc_mind_cpp)
        self.assertIn("Pose->bIsDead = true;", self.site_cpp)
        self.assertIn("Pose->HasDeathMocapClip()", self.site_cpp)
        self.assertIn("ESpacePoseBranch::Death", self.anim_inst_cpp)
        self.assertIn("BpDeathClipName", self.anim_inst_h)

    # -------------------------------------------------------------------------
    # 4. Domain 3 — Ship Crew & Flight AI Ergonomic Wiring
    # -------------------------------------------------------------------------

    def test_ship_crew_and_flight_ergonomic_wiring(self) -> None:
        # ASpaceShip::SyncSeatedCrewAnimBridge must evaluate FSpaceShipErgonomicSolver & push SetShipErgonomicPose.
        self.assertIn("FSpaceShipErgonomicSolver", self.ship_cpp)
        self.assertIn("InAnim->SetShipErgonomicPose(", self.ship_cpp)
        self.assertIn("ESpaceShipStationAnimMode::PilotHotas", self.ship_cpp)
        self.assertIn("ESpaceShipStationAnimMode::TurretGunnerConsole", self.ship_cpp)
        self.assertIn("ESpaceShipStationAnimMode::CopilotMfdOps", self.ship_cpp)

        # ASpaceNpc::Tick aboard ship must retire SitAstride for MetaHumans, support BunkSleep, and route seated crew.
        self.assertIn("ESpaceShipStationAnimMode::BunkSleep", self.site_cpp)
        self.assertIn("Berth->SyncSeatedCrewAnimBridge(", self.site_cpp)
        self.assertIn("if (bIsMetaHumanBody)", self.site_cpp)

        # ASpaceGameMode::TickCompany must drive EngineeringStandConsole and clear ergonomic pose when walking.
        self.assertIn("ESpaceShipStationAnimMode::EngineeringStandConsole", self.aboard_cpp)
        self.assertIn("AnimInst->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget())", self.aboard_cpp)

        # Unseat / disembark paths must cleanly clear ship ergonomic IK.
        self.assertIn("AnimInst->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget())", self.character_cpp)
        self.assertIn("Pose->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget())", self.npc_mind_cpp)


if __name__ == "__main__":
    unittest.main()
