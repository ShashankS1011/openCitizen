"""SpaceGame Core Megacity v5 — Monumental Megastructures & Unified Sculptural Urban Kit (`megacity_v5_kit.py`).

Implements the 80/20 Monumental Industrial-Design Architectural Philosophy (Star Citizen
New Babbage unified outer carapaces + Lorville CBD monumental scale + Blade Runner / Dune):
  - 80% Bold, Unbroken, Sculptural Architectural Shells (Visual Rest Areas):
      Every skyscraper and mid-rise building is ONE unified sculpted carapace/hood with
      high-resolution smooth rounded corners, sweeping bevels, massive unbroken battered
      faces, deep recessed vertical seam channels, and recessed monolithic dark sky-reflecting
      glass — ZERO stacked-room floor pancakes or repetitive window-box grids!
  - 20% Razor-Sharp Concentrated Architectural & Mechanical Detail:
      Dense louver arrays, flanged coolant manifolds, cantilevered service trusses, and
      aerospace radome/condenser crowns concentrated strictly inside recessed mechanical
      canyons, under-deck structural trusses, rooftop mechanical wells, and skyport docks,
      pairing seamlessly with `micro_kit.py` & `micro_kit_variants.py` (`core_luxury` +
      `industrial_heavy`) at human/ship scale.

Exports 12 unique monumental & mid-scale `.glb` modules (`~450k-620k` total unique tris!)
+ `megacity_v5_manifest.json` into `SourceAssets/generated/loc_kit/megacity_v5/`.

NEVER run locally on Mac — execute via `Tools/cloud_gpu.py blender` on NVIDIA L4 GPU!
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MC5_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_v5")

# ---------------------------------------------------------------------------
# Monumental Bevel Buckets & Canonical Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
MEGA_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.42, 3, 26.0),  # Colossal outer megastructure shells, giant piers, ziggurat hulls
    "shell":  (0.18, 3, 25.0),  # Mid-scale architectural carapaces, cornice collars, canopies
    "frame":  (0.07, 2, 26.0),  # Structural mullions, skybridge frames, viaduct trusses, ribs
    "detail": (0.025, 2, 30.0), # Fine louvers, spires, bollards, trim inlays, staircase treads
    "smooth": (0.0,  0, 58.0),  # High-res curved lofted shells, airfoil towers, bio-dome ribs
    "raw":    (0.0,  0, 32.0),  # Monolithic glass, clear skylight glass, emissive seams, pad decks
}

MC5_SLOTS: list[str] = [
    "mc5_pearl_shell",       # Sweeping matte pearl-white composite carapace (New Babbage signature!)
    "mc5_steel_blue",        # Matte cool steel-blue aerospace titanium hull
    "mc5_obsidian_armor",    # Deep dark charcoal-obsidian satin titanium (Lorville Ziggurat!)
    "mc5_gunmetal_seam",     # Recessed dark gunmetal structural channels, vents & technical canyons
    "mc5_concrete_light",    # Clean architectural brutalist concrete (plinths, arches, viaducts)
    "mc5_concrete_dark",     # Heavy dark weathered concrete (seawalls, foundations, mega-piers)
    "mc5_brushed_gold",      # Champagne-gold architectural cornice, crown inlays & atrium ribs
    "mc5_dark_marble",       # Polished dark architectural stone/terrazzo (atrium & civic decks)
    "mc5_glass_monolith",    # Unified dark reflective curtain-glass facade (ZERO window checkerboard!)
    "mc5_glass_clear",       # Ultra-clear anti-reflective glass (Bio-dome & Grand Atrium curtain wall)
    "mc5_pad_deck",          # Real asphalt + sci-fi octagonal reticle landing pad (ZERO 'H'!)
    "mc5_emi_cyan",          # Crisp ice-cyan architectural seam & guideway accent
    "mc5_emi_violet",        # Subtle New Babbage violet-indigo vertical chamfer strip
    "mc5_emi_gold",          # Warm champagne-gold light-canyon & civic atrium glow
    "mc5_emi_beacon",        # Crisp aviation red spire beacon
    "mc5_ui_screen",         # Real 2K ui_screens_atlas.png (departure monoliths / billboards)
    "mc5_signage_plate",     # Real 2K scifi_signage_atlas.png (hangar / transit headers)
]
MC5_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MC5_SLOTS)}


# ---------------------------------------------------------------------------
# Photorealistic PBR Material Themes (Day Golden / Alpine Frost / Blue-Hour Twilight)
# ZERO `dark_metal` (diamond-plate tread) anywhere!
# ---------------------------------------------------------------------------
def _make_monolith_glass_material(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Unified dark sky-reflecting architectural curtain glass with ultra-subtle micro-mullion relief."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, 0)

    # Fine horizontal structural transom micro-lines (very subtle reflection breakup, zero grid boxes!)
    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.location = (-440, 200)
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 0.036
    wave_z.inputs["Distortion"].default_value = 0.0
    nt.links.new(geom.outputs["Position"], wave_z.inputs["Vector"])

    # Large-scale subtle depth variation (35-55m architectural sweeps)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-440, -140)
    n_macro.inputs["Scale"].default_value = 0.042
    n_macro.inputs["Detail"].default_value = 3.0
    n_macro.inputs["Roughness"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    base_dark = (0.022, 0.044, 0.072, 1.0) if not twilight else (0.012, 0.026, 0.048, 1.0)
    base_mid = (0.048, 0.092, 0.140, 1.0) if not twilight else (0.028, 0.056, 0.096, 1.0)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (80, 220)
    nt.links.new(n_macro.outputs["Fac"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = base_dark
    mix_col.inputs[7].default_value = base_mid
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.location = (80, 20)
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.04
    mr_rough.inputs["To Max"].default_value = 0.12
    nt.links.new(wave_z.outputs["Fac"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.34
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.86
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.58
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (220, -240)
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(wave_z.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if bsdf.inputs.get("Emission Color") is not None:
        mr_emi = nt.nodes.new("ShaderNodeMapRange")
        mr_emi.location = (40, -140)
        mr_emi.clamp = True
        mr_emi.inputs["From Min"].default_value = 0.56 if twilight else 0.70
        mr_emi.inputs["From Max"].default_value = 0.82
        mr_emi.inputs["To Min"].default_value = 0.0
        mr_emi.inputs["To Max"].default_value = 0.72 if twilight else 0.10
        nt.links.new(n_macro.outputs["Fac"], mr_emi.inputs["Value"])

        emi_col = nt.nodes.new("ShaderNodeMix")
        emi_col.data_type = "RGBA"
        emi_col.location = (260, -80)
        nt.links.new(wave_z.outputs["Fac"], emi_col.inputs[0])
        emi_col.inputs[6].default_value = (0.18, 0.62, 0.90, 1.0)
        emi_col.inputs[7].default_value = (1.00, 0.74, 0.40, 1.0)
        nt.links.new(emi_col.outputs[2], bsdf.inputs["Emission Color"])
        nt.links.new(mr_emi.outputs["Result"], bsdf.inputs["Emission Strength"])

    return mat


def _make_clear_panoramic_glass(name: str, tint: tuple[float, float, float] = (0.86, 0.94, 0.99)) -> bpy.types.Material:
    """Anti-reflective clear architectural glass with 100% transparent shadow bypass for sunlit atriums & domes."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.045
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_mc5_materials(
    theme: str = "coastal_golden",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 17 Megacity v5 PBR materials for a city biome/lighting mood."""
    twilight = (theme == "twilight_harbor")
    alpine = (theme == "alpine_babbage")

    clim = climate if climate is not None else ("arctic" if alpine else ("temperate" if twilight else "none"))
    camt = climate_amount if climate_amount is not None else (0.38 if alpine else (0.20 if twilight else 0.06))
    wet = -0.16 if twilight else 0.0
    emi_mult = 2.2 if twilight else (0.85 if alpine else 1.25)
    pfx = f"MC5_{theme}_{clim}"

    return {
        "mc5_pearl_shell": pbr.get_layered_material(
            f"{pfx}_pearl_shell", "interior_plaster",
            tint=(0.93, 0.95, 0.98) if not twilight else (0.72, 0.78, 0.86),
            climate=clim, climate_amount=camt * 0.72,
            wealth=0.95, wear=0.08, uv_scale=0.10, triplanar=True,
            rough_bias=-0.18 + wet * 0.5, metallic_override=0.08, bump_strength=0.14,
        ),
        "mc5_steel_blue": pbr.get_layered_material(
            f"{pfx}_steel_blue", "brushed_titanium",
            tint=(0.34, 0.48, 0.62) if not twilight else (0.20, 0.30, 0.42),
            climate=clim, climate_amount=camt * 0.65,
            wealth=0.90, wear=0.16, uv_scale=0.08, triplanar=True,
            rough_bias=-0.02 + wet, metallic_override=0.68, bump_strength=0.22,
        ),
        "mc5_obsidian_armor": pbr.get_layered_material(
            f"{pfx}_obsidian_armor", "brushed_titanium",
            tint=(0.16, 0.22, 0.30) if not twilight else (0.11, 0.16, 0.24),
            climate=clim, climate_amount=camt * 0.55,
            wealth=0.90, wear=0.16, uv_scale=0.08, triplanar=True,
            rough_bias=0.00 + wet, metallic_override=0.72, bump_strength=0.24,
        ),
        "mc5_gunmetal_seam": pbr.get_layered_material(
            f"{pfx}_gunmetal_seam", "brushed_titanium",
            tint=(0.20, 0.25, 0.32),
            climate=clim, climate_amount=camt * 0.35,
            wealth=0.86, wear=0.22, uv_scale=0.12, triplanar=True,
            rough_bias=0.05 + wet, metallic_override=0.80, bump_strength=0.28,
        ),
        "mc5_concrete_light": pbr.get_layered_material(
            f"{pfx}_concrete_light", "concrete_brutalist",
            tint=(0.62, 0.66, 0.72) if not twilight else (0.36, 0.42, 0.50),
            climate=clim, climate_amount=camt * 0.80,
            wealth=0.88, wear=0.20, uv_scale=0.06, triplanar=True,
            rough_bias=0.00 + wet, metallic_override=0.0, bump_strength=0.52,
        ),
        "mc5_concrete_dark": pbr.get_layered_material(
            f"{pfx}_concrete_dark", "concrete_brutalist",
            tint=(0.24, 0.28, 0.35) if not twilight else (0.15, 0.19, 0.26),
            climate=clim, climate_amount=camt * 0.65,
            wealth=0.80, wear=0.28, uv_scale=0.06, triplanar=True,
            rough_bias=0.04 + wet * 1.2, metallic_override=0.0, bump_strength=0.68,
        ),
        "mc5_brushed_gold": pbr.get_layered_material(
            f"{pfx}_brushed_gold", "brushed_titanium",
            tint=(0.76, 0.79, 0.84) if alpine else (0.86, 0.74, 0.48),
            climate="none", climate_amount=0.0,
            wealth=0.96, wear=0.06, uv_scale=0.18, triplanar=True,
            rough_bias=-0.24, metallic_override=0.94, bump_strength=0.12,
        ),
        "mc5_dark_marble": pbr.get_layered_material(
            f"{pfx}_dark_marble", "concrete_brutalist",
            tint=(0.12, 0.14, 0.18),
            climate="none", climate_amount=0.0,
            wealth=0.96, wear=0.06, uv_scale=0.18, triplanar=True,
            rough_bias=-0.34, metallic_override=0.14, bump_strength=0.14,
        ),
        "mc5_glass_monolith": _make_monolith_glass_material(f"{pfx}_glass_monolith", twilight=twilight),
        "mc5_glass_clear": _make_clear_panoramic_glass(f"{pfx}_glass_clear", tint=(0.86, 0.94, 0.99)),
        "mc5_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_pad_deck", climate=clim, wealth=0.88 if not twilight else 0.76,
        ),
        "mc5_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.16, 0.88, 1.00), strength=7.5 * emi_mult),
        "mc5_emi_violet": pbr.get_emissive_material(f"{pfx}_emi_violet", (0.48, 0.44, 1.00), strength=6.8 * emi_mult),
        "mc5_emi_gold": pbr.get_emissive_material(f"{pfx}_emi_gold", (1.00, 0.72, 0.30), strength=8.0 * emi_mult),
        "mc5_emi_beacon": pbr.get_emissive_material(f"{pfx}_emi_beacon", (1.00, 0.12, 0.08), strength=14.0 * emi_mult),
        "mc5_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=3.6 * (1.3 if twilight else 1.0),
            roughness=0.12, base_mult=0.22,
        ),
        "mc5_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6 * (1.4 if twilight else 1.0),
            roughness=0.24, base_mult=0.45,
        ),
    }


# ---------------------------------------------------------------------------
# Monumental Sculptural CAD Builder (`MegaBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def rounded_rect_pts(wx: float, wy: float, r: float, corner_segs: int = 10) -> list[tuple[float, float]]:
    """High-res CCW 2D rounded-rectangle profile centered at origin (buttery New Babbage curves!)."""
    hx, hy = wx * 0.5, wy * 0.5
    rr = min(r, hx * 0.85, hy * 0.85)
    if rr <= 1e-4:
        return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    corners = [
        (hx - rr, -hy + rr, -math.pi * 0.5, 0.0),
        (hx - rr,  hy - rr,  0.0,           math.pi * 0.5),
        (-hx + rr, hy - rr,  math.pi * 0.5, math.pi),
        (-hx + rr, -hy + rr, math.pi,       1.5 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for i in range(corner_segs + 1):
            a = a0 + (a1 - a0) * (i / corner_segs)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def chamfer_rect_pts(wx: float, wy: float, c: float) -> list[tuple[float, float]]:
    hx, hy = wx * 0.5, wy * 0.5
    cc = min(c, hx * 0.85, hy * 0.85)
    return [
        (-hx + cc, -hy), (hx - cc, -hy), (hx, -hy + cc), (hx, hy - cc),
        (hx - cc, hy), (-hx + cc, hy), (-hx, hy - cc), (-hx, -hy + cc),
    ]


def airfoil_pts(length_x: float, thick_y: float, n_segs: int = 48) -> list[tuple[float, float]]:
    """High-res CCW 2D sleek aerodynamic airfoil/teardrop blade profile."""
    pts: list[tuple[float, float]] = []
    a = length_x * 0.5
    b = thick_y * 0.5
    for i in range(n_segs):
        th = 2.0 * math.pi * i / n_segs
        ct = math.cos(th)
        st = math.sin(th)
        taper = 1.0 - 0.34 * max(0.0, ct) ** 1.35
        pts.append((ct * a, st * b * taper))
    return pts


class MegaBuilder:
    """Monumental hard-surface & sculptural loft builder for Megacity v5 (`megacity_v5_kit.py`)."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = MC5_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "mc5_pearl_shell",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.8,
        mat: str = "mc5_pearl_shell",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            self.extrude_poly(chamfer_rect_pts(sx, sy, cut), sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            self.extrude_poly(chamfer_rect_pts(sx, sz, cut), sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            self.extrude_poly(chamfer_rect_pts(sy, sz, cut), sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Z",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mc5_pearl_shell",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        n = len(pts_2d)
        if n < 3 or depth <= 1e-4:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % n][1] - pts_2d[(i + 1) % n][0] * pts_2d[i][1] for i in range(n))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
            return m @ Vector((d, a, b))

        v0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in pts]
        v1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in pts]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0)) if axis != "Y" else v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1 if axis != "Y" else list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                if axis != "Y":
                    faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
                else:
                    faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_sections(
        self,
        rings: list[list[tuple[float, float, float]]],
        mat: str = "mc5_pearl_shell",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if len(rings) < 2 or len(rings[0]) < 3:
            return
        n = len(rings[0])
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        vrings = [[bm.verts.new(m @ Vector(p)) for p in ring] for ring in rings]
        faces = []
        for k in range(len(vrings) - 1):
            r0, r1 = vrings[k], vrings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_bottom:
            try:
                faces.append(bm.faces.new(list(reversed(vrings[0]))))
            except ValueError:
                pass
        if cap_top:
            try:
                faces.append(bm.faces.new(vrings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_xy_layers(
        self,
        layers: list[tuple[float, list[tuple[float, float]]]],
        mat: str = "mc5_pearl_shell",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        rings = [[(x, y, z) for (x, y) in pts] for (z, pts) in layers]
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_bottom, cap_top=cap_top, center=center, rot=rot)

    def tapered_box(
        self,
        z0: float,
        z1: float,
        w0: tuple[float, float],
        w1: tuple[float, float],
        cut0: float = 0.0,
        cut1: float = 0.0,
        off0: tuple[float, float] = (0.0, 0.0),
        off1: tuple[float, float] = (0.0, 0.0),
        mat: str = "mc5_pearl_shell",
        bucket: str = "mega",
    ) -> None:
        if cut0 > 1e-4 or cut1 > 1e-4:
            p0 = [(x + off0[0], y + off0[1]) for x, y in chamfer_rect_pts(w0[0], w0[1], max(0.05, cut0))]
            p1 = [(x + off1[0], y + off1[1]) for x, y in chamfer_rect_pts(w1[0], w1[1], max(0.05, cut1))]
        else:
            hx0, hy0 = w0[0] * 0.5, w0[1] * 0.5
            hx1, hy1 = w1[0] * 0.5, w1[1] * 0.5
            p0 = [(-hx0 + off0[0], -hy0 + off0[1]), (hx0 + off0[0], -hy0 + off0[1]),
                  (hx0 + off0[0],  hy0 + off0[1]), (-hx0 + off0[0],  hy0 + off0[1])]
            p1 = [(-hx1 + off1[0], -hy1 + off1[1]), (hx1 + off1[0], -hy1 + off1[1]),
                  (hx1 + off1[0],  hy1 + off1[1]), (-hx1 + off1[0],  hy1 + off1[1])]
        self.loft_xy_layers([(z0, p0), (z1, p1)], mat=mat, bucket=bucket)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "mc5_gunmetal_seam",
        segs: int = 28,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        rt = radius if r_top is None else max(1e-4, r_top)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=rt, depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "mc5_pearl_shell",
        segs: int = 44,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-4:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        hz = height * 0.5
        ob, ot, ib, it = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  +hz))))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for quad in (
                (ob[i], ob[j], ot[j], ot[i]),
                (ib[j], ib[i], it[i], it[j]),
                (ot[i], ot[j], it[j], it[i]),
                (ib[i], ib[j], ob[j], ob[i]),
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "mc5_gunmetal_seam",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0)))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "mc5_gunmetal_seam",
        segs: int = 16,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "mc5_pearl_shell",
        u_segs: int = 36,
        v_segs: int = 20,
        bucket: str = "smooth",
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sweep_rib(
        self,
        pts: list[tuple[float, float, float]],
        width: float,
        depth: float,
        mat: str = "mc5_pearl_shell",
        bucket: str = "shell",
        axis_ref: tuple[float, float, float] = (0.0, 1.0, 0.0),
    ) -> None:
        if len(pts) < 2:
            return
        vs = [Vector(p) for p in pts]
        ref = Vector(axis_ref).normalized()
        rings: list[list[tuple[float, float, float]]] = []
        hw, hd = width * 0.5, depth * 0.5
        for i, p in enumerate(vs):
            if i == 0:
                tang = (vs[1] - vs[0]).normalized()
            elif i == len(vs) - 1:
                tang = (vs[-1] - vs[-2]).normalized()
            else:
                tang = (vs[i + 1] - vs[i - 1]).normalized()
            side = ref.cross(tang)
            if side.length < 1e-4:
                side = Vector((1.0, 0.0, 0.0)).cross(tang)
            side.normalize()
            up = tang.cross(side).normalized()
            c = min(hw, hd) * 0.28
            ring = [
                tuple(p - side * (hw - c) - up * hd),
                tuple(p + side * (hw - c) - up * hd),
                tuple(p + side * hw       - up * (hd - c)),
                tuple(p + side * hw       + up * (hd - c)),
                tuple(p + side * (hw - c) + up * hd),
                tuple(p - side * (hw - c) + up * hd),
                tuple(p - side * hw       + up * (hd - c)),
                tuple(p - side * hw       - up * (hd - c)),
            ]
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=True, cap_top=True)

    # -- Concentrated 20% Focal Mechanical & Technical Crown Helpers --

    def louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.85,
        n_blades: int = 8,
        facing: str = "-Y",
        mat: str = "mc5_gunmetal_seam",
        frame_mat: str = "mc5_obsidian_armor",
    ) -> None:
        """Crisp multi-blade recessed industrial intake louver bank (for mechanical canyons & roof wells!)."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, depth * 0.25, 0.0), (width, depth * 0.5, height), frame_mat, bucket="frame")
        for sx in (-width * 0.48, width * 0.48):
            self.box((sx, 0.0, 0.0), (max(0.18, width * 0.05), depth, height), frame_mat, bucket="detail")
        for i in range(n_blades):
            t = (i + 0.5) / n_blades - 0.5
            bz = t * height * 0.88
            self.box((0.0, -depth * 0.16, bz), (width * 0.90, depth * 0.62, max(0.08, height / (n_blades * 3.1))),
                     mat, bucket="detail", rot=(math.radians(24.0), 0.0, 0.0))
        self.pop_xform()

    def rooftop_mech_well(
        self,
        center: tuple[float, float, float],
        wx: float,
        wy: float,
        z_floor: float,
        *,
        radome: bool = True,
        n_coolers: int = 4,
    ) -> None:
        """Dense aerospace rooftop mechanical tray (tucked strictly INSIDE recessed roof parapets!)."""
        cx, cy, _ = center
        self.push_xform(Matrix.Translation(Vector((cx, cy, z_floor))))
        # Twin parallel HVAC heat-exchanger / condenser banks with cooling fans & manifolds
        for i in range(n_coolers):
            fx = -wx * 0.34 + (wx * 0.68) * (i / max(1, n_coolers - 1))
            fy = -wy * 0.16
            cw = min(wx * 0.19, 6.2)
            cd = min(wy * 0.36, 5.2)
            ch = min(3.4, cw * 0.58)
            self.chamfer_box((fx, fy, ch * 0.5), (cw, cd, ch), cut=0.25, mat="mc5_gunmetal_seam", bucket="frame")
            self.ring((fx, fy, ch + 0.28), min(cw, cd) * 0.36, min(cw, cd) * 0.24, 0.55, "mc5_pearl_shell", segs=24, bucket="detail")
            self.cylinder((fx, fy, ch + 0.18), min(cw, cd) * 0.10, 0.45, "mc5_obsidian_armor", segs=14, bucket="smooth")
            for bi in range(4):
                ba = bi * math.pi * 0.5
                self.box((fx + math.cos(ba) * min(cw, cd) * 0.16, fy + math.sin(ba) * min(cw, cd) * 0.16, ch + 0.18),
                         (min(cw, cd) * 0.24, 0.16, 0.08), "mc5_gunmetal_seam", bucket="detail", rot=(0.0, 0.0, ba))
        # Pressurized flanged header pipe manifold linking the coolers
        self.tube((-wx * 0.38, wy * 0.18, 1.4), (wx * 0.38, wy * 0.18, 1.4), 0.42, "mc5_pearl_shell", segs=16, bucket="smooth")
        self.tube((-wx * 0.38, wy * 0.26, 0.95), (wx * 0.38, wy * 0.26, 0.95), 0.28, "mc5_brushed_gold", segs=14, bucket="smooth")
        for fi in range(6):
            fx = -wx * 0.35 + (wx * 0.70) * (fi / 5.0)
            self.ring((fx, wy * 0.18, 1.4), 0.62, 0.40, 0.26, "mc5_obsidian_armor", segs=16, bucket="detail", rot=(0.0, math.pi * 0.5, 0.0))
        if radome:
            rx = wx * 0.28
            ry = wy * 0.22
            rr = min(wx * 0.13, wy * 0.22, 3.6)
            self.cylinder((rx, ry, rr * 0.45), rr * 0.72, rr * 0.9, "mc5_obsidian_armor", segs=20, bucket="smooth", r_top=rr * 0.55)
            self.sphere((rx, ry, rr * 1.15), rr * 0.85, "mc5_pearl_shell", u_segs=28, v_segs=16, bucket="smooth")
            self.ring((rx, ry, rr * 0.85), rr * 0.90, rr * 0.74, 0.32, "mc5_brushed_gold", segs=24, bucket="detail")
        self.pop_xform()

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float,
        width: float,
        n_bays: int = 8,
        chord_r: float = 0.28,
        mat: str = "mc5_gunmetal_seam",
    ) -> None:
        """Crisp 3D structural Warren space-truss girder between p0 and p1 (under-deck / skybridge / canyon detail!)."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-3:
            return
        u = axis.normalized()
        side = u.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-3:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        up = side.cross(u).normalized()

        hw, hh = width * 0.5, height * 0.5
        # 4 main longitudinal chords
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sy * hw) + up * (sz * hh)
                self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, mat, segs=10, bucket="smooth")
        # Diagonal Warren webs & verticals on both side trusses + bottom cross ties
        for i in range(n_bays):
            t0 = i / n_bays
            t1 = (i + 1) / n_bays
            c0 = v0.lerp(v1, t0)
            c1 = v0.lerp(v1, t1)
            for sy in (-1.0, 1.0):
                s_off = side * (sy * hw)
                p_b0 = c0 + s_off - up * hh
                p_t0 = c0 + s_off + up * hh
                p_b1 = c1 + s_off - up * hh
                p_t1 = c1 + s_off + up * hh
                self.tube(tuple(p_b0), tuple(p_t0), chord_r * 0.68, mat, segs=8, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(p_b0), tuple(p_t1), chord_r * 0.72, mat, segs=8, bucket="smooth")
                else:
                    self.tube(tuple(p_t0), tuple(p_b1), chord_r * 0.72, mat, segs=8, bucket="smooth")
            self.tube(tuple(c0 - side * hw - up * hh), tuple(c0 + side * hw - up * hh), chord_r * 0.65, mat, segs=8, bucket="smooth")

    def pad_deck_quad(
        self,
        center: tuple[float, float, float],
        size: float,
        mat: str = "mc5_pad_deck",
    ) -> None:
        cx, cy, cz = center
        hs = size * 0.5
        pts = [
            tuple(self.xform @ Vector((cx - hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy + hs, cz))),
            tuple(self.xform @ Vector((cx - hs, cy + hs, cz))),
        ]
        self.uv_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "ui",
        region: str = "flight_departures",
        facing: str = "-Y",
    ) -> None:
        cx, cy, cz = center
        hw, hh = width * 0.5, height * 0.5
        if facing == "-Y":
            local_pts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
        elif facing == "+Y":
            local_pts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
        elif facing == "+X":
            local_pts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
        else:
            local_pts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]
        pts = [tuple(self.xform @ Vector(p)) for p in local_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "mc5_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "mc5_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    def comms_spire(
        self,
        base: tuple[float, float, float],
        height: float,
        r_base: float = 0.85,
        mat: str = "mc5_pearl_shell",
        beacon: bool = True,
    ) -> None:
        bx, by, bz = base
        self.cylinder((bx, by, bz + height * 0.14), r_base, height * 0.28, mat, segs=20, bucket="smooth", r_top=r_base * 0.62)
        self.cylinder((bx, by, bz + height * 0.48), r_base * 0.56, height * 0.42, "mc5_gunmetal_seam", segs=18, bucket="smooth", r_top=r_base * 0.28)
        self.cylinder((bx, by, bz + height * 0.84), r_base * 0.24, height * 0.32, "mc5_pearl_shell", segs=14, bucket="smooth", r_top=r_base * 0.07)
        for frac, rad in ((0.28, r_base * 0.95), (0.48, r_base * 0.72), (0.66, r_base * 0.52), (0.82, r_base * 0.34)):
            self.ring((bx, by, bz + height * frac), rad, rad * 0.62, max(0.35, height * 0.018), "mc5_gunmetal_seam", segs=20, bucket="detail")
        for frac, span in ((0.38, r_base * 3.4), (0.58, r_base * 2.5), (0.74, r_base * 1.8)):
            z = bz + height * frac
            self.box((bx, by, z), (span, r_base * 0.24, r_base * 0.24), "mc5_gunmetal_seam", bucket="detail")
            self.box((bx, by, z), (r_base * 0.24, span * 0.72, r_base * 0.24), "mc5_gunmetal_seam", bucket="detail")
        if beacon:
            self.sphere((bx, by, bz + height + r_base * 0.35), max(0.35, r_base * 0.42), "mc5_emi_beacon", u_segs=14, v_segs=10, bucket="raw")

    # -- Finalization (Safe Blender 5.2.1 Material Slot Compaction + Weighted Normals!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in MC5_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MEGA_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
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

        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.10, co.y * 0.10)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.10, co.z * 0.10)
                else:
                    lp[uv_layer].uv = (co.x * 0.10, co.z * 0.10)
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

    def _build_uv_quads_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.uv_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = MC5_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in MC5_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(mats)
        if uv_obj is not None:
            objs.append(uv_obj)
        self.uv_quads.clear()

        if not objs:
            raise RuntimeError(f"MegaBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # SAFE Blender 5.2.1 material slot compaction (save -> clear -> rebuild -> remap!)
        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used = sorted(set(orig_idx))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [MC5_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh["mc5_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# THE 12 MONUMENTAL & MID-SCALE UNIFIED SCULPTURAL CITY MODULES
# ===========================================================================

# 1. `mc5_obsidian_ziggurat_460m` — Colossal 190m x 190m x 460m Lorville/Blade Runner Mega-Pyramid!
def build_mc5_obsidian_ziggurat_460m(b: MegaBuilder) -> None:
    """Colossal 190m x 190m x 460m battered dark-obsidian & gold Corporate Mega-Ziggurat."""
    # Deep foundation plinth descending to Z=-28m
    b.tapered_box(-28.0, 26.0, (206.0, 206.0), (188.0, 188.0), cut0=24.0, cut1=22.0, mat="mc5_concrete_dark", bucket="mega")

    # THREE colossal unbroken battered obsidian carapace tiers (100-130m unbroken sloped planes!)
    tiers = [
        (26.0,  156.0, 184.0, 134.0, 22.0, 16.0),
        (164.0, 294.0, 126.0,  86.0, 15.0, 11.0),
        (302.0, 404.0,  78.0,  50.0, 10.0,  7.0),
    ]
    for idx, (z0, z1, w0, w1, c0, c1) in enumerate(tiers):
        if idx > 0:
            b.tapered_box(z0 - 8.5, z0 + 1.0, (w0 * 0.94, w0 * 0.94), (w0 * 0.96, w0 * 0.96),
                          cut0=c0 * 0.85, cut1=c0 * 0.85, mat="mc5_gunmetal_seam", bucket="shell")
            b.tapered_box(z0 - 2.2, z0 + 0.6, (w0 * 0.99, w0 * 0.99), (w0 * 1.00, w0 * 1.00),
                          cut0=c0, cut1=c0, mat="mc5_pearl_shell", bucket="frame")
            b.tapered_box(z0 - 5.0, z0 - 3.4, (w0 * 0.965, w0 * 0.965), (w0 * 0.965, w0 * 0.965),
                          cut0=c0 * 0.9, cut1=c0 * 0.9, mat="mc5_emi_cyan", bucket="raw")
            # Concentrated 20% mechanical intake louvers tucked cleanly inside the shadowed expansion gap!
            for rot_i in range(4):
                b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
                for lx in (-w0 * 0.24, w0 * 0.24):
                    b.louver_bank((lx, -w0 * 0.475, z0 - 4.2), w0 * 0.22, 5.4, depth=1.6, n_blades=6, facing="-Y")
                b.pop_xform()

        # Giant unbroken sloped deep-slate steel carapace shell (80% bold visual rest!)
        b.tapered_box(z0, z1, (w0, w0), (w1, w1), cut0=c0, cut1=c1, mat="mc5_obsidian_armor", bucket="mega")

        for rot_i in range(4):
            b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
            # Twin colossal unbroken sloped steel-blue carapace flank shields flanking the recessed central canyon
            for sx in (-1.0, 1.0):
                b.tapered_box(
                    z0 + 4.0, z1 - 4.0,
                    (w0 * 0.30, 8.0), (w1 * 0.30, 6.5),
                    cut0=2.2, cut1=1.6,
                    off0=(sx * w0 * 0.24, -w0 * 0.49),
                    off1=(sx * w1 * 0.24, -w1 * 0.49),
                    mat="mc5_steel_blue" if idx == 1 else "mc5_obsidian_armor", bucket="mega",
                )
            # Deep central recessed vertical mechanical canyon
            b.tapered_box(
                z0 + 2.0, z1 - 2.0,
                (w0 * 0.14, 5.5), (w1 * 0.14, 4.8),
                cut0=0.8, cut1=0.6,
                off0=(0.0, -w0 * 0.485), off1=(0.0, -w1 * 0.485),
                mat="mc5_gunmetal_seam", bucket="shell",
            )
            b.tapered_box(
                z0 + 5.0, z1 - 5.0,
                (w0 * 0.08, 2.2), (w1 * 0.08, 2.0),
                off0=(0.0, -w0 * 0.505), off1=(0.0, -w1 * 0.505),
                mat="mc5_glass_monolith", bucket="raw",
            )
            # Concentrated technical cross-braces & service catwalks tucked ONLY inside the central light canyon!
            for k in range(3):
                tk = (k + 0.5) / 3.0
                cz = z0 + (z1 - z0) * tk
                cw = w0 + (w1 - w0) * tk
                b.louver_bank((0.0, -cw * 0.515, cz), cw * 0.085, 5.5, depth=1.4, n_blades=5, facing="-Y")
                b.chamfer_box((0.0, -cw * 0.525, cz - 3.6), (cw * 0.12, 2.4, 0.9), cut=0.25, mat="mc5_pearl_shell", bucket="frame")
            for lx in (-1.0, 1.0):
                b.tapered_box(
                    z0 + 6.0, z1 - 6.0,
                    (1.1, 1.4), (0.85, 1.2),
                    off0=(lx * w0 * 0.052, -w0 * 0.512),
                    off1=(lx * w1 * 0.052, -w1 * 0.512),
                    mat="mc5_emi_cyan", bucket="raw",
                )
            b.pop_xform()

    # 4 Colossal Flying Corner Buttress Fins (pearl-white spine tying cleanly to the unified civic language!)
    for ci in range(4):
        ang = ci * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.tapered_box(-12.0, 188.0, (24.0, 38.0), (16.0, 24.0), cut0=4.5, cut1=3.2,
                      off0=(0.0, -112.0), off1=(0.0, -78.0), mat="mc5_steel_blue", bucket="mega")
        b.tapered_box(188.0, 344.0, (14.5, 22.0), (7.5, 11.0), cut0=2.8, cut1=1.4,
                      off0=(0.0, -76.0), off1=(0.0, -45.0), mat="mc5_pearl_shell", bucket="mega")
        b.tapered_box(24.0, 336.0, (2.6, 2.8), (1.4, 1.9),
                      off0=(0.0, -125.0), off1=(0.0, -51.0), mat="mc5_pearl_shell", bucket="frame")
        for tz, dy_in, dy_out in ((95.0, -76.0, -96.0), (185.0, -58.0, -76.0), (275.0, -44.0, -56.0)):
            b.truss_span((0.0, dy_out, tz), (0.0, dy_in, tz + 6.0), height=4.2, width=5.0, n_bays=4, chord_r=0.38)
        b.pop_xform()

    # Crowned Executive Command Citadel (Z = 404..446m) — Pearl Crown Collar + Dark Glass + Twin Spires!
    b.tapered_box(404.0, 412.0, (54.0, 54.0), (58.0, 58.0), cut0=8.0, cut1=9.0, mat="mc5_pearl_shell", bucket="shell")
    b.tapered_box(412.0, 434.0, (46.0, 46.0), (42.0, 42.0), cut0=7.0, cut1=6.5, mat="mc5_glass_monolith", bucket="raw")
    for ci in range(4):
        ang = ci * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.tapered_box(410.0, 444.0, (14.0, 18.0), (10.0, 14.0), cut0=2.0, cut1=1.5,
                      off0=(0.0, -24.0), off1=(0.0, -21.0), mat="mc5_pearl_shell", bucket="shell")
        b.pop_xform()
    b.tapered_box(434.0, 446.0, (46.0, 46.0), (32.0, 32.0), cut0=7.0, cut1=5.0, mat="mc5_steel_blue", bucket="mega")
    b.tapered_box(433.0, 435.5, (48.0, 48.0), (48.0, 48.0), cut0=7.2, cut1=7.2, mat="mc5_emi_cyan", bucket="raw")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 22.0, 22.0, 446.0, radome=True, n_coolers=3)
    b.comms_spire((0.0, 0.0, 446.0), height=24.0, r_base=2.2, mat="mc5_obsidian_armor", beacon=True)
    b.comms_spire((-14.0, 10.0, 442.0), height=16.0, r_base=1.1, mat="mc5_gunmetal_seam", beacon=True)


# 2. `mc5_aero_wing_spire_380m` — Iconic Sweeping White Loop-Arch Mega-Tower (Aspire Grand / New Babbage!)
def build_mc5_aero_wing_spire_380m(b: MegaBuilder) -> None:
    """Sweeping 380m White Loop-Arch Mega-Tower directly inspired by New Babbage's Aspire Grand!"""
    # High-resolution smooth arrival plinth
    b.loft_xy_layers([
        (-24.0, rounded_rect_pts(144.0, 88.0, 18.0, 12)),
        (  0.0, rounded_rect_pts(138.0, 82.0, 16.0, 12)),
        ( 28.0, rounded_rect_pts(126.0, 72.0, 14.0, 12)),
        ( 46.0, rounded_rect_pts(114.0, 62.0, 12.0, 12)),
    ], mat="mc5_pearl_shell", bucket="smooth")

    # TWO COLOSSAL SMOOTH CURVED WHITE CARAPACE LEGS (16 vertical steps x high-res rounded corners!)
    n_steps = 16
    z_samples = [44.0 + (294.0 - 44.0) * (i / (n_steps - 1)) for i in range(n_steps)]
    for side in (-1.0, 1.0):
        outer_layers = []
        seam_layers = []
        glass_inner_layers = []
        for z in z_samples:
            t = (z - 44.0) / (294.0 - 44.0)
            cx = side * (39.5 - 8.5 * (t ** 1.25))
            wx = 34.0 - 6.0 * t
            wy = 58.0 - 11.0 * t
            pts = [(x + cx, y) for x, y in rounded_rect_pts(wx, wy, 7.5 - 1.5 * t, 10)]
            outer_layers.append((z, pts))
            seam_cx = side * (abs(cx) + 3.2)
            s_pts = [(x + seam_cx, y) for x, y in rounded_rect_pts(5.8, wy + 1.8, 1.2, 6)]
            seam_layers.append((z, s_pts))
            in_x = side * (abs(cx) - wx * 0.48)
            g_pts = [(x + in_x, y) for x, y in rounded_rect_pts(4.2, wy * 0.72, 1.2, 6)]
            glass_inner_layers.append((z, g_pts))

        b.loft_xy_layers(outer_layers, mat="mc5_pearl_shell", bucket="smooth")
        b.loft_xy_layers(seam_layers, mat="mc5_gunmetal_seam", bucket="smooth")
        b.loft_xy_layers(glass_inner_layers, mat="mc5_glass_monolith", bucket="raw")

        # Razor-sharp thin cyan light seams tucked inside the dark side channels
        for face_y in (-1.0, 1.0):
            b.beam((side * 42.5, face_y * 29.2, 52.0), (side * 34.0, face_y * 23.8, 286.0), 0.75, 0.75, "mc5_emi_cyan", bucket="raw")

        # Concentrated interior portal structural terrace fins + sky-gallery louvers facing inward ONLY!
        for pz in (82.0, 128.0, 174.0, 220.0, 260.0):
            t = (pz - 44.0) / 250.0
            in_x = side * ((39.5 - 8.5 * (t ** 1.25)) - (34.0 - 6.0 * t) * 0.50)
            wy = (58.0 - 11.0 * t) * 0.70
            b.chamfer_box((in_x, 0.0, pz), (4.2, wy, 2.2), cut=0.5, mat="mc5_pearl_shell", bucket="frame")
            b.louver_bank((in_x - side * 1.4, 0.0, pz - 4.2), wy * 0.55, 4.4, depth=1.2, n_blades=5,
                          facing=("-X" if side > 0 else "+X"))

    # Portal Floor Observation Bridge Plaza at Z = 46..54m + Under-Deck Truss Spine + Twin Skybridge Trusses!
    b.chamfer_box((0.0, 0.0, 48.0), (56.0, 48.0, 6.5), cut=6.0, mat="mc5_pearl_shell", bucket="shell")
    b.box((0.0, 0.0, 51.6), (44.0, 42.0, 0.9), "mc5_glass_monolith", bucket="raw")
    for ly in (-21.0, 21.0):
        b.box((0.0, ly, 50.8), (44.0, 0.8, 0.7), "mc5_emi_cyan", bucket="raw")
    for ty in (-14.0, 0.0, 14.0):
        b.truss_span((-24.0, ty, 43.2), (24.0, ty, 43.2), height=2.6, width=3.2, n_bays=10, chord_r=0.26)
    # Recessed rooftop/portal perimeter technical louvers tucked neatly into the base arrival plinth collar!
    for fy, fac in ((-1.0, "-Y"), (1.0, "+Y")):
        for lx in (-42.0, 0.0, 42.0):
            b.louver_bank((lx, fy * 37.5, 16.0), 22.0, 7.5, depth=1.4, n_blades=7, facing=fac)

    # COLOSSAL UNIFIED CURVED WHITE CROWN ARCH (Z = 286..356m)
    crown_layers = [
        (286.0, rounded_rect_pts(90.0, 47.0, 12.0, 12)),
        (304.0, rounded_rect_pts(87.0, 45.5, 12.0, 12)),
        (322.0, rounded_rect_pts(81.0, 42.5, 11.5, 12)),
        (340.0, rounded_rect_pts(73.0, 38.5, 10.8, 12)),
        (354.0, rounded_rect_pts(60.0, 33.0,  9.0, 12)),
    ]
    b.loft_xy_layers(crown_layers, mat="mc5_pearl_shell", bucket="smooth")

    # Recessed dark-slate V-scoop crown skylight deck + rooftop aerospace mechanical array!
    b.loft_xy_layers([
        (352.0, chamfer_rect_pts(48.0, 25.0, 6.0)),
        (357.5, chamfer_rect_pts(44.0, 22.0, 5.5)),
    ], mat="mc5_gunmetal_seam", bucket="shell")
    b.box((0.0, 0.0, 357.8), (36.0, 17.0, 0.8), "mc5_glass_monolith", bucket="raw")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 32.0, 14.0, 357.8, radome=True, n_coolers=3)

    # Iconic Glowing Circular Corporate Medallion Emblem on Upper Forehead (front & back!)
    for sy in (-1.0, 1.0):
        b.cylinder((0.0, sy * 21.8, 332.0), 6.2, 1.4, "mc5_gunmetal_seam", segs=36, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, sy * 22.4, 332.0), 5.6, 4.4, 0.7, "mc5_brushed_gold", segs=36, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((0.0, sy * 22.4, 332.0), 4.1, 0.5, "mc5_emi_cyan", segs=36, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        # Inner emblem geometric petals
        for pi in range(3):
            pa = pi * 2.0 * math.pi / 3.0
            b.cylinder((math.cos(pa) * 1.6, sy * 22.7, 332.0 + math.sin(pa) * 1.6), 1.05, 0.35, "mc5_pearl_shell",
                       segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((0.0, sy * 22.2, 316.0), (34.0, 0.8, 1.1), "mc5_gunmetal_seam", bucket="frame")

    # Twin Tall Asymmetric Comms Needle Spires reaching 388m!
    b.comms_spire(( 26.0, -2.0, 344.0), height=44.0, r_base=1.55, mat="mc5_pearl_shell", beacon=True)
    b.comms_spire((-26.0,  2.0, 344.0), height=28.0, r_base=1.15, mat="mc5_gunmetal_seam", beacon=True)


# 3. `mc5_civic_gate_arch_220m` — Monumental 180m-Span x 220m-Tall Triumphal Boulevard Arch!
def build_mc5_civic_gate_arch_220m(b: MegaBuilder) -> None:
    """Monumental 180m-span x 220m-tall battered brutalist/pearl triumphal Civic Transit Arch."""
    for sx in (-1.0, 1.0):
        px = sx * 68.0
        b.tapered_box(-26.0, 20.0, (48.0, 58.0), (42.0, 52.0), cut0=7.0, cut1=6.0,
                      off0=(px, 0.0), off1=(px, 0.0), mat="mc5_concrete_dark", bucket="mega")
        b.tapered_box(20.0, 168.0, (40.0, 50.0), (30.0, 38.0), cut0=6.0, cut1=5.0,
                      off0=(px, 0.0), off1=(px - sx * 6.0, 0.0), mat="mc5_pearl_shell", bucket="mega")
        b.tapered_box(16.0, 198.0, (14.0, 32.0), (9.0, 24.0), cut0=2.5, cut1=1.8,
                      off0=(px + sx * 22.0, 0.0), off1=(px + sx * 12.0, 0.0), mat="mc5_obsidian_armor", bucket="mega")
        # Ground-level Starport Hangar Bay portal + recessed mechanical service louvers inside pier canyon!
        b.box((px, -23.5, 9.0), (20.0, 5.0, 16.0), "mc5_gunmetal_seam", bucket="shell")
        b.box((px, -25.8, 17.5), (22.0, 2.2, 1.0), "mc5_emi_gold", bucket="raw")
        b.atlas_quad((px, -26.2, 21.5), 14.0, 4.8, atlas="signage", region="hangar_bay_01", facing="-Y")
        for fy in (-1.0, 1.0):
            b.beam((px, fy * 24.5, 28.0), (px - sx * 5.8, fy * 19.2, 162.0), 4.8, 2.4, "mc5_gunmetal_seam", bucket="shell")
            b.beam((px, fy * 25.4, 32.0), (px - sx * 5.8, fy * 20.0, 158.0), 0.75, 0.75, "mc5_emi_cyan", bucket="raw")
        for lz in (52.0, 96.0, 138.0):
            t = (lz - 20.0) / 148.0
            cx = px - sx * (6.0 * t)
            cy = -(25.0 - 6.0 * t)
            b.louver_bank((cx, cy - 0.6, lz), 4.8, 8.5, depth=1.2, n_blades=7, facing="-Y")

    # Seamless Sculpted Arch Haunch Fillets (flush continuous chamfered arch curves into piers & upper sky-beam!)
    for sx in (-1.0, 1.0):
        haunch_xz = [
            (sx * 54.0, 114.0),
            (sx * 54.0, 166.0),
            (sx * 20.0, 166.0),
            (sx * 32.0, 158.0),
            (sx * 44.0, 142.0),
            (sx * 51.0, 122.0),
        ]
        b.extrude_poly(haunch_xz, 36.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mc5_pearl_shell", bucket="mega")
        # Clean inner dark-slate soffit liner & subtle gold architectural trim following the arch fillet
        trim_xz = [
            (sx * 51.2, 122.0), (sx * 44.2, 142.0), (sx * 32.2, 158.0), (sx * 20.0, 165.8),
            (sx * 21.5, 163.5), (sx * 33.4, 156.2), (sx * 45.4, 140.4), (sx * 52.4, 121.0),
        ]
        b.extrude_poly(trim_xz, 37.2, axis="Y", center=(0.0, 0.0, 0.0), mat="mc5_steel_blue", bucket="frame")

    # Colossal Upper Triumphal Sky-Beam (Z = 162..204m)
    b.tapered_box(162.0, 204.0, (176.0, 42.0), (160.0, 36.0), cut0=8.0, cut1=7.0, mat="mc5_pearl_shell", bucket="mega")
    b.box((0.0, 0.0, 182.0), (116.0, 40.5, 16.0), "mc5_glass_monolith", bucket="raw")
    for mx in (-46.0, -23.0, 0.0, 23.0, 46.0):
        b.box((mx, 0.0, 182.0), (1.4, 41.4, 16.2), "mc5_gunmetal_seam", bucket="frame")
    for cz in (173.2, 190.8):
        b.chamfer_box((0.0, 0.0, cz), (124.0, 42.5, 2.2), cut=1.2, mat="mc5_brushed_gold", bucket="frame")
    b.box((0.0, 0.0, 161.6), (94.0, 8.0, 1.2), "mc5_emi_gold", bucket="raw")

    # Suspended Mid-Level Elevated Transit Deck at Z = 42m + Under-Deck Warren Space Truss!
    b.chamfer_box((0.0, 0.0, 42.0), (112.0, 20.0, 4.6), cut=1.4, mat="mc5_concrete_light", bucket="shell")
    b.truss_span((-52.0, 0.0, 37.8), (52.0, 0.0, 37.8), height=3.8, width=14.0, n_bays=12, chord_r=0.34)
    for sy in (-9.6, 9.6):
        b.box((0.0, sy, 44.6), (108.0, 0.9, 1.6), "mc5_gunmetal_seam", bucket="frame")
        b.box((0.0, sy * 1.03, 42.4), (108.0, 0.5, 0.55), "mc5_emi_cyan", bucket="raw")
    for hx in (-36.0, -18.0, 0.0, 18.0, 36.0):
        for hy in (-9.2, 9.2):
            b.tube((hx, hy, 44.5), (hx, hy * 1.35, 162.5), 0.38, "mc5_gunmetal_seam", segs=12, bucket="smooth")

    b.tapered_box(204.0, 214.0, (96.0, 26.0), (74.0, 20.0), cut0=5.0, cut1=4.0, mat="mc5_obsidian_armor", bucket="shell")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 58.0, 14.0, 214.0, radome=True, n_coolers=5)
    b.comms_spire((-62.0, 0.0, 204.0), height=22.0, r_base=1.1, mat="mc5_pearl_shell", beacon=True)
    b.comms_spire(( 62.0, 0.0, 204.0), height=22.0, r_base=1.1, mat="mc5_pearl_shell", beacon=True)


# 4. `mc5_monolith_slab_citadel_310m` — Aerodynamic Blue-Steel Airfoil Blade + Angled Twin-Slab Citadel!
def build_mc5_monolith_slab_citadel_310m(b: MegaBuilder) -> None:
    """310m Sleek Tapered Blue-Steel Airfoil Blade Tower + Paired Brutalist Slab Citadel."""
    b.loft_xy_layers([
        (-24.0, rounded_rect_pts(102.0, 74.0, 14.0, 10)),
        ( 18.0, rounded_rect_pts( 94.0, 66.0, 12.0, 10)),
    ], mat="mc5_concrete_dark", bucket="smooth")

    # PRIMARY HERO HULL: Smooth High-Res Tapered Blue-Steel Airfoil Blade (20 vertical rings x 48 airfoil segs!)
    blade_layers = []
    for i in range(20):
        t = i / 19.0
        z = 16.0 + t * 278.0
        lx = 48.0 * (1.0 - 0.42 * (t ** 1.35))
        wy = 34.0 * (1.0 - 0.34 * (t ** 1.25))
        shift_x = -18.0 - 6.0 * (t ** 1.5)
        pts = [(x + shift_x, y) for x, y in airfoil_pts(lx, wy, 48)]
        blade_layers.append((z, pts))
    b.loft_xy_layers(blade_layers, mat="mc5_steel_blue", bucket="smooth")

    # Ultra-fine subtle aerodynamic structural collar rings (14 delicate sleek rings echoing New Babbage blade!)
    for i in range(1, 15):
        t = i / 15.5
        z = 16.0 + t * 278.0
        lx = 48.0 * (1.0 - 0.42 * (t ** 1.35)) + 0.75
        wy = 34.0 * (1.0 - 0.34 * (t ** 1.25)) + 0.75
        shift_x = -18.0 - 6.0 * (t ** 1.5)
        pts = [(x + shift_x, y) for x, y in airfoil_pts(lx, wy, 48)]
        b.loft_xy_layers([(z - 0.45, pts), (z + 0.45, pts)], mat="mc5_gunmetal_seam", bucket="smooth")

    b.tapered_box(34.0, 272.0, (10.0, 4.0), (5.5, 3.0),
                  off0=(-18.0, -16.8), off1=(-23.0, -11.4), mat="mc5_glass_monolith", bucket="raw")
    # Rounded sensor dome cap + SIGNATURE CANTILEVERED TOP SENSOR SPAR + Lattice Boom!
    b.sphere((-24.0, 0.0, 293.0), (12.5, 10.5, 11.5), "mc5_steel_blue", u_segs=36, v_segs=20, bucket="smooth")
    b.ring((-24.0, 0.0, 293.0), 13.0, 11.4, 1.4, "mc5_gunmetal_seam", segs=36, bucket="smooth")
    b.beam((-14.0, 0.0, 282.0), (14.0, 0.0, 278.0), 2.8, 3.2, "mc5_gunmetal_seam", bucket="frame")
    b.truss_span((-12.0, 0.0, 280.0), (16.0, 0.0, 277.5), height=2.2, width=2.4, n_bays=7, chord_r=0.20)
    b.beam((10.0, 0.0, 278.5), (25.0, 0.0, 277.0), 0.9, 0.9, "mc5_pearl_shell", bucket="detail")
    b.sphere((25.2, 0.0, 277.0), 0.55, "mc5_emi_beacon", u_segs=14, v_segs=10, bucket="raw")

    # SECONDARY PAIRED HULL: Clean Angled Obsidian Monolith Slab (Z = 16..244m)
    b.tapered_box(16.0, 244.0, (34.0, 46.0), (26.0, 36.0), cut0=5.5, cut1=4.5,
                  off0=(26.0, 4.0), off1=(24.0, 4.0), mat="mc5_obsidian_armor", bucket="mega")
    b.tapered_box(30.0, 224.0, (18.0, 47.2), (14.0, 37.2),
                  off0=(26.0, 4.0), off1=(24.0, 4.0), mat="mc5_glass_monolith", bucket="raw")
    b.beam((41.8, -12.0, 26.0), (36.2, -9.5, 236.0), 0.7, 0.7, "mc5_emi_violet", bucket="raw")
    b.rooftop_mech_well((24.0, 4.0, 0.0), 18.0, 22.0, 244.0, radome=True, n_coolers=3)
    b.comms_spire((24.0, 4.0, 244.0), height=32.0, r_base=1.25, mat="mc5_gunmetal_seam", beacon=True)

    # TWO Monumental Enclosed Glass-and-Pearl Skybridges with Underslung Warren Trusses!
    for sz in (112.0, 188.0):
        b.chamfer_box((4.0, 2.0, sz), (42.0, 12.0, 8.8), cut=1.8, mat="mc5_pearl_shell", bucket="shell")
        b.box((4.0, 2.0, sz), (34.0, 12.4, 4.6), "mc5_glass_monolith", bucket="raw")
        b.box((4.0, -4.4, sz - 4.4), (34.0, 0.6, 0.55), "mc5_emi_cyan", bucket="raw")
        b.truss_span((-14.0, 2.0, sz - 6.2), (20.0, 2.0, sz - 6.2), height=2.6, width=8.0, n_bays=7, chord_r=0.25)


# 5. `mc5_cantilever_skyport_deck_180m` — Sweeping 180m Tapered Harbor/Cliff Skyport w/ 3 Octagonal Pads!
def build_mc5_cantilever_skyport_deck_180m(b: MegaBuilder) -> None:
    """Sweeping 180m tapered skyport promenade with 3 colossal cantilevered octagonal flight-deck fingers."""
    b.tapered_box(-6.5, 0.0, (172.0, 40.0), (182.0, 48.0), cut0=8.0, cut1=10.0,
                  off0=(0.0, 18.0), off1=(0.0, 18.0), mat="mc5_concrete_light", bucket="mega")
    b.chamfer_box((0.0, -5.8, -1.6), (180.0, 3.2, 3.2), cut=0.8, mat="mc5_pearl_shell", bucket="shell", axis="X")
    b.box((0.0, -7.5, -0.8), (176.0, 0.45, 0.45), "mc5_emi_cyan", bucket="raw")

    # Under-deck continuous space-truss spine tying the 180m harbor promenade together!
    b.truss_span((-82.0, 4.0, -8.8), (82.0, 4.0, -8.8), height=4.4, width=10.0, n_bays=18, chord_r=0.36)

    pad_xs = (-62.0, 0.0, 62.0)
    for idx, px in enumerate(pad_xs):
        reach = 36.0 if idx == 1 else 30.0
        pad_sz = 34.0 if idx == 1 else 30.0
        pad_y = -reach

        b.tapered_box(-5.0, -0.05, (14.0, reach), (18.0, reach + 4.0), cut0=2.0, cut1=2.2,
                      off0=(px, -reach * 0.5 + 4.0), off1=(px, -reach * 0.5 + 4.0),
                      mat="mc5_concrete_dark", bucket="shell")
        b.tapered_box(-5.5, -0.04, (pad_sz * 0.78, pad_sz * 0.78), (pad_sz + 4.0, pad_sz + 4.0),
                      cut0=pad_sz * 0.22, cut1=(pad_sz + 4.0) * 0.25,
                      off0=(px, pad_y), off1=(px, pad_y), mat="mc5_gunmetal_seam", bucket="mega")
        # Raised pearl-white protective coaming, exhaust blast louvers & approach beacons!
        for rot_i in range(4):
            a = rot_i * math.pi * 0.5
            b.push_xform(Matrix.Translation(Vector((px, pad_y, 0.0))) @ Matrix.Rotation(a, 4, "Z"))
            b.chamfer_box((0.0, -(pad_sz * 0.5 + 1.2), 0.25), (pad_sz * 0.48, 1.8, 0.85), cut=0.25,
                          mat="mc5_pearl_shell", bucket="frame", axis="X")
            b.box((0.0, -(pad_sz * 0.5 + 0.15), 0.35), (pad_sz * 0.36, 0.32, 0.28),
                  "mc5_emi_gold" if idx == 1 else "mc5_emi_cyan", bucket="raw")
            # Recessed perimeter blast-deflector louvers & mooring bollards
            b.louver_bank((0.0, -(pad_sz * 0.5 + 1.4), -2.2), pad_sz * 0.36, 2.2, depth=1.0, n_blades=4, facing="-Y")
            b.cylinder((pad_sz * 0.28, -(pad_sz * 0.5 + 1.1), 0.75), 0.36, 0.75, "mc5_obsidian_armor", segs=14, bucket="smooth")
            b.pop_xform()

        # REAL 0..1 UV-mapped Sci-Fi Pad Deck surface (octagonal reticle, ZERO helicopter 'H'!)
        b.pad_deck_quad((px, pad_y, 0.02), pad_sz - 1.2, mat="mc5_pad_deck")

        # Giant V-Buttress Pier + Under-Pad Structural Truss Bracing descending to Z = -34m!
        b.tapered_box(-34.0, -5.0, (14.0, 18.0), (10.0, 14.0), cut0=2.8, cut1=2.0,
                      off0=(px, pad_y + 12.0), off1=(px, pad_y + 2.0), mat="mc5_concrete_dark", bucket="mega")
        b.beam((px, pad_y + 16.0, -24.0), (px, pad_y - 8.0, -4.5), 5.5, 5.5, "mc5_pearl_shell", bucket="mega")
        b.truss_span((px, pad_y + 14.0, -14.0), (px, pad_y - 10.0, -4.5), height=3.2, width=7.0, n_bays=5, chord_r=0.30)

    for sx in (-84.0, 84.0):
        b.tapered_box(-34.0, 0.0, (18.0, 26.0), (14.0, 22.0), cut0=3.0, cut1=2.4,
                      off0=(sx, 16.0), off1=(sx, 16.0), mat="mc5_concrete_dark", bucket="mega")
        b.tapered_box(0.0, 16.0, (12.0, 16.0), (8.0, 11.0), cut0=2.0, cut1=1.5,
                      off0=(sx, 28.0), off1=(sx, 28.0), mat="mc5_pearl_shell", bucket="shell")
        b.comms_spire((sx, 28.0, 16.0), height=18.0, r_base=0.75, mat="mc5_gunmetal_seam", beacon=True)


# 6. `mc5_arcology_dome_plaza_96m` — Grand 96m Ribbed Translucent Bio-Dome in Curved Amphitheater Plinth!
def build_mc5_arcology_dome_plaza_96m(b: MegaBuilder) -> None:
    """Grand 96m-diameter ribbed clear-glass & pearl-ceramic civic bio-dome (New Babbage Commons!)."""
    b.cylinder((0.0, 0.0, -9.0), 54.0, 18.0, "mc5_concrete_dark", segs=64, bucket="smooth", r_top=51.0)
    b.cylinder((0.0, 0.0, 2.0), 49.0, 4.0, "mc5_concrete_light", segs=64, bucket="smooth", r_top=47.0)
    b.cylinder((0.0, 0.0, 5.6), 45.0, 3.2, "mc5_pearl_shell", segs=64, bucket="smooth", r_top=43.5)
    b.ring((0.0, 0.0, 7.6), 44.2, 39.2, 2.2, "mc5_pearl_shell", segs=64, bucket="smooth")
    b.ring((0.0, 0.0, 6.4), 44.6, 43.8, 0.65, "mc5_emi_gold", segs=64, bucket="raw")

    # Grand Monumental Arrival Portal Canopy cutting cleanly into South (-Y) rim!
    b.tapered_box(0.0, 15.0, (28.0, 18.0), (22.0, 14.0), cut0=4.0, cut1=3.2,
                  off0=(0.0, -44.0), off1=(0.0, -40.0), mat="mc5_pearl_shell", bucket="mega")
    b.box((0.0, -48.5, 6.2), (16.0, 6.0, 11.0), "mc5_glass_clear", bucket="raw")
    b.chamfer_box((0.0, -48.2, 12.6), (22.0, 6.5, 1.4), cut=0.6, mat="mc5_brushed_gold", bucket="frame")
    b.atlas_quad((0.0, -51.6, 13.8), 11.0, 3.8, atlas="signage", region="hydro_dome_a", facing="-Y")

    # Smooth High-Res Translucent Bio-Dome Glass Shell
    dome_r = 40.5
    dome_h = 34.0
    n_lat = 16
    n_lon = 56
    glass_rings = []
    for il in range(n_lat):
        phi = (math.pi * 0.47) * (il / (n_lat - 1))
        r = dome_r * math.cos(phi)
        z = 7.5 + dome_h * math.sin(phi)
        glass_rings.append([(math.cos(2.0 * math.pi * j / n_lon) * r, math.sin(2.0 * math.pi * j / n_lon) * r, z) for j in range(n_lon)])
    b.loft_sections(glass_rings, mat="mc5_glass_clear", bucket="raw", cap_bottom=False, cap_top=True)

    # 20 Sweeping Sculptural Pearl-White Meridian Mega-Ribs + Secondary Diagrid Tension Cross-Struts!
    n_ribs = 20
    for ri in range(n_ribs):
        ang = 2.0 * math.pi * ri / n_ribs
        ang_next = 2.0 * math.pi * (ri + 1) / n_ribs
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for k in range(14):
            phi = (math.pi * 0.455) * (k / 13.0)
            rr = (dome_r + 0.55) * math.cos(phi)
            zz = 7.2 + (dome_h + 0.55) * math.sin(phi)
            pts.append((ca * rr, sa * rr, zz))
        b.sweep_rib(pts, width=1.40, depth=1.60, mat="mc5_pearl_shell", bucket="shell", axis_ref=(-sa, ca, 0.0))

        # Sculptural diagrid bracing struts tying adjacent meridian ribs cleanly at 3 altitude rings!
        for phi0, phi1 in ((0.18, 0.48), (0.48, 0.80), (0.80, 1.12)):
            r0, z0 = (dome_r + 0.25) * math.cos(phi0), 7.5 + (dome_h + 0.25) * math.sin(phi0)
            r1, z1 = (dome_r + 0.25) * math.cos(phi1), 7.5 + (dome_h + 0.25) * math.sin(phi1)
            b.tube((math.cos(ang) * r0, math.sin(ang) * r0, z0),
                   (math.cos(ang_next) * r1, math.sin(ang_next) * r1, z1), 0.24, "mc5_gunmetal_seam", segs=8, bucket="smooth")
            b.tube((math.cos(ang_next) * r0, math.sin(ang_next) * r0, z0),
                   (math.cos(ang) * r1, math.sin(ang) * r1, z1), 0.24, "mc5_gunmetal_seam", segs=8, bucket="smooth")

    # 3 Bold Horizontal Compression Rings + Brushed-Gold Apex Oculus Crown!
    for phi, rw, mat_r in ((0.22, 1.4, "mc5_pearl_shell"), (0.58, 1.15, "mc5_gunmetal_seam"), (0.98, 1.35, "mc5_brushed_gold")):
        r = (dome_r + 0.45) * math.cos(phi)
        z = 7.5 + (dome_h + 0.45) * math.sin(phi)
        b.ring((0.0, 0.0, z), r + 0.6, r - 0.6, rw, mat_r, segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 41.8), 9.6, 5.2, 2.2, "mc5_pearl_shell", segs=44, bucket="smooth")
    b.ring((0.0, 0.0, 42.4), 5.6, 4.4, 0.9, "mc5_brushed_gold", segs=44, bucket="detail")
    b.ring((0.0, 0.0, 40.9), 8.2, 7.6, 0.55, "mc5_emi_gold", segs=44, bucket="raw")

    # Interior Sculpted Civic Park Mezzanine Rings & Central Spire Pavilion visible through the clear glass!
    b.cylinder((0.0, 0.0, 7.8), 38.0, 0.8, "mc5_dark_marble", segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 14.5), 32.0, 22.0, 1.8, "mc5_pearl_shell", segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 14.0), 22.2, 21.6, 0.55, "mc5_emi_gold", segs=56, bucket="raw")
    for ci in range(12):
        ca = 2.0 * math.pi * ci / 12.0
        b.cylinder((math.cos(ca) * 26.5, math.sin(ca) * 26.5, 11.2), 0.72, 6.8, "mc5_pearl_shell", segs=16, bucket="smooth")
    # Sweeping perimeter promenade colonnade lighting pylons & curved benches around the 96m plaza!
    for bi in range(24):
        ang = 2.0 * math.pi * bi / 24.0
        # Keep South arrival portal clear
        if abs(ang - 1.5 * math.pi) < 0.34:
            continue
        ca, sa = math.cos(ang), math.sin(ang)
        b.chamfer_box((ca * 46.8, sa * 46.8, 5.1), (0.85, 0.85, 2.2), cut=0.18, mat="mc5_obsidian_armor", bucket="detail",
                      rot=(0.0, 0.0, ang))
        b.box((ca * 46.8, sa * 46.8, 6.25), (0.55, 0.55, 0.22), "mc5_emi_cyan", bucket="raw", rot=(0.0, 0.0, ang))
        b.chamfer_box((ca * 44.2, sa * 44.2, 4.55), (0.95, 3.6, 0.55), cut=0.10, mat="mc5_pearl_shell", bucket="detail",
                      rot=(0.0, 0.0, ang))
    b.cylinder((0.0, 0.0, 15.0), 6.5, 14.0, "mc5_pearl_shell", segs=32, bucket="smooth", r_top=4.2)
    b.ring((0.0, 0.0, 22.4), 6.2, 4.6, 0.85, "mc5_emi_cyan", segs=32, bucket="raw")


# 7. `mc5_terraced_wing_block_64m` — Faceted Bevel-Hood Glass Monolith (New Babbage Foreground-Right Hero!)
def build_mc5_terraced_wing_block_64m(b: MegaBuilder) -> None:
    """64m Faceted Bevel-Hood Corporate Terrace Wing (directly inspired by foreground-right New Babbage hero!)."""
    b.tapered_box(-18.0, 10.0, (82.0, 54.0), (76.0, 48.0), cut0=9.0, cut1=8.0, mat="mc5_concrete_dark", bucket="mega")

    hood_yz = [
        (-22.0, 10.0), (-24.5, 22.0), (-23.0, 48.0), (-16.0, 62.0), (-6.0, 64.0),
        ( 14.0, 64.0), ( 22.0, 54.0), ( 23.0, 22.0), ( 21.0, 10.0),
    ]
    for sx in (-1.0, 1.0):
        b.extrude_poly(hood_yz, 13.0, axis="X", center=(sx * 31.0, 0.0, 0.0), mat="mc5_pearl_shell", bucket="mega")
        # Thin signature New Babbage violet-cyan light channel tucked cleanly along the bevelled cheek seam!
        b.beam((sx * 24.4, -23.6, 16.0), (sx * 24.4, -22.2, 47.0), 0.55, 0.55, "mc5_emi_violet", bucket="raw")
        b.beam((sx * 24.4, -22.2, 47.0), (sx * 24.4, -15.6, 61.5), 0.55, 0.55, "mc5_emi_violet", bucket="raw")
        # Concentrated dark technical service louvers & recessed exoskeleton truss ribs on outer flank cheek
        b.louver_bank((sx * 37.6, -4.0, 26.0), 16.0, 11.0, depth=1.2, n_blades=8, facing=("+X" if sx > 0 else "-X"))
        b.louver_bank((sx * 37.6,  6.0, 44.0), 14.0, 10.0, depth=1.2, n_blades=7, facing=("+X" if sx > 0 else "-X"))
        b.truss_span((sx * 37.2, -16.0, 16.0), (sx * 37.2, -14.0, 52.0), height=1.8, width=2.4, n_bays=8, chord_r=0.20)

    roof_yz = [
        (-23.2, 50.0), (-16.2, 62.5), (-6.0, 64.5), (14.5, 64.5), (22.5, 54.5),
        (22.5, 48.0), (14.0, 57.0), (-14.0, 57.0), (-20.0, 48.0),
    ]
    b.extrude_poly(roof_yz, 75.0, axis="X", center=(0.0, 0.0, 0.0), mat="mc5_pearl_shell", bucket="mega")

    # ONE MASSIVE CONTINUOUS RECESSED DARK REFLECTIVE CURTAIN-GLASS FACE (50m wide x 45m tall!)
    b.tapered_box(10.0, 56.0, (50.5, 41.0), (49.5, 36.0), cut0=3.0, cut1=3.0, mat="mc5_glass_monolith", bucket="raw")
    # 2 Sweeping Horizontal Ribbon Overhang Galleries (every 15m — sculptural terrace decks, NOT dense floors!)
    for gz, y_out in ((22.0, -21.8), (37.0, -21.2)):
        b.chamfer_box((0.0, y_out, gz), (51.0, 5.2, 1.9), cut=0.7, mat="mc5_pearl_shell", bucket="shell", axis="X")
        b.box((0.0, y_out - 2.65, gz - 0.5), (48.0, 0.35, 0.35), "mc5_brushed_gold", bucket="detail")
        b.box((0.0, y_out - 2.35, gz + 1.45), (49.0, 0.14, 1.15), "mc5_glass_clear", bucket="raw")
    # Recessed curtain mullions staying 100% INSIDE the bevelled hood (zero roof poking!)
    for mx in (-16.5, 0.0, 16.5):
        b.box((mx, -19.2, 31.0), (1.15, 2.0, 40.0), "mc5_gunmetal_seam", bucket="frame")

    # Recessed Mechanical Rooftop Pit packed with real aerospace HVAC condensers & radome!
    b.chamfer_box((0.0, 2.0, 64.8), (44.0, 18.0, 2.4), cut=3.0, mat="mc5_gunmetal_seam", bucket="shell")
    b.rooftop_mech_well((0.0, 2.0, 0.0), 38.0, 14.0, 65.8, radome=True, n_coolers=4)
    b.comms_spire((28.0, 8.0, 64.0), height=16.0, r_base=0.65, mat="mc5_gunmetal_seam", beacon=True)


# 8. `mc5_battered_ministry_hall_48m` — Monumental 48m Rounded-Shell Civic Ministry & Colonnade Hall!
def build_mc5_battered_ministry_hall_48m(b: MegaBuilder) -> None:
    """Monumental 48m canted Civic Ministry Hall with unified rounded-corner carapace & grand entry canyon."""
    b.loft_xy_layers([
        (-16.0, rounded_rect_pts(92.0, 64.0, 10.0, 10)),
        (  0.0, rounded_rect_pts(88.0, 60.0,  9.0, 10)),
        (  6.0, rounded_rect_pts(82.0, 54.0,  8.0, 10)),
    ], mat="mc5_concrete_light", bucket="smooth")

    b.loft_xy_layers([
        ( 6.0, rounded_rect_pts(78.0, 50.0, 8.0, 12)),
        (42.0, rounded_rect_pts(68.0, 42.0, 7.0, 12)),
    ], mat="mc5_pearl_shell", bucket="smooth")

    # Bold Protruding Brushed-Gold & Steel-Blue Top Crown Collar (Z = 40..47m)
    b.loft_xy_layers([
        (40.5, rounded_rect_pts(71.5, 45.5, 7.5, 12)),
        (43.0, rounded_rect_pts(73.0, 47.0, 7.8, 12)),
        (46.8, rounded_rect_pts(70.0, 44.0, 7.2, 12)),
    ], mat="mc5_steel_blue", bucket="smooth")
    b.loft_xy_layers([
        (40.0, rounded_rect_pts(71.8, 45.8, 7.6, 12)),
        (41.2, rounded_rect_pts(72.2, 46.2, 7.6, 12)),
    ], mat="mc5_brushed_gold", bucket="smooth")

    # Monumental Trapezoidal Unbroken Colonnade Piers framing a Deep Recessed Grand Entry Canyon
    b.box((0.0, -21.0, 23.0), (42.0, 8.0, 34.0), "mc5_glass_monolith", bucket="raw")
    for px in (-24.0, -12.0, 12.0, 24.0):
        b.tapered_box(6.0, 41.0, (4.8, 7.5), (3.4, 5.2), cut0=0.9, cut1=0.6,
                      off0=(px, -24.5), off1=(px * 0.94, -22.0), mat="mc5_pearl_shell", bucket="mega")
    b.chamfer_box((0.0, -25.8, 16.0), (24.0, 7.0, 2.2), cut=0.9, mat="mc5_obsidian_armor", bucket="shell")
    b.box((0.0, -25.5, 14.7), (20.0, 1.4, 0.5), "mc5_emi_gold", bucket="raw")
    # Grand sweeping entrance steps ascending from Z=0 to Z=6m plinth
    for si in range(12):
        b.box((0.0, -31.5 + si * 0.55, si * 0.50 + 0.25), (26.0, 0.65, 0.50), "mc5_concrete_light", bucket="detail")

    # Clean Recessed Rooftop Mechanical Courtyard packed with aerospace HVAC & radome!
    b.loft_xy_layers([
        (46.6, rounded_rect_pts(56.0, 32.0, 5.0, 10)),
        (48.2, rounded_rect_pts(54.0, 30.0, 4.8, 10)),
    ], mat="mc5_gunmetal_seam", bucket="smooth")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 46.0, 22.0, 48.0, radome=True, n_coolers=5)


# 9. `mc5_harbor_seawall_quay_64m` — Colossal 64m Battered Waterfront Retaining Seawall & Quay!
def build_mc5_harbor_seawall_quay_64m(b: MegaBuilder) -> None:
    """Massive 64m battered waterfront retaining seawall with recessed docking alcoves & monumental stairs."""
    wall_yz = [(-16.0, -24.0), (-11.0, -2.0), (-12.5, 0.0), (24.0, 0.0), (24.0, -24.0)]
    b.extrude_poly(wall_yz, 64.0, axis="X", center=(0.0, 0.0, 0.0), mat="mc5_concrete_dark", bucket="mega")

    b.box((0.0, 6.0, 0.12), (64.0, 35.0, 0.24), "mc5_concrete_light", bucket="shell")
    b.chamfer_box((0.0, -11.6, 0.35), (64.0, 2.2, 0.90), cut=0.35, mat="mc5_pearl_shell", bucket="frame", axis="X")
    b.box((0.0, -12.75, -0.35), (62.0, 0.35, 0.35), "mc5_emi_cyan", bucket="raw")

    for px in (-24.0, 0.0, 24.0):
        b.tapered_box(-24.0, 0.4, (9.0, 12.0), (6.4, 7.5), cut0=1.6, cut1=1.2,
                      off0=(px, -14.0), off1=(px, -11.8), mat="mc5_concrete_light", bucket="mega")
        b.cylinder((px, -12.8, 1.05), 0.72, 1.15, "mc5_obsidian_armor", segs=20, bucket="smooth", r_top=0.88)
        b.cylinder((px, -12.8, 1.72), 0.96, 0.28, "mc5_brushed_gold", segs=20, bucket="detail")
        # Heavy bumper fender cylinders & mooring rings descending down the battered seawall face!
        for fz in (-3.5, -7.5, -11.5):
            b.cylinder((px, -13.2 - (-fz * 0.16), fz), 0.55, 4.6, "mc5_gunmetal_seam", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Recessed dark under-quay docking/conduit arches with heavy pressurized service pipes & louvers!
    for ax in (-12.0, 12.0):
        b.box((ax, -13.0, -10.5), (14.5, 4.5, 11.0), "mc5_gunmetal_seam", bucket="shell")
        b.louver_bank((ax, -14.5, -9.5), 11.0, 6.2, depth=1.2, n_blades=6, facing="-Y")
        b.box((ax, -14.2, -5.2), (12.0, 0.6, 0.55), "mc5_emi_gold", bucket="raw")
        for pz in (-13.0, -14.4):
            b.tube((ax - 7.0, -14.6, pz), (ax + 7.0, -14.6, pz), 0.38, "mc5_pearl_shell", segs=14, bucket="smooth")

    for si in range(8):
        sz = si * 0.48
        sy = 16.0 + si * 0.95
        b.box((0.0, sy, sz + 0.24), (44.0, 1.1, 0.48), "mc5_concrete_light", bucket="frame")
    # Crisp waterfront safety rail stanchions & low illuminated deck bollards along the quay lip!
    for rx in range(-28, 30, 4):
        b.chamfer_box((float(rx), -10.8, 1.15), (0.28, 0.28, 1.15), cut=0.05, mat="mc5_gunmetal_seam", bucket="detail")
        b.box((float(rx), -10.8, 1.78), (0.24, 0.24, 0.14), "mc5_emi_cyan", bucket="raw")
    b.tube((-28.0, -10.8, 1.55), (28.0, -10.8, 1.55), 0.06, "mc5_pearl_shell", segs=10, bucket="smooth")
    b.tube((-28.0, -10.8, 1.12), (28.0, -10.8, 1.12), 0.045, "mc5_gunmetal_seam", segs=10, bucket="smooth")


# 10. `mc5_elevated_maglev_viaduct_64m` — Sleek 64m Sculptural Elevated Maglev Viaduct on Tapered Y-Pylons!
def build_mc5_elevated_maglev_viaduct_64m(b: MegaBuilder) -> None:
    """Sleek 64m elevated maglev viaduct on sculptural tapered Y-shaped pylons (18m clear clearance!)."""
    deck_z = 20.0
    girder_yz = [
        (-5.2, deck_z - 3.6), (-9.6, deck_z - 1.2), (-10.2, deck_z + 1.4), (-9.0, deck_z + 1.4),
        (-8.6, deck_z + 0.0), ( 8.6, deck_z + 0.0), ( 9.0, deck_z + 1.4), (10.2, deck_z + 1.4),
        ( 9.6, deck_z - 1.2), ( 5.2, deck_z - 3.6),
    ]
    b.extrude_poly(girder_yz, 64.2, axis="X", center=(0.0, 0.0, 0.0), mat="mc5_pearl_shell", bucket="mega")
    b.truss_span((-31.0, 0.0, deck_z - 4.6), (31.0, 0.0, deck_z - 4.6), height=2.2, width=7.5, n_bays=12, chord_r=0.26)

    b.box((0.0, 0.0, deck_z + 0.12), (64.2, 16.8, 0.26), "mc5_gunmetal_seam", bucket="frame")
    b.chamfer_box((0.0, 0.0, deck_z + 0.65), (64.2, 1.6, 1.1), cut=0.25, mat="mc5_pearl_shell", bucket="frame", axis="X")
    # Sculpted maglev linear-induction coil ribs & aerodynamic noise-baffle fins along both trackways!
    for cx_i in range(-30, 32, 3):
        for ty in (-5.2, 5.2):
            b.chamfer_box((float(cx_i), ty, deck_z + 0.34), (1.1, 2.8, 0.22), cut=0.05, mat="mc5_obsidian_armor", bucket="detail")
    for ry in (-4.4, -2.2, 2.2, 4.4):
        b.box((0.0, ry, deck_z + 0.36), (64.2, 0.36, 0.24), "mc5_emi_cyan", bucket="raw")
    for sy in (-9.6, 9.6):
        b.box((0.0, sy, deck_z - 0.55), (64.0, 0.32, 0.36), "mc5_emi_cyan", bucket="raw")
        # Sleek overhead aerodynamic catenary lighting ribs along the viaduct edges
        for lx in (-24.0, -8.0, 8.0, 24.0):
            b.beam((lx, sy, deck_z + 1.2), (lx, sy * 0.86, deck_z + 4.4), 0.32, 0.42, "mc5_obsidian_armor", bucket="detail")
            b.box((lx, sy * 0.84, deck_z + 4.2), (1.4, 0.22, 0.18), "mc5_emi_cyan", bucket="raw")

    for px in (-18.0, 18.0):
        b.tapered_box(-24.0, 10.0, (7.6, 9.6), (5.2, 6.2), cut0=1.6, cut1=1.2,
                      off0=(px, 0.0), off1=(px, 0.0), mat="mc5_concrete_dark", bucket="mega")
        for sy in (-1.0, 1.0):
            b.beam((px, sy * 1.4, 8.5), (px, sy * 6.8, deck_z - 2.0), 3.6, 3.2, "mc5_pearl_shell", bucket="mega")
        b.chamfer_box((px, 0.0, 9.8), (6.0, 7.2, 1.3), cut=1.2, mat="mc5_brushed_gold", bucket="frame")


# 11. `mc5_midrise_sculpted_tower_140m` — Cornice-Crowned Steel-Blue & White Ribbed Tower (New Babbage Left Hero!)
def build_mc5_midrise_sculpted_tower_140m(b: MegaBuilder) -> None:
    """140m Unified Cornice-Crowned Rounded-Pilaster Tower directly inspired by New Babbage left skyline!"""
    b.loft_xy_layers([
        (-18.0, rounded_rect_pts(60.0, 50.0, 9.0, 10)),
        ( 12.0, rounded_rect_pts(56.0, 46.0, 8.5, 10)),
    ], mat="mc5_concrete_dark", bucket="smooth")

    b.loft_xy_layers([
        ( 12.0, rounded_rect_pts(48.0, 38.0, 6.5, 10)),
        (126.0, rounded_rect_pts(44.5, 34.5, 6.0, 10)),
    ], mat="mc5_glass_monolith", bucket="raw")

    # 4 Thick Continuous Vertical Rounded Steel-Blue Corner Pilasters (high-res smooth!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_layers = [
                ( 10.0, [(x + sx * 21.5, y + sy * 16.5) for x, y in rounded_rect_pts(11.5, 11.5, 4.2, 10)]),
                (128.0, [(x + sx * 19.8, y + sy * 14.8) for x, y in rounded_rect_pts(10.5, 10.5, 3.8, 10)]),
            ]
            b.loft_xy_layers(p_layers, mat="mc5_steel_blue", bucket="smooth")

    # Side Solid Monolithic Carapace Shields + Recessed Vertical Technical Slot
    for sx in (-1.0, 1.0):
        b.tapered_box(12.0, 126.0, (7.0, 26.0), (6.0, 23.0), cut0=1.4, cut1=1.2,
                      off0=(sx * 24.0, 0.0), off1=(sx * 22.2, 0.0), mat="mc5_steel_blue", bucket="mega")
        b.beam((sx * 27.6, 0.0, 20.0), (sx * 25.3, 0.0, 118.0), 0.55, 0.65, "mc5_emi_cyan", bucket="raw")

    # Delicate vertical structural curtain-wall fins framing the recessed monolithic dark glass
    for fy in (-1.0, 1.0):
        for fx in (-14.0, -7.0, 0.0, 7.0, 14.0):
            b.beam((fx, fy * 19.1, 14.0), (fx * 0.92, fy * 17.3, 114.0), 0.62, 0.95, "mc5_gunmetal_seam", bucket="frame")
    # Recessed lower sky-lobby mechanical louver collar tucked cleanly above the dark plinth!
    for fy, fac in ((-1.0, "-Y"), (1.0, "+Y")):
        b.louver_bank((0.0, fy * 21.8, 15.0), 34.0, 5.2, depth=1.2, n_blades=7, facing=fac)

    # Clean Corporate Upper Header Band + SIGNATURE BOLD PROTRUDING ROUNDED TOP CROWN COLLAR!
    b.loft_xy_layers([
        (114.0, rounded_rect_pts(48.5, 38.5, 6.8, 10)),
        (125.0, rounded_rect_pts(47.8, 37.8, 6.6, 10)),
    ], mat="mc5_steel_blue", bucket="smooth")
    b.loft_xy_layers([
        (124.8, rounded_rect_pts(54.5, 44.5, 9.2, 12)),
        (129.0, rounded_rect_pts(56.0, 46.0, 9.5, 12)),
        (133.5, rounded_rect_pts(52.0, 42.0, 8.8, 12)),
    ], mat="mc5_pearl_shell", bucket="smooth")
    b.loft_xy_layers([
        (124.0, rounded_rect_pts(54.8, 44.8, 9.2, 12)),
        (125.0, rounded_rect_pts(54.8, 44.8, 9.2, 12)),
    ], mat="mc5_gunmetal_seam", bucket="smooth")

    b.loft_xy_layers([
        (133.0, rounded_rect_pts(38.0, 28.0, 5.0, 10)),
        (136.5, rounded_rect_pts(36.0, 26.0, 4.8, 10)),
    ], mat="mc5_gunmetal_seam", bucket="smooth")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 30.0, 20.0, 136.5, radome=True, n_coolers=4)
    b.comms_spire((12.0, 6.0, 136.5), height=18.0, r_base=0.75, mat="mc5_gunmetal_seam", beacon=True)


# 12. `mc5_grand_atrium_hall_interior_48m` — Soaring 48m x 30m x 26m Monumental Civic Grand Atrium!
def build_mc5_grand_atrium_hall_interior_48m(b: MegaBuilder) -> None:
    """Soaring 48m x 30m x 26m navigable Monumental Civic/Corporate Grand Atrium Interior."""
    W, D, H = 48.0, 30.0, 26.0
    hx, hy = W * 0.5, D * 0.5

    # 1. Monumental Polished Dark-Marble Floor Deck + Brushed-Gold Geometric Inlays
    b.box((0.0, 0.0, -0.60), (W + 4.0, D + 4.0, 1.20), "mc5_dark_marble", bucket="shell")
    b.box((0.0, 0.0, 0.025), (14.0, D - 1.6, 0.05), "mc5_pearl_shell", bucket="detail")
    for gx in (-7.2, 7.2, -15.0, 15.0):
        b.box((gx, 0.0, 0.035), (0.28, D - 1.8, 0.05), "mc5_brushed_gold", bucket="detail")
    for gy in (-9.0, -3.0, 3.0, 9.0):
        b.box((0.0, gy, 0.035), (W - 3.0, 0.24, 0.05), "mc5_brushed_gold", bucket="detail")

    # 2. SEVEN Colossal Unbroken Sweeping Angled Pearl-Ceramic Mega-Ribs soaring 26m overhead!
    rib_xs = (-22.8, -15.2, -7.6, 0.0, 7.6, 15.2, 22.8)
    for rx in rib_xs:
        pts = [
            (rx, -hy + 0.5,  0.0),
            (rx, -hy + 1.0,  7.0),
            (rx, -hy + 2.2, 14.0),
            (rx, -hy + 4.5, 20.5),
            (rx, -5.5,      24.9),
            (rx,  2.5,      25.6),
            (rx, 10.5,      24.2),
            (rx, hy + 0.8,  20.5),
            (rx, hy + 1.8,  10.5),
            (rx, hy + 2.6,   0.0),
        ]
        b.sweep_rib(pts, width=1.65, depth=2.15, mat="mc5_pearl_shell", bucket="shell", axis_ref=(1.0, 0.0, 0.0))
        pts_gold = [(p[0], p[1] * 0.96, p[2] - 0.85 if p[2] > 18.0 else p[2]) for p in pts[3:7]]
        b.sweep_rib(pts_gold, width=0.32, depth=0.35, mat="mc5_brushed_gold", bucket="detail", axis_ref=(1.0, 0.0, 0.0))
        b.beam((rx, -hy + 2.6, 20.5), (rx, 10.0, 23.2), 0.22, 0.22, "mc5_emi_gold", bucket="raw")

    # 3. Bold Vaulted Ceiling Shell + Coffered Architectural Skylight Baffles & Tension Trusses!
    for sx in (-1.0, 1.0):
        b.box((sx * 16.5, -1.5, 25.4), (17.5, D + 2.0, 1.4), "mc5_pearl_shell", bucket="mega", rot=(math.radians(4.0), 0.0, 0.0))
        # Sculpted ceiling acoustic baffle blades tucked neatly inside each vaulted ceiling bay
        for by_i in range(-11, 10, 2):
            b.chamfer_box((sx * 15.2, float(by_i), 24.4), (11.5, 0.28, 0.65), cut=0.05, mat="mc5_pearl_shell", bucket="detail", axis="X")
    b.box((0.0, -1.5, 26.0), (15.5, D, 0.18), "mc5_glass_clear", bucket="raw")
    for ty in (-9.0, -1.5, 6.0):
        b.chamfer_box((0.0, ty, 24.6), (W + 1.0, 1.4, 1.5), cut=0.25, mat="mc5_gunmetal_seam", bucket="frame", axis="X")
        b.truss_span((-10.0, ty, 24.2), (10.0, ty, 24.2), height=1.2, width=1.1, n_bays=10, chord_r=0.10)

    # 4. Colossal Unbroken Side & Back Architectural Walls + Sculpted New Babbage Exterior Pavilion Carapace!
    b.box((0.0, -hy - 0.6, H * 0.5), (W + 2.0, 1.4, H + 2.0), "mc5_pearl_shell", bucket="mega")
    b.box((0.0, -hy + 0.15, 11.5), (28.0, 0.45, 18.0), "mc5_dark_marble", bucket="shell")
    # Sculpted exterior bevelled steel-blue carapace collar, arched roof fins & recessed rear glass bay
    # so the Grand Atrium looks like an iconic sculpted seaside Starport Pavilion from aerial shots too!
    b.chamfer_box((0.0, -hy - 1.2, 13.0), (W + 3.2, 1.8, 22.0), cut=3.2, mat="mc5_steel_blue", bucket="shell", axis="Y")
    b.box((0.0, -hy - 2.05, 13.0), (W * 0.64, 0.5, 15.0), "mc5_glass_monolith", bucket="raw")
    b.chamfer_box((0.0, -1.0, H + 1.2), (W + 4.4, D + 3.4, 2.2), cut=3.6, mat="mc5_pearl_shell", bucket="mega")
    b.chamfer_box((0.0, -1.0, H + 2.4), (W + 1.2, D + 0.8, 1.4), cut=2.8, mat="mc5_steel_blue", bucket="shell")
    for sx in (-1.0, 1.0):
        b.tapered_box(0.0, H, (2.2, D + 2.0), (2.2, D + 2.0), off0=(sx * (hx + 0.6), 0.0), off1=(sx * (hx - 0.8), 0.0),
                      mat="mc5_pearl_shell", bucket="mega")
        # Exterior side sculptural steel-blue carapace cheeks & cyan seam strip
        b.chamfer_box((sx * (hx + 1.6), -1.0, 13.0), (1.8, D - 2.0, 22.5), cut=2.4, mat="mc5_steel_blue", bucket="shell", axis="X")
        b.box((sx * (hx + 2.55), -1.0, 13.0), (0.35, D - 8.0, 0.45), "mc5_emi_cyan", bucket="raw")
        for ly in (-7.5, 0.0, 7.5):
            b.box((sx * (hx - 0.55), ly, 12.5), (0.35, 0.55, 21.0), "mc5_gunmetal_seam", bucket="frame")
            b.box((sx * (hx - 0.72), ly, 12.5), (0.16, 0.22, 19.5), "mc5_emi_gold", bucket="raw")

    # 5. Sweeping Cantilevered Mezzanine Galleries + Sculptural Floating Grand Staircases!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (hx - 3.6), -1.0, 7.0), (7.4, D - 4.0, 1.1), cut=0.45, mat="mc5_pearl_shell", bucket="shell", axis="Y")
        b.box((sx * (hx - 7.35), -1.0, 7.0), (0.22, D - 4.2, 0.34), "mc5_brushed_gold", bucket="detail")
        b.box((sx * (hx - 6.8), -1.0, 6.40), (0.28, D - 5.0, 0.18), "mc5_emi_gold", bucket="raw")
        b.box((sx * (hx - 7.15), -1.0, 8.15), (0.10, D - 4.4, 1.25), "mc5_glass_clear", bucket="raw")
        b.box((sx * (hx - 7.15), -1.0, 8.80), (0.14, D - 4.4, 0.10), "mc5_brushed_gold", bucket="detail")
        for cy in (-9.5, 1.0, 10.5):
            b.tapered_box(0.0, 6.5, (1.4, 1.4), (1.9, 1.9), cut0=0.35, cut1=0.45,
                          off0=(sx * (hx - 5.2), cy), off1=(sx * (hx - 5.4), cy), mat="mc5_concrete_light", bucket="shell")
        # Sculptural floating architectural staircase climbing from floor (Y=-2m) to mezzanine (Y=+9.5m)!
        st_x = sx * (hx - 9.2)
        b.beam((st_x, -2.0, 0.2), (st_x, 9.5, 6.8), 1.4, 0.65, "mc5_obsidian_armor", bucket="frame")
        for step_i in range(22):
            ts = step_i / 21.0
            sy = -1.8 + ts * 11.2
            sz = 0.22 + ts * 6.75
            b.chamfer_box((st_x, sy, sz), (2.8, 0.48, 0.16), cut=0.04, mat="mc5_pearl_shell", bucket="detail", axis="X")
        # Sleek brushed-gold handrail along the floating stair
        for rx_off in (-1.35, 1.35):
            b.tube((st_x + rx_off, -1.8, 1.25), (st_x + rx_off, 9.4, 7.95), 0.05, "mc5_brushed_gold", segs=10, bucket="smooth")

    # 6. COLOSSAL SLANTED PANORAMIC CURTAIN WALL (46m wide x 23m tall!) + Fine Tension-Rod Spider Trusses!
    b.chamfer_box((0.0, hy + 2.2, 0.55), (W + 2.0, 1.2, 1.1), cut=0.25, mat="mc5_dark_marble", bucket="frame", axis="X")
    b.box((0.0, hy + 1.85, 11.2), (W - 1.2, 0.16, 21.8), "mc5_glass_clear", bucket="raw", rot=(math.radians(-4.5), 0.0, 0.0))
    for tz, ty in ((7.4, hy + 2.0), (14.8, hy + 1.45), (21.6, hy + 0.90)):
        b.box((0.0, ty, tz), (W - 1.0, 0.42, 0.36), "mc5_gunmetal_seam", bucket="frame")
        # Fine tension spider-clamp tie rods backing the panoramic curtain wall
        for tx in (-19.0, -11.4, -3.8, 3.8, 11.4, 19.0):
            b.tube((tx, ty - 0.55, tz), (tx, ty + 0.08, tz), 0.06, "mc5_brushed_gold", segs=10, bucket="smooth")

    # 7. Twin Sculptural Monumental Departure Monolith Totems flanking the central aisle (REAL 2K UI Atlas!)
    for sx, reg in ((-9.8, "flight_departures"), (9.8, "nav_starchart")):
        b.chamfer_box((sx, 4.5, 3.6), (4.6, 0.85, 7.2), cut=0.35, mat="mc5_obsidian_armor", bucket="shell", axis="Y")
        b.chamfer_box((sx, 4.5, 7.35), (4.8, 0.95, 0.28), cut=0.12, mat="mc5_brushed_gold", bucket="detail", axis="Y")
        b.atlas_quad((sx, 4.05, 4.2), 3.9, 4.6, atlas="ui", region=reg, facing="-Y")
        b.atlas_quad((sx, 4.05, 1.35), 3.8, 0.95, atlas="signage", region="sector_07_transit", facing="-Y")
        b.box((sx, 4.06, 0.22), (4.2, 0.14, 0.16), "mc5_emi_cyan", bucket="raw")


# ===========================================================================
# COMPLETE 12-MODULE REGISTRY, BUILDER CACHE & INSTANCING API
# ===========================================================================
MC5_CATALOG: list[dict[str, Any]] = [
    {"id": "mc5_obsidian_ziggurat_460m",         "tier": "A_megastructure",  "builder": build_mc5_obsidian_ziggurat_460m},
    {"id": "mc5_aero_wing_spire_380m",           "tier": "A_megastructure",  "builder": build_mc5_aero_wing_spire_380m},
    {"id": "mc5_civic_gate_arch_220m",           "tier": "A_megastructure",  "builder": build_mc5_civic_gate_arch_220m},
    {"id": "mc5_monolith_slab_citadel_310m",     "tier": "A_megastructure",  "builder": build_mc5_monolith_slab_citadel_310m},
    {"id": "mc5_cantilever_skyport_deck_180m",   "tier": "B_infrastructure", "builder": build_mc5_cantilever_skyport_deck_180m},
    {"id": "mc5_arcology_dome_plaza_96m",        "tier": "B_midscale_civic", "builder": build_mc5_arcology_dome_plaza_96m},
    {"id": "mc5_terraced_wing_block_64m",        "tier": "B_midscale_civic", "builder": build_mc5_terraced_wing_block_64m},
    {"id": "mc5_battered_ministry_hall_48m",     "tier": "B_midscale_civic", "builder": build_mc5_battered_ministry_hall_48m},
    {"id": "mc5_harbor_seawall_quay_64m",        "tier": "B_infrastructure", "builder": build_mc5_harbor_seawall_quay_64m},
    {"id": "mc5_elevated_maglev_viaduct_64m",    "tier": "B_infrastructure", "builder": build_mc5_elevated_maglev_viaduct_64m},
    {"id": "mc5_midrise_sculpted_tower_140m",    "tier": "B_midscale_tower", "builder": build_mc5_midrise_sculpted_tower_140m},
    {"id": "mc5_grand_atrium_hall_interior_48m", "tier": "C_hero_interior",  "builder": build_mc5_grand_atrium_hall_interior_48m},
]


def _mesh_tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: bpy.types.Mesh) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)], [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]


def build_mc5_kit_cache(
    theme: str = "coastal_golden",
    *,
    export_dir: str | None = None,
    module_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material], dict[str, Any]]:
    """Builds all 12 Megacity v5 sculptural modules, optionally exporting GLBs + manifest JSON."""
    mats = build_mc5_materials(theme)
    targets = [s for s in MC5_CATALOG if (module_ids is None or s["id"] in module_ids)]
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_mods: list[dict[str, Any]] = []
    total_tris = 0

    for idx, spec in enumerate(targets, 1):
        mid = spec["id"]
        t0 = time.time()
        b = MegaBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        cache[mid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 2) for i in range(3)]
        slot_keys = json.loads(mesh.get("mc5_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp = bpy.data.objects.new(mid, mesh)
            bpy.context.scene.collection.objects.link(tmp)
            export_glb(tmp, os.path.join(export_dir, f"{mid}.glb"))
            bpy.data.objects.remove(tmp, do_unlink=True)

        manifest_mods.append({
            "index": idx,
            "id": mid,
            "tier": spec["tier"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{mid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[megacity_v5_kit] ({idx:02d}/{len(targets):02d}) {mid:36s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m | {time.time() - t0:.2f}s",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Megacity_v5_MonumentalKit",
        "version": "5.0",
        "theme": theme,
        "module_count": len(manifest_mods),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_mods)), 1),
        "modules": manifest_mods,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "megacity_v5_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[megacity_v5_kit] Manifest written: {mpath} "
                f"({len(manifest_mods)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )
    return cache, mats, manifest


def stamp_mc5(
    cache: dict[str, bpy.types.Mesh],
    module_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    name: str | None = None,
) -> bpy.types.Object:
    """Instantly stamps an instanced Megacity v5 module with optional per-instance theme/tint overrides."""
    mesh = cache[module_id]
    obj = bpy.data.objects.new(name or module_id, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)

    target_col = collection if collection is not None else bpy.context.scene.collection
    target_col.objects.link(obj)

    if mat_overrides:
        slot_keys = json.loads(mesh.get("mc5_slot_keys", "[]"))
        for idx, sk in enumerate(slot_keys):
            if sk in mat_overrides and idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat_overrides[sk]
    return obj


# ---------------------------------------------------------------------------
# CLI Entrypoint (Build & Export all 12 GLBs + Manifest on L4 GPU)
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & export Megacity v5 monumental kit GLBs.")
    parser.add_argument("--out-dir", default=MC5_OUT_DIR)
    parser.add_argument("--theme", default="coastal_golden")
    args = parser.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    _, _, manifest = build_mc5_kit_cache(theme=args.theme, export_dir=args.out_dir, verbose=True)
    print(
        f"[megacity_v5_kit] DONE: {manifest['module_count']} modules, "
        f"{manifest['total_unique_tris']:,d} unique tris in {time.time() - t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
