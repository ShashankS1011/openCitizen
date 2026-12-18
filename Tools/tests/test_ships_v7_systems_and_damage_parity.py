#!/usr/bin/env python3
"""Offline V7 Ship Component, Repair Reachability, Weapons, Power & C++ Damage-Systems Parity Suite.

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls)
across all 8 V7 ships (`Content/Ships/V7/*_report.json`) cross-checked directly against
`Source/SpaceGame/Private/SpaceShipSystems.cpp`, `SpaceShip.cpp`, and `SpaceItems.cpp`.

Verified Gameplay Contracts:
  1. Complete internal/external component bays (`components[]`): all 9 core `ESpaceBay` kinds
     present on every ship, 100% parsed by `SpaceShipSystems::KindOf()`, 100% inside hull bounds,
     and 100% backed by S/M/L components in `SpaceItems.cpp`.
  2. Power-plant balance: standard fitted `PlantOutput` >= total fitted system `Draw` (`100%` share)
     across all 8 ships using the exact C++ draw table in `SpaceShipSystems.cpp`.
  3. Conduit topology & repair reachability: every `conduits[]` entry connects two distinct real
     bays and places its `junction.point` strictly within C++ `WorkInReach()` reach (`< 2.3 m`
     walkable / `<= 2.6 m` fighter) of `junction.stand` eye height.
  4. Walkable interior reachability for component bays & crew stations (`stations[]`): every crew
     station sits inside walkable `rooms[]` and near `walk_graph`, every turret's `gunner_station`
     resolves to an existing station for `ASpaceShip::TurretPostAt()`, and component `PanelM` /
     `StandM` reachability locks out any regression beyond explicitly tracked remote-nacelle gaps.
  5. Weapons, turrets, engine nozzles, landing gear, carrier bays, and boarding access (`ramp` /
     `ramps[0]` / `boarding_point`) parse cleanly in `SpaceShipSystems.cpp`.

Usage:
    python3 -m unittest Tools/tests/test_ships_v7_systems_and_damage_parity.py -v
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
SHIP_SYSTEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystems.cpp"
SHIP_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShip.cpp"
ITEMS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceItems.cpp"

# (ship_id, class_size, bWalkIn, expect_ramp)
V7_SHIP_SPECS: tuple[tuple[str, int, bool, bool], ...] = (
    ("wyvern_v7", 1, True, True),
    ("shrike_v7", 1, False, False),
    ("halcyon_v7", 2, True, True),
    ("bastion_v7", 3, True, True),
    ("kestrel_v7", 2, True, False),
    ("sovereign_v7", 2, True, True),
    ("nightjar_v7", 2, True, True),
    ("foundry_v7", 3, True, True),
)

CORE_REQUIRED_BAYS: frozenset[str] = frozenset(
    {
        "power_plant",
        "shield_generator",
        "engine",
        "jump_drive",
        "cooler",
        "life_support",
        "avionics",
        "weapons_capacitor",
        "fuel_tank",
    }
)

# Exact C++ KindOf() normalization map (`SpaceShipSystems.cpp:300-320`)
CANONICAL_BAY_ALIAS: dict[str, str] = {
    "power_plant": "power_plant",
    "shield_generator": "shield_generator",
    "shield": "shield_generator",
    "engine": "engine",
    "jump_drive": "jump_drive",
    "cooler": "cooler",
    "life_support": "life_support",
    "avionics": "avionics",
    "weapons_capacitor": "weapons_capacitor",
    "capacitor": "weapons_capacitor",
    "fuel_tank": "fuel_tank",
    "gun": "gun",
    "utility": "utility",
    "turret": "turret",
    "cargo_rack": "cargo_rack",
}

# Tracked remote-nacelle/nose PanelM gaps where `SpaceShipSystems.cpp:1703` places PanelM at the
# exterior component `point` instead of the interior `stand` bulkhead (causing `WorkInReach()` > 2.3/2.6 m).
# Watchlist must ONLY shrink as C++ clamping / builder positions are fixed — never grow!
KNOWN_REMOTE_PANEL_GAPS: frozenset[tuple[str, str]] = frozenset(
    {
        ("wyvern_v7", "nose_sensor"),
        ("shrike_v7", "port_engine"),
        ("shrike_v7", "stbd_engine"),
        ("shrike_v7", "nose_eots_prism"),
        ("sovereign_v7", "engine_port"),
        ("sovereign_v7", "engine_stbd"),
        ("foundry_v7", "engine_port"),
        ("foundry_v7", "engine_stbd"),
    }
)

# Tracked exterior wing-pod stand on a walkable ship (`kestrel_v7` fuel tank sits under stbd wing boom).
KNOWN_EXTERIOR_WALKABLE_STANDS: frozenset[tuple[str, str]] = frozenset(
    {
        ("kestrel_v7", "fuel_tank"),
    }
)


def _pt(val: Any) -> tuple[float, float, float] | None:
    if isinstance(val, dict) and all(k in val for k in ("f", "r", "u")):
        return (float(val["f"]), float(val["r"]), float(val["u"]))
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        return (float(val[0]), float(val[1]), float(val[2]))
    return None


def _dist3(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _dist2(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _pt_to_box_dist(p: tuple[float, float, float], box: dict[str, Any]) -> float:
    dx = max(float(box["f"][0]) - p[0], 0.0, p[0] - float(box["f"][1]))
    dy = max(float(box["r"][0]) - p[1], 0.0, p[1] - float(box["r"][1]))
    dz = max(float(box["u"][0]) - p[2], 0.0, p[2] - float(box["u"][1]))
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _inside_bounds(
    p: tuple[float, float, float],
    bounds: dict[str, Any],
    margin_m: float = 1.0,
) -> bool:
    bf, br, bu = bounds["f"], bounds["r"], bounds["u"]
    return (
        float(bf[0]) - margin_m <= p[0] <= float(bf[1]) + margin_m
        and float(br[0]) - margin_m <= p[1] <= float(br[1]) + margin_m
        and float(bu[0]) - margin_m <= p[2] <= float(bu[1]) + margin_m
    )


def _compute_cpp_panel_m(
    at_m: tuple[float, float, float],
    stand_m: tuple[float, float, float],
    size_m: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Exact replica of `SpaceShipSystems.cpp:1701-1704` Spec.PanelM computation."""
    dx = stand_m[0] - at_m[0]
    dy = stand_m[1] - at_m[1]
    d2 = math.hypot(dx, dy)
    if d2 > 1e-8:
        tx, ty = dx / d2, dy / d2
    else:
        tx, ty = 0.0, 1.0
    reach = abs(tx) * size_m[0] * 0.5 + abs(ty) * size_m[1] * 0.5
    step = min(reach + 0.03, d2 - 0.35)
    px = at_m[0] + tx * step
    py = at_m[1] + ty * step
    pz = stand_m[2] + max(0.6, min(1.45, size_m[2] * 0.8))
    return (px, py, pz)


def _load_v7_report(ship_id: str) -> dict[str, Any]:
    path = CONTENT_V7_DIR / f"{ship_id}_report.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_cpp_power_table() -> tuple[float, dict[str, float]]:
    src = SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
    m_out = re.search(r"constexpr\s+double\s+PlantOutput\s*=\s*([0-9.]+)", src)
    if not m_out:
        raise AssertionError("Could not parse PlantOutput from SpaceShipSystems.cpp")
    plant_output = float(m_out.group(1))

    m_tbl = re.search(
        r"const\s+FKindInfo\s+Kinds\[[^\]]+\]\s*=\s*\{(.*?)\};",
        src,
        re.S,
    )
    if not m_tbl:
        raise AssertionError("Could not parse FKindInfo Kinds[] from SpaceShipSystems.cpp")
    draws = [float(x) for x in re.findall(r"\{\s*([0-9.]+)\s*,", m_tbl.group(1))]
    ordered_kinds = [
        "power_plant",
        "shield_generator",
        "engine",
        "jump_drive",
        "cooler",
        "life_support",
        "avionics",
        "weapons_capacitor",
        "fuel_tank",
        "gun",
        "utility",
        "turret",
        "cargo_rack",
    ]
    if len(draws) != len(ordered_kinds):
        raise AssertionError(f"Expected {len(ordered_kinds)} Kinds[] entries, got {len(draws)}")
    return plant_output, dict(zip(ordered_kinds, draws))


class TestV7ShipSystemsAndDamageParity(unittest.TestCase):
    def test_all_eight_v7_ships_declare_complete_core_component_bays_inside_hull_bounds(self) -> None:
        items_src = ITEMS_CPP.read_text(encoding="utf-8")
        # SpaceItems.cpp procedurally builds Size 1..3 for every ESpaceBay::Count entry.
        self.assertIn("for (int32 Bay = 0; Bay < static_cast<int32>(ESpaceBay::Count); ++Bay)", items_src)
        self.assertIn("for (int32 Size = 1; Size <= 3; ++Size)", items_src)

        total_bays = 0
        for ship_id, _size, _walk_in, _expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            bounds = rep["bounds"]
            comps = rep.get("components") or rep.get("systems") or []
            with self.subTest(ship=ship_id):
                self.assertGreaterEqual(len(comps), 9, f"{ship_id}: expected >= 9 component bays")
                seen_canonical: set[str] = set()
                seen_names: set[str] = set()
                for c in comps:
                    total_bays += 1
                    cname = str(c.get("name", ""))
                    ckind = str(c.get("kind", ""))
                    self.assertTrue(cname, f"{ship_id}: component missing name")
                    self.assertNotIn(cname, seen_names, f"{ship_id}: duplicate component bay name '{cname}'")
                    seen_names.add(cname)
                    self.assertIn(
                        ckind,
                        CANONICAL_BAY_ALIAS,
                        f"{ship_id}: unknown component kind '{ckind}' on '{cname}' (not handled by KindOf())",
                    )
                    seen_canonical.add(CANONICAL_BAY_ALIAS[ckind])

                    cp = _pt(c.get("point"))
                    sp = _pt(c.get("stand"))
                    self.assertIsNotNone(cp, f"{ship_id}.{cname}: missing point")
                    self.assertIsNotNone(sp, f"{ship_id}.{cname}: missing stand")
                    assert cp is not None
                    self.assertTrue(
                        _inside_bounds(cp, bounds, margin_m=1.0),
                        f"{ship_id}.{cname}: point {cp} lies outside hull bounds {bounds}",
                    )
                missing_core = sorted(CORE_REQUIRED_BAYS - seen_canonical)
                self.assertEqual(
                    missing_core,
                    [],
                    f"{ship_id}: missing required core ESpaceBay kinds: {missing_core}",
                )
        self.assertEqual(total_bays, 86)

    def test_all_eight_v7_ships_have_full_power_margin_under_cpp_draw_table(self) -> None:
        plant_output, draw_by_kind = _parse_cpp_power_table()
        for ship_id, _size, _walk_in, _expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            comps = rep.get("components") or rep.get("systems") or []
            with self.subTest(ship=ship_id):
                plants = sum(1 for c in comps if CANONICAL_BAY_ALIAS.get(c.get("kind", "")) == "power_plant")
                self.assertGreaterEqual(plants, 1, f"{ship_id}: must have >= 1 power_plant")
                output = plants * plant_output
                demand = sum(draw_by_kind[CANONICAL_BAY_ALIAS[c["kind"]]] for c in comps)
                self.assertGreaterEqual(
                    output,
                    demand,
                    f"{ship_id}: standard power output {output:.2f} < demand {demand:.2f} (brownout on spawn!)",
                )

    def test_all_conduits_connect_valid_bays_and_junctions_are_within_cpp_repair_reach(self) -> None:
        total_conduits = 0
        for ship_id, _size, walk_in, _expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            comps = rep.get("components") or rep.get("systems") or []
            bay_names = {str(c["name"]) for c in comps}
            conduits = rep.get("conduits", [])
            reach_limit_m = 2.3 if walk_in else 2.6
            rooms = rep.get("rooms", [])
            with self.subTest(ship=ship_id):
                self.assertGreaterEqual(len(conduits), 5, f"{ship_id}: expected >= 5 conduits")
                for cd in conduits:
                    total_conduits += 1
                    fr = str(cd.get("from", ""))
                    to = str(cd.get("to", ""))
                    self.assertIn(fr, bay_names, f"{ship_id}: conduit from='{fr}' not in components[]")
                    self.assertIn(to, bay_names, f"{ship_id}: conduit to='{to}' not in components[]")
                    self.assertNotEqual(fr, to, f"{ship_id}: self-loop conduit '{fr}' -> '{to}'")
                    junc = cd.get("junction", {})
                    jp = _pt(junc.get("point"))
                    js = _pt(junc.get("stand"))
                    self.assertIsNotNone(jp, f"{ship_id}: conduit {fr}->{to} missing junction.point")
                    self.assertIsNotNone(js, f"{ship_id}: conduit {fr}->{to} missing junction.stand")
                    assert jp is not None and js is not None
                    eye_m = (js[0], js[1], js[2] + 1.54)
                    far_m = _dist3(jp, eye_m)
                    self.assertLess(
                        far_m,
                        reach_limit_m,
                        f"{ship_id}: conduit {fr}->{to} junction unreachable ({far_m:.2f}m >= {reach_limit_m}m)",
                    )
                    if walk_in and rooms:
                        rm_d = min(_pt_to_box_dist(js, rm["box"]) for rm in rooms)
                        self.assertLessEqual(
                            rm_d,
                            0.5,
                            f"{ship_id}: conduit {fr}->{to} stand {js} sits {rm_d:.2f}m outside walkable rooms[]",
                        )
        self.assertEqual(total_conduits, 42)

    def test_walkable_crew_stations_and_turret_gunner_bindings_are_100pct_valid(self) -> None:
        total_stations = 0
        total_turrets = 0
        for ship_id, _size, walk_in, _expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            bounds = rep["bounds"]
            rooms = rep.get("rooms", [])
            nodes = [_pt(n.get("at")) for n in rep.get("walk_graph", {}).get("nodes", [])]
            stations = rep.get("stations", [])
            turrets = rep.get("turrets", [])
            st_names: set[str] = set()
            with self.subTest(ship=ship_id):
                if walk_in:
                    self.assertGreaterEqual(len(stations), 3, f"{ship_id}: walkable ship expected >= 3 stations")
                for st in stations:
                    total_stations += 1
                    sname = str(st.get("name", ""))
                    self.assertTrue(sname, f"{ship_id}: station missing name")
                    st_names.add(sname)
                    seat = _pt(st.get("seat"))
                    stand = _pt(st.get("stand")) or seat
                    self.assertIsNotNone(seat, f"{ship_id}.{sname}: missing seat")
                    self.assertIsNotNone(stand, f"{ship_id}.{sname}: missing stand")
                    assert stand is not None
                    if walk_in and rooms:
                        rm_d = min(_pt_to_box_dist(stand, rm["box"]) for rm in rooms)
                        self.assertLessEqual(
                            rm_d,
                            0.05,
                            f"{ship_id}: station '{sname}' stand {stand} is {rm_d:.2f}m outside rooms[]",
                        )
                        same_deck_nodes = [nd for nd in nodes if nd is not None and abs(stand[2] - nd[2]) <= 1.2]
                        self.assertTrue(same_deck_nodes, f"{ship_id}: no same-deck walk_graph node for station '{sname}'")
                        nd_d = min(_dist2(stand, nd) for nd in same_deck_nodes)
                        self.assertLessEqual(
                            nd_d,
                            5.0,
                            f"{ship_id}: station '{sname}' is {nd_d:.2f}m from nearest same-deck walk_graph node",
                        )

                for t in turrets:
                    total_turrets += 1
                    tname = str(t.get("name", ""))
                    mount = _pt(t.get("mount"))
                    up = _pt(t.get("up"))
                    fwd = _pt(t.get("forward"))
                    gs = str(t.get("gunner_station", ""))
                    self.assertIsNotNone(mount, f"{ship_id}: turret '{tname}' missing mount")
                    self.assertIsNotNone(up, f"{ship_id}: turret '{tname}' missing up vector")
                    self.assertIsNotNone(fwd, f"{ship_id}: turret '{tname}' missing forward vector")
                    assert mount is not None
                    self.assertTrue(
                        _inside_bounds(mount, bounds, margin_m=1.2),
                        f"{ship_id}: turret '{tname}' mount {mount} outside hull bounds {bounds}",
                    )
                    self.assertIn(
                        gs,
                        st_names,
                        f"{ship_id}: turret '{tname}' gunner_station '{gs}' not in stations[] {sorted(st_names)}",
                    )
        self.assertEqual(total_stations, 35)  # 34 walkable crew stations + 1 shrike_v7 pilot station
        self.assertEqual(total_turrets, 16)

    def test_component_stand_and_cpp_panel_reachability_has_zero_new_regressions(self) -> None:
        unexpected_panel_gaps: list[str] = []
        unexpected_exterior_stands: list[str] = []
        for ship_id, _size, walk_in, _expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            rooms = rep.get("rooms", [])
            comps = rep.get("components") or rep.get("systems") or []
            reach_limit_m = 2.3 if walk_in else 2.6
            for c in comps:
                cname = str(c["name"])
                at_m = _pt(c["point"])
                stand_m = _pt(c["stand"]) or at_m
                size_m = _pt(c.get("size")) or (1.0, 1.0, 1.6)
                assert at_m is not None and stand_m is not None
                panel_m = _compute_cpp_panel_m(at_m, stand_m, size_m)
                eye_m = (stand_m[0], stand_m[1], stand_m[2] + 1.54)
                far_m = _dist3(panel_m, eye_m)
                if far_m >= reach_limit_m and (ship_id, cname) not in KNOWN_REMOTE_PANEL_GAPS:
                    unexpected_panel_gaps.append(f"{ship_id}.{cname} (panel_dist={far_m:.2f}m >= {reach_limit_m}m)")
                if walk_in and rooms:
                    rm_d = min(_pt_to_box_dist(stand_m, rm["box"]) for rm in rooms)
                    if rm_d > 0.5 and (ship_id, cname) not in KNOWN_EXTERIOR_WALKABLE_STANDS:
                        unexpected_exterior_stands.append(f"{ship_id}.{cname} (room_dist={rm_d:.2f}m)")

        self.assertEqual(
            unexpected_panel_gaps,
            [],
            f"Unexpected WorkInReach() component repair failures: {unexpected_panel_gaps}",
        )
        self.assertEqual(
            unexpected_exterior_stands,
            [],
            f"Unexpected walkable component stands outside rooms[]: {unexpected_exterior_stands}",
        )

    def test_weapons_nozzles_gear_carrier_bays_and_boarding_access_parse_cleanly(self) -> None:
        total_guns = 0
        total_nozzles = 0
        for ship_id, _size, walk_in, expect_ramp in V7_SHIP_SPECS:
            rep = _load_v7_report(ship_id)
            bounds = rep["bounds"]
            with self.subTest(ship=ship_id):
                # Engine nozzles
                nozzles = rep.get("engine_nozzles", [])
                self.assertGreaterEqual(len(nozzles), 2, f"{ship_id}: expected >= 2 engine_nozzles")
                for idx, nz in enumerate(nozzles):
                    total_nozzles += 1
                    np = _pt(nz.get("point"))
                    self.assertIsNotNone(np, f"{ship_id}: nozzle[{idx}] missing point")
                    assert np is not None
                    self.assertTrue(_inside_bounds(np, bounds, margin_m=1.2), f"{ship_id}: nozzle[{idx}] outside bounds")
                    self.assertGreater(float(nz.get("radius", 0.5)), 0.05)

                # Fixed forward guns (foundry_v7 is a dedicated miner relying on dual turrets + mining laser core)
                guns = rep.get("guns", [])
                if ship_id != "foundry_v7":
                    self.assertGreaterEqual(len(guns), 2, f"{ship_id}: expected >= 2 forward guns")
                for g in guns:
                    total_guns += 1
                    gp = _pt(g.get("point"))
                    self.assertIsNotNone(gp, f"{ship_id}: gun '{g.get('name')}' missing point")
                    assert gp is not None
                    self.assertTrue(_inside_bounds(gp, bounds, margin_m=1.2), f"{ship_id}: gun '{g.get('name')}' outside bounds")

                # Landing gear touchdown datum
                gear_m = float(rep["gear_m"])
                self.assertGreater(gear_m, 0.5)
                self.assertLessEqual(abs(float(bounds["u"][0]) + gear_m), 0.35)

                # Boarding access: ramp/ramps[0] hinge_f OR grounded boarding_point
                ramp_obj = rep.get("ramp") or (rep.get("ramps", [None])[0] if rep.get("ramps") else None)
                if expect_ramp:
                    self.assertIsInstance(ramp_obj, dict, f"{ship_id}: expected ramp/ramps[0] object")
                    self.assertIn("hinge_f", ramp_obj, f"{ship_id}: ramp missing hinge_f for ReadParts()")
                    self.assertTrue(
                        float(ramp_obj.get("half_width", 0.0)) > 0.5 or float(ramp_obj.get("width", 0.0)) > 1.0,
                        f"{ship_id}: ramp missing positive width/half_width",
                    )
                else:
                    bp = _pt(rep.get("boarding_point"))
                    self.assertIsNotNone(bp, f"{ship_id}: non-ramped ship missing boarding_point")
                    assert bp is not None
                    self.assertAlmostEqual(bp[2], -gear_m, places=2)

                # Capital carrier through-deck fighter bays & bow/stern openings
                if ship_id == "bastion_v7":
                    fbays = rep.get("fighter_bays", [])
                    self.assertEqual(len(fbays), 8, "bastion_v7 must expose 8 fighter_bays")
                    for fb in fbays:
                        self.assertIsNotNone(_pt(fb.get("point")))
                        self.assertIsNotNone(_pt(fb.get("nose")))
                        self.assertGreaterEqual(len(fb.get("launch_path", [])), 3)
                    openings = rep.get("deck_openings", [])
                    uses = {str(o.get("use", "")) for o in openings}
                    self.assertEqual(uses, {"launch", "recovery"})

        self.assertEqual(total_guns, 22)
        self.assertEqual(total_nozzles, 28)

    def test_cpp_spaceshipsystems_registers_all_eight_v7_ships_and_supports_report_schema(self) -> None:
        sys_src = SHIP_SYSTEMS_CPP.read_text(encoding="utf-8")
        ship_src = SHIP_CPP.read_text(encoding="utf-8")

        for ship_id, size, walk_in, _expect_ramp in V7_SHIP_SPECS:
            with self.subTest(ship=ship_id):
                self.assertIn(f'TEXT("{ship_id}")', sys_src, f"{ship_id}: not registered in SpaceShipSystems.cpp")
                # Confirm LoadV6HeroClass call passes matching size & bWalkIn boolean
                walk_lit = "true" if walk_in else "false"
                pattern = re.compile(
                    rf'LoadV6HeroClass\s*\(\s*V7Ship\s*,\s*TEXT\("{re.escape(ship_id)}"\).*?'
                    rf'\n\s*{size}\s*,.*?\b{walk_lit}\s*,\s*TEXT\(',
                    re.S,
                )
                self.assertRegex(
                    sys_src,
                    pattern,
                    f"{ship_id}: LoadV6HeroClass registration mismatch for size={size}, bWalkIn={walk_lit}",
                )

        # Verify all V7 report schema blocks are parsed by SpaceShipSystems.cpp and consumed by SpaceShip.cpp
        for token in (
            'TEXT("components")',
            'TEXT("conduits")',
            'TEXT("stations")',
            'TEXT("guns")',
            'TEXT("turrets")',
            'TEXT("engine_nozzles")',
            'TEXT("fighter_bays")',
            'TEXT("deck_openings")',
            'TEXT("ramps")',
            'TEXT("elevators")',
        ):
            self.assertIn(token, sys_src, f"SpaceShipSystems.cpp missing parser hook for {token}")

        self.assertIn("ASpaceShip::WorkInReach", ship_src)
        self.assertIn("ASpaceShip::TurretPostAt", ship_src)


if __name__ == "__main__":
    unittest.main()
