"""SpaceGame Multi-Floor Macro Architectural Statements Kit (`macro_arch_kit.py`).

Solves the "stacked pancake floors" problem by providing 18 sweeping multi-storey
(`12 m - 48 m` tall, spanning 3 to 10 floors in ONE bold continuous architectural gesture)
macro-architectural mega-modules — EVERY SINGLE ONE built by fusing continuous sculpted
macro forms (curved lofts, parabolic arches, battered walls, diamond diagrids, cantilevered
prows, carved sky-atriums, arched sky-vaults, swept sail crowns) WITH stamped hyper-detailed
subcomponents from `Tools/blender/loc_kit/micro_kit.py`!

Categories (18 Mega-Modules):
  1. Sweeping Multi-Storey Structural Gestures (6):
     - mac_flared_mega_buttress_32m
     - mac_battered_arcology_wall_28m
     - mac_diagrid_exoskeleton_24m
     - mac_curved_prow_spine_32m
     - mac_monumental_arch_portal_20m
     - mac_stepped_cantilever_spine_24m
  2. Multi-Storey Cutouts, Overhangs & Bridges (6):
     - mac_cantilever_skyprow_16m
     - mac_carved_sky_atrium_20m
     - mac_double_deck_skyvault_24m
     - mac_cascading_terrace_podium_16m
     - mac_recessed_hangar_canyon_20m
     - mac_twin_shaft_collar_16m
  3. Cohesive Sculpted Multi-Storey Crowns & Landmarks (6):
     - mac_crown_swept_sail_28m
     - mac_crown_split_monolith_24m
     - mac_crown_terraced_observatory_20m
     - mac_crown_cantilever_helideck_16m
     - mac_crown_foundry_stacks_24m
     - mac_civic_spire_needle_36m

Also includes 6 cohesive Hero Building composers (`HERO_BUILDINGS`) fusing these
multi-floor macro modules + `micro_kit` hyper-detail into radically distinct,
unmistakable architectural icons (`75 m - 180 m` tall, ZERO stacked-pancake look!).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

MACRO_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "macro_arch_kit")

# Extend micro_kit's 21 canonical slots with 4 macro-architectural slots (zero edits to micro_kit.py!)
MACRO_EXTRA_SLOTS: list[str] = [
    "mac_pad_surface",     # make_scifi_pad_material() octagonal reticle + PAD 01 (ZERO helicopter 'H'!)
    "mac_curtain_glass",   # Legacy slot alias -> bound to opaque obsidian glaze (ZERO translucent glass!)
    "mac_interior_lit",    # Recessed illuminated architectural interior ceiling/deck glow
    "mac_obsidian_glaze",  # Opaque Nanite-safe dark specular obsidian facade glazing (ZERO transparency!)
]
MACRO_SLOTS: list[str] = list(mk.MICRO_SLOTS) + MACRO_EXTRA_SLOTS
MACRO_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MACRO_SLOTS)}

MACRO_BUCKETS: dict[str, tuple[float, int, float]] = {
    **mk.MICRO_BUCKETS,
    "macro_heavy": (0.075, 2, 26.0),  # Massive corner buttresses, monumental arches, foundation skirts
    "macro_sweep": (0.042, 2, 26.0),  # Sweeping curved prow lofts, sail blades, cantilevered decks
}


# ---------------------------------------------------------------------------
# Architectural Theme Palettes (Studio + 6 Distinct Hero Building Cultures)
# ---------------------------------------------------------------------------
MACRO_THEMES: dict[str, dict[str, Any]] = {
    "studio": {
        "base": "studio",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.84, "wear": 0.22,
        "armor": (0.72, 0.76, 0.82), "gunmetal": (0.20, 0.23, 0.28),
        "frame": (0.36, 0.41, 0.48), "dark": (0.09, 0.11, 0.14),
        "concrete": (0.48, 0.50, 0.53), "accent": (0.14, 0.48, 0.72),
        "glass_tint": (0.12, 0.24, 0.34), "glass_rough": 0.05,
        "lit_col": (1.00, 0.84, 0.58), "lit_str": 3.4,
        "cyan_str": 7.8, "amber_str": 8.4, "warm_str": 8.8,
    },
    "sovereign_arctic": {
        "base": "megacity_vesper",
        "climate": "arctic", "climate_amount": 0.22, "wealth": 0.94, "wear": 0.14,
        "armor": (0.86, 0.90, 0.96), "gunmetal": (0.20, 0.24, 0.31),
        "frame": (0.46, 0.54, 0.64), "dark": (0.09, 0.11, 0.16),
        "concrete": (0.60, 0.64, 0.70), "accent": (0.10, 0.46, 0.78),
        "glass_tint": (0.08, 0.22, 0.38), "glass_rough": 0.04,
        "lit_col": (0.82, 0.93, 1.00), "lit_str": 3.8,
        "cyan_str": 9.5, "amber_str": 8.2, "warm_str": 8.6,
    },
    "corporate_obsidian": {
        "base": "studio",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.92, "wear": 0.16,
        "armor": (0.22, 0.25, 0.30), "gunmetal": (0.12, 0.14, 0.18),
        "frame": (0.72, 0.66, 0.58), "dark": (0.07, 0.08, 0.11),
        "concrete": (0.30, 0.32, 0.36), "accent": (0.78, 0.54, 0.22),
        "glass_tint": (0.06, 0.12, 0.20), "glass_rough": 0.035,
        "lit_col": (1.00, 0.78, 0.44), "lit_str": 4.2,
        "cyan_str": 8.5, "amber_str": 9.8, "warm_str": 9.6,
    },
    "starport_citadel": {
        "base": "megacity_vesper",
        "climate": "arctic", "climate_amount": 0.16, "wealth": 0.86, "wear": 0.22,
        "armor": (0.76, 0.74, 0.70), "gunmetal": (0.22, 0.25, 0.30),
        "frame": (0.34, 0.40, 0.48), "dark": (0.10, 0.12, 0.16),
        "concrete": (0.54, 0.53, 0.50), "accent": (0.12, 0.38, 0.66),
        "glass_tint": (0.10, 0.22, 0.32), "glass_rough": 0.05,
        "lit_col": (1.00, 0.86, 0.60), "lit_str": 4.0,
        "cyan_str": 9.2, "amber_str": 9.6, "warm_str": 9.4,
    },
    "skyvault_exchange": {
        "base": "megacity_vesper",
        "climate": "temperate", "climate_amount": 0.14, "wealth": 0.90, "wear": 0.18,
        "armor": (0.52, 0.59, 0.68), "gunmetal": (0.18, 0.22, 0.28),
        "frame": (0.68, 0.74, 0.80), "dark": (0.08, 0.10, 0.14),
        "concrete": (0.44, 0.48, 0.54), "accent": (0.10, 0.62, 0.68),
        "glass_tint": (0.08, 0.26, 0.34), "glass_rough": 0.04,
        "lit_col": (0.76, 0.95, 1.00), "lit_str": 3.8,
        "cyan_str": 10.2, "amber_str": 8.4, "warm_str": 9.0,
    },
    "foundry_monolith": {
        "base": "refinery_industrial",
        "climate": "volcanic", "climate_amount": 0.26, "wealth": 0.52, "wear": 0.54,
        "armor": (0.32, 0.33, 0.35), "gunmetal": (0.17, 0.18, 0.20),
        "frame": (0.28, 0.28, 0.29), "dark": (0.08, 0.08, 0.10),
        "concrete": (0.26, 0.27, 0.29), "accent": (0.86, 0.34, 0.08),
        "glass_tint": (0.14, 0.16, 0.18), "glass_rough": 0.08,
        "lit_col": (1.00, 0.54, 0.14), "lit_str": 5.0,
        "cyan_str": 7.0, "amber_str": 12.5, "warm_str": 9.5,
    },
    "frontier_guild": {
        "base": "military_sherman",
        "climate": "arid", "climate_amount": 0.24, "wealth": 0.74, "wear": 0.34,
        "armor": (0.68, 0.59, 0.48), "gunmetal": (0.24, 0.24, 0.25),
        "frame": (0.42, 0.38, 0.34), "dark": (0.12, 0.11, 0.11),
        "concrete": (0.60, 0.52, 0.42), "accent": (0.16, 0.46, 0.50),
        "glass_tint": (0.12, 0.20, 0.24), "glass_rough": 0.06,
        "lit_col": (1.00, 0.80, 0.46), "lit_str": 4.2,
        "cyan_str": 8.0, "amber_str": 9.5, "warm_str": 10.2,
    },
}


def _make_obsidian_glaze_material(name: str, tint=(0.05, 0.10, 0.14), roughness: float = 0.08) -> bpy.types.Material:
    """100% Opaque Nanite-safe dark mirror-anodized obsidian facade glaze (ZERO transparent/glass BSDF!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (tint[0] * 0.45, tint[1] * 0.48, tint[2] * 0.55, 1.0)
    bsdf.inputs["Roughness"].default_value = max(0.06, roughness)
    bsdf.inputs["Metallic"].default_value = 0.82
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.90
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def build_macro_theme_materials(theme: str = "studio") -> dict[str, bpy.types.Material]:
    """Builds all 25 materials (21 `micro_kit` slots + 4 macro architectural slots) with 100% UE 5.8 MI coverage & ZERO glass."""
    cfg = MACRO_THEMES.get(theme, MACRO_THEMES["studio"])
    clim = cfg["climate"]
    camt = float(cfg["climate_amount"])
    wlth = float(cfg["wealth"])
    wr = float(cfg["wear"])

    mats = mk.build_theme_materials(
        cfg["base"], climate=clim, climate_amount=camt, wealth=wlth, wear=wr
    )
    pfx = f"MAC_{theme}"

    # Override key architectural surfaces with bespoke UE-5.8-mapped opaque material names!
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_armor_hull", "brushed_titanium",
        tint=cfg["armor"], climate=clim, climate_amount=camt * 0.45,
        wealth=wlth, wear=wr * 0.85, uv_scale=0.22, triplanar=True,
        rough_bias=-0.04, metallic_override=0.68, bump_strength=0.38,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_gunmetal", "brushed_titanium",
        tint=cfg["gunmetal"], climate=clim, climate_amount=camt * 0.35,
        wealth=wlth, wear=wr, uv_scale=0.30, triplanar=True,
        rough_bias=0.00, metallic_override=0.84, bump_strength=0.42,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_steel_frame", "brushed_titanium",
        tint=cfg["frame"], climate=clim, climate_amount=camt * 0.35,
        wealth=max(0.75, wlth * 0.96), wear=wr * 0.60, uv_scale=0.32, triplanar=True,
        rough_bias=0.02, metallic_override=0.78, bump_strength=0.35,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_steel_dark", "brushed_titanium",
        tint=cfg["dark"], climate=clim, climate_amount=camt * 0.25,
        wealth=wlth * 0.90, wear=wr * 0.85, uv_scale=0.35, triplanar=True,
        rough_bias=0.08, metallic_override=0.80, bump_strength=0.40,
    )
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_concrete", "concrete_brutalist",
        tint=cfg["concrete"], climate=clim, climate_amount=camt * 0.65,
        wealth=wlth * 0.85, wear=wr * 1.15, uv_scale=0.18, triplanar=True,
        rough_bias=0.04, metallic_override=0.0, bump_strength=0.92,
    )
    mats["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_accent_paint", "painted_steel",
        tint=cfg["accent"], climate=clim, climate_amount=camt * 0.28,
        wealth=wlth, wear=wr * 0.90, uv_scale=0.35, triplanar=True,
        rough_bias=-0.05, metallic_override=0.40, bump_strength=0.40,
    )
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.14, 0.90, 1.00), strength=cfg["cyan_str"] * 0.85)
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.56, 0.12), strength=cfg["amber_str"] * 0.82)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_emi_warm", (1.00, 0.88, 0.66), strength=cfg["warm_str"] * 0.62)
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_signage", mk.SIGNAGE_ATLAS_PATH, emission_strength=1.45, roughness=0.38, base_mult=0.18,
    )
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=3.8, roughness=0.12, base_mult=0.22,
    )

    # 100% Opaque Obsidian Glaze (replaces ALL translucent glass on both macro shells & stamped micro_kit subcomponents!)
    obsidian_mat = _make_obsidian_glaze_material(
        f"{pfx}_obsidian_glaze", tint=cfg["glass_tint"], roughness=cfg["glass_rough"]
    )
    mats["mk_glass"] = obsidian_mat

    # 4 Macro-Architectural Extension Slots
    pad_clim = clim if clim != "none" else "arctic"
    mats["mac_pad_surface"] = pbr.make_scifi_pad_material(f"{pfx}_pad_surface", climate=pad_clim, wealth=wlth)
    mats["mac_curtain_glass"] = obsidian_mat
    mats["mac_obsidian_glaze"] = obsidian_mat
    mats["mac_interior_lit"] = pbr.get_emissive_material(f"{pfx}_window_lit_warm", cfg["lit_col"], strength=cfg["lit_str"])
    return mats


# ---------------------------------------------------------------------------
# Macro Architectural Sculpted CAD + Micro-Stamp Builder (`MacroBuilder`)
# ---------------------------------------------------------------------------
class MacroBuilder(mk.MicroBuilder):
    """Extends `MicroBuilder` with curved multi-storey architectural lofting, arch sweeps,
    curtain-wall depth bays, UV-mapped sci-fi landing pad quads, and declarative `micro_kit`
    stamping — producing cohesive multi-floor mega-modules without modifying `micro_kit.py`!
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.stamps: list[dict[str, Any]] = []
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []

    def _tag(self, faces, mat: str) -> None:
        idx = MACRO_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Declarative Micro-Kit Stamping (respects active xform stack!) --

    def stamp_micro(
        self,
        part_id: str,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        """Records a hyper-detailed `micro_kit` subcomponent stamp in this macro module's local space."""
        if isinstance(scale, (int, float)):
            sc_vec = Vector((float(scale), float(scale), float(scale)))
        else:
            sc_vec = Vector(scale)
        rot_rad = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        local_m = Matrix.Translation(Vector(loc)) @ rot_rad.to_matrix().to_4x4() @ Matrix.Diagonal((sc_vec.x, sc_vec.y, sc_vec.z, 1.0))
        m = self.xform @ local_m
        t, q, s = m.decompose()
        e = q.to_euler("XYZ")
        self.stamps.append({
            "part_id": part_id,
            "loc": (round(t.x, 4), round(t.y, 4), round(t.z, 4)),
            "rot": (round(e.x, 5), round(e.y, 5), round(e.z, 5)),
            "scale": (round(s.x, 4), round(s.y, 4), round(s.z, 4)),
        })

    def stamp_micro_line(
        self,
        part_id: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        include_ends: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        for i in range(max(1, count)):
            if count == 1:
                t = 0.5
            elif include_ends:
                t = i / (count - 1)
            else:
                t = (i + 0.5) / count
            p = v0.lerp(v1, t)
            self.stamp_micro(part_id, loc=tuple(p), rot_deg=rot_deg, scale=scale)

    # -- Sweeping Multi-Storey Curved Loft & Arch Primitives --

    def loft_sections(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat: str = "mk_armor_hull",
        bucket: str = "macro_sweep",
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        """Lofts a continuous sweeping 3D solid through N ordered cross-section rings."""
        if len(sections) < 2:
            return
        n_ring = len(sections[0])
        if n_ring < 3:
            return
        bm = self._bm(bucket)
        rings = []
        for sec in sections:
            rings.append([bm.verts.new(self.xform @ Vector(p)) for p in sec])
        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for i in range(n_ring):
                j = (i + 1) % n_ring
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_start:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
        if cap_end:
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sweep_arch_ribbon(
        self,
        pts_xz: list[tuple[float, float]],
        thickness_radial: float,
        depth_y: float,
        y_center: float = 0.0,
        mat: str = "mk_armor_hull",
        bucket: str = "macro_heavy",
        chamfer: float = 0.0,
    ) -> None:
        """Sweeps a crisp architectural arch vault or curved rib along an XZ centerline curve."""
        n = len(pts_xz)
        if n < 2:
            return
        hd = depth_y * 0.5
        ht = thickness_radial * 0.5
        ch = min(chamfer, ht * 0.42, hd * 0.42)
        sections = []
        for i in range(n):
            px, pz = pts_xz[i]
            if i == 0:
                tx, tz = pts_xz[1][0] - px, pts_xz[1][1] - pz
            elif i == n - 1:
                tx, tz = px - pts_xz[-2][0], pz - pts_xz[-2][1]
            else:
                tx, tz = pts_xz[i + 1][0] - pts_xz[i - 1][0], pts_xz[i + 1][1] - pts_xz[i - 1][1]
            ln = max(1e-6, math.hypot(tx, tz))
            tx, tz = tx / ln, tz / ln
            # Outward normal in XZ plane (rotate tangent +90 deg)
            nx, nz = -tz, tx
            if ch > 1e-4:
                prof = [
                    (-ht + ch, -hd), (ht - ch, -hd), (ht, -hd + ch), (ht, hd - ch),
                    (ht - ch, hd), (-ht + ch, hd), (-ht, hd - ch), (-ht, -hd + ch),
                ]
            else:
                prof = [(-ht, -hd), (ht, -hd), (ht, hd), (-ht, hd)]
            sec = [(px + nx * rn, y_center + dy, pz + nz * rn) for rn, dy in prof]
            sections.append(sec)
        self.loft_sections(sections, mat=mat, bucket=bucket, cap_start=True, cap_end=True)

    def pad_deck_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "mac_pad_surface",
    ) -> None:
        """Emits an exact [0..1]x[0..1] UV-mapped horizontal landing pad top quad (ZERO helicopter 'H'!)."""
        cx, cy, cz = center
        hw, hd = width * 0.5, depth * 0.5
        pts = [
            tuple(self.xform @ Vector((cx - hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy - hd, cz))),
            tuple(self.xform @ Vector((cx + hw, cy + hd, cz))),
            tuple(self.xform @ Vector((cx - hw, cy + hd, cz))),
        ]
        self.uv_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def curtain_glass_bay(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 1.10,
        *,
        n_mullions_x: int = 3,
        n_decks_z: int = 3,
        facing: str = "-Y",
        tilt_x_deg: float = 0.0,
        lit_mask: tuple[int, ...] | None = None,
        mullion_mat: str = "mk_gunmetal",
        lit_mat: str = "mac_interior_lit",
    ) -> None:
        """Deep recessed multi-storey architectural curtain glazing with vertical mullions,
        interior structural depth slabs & glowing architectural ceilings (never flat plastic!).
        Local front faces `facing` ('-Y', '+Y', '-X', '+X').
        """
        yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        m = Matrix.Translation(Vector(center)) @ Euler((math.radians(tilt_x_deg), 0.0, yaw), "XYZ").to_matrix().to_4x4()
        self.push_xform(m)

        # Dark architectural shadow-box backing behind glazing
        self.box((0.0, depth * 0.88, 0.0), (width - 0.10, 0.14, height - 0.10), "mk_steel_dark", bucket="plate")

        # Recessed illuminated interior floor/ceiling bands (creates believable inhabited depth behind glass!)
        step_z = height / max(1, n_decks_z)
        for iz in range(n_decks_z):
            zc = -height * 0.5 + (iz + 0.5) * step_z
            # Floor slab edge set back behind glass
            self.box((0.0, depth * 0.42, zc - step_z * 0.44), (width - 0.14, depth * 0.72, 0.24), "mk_concrete", bucket="plate")
            # Warm/cool architectural light ceiling band (varied so towers feel authentically occupied!)
            is_lit = True if lit_mask is None else bool(lit_mask[iz % len(lit_mask)])
            if is_lit:
                self.box((0.0, depth * 0.60, zc + step_z * 0.30), (width * 0.84, 0.34, 0.16), lit_mat, bucket="raw")
                # Subtle recessed vertical interior partition silhouette
                px = ((iz % 3) - 1) * (width * 0.22)
                self.box((px, depth * 0.58, zc), (0.16, depth * 0.45, step_z * 0.80), "mk_steel_dark", bucket="plate")

        # Continuous slim vertical aerospace curtain mullions + perimeter reveal frame
        self.box((0.0, 0.05, height * 0.5 - 0.08), (width, 0.22, 0.16), mullion_mat, bucket="mech")
        self.box((0.0, 0.05, -height * 0.5 + 0.08), (width, 0.22, 0.16), mullion_mat, bucket="mech")
        for ix in range(n_mullions_x + 1):
            mx = -width * 0.5 + (ix / max(1, n_mullions_x)) * width
            w_m = 0.14 if ix in (0, n_mullions_x) else 0.09
            d_m = 0.26 if ix in (0, n_mullions_x) else 0.20
            self.box((mx, 0.04, 0.0), (w_m, d_m, height), mullion_mat, bucket="mech")

        # Opaque dark obsidian architectural facade glaze set cleanly behind the mullion noses (ZERO translucent glass!)
        self.box((0.0, 0.08, 0.0), (width - 0.08, 0.04, height - 0.08), "mac_obsidian_glaze", bucket="plate")
        self.pop_xform()

    # -- Override Finalization for Extended 24-Slot Macro Materials + UV Quads --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in MACRO_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MACRO_BUCKETS[bucket]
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

        # Clean box-projected UVs (1m = 0.25 UV scale for macro scale)
        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
                else:
                    lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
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

    def _build_uv_quads_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        all_quads = list(self.atlas_quads) + list(self.uv_quads)
        if not all_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in all_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = MACRO_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in MACRO_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(theme_mats)
        if uv_obj is not None:
            bucket_objs.append(uv_obj)

        if not bucket_objs:
            raise RuntimeError(f"MacroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [MACRO_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            bpy.data.meshes.remove(old_same)
        mesh.name = self.name
        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# HELPER GEOMETRY GENERATORS FOR CURVED ARCHITECTURAL SECTIONS
# ===========================================================================
def _chamfer_rect_ring(
    cx: float, cy: float, z: float, sx: float, sy: float, cut: float
) -> list[tuple[float, float, float]]:
    hx, hy = sx * 0.5, sy * 0.5
    c = min(cut, hx * 0.45, hy * 0.45)
    return [
        (cx - hx + c, cy - hy, z), (cx + hx - c, cy - hy, z),
        (cx + hx, cy - hy + c, z), (cx + hx, cy + hy - c, z),
        (cx + hx - c, cy + hy, z), (cx - hx + c, cy + hy, z),
        (cx - hx, cy + hy - c, z), (cx - hx, cy - hy + c, z),
    ]


def _airfoil_prow_ring(
    cx: float, cy: float, z: float, half_w: float, nose_y: float, tail_y: float, split_gap: float = 0.0
) -> list[tuple[float, float, float]]:
    """8-point sculpted aerodynamic prow cross-section pointing toward -Y."""
    return [
        (cx - split_gap * 0.5, cy + nose_y, z),
        (cx + split_gap * 0.5, cy + nose_y, z),
        (cx + half_w * 0.72, cy + nose_y * 0.52 + tail_y * 0.48, z),
        (cx + half_w, cy + tail_y * 0.78, z),
        (cx + half_w * 0.88, cy + tail_y, z),
        (cx - half_w * 0.88, cy + tail_y, z),
        (cx - half_w, cy + tail_y * 0.78, z),
        (cx - half_w * 0.72, cy + nose_y * 0.52 + tail_y * 0.48, z),
    ]


# ===========================================================================
# FAMILY 1: SWEEPING MULTI-STOREY STRUCTURAL GESTURES (6)
# ===========================================================================

def build_mac_flared_mega_buttress_32m(b: MacroBuilder) -> None:
    """1. Continuous 32m-tall (8 storeys) sweeping flared curved corner mega-buttress pylon."""
    H = 32.0
    # Continuous hyperbolic concave flare curve: wide grounded footing -> sleek upper aerospace blade!
    n_sec = 14
    main_secs = []
    cheek_l_secs = []
    cheek_r_secs = []
    spine_secs = []
    for i in range(n_sec + 1):
        t = i / n_sec
        z = t * H
        flare = (1.0 - t) ** 2.15
        # Width tapers 7.4m -> 3.0m; front nose sweeps from Y=-9.6m -> Y=-2.2m; rear sits flush at Y=+2.0m
        w = 3.0 + 4.4 * flare
        y_front = -2.2 - 7.4 * flare
        y_rear = 2.0
        cy = (y_front + y_rear) * 0.5
        d = y_rear - y_front
        main_secs.append(_chamfer_rect_ring(0.0, cy, z, w, d, cut=0.55 + 0.45 * flare))

        # Sculpted flanking side armor blades creating deep stepped architectural shadow grooves
        cw = 0.85 + 0.55 * flare
        cd = d * 0.72
        ccy = y_front + cd * 0.55 + 0.4
        for sign, target in ((-1.0, cheek_l_secs), (1.0, cheek_r_secs)):
            target.append(_chamfer_rect_ring(sign * (w * 0.5 + cw * 0.25), ccy, z, cw, cd, cut=0.18))

        # Recessed leading-edge dorsal titanium keel & hairline cyan light channel running all 32m!
        spine_secs.append(_chamfer_rect_ring(0.0, y_front - 0.16, z, 0.72 + 0.40 * flare, 0.58, cut=0.14))

    b.loft_sections(main_secs, mat="mk_armor_hull", bucket="macro_heavy")
    b.loft_sections(cheek_l_secs, mat="mk_steel_frame", bucket="macro_sweep")
    b.loft_sections(cheek_r_secs, mat="mk_steel_frame", bucket="macro_sweep")
    b.loft_sections(spine_secs, mat="mk_gunmetal", bucket="macro_sweep")

    # Continuous hairline cyan edge-light spine tracing the sweeping 32m curve!
    light_secs = []
    for i in range(n_sec + 1):
        t = i / n_sec
        z = 0.8 + t * (H - 1.4)
        flare = (1.0 - t) ** 2.15
        yf = -2.2 - 7.4 * flare - 0.46
        light_secs.append(_chamfer_rect_ring(0.0, yf, z, 0.16, 0.08, cut=0.02))
    b.loft_sections(light_secs, mat="mk_emissive_cyan", bucket="raw")

    # Grounded heavy concrete-and-gunmetal structural footing shoe + subtle -2m anchor plinth
    b.chamfer_box((0.0, -3.6, 0.55), (8.4, 12.2, 1.10), cut=0.95, mat="mk_concrete", bucket="macro_heavy")
    b.chamfer_box((0.0, -3.6, 1.35), (7.8, 11.4, 0.55), cut=0.80, mat="mk_gunmetal", bucket="heavy")

    # 3 Sculpted structural horizontal collar ribs clamping the 32m sweep at Z = 9m, 18m, 26m
    for zc in (9.0, 18.0, 26.0):
        t = zc / H
        fl = (1.0 - t) ** 2.15
        w = 3.0 + 4.4 * fl
        yf = -2.2 - 7.4 * fl
        d = 2.0 - yf
        b.chamfer_box((0.0, (yf + 2.0) * 0.5, zc), (w + 1.5, d + 0.55, 1.15), cut=0.55, mat="mk_gunmetal", bucket="heavy")
        b.box((0.0, yf - 0.30, zc), (w * 0.72, 0.14, 0.16), "mk_emissive_amber", bucket="raw")

    # Top sleek angled aero brow cap (Z = 32m)
    b.chamfer_box((0.0, -0.1, H + 0.45), (3.8, 4.9, 0.90), cut=0.45, mat="mk_gunmetal", bucket="heavy")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Flared base diagonal blast braces & hydraulic load-transfer actuators
    for sx in (-2.4, 2.4):
        b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx, -8.8, 1.1), rot_deg=(0.0, 0.0, 0.0), scale=1.25)
        b.stamp_micro("mk_hydraulic_actuator", loc=(sx * 1.45, -6.2, 3.8), rot_deg=(0.0, -52.0, 90.0), scale=1.15)
        b.stamp_micro("mk_corner_bumper_4m", loc=(sx * 1.62, -7.8, 1.1), rot_deg=(0.0, 0.0, 45.0 if sx > 0 else -45.0), scale=1.1)
    # Continuous vertical conduit risers climbing both recessed flank channels (Z = 3..27m)
    for sx in (-1.0, 1.0):
        for z_r in (4.0, 9.5, 15.0, 20.5, 25.5):
            t = z_r / H
            fl = (1.0 - t) ** 2.15
            w = 3.0 + 4.4 * fl
            yf = -2.2 - 7.4 * fl
            b.stamp_micro(
                "mk_conduit_riser_4m",
                loc=(sx * (w * 0.5 + 0.32), yf + 1.8 + 1.2 * fl, z_r),
                rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0),
                scale=1.05,
            )
    # Clamping gusset nodes & collar bands at structural rib transitions
    for zc in (9.0, 18.0, 26.0):
        t = zc / H
        fl = (1.0 - t) ** 2.15
        w = 3.0 + 4.4 * fl
        yf = -2.2 - 7.4 * fl
        for sx in (-1.0, 1.0):
            b.stamp_micro("mk_gusset_node_cluster", loc=(sx * (w * 0.5 + 0.55), yf + 0.75, zc), scale=1.15)
            b.stamp_micro("mk_aero_shroud_fin_4m", loc=(sx * (w * 0.5 + 0.40), yf + 0.45, zc - 2.0), rot_deg=(0.0, 0.0, -18.0 if sx > 0 else 18.0), scale=1.15)
    # Uplighting caged floodlight banks grazing up the sweeping 32m curve!
    for sx in (-1.6, 1.6):
        b.stamp_micro("mk_floodlight_bank", loc=(sx, -9.85, 1.12), rot_deg=(48.0, 0.0, 0.0), scale=1.05)

    # Wave 6F Tier-3 Structural Buttress Splice Plates, Gusset Ribs, Anchor Flanges & Utility Conduits
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Heavy footing anchor flanges & recessed hex-bolt splice plates at concrete shoe
        t3.add_machined_anchor_flange(
            a, center=(sx * 3.1, -6.2, 1.62), outer_r=0.58, inner_r=0.32, height=0.14,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        for zc in (9.0, 18.0, 26.0):
            t = zc / H
            fl = (1.0 - t) ** 2.15
            w = 3.0 + 4.4 * fl
            yf = -2.2 - 7.4 * fl
            t3.add_gusset_bracket_rib(
                a, center=(sx * (w * 0.5 + 0.35), yf + 1.2, zc - 0.85), length=0.72, height=0.78, thick=0.06, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * (w * 0.5 + 0.55), yf + 1.6, zc), width=0.82, height=0.64, thick=0.036,
                cols=3, rows=2, bolt_r=0.020, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # 2. Flank pressure-equalization louvers, flanged drainage elbows & braided conduit loom
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 3.2, -3.5, 5.2), width=1.60, height=0.85, depth=0.12,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 2.4, 1.5, 3.2), pipe_r=0.14, bend_r=0.34, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(sx * 2.2, -6.4, 2.2), p1=(sx * 2.0, -4.8, 8.0),
            p2=(sx * 1.8, -3.4, 15.0), p3=(sx * 1.7, -2.5, 22.0),
            radius=0.055, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
    # 3. Footing utility NEMA junction box & upper aero brow coping drip trim
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -9.2, 2.2), width=0.42, height=0.34, depth=0.12, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
    )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -2.35, H + 0.84), length=3.4, width=0.36, height=0.09, joints=2,
        coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )


def build_mac_battered_arcology_wall_28m(b: MacroBuilder) -> None:
    """2. Continuous 7-storey (28m) sloped 15-deg brutalist/aerospace arcology wall w/ vertical canyon glazing."""
    W, H = 16.0, 28.0
    slope = math.tan(math.radians(14.0))  # ~0.249m setback per meter of height (~7.0m total rake!)

    # Solid sloped monolithic backing core (leaves deep 1.8m vertical canyon glazing reveals!)
    core_bot = [(-W * 0.5, -3.4), (W * 0.5, -3.4), (W * 0.5, 4.2), (-W * 0.5, 4.2)]
    core_top = [(-W * 0.5, -3.4 + H * slope), (W * 0.5, -3.4 + H * slope), (W * 0.5, 4.2), (-W * 0.5, 4.2)]
    b.tapered_prism(core_bot, core_top, 0.0, H, mat="mk_concrete", bucket="macro_heavy")

    # 3 Massive continuous 7-storey sloping armored pylon ribs framing 2 deep vertical canyon glazing slots!
    for px, pw in ((-6.3, 3.4), (0.0, 3.2), (6.3, 3.4)):
        y_b = -4.65
        y_t = y_b + H * slope
        p_bot = [(px - pw * 0.5, y_b), (px + pw * 0.5, y_b), (px + pw * 0.44, -2.6), (px - pw * 0.44, -2.6)]
        p_top = [(px - pw * 0.42, y_t), (px + pw * 0.42, y_t), (px + pw * 0.44, -2.6 + H * slope), (px - pw * 0.44, -2.6 + H * slope)]
        b.tapered_prism(p_bot, p_top, 0.0, H, mat="mk_armor_hull", bucket="macro_heavy")
        # Continuous dark bevelled chamfer spine along each sloping pier
        s_bot = [(px - 0.34, y_b - 0.16), (px + 0.34, y_b - 0.16), (px + 0.42, y_b + 0.25), (px - 0.42, y_b + 0.25)]
        s_top = [(px - 0.28, y_t - 0.16), (px + 0.28, y_t - 0.16), (px + 0.36, y_t + 0.25), (px - 0.36, y_t + 0.25)]
        b.tapered_prism(s_bot, s_top, 0.5, H - 0.5, mat="mk_gunmetal", bucket="macro_sweep")

    # 2 Deep Recessed Multi-Floor Vertical Canyon Curtain-Glazing Slots (spanning Z = 2..26m continuously!)
    for cx in (-3.15, 3.15):
        # Lower continuous 3-storey vertical glazed canyon (Z = 2.0..11.2m)
        z_lo = 6.6
        b.curtain_glass_bay(
            (cx, -3.75 + z_lo * slope, z_lo), 3.10, 9.0, depth=1.15,
            n_mullions_x=2, n_decks_z=3, facing="-Y", tilt_x_deg=-14.0, lit_mask=(1, 0, 1),
        )
        # Upper continuous 4-storey vertical glazed canyon (Z = 14.0..26.0m)
        z_hi = 20.0
        b.curtain_glass_bay(
            (cx, -3.75 + z_hi * slope, z_hi), 3.10, 11.8, depth=1.15,
            n_mullions_x=2, n_decks_z=4, facing="-Y", tilt_x_deg=-14.0, lit_mask=(1, 1, 0, 1),
        )

    # 2 Deep Horizontal Mechanical Shadow-Reveal Galleries at Z = 12.2m & Z = 26.8m (breaks verticality purposefully!)
    for zg, gh in ((12.2, 2.6), (26.8, 2.2)):
        yg = -4.25 + zg * slope
        b.chamfer_box((0.0, yg + 0.5, zg - gh * 0.5), (W + 0.3, 1.8, 0.42), cut=0.14, mat="mk_gunmetal", bucket="heavy", axis="X")
        b.chamfer_box((0.0, yg + 0.2, zg + gh * 0.5), (W + 0.3, 1.8, 0.42), cut=0.14, mat="mk_gunmetal", bucket="heavy", axis="X")
        b.box((0.0, yg - 0.38, zg - gh * 0.5), (W - 1.2, 0.08, 0.10), "mk_emissive_cyan", bucket="raw")

    # Heavy sloped armored base plinth apron
    b.chamfer_box((0.0, -4.1, 0.8), (W + 0.4, 2.4, 1.6), cut=0.25, mat="mk_gunmetal", bucket="macro_heavy", axis="X")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # HVAC louver intake bays recessed into the Z=12.2m shadow-reveal mechanical gallery!
    for lx in (-4.0, 0.0, 4.0):
        b.stamp_micro("mk_hvac_louver_bay_4m", loc=(lx, -3.95 + 12.2 * slope, 11.05), scale=(0.94, 1.0, 0.92))
    # Cantilevered maintenance balconies perched at the mechanical gallery & upper deck!
    b.stamp_micro("mk_maint_balcony_4m", loc=(-3.15, -4.45 + 11.1 * slope, 11.10), scale=0.95)
    b.stamp_micro("mk_maint_balcony_4m", loc=(+3.15, -4.45 + 25.8 * slope, 25.80), scale=0.95)
    # Ablative hexagonal ceramic heat-shield tile arrays armoring the sloping lower battered skirt!
    for tx in (-6.3, 0.0, 6.3):
        b.stamp_micro("mk_thermal_tile_array", loc=(tx, -4.55 + 4.4 * slope, 4.4), rot_deg=(-14.0, 0.0, 0.0), scale=1.08)
        b.stamp_micro("mk_thermal_tile_array", loc=(tx, -4.55 + 18.0 * slope, 18.0), rot_deg=(-14.0, 0.0, 0.0), scale=0.95)
    # Armored parapet caps crowning the top sloped brow (Z = 28m) + floodlights!
    for px in (-6.0, -2.0, 2.0, 6.0):
        b.stamp_micro("mk_parapet_cap_4m", loc=(px, -4.15 + H * slope, H), scale=1.0)
    for fx in (-6.3, 6.3):
        b.stamp_micro("mk_floodlight_bank", loc=(fx, -4.95, 1.6), rot_deg=(42.0, 0.0, 0.0), scale=1.0)

    # Wave 6F Tier-3 Battered Arcology Wall Industrial Galleries, Cooling Louvers & Anchor Splice Hardware
    a = t3.Tier3Adapter(b)
    for px in (-6.3, 0.0, 6.3):
        # 1. Sloped pier recessed hex-bolt armor splice plates & gusset ribs at mechanical galleries
        for zg in (6.0, 12.2, 20.0):
            yg = -4.65 + zg * slope
            t3.add_recessed_hex_bolt_plate(
                a, center=(px, yg - 0.06, zg), width=0.92, height=0.68, thick=0.036,
                cols=3, rows=2, bolt_r=0.020, rot=(math.radians(90.0 - 14.0), 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_gusset_bracket_rib(
            a, center=(px, -4.15 + 12.2 * slope, 11.4), length=0.75, height=0.68, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 2. Mechanical gallery angled louver vent grilles, cooling fin heatsinks & coping drip trims
    for lx in (-3.15, 3.15):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -3.75 + 12.2 * slope, 12.2), width=2.40, height=1.15, depth=0.14,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(lx, -3.75 + 26.8 * slope, 26.8), width=2.20, depth=0.22, height=1.05, fin_count=14,
            rot=(0.0, 0.0, 0.0), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(lx, -4.25 + 12.2 * slope, 12.2), pipe_r=0.14, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -4.15 + H * slope, H + 0.05), length=15.4, width=0.48, height=0.10, joints=4,
        coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -4.85, 1.25), width=0.40, height=0.32, depth=0.12, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
    )


def build_mac_diagrid_exoskeleton_24m(b: MacroBuilder) -> None:
    """3. Continuous 6-storey (24m) sweeping curved diamond-diagrid titanium mega-frame over curtain glazing."""
    W, H = 16.0, 24.0
    curve_bulge = 1.65  # Gentle architectural convex facade bow toward -Y!

    def _surf_y(x: float) -> float:
        u = x / (W * 0.5)
        return -2.4 - curve_bulge * (1.0 - u * u)

    # Curved multi-faceted recessed curtain-wall glazing skin (4 curved vertical segments spanning all 24m!)
    n_seg = 4
    seg_w = W / n_seg
    for i in range(n_seg):
        x0 = -W * 0.5 + i * seg_w
        x1 = x0 + seg_w
        xm = (x0 + x1) * 0.5
        y0, y1 = _surf_y(x0), _surf_y(x1)
        ym = (y0 + y1) * 0.5 + 0.72
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        seg_len = math.hypot(x1 - x0, y1 - y0)
        b.push_xform(Matrix.Translation(Vector((xm, ym, H * 0.5))) @ Matrix.Rotation(math.radians(ang), 4, "Z"))
        b.curtain_glass_bay(
            (0.0, 0.0, 0.0), seg_len - 0.12, H - 0.8, depth=1.25,
            n_mullions_x=2, n_decks_z=6, facing="-Y",
            lit_mask=(1, 1, 0, 1, 1, 0) if i % 2 == 0 else (0, 1, 1, 0, 1, 1),
        )
        b.pop_xform()

    # Solid curved structural transfer core slabs at Z=0, Z=12m, Z=24m
    for z_ring, h_ring in ((0.45, 0.90), (12.0, 0.75), (H - 0.45, 0.90)):
        pts_2d = []
        for k in range(9):
            xk = -W * 0.5 + W * (k / 8.0)
            pts_2d.append((xk, _surf_y(xk) - 0.18))
        pts_2d.extend([(W * 0.5, 2.4), (-W * 0.5, 2.4)])
        b.extrude_poly(pts_2d, h_ring, axis="Z", center=(0.0, 0.0, z_ring), mat="mk_gunmetal", bucket="macro_heavy")

    # Sweeping 2x2 Giant Diamond-Diagrid Titanium Mega-Chords (each diamond spans 3 FULL storeys = 12m!)
    # Nodes at X in (-8, -4, 0, +4, +8) and Z in (0, 6, 12, 18, 24)
    def _node_pt(x: float, z: float) -> tuple[float, float, float]:
        return (x, _surf_y(x) - 0.12, z)

    diag_edges = [
        # Lower 3-storey diamond tier (Z = 0 -> 6 -> 12)
        ((-8.0, 0.0), (-4.0, 6.0)), ((0.0, 0.0), (-4.0, 6.0)),
        ((0.0, 0.0), (4.0, 6.0)), ((8.0, 0.0), (4.0, 6.0)),
        ((-4.0, 6.0), (-8.0, 12.0)), ((-4.0, 6.0), (0.0, 12.0)),
        ((4.0, 6.0), (0.0, 12.0)), ((4.0, 6.0), (8.0, 12.0)),
        # Upper 3-storey diamond tier (Z = 12 -> 18 -> 24)
        ((-8.0, 12.0), (-4.0, 18.0)), ((0.0, 12.0), (-4.0, 18.0)),
        ((0.0, 12.0), (4.0, 18.0)), ((8.0, 12.0), (4.0, 18.0)),
        ((-4.0, 18.0), (-8.0, 24.0)), ((-4.0, 18.0), (0.0, 24.0)),
        ((4.0, 18.0), (0.0, 24.0)), ((4.0, 18.0), (8.0, 24.0)),
    ]
    for (x0, z0), (x1, z1) in diag_edges:
        p0, p1 = _node_pt(x0, z0), _node_pt(x1, z1)
        b.beam(p0, p1, 0.68, 0.84, "mk_armor_hull", bucket="macro_sweep")
        # Outer dark titanium flange cap along every diagonal chord
        p0f = (p0[0], p0[1] - 0.24, p0[2])
        p1f = (p1[0], p1[1] - 0.24, p1[2])
        b.beam(p0f, p1f, 0.34, 0.22, "mk_gunmetal", bucket="plate")
        # Mid-chord collar sleeve stamped from `micro_kit`!
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5 - 0.08, (p0[2] + p1[2]) * 0.5)
        slope_deg = math.degrees(math.atan2(x1 - x0, z1 - z0))
        b.stamp_micro("mk_column_collar_band", loc=mid, rot_deg=(0.0, slope_deg, 0.0), scale=0.92)

    # Outer edge vertical shear spine columns
    for sx in (-W * 0.5, W * 0.5):
        b.chamfer_box((sx, _surf_y(sx) + 0.5, H * 0.5), (1.10, 1.80, H), cut=0.22, mat="mk_steel_frame", bucket="macro_heavy")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Multi-axis riveted gusset node clusters at EVERY diamond intersection!
    diag_nodes = [
        (-8.0, 0.6), (0.0, 0.6), (8.0, 0.6),
        (-4.0, 6.0), (4.0, 6.0),
        (-8.0, 12.0), (0.0, 12.0), (8.0, 12.0),
        (-4.0, 18.0), (4.0, 18.0),
        (-8.0, 23.4), (0.0, 23.4), (8.0, 23.4),
    ]
    for nx, nz in diag_nodes:
        b.stamp_micro("mk_gusset_node_cluster", loc=(nx, _surf_y(nx) - 0.14, nz), scale=1.18)

    # Swept aerodynamic edge fins flanking the diagrid frame
    for sx in (-1.0, 1.0):
        for zf in (2.0, 8.0, 14.0, 20.0):
            b.stamp_micro(
                "mk_aero_shroud_fin_4m",
                loc=(sx * (W * 0.5 + 0.35), _surf_y(sx * W * 0.5) - 0.15, zf),
                rot_deg=(0.0, 0.0, -14.0 if sx > 0 else 14.0),
                scale=(1.0, 1.15, 1.25),
            )
    # Recessed indirect light coves & horizontal pipe manifold tucked at the Z=12m mechanical band
    for lx in (-4.0, 4.0):
        b.stamp_micro("mk_light_cove_4m", loc=(lx, _surf_y(lx) - 0.10, 12.0), rot_deg=(180.0, 0.0, 0.0), scale=0.95)
        b.stamp_micro("mk_pipe_bundle_4m", loc=(lx, _surf_y(lx) + 0.45, 12.0), scale=0.92)

    # Wave 6F Tier-3 Diagrid Node Splice Plates, Tension Gussets, Anchor Flanges & Mechanical Band Details
    a = t3.Tier3Adapter(b)
    # 1. Heavy bolted splice plates & gusset brackets at key diamond-diagrid nodes
    for nx, nz in ((-4.0, 6.0), (4.0, 6.0), (0.0, 12.0), (-4.0, 18.0), (4.0, 18.0)):
        ny = _surf_y(nx) - 0.30
        t3.add_recessed_hex_bolt_plate(
            a, center=(nx, ny, nz), width=0.88, height=0.88, thick=0.04, cols=3, rows=3, bolt_r=0.022,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(nx, ny + 0.35, nz - 0.55), length=0.68, height=0.62, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 2. Shear column base machined anchor flanges, mechanical band louvers & flanged conduit elbows
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * W * 0.5, _surf_y(sx * W * 0.5) + 0.5, 0.92), outer_r=0.62, inner_r=0.35, height=0.14,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 4.0, _surf_y(sx * 4.0) + 0.10, 12.0), width=2.10, height=0.65, depth=0.12,
            blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 6.8, _surf_y(sx * 6.8) + 0.35, 12.0), pipe_r=0.14, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, _surf_y(0.0) + 0.6, H - 0.02), length=15.2, width=0.44, height=0.10, joints=4,
        coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, _surf_y(0.0) - 0.08, 1.25), width=0.38, height=0.30, depth=0.11, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
    )


def build_mac_curved_prow_spine_32m(b: MacroBuilder) -> None:
    """4. Continuous 8-storey (32m) sculpted aerodynamic curved knife-edge building prow w/ glass atrium slit."""
    H = 32.0
    n_sec = 16
    left_secs = []
    right_secs = []
    # Fluid starship-bow forward sweep: bows gracefully forward (-Y) as it rises!
    for i in range(n_sec + 1):
        t = i / n_sec
        z = t * H
        bow_fwd = -2.4 * math.sin(t * math.pi * 0.85) - 1.4 * t
        half_w = 5.6 - 1.3 * (t ** 1.4)
        nose_y = -6.8 + bow_fwd
        tail_y = 4.2
        slit_half = 1.05 + 0.35 * math.sin(t * math.pi)
        # Left swept curved wing-cheek
        left_secs.append([
            (-slit_half, nose_y, z),
            (-slit_half, nose_y + 2.4, z),
            (-half_w * 0.72, tail_y, z),
            (-half_w, tail_y - 0.6, z),
            (-half_w * 0.86, nose_y * 0.45 + tail_y * 0.55, z),
            (-half_w * 0.42, nose_y + 0.55, z),
        ])
        # Right swept curved wing-cheek (mirror CW -> keep CCW winding!)
        right_secs.append([
            (slit_half, nose_y + 2.4, z),
            (slit_half, nose_y, z),
            (half_w * 0.42, nose_y + 0.55, z),
            (half_w * 0.86, nose_y * 0.45 + tail_y * 0.55, z),
            (half_w, tail_y - 0.6, z),
            (half_w * 0.72, tail_y, z),
        ])

    b.loft_sections(left_secs, mat="mk_armor_hull", bucket="macro_sweep")
    b.loft_sections(right_secs, mat="mk_armor_hull", bucket="macro_sweep")

    # Continuous glowing hairline cyan knife-edge trims framing the soaring vertical atrium slit!
    for sign in (-1.0, 1.0):
        trim_s = []
        for i in range(n_sec + 1):
            t = i / n_sec
            z = 0.6 + t * (H - 1.2)
            bow_fwd = -2.4 * math.sin(t * math.pi * 0.85) - 1.4 * t
            nose_y = -6.8 + bow_fwd
            slit_half = 1.05 + 0.35 * math.sin(t * math.pi)
            trim_s.append(_chamfer_rect_ring(sign * (slit_half + 0.14), nose_y - 0.08, z, 0.16, 0.22, cut=0.03))
        b.loft_sections(trim_s, mat="mk_emissive_cyan", bucket="raw")

    # Soaring 30m-tall Recessed Vertical Glass Atrium Slit right down the curved prow nose!
    b.curtain_glass_bay(
        (0.0, -5.6, H * 0.5), 2.75, H - 1.6, depth=2.6,
        n_mullions_x=2, n_decks_z=8, facing="-Y",
        lit_mask=(1, 1, 0, 1, 1, 1, 0, 1),
    )

    # Solid rear structural core uniting left & right prow cheeks seamlessly
    b.chamfer_box((0.0, 2.2, H * 0.5), (9.2, 4.4, H), cut=0.8, mat="mk_gunmetal", bucket="macro_heavy")
    # Sweeping prow crown fin hood capping Z = 32m
    b.chamfer_box((0.0, -2.0, H + 0.55), (8.6, 13.4, 1.10), cut=0.95, mat="mk_gunmetal", bucket="macro_heavy")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Exposed Warren trusses spanning INSIDE the glowing vertical atrium slit!
    for zt in (8.5, 16.5, 24.5):
        b.stamp_micro("mk_warren_truss_4m", loc=(0.0, -6.2, zt), scale=(0.68, 0.90, 0.90))
    # Cascading aerodynamic shroud fins along both swept prow shoulders!
    for sx in (-1.0, 1.0):
        for i, zf in enumerate((2.0, 7.5, 13.0, 18.5, 24.0)):
            t = zf / H
            hw = 5.6 - 1.3 * (t ** 1.4)
            b.stamp_micro(
                "mk_aero_shroud_fin_4m",
                loc=(sx * (hw - 0.1), -0.5 - 1.4 * math.sin(t * math.pi), zf),
                rot_deg=(0.0, 0.0, -62.0 if sx > 0 else 62.0),
                scale=(1.05, 1.25, 1.25),
            )
        # Rear conduit risers & collar bands
        for zr in (4.0, 12.0, 20.0, 26.0):
            b.stamp_micro("mk_conduit_riser_4m", loc=(sx * 4.75, 2.8, zr), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0))
        # Prow crest laser beacon arms & base floodlight banks
        b.stamp_micro("mk_laser_beacon_arm", loc=(sx * 1.45, -8.2, H - 1.4), scale=1.2)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 2.2, -7.2, 0.1), rot_deg=(48.0, 0.0, 0.0))

    # Wave 6F Tier-3 Curved Prow Spine Structural Splice Plates, Cooling Banks & Utility Risers
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Heavy rear structural core splice bolt plates & shoulder gusset brackets
        for zs in (6.0, 14.0, 22.0, 29.0):
            t = zs / H
            hw = 5.6 - 1.3 * (t ** 1.4)
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * (hw - 0.4), 1.6, zs), width=0.86, height=0.64, thick=0.036,
                cols=3, rows=2, bolt_r=0.020, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_gusset_bracket_rib(
                a, center=(sx * 1.35, -5.8, zs), length=0.64, height=0.58, thick=0.05, flange_w=0.14,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        # 2. Prow flank cooling-fin heatsinks, exhaust louvers & braided telemetry looms
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 4.55, 2.2, 10.5), width=2.20, depth=0.22, height=1.10, fin_count=14,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 4.55, 2.2, 24.5), width=2.20, height=1.05, depth=0.13,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_braided_hose_loom(
            a, p0=(sx * 3.6, 3.8, 3.0), p1=(sx * 3.6, 4.1, 12.0),
            p2=(sx * 3.6, 4.1, 21.0), p3=(sx * 3.6, 3.8, 29.0),
            radius=0.055, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        # 3. Crown hood Fresnel beacons
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 3.4, -7.8, H + 1.12), radius=0.12, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -8.4, H + 1.05), length=7.6, width=0.42, height=0.09, joints=3,
        coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )


def build_mac_monumental_arch_portal_20m(b: MacroBuilder) -> None:
    """5. Breathtaking 5-storey (20m tall x 24m wide) pointed/parabolic civic & starport entry arch portal."""
    W, D, H = 24.0, 12.0, 20.0
    clear_half_w = 7.4   # 14.8m clear monumental span!
    apex_z = 16.2        # 16.2m soaring parabolic apex clearance!

    # Twin battered monolithic entry piers flanking the grand portal (X = +/-9.6m)
    for sx in (-1.0, 1.0):
        px = sx * 9.7
        p_bot = [(px - 2.6, -D * 0.5), (px + 2.6, -D * 0.5), (px + 2.4, D * 0.5), (px - 2.4, D * 0.5)]
        p_top = [(px - 2.1, -D * 0.44), (px + 2.1, -D * 0.44), (px + 2.1, D * 0.44), (px - 2.1, D * 0.44)]
        b.tapered_prism(p_bot, p_top, 0.0, H, mat="mk_armor_hull", bucket="macro_heavy")
        # Angled outer architectural fin buttress wing on each pier
        b.chamfer_box((sx * 11.8, -0.4, H * 0.44), (1.35, D * 0.72, H * 0.88), cut=0.35, mat="mk_steel_frame", bucket="macro_heavy")
        # Recessed vertical glowing monument light slot on pier front face
        b.box((px, -D * 0.48, H * 0.46), (0.28, 0.14, H * 0.76), "mk_emissive_cyan", bucket="raw")
        # Heavy concrete pier plinth shoe
        b.chamfer_box((px, 0.0, 0.65), (5.8, D + 0.8, 1.30), cut=0.55, mat="mk_concrete", bucket="macro_heavy")

    # Soaring Pointed-Parabolic Arch Vault Curve (25 smooth curve samples across the 14.8m span!)
    arch_pts = []
    n_arch = 24
    for i in range(n_arch + 1):
        u = -1.0 + 2.0 * (i / n_arch)  # -1..+1
        x = u * (clear_half_w + 1.35)
        # Sleek pointed parabolic aerospace arch profile!
        z = apex_z * (1.0 - (abs(u) ** 1.72)) + 1.1
        arch_pts.append((x, z))

    # Main continuous sculpted parabolic arch barrel (deep 10.6m vaulted soffit!)
    b.sweep_arch_ribbon(arch_pts, thickness_radial=2.10, depth_y=10.6, y_center=0.0, mat="mk_armor_hull", bucket="macro_heavy", chamfer=0.28)
    # Recessed inner dark titanium acoustic vault liner + 5 stepped coffer arch ribs!
    inner_pts = [(x * 0.94, max(0.8, z - 0.85)) for x, z in arch_pts]
    for ry in (-4.4, -2.2, 0.0, 2.2, 4.4):
        b.sweep_arch_ribbon(inner_pts, thickness_radial=0.72, depth_y=0.55, y_center=ry, mat="mk_gunmetal", bucket="macro_sweep", chamfer=0.08)
    # Warm golden architectural soffit light ribbon tracing the full parabolic arch!
    light_pts = [(x * 0.92, max(1.2, z - 1.15)) for x, z in arch_pts[2:-2]]
    for ry in (-3.3, 3.3):
        b.sweep_arch_ribbon(light_pts, thickness_radial=0.14, depth_y=0.16, y_center=ry, mat="mk_emissive_warm", bucket="raw")

    # Sculpted upper portal crown lintel & stepped architectural spandrel (Z = 16.5..20.0m)
    b.chamfer_box((0.0, 0.0, 18.6), (W + 0.6, D * 0.92, 2.85), cut=0.55, mat="mk_gunmetal", bucket="macro_heavy", axis="X")
    b.chamfer_box((0.0, -D * 0.44, 17.5), (16.2, 1.30, 1.35), cut=0.25, mat="mk_armor_hull", bucket="heavy", axis="X")
    # Ceremonial grand portal threshold floor deck (Z = 0.0..0.35m)
    b.chamfer_box((0.0, 0.0, 0.16), (W + 1.2, D + 2.4, 0.32), cut=0.16, mat="mk_concrete", bucket="heavy", axis="X")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Vaulted arch rib knees seated FLUSH at the lower inner springing corners (zero floating protrusion!)
    for sx in (-1.0, 1.0):
        for yk in (-4.4, -1.6, 1.6, 4.4):
            b.stamp_micro(
                "mk_arch_rib_knee_4m",
                loc=(sx * (clear_half_w + 1.35), yk, 0.32),
                rot_deg=(0.0, 0.0, 180.0 if sx > 0 else 0.0),
                scale=(0.82, 1.05, 1.25),
            )
        # Heavy armored corner bumpers protecting the monumental pier bases!
        b.stamp_micro("mk_corner_bumper_4m", loc=(sx * 7.25, -D * 0.50, 0.32), rot_deg=(0.0, 0.0, 45.0 if sx < 0 else -45.0), scale=1.25)
        b.stamp_micro("mk_corner_bumper_4m", loc=(sx * 11.8, -D * 0.46, 0.32), rot_deg=(0.0, 0.0, -45.0 if sx < 0 else 45.0), scale=1.25)
        # Caged floodlight banks grazing the monumental arch soffit & pier flanks!
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 7.8, -D * 0.52, 11.4), rot_deg=(-22.0, 0.0, -18.0 if sx > 0 else 18.0), scale=1.18)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 9.7, -D * 0.54, 1.32), rot_deg=(54.0, 0.0, 0.0), scale=1.15)
        # Guidance bollards flanking the grand ceremonial plaza portal!
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx * 6.5, -D * 0.58, 0.32), scale=1.1)
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx * 6.5, +D * 0.58, 0.32), scale=1.1)

    # Overhead Warren-truss structural canopy beam + crisp `HANGAR BAY 01` signage atlas housing!
    b.stamp_micro_line("mk_warren_truss_4m", (-4.2, -D * 0.45, 16.5), (4.2, -D * 0.45, 16.5), count=3, scale=1.05)
    b.stamp_micro("mk_holo_sign_housing", loc=(0.0, -D * 0.52, 17.55), scale=1.65)
    # Recessed runway/transit alignment guide strips down the grand portal floor!
    for ty in (-3.6, 0.0, 3.6):
        b.stamp_micro("mk_taxiway_guide_strip", loc=(0.0, ty, 0.32), rot_deg=(0.0, 0.0, 90.0), scale=1.15)

    # Wave 6F Tier-3 Monumental Arch Portal Infrastructure (14.8m x 16.2m parabolic portal 100% OPEN & unobstructed!)
    a = t3.Tier3Adapter(b)
    # 1. Flush grated threshold drainage trenches across both portal approaches (Y = ±5.8m, Z = 0.32m)
    for sy in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            a, center=(0.0, sy * 5.8, 0.315), length=12.4, width=0.46, depth=0.08, bar_pitch=0.15,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Pier base anchor flanges, splice plates, security keypads, junction boxes & arch-spring gussets
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 9.7, -D * 0.44, 1.32), outer_r=0.68, inner_r=0.38, height=0.14,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        for zp in (4.5, 10.5, 15.5):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 12.15, -0.4, zp), width=0.92, height=0.68, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 7.6, -5.2, 16.4), length=0.88, height=0.78, thick=0.065, flange_w=0.18,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_keypad_access_terminal(
            a, center=(sx * 8.4, -D * 0.50, 1.85), width=0.24, height=0.34, depth=0.06,
            rot=(0.0, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
            scan_mat="emi_cyan", status_mat="emi_green",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 10.9, -D * 0.50, 2.05), width=0.38, height=0.30, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 9.7, +D * 0.46, 5.2), width=2.20, height=1.10, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    # 3. Crown lintel coping drip trim & Fresnel aviation warning strobes
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -D * 0.44, 19.92), length=23.2, width=0.52, height=0.10, joints=6,
        coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )


def build_mac_stepped_cantilever_spine_24m(b: MacroBuilder) -> None:
    """6. Dramatic asymmetric stair-stepped 6-storey (24m) cantilevered overhang wing stepping forward 3m every 2 floors."""
    W, H = 14.0, 24.0
    # 3 bold 2-storey tiers (Z=0..8, 8..16, 16..24) stepping aggressively outward toward -Y!
    tiers = [
        (0.0, 8.0, -4.0, 6.0, 11.4),   # Lower tier: Y = -4..+6
        (8.0, 16.0, -7.2, 6.0, 12.6),  # Mid tier: steps +3.2m forward to Y = -7.2!
        (16.0, 24.0, -10.4, 6.0, 13.8), # Upper tier: steps +6.4m total forward to Y = -10.4!
    ]
    for idx, (z0, z1, yf, yr, tw) in enumerate(tiers):
        zc = (z0 + z1) * 0.5
        yc = (yf + yr) * 0.5
        td = yr - yf
        # Main bold cantilevered armor wing hull
        b.chamfer_box((0.0, yc, zc), (tw, td, (z1 - z0) - 0.35), cut=0.55, mat="mk_armor_hull", bucket="macro_heavy", axis="X")
        # Heavy dark structural soffit transfer beam beneath each cantilevered nose!
        b.chamfer_box((0.0, yf + 1.8, z0 + 0.45), (tw + 0.35, 3.8, 0.85), cut=0.22, mat="mk_gunmetal", bucket="heavy", axis="X")
        # Deep recessed double-height panoramic prow curtain glazing across each cantilevered front!
        b.curtain_glass_bay(
            (0.0, yf - 0.02, zc + 0.35), tw - 2.4, (z1 - z0) - 2.0, depth=1.20,
            n_mullions_x=4, n_decks_z=2, facing="-Y", lit_mask=(1, 1) if idx != 1 else (1, 0),
        )
        # Warm/cyan hairline overhang accent under the cantilevered brow
        b.box((0.0, yf - 0.14, z0 + 0.25), (tw - 1.6, 0.12, 0.14), "mk_emissive_amber" if idx == 1 else "mk_emissive_cyan", bucket="raw")

    # Continuous Sweeping 22-degree Raked Side Exoskeleton Cheek-Blades tying ALL 3 steps into ONE cohesive wedge!
    for sx in (-1.0, 1.0):
        c_bot = [(sx * 5.8, -4.4), (sx * 6.9, -4.4), (sx * 6.9, 4.8), (sx * 5.8, 4.8)]
        c_top = [(sx * 6.6, -10.8), (sx * 7.6, -10.8), (sx * 7.6, 3.8), (sx * 6.6, 3.8)]
        b.tapered_prism(c_bot, c_top, 0.0, H, mat="mk_steel_frame", bucket="macro_heavy")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Exposed Warren trusses + diagonal blast braces + hydraulic sway struts under BOTH cantilever steps!
    for z_step, y_under, tw in ((8.0, -5.6, 12.0), (16.0, -8.8, 13.0)):
        # Twin longitudinal Warren trusses under the cantilever soffit!
        b.stamp_micro_line("mk_warren_truss_4m", (-3.8, y_under, z_step - 0.45), (3.8, y_under, z_step - 0.45), count=3, scale=0.95)
        for sx in (-4.4, 0.0, 4.4):
            b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx, y_under + 2.4, z_step - 3.6), rot_deg=(0.0, 0.0, 180.0), scale=1.18)
        for sx in (-2.4, 2.4):
            b.stamp_micro("mk_hydraulic_actuator", loc=(sx, y_under + 1.0, z_step - 1.8), rot_deg=(0.0, -40.0, 90.0), scale=1.1)
        b.stamp_micro("mk_pipe_bundle_4m", loc=(0.0, y_under + 1.35, z_step - 0.95), scale=1.05)

    # Maintenance balconies perched on the stepped flank shoulders + roof parapet caps
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_maint_balcony_4m", loc=(sx * 7.4, -3.5, 11.2), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0))
        b.stamp_micro("mk_hvac_louver_bay_4m", loc=(sx * 7.3, 1.0, 16.6), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0))
    for px in (-4.5, 0.0, 4.5):
        b.stamp_micro("mk_parapet_cap_4m", loc=(px, -10.0, H), scale=1.0)

    # Wave 6F Tier-3 Stepped Cantilever Structural Truss Gussets, Hydraulic Actuators & Utility Conduits
    a = t3.Tier3Adapter(b)
    for z_step, y_under in ((8.0, -5.6), (16.0, -8.8)):
        for sx in (-1.0, 1.0):
            # 1. Heavy cantilever soffit structural gusset brackets & telescoping hydraulic stabilizer struts
            t3.add_gusset_bracket_rib(
                a, center=(sx * 4.8, y_under + 1.2, z_step - 0.55), length=0.88, height=0.78, thick=0.065, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_telescoping_hydraulic_piston(
                a, p0=(sx * 3.2, y_under + 2.6, z_step - 2.6), p1=(sx * 3.2, y_under + 0.4, z_step - 0.3),
                barrel_r=0.11, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
            )
        # 2. Soffit braided utility looms & flanged pipe manifolds tucked cleanly under cantilever steps
        t3.add_braided_hose_loom(
            a, p0=(-4.8, y_under + 1.6, z_step - 0.72), p1=(-1.6, y_under + 1.8, z_step - 0.88),
            p2=(1.6, y_under + 1.8, z_step - 0.88), p3=(4.8, y_under + 1.6, z_step - 0.72),
            radius=0.055, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, y_under + 2.2, z_step - 0.75), pipe_r=0.14, bend_r=0.34, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    # 3. Side exoskeleton cheek-blade splice bolt plates, exhaust louvers & coping drip trim
    for sx in (-1.0, 1.0):
        for zs, ys in ((4.0, -1.0), (12.0, -3.5), (20.0, -6.5)):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 7.2, ys, zs), width=0.88, height=0.64, thick=0.036,
                cols=3, rows=2, bolt_r=0.020, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 7.1, 2.2, 6.0), width=2.20, height=1.10, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -10.2, H + 0.04), length=12.8, width=0.46, height=0.10, joints=4,
        coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )


# ===========================================================================
# FAMILY 2: MULTI-STOREY CUTOUTS, OVERHANGS & BRIDGES (6)
# ===========================================================================

def build_mac_cantilever_skyprow_16m(b: MacroBuilder) -> None:
    """7. Bold 4-storey (16m) angled glass-and-titanium corporate command prow jutting 16m horizontally out."""
    # Rear tower attachment bulkhead at Y = +4.0m; bold prow juts all the way forward to Y = -16.0m!
    # Swept stealth-aerospace hull loft along Y (from rear anchor Y=+4m to sharp prow nose Y=-16m!)
    y_stations = [
        ( 4.0, 15.6, 0.0, 16.0),   # Massive anchored collar against tower torso
        (-2.0, 15.0, 1.8, 15.8),   # Rising swept underside
        (-8.5, 13.6, 4.2, 15.2),   # Dramatic cantilevered command belly
        (-13.5, 11.2, 6.8, 14.4),  # Tapering executive bridge nose
        (-16.0,  7.4, 8.8, 13.2),  # Crisp aerodynamic prow tip!
    ]
    hull_secs = []
    for y, w, zb, zt in y_stations:
        hw = w * 0.5
        c = 0.75
        # 8-point XZ ring at station y
        hull_secs.append([
            (-hw + c, y, zb), (hw - c, y, zb), (hw, y, zb + c), (hw, y, zt - c),
            (hw - c, y, zt), (-hw + c, y, zt), (-hw, y, zt - c), (-hw, y, zb + c),
        ])
    b.loft_sections(hull_secs, mat="mk_armor_hull", bucket="macro_sweep")

    # Sculpted overhanging beveled titanium wing-roof brow + recessed cyan light spine
    b.chamfer_box((0.0, -5.8, 15.6), (16.4, 19.6, 1.25), cut=0.85, mat="mk_gunmetal", bucket="macro_heavy")
    b.box((0.0, -15.6, 13.4), (6.6, 0.16, 0.20), "mk_emissive_cyan", bucket="raw")

    # Wrap-around 3-storey canted panoramic executive command glazing (front nose + both angled flanks!)
    b.curtain_glass_bay(
        (0.0, -15.75, 11.2), 6.8, 3.9, depth=1.35,
        n_mullions_x=3, n_decks_z=2, facing="-Y", tilt_x_deg=14.0, lit_mask=(1, 1),
    )
    for sx in (-1.0, 1.0):
        # Sweeping diagonal side observation ribbon glass spanning 12m!
        yaw = -11.5 if sx > 0 else 11.5
        b.push_xform(Matrix.Translation(Vector((sx * 6.55, -7.2, 10.6))) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
        b.curtain_glass_bay(
            (0.0, 0.0, 0.0), 12.2, 5.2, depth=1.25,
            n_mullions_x=5, n_decks_z=2, facing="+X" if sx > 0 else "-X", lit_mask=(1, 1),
        )
        b.pop_xform()

    # Rear mounting flange frame (attaches cleanly onto any skyscraper torso!)
    b.chamfer_box((0.0, 3.8, 8.0), (16.8, 1.4, 16.4), cut=0.65, mat="mk_steel_frame", bucket="macro_heavy", axis="Y")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Twin heavy longitudinal Warren trusses supporting the cantilevered belly!
    for sx in (-3.6, 3.6):
        b.stamp_micro_line("mk_warren_truss_4m", (sx, 1.2, 1.5), (sx, -10.8, 5.4), count=4, rot_deg=(18.0, 0.0, 90.0), scale=1.1)
        b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx * 1.15, 3.0, 0.2), rot_deg=(0.0, 0.0, 180.0), scale=1.65)
        b.stamp_micro("mk_gusset_node_cluster", loc=(sx, -4.5, 3.1), scale=1.25)
        b.stamp_micro("mk_gusset_node_cluster", loc=(sx, -10.5, 5.5), scale=1.18)
        b.stamp_micro("mk_laser_beacon_arm", loc=(sx * 0.85, -16.1, 9.6), scale=1.15)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 1.4, -14.0, 16.2), rot_deg=(-18.0, 0.0, 0.0))

    # Belly mechanical cooling & piping suite
    b.stamp_micro("mk_radiator_fin_bank", loc=(0.0, -5.5, 2.2), rot_deg=(20.0, 0.0, 0.0), scale=1.2)
    b.stamp_micro("mk_pipe_bundle_4m", loc=(0.0, -1.8, 1.2), scale=1.25)
    # Executive roof deck comms dish & parapet caps
    b.stamp_micro("mk_comms_dish_assembly", loc=(4.2, -4.5, 16.22), rot_deg=(0.0, 0.0, -28.0), scale=1.15)
    b.stamp_micro("mk_sensor_mast_tall", loc=(-4.6, -5.2, 16.22), scale=1.15)
    for px in (-4.0, 0.0, 4.0):
        b.stamp_micro("mk_parapet_cap_4m", loc=(px, -14.8, 16.22), scale=0.95)

    # Wave 6F Tier-3 Cantilever Skyprow Structural Belly Gussets, Hydraulic Actuators, Heatsinks & Roof Coping
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Rear mounting flange splice plates & underside belly truss gusset brackets
        for zs in (3.5, 8.5, 13.5):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 8.42, 3.8, zs), width=0.92, height=0.68, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 4.8, 1.6, 2.2), length=1.10, height=0.92, thick=0.075, flange_w=0.22,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 3.8, 3.0, 0.9), p1=(sx * 3.8, -3.5, 2.6),
            barrel_r=0.14, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 5.2, -7.2, 4.8), width=2.40, depth=0.24, height=1.10, fin_count=14,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(sx * 2.4, 2.5, 1.4), p1=(sx * 2.4, -2.5, 2.2),
            p2=(sx * 2.4, -7.5, 4.0), p3=(sx * 2.4, -12.0, 6.2),
            radius=0.06, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 3.2, -15.4, 16.24), radius=0.11, height=0.20,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -15.2, 16.22), length=13.4, width=0.46, height=0.10, joints=4,
        coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )


def build_mac_carved_sky_atrium_20m(b: MacroBuilder) -> None:
    """8. Dramatic 5-storey (20m) carved open-air terraced sky-garden & observation void through a tower torso."""
    W, D, H = 22.0, 18.0, 20.0
    # Solid lower transfer deck (Z=0..2.4m) & massive sculpted upper vault header (Z=17.4..20.0m)
    b.chamfer_box((0.0, 0.0, 1.2), (W, D, 2.4), cut=0.75, mat="mk_armor_hull", bucket="macro_heavy")
    b.chamfer_box((0.0, 0.0, 18.7), (W, D, 2.6), cut=0.75, mat="mk_armor_hull", bucket="macro_heavy")

    # 4 Sculpted Corner Mega-Piers carving a HUGE open 14.4m-wide x 15m-tall sky-canyon straight through!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 9.0, sy * 6.8
            b.chamfer_box((px, py, H * 0.5), (4.0, 4.4, H), cut=0.55, mat="mk_armor_hull", bucket="macro_heavy")
            b.chamfer_box((sx * 7.1, py, H * 0.5), (0.65, 3.6, H - 3.6), cut=0.14, mat="mk_gunmetal", bucket="heavy")

        # Recessed side panoramic atrium glass walls facing inward into the open sky-void!
        b.curtain_glass_bay(
            (sx * 7.2, 0.0, 9.9), 10.6, 14.6, depth=1.40,
            n_mullions_x=4, n_decks_z=4, facing=("-X" if sx > 0 else "+X"),
            lit_mask=(1, 1, 1, 1),
        )

    # 3 Staggered Asymmetric Cantilevered Sky-Garden Observation Terraces inside the carved void!
    terraces = [
        (-2.8, -1.2, 5.8,  10.8, 12.2),  # Lower left-biased grand observation deck
        ( 3.0,  1.2, 10.2, 10.6, 11.4),  # Mid right-biased cantilevered terrace
        (-1.4, -2.0, 14.4, 12.4,  8.6),  # Upper dramatic sky-bridge overlook
    ]
    for tx, ty, tz, tw, td in terraces:
        b.chamfer_box((tx, ty, tz), (tw, td, 0.72), cut=0.35, mat="mk_concrete", bucket="macro_sweep")
        b.chamfer_box((tx, ty, tz - 0.36), (tw - 0.6, td - 0.6, 0.24), cut=0.22, mat="mk_gunmetal", bucket="plate")
        # Warm glowing indirect architectural rim under each floating terrace!
        b.box((tx, ty - td * 0.48, tz - 0.14), (tw - 1.4, 0.14, 0.16), "mk_emissive_warm", bucket="raw")
        # Sculpted terraced planter bed + clean dark obsidian curb inside the sky-garden
        b.chamfer_box((tx, ty + td * 0.18, tz + 0.58), (tw * 0.58, 2.4, 0.55), cut=0.25, mat="mk_steel_frame", bucket="plate")
        b.box((tx, ty + td * 0.18, tz + 0.88), (tw * 0.50, 1.8, 0.12), "mk_accent_paint", bucket="plate")

    # Sweeping opaque obsidian-anodized balcony windscreens along the front (-Y) atrium opening (ZERO glass!)
    b.box((0.0, -D * 0.48, 3.0), (14.2, 0.12, 1.25), "mac_obsidian_glaze", bucket="plate")
    # Warm golden ceiling coffer glow inside the carved sky-void vault
    for lx in (-4.2, 0.0, 4.2):
        b.box((lx, 0.0, 17.35), (1.8, 12.6, 0.12), "mk_emissive_warm", bucket="raw")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Monumental vaulted arch rib knees framing the carved sky-atrium opening corners!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.stamp_micro(
                "mk_arch_rib_knee_4m",
                loc=(sx * 7.0, sy * 7.2, 12.2),
                rot_deg=(0.0, 0.0, 180.0 if sx > 0 else 0.0),
                scale=(1.35, 1.15, 1.38),
            )
    # Walkable safety railings, catwalk bridge & connecting stair flights inside the carved sky-garden!
    b.stamp_micro_line("mk_safety_rail_4m", (-5.8, -7.2, 6.16), (0.2, -7.2, 6.16), count=2)
    b.stamp_micro_line("mk_safety_rail_4m", (0.2, -4.4, 10.56), (6.2, -4.4, 10.56), count=2)
    b.stamp_micro_line("mk_safety_rail_4m", (-5.4, -6.1, 14.76), (2.6, -6.1, 14.76), count=3)
    b.stamp_micro("mk_stair_flight_4m", loc=(-0.8, -3.4, 2.4), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
    b.stamp_micro("mk_stair_flight_4m", loc=(0.6, -1.8, 6.2), rot_deg=(0.0, 0.0, -90.0), scale=1.12)
    # Recessed ceiling light coves & suspended pendant cage lamps beneath the 17.4m sky-vault!
    for lx in (-4.0, 4.0):
        b.stamp_micro("mk_light_cove_4m", loc=(lx, -6.5, 17.25), rot_deg=(180.0, 0.0, 0.0))
        b.stamp_micro("mk_pendant_cage_lamp", loc=(lx, -1.5, 17.35), scale=1.35)
        b.stamp_micro("mk_pendant_cage_lamp", loc=(lx, 2.5, 17.35), scale=1.35)

    # Wave 6F Tier-3 Carved Sky-Atrium Terraces, Drainage Trenches, Benches & Mega-Pier Splice Hardware
    # (14.4m sky-canyon & all 3 observation decks + stairs 100% open & walkable!)
    a = t3.Tier3Adapter(b)
    # 1. Bullnose timber seating benches & flush terrace perimeter drainage trenches on the 3 observation decks
    for tx, ty, tz, tw, td in terraces:
        t3.add_bullnose_slat_bench_deck(
            a, center=(tx, ty - td * 0.25, tz + 0.78), length=3.20, depth=0.64, thick=0.075, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
        t3.add_grated_trench_frame(
            a, center=(tx, ty - td * 0.42, tz + 0.35), length=min(6.0, tw * 0.6), width=0.38, depth=0.07, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Four corner mega-pier structural splice plates, gusset ribs, HVAC louvers & utility NEMA boxes
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 9.0, sy * 8.95, 10.0), width=0.92, height=0.72, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_gusset_bracket_rib(
                a, center=(sx * 7.2, sy * 6.8, 16.8), length=0.84, height=0.76, thick=0.06, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 10.95, 0.0, 1.2), width=2.60, height=1.10, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 7.1, -6.6, 3.6), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
            box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
    # 3. Upper vault coping drip trim along front & rear lintels
    for sy in (-1.0, 1.0):
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sy * (D * 0.5 - 0.35), 19.95), length=20.6, width=0.48, height=0.10, joints=5,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )


def build_mac_double_deck_skyvault_24m(b: MacroBuilder) -> None:
    """9. Monumental 2-storey-tall enclosed arched titanium-and-glass sky-bridge vault spanning 24m."""
    L, W = 24.0, 9.2
    # Sweeping Parabolic Structural Underslung Keel-Arch (rises from Z=0 at X=+/-12m to Z=3.8m at midspan!)
    keel_pts = []
    roof_pts = []
    n_s = 20
    for i in range(n_s + 1):
        u = -1.0 + 2.0 * (i / n_s)
        x = u * (L * 0.5)
        zk = 3.6 * (1.0 - u * u) + 0.5
        zr = 11.4 + 1.45 * (1.0 - u * u)
        keel_pts.append((x, zk))
        roof_pts.append((x, zr))

    # Twin parabolic steel-and-titanium under-arch keel ribs
    for sy in (-3.6, 3.6):
        b.sweep_arch_ribbon(keel_pts, thickness_radial=1.25, depth_y=1.15, y_center=sy, mat="mk_armor_hull", bucket="macro_heavy", chamfer=0.16)
    # Sweeping arched vaulted roof crown spine spanning full 24m!
    b.sweep_arch_ribbon(roof_pts, thickness_radial=1.05, depth_y=W + 0.4, y_center=0.0, mat="mk_armor_hull", bucket="macro_sweep", chamfer=0.22)
    # Hairline cyan edge-lights tracing the full curved bridge soffit & roof arch!
    for sy in (-4.4, 4.4):
        b.sweep_arch_ribbon([(x, z - 0.4) for x, z in roof_pts], thickness_radial=0.12, depth_y=0.12, y_center=sy, mat="mk_emissive_cyan", bucket="raw")

    # Twin Walkable Sky-Decks: Lower Deck (Z = 4.2m) & Upper Mezzanine Deck (Z = 8.0m)
    b.chamfer_box((0.0, 0.0, 4.15), (L, W - 0.4, 0.65), cut=0.22, mat="mk_concrete", bucket="macro_heavy", axis="X")
    b.chamfer_box((0.0, 0.0, 7.95), (L - 1.2, W - 2.0, 0.48), cut=0.18, mat="mk_gunmetal", bucket="heavy", axis="X")

    # 7 Sculpted Curved Rib Frames enclosing the panoramic vaulted glass tube!
    for ix in range(7):
        rx = -10.5 + ix * 3.5
        # Octagonal/arched exo-rib hoop wrapping the 2-storey sky-bridge
        b.chamfer_box((rx, -W * 0.5, 7.8), (0.68, 0.72, 7.6), cut=0.14, mat="mk_steel_frame", bucket="heavy")
        b.chamfer_box((rx, +W * 0.5, 7.8), (0.68, 0.72, 7.6), cut=0.14, mat="mk_steel_frame", bucket="heavy")
        b.chamfer_box((rx, 0.0, 11.4 + 1.3 * (1.0 - (rx / 12.0) ** 2)), (0.76, W + 0.7, 0.65), cut=0.14, mat="mk_gunmetal", bucket="heavy", axis="X")

    # Panoramic double-height curved curtain glazing along BOTH flanks (-Y & +Y)!
    for sy, face in ((-W * 0.47, "-Y"), (W * 0.47, "+Y")):
        b.curtain_glass_bay(
            (0.0, sy, 7.8), L - 2.4, 6.8, depth=0.60,
            n_mullions_x=6, n_decks_z=2, facing=face, lit_mask=(1, 1),
        )

    # Heavy Tower-Abutment Collar Sockets at X = -12m and X = +12m
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (L * 0.5 - 0.5), 0.0, 6.0), (1.4, W + 1.4, 12.2), cut=0.45, mat="mk_gunmetal", bucket="macro_heavy", axis="X")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Continuous Warren trusses forming the lower side-chord bridge girders!
    for sy in (-4.4, 4.4):
        b.stamp_micro_line("mk_warren_truss_4m", (-9.0, sy, 4.1), (9.0, sy, 4.1), count=5, scale=1.08)
    # Heavy abutment diagonal blast braces & gusset nodes at both tower ends!
    for sx in (-1.0, 1.0):
        for sy in (-3.6, 3.6):
            b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx * 11.0, sy, 0.4), rot_deg=(0.0, 0.0, 90.0 if sx > 0 else -90.0), scale=1.28)
            b.stamp_micro("mk_gusset_node_cluster", loc=(sx * 10.6, sy, 4.15), scale=1.2)
    # Underslung pipe viaduct & suspended interior pendant lamps + roof floodlights!
    b.stamp_micro_line("mk_pipe_bundle_4m", (-6.0, 0.0, 3.25), (6.0, 0.0, 3.25), count=4, scale=1.0)
    for lx in (-7.0, 0.0, 7.0):
        b.stamp_micro("mk_pendant_cage_lamp", loc=(lx, 0.0, 11.6), scale=1.25)
        b.stamp_micro("mk_floodlight_bank", loc=(lx, -4.6, 3.6), rot_deg=(-45.0, 0.0, 0.0), scale=0.92)

    # Wave 6F Tier-3 Double-Deck Skyvault Bridge Trusses, Underslung Conduits & Abutment Collar Detail
    # (Both Z=4.2m lower deck & Z=8.0m mezzanine corridor 100% unobstructed!)
    a = t3.Tier3Adapter(b)
    # 1. Heavy tower-abutment collar anchor splice plates & keel-arch gusset ribs at X = ±11.2m
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 11.4, sy * 4.75, 6.2), width=0.96, height=0.72, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_gusset_bracket_rib(
                a, center=(sx * 10.6, sy * 3.6, 3.2), length=0.88, height=0.78, thick=0.065, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        # Flush threshold drainage trench grates at both bridge ends on Z=4.48m lower deck
        t3.add_grated_trench_frame(
            a, center=(sx * 10.8, 0.0, 4.47), length=0.46, width=6.4, depth=0.07, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Underslung pressurized bridge utility pipe elbows, braided cable looms & exo-rib anchor flanges
    for sy in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(-10.5, sy * 2.2, 3.35), p1=(-3.5, sy * 2.2, 2.95),
            p2=(+3.5, sy * 2.2, 2.95), p3=(10.5, sy * 2.2, 3.35),
            radius=0.06, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sy * 2.8, 3.45), pipe_r=0.14, bend_r=0.34, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(-7.0, sy * 4.55, 4.85), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
    for rx in (-7.0, 0.0, 7.0):
        zr = 11.4 + 1.3 * (1.0 - (rx / 12.0) ** 2)
        t3.add_fresnel_strobe_beacon(
            a, center=(rx, 0.0, zr + 0.35), radius=0.11, height=0.20,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )


def build_mac_cascading_terrace_podium_16m(b: MacroBuilder) -> None:
    """10. Sweeping 4-storey (16m + -6m burial skirt!) tiered civic grand-stair & cantilevered terrace podium."""
    # Deep -6m subterranean foundation burial skirt so tall towers NEVER float on sloped terrain!
    b.chamfer_box((0.0, 0.0, -3.0), (37.2, 29.2, 6.2), cut=2.4, mat="mk_concrete", bucket="macro_heavy")

    # 4 Broad Sweeping Cantilevered Trapezoidal Civic Terraces (stepping gracefully up Z = 0..16m!)
    terrace_specs = [
        ( 0.0,  4.0, 36.0, 28.0,  0.0),
        ( 4.0,  8.0, 32.0, 24.8,  1.2),
        ( 8.0, 12.0, 28.2, 21.8,  2.2),
        (12.0, 16.0, 24.4, 19.0,  3.0),
    ]
    for idx, (z0, z1, tw, td, y_off) in enumerate(terrace_specs):
        zc = (z0 + z1) * 0.5
        # Recessed inner concourse glazed drum
        b.chamfer_box((0.0, y_off, zc), (tw - 3.6, td - 3.4, 3.4), cut=1.8, mat="mk_steel_dark", bucket="macro_heavy")
        # Sweeping overhanging beveled concrete-and-titanium terrace slab cap!
        b.chamfer_box((0.0, y_off, z1 - 0.55), (tw, td, 1.15), cut=2.4, mat="mk_armor_hull" if idx % 2 == 1 else "mk_concrete", bucket="macro_heavy")
        # Dark fascia shadow-band + crisp warm indirect terrace under-glow!
        b.chamfer_box((0.0, y_off, z1 - 1.20), (tw - 0.8, td - 0.8, 0.28), cut=2.2, mat="mk_gunmetal", bucket="heavy")
        b.box((0.0, y_off - td * 0.5 + 0.16, z1 - 1.15), (tw - 6.4, 0.12, 0.14), "mk_emissive_warm", bucket="raw")
        # Panoramic recessed concourse curtain glazing flanking the central grand stair cascade!
        for sx in (-1.0, 1.0):
            gw = (tw - 14.0) * 0.44
            if gw > 2.2:
                b.curtain_glass_bay(
                    (sx * (tw * 0.28 + 1.8), y_off - td * 0.5 + 1.45, zc - 0.15),
                    gw, 2.75, depth=1.0, n_mullions_x=3, n_decks_z=1, facing="-Y", lit_mask=(1,),
                )

    # Monumental Sweeping Central Civic Grand-Stair Cascade climbing from Z=0 to Z=12m along -Y!
    n_steps = 18
    for i in range(n_steps):
        t = i / n_steps
        sz = 0.35 + t * 11.4
        sy = -14.8 + t * 7.8
        sw = 8.4 - 1.6 * t
        b.box((0.0, sy, sz * 0.5), (sw, 0.55, sz), "mk_concrete", bucket="plate")
        if i % 3 == 0:
            b.box((0.0, sy - 0.28, sz - 0.06), (sw - 0.8, 0.05, 0.08), "mk_emissive_warm", bucket="raw")

    # Twin angled monolithic stair retaining cheek-walls flanking the grand stair!
    for sx in (-1.0, 1.0):
        pts_c = [(-15.4, 0.0), (-6.4, 0.0), (-6.4, 12.6), (-15.4, 1.8)]
        b.extrude_poly(pts_c, 1.45, axis="X", center=(sx * 4.7, 0.0, 0.0), mat="mk_armor_hull", bucket="macro_heavy")
        # Subtle cyan handrail accent along the diagonal grand-stair cheek!
        b.beam((sx * 4.7, -15.2, 1.95), (sx * 4.7, -6.5, 12.7), 0.16, 0.14, "mk_emissive_cyan", bucket="raw")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Safety railings framing all cantilevered civic terrace overlooks!
    for z_top, tw, td, y_off in ((4.0, 35.0, 27.0, 0.0), (8.0, 31.0, 23.8, 1.2), (12.0, 27.2, 20.8, 2.2), (16.0, 23.4, 18.0, 3.0)):
        for sx in (-1.0, 1.0):
            b.stamp_micro_line("mk_safety_rail_4m", (sx * 6.5, y_off - td * 0.5 + 0.3, z_top), (sx * (tw * 0.44), y_off - td * 0.5 + 0.3, z_top), count=2)
    # Ceremonial entrance signage canopy, bollards, floodlights & lower HVAC louvers!
    b.stamp_micro("mk_holo_sign_housing", loc=(0.0, -7.8, 14.6), scale=1.55)
    for sx in (-5.8, 5.8):
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx, -15.2, 0.0), scale=1.15)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 1.4, -14.2, 0.0), rot_deg=(40.0, 0.0, 0.0), scale=1.1)
        b.stamp_micro("mk_hvac_louver_bay_4m", loc=(sx * 2.2, -13.2, 0.6), scale=1.05)
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_ballistic_window_4m", loc=(sx * 9.6, -12.4, 0.8), scale=1.0)
        b.stamp_micro("mk_armor_panel_4m", loc=(sx * 14.4, -9.2, 4.1), rot_deg=(0.0, 0.0, -45.0 if sx > 0 else 45.0), scale=1.0)

    # Wave 6F Tier-3 Cascading Terrace Podium Civic & Retaining Infrastructure
    # (18-step grand stair cascade & all 4 cantilevered civic terraces 100% open & walkable!)
    a = t3.Tier3Adapter(b)
    # 1. Flush runoff drainage trench at stairfoot (Z=0.02) & upper stair landing (Z=12.0)
    t3.add_grated_trench_frame(
        a, center=(0.0, -15.35, 0.02), length=7.80, width=0.44, depth=0.08, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, -6.20, 12.0), length=6.20, width=0.42, depth=0.08, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    # 2. Terrace lip coping drip trims, cheek-wall splice plates, burial-skirt louvers, benches & utility NEMA boxes
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 5.45, -11.2, 3.2), width=0.88, height=0.64, thick=0.036,
            cols=3, rows=2, bolt_r=0.020, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_bullnose_slat_bench_deck(
            a, center=(sx * 10.4, -10.8, 4.46), length=3.40, depth=0.66, thick=0.075, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
        t3.add_machined_anchor_flange(
            a, center=(sx * 5.8, -15.2, 0.0), outer_r=0.28, inner_r=0.14, height=0.08,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 12.2, -14.55, -1.8), width=2.60, height=1.10, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 12.2, -13.6, 3.1), length=0.78, height=0.72, thick=0.06, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 4.7, -15.45, 0.95), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
    for z_top, tw, td, y_off in ((4.0, 35.4, 27.4, 0.0), (8.0, 31.4, 24.2, 1.2), (12.0, 27.6, 21.2, 2.2)):
        for sx in (-1.0, 1.0):
            seg_l = max(4.0, (tw * 0.5) - 6.2)
            t3.add_architectural_coping_drip_trim(
                a, center=(sx * (6.2 + seg_l * 0.5), y_off - td * 0.5, z_top + 0.04), length=seg_l, width=0.44, height=0.09, joints=3,
                coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
            )


def build_mac_recessed_hangar_canyon_20m(b: MacroBuilder) -> None:
    """11. Soaring 5-storey (20m) vertical-slotted armored tower-side starship hangar bay mouth."""
    W, D, H = 22.0, 16.0, 20.0
    bay_w, bay_h = 14.0, 13.6

    # Deep Armored Hangar Box Enclosure (open front -Y, recessed 12.5m deep into the tower!)
    b.chamfer_box((0.0, D * 0.44, H * 0.5), (W, 2.4, H), cut=0.45, mat="mk_steel_dark", bucket="macro_heavy")
    b.chamfer_box((0.0, 0.5, 1.3), (W, D, 2.6), cut=0.55, mat="mk_gunmetal", bucket="macro_heavy")
    b.chamfer_box((0.0, 0.5, 18.0), (W, D, 4.0), cut=0.65, mat="mk_armor_hull", bucket="macro_heavy")

    # Giant Angled Flared Armored Blast-Baffle Jaws flanking the 14m hangar mouth!
    for sx in (-1.0, 1.0):
        jaw_bot = [(sx * 7.0, -D * 0.55), (sx * 11.4, -D * 0.32), (sx * 11.4, D * 0.5), (sx * 7.0, D * 0.5)]
        jaw_top = [(sx * 7.4, -D * 0.42), (sx * 11.0, -D * 0.25), (sx * 11.0, D * 0.5), (sx * 7.4, D * 0.5)]
        b.tapered_prism(jaw_bot, jaw_top, 0.0, H, mat="mk_armor_hull", bucket="macro_heavy")
        # Angled interior acoustic blast deflector cheeks + vertical hazard trim
        b.chamfer_box((sx * 6.85, -3.5, 9.4), (0.85, 8.8, bay_h - 0.6), cut=0.18, mat="mk_gunmetal", bucket="heavy")
        b.box((sx * 6.55, -7.2, 9.4), (0.14, 0.28, bay_h - 2.0), "mk_hazard_yellow", bucket="plate")
        b.box((sx * 6.45, -6.2, 9.4), (0.10, 0.16, bay_h - 3.0), "mk_emissive_cyan", bucket="raw")

    # Extended Cantilevered Hangar Landing Threshold Apron jutting -4.5m out of the tower face!
    b.chamfer_box((0.0, -8.5, 1.65), (17.2, 7.4, 1.90), cut=0.55, mat="mk_concrete", bucket="macro_heavy")
    b.chamfer_box((0.0, -12.1, 1.65), (16.4, 0.75, 1.55), cut=0.22, mat="mk_gunmetal", bucket="heavy", axis="X")
    # Glowing interior hangar bay back-wall flight ops window & warm maintenance floodlight strips!
    b.curtain_glass_bay((0.0, 5.4, 11.8), 10.4, 3.6, depth=1.0, n_mullions_x=4, n_decks_z=1, facing="-Y", lit_mask=(1,))
    for y_l in (-4.0, 0.0, 4.0):
        b.box((0.0, y_l, 15.85), (11.2, 0.45, 0.14), "mk_emissive_warm", bucket="raw")

    # Overhead Steel Bridge-Crane Girder inside the hangar mouth!
    b.box((0.0, -3.2, 15.2), (bay_w + 0.4, 0.95, 0.85), "mk_steel_frame", bucket="heavy")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Overhead bridge-crane hoist trolley hanging right inside the soaring hangar throat!
    b.stamp_micro("mk_gantry_trolley_hoist", loc=(2.4, -3.2, 14.8), scale=1.32)
    # Retracted armored blast shutters & hydraulic door actuators lining the upper hangar lintel!
    for bx in (-4.4, 0.0, 4.4):
        b.stamp_micro("mk_blast_shutter_4m", loc=(bx, -6.8, 14.6), scale=(1.02, 1.0, 0.55))
        b.stamp_micro("mk_deck_curb_edge_4m", loc=(bx, -11.9, 2.60), scale=1.05)
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_hydraulic_actuator", loc=(sx * 6.2, -7.2, 15.8), rot_deg=(0.0, 90.0, 0.0), scale=1.15)
        # Razor-thin laser approach landing rails jutting out of the hangar mouth!
        b.stamp_micro("mk_laser_beacon_arm", loc=(sx * 7.8, -8.4, 4.8), scale=1.35)
        b.stamp_micro("mk_laser_beacon_arm", loc=(sx * 7.8, -8.4, 13.8), scale=1.35)
        # Heavy cantilever blast braces under the landing lip + floodlight banks!
        b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx * 5.6, -8.2, -0.5), rot_deg=(0.0, 0.0, 180.0), scale=1.35)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 6.2, -8.2, 15.5), rot_deg=(-36.0, 0.0, 0.0), scale=1.15)
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx * 7.4, -11.4, 2.60), scale=1.1)

    # Flush mag-lock pit + taxiway guide strips on the cantilevered threshold + `HANGAR BAY 01` header sign!
    b.stamp_micro("mk_maglock_deck_pit", loc=(0.0, -7.6, 2.62), scale=1.35)
    b.stamp_micro("mk_taxiway_guide_strip", loc=(0.0, -10.8, 2.62), rot_deg=(0.0, 0.0, 90.0), scale=1.2)
    b.stamp_micro("mk_holo_sign_housing", loc=(0.0, -7.8, 17.8), scale=1.75)

    # Wave 6F Tier-3 Starship Hangar Canyon Working Flight-Deck Hardware (14m x 13.6m hangar mouth 100% OPEN!)
    a = t3.Tier3Adapter(b)
    # 1. Flush hangar apron runoff drainage trench + 4 heavy ship-mooring tie-down D-rings on landing deck (Z=2.60)
    t3.add_grated_trench_frame(
        a, center=(0.0, -5.2, 2.60), length=12.4, width=0.48, depth=0.08, bar_pitch=0.15,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        for dy in (-10.6, -6.2):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 5.2, dy, 2.61), size=0.52, depth=0.06, ring_r=0.14,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        # 2. Heavy armored blast-jaw splice plates, hydraulic door actuators, refuel pipe elbows & breaker panels
        for zh in (5.0, 10.5, 15.5):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 7.05, -7.2, zh), width=0.88, height=0.68, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 6.5, -6.8, 15.6), p1=(sx * 6.5, -6.8, 13.4),
            barrel_r=0.13, extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 6.58, -1.2, 3.6), pipe_r=0.14, bend_r=0.30, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 6.55, -0.2, 3.9), radius=0.20, spokes=5, stem_h=0.16,
            rot=(0.0, -sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_industrial_toggle_breaker_panel(
            a, center=(sx * 6.45, -3.5, 4.1), width=0.52, height=0.42, depth=0.08, cols=4, rows=2,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 7.8, -12.1, 2.75), radius=0.12, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 3. Overhead blast-door track & pressure seal rail across upper hangar throat
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -6.9, 15.85), length=13.6, track_w=0.24, track_h=0.14, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )


def build_mac_twin_shaft_collar_16m(b: MacroBuilder) -> None:
    """12. Massive sculptural 4-storey (16m) structural belt uniting two separate tower shafts w/ cooling drums."""
    W, D, H = 32.0, 16.0, 16.0
    # Lower (Z=0..4.0m) & Upper (Z=12.0..16.0m) Sculptural Clamping Belt Girders wrapping BOTH shafts!
    for zc in (2.0, 14.0):
        b.chamfer_box((0.0, 0.0, zc), (W, D, 3.85), cut=1.65, mat="mk_armor_hull", bucket="macro_heavy")
        b.chamfer_box((0.0, 0.0, zc), (W + 0.6, D - 1.2, 1.25), cut=1.45, mat="mk_gunmetal", bucket="heavy")
        for sy in (-D * 0.5 - 0.04, D * 0.5 + 0.04):
            b.box((0.0, sy, zc), (W - 5.2, 0.12, 0.18), "mk_emissive_cyan", bucket="raw")

    # Twin Tower Shaft Clamping Sleeves at X = -10.5m and X = +10.5m (spanning full 16m height!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 10.5, 0.0, H * 0.5), (10.4, D - 1.2, H - 0.6), cut=1.35, mat="mk_steel_frame", bucket="macro_heavy")
        # Twin Dramatic Cylindrical Lateral Mechanical Cooling Drums hugging the outer cheeks (X = +/-16.4m)!
        b.cylinder((sx * 16.4, 0.0, H * 0.5), 3.4, 9.2, "mk_gunmetal", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx * 16.4, 0.0, H * 0.5), 3.72, 3.22, 1.2, "mk_armor_hull", segs=24, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx * 16.4, -3.6, H * 0.5), 3.65, 3.25, 0.8, "mk_armor_hull", segs=24, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx * 16.4, +3.6, H * 0.5), 3.65, 3.25, 0.8, "mk_armor_hull", segs=24, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))

    # Central Recessed 2-Storey Panoramic Sky-Lobby Bridge uniting both shafts (X = -5.5..+5.5, Z = 4..12m)!
    b.chamfer_box((0.0, 0.0, 8.0), (11.8, D - 4.2, 7.6), cut=0.65, mat="mk_steel_dark", bucket="heavy")
    for sy, face in ((-(D * 0.5 - 1.9), "-Y"), ((D * 0.5 - 1.9), "+Y")):
        b.curtain_glass_bay(
            (0.0, sy, 8.0), 10.6, 7.2, depth=1.25,
            n_mullions_x=4, n_decks_z=2, facing=face, lit_mask=(1, 1),
        )

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Structural transfer Warren trusses & diagonal blast braces spanning the sky-lobby chasm!
    for sy in (-6.6, 6.6):
        b.stamp_micro_line("mk_warren_truss_4m", (-4.0, sy, 4.4), (4.0, sy, 4.4), count=3, scale=1.05)
        b.stamp_micro_line("mk_warren_truss_4m", (-4.0, sy, 11.6), (4.0, sy, 11.6), count=3, scale=1.05)
        b.stamp_micro_line("mk_pipe_bundle_4m", (-8.0, sy * 1.12, 2.0), (8.0, sy * 1.12, 2.0), count=5, scale=1.05)
        b.stamp_micro_line("mk_catwalk_grate_4m", (-4.0, sy * 1.15, 4.1), (4.0, sy * 1.15, 4.1), count=3)
        b.stamp_micro_line("mk_safety_rail_4m", (-4.0, sy * 1.24, 4.1), (4.0, sy * 1.24, 4.1), count=3)
    # External turbine exhausts, radiator banks & elbow pipe manifolds on the twin lateral cooling drums!
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_turbine_exhaust_unit", loc=(sx * 16.4, -4.65, 8.0), scale=1.85)
        b.stamp_micro("mk_turbine_exhaust_unit", loc=(sx * 16.4, +4.65, 8.0), rot_deg=(0.0, 0.0, 180.0), scale=1.85)
        b.stamp_micro("mk_radiator_fin_bank", loc=(sx * 19.6, 0.0, 6.9), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0), scale=1.25)
        b.stamp_micro("mk_pipe_elbow_manifold", loc=(sx * 15.6, -7.2, 2.0), rot_deg=(0.0, 0.0, 90.0 if sx > 0 else 180.0), scale=1.15)
        b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx * 5.6, -6.2, 4.2), rot_deg=(0.0, 0.0, -90.0 if sx < 0 else 90.0), scale=1.25)

    # Wave 6F Tier-3 Twin-Shaft Collar Cooling Drum Manifolds, Rotary Valves, Heatsinks & Sky-Bridge Gussets
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Lateral cooling-drum flanged coolant pipe manifolds, rotary shutoff valves & cooling fin banks
        for sy in (-1.0, 1.0):
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(sx * 15.8, sy * 5.2, 4.2), pipe_r=0.18, bend_r=0.40, angle_deg=90.0, bolt_count=8,
                rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
                pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_gusset_bracket_rib(
                a, center=(sx * 5.6, sy * 6.4, 11.4), length=0.88, height=0.78, thick=0.065, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 10.5, sy * 8.02, 2.0), width=1.10, height=0.82, thick=0.045,
                cols=3, rows=2, bolt_r=0.024, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 15.8, -6.2, 4.8), radius=0.24, spokes=5, stem_h=0.22,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 15.2, 0.0, 14.0), width=2.60, depth=0.26, height=1.25, fin_count=16,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 10.5, -8.04, 14.0), width=0.42, height=0.34, depth=0.13, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
    # 2. Braided power transfer looms spanning across the sky-lobby underside & coping drip trims
    for sy in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(-5.2, sy * 5.8, 3.6), p1=(-1.8, sy * 6.0, 3.35),
            p2=(+1.8, sy * 6.0, 3.35), p3=(5.2, sy * 5.8, 3.6),
            radius=0.065, strands=3, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sy * (D * 0.5 - 0.3), 15.92), length=29.0, width=0.50, height=0.10, joints=6,
            coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )


# ===========================================================================
# FAMILY 3: COHESIVE SCULPTED MULTI-STOREY CROWNS & LANDMARKS (6)
# ===========================================================================

def build_mac_crown_swept_sail_28m(b: MacroBuilder) -> None:
    """13. Iconic sweeping curved asymmetrical aerospace sail-blade crown rising 28m in ONE fluid arc."""
    H = 28.0
    # Heavy octagonal mechanical crown collar base (Z = 0..3.6m)
    b.chamfer_box((0.0, 0.0, 1.8), (20.0, 18.0, 3.6), cut=2.4, mat="mk_gunmetal", bucket="macro_heavy")

    # PRIMARY SWEEPING CURVED AEROSPACE SAIL-BLADE (rises asymmetrically on left/rear from Z=2..28m!)
    sail_secs = []
    n_s = 16
    for i in range(n_s + 1):
        t = i / n_s
        z = 2.0 + t * (H - 2.0)
        # Graceful soaring parabolic sweep curving inward toward X = +2.4m at the tip!
        cx = -5.8 + 8.6 * (t ** 1.55)
        cy = 1.6 - 2.8 * math.sin(t * math.pi * 0.78)
        thick_x = 3.8 * (1.0 - 0.74 * (t ** 1.2))
        chord_y = 14.4 * (1.0 - 0.68 * (t ** 1.45))
        sail_secs.append(_chamfer_rect_ring(cx, cy, z, max(0.55, thick_x), max(1.8, chord_y), cut=max(0.14, 0.65 * (1.0 - t))))
    b.loft_sections(sail_secs, mat="mk_armor_hull", bucket="macro_sweep")

    # Hairline glowing cyan leading-edge energy arc tracing all 26m up the curved sail!
    arc_secs = []
    for i in range(n_s + 1):
        t = i / n_s
        z = 2.4 + t * (H - 2.8)
        cx = -5.8 + 8.6 * (t ** 1.55)
        cy = 1.6 - 2.8 * math.sin(t * math.pi * 0.78)
        chord_y = 14.4 * (1.0 - 0.68 * (t ** 1.45))
        arc_secs.append(_chamfer_rect_ring(cx, cy - chord_y * 0.5 - 0.14, z, 0.22, 0.18, cut=0.04))
    b.loft_sections(arc_secs, mat="mk_emissive_cyan", bucket="raw")

    # SECONDARY COUNTER-SWEPT CURVED CREST FIN (rises on right flank Z = 2..19m!)
    fin2_secs = []
    for i in range(12 + 1):
        t = i / 12
        z = 2.0 + t * 17.5
        cx = 6.2 - 3.6 * (t ** 1.35)
        cy = -1.2 + 2.0 * math.sin(t * math.pi * 0.8)
        tx = 2.6 * (1.0 - 0.65 * t)
        cy_len = 11.4 * (1.0 - 0.60 * (t ** 1.3))
        fin2_secs.append(_chamfer_rect_ring(cx, cy, z, max(0.5, tx), max(1.6, cy_len), cut=0.25))
    b.loft_sections(fin2_secs, mat="mk_steel_frame", bucket="macro_sweep")

    # Angled Panoramic Crown Sky-Lounge Lantern nestled between the twin sweeping sails (Z = 3.6..15.5m)!
    b.tapered_prism(
        [(-3.6, -6.4), (4.6, -6.4), (4.6, 5.8), (-3.6, 5.8)],
        [(-1.2, -4.6), (3.4, -4.6), (3.4, 4.4), (-1.2, 4.4)],
        3.6, 15.2, mat="mk_steel_dark", bucket="macro_heavy",
    )
    b.curtain_glass_bay((0.6, -5.6, 9.4), 7.2, 10.6, depth=1.25, n_mullions_x=3, n_decks_z=3, facing="-Y", tilt_x_deg=-9.0, lit_mask=(1, 1, 1))
    b.curtain_glass_bay((0.6, +5.2, 9.4), 7.2, 10.6, depth=1.25, n_mullions_x=3, n_decks_z=3, facing="+Y", tilt_x_deg=9.0, lit_mask=(1, 1, 1))

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Exposed internal truss ribs bridging the twin sweeping sails!
    for zt in (11.5, 16.5):
        b.stamp_micro("mk_warren_truss_4m", loc=(0.8, 0.0, zt), scale=(1.55, 1.0, 1.0))
    # Crown shoulder aero fins, parapet caps, HVAC louvers, telemetry mast & uplights!
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_aero_shroud_fin_4m", loc=(sx * 9.8, -4.2, 0.2), rot_deg=(0.0, 0.0, -28.0 if sx > 0 else 28.0), scale=1.25)
        b.stamp_micro("mk_hvac_louver_bay_4m", loc=(sx * 5.2, -9.0, 0.8), scale=1.0)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 5.4, -7.8, 3.65), rot_deg=(58.0, 0.0, 0.0), scale=1.1)
    for px in (-4.2, 0.0, 4.2):
        b.stamp_micro("mk_parapet_cap_4m", loc=(px, -8.6, 3.6), scale=1.0)
    b.stamp_micro("mk_comms_dish_assembly", loc=(1.4, 0.6, 15.25), rot_deg=(0.0, 0.0, -32.0), scale=1.2)
    b.stamp_micro("mk_sensor_mast_tall", loc=(-0.8, 1.8, 15.25), scale=1.35)

    # Wave 6F Tier-3 Swept Sail Crown Structural Anchor Flanges, Gussets, Heatsinks & Aviation Beacons
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Mechanical collar base splice bolt plates, exhaust louver grilles & sail-root gusset brackets
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 6.5, -9.02, 1.8), width=1.10, height=0.80, thick=0.04,
            cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 9.8, 0.0, 1.8), width=2.80, height=1.20, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 4.8, 0.0, 4.2), length=0.95, height=0.86, thick=0.065, flange_w=0.18,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 3.8, 5.2, 5.4), width=2.20, depth=0.24, height=1.15, fin_count=14,
            rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 5.2, -8.5, 4.1), width=0.38, height=0.30, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
    # 2. Collar coping drip trims, comms anchor flange & sail-tip Fresnel warning beacons
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -8.85, 3.62), length=15.4, width=0.48, height=0.10, joints=4,
        coping_mat="frame", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )
    t3.add_machined_anchor_flange(
        a, center=(1.4, 0.6, 15.25), outer_r=0.72, inner_r=0.40, height=0.14,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(2.8, -0.6, 27.6), radius=0.14, height=0.24,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
    )


def build_mac_crown_split_monolith_24m(b: MacroBuilder) -> None:
    """14. Dramatic cleft brutalist twin-chevron crown (24m) framing a glowing atmospheric condenser & radar suite."""
    W, D, H = 22.0, 18.0, 24.0
    # Heavy chamfered brutalist base collar (Z = 0..4.0m)
    b.chamfer_box((0.0, 0.0, 2.0), (W, D, 4.0), cut=1.8, mat="mk_concrete", bucket="macro_heavy")

    # Twin Soaring Cleft Monolith Chevron Blades (separated by a glowing 5.8m central sky-canyon!)
    for sx in (-1.0, 1.0):
        # Asymmetric faceted brutalist wedge sweeping boldly upward to Z = 24m
        pts_bot = [
            (sx * 2.9, -7.8), (sx * 10.6, -7.8), (sx * 10.6, 7.8), (sx * 2.9, 7.8)
        ] if sx > 0 else [
            (-10.6, -7.8), (-2.9, -7.8), (-2.9, 7.8), (-10.6, 7.8)
        ]
        pts_top = [
            (sx * 3.6, -4.6), (sx * 8.4, -5.8), (sx * 8.4, 5.8), (sx * 3.6, 4.6)
        ] if sx > 0 else [
            (-8.4, -5.8), (-3.6, -4.6), (-3.6, 4.6), (-8.4, 5.8)
        ]
        b.tapered_prism(pts_bot, pts_top, 3.8, H, mat="mk_armor_hull", bucket="macro_heavy")
        # Dramatic inner canyon beveled dark titanium lining + glowing vertical canyon strip!
        b.chamfer_box((sx * 3.1, 0.0, 13.8), (0.85, 11.4, 18.0), cut=0.18, mat="mk_gunmetal", bucket="heavy")
        b.box((sx * 2.66, -4.6, 13.8), (0.14, 0.24, 16.5), "mk_emissive_cyan", bucket="raw")
        # Deep recessed outer tactical observation slits
        b.curtain_glass_bay((sx * 6.4, -6.9, 11.8), 4.2, 11.4, depth=1.1, n_mullions_x=2, n_decks_z=3, facing="-Y", tilt_x_deg=-9.0, lit_mask=(1, 0, 1))

    # Glowing Central Recessed Atmospheric Condenser Core inside the cleft sky-canyon (Z = 4..18m)!
    b.cylinder((0.0, 0.8, 10.5), 2.15, 12.6, "mk_gunmetal", segs=24, bucket="smooth")
    for zr in (6.5, 9.5, 12.5, 15.5):
        b.ring((0.0, 0.8, zr), 2.55, 2.05, 0.55, "mk_armor_hull", segs=24, bucket="mech")
        b.ring((0.0, 0.8, zr + 0.34), 2.38, 2.15, 0.16, "mk_emissive_cyan", segs=24, bucket="raw")
    b.cylinder((0.0, 0.8, 17.2), 1.65, 1.2, "mk_emissive_amber", segs=20, bucket="raw")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Exposed Warren truss sky-bridges & grated catwalks spanning the glowing cleft canyon!
    for zb in (9.5, 17.5):
        b.stamp_micro("mk_warren_truss_4m", loc=(0.0, -3.6, zb), scale=(1.65, 1.0, 1.0))
        b.stamp_micro("mk_catwalk_grate_4m", loc=(0.0, -3.6, zb + 0.62), scale=(1.55, 1.0, 1.0))
    # Tactical phased-array radar panels, comms dishes & tall telemetry masts on the twin chevron crowns!
    for sx in (-1.0, 1.0):
        b.stamp_micro("mk_phased_radar_panel", loc=(sx * 6.0, -3.2, H + 0.02), rot_deg=(0.0, 0.0, -18.0 if sx > 0 else 18.0), scale=1.25)
        b.stamp_micro("mk_sensor_mast_tall", loc=(sx * 6.4, 3.0, H + 0.02), scale=1.45)
        b.stamp_micro("mk_radiator_fin_bank", loc=(sx * 2.3, 4.8, 6.2), rot_deg=(0.0, 0.0, -90.0 if sx < 0 else 90.0), scale=1.15)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 2.1, -6.2, 4.02), rot_deg=(58.0, 0.0, 0.0), scale=1.1)
    b.stamp_micro("mk_comms_dish_assembly", loc=(0.0, -4.6, 4.02), scale=1.25)
    b.stamp_micro("mk_cryo_sphere_cluster", loc=(0.0, 5.6, 4.02), scale=1.15)

    # Wave 6F Tier-3 Split Monolith Atmospheric Condenser Piping, Valves, Heatsinks & Chevron Splice Detail
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Cleft canyon flanged condenser pipe manifolds, rotary shutoff valves & cooling-fin banks
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 2.55, 0.8, 7.2), pipe_r=0.18, bend_r=0.40, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 2.55, -0.6, 5.2), radius=0.22, spokes=5, stem_h=0.20,
            rot=(0.0, -sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 2.75, 2.2, 12.5), width=2.40, depth=0.24, height=1.20, fin_count=16,
            rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        # 2. Outer chevron blade recessed hex-bolt splice plates, collar louvers & gusset ribs
        for zb in (8.0, 16.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 9.8, 0.0, zb), width=1.05, height=0.78, thick=0.04,
                cols=3, rows=2, bolt_r=0.022, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 6.5, -8.98, 2.0), width=2.80, height=1.20, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 2.8, -3.6, 17.0), length=0.82, height=0.72, thick=0.06, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 6.0, -4.8, H + 0.08), radius=0.12, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 3. Condenser base anchor flange & braided coolant transfer loom
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.8, 4.02), outer_r=2.35, inner_r=1.80, height=0.20,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )


def build_mac_crown_terraced_observatory_20m(b: MacroBuilder) -> None:
    """15. Sculptural tiered curved wraparound panoramic glass observation dome & cantilevered viewing ring (20m)."""
    # Flared octagonal mechanical drum pedestal (Z = 0..5.2m)
    oct_bot = [(math.cos(math.pi / 4 * i + math.pi / 8) * 9.2, math.sin(math.pi / 4 * i + math.pi / 8) * 9.2) for i in range(8)]
    oct_mid = [(math.cos(math.pi / 4 * i + math.pi / 8) * 7.6, math.sin(math.pi / 4 * i + math.pi / 8) * 7.6) for i in range(8)]
    b.tapered_prism(oct_bot, oct_mid, 0.0, 5.2, mat="mk_gunmetal", bucket="macro_heavy")

    # Sweeping Cantilevered Circular Viewing Promenade Ring (R = 11.4m, Z = 5.2..6.8m, closed watertight lathe!)
    b.lathe([
        (7.4, 4.8), (11.4, 5.8), (11.6, 6.5), (10.8, 6.8), (8.2, 6.8), (7.4, 6.2)
    ], segs=32, mat="mk_armor_hull", bucket="macro_sweep", closed=True)
    b.ring((0.0, 0.0, 5.95), 11.48, 11.30, 0.16, "mk_emissive_cyan", segs=32, bucket="raw")

    # Panoramic 360-deg Wraparound Opaque Obsidian-Glazed Observatory Drum (R = 8.8m, Z = 6.8..12.6m, ZERO glass!)
    b.cylinder((0.0, 0.0, 9.7), 8.6, 5.6, "mac_obsidian_glaze", segs=24, bucket="plate", r_top=8.2)
    # Recessed interior structural ring accents
    b.cylinder((0.0, 0.0, 9.4), 6.2, 4.4, "mk_steel_dark", segs=20, bucket="plate")
    b.ring((0.0, 0.0, 11.2), 8.55, 8.38, 0.25, "mk_emissive_warm", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 8.6), 8.68, 8.48, 0.32, "mk_concrete", segs=24, bucket="plate")

    # Sculpted Curved Ribbed Titanium & Obsidian Geodesic Observatory Dome (Z = 12.6..19.4m, closed watertight!)
    dome_prof = []
    for k in range(10):
        ang = (k / 9.0) * (math.pi * 0.48)
        r = max(1.4, 8.3 * math.cos(ang))
        z = 12.4 + 7.0 * math.sin(ang)
        dome_prof.append((r, z))
    b.lathe(dome_prof, segs=24, mat="mac_obsidian_glaze", bucket="plate", closed=True)

    # 8 Swept Curved Structural Meridian Ribsarching over the entire glass rotunda & dome!
    rib_xz = [(8.75, 6.6)] + [(r + 0.18, z) for r, z in dome_prof]
    for i in range(8):
        a = i * math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.sweep_arch_ribbon(rib_xz, thickness_radial=0.62, depth_y=0.58, y_center=0.0, mat="mk_armor_hull", bucket="macro_sweep", chamfer=0.09)
        b.pop_xform()

    # Horizontal dome tension ring + apex crown lantern collar (Z = 19.4m)
    b.ring((0.0, 0.0, 12.6), 8.75, 7.95, 0.72, "mk_gunmetal", segs=24, bucket="heavy")
    b.cylinder((0.0, 0.0, 19.5), 2.15, 1.15, "mk_armor_hull", segs=20, bucket="heavy")
    b.ring((0.0, 0.0, 19.6), 2.22, 2.02, 0.18, "mk_emissive_cyan", segs=20, bucket="raw")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # 8 Radial diagonal blast braces supporting the cantilevered viewing ring + perimeter safety rails!
    for i in range(8):
        a_deg = i * 45.0
        a = math.radians(a_deg)
        b.stamp_micro(
            "mk_diag_blast_brace_4m",
            loc=(math.cos(a) * 7.8, math.sin(a) * 7.8, 1.5),
            rot_deg=(0.0, 0.0, a_deg - 90.0),
            scale=1.22,
        )
        b.stamp_micro(
            "mk_safety_rail_4m",
            loc=(math.cos(a) * 10.9, math.sin(a) * 10.9, 6.82),
            rot_deg=(0.0, 0.0, a_deg + 90.0),
            scale=(1.12, 1.0, 1.0),
        )
        if i % 2 == 0:
            b.stamp_micro(
                "mk_hvac_louver_bay_4m",
                loc=(math.cos(a) * 8.1, math.sin(a) * 8.1, 1.6),
                rot_deg=(0.0, 0.0, a_deg + 90.0),
                scale=0.95,
            )
            b.stamp_micro(
                "mk_floodlight_bank",
                loc=(math.cos(a) * 9.6, math.sin(a) * 9.6, 6.82),
                rot_deg=(48.0, 0.0, a_deg + 90.0),
            )
    b.stamp_micro("mk_sensor_mast_tall", loc=(0.0, 0.0, 20.05), scale=1.35)
    b.stamp_micro("mk_comms_dish_assembly", loc=(1.1, -0.8, 20.05), rot_deg=(0.0, 0.0, -30.0), scale=0.92)

    # Wave 6F Tier-3 Terraced Observatory Meridian Gussets, Ring Drainage, Benches & Pedestal Mechanicals
    a = t3.Tier3Adapter(b)
    for i in range(4):
        ang = i * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        # 1. Meridian rib base anchor flanges & structural gusset brackets around viewing ring
        t3.add_machined_anchor_flange(
            a, center=(8.75 * ca, 8.75 * sa, 6.82), outer_r=0.48, inner_r=0.26, height=0.12,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(8.40 * ca, 8.40 * sa, 12.0), length=0.72, height=0.68, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, ang), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        # 2. Pedestal drum HVAC louvers, recessed bolt plates & promenade viewing benches
        ang2 = ang + math.pi * 0.25
        c2, s2 = math.cos(ang2), math.sin(ang2)
        t3.add_angled_louver_vent_grille(
            a, center=(7.8 * c2, 7.8 * s2, 2.6), width=2.20, height=1.10, depth=0.14,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, ang2 + math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(7.8 * ca, 7.8 * sa, 2.6), width=0.92, height=0.68, thick=0.04,
            cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5, 0.0, ang + math.pi * 0.5),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_bullnose_slat_bench_deck(
            a, center=(9.85 * c2, 9.85 * s2, 7.22), length=2.40, depth=0.58, thick=0.07, slat_count=5,
            rot=(0.0, 0.0, ang2 + math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(10.9 * ca, 10.9 * sa, 6.84), radius=0.10, height=0.18,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
    # 3. Apex collar anchor flange & telemetry junction box
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 20.06), outer_r=0.82, inner_r=0.45, height=0.14,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )


def build_mac_crown_cantilever_helideck_16m(b: MacroBuilder) -> None:
    """16. Sculpted multi-tier cantilevered VIP starport flight deck (16m) using make_scifi_pad_material() — ZERO 'H'!"""
    # Rear Armored Flight-Control Penthouse anchored on tower shoulder (Y = +4..+12m, Z = 0..14.8m)
    b.chamfer_box((0.0, 7.8, 5.2), (18.4, 8.8, 10.4), cut=1.25, mat="mk_armor_hull", bucket="macro_heavy")
    b.chamfer_box((0.0, 7.6, 12.2), (14.2, 7.2, 4.4), cut=0.95, mat="mk_gunmetal", bucket="macro_heavy")
    # Angled panoramic flight-control tower glazing overlooking the cantilevered landing pad!
    b.curtain_glass_bay((0.0, 3.9, 12.2), 11.4, 3.0, depth=1.1, n_mullions_x=5, n_decks_z=1, facing="-Y", tilt_x_deg=14.0, lit_mask=(1,))
    b.chamfer_box((0.0, 7.4, 14.7), (15.0, 8.0, 0.72), cut=0.65, mat="mk_armor_hull", bucket="heavy")

    # Sweeping Stepped Cantilevered Armored Flight Deck jutting 16m past the shoulder (Y = -14..+4m, Z = 6.2..8.6m!)
    b.chamfer_box((0.0, -5.2, 7.45), (19.6, 18.8, 2.25), cut=2.8, mat="mk_armor_hull", bucket="macro_heavy")
    # Tapered underside keel spine sloping smoothly back to the tower attachment shoulder!
    b.tapered_prism(
        [(-5.6, 1.5), (5.6, 1.5), (7.8, 10.5), (-7.8, 10.5)],
        [(-8.2, -13.2), (8.2, -13.2), (8.8, 4.5), (-8.8, 4.5)],
        0.4, 6.4, mat="mk_gunmetal", bucket="macro_heavy",
    )
    # Recessed perimeter blast lip bevel + glowing cyan approach edge strips
    for sx in (-1.0, 1.0):
        b.box((sx * 9.82, -5.2, 7.55), (0.14, 12.6, 0.18), "mk_emissive_cyan", bucket="raw")
    b.box((0.0, -14.62, 7.55), (13.4, 0.14, 0.18), "mk_emissive_amber", bucket="raw")

    # Hardened 15.6m x 15.6m Sci-Fi Starship Pad Top Surface mapped cleanly [0..1] to `make_scifi_pad_material()` (ZERO 'H'!)
    b.pad_deck_quad((0.0, -5.4, 8.60), 15.6, 15.6, mat="mac_pad_surface")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # Heavy diagonal blast braces & longitudinal Warren trusses under the cantilevered flight deck belly!
    for sx in (-5.2, 0.0, 5.2):
        b.stamp_micro("mk_diag_blast_brace_4m", loc=(sx, 2.4, 0.8), rot_deg=(0.0, 0.0, 180.0), scale=1.85)
        b.stamp_micro_line("mk_warren_truss_4m", (sx, 0.8, 5.6), (sx, -11.2, 5.8), count=3, rot_deg=(0.0, 0.0, 90.0), scale=1.08)
    # Armored flight-deck edge bumper curbs + apron guidance bollards + approach laser beacon arms!
    for px in (-4.4, 0.0, 4.4):
        b.stamp_micro("mk_deck_curb_edge_4m", loc=(px, -14.1, 8.58), scale=1.05)
    for sx in (-1.0, 1.0):
        for py in (-10.0, -5.4, -0.8):
            b.stamp_micro("mk_deck_curb_edge_4m", loc=(sx * 9.3, py, 8.58), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0), scale=1.05)
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx * 7.8, -13.4, 8.58), scale=1.15)
        b.stamp_micro("mk_deck_strobe_bollard", loc=(sx * 7.8, 2.4, 8.58), scale=1.15)
        b.stamp_micro("mk_laser_beacon_arm", loc=(sx * 6.8, -14.6, 7.6), scale=1.25)
        b.stamp_micro("mk_floodlight_bank", loc=(sx * 6.8, 3.6, 9.6), rot_deg=(-24.0, 0.0, 0.0), scale=1.18)

    # Flush mag-lock pit + taxiway guide strip + `MAG-LOCK DECK` signage + rooftop radar/comms!
    b.stamp_micro("mk_maglock_deck_pit", loc=(0.0, -5.4, 8.62), scale=1.28)
    b.stamp_micro("mk_taxiway_guide_strip", loc=(0.0, -13.1, 8.61), rot_deg=(0.0, 0.0, 90.0), scale=1.15)
    b.stamp_micro("mk_holo_sign_housing", loc=(0.0, 3.3, 14.3), scale=1.55)
    b.stamp_micro("mk_phased_radar_panel", loc=(-4.4, 7.4, 15.08), rot_deg=(0.0, 0.0, 18.0), scale=1.15)
    b.stamp_micro("mk_comms_dish_assembly", loc=(4.4, 7.4, 15.08), rot_deg=(0.0, 0.0, -24.0), scale=1.15)

    # Wave 6F Tier-3 Cantilever Starport Helideck Working Flight-Ops Hardware (15.6m landing pad 100% CLEAR!)
    a = t3.Tier3Adapter(b)
    # 1. Flush perimeter deck tie-down D-rings & approach runoff grate frames tucked cleanly outside pad reticle
    for sx in (-1.0, 1.0):
        for dy in (-12.4, -5.4, +1.6):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 8.4, dy, 8.59), size=0.48, depth=0.055, ring_r=0.13,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
        # 2. Cantilever keel structural gusset brackets, fuel pipe manifolds, rotary shutoff valves & breaker panels
        t3.add_gusset_bracket_rib(
            a, center=(sx * 6.4, 2.0, 4.8), length=1.15, height=0.96, thick=0.075, flange_w=0.22,
            lightening_holes=3, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 7.4, 3.6, 9.2), pipe_r=0.15, bend_r=0.35, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 8.2, 3.6, 9.5), radius=0.20, spokes=5, stem_h=0.18,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 9.2, 7.8, 5.2), width=1.10, height=0.80, thick=0.04,
            cols=3, rows=2, bolt_r=0.022, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 8.6, -13.6, 8.62), radius=0.12, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 3. Penthouse face MFD flight-ops console & grated deck fuel-spill trench along rear apron edge
    t3.add_grated_trench_frame(
        a, center=(0.0, +2.65, 8.59), length=11.4, width=0.46, depth=0.08, bar_pitch=0.15,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-5.2, 3.42, 9.6), width=0.52, height=0.40, depth=0.08, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(+5.2, 3.42, 9.6), width=0.38, height=0.30, depth=0.12, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
    )


def build_mac_crown_foundry_stacks_24m(b: MacroBuilder) -> None:
    """17. Cohesive sculptural industrial crown (24m) w/ angled twin plasma-exhaust cowls, radiators & crane gantry."""
    W, D, H = 22.0, 18.0, 24.0
    # Heavy Brutalist Armored Boiler Plenum Base (Z = 0..6.4m)
    b.chamfer_box((0.0, 0.0, 3.2), (W, D, 6.4), cut=1.6, mat="mk_concrete", bucket="macro_heavy")
    b.chamfer_box((0.0, 0.0, 6.7), (W + 0.6, D + 0.6, 0.72), cut=1.6, mat="mk_gunmetal", bucket="heavy")

    # Twin Massive Angled Chamfered Plasma-Exhaust Thermal Cowls (canting dramatically outward 9 deg to Z = 24m!)
    for sx in (-1.0, 1.0):
        cowl_bot = [(sx * 3.0, -4.6), (sx * 9.8, -4.6), (sx * 9.8, 4.6), (sx * 3.0, 4.6)] if sx > 0 else [
            (-9.8, -4.6), (-3.0, -4.6), (-3.0, 4.6), (-9.8, 4.6)
        ]
        cowl_top = [(sx * 4.8, -3.6), (sx * 10.6, -3.6), (sx * 10.6, 3.6), (sx * 4.8, 3.6)] if sx > 0 else [
            (-10.6, -3.6), (-4.8, -3.6), (-4.8, 3.6), (-10.6, 3.6)
        ]
        b.tapered_prism(cowl_bot, cowl_top, 6.4, H, mat="mk_armor_hull", bucket="macro_heavy")
        # Sculpted angled armored exhaust shroud hood & glowing furnace plasma mouth!
        cx_top = sx * 7.7
        b.chamfer_box((cx_top, 0.0, H - 0.8), (6.4, 7.8, 2.2), cut=0.75, mat="mk_gunmetal", bucket="macro_heavy")
        # Recessed molten amber-orange thermal exhaust throat glow!
        b.box((cx_top, 0.0, H + 0.28), (4.4, 5.4, 0.25), "mk_emissive_amber", bucket="raw")
        # Sculpted external vertical cooling ribs & industrial orange stripe band!
        for ry in (-2.4, 0.0, 2.4):
            b.beam((sx * 9.8, ry, 7.0), (sx * 10.7, ry, H - 1.5), 0.75, 0.85, "mk_steel_frame", bucket="heavy")
        b.box((sx * 6.8, -4.52, 12.2), (5.2, 0.16, 1.35), "mk_accent_paint", bucket="plate")
        b.box((sx * 6.8, -4.58, 12.2), (4.6, 0.12, 0.24), "mk_emissive_amber", bucket="raw")

    # Central Armored Overhead Service Gantry Bridge spanning between the twin plasma stacks!
    b.chamfer_box((0.0, 0.0, 16.2), (9.8, 3.6, 1.4), cut=0.25, mat="mk_steel_frame", bucket="heavy", axis="X")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # 4 Dense Thermal Radiator Fin Banks flanking the plenum wings!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.stamp_micro("mk_radiator_fin_bank", loc=(sx * 6.4, sy * 9.0, 1.8), rot_deg=(0.0, 0.0, 180.0 if sy > 0 else 0.0), scale=1.35)
        # Heavy recessed turbine exhaust units on the outer boiler cheeks!
        b.stamp_micro("mk_turbine_exhaust_unit", loc=(sx * 11.1, 0.0, 3.6), rot_deg=(0.0, 0.0, -90.0 if sx > 0 else 90.0), scale=1.65)
        # Industrial pipe elbows feeding the twin stacks
        b.stamp_micro("mk_pipe_elbow_manifold", loc=(sx * 3.4, -6.2, 7.6), scale=1.25)
    # Central crane gantry Warren truss + hanging bridge-crane trolley hoist + cryo spheres + pipe manifolds!
    b.stamp_micro("mk_warren_truss_4m", loc=(0.0, -1.6, 16.2), scale=(2.1, 1.0, 1.15))
    b.stamp_micro("mk_warren_truss_4m", loc=(0.0, +1.6, 16.2), scale=(2.1, 1.0, 1.15))
    b.stamp_micro("mk_gantry_trolley_hoist", loc=(0.0, 0.0, 15.6), scale=1.35)
    b.stamp_micro("mk_cryo_sphere_cluster", loc=(0.0, 3.8, 7.05), scale=1.45)
    b.stamp_micro_line("mk_pipe_bundle_4m", (-2.0, -6.2, 7.6), (2.0, -6.2, 7.6), count=2, scale=1.2)
    b.stamp_micro_line("mk_catwalk_grate_4m", (-2.0, -7.8, 7.08), (2.0, -7.8, 7.08), count=2)
    b.stamp_micro_line("mk_safety_rail_4m", (-2.0, -8.5, 7.08), (2.0, -8.5, 7.08), count=2)
    b.stamp_micro("mk_floodlight_bank", loc=(0.0, -8.2, 7.1), rot_deg=(48.0, 0.0, 0.0), scale=1.2)

    # Wave 6F Tier-3 Gritty Industrial Foundry Stacks Boiler Manifolds, Valves, Heatsinks & Corrugated Shrouds
    a = t3.Tier3Adapter(b)
    for sx in (-1.0, 1.0):
        # 1. Heavy flanged exhaust/coolant manifolds, rotary shutoff handwheels & boiler splice plates
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 4.8, -5.2, 7.9), pipe_r=0.22, bend_r=0.46, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(sx * 3.8, -5.6, 8.2), radius=0.26, spokes=5, stem_h=0.22,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 6.8, -4.45, 16.5), width=4.8, height=3.2, depth=0.14, ribs=12,
            rot=(0.0, 0.0, 0.0), sheet_mat="gunmetal", frame_mat="frame", rivet_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 10.2, 0.0, 14.2), width=2.80, depth=0.28, height=1.40, fin_count=16,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 7.2, -9.02, 3.2), width=1.15, height=0.85, thick=0.045,
            cols=3, rows=2, bolt_r=0.024, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 4.4, 0.0, 15.2), length=0.95, height=0.88, thick=0.07, flange_w=0.20,
            lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 7.7, -3.5, H + 0.34), radius=0.14, height=0.24,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 2. Boiler plenum breaker panel, NEMA box & braided pressurized hydraulic feeder loom
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-2.4, -7.8, 8.2), width=0.56, height=0.44, depth=0.08, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-4.5, -5.8, 7.4), p1=(-1.5, -6.1, 7.2),
        p2=(+1.5, -6.1, 7.2), p3=(+4.5, -5.8, 7.4),
        radius=0.075, strands=3, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )


def build_mac_civic_spire_needle_36m(b: MacroBuilder) -> None:
    """18. Sweeping tapered multi-ribbed aerodynamic beacon spire rising 36m w/ phased-array wings & sky-beacon."""
    H = 36.0
    # Continuous Fluted Tapered Core Mast rising gracefully from R=3.4m to razor needle R=0.22m at Z=36m (closed watertight!)
    mast_prof = [
        (3.40, 0.0), (2.85, 4.5), (2.15, 10.0), (1.65, 15.0),
        (1.18, 21.0), (0.76, 27.0), (0.42, 32.0), (0.18, 36.0),
    ]
    b.lathe(mast_prof, segs=16, mat="mk_gunmetal", bucket="macro_sweep", closed=True)

    # 4 Sweeping Curved Aerodynamic Buttress Wing-Ribs rising symmetrically up the 36m spire!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        wing_secs = []
        for k in range(12 + 1):
            t = k / 12.0
            z = t * 31.0
            fl = (1.0 - t) ** 1.75
            r_out = 0.65 + 6.4 * fl
            r_in = max(0.35, 2.2 * (1.0 - t * 0.8))
            thick = 0.28 + 0.95 * fl
            wing_secs.append([
                (r_in, -thick * 0.5, z), (r_out, -thick * 0.24, z),
                (r_out, thick * 0.24, z), (r_in, thick * 0.5, z),
            ])
        b.loft_sections(wing_secs, mat="mk_armor_hull", bucket="macro_sweep")
        # Hairline cyan edge-light tracing up each curved airfoil spire rib!
        light_secs = []
        for k in range(10 + 1):
            t = k / 10.0
            z = 1.2 + t * 26.0
            fl = (1.0 - t) ** 1.75
            r_out = 0.72 + 6.4 * fl
            light_secs.append([
                (r_out, -0.07, z), (r_out + 0.14, -0.05, z),
                (r_out + 0.14, 0.05, z), (r_out, 0.07, z),
            ])
        b.loft_sections(light_secs, mat="mk_emissive_cyan", bucket="raw")
        b.pop_xform()

    # Telemetry Sensor Collar Rings at Z = 12.5m, 20.5m, 28.0m + Apex Aviation Sky-Beacon!
    for zc, r_o, r_i, h_r in ((12.5, 2.85, 1.85, 1.25), (20.5, 2.05, 1.15, 0.95), (28.0, 1.25, 0.62, 0.70)):
        b.ring((0.0, 0.0, zc), r_o, r_i, h_r, "mk_armor_hull", segs=16, bucket="heavy")
        b.ring((0.0, 0.0, zc), r_o + 0.06, r_o - 0.06, 0.16, "mk_emissive_cyan", segs=16, bucket="raw")
    # Crisp glowing red aviation beacon tip at Z = 36.2m
    b.cylinder((0.0, 0.0, 35.8), 0.34, 0.95, "mk_chrome", segs=12, bucket="smooth")
    b.sphere((0.0, 0.0, 36.45), 0.36, "mk_emissive_red", u_segs=16, v_segs=10, bucket="raw")

    # === STAMPED HYPER-DETAILED `micro_kit` SUBCOMPONENTS ===
    # 4 Aero shroud fins at root shoulders, 4 radial phased-array radar tiles, 2 comms dishes, collars & uplights!
    for i in range(4):
        a_deg = i * 90.0
        a = math.radians(a_deg)
        b.stamp_micro("mk_aero_shroud_fin_4m", loc=(math.cos(a) * 3.8, math.sin(a) * 3.8, 0.0), rot_deg=(0.0, 0.0, a_deg + 90.0), scale=1.35)
        b.stamp_micro("mk_phased_radar_panel", loc=(math.cos(a) * 2.45, math.sin(a) * 2.45, 13.1), rot_deg=(0.0, 0.0, a_deg + 90.0), scale=0.92)
        b.stamp_micro("mk_conduit_riser_4m", loc=(math.cos(a) * 2.55, math.sin(a) * 2.55, 4.5), rot_deg=(0.0, 0.0, a_deg + 90.0), scale=1.05)
        b.stamp_micro("mk_floodlight_bank", loc=(math.cos(a) * 5.2, math.sin(a) * 5.2, 0.05), rot_deg=(58.0, 0.0, a_deg + 90.0))
    for i in (0, 2):
        a_deg = i * 90.0 + 45.0
        a = math.radians(a_deg)
        b.stamp_micro("mk_comms_dish_assembly", loc=(math.cos(a) * 1.65, math.sin(a) * 1.65, 20.95), rot_deg=(0.0, 0.0, a_deg + 90.0), scale=0.88)
    for zcol, sc_c in ((10.0, 2.3), (18.0, 1.55), (25.5, 1.05)):
        b.stamp_micro("mk_column_collar_band", loc=(0.0, 0.0, zcol), scale=sc_c)

    # Wave 6F Tier-3 Civic Spire Needle Base Anchor Flanges, Wing Gussets, Cooling Fins & Aviation Strobe Collars
    a = t3.Tier3Adapter(b)
    # 1. Heavy base anchor flange + telemetry collar ring anchor flanges
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.02), outer_r=3.65, inner_r=2.90, height=0.22,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        # 2. Buttress wing-rib base gusset brackets & splice bolt plates
        t3.add_gusset_bracket_rib(
            a, center=(3.8 * ca, 3.8 * sa, 1.2), length=0.88, height=0.82, thick=0.065, flange_w=0.18,
            lightening_holes=2, rot=(0.0, 0.0, ang), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(2.4 * ca, 2.4 * sa, 6.5), width=0.82, height=0.62, thick=0.036,
            cols=3, rows=2, bolt_r=0.020, rot=(math.pi * 0.5, 0.0, ang + math.pi * 0.5),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        # 3. Telemetry ring RF cooling heatsinks, junction boxes & aviation warning strobes
        ang_c = i * math.pi * 0.5
        cc, sc = math.cos(ang_c), math.sin(ang_c)
        t3.add_cooling_fin_heatsink_block(
            a, center=(2.55 * cc, 2.55 * sc, 12.5), width=1.10, depth=0.18, height=0.85, fin_count=10,
            rot=(0.0, 0.0, ang_c + math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(2.85 * cc, 2.85 * sc, 2.4), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, ang_c + math.pi * 0.5), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(1.95 * cc, 1.95 * sc, 21.05), radius=0.10, height=0.18,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
        )
    # 4. Vertical RF waveguide braided looms climbing the spire core
    for sgn in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(sgn * 2.9, 0.0, 1.5), p1=(sgn * 2.2, 0.0, 9.5),
            p2=(sgn * 1.5, 0.0, 18.5), p3=(sgn * 0.9, 0.0, 27.5),
            radius=0.05, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )


# ===========================================================================
# CANONICAL 18-MODULE MACRO ARCHITECTURAL CATALOG REGISTRY
# ===========================================================================
MACRO_CATALOG: list[dict[str, Any]] = [
    # 1. Sweeping Multi-Storey Structural Gestures (6)
    {"id": "mac_flared_mega_buttress_32m",     "category": "1_structural", "floors": 8,  "builder": build_mac_flared_mega_buttress_32m,     "desc": "32m 8-storey sweeping flared corner pylon w/ micro_kit braces & cyan spine"},
    {"id": "mac_battered_arcology_wall_28m",   "category": "1_structural", "floors": 7,  "builder": build_mac_battered_arcology_wall_28m,   "desc": "28m 7-storey 14-deg sloped arcology wall w/ canyon glazing & HVAC louvers"},
    {"id": "mac_diagrid_exoskeleton_24m",      "category": "1_structural", "floors": 6,  "builder": build_mac_diagrid_exoskeleton_24m,      "desc": "24m 6-storey curved diamond-diagrid titanium mega-frame w/ gusset nodes"},
    {"id": "mac_curved_prow_spine_32m",        "category": "1_structural", "floors": 8,  "builder": build_mac_curved_prow_spine_32m,        "desc": "32m 8-storey curved knife-edge building prow w/ glass atrium slit & fins"},
    {"id": "mac_monumental_arch_portal_20m",   "category": "1_structural", "floors": 5,  "builder": build_mac_monumental_arch_portal_20m,   "desc": "20m x 24m 5-storey pointed-parabolic civic/starport entry arch portal"},
    {"id": "mac_stepped_cantilever_spine_24m", "category": "1_structural", "floors": 6,  "builder": build_mac_stepped_cantilever_spine_24m, "desc": "24m 6-storey stepped overhanging wing w/ exposed Warren trusses & actuators"},
    # 2. Multi-Storey Cutouts, Overhangs & Bridges (6)
    {"id": "mac_cantilever_skyprow_16m",       "category": "2_cutouts",    "floors": 4,  "builder": build_mac_cantilever_skyprow_16m,       "desc": "16m 4-storey angled glass-titanium command prow jutting 16m horizontally"},
    {"id": "mac_carved_sky_atrium_20m",        "category": "2_cutouts",    "floors": 5,  "builder": build_mac_carved_sky_atrium_20m,        "desc": "20m 5-storey carved open-air terraced sky-garden void through tower torso"},
    {"id": "mac_double_deck_skyvault_24m",     "category": "2_cutouts",    "floors": 3,  "builder": build_mac_double_deck_skyvault_24m,     "desc": "24m-span 2-storey arched titanium-and-glass sky-bridge vault w/ trusses"},
    {"id": "mac_cascading_terrace_podium_16m", "category": "2_cutouts",    "floors": 4,  "builder": build_mac_cascading_terrace_podium_16m, "desc": "16m 4-storey tiered civic grand-stair podium w/ -6m burial skirt"},
    {"id": "mac_recessed_hangar_canyon_20m",   "category": "2_cutouts",    "floors": 5,  "builder": build_mac_recessed_hangar_canyon_20m,   "desc": "20m 5-storey armored tower-side starship hangar bay w/ hoist & laser rails"},
    {"id": "mac_twin_shaft_collar_16m",        "category": "2_cutouts",    "floors": 4,  "builder": build_mac_twin_shaft_collar_16m,        "desc": "16m 4-storey structural belt uniting twin shafts w/ cooling drums & lobby"},
    # 3. Cohesive Sculpted Multi-Storey Crowns & Landmarks (6)
    {"id": "mac_crown_swept_sail_28m",         "category": "3_crowns",     "floors": 7,  "builder": build_mac_crown_swept_sail_28m,         "desc": "28m sweeping asymmetrical curved aerospace sail-blade crown"},
    {"id": "mac_crown_split_monolith_24m",     "category": "3_crowns",     "floors": 6,  "builder": build_mac_crown_split_monolith_24m,     "desc": "24m cleft brutalist twin-chevron crown framing atmospheric condenser"},
    {"id": "mac_crown_terraced_observatory_20m","category":"3_crowns",     "floors": 5,  "builder": build_mac_crown_terraced_observatory_20m,"desc":"20m tiered curved wraparound glass observatory dome & viewing ring"},
    {"id": "mac_crown_cantilever_helideck_16m","category": "3_crowns",     "floors": 4,  "builder": build_mac_crown_cantilever_helideck_16m,"desc":"16m cantilevered VIP starport flight deck (make_scifi_pad_material, ZERO H)"},
    {"id": "mac_crown_foundry_stacks_24m",     "category": "3_crowns",     "floors": 6,  "builder": build_mac_crown_foundry_stacks_24m,     "desc": "24m sculptural industrial crown w/ angled plasma-exhaust cowls & gantry"},
    {"id": "mac_civic_spire_needle_36m",       "category": "3_crowns",     "floors": 10, "builder": build_mac_civic_spire_needle_36m,       "desc": "36m sweeping multi-ribbed aerodynamic beacon spire w/ radar wings"},
]
MACRO_CATALOG_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in MACRO_CATALOG}


# ===========================================================================
# MACRO CACHE, INSTANCING & SELF-CONTAINED GLB EXPORT
# ===========================================================================

def _apply_mat_overrides(obj: bpy.types.Object, mat_overrides: dict[str, bpy.types.Material] | None) -> None:
    if not mat_overrides or not obj.data:
        return
    slot_keys = json.loads(obj.data.get("mk_slot_keys", "[]"))
    for idx, sk in enumerate(slot_keys):
        if sk in mat_overrides and idx < len(obj.material_slots):
            obj.material_slots[idx].link = "OBJECT"
            obj.material_slots[idx].material = mat_overrides[sk]


def stamp_macro(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    mac_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    *,
    name: str | None = None,
) -> list[bpy.types.Object]:
    """Instantiates a cohesive multi-floor macro module (sculpted macro shell + ALL its
    stamped `micro_kit` hyper-detail children) with full per-instance material theming!
    """
    entry = macro_cache[mac_id]
    shell_mesh: bpy.types.Mesh = entry["shell_mesh"]
    stamps: list[dict[str, Any]] = entry["stamps"]

    target_col = collection if collection is not None else bpy.context.scene.collection
    if isinstance(scale, (int, float)):
        sc_vec = Vector((float(scale), float(scale), float(scale)))
    else:
        sc_vec = Vector(scale)

    shell_obj = bpy.data.objects.new(name or mac_id, shell_mesh)
    shell_obj.location = Vector(loc)
    shell_obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    shell_obj.scale = sc_vec
    target_col.objects.link(shell_obj)
    _apply_mat_overrides(shell_obj, mat_overrides)

    out_objs: list[bpy.types.Object] = [shell_obj]
    for st in stamps:
        pid = st["part_id"]
        if pid not in mk_cache:
            continue
        child = mk.stamp(
            mk_cache, pid,
            loc=st["loc"], rot=st["rot"], scale=st["scale"],
            collection=target_col, mat_overrides=mat_overrides,
        )
        child.parent = shell_obj
        out_objs.append(child)

    return out_objs


def _export_objs_glb(objs: list[bpy.types.Object], filepath: str) -> None:
    from loc_kit.geom import export_objs_glb

    export_objs_glb(objs, filepath)


def build_macro_kit_cache(
    mk_cache: dict[str, bpy.types.Mesh],
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> dict[str, dict[str, Any]]:
    """Builds all 18 multi-floor macro architectural modules (or a `part_ids` subset), caches
    their shells & micro-stamps, exports self-contained `.glb` files, and writes manifest.
    """
    mats = theme_mats if theme_mats is not None else build_macro_theme_materials("studio")
    cache: dict[str, dict[str, Any]] = {}
    manifest_modules: list[dict[str, Any]] = []
    total_all_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    targets = [spec for spec in MACRO_CATALOG if wanted is None or spec["id"] in wanted]

    for idx, spec in enumerate(targets, 1):
        mid = spec["id"]
        builder_fn: Callable[[MacroBuilder], None] = spec["builder"]
        mb = MacroBuilder(mid)
        builder_fn(mb)
        shell_mesh = mb.finish(mats)

        shell_tris = mk._mesh_tri_count(shell_mesh)
        micro_tris = sum(mk._mesh_tri_count(mk_cache[st["part_id"]]) for st in mb.stamps if st["part_id"] in mk_cache)
        total_tris = shell_tris + micro_tris
        unique_micro = sorted({st["part_id"] for st in mb.stamps if st["part_id"] in mk_cache})

        entry = {
            "id": mid,
            "category": spec["category"],
            "floors": spec["floors"],
            "desc": spec["desc"],
            "shell_mesh": shell_mesh,
            "stamps": mb.stamps,
            "shell_tris": shell_tris,
            "micro_tris": micro_tris,
            "total_tris": total_tris,
            "micro_instances": len(mb.stamps),
            "unique_micro_parts": unique_micro,
        }
        cache[mid] = entry

        # Instantiate temporarily to compute true world bounds & export self-contained GLB
        tmp_objs = stamp_macro(cache, mk_cache, mid, loc=(0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in tmp_objs if o.type == "MESH" for c in o.bound_box]
        bmin = [round(min(p.x for p in pts), 3), round(min(p.y for p in pts), 3), round(min(p.z for p in pts), 3)]
        bmax = [round(max(p.x for p in pts), 3), round(max(p.y for p in pts), 3), round(max(p.z for p in pts), 3)]
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        entry["bounds_min"] = bmin
        entry["bounds_max"] = bmax
        entry["size_m"] = size

        if export_dir:
            glb_path = os.path.join(export_dir, f"{mid}.glb")
            _export_objs_glb(tmp_objs, glb_path)

        for o in tmp_objs:
            bpy.data.objects.remove(o, do_unlink=True)

        total_all_tris += total_tris
        manifest_modules.append({
            "index": idx,
            "id": mid,
            "category": spec["category"],
            "floors_spanned": spec["floors"],
            "description": spec["desc"],
            "shell_tris": shell_tris,
            "micro_tris": micro_tris,
            "total_tris": total_tris,
            "micro_instances": len(mb.stamps),
            "unique_micro_parts": unique_micro,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "glb": f"{mid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[macro_arch_kit] ({idx:02d}/18) {mid:34s} | {total_tris:7,d} tris "
                f"(shell {shell_tris:5,d} + {len(mb.stamps):2d} micro {micro_tris:6,d}) | "
                f"{size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_MultiFloor_MacroArchKit",
            "version": "1.0",
            "module_count": len(manifest_modules),
            "total_combined_tris": total_all_tris,
            "categories": sorted({m["category"] for m in manifest_modules}),
            "modules": manifest_modules,
        }
        mpath = os.path.join(export_dir, "macro_arch_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(f"[macro_arch_kit] Manifest written: {mpath} (18 modules, {total_all_tris:,d} total tris)", flush=True)

    return cache


# ===========================================================================
# 6 RADICALLY DISTINCT, COHESIVE HERO BUILDINGS (ZERO STACKED-PANCAKE LOOK!)
# ===========================================================================
# Each hero building fuses continuous sculpted monolithic massing cores WITH
# our sweeping multi-floor `macro_arch_kit` gestures + `micro_kit` detail!

_CORE_MESH_CACHE: dict[str, bpy.types.Mesh] = {}


def _get_or_build_core(
    key: str,
    build_fn: Callable[[MacroBuilder], None],
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Mesh:
    mesh = _CORE_MESH_CACHE.get(key)
    if mesh is not None and mesh.name in bpy.data.meshes:
        return mesh
    b = MacroBuilder(key)
    build_fn(b)
    mesh = b.finish(mats)
    _CORE_MESH_CACHE[key] = mesh
    return mesh


def _place_core(
    core_mesh: bpy.types.Mesh,
    parent: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc=(0.0, 0.0, 0.0),
) -> bpy.types.Object:
    obj = bpy.data.objects.new(core_mesh.name, core_mesh)
    obj.location = Vector(loc)
    col.objects.link(obj)
    _apply_mat_overrides(obj, mats)
    obj.parent = parent
    return obj


def _add_macro(
    parent: bpy.types.Object,
    all_objs: list[bpy.types.Object],
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    mac_id: str,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    col: bpy.types.Collection | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
) -> bpy.types.Object:
    objs = stamp_macro(macro_cache, mk_cache, mac_id, loc=loc, rot_deg=rot_deg, scale=scale, collection=col, mat_overrides=mats)
    objs[0].parent = parent
    all_objs.extend(objs)
    return objs[0]


def _make_tapered_sculpted_shaft(
    b: MacroBuilder,
    z0: float,
    z1: float,
    w0: float,
    d0: float,
    w1: float,
    d1: float,
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    cut_frac: float = 0.14,
    n_decks_z: int = 8,
    glaze_sides: tuple[str, ...] = ("-Y", "+Y", "-X", "+X"),
    vertical_fin_ribs: bool = True,
) -> None:
    """Builds a continuous tapered monolithic skyscraper shaft with deep vertical glazing slots
    and continuous vertical architectural blades (ZERO horizontal pancake floor stacking!)."""
    H = z1 - z0
    zc = (z0 + z1) * 0.5
    p_bot = _chamfer_rect_ring(cx, cy, z0, w0, d0, cut=min(w0, d0) * cut_frac)
    p_top = _chamfer_rect_ring(cx, cy, z1, w1, d1, cut=min(w1, d1) * cut_frac)
    b.loft_sections([p_bot, p_top], mat="mk_armor_hull", bucket="macro_heavy")

    # Continuous deep vertical curtain-glass bays carved across the tapered shaft faces
    # Placed proud along the exact tapered face so glazing NEVER clips into the concrete/titanium core!
    wm, dm = (w0 + w1) * 0.5, (d0 + d1) * 0.5
    slope_y = math.degrees(math.atan2((d0 - d1) * 0.5, H))
    slope_x = math.degrees(math.atan2((w0 - w1) * 0.5, H))
    # Grand vertical architectural glazing bays (triple-height atrium rhythm — ZERO tiny floor-by-floor grids!)
    atrium_decks = max(2, min(5, n_decks_z // 3))
    if "-Y" in glaze_sides:
        b.curtain_glass_bay((cx, cy - dm * 0.5 - 0.18, zc), wm * 0.48, H - 4.0, depth=1.35, n_mullions_x=2, n_decks_z=atrium_decks, facing="-Y", tilt_x_deg=-slope_y, lit_mask=(1, 0, 1, 1, 0))
    if "+Y" in glaze_sides:
        b.curtain_glass_bay((cx, cy + dm * 0.5 + 0.18, zc), wm * 0.48, H - 4.0, depth=1.35, n_mullions_x=2, n_decks_z=atrium_decks, facing="+Y", tilt_x_deg=-slope_y, lit_mask=(1, 1, 0, 1, 1))
    if "-X" in glaze_sides:
        b.curtain_glass_bay((cx - wm * 0.5 - 0.18, cy, zc), dm * 0.48, H - 4.0, depth=1.35, n_mullions_x=2, n_decks_z=atrium_decks, facing="-X", tilt_x_deg=-slope_x, lit_mask=(0, 1, 1, 0, 1))
    if "+X" in glaze_sides:
        b.curtain_glass_bay((cx + wm * 0.5 + 0.18, cy, zc), dm * 0.48, H - 4.0, depth=1.35, n_mullions_x=2, n_decks_z=atrium_decks, facing="+X", tilt_x_deg=-slope_x, lit_mask=(1, 0, 1, 1, 1))

    # Sweeping continuous vertical titanium spine fins running unbroken from z0 to z1!
    if vertical_fin_ribs:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                p0 = (cx + sx * w0 * 0.44, cy + sy * d0 * 0.44, z0)
                p1 = (cx + sx * w1 * 0.44, cy + sy * d1 * 0.44, z1)
                b.beam(p0, p1, 1.35, 1.35, "mk_gunmetal", bucket="macro_sweep")
        # Twin sculpted mid-face architectural reveal pilasters flanking the vertical glazing!
        for sx in (-0.26, 0.26):
            b.beam((cx + sx * w0, cy - d0 * 0.50, z0), (cx + sx * w1, cy - d1 * 0.50, z1), 0.78, 0.92, "mk_steel_frame", bucket="macro_sweep")
            b.beam((cx + sx * w0, cy + d0 * 0.50, z0), (cx + sx * w1, cy + d1 * 0.50, z1), 0.78, 0.92, "mk_steel_frame", bucket="macro_sweep")
        # Subtle recessed horizontal monumental architectural expansion seams every ~24m (80/20 rhythm!)
        n_seams = max(1, int(H / 26.0))
        for si in range(1, n_seams + 1):
            ts = si / (n_seams + 1)
            zs = z0 + ts * H
            ws = w0 + (w1 - w0) * ts
            ds = d0 + (d1 - d0) * ts
            b.chamfer_box((cx, cy, zs), (ws + 0.28, ds + 0.28, 0.42), cut=min(ws, ds) * cut_frac, mat="mk_gunmetal", bucket="heavy")


def build_hero_sovereign_spire(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """01 Sovereign Flared Arcology Spire (~180m tall) — flared 32m corner buttresses +
    battered arcology walls + carved 20m sky-atrium + swept sail crown + 36m spire needle!
    """
    mats = build_macro_theme_materials("sovereign_arctic")
    root = bpy.data.objects.new("Hero_01_Sovereign_Arcology_Spire", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Continuous tapered monolithic lower torso (Z = 14..82m) + upper sculpted torso (Z = 101..132m)
        _make_tapered_sculpted_shaft(b, 14.0, 82.0, 29.0, 25.0, 23.0, 20.0, n_decks_z=12)
        _make_tapered_sculpted_shaft(b, 100.5, 132.0, 22.0, 19.0, 18.5, 16.5, n_decks_z=6)
        # Hairline glowing cyan vertical spine ribs connecting the whole 132m silhouette!
        for sx in (-1.0, 1.0):
            b.beam((sx * 14.0, -12.4, 16.0), (sx * 9.3, -8.3, 132.0), 0.24, 0.24, "mk_emissive_cyan", bucket="raw")
            b.beam((sx * 14.0, +12.4, 16.0), (sx * 9.3, +8.3, 132.0), 0.24, 0.24, "mk_emissive_cyan", bucket="raw")

    objs.append(_place_core(_get_or_build_core("core_sovereign_spire", _core, mats), root, col, mats))

    # Grounding Cascading Terrace Podium (-6m..+16m) + Monumental 20m Entry Arch Portal!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_cascading_terrace_podium_16m", loc=(0.0, 0.0, 0.0), scale=(1.25, 1.25, 1.0), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_monumental_arch_portal_20m", loc=(0.0, -15.5, 0.0), scale=(0.95, 0.95, 1.0), col=col, mats=mats)

    # 4 Monumental Sweeping Flared Corner Mega-Buttresses gripping the tower's lower 64m!
    for sx, sy, yaw in ((-1, -1, -45), (1, -1, 45), (1, 1, 135), (-1, 1, -135)):
        _add_macro(
            root, objs, macro_cache, mk_cache, "mac_flared_mega_buttress_32m",
            loc=(sx * 14.6, sy * 12.8, 12.0), rot_deg=(0.0, 0.0, yaw), scale=(1.25, 1.25, 1.75), col=col, mats=mats,
        )

    # Continuous 7-Storey Sloped Battered Arcology Walls anchoring front & rear mid-shaft (Z = 22..72m)!
    for sy, yaw in ((-11.2, 0.0), (11.2, 180.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(0.0, sy, 22.0), rot_deg=(0.0, 0.0, yaw), scale=(1.35, 1.1, 1.75), col=col, mats=mats)

    # Dramatic 5-Storey Carved Open-Air Sky-Atrium Void punched straight through Z = 81..101m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_carved_sky_atrium_20m", loc=(0.0, 0.0, 81.0), scale=(1.12, 1.12, 1.02), col=col, mats=mats)

    # Curved aerodynamic prow spines flanking the upper shaft (Z = 100..132m)
    for sx, yaw in ((-10.2, -90.0), (10.2, 90.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_curved_prow_spine_32m", loc=(sx, 0.0, 100.0), rot_deg=(0.0, 0.0, yaw), scale=(0.88, 0.82, 1.0), col=col, mats=mats)

    # Iconic Sweeping 28m Aerospace Sail Crown (Z = 131..159m) + 36m Spire Needle reaching ~182m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_swept_sail_28m", loc=(0.0, 0.0, 131.0), scale=(1.05, 1.05, 1.05), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_civic_spire_needle_36m", loc=(-2.2, 1.2, 146.0), scale=(0.85, 0.85, 1.02), col=col, mats=mats)

    return root, objs, {"name": "01 SOVEREIGN FLARED ARCOLOGY SPIRE", "height_m": 182, "theme": "sovereign_arctic"}


def build_hero_corporate_skyprow(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """02 Cantilevered Corporate Skyprow HQ (~140m tall) — curved knife-edge prow +
    16m cantilevered skyprow overhang + diagrid flanks + terraced observatory crown!
    """
    mats = build_macro_theme_materials("corporate_obsidian")
    root = bpy.data.objects.new("Hero_02_Corporate_Skyprow_HQ", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Sleek obsidian-glass tapered stealth tower body with champagne-gold vertical ribs (Z = 0..118m)
        _make_tapered_sculpted_shaft(b, 0.0, 118.0, 26.0, 22.0, 20.0, 18.0, n_decks_z=18, cut_frac=0.18)
        b.chamfer_box((0.0, 0.0, -3.0), (28.0, 24.0, 6.2), cut=3.2, mat="mk_concrete", bucket="macro_heavy")
        for sx in (-1.0, 1.0):
            b.beam((sx * 12.6, -10.8, 0.0), (sx * 9.8, -8.8, 118.0), 0.45, 0.45, "mk_steel_frame", bucket="macro_sweep")
            b.beam((sx * 12.8, -10.9, 2.0), (sx * 10.0, -8.9, 117.0), 0.16, 0.16, "mk_emissive_amber", bucket="raw")

    objs.append(_place_core(_get_or_build_core("core_corporate_skyprow", _core, mats), root, col, mats))

    # Continuous Sweeping Curved Knife-Edge Building Prow rising up the front spine!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_curved_prow_spine_32m", loc=(0.0, -9.8, 0.0), scale=(1.22, 1.15, 2.10), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_curved_prow_spine_32m", loc=(0.0, -8.2, 84.0), scale=(1.05, 0.96, 1.08), col=col, mats=mats)

    # Jaw-Dropping 16m Cantilevered Corporate Command Skyprow jutting straight out at Z = 68m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_cantilever_skyprow_16m", loc=(0.0, -10.4, 66.0), scale=(1.12, 1.15, 1.08), col=col, mats=mats)

    # Sweeping 6-Storey Curved Diamond-Diagrid Exoskeleton wrapping BOTH flanks continuously!
    for sx, yaw in ((-11.2, -90.0), (11.2, 90.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_diagrid_exoskeleton_24m", loc=(sx, 0.0, 16.0), rot_deg=(0.0, 0.0, yaw), scale=(1.12, 1.0, 1.95), col=col, mats=mats)
        _add_macro(root, objs, macro_cache, mk_cache, "mac_diagrid_exoskeleton_24m", loc=(sx * 0.92, 0.0, 64.0), rot_deg=(0.0, 0.0, yaw), scale=(1.02, 1.0, 2.15), col=col, mats=mats)

    # Counter-Cantilevered Rear Stepped Overhang Wing balancing the dramatic asymmetric silhouette!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_stepped_cantilever_spine_24m", loc=(0.0, 9.5, 40.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.15, 1.05, 1.55), col=col, mats=mats)

    # Crowned by the Sculptural 20m Terraced Glass Observatory Dome (~140m total height!)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_terraced_observatory_20m", loc=(0.0, 0.0, 117.5), scale=(1.06, 1.06, 1.08), col=col, mats=mats)

    return root, objs, {"name": "02 CANTILEVERED CORPORATE SKYPROW HQ", "height_m": 140, "theme": "corporate_obsidian"}


def build_hero_starport_citadel(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """03 Monumental Starport Arch Citadel (~110m tall) — 20m parabolic entry arch +
    recessed 20m tower hangar canyon + split monolith crown + VIP cantilevered pad (ZERO 'H')!
    """
    mats = build_macro_theme_materials("starport_citadel")
    root = bpy.data.objects.new("Hero_03_Starport_Arch_Citadel", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Broad armored civic-starport citadel monolith (Z = 14..86m)
        _make_tapered_sculpted_shaft(b, 14.0, 86.0, 32.0, 26.0, 26.0, 22.0, n_decks_z=12, glaze_sides=("+Y", "-X", "+X"))
        # Front upper armored bulkhead above the recessed hangar canyon
        b.curtain_glass_bay((0.0, -11.8, 74.0), 18.0, 16.0, depth=1.2, n_mullions_x=5, n_decks_z=4, facing="-Y", lit_mask=(1, 1, 1, 1))
        b.chamfer_box((0.0, 0.0, -3.0), (38.0, 32.0, 6.2), cut=2.4, mat="mk_concrete", bucket="macro_heavy")

    objs.append(_place_core(_get_or_build_core("core_starport_citadel", _core, mats), root, col, mats))

    # Grand Starport Entrance: Cascading Terrace Podium + Soaring 20m Parabolic Entry Arch Portal!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_cascading_terrace_podium_16m", loc=(0.0, 2.0, 0.0), scale=(1.18, 1.15, 0.95), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_monumental_arch_portal_20m", loc=(0.0, -14.2, 0.0), scale=(1.15, 1.05, 1.18), col=col, mats=mats)

    # Flanked by 7-Storey Sloped Battered Arcology Walls on both sides!
    for sx, yaw in ((-14.2, -90.0), (14.2, 90.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(sx, 0.0, 16.0), rot_deg=(0.0, 0.0, yaw), scale=(1.35, 1.05, 2.25), col=col, mats=mats)

    # Soaring 5-Storey Tower-Side Recessed Starship Hangar Canyon at Z = 40..62m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_recessed_hangar_canyon_20m", loc=(0.0, -10.5, 38.0), scale=(1.12, 1.05, 1.12), col=col, mats=mats)

    # Dramatic Side-Jutting VIP Cantilevered Starport Flight Deck (`make_scifi_pad_material`, ZERO 'H'!) at Z = 72m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_cantilever_helideck_16m", loc=(18.5, -1.5, 68.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.02, 1.02, 1.02), col=col, mats=mats)

    # Crowned by the Cleft Brutalist Twin-Chevron Split Monolith Crown (Z = 85..111m)!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_split_monolith_24m", loc=(0.0, 0.0, 85.0), scale=(1.15, 1.12, 1.08), col=col, mats=mats)

    return root, objs, {"name": "03 MONUMENTAL STARPORT ARCH CITADEL", "height_m": 111, "theme": "starport_citadel"}


def build_hero_skyvault_exchange(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """04 Twin-Shaft Skyvault Exchange (~150m tall) — twin diagrid skyscraper shafts united by
    a massive 4-storey collar belt & soaring 24m double-deck arched skyvault bridge!
    """
    mats = build_macro_theme_materials("skyvault_exchange")
    root = bpy.data.objects.new("Hero_04_TwinShaft_Skyvault_Exchange", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Twin slender distinct skyscraper shafts separated by a 16m sky chasm (X = -15.5m & +15.5m)!
        _make_tapered_sculpted_shaft(b, 0.0, 122.0, 15.0, 16.5, 12.6, 14.0, cx=-15.5, n_decks_z=16, cut_frac=0.18)
        _make_tapered_sculpted_shaft(b, 0.0, 112.0, 15.0, 16.5, 12.6, 14.0, cx=+15.5, n_decks_z=15, cut_frac=0.18)
        # Shared sculpted civic plinth uniting both towers cleanly to the ground (-6m burial skirt!)
        b.chamfer_box((0.0, 0.0, -3.0), (50.0, 24.0, 6.2), cut=2.8, mat="mk_concrete", bucket="macro_heavy")
        b.chamfer_box((0.0, 0.0, 2.2), (48.0, 22.0, 4.4), cut=2.4, mat="mk_gunmetal", bucket="macro_heavy")

    objs.append(_place_core(_get_or_build_core("core_skyvault_exchange", _core, mats), root, col, mats))

    # Sweeping Diamond-Diagrid Exoskeleton wrapping BOTH shafts (lower + upper tiers!)
    for sx in (-15.5, 15.5):
        for sy, yaw in ((-7.2, 0.0), (7.2, 180.0)):
            _add_macro(root, objs, macro_cache, mk_cache, "mac_diagrid_exoskeleton_24m", loc=(sx, sy, 4.0), rot_deg=(0.0, 0.0, yaw), scale=(0.94, 0.90, 1.50), col=col, mats=mats)
            _add_macro(root, objs, macro_cache, mk_cache, "mac_diagrid_exoskeleton_24m", loc=(sx, sy * 0.92, 58.0), rot_deg=(0.0, 0.0, yaw), scale=(0.88, 0.86, 2.15), col=col, mats=mats)
        # Curved aerodynamic outer prow spines framing the outer skyscraper edges!
        _add_macro(root, objs, macro_cache, mk_cache, "mac_curved_prow_spine_32m", loc=(sx + (-6.8 if sx < 0 else 6.8), 0.0, 4.0), rot_deg=(0.0, 0.0, -90.0 if sx < 0 else 90.0), scale=(0.95, 0.90, 2.85), col=col, mats=mats)

    # Massive Sculptural 4-Storey Twin-Shaft Collar Belt uniting both towers at Z = 40..58m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_twin_shaft_collar_16m", loc=(0.0, 0.0, 40.0), scale=(1.42, 1.15, 1.15), col=col, mats=mats)

    # Breathtaking High-Altitude Double-Deck Arched Skyvault Bridge spanning the chasm at Z = 86..99m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_double_deck_skyvault_24m", loc=(0.0, 0.0, 86.0), scale=(1.08, 1.08, 1.12), col=col, mats=mats)

    # Dynamic Asymmetric Crowns: Swept Sail on West Tower (~152m) + Terraced Observatory & Spire on East (~146m)!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_swept_sail_28m", loc=(-15.5, 0.0, 121.0), scale=(0.86, 0.88, 1.10), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_terraced_observatory_20m", loc=(15.5, 0.0, 111.5), scale=(0.82, 0.82, 0.92), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_civic_spire_needle_36m", loc=(15.5, 0.0, 126.0), scale=(0.62, 0.62, 0.72), col=col, mats=mats)

    return root, objs, {"name": "04 TWIN-SHAFT SKYVAULT EXCHANGE", "height_m": 152, "theme": "skyvault_exchange"}


def build_hero_foundry_monolith(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """05 Brutalist Foundry Monolith (~120m tall) — stepped cantilever spines +
    battered basalt arcology walls + flared armor buttresses + glowing twin plasma-exhaust crown!
    """
    mats = build_macro_theme_materials("foundry_monolith")
    root = bpy.data.objects.new("Hero_05_Brutalist_Foundry_Monolith", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Heavy ziggurat brutalist basalt concrete fortress core (Z = 0..94m)
        _make_tapered_sculpted_shaft(b, 0.0, 94.0, 36.0, 30.0, 24.0, 20.0, n_decks_z=10, cut_frac=0.10)
        b.chamfer_box((0.0, 0.0, -3.0), (42.0, 36.0, 6.2), cut=2.0, mat="mk_concrete", bucket="macro_heavy")
        # Industrial orange warning chevrons & furnace vent slots along the sloped basalt flank
        for sz in (28.0, 56.0, 82.0):
            b.box((0.0, -14.0 + sz * 0.06, sz), (22.0, 0.35, 0.95), "mk_accent_paint", bucket="plate")
            b.box((0.0, -14.2 + sz * 0.06, sz), (16.0, 0.16, 0.22), "mk_emissive_amber", bucket="raw")

    objs.append(_place_core(_get_or_build_core("core_foundry_monolith", _core, mats), root, col, mats))

    # 4 Heavy Flared Armor Mega-Buttresses bracing the brutalist foundry corners!
    for sx, sy, yaw in ((-1, -1, -45), (1, -1, 45), (1, 1, 135), (-1, 1, -135)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_flared_mega_buttress_32m", loc=(sx * 16.5, sy * 13.8, 0.0), rot_deg=(0.0, 0.0, yaw), scale=(1.35, 1.35, 2.05), col=col, mats=mats)

    # Aggressive Stepped 6-Storey Cantilever Overhang Wings thrusting out on BOTH flanks!
    for sx, yaw in ((-13.8, -90.0), (13.8, 90.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_stepped_cantilever_spine_24m", loc=(sx, 0.0, 30.0), rot_deg=(0.0, 0.0, yaw), scale=(1.25, 1.15, 2.15), col=col, mats=mats)

    # Sloped Battered Arcology Walls armoring front & rear faces + mid-tower freight hangar mouth!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(0.0, -11.5, 42.0), scale=(1.45, 1.15, 1.85), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(0.0, +11.5, 18.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.55, 1.15, 2.55), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_recessed_hangar_canyon_20m", loc=(0.0, -14.5, 2.0), scale=(1.18, 1.05, 1.15), col=col, mats=mats)

    # Iconic Sculptural Foundry Crown w/ Angled Twin Plasma-Exhaust Cowls & Crane Gantry (~121m)!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_foundry_stacks_24m", loc=(0.0, 0.0, 93.0), scale=(1.18, 1.15, 1.16), col=col, mats=mats)

    return root, objs, {"name": "05 BRUTALIST FOUNDRY MONOLITH", "height_m": 121, "theme": "foundry_monolith"}


def build_hero_frontier_keep(
    macro_cache: dict[str, dict[str, Any]],
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
) -> tuple[bpy.types.Object, list[bpy.types.Object], dict[str, Any]]:
    """06 Frontier Guild Terraced Keep (~75m tall) — cascading terrace podium (-6m skirt) +
    monumental arch portal + battered walls + carved sky-atrium + split monolith radar crown!
    """
    mats = build_macro_theme_materials("frontier_guild")
    root = bpy.data.objects.new("Hero_06_Frontier_Guild_Terraced_Keep", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)
    objs: list[bpy.types.Object] = []

    def _core(b: MacroBuilder):
        # Broad terraced sandstone-concrete civic citadel keep (Z = 14..52m)
        _make_tapered_sculpted_shaft(b, 14.0, 52.0, 28.0, 24.0, 23.0, 20.0, n_decks_z=7, cut_frac=0.14)

    objs.append(_place_core(_get_or_build_core("core_frontier_keep", _core, mats), root, col, mats))

    # Sweeping 4-Storey Cascading Terrace Podium (-6m burial skirt) + Monumental Civic Guild Arch!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_cascading_terrace_podium_16m", loc=(0.0, 0.0, 0.0), scale=(1.12, 1.12, 1.0), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_monumental_arch_portal_20m", loc=(0.0, -12.5, 0.0), scale=(0.98, 0.92, 1.05), col=col, mats=mats)

    # Battered Arcology Walls anchoring left & right flanks + Carved Open Sky-Atrium Terrace at Z = 32..52m!
    for sx, yaw in ((-13.0, -90.0), (13.0, 90.0)):
        _add_macro(root, objs, macro_cache, mk_cache, "mac_battered_arcology_wall_28m", loc=(sx, 0.0, 14.0), rot_deg=(0.0, 0.0, yaw), scale=(1.18, 1.0, 1.32), col=col, mats=mats)
    _add_macro(root, objs, macro_cache, mk_cache, "mac_carved_sky_atrium_20m", loc=(0.0, 0.0, 32.0), scale=(1.08, 1.05, 1.0), col=col, mats=mats)

    # Extra `micro_kit` civic balconies & pipe viaducts dressing the guild terraces!
    for sx in (-10.2, 10.2):
        for z_b in (22.0, 34.0):
            o_bal = mk.stamp(mk_cache, "mk_maint_balcony_4m", loc=(sx, -11.4, z_b), scale=1.15, collection=col, mat_overrides=mats)
            o_bal.parent = root
            objs.append(o_bal)

    # Crowned by Cleft Brutalist Split Monolith Radar Keep reaching ~76m!
    _add_macro(root, objs, macro_cache, mk_cache, "mac_crown_split_monolith_24m", loc=(0.0, 0.0, 51.5), scale=(1.02, 1.02, 1.02), col=col, mats=mats)

    return root, objs, {"name": "06 FRONTIER GUILD TERRACED KEEP", "height_m": 76, "theme": "frontier_guild"}


HERO_BUILDINGS: list[dict[str, Any]] = [
    {"id": "01_sovereign_spire",    "title": "01 SOVEREIGN FLARED ARCOLOGY SPIRE (182M)",   "builder": build_hero_sovereign_spire},
    {"id": "02_corporate_skyprow",  "title": "02 CANTILEVERED CORPORATE SKYPROW HQ (140M)", "builder": build_hero_corporate_skyprow},
    {"id": "03_starport_citadel",   "title": "03 MONUMENTAL STARPORT ARCH CITADEL (111M)",  "builder": build_hero_starport_citadel},
    {"id": "04_skyvault_exchange",  "title": "04 TWIN-SHAFT SKYVAULT EXCHANGE (152M)",      "builder": build_hero_skyvault_exchange},
    {"id": "05_foundry_monolith",   "title": "05 BRUTALIST FOUNDRY MONOLITH (121M)",        "builder": build_hero_foundry_monolith},
    {"id": "06_frontier_keep",      "title": "06 FRONTIER GUILD TERRACED KEEP (76M)",       "builder": build_hero_frontier_keep},
]
