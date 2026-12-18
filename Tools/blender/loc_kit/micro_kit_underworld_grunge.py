"""SpaceGame Shared Tier-1 Underworld Grunge & Subterranean Micro-Detail Kit
(`micro_kit_underworld_grunge.py`).

Expands SpaceGame's shared Tier-1 hyper-detailed Nanite micro-subcomponent library
with 24 bespoke grungy back-alley, subterranean utility, cyber-neon signage, and
black-market/cantina street-life parts (~6,000 - 22,000 tris/part, 2m snap grid):
  - Group 1 — Alley & Utility Grime (8 parts)
  - Group 2 — Neon Signage & Street Clutter (8 parts)
  - Group 3 — Underworld Market & Cantina Props (8 parts)

Fully compatible with `loc_kit.micro_kit`'s `MicroAssembler`, `stamp()`,
`stamp_line()`, `stamp_grid()`, 2K UV-mapped `ui_screens_atlas.png` /
`scifi_signage_atlas.png` decals (always backed by solid metal plates), and
dual-scale CC0 scanned PBR materials (`loc_kit.pbr_materials`).

ZERO `dark_metal` (diamond-plate) anywhere; `rusty_grate` strictly reserved for
`mk_grate` open-bar drains, catwalks, and fire-escape treads.

Compatible with Blender 4.2+ and Blender 5.2+ (Cycles OptiX + OIDN / GLB export).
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
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# Kit-native underworld opaque Nanite Tier-3 semantic material palette (ZERO translucent glass!)
_MKU_T3_PALETTE: dict[str, str] = {
    "hull": "mku_scrap_metal",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mku_aged_brass",
    "copper": "mku_oxidized_copper",
    "rubber": "mku_rubber_hose",
    "fabric": "mku_tarp_canvas",
    "wood": "mku_reclaimed_wood",
    "concrete": "mku_grimy_concrete",
    "grate": "mk_grate",
    "ceramic": "mk_ceramic_tile",
    "accent": "mku_aged_brass",
    "accent_red": "mk_accent_red",
    "accent_blue": "mku_crate_plastic_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mku_neon_cyan",
    "emi_amber": "mku_neon_amber",
    "emi_warm": "mku_neon_amber",
    "emi_red": "mku_neon_magenta_red",
    "emi_green": "mku_neon_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

UNDERWORLD_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_underworld_grunge"
)

# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & 38 Canonical Material Slots (21 base + 17 new)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg)
UNDERWORLD_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.018,  2, 26.0),
    "plate":  (0.010,  2, 25.0),
    "mech":   (0.0050, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 56.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_UNDERWORLD_SLOTS: list[str] = [
    "mku_corrugated_rust",
    "mku_scrap_metal",
    "mku_grimy_concrete",
    "mku_oxidized_copper",
    "mku_aged_brass",
    "mku_asphalt_oil_slick",
    "mku_tarp_canvas",
    "mku_tarp_teal",
    "mku_reclaimed_wood",
    "mku_rubber_hose",
    "mku_dirty_glass",
    "mku_crate_plastic_blue",
    "mku_crate_plastic_orange",
    "mku_neon_magenta_red",
    "mku_neon_cyan",
    "mku_neon_amber",
    "mku_neon_green",
]

UNDERWORLD_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_UNDERWORLD_SLOTS
UNDERWORLD_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(UNDERWORLD_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder (38 Distinct Datablocks)
# ---------------------------------------------------------------------------
UNDERWORLD_THEMES: dict[str, dict[str, Any]] = {
    "underworld_alley": {
        "base_theme": "refinery_industrial",
        "climate": "temperate", "climate_amount": 0.34, "wealth": 0.34, "wear": 0.72,
        "corrugated_rust":      (0.62, 0.34, 0.22),
        "scrap_metal":          (0.28, 0.31, 0.30),
        "grimy_concrete":       (0.36, 0.37, 0.35),
        "oxidized_copper":      (0.40, 0.56, 0.48),
        "aged_brass":           (0.68, 0.48, 0.22),
        "oil_slick":            (0.035, 0.042, 0.052),
        "tarp_canvas":          (0.56, 0.28, 0.16),
        "tarp_teal":            (0.14, 0.38, 0.42),
        "reclaimed_wood":       (0.36, 0.24, 0.14),
        "rubber_hose":          (0.06, 0.065, 0.072),
        "dirty_glass":          (0.54, 0.68, 0.66),
        "crate_blue":           (0.14, 0.38, 0.66),
        "crate_orange":         (0.86, 0.34, 0.08),
        "neon_magenta":         (1.00, 0.10, 0.54),
        "neon_cyan":            (0.08, 0.94, 1.00),
        "neon_amber":           (1.00, 0.44, 0.06),
        "neon_green":           (0.16, 0.98, 0.44),
    },
    "studio": {
        "base_theme": "studio",
        "climate": "temperate", "climate_amount": 0.22, "wealth": 0.44, "wear": 0.62,
        "corrugated_rust":      (0.64, 0.36, 0.23),
        "scrap_metal":          (0.30, 0.33, 0.33),
        "grimy_concrete":       (0.40, 0.41, 0.39),
        "oxidized_copper":      (0.44, 0.58, 0.50),
        "aged_brass":           (0.72, 0.52, 0.24),
        "oil_slick":            (0.04, 0.048, 0.058),
        "tarp_canvas":          (0.58, 0.30, 0.17),
        "tarp_teal":            (0.16, 0.42, 0.46),
        "reclaimed_wood":       (0.40, 0.27, 0.16),
        "rubber_hose":          (0.07, 0.075, 0.082),
        "dirty_glass":          (0.58, 0.72, 0.70),
        "crate_blue":           (0.16, 0.42, 0.70),
        "crate_orange":         (0.88, 0.36, 0.09),
        "neon_magenta":         (1.00, 0.12, 0.56),
        "neon_cyan":            (0.10, 0.96, 1.00),
        "neon_amber":           (1.00, 0.48, 0.08),
        "neon_green":           (0.18, 1.00, 0.46),
    },
}


def build_theme_materials(
    theme: str = "studio",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 38 unified Tier-1 Underworld Grunge PBR materials.

    Strictly distinct datablock per slot; zero `dark_metal` bleed anywhere.
    """
    cfg = dict(UNDERWORLD_THEMES.get(theme, UNDERWORLD_THEMES["studio"]))
    clim = cfg["climate"] if climate is None else climate
    camt = cfg["climate_amount"] if climate_amount is None else float(climate_amount)
    wlth = cfg["wealth"] if wealth is None else float(wealth)
    wr = cfg["wear"] if wear is None else float(wear)

    mats = mk.build_theme_materials(
        cfg["base_theme"],
        climate=clim,
        climate_amount=camt,
        wealth=wlth,
        wear=wr,
    )
    pfx = f"MKU_{theme}_{clim}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mku_corrugated_rust": pbr.get_layered_material(
            f"{pfx}_corrugated_rust", "corrugated_rust",
            tint=cfg["corrugated_rust"], climate=clim, climate_amount=camt * 0.65,
            wealth=wlth * 0.75, wear=min(0.95, wr * 1.15), uv_scale=0.85, triplanar=True,
            rough_bias=0.06, metallic_override=0.52, bump_strength=1.10,
        ),
        "mku_scrap_metal": pbr.get_layered_material(
            f"{pfx}_scrap_metal", "painted_steel",
            tint=cfg["scrap_metal"], climate=clim, climate_amount=camt * 0.55,
            wealth=wlth * 0.80, wear=min(0.95, wr * 1.15), uv_scale=0.72, triplanar=True,
            rough_bias=0.08, metallic_override=0.58, bump_strength=0.72,
        ),
        "mku_grimy_concrete": pbr.get_layered_material(
            f"{pfx}_grimy_concrete", "concrete_brutalist",
            tint=cfg["grimy_concrete"], climate=clim, climate_amount=camt * 0.85,
            wealth=wlth * 0.70, wear=min(0.95, wr * 1.20), uv_scale=0.45, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=1.08,
        ),
        "mku_oxidized_copper": pbr.get_layered_material(
            f"{pfx}_oxidized_copper", "brushed_titanium",
            tint=cfg["oxidized_copper"], climate=clim, climate_amount=camt * 0.40,
            wealth=wlth * 0.85, wear=wr, uv_scale=0.95, triplanar=True,
            rough_bias=0.04, metallic_override=0.74, bump_strength=0.52,
        ),
        "mku_aged_brass": pbr.get_layered_material(
            f"{pfx}_aged_brass", "brushed_titanium",
            tint=cfg["aged_brass"], climate=clim, climate_amount=camt * 0.25,
            wealth=max(0.55, wlth), wear=wr * 0.85, uv_scale=1.05, triplanar=True,
            rough_bias=-0.10, metallic_override=0.88, bump_strength=0.36,
        ),
        "mku_asphalt_oil_slick": pbr.get_layered_material(
            f"{pfx}_asphalt_oil_slick", "asphalt_pad",
            tint=cfg["oil_slick"], climate="none", climate_amount=0.0,
            wealth=0.85, wear=0.35, uv_scale=1.10, triplanar=True,
            rough_bias=-0.56, metallic_override=0.22, bump_strength=0.24,
        ),
        "mku_tarp_canvas": pbr.get_layered_material(
            f"{pfx}_tarp_canvas", "canvas_tarp",
            tint=cfg["tarp_canvas"], climate=clim, climate_amount=camt * 0.40,
            wealth=wlth * 0.78, wear=wr, uv_scale=1.35, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.72,
        ),
        "mku_tarp_teal": pbr.get_layered_material(
            f"{pfx}_tarp_teal", "canvas_tarp",
            tint=cfg["tarp_teal"], climate=clim, climate_amount=camt * 0.35,
            wealth=wlth * 0.80, wear=wr * 0.90, uv_scale=1.40, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.65,
        ),
        "mku_reclaimed_wood": pbr.get_layered_material(
            f"{pfx}_reclaimed_wood", "weathered_wood",
            tint=cfg["reclaimed_wood"], climate=clim, climate_amount=camt * 0.45,
            wealth=wlth * 0.75, wear=wr * 1.05, uv_scale=1.05, triplanar=True,
            rough_bias=0.08, metallic_override=0.0, bump_strength=0.92,
        ),
        "mku_rubber_hose": pbr.get_layered_material(
            f"{pfx}_rubber_hose", "canvas_tarp",
            tint=cfg["rubber_hose"], climate=clim, climate_amount=camt * 0.20,
            wealth=0.62, wear=wr * 0.75, uv_scale=2.20, triplanar=True,
            rough_bias=0.24, metallic_override=0.0, bump_strength=0.48,
        ),
        "mku_dirty_glass": pbr.get_glass_material(
            f"{pfx}_dirty_glass", tint=cfg["dirty_glass"], roughness=0.14, ior=1.48,
        ),
        "mku_crate_plastic_blue": pbr.get_layered_material(
            f"{pfx}_crate_blue", "interior_plaster",
            tint=cfg["crate_blue"], climate=clim, climate_amount=camt * 0.25,
            wealth=0.65, wear=wr * 0.80, uv_scale=1.20, triplanar=True,
            rough_bias=-0.12, metallic_override=0.04, bump_strength=0.35,
        ),
        "mku_crate_plastic_orange": pbr.get_layered_material(
            f"{pfx}_crate_orange", "interior_plaster",
            tint=cfg["crate_orange"], climate=clim, climate_amount=camt * 0.25,
            wealth=0.65, wear=wr * 0.80, uv_scale=1.20, triplanar=True,
            rough_bias=-0.12, metallic_override=0.04, bump_strength=0.35,
        ),
        "mku_neon_magenta_red": pbr.get_emissive_material(
            f"{pfx}_neon_magenta", cfg["neon_magenta"], strength=12.5,
        ),
        "mku_neon_cyan": pbr.get_emissive_material(
            f"{pfx}_neon_cyan", cfg["neon_cyan"], strength=11.5,
        ),
        "mku_neon_amber": pbr.get_emissive_material(
            f"{pfx}_neon_amber", cfg["neon_amber"], strength=12.0,
        ),
        "mku_neon_green": pbr.get_emissive_material(
            f"{pfx}_neon_green", cfg["neon_green"], strength=10.8,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# Underworld Hard-Surface Grunge CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class UnderworldMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 38 underworld PBR slots + chains,
    corrugated sheets, wire cages, milk crates, oil drums, and bent neon tubes.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = UNDERWORLD_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 16,
        ring_segs: int = 8,
        mat: str = "mku_rubber_hose",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        total_steps = max(8, int(round(turns * steps_per_turn)))
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        pts = []
        for i in range(total_steps + 1):
            t = i / total_steps
            a = t * turns * 2.0 * math.pi
            z = (t - 0.5) * height
            pts.append(Vector((math.cos(a) * coil_r, math.sin(a) * coil_r, z)))
        self.sweep_polyline(pts, radius=tube_r, ring_segs=ring_segs, mat=mat, bucket="smooth")
        self.pop_xform()

    def corrugated_sheet(
        self,
        center: tuple[float, float, float],
        width: float,
        length: float,
        n_waves: int = 12,
        amp: float = 0.022,
        thick: float = 0.008,
        mat: str = "mku_corrugated_rust",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """True 3D sinusoidal corrugated sheet metal (waves along local X, extruded along local Y)."""
        n_pts = max(8, n_waves * 4)
        top_pts: list[tuple[float, float]] = []
        bot_pts: list[tuple[float, float]] = []
        for i in range(n_pts + 1):
            t = i / n_pts
            x = (t - 0.5) * width
            z = math.sin(t * n_waves * 2.0 * math.pi) * amp
            top_pts.append((x, z + thick * 0.5))
            bot_pts.append((x, z - thick * 0.5))
        poly = top_pts + list(reversed(bot_pts))
        self.extrude_poly(poly, length, axis="Y", center=center, mat=mat, bucket="raw", rot=rot)

    def chain_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.24,
        n_links: int = 14,
        link_r: float = 0.024,
        wire_r: float = 0.0065,
        mat: str = "mk_gunmetal",
    ) -> None:
        """Catenary hanging heavy steel link chain (alternating orthogonal oval links!)."""
        v0, v1 = Vector(p0), Vector(p1)
        for i in range(n_links):
            t = (i + 0.5) / n_links
            t0 = max(0.0, t - 0.04)
            t1 = min(1.0, t + 0.04)
            pos = v0.lerp(v1, t) - Vector((0.0, 0.0, 4.0 * sag * t * (1.0 - t)))
            pa = v0.lerp(v1, t0) - Vector((0.0, 0.0, 4.0 * sag * t0 * (1.0 - t0)))
            pb = v0.lerp(v1, t1) - Vector((0.0, 0.0, 4.0 * sag * t1 * (1.0 - t1)))
            tang = (pb - pa).normalized()
            q = tang.to_track_quat("Z", "Y")
            roll = (math.pi * 0.5) if (i % 2 == 1) else 0.0
            self.push_xform(Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z"))
            # Oval chain link swept around 10 points
            lpts = []
            for k in range(11):
                a = 2.0 * math.pi * k / 10
                lpts.append(Vector((math.cos(a) * link_r * 0.68, 0.0, math.sin(a) * link_r * 1.15)))
            self.sweep_polyline(lpts, radius=wire_r, ring_segs=6, mat=mat, bucket="smooth", cap_ends=False)
            self.pop_xform()

    def oil_drum(
        self,
        center: tuple[float, float, float],
        radius: float = 0.29,
        height: float = 0.88,
        mat: str = "mku_corrugated_rust",
        band_mat: str = "mk_hazard_yellow",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Detailed 55-gallon ribbed steel oil drum with rolled chime rims, rolling hoops & bung caps."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        hz = height * 0.5
        self.cylinder((0.0, 0.0, 0.0), radius, height, mat, segs=22, bucket="smooth")
        # Raised rolling chime hoops + painted central stripe band
        for rz in (-hz + 0.025, -hz * 0.34, hz * 0.34, hz - 0.025):
            self.ring((0.0, 0.0, rz), radius + 0.014, radius - 0.008, 0.028, mat, segs=22, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), radius + 0.004, height * 0.24, band_mat, segs=22, bucket="smooth")
        # Recessed top head + large & small threaded bung plugs
        self.ring((0.0, 0.0, hz + 0.012), radius + 0.008, radius - 0.024, 0.028, "mk_gunmetal", segs=22, bucket="mech")
        self.cylinder((radius * 0.42, 0.08, hz + 0.015), 0.036, 0.024, "mk_chrome", segs=8, bucket="fine")
        self.cylinder((-radius * 0.38, -0.10, hz + 0.012), 0.020, 0.020, "mku_aged_brass", segs=8, bucket="fine")
        self.pop_xform()

    def milk_crate(
        self,
        center: tuple[float, float, float],
        sx: float = 0.44,
        sy: float = 0.36,
        sz: float = 0.32,
        mat: str = "mku_crate_plastic_blue",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Authentic ventilated open-lattice utility crate with corner ribs, handles & base slats."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        t = 0.018
        # Solid ribbed floor deck
        self.box((0.0, 0.0, -hz + t * 0.5), (sx - 0.01, sy - 0.01, t), mat, bucket="fine")
        # Corner posts + top & bottom reinforced collar rims
        for px in (-hx + t, hx - t):
            for py in (-hy + t, hy - t):
                self.box((px, py, 0.0), (0.036, 0.036, sz), mat, bucket="fine")
        for rz in (-hz + 0.024, hz - 0.022):
            for s_y in (-1.0, 1.0):
                self.box((0.0, s_y * (hy - t * 0.5), rz), (sx, t * 1.15, 0.042), mat, bucket="fine")
            for s_x in (-1.0, 1.0):
                self.box((s_x * (hx - t * 0.5), 0.0, rz), (t * 1.15, sy - 0.02, 0.042), mat, bucket="fine")
        # Vertical & horizontal lattice bars along all 4 walls
        for s_y in (-1.0, 1.0):
            self.box((0.0, s_y * (hy - t * 0.5), 0.0), (sx - 0.04, t * 0.72, 0.022), mat, bucket="fine")
            for i in range(4):
                lx = -hx + 0.08 + i * ((sx - 0.16) / 3.0)
                self.box((lx, s_y * (hy - t * 0.5), 0.0), (0.016, t * 0.72, sz - 0.06), mat, bucket="fine")
        for s_x in (-1.0, 1.0):
            self.box((s_x * (hx - t * 0.5), 0.0, -0.02), (t * 0.72, sy - 0.04, 0.022), mat, bucket="fine")
            for i in range(3):
                ly = -hy + 0.08 + i * ((sy - 0.16) / 2.0)
                self.box((s_x * (hx - t * 0.5), ly, -0.02), (t * 0.72, 0.016, sz - 0.10), mat, bucket="fine")
        self.pop_xform()

    def industrial_fan_shroud(
        self,
        center: tuple[float, float, float],
        radius: float = 0.36,
        depth: float = 0.14,
        n_blades: int = 6,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        cage_mat: str = "mk_gunmetal",
        blade_mat: str = "mku_scrap_metal",
    ) -> None:
        """Circular fan shroud + angled rotor blades + concentric radial wire finger-guard cage."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        self.ring((0.0, 0.0, 0.0), radius + 0.028, radius - 0.008, depth, cage_mat, segs=24, bucket="mech")
        # Central motor hub + angled fan blades
        self.cylinder((0.0, 0.0, -depth * 0.08), radius * 0.22, depth * 0.65, "mk_steel_dark", segs=14, bucket="mech")
        for bi in range(n_blades):
            a = 2.0 * math.pi * bi / n_blades
            self.push_xform(Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(Vector((radius * 0.52, 0.0, 0.0))) @ Matrix.Rotation(math.radians(32.0), 4, "X"))
            self.box((0.0, 0.0, 0.0), (radius * 0.72, radius * 0.24, 0.012), blade_mat, bucket="fine")
            self.pop_xform()
        # Protective concentric wire guard rings + 4 radial ribs at front (+Z)
        gz = depth * 0.52
        for frac in (0.34, 0.62, 0.88):
            self.ring((0.0, 0.0, gz), radius * frac + 0.006, radius * frac - 0.006, 0.010, "mk_chrome", segs=22, bucket="fine")
        for ri in range(4):
            a = math.pi * 0.25 + ri * math.pi * 0.5
            self.tube(
                (math.cos(a) * (-radius), math.sin(a) * (-radius), gz),
                (math.cos(a) * radius, math.sin(a) * radius, gz),
                0.006, "mk_chrome", segs=6, bucket="smooth",
            )
        self.pop_xform()

    def bottle(
        self,
        base_pos: tuple[float, float, float],
        height: float = 0.22,
        radius: float = 0.032,
        body_mat: str = "mku_oxidized_copper",
        cap_mat: str = "mk_accent_red",
    ) -> None:
        # Enforce ZERO translucent glass shaders on Nanite underworld props.
        safe_body = "mku_oxidized_copper" if "glass" in body_mat.lower() else body_mat
        bx, by, bz = base_pos
        prof = [
            (radius * 0.85, 0.0),
            (radius, height * 0.08),
            (radius, height * 0.58),
            (radius * 0.76, height * 0.72),
            (radius * 0.36, height * 0.84),
            (radius * 0.36, height * 0.98),
        ]
        self.lathe(prof, center=(bx, by, bz), segs=10, mat=safe_body, bucket="smooth", closed=False)
        self.cylinder((bx, by, bz + height * 1.01), radius * 0.42, height * 0.08, cap_mat, segs=8, bucket="fine")

    # -- Finalization Supporting 38 Slots + Weighted Normals --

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

        for slot_name in UNDERWORLD_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = UNDERWORLD_BUCKETS[bucket]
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
                    lp[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                else:
                    lp[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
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

    def _build_atlas_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = UNDERWORLD_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in UNDERWORLD_SLOTS:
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

        atlas_obj = self._build_atlas_obj(theme_mats)
        if atlas_obj is not None:
            bucket_objs.append(atlas_obj)

        if not bucket_objs:
            raise RuntimeError(f"UnderworldMicroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [UNDERWORLD_SLOTS[i] for i in used_indices]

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


# ===========================================================================
# GROUP 1 — ALLEY & UTILITY GRIME (Parts 1 - 8)
# ===========================================================================

def build_mku_steam_vent_grate_2m(b: UnderworldMicroBuilder) -> None:
    """1. Subterranean 2m steam exhaust grate vault w/ recessed fan plenum, glowing coils & relief valve."""
    # Beveled grimy concrete perimeter curb & dark recessed steam shaft plenum
    b.chamfer_box((0.0, 0.0, 0.09), (2.00, 1.38, 0.18), cut=0.05, mat="mku_grimy_concrete", bucket="heavy")
    b.box((0.0, 0.0, 0.11), (1.68, 1.06, 0.16), "mk_steel_dark", bucket="mech")
    # Sloped upper cast-iron vent hood frame rising toward back (+Y)
    prof = [(-0.62, 0.16), (0.62, 0.16), (0.62, 0.56), (-0.62, 0.30)]
    for sx in (-0.86, 0.86):
        b.extrude_poly(prof, 0.16, axis="X", center=(sx, 0.0, 0.0), mat="mku_scrap_metal", bucket="plate")
    b.chamfer_box((0.0, 0.58, 0.37), (1.88, 0.16, 0.42), cut=0.025, mat="mku_scrap_metal", bucket="plate")
    b.chamfer_box((0.0, -0.58, 0.24), (1.88, 0.14, 0.18), cut=0.02, mat="mk_gunmetal", bucket="plate")

    # Twin internal glowing amber heating elements + recessed industrial exhaust turbine visible through grate
    for sx in (-0.42, 0.42):
        b.industrial_fan_shroud((sx, 0.0, 0.23), radius=0.32, depth=0.10, n_blades=6, rot=(0.0, 0.0, 0.0))
        b.ring((sx, 0.0, 0.17), 0.24, 0.19, 0.022, "mku_neon_amber", segs=18, bucket="raw")
    # Angled open-bar 3D rusty cast-iron exhaust grate spanning the sloped mouth!
    tilt = math.atan2(0.26, 1.24)
    b.perforated_grate(
        (0.0, 0.0, 0.43), 1.66, 1.18, thick=0.042, cell_x=0.13, cell_y=0.085,
        bar_t=0.017, mat="mk_grate", frame_mat="mk_gunmetal", rot=(tilt, 0.0, 0.0),
    )
    # Bolted perimeter curb armor flanges & corner anchor bolts + Tier-3 recessed hex bolt inspection plates!
    for sx in (-0.86, 0.86):
        b.bolt_row((sx, -0.52, 0.21), (sx, 0.52, 0.21), 5, radius=0.016, mat="mk_chrome")
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + (0.082 if sx > 0 else -0.082), 0.0, 0.28),
            width=0.58, height=0.14, thick=0.012, cols=3, rows=2, bolt_r=0.006,
            rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
    # Recessed grated sump scupper at front lip + bolted anchor flange & elbow relief valve!
    t3.add_grated_trench_frame(
        b, center=(-0.48, -0.56, 0.165), length=0.46, width=0.16, depth=0.042, bar_pitch=0.046,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_machined_anchor_flange(
        b, center=(0.92, 0.24, 0.22), outer_r=0.105, inner_r=0.068, height=0.042,
        bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    # Side high-pressure steam relief pipe, flanged elbow manifold, red handwheel valve & pressure gauge!
    b.tube((0.92, 0.24, 0.22), (0.92, 0.24, 0.86), 0.068, "mku_oxidized_copper", segs=16)
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(0.92, 0.24, 0.86), pipe_r=0.064, bend_r=0.11, angle_deg=90.0, bolt_count=6,
        rot=(0.0, math.pi, 0.0), pipe_mat="copper", flange_mat="gunmetal",
        gasket_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    b.tube((0.82, 0.24, 0.92), (0.64, 0.24, 0.92), 0.064, "mku_oxidized_copper", segs=16)
    b.tube((0.64, 0.24, 0.92), (0.64, 0.24, 0.54), 0.060, "mku_corrugated_rust", segs=16)
    b.flange_joint((0.92, 0.24, 0.58), (0.0, 0.0, 0.0), 0.068, mat="mk_gunmetal", bolt_count=6)
    t3.add_rotary_handwheel_valve(
        b, center=(0.99, 0.24, 0.74), radius=0.11, spokes=5, stem_h=0.085,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
    )
    b.pressure_gauge((0.92, 0.14, 0.44), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, glow_mat="mk_emissive_amber")
    # Weatherproof steam-sensor NEMA junction box on left rear cheek
    t3.add_cable_gland_junction_box(
        b, center=(-0.95, 0.32, 0.36), width=0.20, height=0.22, depth=0.072,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    # Front solid-backed hazard caution stencil plate
    b.chamfer_box((0.0, -0.66, 0.23), (0.82, 0.036, 0.16), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, -0.684, 0.23), 0.74, 0.12, atlas="signage", region="hazard_trim", facing="-Y")


def build_mku_tangled_pipe_manifold_4m(b: UnderworldMicroBuilder) -> None:
    """2. Dense 4m multi-tier alley utility pipe manifold rack w/ flanges, valves, gauges & braided hoses."""
    # Back structural steel C-channel stanchion frame (Z=0..2.75) w/ bolted floor shoes, anchor flanges & gussets
    for sx in (-1.75, -0.58, 0.58, 1.75):
        b.chamfer_box((sx, 0.16, 0.04), (0.34, 0.48, 0.08), cut=0.03, mat="mk_gunmetal", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.24, 0.08), outer_r=0.125, inner_r=0.068, height=0.052,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.bolt_row((sx - 0.11, -0.02, 0.084), (sx + 0.11, -0.02, 0.084), 2, radius=0.015, mat="mk_chrome")
        b.c_channel((sx, 0.24, 0.08), (sx, 0.24, 2.72), depth=0.14, flange_w=0.10, thick=0.022, mat="mk_steel_frame")
        for rz in (0.58, 1.24, 1.92, 2.48):
            b.box((sx, 0.02, rz), (0.09, 0.50, 0.06), "mk_gunmetal", bucket="mech")
            b.beam((sx, 0.20, rz - 0.18), (sx, -0.18, rz - 0.02), 0.036, 0.036, "mk_steel_frame", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.17, 1.88), length=0.22, height=0.20, thick=0.018, flange_w=0.052,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )

    # 5 primary horizontal main pipes (varied diameters, materials & flange joints)
    pipe_specs = [
        (0.68, -0.06, 0.105, "mku_corrugated_rust"),
        (1.06,  0.04, 0.082, "mku_oxidized_copper"),
        (1.42, -0.10, 0.066, "mk_hazard_yellow"),
        (1.98,  0.02, 0.095, "mku_scrap_metal"),
        (2.44, -0.08, 0.056, "mku_aged_brass"),
    ]
    for pz, py, pr, pmat in pipe_specs:
        b.tube((-1.98, py, pz), (1.98, py, pz), pr, pmat, segs=18)
        for fx in (-1.18, 0.0, 1.18):
            b.flange_joint((fx, py, pz), (0.0, math.pi * 0.5, 0.0), pr, mat="mk_gunmetal", bolt_count=6)
        # U-bolt pipe cradle clamps at each stanchion
        for sx in (-1.75, -0.58, 0.58, 1.75):
            b.ring((sx, py, pz), pr + 0.022, pr - 0.004, 0.045, "mk_steel_dark", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Crisscrossing vertical riser bypass loops & distribution collector manifold drum
    b.cylinder((-1.26, -0.18, 1.38), 0.15, 0.92, "mku_corrugated_rust", segs=18, bucket="smooth")
    b.cylinder((-1.26, -0.18, 1.84), 0.15, 0.06, "mk_gunmetal", segs=18, bucket="mech")
    b.cylinder((-1.26, -0.18, 0.92), 0.15, 0.06, "mk_gunmetal", segs=18, bucket="mech")
    for vx, vy, z0, z1, r, m in (
        (-0.88, -0.14, 0.68, 2.44, 0.048, "mku_oxidized_copper"),
        (0.28, -0.16, 0.68, 1.98, 0.054, "mk_gunmetal"),
        (1.42, -0.12, 1.06, 2.66, 0.046, "mku_corrugated_rust"),
    ):
        b.tube((vx, vy, z0), (vx, vy, z1), r, m, segs=14)
        b.flange_joint((vx, vy, (z0 + z1) * 0.5), (0.0, 0.0, 0.0), r, mat="mk_gunmetal", bolt_count=6)

    # 4 Tier-3 spoked shutoff handwheels + flanged bypass elbow + 3 pressure gauges + braided bypass hose looms!
    for hx, hy, hz, hmat in (
        (-0.88, -0.22, 1.56, "accent_red"),
        (0.28, -0.24, 1.32, "accent_red"),
        (0.86, -0.18, 1.42, "hazard"),
        (1.42, -0.20, 1.72, "accent_red"),
    ):
        t3.add_rotary_handwheel_valve(
            b, center=(hx, hy, hz), radius=0.12, spokes=5, stem_h=0.09,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat=hmat, body_mat="gunmetal",
            stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(-1.26, -0.18, 1.90), pipe_r=0.056, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal",
        gasket_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    for gx, gy, gz, glow in (
        (-1.26, -0.34, 1.62, "mk_emissive_amber"),
        (-0.22, -0.18, 1.52, "mk_emissive_cyan"),
        (1.06, -0.16, 2.12, "mk_emissive_red"),
    ):
        b.pressure_gauge((gx, gy, gz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.058, glow_mat=glow)

    t3.add_braided_hose_loom(
        b, p0=(-1.22, -0.24, 0.96), p1=(-0.75, -0.44, 0.58), p2=(-0.25, -0.42, 0.62), p3=(0.28, -0.22, 0.92),
        radius=0.022, strands=2, segs=18, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.32, -0.20, 2.02), p1=(0.68, -0.38, 1.74), p2=(1.05, -0.36, 1.88), p3=(1.40, -0.18, 2.38),
        radius=0.018, strands=2, segs=18, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="brass", accent_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    # Grimy dripping condensation catch tray at floor w/ riveted front lip
    b.chamfer_box((0.0, -0.12, 0.055), (2.45, 0.42, 0.11), cut=0.016, mat="mku_corrugated_rust", bucket="mech")
    b.box((0.0, -0.12, 0.095), (2.30, 0.30, 0.022), "mku_asphalt_oil_slick", bucket="raw")
    t3.add_rivet_seam_strip(
        b, p0=(-1.16, -0.334, 0.06), p1=(1.16, -0.334, 0.06),
        width=0.044, thick=0.008, pitch=0.16, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_dripping_condenser_unit_2m(b: UnderworldMicroBuilder) -> None:
    """3. Heavy 2m industrial HVAC condenser unit w/ twin wire-caged fans, 22 cooling fins & oil/water drip tray."""
    # Raised welded angle-iron support skid w/ rubber vibration isolator pads & wet drip puddle underneath
    b.chamfer_box((0.0, 0.0, 0.025), (1.98, 1.08, 0.05), cut=0.04, mat="mku_grimy_concrete", bucket="heavy")
    b.cylinder((0.18, -0.24, 0.052), 0.46, 0.008, "mku_asphalt_oil_slick", segs=18, bucket="raw")
    for sx in (-0.82, 0.82):
        b.box((sx, 0.0, 0.14), (0.12, 0.88, 0.18), "mk_steel_frame", bucket="mech")
        for sy in (-0.34, 0.34):
            b.cylinder((sx, sy, 0.25), 0.055, 0.045, "mku_rubber_hose", segs=12, bucket="fine")
    # Main battered sheet-metal condenser cabinet (Z=0.27..1.68)
    b.chamfer_box((0.0, 0.02, 0.96), (1.84, 0.78, 1.38), cut=0.035, mat="mku_scrap_metal", bucket="plate")
    b.chamfer_box((0.0, 0.02, 1.68), (1.92, 0.86, 0.08), cut=0.025, mat="mku_corrugated_rust", bucket="plate")
    # Rust-streaked bottom galvanized condensation drip pan & protruding overflow drain elbow
    b.chamfer_box((0.0, -0.02, 0.25), (1.90, 0.88, 0.06), cut=0.015, mat="mku_corrugated_rust", bucket="mech")
    b.tube((0.24, -0.44, 0.24), (0.24, -0.52, 0.12), 0.022, "mku_oxidized_copper", segs=10)

    # Twin recessed circular front discharge fan shrouds w/ 6-blade rotors & chrome wire cages (-Y front!)
    for sx in (-0.44, 0.44):
        b.box((sx, -0.34, 0.98), (0.76, 0.12, 0.76), "mk_steel_dark", bucket="fine")
        b.industrial_fan_shroud((sx, -0.40, 0.98), radius=0.33, depth=0.12, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))

    # Rear stacked radiator cooling fin bank (Tier-3 finned heatsink blocks + copper U-bends!)
    for hx in (-0.42, 0.42):
        t3.add_cooling_fin_heatsink_block(
            b, center=(hx, 0.42, 0.98), width=0.78, depth=0.075, height=1.18,
            fin_count=16, rot=(0.0, 0.0, math.pi),
            fin_mat="hull", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    for ci in range(7):
        cz = 0.46 + ci * 0.17
        b.tube((0.92, 0.18, cz), (0.98, 0.18, cz), 0.024, "mku_oxidized_copper", segs=10)
        b.tube((0.98, 0.18, cz), (0.98, 0.18, cz + 0.09), 0.024, "mku_oxidized_copper", segs=10)
        b.tube((0.92, 0.18, cz + 0.09), (0.98, 0.18, cz + 0.09), 0.024, "mku_oxidized_copper", segs=10)
    # Side intake louver grille & bolted maintenance panel on right flank
    t3.add_angled_louver_vent_grille(
        b, center=(0.93, -0.12, 0.98), width=0.38, height=0.54, depth=0.036,
        blade_count=8, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )

    # Side high/low pressure refrigerant manifold box, NEMA junction box, gauges & braided suction hose loom!
    b.chamfer_box((-0.98, -0.06, 0.88), (0.18, 0.44, 0.54), cut=0.02, mat="mk_gunmetal", bucket="mech")
    t3.add_cable_gland_junction_box(
        b, center=(-0.98, 0.24, 1.32), width=0.20, height=0.22, depth=0.075,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_cyan", palette=_MKU_T3_PALETTE,
    )
    b.pressure_gauge((-1.08, -0.14, 1.02), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.048, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((-1.08, 0.04, 1.02), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.048, glow_mat="mk_emissive_amber")
    t3.add_braided_hose_loom(
        b, p0=(-0.98, -0.14, 0.62), p1=(-1.12, -0.26, 0.42), p2=(-1.02, -0.34, 0.18), p3=(-0.78, -0.32, 0.12),
        radius=0.022, strands=2, segs=16, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="brass", accent_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    # Front solid-backed warning plate, recessed hex bolt service hatch & caged Fresnel fault strobe beacon
    b.chamfer_box((0.0, -0.40, 1.50), (0.76, 0.032, 0.18), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, -0.420, 1.50), 0.68, 0.14, atlas="signage", region="danger_high_voltage", facing="-Y")
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.382, 0.44), width=0.52, height=0.20, thick=0.012,
        cols=4, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.76, -0.32, 1.72), radius=0.056, height=0.15, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_alley_dumpster_compactor_3m(b: UnderworldMicroBuilder) -> None:
    """4. Heavy 3m commercial alley hydraulic dumpster compactor w/ ajar lid, scrap overflow & forklift pockets."""
    # 4 heavy industrial swivel caster assemblies lifting base cleanly above Z=0
    for sx in (-1.18, 1.18):
        for sy in (-0.56, 0.56):
            b.cylinder((sx, sy, 0.095), 0.095, 0.075, "mku_rubber_hose", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((sx, sy, 0.095), 0.042, 0.088, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.box((sx, sy, 0.18), (0.16, 0.16, 0.08), "mk_gunmetal", bucket="mech")

    # Main sloped-front tapered steel waste hopper body (X=-1.45..+1.45, Y=-0.78..+0.78, Z=0.22..1.58)
    body_prof = [(-0.78, 0.22), (0.78, 0.22), (0.78, 1.56), (-0.58, 1.56), (-0.78, 1.18)]
    b.extrude_poly(body_prof, 2.86, axis="X", center=(0.0, 0.0, 0.0), mat="mku_scrap_metal", bucket="plate")
    # Recessed dark interior cavity at top + vertical exterior structural stiffener ribs!
    b.box((0.0, 0.08, 1.52), (2.68, 1.24, 0.12), "mk_steel_dark", bucket="fine")
    for rx in (-1.34, -0.82, -0.28, 0.28, 0.82, 1.34):
        b.box((rx, -0.79, 0.72), (0.075, 0.055, 0.94), "mku_corrugated_rust", bucket="mech")
        b.box((rx, 0.79, 0.90), (0.075, 0.055, 1.32), "mku_corrugated_rust", bucket="mech")
    # Heavy side forklift lifting pockets + corner bumper armor plates
    for sx in (-1.48, 1.48):
        for py in (-0.36, 0.36):
            b.box((sx, py, 0.54), (0.16, 0.28, 0.16), "mk_gunmetal", bucket="heavy")
            b.box((sx + (0.04 if sx > 0 else -0.04), py, 0.54), (0.10, 0.20, 0.10), "mk_steel_dark", bucket="fine")

    # Split dual hinged heavy ribbed polymer/steel lids: LEFT closed, RIGHT propped ajar revealing scrap inside!
    b.chamfer_box((-0.70, 0.06, 1.62), (1.36, 1.34, 0.075), cut=0.02, mat="mk_steel_dark", bucket="plate")
    for ri in range(5):
        b.box((-1.18 + ri * 0.24, 0.06, 1.67), (0.045, 1.22, 0.025), "mk_gunmetal", bucket="fine")
    # Right lid hinged open at 26 deg from back edge (+Y = 0.72)
    b.push_xform(Matrix.Translation(Vector((0.70, 0.72, 1.60))) @ Matrix.Rotation(math.radians(-26.0), 4, "X"))
    b.chamfer_box((0.0, -0.66, 0.04), (1.36, 1.34, 0.075), cut=0.02, mat="mk_steel_dark", bucket="plate")
    for ri in range(5):
        b.box((-0.48 + ri * 0.24, -0.66, 0.088), (0.045, 1.22, 0.025), "mk_gunmetal", bucket="fine")
    b.pop_xform()
    # Overflowing salvage cargo poking out under the propped right lid!
    b.milk_crate((0.58, -0.14, 1.56), sx=0.42, sy=0.34, sz=0.30, mat="mku_crate_plastic_orange", rot=(0.14, -0.18, 0.32))
    b.tube((0.92, 0.18, 1.44), (1.18, -0.44, 1.72), 0.042, "mku_corrugated_rust", segs=12)
    b.sphere((0.26, -0.06, 1.58), (0.24, 0.20, 0.16), "mku_tarp_canvas", u_segs=14, v_segs=10)

    # Side hydraulic compactor ram power-pack unit + telescoping actuator + braided hose loom + latches & hinges!
    b.chamfer_box((-1.54, 0.0, 1.06), (0.24, 0.56, 0.62), cut=0.025, mat="mk_hazard_yellow", bucket="mech")
    t3.add_telescoping_hydraulic_piston(
        b, p0=(-1.52, -0.14, 1.36), p1=(-1.52, -0.14, 1.62), barrel_r=0.044, extend_frac=0.45, stages=2,
        barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-1.54, 0.12, 1.32), p1=(-1.68, 0.32, 1.52), p2=(-1.42, 0.54, 1.56), p3=(-1.22, 0.56, 1.42),
        radius=0.017, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    # Rear heavy knuckle hinges along lid hinge line + front recessed compression latch & riveted wear strip!
    for hx in (-1.12, -0.28, 0.28, 1.12):
        t3.add_hinge_knuckle_pin(
            b, center=(hx, 0.77, 1.56), length=0.14, leaf_w=0.045, leaf_t=0.010,
            knuckle_r=0.014, knuckles=3, rot=(0.0, math.pi * 0.5, math.pi),
            mat="gunmetal", pin_mat="chrome", dark_mat="dark", palette=_MKU_T3_PALETTE,
        )
    t3.add_compression_latch_handle(
        b, center=(-0.70, -0.79, 1.18), width=0.11, height=0.14, depth=0.028,
        housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    t3.add_rivet_seam_strip(
        b, p0=(-1.34, -0.785, 0.34), p1=(1.34, -0.785, 0.34),
        width=0.052, thick=0.008, pitch=0.16, rivet_r=0.006,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    for tx in (-1.08, 1.08):
        t3.add_tie_down_d_ring_recess(
            b, center=(tx, -0.79, 0.56), size=0.18, depth=0.032, ring_r=0.048,
            rot=(math.pi * 0.5, 0.0, 0.0), pan_mat="dark", bezel_mat="gunmetal",
            ring_mat="chrome", hazard_mat="hazard", palette=_MKU_T3_PALETTE,
        )
    # Front solid-backed hazard trim band
    b.chamfer_box((0.0, -0.81, 0.96), (2.46, 0.032, 0.20), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, -0.830, 0.96), 2.34, 0.16, atlas="signage", region="hazard_trim", facing="-Y")


def build_mku_exposed_breaker_bank_2m(b: UnderworldMicroBuilder) -> None:
    """5. Subterranean 2m high-voltage breaker cabinet wall w/ open door, copper busbars, toggles & conduit bank."""
    # Wall-mount back steel unistrut frame & base cable plinth (Z=0..2.32)
    b.chamfer_box((0.0, 0.12, 0.08), (1.96, 0.54, 0.16), cut=0.03, mat="mku_grimy_concrete", bucket="heavy")
    b.box((0.0, 0.24, 1.20), (1.92, 0.08, 2.16), "mk_steel_frame", bucket="plate")

    # 3 weathered NEMA steel breaker enclosures across 2.0m (-0.62, 0.0, +0.62)
    for idx, cx in enumerate((-0.62, 0.0, 0.62)):
        b.chamfer_box((cx, 0.04, 1.24), (0.56, 0.36, 1.28), cut=0.022, mat="mku_scrap_metal", bucket="plate")
        if idx == 1:
            # CENTER CABINET OPEN! Recessed dark interior w/ Tier-3 toggle breaker bank, copper busbars & knuckle hinges!
            b.box((cx, -0.11, 1.24), (0.48, 0.06, 1.16), "mk_steel_dark", bucket="fine")
            for bx in (-0.12, 0.0, 0.12):
                b.box((cx + bx, -0.145, 1.28), (0.028, 0.018, 0.92), "mku_aged_brass", bucket="fine")
            t3.add_industrial_toggle_breaker_panel(
                b, center=(cx, -0.155, 1.24), width=0.42, height=0.72, depth=0.044,
                cols=4, rows=4, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
                guard_mat="accent_red", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
            )
            # Glowing fault LEDs + internal wiring harness
            for lx, glow in ((-0.16, "mku_neon_green"), (-0.08, "mku_neon_green"), (0.0, "mku_neon_amber"), (0.08, "mk_emissive_red")):
                b.cylinder((cx + lx, -0.16, 1.72), 0.016, 0.014, glow, segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
            b.bezier_hose((cx - 0.16, -0.14, 0.74), (cx - 0.10, -0.24, 0.66), (cx + 0.12, -0.22, 0.72), (cx + 0.18, -0.14, 0.84),
                          radius=0.012, segs=12, ring_segs=8, mat="mk_accent_red", clamp_mat="mk_gunmetal", n_clamps=1)
            # Swung-open cabinet door hinged on right edge (+0.26) w/ Tier-3 knuckle hinges
            for hz in (0.86, 1.62):
                t3.add_hinge_knuckle_pin(
                    b, center=(cx + 0.265, -0.145, hz), length=0.11, leaf_w=0.036, leaf_t=0.008,
                    knuckle_r=0.011, knuckles=3, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
                    palette=_MKU_T3_PALETTE,
                )
            b.push_xform(Matrix.Translation(Vector((cx + 0.26, -0.14, 1.24))) @ Matrix.Rotation(math.radians(105.0), 4, "Z"))
            b.chamfer_box((-0.26, -0.02, 0.0), (0.52, 0.036, 1.20), cut=0.010, mat="mku_corrugated_rust", bucket="mech")
            b.box((-0.44, -0.045, 0.0), (0.036, 0.032, 0.14), "mk_chrome", bucket="fine")
            b.pop_xform()
        else:
            # Closed weathered cabinet doors w/ Tier-3 louvers, recessed MFD bezel screen & rotary throw-switch lever!
            b.chamfer_box((cx, -0.155, 1.24), (0.50, 0.036, 1.18), cut=0.012, mat="mku_corrugated_rust" if idx == 0 else "mku_scrap_metal", bucket="mech")
            t3.add_angled_louver_vent_grille(
                b, center=(cx, -0.175, 0.88), width=0.36, height=0.24, depth=0.028,
                blade_count=6, angle_deg=24.0, frame_mat="gunmetal", blade_mat="frame",
                plenum_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
            )
            if idx == 0:
                # Left cabinet: solid-backed HIGH VOLTAGE sign + heavy rotary throw handle + NEMA splice box
                b.box((cx, -0.178, 1.48), (0.42, 0.018, 0.22), "mk_gunmetal", bucket="fine")
                b.atlas_quad((cx, -0.192, 1.48), 0.38, 0.18, atlas="signage", region="danger_high_voltage", facing="-Y")
                b.box((cx + 0.26, -0.04, 1.32), (0.06, 0.08, 0.18), "mk_accent_red", bucket="fine")
                b.tube((cx + 0.28, -0.04, 1.38), (cx + 0.28, -0.22, 1.54), 0.016, "mk_chrome", segs=10)
                t3.add_cable_gland_junction_box(
                    b, center=(cx - 0.30, 0.04, 1.46), width=0.18, height=0.20, depth=0.072,
                    glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
                    box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
                    led_mat="emi_amber", palette=_MKU_T3_PALETTE,
                )
            else:
                # Right cabinet: Tier-3 recessed live power-grid diagnostic MFD + status gauges
                t3.add_recessed_mfd_bezel_screen(
                    b, center=(cx, -0.178, 1.44), width=0.40, height=0.36, depth=0.036,
                    tile="power_grid", hood_depth=0.024,
                    bezel_mat="gunmetal", recess_mat="dark", key_mat="chrome",
                    led_mat="emi_cyan", palette=_MKU_T3_PALETTE,
                )
                b.pressure_gauge((cx - 0.11, -0.18, 1.12), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.048, glow_mat="mk_emissive_amber")
                b.pressure_gauge((cx + 0.11, -0.18, 1.12), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.048, glow_mat="mk_emissive_cyan")

    # Top cluster of 9 rigid galvanized EMT conduits entering through gland nuts (Z=1.88..2.34)
    for ci in range(9):
        rx = -0.82 + ci * 0.205
        rr = 0.032 if ci % 2 == 0 else 0.022
        b.tube((rx, 0.04, 1.88), (rx, 0.04, 2.34), rr, "mk_armor_hull", segs=12)
        b.cylinder((rx, 0.04, 1.90), rr * 1.42, 0.045, "mku_aged_brass", segs=6, bucket="fine")
    # Heavy drooping armored underground braided feeder cable looms exiting bottom of cabinets
    for fx0, fx1 in ((-0.74, -0.34), (-0.12, 0.42), (0.52, 0.84)):
        t3.add_braided_hose_loom(
            b, p0=(fx0, 0.0, 0.60), p1=(fx0 - 0.04, -0.22, 0.32), p2=(fx1 + 0.04, -0.24, 0.28), p3=(fx1, 0.02, 0.16),
            radius=0.024, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKU_T3_PALETTE,
        )


def build_mku_storm_gutter_culvert_4m(b: UnderworldMicroBuilder) -> None:
    """6. Grimy 4m subterranean concrete storm culvert & open wet gutter channel w/ debris bars & outfall pipe."""
    # Sunken dark wet stormwater trough channel floor + glossy oil-sheen water film
    b.box((0.0, -0.12, 0.05), (4.00, 0.96, 0.10), "mku_grimy_concrete", bucket="heavy")
    b.box((0.0, -0.12, 0.108), (3.94, 0.72, 0.016), "mku_asphalt_oil_slick", bucket="raw")
    # Front roadway concrete lip (-Y) & tall rear culvert retaining headwall (+Y)
    b.chamfer_box((0.0, -0.66, 0.14), (4.00, 0.28, 0.28), cut=0.025, mat="mku_grimy_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.56, 0.38), (4.00, 0.48, 0.76), cut=0.035, mat="mku_grimy_concrete", bucket="heavy")
    # Recessed dark outfall tunnel mouth in center of headwall + massive corrugated steel discharge culvert collar!
    b.cylinder((0.0, 0.34, 0.42), 0.30, 0.32, "mk_steel_dark", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.30, 0.42), 0.34, 0.28, 0.18, "mku_corrugated_rust", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    # Hinged iron debris trash-rack bars across the culvert outfall mouth!
    for bi in range(7):
        bx = -0.24 + bi * 0.08
        b.tube((bx, 0.20, 0.14), (bx, 0.24, 0.68), 0.012, "mk_grate", segs=8)
    b.box((0.0, 0.22, 0.40), (0.56, 0.024, 0.032), "mk_gunmetal", bucket="fine")
    # Twin heavy Tier-3 open-bar cast-iron storm drain trench frames bridging left & right halves of the trench
    for gx in (-1.22, 1.22):
        t3.add_grated_trench_frame(
            b, center=(gx, -0.12, 0.24), length=1.48, width=0.76, depth=0.068, bar_pitch=0.085,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    # Rusted iron maintenance ladder rungs bolted into concrete headwall + yellow hazard reflector bollards
    for rz in (0.24, 0.46, 0.66):
        b.tube((-1.42, 0.32, rz), (-1.12, 0.32, rz), 0.014, "mku_corrugated_rust", segs=8)
        for sx in (-1.42, -1.12):
            b.tube((sx, 0.32, rz), (sx, 0.36, rz), 0.014, "mku_corrugated_rust", segs=8)
    for hx in (-1.82, -0.66, 0.66, 1.82):
        b.chamfer_box((hx, -0.78, 0.22), (0.18, 0.036, 0.06), cut=0.008, mat="mk_hazard_yellow", bucket="fine")
        b.box((hx, -0.802, 0.22), (0.10, 0.010, 0.024), "mku_neon_amber", bucket="raw")
    # Side solid-backed drainage warning plate + heavy bolted cast-iron inspection manhole covers, tie-downs & hex plates!
    b.chamfer_box((1.35, 0.31, 0.56), (0.72, 0.030, 0.16), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((1.35, 0.292, 0.56), 0.64, 0.12, atlas="signage", region="restricted_access", facing="-Y")
    for mx in (-1.36, 1.36):
        t3.add_machined_anchor_flange(
            b, center=(mx, 0.56, 0.76), outer_r=0.245, inner_r=0.14, height=0.036,
            bolt_count=8, gusset_count=0, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.cylinder((mx, 0.56, 0.778), 0.19, 0.024, "mk_grate", segs=18, bucket="mech")
    for tx in (-0.56, 0.56):
        t3.add_tie_down_d_ring_recess(
            b, center=(tx, 0.56, 0.76), size=0.22, depth=0.034, ring_r=0.056,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            palette=_MKU_T3_PALETTE,
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.72, 0.315, 0.56), width=0.46, height=0.18, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    t3.add_rivet_seam_strip(
        b, p0=(-1.88, -0.798, 0.14), p1=(1.88, -0.798, 0.14),
        width=0.044, thick=0.008, pitch=0.18, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    b.bolt_row((-1.80, -0.66, 0.285), (1.80, -0.66, 0.285), 8, radius=0.014, mat="mk_chrome")


def build_mku_chained_roll_shutter_4m(b: UnderworldMicroBuilder) -> None:
    """7. Grungy 4m corrugated shopfront roll-up security shutter w/ motor chain-drive, heavy padlock chain & under-glow."""
    # Heavy concrete & steel shopfront portal jambs + lintel header (X=-2.0..+2.0, Z=0..3.45)
    for sx in (-1.86, 1.86):
        b.chamfer_box((sx, 0.0, 1.66), (0.34, 0.62, 3.32), cut=0.035, mat="mku_grimy_concrete", bucket="heavy")
        # Vertical galvanized steel shutter guide-track channels bolted inside jambs
        b.c_channel((sx - (0.18 if sx > 0 else -0.18), -0.08, 0.02), (sx - (0.18 if sx > 0 else -0.18), -0.08, 3.02),
                    depth=0.14, flange_w=0.10, thick=0.024, mat="mk_gunmetal", roll_deg=(90.0 if sx > 0 else -90.0))
    # Overhead cylindrical shutter drum hood, Tier-3 sliding door header seal & exposed chain-drive hoist motor!
    b.chamfer_box((0.0, -0.02, 3.24), (4.06, 0.68, 0.44), cut=0.035, mat="mku_scrap_metal", bucket="plate")
    t3.add_sliding_door_track_and_seal(
        b, center=(0.0, -0.14, 3.01), length=3.48,
        track_w=0.10, track_h=0.065, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
        palette=_MKU_T3_PALETTE,
    )
    b.cylinder((1.72, -0.18, 3.24), 0.15, 0.42, "mku_corrugated_rust", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    # Exposed dangling hand-hoist endless pull-chain loop along right jamb!
    b.chain_span((1.66, -0.24, 3.04), (1.66, -0.24, 1.24), sag=0.0, n_links=20, link_r=0.024, wire_r=0.006, mat="mk_chrome")
    b.chain_span((1.58, -0.24, 3.04), (1.58, -0.24, 1.24), sag=0.0, n_links=20, link_r=0.024, wire_r=0.006, mat="mk_chrome")

    # 21 interlocking curved steel roll-shutter slats (stopped at Z=0.52 revealing warm interior glow strip underneath!)
    n_slats = 21
    for si in range(n_slats):
        sz = 0.56 + si * 0.118
        smat = "mku_corrugated_rust" if (si in (2, 7, 13, 18)) else "mku_scrap_metal"
        b.chamfer_box((0.0, -0.08, sz), (3.44, 0.056, 0.108), cut=0.012, mat=smat, bucket="mech")
    # Heavy bottom L-angle locking bar + twin compression latch handles + heavy chained padlock anchored to floor eye-ring!
    b.chamfer_box((0.0, -0.10, 0.48), (3.48, 0.11, 0.09), cut=0.016, mat="mk_gunmetal", bucket="heavy")
    t3.add_rivet_seam_strip(
        b, p0=(-1.64, -0.156, 0.48), p1=(1.64, -0.156, 0.48),
        width=0.044, thick=0.008, pitch=0.16, rivet_r=0.005,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    b.box((0.0, 0.08, 0.22), (3.36, 0.04, 0.44), "mk_steel_dark", bucket="raw")
    b.box((0.0, 0.04, 0.14), (3.10, 0.02, 0.12), "mku_neon_amber", bucket="raw")
    for hx in (-0.82, 0.82):
        t3.add_compression_latch_handle(
            b, center=(hx, -0.158, 0.50), width=0.11, height=0.085, depth=0.024,
            housing_mat="dark", paddle_mat="chrome", pin_mat="brass", palette=_MKU_T3_PALETTE,
        )
    # Central floor anchor ring (grounded cleanly at Z >= 0.0!) + heavy steel padlock + 3D chain draped across bottom bar!
    b.chamfer_box((0.0, -0.20, 0.012), (0.14, 0.14, 0.024), cut=0.005, mat="mk_gunmetal", bucket="mech")
    b.ring((0.0, -0.20, 0.072), 0.062, 0.036, 0.024, "mk_gunmetal", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.chamfer_box((0.0, -0.20, 0.24), (0.095, 0.048, 0.11), cut=0.012, mat="mku_aged_brass", bucket="fine")
    b.chain_span((-0.44, -0.16, 0.46), (0.0, -0.20, 0.26), sag=0.08, n_links=7, link_r=0.026, wire_r=0.007, mat="mk_gunmetal")
    b.chain_span((0.0, -0.20, 0.26), (0.44, -0.16, 0.46), sag=0.08, n_links=7, link_r=0.026, wire_r=0.007, mat="mk_gunmetal")

    # Left jamb Tier-3 security keypad terminal + overhead solid-backed restricted plate & caged Fresnel strobe!
    t3.add_keypad_access_terminal(
        b, center=(-1.86, -0.325, 1.38), width=0.20, height=0.34, depth=0.064,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    b.chamfer_box((0.0, -0.38, 3.24), (1.36, 0.036, 0.28), cut=0.010, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, -0.404, 3.24), 1.24, 0.22, atlas="signage", region="restricted_access", facing="-Y")
    t3.add_fresnel_strobe_beacon(
        b, center=(-1.78, -0.34, 3.28), radius=0.056, height=0.16, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_rusted_fire_escape_landing_4m(b: UnderworldMicroBuilder) -> None:
    """8. Cantilevered 4m rusted iron fire-escape balcony & drop-stair assembly w/ 3D grate treads & cage sconce."""
    # Back structural steel wall-anchor ledger frame & ground support piers (Z=0..3.35) w/ Tier-3 anchor flanges & gussets
    for sx in (-1.82, 0.0, 1.82):
        b.ibeam((sx, 0.64, 0.06), (sx, 0.64, 3.30), depth=0.16, flange_w=0.14, web_t=0.024, flange_t=0.026, mat="mku_corrugated_rust")
        b.chamfer_box((sx, 0.64, 0.04), (0.28, 0.28, 0.08), cut=0.025, mat="mk_gunmetal", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.64, 0.075), outer_r=0.125, inner_r=0.072, height=0.052,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        # Heavy cantilevered balcony outrigger beam + diagonal knee brace + bolted structural gusset rib under landing!
        b.ibeam((sx, 0.62, 1.96), (sx, -0.66, 1.96), depth=0.15, flange_w=0.12, web_t=0.022, flange_t=0.024, mat="mku_corrugated_rust")
        b.beam((sx, 0.58, 1.18), (sx, -0.42, 1.92), 0.065, 0.065, "mk_steel_frame", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.55, 1.76), length=0.28, height=0.26, thick=0.020, flange_w=0.064,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.722, 2.52), width=0.16, height=0.24, thick=0.012,
            cols=2, rows=2, bolt_r=0.007, rot=(-math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
        b.bolt_row((sx - 0.06, 0.52, 1.96), (sx + 0.06, 0.52, 1.96), 2, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")

    # 3D open-bar iron grating balcony landing deck (Z=2.04, X=-1.92..+0.68; stair well opening at +0.68..+1.92!)
    b.perforated_grate((-0.62, -0.02, 2.04), 2.58, 1.32, thick=0.042, cell_x=0.14, cell_y=0.09, bar_t=0.016, mat="mk_grate", frame_mat="mku_corrugated_rust")
    b.perforated_grate((1.30, 0.34, 2.04), 1.24, 0.58, thick=0.042, cell_x=0.14, cell_y=0.09, bar_t=0.016, mat="mk_grate", frame_mat="mku_corrugated_rust")

    # Iron tubular guardrails, corner stanchions, mid-rails & kick toe-plate along balcony perimeter (Z=2.06..3.12)
    b.box((0.0, -0.67, 2.13), (3.86, 0.022, 0.12), "mku_corrugated_rust", bucket="fine")
    post_xs = (-1.90, -1.16, -0.42, 0.32, 1.06, 1.90)
    for px in post_xs:
        b.tube((px, -0.66, 2.04), (px, -0.66, 3.12), 0.022, "mk_gunmetal", segs=10)
    for py in (-0.66, 0.0, 0.62):
        b.tube((-1.90, py, 2.04), (-1.90, py, 3.12), 0.022, "mk_gunmetal", segs=10)
        b.tube((1.90, py, 2.04), (1.90, py, 3.12), 0.022, "mk_gunmetal", segs=10)
    for rz in (2.46, 2.78, 3.12):
        b.tube((-1.90, -0.66, rz), (1.90, -0.66, rz), 0.020 if rz < 3.0 else 0.028, "mku_corrugated_rust", segs=10)
        b.tube((-1.90, -0.66, rz), (-1.90, 0.62, rz), 0.020 if rz < 3.0 else 0.028, "mku_corrugated_rust", segs=10)
        b.tube((1.90, -0.66, rz), (1.90, 0.62, rz), 0.020 if rz < 3.0 else 0.028, "mku_corrugated_rust", segs=10)

    # Descending steel stringer stair flight from right stair-opening down to Z=0.04 along -X!
    for sy in (-0.56, 0.02):
        b.beam((0.72, sy, 2.02), (-1.52, sy, 0.08), 0.045, 0.16, "mku_corrugated_rust", bucket="mech")
        b.tube((0.72, sy, 2.86), (-1.52, sy, 0.96), 0.022, "mk_gunmetal", segs=10)
    for si in range(9):
        t = (si + 0.5) / 9.0
        tx = 0.72 + (-1.52 - 0.72) * t
        tz = 2.02 + (0.08 - 2.02) * t
        b.perforated_grate((tx, -0.27, tz), 0.24, 0.54, thick=0.028, cell_x=0.08, cell_y=0.08, bar_t=0.012, mat="mk_grate", frame_mat="mk_gunmetal")
        if si in (1, 4, 7):
            for sy in (-0.56, 0.02):
                b.tube((tx, sy, tz), (tx, sy, tz + 0.88), 0.016, "mk_gunmetal", segs=8)

    # Vertical access iron ladder & Tier-3 caged Fresnel sconce lamp + braided conduit loom on back pier
    for lx in (1.42, 1.78):
        b.tube((lx, 0.50, 0.08), (lx, 0.50, 3.25), 0.018, "mk_gunmetal", segs=10)
    for rz in range(10):
        b.tube((1.42, 0.50, 0.30 + rz * 0.31), (1.78, 0.50, 0.30 + rz * 0.31), 0.012, "mku_corrugated_rust", segs=8)
    t3.add_fresnel_strobe_beacon(
        b, center=(-0.62, 0.46, 3.04), radius=0.078, height=0.22, guard_posts=4,
        rot=(math.pi, 0.0, 0.0), base_mat="gunmetal", cage_mat="dark",
        reflector_mat="chrome", emitter_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-1.78, 0.52, 2.75), p1=(-1.22, 0.36, 2.52), p2=(-0.82, 0.38, 2.66), p3=(-0.62, 0.46, 3.02),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )


# ===========================================================================
# GROUP 2 — NEON SIGNAGE & STREET CLUTTER (Parts 9 - 16)
# ===========================================================================

def build_mku_vertical_neon_blade_sign_3m(b: UnderworldMicroBuilder) -> None:
    """9. Overhanging cyber-alley 3m vertical neon blade sign w/ steel truss mounts, bent glass tubes & HV transformer."""
    # Wall-mount vertical steel mounting column/mast (Y=+0.52, Z=0..3.15) w/ Tier-3 anchor flange, gussets & NEMA HV box
    b.chamfer_box((0.0, 0.48, 0.045), (0.44, 0.44, 0.09), cut=0.05, mat="mk_gunmetal", bucket="heavy")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.48, 0.09), outer_r=0.165, inner_r=0.082, height=0.056,
        bolt_count=6, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    b.ibeam((0.0, 0.48, 0.09), (0.0, 0.48, 3.12), depth=0.14, flange_w=0.14, web_t=0.024, flange_t=0.024, mat="mk_steel_frame")
    # Heavy horizontal projecting steel support arms, gusset ribs & diagonal truss struts holding blade sign along -Y!
    for sz in (0.62, 1.82, 2.86):
        b.beam((0.0, 0.46, sz), (0.0, -0.46, sz), 0.07, 0.07, "mk_gunmetal", bucket="mech")
        b.beam((0.0, 0.46, sz - 0.34), (0.0, -0.22, sz), 0.04, 0.04, "mku_corrugated_rust", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(0.0, 0.39, sz - 0.14), length=0.22, height=0.22, thick=0.018, flange_w=0.052,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
    # High-voltage neon transformer NEMA junction box + braided feeder cable loom
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.32, 0.38), width=0.28, height=0.34, depth=0.22,
        glands_bottom=2, glands_side=2, box_mat="hull", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.08, 0.24, 0.52), p1=(0.18, 0.06, 0.68), p2=(0.14, -0.06, 0.78), p3=(0.06, -0.10, 0.90),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )

    # Main vertical weathered steel blade lightbox housing (X=-0.12..+0.12, Y=-0.52..+0.12, Z=0.46..3.04)
    b.chamfer_box((0.0, -0.20, 1.75), (0.22, 0.68, 2.58), cut=0.028, mat="mk_gunmetal", bucket="plate")
    b.chamfer_box((0.0, -0.20, 3.06), (0.28, 0.76, 0.09), cut=0.018, mat="mku_corrugated_rust", bucket="mech")
    # One letter per chamber. Both faces use the same local baselines.
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters.panels import applied_letters
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[2])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters.panels import applied_letters
    applied_letters(b, "mku_vertical_neon_blade_sign_3m")
    for sx_s in (-1.0, 1.0):
        # Sculpted 3D glowing neon magenta & cyan perimeter border tubes + horizontal accent bars on ceramic standoffs!
        nx = sx_s * 0.145
        border = [
            Vector((nx, -0.49, 0.54)), Vector((nx, 0.09, 0.54)),
            Vector((nx, 0.09, 2.96)), Vector((nx, -0.49, 2.96)), Vector((nx, -0.49, 0.54)),
        ]
        b.sweep_polyline(border, radius=0.015, ring_segs=10, mat="mku_neon_magenta_red", bucket="smooth", cap_ends=False)
        for cz in (0.76, 1.38, 2.10, 2.72):
            b.tube((nx, -0.46, cz), (nx, 0.06, cz), 0.013, "mku_neon_cyan", segs=10)
            for sy in (-0.38, -0.02):
                b.tube((sx_s * 0.11, sy, cz), (nx, sy, cz), 0.008, "mk_chrome", segs=6)
    # Leading vertical spine neon amber tube + caged Fresnel top aviation beacon + riveted housing spine & hose loom!
    b.tube((0.0, -0.56, 0.56), (0.0, -0.56, 2.94), 0.020, "mku_neon_amber", segs=12)
    t3.add_rivet_seam_strip(
        b, p0=(0.0, 0.142, 0.58), p1=(0.0, 0.142, 2.94),
        width=0.056, thick=0.008, pitch=0.18, rivet_r=0.0055,
        up=(0.0, 1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    for bz in (0.62, 1.22, 1.82, 2.42, 2.86):
        b.ring((0.0, -0.56, bz), 0.034, 0.020, 0.024, "mk_gunmetal", segs=12, bucket="fine")
        b.bolt_row((-0.08, 0.40, bz + 0.05), (0.08, 0.40, bz + 0.05), 3, radius=0.012, mat="mk_chrome")
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, -0.20, 3.105), radius=0.062, height=0.14, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.08, 0.26, 0.52), p1=(-0.18, 0.02, 0.94), p2=(-0.16, -0.14, 1.32), p3=(-0.10, -0.18, 1.56),
        radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_flicker_noodle_sign_2m(b: UnderworldMicroBuilder) -> None:
    """10. Overhanging 2m horizontal neon noodle-bar marquee w/ 3D neon bowl, chopsticks, wavy steam & bulbs."""
    # Grounded steel wall-hanger display frame (Z=0..1.85) w/ Tier-3 anchor flanges, tension stays & twin chains
    for sx in (-0.88, 0.88):
        b.tube((sx, 0.18, 0.02), (sx, 0.18, 1.82), 0.026, "mk_steel_frame", segs=12)
        b.chamfer_box((sx, 0.18, 0.03), (0.24, 0.28, 0.06), cut=0.02, mat="mk_gunmetal", bucket="mech")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.18, 0.06), outer_r=0.092, inner_r=0.036, height=0.044,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.beam((sx, 0.18, 1.78), (sx, -0.18, 1.78), 0.045, 0.045, "mk_gunmetal", bucket="mech")
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx, 0.18, 1.52), p_edge=(sx, -0.16, 1.78),
            strut_r=0.012, wire_r=0.004, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKU_T3_PALETTE,
        )
        b.chain_span((sx, -0.06, 1.74), (sx, -0.06, 1.44), sag=0.0, n_links=5, link_r=0.020, wire_r=0.005, mat="mk_chrome")

    # Main weathered steel marquee lightbox cabinet (X=-1.0..+1.0, Z=0.44..1.44) + rear NEMA transformer & power loom
    b.chamfer_box((0.0, -0.04, 0.94), (2.02, 0.24, 0.98), cut=0.032, mat="mk_gunmetal", bucket="plate")
    b.box((0.0, -0.155, 0.94), (1.88, 0.024, 0.84), "mk_steel_dark", bucket="fine")
    t3.add_cable_gland_junction_box(
        b, center=(-0.48, 0.095, 0.94), width=0.26, height=0.24, depth=0.085,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.58, 0.12, 0.82), p1=(-0.74, 0.18, 0.56), p2=(-0.82, 0.20, 0.30), p3=(-0.86, 0.18, 0.10),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_rivet_seam_strip(
        b, p0=(-0.96, -0.04, 1.45), p1=(0.96, -0.04, 1.45),
        width=0.048, thick=0.008, pitch=0.14, rivet_r=0.005,
        up=(0.0, 0.0, 1.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    # Top rain drip awning lip + lower row of 11 warm marquee chasing bulbs
    b.chamfer_box((0.0, -0.10, 1.45), (2.08, 0.36, 0.055), cut=0.012, mat="mku_corrugated_rust", bucket="mech")
    for bi in range(11):
        bx = -0.88 + bi * 0.176
        b.sphere((bx, -0.19, 0.49), 0.024, "mku_neon_amber" if bi != 4 else "mk_steel_dark", u_segs=10, v_segs=8)
        b.cylinder((bx, -0.16, 0.49), 0.018, 0.03, "mku_aged_brass", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # Sculpted 3D glowing neon outer racetrack border (magenta-red)
    ny = -0.195
    border = [
        Vector((-0.90, ny, 0.56)), Vector((0.90, ny, 0.56)),
        Vector((0.90, ny, 1.34)), Vector((-0.90, ny, 1.34)), Vector((-0.90, ny, 0.56)),
    ]
    b.sweep_polyline(border, radius=0.014, ring_segs=10, mat="mku_neon_magenta_red", bucket="smooth", cap_ends=False)

    # LEFT HALF: Sculpted 3D neon steaming ramen bowl emblem + twin tilted chopsticks + 3 wavy steam ribbons!
    bx_c = -0.38
    bowl_pts = [Vector((bx_c + math.cos(a) * 0.32, ny - 0.012, 0.90 + math.sin(a) * 0.24))
                for a in [math.radians(-175 + i * 17.0) for i in range(11)]]
    b.sweep_polyline(bowl_pts, radius=0.016, ring_segs=10, mat="mku_neon_amber", bucket="smooth")
    b.tube((bx_c - 0.34, ny - 0.012, 0.91), (bx_c + 0.34, ny - 0.012, 0.91), 0.016, "mku_neon_amber", segs=10)
    b.tube((bx_c - 0.14, ny - 0.012, 0.63), (bx_c + 0.14, ny - 0.012, 0.63), 0.014, "mku_neon_amber", segs=10)
    # Tilted glowing cyan chopsticks resting across bowl
    b.tube((bx_c - 0.08, ny - 0.025, 0.94), (bx_c + 0.38, ny - 0.025, 1.18), 0.011, "mku_neon_cyan", segs=8)
    b.tube((bx_c - 0.04, ny - 0.025, 0.90), (bx_c + 0.40, ny - 0.025, 1.08), 0.011, "mku_neon_cyan", segs=8)
    # 3 sinusoidal rising neon steam curls!
    for s_off in (-0.18, 0.0, 0.18):
        spts = [Vector((bx_c + s_off + math.sin(t * 2.0 * math.pi) * 0.04, ny - 0.016, 0.98 + t * 0.30))
                for t in [i / 8.0 for i in range(9)]]
        b.sweep_polyline(spts, radius=0.010, ring_segs=8, mat="mku_neon_cyan", bucket="smooth")

    # RIGHT HALF: Raised noodle-bar lettering + horizontal neon accent bars
    b.box((0.44, -0.168, 0.96), (0.78, 0.018, 0.46), "mk_gunmetal", bucket="fine")
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters.panels import applied_letters
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[2])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters.panels import applied_letters
    applied_letters(b, "mku_flicker_noodle_sign_2m")
    b.tube((0.08, ny - 0.01, 1.24), (0.82, ny - 0.01, 1.24), 0.013, "mku_neon_green", segs=10)
    b.tube((0.08, ny - 0.01, 0.66), (0.82, ny - 0.01, 0.66), 0.013, "mku_neon_amber", segs=10)


def build_mku_overhead_cable_festoon_6m(b: UnderworldMicroBuilder) -> None:
    """11. 6m alley-crossing overhead utility cable festoon w/ twin anchor poles, insulators & 5 hanging cage bulbs."""
    # Twin weathered steel street utility masts at X=-2.90 and X=+2.90 (Z=0..4.15) w/ Tier-3 anchor flanges & NEMA boxes
    for sx in (-2.90, 2.90):
        in_x = -1.0 if sx > 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.12), (0.48, 0.48, 0.24), cut=0.06, mat="mku_grimy_concrete", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.24), outer_r=0.175, inner_r=0.095, height=0.062,
            bolt_count=6, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.cylinder((sx, 0.0, 2.15), 0.095, 3.92, "mk_steel_frame", segs=14, bucket="mech", r_top=0.068)
        # Horizontal insulated cross-arms w/ brown glazed ceramic pin insulators!
        for cz in (3.42, 3.92):
            b.box((sx, 0.0, cz), (0.10, 0.88, 0.08), "mk_gunmetal", bucket="mech")
            for iy in (-0.34, 0.0, 0.34):
                b.cylinder((sx, iy, cz + 0.08), 0.036, 0.09, "mku_corrugated_rust", segs=10, bucket="fine", r_top=0.022)
        # Side pole-mounted Tier-3 NEMA splice transformer box + armored drop conduit loom + bolted access hatch
        t3.add_cable_gland_junction_box(
            b, center=(sx + in_x * 0.16, 0.0, 2.55), width=0.28, height=0.44, depth=0.16,
            glands_bottom=3, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5),
            box_mat="hull", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
            led_mat="emi_amber", palette=_MKU_T3_PALETTE,
        )
        t3.add_braided_hose_loom(
            b, p0=(sx + in_x * 0.14, 0.0, 2.78), p1=(sx + in_x * 0.22, -0.08, 3.12),
            p2=(sx + in_x * 0.16, -0.06, 3.36), p3=(sx + in_x * 0.04, 0.0, 3.46),
            radius=0.015, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKU_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.244, 0.12), width=0.26, height=0.14, thick=0.010,
            cols=3, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )

    # 6 sagging overhead catenary Bezier utility cables spanning 5.8m at staggered depths & droops!
    cable_specs = [
        (-0.34, 3.98, 0.52, 0.022, "mku_rubber_hose"),
        (0.00,  3.98, 0.42, 0.028, "mku_rubber_hose"),
        (0.34,  3.98, 0.60, 0.020, "mku_rubber_hose"),
        (-0.34, 3.48, 0.68, 0.018, "mk_gunmetal"),
        (0.00,  3.48, 0.56, 0.024, "mku_rubber_hose"),
        (0.34,  3.48, 0.78, 0.016, "mku_oxidized_copper"),
    ]
    for cy, cz, sag, cr, cmat in cable_specs:
        b.bezier_hose((-2.88, cy, cz), (-1.10, cy, cz - sag), (1.10, cy, cz - sag), (2.88, cy, cz),
                      radius=cr, segs=22, ring_segs=8, mat=cmat, clamp_mat="mk_chrome", n_clamps=3, add_fittings=False)

    # Mid-span cylindrical telecom splice canister clamped to main top bundle
    b.cylinder((-0.95, 0.0, 3.66), 0.085, 0.46, "mk_gunmetal", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.10, 0.0, 3.66), 0.098, 0.075, 0.032, "mk_hazard_yellow", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 5 hanging industrial caged Fresnel festoon street-lamps suspended along the center catenary line!
    for li in range(5):
        t = (li + 1) / 6.0
        lx = -2.88 + t * 5.76
        # Cubic Bezier Z approximation along center lower cable (cz=3.48, sag=0.56)
        lz = 3.48 - 3.0 * t * (1.0 - t) * 0.56
        b.tube((lx, 0.0, lz), (lx, 0.0, lz - 0.24), 0.010, "mku_rubber_hose", segs=8)
        t3.add_fresnel_strobe_beacon(
            b, center=(lx, 0.0, lz - 0.24), radius=0.068, height=0.18, guard_posts=4,
            rot=(math.pi, 0.0, 0.0), base_mat="hull", cage_mat="gunmetal",
            reflector_mat="chrome", emitter_mat="emi_amber" if li % 2 == 0 else "emi_warm",
            palette=_MKU_T3_PALETTE,
        )


def build_mku_oil_drum_spill_cluster_2m(b: UnderworldMicroBuilder) -> None:
    """12. Tier-3 AAA Alley hazmat oil drum cluster (4 ribbed drums, steel-bound spill pallet, valve/pump manifold & oil slick, z_min=0.0)."""
    # Weathered wooden Euro-pallet on left (X=-0.38, Y=+0.10, Z=0.0..0.145) w/ steel corner armor & spill grate pan!
    for sx in (-0.88, -0.38, 0.12):
        b.chamfer_box((sx, 0.10, 0.045), (0.11, 1.06, 0.09), cut=0.008, mat="mku_reclaimed_wood", bucket="mech")
        for sy_n in (-0.42, 0.10, 0.56):
            b.hex_bolt((sx, sy_n, 0.092), radius=0.008, height=0.006, mat="mk_chrome", washer=False)
    for pi in range(6):
        py = -0.36 + pi * 0.184
        b.chamfer_box((-0.38, py, 0.11), (1.14, 0.13, 0.032), cut=0.005, mat="mku_reclaimed_wood", bucket="mech")
    # Bolted steel pallet corner reinforcement brackets + front recessed tie-down D-ring pocket!
    for cx_p in (-0.94, 0.18):
        for cy_p in (-0.42, 0.62):
            b.chamfer_box((cx_p, cy_p, 0.072), (0.042, 0.042, 0.144), cut=0.006, mat="mk_gunmetal", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.38, -0.432, 0.072), width=0.28, height=0.095, thick=0.010,
        cols=3, rows=1, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    # Recessed grated steel containment spill-catch insert mounted on front-right pallet corner (Z=0.10..0.15)
    t3.add_grated_trench_frame(
        b, center=(-0.10, -0.18, 0.128), length=0.46, width=0.38, depth=0.046, bar_pitch=0.048,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )

    # Drum 1: Upright corroded red-rust drum on pallet w/ rotary handwheel valve, flanged elbow, siphon pump & braided hose loom!
    b.oil_drum((-0.62, 0.24, 0.57), mat="mku_corrugated_rust", band_mat="mk_hazard_yellow")
    # Bolted bung adapter flange collar atop Drum 1
    t3.add_machined_anchor_flange(
        b, center=(-0.52, 0.28, 1.005), outer_r=0.078, inner_r=0.036, height=0.032,
        bolt_count=6, gusset_count=0, mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    b.tube((-0.52, 0.28, 1.02), (-0.52, 0.28, 1.32), 0.020, "mk_chrome", segs=12)
    b.cylinder((-0.52, 0.28, 1.24), 0.055, 0.06, "mk_accent_red", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    # Flanged cast discharge elbow + industrial red shutoff handwheel valve on siphon head!
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(-0.52, 0.28, 1.22), pipe_r=0.022, bend_r=0.075, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, -0.62), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(-0.52, 0.20, 1.24), radius=0.072, spokes=5, stem_h=0.072,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
    )
    b.pressure_gauge((-0.58, 0.24, 1.18), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.036, glow_mat="mku_neon_amber")
    # Multi-strand braided fuel transfer hose loom w/ AN brass hex fittings & bolted P-clamps
    t3.add_braided_hose_loom(
        b, p0=(-0.44, 0.20, 1.24), p1=(-0.22, -0.06, 0.98), p2=(-0.18, -0.30, 0.50), p3=(-0.26, -0.22, 0.16),
        radius=0.015, strands=2, segs=18, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )

    # Drum 2: Upright battered industrial blue drum w/ bolted lock-ring & clip-on hazmat fluid-level junction box!
    b.oil_drum((-0.10, 0.30, 0.57), mat="mk_accent_blue", band_mat="mk_armor_hull", rot=(0.0, 0.0, 0.65))
    b.ring((-0.10, 0.30, 0.99), 0.295, 0.270, 0.028, "mk_gunmetal", segs=24, bucket="mech")
    b.cylinder((-0.18, 0.38, 1.015), 0.026, 0.024, "mku_aged_brass", segs=6, bucket="fine")
    t3.add_cable_gland_junction_box(
        b, center=(-0.10, 0.01, 0.72), width=0.18, height=0.16, depth=0.068,
        glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    # Drum 3: Upright scuffed hazard-yellow drum in front left corner w/ brass bung plugs & breather vent
    b.oil_drum((-0.54, -0.26, 0.57), mat="mk_hazard_yellow", band_mat="mk_steel_dark", rot=(0.0, 0.0, -0.4))
    b.cylinder((-0.46, -0.20, 1.015), 0.028, 0.026, "mku_aged_brass", segs=6, bucket="fine")
    b.cylinder((-0.62, -0.32, 1.018), 0.018, 0.034, "mk_chrome", segs=10, bucket="fine")
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.54, -0.545, 0.56), width=0.18, height=0.13, thick=0.010,
        cols=2, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="hazard", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )

    # Drum 4: Tipped-over drum lying on its side at right (X=+0.58, Y=-0.16, Z=0.01..0.59) leaking glossy oil slick!
    b.oil_drum((0.58, -0.16, 0.302), mat="mku_scrap_metal", band_mat="mk_accent_red", rot=(0.0, math.pi * 0.5, -0.38))
    # Spilled brass bung plug lying flat next to tipped drum mouth (rests cleanly at Z=0.016..0.048, z_min >= 0.0!)
    b.cylinder((0.18, -0.38, 0.028), 0.026, 0.032, "mku_aged_brass", segs=6, bucket="fine", rot=(0.4, 0.2, 0.8))
    # Multi-lobe glossy dark oil spill puddle resting strictly on Z >= 0.000 (FIXES old z_min=-0.004!)
    for ox, oy, rx, ry in (
        (0.32, -0.46, 0.44, 0.30),
        (0.06, -0.62, 0.32, 0.22),
        (0.68, -0.58, 0.28, 0.20),
    ):
        pts_oil = [(math.cos(2.0 * math.pi * i / 18.0) * rx, math.sin(2.0 * math.pi * i / 18.0) * ry) for i in range(18)]
        b.extrude_poly(pts_oil, 0.010, axis="Z", center=(ox, oy, 0.005), mat="mku_asphalt_oil_slick", bucket="smooth")
    # Heavy stamped red steel jerrycan w/ X-stiffening ribs, compression latch pour cap & recessed steel tool tray!
    b.push_xform(Matrix.Translation(Vector((0.52, 0.44, 0.0))) @ Matrix.Rotation(0.28, 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.23), (0.34, 0.18, 0.46), cut=0.022, mat="mk_accent_red", bucket="mech")
    for sy_j in (-0.092, 0.092):
        b.beam((-0.11, sy_j, 0.10), (0.11, sy_j, 0.36), 0.022, 0.012, "mk_accent_red", bucket="fine")
        b.beam((-0.11, sy_j, 0.36), (0.11, sy_j, 0.10), 0.022, 0.012, "mk_accent_red", bucket="fine")
    b.chamfer_box((0.0, 0.0, 0.485), (0.24, 0.044, 0.045), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.cylinder((0.11, 0.0, 0.482), 0.026, 0.044, "mku_aged_brass", segs=12, bucket="fine")
    t3.add_compression_latch_handle(
        b, center=(0.11, -0.024, 0.48), width=0.052, height=0.072, depth=0.018,
        housing_mat="dark", paddle_mat="chrome", pin_mat="brass", palette=_MKU_T3_PALETTE,
    )
    b.pop_xform()
    # Ground-contact steel tie-down anchor skid plate beside jerrycan (rests flush at Z=0.0..0.044)
    b.chamfer_box((0.82, 0.42, 0.010), (0.24, 0.24, 0.020), cut=0.008, mat="mk_steel_dark", bucket="mech")
    t3.add_tie_down_d_ring_recess(
        b, center=(0.82, 0.42, 0.036), size=0.22, depth=0.036, ring_r=0.056,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_battered_concrete_bollard_row_4m(b: UnderworldMicroBuilder) -> None:
    """13. 4m row of 4 fluted human-scale concrete-and-steel security bollards w/ bolted anchor skirts,
    recessed iron reflector collars, chamfered concrete domes, forged lift-eyes, impact tilt & sagging chain."""
    # 1. Slimmer chamfered urban concrete mounting curb (4.00 x 0.48 x 0.09m, Z=0..0.09) w/ expansion joints & scuppers
    b.chamfer_box((0.0, 0.0, 0.045), (4.00, 0.48, 0.090), cut=0.022, mat="mku_grimy_concrete", bucket="heavy", axis="X")
    # Crisp expansion-joint reveal cuts, Tier-3 bolted scupper access plates & flush recessed tie-down pockets
    for sx in (-1.0, 0.0, 1.0):
        b.box((sx, 0.0, 0.047), (0.016, 0.486, 0.088), "mk_steel_dark", bucket="fine")
        for sy_sc in (-0.232, +0.232):
            b.box((sx, sy_sc, 0.036), (0.28, 0.034, 0.044), "mk_steel_dark", bucket="fine")
            for gx in (-0.075, 0.0, 0.075):
                b.box((sx + gx, sy_sc * 1.02, 0.036), (0.016, 0.022, 0.044), "mk_gunmetal", bucket="fine")
        t3.add_tie_down_d_ring_recess(
            b, center=(sx, 0.0, 0.090), size=0.18, depth=0.026, ring_r=0.044,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            palette=_MKU_T3_PALETTE,
        )
    for px in (-1.52, -0.51, 0.51, 1.52):
        t3.add_recessed_hex_bolt_plate(
            b, center=(px, -0.238, 0.046), width=0.28, height=0.064, thick=0.008,
            cols=3, rows=1, bolt_r=0.005, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
    # Bolted armored steel curb end-bumpers flush inside exact 4.00m span (X = +/-2.000)
    for ex_s in (-1.0, 1.0):
        b.chamfer_box((ex_s * 1.976, 0.0, 0.046), (0.044, 0.47, 0.092), cut=0.012, mat="mk_gunmetal", bucket="mech", axis="X")
        for by in (-0.15, +0.15):
            b.hex_bolt((ex_s * 1.994, by, 0.046), rot=(0.0, ex_s * math.pi * 0.5, 0.0), radius=0.010, height=0.006, mat="mk_chrome", washer=False)

    # 2. Four fluted concrete-and-steel security bollards (total Z=0..1.04m raw -> ~0.85m calibrated human scale!)
    xs = (-1.52, -0.51, 0.51, 1.52)
    lug_l: list[tuple[float, float, float]] = []
    lug_r: list[tuple[float, float, float]] = []
    for idx, bx in enumerate(xs):
        # 3rd bollard subtly tilted from a hover-truck scrape for lived-in underworld character!
        tilt = (math.radians(5.8), math.radians(-3.6), 0.0) if idx == 2 else (0.0, 0.0, 0.0)
        b_mat = Matrix.Translation(Vector((bx, 0.0, 0.09))) @ _rot_mat(tilt)
        b.push_xform(b_mat)

        # Heavy bolted cast-iron base anchor skirt + Tier-3 machined anchor flange (local Z=0..0.085)
        t3.add_machined_anchor_flange(
            b, center=(0.0, 0.0, 0.002), outer_r=0.174, inner_r=0.132, height=0.072,
            bolt_count=6, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )

        # Fluted architectural concrete shaft: smooth 20-seg tapered core + 8 vertical fluted chamfer ribs (local Z=0.075..0.77)
        b.cylinder((0.0, 0.0, 0.422), 0.138, 0.695, "mku_grimy_concrete", segs=20, bucket="smooth", r_top=0.122)
        for fi in range(8):
            fa = fi * (math.pi * 0.25)
            b.push_xform(Matrix.Rotation(fa, 4, "Z"))
            b.chamfer_box((0.127, 0.0, 0.345), (0.024, 0.032, 0.49), cut=0.006, mat="mku_grimy_concrete", bucket="plate", rot=(0.0, math.radians(-1.4), 0.0))
            b.pop_xform()

        # Asymmetric battle-worn lower reinforcement cuffs (rusted bolted sleeve vs cast-iron scuff guard)
        if idx in (0, 2):
            b.ring((0.0, 0.0, 0.235), 0.152, 0.132, 0.092, "mku_corrugated_rust", segs=20, bucket="mech")
            for ri in range(6):
                ra = ri * (2.0 * math.pi / 6.0)
                b.hex_bolt((math.cos(ra) * 0.152, math.sin(ra) * 0.152, 0.235), rot=(0.0, math.pi * 0.5, ra), radius=0.008, height=0.007, mat="mk_chrome", washer=False)
        else:
            b.ring((0.0, 0.0, 0.220), 0.149, 0.132, 0.068, "mk_gunmetal", segs=20, bucket="mech")
            b.chamfer_box((0.0, -0.144, 0.220), (0.11, 0.022, 0.084), cut=0.005, mat="mku_scrap_metal", bucket="fine")

        # Recessed dark-iron mid-upper collar ring w/ hazard band & segmented flush amber street reflectors (local Z=0.58..0.74)
        b.ring((0.0, 0.0, 0.585), 0.136, 0.120, 0.018, "mk_gunmetal", segs=20, bucket="smooth")
        b.ring((0.0, 0.0, 0.625), 0.134, 0.120, 0.062, "mk_hazard_yellow", segs=20, bucket="smooth")
        b.ring((0.0, 0.0, 0.664), 0.136, 0.118, 0.016, "mk_steel_dark", segs=20, bucket="smooth")
        # Flush recessed glowing amber reflector lens ring (dead/cracked dark on scraped bollard #3) + 4 vertical dark divider mullions!
        refl_mat = "mku_neon_amber" if idx != 2 else "mk_steel_dark"
        b.ring((0.0, 0.0, 0.694), 0.128, 0.116, 0.044, refl_mat, segs=20, bucket="raw")
        for mi in range(4):
            ma = mi * math.pi * 0.5 + math.pi * 0.25
            b.box((math.cos(ma) * 0.128, math.sin(ma) * 0.128, 0.694), (0.016, 0.016, 0.052), "mk_steel_dark", bucket="fine", rot=(0.0, 0.0, ma))
        b.ring((0.0, 0.0, 0.724), 0.134, 0.116, 0.018, "mk_gunmetal", segs=20, bucket="smooth")

        # Dark drip-groove reveal + weathered chamfered concrete dome cap + bolted iron boss & forged lift-eye (local Z=0.75..0.948)
        b.ring((0.0, 0.0, 0.768), 0.126, 0.112, 0.016, "mk_steel_dark", segs=20, bucket="smooth")
        dome_prof = [
            (0.128, 0.774),
            (0.128, 0.808),
            (0.116, 0.838),
            (0.092, 0.864),
            (0.056, 0.880),
            (0.032, 0.884),
        ]
        b.lathe(dome_prof, segs=20, mat="mku_grimy_concrete", bucket="smooth", closed=False)
        # Cast-iron top boss plate + 4 tiny perimeter bolts + forged vertical steel lift-eye ring!
        b.cylinder((0.0, 0.0, 0.888), 0.046, 0.018, "mk_gunmetal", segs=16, bucket="smooth")
        b.bolt_circle((0.0, 0.0, 0.898), 0.034, 4, bolt_r=0.006, bolt_h=0.006, mat="mk_chrome")
        b.ring((0.0, 0.0, 0.916), 0.034, 0.018, 0.014, "mk_chrome", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

        # Forged side chain-attachment shackle lugs (only on chain-facing sides!)
        if idx > 0:
            b.chamfer_box((-0.132, 0.0, 0.515), (0.026, 0.056, 0.068), cut=0.005, mat="mk_steel_dark", bucket="fine")
            b.ring((-0.156, 0.0, 0.515), 0.030, 0.016, 0.014, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        if idx < len(xs) - 1:
            b.chamfer_box((+0.132, 0.0, 0.515), (0.026, 0.056, 0.068), cut=0.005, mat="mk_steel_dark", bucket="fine")
            b.ring((+0.156, 0.0, 0.515), 0.030, 0.016, 0.014, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

        b.pop_xform()
        # Record exact world-space shackle attachment coords so chains connect flush even onto tilted bollard #3!
        lug_l.append(tuple(b_mat @ Vector((-0.168, 0.0, 0.515))))
        lug_r.append(tuple(b_mat @ Vector((+0.168, 0.0, 0.515))))

    # 3. Heavy sagging 3D steel link chains joining consecutive bollard shackles!
    for i in range(3):
        b.chain_span(lug_r[i], lug_l[i + 1], sag=0.17 if i != 1 else 0.23, n_links=11, link_r=0.025, wire_r=0.007, mat="mk_gunmetal")


def build_mku_grimy_vending_kiosk_2m(b: UnderworldMicroBuilder) -> None:
    """14. Tier-3 AAA Cyberpunk alley beverage/stim vending kiosk w/ armored security grille (ZERO glass!), MFD, keypad & crash cage (SmartObject parity)."""
    # Rusted leveling feet + armored lower plinth (Z=0..2.355)
    for sx in (-0.64, 0.64):
        for sy in (-0.36, 0.36):
            b.cylinder((sx, sy, 0.045), 0.055, 0.09, "mk_gunmetal", segs=10, bucket="fine")
    b.chamfer_box((0.0, 0.02, 1.12), (1.46, 0.94, 2.08), cut=0.04, mat="mku_scrap_metal", bucket="plate")
    # Recessed glowing interior product cabinet behind armored open-bar steel anti-theft grille (ZERO translucent glass!)
    b.box((-0.20, -0.22, 1.36), (0.86, 0.44, 1.18), "mk_steel_dark", bucket="fine")
    b.box((-0.20, -0.02, 1.36), (0.80, 0.018, 1.10), "mk_emissive_warm", bucket="raw")
    # 4 illuminated vending shelves packed with opaque metallic/ceramic stim flasks & glowing helical coils!
    bottle_caps = ("mku_neon_cyan", "mku_neon_magenta_red", "mku_neon_amber", "mku_neon_green")
    flask_bodies = ("mku_oxidized_copper", "mku_aged_brass", "mk_ceramic_tile", "mk_chrome")
    for si in range(4):
        sz = 0.88 + si * 0.28
        b.box((-0.20, -0.24, sz), (0.84, 0.38, 0.024), "mk_gunmetal", bucket="fine")
        for bi in range(4):
            bx = -0.50 + bi * 0.20
            b.bottle((bx, -0.24, sz + 0.014), height=0.19, radius=0.028, body_mat=flask_bodies[(si + bi) % 4], cap_mat=bottle_caps[(si + bi) % 4])
            b.cylinder((bx, -0.24, sz + 0.075), 0.029, 0.045, bottle_caps[(si + bi) % 4], segs=10, bucket="raw")
            b.helical_coil((bx, -0.18, sz + 0.04), 0.034, 0.14, 2.5, 0.005, steps_per_turn=10, ring_segs=6, mat="mk_chrome", rot=(math.pi * 0.5, 0.0, 0.0))
    # Bolted steel perimeter bezel + open anti-vandal security grille bars replacing old translucent glass pane!
    for gx in (-0.61, 0.21):
        b.chamfer_box((gx, -0.452, 1.36), (0.042, 0.034, 1.18), cut=0.008, mat="mk_gunmetal", bucket="mech")
    for gz in (0.78, 1.94):
        b.chamfer_box((-0.20, -0.452, gz), (0.86, 0.034, 0.042), cut=0.008, mat="mk_gunmetal", bucket="mech")
    for vx in (-0.48, -0.34, -0.20, -0.06, 0.08):
        b.tube((vx, -0.454, 0.80), (vx, -0.454, 1.92), 0.008, "mk_chrome", segs=8)
    for hz in (1.02, 1.30, 1.58, 1.82):
        b.tube((-0.59, -0.454, hz), (0.19, -0.454, hz), 0.008, "mk_gunmetal", segs=8)

    # Right control column: Tier-3 recessed interactive UI MFD + keypad access terminal + compression service latch!
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.46, -0.445, 1.50), width=0.36, height=0.42, depth=0.038,
        tile="cargo_manifest", hood_depth=0.022,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="chrome",
        led_mat="emi_cyan", palette=_MKU_T3_PALETTE,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.46, -0.452, 1.04), width=0.28, height=0.32, depth=0.046,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
        scan_mat="emi_cyan", status_mat="emi_green", palette=_MKU_T3_PALETTE,
    )
    t3.add_compression_latch_handle(
        b, center=(0.64, -0.452, 1.24), width=0.065, height=0.11, depth=0.022,
        housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    # Side cooling louver grille & bolted maintenance hatch on left flank + braided condenser loom on right
    t3.add_angled_louver_vent_grille(
        b, center=(-0.735, 0.02, 0.56), width=0.58, height=0.42, depth=0.032,
        blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.735, 0.02, 1.48), width=0.52, height=0.38, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, rot=(0.0, -math.pi * 0.5, 0.0),
        plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    # Lower dispensing chute + heavy tubular steel anti-theft crash bumper cage!
    b.chamfer_box((-0.18, -0.44, 0.44), (0.86, 0.12, 0.28), cut=0.018, mat="mk_steel_dark", bucket="mech")
    b.box((-0.18, -0.48, 0.46), (0.76, 0.02, 0.18), "mk_gunmetal", bucket="fine")
    for sx in (-0.76, 0.76):
        b.tube((sx, -0.52, 0.12), (sx, -0.52, 0.72), 0.022, "mk_hazard_yellow", segs=10)
    b.tube((-0.76, -0.52, 0.72), (0.76, -0.52, 0.72), 0.022, "mk_hazard_yellow", segs=10)
    b.tube((-0.76, -0.52, 0.24), (0.76, -0.52, 0.24), 0.022, "mk_hazard_yellow", segs=10)

    # Rooftop neon topper lightbox + exposed condenser pipe & braided power loom on right flank (strictly inside X<=0.815!)
    b.chamfer_box((0.0, -0.02, 2.24), (1.50, 0.88, 0.22), cut=0.025, mat="mk_gunmetal", bucket="plate")
    b.atlas_quad((0.0, -0.472, 2.24), 1.32, 0.16, atlas="signage", region="hydro_dome_a", facing="-Y")
    b.tube((-0.74, -0.48, 2.34), (0.74, -0.48, 2.34), 0.015, "mku_neon_magenta_red", segs=10)
    b.tube((-0.74, -0.48, 2.13), (0.74, -0.48, 2.13), 0.015, "mku_neon_cyan", segs=10)
    b.tube((0.78, 0.08, 0.34), (0.78, 0.08, 1.92), 0.035, "mku_oxidized_copper", segs=12)
    t3.add_braided_hose_loom(
        b, p0=(0.74, 0.26, 0.36), p1=(0.77, 0.34, 0.72), p2=(0.76, 0.32, 1.18), p3=(0.74, 0.22, 1.62),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_industrial_air_scrubber_3m(b: UnderworldMicroBuilder) -> None:
    """15. Heavy 3m subterranean air-scrubber skid w/ twin cyclone drums, louver HEPA bank, blower & stack light."""
    # Heavy welded I-beam forklift skid base grounded flush at Z=0.0 w/ corner tie-downs (3.0 x 1.78 x 0.20m)
    for sy in (-0.72, 0.72):
        b.ibeam((-1.48, sy, 0.10), (1.48, sy, 0.10), depth=0.18, flange_w=0.16, web_t=0.028, flange_t=0.028, mat="mk_steel_frame", roll_deg=90.0)
        for px in (-1.30, 0.0, 1.30):
            b.chamfer_box((px, sy, 0.012), (0.28, 0.20, 0.024), cut=0.005, mat="mk_steel_dark", bucket="heavy")
    for sx in (-1.34, -0.45, 0.45, 1.34):
        b.box((sx, 0.0, 0.10), (0.14, 1.56, 0.16), "mk_gunmetal", bucket="heavy")
    b.perforated_grate((0.0, 0.0, 0.20), 2.86, 1.54, thick=0.036, cell_x=0.16, cell_y=0.12, bar_t=0.016, mat="mk_grate", frame_mat="mk_gunmetal")
    for tx in (-1.32, 1.32):
        t3.add_tie_down_d_ring_recess(
            b, center=(tx, -0.72, 0.215), size=0.18, depth=0.032, ring_r=0.048,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            palette=_MKU_T3_PALETTE,
        )

    # Twin massive vertical cylindrical cyclone scrubber drums on left (X=-0.92 & -0.18) w/ Tier-3 handwheel valves
    for dx, dmat in ((-0.92, "mku_corrugated_rust"), (-0.18, "mku_scrap_metal")):
        b.cylinder((dx, 0.04, 1.24), 0.34, 1.98, dmat, segs=24, bucket="smooth")
        for rz in (0.48, 1.24, 1.98):
            b.ring((dx, 0.04, rz), 0.37, 0.32, 0.055, "mk_gunmetal", segs=24, bucket="mech")
        b.sphere((dx, 0.04, 2.23), (0.34, 0.34, 0.18), "mk_gunmetal", u_segs=22, v_segs=12)
        b.bolt_circle((dx, 0.04, 2.23), 0.30, 10, bolt_r=0.014, mat="mk_chrome")
        # Conical dust-hopper base & cleanout flange
        b.cylinder((dx, 0.04, 0.30), 0.14, 0.24, "mk_gunmetal", segs=18, bucket="mech", r_top=0.33)
        t3.add_rotary_handwheel_valve(
            b, center=(dx, -0.34, 0.64), radius=0.11, spokes=5, stem_h=0.088,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
            stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
        )

    # Right HEPA pleated intake cabinet w/ Tier-3 angled louver bank, centrifugal scroll blower & flanged exhaust arch!
    b.chamfer_box((0.82, 0.04, 1.12), (1.12, 1.24, 1.80), cut=0.04, mat="mku_scrap_metal", bucket="plate")
    t3.add_angled_louver_vent_grille(
        b, center=(0.82, -0.585, 1.14), width=0.90, height=1.18, depth=0.068,
        blade_count=10, angle_deg=26.0, frame_mat="gunmetal", blade_mat="frame",
        plenum_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.82, 0.665, 1.14), width=0.72, height=0.46, thick=0.014,
        cols=4, rows=2, bolt_r=0.008, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    # Centrifugal squirrel-cage blower fan scroll mounted on right flank
    b.cylinder((1.44, 0.08, 0.96), 0.34, 0.22, "mku_corrugated_rust", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.industrial_fan_shroud((1.56, 0.08, 0.96), radius=0.26, depth=0.10, n_blades=6, rot=(0.0, math.pi * 0.5, 0.0))
    # Overhead arched exhaust collector duct joining both cyclone drums to HEPA cabinet w/ flanged elbow!
    b.tube((-0.92, 0.04, 2.38), (-0.92, 0.04, 2.58), 0.14, "mku_oxidized_copper", segs=16)
    b.tube((-0.92, 0.04, 2.58), (0.82, 0.04, 2.58), 0.14, "mku_oxidized_copper", segs=16)
    b.tube((-0.18, 0.04, 2.38), (-0.18, 0.04, 2.58), 0.14, "mku_oxidized_copper", segs=16)
    b.tube((0.82, 0.04, 2.58), (0.82, 0.04, 2.02), 0.16, "mku_oxidized_copper", segs=16)
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(0.82, 0.04, 2.54), pipe_r=0.12, bend_r=0.16, angle_deg=90.0, bolt_count=8,
        rot=(0.0, math.pi, 0.0), pipe_mat="copper", flange_mat="gunmetal",
        gasket_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    for fx in (-0.55, 0.32):
        b.flange_joint((fx, 0.04, 2.58), (0.0, math.pi * 0.5, 0.0), 0.14, mat="mk_gunmetal", bolt_count=8)
    # Front warning plate + caged Fresnel amber stack strobe beacon
    b.chamfer_box((0.82, -0.61, 1.84), (0.82, 0.032, 0.18), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.82, -0.630, 1.84), 0.74, 0.14, atlas="signage", region="hazard_trim", facing="-Y")
    t3.add_fresnel_strobe_beacon(
        b, center=(1.24, -0.44, 2.02), radius=0.068, height=0.22, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_alley_steam_chimney_4m(b: UnderworldMicroBuilder) -> None:
    """16. Towering 4m industrial subterranean exhaust stack w/ bolted collars, cleanout hatch & turbine ventilator cowl."""
    # Octagonal stepped grimy concrete & steel anchor pedestal + Tier-3 machined anchor flange (Z=0..0.78)
    b.chamfer_box((0.0, 0.0, 0.18), (1.52, 1.52, 0.36), cut=0.34, mat="mku_grimy_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.54), (1.18, 1.18, 0.36), cut=0.26, mat="mk_gunmetal", bucket="heavy")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.72), outer_r=0.48, inner_r=0.39, height=0.082,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )

    # Tapered heavy riveted steel flue shaft (Z=0.72..3.66) + 4 bolted expansion rings + vertical rivet seams & strake!
    b.cylinder((0.0, 0.0, 2.18), 0.39, 2.94, "mku_corrugated_rust", segs=24, bucket="smooth", r_top=0.30)
    for rz, rr in ((1.14, 0.38), (1.88, 0.36), (2.62, 0.335), (3.36, 0.31)):
        b.ring((0.0, 0.0, rz), rr + 0.06, rr - 0.01, 0.06, "mk_gunmetal", segs=24, bucket="mech")
        b.bolt_circle((0.0, 0.0, rz + 0.032), rr + 0.032, 10, bolt_r=0.012, mat="mk_chrome")
    for seam_x in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, p0=(seam_x * 0.385, 0.0, 0.86), p1=(seam_x * 0.315, 0.0, 3.30),
            width=0.056, thick=0.010, pitch=0.18, rivet_r=0.006,
            up=(seam_x, 0.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    # Aerodynamic helical vortex-shedding strake ribbon wrapping the upper chimney!
    b.helical_coil((0.0, 0.0, 2.48), 0.345, 2.10, 1.75, 0.022, steps_per_turn=20, ring_segs=6, mat="mku_scrap_metal")

    # 4 heavy diagonal steel buttress guy-braces + bolted gusset brackets anchoring shaft to concrete base
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 0.64, sa * 0.64, 0.36), (ca * 0.36, sa * 0.36, 1.54), 0.065, 0.065, "mk_steel_frame", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(ca * 0.50, sa * 0.50, 0.44), length=0.22, height=0.24, thick=0.020, flange_w=0.054,
            lightening_holes=1, rot=(0.0, 0.0, a),
            mat="gunmetal", flange_mat="frame", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
    # Bolted cast-iron side ash/soot cleanout access hatch w/ Tier-3 knuckle hinges & compression dog latch!
    b.chamfer_box((0.0, -0.44, 1.18), (0.44, 0.14, 0.52), cut=0.024, mat="mk_gunmetal", bucket="plate")
    for hz in (1.02, 1.34):
        t3.add_hinge_knuckle_pin(
            b, center=(-0.22, -0.49, hz), length=0.095, leaf_w=0.036, leaf_t=0.008,
            knuckle_r=0.011, knuckles=3, mat="frame", pin_mat="chrome", dark_mat="dark",
            palette=_MKU_T3_PALETTE,
        )
    t3.add_compression_latch_handle(
        b, center=(0.15, -0.515, 1.18), width=0.088, height=0.12, depth=0.026,
        housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    b.cylinder((0.0, 0.0, 3.68), 0.28, 0.22, "mku_neon_amber", segs=20, bucket="raw")
    # Top slotted rotary turbine ventilator cowl, rain cap & caged Fresnel crown warning beacon (Z=3.58..4.20)!
    for vi in range(14):
        a = 2.0 * math.pi * vi / 14
        b.push_xform(Matrix.Translation(Vector((math.cos(a) * 0.33, math.sin(a) * 0.33, 3.74))) @ Matrix.Rotation(a + 0.45, 4, "Z"))
        b.box((0.0, 0.0, 0.0), (0.09, 0.018, 0.34), "mku_scrap_metal", bucket="fine")
        b.pop_xform()
    b.cylinder((0.0, 0.0, 4.02), 0.48, 0.16, "mku_corrugated_rust", segs=22, bucket="mech", r_top=0.14)
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 4.06), radius=0.052, height=0.14, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        palette=_MKU_T3_PALETTE,
    )


# ===========================================================================
# GROUP 3 — UNDERWORLD MARKET & CANTINA PROPS (Parts 17 - 24)
# ===========================================================================

def build_mku_blackmarket_stall_canopy_4m(b: UnderworldMicroBuilder) -> None:
    """17. Bustling 4m underworld black-market stall w/ corrugated/tarp canopy, salvage wares, pegboard & worklamps."""
    # Welded tubular steel scaffold posts, Tier-3 anchor flanges, gussets & tension struts (X=-1.92..+1.92, Z=0..2.92)
    for sx in (-1.90, 1.90):
        for sy, zh in ((-0.92, 2.52), (0.92, 2.86)):
            b.tube((sx, sy, 0.04), (sx, sy, zh), 0.036, "mk_steel_frame", segs=12)
            b.chamfer_box((sx, sy, 0.03), (0.20, 0.20, 0.06), cut=0.02, mat="mk_gunmetal", bucket="heavy")
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.06), outer_r=0.092, inner_r=0.042, height=0.044,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
                palette=_MKU_T3_PALETTE,
            )
        b.tube((sx, -0.92, 2.52), (sx, 0.92, 2.86), 0.032, "mk_gunmetal", segs=10)
        b.beam((sx, -0.88, 2.08), (sx, -0.20, 2.58), 0.035, 0.035, "mku_corrugated_rust", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.86, 2.66), length=0.20, height=0.20, thick=0.016, flange_w=0.046,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx, 0.90, 2.82), p_edge=(sx, -0.92, 2.52),
            strut_r=0.013, wire_r=0.004, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKU_T3_PALETTE,
        )
    for sy, zh in ((-0.92, 2.52), (0.0, 2.69), (0.92, 2.86)):
        b.tube((-1.90, sy, zh), (1.90, sy, zh), 0.032, "mk_gunmetal", segs=10)

    # Pitched patched roof: left half corrugated rusted iron + right half weathered sagging canvas tarp!
    pitch = math.atan2(0.34, 1.84)
    b.corrugated_sheet((-0.96, 0.0, 2.74), width=2.04, length=2.22, n_waves=11, amp=0.022, thick=0.010,
                       mat="mku_corrugated_rust", rot=(pitch, 0.0, 0.0))
    b.chamfer_box((0.98, 0.0, 2.75), (2.02, 2.20, 0.032), cut=0.012, mat="mku_tarp_canvas", bucket="plate", rot=(pitch, 0.0, 0.0))
    # Hanging scalloped front canvas valance awning flap + twin warm hanging worklamps
    b.box((0.0, -1.06, 2.38), (3.88, 0.026, 0.24), "mku_tarp_teal", bucket="fine")
    for lx in (-1.05, 0.0, 1.05):
        b.tube((lx, -0.64, 2.54), (lx, -0.64, 2.26), 0.010, "mku_rubber_hose", segs=8)
        b.cylinder((lx, -0.64, 2.22), 0.12, 0.09, "mku_corrugated_rust", segs=14, bucket="mech", r_top=0.036)
        b.sphere((lx, -0.64, 2.16), 0.048, "mku_neon_amber", u_segs=10, v_segs=8)

    # Reclaimed timber & corrugated-steel market counter (Y=-0.46, Z=0..0.94) + Tier-3 ribbed counter front & NEMA box!
    b.chamfer_box((0.0, -0.42, 0.44), (3.64, 0.78, 0.88), cut=0.025, mat="mku_corrugated_rust", bucket="plate")
    for cx in (-1.18, 0.0, 1.18):
        t3.add_corrugated_ribbed_sheet_panel(
            b, center=(cx, -0.815, 0.44), width=1.08, height=0.72, depth=0.024, ribs=7,
            sheet_mat="hull", frame_mat="gunmetal", rivet_mat="chrome", palette=_MKU_T3_PALETTE,
        )
    b.chamfer_box((0.0, -0.44, 0.92), (3.76, 0.92, 0.075), cut=0.018, mat="mku_reclaimed_wood", bucket="plate")
    b.chamfer_box((0.0, 0.88, 1.38), (3.68, 0.08, 2.24), cut=0.02, mat="mku_scrap_metal", bucket="plate")
    t3.add_cable_gland_junction_box(
        b, center=(-1.56, 0.82, 0.72), width=0.22, height=0.24, depth=0.078,
        glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    t3.add_braided_hose_loom(
        b, p0=(-1.56, 0.80, 0.84), p1=(-1.72, 0.62, 1.48), p2=(-1.64, 0.12, 2.18), p3=(-1.05, -0.64, 2.52),
        radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    # Hanging tools / salvaged gear racks on rear pegboard + backlit trade manifest screen!
    for shelf_z in (1.28, 1.82):
        b.box((0.0, 0.68, shelf_z), (3.44, 0.34, 0.04), "mku_reclaimed_wood", bucket="mech")
        for bi in range(6):
            bx = -1.42 + bi * 0.56
            b.chamfer_box((bx, 0.68, shelf_z + 0.14), (0.34, 0.24, 0.24), cut=0.018,
                          mat="mk_gunmetal" if bi % 2 == 0 else "mku_crate_plastic_blue", bucket="mech")
    # Countertop black-market wares: salvage crates, coiled copper wire, fuel cells, Tier-3 recessed trade MFD!
    b.milk_crate((-1.34, -0.42, 1.12), sx=0.44, sy=0.36, sz=0.30, mat="mku_crate_plastic_orange", rot=(0.0, 0.0, 0.18))
    b.helical_coil((-0.62, -0.44, 1.06), 0.14, 0.18, 4.0, 0.016, mat="mku_oxidized_copper")
    for ci in range(3):
        b.cylinder((0.88 + ci * 0.18, -0.42, 1.14), 0.058, 0.34, "mk_armor_hull", segs=14, bucket="smooth")
        b.cylinder((0.88 + ci * 0.18, -0.42, 1.24), 0.062, 0.04, "mku_neon_cyan", segs=14, bucket="raw")
    # Angled countertop Tier-3 recessed holo-trade MFD backed solidly by steel stand
    b.chamfer_box((0.12, -0.36, 1.16), (0.58, 0.06, 0.40), cut=0.015, mat="mk_gunmetal", bucket="mech", rot=(math.radians(-18.0), 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.12, -0.40, 1.16), width=0.52, height=0.34, depth=0.034,
        tile="cargo_manifest", hood_depth=0.020, rot=(math.radians(-18.0), 0.0, 0.0),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="chrome",
        led_mat="emi_cyan", palette=_MKU_T3_PALETTE,
    )
    # Neon signage strip hanging along canopy fascia
    b.tube((-1.65, -1.08, 2.52), (1.65, -1.08, 2.52), 0.016, "mku_neon_magenta_red", segs=10)


def build_mku_noodle_bar_counter_4m(b: UnderworldMicroBuilder) -> None:
    """18. Tier-3 AAA Rain-alley noodle bar counter w/ 4 tufted stools, corrugated apron, opaque condiment flasks, noren & caged lanterns (SmartObject parity, ZERO glass)."""
    # Ground platform step + corrugated front counter body w/ Tier-3 ribbed armor panels + lacquered timber bar top!
    b.chamfer_box((0.0, 0.06, 0.04), (4.00, 1.88, 0.08), cut=0.025, mat="mku_grimy_concrete", bucket="heavy")
    b.chamfer_box((0.0, -0.04, 0.50), (3.80, 0.68, 0.88), cut=0.022, mat="mku_corrugated_rust", bucket="plate")
    for cx in (-1.22, 0.0, 1.22):
        t3.add_corrugated_ribbed_sheet_panel(
            b, center=(cx, -0.385, 0.52), width=1.10, height=0.68, depth=0.022, ribs=7,
            sheet_mat="hull", frame_mat="gunmetal", rivet_mat="chrome", palette=_MKU_T3_PALETTE,
        )
    b.chamfer_box((0.0, -0.10, 0.98), (3.92, 0.88, 0.08), cut=0.020, mat="mku_reclaimed_wood", bucket="plate")
    # Brass footrest rail along front of counter + 4 bolted swivel diner stools w/ Tier-3 tufted seats & anchor flanges!
    b.tube((-1.82, -0.46, 0.24), (1.82, -0.46, 0.24), 0.020, "mku_aged_brass", segs=12)
    for sx in (-1.35, -0.45, 0.45, 1.35):
        t3.add_machined_anchor_flange(
            b, center=(sx, -0.78, 0.08), outer_r=0.16, inner_r=0.048, height=0.040,
            bolt_count=6, gusset_count=0, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.cylinder((sx, -0.78, 0.38), 0.036, 0.58, "mk_chrome", segs=12, bucket="smooth")
        b.ring((sx, -0.78, 0.26), 0.14, 0.125, 0.016, "mku_aged_brass", segs=14, bucket="fine")
        t3.add_tufted_bolster_cushion(
            b, center=(sx, -0.78, 0.70), width=0.36, depth=0.36, thick=0.088, bolster_h=0.010,
            tufts_x=2, tufts_y=2, cushion_mat="accent_red", welt_mat="dark", button_mat="brass",
            palette=_MKU_T3_PALETTE,
        )

    # Back cooking counter with recessed stainless broth boiler vats, warm glowing stove coils & NEMA junction box!
    b.chamfer_box((0.0, 0.68, 0.48), (3.76, 0.56, 0.84), cut=0.02, mat="mk_armor_hull", bucket="plate")
    t3.add_recessed_hex_bolt_plate(
        b, center=(1.08, 0.398, 0.52), width=0.56, height=0.38, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
    )
    t3.add_cable_gland_junction_box(
        b, center=(-1.54, 0.66, 1.44), width=0.20, height=0.22, depth=0.072,
        glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    for vx in (-0.82, -0.24):
        b.cylinder((vx, 0.66, 0.96), 0.22, 0.24, "mk_chrome", segs=18, bucket="smooth")
        b.ring((vx, 0.66, 1.08), 0.23, 0.19, 0.028, "mk_gunmetal", segs=18, bucket="fine")
        b.cylinder((vx, 0.66, 1.04), 0.18, 0.02, "mku_neon_amber", segs=16, bucket="raw")
    # Stacked ceramic ramen bowls & opaque copper/brass condiment flasks along bar top (ZERO glass!)
    for idx_b, bx in enumerate((-1.32, -0.52, 0.38, 1.18)):
        b.lathe([(0.05, 0.0), (0.09, 0.03), (0.11, 0.09), (0.098, 0.09), (0.05, 0.02)],
                center=(bx, -0.18, 1.02), segs=14, mat="mk_interior_wall", bucket="smooth", closed=False)
        flask_mat = "mku_oxidized_copper" if idx_b % 2 == 0 else "mku_aged_brass"
        b.bottle((bx + 0.18, -0.06, 1.02), height=0.16, radius=0.024, body_mat=flask_mat, cap_mat="mk_accent_red")

    # Overhead pitched timber-and-corrugated canopy frame supported on 4 corner steel posts w/ anchor flanges & tension struts!
    for sx in (-1.86, 1.86):
        for sy in (-0.42, 0.86):
            b.tube((sx, sy, 0.08), (sx, sy, 2.52), 0.036, "mk_gunmetal", segs=12)
            t3.add_machined_anchor_flange(
                b, center=(sx, sy, 0.08), outer_r=0.086, inner_r=0.042, height=0.042,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
                palette=_MKU_T3_PALETTE,
            )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx, 0.84, 2.48), p_edge=(sx, -0.42, 2.46),
            strut_r=0.012, wire_r=0.004, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKU_T3_PALETTE,
        )
    b.corrugated_sheet((0.0, 0.20, 2.56), width=4.04, length=1.62, n_waves=18, amp=0.020, thick=0.010,
                       mat="mku_corrugated_rust", rot=(math.radians(8.0), 0.0, 0.0))
    # 5 hanging teal fabric noren split-curtains draped across the front eave + 3 glowing warm caged lanterns!
    b.tube((-1.88, -0.44, 2.38), (1.88, -0.44, 2.38), 0.016, "mku_aged_brass", segs=10)
    for ni in range(5):
        nx = -1.44 + ni * 0.72
        b.chamfer_box((nx, -0.44, 2.16), (0.64, 0.018, 0.42), cut=0.006, mat="mku_tarp_teal", bucket="fine")
    for lx in (-1.12, 0.0, 1.12):
        t3.add_fresnel_strobe_beacon(
            b, center=(lx, -0.62, 2.35), radius=0.105, height=0.30, guard_posts=4,
            rot=(math.pi, 0.0, 0.0), base_mat="gunmetal", cage_mat="dark",
            reflector_mat="brass", emitter_mat="emi_amber", palette=_MKU_T3_PALETTE,
        )
    # Overhead glowing neon bar & solid-backed menu plate
    b.tube((-1.78, -0.58, 2.50), (1.78, -0.58, 2.50), 0.016, "mku_neon_magenta_red", segs=10)
    b.chamfer_box((0.92, 0.86, 1.62), (1.18, 0.04, 0.56), cut=0.012, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((0.92, 0.834, 1.62), 1.08, 0.48, atlas="signage", region="sector_07_transit", facing="-Y")


def build_mku_metal_milk_crate_stack_1m(b: UnderworldMicroBuilder) -> None:
    """19. Tier-3 AAA Cluttered utility crate stack w/ alloy flasks, power cells, mechanics chest & salvage valve (SmartObject parity 1.14x0.90x1.11m, ZERO glass)."""
    # Bottom row: 3 crates (blue, orange, rusty steel) slightly staggered organically (Z=0.0..0.32)
    b.milk_crate((-0.26, 0.08, 0.16), sx=0.46, sy=0.38, sz=0.32, mat="mku_crate_plastic_blue", rot=(0.0, 0.0, 0.08))
    b.milk_crate((0.26, 0.12, 0.16), sx=0.46, sy=0.38, sz=0.32, mat="mku_crate_plastic_orange", rot=(0.0, 0.0, -0.12))
    b.milk_crate((0.08, -0.32, 0.16), sx=0.46, sy=0.38, sz=0.32, mat="mku_scrap_metal", rot=(0.0, 0.0, 0.24))
    # Second & third tiers: 2 crates stacked asymmetrically w/ bolted steel corner reinforcements & ID tag plates!
    b.milk_crate((-0.24, 0.09, 0.48), sx=0.46, sy=0.38, sz=0.32, mat="mku_crate_plastic_orange", rot=(0.0, 0.0, -0.06))
    b.milk_crate((-0.22, 0.10, 0.80), sx=0.46, sy=0.38, sz=0.32, mat="mku_crate_plastic_blue", rot=(0.0, 0.0, 0.14))
    # Bolted steel stencil ID plates & aerospace rivet straps reinforcing the crates (strictly inside existing XY bounds!)
    for cx, cy, cz, yaw, pm in (
        (-0.26, -0.112, 0.16, 0.08, "gunmetal"),
        (-0.24, -0.102, 0.48, -0.06, "hazard"),
        (-0.22, -0.092, 0.80, 0.14, "gunmetal"),
        (0.26, -0.072, 0.16, -0.12, "dark"),
    ):
        t3.add_recessed_hex_bolt_plate(
            b, center=(cx, cy, cz), width=0.20, height=0.11, thick=0.010,
            cols=2, rows=2, bolt_r=0.0055, rot=(math.pi * 0.5, 0.0, yaw),
            plate_mat=pm, bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
    # Riveted scrap-steel armor reinforcement straps wrapping the front steel crate (0.08, -0.32)
    b.push_xform(Matrix.Translation(Vector((0.08, -0.32, 0.16))) @ Matrix.Rotation(0.24, 4, "Z"))
    for sy_s, ny in ((-0.192, -1.0), (0.192, 1.0)):
        t3.add_rivet_seam_strip(
            b, p0=(-0.21, sy_s, 0.11), p1=(0.21, sy_s, 0.11),
            width=0.036, thick=0.007, pitch=0.075, rivet_r=0.0045,
            up=(0.0, ny, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        t3.add_rivet_seam_strip(
            b, p0=(-0.21, sy_s, -0.11), p1=(0.21, sy_s, -0.11),
            width=0.036, thick=0.007, pitch=0.075, rivet_r=0.0045,
            up=(0.0, ny, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    b.pop_xform()

    # 4 OPAQUE salvaged anodized-copper / brass / ceramic coolant flasks packed inside front metal crate (ZERO mku_dirty_glass!)
    flask_mats = ("mku_oxidized_copper", "mk_ceramic_tile", "mku_aged_brass", "mku_oxidized_copper")
    for bi in range(4):
        bx = -0.02 + (bi % 2) * 0.14
        by = -0.38 + (bi // 2) * 0.12
        b.bottle((bx, by, 0.04), height=0.28, radius=0.034, body_mat=flask_mats[bi], cap_mat="mk_accent_red")
        b.ring((bx, by, 0.14), 0.038, 0.033, 0.014, "mk_gunmetal", segs=12, bucket="fine")
        b.ring((bx, by, 0.21), 0.038, 0.033, 0.014, "mk_gunmetal", segs=12, bucket="fine")

    # 3 detailed ribbed glowing fuel/power cells in top crate (kept strictly <= Z=1.102 for SmartObject parity!)
    for ci in range(3):
        px = -0.34 + ci * 0.12
        b.push_xform(Matrix.Translation(Vector((px, 0.10, 0.94))) @ Euler((0.12, 0.07 * ci, 0.0), "XYZ").to_matrix().to_4x4())
        b.cylinder((0.0, 0.0, 0.0), 0.044, 0.24, "mk_armor_hull", segs=16, bucket="smooth")
        for rz in (-0.06, 0.0, 0.06):
            b.ring((0.0, 0.0, rz), 0.048, 0.042, 0.014, "mk_gunmetal", segs=16, bucket="fine")
        b.cylinder((0.0, 0.0, 0.088), 0.047, 0.034, "mku_neon_cyan", segs=16, bucket="raw")
        b.cylinder((0.0, 0.0, 0.122), 0.032, 0.022, "mku_aged_brass", segs=6, bucket="fine")
        b.pop_xform()

    # Coiled heavy hydraulic hose + salvaged rotary handwheel valve & louver filter tucked into right orange crate!
    b.helical_coil((0.26, 0.12, 0.42), 0.14, 0.14, 3.5, 0.018, mat="mku_rubber_hose")
    t3.add_braided_hose_loom(
        b, p0=(-0.06, 0.12, 0.62), p1=(0.06, 0.02, 0.56), p2=(0.14, 0.02, 0.46), p3=(0.24, 0.08, 0.42),
        radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(0.26, 0.12, 0.42), radius=0.095, spokes=5, stem_h=0.075,
        rot=(0.32, -0.25, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
    )
    t3.add_angled_louver_vent_grille(
        b, center=(0.26, -0.04, 0.34), width=0.26, height=0.14, depth=0.032,
        blade_count=5, angle_deg=24.0, rot=(-0.45, 0.0, -0.12),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )

    # Upgraded leaning galvanized mechanics tool-chest next to stack w/ knuckle hinges, compression latch & bolted corners!
    b.push_xform(Matrix.Translation(Vector((-0.44, -0.32, 0.0))) @ Matrix.Rotation(-0.36, 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.125), (0.34, 0.22, 0.25), cut=0.016, mat="mku_corrugated_rust", bucket="mech")
    b.chamfer_box((0.0, 0.0, 0.235), (0.352, 0.232, 0.042), cut=0.012, mat="mk_gunmetal", bucket="mech")
    # Tubular chrome carry handle + bolted mounting ears
    b.tube((-0.09, 0.0, 0.285), (0.09, 0.0, 0.285), 0.012, "mk_chrome", segs=10)
    for hx in (-0.09, 0.09):
        b.tube((hx, 0.0, 0.255), (hx, 0.0, 0.285), 0.010, "mk_gunmetal", segs=8)
    # Front flush compression clasp + rear twin knuckle hinges + bolted corner guards
    t3.add_compression_latch_handle(
        b, center=(0.0, -0.114, 0.19), width=0.082, height=0.092, depth=0.022,
        housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    for hx in (-0.11, 0.11):
        t3.add_hinge_knuckle_pin(
            b, center=(hx, 0.116, 0.22), length=0.072, leaf_w=0.032, leaf_t=0.008,
            knuckle_r=0.009, knuckles=3, rot=(0.0, math.pi * 0.5, math.pi),
            mat="gunmetal", pin_mat="chrome", dark_mat="dark", palette=_MKU_T3_PALETTE,
        )
    for sx_c in (-0.172, 0.172):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx_c, 0.0, 0.125), width=0.14, height=0.14, thick=0.008,
            cols=2, rows=2, bolt_r=0.005, rot=(0.0, math.pi * 0.5 if sx_c > 0 else -math.pi * 0.5, 0.0),
            plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
    b.pop_xform()


def build_mku_hanging_cage_floodlight_2m(b: UnderworldMicroBuilder) -> None:
    """20. Twin 2m industrial ceiling-mounted wire-caged alley floodlights on Unistrut rail w/ junction box & conduit."""
    # Overhead 2m slotted Unistrut ceiling mounting rail (Z=1.22..1.32) w/ bolted end plates & Tier-3 NEMA junction box
    b.c_channel((-0.98, 0.0, 1.24), (0.98, 0.0, 1.24), depth=0.10, flange_w=0.09, thick=0.018, mat="mk_steel_frame", roll_deg=90.0)
    for sx in (-0.86, 0.86):
        b.chamfer_box((sx, 0.0, 1.31), (0.22, 0.22, 0.045), cut=0.02, mat="mk_gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.0, 1.285), width=0.18, height=0.18, thick=0.010,
            cols=2, rows=2, bolt_r=0.006, rot=(math.pi, 0.0, 0.0),
            plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.0, 1.18), width=0.28, height=0.18, depth=0.20,
        glands_bottom=2, glands_side=2, box_mat="hull", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )

    # Twin heavy ribbed cast-aluminum floodlight housings hanging on threaded drop-rods & swivel U-yokes!
    for sx, yaw in ((-0.54, 0.12), (0.54, -0.12)):
        b.tube((sx, 0.0, 1.22), (sx, 0.0, 0.88), 0.018, "mk_chrome", segs=10)
        b.push_xform(Matrix.Translation(Vector((sx, 0.0, 0.62))) @ Euler((math.radians(24.0), 0.0, yaw), "XYZ").to_matrix().to_4x4())
        # Swivel clevis U-yoke + thumb-lock bolts
        b.box((0.0, 0.0, 0.24), (0.52, 0.045, 0.04), "mk_gunmetal", bucket="mech")
        for ux in (-0.25, 0.25):
            b.box((ux, 0.0, 0.11), (0.036, 0.045, 0.26), "mk_gunmetal", bucket="mech")
            b.cylinder((ux * 1.12, 0.0, 0.0), 0.028, 0.04, "mk_chrome", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Ribbed heat-sink floodlight body + Tier-3 cooling fin block + warm glowing diffuser lens
        b.chamfer_box((0.0, 0.06, 0.0), (0.44, 0.22, 0.30), cut=0.028, mat="mku_scrap_metal", bucket="plate")
        t3.add_cooling_fin_heatsink_block(
            b, center=(0.0, 0.19, 0.0), width=0.38, depth=0.055, height=0.24,
            fin_count=9, rot=(0.0, 0.0, math.pi),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        b.box((0.0, -0.055, 0.0), (0.36, 0.022, 0.22), "mku_neon_amber", bucket="raw")
        # Protective 3D wire guard cage across lamp face (-Y)
        for wz in (-0.09, -0.03, 0.03, 0.09):
            b.tube((-0.20, -0.095, wz), (0.20, -0.095, wz), 0.006, "mk_chrome", segs=6)
        for wx in (-0.16, -0.08, 0.0, 0.08, 0.16):
            b.tube((wx, -0.095, -0.12), (wx, -0.095, 0.12), 0.006, "mk_chrome", segs=6)
        b.pop_xform()
        # Braided power conduit loom looping from central junction box down to each floodlight!
        t3.add_braided_hose_loom(
            b, p0=(sx * 0.22, 0.04, 1.14), p1=(sx * 0.52, 0.14, 0.96), p2=(sx * 0.78, 0.16, 0.88), p3=(sx, 0.10, 0.72),
            radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKU_T3_PALETTE,
        )


def build_mku_security_camera_turret_1m(b: UnderworldMicroBuilder) -> None:
    """21. Tier-3 AAA Alley surveillance pan-tilt security camera turret w/ baffled optical sensor (ZERO glass!), NEMA box, heatsink & whip antennas."""
    # Wall/pedestal mount steel anchor plate, Tier-3 anchor flange & NEMA junction box (Z=0..1.18)
    b.chamfer_box((0.0, 0.28, 0.045), (0.44, 0.44, 0.09), cut=0.04, mat="mk_gunmetal", bucket="heavy")
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.28, 0.09), outer_r=0.165, inner_r=0.095, height=0.056,
        bolt_count=6, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    b.chamfer_box((0.0, 0.28, 0.48), (0.22, 0.22, 0.80), cut=0.025, mat="mku_scrap_metal", bucket="plate")
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.16, 0.46), width=0.18, height=0.22, depth=0.072,
        glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_cyan", palette=_MKU_T3_PALETTE,
    )
    # Sweeping heavy gooseneck conduit boom projecting forward (-Y)
    b.bezier_hose((0.0, 0.26, 0.84), (0.0, 0.16, 1.18), (0.0, -0.18, 1.18), (0.0, -0.26, 0.94),
                  radius=0.042, segs=16, ring_segs=12, mat="mk_gunmetal", clamp_mat="mku_corrugated_rust", n_clamps=2)
    # Dual-axis armored pan-tilt gimbal yoke + servo drums
    b.cylinder((0.0, -0.26, 0.88), 0.088, 0.12, "mku_corrugated_rust", segs=16, bucket="mech")
    b.clevis_yoke((0.0, -0.26, 0.82), rot=(math.pi, 0.0, 0.0), width=0.28, depth=0.22, pin_r=0.026, mat="mk_gunmetal")

    # Armored weatherproof camera body pitched downward 18 deg
    b.push_xform(Matrix.Translation(Vector((0.0, -0.28, 0.62))) @ Matrix.Rotation(math.radians(-18.0), 4, "X"))
    b.chamfer_box((0.0, 0.04, 0.0), (0.24, 0.44, 0.22), cut=0.028, mat="mku_scrap_metal", bucket="plate")
    t3.add_cooling_fin_heatsink_block(
        b, center=(-0.135, 0.06, 0.0), width=0.24, depth=0.036, height=0.14,
        fin_count=7, rot=(0.0, 0.0, -math.pi * 0.5),
        fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    # Overhanging sun/rain hood visor shielding opaque baffled multi-element optical turret lens (ZERO glass!)
    b.chamfer_box((0.0, -0.14, 0.105), (0.26, 0.34, 0.028), cut=0.010, mat="mku_corrugated_rust", bucket="mech")
    b.cylinder((0.0, -0.20, 0.0), 0.072, 0.12, "mk_gunmetal", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, -0.255, 0.0), radius=0.064, height=0.046,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", baffle_mat="dark",
        ring_mat="chrome", emitter_mat="emi_red", palette=_MKU_T3_PALETTE,
    )
    # Side thermal laser rangefinder pod + glowing cyan status LED + rear whip telemetry antennas!
    b.cylinder((0.14, -0.06, -0.02), 0.036, 0.24, "mk_steel_dark", segs=12, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.14, -0.185, -0.02), 0.024, 0.014, "mku_neon_cyan", segs=12, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    for ax in (-0.08, 0.08):
        b.tube((ax, 0.22, 0.08), (ax * 1.4, 0.30, 0.46), 0.008, "mk_chrome", segs=8)
    # Protective wire hail-guard hoops around lens nose
    for hx in (-0.11, 0.11):
        b.tube((hx, -0.24, -0.09), (hx, -0.24, 0.09), 0.007, "mk_chrome", segs=6)
    b.tube((-0.11, -0.24, -0.09), (0.11, -0.24, -0.09), 0.007, "mk_chrome", segs=6)
    b.pop_xform()
    # Armored braided data umbilical loom looping from turret back to riser box
    t3.add_braided_hose_loom(
        b, p0=(0.0, -0.04, 0.64), p1=(0.12, 0.06, 0.46), p2=(0.14, 0.18, 0.44), p3=(0.06, 0.22, 0.56),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_salvaged_generator_skid_3m(b: UnderworldMicroBuilder) -> None:
    """22. Patched-up 3m portable underworld generator skid w/ tubular roll-cage, finned engine block, muffler & cables."""
    # Heavy welded forklift steel skid base grounded flush at Z=0.0 + tie-down D-rings + protective roll-cage!
    for sy in (-0.64, 0.64):
        b.ibeam((-1.44, sy, 0.09), (1.44, sy, 0.09), depth=0.16, flange_w=0.14, web_t=0.024, flange_t=0.024, mat="mk_gunmetal", roll_deg=90.0)
        for px in (-1.28, 0.0, 1.28):
            b.chamfer_box((px, sy, 0.012), (0.26, 0.18, 0.024), cut=0.005, mat="mk_steel_dark", bucket="heavy")
        b.tube((-1.40, sy, 0.16), (-1.40, sy, 1.48), 0.036, "mk_hazard_yellow", segs=12)
        b.tube((1.40, sy, 0.16), (1.40, sy, 1.48), 0.036, "mk_hazard_yellow", segs=12)
        b.tube((-1.40, sy, 1.48), (1.40, sy, 1.48), 0.036, "mk_hazard_yellow", segs=12)
    for sx in (-1.40, 0.0, 1.40):
        b.tube((sx, -0.64, 1.48), (sx, 0.64, 1.48), 0.034, "mk_hazard_yellow", segs=12)
    b.box((0.0, 0.0, 0.18), (2.82, 1.32, 0.06), "mku_scrap_metal", bucket="plate")
    for tx in (-1.26, 1.26):
        t3.add_tie_down_d_ring_recess(
            b, center=(tx, -0.54, 0.21), size=0.18, depth=0.032, ring_r=0.048,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            palette=_MKU_T3_PALETTE,
        )

    # Massive horizontal ribbed dynamo cylinder & fuel tank on left + Tier-3 finned V-core heatsink block on right!
    b.cylinder((-0.62, 0.04, 0.78), 0.44, 1.24, "mku_corrugated_rust", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (-1.08, -0.62, -0.16):
        b.ring((rx, 0.04, 0.78), 0.48, 0.42, 0.055, "mk_gunmetal", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    # Finned V-bank heat exchanger block + Tier-3 cooling fin array + glowing thermal core ribs
    b.chamfer_box((0.52, 0.04, 0.76), (0.86, 0.82, 0.84), cut=0.04, mat="mk_gunmetal", bucket="plate")
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.52, 0.04, 1.24), width=0.76, depth=0.72, height=0.16,
        fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0),
        fin_mat="hull", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    b.box((0.52, -0.38, 0.76), (0.64, 0.03, 0.12), "mku_neon_amber", bucket="raw")

    # Vertical exhaust silencer muffler stack with angled rain flapper cap rising above roll-cage (Z=1.18..1.92)!
    b.cylinder((0.88, 0.34, 1.46), 0.12, 0.56, "mku_corrugated_rust", segs=18, bucket="smooth")
    b.tube((0.88, 0.34, 1.72), (0.88, 0.34, 1.94), 0.062, "mk_gunmetal", segs=14)
    b.cylinder((0.88, 0.34, 1.96), 0.082, 0.018, "mk_chrome", segs=14, bucket="fine", rot=(0.35, 0.0, 0.0))

    # Front control & breaker console (X=+1.22) w/ Tier-3 recessed MFD, toggle breaker bank, valve & braided jumper loom!
    b.chamfer_box((1.22, -0.02, 0.82), (0.32, 0.86, 0.92), cut=0.022, mat="mku_scrap_metal", bucket="plate")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.385, -0.02, 1.00), width=0.58, height=0.38, depth=0.036,
        tile="power_grid", hood_depth=0.024, rot=(0.0, 0.0, math.pi * 0.5),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="chrome",
        led_mat="emi_green", palette=_MKU_T3_PALETTE,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(1.385, 0.24, 0.62), width=0.26, height=0.24, depth=0.038,
        cols=4, rows=2, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    b.pressure_gauge((1.385, -0.24, 0.62), rot=(0.0, math.pi * 0.5, 0.0), radius=0.055, glow_mat="mk_emissive_amber")
    b.pressure_gauge((1.385, -0.06, 0.62), rot=(0.0, math.pi * 0.5, 0.0), radius=0.055, glow_mat="mku_neon_green")
    t3.add_rotary_handwheel_valve(
        b, center=(-0.62, -0.44, 0.78), radius=0.11, spokes=5, stem_h=0.088,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass", palette=_MKU_T3_PALETTE,
    )
    # Heavy coiled orange power feeder cable hung over front side bracket + braided hose loom!
    b.helical_coil((-0.82, -0.68, 0.86), 0.18, 0.14, 3.5, 0.022, mat="mku_crate_plastic_orange", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        b, p0=(-0.82, -0.56, 0.86), p1=(-0.42, -0.78, 0.42), p2=(0.14, -0.76, 0.38), p3=(0.64, -0.44, 0.52),
        radius=0.020, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        palette=_MKU_T3_PALETTE,
    )


def build_mku_corrugated_alley_awning_4m(b: UnderworldMicroBuilder) -> None:
    """23. Tier-3 AAA Cantilevered 4m weathered corrugated-iron rain awning w/ bolted gusset trusses, tension struts, elbow downspout & conduit."""
    # Back steel mounting ledger posts (Y=+0.74, Z=0.0..2.84) w/ heavy machined deck anchor flanges & wall splice plates!
    for sx in (-1.86, 0.0, 1.86):
        b.ibeam((sx, 0.74, 0.04), (sx, 0.74, 2.84), depth=0.14, flange_w=0.12, web_t=0.022, flange_t=0.022, mat="mk_steel_frame")
        b.chamfer_box((sx, 0.74, 0.025), (0.28, 0.28, 0.05), cut=0.020, mat="mk_gunmetal", bucket="heavy")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.74, 0.048), outer_r=0.125, inner_r=0.068, height=0.056,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        # Wall-mount bolted hex splice plates along rear face of each ledger post
        for pz in (0.92, 1.98, 2.66):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, 0.812, pz), width=0.18, height=0.22, thick=0.014,
                cols=2, rows=2, bolt_r=0.008, rot=(-math.pi * 0.5, 0.0, 0.0),
                plate_mat="frame", bolt_mat="chrome", recess_mat="dark", palette=_MKU_T3_PALETTE,
            )
        # Cantilevered sloped roof rafter, compression strut & bolted structural gusset brackets at both joints!
        b.beam((sx, 0.72, 2.74), (sx, -0.78, 2.34), 0.065, 0.075, "mk_gunmetal", bucket="mech")
        b.beam((sx, 0.70, 1.98), (sx, -0.42, 2.42), 0.048, 0.048, "mku_corrugated_rust", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.67, 2.42), length=0.30, height=0.28, thick=0.022, flange_w=0.068,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.67, 1.84), length=0.22, height=0.22, thick=0.018, flange_w=0.058,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="frame", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
        )
        # Overhead diagonal tension strut w/ stainless turnbuckle & brass awning grommet anchoring leading edge!
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx, 0.68, 2.82), p_edge=(sx, -0.78, 2.38),
            strut_r=0.016, wire_r=0.005, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKU_T3_PALETTE,
        )
    # Longitudinal purlin stringers spanning 4.0m w/ bolted rivet seam fascia
    for py, pz in ((-0.72, 2.35), (0.0, 2.54), (0.68, 2.72)):
        b.chamfer_box((0.0, py, pz), (3.96, 0.058, 0.062), cut=0.006, mat="mk_gunmetal", bucket="mech")

    # Sculpted 3D sinusoidal corrugated iron canopy roof (20 full waves across 4.0m) + riveted salvage patch straps!
    pitch = math.atan2(0.40, 1.50)
    b.corrugated_sheet((0.0, -0.02, 2.59), width=4.04, length=1.66, n_waves=20, amp=0.024, thick=0.010,
                       mat="mku_corrugated_rust", rot=(pitch, 0.0, 0.0))
    for rx_p in (-1.05, 0.92):
        t3.add_rivet_seam_strip(
            b, p0=(rx_p, 0.66, 2.79), p1=(rx_p, -0.76, 2.41),
            width=0.068, thick=0.010, pitch=0.14, rivet_r=0.006,
            up=(0.0, 0.0, 1.0), strip_mat="hull", groove_mat="dark", rivet_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    # Twin salvage corrugated rain-baffle side valence skirts tucked under left & right outer rafters (X=±1.94)
    for side_x in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(
            b, center=(side_x * 1.94, -0.10, 2.30), width=1.18, height=0.28, depth=0.026, ribs=7,
            rot=(pitch, 0.0, side_x * math.pi * 0.5), sheet_mat="hull", frame_mat="gunmetal",
            rivet_mat="chrome", palette=_MKU_T3_PALETTE,
        )

    # Front rolled steel rain gutter trough along leading edge (-Y = -0.86) w/ 7 bolted hanger brackets & flanged copper downspout!
    b.box((0.0, -0.84, 2.30), (4.06, 0.12, 0.03), "mk_gunmetal", bucket="mech")
    b.box((0.0, -0.90, 2.35), (4.06, 0.026, 0.11), "mku_scrap_metal", bucket="mech")
    for hi in range(7):
        hx = -1.80 + hi * 0.60
        b.chamfer_box((hx, -0.84, 2.31), (0.032, 0.145, 0.115), cut=0.004, mat="mk_steel_dark", bucket="fine")
        b.hex_bolt((hx, -0.916, 2.35), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.006, mat="mk_chrome", washer=False)
    # Oxidized copper downspout w/ Tier-3 flanged pipe elbow manifold at lower discharge (Z >= 0.055, cleanly above ground!)
    b.tube((1.88, -0.84, 2.28), (1.88, 0.64, 1.96), 0.042, "mku_oxidized_copper", segs=14)
    b.tube((1.88, 0.64, 1.96), (1.88, 0.64, 0.24), 0.042, "mku_oxidized_copper", segs=14)
    t3.add_flanged_pipe_elbow_manifold(
        b, center=(1.88, 0.64, 0.24), pipe_r=0.042, bend_r=0.12, angle_deg=90.0, bolt_count=6,
        rot=(math.pi, 0.0, -math.pi * 0.5), pipe_mat="copper", flange_mat="gunmetal",
        gasket_mat="dark", bolt_mat="chrome", palette=_MKU_T3_PALETTE,
    )
    for cz in (0.64, 1.38, 1.92):
        b.ring((1.88, 0.64, cz), 0.056, 0.042, 0.034, "mk_gunmetal", segs=14, bucket="fine")
        b.hex_bolt((1.88, 0.582, cz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.006, mat="mk_chrome", washer=False)

    # Weatherproof alley NEMA lighting junction box on center post + braided power umbilicals to both bulkhead strip lights!
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.62, 1.76), width=0.24, height=0.22, depth=0.095,
        glands_bottom=2, glands_side=2, box_mat="frame", lid_mat="gunmetal",
        gasket_mat="rubber", gland_mat="chrome", led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    for lx in (-0.94, 0.94):
        side_s = 1.0 if lx > 0 else -1.0
        t3.add_braided_hose_loom(
            b, p0=(side_s * 0.12, 0.62, 1.78), p1=(side_s * 0.42, 0.58, 2.28),
            p2=(side_s * 0.72, 0.24, 2.52), p3=(lx, -0.14, 2.47),
            radius=0.013, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKU_T3_PALETTE,
        )
        # Underside weatherproof amber bulkhead strip lights w/ protective wire cage bars
        b.chamfer_box((lx, -0.22, 2.46), (0.96, 0.15, 0.068), cut=0.012, mat="mk_gunmetal", bucket="mech", rot=(pitch, 0.0, 0.0))
        b.box((lx, -0.22, 2.425), (0.86, 0.08, 0.022), "mku_neon_amber", bucket="raw", rot=(pitch, 0.0, 0.0))
        for gx in (-0.32, -0.11, 0.11, 0.32):
            b.box((lx + gx, -0.22, 2.412), (0.014, 0.13, 0.014), "mk_chrome", bucket="fine", rot=(pitch, 0.0, 0.0))
    # Compact caged amber Fresnel alley locator beacon hanging beneath left front eave (X=-1.86, Y=-0.72, Z=2.12..2.34)
    t3.add_fresnel_strobe_beacon(
        b, center=(-1.86, -0.72, 2.34), radius=0.068, height=0.18, guard_posts=4,
        rot=(math.pi, 0.0, 0.0), base_mat="gunmetal", cage_mat="dark",
        reflector_mat="chrome", emitter_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )


def build_mku_worn_holo_menu_board_2m(b: UnderworldMicroBuilder) -> None:
    """24. Tier-3 AAA Freestanding 2m sidewalk cantina/market holo-menu board w/ concrete ballast, breaker pack, louvers & neon."""
    # Heavy weighted chamfered concrete ballast base blocks + rubber corner bumpers + anchor flanges & tie-downs (Z=0..0.34)
    for sx in (-0.72, 0.72):
        out_x = 1.0 if sx > 0 else -1.0
        b.chamfer_box((sx, 0.0, 0.14), (0.38, 0.76, 0.28), cut=0.04, mat="mku_grimy_concrete", bucket="heavy")
        for sy in (-0.34, 0.34):
            b.chamfer_box((sx, sy, 0.12), (0.36, 0.08, 0.14), cut=0.012, mat="mku_rubber_hose", bucket="fine")
            b.hex_bolt((sx, sy + (0.042 if sy > 0 else -0.042), 0.12), rot=((-math.pi * 0.5 if sy > 0 else math.pi * 0.5), 0.0, 0.0), radius=0.008, height=0.006, mat="mk_chrome", washer=False)
        b.tube((sx, 0.0, 0.28), (sx, 0.0, 2.18), 0.042, "mk_steel_frame", segs=16)
        # Machined steel deck anchor flange bolting each tubular post into its concrete ballast shoe!
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.278), outer_r=0.128, inner_r=0.052, height=0.058,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        # Outer ballast armored forklift/chain tie-down recess + corner wear plate
        t3.add_tie_down_d_ring_recess(
            b, center=(sx + out_x * 0.192, 0.0, 0.14), size=0.17, depth=0.032, ring_r=0.046,
            rot=(0.0, out_x * math.pi * 0.5, 0.0), pan_mat="dark", bezel_mat="gunmetal",
            ring_mat="chrome", hazard_mat="hazard", palette=_MKU_T3_PALETTE,
        )
        # Vertical riveted armor seam trim strips + side cooling louvers & heatsink on outer cabinet posts!
        t3.add_rivet_seam_strip(
            b, p0=(sx + out_x * 0.038, 0.0, 0.48), p1=(sx + out_x * 0.038, 0.0, 2.02),
            width=0.044, thick=0.008, pitch=0.13, rivet_r=0.005,
            up=(out_x, 0.0, 0.0), strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(sx + out_x * 0.012, 0.0, 0.72), width=0.16, height=0.24, depth=0.032,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if out_x > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
            palette=_MKU_T3_PALETTE,
        )
    # Upper-left external heatsink + right-hand street-credit NFC/keypad order terminal at hand height (Z=1.22)!
    t3.add_cooling_fin_heatsink_block(
        b, center=(-0.73, 0.0, 1.56), width=0.16, depth=0.056, height=0.28,
        fin_count=10, rot=(0.0, 0.0, -math.pi * 0.5),
        fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        palette=_MKU_T3_PALETTE,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.745, 0.0, 1.22), width=0.15, height=0.24, depth=0.048,
        rot=(0.0, 0.0, math.pi * 0.5), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green", palette=_MKU_T3_PALETTE,
    )

    # Main battered steel double-sided lightbox display cabinet (X=-0.70..+0.70, Z=0.46..2.06)
    b.chamfer_box((0.0, 0.0, 1.26), (1.42, 0.22, 1.60), cut=0.032, mat="mku_scrap_metal", bucket="plate")
    # Solid steel backing with dual-sided crisp 2K menu & signage screens, anti-vandal bezels & neon standoffs!
    for sy_s, face in ((-1.0, "-Y"), (1.0, "+Y")):
        # Top menu banner plate w/ corner hex security bolts
        b.chamfer_box((0.0, sy_s * 0.105, 1.80), (1.26, 0.026, 0.36), cut=0.010, mat="mk_gunmetal", bucket="mech")
        b.atlas_quad((0.0, sy_s * 0.122, 1.80), 1.16, 0.28, atlas="signage", region="sector_07_transit", facing=face)
        for bx_b in (-0.59, 0.59):
            for bz_b in (1.66, 1.94):
                b.hex_bolt((bx_b, sy_s * 0.120, bz_b), rot=(sy_s * math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.006, mat="mk_chrome", washer=False)
        # Main lower dual menu UI boards w/ bolted perimeter anti-vandal frames & tactile selector switches
        for mx, reg in ((-0.32, "flight_departures"), (0.32, "cargo_manifest")):
            b.chamfer_box((mx, sy_s * 0.105, 1.04), (0.60, 0.028, 0.98), cut=0.010, mat="mk_gunmetal", bucket="mech")
            b.atlas_quad((mx, sy_s * 0.123, 1.04), 0.52, 0.88, atlas="ui", region=reg, facing=face)
            for bi in range(4):
                b.chamfer_box((mx - 0.18 + bi * 0.12, sy_s * 0.124, 0.585), (0.042, 0.014, 0.022), cut=0.003, mat="mku_aged_brass", bucket="fine")
        # Neon cyan & magenta framing accent bars w/ stand-off insulator clips!
        b.tube((-0.66, sy_s * 0.135, 1.58), (0.66, sy_s * 0.135, 1.58), 0.014, "mku_neon_cyan", segs=12)
        b.tube((-0.66, sy_s * 0.135, 0.52), (0.66, sy_s * 0.135, 0.52), 0.014, "mku_neon_magenta_red", segs=12)
        for sx_c in (-0.54, -0.18, 0.18, 0.54):
            for nz in (1.58, 0.52):
                b.ring((sx_c, sy_s * 0.135, nz), 0.021, 0.014, 0.018, "mk_steel_dark", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Twin miniature downward holo accent projectors tucked under rain hood
        t3.add_holo_projector_emitter_lens(
            b, center=(0.0, sy_s * 0.24, 2.13), radius=0.048, height=0.042,
            rot=(math.pi, 0.0, 0.0), housing_mat="gunmetal", baffle_mat="dark",
            ring_mat="chrome", emitter_mat="emi_cyan", palette=_MKU_T3_PALETTE,
        )

    # Sloped corrugated rain-hood visor on top w/ stay struts & twin cantilevered caged warm gooseneck downlights!
    b.corrugated_sheet((0.0, 0.0, 2.16), width=1.64, length=0.68, n_waves=12, amp=0.018, thick=0.008, mat="mku_corrugated_rust")
    for sx_s in (-0.64, 0.64):
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx_s, -0.11, 1.92), p_edge=(sx_s, -0.32, 2.14),
            strut_r=0.010, wire_r=0.004, mat="frame", hardware_mat="chrome",
            grommet_mat="brass", bracket_mat="gunmetal", palette=_MKU_T3_PALETTE,
        )
    for lx in (-0.42, 0.42):
        b.bezier_hose((lx, -0.06, 2.12), (lx, -0.24, 2.26), (lx, -0.36, 2.24), (lx, -0.38, 2.12),
                      radius=0.014, segs=14, ring_segs=10, mat="mk_gunmetal", clamp_mat="mk_chrome", n_clamps=1, add_fittings=False)
        b.cylinder((lx, -0.38, 2.09), 0.078, 0.068, "mku_corrugated_rust", segs=16, bucket="mech", r_top=0.028)
        b.ring((lx, -0.38, 2.055), 0.082, 0.068, 0.014, "mk_gunmetal", segs=16, bucket="fine")
        b.sphere((lx, -0.38, 2.05), 0.036, "mku_neon_amber", u_segs=12, v_segs=8)

    # Bolted external field-wired battery/power brick w/ toggle breaker panel, junction box & twin braided hose looms (Z=0.0..0.38)!
    b.chamfer_box((0.0, 0.04, 0.025), (0.56, 0.34, 0.05), cut=0.010, mat="mk_steel_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.04, 0.21), (0.48, 0.28, 0.32), cut=0.018, mat="mk_gunmetal", bucket="mech")
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.0, -0.102, 0.21), width=0.34, height=0.22, depth=0.042,
        cols=5, rows=2, panel_mat="dark", frame_mat="frame", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_green", palette=_MKU_T3_PALETTE,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.185, 0.21), width=0.28, height=0.20, depth=0.075,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gasket_mat="rubber", gland_mat="chrome",
        led_mat="emi_amber", palette=_MKU_T3_PALETTE,
    )
    for side_h in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            b, p0=(side_h * 0.22, 0.04, 0.34), p1=(side_h * 0.38, -0.09, 0.38),
            p2=(side_h * 0.48, -0.08, 0.44), p3=(side_h * 0.50, 0.0, 0.50),
            radius=0.015, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            palette=_MKU_T3_PALETTE,
        )


# ===========================================================================
# CANONICAL 24-PART UNDERWORLD GRUNGE CATALOG
# ===========================================================================
UNDERWORLD_CATALOG: list[dict[str, Any]] = [
    # Group 1 — Alley & Utility Grime (8)
    {"id": "mku_steam_vent_grate_2m",          "category": "1_alley_utility",  "builder": build_mku_steam_vent_grate_2m,          "dims": (2.00, 1.40, 0.98), "pivot": "base_center", "desc": "2m sloped alley steam vent vault w/ 3D cast-iron grate, recessed fans, heat coils & relief valve"},
    {"id": "mku_tangled_pipe_manifold_4m",     "category": "1_alley_utility",  "builder": build_mku_tangled_pipe_manifold_4m,     "dims": (4.00, 0.96, 2.76), "pivot": "base_center", "desc": "4m dense multi-tier alley pipe rack w/ flanges, 4 handwheels, 3 gauges, hoses & oil drip tray"},
    {"id": "mku_dripping_condenser_unit_2m",   "category": "1_alley_utility",  "builder": build_mku_dripping_condenser_unit_2m,   "dims": (2.00, 1.10, 1.84), "pivot": "base_center", "desc": "2m industrial AC condenser w/ twin wire-caged fans, 22 cooling fins, copper coils & oil puddle"},
    {"id": "mku_alley_dumpster_compactor_3m",  "category": "1_alley_utility",  "builder": build_mku_alley_dumpster_compactor_3m,  "dims": (3.06, 1.66, 1.94), "pivot": "base_center", "desc": "3m heavy hydraulic dumpster compactor w/ propped lid, overflowing scrap, forklift pockets & ram"},
    {"id": "mku_exposed_breaker_bank_2m",      "category": "1_alley_utility",  "builder": build_mku_exposed_breaker_bank_2m,      "dims": (2.00, 0.72, 2.36), "pivot": "base_center", "desc": "2m high-voltage switchgear wall w/ open door, copper busbars, toggles, EMT conduits & OLED"},
    {"id": "mku_storm_gutter_culvert_4m",      "category": "1_alley_utility",  "builder": build_mku_storm_gutter_culvert_4m,      "dims": (4.00, 1.64, 0.78), "pivot": "base_center", "desc": "4m sunken grimy alley storm culvert w/ wet oil channel, outfall trash-rack bars & twin grates"},
    {"id": "mku_chained_roll_shutter_4m",      "category": "1_alley_utility",  "builder": build_mku_chained_roll_shutter_4m,      "dims": (4.06, 0.78, 3.48), "pivot": "base_center", "desc": "4m slatted steel shopfront roll-shutter w/ motor hoist chain, padlocked floor chain & under-glow"},
    {"id": "mku_rusted_fire_escape_landing_4m","category": "1_alley_utility",  "builder": build_mku_rusted_fire_escape_landing_4m, "dims": (4.00, 1.56, 3.36), "pivot": "base_center", "desc": "4m cantilevered iron fire-escape balcony & descending grate stair flight w/ ladder & wall sconce"},

    # Group 2 — Neon Signage & Street Clutter (8)
    {"id": "mku_vertical_neon_blade_sign_3m",  "category": "2_neon_clutter",   "builder": build_mku_vertical_neon_blade_sign_3m,  "dims": (0.64, 1.24, 3.24), "pivot": "base_center", "desc": "3m overhanging vertical cyber-alley neon blade sign w/ steel truss mounts, HV box & bent tubes"},
    {"id": "mku_flicker_noodle_sign_2m",       "category": "2_neon_clutter",   "builder": build_mku_flicker_noodle_sign_2m,       "dims": (2.10, 0.62, 1.85), "pivot": "base_center", "desc": "2m overhanging neon noodle-bar marquee w/ sculpted 3D neon ramen bowl, chopsticks, steam & bulbs"},
    {"id": "mku_overhead_cable_festoon_6m",    "category": "2_neon_clutter",   "builder": build_mku_overhead_cable_festoon_6m,    "dims": (6.28, 0.96, 4.14), "pivot": "base_center", "desc": "6m alley-crossing overhead utility cable festoon w/ twin poles, insulators & 5 hanging cage bulbs"},
    {"id": "mku_oil_drum_spill_cluster_2m",    "category": "2_neon_clutter",   "builder": build_mku_oil_drum_spill_cluster_2m,    "dims": (2.06, 1.72, 1.36), "pivot": "base_center", "desc": "2m alley hazmat drum cluster (4 ribbed 55-gal drums, pallet, hand siphon pump & oil puddle)"},
    {"id": "mku_battered_concrete_bollard_row_4m","category":"2_neon_clutter", "builder": build_mku_battered_concrete_bollard_row_4m, "dims": (4.00, 0.72, 1.12), "pivot": "base_center", "desc": "4m row of 4 battered brutalist concrete bollards (one scraped/tilted!) joined by sagging chain"},
    {"id": "mku_grimy_vending_kiosk_2m",       "category": "2_neon_clutter",   "builder": build_mku_grimy_vending_kiosk_2m,       "dims": (1.66, 1.14, 2.38), "pivot": "base_center", "desc": "2m beat-up cyberpunk vending kiosk w/ anti-theft crash cage, glass bottle shelves & neon topper"},
    {"id": "mku_industrial_air_scrubber_3m",   "category": "2_neon_clutter",   "builder": build_mku_industrial_air_scrubber_3m,   "dims": (3.14, 1.78, 2.74), "pivot": "base_center", "desc": "3m subterranean air-scrubber skid w/ twin cyclone drums, HEPA louvers, blower & copper duct"},
    {"id": "mku_alley_steam_chimney_4m",       "category": "2_neon_clutter",   "builder": build_mku_alley_steam_chimney_4m,       "dims": (1.54, 1.54, 4.20), "pivot": "base_center", "desc": "4m riveted industrial exhaust chimney stack w/ helical strake, cleanout hatch & turbine cowl"},

    # Group 3 — Underworld Market & Cantina Props (8)
    {"id": "mku_blackmarket_stall_canopy_4m",  "category": "3_market_cantina", "builder": build_mku_blackmarket_stall_canopy_4m,  "dims": (4.04, 2.24, 2.94), "pivot": "base_center", "desc": "4m underworld black-market bazaar stall w/ corrugated/tarp roof, salvage wares & trade terminal"},
    {"id": "mku_noodle_bar_counter_4m",        "category": "3_market_cantina", "builder": build_mku_noodle_bar_counter_4m,        "dims": (4.04, 1.96, 2.68), "pivot": "base_center", "desc": "4m rain-alley noodle bar w/ 4 stools, broth boiler vats, bowls, teal noren curtains & lanterns"},
    {"id": "mku_metal_milk_crate_stack_1m",    "category": "3_market_cantina", "builder": build_mku_metal_milk_crate_stack_1m,    "dims": (1.28, 1.06, 1.14), "pivot": "base_center", "desc": "1m street-corner stack of 5 ventilated utility crates packed w/ glass bottles, cells & hose"},
    {"id": "mku_hanging_cage_floodlight_2m",   "category": "3_market_cantina", "builder": build_mku_hanging_cage_floodlight_2m,   "dims": (2.00, 0.72, 1.36), "pivot": "ceiling_top", "desc": "2m twin ceiling-suspended wire-caged industrial alley floodlights on Unistrut rail w/ conduits"},
    {"id": "mku_security_camera_turret_1m",    "category": "3_market_cantina", "builder": build_mku_security_camera_turret_1m,    "dims": (0.76, 1.08, 1.24), "pivot": "base_center", "desc": "1m armored pan-tilt surveillance camera turret w/ gooseneck boom, crimson IR ring & whip aerials"},
    {"id": "mku_salvaged_generator_skid_3m",   "category": "3_market_cantina", "builder": build_mku_salvaged_generator_skid_3m,   "dims": (3.00, 1.56, 2.02), "pivot": "base_center", "desc": "3m portable salvaged generator skid w/ yellow roll-cage, finned core, muffler & coiled cables"},
    {"id": "mku_corrugated_alley_awning_4m",   "category": "3_market_cantina", "builder": build_mku_corrugated_alley_awning_4m,   "dims": (4.06, 1.72, 2.86), "pivot": "base_center", "desc": "4m cantilevered corrugated-iron rain awning w/ steel wall-trusses, rain gutter, downspout & LEDs"},
    {"id": "mku_worn_holo_menu_board_2m",      "category": "3_market_cantina", "builder": build_mku_worn_holo_menu_board_2m,      "dims": (1.76, 0.80, 2.30), "pivot": "base_center", "desc": "2m freestanding sidewalk cantina backlit holo-menu board w/ concrete feet, rain hood & lamps"},
]

UNDERWORLD_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in UNDERWORLD_CATALOG}

# Unified API aliases
MicroBuilder = UnderworldMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_underworld_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds, caches, and optionally exports all 24 Underworld Grunge Tier-1 GLBs & manifest."""
    mats = theme_mats if theme_mats is not None else build_theme_materials("studio")
    targets = UNDERWORLD_CATALOG if part_ids is None else [UNDERWORLD_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[UnderworldMicroBuilder], None] = spec["builder"]
        mb = UnderworldMicroBuilder(pid)
        builder_fn(mb)
        mesh = mb.finish(mats)
        cache[pid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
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
            "description": spec["desc"],
            "pivot": spec["pivot"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[micro_kit_underworld_grunge] ({idx:02d}/{len(targets):02d}) {pid:36s} | "
                f"{tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_UnderworldGrunge",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_underworld_grunge_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_underworld_grunge] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


if __name__ == "__main__":
    build_underworld_cache(build_theme_materials("underworld_alley"), export_dir=UNDERWORLD_OUT_DIR)
