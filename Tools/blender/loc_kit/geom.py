"""Hard-surface geometry, bevel-bucket, trim-UV, vertex-wear, collision & GLB export toolkit
for SpaceGame's Tier-1 Atomic Architectural Kit (Blender 5.2+ compatible).

Every atomic piece is built with a KitBuilder instance, which:
  1. Collects closed architectural solids into bevel buckets ('chunky', 'plate', 'frame', 'fine', 'raw')
  2. Supports exact 10-band trim-sheet UV projection via trim_bands.json (no stretched hazard stripes!)
  3. Applies per-bucket ANGLE-limited Bevels + smooth shading + Weighted Normals
  4. Computes box-projected 1m = 1 UV coordinates for tiled PBR faces while preserving trim-band UVs
  5. Bakes a vertex color layer 'Wear' (R = convex edges, G = crevice occlusion, B = accent mask)
     matching /Game/Locations/Shared/M_LocMaster in UE5
  6. Builds simple convex collision solids (<id>_c.glb) and records explicit snap sockets
"""

import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TEX_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "location_textures")
ATOMIC_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "atomic")

GRID_M = 4.0    # Horizontal snap grid module (meters)
GRID_H = 3.6    # Floor-to-floor storey height (meters)
WALL_T = 0.28   # Standard structural wall bay thickness (meters)

# Bevel bucket definitions: (bevel_width_m, segments, sharp_angle_deg)
BEVEL_BUCKETS = {
    "chunky": (0.028, 2, 26.0),  # concrete plinths, heavy buttresses, pad lips
    "plate":  (0.014, 1, 24.0),  # aerospace cladding panels, doors, housings
    "frame":  (0.008, 1, 26.0),  # mullions, girders, rails, brackets, louvers
    "fine":   (0.0035, 1, 30.0), # bolts, gauges, screen bezels, latches
    "raw":    (0.0,   0, 32.0),  # glass panes, flat emissive lenses, thin decals
}

# Material slot definitions: binds cleanly to Tier-0 2K PBR textures & UE5 /Game/Locations/Shared/
# tex_set: base filename in SourceAssets/generated/location_textures/ (or None)
# tint: linear RGB multiplier, rough_scale, metal_override (or None), emissive_rgb, emi_strength, alpha
MATERIAL_SPECS = {
    "loc_white_cladding": {
        "tex_set": "loc_white_cladding", "uv_scale": 0.25, "tint": (0.96, 0.97, 0.99),
        "rough": 0.30, "metal": 0.14, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocWhiteCladding",
    },
    "loc_industrial_steel": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.25, "tint": (0.88, 0.91, 0.96),
        "rough": 0.45, "metal": 0.78, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "loc_dark_metal": {
        "tex_set": "loc_industrial_steel", "uv_scale": 0.35, "tint": (0.34, 0.37, 0.42),
        "rough": 0.40, "metal": 0.85, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocIndustrialSteel",
    },
    "loc_concrete_deck": {
        "tex_set": "loc_concrete_deck", "uv_scale": 0.25, "tint": (0.92, 0.92, 0.90),
        "rough": 0.84, "metal": 0.0, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocConcreteDeck",
    },
    "loc_curtain_glass": {
        "tex_set": "loc_curtain_glass", "uv_scale": 0.25, "tint": (0.92, 0.98, 1.05),
        "rough": 0.06, "metal": 0.20, "emissive": (1.0, 0.96, 0.90), "emi_strength": 2.4, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "loc_glass_clear": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.14, 0.28, 0.36),
        "rough": 0.05, "metal": 0.12, "emissive": None, "emi_strength": 0.0, "alpha": 0.42,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocCurtainGlass",
    },
    "loc_trim_arch": {
        "tex_set": "loc_trim_arch", "uv_scale": 1.0, "tint": (1.0, 1.0, 1.0),
        "rough": 0.42, "metal": 0.55, "emissive": (1.0, 1.0, 1.0), "emi_strength": 4.5, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocTrimArch",
    },
    "loc_interior_finish": {
        "tex_set": "loc_interior_finish", "uv_scale": 0.25, "tint": (0.95, 0.95, 0.94),
        "rough": 0.42, "metal": 0.06, "emissive": None, "emi_strength": 0.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocInteriorFinish",
    },
    "loc_emissive_cyan": {
        "tex_set": None, "uv_scale": 1.0, "tint": (0.15, 0.85, 1.0),
        "rough": 0.20, "metal": 0.0, "emissive": (0.18, 0.88, 1.0), "emi_strength": 6.5, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Cyan",
    },
    "loc_emissive_warm": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.88, 0.66),
        "rough": 0.20, "metal": 0.0, "emissive": (1.0, 0.86, 0.62), "emi_strength": 5.5, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Warm",
    },
    "loc_emissive_amber": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.48, 0.08),
        "rough": 0.25, "metal": 0.0, "emissive": (1.0, 0.44, 0.06), "emi_strength": 8.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Amber",
    },
    "loc_emissive_beacon": {
        "tex_set": None, "uv_scale": 1.0, "tint": (1.0, 0.14, 0.06),
        "rough": 0.20, "metal": 0.0, "emissive": (1.0, 0.14, 0.05), "emi_strength": 10.0, "alpha": 1.0,
        "ue_mi": "/Game/Locations/Shared/Instances/MI_LocEmissive_Beacon",
    },
}

SLOT_NAMES = list(MATERIAL_SPECS.keys())
SLOT_INDEX = {name: i for i, name in enumerate(SLOT_NAMES)}

_TRIM_BANDS_CACHE = None


def load_trim_bands():
    """Loads SourceAssets/generated/location_textures/trim_bands.json (cached)."""
    global _TRIM_BANDS_CACHE
    if _TRIM_BANDS_CACHE is None:
        path = os.path.join(TEX_DIR, "trim_bands.json")
        if os.path.exists(path):
            with open(path) as f:
                data = json.load(f)
            _TRIM_BANDS_CACHE = data["bands"]
        else:
            # Deterministic fallback matching 10 equal horizontal bands
            _TRIM_BANDS_CACHE = [
                {
                    "index": i,
                    "name": f"band_{i}",
                    "v_blender_safe": [1.0 - (i + 1) * 0.1 + 0.006, 1.0 - i * 0.1 - 0.006],
                }
                for i in range(10)
            ]
    return _TRIM_BANDS_CACHE


def clear_scene():
    """Resets the current Blender scene cleanly without touching startup preferences."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_image_cached(filepath, colorspace="sRGB"):
    name = os.path.basename(filepath)
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(filepath, check_existing=True)
        img.name = name
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def ensure_material(name, load_textures=True):
    """Creates or returns a Blender Principled BSDF material wired to the Tier-0 2K PBR maps."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    spec = MATERIAL_SPECS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tint = spec["tint"]
    mat.diffuse_color = (tint[0], tint[1], tint[2], spec["alpha"])
    mat.metallic = spec["metal"]
    mat.roughness = spec["rough"]

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    bsdf.inputs["Metallic"].default_value = spec["metal"]
    bsdf.inputs["Roughness"].default_value = spec["rough"]
    if "Alpha" in bsdf.inputs and spec["alpha"] < 0.99:
        bsdf.inputs["Alpha"].default_value = spec["alpha"]

    tex_set = spec["tex_set"]
    if load_textures and tex_set is not None:
        col_path = os.path.join(TEX_DIR, f"{tex_set}_col.png")
        nor_path = os.path.join(TEX_DIR, f"{tex_set}_nor.png")
        orm_path = os.path.join(TEX_DIR, f"{tex_set}_orm.png")
        emi_path = os.path.join(TEX_DIR, f"{tex_set}_emi.png")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-900, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-700, 0)
        sc = spec["uv_scale"]
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        if os.path.exists(col_path):
            n_col = nt.nodes.new("ShaderNodeTexImage")
            n_col.location = (-440, 260)
            n_col.image = _load_image_cached(col_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_col.inputs["Vector"])

            if tint != (1.0, 1.0, 1.0):
                mix_t = nt.nodes.new("ShaderNodeMix")
                mix_t.data_type = "RGBA"
                mix_t.blend_type = "MULTIPLY"
                mix_t.location = (-160, 260)
                mix_t.inputs["Factor"].default_value = 1.0
                mix_t.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(n_col.outputs["Color"], mix_t.inputs[6])
                nt.links.new(mix_t.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

        if os.path.exists(orm_path):
            n_orm = nt.nodes.new("ShaderNodeTexImage")
            n_orm.location = (-440, -20)
            n_orm.image = _load_image_cached(orm_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_orm.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-180, -20)
            nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        if os.path.exists(nor_path):
            n_nor = nt.nodes.new("ShaderNodeTexImage")
            n_nor.location = (-440, -300)
            n_nor.image = _load_image_cached(nor_path, "Non-Color")
            nt.links.new(mp.outputs["Vector"], n_nor.inputs["Vector"])
            # DirectX normal maps have inverted G vs OpenGL/Blender -> flip G cleanly
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-220, -300)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-80, -320)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (60, -300)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (220, -300)
            nmap.inputs["Strength"].default_value = 0.85
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec["emissive"] is not None and os.path.exists(emi_path):
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.location = (-440, -560)
            n_emi.image = _load_image_cached(emi_path, "sRGB")
            nt.links.new(mp.outputs["Vector"], n_emi.inputs["Vector"])
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]
    elif spec["emissive"] is not None:
        e = spec["emissive"]
        bsdf.inputs["Emission Color"].default_value = (e[0], e[1], e[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = spec["emi_strength"]

    return mat


# ----------------------------------------------------------------------------------------------
# KitBuilder — Clean Hard-Surface Modeling Engine with Trim-UVs, Collision & Snap Sockets
# ----------------------------------------------------------------------------------------------

BOX_FACES = (
    (0, 3, 2, 1),  # bottom -Z
    (4, 5, 6, 7),  # top +Z
    (0, 1, 5, 4),  # front -Y
    (2, 3, 7, 6),  # back +Y
    (0, 4, 7, 3),  # left -X
    (1, 2, 6, 5),  # right +X
)


class KitBuilder:
    """Builds a single Tier-1 atomic architectural mesh with bevel buckets, UVs, wear, collision, and sockets."""

    def __init__(self, name):
        self.name = name
        self.buckets = {}
        self.colliders = []
        self.sockets = []
        self._xform_stack = [Matrix.Identity(4)]

    def push_xform(self, mat4):
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self):
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    @property
    def xform(self):
        return self._xform_stack[-1]

    def _bucket(self, kind):
        bm = self.buckets.get(kind)
        if bm is None:
            bm = bmesh.new()
            bm.faces.layers.int.new("trim_band")
            bm.faces.layers.float.new("trim_u0")
            bm.faces.layers.float.new("trim_u1")
            bm.faces.layers.float.new("accent_mask")
            self.buckets[kind] = bm
        return bm

    def _emit_poly(self, pts, faces, mat_name, bucket="plate", trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        bm = self._bucket(bucket)
        tb_layer = bm.faces.layers.int["trim_band"]
        u0_layer = bm.faces.layers.float["trim_u0"]
        u1_layer = bm.faces.layers.float["trim_u1"]
        ac_layer = bm.faces.layers.float["accent_mask"]

        m_idx = SLOT_INDEX[mat_name]
        M = self.xform
        verts = [bm.verts.new(M @ Vector(p)) for p in pts]
        created = []
        for fidx in faces:
            fverts = [verts[i] for i in fidx]
            try:
                f = bm.faces.new(fverts)
            except ValueError:
                continue
            f.material_index = m_idx
            f[tb_layer] = int(trim_band)
            f[u0_layer] = float(trim_u[0])
            f[u1_layer] = float(trim_u[1])
            f[ac_layer] = float(accent)
            created.append(f)
        return created

    def box(self, x0, y0, z0, x1, y1, z1, mat="loc_white_cladding", bucket="plate",
            trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Axis-aligned solid box from (x0,y0,z0) to (x1,y1,z1)."""
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        pts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        self._emit_poly(pts, BOX_FACES, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def chamfer_box(self, x0, y0, z0, x1, y1, z1, cut=0.08, mat="loc_white_cladding", bucket="plate",
                    trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """45-degree corner-chamfered octagonal prism in XY, extruded along Z."""
        c = min(cut, (x1 - x0) * 0.45, (y1 - y0) * 0.45)
        poly = [
            (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
            (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c),
        ]
        self.prism_xy(poly, z0, z1, mat=mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def prism_xy(self, poly_xy, z0, z1, mat="loc_white_cladding", bucket="plate",
                 trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Extrudes a CCW 2D polygon in XY from z0 to z1."""
        n = len(poly_xy)
        pts = [(x, y, z0) for (x, y) in poly_xy] + [(x, y, z1) for (x, y) in poly_xy]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def prism_xz(self, poly_xz, y0, y1, mat="loc_white_cladding", bucket="plate",
                 trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Extrudes a 2D polygon in XZ from y0 to y1."""
        n = len(poly_xz)
        pts = [(x, y0, z) for (x, z) in poly_xz] + [(x, y1, z) for (x, z) in poly_xz]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, n + i, n + j, j))
        self._emit_poly(pts, faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def prism_yz(self, poly_yz, x0, x1, mat="loc_white_cladding", bucket="plate",
                 trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Extrudes a 2D polygon in YZ from x0 to x1."""
        n = len(poly_yz)
        pts = [(x0, y, z) for (y, z) in poly_yz] + [(x1, y, z) for (y, z) in poly_yz]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def loft_rings(self, rings, mat="loc_white_cladding", bucket="plate", closed_ends=True,
                   trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Lofts between multiple 3D rings of identical vertex count."""
        n = len(rings[0])
        m = len(rings)
        pts = [p for ring in rings for p in ring]
        faces = []
        if closed_ends:
            faces.append(tuple(range(n - 1, -1, -1)))
            faces.append(tuple(range((m - 1) * n, m * n)))
        for k in range(m - 1):
            a = k * n
            b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket, trim_band=trim_band, trim_u=trim_u, accent=accent)

    def cylinder(self, p0, p1, r0, r1=None, segs=14, mat="loc_dark_metal", bucket="frame",
                 trim_band=-1, trim_u=(0.0, 1.0), accent=0.0):
        """Solid capped cylinder/frustum between p0 and p1."""
        if r1 is None:
            r1 = r0
        a = Vector(p0)
        b = Vector(p1)
        axis = b - a
        if axis.length < 1e-6:
            return
        d = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        r_bot, r_top = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            r_bot.append(tuple(a + (e1 * ca + e2 * sa) * r0))
            r_top.append(tuple(b + (e1 * ca + e2 * sa) * r1))
        self.loft_rings([r_bot, r_top], mat=mat, bucket=bucket, closed_ends=True,
                        trim_band=trim_band, trim_u=trim_u, accent=accent)

    def hollow_tube(self, p0, p1, r_outer, r_inner, segs=18, mat="loc_industrial_steel", bucket="frame"):
        """Hollow cylindrical shroud (e.g., turbine housing, fan ring)."""
        a = Vector(p0)
        b = Vector(p1)
        d = (b - a).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        pts = []
        for pos, rad in ((a, r_outer), (b, r_outer), (b, r_inner), (a, r_inner)):
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                pts.append(tuple(pos + (e1 * math.cos(ang) + e2 * math.sin(ang)) * rad))
        faces = []
        for ring in range(4):
            r_a = ring * segs
            r_b = ((ring + 1) % 4) * segs
            for i in range(segs):
                j = (i + 1) % segs
                faces.append((r_a + i, r_a + j, r_b + j, r_b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    def pipe_run(self, points, radius, segs=10, mat="loc_industrial_steel", bucket="frame", collars=True):
        """Connected pipe run with spherical/chamfered corner joints and optional collar flanges."""
        pts = [Vector(p) for p in points]
        for i in range(len(pts) - 1):
            self.cylinder(pts[i], pts[i + 1], radius, radius, segs=segs, mat=mat, bucket=bucket)
            if collars and (pts[i + 1] - pts[i]).length > 0.35:
                d = (pts[i + 1] - pts[i]).normalized()
                for frac in (0.14, 0.86):
                    c = pts[i].lerp(pts[i + 1], frac)
                    self.cylinder(c - d * 0.03, c + d * 0.03, radius * 1.28, radius * 1.28,
                                  segs=segs, mat="loc_trim_arch", bucket="fine", trim_band=5)
        for p in pts[1:-1]:
            # Clean elbow collar hub
            self.cylinder(p - Vector((0, 0, radius * 0.9)), p + Vector((0, 0, radius * 0.9)),
                          radius * 1.15, radius * 1.15, segs=segs, mat="loc_dark_metal", bucket="fine")

    def parabolic_dish(self, center, aim_dir, radius, depth, thick=0.05, segs=16, rings=4, mat="loc_white_cladding"):
        """Thick faceted parabolic radar/comms dish aimed along aim_dir."""
        c = Vector(center)
        d = Vector(aim_dir).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()

        front_rings = []
        back_rings = []
        for rk in range(1, rings + 1):
            t = rk / rings
            rad = radius * t
            z_off = depth * (t * t)
            rf, rb = [], []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                radial = e1 * math.cos(ang) + e2 * math.sin(ang)
                rf.append(tuple(c + radial * rad + d * z_off))
                rb.append(tuple(c + radial * rad + d * (z_off - thick)))
            front_rings.append(rf)
            back_rings.append(rb)

        # Build closed solid shell from back center -> back rings -> front rim -> front rings -> front center
        all_rings = [back_rings[0]] + back_rings[1:] + list(reversed(front_rings))
        self.loft_rings(all_rings, mat=mat, bucket="plate", closed_ends=True)

    # -- Collision & Snap Sockets --------------------------------------------------------------

    def add_collider_box(self, x0, y0, z0, x1, y1, z1, tag="solid"):
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        M = self.xform
        pts = [
            tuple(M @ Vector(p)) for p in (
                (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
            )
        ]
        self.colliders.append({"pts": pts, "faces": BOX_FACES, "tag": tag})

    def add_collider_prism_yz(self, poly_yz, x0, x1, tag="solid"):
        M = self.xform
        n = len(poly_yz)
        pts = [tuple(M @ Vector((x0, y, z))) for (y, z) in poly_yz] + [tuple(M @ Vector((x1, y, z))) for (y, z) in poly_yz]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self.colliders.append({"pts": pts, "faces": faces, "tag": tag})

    def add_socket(self, name, pos, normal=(0, 1, 0), kind="snap"):
        M = self.xform
        p = M @ Vector(pos)
        n = (M.to_3x3() @ Vector(normal)).normalized()
        self.sockets.append({
            "name": name,
            "pos": [round(p.x, 4), round(p.y, 4), round(p.z, 4)],
            "normal": [round(n.x, 4), round(n.y, 4), round(n.z, 4)],
            "kind": kind,
        })

    # -- Mesh Finishing Pipeline (Bevel + Weighted Normals + Box/Trim UVs + Wear) --------------

    def _apply_mod(self, obj, kind, **kwargs):
        mod = obj.modifiers.new(kind, kind)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_uvs(self, mesh):
        """Box-projects 1m = 1 UV for tiled materials and exact trim-band V-mapping for trim faces."""
        bands = load_trim_bands()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        tb_layer = bm.faces.layers.int.get("trim_band")
        u0_layer = bm.faces.layers.float.get("trim_u0")
        u1_layer = bm.faces.layers.float.get("trim_u1")

        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            tb = f[tb_layer] if tb_layer is not None else -1

            if 0 <= tb < len(bands):
                v0, v1 = bands[tb]["v_blender_safe"]
                tu0 = f[u0_layer] if u0_layer is not None else 0.0
                tu1 = f[u1_layer] if u1_layer is not None else 1.0
                # Map face local tangent span cleanly across [tu0..tu1] and vertical/minor span to [v0..v1]
                coords = [l.vert.co for l in f.loops]
                if az >= ax and az >= ay:
                    us = [c.x for c in coords]
                    vs = [c.y for c in coords]
                elif ax >= ay:
                    us = [c.y for c in coords]
                    vs = [c.z for c in coords]
                else:
                    us = [c.x for c in coords]
                    vs = [c.z for c in coords]
                min_u, max_u = min(us), max(us)
                min_v, max_v = min(vs), max(vs)
                du = max(max_u - min_u, 1e-4)
                dv = max(max_v - min_v, 1e-4)
                # For horizontal bands, preserve real-world tile repeat along U if wide, or fit [tu0..tu1]
                for l, cu, cv in zip(f.loops, us, vs):
                    nu = (cu - min_u) / du
                    nv = (cv - min_v) / dv
                    # Flip U on +Y and -X faces so decals read left-to-right from outside;
                    # orient +Z decals upright when approached from the +Y front side.
                    if (ay >= ax and ay >= az and n.y > 0.0) or (ax > ay and ax >= az and n.x < 0.0):
                        nu = 1.0 - nu
                    elif az >= ax and az >= ay and n.z > 0.0 and not (tu0 == 0.0 and tu1 == 1.0):
                        nu = 1.0 - nu
                        nv = 1.0 - nv
                    if tu0 == 0.0 and tu1 == 1.0:
                        u_val = (-cu if (ay >= ax and ay >= az and n.y > 0.0) else cu) * 0.25
                    else:
                        u_val = tu0 + nu * (tu1 - tu0)
                    v_val = v0 + nv * (v1 - v0)
                    l[uv_layer].uv = (u_val, v_val)
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x, c.y)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                    else:
                        l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)

        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_vertex_colors(self, mesh):
        """Bakes vertex color 'Wear' (R=convex edge wear, G=concave crevice grime, B=accent mask)."""
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        ac_layer = bm.faces.layers.float.get("accent_mask")

        n_verts = len(bm.verts)
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        wear_b = np.zeros(n_verts, dtype=np.float32)

        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    ang = math.acos(dot_n)
                    if ang > 0.22:
                        # Determine convex vs concave using face centroids
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        if f0.normal.dot(delta) < 0.0:
                            convex = max(convex, min(1.0, (ang - 0.22) / 1.15))
                        else:
                            concave = max(concave, min(1.0, (ang - 0.22) / 1.15))
            # Subtle height-based bottom splash grime near Z=0
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.45) * 0.35
            wear_r[v.index] = convex
            wear_g[v.index] = min(1.0, max(concave, z_grime))
            if ac_layer is not None and v.link_faces:
                wear_b[v.index] = max(f[ac_layer] for f in v.link_faces)

        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        loop_verts = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((len(mesh.loops), 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = wear_b[loop_verts]
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, load_textures=True):
        """Converts all buckets into a finished Blender Mesh Object with UVs, weighted normals, Wear, and collision."""
        bucket_objs = []
        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in SLOT_NAMES:
                mesh.materials.append(ensure_material(slot, load_textures=load_textures))
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = BEVEL_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 42.0)))
            self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"KitBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_uvs(obj.data)
        self._bake_wear_vertex_colors(obj.data)
        obj.data.calc_loop_triangles()

        # Build clean collision object if colliders were recorded
        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


def _make_export_stub_material(orig_mat, exact_name):
    """Creates a tiny textureless Principled BSDF stub preserving material name & PBR/emissive factors.

    Ensures Blender's glTF 2.0 exporter writes the exact named material slots and primitive->material
    indices directly into the .glb with ZERO embedded texture bloat!
    """
    stub = bpy.data.materials.new(name=exact_name)
    stub.use_nodes = True
    nt = stub.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    diff = tuple(orig_mat.diffuse_color) if hasattr(orig_mat, "diffuse_color") else (0.5, 0.5, 0.5, 1.0)
    bsdf.inputs["Base Color"].default_value = (diff[0], diff[1], diff[2], 1.0)
    bsdf.inputs["Metallic"].default_value = float(getattr(orig_mat, "metallic", 0.0))
    bsdf.inputs["Roughness"].default_value = float(getattr(orig_mat, "roughness", 0.65))
    stub.diffuse_color = diff
    stub.metallic = bsdf.inputs["Metallic"].default_value
    stub.roughness = bsdf.inputs["Roughness"].default_value

    # Preserve emissive color/strength cleanly if the original node graph emits light
    if getattr(orig_mat, "use_nodes", False) and orig_mat.node_tree:
        for n in orig_mat.node_tree.nodes:
            if n.type == "EMISSION":
                ec = tuple(n.inputs["Color"].default_value)
                es = float(n.inputs["Strength"].default_value)
                if es > 0.01 and "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (ec[0], ec[1], ec[2], 1.0)
                    bsdf.inputs["Emission Strength"].default_value = min(es, 20.0)
                break
            if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs:
                es = float(n.inputs["Emission Strength"].default_value)
                if es > 0.01 and "Emission Color" in n.inputs:
                    ec = tuple(n.inputs["Emission Color"].default_value)
                    bsdf.inputs["Emission Color"].default_value = (ec[0], ec[1], ec[2], 1.0)
                    bsdf.inputs["Emission Strength"].default_value = min(es, 20.0)
                break
    return stub


def _set_active_color_attribute(mesh, col_attr):
    """Ensures `col_attr` is the active & render color attribute on `mesh` across Blender 4.x/5.x."""
    if col_attr is None:
        return
    attrs = getattr(mesh, "color_attributes", None)
    if attrs is None:
        return
    try:
        attrs.active_color = col_attr
    except Exception:
        pass
    try:
        idx = list(attrs).index(col_attr)
        if hasattr(attrs, "active_color_index"):
            attrs.active_color_index = idx
        if hasattr(attrs, "render_color_index"):
            attrs.render_color_index = idx
    except Exception:
        pass


def bake_vertex_ao_pointiness(mesh, attr_name="COLOR_0", overwrite=False):
    """Fast, deterministic pure-mesh vertex AO / pointiness / height baker (zero Cycles bake overhead).

    Encodes channels into `COLOR_0` matching SpaceGame's `M_SpaceGame_TieredMaster` Layer-2 shader contract:
      - R = Pointiness [0..1]  (convex edge dihedral sharpness + outward vertex curvature -> edge wear)
      - G = VertexAO   [0..1]  (concave dihedral crease + inward neighbor occlusion + ground splash -> cavity grime)
      - B = HeightMask [0..1]  (normalized local Z height across mesh bounds: 0=bottom, 1=top)
      - A = 1.0

    Accepts either a `bpy.types.Mesh` or a `bpy.types.Object` with `.data`.
    """
    if hasattr(mesh, "type") and hasattr(mesh, "data"):
        mesh = mesh.data
    if mesh is None:
        return None

    attrs = getattr(mesh, "color_attributes", None)
    if attrs is not None and len(attrs) > 0 and not overwrite:
        existing = attrs.get(attr_name) or attrs.get("COLOR_0") or attrs.get("Wear") or attrs[0]
        _set_active_color_attribute(mesh, existing)
        return existing

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    if hasattr(bm, "normal_update"):
        bm.normal_update()

    n_verts = len(bm.verts)
    if n_verts == 0:
        bm.free()
        return None

    z_vals = [float(v.co.z) for v in bm.verts]
    z_min = min(z_vals)
    z_max = max(z_vals)
    z_span = max(z_max - z_min, 1e-4)

    pointiness_r = np.zeros(n_verts, dtype=np.float32)
    ao_g = np.zeros(n_verts, dtype=np.float32)
    height_b = np.zeros(n_verts, dtype=np.float32)

    for v in bm.verts:
        max_convex = 0.0
        max_concave = 0.0
        concave_sum = 0.0
        dihedral_edges = 0

        for e in v.link_edges:
            if len(e.link_faces) == 2:
                f0, f1 = e.link_faces[0], e.link_faces[1]
                dot_n = max(-1.0, min(1.0, float(f0.normal.dot(f1.normal))))
                ang = math.acos(dot_n)
                if ang > 0.18:
                    dihedral_edges += 1
                    delta = f1.calc_center_median() - f0.calc_center_median()
                    strength = min(1.0, (ang - 0.18) / 1.25)
                    if float(f0.normal.dot(delta)) < 0.0:
                        if strength > max_convex:
                            max_convex = strength
                    else:
                        if strength > max_concave:
                            max_concave = strength
                        concave_sum += strength

        # Fast discrete Laplacian / neighbor occlusion curvature term
        lap_convex = 0.0
        lap_concave = 0.0
        if v.link_edges:
            n_sum = Vector((0.0, 0.0, 0.0))
            n_cnt = 0
            for e in v.link_edges:
                other = e.other_vert(v)
                diff = other.co - v.co
                elen = float(diff.length)
                if elen > 1e-6:
                    n_sum += diff / elen
                    n_cnt += 1
            if n_cnt > 0:
                avg_dir = n_sum / float(n_cnt)
                proj = float(avg_dir.dot(v.normal))
                # Neighbors sitting behind v.normal (proj < 0) => convex peak/ridge;
                # neighbors sitting in front of v.normal (proj > 0) => concave pocket/AO occlusion.
                if proj < -0.05:
                    lap_convex = min(1.0, (-proj - 0.05) / 0.65)
                elif proj > 0.05:
                    lap_concave = min(1.0, (proj - 0.05) / 0.65)

        r_val = max(max_convex, lap_convex * 0.70)
        mean_concave = (concave_sum / float(dihedral_edges)) if dihedral_edges > 0 else 0.0
        h_norm = max(0.0, min(1.0, (float(v.co.z) - z_min) / z_span))
        # Subtle ground-contact splash AO near mesh base (z_norm -> 0)
        base_ao = max(0.0, 1.0 - (float(v.co.z) - z_min) / 0.45) * 0.28
        g_val = min(1.0, max(max_concave, lap_concave * 0.85, mean_concave * 0.90, base_ao))

        # Guard against UE5 M_SpaceGame_TieredMaster unbaked-white detector:
        # hasBakedVCol = 1.0 - step(0.95, min(R, min(G, B))) -> guarantee min(R, G, B) < 0.95!
        if r_val >= 0.94 and g_val >= 0.94 and h_norm >= 0.94:
            g_val = 0.90

        idx = v.index
        pointiness_r[idx] = max(0.0, min(1.0, r_val))
        ao_g[idx] = max(0.0, min(1.0, g_val))
        height_b[idx] = h_norm

    bm.free()

    col_attr = mesh.color_attributes.get(attr_name)
    if col_attr is None:
        col_attr = mesh.color_attributes.new(attr_name, "BYTE_COLOR", "CORNER")

    n_loops = len(mesh.loops)
    loop_verts = np.empty(n_loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_verts)
    rgba = np.ones((n_loops, 4), dtype=np.float32)
    rgba[:, 0] = pointiness_r[loop_verts]
    rgba[:, 1] = ao_g[loop_verts]
    rgba[:, 2] = height_b[loop_verts]
    col_attr.data.foreach_set("color", rgba.reshape(-1))
    _set_active_color_attribute(mesh, col_attr)
    return col_attr


def ensure_vertex_ao_pointiness_color_attribute(objs):
    """Ensures every mesh object in `objs` has a `COLOR_0` vertex color attribute before GLB export.

    Meshes that already carry a vertex color attribute (e.g. `Wear` or `COLOR_0`) are preserved
    and activated; meshes with zero color attributes get fast deterministic `bake_vertex_ao_pointiness()`.
    Returns the number of unique mesh datablocks newly baked.
    """
    seen_meshes = set()
    baked = 0
    for o in objs:
        if o is None or getattr(o, "type", None) != "MESH" or getattr(o, "data", None) is None:
            continue
        md = o.data
        md_key = id(md)
        if md_key in seen_meshes:
            continue
        seen_meshes.add(md_key)
        attrs = getattr(md, "color_attributes", None)
        if attrs is None:
            continue
        if len(attrs) == 0:
            if bake_vertex_ao_pointiness(md, attr_name="COLOR_0", overwrite=False) is not None:
                baked += 1
        else:
            preferred = attrs.get("COLOR_0") or attrs.get("Wear") or attrs[0]
            _set_active_color_attribute(md, preferred)
    return baked


def _build_gltf_export_kwargs(filepath, export_materials="EXPORT"):
    """Builds Blender-version-safe `bpy.ops.export_scene.gltf` kwargs with tangents & COLOR_0 enabled."""
    kwargs = {
        "filepath": filepath,
        "export_format": "GLB",
        "use_selection": True,
        "export_apply": True,
        "export_normals": True,
        "export_texcoords": True,
        "export_materials": export_materials,
        "export_yup": True,
    }
    rna_props = set()
    try:
        rna_type = bpy.ops.export_scene.gltf.get_rna_type()
        rna_props = {p.identifier for p in rna_type.properties}
    except Exception:
        rna_props = set()

    if not rna_props or "export_tangents" in rna_props:
        kwargs["export_tangents"] = True
    if "export_vertex_color" in rna_props:
        kwargs["export_vertex_color"] = "ACTIVE"
    elif "export_colors" in rna_props:
        kwargs["export_colors"] = True
    if "export_active_vertex_color_when_no_material" in rna_props:
        kwargs["export_active_vertex_color_when_no_material"] = True
    return kwargs


def export_objs_glb(objs, filepath):
    """Exports one or more Blender objects cleanly as binary glTF (.glb) with UVs, normals, tangents,
    COLOR_0 vertex AO/pointiness, and EXACT named multi-material slots (ZERO texture bloat, ZERO UE 5.8 slot collapse)."""
    objs = [o for o in objs if o is not None]
    if not objs:
        raise ValueError("export_objs_glb called with empty object list")
    out_dir = os.path.dirname(filepath)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    ensure_vertex_ao_pointiness_color_attribute(objs)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    mesh_objs = [
        o for o in objs
        if o.type == "MESH" and o.data is not None and len(o.data.materials) > 0
        and any(m is not None for m in o.data.materials)
    ]
    if not mesh_objs:
        bpy.ops.export_scene.gltf(**_build_gltf_export_kwargs(filepath, export_materials="PLACEHOLDER"))
        return

    # Deduplicate mesh datablocks so shared meshes are swapped & restored cleanly once
    orig_by_mesh = {}
    saved_names = {}
    stubs_by_orig = {}
    created_stubs = []
    try:
        for o in mesh_objs:
            md = o.data
            if md not in orig_by_mesh:
                orig_by_mesh[md] = list(md.materials)

        idx_counter = 0
        for orig_mats in orig_by_mesh.values():
            for m in orig_mats:
                if m is None or m in saved_names:
                    continue
                saved_names[m] = m.name
                m.name = f"__sg_exp_orig_{idx_counter}_{id(m)}"
                idx_counter += 1

        for m, orig_name in saved_names.items():
            stub = _make_export_stub_material(m, orig_name)
            stubs_by_orig[m] = stub
            created_stubs.append(stub)

        for md, orig_mats in orig_by_mesh.items():
            for idx, m in enumerate(orig_mats):
                if m is not None:
                    md.materials[idx] = stubs_by_orig[m]

        bpy.ops.export_scene.gltf(**_build_gltf_export_kwargs(filepath, export_materials="EXPORT"))
    finally:
        for md, orig_mats in orig_by_mesh.items():
            for idx, m in enumerate(orig_mats):
                if idx < len(md.materials):
                    md.materials[idx] = m
        for stub in created_stubs:
            try:
                bpy.data.materials.remove(stub)
            except Exception:
                pass
        for m, orig_name in saved_names.items():
            m.name = orig_name


def export_glb(obj, filepath):
    """Exports a single Blender object cleanly as binary glTF (.glb) with UVs, normals, vertex colors,
    and EXACT named multi-material slots (ZERO texture bloat, ZERO material-slot collapse in UE 5.8)."""
    export_objs_glb([obj], filepath)
