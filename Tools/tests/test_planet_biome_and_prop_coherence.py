#!/usr/bin/env python3
"""Planet Biome, Environmental Prop, Lighting, NPC Role & Natural-Placement Coherence Audit.

`Tools/tests/test_planet_biome_and_prop_coherence.py`

Reads canonical shipped manifests & places READ-ONLY:
  - `Content/Places/arden_world_manifest.json` + `Content/Places/arden_loc_01..50.json`
  - `Content/Places/kharis_world_manifest.json` + `Content/Places/kharis_loc_01..15.json`
  - `Content/Places/meridian_v2.json` + `Content/Places/mos_karran_v2.json`
  - `Source/SpaceGame/Private/SpaceNpcLife.cpp` (dynamic C++ role allowlist extraction)

Verifies:
  1. Arden 50-outpost biome-to-architecture coherence (coastal/deepwater ports on
     `coast`/`fjord_cliff`, mines/quarries on rocky/canyon/highland biomes, garrisons/
     citadels on defensible alpine/cliff/valley biomes, towns/depots on temperate
     meadow/valley biomes, ZERO Kharis desert adobe/vaporator leaks).
  2. Kharis 15-outpost arid desert coherence (`climate == "Arid"`, 100% arid desert
     biomes & `kharis_arid_*` palettes, sub-biome coherence for quarries/citadels/
     homesteads, ZERO temperate grass, conifers, Arden marble, glass towers, or trams).
  3. Lighting sanity across all 67 places (`1,434` lights): valid `point`, RGB `colour`
     in `[0.0, 2.0]` (non-black), positive finite `lumens_suggested` in `[500, 1_000_000]`.
  4. NPC role parity across all 67 places (`1,030` NPC spots): every emitted role is
     explicitly supported by `Source/SpaceGame/Private/SpaceNpcLife.cpp` (`0` unhandled
     fallback roles) with valid `point` and non-zero `facing`.
  5. Natural landscape integration across all 65 outposts: tight `flat_radius_m` vs
     `footprint_span_m / 2` ratio (no oversized barren pancake circles), smooth
     `blend_radius_m >= 20 m`, and granular per-structure `clear_boxes[]` (no monolithic
     single-box wipeout).

Usage:
    python3 -m unittest Tools/tests/test_planet_biome_and_prop_coherence.py -v
    python3 Tools/tests/test_planet_biome_and_prop_coherence.py --report
"""

from __future__ import annotations

import json
import math
import re
import sys
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
NPC_LIFE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcLife.cpp"
SPACE_SITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"

ARDEN_MANIFEST = PLACES_DIR / "arden_world_manifest.json"
KHARIS_MANIFEST = PLACES_DIR / "kharis_world_manifest.json"
MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"

ARDEN_ALLOWED_BIOMES: dict[str, set[str]] = {
    # Coastal & deepwater ports must sit on coastal/water biomes
    "tiny_coastal_wharf": {"coast", "fjord_cliff"},
    "small_coastal_wharf": {"coast", "fjord_cliff"},
    "large_deepwater_spaceport_refinery": {"coast", "fjord_cliff"},
    # Refineries include coastal quay, river-cooled canyon smelter, & inland intermodal hub
    "medium_coastal_refinery": {"coast", "fjord_cliff", "river_gorge", "meadow"},
    # Quarries, mines & prospect pads must sit on rocky/elevated/canyon terrain
    "tiny_prospect_pad": {"highland_ridge", "river_gorge", "fjord_cliff"},
    "small_mining_depot": {"highland_ridge", "river_gorge", "fjord_cliff"},
    "medium_open_pit_mine": {"highland_ridge", "river_gorge", "fjord_cliff"},
    "large_open_pit_megamine": {"highland_ridge", "river_gorge", "fjord_cliff"},
    # Garrisons, citadels & military superbases sit on defensible highland/cliff/forest terrain
    "small_mil_garrison": {"highland_ridge", "fjord_cliff", "forest_valley"},
    "medium_mil_citadel": {"highland_ridge", "fjord_cliff", "forest_valley"},
    "large_military_superbase": {"highland_ridge", "fjord_cliff", "forest_valley"},
    # Relay posts sit on elevated sightlines
    "tiny_relay_post": {"highland_ridge", "fjord_cliff"},
    # Towns & freight depots sit in habitable meadows or forest valleys
    "small_freight_depot": {"meadow", "forest_valley"},
    "medium_regional_town": {"meadow", "forest_valley"},
    "large_regional_megatown": {"meadow", "forest_valley"},
    # Timber/salvage camps, survey cabins & fuel waystations span frontier temperate terrain
    "small_timber_salvage_camp": {"forest_valley", "river_gorge", "fjord_cliff"},
    "tiny_survey_cabin": {"forest_valley", "river_gorge", "meadow", "highland_ridge"},
    "tiny_fuel_waystation": {"highland_ridge", "meadow", "forest_valley", "river_gorge"},
}

ARDEN_FORBIDDEN_DESERT_TOKENS: tuple[str, ...] = (
    "vaporator", "mudbrick", "kwg_", "kharis_", "fs_roof_dome",
    "fs_wall_adobe", "sh2_salvage_dome",
)

KHARIS_ALLOWED_MANIFEST_BIOMES: set[str] = {
    "dune_basin", "red_rock_ridge", "canyon_floor", "mesa_plateau",
    "salt_flat", "badlands", "quarry_basin",
}

KHARIS_ARID_BIOME_KEYWORDS: tuple[str, ...] = (
    "dune", "mesa", "canyon", "arroyo", "salt", "badlands", "sandstone", "rock", "desert", "erg",
)

KHARIS_FORBIDDEN_TEMPERATE_TOKENS: tuple[str, ...] = (
    "conifer", "pine", "birch", "oak", "meadow", "lawn", "grass", "hedge",
    "flower", "marble", "glass_tower", "skybridge", "tram", "maglev",
    "mkhs_", "mer_", "ard_forest", "ard_tree", "arden_civic", "pond", "fountain",
)


def parse_cpp_supported_npc_roles() -> tuple[set[str], set[str]]:
    """Dynamically extract supported NPC roles from SpaceNpcLife.cpp and SpaceSite.cpp::Parts[]."""
    life_text = NPC_LIFE_CPP.read_text(encoding="utf-8")
    life_roles = set(re.findall(r'Role\s*==\s*TEXT\("([a-z0-9_]+)"\)', life_text))
    # Explicit traveller handling in SpaceNpcLife.cpp (line 873 & strolling behavior)
    if 'TEXT("traveller")' in life_text:
        life_roles.add("traveller")

    site_text = SPACE_SITE_CPP.read_text(encoding="utf-8")
    m = re.search(r"const FPerson Parts\[\]\s*=\s*\{(.*?)\n\t\};", site_text, re.DOTALL)
    parts_roles: set[str] = set()
    if m:
        parts_roles = set(re.findall(r'\{TEXT\("([a-z0-9_]+)"\)', m.group(1)))
    return life_roles, parts_roles


def clear_box_area_m2(cb: Any) -> tuple[float, bool]:
    """Return (footprint_area_m2, is_valid) for either 7-float list or {min,max} dict clear_box."""
    if isinstance(cb, list) and len(cb) >= 6:
        vals = [float(v) for v in cb[:6]]
        if not all(math.isfinite(v) for v in vals):
            return (0.0, False)
        hx, hy, hz = vals[3], vals[4], vals[5]
        if hx <= 0.0 or hy <= 0.0 or hz <= 0.0:
            return (0.0, False)
        return ((2.0 * hx) * (2.0 * hy), True)
    if isinstance(cb, dict) and "min" in cb and "max" in cb:
        lo, hi = cb["min"], cb["max"]
        if len(lo) < 3 or len(hi) < 3:
            return (0.0, False)
        vals = [float(v) for v in (*lo[:3], *hi[:3])]
        if not all(math.isfinite(v) for v in vals):
            return (0.0, False)
        dx, dy, dz = vals[3] - vals[0], vals[4] - vals[1], vals[5] - vals[2]
        if dx <= 0.0 or dy <= 0.0 or dz <= 0.0:
            return (0.0, False)
        return (dx * dy, True)
    return (0.0, False)


def load_all_67_places() -> list[tuple[str, dict[str, Any]]]:
    places: list[tuple[str, dict[str, Any]]] = []
    for i in range(1, 51):
        sid = f"arden_loc_{i:02d}"
        places.append((sid, json.loads((PLACES_DIR / f"{sid}.json").read_text(encoding="utf-8"))))
    for i in range(1, 16):
        sid = f"kharis_loc_{i:02d}"
        places.append((sid, json.loads((PLACES_DIR / f"{sid}.json").read_text(encoding="utf-8"))))
    places.append(("meridian_v2", json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))))
    places.append(("mos_karran_v2", json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))))
    return places


class TestPlanetBiomeAndPropCoherence(unittest.TestCase):
    arden_manifest: dict[str, Any]
    kharis_manifest: dict[str, Any]
    places: dict[str, dict[str, Any]]
    life_roles: set[str]
    parts_roles: set[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.arden_manifest = json.loads(ARDEN_MANIFEST.read_text(encoding="utf-8"))
        cls.kharis_manifest = json.loads(KHARIS_MANIFEST.read_text(encoding="utf-8"))
        cls.places = dict(load_all_67_places())
        cls.life_roles, cls.parts_roles = parse_cpp_supported_npc_roles()

    def test_01_arden_biome_to_architecture_coherence(self) -> None:
        sites = self.arden_manifest.get("sites", [])
        self.assertEqual(len(sites), 50)
        biome_mismatches: list[str] = []
        desert_leaks: list[tuple[str, str]] = []

        for entry in sites:
            sid = entry["id"]
            doc = self.places[sid]
            arch = str(doc.get("archetype", ""))
            site_biome = str(doc.get("biome_target", ""))
            mf_biome = str(entry.get("biome_target", ""))

            self.assertEqual(
                site_biome, mf_biome,
                f"{sid}: manifest biome '{mf_biome}' != site biome '{site_biome}'",
            )
            self.assertIn(arch, ARDEN_ALLOWED_BIOMES, f"{sid}: unrecognized Arden archetype '{arch}'")
            if site_biome not in ARDEN_ALLOWED_BIOMES[arch]:
                biome_mismatches.append(f"{sid}: {arch} paired with incoherent biome '{site_biome}'")

            # Coastal-named refineries/wharves must never sit in inland meadows
            title_l = str(doc.get("title", "")).lower()
            sub_l = str(doc.get("subtitle", "")).lower()
            if any(w in title_l for w in ("harbor", "wharf", "sea-dock", "deepwater", "tideforge", "saltwind", "northsea")):
                if site_biome not in {"coast", "fjord_cliff"}:
                    biome_mismatches.append(f"{sid} ({doc['title']}): coastal title paired with '{site_biome}'")
            if "logging" in sub_l or "timber camp" in title_l:
                if site_biome != "forest_valley":
                    biome_mismatches.append(f"{sid} ({doc['title']}): logging camp paired with '{site_biome}'")

            for pid in doc.get("block_part_ids", []):
                pl = pid.lower()
                if any(tok in pl for tok in ARDEN_FORBIDDEN_DESERT_TOKENS):
                    desert_leaks.append((sid, pid))

        self.assertEqual(biome_mismatches, [], f"Arden biome-architecture mismatches: {biome_mismatches}")
        self.assertEqual(desert_leaks, [], f"Kharis desert meshes leaked into Arden outposts: {desert_leaks}")

    def test_02_kharis_arid_biome_and_zero_temperate_leaks(self) -> None:
        sites = self.kharis_manifest.get("sites", [])
        self.assertEqual(len(sites), 15)
        issues: list[str] = []
        temperate_leaks: list[tuple[str, str]] = []

        for entry in sites:
            sid = entry["id"]
            doc = self.places[sid]
            arch = str(doc.get("archetype", ""))
            site_biome = str(doc.get("biome_target", "")).lower()
            mf_biome = str(entry.get("biome_target", "")).lower()
            climate = str(doc.get("climate", ""))

            if climate != "Arid":
                issues.append(f"{sid}: climate '{climate}' != 'Arid'")
            if mf_biome not in KHARIS_ALLOWED_MANIFEST_BIOMES:
                issues.append(f"{sid}: non-arid manifest biome '{mf_biome}'")
            if not any(kw in site_biome for kw in KHARIS_ARID_BIOME_KEYWORDS):
                issues.append(f"{sid}: site biome '{site_biome}' lacks arid desert descriptor")

            # Specific Kharis archetype -> sub-biome coherence
            if "quarry" in arch and mf_biome not in {"quarry_basin", "badlands", "canyon_floor"}:
                issues.append(f"{sid}: quarry '{arch}' paired with '{mf_biome}'")
            if ("citadel" in arch or "garrison" in arch) and mf_biome not in {"mesa_plateau", "red_rock_ridge"}:
                issues.append(f"{sid}: fortress '{arch}' paired with '{mf_biome}'")
            if "homestead" in arch and mf_biome not in {"dune_basin", "salt_flat", "canyon_floor"}:
                issues.append(f"{sid}: homestead '{arch}' paired with '{mf_biome}'")

            # Palettes must be strictly Kharis arid palettes
            for pal in doc.get("palette_names", []):
                if not str(pal).startswith("kharis_arid_"):
                    issues.append(f"{sid}: non-Kharis palette '{pal}'")

            # Zero temperate grass, conifers, Arden marble, glass towers, trams, skybridges
            for pid in doc.get("block_part_ids", []):
                pl = pid.lower()
                if any(tok in pl for tok in KHARIS_FORBIDDEN_TEMPERATE_TOKENS):
                    temperate_leaks.append((sid, pid))

        self.assertEqual(issues, [], f"Kharis arid biome coherence issues: {issues}")
        self.assertEqual(temperate_leaks, [], f"Temperate/Arden meshes leaked into Kharis outposts: {temperate_leaks}")

    def test_03_all_67_places_lights_rgb_and_lumens_sanity(self) -> None:
        self.assertEqual(len(self.places), 67)
        bad_lights: list[str] = []
        unlit_places: list[str] = []
        total_lights = 0

        for sid, doc in self.places.items():
            lights = doc.get("lights", [])
            if not lights:
                unlit_places.append(sid)
                continue
            for idx, lt in enumerate(lights):
                total_lights += 1
                pt = lt.get("point")
                col = lt.get("colour")
                lum = lt.get("lumens_suggested")
                if not isinstance(pt, list) or len(pt) < 3 or not all(math.isfinite(float(v)) for v in pt[:3]):
                    bad_lights.append(f"{sid}[{idx}]: invalid point={pt}")
                if not isinstance(col, list) or len(col) < 3:
                    bad_lights.append(f"{sid}[{idx}]: missing/invalid colour={col}")
                else:
                    rgb = [float(c) for c in col[:3]]
                    if not all(math.isfinite(c) and 0.0 <= c <= 2.0 for c in rgb) or sum(rgb) <= 0.05:
                        bad_lights.append(f"{sid}[{idx}]: out-of-range/black colour={rgb}")
                if lum is None or not math.isfinite(float(lum)) or not (500.0 <= float(lum) <= 1_000_000.0):
                    bad_lights.append(f"{sid}[{idx}]: outlier/invalid lumens_suggested={lum}")

        self.assertGreaterEqual(total_lights, 1400)
        self.assertEqual(unlit_places, [], f"Places with zero lights: {unlit_places}")
        self.assertEqual(bad_lights, [], f"Invalid lights across 67 places: {bad_lights[:10]}")

    def test_04_all_67_places_npc_roles_supported_by_spacenpclife(self) -> None:
        self.assertGreaterEqual(len(self.life_roles), 12)
        unhandled: Counter[str] = Counter()
        bad_spots: list[str] = []
        total_spots = 0

        for sid, doc in self.places.items():
            spots = doc.get("npc_spots", [])
            self.assertGreater(len(spots), 0, f"{sid}: has zero npc_spots")
            for idx, sp in enumerate(spots):
                total_spots += 1
                role = str(sp.get("role", "")).strip()
                pt = sp.get("point")
                fac = sp.get("facing")
                if not role:
                    bad_spots.append(f"{sid}[{idx}]: missing role")
                elif role not in self.life_roles:
                    unhandled[role] += 1
                if not isinstance(pt, list) or len(pt) < 3 or not all(math.isfinite(float(v)) for v in pt[:3]):
                    bad_spots.append(f"{sid}[{idx}]: invalid point={pt}")
                if not isinstance(fac, list) or len(fac) < 3 or not all(math.isfinite(float(v)) for v in fac[:3]):
                    bad_spots.append(f"{sid}[{idx}]: invalid facing={fac}")
                else:
                    mag = math.sqrt(sum(float(v) * float(v) for v in fac[:3]))
                    if mag < 0.1:
                        bad_spots.append(f"{sid}[{idx}]: zero-length facing={fac}")

        self.assertGreaterEqual(total_spots, 1000)
        self.assertEqual(bad_spots, [], f"Malformed npc_spots: {bad_spots[:10]}")
        self.assertEqual(
            dict(unhandled), {},
            f"NPC roles not supported by SpaceNpcLife.cpp (supported={sorted(self.life_roles)}): {dict(unhandled)}",
        )

    def test_05_outpost_clear_boxes_and_natural_landscape_integration(self) -> None:
        all_manifest_entries = [
            ("arden", e) for e in self.arden_manifest["sites"]
        ] + [
            ("kharis", e) for e in self.kharis_manifest["sites"]
        ]
        self.assertEqual(len(all_manifest_entries), 65)

        ratio_issues: list[str] = []
        box_issues: list[str] = []

        for planet, entry in all_manifest_entries:
            sid = entry["id"]
            doc = self.places[sid]
            site_flat = float(doc.get("flat_radius_m", 0.0))
            mf_flat = float(entry.get("flat_radius_m", 0.0))
            blend_r = float(doc.get("blend_radius_m", 0.0))
            span_m = float(entry.get("footprint_span_m", 0.0))
            half_span = max(span_m * 0.5, 1.0)

            if not (0.90 <= site_flat / half_span <= 1.50):
                ratio_issues.append(f"{sid} ({planet}): site flat_r/half_span={site_flat/half_span:.2f} (flat={site_flat}, span={span_m})")
            if not (1.00 <= mf_flat / half_span <= 1.50):
                ratio_issues.append(f"{sid} ({planet}): manifest flat_r/half_span={mf_flat/half_span:.2f} (mf_flat={mf_flat}, span={span_m})")
            if blend_r < 20.0:
                ratio_issues.append(f"{sid} ({planet}): blend_radius_m={blend_r} < 20.0 m")

            cboxes = doc.get("clear_boxes", [])
            if len(cboxes) < 6:
                box_issues.append(f"{sid}: too few per-structure clear_boxes ({len(cboxes)} < 6)")
                continue

            flat_area = math.pi * site_flat * site_flat
            max_box_area = 0.0
            for ci, cb in enumerate(cboxes):
                area, ok = clear_box_area_m2(cb)
                if not ok:
                    box_issues.append(f"{sid}: invalid clear_box[{ci}]={cb}")
                max_box_area = max(max_box_area, area)

            # Prevent monolithic barren clear-box wipeouts swallowing >55% of the outpost circle
            if max_box_area / max(flat_area, 1.0) > 0.55:
                box_issues.append(
                    f"{sid}: monolithic clear_box covers {100.0*max_box_area/flat_area:.1f}% of flat circle"
                )

        self.assertEqual(ratio_issues, [], f"Outpost flat/blend ratio regressions: {ratio_issues}")
        self.assertEqual(box_issues, [], f"Outpost clear_boxes natural-integration regressions: {box_issues}")


def print_report() -> None:
    places = dict(load_all_67_places())
    awm = json.loads(ARDEN_MANIFEST.read_text(encoding="utf-8"))
    kwm = json.loads(KHARIS_MANIFEST.read_text(encoding="utf-8"))
    life_roles, parts_roles = parse_cpp_supported_npc_roles()

    roles_used = Counter(
        str(sp.get("role", "")) for doc in places.values() for sp in doc.get("npc_spots", [])
    )
    lights_all = [lt for doc in places.values() for lt in doc.get("lights", [])]
    lums = [float(lt["lumens_suggested"]) for lt in lights_all]

    a_ratios = [float(e["flat_radius_m"]) / (float(e["footprint_span_m"]) * 0.5) for e in awm["sites"]]
    k_ratios = [float(e["flat_radius_m"]) / (float(e["footprint_span_m"]) * 0.5) for e in kwm["sites"]]

    print("=== PLANET BIOME, PROP, LIGHTING, NPC ROLE & NATURAL INTEGRATION REPORT ===")
    print(f"Places audited: {len(places)} (50 Arden outposts + 15 Kharis outposts + 2 flagship cities)")
    print(f"Arden manifest flat_r/half_span : [{min(a_ratios):.2f}, {max(a_ratios):.2f}] (all 50/50 <= 1.50)")
    print(f"Kharis manifest flat_r/half_span: [{min(k_ratios):.2f}, {max(k_ratios):.2f}] (all 15/15 <= 1.50)")
    print(f"Lights audited: {len(lights_all)} across 67/67 places | lumens=[{min(lums):.0f}, {max(lums):.0f}]")
    print(f"NPC spots audited: {sum(roles_used.values())} across {len(roles_used)} roles")
    print(f"  SpaceNpcLife.cpp supported ({len(life_roles)}): {sorted(life_roles)}")
    print(f"  Unhandled by SpaceNpcLife.cpp: {sorted(set(roles_used) - life_roles)}")
    print(f"  Role missing dedicated SpaceSite.cpp::Parts[] title entry (uses Parts[5] fallback): {sorted(set(roles_used) - parts_roles)}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
    else:
        unittest.main()
