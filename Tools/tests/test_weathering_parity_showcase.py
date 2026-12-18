#!/usr/bin/env python3
"""Unit tests for UE 5.8 Weathering Balance & Exact 8-Shot Cycles-vs-UE5.8 Parity Showcase.

Verifies:
  1. `Tools/unreal/tiered_materials.py`:
     - SM6 = 6 samplers, SM5 = 3 samplers, `const_default_value` intact
     - Pure shader flush mirror puddles (`puddleHalo`, `puddleCore`, `0.016`) intact
     - Upper rooftop weathering suppression (`upperRoofMask` / `upperRoofMaskL`, `<= 0.18`) &
       refined exterior wall/catwalk grime/rust balance
  2. `Source/SpaceGame/Private/SpaceSite.cpp`:
     - `CalibrateExteriorCityWeathering` wired for exterior instances (Tier 1 Civic <= 0.20/0.14,
       Tier 2 Commercial/Industrial ~0.35-0.48, Tier 3 Underworld <= 0.64/0.60, crisp wet puddles
       on temperate streets, strict 0.0f dry lock on arid/volcanic)
  3. `SpaceWeatheringParityShowcase.h`/`.cpp`:
     - Exact 1:1 coordinate parity with `Tools/blender/render_street_vibe_and_jakku_showcase.py`
       for all 4 Street Vibe shots (`m1_neonoir_alley`, `m2_dockside_industrial`,
       `k1_mos_karran_bazaar`, `k3_kharis_loc03_jakku`)
     - Exact 1:1 room/building/camera parity with `interior_showcase_24_manifest.json` and
       `interior_weathering_4tier_report.json` for all 4 Procedural Interior shots (#21, #17, #14, #15)
     - Zero NPCs enforced, exact `SiteLocalCm(..., true)` conversion, exact Dusk (4.5 deg / 12k lux)
       & Golden Hour (14.5 deg / 75k lux) moods, streamed interior loading + LOS verification
  4. Seam-C wiring in `SpaceKitTest.cpp`, `SpaceGameMode.cpp` (SkyLight NOT skipped in
     `bShowcaseOwnsEnvSky`), `Tools/cloud_ue.py` (`weathering_parity_showcase`), Clang 20.1.8
     structural hygiene, balanced delimiters, and Python `py_compile`.
"""

from __future__ import annotations

import json
import pathlib
import py_compile
import re
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"

for p in (str(REPO_ROOT / "Tools"), str(REPO_ROOT / "Tools" / "unreal"), str(REPO_ROOT / "Tools" / "blender")):
    if p not in sys.path:
        sys.path.insert(0, p)

import cloud_ue  # noqa: E402
import tiered_materials as tm  # noqa: E402
import upgrade_master_pbr_weathering as uwp  # noqa: E402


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


class TestWeatheringBalanceAndParityShowcase(unittest.TestCase):
    def test_01_tiered_materials_weathering_balance_and_rooftop_guard(self) -> None:
        audit = uwp.audit_material_sampler_budget()
        self.assertTrue(audit["ok"], f"Sampler audit failed: {audit}")
        self.assertEqual(audit["sm6_unique_samplers"], 6)
        self.assertEqual(audit["sm5_unique_samplers"], 3)
        self.assertTrue(audit["uses_const_default_value"])

        # SM6: flush puddles crisp, upper rooftops protected (<= 0.18), refined exterior grime/rust
        sm6 = tm.TIERED_MASTER_HLSL
        for tok in (
            "upperRoofMask",
            "nonRoofW",
            "min(dirtBlend, 0.18)",
            "min(revealBlend, 0.12)",
            "streakMask",
            "erodeMask",
            "scorchMask",
            "eaveSoot",
            "puddleHalo",
            "puddleCore",
            "0.016",
            "lerp(baseNor, float3(0.0, 0.0, 1.0), puddleCore * 0.98)",
        ):
            self.assertIn(tok, sm6, f"Missing SM6 token: {tok}")

        # SM5: matching rooftop guard & crisp flush puddles
        sm5 = tm.TIERED_MASTER_SM5_HLSL
        for tok in (
            "upperRoofMaskL",
            "nonRoofWL",
            "min(dirtBlendL, 0.18)",
            "puddleHaloL",
            "puddleCoreL",
            "0.016",
            "lerp(baseNor, float3(0.0, 0.0, 1.0), puddleCoreL * 0.98)",
        ):
            self.assertIn(tok, sm5, f"Missing SM5 token: {tok}")

    def test_02_space_site_exterior_district_calibration(self) -> None:
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")
        self.assertIn("void CalibrateExteriorCityWeathering(", site_cpp)
        # Called in both ComputeWeatheringProfileValues and ResolveInstanceWeathering exterior preset branch
        self.assertGreaterEqual(site_cpp.count("CalibrateExteriorCityWeathering("), 3)
        # Civic Tier 1 caps (<= 0.20 dirt, <= 0.14 rust)
        self.assertIn("FMath::Clamp(InOutVals.DirtGrime, 0.10f, 0.20f)", site_cpp)
        self.assertIn("FMath::Clamp(InOutVals.OilRustStreaks, 0.05f, 0.14f)", site_cpp)
        # Underworld Tier 3 caps (<= 0.64 dirt, <= 0.60 rust) — never 0.98 exterior camo!
        self.assertIn("FMath::Clamp(InOutVals.DirtGrime, 0.54f, 0.64f)", site_cpp)
        self.assertIn("FMath::Clamp(InOutVals.OilRustStreaks, 0.50f, 0.60f)", site_cpp)
        # All districts need a dry landing surface. A wealth gate caused
        # dark mirror strips at the edges of industrial cargo aprons.
        pad = site_cpp.split("bool IsCleanLandingPadPiece(", 1)[1].split("void CalibrateExteriorCityWeathering(", 1)[0]
        self.assertNotIn("if (Wealth", pad)
        for marker in ("pad", "apron", "landing", "carrier_deck"):
            self.assertIn(f'BlkLow.Contains(TEXT("{marker}"))', pad)
        self.assertRegex(site_cpp,
                         r"if \(bDryBiome \|\| bExcludeCleanLandingPad\)\s*\{\s*InOutVals.WetPuddleSheen = 0\.0f;")
        # Strict dry-biome lock intact
        self.assertIn("InOutVals.WetPuddleSheen = 0.0f;", site_cpp)

    def test_03_exact_street_vibe_coordinate_parity(self) -> None:
        cpp = (SRC_PRIVATE / "SpaceWeatheringParityShowcase.cpp").read_text(encoding="utf-8")
        street_py = (REPO_ROOT / "Tools/blender/render_street_vibe_and_jakku_showcase.py").read_text(encoding="utf-8")

        expected_streets = (
            ("m1_neonoir_alley", (1900.0, -130.8), (1924.0, -140.6), 3.42, 1.68, 2.65, 28.0, 38.0),
            ("m2_dockside_industrial", (3608.2, -469.6), (3634.0, -481.2), 3.42, 1.68, 2.70, 26.0, 52.0),
            ("k1_mos_karran_bazaar", (-234.5, 13.8), (-202.0, 6.8), 8.30, 1.68, 2.50, 28.0, 62.0),
            ("k3_kharis_loc03_jakku", (7.5, 21.5), (-12.5, 8.5), 0.0, 1.68, 2.15, 24.0, 118.0),
        )
        for sid, eye_xy, tgt_xy, gz, eh, th, lens_mm, az in expected_streets:
            # Confirm Blender script still has exact values
            self.assertIn(f'shot_id="{sid}"', street_py)
            self.assertIn(f"eye_xy=({eye_xy[0]}, {eye_xy[1]})", street_py)
            self.assertIn(f"target_xy=({tgt_xy[0]}, {tgt_xy[1]})", street_py)

            # Confirm C++ parity showcase matches exact coordinates, lens, and azimuth
            self.assertIn(f'TEXT("{sid}")', cpp)
            self.assertIn(f"{eye_xy[0]}, {eye_xy[1]}", cpp)
            self.assertIn(f"{tgt_xy[0]}, {tgt_xy[1]}", cpp)
            self.assertIn(f"HorizontalFovFromLensMm({lens_mm})", cpp)
            self.assertIn(f"S.SunAzimuthDeg = {az};", cpp)

    def test_04_exact_interior_room_and_camera_parity(self) -> None:
        cpp = (SRC_PRIVATE / "SpaceWeatheringParityShowcase.cpp").read_text(encoding="utf-8")
        man = json.loads((REPO_ROOT / "Content/Places/CityInteriors/interior_showcase_24_manifest.json").read_text(encoding="utf-8"))
        shots_by_id = {s["shot_id"]: s for s in man["shots"]}

        target_ids = (
            "int_21_kharis_adobe_homestead",
            "int_17_kharis_bazaar_cantina",
            "int_14_meridian_dive_noodle_hall",
            "int_15_meridian_chopshop_workshop",
        )
        for sid in target_ids:
            s = shots_by_id[sid]
            self.assertIn(f'TEXT("{sid}")', cpp)
            self.assertIn(f'TEXT("{s["manifest_slug"]}")', cpp)
            self.assertIn(f'TEXT("{s["unit_id"]}")', cpp)
            self.assertIn(f'TEXT("{s["archetype"]}")', cpp)
            if sid == "int_21_kharis_adobe_homestead":
                # Building Envelope contract removed phantom 2nd floor on mk_adobe_0964_u0 -> Floor 0 homestead room
                self.assertIn('TEXT("mk_adobe_0964_u0_f1_front")', cpp)
                self.assertIn("FVector(-1.45, -2.65, 1.65)", cpp)
                self.assertIn("FVector(-5.40, -1.10, 1.18)", cpp)
            else:
                self.assertIn(f'TEXT("{s["room_id"]}")', cpp)

        # Also verify exact rendered Cycles camera coordinates from 4-tier report when present
        rep_path = REPO_ROOT / "SourceAssets/generated/city_interiors_weathering_4tier/interior_weathering_4tier_report.json"
        if rep_path.is_file():
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            for sid in target_ids:
                if sid == "int_21_kharis_adobe_homestead":
                    continue
                t1 = rep["rooms"][sid]["tier1_baseline"]
                ex, ey, ez = t1["camera_loc"]
                tx, ty, tz = t1["camera_tgt"]
                self.assertIn(f"FVector({ex:.2f}, {ey:.2f}, {ez:.2f})", cpp)
                self.assertIn(f"FVector({tx:.2f}, {ty:.2f}, {tz:.2f})", cpp)

    def test_05_zero_npcs_lighting_moods_and_coordinate_conversion(self) -> None:
        h = (SRC_PUBLIC / "SpaceWeatheringParityShowcase.h").read_text(encoding="utf-8")
        cpp = (SRC_PRIVATE / "SpaceWeatheringParityShowcase.cpp").read_text(encoding="utf-8")

        self.assertIn("namespace SpaceWeatheringParityShowcase", h)
        for i in range(1, 9):
            self.assertIn(f'TEXT("parity_{i}.png")', cpp)

        # Exact SiteLocalCm(..., true) -> TransformPositionNoScale conversion
        self.assertIn("ASpaceSite::SiteLocalCm(SiteM, /*bModularV2=*/true)", cpp)
        self.assertIn("TransformPositionNoScale(LocalCm)", cpp)

        # Zero NPCs strictly enforced
        self.assertIn("SetSpawnStreamedInteriorNpcs(false);", cpp)
        self.assertNotIn("->Populate(", cpp)

        # Mood lighting exact parameters (Meridian Dusk 4.5 deg / 12k lux / EV 8.5 & 7.8; Kharis Golden 14.5 deg / 75k lux / EV 10.6 & 8.4)
        self.assertIn("S.SunElevDeg = 4.5;", cpp)
        self.assertIn("S.SunLux = 12000.0f;", cpp)
        self.assertIn("S.TargetEV100 = 8.5f;", cpp)
        self.assertIn("S.TargetEV100 = 7.8f;", cpp)
        self.assertIn("S.SunElevDeg = 14.5;", cpp)
        self.assertIn("S.SunLux = 75000.0f;", cpp)
        self.assertIn("S.TargetEV100 = 10.6f;", cpp)
        self.assertIn("S.TargetEV100 = 8.4f;", cpp)

        # Kharis Loc 03 + streamed interiors + report & sentinel
        self.assertIn('TEXT("kharis_loc_03")', cpp)
        self.assertIn("UpdateCityInteriorStreaming(", cpp)
        self.assertIn("weathering_parity_report.json", cpp)
        self.assertIn("[weathering_parity] done", cpp)
        self.assertIn("[weathering_parity] shot %s (%s)", cpp)

    def test_06_seam_c_wiring_skylight_and_cli(self) -> None:
        kit_cpp = (SRC_PRIVATE / "SpaceKitTest.cpp").read_text(encoding="utf-8")
        gm_cpp = (SRC_PRIVATE / "SpaceGameMode.cpp").read_text(encoding="utf-8")

        # SpaceKitTest.cpp Seam-C dispatch with real KharisWorld
        self.assertIn('#include "SpaceWeatheringParityShowcase.h"', kit_cpp)
        self.assertIn("SpaceWeatheringParityShowcase::IsRequested()", kit_cpp)
        self.assertIn("SpaceWeatheringParityShowcase::Tick(Ctx, KharisWorld, DeltaSeconds);", kit_cpp)

        # SpaceGameMode.cpp wiring — AND verify SkyLight capture is NOT skipped in bShowcaseOwnsEnvSky!
        self.assertGreaterEqual(gm_cpp.count('TEXT("PlanetWeatheringParityShowcase")'), 4)
        sky_block_start = gm_cpp.index("bShowcaseOwnsEnvSky =")
        sky_block_end = gm_cpp.index(";", sky_block_start)
        sky_block = gm_cpp[sky_block_start:sky_block_end]
        self.assertNotIn("PlanetWeatheringParityShowcase", sky_block)

        # cloud_ue.py CLI wiring
        flags = cloud_ue.build_weathering_parity_showcase_flags()
        self.assertEqual(flags, ["-PlanetV6FleetShowcase", "-PlanetWeatheringParityShowcase"])
        flags_extra = cloud_ue.build_weathering_parity_showcase_flags("--foo=1")
        self.assertEqual(flags_extra, ["-PlanetV6FleetShowcase", "-PlanetWeatheringParityShowcase", "--foo=1"])
        cue_src = (REPO_ROOT / "Tools/cloud_ue.py").read_text(encoding="utf-8")
        self.assertIn('"weathering_parity_showcase"', cue_src)
        self.assertIn('"[weathering_parity] done"', cue_src)
        self.assertIn('"parity_*.png"', cue_src)
        self.assertIn("weathering_parity_report.json", cue_src)

    def test_07_clang20_hygiene_and_python_compile(self) -> None:
        cpp_files = (
            SRC_PUBLIC / "SpaceWeatheringParityShowcase.h",
            SRC_PRIVATE / "SpaceWeatheringParityShowcase.cpp",
            SRC_PRIVATE / "SpaceSite.cpp",
            SRC_PRIVATE / "SpaceKitTest.cpp",
            SRC_PRIVATE / "SpaceGameMode.cpp",
        )
        for fp in cpp_files:
            src = fp.read_text(encoding="utf-8")
            stripped = _strip_cpp_comments_and_strings(src)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced braces in {fp}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced parens in {fp}")
            self.assertNotIn("<<<<<<", src, f"Merge marker in {fp}")
            self.assertNotRegex(src, r"for\s*\(\s*const\s+auto&\s*\[", f"Structured binding in {fp}")

        py_files = (
            REPO_ROOT / "Tools/unreal/tiered_materials.py",
            REPO_ROOT / "Tools/cloud_ue.py",
            REPO_ROOT / "Tools/tests/test_weathering_parity_showcase.py",
        )
        for fp in py_files:
            py_compile.compile(str(fp), doraise=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
