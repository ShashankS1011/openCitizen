#!/usr/bin/env python3
"""Regression tests for MetaHuman NPC spatial grounding, collision, seating, and outfit integrity.

Verifies:
  1. Custom outfit Blender exporters build meshes in armature-local cm space (never 0.01x meter-scale
     under a 0.01-scaled imported UE armature) so SKM_MH_NavalOfficer_Uniform & SKM_MH_Smuggler_Outfit
     never shrink 100x into tiny floor specks.
  2. Exported FBX files (when present) have human full-body Z extent (120..200 cm, NOT 1.5 cm).
  3. SpaceMetaHuman.cpp validates CustomUniform BoxExtent.Z >= 30 cm before hiding BodyMesh under
     ExposedSkinComp, sets AlwaysTickPoseAndRefreshBones + a conservative bounds margin on ChaosCloth and
     CustomUniform components, and skips degenerate grooms without valid Cards or Strands.
  4. SpaceNpcMind.cpp / SpaceNpcLife.cpp / SpaceSite.cpp / SpaceCharacter.cpp / SpaceAnimInstance.cpp
     implement multi-hit walkable grounding with 4-point anti-railing footprint + capsule clearance,
     upright standing capsule locomotion sweep with depenetration pushout, zero wall-teleport unwedge,
     floor-projected seated SmartObject placement, and calibrated floor-cushion pelvis drop.
"""

from __future__ import annotations

import re
import struct
import unittest
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PRIVATE_DIR = REPO_ROOT / "Source" / "SpaceGame" / "Private"
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
OUTFITS_DIR = REPO_ROOT / "SourceAssets" / "generated" / "metahuman_outfits"


def read_fbx_vertex_z_range(fbx_path: Path) -> tuple[float, float]:
    data = fbx_path.read_bytes()
    idx = data.find(b"Vertices")
    if idx < 0:
        raise AssertionError(f"No Vertices array found in {fbx_path}")
    p = idx + len(b"Vertices")
    arr_len, enc, comp_len = struct.unpack("<III", data[p + 1 : p + 13])
    raw = data[p + 13 : p + 13 + comp_len]
    if enc == 1:
        raw = zlib.decompress(raw)
    vals = struct.unpack(f"<{arr_len}d", raw)
    zs = vals[2::3]
    return float(min(zs)), float(max(zs))


class TestNpcSpatialAndOutfitIntegrity(unittest.TestCase):
    def test_blender_outfit_exporters_use_armature_local_cm_scale(self) -> None:
        for script_name in ("build_mh_smuggler_outfit.py", "build_mh_naval_officer_uniform.py"):
            src = (BLENDER_DIR / script_name).read_text(encoding="utf-8")
            self.assertIn(
                'pelvis_bone = arm_obj.data.bones.get("pelvis")',
                src,
                f"{script_name} must detect cm-space MetaHuman bones and export in matching cm scale",
            )
            self.assertIn("arm_local_scale = 100.0 if (pelvis_bone is None or pelvis_bone.head_local.z > 10.0) else 1.0", src)
            self.assertIn("scale_factor=arm_local_scale", src)

    def test_exported_custom_outfit_fbx_vertex_bounds_are_human_centimeter_scale(self) -> None:
        for rel in (
            "smuggler/SKM_MH_Smuggler_Outfit.fbx",
            "naval_officer/SKM_MH_NavalOfficer_Uniform.fbx",
        ):
            fbx_path = OUTFITS_DIR / rel
            self.assertTrue(fbx_path.is_file(), f"Missing exported custom outfit FBX: {fbx_path}")
            min_z, max_z = read_fbx_vertex_z_range(fbx_path)
            self.assertGreaterEqual(min_z, -5.0, f"{rel} sole min_z too low: {min_z}")
            self.assertLessEqual(min_z, 5.0, f"{rel} sole min_z floating: {min_z}")
            self.assertGreaterEqual(
                max_z,
                120.0,
                f"{rel} max_z={max_z:.2f} cm is 100x too small (meter-vs-cm armature bug!)",
            )
            self.assertLessEqual(max_z, 200.0, f"{rel} max_z={max_z:.2f} cm exceeds human scale")

    def test_metahuman_outfit_bounds_guard_and_cloth_tick_safety(self) -> None:
        src = (PRIVATE_DIR / "SpaceMetaHuman.cpp").read_text(encoding="utf-8")
        self.assertIn("AttachValidatedCustomUniform", src)
        self.assertIn("HalfZ < 30.0", src)
        self.assertIn("ClothComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones", src)
        # Guard against both cropped cuffs and very large virtual shadow bounds.
        for part in ("ClothComp", "UniformComp"):
            match = re.search(rf"{part}->SetBoundsScale\(FMath::Max\(BodyMesh->BoundsScale, ([0-9.]+)f\)\)", src)
            self.assertIsNotNone(match)
            self.assertGreaterEqual(float(match.group(1)), 1.1)
            self.assertLessEqual(float(match.group(1)), 1.5)
        self.assertIn("if (!bHasValidCards && !bHasUsableStrands)", src)

    def test_npc_grounding_and_wall_clip_guards(self) -> None:
        mind = (PRIVATE_DIR / "SpaceNpcMind.cpp").read_text(encoding="utf-8")
        self.assertIn("LineTraceMultiByChannel", mind)
        self.assertIn("HasWalkableFootprint", mind)
        self.assertIn("OverlapBlockingTestByChannel", mind)
        # Everybody fits a 24 cm capsule; only somebody working up close (at a counter, a wall) may stand with 17.
        self.assertIn("FCollisionShape::MakeCapsule(bUpClose ? 17.f : 24.f, 60.f)", mind)
        self.assertIn("if (Hit.bStartPenetrating)", mind)
        self.assertIn("NearCm > 6500.0", mind)
        self.assertIn("NpcUnwedge", mind)
        self.assertIn("SeatFloorProjected", mind)
        self.assertIn("const double EffectiveDown = bIsMetaHumanBody ? 0.0 : Down;", mind)

    def test_seated_smart_object_and_anim_calibration(self) -> None:
        life = (PRIVATE_DIR / "SpaceNpcLife.cpp").read_text(encoding="utf-8")
        self.assertIn("Sitting = ActiveSmartClaim.bHasSeatHip ? 1.0 : 0.0;", life)
        self.assertIn("NpcSmartSlotClear", life)
        self.assertIn("NpcSmartClaimClear", life)

        char_src = (PRIVATE_DIR / "SpaceCharacter.cpp").read_text(encoding="utf-8")
        self.assertIn("const FVector SeatFloorCm = ActivePlayerSmartClaim.SeatHipWorldCm - UpCm * HipAboveFloorCm;", char_src)

        anim = (PRIVATE_DIR / "SpaceAnimInstance.cpp").read_text(encoding="utf-8")
        self.assertIn("TargetSeatedPelvisZCm", anim)
        self.assertIn("bHasTargetSeatedPelvisZ", anim)
        self.assertIn("bIsFloorCushionSlot", anim)

        mh = (PRIVATE_DIR / "SpaceMetaHuman.cpp").read_text(encoding="utf-8")
        self.assertIn("space.NpcSingleArchetype", mh)
        self.assertIn("crowd_average_male_01", mh)

    def test_site_spawn_validation_and_scale_before_place(self) -> None:
        site = (PRIVATE_DIR / "SpaceSite.cpp").read_text(encoding="utf-8")
        self.assertIn("ValidateAndSnapSpawnFloor", site)
        self.assertIn("SiteClearWay", site)
        self.assertIn("const double HalfHeightScaled = 90.0 * FMath::Max(GetActorScale3D().Z, 0.5);", site)
        # Ensure SetActorScale3D precedes Place(FloorCm, InFacing) inside ASpaceNpc::Stand
        stand_idx = site.find("void ASpaceNpc::Stand(")
        self.assertGreater(stand_idx, 0)
        stand_body = site[stand_idx : stand_idx + 2600]
        scale_pos = stand_body.find("SetActorScale3D(")
        place_pos = stand_body.find("Place(FloorCm, InFacing)")
        self.assertGreater(scale_pos, 0)
        self.assertGreater(place_pos, scale_pos, "SetActorScale3D must run BEFORE Place() so feet sit at exact 0 cm")

    def test_world_life_showcase_emits_spatial_and_outfit_audit_fields(self) -> None:
        wl = (PRIVATE_DIR / "SpaceWorldLifeShowcase.cpp").read_text(encoding="utf-8")
        self.assertIn("AuditVisibleNpcSpatialAndOutfitIntegrity", wl)
        for field in (
            '"total_floating_npcs"',
            '"total_wall_clip_npcs"',
            '"total_outfit_dropout_npcs"',
            '"floating_npcs"',
            '"wall_clip_npcs"',
            '"outfit_dropout_npcs"',
        ):
            self.assertIn(field, wl)


if __name__ == "__main__":
    unittest.main()
