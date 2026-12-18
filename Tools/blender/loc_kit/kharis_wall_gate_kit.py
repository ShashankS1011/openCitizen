"""Kharis Fortified Desert Perimeter Wall, Living Wall-Attached Outskirt Buildings & Multi-Gate Kit.

Bespoke city-unique procedural Nanite modular architecture kit built specifically for
**Mos Karran V3** (Kharis frontier desert starport city). Exports 14 high-detail,
multi-material weathered desert GLBs (`kwg_*`) + `kharis_wall_gate_kit_manifest.json`
into `SourceAssets/generated/loc_kit/kharis_wall_gate_kit/`.

Strict Kharis Architectural & Material Laws (NEVER VIOLATE):
  - 100% sun-baked plastered mudbrick, weathered carved sandstone, ochre adobe domes,
    draped faded terracotta/ochre bazaar cloth, rusted salvaged starship iron plates,
    sun-bleached timber `toron` poles & wind-drifted desert sand skirts!
  - STRICTLY ZERO modern concrete, chrome, glass skyscrapers, cool grey walls, cyan neon,
    trams, viaducts, or clean sci-fi plating!
  - Every foundation/wall/bastion/gate/glacis drops solidly to `Z = -1.8 m` below nominal
    road level (`Z = 0.0`) so sloped Kharis terrain NEVER reveals a floating gap!

Canonical Spatial Coordinate Contract (ALL 14 `kwg_*` Modules):
  - `X` axis : Along the perimeter wall tangent (`-span/2 .. +span/2`, centered at `X = 0`).
  - `-Y` axis: EXTERIOR (Outside / Open Desert Dunes side of the city wall).
  - `+Y` axis: INTERIOR (Inside / Medina Streets side of the city wall).
  - `Z = 0.0`: Nominal street / desert ground datum.
  - `Z = 6.9`: Continuous interior parapet wall-walk deck height.
  - `Z = 8.5`: Nominal exterior crenellated curtain-wall battlement crest.

14 Canonical `kwg_*` Modules:
  1.  kwg_curtain_wall_straight_24m
  2.  kwg_curtain_wall_damaged_patch_24m
  3.  kwg_wall_corner_bastion_16m
  4.  kwg_wall_attached_dome_house_16m
  5.  kwg_wall_attached_bazaar_stalls_18m
  6.  kwg_wall_attached_slum_shanties_16m
  7.  kwg_wall_exterior_outbuilding_14m
  8.  kwg_gate_grand_caravan_28m
  9.  kwg_gate_freight_convoy_26m
  10. kwg_gate_smuggler_postern_14m
  11. kwg_gate_north_ridge_watchgate_20m
  12. kwg_gate_bazaar_arch_22m
  13. kwg_wall_interior_stair_ramp_12m
  14. kwg_outer_dune_glacis_berm_24m

Usage on AWS NVIDIA L4 GPU (NEVER run local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/kharis_wall_gate_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/kharis_wall_gate_kit
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

KWG_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "kharis_wall_gate_kit")

# ===========================================================================
# 1. Pure Warm Kharis Desert Material Slots (13 Slots — ZERO Cool Grey / Chrome!)
# ===========================================================================
KWG_SLOTS: list[str] = [
    "kwg_adobe",          # Sun-baked warm ochre mudbrick plaster (main walls & domes)
    "kwg_adobe_trim",     # Darker burnt-terracotta mudbrick trim, buttresses & merlons
    "kwg_adobe_pale",     # Sun-bleached pale sandstone-cream plaster (merchant domes/cornices)
    "kwg_sandstone",      # Carved weathered desert sandstone (arches, stairs, quoins, thresholds)
    "kwg_sand_drift",     # Wind-rippled Kharis desert sand (wall base drifts & glacis berms)
    "kwg_rust_iron",      # Matte sun-baked oxidized starship iron / corrugated rust patch plates
    "kwg_dark_iron",      # Forged dark-umber iron (portcullis, trusses, brackets, chains, lanterns)
    "kwg_hazard_rust",    # Dust-caked faded ochre freight chevron trim on freight gate bollards
    "kwg_wood",           # Sun-bleached cracked desert timber (toron beams, doors, poles, rails)
    "kwg_cloth_crimson",  # Faded burnt terracotta-crimson bazaar banners & sun awnings
    "kwg_cloth_ochre",    # Sun-bleached ochre-cream market sails, laundry & tarps
    "kwg_lantern_warm",   # Warm dusty amber/tungsten practical desert lantern glow
    "kwg_window_dark",    # Deep shadowed recessed embrasure slit / dark interior backing
]
KWG_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(KWG_SLOTS)}

# Pure Warm Kharis Desert Tier-3 Semantic Palette (100% Opaque — ZERO chrome, ZERO cyan, ZERO glass!)
KWG_TIER3_PALETTE: dict[str, str] = {
    "hull": "kwg_rust_iron",
    "gunmetal": "kwg_dark_iron",
    "frame": "kwg_dark_iron",
    "dark": "kwg_window_dark",
    "chrome": "kwg_rust_iron",
    "brass": "kwg_hazard_rust",
    "copper": "kwg_rust_iron",
    "rubber": "kwg_dark_iron",
    "fabric": "kwg_cloth_crimson",
    "wood": "kwg_wood",
    "concrete": "kwg_sandstone",
    "grate": "kwg_dark_iron",
    "ceramic": "kwg_adobe_pale",
    "accent": "kwg_adobe_trim",
    "accent_red": "kwg_cloth_crimson",
    "accent_blue": "kwg_adobe_trim",
    "hazard": "kwg_hazard_rust",
    "emi_cyan": "kwg_lantern_warm",
    "emi_amber": "kwg_lantern_warm",
    "emi_warm": "kwg_lantern_warm",
    "emi_red": "kwg_lantern_warm",
    "emi_green": "kwg_lantern_warm",
    "ui_screen": "kwg_window_dark",
    "signage": "kwg_adobe_trim",
}

# Bevel & SubD Buckets: (bevel_width_m, segments, sharp_angle_deg, subd_levels)
KWG_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "masonry": (0.045, 2, 28.0, 0),  # Thick battered adobe walls, piers, buttresses, battlements
    "heavy":   (0.032, 2, 26.0, 0),  # Heavy desert stone plinths & tier3 structural anchors
    "stone":   (0.026, 2, 26.0, 0),  # Carved sandstone voussoirs, steps, plinths, curbs
    "plate":   (0.014, 2, 25.0, 0),  # Salvaged iron armor patches, door frames, booths
    "mech":    (0.008, 1, 28.0, 0),  # Trusses, winches, portcullis bars, pipes, brackets
    "fine":    (0.003, 1, 32.0, 0),  # Rivets, bolts, lantern cages, grommets, latches
    "smooth":  (0.0,   0, 58.0, 0),  # Domes, sand drifts, cloth sails, corrugated sheets, amphorae
    "raw":     (0.0,   0, 34.0, 0),  # Emissive lantern glass & recessed dark window backings
}

WALL_WALK_Z = 6.90
WALL_TOP_Z = 8.50
WALL_BASE_Z = -1.80


def _make_warm_baked_desert_metal(
    name: str,
    base_id: str,
    tint: tuple[float, float, float],
    *,
    uv_scale: float = 0.65,
    metallic: float = 0.20,
    roughness: float = 0.82,
    dust_amount: float = 0.30,
) -> bpy.types.Material:
    """Matte sun-baked oxidized Kharis iron shader with ZERO cool-silver highlights."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    spec = mats.get(base_id) or mats["corrugated_rust"]
    maps = spec.get("maps", {})
    phys_m = float(spec.get("physical_size_m", 2.0))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.30)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, -160)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-720, 120)
    s = uv_scale / max(phys_m, 0.25)
    mp.inputs["Scale"].default_value = (s, s, s)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    def _tex(key: str, cs: str, loc: tuple[int, int]):
        rel = maps.get(key)
        if not rel:
            return None
        fp = pbr.PBR_LIB_DIR / rel
        if not fp.is_file():
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = loc
        node.projection = "BOX"
        node.projection_blend = 0.25
        node.image = pbr._load_image_cached(fp, colorspace=cs)
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    n_col = _tex("col", "sRGB", (-440, 260))
    n_nor = _tex("nor_gl", "Non-Color", (-440, -140))

    n_var = nt.nodes.new("ShaderNodeTexNoise")
    n_var.location = (-440, 520)
    n_var.inputs["Scale"].default_value = 0.26
    n_var.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_var.inputs["Vector"])

    if n_col is not None:
        tinted = pbr._mix_rgba(nt, "MULTIPLY", 1.0, n_col.outputs["Color"], tint, loc=(-120, 260))
    else:
        tinted = tint

    dust_fac = pbr._map_range(nt, n_var.outputs["Fac"], 0.25, 0.80, dust_amount * 0.45, dust_amount, loc=(80, 480), clamp=True)
    warmed = pbr._mix_rgba(nt, "MIX", dust_fac, tinted, (0.78, 0.56, 0.34), loc=(320, 240))
    nt.links.new(warmed, bsdf.inputs["Base Color"])

    if n_nor is not None:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (220, -140)
        nm.inputs["Strength"].default_value = 1.05
        nt.links.new(n_nor.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_kwg_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all 13 cohesive sun-baked Kharis desert wall & gate PBR materials."""
    pfx = f"KWG_{'twi' if twilight else 'day'}"
    em_mult = 2.4 if twilight else 1.0

    dark_win = bpy.data.materials.get(f"{pfx}_window_dark")
    if dark_win is None:
        dark_win = bpy.data.materials.new(f"{pfx}_window_dark")
        dark_win.use_nodes = True
        bsdf = dark_win.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.04, 0.025, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.94
            pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.08)

    return {
        "kwg_adobe": pbr.get_layered_material(
            f"{pfx}_adobe", "adobe_plaster",
            tint=(0.90, 0.70, 0.48), climate="arid", climate_amount=0.44,
            wealth=0.22, wear=0.72, uv_scale=0.34, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=1.08,
        ),
        "kwg_adobe_trim": pbr.get_layered_material(
            f"{pfx}_adobe_trim", "adobe_plaster",
            tint=(0.74, 0.50, 0.32), climate="arid", climate_amount=0.46,
            wealth=0.18, wear=0.78, uv_scale=0.38, triplanar=True,
            rough_bias=0.08, metallic_override=0.0, bump_strength=1.15,
        ),
        "kwg_adobe_pale": pbr.get_layered_material(
            f"{pfx}_adobe_pale", "adobe_plaster",
            tint=(0.95, 0.80, 0.60), climate="arid", climate_amount=0.38,
            wealth=0.36, wear=0.62, uv_scale=0.36, triplanar=True,
            rough_bias=0.05, metallic_override=0.0, bump_strength=0.98,
        ),
        "kwg_sandstone": pbr.get_layered_material(
            f"{pfx}_sandstone", "sandstone_block",
            tint=(0.82, 0.60, 0.40), climate="arid", climate_amount=0.42,
            wealth=0.24, wear=0.74, uv_scale=0.36, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=1.18,
        ),
        "kwg_sand_drift": pbr.get_layered_material(
            f"{pfx}_sand_drift", "desert_dirt",
            tint=(0.74, 0.52, 0.32) if not twilight else (0.30, 0.18, 0.10),
            climate="arid", climate_amount=0.16,
            wealth=0.14, wear=0.68, uv_scale=0.26, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.92,
        ),
        "kwg_rust_iron": _make_warm_baked_desert_metal(
            f"{pfx}_rust_iron", "corrugated_rust",
            tint=(0.88, 0.48, 0.25), uv_scale=0.72, metallic=0.18, roughness=0.82, dust_amount=0.28,
        ),
        "kwg_dark_iron": _make_warm_baked_desert_metal(
            f"{pfx}_dark_iron", "painted_steel",
            tint=(0.44, 0.28, 0.18), uv_scale=0.76, metallic=0.26, roughness=0.78, dust_amount=0.22,
        ),
        "kwg_hazard_rust": _make_warm_baked_desert_metal(
            f"{pfx}_hazard_rust", "painted_steel",
            tint=(0.88, 0.56, 0.20), uv_scale=0.75, metallic=0.14, roughness=0.82, dust_amount=0.34,
        ),
        "kwg_wood": pbr.get_layered_material(
            f"{pfx}_wood", "weathered_wood",
            tint=(0.66, 0.47, 0.30), climate="arid", climate_amount=0.40,
            wealth=0.18, wear=0.80, uv_scale=0.85, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=1.12,
        ),
        "kwg_cloth_crimson": pbr.get_layered_material(
            f"{pfx}_cloth_crimson", "canvas_tarp",
            tint=(0.76, 0.28, 0.15), climate="arid", climate_amount=0.26,
            wealth=0.26, wear=0.74, uv_scale=1.9, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=1.08,
        ),
        "kwg_cloth_ochre": pbr.get_layered_material(
            f"{pfx}_cloth_ochre", "canvas_tarp",
            tint=(0.86, 0.68, 0.40), climate="arid", climate_amount=0.24,
            wealth=0.28, wear=0.70, uv_scale=1.9, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=1.04,
        ),
        "kwg_lantern_warm": pbr.get_emissive_material(
            f"{pfx}_lantern_warm", (1.00, 0.68, 0.26), strength=7.5 * em_mult,
        ),
        "kwg_window_dark": dark_win,
    }


# ===========================================================================
# 2. KharisWallGateBuilder — Bespoke Desert Masonry, Domes, Arches & Fortifications
# ===========================================================================
class KharisWallGateBuilder(mkf.FrontierMicroBuilder):
    """High-craft desert fortress & living-wall CAD builder extending FrontierMicroBuilder."""

    def _tag(self, faces, mat: str) -> None:
        idx = KWG_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _build_bucket_obj(
        self,
        bucket: str,
        bm: bmesh.types.BMesh,
        theme_mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in KWG_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = KWG_BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.subdivision_type = "CATMULL_CLARK"
        elif b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        # Clean 1m=0.45 box-projected UVs for GLB / UE5 Nanite export
        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.45, co.y * 0.45)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.45, co.z * 0.45)
                else:
                    lp[uv_layer].uv = (co.x * 0.45, co.z * 0.45)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth"):
            try:
                wn = out_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
                wn.weight = 65
                wn.mode = "FACE_AREA"
                bpy.ops.object.select_all(action="DESELECT")
                out_obj.select_set(True)
                bpy.context.view_layer.objects.active = out_obj
                bpy.ops.object.modifier_apply(modifier=wn.name)
            except Exception:
                pass
        return out_obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        if not bucket_objs:
            raise RuntimeError(f"KharisWallGateBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [KWG_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh

    # -----------------------------------------------------------------------
    # Bespoke Kharis Desert Architectural Primitives
    # -----------------------------------------------------------------------

    def adobe_dome(
        self,
        center: tuple[float, float, float],
        radius: float,
        *,
        height_ratio: float = 0.78,
        drum_h: float = 0.36,
        mat: str = "kwg_adobe",
        trim_mat: str = "kwg_adobe_trim",
        finial: bool = True,
        iron_ribs: bool = False,
        segs: int = 24,
    ) -> None:
        """Authentic circular plastered Kharis adobe dome with drum collar, vent crown & optional iron ribs."""
        cx, cy, cz = center
        h = radius * height_ratio
        # Stepped mudbrick collar drum
        if drum_h > 0.02:
            self.cylinder((cx, cy, cz + drum_h * 0.5), radius * 1.04, drum_h, trim_mat, segs=segs, bucket="smooth", r_top=radius * 1.01)
            self.ring((cx, cy, cz + drum_h), radius * 1.06, radius * 0.94, 0.14, trim_mat, segs=segs, bucket="smooth")
        z_start = cz + drum_h
        # Slightly pointed/ovoid North-African / Tatooine mudbrick dome profile
        prof: list[tuple[float, float]] = [(radius * 0.98, z_start - 0.05)]
        n_ring = 11
        for i in range(n_ring + 1):
            t = i / n_ring
            ang = t * (math.pi * 0.5)
            r = radius * (math.cos(ang) ** 0.92)
            z = z_start + h * (math.sin(ang) ** 1.06)
            prof.append((max(0.06, r), z))
        self.lathe(prof, center=(cx, cy, 0.0), segs=segs, mat=mat, bucket="smooth", closed=False)

        if finial:
            z_top = z_start + h
            self.cylinder((cx, cy, z_top + 0.08), radius * 0.14, 0.22, trim_mat, segs=12, bucket="smooth", r_top=radius * 0.07)
            self.sphere((cx, cy, z_top + 0.24), radius * 0.09, "kwg_dark_iron" if iron_ribs else trim_mat, u_segs=10, v_segs=8, bucket="smooth")

        if iron_ribs:
            # Riveted oxidized starship iron reinforcement straps arcing over the dome
            for ri in range(4):
                ang_r = ri * math.pi * 0.25
                pts = []
                for k in range(13):
                    u = (k / 12.0 - 0.5) * math.pi * 0.94
                    phi = abs(u)
                    rx_m = (radius + 0.05) * (math.sin(phi) ** 0.92) * (1.0 if u >= 0 else -1.0)
                    rz_m = z_start + (h + 0.05) * (math.cos(phi) ** 1.06)
                    pts.append(Vector((cx + math.cos(ang_r) * rx_m, cy + math.sin(ang_r) * rx_m, rz_m)))
                self.sweep_polyline(pts, radius=0.055, ring_segs=8, mat="kwg_rust_iron", bucket="smooth")

    def warren_truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float = 1.30,
        width: float = 1.05,
        bays: int = 8,
        chord_r: float = 0.10,
        diag_r: float = 0.065,
        mat: str = "kwg_rust_iron",
        gusset_mat: str = "kwg_dark_iron",
    ) -> None:
        """True 3D 4-chord triangulated salvaged-steel Warren box truss spanning p0 -> p1."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 1e-3:
            return
        fwd = d.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = fwd.cross(up_ref).normalized()
        up = side.cross(fwd).normalized()
        hh, hw = height * 0.5, width * 0.5
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sy * hw) + up * (sz * hh)
                self.beam(tuple(v0 + off), tuple(v1 + off), chord_r * 2.0, chord_r * 2.0, mat, bucket="mech")
        for i in range(bays + 1):
            t = i / bays
            c = v0.lerp(v1, t)
            for sy in (-1.0, 1.0):
                pb = c + side * (sy * hw) - up * hh
                pt = c + side * (sy * hw) + up * hh
                self.beam(tuple(pb), tuple(pt), diag_r * 1.8, diag_r * 1.8, gusset_mat, bucket="mech")
                self.box(tuple(pb), (chord_r * 2.6, chord_r * 2.6, chord_r * 2.6), gusset_mat, bucket="fine")
                self.box(tuple(pt), (chord_r * 2.6, chord_r * 2.6, chord_r * 2.6), gusset_mat, bucket="fine")
            for sz in (-1.0, 1.0):
                pl = c - side * hw + up * (sz * hh)
                pr = c + side * hw + up * (sz * hh)
                self.beam(tuple(pl), tuple(pr), diag_r * 1.6, diag_r * 1.6, gusset_mat, bucket="mech")
            if i < bays:
                cn = v0.lerp(v1, (i + 1) / bays)
                for sy in (-1.0, 1.0):
                    if i % 2 == 0:
                        a, b_pt = c + side * (sy * hw) - up * hh, cn + side * (sy * hw) + up * hh
                    else:
                        a, b_pt = c + side * (sy * hw) + up * hh, cn + side * (sy * hw) - up * hh
                    self.beam(tuple(a), tuple(b_pt), diag_r * 1.7, diag_r * 1.7, mat, bucket="mech")
                for sz in (-1.0, 1.0):
                    a = c - side * hw + up * (sz * hh)
                    b_pt = cn + side * hw + up * (sz * hh)
                    self.tube(tuple(a), tuple(b_pt), diag_r * 0.65, gusset_mat, segs=8, bucket="smooth")

    def battered_wall_span(
        self,
        x0: float,
        x1: float,
        *,
        z_bot: float = WALL_BASE_Z,
        z_walk: float = WALL_WALK_Z,
        z_top: float = WALL_TOP_Z,
        y_ext_bot: float = -2.15,
        y_ext_top: float = -1.35,
        y_int: float = +1.35,
        mat: str = "kwg_adobe",
        trim_mat: str = "kwg_adobe_trim",
        stone_mat: str = "kwg_sandstone",
        add_battlements: bool = True,
        add_torons: bool = True,
        add_scuppers: bool = True,
        add_sand_skirt: bool = True,
        seed: float = 0.0,
    ) -> None:
        """Full battered Kharis fortified curtain wall span with plinth, stringcourse,
        walkway, stepped desert battlements, timber `toron` poles, scuppers & sand-drift skirt."""
        span = x1 - x0
        if span <= 0.5:
            return
        cx = 0.5 * (x0 + x1)

        # 1. Main thick battered mudbrick wall body (`z_bot .. z_walk`)
        self.tapered_prism(
            [(x0, y_ext_bot), (x1, y_ext_bot), (x1, y_int), (x0, y_int)],
            [(x0, y_ext_top), (x1, y_ext_top), (x1, y_int), (x0, y_int)],
            z_bot, z_walk, mat=mat, bucket="masonry",
        )
        # 2. Sandstone ashlar foundation plinth course (`z_bot .. +0.92`)
        self.tapered_prism(
            [(x0 - 0.02, y_ext_bot - 0.14), (x1 + 0.02, y_ext_bot - 0.14), (x1 + 0.02, y_int + 0.10), (x0 - 0.02, y_int + 0.10)],
            [(x0 - 0.02, y_ext_bot + 0.06), (x1 + 0.02, y_ext_bot + 0.06), (x1 + 0.02, y_int + 0.04), (x0 - 0.02, y_int + 0.04)],
            z_bot, 0.92, mat=stone_mat, bucket="stone",
        )
        # 3. Recessed horizontal terracotta stringcourse cornice (`Z = 4.15` & `Z = 6.72`)
        y_mid_ext = y_ext_bot + (y_ext_top - y_ext_bot) * ((4.15 - z_bot) / max(0.1, z_walk - z_bot))
        self.box((cx, y_mid_ext - 0.08, 4.15), (span + 0.04, 0.24, 0.28), trim_mat, bucket="masonry")
        self.box((cx, y_ext_top - 0.12, z_walk - 0.16), (span + 0.04, 0.34, 0.32), trim_mat, bucket="masonry")

        # 4. Walkable sandstone parapet flagstone deck (`Z = z_walk`) & interior low safety curb (`+Y`)
        self.box((cx, 0.5 * (y_ext_top + y_int), z_walk + 0.04), (span, y_int - y_ext_top + 0.06, 0.12), stone_mat, bucket="stone")
        self.box((cx, y_int - 0.18, z_walk + 0.42), (span, 0.34, 0.80), mat, bucket="masonry")
        self.box((cx, y_int - 0.18, z_walk + 0.86), (span + 0.02, 0.42, 0.12), trim_mat, bucket="stone")

        # 5. Exterior stepped crenellated desert battlements (`z_walk .. z_top`)
        if add_battlements:
            parapet_y = y_ext_top + 0.32
            # Continuous breastwork wall (`z_walk .. z_walk + 0.95`)
            self.box((cx, parapet_y, z_walk + 0.48), (span, 0.66, 0.96), mat, bucket="masonry")
            # Stepped desert merlons along crest (`z_walk + 0.95 .. z_top`)
            pitch_m = 2.40
            n_m = max(1, int(span / pitch_m))
            step_x = span / n_m
            for mi in range(n_m):
                mx = x0 + (mi + 0.5) * step_x
                # Lower merlon shoulder + stepped crown (classic Kasbah stepped battlement!)
                self.box((mx, parapet_y, z_walk + 1.18), (step_x * 0.62, 0.62, 0.48), mat, bucket="masonry")
                self.box((mx, parapet_y, z_top - 0.14), (step_x * 0.36, 0.58, 0.36), trim_mat, bucket="masonry")
                # Vertical arrow/sensor loophole notch on alternate merlons
                if mi % 2 == 0:
                    self.box((mx, parapet_y - 0.30, z_walk + 0.68), (0.16, 0.14, 0.52), "kwg_window_dark", bucket="raw")

        # 6. Carved sandstone rainwater scupper spouts projecting from exterior cornice
        if add_scuppers:
            sx = x0 + 3.0
            while sx <= x1 - 2.5:
                self.box((sx, y_ext_top - 0.42, z_walk - 0.14), (0.30, 0.88, 0.22), stone_mat, bucket="stone")
                self.box((sx, y_ext_top - 0.48, z_walk - 0.03), (0.16, 0.80, 0.08), "kwg_window_dark", bucket="raw")
                sx += 6.0

        # 7. Sun-bleached projecting timber `toron` scaffolding poles (authentic mudbrick desert wall!)
        if add_torons:
            for tz in (2.55, 5.15):
                frac = (tz - z_bot) / max(0.1, z_walk - z_bot)
                ty = y_ext_bot + (y_ext_top - y_ext_bot) * frac
                tx = x0 + 1.5 + (0.6 if tz > 4.0 else 0.0)
                while tx <= x1 - 1.2:
                    self.cylinder(
                        (tx, ty - 0.34, tz), 0.075, 0.86, "kwg_wood", segs=8, bucket="smooth",
                        rot=(math.pi * 0.5, 0.0, 0.0), r_top=0.062,
                    )
                    tx += 2.85

        # 8. Wind-drifted desert sand skirt sloping organically against the exterior base (`-Y`)
        if add_sand_skirt:
            self.sand_drift_skirt(x0, x1, y_wall=y_ext_bot + 0.15, y_out=y_ext_bot - 2.65, peak_z=1.18, seed=seed)

    def wall_buttress_pier(
        self,
        bx: float,
        *,
        width: float = 1.65,
        proj_bot: float = 1.35,
        proj_top: float = 0.55,
        y_face_bot: float = -2.10,
        y_face_top: float = -1.35,
        z_bot: float = WALL_BASE_Z,
        z_top: float = WALL_WALK_Z - 0.10,
        mat: str = "kwg_adobe_trim",
        cap_mat: str = "kwg_sandstone",
    ) -> None:
        """Heavy sloped battered exterior buttress counterfort pier with stepped sandstone cap."""
        hw_b = width * 0.54
        hw_t = width * 0.40
        self.tapered_prism(
            [(bx - hw_b, y_face_bot - proj_bot), (bx + hw_b, y_face_bot - proj_bot),
             (bx + hw_b, y_face_bot + 0.30), (bx - hw_b, y_face_bot + 0.30)],
            [(bx - hw_t, y_face_top - proj_top), (bx + hw_t, y_face_top - proj_top),
             (bx + hw_t, y_face_top + 0.30), (bx - hw_t, y_face_top + 0.30)],
            z_bot, z_top, mat=mat, bucket="masonry",
        )
        # Sloped sandstone cap crown
        self.tapered_prism(
            [(bx - hw_t - 0.08, y_face_top - proj_top - 0.08), (bx + hw_t + 0.08, y_face_top - proj_top - 0.08),
             (bx + hw_t + 0.08, y_face_top + 0.20), (bx - hw_t - 0.08, y_face_top + 0.20)],
            [(bx - hw_t * 0.85, y_face_top - proj_top * 0.35), (bx + hw_t * 0.85, y_face_top - proj_top * 0.35),
             (bx + hw_t * 0.85, y_face_top + 0.20), (bx - hw_t * 0.85, y_face_top + 0.20)],
            z_top, z_top + 0.45, mat=cap_mat, bucket="stone",
        )

    def masonry_arch_portal(
        self,
        cx: float,
        cy: float,
        *,
        span_w: float,
        spring_z: float,
        crown_z: float,
        top_z: float,
        depth_y: float,
        jamb_w: float = 1.6,
        z_bot: float = WALL_BASE_Z,
        wall_mat: str = "kwg_adobe",
        voussoir_mat: str = "kwg_sandstone",
        segs: int = 16,
    ) -> None:
        """True 3D vaulted desert archway with battered jamb piers, spandrel masonry above the
        arch extrados up to `top_z`, carved stepped sandstone voussoirs on BOTH faces, and
        100% unobstructed walkable barrel-vault tunnel underneath!"""
        rx = span_w * 0.5
        rz = max(0.4, crown_z - spring_z)
        hy = depth_y * 0.5
        x_left_out = cx - rx - jamb_w
        x_right_out = cx + rx + jamb_w

        # 1. Left & right flanking masonry jamb piers (`z_bot .. spring_z`)
        for side in (-1.0, 1.0):
            px = cx + side * (rx + jamb_w * 0.5)
            self.box((px, cy, 0.5 * (z_bot + spring_z)), (jamb_w, depth_y, spring_z - z_bot), wall_mat, bucket="masonry")
            # Sandstone impost capital ledge at arch springline
            self.box((cx + side * (rx + jamb_w * 0.45), cy, spring_z - 0.12), (jamb_w + 0.22, depth_y + 0.24, 0.26), voussoir_mat, bucket="stone")

        # 2. Spandrel wall masonry seamlessly bridging from the curved arch extrados up to `top_z`!
        #    Built as clean vertical radial wedge quads so ZERO gap & 100% open archway underneath!
        bm = self._bm("masonry")
        m_xf = self.xform
        faces = []
        # Include outer shoulder pillars from spring_z up to top_z
        for side in (-1.0, 1.0):
            px = cx + side * (rx + jamb_w * 0.5)
            self.box((px, cy, 0.5 * (spring_z + top_z)), (jamb_w, depth_y, top_z - spring_z), wall_mat, bucket="masonry")

        # Curved spandrel segments across `ang = pi .. 0` (left -> crown -> right)
        arch_pts: list[tuple[float, float]] = []
        for i in range(segs + 1):
            a = math.pi * (1.0 - i / segs)
            ax = cx + math.cos(a) * rx
            az = spring_z + math.sin(a) * rz
            arch_pts.append((ax, az))

        for i in range(segs):
            x0, z0 = arch_pts[i]
            x1, z1 = arch_pts[i + 1]
            # 8-vertex wedge prism between (x0,z0)-(x1,z1) at bottom and (x0,top_z)-(x1,top_z) at top
            y0, y1 = cy - hy, cy + hy
            v = [
                bm.verts.new(m_xf @ Vector((x0, y0, z0))),     # 0 front-bot-L
                bm.verts.new(m_xf @ Vector((x1, y0, z1))),     # 1 front-bot-R
                bm.verts.new(m_xf @ Vector((x1, y0, top_z))),  # 2 front-top-R
                bm.verts.new(m_xf @ Vector((x0, y0, top_z))),  # 3 front-top-L
                bm.verts.new(m_xf @ Vector((x0, y1, z0))),     # 4 back-bot-L
                bm.verts.new(m_xf @ Vector((x1, y1, z1))),     # 5 back-bot-R
                bm.verts.new(m_xf @ Vector((x1, y1, top_z))),  # 6 back-top-R
                bm.verts.new(m_xf @ Vector((x0, y1, top_z))),  # 7 back-top-L
            ]
            for q in (
                (v[0], v[1], v[2], v[3]),  # front face (-Y)
                (v[5], v[4], v[7], v[6]),  # back face (+Y)
                (v[3], v[2], v[6], v[7]),  # top face (+Z)
                (v[4], v[5], v[1], v[0]),  # vaulted barrel-soffit ceiling underside!
            ):
                try:
                    faces.append(bm.faces.new(q))
                except ValueError:
                    pass
        self._tag(faces, wall_mat)

        # 3. Carved alternating sandstone voussoir arch rings protruding slightly on BOTH faces (`-Y` & `+Y`)!
        v_thick = max(0.42, min(0.85, span_w * 0.085))
        for i in range(segs):
            a_mid = math.pi * (1.0 - (i + 0.5) / segs)
            is_key = (i == segs // 2 or i == (segs - 1) // 2)
            radial_len = v_thick * (1.28 if is_key else (1.08 if i % 2 == 0 else 0.94))
            arc_w = (math.pi / segs) * max(rx, rz) * 0.96
            vx = cx + math.cos(a_mid) * (rx + radial_len * 0.42)
            vz = spring_z + math.sin(a_mid) * (rz + radial_len * 0.42)
            rot_y = -(a_mid - math.pi * 0.5)
            for face_sgn in (-1.0, 1.0):
                vy = cy + face_sgn * (hy + 0.06)
                self.box(
                    (vx, vy, vz), (arc_w, 0.24, radial_len),
                    voussoir_mat, bucket="stone", rot=(0.0, rot_y, 0.0),
                )

    def sand_drift_skirt(
        self,
        x0: float,
        x1: float,
        *,
        y_wall: float = -2.0,
        y_out: float = -4.9,
        peak_z: float = 1.25,
        z_bot: float = -1.65,
        nx: int = 16,
        ny: int = 6,
        seed: float = 0.0,
        mat: str = "kwg_sand_drift",
    ) -> None:
        """Organically sculpted wind-blown Kharis desert sand drift mound hugging the exterior wall base."""
        bm = self._bm("smooth")
        m_xf = self.xform
        grid: list[list[Any]] = []
        bot_grid: list[list[Any]] = []

        for iy in range(ny + 1):
            ty = iy / ny  # 0 (wall face) -> 1 (outer desert toe)
            row, brow = [], []
            for ix in range(nx + 1):
                tx = ix / nx
                x = x0 + (x1 - x0) * tx
                # Soft organic wind-wave variation along X (tapered slightly near ends so neighboring spans blend!)
                wave = (
                    0.78
                    + 0.22 * math.sin(tx * math.pi * 3.0 + seed)
                    + 0.14 * math.cos(tx * math.pi * 5.0 - seed * 1.3)
                )
                y = y_wall + (y_out - y_wall) * ty
                # Concave wind-blown dune profile: climbs up wall, sweeps down below Z=0 at outer toe
                slope = (1.0 - ty) ** 1.75
                ripple = 0.06 * math.sin(tx * math.pi * 9.0 + ty * 4.2 + seed) * (1.0 - ty)
                z = (peak_z * wave * slope) - (1.25 * (ty ** 1.45)) + ripple
                row.append(bm.verts.new(m_xf @ Vector((x, y, z))))
                brow.append(bm.verts.new(m_xf @ Vector((x, y, z_bot))))
            grid.append(row)
            bot_grid.append(brow)

        faces = []
        for iy in range(ny):
            for ix in range(nx):
                try:
                    faces.append(bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]]))
                except ValueError:
                    pass
        # Skirt vertical sides along X ends & wall back so solid watertight volume
        for ix in range(nx):
            try:
                faces.append(bm.faces.new([bot_grid[0][ix], bot_grid[0][ix + 1], grid[0][ix + 1], grid[0][ix]]))
                faces.append(bm.faces.new([grid[ny][ix], grid[ny][ix + 1], bot_grid[ny][ix + 1], bot_grid[ny][ix]]))
            except ValueError:
                pass
        for iy in range(ny):
            try:
                faces.append(bm.faces.new([grid[iy][0], grid[iy + 1][0], bot_grid[iy + 1][0], bot_grid[iy][0]]))
                faces.append(bm.faces.new([bot_grid[iy][nx], bot_grid[iy + 1][nx], grid[iy + 1][nx], grid[iy][nx]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def wall_lantern(self, pos: tuple[float, float, float], *, arm_dir: tuple[float, float] = (0.0, 1.0)) -> None:
        """Wrought-iron desert bracket lantern with warm glowing glass core."""
        lx, ly, lz = pos
        ax, ay = arm_dir
        alen = max(1e-4, math.hypot(ax, ay))
        ux, uy = ax / alen, ay / alen
        # Wall mounting plate + curved bracket arm
        self.box((lx, ly, lz), (0.14, 0.14, 0.34), "kwg_dark_iron", bucket="fine")
        tip = (lx + ux * 0.42, ly + uy * 0.42, lz + 0.08)
        self.tube((lx, ly, lz + 0.08), tip, 0.028, "kwg_dark_iron", segs=8, bucket="smooth")
        self.tube((lx, ly, lz - 0.12), (lx + ux * 0.24, ly + uy * 0.24, lz + 0.08), 0.022, "kwg_dark_iron", segs=6, bucket="smooth")
        # Lantern hood, glowing warm core & bottom finial
        cx, cy = tip[0], tip[1]
        self.cylinder((cx, cy, lz - 0.04), 0.16, 0.10, "kwg_dark_iron", segs=8, bucket="fine", r_top=0.05)
        self.cylinder((cx, cy, lz - 0.22), 0.11, 0.26, "kwg_lantern_warm", segs=8, bucket="raw", r_top=0.13)
        self.cylinder((cx, cy, lz - 0.37), 0.05, 0.07, "kwg_dark_iron", segs=8, bucket="fine", r_top=0.12)

    def clay_amphora(self, pos: tuple[float, float, float], scale: float = 1.0) -> None:
        """Lathe-turned desert clay water/spice amphora jar."""
        prof = [
            (0.14 * scale, 0.00),
            (0.28 * scale, 0.24 * scale),
            (0.32 * scale, 0.48 * scale),
            (0.22 * scale, 0.70 * scale),
            (0.13 * scale, 0.84 * scale),
            (0.17 * scale, 0.94 * scale),
            (0.14 * scale, 0.98 * scale),
        ]
        self.lathe(prof, center=pos, segs=12, mat="kwg_adobe_trim", bucket="smooth", closed=False)

    def cargo_crate_stack(self, pos: tuple[float, float, float], yaw: float = 0.0) -> None:
        """Small weathered desert cargo crate & supply barrel cluster."""
        self.push_xform(Matrix.Translation(Vector(pos)) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4())
        self.chamfer_box((-0.42, 0.0, 0.42), (0.92, 0.76, 0.84), cut=0.06, mat="kwg_wood", bucket="plate")
        self.chamfer_box((+0.48, -0.08, 0.36), (0.72, 0.68, 0.72), cut=0.05, mat="kwg_rust_iron", bucket="plate")
        self.chamfer_box((-0.24, 0.06, 1.12), (0.64, 0.58, 0.56), cut=0.04, mat="kwg_adobe_trim", bucket="plate", rot=(0.0, 0.0, 0.22))
        self.cylinder((+0.54, +0.44, 0.44), 0.26, 0.88, "kwg_rust_iron", segs=12, bucket="smooth")
        self.ring((+0.54, +0.44, 0.68), 0.275, 0.25, 0.05, "kwg_dark_iron", segs=12, bucket="fine")
        self.pop_xform()

    def moisture_vaporator_mini(self, base_pos: tuple[float, float, float], height: float = 3.8) -> None:
        """Compact Tatooine-style rooftop/yard finned moisture vaporator."""
        bx, by, bz = base_pos
        self.cylinder((bx, by, bz + 0.35), 0.36, 0.70, "kwg_adobe_trim", segs=12, bucket="smooth", r_top=0.28)
        self.cylinder((bx, by, bz + height * 0.50), 0.16, height * 0.78, "kwg_rust_iron", segs=12, bucket="smooth", r_top=0.12)
        for rz in (0.38, 0.56, 0.74):
            self.ring((bx, by, bz + height * rz), 0.28, 0.16, 0.10, "kwg_dark_iron", segs=12, bucket="mech")
        # 3 vertical condenser fins
        for fi in range(3):
            a = fi * math.tau / 3.0
            fx = bx + math.cos(a) * 0.24
            fy = by + math.sin(a) * 0.24
            self.box((fx, fy, bz + height * 0.56), (0.34, 0.05, height * 0.48), "kwg_dark_iron", bucket="plate", rot=(0.0, 0.0, a))
        # Top sensor vanes
        self.cylinder((bx, by, bz + height * 0.94), 0.05, height * 0.18, "kwg_dark_iron", segs=8, bucket="smooth")
        self.box((bx, by, bz + height * 0.92), (0.72, 0.06, 0.12), "kwg_rust_iron", bucket="fine")

    def radar_dish_scrap(self, base_pos: tuple[float, float, float], yaw: float = 0.0, scale: float = 1.0) -> None:
        """Rusted salvaged starship parabolic watch-dish on tripod mast."""
        self.push_xform(Matrix.Translation(Vector(base_pos)) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4())
        s = scale
        # Tripod base + central mast
        for i in range(3):
            a = i * math.tau / 3.0
            self.tube((math.cos(a) * 0.65 * s, math.sin(a) * 0.65 * s, 0.0), (0.0, 0.0, 1.45 * s), 0.055 * s, "kwg_dark_iron", segs=8, bucket="smooth")
        self.cylinder((0.0, 0.0, 0.95 * s), 0.11 * s, 1.90 * s, "kwg_dark_iron", segs=10, bucket="smooth")
        # Angled parabolic salvage dish
        dish_prof = [(0.14 * s, 0.0), (0.48 * s, 0.10 * s), (0.90 * s, 0.28 * s), (1.18 * s, 0.50 * s), (1.12 * s, 0.54 * s), (0.14 * s, 0.08 * s)]
        tilt = (math.radians(56.0), 0.0, 0.0)
        self.lathe(dish_prof, center=(0.0, -0.15 * s, 1.85 * s), segs=18, mat="kwg_rust_iron", bucket="smooth", rot=tilt, closed=False)
        # Feed horn mast
        self.tube((0.0, -0.15 * s, 1.85 * s), (0.0, -0.95 * s, 2.38 * s), 0.04 * s, "kwg_dark_iron", segs=8, bucket="smooth")
        self.sphere((0.0, -0.98 * s, 2.40 * s), 0.10 * s, "kwg_hazard_rust", u_segs=10, v_segs=8, bucket="smooth")
        self.pop_xform()

    def hanging_banner(self, top_pos: tuple[float, float, float], width: float = 1.65, height: float = 4.6, mat: str = "kwg_cloth_crimson") -> None:
        """Vertical sun-faded desert cloth banner hanging from a timber pole with notched tail."""
        bx, by, bz = top_pos
        self.cylinder((bx, by, bz), 0.055, width + 0.45, "kwg_wood", segs=8, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        self.catenary_cloth(
            width=width, depth=height, sag_x=0.06, sag_y=0.05, slope_z=0.0,
            ripple_amp=0.045, thick=0.025, nx=10, ny=12,
            center=(bx, by - 0.08, bz - height * 0.5),
            rot=(math.pi * 0.5, 0.0, 0.0), mat=mat, scallop_x=0.04,
        )

    def rusted_patch_plate(self, pos: tuple[float, float, float], size: tuple[float, float], yaw: float = 0.0, tilt_x: float = 0.0) -> None:
        """Bolted salvaged starship hull armor patch plate with corner rivet rings."""
        w, h = size
        self.push_xform(Matrix.Translation(Vector(pos)) @ Euler((tilt_x, 0.0, yaw), "XYZ").to_matrix().to_4x4())
        self.chamfer_box((0.0, 0.0, 0.0), (w, 0.14, h), cut=0.08, mat="kwg_rust_iron", bucket="plate", axis="Y")
        self.box((0.0, -0.07, 0.0), (w * 0.88, 0.05, 0.12), "kwg_dark_iron", bucket="mech")
        for sx in (-0.42, 0.42):
            for sz in (-0.38, 0.38):
                self.cylinder((sx * w, -0.09, sz * h), 0.05, 0.06, "kwg_dark_iron", segs=6, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        self.pop_xform()


# ===========================================================================
# 3. ALL 14 BESPOKE KHARIS WALL, LIVING-OUTSKIRT & MULTI-GATE MODULES!
# ===========================================================================

# MODULE 1: `kwg_curtain_wall_straight_24m`
def build_kwg_curtain_wall_straight_24m(b: KharisWallGateBuilder) -> None:
    """24.6 m thick battered mudbrick & sandstone defense wall (8.5 m tall) with buttresses,
    stepped battlements, salvaged-iron patch plating, scuppers, wall-walk & sand-drift skirt."""
    b.battered_wall_span(-12.35, +12.35, seed=1.1)

    # 4 monumental sloped exterior buttress piers
    for bx in (-9.0, -3.0, +3.0, +9.0):
        b.wall_buttress_pier(bx, width=1.70, proj_bot=1.40, proj_top=0.58)

    # 3 recessed interior relieving pilasters & shaded storage alcoves (`+Y` city side!)
    for px in (-10.0, -3.3, +3.3, +10.0):
        b.box((px, +1.55, 3.2), (1.10, 0.65, 6.8), "kwg_adobe_trim", bucket="masonry")
        b.box((px, +1.62, 6.72), (1.28, 0.82, 0.34), "kwg_sandstone", bucket="stone")
    for ax in (-6.65, 0.0, +6.65):
        # Shallow interior sandstone lintel & recessed timber bench/crates
        b.box((ax, +1.48, 3.55), (4.8, 0.42, 0.28), "kwg_sandstone", bucket="stone")
        b.wall_lantern((ax, +1.42, 3.15), arm_dir=(0.0, +1.0))
    b.cargo_crate_stack((-6.65, +1.92, 0.0), yaw=0.12)
    b.clay_amphora((+6.10, +1.88, 0.0), scale=1.15)
    b.clay_amphora((+6.85, +1.85, 0.0), scale=0.92)

    # Bolted salvaged starship iron armor patch plates on the sun-beaten exterior face
    b.rusted_patch_plate((-6.0, -1.85, 3.05), (2.4, 1.55), tilt_x=math.radians(5.2))
    b.rusted_patch_plate((+6.0, -1.65, 5.15), (2.1, 1.25), tilt_x=math.radians(5.2))
    b.wall_lantern((0.0, -1.78, 5.45), arm_dir=(0.0, -1.0))

    # Wave 6A Tier-3 Mos Eisley Medina Curtain Wall Detailing (Wall-walk Z=6.90 stays 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Eroded parapet coping drip trim along interior wall-walk curb & exterior stringcourse
    t3.add_architectural_coping_drip_trim(
        b, (0.0, +1.18, WALL_WALK_Z + 0.90), length=23.8, width=0.38, height=0.14, joints=8,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, (0.0, -1.60, 6.72), length=23.6, width=0.30, height=0.14, joints=8,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    # Bolted iron repair plates, corrugated scrap patches & gusset brackets on exterior buttress bays
    for bx in (-9.0, -3.0, +3.0, +9.0):
        t3.add_recessed_hex_bolt_plate(
            b, (bx, -2.25, 4.15), width=0.92, height=0.68, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (bx, -1.85, 6.45), length=0.62, height=0.58, thick=0.045, flange_w=0.14,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    for cx_p, cz_p in ((-6.0, 3.05), (0.0, 2.85), (+6.0, 5.15)):
        t3.add_corrugated_ribbed_sheet_panel(
            b, (cx_p, -1.78, cz_p), width=2.25, height=1.35, depth=0.06, ribs=8,
            rot=(math.radians(5.2), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
            rivet_mat="brass", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-11.2, -1.85, 4.15), (+11.2, -1.85, 4.15), width=0.14, thick=0.03, pitch=0.52, rivet_r=0.016,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )
    # Interior medina side (+Y): recessed louver vents, external moisture plumbing, timber bench & caged lanterns
    for ax in (-6.65, 0.0, +6.65):
        t3.add_angled_louver_vent_grille(
            b, (ax, +1.42, 4.85), width=1.65, height=0.72, depth=0.14, blade_count=6, angle_deg=28.0,
            rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark",
            bolt_mat="hull", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (ax, +1.76, 3.05), radius=0.13, height=0.28, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    t3.add_bullnose_slat_bench_deck(
        b, (0.0, +1.82, 0.48), length=3.20, depth=0.68, thick=0.08, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-3.3, +1.92, 2.35), pipe_r=0.12, bend_r=0.26, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-3.3, +2.05, 1.55), radius=0.18, spokes=4, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-3.3, +1.88, 2.55), (-1.5, +1.68, 3.45), (+1.5, +1.68, 3.45), (+3.3, +1.88, 2.55),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+3.3, +1.92, 2.25), width=0.42, height=0.52, depth=0.16, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (0.0, 0.0, WALL_WALK_Z + 0.08), length=4.6, width=0.72, depth=0.05, bar_pitch=0.18,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )


# MODULE 2: `kwg_curtain_wall_damaged_patch_24m`
def build_kwg_curtain_wall_damaged_patch_24m(b: KharisWallGateBuilder) -> None:
    """Battle-worn / sand-eroded 24.6 m wall span patched with bolted curved starship hull ribs,
    overlapping 3D corrugated rust plates, steel X-braces, walkway bridge & ragged tarp canopy."""
    # Intact flanking battered wall shoulders
    b.battered_wall_span(-12.35, -5.0, seed=2.3, add_sand_skirt=False)
    b.battered_wall_span(+5.0, +12.35, seed=2.9, add_sand_skirt=False)
    b.wall_buttress_pier(-9.2, width=1.65, proj_bot=1.35, proj_top=0.55)
    b.wall_buttress_pier(+9.2, width=1.65, proj_bot=1.35, proj_top=0.55)

    # Crumbled/eroded lower masonry breastwork across the central breach (`X = -5.4..+5.4`)
    b.tapered_prism(
        [(-5.4, -2.25), (+5.4, -2.25), (+5.4, +1.40), (-5.4, +1.40)],
        [(-5.2, -1.75), (+5.2, -1.75), (+5.2, +1.35), (-5.2, +1.35)],
        WALL_BASE_Z, 3.35, mat="kwg_adobe", bucket="masonry",
    )
    # Jagged stepped masonry break edges on left & right of breach
    for side in (-1.0, 1.0):
        b.box((side * 4.55, -0.25, 4.4), (1.45, 2.75, 2.2), "kwg_adobe_trim", bucket="masonry")
        b.box((side * 3.85, -0.30, 3.8), (1.10, 2.55, 1.4), "kwg_sandstone", bucket="stone")

    # 5 Curved Salvaged Starship Hull Ribs bolted vertically across the exterior breach!
    for rx in (-4.0, -2.0, 0.0, +2.0, +4.0):
        pts = [
            Vector((rx, -2.35, 0.2)),
            Vector((rx, -2.18, 2.4)),
            Vector((rx, -1.82, 4.8)),
            Vector((rx, -1.48, 6.8)),
            Vector((rx, -1.32, 8.25)),
        ]
        b.sweep_polyline(pts, radius=0.16, ring_segs=10, mat="kwg_dark_iron", bucket="mech")
        # Bolted anchor footplate & mid-span collar
        b.chamfer_box((rx, -2.22, 1.4), (0.62, 0.28, 0.65), cut=0.06, mat="kwg_rust_iron", bucket="plate", axis="Y")
        b.chamfer_box((rx, -1.80, 4.8), (0.58, 0.26, 0.55), cut=0.05, mat="kwg_rust_iron", bucket="plate", axis="Y")

    # Overlapping 3D sinusoidal dented corrugated rusted starship plates sealing the breach!
    for cx_p, cz_p, w_p, h_p, sd in (
        (-2.6, 5.15, 4.8, 3.6, 1.4),
        (+2.4, 5.35, 5.0, 3.5, 2.7),
        ( 0.0, 6.75, 6.4, 2.6, 4.1),
    ):
        b.corrugated_sheet(
            width=w_p, height=h_p, wave_amp=0.055, wave_pitch=0.22, thick=0.025, dent_amp=0.045,
            dent_seed=sd, center=(cx_p, -1.48, cz_p), rot=(math.radians(6.0), 0.0, 0.0),
            mat="kwg_rust_iron", vertical_waves=True,
        )
    # Interior corrugated backing panel
    b.corrugated_sheet(
        width=10.2, height=4.2, wave_amp=0.045, wave_pitch=0.24, thick=0.024, dent_amp=0.035,
        dent_seed=5.3, center=(0.0, +1.28, 5.25), mat="kwg_rust_iron", vertical_waves=False,
    )

    # Heavy forged iron X-bracing I-beams across exterior & interior
    b.beam((-4.4, -1.92, 3.1), (+4.4, -1.52, 7.2), 0.22, 0.22, "kwg_dark_iron", bucket="mech")
    b.beam((+4.4, -1.92, 3.1), (-4.4, -1.52, 7.2), 0.22, 0.22, "kwg_dark_iron", bucket="mech")
    b.beam((-5.1, +1.42, 3.4), (+5.1, +1.42, 6.8), 0.18, 0.18, "kwg_dark_iron", bucket="mech")
    b.beam((+5.1, +1.42, 3.4), (-5.1, +1.42, 6.8), 0.18, 0.18, "kwg_dark_iron", bucket="mech")

    # Timber & steel-beam repair catwalk restoring the continuous Z=6.9 m wall-walk across the breach!
    b.box((0.0, -0.05, WALL_WALK_Z - 0.06), (10.6, 2.55, 0.22), "kwg_dark_iron", bucket="mech")
    for px in range(-48, 50, 8):
        b.box((px * 0.1, -0.05, WALL_WALK_Z + 0.08), (0.68, 2.45, 0.09), "kwg_wood", bucket="plate")
    # Salvaged iron guardrail posts & pipe rails on interior edge
    for gx in (-4.2, -1.4, +1.4, +4.2):
        b.cylinder((gx, +1.18, WALL_WALK_Z + 0.55), 0.055, 1.05, "kwg_dark_iron", segs=8, bucket="smooth")
    b.tube((-5.0, +1.18, WALL_WALK_Z + 0.98), (+5.0, +1.18, WALL_WALK_Z + 0.98), 0.04, "kwg_dark_iron", segs=8, bucket="smooth")

    # Ragged sun-bleached ochre tarp canopy lashed over the repair guard post!
    for px, py in ((-4.2, -1.15), (+4.2, -1.15), (-4.2, +1.18), (+4.2, +1.18)):
        b.cylinder((px, py, WALL_WALK_Z + 1.55), 0.065, 3.0, "kwg_wood", segs=8, bucket="smooth")
    b.catenary_cloth(
        width=8.8, depth=2.95, sag_x=0.32, sag_y=0.16, slope_z=-0.22, ripple_amp=0.055, thick=0.025,
        nx=16, ny=10, center=(0.0, 0.0, WALL_WALK_Z + 2.85), mat="kwg_cloth_ochre", scallop_x=0.16,
    )

    # Sandstone rubble talus & deep wind-drifted sand across the breach exterior base!
    b.sand_drift_skirt(-12.35, +12.35, y_wall=-2.05, y_out=-5.40, peak_z=1.72, seed=2.5)
    for rx, ry, rz, rs in (
        (-3.2, -2.95, 0.95, 0.92), (-1.4, -3.45, 0.72, 1.15), (+0.8, -3.10, 0.85, 0.98),
        (+2.9, -3.65, 0.58, 0.88), (-0.4, -2.65, 1.25, 0.78),
    ):
        b.chamfer_box((rx, ry, rz), (rs * 1.35, rs * 1.10, rs * 0.72), cut=0.16, mat="kwg_sandstone", bucket="stone", rot=(0.18, -0.14, rx))
    b.wall_lantern((0.0, +1.42, 3.85), arm_dir=(0.0, +1.0))
    b.wall_lantern((-4.4, -1.82, 4.95), arm_dir=(0.0, -1.0))

    # Wave 6A Tier-3 Battle-Patched Breach Detailing (Walkway bridge Z=6.90 stays 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Bolted hull-rib splice plates, anchor flanges, gussets & rivet strips across the 5 exterior breach ribs
    for rx in (-4.0, -2.0, 0.0, +2.0, +4.0):
        t3.add_recessed_hex_bolt_plate(
            b, (rx, -2.26, 1.40), width=0.66, height=0.66, thick=0.04, cols=2, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (rx, -1.68, 6.25), length=0.58, height=0.54, thick=0.045, flange_w=0.14,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    for cx_p, cz_p in ((-2.6, 5.15), (+2.4, 5.35)):
        t3.add_corrugated_ribbed_sheet_panel(
            b, (cx_p, -1.56, cz_p), width=3.45, height=2.25, depth=0.07, ribs=10,
            rot=(math.radians(6.0), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
            rivet_mat="brass", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-4.8, -1.68, 3.55), (+4.8, -1.68, 3.55), width=0.14, thick=0.03, pitch=0.38, rivet_r=0.016,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )
    # Frayed guard-post tarp awning tension struts & grommets + timber-slat breach walkway deck reinforcement
    for gx in (-4.1, 0.0, +4.1):
        t3.add_awning_tension_strut_and_grommet(
            b, (gx, +1.15, WALL_WALK_Z + 2.85), (gx, -1.12, WALL_WALK_Z + 2.65), strut_r=0.030, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    t3.add_grated_trench_frame(
        b, (0.0, -0.05, WALL_WALK_Z + 0.09), length=6.8, width=0.88, depth=0.05, bar_pitch=0.18,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )
    # Interior bypass moisture plumbing, shutoff valve, braided cable loom, breaker box & caged lanterns
    t3.add_flanged_pipe_elbow_manifold(
        b, (-4.6, +1.52, 2.65), pipe_r=0.12, bend_r=0.26, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+4.6, +1.55, 2.25), radius=0.20, spokes=4, stem_h=0.16, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-4.6, +1.48, 2.95), (-1.8, +1.55, 4.15), (+1.8, +1.55, 4.15), (+4.6, +1.48, 2.55),
        radius=0.038, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+5.4, +1.52, 1.85), width=0.52, height=0.64, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_warm", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, +1.68, 3.65), radius=0.14, height=0.28, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, (-8.6, +1.18, WALL_WALK_Z + 0.90), length=6.8, width=0.36, height=0.14, joints=3,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, (+8.6, +1.18, WALL_WALK_Z + 0.90), length=6.8, width=0.36, height=0.14, joints=3,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )


# MODULE 3: `kwg_wall_corner_bastion_16m`
def build_kwg_wall_corner_bastion_16m(b: KharisWallGateBuilder) -> None:
    """Rounded domed adobe & iron-ribbed corner watch-bastion tower (13.8 m tall + radar dish)
    with recessed archer/sensor slits, flanking curtain tie-ins & wrap-around interior stone stairs."""
    # Flanking curtain wall connector stubs (`X = -8.2..-4.2` & `+4.2..+8.2`) for airtight corner joints!
    b.battered_wall_span(-8.25, -4.15, seed=3.1, add_sand_skirt=False, add_scuppers=False)
    b.battered_wall_span(+4.15, +8.25, seed=3.7, add_sand_skirt=False, add_scuppers=False)

    # Monumental rounded 16-sided battered mudbrick watch-bastion tower (`Z = -1.8 .. +10.2 m`)
    tc = (0.0, -0.45)
    b.cylinder((tc[0], tc[1], 0.5 * (WALL_BASE_Z + 1.15)), 5.75, 1.15 - WALL_BASE_Z, "kwg_sandstone", segs=16, bucket="stone", r_top=5.48)
    b.cylinder((tc[0], tc[1], 0.5 * (1.15 + 10.15)), 5.42, 9.00, "kwg_adobe", segs=16, bucket="masonry", r_top=4.55)
    # Two protruding terracotta cornice bands
    b.ring((tc[0], tc[1], 4.65), 5.26, 4.70, 0.34, "kwg_adobe_trim", segs=16, bucket="masonry")
    b.ring((tc[0], tc[1], 9.95), 4.82, 4.25, 0.38, "kwg_adobe_trim", segs=16, bucket="masonry")

    # 8 radial battered buttress pilasters around the outer bastion face (`-Y` & flanks)
    for bi in range(8):
        a = math.radians(-165.0 + bi * 22.0)  # sweeping across exterior -Y arc
        ca, sa = math.cos(a), math.sin(a)
        px = tc[0] + ca * 5.05
        py = tc[1] + sa * 5.05
        b.box((px, py, 4.1), (0.86, 1.15, 9.4), "kwg_adobe_trim", bucket="masonry", rot=(0.0, 0.0, a + math.pi * 0.5))

    # 6 deep recessed vertical archer / sensor embrasure slits around upper watch chamber (`Z = 6.0..8.6 m`)
    for si in range(6):
        a = math.radians(-155.0 + si * 26.0)
        ca, sa = math.cos(a), math.sin(a)
        sx = tc[0] + ca * 4.78
        sy = tc[1] + sa * 4.78
        b.box((sx, sy, 7.35), (0.68, 0.52, 2.05), "kwg_sandstone", bucket="stone", rot=(0.0, 0.0, a + math.pi * 0.5))
        b.box((tc[0] + ca * 4.88, tc[1] + sa * 4.88, 7.35), (0.24, 0.24, 1.55), "kwg_window_dark", bucket="raw", rot=(0.0, 0.0, a + math.pi * 0.5))

    # Protruding `toron` timber poles radiating from the drum
    for tz in (3.2, 6.2, 8.9):
        rr = 5.25 - (tz / 10.2) * 0.65
        for ti in range(10):
            a = math.radians(-170.0 + ti * 19.0)
            b.cylinder(
                (tc[0] + math.cos(a) * (rr + 0.25), tc[1] + math.sin(a) * (rr + 0.25), tz),
                0.075, 0.90, "kwg_wood", segs=8, bucket="smooth",
                rot=(math.pi * 0.5, 0.0, a + math.pi * 0.5),
            )

    # Crenellated upper watch-deck parapet (`Z = 10.15 .. 11.45 m`)
    b.ring((tc[0], tc[1], 10.55), 4.72, 4.10, 0.82, "kwg_adobe", segs=16, bucket="masonry")
    for mi in range(12):
        a = mi * math.tau / 12.0
        mx = tc[0] + math.cos(a) * 4.40
        my = tc[1] + math.sin(a) * 4.40
        b.box((mx, my, 11.20), (1.15, 0.58, 0.64), "kwg_adobe_trim", bucket="masonry", rot=(0.0, 0.0, a + math.pi * 0.5))

    # Prominent circular iron-ribbed adobe dome crowning the bastion (`Z = 10.35 .. 13.55 m`) + rusted radar dish!
    b.adobe_dome((tc[0], tc[1], 10.25), 3.35, height_ratio=0.82, drum_h=0.45, mat="kwg_adobe", trim_mat="kwg_adobe_trim", finial=False, iron_ribs=True)
    b.radar_dish_scrap((tc[0] + 1.35, tc[1] - 0.85, 12.55), yaw=math.radians(-18.0), scale=1.05)

    # Interior (`+Y`) Recessed Guardroom Doorway & Wrap-Around Exterior Stone Staircase up to Z=6.9 m!
    b.box((0.0, +4.45, 1.55), (2.25, 0.68, 3.10), "kwg_sandstone", bucket="stone")
    b.box((0.0, +4.65, 1.40), (1.42, 0.24, 2.55), "kwg_wood", bucket="plate")
    b.wall_lantern((+1.35, +4.65, 2.65), arm_dir=(0.0, +1.0))

    # Curved wrap-around stone stairs hugging the interior (`+Y`) drum climbing from ground Z=0 to wall-walk Z=6.9 m!
    n_steps = 26
    for si in range(n_steps):
        frac = si / (n_steps - 1)
        ang = math.radians(155.0 - frac * 120.0)  # wraps from left (+X<0,+Y) across back (+Y) to right parapet
        z_s = frac * WALL_WALK_Z
        r_mid = 5.42
        sx = tc[0] + math.cos(ang) * r_mid
        sy = tc[1] + math.sin(ang) * r_mid
        # Masonry support pier under every step + sandstone tread
        b.box((sx, sy, 0.5 * (WALL_BASE_Z + z_s)), (0.95, 1.48, z_s - WALL_BASE_Z), "kwg_adobe", bucket="masonry", rot=(0.0, 0.0, ang))
        b.box((sx, sy, z_s + 0.07), (1.02, 1.56, 0.16), "kwg_sandstone", bucket="stone", rot=(0.0, 0.0, ang))
        # Outer stair handrail parapet
        rx = tc[0] + math.cos(ang) * (r_mid + 0.68)
        ry = tc[1] + math.sin(ang) * (r_mid + 0.68)
        b.box((rx, ry, z_s + 0.52), (0.85, 0.26, 0.92), "kwg_adobe_trim", bucket="masonry", rot=(0.0, 0.0, ang))

    # Exterior sand-drift mound hugging the curved bastion foot
    b.sand_drift_skirt(-8.2, +8.2, y_wall=-5.25, y_out=-8.05, peak_z=1.45, seed=3.4)

    # Wave 6A Tier-3 Corner Watch-Bastion Detailing (Wrap-around stairs & guardroom portal stay 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Louvered desert shutter cages & bolted iron straps around upper watch slits
    for si in range(6):
        a = math.radians(-155.0 + si * 26.0)
        ca, sa = math.cos(a), math.sin(a)
        sx = tc[0] + ca * 4.86
        sy = tc[1] + sa * 4.86
        t3.add_angled_louver_vent_grille(
            b, (sx, sy, 7.35), width=0.58, height=1.35, depth=0.12, blade_count=6, angle_deg=30.0,
            rot=(0.0, 0.0, a + math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
            bolt_mat="brass", palette=pal,
        )
        if si % 2 == 0:
            t3.add_recessed_hex_bolt_plate(
                b, (tc[0] + ca * 5.20, tc[1] + sa * 5.20, 4.65), width=0.78, height=0.46, thick=0.04,
                cols=3, rows=2, bolt_r=0.016, rot=(math.pi * 0.5, 0.0, a + math.pi * 0.5),
                plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
            )
    # Bolted corrugated hull armor repairs on outer bastion flank & guardroom door hardware
    t3.add_corrugated_ribbed_sheet_panel(
        b, (tc[0] - 4.92, tc[1] - 1.25, 3.15), width=1.85, height=1.65, depth=0.06, ribs=7,
        rot=(0.0, 0.0, -math.pi * 0.42), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_hinge_knuckle_pin(
        b, (-0.72, +4.76, 1.85), length=0.44, leaf_w=0.08, leaf_t=0.02, knuckle_r=0.022, knuckles=5,
        rot=(0.0, 0.0, math.pi), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (+0.62, +4.76, 1.35), width=0.14, height=0.22, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", paddle_mat="hull", pin_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, +4.76, 2.75), length=2.10, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi), track_mat="gunmetal", rail_mat="hull", seal_mat="dark",
        carriage_mat="brass", palette=pal,
    )
    # Radar dish base anchor flange, heatsink transceiver, breaker box & braided dish feed cable
    t3.add_machined_anchor_flange(
        b, (tc[0] + 1.35, tc[1] - 0.85, 12.60), outer_r=0.58, inner_r=0.22, height=0.20, bolt_count=8, gusset_count=4,
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (tc[0] - 1.65, tc[1] - 2.65, 10.65), width=0.78, depth=0.48, height=0.68, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (tc[0] + 2.25, tc[1] - 2.15, 10.75), width=0.44, height=0.54, depth=0.16, glands_bottom=3, glands_side=2,
        box_mat="gunmetal", lid_mat="hull", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (tc[0] + 2.25, tc[1] - 2.15, 11.05), (tc[0] + 1.95, tc[1] - 1.65, 11.85),
        (tc[0] + 1.65, tc[1] - 1.25, 12.45), (tc[0] + 1.35, tc[1] - 0.85, 13.45),
        radius=0.036, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (tc[0] - 2.15, tc[1] - 3.65, 11.25), radius=0.15, height=0.30, guard_posts=4,
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    # Flanking curtain-wall stub coping drip trim & moisture pipe manifold
    for cx_s in (-6.2, +6.2):
        t3.add_architectural_coping_drip_trim(
            b, (cx_s, +1.18, WALL_WALK_Z + 0.90), length=3.8, width=0.36, height=0.14, joints=2,
            coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-5.8, +1.55, 2.45), pipe_r=0.12, bend_r=0.25, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-5.8, +1.68, 1.65), radius=0.18, spokes=4, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )


# MODULE 4: `kwg_wall_attached_dome_house_16m`
def build_kwg_wall_attached_dome_house_16m(b: KharisWallGateBuilder) -> None:
    """LIVING WALL MODULE (16.6 m): Full 8.5 m fortified wall physically fused with 2-story
    circular-domed desert dwellings, arched shaded porches, rooftop vaporator & laundry awnings."""
    # Continuous fortified exterior wall core across full 16.6 m width
    b.battered_wall_span(-8.30, +8.30, seed=4.2)
    b.wall_buttress_pier(-5.8, width=1.60, proj_bot=1.32, proj_top=0.52)
    b.wall_buttress_pier(+5.8, width=1.60, proj_bot=1.32, proj_top=0.52)

    # GROUND FLOOR DWELLING BLOCK fused directly into inner wall face (`Y = +1.0 .. +9.2 m`, `Z = -1.6 .. +3.9 m`)
    # Solid rear living core (`Y = +1.0 .. +6.8 m`)
    b.tapered_prism(
        [(-7.8, +1.0), (+7.8, +1.0), (+7.8, +6.9), (-7.8, +6.9)],
        [(-7.6, +1.0), (+7.6, +1.0), (+7.6, +6.6), (-7.6, +6.6)],
        WALL_BASE_Z, 3.90, mat="kwg_adobe", bucket="masonry",
    )
    # 3-Bay Shaded Arched Front Porch Colonnade facing `+Y` interior street (`Y = +6.6 .. +9.2 m`)!
    b.box((0.0, +7.85, -0.78), (15.8, 3.0, 1.72), "kwg_sandstone", bucket="stone")  # Porch plinth floor to Z=0.08
    for ax in (-4.8, 0.0, +4.8):
        b.masonry_arch_portal(
            ax, +8.75, span_w=3.20, spring_z=2.15, crown_z=3.45, top_z=4.05, depth_y=0.95, jamb_w=0.80,
            wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=12,
        )
    # Porch roof slab & low rooftop parapet coping
    b.box((0.0, +7.70, 3.92), (15.6, 2.85, 0.28), "kwg_adobe_trim", bucket="masonry")
    b.box((0.0, +9.12, 4.24), (15.6, 0.36, 0.56), "kwg_adobe", bucket="masonry")

    # Recessed carved desert timber doorway & shuttered windows inside the shaded porch (`Y = +6.7 m`)
    b.box((-0.2, +6.75, 1.38), (1.72, 0.35, 2.62), "kwg_sandstone", bucket="stone")
    b.box((-0.2, +6.85, 1.32), (1.28, 0.16, 2.38), "kwg_wood", bucket="plate")
    for wx in (-4.8, +4.8):
        b.box((wx, +6.78, 2.15), (1.42, 0.32, 1.18), "kwg_adobe_trim", bucket="stone")
        b.box((wx, +6.86, 2.15), (1.06, 0.14, 0.88), "kwg_window_dark", bucket="raw")
        b.box((wx, +6.98, 1.56), (1.52, 0.36, 0.14), "kwg_sandstone", bucket="stone")

    # SECOND FLOOR STEPPED DOMED RESIDENCE (`X = -7.4 .. +2.2, Y = +1.0 .. +7.8 m, Z = 3.9 .. 7.45 m`)
    b.tapered_prism(
        [(-7.4, +1.0), (+2.2, +1.0), (+2.2, +7.8), (-7.4, +7.8)],
        [(-7.2, +1.0), (+2.0, +1.0), (+2.0, +7.5), (-7.2, +7.5)],
        3.85, 7.45, mat="kwg_adobe_pale", bucket="masonry",
    )
    # Recessed upper shuttered windows + projecting wooden vigas (roof beams!)
    for wx in (-5.0, -0.6):
        b.box((wx, +7.62, 5.75), (1.25, 0.30, 1.12), "kwg_adobe_trim", bucket="stone")
        b.box((wx, +7.70, 5.75), (0.88, 0.14, 0.84), "kwg_window_dark", bucket="raw")
    for vx in (-6.4, -4.6, -2.8, -1.0, +0.8):
        b.cylinder((vx, +7.75, 7.12), 0.08, 0.82, "kwg_wood", segs=8, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Open Rooftop Terrace on right wing (`X = +2.0 .. +7.4, Y = +1.0 .. +7.8, Z = 3.95 m`) w/ parapet & awning!
    b.box((+7.35, +4.4, 4.42), (0.36, 6.8, 0.92), "kwg_adobe", bucket="masonry")
    b.box((+4.75, +7.70, 4.42), (5.5, 0.36, 0.92), "kwg_adobe", bucket="masonry")
    # Draped ochre laundry/shade awning stretching from 2nd story wall across the open rooftop terrace!
    for py in (+2.6, +6.8):
        b.cylinder((+7.25, py, 5.45), 0.065, 2.5, "kwg_wood", segs=8, bucket="smooth")
    b.catenary_cloth(
        width=5.25, depth=4.4, sag_x=0.28, sag_y=0.16, slope_z=-0.26, ripple_amp=0.04, thick=0.022,
        nx=14, ny=10, center=(+4.70, +4.75, 6.42), mat="kwg_cloth_ochre", scallop_x=0.12,
    )

    # THREE STAGGERED CIRCULAR ADOBE DOMES crowning the wall-attached house!
    b.adobe_dome((-4.6, +4.35, 7.42), 2.38, height_ratio=0.80, drum_h=0.36, mat="kwg_adobe_pale", trim_mat="kwg_adobe_trim")
    b.adobe_dome((-0.2, +4.50, 7.42), 1.98, height_ratio=0.78, drum_h=0.34, mat="kwg_adobe", trim_mat="kwg_adobe_trim")
    b.adobe_dome((+4.8, +3.65, 4.02), 2.08, height_ratio=0.76, drum_h=0.32, mat="kwg_adobe", trim_mat="kwg_adobe_trim")

    # Rooftop Moisture Vaporator + Lived-in Porch Amphorae, Crates & Warm Iron Lanterns!
    b.moisture_vaporator_mini((-6.3, +6.4, 7.45), height=3.65)
    b.clay_amphora((-2.25, +7.45, 0.08), scale=1.12)
    b.clay_amphora((-1.68, +7.35, 0.08), scale=0.86)
    b.cargo_crate_stack((+2.65, +7.55, 0.08), yaw=-0.18)
    b.wall_lantern((-2.4, +9.22, 3.05), arm_dir=(0.0, +1.0))
    b.wall_lantern((+2.4, +9.22, 3.05), arm_dir=(0.0, +1.0))
    b.wall_lantern((+2.15, +5.45, 5.65), arm_dir=(+1.0, 0.0))

    # Wave 6A Tier-3 Mos Eisley Wall-Attached Domed Homestead Detailing (Arched porches stay 100% open!)
    pal = KWG_TIER3_PALETTE
    # Ground & upper shuttered desert windows with louvered blinds, iron hinges & latches
    for wx, wy, wz in ((-4.8, +6.92, 2.15), (+4.8, +6.92, 2.15), (-5.0, +7.76, 5.75), (-0.6, +7.76, 5.75)):
        t3.add_angled_louver_vent_grille(
            b, (wx, wy, wz), width=1.08, height=0.88, depth=0.12, blade_count=6, angle_deg=28.0,
            rot=(0.0, 0.0, math.pi), frame_mat="wood", blade_mat="wood", plenum_mat="dark",
            bolt_mat="gunmetal", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, (wx - 0.62, wy + 0.02, wz), length=0.36, leaf_w=0.07, leaf_t=0.016, knuckle_r=0.018, knuckles=4,
            rot=(0.0, 0.0, math.pi), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
        )
    # Carved desert entry door hinges, compression latch & bolted iron lintel plate
    t3.add_hinge_knuckle_pin(
        b, (-0.84, +6.94, 1.75), length=0.42, leaf_w=0.08, leaf_t=0.018, knuckle_r=0.020, knuckles=5,
        rot=(0.0, 0.0, math.pi), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (+0.36, +6.94, 1.25), width=0.14, height=0.20, depth=0.05, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", paddle_mat="hull", pin_mat="brass", palette=pal,
    )
    # Shaded porch timber bench deck + woven desert bolster cushion + flush porch drain grate
    t3.add_bullnose_slat_bench_deck(
        b, (-4.8, +7.45, 0.52), length=2.45, depth=0.64, thick=0.08, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
    )
    t3.add_tufted_bolster_cushion(
        b, (-4.8, +7.45, 0.60), width=2.25, depth=0.56, thick=0.08, bolster_h=0.025, tufts_x=4, tufts_y=1,
        cushion_mat="fabric", welt_mat="wood", button_mat="brass", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (0.0, +8.10, 0.08), length=2.8, width=0.58, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )
    # Rooftop awning tension struts & grommets + moisture-vaporator plumbing, cooling fins, valve & junction box
    for py_a in (+2.8, +4.7, +6.6):
        t3.add_awning_tension_strut_and_grommet(
            b, (+2.15, py_a, 6.75), (+7.20, py_a, 6.45), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    t3.add_cooling_fin_heatsink_block(
        b, (-6.3, +5.65, 8.15), width=0.62, depth=0.58, height=0.88, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-6.3, +6.4, 7.65), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-5.5, +6.6, 7.85), radius=0.16, spokes=4, stem_h=0.14,
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-6.3, +6.4, 7.65), (-6.8, +6.8, 6.2), (-6.9, +6.9, 4.8), (-6.6, +6.85, 3.65),
        radius=0.032, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+2.25, +6.85, 2.35), width=0.38, height=0.46, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    # Eroded parapet coping drip trim, exterior corrugated patch & caged porch lanterns
    t3.add_architectural_coping_drip_trim(
        b, (0.0, +9.12, 4.54), length=15.2, width=0.38, height=0.14, joints=5,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (0.0, -1.85, 3.25), width=2.45, height=1.55, depth=0.06, ribs=8,
        rot=(math.radians(5.2), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
        rivet_mat="brass", palette=pal,
    )
    for lx in (-2.4, +2.4):
        t3.add_fresnel_strobe_beacon(
            b, (lx, +9.45, 2.85), radius=0.13, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )


# MODULE 5: `kwg_wall_attached_bazaar_stalls_18m`
def build_kwg_wall_attached_bazaar_stalls_18m(b: KharisWallGateBuilder) -> None:
    """LIVING WALL MODULE (18.6 m): Terraced mudbrick market alcoves, vaulted stalls, draped
    crimson & ochre shade canopies, hanging lanterns & salvage lean-to workshop fused into the wall."""
    b.battered_wall_span(-9.30, +9.30, seed=5.1)
    b.wall_buttress_pier(-6.5, width=1.62, proj_bot=1.32, proj_top=0.52)
    b.wall_buttress_pier( 0.0, width=1.62, proj_bot=1.32, proj_top=0.52)
    b.wall_buttress_pier(+6.5, width=1.62, proj_bot=1.32, proj_top=0.52)

    # Terraced ground-floor bazaar arcade fused into `+Y` inner wall face (`X = -8.6..+4.2, Y = +1.0..+5.6 m`)
    b.box((-2.2, +3.4, -0.82), (13.2, 5.2, 1.78), "kwg_sandstone", bucket="stone")  # Market stall plinth
    b.box((-2.2, +2.05, 1.95), (12.8, 2.2, 3.90), "kwg_adobe", bucket="masonry")   # Recessed shop back wall
    for ax in (-6.2, -2.2, +1.8):
        b.masonry_arch_portal(
            ax, +5.05, span_w=2.95, spring_z=2.25, crown_z=3.45, top_z=4.15, depth_y=1.15, jamb_w=0.55,
            wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=12,
        )
        # Carved stone bazaar merchant counter + clay spice amphorae + hanging lantern inside each alcove
        b.chamfer_box((ax, +4.45, 0.56), (2.75, 0.92, 0.96), cut=0.05, mat="kwg_sandstone", bucket="stone")
        b.box((ax, +4.45, 1.06), (2.82, 1.02, 0.10), "kwg_wood", bucket="plate")
        b.clay_amphora((ax - 0.85, +4.45, 1.11), scale=0.68)
        b.clay_amphora((ax + 0.82, +4.40, 1.11), scale=0.56)
        b.wall_lantern((ax, +5.62, 3.35), arm_dir=(0.0, +1.0))

    # Solid vaulted arcade roof (`Z = 4.05 m`) + 2nd-story stepped merchant gallery (`X = -7.6..+3.0, Z = 4.1..7.3 m`)
    b.box((-2.2, +3.35, 4.05), (13.0, 4.65, 0.30), "kwg_adobe_trim", bucket="masonry")
    b.tapered_prism(
        [(-7.6, +1.0), (+3.0, +1.0), (+3.0, +5.1), (-7.6, +5.1)],
        [(-7.4, +1.0), (+2.8, +1.0), (+2.8, +4.8), (-7.4, +4.8)],
        4.10, 7.35, mat="kwg_adobe_pale", bucket="masonry",
    )
    # Louvered wooden balcony windows + twin circular bazaar domes on upper merchant gallery!
    for wx in (-5.2, -2.2, +0.8):
        b.box((wx, +4.95, 5.75), (1.35, 0.32, 1.25), "kwg_wood", bucket="plate")
        b.louver_slats((wx, +5.12, 5.75), width=1.12, height=1.05, depth=0.14, count=6, mat="kwg_wood")
    b.adobe_dome((-4.8, +3.05, 7.32), 2.05, height_ratio=0.78, drum_h=0.34, mat="kwg_adobe_pale", trim_mat="kwg_adobe_trim")
    b.adobe_dome((+0.2, +3.05, 7.32), 1.95, height_ratio=0.78, drum_h=0.34, mat="kwg_adobe", trim_mat="kwg_adobe_trim")

    # Right Wing: Salvaged Corrugated-Iron Lean-To Workshop built directly against the wall (`X = +4.2..+8.9`)!
    b.box((+6.55, +3.4, -0.82), (4.8, 5.0, 1.78), "kwg_sandstone", bucket="stone")
    b.corrugated_sheet(
        width=4.6, height=4.4, wave_amp=0.045, wave_pitch=0.20, thick=0.022, dent_amp=0.032,
        dent_seed=5.7, center=(+6.55, +3.55, 3.65), rot=(math.radians(74.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    for px in (+4.55, +8.55):
        b.cylinder((px, +5.55, 1.65), 0.09, 3.25, "kwg_dark_iron", segs=8, bucket="smooth")
    b.box((+8.65, +3.35, 1.75), (0.28, 4.6, 3.45), "kwg_rust_iron", bucket="plate")
    b.cargo_crate_stack((+6.35, +3.25, 0.08), yaw=0.15)
    b.wall_lantern((+6.55, +5.58, 2.95), arm_dir=(0.0, +1.0))

    # TWO LARGE SWEEPING CRIMSON & OCHRE CATENARY SHADE CANOPIES extending over the inner wall street (`Y = +5.2..+9.4 m`)!
    for cx_s, w_s, smat in ((-5.4, 6.4, "kwg_cloth_crimson"), (+1.1, 6.2, "kwg_cloth_ochre")):
        for sgn in (-1.0, 1.0):
            px = cx_s + sgn * (w_s * 0.47)
            b.tube((px, +9.15, 0.0), (px, +9.35, 3.65), 0.075, "kwg_wood", segs=8, bucket="smooth")
            b.tube((px, +5.45, 4.15), (px, +9.35, 3.65), 0.045, "kwg_wood", segs=6, bucket="smooth")
        b.catenary_cloth(
            width=w_s, depth=4.05, sag_x=0.30, sag_y=0.18, slope_z=-0.42, ripple_amp=0.042, thick=0.024,
            nx=16, ny=10, center=(cx_s, +7.35, 3.88), mat=smat, scallop_x=0.14,
        )
    # Street-edge cargo crates & spice jars tucked cleanly beneath awnings
    b.cargo_crate_stack((-6.8, +6.6, 0.04), yaw=0.25)
    b.clay_amphora((+2.8, +6.4, 0.04), scale=1.08)

    # Wave 6A Tier-3 Mos Eisley Bazaar Stalls & Salvage Lean-To Detailing
    pal = KWG_TIER3_PALETTE
    # Timber-slat merchant counters, recessed drawer pulls & caged alcove lanterns across all 3 bazaar stalls
    for ax in (-6.2, -2.2, +1.8):
        t3.add_bullnose_slat_bench_deck(
            b, (ax, +4.45, 1.12), length=2.72, depth=0.92, thick=0.07, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
        )
        for dx in (-0.72, +0.72):
            t3.add_recessed_drawer_pull_front(
                b, (ax + dx, +4.92, 0.62), width=0.68, height=0.36, thick=0.04, rot=(0.0, 0.0, math.pi),
                front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
            )
        t3.add_fresnel_strobe_beacon(
            b, (ax, +5.85, 3.18), radius=0.13, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    # Frayed crimson & ochre awning tension struts, grommets & awning-mast base anchor flanges
    for cx_s, w_s in ((-5.4, 6.4), (+1.1, 6.2)):
        for sgn in (-1.0, 0.0, 1.0):
            px = cx_s + sgn * (w_s * 0.45)
            t3.add_awning_tension_strut_and_grommet(
                b, (px, +5.35, 4.10), (px, +9.15, 3.62), strut_r=0.032, wire_r=0.012,
                mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
            )
            if sgn != 0.0:
                t3.add_machined_anchor_flange(
                    b, (px, +9.15, 0.08), outer_r=0.26, inner_r=0.08, height=0.14, bolt_count=6, gusset_count=3,
                    mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
                )
    # Upper merchant gallery shuttered louvered windows + parapet coping drip trim
    for wx in (-5.2, -2.2, +0.8):
        t3.add_angled_louver_vent_grille(
            b, (wx, +5.14, 5.75), width=1.18, height=1.08, depth=0.12, blade_count=6, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi), frame_mat="wood", blade_mat="wood", plenum_mat="dark",
            bolt_mat="gunmetal", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, (wx - 0.65, +5.16, 5.75), length=0.38, leaf_w=0.07, leaf_t=0.016, knuckle_r=0.018, knuckles=4,
            rot=(0.0, 0.0, math.pi), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
        )
    t3.add_architectural_coping_drip_trim(
        b, (-2.2, +5.25, 4.22), length=12.6, width=0.38, height=0.14, joints=5,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    # Right-wing salvage lean-to workshop: corrugated ribbed scrap panels, breaker panel, plumbing & drain grate
    t3.add_corrugated_ribbed_sheet_panel(
        b, (+8.52, +3.35, 1.78), width=3.85, height=2.65, depth=0.07, ribs=10,
        rot=(0.0, 0.0, math.pi * 0.5), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+4.85, +1.52, 1.95), width=0.52, height=0.64, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_warm", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (+7.45, +1.58, 2.35), pipe_r=0.11, bend_r=0.24, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+7.45, +1.72, 1.65), radius=0.18, spokes=4, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+4.85, +1.52, 2.30), (+5.65, +1.65, 2.95), (+6.65, +1.65, 2.85), (+7.45, +1.58, 2.45),
        radius=0.032, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (-2.2, +6.65, 0.06), length=4.2, width=0.68, depth=0.05, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )


# MODULE 6: `kwg_wall_attached_slum_shanties_16m`
def build_kwg_wall_attached_slum_shanties_16m(b: KharisWallGateBuilder) -> None:
    """LIVING WALL MODULE (16.6 m — Seedy Sector): Stacked corrugated-iron & rough mudbrick
    wall-lean-to shacks, scrap ladders, exposed water cistern pipes & rust-patched wall face."""
    # Weathered & iron-patched defense wall core across full 16.6 m
    b.battered_wall_span(-8.30, +8.30, mat="kwg_adobe_trim", trim_mat="kwg_adobe_trim", seed=6.4)
    b.wall_buttress_pier(-6.2, width=1.55, proj_bot=1.30, proj_top=0.50)
    b.wall_buttress_pier(+5.8, width=1.55, proj_bot=1.30, proj_top=0.50)
    # Heavy bolted starship hull rust patches on exterior face
    b.rusted_patch_plate((-1.2, -1.82, 3.45), (3.4, 1.95), tilt_x=math.radians(5.2))
    b.rusted_patch_plate((+2.6, -1.58, 5.65), (2.4, 1.35), tilt_x=math.radians(5.2))

    # Ground-floor left shanty (`X = -7.8..-1.0, Y = +1.0..+6.8 m`) — rough mudbrick + corrugated panels!
    b.box((-4.4, +3.9, -0.82), (6.9, 5.9, 1.76), "kwg_sandstone", bucket="stone")
    b.box((-4.4, +3.7, 1.65), (6.6, 5.2, 3.20), "kwg_adobe", bucket="masonry")
    b.corrugated_sheet(
        width=6.9, height=5.8, wave_amp=0.05, wave_pitch=0.20, thick=0.022, dent_amp=0.04,
        dent_seed=6.1, center=(-4.4, +4.0, 3.45), rot=(math.radians(80.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    # Salvaged octagonal starship hatch doorway on left shanty front (`Y = +6.35 m`)
    b.chamfer_box((-3.2, +6.35, 1.32), (1.75, 0.42, 2.48), cut=0.28, mat="kwg_dark_iron", bucket="plate", axis="Y")
    b.chamfer_box((-3.2, +6.48, 1.32), (1.28, 0.16, 2.08), cut=0.22, mat="kwg_rust_iron", bucket="plate", axis="Y")

    # Ground-floor right lean-to shanty (`X = +0.2..+7.8, Y = +1.0..+6.2 m`) — full corrugated scrap walls!
    b.box((+4.0, +3.6, -0.82), (7.6, 5.4, 1.76), "kwg_sandstone", bucket="stone")
    b.corrugated_sheet(
        width=7.2, height=3.1, wave_amp=0.05, wave_pitch=0.19, thick=0.022, dent_amp=0.042,
        dent_seed=6.5, center=(+4.0, +6.15, 1.62), mat="kwg_rust_iron", vertical_waves=True,
    )
    b.corrugated_sheet(
        width=5.1, height=3.1, wave_amp=0.05, wave_pitch=0.19, thick=0.022, dent_amp=0.038,
        dent_seed=6.9, center=(+7.55, +3.60, 1.62), rot=(0.0, 0.0, math.pi * 0.5),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    b.corrugated_sheet(
        width=7.8, height=5.8, wave_amp=0.055, wave_pitch=0.22, thick=0.022, dent_amp=0.045,
        dent_seed=7.2, center=(+4.0, +3.85, 3.25), rot=(math.radians(78.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    # Recessed dark shanty doorway on right shack
    b.box((+2.2, +6.22, 1.18), (1.35, 0.28, 2.22), "kwg_dark_iron", bucket="plate")
    b.box((+2.2, +6.30, 1.15), (1.02, 0.14, 2.00), "kwg_window_dark", bucket="raw")

    # CANTILEVERED UPPER SHANTY SHACK clinging to the wall at `Z = 3.6 .. 6.8 m` (`X = -6.8..+0.8`)!
    b.box((-3.0, +3.5, 3.68), (7.8, 4.9, 0.24), "kwg_dark_iron", bucket="mech")
    for sx in (-6.2, -3.0, +0.2):
        b.beam((sx, +1.35, 2.25), (sx, +5.75, 3.62), 0.16, 0.16, "kwg_dark_iron", bucket="mech")
    b.box((-3.2, +3.2, 5.18), (6.4, 4.1, 2.85), "kwg_adobe_trim", bucket="masonry")
    b.corrugated_sheet(
        width=6.6, height=2.95, wave_amp=0.048, wave_pitch=0.20, thick=0.020, dent_amp=0.036,
        dent_seed=7.6, center=(-3.2, +5.28, 5.20), mat="kwg_rust_iron", vertical_waves=True,
    )
    b.corrugated_sheet(
        width=7.1, height=4.9, wave_amp=0.05, wave_pitch=0.22, thick=0.020, dent_amp=0.04,
        dent_seed=7.9, center=(-3.2, +3.45, 6.72), rot=(math.radians(82.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    # Small patched dome & ragged cloth windbreak tarp on the upper shack!
    b.adobe_dome((-5.2, +2.9, 6.72), 1.45, height_ratio=0.74, drum_h=0.24, mat="kwg_adobe_trim", trim_mat="kwg_adobe_trim", iron_ribs=True)
    b.catenary_cloth(
        width=4.6, depth=2.8, sag_x=0.26, sag_y=0.14, slope_z=-0.35, ripple_amp=0.048, thick=0.022,
        nx=12, ny=8, center=(-3.2, +7.2, 3.15), mat="kwg_cloth_crimson", scallop_x=0.12,
    )

    # EXPOSED RUSTED HORIZONTAL WATER CISTERN TANK & TANGLED WALL PIPES (`X = +1.8..+7.4, Z = 3.8..5.6 m`)!
    b.cylinder((+4.4, +3.2, 4.55), 1.05, 4.4, "kwg_rust_iron", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (+2.6, +4.4, +6.2):
        b.ring((rx, +3.2, 4.55), 1.12, 1.03, 0.16, "kwg_dark_iron", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.beam((rx, +1.35, 3.15), (rx, +3.2, 3.65), 0.14, 0.14, "kwg_dark_iron", bucket="mech")
    # Tangled vertical & horizontal wall pipes with bolted flange joints
    for px, pr in ((+1.55, 0.14), (+1.95, 0.10), (+6.85, 0.13)):
        b.tube((px, +1.68, 0.0), (px, +1.68, 6.75), pr, "kwg_dark_iron", segs=10, bucket="smooth")
        b.tube((px, +1.68, 4.55), (px, +2.45, 4.55), pr, "kwg_dark_iron", segs=10, bucket="smooth")
        for fz in (1.6, 3.6, 5.6):
            b.ring((px, +1.68, fz), pr * 1.65, pr * 0.95, 0.09, "kwg_rust_iron", segs=10, bucket="fine")
    b.tube((-7.8, +1.55, 6.25), (+7.8, +1.55, 6.25), 0.12, "kwg_dark_iron", segs=10, bucket="smooth")

    # Crooked wooden scrap ladder climbing from alley up to upper shack (`X = +0.55, Y = +6.3..+5.7, Z = 0..3.9 m`)
    for sx in (-0.28, +0.28):
        b.tube((+0.55 + sx, +6.55, 0.0), (+0.55 + sx, +5.75, 4.15), 0.048, "kwg_wood", segs=8, bucket="smooth")
    for li in range(11):
        t = (li + 0.5) / 11.0
        b.tube((+0.25, +6.55 - 0.80 * t, 4.15 * t), (+0.85, +6.55 - 0.80 * t, 4.15 * t), 0.032, "kwg_wood", segs=6, bucket="smooth")

    # Street-side scrap drums, crates & flickering amber lanterns
    b.cargo_crate_stack((-6.4, +6.95, 0.05), yaw=-0.35)
    b.cargo_crate_stack((+5.4, +6.85, 0.05), yaw=+0.28)
    b.wall_lantern((-1.2, +6.45, 2.85), arm_dir=(0.0, +1.0))
    b.wall_lantern((+3.8, +6.25, 2.75), arm_dir=(0.0, +1.0))

    # Wave 6A Tier-3 Mos Eisley Slum Shanties Detailing (Patched scrap metal, cistern plumbing & grime hardware!)
    pal = KWG_TIER3_PALETTE
    # Patched corrugated scrap panels & hex bolt splice plates across ground & cantilevered shanties
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-5.4, +6.36, 1.75), width=2.45, height=2.15, depth=0.07, ribs=8,
        rot=(0.0, 0.0, math.pi), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-3.2, +5.36, 5.20), width=3.65, height=2.15, depth=0.07, ribs=10,
        rot=(0.0, 0.0, math.pi), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (-1.2, -1.86, 3.45), width=1.15, height=0.82, thick=0.04, cols=3, rows=2, bolt_r=0.018,
        rot=(math.pi * 0.5 + math.radians(5.2), 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal",
        recess_mat="dark", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-6.8, +5.42, 3.72), (+0.6, +5.42, 3.72), width=0.14, thick=0.03, pitch=0.36, rivet_r=0.016,
        up=(0.0, 1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )
    # Salvaged octagonal hatch door slide track, hinges, compression latch & busted AC louver cage
    t3.add_sliding_door_track_and_seal(
        b, (-3.2, +6.52, 2.62), length=2.15, track_w=0.14, track_h=0.12, is_overhead=True,
        rot=(0.0, 0.0, math.pi), track_mat="gunmetal", rail_mat="hull", seal_mat="dark",
        carriage_mat="brass", palette=pal,
    )
    t3.add_hinge_knuckle_pin(
        b, (-4.02, +6.54, 1.65), length=0.44, leaf_w=0.08, leaf_t=0.02, knuckle_r=0.022, knuckles=5,
        rot=(0.0, 0.0, math.pi), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (-2.42, +6.54, 1.25), width=0.14, height=0.22, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", paddle_mat="hull", pin_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (+5.4, +6.25, 2.05), width=1.45, height=0.88, depth=0.14, blade_count=6, angle_deg=30.0,
        rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    # Exposed rusted water cistern tank manifolds, handwheels, cooling fin condenser, braided hoses & breaker panel
    for rx in (+2.6, +6.2):
        t3.add_gusset_bracket_rib(
            b, (rx, +2.35, 3.25), length=0.72, height=0.68, thick=0.045, flange_w=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (+1.55, +1.82, 4.55), pipe_r=0.14, bend_r=0.28, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+1.95, +2.15, 2.45), radius=0.20, spokes=4, stem_h=0.16, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+4.4, +4.35, 4.55), width=1.35, depth=0.48, height=0.82, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+1.55, +1.85, 4.2), (+2.65, +2.55, 3.85), (+3.85, +3.45, 3.65), (+5.25, +4.45, 3.35),
        radius=0.038, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+0.85, +6.25, 2.35), width=0.40, height=0.50, depth=0.15, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    # Frayed crimson windbreak awning struts, stoop timber bench & caged slum lanterns
    for sx_a in (-5.2, -1.2):
        t3.add_awning_tension_strut_and_grommet(
            b, (sx_a, +6.15, 3.35), (sx_a, +8.35, 2.95), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    t3.add_bullnose_slat_bench_deck(
        b, (-1.1, +6.75, 0.48), length=1.85, depth=0.58, thick=0.07, slat_count=4,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-1.2, +6.68, 2.68), radius=0.13, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )


# MODULE 7: `kwg_wall_exterior_outbuilding_14m`
def build_kwg_wall_exterior_outbuilding_14m(b: KharisWallGateBuilder) -> None:
    """EXTERIOR LIVING-WALL MODULE (14.0 m): Caravan rest-shack, water trough & dusty lean-to
    built to press directly onto the OUTSIDE (`-Y`) face of the city wall near gates!"""
    # Back face at `Y = +0.6` embeds seamlessly into the exterior battered face of the curtain wall!
    # Main domed mudbrick caravan rest-shack (`X = -6.2..+0.8, Y = -4.8..+0.6, Z = -1.8..+3.75 m`)
    b.tapered_prism(
        [(-6.3, -4.95), (+0.9, -4.95), (+0.9, +0.65), (-6.3, +0.65)],
        [(-6.0, -4.55), (+0.7, -4.55), (+0.7, +0.65), (-6.0, +0.65)],
        WALL_BASE_Z, 3.75, mat="kwg_adobe", bucket="masonry",
    )
    b.box((-2.65, -2.0, 3.85), (7.1, 5.5, 0.34), "kwg_adobe_trim", bucket="masonry")
    b.adobe_dome((-2.75, -2.15, 3.92), 2.15, height_ratio=0.78, drum_h=0.32, mat="kwg_adobe", trim_mat="kwg_adobe_trim")

    # Recessed caravan doorway & shuttered window facing `-Y` (desert road!)
    b.box((-1.6, -4.72, 1.32), (1.68, 0.42, 2.55), "kwg_sandstone", bucket="stone")
    b.box((-1.6, -4.84, 1.26), (1.24, 0.16, 2.32), "kwg_wood", bucket="plate")
    b.box((-4.5, -4.70, 2.12), (1.28, 0.34, 1.05), "kwg_adobe_trim", bucket="stone")
    b.box((-4.5, -4.80, 2.12), (0.94, 0.14, 0.78), "kwg_window_dark", bucket="raw")

    # Attached Dusty Lean-To Shade Porch & Caravan Rest Bay (`X = +0.7..+6.6, Y = -5.4..+0.6 m`)
    b.box((+3.65, -2.4, -0.88), (6.2, 6.2, 1.84), "kwg_sandstone", bucket="stone")  # Dusty stone porch slab
    for px in (+1.15, +3.75, +6.35):
        b.tube((px, -5.05, 0.0), (px, -5.15, 3.25), 0.085, "kwg_wood", segs=8, bucket="smooth")
        b.tube((px, +0.35, 4.15), (px, -5.15, 3.25), 0.070, "kwg_wood", segs=8, bucket="smooth")
    b.corrugated_sheet(
        width=5.8, height=5.7, wave_amp=0.048, wave_pitch=0.22, thick=0.022, dent_amp=0.036,
        dent_seed=7.1, center=(+3.75, -2.45, 3.72), rot=(math.radians(-80.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    # Draped faded ochre shade canopy extending forward over the doorway (`X = -5.6..+0.4, Y = -4.6..-7.4`)
    for px in (-5.4, +0.2):
        b.tube((px, -7.2, 0.0), (px, -7.25, 3.05), 0.072, "kwg_wood", segs=8, bucket="smooth")
    b.catenary_cloth(
        width=5.8, depth=2.95, sag_x=0.24, sag_y=0.14, slope_z=+0.34, ripple_amp=0.04, thick=0.022,
        nx=14, ny=8, center=(-2.6, -5.95, 3.28), mat="kwg_cloth_ochre", scallop_x=0.12,
    )

    # Carved Sandstone Caravan Watering Trough, Moisture Vaporator, Supply Crates & Lantern!
    b.chamfer_box((+3.4, -4.15, 0.44), (2.75, 1.05, 0.78), cut=0.08, mat="kwg_sandstone", bucket="stone")
    b.box((+3.4, -4.15, 0.76), (2.35, 0.68, 0.16), "kwg_window_dark", bucket="raw")
    b.moisture_vaporator_mini((+5.75, -1.65, 0.04), height=4.15)
    b.cargo_crate_stack((+1.95, -1.55, 0.04), yaw=0.22)
    b.clay_amphora((-3.25, -5.35, 0.0), scale=1.08)
    b.clay_amphora((-3.85, -5.45, 0.0), scale=0.84)
    b.wall_lantern((-0.55, -4.92, 2.75), arm_dir=(0.0, -1.0))
    b.wall_lantern((+6.35, -5.18, 2.85), arm_dir=(0.0, -1.0))

    # Wind-drifted sand skirt tucking the outbuilding naturally into the Kharis desert floor
    b.sand_drift_skirt(-6.9, +6.9, y_wall=-4.95, y_out=-7.85, peak_z=0.72, seed=7.4)

    # Wave 6A Tier-3 Exterior Caravan Rest-Shack Detailing
    pal = KWG_TIER3_PALETTE
    # Caravan doorway forged iron hinges, compression latch, overhead track & shuttered window louvers
    t3.add_hinge_knuckle_pin(
        b, (-2.22, -4.90, 1.68), length=0.42, leaf_w=0.08, leaf_t=0.018, knuckle_r=0.020, knuckles=5,
        mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (-1.02, -4.90, 1.25), width=0.14, height=0.20, depth=0.05,
        housing_mat="gunmetal", paddle_mat="hull", pin_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-4.5, -4.82, 2.12), width=1.02, height=0.84, depth=0.12, blade_count=5, angle_deg=28.0,
        frame_mat="wood", blade_mat="wood", plenum_mat="dark", bolt_mat="gunmetal", palette=pal,
    )
    # Frayed ochre doorway awning tension struts & grommets + porch post anchor flanges & gussets
    for px_a in (-5.2, -2.6, +0.1):
        t3.add_awning_tension_strut_and_grommet(
            b, (px_a, -4.65, 3.55), (px_a, -7.15, 3.05), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    for px_p in (+1.15, +3.75, +6.35):
        t3.add_machined_anchor_flange(
            b, (px_p, -5.05, 0.08), outer_r=0.24, inner_r=0.08, height=0.14, bolt_count=6, gusset_count=3,
            mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (px_p, -4.85, 3.05), length=0.52, height=0.48, thick=0.04, flange_w=0.12,
            rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    # Lean-to corrugated scrap roof panels, parapet coping drip trim & caravan porch timber bench
    t3.add_corrugated_ribbed_sheet_panel(
        b, (+3.75, -2.45, 3.82), width=4.6, height=3.8, depth=0.07, ribs=11,
        rot=(math.pi * 0.5 - math.radians(10.0), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, (-2.65, -4.55, 3.98), length=6.6, width=0.38, height=0.14, joints=3,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_bullnose_slat_bench_deck(
        b, (+3.45, -1.95, 0.50), length=2.45, depth=0.66, thick=0.07, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
    )
    # Watering trough feed manifold, shutoff valve, vaporator heatsink, braided hose, drain grate & caged lanterns
    t3.add_flanged_pipe_elbow_manifold(
        b, (+5.45, -2.45, 1.35), pipe_r=0.11, bend_r=0.24, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+4.85, -3.75, 1.05), radius=0.18, spokes=4, stem_h=0.14,
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+5.75, -1.65, 2.35), width=0.58, depth=0.58, height=0.92, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+5.75, -1.65, 1.55), (+5.45, -2.45, 1.35), (+4.95, -3.25, 1.05), (+4.45, -4.05, 0.85),
        radius=0.032, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (+3.4, -3.05, 0.05), length=2.6, width=0.58, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-0.15, -4.75, 2.05), width=0.38, height=0.46, depth=0.14, glands_bottom=3, glands_side=2,
        box_mat="gunmetal", lid_mat="hull", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-0.55, -5.15, 2.55), radius=0.13, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )


# MODULE 8: `kwg_gate_grand_caravan_28m`
def build_kwg_gate_grand_caravan_28m(b: KharisWallGateBuilder) -> None:
    """HERO ENTRANCE #1 — GRAND CARAVAN GATE (28.4 m wide × 18.6 m tall):
    Monumental twin-towered arched adobe & heavy iron-bound desert portcullis gatehouse with
    11.4 m-wide clear walkable road, twin flanking domed watchtowers, customs alcoves & banners."""
    # 1. Flush worn sandstone carriageway road slab through the entire gatehouse (`Z = -0.18..+0.03`)
    b.box((0.0, 0.0, -0.09), (14.4, 13.6, 0.24), "kwg_sandstone", bucket="stone")

    # 2. Monumental Central Vaulted Archway (`11.4 m` clear wide × `7.4 m` tall crown!)
    b.masonry_arch_portal(
        0.0, 0.0, span_w=11.40, spring_z=3.80, crown_z=7.45, top_z=10.45,
        depth_y=7.60, jamb_w=1.80, wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=18,
    )
    # Recessed customs booth windows carved into the thick inner tunnel cheek walls (`X = ±5.72`)
    for side in (-1.0, 1.0):
        b.box((side * 5.72, +0.4, 1.75), (0.34, 2.45, 1.65), "kwg_sandstone", bucket="stone")
        b.box((side * 5.66, +0.4, 1.75), (0.18, 1.85, 1.18), "kwg_window_dark", bucket="raw")
        b.box((side * 5.62, +0.4, 0.92), (0.48, 2.15, 0.16), "kwg_wood", bucket="plate")
        b.wall_lantern((side * 5.55, -2.55, 3.25), arm_dir=(-side, 0.0))
        b.wall_lantern((side * 5.55, +2.55, 3.25), arm_dir=(-side, 0.0))

    # 3. Heavy Wrought-Iron Spiked Portcullis Grate raised in recessed vertical blast-shutter tracks!
    #    Clear underside at `Z = 6.35 m` -> 100% unobstructed desert caravan & vehicle passage!
    for side in (-1.0, 1.0):
        b.box((side * 5.64, -2.45, 4.10), (0.32, 0.42, 8.20), "kwg_dark_iron", bucket="mech")
    # Raised portcullis bottom beam + iron spikes + cross-lattice bars visible under the arch crown (`Z = 6.35..9.2 m`)
    b.box((0.0, -2.45, 6.50), (11.1, 0.24, 0.30), "kwg_dark_iron", bucket="mech")
    for pz in (7.15, 7.80, 8.45):
        b.box((0.0, -2.45, pz), (11.1, 0.18, 0.16), "kwg_dark_iron", bucket="mech")
    for px_i in range(-5, 6):
        px = px_i * 0.98
        b.cylinder((px, -2.45, 7.70), 0.065, 2.65, "kwg_dark_iron", segs=8, bucket="mech")
        # Iron tooth spike protruding cleanly at `Z = 6.20 m`
        b.cylinder((px, -2.45, 6.24), 0.075, 0.34, "kwg_rust_iron", segs=6, bucket="fine", r_top=0.012, rot=(math.pi, 0.0, 0.0))

    # 4. Stepped Crenellated Barbican Bridge Parapet above the central arch (`Z = 10.45 .. 11.85 m`)
    b.box((0.0, -3.72, 10.75), (14.4, 0.72, 0.86), "kwg_adobe_trim", bucket="masonry")
    b.box((0.0, +3.72, 10.75), (14.4, 0.72, 0.76), "kwg_adobe_trim", bucket="masonry")
    for mx in (-5.6, -3.4, -1.1, +1.1, +3.4, +5.6):
        for sy in (-3.72, +3.72):
            b.box((mx, sy, 11.42), (1.35, 0.64, 0.62), "kwg_adobe", bucket="masonry")
            b.box((mx, sy, 11.82), (0.82, 0.58, 0.34), "kwg_adobe_trim", bucket="masonry")

    # 5. TWIN MONUMENTAL FLANKING DOMED WATCHTOWERS (`X = ±10.2 m`, rising to `18.6 m`!)
    for side in (-1.0, 1.0):
        tx = side * 10.25
        # Massive battered trapezoidal fortress tower base (`Z = -1.8 .. +14.3 m`, ~7.8 × 10.6 m tapering to 6.3 × 8.6 m)
        b.tapered_prism(
            [(tx - 3.95, -5.50), (tx + 3.95, -5.50), (tx + 3.95, +5.10), (tx - 3.95, +5.10)],
            [(tx - 3.15, -4.35), (tx + 3.15, -4.35), (tx + 3.15, +4.25), (tx - 3.15, +4.25)],
            WALL_BASE_Z, 14.30, mat="kwg_adobe", bucket="masonry",
        )
        # Sandstone ashlar plinth collar + mid-tower terracotta stringcourses
        b.tapered_prism(
            [(tx - 4.15, -5.70), (tx + 4.15, -5.70), (tx + 4.15, +5.30), (tx - 4.15, +5.30)],
            [(tx - 3.98, -5.45), (tx + 3.98, -5.45), (tx + 3.98, +5.05), (tx - 3.98, +5.05)],
            WALL_BASE_Z, 1.35, mat="kwg_sandstone", bucket="stone",
        )
        b.box((tx, -0.1, 6.90), (7.35, 9.75, 0.38), "kwg_adobe_trim", bucket="masonry")
        b.box((tx, -0.05, 13.95), (6.75, 9.05, 0.42), "kwg_adobe_trim", bucket="masonry")

        # Stepped exterior corner buttresses flanking each tower face
        for bx_o in (-3.25, +3.25):
            b.wall_buttress_pier(tx + bx_o, width=1.45, proj_bot=1.15, proj_top=0.45, y_face_bot=-5.40, y_face_top=-4.30, z_top=12.6)

        # Deep recessed shadowed archer/sensor slits & projecting timber `toron` beams on tower exterior (`-Y`)
        for sz in (5.2, 9.6, 12.2):
            frac = (sz - WALL_BASE_Z) / (14.30 - WALL_BASE_Z)
            ty_face = -5.50 + (-4.35 - (-5.50)) * frac
            for sx_o in (-1.35, 0.0, +1.35):
                if sz < 7.0 and sx_o == 0.0:
                    continue
                b.box((tx + sx_o, ty_face - 0.05, sz), (0.52, 0.36, 1.65), "kwg_sandstone", bucket="stone")
                b.box((tx + sx_o, ty_face - 0.14, sz), (0.20, 0.20, 1.28), "kwg_window_dark", bucket="raw")
            for tp_x in (-2.4, -0.8, +0.8, +2.4):
                b.cylinder((tx + tp_x, ty_face - 0.32, sz - 1.35), 0.075, 0.85, "kwg_wood", segs=8, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

        # Crenellated tower crown parapet (`Z = 14.3 .. 15.45 m`)
        for sy in (-4.20, +4.10):
            b.box((tx, sy, 14.72), (6.5, 0.56, 0.84), "kwg_adobe", bucket="masonry")
            for mx in (-2.2, 0.0, +2.2):
                b.box((tx + mx, sy, 15.32), (1.15, 0.54, 0.52), "kwg_adobe_trim", bucket="masonry")
        for sx in (-3.05, +3.05):
            b.box((tx + sx, -0.05, 14.72), (0.56, 8.4, 0.84), "kwg_adobe", bucket="masonry")

        # Monumental Ribbed Circular Adobe Dome + Finial Spire (`Z = 14.3 .. 18.6 m`)!
        b.adobe_dome((tx, -0.05, 14.30), 2.95, height_ratio=0.88, drum_h=0.45, mat="kwg_adobe_pale", trim_mat="kwg_adobe_trim", finial=False, iron_ribs=True)
        b.cylinder((tx, -0.05, 17.90), 0.18, 1.45, "kwg_dark_iron", segs=10, bucket="smooth", r_top=0.04)
        b.sphere((tx, -0.05, 18.45), 0.16, "kwg_hazard_rust", u_segs=10, v_segs=8, bucket="smooth")

        # Hanging Sun-Faded Desert Gate Banners flanking the exterior archway!
        b.hanging_banner((tx - side * 2.15, -5.05, 10.6), width=1.75, height=5.4, mat="kwg_cloth_crimson" if side < 0 else "kwg_cloth_ochre")
        # Flanking sandstone road curb bollards & glowing gatehouse lanterns
        b.chamfer_box((side * 6.35, -6.15, 0.65), (0.92, 0.92, 1.35), cut=0.14, mat="kwg_sandstone", bucket="stone")
        b.wall_lantern((side * 6.45, -5.60, 4.25), arm_dir=(0.0, -1.0))
        b.wall_lantern((side * 6.45, +5.20, 4.25), arm_dir=(0.0, +1.0))

        # Curtain-wall tie-in wing stubs (`X = ±13.2..±14.25`) at `Z = 8.5 m`!
        wx0 = tx + side * 3.15
        wx1 = tx + side * 4.05
        b.battered_wall_span(min(wx0, wx1), max(wx0, wx1), add_sand_skirt=False, add_scuppers=False, add_torons=False)

    # Exterior sand-drift skirts hugging the flanking tower bases (keeping road `X=-6.2..+6.2` 100% clear!)
    b.sand_drift_skirt(-14.2, -6.6, y_wall=-5.45, y_out=-8.45, peak_z=1.35, seed=8.1)
    b.sand_drift_skirt(+6.6, +14.2, y_wall=-5.45, y_out=-8.45, peak_z=1.35, seed=8.7)

    # Wave 6A Tier-3 Grand Caravan Gatehouse Detailing (11.4m x 6.2m road & arch stay 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Heavy overhead portcullis winch rail & twin counterweight hydraulic/screw cylinders high above road (Z >= 6.6m)
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -2.45, 9.25), length=11.0, track_w=0.22, track_h=0.18, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    for side in (-1.0, 1.0):
        tx = side * 10.25
        t3.add_telescoping_hydraulic_piston(
            b, (side * 5.25, -2.45, 9.45), (side * 5.25, -2.45, 6.75), barrel_r=0.14, extend_frac=0.55, stages=2,
            barrel_mat="gunmetal", collar_mat="hull", rod_mat="brass", seal_mat="dark", palette=pal,
        )
        # Flush customs booth louvered shutters, counter timber slats & junction boxes inside tunnel cheeks (|X| >= 5.60)
        t3.add_angled_louver_vent_grille(
            b, (side * 5.66, +0.40, 1.75), width=1.82, height=1.12, depth=0.12, blade_count=6, angle_deg=26.0,
            rot=(0.0, 0.0, -side * math.pi * 0.5), frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark",
            bolt_mat="hull", palette=pal,
        )
        t3.add_bullnose_slat_bench_deck(
            b, (side * 5.60, +0.40, 0.96), length=2.10, depth=0.44, thick=0.06, slat_count=4,
            rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull",
            spacer_mat="dark", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (side * 5.62, -1.65, 2.35), width=0.38, height=0.48, depth=0.14, glands_bottom=3, glands_side=2,
            rot=(0.0, 0.0, -side * math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
            gland_mat="brass", led_mat="emi_warm", palette=pal,
        )
        # Flanking watchtower armor patches, hex bolt plates, parapet coping, louvered watch slits & caravan tie rings
        t3.add_corrugated_ribbed_sheet_panel(
            b, (tx, -5.05, 4.15), width=2.85, height=2.15, depth=0.07, ribs=9,
            rot=(math.radians(4.2), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
            rivet_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (tx, -4.82, 6.90), width=1.25, height=0.62, thick=0.04, cols=4, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_architectural_coping_drip_trim(
            b, (tx, -4.20, 15.14), length=6.2, width=0.52, height=0.14, joints=3,
            coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (side * 6.35, -6.15, 1.32), size=0.42, depth=0.06, ring_r=0.12,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (side * 6.45, -5.85, 4.05), radius=0.15, height=0.30, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    # Flush sandstone road-edge drainage grates & barbican bridge coping drip trim
    for gy_d in (-5.65, +5.65):
        t3.add_grated_trench_frame(
            b, (0.0, gy_d, 0.02), length=9.6, width=0.68, depth=0.05, bar_pitch=0.18,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
        )
    t3.add_architectural_coping_drip_trim(
        b, (0.0, -3.72, 11.18), length=13.8, width=0.62, height=0.14, joints=5,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )


# MODULE 9: `kwg_gate_freight_convoy_26m`
def build_kwg_gate_freight_convoy_26m(b: KharisWallGateBuilder) -> None:
    """HERO ENTRANCE #2 — FREIGHT CONVOY GATE (26.4 m wide × 15.6 m tall):
    Wide 12.2 m industrial salvaged-steel & mudbrick freight arch w/ overhead Warren-truss
    manual winch gantry, elevated corrugated inspection booth & dust-caked hazard bollards."""
    # Flush sandstone heavy convoy road slab (`14.6 × 12.8 m`, `Z = -0.18..+0.03`)
    b.box((0.0, 0.0, -0.09), (14.6, 12.8, 0.24), "kwg_sandstone", bucket="stone")

    # Massive battered mudbrick & sandstone flanking bastion piers (`X = -13.2..-6.1` & `+6.1..+13.2`)
    for side in (-1.0, 1.0):
        px0 = side * 6.10
        px1 = side * 13.25
        xa, xb = min(px0, px1), max(px0, px1)
        b.tapered_prism(
            [(xa, -4.65), (xb, -4.65), (xb, +4.25), (xa, +4.25)],
            [(xa, -3.55), (xb, -3.55), (xb, +3.55), (xa, +3.55)],
            WALL_BASE_Z, 8.80, mat="kwg_adobe", bucket="masonry",
        )
        # Heavy sandstone foundation & top parapet coping
        b.box((0.5 * (xa + xb), -0.2, 0.1), (xb - xa + 0.16, 9.1, 2.2), "kwg_sandstone", bucket="stone")
        b.box((0.5 * (xa + xb), 0.0, 8.95), (xb - xa + 0.16, 7.35, 0.42), "kwg_adobe_trim", bucket="masonry")
        # Bolted salvaged starship hull armor plates shielding inner portal faces & exterior piers
        b.rusted_patch_plate((side * 6.08, 0.0, 4.10), (7.0, 6.2), yaw=math.pi * 0.5)
        b.rusted_patch_plate((side * 9.5, -4.25, 3.85), (4.6, 2.8), tilt_x=math.radians(7.0))

        # Diagonal forged steel knee-braces supporting the wide 12.2 m freight lintel!
        for by in (-2.45, +2.45):
            b.beam((side * 6.15, by, 5.25), (side * 3.85, by, 7.85), 0.34, 0.34, "kwg_dark_iron", bucket="mech")

        # Heavy armored freight convoy bollards with dust-caked faded ochre hazard bands!
        for by in (-5.65, -3.95, +4.85):
            bx_bol = side * 6.65
            b.cylinder((bx_bol, by, 0.55), 0.42, 1.35, "kwg_dark_iron", segs=12, bucket="mech", r_top=0.36)
            b.ring((bx_bol, by, 0.88), 0.41, 0.36, 0.24, "kwg_hazard_rust", segs=12, bucket="plate")
            b.ring((bx_bol, by, 0.48), 0.43, 0.38, 0.22, "kwg_hazard_rust", segs=12, bucket="plate")

        b.wall_lantern((side * 6.35, -4.65, 5.15), arm_dir=(0.0, -1.0))
        b.wall_lantern((side * 6.35, +4.25, 5.15), arm_dir=(0.0, +1.0))

    # Heavy Chamfered Structural-Steel & Mudbrick Freight Portal Lintel Bridge (`Z = 7.70 .. 9.15 m`)
    b.box((0.0, 0.0, 8.42), (14.2, 6.2, 1.45), "kwg_dark_iron", bucket="plate")
    b.box((0.0, -3.12, 8.42), (13.6, 0.22, 0.42), "kwg_hazard_rust", bucket="plate")
    b.box((0.0, +3.12, 8.42), (13.6, 0.22, 0.42), "kwg_hazard_rust", bucket="plate")
    # Overhead warm floodlight cages underneath the portal lintel (`Z = 7.60 m`)
    for fx in (-3.6, 0.0, +3.6):
        b.box((fx, -1.8, 7.62), (0.85, 0.35, 0.16), "kwg_dark_iron", bucket="fine")
        b.box((fx, -1.8, 7.52), (0.68, 0.24, 0.08), "kwg_lantern_warm", bucket="raw")

    # OVERHEAD SALVAGED-STEEL WARREN-TRUSS MANUAL WINCH GANTRY (`Z = 9.0 .. 14.5 m`)!
    # Twin forged A-frame gantry towers anchored on the flanking piers (`X = ±8.2 m`)
    for side in (-1.0, 1.0):
        gx = side * 8.2
        b.beam((gx, -2.55, 8.95), (gx, 0.0, 14.1), 0.34, 0.34, "kwg_dark_iron", bucket="mech")
        b.beam((gx, +2.55, 8.95), (gx, 0.0, 14.1), 0.34, 0.34, "kwg_dark_iron", bucket="mech")
        b.beam((gx, -1.65, 11.2), (gx, +1.65, 11.2), 0.26, 0.26, "kwg_rust_iron", bucket="mech")
    # Triangulated Warren truss girder spanning across the entire 16.8 m gantry span (`Z = 12.6..13.9 m`)!
    b.warren_truss_span(
        (-8.6, 0.0, 13.25), (+8.6, 0.0, 13.25),
        height=1.35, width=1.10, bays=8, chord_r=0.11, diag_r=0.068,
        mat="kwg_rust_iron", gusset_mat="kwg_dark_iron",
    )
    # Rolling Manual Winch Hoist Trolley + Pulley Block + Heavy Cargo Hook (hanging cleanly above road clearance!)
    b.chamfer_box((+1.8, 0.0, 12.25), (1.95, 1.45, 0.85), cut=0.10, mat="kwg_dark_iron", bucket="mech")
    b.cylinder((+1.8, 0.0, 12.25), 0.36, 1.05, "kwg_rust_iron", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for cy_c in (-0.24, +0.24):
        b.tube((+1.8, cy_c, 11.85), (+1.8, cy_c, 9.75), 0.032, "kwg_dark_iron", segs=6, bucket="smooth")
    b.chamfer_box((+1.8, 0.0, 9.55), (0.62, 0.44, 0.58), cut=0.08, mat="kwg_hazard_rust", bucket="plate")
    b.ring((+1.8, 0.0, 9.02), 0.24, 0.13, 0.14, "kwg_dark_iron", segs=12, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

    # ELEVATED FREIGHT INSPECTION BOOTH perched on the left pier (`X = -9.6, Z = 8.9 .. 12.5 m`)!
    b.box((-9.8, -0.35, 10.65), (4.6, 4.4, 3.25), "kwg_adobe_trim", bucket="masonry")
    b.corrugated_sheet(
        width=4.8, height=3.1, wave_amp=0.045, wave_pitch=0.20, thick=0.022, dent_amp=0.03,
        dent_seed=9.2, center=(-9.8, -2.58, 10.65), mat="kwg_rust_iron", vertical_waves=True,
    )
    # Cantilevered observation window facing the gate approach (`-Y` & `+X`)
    b.box((-9.2, -2.66, 11.05), (2.45, 0.34, 1.15), "kwg_dark_iron", bucket="plate")
    b.box((-9.2, -2.74, 11.05), (2.05, 0.14, 0.82), "kwg_window_dark", bucket="raw")
    b.box((-7.45, -0.35, 11.05), (0.34, 2.25, 1.15), "kwg_dark_iron", bucket="plate")
    b.box((-7.38, -0.35, 11.05), (0.14, 1.88, 0.82), "kwg_window_dark", bucket="raw")
    # Sloped corrugated roof + comms mast rising to `Z = 15.6 m`
    b.corrugated_sheet(
        width=5.4, height=5.2, wave_amp=0.05, wave_pitch=0.22, thick=0.024, dent_amp=0.032,
        dent_seed=9.5, center=(-9.8, -0.35, 12.45), rot=(math.radians(84.0), 0.0, 0.0),
        mat="kwg_rust_iron", vertical_waves=True,
    )
    b.cylinder((-11.2, +0.9, 13.95), 0.08, 3.30, "kwg_dark_iron", segs=8, bucket="smooth", r_top=0.03)
    b.radar_dish_scrap((+10.2, -0.4, 9.15), yaw=math.radians(24.0), scale=1.08)

    # Exterior sand-drift skirts flanking both piers
    b.sand_drift_skirt(-13.2, -7.2, y_wall=-4.55, y_out=-7.65, peak_z=1.30, seed=9.1)
    b.sand_drift_skirt(+7.2, +13.2, y_wall=-4.55, y_out=-7.65, peak_z=1.30, seed=9.7)

    # Wave 6A Tier-3 Freight Convoy Gate & Manual Winch Gantry Detailing (12.2m x 7.5m convoy road stays 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Gantry tower base anchor flanges, gussets, hydraulic winch cylinders, heatsink & braided cable looms
    for side in (-1.0, 1.0):
        gx = side * 8.2
        t3.add_machined_anchor_flange(
            b, (gx, -2.55, 9.05), outer_r=0.48, inner_r=0.20, height=0.20, bolt_count=8, gusset_count=4,
            mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (side * 6.05, -2.45, 7.65), length=0.88, height=0.82, thick=0.06, flange_w=0.18,
            rot=(0.0, 0.0, 0.0 if side < 0 else math.pi), mat="gunmetal", flange_mat="hull",
            bolt_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (side * 9.5, -4.28, 3.85), width=1.45, height=0.92, thick=0.04, cols=4, rows=2, bolt_r=0.020,
            rot=(math.pi * 0.5 + math.radians(7.0), 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal",
            recess_mat="dark", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (side * 6.65, -5.65, 1.22), size=0.40, depth=0.05, ring_r=0.11,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (side * 6.35, -4.85, 4.95), radius=0.15, height=0.30, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    t3.add_telescoping_hydraulic_piston(
        b, (-7.8, 0.0, 12.6), (-3.5, 0.0, 12.4), barrel_r=0.14, extend_frac=0.52, stages=2,
        barrel_mat="gunmetal", collar_mat="hull", rod_mat="brass", seal_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+1.8, -0.82, 12.25), width=1.25, depth=0.42, height=0.72, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-7.4, -0.4, 11.4), (-5.2, -0.8, 12.6), (-1.8, -0.8, 12.8), (+1.4, -0.5, 12.4),
        radius=0.042, strands=3, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Elevated inspection booth corrugated armor, louvered shutters, breaker panel & radar anchor flange
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-9.8, -2.62, 10.65), width=3.65, height=2.45, depth=0.07, ribs=10,
        rot=(0.0, 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-9.2, -2.76, 11.05), width=1.95, height=0.78, depth=0.12, blade_count=5, angle_deg=26.0,
        frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (-6.25, +3.65, 2.15), width=0.58, height=0.72, depth=0.16, cols=3, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_warm", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+6.25, +3.65, 2.15), width=0.46, height=0.58, depth=0.16, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_machined_anchor_flange(
        b, (+10.2, -0.4, 9.18), outer_r=0.58, inner_r=0.22, height=0.20, bolt_count=8, gusset_count=4,
        mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
    )
    # Flush convoy road drainage grates + overhead portal rivet strip
    for gy_f in (-5.25, +5.25):
        t3.add_grated_trench_frame(
            b, (0.0, gy_f, 0.02), length=10.4, width=0.72, depth=0.05, bar_pitch=0.18,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-6.4, -3.14, 8.85), (+6.4, -3.14, 8.85), width=0.16, thick=0.032, pitch=0.45, rivet_r=0.018,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )


# MODULE 10: `kwg_gate_smuggler_postern_14m`
def build_kwg_gate_smuggler_postern_14m(b: KharisWallGateBuilder) -> None:
    """HERO ENTRANCE #3 — SMUGGLER'S POSTERN (14.6 m wide × 11.6 m tall):
    Narrow crooked shadowed breach-gate (4.4 m clear arch) tucked under an overhanging
    domed alley bridge-house w/ wide-open rusted iron-banded doors, strung lanterns & tarp."""
    # Flush dusty sandstone alley threshold (`Z = -0.15..+0.03`)
    b.box((0.0, 0.0, -0.08), (5.8, 10.6, 0.22), "kwg_sandstone", bucket="stone")

    # Narrow recessed vaulted desert breach-arch (`4.4 m` clear wide × `4.65 m` tall crown!)
    b.masonry_arch_portal(
        0.0, 0.0, span_w=4.40, spring_z=2.60, crown_z=4.65, top_z=8.50,
        depth_y=5.60, jamb_w=5.10, wall_mat="kwg_adobe_trim", voussoir_mat="kwg_sandstone", segs=14,
    )

    # Flanking exterior buttresses & iron armor patch plates
    b.wall_buttress_pier(-5.6, width=1.48, proj_bot=1.25, proj_top=0.48, y_face_bot=-2.80, y_face_top=-2.45)
    b.wall_buttress_pier(+5.6, width=1.48, proj_bot=1.25, proj_top=0.48, y_face_bot=-2.80, y_face_top=-2.45)
    b.rusted_patch_plate((-4.4, -2.84, 3.65), (2.2, 1.55))
    b.rusted_patch_plate((+4.5, -2.84, 5.15), (2.4, 1.45))

    # HEAVY RUSTED IRON-BANDED DOUBLE DOORS SWUNG WIDE OPEN (`±84°`) flat against inner tunnel cheeks!
    for side in (-1.0, 1.0):
        # Hinged at `(side * 2.15, +0.90)` swinging inward along `+Y` so tunnel stays 100% walkable!
        b.push_xform(Matrix.Translation(Vector((side * 2.12, +0.75, 0.0))) @ Euler((0.0, 0.0, side * math.radians(84.0)), "XYZ").to_matrix().to_4x4())
        dx = -side * 1.02
        b.box((dx, 0.0, 1.65), (1.98, 0.16, 3.25), "kwg_wood", bucket="plate")
        for bz in (0.45, 1.65, 2.82):
            b.box((dx, 0.0, bz), (2.04, 0.22, 0.20), "kwg_dark_iron", bucket="mech")
        b.cylinder((-side * 1.65, +0.12, 1.55), 0.09, 0.08, "kwg_rust_iron", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()

    # Overhanging Asymmetrical Domed Bridge-House crowning the Postern (`Z = 5.2 .. 11.6 m`)!
    b.tapered_prism(
        [(-5.4, -3.55), (+4.2, -3.55), (+4.2, +3.65), (-5.4, +3.65)],
        [(-5.1, -3.25), (+3.9, -3.25), (+3.9, +3.35), (-5.1, +3.35)],
        5.15, 8.65, mat="kwg_adobe", bucket="masonry",
    )
    # Corrugated-iron lookout bay projecting slightly over the crooked arch mouth (`-Y`)
    b.box((-0.6, -3.72, 6.65), (3.1, 1.05, 2.25), "kwg_rust_iron", bucket="plate")
    b.box((-0.6, -4.26, 6.68), (2.1, 0.16, 0.92), "kwg_window_dark", bucket="raw")
    for gx in (-1.35, -0.85, -0.35, +0.15):
        b.tube((gx, -4.30, 6.18), (gx, -4.30, 7.18), 0.032, "kwg_dark_iron", segs=6, bucket="smooth")
    b.adobe_dome((-1.8, +0.15, 8.62), 2.32, height_ratio=0.80, drum_h=0.35, mat="kwg_adobe_trim", trim_mat="kwg_adobe_trim", iron_ribs=True)
    b.moisture_vaporator_mini((+2.6, +1.2, 8.65), height=3.15)

    # Ragged sagging crimson tarp awning shadowing the exterior mouth (`Y = -2.8 .. -5.6, Z = 4.35..4.85`)
    for side in (-1.0, 1.0):
        b.tube((side * 2.85, -2.85, 4.95), (side * 3.05, -5.55, 4.15), 0.065, "kwg_wood", segs=8, bucket="smooth")
        b.tube((side * 3.05, -5.55, 0.0), (side * 3.05, -5.55, 4.20), 0.072, "kwg_wood", segs=8, bucket="smooth")
    b.catenary_cloth(
        width=6.2, depth=2.95, sag_x=0.28, sag_y=0.16, slope_z=+0.38, ripple_amp=0.048, thick=0.022,
        nx=14, ny=8, center=(0.0, -4.25, 4.55), mat="kwg_cloth_crimson", scallop_x=0.14,
    )

    # Strung Overhead Smuggler Pipes & Hanging Warm Amber Lanterns inside and flanking the breach!
    for py in (-2.95, 0.0, +2.95):
        b.tube((-2.35, py, 4.05), (+2.35, py, 4.05), 0.065, "kwg_dark_iron", segs=8, bucket="smooth")
    b.wall_lantern((-2.15, -3.05, 3.35), arm_dir=(+1.0, -0.3))
    b.wall_lantern((+2.15, +3.05, 3.35), arm_dir=(-1.0, +0.3))
    # Hanging central postern tunnel lantern at `Z = 3.72 m`
    b.tube((0.0, 0.0, 4.05), (0.0, 0.0, 3.65), 0.025, "kwg_dark_iron", segs=6, bucket="smooth")
    b.cylinder((0.0, 0.0, 3.45), 0.14, 0.30, "kwg_lantern_warm", segs=8, bucket="raw")

    # Stacked contraband crates tucked cleanly against flanking jambs + exterior sand drifts
    b.cargo_crate_stack((-3.85, +3.45, 0.04), yaw=0.22)
    b.cargo_crate_stack((+3.75, -3.55, 0.04), yaw=-0.30)
    b.sand_drift_skirt(-7.3, -2.7, y_wall=-2.75, y_out=-5.65, peak_z=1.18, seed=10.2)
    b.sand_drift_skirt(+2.7, +7.3, y_wall=-2.75, y_out=-5.65, peak_z=1.18, seed=10.8)

    # Wave 6A Tier-3 Smuggler's Postern Breach-Gate Detailing (4.4m x 4.5m breach tunnel stays 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Wide-open double iron-banded door hinges, compression latches & overhead breach blast-track
    for side in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(
            b, (side * 2.16, +0.75, 2.35), length=0.52, leaf_w=0.09, leaf_t=0.022, knuckle_r=0.024, knuckles=5,
            rot=(0.0, 0.0, -side * math.pi * 0.5), mat="gunmetal", pin_mat="hull", dark_mat="dark", palette=pal,
        )
        t3.add_compression_latch_handle(
            b, (side * 2.10, +2.35, 1.45), width=0.16, height=0.24, depth=0.06,
            rot=(0.0, 0.0, -side * math.pi * 0.5), housing_mat="gunmetal", paddle_mat="hull",
            pin_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (side * 4.45, -2.86, 4.35), width=1.15, height=0.78, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -2.75, 4.72), length=4.65, track_w=0.16, track_h=0.14, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    # Crooked overhanging lookout bay corrugated armor, louvered watch grille, cooling fins & junction box
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-0.6, -4.28, 6.65), width=2.85, height=1.95, depth=0.06, ribs=9,
        rot=(0.0, 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-0.6, -4.32, 6.68), width=1.95, height=0.84, depth=0.12, blade_count=5, angle_deg=28.0,
        frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+2.6, +1.2, 9.85), width=0.58, depth=0.58, height=0.85, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-2.85, -3.55, 6.35), width=0.40, height=0.50, depth=0.15, glands_bottom=3, glands_side=2,
        box_mat="gunmetal", lid_mat="hull", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    # Frayed crimson mouth awning tension struts & grommets + overhead smuggler pipe elbows, valve & cable loom
    for sx_a in (-2.75, 0.0, +2.75):
        t3.add_awning_tension_strut_and_grommet(
            b, (sx_a, -2.85, 4.92), (sx_a, -5.45, 4.18), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-2.18, +2.85, 4.05), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+2.18, +2.85, 3.65), radius=0.16, spokes=4, stem_h=0.14, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-2.18, -2.85, 4.05), (-2.18, -0.95, 3.85), (-2.18, +0.95, 3.85), (-2.18, +2.85, 4.05),
        radius=0.032, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Flush alley threshold drain grate, parapet coping & caged tunnel/mouth lanterns
    t3.add_grated_trench_frame(
        b, (0.0, -3.65, 0.02), length=3.8, width=0.58, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, (-0.6, -3.25, 8.68), length=8.8, width=0.38, height=0.14, joints=4,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, 0.0, 3.68), radius=0.14, height=0.28, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )


# MODULE 11: `kwg_gate_north_ridge_watchgate_20m`
def build_kwg_gate_north_ridge_watchgate_20m(b: KharisWallGateBuilder) -> None:
    """HERO ENTRANCE #4 — NORTH RIDGE WATCHGATE (20.6 m wide × 16.4 m tall):
    Elevated sandstone ridge archway (7.4 m clear) flanked by a towering 16.4 m adobe
    signal/windcatcher watchtower, left guard bastion & stepped sandstone approach apron."""
    # Gentle stepped sandstone approach ramp & gateway slab (`Y = -7.6..+5.6 m`)
    b.box((0.0, -0.8, -0.10), (9.4, 13.0, 0.24), "kwg_sandstone", bucket="stone")
    # Flanking low sandstone curb retaining walls guiding ridge approach (`X = ±4.65 m, Y = -7.6..-3.0`)
    for side in (-1.0, 1.0):
        b.tapered_prism(
            [(side * 4.25, -7.6), (side * 5.25, -7.6), (side * 5.25, -2.8), (side * 4.25, -2.8)],
            [(side * 4.35, -7.2), (side * 5.15, -7.2), (side * 5.15, -2.8), (side * 4.35, -2.8)],
            WALL_BASE_Z, 1.35, mat="kwg_sandstone", bucket="stone",
        )

    # Central vaulted sandstone archway (`7.4 m` clear wide × `6.05 m` tall crown!)
    b.masonry_arch_portal(
        0.0, 0.0, span_w=7.40, spring_z=3.15, crown_z=6.05, top_z=8.95,
        depth_y=5.80, jamb_w=1.85, wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=16,
    )
    # Crenellated parapet bridge above arch (`Z = 8.95 .. 9.95 m`)
    for sy in (-2.65, +2.65):
        b.box((0.0, sy, 9.25), (8.6, 0.54, 0.68), "kwg_adobe_trim", bucket="masonry")
        for mx in (-3.2, -1.1, +1.1, +3.2):
            b.box((mx, sy, 9.75), (1.05, 0.50, 0.44), "kwg_adobe", bucket="masonry")

    # RIGHT TOWER: Towering `16.4 m` Battered Adobe Signal / Windcatcher Watchtower (`X = +7.0 m`)!
    tx = +7.05
    b.tapered_prism(
        [(tx - 3.30, -3.70), (tx + 3.30, -3.70), (tx + 3.30, +3.60), (tx - 3.30, +3.60)],
        [(tx - 2.35, -2.65), (tx + 2.35, -2.65), (tx + 2.35, +2.65), (tx - 2.35, +2.65)],
        WALL_BASE_Z, 12.40, mat="kwg_adobe", bucket="masonry",
    )
    b.box((tx, -0.05, 0.20), (6.95, 7.65, 2.30), "kwg_sandstone", bucket="stone")
    b.box((tx, 0.0, 6.95), (5.85, 6.45, 0.36), "kwg_adobe_trim", bucket="masonry")
    b.box((tx, 0.0, 12.15), (5.05, 5.55, 0.38), "kwg_adobe_trim", bucket="masonry")

    # Projecting `toron` poles & shadowed watch slits on tower
    for tz in (4.6, 8.4, 10.9):
        frac = (tz - WALL_BASE_Z) / (12.40 - WALL_BASE_Z)
        ty_f = -3.70 + (-2.65 - (-3.70)) * frac
        b.box((tx, ty_f - 0.08, tz), (0.48, 0.30, 1.48), "kwg_sandstone", bucket="stone")
        b.box((tx, ty_f - 0.16, tz), (0.18, 0.18, 1.15), "kwg_window_dark", bucket="raw")
        for tp in (-1.6, 0.0, +1.6):
            b.cylinder((tx + tp, ty_f - 0.28, tz - 1.15), 0.072, 0.80, "kwg_wood", segs=8, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Louvered Desert Windcatcher Chimney Crown (`Z = 12.4 .. 15.2 m`) + Signal Brazier & Aerial to `16.4 m`!
    b.box((tx, 0.0, 13.75), (3.85, 3.85, 2.85), "kwg_adobe_pale", bucket="masonry")
    for rot_z in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        b.push_xform(Matrix.Translation(Vector((tx, 0.0, 13.75))) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4())
        b.louver_slats((0.0, -1.96, 0.0), width=2.45, height=1.85, depth=0.18, count=7, mat="kwg_wood")
        b.pop_xform()
    b.box((tx, 0.0, 15.22), (4.20, 4.20, 0.32), "kwg_adobe_trim", bucket="masonry")
    # Signal brazier glowing amber + tall iron mast rising to `Z = 16.45 m`
    b.cylinder((tx - 0.9, -0.9, 15.65), 0.48, 0.52, "kwg_dark_iron", segs=10, bucket="mech", r_top=0.62)
    b.sphere((tx - 0.9, -0.9, 15.96), 0.32, "kwg_lantern_warm", u_segs=10, v_segs=8, bucket="raw")
    b.cylinder((tx + 0.95, +0.75, 15.90), 0.07, 1.45, "kwg_dark_iron", segs=8, bucket="smooth", r_top=0.03)

    # LEFT GUARD BASTION (`X = -7.05 m`, `Z = -1.8..+11.4 m`) w/ circular mudbrick dome!
    lx = -7.05
    b.tapered_prism(
        [(lx - 3.30, -3.70), (lx + 3.30, -3.70), (lx + 3.30, +3.60), (lx - 3.30, +3.60)],
        [(lx - 2.65, -2.95), (lx + 2.65, -2.95), (lx + 2.65, +2.95), (lx - 2.65, +2.95)],
        WALL_BASE_Z, 8.95, mat="kwg_adobe", bucket="masonry",
    )
    b.box((lx, -0.05, 0.20), (6.95, 7.65, 2.30), "kwg_sandstone", bucket="stone")
    b.adobe_dome((lx, 0.0, 8.92), 2.35, height_ratio=0.82, drum_h=0.35, mat="kwg_adobe", trim_mat="kwg_adobe_trim")

    # Lanterns & exterior sand drifts
    b.wall_lantern((-4.1, -3.15, 3.85), arm_dir=(0.0, -1.0))
    b.wall_lantern((+4.1, -3.15, 3.85), arm_dir=(0.0, -1.0))
    b.wall_lantern((-4.1, +3.15, 3.85), arm_dir=(0.0, +1.0))
    b.wall_lantern((+4.1, +3.15, 3.85), arm_dir=(0.0, +1.0))
    b.sand_drift_skirt(-10.3, -4.8, y_wall=-3.65, y_out=-6.65, peak_z=1.32, seed=11.1)
    b.sand_drift_skirt(+4.8, +10.3, y_wall=-3.65, y_out=-6.65, peak_z=1.32, seed=11.7)

    # Wave 6A Tier-3 North Ridge Watchgate & Windcatcher Tower Detailing (7.4m x 6.0m arch stays 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Windcatcher crown louvered vent grilles on all 4 sides + parapet coping + brazier anchor & caged beacon
    for rot_z in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        b.push_xform(Matrix.Translation(Vector((tx, 0.0, 13.75))) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4())
        t3.add_angled_louver_vent_grille(
            b, (0.0, -1.96, 0.0), width=2.35, height=1.75, depth=0.14, blade_count=7, angle_deg=26.0,
            frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark", bolt_mat="hull", palette=pal,
        )
        b.pop_xform()
    t3.add_architectural_coping_drip_trim(
        b, (tx, -2.05, 15.38), length=4.10, width=0.38, height=0.14, joints=2,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_machined_anchor_flange(
        b, (tx + 0.95, +0.75, 15.36), outer_r=0.36, inner_r=0.10, height=0.16, bolt_count=6, gusset_count=3,
        mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (tx - 0.9, -0.9, 15.92), radius=0.22, height=0.42, guard_posts=4,
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    # Tower & bastion corrugated patches, bolted tie plates, gussets, moisture plumbing & comms breaker
    t3.add_corrugated_ribbed_sheet_panel(
        b, (tx, -3.45, 3.25), width=2.65, height=1.95, depth=0.07, ribs=9,
        rot=(math.radians(4.5), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
        rivet_mat="brass", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (lx, -3.42, 4.15), width=2.65, height=1.85, depth=0.07, ribs=9,
        rot=(math.radians(4.5), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
        rivet_mat="brass", palette=pal,
    )
    for px_t in (lx, tx):
        t3.add_recessed_hex_bolt_plate(
            b, (px_t, -3.12, 6.95), width=1.15, height=0.62, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (px_t, +3.15, 6.65), length=0.72, height=0.68, thick=0.05, flange_w=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (lx + 1.8, +3.45, 2.55), pipe_r=0.12, bend_r=0.25, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (lx + 1.8, +3.60, 1.75), radius=0.18, spokes=4, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (tx - 1.8, +3.45, 2.05), width=0.52, height=0.64, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_warm", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (tx - 1.8, +3.45, 2.45), (tx - 1.8, +3.25, 4.85), (tx - 1.4, +3.05, 7.25), (tx - 0.8, +2.85, 9.65),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Approach curb tie-down hitch rings & flush ridge roadway drain grate
    for side in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(
            b, (side * 4.75, -5.25, 1.35), size=0.38, depth=0.05, ring_r=0.11,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
    t3.add_grated_trench_frame(
        b, (0.0, -4.25, 0.02), length=6.4, width=0.64, depth=0.05, bar_pitch=0.18,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )


# MODULE 12: `kwg_gate_bazaar_arch_22m`
def build_kwg_gate_bazaar_arch_22m(b: KharisWallGateBuilder) -> None:
    """HERO ENTRANCE #5 — SOUTH OASIS / BAZAAR GATE (22.6 m wide × 13.4 m tall):
    Ornate triple-arched weathered adobe market entrance shaded by sweeping crimson/ochre
    fabric sails, triple staggered domes & built-in flanking merchant stalls."""
    # Flush sandstone market entrance paving spanning all 3 arches (`Z = -0.15..+0.03`)
    b.box((0.0, 0.0, -0.08), (19.6, 12.2, 0.22), "kwg_sandstone", bucket="stone")

    # 1. Central Grand Market Archway (`7.6 m` wide × `6.4 m` tall)
    b.masonry_arch_portal(
        0.0, 0.0, span_w=7.60, spring_z=3.20, crown_z=6.45, top_z=9.25,
        depth_y=5.40, jamb_w=1.45, wall_mat="kwg_adobe_pale", voussoir_mat="kwg_sandstone", segs=16,
    )
    # 2. Twin Flanking Walkable Pedestrian Market Arches (`X = ±6.70 m`, `2.6 m` wide × `4.4 m` tall!)
    for side in (-1.0, 1.0):
        b.masonry_arch_portal(
            side * 6.70, 0.0, span_w=2.60, spring_z=2.85, crown_z=4.35, top_z=8.50,
            depth_y=5.20, jamb_w=1.55, wall_mat="kwg_adobe", voussoir_mat="kwg_sandstone", segs=12,
        )
        # Flanking buttressed outer wing shoulders (`X = ±9.5..±11.35`)
        wx = side * 10.15
        b.tapered_prism(
            [(wx - 1.20, -2.75), (wx + 1.20, -2.75), (wx + 1.20, +2.65), (wx - 1.20, +2.65)],
            [(wx - 1.15, -2.25), (wx + 1.15, -2.25), (wx + 1.15, +2.25), (wx - 1.15, +2.25)],
            WALL_BASE_Z, 8.50, mat="kwg_adobe", bucket="masonry",
        )
        # Built-in Merchant Stall Counter & Spice Amphorae tucked against outer wings on BOTH faces!
        for fy in (-3.25, +3.25):
            b.chamfer_box((side * 9.85, fy, 0.54), (2.35, 0.96, 0.94), cut=0.05, mat="kwg_sandstone", bucket="stone")
            b.box((side * 9.85, fy, 1.04), (2.42, 1.04, 0.10), "kwg_wood", bucket="plate")
            b.clay_amphora((side * 9.25, fy, 1.09), scale=0.66)
            b.clay_amphora((side * 10.45, fy, 1.09), scale=0.58)

    # Stepped ornamental cornice & scalloped desert merlons crowning the triple-arch facade
    b.box((0.0, 0.0, 9.35), (11.2, 5.85, 0.36), "kwg_adobe_trim", bucket="masonry")
    for mx in (-4.4, -2.2, 0.0, +2.2, +4.4):
        for sy in (-2.68, +2.68):
            b.box((mx, sy, 9.82), (1.15, 0.48, 0.62), "kwg_adobe_pale", bucket="masonry")

    # TRIPLE STAGGERED CIRCULAR ADOBE DOMES (`Z = 9.4 .. 13.4 m`)!
    b.adobe_dome((0.0, 0.0, 9.42), 2.65, height_ratio=0.84, drum_h=0.40, mat="kwg_adobe_pale", trim_mat="kwg_adobe_trim")
    b.adobe_dome((-6.70, 0.0, 8.50), 1.85, height_ratio=0.80, drum_h=0.34, mat="kwg_adobe", trim_mat="kwg_adobe_trim")
    b.adobe_dome((+6.70, 0.0, 8.50), 1.85, height_ratio=0.80, drum_h=0.34, mat="kwg_adobe", trim_mat="kwg_adobe_trim")

    # LAYERED SWEEPING FABRIC SHADE SAILS radiating over BOTH exterior (`-Y`) & interior (`+Y`) market approaches!
    for f_sgn, sail_mat_c, sail_mat_s in (
        (-1.0, "kwg_cloth_crimson", "kwg_cloth_ochre"),
        (+1.0, "kwg_cloth_ochre",   "kwg_cloth_crimson"),
    ):
        # Tall tilted wooden awning masts flanking the central & side arches (100% clear of road width!)
        for mx in (-4.45, +4.45, -9.2, +9.2):
            b.tube((mx, f_sgn * 5.85, 0.0), (mx, f_sgn * 6.05, 4.95), 0.082, "kwg_wood", segs=8, bucket="smooth")
        # High central shade sail over main bazaar entrance (`Z = 5.45..6.15 m`, huge headroom!)
        b.catenary_cloth(
            width=8.9, depth=3.65, sag_x=0.34, sag_y=0.18, slope_z=f_sgn * (-0.36), ripple_amp=0.045, thick=0.024,
            nx=16, ny=10, center=(0.0, f_sgn * 4.35, 5.55), mat=sail_mat_c, scallop_x=0.16,
        )
        # Flanking side-arch shade sails (`Z = 4.45..4.95 m`)
        for sx in (-6.85, +6.85):
            b.catenary_cloth(
                width=4.6, depth=3.45, sag_x=0.24, sag_y=0.14, slope_z=f_sgn * (-0.30), ripple_amp=0.038, thick=0.022,
                nx=12, ny=8, center=(sx, f_sgn * 4.25, 4.65), mat=sail_mat_s, scallop_x=0.12,
            )

    # Warm Brass Bazaar Lanterns hanging under every arch & pier!
    for lx in (-4.55, +4.55):
        b.wall_lantern((lx, -2.75, 4.05), arm_dir=(0.0, -1.0))
        b.wall_lantern((lx, +2.75, 4.05), arm_dir=(0.0, +1.0))
    for ax, az in ((0.0, 5.45), (-6.70, 3.75), (+6.70, 3.75)):
        b.tube((ax, 0.0, az + 0.65), (ax, 0.0, az), 0.028, "kwg_dark_iron", segs=6, bucket="smooth")
        b.cylinder((ax, 0.0, az - 0.22), 0.16, 0.34, "kwg_lantern_warm", segs=8, bucket="raw")

    # Wave 6A Tier-3 South Oasis / Bazaar Triple-Arch Gate Detailing (All 3 arches stay 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Frayed awning tension struts, brass grommets & bolted mast anchor flanges on BOTH approaches (-Y & +Y)
    for f_sgn in (-1.0, +1.0):
        for mx in (-4.45, +4.45, -9.2, +9.2):
            t3.add_machined_anchor_flange(
                b, (mx, f_sgn * 5.85, 0.04), outer_r=0.26, inner_r=0.09, height=0.14, bolt_count=6, gusset_count=3,
                mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
            )
            t3.add_awning_tension_strut_and_grommet(
                b, (mx, f_sgn * 2.65, 5.25 if abs(mx) < 6.0 else 4.85),
                (mx, f_sgn * 5.85, 4.92), strut_r=0.030, wire_r=0.012,
                mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
            )
        # Flush market entrance drainage grates across central carriageway approaches
        t3.add_grated_trench_frame(
            b, (0.0, f_sgn * 4.95, 0.02), length=6.8, width=0.64, depth=0.05, bar_pitch=0.18,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
        )
    # Flanking merchant stall counters: bullnose timber slats, recessed drawer pulls & lantern cages
    for side in (-1.0, 1.0):
        for fy in (-3.25, +3.25):
            t3.add_bullnose_slat_bench_deck(
                b, (side * 9.85, fy, 1.09), length=2.32, depth=0.94, thick=0.06, slat_count=5,
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
            )
            t3.add_recessed_drawer_pull_front(
                b, (side * 9.85, fy + (0.48 if fy > 0 else -0.48), 0.58), width=0.92, height=0.36, thick=0.04,
                rot=(0.0, 0.0, math.pi if fy > 0 else 0.0), front_mat="wood", recess_mat="dark",
                pull_mat="brass", trim_mat="gunmetal", palette=pal,
            )
        # Wing shoulder bolted tie-plates, gussets & bazaar hitch rings
        t3.add_recessed_hex_bolt_plate(
            b, (side * 10.15, -2.55, 5.45), width=1.15, height=0.72, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (side * 4.55, -2.75, 1.15), size=0.36, depth=0.05, ring_r=0.10, rot=(math.pi * 0.5, 0.0, 0.0),
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (side * 4.55, -2.98, 3.85), radius=0.14, height=0.28, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    # Cornice parapet coping drip trim + hanging central bazaar lantern cage & overhead cable box
    for sy_c in (-2.68, +2.68):
        t3.add_architectural_coping_drip_trim(
            b, (0.0, sy_c, 9.54), length=10.8, width=0.46, height=0.14, joints=4,
            coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
        )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, 0.0, 5.42), radius=0.18, height=0.34, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-4.55, +2.75, 2.35), width=0.38, height=0.46, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )


# MODULE 13: `kwg_wall_interior_stair_ramp_12m`
def build_kwg_wall_interior_stair_ramp_12m(b: KharisWallGateBuilder) -> None:
    """Walkable carved stone & mudbrick interior stair ramp (12.2 m long, climbing cleanly
    along +X from ground Z=0.0 up to Z=6.90 m parapet wall-walk deck, hugging the +Y wall face!)."""
    y_back = +1.20   # presses right against curtain wall's `+1.35` interior face!
    y_front = +3.75  # stair width = 2.55 m
    y_mid = 0.5 * (y_back + y_front)
    stair_w = y_front - y_back

    # Top parapet landing deck (`X = +4.4 .. +6.1, Z = -1.8 .. +6.90 m`)
    b.box((+5.25, y_mid, 0.5 * (WALL_BASE_Z + WALL_WALK_Z)), (1.75, stair_w, WALL_WALK_Z - WALL_BASE_Z), "kwg_adobe", bucket="masonry")
    b.box((+5.25, y_mid, WALL_WALK_Z + 0.04), (1.85, stair_w + 0.12, 0.14), "kwg_sandstone", bucket="stone")

    # 30 Crisp Walkable Carved Sandstone Steps climbing from `X = -5.8, Z = 0.0` to `X = +4.4, Z = 6.90`!
    n_steps = 30
    x_start, x_end = -5.80, +4.40
    dx = (x_end - x_start) / n_steps
    dz = WALL_WALK_Z / n_steps
    for i in range(n_steps):
        sx = x_start + (i + 0.5) * dx
        sz = (i + 1) * dz
        # Solid masonry spine beneath upper/lower run (leaving open vaulted under-stair alcoves in middle!)
        if i < 6 or i % 8 in (0, 1):
            b.box((sx, y_mid, 0.5 * (WALL_BASE_Z + sz - 0.12)), (dx + 0.08, stair_w - 0.12, max(0.3, sz - 0.12 - WALL_BASE_Z)), "kwg_adobe", bucket="masonry")
        else:
            # Stepped vault spandrel soffit leaving shadowed storage archways underneath!
            soffit_z = max(0.0, sz - 2.35)
            b.box((sx, y_mid, 0.5 * (soffit_z + sz - 0.10)), (dx + 0.08, stair_w - 0.12, max(0.45, sz - 0.10 - soffit_z)), "kwg_adobe", bucket="masonry")
        # Sandstone step tread
        b.box((sx, y_mid, sz - 0.06), (dx + 0.06, stair_w + 0.06, 0.14), "kwg_sandstone", bucket="stone")
        # Outer stepped mudbrick parapet handrail wall (`Y = y_front - 0.16`)
        b.box((sx, y_front - 0.16, sz + 0.44), (dx + 0.05, 0.32, 0.88), "kwg_adobe_trim", bucket="masonry")

    # Continuous slanted weathered timber handrail topping the outer parapet wall
    b.beam((x_start - 0.1, y_front - 0.16, 1.05), (x_end + 0.1, y_front - 0.16, WALL_WALK_Z + 1.02), 0.14, 0.14, "kwg_wood", bucket="plate")
    # Landing parapet rail + return at top (`X = +4.4 .. +6.1`)
    b.box((+5.25, y_front - 0.16, WALL_WALK_Z + 0.48), (1.85, 0.34, 0.92), "kwg_adobe_trim", bucket="masonry")
    b.box((+6.02, y_mid, WALL_WALK_Z + 0.48), (0.34, stair_w, 0.92), "kwg_adobe_trim", bucket="masonry")

    # Under-stair masonry support piers & lived-in storage crates / clay jars tucked underneath!
    for px in (-1.2, +2.6):
        b.box((px, y_mid, 1.4), (0.85, stair_w - 0.06, 6.4 if px > 0 else 4.2), "kwg_sandstone", bucket="stone")
    b.cargo_crate_stack((+0.7, y_mid, 0.0), yaw=0.14)
    b.clay_amphora((+3.75, y_mid + 0.15, 0.0), scale=1.10)
    b.clay_amphora((+3.95, y_mid - 0.55, 0.0), scale=0.88)

    # Warm wrought-iron stair lanterns at bottom & top landing!
    b.wall_lantern((x_start + 0.3, y_front + 0.05, 1.65), arm_dir=(0.0, +1.0))
    b.wall_lantern((+5.25, y_front + 0.05, WALL_WALK_Z + 1.15), arm_dir=(0.0, +1.0))

    # Wave 6A Tier-3 Walkable Interior Stair Ramp Detailing (All 30 steps & landing stay 100% clear!)
    pal = KWG_TIER3_PALETTE
    # Bolted iron tie-plates, structural gussets & coping trim along outer stair parapet face (Y = y_front)
    for si_p in (4, 12, 20, 27):
        px_s = x_start + (si_p + 0.5) * dx
        pz_s = (si_p + 1) * dz
        t3.add_recessed_hex_bolt_plate(
            b, (px_s, y_front + 0.02, max(0.55, pz_s - 0.25)), width=0.68, height=0.48, thick=0.036,
            cols=2, rows=2, bolt_r=0.016, rot=(-math.pi * 0.5, 0.0, 0.0),
            plate_mat="hull", bolt_mat="gunmetal", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (px_s, y_front + 0.04, pz_s + 0.35), length=0.42, height=0.46, thick=0.038, flange_w=0.10,
            rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    # Landing parapet coping drip trim + rivet strip along outer stringer beam
    t3.add_architectural_coping_drip_trim(
        b, (+5.25, y_front - 0.16, WALL_WALK_Z + 0.96), length=1.80, width=0.36, height=0.12, joints=2,
        coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="hull", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (x_start + 0.2, y_front + 0.02, 0.72), (x_end - 0.2, y_front + 0.02, WALL_WALK_Z + 0.65),
        width=0.12, thick=0.026, pitch=0.42, rivet_r=0.014, up=(0.0, 1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )
    # Under-stair vaulted storage alcove: louvered vent grille, moisture pipe manifold, valve, hoses, bench & breaker
    t3.add_angled_louver_vent_grille(
        b, (+2.6, y_front + 0.02, 2.35), width=0.72, height=0.95, depth=0.12, blade_count=5, angle_deg=26.0,
        rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark",
        bolt_mat="hull", palette=pal,
    )
    t3.add_bullnose_slat_bench_deck(
        b, (+0.7, y_mid, 0.45), length=1.65, depth=0.62, thick=0.07, slat_count=4,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="hull", spacer_mat="dark", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (+4.45, y_mid, 2.15), pipe_r=0.11, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+4.45, y_front + 0.04, 1.55), radius=0.18, spokes=4, stem_h=0.14, rot=(-math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+4.45, y_front + 0.02, 2.25), (+3.65, y_front + 0.02, 3.15),
        (+2.45, y_front + 0.02, 2.95), (+1.45, y_front + 0.02, 1.95),
        radius=0.032, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-1.2, y_front + 0.02, 1.75), width=0.38, height=0.46, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (+5.25, y_front + 0.02, 4.15), width=1.45, height=1.85, depth=0.06, ribs=6,
        rot=(0.0, 0.0, math.pi), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    # Caged stair beacons at entry & top landing + flush entry step drain grate
    for lx_b, lz_b in ((x_start + 0.3, 1.45), (+5.25, WALL_WALK_Z + 0.95)):
        t3.add_fresnel_strobe_beacon(
            b, (lx_b, y_front + 0.32, lz_b), radius=0.13, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    t3.add_grated_trench_frame(
        b, (x_start + 0.35, y_mid, 0.02), length=0.72, width=2.25, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="hull", palette=pal,
    )


# MODULE 14: `kwg_outer_dune_glacis_berm_24m`
def build_kwg_outer_dune_glacis_berm_24m(b: KharisWallGateBuilder) -> None:
    """Wind-sculpted 24.8 m sand-drift & sandstone rubble glacis berm blending the exterior wall
    base naturally into the Kharis desert floor (with half-buried talus boulders & wind-stakes)."""
    # Broad sweeping wind-rippled desert sand drift (`Y = -1.2 .. -9.8 m`, `Z = +2.35 .. -1.45 m`)
    b.sand_drift_skirt(-12.40, +12.40, y_wall=-1.25, y_out=-9.65, peak_z=2.25, z_bot=-1.75, nx=20, ny=8, seed=14.3)

    # 10 Half-Buried Eroded Sandstone Masonry Rubble Boulders embedded along the glacis slope!
    boulders = (
        (-10.2, -3.1, 1.05, 1.35, 0.95, 0.65, 0.35),
        ( -7.4, -5.2, 0.42, 1.65, 1.25, 0.72, 1.15),
        ( -4.6, -2.6, 1.38, 1.15, 0.88, 0.60, -0.45),
        ( -2.1, -6.4, 0.12, 1.45, 1.10, 0.64, 0.85),
        ( +0.8, -3.6, 0.96, 1.80, 1.22, 0.78, -0.25),
        ( +3.9, -5.8, 0.28, 1.32, 0.98, 0.62, 1.42),
        ( +6.5, -2.9, 1.24, 1.42, 1.05, 0.68, 0.62),
        ( +9.1, -4.9, 0.52, 1.55, 1.18, 0.70, -0.92),
        (+11.2, -3.4, 0.95, 1.18, 0.86, 0.56, 0.18),
        ( -0.5, -2.3, 1.52, 1.12, 0.82, 0.58, 0.52),
    )
    for bx, by, bz, sx, sy, sz, ry in boulders:
        b.chamfer_box((bx, by, bz), (sx, sy, sz), cut=min(sx, sy, sz) * 0.24, mat="kwg_sandstone", bucket="stone", rot=(0.14, -0.10, ry))

    # Leaning sun-bleached timber sand-break stakes & rusted defensive pickets along the outer toe
    for sx, sy, lean in ((-8.8, -4.6, 0.22), (-3.4, -4.2, -0.18), (+2.2, -4.8, 0.25), (+7.8, -4.4, -0.20)):
        b.tube((sx, sy, 0.0), (sx + lean * 0.6, sy - 0.85, 1.65), 0.082, "kwg_wood", segs=8, bucket="smooth", r1=0.055)
        b.tube((sx + 0.55, sy + 0.2, 0.0), (sx + 0.45, sy - 0.70, 1.38), 0.072, "kwg_dark_iron", segs=8, bucket="smooth", r1=0.042)

    # Wave 6A Tier-3 Perimeter Fortification Glacis Berm Detailing (Strictly within X[-12.4,+12.4], Y[-9.65,-1.25], Z[-1.75,+2.61]!)
    pal = KWG_TIER3_PALETTE
    # Half-buried salvaged corrugated blast-shield scrap plates & bolted anchor plates along the sloped berm
    for px_b, py_b, pz_b, yaw_b in (
        (-9.4, -2.75, 1.32, 0.14), (-3.8, -3.25, 1.05, -0.18), (+1.9, -2.95, 1.18, 0.12), (+7.6, -3.15, 1.08, -0.15),
    ):
        t3.add_corrugated_ribbed_sheet_panel(
            b, (px_b, py_b, pz_b), width=2.45, height=1.35, depth=0.07, ribs=8,
            rot=(math.radians(52.0), 0.0, yaw_b), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (px_b + 0.45, py_b - 0.65, pz_b - 0.25), width=0.82, height=0.58, thick=0.04, cols=3, rows=2,
            bolt_r=0.018, rot=(math.radians(48.0), 0.0, yaw_b), plate_mat="hull", bolt_mat="gunmetal",
            recess_mat="dark", palette=pal,
        )
    # Half-buried desert wall drainage culverts, grated outfall trenches, moisture-pipe manifolds & valves
    for cx_d in (-6.4, 0.0, +6.4):
        t3.add_grated_trench_frame(
            b, (cx_d, -2.15, 1.55), length=2.45, width=0.82, depth=0.14, bar_pitch=0.16,
            rot=(math.radians(22.0), 0.0, 0.0), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
            bolt_mat="hull", palette=pal,
        )
        t3.add_flanged_pipe_elbow_manifold(
            b, (cx_d + 1.35, -2.45, 1.35), pipe_r=0.14, bend_r=0.28, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (cx_d - 1.35, -2.55, 1.48), radius=0.20, spokes=4, stem_h=0.16,
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="hull", nut_mat="dark", palette=pal,
        )
    # Bolted defensive picket anchor flanges, gussets, tie-down tether rings & windbreak tension struts
    for sx, sy, lean in ((-8.8, -4.6, 0.22), (-3.4, -4.2, -0.18), (+2.2, -4.8, 0.25), (+7.8, -4.4, -0.20)):
        t3.add_machined_anchor_flange(
            b, (sx, sy, 0.35), outer_r=0.34, inner_r=0.11, height=0.18, bolt_count=6, gusset_count=4,
            mat="gunmetal", gasket_mat="dark", bolt_mat="hull", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (sx + 0.55, sy + 0.2, 0.52), length=0.58, height=0.52, thick=0.045, flange_w=0.12,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (sx - 0.55, sy - 0.45, 0.25), size=0.38, depth=0.06, ring_r=0.11,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, (sx, sy + 1.65, 1.45), (sx + lean * 0.5, sy - 0.72, 1.48), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    # Perimeter conduit looms, weathered sensor junction boxes, cooling fin condenser & amber marker lanterns
    t3.add_braided_hose_loom(
        b, (-9.2, -2.35, 1.55), (-4.2, -2.55, 1.38), (+4.2, -2.55, 1.38), (+9.2, -2.35, 1.55),
        radius=0.042, strands=3, segs=20, ring_segs=8, n_clamps=5,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-11.2, -1.95, 1.72), (+11.2, -1.95, 1.72), width=0.16, thick=0.032, pitch=0.52, rivet_r=0.018,
        up=(0.0, -0.6, 0.8), strip_mat="gunmetal", groove_mat="dark", rivet_mat="hull", palette=pal,
    )
    for jx in (-5.2, +5.2):
        t3.add_cable_gland_junction_box(
            b, (jx, -3.55, 1.05), width=0.44, height=0.52, depth=0.18, glands_bottom=3, glands_side=2,
            box_mat="gunmetal", lid_mat="hull", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (jx, -3.55, 1.42), radius=0.14, height=0.28, guard_posts=4,
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    t3.add_cooling_fin_heatsink_block(
        b, (0.0, -3.45, 1.15), width=1.15, depth=0.52, height=0.68, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="hull", palette=pal,
    )


# ===========================================================================
# 4. CANONICAL 14-MODULE KHARIS WALL & GATE CATALOG + EXPORT DRIVER
# ===========================================================================
KWG_CATALOG: list[dict[str, Any]] = [
    {"id": "kwg_curtain_wall_straight_24m",       "builder": build_kwg_curtain_wall_straight_24m,       "span_m": 24.0, "category": "curtain_wall",      "desc": "24m thick battered plastered mudbrick & sandstone defense wall (8.5m tall) w/ buttresses, battlements, scuppers, iron patches, wall-walk & sand-drift skirt"},
    {"id": "kwg_curtain_wall_damaged_patch_24m",  "builder": build_kwg_curtain_wall_damaged_patch_24m,  "span_m": 24.0, "category": "curtain_wall",      "desc": "24m battle-worn/eroded wall breach patched w/ bolted curved starship hull ribs, 3D corrugated rust plates, steel X-braces, timber bridge & ragged tarp canopy"},
    {"id": "kwg_wall_corner_bastion_16m",         "builder": build_kwg_wall_corner_bastion_16m,         "span_m": 16.0, "category": "bastion",           "desc": "13.8m rounded domed adobe & iron-ribbed corner watch-bastion tower w/ recessed slits, rusted radar dish & wrap-around exterior stone stairs to parapet"},
    {"id": "kwg_wall_attached_dome_house_16m",    "builder": build_kwg_wall_attached_dome_house_16m,    "span_m": 16.0, "category": "wall_attached_hab", "desc": "Living wall 16m span: 2-story circular-domed desert dwellings, arched porches, rooftop moisture vaporator & laundry awning physically fused into inner wall"},
    {"id": "kwg_wall_attached_bazaar_stalls_18m", "builder": build_kwg_wall_attached_bazaar_stalls_18m, "span_m": 18.0, "category": "wall_attached_hab", "desc": "Living wall 18m span: terraced mudbrick market alcoves, draped crimson/ochre catenary canopies, lanterns & salvage lean-to workshop fused into inner wall"},
    {"id": "kwg_wall_attached_slum_shanties_16m", "builder": build_kwg_wall_attached_slum_shanties_16m, "span_m": 16.0, "category": "wall_attached_hab", "desc": "Living wall 16m seedy span: stacked corrugated-iron & mudbrick wall-lean-to shacks, scrap ladders, exposed water cistern & tangled wall pipes"},
    {"id": "kwg_wall_exterior_outbuilding_14m",   "builder": build_kwg_wall_exterior_outbuilding_14m,   "span_m": 14.0, "category": "wall_attached_ext", "desc": "14m weathered domed caravan rest-shack, sandstone water trough & dusty lean-to attached directly to the OUTSIDE face of the wall near gates"},
    {"id": "kwg_gate_grand_caravan_28m",          "builder": build_kwg_gate_grand_caravan_28m,          "span_m": 28.0, "category": "city_gate",         "desc": "Hero Gate #1 (Grand Caravan Gate): 18.6m twin-towered arched adobe & iron portcullis gatehouse w/ 11.4m clear road, domed watchtowers, customs booths & banners"},
    {"id": "kwg_gate_freight_convoy_26m",         "builder": build_kwg_gate_freight_convoy_26m,         "span_m": 26.0, "category": "city_gate",         "desc": "Hero Gate #2 (Freight Convoy Gate): 12.2m wide salvaged-steel & mudbrick freight portal w/ Warren-truss winch gantry, elevated inspection booth & hazard bollards"},
    {"id": "kwg_gate_smuggler_postern_14m",       "builder": build_kwg_gate_smuggler_postern_14m,       "span_m": 14.0, "category": "city_gate",         "desc": "Hero Gate #3 (Smuggler's Postern): narrow crooked 4.4m breach-gate tucked under an overhanging domed alley bridge-house w/ wide-open iron doors & strung lanterns"},
    {"id": "kwg_gate_north_ridge_watchgate_20m",  "builder": build_kwg_gate_north_ridge_watchgate_20m,  "span_m": 20.0, "category": "city_gate",         "desc": "Hero Gate #4 (North Ridge Watchgate): 7.4m sandstone ridge arch flanked by a tall 16.4m adobe windcatcher/signal watchtower & stepped approach apron"},
    {"id": "kwg_gate_bazaar_arch_22m",            "builder": build_kwg_gate_bazaar_arch_22m,            "span_m": 22.0, "category": "city_gate",         "desc": "Hero Gate #5 (South Oasis / Bazaar Gate): ornate triple-arched weathered adobe market entrance shaded by layered crimson/ochre fabric sails & flanking stalls"},
    {"id": "kwg_wall_interior_stair_ramp_12m",    "builder": build_kwg_wall_interior_stair_ramp_12m,    "span_m": 12.0, "category": "wall_access",       "desc": "12m walkable carved stone & mudbrick vaulted interior stair ramp climbing from city street level straight up to the Z=6.9m perimeter wall parapet walk"},
    {"id": "kwg_outer_dune_glacis_berm_24m",      "builder": build_kwg_outer_dune_glacis_berm_24m,      "span_m": 24.0, "category": "wall_grounding",    "desc": "24m wind-sculpted desert sand-drift & sandstone rubble glacis berm blending the exterior wall base naturally into the Kharis dunes"},
]
KWG_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in KWG_CATALOG}


def build_kharis_wall_gate_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    twilight: bool = False,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 14 bespoke Kharis Wall & Gate Nanite meshes, optionally exporting GLBs + manifest."""
    mats = theme_mats if theme_mats is not None else build_kwg_materials(twilight=twilight)
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    t0 = time.time()
    specs = [s for s in KWG_CATALOG if wanted is None or s["id"] in wanted]
    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[KharisWallGateBuilder], None] = spec["builder"]
        kb = KharisWallGateBuilder(pid)
        fn(kb)
        mesh = kb.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append({
            "index": idx,
            "id": pid,
            "category": spec["category"],
            "span_m": spec["span_m"],
            "description": spec["desc"],
            "triangles": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb",
            "visual_glb": f"SourceAssets/generated/loc_kit/kharis_wall_gate_kit/{pid}.glb",
            "ue_mesh": f"/Game/Art/Modular/KharisWallGate/SM_{pid}.SM_{pid}",
        })
        if verbose:
            print(
                f"[kharis_wall_gate_kit] ({idx:02d}/{len(specs):02d}) {pid:36s} | "
                f"{tris:7,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | {len(slot_keys)} mats",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Kharis_Wall_Gate_Kit",
        "version": "1.0",
        "culture": "kharis_wall_gate_kit",
        "ue_content_folder": "/Game/Art/Modular/KharisWallGate",
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "kharis_wall_gate_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[kharis_wall_gate_kit] Exported {len(manifest_parts)}/14 GLBs + manifest: {mpath} "
                f"({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_kwg_materials(twilight=False)
    build_kharis_wall_gate_cache(mats, export_dir=KWG_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
