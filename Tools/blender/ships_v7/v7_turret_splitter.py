#!/usr/bin/env python3
"""V7 Ship Articulated Turret Splitting, Weapon Mount Spec & Blender 5.2 Mesh Builder.

Defines the canonical Schema v2 `V7TurretAssemblySpec` contract and high-detail
Blender 5.2 procedural mesh builders for ALL 16 articulated turrets across all
7 armed V7 hero ships (while `shrike_v7` remains a fixed-gun fighter with 0 turrets):

  - `wyvern_v7`    (Tessel Yards)         : 1 turret  (1 unique mesh pair)
  - `halcyon_v7`   (Tessel Yards)         : 2 turrets (2 unique mesh pairs)
  - `bastion_v7`   (Concord Naval Yards)  : 7 turrets (2 unique mesh pairs:
                                             6 shared heavy barbettes -> 1 pair +
                                             1 distinct stern spine turret -> 1 pair)
  - `kestrel_v7`   (Varda Aerospace)      : 1 turret  (1 unique mesh pair)
  - `sovereign_v7` (Aurelian Works)       : 2 turrets (2 unique mesh pairs)
  - `nightjar_v7`  (Varda Aerospace)      : 1 turret  (1 unique mesh pair)
  - `foundry_v7`   (Aurelian Works)       : 2 turrets (2 unique mesh pairs)
  ---------------------------------------------------------------------------
  TOTAL                                   : 16 turrets -> 11 unique mesh pairs (22 GLBs)

Canonical Turret Local-Space Pivot Convention (`DESIGN_A1_SHIP_AND_DOOR_KINEMATICS.md` §§1.1-1.5
& `Source/SpaceGame/Private/SpaceShip.cpp::TickTurrets`):
  - `asset_forward = "+X"` (`bXForwardAsset = true` in `FSpaceTurretSpec`).
  - Turret-local coordinate basis is constructed from `Mount = MakeFromXZ(forward, up)`:
      * Local `+X` = turret resting forward (`forward`)
      * Local `+Z` = outward normal away from hull (`up` — so for ventral turrets where
        `up = [0, 0, -1]`, turret-local `+Z` points downward away from the ship belly!
        Therefore `pivot_m[2] > 0` and `camera_eye_m[2] > 0` for EVERY turret.)
      * Local `+Y` = `up x forward` (starboard for dorsal turrets)
  - `base` mesh (`SM_<mesh_group>_base`):
      * Origin `(0, 0, 0)` = hull `mount_m`, `+X` forward, `+Z` outward along `up`.
      * Rotates in azimuth around local `+Z` (`Base = Mount * Yaw`).
      * Includes armored bearing race, sloped manufacturer housing, twin trunnion yoke
        arms rising to exact `pivot_m`, and optical fire-control mast.
  - `guns` mesh (`SM_<mesh_group>_guns`):
      * Origin `(0, 0, 0)` = trunnion `pivot_m`, `+X` along barrel bore, `+Z` up.
      * Placed at `Pivot + RecoilShift` (`Pivot = MountM + Base.RotateVector(PivotM)`),
        pitches around local `+Y` (`Guns = Base * Pitch`), and kicks aft along `-Guns.Forward`
        by `recoil_m` on fire.
      * `muzzles_m` are expressed in `guns`-local space relative to trunnion `(0, 0, 0)`.

Material & PBR Contract:
  - Polaris blue-slate / brushed-titanium / manufacturer-matched PBR palette with strict
    `Coat Weight = 0.0` (zero clearcoat, zero banned IndustrialAmber/OliveArmor MIs).

Usage:
  # Offline CPU validation (outside Blender — checks all 16 turrets, parity & LoF clearance):
  python3 Tools/blender/ships_v7/v7_turret_splitter.py --dry-run
  python3 Tools/blender/ships_v7/v7_turret_splitter.py --dry-run --json

  # AWS Blender 5.2 GLB export (via Tools/cloud_gpu.py — NEVER local Mac Blender):
  python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/v7_turret_splitter.py \
    --sync-in SourceAssets/generated/ship_textures \
    --sync-out SourceAssets/generated/ships_v7/turrets
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_LOC_KIT_DIR = os.path.join(_BLENDER_DIR, "loc_kit")
_TOOLS_DIR = os.path.dirname(_BLENDER_DIR)
_PROJECT_ROOT = os.path.dirname(_TOOLS_DIR)
for _sys_p in (_BLENDER_DIR, _LOC_KIT_DIR):
    if _sys_p not in sys.path:
        sys.path.insert(0, _sys_p)

import tier3_detail_lib as _t3  # noqa: E402

try:
    import bpy  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    _HAS_BLENDER = False

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.aw_materials_lib import (  # noqa: E402
        AW_SLOTS,
        AurelianBuilder,
        build_aurelian_concord_materials,
    )
    from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
    from ship_kits.ship_materials_lib import (  # noqa: E402
        TY_SLOTS,
        build_tessel_yards_materials,
    )
    from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
    from ship_kits.va_materials_lib import (  # noqa: E402
        VA_SLOTS,
        VardaKitBuilder,
        build_varda_aerospace_materials,
    )
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
    )
else:
    PROJECT = _PROJECT_ROOT


# ---------------------------------------------------------------------------
# Paths, Fleet Constants & Manufacturer Polaris Blue-Slate PBR Palettes
# ---------------------------------------------------------------------------

V7_REPORTS_DIR = os.path.join(PROJECT, "Content", "Ships", "V7")
TURRETS_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ships_v7", "turrets"
)
TURRETS_MANIFEST_PATH = os.path.join(TURRETS_OUT_DIR, "turrets_manifest.json")

V7_ALL_SHIP_IDS: tuple[str, ...] = (
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
)

V7_ARMED_TURRET_SHIP_IDS: tuple[str, ...] = (
    "wyvern_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
)

EXPECTED_TURRET_COUNTS: dict[str, int] = {
    "wyvern_v7": 1,
    "shrike_v7": 0,
    "halcyon_v7": 2,
    "bastion_v7": 7,
    "kestrel_v7": 1,
    "sovereign_v7": 2,
    "nightjar_v7": 1,
    "foundry_v7": 2,
}

# Verified Polaris blue-slate / brushed titanium / manufacturer slots (0 banned MIs, 0 clearcoat)
TESSEL_TURRET_SLOTS: tuple[str, ...] = (
    "ty_hull_gunmetal",
    "ty_hull_slate",
    "ty_hull_ceramic_white",
    "ty_pipe_coolant_cyan",
    "ty_int_frame_dark",
    "ty_titanium_bare",
    "ty_titanium_heatblued",
    "ty_chrome_rod",
    "ty_brass_fitting",
    "ty_hazard_yellow",
    "ty_hose_rubber",
    "ty_glass_clear",
    "ty_emi_cyan",
    "ty_emi_amber",
)

VARDA_TURRET_SLOTS: tuple[str, ...] = (
    "va_hull_stealth_carbon",
    "va_hull_obsidian_slate",
    "va_int_frame_carbon",
    "va_titanium_bare",
    "va_chrome_rod",
    "va_gold_busbar",
    "va_hazard_gold",
    "va_hose_rubber",
    "va_glass_sapphire",
    "va_emi_ice_cyan",
)

AURELIAN_TURRET_SLOTS: tuple[str, ...] = (
    "aw_hull_pearl_titanium",
    "aw_hull_battleship_grey",
    "aw_hull_tactical_charcoal",
    "aw_titanium_bare",
    "aw_chrome_rod",
    "aw_brass_fitting",
    "aw_accent_champagne_bronze",
    "aw_accent_deep_teal",
    "aw_accent_warning_ochre",
    "aw_hose_rubber",
    "aw_glass_clear",
    "aw_emi_cyan_holo",
    "aw_emi_warm_cove",
)

KIT_TURRET_SLOTS: dict[str, tuple[str, ...]] = {
    "tessel": TESSEL_TURRET_SLOTS,
    "varda": VARDA_TURRET_SLOTS,
    "aurelian": AURELIAN_TURRET_SLOTS,
}

BANNED_MI_SUBSTRINGS: tuple[str, ...] = (
    "MI_PBR_IndustrialAmber",
    "MI_PBR_OliveArmor",
)

# Minimum geometric clearance margins for mathematical line-of-fire verification
MIN_OPTIC_CLEARANCE_M = 0.14
MIN_MUZZLE_FORWARD_M = 0.50
# Wave 3A Tier-3 AAA Nanite per-half triangle ceiling (base OR guns mesh; combined 22k-45k target)
MAX_TURRET_TRIS_BY_CLASS: dict[str, int] = {
    "pd_rotary": 38000,
    "s2_twin": 40000,
    "ciws_quad": 46000,
    "s3_railgun": 48000,
    "s4_spine": 54000,
    "s5_capital_quad": 64000,
}


# ---------------------------------------------------------------------------
# Schema v2 Data Contract: V7TurretAssemblySpec
# ---------------------------------------------------------------------------

Vec3 = tuple[float, float, float]
Vec2 = tuple[float, float]


@dataclass(frozen=True)
class V7TurretAssemblySpec:
    """Canonical Schema v2 V7 turret mount, kinematics, optic & split-mesh specification."""

    ship_id: str
    ship_title: str
    manufacturer: str
    kit: str  # "tessel" | "varda" | "aurelian"
    name: str
    mesh_group: str  # Shared stem for SM_<mesh_group>_base & SM_<mesh_group>_guns
    caliber_class: str  # "pd_rotary" | "s2_twin" | "ciws_quad" | "s3_railgun" | "s4_spine" | "s5_capital_quad"
    mount_m: Vec3
    up: Vec3
    forward: Vec3
    gunner_station: str
    pivot_m: Vec3  # Turret-base local trunnion pivot (+X fwd, +Z outward along up)
    muzzles_m: tuple[Vec3, ...]  # Guns-local muzzle tips relative to trunnion (0,0,0)
    camera_eye_m: Vec3  # Turret-base local gunner optic eye (clear of shroud & hull along +X)
    base_radius_m: float
    base_height_m: float  # Top of base turret bustle below optic mast
    shroud_bounds_guns_m: tuple[Vec3, Vec3]  # ((min_x, min_y, min_z), (max_x, max_y, max_z)) in guns-local space
    barrel_radius_m: float
    yaw_limits_deg: Vec2
    pitch_limits_deg: Vec2
    slew_rate_rad_s: float
    recoil_m: float
    asset_forward: str = "+X"

    @property
    def barrel_count(self) -> int:
        return len(self.muzzles_m)

    @property
    def slew_deg_per_s(self) -> float:
        return round(math.degrees(self.slew_rate_rad_s), 2)

    @property
    def base_mesh(self) -> str:
        return f"/Game/Art/Ships/V7/{self.ship_title}/Turrets/SM_{self.mesh_group}_base"

    @property
    def guns_mesh(self) -> str:
        return f"/Game/Art/Ships/V7/{self.ship_title}/Turrets/SM_{self.mesh_group}_guns"

    @property
    def base_glb_filename(self) -> str:
        return f"{self.mesh_group}_base.glb"

    @property
    def guns_glb_filename(self) -> str:
        return f"{self.mesh_group}_guns.glb"

    @property
    def base_glb_rel(self) -> str:
        return f"{self.ship_id}/{self.base_glb_filename}"

    @property
    def guns_glb_rel(self) -> str:
        return f"{self.ship_id}/{self.guns_glb_filename}"

    @property
    def material_slots(self) -> tuple[str, ...]:
        return KIT_TURRET_SLOTS[self.kit]

    def to_report_dict(self) -> dict[str, Any]:
        """Emits exact Schema v2 JSON entry consumed by `SpaceShipSystems.cpp::ReadTurrets()`."""
        return {
            "name": self.name,
            "mount": [round(v, 4) for v in self.mount_m],
            "up": [round(v, 4) for v in self.up],
            "forward": [round(v, 4) for v in self.forward],
            "gunner_station": self.gunner_station,
            "asset_forward": self.asset_forward,
            "base_mesh": self.base_mesh,
            "guns_mesh": self.guns_mesh,
            "pivot_m": [round(v, 4) for v in self.pivot_m],
            "muzzles_m": [[round(c, 4) for c in m] for m in self.muzzles_m],
            "camera_eye_m": [round(v, 4) for v in self.camera_eye_m],
            "yaw_limits_deg": [round(self.yaw_limits_deg[0], 2), round(self.yaw_limits_deg[1], 2)],
            "pitch_limits_deg": [round(self.pitch_limits_deg[0], 2), round(self.pitch_limits_deg[1], 2)],
            "slew_deg_per_s": self.slew_deg_per_s,
            "slew_rate_rad_s": round(self.slew_rate_rad_s, 4),
            "recoil_m": round(self.recoil_m, 4),
            "mesh_group": self.mesh_group,
            "caliber_class": self.caliber_class,
        }

    def to_import_entries(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """Returns `(base_entry, guns_entry)` descriptors for UE 5.8 StaticMesh import."""
        base_entry = {
            "part_role": "turret_base",
            "mesh_group": self.mesh_group,
            "ship_id": self.ship_id,
            "ship_title": self.ship_title,
            "kit": self.kit,
            "glb_rel": self.base_glb_rel,
            "ue_static_mesh": self.base_mesh,
            "asset_forward": self.asset_forward,
            "collision_mode": "none",
        }
        guns_entry = {
            "part_role": "turret_guns",
            "mesh_group": self.mesh_group,
            "ship_id": self.ship_id,
            "ship_title": self.ship_title,
            "kit": self.kit,
            "glb_rel": self.guns_glb_rel,
            "ue_static_mesh": self.guns_mesh,
            "asset_forward": self.asset_forward,
            "collision_mode": "none",
        }
        return base_entry, guns_entry


# ---------------------------------------------------------------------------
# Complete Fleet Registry: ALL 16 / 16 V7 Turrets Across 7 Armed Ships
# ---------------------------------------------------------------------------

def _bastion_heavy_barbette(
    name: str,
    mount_m: Vec3,
    yaw_limits_deg: Vec2,
) -> V7TurretAssemblySpec:
    """Shared Concord Naval Yards heavy capital quad-railgun barbette (6 mounts -> 1 mesh pair)."""
    return V7TurretAssemblySpec(
        ship_id="bastion_v7",
        ship_title="Bastion",
        manufacturer="Concord Naval Yards",
        kit="tessel",
        name=name,
        mesh_group="bastion_v7_turret_heavy",
        caliber_class="s5_capital_quad",
        mount_m=mount_m,
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="weapons",
        pivot_m=(0.48, 0.0, 1.88),
        muzzles_m=(
            (7.60, -0.88, 0.24),
            (7.60, 0.88, 0.24),
            (7.60, -0.88, -0.24),
            (7.60, 0.88, -0.24),
        ),
        camera_eye_m=(-0.55, 0.0, 3.28),
        base_radius_m=2.35,
        base_height_m=1.96,
        shroud_bounds_guns_m=((-1.35, -1.24, -0.64), (3.40, 1.24, 0.68)),
        barrel_radius_m=0.145,
        yaw_limits_deg=yaw_limits_deg,
        pitch_limits_deg=(-6.0, 72.0),
        slew_rate_rad_s=round(math.radians(42.0), 4),
        recoil_m=0.34,
    )


V7_TURRET_SPECS: tuple[V7TurretAssemblySpec, ...] = (
    # --- 1. Wyvern V7 (Tessel Yards — 1 turret) ---
    V7TurretAssemblySpec(
        ship_id="wyvern_v7",
        ship_title="Wyvern",
        manufacturer="Tessel Yards",
        kit="tessel",
        name="dorsal_remote",
        mesh_group="wyvern_v7_turret_dorsal_remote",
        caliber_class="s2_twin",
        mount_m=(3.15, 0.0, 2.78),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="copilot",
        pivot_m=(0.12, 0.0, 0.56),
        muzzles_m=(
            (2.18, -0.26, 0.0),
            (2.18, 0.26, 0.0),
        ),
        camera_eye_m=(-0.22, 0.0, 1.08),
        base_radius_m=0.58,
        base_height_m=0.58,
        shroud_bounds_guns_m=((-0.44, -0.40, -0.22), (0.98, 0.40, 0.24)),
        barrel_radius_m=0.048,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-6.0, 78.0),
        slew_rate_rad_s=round(math.radians(120.0), 4),
        recoil_m=0.14,
    ),
    # --- 2. Halcyon V7 (Tessel Yards — 2 turrets) ---
    V7TurretAssemblySpec(
        ship_id="halcyon_v7",
        ship_title="Halcyon",
        manufacturer="Tessel Yards",
        kit="tessel",
        name="dorsal_s3_railgun",
        mesh_group="halcyon_v7_turret_dorsal_s3_railgun",
        caliber_class="s3_railgun",
        mount_m=(-2.2, 0.0, 8.1),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="tactical_weapons",
        pivot_m=(0.24, 0.0, 1.02),
        muzzles_m=(
            (4.62, -0.46, 0.0),
            (4.62, 0.46, 0.0),
        ),
        camera_eye_m=(-0.36, 0.0, 1.78),
        base_radius_m=1.12,
        base_height_m=1.06,
        shroud_bounds_guns_m=((-0.78, -0.72, -0.36), (2.10, 0.72, 0.38)),
        barrel_radius_m=0.082,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-8.0, 82.0),
        slew_rate_rad_s=round(math.radians(85.0), 4),
        recoil_m=0.26,
    ),
    V7TurretAssemblySpec(
        ship_id="halcyon_v7",
        ship_title="Halcyon",
        manufacturer="Tessel Yards",
        kit="tessel",
        name="ventral_belly",
        mesh_group="halcyon_v7_turret_ventral_belly",
        caliber_class="s2_twin",
        mount_m=(2.8, 0.0, -1.66),
        up=(0.0, 0.0, -1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="navigator",
        # Positive Z in turret-local frame (+Z == Spec.Up == [0,0,-1] -> extends outward away from belly hull!)
        pivot_m=(0.18, 0.0, 0.78),
        muzzles_m=(
            (3.10, -0.34, 0.0),
            (3.10, 0.34, 0.0),
        ),
        camera_eye_m=(-0.28, 0.0, 1.40),
        base_radius_m=0.84,
        base_height_m=0.80,
        shroud_bounds_guns_m=((-0.58, -0.54, -0.28), (1.42, 0.54, 0.30)),
        barrel_radius_m=0.062,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-8.0, 80.0),
        slew_rate_rad_s=round(math.radians(100.0), 4),
        recoil_m=0.18,
    ),
    # --- 3. Bastion V7 (Concord Naval Yards — 7 turrets: 6 shared heavy barbettes + 1 stern spine) ---
    _bastion_heavy_barbette("prow_port", (56.0, -15.4, 10.35), (-155.0, 20.0)),
    _bastion_heavy_barbette("prow_stbd", (56.0, 15.4, 10.35), (-20.0, 155.0)),
    _bastion_heavy_barbette("mid_port", (12.0, -26.8, 9.35), (-165.0, 10.0)),
    _bastion_heavy_barbette("mid_stbd", (12.0, 26.8, 9.35), (-10.0, 165.0)),
    _bastion_heavy_barbette("aft_port", (-26.0, -29.8, 8.45), (-170.0, 10.0)),
    _bastion_heavy_barbette("aft_stbd", (-26.0, 29.8, 8.45), (-10.0, 170.0)),
    V7TurretAssemblySpec(
        ship_id="bastion_v7",
        ship_title="Bastion",
        manufacturer="Concord Naval Yards",
        kit="tessel",
        name="stern_spine",
        mesh_group="bastion_v7_turret_stern_spine",
        caliber_class="s4_spine",
        mount_m=(-38.5, 0.0, 17.95),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="weapons",
        pivot_m=(0.38, 0.0, 1.56),
        muzzles_m=(
            (6.20, -0.72, 0.0),
            (6.20, 0.72, 0.0),
        ),
        camera_eye_m=(-0.48, 0.0, 2.66),
        base_radius_m=1.85,
        base_height_m=1.60,
        shroud_bounds_guns_m=((-1.12, -1.04, -0.50), (2.85, 1.04, 0.54)),
        barrel_radius_m=0.120,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-6.0, 82.0),
        slew_rate_rad_s=round(math.radians(55.0), 4),
        recoil_m=0.30,
    ),
    # --- 4. Kestrel V7 (Varda Aerospace — 1 ventral stealth chin rotary pod) ---
    V7TurretAssemblySpec(
        ship_id="kestrel_v7",
        ship_title="Kestrel",
        manufacturer="Varda Aerospace",
        kit="varda",
        name="stbd_chin_rotary_pod",
        mesh_group="kestrel_v7_turret_stbd_chin_rotary_pod",
        caliber_class="pd_rotary",
        mount_m=(10.45, 4.8, -0.44),
        up=(0.0, 0.0, -1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="wso_recon",
        # Positive Z in turret-local frame (+Z == Spec.Up == [0,0,-1] -> extends outward below chin!)
        pivot_m=(0.16, 0.0, 0.58),
        muzzles_m=(
            (2.48, -0.28, 0.0),
            (2.48, 0.28, 0.0),
        ),
        camera_eye_m=(-0.22, 0.0, 1.12),
        base_radius_m=0.62,
        base_height_m=0.60,
        shroud_bounds_guns_m=((-0.44, -0.44, -0.24), (1.16, 0.44, 0.24)),
        barrel_radius_m=0.056,
        yaw_limits_deg=(-60.0, 150.0),
        pitch_limits_deg=(-8.0, 78.0),
        slew_rate_rad_s=round(math.radians(140.0), 4),
        recoil_m=0.10,
    ),
    # --- 5. Sovereign V7 (Aurelian Works — 2 turrets) ---
    V7TurretAssemblySpec(
        ship_id="sovereign_v7",
        ship_title="Sovereign",
        manufacturer="Aurelian Works",
        kit="aurelian",
        name="dorsal_defensive_turret",
        mesh_group="sovereign_v7_turret_dorsal_defensive",
        caliber_class="s3_railgun",
        mount_m=(-5.8, -0.55, 8.98),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="cic_gunner_p",
        pivot_m=(0.26, 0.0, 1.06),
        muzzles_m=(
            (4.15, -0.48, 0.0),
            (4.15, 0.48, 0.0),
        ),
        camera_eye_m=(-0.34, 0.0, 1.84),
        base_radius_m=1.18,
        base_height_m=1.10,
        shroud_bounds_guns_m=((-0.80, -0.74, -0.36), (1.95, 0.74, 0.38)),
        barrel_radius_m=0.080,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-8.0, 82.0),
        slew_rate_rad_s=round(math.radians(80.0), 4),
        recoil_m=0.22,
    ),
    V7TurretAssemblySpec(
        ship_id="sovereign_v7",
        ship_title="Sovereign",
        manufacturer="Aurelian Works",
        kit="aurelian",
        name="port_bow_defensive_turret",
        mesh_group="sovereign_v7_turret_port_bow_defensive",
        caliber_class="s2_twin",
        mount_m=(15.9, -5.1, 5.94),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="cic_salvage_s",
        pivot_m=(0.20, 0.0, 0.82),
        muzzles_m=(
            (3.25, -0.36, 0.0),
            (3.25, 0.36, 0.0),
        ),
        camera_eye_m=(-0.28, 0.0, 1.48),
        base_radius_m=0.88,
        base_height_m=0.84,
        shroud_bounds_guns_m=((-0.60, -0.56, -0.28), (1.48, 0.56, 0.30)),
        barrel_radius_m=0.064,
        yaw_limits_deg=(-155.0, 30.0),
        pitch_limits_deg=(-10.0, 80.0),
        slew_rate_rad_s=round(math.radians(100.0), 4),
        recoil_m=0.18,
    ),
    # --- 6. Nightjar V7 (Varda Aerospace — 1 dorsal stealth turret) ---
    V7TurretAssemblySpec(
        ship_id="nightjar_v7",
        ship_title="Nightjar",
        manufacturer="Varda Aerospace",
        kit="varda",
        name="dorsal_stealth_turret",
        mesh_group="nightjar_v7_turret_dorsal_stealth",
        caliber_class="s2_twin",
        mount_m=(2.65, 0.0, 3.16),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="tac_gunner_stbd",
        pivot_m=(0.18, 0.0, 0.66),
        muzzles_m=(
            (2.92, -0.32, 0.0),
            (2.92, 0.32, 0.0),
        ),
        camera_eye_m=(-0.24, 0.0, 1.26),
        base_radius_m=0.76,
        base_height_m=0.68,
        shroud_bounds_guns_m=((-0.52, -0.50, -0.24), (1.36, 0.50, 0.26)),
        barrel_radius_m=0.056,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-6.0, 80.0),
        slew_rate_rad_s=round(math.radians(120.0), 4),
        recoil_m=0.16,
    ),
    # --- 7. Foundry V7 (Aurelian Works — 2 industrial defense turrets) ---
    V7TurretAssemblySpec(
        ship_id="foundry_v7",
        ship_title="Foundry",
        manufacturer="Aurelian Works",
        kit="aurelian",
        name="dorsal_mining_defense_ciws",
        mesh_group="foundry_v7_turret_dorsal_ciws",
        caliber_class="ciws_quad",
        mount_m=(-2.4, 0.0, 10.28),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="laser_operator_s",
        pivot_m=(0.22, 0.0, 0.98),
        muzzles_m=(
            (3.40, -0.44, 0.14),
            (3.40, 0.44, 0.14),
            (3.40, -0.44, -0.14),
            (3.40, 0.44, -0.14),
        ),
        camera_eye_m=(-0.32, 0.0, 1.74),
        base_radius_m=1.08,
        base_height_m=1.02,
        shroud_bounds_guns_m=((-0.72, -0.68, -0.34), (1.58, 0.68, 0.36)),
        barrel_radius_m=0.058,
        yaw_limits_deg=(-180.0, 180.0),
        pitch_limits_deg=(-10.0, 84.0),
        slew_rate_rad_s=round(math.radians(130.0), 4),
        recoil_m=0.12,
    ),
    V7TurretAssemblySpec(
        ship_id="foundry_v7",
        ship_title="Foundry",
        manufacturer="Aurelian Works",
        kit="aurelian",
        name="stbd_prow_point_defense",
        mesh_group="foundry_v7_turret_stbd_prow_pd",
        caliber_class="s2_twin",
        mount_m=(13.5, 5.8, 8.15),
        up=(0.0, 0.0, 1.0),
        forward=(1.0, 0.0, 0.0),
        gunner_station="mandible_op_p",
        pivot_m=(0.18, 0.0, 0.78),
        muzzles_m=(
            (2.86, -0.34, 0.0),
            (2.86, 0.34, 0.0),
        ),
        camera_eye_m=(-0.26, 0.0, 1.42),
        base_radius_m=0.82,
        base_height_m=0.80,
        shroud_bounds_guns_m=((-0.56, -0.52, -0.26), (1.32, 0.52, 0.28)),
        barrel_radius_m=0.056,
        yaw_limits_deg=(-30.0, 155.0),
        pitch_limits_deg=(-10.0, 82.0),
        slew_rate_rad_s=round(math.radians(120.0), 4),
        recoil_m=0.14,
    ),
)


# ---------------------------------------------------------------------------
# Query & Deduplication Helpers
# ---------------------------------------------------------------------------

def get_all_v7_turret_specs() -> tuple[V7TurretAssemblySpec, ...]:
    """Returns all 16 canonical V7 turret mount specifications."""
    return V7_TURRET_SPECS


def get_turret_specs_for_ship(ship_id: str) -> tuple[V7TurretAssemblySpec, ...]:
    """Returns the ordered turret specs for a V7 ship (empty tuple for `shrike_v7`)."""
    sid = ship_id.strip().lower()
    if sid not in V7_ALL_SHIP_IDS:
        raise ValueError(f"Unknown V7 ship_id {ship_id!r}; expected one of {V7_ALL_SHIP_IDS}")
    return tuple(s for s in V7_TURRET_SPECS if s.ship_id == sid)


def get_unique_turret_mesh_assemblies(
    ship_id: str | None = None,
) -> list[dict[str, Any]]:
    """Deduplicates turret specs by `(base_mesh, guns_mesh)` for single-build mesh sharing.

    Notably collapses Bastion's 6 identical heavy broadside/prow/aft barbettes into ONE
    shared mesh pair (`SM_bastion_v7_turret_heavy_base` / `_guns`), reducing fleet-wide
    turret assets from 16 pairs (32 GLBs) to 11 unique pairs (22 GLBs).
    """
    specs = (
        get_turret_specs_for_ship(ship_id)
        if ship_id is not None
        else get_all_v7_turret_specs()
    )
    grouped: dict[str, dict[str, Any]] = {}
    for spec in specs:
        key = spec.mesh_group
        if key not in grouped:
            grouped[key] = {
                "mesh_group": spec.mesh_group,
                "ship_id": spec.ship_id,
                "ship_title": spec.ship_title,
                "manufacturer": spec.manufacturer,
                "kit": spec.kit,
                "caliber_class": spec.caliber_class,
                "base_mesh": spec.base_mesh,
                "guns_mesh": spec.guns_mesh,
                "base_glb_rel": spec.base_glb_rel,
                "guns_glb_rel": spec.guns_glb_rel,
                "representative_spec": spec,
                "mounted_turrets": [spec.name],
            }
        else:
            existing = grouped[key]
            rep: V7TurretAssemblySpec = existing["representative_spec"]
            if (
                existing["base_mesh"] != spec.base_mesh
                or existing["guns_mesh"] != spec.guns_mesh
                or rep.pivot_m != spec.pivot_m
                or rep.muzzles_m != spec.muzzles_m
                or rep.shroud_bounds_guns_m != spec.shroud_bounds_guns_m
            ):
                raise ValueError(
                    f"Shared mesh_group {key!r} has mismatched geometry between "
                    f"{rep.name!r} and {spec.name!r}"
                )
            existing["mounted_turrets"].append(spec.name)
    return list(grouped.values())


def merge_turret_specs_into_report(
    ship_id: str,
    report: dict[str, Any],
) -> dict[str, Any]:
    """Returns a non-destructive copy of `report` with Schema v2 `turrets[]` populated."""
    specs = get_turret_specs_for_ship(ship_id)
    updated = dict(report)
    updated["turrets"] = [s.to_report_dict() for s in specs]
    return updated


# ---------------------------------------------------------------------------
# Mathematical Line-of-Fire, Optic Clearance & Report Parity Validator
# ---------------------------------------------------------------------------

def _vec_norm(v: Vec3) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _vec_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec_dist(a: Vec3, b: Vec3) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _ray_intersects_aabb(
    origin: Vec3,
    direction: Vec3,
    box_min: Vec3,
    box_max: Vec3,
    t_min_limit: float = 0.0,
) -> tuple[bool, float]:
    """Exact 3D slab ray-vs-AABB test. Returns `(hit, t_near)` for `t >= t_min_limit`."""
    t_near = -1e18
    t_far = 1e18
    for axis in range(3):
        o = origin[axis]
        d = direction[axis]
        lo = box_min[axis]
        hi = box_max[axis]
        if abs(d) < 1e-12:
            if o < lo or o > hi:
                return False, float("inf")
        else:
            t1 = (lo - o) / d
            t2 = (hi - o) / d
            if t1 > t2:
                t1, t2 = t2, t1
            t_near = max(t_near, t1)
            t_far = min(t_far, t2)
            if t_near > t_far:
                return False, float("inf")
    if t_far < t_min_limit:
        return False, float("inf")
    hit_t = t_near if t_near >= t_min_limit else t_far
    return True, hit_t


def _rotate_guns_aabb_to_base(
    pivot_m: Vec3,
    shroud_min: Vec3,
    shroud_max: Vec3,
    pitch_deg: float,
) -> tuple[Vec3, Vec3]:
    """Transforms the 8 corners of a guns-local AABB into turret-base space at `pitch_deg`.

    Positive `pitch_deg` pitches the `+X` barrel nose UP toward `+Z` (matching UE
    `FRotator(PitchDeg, 0, 0)` where `X' = X*cos(p) - Z*sin(p)`, `Z' = X*sin(p) + Z*cos(p)`).
    """
    rad = math.radians(pitch_deg)
    cp = math.cos(rad)
    sp = math.sin(rad)
    xs = (shroud_min[0], shroud_max[0])
    ys = (shroud_min[1], shroud_max[1])
    zs = (shroud_min[2], shroud_max[2])
    out_min = [1e18, 1e18, 1e18]
    out_max = [-1e18, -1e18, -1e18]
    for x in xs:
        for y in ys:
            for z in zs:
                bx = pivot_m[0] + (x * cp - z * sp)
                by = pivot_m[1] + y
                bz = pivot_m[2] + (x * sp + z * cp)
                out_min[0] = min(out_min[0], bx)
                out_min[1] = min(out_min[1], by)
                out_min[2] = min(out_min[2], bz)
                out_max[0] = max(out_max[0], bx)
                out_max[1] = max(out_max[1], by)
                out_max[2] = max(out_max[2], bz)
    return (
        (out_min[0], out_min[1], out_min[2]),
        (out_max[0], out_max[1], out_max[2]),
    )


def _load_mi_resolver():
    """Loads `import_modular_kits.resolve_material_instance_path` when available."""
    unreal_dir = os.path.join(_TOOLS_DIR, "unreal")
    if unreal_dir not in sys.path:
        sys.path.insert(0, unreal_dir)
    try:
        import import_modular_kits  # type: ignore

        return getattr(import_modular_kits, "resolve_material_instance_path", None)
    except Exception:
        return None


def validate_turret_geometry_and_lof(spec: V7TurretAssemblySpec) -> dict[str, Any]:
    """Verifies mathematical line-of-fire, muzzle clearance, optic sightline & kinematics."""
    errors: list[str] = []
    tid = f"{spec.ship_id}::{spec.name}"

    # 1. Orthonormal mount basis & +X asset convention
    if spec.asset_forward != "+X":
        errors.append(f"{tid}: asset_forward must be '+X', got {spec.asset_forward!r}")
    up_len = _vec_norm(spec.up)
    fwd_len = _vec_norm(spec.forward)
    ortho = abs(_vec_dot(spec.up, spec.forward))
    if abs(up_len - 1.0) > 1e-4:
        errors.append(f"{tid}: up vector not unit length ({up_len:.5f})")
    if abs(fwd_len - 1.0) > 1e-4:
        errors.append(f"{tid}: forward vector not unit length ({fwd_len:.5f})")
    if ortho > 1e-4:
        errors.append(f"{tid}: up and forward not orthogonal (dot={ortho:.5f})")

    # 2. UE StaticMesh path convention
    expected_prefix = f"/Game/Art/Ships/V7/{spec.ship_title}/Turrets/SM_"
    if not spec.base_mesh.startswith(expected_prefix) or not spec.base_mesh.endswith("_base"):
        errors.append(f"{tid}: invalid base_mesh path {spec.base_mesh!r}")
    if not spec.guns_mesh.startswith(expected_prefix) or not spec.guns_mesh.endswith("_guns"):
        errors.append(f"{tid}: invalid guns_mesh path {spec.guns_mesh!r}")

    # 3. Trunnion pivot strictly outward (+Z > 0 in turret-local basis)
    if spec.pivot_m[2] <= 0.15:
        errors.append(f"{tid}: pivot_m.z={spec.pivot_m[2]:.3f} must be strictly positive outward from hull")
    if abs(spec.pivot_m[1]) > 1e-4:
        errors.append(f"{tid}: pivot_m.y={spec.pivot_m[1]:.4f} must lie on turret centerline (0.0)")

    # 4. Shroud AABB validity & recoil breech clearance
    smin, smax = spec.shroud_bounds_guns_m
    if not (smin[0] < 0.0 < smax[0] and smin[1] < 0.0 < smax[1] and smin[2] < 0.0 < smax[2]):
        errors.append(f"{tid}: shroud_bounds_guns_m {spec.shroud_bounds_guns_m} must enclose trunnion (0,0,0)")
    recoil_aft_x = spec.pivot_m[0] + smin[0] - spec.recoil_m
    if abs(recoil_aft_x) > spec.base_radius_m * 1.45:
        errors.append(
            f"{tid}: full-recoil breech aft extent {recoil_aft_x:.3f}m exceeds base radius envelope "
            f"({spec.base_radius_m * 1.45:.3f}m)"
        )

    # 5. Muzzle clearance, bore symmetry & forward projection
    if spec.barrel_count not in (2, 4):
        errors.append(f"{tid}: expected twin (2) or quad (4) barrels, got {spec.barrel_count}")
    if spec.muzzles_m:
        y_mean = sum(m[1] for m in spec.muzzles_m) / len(spec.muzzles_m)
        if abs(y_mean) > 1e-4:
            errors.append(f"{tid}: muzzles_m not symmetric across Y=0 (mean_y={y_mean:.5f})")
        x0 = spec.muzzles_m[0][0]
        for idx, m in enumerate(spec.muzzles_m):
            if m[0] < MIN_MUZZLE_FORWARD_M:
                errors.append(f"{tid}: muzzle[{idx}].x={m[0]:.3f}m < {MIN_MUZZLE_FORWARD_M}m")
            if m[0] <= spec.pivot_m[0]:
                errors.append(
                    f"{tid}: muzzle[{idx}].x={m[0]:.3f}m must be strictly forward of pivot_m.x={spec.pivot_m[0]:.3f}m"
                )
            if m[0] < smax[0] + 0.15:
                errors.append(
                    f"{tid}: muzzle[{idx}].x={m[0]:.3f}m does not clear gun shroud front {smax[0]:.3f}m"
                )
            if abs(m[0] - x0) > 1e-4:
                errors.append(f"{tid}: muzzle[{idx}].x={m[0]:.3f}m mismatched against muzzle[0].x={x0:.3f}m")
            # Forward +X projectile ray from muzzle must NEVER intersect own gun shroud
            hit_own, _ = _ray_intersects_aabb(m, (1.0, 0.0, 0.0), smin, smax, t_min_limit=1e-4)
            if hit_own:
                errors.append(f"{tid}: muzzle[{idx}] +X line-of-fire intersects own gun shroud")
        # Pairwise barrel separation >= 2 * barrel_radius
        for i in range(len(spec.muzzles_m)):
            for j in range(i + 1, len(spec.muzzles_m)):
                d_ij = _vec_dist(spec.muzzles_m[i], spec.muzzles_m[j])
                if d_ij < 2.2 * spec.barrel_radius_m:
                    errors.append(
                        f"{tid}: barrels {i}&{j} overlap (dist={d_ij:.3f}m < {2.2 * spec.barrel_radius_m:.3f}m)"
                    )

    # 6. Gunner optic `camera_eye_m` strict +X unobstructed sightline proof!
    #    (A) Base-local horizontal +X ray at resting 0 deg AND depressed pitch_min vs gun shroud
    #    (B) Coaxial guns-local +X ray (valid across ALL pitch angles [pitch_min, pitch_max]!)
    #    (C) Base-local +X ray strictly above turret base housing bustle & hull plane (Z > 0)
    cam = spec.camera_eye_m
    if cam[2] <= spec.base_height_m + 0.08:
        errors.append(
            f"{tid}: camera_eye_m.z={cam[2]:.3f}m does not clear base housing height {spec.base_height_m:.3f}m"
        )
    # Coaxial guns-local sightline
    cam_in_guns: Vec3 = (
        cam[0] - spec.pivot_m[0],
        cam[1] - spec.pivot_m[1],
        cam[2] - spec.pivot_m[2],
    )
    coaxial_clearance_m = cam_in_guns[2] - smax[2]
    hit_coaxial, _ = _ray_intersects_aabb(cam_in_guns, (1.0, 0.0, 0.0), smin, smax, t_min_limit=0.0)
    if hit_coaxial or coaxial_clearance_m < MIN_OPTIC_CLEARANCE_M:
        errors.append(
            f"{tid}: coaxial +X optic sightline obstructed or too tight "
            f"(hit={hit_coaxial}, clearance={coaxial_clearance_m:.3f}m < {MIN_OPTIC_CLEARANCE_M:.3f}m)"
        )
    # Base-space horizontal +X ray at boresight (0 deg) and depressed (pitch_min)
    min_base_clearance_m = 1e9
    for test_pitch in (0.0, spec.pitch_limits_deg[0]):
        bmin, bmax = _rotate_guns_aabb_to_base(spec.pivot_m, smin, smax, test_pitch)
        hit_base, _ = _ray_intersects_aabb(cam, (1.0, 0.0, 0.0), bmin, bmax, t_min_limit=0.0)
        clearance = cam[2] - bmax[2]
        min_base_clearance_m = min(min_base_clearance_m, clearance)
        if hit_base or clearance < MIN_OPTIC_CLEARANCE_M:
            errors.append(
                f"{tid}: base-space +X optic ray at pitch={test_pitch:.1f}deg hits/grazes shroud "
                f"(hit={hit_base}, clearance={clearance:.3f}m)"
            )
    # Also check turret base cylinder bustle AABB
    bustle_min: Vec3 = (-spec.base_radius_m, -spec.base_radius_m, 0.0)
    bustle_max: Vec3 = (spec.base_radius_m, spec.base_radius_m, spec.base_height_m)
    hit_bustle, _ = _ray_intersects_aabb(cam, (1.0, 0.0, 0.0), bustle_min, bustle_max, t_min_limit=0.0)
    if hit_bustle:
        errors.append(f"{tid}: camera_eye_m +X ray intersects turret base bustle housing")

    # 7. Kinematics bounds (yaw, pitch, slew rate, recoil)
    ymin, ymax = spec.yaw_limits_deg
    pmin, pmax = spec.pitch_limits_deg
    if not (-180.0 <= ymin < ymax <= 180.0):
        errors.append(f"{tid}: invalid yaw_limits_deg {spec.yaw_limits_deg}")
    if not (ymin <= 0.0 <= ymax):
        errors.append(f"{tid}: resting 0 deg yaw outside yaw_limits_deg {spec.yaw_limits_deg}")
    if not (-20.0 <= pmin < pmax <= 88.0):
        errors.append(f"{tid}: invalid pitch_limits_deg {spec.pitch_limits_deg}")
    if not (0.50 <= spec.slew_rate_rad_s <= 3.00):
        errors.append(f"{tid}: slew_rate_rad_s={spec.slew_rate_rad_s:.4f} outside [0.50, 3.00]")
    if not (0.06 <= spec.recoil_m <= 0.40):
        errors.append(f"{tid}: recoil_m={spec.recoil_m:.4f} outside [0.06, 0.40]")

    return {
        "turret_id": tid,
        "valid": len(errors) == 0,
        "coaxial_optic_clearance_m": round(coaxial_clearance_m, 4),
        "base_optic_clearance_m": round(min_base_clearance_m, 4),
        "barrel_length_m": round(spec.muzzles_m[0][0], 4) if spec.muzzles_m else 0.0,
        "errors": errors,
    }


def validate_all_v7_turrets(
    reports_dir: str = V7_REPORTS_DIR,
    ship_filter: str | None = None,
) -> dict[str, Any]:
    """Runs complete offline audit: 16/16 report parity, Bastion dedup/symmetry, LoF & MI audit."""
    errors: list[str] = []
    specs = (
        get_turret_specs_for_ship(ship_filter)
        if ship_filter is not None
        else get_all_v7_turret_specs()
    )
    target_ships = (ship_filter,) if ship_filter is not None else V7_ALL_SHIP_IDS

    # 1. Exact parity against Content/Ships/V7/*_report.json
    report_parity: dict[str, Any] = {}
    for sid in target_ships:
        rpath = os.path.join(reports_dir, f"{sid}_report.json")
        if not os.path.isfile(rpath):
            errors.append(f"{sid}: missing report JSON at {rpath}")
            continue
        with open(rpath, "r", encoding="utf-8") as fh:
            rdata = json.load(fh)
        rep_turrets = rdata.get("turrets", [])
        ship_specs = get_turret_specs_for_ship(sid)
        expected_n = EXPECTED_TURRET_COUNTS[sid]
        if len(rep_turrets) != expected_n:
            errors.append(
                f"{sid}: report JSON turret count {len(rep_turrets)} != expected {expected_n}"
            )
        if len(ship_specs) != len(rep_turrets):
            errors.append(
                f"{sid}: spec turret count {len(ship_specs)} != report turret count {len(rep_turrets)}"
            )
        rep_by_name = {t["name"]: t for t in rep_turrets}
        rep_mfr = rdata.get("manufacturer", "")
        for s in ship_specs:
            if s.name not in rep_by_name:
                errors.append(f"{sid}: spec turret {s.name!r} missing in report JSON")
                continue
            rt = rep_by_name[s.name]
            if rep_mfr and s.manufacturer != rep_mfr:
                errors.append(
                    f"{sid}::{s.name}: manufacturer {s.manufacturer!r} != report {rep_mfr!r}"
                )
            if s.gunner_station != rt.get("gunner_station"):
                errors.append(
                    f"{sid}::{s.name}: gunner_station {s.gunner_station!r} != report {rt.get('gunner_station')!r}"
                )
            for field, sval in (("mount", s.mount_m), ("up", s.up), ("forward", s.forward)):
                rval = tuple(float(c) for c in rt.get(field, ()))
                if len(rval) != 3 or _vec_dist(sval, rval) > 1e-4:
                    errors.append(f"{sid}::{s.name}: {field} {sval} != report {rval}")
        report_parity[sid] = {
            "report_turrets": len(rep_turrets),
            "spec_turrets": len(ship_specs),
            "manufacturer": rep_mfr,
        }

    # 2. Per-turret geometric line-of-fire, optic sightline & kinematic verification
    turret_checks: list[dict[str, Any]] = []
    for spec in specs:
        res = validate_turret_geometry_and_lof(spec)
        turret_checks.append(res)
        errors.extend(res["errors"])

    # 3. Bastion 6x heavy barbette deduplication & exact port/starboard symmetry check
    unique_assemblies = get_unique_turret_mesh_assemblies(ship_filter)
    bastion_summary: dict[str, Any] = {}
    if ship_filter in (None, "bastion_v7"):
        bspecs = {s.name: s for s in get_turret_specs_for_ship("bastion_v7")}
        heavy_names = ("prow_port", "prow_stbd", "mid_port", "mid_stbd", "aft_port", "aft_stbd")
        heavy_base_meshes = {bspecs[n].base_mesh for n in heavy_names}
        heavy_guns_meshes = {bspecs[n].guns_mesh for n in heavy_names}
        expected_heavy_base = "/Game/Art/Ships/V7/Bastion/Turrets/SM_bastion_v7_turret_heavy_base"
        expected_heavy_guns = "/Game/Art/Ships/V7/Bastion/Turrets/SM_bastion_v7_turret_heavy_guns"
        if heavy_base_meshes != {expected_heavy_base}:
            errors.append(
                f"bastion_v7: 6 heavy barbettes must share {expected_heavy_base!r}, got {heavy_base_meshes}"
            )
        if heavy_guns_meshes != {expected_heavy_guns}:
            errors.append(
                f"bastion_v7: 6 heavy barbettes must share {expected_heavy_guns!r}, got {heavy_guns_meshes}"
            )
        if bspecs["stern_spine"].base_mesh == expected_heavy_base:
            errors.append("bastion_v7: stern_spine must have its own distinct mesh pair")
        for p_name, s_name in (
            ("prow_port", "prow_stbd"),
            ("mid_port", "mid_stbd"),
            ("aft_port", "aft_stbd"),
        ):
            ps = bspecs[p_name]
            ss = bspecs[s_name]
            if abs(ps.mount_m[0] - ss.mount_m[0]) > 1e-4:
                errors.append(f"bastion_v7: {p_name}/{s_name} X mismatch")
            if abs(ps.mount_m[1] + ss.mount_m[1]) > 1e-4 or ps.mount_m[1] >= 0.0:
                errors.append(f"bastion_v7: {p_name}/{s_name} Y not mirrored across 0")
            if abs(ps.mount_m[2] - ss.mount_m[2]) > 1e-4:
                errors.append(f"bastion_v7: {p_name}/{s_name} Z mismatch")
            if (
                abs(ps.yaw_limits_deg[0] + ss.yaw_limits_deg[1]) > 1e-4
                or abs(ps.yaw_limits_deg[1] + ss.yaw_limits_deg[0]) > 1e-4
            ):
                errors.append(f"bastion_v7: {p_name}/{s_name} yaw limits not mirrored")
        bastion_summary = {
            "total_turrets": len(bspecs),
            "shared_heavy_barbettes": len(heavy_names),
            "unique_mesh_pairs": len(get_unique_turret_mesh_assemblies("bastion_v7")),
            "heavy_base_mesh": expected_heavy_base,
            "heavy_guns_mesh": expected_heavy_guns,
        }

    # 4. UE 5.8 MI audit (zero UNMAPPED, zero banned MIs)
    mi_resolver = _load_mi_resolver()
    resolved_mats: dict[str, str] = {}
    if mi_resolver is not None:
        used_kits = sorted({s.kit for s in specs})
        for kit in used_kits:
            for slot in KIT_TURRET_SLOTS[kit]:
                mname = f"V7TUR_{slot}"
                mi_path = mi_resolver(mname)
                if not mi_path:
                    errors.append(f"kit={kit}: material {mname!r} returned UNMAPPED MI")
                else:
                    resolved_mats[mname] = str(mi_path)
                    for banned in BANNED_MI_SUBSTRINGS:
                        if banned in str(mi_path):
                            errors.append(
                                f"kit={kit}: material {mname!r} resolved to banned MI {mi_path!r}"
                            )

    return {
        "valid": len(errors) == 0,
        "ship_filter": ship_filter,
        "total_turrets": len(specs),
        "armed_ship_count": len({s.ship_id for s in specs}),
        "unique_mesh_assemblies": len(unique_assemblies),
        "total_glb_files": len(unique_assemblies) * 2,
        "mi_audit_performed": mi_resolver is not None,
        "unique_materials_audited": len(resolved_mats),
        "bastion_dedup": bastion_summary,
        "report_parity": report_parity,
        "assemblies": [
            {
                "mesh_group": a["mesh_group"],
                "ship_id": a["ship_id"],
                "kit": a["kit"],
                "caliber_class": a["caliber_class"],
                "base_mesh": a["base_mesh"],
                "guns_mesh": a["guns_mesh"],
                "mounted_turrets": list(a["mounted_turrets"]),
                "instance_count": len(a["mounted_turrets"]),
            }
            for a in unique_assemblies
        ],
        "turret_checks": turret_checks,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Wave 3A Tier-3 AAA Procedural Turret Base & Elevating Gun-Cradle Builders
# (Callable both inside Blender 5.2 and offline via MockShipKitBuilder!)
# ---------------------------------------------------------------------------

def _kit_palette(kit: str) -> dict[str, str]:
    """Maps semantic hard-surface roles to verified Polaris blue-slate kit slots (0 banned MIs)."""
    if kit == "tessel":
        return {
            "armor_primary": "ty_hull_gunmetal",
            "armor_secondary": "ty_hull_slate",
            "armor_trim": "ty_hull_ceramic_white",
            "accent": "ty_pipe_coolant_cyan",
            "frame_dark": "ty_int_frame_dark",
            "machined": "ty_titanium_bare",
            "chrome": "ty_chrome_rod",
            "brass": "ty_brass_fitting",
            "hazard": "ty_hazard_yellow",
            "bore": "ty_titanium_heatblued",
            "rubber": "ty_hose_rubber",
            "glass": "ty_glass_clear",
            "emi_main": "ty_emi_cyan",
            "emi_aux": "ty_emi_amber",
        }
    if kit == "varda":
        return {
            "armor_primary": "va_hull_stealth_carbon",
            "armor_secondary": "va_hull_obsidian_slate",
            "armor_trim": "va_hull_obsidian_slate",
            "accent": "va_int_frame_carbon",
            "frame_dark": "va_int_frame_carbon",
            "machined": "va_titanium_bare",
            "chrome": "va_chrome_rod",
            "brass": "va_gold_busbar",
            "hazard": "va_hazard_gold",
            "bore": "va_hull_stealth_carbon",
            "rubber": "va_hose_rubber",
            "glass": "va_glass_sapphire",
            "emi_main": "va_emi_ice_cyan",
            "emi_aux": "va_emi_ice_cyan",
        }
    if kit == "aurelian":
        return {
            "armor_primary": "aw_hull_pearl_titanium",
            "armor_secondary": "aw_hull_battleship_grey",
            "armor_trim": "aw_accent_champagne_bronze",
            "accent": "aw_accent_deep_teal",
            "frame_dark": "aw_hull_tactical_charcoal",
            "machined": "aw_titanium_bare",
            "chrome": "aw_chrome_rod",
            "brass": "aw_brass_fitting",
            "hazard": "aw_accent_warning_ochre",
            "bore": "aw_hull_tactical_charcoal",
            "rubber": "aw_hose_rubber",
            "glass": "aw_glass_clear",
            "emi_main": "aw_emi_cyan_holo",
            "emi_aux": "aw_emi_warm_cove",
        }
    raise ValueError(f"Unsupported turret kit {kit!r}")


def _tier3_turret_palette(kit: str) -> dict[str, str]:
    """Builds a 100% opaque, zero-banned-MI `Tier3Adapter` semantic palette locked strictly
    to verified `KIT_TURRET_SLOTS[kit]` slots (ZERO translucent glass, ZERO olive/amber MIs)."""
    p = _kit_palette(kit)
    return {
        "hull": p["armor_primary"],
        "gunmetal": p["armor_secondary"],
        "frame": p["machined"],
        "dark": p["frame_dark"],
        "chrome": p["chrome"],
        "brass": p["brass"],
        "copper": p["brass"],
        "rubber": p["rubber"],
        "fabric": p["rubber"],
        "wood": p["armor_secondary"],
        "concrete": p["armor_secondary"],
        "grate": p["frame_dark"],
        "ceramic": p["armor_trim"],
        "accent": p["accent"],
        "accent_red": p["accent"],
        "accent_blue": p["accent"],
        "hazard": p["hazard"],
        "emi_cyan": p["emi_main"],
        "emi_amber": p["emi_aux"],
        "emi_warm": p["emi_aux"],
        "emi_red": p["emi_aux"],
        "emi_green": p["emi_main"],
    }


def _add_elevation_actuator(
    b: Any,
    p0: Vec3,
    p1: Vec3,
    barrel_r: float,
    pal: dict[str, str],
) -> None:
    """Kit-safe multi-stage hydraulic elevation actuator with forged clevis yokes, gland nut,
    rubber wiper seal & brass hydraulic port fittings (zero hardcoded TY slots)."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-4:
        return
    ux, uy, uz = dx / length, dy / length, dz / length
    frac = 0.56
    vmid = (p0[0] + dx * frac, p0[1] + dy * frac, p0[2] + dz * frac)
    c0 = (vmid[0] - ux * barrel_r * 1.15, vmid[1] - uy * barrel_r * 1.15, vmid[2] - uz * barrel_r * 1.15)
    c1 = (vmid[0] + ux * barrel_r * 0.55, vmid[1] + uy * barrel_r * 0.55, vmid[2] + uz * barrel_r * 0.55)
    w0 = (vmid[0] + ux * barrel_r * 0.55, vmid[1] + uy * barrel_r * 0.55, vmid[2] + uz * barrel_r * 0.55)
    w1 = (vmid[0] + ux * barrel_r * 0.95, vmid[1] + uy * barrel_r * 0.95, vmid[2] + uz * barrel_r * 0.95)
    b.tube(p0, vmid, barrel_r, pal["frame_dark"], segs=16, bucket="smooth")
    b.tube(c0, c1, barrel_r * 1.24, pal["accent"], segs=14, bucket="smooth")
    b.tube(w0, w1, barrel_r * 0.88, pal["rubber"], segs=14, bucket="smooth")
    b.tube(vmid, p1, barrel_r * 0.56, pal["chrome"], segs=14, bucket="smooth")
    # Forged end clevis pin knuckles + brass hydraulic supply fitting boss
    b.sphere(p0, barrel_r * 0.96, pal["machined"], u_segs=10, v_segs=8, bucket="smooth")
    b.sphere(p1, barrel_r * 0.84, pal["machined"], u_segs=10, v_segs=8, bucket="smooth")
    port_p = (p0[0] + dx * 0.16, p0[1] + dy * 0.16, p0[2] + dz * 0.16)
    b.sphere(port_p, barrel_r * 0.44, pal["brass"], u_segs=8, v_segs=6, bucket="smooth")


def _populate_turret_base_geometry(
    spec: V7TurretAssemblySpec,
    b: Any,
) -> dict[str, Any]:
    """Populates a manufacturer-authentic Wave 3A Tier-3 turret base mesh (`origin=(0,0,0)` =
    hull mount, +X fwd, +Z up) preserving exact azimuth pivot, trunnion `pivot_m` & unobstructed
    `camera_eye_m` sightline."""
    pal = _kit_palette(spec.kit)
    a = _t3.Tier3Adapter(b, palette=_tier3_turret_palette(spec.kit))
    cyl_bucket = "raw" if spec.kit == "varda" else "smooth"

    r = spec.base_radius_m
    px, _py, pz = spec.pivot_m
    smin, smax = spec.shroud_bounds_guns_m
    yoke_y = max(abs(smin[1]), abs(smax[1])) + max(0.08, r * 0.11)
    yoke_t = max(0.09, r * 0.14)
    ring_h = max(0.12, r * 0.17)
    deck_z = ring_h

    # 1. Machined Azimuth Slewing Ring with Gear Teeth & Bolted Anchor Flange (`Z in [0, ring_h]`)
    _t3.add_machined_anchor_flange(
        a,
        center=(0.0, 0.0, 0.0),
        outer_r=r * 0.99,
        inner_r=r * 0.72,
        height=ring_h,
        bolt_count=8,
        gusset_count=4,
        mat="gunmetal",
        gasket_mat="dark",
        bolt_mat="chrome",
    )
    b.cylinder(
        (0.0, 0.0, ring_h * 0.45),
        radius=r * 0.86,
        height=ring_h * 0.84,
        mat=pal["armor_secondary"],
        segs=24 if spec.kit != "varda" else 12,
        bucket=cyl_bucket,
    )
    # 24 Machined External Azimuth Slewing Ring Gear Teeth around bearing race
    n_teeth = 24
    tooth_r = r * 0.99
    tooth_w = (2.0 * math.pi * tooth_r / n_teeth) * 0.44
    tooth_d = max(0.018, r * 0.042)
    for ti in range(n_teeth):
        ang = 2.0 * math.pi * ti / n_teeth
        ca, sa = math.cos(ang), math.sin(ang)
        b.box(
            (ca * tooth_r, sa * tooth_r, ring_h * 0.34),
            (tooth_d, tooth_w, ring_h * 0.46),
            pal["machined"],
            bucket="raw",
            rot=(0.0, 0.0, ang),
        )
    # Rubber weather-seal collar around azimuth race
    b.ring(
        (0.0, 0.0, ring_h * 0.14),
        r_out=r * 1.03,
        r_in=r * 0.95,
        height=max(0.028, ring_h * 0.22),
        mat=pal["rubber"],
        segs=24 if spec.kit != "varda" else 12,
        bucket=cyl_bucket,
    )

    # 2. Manufacturer-Styled Armored Turret Collar, Rear Ammo Feed Housing & ERA Cheek Plates
    bustle_h = max(0.24, min(spec.base_height_m - deck_z, pz * 0.84))
    bustle_z = deck_z + bustle_h * 0.5
    if spec.kit == "varda":
        # Varda Aerospace: low-observable faceted Have-Glass V stealth hood & angled side chines
        b.chamfer_box(
            (-r * 0.22, 0.0, bustle_z),
            (r * 1.28, r * 1.32, bustle_h),
            cut=r * 0.22,
            mat=pal["armor_primary"],
            bucket="raw",
        )
        b.chamfer_box(
            (r * 0.42, 0.0, deck_z + bustle_h * 0.36),
            (r * 0.56, r * 1.12, bustle_h * 0.52),
            cut=r * 0.12,
            mat=pal["armor_secondary"],
            bucket="raw",
            rot=(0.0, math.radians(-26.0), 0.0),
        )
    elif spec.kit == "aurelian":
        # Aurelian Works: chamfered pearl-titanium industrial turret house + bronze & deep-teal trim
        b.chamfer_box(
            (-r * 0.18, 0.0, bustle_z),
            (r * 1.38, r * 1.44, bustle_h),
            cut=r * 0.16,
            mat=pal["armor_primary"],
            bucket="raw",
        )
        b.chamfer_box(
            (-r * 0.62, 0.0, bustle_z + bustle_h * 0.06),
            (r * 0.62, r * 1.24, bustle_h * 0.86),
            cut=r * 0.10,
            mat=pal["armor_secondary"],
            bucket="raw",
        )
        for sy in (-1.0, 1.0):
            b.box(
                (-r * 0.20, sy * (r * 0.74), bustle_z),
                (r * 1.06, 0.025, bustle_h * 0.26),
                pal["accent"],
                bucket="raw",
            )
            b.box(
                (-r * 0.20, sy * (r * 0.75), bustle_z + bustle_h * 0.18),
                (r * 1.02, 0.022, bustle_h * 0.07),
                pal["armor_trim"],
                bucket="raw",
            )
    else:
        # Tessel Yards / Concord Naval Yards: angular chamfered gunmetal/slate naval turret house
        b.chamfer_box(
            (-r * 0.18, 0.0, bustle_z),
            (r * 1.40, r * 1.42, bustle_h),
            cut=r * 0.14,
            mat=pal["armor_primary"],
            bucket="raw",
        )
        b.chamfer_box(
            (-r * 0.72, 0.0, bustle_z + bustle_h * 0.04),
            (r * 0.64, r * 1.16, bustle_h * 0.82),
            cut=r * 0.09,
            mat=pal["armor_secondary"],
            bucket="raw",
        )
        for sy in (-1.0, 1.0):
            b.box(
                (-r * 0.14, sy * (r * 0.72), bustle_z - bustle_h * 0.08),
                (r * 1.12, 0.024, bustle_h * 0.18),
                pal["accent"],
                bucket="raw",
            )

    # Armored Ballistic Reactive Cheek Plates (`add_ballistic_reactive_armor_tile`) on Port & Starboard
    cheek_y = r * 0.73 if spec.kit != "varda" else r * 0.68
    tile_w = max(0.28, min(1.25, r * 0.72))
    tile_h = max(0.18, min(0.84, bustle_h * 0.76))
    tile_t = max(0.036, min(0.11, r * 0.075))
    for sy in (-1.0, 1.0):
        _t3.add_ballistic_reactive_armor_tile(
            a,
            center=(-r * 0.24, sy * (cheek_y + tile_t * 0.25), bustle_z),
            width=tile_w,
            height=tile_h,
            thick=tile_t,
            rot=(0.0, 0.0, math.pi if sy > 0 else 0.0),
            tile_mat="hull",
            frame_mat="gunmetal",
            backing_mat="dark",
            bolt_mat="chrome",
            stripe_mat="hazard",
        )

    # Rear Bustle Thermal Cooling Louver Vent (`add_angled_louver_vent_grille`, facing -X)
    rear_x = -r * (0.98 if spec.kit == "tessel" else (0.91 if spec.kit == "aurelian" else 0.86))
    louver_w = max(0.28, min(1.35, r * 0.82))
    louver_h = max(0.16, min(0.72, bustle_h * 0.64))
    _t3.add_angled_louver_vent_grille(
        a,
        center=(rear_x, 0.0, bustle_z + bustle_h * 0.02),
        width=louver_w,
        height=louver_h,
        depth=max(0.05, min(0.14, r * 0.09)),
        blade_count=6,
        angle_deg=28.0,
        rot=(0.0, 0.0, -math.pi * 0.5),
        frame_mat="gunmetal",
        blade_mat="frame",
        plenum_mat="dark",
        bolt_mat="chrome",
    )

    # Armored Ammo Feed Drum / Chute Housing & Twin Bolted Service Covers on Upper Bustle Deck
    ammo_x = -r * 0.44
    ammo_z = deck_z + bustle_h
    b.chamfer_box(
        (ammo_x, 0.0, ammo_z + max(0.04, r * 0.05)),
        (r * 0.46, r * 0.78, max(0.08, r * 0.11)),
        cut=max(0.015, r * 0.025),
        mat=pal["frame_dark"],
        bucket="raw",
    )
    for sy_af in (-0.28, 0.28):
        b.cylinder(
            (ammo_x, sy_af * r, ammo_z + max(0.04, r * 0.05)),
            radius=max(0.036, r * 0.075),
            height=r * 0.42,
            mat=pal["machined"],
            segs=14,
            bucket="smooth",
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    # 3. Twin Symmetric Trunnion Yoke Arms, Elevation Trunnion Gussets & Actuators to Exact `pivot_m`
    yoke_base_z = deck_z
    yoke_top_z = pz + max(0.14, r * 0.18)
    yoke_h = max(0.24, yoke_top_z - yoke_base_z)
    yoke_mid_z = yoke_base_z + yoke_h * 0.5
    for sy in (-1.0, 1.0):
        yc = sy * yoke_y
        # Main armored trunnion cheek arm
        b.chamfer_box(
            (px, yc, yoke_mid_z),
            (max(0.32, r * 0.64), yoke_t, yoke_h),
            cut=min(0.05, yoke_t * 0.24),
            mat=pal["armor_primary"],
            bucket="raw",
        )
        # Outer stiffener plate + angled rear diagonal buttress brace
        b.chamfer_box(
            (px - r * 0.06, yc + sy * (yoke_t * 0.42), yoke_mid_z - yoke_h * 0.08),
            (max(0.24, r * 0.46), yoke_t * 0.36, yoke_h * 0.74),
            cut=min(0.03, yoke_t * 0.16),
            mat=pal["armor_secondary"],
            bucket="raw",
        )
        # Machined Triangular Elevation Trunnion Gusset Web + Lightening Collar Ring
        g_len = max(0.22, r * 0.46)
        g_h = max(0.20, yoke_h * 0.64)
        g_pts = [
            (px - r * 0.12, deck_z),
            (px - r * 0.12 - g_len, deck_z),
            (px - r * 0.12 - g_len, deck_z + g_h * 0.18),
            (px - r * 0.12 - g_len * 0.16, deck_z + g_h),
            (px - r * 0.12, deck_z + g_h),
        ]
        b.extrude_poly(
            g_pts,
            max(0.024, yoke_t * 0.36),
            axis="Y",
            center=(0.0, yc, 0.0),
            mat=pal["frame_dark"],
            bucket="mech",
        )
        b.ring(
            (px - r * 0.12 - g_len * 0.36, yc + sy * (yoke_t * 0.22), deck_z + g_h * 0.32),
            r_out=max(0.032, g_len * 0.16),
            r_in=max(0.018, g_len * 0.10),
            height=max(0.014, yoke_t * 0.16),
            mat=pal["machined"],
            segs=16,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        # Machined Trunnion Bearing Drum Centered EXACTLY on `(px, yc, pz)` (Y-axis!)
        trunnion_r = max(0.09, r * 0.16)
        b.cylinder(
            (px, yc, pz),
            radius=trunnion_r,
            height=yoke_t * 1.24,
            mat=pal["machined"],
            segs=20,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        b.cylinder(
            (px, yc + sy * (yoke_t * 0.60), pz),
            radius=trunnion_r * 0.66,
            height=yoke_t * 0.22,
            mat=pal["armor_trim"] if spec.kit == "aurelian" else pal["frame_dark"],
            segs=16,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        # Perimeter trunnion cap retaining bolts (4 bolts per bearing drum)
        for bi in range(4):
            ba = bi * math.pi * 0.5 + math.pi * 0.25
            b.cylinder(
                (px + math.cos(ba) * trunnion_r * 0.78, yc + sy * (yoke_t * 0.66), pz + math.sin(ba) * trunnion_r * 0.78),
                radius=max(0.010, trunnion_r * 0.12),
                height=max(0.012, yoke_t * 0.14),
                mat=pal["chrome"],
                segs=6,
                bucket="raw",
                rot=(math.pi * 0.5, 0.0, 0.0),
            )
        # Upgraded multi-stage hydraulic elevation actuator strut
        _add_elevation_actuator(
            b,
            (px - r * 0.34, sy * (yoke_y * 0.78), deck_z + 0.08),
            (px + r * 0.08, sy * (yoke_y * 0.84), pz - trunnion_r * 0.85),
            barrel_r=max(0.026, r * 0.040),
            pal=pal,
        )
        # Emissive azimuth/status strip along outer yoke face
        b.box(
            (px + r * 0.16, yc + sy * (yoke_t * 0.54), pz),
            (max(0.06, r * 0.14), 0.014, max(0.025, r * 0.036)),
            pal["emi_main"],
            bucket="raw",
        )

    # 4. Rear-Offset Armored Fire-Control Optical Targeter Sensor Pod (`add_holo_projector_emitter_lens`)
    # Sits strictly BEHIND `camera_eye_m[0]` so `+X` sightline stays 100.0% unobstructed & 100% opaque Nanite!
    cam_x, _cam_y, cam_z = spec.camera_eye_m
    mast_x = min(cam_x - max(0.14, r * 0.18), -r * 0.56)
    mast_base_z = deck_z + bustle_h * 0.72
    mast_top_z = cam_z - 0.06
    if mast_top_z > mast_base_z + 0.08:
        mast_h = mast_top_z - mast_base_z
        b.chamfer_box(
            (mast_x, 0.0, mast_base_z + mast_h * 0.5),
            (max(0.12, r * 0.18), max(0.14, r * 0.22), mast_h),
            cut=max(0.015, r * 0.025),
            mat=pal["frame_dark"],
            bucket="raw",
        )
        pod_l = max(0.20, r * 0.26)
        pod_w = max(0.24, r * 0.32)
        pod_h = max(0.16, r * 0.20)
        pod_x = cam_x - pod_l * 0.66
        b.chamfer_box(
            (pod_x, 0.0, cam_z),
            (pod_l, pod_w, pod_h),
            cut=max(0.018, r * 0.024),
            mat=pal["armor_primary"],
            bucket="raw",
        )
        # Forward opaque Nanite-native optical targeter emitter lens (`add_holo_projector_emitter_lens`, +X)
        lens_r = max(0.048, min(pod_h, pod_w) * 0.36)
        lens_h = max(0.040, pod_l * 0.36)
        _t3.add_holo_projector_emitter_lens(
            a,
            center=(pod_x + pod_l * 0.24, 0.0, cam_z),
            radius=lens_r,
            height=lens_h,
            rot=(0.0, math.pi * 0.5, 0.0),
            housing_mat="gunmetal",
            baffle_mat="dark",
            ring_mat="chrome",
            emitter_mat="emi_cyan",
        )

    return {"role": "turret_base", "mesh_group": spec.mesh_group}


def _populate_turret_guns_geometry(
    spec: V7TurretAssemblySpec,
    b: Any,
) -> dict[str, Any]:
    """Populates a manufacturer-authentic Wave 3A Tier-3 elevating gun-cradle & barrel assembly
    (`origin=(0,0,0)` = trunnion pivot, +X bore) strictly inside `shroud_bounds_guns_m` with
    exact muzzle tips at `spec.muzzles_m`."""
    pal = _kit_palette(spec.kit)
    a = _t3.Tier3Adapter(b, palette=_tier3_turret_palette(spec.kit))
    cyl_bucket = "raw" if spec.kit == "varda" else "smooth"

    smin, smax = spec.shroud_bounds_guns_m
    sx_len = smax[0] - smin[0]
    sy_wid = smax[1] - smin[1]
    sz_hgt = smax[2] - smin[2]
    scx = 0.5 * (smin[0] + smax[0])
    scz = 0.5 * (smin[2] + smax[2])
    br = spec.barrel_radius_m

    # 1. Central Trunnion Axle Shaft Through Exact Origin `(0, 0, 0)` (Y-axis)
    b.cylinder(
        (0.0, 0.0, 0.0),
        radius=max(0.06, sz_hgt * 0.22),
        height=sy_wid * 1.12,
        mat=pal["machined"],
        segs=20,
        bucket="smooth",
        rot=(math.pi * 0.5, 0.0, 0.0),
    )

    # 2. Bolted Breech Receiver & Recoil Cradle Housing (strictly inside `shroud_bounds_guns_m`!)
    breech_x0 = smin[0] + 0.02
    breech_x1 = min(smax[0] * 0.36, 0.45 * sx_len + smin[0])
    breech_len = max(0.24, breech_x1 - breech_x0)
    b.chamfer_box(
        (0.5 * (breech_x0 + breech_x1), 0.0, scz),
        (breech_len, sy_wid * 0.90, sz_hgt * 0.86),
        cut=min(0.08, sz_hgt * 0.16),
        mat=pal["armor_primary"],
        bucket="raw",
    )
    # Forward armored receiver / barrel-mount shroud (`X in [breech_x1, smax_x]`)
    fwd_x0 = breech_x1 - 0.04
    fwd_x1 = smax[0] - 0.02
    fwd_len = max(0.28, fwd_x1 - fwd_x0)
    b.chamfer_box(
        (0.5 * (fwd_x0 + fwd_x1), 0.0, scz),
        (fwd_len, sy_wid * 0.82, sz_hgt * 0.74),
        cut=min(0.07, sz_hgt * 0.15),
        mat=pal["armor_secondary"],
        bucket="raw",
    )
    # Bolted top breech access inspection plate (`add_recessed_hex_bolt_plate`, strictly <= smax[2] - 0.02!)
    plate_z = min(smax[2] - 0.035, scz + sz_hgt * 0.42)
    _t3.add_recessed_hex_bolt_plate(
        a,
        center=(0.5 * (breech_x0 + breech_x1), 0.0, plate_z),
        width=max(0.18, breech_len * 0.72),
        height=max(0.18, sy_wid * 0.56),
        thick=min(0.022, sz_hgt * 0.06),
        cols=2,
        rows=2,
        bolt_r=max(0.008, min(0.022, br * 0.18)),
        plate_mat="gunmetal",
        bolt_mat="chrome",
        recess_mat="dark",
    )

    # 3. Telescoping Hydraulic Recoil Recuperator Sleeves (`add_telescoping_hydraulic_piston`, inside shroud!)
    rec_x0 = breech_x0 + 0.06
    rec_x1 = fwd_x1 - 0.06
    rec_z = max(smin[2] + br * 0.85, smin[2] + sz_hgt * 0.18)
    rec_r = max(0.024, min(br * 0.58, sz_hgt * 0.13))
    rec_ys = (0.0,) if spec.caliber_class == "pd_rotary" else (-sy_wid * 0.28, +sy_wid * 0.28)
    for ry in rec_ys:
        _t3.add_telescoping_hydraulic_piston(
            a,
            p0=(rec_x0, ry, rec_z),
            p1=(rec_x1, ry, rec_z),
            barrel_r=rec_r,
            extend_frac=0.42,
            stages=1,
            barrel_mat="dark",
            collar_mat="accent",
            rod_mat="chrome",
            seal_mat="rubber",
        )

    # 4. Twin Braided Power & Ammo Feed Chutes (`add_braided_hose_loom`) Flanking Receiver
    hose_r = max(0.011, min(0.036, br * 0.24))
    for sy in (-1.0, 1.0):
        fy = sy * (sy_wid * 0.43)
        _t3.add_braided_hose_loom(
            a,
            p0=(breech_x0 + breech_len * 0.18, fy, scz - sz_hgt * 0.14),
            p1=(scx - sx_len * 0.14, fy + sy * hose_r * 1.4, scz - sz_hgt * 0.04),
            p2=(scx + sx_len * 0.16, fy + sy * hose_r * 1.4, scz + sz_hgt * 0.04),
            p3=(fwd_x1 - fwd_len * 0.18, fy, scz + sz_hgt * 0.10),
            radius=hose_r,
            strands=2,
            segs=16,
            ring_segs=10,
            n_clamps=2,
            hose_mat="rubber",
            braid_mat="gunmetal",
            clamp_mat="chrome",
            accent_mat="brass",
        )
        # Emissive capacitor charge rail along cradle side
        b.box(
            (0.5 * (fwd_x0 + fwd_x1), sy * (sy_wid * 0.42), scz + sz_hgt * 0.22),
            (fwd_len * 0.72, 0.014, max(0.014, sz_hgt * 0.055)),
            pal["emi_main"],
            bucket="raw",
        )

    # 5. Multi-Barrel Rifled Rails / Fluted Barrels, Perforated Thermal Jackets & Ported Muzzle Brakes
    is_railgun = spec.caliber_class in ("s3_railgun", "s4_spine", "s5_capital_quad")
    is_rotary = spec.caliber_class in ("pd_rotary", "ciws_quad")

    for mx, my, mz in spec.muzzles_m:
        x_start = max(0.08, fwd_x0 + 0.06)
        barrel_len = mx - x_start
        brake_len = max(0.10, br * 2.15)

        # Heavy breech-to-shroud recoil sleeve + machined exit collar
        sleeve_len = min(barrel_len * 0.40, (fwd_x1 - x_start) + 0.34)
        b.cylinder(
            (x_start + sleeve_len * 0.5, my, mz),
            radius=br * 1.48,
            height=sleeve_len,
            mat=pal["armor_primary"] if spec.kit == "varda" else pal["frame_dark"],
            segs=18 if spec.kit != "varda" else 8,
            bucket=cyl_bucket,
            rot=(0.0, math.pi * 0.5, 0.0),
        )
        b.cylinder(
            (x_start + sleeve_len, my, mz),
            radius=br * 1.64,
            height=max(0.05, br * 1.15),
            mat=pal["armor_trim"] if spec.kit == "aurelian" else pal["machined"],
            segs=18 if spec.kit != "varda" else 8,
            bucket=cyl_bucket,
            rot=(0.0, math.pi * 0.5, 0.0),
        )

        if is_railgun:
            # Electromagnetic railgun: fluted inner core + upper/lower rails + perforated cooling jacket + yokes
            rail_start = x_start + sleeve_len * 0.85
            rail_len = (mx - brake_len) - rail_start
            rail_cx = rail_start + rail_len * 0.5
            # Central bore tube + 4 longitudinal rifled fluting fins
            b.cylinder(
                (rail_cx, my, mz),
                radius=br * 0.78,
                height=rail_len,
                mat=pal["bore"],
                segs=18,
                bucket="smooth",
                rot=(0.0, math.pi * 0.5, 0.0),
            )
            for fi in range(4):
                fang = fi * math.pi * 0.5 + math.pi * 0.25
                b.box(
                    (rail_cx, my + math.cos(fang) * br * 0.76, mz + math.sin(fang) * br * 0.76),
                    (rail_len * 0.94, br * 0.22, br * 0.22),
                    pal["machined"],
                    bucket="raw",
                    rot=(fang, 0.0, 0.0),
                )
            # Upper & lower chamfered electromagnetic accelerator rails + brass busbar rails
            for sz in (-1.0, 1.0):
                b.chamfer_box(
                    (rail_cx, my, mz + sz * (br * 1.12)),
                    (rail_len, br * 1.78, br * 0.62),
                    cut=br * 0.16,
                    mat=pal["armor_primary"],
                    bucket="raw",
                )
                b.box(
                    (rail_cx, my, mz + sz * (br * 0.78)),
                    (rail_len * 0.92, br * 0.56, br * 0.14),
                    pal["brass"],
                    bucket="raw",
                )
            # Recessed emissive plasma rail strips along left/right bore slot
            for sy_side in (-1.0, 1.0):
                b.box(
                    (rail_cx, my + sy_side * (br * 0.82), mz),
                    (rail_len * 0.90, max(0.012, br * 0.16), max(0.018, br * 0.32)),
                    pal["emi_main"],
                    bucket="raw",
                )
            # Perforated thermal cooling jacket rings along first 60% of rail span
            for ci in range(6):
                cx = rail_start + rail_len * (0.10 + ci * 0.10)
                b.ring(
                    (cx, my, mz),
                    r_out=br * 1.28,
                    r_in=br * 0.92,
                    height=max(0.032, br * 0.42),
                    mat=pal["frame_dark"],
                    segs=16,
                    bucket="smooth",
                    rot=(0.0, math.pi * 0.5, 0.0),
                )
            # Structural titanium clamp yokes with hex retaining bolts
            for frac in (0.24, 0.54, 0.82):
                cx = rail_start + rail_len * frac
                b.chamfer_box(
                    (cx, my, mz),
                    (max(0.08, br * 1.25), br * 2.18, br * 3.00),
                    cut=br * 0.22,
                    mat=pal["machined"],
                    bucket="raw",
                )
                for sy_b in (-1.0, 1.0):
                    b.cylinder(
                        (cx, my + sy_b * (br * 1.12), mz),
                        radius=max(0.010, br * 0.16),
                        height=max(0.016, br * 0.22),
                        mat=pal["chrome"],
                        segs=6,
                        bucket="raw",
                        rot=(math.pi * 0.5, 0.0, 0.0),
                    )
        elif is_rotary:
            # High-speed 6-tube Gatling/CIWS rotary barrel bundle + perforated thermal cooling cage
            rot_start = x_start + sleeve_len * 0.85
            rot_len = (mx - brake_len * 0.72) - rot_start
            rot_cx = rot_start + rot_len * 0.5
            sub_r = br * 0.27
            orbit_r = br * 0.66
            for bi in range(6):
                ang = (2.0 * math.pi * bi) / 6.0
                by = my + math.cos(ang) * orbit_r
                bz = mz + math.sin(ang) * orbit_r
                b.cylinder(
                    (rot_cx, by, bz),
                    radius=sub_r,
                    height=rot_len,
                    mat=pal["bore"],
                    segs=10,
                    bucket="smooth",
                    rot=(0.0, math.pi * 0.5, 0.0),
                )
            # Central drive shaft + perforated cooling jacket rings + 4 rotor clamp discs
            b.cylinder(
                (rot_cx, my, mz),
                radius=br * 0.24,
                height=rot_len * 0.96,
                mat=pal["chrome"],
                segs=10,
                bucket="smooth",
                rot=(0.0, math.pi * 0.5, 0.0),
            )
            for frac in (0.14, 0.36, 0.62, 0.88):
                b.ring(
                    (rot_start + rot_len * frac, my, mz),
                    r_out=br * 1.30,
                    r_in=br * 0.92,
                    height=max(0.04, br * 0.74),
                    mat=pal["machined"],
                    segs=18,
                    bucket="smooth",
                    rot=(0.0, math.pi * 0.5, 0.0),
                )
            # 4 perforated cooling jacket longitudinal rib bars spanning first 58% of barrel bundle
            cage_len = rot_len * 0.58
            for ci in range(4):
                cang = ci * math.pi * 0.5 + math.pi * 0.25
                b.box(
                    (rot_start + cage_len * 0.5, my + math.cos(cang) * br * 1.24, mz + math.sin(cang) * br * 1.24),
                    (cage_len, br * 0.20, br * 0.14),
                    pal["armor_secondary"],
                    bucket="raw",
                    rot=(cang, 0.0, 0.0),
                )
        else:
            # S2 Heavy Autocannon: fluted barrel + perforated thermal cooling jacket + gas recoil tube
            tube_start = x_start + sleeve_len * 0.85
            tube_len = (mx - brake_len) - tube_start
            tube_cx = tube_start + tube_len * 0.5
            b.cylinder(
                (tube_cx, my, mz),
                radius=br * 0.96,
                height=tube_len,
                mat=pal["bore"],
                segs=18 if spec.kit != "varda" else 8,
                bucket=cyl_bucket,
                rot=(0.0, math.pi * 0.5, 0.0),
            )
            # 4 longitudinal machined fluting cooling ribs along exposed forward barrel
            for fi in range(4):
                fang = fi * math.pi * 0.5 + math.pi * 0.25
                b.box(
                    (tube_cx, my + math.cos(fang) * br * 0.92, mz + math.sin(fang) * br * 0.92),
                    (tube_len * 0.92, br * 0.22, br * 0.22),
                    pal["machined"],
                    bucket="raw",
                    rot=(fang, 0.0, 0.0),
                )
            # Perforated thermal cooling jacket sleeve (slotted collar rings + top/bottom stiffening rails)
            jacket_l = tube_len * 0.62
            for ji in range(6):
                jx = tube_start + jacket_l * ((ji + 0.5) / 6.0)
                b.ring(
                    (jx, my, mz),
                    r_out=br * 1.42,
                    r_in=br * 1.06,
                    height=max(0.030, br * 0.55),
                    mat=pal["armor_secondary"],
                    segs=16 if spec.kit != "varda" else 8,
                    bucket=cyl_bucket,
                    rot=(0.0, math.pi * 0.5, 0.0),
                )
            for sz_j in (-1.0, 1.0):
                b.chamfer_box(
                    (tube_start + jacket_l * 0.5, my, mz + sz_j * br * 1.24),
                    (jacket_l, br * 0.95, br * 0.36),
                    cut=br * 0.09,
                    mat=pal["armor_primary"],
                    bucket="raw",
                )
            # Under-barrel stainless gas-recoil return tube
            b.cylinder(
                (tube_start + jacket_l * 0.55, my, mz - br * 1.56),
                radius=br * 0.26,
                height=jacket_l * 0.96,
                mat=pal["chrome"],
                segs=12,
                bucket="smooth",
                rot=(0.0, math.pi * 0.5, 0.0),
            )

        # Machined Multi-Baffle Ported Muzzle Brake Terminating Cleanly at Exact `(mx, my, mz)`
        brake_cx = mx - brake_len * 0.5
        b.chamfer_box(
            (brake_cx, my, mz),
            (brake_len, br * 2.38, br * 2.08),
            cut=br * 0.26,
            mat=pal["machined"],
            bucket="raw",
        )
        # 3 transverse recoil-compensator blast baffle slots & recessed dark expansion chambers
        for bi in range(3):
            bx = mx - brake_len * (0.22 + bi * 0.28)
            b.box(
                (bx, my, mz),
                (brake_len * 0.14, br * 2.48, br * 1.28),
                pal["frame_dark"],
                bucket="raw",
            )
        # Machined muzzle crown collar + recessed dark rifled bore ring at exact tip `mx`
        b.ring(
            (mx - 0.012, my, mz),
            r_out=br * 1.10,
            r_in=br * 0.58,
            height=0.024,
            mat=pal["frame_dark"],
            segs=18,
            bucket="smooth",
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    return {"role": "turret_guns", "mesh_group": spec.mesh_group, "barrels": len(spec.muzzles_m)}


if _HAS_BLENDER:

    def _new_kit_builder(kit: str, name: str):
        if kit == "tessel":
            return ShipKitBuilder(name, slots=TY_SLOTS)
        if kit == "varda":
            return VardaKitBuilder(name)
        if kit == "aurelian":
            return AurelianBuilder(name, slots=AW_SLOTS)
        raise ValueError(f"Unsupported turret kit {kit!r}")

    def _prepare_turret_materials(
        raw_mats: dict[str, bpy.types.Material],
    ) -> dict[str, bpy.types.Material]:
        """Renames materials with `V7TUR_` prefix and enforces strict `Coat Weight == 0.0`."""
        renamed: dict[str, bpy.types.Material] = {}
        for slot, mat in raw_mats.items():
            mat.name = f"V7TUR_{slot}"
            enforce_zero_clearcoat_material(mat)
            renamed[slot] = mat
        return renamed

    def _build_turret_base_mesh(
        spec: V7TurretAssemblySpec,
        mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        """Builds a manufacturer-authentic Tier-3 turret base mesh (`origin=(0,0,0)` = hull mount)."""
        b = _new_kit_builder(spec.kit, f"SM_{spec.mesh_group}_base")
        _populate_turret_base_geometry(spec, b)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.65, cylindrical_wrap=False)
        return obj

    def _build_turret_guns_mesh(
        spec: V7TurretAssemblySpec,
        mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        """Builds a manufacturer-authentic Tier-3 elevating gun-cradle & barrel mesh (`origin=(0,0,0)` = trunnion)."""
        b = _new_kit_builder(spec.kit, f"SM_{spec.mesh_group}_guns")
        _populate_turret_guns_geometry(spec, b)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.65, cylindrical_wrap=False)
        return obj

    def build_and_export_v7_turrets(
        out_dir: str = TURRETS_OUT_DIR,
        ship_filter: str | None = None,
    ) -> dict[str, Any]:
        """Builds & exports all unique V7 turret base & gun-cradle GLB assemblies inside Blender 5.2."""
        os.makedirs(out_dir, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)

        ty_mats = _prepare_turret_materials(build_tessel_yards_materials(livery="standard", wear=0.14))
        va_mats = _prepare_turret_materials(build_varda_aerospace_materials(livery="stealth", wear=0.12))
        aw_mats = _prepare_turret_materials(build_aurelian_concord_materials(livery="standard", wear=0.12))
        kit_mats = {
            "tessel": ty_mats,
            "varda": va_mats,
            "aurelian": aw_mats,
        }

        assemblies = get_unique_turret_mesh_assemblies(ship_filter)
        exported: list[dict[str, Any]] = []

        for asm in assemblies:
            spec: V7TurretAssemblySpec = asm["representative_spec"]
            mats = kit_mats[spec.kit]
            ship_out_dir = os.path.join(out_dir, spec.ship_id)
            os.makedirs(ship_out_dir, exist_ok=True)
            max_tris = MAX_TURRET_TRIS_BY_CLASS.get(spec.caliber_class, 24000)

            base_obj = _build_turret_base_mesh(spec, mats)
            guns_obj = _build_turret_guns_mesh(spec, mats)
            try:
                bpy.context.view_layer.update()
                cc_audit = enforce_and_audit_zero_clearcoat_objs([base_obj, guns_obj])
                if not cc_audit["zero_clearcoat_pass"]:
                    raise RuntimeError(
                        f"Turret assembly {spec.mesh_group!r} clearcoat violation: "
                        f"{cc_audit['clearcoat_violations']}"
                    )

                base_obj.data.calc_loop_triangles()
                guns_obj.data.calc_loop_triangles()
                base_tris = len(base_obj.data.loop_triangles)
                guns_tris = len(guns_obj.data.loop_triangles)
                if base_tris <= 0 or base_tris > max_tris:
                    raise RuntimeError(
                        f"{spec.mesh_group}_base tri budget failed: {base_tris} (max {max_tris})"
                    )
                if guns_tris <= 0 or guns_tris > max_tris:
                    raise RuntimeError(
                        f"{spec.mesh_group}_guns tri budget failed: {guns_tris} (max {max_tris})"
                    )

                base_glb = os.path.join(ship_out_dir, spec.base_glb_filename)
                guns_glb = os.path.join(ship_out_dir, spec.guns_glb_filename)
                export_objs_glb([base_obj], base_glb)
                export_objs_glb([guns_obj], guns_glb)

                base_info = inspect_glb_materials(base_glb)
                guns_info = inspect_glb_materials(guns_glb)

                row = {
                    "mesh_group": spec.mesh_group,
                    "ship_id": spec.ship_id,
                    "ship_title": spec.ship_title,
                    "manufacturer": spec.manufacturer,
                    "kit": spec.kit,
                    "caliber_class": spec.caliber_class,
                    "mounted_turrets": list(asm["mounted_turrets"]),
                    "base_mesh": spec.base_mesh,
                    "guns_mesh": spec.guns_mesh,
                    "base_glb_rel": spec.base_glb_rel,
                    "guns_glb_rel": spec.guns_glb_rel,
                    "base_tris": base_tris,
                    "guns_tris": guns_tris,
                    "base_glb_bytes": os.path.getsize(base_glb),
                    "guns_glb_bytes": os.path.getsize(guns_glb),
                    "base_materials": list(base_info.get("materials", [])),
                    "guns_materials": list(guns_info.get("materials", [])),
                    "zero_clearcoat_pass": True,
                }
                exported.append(row)
                print(
                    f"[V7Turrets] {spec.mesh_group}: "
                    f"base={base_tris} tris ({row['base_glb_bytes'] // 1024} KB), "
                    f"guns={guns_tris} tris ({row['guns_glb_bytes'] // 1024} KB), "
                    f"instances={len(asm['mounted_turrets'])}"
                )
            finally:
                for obj in (base_obj, guns_obj):
                    mesh_data = obj.data
                    bpy.data.objects.remove(obj, do_unlink=True)
                    if mesh_data and mesh_data.users == 0:
                        bpy.data.meshes.remove(mesh_data)

        manifest = {
            "schema_version": 2,
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "ship_filter": ship_filter,
            "unique_mesh_assemblies": len(exported),
            "total_glb_files": len(exported) * 2,
            "zero_clearcoat_enforced": True,
            "assemblies": exported,
        }
        manifest_path = os.path.join(out_dir, "turrets_manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[V7Turrets] Exported {len(exported)} unique assemblies "
            f"({len(exported) * 2} GLBs) -> {manifest_path}"
        )
        return manifest


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--" in args:
        args = args[args.index("--") + 1 :]
    parser = argparse.ArgumentParser(
        description="V7 Ship Articulated Turret Splitter, Weapon Mount Validator & Blender 5.2 Mesh Builder"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate all 16 V7 turrets, report parity, Bastion dedup, LoF clearance & MI mappings without Blender.",
    )
    parser.add_argument(
        "--ship",
        default=None,
        choices=V7_ALL_SHIP_IDS,
        help="Optional single V7 ship_id filter (e.g. bastion_v7).",
    )
    parser.add_argument(
        "--out-dir",
        default=TURRETS_OUT_DIR,
        help="Output root directory for exported turret GLBs & manifest.",
    )
    parser.add_argument(
        "--reports-dir",
        default=V7_REPORTS_DIR,
        help="Directory containing Content/Ships/V7/*_report.json files.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print validation/build result as formatted JSON.",
    )
    return parser.parse_args(args)


def main(argv: list[str] | None = None) -> int:
    ns = _parse_args(argv)
    validation = validate_all_v7_turrets(
        reports_dir=ns.reports_dir,
        ship_filter=ns.ship,
    )

    if ns.dry_run or not _HAS_BLENDER:
        if ns.json:
            print(json.dumps(validation, indent=2))
        else:
            status = "PASS" if validation["valid"] else "FAIL"
            print(
                f"[V7TurretSplitter DRY-RUN] {status} | "
                f"turrets={validation['total_turrets']} across {validation['armed_ship_count']} armed ships | "
                f"unique_mesh_pairs={validation['unique_mesh_assemblies']} ({validation['total_glb_files']} GLBs) | "
                f"MI_audit={validation['mi_audit_performed']} ({validation['unique_materials_audited']} slots)"
            )
            for asm in validation["assemblies"]:
                print(
                    f"  - {asm['mesh_group']:40s} [{asm['kit']:8s} | {asm['caliber_class']:15s}] "
                    f"x{asm['instance_count']} -> {asm['base_mesh']}"
                )
            if validation["errors"]:
                print("ERRORS:")
                for err in validation["errors"]:
                    print(f"  ! {err}")
        if not validation["valid"]:
            return 1
        if not ns.dry_run and not _HAS_BLENDER:
            print(
                "[V7TurretSplitter] Blender (bpy) not available; ran offline validation only. "
                "Use Tools/cloud_gpu.py blender for GLB export."
            )
        return 0

    if not validation["valid"]:
        print("[V7TurretSplitter] Pre-build validation FAILED:", file=sys.stderr)
        for err in validation["errors"]:
            print(f"  ! {err}", file=sys.stderr)
        return 1

    manifest = build_and_export_v7_turrets(out_dir=ns.out_dir, ship_filter=ns.ship)
    if ns.json:
        print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
