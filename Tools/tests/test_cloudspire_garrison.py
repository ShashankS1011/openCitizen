#!/usr/bin/env python3
"""Unit & regression tests for Cloudspire Garrison centered flight-ramp support pylons
and ASpaceSite manual/automatic support-pylon contracts.

Verifies:
  1. `Content/Places/cloudspire_garrison.json` sets `"auto_support_pylons": false` and authors
     explicit symmetrical `"support_pylons"` strictly along the exact longitudinal centerlines
     of both cantilevered flight ramps (`CLOUDSPIRE ALPHA` & `CLOUDSPIRE BRAVO`).
  2. Every manual pylon's center AND full pier footprint (top cap & battered base) sits strictly
     inside its flight ramp's exact solid hull polygon — ZERO pylons past the tapered prow tip
     or protruding off the lateral edges into empty air.
  3. Zero authored `viaduct_pier` instances in `cloudspire_garrison.json` sit outside a solid
     ramp deck footprint.
  4. `SpaceSite.h` / `SpaceSite.cpp` parse `"auto_support_pylons"` and `"support_pylons"`,
     spawn manual pylons first, return early when `!bAutoSupportPylons`, center automatic
     pylons on ramps / single-wide carrier arms / narrow decks (`WidthCm < 1600.0`), inset wide
     pads to `±0.26 * WidthCm` and `-0.34..+0.34`, and require an upward `ECC_Visibility` line
     trace hitting `this` before spawning ANY automatic pylon.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CLOUDSPIRE_JSON = REPO_ROOT / "Content" / "Places" / "cloudspire_garrison.json"
SPACE_SITE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSite.h"
SPACE_SITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
PLANET_ACTOR_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "PlanetActor.cpp"
CLOUDBASE_SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCloudBaseShowcase.cpp"


def _carrier_arm_84m_bottom_half_width(local_y: float) -> float:
    """Exact bottom hull half-width of `m45_single_wide_carrier_arm_84m` at mesh-local Y.

    Mirrors `_build_single_carrier_arm(..., 84.0)` in `Tools/blender/loc_kit/military_v4_5_composer.py`:
      - y in [-62.0,  0.0]: half-width = 9.2 m (full-width armored belly)
      - y in [-73.0, -62.0]: linear taper 9.2 m -> 7.6 m
      - y in [-80.8, -73.0]: linear taper 7.6 m -> 5.0 m
      - outside [-80.8, 0.0]: 0.0 m (empty air!)
    """
    if local_y > 0.0 or local_y < -80.8:
        return 0.0
    if local_y >= -62.0:
        return 9.2
    if local_y >= -73.0:
        t = (-62.0 - local_y) / 11.0
        return 9.2 + (7.6 - 9.2) * t
    t = (-73.0 - local_y) / 7.8
    return 7.6 + (5.0 - 7.6) * t


def _carrier_arm_84m_top_half_width(local_y: float) -> float:
    """Exact top deck half-width of `m45_single_wide_carrier_arm_84m` at mesh-local Y."""
    if local_y > 0.0 or local_y < -84.0:
        return 0.0
    if local_y >= -64.0:
        return 11.0
    if local_y >= -75.0:
        t = (-64.0 - local_y) / 11.0
        return 11.0 + (9.4 - 11.0) * t
    t = (-75.0 - local_y) / 9.0
    return 9.4 + (6.6 - 9.4) * t


class TestCloudspireGarrisonPylons(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads(CLOUDSPIRE_JSON.read_text(encoding="utf-8"))
        cls.site_h = SPACE_SITE_H.read_text(encoding="utf-8")
        cls.site_cpp = SPACE_SITE_CPP.read_text(encoding="utf-8")
        cls.planet_cpp = PLANET_ACTOR_CPP.read_text(encoding="utf-8")
        cls.showcase_cpp = CLOUDBASE_SHOWCASE_CPP.read_text(encoding="utf-8")

    def test_auto_support_pylons_disabled_and_manual_pylons_authored(self) -> None:
        self.assertIs(
            self.doc.get("auto_support_pylons"),
            False,
            "cloudspire_garrison.json must disable automatic pylon scatter (`auto_support_pylons: false`)",
        )
        pylons = self.doc.get("support_pylons", [])
        self.assertIsInstance(pylons, list)
        self.assertGreaterEqual(
            len(pylons),
            6,
            f"Expected >= 6 explicitly authored centered flight-ramp pylons, got {len(pylons)}",
        )
        self.assertEqual(len(pylons) % 2, 0, "Twin flight-ramp pylons must be symmetrical (even count)")

    def test_manual_pylons_strictly_centered_and_inside_solid_ramp_hull(self) -> None:
        pids = self.doc["block_part_ids"]
        arms = [
            (float(row[2]), float(row[3]), float(row[4]), float(row[5]))
            for row in self.doc["instances"]
            if pids[int(row[0])] == "m45_single_wide_carrier_arm_84m"
        ]
        self.assertEqual(len(arms), 2, f"Expected 2 cantilevered carrier launch arms, found {len(arms)}")

        arm_xs = sorted(a[0] for a in arms)
        self.assertEqual(arm_xs, [-32.0, 32.0], "Expected symmetric Port (-32m) and Starboard (+32m) launch arms")

        # Verify each pylon is centered on its arm's X centerline and fits 100% inside the solid deck belly.
        port_ys: list[float] = []
        stbd_ys: list[float] = []
        for idx, p in enumerate(self.doc["support_pylons"]):
            px = float(p["x"])
            py = float(p["y"])
            deck_z = float(p["deck_z"])
            width_m = float(p["width_m"])
            yaw_deg = float(p["yaw_deg"])

            self.assertAlmostEqual(yaw_deg, 0.0, places=3, msg=f"Pylon {idx} yaw should align with arm (0 deg)")
            self.assertLessEqual(deck_z, -2.8, msg=f"Pylon {idx} deck_z={deck_z} must anchor below flight deck surface")
            self.assertGreaterEqual(deck_z, -4.5, msg=f"Pylon {idx} deck_z={deck_z} must meet armored hull underside")
            self.assertGreater(width_m, 4.0)
            self.assertLessEqual(width_m, 14.0)

            # Match owning arm by exact centerline X
            owner = min(arms, key=lambda a: abs(a[0] - px))
            arm_x, arm_y, _arm_z, arm_yaw = owner
            self.assertAlmostEqual(arm_yaw, 0.0, places=3)
            self.assertAlmostEqual(
                px,
                arm_x,
                places=3,
                msg=f"Pylon {idx} at x={px} is NOT centered on launch arm centerline x={arm_x}",
            )

            # Pylon cap half-width (`m45_viaduct_pier_64m` cap is 18.8/25.2 = 0.746 of base width_m)
            base_half_w = width_m * 0.5
            cap_half_w = base_half_w * (18.8 / 25.2)

            # Check every longitudinal edge of the pylon cap and base against the solid arm polygon!
            for dy in (-base_half_w, -cap_half_w, 0.0, cap_half_w, base_half_w):
                local_y = (py + dy) - arm_y
                bot_hw = _carrier_arm_84m_bottom_half_width(local_y)
                top_hw = _carrier_arm_84m_top_half_width(local_y)
                self.assertGreater(
                    bot_hw,
                    base_half_w + 1.0,
                    f"Pylon {idx} at ({px}, {py}) protrudes past/near bottom hull edge at local_y={local_y:.2f} "
                    f"(bot_hw={bot_hw:.2f}m vs base_half_w={base_half_w:.2f}m)",
                )
                self.assertGreater(
                    top_hw,
                    base_half_w + 2.0,
                    f"Pylon {idx} at ({px}, {py}) protrudes near top deck edge at local_y={local_y:.2f}",
                )

            if arm_x < 0.0:
                port_ys.append(py)
            else:
                stbd_ys.append(py)

        self.assertEqual(
            sorted(port_ys),
            sorted(stbd_ys),
            f"Port ({port_ys}) and Starboard ({stbd_ys}) flight-ramp pylons must be mirrored symmetrically",
        )
        self.assertGreaterEqual(len(port_ys), 3, "Each cantilevered launch arm should have >= 3 centered pylons")

    def test_no_stray_viaduct_pier_instances_outside_ramps(self) -> None:
        pids = self.doc["block_part_ids"]
        arms = [
            (float(row[2]), float(row[3]))
            for row in self.doc["instances"]
            if pids[int(row[0])] == "m45_single_wide_carrier_arm_84m"
        ]
        for idx, row in enumerate(self.doc["instances"]):
            pid = pids[int(row[0])]
            if "viaduct_pier" not in pid:
                continue
            px, py = float(row[2]), float(row[3])
            inside_any = False
            for ax, ay in arms:
                local_y = py - ay
                bot_hw = _carrier_arm_84m_bottom_half_width(local_y)
                if bot_hw > 0.0 and abs(px - ax) <= bot_hw:
                    inside_any = True
                    break
            self.assertTrue(
                inside_any,
                f"Authored viaduct_pier instance {idx} ({pid}) at ({px}, {py}) sits outside ramp deck footprint!",
            )

    def test_cpp_manual_support_pylons_and_overhead_trace_contract(self) -> None:
        # Header declarations
        self.assertIn("struct FManualSupportPylon", self.site_h)
        self.assertIn("bool bAutoSupportPylons = true;", self.site_h)
        self.assertIn("TArray<FManualSupportPylon> ManualSupportPylons;", self.site_h)

        # JSON parsing in ASpaceSite::Build
        self.assertIn('TEXT("auto_support_pylons")', self.site_cpp)
        self.assertIn('TEXT("support_pylons")', self.site_cpp)
        self.assertIn('TEXT("deck_z")', self.site_cpp)
        self.assertIn('TEXT("width_m")', self.site_cpp)
        self.assertIn('TEXT("yaw_deg")', self.site_cpp)

        # Manual spawn + early exit when automatic scatter disabled
        self.assertIn("for (const FManualSupportPylon& ManualSpec : ManualSupportPylons)", self.site_cpp)
        self.assertIn("if (!bAutoSupportPylons)", self.site_cpp)

        # Tightened automatic pylon geometry + mandatory upward overhead structure trace
        self.assertIn("WidthCm < 1600.0", self.site_cpp)
        self.assertIn("WidthCm * 0.26", self.site_cpp)
        self.assertIn("FMath::Lerp(-0.34, 0.34, Alpha)", self.site_cpp)
        self.assertIn("SitePylonOverhead", self.site_cpp)
        self.assertIn("OverheadHit.GetActor() == this", self.site_cpp)
        self.assertIn("ECC_Visibility", self.site_cpp)

        # Linux Clang 20 strictness: zero FMath::Hypot
        self.assertNotIn("FMath::Hypot", self.site_h)
        self.assertNotIn("FMath::Hypot", self.site_cpp)
        self.assertNotIn("FMath::Hypot", self.planet_cpp)
        self.assertNotIn("FMath::Hypot", self.showcase_cpp)

    def test_steep_alpine_boulder_grounding_and_slope_cap(self) -> None:
        # Loose boulders and alpine crags on living worlds must never spawn on >34 deg slopes
        # and must embed below the downhill tangent (`BoulderRadiusM * SlopeTan`) plus convex-lip probes.
        self.assertIn("KindMeshRadiusM", self.planet_cpp)
        self.assertIn("KindMeshHeightM", self.planet_cpp)
        self.assertIn("UpdatedStream->KindMeshRadiusM = Stream->KindMeshRadiusM;", self.planet_cpp)
        self.assertIn("UpdatedStream->KindMeshHeightM = Stream->KindMeshHeightM;", self.planet_cpp)
        self.assertIn("Crag.Rules.maxSlopeDeg = bBareWorld ? 64.0 : bHasFoliage ? 34.0 : 54.0;", self.planet_cpp)
        self.assertIn("Rock.Rules.maxSlopeDeg = bHasFoliage ? 34.0 : 70.0;", self.planet_cpp)
        self.assertIn("FMath::Tan(SlopeRad)", self.planet_cpp)
        self.assertIn("BoulderRadiusM * SlopeTan", self.planet_cpp)
        self.assertIn("MaxSlopeDeg > 34.0", self.planet_cpp)
        self.assertIn("MaxSlopeDeg > 28.0", self.planet_cpp)
        self.assertIn("ConvexityDropM", self.planet_cpp)
        self.assertIn("SinkM >= BoulderHeightM * 0.82", self.planet_cpp)

    def test_cloudspire_valley_volumetric_cloud_sea_below_ramps(self) -> None:
        # Valley volumetric cloud sea must anchor strictly below Cloudspire's cantilevered ramps
        # (compensating for SkyAtmosphere's 150 m BottomRadius sink) with denser extinction & lower threshold.
        self.assertIn("ConfigureAlpineValleyCloudSea", self.showcase_cpp)
        self.assertIn("SkyAtmoBottomOffsetKm = 0.15", self.showcase_cpp)
        self.assertIn("CloudTopBelowRampsKm = 0.018", self.showcase_cpp)
        self.assertIn("ValleyCloudThreshold = 0.14f", self.showcase_cpp)
        self.assertIn("ValleyCloudDensity = 0.105f", self.showcase_cpp)
        self.assertIn("SetLayerBottomAltitude(LayerBottomKm)", self.showcase_cpp)
        self.assertIn("SetLayerHeight(LayerHeightKm)", self.showcase_cpp)
        self.assertIn('TEXT("PlanetCenter")', self.showcase_cpp)
        self.assertIn("MarkRenderStateDirty()", self.showcase_cpp)


if __name__ == "__main__":
    unittest.main()
