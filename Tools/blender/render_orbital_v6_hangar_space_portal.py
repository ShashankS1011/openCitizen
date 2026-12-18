#!/usr/bin/env python3
"""Renders TWO full-res (1600x900) Star Citizen cinematic views of the Orbital V6 Megascale
Capital Hangar Bay embedded seamlessly into the outer rim of the 530m flat terraced orbital ring:
  1. `orbital_v6_hangar_from_space.jpg` — Looking FROM DEEP SPACE straight INTO the glowing open
     Capital Hangar Bay (and through to the Galleria Concourse!), framed by the 530m ring rim,
     docking collars, landing guide prongs, and planetary horizon.
  2. `orbital_v6_hangar_to_space.jpg`   — Standing INSIDE the Capital Hangar Bay looking straight
     OUT through the towering 34m x 15m open hangar mouth into star-studded space, glowing curved
     planet limb, sweeping station ring & outrigger dock arm!
  3. `orbital_v6_hangar_portal_pair.jpg` — Stacked/paired presentation sheet.
"""

from __future__ import annotations

import math
import os
import sys
import tempfile
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
for p in (str(HERE), str(LOC_KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import assemble_orbital_tier3_interiors as t3_int  # noqa: E402
import assemble_orbital_v5_stations as v5_asm  # noqa: E402
import assemble_orbital_v6_megascale_stations as v6_asm  # noqa: E402
import orbital_v4_specialty_kit as orb4  # noqa: E402
import orbital_v5_kit as orb5  # noqa: E402
import preview_city_interior_matcher as pcim  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

LOC_ROOT = PROJECT / "SourceAssets" / "generated" / "loc_kit"
OUT_DIR = PROJECT / "SourceAssets" / "generated" / "tier3_sheets"


def _import_rebound(glb: Path, rich_mats: dict[str, bpy.types.Material], pbr_theme: str = "underworld") -> bpy.types.Mesh:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imp = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    pcim.apply_manifest_pbr_to_imported_glb(str(glb), imp, theme=pbr_theme)
    if len(imp) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in imp:
            o.select_set(True)
        bpy.context.view_layer.objects.active = imp[0]
        bpy.ops.object.join()
        md = bpy.context.active_object.data
    else:
        md = imp[0].data
    for mi in range(len(md.materials)):
        m = md.materials[mi]
        if m is None or m.name.startswith(("Sem_", "T3_", "M_Lux", "M_Mkt", "M_Und", "M_Kh")):
            continue
        resolved = t3_int._resolve_rich_material(m.name, rich_mats, existing_mat=m, pbr_theme=pbr_theme)
        if resolved is not None:
            md.materials[mi] = resolved
    for o in bpy.data.objects:
        if o not in before:
            bpy.data.objects.remove(o, do_unlink=True)
    return md


def _add_area(name: str, loc: tuple[float, float, float], sx: float, sy: float, energy: float, col: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")


def _carve_box_from_obj(obj: bpy.types.Object, bmin: Vector, bmax: Vector) -> None:
    """Removes any faces of `obj` whose world-space center falls inside `[bmin, bmax]`
    so the outer ring arc cleanly opens into the embedded Capital Hangar Bay with ZERO clipping!"""
    md = obj.data.copy()
    obj.data = md
    mw = obj.matrix_world
    bm = bmesh.new()
    bm.from_mesh(md)
    to_del = []
    for f in bm.faces:
        wc = mw @ f.calc_center_median()
        if (bmin.x <= wc.x <= bmax.x) and (bmin.y <= wc.y <= bmax.y) and (bmin.z <= wc.z <= bmax.z):
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.to_mesh(md)
    bm.free()


def render_hangar_space_portal(samples: int = 44, res_w: int = 1600, res_h: int = 900) -> None:
    # 1. Setup cinematic pitch-black starfield Cycles scene (Arden lush oceanic-clouded planet!)
    planet_top = (0.18, 0.42, 0.64)
    planet_hor = (0.76, 0.88, 1.00)
    v5_asm.setup_cinematic_orbital_scene(res_w, res_h, samples=samples, planet_top=planet_top, planet_horizon=planet_hor)
    sc = bpy.context.scene
    sc.view_settings.exposure = 0.08

    rich_mats = t3_int._build_all_rich_materials()
    mesh_cache: dict[Path, bpy.types.Mesh] = {}

    def _get_mesh(p: Path) -> bpy.types.Mesh:
        if p not in mesh_cache:
            mesh_cache[p] = _import_rebound(p, rich_mats)
        return mesh_cache[p]

    # 2. Assemble the full Everus Megascale Highport exterior station around `(0, 0, 0)`!
    #    Uses the NEW surgical `orb6_mega_ring_arc_90deg_hangar_cutout` + sleek beveled `orb6_mega_hangar_rim_collar`!
    everus = v6_asm.get_megascale_stations()["everus_megascale_highport"]
    ext_objs: list[bpy.types.Object] = []
    for idx, part in enumerate(everus["parts"]):
        glb = v6_asm._glb_path(part["kit"], part["id"])
        md = _get_mesh(glb)
        obj = bpy.data.objects.new(f"ext_{idx:02d}_{part['tag']}", md)
        sc.collection.objects.link(obj)
        obj.location = Vector(part["pos"])
        rx, ry, rz = part["rot"]
        obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        s = float(part["scale"])
        obj.scale = Vector((s, s, s))
        ext_objs.append(obj)

    bpy.context.view_layer.update()

    # 3. Embed the REAL 104k-tri Capital Hangar Bay + 79k-tri Galleria Concourse flush into the pre-carved West rim!
    hx, hy, hz = -248.0, 0.0, -9.0
    floor_z = hz + 0.36

    # Place Capital Hangar Bay (`orb4_capital_hangar_bay_64m`)
    hangar_md = _get_mesh(LOC_ROOT / "orbital_v4_specialty_kit" / "orb4_capital_hangar_bay_64m.glb")
    hangar_obj = bpy.data.objects.new("Hero_Capital_Hangar", hangar_md)
    sc.collection.objects.link(hangar_obj)
    hangar_obj.location = Vector((hx, hy, hz))

    # Place Pressurized Galleria Concourse (`orb4_pressurized_galleria_concourse_48m`) flush at East hangar portal!
    gall_md = _get_mesh(LOC_ROOT / "orbital_v4_specialty_kit" / "orb4_pressurized_galleria_concourse_48m.glb")
    gall_obj = bpy.data.objects.new("Hero_Galleria_Concourse", gall_md)
    sc.collection.objects.link(gall_obj)
    gall_obj.location = Vector((hx + 56.0, hy, hz + 0.04))

    # 4. Dress the Hangar Apron & Galleria with our FULL V6.5 Tier-3 MicroKit props!
    #    Interior complex offset: hangar center (-56, 0, 0) -> (hx, hy, floor_z) => dx = hx + 56.0, dy = hy, dz = floor_z
    dx, dy, dz = hx + 56.0, hy, floor_z
    for i, pr in enumerate(t3_int.TIER3_MICROKIT_PROPS):
        px, py, pz = pr["pos"]
        # Place all Hangar & Galleria props (X in [-88, +24])!
        if px > 24.0:
            continue
        gp = LOC_ROOT / pr["kit"] / f"{pr['id']}.glb"
        if gp.exists():
            pm = _get_mesh(gp)
            po = bpy.data.objects.new(f"prop_{i:02d}_{pr['id']}", pm)
            sc.collection.objects.link(po)
            po.location = Vector((px + dx, py + dy, pz + dz))
            po.rotation_euler = Euler((0.0, 0.0, math.radians(pr["rot_z"])), "XYZ")
            sc_v = float(pr["scale"])
            po.scale = Vector((sc_v, sc_v, sc_v))

    # 5. Place our real V7 Fighter (`kestrel_v7`) cleanly on final approach right outside the hangar mouth for scale!
    ship_glb = PROJECT / "SourceAssets" / "generated" / "ships_v7" / "kestrel_v7" / "kestrel_v7.glb"
    if ship_glb.exists():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(ship_glb))
        ship_objs = [o for o in bpy.data.objects if o not in before]
        # Parent into an empty so we can pose cleanly on final approach off to starboard-upper outside mouth!
        ship_root = bpy.data.objects.new("Approaching_Kestrel_V7", None)
        sc.collection.objects.link(ship_root)
        for o in ship_objs:
            if o.parent is None:
                o.parent = ship_root
        ship_root.location = Vector((-328.0, 19.0, hz + 8.8))
        # Nose pointing toward the hangar (+X) with a slight dramatic bank!
        ship_root.rotation_euler = Euler((math.radians(6.0), math.radians(-3.0), math.radians(-16.0)), "XYZ")

    # 6. Dramatic Orbital Space Sun + Warm Hangar Interior Flight Deck Lighting + Galleria Glow!
    v5_asm._add_sun("SolarKey", (0.52, -0.68, -0.52), 5.2, (1.00, 0.94, 0.86), angle_deg=0.9)
    v5_asm._add_sun("PlanetBounce", (-0.40, 0.55, 0.72), 1.65, planet_hor, angle_deg=24.0)
    # Warm golden practical interior hangar ceiling bays + cool cyan approach mouth light!
    _add_area("L_Hangar_Fore",  (hx - 14.0, 0.0, hz + 18.2), 20.0, 22.0, 18000.0, (1.00, 0.88, 0.72))
    _add_area("L_Hangar_Aft",   (hx + 14.0, 0.0, hz + 18.2), 22.0, 22.0, 22000.0, (1.00, 0.90, 0.76))
    _add_area("L_Hangar_Mouth", (hx - 29.0, 0.0, hz + 12.5), 6.0,  26.0, 6200.0,  (0.32, 0.84, 1.00))
    _add_area("L_Galleria_W",   (hx + 46.0, 0.0, hz + 11.2), 18.0, 12.0, 15000.0, (1.00, 0.92, 0.80))
    _add_area("L_Galleria_E",   (hx + 66.0, 0.0, hz + 11.2), 18.0, 12.0, 14000.0, (1.00, 0.92, 0.80))

    planet_obj = v5_asm._create_planet_backdrop(planet_top, planet_hor)
    planet_obj.scale = Vector((2.6, 2.6, 2.6))

    cd = bpy.data.cameras.new("PortalCam")
    cd.clip_start = 0.2
    cd.clip_end = 80000.0
    co = bpy.data.objects.new("PortalCam", cd)
    sc.collection.objects.link(co)
    sc.camera = co

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rendered_rgbs: list[tuple[str, np.ndarray]] = []

    shots = [
        {
            "filename": "orbital_v6_hangar_from_space.jpg",
            "title": "1. LOOKING INTO THE CAPITAL HANGAR FROM SPACE (530M MEGASCALE RING RIM APPROACH)",
            "loc": Vector((-376.0, -44.0, hz + 17.0)),
            "target": Vector((-262.0, 4.0, hz + 6.0)),
            "lens": 27.0,
            "planet_offset": (14000.0, 4200.0, -6800.0),  # Planet sweeping low-right behind station!
        },
        {
            "filename": "orbital_v6_hangar_to_space.jpg",
            "title": "2. LOOKING OUT OF THE CAPITAL HANGAR INTO SPACE (FLIGHT DECK LAUNCH VIEW)",
            "loc": Vector((-222.0, -6.5, floor_z + 4.4)),
            "target": Vector((-310.0, 4.0, floor_z + 5.8)),
            "lens": 24.0,
            "planet_offset": (13500.0, -2800.0, -4800.0),  # Glowing curved planet horizon sweeping dramatically outside the open mouth!
        },
    ]

    with tempfile.TemporaryDirectory() as tmpd:
        for shot in shots:
            cd.lens = shot["lens"]
            co.location = shot["loc"]
            fwd = (shot["target"] - shot["loc"]).normalized()
            co.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()

            right = fwd.cross(Vector((0.0, 0.0, 1.0)))
            if right.length < 1e-4:
                right = Vector((1.0, 0.0, 0.0))
            right.normalize()
            up = right.cross(fwd).normalized()
            df, dr, du = shot["planet_offset"]
            planet_obj.location = shot["target"] + fwd * df + right * dr + up * du

            out_png = os.path.join(tmpd, shot["filename"].replace(".jpg", ".png"))
            sc.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(out_png)
            px = np.asarray(img.pixels[:], dtype=np.float32).reshape((res_h, res_w, 4))
            rgb = np.flipud(np.clip(px[:, :, :3] * 255.0, 0, 255).astype(np.uint8))

            # Save full-res standalone hero JPEG!
            out_jpg = OUT_DIR / shot["filename"]
            prev_fmt = sc.render.image_settings.file_format
            sc.render.image_settings.file_format = "JPEG"
            sc.render.image_settings.quality = 92
            img.save_render(str(out_jpg), scene=sc)
            sc.render.image_settings.file_format = prev_fmt
            bpy.data.images.remove(img)
            rendered_rgbs.append((shot["title"], rgb))
            print(f"[hangar_portal] Saved -> {out_jpg} ({out_jpg.stat().st_size // 1024} KB)")

    # Compose clean stacked 2-panel presentation sheet!
    header_h, panel_hdr_h, pad = 54, 30, 12
    sheet_w = pad * 2 + res_w
    sheet_h = header_h + pad + 2 * (panel_hdr_h + res_h + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (8, 11, 16), dtype=np.uint8)
    canvas[:header_h, :, :] = (14, 20, 30)
    qa._draw_text_np(
        canvas, 18, 17,
        "ORBITAL V6 MEGASCALE CAPITAL HANGAR PORTAL | LOOKING INTO HANGAR FROM SPACE & OUT TO SPACE",
        color=(234, 242, 250), scale=2,
    )
    for row, (title, rgb) in enumerate(rendered_rgbs):
        y0 = header_h + pad + row * (panel_hdr_h + res_h + pad)
        canvas[y0 : y0 + panel_hdr_h, pad : pad + res_w] = (18, 26, 38)
        qa._draw_text_np(canvas, pad + 10, y0 + 9, title, color=(226, 236, 248), scale=1)
        canvas[y0 + panel_hdr_h : y0 + panel_hdr_h + res_h, pad : pad + res_w] = rgb

    pair_out = OUT_DIR / "orbital_v6_hangar_portal_pair.jpg"
    sh_img = bpy.data.images.new("HangarPortalPair", width=sheet_w, height=sheet_h, alpha=False)
    rgba = np.ones((sheet_h, sheet_w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.flipud(canvas).astype(np.float32) / 255.0
    sh_img.pixels.foreach_set(rgba.ravel())
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    sh_img.save_render(str(pair_out), scene=sc)
    bpy.data.images.remove(sh_img)
    print(f"[hangar_portal] Saved paired sheet -> {pair_out} ({pair_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    render_hangar_space_portal(samples=44)
