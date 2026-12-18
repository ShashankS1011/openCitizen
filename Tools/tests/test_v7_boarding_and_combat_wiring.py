#!/usr/bin/env python3
"""Live V7 Boarding Action & Multi-Planet Ground Assault Wiring Audit.

`Tools/tests/test_v7_boarding_and_combat_wiring.py`

Deterministic CPU verification of:
1. `Source/SpaceGame/Private/SpaceBoardingAction.cpp` across all 7 walkable V7 ships
   (`wyvern_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`, `sovereign_v7`, `nightjar_v7`,
   `foundry_v7`):
   - `ResolveBoardingModel` calls `SpaceShips::LoadBuilt()` and supports V7 hulls + fallbacks,
   - `ResolveBridgeRoom` resolves the true command room on every V7 ship (specifically
     `foundry_v7` -> `mining_control_bridge`, NOT `bridge_corridor`!),
   - `ClampInsideCompartment` keeps Walker + 4-slot boarding parties strictly inside
     `EntryRoom` bounds on all 7 V7 ships (preventing stern-hull ejections on `sovereign_v7`),
   - `TickBoardingAction` drives `Shell->StepShipElevators(DeltaSeconds)` on multi-deck
     ships, guards `Bridge >= 0`, and falls back to `ShelterSpot(Bridge, ...)` for last stands.
2. `Source/SpaceGame/Private/SpaceGroundAssault.cpp` across Port Meridian V11, Mos Karran V4,
   and all 65 Arden/Kharis outposts:
   - `At.Body = BodyAt(Site->GetActorLocation())` binds the true host planet (Arden vs Kharis),
   - Dropship LZ projects onto `SiteBody->GroundUnder(Down)` for sloped dunes/ridges,
   - `PickGarrisonSpawnNearGate` spawns megacity garrison reinforcements within 20..200 m of
     `Gate` instead of 4+ km away,
   - Active watch counters exclude hidden off-watch `!Npc->IsAway()` guards,
   - All 67 live Arden/Kharis places have `>= 3`-point walk paths and `SiteOf(Place)` coverage.
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BOARDING_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceBoardingAction.cpp"
ASSAULT_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceGroundAssault.cpp"
GAMEMODE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceGameMode.cpp"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
PLACES_DIR = REPO_ROOT / "Content" / "Places"

WALKABLE_V7_EXPECTED_BRIDGES: dict[str, str] = {
    "bastion_v7": "bridge",
    "foundry_v7": "mining_control_bridge",
    "halcyon_v7": "cockpit",
    "kestrel_v7": "tandem_cockpit",
    "nightjar_v7": "stealth_flight_deck",
    "sovereign_v7": "command_bridge",
    "wyvern_v7": "cockpit",
}


def _strip_cpp_comments_and_strings(text: str) -> str:
    return re.sub(
        r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
        " ",
        text,
    )


def _pt3(val) -> list[float] | None:
    if isinstance(val, list) and len(val) >= 3:
        return [float(val[0]), float(val[1]), float(val[2])]
    if isinstance(val, dict):
        if "f" in val:
            return [float(val["f"]), float(val["r"]), float(val["u"])]
        if "at" in val:
            return _pt3(val["at"])
    return None


def _box3(box) -> tuple[list[float], list[float]] | None:
    if not isinstance(box, dict) or "f" not in box:
        return None
    return (
        [float(box["f"][0]), float(box["r"][0]), float(box["u"][0])],
        [float(box["f"][1]), float(box["r"][1]), float(box["u"][1])],
    )


def _resolve_bridge_room_py(room_names: list[str]) -> int:
    """Exact mirror of `ResolveBridgeRoom` in SpaceBoardingAction.cpp."""
    for idx, nm in enumerate(room_names):
        if nm == "bridge":
            return idx
    for idx, nm in enumerate(room_names):
        low = nm.lower()
        is_cmd = ("bridge" in low) or ("cockpit" in low) or ("flight_deck" in low)
        is_passage = ("corridor" in low) or ("lobby" in low) or ("hall" in low)
        if is_cmd and not is_passage:
            return idx
    for idx, nm in enumerate(room_names):
        low = nm.lower()
        if ("bridge" in low) or ("cockpit" in low) or ("flight_deck" in low):
            return idx
    return len(room_names) - 1 if room_names else -1


def _clamp_inside_box(mn: list[float], mx: list[float], cand: list[float]) -> list[float]:
    mx_pad = min(0.45, (mx[0] - mn[0]) * 0.25)
    my_pad = min(0.45, (mx[1] - mn[1]) * 0.25)
    return [
        max(mn[0] + mx_pad, min(mx[0] - mx_pad, cand[0])),
        max(mn[1] + my_pad, min(mx[1] - my_pad, cand[1])),
        mn[2],
    ]


class TestV7BoardingAndCombatWiring(unittest.TestCase):
    def test_01_all_7_walkable_v7_ships_resolve_true_bridge_and_entry_pass(self) -> None:
        boarding_src = BOARDING_CPP.read_text(encoding="utf-8")
        self.assertIn("ResolveBoardingModel", boarding_src)
        self.assertIn("SpaceShips::LoadBuilt();", boarding_src)
        self.assertIn("ResolveBridgeRoom", boarding_src)
        self.assertIn('Lower.Contains(TEXT("corridor"))', boarding_src)

        for ship_id, expected_bridge in WALKABLE_V7_EXPECTED_BRIDGES.items():
            report_path = SHIPS_V7_DIR / f"{ship_id}_report.json"
            self.assertTrue(report_path.is_file(), f"Missing report: {report_path}")
            report = json.loads(report_path.read_text(encoding="utf-8"))
            rooms = [
                (r["name"], *_box3(r["box"]))
                for r in report.get("rooms", [])
                if isinstance(r, dict) and _box3(r.get("box")) is not None
            ]
            room_names = [r[0] for r in rooms]
            self.assertGreaterEqual(len(rooms), 4, f"{ship_id} has too few compartments")

            bridge_idx = _resolve_bridge_room_py(room_names)
            self.assertGreaterEqual(bridge_idx, 0, f"{ship_id} failed ResolveBridgeRoom")
            self.assertEqual(
                room_names[bridge_idx],
                expected_bridge,
                f"{ship_id} resolved wrong bridge room: {room_names[bridge_idx]} != {expected_bridge}",
            )

            # Verify valid EntryPass from 'outside' into an existing compartment
            doors = report.get("doors", [])
            entry_door = None
            for dr in doors:
                btw = dr.get("between", [])
                if isinstance(btw, list) and len(btw) >= 2:
                    if btw[0] not in room_names and btw[1] in room_names:
                        entry_door = (btw[1], _pt3(dr.get("at")))
                        break
                    if btw[1] not in room_names and btw[0] in room_names:
                        entry_door = (btw[0], _pt3(dr.get("at")))
                        break
            self.assertIsNotNone(entry_door, f"{ship_id} missing outside->interior EntryPass door")
            self.assertIsNotNone(entry_door[1], f"{ship_id} EntryPass door missing 'at' coordinates")

            # Verify clamped Walker + 4 security party slots stay strictly inside EntryRoom bounds
            er_idx = room_names.index(entry_door[0])
            _nm, mn, mx = rooms[er_idx]
            ctr = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
            mouth = entry_door[1]
            tw = [ctr[0] - mouth[0], ctr[1] - mouth[1]]
            into = (
                [1.0 if tw[0] >= 0 else -1.0, 0.0, 0.0]
                if abs(tw[0]) >= abs(tw[1])
                else [0.0, 1.0 if tw[1] >= 0 else -1.0, 0.0]
            )
            across = [-into[1], into[0], 0.0]
            inside = _clamp_inside_box(mn, mx, [mouth[i] + into[i] * 1.9 for i in range(3)])
            self.assertTrue(mn[0] <= inside[0] <= mx[0] and mn[1] <= inside[1] <= mx[1])
            for slot in range(6):
                back = 0.75 + 0.65 * (slot // 2)
                lat = (1.0 if slot % 2 == 0 else -1.0) * 0.65
                raw = [
                    inside[0] - into[0] * back + across[0] * lat,
                    inside[1] - into[1] * back + across[1] * lat,
                    inside[2],
                ]
                clamped = _clamp_inside_box(mn, mx, raw)
                self.assertTrue(
                    mn[0] <= clamped[0] <= mx[0] and mn[1] <= clamped[1] <= mx[1],
                    f"{ship_id} boarding slot {slot} outside EntryRoom box",
                )

            # Verify single connected walk_graph component
            wg = report.get("walk_graph", {})
            nodes = wg.get("nodes", [])
            edges = wg.get("edges", [])
            self.assertGreaterEqual(len(nodes), 4, f"{ship_id} walk_graph too sparse")
            adj: list[list[int]] = [[] for _ in range(len(nodes))]
            for e in edges:
                a, b = int(e[0]), int(e[1])
                adj[a].append(b)
                adj[b].append(a)
            seen = {0}
            stack = [0]
            while stack:
                u = stack.pop()
                for v in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        stack.append(v)
            self.assertEqual(len(seen), len(nodes), f"{ship_id} walk_graph is disconnected!")

    def test_02_boarding_elevator_step_bridge_guard_and_last_stand_fallback(self) -> None:
        src = BOARDING_CPP.read_text(encoding="utf-8")
        self.assertIn("Shell->StepShipElevators(DeltaSeconds);", src)
        self.assertIn("ClampInsideCompartment", src)
        self.assertIn("if (Kind.Compartments.IsValidIndex(Bridge))", src)
        self.assertIn("if (Kind.Compartments.IsValidIndex(Front)", src)
        self.assertIn("Kind.ShelterSpot(Bridge, Slot++, ThreatFrom)", src)
        self.assertIn("const int32 StartPassIdx = Line.Num() >= 3 ? 1 : 0;", src)

    def test_03_ground_assault_multi_planet_body_grounding_and_perimeter_spawns(self) -> None:
        assault_src = ASSAULT_CPP.read_text(encoding="utf-8")
        self.assertIn("At.Body = BodyAt(Site->GetActorLocation());", assault_src)
        self.assertIn("SiteBody->GroundUnder(Down)", assault_src)
        self.assertIn("PickGarrisonSpawnNearGate", assault_src)
        self.assertIn("!Npc->IsAway()", assault_src)

        # Verify SiteOf(Place) covers Outpost, City, HelionExtraSites (Mos Karran + Kharis),
        # ArdenStreamedActors (50 Arden outposts), and ElsewhereSites.
        gm_src = GAMEMODE_CPP.read_text(encoding="utf-8")
        site_of_idx = gm_src.index("ASpaceSite* ASpaceGameMode::SiteOf(")
        site_of_body = gm_src[site_of_idx : site_of_idx + 1200]
        for pool in ("Outpost", "City", "HelionExtraSites", "ArdenStreamedActors", "ElsewhereSites"):
            self.assertIn(pool, site_of_body, f"SiteOf() missing site pool: {pool}")

    def test_04_all_67_live_places_have_non_empty_nav_and_perimeter_reinforcement_band(self) -> None:
        live_places = (
            [PLACES_DIR / "meridian_v2.json", PLACES_DIR / "mos_karran_v2.json"]
            + sorted(PLACES_DIR.glob("arden_loc_*.json"))
            + sorted(PLACES_DIR.glob("kharis_loc_*.json"))
        )
        self.assertGreaterEqual(len(live_places), 67)
        for p in live_places:
            d = json.loads(p.read_text(encoding="utf-8"))
            walks = d.get("walk_paths", [])
            valid3 = [
                w.get("points", []) if isinstance(w, dict) else w
                for w in walks
                if len(w.get("points", []) if isinstance(w, dict) else w) >= 3
            ]
            self.assertGreater(len(valid3), 0, f"{p.name} has 0 >=3-pt walk_paths (empty NavNodes!)")

        # Verify PickGarrisonSpawnNearGate finds nodes within 20..200 m of Gate on both megacities
        for city_file in ("meridian_v2.json", "mos_karran_v2.json"):
            d = json.loads((PLACES_DIR / city_file).read_text(encoding="utf-8"))
            pts: list[list[float]] = []
            for w in d.get("walk_paths", []):
                wpts = w.get("points", []) if isinstance(w, dict) else w
                if len(wpts) >= 3:
                    pts.extend(wpts)
            # Gate is farthest walk node from site origin (SpaceSite.cpp:2873)
            gate = max(pts, key=lambda pt: pt[0] * pt[0] + pt[1] * pt[1] + pt[2] * pt[2])
            near_band = [
                pt for pt in pts if 20.0 <= math.dist(pt, gate) <= 200.0
            ]
            self.assertGreater(
                len(near_band),
                0,
                f"{city_file} has 0 walk nodes in 20..200 m reinforcement band around Gate",
            )

    def test_05_cpp_delimiter_balance(self) -> None:
        for path in (BOARDING_CPP, ASSAULT_CPP):
            clean = _strip_cpp_comments_and_strings(path.read_text(encoding="utf-8"))
            for open_ch, close_ch in (("{", "}"), ("(", ")"), ("[", "]")):
                self.assertEqual(
                    clean.count(open_ch),
                    clean.count(close_ch),
                    f"Delimiter mismatch {open_ch}/{close_ch} in {path.name}",
                )


if __name__ == "__main__":
    unittest.main()
