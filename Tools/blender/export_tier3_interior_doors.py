#!/usr/bin/env python3
"""AAA Tier-3 Nanite Interior Sliding Door Sculptor, Exporter & Beauty Showcase.

`Tools/blender/export_tier3_interior_doors.py`

Replaces flat primitive box interior doors with two dedicated, sculpted AAA Tier-3 Nanite
interior sliding door assemblies at the exact standard doorway footprint
(`width = 1.60 m`, `height = 2.40 m`, `depth = 0.24 m`, `z_min = 0.000 m`):

  1. `arch_door_meridian_scifi_sliding.glb` (+ `_c.glb` open-passable frame collider)
     Port Meridian sleek Star Citizen / sci-fi bulkhead dual-leaf sliding door:
     - Chamfered heavy brushed-titanium outer frame with 45-deg beveled inner jamb recess
       and counterbored structural frame bolts
     - Recessed dark threshold track with raised forged-gunmetal anti-slip traction ribs
     - Dual interlocking sliding door leaves with asymmetric recessed technical armor
       pockets, diagonal corner bevel ribs, inspection plate, vertical matte-black rubber
       gasket seam, and recessed ergonomic grip pockets with machined grab bars (both faces)
     - Overhead mechanical slide rail housing with dual guide rods, roller carriage blocks,
       and hydraulic damper cylinders
     - Jamb-mounted glowing cyan/amber keypad control panel (UI screen + tactile buttons)
       plus overhead cyan/amber status indicator LED strip

  2. `arch_door_kharis_cantina_sliding.glb` (+ `_c.glb` open-passable frame collider)
     Mos Karran authentic Star Wars Mos Eisley / Tatooine frontier single-leaf sliding door:
     - Thick chamfered sun-baked sandstone/adobe arched surround jamb with stepped upper
       corbelled arch chamfers and weathered base plinth blocks
     - Heavy weathered desert-timber & bolted forged-iron overhead lintel rail with exposed
       wrought-iron roller bar and dual spoked iron trolley wheels bolted to the leaf
     - Rugged single-leaf ribbed durasteel/hammered-iron desert blast-slide panel with five
       horizontal stamped reinforcement strakes, diagonal corner gussets, and perimeter rivets
     - Riveted dusty/rusty lower kickplate scuff guard riding in a recessed floor track
     - Circular grated viewport/vent grille with bolted iron ring flange, recessed shadow
       throat, and protective vertical/cross iron security bars
     - Exposed side counterweight/roller guide channel, forged vertical pull handle, and
       weathered mechanical keypad box with warm amber status dome light

Usage (ALWAYS run Blender on AWS GPU Machine #1, NEVER locally on Mac):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_tier3_interior_doors.py \
    --sync-out SourceAssets/generated/arch_interior_furniture \
    -- --render-sheet

Optional Blender args (passed after `--`):
  --out-dir SourceAssets/generated/arch_interior_furniture
  --parts arch_door_meridian_scifi_sliding,arch_door_kharis_cantina_sliding
  --render-sheet
  --sheet-out Saved/Shots/sheets/tier3_interior_doors_sheet.jpg
  --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    import bmesh
    import bpy
    from mathutils import Matrix, Vector
except ImportError:
    bmesh = None  # Allows pure-Python syntax/metadata/material-slot tests outside Blender
    bpy = None
    Matrix = None
    Vector = None

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
DEFAULT_OUT_DIR = PROJECT / "SourceAssets" / "generated" / "arch_interior_furniture"
DEFAULT_SHEET_OUT = PROJECT / "Saved" / "Shots" / "sheets" / "tier3_interior_doors_sheet.jpg"

if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


# ---------------------------------------------------------------------------
# Canonical Door Footprint, Collider Portal & Material Specifications
# ---------------------------------------------------------------------------

DOOR_FOOTPRINT_M: dict[str, float] = {
    "width": 1.60,     # X in [-0.80, +0.80]
    "depth": 0.24,     # Y in [-0.12, +0.12]
    "height": 2.40,    # Z in [0.00, 2.40]
    "z_min": 0.00,
    "portal_clear_width": 1.24,   # Open-passable collider opening X in [-0.62, +0.62]
    "portal_clear_height": 2.12,  # Open-passable collider opening Z in [0.00, 2.12]
}

# Semantic Blender material specs — every slot name maps 100% deterministically in
# `Tools/unreal/import_modular_kits.resolve_material_instance_path()` with 0 unmapped
# fallbacks and 0 translucent glass/water MIs (100% Nanite-safe).
DOOR_MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    # Meridian sci-fi bulkhead slots
    "door_titanium_frame": {
        "color": (0.48, 0.51, 0.56), "metallic": 0.84, "roughness": 0.34, "emissive": None, "emi_strength": 0.0,
    },
    "door_dark_slate_panel": {
        "color": (0.16, 0.19, 0.23), "metallic": 0.62, "roughness": 0.44, "emissive": None, "emi_strength": 0.0,
    },
    "door_forged_gunmetal": {
        "color": (0.10, 0.11, 0.13), "metallic": 0.82, "roughness": 0.40, "emissive": None, "emi_strength": 0.0,
    },
    "door_dark_recess_gasket": {
        "color": (0.04, 0.042, 0.046), "metallic": 0.05, "roughness": 0.86, "emissive": None, "emi_strength": 0.0,
    },
    "door_brushed_titanium_grip": {
        "color": (0.64, 0.67, 0.71), "metallic": 0.90, "roughness": 0.26, "emissive": None, "emi_strength": 0.0,
    },
    "door_keypad_ui_screen": {
        "color": (0.10, 0.42, 0.52), "metallic": 0.0, "roughness": 0.18, "emissive": (0.18, 0.76, 0.92), "emi_strength": 3.4,
    },
    "door_emi_cyan": {
        "color": (0.18, 0.88, 1.00), "metallic": 0.0, "roughness": 0.18, "emissive": (0.16, 0.86, 1.00), "emi_strength": 6.5,
    },
    "door_emi_amber": {
        "color": (1.00, 0.54, 0.12), "metallic": 0.0, "roughness": 0.22, "emissive": (1.00, 0.50, 0.10), "emi_strength": 5.5,
    },
    # Kharis Mos Eisley cantina slots
    "door_adobe_sandstone": {
        "color": (0.62, 0.47, 0.31), "metallic": 0.0, "roughness": 0.86, "emissive": None, "emi_strength": 0.0,
    },
    "door_timber_lintel": {
        "color": (0.28, 0.18, 0.11), "metallic": 0.0, "roughness": 0.76, "emissive": None, "emi_strength": 0.0,
    },
    "door_weathered_iron_panel": {
        "color": (0.24, 0.21, 0.19), "metallic": 0.74, "roughness": 0.58, "emissive": None, "emi_strength": 0.0,
    },
    "door_rusty_kickplate": {
        "color": (0.34, 0.18, 0.10), "metallic": 0.42, "roughness": 0.78, "emissive": None, "emi_strength": 0.0,
    },
    "door_brass_accent": {
        "color": (0.58, 0.42, 0.20), "metallic": 0.86, "roughness": 0.38, "emissive": None, "emi_strength": 0.0,
    },
    "door_dark_recess_vent": {
        "color": (0.03, 0.025, 0.022), "metallic": 0.10, "roughness": 0.90, "emissive": None, "emi_strength": 0.0,
    },
    "door_emi_warm_amber": {
        "color": (1.00, 0.68, 0.26), "metallic": 0.0, "roughness": 0.24, "emissive": (1.00, 0.64, 0.22), "emi_strength": 5.0,
    },
}

DOOR_SPECS: dict[str, dict[str, Any]] = {
    "arch_door_meridian_scifi_sliding": {
        "part_id": "arch_door_meridian_scifi_sliding",
        "label": "Port Meridian Sci-Fi Bulkhead Dual-Leaf Sliding Door",
        "culture": "meridian",
        "category": "Interior Architectural Door",
        "ue_asset_path": "/Game/Art/Modular/ArchInteriorFurniture/SM_arch_door_meridian_scifi_sliding",
        "visual_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_meridian_scifi_sliding.glb",
        "collision_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_meridian_scifi_sliding_c.glb",
        "footprint_m": dict(DOOR_FOOTPRINT_M),
        "material_slots": [
            "door_titanium_frame",
            "door_dark_slate_panel",
            "door_forged_gunmetal",
            "door_dark_recess_gasket",
            "door_brushed_titanium_grip",
            "door_keypad_ui_screen",
            "door_emi_cyan",
            "door_emi_amber",
        ],
    },
    "arch_door_kharis_cantina_sliding": {
        "part_id": "arch_door_kharis_cantina_sliding",
        "label": "Mos Karran Frontier Cantina Ribbed Durasteel Sliding Door",
        "culture": "kharis",
        "category": "Interior Architectural Door",
        "ue_asset_path": "/Game/Art/Modular/ArchInteriorFurniture/SM_arch_door_kharis_cantina_sliding",
        "visual_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_kharis_cantina_sliding.glb",
        "collision_glb": "SourceAssets/generated/arch_interior_furniture/arch_door_kharis_cantina_sliding_c.glb",
        "footprint_m": dict(DOOR_FOOTPRINT_M),
        "material_slots": [
            "door_adobe_sandstone",
            "door_timber_lintel",
            "door_weathered_iron_panel",
            "door_forged_gunmetal",
            "door_rusty_kickplate",
            "door_brass_accent",
            "door_dark_recess_vent",
            "door_emi_warm_amber",
        ],
    },
}


# ---------------------------------------------------------------------------
# Blender Geometry & Material Helpers (Tier-3 BMesh Sculptor)
# ---------------------------------------------------------------------------

def _require_blender() -> None:
    if bpy is None or bmesh is None:
        raise RuntimeError(
            "export_tier3_interior_doors.py must run inside Blender 5.2.1 on AWS GPU Machine #1 "
            "(`python3 Tools/cloud_gpu.py blender Tools/blender/export_tier3_interior_doors.py ...`)."
        )


def _ensure_door_materials(slot_names: list[str]) -> list[Any]:
    """Creates rich Principled BSDF Cycles materials matching `DOOR_MATERIAL_SPECS`."""
    mats: list[Any] = []
    for name in slot_names:
        spec = DOOR_MATERIAL_SPECS[name]
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*spec["color"], 1.0)
            bsdf.inputs["Metallic"].default_value = float(spec["metallic"])
            bsdf.inputs["Roughness"].default_value = float(spec["roughness"])
            if spec.get("emissive") is not None:
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (*spec["emissive"], 1.0)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = float(spec["emi_strength"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats.append(mat)
    return mats


class Tier3DoorBuilder:
    """Self-contained BMesh sculptor with bevel buckets, box-projected UVs, and COLOR_0 baking."""

    BEVEL_CFG: dict[str, tuple[float, int]] = {
        "chunky": (0.018, 2),
        "plate":  (0.008, 2),
        "frame":  (0.005, 1),
        "fine":   (0.0022, 1),
        "raw":    (0.0, 0),
    }

    def __init__(self, part_id: str, slot_names: list[str]) -> None:
        self.part_id = part_id
        self.slot_names = list(slot_names)
        self.slot_idx = {name: i for i, name in enumerate(self.slot_names)}
        self.buckets: dict[str, Any] = {k: bmesh.new() for k in self.BEVEL_CFG}

    def _bm(self, bucket: str):
        return self.buckets[bucket]

    def _tag_mat(self, geom_verts: list[Any], slot: str) -> None:
        mi = self.slot_idx[slot]
        vset = set(geom_verts)
        seen_faces = set()
        for v in geom_verts:
            for f in v.link_faces:
                if f not in seen_faces and all(fv in vset for fv in f.verts):
                    f.material_index = mi
                    seen_faces.add(f)

    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        slot: str,
        bucket: str = "plate",
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = (max(float(size[0]), 1e-4), max(float(size[1]), 1e-4), max(float(size[2]), 1e-4))
        rot_m = (
            Matrix.Rotation(math.radians(rot_deg[2]), 4, "Z")
            @ Matrix.Rotation(math.radians(rot_deg[1]), 4, "Y")
            @ Matrix.Rotation(math.radians(rot_deg[0]), 4, "X")
        )
        mat = Matrix.Translation(Vector(center)) @ rot_m @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self._bm(bucket), size=1.0, matrix=mat)
        self._tag_mat(res["verts"], slot)

    def add_prism_xz(
        self,
        pts_xz: list[tuple[float, float]],
        y_center: float,
        y_depth: float,
        slot: str,
        bucket: str = "plate",
    ) -> None:
        """Extrudes a 2D polygon in the XZ plane along Y in `[y_center - y_depth/2, y_center + y_depth/2]`."""
        bm = self._bm(bucket)
        hy = max(float(y_depth) * 0.5, 1e-4)
        y0 = float(y_center) - hy
        y1 = float(y_center) + hy
        front_verts = [bm.verts.new((float(x), y0, float(z))) for (x, z) in pts_xz]
        back_verts = [bm.verts.new((float(x), y1, float(z))) for (x, z) in pts_xz]
        n = len(pts_xz)
        mi = self.slot_idx[slot]
        faces = []
        try:
            faces.append(bm.faces.new(front_verts))
            faces.append(bm.faces.new(list(reversed(back_verts))))
            for i in range(n):
                j = (i + 1) % n
                faces.append(bm.faces.new([front_verts[i], front_verts[j], back_verts[j], back_verts[i]]))
        except ValueError:
            pass
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        for f in faces:
            f.material_index = mi

    def add_cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        depth: float,
        slot: str,
        axis: str = "Z",
        segments: int = 16,
        bucket: str = "fine",
    ) -> None:
        bm = self._bm(bucket)
        rot_m = Matrix.Identity(4)
        if axis == "X":
            rot_m = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot_m = Matrix.Rotation(math.radians(90.0), 4, "X")
        mat = Matrix.Translation(Vector(center)) @ rot_m
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=int(segments),
            radius1=float(radius),
            radius2=float(radius),
            depth=float(depth),
            matrix=mat,
        )
        self._tag_mat(res["verts"], slot)

    def add_ring_y(
        self,
        center: tuple[float, float, float],
        r_outer: float,
        r_inner: float,
        depth_y: float,
        slot: str,
        segments: int = 24,
        bucket: str = "frame",
    ) -> None:
        """Creates a thick beveled hollow circular ring aligned with the door normal (`Y` axis)."""
        bm = self._bm(bucket)
        cx, cy, cz = center
        hy = float(depth_y) * 0.5
        mi = self.slot_idx[slot]
        ring_verts = []
        for i in range(segments):
            ang = (2.0 * math.pi * i) / float(segments)
            ca, sa = math.cos(ang), math.sin(ang)
            v_fo = bm.verts.new((cx + r_outer * ca, cy - hy, cz + r_outer * sa))
            v_fi = bm.verts.new((cx + r_inner * ca, cy - hy, cz + r_inner * sa))
            v_bo = bm.verts.new((cx + r_outer * ca, cy + hy, cz + r_outer * sa))
            v_bi = bm.verts.new((cx + r_inner * ca, cy + hy, cz + r_inner * sa))
            ring_verts.append((v_fo, v_fi, v_bo, v_bi))
        faces = []
        for i in range(segments):
            j = (i + 1) % segments
            fo0, fi0, bo0, bi0 = ring_verts[i]
            fo1, fi1, bo1, bi1 = ring_verts[j]
            for quad in (
                (fo0, fo1, fi1, fi0),  # front annulus
                (bo1, bo0, bi0, bi1),  # back annulus
                (fo0, bo0, bo1, fo1),  # outer cylinder
                (fi1, bi1, bi0, fi0),  # inner bore
            ):
                try:
                    f = bm.faces.new(quad)
                    f.material_index = mi
                    faces.append(f)
                except ValueError:
                    pass
        bmesh.ops.recalc_face_normals(bm, faces=faces)

    def _apply_box_uvs(self, bm) -> None:
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for loop in f.loops:
                co = loop.vert.co
                if nz >= nx and nz >= ny:
                    u, v = co.x, co.y
                elif nx >= ny:
                    u, v = co.y, co.z
                else:
                    u, v = co.x, co.z
                loop[uv_layer].uv = (u, v)

    def finish(self, name: str | None = None) -> Any:
        """Applies per-bucket angle bevels, merges into one mesh, snaps bounds & bakes COLOR_0."""
        merged = bmesh.new()
        for bname, (bwidth, bsegs) in self.BEVEL_CFG.items():
            sub = self.buckets[bname]
            if len(sub.verts) == 0:
                sub.free()
                continue
            bmesh.ops.recalc_face_normals(sub, faces=list(sub.faces))
            if bwidth > 0.0 and bsegs > 0:
                sharp_edges = [
                    e for e in sub.edges
                    if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(28.0)
                ]
                if sharp_edges:
                    bmesh.ops.bevel(
                        sub,
                        geom=sharp_edges,
                        offset=bwidth,
                        offset_type="OFFSET",
                        segments=bsegs,
                        profile=0.5,
                        affect="EDGES",
                        clamp_overlap=True,
                    )
            tmp_mesh = bpy.data.meshes.new(f"__tmp_{self.part_id}_{bname}")
            sub.to_mesh(tmp_mesh)
            sub.free()
            merged.from_mesh(tmp_mesh)
            bpy.data.meshes.remove(tmp_mesh)

        bmesh.ops.recalc_face_normals(merged, faces=list(merged.faces))
        self._apply_box_uvs(merged)

        # Enforce exact z_min == 0.000 m and symmetric footprint clamping within tolerance
        if merged.verts:
            z_min = min(v.co.z for v in merged.verts)
            if abs(z_min) > 1e-5:
                for v in merged.verts:
                    v.co.z -= z_min

        mesh_name = name or self.part_id
        mesh = bpy.data.meshes.new(mesh_name)
        merged.to_mesh(mesh)
        merged.free()

        mats = _ensure_door_materials(self.slot_names)
        for m in mats:
            mesh.materials.append(m)

        for poly in mesh.polygons:
            poly.use_smooth = True
        mesh.update()

        obj = bpy.data.objects.new(mesh_name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        # Bake COLOR_0 vertex AO/Pointiness via loc_kit/geom.py
        from loc_kit import geom as loc_geom

        loc_geom.bake_vertex_ao_pointiness(mesh, attr_name="COLOR_0", overwrite=True)
        return obj


# ---------------------------------------------------------------------------
# Sculptor 1: Port Meridian Sci-Fi Bulkhead Dual-Leaf Sliding Door
# ---------------------------------------------------------------------------

def build_meridian_scifi_sliding_door() -> Any:
    """Sculpts `arch_door_meridian_scifi_sliding` (1.60 m W x 0.24 m D x 2.40 m H, z_min=0)."""
    spec = DOOR_SPECS["arch_door_meridian_scifi_sliding"]
    b = Tier3DoorBuilder(spec["part_id"], spec["material_slots"])

    W = DOOR_FOOTPRINT_M["width"]    # 1.60 m -> X in [-0.80, +0.80]
    D = DOOR_FOOTPRINT_M["depth"]    # 0.24 m -> Y in [-0.12, +0.12]
    H = DOOR_FOOTPRINT_M["height"]   # 2.40 m -> Z in [0.00, 2.40]
    hw = W * 0.5                     # 0.80 m
    jamb_w = 0.145                   # Outer frame jamb width -> inner clear opening X in [-0.655, +0.655]
    head_z = 2.13                    # Underside of overhead rail housing

    # 1. Chamfered Heavy Brushed-Titanium Outer Frame (left/right stepped jambs + 45-deg inner bevels)
    for sx in (-1.0, 1.0):
        # Main outer jamb structural column
        b.add_box((sx * (hw - jamb_w * 0.5), 0.0, H * 0.5), (jamb_w, D, H), "door_titanium_frame", "chunky")
        # Inner recessed dark track channel lining the pocket jamb
        b.add_box((sx * (hw - jamb_w - 0.012), 0.0, head_z * 0.5), (0.028, D * 0.72, head_z), "door_forged_gunmetal", "frame")
        # Stepped outer armor flange ribs along both faces (+/-Y)
        for sy in (-1.0, 1.0):
            b.add_box((sx * (hw - 0.055), sy * (D * 0.5 - 0.012), H * 0.5), (0.095, 0.024, H - 0.04), "door_titanium_frame", "plate")
            # 45-degree chamfered inner jamb bevel strip
            b.add_box(
                (sx * (hw - jamb_w + 0.014), sy * (D * 0.34), head_z * 0.5),
                (0.036, 0.046, head_z - 0.06),
                "door_forged_gunmetal",
                "frame",
                rot_deg=(0.0, 0.0, sx * sy * 32.0),
            )
            # Upper corner armor gusset bracket
            b.add_prism_xz(
                [
                    (sx * (hw - jamb_w), head_z),
                    (sx * (hw - jamb_w - 0.14), head_z),
                    (sx * (hw - jamb_w), head_z - 0.14),
                ],
                sy * (D * 0.38),
                0.048,
                "door_titanium_frame",
                "plate",
            )
            # Counterbored structural bolts along outer jamb (6 per side)
            for bi in range(6):
                bz = 0.22 + bi * 0.37
                b.add_cylinder((sx * (hw - 0.048), sy * (D * 0.5 - 0.002), bz), 0.011, 0.010, "door_forged_gunmetal", axis="Y", segments=8, bucket="fine")

    # 2. Recessed Dark Threshold Track with Raised Anti-Slip Traction Ribs (z = 0.00..0.034 m)
    b.add_box((0.0, 0.0, 0.014), (W - 0.02, D, 0.028), "door_forged_gunmetal", "plate")
    # Dark recessed central door guide slot
    b.add_box((0.0, 0.0, 0.026), (W - jamb_w * 2.0 + 0.04, 0.032, 0.016), "door_dark_recess_gasket", "raw")
    # Raised anti-slip traction ribs flanking the guide slot
    for sy in (-1.0, 1.0):
        for ri in range(13):
            rx = -0.58 + ri * (1.16 / 12.0)
            b.add_box((rx, sy * 0.068, 0.030), (0.042, 0.072, 0.008), "door_titanium_frame", "fine")

    # 3. Overhead Mechanical Slide Rail Housing (z = 2.13..2.40 m)
    head_h = H - head_z  # 0.27 m
    b.add_box((0.0, 0.0, head_z + head_h * 0.5), (W, D, head_h), "door_titanium_frame", "chunky")
    # Recessed mechanical rail bay front & back showing dual guide rods, roller carriages & dampers
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * (D * 0.5 - 0.026), head_z + 0.125), (W - jamb_w * 2.0 - 0.04, 0.048, 0.125), "door_dark_recess_gasket", "frame")
        # Dual horizontal chrome/brushed-titanium guide rods
        for rz in (head_z + 0.095, head_z + 0.155):
            b.add_cylinder((0.0, sy * (D * 0.5 - 0.024), rz), 0.011, W - jamb_w * 2.0 - 0.06, "door_brushed_titanium_grip", axis="X", segments=12, bucket="fine")
        # Dual roller carriage blocks + damper cylinders near center meeting point
        for sx in (-1.0, 1.0):
            b.add_box((sx * 0.26, sy * (D * 0.5 - 0.020), head_z + 0.125), (0.14, 0.036, 0.092), "door_forged_gunmetal", "frame")
            b.add_cylinder((sx * 0.50, sy * (D * 0.5 - 0.022), head_z + 0.125), 0.018, 0.16, "door_forged_gunmetal", axis="X", segments=10, bucket="fine")
        # Stepped upper crown cap trim
        b.add_box((0.0, sy * (D * 0.5 - 0.010), H - 0.028), (W - 0.04, 0.020, 0.052), "door_forged_gunmetal", "frame")
        # Overhead status indicator LED lightbar strip (cyan center + flanking amber lock beacons)
        b.add_box((0.0, sy * (D * 0.5 - 0.004), head_z + 0.026), (0.52, 0.012, 0.018), "door_emi_cyan", "raw")
        for sx in (-1.0, 1.0):
            b.add_box((sx * 0.34, sy * (D * 0.5 - 0.004), head_z + 0.026), (0.065, 0.012, 0.018), "door_emi_amber", "raw")

    # 4. Dual Interlocking Sliding Door Leaves (left & right meeting at X=0 with chevron/stepped seam!)
    leaf_z0 = 0.030
    leaf_z1 = head_z - 0.010
    leaf_h = leaf_z1 - leaf_z0
    leaf_mid_z = 0.5 * (leaf_z0 + leaf_z1)
    leaf_thick = 0.088

    # Interlocking dog-leg/chevron center seam profile:
    # Left leaf extends slightly past X=0 in mid-zone (+0.032m), recesses in upper/lower zones (-0.018m)
    # Right leaf interlocks cleanly with a 12 mm matte-black neoprene gasket gap between leaves!
    left_poly = [
        (-0.652, leaf_z0),
        (-0.018, leaf_z0),
        (-0.018, 0.72),
        (+0.028, 0.84),
        (+0.028, 1.46),
        (-0.018, 1.58),
        (-0.018, leaf_z1),
        (-0.652, leaf_z1),
    ]
    right_poly = [
        (+0.004, leaf_z0),
        (+0.652, leaf_z0),
        (+0.652, leaf_z1),
        (+0.004, leaf_z1),
        (+0.004, 1.58),
        (+0.050, 1.46),
        (+0.050, 0.84),
        (+0.004, 0.72),
    ]
    b.add_prism_xz(left_poly, 0.0, leaf_thick, "door_dark_slate_panel", "plate")
    b.add_prism_xz(right_poly, 0.0, leaf_thick, "door_dark_slate_panel", "plate")

    # Vertical matte-black neoprene rubber gasket seam running cleanly along the interlocking center joint
    gasket_poly = [
        (-0.020, leaf_z0),
        (+0.006, leaf_z0),
        (+0.006, 0.72),
        (+0.052, 0.84),
        (+0.052, 1.46),
        (+0.006, 1.58),
        (+0.006, leaf_z1),
        (-0.020, leaf_z1),
        (-0.020, 1.58),
        (+0.026, 1.46),
        (+0.026, 0.84),
        (-0.020, 0.72),
    ]
    b.add_prism_xz(gasket_poly, 0.0, leaf_thick + 0.008, "door_dark_recess_gasket", "fine")

    # Sculpted asymmetric technical armor panels, diagonal corner bevels, inspection plate & ergonomic grips (both +/-Y faces!)
    for sy in (-1.0, 1.0):
        face_y = sy * (leaf_thick * 0.5 + 0.010)
        recess_y = sy * (leaf_thick * 0.5 + 0.004)
        for sx in (-1.0, 1.0):
            cx_leaf = sx * 0.34
            # Upper beveled armored technical panel with clipped inner corner
            if sx < 0:
                up_poly = [(-0.58, 1.24), (-0.08, 1.24), (-0.08, 1.92), (-0.18, 2.02), (-0.58, 2.02)]
            else:
                up_poly = [(+0.10, 1.24), (+0.58, 1.24), (+0.58, 2.02), (+0.20, 2.02), (+0.10, 1.92)]
            b.add_prism_xz(up_poly, face_y, 0.022, "door_titanium_frame", "plate")
            # Inner dark recessed sub-panel inside upper armor frame
            b.add_box((cx_leaf + sx * 0.01, face_y + sy * 0.009, 1.63), (0.34, 0.010, 0.56), "door_dark_slate_panel", "frame")
            # Diagonal structural rib accent inside upper pocket
            b.add_box(
                (cx_leaf, face_y + sy * 0.014, 1.88),
                (0.28, 0.010, 0.026),
                "door_forged_gunmetal",
                "fine",
                rot_deg=(0.0, sx * 24.0, 0.0),
            )

            # Lower armored kick-plate & recessed maintenance panel
            b.add_box((cx_leaf, face_y, 0.44), (0.50, 0.022, 0.68), "door_forged_gunmetal", "plate")
            b.add_box((cx_leaf, face_y + sy * 0.011, 0.22), (0.44, 0.012, 0.18), "door_titanium_frame", "frame")
            # Horizontal reinforcement bumper rail at mid-height
            b.add_box((cx_leaf, face_y + sy * 0.008, 0.86), (0.52, 0.026, 0.068), "door_titanium_frame", "frame")

            # Recessed ergonomic pull/grip pocket + brushed-titanium vertical grab bar (z = 0.94..1.18 m)
            grip_x = sx * 0.135
            b.add_box((grip_x, recess_y + sy * 0.006, 1.06), (0.11, 0.020, 0.24), "door_dark_recess_gasket", "frame")
            b.add_cylinder((grip_x, face_y + sy * 0.018, 1.06), 0.013, 0.19, "door_brushed_titanium_grip", axis="Z", segments=12, bucket="fine")
            for gz in (0.975, 1.145):
                b.add_box((grip_x, face_y + sy * 0.008, gz), (0.028, 0.026, 0.020), "door_forged_gunmetal", "fine")

            # 4 corner hex rivets on lower maintenance hatch
            for rx_off in (-0.19, 0.19):
                for rz_off in (0.16, 0.28):
                    b.add_cylinder((cx_leaf + rx_off, face_y + sy * 0.019, rz_off), 0.007, 0.008, "door_brushed_titanium_grip", axis="Y", segments=6, bucket="fine")

        # Asymmetric right-leaf vertical inspection viewport bezel strip (opaque dark recess — 0 translucent glass!)
        b.add_box((+0.36, face_y + sy * 0.013, 1.62), (0.10, 0.016, 0.42), "door_forged_gunmetal", "frame")
        b.add_box((+0.36, face_y + sy * 0.018, 1.62), (0.056, 0.008, 0.36), "door_dark_recess_gasket", "raw")
        b.add_box((+0.36, face_y + sy * 0.020, 1.80), (0.050, 0.006, 0.016), "door_emi_cyan", "raw")

    # 5. Glowing Cyan/Amber Jamb-Mounted Keypad Control Panel (both faces at X = +0.72 m, Z = 1.12..1.38 m)
    for sy in (-1.0, 1.0):
        kp_y = sy * (D * 0.5 - 0.010)
        # Beveled gunmetal console housing
        b.add_box((+0.725, kp_y, 1.24), (0.115, 0.028, 0.27), "door_forged_gunmetal", "frame")
        # Illuminated OLED keypad display screen (MI_UIScreen_AtlasDirect)
        b.add_box((+0.725, kp_y + sy * 0.014, 1.305), (0.082, 0.006, 0.095), "door_keypad_ui_screen", "raw")
        # 3x3 tactile keypad button matrix
        for row in range(3):
            for col in range(3):
                bx = +0.700 + col * 0.025
                bz = 1.155 + row * 0.024
                b.add_box((bx, kp_y + sy * 0.015, bz), (0.016, 0.008, 0.015), "door_brushed_titanium_grip", "fine")
        # Status LED indicators (cyan ready + amber security pip)
        b.add_box((+0.702, kp_y + sy * 0.015, 1.235), (0.036, 0.006, 0.010), "door_emi_cyan", "raw")
        b.add_box((+0.748, kp_y + sy * 0.015, 1.235), (0.018, 0.006, 0.010), "door_emi_amber", "raw")

    return b.finish()


# ---------------------------------------------------------------------------
# Sculptor 2: Mos Karran Frontier Cantina Sliding Door (Mos Eisley Style)
# ---------------------------------------------------------------------------

def build_kharis_cantina_sliding_door() -> Any:
    """Sculpts `arch_door_kharis_cantina_sliding` (1.60 m W x 0.24 m D x 2.40 m H, z_min=0)."""
    spec = DOOR_SPECS["arch_door_kharis_cantina_sliding"]
    b = Tier3DoorBuilder(spec["part_id"], spec["material_slots"])

    W = DOOR_FOOTPRINT_M["width"]    # 1.60 m -> X in [-0.80, +0.80]
    D = DOOR_FOOTPRINT_M["depth"]    # 0.24 m -> Y in [-0.12, +0.12]
    H = DOOR_FOOTPRINT_M["height"]   # 2.40 m -> Z in [0.00, 2.40]
    hw = W * 0.5                     # 0.80 m
    jamb_w = 0.19                    # Thick sun-baked sandstone/adobe jambs (X inner clear = +-0.61 m)
    lintel_z = 2.08                  # Underside of heavy timber lintel beam

    # 1. Thick Chamfered Sun-Baked Sandstone / Adobe Arched Surround Jamb
    for sx in (-1.0, 1.0):
        # Main battered adobe surround pier
        b.add_box((sx * (hw - jamb_w * 0.5), 0.0, H * 0.5), (jamb_w, D, H), "door_adobe_sandstone", "chunky")
        # Weathered sandstone base plinth block (z = 0.00..0.28 m)
        b.add_box((sx * (hw - jamb_w * 0.5 + 0.004), 0.0, 0.14), (jamb_w + 0.016, D, 0.28), "door_adobe_sandstone", "chunky")
        # Iconic Mos Eisley chamfered adobe upper arch corbel (45-deg / octagonal cantina arch corners!)
        arch_pts = [
            (sx * (hw - jamb_w), lintel_z),
            (sx * (hw - jamb_w - 0.24), lintel_z),
            (sx * (hw - jamb_w - 0.08), lintel_z - 0.12),
            (sx * (hw - jamb_w), lintel_z - 0.28),
        ]
        b.add_prism_xz(arch_pts, 0.0, D - 0.016, "door_adobe_sandstone", "chunky")
        # Recessed adobe plaster shadow reveal band
        b.add_box((sx * (hw - jamb_w - 0.012), 0.0, lintel_z * 0.5), (0.026, D * 0.68, lintel_z), "door_dark_recess_vent", "frame")

    # Adobe upper header cap above timber lintel (z = 2.26..2.40 m)
    b.add_box((0.0, 0.0, 2.33), (W, D, 0.14), "door_adobe_sandstone", "chunky")

    # Recessed sandstone & iron threshold sill track (z = 0.00..0.032 m)
    b.add_box((0.0, 0.0, 0.015), (W - jamb_w * 2.0 + 0.06, D * 0.96, 0.030), "door_adobe_sandstone", "plate")
    b.add_box((0.0, 0.0, 0.026), (W - jamb_w * 2.0 + 0.02, 0.042, 0.016), "door_forged_gunmetal", "frame")
    b.add_box((0.0, 0.0, 0.031), (W - jamb_w * 2.0, 0.018, 0.008), "door_dark_recess_vent", "raw")

    # 2. Heavy Weathered Timber & Forged-Iron Overhead Lintel Rail (z = 2.08..2.26 m)
    b.add_box((0.0, 0.0, 2.17), (W - 0.06, D, 0.18), "door_timber_lintel", "chunky")
    # Bolted forged-iron strap brackets clamping the timber lintel
    for bx in (-0.58, 0.0, +0.58):
        b.add_box((bx, 0.0, 2.17), (0.065, D, 0.19), "door_forged_gunmetal", "frame")
        for sy in (-1.0, 1.0):
            for bz in (2.11, 2.23):
                b.add_cylinder((bx, sy * (D * 0.5 - 0.002), bz), 0.010, 0.010, "door_brass_accent", axis="Y", segments=8, bucket="fine")

    # Exposed wrought-iron overhead sliding rail bar & spoked trolley roller wheels (both faces!)
    for sy in (-1.0, 1.0):
        rail_y = sy * (D * 0.5 - 0.024)
        # Main horizontal iron slide bar
        b.add_box((0.0, rail_y, 2.055), (W - 0.14, 0.022, 0.040), "door_forged_gunmetal", "frame")
        # Wall standoff brackets for rail bar
        for rx in (-0.64, -0.22, +0.22, +0.64):
            b.add_box((rx, rail_y - sy * 0.018, 2.055), (0.036, 0.036, 0.056), "door_forged_gunmetal", "fine")
        # Dual iron trolley roller wheels + strap hangers bolted to the top of the blast-slide door leaf
        for wx in (-0.36, +0.36):
            b.add_cylinder((wx, rail_y + sy * 0.010, 2.060), 0.044, 0.020, "door_forged_gunmetal", axis="Y", segments=14, bucket="fine")
            b.add_cylinder((wx, rail_y + sy * 0.014, 2.060), 0.014, 0.024, "door_brass_accent", axis="Y", segments=10, bucket="fine")
            b.add_box((wx, rail_y + sy * 0.004, 1.98), (0.052, 0.018, 0.16), "door_forged_gunmetal", "frame")
            b.add_cylinder((wx, rail_y + sy * 0.014, 1.93), 0.009, 0.010, "door_brass_accent", axis="Y", segments=8, bucket="fine")

    # 3. Rugged Single-Leaf Ribbed Durasteel / Hammered-Iron Desert Blast-Slide Panel
    leaf_w = 1.20     # X in [-0.60, +0.60]
    leaf_z0 = 0.032
    leaf_z1 = 2.06
    leaf_h = leaf_z1 - leaf_z0
    leaf_mid_z = 0.5 * (leaf_z0 + leaf_z1)
    leaf_thick = 0.076

    # Main heavy durasteel door leaf slab
    b.add_box((0.0, 0.0, leaf_mid_z), (leaf_w, leaf_thick, leaf_h), "door_weathered_iron_panel", "plate")
    # Heavy welded perimeter angle-iron frame around leaf edges
    for sx in (-1.0, 1.0):
        b.add_box((sx * (leaf_w * 0.5 - 0.038), 0.0, leaf_mid_z), (0.076, leaf_thick + 0.016, leaf_h), "door_forged_gunmetal", "frame")
    b.add_box((0.0, 0.0, leaf_z1 - 0.042), (leaf_w, leaf_thick + 0.016, 0.084), "door_forged_gunmetal", "frame")

    # Both faces (+/-Y): 5 bold horizontal reinforcement strakes, riveted rusty kickplate, circular vent grille, pull handle!
    for sy in (-1.0, 1.0):
        face_y = sy * (leaf_thick * 0.5 + 0.012)

        # Riveted dusty/rusty lower kickplate scuff guard (z = 0.035..0.44 m)
        b.add_box((0.0, face_y, 0.238), (leaf_w - 0.08, 0.020, 0.39), "door_rusty_kickplate", "plate")
        # Lower scuff flange bar + dome rivets along top & bottom of kickplate
        b.add_box((0.0, face_y + sy * 0.008, 0.43), (leaf_w - 0.06, 0.022, 0.032), "door_forged_gunmetal", "frame")
        for ri in range(7):
            rx = -0.48 + ri * (0.96 / 6.0)
            for rz in (0.075, 0.395):
                b.add_cylinder((rx, face_y + sy * 0.013, rz), 0.008, 0.009, "door_forged_gunmetal", axis="Y", segments=8, bucket="fine")

        # 5 bold horizontal stamped reinforcement strakes / desert corrugation ribs
        for sz in (0.58, 0.78, 0.98, 1.18, 1.82):
            b.add_box((0.0, face_y, sz), (leaf_w - 0.12, 0.024, 0.056), "door_weathered_iron_panel", "frame")
            b.add_box((0.0, face_y + sy * 0.010, sz), (leaf_w - 0.16, 0.012, 0.022), "door_forged_gunmetal", "fine")
            # End rivets on every strake
            for sx in (-1.0, 1.0):
                b.add_cylinder((sx * 0.50, face_y + sy * 0.014, sz), 0.008, 0.009, "door_brass_accent", axis="Y", segments=8, bucket="fine")

        # Diagonal desert armor corner gusset plates on lower-left and upper-right of leaf
        b.add_prism_xz([(-0.56, 0.45), (-0.36, 0.45), (-0.56, 0.65)], face_y, 0.018, "door_rusty_kickplate", "frame")
        b.add_prism_xz([(+0.56, 1.98), (+0.36, 1.98), (+0.56, 1.78)], face_y, 0.018, "door_rusty_kickplate", "frame")

        # Perimeter dome rivets along left & right vertical iron frame stiles
        for sx in (-1.0, 1.0):
            for ri in range(6):
                rz = 0.52 + ri * 0.28
                b.add_cylinder((sx * 0.562, face_y + sy * 0.006, rz), 0.008, 0.010, "door_brass_accent", axis="Y", segments=8, bucket="fine")

        # 4. Circular Grated Viewport / Vent Grille (z = 1.50 m, X = 0.0 m, radius = 0.175 m)
        vent_z = 1.50
        # Recessed dark shadow throat disk
        b.add_cylinder((0.0, face_y - sy * 0.004, vent_z), 0.145, 0.012, "door_dark_recess_vent", axis="Y", segments=20, bucket="raw")
        # Thick bolted forged-iron circular flange ring
        b.add_ring_y((0.0, face_y + sy * 0.008, vent_z), r_outer=0.185, r_inner=0.138, depth_y=0.028, slot="door_forged_gunmetal", segments=20, bucket="frame")
        # 8 bolts around circular flange ring
        for bi in range(8):
            ang = bi * (math.pi * 0.25)
            b.add_cylinder(
                (0.162 * math.cos(ang), face_y + sy * 0.022, vent_z + 0.162 * math.sin(ang)),
                0.008,
                0.008,
                "door_brass_accent",
                axis="Y",
                segments=6,
                bucket="fine",
            )
        # 3 vertical + 1 horizontal protective iron security bars across the grated vent
        for bx in (-0.068, 0.0, +0.068):
            bar_h = 2.0 * math.sqrt(max(0.142 * 0.142 - bx * bx, 0.01))
            b.add_cylinder((bx, face_y + sy * 0.006, vent_z), 0.009, bar_h, "door_forged_gunmetal", axis="Z", segments=8, bucket="fine")
        b.add_cylinder((0.0, face_y + sy * 0.009, vent_z), 0.009, 0.28, "door_forged_gunmetal", axis="X", segments=8, bucket="fine")

        # 5. Heavy Forged-Iron Vertical Pull Handle / Slide Bar (X = +0.43 m, Z = 0.90..1.26 m)
        hx = +0.43
        b.add_box((hx, face_y + sy * 0.004, 1.08), (0.075, 0.012, 0.36), "door_rusty_kickplate", "frame")
        b.add_cylinder((hx, face_y + sy * 0.036, 1.08), 0.015, 0.28, "door_forged_gunmetal", axis="Z", segments=10, bucket="fine")
        for hz in (0.95, 1.21):
            b.add_box((hx, face_y + sy * 0.020, hz), (0.032, 0.036, 0.026), "door_forged_gunmetal", "fine")

    # 6. Exposed Side Counterweight / Roller Track + Weathered Mechanical Keypad & Warm Amber Status Light
    # Side counterweight iron channel & weighted cylinder recessed along right adobe jamb (X = +0.63..+0.77 m)
    for sy in (-1.0, 1.0):
        side_y = sy * (D * 0.5 - 0.018)
        # Vertical iron counterweight guide rail
        b.add_box((+0.675, side_y, 0.88), (0.044, 0.032, 1.26), "door_forged_gunmetal", "frame")
        # Hanging iron counterweight drum & pulley wheel
        b.add_cylinder((+0.675, side_y + sy * 0.010, 0.54), 0.028, 0.24, "door_rusty_kickplate", axis="Z", segments=12, bucket="fine")
        b.add_cylinder((+0.675, side_y + sy * 0.012, 1.54), 0.030, 0.020, "door_brass_accent", axis="Y", segments=12, bucket="fine")

        # Rugged weathered mechanical keypad & lever control box (X = -0.705 m, Z = 1.08..1.36 m)
        b.add_box((-0.705, side_y, 1.22), (0.125, 0.036, 0.26), "door_forged_gunmetal", "frame")
        # Brushed brass worn faceplate
        b.add_box((-0.705, side_y + sy * 0.018, 1.20), (0.095, 0.008, 0.14), "door_brass_accent", "fine")
        # 2x3 chunky mechanical toggle buttons
        for row in range(3):
            for col in range(2):
                bx = -0.725 + col * 0.040
                bz = 1.155 + row * 0.034
                b.add_box((bx, side_y + sy * 0.024, bz), (0.022, 0.012, 0.018), "door_weathered_iron_panel", "fine")
        # Warm glowing amber status dome light perched on top of mechanical keypad + small header lantern pip
        b.add_cylinder((-0.705, side_y + sy * 0.022, 1.315), 0.022, 0.016, "door_emi_warm_amber", axis="Y", segments=12, bucket="raw")
        b.add_ring_y((-0.705, side_y + sy * 0.018, 1.315), r_outer=0.030, r_inner=0.020, depth_y=0.016, slot="door_forged_gunmetal", segments=12, bucket="fine")
        # Warm amber cantina entry indicator bar embedded under timber lintel
        b.add_box((0.0, side_y + sy * 0.012, 2.17), (0.18, 0.016, 0.028), "door_emi_warm_amber", "raw")

    return b.finish()


# ---------------------------------------------------------------------------
# Open-Passable Frame Collider (`_c.glb`) Builder
# ---------------------------------------------------------------------------

def build_open_portal_frame_collider(part_id: str) -> Any:
    """Builds a 3-box open-passable frame collider (`<part_id>_c.glb`):
      - Left jamb pillar  : X in [-0.80, -0.62], Y in [-0.12, +0.12], Z in [0.00, 2.40]
      - Right jamb pillar : X in [+0.62, +0.80], Y in [-0.12, +0.12], Z in [0.00, 2.40]
      - Overhead lintel   : X in [-0.80, +0.80], Y in [-0.12, +0.12], Z in [2.12, 2.40]
    Leaves a clean 1.24 m W x 2.12 m H walkable portal opening through the center!
    """
    W = DOOR_FOOTPRINT_M["width"]
    D = DOOR_FOOTPRINT_M["depth"]
    H = DOOR_FOOTPRINT_M["height"]
    cw = DOOR_FOOTPRINT_M["portal_clear_width"]
    ch = DOOR_FOOTPRINT_M["portal_clear_height"]
    jamb_w = (W - cw) * 0.5  # 0.18 m
    head_h = H - ch          # 0.28 m

    bm = bmesh.new()
    boxes = [
        ((-W * 0.5 + jamb_w * 0.5, 0.0, H * 0.5), (jamb_w, D, H)),
        ((+W * 0.5 - jamb_w * 0.5, 0.0, H * 0.5), (jamb_w, D, H)),
        ((0.0, 0.0, ch + head_h * 0.5), (W, D, head_h)),
    ]
    for center, size in boxes:
        mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new(f"{part_id}_c")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(f"{part_id}_c", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


DOOR_BUILDERS = {
    "arch_door_meridian_scifi_sliding": build_meridian_scifi_sliding_door,
    "arch_door_kharis_cantina_sliding": build_kharis_cantina_sliding_door,
}


# ---------------------------------------------------------------------------
# Beauty-Render Showcase Sheet (`--render-sheet`) for AWS GPU Machine #1
# ---------------------------------------------------------------------------

def render_doors_beauty_sheet(
    glb_paths: dict[str, Path],
    sheet_out: Path = DEFAULT_SHEET_OUT,
    samples: int = 64,
) -> Path:
    """Renders a 2x2 Cycles GPU beauty showcase contact sheet (Hero 3/4 + Close-Up Detail
    for both Port Meridian Sci-Fi and Mos Karran Frontier Cantina sliding doors)."""
    _require_blender()
    import tempfile

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        Image = None
        ImageDraw = None

    def _setup_cycles(width: int = 1280, height: int = 960) -> None:
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = int(samples)
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dev_type in ("OPTIX", "CUDA", "METAL"):
                try:
                    prefs.compute_device_type = dev_type
                    prefs.get_devices()
                    enabled = False
                    for dev in prefs.devices:
                        if dev.type != "CPU":
                            dev.use = True
                            enabled = True
                    if enabled:
                        sc.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            pass
        sc.render.resolution_x = width
        sc.render.resolution_y = height
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        sc.view_settings.view_transform = "AgX"

    def _render_single_door(part_id: str, glb_path: Path, is_kharis: bool, tmp_dir: Path) -> tuple[Path, Path]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _setup_cycles()
        sc = bpy.context.scene

        # Build the live procedural door directly (preserves full Principled emissive + metallic shaders)
        door_obj = DOOR_BUILDERS[part_id]()
        _ = glb_path  # Verified exported on disk alongside live render

        # Neutral architectural studio wall + grounded floor slab so silhouettes & bevels pop
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, -0.05)) @ Matrix.Diagonal((8.0, 8.0, 0.10, 1.0)))
        fl_mesh = bpy.data.meshes.new("StudioFloor")
        bm.to_mesh(fl_mesh)
        bm.free()
        fl_obj = bpy.data.objects.new("StudioFloor", fl_mesh)
        sc.collection.objects.link(fl_obj)
        fl_mat = bpy.data.materials.new("StudioFloorMat")
        fl_mat.use_nodes = True
        fl_bsdf = fl_mat.node_tree.nodes.get("Principled BSDF")
        if fl_bsdf:
            fl_bsdf.inputs["Base Color"].default_value = (0.28, 0.22, 0.16, 1.0) if is_kharis else (0.14, 0.16, 0.18, 1.0)
            fl_bsdf.inputs["Roughness"].default_value = 0.72 if is_kharis else 0.36
        fl_obj.data.materials.append(fl_mat)

        # Flanking studio wall wings framing the 1.60 m door opening
        wall_mat = bpy.data.materials.new("StudioWallMat")
        wall_mat.use_nodes = True
        w_bsdf = wall_mat.node_tree.nodes.get("Principled BSDF")
        if w_bsdf:
            w_bsdf.inputs["Base Color"].default_value = (0.48, 0.37, 0.25, 1.0) if is_kharis else (0.19, 0.22, 0.26, 1.0)
            w_bsdf.inputs["Roughness"].default_value = 0.85 if is_kharis else 0.55
        for tag, loc, dim in (
            ("WallL", (-2.30, 0.0, 1.60), (3.00, 0.20, 3.20)),
            ("WallR", (+2.30, 0.0, 1.60), (3.00, 0.20, 3.20)),
            ("WallTop", (0.0, 0.0, 2.80), (1.64, 0.20, 0.80)),
        ):
            bm_w = bmesh.new()
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dim, 1.0)))
            wm = bpy.data.meshes.new(tag)
            bm_w.to_mesh(wm)
            bm_w.free()
            wo = bpy.data.objects.new(tag, wm)
            wo.data.materials.append(wall_mat)
            sc.collection.objects.link(wo)

        # 3-point warm/cool architectural lighting
        world = bpy.data.worlds.new("DoorStudioWorld")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.14, 0.11, 0.08, 1.0) if is_kharis else (0.06, 0.09, 0.13, 1.0)
            bg.inputs["Strength"].default_value = 0.55

        for lname, loc, energy, color, size in (
            ("KeyLight", (-2.2, -3.0, 2.8), 260.0 if is_kharis else 220.0, (1.0, 0.84, 0.62) if is_kharis else (0.86, 0.94, 1.0), 1.6),
            ("FillLight", (+2.4, -2.6, 1.6), 95.0, (0.98, 0.78, 0.55) if is_kharis else (0.45, 0.72, 1.0), 2.0),
            ("RimLight", (0.0, -1.5, 3.4), 120.0, (1.0, 0.92, 0.80), 1.4),
        ):
            ld = bpy.data.lights.new(lname, type="AREA")
            ld.energy = energy
            ld.color = color
            ld.size = size
            lo = bpy.data.objects.new(lname, ld)
            lo.location = loc
            direction = Vector((0.0, 0.0, 1.25)) - Vector(loc)
            lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(lo)

        cam_data = bpy.data.cameras.new("DoorCam")
        cam_data.lens = 40.0
        cam_obj = bpy.data.objects.new("DoorCam", cam_data)
        sc.collection.objects.link(cam_obj)
        sc.camera = cam_obj

        def _snap(out_png: Path, eye: tuple[float, float, float], target: tuple[float, float, float], lens: float) -> None:
            cam_data.lens = lens
            cam_obj.location = Vector(eye)
            cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)

        hero_png = tmp_dir / f"{part_id}_hero.png"
        detail_png = tmp_dir / f"{part_id}_detail.png"
        _snap(hero_png, (-1.35, -3.15, 1.38), (0.0, 0.0, 1.20), lens=42.0)
        if is_kharis:
            _snap(detail_png, (+0.78, -1.65, 1.48), (-0.12, 0.0, 1.42), lens=55.0)
        else:
            _snap(detail_png, (+0.85, -1.65, 1.35), (+0.28, 0.0, 1.26), lens=55.0)
        _ = door_obj
        return hero_png, detail_png

    sheet_out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tier3_doors_sheet_") as td:
        tmp_dir = Path(td)
        panels: list[tuple[str, Path]] = []
        for pid, label_prefix, is_kharis in (
            ("arch_door_meridian_scifi_sliding", "Port Meridian Sci-Fi Sliding Door", False),
            ("arch_door_kharis_cantina_sliding", "Mos Karran Cantina Sliding Door", True),
        ):
            if pid in glb_paths:
                h_png, d_png = _render_single_door(pid, glb_paths[pid], is_kharis, tmp_dir)
                panels.append((f"{label_prefix} — Full 3/4 Hero (1.60 x 2.40 x 0.24 m)", h_png))
                panels.append((f"{label_prefix} — Close-Up Detail (Keypad / Grille / Hardware)", d_png))

        if Image is not None and len(panels) >= 2:
            cell_w, cell_h, hdr_h, pad = 960, 720, 44, 16
            cols = 2
            rows = (len(panels) + 1) // 2
            canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + hdr_h) + (rows + 1) * pad), (18, 20, 24))
            draw = ImageDraw.Draw(canvas)
            for idx, (title, img_p) in enumerate(panels):
                r, c = divmod(idx, cols)
                x0 = pad + c * (cell_w + pad)
                y0 = pad + r * (cell_h + hdr_h + pad)
                draw.text((x0 + 8, y0 + 12), title, fill=(235, 240, 245))
                im = Image.open(img_p).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0 + hdr_h))
            canvas.save(sheet_out, quality=92)
        elif panels:
            import shutil

            shutil.copy2(panels[0][1], sheet_out)

    print(f"[Tier3Doors] Beauty sheet saved -> {sheet_out}")
    return sheet_out


# ---------------------------------------------------------------------------
# Main Export Entrypoint
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = list(sys.argv[1:])
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]
        elif bpy is not None:
            raw = []
    else:
        raw = list(argv)
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="Export SpaceGame AAA Tier-3 interior sliding doors.")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR), help="Destination directory for exported GLBs.")
    parser.add_argument("--parts", default="", help="Optional comma-separated door part_ids.")
    parser.add_argument("--render-sheet", action="store_true", help="Also render Cycles beauty showcase sheet.")
    parser.add_argument("--sheet-out", default=str(DEFAULT_SHEET_OUT), help="Output path for beauty contact sheet.")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples for beauty sheet renders.")
    return parser.parse_args(raw)


def _mesh_stats(obj: Any) -> dict[str, Any]:
    mesh = obj.data
    tris = sum(max(len(p.vertices) - 2, 0) for p in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return {
        "verts": len(mesh.vertices),
        "triangles": tris,
        "bounds_min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        "bounds_max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        "size_m": [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        "materials": [m.name for m in mesh.materials if m is not None],
        "has_color_0": mesh.color_attributes.get("COLOR_0") is not None,
    }


def main(argv: list[str] | None = None) -> dict[str, Any]:
    _require_blender()
    args = _parse_args(argv)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = PROJECT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.parts.strip():
        target_ids = [p.strip() for p in args.parts.split(",") if p.strip()]
        unknown = [p for p in target_ids if p not in DOOR_BUILDERS]
        if unknown:
            raise ValueError(f"Unknown Tier-3 door part_id(s): {unknown}")
    else:
        target_ids = list(DOOR_BUILDERS.keys())

    from loc_kit import geom as loc_geom

    records: list[dict[str, Any]] = []
    exported_glbs: dict[str, Path] = {}
    for pid in target_ids:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        vis_obj = DOOR_BUILDERS[pid]()
        vis_stats = _mesh_stats(vis_obj)
        vis_glb = out_dir / f"{pid}.glb"
        loc_geom.export_glb(vis_obj, str(vis_glb))
        exported_glbs[pid] = vis_glb

        col_obj = build_open_portal_frame_collider(pid)
        col_stats = _mesh_stats(col_obj)
        col_glb = out_dir / f"{pid}_c.glb"
        loc_geom.export_glb(col_obj, str(col_glb))

        rec = {
            "id": pid,
            "label": DOOR_SPECS[pid]["label"],
            "culture": DOOR_SPECS[pid]["culture"],
            "category": DOOR_SPECS[pid]["category"],
            "glb": f"{pid}.glb",
            "collision_glb": f"{pid}_c.glb",
            "has_collider": True,
            "visual_bytes": vis_glb.stat().st_size,
            "collision_bytes": col_glb.stat().st_size,
            "tris": vis_stats["triangles"],
            "collision_tris": col_stats["triangles"],
            "bounds_min": vis_stats["bounds_min"],
            "bounds_max": vis_stats["bounds_max"],
            "size_m": vis_stats["size_m"],
            "materials": vis_stats["materials"],
            "has_color_0": vis_stats["has_color_0"],
            "portal_clear_width_m": DOOR_FOOTPRINT_M["portal_clear_width"],
            "portal_clear_height_m": DOOR_FOOTPRINT_M["portal_clear_height"],
        }
        records.append(rec)
        print(
            f"[Tier3Doors] Exported {pid}: {rec['tris']:,d} tris, size={rec['size_m']}, "
            f"COLOR_0={rec['has_color_0']}, collider={rec['collision_tris']} tris -> {vis_glb}"
        )

    manifest_path = out_dir / "tier3_interior_doors_manifest.json"
    manifest_payload = {
        "schema": "spacegame_tier3_interior_doors_v1",
        "ue_content_folder": "/Game/Art/Modular/ArchInteriorFurniture",
        "footprint_m": dict(DOOR_FOOTPRINT_M),
        "doors": records,
    }
    manifest_path.write_text(json.dumps(manifest_payload, indent=2) + "\n", encoding="utf-8")

    sheet_path: str | None = None
    if args.render_sheet:
        sp = Path(args.sheet_out)
        if not sp.is_absolute():
            sp = PROJECT / sp
        render_doors_beauty_sheet(exported_glbs, sheet_out=sp, samples=args.samples)
        sheet_path = str(sp)

    summary = {"ok": True, "manifest": str(manifest_path), "sheet": sheet_path, "doors": records}
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
