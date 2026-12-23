#!/usr/bin/env python3
"""Playable Boot-Path & Live Gameplay Wiring Audit for Port Meridian V11 & Mos Karran V4.

Audits the end-to-end live gameplay chain when a player flies down and lands at
Arden's capital (`meridian_v2.json`) or Kharis's capital (`mos_karran_v2.json`):
  1. `ASpaceSite::Build()` auto-arming of Track Q6 28 m / 45 m city interior streaming,
  2. Exterior JSON gameplay schema parity (`pads`, `npc_spots`, `walk_paths`, `lights`,
     `clear_boxes`, `player_spots`, `approach`) vs `SpaceSite.cpp`'s exact parsers,
  3. Sidecar `elevators[]` schema parity (`115` Meridian + `48` Mos Karran shafts) vs
     `ASpaceSite::BuildElevators()`,
  4. Runtime safety gates in `SpaceSite.cpp` (`SetShown()` tick preservation,
     sidecar elevator runtime loading, stroller NPC cap on 1,703-path megacities),
  5. Live playable spawn wiring in `SpaceGameMode.cpp` (`meridian_v2`, `mos_karran_v2`,
     and `bServices = true` on outer-world settlements).

Usage:
    python3 Tools/tests/test_playable_city_wiring.py --report
    python3 -m unittest Tools/tests/test_playable_city_wiring.py -v
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"

MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"
MERIDIAN_SIDECAR = INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_SIDECAR = INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"

SPACESITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
INTERIORS_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCityInteriors.cpp"
GAMEMODE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceGameMode.cpp"


def audit_site_gameplay_schema(site_path: Path, spacesite_text: str) -> dict[str, Any]:
    """Checks a modular V2 site JSON against SpaceSite.cpp's exact Build()/BuildBlocks() key readers."""
    data = json.loads(site_path.read_text(encoding="utf-8"))
    issues: list[str] = []

    # Check if SpaceSite.cpp already supports alternate keys
    cb_supports_centre_extent = (
        'TEXT("centre")' in spacesite_text.split("clear_boxes", 1)[-1][:1800]
        and 'TEXT("extent")' in spacesite_text.split("clear_boxes", 1)[-1][:1800]
    )
    pad_section = spacesite_text[spacesite_text.find("// Landing pads."):spacesite_text.find("// Lamps:")]
    pad_supports_radius = 'TEXT("radius_m")' in pad_section
    pad_supports_yaw = 'TEXT("yaw_deg")' in pad_section

    lamp_section = spacesite_text[spacesite_text.find("// Lamps:"):spacesite_text.find("// Where people stand")]
    lamp_supports_us_color = 'TEXT("color")' in lamp_section
    lamp_supports_intensity = 'TEXT("intensity")' in lamp_section

    spot_section = spacesite_text[spacesite_text.find("// Where people stand"):spacesite_text.find("BuildElevators(Report);")]
    spot_supports_yaw = 'TEXT("yaw_deg")' in spot_section[:1400]
    spot_supports_activity = 'TEXT("activity")' in spot_section[:1400]

    # 1. Pads
    pads = data.get("pads") or []
    if not pads:
        issues.append("pads[]: empty or missing")
    else:
        p0 = pads[0]
        if "centre" not in p0:
            issues.append("pads[]: missing 'centre'")
        if "size_m" not in p0 and not (pad_supports_radius and "radius_m" in p0):
            issues.append(f"pads[]: has keys {sorted(p0.keys())} — missing 'size_m' (SpaceSite.cpp falls back to default 30 m)")
        if "nose" not in p0 and not (pad_supports_yaw and "yaw_deg" in p0):
            issues.append(f"pads[]: missing 'nose' vector (has yaw_deg={p0.get('yaw_deg')!r}; SpaceSite.cpp defaults to +X)")
        if "clear_height_m" not in p0:
            issues.append("pads[]: missing 'clear_height_m' (defaults to 25 m)")

    # 2. NPC Spots
    spots = data.get("npc_spots") or data.get("spots") or []
    if not spots:
        issues.append("npc_spots[]: empty or missing")
    else:
        s0 = spots[0]
        if "point" not in s0:
            issues.append("npc_spots[]: missing 'point'")
        if "facing" not in s0 and not (spot_supports_yaw and "yaw_deg" in s0):
            issues.append("npc_spots[]: missing 'facing' vector (uses 'yaw_deg'; SpaceSite.cpp ignores yaw_deg on npc_spots)")
        if "pose" not in s0 and not (spot_supports_activity and "activity" in s0):
            issues.append("npc_spots[]: missing 'pose' (uses 'activity'; SpaceSite.cpp reads 'pose')")

    # 3. Walk Paths
    walks = data.get("walk_paths") or data.get("walks") or []
    ge3 = 0
    lt3 = 0
    for wp in walks:
        pts = wp if isinstance(wp, list) else (wp.get("points") or wp.get("waypoints") or [])
        if len(pts) >= 3:
            ge3 += 1
        else:
            lt3 += 1

    # 4. Lights
    lights = data.get("lights") or data.get("lamps") or []
    if lights:
        l0 = lights[0]
        if "colour" not in l0 and not (lamp_supports_us_color and "color" in l0):
            issues.append("lights[]: uses 'color' instead of 'colour' (SpaceSite.cpp reads 'colour' only)")
        if "lumens_suggested" not in l0 and not (lamp_supports_intensity and "intensity" in l0):
            issues.append("lights[]: uses 'intensity' instead of 'lumens_suggested' (SpaceSite.cpp defaults to 60000 lm)")

    # 5. Clear Boxes
    cboxes = data.get("clear_boxes") or []
    if cboxes:
        c0 = cboxes[0]
        if isinstance(c0, dict) and ("min" not in c0 or "max" not in c0):
            if not (cb_supports_centre_extent and "centre" in c0 and "extent" in c0):
                issues.append(
                    f"clear_boxes[]: dict uses {sorted(c0.keys())} instead of ['min','max','yaw_deg'] — "
                    f"SpaceSite.cpp resets ClearFootprints then skips ALL {len(cboxes)} boxes!"
                )

    # 6. Player Spots
    pspots = data.get("player_spots") or {}
    if pspots:
        first_k, first_v = next(iter(pspots.items()))
        if isinstance(first_v, dict) and "facing" not in first_v:
            issues.append(f"player_spots['{first_k}']: dict uses {sorted(first_v.keys())} without 'facing' vector")

    # 7. Approach
    app = data.get("approach") or {}
    if app and ("point" not in app or "facing" not in app):
        issues.append(f"approach: uses {sorted(app.keys())} instead of ['point','facing'] (bHasApproach stays false!)")

    # 8. Elevators (exterior JSON)
    ext_elevs = data.get("elevators") or []

    return {
        "site": site_path.name,
        "pads": len(pads),
        "npc_spots": len(spots),
        "walk_paths_total": len(walks),
        "walk_paths_loaded_ge3": ge3,
        "walk_paths_skipped_lt3": lt3,
        "uncapped_populate_npcs": len(spots) + 2 * ge3,
        "lights": len(lights),
        "clear_boxes": len(cboxes),
        "player_spots": len(pspots),
        "exterior_elevators": len(ext_elevs),
        "issues": issues,
    }


def audit_sidecar_elevators(sidecar_path: Path) -> dict[str, Any]:
    data = json.loads(sidecar_path.read_text(encoding="utf-8"))
    elevs = data.get("elevators") or []
    bad: list[str] = []
    for idx, el in enumerate(elevs):
        sid = el.get("shaft_id") or f"idx_{idx}"
        if not el.get("cab_pos") or len(el["cab_pos"]) < 3:
            bad.append(f"{sid}: missing cab_pos")
        stops = el.get("stops") or []
        stops_z = el.get("stops_z_m") or []
        if len(stops) < 2 and len(stops_z) < 2:
            bad.append(f"{sid}: fewer than 2 stops")
        if not el.get("cab_ue_static_mesh"):
            bad.append(f"{sid}: missing cab_ue_static_mesh")
    return {
        "sidecar": sidecar_path.name,
        "elevator_count": len(elevs),
        "full_shells": len(data.get("full_shells") or []),
        "tall_shells": sum(1 for s in data.get("full_shells") or [] if int(s.get("floor_count") or 1) >= 3),
        "tall_without_lift": [s.get("unit_id") for s in data.get("full_shells") or []
                              if int(s.get("floor_count") or 1) >= 3 and not s.get("has_elevator")],
        "bad_elevators": bad,
    }


def audit_cpp_runtime_wiring(spacesite_text: str, interiors_text: str, gamemode_text: str) -> dict[str, Any]:
    # 1. Auto-arm sidecar in Build()
    auto_arms_sidecar = (
        # (The slug is the place's own name, except where an older city plan stands in for it.)
        'InteriorSlug = bApproachesMatched ? Name : ' in spacesite_text
        and re.search(r"if \(!FSpaceCityInteriorManifest::ResolveSidecarPath\(InteriorSlug\)\.IsEmpty\(\)\)\s*\{\s*LoadCityInteriorManifest\(InteriorSlug, bIsModularV2", spacesite_text) is not None
    )
    resolves_meridian_v2 = 'Lower == TEXT("meridian_v2")' in interiors_text
    resolves_mos_karran_v2 = 'Lower == TEXT("mos_karran_v2")' in interiors_text
    legacy_meridian_aliased_to_v11 = 'Lower == TEXT("meridian")' in interiors_text and 'CanonicalSlug = TEXT("meridian_v11")' in interiors_text

    # 2. SetShown() tick preservation for bHasCityInteriorManifest
    m_setshown = re.search(r"void ASpaceSite::SetShown\([^)]*\)\s*\{(.*?)\n\}\n", spacesite_text, re.DOTALL)
    setshown_body = m_setshown.group(1) if m_setshown else ""
    # (The whole body: it closes journeys and stalls before it comes to the tick. The flag must be in the tick's own condition.)
    setshown_preserves_city_tick = re.search(r"SetActorTickEnabled\([^;]*bHasCityInteriorManifest[^;]*\);", setshown_body) is not None

    # 3. Sidecar elevators wired into BuildElevators / ElevatorRuntimes
    m_load = re.search(
        r"bool ASpaceSite::LoadCityInteriorManifest\([^\)]*\)\s*\{(.*?)\n\}\n",
        spacesite_text,
        re.DOTALL,
    )
    load_body = m_load.group(1) if m_load else ""
    sidecar_elevators_wired = (
        "BuildElevators" in load_body
        or "CanonicalElevators" in spacesite_text
        or "ElevatorRuntimes" in load_body
    )

    # 4. Populate() stroller NPC cap for megacities
    m_pop = re.search(
        r"void ASpaceSite::Populate\([^\)]*\)\s*\{(.*?)\n\}\n",
        spacesite_text,
        re.DOTALL,
    )
    pop_body = m_pop.group(1) if m_pop else ""
    populate_caps_strollers = any(tok in pop_body for tok in ("MaxStrollers", "MaxPaths", "FMath::Min", "Stride", "People.Num() >="))

    # 5. GameMode live city spawn wiring
    gamemode_spawns_meridian_v2 = 'TEXT("meridian_v2")' in gamemode_text
    gamemode_spawns_mos_karran_v2 = 'TEXT("mos_karran_v2")' in gamemode_text

    extra_block_start = gamemode_text.find("const FWorldSettlementSpec ExtraSpecs[]")
    extra_block = gamemode_text[extra_block_start:extra_block_start + 2200] if extra_block_start >= 0 else ""
    extra_specs_has_services = "NewPlace.bServices = true" in extra_block

    return {
        "auto_arms_sidecar": auto_arms_sidecar,
        "resolves_meridian_v2": resolves_meridian_v2,
        "resolves_mos_karran_v2": resolves_mos_karran_v2,
        "legacy_meridian_aliased_to_v11": legacy_meridian_aliased_to_v11,
        "setshown_preserves_city_tick": setshown_preserves_city_tick,
        "sidecar_elevators_wired": sidecar_elevators_wired,
        "populate_caps_strollers": populate_caps_strollers,
        "gamemode_spawns_meridian_v2": gamemode_spawns_meridian_v2,
        "gamemode_spawns_mos_karran_v2": gamemode_spawns_mos_karran_v2,
        "extra_specs_has_services": extra_specs_has_services,
    }


class TestPlayableCityWiring(unittest.TestCase):
    spacesite_text: str
    interiors_text: str
    gamemode_text: str
    cpp_audit: dict[str, Any]
    meridian_audit: dict[str, Any]
    mos_karran_audit: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.spacesite_text = SPACESITE_CPP.read_text(encoding="utf-8")
        cls.interiors_text = INTERIORS_CPP.read_text(encoding="utf-8")
        cls.gamemode_text = GAMEMODE_CPP.read_text(encoding="utf-8")
        cls.cpp_audit = audit_cpp_runtime_wiring(cls.spacesite_text, cls.interiors_text, cls.gamemode_text)
        cls.meridian_audit = audit_site_gameplay_schema(MERIDIAN_JSON, cls.spacesite_text)
        cls.mos_karran_audit = audit_site_gameplay_schema(MOS_KARRAN_JSON, cls.spacesite_text)

    def test_01_spacesite_auto_arms_city_interiors_for_both_flagship_slugs(self) -> None:
        self.assertTrue(self.cpp_audit["auto_arms_sidecar"])
        self.assertTrue(self.cpp_audit["resolves_meridian_v2"])
        self.assertTrue(self.cpp_audit["resolves_mos_karran_v2"])
        self.assertTrue(MERIDIAN_SIDECAR.is_file(), f"Missing {MERIDIAN_SIDECAR}")
        self.assertTrue(MOS_KARRAN_SIDECAR.is_file(), f"Missing {MOS_KARRAN_SIDECAR}")

    def test_02_meridian_v2_exterior_gameplay_schema_100pct_compatible(self) -> None:
        self.assertEqual(self.meridian_audit["issues"], [], f"meridian_v2 schema issues: {self.meridian_audit['issues']}")
        self.assertGreaterEqual(self.meridian_audit["pads"], 12)
        self.assertGreaterEqual(self.meridian_audit["npc_spots"], 100)
        self.assertGreaterEqual(self.meridian_audit["walk_paths_loaded_ge3"], 1000)
        self.assertGreaterEqual(self.meridian_audit["clear_boxes"], 300)

    def test_03_sidecar_canonical_elevators_match_build_elevators_schema(self) -> None:
        mer_el = audit_sidecar_elevators(MERIDIAN_SIDECAR)
        mk_el = audit_sidecar_elevators(MOS_KARRAN_SIDECAR)
        self.assertGreaterEqual(mer_el["elevator_count"], 100)
        self.assertEqual(mer_el["bad_elevators"], [])
        # The selection of 150 interiors is mostly low houses now: 30 of three floors or more. Not a round number but the rule is what
        # counts: each of those has its lift, in both cities, and no lower house has one.
        self.assertGreaterEqual(mk_el["elevator_count"], 30)
        for city in (mer_el, mk_el):
            self.assertEqual(city["tall_without_lift"], [], city["sidecar"])
            self.assertEqual(city["elevator_count"], city["tall_shells"], city["sidecar"])
        self.assertEqual(mk_el["bad_elevators"], [])

    def test_04_mos_karran_v2_exterior_gameplay_schema_matches_spacesite_cpp(self) -> None:
        self.assertEqual(
            self.mos_karran_audit["issues"],
            [],
            "mos_karran_v2.json gameplay keys mismatch SpaceSite.cpp parsers:\n  - "
            + "\n  - ".join(self.mos_karran_audit["issues"]),
        )

    def test_05_spacesite_playable_city_runtime_safety_gates(self) -> None:
        gaps: list[str] = []
        if not self.cpp_audit["setshown_preserves_city_tick"]:
            gaps.append("ASpaceSite::SetShown() disables Tick for bHasCityInteriorManifest unless an elevator is moving")
        if not self.cpp_audit["sidecar_elevators_wired"]:
            gaps.append(
                "ASpaceSite::LoadCityInteriorManifest() does not register sidecar elevators[] into BuildElevators() "
                "(115 Meridian + 48 Mos Karran shafts stay unphysicalized because exterior JSONs lack top-level elevators[])"
            )
        if not self.cpp_audit["populate_caps_strollers"]:
            gaps.append(
                f"ASpaceSite::Populate() spawns 2 strollers per walk_path uncapped -> "
                f"{self.meridian_audit['uncapped_populate_npcs']} live ASpaceNpc actors in meridian_v2 "
                f"and {self.mos_karran_audit['uncapped_populate_npcs']} in mos_karran_v2!"
            )
        self.assertEqual(gaps, [], "SpaceSite.cpp playable megacity runtime gaps:\n  - " + "\n  - ".join(gaps))

    def test_06_gamemode_spawns_v2_flagship_cities_with_services(self) -> None:
        gaps: list[str] = []
        if not self.cpp_audit["gamemode_spawns_meridian_v2"]:
            gaps.append("SpaceGameMode::SetUpPlaces() still spawns legacy monolithic 'meridian' instead of 'meridian_v2'")
        if not self.cpp_audit["gamemode_spawns_mos_karran_v2"]:
            gaps.append("SpaceGameMode::SetUpPlaces() spawns legacy 'world_sunreach' on Kharis instead of 'mos_karran_v2'")
        if not self.cpp_audit["extra_specs_has_services"]:
            gaps.append("SpaceGameMode::SetUpPlaces() ExtraSpecs (Hale/Kharis/Vesper/Pelagos) omits NewPlace.bServices = true")
        self.assertEqual(gaps, [], "SpaceGameMode.cpp live playable city spawn gaps:\n  - " + "\n  - ".join(gaps))


def print_report() -> None:
    ss = SPACESITE_CPP.read_text(encoding="utf-8")
    ci = INTERIORS_CPP.read_text(encoding="utf-8")
    gm = GAMEMODE_CPP.read_text(encoding="utf-8")
    cpp = audit_cpp_runtime_wiring(ss, ci, gm)
    mer = audit_site_gameplay_schema(MERIDIAN_JSON, ss)
    mk = audit_site_gameplay_schema(MOS_KARRAN_JSON, ss)
    mer_el = audit_sidecar_elevators(MERIDIAN_SIDECAR)
    mk_el = audit_sidecar_elevators(MOS_KARRAN_SIDECAR)

    print("=== Playable City Boot-Path & Live Gameplay Wiring Report ===")
    print(
        f"Auto-arm sidecar in Build(): {cpp['auto_arms_sidecar']} "
        f"(meridian_v2={cpp['resolves_meridian_v2']}, mos_karran_v2={cpp['resolves_mos_karran_v2']}, "
        f"WARN_legacy_meridian_aliased_to_v11={cpp['legacy_meridian_aliased_to_v11']})"
    )
    print(
        f"Port Meridian V11 (meridian_v2.json): pads={mer['pads']}, npc_spots={mer['npc_spots']}, "
        f"walk_paths={mer['walk_paths_loaded_ge3']}/{mer['walk_paths_total']} (>=3 pts), "
        f"lights={mer['lights']}, clear_boxes={mer['clear_boxes']}, ext_elev={mer['exterior_elevators']}, "
        f"sidecar_elev={mer_el['elevator_count']} (bad={len(mer_el['bad_elevators'])}), "
        f"uncapped_npcs={mer['uncapped_populate_npcs']}, schema_issues={len(mer['issues'])}"
    )
    print(
        f"Mos Karran V4 (mos_karran_v2.json):   pads={mk['pads']}, npc_spots={mk['npc_spots']}, "
        f"walk_paths={mk['walk_paths_loaded_ge3']}/{mk['walk_paths_total']} (>=3 pts), "
        f"lights={mk['lights']}, clear_boxes={mk['clear_boxes']}, ext_elev={mk['exterior_elevators']}, "
        f"sidecar_elev={mk_el['elevator_count']} (bad={len(mk_el['bad_elevators'])}), "
        f"uncapped_npcs={mk['uncapped_populate_npcs']}, schema_issues={len(mk['issues'])}"
    )
    for iss in mk["issues"]:
        print(f"  [mos_karran_v2 SCHEMA] {iss}")
    print("SpaceSite.cpp runtime gates:")
    print(f"  SetShown() preserves bHasCityInteriorManifest tick : {cpp['setshown_preserves_city_tick']}")
    print(f"  Sidecar elevators[] wired into BuildElevators()    : {cpp['sidecar_elevators_wired']}")
    print(f"  Populate() caps megacity stroller NPCs             : {cpp['populate_caps_strollers']}")
    print("SpaceGameMode.cpp live playable spawn gates:")
    print(f"  Spawns meridian_v2 on Arden                        : {cpp['gamemode_spawns_meridian_v2']}")
    print(f"  Spawns mos_karran_v2 on Kharis                     : {cpp['gamemode_spawns_mos_karran_v2']}")
    print(f"  ExtraSpecs sets NewPlace.bServices = true          : {cpp['extra_specs_has_services']}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
        sys.exit(0)
    unittest.main()
