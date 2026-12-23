#!/usr/bin/env python3
"""Blender 5.2 Builder for `urban_subway_network_kit` (4 Nanite-Ready L_-1 Below-Floor Metro Modules).

`Tools/blender/loc_kit/urban_subway_network_kit.py`

Generates 4 reusable, planet-agnostic subterranean metro/subway modules (plus paired `_c.glb`
colliders and manifest JSON) designed to plug directly into ANY SpaceGame city's multi-layer
transit network (`L_-1` Below-Floor Subway <-> `L_0` Street Portal <-> `L_1` Elevated Magrail):

  1. `sub_tunnel_tube_32m`          (32 x 12 x 6.5 m): Twin-bore concrete/titanium arched metro
     tunnel with twin recessed mag-metro guide rails, central catwalk service spine, structural
     ribs, and illuminated continuous magenta/cyan transit strips.
  2. `sub_station_concourse_32m`    (32 x 18 x 7.5 m): Lit subterranean island-platform metro
     station concourse with platform screen-door ribs, overhead warm ceiling baffles, twin track
     beds, mezzanine overlook, and holographic wayfinding strip.
  3. `sub_entrance_portal_12m`      (12 x 6 x 13.5 m, Z=-9.5..+4.0 m): Sleek glass-and-titanium
     street-level subway entrance pavilion with illuminated canopy + enclosed descending
     escalator/stairwell shaft dropping flush -9.5 m straight into the subterranean station!
  4. `sub_vertical_transfer_core_12m` (12 x 12 x 23.0 m, Z=-9.5..+13.5 m): Multi-level panoramic
     turbolift & escalator interchange shaft physically linking L_-1 Subway <-> L_0 Street <->
     L_1 Elevated Magrail Station!

Canonical material slot names map 1:1 to live UE 5.8 `.uasset` Material Instances in
`Tools/unreal/import_modular_kits.py`.

Usage on Machine #2 (Blender 5.2.1 LTS):
  /opt/blender/blender --background --python Tools/blender/loc_kit/urban_subway_network_kit.py -- \
    --out-dir /mnt/ue58/meridian_iter/subway_kit
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "urban_subway_network_kit"


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.72, emit: float = 0.0) -> Any:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = rough
            if emit > 0.0:
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = rgba
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def _build_materials() -> dict[str, Any]:
    return {
        "sub_concrete_shell": _make_mat("sub_concrete_shell", (0.34, 0.36, 0.40, 1.0), 0.05, 0.82),
        "sub_titanium_frame": _make_mat("sub_titanium_frame", (0.58, 0.62, 0.68, 1.0), 0.82, 0.34),
        "sub_rail_steel": _make_mat("sub_rail_steel", (0.20, 0.22, 0.26, 1.0), 0.88, 0.28),
        "sub_platform_stone": _make_mat("sub_platform_stone", (0.76, 0.74, 0.70, 1.0), 0.0, 0.66),
        "sub_glass_canopy": _make_mat("sub_glass_canopy", (0.28, 0.56, 0.68, 0.55), 0.10, 0.12),
        "sub_emi_magenta": _make_mat("sub_emi_magenta", (0.95, 0.18, 0.72, 1.0), 0.0, 0.20, emit=4.5),
        "sub_emi_warm": _make_mat("sub_emi_warm", (1.00, 0.78, 0.44, 1.0), 0.0, 0.20, emit=3.8),
        "sub_emi_cyan": _make_mat("sub_emi_cyan", (0.15, 0.85, 0.98, 1.0), 0.0, 0.20, emit=4.0),
    }


def _add_box(bm: Any, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat_idx: int) -> None:
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def _box_coordinates(mesh: Any, per_m: float = 0.48) -> None:
    """Texture coordinates from the box around each face, at the scale of the street kits. Without them concrete, stone and
    metal showed one spot of their picture on every wall."""
    uv = mesh.uv_layers.new(name="UVMap").data
    for face in mesh.polygons:
        n = [abs(c) for c in face.normal]
        axis = n.index(max(n))
        for i in face.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            u, v = (-y, z) if axis == 0 else (x, z) if axis == 1 else (x, y)
            uv[i].uv = (u * per_m, v * per_m)


def _finalize_and_export(
    name: str,
    bm_vis: Any,
    bm_col: Any,
    mat_list: list[Any],
    out_dir: Path,
) -> dict[str, Any]:
    _clear_scene()
    # Re-create materials cleanly in fresh scene
    fresh_mats = _build_materials()
    ordered_mats = [fresh_mats[m] for m in mat_list]

    # Visual mesh
    bmesh.ops.triangulate(bm_vis, faces=bm_vis.faces[:])
    mesh_v = bpy.data.meshes.new(name)
    bm_vis.to_mesh(mesh_v)
    bm_vis.free()
    _box_coordinates(mesh_v)
    for m in ordered_mats:
        mesh_v.materials.append(m)
    obj_v = bpy.data.objects.new(name, mesh_v)
    bpy.context.scene.collection.objects.link(obj_v)

    xs = [v.co.x for v in mesh_v.vertices]
    ys = [v.co.y for v in mesh_v.vertices]
    zs = [v.co.z for v in mesh_v.vertices]
    bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
    bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
    v_tris = len(mesh_v.polygons)

    out_dir.mkdir(parents=True, exist_ok=True)
    vis_glb = out_dir / f"{name}.glb"
    bpy.ops.object.select_all(action="DESELECT")
    obj_v.select_set(True)
    bpy.context.view_layer.objects.active = obj_v
    bpy.ops.export_scene.gltf(
        filepath=str(vis_glb),
        export_format="GLB",
        use_selection=True,
        export_materials="EXPORT",
        export_yup=True,
    )

    # Collision mesh
    _clear_scene()
    bmesh.ops.triangulate(bm_col, faces=bm_col.faces[:])
    mesh_c = bpy.data.meshes.new(f"{name}_c")
    bm_col.to_mesh(mesh_c)
    bm_col.free()
    c_tris = len(mesh_c.polygons)
    obj_c = bpy.data.objects.new(f"{name}_c", mesh_c)
    bpy.context.scene.collection.objects.link(obj_c)
    col_glb = out_dir / f"{name}_c.glb"
    bpy.ops.object.select_all(action="DESELECT")
    obj_c.select_set(True)
    bpy.context.view_layer.objects.active = obj_c
    bpy.ops.export_scene.gltf(
        filepath=str(col_glb),
        export_format="GLB",
        use_selection=True,
        export_materials="NONE",
        export_yup=True,
    )

    print(f"[urban_subway_network_kit] {name:34s} | vis={v_tris:5d} tris | col={c_tris:4d} tris | bounds={bmin}..{bmax}", flush=True)
    return {
        "id": name,
        "name": name,
        "category": "urban_subway_network",
        "visual_glb": f"SourceAssets/generated/loc_kit/urban_subway_network_kit/{name}.glb",
        "collision_glb": f"{name}_c.glb",
        "triangles": v_tris,
        "collision_triangles": c_tris,
        "bounds_min": bmin,
        "bounds_max": bmax,
        "material_slots": list(mat_list),
    }


def build_sub_tunnel_tube_32m(out_dir: Path) -> dict[str, Any]:
    mats = ["sub_concrete_shell", "sub_titanium_frame", "sub_rail_steel", "sub_emi_magenta", "sub_emi_cyan"]
    bm, col = bmesh.new(), bmesh.new()
    # Floor slab, ceiling crown, outer side walls (32 m along X, 12 m wide along Y, 6.5 m tall)
    _add_box(bm, 0.0, 0.0, 0.30, 32.2, 12.0, 0.60, 0)
    _add_box(bm, 0.0, 0.0, 6.20, 32.2, 11.4, 0.60, 0)
    _add_box(bm, 0.0, -5.65, 3.25, 32.2, 0.70, 5.90, 0)
    _add_box(bm, 0.0, +5.65, 3.25, 32.2, 0.70, 5.90, 0)
    # Central divider spine & service catwalk
    _add_box(bm, 0.0, 0.0, 1.05, 32.2, 1.20, 0.90, 0)
    # Structural arch ribs every 4 m
    for rx in (-14.0, -10.0, -6.0, -2.0, 2.0, 6.0, 10.0, 14.0):
        _add_box(bm, rx, -5.15, 3.25, 0.45, 0.40, 5.40, 1)
        _add_box(bm, rx, +5.15, 3.25, 0.45, 0.40, 5.40, 1)
        _add_box(bm, rx, 0.0, 5.78, 0.45, 10.6, 0.35, 1)
        _add_box(bm, rx, 0.0, 3.55, 0.40, 0.50, 4.40, 1)
    # Twin mag-metro guideway rails (northbound + southbound tracks at Y = ±2.8 m)
    for ty in (-2.80, +2.80):
        _add_box(bm, 0.0, ty, 0.72, 32.2, 1.85, 0.24, 2)
        _add_box(bm, 0.0, ty - 0.78, 0.92, 32.2, 0.16, 0.22, 1)
        _add_box(bm, 0.0, ty + 0.78, 0.92, 32.2, 0.16, 0.22, 1)
        _add_box(bm, 0.0, ty, 0.86, 32.2, 0.28, 0.06, 4)
    # Continuous vivid-magenta transit guide strips along upper tunnel walls & crown
    _add_box(bm, 0.0, -5.22, 4.85, 32.2, 0.12, 0.22, 3)
    _add_box(bm, 0.0, +5.22, 4.85, 32.2, 0.12, 0.22, 3)
    _add_box(bm, 0.0, 0.0, 6.52, 32.2, 2.40, 0.12, 3)  # Top identification ribbon for cutaway clarity!

    _add_box(col, 0.0, 0.0, 3.25, 32.0, 12.0, 6.5, 0)
    return _finalize_and_export("sub_tunnel_tube_32m", bm, col, mats, out_dir)


def build_sub_station_concourse_32m(out_dir: Path) -> dict[str, Any]:
    mats = ["sub_concrete_shell", "sub_titanium_frame", "sub_rail_steel", "sub_platform_stone", "sub_emi_magenta", "sub_emi_warm"]
    bm, col = bmesh.new(), bmesh.new()
    # Main station box (32 x 18 x 7.5 m)
    _add_box(bm, 0.0, 0.0, 0.30, 32.2, 18.0, 0.60, 0)
    _add_box(bm, 0.0, 0.0, 7.20, 32.2, 18.0, 0.60, 0)
    _add_box(bm, 0.0, -8.65, 3.75, 32.2, 0.70, 6.90, 0)
    _add_box(bm, 0.0, +8.65, 3.75, 32.2, 0.70, 6.90, 0)
    # Central island platform (32 x 7.2 m, top at Z=1.35 m)
    _add_box(bm, 0.0, 0.0, 0.98, 30.0, 7.20, 0.75, 3)
    # Platform screen-door titanium ribs + warm safety strips
    for rx in (-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0):
        _add_box(bm, rx, -3.45, 3.90, 0.45, 0.35, 5.90, 1)
        _add_box(bm, rx, +3.45, 3.90, 0.45, 0.35, 5.90, 1)
        _add_box(bm, rx, 0.0, 6.72, 0.45, 16.6, 0.38, 1)
    _add_box(bm, 0.0, -3.55, 1.38, 30.0, 0.16, 0.06, 5)
    _add_box(bm, 0.0, +3.55, 1.38, 30.0, 0.16, 0.06, 5)
    # Twin track bays flanking the island platform (Y = ±5.8 m)
    for ty in (-5.80, +5.80):
        _add_box(bm, 0.0, ty, 0.72, 32.2, 2.10, 0.24, 2)
        _add_box(bm, 0.0, ty - 0.82, 0.92, 32.2, 0.16, 0.22, 1)
        _add_box(bm, 0.0, ty + 0.82, 0.92, 32.2, 0.16, 0.22, 1)
    # Lit ceiling warm light coffers + exterior magenta roof collar
    for cx in (-10.0, -3.3, 3.3, 10.0):
        _add_box(bm, cx, 0.0, 6.82, 4.2, 2.2, 0.14, 5)
    _add_box(bm, 0.0, 0.0, 7.58, 31.6, 17.4, 0.18, 4)

    _add_box(col, 0.0, 0.0, 3.75, 32.0, 18.0, 7.5, 0)
    return _finalize_and_export("sub_station_concourse_32m", bm, col, mats, out_dir)


def build_sub_entrance_portal_12m(out_dir: Path) -> dict[str, Any]:
    mats = ["sub_concrete_shell", "sub_titanium_frame", "sub_platform_stone", "sub_glass_canopy", "sub_emi_magenta", "sub_emi_warm"]
    bm, col = bmesh.new(), bmesh.new()
    # Street-level architectural glass & titanium entrance canopy (Z = 0.0..+3.8 m, 12 x 6 m)
    _add_box(bm, 0.0, 0.0, 0.12, 12.0, 6.0, 0.24, 2)
    # Side portal pillars & sleek cantilevered roof
    for px in (-5.5, -1.8, +1.8, +5.5):
        _add_box(bm, px, -2.65, 1.85, 0.36, 0.36, 3.50, 1)
        _add_box(bm, px, +2.65, 1.85, 0.36, 0.36, 3.50, 1)
    _add_box(bm, 0.0, 0.0, 3.65, 12.4, 6.4, 0.32, 1)
    _add_box(bm, 0.0, 0.0, 3.46, 11.4, 5.4, 0.12, 3)
    # Illuminated METRO sign fascia around canopy edge
    _add_box(bm, 0.0, -3.22, 3.65, 11.8, 0.14, 0.26, 4)
    _add_box(bm, 0.0, +3.22, 3.65, 11.8, 0.14, 0.26, 4)
    # Descending escalator / stair shaft dropping cleanly -9.5 m straight into L_-1 station!
    _add_box(bm, 0.0, 0.0, -4.75, 10.6, 4.8, 9.50, 0)
    # Stepped descending stairwell ribs & warm handrail strip
    for i in range(12):
        sx = -4.2 + i * 0.76
        sz = -0.35 - i * 0.76
        _add_box(bm, sx, 0.0, sz, 0.78, 3.6, 0.28, 2)
    _add_box(bm, 0.0, -2.05, -4.5, 9.8, 0.16, 0.22, 5)
    _add_box(bm, 0.0, +2.05, -4.5, 9.8, 0.16, 0.22, 5)
    # Bottom mezzanine collar connecting into subterranean concourse
    _add_box(bm, 0.0, 0.0, -9.25, 11.6, 5.6, 0.50, 4)

    _add_box(col, 0.0, 0.0, 1.85, 12.0, 6.0, 3.7, 0)
    _add_box(col, 0.0, 0.0, -4.75, 10.6, 4.8, 9.5, 0)
    return _finalize_and_export("sub_entrance_portal_12m", bm, col, mats, out_dir)


def build_sub_vertical_transfer_core_12m(out_dir: Path) -> dict[str, Any]:
    mats = ["sub_concrete_shell", "sub_titanium_frame", "sub_glass_canopy", "sub_emi_magenta", "sub_emi_cyan", "sub_emi_warm"]
    bm, col = bmesh.new(), bmesh.new()
    # Full vertical interchange core linking L_-1 (-9.5 m) <-> L_0 (0.0 m) <-> L_1 (+13.5 m)
    _add_box(bm, 0.0, 0.0, 2.0, 8.8, 8.8, 23.0, 2)
    # Corner titanium structural megacolumns
    for cx in (-4.4, +4.4):
        for cy in (-4.4, +4.4):
            _add_box(bm, cx, cy, 2.0, 1.10, 1.10, 23.4, 1)
    # 3 distinct architectural transfer floor plates (L_-1 Subway, L_0 Street, L_1 Elevated Magrail)
    _add_box(bm, 0.0, 0.0, -9.20, 12.0, 12.0, 0.65, 0)
    _add_box(bm, 0.0, 0.0, +0.18, 12.0, 12.0, 0.45, 0)
    _add_box(bm, 0.0, 0.0, +12.6, 12.0, 12.0, 0.65, 0)
    # Color-coded horizontal transit rings (Magenta L_-1 subway, Warm L_0 street, Cyan L_1 elevated magrail!)
    _add_box(bm, 0.0, 0.0, -8.80, 12.2, 12.2, 0.22, 3)
    _add_box(bm, 0.0, 0.0, +0.46, 12.2, 12.2, 0.18, 5)
    _add_box(bm, 0.0, 0.0, +13.0, 12.2, 12.2, 0.24, 4)
    # Central illuminated turbolift core
    _add_box(bm, 0.0, 0.0, 2.0, 3.2, 3.2, 22.6, 1)
    _add_box(bm, 0.0, 0.0, 6.2, 3.5, 3.5, 2.6, 5)

    _add_box(col, 0.0, 0.0, 2.0, 10.0, 10.0, 23.0, 0)
    return _finalize_and_export("sub_vertical_transfer_core_12m", bm, col, mats, out_dir)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)

    t0 = time.time()
    parts = [
        build_sub_tunnel_tube_32m(args.out_dir),
        build_sub_station_concourse_32m(args.out_dir),
        build_sub_entrance_portal_12m(args.out_dir),
        build_sub_vertical_transfer_core_12m(args.out_dir),
    ]
    mf = {
        "kit_id": "urban_subway_network_kit",
        "display_name": "Universal L_-1 Subterranean Subway & Multi-Layer Vertical Transfer Kit",
        "ue_content_folder": "/Game/Art/Modular/urban_subway_network_kit",
        "part_count": len(parts),
        "total_triangles": sum(p["triangles"] for p in parts),
        "parts": parts,
    }
    mf_path = args.out_dir / "urban_subway_network_kit_manifest.json"
    mf_path.write_text(json.dumps(mf, indent=2), encoding="utf-8")
    print(f"[urban_subway_network_kit] Wrote {mf_path} ({len(parts)} parts, {mf['total_triangles']} tris) in {time.time() - t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
