#!/usr/bin/env python3
"""Studio Contact-Sheet Catalogue Renderer for the Modular `ship_kit` Library (Pillar 1).

Builds 30 individual reusable exterior & interior spacecraft sub-assemblies from
`Tools/blender/ship_kit/`, shades each with the Pass 2 satin-matte 2K PBR Cycles shaders
from `Tools/blender/render_ship_studio.py`, renders auto-framed hero 3/4 studio tiles,
and composites them into a crisp labeled showcase sheet:

  SourceAssets/generated/ship_kit/sheet_ship_kit.jpg
  SourceAssets/generated/ship_kit/kit_manifest.json

Usage (on AWS c7i.4xlarge):
  python3 Tools/cloud_blender.py blender Tools/blender/ship_kit/preview_ship_kit.py \\
    --sync-in SourceAssets/generated/ship_textures \\
    --sync-out SourceAssets/generated/ship_kit \\
    -- --out-dir SourceAssets/generated/ship_kit --tex-dir SourceAssets/generated/ship_textures
"""

import argparse
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Vector

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None
    ImageDraw = None
    ImageFont = None

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_DIR = os.path.dirname(HERE)
if BLENDER_DIR not in sys.path:
    sys.path.insert(0, BLENDER_DIR)

import render_ship_studio as studio
from ship_kit import exterior, geom, interior
from ship_kit.geom import V, mirrored, placed


# ----------------------------------------------------------------------------------------------
# 30 Modular Ship-Kit Sub-Assemblies (6 cols x 5 rows)
# Each entry: (id, label, category, view_dir_blender, build_fn)
# ----------------------------------------------------------------------------------------------

CAT_COLORS = {
    "PROPULSION": (56, 178, 226),
    "WEAPONS":    (232, 114, 52),
    "MEDIVAC":    (220, 58, 62),
    "STRUCTURE":  (148, 164, 186),
    "COCKPIT":    (82, 212, 168),
    "INTERIOR":   (230, 182, 68),
}


def _build_hatch_pitot_fairing():
    with mirrored(False):
        with placed((0.0, -0.35, 0.0)):
            geom.flush_access_hatch(0.36, 0.58, slot="hull_trim")
        with placed((0.0, 0.20, 0.0)):
            exterior.pitot_sensor_probe(scale=1.2)
        with placed((0.0, 0.55, 0.08)):
            exterior.flap_hinge_fairing(length=0.95)


def _build_ramp_actuator_tiedown():
    with mirrored(False):
        with placed((0.0, -0.18, 0.0)):
            interior.ramp_hydraulic_actuator()
        with placed((0.25, 0.25, 0.08)):
            interior.deck_tie_down_ring()
        with placed((0.25, 0.25, 0.55)):
            interior.overhead_grab_strap(drop=0.26)


def _build_bulkhead_wall_bay():
    with mirrored(False):
        interior.pressure_bulkhead(0.0, 0.52, 2.06, cabin_half_w=1.55, ceiling_u=2.36)


def _build_bunk_and_mess():
    with mirrored(False):
        with placed((-0.75, 0.0, 0.0)):
            interior.crew_bunk_module(length=1.95, depth=0.88, height=2.15)
        with placed((1.15, 0.35, 0.0)):
            interior.mess_table_module(length=1.45, width=0.78)


def _build_armory_eva_med():
    with mirrored(False):
        with placed((-0.42, 0.0, 0.0)):
            interior.eva_suit_helmet_rack()
        with placed((0.46, 0.0, 0.72)):
            interior.medkit_wall_station()


def _build_deck_trench():
    with mirrored(False):
        interior.deck_trench_floor(-1.6, 1.6, 1.6, 1.35, lambda f: 1.35)


def _build_ceiling_trough():
    with mirrored(True):
        interior.ceiling_light_trough(f0=-1.6, f1=1.6, ceiling_u=1.0)


def _build_binnacle():
    with mirrored(True):
        interior.cockpit_binnacle_3mfd((5.0, 0.0, 1.37), rng=random.Random(52))


def _build_ramp():
    with mirrored(False):
        exterior.articulated_boarding_ramp(0.0, 4.4, 1.45, 1.45, 2.35, 0.07, 0.24)


def _build_landing_gear():
    with mirrored(False):
        exterior.landing_gear_leg(1.12, twin=True)


def _build_conduits():
    with mirrored(False):
        interior.conduit_bundle_run(V(-1.3, 0.0, 0.0), V(1.3, 0.0, 0.0), count=4, spacing=0.065, spread_dir=(0, 0, 1), clamp_count=4)


KIT_MODULES = [
    # Row 1: Exterior Propulsion & Thermal
    ("nacelle_pod",       "Nacelle Pod",            "PROPULSION", (1.25, -1.55, 0.72), lambda: _single(lambda: exterior.main_thruster_nacelle_pod(scale=1.0))),
    ("hex_thruster",      "Hex Vectoring Thruster", "PROPULSION", (1.30,  1.45, 0.65), lambda: _single(lambda: exterior.hex_vectoring_thruster(width=1.42, height=1.02, depth=0.96))),
    ("raked_intake",      "Raked Turbine Intake",   "PROPULSION", (1.25, -1.60, 0.60), lambda: _single(lambda: exterior.raked_nacelle_intake(width=1.54, height=1.04, depth=0.78))),
    ("rcs_quad",          "RCS Vernier Quad",       "PROPULSION", (1.15, -1.25, 1.10), lambda: _single(lambda: exterior.rcs_vernier_pod(scale=1.0))),
    ("greeble_trench",    "Greeble Service Trench", "PROPULSION", (1.10, -1.30, 1.25), lambda: _single(lambda: exterior.greeble_service_trench(length=1.80, width=0.34, depth=0.06))),
    ("radiator_louver",   "Radiator Louver Bay",    "PROPULSION", (1.15, -1.25, 1.20), lambda: _single(lambda: exterior.radiator_louver_bay(length=1.25, width=0.44, depth=0.045, slats=12))),

    # Row 2: Exterior Weapons & Medivac SAR Swaps
    ("chin_turret",       "Chin Dual Turret",       "WEAPONS",    (1.30, -1.55, 0.55), lambda: _single(lambda: exterior.chin_autocannon_turret(scale=1.0))),
    ("cheek_blaster",     "Cheek Blaster Pod",      "WEAPONS",    (1.35, -1.45, 0.55), lambda: _single(lambda: exterior.cheek_blaster_pod())),
    ("wing_pylon",        "Wing Ordnance Pylon",    "WEAPONS",    (1.40, -1.40, 0.45), lambda: _single(lambda: exterior.wing_ordnance_pylon())),
    ("medivac_radome",    "Medivac SAR Radome",     "MEDIVAC",    (1.25, -1.35, 0.85), lambda: _single(lambda: exterior.medivac_radar_dome(scale=1.0))),
    ("medivac_pod",       "Medivac Evac Pod",       "MEDIVAC",    (1.40, -1.35, 0.50), lambda: _single(lambda: exterior.medivac_evac_pod(scale=1.0))),
    ("sar_searchlight",   "SAR Searchlight Turret", "MEDIVAC",    (1.30, -1.50, 0.55), lambda: _single(lambda: exterior.rescue_searchlight_turret(scale=1.0))),

    # Row 3: Exterior Structure & Landing Hardware
    ("docking_collar",    "Dorsal Docking Collar",  "STRUCTURE",  (1.10, -1.20, 1.25), lambda: _single(lambda: exterior.dorsal_docking_collar())),
    ("comms_mast",        "Faceted Comms Mast",     "STRUCTURE",  (1.35, -1.35, 0.60), lambda: _single(lambda: exterior.faceted_comms_mast(height=0.52))),
    ("landing_gear",      "Articulated Landing Gear","STRUCTURE", (1.35, -1.45, 0.65), _build_landing_gear),
    ("boarding_ramp",     "Two-Leaf Boarding Ramp", "STRUCTURE",  (1.35,  1.45, 0.90), _build_ramp),
    ("micro_fittings",    "Hatch, Pitot & Fairing", "STRUCTURE",  (1.15, -1.25, 1.25), _build_hatch_pitot_fairing),
    ("ramp_actuator",     "Ramp Ram & Tie-Downs",   "STRUCTURE",  (1.35, -1.35, 0.60), _build_ramp_actuator_tiedown),

    # Row 4: Interior Cockpit & Cabin Systems
    ("pilot_seat",        "Pilot Seat + 5-Pt HOTAS","COCKPIT",    (1.35, -1.45, 0.68), lambda: _single(lambda: interior.pilot_command_seat(stick=True))),
    ("mfd_binnacle",      "3-MFD Flight Binnacle",  "COCKPIT",    (0.65,  1.65, 0.72), _build_binnacle),
    ("deck_trench",       "Deck Conduit Trench",    "INTERIOR",   (1.20, -1.35, 1.15), _build_deck_trench),
    ("bulkhead",          "Pressure Bulkhead",      "INTERIOR",   (0.75,  1.65, 0.52), _build_bulkhead_wall_bay),
    ("ceiling_trough",    "Ceiling Light Trough",   "INTERIOR",   (1.20, -1.35, -0.85), _build_ceiling_trough),
    ("conduit_bundle",    "Conduit Bundle + Valve", "INTERIOR",   (1.25, -1.30, 0.75), _build_conduits),

    # Row 5: Interior Multi-Deck Fleet Modules
    ("blast_door",        "Bi-Parting Blast Door",  "INTERIOR",   (0.80, -1.55, 0.55), lambda: _single(lambda: interior.blast_door_assembly(width=1.20, height=2.10, open_frac=0.65))),
    ("stair_flight",      "Deck Stair Flight",      "INTERIOR",   (1.45, -1.25, 0.75), lambda: _single(lambda: interior.stair_flight(steps=10))),
    ("lift_shaft",        "Personnel Lift & Shaft", "INTERIOR",   (1.35, -1.35, 0.65), lambda: _single(lambda: interior.lift_car_and_shaft(width=1.8, length=1.8, shaft_height=4.2))),
    ("reactor_core",      "Fusion Reactor Core",    "INTERIOR",   (1.35, -1.35, 0.55), lambda: _single(lambda: interior.reactor_core_module(radius=0.95, height=3.10))),
    ("bunk_mess",         "Crew Bunk & Mess Pod",   "INTERIOR",   (1.35, -1.45, 0.75), _build_bunk_and_mess),
    ("armory_eva_med",    "EVA Armory & Medkit",    "INTERIOR",   (1.25, -1.45, 0.55), _build_armory_eva_med),
]


def _single(fn):
    with mirrored(False):
        fn()


def load_font(px):
    if ImageFont is None:
        return None
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, px)
            except OSError:
                pass
    return ImageFont.load_default()


def setup_preview_scene(tile_w, tile_h, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = tile_w
    scene.render.resolution_y = tile_h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.25

    # Clean aerospace studio backdrop world
    world = bpy.data.worlds.new("KitWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.042, 0.048, 0.060, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.16, 0.20, 0.27, 1.0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Camera + 3-point studio light rig (repositioned dynamically per module radius)
    cam_data = bpy.data.cameras.new("KitCam")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("KitCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    lights = {}
    for lname, color in (("Key", (1.0, 0.96, 0.91)), ("Rim", (0.64, 0.84, 1.0)), ("Fill", (0.85, 0.92, 1.0))):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.color = color
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lights[lname] = lo

    # Subtle matte studio pedestal floor plane (repositioned below each module's min Z)
    fmesh = bpy.data.meshes.new("KitFloor")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40.0)
    bm.to_mesh(fmesh)
    bm.free()
    fmat = bpy.data.materials.new("KitFloorMat")
    fmat.use_nodes = True
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.050, 0.060, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.56
    fmesh.materials.append(fmat)
    floor_obj = bpy.data.objects.new("KitFloor", fmesh)
    scene.collection.objects.link(floor_obj)

    return cam_obj, lights, floor_obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 30-module ship_kit studio contact sheet.")
    parser.add_argument("--out-dir", default="SourceAssets/generated/ship_kit")
    parser.add_argument("--tex-dir", default="SourceAssets/generated/ship_textures")
    parser.add_argument("--samples", type=int, default=24)
    args = parser.parse_args(argv)

    out_dir = os.path.abspath(args.out_dir)
    tex_dir = os.path.abspath(args.tex_dir)
    os.makedirs(out_dir, exist_ok=True)
    tmp_dir = os.path.join(out_dir, "_tiles")
    os.makedirs(tmp_dir, exist_ok=True)

    t0 = time.time()
    tile_w, tile_h = 384, 276
    cam_obj, lights, floor_obj = setup_preview_scene(tile_w, tile_h, args.samples)
    scene = bpy.context.scene

    rendered_tiles = []
    manifest = {"version": "4.5", "module_count": len(KIT_MODULES), "modules": []}

    for idx, (mod_id, label, cat, view_dir, build_fn) in enumerate(KIT_MODULES):
        ts = time.time()
        geom.reset_state()
        build_fn()
        obj = geom.finish_buckets(f"kit_{mod_id}")
        geom.box_project_uvs(obj.data)
        if geom.DISPLAYS:
            geom.display_uvs(obj)
        geom.trim_uvs(obj)
        geom.bake_wear(obj, rays=False)
        obj.data.calc_loop_triangles()
        tris = len(obj.data.loop_triangles)

        livery = "medivac" if cat == "MEDIVAC" else "vanguard"
        for mat in obj.data.materials:
            if mat and mat.name != "KitFloorMat":
                studio.build_pbr_material(mat, tex_dir, "Wear", livery=livery)

        # Auto-frame bounding sphere cleanly
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        lo = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
        hi = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
        center = (lo + hi) * 0.5
        ext = hi - lo
        radius = max(ext.length * 0.5, 0.12)

        # Floor just underneath module (unless viewing from underneath like ceiling trough)
        if view_dir[2] < 0.0:
            floor_obj.hide_render = True
        else:
            floor_obj.hide_render = False
            floor_obj.location = (center.x, center.y, lo.z - 0.015)

        vdir = Vector(view_dir).normalized()
        dist = radius * 2.55
        cam_obj.location = center + vdir * dist
        cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        cam_obj.data.clip_start = max(0.01, dist * 0.02)
        cam_obj.data.clip_end = max(100.0, dist * 12.0)

        # Scale lights proportionally to module bounding radius
        up_vec = Vector((0, 0, 1))
        right_vec = vdir.cross(up_vec)
        right_vec = right_vec.normalized() if right_vec.length > 1e-4 else Vector((1, 0, 0))
        key_pos = center + (vdir * 0.85 + right_vec * 0.95 + up_vec * (0.95 if view_dir[2] >= 0 else -0.85)).normalized() * (radius * 4.5)
        rim_pos = center + (-vdir * 0.75 - right_vec * 0.95 + up_vec * 0.75).normalized() * (radius * 4.5)
        fill_pos = center + (vdir * 0.65 - right_vec * 1.05 + up_vec * 0.25).normalized() * (radius * 4.5)

        power_scale = max(radius * radius * 22.0, 4.0)
        for lname, lpos, mult in (("Key", key_pos, 18.0), ("Rim", rim_pos, 11.0), ("Fill", fill_pos, 6.5)):
            lo_obj = lights[lname]
            lo_obj.location = lpos
            lo_obj.rotation_euler = (center - lpos).to_track_quat("-Z", "Y").to_euler()
            lo_obj.data.size = max(radius * 2.2, 0.6)
            lo_obj.data.energy = power_scale * mult

        tile_path = os.path.join(tmp_dir, f"{idx:02d}_{mod_id}.png")
        scene.render.filepath = tile_path
        bpy.ops.render.render(write_still=True)

        rendered_tiles.append((tile_path, mod_id, label, cat, tris))
        manifest["modules"].append({
            "id": mod_id,
            "label": label,
            "category": cat,
            "triangles": tris,
            "size_m": [round(ext.x, 2), round(ext.y, 2), round(ext.z, 2)],
        })

        # Clean up module object & unused data
        mesh_data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh_data, do_unlink=True)
        for mat in list(bpy.data.materials):
            if mat.name != "KitFloorMat" and mat.users == 0:
                bpy.data.materials.remove(mat)

        print(f"[ship_kit] [{idx + 1:02d}/{len(KIT_MODULES)}] {label:24s} ({tris:6d} tris) in {time.time() - ts:.2f}s", flush=True)

    # Composite crisp labeled contact sheet via PIL
    cols = 6
    rows = math.ceil(len(rendered_tiles) / cols)
    pad = 14
    header_h = 68
    footer_h = 34
    cell_h = tile_h + footer_h
    sheet_w = pad + cols * (tile_w + pad)
    sheet_h = header_h + pad + rows * (cell_h + pad)

    canvas = Image.new("RGB", (sheet_w, sheet_h), (16, 19, 24))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_sub = load_font(15)
    f_lbl = load_font(15)
    f_tag = load_font(12)

    draw.rectangle([0, 0, sheet_w, header_h], fill=(22, 26, 34))
    draw.line([(0, header_h - 1), (sheet_w, header_h - 1)], fill=(64, 76, 94), width=2)
    draw.text(
        (pad + 4, 12),
        f"SPACEGAME MODULAR SHIP KIT CATALOGUE — {len(KIT_MODULES)} REUSABLE SUB-ASSEMBLIES (PASS 2 SATIN-MATTE 2K PBR)",
        fill=(236, 242, 250),
        font=f_title,
    )
    draw.text(
        (pad + 4, 44),
        "Every module is built from layered sub-components in Tools/blender/ship_kit/ (swappable across Gunship, Medivac SAR & multi-deck capital hulls)",
        fill=(154, 168, 188),
        font=f_sub,
    )

    for idx, (tile_path, mod_id, label, cat, tris) in enumerate(rendered_tiles):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        tile_im = Image.open(tile_path).convert("RGB")
        canvas.paste(tile_im, (x0, y0))
        # Footer bar under tile
        draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + cell_h], fill=(24, 28, 36))
        draw.rectangle([x0, y0, x0 + tile_w, y0 + cell_h], outline=(56, 64, 78), width=1)
        # Category pill top-left
        ccol = CAT_COLORS.get(cat, (160, 172, 190))
        pill_w = 14 + len(cat) * 8
        draw.rectangle([x0 + 6, y0 + 6, x0 + 6 + pill_w, y0 + 25], fill=(14, 17, 22))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 10, y0 + 25], fill=ccol)
        draw.text((x0 + 14, y0 + 9), cat, fill=ccol, font=f_tag)
        # Index + title + triangle count in footer
        draw.text((x0 + 8, y0 + tile_h + 8), f"{idx + 1:02d}. {label}", fill=(235, 240, 248), font=f_lbl)
        tri_str = f"{tris:,} tris"
        draw.text((x0 + tile_w - 8 - len(tri_str) * 7, y0 + tile_h + 10), tri_str, fill=(142, 158, 178), font=f_tag)

    sheet_path = os.path.join(out_dir, "sheet_ship_kit.jpg")
    canvas.save(sheet_path, format="JPEG", quality=92, subsampling=1)

    with open(os.path.join(out_dir, "kit_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")

    # Clean up temporary per-tile PNGs so sync-out stays tidy
    for tile_path, *_ in rendered_tiles:
        try:
            os.remove(tile_path)
        except OSError:
            pass
    try:
        os.rmdir(tmp_dir)
    except OSError:
        pass

    print(f"[ship_kit] DONE ({len(KIT_MODULES)} modules) in {time.time() - t0:.1f}s -> {sheet_path}", flush=True)


if __name__ == "__main__":
    main()
