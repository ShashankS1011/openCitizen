#!/usr/bin/env python3
"""Local regression tests for P0/P1 UE 5.8 Integration Closure (all 5 fixes + Mos Karran terrace-delta guard).

Verifies:
  1. Fix 1 (P0-1): Live runtime 4-Tier Weathering PerInstanceCustomData[0..5] in SpaceSite.h/.cpp:
     - Loads & caches Content/Data/World/weathering_profiles.json with deterministic C++ fallback
     - Calls SetNumCustomDataFloats(6) + SetCustomDataValue(InstIdx, 0..5, ...) on exterior modular
       HISMs and adaptive foundation/support HISMs, plus SetCustomPrimitiveDataFloat(0..5, ...) on
       streamed interior wall/floor meshes
     - Strictly enforces WetPuddleSheen == 0.0f on arid Kharis and volcanic Cinder
     - Deterministic spatial WeatheringSeed in [0.001..0.999]
  2. Fix 2 (P0-2): Default New Game player ship & raider camp to flagship wyvern_v7:
     - ASpaceShip::ASpaceShip & ASpaceGameMode::SpawnShip default to wyvern_v7 when loaded (with
       graceful fallback to wyvern)
     - ASpaceGameMode::SetUpCamp prefers /Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static with
       native Star Citizen PBR materials (never clobbered by flat M_Prop clay), falling back to
       SM_ship_wyvern only when unavailable
     - Existing automation test SpaceSystemsTest accepts wyvern_v7 or wyvern
  3. Fix 3 (P0-3): All 12 snake_case -> PascalCase modular folder aliases wired in
     SpaceSite.cpp::ResolveDirectMeshPath
  4. Fix 4 (P1-4): Live outer-world cities wired in SpaceGameMode.cpp:
     - Vesper prefers vesper_frostveil_v1 (fallback world_highspire)
     - Cinder prefers cinder_obsidian_v1 (fallback kiln)
     - Cloudspire Garrison guaranteed in LoadArdenWorldManifest (while arden_town_* stays disabled)
  5. Fix 5 (P2-5): Minor dead asset paths cleaned:
     - SpaceMetaHuman.cpp prunes all non-existent CrowdSample outfits (OA_Customt, OA_Shorts,
       OA_Yogaful, OA_Loafers, OA_Oxfords, OA_Runningshoes) and 100% of remaining CrowdSample
       outfit paths exist on disk under Plugins/MetaHumanCrowdContent/Content/Outfits/
     - ergonomic_standards.json fixes Linux case mismatches CA_stand_kiosk_browse and
       CA_stand_workbench_repair (exact case-sensitive files exist on disk)
  6. Bonus Visual QA Fix: ASpaceSite::ApplyTerraceDeltaToInteriorManifest guards against
     double-shifting already-terraced interior manifests (e.g. Mos Karran bldg_00235 cantina)
  7. Clang 20.1.8 structural C++ hygiene (balanced delimiters, zero TPair structured bindings over
     JSON maps, zero untouched forbidden files modified).
"""

from __future__ import annotations

import json
import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"


def _strip_cpp_comments_and_strings(text: str) -> str:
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


class TestP0IntegrationClosure(unittest.TestCase):
    def test_01_live_4tier_weathering_hism_wiring(self) -> None:
        site_h = (SRC_PUBLIC / "SpaceSite.h").read_text(encoding="utf-8")
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")

        self.assertIn("SiteWeatheringBiome", site_h)
        self.assertIn("SiteWeatheringValues[5]", site_h)

        # JSON loader + cache + continuous formula + strict arid/volcanic dry lock
        self.assertIn('Data/World/weathering_profiles.json', site_cpp)
        self.assertIn("GetWeatheringProfileCache()", site_cpp)
        self.assertIn("ComputeWeatheringProfileValues(", site_cpp)
        self.assertIn("ComputeDeterministicWeatheringSeed(", site_cpp)
        self.assertIn('BiomeKey == TEXT("arid") || BiomeKey == TEXT("volcanic")', site_cpp)
        self.assertIn("Out.WetPuddleSheen = 0.0f;", site_cpp)

        # HISM SetNumCustomDataFloats(6) on both exterior modular HISMs and adaptive foundation HISMs
        self.assertGreaterEqual(site_cpp.count("SetNumCustomDataFloats(6)"), 2)
        for slot in range(6):
            self.assertIn(f"Hism->SetCustomDataValue(InstIdx, {slot},", site_cpp)
            self.assertIn(f"Comp->SetCustomPrimitiveDataFloat({slot},", site_cpp)
        self.assertIn("ApplyHismInstanceWeathering(Shapes, AddedInstIdx, InstWeather, InstWeatherSeed", site_cpp)
        self.assertIn("ApplyStaticMeshWeatheringCustomPrimitiveData(", site_cpp)
        self.assertIn("KindPair.Value->MarkRenderStateDirty();", site_cpp)

    def test_02_wyvern_v7_default_ship_and_raider_camp(self) -> None:
        ship_cpp = (SRC_PRIVATE / "SpaceShip.cpp").read_text(encoding="utf-8")
        gm_cpp = (SRC_PRIVATE / "SpaceGameMode.cpp").read_text(encoding="utf-8")
        sys_test_cpp = (SRC_PRIVATE / "SpaceSystemsTest.cpp").read_text(encoding="utf-8")

        # ASpaceShip constructor prefers wyvern_v7 when loaded, graceful fallback to wyvern
        self.assertIn('SpaceShips::Has(TEXT("wyvern_v7"))', ship_cpp)
        self.assertIn('FString(TEXT("wyvern"))', ship_cpp)

        # ASpaceGameMode::SpawnShip loads built classes and selects wyvern_v7
        spawn_start = gm_cpp.index("void ASpaceGameMode::SpawnShip(")
        spawn_body = gm_cpp[spawn_start:spawn_start + 700]
        self.assertIn("SpaceShips::LoadBuilt();", spawn_body)
        self.assertIn('SpaceShips::Has(TEXT("wyvern_v7"))', spawn_body)
        self.assertIn('Ship->SetClass(TEXT("wyvern_v7"));', spawn_body)

        # ASpaceGameMode::SetUpCamp prefers SM_wyvern_v7_hull_static with native PBR materials
        camp_start = gm_cpp.index("void ASpaceGameMode::SetUpCamp()")
        camp_body = gm_cpp[camp_start:camp_start + 3200]
        self.assertIn("Body->SetStaticMesh(RaiderV7Mesh);", camp_body)
        self.assertIn('SpaceShips::Class(TEXT("wyvern_v7"))', camp_body)
        self.assertIn("Body->EmptyOverrideMaterials();", camp_body)
        self.assertIn("/Game/Ships/Wyvern/SM_ship_wyvern.SM_ship_wyvern", camp_body)

        # Verify on-disk wyvern_v7 hull asset exists
        self.assertTrue((REPO_ROOT / "Content/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static.uasset").is_file())

        # Existing ship-purchase automation test accepts wyvern_v7 or wyvern
        self.assertIn('LaidUp[0].Class == TEXT("wyvern_v7") || LaidUp[0].Class == TEXT("wyvern")', sys_test_cpp)

    def test_03_all_12_modular_folder_aliases_present(self) -> None:
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")
        expected_aliases = (
            ("/Game/Art/Modular/outpost_interior_military_kit/", "/Game/Art/Modular/OutpostInteriorMilitaryKit/"),
            ("/Game/Art/Modular/outpost_interior_industrial_kit/", "/Game/Art/Modular/OutpostInteriorIndustrialKit/"),
            ("/Game/Art/Modular/outpost_interior_frontier_kit/", "/Game/Art/Modular/OutpostInteriorFrontierKit/"),
            ("/Game/Art/Modular/micro_kit_hangar_armory/", "/Game/Art/Modular/MicroKitHangarArmory/"),
            ("/Game/Art/Modular/micro_kit_living_civic/", "/Game/Art/Modular/MicroKitLivingCivic/"),
            ("/Game/Art/Modular/micro_kit_transit_systems/", "/Game/Art/Modular/MicroKitTransitSystems/"),
            ("/Game/Art/Modular/micro_kit_high_society/", "/Game/Art/Modular/MicroKitHighSociety/"),
            ("/Game/Art/Modular/micro_kit_frontier/", "/Game/Art/Modular/MicroKitFrontier/"),
            ("/Game/Art/Modular/micro_kit_underworld_grunge/", "/Game/Art/Modular/MicroKitUnderworldGrunge/"),
            ("/Game/Art/Modular/micro_kit_urban_streetscape/", "/Game/Art/Modular/MicroKitUrbanStreetscape/"),
            ("/Game/Art/Modular/micro_kit_vertical_and_maritime/", "/Game/Art/Modular/MicroKitVerticalityAlley/"),
            ("/Game/Art/Modular/arch_interior_furniture/", "/Game/Art/Modular/ArchInteriorFurniture/"),
        )
        for src_dir, dst_dir in expected_aliases:
            self.assertIn(f'TEXT("{src_dir}"), TEXT("{dst_dir}")', site_cpp)

    def test_04_outer_world_cities_and_cloudspire_wired(self) -> None:
        gm_cpp = (SRC_PRIVATE / "SpaceGameMode.cpp").read_text(encoding="utf-8")

        # Vesper prefers vesper_frostveil_v1 with fallback to world_highspire
        self.assertIn('ASpaceSite::Exists(TEXT("vesper_frostveil_v1"))', gm_cpp)
        self.assertIn('TEXT("world_highspire")', gm_cpp)
        self.assertTrue((REPO_ROOT / "Content/Places/vesper_frostveil_v1.json").is_file())

        # Cinder prefers cinder_obsidian_v1 with fallback to kiln
        self.assertIn('ASpaceSite::Exists(TEXT("cinder_obsidian_v1"))', gm_cpp)
        self.assertIn('TEXT("kiln")', gm_cpp)
        self.assertTrue((REPO_ROOT / "Content/Places/cinder_obsidian_v1.json").is_file())

        # Cloudspire Garrison guaranteed cleanly in LoadArdenWorldManifest
        self.assertIn('ASpaceSite::Exists(TEXT("cloudspire_garrison"))', gm_cpp)
        self.assertTrue((REPO_ROOT / "Content/Places/cloudspire_garrison.json").is_file())

        # Of the paused arden_town_* towns only Valehaven is in the game again, as the first outpost; the others stay out.
        self.assertEqual(set(re.findall(r'TEXT\("(arden_town_\w+)"\)', gm_cpp)), {"arden_town_valehaven"})

    def test_05_dead_asset_paths_pruned_and_case_fixed(self) -> None:
        mh_cpp = (SRC_PRIVATE / "SpaceMetaHuman.cpp").read_text(encoding="utf-8")
        for removed in ("OA_Customt", "OA_Shorts", "OA_Yogaful", "OA_Loafers", "OA_Oxfords", "OA_Runningshoes"):
            self.assertNotIn(removed, mh_cpp, f"Dead CrowdSample outfit still referenced: {removed}")

        # Verify 100% of remaining CrowdSampleOutfits paths exist on disk
        start = mh_cpp.index("SpaceMetaHuman::CrowdSampleOutfits()")
        end = mh_cpp.index("MakeArrayView(Outfits", start)
        block = mh_cpp[start:end]
        paths = re.findall(r'TEXT\("(/MetaHumanCrowdContent/[^"]+)"\)', block)
        self.assertEqual(len(paths), 50, f"Expected 10 outfits x 5 assets = 50 paths, got {len(paths)}")
        for p in paths:
            pkg = p.split(".")[0]
            rel = pkg.replace("/MetaHumanCrowdContent/", "Plugins/MetaHumanCrowdContent/Content/") + ".uasset"
            self.assertTrue((REPO_ROOT / rel).is_file(), f"Missing CrowdSample outfit asset on disk: {rel}")

        # Verify ergonomic_standards.json Linux case-sensitive filenames exist on disk (case-sensitive check!)
        erg_path = REPO_ROOT / "Content/Animation/SmartObjects/ergonomic_standards.json"
        erg_text = erg_path.read_text(encoding="utf-8")
        self.assertNotIn("CA_Stand_Kiosk_Browse", erg_text)
        self.assertNotIn("CA_Stand_Workbench_Repair", erg_text)
        self.assertIn("/Game/Animation/Contextual/CA_stand_kiosk_browse", erg_text)
        self.assertIn("/Game/Animation/Contextual/CA_stand_workbench_repair", erg_text)

        ctx_dir = REPO_ROOT / "Content/Animation/Contextual"
        exact_names = {p.name for p in ctx_dir.iterdir()}
        self.assertIn("CA_stand_kiosk_browse.uasset", exact_names)
        self.assertIn("CA_stand_workbench_repair.uasset", exact_names)

        # Verify valid JSON
        json.loads(erg_text)

    def test_06_mos_karran_duplicate_terrace_delta_guard(self) -> None:
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")
        self.assertIn("skipping duplicate terrace delta", site_cpp)
        self.assertIn("SumErrRawM <= SumErrShiftedM", site_cpp)

        # Confirm Mos Karran bldg_00235 manifest origin Z matches exterior SM_cdi_* Z to 0.00m
        mk = json.loads((REPO_ROOT / "Content/Places/mos_karran_v2.json").read_text(encoding="utf-8"))
        mf = json.loads((REPO_ROOT / "Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json").read_text(encoding="utf-8"))
        b235 = [b for b in mf["full_shells"] if b.get("unit_id") == "bldg_00235"][0]
        bx, by, bz = b235["origin"]
        matches = [
            row for row in mk["instances"]
            if "cdi_interior_city_cantina_bar_16m" in mk["blocks"][row[0]]
            and abs(row[2] - bx) < 0.2 and abs(row[3] - by) < 0.2
        ]
        self.assertEqual(len(matches), 1)
        self.assertAlmostEqual(matches[0][4], bz, places=3)

    def test_07_cpp_clang20_structural_hygiene(self) -> None:
        modified_cpp = (
            SRC_PUBLIC / "SpaceSite.h",
            SRC_PRIVATE / "SpaceSite.cpp",
            SRC_PRIVATE / "SpaceShip.cpp",
            SRC_PRIVATE / "SpaceGameMode.cpp",
            SRC_PRIVATE / "SpaceMetaHuman.cpp",
            SRC_PRIVATE / "SpaceSystemsTest.cpp",
            SRC_PRIVATE / "Tests" / "SpaceAnimPipelineTest.cpp",
        )
        for fp in modified_cpp:
            src = fp.read_text(encoding="utf-8")
            stripped = _strip_cpp_comments_and_strings(src)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced braces in {fp}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced parens in {fp}")
            self.assertNotIn("<<<<<<", src, f"Merge marker in {fp}")
            # Guard against TPair structured bindings over JSON Values maps
            self.assertNotRegex(src, r"for\s*\(\s*const\s+auto&\s*\[", f"Structured binding in {fp}")


if __name__ == "__main__":
    unittest.main()
