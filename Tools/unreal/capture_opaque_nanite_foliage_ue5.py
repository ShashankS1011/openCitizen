#!/usr/bin/env python3
"""Live UE 5.8 Vulkan SM6 Headless Showcase Capture for All 9 Converted 100% Opaque Nanite Megascans Plants.

Spawns all 9 converted 100% BLEND_Opaque contoured Nanite plant assets under crisp movable daylight
(DirectionalLight + SkyLight + SkyAtmosphere + unbound PostProcessVolume + matte forest-loam ground)
and renders 4 high-resolution 1280x720 SceneCapture2D LDR frames via the NVIDIA L4 GPU (real Nanite + VSM).

Outputs:
  Saved/Shots/opaque_nanite_ue5_1_arden_fern_grass.png
  Saved/Shots/opaque_nanite_ue5_2_arden_wild_grass.png
  Saved/Shots/opaque_nanite_ue5_3_kharis_shrubs_grass.png
  Saved/Shots/opaque_nanite_ue5_4_all9_lineup.png
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import unreal  # type: ignore

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "Saved" / "Shots"

PLANTS = {
    "fern": "/Game/Art/Megascans/Plants/Arden/LadyFernWdvlditia/SM_MS_LadyFernWdvlditia",
    "meadow": "/Game/Art/Megascans/Plants/Arden/RoughMeadowGrassSkfjj/SM_MS_RoughMeadowGrassSkfjj",
    "swamp": "/Game/Art/Megascans/Plants/Arden/SwampGrassTefocd1r/SM_MS_SwampGrassTefocd1r",
    "wild_a": "/Game/Art/Megascans/Plants/Arden/WildGrassVczndjqja/SM_MS_WildGrassVczndjqja",
    "wild_b": "/Game/Art/Megascans/Plants/Arden/WildGrassVlkhcbxia/SM_MS_WildGrassVlkhcbxia",
    "shrub_a": "/Game/Art/Megascans/Plants/Kharis/DeadShrubsVdknafgha/SM_MS_DeadShrubsVdknafgha",
    "shrub_b": "/Game/Art/Megascans/Plants/Kharis/DeadShrubsVdknbbuha/SM_MS_DeadShrubsVdknbbuha",
    "dry_grass": "/Game/Art/Megascans/Plants/Kharis/DryGrassTbbqejqr/SM_MS_DryGrassTbbqejqr",
    "kharis_grass": "/Game/Art/Megascans/Plants/Kharis/GrassSlbm1/SM_MS_GrassSlbm1",
}


def _look_at(src: unreal.Vector, dst: unreal.Vector) -> unreal.Rotator:
    return unreal.MathLibrary.find_look_at_rotation(src, dst)


def _spawn_sm(mesh_pkg: str, loc: tuple[float, float, float], yaw: float = 0.0, scale: float = 1.0):
    sm = unreal.EditorAssetLibrary.load_asset(mesh_pkg)
    if not isinstance(sm, unreal.StaticMesh):
        unreal.log_warning(f"[opaque_ue5_shot] Missing StaticMesh: {mesh_pkg}")
        return None
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0.0, yaw, 0.0))
    comp = actor.get_editor_property("static_mesh_component")
    # MOVABLE mobility guarantees immediate Nanite render-proxy creation & dynamic VSM shadows!
    comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    comp.set_static_mesh(sm)
    actor.set_actor_location(unreal.Vector(*loc), False, False)
    actor.set_actor_rotation(unreal.Rotator(0.0, yaw, 0.0), False)
    actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    ns = sm.get_editor_property("nanite_settings")
    unreal.log(
        f"[opaque_ue5_shot] Spawned {mesh_pkg.rsplit('/', 1)[-1]} at {loc} "
        f"(Nanite={ns.get_editor_property('enabled')}, ShapePreservation={ns.get_editor_property('shape_preservation')})"
    )
    return actor


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lvl_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    lvl_sub.new_level("/Game/_TmpOpaqueNaniteVerify")
    act_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    # Crisp MOVABLE outdoor daylight (sun + skylight + atmosphere + exponential height fog)
    sun = act_sub.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(-38.0, -45.0, 0.0)
    )
    sun_c = sun.get_editor_property("light_component")
    sun_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sun_c.set_editor_property("intensity", 9.0)
    sun_c.set_editor_property("light_color", unreal.Color(255, 247, 232, 255))
    try:
        sun_c.set_editor_property("atmosphere_sun_light", True)
        sun_c.set_editor_property("cast_shadows", True)
    except Exception:
        pass

    # Soft cool fill directional light (no shadows) so frond undersides read lush and clear
    fill = act_sub.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(-28.0, 140.0, 0.0)
    )
    fill_c = fill.get_editor_property("light_component")
    fill_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    fill_c.set_editor_property("intensity", 2.2)
    fill_c.set_editor_property("light_color", unreal.Color(210, 228, 255, 255))
    try:
        fill_c.set_editor_property("cast_shadows", False)
    except Exception:
        pass

    sky = act_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 600), unreal.Rotator(0, 0, 0))
    sky_c = sky.get_editor_property("light_component")
    sky_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sky_c.set_editor_property("intensity", 1.5)
    try:
        sky_c.set_editor_property("real_time_capture", True)
    except Exception:
        pass

    act_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))

    # Unbound PostProcessVolume locking clean daylight exposure (no dark auto-exposure dip!)
    ppv = act_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_editor_property("unbound", True)
    pps = ppv.get_editor_property("settings")
    pps.set_editor_property("override_auto_exposure_method", True)
    pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    pps.set_editor_property("override_auto_exposure_bias", True)
    pps.set_editor_property("auto_exposure_bias", 10.5)
    ppv.set_editor_property("settings", pps)

    # Matte ground plane (Quixel Forest Floor or clean warm neutral ground)
    plane_sm = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
    ground = act_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 1800, 0), unreal.Rotator(0, 0, 0))
    g_comp = ground.get_editor_property("static_mesh_component")
    g_comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    g_comp.set_static_mesh(plane_sm)
    ground.set_actor_location(unreal.Vector(0.0, 1800.0, 0.0), False, False)
    ground.set_actor_scale3d(unreal.Vector(250.0, 250.0, 1.0))
    for surf_mi in (
        "/Game/Materials/Megascans/Surfaces/Arden/MI_MS_MeadowGrassSoil",
        "/Game/Materials/Megascans/Surfaces/Arden/MI_MS_ForestFloorVmcjadofw",
    ):
        if unreal.EditorAssetLibrary.does_asset_exist(surf_mi):
            mi = unreal.EditorAssetLibrary.load_asset(surf_mi)
            if mi:
                g_comp.set_material(0, mi)
                break

    # Zone 1 (Y=0): Arden Hero Lady Fern + Rough Meadow Grass + Swamp Grass
    _spawn_sm(PLANTS["fern"], (0.0, 0.0, 0.0), yaw=20.0)
    _spawn_sm(PLANTS["meadow"], (-115.0, 25.0, 0.0), yaw=40.0)
    _spawn_sm(PLANTS["swamp"], (115.0, 25.0, 0.0), yaw=-25.0)

    # Zone 2 (Y=1200): Arden Wild Grass Cluster
    _spawn_sm(PLANTS["wild_a"], (-65.0, 1200.0, 0.0), yaw=10.0)
    _spawn_sm(PLANTS["wild_b"], (65.0, 1200.0, 0.0), yaw=-30.0)
    _spawn_sm(PLANTS["meadow"], (0.0, 1255.0, 0.0), yaw=75.0)

    # Zone 3 (Y=2400): Kharis Dead Shrubs + Dry Grass + Kharis Grass
    _spawn_sm(PLANTS["shrub_a"], (-95.0, 2400.0, 0.0), yaw=20.0, scale=1.8)
    _spawn_sm(PLANTS["shrub_b"], (95.0, 2400.0, 0.0), yaw=-40.0, scale=1.5)
    _spawn_sm(PLANTS["dry_grass"], (-35.0, 2375.0, 0.0), yaw=50.0, scale=1.2)
    _spawn_sm(PLANTS["kharis_grass"], (38.0, 2380.0, 0.0), yaw=-15.0, scale=1.2)

    # Zone 4 (Y=3800): Full 9-Species All-Opaque Nanite Foliage Lineup
    order = ["fern", "meadow", "swamp", "wild_a", "wild_b", "shrub_a", "shrub_b", "dry_grass", "kharis_grass"]
    scales = {"shrub_a": 1.8, "shrub_b": 1.5, "dry_grass": 1.2, "kharis_grass": 1.2}
    for i, key in enumerate(order):
        x = (i - 4.0) * 120.0
        _spawn_sm(PLANTS[key], (x, 3800.0, 0.0), yaw=float((i * 37) % 360), scale=scales.get(key, 1.0))

    try:
        sky_c.recapture_sky()
    except Exception:
        pass

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    rt = unreal.RenderingLibrary.create_render_target2d(
        world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8
    )
    cap_actor = act_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, -300, 100), unreal.Rotator(0, 0, 0))
    cap = cap_actor.get_editor_property("capture_component2d")
    cap.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    cap.set_editor_property("texture_target", rt)
    cap.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    cap.set_editor_property("always_persist_rendering_state", True)
    cap.set_editor_property("capture_every_frame", False)
    cap.set_editor_property("capture_on_movement", False)
    cap.set_editor_property("fov_angle", 46.0)

    # Flush shaders/Nanite streaming before capturing
    try:
        unreal.SystemLibrary.execute_console_command(world, "r.Nanite.Streaming.StreamingPoolSize 1024")
        unreal.SystemLibrary.execute_console_command(world, "r.TextureStreaming 0")
    except Exception:
        pass

    shots = [
        ("opaque_nanite_ue5_1_arden_fern_grass.png", (0.0, -285.0, 108.0), (0.0, 5.0, 48.0), 46.0),
        ("opaque_nanite_ue5_2_arden_wild_grass.png", (0.0, 1200.0 - 245.0, 96.0), (0.0, 1215.0, 48.0), 46.0),
        ("opaque_nanite_ue5_3_kharis_shrubs_grass.png", (0.0, 2400.0 - 240.0, 88.0), (0.0, 2392.0, 38.0), 48.0),
        ("opaque_nanite_ue5_4_all9_lineup.png", (0.0, 3800.0 - 760.0, 195.0), (0.0, 3800.0, 52.0), 50.0),
    ]

    for fname, cam_pos, tgt_pos, fov in shots:
        src = unreal.Vector(*cam_pos)
        dst = unreal.Vector(*tgt_pos)
        cap_actor.set_actor_location(src, False, False)
        cap_actor.set_actor_rotation(_look_at(src, dst), False)
        cap.set_editor_property("fov_angle", fov)
        # Multiple warm-up captures so Nanite streaming pages & mipmaps converge cleanly
        for _ in range(6):
            cap.capture_scene()
            time.sleep(0.15)
        unreal.RenderingLibrary.export_render_target(world, rt, str(OUT_DIR), fname)
        out_p = OUT_DIR / fname
        unreal.log(f"[opaque_ue5_shot] Exported {out_p} (exists={out_p.is_file()}, size={out_p.stat().st_size if out_p.is_file() else 0})")

    # Remove transient temp map cleanly
    tmp_map_disk = REPO_ROOT / "Content" / "_TmpOpaqueNaniteVerify.umap"
    if unreal.EditorAssetLibrary.does_asset_exist("/Game/_TmpOpaqueNaniteVerify"):
        unreal.EditorAssetLibrary.delete_asset("/Game/_TmpOpaqueNaniteVerify")
    if tmp_map_disk.is_file():
        tmp_map_disk.unlink(missing_ok=True)

    unreal.log("[script] done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
