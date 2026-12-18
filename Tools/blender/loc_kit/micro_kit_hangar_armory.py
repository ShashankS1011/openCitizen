"""SpaceGame Shared Tier-1 Hangar GSE, Armory/Tactical & Facade Greeble Micro-Kit (`micro_kit_hangar_armory.py`).

Expands SpaceGame's shared Tier-1 hyper-detailed micro-subcomponent library with 24 bespoke
aerospace ground-support, military armory/tactical, and exterior facade/rooftop greeble parts
(~12,000 - 22,000 tris/part, ~300,000 - 480,000 unique tris total) across 3 specialized groups:
  1. Group A — Starport Hangar & Flight-Deck Ground-Support Equipment (8 parts)
  2. Group B — Military Armory, Briefing & Tactical Gear (8 parts)
  3. Group C — High-Detail Exterior Facade & Rooftop Greeble Assemblies (8 parts)

Fully compatible with `loc_kit.micro_kit`'s `MicroAssembler`, `stamp()`, `stamp_line()`,
`stamp_grid()`, and 2K UV-mapped `ui_screens_atlas.png` / `scifi_signage_atlas.png` decals.

Zero `dark_metal` (diamond-plate) on smooth armor/housings/seats; `rusty_grate` strictly
reserved for `mk_grate` floor/step treads; unique material datablock per slot.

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

# Kit-native opaque Nanite Tier-3 semantic material palette (ZERO translucent glass!)
_MKH_T3_PALETTE: dict[str, str] = {
    "hull": "mk_armor_hull",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mkh_brass_copper",
    "copper": "mkh_copper_coil",
    "rubber": "mkh_rubber_tire",
    "fabric": "mk_upholstery",
    "wood": "mkh_tactical_tan",
    "concrete": "mk_concrete",
    "grate": "mk_grate",
    "ceramic": "mkh_ceramic_composite",
    "accent": "mk_accent_paint",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkh_emissive_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

MICRO_HANGAR_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_hangar_armory"
)

# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & 32 Canonical Material Slots (21 base + 11 new)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg)
HANGAR_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.018,  2, 26.0),
    "plate":  (0.010,  2, 25.0),
    "mech":   (0.0050, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 56.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_HANGAR_SLOTS: list[str] = [
    "mkh_olive_drab",
    "mkh_brass_copper",
    "mkh_cryo_white",
    "mkh_rubber_tire",
    "mkh_solar_cell",
    "mkh_copper_coil",
    "mkh_tactical_tan",
    "mkh_emissive_green",
    "mkh_emissive_orange",
    "mkh_eva_visor_gold",
    "mkh_ceramic_composite",
]

HANGAR_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_HANGAR_SLOTS
HANGAR_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(HANGAR_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder (32 Distinct Datablocks)
# ---------------------------------------------------------------------------
HANGAR_THEMES: dict[str, dict[str, Any]] = {
    "studio": {
        "base_theme": "studio",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.78, "wear": 0.30,
        "olive_drab":        (0.24, 0.29, 0.20),
        "brass_copper":      (0.86, 0.60, 0.24),
        "cryo_white":        (0.90, 0.93, 0.96),
        "rubber_tire":       (0.065, 0.070, 0.078),
        "solar_cell":        (0.03, 0.09, 0.28),
        "copper_coil":       (0.82, 0.42, 0.18),
        "tactical_tan":      (0.56, 0.48, 0.34),
        "emissive_green":    (0.18, 0.96, 0.42),
        "emissive_orange":   (1.00, 0.38, 0.06),
        "eva_visor_gold":    (0.94, 0.70, 0.18),
        "ceramic_composite": (0.28, 0.32, 0.37),
    },
    "military_hangar": {
        "base_theme": "military_sherman",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.70, "wear": 0.42,
        "olive_drab":        (0.22, 0.27, 0.18),
        "brass_copper":      (0.82, 0.56, 0.22),
        "cryo_white":        (0.84, 0.87, 0.90),
        "rubber_tire":       (0.060, 0.064, 0.072),
        "solar_cell":        (0.04, 0.10, 0.26),
        "copper_coil":       (0.78, 0.38, 0.16),
        "tactical_tan":      (0.52, 0.45, 0.32),
        "emissive_green":    (0.16, 0.94, 0.40),
        "emissive_orange":   (1.00, 0.36, 0.05),
        "eva_visor_gold":    (0.92, 0.66, 0.16),
        "ceramic_composite": (0.25, 0.28, 0.33),
    },
    "carrier_deck": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.86, "wear": 0.22,
        "olive_drab":        (0.24, 0.30, 0.22),
        "brass_copper":      (0.88, 0.62, 0.26),
        "cryo_white":        (0.92, 0.94, 0.97),
        "rubber_tire":       (0.065, 0.070, 0.080),
        "solar_cell":        (0.03, 0.11, 0.32),
        "copper_coil":       (0.84, 0.44, 0.20),
        "tactical_tan":      (0.58, 0.50, 0.38),
        "emissive_green":    (0.20, 0.98, 0.46),
        "emissive_orange":   (1.00, 0.40, 0.08),
        "eva_visor_gold":    (0.96, 0.72, 0.20),
        "ceramic_composite": (0.32, 0.36, 0.42),
    },
    "frontier_garrison": {
        "base_theme": "refinery_industrial",
        "climate": "arid", "climate_amount": 0.22, "wealth": 0.54, "wear": 0.56,
        "olive_drab":        (0.26, 0.28, 0.19),
        "brass_copper":      (0.78, 0.52, 0.20),
        "cryo_white":        (0.80, 0.80, 0.77),
        "rubber_tire":       (0.075, 0.072, 0.070),
        "solar_cell":        (0.05, 0.11, 0.24),
        "copper_coil":       (0.74, 0.36, 0.16),
        "tactical_tan":      (0.60, 0.50, 0.34),
        "emissive_green":    (0.20, 0.92, 0.38),
        "emissive_orange":   (1.00, 0.34, 0.04),
        "eva_visor_gold":    (0.88, 0.62, 0.15),
        "ceramic_composite": (0.28, 0.29, 0.31),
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
    """Builds and caches all 32 unified Tier-1 PBR materials (21 base micro_kit + 11 hangar/armory).

    Every slot receives its own distinct datablock so `bpy.ops.object.join()` never shifts indices.
    Never uses `dark_metal` (diamond-plate tread) on smooth armor, chassis, housings, or seats.
    """
    cfg = dict(HANGAR_THEMES.get(theme, HANGAR_THEMES["studio"]))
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
    pfx = f"MKH_{theme}_{clim}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mkh_olive_drab": pbr.get_layered_material(
            f"{pfx}_olive_drab", "painted_steel",
            tint=cfg["olive_drab"], climate=clim, climate_amount=camt * 0.35,
            wealth=wlth, wear=wr * 1.05, uv_scale=0.75, triplanar=True,
            rough_bias=0.04, metallic_override=0.22, bump_strength=0.45,
        ),
        "mkh_brass_copper": pbr.get_layered_material(
            f"{pfx}_brass_copper", "brushed_titanium",
            tint=cfg["brass_copper"], climate=clim, climate_amount=camt * 0.15,
            wealth=max(0.78, wlth), wear=wr * 0.65, uv_scale=1.10, triplanar=True,
            rough_bias=-0.18, metallic_override=0.94, bump_strength=0.20,
        ),
        "mkh_cryo_white": pbr.get_layered_material(
            f"{pfx}_cryo_white", "interior_plaster",
            tint=cfg["cryo_white"], climate=clim, climate_amount=camt * 0.25,
            wealth=max(0.84, wlth), wear=wr * 0.40, uv_scale=0.70, triplanar=True,
            rough_bias=-0.28, metallic_override=0.10, bump_strength=0.18,
        ),
        "mkh_rubber_tire": pbr.get_layered_material(
            f"{pfx}_rubber_tire", "canvas_tarp",
            tint=cfg["rubber_tire"], climate=clim, climate_amount=camt * 0.30,
            wealth=max(0.65, wlth), wear=wr * 0.85, uv_scale=2.20, triplanar=True,
            rough_bias=0.26, metallic_override=0.0, bump_strength=0.55,
        ),
        "mkh_solar_cell": pbr.get_layered_material(
            f"{pfx}_solar_cell", "brushed_titanium",
            tint=cfg["solar_cell"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=0.10, uv_scale=1.20, triplanar=True,
            rough_bias=-0.34, metallic_override=0.50, bump_strength=0.10,
        ),
        "mkh_copper_coil": pbr.get_layered_material(
            f"{pfx}_copper_coil", "brushed_titanium",
            tint=cfg["copper_coil"], climate="none", climate_amount=0.0,
            wealth=max(0.80, wlth), wear=wr * 0.55, uv_scale=1.25, triplanar=True,
            rough_bias=-0.20, metallic_override=0.96, bump_strength=0.22,
        ),
        "mkh_tactical_tan": pbr.get_layered_material(
            f"{pfx}_tactical_tan", "painted_steel",
            tint=cfg["tactical_tan"], climate=clim, climate_amount=camt * 0.35,
            wealth=wlth, wear=wr * 0.95, uv_scale=0.80, triplanar=True,
            rough_bias=0.06, metallic_override=0.16, bump_strength=0.42,
        ),
        "mkh_emissive_green": pbr.get_emissive_material(
            f"{pfx}_emi_green", cfg["emissive_green"], strength=8.4,
        ),
        "mkh_emissive_orange": pbr.get_emissive_material(
            f"{pfx}_emi_orange", cfg["emissive_orange"], strength=10.5,
        ),
        "mkh_eva_visor_gold": pbr.get_layered_material(
            f"{pfx}_eva_visor_gold", "brushed_titanium",
            tint=cfg["eva_visor_gold"], climate="none", climate_amount=0.0,
            wealth=0.98, wear=0.04, uv_scale=1.40, triplanar=True,
            rough_bias=-0.42, metallic_override=0.98, bump_strength=0.04,
        ),
        "mkh_ceramic_composite": pbr.get_layered_material(
            f"{pfx}_ceramic_composite", "interior_plaster",
            tint=cfg["ceramic_composite"], climate=clim, climate_amount=camt * 0.30,
            wealth=max(0.75, wlth), wear=wr * 0.70, uv_scale=0.90, triplanar=True,
            rough_bias=-0.06, metallic_override=0.18, bump_strength=0.35,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# High-Craft Hard-Surface Hangar/Armory CAD Builder (`HangarArmoryBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def _quad_bezier(p0: Vector, p1: Vector, p2: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (u * u) * p0 + (2.0 * u * t) * p1 + (t * t) * p2


class HangarArmoryBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 32 unified material slots plus aerospace GSE,
    industrial wheels, hydraulic pistons, helical hose reels, acme screws, pulse rifles,
    cooling fin banks, and articulated robotic / crane mechanisms.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = HANGAR_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Specialized Hangar, Armory & Facade CAD Helpers --

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 20,
        ring_segs: int = 10,
        mat: str = "mkh_rubber_tire",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Smooth 3D helical coil along local Z (hose reels, power cable wraps, spring coils, winch rope)."""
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

    def industrial_wheel(
        self,
        center: tuple[float, float, float],
        radius: float = 0.24,
        width: float = 0.16,
        axis: str = "X",
        rim_mat: str = "mk_hazard_yellow",
        n_lugs: int = 18,
    ) -> None:
        """Heavy aerospace GSE pneumatic/solid tire with chamfered sidewall, radial tread blocks,
        recessed steel wheel rim, hub cap, and 6 hex lug nuts."""
        if axis == "X":
            rm = _rot_mat((0.0, math.pi * 0.5, 0.0))
        elif axis == "Y":
            rm = _rot_mat((math.pi * 0.5, 0.0, 0.0))
        else:
            rm = Matrix.Identity(4)

        self.push_xform(Matrix.Translation(Vector(center)) @ rm)
        hw = width * 0.5
        rim_r = radius * 0.58
        # Chamfered tire carcass via lathe along local Z (axle axis)
        prof = [
            (rim_r * 0.96, -hw * 0.80),
            (radius * 0.86, -hw * 0.96),
            (radius * 0.96, -hw * 0.84),
            (radius * 0.98, -hw * 0.45),
            (radius * 0.98, +hw * 0.45),
            (radius * 0.96, +hw * 0.84),
            (radius * 0.86, +hw * 0.96),
            (rim_r * 0.96, +hw * 0.80),
        ]
        self.lathe(prof, center=(0.0, 0.0, 0.0), segs=24, mat="mkh_rubber_tire", bucket="smooth", closed=True)

        # Circumferential off-road/apron tread lugs
        lug_w = max(0.018, (2.0 * math.pi * radius / max(8, n_lugs)) * 0.42)
        lug_h = max(0.010, radius * 0.055)
        for i in range(n_lugs):
            a = 2.0 * math.pi * i / n_lugs
            ca, sa = math.cos(a), math.sin(a)
            self.box(
                (ca * (radius * 0.985), sa * (radius * 0.985), 0.0),
                (lug_h, lug_w, width * 0.78),
                "mkh_rubber_tire",
                bucket="fine",
                rot=(0.0, 0.0, a),
            )

        # Recessed wheel dish, rim lip, brake rotor & central hub cap
        self.ring((0.0, 0.0, 0.0), rim_r * 1.04, rim_r * 0.86, width * 0.76, rim_mat, segs=20, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), rim_r * 0.88, width * 0.34, "mk_gunmetal", segs=20, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), rim_r * 0.36, width * 0.86, "mk_steel_dark", segs=16, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), rim_r * 0.22, width * 0.96, "mk_chrome", segs=12, bucket="fine")
        # 6 lug nuts on both faces
        for sz in (-1.0, 1.0):
            for bi in range(6):
                ba = 2.0 * math.pi * bi / 6
                self.cylinder(
                    (math.cos(ba) * rim_r * 0.56, math.sin(ba) * rim_r * 0.56, sz * width * 0.24),
                    max(0.010, rim_r * 0.09),
                    width * 0.16,
                    "mk_chrome",
                    segs=6,
                    bucket="fine",
                )
        self.pop_xform()

    def caster_wheel(
        self,
        top_center: tuple[float, float, float],
        wheel_r: float = 0.095,
        wheel_w: float = 0.065,
        swivel_deg: float = 0.0,
        rim_mat: str = "mk_hazard_yellow",
    ) -> None:
        """Heavy industrial locking swivel caster assembly hanging downward from `top_center`
        (bottom of tire lands cleanly at `top_center.z - (wheel_r * 2.0 + 0.065)`)."""
        self.push_xform(Matrix.Translation(Vector(top_center)) @ _rot_mat((0.0, 0.0, math.radians(swivel_deg))))
        # Top mounting plate + 4 corner bolts
        self.box((0.0, 0.0, -0.010), (wheel_r * 1.65, wheel_r * 1.65, 0.020), "mk_gunmetal", bucket="fine")
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.hex_bolt((sx * wheel_r * 0.58, sy * wheel_r * 0.58, 0.002), radius=0.010, height=0.010, mat="mk_chrome", washer=False)
        # Swivel raceway bearing collar
        self.cylinder((0.0, 0.0, -0.032), wheel_r * 0.55, 0.026, "mk_chrome", segs=16, bucket="fine")
        # Trailing fork legs + axle bolt
        axle_z = -(0.065 + wheel_r)
        trail_y = wheel_r * 0.34
        for sx in (-1.0, 1.0):
            fx = sx * (wheel_w * 0.5 + 0.016)
            self.beam((fx, 0.0, -0.036), (fx, trail_y, axle_z), 0.014, wheel_r * 0.55, "mk_steel_frame", bucket="fine")
        self.cylinder((0.0, trail_y, axle_z), 0.016, wheel_w + 0.062, "mk_chrome", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Foot-lock brake pedal tab
        self.box((0.0, trail_y + wheel_r * 0.82, axle_z + wheel_r * 0.42), (wheel_w * 0.85, 0.055, 0.014), "mk_accent_red", bucket="fine", rot=(math.radians(24), 0.0, 0.0))
        # Tire + hub
        self.industrial_wheel((0.0, trail_y, axle_z), radius=wheel_r, width=wheel_w, axis="X", rim_mat=rim_mat, n_lugs=12)
        self.pop_xform()

    def hydraulic_piston(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.048,
        rod_r: float = 0.026,
        barrel_mat: str = "mk_hazard_yellow",
        barrel_frac: float = 0.56,
    ) -> None:
        """Engineered hydraulic actuator cylinder spanning `p0 -> p1` with end clevises,
        painted barrel, gland nut collar, glossy chrome rod, and hydraulic line ports."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 0.05:
            return
        q = d.normalized().to_track_quat("Z", "Y")
        self.push_xform(Matrix.Translation(v0) @ q.to_matrix().to_4x4())
        # Base & rod clevis knuckles
        self.cylinder((0.0, 0.0, 0.0), barrel_r * 0.92, barrel_r * 1.45, "mk_gunmetal", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        self.cylinder((0.0, 0.0, length), rod_r * 1.35, barrel_r * 1.25, "mk_gunmetal", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Cylinder barrel + end caps + gland collar
        blen = max(0.04, length * barrel_frac)
        self.cylinder((0.0, 0.0, blen * 0.5 + barrel_r * 0.5), barrel_r, blen, barrel_mat, segs=18, bucket="smooth")
        self.cylinder((0.0, 0.0, barrel_r * 0.72), barrel_r * 1.18, barrel_r * 0.75, "mk_gunmetal", segs=16, bucket="fine")
        self.cylinder((0.0, 0.0, blen + barrel_r * 0.45), barrel_r * 1.22, barrel_r * 0.95, "mk_gunmetal", segs=16, bucket="fine")
        # Hydraulic fitting ports on barrel side
        for zf in (0.18, 0.84):
            self.cylinder((barrel_r * 1.15, 0.0, blen * zf + barrel_r * 0.5), barrel_r * 0.34, barrel_r * 0.70, "mkh_brass_copper", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Glossy chrome piston rod
        rstart = blen + barrel_r * 0.45
        rlen = max(0.03, length - rstart)
        self.cylinder((0.0, 0.0, rstart + rlen * 0.5), rod_r, rlen, "mk_chrome", segs=16, bucket="smooth")
        self.pop_xform()

    def hazard_stripe_bar(
        self,
        center: tuple[float, float, float],
        length: float,
        height: float,
        depth: float,
        n_stripes: int = 8,
        axis: str = "X",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Crisp 3D alternating yellow/dark-steel hazard bumper trim strip."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        seg_l = length / max(2, n_stripes)
        for i in range(n_stripes):
            off = -length * 0.5 + (i + 0.5) * seg_l
            mat = "mk_hazard_yellow" if i % 2 == 0 else "mk_steel_dark"
            if axis == "X":
                self.box((off, 0.0, 0.0), (seg_l * 0.96, depth, height), mat, bucket="fine")
            elif axis == "Y":
                self.box((0.0, off, 0.0), (depth, seg_l * 0.96, height), mat, bucket="fine")
            else:
                self.box((0.0, 0.0, off), (depth, height, seg_l * 0.96), mat, bucket="fine")
        self.pop_xform()

    def screw_thread(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        turns: int = 12,
        mat: str = "mkh_brass_copper",
    ) -> None:
        """Heavy machined 3D helical acme threaded lift shaft along local Z."""
        self.push_xform(Matrix.Translation(Vector(center)))
        self.cylinder((0.0, 0.0, 0.0), radius * 0.80, height, mat, segs=18, bucket="smooth")
        self.helical_coil(
            (0.0, 0.0, 0.0),
            coil_r=radius * 0.88,
            height=height * 0.92,
            turns=float(turns),
            tube_r=max(0.008, (height / max(4, turns)) * 0.24),
            steps_per_turn=14,
            ring_segs=6,
            mat=mat,
        )
        self.pop_xform()

    def curved_pipe_bend(
        self,
        p0: tuple[float, float, float],
        p_ctrl: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        segs: int = 18,
        ring_segs: int = 16,
        mat: str = "mk_armor_hull",
        bellows_rings: int = 0,
        bellows_mat: str = "mk_gunmetal",
    ) -> None:
        """Sweeps a smooth quadratic Bezier pipe elbow with optional ribbed expansion bellows."""
        v0, vc, v1 = Vector(p0), Vector(p_ctrl), Vector(p1)
        pts = [_quad_bezier(v0, vc, v1, i / segs) for i in range(segs + 1)]
        self.sweep_polyline(pts, radius=radius, ring_segs=ring_segs, mat=mat, bucket="smooth")
        if bellows_rings > 0:
            for bi in range(bellows_rings):
                t = 0.28 + 0.44 * (bi / max(1, bellows_rings - 1))
                idx = min(segs - 1, max(1, int(round(t * segs))))
                p = pts[idx]
                tang = (pts[min(segs, idx + 1)] - pts[max(0, idx - 1)]).normalized()
                q = tang.to_track_quat("Z", "Y").to_euler()
                self.ring(tuple(p), radius * 1.18, radius * 0.96, radius * 0.24, bellows_mat, segs=ring_segs, bucket="fine", rot=tuple(q))

    def scifi_pulse_rifle(
        self,
        base_pos: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        variant: int = 0,
    ) -> None:
        """Sculpted multi-part sci-fi pulse rifle / tactical carbine / precision rail-rifle.

        Oriented vertically (buttstock resting at local Z = 0, muzzle pointing +Z,
        grip/magazine facing -Y) so it racks cleanly upright or lays flat on a bench!
        `variant`: 0 = M41 Pulse Rifle, 1 = CQB Bullpup Carbine, 2 = Long Precision Rail-Rifle.
        """
        self.push_xform(Matrix.Translation(Vector(base_pos)) @ _rot_mat(rot))

        body_mat = ("mk_gunmetal", "mkh_olive_drab", "mkh_ceramic_composite")[variant % 3]
        trim_mat = ("mk_armor_hull", "mkh_tactical_tan", "mk_steel_frame")[variant % 3]
        total_len = (0.98, 0.84, 1.18)[variant % 3]

        # 1. Ergonomic rubber buttpad & collapsible skeletonized stock (Z = 0.0 .. 0.24)
        self.chamfer_box((0.0, 0.0, 0.022), (0.044, 0.132, 0.044), cut=0.010, mat="mkh_rubber_tire", bucket="fine")
        self.chamfer_box((0.0, 0.010, 0.125), (0.038, 0.118, 0.175), cut=0.012, mat=body_mat, bucket="fine")
        # Cheek riser & twin stock guide rods
        self.box((0.0, 0.042, 0.145), (0.044, 0.046, 0.135), trim_mat, bucket="fine")
        for sy in (-0.024, 0.022):
            self.cylinder((0.0, sy, 0.215), 0.009, 0.11, "mk_chrome", segs=10, bucket="smooth")

        # 2. Chamfered armored upper & lower receiver (Z = 0.24 .. 0.62)
        rec_h = 0.36 if variant != 2 else 0.44
        rec_zc = 0.24 + rec_h * 0.5
        self.chamfer_box((0.0, 0.012, rec_zc), (0.056, 0.125, rec_h), cut=0.014, mat=body_mat, bucket="mech")
        # Sculpted upper receiver spine + picatinny rail teeth (+Y top of weapon)
        self.chamfer_box((0.0, 0.068, rec_zc + 0.04), (0.042, 0.032, rec_h + 0.12), cut=0.008, mat=trim_mat, bucket="fine")
        n_rail = 10 if variant != 2 else 14
        for ri in range(n_rail):
            rz = 0.26 + (ri / max(1, n_rail - 1)) * (rec_h + 0.08)
            self.box((0.0, 0.086, rz), (0.030, 0.010, 0.014), "mk_steel_dark", bucket="fine")

        # Ejection port, charging handle & glowing digital ammo counter on side
        self.box((0.030, 0.022, rec_zc + 0.02), (0.008, 0.034, 0.075), "mk_steel_dark", bucket="fine")
        self.cylinder((0.042, 0.038, rec_zc + 0.075), 0.008, 0.032, "mk_chrome", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        led_mat = ("mk_emissive_cyan", "mkh_emissive_green", "mk_emissive_amber")[variant % 3]
        self.box((-0.030, 0.032, rec_zc - 0.05), (0.006, 0.022, 0.042), led_mat, bucket="raw")
        self.box((+0.030, 0.032, rec_zc - 0.05), (0.006, 0.022, 0.042), led_mat, bucket="raw")

        # 3. Angled pistol grip, trigger guard & curved tactical magazine (facing -Y)
        grip_z = 0.30 if variant != 1 else 0.42
        self.chamfer_box((0.0, -0.075, grip_z - 0.02), (0.034, 0.115, 0.052), cut=0.008, mat="mkh_rubber_tire", bucket="fine", rot=(math.radians(-22), 0.0, 0.0))
        # Trigger guard loop + curved trigger blade
        self.box((0.0, -0.058, grip_z + 0.055), (0.018, 0.052, 0.008), "mk_steel_dark", bucket="fine")
        self.box((0.0, -0.078, grip_z + 0.028), (0.018, 0.008, 0.054), "mk_steel_dark", bucket="fine")
        self.box((0.0, -0.052, grip_z + 0.022), (0.008, 0.024, 0.010), "mk_chrome", bucket="fine", rot=(math.radians(32), 0.0, 0.0))
        # Curved magazine / energy cell block
        mag_z = 0.44 if variant != 1 else 0.25
        self.chamfer_box((0.0, -0.092, mag_z), (0.032, 0.135, 0.068), cut=0.007, mat="mk_steel_dark", bucket="fine", rot=(math.radians(14), 0.0, 0.0))
        self.box((0.0, -0.155, mag_z + 0.015), (0.036, 0.016, 0.072), "mkh_brass_copper", bucket="fine", rot=(math.radians(14), 0.0, 0.0))

        # 4. Sculpted tactical optic sight (holo reflex vs magnified sniper scope) on +Y rail
        opt_z = rec_zc + 0.02
        if variant == 2:
            # Long precision scope with twin mount rings & sunshade
            for dz in (-0.065, 0.065):
                self.ring((0.0, 0.125, opt_z + dz), 0.024, 0.018, 0.020, "mk_steel_dark", segs=14, bucket="fine")
                self.box((0.0, 0.100, opt_z + dz), (0.026, 0.026, 0.022), "mk_steel_dark", bucket="fine")
            self.cylinder((0.0, 0.125, opt_z), 0.018, 0.25, "mk_gunmetal", segs=16, bucket="smooth")
            self.cylinder((0.0, 0.125, opt_z + 0.125), 0.026, 0.075, "mk_gunmetal", segs=16, bucket="smooth")
            self.cylinder((0.0, 0.125, opt_z + 0.164), 0.022, 0.008, "mk_emissive_cyan", segs=14, bucket="raw")
        else:
            # Boxy military holographic / ACOG sight hood with opaque coated optic baffle & glowing reticle (ZERO glass!)
            self.chamfer_box((0.0, 0.118, opt_z), (0.044, 0.052, 0.105), cut=0.008, mat="mk_steel_dark", bucket="fine")
            self.box((0.0, 0.122, opt_z), (0.030, 0.032, 0.108), "mkh_ceramic_composite", bucket="fine")
            self.ring((0.0, 0.122, opt_z + 0.048), 0.015, 0.011, 0.012, "mk_chrome", segs=12, bucket="fine")
            self.box((0.0, 0.122, opt_z + 0.055), (0.014, 0.014, 0.006), led_mat, bucket="raw")

        # 5. Ventilated handguard shroud, fluted heavy barrel, under-barrel module & muzzle brake
        hg_z0 = 0.24 + rec_h
        hg_len = max(0.18, total_len - hg_z0 - 0.16)
        hg_zc = hg_z0 + hg_len * 0.5
        self.chamfer_box((0.0, 0.006, hg_zc), (0.052, 0.098, hg_len), cut=0.014, mat=trim_mat, bucket="mech")
        # Side cooling vents along handguard
        n_vents = max(3, int(hg_len / 0.055))
        for vi in range(n_vents):
            vz = hg_z0 + 0.035 + (vi / max(1, n_vents - 1)) * (hg_len - 0.07)
            self.box((0.0, 0.014, vz), (0.058, 0.024, 0.018), "mk_steel_dark", bucket="fine")
        # Under-barrel tactical flashlight / grenade launcher tube
        self.cylinder((0.0, -0.036, hg_zc + 0.02), 0.018, hg_len * 0.82, "mk_steel_dark", segs=12, bucket="smooth")
        self.cylinder((0.0, -0.036, hg_zc + hg_len * 0.44), 0.016, 0.010, "mk_emissive_warm", segs=12, bucket="raw")

        # Exposed precision barrel + fluted rail coils (for rail-rifle) + aggressive muzzle brake
        bar_z0 = hg_z0 + hg_len * 0.65
        bar_z1 = total_len - 0.065
        bar_len = max(0.08, bar_z1 - bar_z0)
        self.cylinder((0.0, 0.022, (bar_z0 + bar_z1) * 0.5), 0.014, bar_len, "mk_chrome", segs=14, bucket="smooth")
        if variant == 2:
            # Twin parallel electromagnetic rail cheeks + copper coil bands
            for sy in (-0.018, 0.018):
                self.box((0.0, 0.022 + sy, (bar_z0 + bar_z1) * 0.5), (0.016, 0.010, bar_len * 0.94), "mk_gunmetal", bucket="fine")
            for ci in range(4):
                cz = bar_z0 + 0.04 + ci * (bar_len * 0.22)
                self.ring((0.0, 0.022, cz), 0.024, 0.015, 0.016, "mkh_copper_coil", segs=14, bucket="fine")
        # Ported multi-baffle muzzle brake
        self.chamfer_box((0.0, 0.022, total_len - 0.035), (0.034, 0.036, 0.070), cut=0.007, mat="mk_steel_dark", bucket="fine")
        self.cylinder((0.0, 0.022, total_len - 0.002), 0.011, 0.012, "mk_steel_dark", segs=12, bucket="fine")

        self.pop_xform()

    # -- Finalization Supporting 32 Slots + Bevel + Weighted Normals --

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

        for slot_name in HANGAR_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = HANGAR_BUCKETS[bucket]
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

        # Clean 1m=0.5 box-projected UVs for GLB/UE5 export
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
                f.material_index = HANGAR_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in HANGAR_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel buckets & atlas quads into one clean cached Mesh datablock."""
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
            raise RuntimeError(f"HangarArmoryBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Save original polygon material_index BEFORE mesh.materials.clear()!
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [HANGAR_SLOTS[i] for i in used_indices]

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
# GROUP A — STARPORT HANGAR & FLIGHT-DECK GROUND-SUPPORT EQUIPMENT (1 - 8)
# ===========================================================================

def build_mkh_cryo_fuel_cart(b: HangarArmoryBuilder) -> None:
    """1. Tier-3 AAA Wheeled chamfered pressurized LH2/cryo fueling skid w/ twin tanks,
    flanged manifold, recessed MFD, braided umbilical loom, tie-downs & Fresnel strobe."""
    ad = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    wheel_r = 0.23
    deck_z = 0.34

    # 1. Heavy welded steel skid frame + axle beams + 4 treaded pneumatic GSE wheels
    for sx in (-0.82, 0.82):
        b.cylinder((sx, 0.0, wheel_r), 0.042, 1.38, "mk_gunmetal", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for sy in (-0.66, 0.66):
            b.industrial_wheel((sx, sy, wheel_r), radius=wheel_r, width=0.16, axis="Y", rim_mat="mk_hazard_yellow", n_lugs=16)
            # Fender guard over each wheel
            b.chamfer_box((sx, sy * 0.94, wheel_r + 0.18), (0.50, 0.22, 0.036), cut=0.014, mat="mk_steel_frame", bucket="mech")
    # Primary longitudinal C-channel chassis rails + crossmembers + top tread deck
    for sy in (-0.48, 0.48):
        b.c_channel((-1.26, sy, deck_z), (1.26, sy, deck_z), depth=0.14, flange_w=0.09, thick=0.024, mat="mk_gunmetal", roll_deg=90.0)
    for sx in (-1.18, -0.58, 0.0, 0.58, 1.18):
        b.box((sx, 0.0, deck_z), (0.10, 1.06, 0.11), "mk_steel_frame", bucket="mech")
    b.perforated_grate((0.0, 0.0, deck_z + 0.072), 2.36, 1.04, thick=0.030, cell_x=0.20, cell_y=0.16, bar_t=0.015, mat="mk_grate", frame_mat="mk_gunmetal")

    # Front/rear chamfered hazard bumper rails & steerable A-frame towbar (-X front)
    for sx in (-1.28, 1.28):
        b.hazard_stripe_bar((sx, 0.0, deck_z + 0.02), length=1.24, height=0.12, depth=0.075, n_stripes=8, axis="Y")
        for sy in (-0.56, 0.56):
            b.box((sx + (0.04 if sx > 0 else -0.04), sy, deck_z + 0.02), (0.04, 0.12, 0.14), "mkh_rubber_tire", bucket="fine")
    # Articulated front towbar hitch (-X) + structural hitch gussets & corner deck tie-down D-rings
    b.beam((-1.26, -0.26, deck_z - 0.02), (-1.92, 0.0, 0.42), 0.042, 0.042, "mk_hazard_yellow", bucket="mech")
    b.beam((-1.26, +0.26, deck_z - 0.02), (-1.92, 0.0, 0.42), 0.042, 0.042, "mk_hazard_yellow", bucket="mech")
    b.ring((-1.98, 0.0, 0.42), 0.088, 0.052, 0.036, "mk_chrome", segs=18, bucket="mech")
    for sy_g in (-0.26, 0.26):
        t3.add_gusset_bracket_rib(ad, center=(-1.24, sy_g, deck_z + 0.06), length=0.18, height=0.16, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi))
    for tx in (-1.08, 1.08):
        for ty in (-0.44, 0.44):
            t3.add_tie_down_d_ring_recess(ad, center=(tx, ty, deck_z + 0.082), size=0.14, depth=0.026, ring_r=0.038)

    # 2. Twin horizontal pressurized insulated LH2 cryo tanks (lathe domes + frost baffles + bolted saddles)
    tank_z = 0.88
    tank_r = 0.30
    tank_prof = []
    for i in range(9):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / 8.0)
        tank_prof.append((max(0.01, math.cos(a) * tank_r), -0.82 - math.sin(-a) * 0.24))
    for i in range(9):
        a = (math.pi * 0.5) * (i / 8.0)
        tank_prof.append((max(0.01, math.cos(a) * tank_r), +0.62 + math.sin(a) * 0.24))

    for sy in (-0.31, 0.31):
        b.lathe(tank_prof, center=(-0.08, sy, tank_z), segs=26, mat="mkh_cryo_white", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
        # Accent cryogenic blue band & 3 heavy bolted steel saddle cradles per tank
        b.ring((-0.18, sy, tank_z), tank_r + 0.014, tank_r - 0.002, 0.14, "mk_accent_blue", segs=26, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        for cx in (-0.72, -0.18, 0.36):
            b.ring((cx, sy, tank_z), tank_r + 0.026, tank_r + 0.002, 0.058, "mk_gunmetal", segs=26, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.chamfer_box((cx, sy, deck_z + 0.20), (0.09, 0.48, 0.24), cut=0.02, mat="mk_steel_frame", bucket="mech")
            b.bolt_row((cx, sy - 0.20, deck_z + 0.10), (cx, sy + 0.20, deck_z + 0.10), 4, radius=0.014, height=0.012, mat="mk_chrome")
        # Front dome vent cap & pressure relief valve
        b.flange_joint((-1.14, sy, tank_z), (0.0, math.pi * 0.5, 0.0), 0.068, mat="mk_gunmetal", bolt_count=6)
        b.cylinder((-1.21, sy, tank_z), 0.042, 0.08, "mkh_brass_copper", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Protective overhead tubular roll-cage crash frame wrapping both cryo tanks
    for sy in (-0.64, 0.64):
        pts_cage = [
            Vector((-1.15, sy, deck_z + 0.08)),
            Vector((-1.08, sy, 1.32)),
            Vector((+0.68, sy, 1.32)),
            Vector((+0.78, sy, deck_z + 0.08)),
        ]
        b.sweep_polyline(pts_cage, radius=0.026, ring_segs=10, mat="mk_hazard_yellow", bucket="smooth")
    for cx in (-0.98, -0.18, 0.58):
        b.tube((cx, -0.64, 1.32), (cx, 0.64, 1.32), 0.024, "mk_hazard_yellow", segs=10)
    # Caged Fresnel amber warning strobe on top rail
    t3.add_fresnel_strobe_beacon(ad, center=(-0.18, 0.0, 1.335), radius=0.062, height=0.16, guard_posts=4)

    # 3. Rear pressurized cryo manifold cabinet (+X end): Tier-3 valves, flanged elbow, gauges & recessed MFD!
    b.chamfer_box((0.92, 0.0, 0.84), (0.50, 1.10, 0.86), cut=0.03, mat="mk_armor_hull", bucket="plate")
    b.box((0.92, -0.56, 0.84), (0.42, 0.025, 0.72), "mk_steel_dark", bucket="mech")
    # Pressure manifold pipes connecting twin tanks into rear header w/ Tier-3 flanged elbows
    for sy in (-0.31, 0.31):
        b.tube((0.68, sy, tank_z), (0.90, sy, tank_z), 0.044, "mk_chrome", segs=14)
        b.flange_joint((0.76, sy, tank_z), (0.0, math.pi * 0.5, 0.0), 0.046, mat="mk_gunmetal", bolt_count=6)
    t3.add_flanged_pipe_elbow_manifold(ad, center=(0.92, -0.42, 0.92), pipe_r=0.038, bend_r=0.095, angle_deg=90.0, bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((0.92, -0.45, 0.92), (0.92, 0.45, 0.92), 0.042, "mkh_brass_copper", segs=14)
    # Twin Tier-3 shutoff handwheel valves & 3 glowing pressure gauges on -Y operator side
    t3.add_rotary_handwheel_valve(ad, center=(0.80, -0.58, 0.68), radius=0.10, spokes=5, stem_h=0.08, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
    t3.add_rotary_handwheel_valve(ad, center=(1.04, -0.58, 0.68), radius=0.10, spokes=5, stem_h=0.08, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue")
    for gi, gx in enumerate((0.78, 0.92, 1.06)):
        gcol = ("mk_emissive_cyan", "mkh_emissive_green", "mk_emissive_amber")[gi]
        b.pressure_gauge((gx, -0.58, 1.04), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.052, glow_mat=gcol)
    # Side signage plates & Tier-3 hooded recessed diagnostic MFD
    b.atlas_quad((-0.18, -0.652, 0.56), 0.64, 0.24, atlas="signage", region="mag_lock_deck", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(ad, center=(0.92, +0.558, 0.92), width=0.40, height=0.30, depth=0.042, tile="reactor_core", hood_depth=0.028, rot=(0.0, 0.0, math.pi))

    # 4. Rear motorized umbilical hose reel mounted proudly on +X outer face with 7-turn helical cryo hose + braided loom!
    reel_c = (1.26, 0.0, 0.86)
    for sy_fl in (-0.22, 0.22):
        b.cylinder((reel_c[0], reel_c[1] + sy_fl, reel_c[2]), 0.25, 0.022, "mk_gunmetal", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((reel_c[0], reel_c[1] + sy_fl, reel_c[2]), 0.27, 0.23, 0.032, "mk_hazard_yellow", segs=22, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder(reel_c, 0.105, 0.48, "mk_steel_dark", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.helical_coil(reel_c, coil_r=0.17, height=0.38, turns=7.0, tube_r=0.023, steps_per_turn=20, ring_segs=10, mat="mkh_rubber_tire", rot=(math.pi * 0.5, 0.0, 0.0))
    # Trailing braided umbilical loom sweeping smoothly to side holster & brass quick-disconnect coupler
    t3.add_braided_hose_loom(
        ad, p0=(1.26, -0.20, 0.70), p1=(1.36, -0.46, 0.46), p2=(0.88, -0.64, 0.52), p3=(0.62, -0.58, 0.94),
        radius=0.020, strands=2, segs=20, ring_segs=10, n_clamps=2,
    )
    b.cylinder((0.62, -0.58, 1.02), 0.040, 0.16, "mkh_brass_copper", segs=14, bucket="mech")
    b.cylinder((0.62, -0.58, 1.13), 0.026, 0.08, "mk_chrome", segs=12, bucket="fine")


def build_mkh_mobile_boarding_gantry(b: HangarArmoryBuilder) -> None:
    """2. Tier-3 AAA Articulated wheeled aerospace crew boarding stairs (3.2m height) with ribbed anti-slip
    grate treads, telescoping elevation pistons, louver/breaker cabinet, gussets & Fresnel docking strobe."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    wheel_r = 0.20
    deck_z = 2.28     # Boarding platform floor height (handrail crown = 3.22m!)
    rail_h = 0.94
    stair_w = 1.16

    # 1. Heavy steel lower mobile bogie chassis (Y = -1.90 .. +1.65, Z = 0.28) + 4 industrial wheels
    for sy in (-1.45, 1.25):
        b.cylinder((0.0, sy, wheel_r), 0.038, 1.48, "mk_gunmetal", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for sx in (-0.72, 0.72):
            b.industrial_wheel((sx, sy, wheel_r), radius=wheel_r, width=0.14, axis="X", rim_mat="mk_hazard_yellow", n_lugs=14)
    for sx in (-0.56, 0.56):
        b.ibeam((sx, -1.78, 0.30), (sx, 1.56, 0.30), depth=0.15, flange_w=0.10, web_t=0.024, flange_t=0.026, mat="mk_steel_frame", roll_deg=90.0)
    for sy in (-1.70, -0.85, 0.0, 0.85, 1.50):
        b.box((0.0, sy, 0.30), (1.16, 0.10, 0.12), "mk_gunmetal", bucket="mech")
    b.hazard_stripe_bar((0.0, -1.80, 0.30), length=1.32, height=0.11, depth=0.06, n_stripes=8, axis="X")
    b.hazard_stripe_bar((0.0, +1.58, 0.30), length=1.32, height=0.11, depth=0.06, n_stripes=8, axis="X")

    # 4 deployed hydraulic/screw outrigger stabilizer jacks grounded cleanly at Z = 0.0!
    for sx in (-0.82, 0.82):
        for sy in (-1.66, 1.42):
            b.box((sx * 0.84, sy, 0.30), (0.34, 0.12, 0.11), "mk_steel_frame", bucket="mech")
            b.cylinder((sx, sy, 0.30), 0.048, 0.24, "mk_hazard_yellow", segs=14, bucket="mech")
            b.cylinder((sx, sy, 0.12), 0.026, 0.20, "mk_chrome", segs=12, bucket="smooth")
            b.chamfer_box((sx, sy, 0.018), (0.19, 0.19, 0.036), cut=0.024, mat="mk_gunmetal", bucket="fine")

    # 2. Rear structural support tower, bolted gussets & dual Tier-3 telescoping elevation pistons under boarding deck
    for sx in (-0.54, 0.54):
        b.ibeam((sx, 0.72, 0.36), (sx, 0.72, deck_z - 0.06), depth=0.13, flange_w=0.10, web_t=0.022, flange_t=0.024, mat="mk_steel_frame")
        b.ibeam((sx, 1.42, 0.36), (sx, 1.42, deck_z - 0.06), depth=0.13, flange_w=0.10, web_t=0.022, flange_t=0.024, mat="mk_steel_frame")
        b.beam((sx, 0.72, 0.42), (sx, 1.42, deck_z - 0.14), 0.055, 0.055, "mk_gunmetal", bucket="mech")
        b.beam((sx, 1.42, 0.42), (sx, 0.72, deck_z - 0.14), 0.055, 0.055, "mk_gunmetal", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(sx, 0.80, deck_z - 0.28), length=0.22, height=0.22, thick=0.018, flange_w=0.052, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, -0.35, 0.36), p1=(sx, 0.46, 1.72), barrel_r=0.048, extend_frac=0.50, stages=2)
    for tx in (-0.42, 0.42):
        t3.add_tie_down_d_ring_recess(a, center=(tx, -1.68, 0.365), size=0.14, depth=0.024, ring_r=0.038)

    # Under-stair hydraulics & battery equipment locker cabinet + Tier-3 louvers, breaker panel & Hangar signage
    b.chamfer_box((0.0, 1.06, 0.92), (0.98, 0.64, 1.12), cut=0.025, mat="mk_armor_hull", bucket="plate")
    t3.add_angled_louver_vent_grille(a, center=(0.0, 1.385, 0.92), width=0.72, height=0.58, depth=0.048, blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.495, 1.06, 0.68), width=0.32, height=0.24, depth=0.036, cols=4, rows=2, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(+0.495, 1.06, 0.68), width=0.26, height=0.22, depth=0.072, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    b.atlas_quad((-0.50, 1.06, 1.08), 0.52, 0.22, atlas="signage", region="hangar_bay_01", facing="-X")
    b.atlas_quad((+0.50, 1.06, 1.08), 0.52, 0.22, atlas="signage", region="hangar_bay_01", facing="+X")

    # 3. Dual heavy chamfered stair stringers + 11 ribbed 3D perforated_grate anti-slip steps!
    y_bot, z_bot = -1.75, 0.18
    y_top, z_top = 0.58, deck_z
    for sx in (-stair_w * 0.5 - 0.035, stair_w * 0.5 + 0.035):
        b.beam((sx, y_bot, z_bot + 0.08), (sx, y_top, z_top - 0.06), 0.068, 0.24, "mk_armor_hull", bucket="plate")
        b.beam((sx, y_bot + 0.04, z_bot - 0.04), (sx, y_top + 0.04, z_top - 0.18), 0.042, 0.06, "mk_hazard_yellow", bucket="mech")

    n_steps = 11
    for si in range(n_steps):
        t = (si + 0.5) / n_steps
        sy = y_bot + t * (y_top - y_bot)
        sz = z_bot + t * (z_top - z_bot)
        b.perforated_grate((0.0, sy, sz), stair_w - 0.04, 0.24, thick=0.030, cell_x=0.16, cell_y=0.08, bar_t=0.012, mat="mk_grate", frame_mat="mk_gunmetal")
        # High-visibility yellow safety nosing lip on front edge of every tread
        b.box((0.0, sy - 0.125, sz + 0.008), (stair_w - 0.02, 0.026, 0.028), "mk_hazard_yellow", bucket="fine")
        # Under-step cyan guide LED on alternating risers
        if si % 2 == 0:
            b.box((0.0, sy - 0.11, sz - 0.022), (stair_w * 0.65, 0.012, 0.010), "mk_emissive_cyan", bucket="raw")

    # 4. Top boarding landing platform (Y = 0.58..1.74, Z = deck_z) + cushioned ship-docking bumper collar!
    b.chamfer_box((0.0, 1.16, deck_z - 0.055), (stair_w + 0.18, 1.18, 0.11), cut=0.02, mat="mk_steel_frame", bucket="plate")
    b.perforated_grate((0.0, 1.16, deck_z + 0.006), stair_w + 0.06, 1.06, thick=0.032, cell_x=0.18, cell_y=0.16, bar_t=0.014, mat="mk_grate", frame_mat="mk_gunmetal")
    # Cushioned rubber ship-hull docking collar at +Y front edge (prevents scratching starship hull!)
    b.contoured_cushion((0.0, 1.80, deck_z + 0.02), width=stair_w + 0.26, depth=0.16, thick=0.16, bolster_h=0.02, mat="mkh_rubber_tire")
    for sx in (-stair_w * 0.5 - 0.08, stair_w * 0.5 + 0.08):
        b.contoured_cushion((sx, 1.80, deck_z + 0.48), width=0.16, depth=0.16, thick=0.82, bolster_h=0.02, mat="mkh_rubber_tire")

    # 5. Folding tubular safety handrails, vertical stanchions, kickplates & docking flood beacon
    for sx in (-stair_w * 0.5 - 0.04, stair_w * 0.5 + 0.04):
        # Inclined stair rail posts (4 along stairs)
        for pi in range(4):
            t = pi / 3.0
            py = y_bot + 0.06 + t * (y_top - y_bot - 0.06)
            pz = z_bot + 0.08 + t * (z_top - z_bot - 0.08)
            b.cylinder((sx, py, pz + rail_h * 0.5), 0.020, rail_h, "mk_steel_frame", segs=10, bucket="smooth")
            b.box((sx, py, pz + 0.04), (0.065, 0.065, 0.025), "mk_gunmetal", bucket="fine")
        # Top handrail + mid-rail running continuously up stairs and around top deck
        for dz in (rail_h, rail_h * 0.52):
            pts_rail = [
                Vector((sx, y_bot + 0.04, z_bot + 0.08 + dz)),
                Vector((sx, y_top, deck_z + dz)),
                Vector((sx, 1.72, deck_z + dz)),
            ]
            b.sweep_polyline(pts_rail, radius=0.022 if dz == rail_h else 0.015, ring_segs=10, mat="mk_hazard_yellow" if dz == rail_h else "mk_chrome", bucket="smooth")
        # Platform stanchions + kickplate
        for py in (1.16, 1.68):
            b.cylinder((sx, py, deck_z + rail_h * 0.5), 0.020, rail_h, "mk_steel_frame", segs=10, bucket="smooth")
        b.box((sx, 1.16, deck_z + 0.09), (0.024, 1.14, 0.14), "mk_armor_hull", bucket="fine")
    # Overhead caged Fresnel docking safety strobe on starboard deck post
    t3.add_fresnel_strobe_beacon(a, center=(stair_w * 0.5 + 0.04, 1.68, deck_z + rail_h + 0.02), radius=0.056, height=0.14, guard_posts=4)


def build_mkh_thruster_service_cradle(b: HangarArmoryBuilder) -> None:
    """3. Tier-3 AAA Heavy steel roll-around engine maintenance dolly holding a sculpted removed sci-fi
    turbine/ion thruster assembly w/ gusseted yokes, recessed MFD telemetry box & braided diagnostic looms."""
    ad = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    caster_drop = 0.065 + 0.095 * 2.0  # 0.255m
    frame_z = caster_drop + 0.06

    # 1. Heavy welded roll-around tubular/I-beam dolly frame on 4 locking swivel casters
    for sx in (-0.88, 0.88):
        for sy in (-0.64, 0.64):
            b.caster_wheel((sx, sy, caster_drop), wheel_r=0.095, wheel_w=0.064, swivel_deg=(18.0 if sx < 0 else -12.0))
    for sy in (-0.64, 0.64):
        b.ibeam((-1.04, sy, frame_z), (1.04, sy, frame_z), depth=0.12, flange_w=0.09, web_t=0.022, flange_t=0.024, mat="mk_steel_frame", roll_deg=90.0)
    for sx in (-0.98, -0.35, 0.35, 0.98):
        b.box((sx, 0.0, frame_z), (0.09, 1.32, 0.10), "mk_gunmetal", bucket="mech")
    # Lower perforated drip/tool tray + push handle bar at +X
    b.perforated_grate((0.0, 0.0, frame_z + 0.045), 1.84, 1.16, thick=0.026, cell_x=0.18, cell_y=0.14, bar_t=0.012, mat="mk_grate", frame_mat="mk_gunmetal")
    b.hazard_stripe_bar((-1.06, 0.0, frame_z), length=1.32, height=0.10, depth=0.055, n_stripes=8, axis="Y")
    for sy in (-0.52, 0.52):
        b.tube((1.02, sy, frame_z + 0.04), (1.18, sy, 1.05), 0.022, "mk_hazard_yellow", segs=10)
    b.tube((1.18, -0.54, 1.05), (1.18, 0.54, 1.05), 0.024, "mkh_rubber_tire", segs=12)

    # Twin heavy padded A-frame engine mounting yokes cradling the thruster at Z = 1.14
    eng_z = 1.14
    for sx in (-0.52, 0.52):
        for sy in (-1.0, 1.0):
            b.beam((sx, sy * 0.62, frame_z + 0.05), (sx, sy * 0.42, eng_z - 0.14), 0.075, 0.075, "mk_hazard_yellow", bucket="mech")
            b.beam((sx, sy * 0.42, eng_z - 0.14), (sx, sy * 0.42, eng_z + 0.08), 0.085, 0.085, "mk_gunmetal", bucket="mech")
            b.clevis_yoke((sx, sy * 0.44, eng_z + 0.06), rot=(0.0, 0.0, 0.0), width=0.16, depth=0.14, pin_r=0.026, mat="mk_steel_frame")
        # Lower curved U-cradle arc + rubber saddle pads
        b.ring((sx, 0.0, eng_z), 0.52, 0.46, 0.085, "mk_gunmetal", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 2. SCULPTED REMOVED SCI-FI TURBINE / ION THRUSTER CORE (X = -0.98 .. +0.92, centered at Z = 1.14)
    # Multi-stepped machined compressor & combustion casing via lathe along X!
    casing_prof = [
        (0.42, -0.96), (0.48, -0.90), (0.49, -0.58), (0.44, -0.48),
        (0.39, -0.34), (0.39, +0.26), (0.45, +0.38), (0.45, +0.62),
        (0.38, +0.76), (0.32, +0.86),
    ]
    b.lathe(casing_prof, center=(0.0, 0.0, eng_z), segs=32, mat="mk_armor_hull", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)

    # Front intake shroud ring + exposed central nosecone spinner + 24 sculpted titanium stator/rotor fan blades!
    b.ring((-0.92, 0.0, eng_z), 0.48, 0.41, 0.14, "mk_gunmetal", segs=32, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.bolt_circle((-0.99, 0.0, eng_z), 0.445, 16, rot=(0.0, -math.pi * 0.5, 0.0), bolt_r=0.011, bolt_h=0.012, mat="mk_chrome")
    # Spinner cone + hub
    b.cylinder((-0.88, 0.0, eng_z), 0.14, 0.24, "mk_chrome", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), r_top=0.025)
    b.cylinder((-0.78, 0.0, eng_z), 0.16, 0.20, "mk_steel_dark", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    # 24 angled radial turbine fan/stator vanes inside front intake!
    for bi in range(24):
        a = 2.0 * math.pi * bi / 24
        y_m = math.cos(a) * 0.275
        z_m = eng_z + math.sin(a) * 0.275
        b.box((-0.84, y_m, z_m), (0.095, 0.25, 0.014), "mk_chrome" if bi % 2 == 0 else "mk_armor_hull", bucket="fine", rot=(a, 0.42, 0.0))

    # Mid-section exposed copper electromagnetic accelerator coils & bolted structural ribs
    for cx in (-0.28, -0.10, +0.08, +0.24):
        b.ring((cx, 0.0, eng_z), 0.44, 0.39, 0.075, "mkh_copper_coil", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for cx in (-0.42, +0.36, +0.60):
        b.flange_joint((cx, 0.0, eng_z), (0.0, math.pi * 0.5, 0.0), 0.34, mat="mk_gunmetal", bolt_count=12)

    # 6 external stainless & brass cryogenic fuel/coolant tubes wrapping the thruster casing!
    for ti in range(6):
        a = math.radians(25 + ti * 60)
        ca, sa = math.cos(a), math.sin(a)
        r_pipe = 0.465
        mat_p = "mkh_brass_copper" if ti % 2 == 0 else "mk_chrome"
        b.tube((-0.56, ca * r_pipe, eng_z + sa * r_pipe), (0.56, ca * r_pipe, eng_z + sa * r_pipe), 0.022, mat_p, segs=10)
        for fx in (-0.40, 0.0, 0.40):
            b.cylinder((fx, ca * r_pipe, eng_z + sa * r_pipe), 0.032, 0.030, "mk_gunmetal", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Rear multi-petal thrust-vectoring exhaust nozzle (16 overlapping chamfered petals + glowing cyan ion core!)
    for pi in range(16):
        a = 2.0 * math.pi * pi / 16
        ca, sa = math.cos(a), math.sin(a)
        b.box((0.86, ca * 0.34, eng_z + sa * 0.34), (0.28, 0.11, 0.024), "mk_steel_dark" if pi % 2 == 0 else "mk_gunmetal", bucket="fine", rot=(a + math.pi * 0.5, math.radians(-16), 0.0))
    b.cylinder((0.76, 0.0, eng_z), 0.24, 0.06, "mk_emissive_cyan", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. Side Tier-3 diagnostic telemetry box on cart + braided diagnostic lead looms + dolly tie-downs & gussets!
    for tx in (-0.84, 0.84):
        t3.add_tie_down_d_ring_recess(ad, center=(tx, 0.54, frame_z + 0.058), size=0.14, depth=0.024, ring_r=0.038)
        t3.add_gusset_bracket_rib(ad, center=(tx * 0.62, -0.58, frame_z + 0.06), length=0.18, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_recessed_hex_bolt_plate(ad, center=(0.0, 0.685, frame_z), width=0.52, height=0.09, thick=0.012, cols=4, rows=1, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_rivet_seam_strip(ad, p0=(-0.56, 0.0, eng_z + 0.45), p1=(0.56, 0.0, eng_z + 0.45), width=0.042, thick=0.008, pitch=0.11, up=(0.0, 0.0, 1.0))
    b.chamfer_box((-0.18, -0.68, frame_z + 0.32), (0.50, 0.26, 0.38), cut=0.02, mat="mk_steel_frame", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(ad, center=(-0.18, -0.812, frame_z + 0.34), width=0.40, height=0.28, depth=0.040, tile="hull_diag", hood_depth=0.026)
    t3.add_braided_hose_loom(
        ad, p0=(-0.08, -0.58, frame_z + 0.48), p1=(0.04, -0.62, 0.94), p2=(0.14, -0.52, 1.18), p3=(0.18, -0.44, 1.24),
        radius=0.015, strands=2, segs=16, ring_segs=10, n_clamps=2,
    )
    t3.add_braided_hose_loom(
        ad, p0=(-0.28, -0.58, frame_z + 0.48), p1=(-0.36, -0.64, 0.88), p2=(-0.32, -0.54, 1.06), p3=(-0.26, -0.45, 1.14),
        radius=0.015, strands=2, segs=16, ring_segs=10, n_clamps=2,
    )


def build_mkh_hydraulic_jack_stand_pair(b: HangarArmoryBuilder) -> None:
    """4. Tier-3 AAA Pair of heavy aerospace landing-gear tripod hydraulic service jack stands with
    3D threaded brass lift screws, machined anchor flanges, gussets, braided hoses & bolted reservoirs."""
    ad = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)

    def _single_jack(cx: float, cy: float, ext_h: float, yaw_deg: float) -> None:
        b.push_xform(Matrix.Translation(Vector((cx, cy, 0.0))) @ _rot_mat((0.0, 0.0, math.radians(yaw_deg))))
        base_r = 0.48
        hub_z = 0.82

        # 3 heavy triangular foot pads + radial base tie-beams + angled tripod legs
        foot_pts = []
        for i in range(3):
            a = math.radians(30 + i * 120)
            fx, fy = math.cos(a) * base_r, math.sin(a) * base_r
            foot_pts.append((fx, fy))
            # Wide ground shoe pad + rubber anti-slip sole + anchor ear
            b.chamfer_box((fx, fy, 0.022), (0.24, 0.22, 0.044), cut=0.03, mat="mk_gunmetal", bucket="mech", rot=(0.0, 0.0, a))
            b.box((fx, fy, 0.004), (0.22, 0.20, 0.008), "mkh_rubber_tire", bucket="fine", rot=(0.0, 0.0, a))
            b.bolt_row((fx - 0.06 * math.sin(a), fy + 0.06 * math.cos(a), 0.044), (fx + 0.06 * math.sin(a), fy - 0.06 * math.cos(a), 0.044), 2, radius=0.012, height=0.012, mat="mk_chrome")
            # Primary heavy angled tubular tripod leg rising to upper collar
            b.tube((fx, fy, 0.05), (math.cos(a) * 0.14, math.sin(a) * 0.14, hub_z), 0.036, "mk_hazard_yellow", segs=14)
            # Lower radial gusset strut to central cylinder foot
            b.beam((fx * 0.88, fy * 0.88, 0.09), (0.0, 0.0, 0.14), 0.048, 0.052, "mk_steel_frame", bucket="mech")
            # Mid-height triangulated collar strut
            b.tube((fx * 0.56, fy * 0.56, 0.44), (0.0, 0.0, 0.46), 0.022, "mk_gunmetal", segs=10)

        # Perimeter triangular base tie-bars & caster dolly wheels for positioning
        for i in range(3):
            p0, p1 = foot_pts[i], foot_pts[(i + 1) % 3]
            b.tube((p0[0], p0[1], 0.085), (p1[0], p1[1], 0.085), 0.022, "mk_steel_frame", segs=10)
            b.tube((p0[0] * 0.56, p0[1] * 0.56, 0.44), (p1[0] * 0.56, p1[1] * 0.56, 0.44), 0.018, "mk_gunmetal", segs=10)

        # Central hydraulic ram barrel + machined anchor flange + upper flanged guide collar + 8 hex bolts
        b.cylinder((0.0, 0.0, 0.48), 0.115, 0.82, "mk_armor_hull", segs=22, bucket="smooth")
        b.cylinder((0.0, 0.0, 0.84), 0.165, 0.10, "mk_gunmetal", segs=22, bucket="mech")
        b.bolt_circle((0.0, 0.0, 0.895), 0.138, 8, bolt_r=0.011, bolt_h=0.012, mat="mk_chrome")
        t3.add_machined_anchor_flange(ad, center=(0.0, 0.0, 0.08), outer_r=0.165, inner_r=0.115, height=0.085, bolt_count=6, gusset_count=3)

        # Side manual hydraulic hand-pump assembly, bolted reservoir tank, lever & braided hydraulic hose loom
        b.chamfer_box((0.18, -0.06, 0.44), (0.14, 0.16, 0.34), cut=0.018, mat="mk_steel_frame", bucket="mech")
        t3.add_recessed_hex_bolt_plate(ad, center=(0.252, -0.06, 0.44), width=0.12, height=0.22, thick=0.008, cols=2, rows=2, bolt_r=0.005, rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((0.22, -0.14, 0.52), 0.022, 0.24, "mk_chrome", segs=12, bucket="smooth")
        # Angled pump handle lever with rubber grip
        b.tube((0.22, -0.14, 0.62), (0.44, -0.26, 0.88), 0.016, "mk_chrome", segs=10)
        b.tube((0.36, -0.22, 0.78), (0.46, -0.28, 0.90), 0.022, "mkh_rubber_tire", segs=10)
        b.pressure_gauge((0.18, -0.15, 0.66), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.044, glow_mat="mk_emissive_amber")
        t3.add_braided_hose_loom(
            ad, p0=(0.16, -0.04, 0.32), p1=(0.14, -0.16, 0.22), p2=(0.08, -0.16, 0.18), p3=(0.04, -0.11, 0.18),
            radius=0.011, strands=2, segs=12, ring_segs=8, n_clamps=1,
        )

        # Sculpted 3D helical threaded brass acme lift screw rising from Z=0.88 to ext_h!
        screw_len = max(0.28, ext_h - 0.88)
        b.screw_thread((0.0, 0.0, 0.88 + screw_len * 0.5), radius=0.068, height=screw_len, turns=max(8, int(screw_len * 26)), mat="mkh_brass_copper")
        # Spoked mechanical safety lock-collar nut spun down onto collar
        b.ring((0.0, 0.0, 0.96), 0.125, 0.068, 0.064, "mk_accent_red", segs=18, bucket="mech")
        for si in range(4):
            sa = math.radians(45 + si * 90)
            b.tube((math.cos(sa) * 0.10, math.sin(sa) * 0.10, 0.96), (math.cos(sa) * 0.20, math.sin(sa) * 0.20, 0.96), 0.014, "mk_chrome", segs=10)

        # Forged concave aircraft jacking saddle pad at top (ext_h)
        b.cylinder((0.0, 0.0, ext_h + 0.025), 0.105, 0.055, "mk_gunmetal", segs=18, bucket="mech")
        b.chamfer_box((0.0, 0.0, ext_h + 0.075), (0.24, 0.18, 0.065), cut=0.018, mat="mk_steel_frame", bucket="mech")
        for sx_e in (-0.11, 0.11):
            b.box((sx_e, 0.0, ext_h + 0.125), (0.036, 0.17, 0.068), "mk_hazard_yellow", bucket="fine")
        b.box((0.0, 0.0, ext_h + 0.110), (0.18, 0.15, 0.016), "mkh_rubber_tire", bucket="fine")
        # Stenciled warning badge on side of hydraulic housing
        b.atlas_quad((0.0, -0.122, 0.52), 0.18, 0.09, atlas="signage", region="hazard_trim", facing="-Y")
        b.pop_xform()

    # Pair of heavy jack stands arranged naturally side-by-side at staggered operational heights!
    _single_jack(-0.56, 0.06, ext_h=1.24, yaw_deg=14.0)
    _single_jack(+0.56, -0.06, ext_h=1.48, yaw_deg=-22.0)


def build_mkh_mobile_power_apu_cart(b: HangarArmoryBuilder) -> None:
    """5. Tier-3 AAA Compact wheeled Auxiliary Power Unit (APU) ground generator cart (100% opaque Nanite)
    with recessed hooded MFD console, breaker panel, louver radiator bays, cooling fins, and coiled umbilicals."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    wheel_r = 0.21
    deck_z = 0.30

    # 1. Heavy steel chassis + 4 treaded GSE wheels + folding front tow tongue (-X)
    for sx in (-0.72, 0.72):
        b.cylinder((sx, 0.0, wheel_r), 0.038, 1.24, "mk_gunmetal", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for sy in (-0.58, 0.58):
            b.industrial_wheel((sx, sy, wheel_r), radius=wheel_r, width=0.15, axis="Y", rim_mat="mk_hazard_yellow", n_lugs=16)
    b.chamfer_box((0.0, 0.0, deck_z), (2.12, 1.12, 0.12), cut=0.03, mat="mk_gunmetal", bucket="plate")
    b.hazard_stripe_bar((-1.08, 0.0, deck_z), length=1.10, height=0.11, depth=0.06, n_stripes=8, axis="Y")
    b.hazard_stripe_bar((+1.08, 0.0, deck_z), length=1.10, height=0.11, depth=0.06, n_stripes=8, axis="Y")
    # Front tow tongue + structural hitch gussets
    b.beam((-1.06, -0.24, deck_z - 0.02), (-1.66, 0.0, 0.38), 0.038, 0.038, "mk_hazard_yellow", bucket="mech")
    b.beam((-1.06, +0.24, deck_z - 0.02), (-1.66, 0.0, 0.38), 0.038, 0.038, "mk_hazard_yellow", bucket="mech")
    b.ring((-1.72, 0.0, 0.38), 0.078, 0.044, 0.032, "mk_chrome", segs=16, bucket="mech")
    for sy_g in (-0.24, 0.24):
        t3.add_gusset_bracket_rib(a, center=(-1.04, sy_g, deck_z + 0.06), length=0.18, height=0.16, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi))

    # 2. Sloped chamfered armored APU generator enclosure (X = -0.96 .. +0.74, Z = 0.36 .. 1.22)
    pts_body = [
        (-0.96, 0.36), (+0.76, 0.36), (+0.76, 1.14), (+0.62, 1.24),
        (-0.78, 1.24), (-0.96, 1.04),
    ]
    b.extrude_poly(pts_body, 1.02, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="plate")
    # High-visibility yellow/orange service accent band & overhead recessed tie-down D-rings
    b.box((-0.10, 0.0, 0.44), (1.76, 1.05, 0.09), "mk_hazard_yellow", bucket="mech")
    for sx in (-0.64, 0.48):
        for sy in (-0.38, 0.38):
            t3.add_tie_down_d_ring_recess(a, center=(sx, sy, 1.235), size=0.15, depth=0.028, ring_r=0.042)
    # Aerospace lap-joint rivet seam strips along upper & lower hull flanks
    for sy_s in (-1.0, 1.0):
        t3.add_rivet_seam_strip(a, p0=(-0.82, sy_s * 0.514, 1.16), p1=(0.64, sy_s * 0.514, 1.16), width=0.040, thick=0.008, pitch=0.11, up=(0.0, sy_s, 0.0))
        t3.add_rivet_seam_strip(a, p0=(-0.88, sy_s * 0.514, 0.52), p1=(0.70, sy_s * 0.514, 0.52), width=0.038, thick=0.008, pitch=0.11, up=(0.0, sy_s, 0.0))

    # 3. Twin side Tier-3 recessed aerodynamic radiator louver banks + access latches & knuckle hinge (-Y & +Y!)
    for sy_s in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0) if sy_s < 0 else (0.0, 0.0, math.pi)
        t3.add_angled_louver_vent_grille(
            a, center=(-0.44, sy_s * 0.515, 0.84), width=0.74, height=0.52, depth=0.062,
            blade_count=7, angle_deg=28.0, rot=rot_y,
        )
        t3.add_compression_latch_handle(
            a, center=(-0.02, sy_s * 0.518, 0.84), width=0.11, height=0.16, depth=0.032, rot=rot_y,
        )
    t3.add_hinge_knuckle_pin(
        a, center=(-0.84, -0.515, 0.84), length=0.38, leaf_w=0.065, leaf_t=0.012,
        knuckle_r=0.016, knuckles=5, rot=(0.0, 0.0, 0.0),
    )
    # Front intake louver grille + stacked copper-pipe cooling heatsink at -X nose
    t3.add_angled_louver_vent_grille(
        a, center=(-0.965, 0.0, 0.72), width=0.72, height=0.44, depth=0.056,
        blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5),
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.16, 0.28, 1.25), width=0.46, depth=0.22, height=0.14, fin_count=12,
        rot=(0.0, 0.0, 0.0),
    )

    # 4. Tier-3 Recessed Hooded Operator MFD Console & Breaker Panel on -Y side (100% OPAQUE — ZERO mk_glass!)
    b.chamfer_box((0.34, -0.495, 0.84), (0.68, 0.06, 0.58), cut=0.02, mat="mk_steel_dark", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        a, center=(0.24, -0.528, 0.90), width=0.42, height=0.30, depth=0.052,
        tile="reactor_core", hood_depth=0.036, rot=(0.0, 0.0, 0.0),
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.56, -0.526, 0.88), width=0.18, height=0.28, depth=0.034,
        cols=3, rows=2, rot=(0.0, 0.0, 0.0),
    )
    b.cylinder((0.12, -0.546, 0.66), 0.026, 0.030, "mk_accent_red", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for li, lcol in enumerate(("mkh_emissive_green", "mk_emissive_cyan", "mk_emissive_amber")):
        b.cylinder((0.24 + li * 0.07, -0.540, 0.66), 0.013, 0.016, lcol, segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # High-voltage warning plate + bolted inspection plate & fuel valve on +Y back side
    b.atlas_quad((0.32, +0.525, 0.96), 0.56, 0.24, atlas="signage", region="danger_high_voltage", facing="+Y")
    t3.add_recessed_hex_bolt_plate(a, center=(0.32, +0.515, 0.66), width=0.44, height=0.22, thick=0.016, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(a, center=(0.64, +0.52, 0.66), radius=0.085, spokes=5, stem_h=0.08, rot=(-math.pi * 0.5, 0.0, 0.0))

    # 5. Top stainless exhaust muffler drum, flanged elbow manifold, heat-shield stack & armored Fresnel strobe
    b.cylinder((-0.36, 0.16, 1.32), 0.12, 0.68, "mk_gunmetal", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_flanged_pipe_elbow_manifold(a, center=(-0.62, 0.16, 1.24), pipe_r=0.048, bend_r=0.12, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi))
    b.cylinder((-0.06, 0.16, 1.54), 0.052, 0.42, "mk_chrome", segs=16, bucket="smooth")
    for ci in range(4):
        b.ring((-0.06, 0.16, 1.38 + ci * 0.09), 0.086, 0.074, 0.014, "mk_steel_dark", segs=16, bucket="fine")
    for vi in range(8):
        va = 2.0 * math.pi * vi / 8
        b.tube((-0.06 + math.cos(va) * 0.080, 0.16 + math.sin(va) * 0.080, 1.36),
               (-0.06 + math.cos(va) * 0.080, 0.16 + math.sin(va) * 0.080, 1.66), 0.006, "mk_steel_dark", segs=6)
    b.cylinder((-0.06, 0.16, 1.76), 0.064, 0.014, "mk_gunmetal", segs=16, bucket="fine", rot=(0.0, math.radians(-18), 0.0))
    # Armored 360-deg Fresnel warning strobe beacon (100% opaque Nanite-safe, crown at Z=1.48 <= 1.79m)
    t3.add_fresnel_strobe_beacon(a, center=(0.52, -0.18, 1.24), radius=0.082, height=0.22, guard_posts=4)

    # 6. Rear NEMA junction box + twin coiled umbilical aircraft power cables & multipin plugs (+X deck)!
    t3.add_cable_gland_junction_box(
        a, center=(0.765, 0.0, 0.96), width=0.34, height=0.26, depth=0.08,
        glands_bottom=4, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5),
    )
    for sy_c, c_mat in ((-0.28, "mkh_rubber_tire"), (+0.28, "mk_accent_paint")):
        b.box((0.88, sy_c, 0.88), (0.26, 0.16, 0.045), "mk_gunmetal", bucket="mech")
        b.helical_coil((0.90, sy_c, 0.72), coil_r=0.16, height=0.26, turns=5.5, tube_r=0.022, steps_per_turn=18, ring_segs=10, mat=c_mat, rot=(0.0, math.pi * 0.5, 0.0))
        b.bezier_hose(
            (0.76, sy_c, 0.52), (1.06, sy_c * 1.35, 0.44), (1.08, sy_c * 1.15, 0.88), (0.94, sy_c, 1.06),
            radius=0.022, segs=16, ring_segs=10, mat=c_mat, clamp_mat="mk_chrome", n_clamps=2,
        )
        b.cylinder((0.94, sy_c, 1.12), 0.042, 0.14, "mk_hazard_yellow", segs=14, bucket="mech")
        b.cylinder((0.94, sy_c, 1.21), 0.030, 0.05, "mkh_brass_copper", segs=12, bucket="fine")


def build_mkh_ordnance_loader_pallet(b: HangarArmoryBuilder) -> None:
    """6. Tier-3 AAA Low-profile armored weapons/missile transport cradle holding two sleek chamfered
    sci-fi air-to-space missiles on telescoping lift rails w/ opaque baffled IR seekers (ZERO glass!) & tie-downs."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    wheel_r = 0.14
    deck_z = 0.24

    # 1. Heavy armored low-profile skid pallet with forklift pockets, tie-downs & 4 wide-track solid rollers
    for sx in (-0.92, 0.92):
        for sy in (-0.54, 0.54):
            b.industrial_wheel((sx, sy, wheel_r), radius=wheel_r, width=0.13, axis="Y", rim_mat="mkh_olive_drab", n_lugs=12)
    b.chamfer_box((0.0, 0.0, deck_z), (2.44, 1.36, 0.14), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    b.perforated_grate((0.0, 0.0, deck_z + 0.075), 2.24, 1.16, thick=0.026, cell_x=0.20, cell_y=0.16, bar_t=0.014, mat="mk_grate", frame_mat="mk_steel_frame")
    # Recessed yellow-trimmed forklift pockets on both -Y and +Y sides + bolted inspection plates
    for sx in (-0.42, 0.42):
        b.box((sx, 0.0, deck_z - 0.01), (0.28, 1.40, 0.095), "mk_steel_dark", bucket="mech")
        for sy_s in (-0.69, 0.69):
            b.box((sx, sy_s, deck_z + 0.045), (0.32, 0.025, 0.022), "mk_hazard_yellow", bucket="fine")
    for sy_b, rx_rot in ((-0.682, math.pi * 0.5), (0.682, -math.pi * 0.5)):
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, sy_b, deck_z), width=0.38, height=0.10, thick=0.010, cols=3, rows=1, bolt_r=0.006, rot=(rx_rot, 0.0, 0.0))
    # Corner recessed tie-down D-rings & front/rear hazard bumpers
    for sx in (-1.24, 1.24):
        b.hazard_stripe_bar((sx, 0.0, deck_z), length=1.22, height=0.11, depth=0.055, n_stripes=8, axis="Y")
    for sx in (-1.08, 1.08):
        for sy in (-0.56, 0.56):
            t3.add_tie_down_d_ring_recess(a, center=(sx, sy, deck_z + 0.078), size=0.15, depth=0.026, ring_r=0.042)

    # 2. Tier-3 telescoping hydraulic scissor-lift rails & padded U-cradle missile clamps with brass locking pins
    cradle_z = 0.72
    for sy in (-0.36, 0.36):
        t3.add_telescoping_hydraulic_piston(a, p0=(-0.62, sy, deck_z + 0.08), p1=(-0.32, sy, cradle_z - 0.18), barrel_r=0.036, extend_frac=0.48, stages=2)
        t3.add_telescoping_hydraulic_piston(a, p0=(+0.62, sy, deck_z + 0.08), p1=(+0.32, sy, cradle_z - 0.18), barrel_r=0.036, extend_frac=0.48, stages=2)
        # Longitudinal missile launch/transport rail
        b.ibeam((-0.96, sy, cradle_z - 0.22), (0.96, sy, cradle_z - 0.22), depth=0.10, flange_w=0.12, web_t=0.022, flange_t=0.022, mat="mk_steel_frame", roll_deg=90.0)
        # 3 sculpted padded U-clamp cradles per missile with brass quick-release pins & compression clamp latches!
        for cx in (-0.64, 0.0, 0.64):
            b.chamfer_box((cx, sy, cradle_z - 0.13), (0.12, 0.36, 0.12), cut=0.018, mat="mk_gunmetal", bucket="mech")
            b.ring((cx, sy, cradle_z + 0.04), 0.185, 0.155, 0.068, "mkh_rubber_tire", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((cx, sy, cradle_z + 0.04), 0.205, 0.184, 0.042, "mk_hazard_yellow", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((cx, sy + 0.20, cradle_z + 0.04), 0.018, 0.09, "mkh_brass_copper", segs=10, bucket="fine")
            b.ring((cx, sy + 0.20, cradle_z + 0.10), 0.028, 0.016, 0.010, "mk_accent_red", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_compression_latch_handle(a, center=(0.0, sy + (0.202 if sy > 0 else -0.202), cradle_z - 0.13), width=0.072, height=0.088, depth=0.020, rot=(0.0, 0.0, math.pi if sy > 0 else 0.0))

    # 3. TWO SLEEK SCULPTED SCI-FI AIR-TO-SPACE MISSILES / TORPEDOES (2.36m long, facing -X nose!)
    mis_prof = [
        (0.012, -1.18), (0.055, -1.12), (0.108, -1.00), (0.145, -0.82),
        (0.155, -0.62), (0.155, +0.90), (0.132, +1.04), (0.148, +1.14), (0.118, +1.16),
    ]
    for sy in (-0.36, 0.36):
        mz = cradle_z + 0.04
        # Main aerodynamic missile body
        b.lathe(mis_prof, center=(0.0, sy, mz), segs=24, mat="mkh_olive_drab", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
        # Opaque baffled optical infrared seeker lens at nose tip (-X, ZERO mk_glass!)
        t3.add_holo_projector_emitter_lens(
            a, center=(-1.12, sy, mz), radius=0.052, height=0.048,
            rot=(0.0, -math.pi * 0.5, 0.0), housing_mat="gunmetal", baffle_mat="dark",
            ring_mat="chrome", emitter_mat="emi_red",
        )
        # Live-ordnance yellow warhead band & crimson arming collar
        b.ring((-0.52, sy, mz), 0.160, 0.152, 0.095, "mk_hazard_yellow", segs=24, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-0.78, sy, mz), 0.158, 0.150, 0.042, "mk_accent_red", segs=24, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+0.28, sy, mz), 0.160, 0.152, 0.055, "mk_gunmetal", segs=24, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # 4 swept forward guidance canards (X = -0.70)
        canard_pts = [(-0.14, 0.0), (0.12, 0.0), (0.10, 0.16), (-0.02, 0.14)]
        for ci in range(4):
            ang = math.radians(45 + ci * 90)
            b.push_xform(Matrix.Translation(Vector((-0.70, sy, mz))) @ _rot_mat((ang, 0.0, 0.0)))
            b.extrude_poly(canard_pts, 0.016, axis="Y", center=(0.0, 0.0, 0.145), mat="mk_armor_hull", bucket="fine")
            b.pop_xform()
        # 4 large swept cruciform tail stabilizing fins (X = +0.86)
        fin_pts = [(-0.24, 0.0), (0.20, 0.0), (0.18, 0.25), (-0.06, 0.23)]
        for fi in range(4):
            ang = math.radians(45 + fi * 90)
            b.push_xform(Matrix.Translation(Vector((0.84, sy, mz))) @ _rot_mat((ang, 0.0, 0.0)))
            b.extrude_poly(fin_pts, 0.020, axis="Y", center=(0.0, 0.0, 0.142), mat="mk_gunmetal", bucket="fine")
            b.pop_xform()
        # Recessed dark rocket motor exhaust bell at +X tail
        b.cylinder((1.12, sy, mz), 0.105, 0.08, "mk_steel_dark", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((1.16, sy, mz), 0.082, 0.03, "mkh_copper_coil", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Side ordnance stencil plate & safety lockbox
    b.atlas_quad((0.0, -0.688, deck_z + 0.01), 0.52, 0.11, atlas="signage", region="restricted_access", facing="-Y")


def build_mkh_magnetic_wheel_chock_rack(b: HangarArmoryBuilder) -> None:
    """7. Tier-3 AAA Flight-deck safety caddy rack holding heavy yellow/black magnetic wheel chocks,
    glowing traffic marshalling wands, charger NEMA box, breaker panel & retractable safety stanchions."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    caster_drop = 0.065 + 0.075 * 2.0  # 0.215m
    base_z = caster_drop + 0.03

    # 1. Compact flight-deck mobile caddy frame on 4 locking casters w/ recessed deck tie-downs
    for sx in (-0.64, 0.64):
        for sy in (-0.30, 0.30):
            b.caster_wheel((sx, sy, caster_drop), wheel_r=0.075, wheel_w=0.052, swivel_deg=(12.0 if sx < 0 else -18.0))
    b.chamfer_box((0.0, 0.0, base_z), (1.56, 0.80, 0.065), cut=0.02, mat="mk_gunmetal", bucket="plate")
    b.perforated_grate((0.0, 0.0, base_z + 0.036), 1.44, 0.68, thick=0.022, cell_x=0.14, cell_y=0.12, bar_t=0.011, mat="mk_grate", frame_mat="mk_steel_frame")
    b.hazard_stripe_bar((0.0, -0.41, base_z), length=1.48, height=0.065, depth=0.035, n_stripes=10, axis="X")
    for tx in (-0.68, 0.68):
        t3.add_tie_down_d_ring_recess(a, center=(tx, 0.32, base_z + 0.042), size=0.12, depth=0.022, ring_r=0.032)
    t3.add_cable_gland_junction_box(a, center=(-0.27, 0.36, 0.56), width=0.24, height=0.18, depth=0.072, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.27, 0.355, 0.94), width=0.26, height=0.18, depth=0.034, cols=4, rows=2, rot=(0.0, 0.0, math.pi))
    t3.add_fresnel_strobe_beacon(a, center=(-0.72, 0.34, 1.24), radius=0.046, height=0.12, guard_posts=4)

    # Upright welded tubular rack uprights, mid-shelf & ergonomic push bar
    for sx in (-0.72, 0.18, 0.72):
        for sy in (-0.34, 0.34):
            h_top = 1.24 if sx <= 0.20 else 1.06
            b.tube((sx, sy, base_z + 0.02), (sx, sy, h_top), 0.020, "mk_steel_frame", segs=10)
    # Mid shelf for upper wheel chocks (X = -0.72 .. +0.18, Z = 0.72)
    b.chamfer_box((-0.27, 0.0, 0.72), (0.94, 0.72, 0.042), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.perforated_grate((-0.27, 0.0, 0.745), 0.86, 0.64, thick=0.018, cell_x=0.12, cell_y=0.12, bar_t=0.010, mat="mk_grate", frame_mat="mk_steel_frame")
    # Top rail, push handle (+X) & safety sign backboard (+Y rear)
    b.tube((-0.72, -0.34, 1.24), (0.18, -0.34, 1.24), 0.020, "mk_steel_frame", segs=10)
    b.tube((-0.72, +0.34, 1.24), (0.18, +0.34, 1.24), 0.020, "mk_steel_frame", segs=10)
    b.tube((-0.72, -0.34, 1.24), (-0.72, +0.34, 1.24), 0.020, "mk_steel_frame", segs=10)
    b.tube((0.72, -0.36, 1.06), (0.86, -0.36, 1.12), 0.018, "mk_hazard_yellow", segs=10)
    b.tube((0.72, +0.36, 1.06), (0.86, +0.36, 1.12), 0.018, "mk_hazard_yellow", segs=10)
    b.tube((0.86, -0.38, 1.12), (0.86, +0.38, 1.12), 0.022, "mkh_rubber_tire", segs=12)

    # Top safety signage board facing -Y
    b.chamfer_box((-0.27, 0.30, 1.18), (0.86, 0.04, 0.36), cut=0.012, mat="mk_armor_hull", bucket="mech")
    b.atlas_quad((-0.27, 0.276, 1.18), 0.78, 0.28, atlas="signage", region="mag_lock_deck", facing="-Y")

    # 2. FOUR HEAVY TRIANGULAR RIBBED YELLOW/BLACK MAGNETIC WHEEL CHOCKS (2 bottom, 2 mid-shelf)
    chock_prof = [(-0.16, 0.0), (0.16, 0.0), (0.14, 0.05), (0.04, 0.23), (-0.04, 0.23), (-0.14, 0.05)]
    for cx, cz in ((-0.48, base_z + 0.048), (-0.06, base_z + 0.048), (-0.48, 0.755), (-0.06, 0.755)):
        # Heavy magnetic baseplate + ribbed yellow triangular wedge body
        b.box((cx, 0.0, cz + 0.014), (0.34, 0.44, 0.028), "mk_steel_dark", bucket="fine")
        b.extrude_poly(chock_prof, 0.40, axis="Y", center=(cx, 0.0, cz + 0.026), mat="mk_hazard_yellow", bucket="mech")
        # 5 rubberized anti-slip grip ribs across both sloped faces
        for ri in range(4):
            ry = -0.15 + ri * 0.10
            b.box((cx, ry, cz + 0.145), (0.20, 0.026, 0.17), "mkh_rubber_tire", bucket="fine")
        # Glowing cyan magnetic-lock status LED + steel grab handle loop on -Y front
        b.cylinder((cx, -0.215, cz + 0.075), 0.016, 0.016, "mk_emissive_cyan", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        b.tube((cx - 0.06, -0.21, cz + 0.14), (cx + 0.06, -0.21, cz + 0.14), 0.012, "mk_chrome", segs=8)
        for sx_h in (-0.06, 0.06):
            b.tube((cx + sx_h, -0.18, cz + 0.14), (cx + sx_h, -0.21, cz + 0.14), 0.012, "mk_chrome", segs=8)

    # 3. FOUR GLOWING TRAFFIC MARSHALLING WANDS in vertical tubular holsters on -X side rail!
    b.chamfer_box((-0.78, 0.0, 0.88), (0.14, 0.62, 0.045), cut=0.01, mat="mk_gunmetal", bucket="fine")
    b.chamfer_box((-0.78, 0.0, 0.64), (0.14, 0.62, 0.045), cut=0.01, mat="mk_gunmetal", bucket="fine")
    for wi in range(4):
        wy = -0.21 + wi * 0.14
        # Holster sleeve
        b.ring((-0.78, wy, 0.76), 0.036, 0.028, 0.24, "mk_steel_dark", segs=14, bucket="fine")
        # Knurled black battery handle + glowing neon-orange traffic marshalling wand cone!
        b.cylinder((-0.78, wy, 0.78), 0.022, 0.24, "mkh_rubber_tire", segs=12, bucket="smooth")
        b.cylinder((-0.78, wy, 0.92), 0.026, 0.04, "mk_chrome", segs=12, bucket="fine")
        b.cylinder((-0.78, wy, 1.12), 0.022, 0.36, "mkh_emissive_orange", segs=14, bucket="raw", r_top=0.015)

    # 4. FOUR RETRACTABLE SAFETY BELT STANCHION POSTS racked vertically in +X bay (X = 0.22..0.68)!
    b.box((0.45, 0.0, 0.88), (0.48, 0.68, 0.032), "mk_gunmetal", bucket="fine")
    for sxi, sx in enumerate((0.33, 0.57)):
        for syi, sy in enumerate((-0.17, 0.17)):
            # Weighted circular steel stanchion base
            b.cylinder((sx, sy, base_z + 0.055), 0.105, 0.032, "mk_steel_dark", segs=18, bucket="mech")
            b.cylinder((sx, sy, base_z + 0.075), 0.088, 0.014, "mk_hazard_yellow", segs=18, bucket="fine")
            # Vertical stanchion post + top retractable belt cassette head
            b.cylinder((sx, sy, base_z + 0.56), 0.026, 0.96, "mk_hazard_yellow" if (sxi + syi) % 2 == 0 else "mk_steel_dark", segs=14, bucket="smooth")
            b.cylinder((sx, sy, base_z + 1.04), 0.038, 0.10, "mk_gunmetal", segs=14, bucket="mech")
            b.cylinder((sx, sy, base_z + 1.10), 0.026, 0.018, "mk_emissive_amber", segs=12, bucket="raw")


def build_mkh_welding_bot_arm_pedestal(b: HangarArmoryBuilder) -> None:
    """8. Tier-3 AAA Floor-mounted articulated 4-axis industrial hangar robotic welding/diagnostic arm
    (100% opaque Nanite) on machined anchor flange plinth with telescoping pistons, braided looms & optical turret."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # 1. Heavy octagonal bolted floor plinth (Z = 0.0 .. 0.48) + Tier-3 machined anchor flange & radial gussets
    b.cylinder((0.0, 0.0, 0.05), 0.64, 0.10, "mk_gunmetal", segs=8, bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 0.0), outer_r=0.62, inner_r=0.44, height=0.11, bolt_count=12, gusset_count=6)
    b.cylinder((0.0, 0.0, 0.24), 0.48, 0.30, "mk_armor_hull", segs=16, bucket="plate", r_top=0.42)
    b.ring((0.0, 0.0, 0.40), 0.44, 0.34, 0.065, "mk_hazard_yellow", segs=24, bucket="mech")
    for gi in range(4):
        ga = gi * math.pi * 0.5 + math.pi * 0.25
        t3.add_gusset_bracket_rib(
            a, center=(math.cos(ga) * 0.42, math.sin(ga) * 0.42, 0.10),
            length=0.18, height=0.28, thick=0.022, flange_w=0.058, lightening_holes=1, rot=(0.0, 0.0, ga),
        )
    # Control junction box + breaker panel + keypad mounted on plinth (-Y & +X)
    b.chamfer_box((0.0, -0.46, 0.26), (0.36, 0.16, 0.28), cut=0.018, mat="mk_steel_frame", bucket="mech")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.0, -0.542, 0.27), width=0.28, height=0.20, depth=0.032, cols=4, rows=2)
    t3.add_cable_gland_junction_box(a, center=(0.44, -0.10, 0.26), width=0.24, height=0.22, depth=0.09, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_keypad_access_terminal(a, center=(-0.44, -0.10, 0.28), width=0.16, height=0.24, depth=0.048, rot=(0.0, 0.0, -math.pi * 0.5))

    # 2. Axis-1 360-deg slewing ring gear + rotating turret shoulder waist (Z = 0.44 .. 0.92)
    b.ring((0.0, 0.0, 0.47), 0.38, 0.28, 0.075, "mk_steel_dark", segs=28, bucket="fine")
    b.bolt_circle((0.0, 0.0, 0.51), 0.34, 16, bolt_r=0.011, bolt_h=0.012, mat="mk_chrome")
    b.chamfer_box((0.0, 0.04, 0.68), (0.50, 0.56, 0.34), cut=0.04, mat="mk_hazard_yellow", bucket="plate")
    t3.add_recessed_hex_bolt_plate(a, center=(0.0, -0.245, 0.68), width=0.34, height=0.20, thick=0.016, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.325, 0.68), width=0.36, height=0.22, depth=0.045, blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    # Twin side Axis-2 harmonic-drive servo motor drums + bolted inspection plates
    for sx in (-0.32, 0.32):
        b.cylinder((sx, 0.0, 0.80), 0.14, 0.16, "mk_gunmetal", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * 1.18, 0.0, 0.80), 0.095, 0.08, "mk_steel_dark", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.bolt_circle((sx * 1.24, 0.0, 0.80), 0.11, 8, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), bolt_r=0.009, bolt_h=0.010, mat="mk_chrome")
        t3.add_cooling_fin_heatsink_block(a, center=(sx * 0.84, 0.18, 0.68), width=0.18, depth=0.07, height=0.20, fin_count=8, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5))

    # 3. Axis-2 Lower Boom Arm sweeping backward-upward from shoulder (0, 0, 0.80) -> elbow (0, +0.34, 1.72)
    p_sh = Vector((0.0, 0.0, 0.80))
    p_el = Vector((0.0, 0.34, 1.74))
    for sx in (-0.13, 0.13):
        b.beam((sx, p_sh.y, p_sh.z), (sx, p_el.y, p_el.z), 0.075, 0.20, "mk_hazard_yellow", bucket="plate")
        t3.add_rivet_seam_strip(a, p0=(sx * 1.32, p_sh.y + 0.04, p_sh.z + 0.12), p1=(sx * 1.32, p_el.y - 0.04, p_el.z - 0.10), width=0.036, thick=0.008, pitch=0.095, up=(1.0 if sx > 0 else -1.0, 0.0, 0.0))
    b.beam((0.0, p_sh.y, p_sh.z + 0.08), (0.0, p_el.y, p_el.z - 0.08), 0.16, 0.12, "mk_gunmetal", bucket="mech")
    # Twin Tier-3 multi-stage telescoping hydraulic pitch actuators bracing lower boom to rear turret
    for sx in (-0.24, 0.24):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, 0.28, 0.64), p1=(sx, 0.24, 1.38), barrel_r=0.040, extend_frac=0.48, stages=2)

    # 4. Axis-3 Heavy Elbow Clevis Joint + Counterweight Servo Pod (0, +0.34, 1.74)
    b.cylinder((0.0, p_el.y, p_el.z), 0.15, 0.44, "mk_gunmetal", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, p_el.y, p_el.z), 0.085, 0.50, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.chamfer_box((0.0, p_el.y + 0.24, p_el.z + 0.04), (0.34, 0.36, 0.28), cut=0.03, mat="mk_armor_hull", bucket="plate")
    t3.add_angled_louver_vent_grille(a, center=(0.0, p_el.y + 0.425, p_el.z + 0.04), width=0.28, height=0.20, depth=0.042, blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi))
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, p_el.y + 0.24, p_el.z + 0.20), width=0.26, depth=0.22, height=0.08, fin_count=10)
    t3.add_fresnel_strobe_beacon(a, center=(0.0, p_el.y + 0.24, p_el.z + 0.23), radius=0.062, height=0.14, guard_posts=4)

    # 5. Upper Forearm Cantilever sweeping forward-downward toward work zone (-Y): elbow -> wrist (0, -0.78, 1.88)
    p_wr = Vector((0.0, -0.76, 1.86))
    b.beam(tuple(p_el), tuple(p_wr), 0.17, 0.19, "mk_hazard_yellow", bucket="plate")
    for sx in (-0.11, 0.11):
        b.tube((sx, p_el.y - 0.08, p_el.z + 0.08), (sx, p_wr.y + 0.08, p_wr.z + 0.06), 0.018, "mk_chrome", segs=10)
        t3.add_rivet_seam_strip(a, p0=(sx * 0.86, p_el.y - 0.12, p_el.z + 0.01), p1=(sx * 0.86, p_wr.y + 0.14, p_wr.z - 0.01), width=0.036, thick=0.008, pitch=0.095, up=(1.0 if sx > 0 else -1.0, 0.0, 0.0))
    t3.add_telescoping_hydraulic_piston(a, p0=(0.0, 0.14, 1.24), p1=(0.0, -0.34, 1.78), barrel_r=0.036, extend_frac=0.45, stages=2)

    # 6. Axis-4 Multi-Axis Wrist Gimbal + Laser-Welding & OPAQUE Optical Diagnostic End-Effector Head!
    b.chamfer_box((0.0, p_wr.y - 0.06, p_wr.z), (0.24, 0.22, 0.24), cut=0.025, mat="mk_gunmetal", bucket="mech")
    b.cylinder((0.0, p_wr.y - 0.18, p_wr.z - 0.02), 0.095, 0.16, "mk_steel_frame", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    # Articulated welding head angled downward at 38 deg toward -Y
    b.push_xform(Matrix.Translation(Vector((0.0, p_wr.y - 0.26, p_wr.z - 0.04))) @ _rot_mat((math.radians(-38), 0.0, 0.0)))
    b.chamfer_box((0.0, -0.06, 0.0), (0.22, 0.24, 0.20), cut=0.02, mat="mk_armor_hull", bucket="mech")
    for sx in (-0.055, 0.055):
        b.cylinder((sx, -0.22, -0.02), 0.026, 0.16, "mkh_copper_coil", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0), r_top=0.012)
        b.cylinder((sx, -0.31, -0.02), 0.010, 0.04, "mk_emissive_cyan", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # OPAQUE Tier-3 machined optical laser collimator emitter lens (REPLACES mk_glass!)
    t3.add_holo_projector_emitter_lens(a, center=(0.0, -0.175, 0.055), radius=0.048, height=0.045, rot=(math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()

    # 7. Tier-3 Multi-Strand Braided Hydraulic & Power Cable Dress-Pack looping cleanly across every joint!
    for sx_h in (-0.22, +0.22):
        t3.add_braided_hose_loom(
            a,
            p0=(sx_h, 0.24, 0.52), p1=(sx_h * 1.42, 0.56, 1.15), p2=(sx_h * 1.32, 0.60, 1.86), p3=(sx_h * 0.92, 0.12, 1.96),
            radius=0.018, strands=2, segs=20, ring_segs=10, n_clamps=3,
        )
        t3.add_braided_hose_loom(
            a,
            p0=(sx_h * 0.92, 0.12, 1.96), p1=(sx_h * 0.82, -0.24, 2.08), p2=(sx_h * 0.74, -0.58, 2.04), p3=(sx_h * 0.52, -0.82, 1.90),
            radius=0.015, strands=2, segs=16, ring_segs=10, n_clamps=2,
        )


# ===========================================================================
# GROUP B — MILITARY ARMORY, BRIEFING & TACTICAL GEAR (9 - 16)
# ===========================================================================

def build_mkh_rifle_weapon_rack_4m(b: HangarArmoryBuilder) -> None:
    """9. Tier-3 AAA Armored 4m illuminated military weapon-locker bay holding 6 sculpted sci-fi rifles
    w/ recessed ordnance drawer pulls, sliding cage track/seal, biometric keypad & louver header."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, d, h = 4.00, 0.86, 2.38

    # 1. Heavy armored outer bulkhead locker cabinet shell (Z = 0.0 .. 2.38, open cavity facing -Y)
    b.chamfer_box((0.0, 0.04, 0.09), (w, d, 0.18), cut=0.025, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.34, h * 0.5), (w, 0.24, h), cut=0.025, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((0.0, 0.02, h - 0.13), (w + 0.04, d + 0.04, 0.26), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    # Heavy chamfered side cheeks & central armored divider mullion + vertical aerospace rivet seam strips
    for sx in (-w * 0.5 + 0.10, 0.0, w * 0.5 - 0.10):
        b.chamfer_box((sx, 0.02, h * 0.5), (0.20 if sx != 0.0 else 0.16, d, h - 0.14), cut=0.02, mat="mk_steel_frame", bucket="plate")
    for sx_s in (-1.0, 1.0):
        t3.add_rivet_seam_strip(a, p0=(sx_s * (w * 0.5 - 0.02), -0.39, 0.24), p1=(sx_s * (w * 0.5 - 0.02), -0.39, 2.10), width=0.042, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0))
    for lx in (-1.28, 1.28):
        t3.add_angled_louver_vent_grille(a, center=(lx, -0.422, h - 0.13), width=0.62, height=0.14, depth=0.032, blade_count=4, angle_deg=24.0)
    # Recessed dark ribbed interior backplate & warm/cyan LED light coves illuminating the weapons!
    for bay_x in (-0.98, +0.98):
        b.box((bay_x, 0.21, 1.38), (1.72, 0.03, 1.48), "mk_steel_dark", bucket="mech")
        # Horizontal mounting rail tracks & vertical structural ribs on backplate
        for rz in (0.86, 1.32, 1.72):
            b.box((bay_x, 0.185, rz), (1.66, 0.035, 0.055), "mk_armor_hull", bucket="fine")
        # Top + side + base interior LED illumination coves making all 6 pulse rifles gleam!
        b.box((bay_x, -0.06, 2.11), (1.60, 0.10, 0.028), "mk_emissive_warm", bucket="raw")
        b.box((bay_x, 0.175, 2.06), (1.58, 0.032, 0.036), "mk_emissive_cyan", bucket="raw")
        b.box((bay_x, 0.175, 0.74), (1.58, 0.028, 0.024), "mk_emissive_warm", bucket="raw")

    # 2. Lower locked tactical ordnance/magazine drawers (Z = 0.18 .. 0.68) with Tier-3 recessed drawer pull fronts
    for bay_x in (-0.98, +0.98):
        b.box((bay_x, 0.0, 0.68), (1.76, 0.78, 0.055), "mk_gunmetal", bucket="mech")
        for di, dz in enumerate((0.30, 0.52)):
            b.chamfer_box((bay_x, -0.02, dz), (1.68, 0.72, 0.18), cut=0.015, mat="mkh_olive_drab", bucket="plate")
            t3.add_recessed_drawer_pull_front(
                a, center=(bay_x, -0.382, dz), width=1.60, height=0.16, thick=0.024,
                front_mat="gunmetal", recess_mat="dark", pull_mat="chrome",
            )

    # 3. SIX DISTINCT SCULPTED SCI-FI PULSE RIFLES / CARBINES / RAIL-RIFLES in vertical magnetic clamps!
    # Left Bay (3 rifles: M41 Pulse, CQB Carbine, M41 Pulse); Right Bay (3 rifles: Rail-Rifle, M41 Pulse, CQB Carbine)
    rifle_specs = [
        (-1.46, 0), (-0.98, 1), (-0.50, 0),
        (+0.50, 2), (+0.98, 0), (+1.46, 1),
    ]
    for rx, rvar in rifle_specs:
        # Padded vertical buttstock pocket at Z = 0.71
        b.chamfer_box((rx, 0.06, 0.74), (0.14, 0.22, 0.065), cut=0.012, mat="mkh_rubber_tire", bucket="fine")
        # Upper magnetic barrel retention yoke clamp w/ glowing green lock indicator!
        clamp_z = 1.50 if rvar != 1 else 1.38
        b.box((rx, 0.13, clamp_z), (0.12, 0.12, 0.042), "mk_gunmetal", bucket="fine")
        b.ring((rx, 0.05, clamp_z), 0.044, 0.028, 0.036, "mk_hazard_yellow", segs=14, bucket="fine")
        b.box((rx, 0.16, clamp_z + 0.032), (0.045, 0.012, 0.012), "mkh_emissive_green", bucket="raw")
        # Sculpted rifle seated cleanly in pocket (turned slightly 20 deg so side profile & optics POP!)
        b.scifi_pulse_rifle((rx, 0.05, 0.745), rot=(0.0, 0.0, math.radians(-18.0)), variant=rvar)

    # 4. Tier-3 overhead steel cage sliding track/carriages & half-open perforated security mesh cage!
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -0.39, 2.18), length=w - 0.16, track_w=0.068, track_h=0.055, is_overhead=True)
    b.box((0.0, -0.39, 0.71), (w - 0.12, 0.055, 0.042), "mk_steel_frame", bucket="mech")
    # Sliding security cage door positioned over the Right Bay (+0.98) leaving Left Bay wide open for inspection!
    cage_x = +0.96
    cage_w = 1.78
    cage_h = 1.42
    cage_zc = 1.44
    # Perimeter steel door frame + top hanging roller bogies
    for sz in (-cage_h * 0.5, cage_h * 0.5):
        b.box((cage_x, -0.39, cage_zc + sz), (cage_w, 0.036, 0.048), "mk_gunmetal", bucket="mech")
    for sx in (-cage_w * 0.5, cage_w * 0.5):
        b.box((cage_x + sx, -0.39, cage_zc), (0.048, 0.036, cage_h), "mk_gunmetal", bucket="mech")
    for rx_r in (cage_x - 0.65, cage_x + 0.65):
        b.cylinder((rx_r, -0.39, 2.18), 0.032, 0.024, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Open 3D diamond/grid security mesh bars so the 3 right-bay rifles remain clearly visible right through!
    for ix in range(11):
        mx = cage_x - cage_w * 0.46 + (ix / 10.0) * (cage_w * 0.92)
        b.box((mx, -0.39, cage_zc), (0.010, 0.012, cage_h - 0.06), "mk_steel_frame", bucket="fine")
    for iz in range(8):
        mz = cage_zc - cage_h * 0.45 + (iz / 7.0) * (cage_h * 0.90)
        b.box((cage_x, -0.39, mz), (cage_w - 0.06, 0.012, 0.010), "mk_steel_frame", bucket="fine")
    # Chrome vertical slide handle on cage edge
    b.tube((cage_x - cage_w * 0.5 + 0.06, -0.44, 1.24), (cage_x - cage_w * 0.5 + 0.06, -0.44, 1.62), 0.013, "mk_chrome", segs=10)

    # 5. Central Tier-3 biometric security keypad terminal & top Restricted Access signage header
    t3.add_keypad_access_terminal(a, center=(0.0, -0.415, 1.38), width=0.14, height=0.26, depth=0.052)
    b.atlas_quad((0.0, -0.442, 2.26), 1.05, 0.20, atlas="signage", region="restricted_access", facing="-Y")
    b.bolt_row((-1.82, -0.442, 2.26), (-0.64, -0.442, 2.26), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, height=0.012, mat="mk_chrome")
    b.bolt_row((+0.64, -0.442, 2.26), (+1.82, -0.442, 2.26), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, height=0.012, mat="mk_chrome")


def build_mkh_eva_suit_locker_bay(b: HangarArmoryBuilder) -> None:
    """10. Tier-3 AAA Dual-bay EVA/combat-armor calibration alcove (100% opaque Nanite, ZERO translucent visor!)
    w/ burnished metallic-gold brass visors, hooded MFD, louver filtration, keypad, grated drains & braided looms."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, d, h = 2.48, 1.02, 2.54

    # 1. Heavy armored dual-alcove structural shell (Z = 0.0 .. 2.54)
    b.chamfer_box((0.0, 0.04, 0.09), (w, d, 0.18), cut=0.025, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.36, h * 0.5), (w, 0.30, h), cut=0.03, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((0.0, 0.0, h - 0.16), (w + 0.04, d + 0.06, 0.32), cut=0.035, mat="mk_gunmetal", bucket="heavy")
    # 3 chamfered vertical alcove cheek piers separating Bay 1 (-0.58) & Bay 2 (+0.58)
    for sx in (-1.14, 0.0, +1.14):
        b.chamfer_box((sx, 0.0, h * 0.5), (0.20 if sx != 0.0 else 0.18, d, h - 0.16), cut=0.025, mat="mk_steel_frame", bucket="plate")
        lcol = "mk_emissive_cyan" if sx <= 0 else "mkh_emissive_green"
        b.box((sx, -0.516, 1.28), (0.022, 0.012, 1.72), lcol, bucket="raw")
    t3.add_keypad_access_terminal(a, center=(0.0, -0.515, 1.28), width=0.14, height=0.24, depth=0.048)

    # Top Tier-3 life-support louver plenum + Airlock Pressurized signage plate + hooded diagnostic MFD
    t3.add_angled_louver_vent_grille(a, center=(-0.62, -0.535, 2.38), width=0.72, height=0.18, depth=0.042, blade_count=5, angle_deg=24.0)
    b.atlas_quad((+0.54, -0.538, 2.38), 0.78, 0.20, atlas="signage", region="airlock_pressurized", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -0.516, 2.18), width=0.18, height=0.16, depth=0.032, tile="airlock_status", hood_depth=0.020)

    # 2. Twin EVA / Combat-Armor Calibration Bays (left: Space EVA Suit, right: Tactical Combat Rig)
    for bi, bx in enumerate((-0.58, +0.58)):
        suit_mat = "mkh_cryo_white" if bi == 0 else "mkh_olive_drab"
        acc_mat = "mk_accent_paint" if bi == 0 else "mkh_tactical_tan"
        led_mat = "mk_emissive_cyan" if bi == 0 else "mkh_emissive_green"

        # Tier-3 grated boot-drain floor trench + twin heated boot-dryer posts at base (Z = 0.18)
        t3.add_grated_trench_frame(a, center=(bx, -0.06, 0.185), length=0.88, width=0.74, depth=0.048, bar_pitch=0.085)
        for s_boot in (-0.18, +0.18):
            b.cylinder((bx + s_boot, -0.04, 0.36), 0.036, 0.34, "mk_chrome", segs=12, bucket="smooth")
            b.chamfer_box((bx + s_boot, -0.10, 0.26), (0.14, 0.28, 0.12), cut=0.025, mat="mk_gunmetal", bucket="mech")
            b.cylinder((bx + s_boot, -0.04, 0.42), 0.072, 0.24, suit_mat, segs=16, bucket="smooth")

        # Vertical telescopic armor calibration spine column + shoulder yoke cradle
        b.cylinder((bx, 0.16, 1.18), 0.042, 1.92, "mk_gunmetal", segs=16, bucket="smooth")
        b.chamfer_box((bx, 0.08, 1.48), (0.64, 0.14, 0.09), cut=0.02, mat="mk_steel_frame", bucket="mech")
        b.box((bx, -0.08, 2.21), (0.66, 0.08, 0.022), "mk_emissive_warm", bucket="raw")

        # SCULPTED CONTOURED EVA/COMBAT CHESTPLATE, BACKPACK PLSS & SHOULDER PAULDRONS (Z = 1.05 .. 1.62)
        b.chamfer_box((bx, -0.04, 1.34), (0.44, 0.26, 0.48), cut=0.055, mat=suit_mat, bucket="plate")
        b.chamfer_box((bx, -0.17, 1.40), (0.34, 0.08, 0.26), cut=0.025, mat=acc_mat, bucket="mech")
        b.box((bx, -0.215, 1.42), (0.14, 0.015, 0.08), "mk_steel_dark", bucket="fine")
        b.box((bx, -0.224, 1.42), (0.10, 0.008, 0.024), led_mat, bucket="raw")
        for sx_p in (-0.28, +0.28):
            b.sphere((bx + sx_p, -0.03, 1.50), (0.12, 0.14, 0.13), suit_mat, u_segs=18, v_segs=12, bucket="smooth")
            b.ring((bx + sx_p, -0.03, 1.42), 0.115, 0.095, 0.032, acc_mat, segs=16, bucket="fine")
        b.ring((bx, -0.04, 1.61), 0.135, 0.105, 0.042, "mk_chrome", segs=20, bucket="mech")

        # SCULPTED EVA PRESSURE HELMET WITH OPAQUE BURNISHED METALLIC-GOLD BRASS VISOR (ZERO translucent shader!)
        b.chamfer_box((bx, 0.02, 1.66), (0.34, 0.34, 0.036), cut=0.02, mat="mk_gunmetal", bucket="mech")
        b.sphere((bx, -0.02, 1.85), (0.165, 0.185, 0.175), suit_mat, u_segs=24, v_segs=16, bucket="smooth")
        b.sphere((bx, -0.075, 1.855), (0.138, 0.145, 0.122), "mkh_brass_copper", u_segs=22, v_segs=14, bucket="smooth")
        b.box((bx, -0.215, 1.86), (0.13, 0.014, 0.016), "mk_emissive_amber", bucket="raw")
        for sx_h in (-0.17, +0.17):
            b.cylinder((bx + sx_h, -0.02, 1.85), 0.048, 0.036, "mk_gunmetal", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((bx + sx_h * 0.92, -0.10, 1.93), 0.022, 0.06, "mk_steel_dark", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((bx + sx_h * 0.92, -0.132, 1.93), 0.016, 0.010, "mk_emissive_warm", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

        # Tier-3 braided oxygen/coolant umbilical charging looms connecting back wall manifold to suit chestplate!
        b.pressure_gauge((bx - 0.34, 0.19, 1.76), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.046, glow_mat=led_mat)
        t3.add_braided_hose_loom(
            a, p0=(bx - 0.34, 0.20, 1.64), p1=(bx - 0.38, 0.04, 1.38), p2=(bx - 0.28, -0.18, 1.20), p3=(bx - 0.14, -0.16, 1.28),
            radius=0.016, strands=2, segs=18, ring_segs=10, n_clamps=2,
        )
        t3.add_braided_hose_loom(
            a, p0=(bx + 0.34, 0.20, 1.64), p1=(bx + 0.38, 0.02, 1.32), p2=(bx + 0.26, -0.18, 1.18), p3=(bx + 0.14, -0.16, 1.28),
            radius=0.016, strands=2, segs=18, ring_segs=10, n_clamps=2,
        )


def build_mkh_ammo_magazine_crate_bank(b: HangarArmoryBuilder) -> None:
    """11. Tier-3 AAA Stacked olive-drab & hazard-striped sealed ordnance/magazine transit cases on a
    steel pallet (100% opaque Nanite, SmartObject bounds preserved) with compression latches, knuckle hinges,
    tie-down D-rings, biometric manifest lock, and open magazine crate."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)

    def _military_case(
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        body_mat: str = "mkh_olive_drab",
        rot_z_deg: float = 0.0,
        open_lid: bool = False,
    ) -> None:
        sx, sy, sz = size
        b.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat((0.0, 0.0, math.radians(rot_z_deg))))
        # Main lower case shell + 4 reinforced bumper corners
        base_h = sz * 0.72
        b.chamfer_box((0.0, 0.0, base_h * 0.5), (sx, sy, base_h), cut=0.024, mat=body_mat, bucket="plate")
        # Molded vertical structural strengthening ribs on front & back walls
        n_ribs = max(3, int(sx / 0.22))
        for ri in range(n_ribs):
            rx = -sx * 0.38 + (ri / max(1, n_ribs - 1)) * (sx * 0.76)
            for y_s in (-sy * 0.505, sy * 0.505):
                b.box((rx, y_s, base_h * 0.52), (0.034, 0.022, base_h * 0.82), body_mat, bucket="fine")
        # Rubber perimeter weather seal gasket lip + aerospace seam rivets
        b.chamfer_box((0.0, 0.0, base_h + 0.010), (sx + 0.016, sy + 0.016, 0.022), cut=0.020, mat="mkh_rubber_tire", bucket="fine")
        t3.add_rivet_seam_strip(
            a, p0=(-sx * 0.42, -sy * 0.506, base_h * 0.16), p1=(sx * 0.42, -sy * 0.506, base_h * 0.16),
            width=0.028, thick=0.006, pitch=0.11, rivet_r=0.0045, up=(0.0, -1.0, 0.0),
        )
        # Corner protective steel bumper caps
        for cx_s in (-1.0, 1.0):
            for cy_s in (-1.0, 1.0):
                b.box((cx_s * (sx * 0.48), cy_s * (sy * 0.48), base_h * 0.5), (0.065, 0.065, base_h * 0.96), "mk_steel_dark", bucket="fine")
        # Folding spring-loaded side carry handles on -X and +X ends
        for cx_s in (-1.0, 1.0):
            hx = cx_s * (sx * 0.515)
            b.box((hx, 0.0, base_h * 0.58), (0.026, 0.22, 0.045), "mk_gunmetal", bucket="fine")
            b.tube((hx + cx_s * 0.024, -0.09, base_h * 0.48), (hx + cx_s * 0.024, +0.09, base_h * 0.48), 0.013, "mkh_rubber_tire", segs=8)
            for hy in (-0.09, 0.09):
                b.tube((hx, hy, base_h * 0.58), (hx + cx_s * 0.024, hy, base_h * 0.48), 0.010, "mk_chrome", segs=8)

        # Tier-3 recessed compression paddle latches on -Y front & heavy knuckle hinges on +Y rear spine
        n_latches = 2
        for li in range(n_latches):
            lx = -sx * 0.28 + li * (sx * 0.56)
            t3.add_compression_latch_handle(
                a, center=(lx, -sy * 0.502, base_h - 0.02), width=0.084, height=0.118, depth=0.024,
            )
        if sx >= 0.72:
            t3.add_hinge_knuckle_pin(
                a, center=(0.0, sy * 0.502, base_h + 0.01), length=0.14, leaf_w=0.044, leaf_t=0.010,
                knuckle_r=0.012, knuckles=5, rot=(0.0, math.pi * 0.5, math.pi),
            )
        # Brass barometric pressure-equalization purge valve
        b.cylinder((-sx * 0.38, -sy * 0.515, base_h * 0.35), 0.018, 0.024, "mkh_brass_copper", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

        # Lid (closed or hinged open at 86 deg revealing neatly packed brass-tipped magazines!)
        lid_h = sz * 0.28
        if open_lid:
            b.box((0.0, 0.0, base_h - 0.03), (sx - 0.08, sy - 0.08, 0.04), "mk_steel_dark", bucket="fine")
            n_mags = max(4, int((sx - 0.14) / 0.075))
            for mi in range(n_mags):
                mx = -(sx * 0.36) + (mi / max(1, n_mags - 1)) * (sx * 0.72)
                for my in (-sy * 0.18, +sy * 0.18):
                    b.chamfer_box((mx, my, base_h + 0.025), (0.044, 0.14, 0.08), cut=0.006, mat="mk_gunmetal", bucket="fine")
                    b.box((mx, my, base_h + 0.070), (0.038, 0.09, 0.018), "mkh_brass_copper", bucket="fine")
            b.push_xform(Matrix.Translation(Vector((0.0, sy * 0.50, base_h + 0.02))) @ _rot_mat((math.radians(84), 0.0, 0.0)))
            b.chamfer_box((0.0, -sy * 0.50, lid_h * 0.5), (sx, sy, lid_h), cut=0.020, mat=body_mat, bucket="plate")
            b.box((0.0, -sy * 0.50, 0.012), (sx - 0.08, sy - 0.08, 0.024), "mkh_rubber_tire", bucket="fine")
            b.pop_xform()
        else:
            b.chamfer_box((0.0, 0.0, base_h + 0.020 + lid_h * 0.5), (sx, sy, lid_h), cut=0.022, mat=body_mat, bucket="plate")
            for rx in (-sx * 0.28, 0.0, sx * 0.28):
                b.box((rx, 0.0, sz + 0.022), (0.048, sy * 0.78, 0.020), "mk_steel_dark", bucket="fine")
        b.pop_xform()

    # 1. Heavy steel-framed military ordnance pallet base (2.06m x 1.22m x 0.16m, z_min=0.0 exact)
    b.chamfer_box((0.0, 0.0, 0.08), (2.06, 1.22, 0.16), cut=0.02, mat="mk_gunmetal", bucket="heavy")
    b.perforated_grate((0.0, 0.0, 0.164), 1.94, 1.10, thick=0.024, cell_x=0.18, cell_y=0.14, bar_t=0.012, mat="mk_grate", frame_mat="mk_steel_frame")
    b.hazard_stripe_bar((0.0, -0.618, 0.08), length=1.92, height=0.095, depth=0.032, n_stripes=12, axis="X")
    # Flush deck tie-down D-ring recesses at pallet corners & forklift reinforcement bolt plates (strictly inside bounds!)
    for sx in (-0.88, 0.88):
        for sy in (-0.46, 0.46):
            t3.add_tie_down_d_ring_recess(a, center=(sx, sy, 0.172), size=0.14, depth=0.024, ring_r=0.040)
    for sx_p in (-0.52, 0.52):
        t3.add_recessed_hex_bolt_plate(a, center=(sx_p, 0.602, 0.08), width=0.26, height=0.10, thick=0.010, cols=3, rows=1, bolt_r=0.007, rot=(-math.pi * 0.5, 0.0, 0.0))
    for sx_e in (-1.022, 1.022):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx_e, 0.0, 0.08), width=0.10, height=0.32, thick=0.010, cols=1, rows=3, bolt_r=0.007,
            rot=(0.0, math.pi * 0.5 if sx_e > 0 else -math.pi * 0.5, 0.0),
        )

    # 2. Tier-1 bottom heavy long-arm & ordnance trunks (Z = 0.18)
    _military_case((-0.44, 0.06, 0.18), (1.06, 0.86, 0.46), body_mat="mkh_olive_drab", rot_z_deg=2.0)
    _military_case((+0.52, -0.04, 0.18), (0.82, 0.90, 0.46), body_mat="mkh_tactical_tan", rot_z_deg=-3.0)
    b.atlas_quad((-0.44, -0.376, 0.40), 0.44, 0.16, atlas="signage", region="restricted_access", facing="-Y")
    b.atlas_quad((+0.52, -0.496, 0.40), 0.44, 0.14, atlas="signage", region="hazard_trim", facing="-Y")
    # Biometric munitions manifest keypad & RFID tracker tucked on right case outer cheek (+X, inside bounds)
    t3.add_keypad_access_terminal(a, center=(0.93, -0.04, 0.36), width=0.15, height=0.22, depth=0.036, rot=(0.0, 0.0, math.pi * 0.5))

    # 3. Tier-2 stacked medium ammo & battery cases (Z = 0.66)
    _military_case((-0.52, 0.10, 0.66), (0.86, 0.66, 0.36), body_mat="mkh_olive_drab", rot_z_deg=-5.0)
    _military_case((+0.44, -0.02, 0.66), (0.74, 0.54, 0.32), body_mat="mkh_olive_drab", rot_z_deg=6.0, open_lid=True)

    # 4. Tier-3 compact grenade/detonator transit case resting neatly atop left stack (Z = 1.04)
    _military_case((-0.54, 0.12, 1.04), (0.58, 0.42, 0.26), body_mat="mk_hazard_yellow", rot_z_deg=11.0)
    # 3D heavy cargo ratchet strap banding left stack down to pallet!
    for sx_st in (-0.72, -0.32):
        pts_strap = [
            Vector((sx_st, -0.56, 0.18)),
            Vector((sx_st, -0.38, 0.66)),
            Vector((sx_st, -0.24, 1.06)),
            Vector((sx_st, -0.08, 1.32)),
            Vector((sx_st, +0.34, 1.32)),
            Vector((sx_st, +0.48, 0.66)),
            Vector((sx_st, +0.56, 0.18)),
        ]
        b.sweep_polyline(pts_strap, radius=0.012, ring_segs=6, mat="mk_accent_paint", bucket="fine")


def build_mkh_tactical_briefing_wall_4m(b: HangarArmoryBuilder) -> None:
    """12. Tier-3 AAA 4m War-Room mission-planning display wall (100% opaque Nanite, ZERO mk_glass!)
    with triple hooded recessed tactical MFD screens, gusseted map shelf, breaker panel, louvers & looms."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, h = 4.00, 2.62

    # 1. Heavy beveled structural bulkhead wall backing & side vertical armored pilasters
    b.chamfer_box((0.0, 0.26, h * 0.5), (w, 0.34, h), cut=0.03, mat="mk_armor_hull", bucket="plate")
    for sx in (-1.90, 1.90):
        b.chamfer_box((sx, 0.04, h * 0.5), (0.20, 0.68, h), cut=0.025, mat="mk_gunmetal", bucket="heavy")
        b.bolt_row((sx, -0.305, 0.28), (sx, -0.305, 2.34), 6, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, height=0.012, mat="mk_chrome")
    t3.add_industrial_toggle_breaker_panel(a, center=(-1.90, -0.305, 1.32), width=0.16, height=0.28, depth=0.034, cols=3, rows=2)
    t3.add_keypad_access_terminal(a, center=(+1.90, -0.305, 1.32), width=0.15, height=0.24, depth=0.042)

    # 2. Cantilevered armored overhead visor hood (Z = 2.26 .. 2.62) w/ 3 downward tactical spotlights!
    hood_prof = [(0.12, 2.24), (-0.42, 2.34), (-0.42, 2.52), (-0.16, 2.62), (0.12, 2.62)]
    b.extrude_poly(hood_prof, 3.84, axis="X", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="plate")
    b.box((0.0, -0.43, 2.43), (3.44, 0.022, 0.032), "mk_emissive_amber", bucket="raw")
    for lx in (-1.22, 0.0, 1.22):
        b.cylinder((lx, -0.26, 2.28), 0.055, 0.045, "mk_steel_dark", segs=14, bucket="fine")
        b.cylinder((lx, -0.26, 2.256), 0.042, 0.012, "mk_emissive_warm", segs=14, bucket="raw")

    # 3. TRIPLE WIDE-FORMAT OPAQUE RECESSED MFD TACTICAL DISPLAYS (ZERO mk_glass!)
    t3.add_recessed_mfd_bezel_screen(
        a, center=(0.0, 0.04, 1.62), width=1.64, height=1.06, depth=0.12,
        tile="military_radar", hood_depth=0.055,
    )
    for sx, reg in ((-1.30, "nav_starchart"), (+1.30, "flight_departures")):
        yaw = math.radians(10.0) if sx < 0 else math.radians(-10.0)
        b.push_xform(Matrix.Translation(Vector((sx, 0.02, 1.62))) @ _rot_mat((0.0, 0.0, yaw)))
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.0, 0.02, 0.0), width=0.94, height=0.96, depth=0.10,
            tile=reg, hood_depth=0.045,
        )
        b.pop_xform()

    # 4. Cantilevered sloped War-Room tactical map & comms shelf (Z = 0.78 .. 1.04) on Tier-3 gusset brackets!
    for gx in (-1.45, -0.52, 0.52, 1.45):
        b.beam((gx, 0.12, 0.48), (gx, -0.36, 0.88), 0.065, 0.09, "mk_steel_frame", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(gx, 0.06, 0.76), length=0.22, height=0.22, thick=0.018, flange_w=0.052, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    b.chamfer_box((0.0, -0.14, 0.92), (3.62, 0.62, 0.12), cut=0.022, mat="mk_gunmetal", bucket="plate")
    b.chamfer_box((0.0, -0.12, 1.01), (3.44, 0.48, 0.085), cut=0.018, mat="mk_armor_hull", bucket="mech", rot=(math.radians(16), 0.0, 0.0))
    b.atlas_quad((0.0, -0.16, 1.062), 0.78, 0.30, atlas="ui", region="flight_hud", facing="+Z", tilt_x=math.radians(16))
    for kx in (-1.18, +1.18):
        b.box((kx, -0.14, 1.055), (0.62, 0.24, 0.025), "mk_steel_dark", bucket="fine", rot=(math.radians(16), 0.0, 0.0))
        for ki in range(6):
            lcol = ("mk_emissive_cyan", "mkh_emissive_green", "mk_emissive_amber")[ki % 3]
            b.box((kx - 0.22 + ki * 0.088, -0.22, 1.045), (0.046, 0.030, 0.018), lcol, bucket="raw", rot=(math.radians(16), 0.0, 0.0))
        b.sphere((kx + (0.38 if kx < 0 else -0.38), -0.16, 1.06), 0.032, "mk_chrome", u_segs=14, v_segs=10, bucket="smooth")

    # 5. Lower recessed server/comms rack bays w/ Tier-3 angled louver grilles & braided wall conduit looms!
    for lx in (-1.05, 0.0, +1.05):
        b.chamfer_box((lx, 0.08, 0.42), (0.94, 0.18, 0.60), cut=0.018, mat="mk_steel_frame", bucket="mech")
        t3.add_angled_louver_vent_grille(a, center=(lx, -0.015, 0.42), width=0.78, height=0.46, depth=0.042, blade_count=7, angle_deg=24.0)
    for sx in (-1.68, 1.68):
        b.tube((sx, 0.14, 0.04), (sx, 0.14, 2.58), 0.034, "mk_steel_frame", segs=12)
        t3.add_braided_hose_loom(
            a, p0=(sx, 0.14, 0.88), p1=(sx * 0.92, -0.04, 0.72), p2=(sx * 0.86, 0.06, 0.54), p3=(sx * 0.78, 0.10, 0.46),
            radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2,
        )


def build_mkh_deployable_cover_barricade(b: HangarArmoryBuilder) -> None:
    """13. Tier-3 AAA Modular 4m ballistic titanium-and-composite field defensive barricade (100% opaque Nanite)
    w/ multi-tile reactive armor, opaque armored optical periscope slit, hydraulic tripod struts & defender rail."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # 3 articulated angled ballistic shield wings: Center (1.66m straight), Left & Right (1.18m swept back 18 deg)
    def _shield_wing(
        center: tuple[float, float, float],
        width: float,
        yaw_deg: float,
        has_slit: bool = False,
        outer_handle_side: float = 0.0,
    ) -> None:
        b.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat((0.0, 0.0, math.radians(yaw_deg))))
        tilt_rad = math.radians(12.0)

        # 1. Sloped ballistic titanium lower glacis (Z=0..0.62) + heavy ground-impact bumper skirt & anchor teeth
        lower_prof = [(-0.24, 0.0), (0.14, 0.0), (0.20, 0.62), (-0.16, 0.62)]
        b.extrude_poly(lower_prof, width, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
        # Heavy bottom impact toe-guard + recessed dark rubber/steel ground seal + bite teeth at Z=0
        b.chamfer_box((0.0, -0.232, 0.048), (width + 0.01, 0.068, 0.072), cut=0.012, mat="mk_gunmetal", bucket="mech", axis="X")
        for gx in (-width * 0.38, 0.0, width * 0.38):
            b.box((gx, -0.245, 0.014), (0.14, 0.052, 0.028), "mk_steel_dark", bucket="fine")
        # Framed hazard stripe bar recessed between upper & lower steel guard rails
        b.hazard_stripe_bar((0.0, -0.230, 0.132), length=width * 0.90, height=0.095, depth=0.036, n_stripes=8 if width > 1.3 else 6, axis="X")
        for rz_bar in (0.084, 0.180):
            b.box((0.0, -0.236, rz_bar), (width * 0.94, 0.030, 0.016), "mk_steel_dark", bucket="fine")
        # Bolted front glacis structural rib gussets along top of lower glacis (Z=0.59)
        b.box((0.0, -0.168, 0.618), (width - 0.02, 0.048, 0.030), "mk_steel_dark", bucket="fine")
        b.bolt_row((-width * 0.42, -0.194, 0.618), (width * 0.42, -0.194, 0.618), 6 if width > 1.3 else 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, height=0.008, mat="mk_chrome")

        # 2. Upper multi-tile reactive-ceramic ballistic armor assembly over recessed dark titanium chassis (Z=0.62..1.44)
        if has_slit:
            # Recessed dark titanium backing sub-frame leaving clean viewport aperture at Z=0.96..1.18
            for sx_c in (-0.54, +0.54):
                b.box((sx_c, 0.075, 1.03), (0.58, 0.14, 0.80), "mk_steel_dark", bucket="plate", rot=(tilt_rad, 0.0, 0.0))
                # 2-tier stacked beveled ceramic armor cheek panels separated by crisp horizontal shadow seam!
                for tz, th in ((0.83, 0.36), (1.22, 0.36)):
                    ty_off = 0.012 + (tz - 1.03) * math.tan(tilt_rad)
                    b.chamfer_box((sx_c, ty_off, tz), (0.53, 0.095, th), cut=0.022, mat="mkh_ceramic_composite", bucket="plate", rot=(tilt_rad, 0.0, 0.0), axis="Y")
                    # Bolted beveled reactive olive-drab ERA insert plate + 4 countersunk chrome retention bolts
                    b.chamfer_box((sx_c, ty_off - 0.050, tz), (0.42, 0.036, th - 0.08), cut=0.016, mat="mkh_olive_drab", bucket="mech", rot=(tilt_rad, 0.0, 0.0), axis="Y")
                    for bz_off in (-th * 0.30, +th * 0.30):
                        b.bolt_row(
                            (sx_c - 0.155, ty_off - 0.070 + bz_off * math.tan(tilt_rad), tz + bz_off),
                            (sx_c + 0.155, ty_off - 0.070 + bz_off * math.tan(tilt_rad), tz + bz_off),
                            2,
                            rot=(math.pi * 0.5 + tilt_rad, 0.0, 0.0),
                            radius=0.010,
                            height=0.008,
                            mat="mk_chrome",
                        )

            # Lower sill beneath viewport: ceramic chin plate + bolted olive-drab reactive tile
            b.box((0.0, 0.060, 0.79), (0.56, 0.14, 0.33), "mk_steel_dark", bucket="plate", rot=(tilt_rad, 0.0, 0.0))
            b.chamfer_box((0.0, -0.005, 0.79), (0.51, 0.095, 0.30), cut=0.020, mat="mkh_ceramic_composite", bucket="plate", rot=(tilt_rad, 0.0, 0.0), axis="Y")
            b.chamfer_box((0.0, -0.056, 0.79), (0.40, 0.034, 0.21), cut=0.014, mat="mkh_olive_drab", bucket="mech", rot=(tilt_rad, 0.0, 0.0), axis="Y")
            b.bolt_row((-0.14, -0.076, 0.79), (0.14, -0.076, 0.79), 2, rot=(math.pi * 0.5 + tilt_rad, 0.0, 0.0), radius=0.010, height=0.008, mat="mk_chrome")

            # Armored overhead brow housing framing OPAQUE recessed ballistic periscope viewport (Z=0.96..1.18, ZERO glass!)
            b.chamfer_box((0.0, 0.068, 1.32), (0.56, 0.22, 0.24), cut=0.020, mat="mk_gunmetal", bucket="plate", rot=(tilt_rad, 0.0, 0.0), axis="Y")
            # Opaque dark ceramic optical periscope prism core + twin glowing cyan laser-rangefinder optics (REPLACES mk_glass!)
            b.box((0.0, 0.042, 1.07), (0.49, 0.036, 0.185), "mk_steel_dark", bucket="fine", rot=(tilt_rad, 0.0, 0.0))
            b.chamfer_box((0.0, 0.022, 1.07), (0.45, 0.022, 0.145), cut=0.008, mat="mkh_ceramic_composite", bucket="fine", rot=(tilt_rad, 0.0, 0.0))
            for ox in (-0.165, 0.0, 0.165):
                b.box((ox, 0.006, 1.07), (0.11, 0.010, 0.024), "mk_emissive_cyan", bucket="raw", rot=(tilt_rad, 0.0, 0.0))
            b.box((0.0, -0.038, 1.168), (0.53, 0.088, 0.032), "mk_steel_dark", bucket="mech")
            b.box((0.0, -0.038, 0.968), (0.53, 0.088, 0.032), "mk_steel_dark", bucket="mech")
            for mx in (-0.255, +0.255):
                b.box((mx, -0.030, 1.068), (0.034, 0.082, 0.200), "mk_steel_dark", bucket="mech")
            # Twin protective vertical armored steel blast-mullion bars dividing viewport into 3 panes
            for mx_bar in (-0.085, +0.085):
                b.chamfer_box((mx_bar, -0.026, 1.068), (0.026, 0.044, 0.190), cut=0.006, mat="mk_gunmetal", bucket="fine", rot=(tilt_rad, 0.0, 0.0))
            # Sliding shutter guide rail + chrome detent lock pins along lower sill
            b.cylinder((0.0, -0.078, 0.968), 0.009, 0.48, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            # Angled folding armored upper blast hood / glare visor projecting forward over viewport!
            b.chamfer_box((0.0, -0.078, 1.212), (0.55, 0.135, 0.034), cut=0.008, mat="mk_gunmetal", bucket="mech", rot=(math.radians(-18.0), 0.0, 0.0))
            for vx in (-0.268, +0.268):
                b.box((vx, -0.068, 1.190), (0.020, 0.110, 0.066), "mk_armor_hull", bucket="fine", rot=(math.radians(-12.0), 0.0, 0.0))
                b.cylinder((vx, -0.014, 1.215), 0.015, 0.036, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            # Recessed friendly-IFF cyan status strip inside protective dark steel cowl bezel above blast hood
            b.chamfer_box((0.0, -0.048, 1.356), (0.43, 0.046, 0.048), cut=0.008, mat="mk_steel_dark", bucket="fine")
            b.box((0.0, -0.070, 1.356), (0.35, 0.014, 0.020), "mk_emissive_cyan", bucket="raw")
            for ix in (-0.195, +0.195):
                b.hex_bolt((ix, -0.072, 1.356), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.008, height=0.006, mat="mk_chrome", washer=False)
        else:
            # Recessed dark titanium structural backing plate so all tile seams read as deep shadow channels
            b.chamfer_box((0.0, 0.078, 1.03), (width - 0.04, 0.135, 0.80), cut=0.018, mat="mk_steel_dark", bucket="plate", rot=(tilt_rad, 0.0, 0.0), axis="Y")
            # Vertical titanium structural stiffener ribs between tile columns
            for rx_rib in (-width * 0.155, +width * 0.155):
                b.box((rx_rib, 0.018, 1.03), (0.022, 0.068, 0.78), "mk_gunmetal", bucket="fine", rot=(tilt_rad, 0.0, 0.0))
            # 2 rows x 3 columns of beveled reactive-ceramic ballistic armor tiles w/ countersunk chrome fasteners!
            col_w = width * 0.285
            for row_i, (tz, th, row_mat) in enumerate(((0.83, 0.355, "mkh_olive_drab"), (1.22, 0.355, "mkh_ceramic_composite"))):
                ty_base = -0.018 + (tz - 1.03) * math.tan(tilt_rad)
                for col_i in range(3):
                    tx = -width * 0.31 + col_i * (width * 0.31)
                    tile_mat = row_mat if (row_i + col_i) % 2 == 0 else ("mkh_ceramic_composite" if row_mat == "mkh_olive_drab" else "mkh_olive_drab")
                    b.chamfer_box((tx, ty_base, tz), (col_w, 0.072, th), cut=0.016, mat=tile_mat, bucket="mech", rot=(tilt_rad, 0.0, 0.0), axis="Y")
                    # Recessed inner armor step boss + top/bottom hex retention bolts
                    b.chamfer_box((tx, ty_base - 0.036, tz), (col_w - 0.065, 0.020, th - 0.075), cut=0.010, mat=tile_mat, bucket="fine", rot=(tilt_rad, 0.0, 0.0), axis="Y")
                    for bz_off in (-th * 0.33, +th * 0.33):
                        b.bolt_row(
                            (tx - col_w * 0.30, ty_base - 0.048 + bz_off * math.tan(tilt_rad), tz + bz_off),
                            (tx + col_w * 0.30, ty_base - 0.048 + bz_off * math.tan(tilt_rad), tz + bz_off),
                            2,
                            rot=(math.pi * 0.5 + tilt_rad, 0.0, 0.0),
                            radius=0.009,
                            height=0.008,
                            mat="mk_chrome",
                        )

        # Chamfered side carry grab-handle on outer flank of each flanking wing
        if abs(outer_handle_side) > 0.5:
            hx = outer_handle_side * (width * 0.5 + 0.010)
            for hz in (0.76, 1.04):
                b.chamfer_box((hx + outer_handle_side * 0.022, 0.04, hz), (0.056, 0.046, 0.032), cut=0.006, mat="mk_gunmetal", bucket="fine")
            b.tube((hx + outer_handle_side * 0.046, 0.04, 0.76), (hx + outer_handle_side * 0.046, 0.04, 1.04), 0.013, "mk_chrome", segs=12, bucket="smooth")

        # 3. Heavy chamfered top ballistic deflector cap + recessed seam grooves + crane lifting D-rings (Z=1.42..1.52)
        b.chamfer_box((0.0, 0.115, 1.445), (width + 0.02, 0.255, 0.082), cut=0.018, mat="mk_gunmetal", bucket="mech")
        b.box((0.0, 0.115, 1.488), (width * 0.88, 0.095, 0.012), "mk_steel_dark", bucket="fine")
        for sx_d in (-width * 0.34, width * 0.34):
            b.chamfer_box((sx_d, 0.115, 1.490), (0.092, 0.088, 0.022), cut=0.005, mat="mk_steel_dark", bucket="fine")
            b.ring((sx_d, 0.115, 1.508), 0.042, 0.024, 0.018, "mk_chrome", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

        # 4. Articulated rear (+Y) hydraulic stabilizer tripod struts, notched lock-pin brackets & spiked ground spades!
        for sx_l in (-width * 0.34, width * 0.34):
            # Main angled strut + lower tie-beam + diagonal triangulation cross-brace
            b.beam((sx_l, 0.18, 1.08), (sx_l, 0.85, 0.06), 0.062, 0.066, "mk_steel_frame", bucket="mech")
            b.beam((sx_l, 0.15, 0.14), (sx_l, 0.84, 0.06), 0.048, 0.048, "mk_gunmetal", bucket="mech")
            b.beam((sx_l, 0.17, 0.72), (sx_l, 0.54, 0.12), 0.036, 0.036, "mk_steel_frame", bucket="fine")
            # Notched elevation lock-pin sector bracket at upper strut pivot
            b.chamfer_box((sx_l, 0.195, 1.04), (0.098, 0.14, 0.16), cut=0.016, mat="mk_steel_dark", bucket="mech", axis="X")
            for pin_i in range(3):
                pz = 0.99 + pin_i * 0.042
                b.cylinder((sx_l, 0.22 + pin_i * 0.016, pz), 0.011, 0.116, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            # Hydraulic lock piston anchored in twin-ear machined clevis brackets w/ brass collar fittings
            b.hydraulic_piston((sx_l, 0.16, 0.44), (sx_l, 0.58, 0.44), barrel_r=0.028, rod_r=0.015, barrel_mat="mk_hazard_yellow")
            for cy_c in (0.17, 0.57):
                b.chamfer_box((sx_l, cy_c, 0.44), (0.082, 0.052, 0.068), cut=0.008, mat="mk_gunmetal", bucket="fine")
                b.cylinder((sx_l, cy_c, 0.44), 0.013, 0.098, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((sx_l, 0.37, 0.44), 0.034, 0.025, 0.024, "mkh_brass_copper", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            # Heavy bolted splayed ground anchor spade w/ twin forged ground-bite cleats at Z=0
            b.chamfer_box((sx_l, 0.85, 0.026), (0.21, 0.25, 0.048), cut=0.020, mat="mk_gunmetal", bucket="mech")
            for sp_x in (-0.068, +0.068):
                b.box((sx_l + sp_x, 0.85, 0.056), (0.022, 0.19, 0.042), "mk_steel_dark", bucket="fine")
                b.box((sx_l + sp_x, 0.945, 0.014), (0.028, 0.045, 0.028), "mk_steel_dark", bucket="fine")
            b.bolt_row((sx_l - 0.065, 0.91, 0.052), (sx_l + 0.065, 0.91, 0.052), 2, radius=0.013, height=0.014, mat="mk_chrome")
            b.bolt_row((sx_l - 0.065, 0.78, 0.052), (sx_l + 0.065, 0.78, 0.052), 2, radius=0.013, height=0.014, mat="mk_chrome")

        # 5. Defender-side (+Y) modular Picatinny/MOLLE tactical rail + dual ammo/medkit pouches!
        rail_w = width * 0.62
        b.chamfer_box((0.0, 0.185, 0.72), (rail_w, 0.036, 0.044), cut=0.005, mat="mk_steel_frame", bucket="fine")
        for rbx in (-rail_w * 0.42, rail_w * 0.42):
            b.box((rbx, 0.160, 0.72), (0.038, 0.048, 0.062), "mk_gunmetal", bucket="fine")
        # Left pouch: tactical tan magazine/ammo pouch w/ top flap, webbing straps & chrome buckle
        px_l = -width * 0.15
        b.chamfer_box((px_l, 0.245, 0.71), (width * 0.24, 0.115, 0.21), cut=0.014, mat="mkh_tactical_tan", bucket="mech")
        b.chamfer_box((px_l, 0.252, 0.785), (width * 0.25, 0.122, 0.068), cut=0.010, mat="mkh_tactical_tan", bucket="fine")
        for st_x in (-width * 0.06, +width * 0.06):
            b.box((px_l + st_x, 0.308, 0.715), (0.020, 0.012, 0.19), "mk_steel_dark", bucket="fine")
            b.box((px_l + st_x, 0.314, 0.752), (0.026, 0.012, 0.022), "mk_chrome", bucket="fine")
        # Right pouch: hard-shell olive-drab medkit/battery pack w/ chrome latches & green readiness LED
        px_r = +width * 0.15
        b.chamfer_box((px_r, 0.242, 0.71), (width * 0.24, 0.105, 0.195), cut=0.014, mat="mkh_olive_drab", bucket="mech")
        b.box((px_r, 0.296, 0.71), (width * 0.20, 0.014, 0.024), "mk_steel_dark", bucket="fine")
        for lx in (-width * 0.065, +width * 0.065):
            b.box((px_r + lx, 0.298, 0.775), (0.024, 0.018, 0.036), "mk_chrome", bucket="fine")
        b.box((px_r + width * 0.075, 0.296, 0.655), (0.024, 0.010, 0.014), "mkh_emissive_green", bucket="raw")

        b.pop_xform()

    # Center shield wing + angled left & right flanking wings joined by armored barrel-hinge pivot columns!
    _shield_wing((0.0, -0.14, 0.0), width=1.66, yaw_deg=0.0, has_slit=True, outer_handle_side=0.0)
    _shield_wing((-1.36, 0.04, 0.0), width=1.18, yaw_deg=+18.0, has_slit=False, outer_handle_side=-1.0)
    _shield_wing((+1.36, 0.04, 0.0), width=1.18, yaw_deg=-18.0, has_slit=False, outer_handle_side=+1.0)

    # Heavy armored barrel-hinge pivot columns + vertical ballistic gap seals connecting the 3 modular wings
    for sx_h in (-0.82, +0.82):
        b.cylinder((sx_h, -0.10, 0.72), 0.058, 1.38, "mk_gunmetal", segs=18, bucket="smooth")
        b.box((sx_h, -0.04, 0.72), (0.052, 0.12, 1.34), "mk_steel_dark", bucket="fine")
        t3.add_hinge_knuckle_pin(a, center=(sx_h, -0.09, 0.72), length=0.42, leaf_w=0.075, leaf_t=0.014, knuckle_r=0.020, knuckles=5)
        for hz in (0.24, 0.72, 1.20):
            b.cylinder((sx_h, -0.10, hz), 0.080, 0.11, "mk_chrome", segs=18, bucket="smooth")
            b.ring((sx_h, -0.10, hz), 0.084, 0.074, 0.026, "mk_steel_dark", segs=18, bucket="fine")
        b.hex_bolt((sx_h, -0.10, 1.418), radius=0.024, height=0.018, mat="mk_chrome", washer=True)

    # Defender-side (+Y) IFF tactical status junction box + recessed keypad on center wing
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.095, 1.05), width=0.22, height=0.18, depth=0.065, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi))
    t3.add_rivet_seam_strip(a, p0=(-0.72, -0.295, 0.58), p1=(0.72, -0.295, 0.58), width=0.036, thick=0.008, pitch=0.11, up=(0.0, -1.0, 0.0))

    # Front tactical warning stencil cleanly seated on center lower glacis
    b.atlas_quad((0.0, -0.355, 0.40), 0.62, 0.20, atlas="signage", region="restricted_access", facing="-Y", tilt_x=math.radians(8))


def build_mkh_automated_point_turret(b: HangarArmoryBuilder) -> None:
    """14. Tier-3 AAA Pedestal-mounted twin-barrel automated point-defense sentry turret (ZERO mk_glass!)
    on machined anchor flange w/ ballistic ERA cheek plates, baffled FLIR optical turret, louvers & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # 1. Heavy octagonal armored mounting ring + Tier-3 machined anchor flange & slewing bearing (Z = 0.0 .. 0.34)
    b.cylinder((0.0, 0.0, 0.045), 0.64, 0.09, "mk_gunmetal", segs=8, bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 0.0), outer_r=0.60, inner_r=0.44, height=0.10, bolt_count=10, gusset_count=6)
    b.ring((0.0, 0.0, 0.16), 0.50, 0.36, 0.14, "mk_armor_hull", segs=24, bucket="plate")
    b.ring((0.0, 0.0, 0.26), 0.44, 0.34, 0.075, "mk_steel_dark", segs=28, bucket="fine")
    b.bolt_circle((0.0, 0.0, 0.30), 0.40, 16, bolt_r=0.010, bolt_h=0.012, mat="mk_chrome")
    b.ring((0.0, 0.0, 0.13), 0.515, 0.495, 0.036, "mk_hazard_yellow", segs=24, bucket="fine")

    # 2. Rotating azimuth yoke cradle & elevation servo trunnions (Z = 0.30 .. 0.86)
    b.chamfer_box((0.0, 0.04, 0.42), (0.64, 0.60, 0.22), cut=0.04, mat="mk_armor_hull", bucket="plate")
    for sx in (-0.34, +0.34):
        b.chamfer_box((sx, 0.02, 0.66), (0.14, 0.38, 0.46), cut=0.025, mat="mk_gunmetal", bucket="plate")
        b.cylinder((sx * 1.18, 0.02, 0.78), 0.125, 0.10, "mk_steel_frame", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.bolt_circle((sx * 1.32, 0.02, 0.78), 0.095, 6, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0), bolt_r=0.009, bolt_h=0.010, mat="mk_chrome")

    # 3. Pitch-elevated armored weapon receiver housing (+10 deg upward elevation, facing -Y!)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.02, 0.78))) @ _rot_mat((math.radians(-10.0), 0.0, 0.0)))
    b.chamfer_box((0.0, 0.06, 0.02), (0.48, 0.78, 0.38), cut=0.045, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((0.0, 0.12, 0.22), (0.36, 0.62, 0.10), cut=0.025, mat="mk_gunmetal", bucket="mech")
    t3.add_ballistic_reactive_armor_tile(a, center=(0.0, 0.12, 0.275), width=0.32, height=0.44, thick=0.036, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_rivet_seam_strip(a, p0=(-0.22, -0.28, 0.14), p1=(-0.22, 0.38, 0.14), width=0.036, thick=0.007, pitch=0.10, up=(-1.0, 0.0, 0.0))
    # Rear Tier-3 cooling louvers & hydraulic recoil dampers
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.455, 0.02), width=0.36, height=0.24, depth=0.038, blade_count=5, angle_deg=24.0, rot=(0.0, 0.0, math.pi))
    for sx in (-0.14, +0.14):
        b.cylinder((sx, 0.38, -0.08), 0.042, 0.24, "mkh_brass_copper", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. TWIN HEAVY FLUTED AUTOCANNON BARRELS w/ perforated cooling jackets & muzzle brakes (-Y)!
    for sx in (-0.115, +0.115):
        b.cylinder((sx, -0.44, 0.02), 0.068, 0.26, "mk_gunmetal", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((sx, -0.76, 0.02), 0.046, 0.46, "mk_steel_dark", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        for fi in range(5):
            fy = -0.58 - fi * 0.095
            b.ring((sx, fy, 0.02), 0.062, 0.046, 0.024, "mk_gunmetal", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((sx, -1.10, 0.02), 0.028, 0.36, "mk_chrome", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.chamfer_box((sx, -1.30, 0.02), (0.072, 0.14, 0.072), cut=0.014, mat="mk_steel_dark", bucket="fine")
        b.cylinder((sx, -1.375, 0.02), 0.022, 0.02, "mk_steel_dark", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((0.0, -0.86, 0.02), (0.24, 0.06, 0.065), "mk_gunmetal", bucket="fine")
    b.cylinder((0.0, -0.68, -0.07), 0.022, 0.58, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # 5. Starboard Articulated OPAQUE Optical/FLIR Targeting Sensor Pod (+X side, ZERO mk_glass!)
    b.chamfer_box((0.36, -0.06, 0.10), (0.24, 0.34, 0.24), cut=0.025, mat="mk_gunmetal", bucket="mech")
    t3.add_holo_projector_emitter_lens(
        a, center=(0.36, -0.235, 0.12), radius=0.074, height=0.052,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", baffle_mat="dark",
        ring_mat="chrome", emitter_mat="emi_cyan",
    )
    b.cylinder((0.42, -0.24, 0.02), 0.024, 0.04, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.42, -0.262, 0.02), 0.014, 0.010, "mk_emissive_red", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # 6. Port Helical/Cylindrical Armored Ammo Drum Canister (-X side) + segmented belted ammo feed chute!
    b.cylinder((-0.40, 0.08, 0.0), 0.18, 0.36, "mkh_olive_drab", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((-0.40, -0.10, 0.0), 0.19, 0.14, 0.036, "mk_hazard_yellow", segs=22, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_circle((-0.40, -0.185, 0.0), 0.14, 8, rot=(math.pi * 0.5, 0.0, 0.0), bolt_r=0.009, bolt_h=0.010, mat="mk_chrome")
    for ci in range(5):
        t = ci / 4.0
        cx = -0.34 + t * 0.14
        cz = 0.14 + math.sin(t * math.pi) * 0.06
        b.box((cx, 0.04, cz), (0.040, 0.12, 0.032), "mk_steel_dark" if ci % 2 == 0 else "mkh_brass_copper", bucket="fine", rot=(0.0, math.radians(-18 + ci * 9), 0.0))

    # Top IFF transponder mast & caged Fresnel red armed warning beacon
    b.cylinder((0.0, 0.28, 0.34), 0.014, 0.22, "mk_chrome", segs=10, bucket="smooth")
    t3.add_fresnel_strobe_beacon(a, center=(-0.12, 0.24, 0.27), radius=0.042, height=0.10, guard_posts=4, emitter_mat="emi_red")
    b.pop_xform()


def build_mkh_field_comms_uplink_case(b: HangarArmoryBuilder) -> None:
    """15. Tier-3 AAA Ruggedized open military field communications transit case (100% opaque Nanite)
    on folding legs with hooded COM-11 MFD bezel, breaker bank, compression latches, knuckle hinges & uplink mast."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    table_z = 0.78

    # 1. Four folding telescoping tubular quad legs with machined anchor feet & cross-braces (Z = 0.0 .. 0.78)
    leg_top = [(-0.44, -0.26), (0.44, -0.26), (0.44, 0.26), (-0.44, 0.26)]
    leg_bot = [(-0.56, -0.38), (0.56, -0.38), (0.56, 0.38), (-0.56, 0.38)]
    for (tx, ty), (bx, by) in zip(leg_top, leg_bot):
        b.tube((tx, ty, table_z), (bx, by, 0.04), 0.022, "mk_gunmetal", segs=12)
        mx, my = (tx + bx) * 0.5, (ty + by) * 0.5
        b.cylinder((mx, my, 0.42), 0.030, 0.065, "mk_hazard_yellow", segs=12, bucket="fine")
        t3.add_machined_anchor_flange(a, center=(bx, by, 0.0), outer_r=0.062, inner_r=0.024, height=0.040, bolt_count=6, gusset_count=4)
        # Upper corner leg gusset bracket tying frame under case
        t3.add_gusset_bracket_rib(
            a, center=(tx, ty, table_z - 0.14), length=0.14, height=0.13, thick=0.016,
            flange_w=0.042, lightening_holes=1, rot=(0.0, 0.0, math.atan2(-ty, -tx)),
        )
    b.tube((-0.50, -0.32, 0.36), (0.50, -0.32, 0.36), 0.014, "mk_steel_frame", segs=10)
    b.tube((-0.50, +0.32, 0.36), (0.50, +0.32, 0.36), 0.014, "mk_steel_frame", segs=10)
    b.tube((-0.50, -0.32, 0.36), (-0.50, +0.32, 0.36), 0.014, "mk_steel_frame", segs=10)
    b.tube((+0.50, -0.32, 0.36), (+0.50, +0.32, 0.36), 0.014, "mk_steel_frame", segs=10)

    # 2. Lower ruggedized olive-drab molded Pelican-style field transit case body (Z = 0.78 .. 0.98)
    b.chamfer_box((0.0, 0.0, table_z + 0.10), (1.02, 0.64, 0.20), cut=0.028, mat="mkh_olive_drab", bucket="plate")
    for rx in (-0.34, -0.11, 0.11, 0.34):
        b.box((rx, -0.326, table_z + 0.10), (0.032, 0.022, 0.16), "mkh_olive_drab", bucket="fine")
    for sx in (-0.52, 0.52):
        b.tube((sx, -0.10, table_z + 0.08), (sx, 0.10, table_z + 0.08), 0.014, "mkh_rubber_tire", segs=10)
    # Tier-3 recessed compression latches on front (-Y) + knuckle hinges on rear spine (+Y) + seam rivets
    for lx in (-0.28, 0.28):
        t3.add_compression_latch_handle(a, center=(lx, -0.322, table_z + 0.14), width=0.092, height=0.115, depth=0.028)
        t3.add_hinge_knuckle_pin(a, center=(lx, 0.322, table_z + 0.195), length=0.13, leaf_w=0.052, leaf_t=0.010, knuckle_r=0.014, knuckles=5, rot=(0.0, math.pi * 0.5, math.pi))
    t3.add_rivet_seam_strip(a, p0=(-0.44, -0.324, table_z + 0.045), p1=(0.44, -0.324, table_z + 0.045), width=0.028, thick=0.006, pitch=0.095, rivet_r=0.0045, up=(0.0, -1.0, 0.0))
    t3.add_angled_louver_vent_grille(a, center=(0.515, 0.0, table_z + 0.10), width=0.38, height=0.13, depth=0.034, blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_cooling_fin_heatsink_block(a, center=(-0.12, 0.33, table_z + 0.10), width=0.42, depth=0.07, height=0.14, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.24, 0.33, table_z + 0.10), width=0.22, height=0.14, depth=0.065, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))

    # 3. Recessed upper tactical operator deck: keyboard, breaker switches, rotary dials, handset!
    deck_z = table_z + 0.205
    b.box((0.0, 0.0, deck_z - 0.006), (0.94, 0.56, 0.020), "mk_steel_dark", bucket="mech")
    b.box((-0.10, -0.06, deck_z + 0.010), (0.54, 0.24, 0.018), "mk_gunmetal", bucket="fine")
    for kr in range(4):
        for kc in range(10):
            kx = -0.33 + kc * 0.050
            ky = -0.14 + kr * 0.052
            b.box((kx, ky, deck_z + 0.024), (0.036, 0.036, 0.014), "mk_steel_dark", bucket="fine")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.30, 0.0, deck_z + 0.014), width=0.28, height=0.22, depth=0.026, cols=4, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    # Tactical push-to-talk military radio handset resting on left cradle + curly helical cord!
    b.chamfer_box((-0.40, -0.02, deck_z + 0.045), (0.065, 0.24, 0.055), cut=0.012, mat="mkh_rubber_tire", bucket="fine")
    b.helical_coil((-0.44, 0.14, deck_z + 0.045), coil_r=0.024, height=0.16, turns=6.0, tube_r=0.007, steps_per_turn=14, ring_segs=6, mat="mkh_rubber_tire", rot=(math.pi * 0.5, 0.0, 0.0))
    # Side lithium field battery packs snapped onto -X flank + bolted inspection plate
    b.chamfer_box((-0.55, 0.0, table_z + 0.08), (0.12, 0.34, 0.18), cut=0.015, mat="mkh_tactical_tan", bucket="mech")
    b.box((-0.614, 0.0, table_z + 0.12), (0.010, 0.14, 0.022), "mkh_emissive_green", bucket="raw")
    t3.add_recessed_hex_bolt_plate(a, center=(-0.612, 0.0, table_z + 0.05), width=0.22, height=0.08, thick=0.010, cols=3, rows=1, bolt_r=0.006, rot=(0.0, -math.pi * 0.5, 0.0))

    # 4. Hinged Open Armored Upper Lid (102 deg open) w/ Tier-3 Hooded COM-11 MFD Bezel (ZERO mk_glass!)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.30, table_z + 0.20))) @ _rot_mat((math.radians(102.0), 0.0, 0.0)))
    b.chamfer_box((0.0, -0.32, 0.06), (1.02, 0.64, 0.12), cut=0.025, mat="mkh_olive_drab", bucket="plate")
    b.box((0.0, -0.32, 0.002), (0.94, 0.56, 0.018), "mk_steel_dark", bucket="mech")
    b.pop_xform()

    lid_tilt = math.radians(-12.0)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.31, table_z + 0.51))) @ _rot_mat((lid_tilt, 0.0, 0.0)))
    t3.add_recessed_mfd_bezel_screen(
        a, center=(0.0, -0.004, 0.0), width=0.68, height=0.42, depth=0.048,
        tile="subspace_comms", hood_depth=0.042, rot=(0.0, 0.0, 0.0),
    )
    for sx_s in (-0.42, +0.42):
        t3.add_angled_louver_vent_grille(a, center=(sx_s, -0.002, 0.0), width=0.11, height=0.34, depth=0.028, blade_count=7, angle_deg=22.0)
    for bi in range(5):
        lcol = "mkh_emissive_green" if bi < 3 else ("mk_emissive_amber" if bi == 3 else "mk_emissive_red")
        b.box((-0.26 + bi * 0.045, -0.014, 0.24), (0.030, 0.010, 0.016), lcol, bucket="raw")
    # Exterior armored lid reinforcement bolt plates flush on +Y back of lid
    t3.add_recessed_hex_bolt_plate(a, center=(-0.26, 0.072, 0.0), width=0.30, height=0.24, thick=0.012, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_hex_bolt_plate(a, center=(+0.26, 0.072, 0.0), width=0.30, height=0.24, thick=0.012, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()

    # 5. Rear-mounted Telescoping Directional Microwave/Dipole Uplink Antenna Mast rising to Z = 2.15m!
    mast_x, mast_y = 0.44, 0.36
    b.chamfer_box((mast_x, mast_y, table_z + 0.14), (0.14, 0.14, 0.26), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.cylinder((mast_x, mast_y, 1.15), 0.026, 0.48, "mk_gunmetal", segs=14, bucket="smooth")
    b.cylinder((mast_x, mast_y, 1.56), 0.020, 0.42, "mk_chrome", segs=14, bucket="smooth")
    b.cylinder((mast_x, mast_y, 1.92), 0.014, 0.38, "mk_chrome", segs=12, bucket="smooth")
    for cz in (1.38, 1.76):
        b.cylinder((mast_x, mast_y, cz), 0.032, 0.038, "mk_hazard_yellow", segs=14, bucket="fine")
    dish_prof = [(0.02, 0.0), (0.12, 0.02), (0.22, 0.07), (0.28, 0.14), (0.29, 0.155), (0.26, 0.155), (0.18, 0.06), (0.04, 0.015)]
    b.lathe(dish_prof, center=(mast_x, mast_y - 0.04, 1.96), segs=22, mat="mkh_tactical_tan", bucket="smooth", rot=(math.radians(72), 0.0, math.radians(-18)), closed=True)
    t3.add_holo_projector_emitter_lens(a, center=(mast_x - 0.04, mast_y - 0.18, 2.02), radius=0.048, height=0.06, rot=(math.radians(72), 0.0, math.radians(-18)))
    t3.add_fresnel_strobe_beacon(a, center=(mast_x, mast_y, 2.11), radius=0.042, height=0.13, guard_posts=4, emitter_mat="emi_red")
    t3.add_braided_hose_loom(
        a, p0=(mast_x, mast_y, 1.88), p1=(mast_x + 0.07, mast_y + 0.03, 1.44),
        p2=(mast_x + 0.06, mast_y + 0.02, 1.08), p3=(mast_x - 0.04, mast_y - 0.06, 0.94),
        radius=0.010, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )


def build_mkh_armor_workbench_station(b: HangarArmoryBuilder) -> None:
    """16. Tier-3 AAA Heavy-duty gunsmith / armor-tech calibration bench (100% opaque Nanite, SmartObject
    worktop Z=0.92 & outer bounds preserved) with recessed drawers, hooded ENG-02 MFD, breaker panel & vice."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, d, top_z = 2.60, 0.96, 0.92

    # 1. Heavy welded H-beam steel legs, machined deck anchor flanges, structural knee gussets & tool cabinet
    for sx in (-1.18, 1.18):
        for sy in (-0.38, 0.38):
            b.ibeam((sx, sy, 0.02), (sx, sy, top_z - 0.04), depth=0.085, flange_w=0.085, web_t=0.018, flange_t=0.020, mat="mk_gunmetal")
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.0), outer_r=0.086, inner_r=0.044, height=0.042, bolt_count=6, gusset_count=4)
        b.box((sx, 0.0, 0.24), (0.06, 0.78, 0.06), "mk_steel_frame", bucket="mech")
        # Under-worktop gusset brackets bracing H-beam legs
        t3.add_gusset_bracket_rib(a, center=(sx, -0.34, top_z - 0.26), length=0.20, height=0.20, thick=0.018, flange_w=0.052, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_gusset_bracket_rib(a, center=(sx, +0.34, top_z - 0.26), length=0.20, height=0.20, thick=0.018, flange_w=0.052, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    # Lower grated storage shelf (Z = 0.24) + heavy steel worktop (Z = 0.92)
    b.perforated_grate((-0.44, 0.0, 0.25), 1.48, 0.78, thick=0.026, cell_x=0.18, cell_y=0.14, bar_t=0.012, mat="mk_grate", frame_mat="mk_gunmetal")
    # Under-bench red 4-drawer mechanic tool chest w/ Tier-3 recessed drawer pull fronts (+0.72)
    b.chamfer_box((+0.72, -0.02, 0.52), (0.74, 0.78, 0.68), cut=0.018, mat="mk_accent_red", bucket="plate")
    for di in range(4):
        dz = 0.28 + di * 0.155
        t3.add_recessed_drawer_pull_front(
            a, center=(+0.72, -0.415, dz), width=0.64, height=0.132, thick=0.022,
            front_mat="accent_red", pull_mat="chrome",
        )
    # Lower shelf ammo case w/ compression latches + bench power-supply heatsink pack
    b.chamfer_box((-0.66, 0.0, 0.42), (0.64, 0.46, 0.30), cut=0.018, mat="mkh_olive_drab", bucket="plate")
    for lx in (-0.82, -0.50):
        t3.add_compression_latch_handle(a, center=(lx, -0.232, 0.48), width=0.082, height=0.105, depth=0.024)
    b.chamfer_box((-0.02, 0.04, 0.40), (0.44, 0.44, 0.26), cut=0.016, mat="mk_armor_hull", bucket="mech")
    t3.add_cooling_fin_heatsink_block(a, center=(-0.02, -0.19, 0.40), width=0.34, depth=0.06, height=0.18, fin_count=10)

    # Thick chamfered steel-bound worktop (exact Z=0.92) + rubberized gunsmith anti-static work mat!
    b.chamfer_box((0.0, 0.0, top_z), (w, d, 0.075), cut=0.016, mat="mk_armor_hull", bucket="plate")
    b.hazard_stripe_bar((0.0, -0.486, top_z), length=w * 0.96, height=0.055, depth=0.020, n_stripes=14, axis="X")
    b.box((-0.18, -0.08, top_z + 0.042), (1.16, 0.62, 0.012), "mkh_rubber_tire", bucket="fine")

    # 2. Vertical armored tool-pegboard backsplash + Tier-3 breaker/junction controls + overhead canopy (Z = 0.96 .. 2.08)
    for sx in (-1.22, 0.0, 1.22):
        b.box((sx, 0.42, 1.52), (0.085, 0.095, 1.16), "mk_gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(a, center=(sx, 0.37, 1.12), width=0.11, height=0.18, thick=0.012, cols=2, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0))
    b.chamfer_box((0.0, 0.40, 1.50), (2.46, 0.065, 0.98), cut=0.018, mat="mk_steel_dark", bucket="plate")
    t3.add_rivet_seam_strip(a, p0=(-1.16, 0.364, 1.94), p1=(1.16, 0.364, 1.94), width=0.036, thick=0.008, pitch=0.12, up=(0.0, -1.0, 0.0))
    t3.add_industrial_toggle_breaker_panel(a, center=(0.88, 0.362, 1.66), width=0.34, height=0.22, depth=0.036, cols=5, rows=2)
    t3.add_cable_gland_junction_box(a, center=(0.88, 0.358, 1.32), width=0.26, height=0.18, depth=0.075, glands_bottom=3, glands_side=1)
    t3.add_angled_louver_vent_grille(a, center=(-0.74, 0.362, 1.22), width=0.52, height=0.22, depth=0.036, blade_count=6, angle_deg=24.0)
    # Hanging sculpted gunsmith tools (wrenches, drivers, caliper)
    for tx in (-0.98, -0.82, -0.66, -0.50):
        tlen = 0.22 + (tx + 1.0) * 0.34
        b.box((tx, 0.345, 1.58 - tlen * 0.2), (0.024, 0.014, tlen), "mk_chrome", bucket="fine")
        b.ring((tx, 0.345, 1.58 + tlen * 0.32), 0.028, 0.014, 0.014, "mk_chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, 0.345, 1.58 - tlen * 0.70), 0.024, 0.012, 0.014, "mk_chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for si in range(5):
        sx_t = -0.24 + si * 0.085
        hcol = "mk_accent_red" if si % 2 == 0 else "mk_hazard_yellow"
        b.cylinder((sx_t, 0.345, 1.68), 0.016, 0.11, hcol, segs=10, bucket="fine")
        b.cylinder((sx_t, 0.345, 1.54), 0.006, 0.18, "mk_chrome", segs=8, bucket="smooth")
    b.box((0.36, 0.34, 1.62), (0.28, 0.018, 0.026), "mk_chrome", bucket="fine")
    b.box((0.26, 0.34, 1.56), (0.022, 0.018, 0.12), "mk_chrome", bucket="fine")
    b.box((0.40, 0.34, 1.56), (0.022, 0.018, 0.12), "mk_chrome", bucket="fine")
    # Overhead cantilevered light canopy & glowing warm LED work lamp bar (Z = 2.04)
    b.chamfer_box((0.0, 0.12, 2.04), (2.56, 0.72, 0.095), cut=0.02, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, 0.06, 1.988), (2.28, 0.14, 0.020), "mk_emissive_warm", bucket="raw")
    t3.add_rivet_seam_strip(a, p0=(-1.18, -0.242, 2.04), p1=(1.18, -0.242, 2.04), width=0.036, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0))
    for sx_cg in (-1.12, 1.12):
        t3.add_gusset_bracket_rib(a, center=(sx_cg, 0.34, 1.82), length=0.22, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))

    # 3. Heavy Cast-Iron Bench Vice (left-front) clamping a sci-fi pulse rifle for gunsmith servicing!
    vx, vy, vz = -0.78, -0.22, top_z + 0.04
    b.cylinder((vx, vy, vz + 0.02), 0.11, 0.04, "mk_accent_blue", segs=16, bucket="mech")
    b.chamfer_box((vx, vy + 0.04, vz + 0.10), (0.16, 0.18, 0.14), cut=0.014, mat="mk_accent_blue", bucket="mech")
    b.chamfer_box((vx, vy - 0.10, vz + 0.12), (0.16, 0.075, 0.14), cut=0.012, mat="mk_accent_blue", bucket="mech")
    b.box((vx, vy - 0.04, vz + 0.16), (0.17, 0.022, 0.055), "mk_chrome", bucket="fine")
    b.box((vx, vy - 0.075, vz + 0.16), (0.17, 0.022, 0.055), "mk_chrome", bucket="fine")
    b.cylinder((vx, vy - 0.18, vz + 0.09), 0.018, 0.14, "mk_chrome", segs=10, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((vx - 0.12, vy - 0.24, vz + 0.09), (vx + 0.12, vy - 0.24, vz + 0.09), 0.010, "mk_chrome", segs=8)
    b.scifi_pulse_rifle((-0.24, vy - 0.058, vz + 0.17), rot=(0.0, -math.pi * 0.5, 0.0), variant=0)

    # 4. Angled Diagnostic Oscilloscope / Calibration Monitor (right-rear) w/ Tier-3 Hooded MFD (ZERO mk_glass!)
    b.push_xform(Matrix.Translation(Vector((+0.84, 0.08, top_z + 0.24))) @ _rot_mat((0.0, 0.0, math.radians(-16.0))))
    b.chamfer_box((0.0, 0.0, 0.0), (0.64, 0.34, 0.42), cut=0.022, mat="mk_gunmetal", bucket="plate")
    t3.add_recessed_mfd_bezel_screen(
        a, center=(-0.06, -0.172, 0.02), width=0.44, height=0.32, depth=0.042,
        tile="hull_diag", hood_depth=0.032, rot=(0.0, 0.0, 0.0),
    )
    for di in range(4):
        b.cylinder((0.23, -0.180, -0.10 + di * 0.075), 0.022, 0.024, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()
    # Diagnostic braided probe lead loom looping from oscilloscope to rifle work area!
    t3.add_braided_hose_loom(
        a, p0=(0.68, -0.06, top_z + 0.14), p1=(0.52, -0.26, top_z + 0.16),
        p2=(0.28, -0.32, top_z + 0.09), p3=(0.14, -0.18, top_z + 0.08),
        radius=0.009, strands=2, segs=16, ring_segs=8, n_clamps=2,
    )

    # 5. Magnetic stainless parts trays, brass-fitting bins & bolt bowl on worktop
    for pi, px in enumerate((0.22, 0.44, 0.66)):
        b.chamfer_box((px, 0.22, top_z + 0.075), (0.18, 0.16, 0.072), cut=0.012, mat=("mk_accent_blue", "mk_hazard_yellow", "mk_accent_red")[pi], bucket="fine")
    b.ring((0.26, -0.26, top_z + 0.056), 0.085, 0.072, 0.028, "mk_chrome", segs=18, bucket="fine")
    b.cylinder((0.26, -0.26, top_z + 0.046), 0.076, 0.010, "mk_gunmetal", segs=18, bucket="fine")
    for bi in range(5):
        ba = bi * 1.25
        b.cylinder((0.26 + math.cos(ba) * 0.036, -0.26 + math.sin(ba) * 0.036, top_z + 0.058), 0.010, 0.026, "mkh_brass_copper", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, ba))


# ===========================================================================
# GROUP C — HIGH-DETAIL EXTERIOR FACADE & ROOFTOP GREEBLE ASSEMBLIES (17 - 24)
# ===========================================================================

def build_mkh_rooftop_sensor_mast_8m(b: HangarArmoryBuilder) -> None:
    """17. Tier-3 AAA 8m aerospace rooftop telemetry, lightning-arrester, and phased-array mast
    cluster w/ machined anchor flanges, NEMA transceiver bay, braided waveguide looms & Fresnel strobe."""
    ad = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # 1. Heavy octagonal bolted rooftop concrete & steel mounting plinth + Tier-3 machined anchor flange (Z = 0.0 .. 0.68)
    b.cylinder((0.0, 0.0, 0.24), 0.96, 0.48, "mk_concrete", segs=8, bucket="heavy", r_top=0.84)
    b.cylinder((0.0, 0.0, 0.54), 0.78, 0.14, "mk_gunmetal", segs=8, bucket="heavy")
    t3.add_machined_anchor_flange(ad, center=(0.0, 0.0, 0.60), outer_r=0.70, inner_r=0.46, height=0.085, bolt_count=12, gusset_count=6)
    # Weatherproof base transceiver equipment cabinet strapped to plinth w/ louvers, NEMA box & braided coax loom
    b.chamfer_box((0.0, -0.58, 0.54), (0.62, 0.36, 0.68), cut=0.022, mat="mk_armor_hull", bucket="plate")
    b.atlas_quad((0.0, -0.765, 0.60), 0.44, 0.20, atlas="signage", region="danger_high_voltage", facing="-Y")
    t3.add_angled_louver_vent_grille(ad, center=(0.0, -0.765, 0.34), width=0.46, height=0.20, depth=0.032, blade_count=5, angle_deg=24.0)
    t3.add_cable_gland_junction_box(ad, center=(0.315, -0.58, 0.54), width=0.22, height=0.24, depth=0.075, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_braided_hose_loom(
        ad, p0=(0.18, -0.44, 0.86), p1=(0.24, -0.26, 1.06), p2=(0.14, -0.12, 1.32), p3=(0.06, -0.04, 1.56),
        radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )

    # 2. Tapered triangulated 3-leg steel lattice lower mast rising from Z = 0.60 to Z = 5.40!
    n_bays = 6
    z0, z1 = 0.60, 5.40
    bay_h = (z1 - z0) / n_bays
    r_bot, r_top = 0.48, 0.20
    # 3 vertical tapered corner leg tubes
    for li in range(3):
        a = math.radians(90 + li * 120)
        p0 = (math.cos(a) * r_bot, math.sin(a) * r_bot, z0)
        p1 = (math.cos(a) * r_top, math.sin(a) * r_top, z1)
        b.tube(p0, p1, 0.036, "mk_steel_frame", segs=12)
    # Horizontal ring frames + X-diagonal lattice bracing per bay
    for bi in range(n_bays):
        za = z0 + bi * bay_h
        zb = z0 + (bi + 1) * bay_h
        ra = r_bot + (r_top - r_bot) * (bi / n_bays)
        rb = r_bot + (r_top - r_bot) * ((bi + 1) / n_bays)
        for li in range(3):
            a0 = math.radians(90 + li * 120)
            a1 = math.radians(90 + ((li + 1) % 3) * 120)
            pa0 = (math.cos(a0) * ra, math.sin(a0) * ra, za)
            pa1 = (math.cos(a1) * ra, math.sin(a1) * ra, za)
            pb0 = (math.cos(a0) * rb, math.sin(a0) * rb, zb)
            pb1 = (math.cos(a1) * rb, math.sin(a1) * rb, zb)
            b.tube(pb0, pb1, 0.020, "mk_gunmetal", segs=8)
            b.tube(pa0, pb1, 0.015, "mk_armor_hull", segs=8)
            b.tube(pa1, pb0, 0.015, "mk_armor_hull", segs=8)

    # Central coaxial waveguide spine + 4 anchored diagonal tensioned steel guy-rods with turnbuckles!
    b.cylinder((0.0, 0.0, 3.00), 0.068, 4.80, "mk_gunmetal", segs=16, bucket="smooth")
    for gi in range(4):
        ga = math.radians(45 + gi * 90)
        ca, sa = math.cos(ga), math.sin(ga)
        ax, ay = ca * 1.18, sa * 1.18
        # Rooftop anchor pad + eye clevis at Z = 0.0
        b.chamfer_box((ax, ay, 0.045), (0.28, 0.28, 0.09), cut=0.025, mat="mk_gunmetal", bucket="mech", rot=(0.0, 0.0, ga))
        b.bolt_circle((ax, ay, 0.092), 0.095, 4, bolt_r=0.014, bolt_h=0.014, mat="mk_chrome")
        # Tension guy rod rising to mid-mast collar (Z = 3.85) + machined turnbuckle barrel
        b.tube((ax, ay, 0.09), (ca * 0.28, sa * 0.28, 3.85), 0.014, "mk_chrome", segs=8)
        b.tube((ax * 0.78, ay * 0.78, 0.92), (ax * 0.68, ay * 0.68, 1.32), 0.028, "mkh_brass_copper", segs=10)

    # 3. Mid-level Maintenance Collar Ring & Dual Sculpted Spherical/Teardrop Radome Pods (Z = 3.85)
    b.ring((0.0, 0.0, 3.85), 0.56, 0.24, 0.14, "mk_gunmetal", segs=24, bucket="mech")
    b.ring((0.0, 0.0, 3.92), 0.58, 0.54, 0.04, "mk_hazard_yellow", segs=24, bucket="fine")
    for sx_rad, rz in ((-0.74, 3.88), (+0.74, 4.35)):
        # Cantilevered tubular mounting arm + bolted collar
        b.beam((0.0, 0.0, rz - 0.18), (sx_rad, 0.0, rz - 0.18), 0.065, 0.065, "mk_steel_frame", bucket="mech")
        b.cylinder((sx_rad, 0.0, rz - 0.14), 0.14, 0.12, "mk_gunmetal", segs=18, bucket="mech")
        # Sculpted white dielectric composite spherical radome pod w/ equatorial flange seam!
        b.sphere((sx_rad, 0.0, rz + 0.18), (0.30, 0.30, 0.34), "mkh_cryo_white", u_segs=24, v_segs=16, bucket="smooth")
        b.ring((sx_rad, 0.0, rz + 0.18), 0.315, 0.295, 0.032, "mk_accent_paint", segs=24, bucket="fine")

    # 4. Upper Tri-Sector Faceted Phased-Array AESA Telemetry Panels (Z = 5.45)
    b.cylinder((0.0, 0.0, 5.45), 0.28, 0.62, "mk_gunmetal", segs=18, bucket="mech")
    for pi in range(3):
        pa = math.radians(-90 + pi * 120)
        b.push_xform(Matrix.Translation(Vector((math.cos(pa) * 0.34, math.sin(pa) * 0.34, 5.50))) @ _rot_mat((0.0, 0.0, pa + math.pi * 0.5)))
        b.chamfer_box((0.0, 0.0, 0.0), (0.56, 0.12, 0.88), cut=0.022, mat="mk_armor_hull", bucket="plate", rot=(math.radians(-10), 0.0, 0.0))
        b.box((0.0, -0.065, 0.0), (0.44, 0.02, 0.72), "mkh_ceramic_composite", bucket="fine", rot=(math.radians(-10), 0.0, 0.0))
        # Subtle glowing cyan phased-array transceiver status strip
        b.box((0.0, -0.075, 0.32), (0.32, 0.012, 0.022), "mk_emissive_cyan", bucket="raw", rot=(math.radians(-10), 0.0, 0.0))
        b.pop_xform()

    # 5. Upper Tapered Lightning-Arrester Spire (Z = 5.75 .. 8.00), VHF Dipoles & Red Aviation Strobe!
    b.cylinder((0.0, 0.0, 6.86), 0.095, 2.24, "mk_chrome", segs=16, bucket="smooth", r_top=0.022)
    # Two orthogonal tiers of VHF dipole cross-bars & tip whips
    for dz, span in ((6.25, 0.72), (6.95, 0.50)):
        b.tube((-span, 0.0, dz), (+span, 0.0, dz), 0.016, "mk_armor_hull", segs=10)
        b.tube((0.0, -span, dz), (0.0, +span, dz), 0.016, "mk_armor_hull", segs=10)
        for sx_d in (-span, span):
            b.cylinder((sx_d, 0.0, dz), 0.012, 0.44, "mk_chrome", segs=8, bucket="smooth")
            b.cylinder((0.0, sx_d, dz), 0.012, 0.44, "mk_chrome", segs=8, bucket="smooth")
    # Caged Fresnel Red Aviation Anti-Collision Strobe at Z = 7.42 + copper lightning rod tip to 8.00m!
    t3.add_fresnel_strobe_beacon(ad, center=(0.0, 0.0, 7.40), radius=0.095, height=0.26, guard_posts=6, emitter_mat="emi_red")
    b.cylinder((0.0, 0.0, 7.84), 0.018, 0.34, "mkh_brass_copper", segs=12, bucket="smooth", r_top=0.004)


def build_mkh_facade_cooling_fin_bank_4m(b: HangarArmoryBuilder) -> None:
    """18. Tier-3 AAA 4m exterior architectural heat-exchanger fin array (grounded cleanly at z_min=0.0)
    w/ 24 titanium radiator blades, flanged elbows, rotary handwheel, gusset shoes & thermal NEMA box."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, d, h = 4.00, 0.92, 2.24

    # 1. Heavy chamfered armored outer heat-exchanger shroud frame (Z = 0.0 .. 2.24)
    b.chamfer_box((0.0, 0.02, 0.12), (w, d, 0.24), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, -0.02, h - 0.12), (w + 0.06, d + 0.14, 0.24), cut=0.035, mat="mk_gunmetal", bucket="heavy")
    for sx in (-1.90, +1.90):
        b.chamfer_box((sx, 0.02, h * 0.5), (0.20, d, h), cut=0.025, mat="mk_armor_hull", bucket="plate")
        b.bolt_row((sx, -0.45, 0.30), (sx, -0.45, h - 0.30), 6, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, height=0.014, mat="mk_chrome")
    # Recessed thermal core backplate + glowing warm-amber thermal exchange plenum behind blades!
    b.box((0.0, 0.34, h * 0.5), (3.64, 0.16, h - 0.36), "mk_steel_dark", bucket="mech")
    for gz in (0.64, 1.12, 1.60):
        b.box((0.0, 0.25, gz), (3.44, 0.024, 0.12), "mk_emissive_amber", bucket="raw")

    # 2. TWENTY-FOUR (24) STACKED BEVELED TITANIUM RADIATOR COOLING BLADES across 3.48m span!
    n_fins = 24
    fin_span = 3.44
    for fi in range(n_fins):
        fx = -fin_span * 0.5 + (fi / (n_fins - 1)) * fin_span
        fmat = "mk_armor_hull" if fi % 4 != 0 else "mk_steel_frame"
        b.chamfer_box((fx, -0.06, h * 0.5), (0.044, 0.62, h - 0.44), cut=0.010, mat=fmat, bucket="mech")

    # 3. Four horizontal burnished-copper pressurized heat-transfer manifold tubes piercing ALL 24 fins!
    for hz in (0.50, 0.90, 1.32, 1.72):
        b.cylinder((0.0, -0.20, hz), 0.042, 3.68, "mkh_copper_coil", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((0.0, +0.06, hz), 0.036, 3.68, "mkh_brass_copper", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Structural tie-brace collars at third-points
        for cx in (-1.16, 0.0, +1.16):
            b.ring((cx, -0.20, hz), 0.056, 0.040, 0.042, "mk_gunmetal", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 4. Twin vertical pressurized coolant feeder/return risers (grounded cleanly at Z>=0.02!) w/ flanged elbows & Tier-3 valve!
    for sx_p in (-1.78, +1.78):
        b.cylinder((sx_p, -0.32, (h + 0.08) * 0.5), 0.092, h + 0.04, "mk_steel_frame", segs=18, bucket="smooth")
        for fz in (0.42, 1.12, 1.82):
            b.flange_joint((sx_p, -0.32, fz), (0.0, 0.0, 0.0), 0.092, mat="mk_gunmetal", bolt_count=8)
        t3.add_flanged_pipe_elbow_manifold(a, center=(sx_p, -0.32, 0.50), pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, 0.0 if sx_p < 0 else math.pi))
        for hz in (0.50, 1.72):
            b.tube((sx_p, -0.32, hz), (sx_p * 0.92, -0.20, hz), 0.045, "mkh_brass_copper", segs=12)
    t3.add_rotary_handwheel_valve(a, center=(-1.78, -0.44, 1.12), radius=0.14, spokes=5, stem_h=0.095, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
    b.pressure_gauge((+1.78, -0.44, 1.38), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.062, glow_mat="mk_emissive_amber")
    b.pressure_gauge((+1.78, -0.44, 0.86), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.062, glow_mat="mk_emissive_cyan")

    # 5. Rear heavy wall-mounting gusset shoes, bolted inspection plates, thermal NEMA box & warning stencil
    for sx_b in (-1.62, 0.0, +1.62):
        for sz_b in (0.36, 1.88):
            b.chamfer_box((sx_b, 0.48, sz_b), (0.28, 0.14, 0.32), cut=0.02, mat="mk_gunmetal", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(sx_b, 0.46, 0.72), length=0.22, height=0.24, thick=0.020, flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_recessed_hex_bolt_plate(a, center=(-1.90, -0.45, 0.52), width=0.16, height=0.32, thick=0.012, cols=2, rows=3, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(+2.01, -0.04, 1.12), width=0.22, height=0.26, depth=0.080, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    b.atlas_quad((0.0, -0.532, h - 0.12), 0.88, 0.14, atlas="signage", region="hazard_trim", facing="-Y")


def build_mkh_heavy_conduit_elbow_4m(b: HangarArmoryBuilder) -> None:
    """19. Tier-3 AAA 90-degree external triple-pipe architectural conduit elbow (3.8m x 3.6m)
    w/ machined anchor flanges, rotary valve, NEMA transducer box, braided loom, gussets & hex plates."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # Sweeps vertically up from base (X = -1.25, Z = 0.0) -> 90-deg corner -> horizontally to (+1.95, Z = 3.10)!
    # Triple parallel industrial conduits at different radii/depths along Y:
    #   Main trunk (Y = 0.0, r = 0.24m), Secondary cryo/fuel line (Y = -0.38, r = 0.14m), Tertiary HV conduit (Y = +0.36, r = 0.13m)
    pipes = [
        (0.00,  0.24, "mk_armor_hull",    "mk_gunmetal",     6),
        (-0.38, 0.14, "mk_accent_paint",  "mkh_brass_copper", 5),
        (+0.36, 0.13, "mk_steel_frame",   "mk_gunmetal",     5),
    ]
    for py, pr, pmat, bmat, n_bel in pipes:
        # Vertical lower leg (Z = 0.08 .. 1.95)
        b.cylinder((-1.25, py, 1.02), pr, 1.88, pmat, segs=22, bucket="smooth")
        # Horizontal upper leg (X = 0.05 .. 1.95, Z = 3.15)
        b.cylinder((1.00, py, 3.15), pr, 1.90, pmat, segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Swept 90-degree curved elbow bend with ribbed metallic expansion bellows rings!
        b.curved_pipe_bend(
            (-1.25, py, 1.92),
            (-1.25, py, 3.15),
            (+0.08, py, 3.15),
            radius=pr,
            segs=20,
            ring_segs=20,
            mat=pmat,
            bellows_rings=n_bel,
            bellows_mat=bmat,
        )
        # Machined bolted flange joints at base, pre-bend, post-bend & exit end!
        b.flange_joint((-1.25, py, 0.12), (0.0, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=10 if pr > 0.2 else 8)
        b.flange_joint((-1.25, py, 1.90), (0.0, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=10 if pr > 0.2 else 8)
        b.flange_joint((+0.10, py, 3.15), (0.0, math.pi * 0.5, 0.0), pr, mat="mk_gunmetal", bolt_count=10 if pr > 0.2 else 8)
        b.flange_joint((+1.92, py, 3.15), (0.0, math.pi * 0.5, 0.0), pr, mat="mk_gunmetal", bolt_count=10 if pr > 0.2 else 8)

    # 2. Heavy structural steel wall/deck anchor saddle brackets tying all 3 pipes into one architectural unit!
    # Vertical-run wall anchor saddles (Z = 0.65 & Z = 1.45)
    for sz in (0.65, 1.45):
        b.chamfer_box((-1.25, 0.0, sz), (0.58, 1.18, 0.18), cut=0.024, mat="mk_gunmetal", bucket="heavy")
        b.chamfer_box((-1.62, 0.0, sz), (0.18, 1.32, 0.36), cut=0.025, mat="mk_steel_frame", bucket="plate")
        b.bolt_row((-1.72, -0.52, sz + 0.10), (-1.72, +0.52, sz + 0.10), 4, rot=(0.0, -math.pi * 0.5, 0.0), radius=0.018, height=0.016, mat="mk_chrome")
        b.bolt_row((-1.72, -0.52, sz - 0.10), (-1.72, +0.52, sz - 0.10), 4, rot=(0.0, -math.pi * 0.5, 0.0), radius=0.018, height=0.016, mat="mk_chrome")
    # Horizontal-run roof/soffit anchor saddles (X = 0.65 & X = 1.45)
    for sx in (0.65, 1.45):
        b.chamfer_box((sx, 0.0, 3.15), (0.18, 1.18, 0.58), cut=0.024, mat="mk_gunmetal", bucket="heavy")
        b.chamfer_box((sx, 0.0, 3.52), (0.36, 1.32, 0.16), cut=0.025, mat="mk_steel_frame", bucket="plate")
        b.bolt_row((sx, -0.52, 3.61), (sx, +0.52, 3.61), 4, radius=0.018, height=0.016, mat="mk_chrome")

    # Heavy bolted concrete/steel base manifold plinth + Tier-3 machined anchor flanges anchoring pipes cleanly at Z = 0.0!
    b.chamfer_box((-1.25, 0.0, 0.05), (0.86, 1.38, 0.10), cut=0.025, mat="mk_concrete", bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(-1.25, 0.0, 0.10), outer_r=0.32, inner_r=0.23, height=0.068, bolt_count=10, gusset_count=4)
    for sz in (0.65, 1.45):
        t3.add_recessed_hex_bolt_plate(a, center=(-1.25, 0.592, sz), width=0.44, height=0.14, thick=0.012, cols=3, rows=1, rot=(-math.pi * 0.5, 0.0, 0.0))

    # 3. Diagonal structural knee-brace gusset strut + bolted gusset rib + Tier-3 transducer NEMA box & braided loom!
    b.ibeam((-1.02, 0.0, 1.25), (0.48, 0.0, 2.92), depth=0.14, flange_w=0.12, web_t=0.024, flange_t=0.024, mat="mk_steel_frame")
    t3.add_gusset_bracket_rib(a, center=(-0.96, 0.0, 1.56), length=0.28, height=0.28, thick=0.022, flange_w=0.068, lightening_holes=2, rot=(0.0, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(-0.78, -0.54, 2.52), width=0.40, height=0.36, depth=0.20, glands_bottom=3, glands_side=1)
    b.pressure_gauge((-0.88, -0.66, 2.58), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((-0.68, -0.66, 2.58), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, glow_mat="mk_emissive_amber")
    t3.add_rotary_handwheel_valve(a, center=(-1.25, -0.56, 1.12), radius=0.13, spokes=5, stem_h=0.09, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red")
    t3.add_braided_hose_loom(
        a, p0=(-0.78, -0.54, 2.34), p1=(-0.78, -0.64, 1.85), p2=(-0.98, -0.56, 1.62), p3=(-1.14, -0.44, 1.48),
        radius=0.017, strands=2, segs=18, ring_segs=10, n_clamps=2,
    )
    b.atlas_quad((-1.25, -0.60, 0.65), 0.42, 0.12, atlas="signage", region="hazard_trim", facing="-Y")


def build_mkh_rooftop_maintenance_hatch(b: HangarArmoryBuilder) -> None:
    """20. Tier-3 AAA Raised pressurized rooftop access penthouse/hatch (3.2m x 2.4m, ZERO mk_glass!)
    w/ rotary dogging wheel, opaque baffled porthole sight, knuckle hinges, telescoping lift struts & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, d = 3.20, 2.40

    # 1. Heavy bolted rooftop curb flashing skirt & battered pressurized coaming base (Z = 0.0 .. 0.78)
    b.chamfer_box((0.0, 0.0, 0.055), (w, d, 0.11), cut=0.05, mat="mk_gunmetal", bucket="heavy")
    b.bolt_row((-1.46, -1.12, 0.115), (+1.46, -1.12, 0.115), 8, radius=0.020, height=0.018, mat="mk_chrome")
    b.bolt_row((-1.46, +1.12, 0.115), (+1.46, +1.12, 0.115), 8, radius=0.020, height=0.018, mat="mk_chrome")
    b.bolt_row((-1.52, -0.96, 0.115), (-1.52, +0.96, 0.115), 6, radius=0.020, height=0.018, mat="mk_chrome")
    b.bolt_row((+1.52, -0.96, 0.115), (+1.52, +0.96, 0.115), 6, radius=0.020, height=0.018, mat="mk_chrome")

    # Tapered battered armored penthouse coaming trunk rising to sloped top (front Z=0.72, rear Z=0.98)
    bot_pts = [(-1.42, -1.02), (1.42, -1.02), (1.42, 1.02), (-1.42, 1.02)]
    top_pts = [(-1.30, -0.92), (1.30, -0.92), (1.30, 0.92), (-1.30, 0.92)]
    b.tapered_prism(bot_pts, top_pts, z0=0.10, z1=0.76, mat="mk_armor_hull", bucket="plate")
    # Reinforced structural corner ribs & hazard chevron trim along coaming front (-Y)
    for sx in (-1.34, +1.34):
        for sy in (-0.94, +0.94):
            b.chamfer_box((sx, sy, 0.44), (0.18, 0.18, 0.66), cut=0.025, mat="mk_gunmetal", bucket="mech")
    b.hazard_stripe_bar((0.0, -0.99, 0.22), length=2.40, height=0.10, depth=0.04, n_stripes=12, axis="X")
    # Front access boarding step cleat & pressurized signage plate
    b.perforated_grate((0.0, -1.16, 0.28), 1.12, 0.34, thick=0.032, cell_x=0.16, cell_y=0.12, bar_t=0.014, mat="mk_grate", frame_mat="mk_gunmetal")
    b.atlas_quad((0.0, -0.975, 0.54), 0.92, 0.24, atlas="signage", region="airlock_pressurized", facing="-Y")

    # 2. Heavy Sloped Chamfered Pressurized Blast-Hatch Lid (tilted 8 deg forward for drainage!)
    lid_tilt = math.radians(8.0)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 0.88))) @ _rot_mat((lid_tilt, 0.0, 0.0)))
    # Thick rubber pressure gasket collar beneath lid
    b.chamfer_box((0.0, 0.0, -0.09), (2.48, 1.76, 0.06), cut=0.04, mat="mkh_rubber_tire", bucket="fine")
    # Primary armored blast hatch slab + beveled reinforcement X-ribs
    b.chamfer_box((0.0, 0.0, 0.02), (2.56, 1.82, 0.18), cut=0.05, mat="mk_armor_hull", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.13), (2.16, 1.42, 0.075), cut=0.04, mat="mk_steel_frame", bucket="plate")
    for rx in (-0.76, +0.76):
        b.box((rx, 0.0, 0.14), (0.12, 1.66, 0.075), "mk_gunmetal", bucket="mech")
    # Central machined Tier-3 submarine/airlock wheel-lock dogging handwheel!
    b.cylinder((0.0, -0.06, 0.20), 0.16, 0.08, "mk_gunmetal", segs=18, bucket="mech")
    t3.add_rotary_handwheel_valve(a, center=(0.0, -0.06, 0.24), radius=0.34, spokes=6, stem_h=0.10, wheel_mat="accent_red")
    # 6 peripheral heavy mechanical dogging cam-clamps latching the hatch lid down!
    for dx in (-0.84, 0.0, +0.84):
        for dy in (-0.88, +0.88):
            b.chamfer_box((dx, dy, 0.04), (0.14, 0.14, 0.18), cut=0.015, mat="mk_gunmetal", bucket="fine")
            b.cylinder((dx, dy, 0.15), 0.024, 0.08, "mk_chrome", segs=10, bucket="fine")
            b.box((dx, dy + (0.06 if dy > 0 else -0.06), 0.17), (0.036, 0.14, 0.026), "mk_hazard_yellow", bucket="fine")
    # Recessed OPAQUE baffled circular pressure indicator porthole on hatch lid (ZERO mk_glass!)
    t3.add_holo_projector_emitter_lens(
        a, center=(-0.56, -0.06, 0.18), radius=0.18, height=0.065,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    b.bolt_circle((-0.56, -0.06, 0.212), 0.17, 8, bolt_r=0.010, bolt_h=0.010, mat="mk_chrome")
    b.pop_xform()

    # 3. Twin heavy forged rear Tier-3 knuckle hinges + telescoping hydraulic lift-assist struts (+Y rear) & curb tie-downs
    for sx_h in (-0.82, +0.82):
        b.chamfer_box((sx_h, 0.96, 0.78), (0.24, 0.26, 0.34), cut=0.02, mat="mk_gunmetal", bucket="mech")
        t3.add_hinge_knuckle_pin(a, center=(sx_h, 0.98, 0.96), length=0.34, leaf_w=0.095, leaf_t=0.020, knuckle_r=0.038, knuckles=5, rot=(0.0, math.pi * 0.5, math.pi))
    for sx_p in (-1.38, +1.38):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx_p, 0.55, 0.22), p1=(sx_p, 0.18, 0.86), barrel_r=0.038, extend_frac=0.48, stages=2)
    for tx in (-1.42, 1.42):
        t3.add_tie_down_d_ring_recess(a, center=(tx, -1.04, 0.115), size=0.16, depth=0.026, ring_r=0.042)

    # 4. Perimeter tubular rooftop safety grab-rails (left/right flanks) & caged Fresnel amber warning beacon!
    for sx_r in (-1.50, +1.50):
        pts_rail = [
            Vector((sx_r, -0.82, 0.10)),
            Vector((sx_r, -0.82, 1.12)),
            Vector((sx_r, +0.82, 1.12)),
            Vector((sx_r, +0.82, 0.10)),
        ]
        b.sweep_polyline(pts_rail, radius=0.024, ring_segs=10, mat="mk_hazard_yellow", bucket="smooth")
        b.tube((sx_r, -0.82, 0.64), (sx_r, +0.82, 0.64), 0.018, "mk_chrome", segs=10)
    t3.add_fresnel_strobe_beacon(a, center=(1.50, -0.82, 1.14), radius=0.072, height=0.24, guard_posts=6)


def build_mkh_exterior_exhaust_hood_4m(b: HangarArmoryBuilder) -> None:
    """21. Tier-3 AAA Sloped armored wall-mounted industrial exhaust deflector hood (4m) with
    Tier-3 louvered baffles, gusset brackets, grated drip trench, flanged sump drain & hex plates."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w, h = 4.00, 2.22

    # 1. Heavy bolted wall-mounting back-flange surround (Y = +0.52, Z = 0.0 .. 2.22)
    b.chamfer_box((0.0, 0.50, h * 0.5), (w, 0.22, h), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    b.bolt_row((-1.86, 0.38, 2.10), (+1.86, 0.38, 2.10), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, height=0.016, mat="mk_chrome")
    b.bolt_row((-1.86, 0.38, 0.12), (+1.86, 0.38, 0.12), 10, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, height=0.016, mat="mk_chrome")

    # 2. Sloped cantilevered armored deflector hood cowling (top canopy + thick side cheeks + acoustic ribs!)
    # Side cheek profile in YZ (extruded along X) overhanging outward toward -Y!
    cheek_pts = [(0.42, 0.36), (-0.64, 0.58), (-0.64, 1.08), (-0.42, 1.88), (0.42, 2.20)]
    for sx_c in (-1.84, 0.0, +1.84):
        thick_c = 0.22 if sx_c != 0.0 else 0.16
        b.extrude_poly(cheek_pts, thick_c, axis="X", center=(sx_c, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    # Sloped upper armored hood roof slab & 6 longitudinal stiffener ribs catching sunlight!
    roof_pts = [(0.44, 2.22), (-0.44, 1.88), (-0.68, 1.08), (-0.54, 1.04), (-0.30, 1.78), (0.44, 2.08)]
    b.extrude_poly(roof_pts, w - 0.04, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="plate")
    for rx in (-1.40, -0.70, +0.70, +1.40):
        rib_pts = [(0.42, 2.26), (-0.46, 1.92), (-0.68, 1.12), (-0.58, 1.12), (-0.38, 1.84), (0.42, 2.16)]
        b.extrude_poly(rib_pts, 0.085, axis="X", center=(rx, 0.0, 0.0), mat="mk_gunmetal", bucket="mech")

    # 3. Twin internal circular exhaust fan ducts + 12-blade turbine impellers peeking behind louvers!
    for bay_x in (-0.94, +0.94):
        b.ring((bay_x, 0.22, 1.24), 0.56, 0.46, 0.26, "mk_steel_dark", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((bay_x, 0.26, 1.24), 0.15, 0.22, "mk_gunmetal", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for bi in range(12):
            ba = 2.0 * math.pi * bi / 12
            b.box((bay_x + math.cos(ba) * 0.30, 0.24, 1.24 + math.sin(ba) * 0.30), (0.30, 0.09, 0.018), "mk_steel_frame", bucket="fine", rot=(0.0, ba, 0.38))

    # 4. Deep recessed Tier-3 dual-bay angled internal louvered exhaust deflector baffles facing -Y!
    for bay_x in (-0.94, +0.94):
        t3.add_angled_louver_vent_grille(a, center=(bay_x, -0.34, 1.12), width=1.62, height=1.08, depth=0.12, blade_count=10, angle_deg=34.0)
        for lx in (-0.46, +0.46):
            b.cylinder((bay_x + lx, -0.44, 1.12), 0.014, 1.06, "mk_chrome", segs=10, bucket="smooth")
        b.box((bay_x, -0.22, 1.66), (1.42, 0.03, 0.025), "mk_emissive_amber", bucket="raw")
    for sx_p in (-1.96, +1.96):
        t3.add_recessed_hex_bolt_plate(a, center=(sx_p, 0.0, 1.12), width=0.46, height=0.68, thick=0.012, cols=2, rows=3, rot=(0.0, math.pi * 0.5 if sx_p > 0 else -math.pi * 0.5, 0.0))

    # 5. Lower Tier-3 grated condensation drip tray, gusset brackets & flanged sump drain elbow!
    b.chamfer_box((0.0, -0.14, 0.34), (3.88, 0.96, 0.14), cut=0.024, mat="mk_steel_frame", bucket="plate")
    t3.add_grated_trench_frame(a, center=(0.0, -0.16, 0.415), length=3.64, width=0.78, depth=0.052, bar_pitch=0.14)
    for gx in (-1.52, -0.52, +0.52, +1.52):
        b.beam((gx, 0.38, 0.06), (gx, -0.54, 0.32), 0.075, 0.095, "mk_gunmetal", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(gx, 0.32, 0.24), length=0.22, height=0.22, thick=0.020, flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    b.cylinder((1.72, -0.32, 0.24), 0.068, 0.12, "mkh_brass_copper", segs=14, bucket="fine")
    t3.add_flanged_pipe_elbow_manifold(a, center=(1.72, -0.32, 0.18), pipe_r=0.036, bend_r=0.09, angle_deg=90.0, bolt_count=6, rot=(math.pi, 0.0, -math.pi * 0.5))
    b.curved_pipe_bend((1.72, -0.32, 0.20), (1.72, -0.32, 0.05), (1.88, 0.18, 0.05), radius=0.036, segs=14, ring_segs=12, mat="mk_chrome")
    # Front brow hazard chevron strip & caution plate
    b.hazard_stripe_bar((0.0, -0.66, 1.06), length=3.82, height=0.095, depth=0.036, n_stripes=16, axis="X")
    b.atlas_quad((0.0, -0.54, 1.54), 0.86, 0.22, atlas="signage", region="hazard_trim", facing="-Y", tilt_x=math.radians(-20))


def build_mkh_rooftop_solar_bank_4m(b: HangarArmoryBuilder) -> None:
    """22. Tier-3 AAA Angled 4m modular rooftop photovoltaic array rack on gusseted titanium A-frame struts
    w/ telescoping tilt pistons, 4x2 PV panels, heatsink/NEMA DC inverter & braided conduit looms."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    w = 4.00
    tilt_deg = 32.0
    tilt_rad = math.radians(tilt_deg)
    pivot_z = 1.08

    # 1. Heavy bolted steel roof-skid ballast rails + 3 braced A-frame titanium strut piers (Z = 0.0 .. 1.08)
    for sx in (-1.62, 0.0, +1.62):
        # Longitudinal rooftop ballast skid beam with rubber isolation pads at Z = 0
        b.chamfer_box((sx, 0.0, 0.055), (0.24, 1.98, 0.11), cut=0.02, mat="mk_gunmetal", bucket="heavy")
        for sy_p in (-0.78, 0.0, +0.78):
            b.box((sx, sy_p, 0.008), (0.26, 0.24, 0.016), "mkh_rubber_tire", bucket="fine")
            b.hex_bolt((sx, sy_p, 0.112), radius=0.018, height=0.016, mat="mk_chrome")
        # Braced A-frame titanium support struts rising to central horizontal torque tube!
        b.ibeam((sx, -0.62, 0.10), (sx, -0.04, pivot_z), depth=0.09, flange_w=0.075, web_t=0.018, flange_t=0.018, mat="mk_armor_hull")
        b.ibeam((sx, +0.62, 0.10), (sx, +0.04, pivot_z), depth=0.09, flange_w=0.075, web_t=0.018, flange_t=0.018, mat="mk_armor_hull")
        b.beam((sx, -0.34, 0.56), (sx, +0.34, 0.56), 0.055, 0.055, "mk_steel_frame", bucket="mech")
        # Pivoting trunnion clevis yoke at crown
        b.clevis_yoke((sx, 0.0, pivot_z - 0.04), width=0.22, depth=0.18, pin_r=0.032, mat="mk_gunmetal")

    # Longitudinal cross-tie beams & main horizontal galvanized torque axle shaft
    b.tube((-1.68, 0.0, pivot_z + 0.09), (+1.68, 0.0, pivot_z + 0.09), 0.046, "mk_chrome", segs=16)
    b.tube((-1.62, -0.62, 0.18), (+1.62, -0.62, 0.18), 0.032, "mk_steel_frame", segs=12)
    b.tube((-1.62, +0.62, 0.18), (+1.62, +0.62, 0.18), 0.032, "mk_steel_frame", segs=12)

    # 2. Twin Tier-3 articulated telescoping solar-tracking tilt actuators + A-frame base gussets!
    for sx_a in (-1.05, +1.05):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx_a, +0.64, 0.14), p1=(sx_a, +0.46, 1.44), barrel_r=0.042, extend_frac=0.50, stages=2)
    for sx in (-1.62, 0.0, +1.62):
        t3.add_gusset_bracket_rib(a, center=(sx, -0.54, 0.12), length=0.18, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))

    # 3. 32-Degree Tilted Chamfered Aluminum Solar Wing Frame & 4x2 Glossy Photovoltaic Cell Array!
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, pivot_z + 0.14))) @ _rot_mat((tilt_rad, 0.0, 0.0)))
    wing_w, wing_d = 3.96, 1.96
    b.chamfer_box((0.0, 0.0, 0.0), (wing_w, wing_d, 0.075), cut=0.018, mat="mk_armor_hull", bucket="plate")
    t3.add_rivet_seam_strip(a, p0=(-1.88, -0.975, 0.0), p1=(1.88, -0.975, 0.0), width=0.042, thick=0.008, pitch=0.16, up=(0.0, -1.0, 0.0))
    b.box((0.0, 0.0, 0.022), (wing_w - 0.10, wing_d - 0.10, 0.035), "mk_steel_dark", bucket="mech")
    cell_w = (wing_w - 0.24) / 4.0
    cell_d = (wing_d - 0.18) / 2.0
    for ix in range(4):
        cx = -wing_w * 0.5 + 0.12 + (ix + 0.5) * cell_w
        for iy in range(2):
            cy = -wing_d * 0.5 + 0.09 + (iy + 0.5) * cell_d
            b.box((cx, cy, 0.044), (cell_w - 0.032, cell_d - 0.032, 0.018), "mkh_solar_cell", bucket="fine")
            for bx_i in (-0.25, 0.0, +0.25):
                b.box((cx + bx_i * cell_w, cy, 0.055), (0.008, cell_d - 0.042, 0.004), "mk_chrome", bucket="raw")
            for by_i in (-0.25, 0.0, +0.25):
                b.box((cx, cy + by_i * cell_d, 0.055), (cell_w - 0.042, 0.008, 0.004), "mk_chrome", bucket="raw")
            for dx_c in (-0.46, 0.46):
                b.box((cx + dx_c * cell_w, cy, 0.052), (0.028, 0.048, 0.018), "mk_gunmetal", bucket="fine")
    for py_p in (-0.58, 0.0, +0.58):
        b.box((0.0, py_p, -0.06), (wing_w - 0.24, 0.065, 0.065), "mk_gunmetal", bucket="mech")
    b.pop_xform()

    # 4. Rear weatherproof Tier-3 DC Junction Inverter Box w/ finned heatsink, NEMA box & braided conduit looms!
    b.chamfer_box((0.0, +0.62, 0.54), (0.74, 0.34, 0.56), cut=0.022, mat="mk_armor_hull", bucket="plate")
    t3.add_cooling_fin_heatsink_block(a, center=(-0.12, +0.80, 0.54), width=0.42, depth=0.065, height=0.44, fin_count=10, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(+0.24, +0.80, 0.52), width=0.22, height=0.26, depth=0.072, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    b.atlas_quad((0.0, +0.805, 0.72), 0.38, 0.14, atlas="signage", region="danger_high_voltage", facing="+Y")
    b.box((0.26, +0.798, 0.34), (0.048, 0.012, 0.024), "mkh_emissive_green", bucket="raw")
    for sx_w in (-0.24, +0.24):
        t3.add_braided_hose_loom(
            a, p0=(sx_w, +0.52, 0.80), p1=(sx_w * 1.4, +0.34, 1.04), p2=(sx_w * 1.6, +0.18, 1.18), p3=(sx_w * 1.6, +0.08, 1.24),
            radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
        )


def build_mkh_building_corner_bumper_4m(b: HangarArmoryBuilder) -> None:
    """23. Tier-3 AAA Heavy vertical 4m chamfered steel-and-concrete corner impact guard with ballistic ERA
    nose plates, recessed hex anchor plates, aerospace rivet strips, NEMA junction box & corner marker light."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    h = 4.00

    # 1. Heavy cast brutalist concrete L-shaped structural corner pier core (Z = 0.0 .. 4.00)
    # Forms a clean 90-deg architectural outside corner facing (-X, -Y) with deep chamfered nose!
    pier_pts = [
        (-0.56, +0.54), (+0.54, +0.54), (+0.54, -0.56),
        (-0.18, -0.56), (-0.56, -0.18),
    ]
    b.extrude_poly(pier_pts, h, axis="Z", center=(0.0, 0.0, h * 0.5), mat="mk_concrete", bucket="heavy")

    # 2. Heavy chamfered armored titanium corner rub-plates + Tier-3 ballistic ERA plates & rivet seams!
    for z_seg in (0.68, 1.98, 3.28):
        seg_h = 1.18
        b.chamfer_box((-0.34, -0.34, z_seg), (0.64, 0.22, seg_h), cut=0.03, mat="mk_armor_hull", bucket="plate", rot=(0.0, 0.0, math.radians(-45.0)))
        b.chamfer_box((+0.14, -0.55, z_seg), (0.72, 0.14, seg_h), cut=0.025, mat="mk_steel_frame", bucket="plate")
        b.chamfer_box((-0.55, +0.14, z_seg), (0.14, 0.72, seg_h), cut=0.025, mat="mk_steel_frame", bucket="plate")
        t3.add_recessed_hex_bolt_plate(a, center=(+0.14, -0.625, z_seg), width=0.44, height=0.32, thick=0.012, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(-0.625, +0.14, z_seg), width=0.44, height=0.32, thick=0.012, cols=3, rows=2, rot=(0.0, -math.pi * 0.5, 0.0))
    t3.add_ballistic_reactive_armor_tile(a, center=(-0.45, -0.45, 1.66), width=0.46, height=0.38, thick=0.036, rot=(0.0, 0.0, math.radians(-45.0)))
    t3.add_rivet_seam_strip(a, p0=(+0.44, -0.624, 0.28), p1=(+0.44, -0.624, 3.72), width=0.042, thick=0.008, pitch=0.18, up=(0.0, -1.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(+0.36, -0.64, 3.28), width=0.18, height=0.22, depth=0.068, glands_bottom=2, glands_side=1)

    # 3. Four heavy bolted steel collar anchor-plate brackets with massive hex anchor bolts!
    for bz in (0.14, 1.34, 2.64, 3.86):
        b.chamfer_box((-0.36, -0.36, bz), (0.76, 0.28, 0.22), cut=0.028, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, math.radians(-45.0)))
        b.chamfer_box((+0.18, -0.56, bz), (0.76, 0.18, 0.22), cut=0.025, mat="mk_gunmetal", bucket="heavy")
        b.chamfer_box((-0.56, +0.18, bz), (0.18, 0.76, 0.22), cut=0.025, mat="mk_gunmetal", bucket="heavy")
        # Massive hex bolts anchoring collar into wall concrete
        for off in (-0.22, 0.0, +0.22):
            b.hex_bolt((+0.18 + off, -0.655, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.026, height=0.024, mat="mk_chrome")
            b.hex_bolt((-0.655, +0.18 + off, bz), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.026, height=0.024, mat="mk_chrome")

    # 4. Heavy 3D alternating yellow/black hazard chevron impact bumper blocks & thick rubber fender ribs!
    for si in range(7):
        sz = 0.34 + si * 0.14
        smat = "mk_hazard_yellow" if si % 2 == 0 else "mk_steel_dark"
        b.chamfer_box((-0.44, -0.44, sz), (0.56, 0.12, 0.11), cut=0.018, mat=smat, bucket="mech", rot=(0.0, 0.0, math.radians(-45.0)))
    # Thick vertical vulcanized rubber impact fender rails flanking the nose (absorbs GSE tug impacts!)
    for off_n in (-0.26, +0.26):
        dx = off_n * math.cos(math.radians(-45.0))
        dy = off_n * math.sin(math.radians(-45.0))
        b.chamfer_box((-0.42 + dx, -0.42 + dy, 1.98), (0.11, 0.16, 2.38), cut=0.024, mat="mkh_rubber_tire", bucket="mech", rot=(0.0, 0.0, math.radians(-45.0)))
    # Secondary upper hazard stripe band (Z = 2.00 .. 2.48)
    for si in range(4):
        sz = 2.02 + si * 0.13
        smat = "mk_hazard_yellow" if si % 2 == 0 else "mk_steel_dark"
        b.chamfer_box((-0.44, -0.44, sz), (0.54, 0.11, 0.10), cut=0.016, mat=smat, bucket="mech", rot=(0.0, 0.0, math.radians(-45.0)))

    # 5. Recessed Armored Corner Marker Light Strip & Signage Stencil near top (Z = 2.86 .. 3.68)!
    b.chamfer_box((-0.44, -0.44, 3.28), (0.34, 0.12, 0.84), cut=0.02, mat="mk_steel_dark", bucket="mech", rot=(0.0, 0.0, math.radians(-45.0)))
    b.box((-0.49, -0.49, 3.28), (0.14, 0.032, 0.68), "mk_emissive_amber", bucket="raw", rot=(0.0, 0.0, math.radians(-45.0)))
    # Protective steel light-guard bars across marker lamp
    for gz in (3.00, 3.18, 3.38, 3.56):
        b.box((-0.51, -0.51, gz), (0.28, 0.022, 0.024), "mk_gunmetal", bucket="fine", rot=(0.0, 0.0, math.radians(-45.0)))
    b.atlas_quad((-0.46, -0.46, 1.68), 0.44, 0.18, atlas="signage", region="chevron_band", facing="-Y", yaw_z=math.radians(-45.0))


def build_mkh_facade_maintenance_davit(b: HangarArmoryBuilder) -> None:
    """24. Tier-3 AAA Articulated rooftop/facade cargo-hoist davit crane boom w/ machined anchor flange,
    gusseted pedestal, telescoping luffing piston, counterweight tie-downs, NEMA winch box & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKH_T3_PALETTE)
    # 1. Heavy circular bolted rooftop pedestal + Tier-3 machined anchor flange & radial gussets (Z = 0.0 .. 1.05)
    b.cylinder((0.0, 0.0, 0.06), 0.66, 0.12, "mk_gunmetal", segs=24, bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 0.0), outer_r=0.64, inner_r=0.38, height=0.14, bolt_count=12, gusset_count=4)
    b.cylinder((0.0, 0.0, 0.52), 0.36, 0.82, "mk_armor_hull", segs=22, bucket="plate", r_top=0.31)
    for gi in range(4):
        ga = math.radians(45 + gi * 90)
        t3.add_gusset_bracket_rib(a, center=(math.cos(ga) * 0.38, math.sin(ga) * 0.38, 0.14), length=0.22, height=0.42, thick=0.028, flange_w=0.068, lightening_holes=2, rot=(0.0, 0.0, ga))
    b.ring((0.0, 0.0, 0.96), 0.36, 0.26, 0.085, "mk_steel_dark", segs=24, bucket="fine")
    b.bolt_circle((0.0, 0.0, 1.01), 0.32, 12, bolt_r=0.011, bolt_h=0.012, mat="mk_chrome")

    # 2. Rotating Turret Mast Head, Rear Counterweight Ballast w/ tie-downs & Electric Geared Winch Drum!
    b.chamfer_box((0.0, 0.14, 1.24), (0.56, 0.82, 0.42), cut=0.035, mat="mk_hazard_yellow", bucket="plate")
    b.chamfer_box((0.0, 0.66, 1.34), (0.64, 0.44, 0.54), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    for tx in (-0.22, 0.22):
        t3.add_tie_down_d_ring_recess(a, center=(tx, 0.66, 1.615), size=0.14, depth=0.024, ring_r=0.038)
    t3.add_cable_gland_junction_box(a, center=(+0.29, 0.18, 1.24), width=0.24, height=0.22, depth=0.080, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5))
    b.hazard_stripe_bar((0.0, 0.89, 1.34), length=0.58, height=0.14, depth=0.03, n_stripes=6, axis="X")
    # Side electric winch drive motor housing (-X) + grooved steel wire-rope winch drum!
    b.cylinder((-0.34, 0.18, 1.56), 0.13, 0.28, "mk_accent_blue", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for sx_w in (-0.18, +0.18):
        b.cylinder((sx_w, 0.18, 1.56), 0.20, 0.024, "mk_gunmetal", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 0.18, 1.56), 0.11, 0.36, "mk_steel_dark", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((0.0, 0.18, 1.56), coil_r=0.145, height=0.32, turns=9.0, tube_r=0.014, steps_per_turn=18, ring_segs=8, mat="mk_chrome", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(+0.29, 0.18, 1.12), p1=(+0.36, 0.12, 0.88), p2=(+0.26, -0.08, 0.96), p3=(+0.04, -0.22, 1.18),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )

    # 3. Articulated Swept Twin-Plate Crane Jib Boom extending forward-upward (-Y) + Tier-3 Telescoping Luffing Piston!
    p_root = Vector((0.0, 0.14, 1.66))
    p_tip = Vector((0.0, -1.78, 2.94))
    for sx_b in (-0.13, +0.13):
        b.beam((sx_b, p_root.y, p_root.z), (sx_b, p_tip.y, p_tip.z), 0.062, 0.22, "mk_hazard_yellow", bucket="plate")
    for ti in range(5):
        t = 0.14 + ti * 0.19
        pm = p_root.lerp(p_tip, t)
        b.box(tuple(pm), (0.24, 0.08, 0.14), "mk_gunmetal", bucket="mech")
    t3.add_telescoping_hydraulic_piston(a, p0=(0.0, -0.24, 1.18), p1=(0.0, -0.82, 2.24), barrel_r=0.052, extend_frac=0.50, stages=2)
    b.cylinder((0.0, p_root.y, p_root.z), 0.075, 0.44, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_fresnel_strobe_beacon(a, center=(0.24, 0.52, 1.61), radius=0.054, height=0.14, guard_posts=4)

    # 4. Boom-Head Grooved Sheave Pulley, Steel Hoist Cable & Weighted Overhaul Pulley Hook Block!
    # Head sheave wheel housing at boom tip
    b.chamfer_box((0.0, p_tip.y - 0.08, p_tip.z + 0.02), (0.28, 0.28, 0.26), cut=0.025, mat="mk_gunmetal", bucket="mech")
    b.cylinder((0.0, p_tip.y - 0.10, p_tip.z - 0.02), 0.15, 0.055, "mk_chrome", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, p_tip.y - 0.10, p_tip.z - 0.02), 0.042, 0.34, "mk_steel_dark", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Taut wire rope running from winch drum -> along boom spine -> over tip sheave -> hanging down to hook block!
    b.tube((0.0, 0.16, 1.71), (0.0, p_tip.y - 0.04, p_tip.z + 0.12), 0.013, "mk_chrome", segs=10)
    hook_y = p_tip.y - 0.20
    hook_z = 1.38
    b.tube((0.0, hook_y, p_tip.z - 0.02), (0.0, hook_y, hook_z + 0.24), 0.014, "mk_chrome", segs=10)
    b.tube((0.0, hook_y + 0.06, p_tip.z - 0.06), (0.0, hook_y + 0.06, hook_z + 0.24), 0.014, "mk_chrome", segs=10)

    # Heavy yellow/black weighted overhaul pulley cheek block + forged steel crane J-hook + safety latch!
    b.chamfer_box((0.0, hook_y + 0.03, hook_z + 0.12), (0.16, 0.26, 0.30), cut=0.03, mat="mk_hazard_yellow", bucket="mech")
    b.hazard_stripe_bar((0.0, hook_y - 0.105, hook_z + 0.12), length=0.14, height=0.22, depth=0.020, n_stripes=4, axis="Z")
    b.cylinder((0.0, hook_y + 0.03, hook_z + 0.12), 0.095, 0.045, "mk_chrome", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Swivel clevis & sculpted forged curved crane J-hook!
    b.cylinder((0.0, hook_y + 0.03, hook_z - 0.06), 0.032, 0.09, "mk_gunmetal", segs=12, bucket="fine")
    hook_pts = [
        Vector((0.0, hook_y + 0.03, hook_z - 0.10)),
        Vector((0.0, hook_y + 0.09, hook_z - 0.16)),
        Vector((0.0, hook_y + 0.10, hook_z - 0.26)),
        Vector((0.0, hook_y + 0.02, hook_z - 0.33)),
        Vector((0.0, hook_y - 0.08, hook_z - 0.29)),
        Vector((0.0, hook_y - 0.10, hook_z - 0.20)),
    ]
    b.sweep_polyline(hook_pts, radius=0.026, ring_segs=12, mat="mk_steel_dark", bucket="smooth")
    # Red spring safety keeper latch across hook throat
    b.tube((0.0, hook_y + 0.04, hook_z - 0.14), (0.0, hook_y - 0.09, hook_z - 0.21), 0.009, "mk_accent_red", segs=8)


# ===========================================================================
# CANONICAL 24-PART HANGAR GSE, ARMORY & FACADE GREEBLE CATALOG
# ===========================================================================
MICRO_KIT_HANGAR_ARMORY_CATALOG: list[dict[str, Any]] = [
    # Group A — Starport Hangar & Flight-Deck Ground-Support Equipment (8)
    {"id": "mkh_cryo_fuel_cart",            "category": "1_hangar_gse",     "builder": build_mkh_cryo_fuel_cart,            "dims": (3.20, 1.48, 1.50), "pivot": "base_center", "desc": "Wheeled pressurized LH2/cryo fueling skid w/ twin tanks, hose reel & gauges"},
    {"id": "mkh_mobile_boarding_gantry",    "category": "1_hangar_gse",     "builder": build_mkh_mobile_boarding_gantry,    "dims": (1.82, 3.74, 3.30), "pivot": "base_center", "desc": "Articulated wheeled 3.2m crew boarding stairs w/ grate treads & docking collar"},
    {"id": "mkh_thruster_service_cradle",   "category": "1_hangar_gse",     "builder": build_mkh_thruster_service_cradle,   "dims": (2.38, 1.66, 1.72), "pivot": "base_center", "desc": "Engine service dolly holding sculpted removed turbine/ion thruster w/ stator vanes"},
    {"id": "mkh_hydraulic_jack_stand_pair", "category": "1_hangar_gse",     "builder": build_mkh_hydraulic_jack_stand_pair, "dims": (2.08, 1.12, 1.62), "pivot": "base_center", "desc": "Pair of heavy tripod aerospace landing-gear jack stands w/ brass lift screws"},
    {"id": "mkh_mobile_power_apu_cart",     "category": "1_hangar_gse",     "builder": build_mkh_mobile_power_apu_cart,     "dims": (2.92, 1.32, 1.78), "pivot": "base_center", "desc": "Wheeled APU ground generator cart w/ louvers, muffler stack, PWR-07 UI & cables"},
    {"id": "mkh_ordnance_loader_pallet",    "category": "1_hangar_gse",     "builder": build_mkh_ordnance_loader_pallet,    "dims": (2.56, 1.44, 1.12), "pivot": "base_center", "desc": "Armored missile transport cradle w/ twin sculpted sci-fi missiles & rail clamps"},
    {"id": "mkh_magnetic_wheel_chock_rack", "category": "1_hangar_gse",     "builder": build_mkh_magnetic_wheel_chock_rack, "dims": (1.82, 0.86, 1.42), "pivot": "base_center", "desc": "Flight-deck safety caddy w/ magnetic wheel chocks, glowing wands & stanchions"},
    {"id": "mkh_welding_bot_arm_pedestal",  "category": "1_hangar_gse",     "builder": build_mkh_welding_bot_arm_pedestal,  "dims": (1.28, 1.98, 2.24), "pivot": "base_center", "desc": "Articulated 4-axis industrial robotic welding arm on bolted plinth w/ hoses"},

    # Group B — Military Armory, Briefing & Tactical Gear (8)
    {"id": "mkh_rifle_weapon_rack_4m",      "category": "2_armory_tactical","builder": build_mkh_rifle_weapon_rack_4m,      "dims": (4.04, 0.92, 2.38), "pivot": "base_center", "desc": "4m illuminated weapon-locker bay w/ 6 sculpted sci-fi rifles & sliding mesh cage"},
    {"id": "mkh_eva_suit_locker_bay",       "category": "2_armory_tactical","builder": build_mkh_eva_suit_locker_bay,       "dims": (2.52, 1.08, 2.54), "pivot": "base_center", "desc": "Dual-bay EVA/combat-armor alcove w/ gold-visor helmets, chestplates & hoses"},
    {"id": "mkh_ammo_magazine_crate_bank",  "category": "2_armory_tactical","builder": build_mkh_ammo_magazine_crate_bank,  "dims": (2.10, 1.26, 1.38), "pivot": "base_center", "desc": "Palletized olive-drab & tan sealed ordnance crates w/ latches & open mag case"},
    {"id": "mkh_tactical_briefing_wall_4m", "category": "2_armory_tactical","builder": build_mkh_tactical_briefing_wall_4m, "dims": (4.00, 0.92, 2.62), "pivot": "base_center", "desc": "4m War-Room display wall w/ DEFCON 2 / NAV-01 / PRT-03 screens & map shelf"},
    {"id": "mkh_deployable_cover_barricade","category": "2_armory_tactical","builder": build_mkh_deployable_cover_barricade,"dims": (3.92, 1.34, 1.54), "pivot": "base_center", "desc": "4m modular 3-wing ballistic barricade w/ firing slit, blast plates & stabilizer legs"},
    {"id": "mkh_automated_point_turret",    "category": "2_armory_tactical","builder": build_mkh_automated_point_turret,    "dims": (1.28, 1.98, 1.36), "pivot": "base_center", "desc": "360-deg twin-barrel automated point-defense turret w/ FLIR pod & ammo drum"},
    {"id": "mkh_field_comms_uplink_case",   "category": "2_armory_tactical","builder": build_mkh_field_comms_uplink_case,   "dims": (1.26, 1.04, 2.18), "pivot": "base_center", "desc": "Open military field comms transit case w/ COM-11 UI, keypad & uplink dish mast"},
    {"id": "mkh_armor_workbench_station",   "category": "2_armory_tactical","builder": build_mkh_armor_workbench_station,   "dims": (2.60, 0.98, 2.10), "pivot": "base_center", "desc": "Gunsmith calibration bench w/ pegboard tools, vice-clamped rifle & ENG-02 scope"},

    # Group C — High-Detail Exterior Facade & Rooftop Greeble Assemblies (8)
    {"id": "mkh_rooftop_sensor_mast_8m",    "category": "3_facade_greebles","builder": build_mkh_rooftop_sensor_mast_8m,    "dims": (2.62, 2.62, 8.00), "pivot": "base_center", "desc": "8m rooftop telemetry, phased-array & lightning mast w/ guy-rods & dual radomes"},
    {"id": "mkh_facade_cooling_fin_bank_4m","category": "3_facade_greebles","builder": build_mkh_facade_cooling_fin_bank_4m,"dims": (4.06, 1.06, 2.36), "pivot": "base_center", "desc": "4m exterior heat-exchanger w/ 24 stacked radiator blades, copper tubes & risers"},
    {"id": "mkh_heavy_conduit_elbow_4m",    "category": "3_facade_greebles","builder": build_mkh_heavy_conduit_elbow_4m,    "dims": (3.76, 1.38, 3.64), "pivot": "base_center", "desc": "90-deg external triple-pipe architectural conduit elbow w/ bellows & flanges"},
    {"id": "mkh_rooftop_maintenance_hatch", "category": "3_facade_greebles","builder": build_mkh_rooftop_maintenance_hatch, "dims": (3.20, 2.40, 1.40), "pivot": "base_center", "desc": "Pressurized 3.2x2.4m rooftop access hatch w/ wheel-lock latch, rails & beacon"},
    {"id": "mkh_exterior_exhaust_hood_4m",  "category": "3_facade_greebles","builder": build_mkh_exterior_exhaust_hood_4m,  "dims": (4.00, 1.32, 2.26), "pivot": "base_center", "desc": "4m sloped armored exterior exhaust hood w/ internal louvers, fans & drip tray"},
    {"id": "mkh_rooftop_solar_bank_4m",     "category": "3_facade_greebles","builder": build_mkh_rooftop_solar_bank_4m,     "dims": (4.00, 2.02, 1.88), "pivot": "base_center", "desc": "4m tilted rooftop photovoltaic array on braced struts w/ tilt pistons & inverter"},
    {"id": "mkh_building_corner_bumper_4m", "category": "3_facade_greebles","builder": build_mkh_building_corner_bumper_4m, "dims": (1.24, 1.24, 4.00), "pivot": "base_center", "desc": "4m chamfered steel-and-concrete corner impact guard w/ bolts, hazard trim & lamp"},
    {"id": "mkh_facade_maintenance_davit",  "category": "3_facade_greebles","builder": build_mkh_facade_maintenance_davit,  "dims": (1.32, 2.94, 3.10), "pivot": "base_center", "desc": "Articulated rooftop cargo/facade davit crane w/ winch drum, piston & pulley hook"},
]

MICRO_KIT_HANGAR_ARMORY_BY_ID: dict[str, dict[str, Any]] = {
    spec["id"]: spec for spec in MICRO_KIT_HANGAR_ARMORY_CATALOG
}


# ===========================================================================
# REUSABLE CACHE, GLB EXPORT & `MicroAssembler`-COMPATIBLE API
# ===========================================================================
MicroBuilder = HangarArmoryBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_hangar_armory_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds and caches all 24 (or selected) Tier-1 Hangar GSE, Armory & Facade Greeble Meshes.

    If `export_dir` is provided, exports every part as `<export_dir>/<part_id>.glb` and writes
    `<export_dir>/micro_kit_hangar_armory_manifest.json` with exact tri counts, bounds & slots.
    """
    mats = theme_mats if theme_mats is not None else build_theme_materials("studio")
    targets = (
        MICRO_KIT_HANGAR_ARMORY_CATALOG
        if part_ids is None
        else [MICRO_KIT_HANGAR_ARMORY_BY_ID[pid] for pid in part_ids]
    )

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[HangarArmoryBuilder], None] = spec["builder"]
        mb = HangarArmoryBuilder(pid)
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
                f"[micro_kit_hangar_armory] ({idx:02d}/{len(targets):02d}) "
                f"{pid:32s} | {tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_HangarArmory",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_hangar_armory_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_hangar_armory] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


def build_combined_hangar_cache(
    theme: str = "studio",
    *,
    theme_mats: dict[str, bpy.types.Material] | None = None,
    export_hangar_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds a unified 74-part cache merging `micro_kit` (50) + `micro_kit_hangar_armory` (24)."""
    mats = theme_mats if theme_mats is not None else build_theme_materials(theme)
    base_cache = mk.build_micro_kit_cache(mats, export_dir=None, verbose=False)
    hangar_cache = build_hangar_armory_cache(mats, export_dir=export_hangar_dir, verbose=verbose)
    combined: dict[str, bpy.types.Mesh] = {}
    combined.update(base_cache)
    combined.update(hangar_cache)
    if verbose:
        tot = sum(_mesh_tri_count(m) for m in combined.values())
        print(
            f"[micro_kit_hangar_armory] Unified 74-part cache ready: "
            f"{len(combined)} parts | {tot:,d} total unique tris",
            flush=True,
        )
    return combined, mats
