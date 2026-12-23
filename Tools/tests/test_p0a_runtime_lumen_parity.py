#!/usr/bin/env python3
"""Native Unreal lighting, exposure and reflection regression tests.

Verifies that native lighting groups control GI, reflections and shadow
quality. Tests exposure, colour grading and editor guards across
  - Source/SpaceGame/Public/SpaceOptions.h
  - Source/SpaceGame/Private/SpaceOptions.cpp
  - Source/SpaceGame/Private/SpaceGameMode.cpp
  - Config/DefaultEngine.ini
  - Config/Linux/LinuxEngine.ini
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "Tools"))

import build_v01_linux as pkg  # noqa: E402

SPACE_OPTIONS_H = REPO_ROOT / "Source/SpaceGame/Public/SpaceOptions.h"
SPACE_OPTIONS_CPP = REPO_ROOT / "Source/SpaceGame/Private/SpaceOptions.cpp"
SPACE_GAMEMODE_CPP = REPO_ROOT / "Source/SpaceGame/Private/SpaceGameMode.cpp"
DEFAULT_ENGINE_INI = REPO_ROOT / "Config/DefaultEngine.ini"
LINUX_ENGINE_INI = REPO_ROOT / "Config/Linux/LinuxEngine.ini"


def _strip_cpp_comments_and_strings(src: str) -> str:
    """Strips C++ comments and string/char literals for balanced brace/paren checks."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and src[i] != "\n":
                i += 1
        elif ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
        elif ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _eval_compute_outdoor_min_ev(sun_elev_deg: float) -> float:
    """Mirrors `ComputeOutdoorMinExposureEV` in SpaceGameMode.cpp for numeric range checks."""
    if sun_elev_deg <= -12.0:
        return 2.2
    if sun_elev_deg < -2.0:
        return 2.2 + (4.0 - 2.2) * ((sun_elev_deg + 12.0) / 10.0)
    if sun_elev_deg < 0.0:
        return 4.0 + (4.5 - 4.0) * ((sun_elev_deg + 2.0) / 2.0)
    if sun_elev_deg < 8.0:
        return 4.5 + (8.5 - 4.5) * (sun_elev_deg / 8.0)
    if sun_elev_deg < 10.0:
        return 8.5 + (9.5 - 8.5) * ((sun_elev_deg - 8.0) / 2.0)
    if sun_elev_deg < 20.0:
        return 9.5 + (11.5 - 9.5) * ((sun_elev_deg - 10.0) / 10.0)
    t = max(0.0, min(1.0, (sun_elev_deg - 20.0) / 30.0))
    return 11.5 + (12.6 - 11.5) * t


class TestP0ARuntimeLumenParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.opt_h = SPACE_OPTIONS_H.read_text(encoding="utf-8")
        cls.opt_cpp = SPACE_OPTIONS_CPP.read_text(encoding="utf-8")
        cls.gm_cpp = SPACE_GAMEMODE_CPP.read_text(encoding="utf-8")
        cls.de = pkg.parse_ue_ini(DEFAULT_ENGINE_INI)
        cls.le = pkg.parse_ue_ini(LINUX_ENGINE_INI)

    def test_01_space_options_desktop_epic_defaults(self) -> None:
        self.assertRegex(self.opt_h, r"constexpr int32 Epic\s*=\s*3;")
        self.assertRegex(self.opt_h, r"\bint32\s+Detail\s*=\s*Epic\s*;")
        self.assertRegex(self.opt_h, r"\bint32\s+RenderScale\s*=\s*100\s*;")
        self.assertIn('Legacy >= 2 ? Epic : Legacy', self.opt_cpp)
        self.assertIn('TEXT("LightingQuality")', self.opt_cpp)
        self.assertIn('TEXT("r.ScreenPercentage")', self.opt_cpp)
        self.assertIn('FMath::Clamp(RenderScale, 50, 100)', self.opt_cpp)

    def test_02_space_options_use_the_engine_groups(self) -> None:
        self.assertIn("Scalability::GetQualityLevels()", self.opt_cpp)
        self.assertIn("Scalability::SetQualityLevels(Levels)", self.opt_cpp)
        for key in ("GlobalIlluminationQuality", "ReflectionQuality", "ShadowQuality"):
            self.assertIn(f"Levels.{key} = Lighting;", self.opt_cpp)
        for key in ("FoliageQuality", "ViewDistanceQuality", "ResolutionQuality"):
            self.assertNotIn(f"Levels.{key} =", self.opt_cpp)
        # No private preset can shadow these settings in project code.
        self.assertEqual(re.findall(r'TEXT\("(r\.[\w.]+)"\)', self.opt_cpp), ["r.ScreenPercentage"])

    def test_03_engine_settings_do_not_override_the_quality_groups(self) -> None:
        for key in ("r.DynamicGlobalIlluminationMethod","r.ReflectionMethod","r.Shadow.Virtual.Enable"):
            self.assertEqual(pkg.get_ini_scalar(self.de,pkg.RENDERER_SECTION,key),"1")
        for ini in (self.de,self.le):
            for key in ("r.Lumen.Reflections.Allow","r.Lumen.ScreenProbeGather.DownsampleFactor",
                        "r.LumenScene.SurfaceCache.AtlasSize","r.AmbientOcclusionLevels",
                        "r.Shadow.Virtual.ResolutionLodBiasDirectional","r.Shadow.RadiusThreshold",
                        "r.Water.SingleLayer.Reflection","r.VolumetricFog.GridPixelSize",
                        "r.TSR.History.ScreenPercentage","r.SceneColorFormat"):
                self.assertIsNone(pkg.get_ini_scalar(ini,pkg.SYSTEM_SETTINGS_SECTION,key), key)
        self.assertEqual(pkg.get_ini_scalar(self.de,pkg.SYSTEM_SETTINGS_SECTION,"r.ScreenPercentage"),"100")

    def test_04_skylight_uses_weather_not_the_player_position(self) -> None:
        self.assertIn("SkyComponent->SetRealTimeCapture(true)",self.gm_cpp)
        self.assertIn("SkyComponent->bLowerHemisphereIsBlack = false",self.gm_cpp)
        # Weather times the light of the night, dust in the air and the height of the sun: still nothing about being indoors.
        target = re.search(r"const float TargetSky = ExteriorSky \* static_cast<float>\((.*?)\);\n", self.gm_cpp, re.DOTALL)
        self.assertIsNotNone(target)
        self.assertRegex(target.group(1), r"^WeatherLight\.Sky \* ")
        self.assertNotRegex(target.group(1), r"(?i)indoor|interior|inside|eye")
        for token in ("IndoorSkyIntensity","LumenRayLightingMode","LumenSkylightLeaking",
                      "LumenFinalGatherLightingUpdateSpeed"):
            self.assertNotIn(token,self.gm_cpp)
        self.assertIn("IsEyeInsideStreamedCityInterior",self.gm_cpp)

    def test_05_outdoor_exposure_preserves_the_engine_curve(self) -> None:
        for prop in ("FilmToe", "FilmSlope", "FilmShoulder", "FilmBlackClip", "FilmWhiteClip",
                     "ColorSaturation", "ColorGainShadows", "Sharpen"):
            self.assertNotIn("Settings.bOverride_" + prop, self.gm_cpp)
        for target in ("Highlight", "Shadow"):
            self.assertIn("Settings.LocalExposure" + target + "ContrastScale = 1.f;", self.gm_cpp)
        self.assertIn("FMath::Max3(Room, IndoorState.Deck, Portrait)", self.gm_cpp)
        self.assertIn("Window.Compress", self.gm_cpp)
        self.assertIn("Shade.ShadowLift", self.gm_cpp)

    def test_06_gamemode_sun_elevation_exposure_curve(self) -> None:
        # Old hard outdoor clamp (12.6 -> 8.8) is completely gone
        self.assertNotIn("FMath::Lerp(12.6, 8.8, IndoorState.SmoothIndoor)", self.gm_cpp)
        self.assertIn("ComputeOutdoorMinExposureEV(SunElevDeg)", self.gm_cpp)

        m_indoor_ev = re.search(r"constexpr\s+double\s+IndoorMinExposureEV\s*=\s*([0-9.]+);", self.gm_cpp)
        self.assertIsNotNone(m_indoor_ev)
        indoor_ev = float(m_indoor_ev.group(1))
        self.assertGreaterEqual(indoor_ev, 5.5)
        self.assertLessEqual(indoor_ev, 8.5)

        # Verify monotonic physical EV100 bands across solar elevation angles
        # Night (< -2 deg): 2.0 .. 4.0
        for deg in (-30.0, -12.0, -6.0, -2.1):
            ev = _eval_compute_outdoor_min_ev(deg)
            self.assertGreaterEqual(ev, 2.0, f"Night EV too low at {deg} deg")
            self.assertLessEqual(ev, 4.0, f"Night EV too high at {deg} deg")
        # Dusk / twilight (0 .. 8 deg): 4.5 .. 8.5
        for deg in (0.0, 2.0, 5.0, 8.0):
            ev = _eval_compute_outdoor_min_ev(deg)
            self.assertGreaterEqual(ev, 4.5, f"Dusk EV too low at {deg} deg")
            self.assertLessEqual(ev, 8.5, f"Dusk EV too high at {deg} deg")
        # Golden hour (10 .. 20 deg): 9.5 .. 11.5
        for deg in (10.0, 14.0, 18.0, 20.0):
            ev = _eval_compute_outdoor_min_ev(deg)
            self.assertGreaterEqual(ev, 9.5, f"Golden hour EV too low at {deg} deg")
            self.assertLessEqual(ev, 11.5, f"Golden hour EV too high at {deg} deg")
        # Bright midday (>= 20 deg): 11.5 .. 12.6
        for deg in (20.0, 35.0, 50.0, 80.0):
            ev = _eval_compute_outdoor_min_ev(deg)
            self.assertGreaterEqual(ev, 11.5, f"Midday EV too low at {deg} deg")
            self.assertLessEqual(ev, 12.6, f"Midday EV too high at {deg} deg")

        # Monotonicity check every 0.5 deg from -20 to +90
        prev = _eval_compute_outdoor_min_ev(-20.0)
        for step in range(-39, 181):
            deg = step * 0.5
            cur = _eval_compute_outdoor_min_ev(deg)
            self.assertGreaterEqual(cur, prev, f"Non-monotonic exposure curve at {deg} deg: {cur} < {prev}")
            prev = cur

    def test_07_with_editor_guards_and_cpp_hygiene(self) -> None:
        # All WITH_EDITOR guards in SpaceGameMode.cpp intact and zero unguarded editor-only lines in owned files
        self.assertGreaterEqual(self.gm_cpp.count("#if WITH_EDITOR"), 5)
        issues = pkg.scan_cpp_non_editor_guards(REPO_ROOT)
        owned_rel = {
            "Source/SpaceGame/Public/SpaceOptions.h",
            "Source/SpaceGame/Private/SpaceOptions.cpp",
            "Source/SpaceGame/Private/SpaceGameMode.cpp",
        }
        owned_issues = [item for item in issues if item[0] in owned_rel]
        self.assertEqual(owned_issues, [], f"Unguarded editor-only lines in owned files: {owned_issues}")

        # Balanced braces/parens and zero merge markers or structured bindings
        for path in (SPACE_OPTIONS_H, SPACE_OPTIONS_CPP, SPACE_GAMEMODE_CPP):
            src = path.read_text(encoding="utf-8")
            stripped = _strip_cpp_comments_and_strings(src)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced braces in {path}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced parens in {path}")
            self.assertNotIn("<<<<<<", src, f"Merge marker in {path}")
            self.assertNotRegex(src, r"for\s*\(\s*const\s+auto&\s*\[", f"Structured binding in {path}")

        # Local packaging & INI preflight passes cleanly
        report = pkg.run_local_checks(REPO_ROOT, strict_cpp=False)
        self.assertTrue(report.ok, f"build_v01_linux local checks failed: {report.errors}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
