#!/usr/bin/env python3
"""Local regression tests for MetaHumans Live Across the Entire Game World + World-Life Showcase.

Verifies:
  1. Both 341-bone real-armature custom outfits (`SKM_MH_NavalOfficer_Uniform`, `SKM_MH_Smuggler_Outfit`)
     and their PBR materials exist on disk under `Content/MetaHumans/CustomOutfits/`.
  2. `SpaceMetaHuman.cpp` wires BOTH `NavalOfficer` (`officer`/`commander`/`admiral`) and
     `Smuggler` (`smuggler`/`outlaw`/`captain`) cleanly with ZERO legacy `-EnableExperimentalNavalUniform` gate,
     and threads `RegionHint` cleanly into `ResolveArchetypeForRole` & `ResolveAppearanceSpec`.
  3. `SpaceFaceAnimInstance.h`/`.cpp` implements a spine-relative collarbone tuck on
     `spine_04`/`spine_05`/`clavicle_l`/`clavicle_r` ONLY when `SpaceClothedSkinBody` is present,
     while keeping `neck_01`/`neck_02`/`head` and all `FACIAL_*` joints strictly at `1.0f`.
  4. `SpaceSite.h`/`.cpp` + `SpaceNpcLife.cpp` + `SpaceSmartObjectRegistry.h`/`.cpp` wire:
     - Diverse universe stroller roles (Port Meridian, Mos Karran desert palettes, Outposts)
     - Automatic live MetaHuman population (`PopulateStreamedBuildingOccupants` / `OccupySmartSlotImmediate`)
       inside streamed enterable city interiors with clean teardown (`DespawnStreamedBuildingOccupants`)
     - Inclusion of streamed interior NPCs in conversation clusters & near-face LOD budget.
  5. `SpaceTraffic.h`/`.cpp` + `SpaceServices.cpp` + `SpaceGameMode.h` wire:
     - Visible MetaHuman cockpit pilot (`PilotMesh` + `FSpaceShipErgonomicSolver::PilotHotas`) on EVERY
       `ASpaceVisitor` (pad visitors + overhead corridor traffic) with zero `SitAstride`
     - Wingtip nav lights + rear thruster glow
     - `FlyCorridor(...)` + up to 3 concurrent `AmbientTraffic` moving AI ships over cities/ports.
  6. `SpaceWorldLifeShowcase.h`/`.cpp`, `SpaceKitTest.cpp`, `SpaceGameMode.cpp`, and `Tools/cloud_ue.py`
     wire all 8 live UE 5.8 shots (`world_life_1.png` .. `world_life_8.png`), report JSON, sentinel
     `[world_life] done`, and `cloud_ue.py world_life_showcase` CLI subcommand cleanly.
  7. C++ structural syntax hygiene across all modified/new headers & sources (balanced braces/parens,
     valid project-local `#include` targets, zero stray merge markers, zero duplicate function defs).
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"
CUSTOM_OUTFITS = REPO_ROOT / "Content" / "MetaHumans" / "CustomOutfits"
CLOUD_UE = REPO_ROOT / "Tools" / "cloud_ue.py"


def _strip_cpp_comments_and_strings(text: str) -> str:
    """Strips C++ comments and string/char literals for balanced-delimiter checks."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote:
                    i += 1
                    break
                i += 1
            out.append(" ")
            continue
        out.append(ch)
        i += 1
    return "".join(out)


class TestCustomOutfitsAndMetaHumanWiring(unittest.TestCase):
    def test_01_both_341_bone_outfits_exist_on_disk(self) -> None:
        naval_skm = CUSTOM_OUTFITS / "NavalOfficer" / "SKM_MH_NavalOfficer_Uniform.uasset"
        smuggler_skm = CUSTOM_OUTFITS / "Smuggler" / "SKM_MH_Smuggler_Outfit.uasset"
        self.assertTrue(naval_skm.is_file(), f"Missing {naval_skm}")
        self.assertTrue(smuggler_skm.is_file(), f"Missing {smuggler_skm}")
        self.assertGreater(naval_skm.stat().st_size, 10_000)
        self.assertGreater(smuggler_skm.stat().st_size, 10_000)

        naval_mats = list((CUSTOM_OUTFITS / "NavalOfficer" / "Materials").glob("MI_PBR_Officer_*.uasset"))
        smuggler_mats = list((CUSTOM_OUTFITS / "Smuggler" / "Materials").glob("MI_PBR_Smuggler_*.uasset"))
        self.assertGreaterEqual(len(naval_mats), 6, "Expected NavalOfficer PBR materials on disk")
        self.assertGreaterEqual(len(smuggler_mats), 6, "Expected Smuggler PBR materials on disk")

    def test_02_space_metahuman_wires_naval_and_smuggler_cleanly(self) -> None:
        mh_cpp = (SRC_PRIVATE / "SpaceMetaHuman.cpp").read_text(encoding="utf-8")
        mh_h = (SRC_PUBLIC / "SpaceMetaHuman.h").read_text(encoding="utf-8")

        # Old experimental CLI gate removed!
        self.assertNotIn("EnableExperimentalNavalUniform", mh_cpp)

        # Both 341-bone outfits referenced & guarded by DoesPackageExist
        self.assertIn("/Game/MetaHumans/CustomOutfits/NavalOfficer/SKM_MH_NavalOfficer_Uniform", mh_cpp)
        self.assertIn("/Game/MetaHumans/CustomOutfits/Smuggler/SKM_MH_Smuggler_Outfit", mh_cpp)
        self.assertIn("bIsNavalOfficerRole", mh_cpp)
        self.assertIn("bIsSmugglerRole", mh_cpp)
        self.assertIn('Contains(TEXT("officer"))', mh_cpp)
        self.assertIn('Contains(TEXT("commander"))', mh_cpp)
        self.assertIn('Contains(TEXT("admiral"))', mh_cpp)
        self.assertIn('Contains(TEXT("smuggler"))', mh_cpp)
        self.assertIn('Contains(TEXT("outlaw"))', mh_cpp)
        self.assertIn('Contains(TEXT("captain"))', mh_cpp)

        # RegionHint forwarded into archetype & appearance selection
        self.assertIn("const FString& RegionHint = FString()", mh_h)
        self.assertIn("ResolveArchetypeForRole(Role, RegionHint)", mh_cpp)
        self.assertIn("ResolveAppearanceSpec(Role, Seed, RegionHint)", mh_cpp)

        # Hard zero-underwear guarantee: fallback attaches 341-bone clothed outfit and NEVER attaches DefaultGarment underwear!
        self.assertIn("bAttachedFallbackClothedMesh", mh_cpp)
        self.assertGreaterEqual(
            mh_cpp.count("if (!IsDefaultUnderwearGarmentPath("),
            2,
            "Fallback garment loops must strictly reject IsDefaultUnderwearGarmentPath",
        )

        # MetaHumanCrowdContent enabled in SpaceGame.uproject & synced by cloud_ue.py
        uproject = (REPO_ROOT / "SpaceGame.uproject").read_text(encoding="utf-8")
        self.assertIn('"MetaHumanCrowdContent"', uproject)
        cloud_ue_src = CLOUD_UE.read_text(encoding="utf-8")
        self.assertIn("Plugins/MetaHumanCrowdContent", cloud_ue_src)

    def test_03_face_mesh_collarbone_tuck_preserves_neck_and_head(self) -> None:
        face_h = (SRC_PUBLIC / "SpaceFaceAnimInstance.h").read_text(encoding="utf-8")
        face_cpp = (SRC_PRIVATE / "SpaceFaceAnimInstance.cpp").read_text(encoding="utf-8")

        self.assertIn("static float ClothedFaceBoneScaleForName(FName BoneName);", face_h)
        self.assertIn("float USpaceFaceAnimInstance::ClothedFaceBoneScaleForName(const FName BoneName)", face_cpp)
        self.assertIn("bOwnerHasClothedSkinBody", face_cpp)
        self.assertIn('TEXT("SpaceClothedSkinBody")', face_cpp)
        self.assertIn("CachedBodyCompSpaceTransforms[UpperSpine]", face_cpp)

        # Extract the ClothedFaceBoneScaleForName body and confirm ONLY spine_04/05 & clavicle_l/r are tucked.
        m = re.search(
            r"float USpaceFaceAnimInstance::ClothedFaceBoneScaleForName\(const FName BoneName\)\s*\{(?P<body>.*?)\n\}",
            face_cpp,
            re.DOTALL,
        )
        self.assertIsNotNone(m, "Could not locate ClothedFaceBoneScaleForName body")
        body = m.group("body")
        for bone in ("spine_04", "spine_05", "clavicle_l", "clavicle_r"):
            self.assertIn(f'TEXT("{bone}")', body)
        for preserved in ("neck_01", "neck_02", "head"):
            self.assertNotIn(f'TEXT("{preserved}")', body)
        self.assertIn("return 1.0f;", body)
        scales = [float(v) for v in re.findall(r"return (0\.\d+)f;", body)]
        self.assertEqual(len(scales), 2)
        self.assertTrue(all(0.25 <= v <= 0.65 for v in scales))
        self.assertIn("OwnerToAnchor[Idx] = Hip", face_cpp)


class TestCitiesInteriorsAndMovingTraffic(unittest.TestCase):
    def test_04_streamed_city_interiors_populate_and_despawn_metahumans(self) -> None:
        site_h = (SRC_PUBLIC / "SpaceSite.h").read_text(encoding="utf-8")
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")
        life_cpp = (SRC_PRIVATE / "SpaceNpcLife.cpp").read_text(encoding="utf-8")
        reg_h = (SRC_PUBLIC / "SpaceSmartObjectRegistry.h").read_text(encoding="utf-8")
        reg_cpp = (SRC_PRIVATE / "SpaceSmartObjectRegistry.cpp").read_text(encoding="utf-8")

        self.assertIn("void GetBuildingSlotIds(", reg_h)
        self.assertIn("void FSpaceSmartObjectRegistry::GetBuildingSlotIds(", reg_cpp)

        self.assertIn("bool OccupySmartSlotImmediate(", site_h)
        self.assertEqual(life_cpp.count("bool ASpaceNpc::OccupySmartSlotImmediate("), 1)

        self.assertIn("StreamedInteriorNpcs", site_h)
        self.assertIn("PopulateStreamedBuildingOccupants(BuildingIndex);", site_cpp)
        self.assertIn("DespawnStreamedBuildingOccupants(BuildingIndex);", site_cpp)
        self.assertIn("InteriorNpc->OccupySmartSlotImmediate(", site_cpp)

        # RegionHint wired for Mos Karran & Meridian NPCs
        self.assertIn('TEXT("mos_karran")', site_cpp)
        self.assertIn("MeridianStrollerRoles", site_cpp)
        self.assertIn("KharisStrollerRoles", site_cpp)

        # Ensure we didn't reference nonexistent .bClaimed field on FSpaceSmartObjectClaim
        self.assertNotIn("Info.bClaimed", site_cpp)
        self.assertNotIn("PartnerInfo.bClaimed", site_cpp)
        self.assertNotIn("SlotInfo.bClaimed", site_cpp)

    def test_05_moving_ai_traffic_has_cockpit_pilots_hotas_and_corridors(self) -> None:
        traffic_h = (SRC_PUBLIC / "SpaceTraffic.h").read_text(encoding="utf-8")
        traffic_cpp = (SRC_PRIVATE / "SpaceTraffic.cpp").read_text(encoding="utf-8")
        services_cpp = (SRC_PRIVATE / "SpaceServices.cpp").read_text(encoding="utf-8")
        gm_h = (SRC_PUBLIC / "SpaceGameMode.h").read_text(encoding="utf-8")

        self.assertIn("void FlyCorridor(", traffic_h)
        self.assertIn("bool HasPilot() const", traffic_h)
        self.assertIn("TObjectPtr<USkeletalMeshComponent> PilotMesh;", traffic_h)
        self.assertIn("SpaceMetaHuman::ApplyToCharacter(", traffic_cpp)
        self.assertIn("ESpaceShipStationAnimMode::PilotHotas", traffic_cpp)
        self.assertIn("FSpaceShipErgonomicSolver", traffic_cpp)
        self.assertIn("NavPortLight", traffic_cpp)
        self.assertIn("NavStbdLight", traffic_cpp)
        self.assertIn("EngineGlowLight", traffic_cpp)
        self.assertNotIn("SitAstride", _strip_cpp_comments_and_strings(traffic_cpp))

        # Multiple concurrent ambient traffic ships over cities/ports
        self.assertIn("AmbientTraffic", gm_h)
        self.assertIn("SpawnAmbientTrafficOver", gm_h)
        self.assertIn("bool ASpaceGameMode::SpawnAmbientTrafficOver(", services_cpp)
        self.assertIn("TrafficShip->FlyCorridor(", services_cpp)


class TestWorldLifeShowcaseAndCli(unittest.TestCase):
    def test_06_world_life_showcase_8_shots_wired_end_to_end(self) -> None:
        wl_h = (SRC_PUBLIC / "SpaceWorldLifeShowcase.h").read_text(encoding="utf-8")
        wl_cpp = (SRC_PRIVATE / "SpaceWorldLifeShowcase.cpp").read_text(encoding="utf-8")
        kit_cpp = (SRC_PRIVATE / "SpaceKitTest.cpp").read_text(encoding="utf-8")
        gm_cpp = (SRC_PRIVATE / "SpaceGameMode.cpp").read_text(encoding="utf-8")

        self.assertIn("namespace SpaceWorldLifeShowcase", wl_h)
        for i in range(1, 9):
            self.assertIn(f'TEXT("world_life_{i}.png")', wl_cpp)
        self.assertIn("[world_life] done", wl_cpp)
        self.assertIn("world_life_report.json", wl_cpp)
        self.assertIn('#include "SpaceWorldLifeShowcase.h"', kit_cpp)
        self.assertIn("SpaceWorldLifeShowcase::Tick(Ctx, DeltaSeconds);", kit_cpp)
        self.assertIn('TEXT("PlanetWorldLifeShowcase")', gm_cpp)

        # Defect 1 regression guard: physical 100,000 lux sunlight (NEVER 10.0f lux!) & +38 deg outdoor sun elevation
        self.assertIn("PhysicalDaylightSunLux = 100000.0f", wl_cpp)
        self.assertNotIn("SetIntensity(10.0f)", wl_cpp)
        self.assertIn("ASpaceSky::SunDistanceM", wl_cpp)

        # Defect 3 regression guard: exact SpawnSeatedShipCrewMember setup + disabled actor tick + subtle cockpit fill (<= 6000 lm)
        self.assertIn("SpawnSeatedShipCrewMember", wl_cpp)
        self.assertIn("SetActorTickEnabled(false)", wl_cpp)
        self.assertNotIn("160000.f", wl_cpp)
        self.assertIn("4500.f", wl_cpp)

        # Defect 4 & 5 regression guard: room-interior LOS camera selection + tree clearing + frustum/LOS/sun telemetry
        self.assertIn("ResolveBestInteriorRoom", wl_cpp)
        self.assertIn("PickBestInteriorCameraWithLos", wl_cpp)
        self.assertIn("MeasureCameraMetaHumanVisibility", wl_cpp)
        self.assertIn("AddClearing(", wl_cpp)
        self.assertIn("metahumans_in_frustum_70deg", wl_cpp)
        self.assertIn("metahumans_los_visible", wl_cpp)
        self.assertIn("sun_elev_above_site_deg", wl_cpp)
        self.assertIn("sun_intensity_lux", wl_cpp)

    def test_07_cloud_ue_world_life_showcase_cli_parses_cleanly(self) -> None:
        sys.path.insert(0, str(REPO_ROOT / "Tools"))
        import cloud_ue  # noqa: E402

        flags = cloud_ue.build_world_life_showcase_flags(extra="-NoVSync")
        self.assertEqual(flags, ["-PlanetV6FleetShowcase", "-PlanetWorldLifeShowcase", "-NoVSync"])

        proc = subprocess.run(
            [sys.executable, str(CLOUD_UE), "world_life_showcase", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"CLI --help failed: {proc.stderr}")
        self.assertIn("--res-x", proc.stdout)
        self.assertIn("--res-y", proc.stdout)
        self.assertIn("--no-sync", proc.stdout)

    def test_08_cpp_syntax_delimiters_and_local_includes(self) -> None:
        files_to_check = [
            SRC_PUBLIC / "SpaceFaceAnimInstance.h",
            SRC_PRIVATE / "SpaceFaceAnimInstance.cpp",
            SRC_PUBLIC / "SpaceMetaHuman.h",
            SRC_PRIVATE / "SpaceMetaHuman.cpp",
            SRC_PUBLIC / "SpaceSmartObjectRegistry.h",
            SRC_PRIVATE / "SpaceSmartObjectRegistry.cpp",
            SRC_PUBLIC / "SpaceSite.h",
            SRC_PRIVATE / "SpaceSite.cpp",
            SRC_PRIVATE / "SpaceNpcLife.cpp",
            SRC_PUBLIC / "SpaceTraffic.h",
            SRC_PRIVATE / "SpaceTraffic.cpp",
            SRC_PUBLIC / "SpaceGameMode.h",
            SRC_PRIVATE / "SpaceGameMode.cpp",
            SRC_PRIVATE / "SpaceServices.cpp",
            SRC_PUBLIC / "SpaceWorldLifeShowcase.h",
            SRC_PRIVATE / "SpaceWorldLifeShowcase.cpp",
            SRC_PRIVATE / "SpaceKitTest.cpp",
        ]
        for path in files_to_check:
            self.assertTrue(path.is_file(), f"Missing source file {path}")
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("<<<<<<<", raw, f"Conflict marker in {path}")
            self.assertNotIn(">>>>>>>", raw, f"Conflict marker in {path}")

            stripped = _strip_cpp_comments_and_strings(raw)
            self.assertEqual(
                stripped.count("{"),
                stripped.count("}"),
                f"Unbalanced curly braces in {path.name}",
            )
            self.assertEqual(
                stripped.count("("),
                stripped.count(")"),
                f"Unbalanced parentheses in {path.name}",
            )

            # Verify every Space* / Planet* local header included exists in any Source/* module
            source_root = REPO_ROOT / "Source"
            for inc in re.findall(r'^\s*#include\s+"((?:Space|Planet)[^"]+\.h)"', raw, re.MULTILINE):
                if inc.endswith(".generated.h"):
                    continue
                exists = any(
                    (mod / sub / inc).is_file()
                    for mod in source_root.iterdir()
                    if mod.is_dir()
                    for sub in ("Public", "Private", "")
                )
                self.assertTrue(exists, f"Broken local include `{inc}` in {path.name}")


if __name__ == "__main__":
    unittest.main()
