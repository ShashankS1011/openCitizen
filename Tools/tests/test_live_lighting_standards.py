#!/usr/bin/env python3
"""Track L1 Comprehensive Live Lighting Standards & V7 Ship Lighting Audit Suite.

`Tools/tests/test_live_lighting_standards.py`

Pure CPU verification (< 1s, zero Blender/UE runtime dependency) enforcing:
  1. All 8 V7 ship builders emit landing/approach beams upstream (`sovereign_v7`,
     `foundry_v7`, `bastion_v7` enriched with twin forward -12 deg beams + ventral spots;
     `bastion_v7` expanded to 18-22 interior lamps within `MaxActiveCabinLamps = 24`).
  2. Every interior lamp kind emitted by `sovereign_v7`, `foundry_v7`, and `bastion_v7`
     maps cleanly into `SpaceShipSystems.cpp:ClassifyInteriorLamp()`, and every walkable
     room has >= 1 interior lamp inside its bounding box.
  3. Port Meridian V11 & Mos Karran V4 city lighting baselines & Kharis warm-desert
     palette invariants (zero cool Arden blue exterior lights in Mos Karran).
  4. All 65 Arden & Kharis outposts have valid finite lights, with deep subterranean
     lights (Z < -1 m) across all 6 open-pit mine sites.
  5. C++ hygiene & Seam C contract verification for `SpaceLightingShowcase.cpp`
     (`lighting_live_1..8.png`, `[lighting_live] done`) and `SpaceLightingStandardsTest.cpp`
     (`SpaceGame.Lighting.Standards`).
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SHIPS_V7_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
CONTENT_SHIPS_V7 = REPO_ROOT / "Content" / "Ships" / "V7"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceLightingShowcase.cpp"
STANDARDS_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceLightingStandardsTest.cpp"

VALID_CPP_INTERIOR_LAMP_KINDS = frozenset({
    "cockpit",
    "bridge",
    "cabin",
    "bunk",
    "corridor",
    "engineering",
    "engine",
    "cargo",
    "cargo_ramp",
    "lift_shaft",
    "hangar",
    "hangar_flood",
    "vehicle_hall",
    "vehicle_hall_flood",
})


def _strip_cpp_comments_and_strings(src: str) -> str:
    """Strips C++ line/block comments and string/char literals for accurate delimiter balance checks."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _check_balanced_delimiters(src: str) -> tuple[bool, str]:
    clean = _strip_cpp_comments_and_strings(src)
    pairs = {"{": "}", "(": ")", "[": "]"}
    closing = set(pairs.values())
    stack: list[str] = []
    for ch in clean:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            if not stack or stack[-1] != ch:
                return False, f"unexpected closing delimiter '{ch}'"
            stack.pop()
    if stack:
        return False, f"unclosed delimiters remaining: {stack[-5:]}"
    return True, "ok"


class TestLiveLightingStandards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if str(SHIPS_V7_DIR) not in sys.path:
            sys.path.insert(0, str(SHIPS_V7_DIR))
        import build_bastion_v7
        import build_foundry_v7
        import build_sovereign_v7

        cls.sovereign_rep = build_sovereign_v7.build_sovereign_v7_report_dict()
        cls.foundry_rep = build_foundry_v7.build_foundry_v7_report_dict()
        cls.bastion_rep = build_bastion_v7.build_bastion_v7_report_dict()

    def test_enriched_v7_ship_builders_emit_forward_beams_and_zoned_interior_lamps(self) -> None:
        specs = [
            ("sovereign_v7", self.sovereign_rep, 10, 16, 2),
            ("foundry_v7", self.foundry_rep, 11, 16, 2),
            ("bastion_v7", self.bastion_rep, 18, 22, 2),
        ]
        for ship_id, rep, min_int, max_int, min_fwd_beams in specs:
            lights = rep.get("lights", [])
            landing = [lt for lt in lights if lt.get("kind") == "landing"]
            interior = [lt for lt in lights if lt.get("kind") != "landing"]
            fwd_beams = [lt for lt in landing if float(lt.get("pitch_deg", 0.0)) == -12.0]

            self.assertGreaterEqual(
                len(landing),
                3,
                f"{ship_id}: expected >= 3 landing/approach beams, got {len(landing)}",
            )
            self.assertGreaterEqual(
                len(fwd_beams),
                min_fwd_beams,
                f"{ship_id}: expected >= {min_fwd_beams} forward -12 deg beams, got {len(fwd_beams)}",
            )
            self.assertGreaterEqual(
                len(interior),
                min_int,
                f"{ship_id}: expected >= {min_int} interior lamps, got {len(interior)}",
            )
            self.assertLessEqual(
                len(interior),
                max_int,
                f"{ship_id}: interior lamps ({len(interior)}) should fit target <= {max_int} (<= MaxActiveCabinLamps=24)",
            )
            self.assertIn("forward_beam_m", rep, f"{ship_id}: missing top-level forward_beam_m")
            self.assertIn("landing_lights_m", rep, f"{ship_id}: missing top-level landing_lights_m")
            self.assertEqual(len(rep["landing_lights_m"]), len(landing))

            for lt in interior:
                kind = lt.get("kind", "")
                self.assertIn(
                    kind,
                    VALID_CPP_INTERIOR_LAMP_KINDS,
                    f"{ship_id}: unrecognized interior lamp kind '{kind}' not handled by SpaceShipSystems.cpp",
                )
                pt = lt.get("point", [])
                self.assertEqual(len(pt), 3, f"{ship_id}: malformed light point {pt}")
                self.assertTrue(all(math.isfinite(float(v)) for v in pt))

        # Bastion V7 102 m through-deck hangar must have >= 4 hangar_flood lights
        bastion_floods = [lt for lt in self.bastion_rep["lights"] if lt.get("kind") == "hangar_flood"]
        self.assertGreaterEqual(len(bastion_floods), 4, "bastion_v7: expected >= 4 Deck A hangar_flood lamps")

    def test_all_eight_v7_ship_builders_have_landing_beams_upstream(self) -> None:
        all_eight = (
            "wyvern_v7",
            "shrike_v7",
            "halcyon_v7",
            "bastion_v7",
            "kestrel_v7",
            "sovereign_v7",
            "nightjar_v7",
            "foundry_v7",
        )
        for ship_id in all_eight:
            builder_path = SHIPS_V7_DIR / f"build_{ship_id}.py"
            self.assertTrue(builder_path.is_file(), f"Missing builder: {builder_path}")
            src = builder_path.read_text(encoding="utf-8")
            self.assertIn(
                '"landing"',
                src,
                f"{ship_id}: builder {builder_path.name} missing '\"landing\"' beam light definition!",
            )

    def test_enriched_v7_rooms_have_interior_lamp_coverage_inside_bounds(self) -> None:
        for ship_id, rep in (
            ("sovereign_v7", self.sovereign_rep),
            ("foundry_v7", self.foundry_rep),
            ("bastion_v7", self.bastion_rep),
        ):
            interior = [lt for lt in rep["lights"] if lt.get("kind") != "landing"]
            for rm in rep["rooms"]:
                box = rm["box"]
                f0, f1 = box["f"]
                r0, r1 = box["r"]
                u0, u1 = box["u"]
                hits = [
                    lt
                    for lt in interior
                    if (f0 - 1.5 <= lt["point"][0] <= f1 + 1.5)
                    and (r0 - 1.5 <= lt["point"][1] <= r1 + 1.5)
                    and (u0 - 0.5 <= lt["point"][2] <= u1 + 1.0)
                ]
                self.assertGreaterEqual(
                    len(hits),
                    1,
                    f"{ship_id}: room '{rm['name']}' has ZERO interior lights inside {box}",
                )

    def test_city_lighting_baselines_and_kharis_warm_palette(self) -> None:
        meridian = json.loads((PLACES_DIR / "meridian_v2.json").read_text(encoding="utf-8"))
        mos_karran = json.loads((PLACES_DIR / "mos_karran_v2.json").read_text(encoding="utf-8"))

        m_lights = meridian.get("lights", [])
        m_ext = [lt for lt in m_lights if lt.get("kind") != "interior_warm_glow" and lt.get("point")]
        self.assertGreaterEqual(len(m_lights), 550, "meridian_v2.json expected >= 550 authored lights")
        self.assertGreaterEqual(len(m_ext), 150, "meridian_v2.json expected >= 150 exterior lights")
        for nbh_key, nbh in meridian.get("v10_neighborhood_anchors", {}).items():
            ox, oy = nbh["origin"][:2]
            nearest = min(math.hypot(ox - lt["point"][0], oy - lt["point"][1]) for lt in m_ext)
            self.assertLessEqual(
                nearest,
                25.0,
                f"Meridian hero neighborhood '{nbh_key}' is {nearest:.1f} m from nearest exterior lamp",
            )

        k_lights = mos_karran.get("lights", [])
        k_ext = [lt for lt in k_lights if lt.get("kind") != "interior_warm_glow" and lt.get("point")]
        self.assertGreaterEqual(len(k_lights), 220, "mos_karran_v2.json expected >= 220 authored lights")
        for pad in mos_karran.get("pads", []):
            px, py = pad["centre"][:2]
            nearest = min(math.hypot(px - lt["point"][0], py - lt["point"][1]) for lt in k_ext)
            self.assertLessEqual(nearest, 5.0, f"Mos Karran pad '{pad.get('name')}' unlit ({nearest:.1f} m)")

        cool_kharis = [
            lt.get("kind")
            for lt in k_ext
            if len(lt.get("colour", [])) >= 3 and float(lt["colour"][2]) > float(lt["colour"][0]) * 0.72
        ]
        self.assertEqual(
            len(cool_kharis),
            0,
            f"Mos Karran must use strictly warm desert exterior lighting; found cool lamps: {cool_kharis[:5]}",
        )

    def test_all_65_outposts_have_valid_lights_and_subsurface_mine_lighting(self) -> None:
        arden_files = sorted(PLACES_DIR.glob("arden_loc_*.json"))
        kharis_files = sorted(PLACES_DIR.glob("kharis_loc_*.json"))
        self.assertEqual(len(arden_files), 50)
        self.assertEqual(len(kharis_files), 15)

        mine_sites = {
            "arden_loc_37.json",
            "arden_loc_38.json",
            "arden_loc_39.json",
            "arden_loc_45.json",
            "arden_loc_46.json",
            "kharis_loc_14.json",
        }
        for path in arden_files + kharis_files:
            data = json.loads(path.read_text(encoding="utf-8"))
            lights = data.get("lights", [])
            self.assertGreaterEqual(len(lights), 2, f"{path.name}: expected >= 2 lights, got {len(lights)}")
            for lt in lights:
                pt = lt.get("point", [])
                self.assertEqual(len(pt), 3, f"{path.name}: invalid light point {pt}")
                self.assertTrue(all(math.isfinite(float(v)) for v in pt), f"{path.name}: non-finite light point")
                lum = float(lt.get("lumens_suggested", lt.get("lumens", 1.0)))
                self.assertGreater(lum, 0.0, f"{path.name}: non-positive light lumens")
            if path.name in mine_sites:
                sub_lights = [lt for lt in lights if float(lt["point"][2]) < -1.0]
                self.assertGreaterEqual(
                    len(sub_lights),
                    10,
                    f"{path.name}: open-pit mine expected >= 10 subsurface lights (Z < -1 m), got {len(sub_lights)}",
                )

    def test_cpp_showcase_and_standards_test_contract_and_syntax_hygiene(self) -> None:
        for path in (SHOWCASE_CPP, STANDARDS_TEST_CPP):
            self.assertTrue(path.is_file(), f"Missing C++ file: {path}")
            src = path.read_text(encoding="utf-8")
            ok, msg = _check_balanced_delimiters(src)
            self.assertTrue(ok, f"{path.name}: unbalanced delimiters ({msg})")

        showcase_src = SHOWCASE_CPP.read_text(encoding="utf-8")
        self.assertIn("namespace SpaceLightingShowcaseDetail", showcase_src)
        self.assertIn("void Tick(FContext& Ctx, const float DeltaSeconds)", showcase_src)
        self.assertIn("[lighting_live] done", showcase_src)
        self.assertIn("-SunElevation=", showcase_src)
        for shot_num in range(1, 9):
            self.assertIn(f"lighting_live_{shot_num}.png", showcase_src)

        test_src = STANDARDS_TEST_CPP.read_text(encoding="utf-8")
        self.assertIn("SpaceGame.Lighting.Standards", test_src)
        self.assertIn("#if WITH_DEV_AUTOMATION_TESTS", test_src)
        self.assertIn("EvalExposureMinEV100", test_src)
        self.assertIn("ClassifyBuildingPalette", test_src)

    def test_exposure_curve_monotonic_zero_nan(self) -> None:
        def smoothstep(a: float, b: float, x: float) -> float:
            t = max(0.0, min(1.0, (x - a) / (b - a)))
            return t * t * (3.0 - 2.0 * t)

        prev_ev = 0.0
        for deg in range(-45, 76, 3):
            night = 1.0 - smoothstep(-0.105, 0.139, math.sin(math.radians(deg)))
            out_ev = 12.6 + (6.8 - 12.6) * night
            in_ev = 8.8 + (7.2 - 8.8) * night
            self.assertTrue(math.isfinite(out_ev) and math.isfinite(in_ev))
            self.assertGreaterEqual(out_ev, prev_ev - 1e-9)
            self.assertGreaterEqual(out_ev, 6.8 - 1e-6)
            self.assertLessEqual(out_ev, 12.6 + 1e-6)
            self.assertGreaterEqual(in_ev, 7.2 - 1e-6)
            self.assertLessEqual(in_ev, 8.8 + 1e-6)
            prev_ev = out_ev

    def test_underworld_interior_lighting_contrast_and_sleeper_squat_mid_room_density(self) -> None:
        city_gen_dir = REPO_ROOT / "Tools" / "sites" / "city_gen"
        if str(city_gen_dir) not in sys.path:
            sys.path.insert(0, str(city_gen_dir))
        import interior_floorplan_grammar as grammar

        # 1. Verify Underworld 5200K cool gritty overhead + 2600K amber task pools vs Luxury warm 3000K gallery
        lux_prof = grammar._resolve_room_lighting_profile("luxury_corporate_tower", "reception_lobby", "luxury")
        uw_prof = grammar._resolve_room_lighting_profile("seedy_tenement_den", "sleeper_squat_unit", "seedy")
        kh_prof = grammar._resolve_room_lighting_profile("kharis_bazaar_cantina", "kharis_cantina_hall", "mid_tier")

        self.assertEqual(lux_prof["kelvin"], 3000)
        self.assertEqual(uw_prof["kelvin"], 5200)
        self.assertEqual(uw_prof["task_kelvin"], 2600)
        self.assertGreater(uw_prof["color_rgb"][2], uw_prof["color_rgb"][0], "Underworld overhead must be cool 5200K cyan/fluorescent")
        self.assertGreater(uw_prof["task_rgb"][0], uw_prof["task_rgb"][2] * 2.0, "Underworld task pool must be warm 2600K amber")
        self.assertLessEqual(
            uw_prof["lumens"],
            lux_prof["lumens"] * 0.45,
            f"Underworld lumens ({uw_prof['lumens']}) must be distinctly dimmer than Luxury ({lux_prof['lumens']}) for moody luma 65..95",
        )
        self.assertEqual(uw_prof["target_luma_band"], [65, 95])
        self.assertEqual(lux_prof["target_luma_band"], [115, 140])
        self.assertEqual(kh_prof["kelvin"], 2400)
        self.assertLessEqual(kh_prof["color_rgb"][2], kh_prof["color_rgb"][0] * 0.50, "Kharis must stay strictly warm desert lantern")

        # 2. Synthesize an upper-floor Underworld Tenement (sleeper_squat_unit rooms) and verify
        #    fluorescent_5200k_tube + amber_2600k_task_pool fixtures AND mid-room squat furniture!
        bundle, _ = grammar.generate_floor_plan(
            unit_id="bldg_test_underworld_u0",
            floor_idx=1,
            floor_count=3,
            bounds_xy=(-7.5, 7.5, -6.0, 6.0),
            z0=3.4,
            z1=6.6,
            origin=(0.0, 0.0, 0.0),
            yaw_deg=0.0,
            archetype="underworld_alley_tenement",
            theme="underworld_grunge",
            planet_theme="temperate_metropolis",
            material_palette="underworld_grunge",
            wealth=0.18,
            seediness=0.88,
            wealth_tier="seedy",
            lighting_kelvin=5200,
            light_rgb=(0.76, 0.93, 0.98),
            accent_rgb=(1.00, 0.64, 0.26),
            primary_part="mku_tenement_block",
            secondary_part="mku_tenement_block",
            ue_mesh_paths={},
            seed_int=4006,
        )
        squat_rooms = [rm for rm in bundle["rooms"] if rm["role"] == "sleeper_squat_unit"]
        self.assertGreaterEqual(len(squat_rooms), 2, "Expected >= 2 sleeper_squat_unit rooms on upper tenement floor")

        detail_mats = {sd.get("material") for sd in bundle["structural_details"]}
        self.assertIn("fluorescent_5200k_tube", detail_mats)
        self.assertIn("amber_2600k_task_pool", detail_mats)

        # Verify large squats have genuine mid-room furniture (not just wall-hugging perimeter props!)
        mid_room_prop_hits = 0
        for rm in squat_rooms:
            x0, y0, _, x1, y1, _ = rm["local_aabb"]
            rw, rd = x1 - x0, y1 - y0
            cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            rm_props = [p for p in bundle["props"] if p["room_id"] == rm["room_id"]]
            self.assertGreaterEqual(len(rm_props), 4, f"{rm['room_id']} too sparse ({len(rm_props)} props)")
            for p in rm_props:
                px, py = p["local_pos"][0], p["local_pos"][1]
                # Inside central 55% band of room (away from all 4 walls)
                if abs(px - cx) <= 0.30 * rw and abs(py - cy) <= 0.30 * rd:
                    mid_room_prop_hits += 1
        self.assertGreaterEqual(
            mid_room_prop_hits,
            len(squat_rooms),
            f"Large sleeper_squat_unit rooms must have mid-room props (got {mid_room_prop_hits} across {len(squat_rooms)} squats)",
        )


if __name__ == "__main__":
    unittest.main()
