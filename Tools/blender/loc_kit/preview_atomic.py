"""Headless Blender Studio PBR Catalogue Renderer for Tier-1 Atomic Architectural Kit.

Renders every registered Tier-1 atomic piece (28 parts) individually with real Tier-0 2K PBR
textures, 3-point studio lighting, and crisp framing, then composites a labelled studio
catalogue sheet JPEG:
  SourceAssets/generated/loc_kit/atomic/sheet_atomic_tier1.jpg

Usage:
  blender -b --factory-startup --python-exit-code 1 -P Tools/blender/loc_kit/preview_atomic.py
"""

import math
import os
import struct
import subprocess
import sys
import time
import zlib

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from loc_kit.atomic import ATOMIC_PARTS, build_part, export_all  # noqa: E402
from loc_kit.geom import ATOMIC_OUT_DIR, clear_scene  # noqa: E402

# Crisp 5x7 bitmap font for studio catalogue labels (zero PIL dependency)
FONT_5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
}


def draw_text(img_u8, text, x0, y0, scale=2, color=(238, 242, 248)):
    h, w, _ = img_u8.shape
    cx = x0
    col = np.array(color, dtype=np.uint8)
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = cx + gx * scale, y0 + gy * scale
                    px1, py1 = px0 + scale, py0 + scale
                    if px1 > 0 and py1 > 0 and px0 < w and py0 < h:
                        img_u8[max(0, py0):min(h, py1), max(0, px0):min(w, px1)] = col
        cx += 6 * scale


def write_png_rgb(path, rgb_u8):
    h, w, c = rgb_u8.shape
    assert c == 3 and rgb_u8.dtype == np.uint8

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw_rows = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw_rows[:, 0] = 0
    raw_rows[:, 1:] = rgb_u8.reshape(h, w * 3)
    compressed = zlib.compress(raw_rows.tobytes(), level=5)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def write_jpeg_via_sips(path_jpg, rgb_u8, quality=90):
    tmp_png = path_jpg + ".tmp.png"
    write_png_rgb(tmp_png, rgb_u8)
    try:
        subprocess.run(
            ["/usr/bin/sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality), tmp_png, "--out", path_jpg],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


def setup_studio(scene, tile_w, tile_h):
    """Configures a clean Cycles CPU studio scene with 3-point lighting & subtle dark cyclorama."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 2

    scene.render.resolution_x = tile_w
    scene.render.resolution_y = tile_h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.15

    # Cool neutral studio sky backdrop
    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.055, 0.072, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    scene.world = world

    # Camera
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 48.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 200.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # 3-point studio lighting (warm key, cool rim, soft overhead fill)
    def add_area_light(name, loc, target, energy, color, size):
        ldata = bpy.data.lights.new(name, "AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lobj)
        return lobj

    add_area_light("KeyLight",  (6.5, 7.5, 8.2),  (0, 0, 1.4), 1900.0, (1.00, 0.96, 0.90), 5.5)
    add_area_light("FillLight", (-7.5, 5.0, 5.2), (0, 0, 1.4),  780.0, (0.72, 0.85, 1.00), 6.5)
    add_area_light("RimLight",  (-4.5, -7.5, 7.0),(0, 0, 1.6), 1350.0, (0.85, 0.93, 1.00), 4.5)

    # Subtle matte studio floor disc
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=18.0, segments=48)
    fmesh = bpy.data.meshes.new("StudioFloor")
    bm.to_mesh(fmesh)
    bm.free()
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.048, 0.054, 0.064, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.72
        bsdf.inputs["Metallic"].default_value = 0.08
    fmesh.materials.append(fmat)
    floor_obj = bpy.data.objects.new("StudioFloor", fmesh)
    scene.collection.objects.link(floor_obj)

    return cam, floor_obj


def frame_object(cam, floor_obj, obj, name):
    """Positions the camera at an informative 3/4 hero angle framing the piece cleanly."""
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    bmin = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    bmax = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    center = 0.5 * (bmin + bmax)
    dims = bmax - bmin
    radius = max(dims.length * 0.5, 0.4)

    # Seat studio floor cleanly beneath the lowest point of the object (or hide for ceiling underside shot!)
    if name == "int_ceiling_truss":
        floor_obj.hide_render = True
        floor_obj.hide_viewport = True
        # Add soft upward fill light so ceiling trusses, air duct & baffles read cleanly from below
        ldata = bpy.data.lights.new("UpFillLight", "AREA")
        ldata.energy = 1200.0
        ldata.color = (0.90, 0.94, 1.00)
        ldata.size = 6.0
        lobj = bpy.data.objects.new("UpFillLight", ldata)
        lobj.location = (2.5, 2.5, 0.2)
        lobj.rotation_euler = (center - lobj.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lobj)
    else:
        floor_obj.location = (0.0, 0.0, bmin.z - 0.004)

    # Choose optimal 3/4 azimuth/elevation per piece geometry (walls/flair face +Y)
    if name == "int_ceiling_truss":
        az_deg, el_deg = 36.0, -26.0
    elif name in ("int_concourse_floor", "found_landing_pad_tile"):
        az_deg, el_deg = 38.0, 38.0
    elif name in ("found_retaining_plinth", "found_plaza_curb_edge"):
        az_deg, el_deg = 40.0, 24.0
    elif name in ("int_modular_stairs", "found_hazard_ramp"):
        az_deg, el_deg = 52.0, 24.0
    else:
        az_deg, el_deg = 32.0, 20.0

    az = math.radians(az_deg)
    el = math.radians(el_deg)
    # Camera looks toward center from (+X, +Y, +Z) hemisphere so +Y exterior front is hero
    view_dir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).normalized()
    # Give tall slender pieces extra headroom so top finials/beacons never clip
    tall_ratio = dims.z / max(dims.x, dims.y, 0.1)
    dist_mult = 2.95 if tall_ratio > 1.35 else 2.60
    dist = radius * dist_mult
    eye = center + view_dir * dist
    cam.location = eye
    cam.rotation_euler = (center - eye).to_track_quat("-Z", "Y").to_euler()


def read_png_as_u8(filepath):
    """Loads a rendered PNG into an (H, W, 3) uint8 numpy array via bpy.data.images."""
    img = bpy.data.images.load(filepath, check_existing=False)
    w, h = img.size[0], img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    arr = pix.reshape(h, w, 4)[::-1, :, :3]  # Blender bottom-up -> image top-down
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def main():
    t0 = time.time()
    os.makedirs(ATOMIC_OUT_DIR, exist_ok=True)

    # Ensure all 28 GLBs + atomic_catalogue.json are freshly exported first
    if "--skip-export" not in sys.argv:
        export_all(out_dir=ATOMIC_OUT_DIR, load_textures=False)

    tile_w, tile_h = 448, 336
    cols = 7
    part_names = list(ATOMIC_PARTS.keys())
    rows = (len(part_names) + cols - 1) // cols
    pad = 10
    header_h = 54
    caption_h = 44

    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = header_h + rows * (tile_h + caption_h) + (rows + 1) * pad
    sheet = np.full((sheet_h, sheet_w, 3), 18, dtype=np.uint8)

    draw_text(
        sheet,
        f"TIER-1 ATOMIC ARCHITECTURAL KIT STUDIO CATALOGUE ({len(part_names)} PARTS | 4.0M X 3.6M SNAP GRID)",
        pad + 4, 16, scale=3, color=(235, 242, 250),
    )

    tmp_render = os.path.join(ATOMIC_OUT_DIR, "_tmp_tile.png")
    print(f"[preview_atomic] Rendering {len(part_names)} studio PBR tiles ({tile_w}x{tile_h}) ...")

    cat_colors = {
        "Wall Bays":            (95, 195, 255),
        "Exterior Flair":       (255, 190, 90),
        "Roof Assemblies":      (145, 235, 165),
        "Foundations & Aprons": (220, 175, 130),
        "Interior Elements":    (205, 165, 255),
    }

    for idx, name in enumerate(part_names):
        ts = time.time()
        clear_scene()
        scene = bpy.context.scene
        cam, floor_obj = setup_studio(scene, tile_w, tile_h)
        obj, col_obj, _ = build_part(name, load_textures=True)
        if col_obj is not None:
            col_obj.hide_render = True
            col_obj.hide_viewport = True

        frame_object(cam, floor_obj, obj, name)
        scene.render.filepath = tmp_render
        bpy.ops.render.render(write_still=True)

        tile_img = read_png_as_u8(tmp_render)
        tris = len(obj.data.loop_triangles)
        spec = ATOMIC_PARTS[name]

        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + caption_h + pad)
        sheet[y0:y0 + tile_h, x0:x0 + tile_w] = tile_img

        # Dark caption strip below each tile with category tag + part name + tri count
        sheet[y0 + tile_h:y0 + tile_h + caption_h, x0:x0 + tile_w] = np.array([26, 30, 38], dtype=np.uint8)
        cc = cat_colors.get(spec["category"], (200, 210, 220))
        draw_text(sheet, f"{idx + 1:02d} {spec['category'].upper()} ({tris} TRIS)", x0 + 8, y0 + tile_h + 6, scale=1, color=cc)
        draw_text(sheet, name, x0 + 8, y0 + tile_h + 21, scale=2, color=(240, 244, 248))

        print(f"  [{idx + 1:2d}/{len(part_names)}] {name:26s} ({tris:5d} tris) rendered in {time.time() - ts:.1f}s")

    if os.path.exists(tmp_render):
        os.remove(tmp_render)

    out_jpg = os.path.join(ATOMIC_OUT_DIR, "sheet_atomic_tier1.jpg")
    write_jpeg_via_sips(out_jpg, sheet, quality=90)
    print(f"[preview_atomic] Wrote studio catalogue sheet -> {out_jpg} ({sheet_w}x{sheet_h}) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
