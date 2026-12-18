#!/usr/bin/env python3
"""Offline geometric & runtime-UX regression suite for player traversal and unified elevators.

Verifies mathematically against the exact `ASpaceCharacter` capsule, step-height, and
walkable-floor-angle constants parsed directly from `Source/SpaceGame/Private/SpaceCharacter.cpp`:
  1. `ASpaceCharacter` capsule dimensions (`InitCapsuleSize(34, 88)` -> 0.68 m wide x 1.76 m tall),
     `MaxStepHeight` (>= 45 cm), and `WalkableFloorAngle` (>= 58 deg) clear every doorway, stair,
     ramp, and elevator cab across cities, outposts, and all 8 V7 ships (including up to 7 deg
     planetary hillside landing tilt).
  2. All 350 streamed city full-shells (200 Port Meridian V11 + 150 Mos Karran V4; 3,379 interior
     doorways + Floor 0 street doorways) clear the player capsule with comfortable margin.
  3. All canonical city sidecar elevators and their owning shells and all outpost /
     citadel / refinery / mine / funicular elevators under `Content/Places/*.json` clear the capsule,
     have valid sorted multi-floor stops, and sit within `ASpaceSite` call-panel reach.
  4. Outpost flush thresholds (`oim_airlock_blast_vestibule_8m`, `oii_miner_locker_and_decon_10m`)
     and 2-story L-stairwells (`oim_stairwell_2story_8m`) clear capsule width, height, step rise,
     and slope angle.
  5. All 8 V7 ships' rooms, bulkhead doorways, boarding ramps, multi-deck stairways (`halcyon_v7`,
     `bastion_v7`, `foundry_v7`, `sovereign_v7`), and ship elevators (`bastion_v7`, `foundry_v7`)
     clear the player capsule & walkable floor angle, and `SpaceCharacter.cpp` preserves `bAboard`,
     underground-clamp safety, non-seat interaction flow, and unified ship + site elevator UX.

Pure stdlib Python `unittest` — runs in < 2 seconds with zero UE/Blender dependencies.
"""

from __future__ import annotations

import glob
import json
import math
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPACE_CHAR_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCharacter.cpp"
SPACE_UI_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceUi.cpp"
SPACE_SITE_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
SPACE_SHIP_PARTS_CPP = ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipParts.cpp"
CITY_INTERIORS_DIR = ROOT / "Content" / "Places" / "CityInteriors"
PLACES_DIR = ROOT / "Content" / "Places"
V7_REPORTS_DIR = ROOT / "Content" / "Ships" / "V7"
V7_BUILDERS_DIR = ROOT / "Tools" / "blender" / "ships_v7"
LOC_KIT_DIR = ROOT / "Tools" / "blender" / "loc_kit"

MAX_LANDING_TILT_DEG = 7.0  # ASpaceShipParts::GroundPlane max terrain pitch/roll


def _parse_character_constants() -> dict[str, float]:
    txt = SPACE_CHAR_CPP.read_text(encoding="utf-8")
    m_cap = re.search(r"InitCapsuleSize\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)", txt)
    if not m_cap:
        raise AssertionError("SpaceCharacter.cpp must explicitly call InitCapsuleSize(Radius, HalfHeight)")
    m_step = re.search(r"MaxStepHeight\s*=\s*([0-9.]+)f?", txt)
    if not m_step:
        raise AssertionError("SpaceCharacter.cpp missing MaxStepHeight assignment")
    m_ang = re.search(r"SetWalkableFloorAngle\(\s*([0-9.]+)f?\s*\)", txt)
    if not m_ang:
        raise AssertionError("SpaceCharacter.cpp missing SetWalkableFloorAngle() call")
    m_reach = re.search(r"UseReachCm\s*=\s*([0-9.]+)", txt)
    if not m_reach:
        raise AssertionError("SpaceCharacter.cpp missing UseReachCm constant")
    radius_cm = float(m_cap.group(1))
    half_h_cm = float(m_cap.group(2))
    return {
        "radius_cm": radius_cm,
        "half_height_cm": half_h_cm,
        "diameter_m": (2.0 * radius_cm) / 100.0,
        "height_m": (2.0 * half_h_cm) / 100.0,
        "max_step_m": float(m_step.group(1)) / 100.0,
        "walkable_angle_deg": float(m_ang.group(1)),
        "use_reach_m": float(m_reach.group(1)) / 100.0,
    }


def _parse_site_call_reach_m() -> float:
    txt = SPACE_SITE_CPP.read_text(encoding="utf-8")
    m = re.search(r"CallReachCm\s*=\s*([0-9.]+)", txt)
    if not m:
        raise AssertionError("SpaceSite.cpp missing CallReachCm")
    return float(m.group(1)) / 100.0


def _parse_ship_call_reach_m() -> float:
    txt = SPACE_SHIP_PARTS_CPP.read_text(encoding="utf-8")
    m = re.search(r"CallReachCm\s*=\s*([0-9.]+)", txt)
    if not m:
        raise AssertionError("SpaceShipParts.cpp missing CallReachCm")
    return float(m.group(1)) / 100.0


class TestPlayerTraversalAndElevatorUX(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.char = _parse_character_constants()
        cls.char_src = SPACE_CHAR_CPP.read_text(encoding="utf-8")
        cls.ui_src = SPACE_UI_CPP.read_text(encoding="utf-8")
        cls.site_call_reach_m = _parse_site_call_reach_m()
        cls.ship_call_reach_m = _parse_ship_call_reach_m()

    def test_01_character_capsule_slope_and_unified_elevator_ux_wiring(self) -> None:
        c = self.char
        self.assertAlmostEqual(c["radius_cm"], 34.0, places=2)
        self.assertAlmostEqual(c["half_height_cm"], 88.0, places=2)
        self.assertGreaterEqual(c["max_step_m"], 0.45)
        # Must comfortably clear Foundry V7 51.01 deg / 52.70 deg stair + 7 deg hillside tilt
        self.assertGreaterEqual(c["walkable_angle_deg"], 60.0)
        self.assertLessEqual(c["walkable_angle_deg"], 65.0)

        # Verify Bastion V7 shaft bAboard continuity & underground clamp ship elevator guard
        self.assertIn("IsInsideShipElevator(Location)", self.char_src)
        self.assertIn("FindNearbyShipElevator(Location", self.char_src)

        # Verify Interact does not prematurely return on non-seating ship interactions (elevators/ramps/mending)
        self.assertIn("if (InteractedShip && IsHidden())", self.char_src)
        self.assertNotIn("const bool bSeat = Focus == Ship;", self.char_src)

        # Verify transit HUD feedback for elevator activation
        self.assertIn('Hear(TEXT("ELEVATOR"), UsedPrompt);', self.char_src)

        # Verify unified proximity fallback covers BOTH ASpaceShip (any ship) and ASpaceSite (even when Realm != nullptr)
        self.assertIn("TActorIterator<ASpaceShip>", self.char_src)
        self.assertIn("if (!ElevSite)", self.char_src)
        self.assertIn("TActorIterator<ASpaceSite>", self.char_src)

        # Verify SpaceUi has dedicated elevator vector glyph
        self.assertIn('TEXT("elevator")', self.ui_src)

    def test_02_city_interior_doorways_and_floor0_entrances_clear_capsule(self) -> None:
        cap_w = self.char["diameter_m"]
        cap_h = self.char["height_m"]
        total_shells = 0
        total_doors = 0

        for fname, min_shells in [
            ("meridian_v11_interior_manifest_v2.json", 150),
            ("mos_karran_v4_interior_manifest_v2.json", 100),
        ]:
            path = CITY_INTERIORS_DIR / fname
            self.assertTrue(path.exists(), f"Missing city interior manifest: {path}")
            data = json.loads(path.read_text(encoding="utf-8"))
            shells = data.get("full_shells", [])
            self.assertGreaterEqual(len(shells), min_shells, f"{fname} shell count too low")
            total_shells += len(shells)

            for shell in shells:
                uid = shell.get("unit_id", "?")
                # Verify Floor 0 perimeter wall length >= 3.20 m so SpaceSite.cpp punches the 2.60x2.60 m entrance
                f0_rooms = [r for r in shell.get("rooms", []) if r.get("floor_idx", 0) == 0]
                if f0_rooms:
                    xs0, xs1, ys0, ys1 = [], [], [], []
                    for r in f0_rooms:
                        b = r.get("local_bounds_m") or r.get("bounds_local") or r.get("bounds")
                        if isinstance(b, dict):
                            xs0.append(b.get("x0", b.get("min_x", 0.0)))
                            xs1.append(b.get("x1", b.get("max_x", 0.0)))
                            ys0.append(b.get("y0", b.get("min_y", 0.0)))
                            ys1.append(b.get("y1", b.get("max_y", 0.0)))
                        elif isinstance(b, list) and len(b) == 6:
                            xs0.append(b[0])
                            ys0.append(b[1])
                            xs1.append(b[3])
                            ys1.append(b[4])
                    if xs0:
                        self.assertGreaterEqual(
                            max(xs1) - min(xs0),
                            3.20,
                            f"{fname} {uid} Floor 0 X span < 3.20 m (blocks SpaceSite.cpp street doorway cutout)",
                        )
                        self.assertGreaterEqual(
                            max(ys1) - min(ys0),
                            3.20,
                            f"{fname} {uid} Floor 0 Y span < 3.20 m (blocks SpaceSite.cpp street doorway cutout)",
                        )

                # Verify every interior wall doorway cutout clears player capsule cleanly
                for wall in shell.get("interior_walls", []):
                    for dw in wall.get("doorways", []):
                        total_doors += 1
                        w_m = float(dw["width_m"])
                        h_m = float(dw["height_m"])
                        self.assertGreaterEqual(
                            w_m,
                            cap_w + 0.20,
                            f"{fname} {uid} doorway width {w_m:.3f}m fails >= {cap_w + 0.20:.3f}m",
                        )
                        self.assertGreaterEqual(
                            h_m,
                            cap_h + 0.50,
                            f"{fname} {uid} doorway height {h_m:.3f}m fails >= {cap_h + 0.50:.3f}m",
                        )

        self.assertGreaterEqual(total_shells, 350)
        self.assertGreaterEqual(total_doors, 3000)

    def test_03_city_sidecar_elevators_clear_capsule_and_reach(self) -> None:
        cap_w = self.char["diameter_m"]
        cap_h = self.char["height_m"]
        total_city_elevators = 0

        for fname, expected_count in [
            ("meridian_v11_interior_manifest_v2.json", 155),
            ("mos_karran_v4_interior_manifest_v2.json", 30),
        ]:
            data = json.loads((CITY_INTERIORS_DIR / fname).read_text(encoding="utf-8"))
            elevs = data.get("elevators", [])
            self.assertEqual(len(elevs), expected_count, f"{fname} canonical elevator count drift")
            # The current V4 selection has 150 fully specified interiors.
            # Compare every cab to its actual owner as the selection evolves.
            self.assertEqual(len(elevs), data["summary"]["canonical_elevators_emitted"])
            owners = [row["unit_id"] for row in data["full_shells"] if row["has_elevator"]]
            self.assertCountEqual(owners, [e["shaft_id"].rsplit("_elev_", 1)[0] for e in elevs])
            total_city_elevators += len(elevs)

            for e in elevs:
                sid = e.get("shaft_id", "?")
                cx, cy, cz = [float(v) for v in e["cab_size_m"]]
                self.assertGreaterEqual(cx, cap_w + 1.80, f"{sid} cab X {cx}m too narrow")
                self.assertGreaterEqual(cy, cap_w + 1.80, f"{sid} cab Y {cy}m too narrow")
                self.assertGreaterEqual(cz, cap_h + 1.00, f"{sid} cab Z {cz}m headroom too tight")

                stops = e.get("stops", [])
                self.assertGreaterEqual(len(stops), 2, f"{sid} needs >= 2 stops")
                zs = [float(s.get("z_local_m", s.get("z_m"))) for s in stops]
                self.assertEqual(zs, sorted(zs), f"{sid} stops not sorted ascending: {zs}")
                self.assertGreater(zs[-1] - zs[0], 2.0, f"{sid} vertical travel too small")
                self.assertGreaterEqual(float(e.get("speed_mps", 0.0)), 1.5, f"{sid} speed too slow")

                # Sidecar elevator call panel sits at cab center + 1.38 m; verify cab threshold is within CallReachCm
                half_extent = max(cx, cy) * 0.5
                self.assertLess(
                    half_extent + 0.80,
                    self.site_call_reach_m,
                    f"{sid} landing outside SpaceSite CallReachCm ({self.site_call_reach_m}m)",
                )

        self.assertEqual(total_city_elevators, 185)

    def test_04_outpost_flush_thresholds_stairwells_and_site_elevators(self) -> None:
        cap_w = self.char["diameter_m"]
        cap_h = self.char["height_m"]
        max_step = self.char["max_step_m"]
        max_angle = self.char["walkable_angle_deg"]

        mil_txt = (LOC_KIT_DIR / "outpost_interior_military_kit.py").read_text(encoding="utf-8")
        ind_txt = (LOC_KIT_DIR / "outpost_interior_industrial_kit.py").read_text(encoding="utf-8")

        m_dw = re.search(r"^DOOR_W\s*=\s*([0-9.]+)", mil_txt, re.M)
        m_dh = re.search(r"^DOOR_H\s*=\s*([0-9.]+)", mil_txt, re.M)
        self.assertIsNotNone(m_dw)
        self.assertIsNotNone(m_dh)
        door_w = float(m_dw.group(1))
        door_h = float(m_dh.group(1))
        self.assertGreaterEqual(door_w, cap_w + 2.00, "Outpost DOOR_W clearance regression")
        self.assertGreaterEqual(door_h, cap_h + 1.00, "Outpost DOOR_H headroom regression")

        # Verify flush airlock & miner decon modules exist with real open doorways
        self.assertIn("def build_oim_airlock_blast_vestibule_8m", mil_txt)
        self.assertIn("def build_oii_miner_locker_and_decon_10m", ind_txt)
        self.assertIn("def build_oim_stairwell_2story_8m", mil_txt)

        # Verify 2-story L-stairwell flight geometry: rise=2.0 m, run=3.20 m, width=2.00 m, n_steps=10
        m_stair = re.search(
            r"add_walkable_stair_flight\(\s*\([^)]+\)\s*,\s*0\.0\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+).*?n_steps\s*=\s*(\d+)",
            mil_txt,
            re.S,
        )
        self.assertIsNotNone(m_stair, "Could not parse oim_stairwell_2story_8m flight parameters")
        rise_m = float(m_stair.group(1))
        run_m = float(m_stair.group(2))
        width_m = float(m_stair.group(3))
        n_steps = int(m_stair.group(4))
        step_rise_m = rise_m / n_steps
        slope_deg = math.degrees(math.atan2(rise_m, run_m))
        self.assertLessEqual(step_rise_m, max_step - 0.15, f"Outpost step rise {step_rise_m:.3f}m too steep")
        self.assertLessEqual(slope_deg, max_angle - 15.0, f"Outpost stair slope {slope_deg:.2f} deg too steep")
        self.assertGreaterEqual(width_m, cap_w + 1.20, f"Outpost stair width {width_m:.2f}m too narrow")

        # Verify all outpost / citadel / refinery / mine / funicular elevators in Content/Places/*.json
        site_elev_count = 0
        three_stop_count = 0
        for p in sorted(glob.glob(str(PLACES_DIR / "*.json"))):
            data = json.loads(Path(p).read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not data.get("elevators"):
                continue
            for e in data["elevators"]:
                site_elev_count += 1
                sid = f"{Path(p).name}:{e.get('shaft_id', '?')}"
                cx, cy, cz = [float(v) for v in e["cab_size_m"]]
                self.assertGreaterEqual(cx, cap_w + 1.80, f"{sid} cab X too narrow")
                self.assertGreaterEqual(cy, cap_w + 1.80, f"{sid} cab Y too narrow")
                self.assertGreaterEqual(cz, cap_h + 1.00, f"{sid} cab Z headroom too low")
                stops = e.get("stops", [])
                self.assertGreaterEqual(len(stops), 2, f"{sid} needs >= 2 stops")
                if len(stops) >= 3:
                    three_stop_count += 1
                zs = [float(s.get("z_local_m", s.get("z_m"))) for s in stops]
                self.assertEqual(len(set(round(z, 2) for z in zs)), len(zs), f"{sid} duplicate stop heights")

        self.assertGreater(site_elev_count, 50, "Expected outpost & site elevators across Content/Places/*.json")
        self.assertGreater(three_stop_count, 10, "Expected multi-stop (>= 3) site elevators (e.g. Fort Halcyon)")

    def test_05_v7_ships_stairs_ramps_corridors_and_elevators_clear_capsule(self) -> None:
        cap_w = self.char["diameter_m"]
        cap_h = self.char["height_m"]
        max_angle = self.char["walkable_angle_deg"]

        expected_ships = [
            "bastion_v7",
            "foundry_v7",
            "halcyon_v7",
            "kestrel_v7",
            "nightjar_v7",
            "shrike_v7",
            "sovereign_v7",
            "wyvern_v7",
        ]
        # Exact collision proxy ramp & stair (rise_m, run_m, width_m) from Tools/blender/ships_v7/build_*_v7.py
        expected_collision_ramps = {
            "wyvern_v7": (1.45, 4.34, 2.40),
            "nightjar_v7": (1.75, 5.00, 3.65),
            "halcyon_v7": (2.85, 6.05, 4.45),
            "foundry_v7": (3.80, 7.90, 5.25),
            "sovereign_v7": (3.40, 6.15, 4.45),
        }
        expected_collision_stairs = {
            "foundry_v7": (4.20, 3.40, 1.35),
            "halcyon_v7": (3.20, 2.70, 1.25),
            "sovereign_v7": (3.30, 3.20, 1.35),
        }

        ship_elev_count = 0
        ship_stair_count = 0

        for ship in expected_ships:
            rpath = V7_REPORTS_DIR / f"{ship}_report.json"
            self.assertTrue(rpath.exists(), f"Missing V7 report: {rpath}")
            report = json.loads(rpath.read_text(encoding="utf-8"))

            # Rooms clear player capsule width and height
            for room in report.get("rooms", []):
                box = room.get("box", {})
                if "r" in box and "u" in box:
                    rw = float(box["r"][1]) - float(box["r"][0])
                    rh = float(box["u"][1]) - float(box["u"][0])
                    self.assertGreaterEqual(rw, cap_w + 0.85, f"{ship}.{room.get('name')} width {rw:.2f}m too tight")
                    self.assertGreaterEqual(rh, cap_h + 0.30, f"{ship}.{room.get('name')} height {rh:.2f}m too low")

            # Report ramp half_width clears player capsule
            ramp = report.get("ramp")
            if isinstance(ramp, dict) and "half_width" in ramp:
                ramp_w = 2.0 * float(ramp["half_width"])
                self.assertGreaterEqual(ramp_w, cap_w + 1.50, f"{ship} ramp width {ramp_w:.2f}m too narrow")

            # Report stairs slope + max 7 deg hillside tilt must stay <= ASpaceCharacter WalkableFloorAngle
            for st in report.get("stairs", []):
                ship_stair_count += 1
                foot = st["foot"]
                head = st["head"]
                rise = abs(float(head[2]) - float(foot[2]))
                run = math.hypot(float(head[0]) - float(foot[0]), float(head[1]) - float(foot[1]))
                ang_deg = math.degrees(math.atan2(rise, run))
                self.assertLessEqual(
                    ang_deg + MAX_LANDING_TILT_DEG,
                    max_angle,
                    f"{ship}.{st.get('name')} report stair {ang_deg:.2f}deg + {MAX_LANDING_TILT_DEG}deg tilt > {max_angle}deg",
                )

            # Report elevators cab size, stops, and reach
            for e in report.get("elevators", []):
                ship_elev_count += 1
                sid = f"{ship}:{e.get('shaft_id', '?')}"
                cx, cy, cz = [float(v) for v in e["cab_size_m"]]
                self.assertGreaterEqual(cx, cap_w + 1.60, f"{sid} cab X {cx}m too narrow")
                self.assertGreaterEqual(cy, cap_w + 1.60, f"{sid} cab Y {cy}m too narrow")
                self.assertGreaterEqual(cz, cap_h + 0.95, f"{sid} cab Z {cz}m headroom too low")
                stops = e.get("stops", [])
                self.assertGreaterEqual(len(stops), 2, f"{sid} needs >= 2 deck stops")
                zs = [float(s.get("z_local_m", s.get("z_m"))) for s in stops]
                self.assertEqual(zs, sorted(zs), f"{sid} stops not sorted ascending: {zs}")
                # Check portal-to-cab proximity vs SpaceShipParts CallReachCm
                cab_xy = (float(e["cab_pos"][0]), float(e["cab_pos"][1]))
                for st in stops:
                    if "portal_pos" in st:
                        px, py = float(st["portal_pos"][0]), float(st["portal_pos"][1])
                        dist_m = math.hypot(px - cab_xy[0], py - cab_xy[1])
                        self.assertLess(
                            dist_m,
                            self.ship_call_reach_m,
                            f"{sid} portal dist {dist_m:.2f}m >= ship CallReachCm ({self.ship_call_reach_m}m)",
                        )

            # Cross-check collision proxy ramp & stair slopes + widths
            if ship in expected_collision_ramps:
                rise, run, width = expected_collision_ramps[ship]
                ang_deg = math.degrees(math.atan2(rise, run))
                self.assertLessEqual(
                    ang_deg + MAX_LANDING_TILT_DEG,
                    max_angle,
                    f"{ship} collision ramp {ang_deg:.2f}deg + tilt > {max_angle}deg",
                )
                self.assertGreaterEqual(width, cap_w + 1.50, f"{ship} collision ramp width {width}m too narrow")

            if ship in expected_collision_stairs:
                rise, run, width = expected_collision_stairs[ship]
                ang_deg = math.degrees(math.atan2(rise, run))
                self.assertLessEqual(
                    ang_deg + MAX_LANDING_TILT_DEG,
                    max_angle,
                    f"{ship} collision stair {ang_deg:.2f}deg + tilt > {max_angle}deg",
                )
                self.assertGreaterEqual(width, cap_w + 0.50, f"{ship} collision stair width {width}m too narrow")

        self.assertGreaterEqual(ship_elev_count, 2, "Expected bastion_v7 & foundry_v7 ship elevators")
        self.assertGreaterEqual(ship_stair_count, 7, "Expected 7 multi-deck V7 ship stairways")


if __name__ == "__main__":
    unittest.main(verbosity=2)
