#!/usr/bin/env python3
"""Headless Blender 5.2+ Cycles OptiX/CUDA GPU benchmark for SpaceGame.

Builds a ~100k-triangle PBR sci-fi test scene and renders 1280x720 at 64 samples
on the detected NVIDIA GPU (prefers OPTIX, falls back to CUDA).

Usage (via cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/aws_workstation/benchmark_optix.py \
        --sync-out SourceAssets/generated/gpu_benchmark -- \
        --out-dir SourceAssets/generated/gpu_benchmark
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="SpaceGame Cycles OptiX/CUDA GPU Benchmark")
    parser.add_argument("--out-dir", default="/tmp/spacegame_gpu_benchmark")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--prefer", choices=["OPTIX", "CUDA"], default="OPTIX")
    return parser.parse_args(argv)


def configure_gpu_cycles(scene: bpy.types.Scene, prefer: str = "OPTIX") -> dict:
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    backends = ["OPTIX", "CUDA"] if prefer == "OPTIX" else ["CUDA", "OPTIX"]
    chosen_backend = None
    enabled_gpus: list[str] = []

    for backend in backends:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except Exception:
            continue

        gpu_devices = [d for d in prefs.devices if d.type == backend]
        if gpu_devices:
            chosen_backend = backend
            for d in prefs.devices:
                if d.type == backend:
                    d.use = True
                    enabled_gpus.append(d.name)
                else:
                    d.use = False
            break

    if not chosen_backend:
        raise RuntimeError(
            "No NVIDIA OPTIX or CUDA GPU device detected by Blender Cycles! "
            f"Available devices: {[(d.type, d.name) for d in prefs.devices]}"
        )

    scene.cycles.device = "GPU"
    scene.cycles.use_denoising = True
    # Use OpenImageDenoise (works cleanly across all NVIDIA 620+ open-kernel drivers while
    # keeping full hardware OptiX RT-core raytracing!)
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True

    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    return {"backend": chosen_backend, "gpus": enabled_gpus, "denoiser": scene.cycles.denoiser}


def make_pbr_material(name: str, base_color, metallic: float, roughness: float, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    # Add procedural micro-bump & roughness variation to stress Cycles shader eval
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.02

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = 8.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_100k_scene(scene: bpy.types.Scene) -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    mat_hull = make_pbr_material("TitaniumHull", (0.34, 0.37, 0.42, 1.0), metallic=0.88, roughness=0.28)
    mat_armor = make_pbr_material("DarkComposite", (0.09, 0.11, 0.14, 1.0), metallic=0.35, roughness=0.45)
    mat_regolith = make_pbr_material("LunarRegolith", (0.28, 0.27, 0.26, 1.0), metallic=0.0, roughness=0.88)
    mat_emissive = make_pbr_material(
        "ReactorGlow", (0.15, 0.72, 1.0, 1.0), metallic=0.1, roughness=0.15, emission=(0.15, 0.78, 1.0, 1.0)
    )

    # 1. High-poly hero reactor core (~65k tris via subdivided icosphere + displacement)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1.8, location=(0.0, 0.0, 2.2))
    core = bpy.context.active_object
    core.name = "HeroReactorCore"
    core.data.materials.append(mat_hull)
    disp = core.modifiers.new("Displace", "DISPLACE")
    tex = bpy.data.textures.new("CorePanels", type="VORONOI")
    tex.noise_scale = 0.45
    disp.texture = tex
    disp.strength = 0.22

    # 2. Concentric armored ring (~24k tris)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=128, minor_segments=48, major_radius=3.1, minor_radius=0.38, location=(0.0, 0.0, 2.2)
    )
    ring = bpy.context.active_object
    ring.name = "GravityRing"
    ring.rotation_euler = (math.radians(22.0), math.radians(-14.0), 0.0)
    ring.data.materials.append(mat_armor)

    # 3. Glowing conduit torus (~8k tris)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=24, major_radius=2.35, minor_radius=0.09, location=(0.0, 0.0, 2.2)
    )
    conduit = bpy.context.active_object
    conduit.name = "PlasmaConduit"
    conduit.rotation_euler = (math.radians(-30.0), math.radians(18.0), 0.0)
    conduit.data.materials.append(mat_emissive)

    # 4. Displaced rocky ground plane (~32k tris)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=128, y_subdivisions=128, size=24.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "RegolithGround"
    ground.data.materials.append(mat_regolith)
    gdisp = ground.modifiers.new("TerrainDisp", "DISPLACE")
    gtex = bpy.data.textures.new("TerrainNoise", type="CLOUDS")
    gtex.noise_scale = 2.4
    gtex.noise_depth = 5
    gdisp.texture = gtex
    gdisp.strength = 0.85

    # Lighting: hard space sunlight + cool rim + subtle warm bounce
    bpy.ops.object.light_add(type="SUN", location=(8.0, -8.0, 12.0))
    sun = bpy.context.active_object
    sun.data.energy = 6.0
    sun.data.angle = math.radians(0.6)
    sun.rotation_euler = (math.radians(52.0), math.radians(10.0), math.radians(38.0))

    bpy.ops.object.light_add(type="AREA", location=(-6.0, 5.0, 5.5))
    rim = bpy.context.active_object
    rim.data.energy = 850.0
    rim.data.size = 4.0
    rim.data.color = (0.55, 0.78, 1.0)
    rim.rotation_euler = (math.radians(60.0), 0.0, math.radians(-135.0))

    # Deep space world shader
    world = bpy.data.worlds.new("SpaceBenchmarkWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.012, 0.016, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.6

    # Camera
    bpy.ops.object.camera_add(location=(7.2, -7.8, 4.6))
    cam = bpy.context.active_object
    cam.data.lens = 38.0
    direction = (0.0 - cam.location.x, 0.0 - cam.location.y, 2.0 - cam.location.z)
    from mathutils import Vector

    cam.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Count evaluated triangles
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in scene.objects:
        if obj.type == "MESH":
            eval_obj = obj.evaluated_get(depsgraph)
            mesh = eval_obj.to_mesh()
            mesh.calc_loop_triangles()
            total_tris += len(mesh.loop_triangles)
            eval_obj.to_mesh_clear()

    return total_tris


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / "gpu_benchmark.png"
    out_json = out_dir / "gpu_benchmark.json"

    t_build0 = time.perf_counter()
    total_tris = build_100k_scene(bpy.context.scene)
    build_s = time.perf_counter() - t_build0

    scene = bpy.context.scene
    gpu_info = configure_gpu_cycles(scene, prefer=args.prefer)

    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.cycles.samples = args.samples
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_png)

    # First render (includes OptiX kernel load/cache if cold)
    t_r0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    cold_render_s = time.perf_counter() - t_r0

    # Warm render (true per-frame GPU throughput once kernel cache is warm)
    t_r1 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    warm_render_s = time.perf_counter() - t_r1

    result = {
        "blender_version": bpy.app.version_string,
        "cycles_backend": gpu_info["backend"],
        "denoiser": gpu_info["denoiser"],
        "gpus": gpu_info["gpus"],
        "triangles": total_tris,
        "resolution": f"{args.width}x{args.height}",
        "samples": args.samples,
        "scene_build_seconds": round(build_s, 3),
        "cold_render_seconds": round(cold_render_s, 3),
        "warm_render_seconds": round(warm_render_s, 3),
        "output_png": str(out_png),
    }
    out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print("=== SPACEGAME GPU CYCLES BENCHMARK ===")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
