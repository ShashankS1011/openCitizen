#!/usr/bin/env python3
"""Cycles OptiX 4-Shot Visual Proof Renderer for Wave 2 `city_diversity_interiors_kit_w2`
(`preview_city_diversity_interiors_w2.py`).

Renders all 4 showcase-grade 1600×900 full scanned-PBR Cycles OptiX renders on the live
AWS NVIDIA L4 GPU into `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2/`:

  1. `cdi2_1_six_new_silhouettes_boulevard.jpg`
     Wide crisp daylight urban showcase lining up all 6 brand-new Wave 2 building silhouettes
     along a non-car futuristic stone pedestrian promenade (proving zero overlap with Wave 1!).
  2. `cdi2_2_covered_bazaar_and_armory_interior.jpg`
     Human eye-level (Z = +1.75 m) standing INSIDE the bustling 2-level Covered Indoor Market
     Bazaar looking across glowing merchant stalls, central fountain, wrap-around upper balcony,
     skylight shafts, and straight through the open portal toward the Bounty Armory Guild!
  3. `cdi2_3_ship_garage_and_underground_tram_descent.jpg`
     Dramatic eye-level showcase inside the Underground Tram/Maglev Station looking down the
     illuminated escalators & grand stair from street level (Z = 0) right onto the -6.0 m
     subterranean boarding platform with glass screen doors, departure displays & maglev tram,
     with the illuminated open Ship-Parts Garage bay visible through the clear pavilion glass!
  4. `cdi2_4_wave2_floorplan_cutaway_courtyard.jpg`
     Crisp roof-off orthographic isometric architectural cutaway exposing ALL 6 Wave 2 walkable
     multi-floor interiors (Customs Lounge, Bounty Armory Guild, 2F Market Bazaar, Ship-Parts
     Garage, Luxury Hotel Lobby, and Underground Tram Descent Station) snapped around a clean
     pedestrian plaza with glowing cyan walk-net paths entering EVERY portal!

ALWAYS run on live AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_diversity_interiors_w2.py \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2 -- --samples 96
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import city_diversity_interiors_kit_w2 as cdi2  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import preview_city_diversity_interiors as pcdi  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402

OUT_DIR = cdi2.CDI2_OUT_DIR

clear_scene_objects = pcdi.clear_scene_objects
configure_cycles_render = pcdi.configure_cycles_render
setup_sky_world = pcdi.setup_sky_world
add_sun = pcdi.add_sun
add_area_light = pcdi.add_area_light
add_point_light = pcdi.add_point_light
place_mesh = pcdi.place_mesh
add_aimed_camera = pcdi.add_aimed_camera
add_pbr_ground_plane = pcdi.add_pbr_ground_plane


def build_dressing_cache_w2(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Mesh]:
    """Builds shared street/plaza dressing props in memory using CityDiversityBuilderW2."""
    props = {
        "tree":       mkf.build_mkf_sculpted_planter_tree,
        "lamp_arch":  mkf.build_mkf_street_lamp_arch_4m,
        "bench":      mkl.build_mkl_atrium_planter_bench_4m,
        "totem":      mkf.build_mkf_transit_totem_holo,
        "bollard":    mkl.build_mkl_parking_stanchion_bollard,
        "crates":     mkf.build_mkf_strapped_cargo_cluster,
    }
    out: dict[str, bpy.types.Mesh] = {}
    for k, fn in props.items():
        b = cdi2.CityDiversityBuilderW2(f"cdi2_prop_{k}")
        fn(b)
        out[k] = b.finish(mats)
    return out


# ===========================================================================
# SHOT 1 — Wide Crisp Daylight Showcase of ALL 6 Brand-New Wave 2 Silhouettes
# ===========================================================================
def render_shot_1_six_new_silhouettes(
    scene: bpy.types.Scene,
    cdi2_day: dict[str, bpy.types.Mesh],
    urb_day: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=-0.06)
    setup_sky_world(scene, mode="daylight")
    add_sun(scene, "Sun_W2Daylight", elev_deg=29.0, azim_deg=-138.0, energy=5.0, color=(1.00, 0.94, 0.84), angle_deg=1.4)

    # Continuous dark honed civic sub-plaza deck (ZERO car roads, ZERO bare concrete!)
    add_pbr_ground_plane(scene, "ConcourseUnderDeck", (0.0, 20.0, -0.06), (640.0, 520.0), mats_day["cdi_terrazzo_dark"])

    # Dual Non-car Futuristic Stone Pedestrian Promenade Concourses (`urb_boulevard_4lane_32m`)
    for ix in range(-4, 5):
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_N_{ix}", (ix * 32.0, -22.0, 0.0))
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_S_{ix}", (ix * 32.0, -54.0, 0.0))
        place_mesh(scene, urb_day["urb_city_block_plinth_48m"], f"Plinth_{ix}", (ix * 48.0, +18.0, -0.04))

    # ALL 6 BRAND-NEW WAVE 2 SILHOUETTES lined up along the non-car pedestrian promenade!
    # Unmistakable skyline contrast (zero overlap with Wave 1!):
    #   Foundry Brewery (26m) -> Art Deco Crescent (40m) -> Botanical Greenhouse Tower (52m)
    #   -> Civic Courthouse Hall (34m, 36m wide) -> Cantilever Research Lab (44m) -> Container Flats (30m)!
    lineup = [
        ("cdi2_weathered_foundry_brewery_32m",    (-94.0, +14.0, 0.0)),
        ("cdi2_artdeco_residential_crescent_32m", (-58.0, +14.0, 0.0)),
        ("cdi2_botanical_greenhouse_tower_32m",   (-21.5, +15.0, 0.0)),
        ("cdi2_civic_courthouse_hall_36m",        (+18.0, +16.0, 0.0)),
        ("cdi2_cantilever_research_lab_32m",      (+57.5, +15.0, 0.0)),
        ("cdi2_modular_container_flats_32m",      (+94.0, +13.0, 0.0)),
    ]
    for pid, loc in lineup:
        place_mesh(scene, cdi2_day[pid], f"Hero_{pid}", loc)

    # Interior practical bounce highlights inside the Botanical Conservatory vaults & Courthouse Rotunda
    # so the lush sky-gardens & marble rotunda glow crisply through curved glass even in bright daylight!
    add_area_light(scene, "BioVault_Fill1", (-21.5, +10.0, 10.2), energy=2200.0, color=(0.95, 1.00, 0.86), size_x=16.0, size_y=8.0)
    add_area_light(scene, "BioVault_Fill2", (-23.5, +12.0, 22.5), energy=2400.0, color=(0.95, 1.00, 0.86), size_x=14.0, size_y=8.0)
    add_area_light(scene, "BioVault_Fill3", (-19.0, +14.0, 35.0), energy=2200.0, color=(0.96, 1.00, 0.88), size_x=12.0, size_y=7.0)
    add_area_light(scene, "Courthouse_RotundaGlow", (+18.0, +11.5, 6.4), energy=1800.0, color=(1.00, 0.90, 0.72), size_x=8.0, size_y=8.0)
    add_area_light(scene, "Cantilever_BellyGlow", (+50.0, +14.0, 15.2), energy=1600.0, color=(0.76, 0.94, 1.00), size_x=12.0, size_y=12.0)
    add_area_light(scene, "Foundry_TaproomGlow", (-94.0, +6.5, 4.0), energy=1600.0, color=(1.00, 0.76, 0.36), size_x=22.0, size_y=6.0)
    add_area_light(scene, "Container_ArcadeGlow", (+94.0, +6.5, 4.0), energy=1800.0, color=(1.00, 0.80, 0.48), size_x=24.0, size_y=6.0)
    add_area_light(scene, "Container_FrontKey", (+94.0, -8.0, 18.0), energy=9500.0, color=(1.00, 0.96, 0.90), size_x=28.0, size_y=22.0, rot_deg=(78.0, 0.0, 0.0))

    # Pedestrian promenade trees, benches, holo totems & arch lamps neatly between building frontages
    for tx in (-112.0, -76.0, -40.0, -1.5, +38.5, +76.0, +112.0):
        place_mesh(scene, props_day["tree"], f"ConcTree_{tx}", (tx, -5.0, 0.0), scale=1.22)
        place_mesh(scene, props_day["lamp_arch"], f"ConcLamp_{tx}", (tx + 3.2, -7.2, 0.0), scale=1.15)
        place_mesh(scene, props_day["tree"], f"ConcTreeS_{tx}", (tx, -38.0, 0.0), scale=1.28)
    for bx in (-76.0, -21.5, +18.0, +76.0):
        place_mesh(scene, props_day["bench"], f"ConcBench_{bx}", (bx, -10.4, 0.0), scale=1.08)
    for kx in (-40.0, +38.5):
        place_mesh(scene, props_day["totem"], f"ConcTotem_{kx}", (kx, -9.0, 0.0), scale=1.08)

    # Wide rectilinear daylight establishing shot framing ALL 6 contrasting Wave 2 silhouettes cleanly edge-to-edge!
    add_aimed_camera(
        scene, "Cam_W2_Shot1",
        loc=(-12.0, -132.0, 18.2),
        target=(0.0, +14.0, 21.6),
        lens_mm=19.8,
    )

    out_path = os.path.join(OUT_DIR, "cdi2_1_six_new_silhouettes_boulevard.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi2] Rendered Shot 1 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 2 — Eye-Level (Z=+1.75m) INSIDE 2F Covered Market Bazaar -> Bounty Armory Guild
# ===========================================================================
def render_shot_2_bazaar_and_armory(
    scene: bpy.types.Scene,
    cdi2_tw: dict[str, bpy.types.Mesh],
    urb_tw: dict[str, bpy.types.Mesh],
    props_tw: dict[str, bpy.types.Mesh],
    mats_tw: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.22)
    setup_sky_world(scene, mode="daylight")
    # Dramatic golden afternoon sun slanting directly through the Bazaar's vaulted skylight roof!
    add_sun(scene, "Sun_BazaarSkylight", elev_deg=44.0, azim_deg=-124.0, energy=5.2, color=(1.00, 0.88, 0.68), angle_deg=1.6)

    # Ground pedestrian plaza linking the Bazaar (Y=0) seamlessly to the Bounty Armory Guild across the plaza!
    add_pbr_ground_plane(scene, "PlazaDeck", (0.0, -18.0, -0.02), (180.0, 180.0), mats_tw["cdi_terrazzo_light"])
    place_mesh(scene, urb_tw["urb_side_street_24m"], "PlazaLane_A", (-4.0, -16.8, 0.0))
    place_mesh(scene, urb_tw["urb_side_street_24m"], "PlazaLane_B", (+20.0, -16.8, 0.0))

    # 1. Hero Walkable 2-Level Covered Indoor Market Bazaar (Camera stands INSIDE at Z = +1.75 m!)
    place_mesh(scene, cdi2_tw["cdi2_interior_covered_market_bazaar_24m"], "Hero_MarketBazaar", (0.0, 0.0, 0.0))

    # 2. Hero Walkable 2F Bounty Armory Guild DIRECTLY ACROSS the pedestrian plaza facing +Y straight into Bazaar!
    #    Positioned so looking out the Bazaar's wide open 5.4×4.0m South portal frames the armored guild portal & holo table!
    place_mesh(
        scene, cdi2_tw["cdi2_interior_bounty_armory_guild_16m"], "Hero_BountyArmory",
        (-2.6, -29.5, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )

    # Rich Wave 2 urban skyline context flanking the Bounty Armory across the plaza
    place_mesh(scene, cdi2_tw["cdi2_artdeco_residential_crescent_32m"], "Ctx_ArtDeco", (-29.0, -34.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi2_tw["cdi2_modular_container_flats_32m"], "Ctx_Containers", (+23.0, -32.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, props_tw["tree"], "PlazaTree_L", (+6.8, -15.8, 0.0), scale=1.05)
    place_mesh(scene, props_tw["lamp_arch"], "PlazaLamp_R", (-10.4, -16.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=1.08)
    place_mesh(scene, props_tw["totem"], "PlazaTotem", (-8.8, -17.2, 0.0), scale=0.95)

    # Lush warm skylight shafts + rich merchant-stall lantern glow INSIDE the 2-level Covered Market Bazaar!
    add_area_light(scene, "Bazaar_SkylightShaft", (0.0, -1.0, 9.8), energy=2200.0, color=(1.00, 0.92, 0.78), size_x=9.5, size_y=14.0)
    add_point_light(scene, "Bazaar_FountainGlow", (0.0, 0.0, 2.2), energy=340.0, color=(0.56, 0.96, 0.98), radius=0.45)
    # Warm inviting stall lights illuminating ALL 6 ground stalls & upper balcony gallery stalls!
    for sy in (-5.2, 0.0, +5.2):
        add_point_light(scene, f"StallW_{sy}", (-6.8, sy, 2.45), energy=320.0, color=(1.00, 0.76, 0.42), radius=0.38)
        add_point_light(scene, f"StallE_{sy}", (+6.8, sy, 2.45), energy=320.0, color=(1.00, 0.76, 0.42), radius=0.38)
    for sy in (-3.4, +2.4):
        add_point_light(scene, f"UpStallW_{sy}", (-6.8, sy, 6.45), energy=340.0, color=(1.00, 0.80, 0.48), radius=0.40)
        add_point_light(scene, f"UpStallE_{sy}", (+6.8, sy, 6.45), energy=340.0, color=(1.00, 0.80, 0.48), radius=0.40)
    add_area_light(scene, "Bazaar_SouthBridgeGlow", (0.0, -7.2, 7.6), energy=520.0, color=(1.00, 0.84, 0.56), size_x=8.5, size_y=3.2)

    # Vivid moody tactical illumination INSIDE the Bounty Armory Guild across the plaza (cyan holo table + amber walls!)
    add_area_light(scene, "Armory_HoloTableKey", (-2.6, -28.7, 3.4), energy=2200.0, color=(0.24, 0.94, 1.00), size_x=4.6, size_y=4.6)
    add_area_light(scene, "Armory_WeaponRacksGlow", (-2.6, -24.5, 4.2), energy=1550.0, color=(1.00, 0.74, 0.36), size_x=9.0, size_y=4.0)

    # HUMAN EYE-LEVEL CAMERA (`Z = +1.75 m`) standing cleanly INSIDE the bustling 2-Level Market Bazaar!
    # Frames: glowing ground merchant stalls left & right, shimmering octagonal turquoise atrium fountain,
    # wrap-around `Z = +4.0 m` upper balcony ring with upper stalls & festival lanterns, vaulted skylight shafts,
    # AND straight out through the wide open `5.4 × 4.0 m` portal onto the Bounty Armory Guild across the plaza!
    add_aimed_camera(
        scene, "Cam_W2_Shot2",
        loc=(+4.4, +6.6, 1.75),
        target=(-0.7, -9.2, 2.55),
        lens_mm=16.8,
    )

    out_path = os.path.join(OUT_DIR, "cdi2_2_covered_bazaar_and_armory_interior.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi2] Rendered Shot 2 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 3 — Eye-Level Inside Underground Tram/Maglev Station Looking Down Z=0 -> -6m + Ship Garage!
# ===========================================================================
def render_shot_3_underground_tram_and_garage(
    scene: bpy.types.Scene,
    cdi2_tw: dict[str, bpy.types.Mesh],
    urb_tw: dict[str, bpy.types.Mesh],
    props_tw: dict[str, bpy.types.Mesh],
    mats_tw: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.18)
    setup_sky_world(scene, mode="golden_dusk")
    add_sun(scene, "Sun_TransitDusk", elev_deg=22.0, azim_deg=-132.0, energy=3.6, color=(1.00, 0.84, 0.62), angle_deg=1.8)

    # Street-level pedestrian plaza SURROUNDING the Underground Tram Station (cut cleanly around its 24×18m footprint
    # so zero plaza slab ever slices across the subterranean -6.0 m station chamber!)
    add_pbr_ground_plane(scene, "PlazaSouth", (0.0, -49.0, -0.02), (180.0, 80.0), mats_tw["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "PlazaNorth", (0.0, +49.0, -0.02), (180.0, 80.0), mats_tw["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "PlazaWest",  (-52.0, 0.0, -0.02), (80.0, 18.0), mats_tw["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "PlazaEast",  (+52.0, 0.0, -0.02), (80.0, 18.0), mats_tw["cdi_terrazzo_light"])

    # 1. Hero Walkable Underground Tram / Maglev Station (`Z = +5.8 m` pavilion descending cleanly to `Z = -6.0 m`!)
    place_mesh(scene, cdi2_tw["cdi2_interior_underground_tram_station_24m"], "Hero_UndergroundTram", (0.0, 0.0, 0.0))

    # 2. Hero Walkable Ship-Parts Garage positioned right outside the Tram Pavilion's clear East glazed wall
    #    with its massive open 6.0×4.4m roll-up bay door facing -X straight toward the glass pavilion!
    place_mesh(
        scene, cdi2_tw["cdi2_interior_ship_parts_garage_20m"], "Hero_ShipPartsGarage",
        (+24.5, +1.5, 0.0), rot_deg=(0.0, 0.0, -90.0),
    )
    # Urban skyline context outside the clear glass pavilion (zero cars!)
    place_mesh(scene, cdi2_tw["cdi2_cantilever_research_lab_32m"], "Ctx_LabNorth", (-16.0, +32.0, 0.0))
    place_mesh(scene, cdi2_tw["cdi2_botanical_greenhouse_tower_32m"], "Ctx_GreenhouseNE", (+22.0, +36.0, 0.0))
    place_mesh(scene, props_tw["lamp_arch"], "PlazaLamp_E", (+14.8, -5.5, 0.0), scale=1.08)
    place_mesh(scene, props_tw["tree"], "PlazaTree_NW", (-15.5, +12.5, 0.0), scale=1.15)

    # CRISP ARCHITECTURAL PRACTICAL LIGHTING INSIDE BOTH STREET PAVILION & SUBTERRANEAN -6.0m MAGLEV PLATFORM!
    # Street-level glass pavilion fill
    add_area_light(scene, "Pavilion_TopWarm", (0.0, -4.8, 4.9), energy=900.0, color=(1.00, 0.90, 0.74), size_x=18.0, size_y=5.0)
    # Escalator descent shaft linear architectural wash
    add_area_light(scene, "Shaft_DescentWash", (-0.8, +1.4, 3.8), energy=1400.0, color=(0.82, 0.96, 1.00), size_x=14.0, size_y=7.5)
    # Bright luminous subterranean `-6.0 m` boarding platform lighting (eliminates ANY cave darkness!)
    add_area_light(scene, "SubPlat_CenterKey", (0.0, +5.6, -1.6), energy=1650.0, color=(0.86, 0.97, 1.00), size_x=18.0, size_y=3.4)
    add_area_light(scene, "SubPlat_LeftKey",   (-7.6, +4.4, -2.0), energy=850.0, color=(0.94, 0.96, 1.00), size_x=5.6, size_y=4.2)
    add_area_light(scene, "SubPlat_RightKey",  (+7.6, +4.4, -2.0), energy=850.0, color=(0.94, 0.96, 1.00), size_x=5.6, size_y=4.2)
    add_area_light(scene, "SubPlat_MaglevCar", (0.0, +8.1, -2.6), energy=950.0, color=(0.56, 0.94, 1.00), size_x=19.0, size_y=1.0)
    add_point_light(scene, "SubPlat_EscalatorFoot", (-2.6, +4.8, -4.2), energy=380.0, color=(0.45, 0.98, 0.92), radius=0.45)

    # Vivid workshop & electric welding lighting INSIDE the adjacent Ship-Parts Garage visible through East glass!
    add_area_light(scene, "Garage_MainBay", (+24.5, +1.5, 6.2), energy=1800.0, color=(1.00, 0.78, 0.44), size_x=12.0, size_y=10.0)
    add_point_light(scene, "Garage_WeldingArc", (+23.5, +1.2, 1.6), energy=520.0, color=(0.42, 0.88, 1.00), radius=0.25)

    # DRAMATIC EYE-LEVEL CAMERA (`Z = +1.92 m`) inside the street-level pavilion right at the descent overlook!
    # Unobstructed sightline straight down BOTH illuminated escalators & the 2.6m grand stair from Z=0
    # right onto the -6.0 m subterranean maglev boarding platform, glass PSDs, arrival displays & maglev car,
    # with the glowing open Ship-Parts Garage bay visible through the clear East pavilion glazing!
    add_aimed_camera(
        scene, "Cam_W2_Shot3",
        loc=(-2.4, -3.2, 1.92),
        target=(+1.2, +6.2, -2.55),
        lens_mm=15.8,
    )

    out_path = os.path.join(OUT_DIR, "cdi2_3_ship_garage_and_underground_tram_descent.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi2] Rendered Shot 3 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 4 — Crisp Roof-Off Isometric Cutaway Exposing ALL 6 Wave 2 Interiors!
# ===========================================================================
def render_shot_4_wave2_floorplan_cutaway(
    scene: bpy.types.Scene,
    cdi2_cut: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.06)
    setup_sky_world(scene, mode="isometric_studio")
    # Crisp clean architectural daylight raking diagonally down into EVERY cutaway room, stair & subterranean pit!
    add_sun(scene, "Sun_W2IsometricKey", elev_deg=54.0, azim_deg=-130.0, energy=4.5, color=(1.00, 0.96, 0.90), angle_deg=2.2)

    # Clean dark architectural presentation mat at Z = -7.6 m (cleanly BELOW the -6.0 m underground tram pit!)
    add_pbr_ground_plane(scene, "PresentationBase", (0.0, 0.0, -7.6), (320.0, 320.0), mats_day["cdi_terrazzo_dark"])

    # Honed light terrazzo courtyard plaza SURROUNDING the North-Center Underground Tram Station pit
    # (split into 4 flush slabs so the Underground Tram's `X in [-12,+12], Y in [+9,+27]` subterranean chamber is 100% OPEN!)
    add_pbr_ground_plane(scene, "Plaza_SouthHalf", (0.0, -10.5, -0.02), (96.0, 39.0), mats_day["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "Plaza_NorthWest", (-30.0, +21.0, -0.02), (36.0, 24.0), mats_day["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "Plaza_NorthEast", (+30.0, +21.0, -0.02), (36.0, 24.0), mats_day["cdi_terrazzo_light"])
    add_pbr_ground_plane(scene, "Plaza_NorthFar",  (0.0, +30.0, -0.02), (24.0, 6.0),  mats_day["cdi_terrazzo_light"])

    # Flush inlaid dark basalt central pedestrian promenade ribbon + glowing CYAN WALK-NET paths entering EVERY portal!
    add_pbr_ground_plane(scene, "CourtyardSpine",      (-1.0, 0.0, 0.008), (74.0, 6.6), mats_day["cdi_terrazzo_dark"])
    add_pbr_ground_plane(scene, "CourtyardTrimN",      (-1.0, +3.36, 0.012), (74.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardTrimS",      (-1.0, -3.36, 0.012), (74.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardCenterCyan", (-1.0, 0.0, 0.016), (72.0, 0.18), mats_day["cdi_emi_cyan"])

    # ALL 6 WAVE 2 WALKABLE MULTI-FLOOR CUTAWAY INTERIORS snapped cleanly around the shared pedestrian courtyard!
    # North Row (facing -Y into courtyard):
    #   1. North-West:   2F Covered Market Bazaar (24×20×11m)       @ (-28.0, +19.0, 0.0) -> Portal at (-28.0, +9.17)
    #   2. North-Center: Underground Tram Station (24×18×12m, -6m!) @ (  0.0, +18.0, 0.0) -> Portal at (  0.0, +9.17)
    #   3. North-East:   2F Luxury Hotel Lobby (20×18×10m)          @ (+26.0, +18.0, 0.0) -> Portal at (+26.0, +9.17)
    # South Row (facing +Y into courtyard, rotated 180° — 100% unobstructed view inside!):
    #   4. South-West:   2F Starport Customs Lounge (24×18×9m)      @ (-25.0, -18.0, 0.0) -> Portal at (-25.0, -9.17)
    #   5. South-Center: Ship-Parts Mechanic Garage (20×16×8m)      @ ( +1.0, -17.0, 0.0) -> 6m Bay at ( +2.2, -9.17)
    #   6. South-East:   2F Bounty Armory Guild (16×16×8m)          @ (+23.0, -17.0, 0.0) -> Portal at (+23.0, -9.17)
    place_mesh(scene, cdi2_cut["cdi2_interior_covered_market_bazaar_24m__cutaway"],    "Cut_MarketBazaar",  (-28.0, +19.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi2_cut["cdi2_interior_underground_tram_station_24m__cutaway"], "Cut_TramStation",   (  0.0, +18.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi2_cut["cdi2_interior_luxury_hotel_lobby_20m__cutaway"],       "Cut_HotelLobby",    (+26.0, +18.0, 0.0), rot_deg=(0.0, 0.0, 0.0))

    place_mesh(scene, cdi2_cut["cdi2_interior_starport_customs_lounge_24m__cutaway"],  "Cut_CustomsLounge", (-25.0, -18.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi2_cut["cdi2_interior_ship_parts_garage_20m__cutaway"],        "Cut_ShipGarage",    ( +1.0, -17.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi2_cut["cdi2_interior_bounty_armory_guild_16m__cutaway"],      "Cut_BountyArmory",  (+23.0, -17.0, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # Glowing Cyan Walk-Net Portal Spurs entering EVERY SINGLE ONE of the 6 open doorways!
    north_portals = [(-28.0, +6.4), (0.0, +6.4), (+26.0, +6.4)]
    south_portals = [(-25.0, -6.4), (+2.2, -6.4), (+23.0, -6.4)]
    for px, py in north_portals:
        add_pbr_ground_plane(scene, f"ApronN_{px}", (px, py, 0.011), (4.0, 6.2), mats_day["cdi_terrazzo_dark"])
        # Keep Underground Tram cyan spur cleanly on the street deck (terminating before the open -6m shaft!)
        spur_len = 6.2 if abs(px) < 1.0 else 7.6
        spur_yc = (py + 0.0) if abs(px) < 1.0 else (py + 0.6)
        add_pbr_ground_plane(scene, f"CyanN_{px}", (px, spur_yc, 0.018), (0.18, spur_len), mats_day["cdi_emi_cyan"])
    # Matching cyan walk-net guide stripe down on the -6.0 m subterranean maglev platform!
    add_pbr_ground_plane(scene, "Cyan_SubPlatSpine", (0.0, +23.8, -5.98), (20.4, 0.22), mats_day["cdi_emi_cyan"])
    for px, py in south_portals:
        add_pbr_ground_plane(scene, f"ApronS_{px}", (px, py, 0.011), (4.0, 6.2), mats_day["cdi_terrazzo_dark"])
        add_pbr_ground_plane(scene, f"CyanS_{px}",  (px, py - 0.6, 0.018), (0.18, 7.6), mats_day["cdi_emi_cyan"])

    # Clean Pedestrian Courtyard Amenities tucked strictly between doorway lanes (zero blocked portals!)
    place_mesh(scene, props_day["tree"],  "Cyd_TreeW",  (-13.5, 0.0, 0.0), scale=1.10)
    place_mesh(scene, props_day["tree"],  "Cyd_TreeE",  (+13.5, 0.0, 0.0), scale=1.10)
    place_mesh(scene, props_day["bench"], "Cyd_BenchC", (-6.2,  0.0, 0.0), scale=1.02)
    place_mesh(scene, props_day["bench"], "Cyd_BenchE", (+7.8,  0.0, 0.0), scale=1.02)
    place_mesh(scene, props_day["totem"], "Cyd_TotemW", (-19.2, 0.0, 0.0), scale=1.02)
    place_mesh(scene, props_day["totem"], "Cyd_TotemE", (+18.2, 0.0, 0.0), scale=1.02)

    # Tailored overhead soft fill light cards per cutaway interior so under-mezzanine & -6m subterranean zones shine!
    add_area_light(scene, "Fill_Bazaar",  (-28.0, +19.0, 14.0), energy=1500.0, color=(1.00, 0.86, 0.62), size_x=16.0, size_y=14.0)
    add_area_light(scene, "Fill_TramTop", (  0.0, +18.0, 11.0), energy=1600.0, color=(0.86, 0.97, 1.00), size_x=18.0, size_y=14.0)
    add_area_light(scene, "Fill_TramPit", (  0.0, +23.2, -0.4), energy=2400.0, color=(0.76, 0.96, 1.00), size_x=19.0, size_y=8.5)
    add_area_light(scene, "Fill_Hotel",   (+26.0, +18.0, 14.0), energy=1450.0, color=(1.00, 0.90, 0.72), size_x=14.0, size_y=12.0)
    add_area_light(scene, "Fill_Customs", (-25.0, -18.0, 13.0), energy=1350.0, color=(0.88, 0.96, 1.00), size_x=16.0, size_y=12.0)
    add_area_light(scene, "Fill_Garage",  ( +1.0, -17.0, 12.0), energy=1450.0, color=(1.00, 0.86, 0.64), size_x=14.0, size_y=11.0)
    add_area_light(scene, "Fill_Armory",  (+23.0, -17.0, 12.0), energy=2200.0, color=(0.82, 0.92, 1.00), size_x=13.0, size_y=13.0)

    # True Orthographic Architectural Isometric Camera framing ALL 6 Wave 2 cutaway interiors & cyan walk-net!
    add_aimed_camera(
        scene, "Cam_W2_Shot4",
        loc=(+20.0, -72.0, 76.0),
        target=(-1.5, +1.5, 0.5),
        ortho=True,
        ortho_scale=94.0,
    )

    out_path = os.path.join(OUT_DIR, "cdi2_4_wave2_floorplan_cutaway_courtyard.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi2] Rendered Shot 4 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# Main CLI Entrypoint
# ===========================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render all 4 Cycles OptiX visual proof shots for Wave 2 city_diversity_interiors_kit_w2.")
    ap.add_argument("--samples", type=int, default=96, help="Cycles samples per pixel (default: 96)")
    ap.add_argument("--shots", type=str, default="1,2,3,4", help="Comma-separated shot indices to render (default: 1,2,3,4)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene
    t_all = time.time()

    mats_day = cdi2.build_cdi2_materials(twilight=False)
    mats_tw = cdi2.build_cdi2_materials(twilight=True)

    urb_day: dict[str, bpy.types.Mesh] = {}
    urb_tw: dict[str, bpy.types.Mesh] = {}
    props_day: dict[str, bpy.types.Mesh] = {}
    props_tw: dict[str, bpy.types.Mesh] = {}

    if 1 in want:
        cdi2_day, _ = cdi2.build_cdi2_kit_cache(
            mats_day,
            part_ids=[s["id"] for s in cdi2.CDI2_CATALOG if s["group"] == "A_diverse_silhouettes_w2"],
            verbose=False,
        )
        urb_day = urb.build_urban_street_cache(twilight=False)
        props_day = build_dressing_cache_w2(mats_day)
        render_shot_1_six_new_silhouettes(scene, cdi2_day, urb_day, props_day, mats_day, samples=args.samples)

    if 2 in want or 3 in want:
        needed_tw = [
            "cdi2_artdeco_residential_crescent_32m",
            "cdi2_modular_container_flats_32m",
            "cdi2_cantilever_research_lab_32m",
            "cdi2_botanical_greenhouse_tower_32m",
            "cdi2_interior_covered_market_bazaar_24m",
            "cdi2_interior_bounty_armory_guild_16m",
            "cdi2_interior_underground_tram_station_24m",
            "cdi2_interior_ship_parts_garage_20m",
        ]
        cdi2_tw, _ = cdi2.build_cdi2_kit_cache(mats_tw, part_ids=needed_tw, verbose=False)
        urb_tw = urb.build_urban_street_cache(twilight=True)
        props_tw = build_dressing_cache_w2(mats_tw)
        if 2 in want:
            render_shot_2_bazaar_and_armory(scene, cdi2_tw, urb_tw, props_tw, mats_tw, samples=args.samples)
        if 3 in want:
            render_shot_3_underground_tram_and_garage(scene, cdi2_tw, urb_tw, props_tw, mats_tw, samples=args.samples)

    if 4 in want:
        if not props_day:
            props_day = build_dressing_cache_w2(mats_day)
        cdi2_cut, _ = cdi2.build_cdi2_kit_cache(
            mats_day,
            part_ids=[s["id"] for s in cdi2.CDI2_CATALOG if s["group"] == "B_walkable_interiors_w2"],
            cutaway_roof=True,
            verbose=False,
        )
        render_shot_4_wave2_floorplan_cutaway(scene, cdi2_cut, props_day, mats_day, samples=args.samples)

    print(f"[preview_cdi2] Completed shots {sorted(want)} in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
