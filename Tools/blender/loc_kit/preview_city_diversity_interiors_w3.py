#!/usr/bin/env python3
"""Cycles OptiX 4-Shot Visual Proof Renderer for Wave 3 `city_diversity_interiors_kit_w3`
(`preview_city_diversity_interiors_w3.py`).

Renders all 4 showcase-grade 1600x900 full scanned-PBR Cycles OptiX renders on the live
AWS NVIDIA L4 GPU into `SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3/`:

  1. `cdi3_1_six_new_neighborhood_and_transit_silhouettes.jpg`
     Sunlit stepped futuristic promenade lining up all 6 Group A Wave 3 silhouettes
     (Hillside Terrace Habitats, Underworld Noodle Alley Block, Skybridge Arcade Galleria,
     High-Society Embassy Pavilion, Elevated Tram/Maglev Transfer Hub, Harbor Hydro-Port
     Guildhouse) with crisp 2K urban storefront signage and ZERO road cars!
  2. `cdi3_2_underworld_noodle_alley_eye_level.jpg`
     Dramatic human eye-level (Z = +1.75 m) shot right down the glowing 2-level Underworld
     Noodle Alley looking past steaming noodle stalls, festoon lights, vertical neon blades &
     overhead fire-escape bridges straight toward the open Blackmarket Den roll-shutter portal!
  3. `cdi3_3_cafe_archive_and_apartment_interiors.jpg`
     Warm sunlit human eye-level (Z = +1.75 m) view inside the Corner Cafe & Synth-Patisserie
     looking across the curved espresso/stasis-pastry bar & booths straight out onto the sunlit
     terrace street, Civic Data Archive Library & Elevated Tram/Maglev Transfer Hub!
  4. `cdi3_4_wave3_floorplan_cutaway_courtyard.jpg`
     Crisp roof-off orthographic isometric cutaway exposing ALL 6 Group B Wave 3 enterable
     multi-floor interiors snapped cleanly around a walkable urban pedestrian courtyard with
     glowing cyan walk-net paths entering EVERY single doorway!

ALWAYS run on live AWS NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_diversity_interiors_w3.py \\
      --sync-in SourceAssets/pbr_library/ui_decals \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3 -- --samples 96
"""

from __future__ import annotations

import argparse
import os
import sys
import time

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402

from loc_kit import city_diversity_interiors_kit_w3 as cdi3  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_high_society as mkhs  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import preview_city_diversity_interiors as pcdi  # noqa: E402
from loc_kit import urban_street_kit as urb  # noqa: E402

OUT_DIR = cdi3.CDI3_OUT_DIR

clear_scene_objects = pcdi.clear_scene_objects
configure_cycles_render = pcdi.configure_cycles_render
setup_sky_world = pcdi.setup_sky_world
add_sun = pcdi.add_sun
add_area_light = pcdi.add_area_light
add_point_light = pcdi.add_point_light
place_mesh = pcdi.place_mesh
add_aimed_camera = pcdi.add_aimed_camera
add_pbr_ground_plane = pcdi.add_pbr_ground_plane


def build_dressing_cache_w3(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Mesh]:
    """Builds shared street/plaza dressing props in memory using CityDiversityBuilderW3."""
    props = {
        "tree":       mkf.build_mkf_sculpted_planter_tree,
        "olive":      mkhs.build_mkhs_sculpted_olive_tree_planter_3m,
        "lamp_arch":  mkf.build_mkf_street_lamp_arch_4m,
        "bench":      mkl.build_mkl_atrium_planter_bench_4m,
        "totem":      mkf.build_mkf_transit_totem_holo,
        "wayfinder":  mkhs.build_mkhs_brass_wayfinding_monolith_3m,
    }
    out: dict[str, bpy.types.Mesh] = {}
    for k, fn in props.items():
        b = cdi3.CityDiversityBuilderW3(f"cdi3_prop_{k}")
        fn(b)
        out[k] = b.finish(mats)
    return out


# ===========================================================================
# SHOT 1 — Sunlit Stepped Promenade Lining Up ALL 6 Brand-New Wave 3 Silhouettes
# ===========================================================================
def render_shot_1_six_new_silhouettes(
    scene: bpy.types.Scene,
    cdi3_day: dict[str, bpy.types.Mesh],
    urb_day: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=-0.04)
    setup_sky_world(scene, mode="daylight")
    add_sun(scene, "Sun_W3Daylight", elev_deg=30.0, azim_deg=-136.0, energy=5.0, color=(1.00, 0.94, 0.85), angle_deg=1.4)

    # Continuous dark honed civic sub-plaza deck (ZERO car roads!)
    add_pbr_ground_plane(scene, "ConcourseUnderDeck", (0.0, 20.0, -0.06), (680.0, 540.0), mats_day["cdi_terrazzo_dark"])

    # Dual Non-Car Futuristic Stone Pedestrian Promenade Concourses + Stepped Plinth Terrace
    for ix in range(-4, 5):
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_N_{ix}", (ix * 32.0, -21.0, 0.0))
        place_mesh(scene, urb_day["urb_boulevard_4lane_32m"], f"Promenade_S_{ix}", (ix * 32.0, -53.0, 0.0))
        place_mesh(scene, urb_day["urb_city_block_plinth_48m"], f"Plinth_{ix}", (ix * 48.0, +18.0, -0.04))

    # ALL 6 BRAND-NEW 100% SCI-FI WAVE 3 SILHOUETTES lined up cleanly edge-to-edge!
    #   1. Hillside Terrace Habitats (24x18x16m)   -> warm stepped Arden cantilevered concrete + cedar + solar blades
    #   2. Underworld Noodle Alley Block (24x20x22m) -> deep neon-lit 2-level conduit alley megablock
    #   3. Skybridge Arcade Galleria (28x20x20m)   -> sweeping glass-and-titanium terraced galleria + Z=+8.5m skybridge
    #   4. High-Society Embassy Pavilion (32x26x26m) -> monumental Andor/Coruscant travertine & brass astrolabe court
    #   5. Elevated Tram/Maglev Hub (32x20x16m)    -> street articulated tram + elevated maglev deck & bullet train
    #   6. Harbor Hydro-Port Guild (28x20x22m)     -> marine-titanium operations hall, orange hydro-crane & drydock bay
    lineup = [
        ("cdi3_hillside_terrace_townhomes_24m",        (-90.0, +15.0, 0.0)),
        ("cdi3_underworld_noodle_alley_block_24m",     (-58.0, +15.0, 0.0)),
        ("cdi3_skybridge_arcade_galleria_28m",         (-23.0, +15.0, 0.0)),
        ("cdi3_high_society_embassy_pavilion_32m",     (+16.0, +16.0, 0.0)),
        ("cdi3_elevated_tram_maglev_transfer_hub_32m", (+56.5, +15.0, 0.0)),
        ("cdi3_harbor_maritime_guildhouse_28m",        (+95.0, +15.0, 0.0)),
    ]
    for pid, loc in lineup:
        place_mesh(scene, cdi3_day[pid], f"Hero_{pid}", loc)

    # Practical interior & alcove accent fills so deep alleys, atriums, skybridges, trains & drydock shine in daylight!
    add_area_light(scene, "Fill_AlleyGlow",     (-58.0, +14.0, 4.4), energy=3200.0, color=(1.00, 0.34, 0.24), size_x=7.0, size_y=16.0)
    add_area_light(scene, "Fill_AlleyCyan",     (-58.0, +8.0, 3.2),  energy=1800.0, color=(0.24, 0.92, 1.00), size_x=6.0, size_y=8.0)
    add_area_light(scene, "Fill_GalleriaAtrium",(-23.0, +14.0, 12.0),energy=2600.0, color=(0.94, 0.98, 1.00), size_x=16.0, size_y=12.0)
    add_area_light(scene, "Fill_EmbassyAtrium", (+16.0, +17.5, 9.6), energy=3600.0, color=(1.00, 0.88, 0.62), size_x=11.0, size_y=12.0)
    add_area_light(scene, "Fill_EmbassyVault",  (+16.0, +12.5, 17.5),energy=3200.0, color=(1.00, 0.92, 0.76), size_x=11.0, size_y=10.0)
    add_area_light(scene, "Fill_TransitDeck",   (+56.5, +16.5, 11.8),energy=2800.0, color=(0.82, 0.96, 1.00), size_x=24.0, size_y=10.0)
    add_area_light(scene, "Fill_TramLower",     (+56.5, +8.5, 4.2),  energy=1800.0, color=(1.00, 0.92, 0.78), size_x=24.0, size_y=6.0)
    add_area_light(scene, "Fill_HarborDrydock", (+101.7,+15.5, 5.2), energy=2800.0, color=(1.00, 0.82, 0.50), size_x=9.0, size_y=12.0)
    add_area_light(scene, "Fill_HarborWestKey", (+87.5, +2.0, 11.5), energy=5200.0, color=(0.94, 0.98, 1.00), size_x=14.0, size_y=12.0, rot_deg=(76.0, 0.0, 0.0))
    add_area_light(scene, "Fill_TerraceWarm",   (-90.0, +9.0, 5.5),  energy=1800.0, color=(1.00, 0.88, 0.70), size_x=18.0, size_y=6.0)

    # Pedestrian promenade trees, benches, holo totems & arch lamps neatly between building frontages
    for tx in (-108.0, -74.0, -41.5, -4.5, +36.5, +77.0, +113.0):
        place_mesh(scene, props_day["tree"], f"ConcTree_{tx}", (tx, -5.0, 0.0), scale=1.18)
        place_mesh(scene, props_day["lamp_arch"], f"ConcLamp_{tx}", (tx + 3.0, -7.2, 0.0), scale=1.12)
        place_mesh(scene, props_day["tree"], f"ConcTreeS_{tx}", (tx, -37.0, 0.0), scale=1.22)
    for bx in (-74.0, -23.0, +16.0, +77.0):
        place_mesh(scene, props_day["bench"], f"ConcBench_{bx}", (bx, -10.4, 0.0), scale=1.06)
    for kx in (-41.5, +36.5):
        place_mesh(scene, props_day["totem"], f"ConcTotem_{kx}", (kx, -8.8, 0.0), scale=1.06)

    # Wide crisp daylight establishing camera framing ALL 6 contrasting Wave 3 silhouettes cleanly edge-to-edge!
    add_aimed_camera(
        scene, "Cam_W3_Shot1",
        loc=(+2.5, -118.0, 16.4),
        target=(+2.5, +15.0, 11.8),
        lens_mm=19.8,
    )

    out_path = os.path.join(OUT_DIR, "cdi3_1_six_new_neighborhood_and_transit_silhouettes.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi3] Rendered Shot 1 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 2 — Dramatic Eye-Level (Z=+1.75m) Down Underworld Noodle Alley -> Blackmarket Den!
# ===========================================================================
def render_shot_2_underworld_noodle_alley(
    scene: bpy.types.Scene,
    cdi3_tw: dict[str, bpy.types.Mesh],
    mats_tw: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.22)
    setup_sky_world(scene, mode="golden_dusk")
    add_sun(scene, "Sun_AlleyDusk", elev_deg=26.0, azim_deg=-152.0, energy=2.8, color=(1.00, 0.72, 0.44), angle_deg=2.2)

    # Wet reflective dark rain-washed underworld street slab running cleanly through alley & cross-lane
    add_pbr_ground_plane(scene, "AlleyWetBase", (0.0, +10.0, -0.02), (160.0, 160.0), mats_tw["cdi3_underworld_concrete"])

    # 1. Hero 2-Level Underworld Noodle Alley Block (Camera stands INSIDE at Z = +1.75 m looking +Y!)
    place_mesh(scene, cdi3_tw["cdi3_underworld_noodle_alley_block_24m"], "Hero_NoodleAlley", (0.0, 0.0, 0.0))

    # 2. Hero Enterable Blackmarket Smuggler Den DIRECTLY BEYOND the open North alley portal!
    #    Den's open half-raised roll-shutter portal is at local (-0.6, -7.83), so placing Den at (+0.6, +23.2, 0.0)
    #    aligns its open glowing roll-shutter portal DEAD-CENTER at world (0.0, +15.37) straight down the alley sightline!
    place_mesh(scene, cdi3_tw["cdi3_interior_blackmarket_smuggler_den_18m"], "Hero_BlackmarketDen", (+0.6, +23.2, 0.0))

    # Towering moody cyberpunk urban context framing the upper skyline beyond the alley
    place_mesh(scene, cdi3_tw["cdi3_underworld_noodle_alley_block_24m"], "Ctx_AlleyWest", (-24.5, +24.0, 0.0), rot_deg=(0.0, 0.0, 90.0))
    place_mesh(scene, cdi3_tw["cdi3_harbor_maritime_guildhouse_28m"],    "Ctx_HarborEast",(+26.0, +24.0, 0.0), rot_deg=(0.0, 0.0, -90.0))

    # DRAMATIC CYBERPUNK ALLEY PRACTICAL LIGHTING (warm noodle steam, neon magenta/cyan blades, festoon bulbs & den glow!)
    # Warm noodle bar counter glow & lantern wash (left foreground)
    add_point_light(scene, "Alley_NoodleWarm1", (-2.2, -3.6, 2.25), energy=520.0, color=(1.00, 0.62, 0.24), radius=0.40)
    add_point_light(scene, "Alley_NoodleRed",   (-2.4, -5.8, 3.60), energy=460.0, color=(1.00, 0.22, 0.22), radius=0.35)
    # Cool cyber-cyan & magenta neon accent bounce along East stall, pipes & vertical blades
    add_point_light(scene, "Alley_EastCyan",    (+2.1, -3.2, 3.80), energy=480.0, color=(0.18, 0.90, 1.00), radius=0.45)
    add_point_light(scene, "Alley_EastAmber",   (+1.9, +2.0, 2.35), energy=460.0, color=(1.00, 0.66, 0.26), radius=0.40)
    add_point_light(scene, "Alley_MidMagenta",  (-1.8, +2.8, 5.40), energy=560.0, color=(1.00, 0.18, 0.64), radius=0.50)
    # Overhead festoon & catwalk bridge pools of light punching down onto wet grates
    add_point_light(scene, "Alley_Festoon1",    (0.0, -6.2, 4.65), energy=360.0, color=(1.00, 0.78, 0.44), radius=0.45)
    add_point_light(scene, "Alley_Festoon2",    (0.0, +1.4, 4.85), energy=380.0, color=(1.00, 0.76, 0.44), radius=0.45)
    add_area_light(scene,  "Alley_SkylightShaft",(0.0, +0.5, 13.2), energy=1400.0, color=(0.56, 0.76, 1.00), size_x=6.8, size_y=16.0)
    # Vivid magenta/cyan invitation glow spilling OUT of the open Blackmarket Smuggler Den roll-shutter portal!
    add_area_light(scene,  "Den_PortalWash",    (0.0, +16.4, 2.6), energy=900.0,  color=(1.00, 0.24, 0.68), size_x=4.2, size_y=2.8)
    add_area_light(scene,  "Den_HoloLedgerGlow",(0.2, +22.4, 3.2), energy=1250.0, color=(0.24, 0.90, 1.00), size_x=6.0, size_y=6.0)
    add_point_light(scene, "Den_SignFront",     (0.0, +14.0, 4.9), energy=420.0,  color=(1.00, 0.34, 0.74), radius=0.55)

    # HUMAN EYE-LEVEL CAMERA (`Z = +1.75 m`) right inside the mouth of the glowing 2-level Noodle Alley!
    add_aimed_camera(
        scene, "Cam_W3_Shot2",
        loc=(+0.85, -8.5, 1.75),
        target=(-0.15, +14.0, 2.65),
        lens_mm=17.2,
    )

    out_path = os.path.join(OUT_DIR, "cdi3_2_underworld_noodle_alley_eye_level.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi3] Rendered Shot 2 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 3 — Warm Sunlit Eye-Level Inside Corner Cafe -> Civic Data Archive & Tram Hub!
# ===========================================================================
def render_shot_3_cafe_archive_and_transit(
    scene: bpy.types.Scene,
    cdi3_day: dict[str, bpy.types.Mesh],
    urb_day: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.14)
    setup_sky_world(scene, mode="daylight")
    # Warm sunlit late-afternoon coastal sun streaming across the terrace street into the Corner Cafe!
    add_sun(scene, "Sun_CafeTerrace", elev_deg=28.0, azim_deg=-148.0, energy=5.2, color=(1.00, 0.90, 0.74), angle_deg=1.5)

    # Sunlit pedestrian terrace plaza linking Corner Cafe (Y=0) seamlessly to Civic Data Archive & Tram Hub across the avenue!
    add_pbr_ground_plane(scene, "TerraceDeck", (0.0, -20.0, -0.02), (220.0, 200.0), mats_day["cdi_terrazzo_light"])
    place_mesh(scene, urb_day["urb_side_street_24m"], "TerraceLane_W", (-12.0, -16.8, 0.0))
    place_mesh(scene, urb_day["urb_side_street_24m"], "TerraceLane_E", (+12.0, -16.8, 0.0))

    # 1. Hero Sunlit Sci-Fi Corner Cafe & Synth-Patisserie (Camera stands INSIDE at Z = +1.75 m!)
    place_mesh(scene, cdi3_day["cdi3_interior_corner_cafe_bakery_16m"], "Hero_CornerCafe", (0.0, 0.0, 0.0))

    # 2. Hero Elevated Tram & Maglev Transfer Hub directly across West-Center terrace avenue (facing +Y toward cafe!)
    place_mesh(
        scene, cdi3_day["cdi3_elevated_tram_maglev_transfer_hub_32m"], "Hero_TramMaglevHub",
        (-15.5, -31.0, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )
    # 3. Hero Sunlit Civic Data Archive Library right across East-Center avenue (visible straight through cafe open doorway!)
    place_mesh(
        scene, cdi3_day["cdi3_interior_civic_data_archive_library_22m"], "Hero_CivicArchive",
        (+13.0, -30.0, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )
    # 4. Warm Hillside Terrace Habitats & Walk-In Apartment Block framing the West avenue & right-side corner window!
    place_mesh(
        scene, cdi3_day["cdi3_hillside_terrace_townhomes_24m"], "Ctx_HillsideFlats",
        (-45.5, -30.5, 0.0), rot_deg=(0.0, 0.0, 180.0),
    )
    place_mesh(
        scene, cdi3_day["cdi3_interior_walkin_apartment_block_18m"], "Ctx_WestApartments",
        (-24.5, -3.5, 0.0), rot_deg=(0.0, 0.0, +90.0),
    )

    # Clean urban street trees, olive planters & arch lamps framing the view (never blocking doorways!)
    place_mesh(scene, props_day["olive"],     "TerraceOlive_W", (-10.8, -14.8, 0.0), scale=0.92)
    place_mesh(scene, props_day["tree"],      "TerraceTree_E",  (+9.8, -15.4, 0.0), scale=1.05)
    place_mesh(scene, props_day["lamp_arch"], "TerraceLamp_C",  (-0.8, -16.4, 0.0), scale=1.05)

    # WARM INVITING PRACTICAL INTERIOR CAFE LIGHTING + GLOWING CIVIC ARCHIVE & TRANSIT HUB FILL!
    add_area_light(scene, "Cafe_MainWarmKey",  (0.0, -1.0, 6.8),   energy=1600.0, color=(1.00, 0.88, 0.68), size_x=9.5, size_y=8.5)
    add_point_light(scene,"Cafe_PastryGlow",   (-1.6, +2.0, 2.2),  energy=340.0,  color=(1.00, 0.78, 0.42), radius=0.35)
    add_point_light(scene,"Cafe_EspressoGlow", (-4.4, +2.2, 2.3),  energy=300.0,  color=(1.00, 0.82, 0.50), radius=0.35)
    add_point_light(scene,"Cafe_BoothWarm",    (-5.0, -3.2, 2.4),  energy=260.0,  color=(1.00, 0.76, 0.44), radius=0.35)
    add_area_light(scene, "Cafe_LoftGlow",     (-4.2, +2.8, 6.2),  energy=650.0,  color=(1.00, 0.86, 0.62), size_x=5.0, size_y=5.0)
    # Bright luminous fills inside the Civic Data Archive & Elevated Tram/Maglev Hub across the street!
    add_area_light(scene, "Archive_HallGlow",  (+13.0, -28.0, 6.5),energy=2600.0, color=(0.86, 0.96, 1.00), size_x=14.0, size_y=12.0)
    add_area_light(scene, "Hub_StationGlow",   (-15.5, -28.0, 9.5),energy=2400.0, color=(0.82, 0.96, 1.00), size_x=22.0, size_y=10.0)

    # HUMAN EYE-LEVEL CAMERA (`Z = +1.75 m`) standing cleanly INSIDE the sunlit Corner Cafe!
    # Frames: curved espresso & glowing stasis-pastry counter + suspended MERIDIAN CAFE sign (right foreground),
    # sunlit central bistro tables & cozy window booths, warm 2F reading loft edge, outdoor patio, AND straight
    # out through the 100% open doorway & panoramic corner glass onto the Civic Data Archive + Tram/Maglev Hub!
    add_aimed_camera(
        scene, "Cam_W3_Shot3",
        loc=(+3.9, +3.7, 1.75),
        target=(-2.5, -8.8, 2.02),
        lens_mm=15.0,
    )

    out_path = os.path.join(OUT_DIR, "cdi3_3_cafe_archive_and_apartment_interiors.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi3] Rendered Shot 3 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# SHOT 4 — Crisp Roof-Off Isometric Cutaway Exposing ALL 6 Wave 3 Interiors!
# ===========================================================================
def render_shot_4_wave3_floorplan_cutaway(
    scene: bpy.types.Scene,
    cdi3_cut: dict[str, bpy.types.Mesh],
    props_day: dict[str, bpy.types.Mesh],
    mats_day: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> str:
    clear_scene_objects(scene)
    configure_cycles_render(scene, width=1600, height=900, samples=samples, exposure=0.06)
    setup_sky_world(scene, mode="isometric_studio")
    add_sun(scene, "Sun_W3IsometricKey", elev_deg=54.0, azim_deg=-130.0, energy=4.5, color=(1.00, 0.96, 0.90), angle_deg=2.2)

    # Clean dark architectural presentation mat + sunlit honed stone walkable courtyard deck
    add_pbr_ground_plane(scene, "PresentationBase", (0.0, 0.0, -4.4), (320.0, 320.0), mats_day["cdi_terrazzo_dark"])
    add_pbr_ground_plane(scene, "CourtyardPlaza",   (-1.0, 0.0, -0.02), (96.0, 68.0), mats_day["cdi_terrazzo_light"])

    # Inlaid dark basalt central pedestrian promenade + glowing CYAN WALK-NET paths entering EVERY doorway!
    add_pbr_ground_plane(scene, "CourtyardSpine",      (-1.0, 0.0, 0.008), (74.0, 6.2), mats_day["cdi_terrazzo_dark"])
    add_pbr_ground_plane(scene, "CourtyardTrimN",      (-1.0, +3.16, 0.012), (74.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardTrimS",      (-1.0, -3.16, 0.012), (74.0, 0.14), mats_day["cdi_emi_warm"])
    add_pbr_ground_plane(scene, "CourtyardCenterCyan", (-1.0, 0.0, 0.016), (72.0, 0.18), mats_day["cdi3_emi_solar_cyan"])

    # ALL 6 WAVE 3 ENTERABLE MULTI-FLOOR CUTAWAY INTERIORS snapped cleanly around the pedestrian courtyard!
    # North Row (facing -Y into courtyard):
    #   1. NW: 2F Civic Data Archive Library (22x18x11m)      @ (-26.0, +18.0, 0.0) -> Portal at (-26.0, +9.17)
    #   2. NC: 2F Starport Observation Lounge (24x18x10m)     @ (  0.0, +18.0, 0.0) -> Portal at (  0.0, +9.17)
    #   3. NE: 2F Walk-In Apartment Block (18x16x9m, 2 apts!) @ (+24.0, +17.5, 0.0) -> Portal at (+24.0, +9.67)
    # South Row (facing +Y into courtyard, rotated 180 deg):
    #   4. SW: 2F Concord Security Precinct (20x18x9m)        @ (-24.0, -18.0, 0.0) -> Portal at (-24.0, -9.17)
    #   5. SC: 2F Corner Cafe & Bakery (16x14x8m)             @ ( -2.0, -17.5, 0.0) -> Portal at ( -3.2, -10.67)
    #   6. SE: 2F Blackmarket Smuggler Den (18x16x8m)         @ (+20.0, -17.5, 0.0) -> Portal at (+20.6, -9.67)
    place_mesh(scene, cdi3_cut["cdi3_interior_civic_data_archive_library_22m__cutaway"],   "Cut_CivicArchive",  (-26.0, +18.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi3_cut["cdi3_interior_starport_observation_lounge_24m__cutaway"],  "Cut_StarportLounge",(  0.0, +18.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    place_mesh(scene, cdi3_cut["cdi3_interior_walkin_apartment_block_18m__cutaway"],       "Cut_ApartmentBlock",(+24.0, +17.5, 0.0), rot_deg=(0.0, 0.0, 0.0))

    place_mesh(scene, cdi3_cut["cdi3_interior_concord_security_precinct_20m__cutaway"],    "Cut_SecurityHQ",    (-24.0, -18.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi3_cut["cdi3_interior_corner_cafe_bakery_16m__cutaway"],           "Cut_CornerCafe",    ( -2.0, -17.5, 0.0), rot_deg=(0.0, 0.0, 180.0))
    place_mesh(scene, cdi3_cut["cdi3_interior_blackmarket_smuggler_den_18m__cutaway"],     "Cut_BlackmarketDen",(+20.0, -17.5, 0.0), rot_deg=(0.0, 0.0, 180.0))

    # Glowing Cyan Walk-Net Portal Spurs entering EVERY SINGLE ONE of the 6 open doorways!
    north_portals = [(-26.0, +6.2, 8.0), (0.0, +6.2, 8.0), (+24.0, +6.4, 8.4)]
    south_portals = [(-24.0, -6.2, 8.0), (-3.2, -6.6, 8.8), (+20.6, -6.4, 8.4)]
    for px, py, slen in north_portals:
        add_pbr_ground_plane(scene, f"ApronN_{px}", (px, py, 0.011), (3.8, 6.2), mats_day["cdi_terrazzo_dark"])
        add_pbr_ground_plane(scene, f"CyanN_{px}",  (px, py + 0.8, 0.018), (0.18, slen), mats_day["cdi3_emi_solar_cyan"])
    for px, py, slen in south_portals:
        add_pbr_ground_plane(scene, f"ApronS_{px}", (px, py, 0.011), (3.8, 6.2), mats_day["cdi_terrazzo_dark"])
        add_pbr_ground_plane(scene, f"CyanS_{px}",  (px, py - 0.8, 0.018), (0.18, slen), mats_day["cdi3_emi_solar_cyan"])

    # Clean Pedestrian Courtyard Amenities tucked strictly between doorway lanes (ZERO blocked portals!)
    place_mesh(scene, props_day["olive"],     "Cyd_OliveW",  (-13.2, 0.0, 0.0), scale=0.92)
    place_mesh(scene, props_day["olive"],     "Cyd_OliveE",  (+11.8, 0.0, 0.0), scale=0.92)
    place_mesh(scene, props_day["bench"],     "Cyd_BenchW",  (-7.4,  0.0, 0.0), scale=0.96)
    place_mesh(scene, props_day["bench"],     "Cyd_BenchE",  (+5.6,  0.0, 0.0), scale=0.96)
    place_mesh(scene, props_day["wayfinder"], "Cyd_WayW",    (-18.6, 0.0, 0.0), scale=0.96)
    place_mesh(scene, props_day["totem"],     "Cyd_TotemE",  (+16.2, 0.0, 0.0), scale=0.96)

    # Tailored overhead soft fill light cards per cutaway interior so EVERY floor, holding cell, stack & apartment shines!
    add_area_light(scene, "Fill_Archive",    (-26.0, +18.0, 14.5), energy=1800.0, color=(1.00, 0.92, 0.78), size_x=16.0, size_y=14.0)
    add_area_light(scene, "Fill_Lounge",     (  0.0, +18.0, 14.0), energy=1700.0, color=(0.94, 0.96, 1.00), size_x=18.0, size_y=14.0)
    add_area_light(scene, "Fill_Apartments", (+24.0, +17.5, 13.5), energy=1900.0, color=(1.00, 0.93, 0.82), size_x=15.0, size_y=13.0)
    add_area_light(scene, "Fill_Precinct",   (-24.0, -18.0, 13.5), energy=1900.0, color=(0.86, 0.95, 1.00), size_x=16.0, size_y=14.0)
    add_area_light(scene, "Fill_Cafe",       ( -2.0, -17.5, 12.5), energy=1750.0, color=(1.00, 0.90, 0.74), size_x=13.0, size_y=12.0)
    add_area_light(scene, "Fill_Den",        (+20.0, -17.5, 12.5), energy=2200.0, color=(0.96, 0.80, 1.00), size_x=14.0, size_y=12.0)

    # True Orthographic Architectural Isometric Camera framing ALL 6 Wave 3 cutaway interiors & cyan walk-net!
    add_aimed_camera(
        scene, "Cam_W3_Shot4",
        loc=(+20.0, -72.0, 76.0),
        target=(-1.5, +1.0, 0.8),
        ortho=True,
        ortho_scale=93.0,
    )

    out_path = os.path.join(OUT_DIR, "cdi3_4_wave3_floorplan_cutaway_courtyard.jpg")
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview_cdi3] Rendered Shot 4 ({time.time() - t0:.1f}s): {out_path}", flush=True)
    return out_path


# ===========================================================================
# Main CLI Entrypoint
# ===========================================================================
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render all 4 Cycles OptiX visual proof shots for Wave 3 city_diversity_interiors_kit_w3.")
    ap.add_argument("--samples", type=int, default=96, help="Cycles samples per pixel (default: 96)")
    ap.add_argument("--shots", type=str, default="1,2,3,4", help="Comma-separated shot indices to render (default: 1,2,3,4)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene
    t_all = time.time()

    mats_day = cdi3.build_cdi3_materials(twilight=False)
    mats_tw = cdi3.build_cdi3_materials(twilight=True)

    urb_day: dict[str, bpy.types.Mesh] = {}
    props_day: dict[str, bpy.types.Mesh] = {}

    if 1 in want or 3 in want:
        needed_day = list({
            *[s["id"] for s in cdi3.CDI3_CATALOG if s["group"] == "A_diverse_silhouettes_w3"],
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi3_interior_civic_data_archive_library_22m",
            "cdi3_interior_walkin_apartment_block_18m",
        })
        cdi3_day, _ = cdi3.build_cdi3_kit_cache(mats_day, part_ids=needed_day, verbose=False)
        urb_day = urb.build_urban_street_cache(twilight=False)
        props_day = build_dressing_cache_w3(mats_day)
        if 1 in want:
            render_shot_1_six_new_silhouettes(scene, cdi3_day, urb_day, props_day, mats_day, samples=args.samples)
        if 3 in want:
            render_shot_3_cafe_archive_and_transit(scene, cdi3_day, urb_day, props_day, mats_day, samples=args.samples)

    if 2 in want:
        needed_tw = [
            "cdi3_underworld_noodle_alley_block_24m",
            "cdi3_interior_blackmarket_smuggler_den_18m",
            "cdi3_harbor_maritime_guildhouse_28m",
        ]
        cdi3_tw, _ = cdi3.build_cdi3_kit_cache(mats_tw, part_ids=needed_tw, verbose=False)
        render_shot_2_underworld_noodle_alley(scene, cdi3_tw, mats_tw, samples=args.samples)

    if 4 in want:
        if not props_day:
            props_day = build_dressing_cache_w3(mats_day)
        cdi3_cut, _ = cdi3.build_cdi3_kit_cache(
            mats_day,
            part_ids=[s["id"] for s in cdi3.CDI3_CATALOG if s["group"] == "B_walkable_interiors_w3"],
            cutaway_roof=True,
            verbose=False,
        )
        render_shot_4_wave3_floorplan_cutaway(scene, cdi3_cut, props_day, mats_day, samples=args.samples)

    print(f"[preview_cdi3] Completed shots {sorted(want)} in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
