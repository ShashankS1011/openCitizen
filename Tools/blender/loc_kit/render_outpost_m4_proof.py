#!/usr/bin/env python3
"""Track M4 — Architecturally Realistic Outpost Interiors, Flush Vestibules & Universal Physicalized Elevator Proof Renderer.

Renders ALL 7 Track M4 visual proof JPEGs (ALL strictly <= 1400x1000 and < 480 KB) into
`SourceAssets/generated/outpost_integrated_v2/` on AWS NVIDIA L4 Cycles OptiX:

  1. `oi_m4_1_fort_halcyon_flush_threshold_walkin.jpg`
       EXACT same camera angle as M3 `oi_m3_2` proving the floating mid-room doorway is 100% GONE
       and the interior blast door sits razor-flush with the vestibule's real back wall!
  2. `oi_m4_2_military_hangar_to_interior_and_elevator.jpg`
       Eye-level inside Fort Halcyon's Military Ship Hangar looking past the parked Wyvern starfighter
       straight through the wide 6m open Hangar Access Airlock into the lit base corridor, 2F Hangar
       Control Gallery overlook & Control Tower Elevator Lobby!
  3. `oi_m4_3_control_tower_hq_bridge_pov.jpg`
       Dramatic inside-the-Control-Tower-HQ-Bridge POV atop `m45_garrison_control_tower_32m` looking
       past the glowing holographic base war-table, ATC consoles & framed open Control Tower Elevator
       doors/cab straight out the 360-degree panoramic windows over the military base & landing pads below!
  4. `oi_m4_4_monumental_refinery_smelter_hall.jpg`
       Jaw-dropping 2F catwalk POV INSIDE the colossal 36x24x16m Monumental Smelter Hall nested 1-to-1
       inside `rf3_smelter_bastion_96m` (twin 11.5m molten crucibles, overhead pouring ladle gantry crane,
       blazing slag rivers, multi-level yellow catwalks, 3F glass Master Control Balcony & Foundry Elevator!)
  5. `oi_m4_5_cargo_port_loading_dock_to_offices.jpg`
       Eye-level POV INSIDE the walkable 24x16x8m Cargo Port Loading Dock nested 1-to-1 inside
       `cg1_automated_container_vault_44m` looking past staged ISO pods & overhead bridge crane through
       flush blast doors & 1F/2F glass overlooks into Customs, Manifest Control & Freight Elevator!
  6. `oi_m4_6_whole_base_cutaway_with_elevators.jpg`
       Architectural cutaway of `Fort Halcyon` (`m45_garrison_hangar_monolith` + crowned
       `m45_garrison_control_tower_32m` + carrier arm + Wyvern) revealing Ship Hangar -> Flush Vestibule ->
       Base Corridors -> Vertical Control Tower Elevator Shaft (`Z=0..32m` with interactive cab!) ->
       Panoramic Control Tower HQ Bridge all connected 1-to-1!
  7. `oi_m4_sheet_6up.jpg`
       Master 1380x900 (< 440 KB) labeled 3x2 proof contact sheet!

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/render_outpost_m4_proof.py \\
      --sync-out SourceAssets/generated/outpost_integrated_v2 -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_TOOLS_DIR = os.path.dirname(_PARENT_DIR)
for p in (_PARENT_DIR, _TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit import outpost_interior_industrial_kit as oii  # noqa: E402
from loc_kit import outpost_interior_military_kit as oim  # noqa: E402
from loc_kit import preview_outpost_interiors as poi  # noqa: E402
from loc_kit import render_outpost_integrated_proof as m3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from sites import outpost_interiors_composer as composer  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "outpost_integrated_v2")


def place_elevator_cabs(
    scene: bpy.types.Scene,
    layout: dict[str, Any],
    cab_mesh: bpy.types.Mesh,
    *,
    stop_override_idx: int | None = None,
    prefix: str = "ElevCab_",
) -> None:
    """Places the physicalized `oim_elevator_cab_interactive` mesh cleanly from `layout['elevators']`."""
    for ev in layout.get("elevators", []):
        cx, cy, cz = ev["cab_pos"]
        cyaw = float(ev.get("cab_yaw_deg", 0.0))
        stops = ev.get("stops", [])
        if stop_override_idx is not None and stops:
            st = stops[max(0, min(stop_override_idx, len(stops) - 1))]
            cz = float(st["z_m"])
            df = st["door_facing"]
            cyaw = round(math.degrees(math.atan2(df[0], -df[1])) % 360.0, 3)
        poi.place_mesh(scene, cab_mesh, f"{prefix}{ev['shaft_id']}", (cx, cy, cz), (0.0, 0.0, cyaw))


# ===========================================================================
# SHOT 1: Fort Halcyon Flush-Wall Threshold Walk-In (EXACT `oi_m3_2` Camera!)
# ===========================================================================
def render_shot_1_flush_threshold_walkin(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.26)
    m3.tint_world_sky(scene, "M4_Sky_ArdenCrisp", (0.36, 0.50, 0.72), 1.35)
    poi.add_sun(scene, "Sun_Walkin", elev_deg=36.0, azim_deg=-148.0, energy=5.0, color=(1.0, 0.91, 0.78))

    apron_mat = poi.make_studio_backdrop_mat("M4_WalkinConcrete", rgb=(0.24, 0.26, 0.29), roughness=0.80)
    poi.add_box_plane(scene, "WalkinApron", (-15.0, -12.0, -0.20), (160.0, 110.0, 0.40), apron_mat)
    poi.add_box_plane(scene, "ThresholdStrip", (-25.5, -18.5, 0.018), (0.28, 8.2, 0.02), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "HazardLineL",    (-27.1, -18.8, 0.018), (0.22, 7.4, 0.02), mats_oim["oi_mil_hazard_stripe"])
    poi.add_box_plane(scene, "HazardLineR",    (-23.9, -18.8, 0.018), (0.22, 7.4, 0.02), mats_oim["oi_mil_hazard_stripe"])

    # FULL UNMODIFIED Track M4 hollowed exterior GLBs + crowned Control Tower + FULL closed-roof interior!
    m3.import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb", "Ext_Garrison_Full", (0.0, 0.0, 0.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_garrison_control_tower_32m.glb", "Ext_Tower_Full", (-17.5, +9.5, +8.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb", "Ext_Carrier_Full", (+16.0, -20.0, 0.0), 0.0)
    layout = m3.place_interior_layout(scene, "shell_garrison_hangar_monolith", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="Flush_")
    place_elevator_cabs(scene, layout, all_full["oim_elevator_cab_interactive"], stop_override_idx=0, prefix="FlushCab_")

    poi.add_area_light(scene, "VestibuleKey",  (-25.5, -10.5, 3.35), energy=1900.0, color=(1.00, 0.82, 0.50), size_x=4.8, size_y=5.8)
    poi.add_point_light(scene, "PortalWarmL",  (-26.8, -14.8, 2.90), energy=360.0,  color=(1.00, 0.72, 0.32), radius=0.45)
    poi.add_point_light(scene, "PortalWarmR",  (-24.2, -14.8, 2.90), energy=360.0,  color=(1.00, 0.72, 0.32), radius=0.45)
    poi.add_area_light(scene, "BackWallWash",  (-25.5,  -7.2, 2.85), energy=950.0,  color=(0.94, 0.96, 1.00), size_x=4.6, size_y=1.6, rot_deg=(-40.0, 0.0, 0.0))
    poi.add_area_light(scene, "SpineSouthKey", (-25.5,  -2.5, 3.35), energy=1650.0, color=(0.82, 0.94, 1.00), size_x=4.5, size_y=5.5)
    poi.add_area_light(scene, "SpineNorthKey", (-25.5,  +5.5, 3.35), energy=1550.0, color=(0.82, 0.94, 1.00), size_x=4.5, size_y=5.5)
    poi.add_area_light(scene, "CommsBackGlow", (-25.5, +13.5, 3.25), energy=2200.0, color=(0.24, 0.88, 1.00), size_x=5.5, size_y=5.5)
    poi.add_area_light(scene, "FacadeFill",    (-25.5, -24.5, 7.00), energy=1800.0, color=(0.88, 0.94, 1.00), size_x=12.0, size_y=7.0, rot_deg=(48.0, 0.0, 0.0))

    # EXACT camera of M3 `oi_m3_2` proving the floating mid-room doorway is 100% GONE!
    poi.add_aimed_camera(
        scene, "Cam_M4_1_FlushThreshold",
        loc=(-24.85, -24.40, 1.80),
        target=(-25.55, +4.00, 2.25),
        lens_mm=20.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_1_fort_halcyon_flush_threshold_walkin.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 1 Flush Threshold Walk-In ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 2: Military Ship Hangar -> Wide Airlock -> Corridor & Elevator Lobby
# ===========================================================================
def render_shot_2_hangar_to_interior_and_elevator(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.28)
    m3.tint_world_sky(scene, "M4_Sky_HangarDay", (0.38, 0.52, 0.72), 1.35)
    poi.add_sun(scene, "Sun_Hangar", elev_deg=34.0, azim_deg=-152.0, energy=5.2, color=(1.0, 0.92, 0.80))

    apron_mat = poi.make_studio_backdrop_mat("M4_HangarApron", rgb=(0.23, 0.25, 0.28), roughness=0.80)
    poi.add_box_plane(scene, "HangarFloorApron", (0.0, -10.0, -0.20), (180.0, 140.0, 0.40), apron_mat)
    # Glowing hangar deck taxi/personnel walk-strip leading straight from parked ship into the 6m Hangar Access Airlock!
    poi.add_box_plane(scene, "HangarWalkCyan", (+9.5, -2.5, 0.018), (14.0, 0.30, 0.02), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "HangarWalkHaz1", (+9.5, -5.2, 0.018), (13.2, 0.22, 0.02), mats_oim["oi_mil_hazard_stripe"])
    poi.add_box_plane(scene, "HangarWalkHaz2", (+9.5, +0.2, 0.018), (13.2, 0.22, 0.02), mats_oim["oi_mil_hazard_stripe"])

    m3.import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb", "Ext_Garrison_Hangar", (0.0, 0.0, 0.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_garrison_control_tower_32m.glb", "Ext_Tower_Hangar", (-17.5, +9.5, +8.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb", "Ext_Carrier_Hangar", (+16.0, -20.0, 0.0), 0.0)
    # Park sleek Wyvern V4.5 cleanly in the LEFT foreground of the Ship Hangar Deck framing the wide 6m airlock sightline!
    m3.place_clean_wyvern(scene, loc=(+11.2, -12.6, 0.02), yaw_deg=32.0, scale=0.56)

    layout = m3.place_interior_layout(scene, "shell_garrison_hangar_monolith", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="Hangar_")
    place_elevator_cabs(scene, layout, all_full["oim_elevator_cab_interactive"], stop_override_idx=0, prefix="HangarCab_")

    # Lighting hierarchy: cool daylight hangar + warm golden airlock threshold + cool cyan 2F Hangar Control Gallery
    # + unmistakable bright cyan Control Tower Elevator Lobby glow shining down the spine!
    poi.add_area_light(scene, "HangarBayHigh",    (+15.0, -6.0, 12.0), energy=11000.0, color=(0.94, 0.96, 1.00), size_x=16.0, size_y=18.0)
    poi.add_area_light(scene, "WyvernRim",        (+11.5, -12.0,  7.0), energy=4200.0,  color=(1.00, 0.92, 0.78), size_x=9.0,  size_y=9.0)
    poi.add_area_light(scene, "AirlockAmber",     ( -1.5, -2.5,  3.35), energy=2400.0, color=(1.00, 0.80, 0.44), size_x=5.0,  size_y=6.0)
    poi.add_area_light(scene, "Gallery2FCyan",    ( -1.5, -2.5,  7.15), energy=3200.0, color=(0.28, 0.90, 1.00), size_x=5.0,  size_y=8.0)
    poi.add_area_light(scene, "CorrLinkLight",    ( -9.5, -2.5,  3.35), energy=2100.0, color=(0.86, 0.95, 1.00), size_x=5.5,  size_y=4.5)
    poi.add_area_light(scene, "CenterJuncLight",  (-17.5, -2.5,  3.35), energy=2400.0, color=(0.38, 0.92, 1.00), size_x=5.5,  size_y=5.5)
    poi.add_area_light(scene, "ElevLobbyBeacon",  (-17.5, +5.5,  3.35), energy=3200.0, color=(0.20, 0.92, 1.00), size_x=5.5,  size_y=5.5)
    poi.add_point_light(scene, "ElevCabGlow",     (-17.5, +11.2, 2.50), energy=1100.0, color=(1.00, 0.84, 0.46), radius=0.55)
    poi.add_area_light(scene, "WestSpineGlow",    (-25.5, -2.5,  3.35), energy=1800.0, color=(1.00, 0.80, 0.48), size_x=5.0,  size_y=5.0)

    # Eye-level POV standing on the Ship Hangar Deck looking past the parked Wyvern (left foreground) straight through
    # the wide 6m Hangar Access Airlock + beneath the glowing 2F Hangar Control Gallery right down the lit military corridor!
    poi.add_aimed_camera(
        scene, "Cam_M4_2_HangarToInterior",
        loc=(+19.8, -11.2, 2.35),
        target=(-6.5, -2.0, 2.65),
        lens_mm=18.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_2_military_hangar_to_interior_and_elevator.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 2 Hangar->Interior & Elevator ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 3: Panoramic Control Tower HQ Bridge POV (Atop Real Control Tower!)
# ===========================================================================
def render_shot_3_control_tower_hq_bridge_pov(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.22)

    # Rich sunlit Fort Halcyon military base & alpine valley sprawling outside the 360° panoramic bridge windows!
    m3.tint_world_sky(scene, "M4_Sky_TowerHQ", (0.42, 0.62, 0.88), 1.65)
    poi.add_sun(scene, "Sun_TowerHQ", elev_deg=34.0, azim_deg=-65.0, energy=5.8, color=(1.0, 0.92, 0.78))

    earth_mat = poi.make_studio_backdrop_mat("M4_AlpineValley", rgb=(0.16, 0.24, 0.16), roughness=0.92)
    rock_mat  = poi.make_studio_backdrop_mat("M4_AlpineRidge",  rgb=(0.24, 0.27, 0.30), roughness=0.88)
    apron_mat = poi.make_studio_backdrop_mat("M4_BaseApron",    rgb=(0.26, 0.28, 0.31), roughness=0.80)
    poi.add_box_plane(scene, "ValleyFloor",    (+110.0,  +10.0, -0.80), (960.0, 760.0, 0.60), earth_mat)
    poi.add_box_plane(scene, "BaseConcrete",   ( +45.0,  +10.0, -0.25), (260.0, 220.0, 0.45), apron_mat)
    # Stepped East Upper Command & Flight Terrace (matches Fort Halcyon's real terraced alpine ridge!)
    poi.add_box_plane(scene, "EastTerracePad", (+115.0,  +18.0,  4.80), (110.0, 120.0, 9.60), apron_mat)
    # Distant stepped alpine massif peaks framing the sunlit East horizon cleanly against bright blue sky!
    for rx, ry, rz, sx, sy, sz_m in (
        (+340.0, -140.0, 22.0, 140.0, 170.0, 52.0),
        (+380.0,  +35.0, 26.0, 150.0, 180.0, 62.0),
        (+350.0, +200.0, 24.0, 140.0, 160.0, 56.0),
    ):
        poi.add_box_plane(scene, f"AlpinePeak_{int(ry)}", (rx, ry, rz), (sx, sy, sz_m), rock_mat)

    # Full Fort Halcyon Exterior Shell + Crowned Control Tower + Carrier Arm + Stepped East Flight Line + Ships!
    m3.import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb",   "HQ_Garrison", (0.0, 0.0, 0.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_garrison_control_tower_32m.glb", "HQ_Tower32",  (-17.5, +9.5, +8.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb","HQ_Carrier",  (+16.0, -20.0, 0.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb","HQ_EastDeck", (+62.0, +16.0, 9.6), -90.0)
    m3.import_glb(scene, "military_v4_5/m45_squadron_hangar_34m.glb",        "HQ_SqHangarE",(+140.0, +42.0, 9.6), -90.0)
    m3.import_glb(scene, "military_v4_5/m45_outpost_command_bunker.glb",     "HQ_BunkerE",  (+128.0, -18.0, 9.6), -90.0)
    # Parked Wyvern starfighters on the sunlit East Flight Deck + 1 Wyvern inbound on dramatic glide path right outside the windows!
    m3.place_clean_wyvern(scene, loc=(+108.0, +16.0, 9.62), yaw_deg=-90.0, scale=0.88)
    m3.place_clean_wyvern(scene, loc=(+132.0, +10.0, 9.62), yaw_deg=-72.0, scale=0.86)
    m3.place_clean_wyvern(scene, loc=( +54.0, +10.0, 27.5), yaw_deg=-108.0, scale=0.86)

    # Reduce grazing glass reflection inside Control Tower HQ Bridge so the panoramic exterior view is razor-clear!
    glass_mat = mats_oim.get("oi_glass_armored")
    if glass_mat and glass_mat.use_nodes:
        for nd in glass_mat.node_tree.nodes:
            if nd.type == "MAP_RANGE":
                nd.inputs["To Max"].default_value = 0.04

    # Full closed-roof Interior including the crowning `oim_control_tower_hq_bridge_16m` at (-17.5, +9.5, 32.0)!
    # Park the Interactive Elevator Cab RIGHT AT TOP FLOOR `L5 TOWER HQ` (stop_override_idx=2 -> Z=32.0 m!)
    layout = m3.place_interior_layout(scene, "shell_garrison_hangar_monolith", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="HQInt_")
    place_elevator_cabs(scene, layout, all_full["oim_elevator_cab_interactive"], stop_override_idx=2, prefix="HQCab_")

    # Crisp tactical Bridge HQ interior lighting (warm cab glow inside open elevator doors + cyan holo-table + console fill!)
    poi.add_area_light(scene, "BridgeKey",      (-17.5, +7.2, 36.15), energy=960.0, color=(0.84, 0.94, 1.00), size_x=7.5, size_y=5.5)
    poi.add_point_light(scene, "HoloTableGlow", (-17.5, +7.35, 33.65), energy=520.0, color=(0.18, 0.88, 1.00), radius=0.65)
    poi.add_point_light(scene, "ElevCabTopKey", (-17.5, +11.4, 34.45), energy=820.0, color=(1.00, 0.84, 0.48), radius=0.45)
    poi.add_area_light(scene, "ElevDoorRim",    (-17.5,  +9.2, 35.10), energy=540.0, color=(0.30, 0.90, 1.00), size_x=3.0, size_y=1.2)
    poi.add_area_light(scene, "ConsoleFillW",   (-21.8,  +6.5, 34.80), energy=360.0, color=(1.00, 0.84, 0.58), size_x=2.8, size_y=2.8)
    poi.add_area_light(scene, "ConsoleFillE",   (-13.2,  +6.5, 34.80), energy=360.0, color=(0.76, 0.92, 1.00), size_x=2.8, size_y=2.8)

    # SW Bridge POV standing IN FRONT of the Elevator Core looking ENE past the open Control Tower Elevator Doors + Parked Cab (left),
    # Central Holographic Base War-Table (center foreground), and East ATC Consoles straight out the WIDE-OPEN panoramic windows
    # across Fort Halcyon's Hangar Monolith, East Carrier Flight Deck, Parked & Inbound Wyverns, and Sunlit Alpine Sky!
    poi.add_aimed_camera(
        scene, "Cam_M4_3_TowerHQBridge",
        loc=(-22.10, +6.35, 34.35),
        target=(+28.0, +14.5, 27.5),
        lens_mm=17.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_3_control_tower_hq_bridge_pov.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 3 Control Tower HQ Bridge POV ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 4: Monumental 36x24x16m Refinery Smelter Hall (Inside `rf3_smelter_bastion_96m`!)
# ===========================================================================
def render_shot_4_monumental_refinery_smelter_hall(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oii: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.22)
    m3.tint_world_sky(scene, "M4_Sky_SmelterDusk", (0.62, 0.36, 0.18), 1.20)
    poi.add_sun(scene, "Sun_SmelterMouth", elev_deg=26.0, azim_deg=-155.0, energy=4.5, color=(1.0, 0.84, 0.58))

    sand_mat = poi.make_studio_backdrop_mat("M4_SmelterApron", rgb=(0.24, 0.21, 0.18), roughness=0.86)
    poi.add_box_plane(scene, "SmelterApron", (0.0, -10.0, -0.22), (160.0, 120.0, 0.44), sand_mat)

    # FULL unmodified cavern-hollowed `rf3_smelter_bastion_96m` wrapping the colossal 36x24x16m Smelter Hall!
    m3.import_glb(scene, "refinery_v3/rf3_smelter_bastion_96m.glb", "Ext_SmelterBastion", (0.0, 0.0, 0.0), 0.0)
    layout = m3.place_interior_layout(scene, "shell_refinery_smelter_bastion", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="Smelt_")
    place_elevator_cabs(scene, layout, all_full["oim_elevator_cab_interactive"], stop_override_idx=0, prefix="SmeltCab_")

    # Dramatic industrial foundry lighting: intense blazing magma under-glow from twin crucibles & central pouring stream,
    # contrasting with cool crisp cyan-white overhead steel-vault fill & 3F Master Control Bridge glass booth!
    poi.add_area_light(scene, "LavaGlow_W",    (-9.6,  +4.6, 2.2), energy=8200.0, color=(1.00, 0.36, 0.04), size_x=5.6, size_y=12.0, rot_deg=(180.0, 0.0, 0.0))
    poi.add_area_light(scene, "LavaGlow_E",    (+9.6,  +4.6, 2.2), energy=8200.0, color=(1.00, 0.36, 0.04), size_x=5.6, size_y=12.0, rot_deg=(180.0, 0.0, 0.0))
    poi.add_point_light(scene, "PourLadleCore",( 0.6,  +6.2, 6.2), energy=4800.0, color=(1.00, 0.56, 0.10), radius=1.2)
    poi.add_point_light(scene, "IngotPitGlow", ( 0.0,  +6.2, 1.8), energy=4200.0, color=(1.00, 0.42, 0.06), radius=1.1)
    poi.add_area_light(scene, "VaultHigh_W",   (-8.5,  +2.0, 14.2), energy=5200.0, color=(0.74, 0.86, 1.00), size_x=10.0, size_y=16.0)
    poi.add_area_light(scene, "VaultHigh_E",   (+8.5,  +2.0, 14.2), energy=5200.0, color=(0.74, 0.86, 1.00), size_x=10.0, size_y=16.0)
    poi.add_area_light(scene, "MasterCtrl3F",  (-2.0, +11.6, 10.6), energy=2200.0, color=(0.30, 0.90, 1.00), size_x=6.8,  size_y=3.0)
    poi.add_area_light(scene, "CatwalkRimSW",  (-12.5, -5.5,  8.5), energy=1800.0, color=(1.00, 0.78, 0.44), size_x=6.0,  size_y=4.0)
    poi.add_area_light(scene, "FoundryElev1F", (+6.0, +16.2,  3.2), energy=1400.0, color=(1.00, 0.76, 0.32), size_x=3.5,  size_y=3.5)
    poi.add_area_light(scene, "FoundryElev2F", (+6.0, +16.2,  7.2), energy=1400.0, color=(1.00, 0.76, 0.32), size_x=3.5,  size_y=3.5)

    # Standing on the South-West 2F Grated Catwalk Gallery looking diagonally across the colossal 36x24x16m Smelter Cavern!
    poi.add_aimed_camera(
        scene, "Cam_M4_4_MonumentalSmelter",
        loc=(-14.2, -5.6, 5.85),
        target=(+3.2, +6.8, 5.60),
        lens_mm=17.5,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_4_monumental_refinery_smelter_hall.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 4 Monumental Refinery Smelter Hall ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 5: Cargo Port Loading Dock -> Flush Blast Doors & Glass Offices + Freight Lift
# ===========================================================================
def render_shot_5_cargo_port_loading_dock(
    scene: bpy.types.Scene,
    all_full: dict[str, bpy.types.Mesh],
    mats_oii: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1344, height=768, samples=samples, exposure=0.40)
    m3.tint_world_sky(scene, "M4_Sky_CargoPort", (0.42, 0.56, 0.74), 1.40)
    poi.add_sun(scene, "Sun_CargoPort", elev_deg=34.0, azim_deg=-150.0, energy=5.2, color=(1.0, 0.92, 0.80))

    apron_mat = poi.make_studio_backdrop_mat("M4_CargoApron", rgb=(0.24, 0.26, 0.28), roughness=0.82)
    poi.add_box_plane(scene, "CargoApron", (0.0, -10.0, -0.20), (140.0, 120.0, 0.40), apron_mat)

    # FULL unmodified hollowed `cg1_automated_container_vault_44m` wrapping `shell_cargo_port_hub`!
    m3.import_glb(scene, "cargo_hub_v1/cg1_automated_container_vault_44m.glb", "Ext_CargoVault44", (0.0, 0.0, 0.0), 0.0)
    layout = m3.place_interior_layout(scene, "shell_cargo_port_hub", all_full, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=False, prefix="Cargo_")
    place_elevator_cabs(scene, layout, all_full["oim_elevator_cab_interactive"], stop_override_idx=0, prefix="CargoCab_")

    # Bright crisp high-bay freight hangar lighting BELOW the crane beams + brightly lit interior offices shining through glass!
    poi.add_area_light(scene, "CargoHighBayW",   (-5.5, -2.5, 6.20), energy=3600.0, color=(0.94, 0.96, 1.00), size_x=8.5,  size_y=8.5)
    poi.add_area_light(scene, "CargoHighBayE",   (+4.5, -2.5, 6.20), energy=3400.0, color=(1.00, 0.90, 0.74), size_x=8.5,  size_y=8.5)
    poi.add_area_light(scene, "CargoHighBayS",   (+1.0, -6.5, 6.10), energy=2600.0, color=(0.88, 0.95, 1.00), size_x=10.0, size_y=4.5)
    poi.add_area_light(scene, "CargoCraneUp",    ( 0.0, -1.0, 4.20), energy=1600.0, color=(1.00, 0.88, 0.68), size_x=10.0, size_y=8.0, rot_deg=(180.0, 0.0, 0.0))
    poi.add_area_light(scene, "Customs1F_W",     (-15.5, -1.0, 3.35), energy=3400.0, color=(0.76, 0.95, 1.00), size_x=5.5,  size_y=7.5)
    poi.add_area_light(scene, "Manifest2F_W",    (-15.5, -1.0, 7.35), energy=3600.0, color=(0.28, 0.92, 1.00), size_x=5.5,  size_y=7.5)
    poi.add_area_light(scene, "Dispatch1F_E",    (+15.5, -1.0, 3.35), energy=2400.0, color=(1.00, 0.80, 0.44), size_x=5.5,  size_y=7.5)
    poi.add_area_light(scene, "CrewLounge2F_E",  (+15.5, -1.0, 7.35), energy=2400.0, color=(1.00, 0.86, 0.60), size_x=5.5,  size_y=7.5)
    poi.add_area_light(scene, "OverlookPod2F",   (-5.5,  +4.2, 6.55), energy=1900.0, color=(0.30, 0.92, 1.00), size_x=3.4,  size_y=2.0)
    poi.add_area_light(scene, "FreightLift1F",   ( 0.0,  +7.2, 3.25), energy=2200.0, color=(0.24, 0.90, 1.00), size_x=3.2,  size_y=2.4)
    poi.add_area_light(scene, "FreightLift2F",   ( 0.0,  +7.2, 7.25), energy=2000.0, color=(0.24, 0.90, 1.00), size_x=3.2,  size_y=2.4)
    poi.add_point_light(scene, "FreightCabGlow", ( 0.0,  +8.8, 2.55), energy=1050.0, color=(1.00, 0.84, 0.48), radius=0.45)

    # Wide eye-level POV inside the Cargo Loading Bay framing 1F Flush Customs Door, 2F Manifest Control Glass Overlook,
    # 2F Cantilevered Cargo-Master Booth, Overhead Bridge Crane, AND 1F+2F Physicalized Freight Elevator!
    poi.add_aimed_camera(
        scene, "Cam_M4_5_CargoPortBay",
        loc=(+6.8, -7.6, 2.40),
        target=(-5.8, +2.6, 2.75),
        lens_mm=18.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_5_cargo_port_loading_dock_to_offices.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 5 Cargo Port Loading Dock->Offices ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 6: Whole-Base Cutaway With Vertical Control Tower Elevator & HQ Bridge!
# ===========================================================================
def render_shot_6_whole_base_cutaway_with_elevators(
    scene: bpy.types.Scene,
    all_cut: dict[str, bpy.types.Mesh],
    all_full: dict[str, bpy.types.Mesh],
    mats_oim: dict[str, bpy.types.Material],
    *,
    samples: int,
) -> tuple[str, np.ndarray, int]:
    poi.clear_scene_objects(scene)
    m3.configure_m3_cycles(scene, width=1360, height=880, samples=samples, exposure=0.25)
    m3.tint_world_sky(scene, "M4_Sky_Cutaway", (0.36, 0.50, 0.70), 1.40)
    poi.add_sun(scene, "Sun_CutKey", elev_deg=44.0, azim_deg=-132.0, energy=5.2, color=(1.0, 0.94, 0.84))
    poi.add_sun(scene, "Sun_CutRim", elev_deg=36.0, azim_deg=+54.0,  energy=1.9, color=(0.74, 0.88, 1.00))

    apron_mat = poi.make_studio_backdrop_mat("M4_CutConcrete", rgb=(0.24, 0.26, 0.29), roughness=0.84)
    earth_mat = poi.make_studio_backdrop_mat("M4_CutAlpine",   rgb=(0.15, 0.19, 0.15), roughness=0.92)
    poi.add_box_plane(scene, "GroundEarth", (-10.0, +4.0, -0.55), (380.0, 320.0, 0.40), earth_mat)
    poi.add_box_plane(scene, "FortApron",   (-10.0, -6.0, -0.22), (132.0,  72.0, 0.44), apron_mat)

    _, gar_meshes = m3.import_glb(scene, "military_v4_5/m45_garrison_hangar_monolith.glb",   "Cut_Garrison", (0.0, 0.0, 0.0), 0.0)
    _, twr_meshes = m3.import_glb(scene, "military_v4_5/m45_garrison_control_tower_32m.glb", "Cut_Tower32",  (-17.5, +9.5, +8.0), 0.0)
    m3.import_glb(scene, "military_v4_5/m45_single_wide_carrier_arm_84m.glb",                "Cut_Carrier",  (+16.0, -20.0, 0.0), 0.0)
    m3.place_clean_wyvern(scene, loc=(+16.5, -16.0, 0.02), yaw_deg=176.0, scale=0.72)
    _, bnk_meshes = m3.import_glb(scene, "military_v4_5/m45_outpost_command_bunker.glb",     "Cut_Bunker",   (-54.0, -4.0, 0.0), 0.0)

    # Architectural cutaway boxes:
    # 1. Garrison Hangar Monolith: peels roof & front cheek above 2F corridors/gallery while keeping outer armor + Hangar Maw intact!
    m3.apply_shader_cutaway_boxes(
        gar_meshes,
        [
            (-40.2, -13.5, 8.12, -3.4, +17.2, 24.0),
            (-4.2,   -9.8, 8.12, +2.65, +5.0, 24.0),
            (-40.2, -17.5, 4.35, -3.4, -13.4, 24.0),
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="m4_gar_cut",
    )
    # 2. Crowned Control Tower (`-17.5, +9.5, +8.0`): razor-sharp front-south cutaway slice exposing the ENTIRE
    #    vertical elevator shaft (`Z=8..32m`) + open top roof slice revealing the panoramic Control Tower HQ Bridge (`Z=32..36.6m`)!
    m3.apply_shader_cutaway_boxes(
        twr_meshes,
        [
            (-26.0,  -2.0,  8.20, -14.2, +11.4, 32.10),  # Peel SW quadrant of tower trunk exposing vertical elevator shaft!
            (-26.5,  +1.0, 36.60,  -8.5, +18.0, 46.00),  # Peel top radar cap roof exposing panoramic Control Tower HQ Bridge!
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="m4_twr_cut",
    )
    m3.apply_shader_cutaway_boxes(
        bnk_meshes,
        [
            (-62.5, -13.5, 7.95, -45.5, +4.0, 22.0),
            (-62.5, -14.5, 4.35, -45.5, -10.8, 22.0),
        ],
        poche_rgb=(0.20, 0.23, 0.27),
        tag="m4_bnk_cut",
    )

    layout = m3.place_interior_layout(scene, "shell_garrison_hangar_monolith", all_cut, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="CutGar_")
    m3.place_interior_layout(scene, "shell_outpost_command_bunker", all_cut, origin=(-54.0, -4.0, 0.0), yaw_deg=0.0, cutaway=True, prefix="CutBnk_")

    # Also apply matching front-south cutaway slice to the vertical elevator riser shaft segments (`Z=8..32m`)
    # so the glowing vertical elevator rails + moving interactive cab (`Z=16.0m` mid-ride!) shine unmistakably!
    riser_objs = [o for o in scene.objects if o.type == "MESH" and "ControlTower_Shaft_" in o.name]
    m3.apply_shader_cutaway_boxes(
        riser_objs,
        [(-20.0, +8.5, 8.20, -15.0, +11.4, 31.90)],
        poche_rgb=(0.22, 0.26, 0.30),
        tag="m4_shaft_cut",
    )
    # Place TWO visual elevator cabs to illustrate the live physicalized travel envelope:
    # Primary cab parked mid-ascent at Z=16.0m inside the cutaway shaft + glowing cyan vertical shaft path line!
    poi.place_mesh(scene, all_full["oim_elevator_cab_interactive"], "CutCab_MidRide", (-17.5, +11.5, 16.0), (0.0, 0.0, 0.0))
    poi.add_box_plane(scene, "ElevPathBeam", (-17.5, +10.2, 16.0), (0.22, 0.22, 32.0), mats_oim["oi_emi_cyan"])

    # Glowing 3D BFS path strips on apron & hangar deck showing 1-to-1 unified connectivity!
    poi.add_box_plane(scene, "Walk_DoorA", (-25.5, -19.0, 0.04), (0.35, 9.2, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "Walk_DoorB", (+9.2,   -2.5, 0.04), (13.6, 0.35, 0.03), mats_oim["oi_emi_cyan"])
    poi.add_box_plane(scene, "Walk_Bnk",   (-54.0, -14.0, 0.04), (0.35, 5.2, 0.03), mats_oim["oi_emi_cyan"])

    for name, loc, col, en in (
        ("C_AirlockA",  (-25.5, -10.5,  6.2), (1.00, 0.80, 0.46), 3400.0),
        ("C_HangarAir", ( -1.5,  -2.5,  6.2), (1.00, 0.80, 0.46), 3400.0),
        ("C_Spine1F",   (-17.5,  -2.5,  6.4), (0.86, 0.94, 1.00), 2800.0),
        ("C_Armory",    (-33.5,  +5.5,  6.8), (1.00, 0.82, 0.50), 2800.0),
        ("C_Gallery2F", ( -1.5,  -2.5, 10.6), (0.32, 0.90, 1.00), 3400.0),
        ("C_Barracks",  (-25.5,  -2.5, 10.6), (1.00, 0.86, 0.62), 3000.0),
        ("C_HangarBay", (+16.5, -14.0, 11.5), (0.94, 0.96, 1.00), 8200.0),
        ("C_ShaftGlow", (-17.5,  +8.5, 19.0), (0.24, 0.90, 1.00), 5800.0),
        ("C_TowerHQ",   (-17.5,  +8.5, 40.5), (0.26, 0.90, 1.00), 6800.0),
        ("C_Bunker2F",  (-54.0,  -7.6, 10.4), (0.35, 0.90, 1.00), 2800.0),
    ):
        poi.add_area_light(scene, name, loc, energy=en, color=col, size_x=9.5, size_y=9.5)

    poi.add_aimed_camera(
        scene, "Cam_M4_6_WholeBaseCutaway",
        loc=(-52.0, -86.0, 56.0),
        target=(-12.0, +4.0, 14.5),
        lens_mm=28.0,
    )

    t0 = time.time()
    rgb = poi.render_to_u8(scene)
    out_path = os.path.join(OUT_DIR, "oi_m4_6_whole_base_cutaway_with_elevators.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, rgb, max_kb=440)
    print(f"[m4_proof] Shot 6 Whole-Base Cutaway + Elevators ({time.time()-t0:.1f}s, {sz//1024} KB): {out_path}", flush=True)
    return out_path, rgb, sz


# ===========================================================================
# SHOT 7: Master 3x2 Labeled Contact Sheet (`oi_m4_sheet_6up.jpg`, 1380x900, < 440 KB)
# ===========================================================================
def build_m4_sheet_6up(shot_rgbs: list[tuple[str, np.ndarray]]) -> tuple[str, int]:
    W, H = 1380, 900
    hdr_h = 44
    pad = 10
    cols, rows = 3, 2
    cell_w = (W - pad * (cols + 1)) // cols
    cell_h = (H - hdr_h - pad * (rows + 1)) // rows
    cap_h = 26

    canvas = np.full((H, W, 3), (12, 16, 22), dtype=np.uint8)
    poi.draw_rect(canvas, 0, 0, W, hdr_h, (18, 24, 34))
    poi.draw_rect(canvas, 0, hdr_h - 2, W, hdr_h, (62, 198, 245))
    poi.draw_text(
        canvas,
        "SPACEGAME TRACK M4: FLUSH VESTIBULES + WHOLE-BUILDING INTERIORS + UNIVERSAL ELEVATORS",
        14, 15, scale=2, col=(238, 244, 250),
    )

    accent_cols = [
        (62, 224, 175), (62, 198, 245), (96, 178, 255),
        (250, 128, 42), (245, 178, 56), (112, 226, 255),
    ]
    for idx, (label, rgb) in enumerate(shot_rgbs[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        img_h = cell_h - cap_h
        resized = poi.resize_rgb_bilinear(rgb, cell_w, img_h)
        canvas[y0 : y0 + img_h, x0 : x0 + cell_w] = resized
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + cell_w, y0 + cell_h, (20, 26, 36))
        poi.draw_rect(canvas, x0, y0 + img_h, x0 + 6, y0 + cell_h, accent_cols[idx])
        poi.draw_text(canvas, label[:46], x0 + 12, y0 + img_h + 7, scale=1, col=(236, 242, 248))

    out_path = os.path.join(OUT_DIR, "oi_m4_sheet_6up.jpg")
    sz = poi.save_rgb_jpeg_under_kb(out_path, canvas, max_kb=430)
    print(f"[m4_proof] Built Master 6-Up Sheet ({W}x{H}, {sz//1024} KB): {out_path}", flush=True)
    return out_path, sz


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render Track M4 Flush Vestibule, Whole-Building Interiors & Elevator Proof Gallery.")
    ap.add_argument("--samples", type=int, default=64, help="Cycles OptiX samples per shot (default: 64)")
    ap.add_argument("--shots", type=str, default="1,2,3,4,5,6,7", help="Comma-separated shot indices (1..7)")
    args = ap.parse_args(argv)
    want = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    mats_oim = oim.build_oim_materials(theme="military_fortress")
    mats_oii = oii.build_oii_materials(theme="foundry_refinery")

    all_full: dict[str, bpy.types.Mesh] = {}
    all_cut: dict[str, bpy.types.Mesh] = {}

    if want & {1, 2, 3, 4, 5, 6}:
        m_full, _ = oim.build_oim_kit_cache(mats_oim, cutaway_roof=False, verbose=False)
        all_full.update(m_full)
    if want & {4, 5}:
        i_full, _ = oii.build_oii_kit_cache(mats_oii, cutaway_roof=False, verbose=False)
        all_full.update(i_full)
    if 6 in want:
        m_cut, _ = oim.build_oim_kit_cache(mats_oim, cutaway_roof=True, verbose=False)
        all_cut.update(m_cut)

    rendered: dict[str, dict[str, Any]] = {}
    shot_rgbs: list[tuple[str, np.ndarray]] = []

    def _rec(key: str, label: str, res: tuple[str, np.ndarray, int]) -> None:
        p, rgb, sz = res
        rendered[key] = {
            "path": os.path.relpath(p, PROJECT).replace(os.sep, "/"),
            "size_kb": round(sz / 1024, 1),
            "shape": [int(rgb.shape[1]), int(rgb.shape[0])],
        }
        shot_rgbs.append((label, rgb))

    if 1 in want:
        _rec("shot1", "1. FLUSH VESTIBULE WALK-IN (M3 FIX)",
             render_shot_1_flush_threshold_walkin(scene, all_full, mats_oim, samples=args.samples))
    if 2 in want:
        _rec("shot2", "2. HANGAR DECK -> AIRLOCK & ELEVATOR",
             render_shot_2_hangar_to_interior_and_elevator(scene, all_full, mats_oim, samples=args.samples))
    if 3 in want:
        _rec("shot3", "3. CONTROL TOWER HQ BRIDGE 360 POV",
             render_shot_3_control_tower_hq_bridge_pov(scene, all_full, mats_oim, samples=args.samples))
    if 4 in want:
        _rec("shot4", "4. MONUMENTAL 16M SMELTER HALL",
             render_shot_4_monumental_refinery_smelter_hall(scene, all_full, mats_oii, samples=args.samples))
    if 5 in want:
        _rec("shot5", "5. CARGO LOADING DOCK -> OFFICES",
             render_shot_5_cargo_port_loading_dock(scene, all_full, mats_oii, samples=args.samples))
    if 6 in want:
        _rec("shot6", "6. WHOLE-BASE + TOWER LIFT CUTAWAY",
             render_shot_6_whole_base_cutaway_with_elevators(scene, all_cut, all_full, mats_oim, samples=args.samples))

    if 7 in want:
        shot_specs = [
            ("shot1", "1. FLUSH VESTIBULE WALK-IN (M3 FIX)",  "oi_m4_1_fort_halcyon_flush_threshold_walkin.jpg"),
            ("shot2", "2. HANGAR DECK -> AIRLOCK & ELEVATOR", "oi_m4_2_military_hangar_to_interior_and_elevator.jpg"),
            ("shot3", "3. CONTROL TOWER HQ BRIDGE 360 POV",   "oi_m4_3_control_tower_hq_bridge_pov.jpg"),
            ("shot4", "4. MONUMENTAL 16M SMELTER HALL",       "oi_m4_4_monumental_refinery_smelter_hall.jpg"),
            ("shot5", "5. CARGO LOADING DOCK -> OFFICES",     "oi_m4_5_cargo_port_loading_dock_to_offices.jpg"),
            ("shot6", "6. WHOLE-BASE + TOWER LIFT CUTAWAY",   "oi_m4_6_whole_base_cutaway_with_elevators.jpg"),
        ]
        by_key = {lbl: rgb for lbl, rgb in shot_rgbs}
        sheet_inputs: list[tuple[str, np.ndarray]] = []
        for _k, lbl, fname in shot_specs:
            if lbl in by_key:
                sheet_inputs.append((lbl, by_key[lbl]))
            else:
                fpath = os.path.join(OUT_DIR, fname)
                if os.path.exists(fpath):
                    img = bpy.data.images.load(fpath, check_existing=False)
                    w, h = img.size[0], img.size[1]
                    pix = np.empty(w * h * 4, dtype=np.float32)
                    img.pixels.foreach_get(pix)
                    bpy.data.images.remove(img)
                    rgb_lin = np.clip(pix.reshape((h, w, 4))[::-1, :, :3], 0.0, 1.0)
                    rgb_srgb = np.where(
                        rgb_lin <= 0.0031308,
                        rgb_lin * 12.92,
                        1.055 * np.power(np.maximum(rgb_lin, 0.0031308), 1.0 / 2.4) - 0.055,
                    )
                    sheet_inputs.append((lbl, np.clip(rgb_srgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)))
        if len(sheet_inputs) == 6:
            p7, sz7 = build_m4_sheet_6up(sheet_inputs)
            rendered["sheet_6up"] = {
                "path": os.path.relpath(p7, PROJECT).replace(os.sep, "/"),
                "size_kb": round(sz7 / 1024, 1),
                "shape": [1380, 900],
            }

    rep_path = os.path.join(OUT_DIR, "outpost_integrated_v2_render_report.json")
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump({"renders": rendered, "elapsed_sec": round(time.time() - t_all, 1)}, fh, indent=2)
    print(f"[m4_proof] ALL DONE in {time.time()-t_all:.1f}s! Report: {rep_path}", flush=True)


if __name__ == "__main__":
    main()
