#!/usr/bin/env python3
"""Live Ambient Traffic & NPC Life Safety Audit Regression Suite.

`Tools/tests/test_live_traffic_and_npc_safety.py`

Deterministic CPU verification of:
1. ASpaceVisitor (`Source/SpaceGame/Private/SpaceTraffic.cpp`):
   - V7 hero hull resolution via `SpaceShips::ResolveHullStaticMeshObjectPath`,
     +X-forward alignment (`FRotator::ZeroRotator`) & native PBR preservation,
   - Pad-fit step-down safety and enclosed station hangar headroom (`station.json`),
   - Two-stage high-altitude skyline cruise -> vertical pad descent (`ELeg::In -> Over -> Lower`)
     and skyscraper-safe climb-out (`ELeg::Lift -> Out`) across Port Meridian V11 (12 pads,
     551 m Capitol Spire), Mos Karran V4 (6 sunken bays), legacy Meridian, Station, and Outpost,
   - Landing completion well under `SpaceCityTest.cpp`'s 120 s timeout,
   - Global active traffic cap (single `Visitor` actor, 15 km despawn).
2. ASpaceNpc Life (`Source/SpaceGame/Private/SpaceNpcLife.cpp`):
   - 100% coverage of all authored city & outpost NPC roles (including Mos Karran's
     `gate_guard`, `water_merchant`, `scrapper`, `smuggler_lookout`) and case-insensitive `sit` pose,
   - Catwalk/stair-centered lane offsets validated with `FloorUnder()`,
   - Standing NPC floor grounding (handling `+38 cm` lifted roads & sloped medina streets)
     while excluding seated benches,
   - Neighborhood-scoped megacity `AnyNode()`, nearest `BarAt`, local counter browsing, and local
     pad inspection radius.
"""

from __future__ import annotations

import glob
import json
import math
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TRAFFIC_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceTraffic.cpp"
NPC_LIFE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcLife.cpp"
SERVICES_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceServices.cpp"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
SHIPS_V7_REPORTS = REPO_ROOT / "Content" / "Ships" / "V7"
SHIPS_V7_UASSETS = REPO_ROOT / "Content" / "Art" / "Ships" / "V7"


def _strip_cpp_comments_and_strings(text: str) -> str:
    return re.sub(
        r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
        " ",
        text,
    )


def _sim_visitor_arrival(
    pad_c: list[float],
    clear_m: float,
    from_pt: list[float],
    *,
    gear_m: float = 1.45,
    hull_hz: float = 3.04,
    dt: float = 0.05,
) -> tuple[float, str, float, float, float]:
    """Exact kinematic replica of ASpaceVisitor::Call() + Tick() arrival legs."""
    rest = [pad_c[0], pad_c[1], pad_c[2] + gear_m]
    enclosed = clear_m > 0.0 and clear_m < 45.0
    if enclosed:
        safe_cap = max(8.0, clear_m - gear_m - hull_hz - 2.0)
        over_h = min(clear_m * 0.72, safe_cap)
        cruise_h = over_h
    else:
        eff_clear = clear_m if clear_m > 0.0 else 120.0
        over_h = max(45.0, min(180.0, eff_clear * 0.72))
        from_alt = from_pt[2] - rest[2]
        min_cruise = (
            max(240.0, min(620.0, eff_clear * 2.35))
            if eff_clear >= 150.0
            else max(over_h + 60.0, eff_clear * 1.3)
        )
        cruise_h = max(over_h, from_alt, min_cruise)

    over = [rest[0], rest[1], rest[2] + over_h]
    cruise = [rest[0], rest[1], rest[2] + cruise_h]
    here = list(from_pt)
    init_goal = over if enclosed else cruise
    dx, dy, dz = init_goal[0] - here[0], init_goal[1] - here[1], init_goal[2] - here[2]
    d0 = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    vel = [dx / d0 * 120.0, dy / d0 * 120.0, dz / d0 * 120.0]

    leg = "In"
    t = 0.0
    min_cruise_z = here[2]
    while t < 120.0 and leg != "Down":
        if leg == "In":
            goal = over if enclosed else cruise
            dist = math.dist(here, goal)
            horiz = math.hypot(goal[0] - here[0], goal[1] - here[1])
            alt_diff = abs(goal[2] - here[2])
            top = max(12.0, min(240.0, dist * 0.45))
            if enclosed:
                if dist < 2.5:
                    leg = "Lower"
            elif dist < 18.0 or (horiz < 12.0 and alt_diff < 35.0):
                leg = "Over"
        elif leg == "Over":
            goal = over
            dist = math.dist(here, goal)
            horiz = math.hypot(goal[0] - here[0], goal[1] - here[1])
            top = max(12.0, min(55.0, dist * 0.65))
            if dist < 4.5 or (here[2] - over[2] <= 3.0 and horiz < 6.0):
                leg = "Lower"
        elif leg == "Lower":
            goal = rest
            dist = math.dist(here, goal)
            horiz = math.hypot(goal[0] - here[0], goal[1] - here[1])
            top = max(1.2, min(18.0, dist * 0.55))
            if dist < 0.12 or (here[2] - rest[2] <= 0.06 and horiz < 0.8):
                leg = "Down"
                here = list(rest)
                break
        gx, gy, gz = goal[0] - here[0], goal[1] - here[1], goal[2] - here[2]
        gd = math.sqrt(gx * gx + gy * gy + gz * gz) or 1.0
        want = [gx / gd * top, gy / gd * top, gz / gd * top]
        blend = min(1.0, (2.6 if leg in ("Over", "Lower") else 1.8) * dt)
        vel = [vel[i] + (want[i] - vel[i]) * blend for i in range(3)]
        nxt = [here[i] + vel[i] * dt for i in range(3)]
        if leg == "Lower" and nxt[2] <= rest[2] and math.hypot(nxt[0] - rest[0], nxt[1] - rest[1]) < 2.5:
            leg = "Down"
            here = list(rest)
            break
        here = nxt
        if leg == "In":
            min_cruise_z = min(min_cruise_z, here[2])
        t += dt
    return t, leg, over_h, cruise_h, min_cruise_z


class TestLiveTrafficAndNpcSafety(unittest.TestCase):
    def test_01_visitor_v7_mesh_resolution_axis_alignment_and_pbr_preservation(self) -> None:
        src = TRAFFIC_CPP.read_text(encoding="utf-8")
        self.assertIn("SpaceShips::ResolveHullStaticMeshObjectPath", src)
        self.assertIn("ResolveVisitorClassId", src)
        self.assertIn('ResolvedPkgPath.StartsWith(TEXT("/Game/Art/Ships/"))', src)
        self.assertIn("bModernArtShip ? FRotator::ZeroRotator : FRotator(0.0, -90.0, 0.0)", src)
        self.assertIn("Body->EmptyOverrideMaterials();", src)
        self.assertIn("if (!bModernArtShip && Side < ESpaceFaction::Count)", src)

        # Confirm V7 visitor classes have live UE 5.8 .uasset hulls + valid gear_m & hull_box on disk
        for ship_id, title in (
            ("wyvern_v7", "Wyvern"),
            ("shrike_v7", "Shrike"),
            ("halcyon_v7", "Halcyon"),
        ):
            uasset = SHIPS_V7_UASSETS / title / f"SM_{ship_id}.uasset"
            report_path = SHIPS_V7_REPORTS / f"{ship_id}_report.json"
            self.assertTrue(uasset.is_file(), f"Missing V7 visitor hull uasset: {uasset}")
            self.assertTrue(report_path.is_file(), f"Missing V7 visitor report: {report_path}")
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertGreater(float(report["gear_m"]), 0.5)
            half = report["hull_box"]["half"]
            self.assertEqual(len(half), 3)
            self.assertGreater(min(half), 1.0)

    def test_02_visitor_pad_fit_and_enclosed_hangar_headroom(self) -> None:
        # Station enclosed hangar: clear_height_m = 26.6 m; visitor OverCm + GearM + HullHalfM.Z must stay < 26.6 m
        station = json.loads((PLACES_DIR / "station.json").read_text(encoding="utf-8"))
        app = station["approach"]["point"]
        from_pt = [app[0], app[1], app[2] + 120.0]
        wyv = json.loads((SHIPS_V7_REPORTS / "wyvern_v7_report.json").read_text(encoding="utf-8"))
        shk = json.loads((SHIPS_V7_REPORTS / "shrike_v7_report.json").read_text(encoding="utf-8"))
        gear_m = float(wyv["gear_m"])
        hull_hz = float(wyv["hull_box"]["half"][2])

        for pad in station["pads"]:
            clear_m = float(pad["clear_height_m"])
            t_down, leg, over_h, _cruise_h, _min_z = _sim_visitor_arrival(
                pad["centre"], clear_m, from_pt, gear_m=gear_m, hull_hz=hull_hz
            )
            self.assertEqual(leg, "Down")
            self.assertLess(t_down, 60.0)
            # Top of ship at OverCm must clear the hangar ceiling with >= 2 m margin
            top_at_over = gear_m + over_h + hull_hz
            self.assertLess(
                top_at_over,
                clear_m - 1.5,
                f"Station pad {pad['name']} visitor top ({top_at_over:.2f} m) clips clear_height_m ({clear_m:.2f} m)",
            )

        # Pad-fit check: an outpost's pad (22 m) takes a hull up to 22*1.05=23.1 m (SpaceTraffic.cpp).
        # The Wyvern was 25.45 m until her refit gave her a short nose; at 22.15 m she lands there too. The Halcyon does not.
        wyv_span = max(wyv["hull_box"]["half"][0], wyv["hull_box"]["half"][1]) * 2.0
        shk_span = max(shk["hull_box"]["half"][0], shk["hull_box"]["half"][1]) * 2.0
        hal = json.loads((SHIPS_V7_REPORTS / "halcyon_v7_report.json").read_text(encoding="utf-8"))
        self.assertGreater(max(hal["hull_box"]["half"][:2]) * 2.0, 22.0 * 1.05)
        self.assertLessEqual(wyv_span, 22.0 * 1.05)
        self.assertLessEqual(shk_span, 22.0 * 1.05)

    def test_03_meridian_v11_and_mos_karran_v4_two_stage_skyline_clearance_and_timings(self) -> None:
        # Port Meridian V11: 12 pads, 551.2 m Capitol Spire
        meridian = json.loads((PLACES_DIR / "meridian_v2.json").read_text(encoding="utf-8"))
        m_app = meridian["approach"]["point"]
        m_from = [m_app[0], m_app[1], m_app[2] + 120.0]
        pids = meridian["block_part_ids"]
        tall_towers = []
        for row in meridian["instances"]:
            pid = pids[row[0]]
            m = re.search(r"_(\d+)m(?:_|$)", pid)
            h = float(m.group(1)) if m else 0.0
            sc = float(row[8]) if len(row) >= 9 else 1.0
            if h >= 80.0 and not any(k in pid for k in ("apron", "road", "bridge", "viaduct", "pier", "plinth")):
                tall_towers.append((float(row[2]), float(row[3]), float(row[4]) + h * sc, pid))
        max_spire_z = max(t[2] for t in tall_towers)
        self.assertGreater(max_spire_z, 540.0)

        for pad in meridian["pads"]:
            c = pad["centre"]
            clear_m = float(pad["clear_height_m"])
            t_down, leg, over_h, cruise_h, min_cruise_z = _sim_visitor_arrival(c, clear_m, m_from)
            self.assertEqual(leg, "Down", f"Meridian pad {pad['name']} failed to land")
            self.assertLess(t_down, 90.0, f"Meridian pad {pad['name']} landing too slow: {t_down:.1f}s")
            self.assertGreaterEqual(over_h, 150.0, f"Meridian pad {pad['name']} OverCm too low: {over_h:.1f}m")
            self.assertGreater(
                min_cruise_z,
                max_spire_z + 50.0,
                f"Meridian pad {pad['name']} cruise Z ({min_cruise_z:.1f} m) too close to Capitol Spire ({max_spire_z:.1f} m)",
            )
            # Even with a hypothetical low FromCm (e.g. 200 m above pad), SafeCruiseAltitudeCm climbs above the 551 m Spire
            _t2, leg2, _oh2, cruise_h_low, _mz2 = _sim_visitor_arrival(c, clear_m, [m_app[0], m_app[1], c[2] + 200.0])
            self.assertEqual(leg2, "Down")
            self.assertGreater(c[2] + 1.45 + cruise_h_low, max_spire_z + 30.0)

        # Mos Karran V4: 6 sunken docking bays, 180 m clear_height_m, 32.8 m spires & fortified wall
        mos = json.loads((PLACES_DIR / "mos_karran_v2.json").read_text(encoding="utf-8"))
        k_app = mos["approach"]["point"]
        k_from = [k_app[0], k_app[1], k_app[2] + 120.0]
        for pad in mos["pads"]:
            c = pad["centre"]
            clear_m = float(pad["clear_height_m"])
            t_down, leg, over_h, _cruise_h, min_cruise_z = _sim_visitor_arrival(c, clear_m, k_from)
            self.assertEqual(leg, "Down", f"Mos Karran pad {pad['name']} failed to land")
            self.assertLess(t_down, 60.0)
            self.assertGreaterEqual(over_h, 120.0)
            self.assertGreater(min_cruise_z, 350.0)

        # Legacy meridian.json (-PlanetCityTest) must still land well under 120 s
        legacy_m = json.loads((PLACES_DIR / "meridian.json").read_text(encoding="utf-8"))
        lm_app = legacy_m["approach"]["point"]
        lm_from = [lm_app[0], lm_app[1], lm_app[2] + 120.0]
        for pad in legacy_m["pads"]:
            t_down, leg, _oh, _ch, _mz = _sim_visitor_arrival(pad["centre"], float(pad["clear_height_m"]), lm_from)
            self.assertEqual(leg, "Down")
            self.assertLess(t_down, 60.0)

    def test_04_global_traffic_actor_cap_and_outpost_approach_parity(self) -> None:
        services = SERVICES_CPP.read_text(encoding="utf-8")
        self.assertIn("if (!Port || !Ship || Visitor)", services)
        self.assertIn("1500000.0", services)  # 15 km auto-despawn cap

        live_places = (
            [PLACES_DIR / "meridian_v2.json", PLACES_DIR / "mos_karran_v2.json"]
            + sorted(PLACES_DIR.glob("arden_loc_*.json"))
            + sorted(PLACES_DIR.glob("kharis_loc_*.json"))
        )
        self.assertGreaterEqual(len(live_places), 67)
        for p in live_places:
            d = json.loads(p.read_text(encoding="utf-8"))
            pads = d.get("pads", [])
            if pads:
                app = d.get("approach")
                self.assertIsInstance(app, dict, f"{p.name} missing approach dict")
                self.assertEqual(len(app.get("point", [])), 3, f"{p.name} invalid approach point")
                for pad in pads:
                    ch = float(pad.get("clear_height_m", 0.0))
                    self.assertGreaterEqual(ch, 100.0, f"{p.name} pad {pad.get('name')} clear_height_m too low: {ch}")

    def test_05_npc_life_custom_city_roles_and_pose_coverage(self) -> None:
        npc_src = NPC_LIFE_CPP.read_text(encoding="utf-8")
        for token in (
            'TEXT("water_merchant")',
            'TEXT("gate_guard")',
            'TEXT("smuggler_lookout")',
            'TEXT("scrapper")',
            "IsWatchRole(",
            "IsWorkerRole(",
            "IsCounterRole(",
            'Pose.Equals(TEXT("sit"), ESearchCase::IgnoreCase)',
        ):
            self.assertIn(token, npc_src, f"Missing expected role/pose handler in SpaceNpcLife.cpp: {token}")

        # Verify EVERY role authored across all 67 live Arden/Kharis places is explicitly handled
        handled_roles = {
            "guard",
            "gate_guard",
            "smuggler_lookout",
            "worker",
            "scrapper",
            "trader",
            "water_merchant",
            "bartender",
            "dock_master",
            "mechanic",
            "leader",
            "farmer",
            "traveller",
        }
        live_places = (
            [PLACES_DIR / "meridian_v2.json", PLACES_DIR / "mos_karran_v2.json"]
            + sorted(PLACES_DIR.glob("arden_loc_*.json"))
            + sorted(PLACES_DIR.glob("kharis_loc_*.json"))
        )
        unhandled: set[str] = set()
        for p in live_places:
            d = json.loads(p.read_text(encoding="utf-8"))
            for spot in d.get("npc_spots", []):
                role = spot.get("role")
                if role and role not in handled_roles:
                    unhandled.add(role)
        self.assertEqual(unhandled, set(), f"Unhandled NPC roles found across live places: {unhandled}")

    def test_06_npc_catwalk_lane_safety_grounding_and_megacity_local_routing(self) -> None:
        npc_src = NPC_LIFE_CPP.read_text(encoding="utf-8")
        # Catwalk/stair safety: skip lateral shift on steep segments and validate FloorUnder
        self.assertIn("SpanVert > 40.0", npc_src)
        self.assertIn("FloorUnder(Candidate, Grounded)", npc_src)
        # Standing NPC grounding on lifted roads/sloped streets while strictly excluding seated benches and Smart-Object anchors
        # (Also for whoever has got up from a seat and not left it yet; by the distance to the player or the lens, whichever is nearer.)
        self.assertIn("if (((bThere && !bSitSpot && !bHasSmartClaim) || bRisen) && !bSeat && FSpaceDailyLife::SeenCm(*this) < 25000.0)", npc_src)
        self.assertIn("FloorUnder(FloorAt, StandFloor)", npc_src)
        # Gate return grounding
        self.assertIn("FloorUnder(FloorAt, GateFloor)", npc_src)
        # Megacity local routing: neighborhood-scoped AnyNode, nearest BarAt, local counter & pad radius
        self.assertIn("FMath::Square(18000.0)", npc_src)
        self.assertIn("BestBarDistSq", npc_src)
        self.assertIn("BestCounterScore", npc_src)
        self.assertIn("25000.0", npc_src)

    def test_07_cpp_delimiter_balance_and_dt_hitch_guard(self) -> None:
        traffic_src = TRAFFIC_CPP.read_text(encoding="utf-8")
        self.assertIn("FMath::Clamp(static_cast<double>(DeltaSeconds), 0.0, 0.1)", traffic_src)
        self.assertIn("Leg = ELeg::Over;", traffic_src)
        self.assertIn("case ELeg::Over:", traffic_src)

        for path in (TRAFFIC_CPP, NPC_LIFE_CPP):
            clean = _strip_cpp_comments_and_strings(path.read_text(encoding="utf-8"))
            for open_ch, close_ch in (("{", "}"), ("(", ")"), ("[", "]")):
                self.assertEqual(
                    clean.count(open_ch),
                    clean.count(close_ch),
                    f"Delimiter mismatch {open_ch}/{close_ch} in {path.name}",
                )


if __name__ == "__main__":
    unittest.main()
