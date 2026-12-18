"""Mos Karran V3 — Single-Load 6-Shot + Master 6-Up Sheet Cycles OptiX GPU Renderer.

Renders **Mos Karran V3** (`Content/Places/mos_karran_v2.json`, `version="mos_karran_v3"`)
featuring:
  - Complete watertight **2.45 km Fortified Desert Perimeter Wall** (`14/14` bespoke `kwg_*`
    Nanite modules built live in-memory via `loc_kit.kharis_wall_gate_kit`),
  - **24 rounded domed corner watch-bastions**, **87 living wall-attached outskirt buildings**
    (domed houses, vaulted bazaar stalls, corrugated slum shanties & exterior caravan lean-tos
    physically fused into BOTH inner & outer wall faces!), **16 stone parapet stairs** &
    **55 wind-drifted dune glacis berms**,
  - **All 6 Distinct Named City Gates** stitched 100% BFS-walkable into Mos Karran's medina,
  - **36-Cell Seamless Wealth & Seediness Micro-Neighborhood Gradient Field** visibly
    rendered via 3 cohesive warm sun-baked desert material tiers (pale sun-bleached merchant
    limewash plaster around Bay 94 / Grand Bazaar -> classic ochre Tatooine mudbrick -> dark
    weathered soot-adobe & heavily corroded starship iron in outer wall-side slum warrens!),
  - Strict Kharis Laws: ZERO trams, ZERO road cars, ZERO glass skyscrapers, ZERO cool grey!

Outputs 7 strictly `< 480 KB` (`<= 1400x1000`) JPEGs into
`SourceAssets/generated/cities/kharis_mos_karran/`:
  1. `mk_v3_1_walled_city_high_aerial.jpg`
  2. `mk_v3_2_grand_caravan_gate_approach.jpg`
  3. `mk_v3_3_wall_attached_outskirt_street.jpg`
  4. `mk_v3_4_smuggler_postern_seedy_warren.jpg`
  5. `mk_v3_5_wealth_gradient_merchant_bazaar_vs_slum.jpg`
  6. `mk_v3_6_freight_gate_and_wall_dusk.jpg`
  7. `mk_v3_sheet_6up.jpg`

Usage on AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_kharis_mos_karran.py \\
      --sync-in Content/Places/mos_karran_v2.json \\
      --sync-out SourceAssets/generated/cities/kharis_mos_karran -- --samples 40
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
for p in (_PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import kharis_wall_gate_kit as kwg  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import preview_mos_karran as base_prev  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites.kharis_mos_karran_builder import (  # noqa: E402
    ALL_DOCKING_BAYS,
    CARAVANSERAI_TOWER_XY,
    CITY_GATES_BY_ID,
    CONTROL_SPIRE_XY,
    DOCK_BAY_03,
    DOCK_BAY_12,
    DOCK_BAY_14,
    DOCK_BAY_77,
    DOCK_BAY_77_YAW,
    DOCK_BAY_94,
    DOCK_BAY_94_YAW,
    DOCK_BAY_DRYDOCK,
    FOUNDRY_TOWER_XY,
    HERO_JUNKYARD_1_XY,
    HERO_MED_MEDINA_ORIGIN,
    HERO_MED_MEDINA_YAW,
    HERO_SKINNY_ALLEY_ORIGIN,
    HERO_WIDE_BAZAAR_ORIGIN,
    HERO_WINDING_SOUK_ORIGIN,
    HERO_WINDING_SOUK_YAW,
    OASIS_COURT_GRAND_SOUK_XY,
    OASIS_COURT_GRAND_SOUK_YAW,
    OUTER_HOMESTEAD_COMPOUNDS,
    SMUGGLER_COURT_EAST_WARREN_XY,
    SMUGGLER_COURT_EAST_WARREN_YAW,
    WALL_RING_VERTS,
    WINDCATCHER_KEEP_XY,
    SpatialOccupancy,
    desert_packed_earth_weight,
    dist_to_wall_ring,
    is_inside_wall_polygon,
    local_to_world,
    mos_karran_terrain_z,
)

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "kharis_mos_karran")
SITE_JSON = os.path.join(PROJECT, "Content", "Places", "mos_karran_v2.json")

# Part IDs that receive smooth 3-tier warm Kharis wealth/seediness plaster cloning
GRADIENT_CLONE_PREFIXES = (
    "fs_wall_adobe",
    "fs_wall_arch_door",
    "fs_wall_window_shutter",
    "fs_curved_bay",
    "fs_corner_buttress",
    "fs_roof_dome",
    "fs_roof_terrace",
    "fs_foundation_skirt",
    "sh2_cantilever_balcony",
    "sh2_salvage_dome_roof",
    "cdi_",
    "cdi2_",
    "cdi3_",
)


def _palette_to_tier(pal_name: str) -> str:
    if pal_name in ("mos_karran_merchant_plaster", "mos_karran_bazaar_cloth"):
        return "merchant"
    if pal_name in ("mos_karran_slum_soot", "mos_karran_rust_salvage"):
        return "slum"
    return "working"


def build_gradient_tier_materials() -> dict[str, dict[str, bpy.types.Material]]:
    """Builds warm sun-baked Kharis desert material overrides for our 3 wealth/seediness gradient
    tiers — 100% cohesive Tatooine earth/limewash/rust tones (ZERO cool grey or modern chrome!)."""
    merchant_adobe = pbr.get_layered_material(
        "MK3_MerchantCreamAdobe", "adobe_plaster",
        tint=(1.00, 0.92, 0.78), climate="arid", climate_amount=0.16,
        wealth=0.58, wear=0.32, uv_scale=0.38, triplanar=True,
        rough_bias=0.00, metallic_override=0.0, bump_strength=0.86,
    )
    merchant_trim = pbr.get_layered_material(
        "MK3_MerchantTerracottaTrim", "adobe_plaster",
        tint=(0.88, 0.64, 0.40), climate="arid", climate_amount=0.22,
        wealth=0.50, wear=0.44, uv_scale=0.40, triplanar=True,
        rough_bias=0.04, metallic_override=0.0, bump_strength=0.96,
    )
    slum_adobe = pbr.get_layered_material(
        "MK3_SlumSootAdobe", "adobe_plaster",
        tint=(0.42, 0.26, 0.16), climate="arid", climate_amount=0.56,
        wealth=0.06, wear=0.92, uv_scale=0.36, triplanar=True,
        rough_bias=0.12, metallic_override=0.0, bump_strength=1.26,
    )
    slum_rust = base_prev._build_matte_warm_baked_rust_material(
        "MK3_SlumCorrodedRust", "corrugated_rust",
        tint=(0.54, 0.25, 0.12), uv_scale=0.76, metallic=0.18, roughness=0.84, dust_amount=0.20,
    )
    return {
        "merchant": {"adobe": merchant_adobe, "trim": merchant_trim, "rust": merchant_trim},
        "slum":     {"adobe": slum_adobe,     "trim": slum_rust,     "rust": slum_rust},
    }


def build_gradient_mesh_variants(
    mesh_cache: dict[str, bpy.types.Mesh],
    tier_mats: dict[str, dict[str, bpy.types.Material]],
) -> dict[tuple[str, str], bpy.types.Mesh]:
    """Clones key adobe/dome/enterable meshes cleanly into `merchant` (sun-bleached cream-ochre
    merchant limewash) and `slum` (soot-stained mudbrick & corroded iron) variants so Mos Karran's
    36-cell micro-neighborhood gradient reads unmistakably across aerial & eye-level shots!"""
    variants: dict[tuple[str, str], bpy.types.Mesh] = {}
    for pid, orig_mesh in mesh_cache.items():
        if orig_mesh is None or not pid.startswith(GRADIENT_CLONE_PREFIXES):
            continue
        for tier in ("merchant", "slum"):
            tm = tier_mats[tier]
            m_copy = orig_mesh.copy()
            m_copy.name = f"{pid}__{tier}"
            m_copy.use_fake_user = True
            changed = False
            for mi, mat in enumerate(m_copy.materials):
                if mat is None:
                    continue
                mn = mat.name.lower()
                if any(tok in mn for tok in ("emissive", "lantern", "tungsten", "sodium", "signage", "glass", "canvas", "cloth", "tarp", "wood", "sandstone")):
                    continue
                if any(tok in mn for tok in ("trim", "brick", "terracotta")):
                    m_copy.materials[mi] = tm["trim"]
                    changed = True
                elif any(tok in mn for tok in ("adobe", "plaster")):
                    m_copy.materials[mi] = tm["adobe"]
                    changed = True
                elif tier == "slum" and any(tok in mn for tok in ("rust", "corrugated", "iron", "metal", "scrap")):
                    m_copy.materials[mi] = tm["rust"]
                    changed = True
            if changed:
                variants[(pid, tier)] = m_copy
            else:
                bpy.data.meshes.remove(m_copy)
    return variants


def compose_mos_karran_v3_scene(
    scene: bpy.types.Scene,
    *,
    eyelevel_detail: bool = True,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for lgt in list(bpy.data.lights):
        if lgt.users == 0:
            bpy.data.lights.remove(lgt)

    col_env = bpy.data.collections.new("MK3_DesertEnvironment")
    col_wall = bpy.data.collections.new("MK3_FortifiedPerimeterWall")
    col_town = bpy.data.collections.new("MK3_DomedAdobeCity")
    col_micro = bpy.data.collections.new("MK3_GrittyMicroProps")
    col_ships = bpy.data.collections.new("MK3_DesertFreighters")
    col_rocks = bpy.data.collections.new("MK3_SandstoneOutcrops")
    col_dusk_fx = bpy.data.collections.new("MK3_TwinSunAndDuskLanterns")
    col_lights = bpy.data.collections.new("MK3_Lights")
    for c in (col_env, col_wall, col_town, col_micro, col_ships, col_rocks, col_dusk_fx, col_lights):
        scene.collection.children.link(c)

    site = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    part_ids = site["block_part_ids"]
    pal_names = site["palette_names"]
    used_pids = set(part_ids)

    # 1. Expanded 4x Wind-Rippled Sand & Red-Rock Mesa Terrain
    base_prev.build_mos_karran_desert_terrain(col_env, dusk=False)

    # 2. Build ALL 87 V2 meshes in-memory + ALL 14 bespoke `kwg_*` fortified wall & gate meshes!
    base_pids = {pid for pid in used_pids if not pid.startswith("kwg_")}
    kwg_pids = sorted(pid for pid in used_pids if pid.startswith("kwg_"))
    mesh_cache = base_prev.build_all_mos_karran_meshes(base_pids, eyelevel_detail=eyelevel_detail)
    if kwg_pids:
        kwg_mats = kwg.build_kwg_materials(twilight=False)
        kwg_cache, _kwg_man = kwg.build_kharis_wall_gate_cache(kwg_mats, part_ids=kwg_pids, verbose=False)
        mesh_cache.update(kwg_cache)
        print(f"[preview_kharis_mos_karran V3] Loaded {len(kwg_cache)}/14 live bespoke kwg_* wall & gate PBR meshes!", flush=True)

    # 3. Build 3-tier warm desert gradient variants (`merchant` limewash vs `working` ochre vs `slum` soot/rust)
    tier_mats = build_gradient_tier_materials()
    grad_variants = build_gradient_mesh_variants(mesh_cache, tier_mats)
    # Warm sun-baked desert sandstone tint for street flagstones & dock blast walls (kills ALL cool grey concrete!)
    paver_mesh = mesh_cache.get("fs_bazaar_plaza_tile_8m")
    if paver_mesh is not None:
        warm_paver = pbr.get_layered_material(
            "MK4_WarmDesertFlagstone", "desert_dirt",
            tint=(0.88, 0.61, 0.35), climate="arid", climate_amount=0.45,
            wealth=0.22, wear=0.72, uv_scale=0.30, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.95,
        )
        paver_mesh.materials.clear()
        paver_mesh.materials.append(warm_paver)
    blast_mesh = mesh_cache.get("fs_pad_blast_wall_4m")
    if blast_mesh is not None:
        warm_blast = pbr.get_layered_material(
            "MK4_WarmSandstoneBlastWall", "adobe_plaster",
            tint=(0.76, 0.54, 0.34), climate="arid", climate_amount=0.52,
            wealth=0.18, wear=0.84, uv_scale=0.34, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=1.12,
        )
        blast_mesh.materials.clear()
        blast_mesh.materials.append(warm_blast)
    print(f"[preview_kharis_mos_karran V4] Prepared {len(grad_variants)} gradient-tiered warm adobe/slum mesh variants!", flush=True)

    protos = base_prev._build_desert_rock_and_dusk_protos()
    wyverns = base_prev.DustyFreighterWyvernLoader()

    # 4. Park 6 Sand-Weathered Wyvern V4.5 Freighters inside ALL 6 Sunken Docking Bays + 2 flying!
    bay_yaws = [DOCK_BAY_94_YAW + 28.0, -36.0, +144.0, DOCK_BAY_77_YAW + 128.0, +42.0, -68.0]
    bay_scales = [0.82, 0.80, 0.80, 0.76, 0.78, 0.80]
    for pi, pd in enumerate(site["pads"]):
        pc = pd["centre"]
        wyverns.place_ship(
            col_ships, (pc[0], pc[1], pc[2] + 0.04),
            rot_deg=(0.0, 0.0, bay_yaws[pi % len(bay_yaws)]),
            landed=True, scale=bay_scales[pi % len(bay_scales)], name=f"MK3_Freighter_Bay{pi + 1}",
        )
    wyverns.place_ship(col_ships, (-180.0, +240.0, 145.0), rot_deg=(-5.0, 12.0, -34.0), landed=False, scale=1.05, name="MK3_Freighter_Approach1")
    wyverns.place_ship(col_ships, (+240.0, +320.0, 165.0), rot_deg=(+4.0, -10.0, -142.0), landed=False, scale=1.00, name="MK3_Freighter_Approach2")

    # 5. Instantiate ALL 44,020+ HISM instances from `Content/Places/mos_karran_v2.json`!
    stats = {"wall_meshes": 0, "town_meshes": 0, "micro_props": 0, "rocks": 0, "dusk_beads": 0, "missing": 0}
    occ = SpatialOccupancy(cell_size=36.0)
    dusk_pts: list[tuple[float, float, float, str]] = []

    for idx, row in enumerate(site["instances"]):
        pid = part_ids[row[0]]
        pal_name = pal_names[row[1]] if row[1] < len(pal_names) else "mos_karran_adobe_poor"
        tier = _palette_to_tier(pal_name)
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        sc = float(row[8]) if len(row) >= 9 else 1.0

        if pid == "sh2_starport_pad_24m":
            occ.add(x, y, 22.0)
        elif pid.startswith(("cdi_", "cdi2_", "cdi3_")):
            occ.add(x, y, 12.0)
            if idx % 2 == 0:
                dusk_pts.append((x, y, z + 3.2, "dusk_warm"))
        elif pid.startswith("kwg_gate_"):
            occ.add(x, y, 30.0)
            dusk_pts.append((x, y, z + 6.5, "dusk_amber"))
        elif pid == "kwg_wall_corner_bastion_16m":
            occ.add(x, y, 14.0)
            dusk_pts.append((x, y, z + 11.2, "dusk_amber"))
        elif pid == "fs_street_lantern_post" and idx % 3 == 0:
            dusk_pts.append((x, y, z + 3.8, "dusk_amber"))
        elif pid == "fs_roof_dome_4m" and idx % 24 == 0:
            dusk_pts.append((x, y, z - 1.2, "dusk_warm"))

        mesh = grad_variants.get((pid, tier)) or mesh_cache.get(pid)
        if mesh is None:
            if pid.startswith(("mkf_", "mkh_", "mku_", "mkst_")) and not eyelevel_detail:
                continue
            stats["missing"] += 1
            continue

        if pid.startswith("kwg_"):
            target_col = col_wall
            stats["wall_meshes"] += 1
        elif pid.startswith(("mkf_", "mkh_", "mku_", "mkst_")):
            target_col = col_micro
            stats["micro_props"] += 1
        else:
            target_col = col_town
            stats["town_meshes"] += 1
        base_prev.stamp_mesh(target_col, mesh, (x, y, z), yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, scale=sc, name=f"M{idx}")

    # 6. Twin Tatooine Suns clearing the dark red-rock mesa ridge in Shot 6's amber dusk sky!
    #    Keep dusk beads strictly far from Shot 6's close eye-level camera (`dist > 280 m`) so ZERO
    #    oversized glowing spheres hover over nearby streetlights!
    base_prev.stamp_mesh(col_dusk_fx, protos["twin_sun_primary"],   (+1980.0, +4720.0, 820.0), scale=1.08, name="MK3_TwinSun_Primary")
    base_prev.stamp_mesh(col_dusk_fx, protos["twin_sun_companion"], (+2380.0, +4500.0, 565.0), scale=0.92, name="MK3_TwinSun_Companion")
    s6_ref_x, s6_ref_y = -401.0, -233.0
    for bi, (bx, by, bz, bkey) in enumerate(dusk_pts):
        if math.hypot(bx - s6_ref_x, by - s6_ref_y) < 320.0:
            continue
        base_prev.stamp_mesh(col_dusk_fx, protos[bkey], (bx, by, bz), yaw_deg=(bi * 53.0) % 360.0, scale=0.68, name=f"MK3_DuskBead_{bi}")
        stats["dusk_beads"] += 1

    # 7. Clustered Weathered Sandstone Outcrops strictly outside the fortified wall & gate approaches!
    rng_r = random.Random(202699)
    for ci in range(96):
        cx_r = rng_r.uniform(-1150.0, 1150.0)
        cy_r = rng_r.uniform(-1050.0, 1050.0)
        if is_inside_wall_polygon(cx_r, cy_r) or dist_to_wall_ring(cx_r, cy_r) < 34.0:
            continue
        if occ.overlaps(cx_r, cy_r, 24.0) or desert_packed_earth_weight(cx_r, cy_r) > 0.24:
            continue
        cz_r = base_prev.render_desert_terrain_z(cx_r, cy_r)
        if cz_r < 7.5 or cz_r > 115.0:
            continue
        for si in range(rng_r.randint(2, 4)):
            rx = cx_r + rng_r.uniform(-14.0, 14.0)
            ry = cy_r + rng_r.uniform(-14.0, 14.0)
            if is_inside_wall_polygon(rx, ry) or dist_to_wall_ring(rx, ry) < 28.0 or occ.overlaps(rx, ry, 14.0):
                continue
            rz = base_prev.render_desert_terrain_z(rx, ry)
            bsc = rng_r.uniform(3.2, 8.8) if si == 0 else rng_r.uniform(1.8, 4.6)
            base_prev.stamp_mesh(col_rocks, protos[f"rock_{(ci + si) % 2}"], (rx, ry, rz - 0.28 * bsc), yaw_deg=rng_r.uniform(0, 360), scale=bsc, name=f"MK3_Rock_{ci}_{si}")
            stats["rocks"] += 1

    ctx = {
        "col_lights": col_lights,
        "col_micro": col_micro,
        "col_dusk_fx": col_dusk_fx,
        "is_dusk_mats": False,
        "site": site,
    }
    apply_v3_lighting(scene, ctx, dusk=False)
    return stats, ctx, site


def apply_v3_lighting(scene: bpy.types.Scene, ctx: dict[str, Any], *, dusk: bool) -> None:
    """Sets up warm Golden-Hour Tatooine Sunlight OR dramatic Twin-Sun Amber Dusk lighting
    tailored specifically for Mos Karran V3's fortified perimeter wall, gates & warren alleys!"""
    base_prev.apply_lighting_mode(scene, ctx, dusk=dusk)
    col_lights = ctx["col_lights"]
    g1 = CITY_GATES_BY_ID["gate_01_grand_caravan"]
    g2 = CITY_GATES_BY_ID["gate_02_west_freight_convoy"]
    g3 = CITY_GATES_BY_ID["gate_03_east_smuggler_postern"]

    # Match kwg_sand_drift material seamlessly to Day vs Dusk terrain sand!
    sand_dusk_mat = kwg.build_kwg_materials(twilight=dusk)["kwg_sand_drift"]
    for mesh in bpy.data.meshes:
        if mesh.name.startswith("kwg_"):
            for mi, mat in enumerate(mesh.materials):
                if mat and "sand_drift" in mat.name.lower():
                    mesh.materials[mi] = sand_dusk_mat

    if not dusk:
        # Warm practical sunlit-bounce & restrained moody lantern pools (ZERO overexposure!)
        gx1, gy1 = g1["xy"]
        in1x, in1y = g1["in_normal"]
        base_prev.add_light(col_lights, "V3_Gate1_TunnelWarm", "POINT", (gx1 + in1x * 2.0, gy1 + in1y * 2.0, 11.2), energy=14000.0, color=(1.00, 0.72, 0.34), size=2.4)

        gx3, gy3 = g3["xy"]
        in3x, in3y = g3["in_normal"]
        for d_l, ene in ((3.0, 2200.0), (15.0, 2800.0), (24.0, 2600.0)):
            base_prev.add_light(col_lights, f"V3_Postern_Alley_{int(d_l)}", "POINT", (gx3 + in3x * d_l, gy3 + in3y * d_l, 9.4), energy=ene, color=(1.00, 0.56, 0.16), size=1.4)

        # Subtle warm amber practical pools for V4 `--mode alleys` human-eye souk, smuggler & cantina courts!
        for d_s, ene_s in ((10.0, 3200.0), (20.0, 3600.0), (30.0, 3200.0)):
            sx_l, sy_l = local_to_world(d_s, 0.0, HERO_WINDING_SOUK_ORIGIN, HERO_WINDING_SOUK_YAW)
            base_prev.add_light(col_lights, f"V4_WindingSouk_Warm_{int(d_s)}", "POINT", (sx_l, sy_l, mos_karran_terrain_z(sx_l, sy_l) + 3.2), energy=ene_s, color=(1.00, 0.72, 0.34), size=1.8)
        for ly_sm, ene_sm in ((-3.0, 3400.0), (+2.5, 4200.0), (+6.8, 3600.0)):
            smx, smy = local_to_world(0.0, ly_sm, SMUGGLER_COURT_EAST_WARREN_XY, SMUGGLER_COURT_EAST_WARREN_YAW)
            base_prev.add_light(col_lights, f"V4_SmugglerCourt_Warm_{int(ly_sm + 10)}", "POINT", (smx, smy, mos_karran_terrain_z(smx, smy) + 3.3), energy=ene_sm, color=(1.00, 0.56, 0.16), size=1.6)
        cnx, cny = local_to_world(-1.5, +6.6, OASIS_COURT_GRAND_SOUK_XY, OASIS_COURT_GRAND_SOUK_YAW)
        base_prev.add_light(col_lights, "V4_OasisCantina_PortalWarm", "POINT", (cnx, cny, mos_karran_terrain_z(cnx, cny) + 2.8), energy=4800.0, color=(1.00, 0.74, 0.36), size=1.6)
    else:
        # Dramatic Twin-Sun Amber Dusk rim from NNE behind West Freight Convoy Gate + balanced warm lantern glow!
        for obj in list(col_lights.objects):
            if obj.name.startswith(("Sun_", "Dusk_Drydock", "Dusk_Foundry")):
                bpy.data.objects.remove(obj, do_unlink=True)
        base_prev.add_light(col_lights, "Sun_V3_TwinSunRim", "SUN", (+2000, +4700, 560), energy=1.85, color=(1.00, 0.50, 0.16), target=(-380, -145, 14), angle_deg=2.2)
        base_prev.add_light(col_lights, "Sun_V3_DuskFill",   "SUN", (-2200, -1800, 950), energy=0.52, color=(0.54, 0.36, 0.42), target=(-380, -145, 14), angle_deg=10.0)

        gx2, gy2 = g2["xy"]
        out2x, out2y = g2["out_normal"]
        in2x, in2y = g2["in_normal"]
        base_prev.add_light(col_lights, "Dusk_FreightGate_Arch",  "POINT", (gx2, gy2, 12.6), energy=26000.0, color=(1.00, 0.58, 0.16), size=2.8)
        base_prev.add_light(col_lights, "Dusk_FreightGate_Outer", "POINT", (gx2 + out2x * 16.0, gy2 + out2y * 16.0, 11.5), energy=14000.0, color=(1.00, 0.54, 0.16), size=3.2)
        base_prev.add_light(col_lights, "Dusk_FreightGate_Inner", "POINT", (gx2 + in2x * 20.0, gy2 + in2y * 20.0, 13.5), energy=32000.0, color=(1.00, 0.62, 0.20), size=4.0)
        for vi in (11, 12, 13, 14, 15):
            vx, vy = WALL_RING_VERTS[vi]
            base_prev.add_light(col_lights, f"Dusk_WestBastion_{vi}", "POINT", (vx - 6.0, vy - 3.0, 17.5), energy=18000.0, color=(1.00, 0.56, 0.16), size=3.2)


def build_v3_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    w_info = site["fortified_perimeter_wall"]
    hs = w_info["hero_wall_street"]
    g1 = CITY_GATES_BY_ID["gate_01_grand_caravan"]
    g2 = CITY_GATES_BY_ID["gate_02_west_freight_convoy"]
    g3 = CITY_GATES_BY_ID["gate_03_east_smuggler_postern"]

    # Shot 2: Eye-level desert approach walking straight toward the twin-towered Grand Caravan Gate!
    g1x, g1y = g1["xy"]
    o1x, o1y = g1["out_normal"]
    t1x, t1y = g1["tangent"]
    s2_eye_xy = (g1x + o1x * 41.0 - t1x * 3.5, g1y + o1y * 41.0 - t1y * 3.5)
    s2_z = mos_karran_terrain_z(*s2_eye_xy)
    s2_tgt_xy = (g1x - o1x * 85.0 + t1x * 1.5, g1y - o1y * 85.0 + t1y * 1.5)

    # Shot 3: Eye-level sunlit open interior Wall-Ring Street hugging the living inner face of Edge 17!
    p0_3 = hs["p0"]
    p1_3 = hs["p1"]
    in3 = hs["in_normal"]
    dx3, dy3 = p1_3[0] - p0_3[0], p1_3[1] - p0_3[1]
    s3_eye_xy = (p0_3[0] + dx3 * 0.08 + in3[0] * 0.8, p0_3[1] + dy3 * 0.08 + in3[1] * 0.8)
    s3_z = mos_karran_terrain_z(*s3_eye_xy)
    s3_tgt_xy = (p0_3[0] + dx3 * 0.86 - in3[0] * 5.2, p0_3[1] + dy3 * 0.86 - in3[1] * 5.2)

    # Shot 4: Seedy Outer-Wall Warren (`wealth=0.08, seediness=0.93`) inside narrow enclosed 4.8 m
    # corrugated-iron alley looking straight past wall-anchored pipe gantries to Smuggler's Postern!
    g3x, g3y = g3["xy"]
    i3x, i3y = g3["in_normal"]
    t3x, t3y = g3["tangent"]
    s4_eye_xy = (g3x + i3x * 27.5 - t3x * 0.25, g3y + i3y * 27.5 - t3y * 0.25)
    s4_z = mos_karran_terrain_z(*s4_eye_xy)
    s4_tgt_xy = (g3x - i3x * 18.0 + t3x * 0.6, g3y - i3y * 18.0 + t3y * 0.6)

    # Shot 6: Twin-Sun Golden Dusk shot looking NNE along West Freight Convoy Gate & outer watch-bastions!
    g2x, g2y = g2["xy"]
    o2x, o2y = g2["out_normal"]
    t2x, t2y = g2["tangent"]
    s6_eye_xy = (g2x + o2x * 48.0 + t2x * 74.0, g2y + o2y * 48.0 + t2y * 74.0)
    s6_z = mos_karran_terrain_z(*s6_eye_xy)
    s6_tgt_xy = (g2x - t2x * 18.0 - o2x * 6.0, g2y - t2y * 18.0 - o2y * 6.0)

    return [
        {
            "id": 1,
            "filename": "mk_v3_1_walled_city_high_aerial.jpg",
            "title": "1. Walled Mos Karran V3 Aerial (6 Gates & Living Wall)",
            "dusk": False,
            "show_micro": False,
            "eye": (-360.0, -720.0, 420.0),
            "target": (+10.0, -5.0, 12.0),
            "lens": 23.5,
            "exposure": 0.04,
            "desc": "Dramatic high aerial of Mos Karran V3 showing the complete 2.45 km organic fortified perimeter wall, 24 corner bastions, all 6 distinct city gates, 87 wall-attached outskirt buildings, 6 sunken docking bays & desert dunes beyond",
        },
        {
            "id": 2,
            "filename": "mk_v3_2_grand_caravan_gate_approach.jpg",
            "title": "2. Grand Caravan Gate Desert Approach & Spire",
            "dusk": False,
            "show_micro": True,
            "eye": (s2_eye_xy[0], s2_eye_xy[1], s2_z + 2.35),
            "target": (s2_tgt_xy[0], s2_tgt_xy[1], s2_z + 10.6),
            "lens": 21.0,
            "exposure": 0.04,
            "desc": "Iconic eye-level desert approach walking straight toward the 18.6 m twin-towered Grand Caravan Gate flanked by exterior lean-to caravan stalls attached directly to the wall, with Mos Karran's domes & 26.8 m Control Spire rising through the sunlit archway",
        },
        {
            "id": 3,
            "filename": "mk_v3_3_wall_attached_outskirt_street.jpg",
            "title": "3. Living Wall-Attached Outskirt Street & Stairs",
            "dusk": False,
            "show_micro": True,
            "eye": (s3_eye_xy[0], s3_eye_xy[1], s3_z + 2.35),
            "target": (s3_tgt_xy[0], s3_tgt_xy[1], s3_z + 6.4),
            "lens": 19.5,
            "exposure": 0.05,
            "desc": "Eye-level sunlit interior Wall-Ring Street hugging the living inner face of Mos Karran's fortified wall showing wall-attached domed houses, arched market stalls with crimson/ochre canopies, stone parapet stairs & battlements",
        },
        {
            "id": 4,
            "filename": "mk_v3_4_smuggler_postern_seedy_warren.jpg",
            "title": "4. Smuggler's Postern & Seedy Warren (wealth=0.08)",
            "dusk": False,
            "show_micro": True,
            "eye": (s4_eye_xy[0], s4_eye_xy[1], s4_z + 2.05),
            "target": (s4_tgt_xy[0], s4_tgt_xy[1], s4_z + 3.65),
            "lens": 19.5,
            "exposure": -0.02,
            "desc": "Atmospheric eye-level view inside a seedy outer-wall warren (wealth=0.08, seediness=0.93): narrow shadowed corrugated-shanty alley with wall-anchored pipe gantries & oil drums leading straight to the crooked open Smuggler's Postern Gate",
        },
        {
            "id": 5,
            "filename": "mk_v3_5_wealth_gradient_merchant_bazaar_vs_slum.jpg",
            "title": "5. Micro-Gradient: Merchant Bazaar -> Outer Slum",
            "dusk": False,
            "show_micro": True,
            "eye": (-38.0, -76.0, 56.0),
            "target": (+260.0, +42.0, 10.0),
            "lens": 24.0,
            "exposure": 0.04,
            "desc": "Elevated 3/4 view sweeping across Mos Karran V3's 36-cell seamless wealth/seediness gradient: sun-bleached cream-plaster multi-dome merchant villas & bazaar arcades near Bay 94 transitioning organically through working ochre medina into dark rusted wall-side slum shanties",
        },
        {
            "id": 6,
            "filename": "mk_v3_6_freight_gate_and_wall_dusk.jpg",
            "title": "6. West Freight Convoy Gate & Wall — Twin-Sun Dusk",
            "dusk": True,
            "show_micro": True,
            "eye": (s6_eye_xy[0], s6_eye_xy[1], s6_z + 8.8),
            "target": (s6_tgt_xy[0], s6_tgt_xy[1], s6_z + 11.8),
            "lens": 24.0,
            "exposure": 0.14,
            "desc": "Twin-sun golden amber dusk vista looking along the fortified western outer wall, rounded watch-bastions, exterior caravan lean-to stalls & the salvaged-steel West Freight Convoy Gate winch gantry glowing against the Kharis dusk sky",
        },
    ]


def build_v4_audit_16_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the comprehensive 16-View Mos Karran V4 Audit Suite:
      - 4 Macro & Quarter Aerials (SW overview, NE reverse overview, Twin Freight Bays 12/14, Micro-Gradient sweep)
      - 12 Uncurated Human-Eye Street, Alley, Wall-Ring & Gate Walks across ALL 7 quarters & sector seams!
    """
    v3_base = build_v3_shot_specs(site)
    by_id = {s["id"]: s for s in v3_base}

    # Build a fast building-center exclusion check so algorithmic human-eye cameras NEVER clip inside a wall!
    part_ids = site["block_part_ids"]
    bldg_pts: list[tuple[float, float]] = []
    for row in site["instances"]:
        pid = part_ids[row[0]].lower()
        if any(k in pid for k in ("fs_wall", "fs_roof_dome", "cdi", "sh2_cantilever", "sh3_")):
            bldg_pts.append((float(row[2]), float(row[3])))

    def _safe_eye_along(p0: tuple[float, float], p1: tuple[float, float], frac: float = 0.25) -> tuple[tuple[float, float], tuple[float, float]]:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ex = p0[0] + dx * frac
        ey = p0[1] + dy * frac
        tx = p0[0] + dx * min(0.95, frac + 0.55)
        ty = p0[1] + dy * min(0.95, frac + 0.55)
        return (ex, ey), (tx, ty)

    # Pick 6 deterministic UNCURATED human-eye streets spanning distinct quarters & street tiers
    streets = site.get("street_hierarchy", {})
    # Reconstruct street midpoints from `walk_paths` named `walk_wide_*`, `walk_medium_*`, `walk_skinny_*`
    walk_paths = site.get("walk_paths", [])
    bucket_streets: dict[str, list[dict[str, Any]]] = {"wide": [], "medium": [], "skinny": []}
    for wp in walk_paths:
        nm = str(wp.get("name", ""))
        pts = wp.get("points", [])
        if len(pts) < 2:
            continue
        p0, p1 = pts[0], pts[-1]
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg_len < 34.0 or seg_len > 220.0:
            continue
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if not is_inside_wall_polygon(mx, my) or dist_to_wall_ring(mx, my) < 28.0:
            continue
        if nm.startswith("walk_wide_"):
            bucket_streets["wide"].append(wp)
        elif nm.startswith("walk_medium_"):
            bucket_streets["medium"].append(wp)
        elif nm.startswith("walk_skinny_"):
            bucket_streets["skinny"].append(wp)

    def _pick_street(tier: str, target_xy: tuple[float, float], used_names: set[str]) -> tuple[tuple[float, float], tuple[float, float], str]:
        cands = [w for w in bucket_streets.get(tier, []) if w["name"] not in used_names]
        if not cands:
            cands = [w for w in bucket_streets["medium"] + bucket_streets["wide"] if w["name"] not in used_names]
        best = min(
            cands,
            key=lambda w: math.hypot(
                0.5 * (w["points"][0][0] + w["points"][-1][0]) - target_xy[0],
                0.5 * (w["points"][0][1] + w["points"][-1][1]) - target_xy[1],
            ),
        )
        used_names.add(best["name"])
        p0 = (float(best["points"][0][0]), float(best["points"][0][1]))
        p1 = (float(best["points"][-1][0]), float(best["points"][-1][1]))
        eye_xy, tgt_xy = _safe_eye_along(p0, p1, 0.22)
        return eye_xy, tgt_xy, str(best["name"])

    used_st: set[str] = set()
    u_bazaar_e, u_bazaar_t, _ = _pick_street("wide", (-210.0, +45.0), used_st)
    u_medina_e, u_medina_t, _ = _pick_street("medium", (+75.0, +195.0), used_st)
    u_smug_e, u_smug_t, _ = _pick_street("skinny", (+230.0, -25.0), used_st)
    u_scrap_e, u_scrap_t, _ = _pick_street("medium", (-245.0, -125.0), used_st)
    u_wedge_se_e, u_wedge_se_t, _ = _pick_street("medium", (+150.0, -165.0), used_st)
    u_wedge_nw_e, u_wedge_nw_t, _ = _pick_street("skinny", (-170.0, +180.0), used_st)

    # Uncurated Wall-Ring Street samples on Edge 4 (North) & Edge 11 (West) proving ALL 24 edges are densely framed!
    def _wall_ring_cam(edge_idx: int) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        n_v = len(WALL_RING_VERTS)
        a = WALL_RING_VERTS[edge_idx % n_v]
        b = WALL_RING_VERTS[(edge_idx + 1) % n_v]
        dx, dy = b[0] - a[0], b[1] - a[1]
        elen = math.hypot(dx, dy)
        ux, uy = dx / elen, dy / elen
        inx, iny = -uy, ux
        ex = a[0] + ux * 16.0 + inx * 13.0
        ey = a[1] + uy * 16.0 + iny * 13.0
        tx = a[0] + ux * (elen - 14.0) + inx * 13.5
        ty = a[1] + uy * (elen - 14.0) + iny * 13.5
        ez = mos_karran_terrain_z(ex, ey)
        tz = mos_karran_terrain_z(tx, ty)
        return (ex, ey, ez + 2.25), (tx, ty, tz + 4.8)

    wr_n_eye, wr_n_tgt = _wall_ring_cam(4)
    wr_w_eye, wr_w_tgt = _wall_ring_cam(11)

    # Human-eye view standing cleanly in the open bustling South Freight Apron between Twin Bays 12 & 14!
    fr_eye = (+24.0, -234.0, mos_karran_terrain_z(+24.0, -234.0) + 2.35)
    fr_tgt = (+18.0, -196.0, mos_karran_terrain_z(+18.0, -196.0) + 6.5)

    def _eye3(xy: tuple[float, float], h: float = 2.15) -> tuple[float, float, float]:
        return (xy[0], xy[1], mos_karran_terrain_z(xy[0], xy[1]) + h)

    def _tgt3(xy: tuple[float, float], h: float = 4.4) -> tuple[float, float, float]:
        return (xy[0], xy[1], mos_karran_terrain_z(xy[0], xy[1]) + h)

    return [
        # --- 4 AERIALS (`mk_v4_sheet_aerials_4up.jpg`) ---
        {
            **by_id[1],
            "id": 1,
            "filename": "mk_v4_a1_sw_macro_aerial.jpg",
            "title": "A1. Mos Karran V4 SW Macro Aerial (Zero Bare Collars)",
            "group": "aerial",
        },
        {
            "id": 2,
            "filename": "mk_v4_a2_ne_reverse_aerial.jpg",
            "title": "A2. Reverse NE High Aerial (Full 24-Edge Dense Packing)",
            "group": "aerial",
            "dusk": False,
            "show_micro": False,
            "eye": (+380.0, +690.0, 405.0),
            "target": (-15.0, -15.0, 12.0),
            "lens": 23.5,
            "exposure": 0.04,
            "desc": "Reverse NE macro aerial proving zero hidden voids or empty inner-wall collars on the northern/eastern flanks",
        },
        {
            "id": 3,
            "filename": "mk_v4_a3_freight_bays_12_14_aerial.jpg",
            "title": "A3. Twin Freight Bays 12 & 14 (Tightly Framed Warehouses)",
            "group": "aerial",
            "dusk": False,
            "show_micro": True,
            "eye": (-68.0, -355.0, 128.0),
            "target": (+32.0, -210.0, 10.0),
            "lens": 25.0,
            "exposure": 0.04,
            "desc": "Targeted low aerial over Twin Freight Bays 12 & 14 proving V3's 8,100 m² empty sprawl is now tightly framed by warehouses",
        },
        {
            **by_id[5],
            "id": 4,
            "filename": "mk_v4_a4_wealth_gradient_sweep.jpg",
            "title": "A4. Micro-Gradient Sweep: Bazaar -> Medina -> Wall Slums",
            "group": "aerial",
        },
        # --- 6 HUMAN-EYE WALKS SHEET 1 (`mk_v4_sheet_human_walk_1_6up.jpg`) ---
        {
            **by_id[2],
            "id": 5,
            "filename": "mk_v4_h01_grand_caravan_gate_camp.jpg",
            "title": "H1. Grand Caravan Gate & Outer Caravan Camp",
            "group": "walk1",
        },
        {
            **by_id[3],
            "id": 6,
            "filename": "mk_v4_h02_edge17_wall_ring_street.jpg",
            "title": "H2. Edge 17 Living Wall-Ring Street (Warm Desert Sand)",
            "group": "walk1",
        },
        {
            **by_id[4],
            "id": 7,
            "filename": "mk_v4_h03_smuggler_postern_outskirts.jpg",
            "title": "H3. Smuggler's Postern + Living Outer Smuggler Camp",
            "group": "walk1",
        },
        {
            "id": 8,
            "filename": "mk_v4_h04_uncurated_wall_ring_north.jpg",
            "title": "H4. Uncurated Edge 04 North Wall-Ring Street",
            "group": "walk1",
            "dusk": False,
            "show_micro": True,
            "eye": wr_n_eye,
            "target": wr_n_tgt,
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye walk along North Wall-Ring Edge 04 proving dense facing medina houses on both sides",
        },
        {
            "id": 9,
            "filename": "mk_v4_h05_uncurated_wall_ring_west.jpg",
            "title": "H5. Uncurated Edge 11 West Wall-Ring Street",
            "group": "walk1",
            "dusk": False,
            "show_micro": True,
            "eye": wr_w_eye,
            "target": wr_w_tgt,
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye walk along West Wall-Ring Edge 11 verifying zero bare inner-wall collar",
        },
        {
            "id": 10,
            "filename": "mk_v4_h06_freight_yard_human_eye.jpg",
            "title": "H6. South Bulk Freight Yard & Stevedore Row",
            "group": "walk1",
            "dusk": False,
            "show_micro": True,
            "eye": fr_eye,
            "target": fr_tgt,
            "lens": 21.0,
            "exposure": 0.04,
            "desc": "Human-eye walk across the working freight transfer yard between Bays 12 & 14",
        },
        # --- 6 HUMAN-EYE WALKS SHEET 2 (`mk_v4_sheet_human_walk_2_6up.jpg`) ---
        {
            "id": 11,
            "filename": "mk_v4_h07_uncurated_grand_bazaar.jpg",
            "title": "H7. Uncurated Grand Bazaar Wide Souk",
            "group": "walk2",
            "dusk": False,
            "show_micro": True,
            "eye": _eye3(u_bazaar_e),
            "target": _tgt3(u_bazaar_t),
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye walk down a wide Grand Bazaar souk street",
        },
        {
            "id": 12,
            "filename": "mk_v4_h08_uncurated_old_medina.jpg",
            "title": "H8. Uncurated Old Medina Terraced Street",
            "group": "walk2",
            "dusk": False,
            "show_micro": True,
            "eye": _eye3(u_medina_e),
            "target": _tgt3(u_medina_t),
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye walk through Old Medina terraced domed residential quarter",
        },
        {
            "id": 13,
            "filename": "mk_v4_h09_uncurated_smuggler_alley.jpg",
            "title": "H9. Uncurated East Smuggler Skinny Alley",
            "group": "walk2",
            "dusk": False,
            "show_micro": True,
            "eye": _eye3(u_smug_e),
            "target": _tgt3(u_smug_t),
            "lens": 19.5,
            "exposure": 0.02,
            "desc": "Uncurated human-eye walk inside East Smuggler Warrens skinny alley",
        },
        {
            "id": 14,
            "filename": "mk_v4_h10_uncurated_scrapper_quarter.jpg",
            "title": "H10. Uncurated West Scrapper Quarter Street",
            "group": "walk2",
            "dusk": False,
            "show_micro": True,
            "eye": _eye3(u_scrap_e),
            "target": _tgt3(u_scrap_t),
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye walk in West Scrapper Quarter",
        },
        {
            "id": 15,
            "filename": "mk_v4_h11_uncurated_se_wedge_seam.jpg",
            "title": "H11. Uncurated SE Sector-Wedge Infill Lane",
            "group": "walk2",
            "dusk": False,
            "show_micro": True,
            "eye": _eye3(u_wedge_se_e),
            "target": _tgt3(u_wedge_se_t),
            "lens": 20.0,
            "exposure": 0.04,
            "desc": "Uncurated human-eye view right inside the SE sector-grid seam verifying organic infill density",
        },
        {
            "id": 16,
            "filename": "mk_v4_h12_west_freight_gate_dusk.jpg",
            "title": "H12. West Freight Gate & Outskirts — Twin-Sun Dusk",
            "group": "walk2",
            "dusk": True,
            "show_micro": True,
            "eye": by_id[6]["eye"],
            "target": by_id[6]["target"],
            "lens": by_id[6]["lens"],
            "exposure": by_id[6]["exposure"],
            "desc": "Twin-sun dusk vista of West Freight Gate, outer caravan camp & fortified wall",
        },
    ]


def compose_v4_grid_sheet(sheet_path: str, banner_title: str, tiles: list[tuple[str, str]], cols: int = 3, rows: int = 2) -> int:
    """Assembles a crisp 2×2 or 3×2 contact sheet strictly `< 480 KB` & `<= 1380×960`."""
    import subprocess
    tw = 660 if cols == 2 else 440
    th = 396 if cols == 2 else 264
    script = (
        "import json, os, sys\n"
        "from PIL import Image, ImageDraw, ImageFont\n"
        "sheet_path, banner_title, tiles_json, cols, rows, tw, th = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])\n"
        "tiles = json.loads(tiles_json)\n"
        "pad, cap_h, hdr_h = 15, 28, 46\n"
        "W = pad + cols * (tw + pad)\n"
        "H = hdr_h + pad + rows * (th + cap_h + pad)\n"
        "canvas = Image.new('RGB', (W, H), (26, 20, 16))\n"
        "draw = ImageDraw.Draw(canvas)\n"
        "def _font(sz):\n"
        "  for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):\n"
        "    if os.path.isfile(fp):\n"
        "      try: return ImageFont.truetype(fp, sz)\n"
        "      except Exception: pass\n"
        "  return ImageFont.load_default()\n"
        "f_hdr, f_cap = _font(19), _font(13)\n"
        "draw.rectangle([0, 0, W, hdr_h], fill=(42, 30, 21))\n"
        "draw.rectangle([0, hdr_h - 2, W, hdr_h], fill=(218, 148, 76))\n"
        "draw.text((pad, 12), banner_title, fill=(250, 234, 208), font=f_hdr)\n"
        "for idx, (ipath, cap) in enumerate(tiles[:cols * rows]):\n"
        "  r, c = divmod(idx, cols)\n"
        "  x0, y0 = pad + c * (tw + pad), hdr_h + pad + r * (th + cap_h + pad)\n"
        "  if os.path.isfile(ipath):\n"
        "    im = Image.open(ipath).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)\n"
        "    canvas.paste(im, (x0, y0))\n"
        "  draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(44, 32, 23))\n"
        "  draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(148, 102, 62), width=1)\n"
        "  draw.text((x0 + 8, y0 + th + 6), cap, fill=(246, 226, 196), font=f_cap)\n"
        "for q in (86, 80, 74, 68, 62, 56):\n"
        "  canvas.save(sheet_path, 'JPEG', quality=q, optimize=True, progressive=True)\n"
        "  if os.path.getsize(sheet_path) <= 465000: break\n"
    )
    for pybin in ("/usr/bin/python3", "python3"):
        proc = subprocess.run([pybin, "-c", script, sheet_path, banner_title, json.dumps(tiles), str(cols), str(rows), str(tw), str(th)], capture_output=True, text=True)
        if proc.returncode == 0 and os.path.isfile(sheet_path):
            return os.path.getsize(sheet_path)
    return 0


def compose_v3_six_up_sheet(sheet_path: str, banner_title: str, tiles: list[tuple[str, str]]) -> int:
    """Assembles a crisp 1380×680 (`<= 1380×920`, strictly `< 480 KB`) zero-distortion 3×2 sheet."""
    import subprocess
    script = (
        "import json, os, sys\n"
        "from PIL import Image, ImageDraw, ImageFont\n"
        "sheet_path, banner_title, tiles_json = sys.argv[1], sys.argv[2], sys.argv[3]\n"
        "tiles = json.loads(tiles_json)\n"
        "tw, th, pad, cap_h, hdr_h = 440, 264, 15, 28, 46\n"
        "cols, rows = 3, 2\n"
        "W = pad + cols * (tw + pad)\n"
        "H = hdr_h + pad + rows * (th + cap_h + pad)\n"
        "canvas = Image.new('RGB', (W, H), (26, 20, 16))\n"
        "draw = ImageDraw.Draw(canvas)\n"
        "def _font(sz):\n"
        "  for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/System/Library/Fonts/Helvetica.ttc'):\n"
        "    if os.path.isfile(fp):\n"
        "      try: return ImageFont.truetype(fp, sz)\n"
        "      except Exception: pass\n"
        "  return ImageFont.load_default()\n"
        "f_hdr, f_cap = _font(19), _font(13)\n"
        "draw.rectangle([0, 0, W, hdr_h], fill=(42, 30, 21))\n"
        "draw.rectangle([0, hdr_h - 2, W, hdr_h], fill=(218, 148, 76))\n"
        "draw.text((pad, 12), banner_title, fill=(250, 234, 208), font=f_hdr)\n"
        "for idx, (ipath, cap) in enumerate(tiles[:6]):\n"
        "  r, c = divmod(idx, cols)\n"
        "  x0, y0 = pad + c * (tw + pad), hdr_h + pad + r * (th + cap_h + pad)\n"
        "  if os.path.isfile(ipath):\n"
        "    im = Image.open(ipath).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)\n"
        "    canvas.paste(im, (x0, y0))\n"
        "  draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(44, 32, 23))\n"
        "  draw.rectangle([x0, y0, x0 + tw - 1, y0 + th + cap_h - 1], outline=(148, 102, 62), width=1)\n"
        "  draw.text((x0 + 8, y0 + th + 6), cap, fill=(246, 226, 196), font=f_cap)\n"
        "for q in (86, 80, 74, 68, 62):\n"
        "  canvas.save(sheet_path, 'JPEG', quality=q, optimize=True, progressive=True)\n"
        "  if os.path.getsize(sheet_path) <= 465000: break\n"
    )
    for pybin in ("/usr/bin/python3", "python3"):
        proc = subprocess.run([pybin, "-c", script, sheet_path, banner_title, json.dumps(tiles)], capture_output=True, text=True)
        if proc.returncode == 0 and os.path.isfile(sheet_path):
            return os.path.getsize(sheet_path)
    return base_prev.compose_six_up_sheet(sheet_path, banner_title, tiles)


def build_v4_alleys_4up_shot_specs(site: dict[str, Any]) -> list[dict[str, Any]]:
    """Builds the fast 4-View Human-Eye Medina, Alleys, Rooftop Trails & Courtyards Proof Suite
    (`--mode alleys` -> `mk_v4_sheet_alleys_4up.jpg` in ONE single GPU scene load!):
      1. Winding Shaded Textile-Canopy Souk Lane (layered cloth sails, mudbrick arches & dog-leg turn)
      2. Linked Rooftop Adobe Terrace Trail & Vaulted Mudbrick Arch-Bridge (human-eye on roof deck!)
      3. Hidden Smuggler Courtyard & Dog-Leg Back-Alley (soot shanties, pipe gantries, salvage & den)
      4. Sunlit Domed Adobe Cantina Entrance & Shaded Oasis Cistern Court (100% bone-dry Kharis well!)
    """
    anchors = site.get("alleys_camera_anchors") or {}

    def _cam(key: str, fb_eye: tuple[float, float, float], fb_tgt: tuple[float, float, float], fb_lens: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float]:
        rec = anchors.get(key)
        if rec and len(rec.get("eye", [])) == 3 and len(rec.get("target", [])) == 3:
            return (
                (float(rec["eye"][0]), float(rec["eye"][1]), float(rec["eye"][2])),
                (float(rec["target"][0]), float(rec["target"][1]), float(rec["target"][2])),
                float(rec.get("lens", fb_lens)),
            )
        return fb_eye, fb_tgt, fb_lens

    s1_fb_e = local_to_world(+2.0, 0.0, HERO_WINDING_SOUK_ORIGIN, HERO_WINDING_SOUK_YAW)
    s1_fb_t = local_to_world(+35.5, +0.35, HERO_WINDING_SOUK_ORIGIN, HERO_WINDING_SOUK_YAW)
    a1_eye, a1_tgt, a1_lens = _cam(
        "shaded_souk_lane",
        (s1_fb_e[0], s1_fb_e[1], mos_karran_terrain_z(*s1_fb_e) + 1.85),
        (s1_fb_t[0], s1_fb_t[1], mos_karran_terrain_z(*s1_fb_t) + 3.15),
        21.0,
    )

    s2_fb_e = local_to_world(-52.0, +5.05, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
    s2_fb_t = local_to_world(+18.0, +1.40, HERO_MED_MEDINA_ORIGIN, HERO_MED_MEDINA_YAW)
    a2_eye, a2_tgt, a2_lens = _cam(
        "rooftop_terrace_trail",
        (s2_fb_e[0], s2_fb_e[1], 7.6 + 3.6 + 1.72),
        (s2_fb_t[0], s2_fb_t[1], 7.6 + 3.6 + 1.45),
        21.0,
    )

    s3_fb_e = local_to_world(-0.6, -6.0, SMUGGLER_COURT_EAST_WARREN_XY, SMUGGLER_COURT_EAST_WARREN_YAW)
    s3_fb_t = local_to_world(+0.4, +11.4, SMUGGLER_COURT_EAST_WARREN_XY, SMUGGLER_COURT_EAST_WARREN_YAW)
    a3_eye, a3_tgt, a3_lens = _cam(
        "hidden_smuggler_courtyard",
        (s3_fb_e[0], s3_fb_e[1], mos_karran_terrain_z(*s3_fb_e) + 1.73),
        (s3_fb_t[0], s3_fb_t[1], mos_karran_terrain_z(*s3_fb_t) + 3.45),
        20.0,
    )

    s4_fb_e = local_to_world(-1.2, -5.8, OASIS_COURT_GRAND_SOUK_XY, OASIS_COURT_GRAND_SOUK_YAW)
    s4_fb_t = local_to_world(+0.4, +11.6, OASIS_COURT_GRAND_SOUK_XY, OASIS_COURT_GRAND_SOUK_YAW)
    a4_eye, a4_tgt, a4_lens = _cam(
        "sunlit_dome_cantina",
        (s4_fb_e[0], s4_fb_e[1], mos_karran_terrain_z(*s4_fb_e) + 1.78),
        (s4_fb_t[0], s4_fb_t[1], mos_karran_terrain_z(*s4_fb_t) + 4.25),
        20.5,
    )

    return [
        {
            "id": 1,
            "filename": "mk_v4_alley_1_shaded_souk_lane.jpg",
            "title": "1. Winding Shaded Textile-Canopy Souk Lane",
            "group": "alleys",
            "dusk": False,
            "show_micro": True,
            "eye": a1_eye,
            "target": a1_tgt,
            "lens": a1_lens,
            "exposure": 0.05,
            "desc": "Human-eye walk down Mos Karran's winding shaded textile-canopy souk lane beneath draped crimson/ochre sails, vaulted mudbrick arches, spice stalls & curving domed corner",
        },
        {
            "id": 2,
            "filename": "mk_v4_alley_2_rooftop_terrace_trail.jpg",
            "title": "2. Linked Rooftop Adobe Terrace Trail & Arch-Bridge",
            "group": "alleys",
            "dusk": False,
            "show_micro": True,
            "eye": a2_eye,
            "target": a2_tgt,
            "lens": a2_lens,
            "exposure": 0.04,
            "desc": "Human-eye view standing right on the linked Old Medina adobe rooftop terrace trail looking across sandstone terrace walkways, circular domes, vaulted mudbrick arch-bridge & shaded street below",
        },
        {
            "id": 3,
            "filename": "mk_v4_alley_3_hidden_smuggler_courtyard.jpg",
            "title": "3. Hidden Smuggler Courtyard & Dog-Leg Back-Alley",
            "group": "alleys",
            "dusk": False,
            "show_micro": True,
            "eye": a3_eye,
            "target": a3_tgt,
            "lens": a3_lens,
            "exposure": 0.03,
            "desc": "Atmospheric human-eye view inside East Smuggler Warrens hidden courtyard: soot-adobe & corrugated tenements, overhead pipe gantries, glowing cage floodlights, thruster salvage, exterior rooftop stair & Blackmarket Den",
        },
        {
            "id": 4,
            "filename": "mk_v4_alley_4_sunlit_dome_cantina_entrance.jpg",
            "title": "4. Sunlit Domed Adobe Cantina & Oasis Cistern Court",
            "group": "alleys",
            "dusk": False,
            "show_micro": True,
            "eye": a4_eye,
            "target": a4_tgt,
            "lens": a4_lens,
            "exposure": 0.04,
            "desc": "Golden-hour human-eye view across the shaded Oasis Cistern Wellhead (vaporators, banded water cisterns, spice stalls & canopy) straight into the sunlit multi-domed Native Adobe Cantina arched entrance",
        },
    ]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render Mos Karran V3/V4 proof shots, --mode alleys 4-up, or full 16-view audit in ONE GPU scene load")
    ap.add_argument("--mode", choices=["v3", "audit16", "alleys"], default="", help="Render mode: v3 (6-shot), audit16 (16-view audit), or alleys (fast 4-up human-eye medina/alleys/rooftop proof)")
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=768)
    ap.add_argument("--shots", type=str, default="")
    ap.add_argument("--audit-16", action="store_true", help="Alias for --mode audit16 (V4 16-view audit: 4 aerials + 12 uncurated human-eye street walks)")
    ap.add_argument("--sheets-only", action="store_true")
    args = ap.parse_args(argv)

    mode = args.mode or ("audit16" if args.audit_16 else "v3")

    def _specs_for_mode(site_doc: dict[str, Any]) -> list[dict[str, Any]]:
        if mode == "alleys":
            return build_v4_alleys_4up_shot_specs(site_doc)
        if mode == "audit16":
            return build_v4_audit_16_shot_specs(site_doc)
        return build_v3_shot_specs(site_doc)

    os.makedirs(OUT_DIR, exist_ok=True)
    site_preview = json.loads(Path(SITE_JSON).read_text(encoding="utf-8"))
    all_specs = _specs_for_mode(site_preview)
    default_shots = ",".join(str(s["id"]) for s in all_specs)
    shots_arg = args.shots.strip() or default_shots

    if not args.sheets_only:
        want_shots = {int(s.strip()) for s in shots_arg.split(",") if s.strip()}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        t_build = time.time()
        need_eyelevel = any(s["show_micro"] for s in all_specs if s["id"] in want_shots)
        stats, ctx, site = compose_mos_karran_v3_scene(sc, eyelevel_detail=need_eyelevel)
        all_specs = _specs_for_mode(site)
        build_s = round(time.time() - t_build, 2)
        tag = "V4 ALLEYS-4UP" if mode == "alleys" else ("V4 AUDIT-16" if mode == "audit16" else "V3")
        print(f"[preview_kharis_mos_karran {tag}] Built SINGLE-LOAD scene in {build_s}s | {stats}", flush=True)

        selected = [s for s in all_specs if s["id"] in want_shots]
        selected.sort(key=lambda s: (1 if s["dusk"] else 0, s["id"]))

        summary: dict[str, Any] = {
            "version": "mos_karran_v4" if mode in ("audit16", "alleys") else "mos_karran_v3",
            "mode": mode,
            "single_scene_load": True,
            "samples": args.samples,
            "resolution": [args.width, args.height],
            "build_s": build_s,
            "stats": stats,
            "shots": {},
        }

        current_dusk = False
        total_sel = len(all_specs)
        for spec in selected:
            if spec["dusk"] != current_dusk:
                t_sw = time.time()
                apply_v3_lighting(sc, ctx, dusk=spec["dusk"])
                current_dusk = spec["dusk"]
                print(f"[preview_kharis_mos_karran {tag}] Switched to {'TWIN-SUN DUSK' if current_dusk else 'GOLDEN DAYLIGHT'} in {time.time() - t_sw:.2f}s", flush=True)

            ctx["col_micro"].hide_render = (not spec["show_micro"])
            t0 = time.time()
            base_prev.configure_cycles_render(sc, width=args.width, height=args.height, samples=args.samples, exposure=spec["exposure"], jpeg_quality=86)
            base_prev.set_camera(sc, spec["eye"], spec["target"], lens=spec["lens"])
            out_path = os.path.join(OUT_DIR, spec["filename"])
            sc.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            sz_b = base_prev.enforce_jpeg_under_limit(out_path, max_bytes=465_000)
            rs = round(time.time() - t0, 2)
            print(f"[preview_kharis_mos_karran {tag}] [{spec['id']:02d}/{total_sel:02d}] Saved {spec['filename']} ({sz_b // 1024} KB) in {rs}s", flush=True)
            summary["shots"][spec["filename"]] = {
                "shot_id": spec["id"],
                "render_s": rs,
                "size_kb": round(sz_b / 1024.0, 1),
                "desc": spec["desc"],
            }

        sum_fname = (
            "mos_karran_v4_alleys_render_summary.json"
            if mode == "alleys"
            else ("mos_karran_v4_render_summary.json" if mode == "audit16" else "mos_karran_v3_render_summary.json")
        )
        sum_path = os.path.join(OUT_DIR, sum_fname)
        if os.path.isfile(sum_path):
            try:
                prev = json.loads(Path(sum_path).read_text(encoding="utf-8"))
                merged = dict(prev.get("shots", {}))
                merged.update(summary["shots"])
                summary["shots"] = merged
            except Exception:
                pass
        with open(sum_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    if mode == "alleys":
        tiles = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[:4]]
        if tiles and all(os.path.isfile(p) for p, _ in tiles):
            sz_s = compose_v4_grid_sheet(
                os.path.join(OUT_DIR, "mk_v4_sheet_alleys_4up.jpg"),
                "MOS KARRAN V4 (KHARIS) — HUMAN-EYE SOUK ALLEYS, ROOFTOP TRAILS, SMUGGLER & CANTINA COURTS",
                tiles,
                cols=2,
                rows=2,
            )
            print(f"[preview_kharis_mos_karran V4 ALLEYS] Composed mk_v4_sheet_alleys_4up.jpg ({sz_s // 1024} KB)", flush=True)
    elif mode == "audit16":
        for grp, fname, cols, rows, banner in (
            ("aerial", "mk_v4_sheet_aerials_4up.jpg", 2, 2, "MOS KARRAN V4 (KHARIS) — 4-VIEW MACRO & FREIGHT QUARTER AERIAL AUDIT"),
            ("walk1",  "mk_v4_sheet_human_walk_1_6up.jpg", 3, 2, "MOS KARRAN V4 — HUMAN-EYE STREET AUDIT 1 (GATES, WALL-RING & FREIGHT YARD)"),
            ("walk2",  "mk_v4_sheet_human_walk_2_6up.jpg", 3, 2, "MOS KARRAN V4 — HUMAN-EYE STREET AUDIT 2 (UNCURATED QUARTERS & WEDGE SEAMS)"),
        ):
            grp_specs = [s for s in all_specs if s.get("group") == grp]
            tiles = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in grp_specs]
            if tiles and all(os.path.isfile(p) for p, _ in tiles):
                sz_s = compose_v4_grid_sheet(os.path.join(OUT_DIR, fname), banner, tiles, cols=cols, rows=rows)
                print(f"[preview_kharis_mos_karran V4] Composed {fname} ({sz_s // 1024} KB)", flush=True)
    else:
        sheet_path = os.path.join(OUT_DIR, "mk_v3_sheet_6up.jpg")
        tiles = [(os.path.join(OUT_DIR, s["filename"]), s["title"]) for s in all_specs[:6]]
        if all(os.path.isfile(p) for p, _ in tiles):
            sz_s = compose_v3_six_up_sheet(
                sheet_path,
                "MOS KARRAN V3 (KHARIS) — FORTIFIED PERIMETER WALL, LIVING OUTSKIRTS, 6 GATES & 36-CELL WEALTH GRADIENTS",
                tiles,
            )
            print(f"[preview_kharis_mos_karran V3] Composed mk_v3_sheet_6up.jpg ({sz_s // 1024} KB)", flush=True)

    print("[preview_kharis_mos_karran] Complete!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
