#!/usr/bin/env python3
"""High-Resolution 1600x900 Cycles Studio Renderer for the Ironclad Cargo Hauler & Mining Tug.

Loads `ironclad_hauler.blend` and `ironclad_miner.blend` (preserving exact real-scanned
2K PBR Cycles shader graphs from `loc_kit.pbr_materials`, crisp UV-mapped MFD screens,
and hull stencils), stages each ship on a real-scanned sci-fi starport tarmac landing pad
(`make_scifi_pad_material`), configures Cycles via `enable_gpu_cycles(..., samples=64)`,
and renders all 6 required 1600x900 studio beauty shots into `--out-dir`:

  1. ironclad_1_hero_front_34.jpg         — Dramatic front 3/4 hero shot (Hauler HVY-07)
  2. ironclad_2_rear_34_ramp_open.jpg     — Rear 3/4 shot with lowered ramp & lit cargo hold
  3. ironclad_3_top_and_side_sheet.jpg    — Split orthographic Top + Starboard Side profile sheet
  4. ironclad_4_navigable_cargo_hold.jpg  — Eye-level inside cavernous walkable Cargo Hold
  5. ironclad_5_crew_corridor_and_bridge.jpg — Split interior: Crew Mess/Eng (L) + Bridge (R)
  6. ironclad_6_mining_tug_variant.jpg    — Hero front 3/4 shot of Deep-Core Mining Tug (MIN-04)

Usage (via AWS 96-core worker):
  python3 Tools/cloud_blender.py blender Tools/blender/render_ironclad_studio.py \
      --sync-out SourceAssets/generated/ship_ironclad \
      -- --out-dir SourceAssets/generated/ship_ironclad --samples 64
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from loc_kit.pbr_materials import (  # noqa: E402
    enable_gpu_cycles,
    get_layered_material,
    make_scifi_pad_material,
)


# ---------------------------------------------------------------------------
# 1. Industrial Hangar / Starport Studio Environment & Lighting
# ---------------------------------------------------------------------------

def build_studio_environment(scene: bpy.types.Scene) -> tuple[list[bpy.types.Object], list[bpy.types.Object], bpy.types.Object]:
    """Builds the industrial starport landing pad ground deck + studio lighting rig."""
    # Large surrounding tarmac apron (Z = -0.025) + central 42m x 42m marked sci-fi pad (Z = -0.002)
    apron_mat = get_layered_material(
        "ic_studio_apron", "concrete_brutalist",
        tint=(0.34, 0.36, 0.39), climate="arid", climate_amount=0.14,
        wealth=0.52, wear=0.55, uv_scale=0.35, rough_bias=0.06,
    )
    pad_mat = make_scifi_pad_material("ic_studio_pad", climate="arid", wealth=0.55)

    # Outer tarmac deck
    me_apron = bpy.data.meshes.new("studio_apron")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=220.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.022))
    bm.to_mesh(me_apron)
    bm.free()
    me_apron.materials.append(apron_mat)
    apron_obj = bpy.data.objects.new("studio_apron", me_apron)
    scene.collection.objects.link(apron_obj)

    # Central UV-mapped 44m x 44m Sci-Fi Landing Pad right under the Ironclad gear (Z = -0.002)
    me_pad = bpy.data.meshes.new("studio_pad")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hs = 22.0
    v0 = bm.verts.new((-hs, -hs, -0.002))
    v1 = bm.verts.new((+hs, -hs, -0.002))
    v2 = bm.verts.new((+hs, +hs, -0.002))
    v3 = bm.verts.new((-hs, +hs, -0.002))
    f = bm.faces.new([v0, v1, v2, v3])
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_layer].uv = uv
    bm.to_mesh(me_pad)
    bm.free()
    me_pad.materials.append(pad_mat)
    pad_obj = bpy.data.objects.new("studio_pad", me_pad)
    scene.collection.objects.link(pad_obj)

    # Moody Industrial Hangar / Frontier Night-Twilight Sky Dome (rich contrast, zero washed-out glare!)
    world = bpy.data.worlds.new("IroncladStudioWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.020, 0.028, 1.0)
    e_h = ramp.color_ramp.elements.new(0.22)
    e_h.color = (0.045, 0.060, 0.082, 1.0)
    ramp.color_ramp.elements[-1].position = 0.85
    ramp.color_ramp.elements[-1].color = (0.10, 0.135, 0.185, 1.0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.48
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    def add_area(name, loc, target, energy, color, sx, sy=None, visible_glossy=True):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE" if sy else "SQUARE"
        ld.size = sx
        if sy:
            ld.size_y = sy
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lo.visible_glossy = visible_glossy
        scene.collection.objects.link(lo)
        return lo

    # Dramatic Moody Hangar 3-Point Studio Lighting (sculpted warm key + crisp cool steel rim!)
    ext_lights = [
        add_area("KeyWarm",   (28.0, 26.0, 20.0),  (0.0, 0.0, 4.0),  28000.0, (1.00, 0.89, 0.74), 12.0, 7.0, True),
        add_area("RimCool",   (-28.0, -24.0, 15.0),(0.0, -2.0, 4.5), 22000.0, (0.48, 0.74, 1.00), 12.0, 7.0, True),
        add_area("SideFill",  (-24.0, 18.0, 8.5),  (0.0, 1.0, 3.8),   8500.0, (0.68, 0.82, 0.98), 14.0, 6.0, False),
        add_area("RearKey",   (16.0, -32.0, 13.0), (0.0, -6.0, 3.5), 14500.0, (1.00, 0.88, 0.72), 11.0, 6.0, False),
        add_area("TopSoft",   (0.0, 0.0, 34.0),    (0.0, 0.0, 4.0),   7500.0, (0.86, 0.93, 1.00), 20.0, 12.0, False),
    ]

    # Moody Practical Interior Lights (warm amber cargo floods + cool cyan reactor & MFD contrast!)
    int_lights = []
    for idx, cy in enumerate((-9.0, -5.0, -1.0, 2.0)):
        int_lights.append(add_area(f"IntCargo_{idx}", (0.0, cy, 5.86), (0.0, cy, 2.0), 210.0, (1.00, 0.82, 0.58), 2.2, 1.4, False))
    int_lights.append(add_area("IntRampBounce", (0.0, -12.0, 4.5), (0.0, -6.0, 2.8), 115.0, (0.76, 0.88, 1.00), 3.4, 1.4, False))
    for idx, cy in enumerate((4.6, 6.6, 8.6)):
        int_lights.append(add_area(f"IntCrew_{idx}", (0.35, cy, 4.60), (0.15, cy, 2.0), 105.0, (1.00, 0.86, 0.66), 1.2, 1.0, False))
    int_lights.append(add_area("IntReactorRim", (-1.85, 5.8, 3.4), (1.8, 5.8, 3.0), 115.0, (0.18, 0.86, 1.00), 0.7, 2.2, False))
    # Bridge low-key practical fill so 4 glowing cyan/amber MFD screens pop dramatically!
    int_lights.append(add_area("IntBridgeTop",  (0.0, 12.1, 4.65), (0.0, 13.0, 2.8), 42.0, (1.00, 0.88, 0.72), 1.6, 1.2, False))
    int_lights.append(add_area("IntBridgeRear", (0.0, 10.6, 3.90), (0.0, 13.4, 3.0), 36.0, (0.68, 0.84, 1.00), 1.5, 0.9, False))
    int_lights.append(add_area("IntBridgeMFDGlow", (0.0, 13.25, 3.42), (0.0, 11.8, 3.15), 24.0, (0.28, 0.86, 0.98), 2.4, 0.45, False))

    return ext_lights, int_lights, pad_obj


def setup_camera(scene: bpy.types.Scene) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new("IroncladCam")
    cam_o = bpy.data.objects.new("IroncladCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    cam_d.clip_start = 0.08
    cam_d.clip_end = 500.0
    return cam_o


def aim_camera(cam_o: bpy.types.Object, eye, target, lens: float = 40.0, ortho_scale: float | None = None):
    cam_o.location = Vector(eye)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam_o.data.type = "ORTHO"
        cam_o.data.ortho_scale = ortho_scale
    else:
        cam_o.data.type = "PERSP"
        cam_o.data.lens = lens


def render_to(scene: bpy.types.Scene, out_path: Path, width: int, height: int, samples: int, exposure: float):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.cycles.samples = samples
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[ironclad_studio] rendered {out_path.name} ({width}x{height}, {samples} spp) in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# 2. Clean PIL Compositors (Orthographic Blueprint Sheet + Split Interior Sheet)
# ---------------------------------------------------------------------------

_COMPOSITE_SCRIPT = r'''
import os
import sys
from PIL import Image, ImageDraw

mode = sys.argv[1]
img_a_path = sys.argv[2]
img_b_path = sys.argv[3]
out_path = sys.argv[4]

FONT_5X7 = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01111","10000","10000","10000","10000","10000","01111"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01111","10000","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","00000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["01110","10000","11110","10001","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00001","01110"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    ".": ["00000","00000","00000","00000","00000","00100","00100"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}

def draw_label(dr, x, y, text, scale=2, color=(240, 178, 36)):
    cx = x
    for ch in text.upper():
        g = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    dr.rectangle([cx + c*scale, y + r*scale, cx + (c+1)*scale - 1, y + (r+1)*scale - 1], fill=color)
        cx += 6 * scale

im_a = Image.open(img_a_path).convert("RGB")
im_b = Image.open(img_b_path).convert("RGB")
canvas = Image.new("RGB", (1600, 900), (14, 17, 21))
dr = ImageDraw.Draw(canvas)

if mode == "ortho_sheet":
    # Top half: Top Silhouette (1600x520) showing full 20.8m wingspan; Bottom half: Side Profile (1600x376)
    canvas.paste(im_a.resize((1600, 520), Image.LANCZOS), (0, 0))
    canvas.paste(im_b.resize((1600, 376), Image.LANCZOS), (0, 524))
    dr.rectangle([0, 520, 1600, 524], fill=(228, 162, 24))
    dr.rectangle([16, 14, 710, 48], fill=(16, 20, 24), outline=(228, 162, 24), width=2)
    draw_label(dr, 28, 24, "IRONCLAD HVY-07 // TOP ORTHOGRAPHIC SILHOUETTE", scale=2)
    dr.rectangle([16, 538, 750, 572], fill=(16, 20, 24), outline=(228, 162, 24), width=2)
    draw_label(dr, 28, 548, "STARBOARD PROFILE // 33.7M L X 20.8M W X 9.9M H", scale=2)
elif mode == "split_interior":
    # Left half: Crew Corridor (798x900), Right half: Bridge (798x900)
    canvas.paste(im_a.resize((798, 900), Image.LANCZOS), (0, 0))
    canvas.paste(im_b.resize((798, 900), Image.LANCZOS), (802, 0))
    dr.rectangle([798, 0, 802, 900], fill=(228, 162, 24))
    dr.rectangle([16, 16, 565, 50], fill=(14, 18, 22), outline=(228, 162, 24), width=2)
    draw_label(dr, 28, 26, "MIDSHIP CREW DECK // ENGINEERING + MESS", scale=2)
    dr.rectangle([818, 16, 1345, 50], fill=(14, 18, 22), outline=(228, 162, 24), width=2)
    draw_label(dr, 830, 26, "FORWARD PANORAMIC INDUSTRIAL BRIDGE", scale=2)

canvas.save(out_path, "JPEG", quality=94)
print(f"[composite] wrote {out_path} ({mode})", flush=True)
'''


def composite_pair(mode: str, img_a: Path, img_b: Path, out_path: Path):
    try:
        import PIL  # noqa: F401
        ns: dict = {}
        old_argv = sys.argv
        sys.argv = ["composite", mode, str(img_a), str(img_b), str(out_path)]
        try:
            exec(_COMPOSITE_SCRIPT, ns)
        finally:
            sys.argv = old_argv
    except ImportError:
        proc = subprocess.run(
            ["python3", "-c", _COMPOSITE_SCRIPT, mode, str(img_a), str(img_b), str(out_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        if proc.stdout.strip():
            print(proc.stdout.strip(), flush=True)


# ---------------------------------------------------------------------------
# 3. Main Render Orchestrator (All 6 High-Res 1600x900 Renders)
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 6 high-res 1600x900 Cycles studio shots of Ironclad.")
    parser.add_argument("--out-dir", default="SourceAssets/generated/ship_ironclad")
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--only", default="", help="Optional comma-separated shot numbers/substrings to render")
    args = parser.parse_args(argv)

    out_dir = (PROJECT / args.out_dir).resolve() if not os.path.isabs(args.out_dir) else Path(args.out_dir)
    only_tokens = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else []

    def want(name: str) -> bool:
        return (not only_tokens) or any(tok in name for tok in only_tokens)

    t0 = time.time()
    hauler_blend = out_dir / "ironclad_hauler.blend"
    miner_blend = out_dir / "ironclad_miner.blend"
    assert hauler_blend.exists(), f"Missing {hauler_blend}; run make_ironclad_hauler.py first!"

    # =========================================================================
    # PHASE A: Render Shots 1-5 from `ironclad_hauler.blend`
    # =========================================================================
    need_hauler = any(want(s) for s in (
        "ironclad_1_hero_front_34.jpg",
        "ironclad_2_rear_34_ramp_open.jpg",
        "ironclad_3_top_and_side_sheet.jpg",
        "ironclad_4_navigable_cargo_hold.jpg",
        "ironclad_5_crew_corridor_and_bridge.jpg",
    ))

    if need_hauler:
        bpy.ops.wm.open_mainfile(filepath=str(hauler_blend))
        scene = bpy.context.scene
        enable_gpu_cycles(scene, samples=args.samples, width=1600, height=900)
        ext_lights, int_lights, _ = build_studio_environment(scene)
        cam_o = setup_camera(scene)

        def set_mode(is_interior: bool):
            for lo in int_lights:
                if "Cargo" in lo.name:
                    lo.data.energy = 230.0 if is_interior else 320.0
                elif "Ramp" in lo.name:
                    lo.data.energy = 110.0 if is_interior else 140.0
                elif "Crew" in lo.name:
                    lo.data.energy = 110.0 if is_interior else 70.0
                elif "Reactor" in lo.name:
                    lo.data.energy = 135.0 if is_interior else 50.0
                elif "BridgeTop" in lo.name:
                    lo.data.energy = 44.0 if is_interior else 55.0
                elif "BridgeRear" in lo.name:
                    lo.data.energy = 36.0 if is_interior else 30.0
                elif "BridgeMFDGlow" in lo.name:
                    lo.data.energy = 28.0 if is_interior else 16.0

        # 1. Hero Front 3/4 Shot (Ironclad Hauler HVY-07) — Uncropped dramatic studio angle!
        if want("ironclad_1_hero_front_34.jpg"):
            set_mode(False)
            aim_camera(cam_o, (28.5, 32.5, 11.2), (0.0, 0.2, 4.0), lens=37.0)
            render_to(scene, out_dir / "ironclad_1_hero_front_34.jpg", 1600, 900, args.samples, exposure=0.12)

        # 2. Rear 3/4 Shot with Lowered Ramp & Glowing Heat-Blued Nozzles
        if want("ironclad_2_rear_34_ramp_open.jpg"):
            set_mode(False)
            for lo in int_lights:
                if "Cargo" in lo.name:
                    lo.data.energy = 460.0
            aim_camera(cam_o, (21.0, -33.5, 8.8), (0.0, -5.0, 3.5), lens=37.0)
            render_to(scene, out_dir / "ironclad_2_rear_34_ramp_open.jpg", 1600, 900, args.samples, exposure=0.14)

        # 3. Split Orthographic Top Silhouette + Starboard Side Profile Sheet (100% Uncropped!)
        if want("ironclad_3_top_and_side_sheet.jpg"):
            set_mode(False)
            tmp_top = out_dir / "_tmp_ortho_top.jpg"
            tmp_side = out_dir / "_tmp_ortho_side.jpg"

            # Top orthographic (1600x520, ortho_scale=68.0 -> 68m x 22.1m fits 33.7m x 20.8m cleanly!)
            cam_o.location = Vector((0.0, -0.4, 46.0))
            cam_o.rotation_euler = Euler((0.0, 0.0, math.radians(-90.0)), "XYZ")
            cam_o.data.type = "ORTHO"
            cam_o.data.ortho_scale = 68.0
            render_to(scene, tmp_top, 1600, 520, max(40, args.samples - 16), exposure=0.14)

            # Starboard side profile orthographic (1600x376, ortho_scale=50.0 -> 50m x 11.75m fits 33.7m x 9.9m!)
            aim_camera(cam_o, (44.0, -0.4, 4.9), (0.0, -0.4, 4.9), ortho_scale=50.0)
            render_to(scene, tmp_side, 1600, 376, max(40, args.samples - 16), exposure=0.16)

            composite_pair("ortho_sheet", tmp_top, tmp_side, out_dir / "ironclad_3_top_and_side_sheet.jpg")
            tmp_top.unlink(missing_ok=True)
            tmp_side.unlink(missing_ok=True)

        # 4. Eye-Level Navigable Cargo Hold (standing near top of ramp looking forward through bulkhead!)
        if want("ironclad_4_navigable_cargo_hold.jpg"):
            set_mode(True)
            aim_camera(cam_o, (-0.30, -11.35, 3.62), (0.10, 3.80, 3.35), lens=21.0)
            render_to(scene, out_dir / "ironclad_4_navigable_cargo_hold.jpg", 1600, 900, args.samples, exposure=0.35)

        # 5. Split Interior: Navigable Crew Mess/Engineering Corridor (L) + Forward Panoramic Bridge (R)
        if want("ironclad_5_crew_corridor_and_bridge.jpg"):
            set_mode(True)
            tmp_crew = out_dir / "_tmp_int_crew.jpg"
            tmp_bridge = out_dir / "_tmp_int_bridge.jpg"

            # Left: Crew Engineering + Galley/Mess + Bunks Corridor (798x900)
            aim_camera(cam_o, (-0.12, 3.62, 3.44), (0.08, 9.20, 3.22), lens=18.5)
            render_to(scene, tmp_crew, 798, 900, args.samples, exposure=0.40)

            # Right: Forward Panoramic Industrial Bridge (798x900) — hero-framing seats, 5-pt harnesses, 4 MFDs & viewport!
            aim_camera(cam_o, (-0.16, 11.06, 3.84), (0.06, 14.35, 3.42), lens=17.0)
            render_to(scene, tmp_bridge, 798, 900, args.samples, exposure=0.24)

            composite_pair("split_interior", tmp_crew, tmp_bridge, out_dir / "ironclad_5_crew_corridor_and_bridge.jpg")
            tmp_crew.unlink(missing_ok=True)
            tmp_bridge.unlink(missing_ok=True)

    # =========================================================================
    # PHASE B: Render Shot 6 from `ironclad_miner.blend` (Mining Tug Variant!)
    # =========================================================================
    if want("ironclad_6_mining_tug_variant.jpg"):
        assert miner_blend.exists(), f"Missing {miner_blend}; run make_ironclad_hauler.py --variant both first!"
        bpy.ops.wm.open_mainfile(filepath=str(miner_blend))
        scene = bpy.context.scene
        enable_gpu_cycles(scene, samples=args.samples, width=1600, height=900)
        build_studio_environment(scene)
        cam_o = setup_camera(scene)

        aim_camera(cam_o, (29.5, 34.5, 12.0), (0.0, 1.0, 4.5), lens=36.0)
        render_to(scene, out_dir / "ironclad_6_mining_tug_variant.jpg", 1600, 900, args.samples, exposure=0.12)

    print(f"[ironclad_studio] ALL DONE in {time.time() - t0:.1f}s -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
