"""Renders Military Citadel v4.5 Polish (`military_v4_5`) on NVIDIA L4 OptiX GPU!

Usage (ALWAYS run on live NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_military_v4_5.py \
      --sync-out SourceAssets/generated/loc_kit/military_v4_5

Outputs 4 cinematic 1600x900 NVIDIA L4 OptiX Cycles renders (samples=96), 3 hero GLBs
(`m45_double_wide_carrier_arm_144m.glb`, `m45_outpost_command_bunker.glb`,
`m45_garrison_hangar_monolith.glb`), and `military_v4_5_manifest.json` into
`SourceAssets/generated/loc_kit/military_v4_5/`:
  1. mil45_1_sherman_citadel_wide_hero.jpg              — 550m Fleet Citadel w/ SINGLE Unified 44m Double-Wide Runway & Full PBR Bastions!
  2. mil45_2_bastion_texture_and_double_ramp_closeup.jpg — 110m Close-Up Proving Scanned Concrete PBR, Relief & Seamless Double-Wide Deck!
  3. mil45_3_frontier_forward_outpost_v45.jpg           — Upgraded ~65m Recon Outpost w/ Sculpted Overhanging Bunker & `military_heavy` ERA!
  4. mil45_4_midscale_garrison_base.jpg                 — NEW ~180m Mountain-Ridge Tactical Garrison Forward Airbase (3-Tier Scale Spectrum)!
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
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import preview_military_v4 as p4  # noqa: E402

OUT_DIR = m45.MIL45_OUT_DIR


def setup_citadel_v45_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Raking golden-alpine twilight sun carving razor-sharp concrete/armor PBR relief across the 550m Citadel!"""
    p4.set_atmospheric_world(
        scene,
        horizon_rgb=(0.44, 0.49, 0.58),
        zenith_rgb=(0.028, 0.062, 0.138),
        ground_rgb=(0.075, 0.115, 0.175),
        strength=0.86,
    )
    # Crisp low-angle raking golden-amber key sun (1.1 deg) makes scanned concrete & armor bump POP!
    sun = p4.add_light(lcol, "Sun_ShermanGoldV45", "SUN", (-320, -170, 128), energy=5.8, color=(1.00, 0.80, 0.55), angle_deg=1.1)
    p4.aim_light(sun, (20.0, 52.0, 18.0))
    # Cool alpine sky fill lifting dark gunmetal truss & recessed louver detail without flattening shadows
    fill = p4.add_light(lcol, "Sun_AlpineFillV45", "SUN", (260, -110, 165), energy=1.35, color=(0.48, 0.74, 1.00), angle_deg=6.0)
    p4.aim_light(fill, (-30.0, 40.0, 10.0))

    # Practical lighting inside the 46m Central Hangar Trench & under cantilevered arms (balanced so wet-slate deck stays rich dark!)
    p4.add_light(lcol, "Trench_Cyan", "AREA", (0.0, 34.0, 14.5), energy=260000.0, color=(0.18, 0.88, 1.00), size=26.0, size_y=42.0)
    p4.add_light(lcol, "Trench_WarmCore", "POINT", (0.0, 50.0, 10.0), energy=240000.0, color=(1.00, 0.72, 0.36), size=9.0)
    for ax in (-96.0, 0.0, +96.0):
        p4.add_light(lcol, f"ArmKey_{ax}", "POINT", (ax, -68.0, 22.0), energy=95000.0, color=(0.86, 0.93, 1.00), size=12.0)
        p4.add_light(lcol, f"UnderTruss_{ax}", "POINT", (ax, -74.0, -14.0), energy=280000.0, color=(0.14, 0.82, 1.00), size=14.0)
    # Sculptural grazing key illuminating the textured sloped Bastion concrete & armor flank for close-up clarity!
    p4.add_light(lcol, "Monolith_Rim", "AREA", (0.0, 68.0, 76.0), energy=190000.0, color=(0.74, 0.88, 1.00), rot_deg=(46, 0, 0), size=64.0, size_y=32.0)
    p4.add_mist_box(lcol, center=(0.0, 60.0, 16.0), size=(1900.0, 1900.0, 290.0), color=(0.56, 0.70, 0.84), density=0.00024, anisotropy=0.58)


def setup_outpost_v45_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Dramatic low-angle alpine sunlight showcasing sculpted bunker armor, ERA bricks & textured concrete plinth!"""
    p4.set_atmospheric_world(
        scene,
        horizon_rgb=(0.46, 0.50, 0.58),
        zenith_rgb=(0.032, 0.068, 0.150),
        ground_rgb=(0.085, 0.125, 0.185),
        strength=0.90,
    )
    sun = p4.add_light(lcol, "OutpostSunV45", "SUN", (-195, -135, 76), energy=5.8, color=(1.00, 0.79, 0.52), angle_deg=1.15)
    p4.aim_light(sun, (4.0, 10.0, 4.0))
    fill = p4.add_light(lcol, "OutpostFillV45", "SUN", (165, -85, 115), energy=1.30, color=(0.50, 0.76, 1.00), angle_deg=6.5)
    p4.aim_light(fill, (-2.0, 8.0, 2.0))
    # Practical spotlights accenting the Wyvern, Blast-Lock Portal, ERA wall & cryo yard!
    sp1 = p4.add_light(lcol, "PadFloodA", "SPOT", (-2.2, 4.0, 7.2), energy=44000.0, color=(0.84, 0.94, 1.00), size=1.4, spot_deg=86.0)
    p4.aim_light(sp1, (-14.2, -7.8, 0.5))
    sp2 = p4.add_light(lcol, "BunkerEntranceKey", "SPOT", (-2.0, -4.0, 9.2), energy=34000.0, color=(1.00, 0.80, 0.50), size=1.2, spot_deg=78.0)
    p4.aim_light(sp2, (6.5, 9.5, 4.5))
    p4.add_light(lcol, "PadUnderGlow", "POINT", (-14.0, -16.0, -4.5), energy=20000.0, color=(0.14, 0.86, 1.00), size=2.4)
    p4.add_light(lcol, "FuelYardGlow", "POINT", (-10.0, 16.0, 4.5), energy=14000.0, color=(1.00, 0.68, 0.30), size=1.8)
    p4.add_mist_box(lcol, center=(0.0, 60.0, 12.0), size=(1200.0, 1200.0, 240.0), color=(0.58, 0.72, 0.86), density=0.00028, anisotropy=0.58)


def setup_garrison_v45_lighting(scene: bpy.types.Scene, lcol: bpy.types.Collection) -> None:
    """Golden-hour mountain-ridge lighting for the 180m Mid-Scale Garrison Forward Airbase!"""
    p4.set_atmospheric_world(
        scene,
        horizon_rgb=(0.46, 0.50, 0.58),
        zenith_rgb=(0.030, 0.066, 0.146),
        ground_rgb=(0.080, 0.120, 0.180),
        strength=0.88,
    )
    sun = p4.add_light(lcol, "GarrisonSun", "SUN", (-260, -155, 108), energy=5.8, color=(1.00, 0.79, 0.54), angle_deg=1.15)
    p4.aim_light(sun, (8.0, 20.0, 10.0))
    fill = p4.add_light(lcol, "GarrisonFill", "SUN", (220, -100, 145), energy=1.32, color=(0.48, 0.75, 1.00), angle_deg=6.2)
    p4.aim_light(fill, (-10.0, 20.0, 8.0))
    # Glowing enclosed hangar maw illumination + runway under-truss glow + balanced apron floods!
    p4.add_light(lcol, "HangarMawCyan", "AREA", (16.0, 26.0, 10.5), energy=150000.0, color=(0.18, 0.88, 1.00), size=18.0, size_y=24.0)
    p4.add_light(lcol, "HangarWarmRear", "POINT", (16.0, 44.0, 7.5), energy=150000.0, color=(1.00, 0.70, 0.34), size=6.0)
    p4.add_light(lcol, "RunwayDeckKey", "POINT", (16.0, -34.0, 16.0), energy=60000.0, color=(0.86, 0.94, 1.00), size=8.0)
    p4.add_light(lcol, "RunwayUnderCyan", "POINT", (16.0, -36.0, -11.0), energy=180000.0, color=(0.14, 0.84, 1.00), size=10.0)
    p4.add_light(lcol, "BarracksApronWarm", "POINT", (-24.0, 6.0, 12.0), energy=48000.0, color=(1.00, 0.76, 0.44), size=7.0)
    p4.add_mist_box(lcol, center=(0.0, 60.0, 14.0), size=(1500.0, 1500.0, 260.0), color=(0.56, 0.70, 0.84), density=0.00026, anisotropy=0.58)


def render_1_and_2_citadel(
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
    samples: int,
    do_1: bool,
    do_2: bool,
) -> dict[str, Any]:
    """Builds the 550m Citadel ONCE and renders Shot 1 (Wide Hero) and/or Shot 2 (110m Close-Up)."""
    results: dict[str, Any] = {}
    sc = bpy.context.scene
    p4.clear_scene_keep_caches(sc)
    t_build = time.time()
    _, base_stats = m45.compose_sherman_citadel_v45(sc, mk_cache, mats, wyverns, include_environment=True)
    lcol = bpy.data.collections.new("CitadelV45Lights")
    sc.collection.children.link(lcol)
    setup_citadel_v45_lighting(sc, lcol)
    build_s = round(time.time() - t_build, 2)

    if do_1:
        t0 = time.time()
        p4.configure_render(sc, width=1600, height=900, samples=samples, exposure=0.04)
        p4.set_camera(sc, eye=(-232.0, -264.0, 102.0), target=(8.0, 34.0, 18.0), lens=24.0)
        out1 = os.path.join(OUT_DIR, "mil45_1_sherman_citadel_wide_hero.jpg")
        sc.render.filepath = out1
        bpy.ops.render.render(write_still=True)
        st1 = dict(base_stats)
        st1["build_s"] = build_s
        st1["render_s"] = round(time.time() - t0, 2)
        print(f"[preview_military_v4_5] [1/4] Saved {out1} in {st1['render_s']}s (build {build_s}s)", flush=True)
        results["mil45_1_sherman_citadel_wide_hero.jpg"] = st1

    if do_2:
        t0 = time.time()
        # Dramatic medium-close 3/4 architectural hero flying ~105m off the central double-wide deck:
        # Frames the seamless 44m unified central runway + 2 Wyverns + jet-blast deflectors flowing
        # directly into the glowing hangar bay + the heavily textured concrete/armor Bastion wall up close!
        p4.configure_render(sc, width=1600, height=900, samples=samples, exposure=0.02)
        p4.set_camera(sc, eye=(-68.0, -126.0, 31.0), target=(16.0, 28.0, 14.5), lens=25.0)
        out2 = os.path.join(OUT_DIR, "mil45_2_bastion_texture_and_double_ramp_closeup.jpg")
        sc.render.filepath = out2
        bpy.ops.render.render(write_still=True)
        st2 = dict(base_stats)
        st2["build_s"] = 0.0 if do_1 else build_s
        st2["render_s"] = round(time.time() - t0, 2)
        print(f"[preview_military_v4_5] [2/4] Saved {out2} in {st2['render_s']}s", flush=True)
        results["mil45_2_bastion_texture_and_double_ramp_closeup.jpg"] = st2

    return results


def render_3_frontier_outpost(
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
    samples: int,
) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    p4.clear_scene_keep_caches(sc)
    _, st = m45.compose_frontier_forward_outpost_v45(sc, mk_cache, mats, wyverns)
    lcol = bpy.data.collections.new("OutpostV45Lights")
    sc.collection.children.link(lcol)
    setup_outpost_v45_lighting(sc, lcol)
    p4.configure_render(sc, width=1600, height=900, samples=samples, exposure=0.06)
    p4.set_camera(sc, eye=(-48.0, -44.0, 13.4), target=(2.5, 11.5, 5.8), lens=24.5)
    out = os.path.join(OUT_DIR, "mil45_3_frontier_forward_outpost_v45.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["render_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4_5] [3/4] Saved {out} in {st['render_s']}s", flush=True)
    return st


def render_4_midscale_garrison(
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
    samples: int,
) -> dict[str, Any]:
    t0 = time.time()
    sc = bpy.context.scene
    p4.clear_scene_keep_caches(sc)
    _, st = m45.compose_midscale_garrison_v45(sc, mk_cache, mats, wyverns)
    lcol = bpy.data.collections.new("GarrisonV45Lights")
    sc.collection.children.link(lcol)
    setup_garrison_v45_lighting(sc, lcol)
    p4.configure_render(sc, width=1600, height=900, samples=samples, exposure=0.06)
    p4.set_camera(sc, eye=(-116.0, -124.0, 44.0), target=(8.0, 16.0, 10.5), lens=24.5)
    out = os.path.join(OUT_DIR, "mil45_4_midscale_garrison_base.jpg")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    st["render_s"] = round(time.time() - t0, 2)
    print(f"[preview_military_v4_5] [4/4] Saved {out} in {st['render_s']}s", flush=True)
    return st


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Military Citadel v4.5 Polish on NVIDIA L4 OptiX GPU.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--only", type=str, default="", help="Comma-separated render IDs (1..4)")
    parser.add_argument("--skip-glb", action="store_true", help="Skip re-exporting hero GLBs")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else {"1", "2", "3", "4"}

    t_all = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("[preview_military_v4_5] Building world-aligned PBR palette + micro_kit + military_heavy variants + m45 macro hulls...", flush=True)
    t0 = time.time()
    mats = m45.build_mil45_palette()
    mk_cache = m45.build_mil45_cache(mats, export_dir=None if args.skip_glb else OUT_DIR)
    unique_tris = sum(mk._mesh_tri_count(m) for m in mk_cache.values())
    cache_s = round(time.time() - t0, 2)
    print(
        f"[preview_military_v4_5] Cache ready: {len(mk_cache)} meshes ({unique_tris:,d} unique tris) in {cache_s}s",
        flush=True,
    )

    wyverns = m4.WyvernFleetCache()

    manifest: dict[str, Any] = {
        "kit": "military_v4_5",
        "total_cached_meshes": len(mk_cache),
        "unique_tris": unique_tris,
        "cache_build_s": cache_s,
        "samples": args.samples,
        "exported_glbs": [
            "m45_double_wide_carrier_arm_144m.glb",
            "m45_outpost_command_bunker.glb",
            "m45_garrison_hangar_monolith.glb",
        ],
        "hero_mesh_tris": {
            "m45_double_wide_carrier_arm_144m": mk._mesh_tri_count(mk_cache["m45_double_wide_carrier_arm_144m"]),
            "m45_single_wide_carrier_arm_144m": mk._mesh_tri_count(mk_cache["m45_single_wide_carrier_arm_144m"]),
            "m45_single_wide_carrier_arm_84m": mk._mesh_tri_count(mk_cache["m45_single_wide_carrier_arm_84m"]),
            "m45_outpost_command_bunker": mk._mesh_tri_count(mk_cache["m45_outpost_command_bunker"]),
            "m45_garrison_hangar_monolith": mk._mesh_tri_count(mk_cache["m45_garrison_hangar_monolith"]),
            "m45_garrison_control_tower_32m": mk._mesh_tri_count(mk_cache["m45_garrison_control_tower_32m"]),
            "m45_grand_bastion_monolith_320m": mk._mesh_tri_count(mk_cache["m45_grand_bastion_monolith_320m"]),
            "m45_grand_upper_citadel_220m": mk._mesh_tri_count(mk_cache["m45_grand_upper_citadel_220m"]),
        },
        "renders": {},
    }

    if "1" in only_set or "2" in only_set:
        manifest["renders"].update(
            render_1_and_2_citadel(mk_cache, mats, wyverns, args.samples, "1" in only_set, "2" in only_set)
        )
    if "3" in only_set:
        manifest["renders"]["mil45_3_frontier_forward_outpost_v45.jpg"] = render_3_frontier_outpost(mk_cache, mats, wyverns, args.samples)
    if "4" in only_set:
        manifest["renders"]["mil45_4_midscale_garrison_base.jpg"] = render_4_midscale_garrison(mk_cache, mats, wyverns, args.samples)

    manifest["total_elapsed_s"] = round(time.time() - t_all, 2)
    mpath = os.path.join(OUT_DIR, "military_v4_5_manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[preview_military_v4_5] ALL DONE in {manifest['total_elapsed_s']}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
