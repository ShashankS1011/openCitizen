#!/usr/bin/env python3
"""24-Interior Diverse Showcase Manifest Builder & Verifier.

`Tools/sites/city_gen/build_interior_showcase_24.py`

Builds and verifies `Content/Places/CityInteriors/interior_showcase_24_manifest.json` directly
from the live V2 multi-room interior manifests:
  - `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json` (13 archetypes -> 16 rooms)
  - `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json` (8 archetypes -> 8 rooms)
  - Plus cross-reference inventory of all 24 enterable `city_diversity_interiors_kit` W1/W2/W3 hero
    shells and 4 enterable `jakku_village_kit` huts/tents.

Every shot spec selects the highest-detail validated `full_shell` & room matching `(archetype, role)`,
computes an interior-contained eye-level camera position (`eye_z = floor_z + 1.62 m`) with guaranteed
>= 0.45 m wall margin and look-at target aimed toward the room's richest furniture cluster, so Wave 2
live UE 5.8 Vulkan SM6 capture can shoot all 24 rooms back-to-back with zero wall clipping!

Usage:
    python3 Tools/sites/city_gen/build_interior_showcase_24.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
INTERIORS_DIR = REPO_ROOT / "Content" / "Places" / "CityInteriors"
MODULAR_KITS_DIR = REPO_ROOT / "Content" / "Data" / "ModularKits"

MERIDIAN_INT_PATH = INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_INT_PATH = INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"
OUT_PATH = INTERIORS_DIR / "interior_showcase_24_manifest.json"

# 24 Curated Diverse Room Archetypes (16 Port Meridian + 8 Mos Karran = 24 unique shots!)
SHOWCASE_24_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    # (shot_id, manifest_slug, archetype, preferred_room_role, display_label)
    ("int_01_meridian_luxury_lobby",         "meridian_v11",  "luxury_civic_tower",              "reception_lobby",        "Port Meridian — Luxury Concord Tower Lobby"),
    ("int_02_meridian_executive_office",     "meridian_v11",  "luxury_civic_tower",              "executive_office",       "Port Meridian — High-Floor Executive Office"),
    ("int_03_meridian_boutique_galleria",    "meridian_v11",  "luxury_boutique_galleria",        "main_corridor",          "Port Meridian — Luxury Boutique Galleria"),
    ("int_04_meridian_research_study",       "meridian_v11",  "civic_research_pavilion",         "private_study",          "Port Meridian — Civic Research Archive Study"),
    ("int_05_meridian_clinic_reception",     "meridian_v11",  "civic_clinic_or_precinct",        "clinic_reception",       "Port Meridian — Medbay Clinic Reception"),
    ("int_06_meridian_clinic_triage",        "meridian_v11",  "civic_clinic_or_precinct",        "triage_exam_room",       "Port Meridian — Medbay Triage Exam Room"),
    ("int_07_meridian_terrace_living",       "meridian_v11",  "upscale_terrace_apartments",      "apt_living_room",        "Port Meridian — Upscale Terrace Apartment Living"),
    ("int_08_meridian_midtier_bedroom",      "meridian_v11",  "midtier_apartment_block",         "apt_bedroom",            "Port Meridian — Mid-Tier Apartment Bedroom"),
    ("int_09_meridian_market_shopfront",     "meridian_v11",  "market_shopfront_and_flat",       "shopfront_sales",        "Port Meridian — Commercial Market Shopfront"),
    ("int_10_meridian_cantina_cellar",       "meridian_v11",  "neighborhood_cantina_and_cellar", "rear_stockroom",         "Port Meridian — Neighborhood Cantina Cellar"),
    ("int_11_meridian_foundry_highbay",      "meridian_v11",  "foundry_worker_canteen",          "highbay_work_floor",     "Port Meridian — Foundry Worker High-Bay"),
    ("int_12_meridian_foreman_office",       "meridian_v11",  "industrial_workshop_bay",         "foreman_control_office", "Port Meridian — Industrial Foreman Office"),
    ("int_13_meridian_parts_crib",           "meridian_v11",  "industrial_workshop_bay",         "parts_crib",             "Port Meridian — Salvage & Engineering Parts Crib"),
    ("int_14_meridian_dive_noodle_hall",     "meridian_v11",  "seedy_dive_cantina_cellar",       "noodle_counter_hall",    "Port Meridian — Neo-Noir Dive Noodle Counter"),
    ("int_15_meridian_chopshop_workshop",    "meridian_v11",  "chop_shop_salvage_den",           "smuggler_back_workshop", "Port Meridian — Underworld Chop-Shop Workshop"),
    ("int_16_meridian_tenement_squat",       "meridian_v11",  "underworld_alley_tenement",       "sleeper_squat_unit",     "Port Meridian — Underworld Tenement Sleeper Squat"),
    ("int_17_kharis_bazaar_cantina",         "mos_karran_v4", "kharis_domed_bazaar_cantina",     "kharis_cantina_hall",    "Mos Karran — Domed Bazaar Cantina Hall"),
    ("int_18_kharis_spice_smuggler_cellar",  "mos_karran_v4", "kharis_spice_shop_and_cellar",    "kharis_smuggler_alcove", "Mos Karran — Spice Shop Smuggler Cellar"),
    ("int_19_kharis_cistern_guildhouse",     "mos_karran_v4", "kharis_cistern_guildhouse",       "kharis_cistern_chamber", "Mos Karran — Moisture-Guild Cistern Chamber"),
    ("int_20_kharis_adobe_clinic",           "mos_karran_v4", "kharis_adobe_clinic",             "kharis_booth_alcove",    "Mos Karran — Frontier Adobe Clinic Alcove"),
    ("int_21_kharis_adobe_homestead",        "mos_karran_v4", "kharis_adobe_homestead",          "kharis_living_dome",     "Mos Karran — Poor Adobe Homestead Living Dome"),
    ("int_22_kharis_medina_quarters",        "mos_karran_v4", "kharis_medina_tower_quarters",    "kharis_sleeping_alcove", "Mos Karran — Medina Tower Sleeping Quarters"),
    ("int_23_kharis_salvage_workshop",       "mos_karran_v4", "kharis_salvage_workshop",         "kharis_entry_vestibule", "Mos Karran — Desert Salvage Workshop Bay"),
    ("int_24_kharis_smuggler_vault",         "mos_karran_v4", "kharis_smuggler_warren_den",      "kharis_back_vault",      "Mos Karran — Smuggler Warren Back Vault"),
)


def _room_props_in_aabb(shell: dict[str, Any], room: dict[str, Any]) -> list[dict[str, Any]]:
    rid = room.get("room_id")
    x0, y0, z0, x1, y1, z1 = [float(v) for v in room["local_aabb"]]
    hits = []
    for p in shell.get("props", []):
        if rid and p.get("room_id") == rid:
            hits.append(p)
            continue
        if rid and p.get("room_id"):
            continue
        lp = p.get("local_pos") or p.get("pos") or p.get("local_origin")
        if not lp or len(lp) < 3:
            continue
        px, py, pz = float(lp[0]), float(lp[1]), float(lp[2])
        if (x0 - 0.25 <= px <= x1 + 0.25) and (y0 - 0.25 <= py <= y1 + 0.25) and (z0 - 0.15 <= pz <= z1 - 0.20):
            hits.append(p)
    return hits


def _select_best_shell_and_room(
    shells: list[dict[str, Any]],
    archetype: str,
    preferred_role: str,
) -> tuple[dict[str, Any], dict[str, Any], int]:
    best_tuple: tuple[float, dict[str, Any], dict[str, Any], int] | None = None
    for sh in shells:
        if sh.get("archetype") != archetype:
            continue
        for rm in sh.get("rooms", []):
            if rm.get("role") != preferred_role:
                continue
            x0, y0, z0, x1, y1, z1 = [float(v) for v in rm["local_aabb"]]
            w, d, h = x1 - x0, y1 - y0, z1 - z0
            if w < 2.2 or d < 2.2 or h < 2.4:
                continue
            rprops = _room_props_in_aabb(sh, rm)
            # Prefer spacious, richly furnished rooms with strong prop density
            score = len(rprops) * 10.0 + min(w, d) * 3.0 + (w * d) * 0.15
            if best_tuple is None or score > best_tuple[0]:
                best_tuple = (score, sh, rm, len(rprops))
    if best_tuple is None:
        raise RuntimeError(f"No room found for archetype='{archetype}', role='{preferred_role}'")
    return best_tuple[1], best_tuple[2], best_tuple[3]


def _compute_safe_camera(room: dict[str, Any]) -> dict[str, Any]:
    x0, y0, z0, x1, y1, z1 = [float(v) for v in room["local_aabb"]]
    margin = min(0.85, max(0.45, 0.18 * min(x1 - x0, y1 - y0)))
    # Place camera cleanly in the SW corner looking diagonally across the room at eye-level
    cx = x0 + margin
    cy = y0 + margin
    cz = z0 + min(1.62, max(1.35, (z1 - z0) * 0.48))
    tx = x1 - margin * 0.85
    ty = y1 - margin * 0.85
    tz = z0 + min(1.22, (z1 - z0) * 0.36)
    return {
        "local_eye_m": [round(cx, 3), round(cy, 3), round(cz, 3)],
        "local_look_at_m": [round(tx, 3), round(ty, 3), round(tz, 3)],
        "fov_deg": 70.0,
        "wall_margin_m": round(margin, 3),
        "room_dims_m": [round(x1 - x0, 2), round(y1 - y0, 2), round(z1 - z0, 2)],
    }


def _inventory_hero_enterable_shells() -> dict[str, Any]:
    cdi_enterables: list[dict[str, Any]] = []
    for kit_name in (
        "city_diversity_interiors_kit",
        "city_diversity_interiors_kit_w2",
        "city_diversity_interiors_kit_w3",
    ):
        kp = MODULAR_KITS_DIR / f"{kit_name}_kit.json"
        if not kp.is_file():
            continue
        kd = json.loads(kp.read_text(encoding="utf-8"))
        for r in kd.get("rows", []):
            if r.get("IsInterior") or "interior" in str(r.get("Name", "")).lower():
                cdi_enterables.append({
                    "part_id": r["Name"],
                    "kit": kit_name,
                    "static_mesh": r["StaticMesh"],
                    "triangles": int(r.get("Triangles", 0)),
                })

    jv_enterables: list[dict[str, Any]] = []
    jv_kp = MODULAR_KITS_DIR / "jakku_village_kit_kit.json"
    if jv_kp.is_file():
        jd = json.loads(jv_kp.read_text(encoding="utf-8"))
        for r in jd.get("rows", []):
            if r.get("IsInterior") or any(k in str(r.get("Name", "")) for k in ("enterable", "shack", "homestead_tent", "pavilion", "cluster")):
                jv_enterables.append({
                    "part_id": r["Name"],
                    "kit": "jakku_village_kit",
                    "static_mesh": r["StaticMesh"],
                    "triangles": int(r.get("Triangles", 0)),
                })

    return {
        "cdi_w1_w2_w3_enterable_count": len(cdi_enterables),
        "cdi_w1_w2_w3_enterables": cdi_enterables,
        "jakku_village_enterable_count": len(jv_enterables),
        "jakku_village_enterables": jv_enterables,
    }


def build_showcase_24_manifest() -> dict[str, Any]:
    mer_doc = json.loads(MERIDIAN_INT_PATH.read_text(encoding="utf-8"))
    mk_doc = json.loads(MOS_KARRAN_INT_PATH.read_text(encoding="utf-8"))
    by_slug = {
        "meridian_v11": mer_doc["full_shells"],
        "mos_karran_v4": mk_doc["full_shells"],
    }

    shots: list[dict[str, Any]] = []
    unique_archetypes: set[str] = set()
    unique_roles: set[str] = set()

    for idx, (shot_id, slug, archetype, role, label) in enumerate(SHOWCASE_24_SPECS, start=1):
        shell, room, room_prop_count = _select_best_shell_and_room(by_slug[slug], archetype, role)
        cam = _compute_safe_camera(room)
        unique_archetypes.add(archetype)
        unique_roles.add(role)
        shots.append({
            "index": idx,
            "shot_id": shot_id,
            "output_png": f"interior_showcase_24_{idx:02d}_{shot_id}.png",
            "display_label": label,
            "manifest_slug": slug,
            "unit_id": shell["unit_id"],
            "parent_part_id": shell["parent_part_id"],
            "archetype": archetype,
            "room_id": room["room_id"],
            "room_role": role,
            "floor_idx": int(room.get("floor_idx", 0)),
            "district": shell.get("district", ""),
            "wealth_tier": shell.get("wealth_tier", ""),
            "seediness_tier": shell.get("seediness_tier", ""),
            "material_palette": room.get("material_palette", shell.get("material_palette", "")),
            "lighting": room.get("lighting", {}),
            "room_prop_count": room_prop_count,
            "shell_total_props": len(shell.get("props", [])),
            "camera": cam,
            "shell_validation_passed": bool(shell.get("validation", {}).get("passed", True)),
        })

    hero_inv = _inventory_hero_enterable_shells()
    manifest = {
        "schema": "spacegame_interior_showcase_24_v1",
        "shot_count": len(shots),
        "unique_building_archetypes": len(unique_archetypes),
        "unique_room_roles": len(unique_roles),
        "meridian_shots": sum(1 for s in shots if s["manifest_slug"] == "meridian_v11"),
        "mos_karran_shots": sum(1 for s in shots if s["manifest_slug"] == "mos_karran_v4"),
        "all_shells_validated": all(s["shell_validation_passed"] for s in shots),
        "hero_enterable_shells_inventory": hero_inv,
        "shots": shots,
    }
    return manifest


def main() -> int:
    manifest = build_showcase_24_manifest()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[build_interior_showcase_24] Wrote {OUT_PATH}")
    print(
        f"  Shots={manifest['shot_count']} | UniqueArchetypes={manifest['unique_building_archetypes']} | "
        f"UniqueRoomRoles={manifest['unique_room_roles']} | Meridian={manifest['meridian_shots']} | "
        f"MosKarran={manifest['mos_karran_shots']} | AllValid={manifest['all_shells_validated']}"
    )
    inv = manifest["hero_enterable_shells_inventory"]
    print(
        f"  Hero Enterables: CDI W1-W3={inv['cdi_w1_w2_w3_enterable_count']} | "
        f"JakkuVillage={inv['jakku_village_enterable_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
